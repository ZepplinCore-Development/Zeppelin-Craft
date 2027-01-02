"""Trees of the map that can be chopped (ACF-261): which ones stand where, and the SQL that makes them choppable.

A tree is scenery: an MDDF record of its ADT tile with a unique id (uid). One choppable tree = one `gameobject` spawn
without a picture on its foot + one `zep_world_tree` row (spawn guid -> uid). See
Zeppelin-Core src/server/scripts/Custom/zeppelin_world_trees.cpp."""
import re
import struct
from typing import Dict, List, NamedTuple, Tuple

from .adt_refs import detector
from .node_overlap import MAP_HALF, TILE
from .route_scenery import _chunks, _cstr


class Tree(NamedTuple):
    uid: int
    model: str
    x: float
    y: float
    z: float
    scale: float


def find_trees(folder: str, pattern: str, box: Tuple[float, float, float, float]) -> List[Tree]:
    """Every doodad whose model file name matches `pattern` in the world box (x0, y0, x1, y1), from the live ADTs."""
    f, rx = detector().f, re.compile(pattern, re.I)
    x0, y0, x1, y1 = box
    out: Dict[int, Tree] = {}
    for tx in range(int(32 - y1 / TILE), int(32 - y0 / TILE) + 1):
        for ty in range(int(32 - x1 / TILE), int(32 - x0 / TILE) + 1):
            p = f.find(f'WORLD/MAPS/{folder}/{folder}_{tx}_{ty}.ADT')
            if not p:
                continue
            c = _chunks(p.read_bytes())
            b, ids = c.get('MDDF', b''), c.get('MMID', b'')
            off = struct.unpack(f'<{len(ids) // 4}I', ids)
            for k in range(len(b) // 36):
                nid, uid, px, py, pz, _, _, _, sc = struct.unpack_from('<2I6fH', b, k * 36)
                x, y = MAP_HALF - pz, MAP_HALF - px
                if not (x0 <= x <= x1 and y0 <= y <= y1):
                    continue
                name = _cstr(c['MMDX'], off[nid]).split('/')[-1]
                if rx.search(name):
                    out.setdefault(uid, Tree(uid, name.rsplit('.', 1)[0], x, y, py, sc / 1024))
    return sorted(out.values())


def drop_doubles(trees: List[Tree], dist: float = 1.0) -> Tuple[List[Tree], List[Tree]]:
    """Trees placed twice on one spot cannot be cut: the second one would stay. -> (single, doubled)"""
    bad = {a.uid for a in trees for b in trees
           if a.uid != b.uid and abs(a.x - b.x) < dist and abs(a.y - b.y) < dist}
    return [t for t in trees if t.uid not in bad], [t for t in trees if t.uid in bad]


def tree_sql(trees: List[Tree], map_id: int, entry: int, first_guid: int, respawn: int, phase: int = 1) -> str:
    """`zep_world_tree` + `gameobject` rows, guids from `first_guid` in uid order."""
    last = first_guid + len(trees) - 1
    go = ',\n'.join(f'({first_guid + i}, {entry}, {map_id}, 1, {phase}, {t.x:.3f}, {t.y:.3f}, {t.z:.3f}, 0, 0, 0, 0, 1, '
                    f"{respawn}, 100, 1, '{t.model} uid {t.uid}')" for i, t in enumerate(trees))
    row = ',\n'.join(f'({first_guid + i}, {t.uid})' for i, t in enumerate(trees))
    return f"""CREATE TABLE IF NOT EXISTS zep_world_tree (
  guid INT UNSIGNED NOT NULL COMMENT 'gameobject.guid of the spawn on the foot of the tree',
  uid INT UNSIGNED NOT NULL COMMENT 'unique id of the tree in the MDDF chunk of its ADT tile',
  PRIMARY KEY (guid)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Zeppelin ACF-261: choppable trees of the map';

DELETE FROM zep_world_tree WHERE guid BETWEEN {first_guid} AND {last};
INSERT INTO zep_world_tree (guid, uid) VALUES
{row};

DELETE FROM gameobject WHERE guid BETWEEN {first_guid} AND {last};
INSERT INTO gameobject (guid, id, map, spawnMask, phaseMask, position_x, position_y, position_z, orientation,
  rotation0, rotation1, rotation2, rotation3, spawntimesecs, animprogress, state, Comment) VALUES
{go};
"""
