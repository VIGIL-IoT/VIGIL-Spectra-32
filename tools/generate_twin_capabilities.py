"""Generate or verify ESP32 capability documentation from its JSON source."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

OUTPUT = ROOT / "docs" / "ESP32_CAPABILITIES.md"


def main() -> int:
    from spectra.twin.capabilities import render_capability_markdown

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the generated documentation is stale")
    args = parser.parse_args()
    generated = render_capability_markdown()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != generated:
            print(f"{OUTPUT.relative_to(ROOT)} is stale. Run `python tools/generate_twin_capabilities.py`.")
            return 1
        print("ESP32 capability documentation matches its JSON source.")
        return 0
    OUTPUT.write_text(generated, encoding="utf-8", newline="\n")
    print(f"Generated {OUTPUT.relative_to(ROOT)} from spectra/twin/capabilities.json.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
