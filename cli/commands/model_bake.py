"""`zep model component-bake`: a modelled armour set into 3.3.5 body component textures (ACI-121)."""
from pathlib import Path

import click

from commands.model import model

CRAFT = Path(__file__).resolve().parents[2]


@model.command('component-bake')
@click.argument('set_name')
@click.option('--zpak', default='zep-legacy', show_default=True, help='Zpak that ships the BLPs')
@click.option('--sheet', type=click.Path(dir_okay=False), default=None, help='Also save a PNG of every component')
@click.option('--write', is_flag=True, help='Write the BLPs (default: bake and report only)')
def model_component_bake(set_name, zpak, sheet, write):
    """Bake a modelled armour set (FBX in the Asset Library) into Item/TextureComponents BLPs.

    For a set whose maker modelled chest plate, belt and gauntlets as geometry and textured the body in the retail
    HD layout: the body atlas is cropped per region and the add-on pieces are projected onto it. 512x256 per
    TorsoUpper, palettised, _U names. BLPs are not in git: this command and the library archive are their source.

    \b
    Traps:
      - The client loads <name>_U.blp first and tries _M / _F only when no _U exists, in any patch.
      - Component BLPs must be palettised (encoding 1); the compositor cannot read DXT.
      - --write also drops the parsed-assets copies: the packer skips a same-size file.
      - Sets are described in cli/lib/component_bake.py (SETS): material slots, ray lengths, schemes.

    \b
    Example (Judgement, by TomKek):
      zep model component-bake tomkek-judgment --sheet /tmp/t2.png --write
    """
    from lib import component_bake as cb
    if set_name not in cb.SETS:
        raise click.ClickException(f"unknown set; known: {', '.join(cb.SETS)}")
    out = cb.bake(set_name, CRAFT.parent / 'Zeppelin-Tools/Asset Library')
    mpq = CRAFT / 'zpaks' / zpak / 'mpq'
    if not (mpq / 'source-assets').is_dir():
        raise click.ClickException(f'{zpak} has no mpq/source-assets')
    for rel, im in sorted(out.items()):
        if write:
            cb.write_component_blp(im, mpq / 'source-assets/ITEM/TEXTURECOMPONENTS' / rel)
            (mpq / 'parsed-assets/ITEM/TEXTURECOMPONENTS' / rel).unlink(missing_ok=True)
        click.echo(f"{'wrote' if write else 'baked'} {im.width}x{im.height} {rel}")
    if sheet:
        from PIL import Image, ImageDraw
        cols, items = 6, sorted(out.items(), key=lambda kv: (kv[0].split('/')[0], kv[0]))
        img = Image.new('RGB', (cols * 340, -(-len(items) // cols) * 180), (255, 0, 255))
        draw = ImageDraw.Draw(img)
        for i, (rel, im) in enumerate(items):
            x, y = i % cols * 340, i // cols * 180
            im = im.resize((330, 330 * im.height // im.width))
            img.paste(im, (x, y + 12), im)
            draw.text((x, y), rel.split('_B_01')[-1], fill='white')
        img.save(sheet)
