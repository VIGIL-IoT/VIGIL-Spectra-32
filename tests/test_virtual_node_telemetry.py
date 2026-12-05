"""Telemetry contract tests for the software-only Virtual Node."""

from __future__ import annotations

import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import paho.mqtt.client as mqtt

from simulator.vulnerable.basic_node import TELEMETRY_TOPIC, MqttLink, VirtualNode


class VirtualNodeTelemetryTests(unittest.TestCase):
    def test_snapshot_has_stable_boot_identity_and_only_model_observations(self) -> None:
        node = VirtualNode()

        first = node.telemetry_snapshot(sequence=1)
        second = node.telemetry_snapshot(sequence=2)

        self.assertEqual(first["schema_version"], 1)
        self.assertEqual(first["device_id"], "device01")
        self.assertEqual(first["boot_id"], second["boot_id"])
        self.assertEqual(first["sequence"], 1)
        self.assertEqual(second["sequence"], 2)
        self.assertGreaterEqual(first["uptime_s"], 0)
        self.assertEqual(first["runtime"], "software-simulation")
        self.assertIn("virtual-led", first["capabilities"])
        self.assertNotIn("free_heap_bytes", first)
        self.assertNotIn("wifi_rssi_dbm", first)

    def test_publisher_emits_versioned_telemetry_without_changing_status_topic(self) -> None:
        node = VirtualNode()
        node.set_mqtt_connected(True)
        link = MqttLink(node, host="127.0.0.1", port=1883)
        try:
            with patch.object(
                link._client,
                "publish",
                return_value=SimpleNamespace(rc=mqtt.MQTT_ERR_SUCCESS),
            ) as publish:
                self.assertTrue(link.publish_telemetry())
                self.assertTrue(link.publish_telemetry())

            self.assertEqual(publish.call_count, 2)
            first_call = publish.call_args_list[0]
            self.assertEqual(first_call.args[0], TELEMETRY_TOPIC)
            first_payload = json.loads(first_call.args[1])
            second_payload = json.loads(publish.call_args_list[1].args[1])
            self.assertEqual(first_payload["sequence"], 1)
            self.assertEqual(second_payload["sequence"], 2)
            self.assertEqual(first_call.kwargs["qos"], 0)
            self.assertFalse(first_call.kwargs["retain"])
        finally:
            link.close()

    def test_telemetry_interval_must_be_positive(self) -> None:
        with self.assertRaises(ValueError):
            MqttLink(
                VirtualNode(),
                host="127.0.0.1",
                port=1883,
                telemetry_interval_seconds=0,
            )


if __name__ == "__main__":
    unittest.main()
