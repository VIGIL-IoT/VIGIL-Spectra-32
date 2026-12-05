# Plan: Local SPECTRA-32 Edge Gateway

**Spec:** [Local Edge Gateway design](../specs/2026-12-05-edge-gateway-design.md)
**Branch:** `feat/spectra-edge-iot`
**Base:** `7781e11`
**Execution:** Native implementation by the primary agent, as the user requested autonomous execution.

## Scope

Deliver a software-only vertical slice: Virtual Node telemetry to loopback MQTT, validated gateway ingestion to bounded SQLite, read-only local API, and a Streamlit view with truthful source labels. Physical firmware, hardened cryptography, and TinyML are deferred and documented.

## Files and responsibilities

- `simulator/vulnerable/basic_node.py`: boot identity, uptime, sequence, and periodic versioned telemetry while preserving legacy status messages.
- `services/edge_gateway.py`: payload validation, SQLite registry/history/alerts, loopback MQTT consumer, read-only HTTP API, and CLI entrypoint.
- `simulator/dashboard/app.py` and `services/gateway_client.py`: local API client and Gateway view.
- `tests/test_edge_gateway.py`, `tests/test_gateway_client.py`, and existing focused tests: schema, storage, API, MQTT, and dashboard regression coverage.
- `README.md`, `docs/architecture.md`, `docs/ROADMAP.md`, `docs/limitations.md`, and `lab/README.md`: startup, data boundary, maturity, and deferred work.

## Tasks

### 1. Telemetry contract and Virtual Node publisher

- Add tests for stable boot identity, increasing sequence, bounded schema, and existing status topic compatibility.
- Run the targeted test first and observe the expected failure.
- Implement only model-observable fields, software model version provenance, and periodic MQTT telemetry with a configurable positive interval.
- Run Virtual Node tests and `tests/test_node_mqtt.py` when Mosquitto is installed.

### 2. Gateway validation, persistence, and rules

- Add tests for valid/invalid payloads, wrong topic identity, malformed JSON, payload size, duplicate/out-of-order sequence, boot changes, receive-time ordering, command-rate alerts, and retention.
- Verify tests fail before implementation.
- Implement the validator, SQLite store, registry, bounded history, and explainable gateway alert rules.
- Run `python -m unittest tests.test_edge_gateway -v`.

### 3. MQTT service and read-only API

- Test loopback API health, device/history/alert/serial responses, invalid query limits, 404 behavior, and no write routes.
- Implement the MQTT subscriber and HTTP handlers on `127.0.0.1`, with configurable ports and database path.
- Run gateway API tests and existing MQTT integration tests where the local broker exists.

### 4. Streamlit Gateway view

- Add AppTest cases for normal data, empty history, and API unavailable state.
- Implement a server-side standard-library HTTP client with timeouts and bounded responses, then add the view and CSV export.
- Run dashboard tests and relevant AppTests for all existing views.

### 5. Documentation, qualification, and delivery

- Update quick start, architecture, roadmap, limitations, and lab safety instructions for separate processes and loopback boundaries.
- Run `python tools/verify.py`; inspect `git diff --check`, changed-file list, and repository personal-path and em-dash scans.
- Commit validated logical changes on the feature branch, push it, verify hosted CI, and open a draft pull request against `main`.

## Review focus

- Telemetry topic identity must match the device ID inside the bounded payload.
- SQLite operations from MQTT and HTTP threads must be serialized safely.
- An untrusted or malformed payload must never crash the MQTT loop or HTTP handler.
- Limits must reject malformed values rather than silently widening resource usage.
- The Streamlit app must continue to work when the gateway process is absent or running on Streamlit Cloud.

## Explicit gaps after this plan

The wider prompt requests firmware integration, live hardware telemetry, hardened communications, device-level IDS, TinyML, hardware validation, and broader experiment evidence. Those remain unimplemented by design until the software contract is reviewed and hardware is available. Do not mark them implemented.
