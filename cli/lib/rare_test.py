"""ACF-219 Track A test of one generated rare (ACF-244): find -> kill -> loot -> item quest -> turn in.

Drives a running agent-wow session (account ZEPPKT, RPC port AGENT_WOW_RPC_PORT, default 8086) with the
F-094 runner's movement/combat helpers. Steps, each a PASS/FAIL line:
  1. find the rare: camp = visit its spawn spots nearest-first (one of them is live: pool max 1);
     roaming = walk its patrol forward, then back, until it is in sight; then watch it move (patrol).
  2. kill it; 3. loot: this side's starter in bags, the OTHER side's never (conditions TEAM);
  4. accept the quest from the item (CMSG_QUESTGIVER_ACCEPT_QUEST with the item guid) -> complete;
  5. turn in at this side's hub NPC: the character is moved there offline (logout, UPDATE characters,
     login) - Freewind Post sits on a lift the navmesh cannot ride - then reward + item taken.
A rare dies once per test (respawn 3-5 h, the bot is not a GM): test each rare on ONE side and spread
the sides over the zone's rares.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

CRAFT = Path(__file__).resolve().parents[2]
RUN = CRAFT.parent / 'Zeppelin-Tools/agent-wow-run'
BIN = CRAFT.parent / 'Zeppelin-Tools/agent-wow/bin/agent-wow'


INSTANCES = CRAFT.parent / 'Zeppelin-Tools/agent-wow-f244'
PORT_BASE = 8170
RACE = {'A': 'nightelf', 'H': 'tauren'}
LEVEL = 50   # a camp/harpy pack plus the 2.25x-health rare killed level-34, -38 and -42 warriors; loot and the item quest ignore level


def _auth_modify(q):
    subprocess.run([sys.executable, '-m', 'cli.zep', 'world', 'sql', 'modify', q, '-d', 'auth'],
                   cwd=CRAFT, check=True, capture_output=True, text=True)


def gm(text, log=print):
    """A GM command from the test bot (chat module); returns the server's system lines."""
    tq = _tq()
    r = tq.call('chat.say', text=text)
    return [x.get('text', '') for x in r.get('replies', [])]


def respawn_dead(entry, log=print):
    """`.respawn creature guid` every spawn of the rare still on a respawn timer. A pooled rare
    re-rolls its spot (the find step still tests the pool); a lone spawn comes back in place."""
    tq = _tq()
    rows = tq.sql(f"SELECT r.guid FROM creature_respawn r WHERE r.respawnTime > UNIX_TIMESTAMP() AND r.guid IN "
               f"({','.join(x['guid'] for x in tq.sql(f'SELECT guid FROM creature WHERE id={entry}'))})",
               'characters')
    for r in rows:
        out = gm(f".respawn creature guid {r['guid']}", log=log)
        log(f"    respawned spawn {r['guid']}: {' | '.join(out)[:120]}")
    if rows:
        time.sleep(6)
    return len(rows)


# Bambina's Vengeance: +2000% damage done (stock aura). Cycling the zone means killing rares a naked test warrior
# barely scratches (Gravewing took 7 x 25 s). Worn for the tested kill too (re-applied each try: a revive strips it):
# ungeared test chars died to Crystalsong elites; the test proves spawn, loot and quest, not balance.
CYCLE_BUFF = 48869
# Death Touch: instant, 50,000 yd range, kills any unit. How the cycle kills the rares that are NOT under test: a melee
# chase never landed on a fast swimmer (Rippa ~8 yd/s: 353 of 354 samples at full health, ACI-610) and even at 4x run
# speed it took 7 tries. Learned for the cycle only, unlearned before the rare under test is played.
CYCLE_KILL = 5


ZONE_PTS = []   # (x, y, z) of every rare spot/path point in the zone under test: set by run()


def go_near(x, y, map_id, log=print):
    """`.go xyz` with a height: the z of the zone plan's nearest rare point. Without z the server picks the top
    surface, and in Crystalsong that is Dalaran's floor 500 yd above the forest (rare out of sight)."""
    if ZONE_PTS:
        p = min(ZONE_PTS, key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)
        if (p[0] - x) ** 2 + (p[1] - y) ** 2 < 150 ** 2:
            return gm(f".go xyz {x:.1f} {y:.1f} {p[2] + 2:.1f} {map_id}", log=log)
    return gm(f".go xyz {x:.1f} {y:.1f} {map_id}", log=log)


def zone_rares(log=print, wait=4):
    """The zone's rares from the core's own `.zeprare` answer (the ZEPRARE addon whispers the map UI reads), the living
    ones first: list of dict(state 'A' alive / 'D' dead, waiting for the zone pool, zone, entry, spawn, x, y, name); one
    with state 'N' when the zone has none; None without an answer. An "L" line ends the answer.
    The bot's chat module returns only system lines from chat.say: the whispers come from chat.events."""
    tq = _tq()
    r0 = tq.call('chat.events', since=0)
    seq = int(r0.get('lastSeq') or r0.get('last_seq') or 0)
    gm('.zeprare', log=log)
    t0, rares = time.time(), []
    while time.time() - t0 < wait:
        rares, ended = [], False
        for l in tq.call('chat.events', since=seq).get('lines', []):
            t = l.get('text', '')
            if not t.startswith('ZEPRARE\t'):
                continue
            f = t.split('\t', 1)[1].split(' ', 6)
            if f[0] == 'L':
                ended = True
                break
            rares.append(dict(state=f[0], zone=int(f[1]), entry=int(f[2]), spawn=int(f[3]), x=float(f[4]),
                              y=float(f[5]), name=f[6] if len(f) > 6 else ''))
            ended = f[0] == 'N'
        if ended:
            break
        time.sleep(0.5)
    return rares or None


def zone_live(entry=None, log=print, wait=4):
    """One rare of `zone_rares`: `entry` when it is up, else the first living one, else a dead one, else state 'N'."""
    rares = zone_rares(log=log, wait=wait)
    if not rares:
        return None
    return next((r for r in rares if r['entry'] == entry and r['state'] == 'A'), rares[0])


def _cycle_alive(tq, log=print):
    """Bring a dead cycling bot back where it lies: GM `.revive` (no selection = self), else the corpse run."""
    st = tq.call('combat.state')
    if not (st.get('dead') or st.get('ghost')):
        return
    log('    cycling bot died - reviving it')
    gm('.revive', log=log)
    time.sleep(2)
    for _ in range(20):
        st = tq.call('combat.state')
        if not (st.get('dead') or st.get('ghost')):
            return
        tq.call('combat.revive')
        time.sleep(2)


def _cycle_resight(tq, entry, map_id, log=print):
    """Where the live rare `entry` is NOW: the server's `.zeprare` position, a hop there, then the bot's own sight
    (exact x, y, z). None when it is no longer the live rare or stays out of sight."""
    st = zone_live(entry, log=log)
    if not st or st['state'] != 'A' or st['entry'] != entry:
        return None
    go_near(st['x'], st['y'], map_id, log=log)
    for _ in range(4):
        time.sleep(1.5)
        hits = [x for x in tq.call('interact.find', entry=entry, radius=150, limit=3).get('objects', [])
                if x.get('health', 0) > 0]
        if hits:
            return hits[0]
    return None


def _death_touch(tq, o, log=print):
    """Kill the sighted unit `o` from where the bot stands. True once the server reports it dead (or despawned)."""
    try:
        r = tq.call('interact.cast', spell_id=CYCLE_KILL, target={'guid': int(o['guid'])}, timeout_ms=3000)
    except Exception as e:   # noqa: BLE001 - e.g. the guid left the bot's sight: the caller re-sights
        r = {'detail': str(e)[:100]}
    if r.get('ok'):
        time.sleep(1)
        now = [x for x in tq.call('interact.find', entry=int(o['entry']), radius=300, limit=5).get('objects', [])
               if int(x['guid']) == int(o['guid'])]
        if not now or now[0].get('health', 0) == 0:
            return True
        r['detail'] = f"cast went off, still {now[0]['health']} health"
    log(f"    Death Touch: {r.get('detail')}")
    return False


def bring_up(entry, map_id, zone=None, home=None, log=print, budget=1500):
    """Cycle the zone event until `entry` is one of the live rares (ACF-244 Rare Hunts: up to three per zone at a time).

    In GM mode (.gm on: creatures ignore the bot, its swings still land) read the live rares (`.zeprare`),
    teleport to one (`.go xyz` = its CURRENT position, so a patroller is met too), kill it with Death Touch
    (`_death_touch`; the bot's own attacks are the fallback), then `.respawn creature guid` its spawn so the zone
    pool rolls the next rare at once instead of after the respawn time. `.die` is no use: chat.say runs after combat.kill returns, and that clears the selection.
    `.zeprare` answers for the zone the GM STANDS IN: a character outside the plan's zone (`zone`) is first sent
    to `home` (x, y, z: the rare's own spawn point), else it cycles another zone's rare forever.
    `.go xyz x y` without z lands on the lowest ground (a canyon floor under a mesa rare: "too far" every kill),
    so once the rare is in sight the GM hops onto its exact x, y, z.
    Returns the live state dict, or None at the budget."""
    try:
        return _bring_up(entry, map_id, zone, home, log, budget)
    finally:
        gm(f'.unlearn {CYCLE_KILL}', log=log)


def _bring_up(entry, map_id, zone, home, log, budget):
    tq = _tq()
    gm('.gm on', log=log)
    gm(f'.learn {CYCLE_KILL}', log=log)
    t0, kills = time.time(), 0
    while time.time() - t0 < budget:
        _cycle_alive(tq, log)
        st = zone_live(entry, log=log)
        if st is None:
            log('    .zeprare gave no answer')
            time.sleep(3)
            continue
        if zone and st['zone'] != zone:
            if home is None:
                log(f"    standing in zone {st['zone']}, not {zone}, and no home point")
                return None
            log(f"    standing in zone {st['zone']}, not {zone} - going to the rare's spawn point")
            gm(f".go xyz {home[0]:.1f} {home[1]:.1f} {home[2] + 1:.1f} {map_id}", log=log)
            time.sleep(3)
            continue
        if st['state'] == 'A' and st['entry'] == entry:
            log(f"    live: {st['name']} (spawn {st['spawn']}) after cycling {kills} other rare(s), "
                f"{time.time() - t0:.0f} s")
            return st
        if st['state'] == 'A':
            go_near(st['x'], st['y'], map_id, log=log)
            o = None
            for _ in range(8):
                time.sleep(2)
                hits = [x for x in tq.call('interact.find', entry=st['entry'], radius=150, limit=3).get('objects', [])
                        if x.get('health', 0) > 0]
                if hits:
                    o = hits[0]
                    break
            if o is None and st['spawn']:
                # .go xyz without z = the ground: a rare above it (Crystalsong tree tops, a flier) stays out of
                # sight. `.go creature <spawn>` = its stored spawn point, z included
                gm(f".go creature {st['spawn']}", log=log)
                for _ in range(5):
                    time.sleep(2)
                    hits = [x for x in tq.call('interact.find', entry=st['entry'], radius=150, limit=3)
                            .get('objects', []) if x.get('health', 0) > 0]
                    if hits:
                        o = hits[0]
                        break
            if o is None:
                log(f"    {st['name']} not in sight at its reported spot - asking again")
                continue
            res = {}
            for _ in range(8):
                # every try starts ON the rare: a fast swimmer (Rippa, ~8 yd/s) leaves the bot's sight within a few
                # seconds ("target gone"), and an unchecked dead bot answered "we died" for the rest of the budget
                # (ACI-610: Roloch never came up behind 80 Rippa tries)
                _cycle_alive(tq, log)
                if _death_touch(tq, o, log):
                    res = {'killed': True}
                    break
                gm(f".go xyz {o['x']:.1f} {o['y']:.1f} {o['z'] + 1:.1f} {map_id}", log=log)   # same height as it
                time.sleep(1)
                gm(f'.aura {CYCLE_BUFF}', log=log)   # no selection: on the bot itself (re-applied: it may have run out)
                try:
                    res = tq.call('combat.kill', guid=int(o['guid']), budget_ms=10000)
                except Exception as e:   # noqa: BLE001 - a dropped call: re-sight and go on
                    res = {'reason': str(e)}
                if res.get('killed'):
                    break
                o = _cycle_resight(tq, st['entry'], map_id, log) or o
            kills += 1
            log(f"    cycled {st['name']} ({st['entry']}): {res.get('reason') or 'killed'}")
        if home and (zone is None or st['zone'] == zone):
            # the roll favours rares near a player (ACI-618): wait for it at the wanted rare's own spot
            gm(f".go xyz {home[0]:.1f} {home[1]:.1f} {home[2] + 1:.1f} {map_id}", log=log)
            time.sleep(1)
        if st['spawn']:
            gm(f".respawn creature guid {st['spawn']}", log=log)
        time.sleep(3)
    gm(f'.unaura {CYCLE_BUFF}', log=log)
    return None


def meet(entry, map_id, log=print):
    """GM-teleport onto the LIVE rare `entry` (its current x, y from `.zeprare`, then its exact x, y, z once in
    sight), put the damage aura on, `.gm off`. Returns the sighted object or None. Walking in is not part of the
    test (it found no navmesh to Fenissa 88 yd up, and lost patrollers on the way): the fight, loot and quest are."""
    tq = _tq()
    gm('.gm on', log=log)
    o, st = None, None
    for _ in range(3):
        st = zone_live(entry, log=log)
        if not st or st['state'] != 'A' or st['entry'] != entry:
            log(f"    meet: {entry} is not among the live rares ({st and (st['state'], st['entry'])})")
            break
        go_near(st['x'], st['y'], map_id, log=log)
        for cmd in (None, f".go creature {st['spawn']}"):
            if cmd:
                gm(cmd, log=log)
            for _ in range(5):
                time.sleep(2)
                hits = [x for x in tq.call('interact.find', entry=entry, radius=150, limit=3).get('objects', [])
                        if x.get('health', 0) > 0]
                if hits:
                    o = hits[0]
                    break
            if o:
                break
        if o:
            break
        log(f"    meet: {st['name']} reported alive at {st['x']:.0f},{st['y']:.0f} but not in sight")
    if o:
        gm(f".go xyz {o['x']:.1f} {o['y']:.1f} {o['z'] + 1:.1f} {map_id}", log=log)
        time.sleep(2)
        o = next((x for x in tq.call('interact.find', entry=entry, radius=60, limit=3).get('objects', [])
                  if x.get('health', 0) > 0), o)
    gm(f'.aura {CYCLE_BUFF}', log=log)
    gm('.gm off', log=log)
    return o


def ensure_instance(n, log=print):
    """Own agent-wow instance n (account ZEPRARE<n>, port from the shared registry `zep client bot-ports`):
    never borrow ZEPPKT/8086 or a fleet slot, other sessions restart those. Sets RUN and AGENT_WOW_RPC_PORT."""
    global RUN
    import shutil
    acct = f'ZEPRARE{n}'
    sys.path.insert(0, str(CRAFT / 'cli'))
    from commands import client as cl
    path = cl._account_file(acct)
    if not path.exists():
        subprocess.run([sys.executable, '-m', 'cli.zep', 'client', 'account', acct], cwd=CRAFT, check=True)
    user, pw = path.read_text().split()[:2]
    run = INSTANCES / f'r{n}'
    (run / 'config').mkdir(parents=True, exist_ok=True)
    (run / 'data').mkdir(exist_ok=True)
    src = CRAFT.parent / 'Zeppelin-Tools/agent-wow-run'
    cfg = (src / 'config.yaml').read_text()
    lines, sect = [], ''
    for l in cfg.splitlines():
        if l and not l.startswith(' '):
            sect = l.split(':')[0]
        lines.append(f'  port: {PORT_BASE + n}' if sect == 'worldrpc' and l.strip().startswith('port:') else l)
    cfg = '\n'.join(lines)
    (run / 'config.yaml').write_text(cfg + '\n')
    shutil.copyfile(src / 'config/realm.json', run / 'config/realm.json')
    auth = run / 'config/auth.json'
    auth.write_text(json.dumps({'username': user, 'password': pw}))
    auth.chmod(0o600)
    if not (run / 'config/modules').exists():
        shutil.copytree(src / 'config/modules', run / 'config/modules')
    # GM rights for `.respawn creature guid` (a dead rare comes back at once instead of 3-5 h).
    # The bot plays with `.gm off`; nothing here is phased, so GM rights mask nothing.
    _auth_modify(f"INSERT INTO account_access (id, gmlevel, RealmID, comment) SELECT id, 3, -1, "
                 f"'ACF-244 rare test GM' FROM account WHERE username='{acct}' "
                 f"ON DUPLICATE KEY UPDATE gmlevel=3")
    if not (run / 'config/modules/chat').exists():   # chat module = GM commands from a bot
        subprocess.run([str(BIN.parent.parent / 'zeppelin/install.sh'), str(run / 'config/modules'), 'chat'],
                       check=True, capture_output=True, text=True)
    from lib import bot_ports
    port = bot_ports.allocate(run, owner='ACF-244 rare tests', account=acct)
    lines, sect = [], ''
    for l in (run / 'config.yaml').read_text().splitlines():
        if l and not l.startswith(' '):
            sect = l.split(':')[0]
        lines.append(f'  port: {port}' if sect == 'worldrpc' and l.strip().startswith('port:') else l)
    (run / 'config.yaml').write_text('\n'.join(lines) + '\n')
    RUN = run
    os.environ['AGENT_WOW_RPC_PORT'] = str(port)
    return acct


def db_name(char):
    """characters.name is compared case-sensitively and the server stores 'Rtgrakhoof' for a
    character created as 'RtGrakhoof': WHERE name='RtGrakhoof' matches nothing, silently."""
    return char[:1].upper() + char[1:].lower()


def wait_offline(char, secs=120):
    """A dropped socket leaves the character in the world (online=1) for a while; test-setup and
    the offline relocate both need online=0."""
    tq = _tq()
    t0 = time.time()
    while time.time() - t0 < secs:
        rows = tq.sql(f"SELECT online FROM characters WHERE name='{db_name(char)}'", 'characters')
        if not rows or rows[0]['online'] == '0':
            return True
        time.sleep(5)
    return False


def setup_char(plan, i, side, char, acct, log=print):
    """Fresh level-LEVEL warrior of the side at the rare's first spot (camp spot 0 / patrol start)."""
    from lib import rare as rl
    r = rl.entries(plan)[i][1]
    p = (r.get('points') or r.get('path'))[0]
    if not wait_offline(char):
        raise RuntimeError(f'{char} still online after 120 s - cannot rebuild it')
    # a test-all run with another --base left this name on another rare-test account: delete it there first
    tq = _tq()
    own = tq.sql(f"SELECT account FROM characters WHERE name='{db_name(char)}'", 'characters')
    if own:
        user = tq.sql(f"SELECT username FROM account WHERE id={own[0]['account']}", 'auth')
        user = user[0]['username'] if user else ''
        if user.startswith('ZEPRARE') and user != acct:
            subprocess.run([sys.executable, '-m', 'cli.zep', 'world', 'char', 'delete', db_name(char), '-a', user],
                           cwd=CRAFT, check=True, stdout=subprocess.DEVNULL)
    # the zone's top rare level sets the floor: the GM cycle kills every rare of the zone (Crystalsong is 79-80)
    level = max(LEVEL, max(int(x[1].get('level') or 0) for x in rl.entries(plan)) + 2)
    level = min(level, 80)
    # the zone rolls the rares its players still need first (ACI-618): with every other trophy quest done, the wanted
    # rare is the next one up
    others = [I['quest'][side] for j, (_, _, I) in enumerate(rl.entries(plan)) if j != i and I['quest'].get(side)]
    done = plan.get('test_done', []) + others   # test_done = a phased zone: quests that open its phase
    subprocess.run([sys.executable, '-m', 'cli.zep', 'world', 'char', 'test-setup', char, '-r', plan.get('test_race', {}).get(side, RACE[side]),
                    *[a for q in done for a in ('--done', str(q))],
                    '-c', 'warrior', '-g', 'male', '-l', str(level), '-a', acct, '--replace',
                    '--pos', f'{p[0]} {p[1]} {p[2]}'], cwd=CRAFT, check=True, stdout=subprocess.DEVNULL)


# Resume across a worldserver restart: while run() is going, a call that finds the session gone
# (bot dropped: connection refused / worldserver disconnected) logs back in and repeats the call,
# so the run carries on from the step it was on instead of failing. A restart also respawns the
# rare, possibly at another pool spot: the find loop and the kill re-sight cope with that.
_RESUME = {'char': None, 'busy': False, 'log': print}
DROPPED = ('Connection refused', 'Connection reset', 'disconnected', 'Remote end closed',
           'not in world', 'no session')
RESUME_FOR = 900   # seconds to keep trying to get back in (a reboot takes ~2-5 min)


def _resilient(call):
    def wrapped(method, **params):
        while True:
            try:
                return call(method, **params)
            except Exception as e:   # urllib URLError, ConnectionError, rpc.StepFailed
                char = _RESUME['char']
                if not char or _RESUME['busy'] or not any(s in str(e) for s in DROPPED):
                    raise
                _RESUME['busy'] = True
                try:
                    _RESUME['log'](f'    session lost ({str(e)[:80]}) - waiting for the worldserver, '
                                   'then resuming')
                    t0 = time.time()
                    while not session_up(char, log=lambda s: None):
                        if time.time() - t0 > RESUME_FOR:
                            raise
                        time.sleep(20)
                    _RESUME['log'](f'    resumed after {time.time() - t0:.0f} s')
                finally:
                    _RESUME['busy'] = False
    return wrapped


def _tq():
    spec = importlib.util.spec_from_file_location('f094_test_quests', CRAFT / 'Scripts/F-094/test_quests.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.raw_call = m.call           # session management probes a dead session on purpose: no resume
    m.call = _resilient(m.call)   # Tester methods look `call` up in the module at call time
    return m


def session_up(char, log=print, wait=150, tries=2):
    """agent-wow session for char on this instance; a first start can miss the fresh auth session
    ("no saved session"), so log in and start once more before giving up."""
    for k in range(tries):
        if _session_up(char, log=log if k == tries - 1 else (lambda s: None), wait=wait):
            return True
    return False


def _session_up(char, log=print, wait=150):
    tq = _tq()
    try:
        if tq.raw_call('interact.self').get('guid'):
            return True
    except Exception:
        pass
    subprocess.run(['pkill', '-f', f'agent-wow char play {char}$'])
    time.sleep(3)
    # a fresh instance has no realm session, and a saved one dies with every worldserver restart
    a = subprocess.run([str(BIN), 'auth', 'login'], cwd=RUN, capture_output=True, text=True, timeout=60)
    if a.returncode:
        log(f'agent-wow auth login failed: {(a.stderr or a.stdout).strip()[:300]}')
        return False
    subprocess.Popen(['setsid', str(BIN), 'char', 'play', char], cwd=RUN, stdin=subprocess.DEVNULL,
                     stdout=open(RUN / f'session-{char}.log', 'w'), stderr=subprocess.STDOUT)
    t0 = time.time()
    while time.time() - t0 < wait:
        time.sleep(5)
        try:
            if tq.raw_call('interact.self').get('guid'):
                time.sleep(3)
                return True
        except Exception:
            pass
    log(f'session for {char} did not come up (see {RUN}/session-{char}.log)')
    return False


def session_down(char):
    tq = _tq()
    try:
        tq.raw_call('session.logout')
    except Exception:
        pass
    time.sleep(8)
    subprocess.run(['pkill', '-f', f'agent-wow char play {char}$'])
    time.sleep(2)


def _modify(q):
    """`world sql query` refuses writes ("Modification detected"): writes go through `sql modify`."""
    subprocess.run([sys.executable, '-m', 'cli.zep', 'world', 'sql', 'modify', q, '-d', 'characters'],
                   cwd=CRAFT, check=True, capture_output=True, text=True)


def relocate(char, x, y, z, map_id, log=print):
    """Offline move: logout, set position, login."""
    tq = _tq()
    session_down(char)
    if not wait_offline(char):
        log(f'{char} still online after 120 s - cannot relocate')
        return False
    # A dead bot logs back in as a ghost wherever it is moved, and a ghost sees only spirit healers:
    # every spot then looks empty (Kreeshala "not found" x4 while alive on spot 3). Revive offline:
    # drop the corpse, the Ghost (8326) / Ghost-Wisp (20584) auras and PLAYER_FLAGS_GHOST (0x10).
    name = db_name(char)
    dead = tq.sql(f"SELECT guid FROM characters WHERE name='{name}' AND (playerFlags & 16 OR health <= 1)",
                  'characters')
    if dead:
        g = dead[0]['guid']
        log('    character was dead (ghost) - reviving it offline with the move')
        _modify(f"DELETE FROM corpse WHERE guid={g}")
        _modify(f"DELETE FROM character_aura WHERE guid={g} AND spell IN (8326, 20584)")
    _modify(f"UPDATE characters SET position_x={x}, position_y={y}, position_z={z}, map={map_id}"
            + (", playerFlags = playerFlags & ~16, health = 100000" if dead else '')
            + f" WHERE name='{name}' AND online=0")
    return session_up(char, log=log)


def run(plan, i, side, char, log=print, minutes=30):
    from lib import rare as rl
    tq = _tq()
    _, r, I = rl.entries(plan)[i]
    entry, qid = I['entry'], I['quest'][side]
    mine, theirs = I['trophy'][side], I['trophy']['H' if side == 'A' else 'A']
    ok_all = True
    _RESUME.update(char=char, log=log)
    ZONE_PTS[:] = [tuple(q[:3]) for _, rr, _ in rl.entries(plan) for q in (rr.get('points') or []) + (rr.get('path') or [])]

    def step(ok, name, detail=''):
        nonlocal ok_all
        ok_all &= bool(ok)
        return tq.log(ok, name, detail)

    if not session_up(char, log=log):
        return False
    T = tq.Tester([qid], reach=1e9)
    T.clear_bags()

    def sight(wait=0):
        # after a login the creatures nearby stream in over a few seconds: retry up to `wait` s
        t1 = time.time()
        while True:
            for o in tq.call('interact.find', entry=entry, radius=110, limit=2).get('objects', []):
                if o.get('health', 0) > 0:
                    return o
            if time.time() - t1 >= wait:
                return None
            time.sleep(3)

    gm('.gm off', log=log)
    respawn_dead(entry, log=log)

    # 1. find
    # The find step tests the pool / patrol, not the journey: camp spots sit inside hostile camps
    # (a lone bot died 4x walking Galak camps), so hop between spots with an offline relocate.
    map_id = plan.get('map', 1)
    t0, rare = time.time(), sight(wait=20)   # just logged in: creatures are still streaming in
    if rare is None:
        # Rare Hunts keep up to three rares alive per zone: cycle the zone event (GM) until this one is live, then go to
        # where it is now and play it as a player (.gm off). The spot-by-spot search below is the fallback.
        home = (r.get('points') or r.get('path'))[0][:3]
        st = bring_up(entry, map_id, zone=plan.get('zone'), home=home, log=log)
        if st is not None:
            rare = meet(entry, map_id, log=log)
        gm('.gm off', log=log)
    if r['shape'] == 'camp':
        spots = [tuple(p[:3]) for p in r['points']]
        while rare is None and spots and time.time() - t0 < minutes * 60:
            m = T.me()
            s = min(spots, key=lambda s: math.dist(s[:2], (m['x'], m['y'])))
            spots.remove(s)
            if math.dist(s, (m['x'], m['y'], m['z'])) > 30:
                log(f'    relocate to spot {s[0]:.0f},{s[1]:.0f},{s[2]:.0f}')
                if not relocate(char, *s, map_id, log=log):
                    return False
            rare = sight(wait=20)
    else:
        # start at the spawn (path[0]) and follow the path: the bot runs ~3x the rare's walk, so
        # going the same way catches it within one lap
        # The path is a loop the rare walks in increasing point order (~30 min a lap; walking it
        # on foot took 30 min for 40 of 82 points). Hop BACKWARDS along it with offline moves,
        # every 3rd point, so the bot and the rare close on each other: met within one lap.
        path = [tuple(p[:3]) for p in r['path']]
        for n in range(0, -len(path), -3):
            p = path[n % len(path)]
            if rare is not None or time.time() - t0 > minutes * 60:
                break
            log(f'    path point {n % len(path)}/{len(path)}')
            if not relocate(char, p[0], p[1], p[2] + 1, map_id, log=log):
                return False
            rare = sight(wait=12)
    if not step(rare is not None, f'find {r["name"]} ({entry})', f'{time.time() - t0:.0f} s'):
        return False
    p0 = (rare.get('x'), rare.get('y'))
    step(True, f'{r["name"]} in sight', f"at {p0[0]:.0f},{p0[1]:.0f}")
    if r['shape'] == 'roaming':
        # the client sees a walking creature at its spline's end point, and one leg can take
        # ~70 s: sample for up to 75 s and pass on the first position change
        # Watching must not mean standing still while it kills us: stop the watch once anything
        # attacks (the rare coming for us has itself moved; the kill step deals with it).
        moved, o, t1 = 0.0, None, time.time()
        while time.time() - t1 < 75 and moved <= 3:
            time.sleep(5)
            st = tq.call('combat.state')
            o = sight() or o
            if o is not None:
                moved = math.dist(p0, (o.get('x'), o.get('y')))
            if st.get('dead') or st.get('ghost') or st.get('attackers'):
                log(f"    attacked while watching the patrol ({len(st.get('attackers', []))} attackers)")
                if str(rare.get('guid')) in [str(g) for g in st.get('attackers', [])]:
                    moved = max(moved, 3.1)   # it left its path to come for us
                break
        # a rare found far from its spawn point has walked there: proof enough when it engages us
        # before a clean movement sample (Sunpelt runs at 10 yd/s and jumps the bot on arrival)
        home = math.dist(p0, tuple(r['path'][0][:2]))
        if moved <= 3 and home <= 30:
            # the bot's copy of a walker can sit still (it only learns spline end points, and drops updates
            # after a teleport): ask the SERVER where the live rare is, twice, 15 s apart
            a1 = zone_live(entry, log=log)
            time.sleep(15)
            a2 = zone_live(entry, log=log)
            if a1 and a2 and a1['entry'] == a2['entry'] == entry and a1['state'] == a2['state'] == 'A':
                moved = math.dist((a1['x'], a1['y']), (a2['x'], a2['y']))
                log(f"    server position: {moved:.0f} yd in 15 s")
        step(moved > 3 or home > 30, 'patrol: rare moves along its path',
             f"{moved:.0f} yd in {time.time() - t1:.0f} s; seen {home:.0f} yd from its spawn point")
        rare = o or rare

    # 2. close in (combat.kill refuses a target ~100 yd off: "too far"), then kill (+ loot via loot=True)
    # combat.kill measures 3D distance (chase limit 60): close in on all three axes
    for _ in range(12):
        o = sight() or rare
        m = T.me()
        if math.dist((m['x'], m['y'], m['z']), (o['x'], o['y'], o['z'])) < 20:
            break
        T.walk(o['x'], o['y'], o['z'], within=12, calls=4)
    o = sight() or rare
    m = T.me()
    d3 = math.dist((m['x'], m['y'], m['z']), (o['x'], o['y'], o['z']))
    if d3 > 40:
        log(f'    no walkable way in ({d3:.0f} yd, dz {o["z"] - m["z"]:.0f}) - relocating beside it')
        if not relocate(char, o['x'] + 8, o['y'], o['z'] + 1, map_id, log=log):
            return False
        rare = sight() or rare
    res = {}
    for _ in range(3):   # a patrolling rare can leave the walk-in point: re-sight and retry
        gm(f'.aura {CYCLE_BUFF}', log=log)   # again each try: a death and revive strip it
        res = T.fight(guid=int(rare['guid']))
        if res.get('killed') or not any(s in str(res.get('reason')) for s in
                                        ('target gone', 'too far', 'no damage', 'died')):
            break
        log(f"    kill: {res.get('reason')} - re-sighting")
        if 'died' in str(res.get('reason')):
            st = tq.call('combat.state')
            if st.get('dead') or st.get('ghost'):
                T.revive()
        o = sight(wait=10) if 'target gone' not in str(res.get('reason')) else None
        if o is None:
            o = meet(entry, map_id, log=log)   # the bot's copy went stale: ask the server where it is now
        if o is None:
            break
        rare = o
        T.walk(o['x'], o['y'], o['z'], within=10, calls=6)
    step(res.get('killed'), f'kill {r["name"]}', f"{res.get('reason', '')} dmg {res.get('damageDone', '?')}")
    gm(f'.unaura {CYCLE_BUFF}', log=log)   # kept from the cycle: an ungeared test char lost even fights (Kalythos)
    time.sleep(2)
    st = tq.call('combat.state')
    if st.get('dead') or st.get('ghost'):
        T.revive()   # the bag check below needs a living character

    # 3. loot
    have = {it['entry']: it for it in tq.call('interact.inventory').get('items', [])}
    step(mine in have, f'starter {mine} for side {side} looted')
    step(theirs not in have, f'other side starter {theirs} NOT looted')
    for kind in [k for k in ('green', 'blue') if k in I]:   # stock rares keep their own loot (trophy only)
        e = I[kind]
        tq.log(True, f'{kind} {e} {r[kind].get("name", "(own stock item)")}', 'dropped' if e in have else 'not this kill (chance drop)')

    # 4. accept from the item
    if mine in have:
        a = tq.call('interact.quest_accept', target={'guid': have[mine]['guid']}, quest_id=qid)
        step(a.get('ok'), f'accept {qid} from item', a.get('detail', ''))
        e = T.qlog().get(qid, {})
        step(e.get('state') == 1, f'{qid} complete on accept', f"state {e.get('state')}")
        # 5. turn in at the hub
        hub = plan['hubs'][side][r['quests'][side]['ender_key']]
        # the F-094 Tester reads NPC spawns on map 1 only (Ghostlands is map 0, Crystalsong 571): read the plan's map
        pos = tq.sql(f"SELECT position_x x, position_y y, position_z z FROM creature WHERE id={int(hub['npc'])} "
                     f"AND map={int(plan['map'])} AND phaseMask & {rl.phase_mask(plan)} "
                     "ORDER BY guid LIMIT 1")
        npc = (float(pos[0]['x']), float(pos[0]['y']), float(pos[0]['z'])) if pos else None
        if npc and relocate(char, npc[0] + 2, npc[1] + 2, npc[2] + 0.5, plan['map'], log=log):
            T = tq.Tester([qid], reach=1e9)
            T.npc_pos[int(hub['npc'])] = npc   # its turn_in walks by this table (map 1 only, see above)
            step(T.turn_in(qid), f'turn in {qid} at {hub["name"]}')
        else:
            step(False, f'reach {hub["name"]}', 'no spawn or session failed')
    session_down(char)
    print('RESULT: PASS' if ok_all else 'RESULT: FAIL', flush=True)
    return ok_all
