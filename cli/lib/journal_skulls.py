"""
ACF-248 Encounter Journal: the boss skulls painted into the dungeon and raid map art, and which of our bosses each is.

The journal draws a skull marker per boss. It has to lie over the painted one, and our spawn is up to 90 px off it
(retail aims its dots by hand), so a boss's place is moved onto the skull that is his.

  find()    looks for the painted skulls in every map picture the client gets (they are all one 20 x 24 px drawing) ->
            cli/data/journal_map_skulls.json, kept in git. Run `zep build journal --skulls` after map art was added.
  assign()  one skull per boss of a floor: retail's own dot of that name decides, else the nearest skull within NEAR.
  spread()  moves the markers of bosses with no skull of their own apart, so that each can be seen and clicked.

All positions are pixels on the 1002 x 668 picture.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SKULLS_FILE = Path(__file__).resolve().parent.parent / 'data' / 'journal_map_skulls.json'
W, H = 1002, 668
MODEL = ('razorfenkraul', 1, (209, 195, 229, 219))   # the skull all others are compared with: folder, floor, box
SURE = 0.6               # correlation: real skulls score 0.62-1, the frame's corner 0.56
NEAR = 50                # a boss with no dot of retail's: how far his skull may be from his spawn
NAMED_CLASSIC = 120      # with a dot: Classic dungeons were rebuilt later, a skull further off is another room
GAP = 28                 # markers closer than this hide each other (a marker is 20 of 596 px wide = 34 here)

Point = Tuple[float, float]


def _picture(files: Dict[str, Path], folder: str, floor: int):
    from PIL import Image
    from lib.wardrobe.blp import read_blp
    import numpy as np
    out = Image.new('L', (1024, 768))
    for i in range(1, 13):
        a = read_blp(files[f'{folder}{floor}_{i}.blp' if floor else f'{folder}{i}.blp'])
        a = a[0] if isinstance(a, tuple) else a
        t = a if isinstance(a, Image.Image) else Image.fromarray(np.asarray(a))
        out.paste(t.convert('L').resize((256, 256)), ((i - 1) % 4 * 256, (i - 1) // 4 * 256))
    return out.crop((0, 0, W, H))


def _match(job) -> Tuple[str, List[List[int]]]:
    import numpy as np
    from scipy.ndimage import maximum_filter, uniform_filter
    from scipy.signal import fftconvolve
    key, files, folder, floor, model = job
    im, t = np.asarray(_picture(files, folder, floor), float), model - model.mean()
    mean = uniform_filter(im, t.shape)
    var = np.maximum(uniform_filter(im * im, t.shape) - mean * mean, 4)      # 4: flat parchment is no match
    r = fftconvolve(im, t[::-1, ::-1], mode='same') / np.sqrt(var * t.size * (t * t).sum())
    hits = (r == maximum_filter(r, 25)) & (r > SURE)
    # the frame's ornaments along the edge are not skulls
    return key, sorted([int(x), int(y)] for y, x in zip(*np.where(hits)) if 12 < x < W - 12 and 12 < y < H - 12)


def find(maps: List[Tuple[str, int]], files: Dict[str, Dict[str, Path]]) -> Dict[str, List[List[int]]]:
    """{'<folder>/<floor>': [[x, y], ...]} for the (folder, floor) pictures, written to SKULLS_FILE."""
    from concurrent.futures import ProcessPoolExecutor
    import numpy as np
    folder, floor, box = MODEL
    model = np.asarray(_picture(files[folder], folder, floor).crop(box), float)
    jobs = [(f'{d.lower()}/{f}', files[d.lower()], d.lower(), f, model) for d, f in sorted(set(maps))]
    with ProcessPoolExecutor(4) as pool:
        out = dict(pool.map(_match, jobs))
    SKULLS_FILE.write_text('{\n' + ',\n'.join(f'  {json.dumps(k)}: {json.dumps(v)}' for k, v in sorted(out.items())) + '\n}\n')
    return out


def load() -> Dict[str, List[List[int]]]:
    return json.loads(SKULLS_FILE.read_text()) if SKULLS_FILE.exists() else {}


def _name(s: str) -> str:
    return re.sub(r'[^a-z]', '', s.lower())


def assign(bosses: List[dict], skulls: List[List[int]], dots: List[Tuple[str, float, float]], rebuilt: bool) -> List[Optional[int]]:
    """The skull (index) of each boss, or None. bosses: {name, optional, at: [(x, y), ...]}; dots: retail's (name, x, y) on
    any floor of the map; rebuilt = a Classic dungeon, whose later rooms may differ from ours."""
    import numpy as np
    from scipy.optimize import linear_sum_assignment
    if not bosses or not skulls:
        return [None] * len(bosses)
    names = [{_name(n) for n, x, y in dots if math.hypot(x - sx, y - sy) < 16} for sx, sy in skulls]
    dist = np.array([[min(math.hypot(x - sx, y - sy) for x, y in b['at']) for sx, sy in skulls] for b in bosses])
    his = np.array([[any(q == n or (len(q) > 5 and q in n) or (len(n) > 5 and n in q) for q in qs) for qs in names]
                    for n in (_name(b['name']) for b in bosses)])
    his &= dist <= (NAMED_CLASSIC if rebuilt else W)
    no = 1e6
    cost = np.where(his, np.minimum(dist * 0.3, 40), np.where(dist <= NEAR, dist + 40 * his.any(axis=0), no))
    cost += np.where(cost < no, np.array([[15 if b['optional'] else 0] for b in bosses]), 0)
    # one spare column per boss: no skull at all costs more than any skull he may have
    row, col = linear_sum_assignment(np.hstack([np.minimum(cost, no), np.full((len(bosses),) * 2, 1000.0)]))
    got = dict(zip(row, col))
    return [int(got[i]) if got[i] < len(skulls) else None for i in range(len(bosses))]


def spread(points: List[Point], fixed: List[bool]) -> List[Point]:
    """The points, none closer than GAP to another where that is possible; the fixed ones stay."""
    pts = [list(p) for p in points]
    for _ in range(200):
        moved = False
        for i in range(len(pts)):
            for j in range(i):
                dx, dy = pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]
                d = math.hypot(dx, dy)
                if d >= GAP - 0.5 or (fixed[i] and fixed[j]):
                    continue
                if d < 1:                              # on the same spot: each pair its own direction
                    dx, dy, d = math.cos(i * 2.4 + j), math.sin(i * 2.4 + j), 1
                push = (GAP - min(d, GAP)) / d
                a, b = (0, 1) if fixed[i] else (1, 0) if fixed[j] else (0.5, 0.5)
                pts[i][0] += dx * push * a
                pts[i][1] += dy * push * a
                pts[j][0] -= dx * push * b
                pts[j][1] -= dy * push * b
                moved = True
        if not moved:
            break
    return [(min(W - 14, max(14, x)), min(H - 14, max(14, y))) for x, y in pts]
