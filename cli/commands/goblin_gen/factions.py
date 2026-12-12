"""Cata FactionTemplate + Faction rows the port's creatures and gameobjects use (ACF-242).

Every start-zone faction is a Cata addition. Without its FactionTemplate row the
server cannot resolve it, so creatures.py used to flatten any such faction to 35
(friend group 1, no enemies): hostile to nothing, attackable by nothing. On
Gilneas that was 170 of 286 templates - Rampaging Worgen (2174), Bloodfang Worgen
(2179) and every Forsaken invader (2201) - so no fight in the zone could start
(14098 "Evacuate the Merchant Square": the bot swung at 34884 and dealt 0).

For a port with `port_factions` on, creatures.py keeps any donor faction the 4.3.4
client has, and this domain ships the rows that make it resolve:

  * FactionTemplate: every template a COLLECTED creature_template /
    gameobject_template_addon row uses that is neither stock 3.3.5a nor shipped by
    some zpak's DBC file. 4.3.4 FactionTemplate.dbc has the same 14 fields as
    3.3.5a (4 enemies, 4 friends), so rows copy verbatim.
  * Faction: every faction those templates name (own faction, enemies, friends)
    that is missing the same way. Race masks move Cata Worgen bit 22 to our race 12
    (_races.map_race_mask). reputation_index is kept (retail value) - the goblin
    port learned that a Faction with reputation_index -1 makes the town read
    NEUTRAL (I-337) - and a clash with another faction's index is refused.

Goblin keeps `port_factions` off: its zone was fixed by hand (I-337) and its
output must not change. Emitted on the last pass, once both zones are collected.
"""
import glob
import importlib.util
import os
import re
import struct

NAME = "factions"
TABLES = ["factiontemplate", "faction"]
READS = ["creature_template", "gameobject_template_addon"]
TIER = "base"

FT_FIELDS = ("id", "faction", "flags", "faction_group", "friend_group", "enemy_group",
             "enemies_1", "enemies_2", "enemies_3", "enemies_4",
             "friends_1", "friends_2", "friends_3", "friends_4")
NAME_FLAGS = 16712190      # enUS-only locstring mask, as every shipped custom Faction row

_REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")


def _races():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_races.py")
    spec = importlib.util.spec_from_file_location("goblin_gen__races_f", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _f32(u):
    return struct.unpack("<f", struct.pack("<I", u & 0xFFFFFFFF))[0]


def _s32(u):
    return u - (1 << 32) if u >= (1 << 31) else u


def cata_templates(ctx):
    """4.3.4 FactionTemplate rows by id (cached on ctx)."""
    cache = ctx.__dict__.get("_cata_ft")
    if cache is None:
        recs, _ = ctx.read_wdbc(ctx.whitemane_dbc("FactionTemplate.dbc"))
        cache = ctx.__dict__["_cata_ft"] = {r[0]: r for r in recs}
    return cache


def _shipped_ids(table, own_file):
    """Ids of `table` that any zpak's DBC SQL file ships, except this port's own
    generated file (that one is what we are rewriting)."""
    ids = set()
    pats = (re.compile(r"DELETE FROM %s WHERE id IN \(([^)]*)\)" % table, re.I),
            re.compile(r"DELETE FROM %s WHERE id = (\d+)" % table, re.I),
            re.compile(r"INSERT INTO %s SET\s+id = (\d+)" % table, re.I))
    for path in glob.glob(os.path.join(_REPO, "zpaks", "*", "dbc", "*.sql")):
        if os.path.abspath(path) == os.path.abspath(own_file):
            continue
        if table not in os.path.basename(path).lower():
            continue
        s = open(path, encoding="utf-8", errors="ignore").read()
        for p in pats:
            for m in p.finditer(s):
                ids |= {int(x) for x in re.findall(r"\d+", m.group(1))}
    return ids


def emit(ctx):
    P = ctx.profile
    if not P.port_factions:
        return "skipped (port_factions off for this port)"
    if not ctx.is_last:
        return "skipped (emits on the last pass)"
    if not ctx.col.pks("creature_template", owned=True):
        raise RuntimeError("no creature_template collected - factions derives its scope "
                           "from it; run a full `zep goblin gen`")

    used = {}
    for table in ("creature_template", "gameobject_template_addon"):
        for pk in ctx.col.pks(table):
            f = int((ctx.col.get(table, pk) or {}).get("faction") or 0)
            if f:
                used.setdefault(f, []).append("%s %s" % (table.split("_")[0], pk))

    dbc_dir = os.path.join(ctx.zpak_dir, "dbc")
    tag = "[AUTO,%s]" % P.feature
    stock_ft = {int(r["id"]) for r in ctx.stock_dbc_query("SELECT id FROM factiontemplate")}
    have_ft = stock_ft | _shipped_ids("factiontemplate",
                                      os.path.join(dbc_dir, tag + "_factiontemplate.sql"))
    cata = cata_templates(ctx)
    want_ft = sorted(f for f in used if f not in have_ft)
    unknown = [f for f in want_ft if f not in cata]
    want_ft = [f for f in want_ft if f in cata]

    for tid in want_ft:
        row = cata[tid]
        ctx.col.put("factiontemplate", tid, {c: int(row[i]) for i, c in enumerate(FT_FIELDS)},
                    tier="base", owner=NAME,
                    note="%d faction %d <- %d users (%s)" % (
                        tid, row[1], len(used[tid]), ", ".join(used[tid][:3])))

    # Faction rows the shipped templates name
    want_fac = set()
    for tid in want_ft:
        r = cata[tid]
        want_fac |= {r[1], *r[6:14]}
    want_fac.discard(0)
    stock_fac = {int(r["id"]) for r in ctx.stock_dbc_query("SELECT id FROM faction")}
    have_fac = stock_fac | _shipped_ids("faction", os.path.join(dbc_dir, tag + "_faction.sql"))
    want_fac = sorted(f for f in want_fac if f not in have_fac)

    recs, gs = ctx.read_wdbc(ctx.whitemane_dbc("Faction.dbc"))
    src = {r[0]: r for r in recs}
    races = _races()
    live_idx = {int(r["reputation_index"]): int(r["id"]) for r in ctx.dbc_query(
        "SELECT id, reputation_index FROM faction WHERE reputation_index >= 0")}
    fac_out, absent = [], []
    for fid in want_fac:
        r = src.get(fid)
        if r is None:
            absent.append(fid)
            continue
        idx = _s32(r[1])
        if idx >= 0 and live_idx.get(idx, fid) != fid:
            raise RuntimeError("Faction %d wants reputation_index %d, already used by faction %d"
                               % (fid, idx, live_idx[idx]))
        cols = {"id": fid, "reputation_index": idx}
        for n in range(4):
            cols["reputation_race_mask_%d" % (n + 1)] = races.map_race_mask(r[2 + n])
        for n in range(4):
            cols["reputation_class_mask_%d" % (n + 1)] = r[6 + n]
        for n in range(4):
            cols["reputation_base_%d" % (n + 1)] = _s32(r[10 + n])
        for n in range(4):
            cols["reputation_flags_%d" % (n + 1)] = r[14 + n]
        cols.update({"parent_faction_id": r[18],
                     "parent_faction_mod_1": round(_f32(r[19]), 6),
                     "parent_faction_mod_2": round(_f32(r[20]), 6),
                     "parent_faction_cap_1": r[21], "parent_faction_cap_2": r[22],
                     "name_enus": gs(r[23]), "name_flags": NAME_FLAGS,
                     "description_enus": gs(r[24]), "description_flags": NAME_FLAGS})
        ctx.col.put("faction", fid, cols, tier="base", owner=NAME,
                    note="%d %s (rep index %d)" % (fid, gs(r[23]), idx))
        fac_out.append(fid)

    out = "factiontemplate %d row(s) %s, faction %d row(s) %s" % (
        len(want_ft), want_ft, len(fac_out), fac_out)
    if unknown:
        out += "; NOT in the 4.3.4 client (left as is): %s" % unknown
    if absent:
        out += "; Faction NOT in the 4.3.4 client: %s" % absent
    return out
