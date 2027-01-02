"""
Put a lost face layer back on an NPC bake (ACI-693).

Project Reforged's bakes of two forest trolls miss the CharSections facial hair layer (the white mask with coloured
feathers) that their CreatureDisplayInfoExtra rows ask for and every sibling row has. The HD layer files exist, so the
layer is composed onto the finished bake, exactly as the compositor does it. Nothing else covers the face region.
"""

import tempfile
from pathlib import Path

from .blp import read_blp, write_blp_dxt
from .compositor import _blit


def add_layer(data: bytes, pack: str, lower: str, upper: str) -> bytes:
    """Bake BLP bytes + the FaceLower / FaceUpper files of a pack (paths inside the pack folder) -> new bake bytes."""
    from lib.model_sources import pack_dir
    root = pack_dir(pack)
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'bake.blp'
        f.write_bytes(data)
        img = read_blp(f)
        for path, region in ((lower, 'FaceLower'), (upper, 'FaceUpper')):
            _blit(img, read_blp(root / path), region)
        write_blp_dxt(img, f)
        return f.read_bytes()
