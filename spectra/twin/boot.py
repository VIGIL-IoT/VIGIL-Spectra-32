"""Step-able expected ESP-IDF boot sequence, not a boot observation."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from spectra.twin.evidence import EvidenceKind


class BootStage(StrEnum):
    RESET = "Reset asserted"
    ROM = "Mask ROM bootloader"
    STRAP_EVALUATION = "Strap evaluation"
    FLASH_BOOTLOADER = "Second-stage ESP-IDF bootloader"
    PARTITION_SELECTION = "Partition selection"
    APPLICATION_STARTUP = "Application startup"
    FREERTOS = "FreeRTOS scheduler"
    APP_MAIN = "app_main()"


BOOT_SEQUENCE = (
    BootStage.RESET,
    BootStage.ROM,
    BootStage.STRAP_EVALUATION,
    BootStage.FLASH_BOOTLOADER,
    BootStage.PARTITION_SELECTION,
    BootStage.APPLICATION_STARTUP,
    BootStage.FREERTOS,
    BootStage.APP_MAIN,
)


@dataclass(frozen=True)
class BootEvent:
    index: int
    stage: BootStage
    evidence: EvidenceKind = EvidenceKind.DOCUMENTED
    source: str = "ESP-IDF application startup guide and ESP-EMU feature guide"
    confidence: str = "high"
    note: str = "Expected ESP-IDF sequence. This event was not observed on a device."


@dataclass
class BootModel:
    stage_index: int = 0
    reset_reason: str = "Unknown until firmware or hardware reports it"
    events: list[BootEvent] = field(default_factory=lambda: [BootEvent(0, BootStage.RESET)])

    @property
    def stage(self) -> BootStage:
        return BOOT_SEQUENCE[self.stage_index]

    def advance(self) -> BootStage:
        if self.stage_index < len(BOOT_SEQUENCE) - 1:
            self.stage_index += 1
            event = BootEvent(self.stage_index, self.stage)
            self.events.append(event)
        return self.stage

    def reset(self, reason: str = "Reset reason not observed") -> None:
        self.stage_index = 0
        self.reset_reason = reason
        self.events = [BootEvent(0, BootStage.RESET, note="Twin reset requested in software; physical reset was not asserted.")]
