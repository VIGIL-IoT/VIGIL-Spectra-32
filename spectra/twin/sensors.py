"""Virtual sensor attachment and evidence-aware path representation."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from spectra.twin.evidence import EvidenceKind


class SensorInterface(StrEnum):
    I2C = "I2C"
    SPI = "SPI"
    UART = "UART"
    GPIO = "GPIO"
    ANALOG = "Analog"


@dataclass(frozen=True)
class SensorPathStep:
    label: str
    value: str
    evidence: tuple[EvidenceKind, ...]
    source: str
    confidence: str
    note: str


def build_sensor_trace(
    *,
    interface: SensorInterface,
    sensor_name: str,
    pin: int,
    peripheral: str,
    task_name: str,
) -> tuple[SensorPathStep, ...]:
    """Describe a virtual sensor path without claiming firmware causality."""
    bus = interface.value
    return (
        SensorPathStep("Sensor", sensor_name, (EvidenceKind.INFERRED,), "User model configuration", "low", "Virtual attachment selected in SPECTRA; no physical sensor is connected."),
        SensorPathStep("Pin", f"GPIO{pin}", (EvidenceKind.DOCUMENTED, EvidenceKind.INFERRED), "ESP-IDF GPIO guide and user model configuration", "medium", f"Selected {bus} interface pin; exact board wiring is unverified."),
        SensorPathStep("IO MUX / GPIO Matrix", f"GPIO{pin} routing", (EvidenceKind.DOCUMENTED,), "ESP-IDF GPIO guide", "high", "The classic ESP32 can route supported peripheral signals through IO MUX/GPIO Matrix; supported signal combinations depend on the target."),
        SensorPathStep("Peripheral", peripheral, (EvidenceKind.DOCUMENTED, EvidenceKind.INFERRED), "ESP-IDF peripheral guide and user model configuration", "medium", f"{bus} peripheral path is represented. No firmware register event was captured."),
        SensorPathStep("FIFO / DMA / register", "Runtime state unavailable", (EvidenceKind.UNSUPPORTED,), "SPECTRA Behavioral Twin scope", "unknown", "SPECTRA does not read live registers or DMA state in this behavioral mode."),
        SensorPathStep("ISR / driver", "Not observed", (EvidenceKind.INFERRED,), "Firmware-dependent behavior", "low", "Driver and interrupt behavior depends on firmware configuration and execution."),
        SensorPathStep("FreeRTOS task", task_name, (EvidenceKind.INFERRED,), "User model annotation", "low", "Task association is a user-selected model annotation, not a scheduler trace."),
        SensorPathStep("Application", "Firmware-defined", (EvidenceKind.INFERRED,), "Firmware-dependent behavior", "low", "The model does not establish which application code consumes the sensor data."),
        SensorPathStep("Network", "Not observed", (EvidenceKind.INFERRED,), "No network trace attached", "unknown", "No causal path from the sensor to network activity is asserted."),
    )
