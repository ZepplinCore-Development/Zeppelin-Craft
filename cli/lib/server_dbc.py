"""Server DBC check (ACI-570): data/dbc must be a byte copy of cli/DBC Exports.

The worldserver reads its DBCs from data/dbc. Our custom rows (areas, achievements, spells,
factions, displays) only exist in the files built into ``cli/DBC Exports``. Anything that writes
client-extracted DBCs into data/dbc (``map_extractor`` with its default ``-e 7``, then
``cp -r dbc ... /output/``) leaves the server on a stock set, and a boot on it deletes custom
achievements for every character.
"""
from __future__ import annotations

import filecmp
import shutil
from dataclasses import dataclass, field
from pathlib import Path

CRAFT = Path(__file__).resolve().parent.parent.parent
EXPORTS_DIR = CRAFT / 'cli' / 'DBC Exports'
SERVER_DBC_DIR = Path('/workspace/project/data/dbc')


@dataclass
class DbcCheckResult:
    exports: int = 0
    matching: list[str] = field(default_factory=list)
    differ: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.differ and not self.missing


def check_server_dbc(data_dbc: Path = SERVER_DBC_DIR, exports: Path = EXPORTS_DIR) -> DbcCheckResult:
    """Compare every exports/*.dbc byte-for-byte against data_dbc/<same name>."""
    if not exports.is_dir():
        raise FileNotFoundError(f'DBC exports dir not found: {exports}')
    if not data_dbc.is_dir():
        raise FileNotFoundError(f'server dbc dir not found: {data_dbc}')
    result = DbcCheckResult()
    for src in sorted(exports.glob('*.dbc')):
        result.exports += 1
        dst = data_dbc / src.name
        if not dst.is_file():
            result.missing.append(src.name)
        elif filecmp.cmp(src, dst, shallow=False):
            result.matching.append(src.name)
        else:
            result.differ.append(src.name)
    return result


def fix_server_dbc(names: list[str], data_dbc: Path = SERVER_DBC_DIR, exports: Path = EXPORTS_DIR) -> None:
    """Copy the named exports over data_dbc (contents and mtime)."""
    for name in names:
        shutil.copy2(exports / name, data_dbc / name)
