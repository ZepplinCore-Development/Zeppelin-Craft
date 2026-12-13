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
    rare_q = range(rl.QUEST_BASE, rl.QUEST_BASE + 1000)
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
