"""Delete a game account, its characters and everything they own (see `zep world account delete`).

Works on the databases, as `account create` does, and clears what AccountMgr::DeleteAccount and Player::DeleteFromDB
clear, plus our own tables. Tables named character_* or zep_* with a `guid` column are found at run time, so a new
per-character table needs no change here.
"""
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

from commands.sql import DB_HOST, DB_PORT, DB_ROOT_PASS, DB_ROOT_USER, run_mysql_query_as_root

AUTH, CHARS, BOTS, VAULT = 'acore_auth', 'acore_characters', 'acore_playerbots', 'item_vault'
BACKUPS = Path('/workspace/project/logs/account-delete')

BY_ACCOUNT = [
    (CHARS, 'account_data', 'accountId'), (CHARS, 'account_tutorial', 'accountId'),
    (CHARS, 'account_achievement', 'account'), (CHARS, 'account_instance_times', 'accountId'),
    (CHARS, 'custom_reagent_bank_account', 'account_id'),
    (BOTS, 'playerbots_account_keys', 'account_id'), (BOTS, 'playerbots_account_type', 'account_id'),
    (BOTS, 'playerbots_account_links', 'account_id'), (BOTS, 'playerbots_account_links', 'linked_account_id'),
    (AUTH, 'account_bound_companions', 'account_id'), (AUTH, 'account_bound_heirlooms', 'account_id'),
    (AUTH, 'account_bound_mounts', 'account_id'), (AUTH, 'rbac_account_permissions', 'accountId'),
    (AUTH, 'account_access', 'id'), (AUTH, 'account_banned', 'id'), (AUTH, 'account_muted', 'guid'),
    (AUTH, 'realmcharacters', 'acctid'), (AUTH, 'account', 'id'),
]
BY_PET = [('pet_aura', 'guid'), ('pet_spell', 'guid'), ('pet_spell_cooldown', 'guid')]
BY_ITEM = [('item_soulbound_trade_data', 'itemGuid'), ('item_loot_storage', 'containerGUID')]
BY_CHAR = [
    ('character_pet', 'owner'), ('character_pet_declinedname', 'owner'), ('character_social', 'friend'),
    ('corpse', 'guid'), ('battleground_deserters', 'guid'), ('group_member', 'memberGuid'), ('lfg_data', 'guid'),
    ('gm_ticket', 'playerGuid'), ('petition', 'ownerguid'), ('petition_sign', 'ownerguid'),
    ('petition_sign', 'playerguid'), ('item_refund_instance', 'player_guid'), ('recovery_item', 'Guid'),
    ('mail_items', 'receiver'), ('mail', 'receiver'), ('mail_server_character', 'guid'),
    ('item_instance', 'owner_guid'),
]


class Refused(Exception):
    pass


def rows(sql, db=AUTH):
    ok, out = run_mysql_query_as_root(sql, db)
    if not ok:
        raise RuntimeError(out)
    lines = [l.split('\t') for l in out.splitlines()]
    return [dict(zip(lines[0], l)) for l in lines[1:]] if lines else []


def look(name):
    """(account row, character rows) for one exact account name."""
    if not re.fullmatch(r'[A-Za-z0-9_.@-]{1,32}', name):
        raise Refused(f'not an account name: {name!r}')
    acc = rows(f"SELECT a.id, a.username, a.online, a.joindate, IFNULL(a.last_login, '') last_login, "
               f"(SELECT IFNULL(MAX(gmlevel), 0) FROM account_access x WHERE x.id = a.id) gm "
               f"FROM account a WHERE a.username = '{name.upper()}'")
    if len(acc) != 1:
        raise Refused(f'no account named {name.upper()}')
    chars = rows(f"SELECT guid, name, level, online, totaltime FROM characters WHERE account = {int(acc[0]['id'])} "
                 f"OR deleteInfos_Account = {int(acc[0]['id'])} ORDER BY guid", CHARS)
    return acc[0], chars


def refuse_if_needed(acc, chars, logged_in=False):
    """Raises Refused for everything a plain delete would leave broken, or that looks like a real player."""
    aid, ids = int(acc['id']), ','.join(c['guid'] for c in chars) or '0'
    if acc['online'] != '0' or any(c['online'] != '0' for c in chars):
        raise Refused('the account or one of its characters is online')
    if acc['gm'] != '0':
        raise Refused(f"a GM account (level {acc['gm']})")
    if acc['last_login'] and not logged_in:
        raise Refused(f"somebody logged in on it ({acc['last_login']}); --logged-in if that is right")
    n = rows(f"SELECT (SELECT COUNT(*) FROM guild WHERE leaderguid IN ({ids})) lead_, "
             f"(SELECT COUNT(*) FROM guild_member WHERE guid IN ({ids})) guild_, "
             f"(SELECT COUNT(*) FROM arena_team_member WHERE guid IN ({ids})) arena, "
             f"(SELECT COUNT(*) FROM auctionhouse WHERE itemowner IN ({ids}) OR buyguid IN ({ids})) auction, "
             f"(SELECT COUNT(*) FROM mail WHERE receiver IN ({ids}) AND messageType = 0 AND sender NOT IN ({ids}) "
             f"AND sender IN (SELECT guid FROM characters) AND (has_items OR money OR cod)) mail_, "
             f"(SELECT COUNT(*) FROM {VAULT}.storage WHERE account_id = {aid}) vault", CHARS)[0]
    for k, why in (('lead_', 'leads a guild'), ('guild_', 'is in a guild'), ('arena', 'is in an arena team'),
                   ('auction', 'has an auction or a bid'), ('mail_', 'holds mail with items or money from a player')):
        if n[k] != '0':
            raise Refused(f'one of its characters {why}: settle that in game first')
    if n['vault'] != '0':
        raise Refused('its Item Vault is not empty')


def targets(acc, chars):
    """[(database, table, condition)] in delete order: children first, the account last."""
    aid, ids = int(acc['id']), ','.join(str(int(c['guid'])) for c in chars)
    there = {(r['s'], r['t'].lower()): r['t'] for r in rows(
        "SELECT table_schema s, table_name t FROM information_schema.tables WHERE table_type = 'BASE TABLE' "
        f"AND table_schema IN ('{AUTH}', '{CHARS}', '{BOTS}')")}
    out = []
    if ids:
        pets = ','.join(r['id'] for r in rows(f'SELECT id FROM character_pet WHERE owner IN ({ids})', CHARS))
        if pets:
            out += [(CHARS, t, f'{c} IN ({pets})') for t, c in BY_PET]
        out += [(CHARS, t, f'{c} IN (SELECT guid FROM {CHARS}.item_instance WHERE owner_guid IN ({ids}))')
                for t, c in BY_ITEM]
        found = rows("SELECT table_name t FROM information_schema.columns WHERE table_schema = "
                     f"'{CHARS}' AND column_name = 'guid' AND (table_name LIKE 'character\\_%' "
                     "OR table_name LIKE 'zep\\_%') ORDER BY 1")
        out += [(CHARS, r['t'], f'guid IN ({ids})') for r in found]
        out += [(CHARS, t, f'{c} IN ({ids})') for t, c in BY_CHAR]
        out += [(BOTS, 'playerbots_random_bots', f'bot IN ({ids})'), (BOTS, 'playerbots_db_store', f'guid IN ({ids})'),
                (BOTS, 'playerbots_guild_tasks', f'owner IN ({ids})'), (CHARS, 'characters', f'guid IN ({ids})')]
    out += [(d, t, f'{c} = {aid}') for d, t, c in BY_ACCOUNT]
    return [t for t in out if (t[0], t[1].lower()) in there]


def counts(tgt):
    sql = ' UNION ALL '.join(f'SELECT {i} i, COUNT(*) n FROM {d}.{t} WHERE {c}' for i, (d, t, c) in enumerate(tgt))
    got = {int(r['i']): int(r['n']) for r in rows(sql)}
    return [got[i] for i in range(len(tgt))]


def backup(acc, tgt):
    """The rows as INSERTs, one file. Holds the login verifier: readable by us only."""
    BACKUPS.mkdir(parents=True, exist_ok=True)
    path = BACKUPS / f"{acc['username']}-{acc['id']}-{time.strftime('%Y%m%d-%H%M%S')}.sql"
    fd, cnf = tempfile.mkstemp(suffix='.cnf')
    try:
        with os.fdopen(fd, 'w') as f:
            f.write(f'[client]\nuser={DB_ROOT_USER}\npassword={DB_ROOT_PASS}\nhost={DB_HOST}\nport={DB_PORT}\n')
        with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as out:
            out.write('SET NAMES utf8mb4; SET foreign_key_checks = 0;\n')    # the account row comes last
            for d, t, c in tgt:
                out.write(f'USE {d};\n')
                out.flush()
                r = subprocess.run(['mysqldump', f'--defaults-extra-file={cnf}', '--no-create-info', '--compact',
                                    '--complete-insert', '--hex-blob', '--single-transaction', '--no-tablespaces', '--skip-tz-utc',
                                    f'--where={c}', d, t], stdout=out, stderr=subprocess.PIPE, text=True)
                if r.returncode:
                    raise RuntimeError(f'backup of {d}.{t} failed, nothing deleted: {r.stderr[-300:]}')
    finally:
        os.unlink(cnf)
    return path


def delete(acc, chars, logged_in=False):
    """Backs up, deletes in one transaction, counts again. Returns (backup path, {db.table: rows})."""
    tgt = targets(acc, chars)
    full = [(t, n) for t, n in zip(tgt, counts(tgt)) if n]
    path = backup(acc, [t for t, _ in full])
    now, now_chars = look(acc['username'])              # somebody may have logged in during the backup
    if now['id'] != acc['id'] or [c['guid'] for c in now_chars] != [c['guid'] for c in chars]:
        raise Refused('the account changed meanwhile, nothing deleted')
    refuse_if_needed(now, now_chars, logged_in)
    sql = 'START TRANSACTION; ' + ' '.join(f'DELETE FROM {d}.{t} WHERE {c};' for (d, t, c), _ in full) + ' COMMIT;'
    rows(sql)
    left = [t for t, n in zip(tgt, counts(tgt)) if n]
    if left:
        raise RuntimeError(f'rows left in {left}; backup: {path}')
    done = {}
    for (d, t, _), n in full:
        done[f'{d}.{t}'] = done.get(f'{d}.{t}', 0) + n
    return path, done
