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
    subprocess.run([sys.executable, '-m', 'cli.zep', 'world', 'char', 'test-setup', char, '-r', RACE[side],
                    '-c', 'warrior', '-g', 'male', '-l', str(LEVEL), '-a', acct, '--replace',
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
        res = T.fight(guid=int(rare['guid']))
        if res.get('killed') or not any(s in str(res.get('reason')) for s in
                                        ('target gone', 'too far', 'no damage')):
            break
        log(f"    kill: {res.get('reason')} - re-sighting")
        o = sight(wait=10)
        if o is None:
            break
        rare = o
        T.walk(o['x'], o['y'], o['z'], within=10, calls=6)
    step(res.get('killed'), f'kill {r["name"]}', f"{res.get('reason', '')} dmg {res.get('damageDone', '?')}")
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
        npc = T.npc_pos.get(hub['npc'])
        if npc and relocate(char, npc[0] + 2, npc[1] + 2, npc[2] + 0.5, plan['map'], log=log):
            T = tq.Tester([qid], reach=1e9)
            step(T.turn_in(qid), f'turn in {qid} at {hub["name"]}')
        else:
            step(False, f'reach {hub["name"]}', 'no spawn or session failed')
    session_down(char)
    print('RESULT: PASS' if ok_all else 'RESULT: FAIL', flush=True)
    return ok_all
