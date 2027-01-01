"""`zep model mounts`: the retail mount models and what each takes to run in our client (ACF-068)."""
from collections import Counter
from pathlib import Path

import click

from commands.model import model


@model.command('mounts')
@click.option('-o', '--out', type=click.Path(file_okay=False), required=True, help='Output folder')
@click.option('--match', default='', help='Only models whose path or mount name contains this text')
@click.option('--workers', default=4, show_default=True)
def model_mounts(out, match, workers):
    """Survey the retail mount models we do not have yet: size, animations, risks and a render of each.

    Writes mounts.tsv / mounts.json, png/<no>.png and numbered contact sheets to OUT. Ships nothing: each model is
    converted in a temporary folder by the converter behind our shipped retail models (lib.retail.convert).

    \b
    Grades:
      A  converts clean, every animation a mount uses is there
      B  usable with a small step (fourth skin) or a small gap (an animation, many particles, big files)
      C  needs work first (see the risks column)
      X  file not readable or conversion failed

    \b
    Traps:
      - Flight and swimming use the swim animations 41/42 in this client, not the Fly ids.
      - Renders show Stand without particles and glow layers from particles; colours are approximate.
      - A full run takes about 8 minutes and 2 GB in all, whatever the number of workers: run it in the background.
      - New retail files that are not in the local store come from wago.tools, which refuses many requests at once:
        rows graded X with "not downloadable" are fetched on a repeat with --match and --workers 2.

    \b
    Example:
      /workspace/scripts/ac-heavy 4 -- python3 -m cli.zep model mounts -o /tmp/mounts
      zep model mounts -o /tmp/m --match "invincible"
    """
    from lib import retail_mounts as rm
    o = Path(out)
    rows = rm.survey(o, match, workers, log=click.echo)
    for p in rm.sheets(rows, o):
        click.echo(p)
    click.echo('grades: ' + ', '.join(f'{k} {v}' for k, v in sorted(Counter(r['grade'] for r in rows).items())))
