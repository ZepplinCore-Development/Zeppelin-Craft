"""gen domain: npc_appearance (F-011 white/green-NPC fix).

Ports Scripts/Goblin Zone Port/fix_npc_appearance.py.

Re-points our imported creature displays at the REAL 4.3.4 (Whitemane 15595)
extended_display_info_id and ships the matching CreatureDisplayInfoExtra (bake)
rows so the client loads the pre-baked goblin NPC skins.

Collector overlay domain: patches extended_display_info_id onto the
creaturedisplayinfo rows the `creatures` domain ships this zone (col.pks
owner-filtered — the fallback domains curate their own ext ids), and owns the
matching creaturedisplayinfoextra bake rows.

Inputs:
    * Whitemane CreatureDisplayInfo.dbc / CreatureDisplayInfoExtra.dbc (the Cata
      source of the real ext ids + bake components) via ctx.whitemane_dbc.
    * Our live 3.3.5a CharSections.dbc (worgoblin race-9 sections) — clamp grooming
      so every bake component resolves (a missing skin/face/hair/facialhair section
      fails the atomic bake -> green model).

Grooming clamp only touches race-9 (goblin) extras.

Race 1-8 extras are HD-repointed here (the I-231 / I-255 class): patch-hd-everything
(PATCH-Q) replaces the player-race character M2s in place and re-UVs them, so a Cata
stock-layout bake (`CreatureDisplayExtra-<id>.blp`) puts the face art on unrelated
geometry -> "wrong face". The pack re-baked the stock NPC composites for its own atlas
as `CreatureDisplayExtra-<id>_HD.blp`; we repoint each race 1-8 extra at the closest
such donor instead of shipping the Cata bake. Donor pool = the HD pack's own BLP listing
intersected with the pristine `original_dbc` rows, so every pick is deterministic and
guaranteed to exist in the client.

Profile `rebake_extras` (Gilneas, ACI-499): the donor bake carries ANOTHER NPC's clothes
while the geosets come from our row's items (a dress skirt painted as bare skin). With the
flag on, every race 1-8 extra is instead composed from its own row (live HD CharSections +
the row's ItemDisplayInfo texture components, F-198 compositor, see `_Rebaker`) into
`Textures/BakedNpcTextures/ZepNpcBake-<id>.blp` in the zpak, and `texture` names it. A row
whose CharSections layer is missing falls back to the donor (reported `rebake_failed=`).
"""
import os
import re
import struct
import importlib.util

NAME = "npc_appearance"
TABLES = ["creaturedisplayinfo", "creaturedisplayinfoextra"]
TIER = "overlay"

# Our live 3.3.5a client DBC tree (holds the worgoblin race-9 CharSections). The
# standalone script read this file directly; keep that (env-overridable).
LIVE_DBC = os.getenv("GOBLIN_LIVE_DBC", "/workspace/project/data/dbc")

def _races():
    """Load the sibling race-mapping helper (domains are loaded standalone, not as a package)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_races.py")
    spec = importlib.util.spec_from_file_location("goblin_gen__races", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---- HD face repoint (I-231 / I-255) --------------------------------
# Player races the HD Everything pack (PATCH-Q) replaces in place. Race 9 (goblin),
# 12 (worgen) and 13 (naga) are NOT in this set: they are handled by the grooming
# clamp / their own curated donor sets (I-333, I-334).
HD_RACES = frozenset(range(1, 9))

# The pack's re-baked NPC composites. Env-overridable like LIVE_DBC. Resolved through
# model_sources.pack_dir: patch-hd-everything left zpaks/ for the Asset Library
# (F-216, 2026-10-24), and the old hard-coded zpaks/ path then matched nothing, so
# every race 1-8 extra silently fell back to its Cata bake (wrong faces, I-255 class).


def _default_hd_bake_dir():
    import sys
    cli_dir = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    if cli_dir not in sys.path:
        sys.path.insert(0, cli_dir)            # model_sources imports `lib.*` (cli/ on the path)
    from lib.model_sources import pack_dir
    return os.path.join(str(pack_dir("patch-hd-everything")), "mpq", "source-assets",
                        "Textures", "BakedNPCTextures")


HD_BAKE_DIR = os.getenv("GOBLIN_HD_BAKE_DIR") or _default_hd_bake_dir()

_HD_BAKE_RE = re.compile(r"(?i)^CreatureDisplayExtra-(\d+)_HD\.blp$")


def _hd_donors(ctx):
    """(race, gender, skin_color, face_type) -> [donor rows], each with a shipped bake.

    Deterministic by construction: the id set is the HD pack's own file listing (so a
    donor the pack did not re-bake can never be picked — that would silently fall back
    to the stock client copy and reproduce the bug), and the grooming attributes come
    from the pristine `original_dbc`, never from the live/edited DBC.
    """
    have = {}
    if os.path.isdir(HD_BAKE_DIR):
        for fn in os.listdir(HD_BAKE_DIR):
            m = _HD_BAKE_RE.match(fn)
            if m:
                have[int(m.group(1))] = fn
    pool = {}
    if not have:
        return pool
    for r in ctx.stock_dbc_query(
            "SELECT id, race, gender, skin_color, face_type, hair_style, hair_color,"
            " facial_hair FROM creaturedisplayinfoextra WHERE race BETWEEN 1 AND 8"):
        fn = have.get(r["id"])
        if fn:
            pool.setdefault((r["race"], r["gender"], r["skin_color"], r["face_type"]),
                            []).append((r, fn))
    return pool


def _hd_match(pool, ints):
    """Closest shipped `_HD` bake for this extra, or None.

    Exact on (race, sex, skin_color, face_type) — the face rectangle and the type-8
    Extra texture are both selected by those, so an inexact match is the bug we are
    fixing. Remaining ties break on facial_hair (baked into the face), then
    hair_style / hair_color, then id for stability.
    """
    cand = pool.get((ints[1], ints[2], ints[3], ints[4]))
    if not cand:
        return None
    return sorted(cand, key=lambda c: (c[0]["facial_hair"] != ints[7],
                                       c[0]["hair_style"] != ints[5],
                                       c[0]["hair_color"] != ints[6],
                                       c[0]["id"]))[0][1]


# ---- own-row rebake (ACI-499) ---------------------------------------
REBAKE_NAME = "ZepNpcBake-%d.blp"     # never a stock / HD-pack name: CreatureDisplayExtra-*


class _Rebaker:
    """Compose race 1-8 extras from their own rows (profile.rebake_extras).

    Item rows: original_dbc first (what the stock client has), else the Whitemane
    ItemDisplayInfo row npc_armor ships. Item textures resolve through the client roots
    (enabled zpaks, stock, HD pack) and then the Whitemane extract, where the Cata
    TextureComponents live (they ship nowhere: the bake is the only consumer).
    """

    def __init__(self, ctx):
        import sys
        cli_dir = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
        if cli_dir not in sys.path:
            sys.path.insert(0, cli_dir)
        from pathlib import Path
        from commands.wardrobe import _external_roots
        from lib.wardrobe.compositor import FileResolver
        from lib.wardrobe import extra_bake, blp
        # the Whitemane extract root (ctx.whitemane_dbc = <root>/DBFilesClient/<name>)
        whitemane_root = os.path.dirname(os.path.dirname(ctx.whitemane_dbc("x")))
        self.ctx, self.eb, self.blp = ctx, extra_bake, blp
        self.res = FileResolver(list(_external_roots()) + [Path(whitemane_root)])
        self.stock_db = os.getenv("BACKUP_DBC_NAME", "original_dbc")   # = goblin.STOCK_DBC_NAME
        self._cs = {}
        self._idi = {}
        recs, gs = ctx.read_wdbc(ctx.whitemane_dbc("ItemDisplayInfo.dbc"))
        self._wm = {r[0]: r for r in recs}
        self._wm_gs = gs
        self.assets = os.path.join(ctx.zpak_dir, "mpq", "source-assets")
        self.parsed = os.path.join(ctx.zpak_dir, "mpq", "parsed-assets")
        self.png_dir = os.getenv("GOBLIN_REBAKE_PNG")   # optional: also write each bake as PNG

    def idi(self, did):
        if did not in self._idi:
            rows = self.ctx.dbc_query("SELECT * FROM itemdisplayinfo WHERE id = %d" % did, db=self.stock_db)
            row = rows[0] if rows else None
            if row is None and did in self._wm:
                r = self._wm[did]
                # Whitemane ItemDisplayInfo: region texture strings at fields 15-22 (npc_armor COLS)
                row = {c: self._wm_gs(r[15 + i]) for i, c in enumerate(self.eb.IDI_REGION_COLS.values())}
            self._idi[did] = row
        return self._idi[did]

    def charsection(self, race, gender):
        k = (race, gender)
        if k not in self._cs:
            self._cs[k] = self.eb.charsection_fn(self.ctx.dbc_query, race, gender)
        return self._cs[k]

    def bake(self, row):
        """row dict (EXTRA_COLS) -> (bake file name, item problems). Raises on a missing layer."""
        img, _log, problems = self.eb.bake_extra(row, self.charsection(row["race"], row["gender"]),
                                                 self.idi, self.res)
        name = REBAKE_NAME % row["id"]
        rel = os.path.join("Textures", "BakedNpcTextures", name)
        dest = os.path.join(self.assets, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        tmp = dest + ".tmp"
        self.blp.write_blp_dxt(img, tmp)
        new = open(tmp, "rb").read()
        if os.path.exists(dest) and open(dest, "rb").read() == new:
            os.remove(tmp)
        else:
            os.replace(tmp, dest)
            # a rebake keeps the byte count (512 DXT1 + mips): --parse-build would keep the
            # stale parsed copy, so drop it
            stale = os.path.join(self.parsed, rel.upper())
            if os.path.exists(stale):
                os.remove(stale)
        if self.png_dir:
            os.makedirs(self.png_dir, exist_ok=True)
            img.save(os.path.join(self.png_dir, "%d.png" % row["id"]))
        return name, problems


EXTRA_COLS = ["id", "race", "gender", "skin_color", "face_type", "hair_style",
              "hair_color", "facial_hair", "helm_id", "shoulders_id", "shirt_id",
              "chest_id", "belt_id", "legs_id", "boots_id", "wrists_id", "gloves_id",
              "tabard_id", "cape_id", "can_equip", "texture"]


def emit(ctx):
    sfx = ctx.sfx

    # --- Whitemane CreatureDisplayInfo: id -> (model_id, ext) ---
    recs, _gs = ctx.read_wdbc(ctx.whitemane_dbc("CreatureDisplayInfo.dbc"))
    disp = {}
    for r in recs:
        disp[r[0]] = (r[1], r[3])   # ext = field 3 (extended_display_info_id)

    # --- Whitemane CreatureDisplayInfoExtra: id -> (20 ints, texture) ---
    erecs, egs = ctx.read_wdbc(ctx.whitemane_dbc("CreatureDisplayInfoExtra.dbc"))
    extra = {}
    for r in erecs:
        extra[r[0]] = (list(r[:20]), egs(r[20]))

    # --- valid goblin (race 9) CharSection combos (what can actually bake) ---
    # CharSections: race@1, sex@2, type@3, variation@8, color@9
    crecs, _cgs = ctx.read_wdbc(os.path.join(LIVE_DBC, "CharSections.dbc"))
    VALID = {}   # (gender, type) -> set of (variation, color)
    for r in crecs:
        if r[1] != 9:
            continue
        VALID.setdefault((r[2], r[3]), set()).add((r[8], r[9]))

    def clamp_goblin(ints):
        """Clamp grooming so every bake component (skin/face/hair/facialhair) resolves."""
        g = ints[2]
        skin, face, hstyle, hcolor, fhair = ints[3], ints[4], ints[5], ints[6], ints[7]
        skin_cols = {c for v, c in VALID.get((g, 0), set())}
        face_skins = {c for v, c in VALID.get((g, 1), set())}
        bakeable = (skin_cols & face_skins) or skin_cols or {0}
        if skin not in bakeable:
            skin = min(max(bakeable), skin) if skin > min(bakeable) else min(bakeable)
        if skin not in bakeable:
            skin = min(bakeable)
        if (face, skin) not in VALID.get((g, 1), set()):
            cand = sorted(v for v, c in VALID.get((g, 1), set()) if c == skin)
            face = cand[0] if cand else 0
        if hstyle != 0 and (hstyle, hcolor) not in VALID.get((g, 3), set()):
            cand = sorted(VALID.get((g, 3), set()))
            hstyle, hcolor = (cand[0] if cand else (0, 0))
        if fhair != 0 and (fhair, hcolor) not in VALID.get((g, 2), set()):
            fhair = 0   # piercings/features layer: drop if the Cata variation has no goblin section
        ints[3], ints[4], ints[5], ints[6], ints[7] = skin, face, hstyle, hcolor, fhair
        return ints

    # This zone's shipped displays, straight from the collector (creatures-owned
    # only — the fallback domains curate their own ext ids and bake rows).
    our = ctx.col.pks("creaturedisplayinfo", zone=sfx, owner="creatures")
    updates = []
    need_extra = set()
    for d in our:
        if d in disp:
            _model_id, ext = disp[d]
            if ext > 0:
                updates.append((d, ext))
                need_extra.add(ext)

    # ---- creaturedisplayinfoextra: bake data rows + pre-baked texture BLPs ----
    # The client renders these NPCs from the shipped Cata pre-baked texture
    # (Textures\BakedNpcTextures\CreatureDisplayExtra-<id>.blp) — an extra row
    # without its BLP renders solid green (I-249). Ship it with the row.
    #
    # Runs BEFORE the ext-id overlay: a bake whose race our ChrRaces does not
    # carry crashes the client outright (I-334), so the display must be left
    # un-extended rather than pointed at a row we refuse to ship.
    races = _races()
    hd_pool = _hd_donors(ctx)
    warn = 0
    badrace = []
    hd_fixed = 0
    hd_nodonor = []
    bakes = {"present": 0, "shipped": 0, "missing": 0}
    rebaker = _Rebaker(ctx) if getattr(ctx.profile, "rebake_extras", False) else None
    rebaked, rebake_partial, rebake_failed = 0, [], []
    # A Cata display can point at a STOCK 3.3.5 extra row (Walt Hayward's 37377 -> 1262,
    # Aldwin Laughlin's stock bake, ACI-537). Owning that id would repaint every stock NPC
    # on it (the rebake replaced Aldwin's look in Stormwind), so stock ids are never
    # emitted: the display keeps pointing at the stock row as it is.
    stock_ext = {int(r["id"]) for r in ctx.stock_dbc_query(
        "SELECT id FROM creaturedisplayinfoextra")}
    stock_kept = []
    for eid in sorted(need_extra):
        if eid in stock_ext:
            stock_kept.append(eid)
            continue
        if eid not in extra:
            warn += 1
            continue
        ints, tex = extra[eid]
        ints = list(ints)
        # Cata race id -> our ChrRaces id (Worgen 22 -> 12). A race the live
        # ChrRaces has no row for is a hard #132 in the client, never shipped.
        ints[1], ok = races.map_race(ints[1])
        if not ok:
            badrace.append((eid, extra[eid][0][1]))
            continue
        # equipment fields 8-18 kept intact (npc_armor ships the referenced
        # ItemDisplayInfo rows). Clamp only goblin grooming.
        if ints[1] == 9:
            ints = clamp_goblin(ints)
        # Race 1-8: the Cata bake is unusable on the re-UV'd HD mesh -- repoint at the
        # pack's own re-bake, which already ships in PATCH-Q (no art to copy).
        hd_tex = _hd_match(hd_pool, ints) if ints[1] in HD_RACES else None
        if rebaker is not None and ints[1] in HD_RACES:
            try:
                own, problems = rebaker.bake(dict(zip(EXTRA_COLS, ints + [tex])))
                hd_tex = own
                rebaked += 1
                if problems:
                    rebake_partial.append("%d(%s)" % (eid, "; ".join(problems)))
            except (ValueError, FileNotFoundError) as ex:
                rebake_failed.append("%d(%s)" % (eid, ex))
        if hd_tex:
            tex = hd_tex
            hd_fixed += 1
        elif ints[1] in HD_RACES:
            hd_nodonor.append(eid)
        ctx.col.put("creaturedisplayinfoextra", eid,
                    dict(zip(EXTRA_COLS, ints + [tex])),
                    tier="base", zone=sfx, owner="npc_appearance")
        if not hd_tex:
            bakes[ctx.ship_asset(
                "Textures/BakedNpcTextures/CreatureDisplayExtra-%d.blp" % eid)] += 1

    # ---- overlay: correct extended_display_info_id on the shipped displays ----
    dropped = {eid for eid, _raw in badrace}
    for d, ext in updates:
        if ext in dropped:
            continue
        ctx.col.put("creaturedisplayinfo", d, {"extended_display_info_id": ext},
                    tier="overlay")

    note = ""
    if badrace:
        note = " badrace=%s" % ",".join("%d(race %d)" % t for t in sorted(badrace))
    if hd_nodonor:
        note += " hdface_nodonor=%s" % ",".join(str(e) for e in sorted(hd_nodonor))
    if stock_kept:
        note += " stock_kept=%s" % ",".join(map(str, stock_kept))
    if rebaker is not None:
        note += " rebaked=%d" % rebaked
        if rebake_partial:
            note += " rebake_partial=%s" % ",".join(rebake_partial)
        if rebake_failed:
            note += " rebake_failed=%s" % ",".join(rebake_failed)
    return ("displays_extfix=%d extra=%d warn=%d hdface=%d bakes_shipped=%d "
            "bakes_missing=%d%s" %
            (len(updates) - len(dropped), len(need_extra), warn, hd_fixed,
             bakes["shipped"], bakes["missing"], note))
