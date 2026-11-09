"""
Centralized environment configuration for Zeppelin-Craft CLI.

Loads path variables from cli/.env at import time.
All paths are required — missing or invalid paths crash immediately.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Load .env from cli directory
_cli_dir = Path(__file__).parent.parent
_env_file = _cli_dir / '.env'
if not _env_file.exists():
    print(f"FATAL: .env file not found at {_env_file}", file=sys.stderr)
    print("Copy .env.example to .env and configure your paths.", file=sys.stderr)
    sys.exit(1)

load_dotenv(_env_file)


def _require_path(var_name: str, must_exist: bool = True) -> Path:
    """Read a required path variable from environment.

    Crashes immediately if the variable is missing or the path doesn't exist.
    """
    value = os.environ.get(var_name)
    if not value:
        print(f"FATAL: {var_name} not set in {_env_file}", file=sys.stderr)
        sys.exit(1)
    path = Path(value)
    if must_exist and not path.exists():
        print(f"FATAL: {var_name}={value} — path does not exist", file=sys.stderr)
        sys.exit(1)
    return path


# Tool binaries
MPQCLI_PATH = _require_path('MPQCLI_PATH')
DBCTOOL_PATH = _require_path('DBCTOOL_PATH')

# Server paths
NGINX_PATH = _require_path('NGINX_PATH')
SERVER_DBC_PATH = _require_path('SERVER_DBC_PATH')

# Build paths
DBC_EXPORT_PATH = _require_path('DBC_EXPORT_PATH')

# Asset Library root (Zeppelin-Tools/Asset Library: STOCK/ + COMMUNITY/<pack>/). Was the GAME ASSETS folder until
# 2026-11-09; that collection is now the COMMUNITY pack cata-sl-retroport-2025-07 (unique content only).
ASSET_LIBRARY_PATH = _require_path('ASSET_LIBRARY_PATH')
LEGACY_RETROPORT_PACK = 'cata-sl-retroport-2025-07'


def asset_search_roots():
    """Roots the Resource Parser resolves missing models/textures from, in order (first root holding a path wins):
    the legacy retroport pack (the old GAME ASSETS content, so results match), then every other COMMUNITY pack's
    files/<MPQ> in its source.json order. Stock files never need resolving (the parser filters them out)."""
    import json as _json
    community = ASSET_LIBRARY_PATH / 'COMMUNITY'
    roots = []
    packs = sorted(p for p in community.iterdir() if (p / 'source.json').is_file()) if community.is_dir() else []
    packs.sort(key=lambda p: p.name != LEGACY_RETROPORT_PACK)
    for pack in packs:
        try:
            files = _json.loads((pack / 'source.json').read_text()).get('files') or []
        except (OSError, ValueError):
            files = []
        roots += [pack / f for f in reversed(files) if (pack / f).is_dir()]   # later MPQ wins in the client
    # stock last: a few dependencies the listfile filter misses resolve to stock bytes (as GAME ASSETS gave them)
    stock = ASSET_LIBRARY_PATH / 'STOCK' / 'files'
    roots += [stock / m for m in ('patch-3', 'patch-2', 'patch', 'lichking', 'expansion', 'common-2', 'common')
              if (stock / m).is_dir()]
    return roots
