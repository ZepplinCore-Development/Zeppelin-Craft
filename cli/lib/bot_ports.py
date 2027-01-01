"""Shared RPC port registry for agent-wow packet-client instances (ACF-219 Track A).

Every bot instance (a dir with config.yaml + config/ + data/) listens on its own worldrpc port. Ports
used to be hand-copied from another instance's config, and by 2026-12-13 13 ports were configured in
two instances each (fleet vs old start-area dirs, I-500 runners vs the quest fleet), so two sessions'
bots could fight over one port. The registry hands out one port per instance dir, under a lock, and
never one that is registered, configured in any instance's config.yaml, or bound right now.

Registry: Zeppelin-Tools/agent-wow-ports.json  {"<port>": {"dir", "owner", "account", "at"}}
"""
from __future__ import annotations

import fcntl
import json
import os
import re
import socket
import time
from contextlib import contextmanager
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[3] / 'Zeppelin-Tools'
REGISTRY = TOOLS / 'agent-wow-ports.json'
LOCK = TOOLS / '.agent-wow-ports.lock'
RANGE = range(8100, 8400)
PERSONA_RANGES = {                  # testers with their own block: the first one is full, and its kits lend each other ports
    'ac-tester2': range(8400, 8500),
    'ac-tester3': range(8500, 8600),
    'ac-tester4': range(8600, 8700),
    'ac-tester5': range(8700, 8800),
    'ac-tester6': range(8800, 8900),
}
RESERVED = {8086: 'agent-wow-run (ZEPPKT, the shared single bot)'}


@contextmanager
def _locked():
    LOCK.touch(exist_ok=True)
    with LOCK.open('r+') as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        reg = json.loads(REGISTRY.read_text()) if REGISTRY.exists() else {}
        yield reg
        tmp = REGISTRY.with_suffix('.tmp')
        tmp.write_text(json.dumps(reg, indent=1, sort_keys=True))
        tmp.replace(REGISTRY)


def config_port(cfg: Path) -> int | None:
    sect = ''
    for line in cfg.read_text().splitlines():
        if line and not line.startswith(' '):
            sect = line.split(':')[0]
        m = re.match(r'\s+port:\s*(\d+)', line)
        if sect == 'worldrpc' and m:
            return int(m.group(1))
    return None


def configured() -> dict[int, list[str]]:
    """port -> instance dirs whose config.yaml uses it (every agent-wow* dir under Zeppelin-Tools)."""
    out: dict[int, list[str]] = {}
    for cfg in TOOLS.glob('agent-wow*/**/config.yaml'):
        if cfg.parent.name in ('config', 'modules') or 'modules' in cfg.parts:
            continue
        p = config_port(cfg)
        if p:
            out.setdefault(p, []).append(str(cfg.parent))
    return out


def bound(port: int) -> bool:
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(('127.0.0.1', port))
            return False
        except OSError:
            return True


def my_range() -> range:
    return PERSONA_RANGES.get(Path(os.environ.get('AC_PERSONA_RUN', '')).name, RANGE)


def allocate(instance_dir: Path | str, owner: str, account: str = '') -> int:
    """The instance's registered port, or a new one that nothing else registers, configures or binds."""
    d = str(Path(instance_dir).resolve())
    with _locked() as reg:
        for p, e in reg.items():
            if e['dir'] == d:
                e.update(owner=owner, account=account or e.get('account', ''))
                return int(p)
        conf = configured()
        mine = config_port(Path(d) / 'config.yaml') if (Path(d) / 'config.yaml').exists() else None
        if mine and str(mine) not in reg and mine not in RESERVED and all(x == d for x in conf.get(mine, [])):
            reg[str(mine)] = dict(dir=d, owner=owner, account=account, at=time.strftime('%Y-%m-%d %H:%M:%S'))
            return mine        # an instance keeps the port it already has when nobody else claims it
        for p in my_range():
            if str(p) in reg or p in RESERVED or bound(p):
                continue
            if any(x != d for x in conf.get(p, [])):
                continue
            reg[str(p)] = dict(dir=d, owner=owner, account=account, at=time.strftime('%Y-%m-%d %H:%M:%S'))
            return p
    raise RuntimeError(f'no free agent-wow port in {my_range().start}-{my_range().stop - 1}')


def release(instance_dir: Path | str):
    d = str(Path(instance_dir).resolve())
    with _locked() as reg:
        for p in [p for p, e in reg.items() if e['dir'] == d]:
            del reg[p]


def report() -> list[str]:
    """One line per port in use anywhere, flagging ports shared by several instances or unregistered."""
    reg = json.loads(REGISTRY.read_text()) if REGISTRY.exists() else {}
    conf = configured()
    lines = []
    for p in sorted(set(conf) | {int(k) for k in reg} | set(RESERVED)):
        dirs = sorted(set(conf.get(p, [])) | ({reg[str(p)]['dir']} if str(p) in reg else set()))
        e = reg.get(str(p), {})
        flag = 'CLASH' if len(dirs) > 1 else ('reserved' if p in RESERVED else ('ok' if e else 'unregistered'))
        who = f"{e.get('owner', '')} {e.get('account', '')}".strip() or RESERVED.get(p, '')
        live = 'listening' if bound(p) else '-'
        lines.append(f"{p}  {flag:<12} {live:<9} {who:<28} " + ', '.join(Path(x).relative_to(TOOLS).as_posix() for x in dirs))
    return lines
