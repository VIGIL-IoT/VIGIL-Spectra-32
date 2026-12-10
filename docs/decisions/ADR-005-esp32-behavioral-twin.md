# ADR-005: Add an evidence-backed ESP32 Behavioral Twin

**Status:** Accepted for the feature branch
**Date:** 2026-12-10

## Context

SPECTRA-32 already has a deterministic session security model, a separate Chaos Lab, a Python Virtual Node, a local Edge Gateway, an ESP-IDF reference firmware, and a host-side chip-identification probe. Combining these into one state machine would make it difficult to tell simulated, emulated, and physical results apart.

The project needs a useful computer-run view of classic ESP32 firmware-visible behavior, while avoiding unsupported claims about silicon internals or measurements. Espressif's official ESP-EMU supports classic ESP32 firmware and has a hosted WebAssembly page. Its page exposes a vendor console and runtime dashboard. The browser page is cross-origin from Streamlit and keeps the selected firmware in the browser.

## Decision

1. Preserve the existing security simulator, Chaos Lab, Virtual Node, Gateway, vulnerable firmware, and explicit hardware probe.
2. Add four explicit Console modes: Security Simulation, ESP32 Behavioral Twin, Firmware Emulation, and Live Hardware.
3. Keep a single machine-readable capability matrix in `spectra/twin/capabilities.json`. Streamlit reads it directly, and a generator produces `docs/ESP32_CAPABILITIES.md` from the same source.
4. Represent the expected classic ESP32 boot sequence, GPIO constraints, network stack layers, virtual sensor path, memory regions, and unknown CPU/RTOS state as separate, provenance-tagged values.
5. Prevent model-created values from carrying `MEASURED`. Physical measurement requires a separate instrumentation path and a recorded method.
6. Embed Espressif's hosted ESP-EMU page and provide a direct-link fallback. The user chooses the chip and loads a merged firmware image in that page. Firmware bytes and emulator state are not sent to or read by the Streamlit server.
7. Build the reference ESP-IDF image and publish it as a short-lived CI artifact. The artifact can be downloaded and selected in the browser emulator.
8. Mark the classic ESP32 DAC, capacitive touch, and ULP as unsupported by ESP-EMU, based on its published feature matrix. Keep partial support explicit for ADC and RTC-related behavior.
9. Leave MAC/PHY/RF implementation, analog behavior, hidden microarchitecture, runtime task data, register values, heap usage, and physical measurements unknown unless a future instrumented backend provides evidence.

## Consequences

- Users can inspect and configure session-only twin state without affecting the existing Security Simulation or any device.
- Peripheral support and known blind spots are visible in the UI and generated documentation.
- The official ESP-EMU UI provides firmware execution, serial output, and its own runtime panels. SPECTRA cannot capture those values from the cross-origin iframe, so there is no combined SPECTRA event stream yet.
- The firmware artifact is the output of an intentionally vulnerable reference project. It must only be used with authorized, isolated testing. No network relay is connected by default.
- ESP-EMU capability classifications can change upstream. Maintainers must review the official feature matrix and regenerate the documentation when updating the JSON source.
- Live Hardware remains an explicit USB serial probe only. Continuous telemetry, attack execution, flash writes, and GPIO control are not part of this ADR.

## Verification expectations

- Unit tests cover evidence tags, boot sequence, GPIO constraints and routing, capability coverage, sensor trace uncertainty, emulator parsing, and absence of `MEASURED` model values.
- Streamlit `AppTest` covers all four modes and checks the existing simulation state remains independent.
- The Python verification workflow checks generated documentation and runs focused tests.
- ESP-IDF CI builds and merges the classic ESP32 reference firmware. A hosted artifact is not proof that firmware was run in ESP-EMU or on hardware.
- Physical behavior and calibrated measurements remain unverified until run on a recorded board and instrument setup.
