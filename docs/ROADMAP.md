# VIGIL-IoT / SPECTRA-32 Roadmap

SPECTRA-32 grows through small, measurable modules. The first node is simulated on a computer so the command and state model can be exercised before a physical board is required. A roadmap item is complete only when its code, setup, and evidence are present; planned work is not a result.

## v0.0: Repository foundation

- [x] Establish VIGIL-IoT and SPECTRA-32 naming and purpose.
- [x] Document architecture, safety boundaries, brand direction, and research tracks.
- [x] Create separate paths for the virtual model, vulnerable firmware, and future hardened variants.

## v0.1: Computer-run basic node

- [ ] Run the local Python model with the loopback-only Mosquitto broker.
- [x] Smoke-test the Streamlit dashboard and its session-local scenario paths.
- [x] Verify standalone node HTTP state/control routes using a loopback test server.
- [ ] Verify MQTT ON/OFF commands and status publication.
- [ ] Record broker-backed environment, commands, and observed behavior.

**Boundary:** application authentication, HTTPS, MQTT authentication/TLS, anti-replay defense, and sensor telemetry are absent. The model is loopback-only and has a virtual LED. It does not provide Wi-Fi, GPIO, memory, timing, or power measurements for an ESP32. The dashboard's selectable security events are in-memory UI scenarios; they do not implement the v0.2 replay experiment or defenses.

The dashboard's physical-board feature performs host-side serial discovery and an explicit chip-ID probe only. It does not send commands to the board or stream firmware logs. The dashboard and standalone node can run independently and do not share state.

## v0.2: Replay attack lab

- [ ] Freeze the threat model and application-level command replay procedure.
- [ ] Re-submit a previously valid MQTT command to the software model and record its state effect.
- [ ] Keep the unprotected model and hardened model in separate paths.
- [ ] Add authenticated commands and a freshness mechanism after selecting and documenting the command envelope and reset behavior.
- [ ] Measure legitimate-command acceptance, stale replay acceptance/rejection, end-to-end latency, payload overhead, and model memory/resource costs only where those costs are clearly labeled as host-side.
- [ ] Compare the method with REPLIOT and label the ESP32/MQTT model as an adaptation.

**Exit:** repeatable run records show the vulnerable model accepts the defined stale command and the hardened model rejects it while continuing to accept fresh commands. These are software-model results, not ESP32 hardware results.

Host process CPU and memory are properties of this computer-run simulator and must not be presented as ESP32 costs. Device RAM, flash, radio/network timing, GPIO timing, and power measurements belong to the hardware milestone and require suitable instrumentation.

## v0.3: Chaos Lab behavioral resilience model

- [x] Add a separate deterministic Chaos subsystem and an eight-scenario catalog.
- [x] Model the experiment lifecycle over simulated time without blocking Streamlit.
- [x] Compare Vulnerable and Hardened behavior, including dependency recovery and bounded retries.
- [x] Add logical board-path highlighting, an availability chart, timeline, metrics, and score definition.
- [x] Document the simulation boundary, EXP-02 protocol, limitations, and regression tests.
- [ ] Validate the assumptions against a physical ESP32 and measured network conditions in a separate authorized experiment.

**Exit:** code, documentation, and automated tests agree on the session-only model. This exit does not count as physical validation or evidence that the modeled defenses work on hardware.

## Unreleased: Local software Edge Gateway

- [x] Add bounded, versioned software telemetry to the Python Virtual Node while preserving the existing MQTT status flow.
- [x] Validate telemetry received from the loopback broker and persist bounded device history and explainable alerts in local SQLite.
- [x] Expose read-only loopback API routes and a separate Streamlit Gateway view with CSV export.
- [x] Document source labeling, local service boundaries, limitations, and a four-terminal local setup.
- [ ] Run the locked Python quality suite and hosted CI for this branch.
- [ ] Verify the MQTT end-to-end path in the hosted Mosquitto integration job.

**Boundary:** this is a software Virtual Node path. It does not provide ESP-IDF telemetry, physical-device data, device-side security controls, authenticated transport, or real-time measurements. Streamlit Community Cloud cannot reach services on a user's computer.

## Unreleased: ESP32 Behavioral Twin

- [x] Add four explicit Console modes while preserving Security Simulation, Chaos Lab, the Virtual Node, Gateway, and hardware probe paths.
- [x] Add provenance-tagged classic ESP32 boot, GPIO constraint, peripheral capability, sensor-path, network, memory, and RTOS state.
- [x] Use one JSON capability matrix for the UI and generated documentation.
- [x] Embed Espressif's official ESP-EMU browser page with a direct-link fallback and a clear cross-origin boundary.
- [x] Configure pull-request CI to build and merge the vulnerable classic ESP32 firmware and publish a short-lived artifact.
- [ ] Run hosted Python and ESP-IDF pull-request workflows and review their results.
- [ ] Run the merged firmware image in the official ESP-EMU browser page and record its own console output separately from SPECTRA's model.
- [ ] Validate the model against a documented classic ESP32 board and independent instrument readings.

**Boundary:** the Behavioral Twin is an evidence-backed software model, not a gate-level chip simulation. Firmware Emulation runs separately inside ESP-EMU. SPECTRA cannot import the emulator's cross-origin console, register, memory, or virtual-part state. Live Hardware still identifies a chip only and does not stream telemetry or send commands.

## v0.4: ESP32 hardware validation

- [x] Build the vulnerable ESP-IDF baseline for classic `esp32` with the pinned ESP-IDF 6.1 CI workflow.
- [ ] Flash and verify the build on the selected classic ESP32 board.
- [ ] Connect to a dedicated isolated WPA2 Wi-Fi network and local broker.
- [ ] Replace the virtual output with a board-verified low-voltage LED GPIO.
- [ ] Repeat the baseline command sequences and compare state behavior with the software model.
- [ ] Record board revision, wiring, toolchain versions, firmware hash, and deviations.

No relay, motor, mains circuit, or hazardous actuator belongs in this milestone.

## v0.5: MQTT and REST/API security

- Compare plain and authenticated/encrypted communication. Document broker/client identity, key provisioning, and failure behavior. Keep replay protection separate from transport encryption.

## v0.6: BLE security

- Add one BLE experiment only after selecting hardware, pairing behavior, authorized scope, and a measurable baseline.

## v0.7: Firmware and OTA security

- Add signed-update verification and controlled cases for unsigned, altered, and stale packages.

## v0.8: Monitoring and attack detection

- Record device, broker, and host events with synchronized timestamps and a run manifest. Evaluate detection only after defining a dataset split and error metrics.

## v0.9: Cyber-physical extension

- Add a sensor and safe actuator only when the experiment requires them. Record electrical limits, reset behavior, and recovery. The earlier LED baseline remains the first output.

## v0.10: TinyML, if supported by evidence

- Consider anomaly detection only after the project has enough labeled, repeatable traces to justify it. Compare against simple rules and report resource costs and detection errors.

## v1.0: Research platform

- Package stable vulnerable/hardened experiments, simulator and hardware setup, run manifests, reproducible analysis, sanitized data, license provenance, and paper-ready evidence.

## Independent paper reproduction

T800 remains a separate candidate because it has public ESP32 code and a reproduction manual. It evaluates TCP port-scan filtering, which is outside the replay experiment. Pin and audit its upstream source and dedicated ESP-IDF environment before attempting a faithful run; do not mix T800 results with simulator or replay results.
