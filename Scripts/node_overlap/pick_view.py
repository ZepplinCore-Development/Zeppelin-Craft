"""I-485: rewrite a sample TSV's view columns so the camera stands on open ground.

python3 pick_view.py <in.tsv> <out.tsv> [dist]
Of 16 directions around the node, keep spots whose client ground is within 2.5 yd of the node and
with no doodad mesh within 2 yd at eye height; take the one most nearly opposite the doodad (so the
node stays in front of it). Columns 6-7 (dx dy) become a point 1 yd behind the node on that line,
which view.py turns into the camera spot.
"""
import math
import sys

sys.path.insert(0, '/workspace/project/Zeppelin-Craft/Scripts/node_overlap')
from relocate import ASSET_LIBRARY_PATH, ClientFiles, Detector, Ground, clearance, q  # noqa: E402

d = float(sys.argv[3]) if len(sys.argv) > 3 else 6.0
dirs = {int(r[0]): r[1].upper() for r in q('SELECT ID, Directory FROM map', dbc=True)}
files = ClientFiles(ASSET_LIBRARY_PATH / 'STOCK' / 'files')
det, gr = Detector(files, dirs), Ground(files, dirs)
out = []
for line in open(sys.argv[1]):
    c = line.rstrip('\n').split('\t')
    m, x, y, z, dx, dy = int(c[0]), float(c[1]), float(c[2]), float(c[3]), float(c[5]), float(c[6])
    away = math.atan2(y - dy, x - dx)
    best = None
    for i in range(16):
        a = 2 * math.pi * i / 16
        vx, vy = x + d * math.cos(a), y + d * math.sin(a)
        gz = gr.height(m, vx, vy)
        if gz is None or abs(gz - z) > 2.5:
            continue
        clear, enc, _ = clearance(det, m, vx, vy, gz + 1.0, 'ore')
        if enc or clear < 2.0:
            continue
        score = abs(math.remainder(a - away, 2 * math.pi))
        if best is None or score < best[0]:
            best = (score, a)
    a = best[1] if best else away
    c[5], c[6] = f"{x - math.cos(a):.3f}", f"{y - math.sin(a):.3f}"
    out.append('\t'.join(c))
    print(c[10], c[11], 'view', round(math.degrees(a)), 'fallback' if not best else '')
open(sys.argv[2], 'w').write('\n'.join(out) + '\n')
