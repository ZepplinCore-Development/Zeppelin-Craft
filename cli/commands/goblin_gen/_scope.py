"""Derive a port's scope fixtures from the donor (`zep goblin scope`, ACF-242).

The goblin fixtures (cli/data/goblin/fixtures) were cut by hand-run scripts that
no longer exist. This module derives the same per-zone fixtures mechanically, so a
new port (Gilneas) starts from a reproducible scope that curation then edits.

Per zone pass (suffix = ZoneCfg.sfx):
  item_scope<sfx>   creatures  entries spawned in the zone (port spawn maps, < 1000000)
                    quests     ZoneOrSort == zone, plus quests a zone creature/GO
                               starts or ends whose ZoneOrSort is not another port zone
                    quest      items those quests require / reward / hand out
                    loot       items in the zone creatures' creature_loot_template
  go_scope<sfx>     ents       GOs spawned in the zone + quest-objective GOs
                    disp       their displayIds
  go_disp_paths<sfx>           displayId -> model path, for displays stock lacks
  trainer_scope<sfx>           trainers (npcflag 0x10) + their npc_trainer spells
  vendor_scope<sfx>            vendors (npcflag 0x80) + their npc_vendor items
  missing_items<sfx>           (quest | loot items) not in stock WotLK (< 56900) that
                               the wago 4.4.2 ItemSparse carries
  vendor_new_items<sfx>        vendor items not in stock and not already missing_items
Port-wide:
  item_remap        Cata id -> own item block, STABLE: existing ids are kept, new
                    ones take the next free id (sorted), never renumbered.
  item_spell_wm     new item id -> [[spell, trigger], ...] from wago ItemEffect.

Rules
  * Never overwrites a curated fixture unless --force; the default writes only
    fixtures that do not exist yet and prints a diff summary for the others.
  * Stock = item_template entry < 56900 in acore_world (custom ranges start there,
    and raw Cata ids 60000+ collide with our F-013/F-179 blocks: I-236).
"""
import json
import os

CUSTOM_FLOOR = 56900
DEV_ENTRY_CEIL = 1000000          # Neltharion dev/leet NPCs (I-233)
NPCFLAG_TRAINER = 0x10
NPCFLAG_VENDOR = 0x80

QUEST_ITEM_COLS = (
    ["RequiredItemId%d" % i for i in range(1, 7)]
    + ["RequiredSourceItemId%d" % i for i in range(1, 5)]
    + ["RewardItemId%d" % i for i in range(1, 5)]
    + ["RewardChoiceItemId%d" % i for i in range(1, 7)]
    + ["SourceItemId"])


def _i(v, d=0):
    try:
        return int(float(str(v).strip()))
    except (TypeError, ValueError):
        return d


def _ids(rows, key):
    return {_i(r[key]) for r in rows}


def stock_quest_ids():
    """Quest ids in stock AzerothCore's base quest_template. A donor quest with a
    stock id (Gilneas 3861 "CLUCK!") keeps the stock row: never in scope."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..",
                        "Zeppelin-Core", "data", "sql", "base", "db_world", "quest_template.sql")
    import re
    with open(path, encoding="utf-8", errors="ignore") as f:
        return {int(m) for m in re.findall(r"^\((\d+),", f.read(), re.M)}


def _noise():
    """creatures.py's NOISE name filter (bunnies, triggers, stalkers): those never
    ship as templates, so they are not scope creatures either."""
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "creatures.py")
    spec = importlib.util.spec_from_file_location("goblin_gen_creatures_noise", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.NOISE, mod.noise_keep


def derive_zone(ctx, zc, all_zone_ids, stock_items, wago_items, stock_go_disp):
    """Scope fixtures for one zone pass. Returns {fixture_name: data}."""
    P = ctx.profile
    NOISE, _keep = _noise()
    NOISE_KEEP = _keep(P)
    mc = ctx.map_clause()
    z = str(zc.zone_id)
    tmpl = {_i(r["entry"]): r for r in ctx.q(
        "SELECT entry, npcflag, lootid, name FROM creature_template")}
    creatures = sorted(e for e in _ids(ctx.q(
        "SELECT DISTINCT TRIM(id) AS id FROM creature WHERE TRIM(zone)=%s" + mc, (z,)), "id")
        if e < DEV_ENTRY_CEIL and e in tmpl and e not in P.exclude_creatures
        and (e in NOISE_KEEP or not any(k in (tmpl[e]["name"] or "").lower() for k in NOISE)))
    gos = sorted(_ids(ctx.q(
        "SELECT DISTINCT TRIM(id) AS id FROM gameobject WHERE TRIM(zone)=%s" + mc, (z,)), "id"))

    # quests: zone sort, plus anything a zone NPC/GO gives or takes that belongs
    # to no other port zone (class quests carry a negative class sort).
    qt = {_i(r["Id"]): r for r in ctx.q("SELECT * FROM quest_template")}
    cset, gset = set(creatures), set(gos)
    rel = set()
    for t, s in (("creature_questrelation", cset), ("creature_involvedrelation", cset),
                 ("gameobject_questrelation", gset), ("gameobject_involvedrelation", gset)):
        rel |= {_i(r["quest"]) for r in ctx.q("SELECT id, quest FROM %s" % t) if _i(r["id"]) in s}
    quests = set()
    stock_q = stock_quest_ids()
    for qid, r in qt.items():
        if qid in stock_q:
            continue
        sort = _i(r["ZoneOrSort"])
        if sort == zc.zone_id:
            quests.add(qid)
        elif qid in rel and sort not in all_zone_ids:
            quests.add(qid)
    quests = sorted(quests)

    qitems = set()
    for qid in quests:
        r = qt[qid]
        for c in QUEST_ITEM_COLS:
            v = _i(r.get(c))
            if v > 0:
                qitems.add(v)
    # quest-objective GOs (negative RequiredNpcOrGo)
    qgos = set()
    for qid in quests:
        for i in range(1, 5):
            v = _i(qt[qid].get("RequiredNpcOrGo%d" % i))
            if v < 0:
                qgos.add(-v)

    lootids = {_i(tmpl[e]["lootid"]) for e in creatures if _i(tmpl[e]["lootid"])}
    loot = set()
    if lootids:
        for r in ctx.q("SELECT entry, item, mincountOrRef FROM creature_loot_template"):
            if _i(r["entry"]) in lootids and _i(r["mincountOrRef"]) >= 0:
                loot.add(_i(r["item"]))

    trainers = sorted(e for e in creatures if _i(tmpl[e]["npcflag"]) & NPCFLAG_TRAINER)
    tspells = sorted({_i(r["spell"]) for r in ctx.q("SELECT entry, spell FROM npc_trainer")
                      if _i(r["entry"]) in set(trainers)})
    vendors = sorted(e for e in creatures if _i(tmpl[e]["npcflag"]) & NPCFLAG_VENDOR)
    vitems = sorted({_i(r["item"]) for r in ctx.q("SELECT entry, item FROM npc_vendor")
                     if _i(r["entry"]) in set(vendors) and _i(r["item"]) > 0})

    gt = {_i(r["entry"]): r for r in ctx.q("SELECT entry, displayId FROM gameobject_template")}
    go_ents = sorted(e for e in (set(gos) | qgos) if e in gt)
    disp = sorted({_i(gt[e]["displayId"]) for e in go_ents if _i(gt[e]["displayId"])})
    disp_paths = {}
    need = [d for d in disp if d not in stock_go_disp]
    if need:
        recs, gs = ctx.read_wdbc(ctx.whitemane_dbc("GameObjectDisplayInfo.dbc"))
        by_id = {r[0]: gs(r[1]) for r in recs}
        disp_paths = {str(d): by_id[d] for d in need if d in by_id}

    def new(items):
        return {i for i in items if i not in stock_items}

    missing = sorted((new(qitems) | new(loot)) & wago_items)
    vnew = sorted((new(vitems) & wago_items) - set(missing))
    sfx = zc.sfx
    return {
        "item_scope" + sfx: {"quest": sorted(qitems), "loot": sorted(loot),
                             "quests": quests, "creatures": creatures},
        "go_scope" + sfx: {"ents": go_ents, "disp": disp},
        "go_disp_paths" + sfx: disp_paths,
        "trainer_scope" + sfx: {"trainers": trainers, "spells": tspells},
        "vendor_scope" + sfx: {"vendors": vendors, "items": vitems},
        "missing_items" + sfx: missing,
        "vendor_new_items" + sfx: vnew,
    }


def derive(ctx_factory, profile, world_query):
    """All fixtures for a port. ctx_factory(sfx) -> _GenCtx; world_query(sql) -> rows."""
    stock_items = {_i(r["entry"]) for r in world_query(
        "SELECT entry FROM item_template WHERE entry < %d" % CUSTOM_FLOOR)}
    first = ctx_factory(profile.zones[0].sfx)
    try:
        wago = first.wago("itemsparse_442")
        wago_items = {_i(r["ID"]) for r in wago}
        stock_go_disp = {_i(r["id"]) for r in first.stock_dbc_query(
            "SELECT id FROM gameobjectdisplayinfo")}
        effects = first.wago("itemeffect_442")
    finally:
        first.close()

    out = {}
    zone_ids = set(profile.zone_ids)
    seen = set()          # new items an earlier zone pass already owns
    for zc in profile.zones:
        ctx = ctx_factory(zc.sfx)
        try:
            z = derive_zone(ctx, zc, zone_ids, stock_items, wago_items, stock_go_disp)
        finally:
            ctx.close()
        mi, vn = "missing_items" + zc.sfx, "vendor_new_items" + zc.sfx
        z[mi] = [i for i in z[mi] if i not in seen]
        z[vn] = [i for i in z[vn] if i not in seen and i not in z[mi]]
        seen |= set(z[mi]) | set(z[vn])
        out.update(z)
    return out, effects


def earlier_port_items(profile, profiles_mod):
    """Cata id -> item id already created by ports ranking before `profile`
    (PORT_ORDER). A later port reuses those ids instead of minting duplicates."""
    owned = {}
    for p in profiles_mod.PORT_ORDER:
        if p.key == profile.key:
            break
        path = os.path.join(p.fixtures_dir, "item_remap.json")
        if os.path.exists(path):
            for k, v in json.load(open(path)).items():
                owned.setdefault(int(k), int(v))
    return owned


def stable_remap(existing, catas, lo, hi):
    """Keep every existing Cata->id pair; give new Cata ids the next free ids."""
    remap = {int(k): int(v) for k, v in (existing or {}).items()}
    used = set(remap.values())
    nxt = lo
    for c in sorted(set(catas) - set(remap)):
        while nxt in used:
            nxt += 1
        if nxt > hi:
            raise RuntimeError("item block %d-%d exhausted" % (lo, hi))
        remap[c] = nxt
        used.add(nxt)
    return {str(k): remap[k] for k in sorted(remap)}


def item_spells(effects, remap):
    """newid -> [[spell, trigger], ...] from wago ItemEffect (ParentItemID, SpellID,
    TriggerType, LegacySlotIndex order)."""
    by_item = {}
    for r in effects:
        cata = _i(r.get("ParentItemID"))
        sp = _i(r.get("SpellID"))
        if cata and sp and str(cata) in remap:
            by_item.setdefault(cata, []).append(
                (_i(r.get("LegacySlotIndex")), sp, _i(r.get("TriggerType"))))
    return {str(remap[str(c)]): [[sp, tr] for _s, sp, tr in sorted(v)]
            for c, v in sorted(by_item.items())}


def write_fixtures(fixtures_dir, data, force=False):
    """Write fixtures; existing ones only with force. Returns (written, kept)."""
    os.makedirs(fixtures_dir, exist_ok=True)
    written, kept = [], []
    for name, val in sorted(data.items()):
        path = os.path.join(fixtures_dir, name + ".json")
        if os.path.exists(path) and not force:
            kept.append(name)
            continue
        with open(path, "w") as f:
            json.dump(val, f, indent=1)
            f.write("\n")
        written.append(name)
    return written, kept
