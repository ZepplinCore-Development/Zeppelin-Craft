"""zep goblin — Lost Isles / Kezan (F-011) source extraction + translation pipeline.

Replaces the standalone scripts in Scripts/Goblin Zone Port/ with a reproducible,
two-layer CLI pipeline:

  Layer 1 — source extraction (source data lives under Zeppelin-Tools/):
    extract-neltharion : load the Project Neltharion 4.3.4 world dump (a data-only
                         MariaDB dump) into a MySQL database on the existing server.
    extract-whitemane  : unpack the Whitemane 3.3.5a client MPQs (DBC / M2 / BLP).

  Layer 2 — translation (F-011):
    gen                : read Neltharion (MySQL) + extracted Whitemane DBCs + committed
                         fixtures -> [AUTO,F-011] world-DB SQL + DBC into the zpak, and
                         copy needed assets into the zpak MPQ folder.

Only the SQL/DBC emitters are in scope for CLI integration; heavy asset builds
(retroport, model conversion) remain separate for now.
"""
import os
import sys
import re
import glob
import struct
import shutil
import hashlib
import zipfile
import tempfile
import subprocess

import click

# Load .env the same way the rest of the CLI does.
try:
    from lib.env import _env_file  # noqa: F401 — importing triggers load_dotenv
except Exception:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

# ---- config (env-overridable) ----
TOOLS = "/workspace/project/Zeppelin-Tools"
DEFAULT_WORLD_ZIP = os.getenv(
    "NELTHARION_WORLD_ZIP",
    os.path.join(TOOLS, "Neltharion-Source", "Project-Neltharion-4.3.4-Cataclysm",
                 "source", "sql", "base", "world.zip"),
)
NELTHARION_DB = os.getenv("NELTHARION_DB_NAME", "neltharion")
# TDB 4.3.4 world dump (TrinityCore). Secondary reference source: carries the
# data-driven spawn movement / per-spawn addons that Neltharion replaced with
# C++ scripts and stripped from its dump (I-249 static Kezan citizens).
TDB434_DB = os.getenv("TDB434_DB_NAME", "tdb434")
WHITEMANE_DATA = os.getenv("WHITEMANE_DATA", os.path.join(TOOLS, "whitemane-15595", "Data"))
WHITEMANE_OUT = os.getenv("WHITEMANE_OUT", os.path.join(os.path.dirname(WHITEMANE_DATA), "extracted"))
MPQCLI = os.getenv("MPQCLI_PATH", os.path.join(TOOLS, "mpqcli", "mpqcli"))
# wago Cata Classic (4.4.x) CSV extracts — a 3rd reference source that carries fields
# the 4.3.4 client computes at runtime and doesn't store (weapon MinDamage/MaxDamage,
# MaxDurability, etc.). Lives under Zeppelin-Tools; source of the committed item data.
WAGO_DIR = os.getenv("WAGO_DIR", os.path.join(TOOLS, "wago-cata-classic"))

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_ROOT_USER = os.getenv("DB_ROOT_USER", "root")
DB_ROOT_PASS = os.getenv("DB_ROOT_PASS", "")

# 3.3.5a DBC database (target client data) + zpak / fixtures for the gen layer.
DBC_HOST = os.getenv("DBC_HOST", DB_HOST)
DBC_PORT = int(os.getenv("DBC_PORT", str(DB_PORT)))
DBC_USER = os.getenv("DBC_USER", os.getenv("DB_USER", "acore"))
DBC_PASS = os.getenv("DBC_PASS", os.getenv("DB_PASS", "acore"))
DBC_NAME = os.getenv("LIVE_DBC_NAME", "dbc")   # the live DBC data db (not the spell-editor db)
# Pristine 3.3.5a stock DBC (never modified). Resolving stock references against this
# (not the live/edited db) keeps generation deterministic regardless of applied state.
STOCK_DBC_NAME = os.getenv("BACKUP_DBC_NAME", "original_dbc")
_CLI_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def _load_profiles():
    """Load goblin_gen/_profile.py (port profiles: goblin = ACF-011, gilneas = ACF-242)."""
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "goblin_gen", "_profile.py")
    spec = importlib.util.spec_from_file_location("goblin_gen__profile", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_PROFILES = _load_profiles()
# Default port (goblin). Kept as module constants for callers that predate profiles;
# gen code reads ctx.profile instead.
ZPAK_DIR = _PROFILES.GOBLIN.zpak_dir
FIXTURES_DIR = _PROFILES.GOBLIN.fixtures_dir

# Banner stamped onto generated [AUTO,F-011] output (matches the pipeline banner).
_AUTO_BANNER = (
    "-- ============================================================\n"
    "-- AUTO-GENERATED FILE -- DO NOT EDIT BY HAND.\n"
    "-- Produced by `zep goblin gen` (%s translation layer).\n"
    "-- Any manual edit here is overwritten the next time gen runs.\n"
    "--   * To change this output: edit the gen emitter or a fixture.\n"
    "--   * For a one-off manual fix: add a separate zz_[I-xxx]_*.sql file\n"
    "--     (it loads after these rows and overrides the ones it needs).\n"
    "-- ============================================================\n\n"
)

# Content tables the F-011 translation layer reads. --all-tables overrides this.
TARGET_TABLES = {
    "creature_template", "creature", "creature_template_addon", "creature_addon",
    "creature_equip_template", "creature_model_info", "creature_text",
    "creature_loot_template", "creature_questrelation", "creature_involvedrelation",
    "quest_template", "quest_template_perma", "quest_poi", "quest_poi_points",
    "gameobject_template", "gameobject", "gameobject_loot_template",
    "gameobject_questrelation", "gameobject_involvedrelation",
    "smart_scripts", "gossip_menu", "gossip_menu_option",
    "waypoints", "waypoint_data", "points_of_interest", "conditions",
    "reference_loot_template", "npc_text",
    "skinning_loot_template", "pickpocketing_loot_template",
    "npc_trainer", "npc_vendor", "npc_spellclick_spells", "spell_dbc",
}

_HDR = re.compile(r"^\s*REPLACE\s+INTO\s+`([a-z0-9_]+)`\s*\(([^)]*)\)\s+VALUES\s+", re.I | re.S)


# ---------------------------------------------------------------------------
# Dump parsing (adapted from Scripts/Goblin Zone Port/load_dump.py — the dump is
# a HeidiSQL/MariaDB data-only export: `REPLACE INTO `t` (cols) VALUES (..),(..);`)
# ---------------------------------------------------------------------------
def _statements(fh, chunk=1 << 20):
    """Yield complete SQL statements from a text stream, splitting on top-level ';'."""
    buf, in_str, esc = [], False, False
    while True:
        data = fh.read(chunk)
        if not data:
            break
        for ch in data:
            if in_str:
                buf.append(ch)
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == "'":
                    in_str = False
                continue
            if ch == "'":
                in_str = True
                buf.append(ch)
            elif ch == ";":
                yield "".join(buf)
                buf = []
            else:
                buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        yield tail


def _parse_values(s):
    """Split a VALUES payload '(a,b),(c,d)' into a list of rows (NULL -> None)."""
    rows = []
    i, n = 0, len(s)
    while i < n:
        while i < n and s[i] != '(':
            i += 1
        if i >= n:
            break
        i += 1
        row, field = [], []
        in_str, started_str = False, False
        while i < n:
            c = s[i]
            if in_str:
                if c == '\\':
                    nxt = s[i + 1] if i + 1 < n else ''
                    field.append({'n': '\n', 'r': '\r', 't': '\t', '0': '\0'}.get(nxt, nxt))
                    i += 2
                    continue
                if c == "'":
                    if i + 1 < n and s[i + 1] == "'":
                        field.append("'")
                        i += 2
                        continue
                    in_str = False
                    i += 1
                    continue
                field.append(c)
                i += 1
                continue
            if c == "'":
                in_str, started_str = True, True
                i += 1
                continue
            if c == ',' or c == ')':
                raw = "".join(field)
                row.append(None if (not started_str and raw.strip().upper() == "NULL") else raw)
                field, started_str = [], False
                if c == ')':
                    rows.append(row)
                    i += 1
                    break
                i += 1
                continue
            field.append(c)
            i += 1
    return rows


_INT_RE = re.compile(r'^-?\d+$')
_FLOAT_RE = re.compile(r'^-?(?:\d+\.\d*|\.\d+|\d+(?:\.\d*)?)(?:[eE][-+]?\d+)?$')


def _infer_types(fh, want):
    """Stream the dump once and infer a proper column type per table column.

    The Neltharion (SkyFire/ArkCORE lineage) world schema is not shipped as DDL —
    only the data-only dump exists — so we derive INT/BIGINT/DOUBLE/VARCHAR/TEXT
    from the actual values. O(columns) memory; no rows held.
    """
    info = {}
    for stmt in _statements(fh):
        m = _HDR.match(stmt)
        if not m:
            continue
        t = m.group(1)
        if want is not None and t not in want:
            continue
        cols = [c.strip().strip('`') for c in m.group(2).split(',')]
        d = info.get(t)
        if d is None:
            k = len(cols)
            d = info[t] = {"cols": cols, "int": [True] * k, "flt": [True] * k,
                           "seen": [False] * k, "maxlen": [0] * k, "maxabs": [0] * k}
        for r in _parse_values(stmt[m.end():]):
            if len(r) != len(cols):
                continue
            for i, v in enumerate(r):
                if v is None:
                    continue
                d["seen"][i] = True
                if len(v) > d["maxlen"][i]:
                    d["maxlen"][i] = len(v)
                s = v.strip()
                if d["int"][i]:
                    if _INT_RE.match(s):
                        a = abs(int(s))
                        if a > d["maxabs"][i]:
                            d["maxabs"][i] = a
                    else:
                        d["int"][i] = False
                if d["flt"][i] and not _FLOAT_RE.match(s):
                    d["flt"][i] = False

    schema = {}
    for t, d in info.items():
        cols_out = []
        for i, c in enumerate(d["cols"]):
            if not d["seen"][i]:
                ty = "INT"                      # all-NULL column
            elif d["int"][i]:
                ty = "BIGINT" if d["maxabs"][i] > 2147483647 else "INT"
            elif d["flt"][i]:
                ty = "DOUBLE"
            else:
                L = d["maxlen"][i]
                ty = (f"VARCHAR({max(1, L)})" if L <= 255
                      else "TEXT" if L <= 65535
                      else "MEDIUMTEXT" if L <= 16777215 else "LONGTEXT")
            cols_out.append((c, ty))
        schema[t] = cols_out
    return schema


def _open_world_sql(world_zip):
    """Return a text stream over world.sql, from a .zip or a plain .sql path."""
    if world_zip.lower().endswith(".zip"):
        zf = zipfile.ZipFile(world_zip)
        name = next((n for n in zf.namelist() if n.lower().endswith(".sql")), None)
        if not name:
            raise click.ClickException(f"No .sql member found inside {world_zip}")
        import io
        return io.TextIOWrapper(zf.open(name), encoding="utf-8", errors="replace")
    return open(world_zip, "r", encoding="utf-8", errors="replace")


def _root_connect(database=None):
    try:
        import mysql.connector
    except ImportError:
        raise click.ClickException("mysql-connector-python is required (pip install mysql-connector-python)")
    return mysql.connector.connect(
        host=DB_HOST, port=DB_PORT, user=DB_ROOT_USER, password=DB_ROOT_PASS,
        database=database, autocommit=False,
    )


# ---------------------------------------------------------------------------
# Command group
# ---------------------------------------------------------------------------
@click.group()
def goblin():
    """Lost Isles / Kezan (F-011) source extraction + translation pipeline."""


@goblin.command("extract-neltharion")
@click.option("--world-zip", default=DEFAULT_WORLD_ZIP, show_default=True,
              help="Path to the Neltharion world dump (.zip or .sql).")
@click.option("--db", "db_name", default=NELTHARION_DB, show_default=True,
              help="Target MySQL database to (re)create.")
@click.option("--all-tables", is_flag=True,
              help="Load every table in the dump, not just the F-011 content tables.")
@click.option("--batch", default=2000, show_default=True, help="Rows per INSERT batch.")
@click.option("--text-schema", is_flag=True,
              help="Skip type inference; make every column LONGTEXT (faster, single pass).")
def extract_neltharion(world_zip, db_name, all_tables, batch, text_schema):
    """Load the Project Neltharion 4.3.4 world dump into a MySQL database.

    The dump is data-only (REPLACE INTO ... VALUES) and the Neltharion (SkyFire/
    ArkCORE lineage) schema DDL is not shipped, so column TYPES are inferred from
    the data — a first pass derives INT/BIGINT/DOUBLE/VARCHAR/TEXT per column, then
    a second pass creates the typed tables and bulk-loads. --text-schema skips
    inference (all LONGTEXT, one pass). Idempotent: DROP + CREATE DATABASE first.
    """
    if not os.path.exists(world_zip):
        raise click.ClickException(f"World dump not found: {world_zip}")
    want = None if all_tables else TARGET_TABLES

    # ---- pass 1: infer column types (unless --text-schema) ----
    schema = None
    if not text_schema:
        click.echo("Pass 1/2: inferring column types from data ...")
        fh = _open_world_sql(world_zip)
        try:
            schema = _infer_types(fh, want)
        finally:
            fh.close()
        click.echo(f"  inferred types for {len(schema)} tables")

    click.echo(f"Recreating database `{db_name}` on {DB_HOST}:{DB_PORT} ...")
    root = _root_connect()
    cur = root.cursor()
    cur.execute(f"DROP DATABASE IF EXISTS `{db_name}`")
    cur.execute(f"CREATE DATABASE `{db_name}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    cur.close()
    root.close()

    con = _root_connect(db_name)
    cur = con.cursor()
    cur.execute("SET SESSION sql_mode=''")
    cur.execute("SET SESSION unique_checks=0")
    cur.execute("SET SESSION foreign_key_checks=0")

    def _create(t, cols):
        if schema is not None:
            defs = [f"`{c}` {ty}" for c, ty in schema[t]]
            keyty = schema[t][0][1]
            keylen = "(64)" if keyty.upper() in ("TEXT", "MEDIUMTEXT", "LONGTEXT") else ""
        else:
            defs = [f"`{cols[0]}` VARCHAR(64)"] + [f"`{c}` LONGTEXT" for c in cols[1:]]
            keylen = ""
        cur.execute(f"CREATE TABLE `{t}` ({', '.join(defs)}, KEY `k0` (`{cols[0]}`{keylen})) ENGINE=InnoDB")

    created, counts, warned = set(), {}, {}
    click.echo(f"Pass 2/2: loading {'(typed)' if schema else '(text)'} tables ...")
    fh = _open_world_sql(world_zip)
    try:
        for stmt in _statements(fh):
            m = _HDR.match(stmt)
            if not m:
                continue
            t = m.group(1)
            if want is not None and t not in want:
                continue
            cols = [c.strip().strip('`') for c in m.group(2).split(',')]
            if t not in created:
                _create(t, cols)
                created.add(t)
                counts[t] = 0
            rows = _parse_values(stmt[m.end():])
            good = [r for r in rows if len(r) == len(cols)]
            if len(good) != len(rows):
                warned[t] = warned.get(t, 0) + (len(rows) - len(good))
            ph = "(" + ",".join(["%s"] * len(cols)) + ")"
            insert = f"INSERT INTO `{t}` VALUES {ph}"
            for j in range(0, len(good), batch):
                cur.executemany(insert, good[j:j + batch])
            counts[t] += len(good)
        con.commit()
    finally:
        fh.close()
        cur.close()
        con.close()

    click.echo(f"\nLoaded {len(counts)} tables into `{db_name}`:")
    for t in sorted(counts):
        w = f"  (WARN {warned[t]} col-mismatch)" if t in warned else ""
        click.echo(f"  {t:34} {counts[t]:>9,} rows{w}")
    click.echo("\nNext: `zep goblin extract-whitemane`, then `zep goblin gen`.")


# WoW 4.3.4 client MPQ load order, low -> high priority (later overrides earlier).
# Tiers: base content < locale archives < wow-update-* patches (by build). Within the
# base tier, supplementary/newer archives rank later. In this client the only cross-
# archive conflicts are terrain (world/world2/expansionN) + a few sound files;
# DBFilesClient and creature/item models/textures do NOT conflict, so this ordering
# affects only terrain fidelity, never the F-011 translation inputs.
_BASE_RANK = [
    ("world.mpq", 10), ("world2.mpq", 11),
    ("expansion1.mpq", 20), ("expansion2.mpq", 21), ("expansion3.mpq", 22),
    ("oldworld.mpq", 30), ("sound.mpq", 40), ("art.mpq", 41),
    ("alternate.mpq", 50), ("base-", 51),
]


def _order_mpqs(paths, data_dir):
    """Order MPQs so the client's highest-priority version of each file is written last."""
    data_dir = os.path.abspath(data_dir)

    def key(p):
        name = os.path.basename(p).lower()
        if "wow-update" in name:                       # patch tier: always last, by build
            m = re.search(r"(\d{4,6})", name)
            return (300, int(m.group(1)) if m else 0, name)
        is_locale = os.path.dirname(os.path.abspath(p)) != data_dir
        if is_locale:                                  # locale tier: above base, below patches
            sub = 5 if name.startswith("expansion") else 20 if "speech" in name else 10
            return (200, sub, name)
        for pat, r in _BASE_RANK:                       # base tier: explicit rank
            if name == pat or name.startswith(pat):
                return (100, r, name)
        return (100, 90, name)

    return sorted(paths, key=key)


# --------------------------------------------------------------------------
# StormLib incremental-patch (PTCH) application.
# The wow-update-*.MPQ archives store many files (incl. the key DBCs) as PTCH
# incremental patches (RLE-compressed StormLib BSDIFF40). mpqcli extracts the raw
# PTCH; to get the effective client file we must apply the patch chain onto the
# base. Ported verbatim from StormLib SFilePatchArchives.cpp (TPatchHeader /
# Decompress_RLE / ApplyMpqPatch_BSD0); verified against each patch's own MD5.
# --------------------------------------------------------------------------
_PTCH_HEADER_SIZE = 68            # sizeof(TPatchHeader)
_SIZE_OF_XFRM_HEADER = 0x0C


def _decompress_rle(comp, cb_out):
    out = bytearray(cb_out)       # pre-filled with zeros
    src, dst, n = 4, 0, len(comp)  # skip the leading DWORD
    while src < n and dst < cb_out:
        b = comp[src]; src += 1
        if b & 0x80:
            take = min((b & 0x7F) + 1, n - src, cb_out - dst)
            out[dst:dst + take] = comp[src:src + take]
            dst += take; src += take
        else:
            dst += (b + 1)
    return bytes(out)


def _apply_bsdiff(old, blob):
    import numpy as np
    sig, ctrl_sz, data_sz, _new = struct.unpack_from("<8sQQQ", blob, 0)
    if sig != b"BSDIFF40":
        raise ValueError("bad BSDIFF signature %r" % sig)
    p = 32
    ctrl = blob[p:p + ctrl_sz]; p += ctrl_sz
    data = blob[p:p + data_sz]; p += data_sz
    extra = blob[p:]
    old = np.frombuffer(old, dtype=np.uint8)
    new = np.zeros(_new, dtype=np.uint8)
    no = oo = cp = dp = ep = 0
    osz = len(old)
    while no < _new:
        add, mov, omv = struct.unpack_from("<III", ctrl, cp); cp += 12
        if add:
            seg = np.frombuffer(data[dp:dp + add], dtype=np.uint8).copy(); dp += add
            k = min(add, osz - oo)
            if k > 0:
                seg[:k] = (seg[:k] + old[oo:oo + k]) & 0xFF
            new[no:no + add] = seg; no += add; oo += add
        if mov:
            new[no:no + mov] = np.frombuffer(extra[ep:ep + mov], dtype=np.uint8)
            ep += mov; no += mov
        if omv & 0x80000000:
            omv = (0x80000000 - omv) & 0xFFFFFFFF
        oo = (oo + omv) & 0xFFFFFFFF
    return new.tobytes()


def _apply_ptch(base, ptch):
    """Apply a StormLib PTCH incremental patch to `base`, returning the patched bytes."""
    if ptch[:4] != b"PTCH":
        raise ValueError("not a PTCH file")
    sz_data = struct.unpack_from("<I", ptch, 0x04)[0]
    md5_before, md5_after = ptch[0x18:0x28], ptch[0x28:0x38]
    if ptch[0x38:0x3C] != b"XFRM":
        raise ValueError("missing XFRM block")
    xfrm_sz = struct.unpack_from("<I", ptch, 0x3C)[0]
    ptype = ptch[0x40:0x44]
    if hashlib.md5(base).digest() != md5_before:
        raise ValueError("base md5 does not match patch's md5_before")
    payload = ptch[_PTCH_HEADER_SIZE:_PTCH_HEADER_SIZE + (xfrm_sz - _SIZE_OF_XFRM_HEADER)]
    if ptype == b"COPY":
        result = payload
    elif ptype == b"BSD0":
        cb_dec = sz_data - _PTCH_HEADER_SIZE
        blob = _decompress_rle(payload, cb_dec) if len(payload) < cb_dec else payload[:cb_dec]
        result = _apply_bsdiff(base, blob)
    else:
        raise ValueError("unknown patch type %r" % ptype)
    if hashlib.md5(result).digest() != md5_after:
        raise ValueError("patched result md5 mismatch")
    return result


@goblin.command("extract-whitemane")
@click.option("--data", "data_dir", default=WHITEMANE_DATA, show_default=True,
              help="Whitemane client Data/ directory containing the .MPQ archives.")
@click.option("--out", "out_dir", default=WHITEMANE_OUT, show_default=True,
              help="Output directory for the merged extracted tree.")
@click.option("--include-cache", is_flag=True,
              help="Also extract Data/Cache/*.MPQ (runtime caches; normally skipped).")
def extract_whitemane(data_dir, out_dir, include_cache):
    """Extract every Whitemane 4.3.4 client MPQ into one merged tree.

    Walks Data/*.MPQ plus the locale sub-dirs (Data/<locale>/*.MPQ) and extracts
    each archive (keeping folder structure) into a single output tree. Archives are
    applied in patch order — base/locale first, then wow-update-* by build number —
    so later patches overwrite earlier files, yielding the effective client
    filesystem (DBFilesClient DBCs/DB2s, M2, BLP, etc.).
    """
    if not os.path.isdir(data_dir):
        raise click.ClickException(f"Whitemane Data dir not found: {data_dir}")
    if not os.path.exists(MPQCLI):
        raise click.ClickException(f"mpqcli not found at {MPQCLI} (set MPQCLI_PATH)")

    mpqs = glob.glob(os.path.join(data_dir, "*.[Mm][Pp][Qq]"))
    for sub in sorted(os.listdir(data_dir)):
        subp = os.path.join(data_dir, sub)
        if not os.path.isdir(subp):
            continue
        if sub.lower() == "cache" and not include_cache:
            continue
        mpqs += glob.glob(os.path.join(subp, "*.[Mm][Pp][Qq]"))
    if not mpqs:
        raise click.ClickException(f"No .MPQ archives found under {data_dir}")

    mpqs = _order_mpqs(mpqs, data_dir)
    os.makedirs(out_dir, exist_ok=True)
    click.echo(f"Extracting {len(mpqs)} MPQ(s) into {out_dir}")
    click.echo("(patch order: base/locale first, wow-update-* last)\n")

    ok, patched, failures = 0, 0, []
    for i, m in enumerate(mpqs, 1):
        is_patch = "wow-update" in os.path.basename(m).lower()
        click.echo(f"[{i:2}/{len(mpqs)}] {os.path.basename(m)}{'  (patch)' if is_patch else ''}")

        if not is_patch:
            # base/locale archive: complete files, extract straight into the tree
            r = subprocess.run([MPQCLI, "extract", m, "-o", out_dir, "-k"],
                               capture_output=True, text=True)
            if r.returncode == 0:
                ok += 1
            else:
                failures.append((os.path.basename(m), (r.stderr or r.stdout or "").strip()[:200]))
            continue

        # patch archive: extract to a temp dir, then merge each file. PTCH files are
        # applied onto the current tree version (chain); complete files just overwrite.
        tmp = tempfile.mkdtemp(prefix="wm_patch_")
        try:
            r = subprocess.run([MPQCLI, "extract", m, "-o", tmp, "-k"],
                               capture_output=True, text=True)
            if r.returncode != 0:
                failures.append((os.path.basename(m), (r.stderr or r.stdout or "").strip()[:200]))
                continue
            ok += 1
            for root, _dirs, files in os.walk(tmp):
                for fn in files:
                    src = os.path.join(root, fn)
                    rel = os.path.relpath(src, tmp)
                    dst = os.path.join(out_dir, rel)
                    with open(src, "rb") as fh:
                        data = fh.read()
                    if data[:4] == b"PTCH":
                        if not os.path.exists(dst):
                            failures.append((rel, "PTCH with no base file to patch"))
                            continue
                        try:
                            with open(dst, "rb") as fh:
                                base = fh.read()
                            merged = _apply_ptch(base, data)
                        except Exception as e:  # keep the base file rather than a broken one
                            failures.append((rel, f"patch apply failed: {e}"))
                            continue
                        with open(dst, "wb") as fh:
                            fh.write(merged)
                        patched += 1
                    else:
                        os.makedirs(os.path.dirname(dst), exist_ok=True)
                        with open(dst, "wb") as fh:
                            fh.write(data)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    dbc = len(glob.glob(os.path.join(out_dir, "DBFilesClient", "*")))
    still_ptch = sum(1 for f in glob.glob(os.path.join(out_dir, "DBFilesClient", "*"))
                     if open(f, "rb").read(4) == b"PTCH")
    click.echo(f"\nExtracted {ok}/{len(mpqs)} MPQs into {out_dir}")
    click.echo(f"Applied {patched} incremental patches")
    click.echo(f"DBFilesClient entries: {dbc}  (unresolved PTCH: {still_ptch})")
    if failures:
        click.echo(f"\n{len(failures)} issue(s):")
        for n, e in failures[:20]:
            click.echo(f"  {n}: {e}")
    click.echo("\nNext: `zep goblin gen`.")


# --------------------------------------------------------------------------
# Layer 2 — translation (gen). Reads: neltharion (MySQL, Cata source), the 3.3.5a
# DBC db (target client data), extracted Whitemane DBCs, and committed fixtures.
# Emits [AUTO,F-011]-tagged SQL/DBC into the zpak. Each domain is a _gen_* fn.
# --------------------------------------------------------------------------
def _zpak_write(rel_name, body, profile=None):
    profile = profile or _PROFILES.GOBLIN
    path = os.path.join(profile.zpak_dir, rel_name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write((_AUTO_BANNER % profile.feature) + body)
    return path


_STOCK_FILES = None


def _stock_client_file(rel):
    """True when the stock 3.3.5a client carries `rel` (resource_parser listfile)."""
    global _STOCK_FILES
    if _STOCK_FILES is None:
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "lib", "resource_parser", "data", "wotlk_335a_merged.txt")
        _STOCK_FILES = {l.strip().upper().replace("/", "\\") for l in open(p, errors="ignore")}
    return rel.upper().replace("/", "\\") in _STOCK_FILES


_PATCH_Q_FILES = None


def _client_has_file(rel):
    """True when the client already resolves `rel` without this zpak: stock 3.3.5a, or
    PATCH-Q's curated HD set (zep-hd-curated curate_manifest.json). A zone zpak copy of a
    PATCH-Q path stops the PATCH-Z build at the Q-SHADOW gate (ACI-490), and PATCH-Q's HD
    item textures are same-layout upscales of the Cata originals (ACI-499 weapons)."""
    global _PATCH_Q_FILES
    if _stock_client_file(rel):
        return True
    if _PATCH_Q_FILES is None:
        import json
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                         "zpaks", "zep-hd-curated", "curate_manifest.json")
        try:
            _PATCH_Q_FILES = set(json.load(open(p))["files"])
        except (OSError, ValueError, KeyError):
            _PATCH_Q_FILES = set()
    return rel.upper().replace("\\", "/") in _PATCH_Q_FILES


def _in_patch_q(rel):
    """True when PATCH-Q's curate manifest carries `rel` (see _client_has_file)."""
    _client_has_file("")                      # loads _PATCH_Q_FILES
    return rel.upper().replace("\\", "/") in (_PATCH_Q_FILES or ())


class _GenCtx:
    def __init__(self, sfx, col=None, profile=None):
        import mysql.connector
        self.profile = profile or _PROFILES.GOBLIN   # the port (zones, maps, id blocks, zpak)
        self.zcfg = self.profile.zone(sfx)   # the zone of this pass
        self.sfx = sfx                       # pass suffix: goblin "" (Lost Isles) / "_K" (Kezan)
        self.zone = sfx                      # alias used by collector-aware domains
        self.col = col                       # shared cross-zone Collector (or None pre-migration)
        sfxs = [z.sfx for z in self.profile.zones]
        self.is_first = sfx == sfxs[0]       # single-file emitters run here
        self.is_last = sfx == sfxs[-1]       # domains needing every zone collected run here
        self.zpak_dir = self.profile.zpak_dir
        # Item blocks a reference may legitimately point into: our own block plus
        # earlier ports' (a later port reuses an item an earlier one created).
        self.earlier_item_blocks = tuple(
            (p.item_lo, p.item_hi) for p in _PROFILES.earlier_ports(self.profile))
        self.nel = mysql.connector.connect(
            host=DB_HOST, port=DB_PORT, user=DB_ROOT_USER, password=DB_ROOT_PASS,
            database=NELTHARION_DB, autocommit=False)
        self._dbc = None
        self._tdb = None
        self._wm_index = None      # lowercase client path -> abs path (Whitemane extract)
        self._zpak_assets = None   # lowercase rel paths already in mpq/source-assets

    def q(self, sql, params=None):
        cur = self.nel.cursor(dictionary=True)
        cur.execute(sql, params or ())
        rows = cur.fetchall(); cur.close()
        return rows

    def tdb_q(self, sql, params=None):
        """Query the TDB 4.3.4 reference world dump (I-249: data-driven movement /
        per-spawn addons that Neltharion script-ified away). Lazy connect."""
        if self._tdb is None:
            import mysql.connector
            self._tdb = mysql.connector.connect(
                host=DB_HOST, port=DB_PORT, user=DB_ROOT_USER, password=DB_ROOT_PASS,
                database=TDB434_DB)
        cur = self._tdb.cursor(dictionary=True)
        cur.execute(sql, params or ())
        rows = cur.fetchall(); cur.close()
        return rows

    def dbc_spell_ids(self):
        """Spell IDs present in the 3.3.5a target DBC (what a trainer can teach)."""
        import mysql.connector
        con = mysql.connector.connect(host=DBC_HOST, port=DBC_PORT, user=DBC_USER,
                                      password=DBC_PASS, database=DBC_NAME)
        cur = con.cursor(); cur.execute("SELECT ID FROM spell")
        ids = set(r[0] for r in cur.fetchall()); cur.close(); con.close()
        # Port precedence: a LATER port's shipped spells never count as present to
        # this one (goblin output must not depend on Gilneas being live, ACF-242).
        return ids - self.later_owned("spell")

    def fixture(self, name):
        import json
        return json.load(open(os.path.join(self.profile.fixtures_dir, name + ".json")))

    def map_clause(self, col="map"):
        """SQL fragment limiting a donor spawn sweep to the port's spawn maps
        (" AND TRIM(map) IN (654,655)"), or "" when the port accepts any map."""
        maps = self.profile.spawn_maps
        if not maps:
            return ""
        return " AND TRIM(%s) IN (%s)" % (col, ",".join("'%d'" % m for m in maps))

    def zone_where(self, col="zone", table="creature"):
        """`TRIM(zone) IN ('4720','4737')` over every zone of the port, plus the
        port's spawn-map filter. For combined (all-zone) donor spawn sweeps. A
        `creature` sweep also drops the profile's exclude_creatures."""
        zones = ",".join("'%d'" % z for z in self.profile.zone_ids)
        out = "TRIM(%s) IN (%s)" % (col, zones) + self.map_clause()
        if table == "creature" and self.profile.exclude_creatures:
            out += " AND TRIM(id) NOT IN (%s)" % ",".join(
                "'%d'" % e for e in sorted(self.profile.exclude_creatures))
        return out

    def has_fixture(self, name):
        return os.path.exists(os.path.join(self.profile.fixtures_dir, name + ".json"))

    def dbc_query(self, sql, params=None, db=None):
        """Query the live 3.3.5a DBC database (target client data), or `db` if given."""
        import mysql.connector
        con = mysql.connector.connect(host=DBC_HOST, port=DBC_PORT, user=DBC_USER,
                                      password=DBC_PASS, database=db or DBC_NAME)
        cur = con.cursor(dictionary=True); cur.execute(sql, params or ())
        rows = cur.fetchall(); cur.close(); con.close()
        # A bare live `SELECT id FROM <table>` is a presence check: hide the rows a
        # LATER port owns, so this port's output never depends on it being applied.
        m = re.match(r"\s*SELECT\s+id\s+FROM\s+(\w+)\s*$", sql, re.I)
        if m and not params and db is None:
            later = self.later_owned(m.group(1).lower())
            if later:
                rows = [r for r in rows if int(list(r.values())[0]) not in later]
        return rows

    def world_q(self, sql, params=None):
        """Query the LIVE acore_world (stock rows + everything applied). Audits only
        (handler checks): never let generated output depend on it."""
        import mysql.connector
        con = mysql.connector.connect(host=DB_HOST, port=DB_PORT, user=DB_ROOT_USER,
                                      password=DB_ROOT_PASS, database="acore_world")
        try:
            cur = con.cursor(dictionary=True)
            cur.execute(sql, params or ())
            return cur.fetchall()
        finally:
            con.close()

    def stock_dbc_query(self, sql, params=None):
        """Query the pristine stock DBC (original_dbc). Use this for STOCK references
        so generation is deterministic and independent of what has been applied live.

        For a later port (ACF-242), a bare `SELECT id FROM <table>` also returns the
        ids an EARLIER port's AUTO files own: to a later port, rows another port
        already ships are "present", exactly like stock, so they are referenced and
        never emitted twice. No-op for the first port (goblin)."""
        rows = self.dbc_query(sql, params, db=STOCK_DBC_NAME)
        m = re.match(r"\s*SELECT\s+id\s+FROM\s+(\w+)\s*$", sql, re.I)
        if m and not params:
            have = {r["id"] for r in rows}
            rows = rows + [{"id": i} for i in sorted(self.earlier_owned(m.group(1).lower()))
                           if i not in have]
        return rows

    def earlier_owned(self, table):
        """Primary keys of `table` that earlier ports' generated files own, parsed from
        their Kind-A `DELETE FROM <table> WHERE <pk> = <v>;` lines (cached)."""
        return self._ports_owned(table, "earlier")

    def later_owned(self, table):
        """Same for LATER ports: rows that must never look present to this port."""
        return self._ports_owned(table, "later")

    def _ports_owned(self, table, which):
        cache = self.__dict__.setdefault("_%s_owned" % which, {})
        if table in cache:
            return cache[table]
        ids = set()
        pat = re.compile(r"^DELETE FROM %s WHERE \w+ = (-?\d+);" % re.escape(table), re.M)
        ports = (_PROFILES.earlier_ports if which == "earlier" else _PROFILES.later_ports)(self.profile)
        for p in ports:
            for sub, pre in (("sql", "zz_"), ("dbc", "")):
                d = os.path.join(p.zpak_dir, sub)
                for base in (sorted(os.listdir(d)) if os.path.isdir(d) else []):
                    path = os.path.join(d, base)
                    if not re.match(r"^%s\[%s\]_(\d+_)?%s\.sql$" % (re.escape(pre), re.escape(p.auto_tag),
                                                                    re.escape(table)), base):
                        continue
                    ids |= {int(x) for x in pat.findall(open(path, encoding="utf-8").read())}
        cache[table] = ids
        return ids

    def whitemane_dbc(self, name):
        """Path to an extracted (fully patched) Whitemane Cata DBC/DB2 file."""
        return os.path.join(WHITEMANE_OUT, "DBFilesClient", name)

    def ship_asset(self, rel):
        """Copy one client art file (case-insensitive client path, e.g.
        'Textures\\BakedNpcTextures\\CreatureDisplayExtra-19584.blp') from the
        Whitemane extract into this zpak's mpq/source-assets unless some case
        variant is already there. Returns 'present' | 'shipped' | 'missing'.

        BLP/audio-safe only: textures and .ogg/.mp3/.wav sound files are format-stable
        across 3.3.5a<->4.3.4 (creature_text voice-over ships this way). M2/skin
        meshes are NOT (v264 vs v272) and stay a curated retroport step — never
        route them through here (I-249: green NPCs were DBC rows shipped for
        displays whose texture files this step now closes the loop on)."""
        rel = rel.replace("\\", "/").strip("/")
        key = rel.lower()
        assets_root = os.path.join(self.zpak_dir, "mpq", "source-assets")
        if self._zpak_assets is None:
            idx = set()
            for dp, _dn, fns in os.walk(assets_root):
                for fn in fns:
                    idx.add(os.path.relpath(os.path.join(dp, fn), assets_root)
                            .replace("\\", "/").lower())
            self._zpak_assets = idx
        if key in self._zpak_assets:
            return "present"
        if self._wm_index is None:
            idx = {}
            for dp, _dn, fns in os.walk(WHITEMANE_OUT):
                for fn in fns:
                    p = os.path.join(dp, fn)
                    idx[os.path.relpath(p, WHITEMANE_OUT).replace("\\", "/").lower()] = p
            self._wm_index = idx
        src = self._wm_index.get(key)
        if src is None:
            return "missing"
        dest = os.path.join(assets_root, os.path.relpath(src, WHITEMANE_OUT))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(src, dest)
        self._zpak_assets.add(key)
        return "shipped"

    def whitemane_file(self, rel):
        """Absolute path of a Whitemane client file (case-insensitive), or None."""
        if self._wm_index is None:
            idx = {}
            for dp, _dn, fns in os.walk(WHITEMANE_OUT):
                for fn in fns:
                    p = os.path.join(dp, fn)
                    idx[os.path.relpath(p, WHITEMANE_OUT).replace("\\", "/").lower()] = p
            self._wm_index = idx
        return self._wm_index.get(rel.replace("\\", "/").strip("/").lower())

    def ship_model(self, rel, note=""):
        """Retroport one Whitemane M2 (+ its 00.skin) into this zpak's source-assets and
        record it in the zpak's asset_recipes_gen.json (ACI-499: Cata-only weapon models drew
        as the blue missing-model cube). `rel` = client path of the .m2 (any case,
        .mdx accepted). Conversion = cli/lib/cata_m2_port (m2_retroport, else
        MultiConverter for particle-bearing models). Non-stock hardcoded textures
        (particle / reflection BLPs) ship alongside via ship_asset.
        Returns 'shipped' | 'present' | 'missing' | 'failed: <why>'."""
        import json
        import hashlib
        import sys
        cli_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if cli_dir not in sys.path:
            sys.path.insert(0, cli_dir)
        from lib import cata_m2_port
        rel = rel.replace("\\", "/").strip("/")
        if rel.lower().endswith(".mdx"):
            rel = rel[:-4] + ".m2"
        src = self.whitemane_file(rel)
        skin_src = self.whitemane_file(rel[:-3] + "00.skin")
        if not src or not skin_src:
            return "missing"
        srel = os.path.relpath(src, WHITEMANE_OUT).replace("\\", "/")
        stem = os.path.basename(srel)[:-3]
        out_m2 = srel[:-3] + ".m2"
        out_skin = srel[:-3] + "00.skin"
        raw, raw_skin = open(src, "rb").read(), open(skin_src, "rb").read()
        # generated twin of the hand-kept asset_recipes.json (F-203 shape), never hand-edited
        rec_path = os.path.join(self.zpak_dir, "asset_recipes_gen.json")
        recipes = json.load(open(rec_path)) if os.path.exists(rec_path) else {
            "_comment": ["Provenance + regeneration recipe for client binaries this zpak ships "
                         "(gitignored). Written by `zep goblin gen` (ctx.ship_model); "
                         "do not edit by hand."]}
        prev = recipes.get(out_m2, {})
        root = os.path.join(self.zpak_dir, "mpq", "source-assets")
        dm2, dskin = os.path.join(root, out_m2), os.path.join(root, out_skin)
        h = lambda b: hashlib.sha256(b).hexdigest()
        if (prev.get("base", {}).get("sha256") == h(raw) and os.path.exists(dm2)
                and os.path.exists(dskin)
                and h(open(dm2, "rb").read()) == prev.get("result", {}).get("sha256")):
            status, m2b = "present", open(dm2, "rb").read()
        else:
            try:
                m2b, skinb, tool = cata_m2_port.convert(raw, raw_skin, stem)
            except Exception as e:
                return "failed: %s" % e
            os.makedirs(os.path.dirname(dm2), exist_ok=True)
            open(dm2, "wb").write(m2b)
            open(dskin, "wb").write(skinb)
            for p, b, s in ((out_m2, m2b, raw), (out_skin, skinb, raw_skin)):
                recipes[p] = {
                    "note": note or "ACI-499 Cata-only item model (ship_model)",
                    "base": {"kind": "client", "client": "4.3.4 15595",
                             "source": os.path.relpath(src if p == out_m2 else skin_src,
                                                       os.path.dirname(TOOLS)),
                             "sha256": h(s)},
                    "edits": [{"op": "m2.cata_to_wotlk", "tool": tool}],
                    "regenerate": "zep goblin gen --port %s item_icons" % self.profile.key,
                    "result": {"sha256": h(b)}}
            with open(rec_path, "w") as f:
                json.dump(recipes, f, indent=1, sort_keys=True)
                f.write("\n")
            status = "shipped"
        for t in cata_m2_port.hardcoded_textures(m2b):
            if not _client_has_file(t):
                self.ship_asset(t)
        return status

    @staticmethod
    def client_has(rel):
        """Stock 3.3.5a or PATCH-Q ships `rel` (see _client_has_file): never ship a copy."""
        return _client_has_file(rel)

    def wago(self, name):
        """Rows (list[dict]) from a wago Cata Classic 4.4.x CSV extract, e.g. 'itemsparse_442'.
        Carries fields the 4.3.4 client computes at runtime (weapon damage, MaxDurability)."""
        import csv
        with open(os.path.join(WAGO_DIR, name + ".csv"), newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    @staticmethod
    def read_wdbc(path):
        """Read a WDBC file -> (records: list[tuple[int32 fields]], get_string(offset)->str)."""
        d = open(path, "rb").read()
        _magic, rc, fc, rs, _ss = struct.unpack_from("<4sIIII", d, 0)
        base, sb = 20, 20 + rc * rs
        recs = [struct.unpack_from("<%dI" % fc, d, base + i * rs) for i in range(rc)]

        def get_string(off):
            e = d.index(b"\0", sb + off)
            return d[sb + off:e].decode("latin1")
        return recs, get_string

    @staticmethod
    def esc(v):
        if isinstance(v, str):
            return "'" + v.replace("\\", "\\\\").replace("'", "''") + "'"
        return str(v)

    def write(self, rel_name, body):
        return _zpak_write(rel_name, body, self.profile)

    def close(self):
        try: self.nel.close()
        except Exception: pass
        if self._tdb is not None:
            try: self._tdb.close()
            except Exception: pass


def _load_collector():
    """Load the (underscore-prefixed, non-domain) collector module."""
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "goblin_gen", "_collect.py")
    spec = importlib.util.spec_from_file_location("goblin_gen__collect", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _discover_domains():
    """Auto-discover gen domain modules in ./goblin_gen/ (each defines NAME + emit(ctx))."""
    import importlib.util
    mods = {}
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "goblin_gen")
    for path in sorted(glob.glob(os.path.join(d, "*.py"))):
        base = os.path.basename(path)
        if base.startswith("_"):
            continue
        try:
            spec = importlib.util.spec_from_file_location("goblin_gen_" + base[:-3], path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
        except Exception as e:      # a broken/half-written module must not break other domains
            click.echo(f"  (skipping domain module {base}: {e})", err=True)
            continue
        if hasattr(mod, "NAME") and hasattr(mod, "emit"):
            mods[mod.NAME] = mod
    return mods


_GEN_DOMAIN_MODS = _discover_domains()
_GEN_DOMAINS = {name: mod.emit for name, mod in _GEN_DOMAIN_MODS.items()}


def _domain_tables(name):
    return set(getattr(_GEN_DOMAIN_MODS[name], "TABLES", []) or [])


def _domain_tier(name):
    return getattr(_GEN_DOMAIN_MODS[name], "TIER", "base")


def _domain_reads(name):
    """Collector tables a domain READS but does not itself write.

    A domain that derives its output from another domain's collected rows (npc_armor
    reading creaturedisplayinfoextra, vehicles reading creature_template, ...) must
    declare those tables in a module-level READS list. They are NOT in TABLES -- the
    domain contributes no rows to them -- so without this the contributor closure
    below never pulls the producer in, the read returns an empty set, and the partial
    run writes a silently UNDER-POPULATED file over the committed one (I-267: a
    `gen items vendors` run dropped 50 of the 310 rows in the itemdisplayinfo DBC file
    because npc_appearance never ran to fill creaturedisplayinfoextra).
    """
    return set(getattr(_GEN_DOMAIN_MODS[name], "READS", []) or [])


def _contributor_closure(requested):
    """Expand `requested` to every domain that contributes to any table those
    domains touch -- both tables they write (TABLES) and tables they read another
    domain's rows out of (READS) -- so a partial `gen <domain>` still emits complete
    per-table files."""
    t2d = {}
    for name in _GEN_DOMAIN_MODS:
        for t in _domain_tables(name):
            t2d.setdefault(t, set()).add(name)
    closure = set(requested)
    changed = True
    while changed:
        changed = False
        for name in list(closure):
            for t in _domain_tables(name) | _domain_reads(name):
                for d in t2d.get(t, ()):
                    if d not in closure:
                        closure.add(d); changed = True
    return closure


@goblin.command("hd-sources")
@click.option("--port", "port", type=click.Choice(sorted(_PROFILES.PROFILES)), required=True,
              help="Port whose shipped item textures to audit.")
@click.option("--json", "json_out", type=click.Path(dir_okay=False),
              help="Also write the full report (every copy, abs paths) as JSON.")
@click.option("--missing", is_flag=True, help="Print only textures with no source.")
def hd_sources(port, json_out, missing):
    """List higher-res sources for the item BLPs a port ships (ACI-598).

    \b
    Every Item\\ObjectComponents / Item\\TextureComponents BLP under the port
    zpak's mpq/source-assets, with its shipped size, the 4.3.4 original size
    (Whitemane extract), the target size and every copy of the same client path
    in the community packs (Maribeth patch-hd-everything, Project Reforged, the
    wotlkhd client, cata-sl-retroport, Appletrey) and the retail CASC store.
    Larger copies of the same file name at OTHER paths follow as "other path"
    lines, with their picture difference from ours (0-255).
    Report only: nothing is copied or shipped.

    \b
    Rules / traps:
      * target = 2x the WotLK region, the section size at componentTextureLevel 9
        (512 atlas; HD settings use 9, the default 8 = 256 atlas = 1x). Stock
        PATCH-Q armour is 4x (Reforged 512x256 TU) and draws at that size.
      * The port cuts every TextureComponent to 1x (I-486 _fit_texture_components),
        so a 2x Cata original counts as a source: the higher-res file is the one
        we already have and throw away.
      * ObjectComponents (capes, helms, shoulders, weapons) count a copy only when
        it is larger than the Cata original.
      * A copy at another path is the source only when no same-path copy qualifies
        and its picture matches ours (same name is not same picture).
      * Column 1: 'patch-q' = PATCH-Q ships that path; the PATCH-Z build drops the
        port's copy, so PATCH-Q's HD file draws (nothing to do). 'stock' = a stock
        3.3.5a path PATCH-Q does not carry: the port's Cata copy ships over it.

    \b
    Examples:
      zep goblin hd-sources --port gilneas
      zep goblin hd-sources --port goblin --missing --json /tmp/goblin_hd.json
    """
    from lib import hd_item_sources as H
    profile = _PROFILES.get(port)
    ctx = _GenCtx.__new__(_GenCtx)          # whitemane_file only: no DB connection
    ctx._wm_index = None
    rows = H.report(profile.zpak_dir, ctx.whitemane_file, _stock_client_file, _in_patch_q)
    shown = [r for r in rows if not r["best"]] if missing else rows
    click.echo(H.text(shown))
    have = sum(1 for r in rows if r["best"])
    by = {}
    for r in rows:
        if r["best"]:
            by[r["best"]["src"]] = by.get(r["best"]["src"], 0) + 1
    click.echo("\n%d item BLPs: %d with a source (%s), %d with none; %d patch-q (dropped "
               "at build, PATCH-Q's HD copy wins), %d stock (our copy replaces the stock file)" % (
        len(rows), have, ", ".join("%s %d" % kv for kv in sorted(by.items())), len(rows) - have,
        sum(1 for r in rows if r["client"] == "patch-q"),
        sum(1 for r in rows if r["client"] == "stock")))
    if json_out:
        H.write_json(rows, json_out)
        click.echo("JSON: %s" % json_out)


@goblin.command("hd-ship")
@click.option("--port", "ports", type=click.Choice(sorted(_PROFILES.PROFILES)), multiple=True,
              required=True, help="Port zpak(s); repeat for both.")
@click.option("--plan", "do_plan", is_flag=True,
              help="Write the zpak's hd_item_textures.json from the hd-sources report.")
@click.option("--overlay", type=click.Path(dir_okay=False),
              help="Pack the planned files into a test-client overlay (PATCH-ZZ-<ID>.MPQ).")
@click.option("--apply", "do_apply", is_flag=True,
              help="Copy the planned files into mpq/source-assets and mark the plan applied.")
def hd_ship(ports, do_plan, overlay, do_apply):
    """Ship the higher-res item textures hd-sources found (ACI-598).

    \b
    Order: --plan, then --overlay and a real-client test, then --apply and a
    PATCH-Z parse build. Without a flag it prints the state of the plan.

    \b
    Rules / traps:
      * --apply is a ship: ANY session's next PATCH-Z build carries the files.
        Test the overlay first, at componentTextureLevel 8 and 9.
      * While the plan is not applied, gen keeps cutting TextureComponents to 1x
        (I-486). Once applied, gen re-applies the plan and cuts nothing.
      * Sources are sha256-checked; a changed pack file stops the run (re-plan).
      * Paths PATCH-Q ships are never planned: its HD copy already draws.

    \b
    Examples:
      zep goblin hd-ship --port gilneas --port goblin --plan
      zep goblin hd-ship --port gilneas --port goblin --overlay /tmp/x/PATCH-ZZ-I598.MPQ
      zep goblin hd-ship --port gilneas --port goblin --apply
    """
    from pathlib import Path
    from lib import hd_item_ship as S
    from lib import hd_item_sources as H
    if overlay and not re.match(r"PATCH-ZZ-\w+\.MPQ$", os.path.basename(overlay)):
        raise click.ClickException("the overlay must be named PATCH-ZZ-<ID>.MPQ")
    dirs = [_PROFILES.get(p).zpak_dir for p in ports]
    for port, zdir in zip(ports, dirs):
        if do_plan:
            ctx = _GenCtx.__new__(_GenCtx)      # whitemane_file only: no DB connection
            ctx._wm_index = None
            S.save(zdir, S.plan(zdir, H.report(zdir, ctx.whitemane_file, _stock_client_file,
                                               _in_patch_q)))
        if do_apply:
            m = S.load(zdir)
            if not m["files"]:
                raise click.ClickException("%s: no plan, run --plan first" % port)
            written, same = S.apply(zdir)
            S.save(zdir, dict(m, applied=True))
            click.echo("%s: %d written, %d already there" % (port, written, same))
        m = S.load(zdir)
        by = {}
        for e in m["files"].values():
            by[e["src"]] = by.get(e["src"], 0) + 1
        click.echo("%s: %d planned (%s), applied: %s" % (
            port, len(m["files"]), ", ".join("%s %d" % kv for kv in sorted(by.items())),
            m["applied"]))
    if overlay:
        from lib.patch_builder import _pack_mpq
        with tempfile.TemporaryDirectory() as tmp:
            n = S.stage_overlay(dirs, tmp)
            if not _pack_mpq(Path(tmp), Path(overlay)):
                raise click.ClickException("packing failed")
        click.echo("%d files (paths both ports ship count once) -> %s" % (n, overlay))


@goblin.command("scope")
@click.option("--port", "port", type=click.Choice(sorted(_PROFILES.PROFILES)), required=True,
              help="Port whose scope fixtures to derive (goblin_gen/_profile.py).")
@click.option("--force", is_flag=True,
              help="Overwrite fixtures that already exist (they may hold curation).")
@click.option("--check", is_flag=True,
              help="Derive and compare against the existing fixtures; write nothing.")
def scope(port, force, check):
    """Derive a port's scope fixtures from the Neltharion donor (ACF-242).

    \b
    Per zone pass: item_scope, go_scope, go_disp_paths, trainer_scope,
    vendor_scope, missing_items, vendor_new_items. Port-wide: item_remap
    (stable: existing ids never renumber) and item_spell_wm (wago ItemEffect).
    Curated fixtures the gen also needs (fb_plan, missing_spells, smartai_*,
    text_overrides, trainer_stock_profiles, manual_spawns, ...) are created
    EMPTY when absent and never touched afterwards.

    \b
    Rules / traps:
      * Validated on the goblin port: quests, quest items, trainers, vendors and
        GO displays match the committed goblin fixtures; the residue is known
        curation (I-233 dev NPC Gnomey, I-236 recovered items, ACF-011A goods).
      * A Cata item an EARLIER port (PORT_ORDER) already created keeps that
        port's id: it goes into item_remap, never into missing_items.
      * Existing fixtures are curation. Without --force only missing files are
        written; use --check to see what a re-derive would change.

    \b
    Examples:
      zep goblin scope --port gilneas            # first cut of the Gilneas scope
      zep goblin scope --port goblin --check     # drift check vs goblin fixtures
    """
    import importlib.util
    import json
    import mysql.connector
    profile = _PROFILES.get(port)
    spec = importlib.util.spec_from_file_location(
        "goblin_gen__scope", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                          "goblin_gen", "_scope.py"))
    S = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(S)

    def world_query(sql):
        con = mysql.connector.connect(host=DB_HOST, port=DB_PORT, user=DB_ROOT_USER,
                                      password=DB_ROOT_PASS, database="acore_world")
        cur = con.cursor(dictionary=True)
        cur.execute(sql)
        rows = cur.fetchall()
        con.close()
        return rows

    data, effects = S.derive(lambda sfx: _GenCtx(sfx, None, profile), profile, world_query)

    # cross-port reuse, then the stable remap over this port's own new items
    earlier = S.earlier_port_items(profile, _PROFILES)
    reused = {}
    for zc in profile.zones:
        for name in ("missing_items" + zc.sfx, "vendor_new_items" + zc.sfx):
            keep = []
            for c in data[name]:
                if c in earlier:
                    reused[c] = earlier[c]
                else:
                    keep.append(c)
            data[name] = keep
    own = [c for zc in profile.zones
           for c in data["missing_items" + zc.sfx] + data["vendor_new_items" + zc.sfx]]
    rpath = os.path.join(profile.fixtures_dir, "item_remap.json")
    existing = json.load(open(rpath)) if os.path.exists(rpath) else {}
    existing = {k: v for k, v in existing.items() if int(k) not in reused}
    remap = S.stable_remap(existing, own, profile.item_lo, profile.item_hi)
    for c, v in reused.items():
        remap[str(c)] = v
    remap = {k: remap[k] for k in sorted(remap, key=int)}
    data["item_remap"] = remap
    own_remap = {k: v for k, v in remap.items() if int(k) not in reused}
    data["item_spell_wm"] = S.item_spells(effects, own_remap)

    empties = {
        "fb_plan": {"repoint": [], "needmodel": []},
        "missing_spells": [], "npc_equip_missing": [], "my_baked_extras": [],
        "smartai_castflags": {"_comment": "donor smart_scripts castFlags repairs (I-316 pattern)", "rows": []},
        "smartai_exclude": {"cre": [], "go": []},
        "spell_target_position": {"_comment": "TARGET_DEST_DB rows tdb434 lacks", "rows": []},
        "text_overrides": {"_comment": "enUS strings tdb434 cannot key (I-302 pattern)",
                           "gossip_menu_option": {}, "npc_text": {}, "creature_text": {}},
        "trainer_stock_profiles": {"_note": "creature entry lists per STOCK trainer id (I-260 pattern)",
                                   "profiles": {}},
    }
    for zc in profile.zones:
        empties["manual_spawns" + zc.sfx] = []

    click.echo(f"Port {port}: {len(profile.zones)} zone pass(es), fixtures {profile.fixtures_dir}")
    for zc in profile.zones:
        sc = data["item_scope" + zc.sfx]
        click.echo(f"  [{zc.label}] creatures={len(sc['creatures'])} quests={len(sc['quests'])} "
                   f"quest_items={len(sc['quest'])} loot_items={len(sc['loot'])} "
                   f"gos={len(data['go_scope' + zc.sfx]['ents'])} "
                   f"trainers={len(data['trainer_scope' + zc.sfx]['trainers'])} "
                   f"vendors={len(data['vendor_scope' + zc.sfx]['vendors'])} "
                   f"new_items={len(data['missing_items' + zc.sfx])}+{len(data['vendor_new_items' + zc.sfx])}")
    click.echo(f"  item_remap: {len(remap)} ({len(reused)} reused from earlier ports) "
               f"item_spell_wm: {len(data['item_spell_wm'])}")

    if check:
        for name, val in sorted(data.items()):
            path = os.path.join(profile.fixtures_dir, name + ".json")
            if not os.path.exists(path):
                click.echo(f"  {name}: (absent)")
                continue
            cur = json.load(open(path))
            if cur != val:
                click.echo(f"  {name}: DIFFERS from the committed fixture")
        return

    written, kept = S.write_fixtures(profile.fixtures_dir, data, force=force)
    w2, _ = S.write_fixtures(profile.fixtures_dir, empties, force=False)
    click.echo(f"Wrote {len(written)} derived + {len(w2)} empty curated fixture(s); "
               f"kept {len(kept)} existing (use --force to overwrite).")


@goblin.command("gen")
@click.argument("domains", nargs=-1)
@click.option("--port", "port", type=click.Choice(sorted(_PROFILES.PROFILES)), default="goblin",
              show_default=True,
              help="Which port to generate: goblin (ACF-011 Kezan/Lost Isles) or "
                   "gilneas (ACF-242 worgen start). Profiles live in goblin_gen/_profile.py.")
@click.option("--zone", default="all", show_default=True,
              help="Zone pass(es) to emit: a zone key of the port (goblin: lost-isles, "
                   "kezan; gilneas: gilneas-city, gilneas), 'all', or 'both' (= all).")
def gen(domains, port, zone):
    """Translate Neltharion + Whitemane -> [AUTO,<feature>] SQL/DBC (per domain).

    DOMAINS: one or more emitter names (default: every domain the port enables).
    Run `zep goblin gen <bad>` to see the available list.

    \b
    Each port is a profile (goblin_gen/_profile.py): donor map + offset onto our
    map, zones in pass order, zpak, fixtures dir, file tag and its id blocks.
    Domains that need every zone collected run on the LAST zone pass, so a
    partial --zone run is only valid for per-zone domains.

    \b
    Examples:
      zep goblin gen                          # goblin port, all domains, both zones
      zep goblin gen --port gilneas creatures quests
    """
    profile = _PROFILES.get(port)
    enabled = [d for d in _GEN_DOMAINS
               if (profile.domains is None or d in profile.domains)
               and d not in profile.exclude_domains]
    if domains:
        off = [d for d in domains if d in _GEN_DOMAINS and d not in enabled]
        if off:
            raise click.ClickException(
                f"Domain(s) not enabled for port {port}: {', '.join(off)}. "
                f"Enabled: {', '.join(enabled)}.")
    requested = list(domains) if domains else list(enabled)
    unknown = [d for d in requested if d not in _GEN_DOMAINS]
    if unknown:
        raise click.ClickException(
            f"Unknown/unported domain(s): {', '.join(unknown)}. "
            f"Available now: {', '.join(sorted(_GEN_DOMAINS))}.")
    # Expand to the contributor closure so a partial run still writes complete
    # per-table files (a lone overlay would otherwise clobber a table's file with
    # a base-less version), then keep discovery order.
    closure = _contributor_closure(requested)
    todo = [d for d in enabled if d in closure]
    if set(todo) != set(requested):
        pulled = sorted(set(todo) - set(requested))
        if pulled:
            click.echo(f"(+ pulled in co-table domains: {', '.join(pulled)})")
    zkeys = {z.key: z.sfx for z in profile.zones}
    if zone in ("all", "both"):
        sfxs = [z.sfx for z in profile.zones]
    elif zone in zkeys:
        sfxs = [zkeys[zone]]
    else:
        raise click.ClickException(f"Unknown zone {zone!r} for port {port}; have: "
                                   f"{', '.join(zkeys)}, all.")

    # Two-wave execution: all base-tier domains, then all overlay-tier domains,
    # so overlays may read already-collected base rows (col.get / col.pks).
    base_domains = [d for d in todo if _domain_tier(d) == "base"]
    overlay_domains = [d for d in todo if _domain_tier(d) == "overlay"]

    col = _load_collector().Collector(profile)
    failed = []
    for sfx in sfxs:
        label = profile.zone(sfx).label
        ctx = _GenCtx(sfx, col, profile)
        try:
            for d in base_domains + overlay_domains:
                try:
                    click.echo(f"[{label}] gen {d}: " + _GEN_DOMAINS[d](ctx))
                except Exception as e:   # one domain's failure must not abort the rest
                    failed.append((label, d, str(e)))
                    click.echo(f"[{label}] gen {d}: FAILED — {e}", err=True)
        finally:
            ctx.close()

    # Single flush after both zone passes: one file per touched table.
    try:
        written = col.flush(lambda rel, body: _zpak_write(rel, body, profile))
        if written:
            click.echo(f"\nCollector flushed {len(written)} per-table file(s):")
            for rel in written:
                click.echo(f"  {rel}")
    except Exception as e:
        failed.append(("flush", "collector", str(e)))
        click.echo(f"collector flush FAILED — {e}", err=True)

    if failed:
        click.echo(f"\n{len(failed)} domain run(s) failed:")
        for lbl, d, e in failed:
            click.echo(f"  [{lbl}] {d}: {e}")
    click.echo(f"\nDone. Review the emitted zz_[{profile.auto_tag}]_* files.")
