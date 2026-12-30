"""Discord release queue: one new quest (ACF-243), rare (ACF-244) or showcase video (ACF-247) a day at 08:00 AWST.

zep owns the queue and publishes it as static files; WoWChat (ACF-246, discord.post_queue_url) is the
scheduler. Every 5 min from post_time to midnight AWST it fetches queue.json and, unless an item's exact
`footer` text is already among the channel's last 50 messages, posts the item dated today (content +
embed + attached card). One post a day; never yesterday's. The channel is pinned in wowchat.conf
(post_queue_channel): a queue.json channel_id that differs makes the bot skip and log. No state flows
back: `sync` reads the channel history with the bot token and marks items whose footer it finds.

Dates: every unposted item gets one day, in queue order, from the first free slot (today if it is
still before post_time AWST and nothing went out today, else tomorrow). They are re-packed on every
change, so dropping or moving an item never leaves a gap and never puts two on a day.

Priority: features before content. Waiting items are kept sorted by PRIORITY (feature announcements 0,
everything else - quests, rares, showcases - 1), stable, so `move` orders items within a priority but can
never put content ahead of a waiting feature announcement.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import time
from pathlib import Path
from zoneinfo import ZoneInfo

CRAFT = Path(__file__).resolve().parents[2]
QUEUE_DIR = Path(os.environ.get('ZEP_POST_QUEUE_DIR', CRAFT.parent / 'nginx/wow/db/posts'))
QUEUE = QUEUE_DIR / 'queue.json'
PUBLIC_URL = 'http://159.196.84.172:8111/db/posts/queue.json'
TZ = 'Australia/Perth'
POST_TIME = '08:00'
PRIORITY = {'announce': 0}                  # lower posts first; kinds not listed = 1 (content)


def priority(it: dict) -> int:
    return PRIORITY.get(it['kind'], 1)


def load() -> dict:
    if QUEUE.exists():
        return json.loads(QUEUE.read_text())
    return {'version': 1, 'tz': TZ, 'post_time': POST_TIME, 'channel_id': '', 'items': []}


def _tz():
    try:
        return ZoneInfo(TZ)
    except Exception:                        # no tzdata in the CC image; Perth is UTC+8 with no DST
        return dt.timezone(dt.timedelta(hours=8), 'AWST')


def _now():
    return dt.datetime.now(_tz())


def first_slot(q: dict) -> dt.date:
    now = _now()
    hh, mm = (int(x) for x in q.get('post_time', POST_TIME).split(':'))
    today = now.date()
    sent_today = any(i.get('posted') and not i.get('forced') and i.get('date') == today.isoformat()
                     for i in q['items'])
    if (now.hour, now.minute) < (hh, mm) and not sent_today:
        return today
    return today + dt.timedelta(days=1)


def repack(q: dict) -> dict:
    """Sort unposted items by priority (stable: queue order within a priority), then give them consecutive
    days from the first free slot, skipping days already used."""
    q['items'] = ([i for i in q['items'] if i.get('posted')] +
                  sorted((i for i in q['items'] if not i.get('posted')), key=priority))
    used = {i['date'] for i in q['items'] if i.get('posted') and i.get('date') and not i.get('forced')}
    d = first_slot(q)
    for it in q['items']:
        if it.get('posted'):
            continue
        while d.isoformat() in used:
            d += dt.timedelta(days=1)
        it['date'] = d.isoformat()
        d += dt.timedelta(days=1)
    return q


def save(q: dict):
    QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    if not q.get('channel_id'):
        from lib import quest_render as qr
        bot = qr.bot_target(None)
        if bot:
            q['channel_id'] = bot[1]
    repack(q)
    tmp = QUEUE.with_suffix('.tmp')
    tmp.write_text(json.dumps(q, indent=1))
    tmp.replace(QUEUE)                       # atomic: WoWChat never reads half a file


def _item(kind: str, ref: str, payload: dict, png: Path) -> dict:
    iid = f'{kind}-{ref}'
    img = f'{iid}{png.suffix.lower()}'      # .png card, or a showcase's .webm (WoWChat attaches it by name)
    QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(png, QUEUE_DIR / img)
    payload = json.loads(json.dumps(payload).replace(f'attachment://{png.name}', f'attachment://{img}'))
    payload.pop('username', None)            # the bot posts under its own name
    footer = payload['embeds'][0]['footer']['text']     # WoWChat matches the channel history on this exact text
    if len(payload['content']) > 2000:
        raise ValueError(f'{iid}: content over 2000 characters')
    return {'id': iid, 'kind': kind, 'ref': ref, 'date': None, 'footer': footer, 'content': payload['content'],
            'embed': payload['embeds'][0], 'image': img, 'added': time.strftime('%Y-%m-%d %H:%M:%S')}


def quest_item(qid: int) -> dict:
    from lib import quest_render as qr
    payload, png = qr.post_payload(int(qid))
    return _item('quest', str(qid), payload, png)


def rare_item(zone_name: str, key: str, redraw=False) -> dict:
    """redraw=True draws the card again even if the rare's plan is unchanged (the drawing code or text changed)."""
    from lib import rare as rl
    from lib import rare_render as rr
    plan = json.loads(rl.plan_path(zone_name).read_text())
    ent = rl.entries(plan)   # generated rares, then stock rares with a trophy quest
    i = next((n for n, e in enumerate(ent) if e[0] == key), None)
    if i is None:
        raise ValueError(f"no rare '{key}' in {zone_name}: {[e[0] for e in ent]}")
    payload, png = rr.payload(plan, i, log=lambda s: None, redraw=redraw)
    it = _item('rare', str(ent[i][2]['entry']), payload, png)
    it['plan'] = dict(zone=zone_name, key=key)
    return it


def announce_item(key: str) -> dict:
    """Feature announcement: the whole text in the message content (searchable), the card as the embed image."""
    from lib import announce as an
    payload, png = an.payload(key)
    return _item('announce', key, payload, png)


def showcase_item(key: str) -> dict:
    """Card PNG as the embed image; the WebM as `files` = a second message right under it (WoWChat and post_now)."""
    from lib import showcase as sc
    payload, png, extra = sc.payload(key)
    it = _item('showcase', key, payload, png)
    it['files'] = []
    for n, f in enumerate(extra):
        name = f"{it['id']}-{n + 1}{f.suffix.lower()}"
        shutil.copyfile(f, QUEUE_DIR / name)
        it['files'].append(name)
    return it


def add(items: list[dict], refresh=False) -> list[dict]:
    """Append items (refresh=True re-renders an unposted one in place, keeping its slot).
    Syncs from the channel first: an item that went out at 08:00 but is not marked posted yet looks unposted,
    and a refresh would re-date it and post it AGAIN (Rare Hunts announcement, 2026-12-16)."""
    try:
        sync(log=lambda *_: None)
    except Exception as e:   # noqa: BLE001 - offline: say so, the caller decides
        print(f'warning: could not sync posted items from the channel ({e}); run `zep world post sync`')
    q = load()
    have = {i['id']: n for n, i in enumerate(q['items'])}
    out = []
    for it in items:
        if it['id'] in have:
            old = q['items'][have[it['id']]]
            if old.get('posted'):
                raise ValueError(f"{it['id']} was already posted on {old['date']}")
            if not refresh:
                raise ValueError(f"{it['id']} is already queued for {old['date']} (use --refresh to re-render it)")
            q['items'][have[it['id']]] = {**it, 'added': old['added']}
        else:
            q['items'].append(it)
        out.append(it)
    save(q)
    return out


def move(iid: str, position: int):
    q = load()
    pend = [i for i in q['items'] if not i.get('posted')]
    it = next((i for i in pend if i['id'] == iid), None)
    if not it:
        raise ValueError(f'{iid} is not waiting in the queue')
    pend.remove(it)
    pend.insert(max(0, position - 1), it)
    q['items'] = [i for i in q['items'] if i.get('posted')] + pend
    save(q)


def drop(iid: str):
    q = load()
    it = next((i for i in q['items'] if i['id'] == iid and not i.get('posted')), None)
    if not it:
        raise ValueError(f'{iid} is not waiting in the queue')
    q['items'].remove(it)
    for n in [it['image']] + it.get('files', []):
        (QUEUE_DIR / n).unlink(missing_ok=True)
    save(q)


def sync(log=print, limit=200) -> list[str]:
    """Mark items posted from the channel history (embed footer = 'Quest N' / 'Rare N')."""
    import requests
    from lib import quest_render as qr
    q = load()
    bot = qr.bot_target(q.get('channel_id') or None)
    if not bot:
        raise RuntimeError(f'no bot token: {qr.BOT_TOKEN_FILE}')
    h = {'Authorization': f'Bot {bot[0]}'}
    seen, before = {}, None
    while len(seen) < 10000 and limit > 0:
        prm = {'limit': min(100, limit)} | ({'before': before} if before else {})
        r = requests.get(f'{qr.DISCORD_API}/channels/{bot[1]}/messages', headers=h, params=prm, timeout=30)
        r.raise_for_status()
        msgs = r.json()
        if not msgs:
            break
        for m in msgs:
            for e in m.get('embeds', []):
                foot = (e.get('footer') or {}).get('text', '')
                if foot:
                    seen.setdefault(foot, (m['id'], m['timestamp']))
        before, limit = msgs[-1]['id'], limit - len(msgs)
    done = []
    for it in q['items']:
        if it.get('posted') or it['footer'] not in seen:
            continue
        mid, ts = seen[it['footer']]
        at = dt.datetime.fromisoformat(ts).astimezone(_tz())
        it.update(posted=at.strftime('%Y-%m-%d %H:%M:%S'), message=mid, date=at.date().isoformat())
        _record(it, mid)
        done.append(it['id'])
        log(f"{it['id']}: posted {it['posted']} AWST")
    save(q)
    return done


def _record(it: dict, mid: str):
    """Keep the ACF-243 / ACF-244 manifests in step, so `--new` never re-posts a queued item."""
    if it['kind'] == 'quest':
        from lib import quest_render as qr
        m = qr.load_manifest()
        r = m['rendered'].get(it['ref'])
        if r:
            m.setdefault('posted', {})[it['ref']] = {'hash': r['hash'], 'at': it['posted'], 'queue': True}
            qr.save_manifest(m)
    elif it.get('plan'):
        from lib import rare as rl
        from lib import rare_render as rr
        plan = json.loads(rl.plan_path(it['plan']['zone']).read_text())
        i = next(n for n, e in enumerate(rl.entries(plan)) if e[0] == it['plan']['key'])
        rr.mark_posted(it['ref'], plan, i, at=it['posted'], message_id=mid)


def _mime(name: str) -> str:
    return {'.webm': 'video/webm', '.mp4': 'video/mp4', '.gif': 'image/gif'}.get(Path(name).suffix.lower(), 'image/png')


def pending_ids(kind: str | None = None) -> set[str]:
    return {i['ref'] for i in load()['items'] if not i.get('posted') and (kind is None or i['kind'] == kind)}


def post_now(item: dict | str, channel=None, log=print) -> dict:
    """Send one item immediately (a queued id, or a fresh item from quest_item/rare_item).

    Takes no queue day: the item is stored as posted + forced, and the daily schedule stays as it is.
    Runs `sync` first so a day already used by WoWChat is never handed out again."""
    import requests
    from lib import quest_render as qr
    sync(log=lambda s: None)
    q = load()
    iid = item if isinstance(item, str) else item['id']
    old = next((i for i in q['items'] if i['id'] == iid), None)
    if old and old.get('posted'):
        raise ValueError(f"{iid} was already posted on {old['posted']}")
    it = old if isinstance(item, str) else {**item, **({'added': old['added']} if old else {})}
    if it is None:
        raise ValueError(f'{iid} is not in the queue')
    bot = qr.bot_target(channel or q.get('channel_id') or None)
    if not bot:
        raise RuntimeError(f'no bot token: {qr.BOT_TOKEN_FILE}')
    payload = {'content': it['content'], 'embeds': [it['embed']]}
    url, auth = f"{qr.DISCORD_API}/channels/{bot[1]}/messages", {'Authorization': f'Bot {bot[0]}'}

    def send(names, data):
        handles = [(QUEUE_DIR / n).open('rb') for n in names]
        try:
            return requests.post(url, timeout=60, headers=auth, data=data,
                                 files={f'files[{k}]': (n, fh, _mime(n)) for k, (n, fh) in enumerate(zip(names, handles))})
        finally:
            for fh in handles:
                fh.close()
    resp = send([it['image']], {'payload_json': json.dumps(payload)})
    if resp.status_code >= 300:
        raise RuntimeError(f"{iid}: Discord answered {resp.status_code} {resp.text[:200]}")
    if it.get('files'):              # follow-up message right under the card: a message's attachments draw above
        r2 = send(it['files'], {})       # its embed (same as WoWChat)
        if r2.status_code >= 300:
            raise RuntimeError(f"{iid}: card posted, but Discord answered {r2.status_code} to the video: {r2.text[:200]}")
    now = _now()
    it.update(posted=now.strftime('%Y-%m-%d %H:%M:%S'), message=resp.json().get('id'), date=now.date().isoformat(),
              forced=True)
    q['items'] = [i for i in q['items'] if i['id'] != iid] + [it]
    _record(it, it['message'])
    save(q)
    log(f'{iid}: posted now')
    return it
