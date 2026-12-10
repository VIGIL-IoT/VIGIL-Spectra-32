"""Initial classic ESP32 twin state with explicit runtime unknowns."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

from spectra.twin.boot import BootModel
from spectra.twin.evidence import EvidenceKind, EvidenceValue, model_value
from spectra.twin.gpio import GPIOPinState, GPIO_NUMBERS
from spectra.twin.network import NetworkLayer, classic_esp32_network_path


@dataclass
class TwinState:
    chip: EvidenceValue[str]
    board_power: EvidenceValue[str]
    en_state: EvidenceValue[str]
    boot_straps: dict[int, EvidenceValue[str]]
    spi_flash: EvidenceValue[str]
    firmware_identity: EvidenceValue[str]
    reset_reason: EvidenceValue[str]
    microarchitecture: EvidenceValue[str]
    cpu_cores: tuple[EvidenceValue[str], ...]
    task_state: EvidenceValue[str]
    heap_state: EvidenceValue[str]
    memory_map: EvidenceValue[tuple[str, ...]]
    gpios: dict[int, GPIOPinState]
    network_path: tuple[NetworkLayer, ...]
    boot: BootModel

    @property
    def cpu_runtime_unknown(self) -> bool:
        return all("runtime state unavailable" in item.value.casefold() for item in self.cpu_cores)

    @property
    def heap_usage_unknown(self) -> bool:
        return "unavailable" in self.heap_state.value.casefold()

    @property
    def freertos_tasks_unknown(self) -> bool:
        return "unavailable" in self.task_state.value.casefold()

    def evidence_values(self) -> Iterator[EvidenceValue[object]]:
        yield from (
            self.chip,
            self.board_power,
            self.en_state,
            *self.boot_straps.values(),
            self.spi_flash,
            self.firmware_identity,
            self.reset_reason,
            self.microarchitecture,
            *self.cpu_cores,
            self.task_state,
            self.heap_state,
            self.memory_map,
        )
        for pin in self.gpios.values():
            yield EvidenceValue(pin.level, pin.evidence, pin.source, pin.confidence, pin.notes)
        for layer in self.network_path:
            yield EvidenceValue(layer.status, (layer.evidence,), layer.source, layer.confidence, layer.note)
        for event in self.boot.events:
            yield EvidenceValue(event.stage.value, (event.evidence,), event.source, event.confidence, event.note)


def create_initial_twin_state() -> TwinState:
    gpio_defaults = {
        number: GPIOPinState(
            number=number,
            direction="Unknown",
            level="Unknown",
            iomux_function="Not observed",
            matrix_route="Not observed",
            pull="Not observed",
            drive_capability="See the selected chip/module datasheet",
            interrupt="Not observed",
            connected_component="Unconnected in the model",
            last_transition="No event observed",
            owner="Unknown",
            evidence=(EvidenceKind.UNSUPPORTED,),
            confidence="unknown",
            notes="The behavioral mode has no firmware execution or live hardware register feed.",
        )
        for number in sorted(GPIO_NUMBERS)
    }
    return TwinState(
        chip=model_value("Classic ESP32", EvidenceKind.DOCUMENTED, "Espressif ESP32 datasheet and ESP-IDF documentation", notes="The selected behavioral target is classic ESP32."),
        board_power=model_value("Physical power state unknown", EvidenceKind.UNSUPPORTED, "No live hardware input", confidence="unknown", notes="This twin session does not sense board power."),
        en_state=model_value("Physical EN state unknown", EvidenceKind.UNSUPPORTED, "No live hardware input", confidence="unknown", notes="This twin session does not sense the EN pin."),
        boot_straps={
            number: model_value(
                "Reset-time level unknown",
                EvidenceKind.UNSUPPORTED,
                "No live hardware input",
                confidence="unknown",
                notes="Strapping behavior is documented, but this twin has not observed the physical reset-time level.",
            )
            for number in (0, 2, 5, 12, 15)
        },
        spi_flash=model_value(
            "Module flash behavior documented; capacity and contents unknown",
            EvidenceKind.DOCUMENTED,
            "Espressif ESP32 module and SPI flash documentation",
            confidence="medium",
            notes="Flash size and mapped contents depend on the exact module, firmware image, and configuration.",
        ),
        firmware_identity=model_value("No firmware image loaded", EvidenceKind.UNSUPPORTED, "No firmware execution backend connected to this model", confidence="unknown"),
        reset_reason=model_value("Unknown", EvidenceKind.UNSUPPORTED, "No emulator or hardware reset report attached", confidence="unknown"),
        microarchitecture=model_value("Unknown", EvidenceKind.PROPRIETARY_UNKNOWN, "Public documentation boundary", confidence="unknown", notes="Hidden transistor-level implementation is not represented."),
        cpu_cores=(
            model_value("PRO CPU · dual-core architecture documented · runtime state unavailable", EvidenceKind.DOCUMENTED, "Espressif ESP32 datasheet", notes="Program counter and running state require an emulator or hardware trace."),
            model_value("APP CPU · dual-core architecture documented · runtime state unavailable", EvidenceKind.DOCUMENTED, "ESP-IDF classic ESP32 startup guide", notes="The startup code releases the APP CPU; this twin did not observe it."),
        ),
        task_state=model_value("FreeRTOS task list unavailable", EvidenceKind.UNSUPPORTED, "No firmware or scheduler trace connected", confidence="unknown", notes="Task names, priorities, states, and stack data are not fabricated."),
        heap_state=model_value("Runtime heap and stack usage unavailable", EvidenceKind.UNSUPPORTED, "No firmware or heap trace connected", confidence="unknown"),
        memory_map=model_value(("IRAM", "DRAM", "DROM", "IROM", "RTC FAST", "RTC SLOW"), EvidenceKind.DOCUMENTED, "ESP-IDF memory types documentation", notes="Region names are documented; addresses, size, and runtime occupancy depend on chip and firmware configuration."),
        gpios=gpio_defaults,
        network_path=classic_esp32_network_path(),
        boot=BootModel(),
    )
