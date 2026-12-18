"""gen domain: zone_sounds (ACI-567).

Ships the zone-audio FILES the port's areas and WMOs name that no archive carries.

WHY THIS EXISTS
---------------
Zone music, intros and ambience are client-only: AreaTable / WMOAreaTable ->
ZoneMusic / ZoneIntroMusicTable / SoundAmbience -> SoundEntries -> file. Our
AreaTable/ZoneMusic/SoundEntries rows for the Cata zones come from OA ([BASE,F-036])
and the music from PATCH-M (patch-music, OA's sound.rar), but that set has holes:
Gilneas City's ambience bed AMB_CityGilneas_Day01/Night01 shipped nowhere, so the
city was silent between music tracks. This domain closes the asset side of the
chain from the DONOR data, so a port never depends on what OA happened to pack.

SCOPE
-----
Every Cata AreaTable row in the port's zones (parent chain) plus every Cata
WMOAreaTable row of the WMO ids `wmoareatable.py` ports: their ZoneMusic (day +
night), ZoneIntroMusicTable and SoundAmbience (day + night) SoundEntries, every
file of each. A file counts as shipped when the stock 3.3.5a listfiles or any
zpak's mpq/source-assets hold it - as named, or as `.ogg` for a `.wav` name
(Cata names ambience `.wav` but ships `.ogg`; OUR client opens the exact name, so
the OA row itself is renamed by patch-open-azeroth [I-306]_soundentries.sql).
Missing files are copied from the Whitemane extract (ctx.ship_asset; audio is
format-stable).

ROWS: AreaTable and WMOAreaTable rows are not written here (OA's / wmoareatable.py's).
A ZoneMusic id the port's rows name that neither stock nor any other zpak defines
(Kezan WMOs: 593 Zone-Kezan, 861 Zone-AzsharaGoblin, 814 Zone-FrazzlecrazMotherlode)
resolves to silence, so it is ported with its Cata SoundEntries rows (same rule).
A missing ZoneIntroMusicTable / SoundAmbience row is reported, not ported.
"""
import glob
import os
import re

NAME = "zone_sounds"
TABLES = ["zonemusic", "soundentries"]
READS = ["wmoareatable"]
TIER = "base"

STOCK_LISTS = "/workspace/project/Zeppelin-Tools/Stock Listfiles"


def _shipped_index():
    """Lowercase '/'-paths of every sound file stock or any zpak ships."""
    have = set()
    for lf in glob.glob(os.path.join(STOCK_LISTS, "*")):
        for line in open(lf, encoding="latin1"):
            line = line.strip()
            if line.lower().startswith("sound"):
                have.add(line.replace("\\", "/").lower())
    from cli.commands.goblin import _CLI_DIR
    for top in glob.glob(os.path.join(os.path.dirname(_CLI_DIR), "zpaks", "*", "mpq", "source-assets")):
        for sd in os.listdir(top):
            if sd.lower() != "sound":
                continue
            for dp, _dn, fns in os.walk(os.path.join(top, sd)):
                for fn in fns:
                    have.add(os.path.relpath(os.path.join(dp, fn), top).replace("\\", "/").lower())
    return have


ZM_FIELDS = ("id", "name", "silence_min_day", "silence_min_night", "silence_max_day",
             "silence_max_night", "day_music", "night_music")


def _other_zpak_ids(ctx, table):
    """Ids that any zpak's `*<table>.sql` defines, except this port's own AUTO file."""
    from cli.commands.goblin import _CLI_DIR
    own = os.path.realpath(ctx.profile.zpak_dir)
    ids = set()
    for path in glob.glob(os.path.join(os.path.dirname(_CLI_DIR), "zpaks", "*", "dbc",
                                       "*%s.sql" % table)):
        if os.path.realpath(path).startswith(own + os.sep) and "[%s]" % ctx.profile.auto_tag in path:
            continue
        txt = open(path, encoding="utf-8", errors="replace").read()
        ids |= {int(m) for m in re.findall(r"VALUES \((\d+),", txt)}
        ids |= {int(m) for m in re.findall(r"INSERT INTO `?%s`? SET\s+`?id`? = (\d+)" % table, txt)}
    return ids


def _port_rows(ctx, music, zm):
    """ZoneMusic rows named by the port but defined nowhere -> port them and their
    SoundEntries. Returns a report string."""
    have = ({int(r["id"]) for r in ctx.stock_dbc_query("SELECT id FROM zonemusic")}
            | _other_zpak_ids(ctx, "zonemusic"))
    want = sorted(m for m in music if m and m not in have)
    if not want:
        return ""
    ct = _sibling("creature_text")
    recs, zs = ctx.read_wdbc(ctx.whitemane_dbc("ZoneMusic.dbc"))
    src = {r[0]: r for r in recs}
    se_have = ({int(r["id"]) for r in ctx.stock_dbc_query("SELECT id FROM soundentries")}
               | _other_zpak_ids(ctx, "soundentries") | set(ctx.col.pks("soundentries")))
    serecs, gs = ctx.read_wdbc(ctx.whitemane_dbc("SoundEntries.dbc"))
    se = {r[0]: r for r in serecs}
    done, gaps = [], []
    for m in want:
        r = src.get(m)
        if r is None:
            gaps.append("%d (no 4.3.4 row)" % m)
            continue
        cols = {c: (zs(r[i]) if i == 1 else int(r[i])) for i, c in enumerate(ZM_FIELDS)}
        ctx.col.put("zonemusic", m, cols, tier="base", owner=NAME, note="%d %s" % (m, cols["name"]))
        done.append("%d %s" % (m, cols["name"]))
        for sid in {r[6], r[7]} - {0} - se_have:
            sr = se.get(sid)
            if sr is None:
                gaps.append("SE %d (no 4.3.4 row)" % sid)
                continue
            sc = {}
            for i, c in enumerate(ct.SOUND_FIELDS):
                v = sr[i]
                sc[c] = (gs(v) if v else "") if i in ct.SOUND_STR else (
                    ct._f32(v) if i in ct.SOUND_FLOAT else int(v))
            sc["advanced_id"] = 0
            ctx.col.put("soundentries", sid, sc, tier="base", owner=NAME,
                        note="%d %s (zone music %d)" % (sid, sc["name"], m))
            se_have.add(sid)
    out = "; ZoneMusic ported: " + ", ".join(done)
    if gaps:
        out += "; NOT portable: " + ", ".join(gaps)
    return out


def _sibling(modname):
    import importlib.util
    path = os.path.join(os.path.dirname(__file__), modname + ".py")
    spec = importlib.util.spec_from_file_location("_zs_" + modname, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def emit(ctx):
    if not ctx.profile.wmo_area_maps:
        return "skipped (profile.wmo_area_maps off)"
    if not ctx.is_first:
        return "skipped (emits on the first pass)"

    at, _ = ctx.read_wdbc(ctx.whitemane_dbc("AreaTable.dbc"))
    zones = set(ctx.profile.zone_ids)
    parent = {r[0]: r[2] for r in at}

    def in_port(a):
        for _ in range(6):
            if not a:
                return False
            if a in zones:
                return True
            a = parent.get(a, 0)
        return False

    music, intro, amb = set(), set(), set()
    for r in at:
        if in_port(r[0]):
            amb.add(r[7]); music.add(r[8]); intro.add(r[9])
    for pk in ctx.col.pks("wmoareatable"):
        row = ctx.col.get("wmoareatable", pk) or {}
        amb.add(row.get("ambience_id", 0)); music.add(row.get("zone_music", 0))
        intro.add(row.get("intro_sound", 0))

    zm, _ = ctx.read_wdbc(ctx.whitemane_dbc("ZoneMusic.dbc"))
    zi, _ = ctx.read_wdbc(ctx.whitemane_dbc("ZoneIntroMusicTable.dbc"))
    sa, _ = ctx.read_wdbc(ctx.whitemane_dbc("SoundAmbience.dbc"))
    zm = {r[0]: r for r in zm}; zi = {r[0]: r for r in zi}; sa = {r[0]: r for r in sa}
    rows_out = _port_rows(ctx, music, zm)
    sids = set()
    for m in music:
        if m in zm:
            sids |= {zm[m][6], zm[m][7]}
    for i in intro:
        if i in zi:
            sids.add(zi[i][2])
    for a in amb:
        if a in sa:
            sids |= {sa[a][1], sa[a][2]}
    sids.discard(0)
    # Stock ids resolve through the STOCK row, whose files the stock client ships (Cata
    # renamed some, e.g. DungeonCathedral -> DungeonCatheadral.ogg: never ship those).
    sids -= {int(r["id"]) for r in ctx.stock_dbc_query("SELECT id FROM soundentries")}

    se, gs = ctx.read_wdbc(ctx.whitemane_dbc("SoundEntries.dbc"))
    se = {r[0]: r for r in se}
    have = _shipped_index()
    shipped, missing, files = [], [], 0
    for sid in sorted(sids):
        r = se.get(sid)
        if r is None:
            continue
        base = gs(r[23]).strip("\\")
        for i in range(3, 13):
            f = gs(r[i])
            if not f:
                continue
            files += 1
            rel = ((base + "\\" + f) if base else f).replace("\\", "/")
            cands = [rel]
            if rel.lower().endswith(".wav"):
                cands.append(rel[:-4] + ".ogg")
            if any(c.lower() in have for c in cands):
                continue
            res = "missing"
            for c in reversed(cands):          # Cata ships the .ogg of a .wav name
                res = ctx.ship_asset(c)
                if res != "missing":
                    shipped.append(c)
                    have.add(c.lower())
                    break
            if res == "missing":
                missing.append(rel)
    out = "%d SoundEntries / %d files checked; shipped %d" % (len(sids), files, len(shipped))
    out += rows_out
    if shipped:
        out += ": " + ", ".join(os.path.basename(s) for s in shipped)
    if missing:
        out += "; NOT in the 4.3.4 client: " + ", ".join(missing)
    return out
