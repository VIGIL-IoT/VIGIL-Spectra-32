"""Read-only loopback API and MQTT callback tests for the Edge Gateway."""

from __future__ import annotations

import json
import sqlite3
from types import SimpleNamespace
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

from services.edge_gateway import (
    MqttTelemetrySubscriber,
    TelemetryStore,
    create_api_server,
)


def payload() -> bytes:
    return json.dumps(
        {
            "schema_version": 1,
            "device_id": "device01",
            "boot_id": "0123456789abcdef0123456789abcdef",
            "sequence": 1,
            "uptime_s": 1.0,
            "led": "OFF",
            "mqtt_connected": True,
            "commands_applied": 0,
            "runtime": "software-simulation",
            "software_model_version": "virtual-node/0.4.0",
            "git_commit": "unknown",
            "capabilities": ["virtual-led", "mqtt-status", "command-counter"],
        },
        separators=(",", ":"),
    ).encode("utf-8")


class EdgeGatewayApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.store = TelemetryStore(":memory:")
        self.server = create_api_server(self.store, port=0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=1)
        self.store.close()

    def request(self, path: str, method: str = "GET") -> tuple[int, dict[str, object], dict[str, str]]:
        request = Request(self.base_url + path, method=method)
        try:
            with urlopen(request, timeout=2) as response:
                return response.status, json.load(response), dict(response.headers.items())
        except HTTPError as response:
            with response:
                body = response.read()
            value = json.loads(body) if body else {}
            return response.code, value, dict(response.headers.items())

    def test_binds_to_loopback_and_serves_health_and_snapshot(self) -> None:
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        self.store.ingest("spectra/device01/telemetry", payload())

        status, health, headers = self.request("/healthz")
        snapshot_status, snapshot, _ = self.request("/api/v1/snapshot?limit=10")

        self.assertEqual(status, 200)
        self.assertEqual(health["service"], "spectra-edge-gateway")
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(snapshot_status, 200)
        self.assertEqual(snapshot["source"], "local-software-gateway")
        self.assertEqual(snapshot["devices"][0]["device_id"], "device01")
        self.assertEqual(snapshot["telemetry"][0]["sequence"], 1)

    def test_rejects_invalid_query_limits_unknown_and_duplicate_parameters(self) -> None:
        for path in (
            "/api/v1/telemetry?limit=0",
            "/api/v1/telemetry?limit=501",
            "/api/v1/telemetry?limit=1&limit=2",
            "/api/v1/telemetry?unexpected=1",
        ):
            with self.subTest(path=path):
                status, value, _ = self.request(path)
                self.assertEqual(status, 400)
                self.assertIn("error", value)

    def test_allows_only_read_routes(self) -> None:
        status, _, _ = self.request("/api/v1/telemetry", method="POST")
        missing_status, _, _ = self.request("/api/v1/not-found")

        self.assertEqual(status, 405)
        self.assertEqual(missing_status, 404)

    def test_serial_inventory_is_read_only_and_identified_as_gateway_host(self) -> None:
        ports = [{"device": "COM4", "description": "USB serial", "vendor_id": 1234, "product_id": 5678}]
        with patch("services.edge_gateway.list_serial_ports", return_value=(ports, None)):
            status, value, _ = self.request("/api/v1/serial-ports")

        self.assertEqual(status, 200)
        self.assertEqual(value["source"], "gateway-host")
        self.assertEqual(value["ports"], ports)

    def test_database_failure_returns_service_unavailable_without_details(self) -> None:
        with self.assertLogs("spectra.edge_gateway", level="ERROR"):
            with patch.object(
                self.store,
                "list_devices",
                side_effect=sqlite3.OperationalError("disk detail"),
            ):
                status, value, _ = self.request("/api/v1/devices")

        self.assertEqual(status, 503)
        self.assertEqual(value, {"error": "gateway storage is unavailable"})


class MqttTelemetrySubscriberTests(unittest.TestCase):
    def setUp(self) -> None:
        self.store = TelemetryStore(":memory:")

    def tearDown(self) -> None:
        self.store.close()

    def test_message_callback_persists_valid_telemetry(self) -> None:
        subscriber = MqttTelemetrySubscriber("127.0.0.1", 1883, self.store)
        message = SimpleNamespace(topic="spectra/device01/telemetry", payload=payload())

        subscriber._on_message(None, None, message)

        self.assertEqual(len(self.store.list_telemetry()), 1)
        subscriber.close()

    def test_message_callback_records_schema_rejections(self) -> None:
        subscriber = MqttTelemetrySubscriber("127.0.0.1", 1883, self.store)
        message = SimpleNamespace(topic="spectra/device01/telemetry", payload=b"bad")

        with self.assertLogs("spectra.edge_gateway", level="WARNING"):
            subscriber._on_message(None, None, message)

        self.assertEqual(self.store.list_telemetry(), [])
        self.assertEqual(self.store.list_alerts()[0]["code"], "INVALID_TELEMETRY")
        subscriber.close()

    def test_refuses_non_loopback_mqtt_host(self) -> None:
        with self.assertRaises(ValueError):
            MqttTelemetrySubscriber("192.0.2.10", 1883, self.store)


if __name__ == "__main__":
    unittest.main()
