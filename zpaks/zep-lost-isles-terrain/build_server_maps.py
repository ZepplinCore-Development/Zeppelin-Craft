#!/usr/bin/env python3
"""I-385: server terrain (.map) for the Lost Isles swap maps 659/661 (+ navmesh staging).

Moved into the zep CLI (ACI-562): `zep world terrain swap-server-maps 4720 [--data DIR]
[--stage-navmesh DIR]` (cli/lib/terrain_swap_build.py, which also holds the .map writer).
Output is byte-identical to this script's old output.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "cli"))
from lib.terrain_swap_build import DATA, stage_navmesh, swap_server_maps   # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=DATA)
    ap.add_argument("--stage-navmesh", metavar="DIR")
    a = ap.parse_args()
    swap_server_maps(4720, data=a.data)
    if a.stage_navmesh:
        stage_navmesh(4720, a.stage_navmesh, data=a.data)
