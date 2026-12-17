"""Per-option trainer check for a multi-trainer NPC (ACI-552, ACF-219 Track A).

Our core (ACI-552) reads gossip_menu_option.ActionMenuID on an OptionType-5 (TRAINER) option
as the `trainer`.Id to list; 0, or an id with no `trainer` row, = the creature's
creature_default_trainer. This drives a running agent-wow instance: gossip hello -> select
each trainer option -> read the SMSG_TRAINER_LIST that comes back from the instance's play.log
(debug log, `bytes=`), and says which trainer profile that packet is.

SMSG_TRAINER_LIST = guid(8) + type(4) + count(4) + count x 38 + greeting + NUL, so the spell
count follows from the byte size once the greeting is known. Trainer::SendSpells drops spells
that do not fit the player's class/race (IsSpellFitByClassAndRace), so the observed count can be
below the trainer's row count: a profile "matches" when its greeting gives a whole count no larger
than its rows. The expected profile should be among the matches; the default trainer should not.
"""
from __future__ import annotations

import json
import re
import time
import urllib.request
from pathlib import Path

from commands.sql import run_mysql_query


def _rows(sql: str) -> list[list[str]]:
    ok, out = run_mysql_query(sql)
    if not ok:
        raise RuntimeError(out)
    lines = [l for l in (out or '').split('\n') if l]
    return [l.split('\t') for l in lines[1:]]


def creature_options(entry: int, menu: int | None = None) -> dict:
    """Menu (the NPC's own, or `menu`), default trainer and the TRAINER options with the
    profile each should open."""
    r = _rows(f"SELECT c.gossip_menu_id, IFNULL(d.TrainerId,0) FROM creature_template c "
              f"LEFT JOIN creature_default_trainer d ON d.CreatureId=c.entry WHERE c.entry={int(entry)}")
    if not r:
        raise RuntimeError(f'creature {entry} not found')
    menu, default = (menu or int(r[0][0])), int(r[0][1])
    opts = []
    for oid, text, amid, exists in _rows(
            f"SELECT o.OptionID, o.OptionText, o.ActionMenuID, "
            f"(SELECT COUNT(*) FROM trainer t WHERE t.Id=o.ActionMenuID) "
            f"FROM gossip_menu_option o WHERE o.MenuID={menu} AND o.OptionType=5 ORDER BY o.OptionID"):
        tid = int(amid) if int(amid) and int(exists) else default
        opts.append({'option': int(oid), 'text': text, 'trainer': tid})
    return {'menu': menu, 'default': default, 'options': opts}


def trainer_profiles(ids) -> dict:
    """trainer id -> {'rows': n, 'greeting': str}."""
    ids = sorted({int(i) for i in ids if int(i)})
    if not ids:
        return {}
    out = {}
    for tid, greet, n in _rows(
            "SELECT t.Id, t.Greeting, (SELECT COUNT(*) FROM trainer_spell s WHERE s.TrainerId=t.Id) "
            f"FROM trainer t WHERE t.Id IN ({','.join(map(str, ids))})"):
        out[int(tid)] = {'rows': int(n), 'greeting': '' if greet == 'NULL' else greet}
    return out


def observed_count(nbytes: int, greeting: str) -> float:
    return (nbytes - 16 - len(greeting.encode('utf-8')) - 1) / 38.0


class Bot:
    def __init__(self, inst: Path):
        self.inst = Path(inst)
        cfg = (self.inst / 'config.yaml').read_text()
        m = re.search(r'worldrpc:\s*\n\s*host:\s*\S+\s*\n\s*port:\s*(\d+)', cfg)
        if not m:
            raise RuntimeError(f'no worldrpc port in {inst}/config.yaml')
        self.url = f'http://127.0.0.1:{m.group(1)}/rpc'
        self.log = self.inst / 'play.log'

    def call(self, method: str, params: dict | None = None) -> dict:
        body = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params or {}}).encode()
        req = urllib.request.Request(self.url, body, {'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=40) as fh:
            d = json.loads(fh.read())
        if 'error' in d:
            raise RuntimeError(f"{method}: {d['error']}")
        return d.get('result', {})

    def log_size(self) -> int:
        return self.log.stat().st_size

    def trainer_list_bytes(self, since: int, wait: float = 4.0) -> int | None:
        """Byte size of the first SMSG_TRAINER_LIST read after log offset `since`."""
        end = time.time() + wait
        while time.time() < end:
            with self.log.open('rb') as fh:
                fh.seek(since)
                for line in fh.read().decode('utf-8', 'replace').splitlines():
                    if 'direction=read' in line and 'opcode_label=SMSG_TRAINER_LIST ' in line:
                        return int(re.search(r'bytes=(\d+)', line).group(1))
            time.sleep(0.3)
        return None


def check(inst: Path, entry: int, options=None, via=()) -> list[dict]:
    """Select each TRAINER option of `entry` on the bot in `inst`; one result per option.
    `via` = OptionIDs to click from the root menu first to reach a sub-menu (Train-a-Tron)."""
    root = creature_options(entry)['menu']
    sub = None
    if via:
        sub = root
        for v in via:
            sub = int(_rows(f"SELECT ActionMenuID FROM gossip_menu_option WHERE MenuID={sub} AND OptionID={int(v)}")[0][0])
    info = creature_options(entry, sub)
    opts = [o for o in info['options'] if options is None or o['option'] in options]
    profiles = trainer_profiles([o['trainer'] for o in opts] + [info['default']])
    bot = Bot(inst)
    results = []
    for o in opts:
        menu = bot.call('interact.gossip_hello', {'entry': entry})
        for v in via:
            menu = bot.call('interact.gossip_select', {'target': {'entry': entry},
                                                       'menu_id': menu.get('menuId', root), 'option': v})
        since = bot.log_size()
        bot.call('interact.gossip_select', {'target': {'entry': entry},
                                            'menu_id': menu.get('menuId', info['menu']),
                                            'option': o['option']})
        nbytes = bot.trainer_list_bytes(since)
        res = dict(o, bytes=nbytes, matches=[])
        if nbytes is not None:
            for tid, p in profiles.items():
                n = observed_count(nbytes, p['greeting'])
                if n.is_integer() and 0 <= n <= p['rows']:
                    res['matches'].append((tid, int(n), p['rows']))
        exp = any(t == o['trainer'] for t, _, _ in res['matches'])
        # the default list matching in full means the core ignored the option (the bug)
        dflt = any(t == info['default'] and n == rows for t, n, rows in res['matches'])
        res['ok'] = exp and (o['trainer'] == info['default'] or not dflt)
        results.append(res)
    return results
