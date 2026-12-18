"""gen domain: skin_slots (ACI-564) - fill blank creature-skin slots of ported displays.

A ported CreatureDisplayInfo row copies the donor's TextureVariation[0..2] verbatim (I-246),
which is right for the DONOR's mesh. Our client may load a different mesh on the same path:
zep-hd-curated (PATCH-Q) swaps Creature/Ogre02/Ogre02.m2 for an HD model with a third skin
slot (type 13 -> texture_variation_3, the loincloth) and BatTaxi.m2 for one with three slots
where Cata's embeds its textures. The donor rows leave those blank, and a blank slot the
loaded mesh reads draws untextured WHITE (Ogre Minion 36293 / display 30492, Captured
Riding Bat 31114). memory: reference_hd_model_swap_blank_monster_skins.

Rule: an owned display gets each BLANK slot filled from the displays on the same model path
as the other (non-port) zpaks ship them (stock DBC + their dbc/ deltas, lib/skin_slots.py) -
the sibling that agrees with our filled slots (a yellow-skinned ogre takes the yellow ogres'
HighOgre_DraenorGreen2), else the most common name set. Filled names never replace a donor
value. On a mesh that does not read the slot the extra name is inert.
Audit the result against the shipped files with `zep model skin-slots --zpak <zpak>`.

Profile flag fill_skin_slots (Gilneas on; goblin off - its output must not change, and its
cases are hand rows in dbc/[F-011]_fallback_texfix.sql). Overlay wave, last zone pass, so
every base domain's display rows are collected first.
"""
import os
import sys

NAME = "skin_slots"
TABLES = ["creaturedisplayinfo"]
TIER = "overlay"

_CLI = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def _profiles():
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_profile.py")
    spec = importlib.util.spec_from_file_location("goblin_gen__profile_skin", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return list(mod.PROFILES.values())


def emit(ctx):
    if not getattr(ctx.profile, "fill_skin_slots", False):
        return "off (profile)"
    if not ctx.is_last:
        return "skipped (runs on the last zone pass)"
    if _CLI not in sys.path:
        sys.path.insert(0, _CLI)
    from pathlib import Path
    from lib.skin_slots import SLOTS, names, norm_model, shipped_siblings, sibling_fill

    # Siblings as the OTHER zpaks ship them: pristine stock leaves Ogre02/BatTaxi's extra slots
    # blank (the stock mesh never reads them); zep-hd-curated names them for its HD mesh. Every
    # port zpak is left out, so a port's own rows never feed its fill (and the goblin/Gilneas
    # order does not matter).
    ports = {p.zpak for p in _profiles()}
    sibs = shipped_siblings(Path(_CLI).parent, exclude=ports)
    stock_cmd = {int(r["id"]): norm_model(r["model_path"])
                 for r in ctx.stock_dbc_query("SELECT id, model_path FROM creaturemodeldata")}

    filled = []
    for did in sorted(ctx.col.pks("creaturedisplayinfo", owned=True)):
        row = ctx.col.get("creaturedisplayinfo", did) or {}
        if int(row.get("extended_display_info_id") or 0):
            continue
        mid = int(row.get("model_id") or 0)
        md = ctx.col.get("creaturemodeldata", mid)
        path = norm_model(md["model_path"]) if md and md.get("model_path") else stock_cmd.get(mid)
        if not path or path not in sibs:
            continue
        ours = names(row)
        new = sibling_fill(ours, sibs[path])
        cols = {SLOTS[i]: new[i] for i in range(3) if new[i] != ours[i]}
        if cols:
            ctx.col.put("creaturedisplayinfo", did, cols, tier="overlay")
            filled.append("%d:%s" % (did, "+".join(sorted(cols))))
    return "filled=%d %s" % (len(filled), " ".join(filled))
