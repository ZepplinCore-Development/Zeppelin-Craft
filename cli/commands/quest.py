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
def quest_post(ids, new, dry_run, mark_posted, yes, channel):
    """Post new quests to the server Discord (channel webhook): one message per quest with the
    heading "New quest in <zone>", the quest log panel and the world map with POI areas in one image.
    Re-renders first if the quest changed since its last render, so `post ID` alone is enough.

    \b
    Examples:
      zep world quest post --new --dry-run
      zep world quest post 91237 91238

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
    todo = list(ids) or (qr.unposted() if new else None)
    if todo is None:
        raise click.UsageError('give quest IDS or --new')
    if not todo:
        click.echo('nothing new to post')
        return
    if mark_posted:
        qr.mark_posted(todo)
        click.echo(f'{len(todo)} marked posted (nothing sent)')
        return
    if len(todo) > 5 and not dry_run and not yes:
        raise click.UsageError(f'{len(todo)} quests: check with --dry-run, then add --yes (or --mark-posted the ones to skip)')
    try:
        done = qr.post(todo, echo=click.echo, dry_run=dry_run, channel=channel)
    except RuntimeError as e:
        raise click.ClickException(str(e))
    if not dry_run:
        click.echo(f'{len(done)} posted')
