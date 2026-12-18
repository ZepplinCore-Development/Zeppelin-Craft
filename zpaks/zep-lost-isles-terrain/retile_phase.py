#!/usr/bin/env python3
"""F-196: Lost Isles phase tiles -> mpq/parsed-assets (map-648 coords -> OA map 1, +24/+1).

Moved into the zep CLI (ACI-562): `zep world terrain swap-tiles 4720` (cli/lib/terrain_swap_build.py,
config cli/data/terrain_swaps.json). Output is byte-identical to this script's old output. After a
real run re-apply the WDT MPHD flags: `zep build adt-place -r zpaks/zep-lost-isles-terrain/wdt_flags.json`.
Pack with `zep build patch-mpq -p T --build` (never --parse-build).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "cli"))
from lib.terrain_swap_build import swap_tiles   # noqa: E402

if __name__ == "__main__":
    swap_tiles(4720)
