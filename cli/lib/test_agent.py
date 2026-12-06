"""F-241 test-host agent: runs `zep client` host calls on a test host (Starscream) for claude-ac.

    python3 -m lib.test_agent serve        the HTTP agent (systemd unit zep-agent.service, user zeptest)
    python3 -m lib.test_agent bootstrap    one-time: Wine, stock MPQs, launcher, first sync, slot setup
    python3 -m lib.test_agent sync         launcher headless sync (DEV channel) + refresh every slot

Runs from ~/zep-tools/cli (unpacked from DEV/TOOLS/agent.tar.gz) with only commands/client.py and this file:
no cli/.env, no database, no account credentials. claude-ac keeps those and sends one host call at a time.

HTTP (every request needs `Authorization: Bearer <token>`; the token file is ZEP_AGENT_TOKEN_FILE):
    GET  /health   agent version, slots (set up / running / lock), load, free memory
    POST /call     {fn, slot, args, kwargs, env} -> {ok, result, stdout, error}: one @hostcall from
                   commands/client.py, run in a fresh `python3 -m lib.test_agent call` process (the module's
                   settings are read at import, so a fresh process per call takes the caller's env cleanly).
                   A `_start` call runs a sync first (<1 s when nothing changed): every launch has the
                   current DEV/release files, and its SYNC line is the first line of the call's stdout.
    POST /sync     launcher `--headless --channel dev` + refresh_files on every set-up slot
    POST /update   pull DEV/TOOLS (agent code, Wine, d3dcompiler) when changed, then exit: systemd restarts
                   the agent on the new code

Host layout (env, defaults):
    ZEP_AGENT_HOME      ~/zep-tools           agent code (cli/), D3Dcompiler_47.dll
    ZEP_CLIENT_FILES    ~/zeppelin            launcher install: Zeppelin, Data/ (stock + PATCH-*), WowClient64.exe
    ZEP_PATCH_URL       http://192.168.0.55:8111/
    ZEP_AGENT_PORT      8791
    ZEP_AGENT_TOKEN_FILE ~/.config/zep-agent/token
    Client defaults the agent sets unless the unit overrides them: XROOT=/usr (distro Xvfb/xdotool),
    ZEP_CLIENT_GPU=system (distro Vulkan; ZEP_CLIENT_VK_ICD pins a device), ZEP_CLIENT_D3DCOMPILER.
"""
import contextlib
import hashlib
import hmac
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import threading
import time
import traceback
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HOME = Path.home()
AGENT_HOME = Path(os.getenv('ZEP_AGENT_HOME', HOME / 'zep-tools'))
FILES = Path(os.getenv('ZEP_CLIENT_FILES', HOME / 'zeppelin'))
PATCH_URL = os.getenv('ZEP_PATCH_URL', 'http://192.168.0.55:8111/').rstrip('/') + '/'
TOOLS_URL = PATCH_URL + 'DEV/TOOLS/'
PORT = int(os.getenv('ZEP_AGENT_PORT', '8791'))
TOKEN_FILE = Path(os.getenv('ZEP_AGENT_TOKEN_FILE', HOME / '.config/zep-agent/token'))
REALM = os.getenv('ZEP_REALM', '192.168.0.55')
CLI_DIR = Path(__file__).resolve().parent.parent
STATE = AGENT_HOME / 'tools-manifest.json'      # the DEV/TOOLS manifest this host last installed

CLIENT_DEFAULTS = {
    'XROOT': '/usr',
    'ZEP_CLIENT_GPU': 'system',
    'ZEP_CLIENT_FILES': str(FILES),
    'ZEP_CLIENT_D3DCOMPILER': str(AGENT_HOME / 'D3Dcompiler_47.dll'),
}
for _k, _v in CLIENT_DEFAULTS.items():
    os.environ.setdefault(_k, _v)

_sync_lock = threading.Lock()


def log(msg):
    print(time.strftime('%H:%M:%S'), msg, flush=True)


def version():
    h = hashlib.md5()
    for rel in ('commands/client.py', 'lib/test_agent.py'):
        h.update((CLI_DIR / rel).read_bytes())
    return h.hexdigest()[:12]


# -- one host call (runs in its own process) ---------------------------------------------------------

def run_call(req):
    """Run one @hostcall in this process; returns the response dict."""
    os.environ.update(req.get('env') or {})
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            from commands import client as cl
            import click
            cl._use_slot(int(req.get('slot') or 0))
            fn = cl.HOSTCALLS.get(req['fn'])
            if fn is None:
                return {'ok': False, 'error': f"unknown host call {req['fn']!r}", 'stdout': ''}
            try:
                result = fn(*req.get('args', []), **req.get('kwargs', {}))
            except click.ClickException as e:
                return {'ok': False, 'error': e.message, 'stdout': out.getvalue()}
        return {'ok': True, 'result': result, 'stdout': out.getvalue()}
    except Exception as e:   # noqa: BLE001 - reported to the caller
        return {'ok': False, 'error': f'{type(e).__name__}: {e}\n{traceback.format_exc(limit=4)}',
                'stdout': out.getvalue()}


def call_subprocess(req, timeout=3600):
    env = dict(os.environ, PYTHONPATH=str(CLI_DIR))
    p = subprocess.run([sys.executable, '-m', 'lib.test_agent', 'call'], input=json.dumps(req), cwd=CLI_DIR,
                       env=env, capture_output=True, text=True, timeout=timeout)
    for line in reversed(p.stdout.splitlines()):
        if line.startswith('{'):
            try:
                return json.loads(line)
            except ValueError:
                break
    return {'ok': False, 'error': f'call process exit {p.returncode}: {p.stderr[-1500:]}', 'stdout': p.stdout[-1500:]}


# -- sync / update / bootstrap -------------------------------------------------------------------------

def slot_count():
    return int(os.getenv('ZEP_CLIENT_SLOTS', '3'))


def slots():
    r = call_subprocess({'fn': '_slots_overview', 'slot': 0, 'args': [], 'kwargs': {}})
    return r.get('result') or [] if r.get('ok') else []


def sync():
    """Launcher headless sync on the DEV channel, then re-link every set-up slot."""
    with _sync_lock:
        launcher = FILES / 'Zeppelin'
        if not launcher.exists():
            return {'ok': False, 'error': f'{launcher} missing - run bootstrap'}
        p = subprocess.run([str(launcher), '--headless', '--channel', 'dev', '--base-url', PATCH_URL],
                           cwd=FILES, capture_output=True, text=True, timeout=7200)
        line = next((l for l in reversed(p.stdout.splitlines()) if l.startswith('SYNC ')), p.stdout[-500:])
        refreshed = {}
        for s in slots():
            if s['set_up']:
                r = call_subprocess({'fn': 'refresh_files', 'slot': s['n'], 'args': [], 'kwargs': {}})
                refreshed[s['n']] = r.get('result') if r.get('ok') else r.get('error')
        log(f'sync: {line} refreshed={refreshed}')
        return {'ok': p.returncode == 0, 'rc': p.returncode, 'sync': line, 'refreshed': refreshed}


def _get(url, dest, expect_md5=None, expect_size=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + '.part')
    with urllib.request.urlopen(url, timeout=60) as r, open(tmp, 'wb') as f:
        shutil.copyfileobj(r, f, 1 << 22)
    if expect_size is not None and tmp.stat().st_size != expect_size:
        raise RuntimeError(f'{url}: got {tmp.stat().st_size} bytes, manifest says {expect_size}')
    if expect_md5:
        h = hashlib.md5()
        with open(tmp, 'rb') as f:
            for chunk in iter(lambda: f.read(1 << 22), b''):
                h.update(chunk)
        if h.hexdigest() != expect_md5:
            raise RuntimeError(f'{url}: md5 {h.hexdigest()} != {expect_md5}')
    tmp.replace(dest)


def _manifest():
    with urllib.request.urlopen(TOOLS_URL + 'manifest.json', timeout=30) as r:
        return json.loads(r.read())


def update_tools(include_stock=False):
    """Install what changed in DEV/TOOLS since the last install. Returns the names installed."""
    have = json.loads(STATE.read_text()) if STATE.exists() else {}
    want = _manifest()
    done = []
    for name, m in sorted(want.items()):
        if name.startswith('stock/'):
            if not include_stock:
                continue
            dest = FILES / 'Data' / name[len('stock/'):]
            if dest.exists() and dest.stat().st_size == m['size']:
                continue
            log(f'stock {name} ({m["size"] >> 20} MB)')
            _get(TOOLS_URL + name, dest, expect_size=m['size'])
            done.append(name)
            continue
        if have.get(name, {}).get('md5') == m.get('md5'):
            continue
        dl = AGENT_HOME / 'dl' / name
        log(f'tools {name}')
        _get(TOOLS_URL + name, dl, expect_md5=m.get('md5'), expect_size=m.get('size'))
        if name == 'agent.tar.gz':
            with tarfile.open(dl) as t:
                t.extractall(AGENT_HOME, filter='data')
        elif name == 'wine.tar.gz':
            target = HOME / '.local'
            shutil.rmtree(target / 'wine', ignore_errors=True)
            with tarfile.open(dl) as t:
                t.extractall(target, filter='tar')   # Wine ships symlinks inside its tree
        else:
            shutil.copy2(dl, AGENT_HOME / name)
        dl.unlink()
        done.append(name)
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps({k: v for k, v in want.items() if not k.startswith('stock/')}, indent=2))
    return done


def install_launcher():
    """The launcher binary: the DEV launcher when one is published, else the release one."""
    reg = {}
    for url in (PATCH_URL + 'DEV/patch_register.json', PATCH_URL + 'patch_register.json'):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                reg = json.loads(r.read())
        except Exception:   # noqa: BLE001 - no DEV register = use release
            continue
        if reg.get('launcher', {}).get('linux'):
            base = url.rsplit('/', 1)[0] + '/LAUNCHER/'
            a = reg['launcher']['linux']
            dest = FILES / 'Zeppelin'
            if dest.exists() and hashlib.md5(dest.read_bytes()).hexdigest() == a['checksum']:
                return f"launcher v{reg['launcher']['version']} already installed"
            _get(base + a['file'], dest, expect_md5=a['checksum'])
            dest.chmod(0o755)
            return f"launcher v{reg['launcher']['version']} from {base}"
    raise RuntimeError('no launcher block in the DEV or release register')


def bootstrap():
    FILES.mkdir(parents=True, exist_ok=True)
    log('tools: ' + ', '.join(update_tools(include_stock=True)) or 'current')
    log(install_launcher())
    log(f"sync: {sync()}")
    for n in range(slot_count()):
        r = call_subprocess({'fn': '_setup', 'slot': n, 'args': [REALM], 'kwargs': {}}, timeout=1800)
        log(f"slot {n} setup: {'ok' if r.get('ok') else r.get('error')}\n{r.get('stdout', '')}")


# -- HTTP ------------------------------------------------------------------------------------------------

def _token():
    return TOKEN_FILE.read_text().strip()


class Handler(BaseHTTPRequestHandler):
    server_version = 'zep-agent'

    def log_message(self, fmt, *args):
        log(f'{self.address_string()} {fmt % args}')

    def _send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _authorised(self):
        got = self.headers.get('Authorization', '')
        if not hmac.compare_digest(got.encode(), f'Bearer {_token()}'.encode()):
            self._send(401, {'ok': False, 'error': 'bad token'})
            return False
        return True

    def _body(self):
        n = int(self.headers.get('Content-Length') or 0)
        return json.loads(self.rfile.read(n) or b'{}')

    def do_GET(self):
        if not self._authorised():
            return
        if self.path == '/health':
            mem = {l.split(':')[0]: int(l.split()[1]) for l in open('/proc/meminfo') if l.split()}
            self._send(200, {'ok': True, 'version': version(), 'slots': slots(), 'load': os.getloadavg(),
                             'mem_available_mb': mem.get('MemAvailable', 0) // 1024,
                             'gpu': os.environ.get('ZEP_CLIENT_GPU'), 'vk_icd': os.environ.get('ZEP_CLIENT_VK_ICD')})
        else:
            self._send(404, {'ok': False, 'error': 'not found'})

    def do_POST(self):
        if not self._authorised():
            return
        try:
            body = self._body()
            if self.path == '/call':
                pre = ''
                if body.get('fn') == '_start':
                    # Every launch runs the current DEV/release files: a sync is <1 s when nothing changed.
                    s = sync()
                    pre = f"[agent] {s.get('sync') or 'sync failed rc=%s' % s.get('rc')}\n"
                r = call_subprocess(body, timeout=int(body.get('timeout', 3600)))
                r['stdout'] = pre + (r.get('stdout') or '')
                self._send(200, r)
            elif self.path == '/sync':
                self._send(200, sync())
            elif self.path == '/update':
                done = update_tools()
                self._send(200, {'ok': True, 'installed': done, 'restarting': bool(done)})
                if done:
                    threading.Timer(0.5, lambda: os._exit(0)).start()   # systemd restarts us on the new code
            else:
                self._send(404, {'ok': False, 'error': 'not found'})
        except Exception as e:   # noqa: BLE001
            self._send(500, {'ok': False, 'error': f'{type(e).__name__}: {e}'})


def serve():
    if not TOKEN_FILE.exists():
        sys.exit(f'no token file {TOKEN_FILE}')
    log(f'zep-agent {version()} on :{PORT}, files {FILES}, patches {PATCH_URL}')
    ThreadingHTTPServer(('0.0.0.0', PORT), Handler).serve_forever()


def main(argv):
    cmd = argv[1] if len(argv) > 1 else 'serve'
    if cmd == 'call':
        print(json.dumps(run_call(json.loads(sys.stdin.read())), default=str))
    elif cmd == 'serve':
        serve()
    elif cmd == 'sync':
        print(json.dumps(sync(), indent=2))
    elif cmd == 'update':
        print(update_tools())
    elif cmd == 'bootstrap':
        bootstrap()
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main(sys.argv)
