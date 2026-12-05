# Changelog

This file records versioned project changes and verification scope. It is not a research-results log. Released source snapshots and assets are available from [GitHub Releases](https://github.com/VIGIL-IoT/VIGIL-Spectra-32/releases).

## [Unreleased]

### Added

- Versioned software telemetry from the Python Virtual Node, a loopback MQTT-to-SQLite Edge Gateway, bounded device history and explainable alerts, read-only local API routes, and a separate Streamlit Gateway view with CSV export.
- Edge Gateway setup and safety documentation. The path reports software-model telemetry only and does not connect dashboard controls to device commands.

### Fixed

- Close HTTP error response streams after translating gateway errors into the dashboard's unavailable state.

### Verification status

- Local verification passed: Ruff, compileall, documentation hygiene, 70 unit and dashboard tests (one Mosquitto-dependent integration skipped because the broker is not installed locally), and pip-audit. Hosted CI and broker-backed integration evidence remain pending.

### Limitations

- The gateway is unauthenticated and unencrypted on loopback, and it ingests only the Python simulation schema. It does not provide ESP-IDF telemetry, physical-device monitoring, or hardware-in-loop evidence.

## [0.3.0] - 2026-11-02

### Added

- A separate session-only Chaos Lab with eight deterministic ESP32 IoT node failure scenarios, ten simulated seconds per run, Vulnerable/Hardened comparisons, a logical board path, service-availability chart, metrics, and event timeline.
- EXP-02, a reproducible behavioral-resilience protocol with explicit research questions, model hypotheses, controls, formulas, and physical-testing exclusions.
- An ADR and requirements traceability for Chaos Lab's execution boundary and modeled outcomes.

### Improved

- Responsive Chaos Lab experiment controls at tablet and phone widths; the tablet action label remains fully visible.
- Versioned device state initializes the Chaos model independently from security-event counters.

### Verification

- Local Python quality checks passed on Python 3.14; exact-tag Python matrix and ESP-IDF classic ESP32 build are release gates. `release-manifest.json` records the source commit, workflow runs, and asset digests.

### Limitations

- Chaos Lab is a deterministic software behavior model. It does not inject physical faults, send network traffic, control an ESP32, or report measured resilience.

## [0.2.1] - 2026-11-01

### Improved

- Release provenance now includes the exact ESP-IDF Component Manager dependency lock from the tagged firmware build and verifies its checksum alongside the runtime SBOM.
- Enabled GitHub Secret Scanning and push protection for the public repository.

### Verification

- Exact-tag Python quality and dependency audit passed in [run 41331976344](https://github.com/VIGIL-IoT/VIGIL-Spectra-32/actions/runs/41331976344); the ESP-IDF 6.1 classic ESP32 build passed in [run 41331976521](https://github.com/VIGIL-IoT/VIGIL-Spectra-32/actions/runs/41331976521).

### Limitations

- The ESP-IDF lock covers Component Manager-resolved components only; it is not a complete firmware SBOM. No physical ESP32 validation or security experiment is included.

## [0.2.0] - 2026-11-01

### Added

- Loopback Mosquitto integration coverage for the standalone Python node's MQTT command and status flow, including rejection of invalid commands.
- A release process that pairs each release tag with a verified runtime SBOM, checksum, and source manifest.

### Improved

- Readable zero-based session-counter chart with visible latest samples and distinct time labels.
- VIGIL-IoT dashboard colors and locally bundled, licensed typefaces.

### Verification

- Exact-tag Python quality and MQTT integration passed in [run 41323154657](https://github.com/VIGIL-IoT/VIGIL-Spectra-32/actions/runs/41323154657); the ESP-IDF build passed in [run 41323154363](https://github.com/VIGIL-IoT/VIGIL-Spectra-32/actions/runs/41323154363). The release includes a version-matched SBOM and provenance manifest.

### Limitations

- No physical-board validation, hardware-in-loop test, or security experiment is included. The Streamlit scenarios remain a session-local software model.

## [0.1.0] - 2026-11-01

### Added

- Initial VIGIL-IoT / SPECTRA-32 research prototype: Streamlit behavior model, representative ESP32 DevKit board, scenario controls, host-side chip identification, separate loopback HTTP/MQTT node, and classic ESP32 reference firmware.
- Research protocols, safety and limitations guidance, architecture and traceability documentation, and CI for Python quality and ESP-IDF builds.
- CycloneDX 1.5 runtime SBOM artifact generation and validation in Python 3.14 CI.

### Verification

- Exact-tag Python quality run [41323154451](https://github.com/VIGIL-IoT/VIGIL-Spectra-32/actions/runs/41323154451) and ESP-IDF firmware build [41323154494](https://github.com/VIGIL-IoT/VIGIL-Spectra-32/actions/runs/41323154494) passed before publication. The release includes a version-matched runtime SBOM and provenance manifest.

### Limitations

- The dashboard does not drive the separate node or physical firmware. No physical-board test, attack/defense experiment, or measured result is included.
