# SPECTRA-32 Local Edge Gateway Design

**Status:** implementation scope for the `feat/spectra-edge-iot` software milestone.

## Intent

Connect the existing local Python Virtual Node to a local gateway so telemetry can be validated, stored, queried, and reviewed from Streamlit. This is the first end-to-end software slice of the larger Edge IoT brief. It must keep the existing session simulator independent and must not imply physical ESP32 telemetry.

## Goals

- Publish a versioned, bounded telemetry schema from the existing Python Virtual Node.
- Consume only that schema from a loopback MQTT broker and persist it in SQLite.
- Expose loopback-only read endpoints for health, device registry, telemetry, alerts, and host serial-port inventory.
- Provide explainable gateway alerts for invalid, duplicate, stale, or excessive command telemetry.
- Show actual local gateway data in a distinct Streamlit view, with clear source and availability labels.
- Export displayed telemetry as CSV without introducing cloud dependencies.
- Preserve existing MQTT command/status topics and deterministic dashboard behavior.

## Non-goals

- ESP-IDF telemetry firmware, Live Hardware command delivery, TLS provisioning, signed OTA, or eFuse changes.
- TinyML, physical sensors, hardware benchmarks, and effectiveness claims.
- Connecting Streamlit Community Cloud to a user's local USB ports or services.
- Exposing the unauthenticated gateway beyond loopback.

## Approaches

1. **In-process Streamlit MQTT and SQLite.** Fewer processes, but reruns and hosted deployment make device lifecycle and local access ambiguous.
2. **Standalone loopback gateway with a read-only local API.** Reuses the current MQTT node and dependencies, isolates service lifecycle, supports durable history, and lets local Streamlit consume the same API. This is the selected approach under the request to proceed autonomously.
3. **Firmware-first ESP32 agent.** Closest to hardware, but physical validation is unavailable and the current firmware has no structured telemetry contract. Defer it until the software schema and ownership boundaries are stable.

## Architecture and interfaces

- `simulator/vulnerable/basic_node.py` retains `spectra/device01/status` and adds `spectra/device01/telemetry` with schema version, device ID, boot ID, sequence, uptime, virtual LED state, MQTT state, command count, software runtime label, software model version, Git commit provenance, and declared virtual capabilities. It reports no firmware version or hardware-only metrics.
- `services/edge_gateway.py` validates bounded UTF-8 JSON, consumes `spectra/+/telemetry`, records local receipt time, applies simple explainable rules, and serves the read API.
- SQLite stores the device registry, telemetry rows, and alerts with a bounded retention policy. The default database path is outside the repository and may be overridden by an environment variable or CLI option.
- The command-rate heuristic uses gateway receive-time deltas and the Virtual Node's command counter, with a configurable default threshold of 20 commands per minute. The sampling interval makes the estimate coarse. An alert is a signal for review, not a confirmed attack.
- `GET /healthz`, `GET /api/v1/devices`, `GET /api/v1/telemetry`, `GET /api/v1/alerts`, and `GET /api/v1/serial-ports` are served on `127.0.0.1` only. Query limits and payload sizes are bounded. No write route is provided.
- The Streamlit Gateway view fetches the API server-side, reports the source as local software, distinguishes unavailable from empty, and never claims that stored records came from a physical board.

## Safety and trust boundaries

The existing Python node and Mosquitto broker remain unauthenticated vulnerable lab components. Keep them on loopback. The gateway does not bridge Streamlit controls to MQTT commands. Invalid telemetry is rejected and recorded only as a bounded gateway alert. The serial endpoint enumerates host ports only; it does not open, reset, identify, or flash a device.

## Verification

Unit tests cover schema validation, size/type bounds, persistence, registry updates, retention, alert rules, endpoint query limits, and missing gateway behavior in the dashboard. Existing tests cover regression of the Virtual Node, simulation, hardware view, and Chaos Lab. MQTT integration runs against local Mosquitto when available and remains required in hosted CI. No firmware build or physical-device result is claimed for this milestone.

## Deferred capabilities

Firmware Edge Agent, live serial telemetry protocol, authenticated TLS and command envelopes, device-side IDS, cross-device correlation, resilience integration backend, TinyML pipeline, measured experiments, and hardware-in-the-loop testing remain separate milestones. Each needs its own protocol and verification evidence.
