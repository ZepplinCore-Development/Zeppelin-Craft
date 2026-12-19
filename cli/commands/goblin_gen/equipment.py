"""gen domain: equipment.

creature_equip_template (Cata, neltharion) -> AC creature_equip_template
(NPC weapons/held items) for the goblin zone NPCs. Source is entry-keyed
(entry,itemEntry1..3 -> one set); AC is (CreatureID,ID,ItemID1..3). We emit ID=1
and set creature.equipment_id=1 on the imported spawns. Per the port-or-skip
rule, any itemEntry absent from the live AC item_template is zeroed rather than
emitted as a dangling ref (invisible-weapon / possible display fault). Creatures
left with no valid item are skipped. Single combined file for both zones ->
emitted only on the "" pass.

Note: the `npc_equip_missing` fixture does not correspond to this weapon-item
set (zero overlap; it is item-recovery bookkeeping), so -- like the standalone
migrate_equipment.py -- presence is resolved against the live world item_template.
"""
import importlib.util
import os
import sys
import subprocess

NAME = "equipment"
TABLES = ["creature", "creature_equip_template"]
TIER = "overlay"

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))


def _sibling(modname):
    """Load a sibling gen module (domains are file-loaded, not a package)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), modname + ".py")
    spec = importlib.util.spec_from_file_location("goblin_gen_" + modname, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _i(v, d=0):
    try:
        return int(str(v).strip())
    except Exception:
        try:
            return int(float(str(v).strip()))
        except Exception:
            return d


# InventoryTypes AC accepts in creature_equip_template (ObjectMgr::LoadEquipmentTemplates):
# weapon, shield, ranged, 2H, main/off hand, holdable, thrown, ranged right.
HAND_INVTYPES = {13, 14, 15, 17, 21, 22, 23, 25, 26}


def _item_template_present(item_ids):
    """{entry: (name, InventoryType)} for entries in the live AC world item_template."""
    if not item_ids:
        return {}
    il = ",".join(map(str, sorted(item_ids)))
    r = subprocess.run(
        [sys.executable, "-m", "cli.zep", "world", "sql", "query",
         "SELECT entry, InventoryType, name FROM item_template WHERE entry IN (%s)" % il],
        capture_output=True, text=True, cwd=_REPO_ROOT)
    out = {}
    for line in r.stdout.splitlines():
        f = line.split("\t")
        if len(f) >= 3 and f[0].strip().isdigit():
            out[int(f[0])] = (f[2].strip(), int(f[1]))
    return out


def _stand_ins(ctx, missing):
    """{donor item: stock Monster item} by (class 2 weapon / 4 armour shield, subclass, InventoryType)."""
    if not missing:
        return {}
    # Cata keeps Item in a WDB2 (Item.db2, 48-byte header; no id index while max_id is 0).
    # Record = id, class, subclass, sound, material, display, invtype, sheath.
    import struct
    b = open(ctx.whitemane_dbc("Item.db2"), "rb").read()
    n, fc, rs = struct.unpack_from("<3I", b, 4)
    min_id, max_id = struct.unpack_from("<2I", b, 32)
    base = 48 + ((max_id - min_id + 1) * 6 if max_id else 0)
    src, disp = {}, {}
    for k in range(n):
        r = struct.unpack_from("<%dI" % fc, b, base + k * rs)
        if r[0] in missing:
            src[r[0]] = (r[1], r[2], r[6])
            disp[r[0]] = r[5]
    # First choice: a stock hand item drawing the SAME mesh as the donor item (its Cata
    # ItemDisplayInfo left model). Cata 2901 "Mining Pick" (Enslaved Villager 37694, 24575
    # Liberation Day) is a one-hand misc weapon on Axe_1H_Pick_A_01; in 3.3.5 2901 is the
    # non-equipable Basic Mining Pick, so the villagers mined bare-handed (ACI-499). Stock
    # 1910 "Monster - Item, Pick" is the same model.
    same_mesh = _same_mesh_items(ctx, disp)
    r = subprocess.run(
        [sys.executable, "-m", "cli.zep", "world", "sql", "query",
         "SELECT MIN(entry), class, subclass, InventoryType FROM item_template "
         "WHERE name LIKE 'Monster - %' AND entry < 50000 GROUP BY class, subclass, InventoryType"],
        capture_output=True, text=True, cwd=_REPO_ROOT)
    pick = {}
    for line in r.stdout.splitlines():
        f = line.split("\t")
        if len(f) == 4 and f[0].strip().isdigit():
            pick[(int(f[1]), int(f[2]), int(f[3]))] = int(f[0])
    out = {i: pick[k] for i, k in src.items() if k in pick and k[2] in HAND_INVTYPES}
    out.update(same_mesh)
    return out


def _same_mesh_items(ctx, disp):
    """{donor item: stock hand-equipable item on the same weapon model} from {donor item: Cata
    DisplayInfoID}. Prefers 'Monster - ' items, then the lowest entry."""
    if not disp:
        return {}
    recs, gs = ctx.read_wdbc(ctx.whitemane_dbc("ItemDisplayInfo.dbc"))
    norm = lambda m: (m or "").strip().lower().rsplit(".", 1)[0]
    want = {r[0]: norm(gs(r[1])) for r in recs if r[0] in set(disp.values()) and r[1]}
    models = {m for m in want.values() if m}
    if not models:
        return {}
    by_model = {}
    for row in ctx.stock_dbc_query("SELECT id, left_model FROM itemdisplayinfo WHERE left_model <> ''"):
        m = norm(row["left_model"])
        if m in models:
            by_model.setdefault(m, set()).add(int(row["id"]))
    dids = sorted({d for s in by_model.values() for d in s})
    if not dids:
        return {}
    r = subprocess.run(
        [sys.executable, "-m", "cli.zep", "world", "sql", "query",
         "SELECT entry, displayid, InventoryType, name LIKE 'Monster - %%' FROM item_template "
         "WHERE entry < 50000 AND displayid IN (%s) ORDER BY entry" % ",".join(map(str, dids))],
        capture_output=True, text=True, cwd=_REPO_ROOT)
    cand = []
    for line in r.stdout.splitlines():
        f = line.split("\t")
        if len(f) == 4 and f[0].strip().isdigit() and int(f[2]) in HAND_INVTYPES:
            cand.append((int(f[3]) != 1, int(f[0]), int(f[1])))
    out = {}
    for item, d in disp.items():
        m = want.get(d)
        hits = sorted(c for c in cand if m and c[2] in by_model.get(m, ()))
        if hits:
            out[item] = hits[0][1]
    return out


def emit(ctx):
    if not ctx.is_first:
        return "equipment: skipped (single combined file, emitted on the Lost Isles pass)"

    gob = {_i(r["id"]) for r in ctx.q(
        "SELECT DISTINCT CAST(TRIM(id) AS SIGNED) AS id FROM creature "
        "WHERE " + ctx.zone_where() +
        " AND CAST(TRIM(id) AS SIGNED) < 1000000")}  # no dev/leet NPCs (I-233)
    # Summon-only creatures have no spawn row -> invisible to the sweep (I-290).
    # 35813 Frightened Miner's source equip set is item 1910 "Monster - Item, Pick";
    # without it he mines bare-handed. Spawn-driven scoping dropped the whole set,
    # the same hole I-277 hit for creature_addon and I-288 for creature_text.
    gob |= set(_sibling("_summons").summoned_entries(ctx))
    # I-383: never re-equip a stock creature (2110 Black Rat, 4075 Rat carried donor gear).
    gob -= _sibling("creatures").stock_creature_entries(ctx)
    gset = ",".join(map(str, sorted(gob)))
    rows = [(_i(r["entry"]), _i(r["itemEntry1"]), _i(r["itemEntry2"]), _i(r["itemEntry3"]))
            for r in ctx.q("SELECT entry,itemEntry1,itemEntry2,itemEntry3 "
                           "FROM creature_equip_template WHERE CAST(TRIM(entry) AS SIGNED) IN (%s)"
                           % gset)]

    items = {v for _e, a, b, d in rows for v in (a, b, d) if v > 0}
    live = _item_template_present(items)
    # I-383: presence by id is not enough. A donor id can be a DIFFERENT 3.3.5 item
    # (61320 is Cata "Monster - Blowdart" but our "Mitts of the Error"; 64433 a Cata
    # goblin sword but here a cloak), which AC zeroes with a load error. Keep an id only
    # when it is hand-equipable here — AC's own test. (Names are no guide: AC calls the
    # same weapons "NPC Equip 27923".)
    have, collided = set(), []
    for v, (name, inv) in live.items():
        if inv in HAND_INVTYPES:
            have.add(v)
        else:
            collided.append(v)

    # I-499: a Cata-only weapon (Gilneas guards' gun 52052) used to be zeroed, leaving the
    # guard in a rifle pose with empty hands. Swap it for a stock "Monster - " item of the
    # same weapon subclass and InventoryType, read from the donor's Item.dbc. Profile opt-in
    # so the shipped goblin output is unchanged.
    stand_in = {}
    if getattr(ctx.profile, "equip_stand_ins", False):
        # collided ids too: a donor weapon whose id is a different, non-hand 3.3.5 item
        # (2901 Mining Pick vs our Basic Mining Pick) gets a stand-in, not an empty hand
        stand_in = _stand_ins(ctx, items - have)

    emit_rows = []
    for e, a, b, d in sorted(rows):
        it = [v if v in have else stand_in.get(v, 0) for v in (a, b, d)]
        if any(it):
            emit_rows.append((e, it))

    ents = [e for e, _ in emit_rows]
    # Delete over every SOURCE entry, not just the emitted ones: an entry whose items all
    # fail the check (34835's lone 64433) must lose the row a previous run shipped.
    ctx.col.delete("creature_equip_template",
                   "CreatureID IN (%s)" % ",".join(map(str, sorted({e for e, *_ in rows}))))
    for e, it in emit_rows:
        ctx.col.add("creature_equip_template", {
            "CreatureID": e, "ID": 1, "ItemID1": it[0], "ItemID2": it[1],
            "ItemID3": it[2], "VerifiedBuild": 0,
        })

    # fold creature.equipment_id onto the collected spawn rows (entry-keyed -> guid rows)
    ctx.col.patch("creature", "id", ents, {"equipment_id": 1})
    return "equipment: armed %d creatures (%d/%d source items present in item_template; stand-ins %s)%s" % (
        len(emit_rows), len(have), len(items), stand_in or "none",
        "; id collides with a non-weapon 3.3.5 item, zeroed: %s" % ",".join(
            map(str, sorted(set(collided) - set(stand_in)))) if set(collided) - set(stand_in) else "")
