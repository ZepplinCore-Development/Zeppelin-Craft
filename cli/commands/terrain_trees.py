"""zep world terrain trees (ACF-261)."""
import math

import click


@click.command('trees')
@click.argument('model')
@click.option('--box', type=float, nargs=4, metavar='X0 Y0 X1 Y1', help='World box')
@click.option('--near', type=float, nargs=3, metavar='X Y RADIUS', help='Circle, in place of --box')
@click.option('--map', 'map_id', type=int, default=0, show_default=True)
@click.option('--folder', default='AZEROTH', show_default=True, help="The map's folder under World/Maps")
@click.option('--sql', 'sql_file', type=click.Path(dir_okay=False), help='Write the spawns and zep_world_tree rows here')
@click.option('--entry', type=int, help='gameobject_template of the trees (with --sql)')
@click.option('--first-guid', type=int, help='First free gameobject guid (with --sql), < 16,777,215')
@click.option('--respawn', type=int, default=600, show_default=True, help='Seconds until a cut tree is back')
@click.option('--phase', type=int, default=1, show_default=True, help='phaseMask of the spawns')
@click.option('--skip', type=int, multiple=True, help='Leave this uid out (repeatable)')
def trees(model, box, near, map_id, folder, sql_file, entry, first_guid, respawn, phase, skip):
    """List the trees of the map by model name (regex), and write the SQL that makes them choppable. (ACF-261)

    The uids come from the live ADT tiles (MDDF). A tree placed twice on one spot is left out: cutting
    one of the two would show no change.

    \b
    Rules:
      - The uid belongs to the tile file: run this again for a tile that was edited or replaced.
      - Base map only: terrain-swap tiles have their own trees.
      - Rows are read at server start: spawns and zep_world_tree need a restart.
      - A new kind of tree needs its stump in Extensions/ZepWorldTrees (client), or it leaves none.

    \b
    Examples:
      zep world terrain trees ELWYNNTREEMID --near -9343 155 60
      zep world terrain trees ELWYNNTREEMID --near -9343 155 60 --sql out.sql --entry 9109901 --first-guid 9199001
    """
    from lib.world_trees import drop_doubles, find_trees, tree_sql
    if bool(box) == bool(near):
        raise click.UsageError('give --box or --near')
    if near:
        x, y, r = near
        box = (x - r, y - r, x + r, y + r)
    found = find_trees(folder.upper(), model, (min(box[0], box[2]), min(box[1], box[3]), max(box[0], box[2]), max(box[1], box[3])))
    if near:
        found = [t for t in found if math.dist((t.x, t.y), near[:2]) <= near[2]]
    good, double = drop_doubles([t for t in found if t.uid not in skip])
    for t in good:
        click.echo(f'{t.uid:>8} {t.model} {t.x:.1f} {t.y:.1f} {t.z:.1f} size {t.scale:.2f}')
    click.echo(f'{len(good)} trees; left out, two on one spot: {len(double)}')
    if sql_file:
        if not (entry and first_guid and good):
            raise click.UsageError('--sql needs --entry, --first-guid and at least one tree')
        if first_guid + len(good) >= 16777215:
            raise click.UsageError('gameobject guids must stay below 16,777,215')
        with open(sql_file, 'w', encoding='utf-8') as f:
            f.write(tree_sql(good, map_id, entry, first_guid, respawn, phase))
        click.echo(f'{sql_file}: guids {first_guid}-{first_guid + len(good) - 1}')
