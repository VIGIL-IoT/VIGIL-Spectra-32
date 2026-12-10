"""Provenance tags for values displayed by the ESP32 behavioral twin."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Generic, TypeVar


class EvidenceKind(StrEnum):
    DOCUMENTED = "DOCUMENTED"
    SOURCE_VERIFIED = "SOURCE_VERIFIED"
    EMULATED = "EMULATED"
    INFERRED = "INFERRED"
    MEASURED = "MEASURED"
    PROPRIETARY_UNKNOWN = "PROPRIETARY_UNKNOWN"
    UNSUPPORTED = "UNSUPPORTED"


Confidence = str
T = TypeVar("T")


@dataclass(frozen=True)
class EvidenceValue(Generic[T]):
    value: T
    evidence: tuple[EvidenceKind, ...]
    source: str
    confidence: Confidence
    notes: str = ""


def model_value(
    value: T,
    evidence: EvidenceKind,
    source: str,
    *,
    confidence: Confidence = "high",
    notes: str = "",
) -> EvidenceValue[T]:
    """Create a model value and prevent it from claiming physical measurement."""
    if evidence == EvidenceKind.MEASURED:
        raise ValueError("A software model cannot label its output MEASURED")
    if not source.strip():
        raise ValueError("Evidence source must be specified")
    if confidence not in {"high", "medium", "low", "unknown"}:
        raise ValueError("Confidence must be high, medium, low, or unknown")
    return EvidenceValue(value, (evidence,), source.strip(), confidence, notes.strip())
