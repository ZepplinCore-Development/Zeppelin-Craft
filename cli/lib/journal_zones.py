"""ACF-248 Encounter Journal: zone pages - every rare, rare elite and world boss spawned in an open-world zone.

A zone is a journal "instance" with `zone = true`: one difficulty (Normal), its encounters are the zone's rares and
world bosses. The zone page is the zone's world map with ONE numbered marker per creature (`mark` = its spawn point
nearest the middle of all of them); the creature's own page maps its camps (`pins` = every spawn point, whether or not
it is up now: the journal shows everything, the world map shows what is live) and the route it patrols (`paths`).
Patrol = creature.MovementType 2 with a path_id on creature_addon (per spawn) or creature_template_addon, the points in
waypoint_data; the core walks the last point back to the first, so a path is drawn closed.
The map is always drawn fully explored (`over`, map_overlays), whatever the character has discovered.
Zone art (`art`, the zone's button and header, as the LFG art is for a dungeon) = retail's Adventure Board zone card
interface/questionframe/answer-warboard-<classic|bc|wotlk>-<zone>.blp (256 x 128 DXT1, loads on 3.3.5), fetched by
`zep build journal` into Interface\\ZepJournal\\<card>.blp. Fallback = our own aerial render Zone-<Name>.blp
(`zep build journal-art`, journal_zone_art.py) for a zone with no card, or one in RENDER_OVER_RETAIL whose card shows
the zone after Cataclysm (Thousand Needles flooded). Neither = the plain fallback art.
A capital or Dire Maul is not a zone of its own: FOLD lists them under the zone round them (Stormwind -> Elwynn).

Who is in a zone:
  * rare = creature_template rank 4, rare elite = rank 2 (the de-L33TER demotes 2 -> 4, so stock rank comes from the
    base creature_template.sql, as `zep world rare zones` does); world boss = rank 3 with a loot table.
  * hostile to players (factiontemplate groups; one side's creature only when it has a trophy quest), attackable, not a trigger, not a vendor; spawned in phase 1 on the
    four continents (0, 1, 530, 571), not by a game event. A zone that is phased throughout (PHASED_ZONES: Gilneas)
    has no phase 1 spawns: there every rare counts whatever its phase, but no rank 3 (the bosses there are quest actors).
  * zone = the .map area grid under the spawn, walked up AreaTable to its top zone (rare.top_zone): creature.zoneId
    is mostly 0 here. Several spawns in different zones (the Emerald dragons) list it in each.
Tier by continent (`cont` = map): 0 Eastern Kingdoms and 1 Kalimdor = tier 1 (the Blood Elf / Draenei isles sit on
maps 0 / 1 here, ACI-525), 530 Outland = tier 2, 571 Northrend = tier 3; the client names the tiers for zones itself.
Map pin position = WorldMapArea bounds: x = (left - worldY) / (left - right), y = (top - worldX) / (top - bottom);
tiles = Interface\\WorldMap\\<area_name>\\<area_name><1..12>.
Loot: blue+ from 0.5 %, green from 2 %, recipes from 1 %, custom items always (a rare's own drop, not the world drop
tables, which are references that do not always roll and are not followed).
Abilities = what it casts (boss_spells), as for the cast-built dungeons.
Done tick: `quests` = a rare's trophy quests (trophy_quests), the client ticks its row when one of them is rewarded.
"""
from __future__ import annotations

import struct
from collections import defaultdict
from typing import Dict, List

from lib import boss_spells

CONTINENTS = (0, 1, 530, 571)
TIER = {0: 0, 1: 0, 530: 1, 571: 2}
MAX_PINS = 64 
PATH_STEP = 0.006                # path points closer than this (map fraction) to the last kept one are dropped
MAX_PATH = 120                   # path points per creature, all its routes together: longer ones lose their straightest points
                   # spawn points drawn per creature (Foe Reaper 4000 has 41)
# Cataclysm zones are empty on this server (rare_zones.NO_RARE_ZONES, user 2026-12-15): no journal page
CATA_ZONES = {'Hyjal', 'Uldum', "Vashj'ir", "Kelp'thar Forest", 'Shimmering Expanse', 'Abyssal Depths', 'Tol Barad',
              'Tol Barad Peninsula', 'Highlands'}


# zones whose creatures stand in quest phases only, never in phase 1. Everywhere else a spawn outside phase 1 is left out:
# those are event camps, raid gates and quest actors.
PHASED_ZONES = {4714}                                         # Gilneas (its rares: phase mask 3100, ACI-609)
# a capital (or Dire Maul's outdoor ruins) is part of the zone round it: its rares are listed there
FOLD = {1519: 12, 1537: 1, 1657: 141, 3557: 3524,             # Stormwind, Ironforge, Darnassus, Exodar
        1637: 14, 1638: 215, 1497: 85, 3487: 3430,            # Orgrimmar, Thunder Bluff, Undercity, Silvermoon
        3703: 3519, 4395: 2817, 2557: 357}                    # Shattrath, Dalaran, Dire Maul -> Feralas
# the levels a zone is played at (3.3.5), shown on its button. Not worked out from the data: the rares alone gave Elwynn
# "10-50" (Stormwind's sewers), and every creature's levels are skewed by raid gates, critters and event camps. Each row
# was checked against the zone's ordinary hostile creatures (ACI-561). A zone missing here shows no level (--report).
ZONE_LEVELS = {
    # Eastern Kingdoms
    1: (1, 10), 12: (1, 10), 85: (1, 10), 3430: (1, 10),         # Dun Morogh, Elwynn, Tirisfal, Eversong
    38: (10, 20), 130: (10, 20), 40: (10, 20), 3433: (10, 20),   # Loch Modan, Silverpine, Westfall, Ghostlands
    44: (15, 25), 10: (18, 30), 11: (20, 30), 267: (20, 30),     # Redridge, Duskwood, Wetlands, Hillsbrad
    36: (30, 40), 45: (30, 40), 33: (30, 45), 3: (35, 45),       # Alterac, Arathi, Stranglethorn, Badlands
    8: (35, 45), 47: (40, 50), 51: (43, 50), 4: (45, 55),        # Swamp of Sorrows, Hinterlands, Searing, Blasted
    46: (50, 58), 28: (51, 58), 139: (53, 60),                   # Burning Steppes, W Plaguelands, E Plaguelands
    4714: (1, 13),                                               # Gilneas (the Worgen start zone)
    # Kalimdor (and the Draenei isles)
    14: (1, 10), 215: (1, 10), 141: (1, 10), 3524: (1, 10),      # Durotar, Mulgore, Teldrassil, Azuremyst
    148: (10, 20), 3525: (10, 20), 17: (10, 25), 406: (15, 27),  # Darkshore, Bloodmyst, Barrens, Stonetalon
    331: (18, 30), 400: (25, 35), 405: (30, 40), 15: (35, 45),   # Ashenvale, Thousand Needles, Desolace, Dustwallow
    357: (40, 50), 440: (40, 50), 16: (45, 55), 361: (48, 55),   # Feralas, Tanaris, Azshara, Felwood
    490: (48, 55), 618: (53, 60), 1377: (55, 60),                # Un'Goro, Winterspring, Silithus
    # Outland
    3483: (58, 63), 3521: (60, 64), 3519: (62, 65), 3518: (64, 67),   # Hellfire, Zangarmarsh, Terokkar, Nagrand
    3522: (65, 68), 3523: (67, 70), 3520: (67, 70),              # Blade's Edge, Netherstorm, Shadowmoon
    # Northrend
    3537: (68, 72), 495: (68, 72), 65: (71, 74), 394: (73, 75),  # Borean, Howling Fjord, Dragonblight, Grizzly
    66: (74, 77), 2817: (74, 80), 3711: (76, 78), 67: (77, 80),  # Zul'Drak, Crystalsong, Sholazar, Storm Peaks
    210: (77, 80),                                               # Icecrown
}
FOLD_NAMES: Dict[str, str] = {}                 # 'Stormwind City' -> 'Elwynn Forest', 'Gilneas City' -> 'Gilneas', for J there (filled by build)
ART_DIR = 'Interface/ZepJournal'
ART_PREFIX = 'interface/questionframe/answer-warboard-'
# our zone (lower case) -> the retail card that shows it: zones Cataclysm split keep their old name here
ART_ALIAS = {'the barrens': 'classic-northernbarrens', 'stranglethorn vale': 'classic-northernstranglethorn',
             'the hinterlands': 'classic-hinterlands', 'the storm peaks': 'wotlk-stormpeaks'}
# the retail card shows the zone as it is after Cataclysm (or another zone's card): use our own render instead
# (user 2026-12-20: Thousand Needles flooded; each card checked by eye on a contact sheet)
RENDER_OVER_RETAIL = {'Thousand Needles', 'Azshara', 'Darkshore', 'Alterac Mountains'}   # Desolace: ours is green too
ART_WANTED: Dict[str, int] = {}                 # card -> FileDataID, filled by build(), written by write_art()


def art_key(name: str) -> str:
    """Our render's file name (zep build journal-art)."""
    return 'Zone-' + ''.join(c for c in name.replace("'", '').title() if c.isalnum())


def _has_art(zpak_dir, key: str) -> bool:
    return (zpak_dir / 'mpq' / 'source-assets' / ART_DIR / f'{key}.blp').exists()


def retail_card(name: str, by_path: Dict[str, int]):
    """Zone name -> (card, fdid) of retail's Adventure Board card, or None (none, or it shows another age)."""
    if name in RENDER_OVER_RETAIL:
        return None
    n = name.lower()
    if n in ART_ALIAS:
        card = ART_ALIAS[n]
        return (card, by_path[ART_PREFIX + card + '.blp']) if ART_PREFIX + card + '.blp' in by_path else None
    key = ''.join(c for c in n if c.isalnum())
    for tier in ('classic', 'bc', 'wotlk'):
        f = by_path.get(f'{ART_PREFIX}{tier}-{key}.blp')
        if f:
            return f'{tier}-{key}', f
    return None


def write_art(zpak_dir) -> int:
    """Write the retail cards build() chose into zpak_dir's source- and parsed-assets; returns how many."""
    from pathlib import Path
    from lib import retail
    n = 0
    for card, fdid in sorted(ART_WANTED.items()):
        data = retail.fetch(fdid)
        if not data:
            continue
        for t in (Path(zpak_dir) / 'mpq' / 'source-assets' / 'Interface' / 'ZepJournal' / f'{card}.blp',
                  Path(zpak_dir) / 'mpq' / 'parsed-assets' / 'INTERFACE' / 'ZEPJOURNAL' / f'{card}.blp'.upper()):
            t.parent.mkdir(parents=True, exist_ok=True)
            if not t.exists() or t.read_bytes() != data:
                t.write_bytes(data)
        n += 1
    return n


def _zone_notable(item: dict, chance: float, custom_min: int, blacklist) -> bool:
    iid, q, cls = item['entry'], item['Quality'], item['class']
    if iid in blacklist:
        return False
    if iid >= custom_min:
        return True
    if cls == 12:
        return False
    if cls == 9:
        return chance >= 1.0
    return (q >= 3 and chance >= 0.5) or (q == 2 and chance >= 2.0)


def trophy_quests(db) -> Dict[int, List[int]]:
    """Rare entry -> its trophy quests (one per side as a rule). Keep the rule equal to the core's ZepRares.cpp, which
    rolls needed rares first: a quest starter in the rare's own loot at 50 % or more (world drops are far below); when
    one of them drops from no other creature, only such ones count (Sedrael Sunthief also carries "Bandits!")."""
    own, shared = defaultdict(set), defaultdict(set)
    for r in db.w("SELECT ct.entry, it.startquest q, (SELECT COUNT(DISTINCT o.Entry) FROM creature_loot_template o "
                  "WHERE o.Item = l.Item AND o.Reference = 0) n FROM creature_template ct "
                  "JOIN creature_loot_template l ON l.Entry = ct.lootid AND l.Reference = 0 AND l.Chance >= 50 "
                  "JOIN item_template it ON it.entry = l.Item AND it.startquest > 0 WHERE ct.`rank` IN (2, 4)"):
        (own if r['n'] == 1 else shared)[r['entry']].add(r['q'])
    return {e: sorted(own.get(e) or shared[e]) for e in {*own, *shared}}


def overlay_tiles(w: int, h: int):
    """The files of one explored-area picture, as WorldMapFrame.lua cuts it: [(number, x, y, width, height, file width,
    file height)] - 256 px tiles, row by row; the last column and row are cut from the next power of two (16 up)."""
    def cut(size):
        out = []
        for at in range(0, size, 256):
            px = min(256, size - at)
            f = 16
            while f < px:
                f *= 2
            out.append((at, px, f))
        return out
    return [(n, x, y, pw, ph, fw, fh) for n, ((y, ph, fh), (x, pw, fw)) in
            enumerate(((r, c) for r in cut(h) for c in cut(w)), 1)]


def map_overlays(rows, files: Dict[str, object], zone: str, report=None) -> list:
    """The explored-area pictures of a zone map: a zone map's own tiles are the unexplored parchment, the client lays
    these over it as areas are discovered. A picture with a missing file is left out (it would draw as a green box).
    Returns ([(name, width, height, x, y)], {tile file: (width, height)}): the second lists the tiles whose file is not
    the size WorldMapFrame.lua assumes. Their picture is still 1:1, so the client needs the real size to cut it right."""
    out, odd = [], {}
    for n, w, h, x, y in rows:
        lost = [i for i, *_ in overlay_tiles(w, h) if f'{n}{i}.blp'.lower() not in files]
        if lost:
            if report is not None:
                report.append(f'  zone map {zone}: explored picture {n} left out, no file for tile {lost}')
            continue
        out.append((n, w, h, x, y))
        for i, _, _, _, _, fw, fh in overlay_tiles(w, h):
            with open(files[f'{n}{i}.blp'.lower()], 'rb') as fd:
                size = struct.unpack('<2I', fd.read(20)[12:20])
            if size != (fw, fh):
                odd[f'{n}{i}'] = size
    return out, odd


def _bends(pts: list, tol: float) -> list:
    """pts without the points that lie within tol of the line between the ones kept (Douglas-Peucker)."""
    keep, todo = {0, len(pts) - 1}, [(0, len(pts) - 1)]
    while todo:
        a, b = todo.pop()
        (ax, ay), (bx, by) = pts[a], pts[b]
        dx, dy = bx - ax, by - ay
        far, at = tol, None
        for i in range(a + 1, b):
            x, y = pts[i][0] - ax, pts[i][1] - ay
            t = max(0.0, min(1.0, (x * dx + y * dy) / (dx * dx + dy * dy))) if dx or dy else 0.0
            d = ((x - t * dx) ** 2 + (y - t * dy) ** 2) ** 0.5
            if d > far:
                far, at = d, i
        if at:
            keep.add(at)
            todo += [(a, at), (at, b)]
    return [pts[i] for i in sorted(keep)]


def thin_routes(routes: list) -> list:
    """A creature's routes with MAX_PATH points at most, all of them kept (Sunpelt walks 476 points)."""
    tol, out = 0.0005, routes
    while sum(map(len, out)) > MAX_PATH and tol < 0.1:
        out = [_bends(r, tol) for r in routes]
        tol *= 1.25
    return out


def build(db, loot, text, load_items, zone_maps: tuple, custom_min: int, blacklist,
          out_inst: list, out_enc: list, used_items: set, stats, zpak_dir=None, report=None) -> None:
    from lib import rare as rl
    from lib.rare_zones import stock_ranks
    from lib.terrain_reader import MapHeightReader

    zone_tiles, map_files = zone_maps                  # journal._world_map_tiles()[1:]
    area = {r['id']: (r['zone_id'], r['name_enus']) for r in db.d("SELECT id, zone_id, name_enus FROM areatable")}
    FOLD_NAMES.clear()
    FOLD_NAMES.update({area[c][1]: area[z][1] for c, z in FOLD.items() if c in area and z in area})
    # the client's zone name is the DIRECT parent of the area stood in: inside Gilneas City or Northshire that is a part
    # of a zone, not the zone (ACI-561). Every such area is named here, under the zone at the top of its chain.
    sub_zones = {p: rl.top_zone(area, p) for p in {z for z, _ in area.values()} if p in area and area[p][0]}
    ft = {r['id']: (r['faction_group'], r['friend_group']) for r in
          db.d("SELECT id, faction_group, friend_group FROM factiontemplate")}
    trophies = trophy_quests(db)
    tmpl = {}
    for r in db.w("SELECT entry, name, subname, minlevel, maxlevel, `rank`, faction, lootid FROM creature_template "
                  "WHERE `rank` IN (2, 3, 4) AND type <> 8 AND npcflag = 0 AND (unit_flags & 0x02000002) = 0 "
                  "AND (flags_extra & 0x80) = 0"):
        g, fr = ft.get(r['faction'], (0, 0))
        if (g | fr) & 7 and r['entry'] not in trophies:
            continue                                   # friendly to a side (a trophy rare is hunted by the other one)
        if r['rank'] == 3 and not r['lootid']:
            continue                                   # a scripted quest 'boss', not a world boss
        tmpl[r['entry']] = r
    stock = stock_ranks()
    event = {r['guid'] for r in db.w("SELECT guid FROM game_event_creature")}
    reader = MapHeightReader(rl.DATA_MAPS, cache_size=256)
    zones: Dict[int, dict] = {}
    paths_of = {}                                       # guid -> path_id of a patrolling spawn
    for r in db.w(f"SELECT c.guid, IF(ca.path_id > 0, ca.path_id, IFNULL(ta.path_id, 0)) pid FROM creature c "
                  f"LEFT JOIN creature_addon ca ON ca.guid = c.guid LEFT JOIN creature_template_addon ta ON ta.entry = c.id "
                  f"WHERE c.MovementType = 2 AND c.map IN ({','.join(map(str, CONTINENTS))}) AND c.id IN "
                  f"({','.join(map(str, tmpl)) or 0})"):
        if r['pid']:
            paths_of[r['guid']] = r['pid']
    wp = defaultdict(list)
    if paths_of:
        for r in db.w(f"SELECT id, position_x x, position_y y FROM waypoint_data WHERE id IN "
                      f"({','.join(map(str, set(paths_of.values())))}) ORDER BY id, point"):
            wp[r['id']].append((r['x'], r['y']))
    for r in db.w(f"SELECT guid, id, map, phaseMask, position_x x, position_y y FROM creature WHERE map IN "
                  f"({','.join(map(str, CONTINENTS))}) AND id IN "
                  f"({','.join(map(str, tmpl)) or 0})"):
        if r['guid'] in event:
            continue
        phase1 = bool(r['phaseMask'] & 1)
        if not phase1 and tmpl[r['id']]['rank'] == 3:
            continue
        zid = rl.top_zone(area, reader.get_area(r['map'], r['x'], r['y']))
        zid = FOLD.get(zid, zid)
        if not zid or not (phase1 or zid in PHASED_ZONES):
            continue
        z = zones.setdefault(zid, {'map': r['map'], 'rares': defaultdict(list)})
        z['rares'][r['id']].append((r['x'], r['y']))
        if paths_of.get(r['guid']) in wp:
            z.setdefault('paths', defaultdict(list))[r['id']].append(paths_of[r['guid']])

    wma = {r['area_id']: r for r in db.d("SELECT id, area_id, map_id, area_name, loc_left, loc_right, loc_top, loc_bottom "
                                         "FROM worldmaparea WHERE area_id > 0")}
    over_rows = defaultdict(list)
    for r in db.d("SELECT map_area_id, texture_name n, texture_width w, texture_height h, offset_x x, offset_y y "
                  "FROM worldmapoverlay WHERE texture_name <> '' ORDER BY id"):
        over_rows[r['map_area_id']].append((r['n'], r['w'], r['h'], r['x'], r['y']))
    from lib import retail
    by_path = retail.listfile()[0]
    ART_WANTED.clear()
    abil = boss_spells.boss_abilities(db, {e for z in zones.values() for e in z['rares']})
    ids = {a.spell for v in abil.values() for a in v}
    cnames = text.prepare(ids)

    for zid, z in sorted(zones.items(), key=lambda kv: area.get(kv[0], (0, ''))[1]):
        name = area.get(zid, (0, f'Zone {zid}'))[1]
        if name in CATA_ZONES:
            continue
        w = wma.get(zid)
        has_map = bool(w and zone_tiles.get((w['area_name'] or '').lower(), 0) >= 12
                       and w['loc_left'] != w['loc_right'] and w['loc_top'] != w['loc_bottom'])

        def pin(x, y):
            if not has_map:
                return None
            l, rgt, t_, b_ = (float(w[k]) for k in ('loc_left', 'loc_right', 'loc_top', 'loc_bottom'))
            px = (l - y) / (l - rgt)
            py = (t_ - x) / (t_ - b_)
            return (round(px, 3), round(py, 3)) if 0 <= px <= 1 and 0 <= py <= 1 else None

        ents = sorted(z['rares'], key=lambda e: (tmpl[e]['rank'] != 3, tmpl[e]['minlevel'], tmpl[e]['name']))
        enc_ids = []
        for e in ents:
            t = tmpl[e]
            got = loot.creature(t['lootid'])
            load_items(db, loot.items, set(got) - set(loot.items))
            keep = sorted([(i, p) for i, p in got.items() if i in loot.items and
                           _zone_notable(loot.items[i], p, custom_min, blacklist)],
                          key=lambda ip: (-loot.items[ip[0]]['Quality'], -ip[1], loot.items[ip[0]]['name']))
            pins, seen = [], set()
            for x, y in z['rares'][e]:
                p = pin(x, y)
                if p and (round(p[0], 2), round(p[1], 2)) not in seen:
                    seen.add((round(p[0], 2), round(p[1], 2)))
                    pins.append(p)
            mark = None
            if pins:                                    # the spawn point nearest the middle of all of them
                cx, cy = sum(p[0] for p in pins) / len(pins), sum(p[1] for p in pins) / len(pins)
                mark = min(pins, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2)
            routes = []
            for pid in dict.fromkeys(z.get('paths', {}).get(e, [])):
                pts = []
                for x, y in wp[pid]:
                    p = pin(x, y)
                    if p and (not pts or abs(p[0] - pts[-1][0]) + abs(p[1] - pts[-1][1]) >= PATH_STEP):
                        pts.append(p)
                if len(pts) >= 2:
                    routes.append(pts)
            routes = thin_routes(routes)
            rank = t['rank']
            if rank in (2, 4):
                rank = 2 if stock.get(e) == 2 else 4
            kind = {3: 'World Boss', 2: 'Rare Elite', 4: 'Rare'}[rank]
            level = f"{t['minlevel']}" if t['minlevel'] == t['maxlevel'] else f"{t['minlevel']}-{t['maxlevel']}"
            n = len(z['rares'][e])
            info = f"{kind}. {n} spawn point{'s' if n > 1 else ''}." + (" Patrols." if routes else "")
            secs, _, _ = text.our_sections([], abil.get(e, []), cnames, owner=t['name'])
            out_enc.append({'name': t['name'], 'creature': e, 'level': level, 'optional': rank != 3,
                            'loot': {0: [(i, p, 0) for i, p in keep]} if keep else {}, 'picks': {},
                            'info': info, 'desc': '', 'sections': secs, 'pins': pins[:MAX_PINS], 'mark': mark,
                            'paths': routes, 'quests': trophies.get(e, [])})
            enc_ids.append(len(out_enc))
            used_items.update(i for i, _ in keep)
            stats['zone_rares'] += 1
        card = retail_card(name, by_path)
        if card:
            ART_WANTED[card[0]] = card[1]
            art = card[0]
        else:
            art = art_key(name) if _has_art(zpak_dir, art_key(name)) else ''
        tier = TIER.get(z['map'], 0)                    # Blood Elf / Draenei isles sit on maps 0 / 1 here
        levels = '%d-%d' % ZONE_LEVELS[zid] if zid in ZONE_LEVELS else ''
        if not levels:
            if report is not None:
                report.append(f"  no level range: zone {name} ({zid}), add it to journal_zones.ZONE_LEVELS")
        out_inst.append({'lore': '', 'map': z['map'], 'name': name, 'mname': name, 'exp': tier, 'raid': False,
                         'zone': zid, 'tex': '', 'art': art, 'diffs': [(0, 'Normal', levels)], 'enc': enc_ids,
                         'dmap': (w['area_name'], []) if has_map else None,
                         'over': map_overlays(over_rows[w['id']], map_files[w['area_name'].lower()], name, report)
                         if has_map else ([], {}),
                         'cont': z['map']})
        FOLD_NAMES.update({area[p][1]: name for p, top in sub_zones.items() if FOLD.get(top, top) == zid})
        stats['zones'] += 1
