"""zep world showcase - release video + Discord card for a new quest hub or place (ACF-247)."""
import json

import click

from lib import showcase as sc


@click.group('showcase')
def showcase():
    """Release posts for new quest hubs and new places: ONE WebM - the 4 s scene fly-by on top, the card
    (title, blurb, givers + quests or features, zone map with the spot) static beneath it.

    \b
    One spec per showcase in cli/data/showcases/<key>.json is the template: copy the flow below
    for every new hub (type hub: givers + quests come from the DB) or place (type place: list
    its `features`). The video is `zep model scene` (offline: no restart, ~2 min on the iGPU),
    so it can be made as soon as the spawns' SQL is applied.
    \b
    Flow:
      zep world showcase init explorers_league_camp --type hub --name "Explorers' League Camp" \\
          --npc 9000016 --npc 9000017 --where "Windbreak Canyon" --issue ACI-510
      (edit the spec: blurb, camera facing/distance until the still frames the spot)
      zep world showcase still explorers_league_camp      one PNG at the middle of the move
      zep world showcase render explorers_league_camp     the scene WebM (quest-renders/showcases/KEY.webm)
      zep world showcase card explorers_league_camp       builds KEY_post.webm (scene + card) and prints the message
      zep world post add showcase explorers_league_camp   queue it (only content tested in ACF-219)
    \b
    Camera (spec `camera`): at [x y z] is the centre, facing = direction the camera looks (radians,
    as an orientation), distance/pitch frame it; the move orbits `turn` degrees while sliding
    `slide` yd the other way over `seconds`, at `time` (zone light). 1280x720, 24 fps, ~6 MB.
    """


@showcase.command('init')
@click.argument('key')
@click.option('--type', 'kind', type=click.Choice(['hub', 'place']), required=True)
@click.option('--name', required=True, help='card title')
@click.option('--npc', 'npcs', type=int, multiple=True, help='quest giver entry (hub); camera centres on them')
@click.option('--at', help='"x y z" camera centre (default: the givers\' spawns)')
@click.option('--map', 'map_id', type=int, default=None)
@click.option('--zone', default='', help='default: the first quest\'s zone')
@click.option('--where', default='', help='sub-area shown before the zone')
@click.option('--side', type=click.Choice(['', 'Alliance', 'Horde']), default='')
@click.option('--issue', default='', help='ACI-/ACF- of the content')
@click.option('--force', is_flag=True, help='overwrite an existing spec')
def showcase_init(key, kind, name, npcs, at, map_id, zone, where, side, issue, force):
    """Write a new spec (cli/data/showcases/KEY.json) to edit."""
    if sc.spec_path(key).exists() and not force:
        raise click.ClickException(f'{sc.spec_path(key)} exists (--force to overwrite)')
    xyz = [float(v) for v in at.replace(',', ' ').split()] if at else None
    s = sc.init(key, kind, name, npcs, at=xyz, map_id=map_id, zone=zone, where=where, side=side, issue=issue)
    click.echo(json.dumps(s, indent=1, ensure_ascii=False))
    click.echo(f'-> {sc.spec_path(key)}: fill in blurb{" and features" if kind == "place" else ""}, then `still`')


@showcase.command('still')
@click.argument('key')
@click.option('-o', '--out', type=click.Path(dir_okay=False), help='default: quest-renders/showcases/KEY.png')
def showcase_still(key, out):
    """One PNG at the spec's camera (the middle of the move) to check framing fast."""
    from pathlib import Path
    from lib import scene_offline as so
    s = sc.load(key)
    c = s['camera']
    out = Path(out) if out else sc.OUT_DIR / f'{key}.png'
    so.render(int(c['map']), tuple(c['at']), out, facing=c['facing'], distance=c['distance'], pitch_deg=c['pitch'],
              still=True, light_time=c['time'], width=c['width'], height=c['height'], log=click.echo)
    click.echo(out)


@showcase.command('render')
@click.argument('key')
def showcase_render(key):
    """Render the spec's WebM to quest-renders/showcases/KEY.webm."""
    try:
        sc.render(key, log=click.echo)
    except ValueError as e:
        raise click.ClickException(str(e))


@showcase.command('card')
@click.argument('key')
@click.option('--json', 'as_json', is_flag=True, help='the Discord payload')
def showcase_card(key, as_json):
    """Build the post video (KEY_card.png + KEY_post.webm) and show the Discord message (or --json)."""
    try:
        click.echo(json.dumps(sc.payload(key)[0], indent=1, ensure_ascii=False) if as_json else sc.text_preview(key))
    except ValueError as e:
        raise click.ClickException(str(e))


@showcase.command('list')
def showcase_list():
    """Specs and whether their video exists."""
    for p in sorted(sc.SPEC_DIR.glob('*.json')):
        s = sc.load(p.stem)
        v = sc.video_path(s)
        click.echo(f"{p.stem:<28} {s['type']:<6} {s['name']:<32} {s.get('issue', ''):<8} "
                   f"{'video ' + format(v.stat().st_size / 1e6, '.1f') + ' MB' if v.exists() else 'no video'}")
