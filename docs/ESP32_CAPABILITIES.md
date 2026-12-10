# ESP32 Capability and Evidence Matrix

This file is generated from [`spectra/twin/capabilities.json`](../spectra/twin/capabilities.json), the same matrix rendered by the Streamlit twin. Edit that JSON file, then run `python tools/generate_twin_capabilities.py`.

Target: **classic ESP32**, **ESP32**, Xtensa LX6 dual-core. The module name is a reference profile only. Module variants and development boards differ. The selected WROOM reference is not a physical-board identification.

`DOCUMENTED` describes public documentation. `SOURCE_VERIFIED` means the relevant software path is available in ESP-IDF source. `EMULATED` or `PARTIAL` describes Espressif ESP-EMU support only. SPECTRA's current behavioral model is not a firmware emulator and does not claim live device measurements.

| Subsystem | ESP-EMU | SPECTRA support | Confidence |
| --- | --- | --- | --- |
| GPIO, IO MUX, and GPIO Matrix | EMULATED | BEHAVIORAL_MODEL | high |
| UART | EMULATED | OFFICIAL_EMULATOR_ONLY | high |
| I2C master | EMULATED | BEHAVIORAL_MODEL | high |
| SPI master | EMULATED | BEHAVIORAL_MODEL | high |
| System and general-purpose timers | EMULATED | DOCUMENTED_ONLY | unknown |
| Watchdogs | EMULATED | DOCUMENTED_ONLY | unknown |
| LEDC PWM | EMULATED | OFFICIAL_EMULATOR_ONLY | high |
| Remote Control peripheral | EMULATED | OFFICIAL_EMULATOR_ONLY | high |
| MCPWM | EMULATED | OFFICIAL_EMULATOR_ONLY | high |
| I2S | EMULATED | OFFICIAL_EMULATOR_ONLY | high |
| ADC one-shot reads | PARTIAL | BEHAVIORAL_MODEL | medium |
| DAC | UNSUPPORTED | DOCUMENTED_ONLY | unknown |
| Capacitive touch | UNSUPPORTED | DOCUMENTED_ONLY | unknown |
| RTC controller and RTC IO | PARTIAL | DOCUMENTED_ONLY | unknown |
| ULP coprocessor | UNSUPPORTED | DOCUMENTED_ONLY | unknown |
| GDMA and peripheral DMA paths | PARTIAL | DOCUMENTED_ONLY | unknown |
| Xtensa LX6 cores and registers | EMULATED | OFFICIAL_EMULATOR_ONLY | high |
| FreeRTOS tasks and scheduler | FIRMWARE_EXECUTES | UNAVAILABLE_WITHOUT_TRACE | unknown |
| IRAM, DRAM, flash mapping, and heap | EMULATED | DOCUMENTED_ONLY | unknown |
| Wi-Fi stack and 2.4 GHz connection | EMULATED | BEHAVIORAL_MODEL | high |
| Bluetooth LE | EMULATED | OFFICIAL_EMULATOR_ONLY | high |
| Virtual sensor co-simulation | EMULATED | INFERRED_TRACE_ONLY | medium |

## Evidence interpretation

- SPECTRA labels an expected boot stage and configured GPIO values as model state. They are not observations from a running processor.
- ESP-EMU runs real firmware in its emulator. Its serial console and runtime view are provided by Espressif. The hosted page is cross-origin, so SPECTRA does not read or store its console or register state.
- The sensor path after the configured interface is marked `INFERRED` unless a firmware trace establishes the relationship.
- The classic ESP32 DAC, capacitive touch, and ULP coprocessor are explicitly marked unsupported in ESP-EMU's current feature matrix. SPECTRA does not substitute a fabricated emulation for them.
- `MEASURED` is reserved for observations made on physical hardware with the instrument, configuration, and method recorded.

## Evidence details

### GPIO, IO MUX, and GPIO Matrix

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: DOCUMENTED; selected runtime registers visible only in ESP-EMU UI
- Experimentally observable through: Pin configuration can be observed in firmware logs, emulator state, or hardware probes
- Current SPECTRA model state: GPIO metadata is documented. Direction, level, and route changes are session-only model inputs.
- ESP-EMU support: `EMULATED`.
- Proprietary or unknown internals: Unknown and not inferred by SPECTRA.
- Known blind spots: Twin pin levels and routes are model state unless an emulator or physical observer supplies them. Board wiring is not identified.
- Sources: [ESP-IDF 6.1 GPIO and RTC GPIO guide for ESP32](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/gpio.html), [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md).

### UART

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: DOCUMENTED; serial output is exposed by ESP-EMU
- Experimentally observable through: Firmware serial output or a physical logic analyzer
- Current SPECTRA model state: No UART signal is modeled by SPECTRA. The emulator console is separate.
- ESP-EMU support: `EMULATED`.
- Proprietary or unknown internals: Unknown and not inferred by SPECTRA.
- Known blind spots: SPECTRA does not capture the cross-origin emulator console or host UART signals.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md), [Espressif ESP-EMU browser guide](https://github.com/espressif/esp-emulator/blob/main/docs/guides/BROWSER.md).

### I2C master

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: DOCUMENTED; full live register state is not imported by SPECTRA
- Experimentally observable through: Firmware output, ESP-EMU virtual parts, or a physical bus analyzer
- Current SPECTRA model state: The virtual sensor trace is an annotation. No I2C transactions execute.
- ESP-EMU support: `EMULATED`.
- Proprietary or unknown internals: Unknown and not inferred by SPECTRA.
- Known blind spots: The SPECTRA sensor path does not execute a firmware driver or generate bus transactions.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md), [Espressif ESP-EMU browser guide](https://github.com/espressif/esp-emulator/blob/main/docs/guides/BROWSER.md).

### SPI master

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: DOCUMENTED; full live register state is not imported by SPECTRA
- Experimentally observable through: ESP-EMU virtual parts or a physical bus analyzer
- Current SPECTRA model state: The virtual sensor trace is an annotation. No SPI transactions execute.
- ESP-EMU support: `EMULATED`.
- Proprietary or unknown internals: Unknown and not inferred by SPECTRA.
- Known blind spots: SPECTRA does not execute SPI firmware or capture clocked transactions.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md), [Espressif ESP-EMU browser guide](https://github.com/espressif/esp-emulator/blob/main/docs/guides/BROWSER.md).

### System and general-purpose timers

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: DOCUMENTED
- Experimentally observable through: Firmware timing output or ESP-EMU trace
- Current SPECTRA model state: Expected and documented behavior only. No timer counter is supplied.
- ESP-EMU support: `EMULATED`.
- Proprietary or unknown internals: Unknown and not inferred by SPECTRA.
- Known blind spots: No timer register value or wall-clock timing is produced by the behavioral model.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md), [ESP-IDF application startup flow for ESP32](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/startup.html).

### Watchdogs

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: DOCUMENTED
- Experimentally observable through: Reset reason and firmware trace when available
- Current SPECTRA model state: Documented configuration only. No timeout or reset event is generated.
- ESP-EMU support: `EMULATED`.
- Proprietary or unknown internals: Unknown and not inferred by SPECTRA.
- Known blind spots: Watchdog timeout, reset cause, and recovery are not simulated as measured events.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md), [ESP-IDF application startup flow for ESP32](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/startup.html).

### LEDC PWM

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: DOCUMENTED
- Experimentally observable through: ESP-EMU or external logic analyzer
- Current SPECTRA model state: Capability information only. No PWM waveform or duty cycle is generated.
- ESP-EMU support: `EMULATED`.
- Proprietary or unknown internals: Unknown and not inferred by SPECTRA.
- Known blind spots: No PWM waveform, frequency, duty cycle, or jitter is synthesized by SPECTRA.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md).

### Remote Control peripheral

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: DOCUMENTED
- Experimentally observable through: ESP-EMU virtual parts or external timing equipment
- Current SPECTRA model state: Capability information only. No RMT waveform or timing is generated.
- ESP-EMU support: `EMULATED`.
- Proprietary or unknown internals: Unknown and not inferred by SPECTRA.
- Known blind spots: SPECTRA does not generate or time RMT waveforms.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md), [Espressif ESP-EMU browser guide](https://github.com/espressif/esp-emulator/blob/main/docs/guides/BROWSER.md).

### MCPWM

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: DOCUMENTED
- Experimentally observable through: ESP-EMU or external logic analyzer
- Current SPECTRA model state: Capability information only. No motor, servo, or PWM output is generated.
- ESP-EMU support: `EMULATED`.
- Proprietary or unknown internals: Unknown and not inferred by SPECTRA.
- Known blind spots: No physical motor, servo, PWM output, or safety interlock is modeled as real.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md).

### I2S

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: DOCUMENTED
- Experimentally observable through: ESP-EMU virtual audio parts or external audio equipment
- Current SPECTRA model state: Capability information only. No audio samples or DMA data are generated.
- ESP-EMU support: `EMULATED`.
- Proprietary or unknown internals: Unknown and not inferred by SPECTRA.
- Known blind spots: SPECTRA does not synthesize or record audio samples.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md), [Espressif ESP-EMU browser guide](https://github.com/espressif/esp-emulator/blob/main/docs/guides/BROWSER.md).

### ADC one-shot reads

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: DOCUMENTED
- Experimentally observable through: ESP-EMU virtual analog part or physical voltage measurement
- Current SPECTRA model state: Capability information only. No analog sample or calibrated voltage is generated.
- ESP-EMU support: `PARTIAL`.
- Proprietary or unknown internals: Analog circuit behavior, calibration, and device-specific variation are not modeled.
- Known blind spots: ESP-EMU documents one-shot ADC support; analog accuracy, noise, calibration, and continuous mode are not implied.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md), [Espressif ESP-EMU browser guide](https://github.com/espressif/esp-emulator/blob/main/docs/guides/BROWSER.md).

### DAC

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: DOCUMENTED
- Experimentally observable through: Physical voltage measurement required
- Current SPECTRA model state: Documented support only. No analog output is available in ESP-EMU or SPECTRA.
- ESP-EMU support: `UNSUPPORTED`.
- Proprietary or unknown internals: Analog circuit behavior, calibration, and device-specific variation are not modeled.
- Known blind spots: ESP-EMU does not emulate the classic ESP32 DAC. No analog output is produced by SPECTRA.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md).

### Capacitive touch

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: DOCUMENTED
- Experimentally observable through: Physical sensor measurement required
- Current SPECTRA model state: Documented support only. No capacitance or touch value is generated.
- ESP-EMU support: `UNSUPPORTED`.
- Proprietary or unknown internals: Analog circuit behavior, calibration, and device-specific variation are not modeled.
- Known blind spots: ESP-EMU does not emulate classic ESP32 touch. Analog capacitance behavior is not modeled.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md).

### RTC controller and RTC IO

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: DOCUMENTED; partial runtime visibility in ESP-EMU
- Experimentally observable through: Firmware wake-up events, emulator, or hardware trace
- Current SPECTRA model state: Expected boot and wake documentation only. No sleep or wake transition is run.
- ESP-EMU support: `PARTIAL`.
- Proprietary or unknown internals: Unknown and not inferred by SPECTRA.
- Known blind spots: ESP-EMU documents timer and GPIO wake behavior; other wake sources differ and require target-specific checks.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md), [ESP-IDF application startup flow for ESP32](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/startup.html).

### ULP coprocessor

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: DOCUMENTED
- Experimentally observable through: Firmware trace or physical hardware required
- Current SPECTRA model state: Documented support only. No ULP firmware runs in this twin.
- ESP-EMU support: `UNSUPPORTED`.
- Proprietary or unknown internals: Unknown and not inferred by SPECTRA.
- Known blind spots: The classic ESP32 ULP coprocessor is not emulated by ESP-EMU.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md).

### GDMA and peripheral DMA paths

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: DOCUMENTED; live buffer and descriptor state is not imported by SPECTRA
- Experimentally observable through: Firmware trace, emulator memory view, or hardware trace
- Current SPECTRA model state: Capability information only. No descriptors, buffers, or transfer events are generated.
- ESP-EMU support: `PARTIAL`.
- Proprietary or unknown internals: Unknown and not inferred by SPECTRA.
- Known blind spots: DMA behavior is peripheral and firmware dependent; no descriptor or buffer values are fabricated.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md).

### Xtensa LX6 cores and registers

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: ESP-EMU browser dashboard exposes selected core registers and memory views
- Experimentally observable through: ESP-EMU or a debugger trace
- Current SPECTRA model state: Dual-core topology is documented. Program counters and register values are unavailable in SPECTRA.
- ESP-EMU support: `EMULATED`.
- Proprietary or unknown internals: Undocumented Xtensa implementation details below the architectural model are treated as proprietary or unknown.
- Known blind spots: SPECTRA cannot inspect the cross-origin emulator dashboard. Hidden pipelines and transistor-level state remain unknown.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md), [Espressif ESP-EMU browser guide](https://github.com/espressif/esp-emulator/blob/main/docs/guides/BROWSER.md), [ESP-IDF application startup flow for ESP32](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/startup.html).

### FreeRTOS tasks and scheduler

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: Task trace is available through ESP-EMU host trace; not imported into SPECTRA
- Experimentally observable through: Firmware trace, emulator trace, or debugger
- Current SPECTRA model state: Task list, priority, state, stack, and scheduler timing are unavailable without a firmware trace.
- ESP-EMU support: `FIRMWARE_EXECUTES`.
- Proprietary or unknown internals: Unknown and not inferred by SPECTRA.
- Known blind spots: Task names, priority, state, stack, and scheduler timing are unknown until firmware emits or exports a trace.
- Sources: [ESP-IDF application startup flow for ESP32](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/startup.html), [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md).

### IRAM, DRAM, flash mapping, and heap

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: ESP-EMU exposes an address-based memory view; SPECTRA does not receive it
- Experimentally observable through: Emulator memory view, firmware heap APIs, or debugger
- Current SPECTRA model state: Memory region names are documented. Address map and runtime occupancy are not populated.
- ESP-EMU support: `EMULATED`.
- Proprietary or unknown internals: Unknown and not inferred by SPECTRA.
- Known blind spots: Addresses, mapping, occupancy, and heap usage depend on firmware and chip configuration.
- Sources: [ESP-IDF memory types](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/memory-types.html), [Espressif ESP-EMU browser guide](https://github.com/espressif/esp-emulator/blob/main/docs/guides/BROWSER.md).

### Wi-Fi stack and 2.4 GHz connection

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: Selected public configuration and event state; not low-level radio internals
- Experimentally observable through: ESP-EMU network panel, firmware events, or RF equipment
- Current SPECTRA model state: The software network stack path is documented. No radio association, RSSI, packet, or RF state is populated.
- ESP-EMU support: `EMULATED`.
- Proprietary or unknown internals: Controller implementation and low-level radio behavior are partially opaque and are not inferred.
- Known blind spots: Emulated Wi-Fi is not physical RF. MAC, PHY, antenna, interference, and RF measurements are not supplied by this twin.
- Sources: [ESP-IDF lwIP guide for ESP32](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/lwip.html), [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md), [Espressif ESP-EMU browser guide](https://github.com/espressif/esp-emulator/blob/main/docs/guides/BROWSER.md).

### Bluetooth LE

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: No SPECTRA runtime register feed
- Experimentally observable through: ESP-EMU virtual controller or physical Bluetooth adapter
- Current SPECTRA model state: Capability information only. No Bluetooth link or controller state is modeled.
- ESP-EMU support: `EMULATED`.
- Proprietary or unknown internals: Controller implementation and low-level radio behavior are partially opaque and are not inferred.
- Known blind spots: SPECTRA does not model over-the-air behavior, real controller state, or nearby devices.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md), [Espressif ESP-EMU browser guide](https://github.com/espressif/esp-emulator/blob/main/docs/guides/BROWSER.md).

### Virtual sensor co-simulation

- Public documentation: `DOCUMENTED`.
- ESP-IDF driver visibility: Public ESP-IDF driver APIs and implementation are inspectable where source is available; ROM and some binary components remain opaque.
- Register visibility: Part state is available in ESP-EMU browser examples
- Experimentally observable through: ESP-EMU browser virtual parts; no physical measurement
- Current SPECTRA model state: The user-selected sensor path is an annotation and is not connected to ESP-EMU virtual-part state.
- ESP-EMU support: `EMULATED`.
- Proprietary or unknown internals: Unknown and not inferred by SPECTRA.
- Known blind spots: SPECTRA's sensor path is an annotated model and is not connected to ESP-EMU's cross-origin virtual-part state.
- Sources: [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md), [Espressif ESP-EMU browser guide](https://github.com/espressif/esp-emulator/blob/main/docs/guides/BROWSER.md).

## Sources

- [ESP-IDF 6.1 GPIO and RTC GPIO guide for ESP32](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/gpio.html)
- [ESP-IDF application startup flow for ESP32](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/startup.html)
- [ESP-IDF lwIP guide for ESP32](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/lwip.html)
- [Espressif ESP-EMU feature matrix](https://github.com/espressif/esp-emulator/blob/main/docs/guides/FEATURES.md)
- [Espressif ESP-EMU browser guide](https://github.com/espressif/esp-emulator/blob/main/docs/guides/BROWSER.md)
- [ESP-IDF memory types](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/memory-types.html)
- [ESP-IDF OTA rollback and anti-rollback](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/system/ota.html)
- [ESP-IDF idf.py merge-bin command](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-guides/tools/idf-py.html)
- [ESP32-DevKitC V4 user guide](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html)
