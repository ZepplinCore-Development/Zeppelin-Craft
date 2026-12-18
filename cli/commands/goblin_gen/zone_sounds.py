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
format-stable). Rows are not written here: AreaTable/ZoneMusic/SoundEntries are
OA's, WMOAreaTable is wmoareatable.py's.
"""
import glob
import os

NAME = "zone_sounds"
TABLES = []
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
    if shipped:
        out += ": " + ", ".join(os.path.basename(s) for s in shipped)
    if missing:
        out += "; NOT in the 4.3.4 client: " + ", ".join(missing)
    return out
