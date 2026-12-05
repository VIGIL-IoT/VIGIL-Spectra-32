# SPECTRA-32 Architecture

**Status:** current architecture, checked against the repository on 2026-12-05. The session-local security simulator and Chaos Lab remain implemented. This branch adds a local software Edge Gateway; ESP-IDF 6.1 builds the classic ESP32 reference in CI, but no physical board has been flashed or verified.

## System boundary

SPECTRA-32 has session-local Streamlit models, a separate loopback Python Virtual Node, a separate loopback Edge Gateway with SQLite, and a future ESP-IDF hardware path. Console and Chaos scenarios remain independent session models. The Gateway view reads telemetry through the local gateway API. No dashboard view sends MQTT commands to the node or controls physical firmware.

```mermaid
flowchart LR
  Browser[Browser] -->|UI interaction| App[Streamlit dashboard]
  App --> Session[Streamlit session state]
  Session --> Scenario[Scenario transition service]
  Scenario --> Session
  App --> Chaos[Chaos lifecycle service]
  Chaos --> ChaosSession[Session-local Chaos state]
  ChaosSession --> App
  App --> Board[Interactive SVG board component]
  App --> Chart[Session counters and chart]
  App -->|Gateway view read-only GET| GatewayAPI[Loopback gateway API]
  App --> Serial[Host USB serial discovery]
  User[Explicit Identify chip click] --> Esptool[esptool ROM chip-id probe]
  Serial --> User
  Esptool --> App

  subgraph Loopback software lab
    HttpClient[Local HTTP client] <--> Http[Python HTTP server]
    Publisher[Local MQTT publisher] --> Broker[Loopback Mosquitto]
    Broker --> Mqtt[MqttLink in Python node]
    Http <--> State[VirtualNode state]
    Mqtt <--> State
    State --> Publisher
    Broker -->|spectra/device01/telemetry| Subscriber[Gateway MQTT subscriber]
    Subscriber --> Validator[Versioned schema validation and gateway rules]
    Validator --> Store[Bounded SQLite registry, telemetry, and alerts]
    Store --> GatewayAPI
  end

  subgraph Future hardware path: board behavior unverified
    Firmware[ESP-IDF vulnerable reference firmware] -->|Wi-Fi| LabAP[Isolated lab AP]
    LabAP --> LabBroker[Lab MQTT broker]
    LabAP --> DeviceHTTP[Device HTTP server]
  end
```

Console and Chaos values remain sample or session-only values. The separate Gateway view displays records from the Python Virtual Node through the local Edge Gateway and labels them as software-model telemetry. They are not measurements from an ESP32. There is no browser-to-node command path.

## Components and source map

| Component | Source | Responsibility | Current status |
|---|---|---|---|
| Streamlit application | `simulator/dashboard/app.py` | Navigation, security profile and scenario controls, component details, metrics, event list, chart, and hardware page | Implemented; AppTest smoke coverage |
| Session state | `data/device_state.py` | Versioned sample state, board pins, sample event | Implemented; values are illustrative |
| Scenario catalog | `data/scenarios.py` | Scenario labels, descriptions, profile outcomes, legacy widget-label migration | Implemented |
| Scenario transitions | `services/simulator.py` | Mutates only the session model and retains at most 60 events | Implemented; deterministic simulation |
| Chaos scenario catalog | `data/chaos_scenarios.py` | Eight scenario descriptions and explicit per-profile milestone plans | Implemented; deterministic and simulation-only |
| Chaos session state | `data/chaos_state.py` | Versioned, structured lifecycle, profile, status, timeline, and metric state | Implemented; nested under versioned `DeviceState` |
| Chaos transitions | `services/chaos_simulator.py` | Advances milestones, dependency state, deterministic packet-loss outcomes, and modeled metrics | Implemented; no sleeping or external side effects |
| Board reference | `data/board_definition.py`, `components/board.py`, `components/board_component/index.html` | Pin metadata and accessible selectable SVG board | Implemented; representative DevKit-style layout |
| Host chip identification | `services/hardware.py` | Lists serial ports and runs an explicit esptool ROM `chip-id` probe | Implemented; local-host only, no flash write/erase command |
| Standalone Virtual Node | `simulator/vulnerable/basic_node.py` | Virtual LED state, HTTP API, MQTT command/status, and periodic versioned software telemetry | HTTP routes and loopback MQTT flow have tests; telemetry reports no hardware-only measurements |
| Edge Gateway | `services/edge_gateway.py` | Validates loopback MQTT telemetry, registers software nodes, stores bounded SQLite history, applies explainable sequence and command-rate rules, and serves a read-only API | Unit and API coverage; broker-backed path runs in CI; physical telemetry is not accepted in this milestone |
| Gateway dashboard client | `services/gateway_client.py`, `simulator/dashboard/app.py` | Fetches a bounded local snapshot and renders telemetry, history, CSV export, and rule alerts | AppTest coverage; reports unavailable when the local service is absent |
| Broker configuration | `lab/simulation/mosquitto.conf` | Anonymous broker bound to `127.0.0.1` for desktop simulation | Implemented; requires Mosquitto to run |
| ESP-IDF reference | `firmware/vulnerable/basic-node/` | Classic ESP32 station, HTTP LED endpoints, MQTT client, configurable LED GPIO | ESP-IDF 6.1 CI build passes; physical behavior unverified |
| Experiment protocols | `experiments/`, `docs/research/` | EXP-01 replay, EXP-02 behavioral Chaos Lab, and separate T800 reproduction | Protocols only; no physical or research runs recorded |
| Pages diagram | `.github/workflows/deploy-workflow-page.yml`, `docs/site/workflow/` | Builds and publishes a static workflow diagram with an explicit file allowlist | Workflow defined; deployment after the latest source change was not run in this audit |

## Streamlit scenario flow

```mermaid
sequenceDiagram
  actor User
  participant UI as Streamlit UI
  participant State as Session state
  participant Model as Scenario service
  User->>UI: Choose profile and scenario
  UI->>State: Store widget values
  User->>UI: Click Run simulation
  UI->>Model: apply one deterministic transition
  Model->>State: Update counters, virtual GPIO, event, and path
  UI->>State: Read session snapshot
  UI-->>User: Render board, counters, chart, and event log
  Note over UI,Model: No broker, API, radio, firmware, or physical GPIO call
```

The dashboard's **Hardened** option is a comparison profile in `services/simulator.py`. It changes modeled policy flags and event outcomes; it does not install or exercise a real defense. `MQTT without TLS`, replay, authentication, rate, OTA, and debug scenarios likewise update only this session state.

## Chaos Lab flow

```mermaid
sequenceDiagram
  actor User
  participant UI as Chaos Lab fragment
  participant State as Versioned Chaos session state
  participant Model as services/chaos_simulator.py
  participant Catalog as data/chaos_scenarios.py
  User->>UI: Select fault, profile, and bounded parameters
  User->>UI: Start experiment
  UI->>Model: start_experiment(..., monotonic start)
  UI->>Model: advance_experiment(elapsed simulated seconds)
  Model->>Catalog: Read deterministic profile milestones
  Model->>State: Update status, timeline, and metrics
  UI-->>User: Board path, availability trace, comparison, and events
  Note over UI,Model: st.fragment(run_every=1) advances without sleep or external effects
```

The Chaos engine is separate from `services/simulator.py`. Each catalog entry provides a fixed ten-second lifecycle for Vulnerable and Hardened profiles. The browser-session fragment passes elapsed seconds into the transition service; tests pass logical elapsed time directly. The board receives logical path identifiers for highlighting, while GPIO and pin metadata remain unchanged. The model never stops a process, changes a radio/network, contacts a broker, opens serial, writes firmware, or drives a pin.

## Standalone software node

The optional node process binds its HTTP server to `127.0.0.1` and its MQTT client connects to `127.0.0.1:<port>`. The default broker configuration listens only on loopback. The HTTP handlers accept `GET /`, `GET /api/state`, and a bounded `POST /api/led` form with exactly one `state=on` or `state=off` value. MQTT accepts `ON` and `OFF` on `spectra/device01/cmd`, publishes the legacy state string to `spectra/device01/status`, and periodically publishes the versioned software-only record to `spectra/device01/telemetry`.

```mermaid
flowchart LR
  Http[HTTP request] --> Handler[Validated route and form]
  Handler -->|state on/off| Node[VirtualNode with lock]
  Cli[MQTT publisher] --> Broker[127.0.0.1:1883 Mosquitto]
  Broker -->|ON/OFF| Mqtt[MqttLink callback]
  Mqtt --> Node
  Node -->|virtual state snapshot| Handler
  Node -->|status ON/OFF| Mqtt
  Mqtt --> Broker
```

The model is application-level behavior simulation, not ESP32 emulation. It does not model Wi-Fi, lwIP, timing, processor load, memory, flash, or power.

## Local Edge Gateway

The gateway subscribes to `spectra/+/telemetry` on the local broker. It accepts only strict UTF-8 JSON schema version 1, requires the topic device ID to match the payload, rejects unknown fields and out-of-range values, and caps each payload at 4096 bytes. The current schema describes only the Python Virtual Node: software runtime, model version, optional Git commit, boot identity, sequence, uptime, virtual LED state, MQTT state, command count, and declared virtual capabilities. It does not claim firmware version, Wi-Fi RSSI, heap, CPU, sensor, or physical GPIO measurements.

SQLite persists a registry, telemetry history, boot sessions, and explainable alerts. Telemetry and alert history are each limited to 100,000 records, the registry accepts up to 64 device IDs, and at most 16 boot sessions per device are retained. `SPECTRA_GATEWAY_DB` or `--db-path` selects the local database; the default is outside the repository under the user's home data directory.

The read-only HTTP API binds to `127.0.0.1:8090`. It exposes `/healthz`, `/api/v1/devices`, `/api/v1/telemetry`, `/api/v1/alerts`, `/api/v1/serial-ports`, and `/api/v1/snapshot`. The serial endpoint lists ports on the gateway host only; it does not open a port or probe a chip. The Streamlit Gateway view polls the snapshot, displays latest records and historical values, and exports CSV. It has no write route and does not send MQTT commands.

Gateway rules flag stale sequences, previously closed boot sessions, telemetry sequence gaps, command-counter regression, invalid payloads, registry capacity, and a configurable command-rate heuristic. Command rate uses gateway receive timestamps and counter deltas, with a default threshold of 20 commands per minute. A 5-second telemetry interval makes that estimate coarse. Alerts are not confirmed attacks, replay prevention, or a validated IDS result.

## Hardware discovery and future firmware

The **Hardware** view enumerates serial ports on the machine running the Streamlit Python process. Port enumeration does not open/reset the board. Only after a user selects **Identify chip** does the server run `python -m esptool --port <selected-port> --baud 115200 --no-stub chip-id`. The result classifies classic ESP32 targets as supported and other Espressif chips as unsupported in this milestone. This identification call may reset a board but contains no flash-write or erase operation. A Streamlit Cloud server cannot see USB devices attached to a user's computer.

The ESP-IDF reference firmware is a separate implementation path. It joins a configured isolated WPA2 lab network, serves unauthenticated HTTP endpoints, connects to an unauthenticated MQTT broker, and controls a configured low-voltage LED GPIO. The pinned ESP-IDF 6.1 CI workflow compiles the classic `esp32` target and resolves the checked-in component lock. The firmware has no application authentication, HTTPS, MQTT credentials/TLS, replay defense, or signed OTA implementation. Those missing controls are deliberate in the vulnerable baseline and make it unsafe for an untrusted network. It has not been flashed or hardware-verified.

## Deployment view

| Deployment | What runs there | Network/hardware boundary |
|---|---|---|
| Local console | Python, pinned Streamlit dependencies, browser UI | `.streamlit/config.toml` binds the server to loopback; local serial discovery sees this host only |
| Local console and Gateway view | Python, Streamlit, optional node, Mosquitto, and gateway | Gateway view reads the local loopback API; no dashboard MQTT command route exists |
| Streamlit Community Cloud | Session models and hosted UI | Cloud host cannot reach a user's local gateway or USB board; Gateway view shows unavailable |
| Optional desktop lab | Python Virtual Node, Edge Gateway, SQLite, and Mosquitto | Broker and both HTTP services are configured for loopback in the software-only milestone |
| Future hardware lab | ESP-IDF firmware, isolated AP, broker, host | CI build passes; physical device and lab behavior are not yet validated; see `lab/README.md` and `docs/SAFETY_AND_DATA.md` |
| Workflow diagram site | Static files assembled by GitHub Actions and GitHub Pages | Explicit allowlist only; not the simulator or a hardware control surface |

## Trust boundaries and protocol facts

- The vulnerable Python service and firmware accept unauthenticated virtual/physical LED commands by design. Keep the desktop broker on loopback and the future broker on a dedicated lab-only interface.
- Console and Chaos browser actions change only Streamlit session models. The Gateway view makes read-only local API requests and sends no attack traffic or device commands.
- Host USB discovery is distinct from browser Web Serial. It runs on the Python host and chip identification requires an explicit action.
- The dashboard's profile flags are not measurements, and its chart is not a hardware sensor plot.
- Chaos Lab's service status, availability, operation counts, retries, recovery times, and resilience score are deterministic model outputs. They are not ESP32 or network measurements.
- Chaos state is independent of the security-event state machine. A fault experiment cannot mutate console node counters or send commands to the virtual node.
- The Gateway API and local broker have no authentication or TLS. Loopback binding is the current boundary; do not expose either service on a LAN or public interface.
- MQTT gateway telemetry is validated but not authenticated. Sequence alerts and the command-rate heuristic do not provide cryptographic replay protection or a confirmed attack classification.

## Related design records

- [Requirements and scope](requirements.md)
- [Implementation and experiment methodology](methodology.md)
- [Traceability matrix](traceability.md)
- [Known limitations](limitations.md)
- [ADR-001: Keep the software behavior model separate from firmware](decisions/ADR-001-software-model-boundary.md)
- [ADR-002: Keep dashboard security scenarios session-local](decisions/ADR-002-session-local-scenarios.md)
- [ADR-003: Identify chips through an explicit host-side esptool probe](decisions/ADR-003-host-chip-identification.md)
- [ADR-004: Keep Chaos Lab a deterministic behavioral simulation](decisions/ADR-004-chaos-lab-simulation-boundary.md)
- [Chaos Lab model and metrics](CHAOS_LAB.md)
- [EXP-02: Chaos resilience behavioral protocol](../experiments/EXP-02-chaos-resilience/README.md)
