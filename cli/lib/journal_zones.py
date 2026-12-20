"""ACF-248 Encounter Journal: zone pages - every rare, rare elite and world boss spawned in an open-world zone.

A zone is a journal "instance" with `zone = true`: one difficulty (Normal), its encounters are the zone's rares and
world bosses. The zone page is the zone's world map with ONE numbered marker per creature (`mark` = its spawn point
nearest the middle of all of them); the creature's own page maps its camps (`pins` = every spawn point, whether or not
it is up now: the journal shows everything, the world map shows what is live) and the route it patrols (`paths`).
Patrol = creature.MovementType 2 with a path_id on creature_addon (per spawn) or creature_template_addon, the points in
waypoint_data; the core walks the last point back to the first, so a path is drawn closed.
Zone art (`art`, the zone's button and header, as the LFG art is for a dungeon) = retail's Adventure Board zone card
interface/questionframe/answer-warboard-<classic|bc|wotlk>-<zone>.blp (256 x 128, DXT1 BLP2, the 3.3.5 client reads it),
fetched by FileDataID from the retail CASC store / wago cache and written to Interface\ZepJournal\<card>.blp. They
show the zone as it is in retail (Thousand Needles flooded). A zone with no card (ART_ALIAS lists the stand-ins) has none
and its button shows the plain fallback art.

Who is in a zone:
  * rare = creature_template rank 4, rare elite = rank 2 (the de-L33TER demotes 2 -> 4, so stock rank comes from the
    base creature_template.sql, as `zep world rare zones` does); world boss = rank 3 with a loot table.
  * hostile to players (factiontemplate groups), attackable, not a trigger, not a vendor; spawned in phase 1 on the
    four continents (0, 1, 530, 571), not by a game event.
  * zone = the .map area grid under the spawn, walked up AreaTable to its top zone (rare.top_zone): creature.zoneId
    is mostly 0 here. Several spawns in different zones (the Emerald dragons) list it in each.
Tier: Outland and the Blood Elf / Draenei zones (map 0/1 here, ACI-525) = Burning Crusade, Northrend = Wrath,
the rest Classic.
Map pin position = WorldMapArea bounds: x = (left - worldY) / (left - right), y = (top - worldX) / (top - bottom);
tiles = Interface\\WorldMap\\<area_name>\\<area_name><1..12>.
Loot: blue+ from 0.5 %, green from 2 %, recipes from 1 %, custom items always (a rare's own drop, not the world drop
tables, which are references that do not always roll and are not followed).
Abilities = what it casts (boss_spells), as for the cast-built dungeons.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Dict, List

from lib import boss_spells

CONTINENTS = (0, 1, 530, 571)
BC_ZONES = {3430, 3433, 3487, 3524, 3525, 3557, 4080}   # Eversong, Ghostlands, Silvermoon, Azuremyst, Bloodmyst, Exodar, Quel'Danas
TIER = {0: 0, 1: 0, 530: 1, 571: 2}
MAX_PINS = 64 
PATH_STEP = 0.006                # path points closer than this (map fraction) to the last kept one are dropped
MAX_PATH = 120                   # path points per creature, all its routes together
                   # spawn points drawn per creature (Foe Reaper 4000 has 41)
# Cataclysm zones are empty on this server (rare_zones.NO_RARE_ZONES, user 2026-12-15): no journal page
CATA_ZONES = {'Hyjal', 'Uldum', "Vashj'ir", "Kelp'thar Forest", 'Shimmering Expanse', 'Abyssal Depths', 'Tol Barad',
              'Tol Barad Peninsula', 'Highlands'}


ART_PREFIX = 'interface/questionframe/answer-warboard-'
# our zone (lower case) -> the card that shows it: zones Cataclysm split or merged keep their old name here
ART_ALIAS = {'the barrens': 'classic-northernbarrens', 'stranglethorn vale': 'classic-northernstranglethorn',
             'alterac mountains': 'classic-hillsbradfoothills', 'the hinterlands': 'classic-hinterlands',
             'the storm peaks': 'wotlk-stormpeaks', 'dire maul': 'classic-feralas'}
ART_WANTED: Dict[str, int] = {}                 # card -> FileDataID, filled by build(), written by write_art()


def _art_card(name: str, by_path: Dict[str, int]):
    """Zone name -> (card, fdid) or None."""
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
    """Write the zone cards build() chose into zpak_dir's source- and parsed-assets; returns how many."""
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


def build(db, loot, text, load_items, zone_tiles: Dict[str, int], custom_min: int, blacklist,
          out_inst: list, out_enc: list, used_items: set, stats) -> None:
    from lib import rare as rl
    from lib.rare_zones import stock_ranks
    from lib.terrain_reader import MapHeightReader

    area = {r['id']: (r['zone_id'], r['name_enus']) for r in db.d("SELECT id, zone_id, name_enus FROM areatable")}
    ft = {r['id']: (r['faction_group'], r['friend_group']) for r in
          db.d("SELECT id, faction_group, friend_group FROM factiontemplate")}
    tmpl = {}
    for r in db.w("SELECT entry, name, subname, minlevel, maxlevel, `rank`, faction, lootid FROM creature_template "
                  "WHERE `rank` IN (2, 3, 4) AND type <> 8 AND npcflag = 0 AND (unit_flags & 0x02000002) = 0 "
                  "AND (flags_extra & 0x80) = 0"):
        g, fr = ft.get(r['faction'], (0, 0))
        if (g | fr) & 7:
            continue                                   # friendly to players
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
    for r in db.w(f"SELECT guid, id, map, position_x x, position_y y FROM creature WHERE map IN "
                  f"({','.join(map(str, CONTINENTS))}) AND (phaseMask & 1) AND id IN "
                  f"({','.join(map(str, tmpl)) or 0})"):
        if r['guid'] in event:
            continue
        zid = rl.top_zone(area, reader.get_area(r['map'], r['x'], r['y']))
        if not zid:
            continue
        z = zones.setdefault(zid, {'map': r['map'], 'rares': defaultdict(list)})
        z['rares'][r['id']].append((r['x'], r['y']))
        if paths_of.get(r['guid']) in wp:
            z.setdefault('paths', defaultdict(list))[r['id']].append(paths_of[r['guid']])

    wma = {r['area_id']: r for r in db.d("SELECT area_id, map_id, area_name, loc_left, loc_right, loc_top, loc_bottom "
                                         "FROM worldmaparea WHERE area_id > 0")}
    from lib import retail
    by_path = retail.listfile()[0]
    ART_WANTED.clear()
    abil = boss_spells.boss_abilities(db, {e for z in zones.values() for e in z['rares']})
    ids = {a.spell for v in abil.values() for a in v}
    text.add_spells(ids)
    text.add_spells({text.spells[i]['effect_trigger_spell_1'] for i in ids if i in text.spells})
    summons = {text.spells[i][f'effect_misc_value_a_{k}'] for i in ids if i in text.spells
               for k in (1, 2, 3) if text.spells[i][f'effect_{k}'] in (28, 56)} - {0}
    cnames = {r['entry']: r['name'] for r in db.w(
        f"SELECT entry, name FROM creature_template WHERE entry IN ({','.join(map(str, summons))})")} if summons else {}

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
        enc_ids, lv = [], []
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
            routes, budget = [], MAX_PATH
            for pid in dict.fromkeys(z.get('paths', {}).get(e, [])):
                pts = []
                for x, y in wp[pid]:
                    p = pin(x, y)
                    if p and (not pts or abs(p[0] - pts[-1][0]) + abs(p[1] - pts[-1][1]) >= PATH_STEP):
                        pts.append(p)
                if len(pts) >= 2 and budget >= len(pts):
                    routes.append(pts)
                    budget -= len(pts)
            rank = t['rank']
            if rank in (2, 4):
                rank = 2 if stock.get(e) == 2 else 4
            kind = {3: 'World Boss', 2: 'Rare Elite', 4: 'Rare'}[rank]
            level = f"{t['minlevel']}" if t['minlevel'] == t['maxlevel'] else f"{t['minlevel']}-{t['maxlevel']}"
            lv += [t['minlevel'], t['maxlevel']]
            n, shown = len(z['rares'][e]), min(len(pins), MAX_PINS)
            if not shown:
                spots = f"{n} spawn point{'s' if n > 1 else ''}."
            elif shown >= n:
                spots = "1 spawn point, marked on the map." if n == 1 else f"{n} spawn points, all marked on the map."
            else:                                       # several spawns on one spot, or past the cap
                spots = f"{n} spawn points; the map marks {shown} places."
            desc = f"{kind}, level {level}. {spots}" + (" It patrols the route drawn on the map." if routes else "")
            secs, _, _ = text.our_sections([], abil.get(e, []), cnames, owner=t['name'])
            out_enc.append({'name': t['name'], 'creature': e, 'optional': rank != 3,
                            'loot': {0: [(i, p, 0) for i, p in keep]} if keep else {}, 'picks': {},
                            'desc': desc, 'sections': secs, 'pins': pins[:MAX_PINS], 'mark': mark,
                            'paths': routes})
            enc_ids.append(len(out_enc))
            used_items.update(i for i, _ in keep)
            stats['zone_rares'] += 1
        art = _art_card(name, by_path)
        if art:
            ART_WANTED[art[0]] = art[1]
        tier = 1 if zid in BC_ZONES else TIER.get(z['map'], 0)
        levels = f"{min(lv)}-{max(lv)}" if lv and min(lv) != max(lv) else (str(lv[0]) if lv else '')
        out_inst.append({'lore': '', 'map': z['map'], 'name': name, 'mname': name, 'exp': tier, 'raid': False,
                         'zone': zid, 'tex': '', 'art': art[0] if art else '', 'diffs': [(0, 'Normal', levels)], 'enc': enc_ids,
                         'dmap': (w['area_name'], []) if has_map else None})
        stats['zones'] += 1
