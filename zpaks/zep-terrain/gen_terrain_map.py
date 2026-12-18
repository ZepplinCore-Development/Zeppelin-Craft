#!/usr/bin/env python3
"""F-196 / ACF-223L: regenerate the rule block in ale/ZepTerrain.lua.

Moved into the zep CLI: this is `zep world terrain swap-driver` (cli/lib/terrain_swap_build.py),
which now covers every zone in cli/data/terrain_swaps.json (Lost Isles 4720, Gilneas 4714).
Kept as a wrapper so old notes keep working. Run from the Craft root.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "cli"))
from lib.terrain_swap_build import write_driver   # noqa: E402

if __name__ == "__main__":
    _, rules = write_driver()
    print("wrote ZepTerrain.lua: " + ", ".join("zone %d (%d rules)" % (z, len(r)) for z, r in sorted(rules.items())))
