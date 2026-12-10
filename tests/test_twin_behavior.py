"""Focused tests for the evidence-backed classic ESP32 behavioral twin."""

from __future__ import annotations

import unittest

from services.esp_emu import emulator_launch_info, parse_emulator_output
from spectra.twin.boot import BootModel, BootStage
from spectra.twin.capabilities import load_capability_matrix, render_capability_markdown
from spectra.twin.evidence import EvidenceKind, model_value
from spectra.twin.gpio import GPIOConfigurationError, configure_pin
from spectra.twin.sensors import SensorInterface, build_sensor_trace
from spectra.twin.state import create_initial_twin_state


class TwinEvidenceTests(unittest.TestCase):
    def test_model_value_rejects_measured_evidence(self) -> None:
        with self.assertRaises(ValueError):
            model_value("HIGH", EvidenceKind.MEASURED, "behavioral twin")

    def test_evidence_value_has_source_and_confidence(self) -> None:
        result = model_value("classic ESP32", EvidenceKind.DOCUMENTED, "Espressif ESP32 docs")
        self.assertEqual(result.value, "classic ESP32")
        self.assertEqual(result.evidence[0], EvidenceKind.DOCUMENTED)
        self.assertTrue(result.source)
        self.assertTrue(result.confidence)


class TwinCapabilityTests(unittest.TestCase):
    def test_capability_matrix_covers_requested_peripherals(self) -> None:
        matrix = load_capability_matrix()
        capabilities = {item["id"]: item for item in matrix["capabilities"]}
        expected = {
            "gpio", "uart", "i2c", "spi", "timers", "watchdogs", "ledc", "rmt",
            "mcpwm", "i2s", "adc", "dac", "touch", "rtc", "ulp", "dma",
        }
        self.assertTrue(expected.issubset(capabilities))
        required_fields = {
            "driver_visibility", "register_visibility", "current_modeled_state", "confidence",
            "proprietary_internals", "blind_spots", "source_refs",
        }
        self.assertTrue(all(required_fields.issubset(item) for item in capabilities.values()))
        self.assertIn("esp_emulator", capabilities["dac"])
        self.assertEqual(capabilities["dac"]["esp_emulator"], "UNSUPPORTED")
        self.assertEqual(capabilities["touch"]["esp_emulator"], "UNSUPPORTED")
        self.assertEqual(capabilities["ulp"]["esp_emulator"], "UNSUPPORTED")

    def test_matrix_declares_classic_esp32_and_source_references(self) -> None:
        matrix = load_capability_matrix()
        self.assertEqual(matrix["target"]["soc"], "ESP32")
        self.assertTrue(matrix["sources"])
        self.assertTrue(all(source["url"].startswith("https://") for source in matrix["sources"]))

    def test_capability_document_is_generated_from_the_ui_data_source(self) -> None:
        from pathlib import Path

        readme = Path(__file__).resolve().parents[1] / "docs" / "ESP32_CAPABILITIES.md"
        self.assertEqual(readme.read_text(encoding="utf-8"), render_capability_markdown())


class TwinBootTests(unittest.TestCase):
    def test_boot_sequence_advances_and_reset_returns_to_rom(self) -> None:
        boot = BootModel()
        self.assertEqual(boot.stage, BootStage.RESET)
        stages = [boot.advance() for _ in range(7)]
        self.assertEqual(
            stages,
            [
                BootStage.ROM,
                BootStage.STRAP_EVALUATION,
                BootStage.FLASH_BOOTLOADER,
                BootStage.PARTITION_SELECTION,
                BootStage.APPLICATION_STARTUP,
                BootStage.FREERTOS,
                BootStage.APP_MAIN,
            ],
        )
        boot.reset("software reset")
        self.assertEqual(boot.stage, BootStage.RESET)
        self.assertEqual(boot.reset_reason, "software reset")
        self.assertEqual([event.stage for event in boot.events], [BootStage.RESET])


class TwinGPIOTests(unittest.TestCase):
    def test_gpio_matrix_accepts_non_default_route(self) -> None:
        pin, warnings = configure_pin(
            number=18,
            direction="OUTPUT",
            level="HIGH",
            matrix_route="MCPWM0A",
            owner="app_main",
        )
        self.assertEqual(pin.number, 18)
        self.assertEqual(pin.matrix_route, "MCPWM0A")
        self.assertEqual(pin.level, "HIGH")
        self.assertFalse(warnings)

    def test_gpio_rejects_flash_reserved_and_input_only_output_routes(self) -> None:
        with self.assertRaises(GPIOConfigurationError):
            configure_pin(number=7, direction="OUTPUT", level="HIGH")
        with self.assertRaises(GPIOConfigurationError):
            configure_pin(number=34, direction="OUTPUT", level="HIGH")
        with self.assertRaises(GPIOConfigurationError):
            configure_pin(number=34, direction="INPUT", level="UNKNOWN", pull="PULLUP")

    def test_strapping_pin_route_includes_hardware_review_warning(self) -> None:
        _, warnings = configure_pin(number=0, direction="OUTPUT", level="LOW", matrix_route="GPIO")
        self.assertTrue(any("strapping" in warning.casefold() for warning in warnings))

    def test_modeled_gpio_configuration_is_not_marked_measured(self) -> None:
        pin, _ = configure_pin(number=23, direction="OUTPUT", level="LOW", matrix_route="UART2_TX")
        self.assertNotIn(EvidenceKind.MEASURED, pin.evidence)
        self.assertEqual(pin.confidence, "medium")


class TwinSensorTests(unittest.TestCase):
    def test_sensor_path_keeps_downstream_causality_inferred(self) -> None:
        trace = build_sensor_trace(
            interface=SensorInterface.I2C,
            sensor_name="Virtual temperature sensor",
            pin=21,
            peripheral="I2C0",
            task_name="sensor_task",
        )
        self.assertEqual(trace[0].label, "Sensor")
        self.assertEqual(trace[-1].label, "Network")
        self.assertTrue(any(EvidenceKind.INFERRED in edge.evidence for edge in trace))
        self.assertFalse(any(EvidenceKind.MEASURED in edge.evidence for edge in trace))


class TwinStateTests(unittest.TestCase):
    def test_initial_state_contains_no_measurements_or_fabricated_runtime_values(self) -> None:
        twin = create_initial_twin_state()
        self.assertTrue(twin.cpu_runtime_unknown)
        self.assertTrue(twin.heap_usage_unknown)
        self.assertTrue(twin.freertos_tasks_unknown)
        self.assertTrue(all(EvidenceKind.MEASURED not in value.evidence for value in twin.evidence_values()))

    def test_hidden_cpu_microarchitecture_is_proprietary_unknown(self) -> None:
        twin = create_initial_twin_state()
        self.assertEqual(twin.microarchitecture.value, "Unknown")
        self.assertEqual(twin.microarchitecture.evidence[0], EvidenceKind.PROPRIETARY_UNKNOWN)


class EmulatorBoundaryTests(unittest.TestCase):
    def test_hosted_emulator_has_direct_link_fallback_and_runtime_boundary(self) -> None:
        launch = emulator_launch_info()
        self.assertEqual(launch.target_chip, "ESP32")
        self.assertEqual(launch.url, launch.fallback_url)
        self.assertTrue(launch.firmware_stays_in_browser)
        self.assertFalse(launch.runtime_visible_to_spectra)

    def test_emulator_output_parser_marks_unattested_text_as_inferred(self) -> None:
        events = parse_emulator_output("I (100) boot: ESP-IDF v6.1\nI (120) main_task: Calling app_main()")
        self.assertEqual(len(events), 2)
        self.assertTrue(all(event.evidence.evidence == (EvidenceKind.INFERRED,) for event in events))
        self.assertTrue(all("unverified" in event.evidence.source.casefold() for event in events))

    def test_emulator_output_parser_rejects_oversized_text(self) -> None:
        with self.assertRaises(ValueError):
            parse_emulator_output("x" * (65_536 + 1))


if __name__ == "__main__":
    unittest.main()
