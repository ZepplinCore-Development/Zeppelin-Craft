"""Quest POI areas from where the objective really is (zep world quest poi-area, ACF-243).

One tool for every quest_poi polygon: creature spawns (+ their waypoint paths), gameobject spawns,
or fixed spots, clustered into separate areas, each a padded convex hull (Minkowski buffer: an
octagon round every point, hulled) cut to at most 12 points with Visvalingam-Whyatt. A cluster of
1-2 points, or a --point, becomes an organic blob, never a bare point or a box.

Rules (Quests guidance note):
  - more than 12 points in one QuestID + Idx1 group crashes the 3.3.5a client (#132) when drawn;
  - a box is drawn as a box (client world map and ACF-243 cards draw quest_poi_points as given);
  - a roaming target gets the hull of its whole patrol, not one dot on its path (Steelsnap 1131);
  - separate clusters = several quest_poi rows on the same ObjectiveIndex, each with its own
    WorldMapAreaId (the zone the cluster sits in).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

MAX_POINTS = 12
POI_COLS = ('QuestID', 'id', 'ObjectiveIndex', 'MapID', 'WorldMapAreaId', 'Floor', 'Priority', 'Flags',
            'VerifiedBuild')


def _q(sql):
    from lib.quest_render import _q as q
    return q(sql)


def _dicts(sql):
    from lib.quest_render import _dicts as d
    return d(sql)


def _ids(xs) -> str:
    return ','.join(str(int(x)) for x in xs) or '0'


# --------------------------------------------------------------------------- spawn sources
def _filters(alias, map_id, phase, box):
    w = []
    if map_id is not None:
        w.append(f'{alias}.map = {int(map_id)}')
    if phase:
        w.append(f'{alias}.phaseMask & {int(phase)}')
    if box:
        x0, x1, y0, y1 = box
        w.append(f'{alias}.position_x BETWEEN {min(x0, x1)} AND {max(x0, x1)} '
                 f'AND {alias}.position_y BETWEEN {min(y0, y1)} AND {max(y0, y1)}')
    return ''.join(f' AND {c}' for c in w)


def creature_points(entries, map_id=None, phase=None, box=None, path=True):
    """[(map, x, y)] of every spawn of the creature entries, plus each spawn's waypoint path
    (creature_addon.path_id): a patrol's hull covers the whole hunting ground."""
    if not entries:
        return []
    f = _filters('c', map_id, phase, box)
    pts = [(int(r[0]), float(r[1]), float(r[2])) for r in _q(
        f'SELECT c.map, c.position_x, c.position_y FROM creature c WHERE c.id IN ({_ids(entries)}){f}')]
    if path:
        pts += [(int(r[0]), float(r[1]), float(r[2])) for r in _q(
            f'SELECT c.map, w.position_x, w.position_y FROM creature c JOIN creature_addon a ON a.guid = c.guid '
            f'JOIN waypoint_data w ON w.id = a.path_id WHERE c.id IN ({_ids(entries)}) AND a.path_id > 0{f}')]
    return pts


def gameobject_points(entries, map_id=None, phase=None, box=None):
    if not entries:
        return []
    f = _filters('g', map_id, phase, box)
    return [(int(r[0]), float(r[1]), float(r[2])) for r in _q(
        f'SELECT g.map, g.position_x, g.position_y FROM gameobject g WHERE g.id IN ({_ids(entries)}){f}')]


def item_sources(item: int, min_chance: float = 1.0, refs: bool = False):
    """(creature entries, gameobject entries) that drop `item`: creature_loot_template and
    gameobject_loot_template (chests/nodes: gameobject_template type 3 and 25 Data1). Drops under
    `min_chance` % are ignored; a 0 Chance counts only on a QuestRequired row (a 0 in a group is one
    pick of many). reference_loot_template (world-drop pools) only with refs=True, one level deep."""
    cond = f'(ABS(Chance) >= {min_chance} OR (Chance = 0 AND QuestRequired = 1))'

    def loot_ids(table):
        ids = {int(r[0]) for r in _q(f'SELECT Entry FROM {table} WHERE Item = {int(item)} AND Reference = 0 AND {cond}')}
        if refs:
            rr = [int(r[0]) for r in _q(f'SELECT Entry FROM reference_loot_template WHERE Item = {int(item)} AND {cond}')]
            if rr:
                ids |= {int(r[0]) for r in _q(f'SELECT Entry FROM {table} WHERE Reference IN ({_ids(rr)})')}
        return ids
    cl = loot_ids('creature_loot_template')
    gl = loot_ids('gameobject_loot_template')
    cre = [int(r[0]) for r in _q(f'SELECT entry FROM creature_template WHERE lootid IN ({_ids(cl)})')] if cl else []
    gos = [int(r[0]) for r in _q(f'SELECT entry FROM gameobject_template WHERE type IN (3, 25) '
                                 f'AND Data1 IN ({_ids(gl)})')] if gl else []
    return cre, gos


@dataclass
class Objective:
    index: int                    # quest_poi ObjectiveIndex: -1 turn-in, 0-3 RequiredNpcOrGo, 4-9 RequiredItemId
    what: str                     # 'creature 123', 'item 456', 'turn-in'
    creatures: list = field(default_factory=list)
    gameobjects: list = field(default_factory=list)
    skip: str = ''                # set = not drawn, and why


def quest_objectives(quest: int, min_chance: float = 1.0, turn_in: bool = False, refs: bool = False,
                     any_item: bool = False):
    """Objectives of a quest with the entries whose spawns show where to do them (--auto)."""
    q = _dicts(f'SELECT * FROM quest_template WHERE ID = {int(quest)}')
    if not q:
        raise ValueError(f'quest {quest} not found')
    q = q[0]
    out = []
    for i in range(4):
        e = int(q[f'RequiredNpcOrGo{i + 1}'])
        if e > 0:
            # a never-spawned kill-credit entry: the creatures that give its credit are where to go
            cr = [int(r[0]) for r in _q(f'SELECT entry FROM creature_template WHERE KillCredit1 = {e} OR KillCredit2 = {e}')]
            out.append(Objective(i, f'creature {e}', creatures=[e] + cr))
        elif e < 0:
            out.append(Objective(i, f'gameobject {-e}', gameobjects=[-e]))
    for i in range(6):
        it = int(q[f'RequiredItemId{i + 1}'])
        if it:
            cls = _q(f'SELECT class, name FROM item_template WHERE entry = {int(it)}')
            if cls and int(cls[0][0]) != 12 and not any_item:
                # trade goods / potions / cloth: gathered, crafted or world-dropped, so the few loot rows
                # that name them are incidental (a leather drop on 3 boars is not where to get leather)
                out.append(Objective(4 + i, f'item {it}', skip=f'{cls[0][1]} is not a quest item (class {cls[0][0]}): '
                                                                 f'gathered/crafted/world drop, not drawn (--any-item draws it)'))
                continue
            c, g = item_sources(it, min_chance, refs)
            out.append(Objective(4 + i, f'item {it}', creatures=c, gameobjects=g))
    if turn_in:
        c = [int(r[0]) for r in _q(f'SELECT id FROM creature_questender WHERE quest = {int(quest)}')]
        g = [int(r[0]) for r in _q(f'SELECT id FROM gameobject_questender WHERE quest = {int(quest)}')]
        out.append(Objective(-1, 'turn-in', creatures=c, gameobjects=g))
    return out


# --------------------------------------------------------------------------- geometry
def clusters(pts, eps):
    """Single-link clustering of (x, y): points closer than eps share a cluster (grid-bucketed)."""
    cell = {}
    for i, (x, y) in enumerate(pts):
        cell.setdefault((int(x // eps), int(y // eps)), []).append(i)
    left, groups = set(range(len(pts))), []
    while left:
        seed = left.pop()
        grp, todo = [seed], [seed]
        while todo:
            i = todo.pop()
            cx, cy = int(pts[i][0] // eps), int(pts[i][1] // eps)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for j in cell.get((cx + dx, cy + dy), ()):
                        if j in left and math.dist(pts[i], pts[j]) <= eps:
                            left.discard(j)
                            grp.append(j)
                            todo.append(j)
        groups.append([pts[i] for i in grp])
    return sorted(groups, key=len, reverse=True)


def hull(pts):
    """Andrew's monotone chain; counter-clockwise, no repeated end point."""
    p = sorted(set(pts))
    if len(p) < 3:
        return p
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])  # noqa: E731
    lo, hi = [], []
    for q in p:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(p):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], q) <= 0:
            hi.pop()
        hi.append(q)
    return lo[:-1] + hi[:-1]


def _tri(a, b, c):
    return abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2


def area(pts, pad=40.0, limit=MAX_POINTS):
    """Padded hull ring of at most `limit` points (Minkowski pad: an octagon round every point, hulled)."""
    if not pts:
        raise ValueError('no points')
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    ring = []
    for x, y in pts:
        ring += [(x + pad * math.cos(k * math.pi / 4), y + pad * math.sin(k * math.pi / 4)) for k in range(8)]
    ring = hull(ring)
    while len(ring) > limit:
        n = len(ring)
        ring.pop(min(range(n), key=lambda k: _tri(ring[k - 1], ring[k], ring[(k + 1) % n])))
    # decimation only cuts corners inward: push the ring back out so every source point stays inside
    s = 1.0
    for x, y in pts:
        while not _inside((x, y), [(cx + (a - cx) * s, cy + (b - cy) * s) for a, b in ring]):
            s += 0.02
    return [(round(cx + (a - cx) * s), round(cy + (b - cy) * s)) for a, b in ring]


def blob(pts, pad=40.0, n=9):
    """Organic ring round 1-2 points (or a --point): radius wobbles so it reads as an area, not a circle."""
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    ext = max([math.dist((cx, cy), p) for p in pts] + [0.0])
    seed = (round(cx) * 7 + round(cy) * 13) % 360
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        k = 1 + 0.17 * math.sin(2 * t + math.radians(seed)) + 0.08 * math.cos(3 * t + math.radians(seed * 2))
        out.append((round(cx + math.cos(t) * (pad + ext) * k), round(cy + math.sin(t) * (pad + ext) * k)))
    return out


def ring_for(group, pad=40.0, limit=MAX_POINTS):
    return area(group, pad, limit) if len(set(group)) >= 3 else blob(group, pad, min(9, limit))


def _inside(p, ring):
    n, ins = len(ring), False
    for i in range(n):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1:
            ins = not ins
    return ins


def is_box(ring) -> bool:
    """4 points on 2 distinct X and 2 distinct Y: a hand-typed axis-aligned rectangle."""
    return len(ring) == 4 and len({p[0] for p in ring}) == 2 and len({p[1] for p in ring}) == 2


# --------------------------------------------------------------------------- world map areas
_WMA = None


def _wma_rows():
    global _WMA
    if _WMA is None:
        from lib.quest_render import _dbc
        _WMA = [dict(id=int(r['id']), map=int(r['map_id']), area=int(r['area_id']),
                     left=float(r['loc_left']), right=float(r['loc_right']),
                     top=float(r['loc_top']), bottom=float(r['loc_bottom']), parent=int(r['parent_world_map_id']))
                for r in _dbc('SELECT id, map_id, area_id, loc_left, loc_right, loc_top, loc_bottom, '
                              'parent_world_map_id FROM worldmaparea')]
    return _WMA


def wma_contains(wma: int, x: float, y: float) -> bool:
    for r in _wma_rows():
        if r['id'] == wma:
            return r['bottom'] <= x <= r['top'] and r['right'] <= y <= r['left']
    return False


def wma_for(map_id: int, x: float, y: float):
    """Smallest zone WorldMapArea (area_id > 0) on map_id whose bounds hold (x, y); None if none."""
    best = None
    for r in _wma_rows():
        if r['map'] == map_id and r['area'] > 0 and r['bottom'] <= x <= r['top'] and r['right'] <= y <= r['left']:
            s = (r['top'] - r['bottom']) * (r['left'] - r['right'])
            if s > 0 and (best is None or s < best[0]):
                best = (s, r['id'])
    return best[1] if best else None


def wma_children(wma: int):
    """City/dungeon map rows drawn on top of `wma` (Dalaran 504 under Crystalsong 510)."""
    return [r['id'] for r in _wma_rows() if r['parent'] == wma and r['left'] == r['right'] == 0]


def nearest_to_old(spawns, heads, pts, objective):
    """The spawns a turn-in POI marks: for every distinct current ring of the objective, the spawn
    closest to its centre (an NPC with spawns in several cities keeps the one the quest meant; two
    enders keep two). No current ring = the first spawn."""
    if not spawns:
        return []
    rings = []
    for h in heads:
        r = pts.get(int(h['id']), [])
        if int(h['ObjectiveIndex']) == objective and r and r not in [x for _, x in rings]:
            rings.append((int(h['MapID']), r))
    if not rings:
        return [sorted(spawns)[0]]
    out = []
    for m, r in rings:
        cx, cy = sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r)
        cand = [s for s in spawns if s[0] == m] or spawns
        best = min(cand, key=lambda s: math.dist((s[1], s[2]), (cx, cy)))
        if best not in out:
            out.append(best)
    return out


# --------------------------------------------------------------------------- planning
@dataclass
class Area:
    objective: int
    map: int
    ring: list
    spawns: int
    wma: int | None = None
    note: str = ''


def plan_objective(obj_index, pts, *, eps=250.0, pad=40.0, min_size=3, limit=MAX_POINTS,
                   max_areas=4, max_span=2500.0, what=''):
    """Cluster [(map, x, y)] into POI areas. Returns (areas, problem). `problem` is set (and no areas)
    when the spawns are too spread to draw: more than max_areas clusters after the --min filter, or
    one cluster wider than max_span yd (a continent-wide node/world drop: report it, never draw it)."""
    if not pts:
        return [], f'{what}: no spawns'
    on_map = [p for p in pts if wma_for(*p)]
    if not on_map:
        return [], f'{what}: {len(pts)} spawn points, none on a zone world map (instances?)'
    pts = on_map
    by_map = {}
    for m, x, y in pts:
        by_map.setdefault(m, []).append((x, y))
    groups = []
    for m, p in by_map.items():
        groups += [(m, g) for g in clusters(p, eps)]
    groups.sort(key=lambda mg: len(mg[1]), reverse=True)
    if any(len(g) >= min_size for _, g in groups):     # drop strays only if a real cluster exists
        groups = [(m, g) for m, g in groups if len(g) >= min_size]
    if len(groups) > max_areas:
        n = sum(len(g) for _, g in groups)
        return [], (f'{what}: {n} spawn points in {len(groups)} clusters on maps {sorted(by_map)} '
                    f'(> --max-areas {max_areas}): spread too wide, not drawn')
    out = []
    for m, g in groups:
        xs, ys = [p[0] for p in g], [p[1] for p in g]
        span = max(max(xs) - min(xs), max(ys) - min(ys))
        if span > max_span:
            return [], (f'{what}: one cluster of {len(g)} points spans {span:.0f} yd on map {m} '
                        f'(> --max-span {max_span:g}): spread too wide, not drawn')
        out.append(Area(obj_index, m, ring_for(g, pad, limit), len(g),
                        note=f'{what}: {len(g)} points round {sum(xs) / len(xs):.0f} {sum(ys) / len(ys):.0f}'))
    return out, None


def existing(quest: int):
    """(quest_poi rows as dicts, {Idx1: [(x, y)]}) live in the world DB."""
    heads = _dicts(f'SELECT * FROM quest_poi WHERE QuestID = {int(quest)} ORDER BY id')
    pts = {}
    for r in _q(f'SELECT Idx1, X, Y FROM quest_poi_points WHERE QuestID = {int(quest)} ORDER BY Idx1, Idx2'):
        pts.setdefault(int(r[0]), []).append((int(r[1]), int(r[2])))
    return heads, pts


def merge(quest: int, areas_by_obj: dict, heads, pts):
    """Final POI set of a quest: every objective in areas_by_obj rebuilt, every other row carried as is.

    Header reuse: an area keeps the existing row of its objective whose WorldMapAreaId holds it
    (Floor/Flags/Priority kept), and every city/dungeon row drawn under that map (Dalaran 504
    floor 1 under 510) gets the same ring. Other areas get the next free id, the zone they sit in,
    Floor 0, Flags 1. Rows of a rebuilt objective that hold no area are dropped."""
    rows = [dict(h) for h in heads if int(h['ObjectiveIndex']) not in areas_by_obj]
    ring = {int(h['id']): pts.get(int(h['id']), []) for h in rows}
    used = {int(h['id']) for h in heads}
    nxt = max(used, default=-1) + 1
    for obj, areas in areas_by_obj.items():
        old = [h for h in heads if int(h['ObjectiveIndex']) == obj]
        free = list(old)
        for a in areas:
            cx = sum(p[0] for p in a.ring) / len(a.ring)
            cy = sum(p[1] for p in a.ring) / len(a.ring)
            hit = [h for h in free if int(h['MapID']) == a.map and wma_contains(int(h['WorldMapAreaId']), cx, cy)]
            if hit:
                h = hit[0]
                kids = [k for k in free if int(k['WorldMapAreaId']) in wma_children(int(h['WorldMapAreaId']))]
                for k in [h] + kids:
                    free.remove(k)
                    rows.append(dict(k))
                    ring[int(k['id'])] = a.ring
                a.wma = int(h['WorldMapAreaId'])
                continue
            a.wma = wma_for(a.map, cx, cy) or (int(old[0]['WorldMapAreaId']) if old else 0)
            if free:
                pid = int(free.pop(0)['id'])      # reuse an unplaced row's id (its WMA did not hold the area)
            else:
                pid = nxt
                nxt += 1
            rows.append(dict(QuestID=str(quest), id=str(pid), ObjectiveIndex=str(obj), MapID=str(a.map),
                             WorldMapAreaId=str(a.wma), Floor='0', Priority='0', Flags='1', VerifiedBuild='0'))
            ring[pid] = a.ring
    rows.sort(key=lambda h: int(h['id']))
    return rows, ring


def sql(quests, finals, header: str) -> str:
    """One idempotent block: DELETE every POI row of the quests, INSERT their final set. Paste it in
    the file that owns those quests' POIs (it is the whole POI state of each quest)."""
    qs = _ids(quests)
    heads = [h for q in quests for h in finals[q][0]]
    pts = [(int(h['QuestID']), int(h['id']), i, x, y) for q in quests for h in finals[q][0]
           for i, (x, y) in enumerate(finals[q][1].get(int(h['id']), []))]
    out = [f'-- {line}' for line in header.splitlines()]
    out += [f'DELETE FROM `quest_poi` WHERE `QuestID` IN ({qs});',
            f'DELETE FROM `quest_poi_points` WHERE `QuestID` IN ({qs});']
    if heads:
        out.append('INSERT INTO `quest_poi` (' + ', '.join(f'`{c}`' for c in POI_COLS) + ') VALUES')
        out.append(',\n'.join('(' + ', '.join(str(h[c]) for c in POI_COLS) + ')' for h in heads) + ';')
    if pts:
        out.append('INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES')
        out.append(',\n'.join(f'({q}, {i1}, {i2}, {x}, {y}, 0)' for q, i1, i2, x, y in pts) + ';')
    return '\n'.join(out) + '\n'
