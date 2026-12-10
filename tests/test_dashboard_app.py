"""Streamlit UI smoke coverage for persisted state and interactive paths."""

from __future__ import annotations

import ast
from pathlib import Path
import importlib
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from data.device_state import STATE_SCHEMA_VERSION
from data.scenarios import SCENARIOS
from services.gateway_client import GatewayUnavailable


ROOT = Path(__file__).resolve().parents[1]
APP_PATH = ROOT / "simulator" / "dashboard" / "app.py"


class DashboardAppTests(unittest.TestCase):
    def assert_app_has_no_exceptions(self, app: AppTest) -> None:
        self.assertFalse([error.message for error in app.exception])

    def test_gateway_view_renders_local_data_and_handles_unavailable_gateway(self) -> None:
        snapshot = {
            "status": "ok",
            "source": "local-software-gateway",
            "generated_at": "2026-12-05T00:00:00.000+00:00",
            "devices": [
                {
                    "device_id": "device01",
                    "last_seen": "2026-12-05T00:00:00.000+00:00",
                    "boot_id": "0123456789abcdef0123456789abcdef",
                    "latest_sequence": 1,
                    "capabilities": ["virtual-led"],
                    "latest": {"runtime": "software-simulation", "software_model_version": "virtual-node/0.4.0"},
                }
            ],
            "telemetry": [
                {
                    "received_at": "2026-12-05T00:00:00.000+00:00",
                    "device_id": "device01",
                    "sequence": 1,
                    "uptime_s": 1.0,
                    "commands_applied": 0,
                    "led": "OFF",
                    "runtime": "software-simulation",
                }
            ],
            "alerts": [],
        }
        with patch("services.gateway_client.fetch_gateway_snapshot", return_value=snapshot):
            app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
            self.assertIn("Gateway", app.radio(key="active_view").options)
            app.radio(key="active_view").set_value("Gateway").run()
            self.assert_app_has_no_exceptions(app)
            self.assertTrue(any("SPECTRA-32 Edge Gateway" in element.value for element in app.markdown))

        with patch(
            "services.gateway_client.fetch_gateway_snapshot",
            side_effect=GatewayUnavailable("unavailable"),
        ):
            app.radio(key="active_view").set_value("Gateway").run()
            self.assert_app_has_no_exceptions(app)
            self.assertTrue(app.info)

    def test_execution_modes_render_without_crossing_state_boundaries(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        self.assert_app_has_no_exceptions(app)
        self.assertEqual(
            list(app.radio(key="execution_mode").options),
            ["SECURITY SIMULATION", "ESP32 BEHAVIORAL TWIN", "FIRMWARE EMULATION", "LIVE HARDWARE"],
        )
        original_event_count = len(app.session_state["device_state"]["events"])

        app.radio(key="execution_mode").set_value("ESP32 BEHAVIORAL TWIN").run()
        self.assert_app_has_no_exceptions(app)
        self.assertTrue(any("GPIO state" in element.value for element in app.markdown))
        self.assertTrue(any("Expected boot sequence" in element.value for element in app.markdown))
        self.assertIn("twin_selected_pin", app.session_state)
        self.assertFalse(any("THREAT MEDIUM" in element.value for element in app.markdown))

        app.radio(key="execution_mode").set_value("FIRMWARE EMULATION").run()
        self.assert_app_has_no_exceptions(app)
        self.assertTrue(any("cross-origin emulator console" in element.value for element in app.markdown))

        app.radio(key="execution_mode").set_value("LIVE HARDWARE").run()
        self.assert_app_has_no_exceptions(app)
        self.assertTrue(any("No firmware telemetry is read" in element.value for element in app.info))

        app.radio(key="execution_mode").set_value("SECURITY SIMULATION").run()
        self.assert_app_has_no_exceptions(app)
        self.assertTrue(any("THREAT MEDIUM" in element.value for element in app.markdown))
        self.assertEqual(len(app.session_state["device_state"]["events"]), original_event_count)

    def test_stale_session_and_all_primary_ui_paths(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30)
        app.session_state["device_state"] = {"mode": "Vulnerable"}
        app.session_state["active_view"] = "Old view"
        app.session_state["security_profile"] = "Old profile"
        app.session_state["simulation_scenario"] = "MQTT plaintext warning"
        app.session_state["simulation_mode_toggle"] = "old toggle value"
        app.session_state["component_picker"] = "OLD_GPIO"
        app.run()

        self.assert_app_has_no_exceptions(app)
        self.assertEqual(app.session_state["device_state"]["schema_version"], STATE_SCHEMA_VERSION)
        self.assertEqual(app.session_state["active_view"], "Console")
        self.assertEqual(app.session_state["simulation_scenario"], "MQTT without TLS")

        for view in ("Events", "Hardware", "Chaos Lab", "Console"):
            app.radio(key="active_view").set_value(view).run()
            self.assert_app_has_no_exceptions(app)

        component_options = list(app.selectbox(key="component_picker").options)
        for component in component_options:
            app.selectbox(key="component_picker").set_value(component).run()
            self.assert_app_has_no_exceptions(app)

        app.toggle(key="simulation_mode_toggle").set_value(True).run()
        for profile in ("Vulnerable", "Hardened"):
            app.radio(key="security_profile").set_value(profile).run()
            for scenario in SCENARIOS:
                app.selectbox(key="simulation_scenario").set_value(scenario).run()
                self.assert_app_has_no_exceptions(app)
                app.button(key="simulate_button").click().run()
                self.assert_app_has_no_exceptions(app)

        app.radio(key="active_view").set_value("Events").run()
        for severity in ("All", "HIGH", "MEDIUM", "INFO"):
            app.selectbox(key="event_severity_filter").set_value(severity).run()
            self.assert_app_has_no_exceptions(app)

        app.radio(key="active_view").set_value("Chaos Lab").run()
        self.assert_app_has_no_exceptions(app)
        self.assertEqual(len(app.selectbox(key="chaos_scenario").options), 8)
        app.selectbox(key="chaos_scenario").set_value("mqtt-broker-outage").run()
        app.radio(key="chaos_profile").set_value("Compare both").run()
        app.button(key="chaos_start").click().run()
        self.assertTrue(app.session_state["device_state"]["chaos"]["active"])
        app.session_state["device_state"]["chaos"]["started_at_monotonic"] -= 11
        app.run()
        self.assert_app_has_no_exceptions(app)
        chaos = app.session_state["device_state"]["chaos"]
        self.assertFalse(chaos["active"])
        self.assertEqual(set(chaos["result"]["profiles"]), {"Vulnerable", "Hardened"})
        app.button(key="chaos_reset").click().run()
        self.assert_app_has_no_exceptions(app)
        self.assertEqual(app.session_state["device_state"]["chaos"]["stage"], "IDLE")

    def test_sensor_trace_requires_explicit_attachment(self) -> None:
        app = AppTest.from_file(str(APP_PATH), default_timeout=20).run()
        app.radio(key="execution_mode").set_value("ESP32 BEHAVIORAL TWIN").run()
        self.assert_app_has_no_exceptions(app)
        self.assertTrue(any("No virtual sensor attached" in info.value for info in app.info))
        self.assertFalse(any("Generic I2C sensor" in markdown.value for markdown in app.markdown))

        app.button(key="twin_sensor_attach").click().run()
        self.assert_app_has_no_exceptions(app)
        self.assertTrue(any("Generic I2C sensor" in markdown.value for markdown in app.markdown))

    def test_fragment_refresh_intervals_stay_with_their_views(self) -> None:
        tree = ast.parse(APP_PATH.read_text(encoding="utf-8"))
        functions = {
            node.name: node
            for node in tree.body
            if isinstance(node, ast.FunctionDef)
        }

        def refresh_intervals(function_name: str) -> list[object]:
            return [
                keyword.value.value
                for decorator in functions[function_name].decorator_list
                if isinstance(decorator, ast.Call)
                and ast.unparse(decorator.func) == "st.fragment"
                for keyword in decorator.keywords
                if keyword.arg == "run_every" and isinstance(keyword.value, ast.Constant)
            ]

        self.assertEqual(refresh_intervals("render_chaos_lab"), [1])
        self.assertEqual(refresh_intervals("render_gateway_page"), ["2s"])

    def test_hot_deploy_refreshes_stale_module_apis(self) -> None:
        import data.device_state as device_state_module
        import data.scenarios as scenario_module

        del device_state_module.STATE_SCHEMA_VERSION
        del scenario_module.normalize_scenario
        try:
            app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
            self.assert_app_has_no_exceptions(app)
            self.assertEqual(app.session_state["device_state"]["schema_version"], STATE_SCHEMA_VERSION)
        finally:
            importlib.reload(device_state_module)
            importlib.reload(scenario_module)


if __name__ == "__main__":
    unittest.main()
