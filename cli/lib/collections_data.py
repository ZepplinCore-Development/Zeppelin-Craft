"""ACF-251 Collections: every mount, companion pet and tabard a player can get here, where from, and who can use it.

`zep build collections` writes Interface/FrameXML/ZepCollectionsData.lua from the live world, auth and DBC databases.

What counts
  mount      a spell with aura 78 (mounted) that an item, quest, trainer or script teaches. Keyed by spell.
  companion  a taught spell that summons a non-combat pet (SummonProperties title 5) or is in skill line 778. By spell.
  tabard     item_template.InventoryType 19. Keyed by item.
An entry is listed only when at least one source below really works; the rest are in `missing` (--missing prints them).
Item flag FlagsExtra 0x2000 is not a filter: the core ignores it and the holiday dungeon reward bags carry it.

Sources (the item's rows are followed backwards; core C++ that hands something out is listed in SCRIPTED, SCRIPT_ITEMS
and SCRIPT_ZONES)
  vendor       npc_vendor / game_event_npc_vendor, the vendor is spawned
  quest        reward item, choice item, reward spell or reward mail; the quest is enabled and has a working starter
  drop         creature loot (creature_template.lootid, NOT entry) and references, any depth; also pickpocket / skinning
  object       chest or fishing node loot; one with no spawn that a quest's reward spell or an item's use summons counts
               too (`via` = that quest or item);   fishing = fishing_loot_template
  container    item_loot_template of an item that itself has a source (`via` = where that item comes from)
  craft        a profession spell makes it and the recipe can be learned;   use = using another item makes it
  npc          a creature's SmartAI casts the spell that makes it. Kept only when it is the one source: the tabard
               designers use this to replace a lost tabard.
  trainer      trainer_spell, the trainer is spawned;   achievement = item or mail reward
  A creature counts as present when it is spawned, is a difficulty version of a spawned one, is summoned (summon group,
  SmartAI, summon spell), or a core script names its entry. Sources on a game event that never runs do not count
  (event ends before it starts repeating: old arena seasons, BlizzCon, Zalazane's Fall).
  Dungeon Finder reward quests (lfg_dungeon_rewards) ignore `disables`, as the core does. A quest reward spell teaches
  only through a learn effect (36); the core casts RewardDisplaySpell when RewardSpell is 0.

Who can use it
  mounts and companions = the gates of mod-accountbound's share list (auth.account_bound_mount_template /
  _companion_template), because the account shares them; a spell not on the list falls back to its item's gates.
  1101 / 690 there mean Alliance / Horde and include worgen / goblin.   tabards = the item's own race / class fields.
  `rep` = the reputation an item asks for before it can be bought or used. It is on the source for mounts and companions
  (the teaching items of one spell can name different factions, and once learned nobody needs it any more), on the entry
  for tabards.
  `side` on a source = the one faction that can use that source (quest races, vendor's faction, team condition).
"""
from __future__ import annotations

import csv
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import pymysql

from lib.journal import _Db, _Loot, _lua_str
from lib.mount_share import ALLIANCE_RACES, HORDE_RACES

DATA_REL = Path('Interface') / 'FrameXML' / 'ZepCollectionsData.lua'
RETAIL_DIR = Path('/workspace/project/Zeppelin-Tools/wago-retail-cache/collections')
CORE = Path('/workspace/project/Zeppelin-Core')
SCRIPT_DIRS = ('src/server/scripts', 'src/server/game/Battlefield', 'modules')
KINDS = ('mount', 'companion', 'tabard')
ALL_RACES, ALL_CLASSES = 4095, 1535
A, H = ALLIANCE_RACES, HORDE_RACES
SKILL_MOUNT, SKILL_PET, SKILL_RIDING = 777, 778, 762
MAX_ZONES = 6                       # a drop from more creatures than MAX_NPCS is one "world" source with its zones
MAX_NPCS = 4
# taught by core code, not by data: spell -> source
SCRIPTED = {87840: {'k': 'racial', 'name': 'Worgen racial', 'races': 2048}}
# item handed out by core code when another item is used or hatches: item -> that item
SCRIPT_ITEMS = {39883: 39878,       # Cracked Egg <- Mysterious Egg (item_scripts.cpp, after 7 days)
                44718: 44717,       # Ripe Disgusting Jar <- Disgusting Jar (item_scripts.cpp)
                33993: 33865,       # Mojo <- Amani Hex Stick on a Forest Frog (zulaman.cpp)
                27445: 27388}       # Magical Crawdad Box <- Mr. Pinchy's wish (spell_item.cpp)
# creatures and objects only a script spawns: entry -> zone
SCRIPT_ZONES = {('creature', 32273): 'The Culling of Stratholme', ('creature', 32294): 'Wintergrasp',
                ('creature', 32296): 'Wintergrasp', ('gameobject', 187021): "Zul'Aman", ('gameobject', 186672): "Zul'Aman",
                ('gameobject', 186667): "Zul'Aman", ('gameobject', 186648): "Zul'Aman",
                ('gameobject', 193905): 'The Eye of Eternity', ('gameobject', 193967): 'The Eye of Eternity',
                **{('gameobject', g): 'Trial of the Crusader' for g in (195665, 195666, 195667, 195668, 195669, 195670,
                                                                        195671, 195672)}}
# WMO cities: the terrain under them belongs to the zone round them. (map, area, x range, y range, z range)
CITIES = ((571, 4395, (5560, 6080), (230, 1000), (560, 800)),
          (0, 1497, (1238, 1878), (-86, 873), (-200, 45)),
          (0, 1537, (-5097, -4569), (-1504, -713), (440, 700)),
          (1, 3557, (-4400, -3600), (-12100, -11300), (-200, 60)))
EVENT_NAMES = {'Darkmoon Faire': 'Darkmoon Faire', 'Brewfest': 'Brewfest', 'Winter Veil': 'Winter Veil',
               'Stranglethorn Fishing Extravaganza': 'Stranglethorn Fishing Extravaganza',
               "Kalu'ak Fishing Derby": "Kalu'ak Fishing Derby", 'Edge of Madness': 'Edge of Madness'}


def _side(mask: int) -> Optional[str]:
    a, h = mask & A, mask & H
    return 'A' if a and not h else 'H' if h and not a else None


def _races(mask: int) -> int:
    """item / quest race mask -> playable race mask; 0 and 'everyone' forms -> ALL_RACES."""
    m = mask & ALL_RACES if mask > 0 else ALL_RACES
    return m or ALL_RACES


class Sources:
    """Where does an item / a spell come from? Answers are lists of plain dicts (see the module text)."""

    def __init__(self, db: _Db):
        self.db = db
        self.loot = _Loot(db)
        self.items = {r['entry']: r for r in db.w(
            "SELECT entry, name, Quality, class, subclass, InventoryType, FlagsExtra, AllowableRace, AllowableClass, "
            "RequiredLevel, RequiredSkill, RequiredSkillRank, RequiredReputationFaction, RequiredReputationRank, "
            "BuyPrice, startquest, displayid, spellid_1, spellid_2, spellid_3, spelltrigger_1, spelltrigger_2, "
            "spelltrigger_3 FROM item_template")}
        self._spells()
        self._world()
        self._tables()
        self._memo: Dict[int, List[dict]] = {}
        self._open = set()

    # ---- loading
    def _spells(self):
        cols = ', '.join(f'{c}_{n}' for c in ('effect', 'effect_item_type', 'effect_misc_value_a', 'effect_misc_value_b',
                                              'effect_trigger_spell', 'effect_apply_aura_name') for n in (1, 2, 3))
        self.spells = {r['id']: r for r in self.db.d(
            f"SELECT id, spell_name_enus name, spell_icon_id, {cols} FROM spell")}
        self.icons = {r['id']: r['name'].replace('/', '\\').split('\\')[-1]
                      for r in self.db.d("SELECT id, name FROM spellicon") if r['name']}
        self.teaches, self.makes, self.summoned = defaultdict(set), defaultdict(set), set()
        self.go_spell = defaultdict(set)    # object -> spells that summon it
        for sid, s in self.spells.items():
            for n in (1, 2, 3):
                e = s[f'effect_{n}']
                if e == 36:
                    self.teaches[sid].add(s[f'effect_trigger_spell_{n}'])
                elif e in (24, 157) and s[f'effect_item_type_{n}']:
                    self.makes[s[f'effect_item_type_{n}']].add(sid)
                elif e in (28, 56):
                    self.summoned.add(s[f'effect_misc_value_a_{n}'])
                elif e in (50, 76, 104, 105, 106, 107):
                    self.go_spell[s[f'effect_misc_value_a_{n}']].add(sid)
        self.skill_name = {r['id']: r['name_enus'] for r in self.db.d("SELECT id, name_enus FROM skillline")}
        self.profs = {r['id'] for r in self.db.d("SELECT id FROM skillline WHERE category IN (9, 11)")}
        self.lines = defaultdict(list)
        for r in self.db.d("SELECT skill_line, spell_id, min_skill_value, acquire_method FROM skilllineability"):
            self.lines[r['spell_id']].append(r)
        self.faction = {r['id']: r['name_enus'] for r in self.db.d("SELECT id, name_enus FROM faction")}

    def _world(self):
        w, d = self.db.w, self.db.d
        now = datetime.now()
        self.event, self.dead_event = {}, set()
        for r in w("SELECT eventEntry e, start_time s, end_time t, occurence o, length l, holiday h, description n, "
                   "world_event we FROM game_event"):
            name = next((v for k, v in EVENT_NAMES.items() if r['n'].startswith(k)), r['n'])
            self.event[r['e']] = name
            if not r['h'] and not r['we'] and r['t'] and (r['t'] < now or r['t'] <= r['s']):
                self.dead_event.add(r['e'])
        self.area = {r['id']: (r['zone_id'], r['name_enus']) for r in d("SELECT id, zone_id, name_enus FROM areatable")}
        self.maps = {r['id']: (r['name_enus'], r['instance_type']) for r in
                     d("SELECT id, name_enus, instance_type FROM map")}
        self.creature = {r['entry']: r for r in w(
            "SELECT entry, name, faction, lootid, pickpocketloot, skinloot, ScriptName, difficulty_entry_1, "
            "difficulty_entry_2, difficulty_entry_3, flags_extra FROM creature_template")}
        self.ft = {r['id']: r for r in d("SELECT id, faction, faction_group g, friend_group f, enemy_group e "
                                         "FROM factiontemplate")}
        self.guid_event, neg = {}, set()
        for kind in ('creature', 'gameobject'):
            for r in w(f"SELECT guid, eventEntry e FROM game_event_{kind}"):
                if r['e'] > 0:
                    self.guid_event.setdefault((kind, r['guid']), []).append(r['e'])
        self.spawn = {'creature': defaultdict(list), 'gameobject': defaultdict(list)}
        self.vendor_guid = {}
        for kind in self.spawn:
            for r in w(f"SELECT guid, id, map, position_x x, position_y y, position_z z FROM {kind} "
                       f"WHERE spawnMask > 0 AND phaseMask > 0"):
                evs = self.guid_event.get((kind, r['guid']))
                live = [e for e in evs or () if e not in self.dead_event]
                if kind == 'creature':
                    self.vendor_guid[r['guid']] = r['id']
                if evs and not live:
                    continue
                r['event'] = self.event[live[0]] if live else None
                self.spawn[kind][r['id']].append(r)
        self.base = {}                      # difficulty version -> base entry
        for e, r in self.creature.items():
            for k in (1, 2, 3):
                if r[f'difficulty_entry_{k}']:
                    self.base[r[f'difficulty_entry_{k}']] = e
        self.summons = defaultdict(set)     # summoned creature -> summoner entries
        for r in w("SELECT summonerId s, summonerType t, entry e FROM creature_summon_groups"):
            self.summons[r['e']].add(r['s'] if r['t'] == 0 else 0)
        self.sai_cast = defaultdict(set)    # spell -> creature entries whose SmartAI casts it
        self.sai_item = defaultdict(set)
        for r in w("SELECT entryorguid e, source_type t, action_type a, action_param1 p FROM smart_scripts "
                   "WHERE action_type IN (11, 12, 56, 85, 134)"):
            e = r['e'] // 100 if r['t'] == 9 else r['e']
            if e < 0:
                e = self.vendor_guid.get(-e, 0)
            (self.summons if r['a'] == 12 else self.sai_item if r['a'] == 56 else self.sai_cast)[r['p']].add(e)
        enc = {r['id']: r['map_id'] for r in d("SELECT id, map_id FROM dungeonencounter")}
        self.credit_map = {r['c']: enc[r['e']] for r in w("SELECT entry e, creditEntry c FROM instance_encounters "
                                                          "WHERE creditType = 0") if r['e'] in enc}
        self._scripts = None
        self._reader = None
        self._where: Dict[tuple, str] = {}

    def _tables(self):
        w, d = self.db.w, self.db.d
        self.by_ref, self.by_item = defaultdict(list), defaultdict(list)     # reversed loot rows, with chances
        for table in ('creature', 'gameobject', 'item', 'fishing', 'mail', 'pickpocketing', 'skinning', 'spell',
                      'reference'):
            groups = defaultdict(list)
            for r in w(f"SELECT Entry, Item, Reference, Chance, GroupId, MinCount, MaxCount FROM {table}_loot_template"):
                groups[r['Entry']].append(r)
            for entry, rows in groups.items():
                for r, ch in _Loot._group_chances(rows):
                    to = self.by_ref[r['Reference']] if r['Reference'] else self.by_item[r['Item']]
                    to.append((table, entry, min(100.0, ch)))
        self.lootid = {k: defaultdict(list) for k in ('lootid', 'pickpocketloot', 'skinloot')}
        for e, r in self.creature.items():
            for k, m in self.lootid.items():
                if r[k]:
                    m[r[k]].append(e)
        self.go, self.go_loot = {}, defaultdict(list)
        for r in w("SELECT entry, name, type, Data1 FROM gameobject_template"):
            self.go[r['entry']] = r
            if r['type'] in (3, 25) and r['Data1']:
                self.go_loot[r['Data1']].append(r['entry'])
        self.vendors = defaultdict(list)
        for r in w("SELECT entry, item, ExtendedCost x FROM npc_vendor WHERE item > 0"):
            self.vendors[r['item']].append((r['entry'], r['x'], None))
        for r in w("SELECT eventEntry e, guid, item, ExtendedCost x FROM game_event_npc_vendor"):
            if r['e'] not in self.dead_event and r['guid'] in self.vendor_guid:
                self.vendors[r['item']].append((self.vendor_guid[r['guid']], r['x'], self.event[r['e']]))
        self.cost = {r['id']: r for r in d("SELECT * FROM itemextendedcost")}
        # loot (1-12) and vendor (23) conditions that say who or when: team, reputation, progression stage
        self.cond = defaultdict(list)
        for r in w("SELECT SourceTypeOrReferenceId t, SourceGroup g, SourceEntry i, ConditionTypeOrReference c, "
                   "ConditionValue1 v, ConditionValue2 v2 FROM conditions WHERE SourceTypeOrReferenceId IN "
                   "(1, 4, 5, 10, 23) AND NegativeCondition = 0 AND ConditionTypeOrReference IN (5, 6, 8)"):
            self.cond[(r['t'], r['g'], r['i'])].append((r['c'], r['v'], r['v2']))
        self._quests()
        self.trainers = defaultdict(list)
        for r in w("SELECT s.SpellId s, c.CreatureId c, t.Type ty, t.Requirement q, s.MoneyCost m, s.ReqSkillRank rk "
                   "FROM trainer_spell s JOIN trainer t ON t.Id = s.TrainerId "
                   "JOIN creature_default_trainer c ON c.TrainerId = t.Id"):
            for s in {r['s']} | self.teaches.get(r['s'], set()):
                self.trainers[s].append(r)
        self.taught_by = defaultdict(list)                                   # spell -> items that teach it
        self.used_by = defaultdict(list)                                     # spell -> items whose use casts it
        for e, i in self.items.items():
            if i['spellid_1'] in (483, 55884) and i['spelltrigger_2'] == 6:
                self.taught_by[i['spellid_2']].append(e)
            for n in (1, 2, 3):
                s = i[f'spellid_{n}']
                if s > 0 and i[f'spelltrigger_{n}'] == 0:
                    self.used_by[s].append(e)
                    for t in self.teaches.get(s, ()):
                        self.taught_by[t].append(e)
        self.ach = {r['id']: r for r in d("SELECT id, name_enus name, faction FROM achievement")}
        self.ach_item, self.ach_mail = defaultdict(list), defaultdict(list)
        for r in w("SELECT ID, ItemID i, MailTemplateID m FROM achievement_reward"):
            if r['ID'] in self.ach:
                if r['i']:
                    self.ach_item[r['i']].append(r['ID'])
                if r['m']:
                    self.ach_mail[r['m']].append(r['ID'])
        self.season_item = defaultdict(set)
        live = {r['season'] for r in w("SELECT eventEntry e, season FROM game_event_arena_seasons")
                if r['e'] not in self.dead_event}
        for r in w("SELECT a.entry i, g.arena_season s FROM arena_season_reward a JOIN arena_season_reward_group g "
                   "ON g.id = a.group_id WHERE a.type = 'item'"):
            if r['s'] in live:
                self.season_item[r['i']].add(r['s'])

    def _quests(self):
        w = self.db.w
        self.lfg = defaultdict(set)
        names = {r['id']: r['n'] for r in self.db.d("SELECT id, name_enus n FROM lfgdungeons")}
        for r in w("SELECT dungeonId d, firstQuestId a, otherQuestId b FROM lfg_dungeon_rewards"):
            for q in {r['a'], r['b']} - {0}:
                self.lfg[q].add(names.get(r['d'], 'Dungeon Finder'))
        off = {r['entry'] for r in w("SELECT entry FROM disables WHERE sourceType = 1")}
        rew = [f'RewardItem{n}' for n in range(1, 5)] + [f'RewardChoiceItemID{n}' for n in range(1, 7)]
        self.quest = {r['ID']: r for r in w(
            f"SELECT q.ID, q.LogTitle, q.AllowableRaces, IF(q.RewardSpell > 0, q.RewardSpell, "
            f"q.RewardDisplaySpell) RewardSpell, q.Flags, {', '.join('q.' + c for c in rew)}, "
            f"IFNULL(a.AllowableClasses, 0) cls, IFNULL(a.RewardMailTemplateID, 0) mail, "
            f"IFNULL(a.SourceSpellID, 0) src, IFNULL(a.SpecialFlags, 0) sf, q.StartItem, q.QuestSortID, "
            f"IFNULL(a.PrevQuestID, 0) prev "
            f"FROM quest_template q LEFT JOIN quest_template_addon a ON a.ID = q.ID")
            if r['ID'] not in off or r['ID'] in self.lfg}
        self.quest_item, self.quest_mail = defaultdict(set), defaultdict(set)
        self.quest_spell, self.quest_teach = defaultdict(set), defaultdict(set)
        for q, r in self.quest.items():
            for i in {r[c] for c in rew} - {0}:
                self.quest_item[i].add(q)
            if r['StartItem']:
                self.quest_item[r['StartItem']].add(q)
            if r['RewardSpell'] > 0:
                self.quest_spell[r['RewardSpell']].add(q)
                for s in self.teaches.get(r['RewardSpell'], ()):
                    self.quest_teach[s].add(q)
            if r['mail']:
                self.quest_mail[r['mail']].add(q)
        self.starts = defaultdict(list)             # quest -> (kind, entry, event)
        for kind in ('creature', 'gameobject'):
            for r in w(f"SELECT id, quest FROM {kind}_queststarter"):
                self.starts[r['quest']].append((kind, r['id'], None))
            for r in w(f"SELECT eventEntry e, id, quest FROM game_event_{kind}_quest"):
                if r['e'] not in self.dead_event:
                    self.starts[r['quest']].append((kind, r['id'], self.event.get(r['e'])))
        self.season_quest = {r['q']: self.event.get(r['e']) for r in
                             w("SELECT questId q, eventEntry e FROM game_event_seasonal_questrelation")}
        for e, i in self.items.items():
            if i['startquest']:
                self.starts[i['startquest']].append(('item', e, None))

    # ---- places
    def where(self, r: dict) -> str:
        """The zone (or instance) name of one spawn."""
        from lib import rare as rl
        name, kind = self.maps.get(r['map'], ('', 0))
        if kind:
            return name
        for m, a, xs, ys, zs in CITIES:
            if r['map'] == m and xs[0] <= r['x'] <= xs[1] and ys[0] <= r['y'] <= ys[1] and zs[0] <= r['z'] <= zs[1]:
                return self.area[a][1]
        key = (r['map'], int(r['x'] // 16), int(r['y'] // 16))
        if key not in self._where:
            if self._reader is None:
                from lib.terrain_reader import MapHeightReader
                self._reader = MapHeightReader(rl.DATA_MAPS, cache_size=256)
            z = rl.top_zone(self.area, self._reader.get_area(r['map'], r['x'], r['y']))
            self._where[key] = self.area.get(z, (0, name))[1]
        return self._where[key]

    def _script_ids(self) -> set:
        """Every creature / object entry an enum constant or summon call in the core's scripts names."""
        if self._scripts is None:
            ids = set()
            for d in SCRIPT_DIRS:
                for f in (CORE / d).rglob('*'):
                    if f.suffix in ('.cpp', '.h'):
                        t = f.read_text(errors='ignore')
                        ids |= {int(x) for x in re.findall(r'\b\w*(?:NPC|BOSS|CREATURE|GO|MOB|GOB)_\w+\s*=\s*(\d{3,7})\b', t)}
                        for m in re.findall(r'(?:DUNGEON|RAID)_MODE(?:<\w+>)?\(([\d,\s]+)\)', t):
                            ids |= {int(x) for x in re.findall(r'\d{3,7}', m)}
                        ids |= {int(x) for x in re.findall(r'Summon(?:Creature|GameObject)\(\s*(\d{3,7})\b', t)}
            self._scripts = ids
        return self._scripts

    def place(self, kind: str, entry: int, depth: int = 0) -> Optional[dict]:
        """{'zones': [...], 'event': name or None} when the creature / object can be met, else None."""
        spawns = self.spawn[kind].get(entry)
        if spawns:
            ev = {s['event'] for s in spawns}
            seen = {}
            for s in spawns[:400]:
                seen.setdefault(self.where(s), 0)
                seen[self.where(s)] += 1
            return {'zones': sorted(seen, key=lambda z: (-seen[z], z)), 'event': ev.pop() if len(ev) == 1 else None}
        if (kind, entry) in SCRIPT_ZONES:
            return {'zones': [SCRIPT_ZONES[(kind, entry)]], 'event': None}
        if depth > 3:
            return None
        if kind == 'creature':
            if entry in self.base:
                return self.place(kind, self.base[entry], depth + 1)
            if entry in self.credit_map:
                return {'zones': [self.maps[self.credit_map[entry]][0]], 'event': None}
            for s in sorted(self.summons.get(entry, ())):
                p = self.place(kind, s, depth + 1) if s else None
                if p:
                    return p
        if entry in self._script_ids() or (kind == 'creature' and entry in self.summoned):
            return {'zones': [], 'event': None}
        return None

    def npc_side(self, entry: int) -> Optional[str]:
        f = self.ft.get(self.creature[entry]['faction'])
        if not f:
            return None
        a = (f['e'] & 2) or ((f['g'] | f['f']) & 6) == 4
        h = (f['e'] & 4) or ((f['g'] | f['f']) & 6) == 2
        return 'H' if a and not h else 'A' if h and not a else None

    # ---- sources
    def _npc(self, k: str, entry: int, event=None, **more) -> Optional[dict]:
        p = self.place('creature', entry)
        if not p or entry not in self.creature:
            return None
        return {'k': k, 'npc': entry, 'name': self.creature[entry]['name'], 'zones': p['zones'][:MAX_ZONES],
                'event': event or p['event'], 'side': self.npc_side(entry) if k != 'drop' else None, **more}

    def _apply_cond(self, s: dict, conds) -> dict:
        for c, v, v2 in conds:
            if c == 6:
                s['side'] = {469: 'A', 67: 'H'}.get(v, s.get('side'))
            elif c == 5 and v in self.faction:
                s['rep'] = (self.faction[v], next(n for n in range(8) if v2 >> n & 1))
            elif c == 8 and 66000 < v <= 66018:
                s['prog'] = v - 66000
        return s

    def item_rep(self, item: int) -> Optional[tuple]:
        """(faction name, rank) the item asks for, or None."""
        i = self.items[item]
        f = i['RequiredReputationFaction']
        return (self.faction.get(f, '?'), i['RequiredReputationRank']) if f else None

    def _go_summoned(self, go: int, depth: int) -> List[dict]:
        """Sources of an object without a spawn: the quests whose reward spell, or the items whose use, summons it."""
        out = []
        for spell in sorted(self.go_spell.get(go, ())):
            out += [self.quest_source(q, depth) for q in sorted(self.quest_spell.get(spell, ()))]
            for i in self.used_by.get(spell, ()):
                via = self.item(i, depth + 1)
                if via:
                    out.append({'k': 'use', 'item': i, 'name': self.items[i]['name'], 'via': via[:3]})
        return self._unique([s for s in out if s])

    def _price(self, item: int, x: int) -> dict:
        i, c = self.items[item], self.cost.get(x)
        out = {}
        if i['BuyPrice'] > 0 and (not x or i['FlagsExtra'] & 4):
            out['money'] = i['BuyPrice']
        if c:
            out['honor'], out['arena'], out['rating'] = c['honor_points'], c['arena_points'], c['req_arena_rating']
            out['cur'] = [(c[f'req_item_{n}'], c[f'req_item_cost_{n}'],
                           self.items.get(c[f'req_item_{n}'], {}).get('name', '?')) for n in range(1, 6)
                          if c[f'req_item_{n}']]
        return {k: v for k, v in out.items() if v}

    def quest_side(self, q: int) -> Optional[str]:
        """The one side that can take a quest: its own races, else those of the quests it follows on from."""
        seen = set()
        while q in self.quest and q not in seen:
            seen.add(q)
            side = _side(_races(self.quest[q]['AllowableRaces']))
            if side:
                return side
            q = abs(self.quest[q]['prev'])
        return None

    def quest_source(self, q: int, depth: int = 0) -> Optional[dict]:
        r = self.quest.get(q)
        if not r or not r['LogTitle']:
            return None
        s = {'k': 'quest', 'quest': q, 'name': r['LogTitle'], 'side': self.quest_side(q),
             'event': self.season_quest.get(q)}
        if _races(r['AllowableRaces']) not in (ALL_RACES, A, H, 1101, 690):
            s['races'] = _races(r['AllowableRaces'])                # only these races get the quest
        if r['Flags'] & 0x1000:
            s['daily'] = True
        if r['cls']:
            s['classes'] = r['cls'] & ALL_CLASSES
        found = []
        for kind, e, ev in self.starts.get(q, ()):
            if kind == 'item':
                if depth < 3 and e in self.items and self.item(e, depth + 1):
                    v = self.item(e, depth + 1)[0]
                    found.append({'name': self.items[e]['name'], 'zones': v.get('zones') or [], 'event': v.get('event'),
                                  'side': v.get('side')})
                continue
            p = self.place(kind, e)
            if p:
                src = self.creature if kind == 'creature' else self.go
                found.append({'name': src[e]['name'] if e in src else '?', 'zones': p['zones'],
                              'event': ev or p['event'],
                              'side': self.npc_side(e) if kind == 'creature' and e in self.creature else None})
        if not found and q in self.lfg:
            found = [{'name': 'Dungeon Finder: ' + sorted(self.lfg[q])[0], 'zones': [], 'event': None, 'side': None}]
        if not found:
            return None
        s['by'], s['zones'] = found[0]['name'], found[0]['zones'][:MAX_ZONES]
        if not s['zones'] and r['QuestSortID'] in self.area:
            s['zones'] = [self.area[r['QuestSortID']][1]]
        sides = {f['side'] for f in found}
        s['side'] = s['side'] or (sides.pop() if len(sides) == 1 else None)
        events = {f['event'] for f in found}
        s['event'] = s['event'] or (events.pop() if len(events) == 1 else None)
        return s

    def _loot_rows(self, item: int):
        """(table, loot id, chance %, conditions) of every loot table that can give the item, references followed up."""
        code = {'creature': 1, 'gameobject': 4, 'item': 5, 'reference': 10}
        out = {}
        stack = [(t, e, c, self.cond.get((code.get(t, -1), e, item), [])) for t, e, c in self.by_item.get(item, ())]
        seen = set()
        while stack:
            t, e, c, cond = stack.pop()
            if t != 'reference':
                if (t, e) not in out or out[(t, e)][0] < c:
                    out[(t, e)] = (c, cond)
                continue
            if (e, round(c, 4)) in seen:
                continue
            seen.add((e, round(c, 4)))
            stack += [(pt, pe, c * pc / 100.0, cond) for pt, pe, pc in self.by_ref.get(e, ())]
        return [(t, e, c, cond) for (t, e), (c, cond) in out.items()]

    def item(self, item: int, depth: int = 0) -> List[dict]:
        """Every working source of an item."""
        if item in self._memo:
            return self._memo[item]
        if item in self._open or depth > 4 or item not in self.items:
            return []
        self._open.add(item)
        out: List[Optional[dict]] = []
        for npc, x, ev in self.vendors.get(item, ()):
            s = self._npc('vendor', npc, ev, **self._price(item, x))
            if s:
                s['rep'] = self.item_rep(item)
                out.append(self._apply_cond(s, self.cond.get((23, npc, item), ())))
        out += [self.quest_source(q, depth) for q in sorted(self.quest_item.get(item, ()))]
        for a in self.ach_item.get(item, ()):
            out.append(self._ach(a))
        drops: Dict[int, tuple] = {}
        lowest: Dict[int, int] = {}                                          # creature -> easiest mode that drops it
        pools = []                                                           # fishing schools: one source together
        for t, e, c, cond in self._loot_rows(item):
            if t in ('creature', 'pickpocketing', 'skinning'):
                key = {'creature': 'lootid', 'pickpocketing': 'pickpocketloot', 'skinning': 'skinloot'}[t]
                for n in self.lootid[key].get(e, ()):
                    b = self.base.get(n, n)
                    d = next((k for k in (1, 2, 3) if b != n and self.creature[b][f'difficulty_entry_{k}'] == n), 0)
                    lowest[b] = min(d, lowest.get(b, 3))
                    if b not in drops or drops[b][0] < c:
                        drops[b] = (c, cond, t)
            elif t == 'gameobject':
                for g in self.go_loot.get(e, ()):
                    p = self.place('gameobject', g)
                    if p and self.go[g]['type'] == 25:
                        pools.append((c, p['zones']))
                    elif p:
                        out.append(self._apply_cond({'k': 'object', 'go': g, 'name': self.go[g]['name'], 'chance': c,
                                                     'zones': p['zones'][:MAX_ZONES], 'event': p['event']}, cond))
                    else:
                        via = self._go_summoned(g, depth)
                        if via:
                            out.append(self._apply_cond({'k': 'object', 'go': g, 'name': self.go[g]['name'], 'chance': c,
                                                         'zones': via[0].get('zones') or [], 'via': via[:3]}, cond))
            elif t == 'fishing':
                a = self.area.get(e)
                out.append({'k': 'fishing', 'name': 'Fishing', 'zones': [a[1]] if a else [], 'chance': c})
            elif t == 'item' and e in self.items:
                via = self.item(e, depth + 1)
                if via:
                    out.append({'k': 'container', 'item': e, 'name': self.items[e]['name'], 'chance': c, 'via': via[:3],
                                'side': via[0].get('side') if len({v.get('side') for v in via}) == 1 else None,
                                'event': via[0].get('event') if len({v.get('event') for v in via}) == 1 else None})
            elif t == 'mail':
                out += [self.quest_source(q, depth) for q in sorted(self.quest_mail.get(e, ()))]
                out += [self._ach(a) for a in self.ach_mail.get(e, ())]
        if pools:
            zones = {z: 0 for _, zs in pools for z in zs}
            out.append({'k': 'fishing', 'name': 'Fishing schools', 'zones': sorted(zones)[:MAX_ZONES],
                        'chance': max(c for c, _ in pools)})
        got = [(self._npc('drop', n, chance=c, diff=lowest[n], how=t if t != 'creature' else None), c, cond)
               for n, (c, cond, t) in drops.items() if n in self.creature]
        got = [self._apply_cond(s, cond) for s, c, cond in got if s]
        if len({s['name'] for s in got}) > MAX_NPCS:
            zones = defaultdict(int)
            for s in got:
                for z in s['zones'][:1]:
                    zones[z] += 1
            out.append({'k': 'world', 'name': 'World drop', 'count': len(got), 'chance': max(s['chance'] for s in got),
                        'zones': sorted(zones, key=lambda z: (-zones[z], z))[:MAX_ZONES]})
        else:
            out += got
        for s in sorted(self.makes.get(item, ())):
            out += self._made(s, item, depth)
        for e in sorted(self.sai_item.get(item, ())):
            if e in self.creature:
                out.append(self._npc('npc', e))
        if item in SCRIPT_ITEMS:
            i = SCRIPT_ITEMS[item]
            via = self.item(i, depth + 1)
            if via:
                out.append({'k': 'use', 'item': i, 'name': self.items[i]['name'], 'via': via[:3]})
        if self.season_item.get(item):
            out.append({'k': 'arena', 'name': 'Arena season reward'})
        self._open.discard(item)
        out = self._unique([s for s in out if s])
        if any(s['k'] != 'npc' for s in out):
            out = [s for s in out if s['k'] != 'npc']
        if depth == 0:
            self._memo[item] = out
        return out

    def _ach(self, a: int) -> dict:
        r = self.ach[a]
        return {'k': 'achievement', 'ach': a, 'name': r['name'], 'side': {1: 'A', 0: 'H'}.get(r['faction'])}

    def _made(self, spell: int, item: int, depth: int) -> List[dict]:
        """The item is created by a spell: a craft somebody can learn, or the use of an item somebody can get."""
        out = []
        for ln in self.lines.get(spell, ()):
            if ln['skill_line'] in self.profs:
                learn = self.spell(spell, depth + 1)
                if ln['acquire_method'] in (1, 2) or learn:
                    # the skill needed = the recipe item's or the trainer's, not SkillLineAbility's (1 for most)
                    need = [self.items[s['from']]['RequiredSkillRank'] if s.get('from') else s.get('need', 0)
                            for s in learn]
                    out.append({'k': 'craft', 'spell': spell, 'name': self.skill_name[ln['skill_line']],
                                'skill': ln['skill_line'], 'rank': max(ln['min_skill_value'], min(need, default=0)),
                                'via': learn[:3]})
                break
        for i in self.used_by.get(spell, ()):
            if i != item:
                via = self.item(i, depth + 1)
                if via:
                    out.append({'k': 'use', 'item': i, 'name': self.items[i]['name'], 'via': via[:3]})
        for e in sorted(self.sai_cast.get(spell, ())):
            if e in self.creature:
                out.append(self._npc('npc', e))
        out += [self.quest_source(q, depth) for q in sorted(self.quest_spell.get(spell, ()))]
        return [s for s in out if s]

    def spell(self, spell: int, depth: int = 0) -> List[dict]:
        """Every working way to learn a spell; `item` = the teaching item, when there is one."""
        out = []
        for i in sorted(self.taught_by.get(spell, ())):
            it = self.items[i]
            side = 'H' if it['FlagsExtra'] & 1 else 'A' if it['FlagsExtra'] & 2 else _side(_races(it['AllowableRace']))
            for s in self.item(i, depth):
                if side and s.get('side') not in (None, side):
                    continue                    # the other side's vendor or quest: this side's item is no use there
                out.append({**s, 'from': i, 'side': side or s.get('side'), 'rep': self.item_rep(i) or s.get('rep')})
        out += [s for s in (self.quest_source(q, depth) for q in sorted(self.quest_teach.get(spell, ()))) if s]
        train = []
        for r in self.trainers.get(spell, ()):
            s = self._npc('trainer', r['c'], money=r['m']) if r['c'] in self.spawn['creature'] else None
            if s:
                if r['ty'] == 0 and r['q']:
                    s['classes'] = 1 << (r['q'] - 1)
                s['need'] = r['rk']
                train.append(s)
        if len(train) > MAX_NPCS:                                   # any trainer of the class or craft: one source
            side = {s['side'] for s in train} - {None}
            cls = train[0].get('classes')
            train = [{'k': 'trainer', 'name': 'Class trainer' if cls else 'Trainer', 'classes': cls, 'need': train[0]['need'],
                      'side': side.pop() if len(side) == 1 else None, 'money': train[0]['money'], 'count': len(train)}]
        out += train
        if spell in SCRIPTED:
            out.append(dict(SCRIPTED[spell]))
        return self._unique(out)

    @staticmethod
    def _unique(rows: List[dict]) -> List[dict]:
        seen, out = set(), []
        for s in rows:
            key = (s['k'], s['name'], tuple(s.get('zones') or ()), s.get('side'), s.get('from'), s.get('event'),
                   s.get('money'), str(s.get('cur')), s.get('honor'), s.get('by'), s.get('races'), s.get('classes'),
                   s.get('rep'))
            if key not in seen:
                seen.add(key)
                out.append(s)
        return sorted(out, key=lambda s: -s.get('chance', 101))     # sure sources first, then the best drop chance


def _retail_csv(table: str) -> List[dict]:
    """A retail DB2 table from wago.tools, fetched once and kept as csv (delete the file to refresh it)."""
    f = RETAIL_DIR / f'{table}.csv'
    if not f.exists():
        from lib import retail
        rows = list(retail._csv(table))
        f.parent.mkdir(parents=True, exist_ok=True)
        with open(f, 'w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    with open(f, newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


def _flavour() -> Dict[str, Dict[int, str]]:
    """Retail flavour text by spell id (mounts, companions). Retail only: a custom mount has none."""
    out = {'mount': {}, 'companion': {}}
    for kind, table, col in (('mount', 'Mount', 'SourceSpellID'), ('companion', 'BattlePetSpecies', 'SummonSpellID')):
        for r in _retail_csv(table):
            if r['Description_lang'] and int(r[col] or 0):
                out[kind][int(r[col])] = r['Description_lang'].replace('\r', '').strip()
    return out


def _auth(sql: str):
    from commands.sql import AUTH_DB_NAME, run_mysql_query
    ok, out = run_mysql_query(sql, AUTH_DB_NAME)
    if not ok:
        raise RuntimeError(f'auth query failed: {out}')
    return [[int(x) for x in l.split('\t')] for l in (out or '').split('\n')[1:] if l]


def _share_mask(m: int) -> int:
    return A if m == 1101 else H if m == 690 else _races(m)


def collect() -> dict:
    """{'mount': [entry...], 'companion': [...], 'tabard': [...], 'missing': [(kind, id, name, item ids)]}"""
    db = _Db()
    src = Sources(db)
    text = _flavour()
    mount_gate = {r[0]: r[1:] for r in _auth("SELECT spell_id, allowable_race, allowable_class, required_level, "
                                             "required_skill, required_skill_rank FROM account_bound_mount_template")}
    pet_gate = {r[0]: r[1] for r in _auth("SELECT spell_id, allowable_race FROM account_bound_companion_template")}
    twins = {}
    for a, h in _auth("SELECT alliance_id, horde_id FROM account_bound_factionchange_spells"):
        twins[a], twins[h] = h, a
    minipet = {r['id'] for r in db.d("SELECT id FROM summonproperties WHERE title = 5")}
    display = {}
    for r in db.w("SELECT CreatureID c, CreatureDisplayID d FROM creature_template_model ORDER BY CreatureID, Idx DESC"):
        display[r['c']] = r['d']
    icon = {r['id']: r['i'] for r in db.d("SELECT id, icon_1 i FROM itemdisplayinfo")}
    learn = set(src.taught_by) | set(src.quest_teach) | set(src.trainers) | set(SCRIPTED)
    out = {k: [] for k in KINDS}
    out['missing'] = []

    def item_gate(ids):
        rs = cs = 0
        for i in ids:
            it = src.items[i]
            m = _races(it['AllowableRace'])
            rs |= m & H if it['FlagsExtra'] & 1 else m & A if it['FlagsExtra'] & 2 else m
            cs |= it['AllowableClass'] & ALL_CLASSES if it['AllowableClass'] > 0 else ALL_CLASSES
        return rs or ALL_RACES, cs or ALL_CLASSES

    for sid in sorted(learn & set(src.spells)):
        s = src.spells[sid]
        eff = {n: (s[f'effect_{n}'], s[f'effect_apply_aura_name_{n}']) for n in (1, 2, 3)}
        lines = {r['skill_line'] for r in src.lines.get(sid, ())}
        ride = [n for n in eff if eff[n][1] == 78]
        summon = [n for n in eff if eff[n][0] == 28]
        if ride or SKILL_MOUNT in lines:
            kind, npc = 'mount', s[f'effect_misc_value_a_{ride[0]}'] if ride else 0
        elif SKILL_PET in lines or any(s[f'effect_misc_value_b_{n}'] in minipet for n in summon):
            kind, npc = 'companion', s[f'effect_misc_value_a_{summon[0]}'] if summon else 0
        else:
            continue
        sources = src.spell(sid)
        if not sources:
            out['missing'].append((kind, sid, s['name'], src.taught_by.get(sid, [])))
            continue
        items = sorted({x['from'] for x in sources if x.get('from')})
        races, classes = item_gate(items)
        e = {'id': sid, 'name': s['name'], 'icon': src.icons.get(s['spell_icon_id'], ''), 'npc': npc,
             'display': display.get(npc, 0), 'items': items, 'desc': text[kind].get(sid, ''), 'src': sources}
        its = [src.items[i] for i in items]
        if kind == 'mount':
            e['fly'] = any(a in (206, 207, 208, 209, 210, 211) for _, a in eff.values())
            if sid in mount_gate:
                r, c, lvl, skill, rank = mount_gate[sid]
                races, classes = _share_mask(r), c & ALL_CLASSES or ALL_CLASSES
                e.update(level=lvl, skill=skill, rank=rank)
            else:
                e['unshared'] = True
                e['level'] = min((i['RequiredLevel'] for i in its), default=0)
                if its and its[0]['RequiredSkill']:
                    e.update(skill=its[0]['RequiredSkill'], rank=min(i['RequiredSkillRank'] for i in its))
        elif sid in pet_gate:
            races = _share_mask(pet_gate[sid])
        else:
            e['unshared'] = True
        for x in sources:
            if x['k'] == 'racial':
                races = x['races']
        e.update(races=races, classes=classes, twin=twins.get(sid, 0))
        out[kind].append(e)

    for iid, it in sorted(src.items.items()):
        if it['InventoryType'] != 19:
            continue
        races, classes = item_gate([iid])
        side = _side(races)
        sources = [{**x, 'side': side or x.get('side')} for x in src.item(iid)
                   if not side or x.get('side') in (None, side)]
        if not sources:
            out['missing'].append(('tabard', iid, it['name'], [iid]))
            continue
        e = {'id': iid, 'name': it['name'], 'icon': icon.get(it['displayid']) or '', 'q': it['Quality'],
             'display': it['displayid'], 'races': races, 'classes': classes, 'level': it['RequiredLevel'],
             'src': sources}
        rep = src.item_rep(iid)
        if rep:
            e['rep'] = rep
            e['src'] = [{**x, 'rep': None} if x.get('rep') == rep else x for x in sources]
        out['tabard'].append(e)
    for k in KINDS:
        out[k].sort(key=lambda e: (e['name'].lower(), e['id']))
    return out


# ---- output
RANKS = ('Hated', 'Hostile', 'Unfriendly', 'Neutral', 'Friendly', 'Honored', 'Revered', 'Exalted')


def _mask_text(mask: int, names: Dict[int, str]) -> str:
    return ', '.join(n for b, n in names.items() if mask & b)


RACE = {1: 'Human', 2: 'Orc', 4: 'Dwarf', 8: 'Night Elf', 16: 'Undead', 32: 'Tauren', 64: 'Gnome', 128: 'Troll',
        256: 'Goblin', 512: 'Blood Elf', 1024: 'Draenei', 2048: 'Worgen'}
CLASS = {1: 'Warrior', 2: 'Paladin', 4: 'Hunter', 8: 'Rogue', 16: 'Priest', 32: 'Death Knight', 64: 'Shaman',
         128: 'Mage', 256: 'Warlock', 1024: 'Druid'}


def describe_source(s: dict) -> str:
    """One source as a line of plain text."""
    bits = [f"{s['k']}: {s['name']}"]
    ident = next((f'{k} {s[k]}' for k in ('npc', 'go', 'quest', 'ach', 'item', 'spell') if s.get(k)), '')
    if ident:
        bits[0] += f' ({ident})'
    if s.get('by'):
        bits.append(f"from {s['by']}")
    if s.get('zones'):
        bits.append('in ' + ', '.join(s['zones']))
    bits += [{'A': 'Alliance', 'H': 'Horde'}[s['side']]] if s.get('side') else []
    bits += [_mask_text(s['races'], RACE) + ' only'] if s.get('races') else []
    bits += [f"event {s['event']}"] if s.get('event') else []
    bits += [f"{s['chance']:.3g}%"] if s.get('chance') else []
    bits += [f"from difficulty {s['diff']} up"] if s.get('diff') else []
    bits += [f"{s['money'] / 10000:g}g"] if s.get('money') else []
    bits += [f'{s[k]} {k}' for k in ('honor', 'arena', 'rating') if s.get(k)]
    bits += [f'{n} x {nm}' for _, n, nm in s.get('cur', ())]
    bits += [f"{s['rep'][0]} {RANKS[s['rep'][1]]}"] if s.get('rep') else []
    bits += [f"skill {s['rank']}"] if s.get('rank') else []
    bits += [f"progression {s['prog']}"] if s.get('prog') else []
    bits += [f"teaching item {s['from']}"] if s.get('from') else []
    text = '; '.join(bits)
    if s.get('via'):
        text += ' <- ' + ' | '.join(describe_source(v) for v in s['via'])
    return text


def describe(kind: str, e: dict) -> List[str]:
    """An entry as plain text, for checking it against the databases."""
    who = 'everyone' if e['races'] == ALL_RACES else {A: 'Alliance', H: 'Horde'}.get(e['races']) or _mask_text(e['races'], RACE)
    if e['classes'] != ALL_CLASSES:
        who += ', ' + _mask_text(e['classes'], CLASS)
    need = [f"level {e['level']}"] if e.get('level') else []
    need += [f"skill {e['skill']} at {e['rank']}"] if e.get('skill') else []
    need += [f"{e['rep'][0]} {RANKS[e['rep'][1]]}"] if e.get('rep') else []
    return [f"{kind} {e['id']} {e['name']}: {who}" + (f" ({', '.join(need)})" if need else '')] + \
           ['  ' + describe_source(s) for s in e['src']]


SRC_KEYS = ('npc', 'go', 'quest', 'ach', 'item', 'spell', 'skill', 'rank', 'from', 'side', 'races', 'classes', 'event', 'prog',
            'daily', 'by', 'count', 'diff', 'money', 'honor', 'arena', 'rating', 'how')
ENTRY_KEYS = ('icon', 'q', 'npc', 'display', 'level', 'skill', 'rank', 'twin', 'fly', 'unshared', 'desc')


def _val(v) -> str:
    if v is True:
        return 'true'
    return _lua_str(v) if isinstance(v, str) else str(v)


def _src_lua(s: dict) -> str:
    p = [f'k = "{s["k"]}"', f'name = {_lua_str(s["name"])}']
    if s.get('zones'):
        p.append('zones = { ' + ', '.join(_lua_str(z) for z in s['zones']) + ' }')
    p += [f'{k if k != "from" else "teach"} = {_val(s[k])}' for k in SRC_KEYS if s.get(k)]
    if s.get('chance'):
        p.append('chance = ' + format(float(format(s['chance'], '.3g')), 'g'))
    if s.get('rep'):
        p.append(f'rep = {{ {_lua_str(s["rep"][0])}, {s["rep"][1]} }}')
    if s.get('cur'):
        p.append('cur = { ' + ', '.join(f'{{ {i}, {n}, {_lua_str(nm)} }}' for i, n, nm in s['cur']) + ' }')
    if s.get('via'):
        p.append('via = { ' + ', '.join(_src_lua(v) for v in s['via']) + ' }')
    return '{ ' + ', '.join(p) + ' }'


def to_lua(data: dict) -> str:
    out = ['-- GENERATED by `zep build collections` (cli/lib/collections_data.py) from the live databases - do not edit.',
           '-- ACF-251: every mount, companion and tabard obtainable here. Lists are in name order.',
           '-- entry: id (spell; tabard = item), name, icon, items = teaching items, npc / display = 3D model, desc,',
           '--   races / classes = bit masks of who can use it (left out = everyone), level, skill + rank, fly,',
           '--   rep = { faction, rank 0-7 } (tabards; a mount or companion has it on the source), twin = the other faction\'s version, unshared = not on the account share list',
           '-- src: k = vendor quest drop world object fishing container use craft trainer achievement npc arena racial,',
           '--   name, zones, side "A"/"H", races / classes, event, chance %, money (copper), honor, arena, cur = { {item, count, name} },',
           '--   diff = easiest mode that drops it, 1-3, when not the first (5-man: Heroic, Mythic; raid: 25, 10H, 25H),',
           '--   by = quest giver, teach = item it gives, rep = { faction, rank } that item needs, prog = progression stage needed,',
           '--   via = sources of the container, or the quest / item that makes the object appear',
           'ZepCollectionsData = {']
    for kind in KINDS:
        out.append(f'\t{kind} = {{')
        for e in data[kind]:
            p = [f'id = {e["id"]}', f'name = {_lua_str(e["name"])}']
            p += [f'{k} = {_val(e[k])}' for k in ENTRY_KEYS if e.get(k)]
            if e['races'] != ALL_RACES:
                p.append(f'races = {e["races"]}')
            if e['classes'] != ALL_CLASSES:
                p.append(f'classes = {e["classes"]}')
            if e.get('items'):
                p.append('items = { ' + ', '.join(map(str, e['items'])) + ' }')
            if e.get('rep'):
                p.append(f'rep = {{ {_lua_str(e["rep"][0])}, {e["rep"][1]} }}')
            out.append('\t\t{ ' + ', '.join(p) + ',\n\t\t\tsrc = {')
            out += [f'\t\t\t\t{_src_lua(s)},' for s in e['src']]
            out.append('\t\t\t} },')
        out.append('\t},')
    out += ['};', '']
    return '\n'.join(out)


def write(zpak_dir: Path, data: Optional[dict] = None) -> dict:
    """Write ZepCollectionsData.lua into the zpak (source- and parsed-assets); returns counts."""
    data = data or collect()
    text = to_lua(data)
    for path in (Path(zpak_dir) / 'mpq' / 'source-assets' / DATA_REL,
                 Path(zpak_dir) / 'mpq' / 'parsed-assets' / Path(*(p.upper() for p in DATA_REL.parts))):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    return {**{k: len(data[k]) for k in KINDS}, 'missing': len(data['missing']), 'bytes': len(text)}
