# SPECTRA-32

**A VIGIL-IoT Project** · **Security Platform for Embedded Cyber Threat Research & Analysis**

SPECTRA-32 is VIGIL-IoT's experimental attack-and-defense testbed for studying IoT vulnerabilities, secure communication, and cyber-physical resilience. Its research loop is **Build → Attack → Observe → Defend → Measure**. Experiments are limited to project-owned systems or explicitly authorized lab environments.

[![Experiment workflow](https://img.shields.io/github/actions/workflow/status/VIGIL-IoT/VIGIL-Spectra-32/deploy-workflow-page.yml?branch=main&label=Experiment%20workflow&logo=githubpages)](https://vigil-iot.github.io/VIGIL-Spectra-32/)
[![Latest release](https://img.shields.io/github/v/release/VIGIL-IoT/VIGIL-Spectra-32?display_name=tag)](https://github.com/VIGIL-IoT/VIGIL-Spectra-32/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[Open the interactive research workflow →](https://vigil-iot.github.io/VIGIL-Spectra-32/) · [Third-party notices](THIRD_PARTY_NOTICES.md)

## Status

| Area | Status |
|---|---|
| Streamlit console | Four explicit execution modes: Security Simulation, ESP32 Behavioral Twin, Firmware Emulation, and Live Hardware |
| ESP32 Behavioral Twin | Evidence-tagged classic ESP32 boot, GPIO, sensor-path, network, memory, and peripheral capability view; no live runtime measurements are fabricated |
| Firmware Emulation | Official Espressif ESP-EMU browser page embedded with a direct-link fallback; firmware and runtime stay in the browser, outside SPECTRA's state feed |
| Edge Gateway | Loopback MQTT ingestion, validated software telemetry, bounded SQLite history, read-only local API, and a separate Streamlit Gateway view |
| Chaos Lab | Deterministic 10-second failure and recovery simulations, with Vulnerable/Hardened comparison and modeled metrics |
| Python virtual node | HTTP/virtual LED routes and MQTT command/status flow; emits versioned software-model telemetry without hardware-only metrics |
| USB chip discovery | Host-side serial discovery and explicit esptool chip-ID probe; physical probe not recorded |
| ESP-IDF firmware | Vulnerable classic ESP32 reference builds in ESP-IDF 6.1 CI; physical board validation not recorded |
| Research experiments | EXP-01 replay and T800 protocols remain plans; EXP-02 is a tested behavioral simulation protocol; no physical runs or measured results exist |

The latest release remains **v0.3.0**. The ESP32 Behavioral Twin is an unreleased software milestone. Security Simulation and Chaos Lab outcomes remain illustrative behavior models, and Virtual Node telemetry is not a physical-device measurement.

## What runs today

The Console and Chaos Lab keep their state in the current Streamlit session. Scenario actions update modeled counters, virtual pin state, events, and paths. They do not call the Python node API or broker, send network traffic, write firmware, or control GPIO. The separate Gateway view reads only from the local Edge Gateway API.

The optional Python Virtual Node is a separate process with a virtual LED, loopback HTTP API, and MQTT client. Its default broker configuration listens only on `127.0.0.1`. It accepts repeated valid commands and does not implement authentication or replay prevention. When connected, it publishes a versioned software telemetry record at a configurable interval.

The Edge Gateway is a separate loopback process. It validates Virtual Node telemetry, stores bounded history and explainable rule alerts in SQLite, and serves a read-only local API. It does not forward Streamlit controls to MQTT. Its command-rate threshold uses gateway receive time and a model counter, so the result is a coarse heuristic, not attack attribution.

The Hardware view enumerates USB serial ports on the machine running the Python app. **Identify chip** is an explicit local action that may reset the board but does not erase or write flash. Streamlit Community Cloud cannot access USB devices attached to your computer. Current attack scenarios remain session-only and do not control the physical board.

The **Chaos Lab** adds a separate, time-based resilience model for MQTT broker outage, Wi-Fi loss, device/firmware crash, sensor failure, network latency, packet loss, memory pressure, and watchdog/task stall. Choose Vulnerable, Hardened, or Compare both; the experiment timeline advances in the browser session and the board view highlights the affected logical path. It performs no network, process, serial, firmware, or GPIO action. Its values and resilience score are model outputs only; see [Chaos Lab scope and metric definitions](docs/CHAOS_LAB.md).

The Console's **ESP32 Behavioral Twin** uses documented classic ESP32 behavior, selected ESP-IDF source, and an explicit per-peripheral capability matrix. It can step an expected boot sequence, inspect and configure modeled GPIO state with classic ESP32 restrictions, attach a virtual sensor annotation, and review the documented network path and unknown runtime state. Modeled settings are session-only and are labeled as such.

**Firmware Emulation** opens Espressif's official ESP-EMU browser build, which runs a selected firmware image inside the browser. Select **ESP32**, load a merged flash image, then press Run in the ESP-EMU panel. Its own console and runtime dashboard show emulator output. SPECTRA does not read that cross-origin panel or claim its values. A merged image can be produced in the ESP-IDF environment with `idf.py build && idf.py merge-bin`; see [the ESP-EMU guide](https://github.com/espressif/esp-emulator/blob/main/docs/guides/BROWSER.md) and the [capability matrix](docs/ESP32_CAPABILITIES.md).

**Live Hardware** currently reuses the explicit host-side chip probe. It identifies a locally attached chip but does not stream firmware telemetry, send attack commands, or control GPIO. A hosted Streamlit app cannot inspect USB devices attached to your computer.

## Architecture

```mermaid
flowchart LR
  Browser[Browser] -->|UI events| Streamlit[Streamlit console]
  Streamlit --> Session[Per-session state]
  Session --> Scenarios[Deterministic scenario model]
  Scenarios --> Session
  Streamlit --> Chaos[Separate Chaos lifecycle model]
  Chaos --> ChaosSession[Per-session Chaos state]
  ChaosSession --> Streamlit
  Streamlit --> Board[Interactive board illustration]
  Streamlit --> Modes[Four execution modes]
  Modes --> Security[Security Simulation session model]
  Modes --> Twin[Evidence-backed ESP32 Behavioral Twin]
  Modes --> FirmwareEmu[Official ESP-EMU browser page]
  Modes --> LiveProbe[Explicit host USB chip probe]
  FirmwareEmu -->|real firmware stays in browser| Emulated[ESP32 state in vendor UI]
  Twin --> CapabilityData[spectra/twin/capabilities.json]
  LiveProbe -->|identify only| Serial[Host USB serial device]

  subgraph LocalNode["Loopback software lab"]
    Client[HTTP client] <--> API[Python node HTTP API]
    Publisher[MQTT status and telemetry] --> Broker[Loopback Mosquitto]
    Broker --> Node[Virtual Node state]
    Node --> Publisher
    Broker -->|telemetry topic| Gateway[Edge Gateway]
    Gateway --> SQLite[Bounded local SQLite]
    Gateway --> ReadAPI[Read-only loopback API]
    ReadAPI -->|Gateway view only| Streamlit
  end

  subgraph PhysicalHardware["Physical hardware path (unverified)"]
    Firmware[ESP-IDF reference firmware] --> Lab[Owned ESP32 in isolated lab]
    Lab -.->|physical telemetry is future work| Streamlit
  end
```

See [the detailed architecture](docs/architecture.md), [ESP32 board reference](docs/hardware-references.md), [Chaos Lab model](docs/CHAOS_LAB.md), [requirements and scope](docs/requirements.md), [methodology](docs/methodology.md), and [known limitations](docs/limitations.md).

## Quick start: Streamlit console

Use Python 3.12, 3.13, or 3.14 with [uv 0.13.6](https://docs.astral.sh/uv/getting-started/installation/). The committed `uv.lock` resolves exact versions and package hashes for supported platforms. From the repository root:

```powershell
uv sync --locked
uv run --locked streamlit run simulator/dashboard/app.py
```

Open `http://127.0.0.1:8501`. The console does not require Mosquitto or the standalone node.

Run the automated tests:

```powershell
uv run --locked --group dev python -m unittest discover -s tests -v
uv run --locked --group dev python -m compileall -q data services components simulator spectra tests tools
uv run --locked --group dev python tools/check_docs.py
uv run --locked --group dev python tools/generate_twin_capabilities.py --check
```

The test suite uses local loopback HTTP servers, SQLite, and Streamlit `AppTest`; the MQTT integration test skips when Mosquitto is absent locally and runs with a broker in CI. No test requires a physical board.

To run the same focused lint and dependency checks as CI:

```powershell
uv run --locked --group dev ruff check --select E4,E7,E9,F data services components simulator spectra tests tools
uv run --locked --group dev pip-audit
```

## Run the local software Virtual Node and Edge Gateway

The Console remains usable without these processes. The Gateway view needs the broker, Virtual Node, and gateway on the same computer. Install Mosquitto separately, then start each process in its own terminal from the repository root.

Terminal 1, loopback broker:

```powershell
mosquitto -c lab/simulation/mosquitto.conf
```

Terminal 2, Python Virtual Node:

```powershell
uv run --locked python simulator/vulnerable/basic_node.py
```

Terminal 3, Edge Gateway:

```powershell
uv run --locked python -m services.edge_gateway
```

Terminal 4, Streamlit:

```powershell
uv run --locked streamlit run simulator/dashboard/app.py
```

Open `http://127.0.0.1:8501` and select **Gateway**. The node page and REST API remain on `http://127.0.0.1:8080`; they expose `GET /api/state` and `POST /api/led`. MQTT topics are `spectra/device01/cmd`, `spectra/device01/status`, and `spectra/device01/telemetry`.

The gateway API binds only to `127.0.0.1:8090`. It provides `GET /healthz`, `/api/v1/devices`, `/api/v1/telemetry`, `/api/v1/alerts`, `/api/v1/serial-ports`, and `/api/v1/snapshot`. It has no write routes. The default database is `~/.spectra-32/gateway.sqlite3`; override it with `SPECTRA_GATEWAY_DB` or `--db-path`. Telemetry and alert history are each capped at 100,000 records, and the registry accepts up to 64 device IDs.

The API's serial inventory lists ports on the gateway host only. It does not open, reset, identify, or flash a device. Streamlit Community Cloud runs away from your computer and cannot access your USB ports, local broker, or local gateway. The Gateway view reports unavailable in that deployment instead of substituting simulated or physical results.

Do not change the sample broker or gateway to listen on a LAN interface for desktop simulation. No TLS or authentication is enabled for this local vulnerable testbed.

## Research and validation

- [Experiment 01: MQTT command replay](experiments/EXP-01-replay/README.md): protocol design only; no run ledger entries.
- [Experiment 02: Chaos resilience](experiments/EXP-02-chaos-resilience/README.md): deterministic behavioral protocol and tests; no physical run or empirical result.
- [Research analysis and paper selection](docs/research/RESEARCH_ANALYSIS.md)
- [Streamlit scenario catalog](docs/research/STREAMLIT_SCENARIO_CATALOG.md)
- [T800 reproduction plan](docs/research/T800_REPRODUCTION_PLAN.md) and [protocol](docs/research/T800_EXPERIMENT_PROTOCOL.md): separate TCP port-scan paper track.
- [Benchmarks](docs/benchmarks.md): no measurements reported; proposed metrics and method only.
- [Traceability matrix](docs/traceability.md): connects requirements to evidence and verification status.
- [Compatibility matrix](docs/compatibility.md): records verified Python, CI, browser, and firmware targets and their limits.
- [Research sources](docs/research-sources.md) and [hardware references](docs/hardware-references.md): primary sources supporting board warnings and workflow action pins.
- [AI skills registry](docs/AI_SKILLS_REFERENCE.md) and [AI change audit](docs/AI_CHANGE_AUDIT.md): records tool availability, actual use, and review evidence.
- [Repository engineering audit](docs/REPOSITORY_AUDIT.md): baseline findings, changes, checks, maturity scores, and remaining limits.
- [SDG alignment](docs/sdg-alignment.md): potential SDG 9.5 relationship only; no impact measured.

Never treat paper-reported results or session-model values as SPECTRA-32 measurements.

## Repository structure

```text
components/       Streamlit custom board component
data/             Sample node state, security/chaos scenario catalogs, and board metadata
services/         Gateway ingestion and API, dashboard client, security and chaos transitions, chip identification
spectra/twin/     Evidence model, classic ESP32 capabilities, GPIO, boot, sensor, and network behavior
simulator/
  dashboard/      Streamlit app
  vulnerable/     Separate Python behavior model
  web/            Standalone node page
firmware/
  vulnerable/     CI-built classic ESP32 ESP-IDF reference; not hardware-verified
  hardened/       Reserved for separate future firmware defenses
experiments/      EXP-01 replay and EXP-02 chaos resilience protocols; no measured results yet
lab/              Loopback and future isolated-lab broker configurations
docs/             Architecture, capability matrix, requirements, protocols, limits, and research
tests/            Python unit, twin, gateway/HTTP, MQTT integration, and Streamlit UI tests
```

## Safety and limitations

The desktop broker and node are unauthenticated and loopback-only. Future hardware testing requires an isolated access point with no upstream connection, owned ESP32 hardware, and a reviewed run protocol. Do not expose the example broker or vulnerable firmware to a home, office, campus, public, or Internet-facing network. The initial hardware plan is limited to a board-verified low-voltage LED.

The behavioral twin does not execute firmware. It models documented configuration and expected paths, and marks unknown runtime values as unavailable. ESP-EMU can execute supported firmware separately, but SPECTRA does not import its state. Neither mode reproduces physical RF or measures power, timing, or electrical behavior. The board map is illustrative, and no hardened firmware or physical experiment is verified. See [capability limits](docs/ESP32_CAPABILITIES.md), [Safety and data handling](docs/SAFETY_AND_DATA.md), and [SECURITY.md](SECURITY.md).

## Contributing and citation

Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a change. Report security issues using the process in [SECURITY.md](SECURITY.md). Cite the project using [CITATION.cff](CITATION.cff). Browse [published releases](https://github.com/VIGIL-IoT/VIGIL-Spectra-32/releases) or read the [release process](docs/RELEASING.md).

## License

SPECTRA-32-authored material is available under the MIT License in [LICENSE](LICENSE). The generated workflow diagram also includes third-party assets with separate notices; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
