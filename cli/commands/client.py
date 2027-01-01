"""zep client — offscreen test client (F-219 Track B).

Runs the REAL shipped client (nginx/wow/EXE64 WowClient64.exe, the x64 source build players run
since F-224, + our PATCH MPQs over the stock 3.3.5a MPQs) under Wine on a virtual X display with Mesa software GL, so a CC instance can
log in, move around and screenshot it without a GPU, root or a user round trip.

    zep client setup              build/refresh everything (idempotent)
    zep client --slot N CMD       run CMD against client slot N (0 or 1)
    zep client account [NAME]     create a test account (default non-GM ZEPTEST; --gm N for a GM one)
    zep client chars [-a NAME]    an account's characters in character-select order
    zep client start / stop       launch in the background (-a/--char preselect) / log out and kill (--now: just kill)
    zep client release            hand the client back (log out, stop it, drop this session's lock)
    zep client status             display, window, lock holder, accounts
    zep client login              type the stored credentials (--enter-world: the preselected char)
    zep client shot OUT.png       screenshot cropped to the client window
    zep client drive OUTDIR       launch -> login -> charselect -> world, a screenshot per stage
                                  (-a ACCOUNT --char NAME --purpose "I-123 check")

Three client SLOTS (MAX_SLOTS - RAM: ~0.75 GB a client in the field, ~1.1 GB in a city, 16 GB
container cap): slot 0 = ~/wowtest, :77, ~/.wine-wowtest; slot N = ~/wowtest-N, :77+N,
~/.wine-wowtest-N (`zep client --slot N setup` once; shares Interface/ and the accounts).
Rendering: the host iGPU by default (ZEP_CLIENT_GPU: all | radv | vgl | cpu), capped at --fps-cap / ZEP_CLIENT_MAXFPS (20; 0 = uncapped),
at ZEP_CLIENT_RES (1280x800; 3840x2160 = 4K shots to crop, pair with ZEP_CLIENT_MAXFPS 5-10).
Without --slot a command uses the slot this session holds, and start/drive take the first free one.
type/key/click/burst/scene/shot/log/login/stop act only on a slot this session holds (ACI-509): with none held
they refuse instead of falling through to slot 0; `zep client --slot N --force CMD` is the deliberate override.
Each slot has its own client.lock: start/drive refuse while another session's client is live there
(--force overrides; a lock with no live client is stale and taken over once it is 3 minutes old), and refuse an account the
server reports online - a second login kicks the first client. Character choice =
lastCharacterIndex written to the slot's Config.wtf before launch.
Test builds: `drive --exe FILE --overlay PATCH-ZZ-X.MPQ --cvar NAME=VALUE` stages them into the slot AFTER the lock
is taken and records them in the lock; `release`, and any session taking over the stale lock, puts the live exe back,
deletes the overlays and the CVar lines. Never copy test files into a slot by hand: an idle slot's lock reads as
stale, so another session can launch on top of them (I-490, 2026-12-12: a mado run started on a test exe).
    zep client measure PNG...     colour sanity numbers for captures
    zep client selftest           prove the capture path isn't garbling colour (I-380)
    zep client refresh            re-sync exe/patch links (setup minus the downloads)

Kept current automatically: `zep build exe source ship` and `zep build patch-mpq`
call refresh_if_present() after writing to nginx. Patches: every start takes a hardlink snapshot of the served
PATCH-*.MPQ for its slot (lib/patch_snapshot.py), so a running client keeps the version it started with while
patches are built, and the next start has the new one. The build hook renews only idle, unlocked slots.

Layout (none of it tracked except this file):
    ~/.local/xvfb/usr     Xvfb, xdotool, xkbcomp unpacked from Ubuntu jammy .debs (no root)
    ~/wowtest             assembled client: Data/ symlinks, WowClient64.exe copy, WTF/, Logs/, account.txt
                          Logs/wine/wine-<time>.log per run (+seh on; last 20 kept), wine.log -> newest;
                          crash reports land in Errors/<time> Crash.txt
    ~/.wine-wowtest       Wine prefix
    ~/.local/wine         portable Wine 11 (from the retroport toolchain, Joplin "Retroport Toolchain")

Captures use XGetImage. NEVER xwd (I-380): with a private-colormap window open - Wine always makes
one - xwd writes 24bpp, and a 32bpp decode looks like a grey, vertically striped, 3/4-width render.
"""
import colorsys
import contextlib
import fcntl
import math
import ctypes
import ctypes.util
import gzip
import json
import os
import secrets
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import base64
import functools
import io
from types import SimpleNamespace

import click

try:   # a test host (F-241) runs this module without the rest of zep: no cli/.env there
    from lib.env import NGINX_PATH as NGINX
except (ImportError, SystemExit):
    NGINX = Path(os.getenv('NGINX_PATH', '/nonexistent-nginx'))

_HOME = Path.home()
# Slot 0 = the original single client. Slot N>0 = <dir>-N, display :77+N, <prefix>-N.
# Three slots max: one client is ~0.75 GB in the field, ~1.1 GB in a city (client + Wine + Xvfb), the container
# is capped at 16 GB shared with every session and its tools. Rendering is on the host iGPU and capped at
# ZEP_CLIENT_MAXFPS (2026-11-08), so three clients fit in CPU and GPU too.
MAX_SLOTS = int(os.getenv('ZEP_CLIENT_SLOTS', '3'))
BASE_DIR = Path(os.getenv('WOWTEST_DIR', _HOME / 'wowtest'))
BASE_PREFIX = Path(os.getenv('WOWTEST_WINEPREFIX', _HOME / '.wine-wowtest'))
BASE_DISPLAY = int(os.getenv('WOWTEST_DISPLAY', ':77').lstrip(':'))
SLOT = 0
CLIENT_DIR = BASE_DIR
XROOT = Path(os.getenv('XROOT', _HOME / '.local/xvfb/usr'))
WINE_DIR = Path(os.getenv('WINE_DIR', _HOME / '.local/wine'))
WINEPREFIX = BASE_PREFIX
DISPLAY = f':{BASE_DISPLAY}'
STOCK = Path(os.getenv('STOCK_DIR', '/workspace/project/Zeppelin-Tools/Asset Library/STOCK'))
DEB_CACHE = Path(os.getenv('XDEB_CACHE', _HOME / '.cache/zep-client/debs'))
# Accounts are shared by every slot (they live in slot 0's dir); locks and logs are per slot.
ACCOUNT_FILE = BASE_DIR / 'account.txt'
ACCOUNTS_DIR = BASE_DIR / 'accounts'
LOCK_FILE = CLIENT_DIR / 'client.lock'


def _slot_paths(n):
    if n == 0:
        return BASE_DIR, BASE_PREFIX, f':{BASE_DISPLAY}'
    return (BASE_DIR.with_name(f'{BASE_DIR.name}-{n}'), BASE_PREFIX.with_name(f'{BASE_PREFIX.name}-{n}'),
            f':{BASE_DISPLAY + n}')


def _use_slot(n):
    """Point every module-level path at slot n (the helpers read these globals at call time)."""
    global SLOT, CLIENT_DIR, WINEPREFIX, DISPLAY, LOCK_FILE, LOG_DIR
    if not 0 <= n < MAX_SLOTS:  # on a remote host this is its slot count (_slot_count)
        raise click.ClickException(f'slot {n} out of range - {MAX_SLOTS} slots (0..{MAX_SLOTS - 1})')
    SLOT = n
    CLIENT_DIR, WINEPREFIX, DISPLAY = _slot_paths(n)
    LOCK_FILE = CLIENT_DIR / 'client.lock'
    LOG_DIR = CLIENT_DIR / 'Logs/wine'


# -- client host (F-241) --------------------------------------------------------------------------
# Everything that touches the machine the client runs on (X display, xdotool, screenshots, Wine, the slot's
# files and lock) is a @hostcall. HOST None = this machine. HOST = a lib.test_host.Remote = a test host
# (Starscream): the call goes to its agent, which runs the same function there on the same slot and returns
# the result. Orchestration (accounts and credentials, SQL checks, stage timing, saving PNGs) stays here.
# Arguments and results cross as JSON: no Paths, no objects.
HOST = None
HOSTCALLS = {}


def hostcall(fn):
    HOSTCALLS[fn.__name__] = fn

    @functools.wraps(fn)
    def call(*args, **kwargs):
        if HOST is None:
            return fn(*args, **kwargs)
        return HOST.call(fn.__name__, SLOT, args, kwargs)
    return call


def _host_name():
    return HOST.name if HOST else 'local'
CLIENT_ZIP_ROOT = 'ChromieCraft_3.3.5a'
# F-241 test host: the client files come from a launcher install (`Zeppelin --headless --channel dev` keeps
# it current) instead of nginx + the STOCK library. Its Data/ holds the stock MPQs (seeded once from
# DEV/TOOLS/stock) and the launcher's PATCH-*.MPQ; the exe sits next to the launcher.
FILES_SRC = Path(os.environ['ZEP_CLIENT_FILES']) if os.getenv('ZEP_CLIENT_FILES') else None
SYSTEM_X = str(XROOT) == '/usr'   # distro Xvfb/xdotool (a test host): no .deb unpacking, no binary patch

# Client resolution: ZEP_CLIENT_RES (default 1280x800; e.g. 3840x2160 for 4K shots to crop at full detail).
# The Xvfb screen is larger than the window on purpose: at the screen's own size Wine shrinks the window
# (1280x800 -> 1224x765) and the client frame no longer matches gxResolution.
def _res():
    try:
        w, h = (int(v) for v in os.getenv('ZEP_CLIENT_RES', '1280x800').lower().split('x'))
    except ValueError:
        click.echo('ZEP_CLIENT_RES must look like 3840x2160 - using 1280x800', err=True)
        return 1280, 800
    return w, h


RES_W, RES_H = _res()
SCREEN_W, SCREEN_H = RES_W + 320, RES_H + 200
SCREEN = f'{SCREEN_W}x{SCREEN_H}x24'
XKB_DIR = Path('/tmp/xkb')   # same length as /usr/bin - see _patch_xvfb
DEBS = ['xvfb', 'xserver-common', 'x11-xkb-utils', 'libunwind8', 'x11-apps', 'xdotool', 'libxdo3']
SPEECH_MPQS = ['speech-enUS', 'expansion-speech-enUS', 'lichking-speech-enUS']
WINDOW_NAME = 'World of Warcraft'
# The client players run (F-224): the x64 source build staged by `zep build exe source ship`. The stock
# 32-bit Wow.exe + WarcraftXL can no longer enter the world (F-171 player field layout, I-413).
EXE_NAME = 'WowClient64.exe'
EXE_FILES = ['WowClient64.exe', 'XvidDecoder.dll']
EXE_SERVE_DIR = 'EXE64'
# Left in a slot by the stock-exe era (Wow.exe, WarcraftXL, the stock 32-bit dlls); removed on
# refresh so the x64 exe can't pick one up from its own directory.
LEGACY_FILES = ['Wow.exe', 'wxl-assets']
# Microsoft's HLSL compiler for the slots (I-442): the HD shaders only match their Vulkan translations when compiled by it.
D3DCOMPILER = Path(os.getenv('ZEP_CLIENT_D3DCOMPILER', '/workspace/project/Zeppelin-Tools/Wow Model Viewer/D3Dcompiler_47.dll'))


# -- environment ----------------------------------------------------------------------------------

def _xlib_env():
    env = dict(os.environ, DISPLAY=DISPLAY)
    env['LD_LIBRARY_PATH'] = str(XROOT / 'lib/x86_64-linux-gnu')
    return env


def _gpu_mode():
    """ZEP_CLIENT_GPU (2026-11-08 trial, host iGPU via /dev/dri): 'vgl' = GL/D3D9 through VirtualGL,
    'radv' = Vulkan on the iGPU through RADV, 'all' = both (the default when /dev/dri and vglrun exist),
    'cpu' = the CPU renderers (llvmpipe / lavapipe)."""
    mode = os.getenv('ZEP_CLIENT_GPU', '').lower()
    if mode:
        return mode                                  # 'cpu' = llvmpipe / lavapipe on purpose; 'system' = distro Vulkan (F-241)
    # Default since 2026-11-08: the iGPU for both APIs when the device and VirtualGL are there.
    return 'all' if Path('/dev/dri/card0').exists() and shutil.which('vglrun') else 'cpu'


def _gpu_wrap():
    if _gpu_mode() in ('vgl', 'all'):
        return ['vglrun', '-d', os.getenv('ZEP_CLIENT_GPU_DEVICE', '/dev/dri/card0')]
    return []


def _gpu_env(env):
    mode = _gpu_mode()
    if mode != 'cpu':
        # Any GPU mode: software GL would put Wine's GL side on llvmpipe (radv used to keep it, 2026-12-06).
        env.pop('LIBGL_ALWAYS_SOFTWARE', None)
    if mode == 'system':
        # F-241 test host: always one pinned ICD (ZEP_CLIENT_VK_ICD, default intel_icd.json = Iris Xe). Never the
        # NVIDIA one: with every ICD visible the client picks the MX550, and a Vulkan client on it under Xvfb took
        # the GPU down (Xid 120 GSP kernel panic, 2026-12-06; only a reboot clears it). The MX550 is also the
        # Pokemon session's ComfyUI card.
        icd = os.getenv('ZEP_CLIENT_VK_ICD') or 'intel_icd.json'
        # A host whose NVIDIA card is meant for the clients (the Linux VM Soundwave) says so itself with
        # ZEP_CLIENT_NVIDIA_OK=1 in its agent's unit; the variable is not passed on from the caller (ACT-241).
        if 'nvidia' in icd.lower() and os.getenv('ZEP_CLIENT_NVIDIA_OK') != '1':
            raise click.ClickException(f'ZEP_CLIENT_VK_ICD={icd}: the NVIDIA GPU is off limits to test clients (F-241); '
                                       f'a host that may use it sets ZEP_CLIENT_NVIDIA_OK=1 in zep-agent.service')
        env['VK_ICD_FILENAMES'] = icd if '/' in icd else f'/usr/share/vulkan/icd.d/{icd}'
        env.setdefault('MESA_VK_WSI_DEBUG', 'sw')   # Xvfb has no DRI3
    if mode in ('radv', 'all'):
        vk = _HOME / '.local/vulkan'             # mesa-vulkan-drivers unpacked without root: lavapipe + RADV
        env['VK_ICD_FILENAMES'] = str(vk / 'radv_icd.json')
        env.setdefault('MESA_VK_WSI_DEBUG', 'sw')  # Xvfb has no DRI3: present by copying frames into the window
        lib = str(vk / 'usr/lib/x86_64-linux-gnu')
        env['LD_LIBRARY_PATH'] = lib + (':' + env['LD_LIBRARY_PATH'] if env.get('LD_LIBRARY_PATH') else '')
    return env


NULL_AUDIO_CONF = 'zep-null-audio.conf'


def _wine_env(bypass_wxl=True):
    env = dict(os.environ, DISPLAY=DISPLAY, WINEPREFIX=str(WINEPREFIX), LIBGL_ALWAYS_SOFTWARE='1')
    _gpu_env(env)
    # +seh logs every exception dispatch (code + address). A #132 often reports only the CRT SEH
    # validator faulting while handling an EARLIER exception; that earlier one is only in this log.
    env.setdefault('WINEDEBUG', 'err+all,+seh')
    # Builtin d3d9 always: the x64 client has no proxy dll (bypass_wxl kept for old callers).
    # d3dcompiler_47 native (Microsoft's, copied beside the exe by _start): Wine's own compiler never yields the bytes
    # of the shipped HD shaders, so the Vulkan translations were refused and Blizzard's kept (I-442, 2026-11-08).
    env['WINEDLLOVERRIDES'] = "d3d9=b;d3dcompiler_47=n,b;mscoree,mshtml="
    # `drive --null-audio`: the hosts have no sound card, so Wine has no audio endpoint and the client's sound engine
    # never initialises (SESound.log "ERROR INITIALIZING"). An ALSA null PCM as the default gives it one, so the
    # sound code (file loads, SESound.log) runs - nothing is heard (ACI-574).
    if (CLIENT_DIR / NULL_AUDIO_CONF).exists():
        env['ALSA_CONFIG_PATH'] = f'/usr/share/alsa/alsa.conf:{CLIENT_DIR / NULL_AUDIO_CONF}'
    return env


@hostcall
def _xrun(args):
    r = subprocess.run([str(XROOT / 'bin' / args[0]), *args[1:]], env=_xlib_env(), capture_output=True, text=True)
    return {'rc': r.returncode, 'stdout': r.stdout, 'stderr': r.stderr}


def _xtool(*args, check=True):
    r = _xrun(list(args))
    if check and r['rc']:
        raise subprocess.CalledProcessError(r['rc'], list(args), r['stdout'], r['stderr'])
    return SimpleNamespace(returncode=r['rc'], stdout=r['stdout'], stderr=r['stderr'])


@hostcall
def _require_setup():
    if not (XROOT / 'bin/Xvfb').exists() or not (CLIENT_DIR / EXE_NAME).exists():
        raise click.ClickException('test client not set up - run: zep client setup')


# -- X display ------------------------------------------------------------------------------------

class _XImage(ctypes.Structure):
    _fields_ = [('width', ctypes.c_int), ('height', ctypes.c_int), ('xoffset', ctypes.c_int),
                ('format', ctypes.c_int), ('data', ctypes.c_void_p), ('byte_order', ctypes.c_int),
                ('bitmap_unit', ctypes.c_int), ('bitmap_bit_order', ctypes.c_int),
                ('bitmap_pad', ctypes.c_int), ('depth', ctypes.c_int),
                ('bytes_per_line', ctypes.c_int), ('bits_per_pixel', ctypes.c_int)]


def _x11():
    x = ctypes.CDLL(ctypes.util.find_library('X11'))
    x.XOpenDisplay.restype = ctypes.c_void_p
    x.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x.XDefaultRootWindow.restype = ctypes.c_ulong
    x.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
    x.XDisplayWidth.argtypes = x.XDisplayHeight.argtypes = [ctypes.c_void_p, ctypes.c_int]
    x.XCloseDisplay.argtypes = [ctypes.c_void_p]
    x.XGetImage.restype = ctypes.POINTER(_XImage)
    x.XGetImage.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_int,
                            ctypes.c_uint, ctypes.c_uint, ctypes.c_ulong, ctypes.c_int]
    x.XDestroyImage = None   # macro in Xlib; image is freed with the process
    return x


@hostcall
def _display_up():
    x = _x11()
    d = x.XOpenDisplay(DISPLAY.encode())
    if d:
        x.XCloseDisplay(d)
    return bool(d)


def _ensure_xkbcomp_wrapper():
    # Our Xvfb is patched to run xkbcomp from /tmp/xkb (see _patch_xvfb); /tmp doesn't persist.
    wrapper = XKB_DIR / 'xkbcomp'
    if not wrapper.exists():
        XKB_DIR.mkdir(parents=True, exist_ok=True)
        wrapper.write_text(f'#!/bin/sh\nLD_LIBRARY_PATH={XROOT}/lib/x86_64-linux-gnu '
                           f'exec {XROOT}/bin/xkbcomp "$@"\n')
        wrapper.chmod(0o755)


def _screen_size():
    """(w, h) of this slot's running Xvfb screen, or None."""
    x = _x11()
    d = x.XOpenDisplay(DISPLAY.encode())
    if not d:
        return None
    try:
        return x.XDisplayWidth(d, 0), x.XDisplayHeight(d, 0)
    finally:
        x.XCloseDisplay(d)


def _xvfb_pids():
    pids = []
    for proc in Path('/proc').iterdir():
        if proc.name.isdigit():
            try:
                argv = (proc / 'cmdline').read_bytes().split(b'\0')
            except OSError:
                continue
            if argv and argv[0].endswith(b'Xvfb') and DISPLAY.encode() in argv:
                pids.append(int(proc.name))
    return pids


def _xvfb_up():
    size = _screen_size()
    if size and (size[0] < SCREEN_W or size[1] < SCREEN_H):
        # ZEP_CLIENT_RES grew past this slot's screen: restart its Xvfb (only this display, only with no client on it).
        if _window_geom():
            raise click.ClickException(f'{DISPLAY} screen is {size[0]}x{size[1]}, too small for {RES_W}x{RES_H}, '
                                       'and a client is running on it - stop it first')
        for pid in _xvfb_pids():
            os.kill(pid, 15)
        for _ in range(20):
            if not _display_up():
                break
            time.sleep(0.25)
        size = None
    if size:
        return
    _ensure_xkbcomp_wrapper()
    log = open(f'/tmp/xvfb{DISPLAY.lstrip(":")}.log', 'w')
    subprocess.Popen([str(XROOT / 'bin/Xvfb'), DISPLAY, '-screen', '0', SCREEN, '-nolisten', 'tcp'],
                     env=_xlib_env(), stdout=log, stderr=log, start_new_session=True)
    for _ in range(20):
        if _display_up():
            return
        time.sleep(0.5)
    raise click.ClickException(f'Xvfb failed to start - see {log.name}')


@hostcall
def _window_geom():
    """(x, y, w, h) of the client window, or None."""
    r = _xtool('xdotool', 'search', '--name', WINDOW_NAME, 'getwindowgeometry', '--shell', check=False)
    vals = dict(line.split('=', 1) for line in r.stdout.splitlines() if '=' in line)
    if 'WIDTH' not in vals:
        return None
    return int(vals['X']), int(vals['Y']), int(vals['WIDTH']), int(vals['HEIGHT'])


def _wait_window(timeout):
    end = time.time() + timeout
    while time.time() < end:
        if _window_geom():
            return True
        time.sleep(2)
    return False


def grab(out, crop=None):
    """Save the screen (optionally cropped to (x, y, w, h)) as PNG via XGetImage, on the client's host."""
    from PIL import Image
    data = base64.b64decode(_capture_png(list(crop) if crop else None))
    Path(out).write_bytes(data)
    return Image.open(io.BytesIO(data))


@hostcall
def _capture_png(crop=None):
    """The screen (optionally cropped) as base64 PNG bytes."""
    from PIL import Image
    x = _x11()
    d = x.XOpenDisplay(DISPLAY.encode())
    if not d:
        raise click.ClickException(f'cannot open display {DISPLAY}')
    w, h = x.XDisplayWidth(d, 0), x.XDisplayHeight(d, 0)
    im = x.XGetImage(d, x.XDefaultRootWindow(d), 0, 0, w, h, 0xFFFFFFFF, 2).contents   # ZPixmap
    if im.bits_per_pixel != 32:
        raise click.ClickException(f'unexpected {im.bits_per_pixel}bpp root image')
    raw = ctypes.string_at(im.data, im.bytes_per_line * h)
    x.XCloseDisplay(d)
    img = Image.frombuffer('RGBX', (w, h), raw, 'raw', 'BGRX', im.bytes_per_line, 1).convert('RGB')
    if crop:
        cx, cy, cw, ch = crop
        img = img.crop((cx, cy, cx + cw, cy + ch))
    buf = io.BytesIO()
    img.save(buf, 'PNG')
    return base64.b64encode(buf.getvalue()).decode()


def measure(path):
    """(r, g, b means, mean saturation, column-delta mean, column-delta max).

    A real colour frame has differing channel means and saturation ~0.3-0.6. I-380's garbled
    captures read identical means, ~0.02 saturation and a high column delta.
    """
    from PIL import Image, ImageFilter
    im = Image.open(path).convert('RGB')
    px = list(im.filter(ImageFilter.GaussianBlur(3)).getdata())   # blur removes per-column noise
    means = [sum(p[c] for p in px) / len(px) for c in range(3)]
    sat = [colorsys.rgb_to_hsv(*(c / 255 for c in p))[1] for p in px[::7]]
    lum = im.convert('L')
    w, h = lum.size
    rows = range(0, h, 4)
    col = [sum(lum.getpixel((cx, y)) for y in rows) / len(rows) for cx in range(w)]
    delta = [abs(col[i + 1] - col[i]) for i in range(w - 1)]
    return (*means, sum(sat) / len(sat), sum(delta) / len(delta), max(delta))


# -- setup ----------------------------------------------------------------------------------------

def _fetch_debs():
    base = 'http://archive.ubuntu.com/ubuntu'
    found = {}
    for dist in ('jammy-updates', 'jammy'):           # newest first
        for comp in ('main', 'universe'):
            url = f'{base}/dists/{dist}/{comp}/binary-amd64/Packages.gz'
            idx = gzip.decompress(urllib.request.urlopen(url, timeout=60).read()).decode()
            for stanza in idx.split('\n\n'):
                f = dict(l.split(': ', 1) for l in stanza.splitlines() if ': ' in l and not l.startswith(' '))
                if f.get('Package') in DEBS and f['Package'] not in found:
                    found[f['Package']] = f['Filename']
    missing = set(DEBS) - set(found)
    if missing:
        raise click.ClickException(f'not in the Ubuntu index: {sorted(missing)}')
    DEB_CACHE.mkdir(parents=True, exist_ok=True)
    paths = []
    for fn in found.values():
        dst = DEB_CACHE / Path(fn).name
        if not dst.exists():
            urllib.request.urlretrieve(f'{base}/{fn}', dst)
        paths.append(dst)
    return paths


def _patch_xvfb():
    """Xvfb has xkbcomp's dir compiled in as /usr/bin (no runtime flag, no root to install there).
    Rewrite it to the same-length /tmp/xkb; _ensure_xkbcomp_wrapper puts a wrapper there."""
    p = XROOT / 'bin/Xvfb'
    b = bytearray(p.read_bytes())
    old, new = b'/usr/bin\x00/usr/share/X11/xkb', b'/tmp/xkb\x00/usr/share/X11/xkb'
    if new in b:
        return False
    i = b.find(old)
    if i < 0 or b.find(old, i + 1) >= 0:
        raise click.ClickException('Xvfb: xkbcomp dir string not found exactly once - '
                                   'package changed, re-derive the patch')
    shutil.copy2(p, p.with_name('Xvfb.orig'))
    b[i:i + 8] = b'/tmp/xkb'
    p.write_bytes(b)
    return True


def _link(src, dst_dir):
    dst = dst_dir / src.name
    if dst.is_symlink() or dst.exists():
        dst.unlink()
    dst.symlink_to(src)


def _install(src, dst):
    """Atomic copy: temp file + rename, so a client running from these files keeps its mapped
    image (an in-place overwrite truncates a mapped exe/dll under the running process)."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_size == src.stat().st_size and dst.read_bytes() == src.read_bytes():
        return False
    tmp = dst.with_name(dst.name + '.zep-tmp')
    shutil.copy2(src, tmp)
    os.replace(tmp, dst)
    return True


def _sync_tree(src, dst):
    # Per-file atomic copy instead of rmtree + copytree: on the UNRAID share rmtree races and
    # fails with "Directory not empty". Then prune what is no longer shipped.
    changed = 0
    for f in src.rglob('*'):
        if f.is_file():
            changed += _install(f, dst / f.relative_to(src))
    for d in list(dst.iterdir()) if dst.exists() else []:
        if not (src / d.name).exists():
            shutil.rmtree(d) if d.is_dir() else d.unlink()
            changed += 1
    return changed


def _patch_files():
    """{name: file} of the PATCH-*.MPQ in a test host's launcher Data/, which its slots link directly."""
    return {f.name: f for f in (FILES_SRC / 'Data').glob('PATCH-*.MPQ')}


def _snapshot_patches(starting=False):
    """Give this slot its own hardlink snapshot of the served patches; returns how many changed. A test host's
    slots link their launcher install instead (0). starting=False (setup, refresh, build hooks) leaves a slot
    alone that is locked or running: its client reads the snapshot, and its next start takes a new one."""
    if FILES_SRC:
        return 0
    from lib import patch_snapshot
    allowed = None if starting else (lambda: not LOCK_FILE.exists() and not _client_running_in(str(WINEPREFIX)))
    changed, foreign = patch_snapshot.take(NGINX, CLIENT_DIR, keep_foreign=starting, allowed=allowed)
    if foreign:
        click.echo(click.style(f"slot {SLOT}: patch link(s) set by hand, kept: {', '.join(foreign)} "
                               f"(`zep client release` + `refresh` puts the live ones back)", fg='yellow'), err=True)
    return changed


def _exe_source(name):
    return FILES_SRC / name if FILES_SRC else NGINX / EXE_SERVE_DIR / name


@hostcall
def refresh_files(force_exe=False):
    """Bring the client's exe copies and PATCH links in line with nginx (or, on a test host, with its
    launcher install). Returns change count. A slot whose lock records a staged test exe (`drive --exe`)
    keeps it unless force_exe (unstaging): build hooks and a test host's /sync refresh every slot.
    Patches of a locked or running slot are left alone (_snapshot_patches)."""
    data = CLIENT_DIR / 'Data'
    keep_exe = not force_exe and ((_read_lock_at(LOCK_FILE) or {}).get('staged') or {}).get('exe')
    changed = 0 if FILES_SRC else _snapshot_patches()
    want = _patch_files() if FILES_SRC else {}
    for f in data.glob('PATCH-*.MPQ') if FILES_SRC else []:
        if f.is_symlink() and (f.name not in want or os.readlink(f) != str(want[f.name])):
            f.unlink()
    for name, f in sorted(want.items()):
        if not (data / name).is_symlink():
            _link(f, data)
            changed += 1
    for name in EXE_FILES:
        if keep_exe and name == EXE_NAME:
            continue
        changed += _install(_exe_source(name), CLIENT_DIR / name)
    for name in LEGACY_FILES:
        if (CLIENT_DIR / name).exists() or (CLIENT_DIR / name).is_symlink():
            (CLIENT_DIR / name).unlink()
            changed += 1
    for f in CLIENT_DIR.glob('*.dll'):
        if f.name not in EXE_FILES:
            f.unlink()
            changed += 1
    if (CLIENT_DIR / 'Extensions').is_dir():
        shutil.rmtree(CLIENT_DIR / 'Extensions')
        changed += 1
    return changed


def refresh_if_present():
    """Build-hook entry point: refresh the test client if this machine has one. Never raises -
    a failed refresh must not fail the build that called it."""
    for slot in range(MAX_SLOTS):
        if (_slot_paths(slot)[0] / EXE_NAME).exists():
            lock, running = _slot_state(slot)
            if lock and lock.get('staged') and running:
                continue   # a session is testing its own build here; release restores live
            _use_slot(slot)
            _refresh_one()
    _use_slot(0)


def _refresh_one():
    try:
        n = refresh_files()
        msg = f'  Test client refreshed ({n} file(s) updated)' if n else '  Test client already current'
        click.echo(click.style(msg, fg='cyan'))
        if n and _display_up() and _window_geom():
            click.echo(click.style('  Test client is running - restart it to load the new files '
                                   '(zep client stop && zep client start)', fg='yellow'))
    except Exception as e:   # noqa: BLE001 - must never break the calling build
        click.echo(click.style(f'  Test client refresh failed (build OK): {e}', fg='yellow'))


# -- commands -------------------------------------------------------------------------------------

LAUNCHING = ('start', 'drive')
SLOT_FIXED = False   # --slot / WOWTEST_SLOT given: _take_lock takes that slot or refuses, never another one
# Commands that send input to a slot's client or read its screen/logs: only on a slot this session holds (ACI-509).
# Without --slot and with no slot held they refuse (they used to fall through to slot 0, typing into another
# session's client); `--slot N --force` is the deliberate override.
HOLDER_ONLY = ('type', 'key', 'click', 'burst', 'scene', 'shot', 'log', 'login', 'stop', 'camera')
HOSTLESS = ('account', 'chars', 'measure', 'host', 'perflog', 'cpuprofile')   # this machine only: accounts, SQL, local PNGs, agent admin


@click.group()
@click.option('--slot', type=int, default=None, envvar='WOWTEST_SLOT',
              help=f'client slot 0..N-1 on the chosen host (default: the slot this session holds, else '
                   f'start/drive take the first free one, input/screen commands refuse, the rest slot 0)')
@click.option('--host', 'host_mode', default=None, envvar='ZEP_CLIENT_HOST',
              help='auto (default: Starscream when free, else local) | starscream | local; `zep client status` shows the slots')
@click.option('--force', 'force_slot', is_flag=True,
              help=f"with --slot N: let {'/'.join(HOLDER_ONLY)} act on a slot this session does not hold")
@click.pass_context
def client(ctx, slot, host_mode, force_slot):
    """Offscreen test client: run, drive and screenshot the real patched client (F-219, F-241)."""
    global HOST, MAX_SLOTS, SLOT_FIXED
    sub = ctx.invoked_subcommand
    if sys.argv[-1] == '--help' and '--' not in sys.argv:
        return   # `zep client stop --help` needs no slot
    if sub not in HOSTLESS:
        from lib import test_host
        # A slot this session locked here before F-241 (no session record) keeps it on this machine.
        held_here = any((_read_lock_at(_slot_paths(n)[0] / 'client.lock') or {}).get('owner') == _owner()
                        for n in range(MAX_SLOTS))
        if held_here and (host_mode or 'auto') == 'auto' and not test_host.remembered(_owner()):
            HOST, why = None, 'this session holds a local slot'
        else:
            HOST, why = test_host.choose(host_mode, _owner(), sub in LAUNCHING)
        if HOST:
            MAX_SLOTS = _slot_count()
        if sub in LAUNCHING or HOST:
            click.echo(click.style(f'client host: {_host_name()} ({why})', fg='cyan'), err=True)
    explicit = SLOT_FIXED = slot is not None
    if slot is None:
        held = None
        if sub not in HOSTLESS:
            from lib import test_host
            held = test_host.remembered(_owner())
        if held and held.get('host') == _host_name():
            slot = held['slot']
        else:
            slot = _default_slot(sub in LAUNCHING, fallback=sub not in HOLDER_ONLY)
    _use_slot(slot)
    if sub in HOLDER_ONLY:
        _require_holder(sub, explicit, force_slot)


def _require_holder(sub, explicit, force):
    """Refuse `sub` on a slot whose lock is not this session's (ACI-509): another session's client, an
    unlocked one, or a released one. `--slot N --force` overrides; --force without --slot does not."""
    lock = _read_lock()
    if lock and lock.get('owner') == _owner():
        return
    if sub == 'stop' and not _client_running():
        return   # nothing to kill
    if force and explicit:
        click.echo(click.style(f'slot {SLOT}: --force, acting on a slot this session does not hold', fg='yellow'),
                   err=True)
        return
    who = (f"held by session {lock.get('owner')} ({lock.get('purpose') or 'no purpose given'})" if lock
           else 'not held by anyone')
    raise click.ClickException(
        f"`zep client {sub}`: slot {SLOT} on {_host_name()} is {who}, not by this session - it would act on "
        f"someone else's client.\n  Drive your own (`zep client drive ...`), or pass `--slot N --force` if you "
        f"mean that slot. `zep client status` shows the holders.")


def _remember_host():
    from lib import test_host
    test_host.remember(_owner(), _host_name(), SLOT)


def _forget_host():
    from lib import test_host
    test_host.forget(_owner())


@client.command('setup')
@click.option('--realm', default='192.168.0.55', show_default=True, help='realmlist address')
def client_setup(realm):
    """Build or refresh the test client environment. Idempotent.

    One-time per machine. After that, exe ships and patch builds refresh the client
    themselves (refresh_if_present), and every start takes a fresh snapshot of the served patches.
    On a test host (F-241) the slot is assembled from its launcher install instead.
    """
    _setup(realm)


def _stock_files():
    """(root MPQs, enUS MPQs) a slot links: the STOCK library, or a test host's launcher Data/."""
    if FILES_SRC:
        data = FILES_SRC / 'Data'
        return ([f for f in sorted(data.glob('*.MPQ')) if not f.name.startswith('PATCH-')],
                sorted((data / 'enUS').glob('*.MPQ')))
    return sorted((STOCK / 'MPQ').glob('*.MPQ')), sorted((STOCK / 'MPQ/enUS').glob('*.MPQ'))


@hostcall
def _setup(realm):
    if not (WINE_DIR / 'bin/wine').exists():
        raise click.ClickException(f'Wine not found at {WINE_DIR} (Joplin: Retroport Toolchain)')

    if SYSTEM_X:
        if not (XROOT / 'bin/Xvfb').exists() or not (XROOT / 'bin/xdotool').exists():
            raise click.ClickException('XROOT=/usr but Xvfb/xdotool are not installed (apt: xvfb xdotool)')
    else:
        if not (XROOT / 'bin/Xvfb').exists() or not (XROOT / 'bin/xdotool').exists():
            click.echo('== fetching Xvfb/xdotool .debs')
            for deb in _fetch_debs():
                subprocess.run(['dpkg-deb', '-x', str(deb), str(XROOT.parent)], check=True)
        if _patch_xvfb():
            click.echo('patched Xvfb xkbcomp dir -> /tmp/xkb')

    click.echo(f'== assembling {CLIENT_DIR}')
    data = CLIENT_DIR / 'Data'
    (data / 'enUS').mkdir(parents=True, exist_ok=True)
    (CLIENT_DIR / 'WTF').mkdir(exist_ok=True)

    # Speech MPQs were left out when STOCK/MPQ was extracted; the client won't start without them.
    for n in [] if FILES_SRC else SPEECH_MPQS:
        dst = STOCK / 'MPQ/enUS' / f'{n}.MPQ'
        if not dst.exists():
            click.echo(f'   extracting {n}.MPQ from the client zip')
            with zipfile.ZipFile(STOCK / f'{CLIENT_ZIP_ROOT}.zip') as z, \
                    z.open(f'{CLIENT_ZIP_ROOT}/Data/enUS/{n}.MPQ') as a, open(dst, 'wb') as b:
                shutil.copyfileobj(a, b, 1 << 22)
    root_mpqs, enus_mpqs = _stock_files()
    if not root_mpqs or not enus_mpqs:
        raise click.ClickException(f'no stock MPQs found ({FILES_SRC or STOCK}) - a test host seeds them with '
                                   '`python3 -m lib.test_agent bootstrap`')
    for f in root_mpqs:
        _link(f, data)
    for f in enus_mpqs:
        _link(f, data / 'enUS')

    # Our patches (a snapshot) + the x64 exe (copied) = exactly what the launcher serves.
    refresh_files()
    if SLOT:
        # Loose test addons (ZepMapTest) are shared with slot 0; the Wine prefix is cloned so the
        # slot starts with the same registry/fonts instead of a fresh wineboot.
        iface = CLIENT_DIR / 'Interface'
        if not iface.exists() and (BASE_DIR / 'Interface').exists():
            iface.symlink_to(BASE_DIR / 'Interface')
        if not WINEPREFIX.exists() and BASE_PREFIX.exists():
            click.echo(f'   cloning {BASE_PREFIX} -> {WINEPREFIX}')
            shutil.copytree(BASE_PREFIX, WINEPREFIX, symlinks=True)

    (data / 'enUS/realmlist.wtf').write_text(f'set realmlist {realm}\n')
    cfg = CLIENT_DIR / 'WTF/Config.wtf'
    if not cfg.exists():
        cfg.write_text('\n'.join(f'SET {k} "{v}"' for k, v in [
            ('gxWindow', 1), ('gxMaximize', 0), ('gxResolution', f'{RES_W}x{RES_H}'), ('readTOS', 1),
            ('readEULA', 1), ('readTerminationWithoutNotice', 1), ('locale', 'enUS'),
            ('checkAddonVersion', 0), ('movie', 0), ('Sound_EnableAllSound', 0), ('hwDetect', 0),
            ('accounttype', 'LK'), ('realmList', realm)]) + '\n')

    if not ACCOUNT_FILE.exists():
        click.echo('NOTE: no test account yet - run: zep client account')
    click.echo(click.style('== done. next: zep client start --wait', fg='green'))


@client.command('refresh')
def client_refresh():
    """Re-sync the exe copies and the patch snapshot from nginx (setup without the downloads).

    The patches of a locked or running slot stay as they are; its next start takes a new snapshot.

    Builds call this automatically; run it by hand after copying files into nginx another way.
    """
    _require_setup()
    n = refresh_files()
    click.echo(f'{n} file(s) updated' if n else 'already current')


@client.command('account')
@click.argument('username', default='ZEPTEST')
@click.option('--gm', 'gmlevel', type=int, default=0, help='also grant this GM level (3 = like account "1")')
def client_account(username, gmlevel):
    """Create a test account and store its credentials in the client dir.

    Every test account gets RBAC 9 (cannot earn Realm First! achievements, ACI-507), so a test
    character never takes a realm first from a real player - GM or not.
    ZEPTEST (the default, account.txt) is non-GM on purpose: GMs in `.gm on` see every phase,
    which masks wrong-phase bugs. Extra accounts - e.g. `ZEPTESTGM --gm 3` for .go/.gm/.tele
    staging - go to accounts/<NAME>.txt. Passwords are random, 0600, untracked.
    """
    from commands.account import create_account
    username = username.upper()
    path = _account_file(username)
    if path.exists():
        raise click.ClickException(f'{path} already exists - the harness already has {username}')
    password = secrets.token_hex(6).upper()
    account_id = create_account(username, password)
    if gmlevel:
        _sql(f"DELETE FROM account_access WHERE id = {int(account_id)}; "
             f"INSERT INTO account_access (id, gmlevel, RealmID, comment) "
             f"VALUES ({int(account_id)}, {gmlevel}, -1, 'F-219 test client GM account')", 'acore_auth')
    _grant_test_flags([int(account_id)])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'{username}\n{password}\n')
    path.chmod(0o600)
    gm = f', GM level {gmlevel}' if gmlevel else ''
    click.echo(click.style(f'created {username} (id {account_id}{gm}); credentials in {path}', fg='green'))



# RBAC 9 = "Cannot earn realm first achievements". The core (ACI-507) skips a realm-first grant
# entirely for accounts holding it; GM roles 1-3 carry it via role 194, test accounts get it here.
TEST_ACCOUNT_RBAC = (9,)


def _grant_test_flags(account_ids):
    from lib import test_accounts
    test_accounts.grant(account_ids)


@client.command('test-flags')
def client_test_flags():
    """Grant the test-account RBAC flags to every harness account and every ZEP* account (back-fill).

    Covers account.txt and accounts/*.txt. The flag is RBAC 9: the account can never earn a Realm
    First! achievement (core change ACI-507), so `.achievement checkall` on a lvl-80 test char does
    not take one from a player. New accounts made by `zep client account` get it automatically.
    """
    names = set()
    if ACCOUNT_FILE.exists():
        names.add(ACCOUNT_FILE.read_text().split()[0].upper())
    names |= {p.stem.upper() for p in ACCOUNTS_DIR.glob('*.txt')}
    quoted = ','.join("'" + n.replace("'", "") + "'" for n in sorted(names))
    rows = _sql(f"SELECT id, username FROM account WHERE username IN ({quoted})", 'acore_auth')
    _grant_test_flags([r['id'] for r in rows])
    from lib import test_accounts
    fixed = test_accounts.ensure()  # every ZEP* account too (fleet, ad-hoc, .account create)
    if fixed:
        click.echo(f"RBAC {','.join(map(str, TEST_ACCOUNT_RBAC))} granted to ZEP* accounts without it: "
                   + ', '.join(sorted(fixed)))
    missing = names - {r['username'].upper() for r in rows}
    click.echo(f"RBAC {','.join(map(str, TEST_ACCOUNT_RBAC))} granted to {len(rows)} test account(s)"
               + (f"; no auth account for: {', '.join(sorted(missing))}" if missing else ''))

# -- accounts, characters, lock -------------------------------------------------------------------

def _account_file(username=None):
    """account.txt holds the default account (ZEPTEST); any other lives in accounts/<NAME>.txt."""
    if not username:
        return ACCOUNT_FILE
    username = username.upper()
    if ACCOUNT_FILE.exists() and ACCOUNT_FILE.read_text().split()[0] == username:
        return ACCOUNT_FILE
    return ACCOUNTS_DIR / f'{username}.txt'


def _creds(username=None):
    path = _account_file(username)
    if not path.exists():
        raise click.ClickException(f'no stored credentials for {username or "the default account"} '
                                   f'- run: zep client account {username or ""}')
    return path.read_text().split()[:2]


def _sql(query, db):
    """Rows as dicts from a tab-separated mysql result."""
    from commands.sql import run_mysql_query_as_root
    ok, out = run_mysql_query_as_root(query, db)
    if not ok:
        raise click.ClickException(f'database error: {out}')
    lines = [l for l in (out or '').strip().split('\n') if l]
    if len(lines) < 2:
        return []
    head = lines[0].split('\t')
    return [dict(zip(head, l.split('\t'))) for l in lines[1:]]


def _chars(username):
    """The account's characters in character-select order (CHAR_SEL_ENUM: COALESCE(order, guid))."""
    acc = _sql(f"SELECT id FROM account WHERE username = '{username.upper()}'", 'acore_auth')
    if not acc:
        raise click.ClickException(f'account {username} not found')
    return _sql(f"SELECT guid, name, race, class, level, map, zone, online FROM characters "
                f"WHERE account = {int(acc[0]['id'])} ORDER BY COALESCE(`order`, guid)", 'acore_characters')


@hostcall
def _set_cfg(key, value):
    cfg = CLIENT_DIR / 'WTF/Config.wtf'
    lines = [l for l in cfg.read_text().splitlines() if not l.startswith(f'SET {key} ')]
    cfg.write_text('\n'.join(lines + [f'SET {key} "{value}"']) + '\n')


# Addons switched off for test logins (`--keep-addons` leaves them alone). The Details! damage
# meter and its plugins open a window over the middle of the screen on every login and obscure
# the evidence screenshots (I-378).
TEST_DISABLED_ADDONS = ['Details', 'Details_3DModelsPaths', 'Details_ChartViewer', 'Details_DataStorage',
                        'Details_DeathGraphs', 'Details_EncounterDetails', 'Details_SunderCount',
                        'Details_TimeLine', 'Details_TinyThreat']


@hostcall
def _cfg_value(key):
    cfg = CLIENT_DIR / 'WTF/Config.wtf'
    for line in cfg.read_text().splitlines() if cfg.exists() else []:
        if line.startswith(f'SET {key} '):
            return line.split(' ', 2)[2].strip().strip('"')
    return None


@hostcall
def _disable_test_addons(username, char):
    """Mark TEST_DISABLED_ADDONS disabled in the account's and the character's AddOns.txt.

    3.3.5 keeps addon on/off per character (WTF/Account/<ACC>/<realm>/<char>/AddOns.txt); the
    account-level file covers character select. Other entries are kept as they are."""
    acc_dir = CLIENT_DIR / 'WTF/Account' / username.upper()
    files = [acc_dir / 'AddOns.txt']
    realm = _cfg_value('realmName')
    if realm:
        files.append(acc_dir / realm / char / 'AddOns.txt')
    for f in files:
        f.parent.mkdir(parents=True, exist_ok=True)
        lines = f.read_text().splitlines() if f.exists() else []
        kept = [l for l in lines if l.split(':', 1)[0].strip() not in TEST_DISABLED_ADDONS]
        f.write_text('\n'.join(kept + [f'{a}: disabled' for a in TEST_DISABLED_ADDONS]) + '\n')


def _select_char(username, char, keep_addons=False):
    """Preselect `char` (default: the first) at character select. The client reads
    lastCharacterIndex from Config.wtf at launch; a killed client never writes it back."""
    username = username or _creds()[0]
    chars = _chars(username)
    if not chars:
        raise click.ClickException(f'{username} has no characters - zep world char test-setup NAME -a {username} ...')
    names = [c['name'].lower() for c in chars]
    if char and char.lower() not in names:
        raise click.ClickException(f'{char} is not on {username}: {", ".join(c["name"] for c in chars)}')
    index = names.index(char.lower()) if char else 0
    _set_cfg('lastCharacterIndex', index)
    _set_cfg('accountName', username.upper())
    # Without realmName a slot opens the realm list after login and drive's Enter hits Cancel (I-474, 2026-11-08).
    if not _cfg_value('realmName'):
        realms = _sql('SELECT name FROM realmlist ORDER BY id LIMIT 1', 'acore_auth')
        if realms:
            _set_cfg('realmName', realms[0]['name'])
    if not keep_addons:
        _disable_test_addons(username, chars[index]['name'])
    return chars[index]['name']


def _owner():
    return os.getenv('CLAUDE_CODE_SESSION_ID') or f'{os.getenv("USER", "user")}@pid{os.getppid()}'


@hostcall
def _client_running():
    return _client_running_in(str(WINEPREFIX))


def _client_pid_in(prefix):
    """The pid of a live (non-zombie) client exe in this Wine prefix, found via /proc - never pkill (it
    matches the calling shell). None when there is none."""
    want = f'WINEPREFIX={prefix}'.encode()
    found = None
    for p in Path('/proc').iterdir():
        if not p.name.isdigit():
            continue
        try:
            argv = (p / 'cmdline').read_bytes().split(b'\0')
            if EXE_NAME.encode() in b' '.join(argv) and \
                    (p / 'stat').read_text().rsplit(')', 1)[1].split()[0] != 'Z' and \
                    want in (p / 'environ').read_bytes().split(b'\0'):
                if argv[0].replace(b'\\', b'/').rsplit(b'/', 1)[-1] == EXE_NAME.encode():
                    return int(p.name)   # the client itself, not its `timeout ... wine` wrappers
                found = found or int(p.name)
        except OSError:
            continue
    return found


def _client_running_in(prefix):
    return _client_pid_in(prefix) is not None


# Vulkan/GL driver libraries: whichever the client has mapped is the GPU it renders on.
_GPU_LIBS = ('libvulkan_', 'libGLX_nvidia', 'libnvidia-glcore', 'libgallium')


def _renderer_now():
    """What the running client renders on: the adapter line of this run's Logs/Vulkan.log, else D3D9 (wined3d GL:
    llvmpipe on Xvfb = a CPU render)."""
    vk, run = CLIENT_DIR / 'Logs/Vulkan.log', CLIENT_DIR / 'wine.log'
    try:
        # The run log is named for its start (wine-YYYYmmdd-HHMMSS.log); its mtime moves with every write.
        started = time.mktime(time.strptime(run.resolve().name[5:20], '%Y%m%d-%H%M%S')) if run.exists() else 0
        if vk.exists() and vk.stat().st_mtime >= started - 5:
            chose = [l for l in vk.read_text(errors='replace').splitlines() if 'chose adapter' in l]
            if chose:
                return 'Vulkan, ' + chose[-1].split('chose adapter', 1)[1].split(':', 1)[0].strip()
    except OSError:
        pass
    return 'D3D9 (no Vulkan.log this run): wined3d on OpenGL - llvmpipe/CPU under Xvfb'


def _gpu_driver_libs():
    """GPU driver libraries mapped into this slot's running client (proof of the device in use)."""
    pid = _client_pid_in(WINEPREFIX)
    if pid is None:
        return []
    try:
        maps = Path(f'/proc/{pid}/maps').read_text()
    except OSError:
        return []
    names = {line.rsplit('/', 1)[-1] for line in maps.splitlines() if '/' in line}
    return sorted(n for n in names if n.startswith(_GPU_LIBS))


def _read_lock_at(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def _write_lock_at(path, data):
    tmp = path.with_name(f'{path.name}.{os.getpid()}.tmp')
    tmp.write_text(json.dumps(data))
    tmp.replace(path)   # whole or not at all: a reader never sees an empty lock


# A start needs up to a minute or two between taking the lock and its client process (stopping the old client,
# staging, the test host's launcher sync). Until then the fresh lock alone says the slot is taken (ACT-241).
START_GRACE = 180


def _lock_age(path):
    try:
        return time.time() - path.stat().st_mtime
    except OSError:
        return None


def _slot_busy(n):
    """Slot n of this machine has a live client, or a lock written so recently that its client may be starting."""
    d, prefix, _ = _slot_paths(n)
    age = _lock_age(d / 'client.lock')
    return (age is not None and age < START_GRACE) or _client_running_in(str(prefix))


@contextlib.contextmanager
def _claims():
    """One claim at a time on this machine."""
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    with open(BASE_DIR / 'slots.lock', 'a') as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield


@hostcall
def _claim_slot(owner, purpose, only=None, force=False):
    """Pick a slot and put this session's lock on it in one step, so two starts at the same moment never share one
    (they used to, and both wrote its WTF/Config.wtf: a black 1x1 window, ACT-241).

    only=N: that slot or nothing. Else the slot this session holds, else the first free set-up one. force takes a
    busy slot too (only, else 0). Returns {'slot': N or None, 'prev': the lock that was there, 'prev_mtime'}.
    The claim keeps the old lock's account and staged record: _take_lock still has to clean those up."""
    with _claims():
        slots = [only] if only is not None else list(range(MAX_SLOTS))
        locks = {n: _read_lock_at(_slot_paths(n)[0] / 'client.lock') for n in slots}
        pick = next((n for n in slots if (locks[n] or {}).get('owner') == owner), None)
        if pick is None:
            pick = next((n for n in slots if (only is not None or not n or _slot_set_up(n)) and not _slot_busy(n)), None)
        if pick is None and force:
            pick = slots[0]
        if pick is None:
            return {'slot': None}
        path = _slot_paths(pick)[0] / 'client.lock'
        prev, age = locks[pick], _lock_age(path)
        if not path.parent.is_dir():
            raise click.ClickException(f'slot {pick} is not set up - run: zep client --slot {pick} setup')
        _write_lock_at(path, {**(prev or {}), 'owner': owner, 'purpose': purpose,
                              'since': time.strftime('%Y-%m-%d %H:%M:%S')})
        return {'slot': pick, 'prev': prev, 'prev_mtime': None if age is None else time.time() - age}


@hostcall
def _unclaim_slot(owner, prev, prev_mtime):
    """Undo _claim_slot on the current slot after a start that was refused: the old lock back, at its old age."""
    with _claims():
        if (_read_lock_at(LOCK_FILE) or {}).get('owner') != owner:
            return   # taken over with --force meanwhile
        if prev is None:
            LOCK_FILE.unlink(missing_ok=True)
            return
        _write_lock_at(LOCK_FILE, prev)
        if prev_mtime:
            os.utime(LOCK_FILE, (prev_mtime, prev_mtime))


@hostcall
def _read_lock():
    return _read_lock_at(LOCK_FILE)


@hostcall
def _write_lock(data):
    _write_lock_at(LOCK_FILE, data)


@hostcall
def _drop_lock():
    LOCK_FILE.unlink(missing_ok=True)


@hostcall
def _slot_state(n):
    """(lock, running) for slot n without switching to it."""
    d, prefix, _ = _slot_paths(n)
    return _read_lock_at(d / 'client.lock'), _client_running_in(str(prefix))


@hostcall
def _slot_set_up(n):
    return (_slot_paths(n)[0] / EXE_NAME).exists()


@hostcall
def _slot_count():
    return MAX_SLOTS


@hostcall
def _slots_overview():
    """[{n, set_up, running, lock}] for every slot on this host (the agent's /health)."""
    out = []
    for n in range(MAX_SLOTS):
        lock, running = _slot_state(n)
        out.append({'n': n, 'set_up': (_slot_paths(n)[0] / EXE_NAME).exists(), 'running': running, 'lock': lock,
                    'busy': _slot_busy(n)})
    return out


def _default_slot(launching, fallback=False):
    """The slot this session holds; else, when launching, the first slot nobody is using; else slot 0 when
    `fallback` (setup/status/release...). Input/screen commands pass fallback=False and get an error instead
    of slot 0, which may be another session's client (ACI-509). When launching this is only the slot to look at
    first: _take_lock claims one atomically (_claim_slot)."""
    states = [_slot_state(n) for n in range(MAX_SLOTS)]
    for n, (lock, running) in enumerate(states):
        if lock and lock.get('owner') == _owner():
            return n
    if launching:
        for n, (lock, running) in enumerate(states):
            if n and not _slot_set_up(n):
                continue   # slot never set up: zep client --slot N setup
            if not running:
                return n
        return 0
    if fallback:
        return 0
    raise click.ClickException('this session holds no client slot - `zep client drive ...` first, or '
                               '`zep client --slot N --force ...` to act on a slot you do not hold')


STAGE_SERVE_DIR = 'DEV/TOOLS/staged'   # test files for a test host's slot: served by nginx, fetched by the host


def _stage(exe=None, overlays=(), cvars=(), null_audio=False):
    """Copy a test exe and overlay MPQs into this slot and set CVar lines; returns the lock's 'staged' record.
    Call only with the lock held (drive does it after _take_lock and _stop). On a test host (F-241) the files
    are put on nginx under DEV/TOOLS/staged/<host>-slot<N>/ and the host fetches them over its patch URL."""
    for ov in overlays:
        name = Path(ov).name
        if not name.upper().startswith('PATCH-ZZ-') or not name.upper().endswith('.MPQ'):
            raise click.ClickException(f'{name}: an overlay must be named PATCH-ZZ-<ID>.MPQ (it sorts above every letter)')
    files = ([exe] if exe else []) + list(overlays)
    if HOST is not None and files:
        d = NGINX / STAGE_SERVE_DIR / f'{_host_name()}-slot{SLOT}'
        d.mkdir(parents=True, exist_ok=True)
        for f in files:
            shutil.copy2(f, d / Path(f).name)
        files = [f'{STAGE_SERVE_DIR}/{d.name}/{Path(f).name}' for f in files]
    return _stage_files(files[0] if exe else None, files[1:] if exe else files, list(cvars), HOST is not None,
                        null_audio)


@hostcall
def _stage_files(exe, overlays, cvars, served, null_audio=False):
    """_stage on the machine that runs the client: exe/overlays are local paths, or (served) paths under the
    test host's patch URL."""
    if served:
        from lib.test_agent import PATCH_URL, _get

    def put(src, dst):
        if dst.is_symlink():
            dst.unlink()
        if served:
            _get(PATCH_URL + src, dst)
        else:
            shutil.copy2(src, dst)

    staged = {'exe': False, 'overlays': [], 'cvars': []}
    if exe:
        put(exe, CLIENT_DIR / EXE_NAME)
        staged['exe'] = True
    for ov in overlays:
        name = Path(ov).name
        put(ov, CLIENT_DIR / 'Data' / name)
        staged['overlays'].append(name)
    for kv in cvars:
        key, _, value = kv.partition('=')
        if not key or not _:
            raise click.ClickException(f'--cvar {kv}: use NAME=VALUE')
        _set_cfg(key, value)
        staged['cvars'].append(key)
    if null_audio:
        (CLIENT_DIR / NULL_AUDIO_CONF).write_text('pcm.!default { type null }\n')
        staged['null_audio'] = True
    return staged


def _unstage(lock):
    """Undo a lock's staged test files: overlays deleted, CVar lines removed, live exe restored (and, for a
    test host, the served copies removed from nginx)."""
    if not (lock or {}).get('staged'):
        return
    _unstage_files(lock)
    if HOST is not None:
        shutil.rmtree(NGINX / STAGE_SERVE_DIR / f'{_host_name()}-slot{SLOT}', ignore_errors=True)


@hostcall
def _unstage_files(lock):
    staged = (lock or {}).get('staged')
    if not staged:
        return
    for name in staged.get('overlays', []):
        f = CLIENT_DIR / 'Data' / name
        if f.exists() and not f.is_symlink():
            f.unlink()
    cfg = CLIENT_DIR / 'WTF/Config.wtf'
    if staged.get('cvars') and cfg.exists():
        keys = tuple(f'SET {k} ' for k in staged['cvars'])
        lines = [l for l in cfg.read_text().splitlines() if not l.startswith(keys)]
        cfg.write_text('\n'.join(lines) + '\n')
    if staged.get('null_audio'):
        (CLIENT_DIR / NULL_AUDIO_CONF).unlink(missing_ok=True)
    if staged.get('exe'):
        refresh_files(force_exe=True)


def _slot_refused(lock):
    """Why this session may not start in the current slot."""
    if not lock:
        return ('a client is running with no lock (started outside `zep client`?) - '
                'find out whose it is first; --force takes it over')
    return (f"test client slot {SLOT} is in use by session {lock.get('owner')} since {lock.get('since')} "
            f"({lock.get('purpose') or 'no purpose given'}).\n"
            f"  Wait for it, or ask that session to release it (ListAgents -> SendMessage).\n"
            f"  `zep client status` shows the holder; --force takes it over (kills their run).")


def _claim(purpose, force):
    """_claim_slot for this command: --slot N or any slot; points the module at the slot it got."""
    try:
        got = _claim_slot(_owner(), purpose, SLOT if SLOT_FIXED else None, force)
    except click.ClickException as e:
        if HOST is None or 'unknown host call' not in e.message:
            raise
        # The host's agent predates _claim_slot: the old, not atomic check until its /update.
        lock = _read_lock()
        if (lock or {}).get('owner') != _owner() and _client_running() and not force:
            raise click.ClickException(_slot_refused(lock))
        return {'slot': SLOT, 'prev': lock, 'old_agent': True}
    if got['slot'] is None:
        if SLOT_FIXED:
            raise click.ClickException(_slot_refused(_read_lock()))
        raise click.ClickException(f'every client slot on {_host_name()} is in use or starting - '
                                   f'`zep client status` shows the holders')
    if got['slot'] != SLOT:
        _use_slot(got['slot'])
    return got


def _take_lock(purpose, force, account=None):
    """Take a slot for this session: another session's live or starting client is refused (--force takes it
    over), a lock whose client is gone is stale and simply taken over."""
    got = _claim(purpose, force)
    try:
        _check_and_lock(got['prev'], purpose, force, account)
    except BaseException:
        if not got.get('old_agent'):
            _unclaim_slot(_owner(), got['prev'], got.get('prev_mtime'))
        raise


def _check_and_lock(lock, purpose, force, account):
    """The rest of _take_lock on the claimed slot; `lock` is the lock that was there before the claim."""
    # One login per account: a second login KICKS the first client (verified 2026-10-04). Trust
    # the server's account.online, not just lock files - a lock may predate the account field.
    account = (account or _creds()[0]).upper()
    mine = lock and lock.get('owner') == _owner() and lock.get('account') == account and _client_running()
    online = not mine and not force and _account_online(account)[0]
    if online and any(o and o.get('account') == account and not r
                      for o, r in (_slot_state(n) for n in range(MAX_SLOTS))):
        # A test client that was killed or crashed: the server keeps its session ~1 min (ACI-509).
        click.echo(f'{account} is still online from a client that has ended - waiting for the server to drop it',
                   err=True)
        online = not _wait_offline(account, LINKDEAD_WAIT)
    if online:
        holders = [f"slot {n} ({o.get('owner')}: {o.get('purpose') or 'no purpose'})"
                   for n in range(MAX_SLOTS) for o, r in [_slot_state(n)] if o and r and n != SLOT]
        raise click.ClickException(f"{account} is already logged in ({', '.join(holders) or 'not by a test client - a player?'}) "
                                   f"- logging in again would kick it. Use another account "
                                   f"(zep client account ZEPTESTGM2 --gm 3) or --force")
    if lock and lock.get('staged'):
        _unstage(lock)   # a stale lock's test exe/overlays/CVars must not leak into this run
    _write_lock({'owner': _owner(), 'purpose': purpose, 'account': account,
                 'since': time.strftime('%Y-%m-%d %H:%M:%S')})
    _remember_host()


LOGOUT_WAIT = 30     # /logout: at once for a GM or in a rest area, else the server's 20 s countdown
LINKDEAD_WAIT = 90   # a killed client's session stays in the world for about a minute


def _account_online(account):
    """(account online, a character online) as the server has it. Account = session open, character select included."""
    a = _sql(f"SELECT id, online FROM account WHERE username = '{account.upper()}'", 'acore_auth')
    if not a:
        return False, False
    c = _sql(f"SELECT name FROM characters WHERE account = {int(a[0]['id'])} AND online <> 0", 'acore_characters')
    return a[0]['online'] != '0', bool(c)


def _wait_offline(account, timeout, character=False):
    """True once the server reports the account (character=True: its character) offline, False after timeout s."""
    end = time.time() + timeout
    while _account_online(account)[1 if character else 0]:
        if time.time() >= end:
            return False
        time.sleep(1)
    return True


def _logout_and_stop(lock, now=False):
    """End this slot's client without leaving its character in the world (ACI-509): /logout, wait for the
    character to go offline, kill the client, wait for the account. A character that can't log out (combat,
    hidden chat box, hung client) is killed off instead and the wait covers its link-dead minute.
    now=True kills at once and waits for nothing."""
    account = (lock or {}).get('account')
    if now or not account:
        _stop()
        return
    try:
        if _client_running() and _account_online(account)[1]:   # never at login/character select: Return would enter the world
            chat('/logout')
            if not _wait_offline(account, LOGOUT_WAIT, character=True):
                click.echo(f'{account}: /logout did not work (combat, hidden chat box?) - killing the client and '
                           f'waiting for the server to drop it', err=True)
    except click.ClickException as e:
        click.echo(f'{account}: no clean logout ({e.message}) - killing the client', err=True)
    _stop()
    try:
        if not _wait_offline(account, LINKDEAD_WAIT):
            click.echo(click.style(f'{account} is still online {LINKDEAD_WAIT} s after its client was killed - '
                                   f'is it logged in elsewhere (a bot)?', fg='yellow'), err=True)
    except click.ClickException as e:
        click.echo(f'{account}: could not check that it is offline ({e.message})', err=True)


def _release_lock(force=False):
    lock = _read_lock()
    if lock and (force or lock.get('owner') == _owner()):
        _logout_and_stop(lock)   # also after a crash or `stop --now`: waits out the link-dead minute
        if lock.get('staged'):
            _unstage(lock)
        _drop_lock()
        _forget_host()
        return True
    return False


@client.command('chars')
@click.option('--account', '-a', 'username', default=None, help='account USERNAME (default: ZEPTEST)')
def client_chars(username):
    """List an account's characters in character-select order (the index --char selects)."""
    username = username or _creds()[0]
    for i, c in enumerate(_chars(username)):
        click.echo(f"{i}  {c['name']:<14} guid {c['guid']:<6} lvl {c['level']:<3} race {c['race']:<3} "
                   f"class {c['class']:<3} map {c['map']:<4} zone {c['zone']:<5}"
                   f"{'  ONLINE' if c['online'] == '1' else ''}")


@client.command('release')
@click.option('--force', is_flag=True, help="release another session's lock (ends its client too)")
def client_release(force):
    """Hand the client back: log the character out, stop the client, drop this session's lock.

    Returns once the server reports the account offline, so the next `drive` on it is not refused
    (ACI-509): seconds for a GM, ~25 s for a player, up to ~2 min if /logout is refused (combat).
    """
    click.echo('released' if _release_lock(force) else 'no lock held by this session')


KEEP_LOGS = 20
LOG_DIR = CLIENT_DIR / 'Logs/wine'


def _new_run_log():
    """Per-run Wine log (Logs/wine/wine-<time>.log); wine.log -> newest. Keeps the last KEEP_LOGS so
    a crash's log survives the next run. Crash reports go to Errors/ with the same timestamps."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    path = LOG_DIR / time.strftime('wine-%Y%m%d-%H%M%S.log')
    latest = CLIENT_DIR / 'wine.log'
    if latest.is_symlink() or latest.exists():
        latest.unlink()
    latest.symlink_to(path)
    for old in sorted(LOG_DIR.glob('wine-*.log'))[:-KEEP_LOGS]:
        old.unlink()
    return path


def _latest_crash():
    crashes = sorted((CLIENT_DIR / 'Errors').glob('* Crash.txt'), key=lambda p: p.stat().st_mtime)
    return crashes[-1] if crashes else None


@hostcall
def _start(timeout, opengl, wait, fps_cap=None):
    _require_setup()
    _snapshot_patches(starting=True)   # callers hold the slot's lock and have stopped its client
    _xvfb_up()
    # The x64 client drops gxResolution from Config.wtf when it saves; without it the window opens at its 1024x768
    # default and no longer matches SCREEN (F-200 test, 2026-10-19).
    _set_cfg('gxResolution', f'{RES_W}x{RES_H}')
    # 2026-11-08 (user): frames past what the tests need only cost CPU and GPU; a cap lets 3 slots share the iGPU.
    if D3DCOMPILER.exists() and not (CLIENT_DIR / 'D3Dcompiler_47.dll').exists():
        shutil.copy2(D3DCOMPILER, CLIENT_DIR / 'D3Dcompiler_47.dll')
    # No DXVK here: the x64 client renders Vulkan itself (winevulkan), so the cap is its own maxFPS CVar.
    # --fps-cap N wins over ZEP_CLIENT_MAXFPS; 0 = unlimited (ZepCVarRanges: maxFPS 0 = no cap) for perf tests.
    fps = str(fps_cap) if fps_cap is not None else os.getenv('ZEP_CLIENT_MAXFPS', '20')
    _set_cfg('maxFPS', fps)
    _set_cfg('maxFPSBk', fps)
    # The client's own default renderer is D3D9 (GxDefaultApi); Vulkan is the gxApi CVar. A slot whose Config.wtf
    # never got it runs D3D9 through wined3d, i.e. OpenGL, i.e. llvmpipe on Xvfb (no DRI3): a CPU render that still
    # looks right (F-241, 2026-12-06: every Starscream run until then). ZEP_CLIENT_API=d3d9 for a D3D9 test.
    _set_cfg('gxApi', os.getenv('ZEP_CLIENT_API', 'vulkan'))
    log_path = _new_run_log()
    log = open(log_path, 'w')
    cmd = ['timeout', str(timeout)] + _gpu_wrap() + [str(WINE_DIR / 'bin/wine'), EXE_NAME] + (['-opengl'] if opengl else [])
    subprocess.Popen(cmd, cwd=CLIENT_DIR, env=_wine_env(), stdout=log, stderr=log,
                     start_new_session=True)
    if wait and not _wait_window(wait):
        raise click.ClickException(f'no client window after {wait}s - see {log_path}')
    return str(log_path)


@hostcall
def _stop():
    subprocess.run([str(WINE_DIR / 'bin/wineserver'), '-k'], env=_wine_env(), capture_output=True)


@client.command('start')
@click.option('--timeout', default=3600, show_default=True, help='kill the client after N seconds')
@click.option('--opengl', is_flag=True, help='client OpenGL mode instead of D3D9 (bypasses wined3d)')
@click.option('--no-wxl', is_flag=True, hidden=True, help='obsolete: the x64 client has no WarcraftXL')
@click.option('--wait', default=0, help='block until the client window exists (max N seconds)')
@click.option('--account', '-a', 'username', default=None, help='account the login screen is set up for')
@click.option('--char', default=None, help='character to preselect (default: the first; see `zep client chars`)')
@click.option('--purpose', default='', help='shown to other sessions while you hold the client')
@click.option('--force', is_flag=True, help="take the client over from another session's live run")
@click.option('--keep-addons', is_flag=True, help='leave TEST_DISABLED_ADDONS (Details! meter) enabled')
@click.option('--fps-cap', type=int, default=None,
              help='frame cap (default ZEP_CLIENT_MAXFPS, else 20); 0 = uncapped, for performance tests')
def client_start(timeout, opengl, no_wxl, wait, username, char, purpose, force, keep_addons, fps_cap):
    """Launch the client in the background on the virtual display."""
    _take_lock(purpose, force, username)
    _stop()
    picked = _select_char(username, char, keep_addons)
    log_path = _start(timeout, opengl, wait, fps_cap)
    click.echo(f'slot {SLOT}: client started on {DISPLAY}, {picked} preselected (log: {log_path})')


@client.command('stop')
@click.option('--now', is_flag=True, help='kill at once, no logout (the character stays in the world ~1 min)')
def client_stop(now):
    """Log the character out and stop the client (wineserver -k); this session keeps the slot's lock.

    Don't use `pkill -f WowClient64.exe` from a shell: it matches and kills the calling shell.
    """
    _logout_and_stop(_read_lock(), now)
    click.echo('client stopped')


@client.command('status')
def client_status():
    """Show whether the display and the client window are up (on the client's host)."""
    click.echo(f'== host {_host_name()}')
    for line in _status_report(_owner()):
        click.echo(line)
    accounts = [ACCOUNT_FILE.read_text().split()[0]] if ACCOUNT_FILE.exists() else []
    accounts += sorted(p.stem for p in ACCOUNTS_DIR.glob('*.txt'))
    click.echo(f'test accounts: {", ".join(accounts) or "none"}')


@hostcall
def _status_report(owner):
    lines = []
    for n in range(MAX_SLOTS):
        lock, running = _slot_state(n)
        set_up = (_slot_paths(n)[0] / EXE_NAME).exists()
        who = f"{lock.get('owner')}{' (this session)' if lock.get('owner') == owner else ''}, " \
              f"{lock.get('account', '?')}: {lock.get('purpose') or 'no purpose'}" if lock else 'unlocked'
        lines.append(f"slot {n}: {'not set up' if not set_up else ('RUNNING' if running else 'idle')} - {who}")
    lines.append(f'-- slot {SLOT} --')
    up = _display_up()
    lines.append(f'display {DISPLAY}: {"up" if up else "down"}')
    geom = _window_geom() if up else None
    lines.append(f'client window: {"%d,%d %dx%d" % tuple(geom) if geom else "none"}')
    lock = _read_lock()
    running = _client_running()
    if lock:
        mine = ' (this session)' if lock.get('owner') == owner else ''
        state = '' if running else ' - STALE, no client running'
        lines.append(f"held by: {lock.get('owner')}{mine} since {lock.get('since')} "
                     f"({lock.get('purpose') or 'no purpose given'}){state}")
    else:
        lines.append(f'held by: nobody{" (but a client is running unlocked)" if running else ""}')
    if running:
        lines.append(f"renderer: {_renderer_now()}  maxFPS {_cfg_value('maxFPS')}  gxApi {_cfg_value('gxApi')}")
        lines.append(f"gpu libs mapped: {', '.join(_gpu_driver_libs()) or 'none'}")
    if not FILES_SRC:
        from lib import patch_snapshot
        old = patch_snapshot.behind(NGINX, CLIENT_DIR)
        lines.append('patches: ' + ('no snapshot yet (the next start takes one)' if old is None else
                                    'snapshot = live' if not old else
                                    f"snapshot differs from live in {', '.join(old)} (the next start takes the new ones)"))
    latest = CLIENT_DIR / 'wine.log'
    lines.append(f'latest wine log: {os.readlink(latest) if latest.is_symlink() else "none"}')
    crash = _latest_crash()
    if crash:
        when = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(crash.stat().st_mtime))
        lines.append(f'latest crash: {crash} ({when}) - client crashes go to the I-381 session')
    return lines


@client.command('log')
@click.option('--crash', is_flag=True, help='the latest crash report instead of the latest Wine log')
@click.option('--lines', '-n', default=80, show_default=True, help='last N lines (0 = all)')
@click.option('--out', type=click.Path(dir_okay=False), default=None, help='save the whole file here')
@click.option('--file', 'logfile', default=None,
              help="a client log in the slot's Logs/ instead, e.g. SESound.log (sound engine: init, file fallbacks)")
def client_log(crash, lines, out, logfile):
    """Print (or save) this slot's latest Wine log or crash report - works for a test host's slot too."""
    name, text = _read_slot_log(crash, logfile)
    if not name:
        raise click.ClickException(f'no {logfile}' if logfile else 'no crash report' if crash else 'no Wine log yet')
    if out:
        Path(out).write_text(text)
        click.echo(f'{name} -> {out}')
        return
    click.echo(f'== {_host_name()} slot {SLOT}: {name}')
    click.echo('\n'.join(text.splitlines()[-lines:] if lines else text.splitlines()))


@hostcall
def _read_slot_log(crash, logfile=None):
    if logfile and (Path(logfile).name != logfile or logfile.startswith('.')):
        raise click.ClickException(f'--file {logfile}: a file name in Logs/, no path')
    path = (CLIENT_DIR / 'Logs' / logfile) if logfile else _latest_crash() if crash else (CLIENT_DIR / 'wine.log')
    if not path or not path.exists():
        return None, ''
    return str(path.resolve()), path.read_text(errors='replace')


def _shot(out, full=False):
    geom = None if full else _window_geom()
    grab(out, geom)
    return geom


@client.command('shot')
@click.argument('out', type=click.Path(dir_okay=False))
@click.option('--full', is_flag=True, help='whole virtual screen instead of the client window')
def client_shot(out, full):
    """Screenshot the client window to a PNG (XGetImage - never xwd, see I-380)."""
    _shot(out, full)
    click.echo(out)


@hostcall
def chat(*lines, pause=1.5):
    """Type each line into the in-game chat box (Return, line, Return): slash commands, GM dot commands,
    /run Lua. The client must be in world on this slot."""
    w = _xtool('xdotool', 'search', '--name', WINDOW_NAME, check=False).stdout.split()
    if not w:
        raise click.ClickException('client window not found - zep client drive first')
    _xtool('xdotool', 'windowfocus', w[0], check=False)
    for line in lines:
        _xtool('xdotool', 'key', '--window', w[0], 'Return')
        time.sleep(0.7)
        _xtool('xdotool', 'type', '--window', w[0], '--delay', '40', line)
        time.sleep(0.3)
        _xtool('xdotool', 'key', '--window', w[0], 'Return')
        time.sleep(pause)


@client.command('type')
@click.argument('lines', nargs=-1, required=True)
@click.option('--pause', default=1.5, show_default=True, help='seconds after each line')
def client_type(lines, pause):
    """Type chat lines into the in-world client, one after another.

    \b
    Examples:
        zep client type ".gm on" ".go xyz -2548.3 -2097.5 92.7 1"
        zep client type "/run SetView(2) CameraZoomOut(12)"
    """
    chat(*lines, pause=pause)
    click.echo(f'{len(lines)} line(s) typed')


# Client pitch clamp: CGCamera MAX_PITCH_ANGLE / MIN_PITCH_ANGLE = +-1.55334306 rad (wowdecomp Camera.cpp:45).
STOCK_PITCH_LIMIT = 89.0
ZOOM_SPEED = 8.33   # cameraDistanceMoveSpeed default


def camera(pitch=None, zoom=None, settle=1.0):
    """Put the in-world camera at an exact pitch (degrees) and/or distance (yards), any number of times
    and in either direction (ACI-599). Each step is its own typed chat line on purpose, see client_camera."""
    if zoom is not None:
        # Zoom is a timed motion at cameraDistanceMoveSpeed (8.33 yd/s): 50 yd in = distance 0 after ~6 s,
        # then out by exactly `zoom` (capped by cameraDistanceMax).
        chat('/run CameraZoomIn(50)', pause=50 / ZOOM_SPEED + settle)
        if zoom > 0:
            chat(f'/run CameraZoomOut({zoom:g})', pause=zoom / ZOOM_SPEED + settle)
    if pitch is not None:
        limit = min(abs(pitch), STOCK_PITCH_LIMIT)
        move = 'Up' if pitch >= 0 else 'Down'
        chat(f'/run MoveViewUpStop() MoveViewDownStop() ConsoleExec("pitchLimit {limit:g}") '
             f'MoveView{move}Start(10)', pause=settle)
        chat(f'/run MoveView{move}Stop()', pause=0.5)
        chat(f'/run ConsoleExec("pitchLimit {STOCK_PITCH_LIMIT:g}")', pause=0.5)


@client.command('camera')
@click.option('--pitch', type=float, default=None,
              help='camera pitch in degrees, -89..89: + = camera above the character looking down (the '
                   'MoveViewUp side; stock default view is +10), - = camera low looking up')
@click.option('--zoom', type=float, default=None, help='camera distance in yards (0 = first person)')
@click.option('--settle', default=1.0, show_default=True, help='seconds to let each move finish')
def client_camera(pitch, zoom, settle):
    """Set the camera to an exact pitch and distance in the in-world client (ACI-599).

    Repeatable in any order: down, then up, then down again, all in one run. Take a shot after it.

    \b
    How it works (wowdecomp UIUtil/Camera*.cpp):
      - pitchLimit <deg> (console, CGCamera::CCommand_PitchLimit) sets the clamp to +-deg; a fast
        MoveViewUp/DownStart then runs the camera into that clamp, so the pitch is exact, not timed.
        The limit goes back to 89 afterwards; that does not move the camera.
      - Zoom: CameraZoomIn(50) to distance 0 (~6 s), then CameraZoomOut(<yd>) (yd / 8.33 s).
    \b
    Traps:
      - MoveView*Start/Stop stamp the motion with CSimpleTop::s_eventTime = the time of the last INPUT
        event, not the current time. Called from an addon OnUpdate (a probe on a GetTime clock) the
        start/stop times are stale and the motion maths goes wrong (ACI-599: only the first pitch move
        of a step took). Here every call is a typed /run, so it runs inside a real Return key event.
      - The limit must go back to 89 only AFTER a frame has processed the Stop, or the last frame's
        motion is clamped at 89 and overshoots: that is why the steps are separate chat lines.
      - Ground collision can still push a low camera (negative pitch) up; check the shot.
      - Distance < 1.83 yd is first person.

    \b
    Examples:
        zep client camera --zoom 8 --pitch 45      # above, looking down at 45 deg
        zep client camera --pitch -30              # reverse: low, looking up
        zep client camera --pitch 0                # level
    """
    if pitch is None and zoom is None:
        raise click.UsageError('give --pitch and/or --zoom')
    if pitch is not None and abs(pitch) > STOCK_PITCH_LIMIT:
        raise click.UsageError(f'--pitch must be within +-{STOCK_PITCH_LIMIT:g}')
    camera(pitch, zoom, settle)
    click.echo(f'camera: pitch {pitch if pitch is not None else "unchanged"}, '
               f'zoom {zoom if zoom is not None else "unchanged"}')


@hostcall
def press(*keys):
    """xdotool key names (e.g. alt+z, Escape) sent to the client window."""
    w = _xtool('xdotool', 'search', '--name', WINDOW_NAME, check=False).stdout.split()
    if not w:
        raise click.ClickException('client window not found - zep client drive first')
    _xtool('xdotool', 'windowfocus', w[0], check=False)
    for k in keys:
        _xtool('xdotool', 'key', '--window', w[0], k)
        time.sleep(0.4)


@client.command('key')
@click.argument('keys', nargs=-1, required=True)
def client_key(keys):
    """Press keys in the client window (xdotool names): `zep client key alt+z` toggles the UI back."""
    press(*keys)
    click.echo(f'{len(keys)} key(s) sent')


@hostcall
def mouse(x, y, button=0, move_only=False, mods=()):
    """Move the pointer to (x, y) in client-window pixels; click `button` (1 left, 3 right) unless move_only.
    `mods` = xdotool key names held through the press (alt, shift, ctrl)."""
    w = _xtool('xdotool', 'search', '--name', WINDOW_NAME, check=False).stdout.split()
    if not w:
        raise click.ClickException('client window not found - zep client drive first')
    _xtool('xdotool', 'windowfocus', w[0], check=False)
    _xtool('xdotool', 'mousemove', '--window', w[0], str(x), str(y))
    time.sleep(0.5)  # let the client see the hover (mouseover unit, button highlight) before the press
    if not move_only:
        for m in mods:
            _xtool('xdotool', 'keydown', '--window', w[0], m)
        if mods:
            time.sleep(0.15)  # the client polls modifier state: let it see the key before the press
        _xtool('xdotool', 'mousedown', '--window', w[0], str(button))
        time.sleep(0.15)
        _xtool('xdotool', 'mouseup', '--window', w[0], str(button))
        for m in reversed(mods):
            _xtool('xdotool', 'keyup', '--window', w[0], m)


@client.command('click')
@click.argument('x', type=int)
@click.argument('y', type=int)
@click.option('--right', is_flag=True, help='right-click (interact with an NPC / object)')
@click.option('--move', 'move_only', is_flag=True, help='only move the pointer (hover), no click')
@click.option('--alt', is_flag=True, help='hold Alt through the click')
@click.option('--shift', is_flag=True, help='hold Shift through the click')
@click.option('--ctrl', is_flag=True, help='hold Ctrl through the click')
def client_click(x, y, right, move_only, alt, shift, ctrl):
    """Click in the client window at X Y (window pixels, same as `zep client shot`; 0,0 = top left).

    `--right` = right-click, e.g. interact with an NPC standing at that spot: `zep client click 640 380 --right`.
    `--move` only hovers, so a probe addon can report UnitName("mouseover") or a tooltip before you commit.
    Traps: the press is held 0.15 s and the pointer settles 0.5 s first - at the 20 FPS cap a quicker click
    can land before the client registers the hover and is ignored. Screen-space UI positions under ElvUI
    differ from stock: read a button's spot from a probe (GetCenter() * GetEffectiveScale()) or a shot.
    `--alt/--shift/--ctrl` hold that modifier through the press, e.g. Alt + right-click a bag slot to deposit
    it to the Item Vault (ACF-249): `zep client click 960 590 --right --alt`.
    """
    mods = tuple(m for m, on in (('alt', alt), ('shift', shift), ('ctrl', ctrl)) if on)
    mouse(x, y, 3 if right else 1, move_only, mods)
    held = ''.join(f'{m}+' for m in mods)
    click.echo('moved' if move_only else f'{held}{"right" if right else "left"}-clicked {x},{y}')


@hostcall
def _burst_frames(line, seconds, fps, crop_frac=None):
    """Type `line` into chat, then grab the client window at `fps` for `seconds`, starting the moment the final
    Return is sent. Returns [(t_ms, base64 PNG)], t measured from that Return. `crop_frac` = (x, y, w, h) as
    fractions of the window, cut before encoding."""
    from PIL import Image
    geom = _window_geom()
    w = _xtool('xdotool', 'search', '--name', WINDOW_NAME, check=False).stdout.split()
    if not geom or not w:
        raise click.ClickException('client window not found - zep client drive first')
    gx, gy, gw, gh = geom
    x = _x11()
    x.XFree.argtypes = [ctypes.c_void_p]
    d = x.XOpenDisplay(DISPLAY.encode())
    root = x.XDefaultRootWindow(d)
    _xtool('xdotool', 'windowfocus', w[0], check=False)
    if line:
        _xtool('xdotool', 'key', '--window', w[0], 'Return')
        time.sleep(0.7)
        _xtool('xdotool', 'type', '--window', w[0], '--delay', '40', line)
        time.sleep(0.3)
        _xtool('xdotool', 'key', '--window', w[0], 'Return')
    raws, t0, n = [], time.time(), max(1, round(seconds * fps))
    for i in range(n):
        t = time.time()
        ptr = x.XGetImage(d, root, gx, gy, gw, gh, 0xFFFFFFFF, 2)
        im = ptr.contents
        raws.append((round((t - t0) * 1000), ctypes.string_at(im.data, im.bytes_per_line * gh), im.bytes_per_line))
        x.XFree(im.data)
        x.XFree(ctypes.cast(ptr, ctypes.c_void_p))
        wait = t0 + (i + 1) / fps - time.time()
        if wait > 0:
            time.sleep(wait)
    x.XCloseDisplay(d)
    out = []
    for t, raw, stride in raws:                                 # encode after the burst: keeps the grab rate
        img = Image.frombuffer('RGBX', (gw, gh), raw, 'raw', 'BGRX', stride, 1).convert('RGB')
        if crop_frac:
            fx, fy, fw, fh = crop_frac
            img = img.crop((round(fx * gw), round(fy * gh), round((fx + fw) * gw), round((fy + fh) * gh)))
        buf = io.BytesIO()
        img.save(buf, 'PNG')
        out.append((t, base64.b64encode(buf.getvalue()).decode()))
    return out


@client.command('burst')
@click.argument('outdir', type=click.Path(file_okay=False))
@click.option('--line', default='', help='chat line typed first (/cast, .aura, /run ...); capture starts at its Return')
@click.option('--seconds', default=3.0, show_default=True, type=float)
@click.option('--fps', default=10.0, show_default=True, type=float, help='grab rate (the client renders at its own cap)')
@click.option('--crop', default=None, help='"x y w h" as fractions of the window, e.g. "0.3 0.25 0.4 0.6"')
@click.option('--sheet-cols', default=6, show_default=True, help='columns of the contact sheet')
def client_burst(outdir, line, seconds, fps, crop, sheet_cols):
    """Frame-by-frame capture across an in-game change: a transition, a model swap, a spell visual.

    Types LINE, then grabs the window every 1/FPS s for SECONDS. Writes OUTDIR/fNN_<ms>ms.png (ms from the
    Return) and OUTDIR/sheet.png (all frames, labelled), so one Read shows the whole sequence.
    Grab rate is real time; set the client frame cap (--fps-cap on drive) at or above FPS or frames repeat.

    \b
    Example (ACI-437 Two Forms swap):
        zep client burst ~/wowtest/evidence/I-437/to-human --line "/cast Two Forms" --seconds 3 --fps 10 \\
            --crop "0.3 0.2 0.4 0.65"
    """
    from PIL import Image, ImageDraw
    crop_frac = tuple(float(v) for v in crop.split()) if crop else None
    frames = _burst_frames(line, seconds, fps, crop_frac)
    out = Path(outdir).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    imgs = []
    for i, (t, b64) in enumerate(frames):
        p = out / f'f{i:02d}_{t:05d}ms.png'
        p.write_bytes(base64.b64decode(b64))
        imgs.append((t, Image.open(p).convert('RGB')))
    tw = 320
    th = round(imgs[0][1].height * tw / imgs[0][1].width)
    cols = max(1, min(sheet_cols, len(imgs)))
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * tw, rows * (th + 16)), 'black')
    draw = ImageDraw.Draw(sheet)
    for i, (t, img) in enumerate(imgs):
        cx, cy = (i % cols) * tw, (i // cols) * (th + 16)
        sheet.paste(img.resize((tw, th)), (cx, cy + 16))
        draw.text((cx + 4, cy + 2), f'#{i}  {t} ms', fill='yellow')
    sheet.save(out / 'sheet.png')
    click.echo(f'{len(imgs)} frames -> {out} (sheet.png)')


@hostcall
def _capture_gif(seconds, fps, width, colours=192, max_mb=0):
    """Grab the client window for `seconds` at `fps`, downscale to `width` and return an animated GIF as
    base64 (built on the client's host: full frames never cross the wire). One palette for every frame,
    taken from a strip of sampled frames, so colours don't shimmer between frames."""
    from PIL import Image
    geom = _window_geom()
    if not geom:
        raise click.ClickException('client window not found')
    gx, gy, gw, gh = geom
    x = _x11()
    x.XFree.argtypes = [ctypes.c_void_p]
    d = x.XOpenDisplay(DISPLAY.encode())
    root = x.XDefaultRootWindow(d)
    h = round(gh * width / gw)
    frames, t0, n = [], time.time(), max(2, round(seconds * fps))
    for i in range(n):
        ptr = x.XGetImage(d, root, gx, gy, gw, gh, 0xFFFFFFFF, 2)
        im = ptr.contents
        raw = ctypes.string_at(im.data, im.bytes_per_line * gh)
        x.XFree(im.data)                                                         # XDestroyImage is a macro:
        x.XFree(ctypes.cast(ptr, ctypes.c_void_p))                               # free pixels, then struct
        frames.append(Image.frombuffer('RGBX', (gw, gh), raw, 'raw', 'BGRX', im.bytes_per_line, 1)
                      .convert('RGB').resize((width, h), Image.LANCZOS))
        wait = t0 + (i + 1) / fps - time.time()
        if wait > 0:
            time.sleep(wait)
    took = time.time() - t0
    x.XCloseDisplay(d)
    picks = frames[::max(1, len(frames) // 8)][:8]
    strip = Image.new('RGB', (width, h * len(picks)))
    for k, f in enumerate(picks):
        strip.paste(f, (0, k * h))
    # Over max_mb, shrink in the order that costs the picture least: dithering off, fewer colours, every
    # other frame, and only then smaller. Pixels go last (2026-12-13: Justin - a short rebound arc beats shaving pixels).
    step, scale, dither = 1, 1.0, Image.Dither.FLOYDSTEINBERG
    while True:
        use = frames[::step]
        if scale < 1:
            use = [f.resize((round(width * scale), round(h * scale)), Image.LANCZOS) for f in use]
            s2 = strip.resize((round(width * scale), round(strip.height * scale)), Image.LANCZOS)
        else:
            s2 = strip
        pal = s2.quantize(colours, method=Image.Quantize.MEDIANCUT)
        out = [f.quantize(palette=pal, dither=dither) for f in use]
        buf = io.BytesIO()
        out[0].save(buf, 'GIF', save_all=True, append_images=out[1:], loop=0,
                    duration=round(1000 * took / len(use)), optimize=False, disposal=1)
        if not max_mb or buf.tell() <= max_mb * 1e6 or (scale < 0.45 and step >= 2):
            break
        if dither != Image.Dither.NONE:
            dither = Image.Dither.NONE
        elif colours > 96:
            colours = 96
        elif step == 1:
            step = 2
        else:
            scale *= 0.85
    return dict(gif=base64.b64encode(buf.getvalue()).decode(), frames=len(use), seconds=round(took, 2),
                size=list(out[0].size), colours=colours, step=step, dither=dither != Image.Dither.NONE)


SCENE_HIDE_NAMES = ('UnitNameOwn', 'UnitNameNPC', 'UnitNamePlayerGuild', 'UnitNamePlayerPVPTitle',
                    'UnitNameFriendlyPlayerName', 'UnitNameEnemyPlayerName', 'UnitNameFriendlyPetName',
                    'UnitNameEnemyPetName', 'UnitNameNonCombatCreatureName')


CHAT_MAX = 255   # the chat edit box drops everything past 255 characters: a longer /run line is cut mid-Lua


def _names_lines(v):
    """/run lines setting every unit-name CVar to v, each under CHAT_MAX."""
    out, cur = [], []
    for c in SCENE_HIDE_NAMES:
        cur.append(c)
        if len("/run for _,c in ipairs({" + ','.join(f"'{n}'" for n in cur) + f"}}) do SetCVar(c,{v}) end") > CHAT_MAX - 10:
            out.append(cur[:-1])
            cur = [c]
    out.append(cur)
    return ["/run for _,c in ipairs({" + ','.join(f"'{n}'" for n in grp) + f"}}) do SetCVar(c,{v}) end" for grp in out]


def _chat_checked(*lines, pause=1.5):
    long = [ln for ln in lines if len(ln) > CHAT_MAX]
    if long:
        raise click.ClickException(f'chat line over {CHAT_MAX} characters (the client cuts it): {long[0][:80]}...')
    chat(*lines, pause=pause)


@client.command('scene')
@click.argument('out', type=click.Path(dir_okay=False))
@click.option('--at', 'at', required=True, help='"X Y Z" centre of the scene (the camera orbits it)')
@click.option('--map', 'map_id', type=int, default=1, show_default=True)
@click.option('--facing', type=float, default=0.0, show_default=True,
              help='radians: the camera starts behind this facing, looking along it')
@click.option('--distance', type=float, default=22, show_default=True, help='camera distance (yd, max ~50)')
@click.option('--pitch', type=float, default=20, show_default=True,
              help='degrees the camera looks down on the scene (cameraSavedPitch: 0 = level, 88 = top-down)')
@click.option('--turn', type=float, default=90, show_default=True,
              help='degrees of arc, centred on --facing (360 + --no-bounce = full orbit)')
@click.option('--bounce/--no-bounce', default=True, show_default=True,
              help='sweep the arc and back (a 90 degree rebound spends the size budget on pixels, not frames)')
@click.option('--seconds', type=float, default=8, show_default=True, help='length of the GIF (both legs)')
@click.option('--fps', type=float, default=8, show_default=True, help='GIF frame rate')
@click.option('--width', type=int, default=800, show_default=True, help='GIF width in pixels')
@click.option('--max-mb', type=float, default=9.5, show_default=True,
              help='shrink the GIF until it fits (Discord bot uploads cap at 10 MB; 0 = no limit)')
@click.option('--keep-char', is_flag=True, help='leave the camera character visible (no invisible morph)')
@click.option('--settle', type=float, default=6, show_default=True, help='seconds after the teleport before recording')
def client_scene(out, at, map_id, facing, distance, pitch, turn, bounce, seconds, fps, width, max_mb, keep_char, settle):
    """Record an orbiting-camera GIF of a spot in the REAL client: terrain, lighting, spawned NPCs (animated)
    and gameobjects exactly as players see them (ACF-247).

    \b
    Needs the client in world on a GM character (the dedicated one: account ZEPSCENE, char Scenecam):
        zep client drive DIR -a ZEPSCENE --char Scenecam --purpose "ACF-247 scene"
        zep client scene camp.gif --at "-5306 -2842 -56" --facing 0.75 --distance 26   (90 degree rebound)
        zep client release
    What it does: .gm on, .morph target 11686 on self (invisible: the camera orbits the character), .go xyz to the spot,
    hides unit names (CVars) and fades UIParent to alpha 0, zooms to --distance (cameraDistanceMax 50 while recording), sets the pitch through
    cameraSavedPitch + SetView(2), unequips the weapon slots
    (an invisible morph still draws held weapons), then
    swings to one end of the --turn arc (centred on --facing), sweeps it and back (--bounce, an OnUpdate timer
    in the client flips direction) while grabbing frames; afterwards restores names, UI, the player's camera CVars and .morph reset.
    Camera facts (2026-12-13): cameraDistanceMax defaults 15 and CameraZoomOut clamps there, and
    CameraZoomIn + CameraZoomOut on one line cancel out (zoom in fully, then zoom out on a second line);
    MoveViewUp/Down timing is unreliable for pitch - cameraSavedPitch + SetView(2) is exact; MoveViewLeft
    orbits at cameraYawMoveSpeed deg/s. The GIF is built on the client's host and shrunk to --max-mb
    (dithering off, 96 colours, every other frame, then 85 % size steps: pixels last).
    Traps: never UIParent:Hide() - the chat box goes with it and no later typed line arrives (alpha 0 keeps
    it working; `zep client key alt+z` recovers a hidden UI, and lines typed meanwhile land as keybinds:
    M opens the map, so `zep client key Escape` after). Discord bot uploads cap at 10 MB: lower
    --width / --fps / --seconds if the GIF is bigger. Server time sets the light: it is whatever hour it is.
    """
    x, y, z = (float(v) for v in at.split())
    lines = ['.gm on', '.gm fly on']
    if not keep_char:
        lines += ['/run ClearTarget()', '.morph target 11686',   # no target = self
                  '/run for s=16,18 do PickupInventoryItem(s) PutItemInBackpack() end']   # weapons stay visible
    lines.append(f'.go xyz {x:.2f} {y:.2f} {z:.2f} {map_id} {facing:.3f}')
    _chat_checked(*lines, pause=1.2)
    time.sleep(settle)
    _chat_checked(*_names_lines(0),
         "/run ZEPCAM={GetCVar('cameraDistanceMax'),GetCVar('cameraDistanceMaxFactor'),GetCVar('cameraSmoothStyle'),"
         "GetCVar('cameraYawMoveSpeed'),GetCVar('cameraSavedPitch'),GetCVar('cameraSavedDistance')}",
         "/run UIParent:SetAlpha(0) SetCVar('cameraDistanceMax',50) SetCVar('cameraDistanceMaxFactor',1) "
         "SetCVar('cameraSmoothStyle',0)",
         f"/run SetCVar('cameraSavedPitch',{pitch:.1f}) SetView(2)",   # pitch: absolute, via the saved view
         '/run CameraZoomIn(60)', pause=1.5)
    _chat_checked(f'/run CameraZoomOut({distance:.1f})', pause=0.5)   # its own line: In+Out in one frame cancel out
    leg = seconds / 2 if bounce else seconds
    start = facing - math.radians(turn) / 2 if turn < 360 else facing   # the sweep runs leftwards (CCW)
    _chat_checked(f"/run ZT,ZL,ZS,ZB,ZV=0,{leg:.2f},{seconds:.2f},{'true' if bounce else 'false'},{turn / leg:.3f} "
                  "ZF=ZF or CreateFrame('Frame') ZF.g,ZF.r=nil,nil ZX=function() MoveViewLeftStop() MoveViewRightStop() end "
                  "SetCVar('cameraYawMoveSpeed',90)", pause=0.3)
    # .go xyz ignores its orientation: the camera sits behind wherever the character faced, so turn it by
    # (start - GetPlayerFacing()) at 90 deg/s, timed by the client; MoveViewLeft raises the view heading
    _chat_checked(f"/run ZD=({start:.4f}-GetPlayerFacing()+3.1416)%6.2832-3.1416 "
                  "ZM=function() if ZD>0 then MoveViewLeftStart(1) else MoveViewRightStart(1) end end", pause=0.3)
    _chat_checked("/run CreateFrame('Frame'):SetScript('OnUpdate',function(s,e) if not s.t then s.t=GetTime() ZM() end "
                  "if GetTime()-s.t>abs(ZD)*.6366 then ZX() SetCVar('cameraYawMoveSpeed',ZV) s:SetScript('OnUpdate',nil) "
                  "end end)", pause=0)   # the turn starts and stops inside the timer: typing lag can't skew it
    time.sleep(3.5)
    # the sweep: an OnUpdate timer in the client, exact, no typing pause at the turn; it starts on its first
    # frame, so typing lag doesn't skew it. Lines stay under the chat box's 255 characters.
    _chat_checked("/run ZF:SetScript('OnUpdate',function(s,e) ZT=ZT+e if not s.g then s.g=1 MoveViewLeftStart(1) end "
         "if ZB and ZT>ZL and not s.r then s.r=1 ZX() MoveViewRightStart(1) end "
         "if ZT>ZS then ZX() s:SetScript('OnUpdate',nil) end end)", pause=0)
    try:
        r = _capture_gif(seconds, fps, width, max_mb=max_mb)
    finally:
        _chat_checked('/run MoveViewLeftStop() MoveViewRightStop()', pause=0.3)
        _chat_checked(*_names_lines(1), '/run UIParent:SetAlpha(1)',
             "/run if ZEPCAM then SetCVar('cameraDistanceMax',ZEPCAM[1]) SetCVar('cameraDistanceMaxFactor',ZEPCAM[2]) "
             "SetCVar('cameraSmoothStyle',ZEPCAM[3]) end",
             "/run if ZEPCAM then SetCVar('cameraYawMoveSpeed',ZEPCAM[4]) SetCVar('cameraSavedPitch',ZEPCAM[5]) "
             "SetCVar('cameraSavedDistance',ZEPCAM[6]) end",
             *(['.morph reset'] if not keep_char else []), pause=0.8)
    data = base64.b64decode(r['gif'])
    Path(out).write_bytes(data)
    mb = len(data) / 1e6
    click.echo(f"{out}: {r['frames']} frames from {r['seconds']} s, {r['size'][0]}x{r['size'][1]}, "
               f"{r['colours']} colours{'' if r.get('dither', True) else ', no dither'}, {mb:.1f} MB" + (f"  (frame step {r['step']} to fit --max-mb)" if r['step'] > 1 else '')
               + ('  (still over the 10 MB Discord bot limit)' if mb > 10 else ''))


def _login(enter_world, charselect_wait, username=None):
    user, password = _creds(username)   # credentials live here, never on a test host's disk
    _type_login(user, password, enter_world, charselect_wait)


@hostcall
def _type_login(user, password, enter_world, charselect_wait):
    geom = _window_geom()
    if not geom:
        raise click.ClickException('client window not found - zep client start --wait 120')
    x, y, w, h = geom
    # Account-name box on the 3.3.5 login screen, relative to the window.
    _xtool('xdotool', 'mousemove', str(x + w // 2), str(y + h * 431 // 800), 'click', '1')
    time.sleep(1)
    _xtool('xdotool', 'type', '--delay', '60', user)
    _xtool('xdotool', 'key', 'Tab')
    _xtool('xdotool', 'type', '--delay', '60', password)
    # At a capped frame rate (ZEP_CLIENT_MAXFPS) a Return sent the instant typing ends was lost (I-474, 2026-11-08):
    # let the client take the last characters first.
    time.sleep(1.5)
    _xtool('xdotool', 'key', 'Return')
    if enter_world:
        time.sleep(charselect_wait)
        _xtool('xdotool', 'key', 'Return')


@client.command('login')
@click.option('--enter-world', is_flag=True, help='press Enter at character select (the --char given to start)')
@click.option('--charselect-wait', default=40, show_default=True)
@click.option('--account', '-a', 'username', default=None, help='account USERNAME (default: ZEPTEST)')
def client_login(enter_world, charselect_wait, username):
    """Type the stored test-account credentials into the login screen."""
    _login(enter_world, charselect_wait, username)
    click.echo('login sent' + (' and entering world' if enter_world else ''))


@client.command('drive')
@click.argument('outdir', type=click.Path(file_okay=False))
@click.option('--login-wait', default=60, show_default=True, help='seconds from launch to login screen')
@click.option('--charselect-wait', default=40, show_default=True)
@click.option('--world-wait', default=90, show_default=True)
@click.option('--account', '-a', 'username', default=None, help='account USERNAME (default: ZEPTEST)')
@click.option('--char', default=None, help='character to log in (default: the first; see `zep client chars`)')
@click.option('--purpose', default='', help='shown to other sessions while you hold the client')
@click.option('--force', is_flag=True, help="take the client over from another session's live run")
@click.option('--keep-addons', is_flag=True, help='leave TEST_DISABLED_ADDONS (Details! meter) enabled')
@click.option('--fps-cap', type=int, default=None,
              help='frame cap (default ZEP_CLIENT_MAXFPS, else 20); 0 = uncapped, for performance tests')
@click.option('--exe', 'test_exe', type=click.Path(exists=True, dir_okay=False), default=None,
              help='run this WowClient64.exe (a test build); release puts the live one back')
@click.option('--overlay', 'overlays', multiple=True, type=click.Path(exists=True, dir_okay=False),
              help='PATCH-ZZ-<ID>.MPQ to load above every patch (repeatable); release deletes it')
@click.option('--cvar', 'cvars', multiple=True, help='NAME=VALUE written to Config.wtf (repeatable); release removes the line')
@click.option('--null-audio', is_flag=True,
              help='give Wine an ALSA null sound device so the sound engine initialises (sound-code tests; '
                   'add --cvar Sound_EnableAllSound=1); release removes it')
def client_drive(outdir, login_wait, charselect_wait, world_wait, username, char, purpose, force, keep_addons, fps_cap,
                 test_exe, overlays, cvars, null_audio):
    """Launch -> login -> character select -> world, a screenshot per stage.

    Leaves the client running in-world; `zep client stop` when done, `zep client release` to hand
    it back. Refuses while another session's client is live. Waits are generous: llvmpipe is slow.

    Test builds: --exe, --overlay and --cvar are staged after the lock is taken and recorded in it.
    `release` (or a session taking over the stale lock) restores the live exe and deletes them.
    On a test host the files go through nginx DEV/TOOLS/staged/<host>-slot<N>/ (removed on release),
    and the host's refresh keeps a staged exe until release. Example (I-490):
        zep client --host local drive OUT -a ZEPI442 --char Portraitchk --exe build/WowClient64.exe \
            --overlay probe/PATCH-ZZ-I490S.MPQ --cvar portraitStill=1 --purpose "I-490 still portraits"
    """
    _take_lock(purpose, force, username)
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    _stop()
    time.sleep(2)
    if test_exe or overlays or cvars or null_audio:
        lock = _read_lock() or {}
        _unstage(lock)   # an earlier drive of ours in this slot
        lock['staged'] = _stage(test_exe, overlays, cvars, null_audio)
        _write_lock(lock)
        click.echo(f"slot {SLOT}: staged {'test exe, ' if test_exe else ''}{len(overlays)} overlay(s), "
                   f"{len(cvars)} CVar(s) - `zep client release` restores live")
    picked = _select_char(username, char, keep_addons)
    click.echo(f'slot {SLOT}: logging in {picked} on {(username or _creds()[0]).upper()}')
    _start(3600, False, wait=120, fps_cap=fps_cap)
    stages = [('01-login', login_wait, None),
              ('02-charselect', charselect_wait, lambda: _login(False, 0, username)),
              ('03-world', world_wait, lambda: _xtool('xdotool', 'key', 'Return')),
              ('04-world-settled', 30, None)]
    for name, wait, action in stages:
        if action:
            action()
        time.sleep(wait)
        _shot(out / f'{name}.png')
        click.echo(f'shot {name}')


@client.command('measure')
@click.argument('pngs', nargs=-1, required=True, type=click.Path(exists=True, dir_okay=False))
def client_measure(pngs):
    """Colour sanity numbers: channel means, saturation, adjacent-column delta."""
    for p in pngs:
        r, g, b, sat, dmean, dmax = measure(p)
        click.echo(f'{Path(p).name}: RGB means {r:.1f} {g:.1f} {b:.1f}  mean sat {sat:.3f}  '
                   f'col-delta mean {dmean:.2f} max {dmax:.1f}')


@client.command('perflog')
@click.argument('logfile', type=click.Path(exists=True, dir_okay=False))
@click.option('--marks', type=click.Path(exists=True, dir_okay=False), default=None,
              help="marks.txt ('HH:MM:SS label' per line, 'end' closes): summarise each state separately")
@click.option('--marks-offset', type=float, default=0.0, show_default=True,
              help='hours added to the marks (marks in UTC, log on AWST = 8)')
@click.option('--top', type=int, default=18, show_default=True, help='largest CPU scopes to list')
def client_perflog(logfile, marks, marks_offset, top):
    """Summarise a CataRenderPerf.log (hdCataRenderPerf 1): medians per frame, CPU scopes, the shadow breakdown.

    Reads the player's log or a slot's: frame/CPU world/GPU/present_wait, the largest CPU scopes, the GPU stages,
    and (client v6F and later) what the world sun shadows spend: M2 caster gather, map object and terrain caster
    queries, each band's draw (how often it is redrawn, ms per draw, casters per draw) and the PCSS map copy.

    \b
    Traps:
      - VSync: frame_ms snaps to refresh steps; judge a setting by cpu world / gpu, not frame or fps.
      - --marks are matched to the log's own clock (the player's local time; F-219 Nasus = AWST, marks
        written with `date -u` need --marks-offset 8). The first 6 s after each mark are skipped.

    \b
    Examples:
      zep client perflog ~/uploads/CataRenderPerf.log
      zep client perflog ~/wowtest/Logs/CataRenderPerf.log --marks run/marks.txt --marks-offset 8
    """
    from lib import perflog
    wins = perflog.parse(logfile)
    if not wins:
        raise click.ClickException(f'{logfile}: no complete windows')
    groups = perflog.group(wins, perflog.load_marks(marks, marks_offset) if marks else None)
    for label, ws in groups.items():
        click.echo(perflog.render(label, perflog.summary(ws), top))


@client.command('cpuprofile')
@click.argument('logfile', type=click.Path(exists=True, dir_okay=False))
@click.argument('mapfile', type=click.Path(exists=True, dir_okay=False))
@click.option('--top', type=int, default=40, show_default=True)
@click.option('--skip', default=None, help='drop samples with this name in the chain (e.g. FlushRings = waiting)')
@click.option('--under', default=None, help='break down the samples under this function: direct children and self')
def client_cpuprofile(logfile, mapfile, top, skip, under):
    """Symbolise a CpuProfile.log (hdCpuProfile 1, then 0) against the build's linker map: self and inclusive %.

    \b
    The map must come from the SAME build as the exe that ran: wowdecomp-build/WowClient64.map is overwritten by
    every `zep build exe source build`, so copy it next to the exe you test. Samples outside the exe (driver, Wine)
    are attributed to their nearest in-exe caller.

    \b
    Examples:
      zep client cpuprofile ~/wowtest/Logs/CpuProfile.log run/WowClient64.map --skip FlushRings
      zep client cpuprofile CpuProfile.log glue1.map --under CM2Model::RenderModelBatchList
    """
    from lib import cpuprofile
    click.echo(cpuprofile.render(cpuprofile.analyse(logfile, mapfile, skip, under), top, under))


@client.command('selftest')
def client_selftest():
    """Prove the capture path reads colour correctly (I-380 regression check).

    Draws known R/G/B/W bars with XPutImage into a window WITH a private colormap - the case that
    made xwd emit 24bpp - captures it with XGetImage and checks every bar. Needs no client.
    """
    _selftest()


@hostcall
def _selftest():
    _require_setup()
    _xvfb_up()
    x = _x11()
    vp = ctypes.c_void_p
    x.XDefaultVisual.restype = vp
    x.XDefaultVisual.argtypes = [vp, ctypes.c_int]
    x.XCreateColormap.restype = ctypes.c_ulong
    x.XCreateColormap.argtypes = [vp, ctypes.c_ulong, vp, ctypes.c_int]

    class SetWindowAttributes(ctypes.Structure):
        _fields_ = [('bg_pixmap', ctypes.c_ulong), ('bg_pixel', ctypes.c_ulong),
                    ('border_pixmap', ctypes.c_ulong), ('border_pixel', ctypes.c_ulong),
                    ('bit_gravity', ctypes.c_int), ('win_gravity', ctypes.c_int),
                    ('backing_store', ctypes.c_int), ('backing_planes', ctypes.c_ulong),
                    ('backing_pixel', ctypes.c_ulong), ('save_under', ctypes.c_int),
                    ('event_mask', ctypes.c_long), ('dnp', ctypes.c_long), ('override', ctypes.c_int),
                    ('colormap', ctypes.c_ulong), ('cursor', ctypes.c_ulong)]

    x.XCreateWindow.restype = ctypes.c_ulong
    x.XCreateWindow.argtypes = [vp, ctypes.c_ulong, ctypes.c_int, ctypes.c_int, ctypes.c_uint,
                                ctypes.c_uint, ctypes.c_uint, ctypes.c_int, ctypes.c_uint, vp,
                                ctypes.c_ulong, ctypes.c_void_p]
    x.XMapWindow.argtypes = x.XDestroyWindow.argtypes = [vp, ctypes.c_ulong]
    x.XSync.argtypes = [vp, ctypes.c_int]
    x.XCreateGC.restype = vp
    x.XCreateGC.argtypes = [vp, ctypes.c_ulong, ctypes.c_ulong, vp]
    x.XCreateImage.restype = vp
    x.XCreateImage.argtypes = [vp, vp, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_char_p,
                               ctypes.c_uint, ctypes.c_uint, ctypes.c_int, ctypes.c_int]
    x.XPutImage.argtypes = [vp, ctypes.c_ulong, vp, vp] + [ctypes.c_int] * 4 + [ctypes.c_uint] * 2

    d = x.XOpenDisplay(DISPLAY.encode())
    root, vis = x.XDefaultRootWindow(d), x.XDefaultVisual(d, 0)
    swa = SetWindowAttributes(colormap=x.XCreateColormap(d, root, vis, 0))
    win = x.XCreateWindow(d, root, 0, 0, 400, 100, 0, 24, 1, vis, 0x2000 | 0x8, ctypes.byref(swa))
    x.XMapWindow(d, win)
    x.XSync(d, 0)
    time.sleep(0.5)
    bars = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 255)]
    buf = bytearray()
    for _ in range(100):
        for i in range(400):
            r, g, b = bars[i // 100]
            buf += bytes((b, g, r, 0))
    cbuf = (ctypes.c_char * len(buf)).from_buffer(buf)
    img = x.XCreateImage(d, vis, 24, 2, 0, ctypes.cast(cbuf, ctypes.c_char_p), 400, 100, 32, 0)
    x.XPutImage(d, win, x.XCreateGC(d, win, 0, None), img, 0, 0, 0, 0, 400, 100)
    x.XSync(d, 0)
    time.sleep(0.5)
    shot = grab('/tmp/zep-client-selftest.png', (0, 0, 400, 100))
    x.XDestroyWindow(d, win)
    x.XCloseDisplay(d)

    got = [shot.getpixel((i * 100 + 50, 50)) for i in range(4)]
    if got != bars:
        raise click.ClickException(f'capture garbled: expected {bars}, got {got} (see I-380)')
    click.echo(click.style('capture path OK (private-colormap window reads back exact R/G/B/W)', fg='green'))


@client.command('trainer-options')
@click.argument('instance', type=click.Path(exists=True, file_okay=False))
@click.argument('entry', type=int)
@click.option('--option', 'options', type=int, multiple=True, help='only these OptionIDs (repeatable)')
@click.option('--via', type=int, multiple=True, help='root-menu OptionIDs to click first to reach the trainer sub-menu (repeatable, in order)')
def client_trainer_options(instance, entry, options, via):
    """Check that each trainer gossip option of NPC ENTRY opens its own trainer list (ACI-552).

    \b
    Drives a RUNNING agent-wow instance (Track A) standing next to the NPC: gossip hello,
    select every OptionType-5 option, and size up the SMSG_TRAINER_LIST that comes back
    (the instance must log at `log_level: debug`, which prints `bytes=` per packet).
    Expected profile per option = gossip_menu_option.ActionMenuID when a `trainer` row has
    that id, else creature_default_trainer (core rule, ACI-552). The packet size gives the
    spell count for a given greeting; class/race-filtered spells make it <= the row count.
      zep client trainer-options Zeppelin-Tools/agent-wow-i552 50247   # Gilneas Jack
      zep client trainer-options DIR 45286 --via 1                     # Kezan Train-a-Tron primary
      zep client trainer-options DIR 45286 --via 2                     # ... secondary
    OK = the expected profile matches and the default list (in full) does not. Before the ACI-552 core build every
    option matches only the default trainer (the bug). GM bots: `.gm on` sees every phase.
    """
    from lib import trainer_options as tro
    rows = tro.check(Path(instance), entry, set(options) or None, via)
    bad = 0
    for r in rows:
        m = ', '.join(f'{t} ({n}/{rows_})' for t, n, rows_ in r['matches']) or '-'
        bad += not r['ok']
        click.echo(f"{'OK ' if r['ok'] else 'BAD'} option {r['option']:>2} {r['text'][:34]:<34} "
                   f"expect {r['trainer']:<5} bytes={r['bytes']} matches: {m}")
    click.echo(f'{len(rows) - bad}/{len(rows)} options open their own trainer list')
    if bad:
        raise SystemExit(1)


@client.command('bot-ports')
@click.option('--allocate', 'alloc_dir', type=click.Path(file_okay=False), help='instance dir to give a port (prints it)')
@click.option('--owner', default='', help='feature/session owning the instance, e.g. "ACF-244 rare tests"')
@click.option('--account', default='', help='auth account the instance logs in with')
@click.option('--release', 'release_dir', type=click.Path(file_okay=False), help='instance dir to free')
def client_bot_ports(alloc_dir, owner, account, release_dir):
    """Shared worldrpc port registry for agent-wow packet-client instances (ACF-219 Track A).

    \b
    Every bot instance needs its own RPC port. Copying another instance's config.yaml copies its
    port too: on 2026-12-13, 13 ports were configured in two instances each. Allocate instead:
      zep client bot-ports                                  list ports; CLASH = configured twice
      zep client bot-ports --allocate DIR --owner ACF-xxx --account NAME   -> prints the port
      zep client bot-ports --release DIR
    The port is never one that is registered, in any agent-wow*/ config.yaml or bound right now;
    8086 stays the shared ZEPPKT bot. Write the printed port into DIR/config.yaml (worldrpc.port)
    and AGENT_WOW_RPC_PORT. Registry: Zeppelin-Tools/agent-wow-ports.json (flock).
    Python: `from lib import bot_ports; bot_ports.allocate(dir, owner, account)`.
    """
    from lib import bot_ports
    if alloc_dir:
        click.echo(bot_ports.allocate(alloc_dir, owner or 'unknown', account))
        return
    if release_dir:
        bot_ports.release(release_dir)
        click.echo(f'released {release_dir}')
        return
    for line in bot_ports.report():
        click.echo(line)
