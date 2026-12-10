"""Load and validate the machine-readable classic ESP32 capability matrix."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


MATRIX_PATH = Path(__file__).with_name("capabilities.json")


def load_capability_matrix() -> dict[str, Any]:
    """Read the single source of truth used by the dashboard and documentation."""
    matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
    if matrix.get("schema_version") != 1:
        raise ValueError("Unsupported ESP32 capability matrix schema")
    if not isinstance(matrix.get("sources"), list) or not matrix["sources"]:
        raise ValueError("Capability matrix must cite its sources")
    ids = [item.get("id") for item in matrix.get("capabilities", [])]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Capability IDs must be present and unique")
    source_ids = {source.get("id") for source in matrix["sources"]}
    required = {
        "public_docs",
        "driver_visibility",
        "register_visibility",
        "experimentally_observable",
        "current_modeled_state",
        "esp_emulator",
        "spectra_support",
        "confidence",
        "proprietary_internals",
        "blind_spots",
        "source_refs",
    }
    for item in matrix["capabilities"]:
        if not required.issubset(item):
            raise ValueError(f"Capability {item.get('id', '<unknown>')} is missing a required evidence field")
        if not item["source_refs"] or not set(item["source_refs"]).issubset(source_ids):
            raise ValueError(f"Capability {item['id']} contains unknown source references")
    return matrix


def render_capability_markdown(matrix: dict[str, Any] | None = None) -> str:
    """Render the documentation table from the same data consumed by Streamlit."""
    matrix = matrix or load_capability_matrix()
    target = matrix["target"]
    columns = ("Subsystem", "ESP-EMU", "SPECTRA support", "Confidence")
    lines = [
        "# ESP32 Capability and Evidence Matrix",
        "",
        "This file is generated from [`spectra/twin/capabilities.json`](../spectra/twin/capabilities.json), the same matrix rendered by the Streamlit twin. Edit that JSON file, then run `python tools/generate_twin_capabilities.py`.",
        "",
        f"Target: **{target['family']}**, **{target['soc']}**, {target['cpu_architecture']}. The module name is a reference profile only. {target['scope_note']}",
        "",
        "`DOCUMENTED` describes public documentation. `SOURCE_VERIFIED` means the relevant software path is available in ESP-IDF source. `EMULATED` or `PARTIAL` describes Espressif ESP-EMU support only. SPECTRA's current behavioral model is not a firmware emulator and does not claim live device measurements.",
        "",
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join("---" for _ in columns) + " |",
    ]
    for item in matrix["capabilities"]:
        values = (item["label"], item["esp_emulator"], item["spectra_support"], item["confidence"])
        lines.append("| " + " | ".join(_table_cell(value) for value in values) + " |")
    lines.extend(
        (
            "",
            "## Evidence interpretation",
            "",
            "- SPECTRA labels an expected boot stage and configured GPIO values as model state. They are not observations from a running processor.",
            "- ESP-EMU runs real firmware in its emulator. Its serial console and runtime view are provided by Espressif. The hosted page is cross-origin, so SPECTRA does not read or store its console or register state.",
            "- The sensor path after the configured interface is marked `INFERRED` unless a firmware trace establishes the relationship.",
            "- The classic ESP32 DAC, capacitive touch, and ULP coprocessor are explicitly marked unsupported in ESP-EMU's current feature matrix. SPECTRA does not substitute a fabricated emulation for them.",
            "- `MEASURED` is reserved for observations made on physical hardware with the instrument, configuration, and method recorded.",
            "",
            "## Evidence details",
            "",
        )
    )
    sources = {source["id"]: source for source in matrix["sources"]}
    for item in matrix["capabilities"]:
        lines.extend(
            (
                f"### {item['label']}",
                "",
                f"- Public documentation: `{item['public_docs']}`.",
                f"- ESP-IDF driver visibility: {_table_cell(item['driver_visibility'])}",
                f"- Register visibility: {_table_cell(item['register_visibility'])}",
                f"- Experimentally observable through: {_table_cell(item['experimentally_observable'])}",
                f"- Current SPECTRA model state: {_table_cell(item['current_modeled_state'])}",
                f"- ESP-EMU support: `{item['esp_emulator']}`.",
                f"- Proprietary or unknown internals: {_table_cell(item['proprietary_internals'])}",
                f"- Known blind spots: {_table_cell(item['blind_spots'])}",
                "- Sources: " + ", ".join(f"[{sources[source_id]['title']}]({sources[source_id]['url']})" for source_id in item["source_refs"]) + ".",
                "",
            )
        )
    lines.extend(
        (
            "## Sources",
            "",
        )
    )
    for source in matrix["sources"]:
        lines.append(f"- [{source['title']}]({source['url']})")
    lines.append("")
    return "\n".join(lines)


def _table_cell(value: object) -> str:
    return " ".join(str(value).replace("|", "\\|").split())
