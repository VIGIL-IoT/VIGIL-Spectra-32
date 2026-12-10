"""Conservative GPIO configuration model for the classic ESP32."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from spectra.twin.evidence import EvidenceKind


GPIO_NUMBERS = frozenset((*range(0, 20), 21, 22, 23, 25, 26, 27, 32, 33, 34, 35, 36, 37, 38, 39))
FLASH_RESERVED_GPIO = frozenset(range(6, 12))
INPUT_ONLY_GPIO = frozenset(range(34, 40))
STRAPPING_GPIO = frozenset({0, 2, 5, 12, 15})
GPIO_SOURCE = "Espressif ESP32 GPIO guide and technical reference"

Direction = Literal["INPUT", "OUTPUT"]
Level = Literal["LOW", "HIGH", "UNKNOWN"]


class GPIOConfigurationError(ValueError):
    """Raised when a selected GPIO violates a documented classic ESP32 limit."""


@dataclass(frozen=True)
class GPIOPinState:
    number: int
    direction: str
    level: str
    iomux_function: str
    matrix_route: str
    pull: str
    drive_capability: str
    interrupt: str
    connected_component: str
    last_transition: str
    owner: str
    evidence: tuple[EvidenceKind, ...]
    source: str = GPIO_SOURCE
    confidence: str = "medium"
    notes: str = ""


def configure_pin(
    *,
    number: int,
    direction: Direction,
    level: Level,
    matrix_route: str = "",
    pull: str = "DISABLED",
    interrupt: str = "DISABLED",
    connected_component: str = "Unconnected",
    owner: str = "Twin configuration",
    previous_level: str = "UNKNOWN",
    transition_index: int = 0,
) -> tuple[GPIOPinState, list[str]]:
    """Configure a modeled GPIO and return explicit review warnings."""
    if number not in GPIO_NUMBERS:
        raise GPIOConfigurationError(f"GPIO{number} is not a general-purpose pin on classic ESP32")
    if number in FLASH_RESERVED_GPIO:
        raise GPIOConfigurationError(f"GPIO{number} is reserved for module SPI flash and must not be used as a general output")
    if direction not in {"INPUT", "OUTPUT"}:
        raise GPIOConfigurationError("Direction must be INPUT or OUTPUT")
    if level not in {"LOW", "HIGH", "UNKNOWN"}:
        raise GPIOConfigurationError("Level must be LOW, HIGH, or UNKNOWN")
    if number in INPUT_ONLY_GPIO and direction == "OUTPUT":
        raise GPIOConfigurationError(f"GPIO{number} is input-only on classic ESP32")
    if number in INPUT_ONLY_GPIO and pull.upper() not in {"DISABLED", "NONE"}:
        raise GPIOConfigurationError(f"GPIO{number} has no software-enabled internal pull-up or pull-down")

    warnings: list[str] = []
    if number in STRAPPING_GPIO:
        warnings.append("Strapping pin: an external level during reset can affect boot configuration. Review the exact module and board before wiring.")
    notes = "Signal routing is modeled through IO MUX/GPIO Matrix. The full pin-function table and external circuit are not modeled."
    if number in INPUT_ONLY_GPIO:
        notes += " Input-only pin; internal pull resistors are unavailable."
    if number in FLASH_RESERVED_GPIO:
        notes += " SPI0/1 flash connection is reserved."

    changed = level in {"LOW", "HIGH"} and previous_level != level
    last_transition = f"Twin event {transition_index + 1}" if changed else "No modeled transition"
    return GPIOPinState(
        number=number,
        direction=direction,
        level=level,
        iomux_function="GPIO",
        matrix_route=matrix_route or "GPIO",
        pull=pull.upper(),
        drive_capability="Documented GPIO pad; electrical limits depend on exact chip and board",
        interrupt=interrupt,
        connected_component=connected_component,
        last_transition=last_transition,
        owner=owner,
        evidence=(EvidenceKind.DOCUMENTED, EvidenceKind.INFERRED),
        confidence="medium",
        notes=notes,
    ), warnings
