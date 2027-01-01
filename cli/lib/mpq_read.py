"""In-process reader for the client's MPQ archives (ACT-217).

`mpqcli extract -f` starts a process and loads the archive's tables for every single file, which
turns a survey over thousands of tiles into hours. This maps the archive once and reads a file
in well under a millisecond, with nothing written to disk.

  FastFS  = zone_audio.ClientFS (same load order, same listings) with read() from the mapped
            archives. Anything this reader does not handle (audio, LZMA or PKWARE compression)
            falls back to ClientFS.read, i.e. mpqcli and its cache. Files a stock patch archive
            DELETED (flag 0x02000000, 4,116 minimap tiles) read as None: the client has none.
  MpqFile = one archive: read(name) -> bytes, or None when the name is not in it.

Format 0 / 1 archives only (every stock 3.3.5a archive and every `zep build patch-mpq` one).
Our own archives are encrypted per file (mpqcli's default, key = hash of the file name), 1.8 GB of
ADTs in PATCH-O alone, so the cipher runs in a small C helper built once with gcc into the
zone-audio cache; without gcc a Python loop does the same about 100 times slower.
"""
import bz2
import ctypes
import mmap
import os
import struct
import subprocess
import zlib

import numpy as np

from lib.zone_audio import CACHE, ClientFS, norm


def _crypt_table():
    t, seed = [0] * 0x500, 0x00100001
    for i in range(0x100):
        j = i
        for _ in range(5):
            seed = (seed * 125 + 3) % 0x2AAAAB
            a = (seed & 0xFFFF) << 16
            seed = (seed * 125 + 3) % 0x2AAAAB
            t[j] = a | (seed & 0xFFFF)
            j += 0x100
    return t


_T = _crypt_table()


def mpq_hash(name: str, kind: int) -> int:
    """kind 0 = table offset, 1 / 2 = name check A / B, 3 = table key."""
    a, b = 0x7FED7FED, 0xEEEEEEEE
    for c in name.upper().encode('latin1', 'replace'):
        a = _T[(kind << 8) + c] ^ ((a + b) & 0xFFFFFFFF)
        b = (c + a + b + (b << 5) + 3) & 0xFFFFFFFF
    return a


_C = """#include <stdint.h>
void mpq_decrypt(uint32_t *d, uint32_t n, uint32_t key, const uint32_t *t) {
    uint32_t b = 0xEEEEEEEE;
    for (uint32_t i = 0; i < n; i++) {
        b += t[0x400 + (key & 0xFF)];
        d[i] ^= key + b;
        key = ((~key << 0x15) + 0x11111111) | (key >> 0x0B);
        b = d[i] + b + (b << 5) + 3;
    }
}
"""
_lib = None


def _helper():
    """The compiled cipher, or False when it cannot be built here."""
    global _lib
    if _lib is None:
        so = os.path.join(CACHE, 'bin', 'mpq_decrypt_v1.so')
        try:
            if not os.path.exists(so):
                os.makedirs(os.path.dirname(so), exist_ok=True)
                tmp = '%s.%d' % (so, os.getpid())
                subprocess.run(['gcc', '-O2', '-shared', '-fPIC', '-x', 'c', '-', '-o', tmp],
                               input=_C.encode(), check=True, capture_output=True)
                os.replace(tmp, so)
            _lib = ctypes.CDLL(so)
            _lib.mpq_decrypt.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
            _lib.mpq_decrypt.restype = None
        except (OSError, subprocess.CalledProcessError):
            _lib = False
    return _lib


_TN = np.array(_T, np.uint32)


def decrypt(data: bytes, key: int) -> bytes:
    """Whole dwords are decrypted, a tail of 1-3 bytes is stored plain."""
    n = len(data) // 4
    a = np.frombuffer(data, '<u4', n).copy()
    key &= 0xFFFFFFFF
    if _helper():
        _lib.mpq_decrypt(a.ctypes.data, n, key, _TN.ctypes.data)
    else:
        b = 0xEEEEEEEE
        for i, v in enumerate(a.tolist()):
            b = (b + _T[0x400 + (key & 0xFF)]) & 0xFFFFFFFF
            p = v ^ ((key + b) & 0xFFFFFFFF)
            key = (((~key << 0x15) + 0x11111111) & 0xFFFFFFFF) | (key >> 0x0B)
            b = (p + b + (b << 5) + 3) & 0xFFFFFFFF
            a[i] = p
    return a.tobytes() + data[n * 4:]


class Unsupported(Exception):
    pass


class MpqFile:
    def __init__(self, path: str):
        self._f = open(path, 'rb')
        self.m = mmap.mmap(self._f.fileno(), 0, access=mmap.ACCESS_READ)
        magic, _hs, _as, ver, shift, hpos, bpos, hn, bn = struct.unpack_from('<4sIIHHIIII', self.m, 0)
        if magic != b'MPQ\x1a' or ver > 1:
            raise Unsupported(path)
        self.sector, self.hn = 512 << shift, hn
        self.hash = np.frombuffer(decrypt(self.m[hpos:hpos + hn * 16], mpq_hash('(hash table)', 3)),
                                  '<u4').reshape(-1, 4).tolist()
        self.block = np.frombuffer(decrypt(self.m[bpos:bpos + bn * 16], mpq_hash('(block table)', 3)),
                                  '<u4').reshape(-1, 4).tolist()

    def _find(self, name: str):
        i = mpq_hash(name, 0) & (self.hn - 1)
        a, b, best = mpq_hash(name, 1), mpq_hash(name, 2), None
        for _ in range(self.hn):
            ha, hb, loc, blk = self.hash[i]
            if blk == 0xFFFFFFFF:
                break
            if ha == a and hb == b and blk < len(self.block) and self.block[blk][3] & 0x80000000:
                if not loc & 0xFFFF:            # the neutral locale wins
                    return self.block[blk]
                best = best or self.block[blk]
            i = (i + 1) & (self.hn - 1)
        return best

    @staticmethod
    def _unpack(raw: bytes, want: int, flags: int) -> bytes:
        if len(raw) >= want:
            return raw[:want]
        if not flags & 0x200:                   # imploded (PKWARE)
            raise Unsupported('implode')
        if raw[0] == 0x02:
            return zlib.decompress(raw[1:])
        if raw[0] == 0x10:
            return bz2.decompress(raw[1:])
        raise Unsupported('compression 0x%02x' % raw[0])

    def read(self, name: str):
        e = self._find(name)
        if e is None:
            return None
        pos, csize, size, flags = e
        if flags & 0x02000000:                  # delete marker of a patch archive
            return None
        if not size:
            return b''
        key = None
        if flags & 0x10000:
            key = mpq_hash(name.replace('/', '\\').split('\\')[-1], 3)
            if flags & 0x20000:                 # key adjusted by position and size
                key = ((key + pos) & 0xFFFFFFFF) ^ size
        get = lambda a, b, i: self.m[a:b] if key is None else decrypt(self.m[a:b], key + i)
        if flags & 0x01000000:                  # single unit
            return self._unpack(get(pos, pos + csize, 0), size, flags)
        n = (size + self.sector - 1) // self.sector
        if flags & 0x300:
            off = struct.unpack('<%dI' % (n + 1), get(pos, pos + 4 * (n + 1), -1))
        else:
            off = [min(i * self.sector, size) for i in range(n + 1)]
        return b''.join(self._unpack(get(pos + off[i], pos + off[i + 1], i),
                                     min(self.sector, size - i * self.sector), flags) for i in range(n))


class FastFS(ClientFS):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._mpq = {}

    def read(self, p):
        path = self.where(p)
        if not path:
            return None
        if path not in self._mpq:
            try:
                self._mpq[path] = MpqFile(path)
            except Unsupported:
                self._mpq[path] = None
        if self._mpq[path] is not None:
            try:
                return self._mpq[path].read(self.orig[(path, norm(p))])
            except (Unsupported, zlib.error, struct.error):
                pass
        return super().read(p)
