"""
ACI-136: fit an HD helm model made for one race onto another race's head.

HD packs (TurtleWoW origin) ship no Draenei helm variants, so the Draenei files are
copies of the HD Troll model. Copied raw they float above a Draenei head: the stock
3.3.5 client places every Draenei helm 0.04-0.16 lower (and a little forward) than
its Troll twin, because the Draenei head attachment sits elsewhere.

The fit is taken from the stock client itself: for each helm and gender, compare the
stock donor-race model (e.g. HELM_X_TRM.M2) with the stock target-race model
(HELM_X_DRM.M2) and carry the same move onto the HD donor:

  * shift  = stock target bbox centre - stock donor bbox centre (X forward, Z up;
             Y is forced 0, helms are symmetric)
  * scale  = median of the three per-axis size ratios, clamped (stock target models
             are re-authored, single axes swing 0.5-2.2x; the median ignores that)

The result is a `model_transforms.json` recipe (dx/dz/scale + base_sha256 +
result_sha256) replayed by the patch builder's model-transforms preprocessor, so the
committed recipe, not an untracked binary, is what ships.
"""

import hashlib
import json
import os
import re
import statistics
import struct
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from lib.m2_vertex_shifter import detect_stride, read_m2_header, transform_vertices

HEAD = 'ITEM\\OBJECTCOMPONENTS\\HEAD\\'


def _verts(data: bytes) -> List[Tuple[float, float, float]]:
    h = read_m2_header(data)
    n, o = h['n_vertices'], h['ofs_vertices_abs']
    s = detect_stride(data, o, n)
    return [struct.unpack_from('<fff', data, o + i * s) for i in range(n)]


def bbox(data: bytes):
    """(centre, size, centroid) of an M2's vertex positions."""
    P = _verts(data)
    mn = [min(p[a] for p in P) for a in range(3)]
    mx = [max(p[a] for p in P) for a in range(3)]
    ctr = [(a + b) / 2 for a, b in zip(mn, mx)]
    size = [b - a for a, b in zip(mn, mx)]
    g = [sum(p[a] for p in P) / len(P) for a in range(3)]
    return ctr, size, g


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class StockReader:
    """Reads files from the stock (non PATCH-*) client MPQs, and the shipped winner."""

    def __init__(self):
        from lib.zone_audio import ClientFS, norm, MPQCLI
        self.fs, self.norm, self.mpqcli = ClientFS(), norm, MPQCLI

    def _hits(self, path: str, stock: bool) -> List[str]:
        k = self.norm(path)
        hits = [m for m in self.fs.order if (m, k) in self.fs.orig]
        if stock:
            # ours are PATCH-<LETTER>; stock patch.MPQ / patch-2 / patch-3 are lower case and count as stock
            hits = [m for m in hits if not re.match(r'PATCH-[A-Z]', os.path.basename(m))]
        return hits

    def read(self, path: str, stock: bool = True) -> Optional[bytes]:
        import subprocess
        hits = self._hits(path, stock)
        if not hits:
            return None
        mpq = hits[-1]
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([self.mpqcli, 'extract', mpq, '-o', d, '-f', self.fs.orig[(mpq, self.norm(path))]],
                           capture_output=True)
            for dp, _dn, fns in os.walk(d):
                for fn in fns:
                    return open(os.path.join(dp, fn), 'rb').read()
        return None


def fit(stock: StockReader, helm: str, gender: str, model_bytes: bytes, donor: str = 'TR', target: str = 'DR',
        min_scale: float = 0.95, max_scale: float = 1.10) -> Dict:
    """Recipe for `model_bytes` (the HD donor-race model) to sit on the target race."""
    sd = stock.read(f'{HEAD}{helm}_{donor}{gender}.M2')
    st = stock.read(f'{HEAD}{helm}_{target}{gender}.M2')
    if sd is None or st is None:
        raise ValueError(f'{helm} {gender}: stock {donor}/{target} model missing')
    cd, sz_d, _ = bbox(sd)
    ct, sz_t, _ = bbox(st)
    ratios = [t / d for d, t in zip(sz_d, sz_t) if d > 1e-6]
    scale = min(max_scale, max(min_scale, statistics.median(ratios)))
    want = [ct[i] - cd[i] for i in range(3)]  # stock centre delta
    want[1] = 0.0                              # helms are symmetric: never shift sideways
    hc, _hs, hg = bbox(model_bytes)
    # transform_vertices scales about the vertex centroid, then shifts: solve the shift so
    # the HD bbox centre moves by exactly the stock delta.
    d = [hc[i] + want[i] - (hg[i] + scale * (hc[i] - hg[i])) for i in range(3)]
    return {
        'dx': round(d[0], 4), 'dy': 0.0, 'dz': round(d[2], 4), 'scale': round(scale, 4),
        'stock_delta': [round(v, 3) for v in want], 'ratios': [round(v, 2) for v in ratios],
    }


def result_hash(src: Path, rec: Dict) -> str:
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / 'm.m2'
        out.write_bytes(Path(src).read_bytes())
        transform_vertices(out, dx=rec['dx'], dy=rec['dy'], dz=rec['dz'], scale=rec['scale'], backup=False)
        return sha256(out)
