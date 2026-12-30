"""zep world post - the daily Discord release queue (ACF-244 / ACF-243 / ACF-246)."""
import json

import click

from lib import post_queue as pq


@click.group('post')
def post():
    """Daily Discord release queue: one new quest or rare a day at 08:00 AWST in #warcraft.

    \b
    Consistent releases beat bursts: content lands in batches, the queue spreads it out
    and gives each item a day of talk. zep publishes nginx/wow/db/posts/queue.json + one card
    PNG per item; WoWChat (discord.post_queue_url / post_queue_channel) posts the item dated
    today, matching its exact `footer` against the last 50 channel messages, so a restart
    never double-posts and a missed 08:00 still posts later that day (never the next).
    \b
    Rules:
      - Queue only content that passed its ACF-219 test (same rule as posting now).
      - Dates are re-packed on every change: one item a day, no gaps.
      - Features before content: announcements always post before waiting quests, rares and
        showcases (PRIORITY in lib/post_queue.py); `move` orders items within a priority.
      - `sync` marks items posted from the channel history and updates the quest/rare manifests.
      - `zep world quest post` / `zep world rare post` QUEUE by default; `--now` (or
        `zep world post now ITEM`) sends immediately and takes no queue day: corrections, urgent news.
    \b
    Examples:
      zep world post add quest 244100 244101
      zep world post add rare "Thousand Needles" grakhoof kreeshala sunpelt
      zep world post add showcase explorers_league_camp      (video; zep world showcase)
      zep world post add announce rare_hunts                 (feature card + text; zep world announce)
      zep world post list
      zep world post move rare-9440002 1
      zep world post drop quest-244100
      zep world post sync
      zep world post now rare-9440000
    """


@post.command('add')
@click.argument('kind', type=click.Choice(['quest', 'rare', 'showcase', 'announce']))
@click.argument('refs', nargs=-1, required=True)
@click.option('--refresh', is_flag=True, help='re-render an item already queued, keeping its day')
def post_add(kind, refs, refresh):
    """Queue quests (IDS), rares (ZONE_NAME KEY...), showcases or announcements (KEY...) in the order given."""
    if kind == 'quest':
        items = [pq.quest_item(int(r)) for r in refs]
    elif kind in ('showcase', 'announce'):
        try:
            items = [(pq.showcase_item if kind == 'showcase' else pq.announce_item)(r) for r in refs]
        except ValueError as e:
            raise click.ClickException(str(e))
    else:
        if len(refs) < 2:
            raise click.ClickException('rare needs ZONE_NAME then one or more rare keys')
        items = [pq.rare_item(refs[0], k, redraw=refresh) for k in refs[1:]]
    try:
        pq.add(items, refresh=refresh)
    except ValueError as e:
        raise click.ClickException(str(e))
    _list(only=[i['id'] for i in items])


def _list(only=None, show_posted=False):
    q = pq.load()
    for it in q['items']:
        if only and it['id'] not in only:
            continue
        if it.get('posted') and not show_posted:
            continue
        state = f"posted {it['posted']}" if it.get('posted') else 'queued'
        click.echo(f"{it['date']}  {it['id']:<16} {it['embed']['title']:<36} {state}")
    if not only:
        pend = [i for i in q['items'] if not i.get('posted')]
        click.echo(f"{len(pend)} waiting; last day {pend[-1]['date'] if pend else '-'}; {pq.PUBLIC_URL}")


@post.command('list')
@click.option('--all', 'show_all', is_flag=True, help='include posted items')
def post_list(show_all):
    """Show the queue with each item's day (08:00 AWST)."""
    _list(show_posted=show_all)


@post.command('move')
@click.argument('item_id')
@click.argument('position', type=int)
def post_move(item_id, position):
    """Move a waiting item to POSITION (1 = next to go out)."""
    try:
        pq.move(item_id, position)
    except ValueError as e:
        raise click.ClickException(str(e))
    _list()


@post.command('drop')
@click.argument('item_id')
def post_drop(item_id):
    """Take a waiting item out of the queue."""
    try:
        pq.drop(item_id)
    except ValueError as e:
        raise click.ClickException(str(e))
    _list()


@post.command('sync')
def post_sync():
    """Mark items posted from the channel history (exact footer match)."""
    done = pq.sync(log=click.echo)
    click.echo(f'{len(done)} newly marked posted')


@post.command('now')
@click.argument('item_id')
def post_now_cmd(item_id):
    """Send a queued item immediately; the rest of the schedule keeps its days."""
    try:
        pq.post_now(item_id, log=click.echo)
    except (ValueError, RuntimeError) as e:
        raise click.ClickException(str(e))
