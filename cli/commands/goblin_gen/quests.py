"""gen domain: quests.

Cata (neltharion) quest_template -> AC 3.3.5a quest_template / quest_template_addon
/ quest_offer_reward / quest_request_items / creature_queststarter / creature_questender.

Emits (per zone, ctx.sfx):
    quests_01_template   quest_template (item refs remapped; reward factions kept when
                         the faction exists in the target client, else zeroed)
    quests_02_addon      quest_template_addon (chains, prereqs, provided items)
    quests_03_text       quest_offer_reward + quest_request_items turn-in text
    quests_04_relations  creature_queststarter / creature_questender
                         gameobject_queststarter / gameobject_questender

It does NOT emit _05_conditions (that file is standalone hand-authored). Item refs are
remapped via the item_remap fixture; scope comes from item_scope / item_scope_K. A
conflict guard warns (does not abort) when a quest item-ref lands outside stock item
space or F-011's own 84300-84799 reserved block.
"""
import os
import csv as _csv
import importlib.util as _ilu

_rs = _ilu.spec_from_file_location("goblin_gen__races_q", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_races.py"))
_races = _ilu.module_from_spec(_rs); _rs.loader.exec_module(_races)

NAME = "quests"
TABLES = ["quest_template", "quest_template_addon", "quest_offer_reward",
          "quest_request_items", "creature_queststarter", "creature_questender",
          "gameobject_queststarter", "gameobject_questender"]
# Relations are filtered through the templates creatures.py / gameobjects.py
# collect, so a partial `gen quests` must pull both in or the filter matches
# nothing and the relation files are written EMPTY over the committed ones.
READS = ["creature_template", "gameobject_template"]
TIER = "base"

# Cata factions this zpak ships into Faction.dbc itself (zep-goblin-start
# dbc/[I-337]_faction.sql). A reward faction is kept when it is stock 3.3.5a
# (original_dbc, deterministic) or listed here; anything else is zeroed, because
# RewardReputation on a faction with no Faction.dbc row is a dead reward (F-011A).
PORTED_FACTIONS = {1133}   # Bilgewater Cartel (reputation_index 105)

RESV_CSV = "/workspace/project/Zeppelin-Craft/Scripts/Item Scripts/Item Reservations.csv"
# Own item block = ctx.profile.item_lo..item_hi (goblin 84300-84799).
CUSTOM_FLOOR = 56900  # first custom-reservation id; stock WotLK item ids are below this

ITEM_COLS = (["StartItem"] + ["RewardItem%d" % n for n in range(1, 5)]
             + ["ItemDrop%d" % n for n in range(1, 5)]
             + ["RewardChoiceItemID%d" % n for n in range(1, 7)]
             + ["RequiredItemId%d" % n for n in range(1, 7)])


def _load_sibling(modname):
    """Load a sibling gen module (domains are file-loaded, not a package)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), modname + ".py")
    spec = _ilu.spec_from_file_location("goblin_gen_q_" + modname, path)
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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


def emit(ctx):
    sfx = ctx.sfx
    F011_LO, F011_HI = ctx.profile.item_lo, ctx.profile.item_hi
    remap = {int(k): v for k, v in ctx.fixture("item_remap").items()}
    scope = ctx.fixture("item_scope" + sfx)
    QIDS = set(scope["quests"])
    # Relation-eligible creatures. scope["creatures"] is the SPAWN-driven sweep, so
    # on its own it silently drops every quest giver that is not a `creature` row:
    #   * summon-only NPCs (I-285) — 39199 Assistant Greely exists solely as the
    #     effect-28 target of 73648, and taking her out of the filter cost the whole
    #     Gallywix Labor Mine chain its giver (q25122/25123/25124/25125, I-357);
    #   * hand-placed spawns from the manual_spawns fixture (I-246);
    #   * spawned NPCs the fixture's 195-entry creature list simply does not name —
    #     36608 Doc Zapnozzle is spawned (guid 11900002) and creatures.py emits his
    #     template, yet he is in neither item_scope fixture, so q14239 "Don't Go Into
    #     the Light!" was left with no giver at either end.
    # The authoritative set is therefore what creatures.py actually COLLECTED this
    # run, which already covers all three cases; scope["creatures"] stays unioned in
    # as a floor. Filtering on our own collected templates is also tighter than the
    # raw donor id: a donor entry that collides with an unrelated stock 3.3.5a
    # creature is not in the set, so it can never wire a stock NPC to a ported quest.
    valid_factions = ({int(r["id"]) for r in ctx.stock_dbc_query("SELECT id FROM faction")}
                      | PORTED_FACTIONS)
    LI_CRE = set(scope["creatures"])
    LI_CRE |= {e for e in ctx.col.pks("creature_template", owner="creatures")
               if isinstance(e, int)}

    def rm(v):
        try:
            v = int(v)
        except (TypeError, ValueError):
            return 0
        return remap.get(v, v) if v > 0 else max(v, 0)   # custom->reserved, keep stock, drop negatives

    def gi(r, k, d=0):
        try:
            return int(float(r[k])) if r[k] not in (None, "") else d
        except (TypeError, ValueError):
            return d

    def gs(r, k):
        v = r[k]
        return (v or "").strip() if isinstance(v, str) else ""

    def esc(v):
        if v is None:
            return "NULL"
        if isinstance(v, str):
            return "'" + v.replace("\\", "\\\\").replace("'", "''") + "'"
        if isinstance(v, float):
            return ("%.4f" % v).rstrip("0").rstrip(".") or "0"
        return str(v)

    # --- conflict guard (F-011 item-ref sanity) ---
    RESV = _load_reservations()

    def _owner(i):
        return next((nm for lo, hi, nm in RESV if lo <= i <= hi), "UNRESERVED gap")

    CONFLICTS = []

    def scan_conflicts(qid, col):
        for k in ITEM_COLS:
            v = col.get(k, 0) or 0
            if v >= CUSTOM_FLOOR and not (F011_LO <= v <= F011_HI) \
                    and not any(lo <= v <= hi for lo, hi in ctx.earlier_item_blocks):
                CONFLICTS.append((qid, k, v, _owner(v)))

    qt = {int(r["Id"]): r for r in ctx.q(
        "SELECT * FROM quest_template WHERE Id IN (%s)" % ",".join("%d" % q for q in sorted(QIDS)))}
    qids = sorted(qt)
    print("LI quests with source data:", len(qids), "of", len(QIDS))

    # I-383: three quest fields AC validates at load and drops with an Errors.log line.
    #   QuestSortID 4707 is the Cata map-1 copy of the Lost Isles zone (map-648 4720 here);
    #   RewardDisplaySpell / RewardSpell naming a spell 3.3.5a lacks (see _reward_spells);
    #   RewardNextQuest 25267 "Message for Garrosh" is an Orgrimmar quest, out of scope.
    ZONE_SORT_REMAP = ctx.profile.quest_sort_remap   # goblin {4707: 4720}
    present_spells = ctx.dbc_spell_ids()
    # Opted-in reward casts (ACI-280) are in this run's own spell file, maybe not live yet.
    if ctx.profile.reward_cast_quests:
        present_spells |= _load_sibling("_spellscope").ported(ctx)
    # NextQuestId (addon) gets the same filter as RewardNextQuest: AC drops a pointer to a
    # quest that does not exist with an Errors.log line every boot (ACI-499: 13984 -> 14000,
    # a retired Grimmburg quest; 14434 -> 28517, a Cata-only Darnassus quest).
    # A pointer into the port's OTHER zone pass is kept without asking the live DB, so a
    # fresh rebuild (other pass not applied yet) never drops a real cross-zone link.
    port_qids = set()
    for z in ctx.profile.zones:
        port_qids |= set(ctx.fixture("item_scope" + z.sfx)["quests"])
    if port_qids:   # only scope quests the donor really has (those are the ones emitted)
        port_qids = {int(r["Id"]) for r in ctx.q(
            "SELECT Id FROM quest_template WHERE Id IN (%s)" % ",".join("%d" % q for q in sorted(port_qids)))}
    drop_next = getattr(ctx.profile, "drop_dangling_next_quest", False)
    next_ids = ({gi(qt[q], "NextQuestIdChain") for q in qids}
                | {abs(gi(qt[q], "NextQuestId")) for q in qids}) - port_qids - {0}
    stock_next = set(port_qids)
    if next_ids:
        import subprocess, sys
        r = subprocess.run(
            [sys.executable, "-m", "cli.zep", "world", "sql", "query",
             "SELECT ID FROM quest_template WHERE ID IN (%s)" % ",".join(map(str, sorted(next_ids)))],
            capture_output=True, text=True,
            cwd=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
        stock_next |= {int(x) for x in r.stdout.split() if x.strip().isdigit()}

    # ---- reward spells (ACI-533, 14204 From the Shadows) ----
    # The 3.3.5a reward panel ("You will learn:" / "The following spell will be cast on you:")
    # draws ONLY RewardDisplaySpell: the client's GetRewardSpell / GetQuestLogRewardSpell read
    # the display field and use the cast field solely to pick "learn" (cast has effect 36/57)
    # over "cast on you" (wowdecomp QuestFrame_Scripts.cpp Script_GetRewardSpell 0x58D670).
    # AC casts RewardSpell, else RewardDisplaySpell (PlayerQuest.cpp RewardQuest), with the
    # same caster rule for both, so a spell in RewardSpell alone is cast and never shown.
    # The donor columns mean the same pair (TC 4.3.4 RewardSpell = display, RewardSpellCast
    # = cast) but this domain used to emit them crossed, which put every donor cast-only
    # utility on the panel (43511 Force Dismiss Plaguehound, 82892 Update Bind to Greymane
    # Manor) and cast the display spell instead of the learn spell (25902/25903 summoned the
    # totem instead of teaching it).
    # Guard: a displayed spell that is a utility (cogwheel / no icon, hidden or passive with
    # no description, or a Dismiss / Credit / Quest / Phase / Teleport / Bind / Remove /
    # Despawn name) is moved to the cast slot when that is free, else dropped from display.
    # AC also zeroes (with an Errors.log line) either id when the spell is absent: absent ids
    # are dropped here.
    import re as _re
    UTILITY_NAME = _re.compile(r"\b(dismiss|credit|quest|phase|teleport|bind|remove|despawn|"
                               r"unsummon|cleanup|dummy|trigger|bunny)\b", _re.I)
    spell_meta = {}
    for r in ctx.dbc_query("SELECT id, spell_name_enus AS n, spell_icon_id AS icon, attributes AS a,"
                           " spell_desc_enus AS d FROM spell"):
        spell_meta[int(r["id"])] = r

    def _utility(sp):
        m = spell_meta.get(sp)
        if not m:
            return None
        why = []
        if int(m["icon"] or 0) <= 1:
            why.append("cogwheel icon")
        a = int(m["a"] or 0)
        if a & 0x80 and not (m["d"] or "").strip():
            why.append("HIDDEN_CLIENTSIDE")
        if a & 0x40 and not (m["d"] or "").strip():
            why.append("passive, no description")
        if UTILITY_NAME.search(m["n"] or ""):
            why.append("utility name")
        return ", ".join(why) or None

    REWARD_LOG = []

    def _reward_spells(qid, disp, cast):
        disp = disp if disp > 0 and disp in present_spells else 0
        cast = cast if cast > 0 and cast in present_spells else 0
        if disp:
            why = _utility(disp)
            if why:
                nm = (spell_meta[disp]["n"] or "").strip()
                if not cast:
                    REWARD_LOG.append("quest %d: display %d %s (%s) -> hidden cast"
                                      % (qid, disp, nm, why))
                    disp, cast = 0, disp
                else:
                    REWARD_LOG.append("quest %d: display %d %s (%s) dropped, cast %d kept"
                                      % (qid, disp, nm, why, cast))
                    disp = 0
        if cast and not disp:
            REWARD_LOG.append("quest %d: hidden reward cast %d %s"
                              % (qid, cast, ((spell_meta.get(cast) or {}).get("n") or "(new this run)").strip()))
        return {"RewardDisplaySpell": disp, "RewardSpell": cast}

    # ---- quest_template ----
    for qid in qids:
        s = qt[qid]
        col = {
            "ID": qid, "QuestType": gi(s, "Method"), "QuestLevel": gi(s, "Level"),
            "MinLevel": gi(s, "MinLevel"),
            "QuestSortID": ZONE_SORT_REMAP.get(gi(s, "ZoneOrSort"), gi(s, "ZoneOrSort")),
            "QuestInfoID": gi(s, "Type"), "SuggestedGroupNum": gi(s, "SuggestedPlayers"),
            "RequiredFactionId1": 0, "RequiredFactionId2": 0,
            "RequiredFactionValue1": 0, "RequiredFactionValue2": 0,
            "RewardNextQuest": (lambda n: n if n in QIDS or n in stock_next else 0)(
                gi(s, "NextQuestIdChain")),
            "RewardXPDifficulty": gi(s, "RewardXPId"), "RewardMoney": gi(s, "RewardOrRequiredMoney"),
            "RewardMoneyDifficulty": gi(s, "RewardMoneyMaxLevel"),
            # Donor (TC 4.3.4) RewardSpell = DISPLAYED spell, RewardSpellCast = the spell CAST
            # on the player; AC names them RewardDisplaySpell / RewardSpell. See _reward_spells.
            **_reward_spells(qid, gi(s, "RewardSpell"), gi(s, "RewardSpellCast")),
            "RewardHonor": gi(s, "RewardHonor"), "RewardKillHonor": 0,
            "StartItem": rm(s["SourceItemId"]), "Flags": gi(s, "Flags"),
            "RequiredPlayerKills": gi(s, "RequiredPlayerKills"),
        }
        for n in range(1, 5):
            col["RewardItem%d" % n] = rm(s["RewardItemId%d" % n]); col["RewardAmount%d" % n] = gi(s, "RewardItemCount%d" % n)
        for n in range(1, 5):
            col["ItemDrop%d" % n] = rm(s["RequiredSourceItemId%d" % n]); col["ItemDropQuantity%d" % n] = gi(s, "RequiredSourceItemCount%d" % n)
        for n in range(1, 7):
            col["RewardChoiceItemID%d" % n] = rm(s["RewardChoiceItemId%d" % n]); col["RewardChoiceItemQuantity%d" % n] = gi(s, "RewardChoiceItemCount%d" % n)
        col.update({"POIContinent": gi(s, "PointMapId"), "POIx": float(s["PointX"] or 0), "POIy": float(s["PointY"] or 0),
                    "POIPriority": gi(s, "PointOption"), "RewardTitle": gi(s, "RewardTitleId"),
                    "RewardTalents": gi(s, "RewardTalents"), "RewardArenaPoints": gi(s, "RewardArenaPoints")})
        for n in range(1, 6):
            fid = gi(s, "RewardFactionId%d" % n)
            if fid and fid in valid_factions:
                col["RewardFactionID%d" % n] = fid
                col["RewardFactionValue%d" % n] = gi(s, "RewardFactionValueId%d" % n)
                col["RewardFactionOverride%d" % n] = gi(s, "RewardFactionValueIdOverride%d" % n)
            else:
                col["RewardFactionID%d" % n] = 0; col["RewardFactionValue%d" % n] = 0; col["RewardFactionOverride%d" % n] = 0
        col.update({"TimeAllowed": gi(s, "LimitTime"), "AllowableRaces": _races.map_race_mask(gi(s, "RequiredRaces")),   # Cata Worgen 22 -> 12
                    "LogTitle": gs(s, "Title"), "LogDescription": gs(s, "Objectives"),
                    "QuestDescription": gs(s, "Details"), "AreaDescription": "",
                    "QuestCompletionLog": gs(s, "EndText")})
        for n in range(1, 5):
            col["RequiredNpcOrGo%d" % n] = gi(s, "RequiredNpcOrGo%d" % n); col["RequiredNpcOrGoCount%d" % n] = gi(s, "RequiredNpcOrGoCount%d" % n)
        for n in range(1, 7):
            col["RequiredItemId%d" % n] = rm(s["RequiredItemId%d" % n]); col["RequiredItemCount%d" % n] = gi(s, "RequiredItemCount%d" % n)
        col["Unknown0"] = 0
        for n in range(1, 5):
            col["ObjectiveText%d" % n] = gs(s, "ObjectiveText%d" % n)
        col["VerifiedBuild"] = 0
        scan_conflicts(qid, col)
        ctx.col.put("quest_template", qid, col, tier="base", zone=sfx, owner="quests")

    for line in REWARD_LOG:
        print("quests: reward spell %s" % line)

    # ---- conflict guard: WARN if any quest item-ref lands outside stock or F-011's block ----
    if CONFLICTS:
        print("\n!!! WARNING: %d quest item-ref(s) point into reserved space F-011 does not own:" % len(CONFLICTS))
        for qid, k, v, own in sorted(CONFLICTS):
            print("    quest %-6d %-20s item %-7d -> owned by [%s]" % (qid, k, v, own))
        print("    Fix at source (add to missing-items so it is ported) OR add a zz_[I-xxx]_*.sql override.")

    # ---- quest_template_addon ----
    for qid in qids:
        s = qt[qid]
        a = {"ID": qid, "MaxLevel": gi(s, "MaxLevel"), "AllowableClasses": gi(s, "RequiredClasses"),
             "SourceSpellID": gi(s, "SourceSpellId"), "PrevQuestID": gi(s, "PrevQuestId"),
             "NextQuestID": (lambda n: n if not drop_next or abs(n) in QIDS or abs(n) in stock_next
                             else 0)(gi(s, "NextQuestId")),
             "ExclusiveGroup": gi(s, "ExclusiveGroup"),
             "BreadcrumbForQuestId": 0, "RewardMailTemplateID": gi(s, "RewardMailTemplateId"),
             "RewardMailDelay": gi(s, "RewardMailDelay"), "RequiredSkillID": gi(s, "RequiredSkillId"),
             "RequiredSkillPoints": gi(s, "RequiredSkillPoints"),
             "RequiredMinRepFaction": gi(s, "RequiredMinRepFaction"), "RequiredMaxRepFaction": gi(s, "RequiredMaxRepFaction"),
             "RequiredMinRepValue": gi(s, "RequiredMinRepValue"), "RequiredMaxRepValue": gi(s, "RequiredMaxRepValue"),
             "ProvidedItemCount": gi(s, "SourceItemCount"), "SpecialFlags": gi(s, "SpecialFlags") & 0xF}
        ctx.col.put("quest_template_addon", qid, a, tier="base", zone=sfx, owner="quests")

    # ---- offer_reward + request_items text ----
    for qid in qids:
        s = qt[qid]
        ctx.col.put("quest_offer_reward", qid, {
            "ID": qid,
            "Emote1": gi(s, "OfferRewardEmote1"), "Emote2": gi(s, "OfferRewardEmote2"),
            "Emote3": gi(s, "OfferRewardEmote3"), "Emote4": gi(s, "OfferRewardEmote4"),
            "EmoteDelay1": gi(s, "OfferRewardEmoteDelay1"), "EmoteDelay2": gi(s, "OfferRewardEmoteDelay2"),
            "EmoteDelay3": gi(s, "OfferRewardEmoteDelay3"), "EmoteDelay4": gi(s, "OfferRewardEmoteDelay4"),
            "RewardText": gs(s, "OfferRewardText"), "VerifiedBuild": 0,
        }, tier="base", zone=sfx, owner="quests")
        ctx.col.put("quest_request_items", qid, {
            "ID": qid, "EmoteOnComplete": gi(s, "EmoteOnComplete"),
            "EmoteOnIncomplete": gi(s, "EmoteOnIncomplete"),
            "CompletionText": gs(s, "RequestItemsText"), "VerifiedBuild": 0,
        }, tier="base", zone=sfx, owner="quests")

    # ---- creature_queststarter / questender ----
    starters = [(int(r["id"]), int(r["quest"])) for r in ctx.q("SELECT id, quest FROM creature_questrelation")
                if r["id"] is not None and r["quest"] is not None and int(r["id"]) in LI_CRE and int(r["quest"]) in QIDS]
    enders = [(int(r["id"]), int(r["quest"])) for r in ctx.q("SELECT id, quest FROM creature_involvedrelation")
              if r["id"] is not None and r["quest"] is not None and int(r["id"]) in LI_CRE and int(r["quest"]) in QIDS]
    # I-383: AC logs every relation whose creature lacks UNIT_NPC_FLAG_QUESTGIVER (2)
    # to Errors.log at startup (ObjectMgr LoadCreatureQuestStarters/Enders). The
    # summon closure (I-285) widened LI_CRE to vehicles like 35486 First Bank of Kezan
    # Vault, which the donor lists as a 14122 starter but which can never offer it.
    def _questgiver(e):
        row = ctx.col.get("creature_template", e)
        return row is None or int(row.get("npcflag") or 0) & 2
    not_givers = sorted({(i, q2) for i, q2 in starters + enders if not _questgiver(i)})
    starters = [(i, q2) for i, q2 in starters if _questgiver(i)]
    enders = [(i, q2) for i, q2 in enders if _questgiver(i)]
    if not_givers:
        print("quest relations dropped, creature not a questgiver: %s"
              % ", ".join("%d/%d" % p for p in not_givers))
    if starters:
        ctx.col.delete("creature_queststarter", "quest IN (%s)" % ",".join(str(q) for q in sorted(QIDS)))
        for i, q2 in sorted(set(starters)):
            ctx.col.add("creature_queststarter", {"id": i, "quest": q2})
    if enders:
        ctx.col.delete("creature_questender", "quest IN (%s)" % ",".join(str(q) for q in sorted(QIDS)))
        for i, q2 in sorted(set(enders)):
            ctx.col.add("creature_questender", {"id": i, "quest": q2})

    # ---- gameobject_queststarter / questender ----
    # Never emitted at all before I-357, so any quest a GO hands out or takes back
    # arrived giver-less: GO 202613 "Platform Control Panel" lost the q25204 turn-in
    # AND the q25207 pickup, stranding the oil-rig pair. Same shape as the creature
    # pass; the scope is the GO templates gameobjects.py collected.
    LI_GO = {e for e in ctx.col.pks("gameobject_template", owner="gameobjects")
             if isinstance(e, int)}
    go_starters = [(int(r["id"]), int(r["quest"])) for r in ctx.q("SELECT id, quest FROM gameobject_questrelation")
                   if r["id"] is not None and r["quest"] is not None and int(r["id"]) in LI_GO and int(r["quest"]) in QIDS]
    go_enders = [(int(r["id"]), int(r["quest"])) for r in ctx.q("SELECT id, quest FROM gameobject_involvedrelation")
                 if r["id"] is not None and r["quest"] is not None and int(r["id"]) in LI_GO and int(r["quest"]) in QIDS]
    if go_starters:
        ctx.col.delete("gameobject_queststarter", "quest IN (%s)" % ",".join(str(q) for q in sorted(QIDS)))
        for i, q2 in sorted(set(go_starters)):
            ctx.col.add("gameobject_queststarter", {"id": i, "quest": q2})
    if go_enders:
        ctx.col.delete("gameobject_questender", "quest IN (%s)" % ",".join(str(q) for q in sorted(QIDS)))
        for i, q2 in sorted(set(go_enders)):
            ctx.col.add("gameobject_questender", {"id": i, "quest": q2})

    # ---- quest availability conditions (source type 19) ----
    # Cata gates many quests with PrevQuestID 0 by these instead (Royal Orders 14099: 14093,
    # 14094 and 14098 rewarded; Old Divisions 14157: any one class's Safety in Numbers).
    # Without them the quest is offered too early and test-setup --before cannot see its
    # prerequisites. Neltharion's rows, plus TDB 4.3.4's for quests Neltharion has none for.
    # Kept: types whose values are quests in scope or in AC, gender, class, race (mask remapped).
    nconds = 0
    if getattr(ctx.profile, "port_quest_conditions", False):
        QUEST_TYPES, OK_TYPES = {8, 9, 14, 28, 47}, {8, 9, 14, 15, 16, 20, 28, 47}
        def gi19(v):
            try:
                return int(float(str(v).strip()))
            except (TypeError, ValueError):
                return 0
        cols = ("SourceEntry", "SourceId", "ElseGroup", "ConditionTypeOrReference", "ConditionTarget",
                "ConditionValue1", "ConditionValue2", "ConditionValue3", "NegativeCondition")
        nel = [tuple(gi19(r[c]) for c in cols) for r in ctx.q(
            "SELECT * FROM conditions WHERE TRIM(SourceTypeOrReferenceId)='19'") if gi19(r["SourceEntry"]) in QIDS]
        have = {r[0] for r in nel}
        tdb = [tuple(gi19(r[c]) for c in cols) for r in ctx.tdb_q(
            "SELECT * FROM conditions WHERE SourceTypeOrReferenceId=19")
            if gi19(r["SourceEntry"]) in QIDS and gi19(r["SourceEntry"]) not in have]
        rows19, dropped19 = [], []
        for r in nel + tdb:
            se, sid, eg, ct, ctg, v1, v2, v3, neg = r
            if ct not in OK_TYPES or (ct in QUEST_TYPES and v1 not in QIDS
                                       and not _stock_quest_exists(ctx, v1)):
                dropped19.append(r)
                continue
            if ct == 16:
                v1 = _races.map_race_mask(v1)
            rows19.append((se, sid, eg, ct, ctg, v1, v2, v3, neg))
        if rows19:
            ctx.col.delete("conditions", "SourceTypeOrReferenceId=19 AND SourceEntry IN (%s)"
                           % ",".join(str(q) for q in sorted({r[0] for r in rows19})))
            for se, sid, eg, ct, ctg, v1, v2, v3, neg in sorted(set(rows19)):
                ctx.col.add("conditions", {
                    "SourceTypeOrReferenceId": 19, "SourceGroup": 0, "SourceEntry": se,
                    "SourceId": sid, "ElseGroup": eg, "ConditionTypeOrReference": ct,
                    "ConditionTarget": ctg, "ConditionValue1": v1, "ConditionValue2": v2,
                    "ConditionValue3": v3, "NegativeCondition": neg,
                    "ErrorType": 0, "ErrorTextId": 0, "ScriptName": "", "Comment": "quest available",
                })
        nconds = len(set(rows19))
        if dropped19:
            print("  quest conditions dropped (type/ref not portable): %s" % sorted(set(dropped19))[:10])

    print("quest_template: %d, addon: %d, starters: %d (+%d go), enders: %d (+%d go)"
          % (len(qids), len(qids), len(set(starters)), len(set(go_starters)),
             len(set(enders)), len(set(go_enders))))
    return "quests=%d addon=%d starters=%d/%dgo enders=%d/%dgo conflicts=%d" % (
        len(qids), len(qids), len(set(starters)), len(set(go_starters)),
        len(set(enders)), len(set(go_enders)), len(CONFLICTS)) + (" quest_conditions=%d" % nconds if nconds else "")


def _stock_quest_exists(ctx, qid, _cache={}):
    """A quest outside the port's scope that a condition may name: it must exist in AC."""
    import subprocess, sys as _sys
    if "ids" not in _cache:
        out = subprocess.run([_sys.executable, "-m", "cli.zep", "world", "sql", "query",
                              "SELECT ID FROM quest_template"], capture_output=True, text=True).stdout
        _cache["ids"] = {int(l) for l in out.split() if l.isdigit()}
    return qid in _cache["ids"]
