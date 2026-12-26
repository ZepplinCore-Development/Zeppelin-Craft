"""ACT-247: attached items (helmet, shoulders, held weapons, shield) merged into an NPC's own model, for a renderer
that cannot attach one model to another (the offline scene engine draws every NPC as a doodad).

The Python twin of pane.html's mergeItemsM2 / mergeItemsSkin (ACF-216): each item mesh is appended to the body, moved
to the attachment point and bound to the attachment's bone, so it follows the body's animation exactly as the client's
bone x attachment matrix would move it. merge_m2() returns the grown .m2 and a plan; merge_skin() grows a .skin with
the same plan. MD20 v264 bodies and items (convert older items with lib.m2_tbc first).

What a merged item loses: its own animation (it is frozen in its stand pose), particles, ribbons and item-visual glows.

hand_items() holds the client's rules for what an NPC holds (CGUnit_C::AddHandItem, CCharacterComponent::AddHandItem).
"""
from __future__ import annotations

import struct

import numpy as np

SHIELD, HAND_R, HAND_L = 0, 1, 2
# Item.dbc sheath type -> (main hand, off hand) attachment (CCharacterComponent::GetSheatheLink); others are not drawn
SHEATHED = {1: (26, 27), 2: (30, 31), 3: (32, 33), 4: (28, 28)}
TWO_HAND_SUBCLASS = {1, 5, 6, 8, 10, 12, 17, 20}     # weapon in the main hand that hides an NPC's off hand item
INV_SHIELD, INV_THROWN, INV_RANGEDRIGHT = 14, 25, 26
FINGERS = {HAND_R: range(8, 13), HAND_L: range(13, 18)}     # key bone ids ComponentCloseFingers poses
HANDS_CLOSED = 15

#        header offset, entry size
_M2 = dict(vert=(0x3C, 48), blk=(0x78, 2), tex=(0x50, 16), tlk=(0x80, 2), mat=(0x70, 4), tu=(0x88, 2), tr=(0x90, 2),
           uv=(0x98, 2))
_SKIN = dict(vtx=(4, 2), idx=(12, 2), bon=(20, 4), sub=(28, 48), bat=(36, 24))


def hand_items(items: list[dict | None], sheath: int) -> list[dict]:
    """[{slot, a: attachment, folder, display}] an NPC shows. items = its three virtual items (main, off, ranged), each
    {display, class, subclass, inv, sheath} or None; sheath = UNIT_FIELD_BYTES_2 byte 0 (0 sheathed, 1 melee, 2 ranged)."""
    main, off, ranged = (list(items) + [None] * 3)[:3]
    out = []
    if sheath == 2 and ranged:       # both hands are cleared for the bow; melee items go to their sheaths
        right = ranged['inv'] in (INV_RANGEDRIGHT, INV_THROWN)
        out.append(dict(slot='Ranged', a=HAND_R if right else HAND_L, folder='weapon', display=ranged['display']))
    for k, it in enumerate((main, off)):
        if not it:
            continue
        if k == 1 and main and main['class'] == 2 and main['subclass'] in TWO_HAND_SUBCLASS:
            continue
        shield = k == 1 and it['inv'] == INV_SHIELD
        a = (SHIELD if shield else (HAND_R, HAND_L)[k]) if sheath == 1 else SHEATHED.get(it['sheath'], (None, None))[k]
        if a is None:
            continue
        out.append(dict(slot=('Main hand', 'Shield' if shield else 'Off hand')[k], a=a,
                        folder='shield' if shield else 'weapon', display=it['display']))
    return out


def _arr(b, at):
    return struct.unpack_from('<II', b, at)


def _raw(b, at, size):
    n, o = _arr(b, at)
    return bytes(b[o:o + n * size])


def attachments(m2: bytes) -> dict[int, tuple[int, tuple]]:
    """{attachment id: (bone, position)}"""
    n, o = _arr(m2, 0xF0)
    out = {}
    for i in range(n):
        aid, bone = struct.unpack_from('<IH', m2, o + 40 * i)
        out[aid] = (bone, struct.unpack_from('<3f', m2, o + 40 * i + 8))
    return out


def _stand_pose(item: bytes) -> bytes:
    """The item in the first frame of its own stand animation (an item with moving parts is not at rest there)."""
    from lib import rider
    ident = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    if all(np.allclose(m, ident, atol=1e-4) for m in rider.bone_matrices(item, 0)):
        return item
    return rider.bake_item(item, ident)


def _bones(m2: bytes) -> list[tuple[int, int, int]]:
    """[(key bone id, parent, name CRC)]"""
    n, o = _arr(m2, 0x2C)
    return [(struct.unpack_from('<i', m2, o + 88 * i)[0], struct.unpack_from('<h', m2, o + 88 * i + 8)[0],
             struct.unpack_from('<I', m2, o + 88 * i + 12)[0]) for i in range(n)]


def _collection_map(body: bytes, item: bytes) -> list[int]:
    """Collection bone -> body bone: same name CRC, else same key bone, else the nearest mapped ancestor
    (EquipExtension.cpp)."""
    crc, key = {}, {}
    for i, (k, _, c) in enumerate(_bones(body)):
        if c:
            crc.setdefault(c, i)
        if k >= 0:
            key.setdefault(k, i)
    cb = _bones(item)
    out = [crc[c] if c in crc else key.get(k, -1) if k >= 0 else -1 for k, _, c in cb]
    for i in range(len(cb)):
        j, guard = i, 0
        while out[i] < 0 and guard < 64:
            j, guard = cb[j][1], guard + 1
            if not 0 <= j < len(cb):
                break
            out[i] = out[j]
        out[i] = max(out[i], 0)
    return out


def close_fingers(m2: bytes, hands) -> bytes:
    """The fingers of each hand in `hands` (HAND_R / HAND_L) hold the HandsClosed pose in every stand animation, as
    the client poses them round an item: the finger bones' tracks for Stand point at the HandsClosed keys."""
    keys = {k for h in hands for k in FINGERS.get(h, ())}
    bones = _bones(m2)
    # a key bone's sequence also drives the bones below it
    sel = set()
    for i, (k, parent, _) in enumerate(bones):
        if k in keys or parent in sel:
            sel.add(i)
    n, o = _arr(m2, 0x1C)
    seqs = [struct.unpack_from('<HHIfI', m2, o + 64 * i) for i in range(n)]
    closed = next((i for i, s in enumerate(seqs) if s[0] == HANDS_CLOSED and s[4] & 0x20), None)
    stands = [i for i, s in enumerate(seqs) if s[0] == 0 and s[4] & 0x20]
    if not sel or closed is None:
        return m2
    out = bytearray(m2)
    bo = _arr(m2, 0x2C)[1]
    for b in sel:
        for tr in (16, 36, 56):
            at = bo + 88 * b + tr
            if struct.unpack_from('<h', m2, at + 2)[0] >= 0:      # global sequence: not per animation
                continue
            for arr in (at + 4, at + 12):
                cnt, ofs = _arr(m2, arr)
                if closed < cnt:
                    for s in stands:
                        if s < cnt:
                            out[ofs + 8 * s:ofs + 8 * s + 8] = m2[ofs + 8 * closed:ofs + 8 * closed + 8]
    return bytes(out)


def _append(buf: bytes, tables: dict, grow: dict, header: dict) -> bytearray:
    """buf + each grown table (old entries, then the new ones); the header arrays re-pointed."""
    out = bytearray(buf)
    for k, blocks in grow.items():
        if not blocks:
            continue
        at, size = tables[k]
        out += b'\0' * (-len(out) % 16)
        pos = len(out)
        new = _raw(buf, at, size) + b''.join(blocks)
        out += new
        struct.pack_into('<II', out, at, len(new) // size, pos)
        header[k] = pos
    return out


def merge_m2(body: bytes, items: list[dict]) -> tuple[bytes, list[dict], dict[int, str]]:
    """(m2, plan, {item index: why it was not merged}). items = [{a, m2, skin, tex, slot, col?}]: attachment id, model bytes, its 00.skin, the display
    texture (client path) for the item's type 2 texture, and for a wxl-equip-extension collection the geosets worn."""
    notes = {}
    if len(body) < 0x130 or body[:4] != b'MD20' or struct.unpack_from('<I', body, 4)[0] != 264:
        return body, [], {i: 'the NPC model is not an MD20 v264 file' for i in range(len(items))}
    att = attachments(body)
    grow = {k: [] for k in _M2}
    count = lambda k: _arr(body, _M2[k][0])[0] + sum(map(len, grow[k])) // _M2[k][1]
    names, plan, held = [], [], []
    for n, it in enumerate(items):
        col = it.get('col')
        bone, pos = (0, (0.0, 0.0, 0.0)) if col else att.get(it['a'], (None, None))
        if bone is None or bone > 255:
            notes[n] = f"the NPC model has no attachment {it['a']} (the client draws nothing there either)"
            continue
        im = it['m2'] if col else _stand_pose(it['m2'])
        vb = np.frombuffer(_raw(im, *_M2['vert']), np.uint8).reshape(-1, 48).copy()
        if count('vert') + len(vb) > 65535:
            notes[n] = 'over 65535 vertices'
            continue
        p = {k: count(k) for k in _M2}
        if col:
            bmap = np.array(_collection_map(body, im))
            if len(bmap) == 0 or bmap.max() > 255:
                notes[n] = 'collection bones do not map'
                continue
            vb[:, 16:20] = bmap[np.minimum(vb[:, 16:20], len(bmap) - 1)]
            lk = np.frombuffer(_raw(im, *_M2['blk']), '<u2')
            grow['blk'].append(bmap[np.minimum(lk, len(bmap) - 1)].astype('<u2').tobytes())
        else:
            xyz = vb[:, :12].copy().view('<f4') + np.array(pos, '<f4')
            vb[:, :12] = xyz.astype('<f4').view(np.uint8)
            vb[:, 12:20] = (255, 0, 0, 0, bone, 0, 0, 0)
            grow['blk'].append(struct.pack('<H', bone))
        grow['vert'].append(vb.tobytes())
        nt, ot = _arr(im, 0x50)
        rec = b''
        for i in range(nt):
            typ, flags, ln, no = struct.unpack_from('<IIII', im, ot + 16 * i)
            name = bytes(im[no:no + ln]).split(b'\0')[0] if ln else b''
            if typ == 2 and it.get('tex'):
                typ, name = 0, it['tex'].encode('latin1')
            if name:
                names.append((p['tex'] + i, name + b'\0'))
            rec += struct.pack('<IIII', typ, flags, 0, 0)
        grow['tex'].append(rec)
        shift = lambda k, d: np.where((v := np.frombuffer(_raw(im, *_M2[k]), '<i2').astype(int)) < 0, v,
                                      v + d).astype('<i2').tobytes()
        grow['tlk'].append(shift('tlk', p['tex']))
        grow['mat'].append(_raw(im, *_M2['mat']))
        grow['tu'].append(shift('tu', 0))
        # sized like the item's own lookups: the body's first weight track, no texture animation
        for k, v in (('tr', 0), ('uv', -1)):
            grow[k].append(struct.pack('<h', v) * max(1, _arr(im, _M2[k][0])[0]))
        plan.append(dict(skin=it['skin'], pos=pos, col=col, base=p))
        if it['a'] in FINGERS and not col:
            held.append(it['a'])
    if not plan:
        return body, [], notes
    where = {}
    out = _append(body, _M2, grow, where)
    out += b'\0' * (-len(out) % 16)
    for i, name in names:
        struct.pack_into('<II', out, where['tex'] + 16 * i + 8, len(name), len(out))
        out += name
    return close_fingers(bytes(out), held), plan, notes


def merge_skin(skin: bytes, plan: list[dict]) -> bytes:
    """The body's .skin with every merged item's triangles and batches (same plan as merge_m2)."""
    if not plan or skin[:4] != b'SKIN':
        return skin
    grow = {k: [] for k in _SKIN}
    n_vtx, n_idx, n_sub = (_arr(skin, _SKIN[k][0])[0] for k in ('vtx', 'idx', 'sub'))
    for p in plan:
        k, base = p['skin'], p['base']
        vtx = np.frombuffer(_raw(k, *_SKIN['vtx']), '<u2').astype(int)
        idx = np.frombuffer(_raw(k, *_SKIN['idx']), '<u2').astype(int)
        if n_vtx + len(vtx) > 65535:
            break
        grow['vtx'].append((vtx + base['vert']).astype('<u2').tobytes())
        grow['idx'].append((idx + n_vtx).astype('<u2').tobytes())
        # collection: its own per-vertex bone slots; attached item: every vertex -> slot 0 = the attachment bone
        grow['bon'].append(_raw(k, *_SKIN['bon']) if p['col'] else bytes(4 * len(vtx)))
        sub = bytearray(_raw(k, *_SKIN['sub']))
        for o in range(0, len(sub), 48):
            geo, level, v0, _, i0 = struct.unpack_from('<5H', sub, o)
            start = i0 + (level << 16) + n_idx
            struct.pack_into('<3H', sub, o, 0, start >> 16, v0 + n_vtx)      # geoset 0 = always shown
            struct.pack_into('<H', sub, o + 8, start & 0xFFFF)
            if p['col']:
                if geo and geo not in p['col']:
                    struct.pack_into('<H', sub, o + 10, 0)
                struct.pack_into('<H', sub, o + 14, struct.unpack_from('<H', sub, o + 14)[0] + base['blk'])
            else:
                struct.pack_into('<4H', sub, o + 12, 1, base['blk'], 1, 0)
            for at in (20, 32):       # the engine culls and sorts by these centres: move them with the vertices
                c = struct.unpack_from('<3f', sub, o + at)
                struct.pack_into('<3f', sub, o + at, *(a + b for a, b in zip(c, p['pos'])))
        grow['sub'].append(bytes(sub))
        bat = bytearray(_raw(k, *_SKIN['bat']))
        for o in range(0, len(bat), 24):
            for at, d in ((4, n_sub), (6, n_sub), (10, base['mat']), (16, base['tlk']), (18, base['tu']),
                          (20, base['tr']), (22, base['uv'])):
                struct.pack_into('<H', bat, o + at, (struct.unpack_from('<H', bat, o + at)[0] + d) & 0xFFFF)
            struct.pack_into('<h', bat, o + 8, -1)
        grow['bat'].append(bytes(bat))
        n_vtx, n_idx, n_sub = n_vtx + len(vtx), n_idx + len(idx), n_sub + len(sub) // 48
    return bytes(_append(skin, _SKIN, grow, {}))
