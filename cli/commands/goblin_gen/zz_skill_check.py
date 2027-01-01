"""gen domain: skill_check — weapon/armor the start race cannot use at creation (audit only).

Writes nothing. Runs last (file name sorts after every domain, overlay wave, last zone
pass) and reads the collected item_template, quest_template, creature_loot_template,
gameobject_loot_template and npc_vendor rows.

Why: starting weapon/armor skills are kept narrow on purpose (ACF-022: weapon-master
visits matter), so a ported Cata reward can be a weapon type nobody it is meant for can
equip. Worgen hunters start with Guns only (Gilneas offered a crossbow and a bow), worgen
warriors have no Two-Handed Maces, goblin warriors no Two-Handed Axes (ACI-499). The fix is
to change the item (fixture `item_overrides.json`), never the skills.

Rule, per item and per race of the quest (AllowableRaces, 0 = the port's race):
  * the classes it is meant for come from its primary stat: Strength -> warrior (paladin,
    DK); Agility -> hunter, rogue; Intellect / Spirit / spell power -> priest, mage,
    warlock, shaman, druid; anything else (Stamina only, no stats) -> every class;
  * a class "can use" it when its playercreateinfo_skills rows (live world DB, audit only)
    give the race/class the item's weapon skill or armor skill (cloth/leather/mail/plate/
    shield). Mail is warrior-only at creation (hunters/shamans learn it at 40).
  * none of the meant-for classes of that race can use it -> WARN.
Quest rewards (fixed + choice) print one WARN line each: fix them. Creature/GO loot and
vendor goods print counts plus a few examples: random drops are reported, not changed.
"""

NAME = "skill_check"
TABLES = []
READS = ["item_template", "quest_template", "creature_loot_template",
         "gameobject_loot_template", "npc_vendor"]
TIER = "overlay"

PORT_RACE = {"goblin": 9, "gilneas": 12}

# item subclass -> skill line
WEAPON_SKILL = {0: 44, 1: 172, 2: 45, 3: 46, 4: 54, 5: 160, 6: 229, 7: 43, 8: 55, 10: 136,
                13: 473, 15: 173, 16: 176, 18: 226, 19: 228}
ARMOR_SKILL = {1: 415, 2: 414, 3: 413, 4: 293, 6: 433}
CLASS_NAME = {1: "warrior", 2: "paladin", 3: "hunter", 4: "rogue", 5: "priest", 6: "DK",
              7: "shaman", 8: "mage", 9: "warlock", 11: "druid"}
STR, AGI, INT, SPI, SP = 4, 3, 5, 6, 45
MEANT = {STR: {1, 2, 6}, AGI: {3, 4}, INT: {5, 7, 8, 9, 11}, SPI: {5, 7, 8, 9, 11},
         SP: {5, 7, 8, 9, 11}}
EXAMPLES = 6


def item_skill(it):
    """Skill line an item needs, or None when it needs none we track."""
    cls, sub = int(it.get("class", -1)), int(it.get("subclass", -1))
    if cls == 2:
        return WEAPON_SKILL.get(sub)
    if cls == 4:
        return ARMOR_SKILL.get(sub)
    return None


def meant_classes(it, race_classes):
    stats = {int(it.get("stat_type%d" % n, 0) or 0) for n in range(1, 11)
             if int(it.get("stat_value%d" % n, 0) or 0) > 0}
    meant = set()
    for st in stats:
        meant |= MEANT.get(st, set())
    meant &= race_classes
    return meant or set(race_classes)


def unusable(it, race, race_classes, skills):
    """(meant-for classes, skill) when no meant-for class of `race` starts with the
    item's skill, else None. skills = {(race, class): {skill}}."""
    sk = item_skill(it)
    if sk is None:
        return None
    meant = meant_classes(it, race_classes)
    if any(sk in skills.get((race, c), ()) for c in meant):
        return None
    return meant, sk


def load_skills(world_q, races):
    """{(race, class): {skill}} and {race: {class}} from the live world DB."""
    rc = {}
    # Death knights (class 6) start at 55 in Acherus and never play a start zone: left out,
    # or their plate and polearms would make every item "usable".
    for r in world_q("SELECT raceMask, classMask FROM playercreateinfo"):
        for race in races:
            if int(r["raceMask"]) & (1 << (int(race) - 1)):
                rc.setdefault(int(race), set()).update(
                    c for c in range(1, 12) if c != 6 and int(r["classMask"]) & (1 << (c - 1)))
    rows = world_q("SELECT raceMask, classMask, skill FROM playercreateinfo_skills")
    skills = {}
    for race, classes in rc.items():
        for c in classes:
            s = skills.setdefault((race, c), set())
            for r in rows:
                rm, cm = int(r["raceMask"]), int(r["classMask"])
                if (rm == 0 or rm & (1 << (race - 1))) and (cm == 0 or cm & (1 << (c - 1))):
                    s.add(int(r["skill"]))
    return skills, rc


def _races(mask, port_race):
    mask = int(mask or 0)
    if not mask or mask == -1:
        return [port_race]
    return [r for r in range(1, 12) if mask & (1 << (r - 1))]


def _b_rows(col, table):
    return [c for _, c in getattr(col, "_b", {}).get(table, {}).get("rows", [])]


def emit(ctx):
    if not ctx.is_last:
        return "skipped (runs on the last zone pass)"
    port_race = PORT_RACE.get(ctx.profile.key)
    if not port_race:
        return "skipped (no start race for port %s)" % ctx.profile.key
    col = ctx.col
    quests = [col.get("quest_template", pk) for pk in col.pks("quest_template")]
    quests = [q for q in quests if q]
    races = sorted({r for q in quests for r in _races(q.get("AllowableRaces"), port_race)}
                   | {port_race})
    skills, race_classes = load_skills(ctx.world_q, races)

    # collected items first; anything else (stock drops/rewards) from the live DB
    items = {}
    for pk in col.pks("item_template"):
        row = col.get("item_template", pk)
        if row:
            items[int(pk)] = row
    want = set()
    for q in quests:
        for k in ["RewardItem%d" % n for n in range(1, 5)] + \
                 ["RewardChoiceItemID%d" % n for n in range(1, 7)]:
            if int(q.get(k, 0) or 0) > 0:
                want.add(int(q[k]))
    loot = {t: _b_rows(col, t) for t in ("creature_loot_template", "gameobject_loot_template")}
    for rows in loot.values():
        want |= {int(r["Item"]) for r in rows if not int(r.get("Reference", 0) or 0)}
    vend = _b_rows(col, "npc_vendor")
    want |= {int(r["item"]) for r in vend}
    missing = sorted(want - set(items))
    if missing:
        cols = ["entry", "name", "class", "subclass"] + \
               ["stat_type%d" % n for n in range(1, 11)] + ["stat_value%d" % n for n in range(1, 11)]
        for i in range(0, len(missing), 500):
            for r in ctx.world_q("SELECT %s FROM item_template WHERE entry IN (%s)" % (
                    ", ".join("`%s`" % c for c in cols),
                    ",".join(str(x) for x in missing[i:i + 500]))):
                items[int(r["entry"])] = r

    def bad(entry, race):
        it = items.get(entry)
        if not it:
            return None
        return unusable(it, race, race_classes.get(race, set()), skills)

    def why(entry, race, res):
        meant, sk = res
        return "%d %s (class %s sub %s, skill %d): no %s %s starts with it" % (
            entry, items[entry].get("name", "?"), items[entry].get("class"),
            items[entry].get("subclass"), sk, "race %d" % race,
            "/".join(CLASS_NAME.get(c, str(c)) for c in sorted(meant)))

    warns = []
    for q in sorted(quests, key=lambda q: int(q["ID"])):
        for race in _races(q.get("AllowableRaces"), port_race):
            for k in ["RewardItem%d" % n for n in range(1, 5)] + \
                     ["RewardChoiceItemID%d" % n for n in range(1, 7)]:
                e = int(q.get(k, 0) or 0)
                res = bad(e, race) if e > 0 else None
                if res:
                    warns.append("WARN skill_check: quest %s %s: %s" % (q["ID"], k, why(e, race, res)))
    for w in warns:
        print(w)

    def count(rows, key):
        hits, seen = [], set()
        for r in rows:
            if key == "Item" and int(r.get("Reference", 0) or 0):
                continue
            e = int(r[key])
            if e in seen:
                continue
            seen.add(e)
            res = bad(e, port_race)
            if res:
                hits.append((e, res))
        return hits

    parts = ["quest_rewards=%d" % len(warns)]
    for label, rows, key in (("creature_loot", loot["creature_loot_template"], "Item"),
                             ("go_loot", loot["gameobject_loot_template"], "Item"),
                             ("vendor", vend, "item")):
        hits = count(rows, key)
        by = {}
        for _, (_, sk) in hits:
            by[sk] = by.get(sk, 0) + 1
        parts.append("%s=%d%s" % (label, len(hits), (" (by skill %s)" % ",".join(
            "%d:%d" % kv for kv in sorted(by.items()))) if by else ""))
        for e, res in hits[:EXAMPLES]:
            print("NOTE skill_check %s: %s" % (label, why(e, port_race, res)))
        if len(hits) > EXAMPLES:
            print("NOTE skill_check %s: ... %d more" % (label, len(hits) - EXAMPLES))
    return "unusable at creation (race %d): %s" % (port_race, " ".join(parts))
