"""gen domain: phase (F-194, not F-011).

Generate the phase_definitions table + rows + phase conditions for the goblin zone.
- phase_definitions: rows for zones 4720 (Lost Isles) + 4737 (Kezan). phaseId is ZEROED
  (client-side Cata phase ids, meaningless on 3.3.5a). originmap / terrainswapmap are now
  carried through from the donor: PhaseMgr loads but IGNORES both (PhaseMgr.h), so they are
  inert server-side, and F-196's terrain-swap driver reads terrainswapmap as its single
  source of truth for which child map a phasemask wants (659 = LostIslesPhase1 = the burning
  island, 661 = LostIslesPhase2 = the Town-In-A-Box town).
- conditions: the Neltharion source-type-25 (PHASE_DEFINITION) quest conditions for those
  zones, emitted as AC CONDITION_SOURCE_TYPE_PHASE (26). Condition type numbers are identical
  (QUESTREWARDED=8, QUESTTAKEN=9, QUEST_NONE=14, QUEST_COMPLETE=28).

Ported from Scripts/Goblin Zone Port/gen_phase_sql.py. The original read phase_definitions
from a saved text dump and the conditions from a local sqlite; this reads phase_definitions
straight from the Neltharion world.zip dump (that table is not part of the standard
`extract-neltharion` load) and the conditions from the Neltharion MySQL via ctx.q.

Tagged [AUTO,F-194] (single non-SFX file); emitted on the Lost Isles pass only.
"""
import io
import os
import re
import zipfile

NAME = "phase"
TABLES = ["phase_definitions", "conditions", "spell_area"]
TIER = "base"

# Zones come from the port profile (ctx.profile.zone_ids).

# world.zip dump path (same resolution as `zep goblin extract-neltharion`).
_TOOLS = "/workspace/project/Zeppelin-Tools"
_DEFAULT_WORLD_ZIP = os.getenv(
    "NELTHARION_WORLD_ZIP",
    os.path.join(_TOOLS, "Neltharion-Source", "Project-Neltharion-4.3.4-Cataclysm",
                 "source", "sql", "base", "world.zip"))

_HDR = re.compile(r"^\s*REPLACE\s+INTO\s+`([a-z0-9_]+)`\s*\(([^)]*)\)\s+VALUES\s+", re.I | re.S)


def _open_world_sql(world_zip):
    if world_zip.lower().endswith(".zip"):
        zf = zipfile.ZipFile(world_zip)
        name = next((n for n in zf.namelist() if n.lower().endswith(".sql")), None)
        if not name:
            raise RuntimeError("no .sql member inside %s" % world_zip)
        return io.TextIOWrapper(zf.open(name), encoding="utf-8", errors="replace")
    return open(world_zip, "r", encoding="utf-8", errors="replace")


def _statements(fh, chunk=1 << 20):
    buf, in_str, esc = [], False, False
    while True:
        data = fh.read(chunk)
        if not data:
            break
        for ch in data:
            if in_str:
                buf.append(ch)
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == "'":
                    in_str = False
                continue
            if ch == "'":
                in_str = True
                buf.append(ch)
            elif ch == ";":
                yield "".join(buf)
                buf = []
            else:
                buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        yield tail


def _parse_values(s):
    rows = []
    i, n = 0, len(s)
    while i < n:
        while i < n and s[i] != '(':
            i += 1
        if i >= n:
            break
        i += 1
        row, field = [], []
        in_str, started_str = False, False
        while i < n:
            c = s[i]
            if in_str:
                if c == '\\':
                    nxt = s[i + 1] if i + 1 < n else ''
                    field.append({'n': '\n', 'r': '\r', 't': '\t', '0': '\0'}.get(nxt, nxt))
                    i += 2
                    continue
                if c == "'":
                    if i + 1 < n and s[i + 1] == "'":
                        field.append("'")
                        i += 2
                        continue
                    in_str = False
                    i += 1
                    continue
                field.append(c)
                i += 1
                continue
            if c == "'":
                in_str, started_str = True, True
                i += 1
                continue
            if c == ',' or c == ')':
                raw = "".join(field)
                row.append(None if (not started_str and raw.strip().upper() == "NULL") else raw)
                field, started_str = [], False
                if c == ')':
                    rows.append(row)
                    i += 1
                    break
                i += 1
                continue
            field.append(c)
            i += 1
    return rows


def _load_phase_definitions(zones):
    """(zoneId, entry, phaseMask, originmap, terrainswapmap, flags, comment), dump order."""
    if not os.path.exists(_DEFAULT_WORLD_ZIP):
        raise RuntimeError("Neltharion world dump not found: %s "
                           "(set NELTHARION_WORLD_ZIP)" % _DEFAULT_WORLD_ZIP)
    fh = _open_world_sql(_DEFAULT_WORLD_ZIP)
    out = []
    try:
        for stmt in _statements(fh):
            m = _HDR.match(stmt)
            if not m or m.group(1) != "phase_definitions":
                continue
            cols = [c.strip().strip('`') for c in m.group(2).split(',')]
            idx = {c: k for k, c in enumerate(cols)}
            for r in _parse_values(stmt[m.end():]):
                if len(r) != len(cols):
                    continue
                z = int(r[idx["zoneId"]])
                if z not in zones:
                    continue
                out.append((z, int(r[idx["entry"]]), int(r[idx["phaseMask"]]),
                            int(r[idx["originmap"]]), int(r[idx["terrainswapmap"]]),
                            int(r[idx["flags"]]), (r[idx["comment"]] or "").strip()))
    finally:
        fh.close()
    return out


SPELL_AURA_PHASE = 261
SPELL_AREA_COLS = ("spell", "area", "quest_start", "quest_end", "aura_spell", "racemask",
                   "gender", "autocast", "quest_start_status", "quest_end_status")


def _port_areas(ctx):
    """The port's zones plus every 4.3.4 AreaTable sub-area under them."""
    recs, _ = ctx.read_wdbc(ctx.whitemane_dbc("AreaTable.dbc"))
    zones = set(ctx.profile.zone_ids)
    return {r[0] for r in recs if r[0] in zones or r[2] in zones}


def _phase_aura_spells(ctx, spells):
    """Of `spells`, those with a SPELL_AURA_PHASE effect in the 4.3.4 client (SpellEffect.dbc:
    field 3 = aura, field 24 = SpellID)."""
    recs, _ = ctx.read_wdbc(ctx.whitemane_dbc("SpellEffect.dbc"))
    return {r[24] for r in recs if r[3] == SPELL_AURA_PHASE and r[24] in spells}


def spell_area_rows(ctx):
    """spell_area rows to ship for the port's areas (cached; [] when port_spell_area is off).

    ACF-242: Gilneas NPCs that a quest reveals (Gwen Armstead 34936, quest 14094) spawn with
    aura 49414 "Generic Quest Invisibility 1"; players see them through 49416 "Detection 1",
    which the donors grant ONLY via spell_area. With no spell_area ported every such NPC was
    invisible to everyone. Rules:
      * Neltharion's rows (world dump) are the source; TDB 4.3.4 adds the (spell, area) pairs
        Neltharion lacks - e.g. 49416 in Merchant Square 4756 from Lockdown! (14078), which is
        where Gwen stands on our map-0 terrain (Neltharion grants it in 4757 only).
      * Rows naming a spell the 4.3.4 client lacks (Neltharion customs 151xxx) are dropped.
      * Phase auras (aura 261) are dropped: PhaseMgr (F-194 phase_definitions) owns the
        phasemask in these zones and overwrites it on every recalc.
      * racemask: Cata Worgen bit 22 -> our race 12. TDB `flags` bit 0 = autocast.
    """
    cache = ctx.__dict__.get("_phase_spell_area")
    if cache is not None:
        return cache
    out = []
    if ctx.profile.port_spell_area:
        areas = _port_areas(ctx)
        rows, seen = [], set()
        fh = _open_world_sql(_DEFAULT_WORLD_ZIP)
        try:
            for stmt in _statements(fh):
                m = _HDR.match(stmt)
                if not m or m.group(1) != "spell_area":
                    continue
                cols = [c.strip().strip('`') for c in m.group(2).split(',')]
                for r in _parse_values(stmt[m.end():]):
                    if len(r) != len(cols):
                        continue
                    d = {k: int(str(v).strip() or 0) for k, v in zip(cols, r)}
                    if d["area"] in areas:
                        rows.append(d); seen.add((d["spell"], d["area"]))
        finally:
            fh.close()
        for r in ctx.tdb_q("SELECT * FROM spell_area WHERE area IN (%s)" % ",".join(map(str, sorted(areas)))):
            if (int(r["spell"]), int(r["area"])) in seen:
                continue
            d = {k: int(r[k]) for k in ("spell", "area", "quest_start", "quest_end", "aura_spell",
                                        "racemask", "gender", "quest_start_status", "quest_end_status")}
            d["autocast"] = int(r["flags"]) & 1
            rows.append(d)
        phase = _phase_aura_spells(ctx, {r["spell"] for r in rows})
        # Neltharion custom spells (151xxx) exist in no client: their rows are dead
        cata_spells = {r[0] for r in ctx.read_wdbc(ctx.whitemane_dbc("Spell.dbc"))[0]}
        races = _races()
        for d in rows:
            # aura_spell 8326 = Ghost: Cata gives flyable zones a ghost-only spell (55164
            # Spectral Gryphon). The port lands on a 3.3.5 map with no flying, so a dead
            # player riding a gryphon is wrong (ACI-499); ghost rules stay stock.
            if d["spell"] in phase or d["spell"] not in cata_spells or d["aura_spell"] == 8326 \
                    or (d["aura_spell"] > 0 and d["aura_spell"] not in cata_spells):
                continue
            d["racemask"] = races.map_race_mask(d["racemask"])
            out.append({c: d[c] for c in SPELL_AREA_COLS})
        out.sort(key=lambda d: (d["spell"], d["area"], d["quest_start"]))
    ctx.__dict__["_phase_spell_area"] = out
    return out


def spell_area_spells(ctx):
    """Spells the shipped spell_area rows apply (fed into _spellscope's reference walk)."""
    rows = spell_area_rows(ctx)
    return sorted({r["spell"] for r in rows} | {r["aura_spell"] for r in rows if r["aura_spell"] > 0})


def _races():
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_races.py")
    spec = importlib.util.spec_from_file_location("goblin_gen__races_p", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_QUEST_CONDS = (8, 9, 14, 28, 47)   # rewarded, taken, none, complete, queststate


def _drop_missing_quest_negations(ctx, conds):
    """(see the call site) -> (kept conds, dropped quest ids)."""
    qids = {cv1 for (_z, _se, _sid, _eg, ct, _ctg, cv1, _cv2, _cv3, neg) in conds
            if ct in _QUEST_CONDS}
    if not qids:
        return conds, []
    have = set()
    for z in ctx.profile.zones:
        have |= set(ctx.fixture("item_scope" + z.sfx)["quests"]) & qids
    ask = sorted(qids - have)
    if ask:
        import subprocess, sys
        craft = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        r = subprocess.run([sys.executable, "-m", "cli.zep", "world", "sql", "query",
                            "SELECT ID FROM quest_template WHERE ID IN (%s)" % ",".join(map(str, ask))],
                           capture_output=True, text=True, cwd=craft)
        if r.returncode != 0:
            raise RuntimeError("world query failed: %s" % r.stderr[-300:])
        have |= {int(x) for x in r.stdout.split() if x.strip().isdigit()}
    kept, gone = [], set()
    for c in conds:
        ct, cv1, neg = c[4], c[6], c[9]
        if ct in _QUEST_CONDS and cv1 not in have:
            if neg:
                gone.add(cv1)
                continue
            print("  ! phase condition needs quest %d, which exists nowhere (phase never applies)" % cv1)
        kept.append(c)
    return kept, sorted(gone)


def emit(ctx):
    if not ctx.is_first:                       # single non-SFX file; emit on the Lost Isles pass only
        return "skipped (emitted on Lost Isles pass)"

    ZONES = ctx.profile.zone_ids
    defs = _load_phase_definitions(ZONES)

    def gi(v, d=0):
        try:
            return int(float(str(v).strip()))
        except (TypeError, ValueError):
            return d

    # --- phase conditions (source type 25 in export -> 26 in AC) ---
    conds = []
    for z in ZONES:
        rows = ctx.q("SELECT * FROM conditions "
                     "WHERE TRIM(SourceTypeOrReferenceId)='25' AND TRIM(SourceGroup)=%s", (str(z),))
        # stable sort by SourceEntry preserves dump order within an entry (matches the
        # original sqlite `ORDER BY CAST(SourceEntry AS INT)`, which was stable on row order).
        rows.sort(key=lambda r: gi(r["SourceEntry"]))
        for r in rows:
            conds.append((z, gi(r["SourceEntry"]), gi(r["SourceId"]), gi(r["ElseGroup"]),
                          gi(r["ConditionTypeOrReference"]), gi(r["ConditionTarget"]),
                          gi(r["ConditionValue1"]), gi(r["ConditionValue2"]), gi(r["ConditionValue3"]),
                          gi(r["NegativeCondition"])))

    ctx.col.ddl("phase_definitions", "\n".join([
        "CREATE TABLE IF NOT EXISTS `phase_definitions` (",
        "  `zoneId` INT UNSIGNED NOT NULL DEFAULT 0,",
        "  `entry` INT UNSIGNED NOT NULL DEFAULT 0,",
        "  `phaseMask` INT UNSIGNED NOT NULL DEFAULT 0,",
        "  `phaseId` INT UNSIGNED NOT NULL DEFAULT 0,",
        "  `originmap` INT UNSIGNED NOT NULL DEFAULT 0,",
        "  `terrainswapmap` INT UNSIGNED NOT NULL DEFAULT 0,",
        "  `flags` TINYINT UNSIGNED NOT NULL DEFAULT 0,",
        "  `comment` TEXT DEFAULT NULL,",
        "  PRIMARY KEY (`zoneId`,`entry`)\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;\n",
    ]))
    ctx.col.delete("phase_definitions", "zoneId IN (%s)" % ",".join(map(str, ZONES)))
    # ACF-242: keep a terrain swap only when the server HAS that map's terrain. Gilneas City's
    # rows swap to 638 (and Gilneas to 655/656): none of them has data/maps files, and the
    # donor's own map (654 = our map 0) is no swap at all. A dangling swap id sent the bot's
    # path planner to a missing 638.mmap ("cannot reach giver" on every Gilneas City NPC) and
    # points the F-196 client terrain driver at terrain we do not ship (ACF-223L).
    maps_dir = os.path.join(os.getenv("SERVER_DATA_PATH", "/workspace/project/data"), "maps")
    have_maps = {int(f[:3]) for f in os.listdir(maps_dir) if f.endswith(".map")} if os.path.isdir(maps_dir) else set()
    # ACI-558: server-only swaps (terrain_swaps.json server_swaps) are navmesh variants with no
    # .map files of their own (base heights); they count as present.
    import sys
    from pathlib import Path
    _cli = str(Path(__file__).resolve().parents[2])
    if _cli not in sys.path:
        sys.path.insert(0, _cli)
    from lib.terrain_swaps import server_only_swaps
    have_maps |= set(server_only_swaps())
    # The donor's own map (654 for Gilneas) is "no swap". An extra donor map folded onto ours can
    # still BE a swap (655 = the Duskhaven flood, ACI-562): it stays when its .map files exist
    # (`zep world terrain swap-server-maps 4714`).
    dropped = sorted({d[4] for d in defs if d[4] and (d[4] == ctx.profile.src_map or d[4] not in have_maps)})
    defs = [(z, e, pm, om, 0 if tsm in dropped else tsm, fl, cm) for z, e, pm, om, tsm, fl, cm in defs]
    # ACI-562: profile overrides {(zone, phaseMask): swap} (only to a swap whose terrain exists).
    ovr = {k: v for k, v in getattr(ctx.profile, "terrain_swap_overrides", {}).items() if v in have_maps}
    defs = [(z, e, pm, om, ovr.get((z, pm), tsm), fl, cm) for z, e, pm, om, tsm, fl, cm in defs]
    # ACI-562: terrain-only rules for combined masks the core Resolve would send to base (OR
    # rows such as Gilneas entry 6 add bit 2 on top of a flood phase: 4|2 = 6 overlaps a swap-0
    # rule and a 655 rule, which disagree). The core and ZepTerrain.lua pick an EXACT mask first,
    # so each extra mask gets its own row. PhaseMgr never applies them: they sit behind a
    # no-op terminator (mask 0, flags 0x2 NO_MORE_PHASES, no conditions) that ends the zone's
    # definition loop. Entries start at 20 so donor entries keep their numbers.
    extra = {}
    for (z, pm), sm in getattr(ctx.profile, "terrain_swap_extra_rules", {}).items():
        if sm in have_maps:
            extra.setdefault(z, []).append((pm, sm))
    for z, rules in sorted(extra.items()):
        defs.append((z, 20, 0, ctx.profile.src_map, 0, 0x2,
                     "ACI-562 terminator: no-op, ends PhaseMgr here; terrain-only rules follow"))
        for i, (pm, sm) in enumerate(sorted(rules), 21):
            defs.append((z, i, pm, ctx.profile.src_map, sm, 0, "ACI-562 terrain-only rule mask %d" % pm))
    for z, e, pm, om, tsm, fl, cm in defs:
        ctx.col.add("phase_definitions", {
            "zoneId": z, "entry": e, "phaseMask": pm, "phaseId": 0,
            "originmap": om, "terrainswapmap": tsm, "flags": fl, "comment": cm,
        })

    # phase conditions (CONDITION_SOURCE_TYPE_PHASE = 26; SourceGroup=zoneId)
    # ACI-499: a NEGATED quest condition on a quest that exists nowhere (not ported, not in
    # the world DB) is always true; AC skips the row with a boot error, so drop it here.
    # (Gilneas 4755 phase 2: "14159 rewarded AND NOT 26266 rewarded", 26266 = Cata-only.)
    # A non-negated one would mean "never", so it is reported, not dropped.
    conds, gone_q = _drop_missing_quest_negations(ctx, conds)
    if gone_q:
        print("phase: negated conditions on non-existent quests dropped: %s"
              % ", ".join(str(q) for q in gone_q))
    ids = ",".join(map(str, ZONES))
    ctx.col.delete("conditions",
                   "SourceTypeOrReferenceId=26 AND SourceGroup IN (%s)" % ids)
    for (z, se, sid, eg, ct, ctg, cv1, cv2, cv3, neg) in conds:
        ctx.col.add("conditions", {
            "SourceTypeOrReferenceId": 26, "SourceGroup": z, "SourceEntry": se,
            "SourceId": sid, "ElseGroup": eg, "ConditionTypeOrReference": ct,
            "ConditionTarget": ctg, "ConditionValue1": cv1, "ConditionValue2": cv2,
            "ConditionValue3": cv3, "NegativeCondition": neg,
            "ErrorType": 0, "ErrorTextId": 0, "ScriptName": "", "Comment": "F-194 phase",
        })
    sa = spell_area_rows(ctx)
    if sa:
        # Delete over every port-only area (not just those that still have rows), or a
        # row the filter drops later stays live (I-499: 55164 on 4755 survived regen).
        stock_areas = {int(r["id"]) for r in ctx.stock_dbc_query("SELECT id FROM areatable")}
        areas = {r["area"] for r in sa} | (_port_areas(ctx) - stock_areas)
        ctx.col.delete("spell_area", "area IN (%s)" % ",".join(str(a) for a in sorted(areas)))
        for r in sa:
            ctx.col.add("spell_area", r, sort_key=(r["spell"], r["area"], r["quest_start"]))
    per_zone = ", ".join("%d %s" % (sum(1 for d in defs if d[0] == zc.zone_id), zc.label)
                         for zc in ctx.profile.zones)
    out = "phase_definitions=%d (%s) conditions=%d" % (len(defs), per_zone, len(conds))
    if dropped:
        out += " terrainswapmap dropped (no server terrain / donor map): %s" % dropped
    if sa:
        out += " spell_area=%d (spells %s)" % (len(sa), spell_area_spells(ctx))
    return out
