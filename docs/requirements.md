# Project Requirements and Scope

**Status:** current requirements baseline for the SPECTRA-32 software prototype. The requirements describe implemented session models, firmware emulation integration, and physical hardware work separately.

## Identity and problem statement

**SPECTRA-32: Security Platform for Embedded Cyber Threat Research & Analysis** is the experimental attack-and-defense testbed of VIGIL-IoT. It is a hybrid embedded-security research project: a Python software behavior model and Streamlit console exist today; the ESP-IDF reference compiles in CI, while physical hardware experiments remain unverified.

The engineering problem is to make selected IoT security behaviors inspectable and repeatable on a low-cost development path without confusing a host-side model with physical-device evidence. The current software model makes command/state behavior available before a board is required. The repository does not claim that a browser simulator replaces hardware testing, or that its profile labels implement actual security controls.

The current gap is project-specific: dashboard scenarios, an ESP32 Behavioral Twin, a standalone node model, and future firmware need traceable evidence boundaries and repeatable verification paths. Security Simulation, the Behavioral Twin, and Chaos scenarios remain session-local. The Local Edge Gateway adds a separate read-only path for Python Virtual Node telemetry. No physical experiment has been run.

## Users and use cases

- **Embedded-security learners and researchers:** inspect modeled attack and defense decisions before planning lab work.
- **ESP32 engineers:** review pin metadata and a future classic ESP32 reference port.
- **Maintainers and reviewers:** inspect scope, evidence, safety constraints, and experiment plans.
- **Current use cases:** run the Streamlit session model locally; run the separate loopback Python node with a local broker; identify a connected Espressif chip from the local Streamlit host after an explicit click; review the planned replay and T800 protocols.

## Objectives and success criteria

| Objective | Success criterion | Evidence source |
|---|---|---|
| O-1: Keep modeled events deterministic and inspectable | Each catalogued scenario produces a bounded state/event transition and is smoke-tested in both profiles | `tests/test_scenarios.py`, `tests/test_dashboard_app.py` |
| O-2: Make the standalone software node's HTTP behavior reproducible | Valid LED forms update one virtual state; invalid/duplicate values and unknown routes are rejected | `tests/test_node_http.py` |
| O-3: Distinguish software model, host USB discovery, and hardware | UI/docs label sample values; chip probe is explicit; no attack scenario is represented as physical telemetry | architecture docs, `services/hardware.py`, scenario tests |
| O-4: Define a defensible replay experiment | Threat model, controls, outcomes, repetition plan, run ledger, and reproduction label are written before data collection | `experiments/EXP-01-replay/README.md` |
| O-5: Enable another contributor to verify the Python prototype | A cross-platform dependency lock, setup instructions, CI checks, and test commands are available | README, `pyproject.toml`, `uv.lock`, Python quality workflow |
| O-6: Validate the ESP32 implementation | Build, flash, and compare a declared firmware commit on a documented board and isolated lab | Future evidence; not met today |
| O-7: Teach fault containment and recovery without requiring hardware | Run one of eight bounded deterministic scenarios and inspect its lifecycle, status, and comparison in a Streamlit session | `data/chaos_scenarios.py`, `services/chaos_simulator.py`, `tests/test_chaos_simulator.py`, dashboard AppTest |
| O-8: Keep model outputs separate from experimental evidence | Label all Chaos outputs as behavioral simulation and document definitions and limits for each score/metric | Chaos Lab UI, `docs/CHAOS_LAB.md`, EXP-02 protocol |
| O-9: Make local Virtual Node telemetry observable end to end | Validate and store versioned MQTT telemetry, expose a read-only loopback API, and display its source and history in Streamlit | `services/edge_gateway.py`, `services/gateway_client.py`, Gateway view, gateway tests |
| O-10: Add a provenance-aware classic ESP32 Behavioral Twin | Four modes stay separate; capability data is shared by UI and docs; unknown runtime state remains unavailable; no model value is labeled measured | `spectra/twin/`, `components/esp32_twin.py`, `docs/ESP32_CAPABILITIES.md`, twin and AppTest coverage |

The objectives do not imply measured effectiveness. O-6 is a future validation goal.

## Scope

### Implemented

- An in-memory Streamlit session model with vulnerable/hardened comparison profiles, sample security events, board visualization, counters, event log, and session chart.
- Local host USB serial-port enumeration and an explicit, no-flash-write esptool chip-identification probe.
- A separate Python node with loopback HTTP routes, virtual LED state, and optional MQTT command/status handling.
- Loopback Mosquitto configuration for the computer-run node.
- A classic ESP32 ESP-IDF reference implementation in source form.
- Written replay and T800 experimental protocols; these protocols have no associated run results.
- A separate eight-scenario Chaos Lab that models failure, detection, degradation, and recovery in the Streamlit session. It has no physical or network backend.
- A separate local Edge Gateway that validates the Python Virtual Node telemetry schema, persists bounded SQLite history and alerts, and serves a read-only loopback API to the Streamlit Gateway view.
- A separate classic ESP32 Behavioral Twin with provenance-tagged boot, GPIO, peripheral, sensor-path, network, memory, and RTOS knowledge boundaries. Its state does not share with the Security Simulation, Chaos Lab, Virtual Node, or Gateway.
- A shared machine-readable ESP32 capability matrix consumed by the UI and a generated documentation page.
- A four-mode Console selector. Firmware Emulation embeds Espressif's official browser page and provides a direct link; the emulator's own state is not imported into SPECTRA.
- GitHub Pages publication of a static Archify research workflow diagram.

### Partly implemented or not yet verified

- The standalone Python node's MQTT command/status path is verified against a loopback Mosquitto broker in CI; no physical firmware or hosted broker behavior is implied.
- The ESP-IDF source builds for classic `esp32` in CI, but no flash, board test, or parity run is recorded.
- Chaos Lab scenarios, profile plans, metric calculations, and the Streamlit view are unit/smoke-tested. No physical fault injection or empirical resilience run is recorded.
- Physical chip classification is unit-tested with mocked esptool output; no physical probe is recorded in the repository.
- The Edge Gateway code and focused tests are present on the feature branch; hosted CI and broker-backed integration evidence are pending for this change.
- ESP-EMU is integrated as an external browser runtime, but no firmware image was run in the hosted emulator during this verification. Its serial output, registers, memory view, and virtual parts remain inaccessible to SPECTRA because the page is cross-origin.
- The behavioral model validates GPIO capability constraints and lets a user configure session values; it does not validate every GPIO Matrix signal function or reproduce timing, electrical behavior, or external wiring.
- The ESP-IDF workflow is configured to build and upload a merged classic ESP32 image from pull requests. Its hosted run remains pending.
- The current Python app and tests were run on Python 3.14.7. The declared support range is Python 3.12 through 3.14; CI covers all three minor versions.

### Out of scope for the current release

- Sending attack traffic from the Streamlit dashboard or controlling physical GPIO from browser scenarios.
- General-purpose scanning, flooding, brute-force, firmware-write, radio attack, or public-network testing tools.
- Exact reproduction of REPLIOT or T800 without their documented artifacts, environments, hardware, and run evidence.
- Production security, safety certification, multi-user storage, cloud device management, or physical-device telemetry.
- Claims about commercial products or security improvement based only on the UI model.
- Executing a Chaos Lab fault on a process, network, broker, serial device, firmware image, or GPIO.
- Reading the official ESP-EMU cross-origin page, importing its runtime state into SPECTRA, or automatically sending a user firmware image to a server.
- Running attack scenarios against physical hardware or treating a USB chip-identification probe as telemetry.

## Functional requirements

| ID | Requirement |
|---|---|
| FR-01 | Provide a per-session model whose scenario actions do not call the broker, standalone node API, or physical GPIO. |
| FR-02 | Render the classic ESP32 DevKit-style reference pins/components and expose selected component details. |
| FR-03 | Provide bounded, inspectable events and counters for catalogued scenarios, with a readable session-local time series for accepted commands and blocked requests. |
| FR-04 | Enumerate host serial ports and run chip identification only after an explicit UI action. |
| FR-05 | Provide a separate loopback Python node API for virtual LED state and control. |
| FR-06 | Provide optional MQTT command/status behavior on the separate node, with lab-only broker guidance and a loopback broker integration check in CI. |
| FR-07 | Keep the ESP-IDF vulnerable reference path separate from dashboard simulation and from any future hardened firmware. |
| FR-08 | Preserve run provenance, failure records, configuration, and evidence for any future experiment. |
| FR-11 | Provide a separate Chaos catalog with required assumptions, behaviors, recovery policy, primary metric, educational explanation, and limitations for each scenario. |
| FR-12 | Advance a bounded Chaos lifecycle from a non-blocking Streamlit timer; keep logical time directly controllable for deterministic tests. |
| FR-13 | Compare Vulnerable and Hardened profile behavior and emit explicitly modeled availability, operation, recovery, retry, restart, and score metrics. |
| FR-14 | Keep Chaos experiments session-local and prohibit network, process, serial, firmware, and GPIO effects. |
| FR-15 | Publish a bounded versioned telemetry schema from the Python Virtual Node to the loopback broker while preserving its status topic. |
| FR-16 | Validate telemetry, retain bounded device history and explainable alerts in local SQLite, and serve read-only loopback API routes. |
| FR-17 | Display local gateway data in a separate Streamlit view, distinguish unavailable from empty, and provide CSV export without sending commands. |
| FR-18 | Provide four explicit execution modes and keep their state sources separate. |
| FR-19 | Tag significant twin values with evidence, source, confidence, and notes; prohibit software-model values from using `MEASURED`. |
| FR-20 | Model classic ESP32 boot stages, reset/strap knowledge, SPI flash limits, GPIO routing constraints, sensor path, and the network stack without inventing runtime values. |
| FR-21 | Maintain a machine-readable capability matrix for public documentation, driver visibility, register visibility, emulator support, current SPECTRA state, confidence, proprietary unknowns, and blind spots. |
| FR-22 | Render ESP-EMU support from the shared matrix and mark unsupported or partial peripherals explicitly. |
| FR-23 | Embed the official ESP-EMU browser page with a direct-link fallback. Firmware must remain in the browser and SPECTRA must not claim access to cross-origin runtime state. |
| FR-24 | Build and merge the classic ESP32 reference firmware in pull-request CI and publish it as a short-lived artifact for optional browser emulation. |
| FR-25 | Generate the capability documentation from the same JSON source rendered by Streamlit and fail verification when it is stale. |

## Nonfunctional requirements

| ID | Requirement |
|---|---|
| NFR-01 | Default desktop simulator services bind to loopback; the unauthenticated hardware example must remain on an isolated authorized lab network. |
| NFR-02 | Dashboard/profile/result wording must not imply hardware telemetry or measured security. |
| NFR-03 | Invalid HTTP form input is rejected; chip identification has a finite subprocess timeout and no write/erase command. |
| NFR-04 | Supported Python versions and runtime dependencies are explicit; a checked-in cross-platform lock fixes transitive Python dependency versions. |
| NFR-05 | UI and model state remain bounded: session event history is capped at 60 events and chart history at 60 samples; the counter chart uses a readable zero-based scale and shows the latest sample even when only one sample exists. |
| NFR-06 | Experiment files must separate measured, simulated, expected, and paper-reported outcomes. |
| NFR-07 | The Python 3.14 quality job exports and validates a CycloneDX 1.5 SBOM for the locked runtime dependency set, then uploads it as a short-lived artifact. |
| NFR-08 | Dashboard colors and typography follow `docs/BRAND.md`; bundled fonts load locally so the UI does not depend on third-party font requests. |
| NFR-09 | Version and validate the session state so a stale Streamlit session resets safely after a schema change. |
| NFR-10 | Keep the Chaos timeline bounded to 60 events and the scenario catalog fixed and deterministic; custom inputs are range-limited. |
| NFR-11 | Bound telemetry payloads, API limits, device count, and retained records; bind the unauthenticated gateway and broker to loopback only. |
| NFR-12 | Keep model, emulator, and hardware values distinct. Never label inferred or model-configured data as physical measurement. |
| NFR-13 | Keep the official emulator's firmware and state in the browser; do not upload arbitrary images or console content to the Streamlit server. |
| NFR-14 | Bound console text parsing and mark pasted, unattested serial lines as inferred rather than emulator-verified. |

## Technical stack

| Layer | Technology/version | Use/status |
|---|---|---|
| Language | Python >=3.12,<3.15; audited locally on 3.14.7 | Dashboard, model, and tests; CI covers 3.12, 3.13, and 3.14 |
| Environment lock | uv 0.13.6 | Cross-platform Python dependency lock; development tools are in a separate group |
| Dashboard | Streamlit 1.66.1 | Local or hosted session UI |
| Table/chart data | pandas 3.0.0 | In-memory counter chart |
| Image support | Pillow 13.0.0 | Streamlit transitive dependency; explicitly pinned to the patched compatible release |
| MQTT client | Paho MQTT 2.1.0 | Separate virtual node, MQTT 3.1.1 client protocol |
| Local storage | Python `sqlite3` | Bounded telemetry and alert history on the gateway host only |
| USB serial | pySerial 3.5 | Host-side port discovery |
| Chip probe | esptool 5.6.0 | Explicit classic/other ESP identification |
| Broker | Mosquitto | Optional local broker; the CI integration job uses Ubuntu 24.04's package |
| Firmware | ESP-IDF 6.1.0, classic `esp32` target | CI compile passes; no physical board verification |
| Firmware MQTT | `espressif/mqtt` 1.1.0 | Exact version and component hash recorded in `firmware/vulnerable/basic-node/dependencies.lock` |
| Front end | HTML, CSS, JavaScript, SVG | Streamlit custom board component and standalone node page |
| CI and hosting | GitHub Actions, GitHub Pages | Python validation workflow and static workflow page |
| Dependency audit | pip-audit 2.10.1 | Locked runtime and development environment audit in CI |
| Runtime SBOM | CycloneDX 1.5 via uv 0.13.6 | Exported, validated, and uploaded as a 30-day artifact by the Python 3.14 quality job |
| Python lint | Ruff 0.17.3 | Correctness-focused E4/E7/E9/F checks in CI |
| Diagram renderer | Archify 3.2.0 at pinned commit `208acba8d412335185b2056fedf54b3405df43fb` | Workflow diagram generation |
| ESP32 browser emulator | Espressif ESP-EMU hosted WebAssembly build | Runs supported firmware in the user's browser; SPECTRA does not import cross-origin runtime state |

SQLite persistence exists only in the local Edge Gateway. There is no cloud database, ML framework, sensor, or physical measurement device in the current prototype.

## Assumptions and constraints

| ID | Assumption or constraint | Evidence and review trigger |
|---|---|---|
| A-01 | Vulnerable node and Mosquitto examples run only on owned software or an explicitly authorized isolated lab. | [Safety and data handling](SAFETY_AND_DATA.md); revisit before any network-facing test. |
| A-02 | The drawing represents a generic classic ESP32-WROOM-32 style board. Exact board and revision are unknown, so it is not a wiring pinout. | [Hardware reference](hardware-references.md); replace this assumption after recording the board model and verifying its official pinout. |
| A-03 | The local Python node and Edge Gateway form a software telemetry path; Console and Chaos remain session-local, and firmware remains separate. | [Architecture](architecture.md), gateway tests, and session-only scenario tests. Revisit before adding a physical telemetry agent. |
| A-04 | No device credentials, public broker, or Internet-connected hardware target is assumed. | [Safety and data handling](SAFETY_AND_DATA.md); review before deploying any broker or firmware outside loopback. |
| A-05 | USB discovery and chip identification run on the host executing Python. A hosted browser application cannot inspect USB devices attached to the user's computer. | `services/hardware.py` and [architecture](architecture.md); revisit if a local agent or browser serial workflow is added. |
| A-06 | Simulation outputs are educational behavior-model values, not physical measurements or security-effectiveness evidence. | [Methodology](methodology.md), [benchmark plan](benchmarks.md), and the experiment protocols; revisit only after calibrated, reproducible lab runs. |
| A-07 | The selected twin target is classic ESP32. The WROOM-32 style module is a reference profile, not the identity of a connected board. | `spectra/twin/capabilities.json`; revise after the exact module and board revision are recorded. |
| A-08 | ESP-EMU support classifications reflect the official feature guide reviewed for this branch and can change upstream. | [Capability matrix](ESP32_CAPABILITIES.md); recheck the upstream matrix before updating the JSON source. |

## Maturity

Current release base: **v0.3.0**. The ESP32 Behavioral Twin is an unreleased software milestone on its feature branch. Focused twin and Streamlit mode tests are present; hosted CI and firmware artifact evidence for this branch are pending. ESP-EMU runtime output is not imported into SPECTRA. Gateway telemetry is from the Python software model only. Chaos outputs are not resilience measurements; physical firmware behavior and experiments remain unverified.
