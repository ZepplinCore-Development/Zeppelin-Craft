"""gen domain: wmoareatable (ACI-567).

Cata `WMOAreaTable.dbc` rows for the WMOs placed in the port's zones whose WMO id
no stock row and no other zpak describes.

WHY THIS EXISTS
---------------
Indoors (a WMO group flagged 0x2000) the 3.3.5a client takes zone music, intro,
ambience and reverb ONLY from WMOAreaTable: the group row, else the root row
(group -1). It never falls back to AreaTable there (wowdecomp AreaList.cpp
`AreaListUpdateSounds`, OFFSET 0x0078E9A0). A WMO with no rows at all therefore
plays NOTHING inside: the zone music fades out the moment you step through a door.
Outdoors a non-zero row value overrides the area's, a zero falls back to the area.

OA's map-0 Gilneas tiles place ~40 Cata Gilneas WMOs (wmo ids 5581-6406: the
Stormglen and Duskhaven houses, the cathedral, Greymane Manor, the prison...)
and none of them had a row, so every Gilneas interior was silent. Cata sets
GilneasTown music (909) inside the houses, Gilneas City (906) in the cathedral
and the town square, Greymane Manor (911) in the manor, etc.

SCOPE
-----
Every donor ADT tile (maps `profile.wmo_area_maps`, read from the Whitemane
extract) with at least one MCNK in the port's zones (area -> parent chain) is
read for its placed WMOs (`_obj0.adt` MWMO, else the root ADT); each root WMO's
MOHD gives its WMO id. A WMO id with ANY row in pristine stock or in another
zpak's `*wmoareatable*.sql` is left alone (its rows already ship; a second row
for the same key would be a duplicate). All donor rows of the remaining ids are
ported 1:1 (the first 11 fields + name are the 3.3.5a layout; Cata's 3 trailing
underwater fields are dropped) under their Cata ids, which are free in stock.
`area_table_id` naming an area our AreaTable lacks becomes 0 (reported).

Emitted on the first pass: the scope is map tiles, not collected rows.
"""
import glob
import os
import re
import struct

NAME = "wmoareatable"
TABLES = ["wmoareatable"]
READS = []
TIER = "base"

FIELDS = ("id", "wmo_id", "name_set_id", "wmo_group_id", "sound_provider_pref",
          "sound_provider_pref_underwater", "ambience_id", "zone_music", "intro_sound",
          "flags", "area_table_id")
NAME_FIELD = 11
NAME_FLAGS = 16712188          # as OA's own rows ([BASE,F-036]_wmoareatable.sql)


def _chunks(d):
    i = 0
    while i + 8 <= len(d):
        magic = d[i:i + 4][::-1]
        size = struct.unpack_from("<I", d, i + 4)[0]
        yield magic, i + 8, size
        i += 8 + size


def _wm_index(ctx):
    """lowercase client path -> abs path over the Whitemane extract (World/ only)."""
    from cli.commands.goblin import WHITEMANE_OUT
    idx = {}
    for top in ("World", "world"):
        root = os.path.join(WHITEMANE_OUT, top)
        for dp, _dn, fns in os.walk(root):
            for fn in fns:
                p = os.path.join(dp, fn)
                idx.setdefault(os.path.relpath(p, WHITEMANE_OUT).replace("\\", "/").lower(), p)
    return idx


def _other_zpak_wmo_ids(ctx):
    """WMO ids that any OTHER zpak's wmoareatable SQL defines rows for."""
    from cli.commands.goblin import _CLI_DIR
    own = os.path.realpath(ctx.profile.zpak_dir)
    ids = set()
    zp = os.path.join(os.path.dirname(_CLI_DIR), "zpaks")
    for path in glob.glob(os.path.join(zp, "*", "dbc", "*wmoareatable*.sql")):
        if os.path.realpath(path).startswith(own + os.sep) and "[%s]" % ctx.profile.auto_tag in path:
            continue
        s = open(path, encoding="utf-8").read()
        ids |= {int(m) for m in re.findall(r"VALUES \(\d+,\s*(\d+),", s)}
        ids |= {int(m) for m in re.findall(r"\bwmo_id`?\s*=\s*(\d+)", s)}
    return ids


def emit(ctx):
    maps = ctx.profile.wmo_area_maps
    if not maps:
        return "skipped (profile.wmo_area_maps off)"
    if not ctx.is_first:
        return "skipped (emits on the first pass)"

    at, _ = ctx.read_wdbc(ctx.whitemane_dbc("AreaTable.dbc"))
    parent = {r[0]: r[2] for r in at}
    zones = set(ctx.profile.zone_ids)

    def in_port(a):
        for _ in range(6):
            if not a:
                return False
            if a in zones:
                return True
            a = parent.get(a, 0)
        return False

    mrecs, mstr = ctx.read_wdbc(ctx.whitemane_dbc("Map.dbc"))
    mapdir = {r[0]: mstr(r[1]) for r in mrecs}
    idx = _wm_index(ctx)

    names = set()
    tiles = 0
    for m in maps:
        d = mapdir.get(m)
        if not d:
            continue
        pre = "world/maps/%s/%s_" % (d.lower(), d.lower())
        for key in sorted(k for k in idx if k.startswith(pre)):
            tail = key[len(pre):]
            if not re.fullmatch(r"\d+_\d+\.adt", tail):
                continue
            root = open(idx[key], "rb").read()
            if not any(mg == b"MCNK" and size >= 0x38 and
                       in_port(struct.unpack_from("<I", root, off + 0x34)[0])
                       for mg, off, size in _chunks(root)):
                continue
            tiles += 1
            obj = idx.get(key[:-4] + "_obj0.adt")
            data = open(obj, "rb").read() if obj else root
            for mg, off, size in _chunks(data):
                if mg == b"MWMO":
                    names |= {n.decode("latin1").replace("\\", "/").lower()
                              for n in data[off:off + size].split(b"\0") if n}

    wmo_ids, missing_roots = {}, []
    for n in sorted(names):
        p = idx.get(n)
        if not p:
            missing_roots.append(n)
            continue
        d = open(p, "rb").read()
        for mg, off, size in _chunks(d):
            if mg == b"MOHD":
                wmo_ids[struct.unpack_from("<I", d, off + 32)[0]] = n
                break

    # STOCK, never live (reference_dbc_stock_determinism); other zpaks from their files.
    stock = ctx.stock_dbc_query("SELECT DISTINCT wmo_id FROM wmoareatable")
    have = {int(r["wmo_id"]) for r in stock} | _other_zpak_wmo_ids(ctx)
    stock_ids = {int(r["id"]) for r in ctx.stock_dbc_query("SELECT id FROM wmoareatable")}
    # Our AreaTable = stock + OA (BASE, always applied); no port writes it.
    areas = {int(r["id"]) for r in ctx.dbc_query("SELECT id FROM areatable")}

    want = {w for w in wmo_ids if w and w not in have}   # id 0 = unset, shared by many WMOs
    recs, getstr = ctx.read_wdbc(ctx.whitemane_dbc("WMOAreaTable.dbc"))
    added, zeroed, clash = 0, set(), []
    for r in sorted(recs):
        if r[1] not in want:
            continue
        if r[0] in stock_ids:
            clash.append(r[0])
            continue
        cols = {}
        for i, c in enumerate(FIELDS):
            v = r[i]
            if c == "wmo_group_id" and v >= 0x80000000:
                v -= 0x100000000          # -1 = the root row
            cols[c] = int(v)
        if cols["area_table_id"] and cols["area_table_id"] not in areas:
            zeroed.add(cols["area_table_id"])
            cols["area_table_id"] = 0
        cols["name_enus"] = getstr(r[NAME_FIELD])
        cols["name_flags"] = NAME_FLAGS
        ctx.col.put("wmoareatable", r[0], cols, tier="base", owner=NAME,
                    note="%s ns%d grp %d" % (os.path.basename(wmo_ids[r[1]]), cols["name_set_id"],
                                             cols["wmo_group_id"]))
        added += 1

    out = "%d rows for %d WMOs (%d placed WMOs on %d tiles, %d already described)" % (
        added, len(want), len(wmo_ids), tiles, len(wmo_ids) - len(want))
    if zeroed:
        out += "; area ids we lack -> 0: " + ", ".join(str(a) for a in sorted(zeroed))
    if clash:
        out += "; SKIPPED (id taken by stock): " + ", ".join(str(i) for i in clash)
    if missing_roots:
        out += "; no donor root: " + ", ".join(missing_roots[:5])
    return out
