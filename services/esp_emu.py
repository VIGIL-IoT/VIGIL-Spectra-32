"""Safe metadata and bounded parsing helpers for the official ESP-EMU browser."""

from __future__ import annotations

from dataclasses import dataclass
import re

from spectra.twin.evidence import EvidenceKind, EvidenceValue


ESP_EMULATOR_URL = "https://espressif.github.io/esp-emulator/"
_MAX_INPUT_BYTES = 65_536
_MAX_LINES = 500
_SERIAL_EVENT = re.compile(r"^\s*[IWEVDF]\s*\(\s*(?P<tick>\d+)\s*\)\s*(?P<tag>[A-Za-z0-9_.-]+):\s*(?P<message>.+?)\s*$")


@dataclass(frozen=True)
class ParsedEmulatorEvent:
    tick: int
    tag: str
    message: str
    evidence: EvidenceValue[str]


@dataclass(frozen=True)
class EmulatorLaunchInfo:
    url: str
    fallback_url: str
    target_chip: str
    firmware_stays_in_browser: bool
    runtime_visible_to_spectra: bool
    note: str


def emulator_launch_info() -> EmulatorLaunchInfo:
    """Return the official hosted entry point and its explicit iframe fallback."""
    return EmulatorLaunchInfo(
        url=ESP_EMULATOR_URL,
        fallback_url=ESP_EMULATOR_URL,
        target_chip="ESP32",
        firmware_stays_in_browser=True,
        runtime_visible_to_spectra=False,
        note="Hosted ESP-EMU availability and runtime output are not probed by the Streamlit server.",
    )


def parse_emulator_output(text: str) -> tuple[ParsedEmulatorEvent, ...]:
    """Parse ESP-IDF-style lines while marking pasted text as unattested."""
    encoded = text.encode("utf-8", errors="replace")
    if len(encoded) > _MAX_INPUT_BYTES:
        raise ValueError(f"Console text exceeds {_MAX_INPUT_BYTES} bytes")
    events: list[ParsedEmulatorEvent] = []
    for line in text.splitlines()[:_MAX_LINES]:
        match = _SERIAL_EVENT.match(line)
        if not match:
            continue
        message = match.group("message")[:512]
        tag = match.group("tag")[:64]
        events.append(
            ParsedEmulatorEvent(
                tick=int(match.group("tick")),
                tag=tag,
                message=message,
                evidence=EvidenceValue(
                    value=message,
                    evidence=(EvidenceKind.INFERRED,),
                    source="Pasted console text; emulator origin is unverified",
                    confidence="low",
                    notes="Parsed syntax does not prove that this text came from ESP-EMU or a real ESP32.",
                ),
            )
        )
    return tuple(events)
