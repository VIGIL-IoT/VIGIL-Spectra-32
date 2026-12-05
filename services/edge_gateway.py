"""Loopback MQTT telemetry gateway for SPECTRA-32 software experiments."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import ipaddress
import json
import logging
import math
import os
import re
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

from services.hardware import list_serial_ports


LOGGER = logging.getLogger("spectra.edge_gateway")
TELEMETRY_TOPIC_FILTER = "spectra/+/telemetry"
MAX_TELEMETRY_BYTES = 4096
MAX_API_LIMIT = 500
MAX_DEVICES = 64
MAX_STORED_RECORDS = 100_000
COMMAND_BURST_THRESHOLD = 20
_DEVICE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z")
_BOOT_ID = re.compile(r"[0-9a-f]{32}\Z")
_NODE_VERSION = re.compile(r"[A-Za-z0-9._/-]{1,64}\Z")
_GIT_COMMIT = re.compile(r"(?:unknown|[0-9a-f]{7,40})\Z")
_CAPABILITIES = {"virtual-led", "mqtt-status", "command-counter"}
_TELEMETRY_FIELDS = {
    "schema_version",
    "device_id",
    "boot_id",
    "sequence",
    "uptime_s",
    "led",
    "mqtt_connected",
    "commands_applied",
    "runtime",
    "software_model_version",
    "git_commit",
    "capabilities",
}


class TelemetryValidationError(ValueError):
    """Raised when a message does not match the bounded telemetry contract."""


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON number: {value}")


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object field")
        result[key] = value
    return result


def validate_telemetry(topic: str, payload: bytes) -> dict[str, object]:
    """Validate topic identity and the complete version 1 virtual telemetry record."""
    if not isinstance(topic, str):
        raise TelemetryValidationError("topic must be text")
    topic_parts = topic.split("/")
    if len(topic_parts) != 3 or topic_parts[0] != "spectra" or topic_parts[2] != "telemetry":
        raise TelemetryValidationError("topic must use spectra/<device_id>/telemetry")
    topic_device_id = topic_parts[1]
    if not _DEVICE_ID.fullmatch(topic_device_id):
        raise TelemetryValidationError("topic contains an invalid device ID")
    if not isinstance(payload, bytes) or not 1 <= len(payload) <= MAX_TELEMETRY_BYTES:
        raise TelemetryValidationError("payload must contain 1 to 4096 bytes")

    try:
        value = json.loads(
            payload.decode("utf-8"),
            parse_constant=_reject_json_constant,
            object_pairs_hook=_unique_object,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise TelemetryValidationError("payload must be strict UTF-8 JSON without duplicate fields") from exc
    if not isinstance(value, dict) or set(value) != _TELEMETRY_FIELDS:
        raise TelemetryValidationError("payload fields do not match telemetry schema version 1")
    if type(value["schema_version"]) is not int or value["schema_version"] != 1:
        raise TelemetryValidationError("unsupported telemetry schema version")
    if value["device_id"] != topic_device_id:
        raise TelemetryValidationError("topic and payload device IDs do not match")
    if not isinstance(value["boot_id"], str) or not _BOOT_ID.fullmatch(value["boot_id"]):
        raise TelemetryValidationError("boot ID must be 32 lowercase hexadecimal characters")
    if type(value["sequence"]) is not int or not 1 <= value["sequence"] <= 2**63 - 1:
        raise TelemetryValidationError("sequence must be a positive integer")
    uptime = value["uptime_s"]
    if (
        isinstance(uptime, bool)
        or not isinstance(uptime, (int, float))
        or not math.isfinite(uptime)
        or uptime < 0
        or uptime > 10**9
    ):
        raise TelemetryValidationError("uptime_s must be a finite nonnegative number")
    if not isinstance(value["led"], str) or value["led"] not in {"ON", "OFF"}:
        raise TelemetryValidationError("led must be ON or OFF")
    if type(value["mqtt_connected"]) is not bool:
        raise TelemetryValidationError("mqtt_connected must be a boolean")
    if type(value["commands_applied"]) is not int or not 0 <= value["commands_applied"] <= 2**63 - 1:
        raise TelemetryValidationError("commands_applied must be a nonnegative integer")
    if value["runtime"] != "software-simulation":
        raise TelemetryValidationError("this gateway milestone accepts software-simulation records only")
    if not isinstance(value["software_model_version"], str) or not _NODE_VERSION.fullmatch(
        value["software_model_version"]
    ):
        raise TelemetryValidationError("software_model_version has an invalid format")
    if not isinstance(value["git_commit"], str) or not _GIT_COMMIT.fullmatch(value["git_commit"]):
        raise TelemetryValidationError("git_commit must be unknown or a hexadecimal commit ID")
    capabilities = value["capabilities"]
    if (
        not isinstance(capabilities, list)
        or len(capabilities) > len(_CAPABILITIES)
        or any(not isinstance(item, str) for item in capabilities)
        or len(capabilities) != len(set(capabilities))
        or not set(capabilities).issubset(_CAPABILITIES)
    ):
        raise TelemetryValidationError("capabilities must be unique known virtual-node capabilities")

    return dict(value)


def _timestamp(value: datetime | None = None) -> str:
    moment = value or datetime.now(timezone.utc)
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError("received_at must include a timezone")
    return moment.astimezone(timezone.utc).isoformat(timespec="microseconds")


class TelemetryStore:
    """Thread-safe SQLite registry and bounded history for validated telemetry."""

    def __init__(
        self,
        db_path: str | Path,
        *,
        max_records: int = MAX_STORED_RECORDS,
        command_rate_threshold_per_minute: int = COMMAND_BURST_THRESHOLD,
    ) -> None:
        if type(max_records) is not int or not 1 <= max_records <= MAX_STORED_RECORDS:
            raise ValueError(f"max_records must be between 1 and {MAX_STORED_RECORDS}")
        if type(command_rate_threshold_per_minute) is not int or command_rate_threshold_per_minute < 1:
            raise ValueError("command_rate_threshold_per_minute must be a positive integer")
        self._max_records = max_records
        self._command_rate_threshold_per_minute = command_rate_threshold_per_minute
        self._lock = threading.RLock()
        path = str(db_path)
        if path != ":memory:":
            database = Path(path).expanduser()
            database.parent.mkdir(parents=True, exist_ok=True)
            path = str(database)
        self._connection = sqlite3.connect(path, timeout=5, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA busy_timeout = 5000")
        if path != ":memory:":
            self._connection.execute("PRAGMA journal_mode = WAL")
        self._initialize()

    def _initialize(self) -> None:
        with self._lock, self._connection:
            self._connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS devices (
                    device_id TEXT PRIMARY KEY,
                    last_seen TEXT NOT NULL,
                    boot_id TEXT NOT NULL,
                    latest_sequence INTEGER NOT NULL,
                    capabilities_json TEXT NOT NULL,
                    latest_payload_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS boot_sessions (
                    device_id TEXT NOT NULL,
                    boot_id TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    active INTEGER NOT NULL,
                    PRIMARY KEY (device_id, boot_id)
                );
                CREATE TABLE IF NOT EXISTS telemetry (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT NOT NULL,
                    boot_id TEXT NOT NULL,
                    sequence INTEGER NOT NULL,
                    received_at TEXT NOT NULL,
                    commands_applied INTEGER NOT NULL,
                    payload_json TEXT NOT NULL,
                    UNIQUE (device_id, boot_id, sequence)
                );
                CREATE INDEX IF NOT EXISTS telemetry_device_time
                    ON telemetry (device_id, id DESC);
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT,
                    boot_id TEXT,
                    code TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    details_json TEXT NOT NULL,
                    received_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS alerts_device_time
                    ON alerts (device_id, id DESC);
                """
            )

    def close(self) -> None:
        with self._lock:
            self._connection.close()

    def ingest(
        self,
        topic: str,
        payload: bytes,
        *,
        received_at: datetime | None = None,
    ) -> dict[str, object]:
        record = validate_telemetry(topic, payload)
        timestamp = _timestamp(received_at)
        device_id = str(record["device_id"])
        boot_id = str(record["boot_id"])
        sequence = int(record["sequence"])
        commands_applied = int(record["commands_applied"])
        payload_json = json.dumps(record, separators=(",", ":"), allow_nan=False)
        alert: dict[str, object] | None = None

        with self._lock, self._connection:
            current = self._connection.execute(
                "SELECT * FROM devices WHERE device_id = ?", (device_id,)
            ).fetchone()
            elapsed_seconds: float | None = None
            if current is not None:
                previous_seen = datetime.fromisoformat(current["last_seen"])
                current_seen = datetime.fromisoformat(timestamp)
                elapsed_seconds = (current_seen - previous_seen).total_seconds()
                if elapsed_seconds <= 0:
                    alert = self._insert_alert(
                        device_id,
                        boot_id,
                        "STALE_RECEIPT_TIME",
                        "LOW",
                        "Gateway receive time did not advance for this device.",
                        {"previous_received_at": current["last_seen"], "received_at": timestamp},
                        timestamp,
                    )
                    return {"accepted": False, "device_id": device_id, "alert": alert}
            if current is None:
                registered = self._connection.execute("SELECT COUNT(*) FROM devices").fetchone()[0]
                if registered >= MAX_DEVICES:
                    alert = self._insert_alert(
                        device_id,
                        boot_id,
                        "DEVICE_CAPACITY_REACHED",
                        "MEDIUM",
                        f"Gateway device registry is full at {MAX_DEVICES} devices.",
                        {"capacity": MAX_DEVICES},
                        timestamp,
                    )
                    return {"accepted": False, "device_id": device_id, "alert": alert}
                self._connection.execute(
                    "INSERT INTO boot_sessions VALUES (?, ?, ?, 1)",
                    (device_id, boot_id, timestamp),
                )
            elif current["boot_id"] == boot_id:
                if sequence <= current["latest_sequence"]:
                    alert = self._insert_alert(
                        device_id,
                        boot_id,
                        "STALE_SEQUENCE",
                        "MEDIUM",
                        "A non-increasing telemetry sequence was received for the active boot session.",
                        {"received_sequence": sequence, "latest_sequence": current["latest_sequence"]},
                        timestamp,
                    )
                    return {"accepted": False, "device_id": device_id, "alert": alert}
            else:
                session = self._connection.execute(
                    "SELECT active FROM boot_sessions WHERE device_id = ? AND boot_id = ?",
                    (device_id, boot_id),
                ).fetchone()
                if session is not None and not session["active"]:
                    alert = self._insert_alert(
                        device_id,
                        boot_id,
                        "STALE_BOOT_SESSION",
                        "MEDIUM",
                        "Telemetry returned from a previously closed boot session.",
                        {"active_boot_id": current["boot_id"]},
                        timestamp,
                    )
                    return {"accepted": False, "device_id": device_id, "alert": alert}
                self._connection.execute(
                    "UPDATE boot_sessions SET active = 0 WHERE device_id = ? AND active = 1",
                    (device_id,),
                )
                self._connection.execute(
                    "INSERT OR REPLACE INTO boot_sessions VALUES (?, ?, ?, 1)",
                    (device_id, boot_id, timestamp),
                )
                self._prune_boot_sessions(device_id)

            if current is not None and current["boot_id"] == boot_id:
                previous = json.loads(current["latest_payload_json"])
                previous_commands = int(previous["commands_applied"])
                if commands_applied < previous_commands:
                    alert = self._insert_alert(
                        device_id,
                        boot_id,
                        "COMMAND_COUNTER_REGRESSION",
                        "MEDIUM",
                        "The command counter decreased without a new boot session.",
                        {"previous": previous_commands, "current": commands_applied},
                        timestamp,
                    )
                    return {"accepted": False, "device_id": device_id, "alert": alert}
                command_delta = commands_applied - previous_commands
                command_rate = command_delta * 60 / elapsed_seconds if elapsed_seconds else 0.0
                if command_rate > self._command_rate_threshold_per_minute:
                    alert = self._insert_alert(
                        device_id,
                        boot_id,
                        "COMMAND_RATE",
                        "MEDIUM",
                        f"Gateway observed {command_rate:.1f} modeled commands/min over {elapsed_seconds:.1f} s.",
                        {
                            "commands_delta": command_delta,
                            "elapsed_seconds": round(elapsed_seconds, 6),
                            "commands_per_minute": round(command_rate, 2),
                            "threshold_per_minute": self._command_rate_threshold_per_minute,
                            "timebase": "gateway_receive_time",
                        },
                        timestamp,
                    )
                elif sequence > current["latest_sequence"] + 1:
                    missing = sequence - current["latest_sequence"] - 1
                    alert = self._insert_alert(
                        device_id,
                        boot_id,
                        "SEQUENCE_GAP",
                        "INFO",
                        f"Gateway observed a gap of {missing} telemetry sequence(s).",
                        {"missing_sequences": missing},
                        timestamp,
                    )

            self._connection.execute(
                "INSERT INTO telemetry (device_id, boot_id, sequence, received_at, commands_applied, payload_json) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (device_id, boot_id, sequence, timestamp, commands_applied, payload_json),
            )
            self._connection.execute(
                "INSERT INTO devices (device_id, last_seen, boot_id, latest_sequence, capabilities_json, latest_payload_json) "
                "VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(device_id) DO UPDATE SET "
                "last_seen = excluded.last_seen, boot_id = excluded.boot_id, "
                "latest_sequence = excluded.latest_sequence, capabilities_json = excluded.capabilities_json, "
                "latest_payload_json = excluded.latest_payload_json",
                (
                    device_id,
                    timestamp,
                    boot_id,
                    sequence,
                    json.dumps(record["capabilities"], separators=(",", ":")),
                    payload_json,
                ),
            )
            self._prune_table("telemetry")

        return {"accepted": True, "device_id": device_id, "alert": alert}

    def record_rejection(
        self,
        topic: str,
        reason: str,
        *,
        received_at: datetime | None = None,
    ) -> None:
        topic_parts = topic.split("/") if isinstance(topic, str) else []
        device_id = topic_parts[1] if len(topic_parts) == 3 and _DEVICE_ID.fullmatch(topic_parts[1]) else None
        timestamp = _timestamp(received_at)
        with self._lock, self._connection:
            self._insert_alert(
                device_id,
                None,
                "INVALID_TELEMETRY",
                "LOW",
                "A telemetry message was rejected by schema validation.",
                {"topic": str(topic)[:128], "reason": str(reason)[:160]},
                timestamp,
            )

    def list_devices(self) -> list[dict[str, object]]:
        with self._lock:
            rows = self._connection.execute(
                "SELECT device_id, last_seen, boot_id, latest_sequence, capabilities_json, latest_payload_json "
                "FROM devices ORDER BY device_id"
            ).fetchall()
        return [
            {
                "device_id": row["device_id"],
                "last_seen": row["last_seen"],
                "boot_id": row["boot_id"],
                "latest_sequence": row["latest_sequence"],
                "capabilities": json.loads(row["capabilities_json"]),
                "latest": json.loads(row["latest_payload_json"]),
            }
            for row in rows
        ]

    def list_telemetry(
        self,
        *,
        limit: int = 100,
        device_id: str | None = None,
    ) -> list[dict[str, object]]:
        _validate_limit(limit)
        if device_id is not None and not _DEVICE_ID.fullmatch(device_id):
            raise ValueError("device_id has an invalid format")
        query = "SELECT received_at, payload_json FROM telemetry"
        parameters: list[object] = []
        if device_id is not None:
            query += " WHERE device_id = ?"
            parameters.append(device_id)
        query += " ORDER BY id DESC LIMIT ?"
        parameters.append(limit)
        with self._lock:
            rows = self._connection.execute(query, parameters).fetchall()
        return [
            {"received_at": row["received_at"], **json.loads(row["payload_json"])}
            for row in rows
        ]

    def list_alerts(self, *, limit: int = 100) -> list[dict[str, object]]:
        _validate_limit(limit)
        with self._lock:
            rows = self._connection.execute(
                "SELECT id, device_id, boot_id, code, severity, summary, details_json, received_at "
                "FROM alerts ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "alert_id": row["id"],
                "device_id": row["device_id"],
                "boot_id": row["boot_id"],
                "code": row["code"],
                "severity": row["severity"],
                "summary": row["summary"],
                "details": json.loads(row["details_json"]),
                "received_at": row["received_at"],
            }
            for row in rows
        ]

    def snapshot(self, *, limit: int = 100) -> dict[str, object]:
        _validate_limit(limit)
        return {
            "status": "ok",
            "source": "local-software-gateway",
            "generated_at": _timestamp(),
            "devices": self.list_devices(),
            "telemetry": self.list_telemetry(limit=limit),
            "alerts": self.list_alerts(limit=limit),
        }

    def _insert_alert(
        self,
        device_id: str | None,
        boot_id: str | None,
        code: str,
        severity: str,
        summary: str,
        details: dict[str, object],
        received_at: str,
    ) -> dict[str, object]:
        cursor = self._connection.execute(
            "INSERT INTO alerts (device_id, boot_id, code, severity, summary, details_json, received_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                device_id,
                boot_id,
                code,
                severity,
                summary[:240],
                json.dumps(details, separators=(",", ":"), allow_nan=False),
                received_at,
            ),
        )
        self._prune_table("alerts")
        return {
            "alert_id": int(cursor.lastrowid),
            "device_id": device_id,
            "boot_id": boot_id,
            "code": code,
            "severity": severity,
            "summary": summary[:240],
            "details": details,
            "received_at": received_at,
        }

    def _prune_table(self, table: str) -> None:
        if table not in {"telemetry", "alerts"}:
            raise ValueError("unsupported retention table")
        count = self._connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        if count > self._max_records:
            self._connection.execute(
                f"DELETE FROM {table} WHERE id NOT IN (SELECT id FROM {table} ORDER BY id DESC LIMIT ?)",
                (self._max_records,),
            )

    def _prune_boot_sessions(self, device_id: str) -> None:
        self._connection.execute(
            "DELETE FROM boot_sessions WHERE device_id = ? AND active = 0 AND boot_id NOT IN ("
            "SELECT boot_id FROM boot_sessions WHERE device_id = ? ORDER BY started_at DESC LIMIT 16)",
            (device_id, device_id),
        )


def _validate_limit(limit: int) -> None:
    if type(limit) is not int or not 1 <= limit <= MAX_API_LIMIT:
        raise ValueError(f"limit must be between 1 and {MAX_API_LIMIT}")


def make_api_handler(store: TelemetryStore) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        server_version = "SPECTRA-EdgeGateway/0.1"

        def log_message(self, format_string: str, *args: object) -> None:
            LOGGER.debug("HTTP " + format_string, *args)

        def _send_json(self, status: int, value: dict[str, object]) -> None:
            body = json.dumps(value, separators=(",", ":"), allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _query(self, allowed: set[str]) -> dict[str, str]:
            try:
                values = parse_qs(
                    urlsplit(self.path).query,
                    keep_blank_values=True,
                    strict_parsing=True,
                    max_num_fields=3,
                )
            except ValueError as exc:
                raise ValueError("invalid query string") from exc
            if not set(values).issubset(allowed) or any(len(items) != 1 for items in values.values()):
                raise ValueError("query contains an unknown or duplicate field")
            return {key: items[0] for key, items in values.items()}

        @staticmethod
        def _limit(query: dict[str, str]) -> int:
            raw = query.get("limit", "100")
            if not raw.isascii() or not raw.isdecimal():
                raise ValueError("limit must be a decimal integer")
            limit = int(raw)
            _validate_limit(limit)
            return limit

        def do_GET(self) -> None:
            path = urlsplit(self.path).path
            try:
                if path == "/healthz":
                    if self._query(set()):
                        raise ValueError("health endpoint does not accept query parameters")
                    self._send_json(200, {"status": "ok", "service": "spectra-edge-gateway"})
                elif path == "/api/v1/devices":
                    self._query(set())
                    self._send_json(200, {"devices": store.list_devices()})
                elif path == "/api/v1/telemetry":
                    query = self._query({"device_id", "limit"})
                    records = store.list_telemetry(
                        limit=self._limit(query),
                        device_id=query.get("device_id"),
                    )
                    self._send_json(200, {"telemetry": records})
                elif path == "/api/v1/alerts":
                    query = self._query({"limit"})
                    self._send_json(200, {"alerts": store.list_alerts(limit=self._limit(query))})
                elif path == "/api/v1/serial-ports":
                    self._query(set())
                    ports, error = list_serial_ports()
                    self._send_json(
                        200,
                        {"source": "gateway-host", "ports": ports, "error": error},
                    )
                elif path == "/api/v1/snapshot":
                    query = self._query({"limit"})
                    self._send_json(200, store.snapshot(limit=self._limit(query)))
                else:
                    self._send_json(404, {"error": "not found"})
            except ValueError as exc:
                self._send_json(400, {"error": str(exc)})
            except sqlite3.Error:
                LOGGER.exception("gateway database request failed")
                self._send_json(503, {"error": "gateway storage is unavailable"})

        def do_POST(self) -> None:
            self.send_response(405)
            self.send_header("Allow", "GET")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", "0")
            self.end_headers()

    return Handler


def create_api_server(store: TelemetryStore, port: int = 8090) -> ThreadingHTTPServer:
    if type(port) is not int or not 0 <= port <= 65535:
        raise ValueError("HTTP port must be zero or between 1 and 65535")
    server = ThreadingHTTPServer(("127.0.0.1", port), make_api_handler(store))
    server.daemon_threads = True
    return server


class MqttTelemetrySubscriber:
    """Reconnecting MQTT subscriber that validates and persists telemetry."""

    def __init__(self, host: str, port: int, store: TelemetryStore) -> None:
        if host not in {"127.0.0.1", "localhost", "::1"}:
            try:
                if not ipaddress.ip_address(host).is_loopback:
                    raise ValueError("MQTT host must be loopback for this software milestone")
            except ValueError as exc:
                if "loopback" in str(exc):
                    raise
                raise ValueError("MQTT host must be a loopback address") from exc
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError("MQTT port must be between 1 and 65535")
        self._host = host
        self._port = port
        self._store = store
        self._started = False
        self._client = mqtt.Client(
            callback_api_version=CallbackAPIVersion.VERSION2,
            client_id=f"spectra-edge-gateway-{uuid4().hex[:8]}",
            protocol=mqtt.MQTTv311,
        )
        self._client.reconnect_delay_set(min_delay=1, max_delay=30)
        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect
        self._client.on_message = self._on_message

    def start(self) -> None:
        if self._started:
            return
        self._client.connect_async(self._host, self._port, keepalive=30)
        self._client.loop_start()
        self._started = True

    def _on_connect(
        self,
        client: mqtt.Client,
        userdata: Any,
        flags: Any,
        reason_code: Any,
        properties: Any,
    ) -> None:
        del userdata, flags, properties
        if reason_code != 0:
            LOGGER.warning("MQTT gateway connection was rejected: %s", reason_code)
            return
        result, _message_id = client.subscribe(TELEMETRY_TOPIC_FILTER, qos=0)
        if result != mqtt.MQTT_ERR_SUCCESS:
            LOGGER.warning("could not subscribe to telemetry filter: code=%s", result)
        else:
            LOGGER.info("subscribed to local telemetry filter %s", TELEMETRY_TOPIC_FILTER)

    def _on_disconnect(
        self,
        client: mqtt.Client,
        userdata: Any,
        disconnect_flags: Any,
        reason_code: Any,
        properties: Any,
    ) -> None:
        del client, userdata, disconnect_flags, properties
        if reason_code != 0:
            LOGGER.warning("MQTT gateway disconnected: %s", reason_code)

    def _on_message(self, client: mqtt.Client, userdata: Any, message: Any) -> None:
        del client, userdata
        try:
            result = self._store.ingest(message.topic, message.payload)
        except TelemetryValidationError as exc:
            self._store.record_rejection(message.topic, str(exc))
            LOGGER.warning("rejected telemetry from topic %s: %s", message.topic[:128], exc)
            return
        except Exception:
            LOGGER.exception("telemetry could not be persisted from topic %s", message.topic[:128])
            return
        if not result["accepted"]:
            alert = result.get("alert")
            LOGGER.warning("gateway rejected stale telemetry: %s", alert)
        elif result.get("alert"):
            LOGGER.warning("gateway rule generated an alert: %s", result["alert"])

    def close(self) -> None:
        if not self._started:
            return
        self._client.disconnect()
        self._client.loop_stop()
        self._started = False


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the loopback-only SPECTRA-32 local telemetry gateway."
    )
    parser.add_argument("--http-port", type=int, default=8090)
    parser.add_argument("--mqtt-port", type=int, default=1883)
    parser.add_argument("--command-rate-threshold", type=int, default=COMMAND_BURST_THRESHOLD)
    parser.add_argument(
        "--db-path",
        default=os.environ.get(
            "SPECTRA_GATEWAY_DB",
            str(Path.home() / ".spectra-32" / "gateway.sqlite3"),
        ),
    )
    args = parser.parse_args(argv)
    for name in ("http_port", "mqtt_port"):
        if not 1 <= getattr(args, name) <= 65535:
            parser.error(f"--{name.replace('_', '-')} must be between 1 and 65535")
    if args.command_rate_threshold < 1:
        parser.error("--command-rate-threshold must be a positive integer")
    return args


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    store = TelemetryStore(
        args.db_path,
        command_rate_threshold_per_minute=args.command_rate_threshold,
    )
    try:
        server = create_api_server(store, args.http_port)
    except Exception:
        store.close()
        raise
    subscriber = MqttTelemetrySubscriber("127.0.0.1", args.mqtt_port, store)
    try:
        subscriber.start()
        LOGGER.info("local API available at http://127.0.0.1:%d/healthz", args.http_port)
        LOGGER.info("database path is %s", args.db_path)
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        LOGGER.info("stopping local Edge Gateway")
    finally:
        server.server_close()
        subscriber.close()
        store.close()


if __name__ == "__main__":
    main()
