"""gen domain: creature loot (direct drops).

Port of Scripts/Goblin Zone Port/migrate_loot.py. Translates the Neltharion
creature_loot_template (Cata combined-column schema: mincountOrRef /
ChanceOrQuestChance) -> AC creature_loot_template, remapping custom items to
F-011's 84300+ block via the item_remap fixture, and sets creature_template.lootid
for the zone's creatures. Shared reference rows (mincountOrRef < 0) are deferred.

Per-zone (SFX): emits zz_[AUTO,F-011]<sfx>_loot_creatures.sql.

Includes the conflict guard from migrate_quests.py: a loot item-ref may point only
at a real stock WotLK item (< CUSTOM_FLOOR) or an item in F-011's own 84300-84799
block. An out-of-block ref means the remap left a raw Cata id that lands in another
feature's reserved range (item dropped by a creature but MISSING from the Neltharion
source; see I-236). WARN (do not abort) so the rows still emit for an override.
"""
import os
import csv as _csv

NAME = "loot"
TABLES = ["creature_template", "creature_loot_template"]
TIER = "overlay"

RESV_CSV = "/workspace/project/Zeppelin-Craft/Scripts/Item Scripts/Item Reservations.csv"
# Own item block = ctx.profile.item_lo..item_hi (goblin 84300-84799).
CUSTOM_FLOOR = 56900   # first custom-reservation id; stock WotLK item ids are below this
NOISE = ('bunny', 'invisible stalker', 'generateur', 'elm general', 'wondi', 'purpose bunny')


def _load_reservations():
    rows = []
    try:
        with open(RESV_CSV, encoding="utf-8-sig") as fh:
            for r in _csv.DictReader(fh):
                try:
                    rows.append((int(r["Start Range"]), int(r["End Range"]), r["Items"]))
                except (ValueError, KeyError):
                    pass
    except FileNotFoundError:
        pass
    return rows


def _sibling(modname):
    """Load a sibling gen-domain module (domains are file-loaded, not a package)."""
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), modname + ".py")
    spec = importlib.util.spec_from_file_location("goblin_gen_" + modname, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _esc(v):
    if isinstance(v, float):
        return ("%.4f" % v).rstrip("0").rstrip(".") or "0"
    return str(v)


def _quest_source_items(ctx, remap):
    """Items an in-scope quest lists as a source item (Cata RequiredSourceItemId1-4 ->
    AC ItemDrop1-4), post-remap.

    ACI-499: the donor drops some of these at a positive chance (Slaver's Key 49881 ->
    85115 from Forsaken Slavedriver 37701 at 90%), so they kept dropping after the quest
    was done and piled up. With QuestRequired 1, AC's HasQuestForItem drops a source item
    only while the quest is in the log and the player holds fewer than ItemDropQuantity
    (or MaxCount); turn-in then removes them. Cached on the collector for both zone passes.
    """
    cached = getattr(ctx.col, "_loot_quest_source_items", None)
    if cached is not None:
        return cached
    qids = set()
    for z in ctx.profile.zones:
        try:
            qids |= {int(q) for q in ctx.fixture("item_scope" + z.sfx)["quests"]}
        except (FileNotFoundError, KeyError):
            pass
    out = set()
    if qids:
        cols = ",".join("RequiredSourceItemId%d" % i for i in range(1, 5))
        for r in ctx.q("SELECT %s FROM quest_template WHERE TRIM(Id) IN (%s)"
                       % (cols, ",".join(str(q) for q in sorted(qids)))):
            for v in r.values():
                try:
                    v = int(v or 0)
                except (TypeError, ValueError):
                    continue
                if v > 0:
                    out.add(remap.get(v, v))
    ctx.col._loot_quest_source_items = out
    return out


def emit(ctx):
    sfx = ctx.sfx
    zone = str(ctx.zcfg.zone_id)
    F011_LO, F011_HI = ctx.profile.item_lo, ctx.profile.item_hi
    remap = {int(k): v for k, v in ctx.fixture("item_remap").items()}
    resv = _load_reservations()

    def owner(i):
        return next((nm for lo, hi, nm in resv if lo <= i <= hi), "UNRESERVED gap")

    tmpl = {int(r['entry']): r for r in ctx.q("SELECT entry,name,lootid,type,minlevel,maxlevel FROM creature_template")}
    spawned = [int(r['id']) for r in
               ctx.q("SELECT DISTINCT TRIM(id) AS id FROM creature WHERE TRIM(zone)=%s" + ctx.map_clause() +
                     " AND CAST(TRIM(id) AS SIGNED) < 1000000", (zone,))]  # no dev/leet NPCs (I-233)
    li = [e for e in spawned if e in tmpl
          and not any(k in (tmpl[e]['name'] or '').lower() for k in NOISE)]

    # ACF-242: SmartAI-only summons a later port names in its `sai_summons` fixture drop their loot
    # too (Lucius the Cruel 36461 carries Chance the Cat for 14401, I-499). Emitted once, on the
    # first zone pass, like their templates in creatures.py.
    if ctx.is_first and getattr(getattr(ctx, "profile", None), "key", "goblin") != "goblin":
        try:
            fx = ctx.fixture("sai_summons")
        except FileNotFoundError:
            fx = {}
        # ACI-499: plus whatever the SmartAI summon closure took in (profile sai_summon_closure).
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "goblin_gen__summons", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_summons.py"))
        _sm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_sm)
        fx = set(int(e) for e in fx) | set(_sm.closure(ctx)["cre"])
        li += [int(e) for e in sorted(fx) if int(e) in tmpl and int(e) not in li]

    # ACI-538: two kinds of creature never take donor loot.
    #  - STOCK entries (I-383 rule, as in creatures/addon/equipment): they keep their stock
    #    template world-wide. The donor's Deer 883 (lootid 883: a sniffed 2x Mageroyal row +
    #    the topup's Grey 1-5) had turned all 237 stock deer into grey droppers.
    #  - Critters (type 8): no loot at all. ACF-174 makes the hide-bearing ones skinnable
    #    (skinloot 299, applied by zep-professions), which needs lootid 0 so the corpse is
    #    skinnable at death. Real beasts (type 1: Fox, Brown Stag) keep loot + topup.
    _cr = _sibling("creatures")
    stock = _cr.stock_creature_entries(ctx)
    li = [e for e in li if e not in stock and int(tmpl[e]['type'] or 0) != 8]

    # collect distinct lootids used by the zone's creatures
    lootids = {}
    for e in li:
        lid = int(tmpl[e]['lootid'] or 0)
        if lid:
            lootids[e] = lid

    src_items = _quest_source_items(ctx, remap)

    loot_rows = []
    entries = set()
    ref_skipped = 0
    src_fixed = 0
    conflicts = []
    for e, lid in lootids.items():
        for r in ctx.q("SELECT * FROM creature_loot_template WHERE TRIM(entry)=%s", (str(lid),)):
            mcr = int(r['mincountOrRef'] or 0)
            if mcr < 0:
                ref_skipped += 1
                continue   # shared reference row: defer
            item = int(r['item'] or 0)
            if item <= 0:
                continue
            newitem = remap.get(item, item)   # custom -> 84300+, stock unchanged
            if newitem >= CUSTOM_FLOOR and not (F011_LO <= newitem <= F011_HI) \
                    and not any(lo <= newitem <= hi for lo, hi in ctx.earlier_item_blocks):
                conflicts.append((lid, item, newitem, owner(newitem)))
            chance = float(r['ChanceOrQuestChance'] or 0)
            quest = 1 if chance < 0 else 0
            if not quest and newitem in src_items:
                quest = 1          # quest source item: drop only while the quest wants it
                src_fixed += 1
            ch = abs(chance)
            mn = max(mcr, 1)
            mx = max(int(r['maxcount'] or 1), mn)
            loot_rows.append((lid, newitem, 0, ch, quest, int(r['lootmode'] or 1),
                              int(r['groupid'] or 0), mn, mx, tmpl[e]['name']))
            entries.add(lid)

    # I-499 (profile loot_topup): the donor's loot is the sniffed direct drops only - its shared
    # reference rows (greys, world drops) are deferred above and Cata worgen cannot be skinned,
    # so Gilneas mobs dropped almost nothing. Add the stock WotLK pattern: a grey/world-drop
    # reference by level (20000 "Grey 1-5"; 1000100+level "World Loot Level N" from 6), and cloth
    # on humanoids. No money: F-073 bans sub-1g drops (creatures.py zeroes mingold/maxgold).
    topped = 0
    if getattr(ctx.profile, "loot_topup", False):
        have = {(r[0], r[1]) for r in loot_rows}
        stats = {}
        for e, lid in sorted(lootids.items()):
            if lid in entries and lid not in stats:
                stats[lid] = (int(tmpl[e]['type'] or 0), int(tmpl[e]['maxlevel'] or 1), tmpl[e]['name'])
        for lid, (ctype, lvl, nm) in sorted(stats.items()):
            if lvl <= 5:
                loot_rows.append((lid, 0, 20000, 30.0, 0, 1, 1, 1, 1, "%s - Grey 1-5" % nm))
            elif lvl <= 80:
                loot_rows.append((lid, 0, 1000100 + lvl, 0.0, 0, 1, 5, 1, 1, "%s - World Loot Level %d" % (nm, lvl)))
            if ctype == 7:
                cloth = 2589 if lvl <= 20 else 2592   # Linen / Wool
                loot_rows = [r for r in loot_rows if (r[0], r[1]) != (lid, cloth)]
                loot_rows.append((lid, cloth, 0, 30.0, 0, 1, 0, 1, 2, "%s - cloth" % nm))
            topped += 1

    # conflict guard: warn (do not abort) if any loot item-ref lands outside stock or F-011's block
    if conflicts:
        print("\n!!! WARNING: %d loot item-ref(s) point into reserved space F-011 does not own:"
              % len(conflicts))
        for lid, raw, v, own in sorted(set(conflicts)):
            print("    loot table %-6d item %-7d -> owned by [%s]" % (lid, v, own))
        print("    Fix at source (add to missing-items so it is ported) OR add a zz_[I-xxx]_*.sql override.")

    # fold creature_template.lootid into the collector (final state on the INSERT)
    for e, lid in sorted(lootids.items()):
        if lid in entries:
            ctx.col.put("creature_template", e, {"lootid": lid}, tier="overlay")

    ids = ",".join(str(x) for x in sorted(entries))
    ctx.col.delete("creature_loot_template", "Entry IN (%s)" % ids)
    for (ent, it, ref, ch, q, lm, gid, mn, mx, nm) in loot_rows:
        ctx.col.add("creature_loot_template", {
            "Entry": ent, "Item": it, "Reference": ref, "Chance": ch,
            "QuestRequired": q, "LootMode": lm, "GroupId": gid,
            "MinCount": mn, "MaxCount": mx, "Comment": (nm or '')[:40],
        })
    custom = sum(1 for r in loot_rows if r[1] >= F011_LO)
    return ("loot_tables=%d rows=%d deferred_refs=%d custom_items=%d conflicts=%d topped_up=%d"
            " source_item_quest_req=%d"
            % (len(entries), len(loot_rows), ref_skipped, custom, len(set(conflicts)), topped,
               src_fixed))
