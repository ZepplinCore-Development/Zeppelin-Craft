"""zep world terrain route-scenery (ACI-540)."""
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import click


def _scan(job):
    """Objects one stretch of a route runs through (own process: every stretch loads its own models)."""
    map_id, folder, pts, half, lo, hi = job
    from lib.route_scenery import Scenery
    xs, ys, zs = zip(*pts)
    s = Scenery(map_id, folder, (min(xs) - 3, min(ys) - 3, max(xs) + 3, max(ys) + 3),
                min(zs) + lo, max(zs) + hi, step=0.3)
    return s.clips(pts, half, lo, hi)


@click.command('route-scenery')
@click.argument('sql_file', type=click.Path(exists=True))
@click.option('--id', 'ids', type=int, multiple=True, required=True, help='Path id in the file (repeatable)')
@click.option('--map', 'map_id', type=int, default=0, show_default=True)
@click.option('--folder', default='AZEROTH', show_default=True, help="The map's folder under World/Maps")
@click.option('--half', type=float, default=0.6, show_default=True, help='Half width of the walker, yd')
@click.option('--low', type=float, default=0.4, show_default=True, help='Ignore what is lower than this over the route line')
@click.option('--high', type=float, default=3.2, show_default=True, help='Ignore what is higher (horse + rider = 3.2)')
def route_scenery(sql_file, ids, map_id, folder, half, low, high):
    """What does a straight-leg route run THROUGH, as the player sees it? (ACI-540)

    Reads the path points from SQL rows `(id, point, x, y, z, ...` (`waypoints` / `waypoint_data`),
    so a route is checked before it is applied. Every drawn object is tested against the legs: trees,
    hedges, carts, fences and buildings, with or without collision. The navmesh and the vmaps miss
    everything without collision: the Sacrifices horse passed both and ran through four hedges.

    Exit code 1 when a leg runs through something.

    \b
    Traps:
      - Base map only: terrain-swap tiles (Cata split ADTs) are not read.
      - Gameobjects and standing NPCs are not scenery: query `gameobject` / `creature` beside the route.
      - A floor that rises faster than the legs (bridge, stairs) shows up as its building: add points.
      - Fallen leaves and loose stones under --low are left out on purpose.

    \b
    Example:
      zep world terrain route-scenery 'zpaks/zep-gilneas-start/sql/zz_[I-499]_sacrifices.sql' --id 352310 --id 352312
    """
    text, jobs = open(sql_file, encoding='utf-8').read(), []
    for i in ids:
        rows = re.findall(rf'^\s*\({i}, (\d+), ([-\d.]+), ([-\d.]+), ([-\d.]+)', text, re.M)
        pts = [tuple(map(float, r[1:])) for r in sorted(rows, key=lambda r: int(r[0]))]
        if len(pts) < 2:
            raise click.ClickException(f'path {i}: {len(pts)} points found in the file')
        jobs += [(i, k, (map_id, folder.upper(), pts[k:k + 11], half, low, high)) for k in range(0, len(pts) - 1, 10)]
    bad = 0
    with ProcessPoolExecutor(4) as ex:
        for (i, k, _), hits in zip(jobs, ex.map(_scan, [j[2] for j in jobs])):
            for h in hits:
                bad += 1
                click.echo(f"path {i} leg {k + h['leg']}-{k + h['leg'] + 1}: {h['object']} at {h['at'][:2]}, "
                           f"{h['dist']} yd from the line, {h['low']} to {h['top']} yd over it")
    click.echo(f"{len(ids)} path(s), {bad} object hit(s)")
    sys.exit(1 if bad else 0)
