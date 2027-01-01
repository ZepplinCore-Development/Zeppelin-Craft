"""
Shared helpers for F-001 gathering loot generators.

Provides DB query execution, SQL line building, and the common
3-phase generation pattern used by all profession tool generators.
"""

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional

from dotenv import load_dotenv

# Load DB credentials from cli/.env
_cli_dir = Path(__file__).parent.parent.parent
_env_file = _cli_dir / '.env'
if _env_file.exists():
    load_dotenv(_env_file)

DB_HOST = os.getenv('DB_HOST', '192.168.0.55')
DB_PORT = os.getenv('DB_PORT', '3306')
DB_USER = os.getenv('DB_USER', 'acore')
DB_PASS = os.getenv('DB_PASS', 'acore')
DB_NAME = 'acore_world'


def run_query(query: str) -> str:
    """Execute a MySQL query and return raw TSV output (no headers)."""
    fd, cnf_path = tempfile.mkstemp(suffix='.cnf')
    try:
        with os.fdopen(fd, 'w') as f:
            f.write("[client]\n")
            f.write(f"user={DB_USER}\n")
            f.write(f"password=\"{DB_PASS}\"\n")
            f.write(f"host={DB_HOST}\n")
            f.write(f"port={DB_PORT}\n")

        result = subprocess.run(
            ['mysql', f'--defaults-extra-file={cnf_path}', DB_NAME,
             '-e', query, '--batch', '--skip-column-names'],
            capture_output=True, text=True
        )
        if result.returncode != 0:
            raise RuntimeError(f"MySQL error: {result.stderr.strip()}")
        return result.stdout.strip()
    finally:
        os.unlink(cnf_path)


def parse_rows(output: str) -> List[List[str]]:
    """Parse TSV output into list of string rows."""
    if not output:
        return []
    return [line.split('\t') for line in output.split('\n') if line]


def query_rows(query: str) -> List[List[str]]:
    """Execute query and return parsed rows."""
    return parse_rows(run_query(query))


def sql_escape(text: str) -> str:
    """Escape single quotes for SQL strings."""
    return text.replace("'", "''")


def default_output_path(craft_root: Path, filename: str) -> Path:
    """Return the default zpak SQL output path for a generated file."""
    return craft_root / 'zpaks' / 'zep-professions' / 'sql' / filename


# First group id of each tool's bonus rows, one id per tier from here up. Every tier of every
# tool rolls for every player (the aura condition only hides the result), and the core drops an
# item from a group once the loot holds 3 of it *with the same group id*. So no tier may share a
# group id with the main rows, another tier, or another tool on the same table (ACI-665, ACI-685).
# Highest group id in the gathered tables themselves: 3.
NODE_BONUS_GROUP = 11           # shears and picks on gameobjects
KNIFE_BONUS_GROUP = 11
CREATURE_HERB_BONUS_GROUP = 21
CREATURE_MINING_BONUS_GROUP = 31
CREATURE_SALVAGE_BONUS_GROUP = 41


def bonus_group(first_group: int, tier_id: int) -> int:
    """Group id for the grouped bonus rows of one tool tier (tier_id 1..N)."""
    return first_group + tier_id - 1


def check_source_groups(loot_table: str, entries: List[int]):
    """Stop if a main row (or a reference behind it) already uses a bonus group id."""
    if not entries:
        return
    ids = ', '.join(str(e) for e in entries)
    rows = query_rows(f"""
    SELECT lt.Entry, GREATEST(MAX(lt.GroupId), COALESCE(MAX(r.GroupId), 0)) AS top
    FROM {loot_table} lt
    LEFT JOIN reference_loot_template r
        ON r.Entry = lt.Reference AND lt.Reference NOT BETWEEN 91200 AND 96999
    WHERE lt.Entry IN ({ids})
    GROUP BY lt.Entry
    HAVING top >= {NODE_BONUS_GROUP};
    """)
    if rows:
        raise RuntimeError(f'{loot_table}: main rows use bonus group ids: {rows}')
