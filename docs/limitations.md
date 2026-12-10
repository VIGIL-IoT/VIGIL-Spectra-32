# Limitations

## Current implementation

- Streamlit scenarios operate on one browser session's in-memory state. State is not persisted across restarts or shared across users.
- Security Simulation, ESP32 Behavioral Twin, and Chaos views do not connect to the standalone node, broker, or physical firmware. The separate Gateway view reads a local Edge Gateway snapshot and labels Virtual Node data as software-model telemetry.
- ESP32 Behavioral Twin state is documented, user-configured, or inferred. The expected boot sequence is not an observed boot. GPIO transitions are session model actions. CPU runtime, register state, FreeRTOS task state, heap usage, DMA contents, and firmware identity remain unavailable until a trace source is connected.
- The twin's virtual sensor path is an annotation. It does not execute a sensor driver, produce I2C/SPI/UART transactions, generate analog values, or prove downstream ISR, task, application, and network causality.
- The network path describes documented ESP-IDF layers. It does not execute network traffic or reproduce Wi-Fi MAC, PHY, antenna, interference, or RF behavior.
- The capability matrix is based on the reviewed ESP-EMU feature guide. Recheck upstream when updating ESP-EMU. The current matrix explicitly marks classic ESP32 DAC, touch, and ULP support as unavailable in ESP-EMU.
- Firmware Emulation embeds Espressif's cross-origin browser page. Firmware stays in the browser, and SPECTRA does not read the emulator's UART console, registers, GPIO state, memory panel, or virtual part state. If embedding is blocked, the direct official link is available.
- The ESP-IDF workflow can publish a short-lived merged firmware artifact. Build success alone does not show that the image was run in ESP-EMU or on hardware.
- Streamlit Community Cloud cannot access local services or USB ports on a user's computer. Its Gateway view reports unavailable unless a gateway runs inside the same host environment; it never substitutes simulated or physical results.
- The virtual board is a representative ESP32 DevKit-style illustration. Pin labeling and board revisions can differ; it is not a schematic or wiring guide.
- USB discovery runs on the host that runs Python. Streamlit Cloud cannot enumerate USB hardware attached to a user's computer. Chip identification needs an explicit click, may reset the board, and has only mocked-output unit tests in this repo.
- Live Hardware mode currently reuses that same explicit host probe. It does not stream telemetry, control GPIO, run attack scenarios against the connected board, or flash firmware.
- The session's Hardened profile changes modeled flags and outcomes. It is not a real implementation of authentication, TLS, ACLs, replay protection, secure boot, flash encryption, OTA signature checks, rate limiting, or UART lockdown.
- Sample initial counters and events are illustrative. They are not generated from a real run.
- Chaos Lab contains eight fixed 10-second behavioral scenarios. A Streamlit fragment refreshes the session view once per second; no execution timing guarantee applies to a physical device.
- Chaos service availability, operation success, detection/recovery duration, retry/restart counts, and resilience score are scenario-plan outputs. They are not measured ESP32 performance, network statistics, or evidence that a real defense is effective.
- The Chaos score is a SPECTRA-32 educational metric with a documented formula, not an industry standard, certification, or security rating. Its assumptions and scenario workload are model-specific.
- Packet-loss behavior is a fixed deterministic formula. Memory pressure, sensor failure, latency, reboot, and watchdog behavior use qualitative model state and generic assumptions, not measured hardware ranges.
- Chaos sessions are not persisted or shared. The timer advances only while the Streamlit session is active, and there is no hardware-in-loop execution backend.

## Standalone Python model

- The HTTP and MQTT interfaces are unauthenticated by design; the software configuration binds to loopback. Do not expose it on a LAN or public interface.
- The node's state is volatile and reset on process restart.
- HTTP route tests use a fake MQTT publisher. A separate integration test verifies MQTT commands and status with a local Mosquitto process in CI; a local developer broker run was not performed in the audit.
- The model accepts repeated valid `ON`/`OFF` messages. Its command counter observes repeats; it does not prevent replay.
- The Python Virtual Node is an application-level behavior model. It does not emulate ESP32 radio, lwIP, GPIO timing, CPU, RAM, flash, or power. The separate ESP32 Behavioral Twin displays documented behavior but does not execute this node or ESP-IDF firmware.
- MQTT telemetry contains model-observable state, a virtual command count, uptime, and software provenance. It does not report heap, RSSI, reset reason, task health, sensor values, or firmware version.

## Local Edge Gateway

- The gateway and its HTTP API bind to loopback and have no authentication or TLS. Do not expose them or the anonymous broker on a LAN or public interface.
- The gateway currently accepts the version 1 software-simulation telemetry schema only. ESP-IDF firmware and physical devices do not publish this schema in this milestone.
- SQLite records are local and persistent, but are not encrypted at rest, shared across processes beyond the local service, or backed up. The configured record caps bound telemetry and alert rows; device IDs are limited to 64.
- The command-rate rule estimates counter change using gateway receive time between telemetry samples. With a 5-second default interval it is coarse, threshold-based, and not a false-positive-tested IDS or proof of an attack.
- Sequence and boot-session checks are local consistency rules. They are not authenticated replay protection and cannot establish message origin.
- The serial inventory endpoint lists ports on the gateway host only. It does not open, reset, identify, or flash a device.

## Firmware and hardware

- ESP-IDF 6.1 compiles the classic ESP32 target in CI, but the image has not been flashed or verified on a physical board. No sensor or calibrated measurement device was used in the audit.
- Typical classic ESP32 development boards use a board-level USB-to-UART bridge. Exact bridge chip, wiring, and connector are board-specific; this is distinct from USB Serial/JTAG built into some later ESP32-family chips.
- The vulnerable firmware and lab broker lack application authentication and transport encryption. They are unsafe outside an isolated, owned lab.
- The firmware's HTTP/MQTT output path is separate from dashboard controls. There is no browser-to-board attack command channel or physical event log view.
- The gateway does not ingest structured serial events from firmware and does not collect physical telemetry. Current hardware identification remains a separate explicit host-side action.
- The board/pin mapping requires validation against the exact physical board before wiring. Only a low-voltage LED with suitable current limiting is in the first hardware plan; no hazardous actuator is supported.
- There is no separate hardened firmware implementation or validated comparison yet.

## Research and statistics

- EXP-01 and T800 documents are plans; the run ledgers contain no experiment results.
- The replay workflow adapts a methodological idea and is not an exact reproduction of REPLIOT.
- T800 is a separate TCP port-scan study and has no SPECTRA-32 reproduction evidence.
- No attack success rates, confidence intervals, device resource costs, power values, false-positive rates, or SDG outcomes are measured.

## Reproducibility and operations

- Python dependencies are pinned in `pyproject.toml` and resolved in the cross-platform `uv.lock`; the lock is generated with uv 0.13.6 and checked in CI with `--locked`.
- Python 3.14.7 was tested locally. CI covers Python 3.12, 3.13, and 3.14; the other matrix interpreters are not installed in this local environment.
- Mosquitto is not installed locally. The Python node's broker-backed behavior is verified in hosted loopback CI, while physical firmware behavior is not verified. The firmware CI build uses ESP-IDF 6.1.0 and the checked-in `dependencies.lock` pins `espressif/mqtt` 1.1.0.
- No package build is defined because the project is an application repository, not a distributable Python library.
- GitHub Actions audits the locked runtime and development environment with `pip-audit`; the Python 3.14 job generates and uploads a CycloneDX 1.5 runtime SBOM. GitHub Releases also attach the exact ESP-IDF Component Manager lock from the firmware build. That lock does not enumerate ESP-IDF built-in components or compiler/toolchain binaries, so it is not a complete firmware SBOM.

## Scope and safety

No testing against third-party devices, networks, applications, or services is supported or claimed. Real radio tests, scanning, availability stress, firmware modification, and physical interaction require their own protocol, owned equipment, isolated network, and authorization. See `docs/SAFETY_AND_DATA.md` and `SECURITY.md`.
