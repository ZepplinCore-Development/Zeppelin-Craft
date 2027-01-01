"""zep world rare - ACF-244 Rare Spawn Generator (scan / plan / build per classic zone)."""
import json

import click

from lib import rare as rl


@click.group()
def rare():
    """ACF-244 generated rare spawns: about 10 rares per classic zone (stock rares count).

    \b
    Flow per zone:
      zep world rare scan  --zone 400 --map 1           mob types, spawn shape, stock rares
      zep world rare plan  "Thousand Needles" --init --zone 400 --map 1 --slot 0 \\
                           --pick camp:4095,4097,4099 --pick roaming:4124
      (edit zpaks/zep-rares/plans/<zone>.json: names, text, loot, hubs)
      zep world rare build "Thousand Needles"           -> zpaks/zep-rares/sql/zz_[F-244]_rares_<zone>.sql
      zep world sql changed                             apply; new items need PATCH-Z + worldserver restart

    \b
    Rules / traps:
      - A rare = a copy of its source template (SAI, spells, equipment, loot, quest items) at rank 4
        with named_solo_fight multipliers; KillCredit1 = source, so it counts for the source's kill quests.
      - Stock rare elites (rank 2) in the zone are demoted to rank 4 by the same file.
      - Camp rare = a pool of spawn spots of its source mobs (one active); roaming rare = one spawn on
        an out-and-back patrol through the source's own spawn spots (navmesh ground, legs <= 260 yd).
      - Quest starters: one item per side, team-gated by `conditions` (type 6), each starting that side's
        deliver quest to its hub. AC stops a starter dropping once its quest was taken or done.
      - Standard recipe for EVERY rare: quest starter + one unique green + one unique blue.
      - A rare whose source has no SmartAI only melees and shows no abilities in its journal page:
        give it plan "abilities" ([{"spell", "note", "first": [ms, ms], "repeat": [ms, ms], "target": 2}]),
        built as UPDATE_IC casts after the source rows, AIName SmartAI (Sunpelt: Pounce + Rend Flesh, ACI-512).
      - Stock rares (plan "stock_trophies": entry, key, trophy, quests, green, blue; null trophy / {"own": id}
        = keeps its stock starter / unique item) keep their template and
        spawns; plan "abilities" works on them too (sets AIName + the script, after the stock rows; refused if the stock script
        casts already, unless the row has "keep_casts": true: ours are then added to them); build adds trophies + gear to their own loot table (refused if the lootid is unset or
        shared) and the same deliver quests. Leave out a stock rare that already drops its own starter.
        Plan "rare_stats": true on one = the generated rares' health and damage (2.25x / 2.15x), for a stock rare as weak
        as a normal mob (Crusty, ACI-607), or {"health": 2.0, "damage": 1.6} for own values (Darkshore, ACI-719); without it a stock rare keeps its stock multipliers.
      - IDs per zone slot: entries 9440000+100*slot, guids 14400000+100*slot, pools 244000+20*slot,
        quests 244000+40*slot (generated +2i, stock +20+2j), items items_first..+79 (generated +4i,
        stock +40+4j; new zones items_first = 85600+80*slot; Item Reservations CSV row 85600-87599).
      - Phased zone (Gilneas, ACI-609): plan "phase_mask" = every phase players may hunt in (default 1). Test bots
        reach that phase through plan "test_done" (rewarded quests) and "test_race"; turn-in NPCs must stand in
        every phase of the mask. "drop_sai": true on a rare = do not copy the source's script.
      - Every green / blue drop binds on pickup, kept stock items ("own") included.
      - Hub "world_map_area" = the map of a turn-in NPC outside the rare's zone (Alterac: Southshore, Tarren Mill = 24).
      - A base item's resistances, unique flag and armor bonus are copied: pick a base without them (Alterac, ACI-652).
      - test / test-all take stock keys too (trophy, quest, turn-in; no green/blue).
    """


@rare.command('scan')
@click.option('--zone', type=int, required=True, help='AreaTable zone id (Thousand Needles = 400)')
@click.option('--map', 'map_id', type=int, required=True)
@click.option('--phase', type=int, default=1, show_default=True, help='phase mask to scan (Gilneas from the flood on = 3100)')
@click.option('--sides', type=click.Choice(['A', 'H', 'AH']), default='AH', show_default=True, help='one-faction zone: the other faction\'s NPCs are mobs')
def rare_scan(zone, map_id, phase, sides):
    """List the zone's mob types (rare candidates) and its stock rares."""
    mobs, stock = rl.scan(zone, map_id, phase, sides)
    click.echo(f"{'entry':>7}  {'name':28} {'lvl':6} {'n':>3}  {'shape':8} {'clusters':18} {'rad':>5}  area")
    for m in mobs:
        if m['rank'] != 0 or m['n'] < 3:
            continue
        cl = ','.join(str(len(c)) for c in m['clusters'][:5])
        click.echo(f"{m['entry']:>7}  {m['name'][:28]:28} {m['minlevel']}-{m['maxlevel']:<3} {m['n']:>3}  "
                   f"{m['shape']:8} {cl:18} {m['radius']:>5}  {m['area']}")
    click.echo('\nStock rares (rank 2 = rare elite, demoted to rank 4 by build):')
    for m in stock:
        click.echo(f"{m['entry']:>7}  {m['name'][:28]:28} rank {m['rank']}  health {m['health']} damage {m['damage']}  "
                   f"{m['area']}")


@rare.command('plan')
@click.argument('zone_name')
@click.option('--init', is_flag=True, help='seed a new plan from the scan (refuses to overwrite)')
@click.option('--zone', type=int)
@click.option('--map', 'map_id', type=int)
@click.option('--slot', type=int, help='zone slot: picks the ID block (Thousand Needles = 0)')
@click.option('--pick', multiple=True, help='shape:entry[,entry...]  first entry = template source; the rest add spawn spots')
@click.option('--add', is_flag=True, help='append TODO rares for --pick to an existing plan (a stock-only plan gets its generated rares)')
@click.option('--restyle', is_flag=True, help='fill null `display` fields with a zone-unique skin (and size 1.15)')
@click.option('--phase', type=int, default=1, show_default=True, help='with --init: phase mask the rares spawn in (a PhaseMgr zone; plan "phase_mask")')
@click.option('--sides', type=click.Choice(['A', 'H', 'AH']), default='AH', show_default=True, help='with --init: plan "sides"')
def rare_plan(zone_name, init, zone, map_id, slot, pick, add, restyle, phase, sides):
    """Show a zone plan, seed one with --init, add generated rares with --add, or fill looks with --restyle.

    \b
    zep world rare plan Desolace --add --pick camp:4636 --pick roaming:4727
    Rares are appended in order, so their index (entry 9440000 + 100*slot + i, items, quests, pools) follows
    the rares already in the plan: never reorder or delete a built rare.

    \b
    Look rules: `display` = a stock display of the source's model whose skin no creature in the
    zone wears (null = auto-pick; set it by hand to override). `size` = in-game size relative to
    the source mob (default 1.15); DisplayScale is derived so a display's own DBC scale cancels.
    """
    p = rl.plan_path(zone_name)
    if add:
        plan = json.loads(p.read_text())
        picks = [(x.split(':')[0], [int(v) for v in x.split(':')[1].split(',')]) for x in pick]
        try:
            new = rl.plan_add(plan, picks)
        except ValueError as e:
            raise click.ClickException(str(e))
        p.write_text(json.dumps(plan, indent=2) + '\n')
        for r in new:
            click.echo(f"added {r['key']} from {r['source']} ({r['shape']}, lvl {r['level']}, display {r['display']})")
        click.echo('fill the TODO fields (name, trophy, quests with ender_key, green/blue), then `rare build`')
        return
    if restyle:
        plan = json.loads(p.read_text())
        for key, did in rl.restyle(plan):
            click.echo(f"{key}: display {did if did else 'none free - keeps the source look'}")
        p.write_text(json.dumps(plan, indent=2) + '\n')
        return
    if init:
        if p.exists():
            raise click.ClickException(f'{p} exists - edit it')
        picks = [(x.split(':')[0], [int(v) for v in x.split(':')[1].split(',')]) for x in pick]
        plan = rl.plan_init(zone, map_id, zone_name, slot, picks, phase, sides)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(plan, indent=2) + '\n')
        click.echo(f'wrote {p} - fill the TODO fields, hubs and world_map_area')
        return
    plan = json.loads(p.read_text())
    for i, r in enumerate(plan['rares']):
        I = rl.ids(plan, i)
        spots = len(r.get('points', [])) or f"{len(r.get('path', []))}-point patrol"
        click.echo(f"{I['entry']}  {r['name']} (lvl {r['level']}, {r['shape']}, {spots}) from {r['source']}; "
                   f"quests {'/'.join(str(I['quest'][x]) for x in rl.sides(plan))}, items {I['trophy']['A']}-{I['blue']}")


@rare.command('build')
@click.argument('zone_name')
def rare_build(zone_name):
    """Write the zone's SQL from its plan (then `zep world sql changed`), and the world map data of every zone.

    \b
    Zone event (core ZepRares): every rare of the zone sits in one zone pool (pool_template
    "ZEPRARE <zoneId>"). The core keeps a third of them alive, 1 to 3 (Zeppelin.RareHunt.MaxAlive; max_limit is
    not used); a kill brings one different rare 60 s after the loot, announced to the zone. Every live rare shows as
    a skull on the world map at its current position (the UI polls the server every 30 s). The map data (zep-options .../FrameXML/ZepRaresData.lua: each rare zone's map
    file and world bounds) is rewritten too: rebuild PATCH-A with --parse-build to ship it.
    """
    import re
    plan = json.loads(rl.plan_path(zone_name).read_text())
    todo = re.findall(r'"([^"]+)": "TODO"', json.dumps(plan))
    if todo:
        raise click.ClickException(f'plan has TODO fields: {sorted(set(todo))}')
    out = rl.sql_path(plan)
    out.write_text(rl.build(plan))
    click.echo(f'wrote {out}')
    from lib import rare_map
    click.echo(f'wrote {rare_map.write()}')


def _plan_rares(zone_name, keys, stock=False):
    """(plan, indexes). Indexes count plan['rares'] then, with stock=True, plan['stock_trophies'] (rl.entries order)."""
    plan = json.loads(rl.plan_path(zone_name).read_text())
    allk = [r['key'] for r in plan['rares']] + ([s['key'] for s in plan.get('stock_trophies', []) if s.get('trophy')]
                                                if stock else [])   # = rl.entries order
    idx = [i for i, k in enumerate(allk) if not keys or k in keys]
    if keys and len(idx) != len(set(keys)):
        raise click.ClickException(f"unknown rare key; plan has {allk}")
    return plan, idx


@rare.command('render')
@click.argument('zone_name')
@click.argument('keys', nargs=-1)
def rare_render_cmd(zone_name, keys):
    """Draw Discord cards (model-viewer render + drops + both quest logs) to quest-renders/rares/.

    \b
    The model is drawn as it ships: OUR DBC's model for the display (HD packs repoint displays),
    the viewer's mesh pick or the catalog's current option, the display's skins mapped by name,
    and the creature's own creature_equip_template weapons. Needs the viewer (nginx) and
    headless Chromium (ZEP_CHROME); ~20 s per rare. Read the PNG before posting it.
    A texture the viewer cannot serve stops that card: nothing is written, the error names the
    file, and the command exits 1 after drawing the other rares.
    """
    from lib import rare_render as rr
    plan, idx = _plan_rares(zone_name, keys, stock=True)
    bad = []
    for i in idx:
        try:
            click.echo(rr.card(plan, i, log=click.echo))
        except (LookupError, RuntimeError) as e:
            bad.append(f'{rl.entries(plan)[i][0]}: {e}')
    if bad:
        raise click.ClickException('cards NOT written:\n' + '\n'.join(bad))


@rare.command('post')
@click.argument('zone_name')
@click.argument('keys', nargs=-1, required=True)
@click.option('--dry-run', is_flag=True)
@click.option('--channel', help='channel name or id (default ~/.config/zep/discord_quests.channel)')
@click.option('--now', is_flag=True, help='send immediately instead of queueing (takes no queue day)')
def rare_post_cmd(zone_name, keys, dry_run, channel, now):
    """Queue rares for the daily 08:00 AWST Discord release (`zep world post`), or --now send them
    at once - only after their ACF-219 test. Re-renders a card whose plan changed.
    """
    from lib import post_queue as pq
    from lib import rare_render as rr
    plan, idx = _plan_rares(zone_name, keys, stock=True)
    if dry_run:
        for i in idx:
            rr.post(plan, i, dry_run=True, channel=channel, log=click.echo)
        return
    try:
        items = [pq.rare_item(zone_name, rl.entries(plan)[i][0]) for i in idx]
        if now:
            for it in items:
                pq.post_now(it, channel=channel, log=click.echo)
        else:
            pq.add(items)
            ids = {it['id'] for it in items}
            for it in pq.load()['items']:
                if it['id'] in ids:
                    click.echo(f"{it['embed']['title']}: queued for {it['date']} 08:00 AWST")
    except (RuntimeError, ValueError) as e:
        raise click.ClickException(str(e))


@rare.command('test')
@click.argument('zone_name')
@click.argument('key')
@click.option('--side', type=click.Choice(['A', 'H']), required=True)
@click.option('--char', required=True, help='ZEPPKT character of that side (zep world char test-setup NAME -a ZEPPKT)')
@click.option('--minutes', default=30, help='budget for finding the rare')
@click.option('--instance', type=int, help='own agent-wow instance n (account ZEPRARE<n>, port 8170+n); '
              'with it --char is (re)built fresh at the rare')
@click.option('--ready', is_flag=True, help='with --instance: the character is already built (test-all does it)')
def rare_test_cmd(zone_name, key, side, char, minutes, instance, ready):
    """ACF-219 Track A test of one rare: find -> kill -> loot -> item quest -> turn in.

    \b
    Uses the agent-wow session on AGENT_WOW_RPC_PORT (default 8086, account ZEPPKT) and starts it
    for --char if it is not running. A rare dies once per run (respawn 3-5 h; the bot is not a GM),
    so test each rare on one side and alternate the sides across the zone's rares. The turn-in step
    moves the character to the hub offline (Freewind Post is up a lift the navmesh cannot ride).
    \b
    Example (level 34 warriors placed at the zone):
      zep world char test-setup Rarehorde -r tauren -c warrior -l 34 -a ZEPPKT --pos "-4519 -1189"
      zep world rare test "Thousand Needles" grakhoof --side H --char Rarehorde
    """
    from lib import rare_test as rt
    plan, idx = _plan_rares(zone_name, [key], stock=True)
    if side not in rl.sides(plan):
        raise click.ClickException(f"{plan['zone_name']} serves side {rl.sides(plan)} only")
    if instance:
        acct = rt.ensure_instance(instance, log=click.echo)
        if not ready:
            rt.setup_char(plan, idx[0], side, char, acct, log=click.echo)
    try:
        ok = rt.run(plan, idx[0], side, char, log=click.echo, minutes=minutes)
    finally:
        rt.session_down(char)   # a bot left playing keeps the character online: the next setup refuses
    raise SystemExit(0 if ok else 1)


@rare.command('test-all')
@click.argument('zone_name')
@click.argument('keys', nargs=-1)
@click.option('--minutes', default=30, help='budget for finding each rare')
@click.option('--base', default=0, help='instance offset: rare n runs on instance base+n+1 (account ZEPRARE<base+n+1>). '
              'Give each zone its own block (0, 10, 20 ...) to test several zones at once')
def rare_test_all(zone_name, keys, minutes, base):
    """Test every rare of a zone, ONE AFTER ANOTHER: one bot per rare on its own instance, sides alternating.

    \b
    Rare n -> account ZEPRARE<base+n+1>, character Rt<Key>, side H for even n, A for odd n (a one-faction zone:
    its side). Sequential because Rare Hunts keep 1 to 3 rares alive per zone: each test cycles the zone event as a
    GM (`.zeprare` = the live rares and where they are; teleport, kill it, `.respawn` its spawn = the zone rolls
    again) until its rare is live, then plays it with `.gm off`. Zones are independent: run them in parallel
    with different --base. Logs: logs/f244_test_<key>.log. Exits non-zero if any failed.
    """
    import subprocess
    import sys as _sys
    from pathlib import Path
    plan, idx = _plan_rares(zone_name, keys, stock=True)
    view = rl.entries(plan)
    logs = Path(rl.CRAFT).parent / 'logs' if hasattr(rl, 'CRAFT') else Path('/workspace/project/logs')
    from lib import rare_test as rt
    procs, jobs = [], []
    for n, i in enumerate(idx):        # accounts + characters one at a time: parallel test-setup collides
        r = view[i][1]
        sd = rl.sides(plan)
        side = sd[0] if len(sd) == 1 else ('H' if n % 2 == 0 else 'A')   # one-faction zone: every bot on its side
        char = 'Rt' + ''.join(ch for ch in r['key'].title() if ch.isalpha())[:10]
        acct = rt.ensure_instance(base + i + 1, log=click.echo)
        rt.setup_char(plan, i, side, char, acct, log=click.echo)
        jobs.append((n, i, r, side, char))
    bad = 0
    for n, i, r, side, char in jobs:
        log = logs / f"f244_test_{r['key']}.log"
        cmd = [_sys.executable, '-u', '-m', 'cli.zep', 'world', 'rare', 'test', zone_name, r['key'], '--side', side,
               '--char', char, '--instance', str(base + i + 1), '--ready', '--minutes', str(minutes)]
        click.echo(f"{r['name']}: side {side}, {char} on ZEPRARE{base + i + 1}, log {log}")
        p = subprocess.Popen(cmd, stdout=log.open('w'), stderr=subprocess.STDOUT)
        p.wait()
        bad += p.returncode != 0
        click.echo(f"\n== {r['name']} ({side}) exit {p.returncode}")
        click.echo(''.join(l for l in log.read_text().splitlines(True) if l.startswith(('[PASS', '[FAIL', 'RESULT'))))
    raise SystemExit(1 if bad else 0)


@rare.command('zones')
@click.option('--build', 'do_build', is_flag=True, help='write zz_[F-244]_rare_zones.sql, zones.json, the '
              'creatures.json Rare_Hunts block and the map data')
def rare_zones_cmd(do_build):
    """Rare Hunts in every zone (ACF-244): the zone event for the STOCK rares + rare elites of every open-world
    zone on the four continents - no loot changes (trophies / green / blue stay per-zone plan work).

    \b
    Survey (default): zones with their rares; per zone ok / flag (fewer than 2 usable rares: needs new rares
    via `rare plan --init`) / plan (owned by its rare plan) / city / nomap. A rare is left out (stock timer)
    when it is a quest kill target, its stock pool is already nested, spans zones or holds several rares.
    \b
    --build then, in order:
      zep world creature normal          (rare elites -> rank 4 rare: de-L33TER, creatures.json Rare_Hunts)
      zep world sql changed              (pools + 60 s respawn; the core loads ZEPRARE pools at BOOT: reboot)
      zep build patch-mpq -p A --parse-build   (ZepRaresData.lua: map bounds of every rare zone)
    Pools 247000-247999 (zone pools 247000+, one-rare pools 247100+).
    """
    from lib import rare_zones as rz
    if do_build:
        zones = rz.build(log=click.echo)
        from lib import rare_map
        click.echo(f'wrote {rare_map.write()}')
    else:
        zones = rz.classify(rz.survey())
    for zid, z in zones.items():
        out = '; '.join('%s (%s)' % (r['name'], why) for r, why in z['excluded'])
        click.echo(f"{rz.CONTINENTS[z['map']][:2]} {zid:5} {z['name'][:24]:24} {z['verdict']:5} "
                   f"{len(z['ok'])} ok" + (f"; out: {out}" if out else ''))
    flagged = [z['name'] for z in zones.values() if z['verdict'] == 'flag']
    click.echo(f"\nFLAGGED (need new rares): {', '.join(flagged) or '-'}")
    click.echo('NO STOCK RARE: ' + ', '.join(n for n, _ in rz.unrared_zones(zones)))


@rare.command('achievements')
@click.option('--apply', 'do_apply', is_flag=True, help='write the files and apply them to the DBC DB and the world DB')
def rare_achievements_cmd(do_apply):
    """One achievement per Rare Hunt zone: kill each of its rares (ACI-618). Default: list them, write nothing.

    \b
    Read from the live ZEPRARE zone pools, so apply a zone's SQL first. Runs AUTOMATICALLY in every PATCH-Z parse
    build (zep-legacy preprocessor `rare-achievement-sync`). Players see a change after that build AND a
    worldserver restart (server DBC + achievement_criteria_data are read at boot).
    Achievements 5400-5499, criteria 14200-15199, ids kept in zpaks/zep-rares/achievement_ids.json: never edit
    or drop an issued one (the worldserver deletes every character's row of an achievement that left the DBC).
    Kills from before the achievement existed do not count; the core keeps no record of them.
    """
    from pathlib import Path
    from commands.sql import run_mysql_query
    from lib import rare_achievements as ra
    from lib.dbc_utils import DBCConfig, run_sql

    cfg = DBCConfig.from_env(Path(__file__).parent.parent / '.env')

    def dbc_query(q):
        return run_sql(q, cfg, cfg.live)

    rows, changed = ra.generate(run_mysql_query, dbc_query, write=False)
    side = {-1: 'both', 0: 'Horde', 1: 'Alliance'}
    for zid, aid, z, retained in rows:
        click.echo(f"{aid}  {zid:>5} {z['name']:<24} {side[z['faction']]:<8} category {z['category']}  "
                   f"{len(z['rares']):>2} rares{'  RETAINED' if retained else ''}")
    click.echo(f"{len(rows)} zones, {sum(len(r[2]['rares']) for r in rows)} rares; SQL {'changed' if changed else 'unchanged'}")
    if do_apply:
        ok, message = ra.sync(run_mysql_query, dbc_query, lambda q: run_sql(q, cfg))
        click.echo(message)
        raise SystemExit(0 if ok else 1)
