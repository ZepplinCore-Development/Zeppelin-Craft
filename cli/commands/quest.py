"""zep world quest - new-quest diff against stock, offline quest log renders and Discord posts (ACF-243).

Renders are PNG panels drawn from the database in the look of our quest log, for sharing new
quests (e.g. Discord). They land in ZEP_QUEST_RENDER_DIR (default /workspace/project/quest-renders/<date>/).
"""
import click

from lib import quest_render as qr


@click.group()
def quest():
    """New-quest diff against stock AzerothCore and offline quest log renders (F-094).

    \b
    Build integration: `zep world sql changed` renders every custom quest that is new or changed
    since its last render (no game client, no restart needed: drawn from the DB).
    """


@quest.command('diff')
@click.option('--all', 'show_all', is_flag=True, help='also list baseline and up-to-date quests')
def quest_diff(show_all):
    """Custom quests (not in AC's base quest_template.sql / AC updates) and their render state.

    \b
    States: new / changed (render is stale) / rendered / baseline (existed before the first
    render run on 2026-12-12; render on request).
    """
    rows = qr.diff()
    counts = {}
    for q in rows:
        counts[q['state']] = counts.get(q['state'], 0) + 1
        if show_all or q['state'] not in ('baseline', 'rendered'):
            click.echo(f"{q['id']:>7}  {q['state']:<9} lvl {q['level']:>3}  {q['title']}"
                       + (f"  -> {q['file']}" if q.get('file') else ''))
    click.echo(f"{len(rows)} custom quests: " + ', '.join(f'{v} {k}' for k, v in sorted(counts.items())))


@quest.command('gates')
@click.option('--source', default=None, help='only changes whose source path contains this (e.g. individual-progression)')
@click.option('--field', default=None, help='only this gate field (e.g. PrevQuestID, MinLevel)')
@click.option('--id', 'qids', type=int, multiple=True, help='only these quest IDs (repeatable)')
@click.option('--all', 'show_all', is_flag=True, help='also list the mod-worgoblin race bits (4500+ rows)')
@click.option('--tsv', type=click.Path(dir_okay=False), default=None, help='also write every row to this TSV')
def quest_gates(source, field, qids, show_all, tsv):
    """Stock quests whose availability gates differ from stock AzerothCore, and the file responsible.

    \b
    Gates: quest_template MinLevel / AllowableRaces; quest_template_addon PrevQuestID,
    NextQuestID, ExclusiveGroup, BreadcrumbForQuestId, MaxLevel, AllowableClasses,
    RequiredSkillID/Points, Required{Min,Max}Rep{Faction,Value}.

    \b
    How: replays every world SQL file `zep world sql` applies, in apply order (~15 s). The state
    after the core-azerothcore base + AC update files is stock; each later write is credited to
    its file; the live DB is the truth. `unexplained` = a live value no replayed file produces
    (C++, a generator, a statement the parser skips - listed at the end - or a hand edit).
    Also lists "put back to stock": gates a module changed that a later zpak override restored.

    \b
    Reading the values:
      PrevQuestID  >0 = that quest must be rewarded first; <0 = it must be in the quest log
      NextQuestID  makes THIS quest a prerequisite of that one (trap: not "the next quest")
      ExclusiveGroup >0 = only one of the group; <0 = all of the group first
    mod-worgoblin's bulk `AllowableRaces | 256` (goblin with orc) and `| 2048` (worgen with human)
    is intended and hidden unless --all.

    \b
    Examples:
      zep world quest gates                                   # summary + every non-race change
      zep world quest gates --source individual-progression --field PrevQuestID
      zep world quest gates --id 1130 --id 1131
      zep world quest gates --tsv /tmp/gates.tsv
    """
    from collections import Counter
    from lib import quest_gates as g

    stock, rp, live, titles = g.audit(echo=click.echo)
    rows = g.changes(stock, rp, live, titles)
    if tsv:
        with open(tsv, 'w') as fh:
            fh.write('id\ttitle\ttable\tfield\tstock\tlive\tgroup\tsource\n')
            for r in rows:
                fh.write('\t'.join(str(r[k]) for k in ('id', 'title', 'table', 'field', 'stock', 'live', 'group', 'source')) + '\n')
        click.echo(f'wrote {len(rows)} rows to {tsv}')

    def keep(r):
        return ((not source or source in r['source'])
                and (not field or r['field'].lower() == field.lower())
                and (not qids or r['id'] in qids))
    rows = [r for r in rows if keep(r)]

    click.echo('\nChanged gates on stock quests, by source:')
    for (grp, f), n in sorted(Counter((r['group'], r['field']) for r in rows).items()):
        click.echo(f'  {n:>5}  {grp:<28} {f}')

    prev = {q: v.get('PrevQuestID', 0) for q, v in live[g.QA].items()}
    sprev = {q: v.get('PrevQuestID', 0) for q, v in stock[g.QA].items()}
    shown = [r for r in rows if show_all or not (r['group'] == 'mod-worgoblin' and r['field'] == 'AllowableRaces')]
    last = None
    for r in sorted(shown, key=lambda r: (r['group'], r['field'], r['source'], r['id'])):
        if (r['group'], r['field']) != last:
            last = (r['group'], r['field'])
            click.echo(click.style(f'\n{r["group"]} - {r["field"]}', bold=True))
        extra = ''
        if r['field'] == 'PrevQuestID':
            extra = f'  chain {g.chain_depth(r["id"], sprev)} -> {g.chain_depth(r["id"], prev)} quests before it'
        click.echo(f'  {r["id"]:>6}  {str(r["stock"]):>8} -> {str(r["live"]):<8} {r["title"][:40]:<40} '
                   f'{r["source"].split("/")[-1]}{extra}')

    ov = [o for o in g.overrides(stock, rp, live, titles)
          if (not field or o['field'].lower() == field.lower()) and (not qids or o['id'] in qids)]
    if ov:
        click.echo(click.style('\nPut back to stock by a later file:', bold=True))
        for o in ov:
            click.echo(f'  {o["id"]:>6}  {o["field"]:<14} {o["title"][:34]:<34} '
                       f'{o["changed_by"].split("/")[-1]} set {o["changed_to"]}, '
                       f'{o["restored_by"].split("/")[-1]} restored {o["stock"]}')
    if rp.skipped:
        click.echo(click.style(f'\n{len(rp.skipped)} quest statements not understood (custom quests are harmless):', bold=True))
        for src, st in rp.skipped:
            click.echo(f'  {src}: {" ".join(st.split())[:110]}')


@quest.command('render')
@click.argument('ids', nargs=-1, type=int)
@click.option('--changed', is_flag=True, help='render every new/changed custom quest (what sql changed runs)')
@click.option('--out', type=click.Path(file_okay=False), default=None, help='output folder (default <render dir>/<date>)')
def quest_render(ids, changed, out):
    """Draw quests as quest log panels (PNG, one per quest).

    \b
    Examples:
      zep world quest render 91237 91238
      zep world quest render --changed

    \b
    The panel shows level / side / zone / giver, title, objective summary, objective counters,
    description, reward choices and items (icons, quality colours), money (x Rate.RewardQuestMoney),
    XP at the quest level (x Rate.XP.Quest) and reputation factions. $N/$C/$R render as
    <name>/<class>/<race>. Output: ZEP_QUEST_RENDER_DIR (default /workspace/project/quest-renders/<date>/).
    """
    from pathlib import Path
    if changed:
        done = qr.render_changed(echo=click.echo)
    elif ids:
        done = qr.render(ids, echo=click.echo, outdir=Path(out) if out else None)
    else:
        raise click.UsageError('give quest IDS or --changed')
    click.echo(f'{len(done)} render(s)')


@quest.command('post')
@click.argument('ids', nargs=-1, type=int)
@click.option('--new', 'new', is_flag=True, help='post every rendered quest whose current render is not posted yet')
@click.option('--dry-run', is_flag=True, help='show what would be posted, send nothing')
@click.option('--mark-posted', is_flag=True, help='record the quests as posted WITHOUT sending (ported Blizzard / test quests)')
@click.option('--yes', is_flag=True, help='allow posting more than 5 quests in one go')
@click.option('--channel', default=None, help='channel name or id when posting as the chat bot (default: ~/.config/zep/discord_quests.channel)')
@click.option('--now', is_flag=True, help='send immediately instead of queueing (takes no queue day)')
def quest_post(ids, new, dry_run, mark_posted, yes, channel, now):
    """Queue new quests for the daily 08:00 AWST Discord release (`zep world post`), or --now send
    them at once: one message per quest with the heading "New quest in <zone>", the quest log panel
    and the world map with POI areas in one image. Re-renders first if the quest changed since its
    last render, so `post ID` alone is enough. Queue only quests that passed their ACF-219 test.

    \b
    Examples:
      zep world quest post --new --dry-run
      zep world quest post 91237 91238          (queued: one a day)
      zep world quest post 91237 --now          (sent immediately)

    \b
    Setup (once), either:
      - as the WoWChat bot: its token (the wowchat container's TOKEN env) in ~/.config/zep/discord_bot.token,
        the channel name in ~/.config/zep/discord_quests.channel (or --channel). The bot needs Send
        Messages, Embed Links and Attach Files in that channel.
      - or a channel webhook URL in ~/.config/zep/discord_quests.webhook (env ZEP_DISCORD_QUEST_WEBHOOK).
    Never commit either.
    Posting is manual on purpose: `sql changed` re-renders on every tweak, a post is public and stays.
    A quest is "posted" for the render hash it was posted with; edit the quest and --new offers it again.
    Ported retail quests (Gilneas 14xxx/24xxx, Kezan) render too: --mark-posted them so --new skips them.
    """
    from lib import post_queue as pq
    queued = {int(r) for r in pq.pending_ids('quest')}
    from lib import rare as rl              # rare trophy quests ride on the rare's card (ACF-244)
    rare_q = range(rl.QUEST_BASE, rl.QUEST_BASE + rl.QUEST_SPAN)
    todo = list(ids) or ([q for q in qr.unposted() if q not in queued and q not in rare_q] if new else None)
    if todo is None:
        raise click.UsageError('give quest IDS or --new')
    if not todo:
        click.echo('nothing new to post')
        return
    if mark_posted:
        qr.mark_posted(todo)
        click.echo(f'{len(todo)} marked posted (nothing sent)')
        return
    if dry_run:
        qr.post(todo, echo=click.echo, dry_run=True, channel=channel)
        click.echo('(--now sends these immediately; without it they join the daily queue)')
        return
    try:
        if now:
            if len(todo) > 5 and not yes:
                raise click.UsageError(f'{len(todo)} quests now: check with --dry-run, then add --yes')
            for q in todo:
                pq.post_now(pq.quest_item(q), channel=channel, log=click.echo)
            click.echo(f'{len(todo)} posted now')
        else:
            pq.add([pq.quest_item(q) for q in todo])
            for it in pq.load()['items']:
                if it['kind'] == 'quest' and int(it['ref']) in todo:
                    click.echo(f"{it['ref']}: queued for {it['date']} 08:00 AWST")
    except (RuntimeError, ValueError) as e:
        raise click.ClickException(str(e))


@quest.command('poi-area')
@click.argument('quest_id', type=int)
@click.option('--idx', 'idx1', type=int, required=True, help='quest_poi id (Idx1) whose points are replaced')
@click.option('--entry', type=int, required=True, help='creature entry whose spawns + waypoint path make the area')
@click.option('--pad', type=float, default=40.0, show_default=True, help='yards around the outermost points')
@click.option('--out', type=click.Path(dir_okay=False), default=None, help='write the SQL here (else print it)')
def quest_poi_area(quest_id, idx1, entry, pad, out):
    """Rebuild a quest POI polygon from where its creature really is: spawns plus waypoint path.

    \b
    Hull padded --pad yd, capped at 12 points (more = client #132 when the map draws it), every
    spawn/path point stays inside. Only quest_poi_points of QuestID+Idx1 are replaced; the quest_poi
    header (ObjectiveIndex, WorldMapAreaId) stays as it is. Use it for roaming targets whose stock
    POI is a single point.
    \b
    Example (Steelsnap patrols a ~390 x 340 yd loop; stock POI was one dot on its edge):
      zep world quest poi-area 1131 --idx 1 --entry 4548 \\
          --out "zpaks/core-azerothcore/sql/zz_[I-518]_steelsnap_poi.sql"
    """
    from pathlib import Path
    from lib import quest_poi_area as pa
    pts = pa.creature_points(entry)
    if not pts:
        raise click.ClickException(f'creature {entry} has no spawns')
    ring = pa.area(pts, pad=pad)
    text = pa.sql(quest_id, idx1, ring, f'quest {quest_id} POI {idx1}: hull of creature {entry} spawns + path '
                                        f'({len(pts)} points), padded {pad:g} yd, {len(ring)} vertices '
                                        f'(zep world quest poi-area)')
    if out:
        Path(out).write_text(text)
        click.echo(f'wrote {out} ({len(ring)} points from {len(pts)})')
    else:
        click.echo(text)


@quest.command('loremaster')
@click.option('--dry-run', is_flag=True, help='print the per-zone plan, write nothing')
def quest_loremaster(dry_run):
    """Regenerate the ACF-245 per-zone Loremaster achievements (Eastern Kingdoms + Kalimdor).

    \b
    Writes zpaks/zep-legacy/dbc/[AUTO,F-245]_achievement.sql + _achievement_criteria.sql and keeps
    ids stable in zpaks/zep-legacy/loremaster_ids.json (character progress is keyed on them).
    One achievement per zone and side (type 11, zone id = QuestSortID), stock 1676/1677/1678/1680
    become type 8 metas over them; The Loremaster 1681/1682 is untouched.
    Runs AUTOMATICALLY in every PATCH-Z parse build (zep-legacy preprocessor `loremaster-sync`,
    before dbc-export): it regenerates from the live world DB and applies the SQL to the DBC DB.
    Run it by hand to preview (--dry-run) or outside a build; then apply with
      zep dbc edit modify "zpaks/zep-legacy/dbc/[AUTO,F-245]_achievement.sql"   (and _criteria)
    An issued achievement is never dropped (the worldserver deletes every character's row of an
    achievement missing from the DBC at startup): one the rules stop producing is kept, out of the
    meta, and listed as RETAINED. To really retire one, remove its key from loremaster_ids.json
    after checking no character holds it.
    Traps: side comes from the quest giver's faction, never AllowableRaces alone (mostly 0);
    requirement = 90% of achievable quests (stock Outland/Northrend level) so one broken quest never blocks a zone.
    """
    from pathlib import Path as _P
    from commands.sql import run_mysql_query
    from lib.dbc_utils import run_sql, DBCConfig
    from lib import loremaster as lm

    cfg = DBCConfig.from_env(_P(__file__).parent.parent / '.env')
    rows, _, metas, changed = lm.generate(run_mysql_query, lambda s: run_sql(s, cfg, cfg.live), write=not dry_run)
    side = {-1: 'both', 0: 'Horde', 1: 'Alliance'}
    for r in rows:
        tag = 'RETAINED, not in meta' if r['retained'] else ('' if r['in_meta'] else 'race-only, not in meta')
        click.echo(f"{r['continent']:<17} {r['zone']:>5} {r['name']:<34} {side[r['faction']]:<8} "
                   f"{r['required']:>4}/{r['available']:<4} {tag}")
    click.echo(f"{len(rows)} zone achievements; meta children: {metas}; "
               f"{'SQL changed' if changed else 'SQL unchanged'}")
    if not dry_run and changed:
        click.echo(f'wrote {lm.SQL_ACH.name}, {lm.SQL_CRIT.name}')


@quest.command('escort-test')
@click.argument('quest_id', type=int)
@click.option('--giver', type=int, required=True, help='Escort NPC entry (walks its script_waypoint route)')
@click.option('--ambush', type=int, default=None, help='Entry the script summons as an ambush')
@click.option('--ambush-wp', type=int, default=None, help='script_waypoint id the ambush fires at')
@click.option('--credit-wp', type=int, default=None, help='script_waypoint id the credit fires at')
@click.option('--char', default='Escortpk', show_default=True)
@click.option('--instance', type=int, default=7, show_default=True,
              help='Own agent-wow instance n (account ZEPRARE<n>, GM; port from `zep client bot-ports`)')
@click.option('--race', default='tauren', show_default=True)
@click.option('--level', type=int, default=32, show_default=True)
@click.option('--dz', 'dz_max', type=float, default=0.6, show_default=True,
              help='Max |giver z - floor| for a sample')
@click.option('--minutes', type=int, default=12, show_default=True)
def quest_escort_test(quest_id, giver, ambush, ambush_wp, credit_wp, char, instance, race, level, dz_max, minutes):
    """ACF-219 Track A test of a C++ escort: accept -> follow -> ambush -> credit (ACI-228).

    \b
    Rebuilds --char fresh at the giver, god mode on (.gm off), follows the
    giver and fights what attacks it. Checks: the giver's sampled positions
    on the floor (heightmap), every --ambush summon on the floor, the ambush
    and credit firing at the named waypoints, and the quest completing.
    Samples are spline start points as the client receives them, not a
    continuous track: pair with `zep world terrain route --id GIVER` for the
    legs, and a Track B shot for animations.
    \b
    Example (Homeward Bound):
      zep world quest escort-test 4770 --giver 10427 --ambush 4107 --ambush-wp 37 --credit-wp 58
    """
    import sys
    from lib import escort_test
    ok = escort_test.run(quest_id, giver, ambush, ambush_wp, credit_wp, char, instance, race=race,
                         level=level, dz_max=dz_max, minutes=minutes, log=click.echo)
    sys.exit(0 if ok else 1)
