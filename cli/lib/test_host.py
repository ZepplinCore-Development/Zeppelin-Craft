"""F-241 test hosts: where `zep client` runs the client.

A test host (Starscream) runs `python3 -m lib.test_agent serve`: an HTTP agent on :8791 with a bearer token.
`zep client` sends each @hostcall there (see commands/client.py) and gets the result back.

Choosing the host (ZEP_CLIENT_HOST or `zep client --host`):
    auto        default. A session that holds a slot keeps using that slot's host. Otherwise start/drive
                take Starscream when its agent answers and has a free slot, else a local slot (fallback);
                every other command uses the local client.
    starscream  always the test host (fails when it is down)
    local       always this machine (the pre-F-241 behaviour)

Config (env, else defaults):
    ZEP_STARSCREAM_URL      http://192.168.0.120:8791
    ZEP_STARSCREAM_TOKEN    the token itself, else the file ~/.config/zep/starscream.token (0600). The token
                            is in Joplin "Starscream - Host Config", section "Test-client setup on Starscream".
"""
import json
import os
import tarfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import click

STARSCREAM_URL = os.getenv('ZEP_STARSCREAM_URL', 'http://192.168.0.120:8791')
TOKEN_FILE = Path(os.getenv('ZEP_STARSCREAM_TOKEN_FILE', Path.home() / '.config/zep/starscream.token'))
# A session's host + slot while it holds a lock, so `shot`/`type`/`stop` after `drive` reach the same client.
SESSION_DIR = Path.home() / '.cache/zep-client/sessions'
# Env passed with every call: the client's settings are the caller's, not the agent's.
PASS_ENV = ('ZEP_CLIENT_RES', 'ZEP_CLIENT_MAXFPS', 'WINEDEBUG', 'ZEP_CLIENT_VK_ICD', 'ZEP_CLIENT_API')
CLI_ROOT = Path(__file__).resolve().parent.parent      # Zeppelin-Craft/cli


def _token():
    tok = os.getenv('ZEP_STARSCREAM_TOKEN')
    if tok:
        return tok.strip()
    if TOKEN_FILE.exists():
        return TOKEN_FILE.read_text().strip()
    raise click.ClickException(f'no Starscream agent token: put it in {TOKEN_FILE} (chmod 600) - '
                               'Joplin "Starscream - Host Config"')


class Remote:
    """A test host's agent. call() runs a @hostcall there."""

    def __init__(self, name, url):
        self.name, self.url = name, url.rstrip('/')

    def _req(self, path, body=None, timeout=30):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.url + path, data=data, method='GET' if body is None else 'POST',
                                     headers={'Authorization': f'Bearer {_token()}',
                                              'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            raise click.ClickException(f'{self.name} agent: HTTP {e.code} {e.read()[:300].decode(errors="replace")}')
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            raise click.ClickException(f'{self.name} agent unreachable at {self.url}: {e}')

    def health(self, timeout=10):   # 3 s was too short for a busy host: auto fell back to local
        return self._req('/health', timeout=timeout)

    def call(self, fn, slot, args, kwargs, timeout=1800):
        env = {k: os.environ[k] for k in PASS_ENV if os.environ.get(k)}   # empty = the host's own default
        r = self._req('/call', {'fn': fn, 'slot': slot, 'args': list(args), 'kwargs': kwargs, 'env': env},
                      timeout=timeout)
        if r.get('stdout'):
            click.echo(r['stdout'], nl=False)
        if not r.get('ok'):
            raise click.ClickException(f"[{self.name}] {r.get('error') or 'call failed'}")
        res = r.get('result')
        return tuple(res) if isinstance(res, list) else res   # (x, y, w, h), (lock, running) crossed as lists

    def sync(self, timeout=7200):
        return self._req('/sync', {}, timeout=timeout)

    def update(self, timeout=600):
        return self._req('/update', {}, timeout=timeout)


def starscream():
    return Remote('starscream', STARSCREAM_URL)


def _session_file(owner):
    return SESSION_DIR / (''.join(c if c.isalnum() or c in '-_.@' else '_' for c in owner) + '.json')


def remember(owner, host, slot):
    SESSION_DIR.mkdir(parents=True, exist_ok=True)
    _session_file(owner).write_text(json.dumps({'host': host, 'slot': slot, 'since': time.time()}))


def forget(owner):
    _session_file(owner).unlink(missing_ok=True)


def remembered(owner):
    try:
        return json.loads(_session_file(owner).read_text())
    except (OSError, ValueError):
        return None


def choose(mode, owner, launching):
    """(Remote or None, reason). None = this machine."""
    mode = (mode or 'auto').lower()
    if mode == 'local':
        return None, 'ZEP_CLIENT_HOST=local'
    if mode == 'starscream':
        r = starscream()
        r.health()   # fail loudly now, not mid-run
        return r, 'ZEP_CLIENT_HOST=starscream'
    if mode != 'auto':
        raise click.ClickException(f'ZEP_CLIENT_HOST={mode}: use auto, starscream or local')
    held = remembered(owner)
    if held:
        if held['host'] == 'local':
            return None, 'this session holds a local slot'
        return starscream(), f"this session holds starscream slot {held.get('slot')}"
    if not launching:
        return None, 'no slot held; local client'
    r = starscream()
    try:
        h = r.health()
    except click.ClickException as e:
        return None, f'fallback to local: {e.message}'
    if not any(not s.get('busy', s.get('running')) and s.get('set_up') for s in h.get('slots', [])):
        return None, 'fallback to local: every Starscream slot is busy'
    return r, 'starscream has a free slot'


# -- tools bundle (DEV/TOOLS) -----------------------------------------------------------------------

AGENT_FILES = ['commands/__init__.py', 'commands/client.py', 'lib/__init__.py', 'lib/test_agent.py']
WINE_DIR = Path(os.getenv('WINE_DIR', Path.home() / '.local/wine'))
D3DCOMPILER = Path(os.getenv('ZEP_CLIENT_D3DCOMPILER',
                             '/workspace/project/Zeppelin-Tools/Wow Model Viewer/D3Dcompiler_47.dll'))
STOCK_MPQ = Path(os.getenv('STOCK_DIR', '/workspace/project/Zeppelin-Tools/Asset Library/STOCK')) / 'MPQ'
BUNDLE_DIR = Path(os.getenv('ZEP_TOOLS_BUILD_DIR', '/workspace/project/Zeppelin-Tools/f219-runs/f241/tools'))


def build_tools_bundle():
    """{served name: local file} for DEV/TOOLS: agent.tar.gz (the agent code), wine.tar.gz (portable
    Wine, rebuilt only when missing), D3Dcompiler_47.dll."""
    BUNDLE_DIR.mkdir(parents=True, exist_ok=True)
    agent = BUNDLE_DIR / 'agent.tar.gz'
    with tarfile.open(agent, 'w:gz') as t:
        for rel in AGENT_FILES:
            t.add(CLI_ROOT / rel, arcname=f'cli/{rel}')
    out = {'agent.tar.gz': agent, 'D3Dcompiler_47.dll': D3DCOMPILER}
    wine = BUNDLE_DIR / 'wine.tar.gz'
    if not wine.exists():
        click.echo(f'packing {WINE_DIR} (once; delete {wine} to repack)')
        with tarfile.open(wine, 'w:gz') as t:
            t.add(WINE_DIR, arcname='wine')
    out['wine.tar.gz'] = wine
    return out


def stock_files():
    """{served name under TOOLS/stock/: STOCK file}: the 3.3.5a base a test host's launcher Data/ starts from."""
    files = {}
    for f in sorted(STOCK_MPQ.glob('*.MPQ')):
        files[f'stock/{f.name}'] = f
    for f in sorted((STOCK_MPQ / 'enUS').glob('*.MPQ')):
        files[f'stock/enUS/{f.name}'] = f
    return files
