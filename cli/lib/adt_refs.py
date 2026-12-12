"""MCRF reference audit: doodads whose collision mesh reaches map chunks that do not list them.

The 3.3.5 client only tests a unit against the doodads listed in the MCRF of the map chunks
(MCNK, 33.3 yd cells) it is over. A doodad missing from a chunk's MCRF still RENDERS (it is drawn
through any chunk that does list it) but has NO COLLISION inside that chunk: the player walks
through it / falls through a bridge deck there. The server is not affected (vmaps place every
MDDF entry regardless of MCRF), so .gps shows a FloorZ on the deck while the client falls.

Found on OA (patch-open-azeroth) KALIMDOR_35_41 (ACI-496): the Darkcloud Pinnacle rope bridge
uid 62406 (115 yd long) was referenced only by chunks within ~40 yd of its origin; its stone
landing slab and its top end had no client collision.

Rule used here: a chunk must list a doodad when any of the doodad's collision triangles
overlaps the chunk's XY cell (2D triangle-vs-rectangle separating-axis test). Collision that
spills over the tile border can only be listed by the neighbour tile's own copy of the
doodad (same uid); that spill is reported, not fixed.

Same MDDF -> world maths as node_overlap / the vmap extractor.
"""
import struct
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

from .adt_placement import AdtFile
from .node_overlap import FLIP, ClientFiles, Detector, _rot, read_mddf

CHUNK = 533.33333 / 16.0


def _tri_hits_rect(t: np.ndarray, x0: float, y0: float, x1: float, y1: float) -> bool:
    """2D separating-axis test: triangle t (3x3, xy used) vs axis-aligned rectangle."""
    p = t[:, :2]
    if p[:, 0].max() < x0 or p[:, 0].min() > x1 or p[:, 1].max() < y0 or p[:, 1].min() > y1:
        return False
    rect = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]])
    for i in range(3):
        e = p[(i + 1) % 3] - p[i]
        n = np.array([-e[1], e[0]])
        if not n.any():
            continue
        tp = p @ n
        rp = rect @ n
        if rp.max() < tp.min() - 1e-6 or rp.min() > tp.max() + 1e-6:
            return False
    return True


def chunk_refs(adt: AdtFile) -> List[Dict]:
    """Per MCNK: world cell bounds and the MDDF indices its MCRF lists."""
    out = []
    for ci, p in enumerate(adt.mcnks()):
        nd = struct.unpack_from('<I', p, 0x10)[0]
        ofs = struct.unpack_from('<I', p, 0x20)[0]
        refs = set(struct.unpack_from(f'<{nd}I', p, ofs)) if nd else set()
        px, py = struct.unpack_from('<2f', p, 0x68)
        out.append({'index': ci, 'cell': (px - CHUNK, py - CHUNK, px, py), 'doodads': refs})
    return out


def world_collision(det: Detector, dd: dict) -> Optional[np.ndarray]:
    g = det.model(dd['name'])
    if g is None or g.coll is None or not len(g.coll):
        return None
    R = FLIP @ _rot(*dd['rot']) * dd['scale']
    return g.coll @ R.T + np.array(dd['pos'])


def audit_tile(det: Detector, adt_path: Path, margin: float = 0.0) -> Dict:
    """Doodads whose collision overlaps a chunk of this tile that does not list them.

    margin shrinks every cell before the overlap test: collision that only grazes a cell edge by
    less than this does not count (Blizzard's own tiles leave such grazes unlisted)."""
    data = adt_path.read_bytes()
    adt = AdtFile(data)
    chunks = chunk_refs(adt)
    tx0 = min(c['cell'][0] for c in chunks); tx1 = max(c['cell'][2] for c in chunks)
    ty0 = min(c['cell'][1] for c in chunks); ty1 = max(c['cell'][3] for c in chunks)
    missing, spill = [], []
    for k, dd in enumerate(read_mddf(data)):
        w = world_collision(det, dd)
        if w is None:
            continue
        lo, hi = w.reshape(-1, 3).min(0), w.reshape(-1, 3).max(0)
        need = []
        for c in chunks:
            x0, y0, x1, y1 = c['cell']
            x0, y0, x1, y1 = x0 + margin, y0 + margin, x1 - margin, y1 - margin
            if hi[0] < x0 or lo[0] > x1 or hi[1] < y0 or lo[1] > y1:
                continue
            if k in c['doodads']:
                continue
            if any(_tri_hits_rect(t, x0, y0, x1, y1) for t in w):
                need.append(c['index'])
        if need:
            missing.append({'index': k, 'uid': dd['uid'], 'model': dd['name'],
                            'pos': tuple(round(v, 1) for v in dd['pos']), 'chunks': need})
        if lo[0] < tx0 or hi[0] > tx1 or lo[1] < ty0 or hi[1] > ty1:
            spill.append(dd['uid'])
    return {'tile': str(adt_path), 'missing': missing, 'spill_uids': spill}


def add_doodad_refs(adt: AdtFile, uid: int, chunk_indices: List[int]) -> int:
    """Append the doodad with this uid to the MCRF of the given chunks (skips ones already listing it)."""
    idx = adt.find_doodad(uid)
    if idx is None:
        raise ValueError(f'no doodad with uid {uid}')
    added = 0
    for c in chunk_refs(adt):
        if c['index'] in chunk_indices and idx not in c['doodads']:
            adt._insert_refs(adt.mcnks()[c['index']], [idx], [])
            added += 1
    return added


def detector() -> Detector:
    from .env import ASSET_LIBRARY_PATH
    return Detector(ClientFiles(ASSET_LIBRARY_PATH / 'STOCK' / 'files'), {})
