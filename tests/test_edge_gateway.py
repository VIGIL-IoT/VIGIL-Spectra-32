"""Schema, persistence, and rule tests for the local Edge Gateway."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import tempfile
import unittest
from pathlib import Path

from services.edge_gateway import TelemetryStore, TelemetryValidationError, validate_telemetry


def payload(
    *,
    device_id: str = "device01",
    boot_id: str = "0123456789abcdef0123456789abcdef",
    sequence: int = 1,
    commands_applied: int = 0,
    **updates: object,
) -> bytes:
    value: dict[str, object] = {
        "schema_version": 1,
        "device_id": device_id,
        "boot_id": boot_id,
        "sequence": sequence,
        "uptime_s": 5.25,
        "led": "OFF",
        "mqtt_connected": True,
        "commands_applied": commands_applied,
        "runtime": "software-simulation",
        "software_model_version": "virtual-node/0.4.0",
        "git_commit": "unknown",
        "capabilities": ["virtual-led", "mqtt-status", "command-counter"],
    }
    value.update(updates)
    return json.dumps(value, separators=(",", ":")).encode("utf-8")


class TelemetryValidationTests(unittest.TestCase):
    def test_accepts_matching_virtual_node_payload(self) -> None:
        record = validate_telemetry("spectra/device01/telemetry", payload())

        self.assertEqual(record["device_id"], "device01")
        self.assertEqual(record["sequence"], 1)
        self.assertEqual(record["runtime"], "software-simulation")

    def test_rejects_malformed_or_untrusted_payloads(self) -> None:
        invalid = (
            ("spectra/device02/telemetry", payload()),
            ("spectra/device01/telemetry", b"{"),
            ("spectra/device01/telemetry", payload(sequence=True)),
            ("spectra/device01/telemetry", payload(sequence=2**63)),
            ("spectra/device01/telemetry", payload(uptime_s=float("nan"))),
            ("spectra/device01/telemetry", payload(free_heap_bytes=32000)),
            ("spectra/device01/telemetry", payload(led="UNKNOWN")),
            ("spectra/device01/telemetry", payload(led={})),
            ("spectra/device01/telemetry", payload(capabilities=[{}])),
            ("spectra/device01/telemetry", payload(boot_id=42)),
            ("spectra/device01/telemetry", b" " * 4097),
        )
        for topic, raw in invalid:
            with self.subTest(topic=topic, payload_length=len(raw)):
                with self.assertRaises(TelemetryValidationError):
                    validate_telemetry(topic, raw)

    def test_rejects_nonstandard_json_number_constants(self) -> None:
        raw = payload().replace(b"5.25", b"NaN")

        with self.assertRaises(TelemetryValidationError):
            validate_telemetry("spectra/device01/telemetry", raw)


class TelemetryStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = TelemetryStore(Path(self.temp_dir.name) / "gateway.sqlite3", max_records=3)
        self.received_at = datetime(2026, 12, 5, tzinfo=timezone.utc)

    def tearDown(self) -> None:
        self.store.close()
        self.temp_dir.cleanup()

    def test_ingests_and_persists_device_history(self) -> None:
        result = self.store.ingest(
            "spectra/device01/telemetry",
            payload(sequence=1),
            received_at=self.received_at,
        )
        reopened = TelemetryStore(Path(self.temp_dir.name) / "gateway.sqlite3", max_records=3)
        try:
            devices = reopened.list_devices()
            history = reopened.list_telemetry(limit=10)
        finally:
            reopened.close()

        self.assertTrue(result["accepted"])
        self.assertEqual(devices[0]["device_id"], "device01")
        self.assertEqual(devices[0]["capabilities"], ["virtual-led", "mqtt-status", "command-counter"])
        self.assertEqual(history[0]["sequence"], 1)

    def test_rejects_stale_sequence_and_closed_boot_session(self) -> None:
        old_boot = "0123456789abcdef0123456789abcdef"
        new_boot = "fedcba9876543210fedcba9876543210"
        self.store.ingest("spectra/device01/telemetry", payload(boot_id=old_boot, sequence=2))
        stale_sequence = self.store.ingest(
            "spectra/device01/telemetry",
            payload(boot_id=old_boot, sequence=2),
        )
        self.assertFalse(stale_sequence["accepted"])
        self.assertEqual(stale_sequence["alert"]["code"], "STALE_SEQUENCE")

        self.store.ingest("spectra/device01/telemetry", payload(boot_id=new_boot, sequence=1))
        old_session = self.store.ingest(
            "spectra/device01/telemetry",
            payload(boot_id=old_boot, sequence=3),
        )
        self.assertFalse(old_session["accepted"])
        self.assertEqual(old_session["alert"]["code"], "STALE_BOOT_SESSION")

    def test_flags_command_rate_using_gateway_receive_time(self) -> None:
        self.store.ingest(
            "spectra/device01/telemetry",
            payload(sequence=1, commands_applied=0),
            received_at=self.received_at,
        )

        result = self.store.ingest(
            "spectra/device01/telemetry",
            payload(sequence=2, commands_applied=21),
            received_at=self.received_at + timedelta(seconds=5),
        )

        self.assertEqual(result["alert"]["code"], "COMMAND_RATE")
        self.assertIn("252.0", result["alert"]["summary"])
        self.assertEqual(result["alert"]["details"]["timebase"], "gateway_receive_time")
        self.assertEqual(self.store.list_alerts(limit=10)[0]["code"], "COMMAND_RATE")

    def test_command_rate_threshold_is_configurable(self) -> None:
        self.store.close()
        self.store = TelemetryStore(
            Path(self.temp_dir.name) / "gateway.sqlite3",
            max_records=3,
            command_rate_threshold_per_minute=300,
        )
        self.store.ingest(
            "spectra/device01/telemetry",
            payload(sequence=1, commands_applied=0),
            received_at=self.received_at,
        )

        result = self.store.ingest(
            "spectra/device01/telemetry",
            payload(sequence=2, commands_applied=21),
            received_at=self.received_at + timedelta(seconds=5),
        )

        self.assertIsNone(result["alert"])
        self.assertEqual(self.store.list_alerts(limit=10), [])

    def test_rejects_non_advancing_gateway_receive_time(self) -> None:
        self.store.ingest(
            "spectra/device01/telemetry",
            payload(sequence=1),
            received_at=self.received_at,
        )

        result = self.store.ingest(
            "spectra/device01/telemetry",
            payload(sequence=2),
            received_at=self.received_at,
        )

        self.assertFalse(result["accepted"])
        self.assertEqual(result["alert"]["code"], "STALE_RECEIPT_TIME")

    def test_bounds_persisted_telemetry_history(self) -> None:
        for sequence in range(1, 6):
            self.store.ingest(
                "spectra/device01/telemetry",
                payload(sequence=sequence),
                received_at=self.received_at + timedelta(seconds=sequence),
            )

        history = self.store.list_telemetry(limit=10)
        self.assertEqual(len(history), 3)
        self.assertEqual([row["sequence"] for row in history], [5, 4, 3])

    def test_invalid_payload_can_be_recorded_without_storing_telemetry(self) -> None:
        self.store.record_rejection("spectra/device01/telemetry", "invalid JSON", received_at=self.received_at)

        self.assertEqual(self.store.list_telemetry(limit=10), [])
        self.assertEqual(self.store.list_alerts(limit=10)[0]["code"], "INVALID_TELEMETRY")


if __name__ == "__main__":
    unittest.main()
