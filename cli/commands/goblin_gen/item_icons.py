"""gen domain: item_icons — sole authority for every custom item's displayid.

Two responsibilities, resolved in one pass on the Lost Isles pass (covers the full
cross-zone remap):

1. WORN ARMOR (I-267). For each equippable armor piece, port the item's *real*
   Cataclysm ItemDisplayInfo row — geosets + the eight body texture components —
   from the Whitemane client, mint a full display row (201000+, deduped by identical
   appearance), ship the referenced TextureComponents BLPs into the zpak (they pack
   into PATCH-Z), and point item_template.displayid there. This is what makes the
   equipped item actually render on the character; without it the display row carries
   only an icon and the goblin equips into nothing (underwear bug). Body-armor texture
   components are sex-specific but race-agnostic (`_M`/`_F`/`_U`), so they wear on the
   goblin model exactly as on any standard character. Armor whose display row carries
   an attachment model (helm/shoulder M2) or references a texture component we cannot
   source falls through to the icon path below — M2s are NOT format-stable and stay a
   curated retroport step.

2. EVERYTHING ELSE (icons). Resolve the client inventory icon (Item.db2 DisplayInfoID
   -> ItemDisplayInfo InventoryIcon), then:
     * if a STOCK 3.3.5a ItemDisplayInfo row (id < 200000) already uses that icon,
       point the item at it -- reuses the real display (icon AND, for non-worn items,
       whatever model it carries);
     * otherwise mint an icon-only row (200100+, icon_1 = the Cata icon basename) and
       point the item there. Items sharing an icon share one row.

Resolution is deterministic: the stock lookup excludes our own 200100+/201000+ rows,
so it does not depend on whether a prior gen's custom rows are applied. Owns both sides:
  * DBC  (tier=base):    itemdisplayinfo 200100+ (icon) and 201000+ (worn) rows.
  * world (tier=overlay): item_template.displayid.
"""
import os
import importlib.util

_spec = importlib.util.spec_from_file_location(
    "goblin_gen__itemdb", os.path.join(os.path.dirname(__file__), "_itemdb.py"))
_idb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_idb)

NAME = "item_icons"
TABLES = ["item_template", "itemdisplayinfo"]
TIER = "overlay"
# ItemDisplayInfo blocks = ctx.profile.idi_icon_base (icon-only rows) and
# idi_worn_base (worn rows: geosets + texture components); goblin 200100 / 201000.

# ItemDisplayInfo column order (3.3.5a and 4.3.4 share this string layout) and which
# field indices are string offsets (resolved via get_string) when read from a WDBC.
_IDI_COLS = ["id", "left_model", "right_model", "left_model_texture", "right_model_texture",
             "icon_1", "icon_2", "geoset_group_1", "geoset_group_2", "geoset_group_3", "flags",
             "spell_visual_id", "group_sound_index", "helmet_geoset_male", "helmet_geoset_female",
             "upper_arm_texture", "lower_arm_texture", "hands_texture", "upper_torso_texture",
             "lower_torso_texture", "upper_leg_texture", "lower_leg_texture", "foot_texture",
             "item_visual", "particle_colour_id"]
_IDI_STRF = {1, 2, 3, 4, 5, 6, 15, 16, 17, 18, 19, 20, 21, 22}
_TEX_FIELDS = ["upper_arm_texture", "lower_arm_texture", "hands_texture", "upper_torso_texture",
               "lower_torso_texture", "upper_leg_texture", "lower_leg_texture", "foot_texture"]
# Armor slots whose worn appearance is driven by body texture components + geosets.
# Head(1)/shoulder(3) are included but self-guard: if their display row carries an
# attachment M2 (left/right_model) we fall through to the icon path (no M2 retroport).
# Tabard (19) wears through the torso texture components like a chest piece. A cloak
# (16) carries no body components: its texture is the ItemDisplayInfo model texture
# (left_model_texture -> Item\\ObjectComponents\\Cape\\<name>.blp), handled below (F-011A).
_WORN_SLOTS = {1, 3, 5, 6, 7, 8, 9, 10, 16, 19, 20}
_INV_CLOAK = 16
_ARMOR_CLASS = 4
_WEAPON_CLASS = 2
_MODEL_KEYS = ("left_model", "left_model_texture", "right_model", "right_model_texture")
# InventoryType values drawn as a held model: 1H 13, shield 14, ranged 15, 2H 17, MH 21,
# OH 22, held-in-off-hand 23, thrown 25, ranged-right 26.
_HELD_SLOTS = {13, 14, 15, 17, 21, 22, 23, 25, 26}


def _stock_weapon_displays(ctx):
    """(models+textures lowercased) -> lowest stock ItemDisplayInfo id carrying them."""
    idx = getattr(ctx, "_stock_weapon_disp", None)
    if idx is None:
        idx = {}
        for r in ctx.stock_dbc_query("SELECT id, left_model, left_model_texture, right_model, "
                                     "right_model_texture FROM itemdisplayinfo WHERE id < 200000 "
                                     "AND left_model <> '' ORDER BY id"):
            idx.setdefault(tuple((r[k] or "").strip().lower() for k in _MODEL_KEYS), r["id"])
        ctx._stock_weapon_disp = idx
    return idx


def _stock_file(ctx, rel):
    files = getattr(ctx, "_stock_files", None)
    if files is None:
        here = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        p = os.path.join(here, "lib", "resource_parser", "data", "wotlk_335a_merged.txt")
        files = {l.strip().upper().replace("/", "\\") for l in open(p, errors="ignore")}
        ctx._stock_files = files
    return rel.upper().replace("/", "\\") in files


def _model_dir(ctx, m):
    """(folder, is_stock) for model stem `m`: 'Weapon' / 'Shield' under
    Item\\ObjectComponents, stock first, then the Whitemane extract (Cata-only).
    (None, False) when neither carries it."""
    stem = m.rsplit(".", 1)[0]
    for sub in ("Weapon", "Shield"):
        if _stock_file(ctx, "ITEM\\OBJECTCOMPONENTS\\%s\\%s.m2" % (sub, stem)):
            return sub, True
    for sub in ("Weapon", "Shield"):
        if ctx.whitemane_file("Item/ObjectComponents/%s/%s.m2" % (sub, stem)):
            return sub, False
    return None, False


def _weapon_display(ctx, wr, icon, worn_ids):
    """A weapon's Cata display -> a 3.3.5 display drawing the same model: a stock row
    with the same model+texture strings, else a full copy of the Cata row (keeps its
    spell_visual_id: wand bolts, enchant glows) when every model/texture is stock.
    0 = no match (caller falls back to the icon path)."""
    key = tuple((wr[k] or "").strip().lower() for k in _MODEL_KEYS)
    if not key[0]:
        return 0
    did = _stock_weapon_displays(ctx).get(key)
    if did:
        return did
    for m, t in ((key[0], key[1]), (key[2], key[3])):
        if not m:
            continue
        for sub in ("Weapon", "Shield"):
            base = "ITEM\\OBJECTCOMPONENTS\\%s\\" % sub
            if _stock_file(ctx, base + m.rsplit(".", 1)[0] + ".m2"):
                break
        else:
            return 0
        if t and not _stock_file(ctx, base + t + ".blp"):
            return 0
    row = _worn_row(wr, icon)
    k = tuple(str(row[c]) for c in _IDI_COLS if c != "id")
    if k not in worn_ids:
        worn_ids[k] = (ctx.profile.idi_worn_base + len(worn_ids), row)
    return worn_ids[k][0]


def _ported_row(ctx, wr, icon):
    """ACI-499: full display row for a held item whose Cata model (or texture) is not in
    the stock client — the model is retroported into the zpak (ctx.ship_model), its
    texture shipped (ship_asset). None when the Cata row has no model or a file cannot
    be sourced. Without this the item sat on an icon-only row and the client drew the
    empty model name as the blue missing-model cube (24593 rewards; goblin 84347/84486
    Broken Plunger / First Bank Knocker, 84439 Light Throwing Tusk)."""
    if not wr or not (wr["left_model"] or "").strip():
        return None
    for mk, tk in (("left_model", "left_model_texture"), ("right_model", "right_model_texture")):
        m, t = (wr[mk] or "").strip(), (wr[tk] or "").strip()
        if not m:
            continue
        sub, stock = _model_dir(ctx, m)
        if sub is None:
            return None
        if not stock:
            st = ctx.ship_model("Item/ObjectComponents/%s/%s.m2" % (sub, m.rsplit(".", 1)[0]))
            if st not in ("shipped", "present"):
                return None
        if t and not ctx.client_has("Item/ObjectComponents/%s/%s.blp" % (sub, t)):
            if ctx.ship_asset("Item/ObjectComponents/%s/%s.blp" % (sub, t)) == "missing":
                return None
    return _worn_row(wr, icon)


def _load_full_idi(ctx):
    """did -> full ItemDisplayInfo column dict, read from the Whitemane client DBC."""
    recs, gs = ctx.read_wdbc(ctx.whitemane_dbc("ItemDisplayInfo.dbc"))
    return {r[0]: {c: (gs(r[i]) if i in _IDI_STRF else r[i])
                   for i, c in enumerate(_IDI_COLS)}
            for r in recs}


def _texcomp_index(ctx):
    """Lowercased component stem -> list of extract-relative BLP paths, for
    Item\\TextureComponents. A file `<stem>_<sex>.blp` is keyed by `<stem>`, so an
    ItemDisplayInfo texture field maps straight to every sex/unisex variant to ship.
    Cached on ctx so both zone passes share one walk."""
    idx = getattr(ctx, "_texcomp_idx", None)
    if idx is not None:
        return idx
    root = os.path.dirname(os.path.dirname(ctx.whitemane_dbc("ItemDisplayInfo.dbc")))
    idx = {}
    for dp, _dn, fns in os.walk(root):
        if "texturecomponents" not in dp.lower():
            continue
        for fn in fns:
            if not fn.lower().endswith(".blp"):
                continue
            stem = fn[:-4].rsplit("_", 1)[0].lower()   # drop ext, then trailing _sex
            idx.setdefault(stem, []).append(
                os.path.relpath(os.path.join(dp, fn), root))
    ctx._texcomp_idx = idx
    return idx


def _cape_index(ctx):
    """Lowercased cape texture name -> extract-relative BLP path, for
    Item\\ObjectComponents\\Cape (cloak textures carry no sex suffix)."""
    idx = getattr(ctx, "_cape_idx", None)
    if idx is not None:
        return idx
    root = os.path.dirname(os.path.dirname(ctx.whitemane_dbc("ItemDisplayInfo.dbc")))
    idx = {}
    for dp, _dn, fns in os.walk(root):
        low = dp.lower().replace("\\", "/")
        if "objectcomponents/cape" not in low:
            continue
        for fn in fns:
            if fn.lower().endswith(".blp"):
                idx.setdefault(fn[:-4].lower(), os.path.relpath(os.path.join(dp, fn), root))
    ctx._cape_idx = idx
    return idx


def _fit_texture_components(ctx):
    """Shrink every oversize BLP under this zpak's Item\\TextureComponents to the
    WotLK region size by dropping its top mips (I-486). Cata ships most newer
    components at 2x; the 3.3.5a compositor draws nothing for such a region, so the
    worn item is invisible. Idempotent: covers files shipped by earlier runs too.
    Returns the number of files rewritten.

    Once the zpak's higher-res plan is applied (`zep goblin hd-ship --apply`, ACI-598)
    nothing is cut: the planned files are put back instead."""
    import sys
    cli_dir = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    if cli_dir not in sys.path:
        sys.path.insert(0, cli_dir)
    from lib import hd_item_ship
    if hd_item_ship.applied(ctx.zpak_dir):
        return hd_item_ship.apply(ctx.zpak_dir)[0]
    from lib.blp_ops import WOTLK_COMPONENT_SIZE, drop_top_mips
    root = os.path.join(ctx.zpak_dir, "mpq", "source-assets")
    fixed = 0
    for dp, _dn, fns in os.walk(root):
        parts = dp.replace("\\", "/").lower().split("/")
        if "texturecomponents" not in parts:
            continue
        size = WOTLK_COMPONENT_SIZE.get(parts[-1])
        if not size:
            continue
        for fn in fns:
            if not fn.lower().endswith(".blp"):
                continue
            p = os.path.join(dp, fn)
            data = open(p, "rb").read()
            out = drop_top_mips(data, *size)
            if out is not None:
                open(p, "wb").write(out)
                fixed += 1
    return fixed


def _stock_icons(ctx):
    """Lowercased icon basenames the stock 3.3.5a client carries: every icon a stock
    ItemDisplayInfo or SpellIcon row names (pristine original_dbc, deterministic)."""
    icons = getattr(ctx, "_stock_icon_set", None)
    if icons is not None:
        return icons
    icons = {(r["icon_1"] or "").strip().lower()
             for r in ctx.stock_dbc_query("SELECT DISTINCT icon_1 FROM itemdisplayinfo")}
    for r in ctx.stock_dbc_query("SELECT name FROM spellicon"):
        icons.add((r["name"] or "").replace("\\", "/").rsplit("/", 1)[-1].strip().lower())
    icons.discard("")
    ctx._stock_icon_set = icons
    return icons


def _ship_icon(ctx, nm, shipped):
    """Ship Interface\\Icons\\<nm>.blp from Whitemane when the icon is Cata-only.
    Without it the item draws a black icon (F-011A: Bilgewater Cartel Tabard). The
    first 53 Cata icons were shipped by the retired build_icons.py; this keeps every
    newer one shipping from gen."""
    if not nm or nm.strip().lower() in _stock_icons(ctx):
        return
    rel = "Interface/Icons/%s.blp" % nm.strip()
    if rel.lower() not in shipped:
        ctx.ship_asset(rel)
        shipped.add(rel.lower())


def _worn_row(wr, icon):
    """Full itemdisplayinfo column dict for a ported worn-armor display (id filled by
    caller). String fields stay strings, numeric fields stay ints; icon overridden with
    our resolved 3.3.5a icon basename."""
    row = {}
    for i, c in enumerate(_IDI_COLS):
        if c == "id":
            continue
        v = wr[c]
        row[c] = (str(v) if i in _IDI_STRF else int(v))
    row["icon_1"] = icon or ""
    row["icon_2"] = ""
    return row


def emit(ctx):
    if not ctx.is_first:
        return "skipped (full remap covered on Lost Isles pass)"
    wm = _idb.WhitemaneItems(ctx)
    remap = _idb.full_remap(ctx)                      # cata -> newid (all zones)
    full_idi = _load_full_idi(ctx)
    texidx = _texcomp_index(ctx)
    capeidx = _cape_index(ctx)

    icon_ids = {}                                    # icon basename -> minted 200100+ id
    worn_ids = {}                                    # appearance tuple -> (201000+ id, row)
    full_rows = {}                                   # minted icon id -> full row (held item, ACI-499)
    late = {}                                        # appearance tuple -> row: same icon, other model
    late_items = []                                  # (newid, appearance tuple), numbered after the loop
    shipped = set()
    # item_overrides fixture: a forced displayid replaces whatever the paths below pick
    # for that item. The display rows are still minted as before, so no id moves.
    forced = {n: c["displayid"] for n, c in _idb.item_overrides(ctx).items() if "displayid" in c}
    stock = minted = noicon = worn = worn_skip = weapon = ported = 0

    for cata, newid in sorted(remap.items(), key=lambda kv: kv[1]):
        meta = wm.meta(cata)
        cls = int(meta.get("ClassID", -1)) if meta else -1
        inv = int(meta.get("InventoryType", 0)) if meta else 0
        did_cata = int(meta.get("DisplayInfoID", 0)) if meta else 0
        nm = wm.icon_name(cata)
        _ship_icon(ctx, nm, shipped)

        # ---- worn-armor branch: port the real Cata display + ship its textures ----
        if cls == _ARMOR_CLASS and inv in _WORN_SLOTS:
            wr = full_idi.get(did_cata)
            if wr and not (wr["left_model"] or "").strip() and not (wr["right_model"] or "").strip():
                ship, ok, any_tex = [], True, False
                for f in _TEX_FIELDS:
                    v = (wr[f] or "").strip()
                    if not v:
                        continue
                    variants = texidx.get(v.lower())
                    if not variants:
                        ok = False
                        break
                    any_tex = True
                    ship.extend(variants)
                cape = (wr["left_model_texture"] or "").strip() if inv == _INV_CLOAK else ""
                if ok and cape:
                    rel = capeidx.get(cape.lower())
                    if rel:
                        ship.append(rel)
                        any_tex = True
                    else:
                        ok = False
                if ok and any_tex:
                    row = _worn_row(wr, nm)
                    key = tuple(str(row[c]) for c in _IDI_COLS if c != "id")
                    if key not in worn_ids:
                        worn_ids[key] = (ctx.profile.idi_worn_base + len(worn_ids), row)
                    wid = worn_ids[key][0]
                    for rel in ship:
                        if rel not in shipped:
                            ctx.ship_asset(rel)
                            shipped.add(rel)
                    ctx.col.put("item_template", newid, {"displayid": forced.get(newid, wid)}, tier="overlay")
                    worn += 1
                    continue
                worn_skip += 1                       # unshippable/model-bearing -> icon path

        # ---- weapon model match (profile opt-in): the Cata display's own model ----
        if cls == _WEAPON_CLASS and getattr(ctx.profile, "weapon_model_match", False):
            wr = full_idi.get(did_cata)
            wid = _weapon_display(ctx, wr, nm, worn_ids) if wr else 0
            if wid:
                ctx.col.put("item_template", newid, {"displayid": forced.get(newid, wid)}, tier="overlay")
                weapon += 1
                continue

        # ---- icon path (non-worn items, and worn fallbacks) ----
        if not nm:
            noicon += 1
            if newid in forced:
                ctx.col.put("item_template", newid, {"displayid": forced[newid]}, tier="overlay")
            continue                                 # no client icon -> leave base displayid (0)
        did = wm.resolve_displayid(cata)             # stock (id < 200000) display sharing this icon, or 0
        if did:
            stock += 1
        else:
            k = nm.strip().lower()
            if k not in icon_ids:
                icon_ids[k] = (ctx.profile.idi_icon_base + len(icon_ids), nm)
            did = icon_ids[k][0]
            minted += 1
            # A held item (weapon, shield, off-hand) must not sit on an icon-only row: the
            # client draws the empty model name as the blue missing-model cube (ACI-499).
            # The minted row itself becomes the full (ported-model) row, so the id the
            # item already carries never changes.
            if inv in _HELD_SLOTS and cls in (_WEAPON_CLASS, _ARMOR_CLASS):
                row = _ported_row(ctx, full_idi.get(did_cata), nm)
                if row is not None:
                    have = full_rows.get(did)
                    ported += 1
                    if have is not None and have != row:   # same icon, other row: own id, later
                        key = tuple(str(row[c]) for c in _IDI_COLS if c != "id")
                        late.setdefault(key, row)
                        late_items.append((newid, key))
                        continue
                    full_rows[did] = row
        ctx.col.put("item_template", newid, {"displayid": forced.get(newid, did)}, tier="overlay")

    # Numbered after every other worn row so no existing display id moves.
    late_ids = {}
    for key, row in late.items():
        if key not in worn_ids:
            worn_ids[key] = (ctx.profile.idi_worn_base + len(worn_ids), row)
        late_ids[key] = worn_ids[key][0]
    for newid, key in late_items:
        ctx.col.put("item_template", newid, {"displayid": forced.get(newid, late_ids[key])}, tier="overlay")

    for did, nm in sorted(icon_ids.values()):
        row = dict({"id": did}, **full_rows[did]) if did in full_rows else \
            {"id": did, "icon_1": nm, "icon_2": ""}
        ctx.col.put("itemdisplayinfo", did, row, tier="base", owner="item_icons")
    for wid, row in sorted(worn_ids.values()):
        ctx.col.put("itemdisplayinfo", wid, dict({"id": wid}, **row),
                    tier="base", owner="item_icons")

    fitted = _fit_texture_components(ctx)
    return ("displayid: worn=%d (rows=%d, blps=%d) stock=%d icon=%d (rows=%d) "
            "no-icon=%d worn-fallback=%d components-fitted=%d weapon-model=%d "
            "ported-model-rows=%d" % (
                worn, len(worn_ids), len(shipped), stock, minted, len(icon_ids),
                noicon, worn_skip, fitted, weapon, ported))
