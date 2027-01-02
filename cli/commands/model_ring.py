"""zep model ring-texture (ACF-230)."""
import click

from commands.model import model


@model.command('ring-texture')
@click.option('--model', 'only', multiple=True, help='Race/Sex, e.g. Orc/Male (default: every model in the table)')
@click.option('--write', is_flag=True, help='Write the recipes (and, for PATCH-Q, parsed-assets + manifest entries)')
@click.option('--bands', is_flag=True, help='Write the draenei band textures into zep-skin-expansion source-assets')
def model_ring_texture(only, write, bands):
    """ACF-230: rings, piercings and beard bands of the player models keep one colour on every skin.

    \b
    Moves the ring triangles from the skin's _Extra texture to a fixed file (table RINGS in cli/lib/ring_texture.py).
    Without --write it checks the files of the last build: no ring may still draw the skin's texture.

    \b
      zep model ring-texture                          # check all
      zep model ring-texture --bands                  # draenei band textures (PATCH-L)
      zep model ring-texture --model Orc/Male --write

    \b
    After --write:
      orc male     zep model posture (the Hunched body is built from the same recipes), PATCH-L
      worgen       PATCH-G parse build (only the recipe is written here)
      the others   PATCH-Q --build; never `zep model curate --apply` for this, it drifts
    Traps:
      - A new ring graft drawing the _Extra needs its geoset in RINGS; give a graft its own texture instead.
      - It runs on what ships today, as the last ops of each recipe. To change a model's earlier ops, take the
        ACF-230 ops out of its recipe first and run --write again at the end.
    """
    from lib import ring_texture as rt
    bad = 0
    for who in only or rt.RINGS:
        if bands:
            if rt.RINGS[who].get('overlay'):
                click.echo(f'  {rt.write_bands(who)}')
        elif write:
            for line in rt.apply(who):
                click.echo('  ' + line[:200])
        else:
            lines = rt.check(who)
            bad += len(lines)
            click.echo('\n'.join('  ' + x for x in lines) or f'  {who}: ok')
    if bad:
        raise SystemExit(1)
