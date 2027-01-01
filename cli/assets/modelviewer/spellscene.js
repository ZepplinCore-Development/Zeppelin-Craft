// Spell scenes (ACT-216A). The engine draws one model per pane and has no call to place or move a second one, so a
// scene is ONE model built here: caster, target and missile merged into a v264 M2 whose single sequence is the whole
// loop. Every track of every part is re-timed onto that loop (global sequences too), and the missile's bones hang
// under a bone keyed along the flight path - ribbons and particles are emitted from bones, so its trail forms behind
// it as in game. pane.html loads it with ?spellscene=<spec>; spec fields are read in build().
//
// Rules from the client source (wowdecomp Unit_C::CreateMissile, Missile_C.cpp):
//   * flight time = distance from the caster's feet to the impact point / the spell's speed;
//   * the missile model plays animation 144 (Stand when it has none); a sequence with flag 1 is stretched to last
//     exactly the flight, any other runs at normal speed and repeats;
//   * +x of the model points along the path; it is scaled by SpellVisualEffectName.scale;
//   * attachments go through s_effectAttachmentIds; an attachment the target lacks becomes 15, else 19, else 3/4 of its
//     height; cast attachment -1 = where the cast animation's $CSS event sits, or offset from attachment 38.
// Limits: the shader has 220 bone matrices, so a part's mesh bones come first and its effect-only bones last.
(() => {
const EFFECT_ATTACH = [20, 34, 19, 21, 22, 17, 23, 24, 25, 15, 16, 37, 38, 22, 47, 48];
const IN_FLIGHT = 144, LEAD = 300;                     // ms before the missile leaves
const WHITE = 'zepviewer/solidwhite.blp';

class Out {                                            // a growing file; every block 16-aligned
  constructor(size) { this.buf = new ArrayBuffer(Math.max(size, 1 << 16)); this.len = 0; }
  put(u8) {
    const at = (this.len + 15) & ~15, need = at + u8.byteLength;
    if (need > this.buf.byteLength) { const n = new ArrayBuffer(Math.max(need, 2 * this.buf.byteLength)); new Uint8Array(n).set(new Uint8Array(this.buf, 0, this.len)); this.buf = n; }
    new Uint8Array(this.buf).set(u8, at); this.len = need;
    return at;
  }
  get dv() { return new DataView(this.buf); }
  done() { return this.buf.slice(0, (this.len + 15) & ~15); }
}
const bytesOf = (T, a) => new Uint8Array(new T(a).buffer);
const f32s = (a) => bytesOf(Float32Array, a), u32s = (a) => bytesOf(Uint32Array, a), i16s = (a) => bytesOf(Int16Array, a);
// M2CompQuat
const quat = (x, y, z, w) => i16s([x, y, z, w].map(v => { const k = Math.round(v * 32767); return k > 0 ? k - 32768 : k + 32767; }));

class Part {
  constructor(m2, skin) {
    this.m2 = m2; this.skin = skin; this.dv = new DataView(m2); this.len = m2.byteLength;
    if (this.len < 0x130 || this.u32(0) !== 0x3032444D || this.u32(4) !== 264) throw new Error('not a 3.3.5 model');
  }
  u32(o) { return this.dv.getUint32(o, true); }
  i16(o) { return this.dv.getInt16(o, true); }
  f32(o) { return this.dv.getFloat32(o, true); }
  arr(at) { return [this.u32(at), this.u32(at + 4)]; }
  bytes(o, n) { return new Uint8Array(this.m2, o, n).slice(); }
  // sequence index for an animation: its keys must be in the file (flag 0x20), else Stand, else the first that is
  seq(anim) {
    const [n, o] = this.arr(0x1C), all = Array.from({ length: n }, (_, i) => ({ i, id: this.dv.getUint16(o + 64 * i, true), ms: this.u32(o + 64 * i + 4), flags: this.u32(o + 64 * i + 12) })).filter(s => s.flags & 0x20);
    return all.find(s => s.id === anim) || all.find(s => s.id === 0) || all[0] || { i: 0, id: 0, ms: 0, flags: 0 };
  }
  attach(id) {
    const [n, o] = this.arr(0xF0);
    for (let i = 0; i < n; i++) if (this.u32(o + 40 * i) === id) return [0, 1, 2].map(k => this.f32(o + 40 * i + 8 + 4 * k));
    return null;
  }
  event(name) {
    const [n, o] = this.arr(0x100);
    for (let i = 0; i < n; i++) if (String.fromCharCode(...new Uint8Array(this.m2, o + 36 * i, 4)) === name) return [0, 1, 2].map(k => this.f32(o + 36 * i + 12 + 4 * k));
    return null;
  }
  // keys of an M2Track in the played sequence -> { interp, period, keys: [[ms, bytes]] }
  track(t, size, seq) {
    const gs = this.i16(t + 2), [nT, oT] = this.arr(t + 4), [nV, oV] = this.arr(t + 12);
    const out = { interp: this.i16(t) ? 1 : 0, period: 0, global: gs >= 0, keys: [] };
    const s = gs >= 0 ? 0 : seq.i < nV ? seq.i : 0;
    if (!nV || !nT || oV + 8 * s + 8 > this.len || oT + 8 * s + 8 > this.len) return out;
    const [cT, kT] = this.arr(oT + 8 * s), [cV, kV] = this.arr(oV + 8 * s), c = Math.min(cT, cV);
    if (!c || kT + 4 * c > this.len || kV + size * c > this.len) return out;
    for (let i = 0; i < c; i++) out.keys.push([this.u32(kT + 4 * i), this.bytes(kV + size * i, size)]);
    const [nG, oG] = this.arr(0x14);
    out.period = Math.max(gs >= 0 ? (gs < nG ? this.u32(oG + 4 * gs) : 0) : seq.ms, out.keys[c - 1][0]);
    return out;
  }
}

// one source track -> keys on the loop. win: { from, to, rate } = when the part plays. gate (a value's bytes) is set
// outside that window, with no ramp into it.
function onLoop(tr, win, loop, gate, dflt) {
  let keys = [];
  if (!tr.keys.length) keys = gate ? [[win.from, dflt]] : [];
  else if (tr.keys.length === 1 || !(tr.period > 0)) keys = [[win.from, tr.keys[0][1]]];
  else {
    const rate = tr.global ? 1 : win.rate, step = tr.period / rate;
    for (let at = win.from; at < win.to; at += step) {
      for (const [ms, v] of tr.keys) keys.push([at + ms / rate, v]);
      if (tr.keys[tr.keys.length - 1][0] < tr.period) keys.push([at + step - 1, tr.keys[tr.keys.length - 1][1]]);   // held to the end
    }
    const next = keys.findIndex(k => k[0] > win.to);
    if (next > 0) {                                      // stop at the window's end, on the value it has there
      const [a, b] = [keys[next - 1], keys[next]];
      keys = keys.slice(0, next).concat([[win.to, tr.interp && b[0] - win.to < win.to - a[0] ? b[1] : a[1]]]);
    }
  }
  if (gate) {
    const last = keys[keys.length - 1][1];
    if (win.from > 0) keys = [[0, gate], [win.from - 1, gate], ...keys];
    if (win.to < loop) keys.push([win.to, last], [win.to + 1, gate], [loop, gate]);
  }
  const out = [];
  for (const [ms, v] of keys) {
    let t = Math.round(ms);
    if (out.length && t <= out[out.length - 1][0]) t = out[out.length - 1][0] + 1;
    if (t <= loop) out.push([t, v]);
  }
  return out;
}
function writeTrack(out, at, interp, keys) {             // the 20-byte M2Track at `at` of the output
  let t = 0, v = 0;
  if (keys.length) {
    const val = new Uint8Array(keys.length * keys[0][1].length);
    keys.forEach(([, b], i) => val.set(b, i * b.length));
    const oT = out.put(u32s(keys.map(k => k[0]))), oV = out.put(val);
    t = out.put(u32s([keys.length, oT])); v = out.put(u32s([keys.length, oV]));
  }
  const dv = out.dv, n = keys.length ? 1 : 0;
  dv.setUint16(at, interp, true); dv.setInt16(at + 2, -1, true);
  dv.setUint32(at + 4, n, true); dv.setUint32(at + 8, t, true); dv.setUint32(at + 12, n, true); dv.setUint32(at + 16, v, true);
}

const BONE_TRACKS = [[16, 12], [36, 8], [56, 12]];
const PARTICLE_TRACKS = [52, 72, 92, 112, 132, 152, 176, 200, 220, 240].map(o => [o, 4]);
const PARTICLE_ARRAYS = [24, 32, 260, 268, 276, 284, 292, 300, 316, 324, 332, 340, 448];   // {count, offset} pairs inside the record
const RIBBON_TRACKS = [[36, 12], [56, 2], [76, 4], [96, 4], [132, 2]];
const ONE16 = i16s([32767]), ZERO16 = i16s([0]), ON = new Uint8Array([1]), OFF = new Uint8Array([0]);

// parts: [{ part, seq, win, gated, tex: {type: path}, bones: [{t, r, s}] keys of its placement }]
function merge(parts, loop, box) {
  const out = new Out(parts.reduce((n, p) => n + p.part.len, 1 << 20));
  out.put(new Uint8Array(0x130));
  const T = { bone: [], vert: [], blk: [], color: [], tex: [], weight: [], uvt: [], mat: [], tlk: [], tu: [], tr: [], uv: [], rib: [], par: [] };
  const n = { bone: 0, vert: 0, blk: 0, color: 0, tex: 0, weight: 0, uvt: 0, mat: 0, tlk: 0, tu: 0, tr: 0, uv: 0, rib: 0, par: 0 };
  const SIZE = { bone: 88, vert: 48, blk: 2, color: 40, tex: 16, weight: 20, uvt: 60, mat: 4, tlk: 2, tu: 2, tr: 2, uv: 2, rib: 176, par: 476 };
  const late = [];                                       // tracks are written once the tables have their place
  const add = (k, rec, fill) => { T[k].push(rec); n[k] += rec.length / SIZE[k]; if (fill) late.push([k, T[k].length - 1, fill]); return n[k] - rec.length / SIZE[k]; };
  const rec = (size, set) => { const b = new Uint8Array(size); set(new DataView(b.buffer)); return b; };
  const embedded = new Map();
  const S = { vtx: [], idx: [], bon: [], sub: [], bat: [], nv: 0, ni: 0 };

  const placeBone = (p, scaled) => add('bone', rec(88, d => { d.setInt32(0, -1, true); d.setUint32(4, 0x200, true); d.setInt16(8, -1, true); }), at => {     // 0x200: has transforms
    writeTrack(out, at + 16, 1, p.place.t); writeTrack(out, at + 36, 1, p.place.r); writeTrack(out, at + 56, 0, scaled ? p.place.gatedScale : p.place.s);
  });
  const addBones = (p, scaled) => {
    const m = p.part, [nB, oB] = m.arr(0x2C), root = placeBone(p, scaled), base = n.bone;
    for (let i = 0; i < nB; i++) {
      const o = oB + 88 * i, b = m.bytes(o, 88), d = new DataView(b.buffer), par = d.getInt16(8, true);
      d.setInt32(0, -1, true); d.setInt16(8, par < 0 ? root : base + par, true);
      add('bone', b, at => BONE_TRACKS.forEach(([k, size]) => { const tr = m.track(o + k, size, p.seq); writeTrack(out, at + k, tr.interp, onLoop(tr, p.win, loop)); }));
    }
    return base;
  };
  parts.forEach(p => { p.meshBone = addBones(p, true); p.fxBone = p.meshBone; });
  parts.forEach(p => { const m = p.part; if (p.place.gatedScale !== p.place.s && (m.u32(0x128) || m.u32(0x120))) p.fxBone = addBones(p, false); });

  for (const p of parts) {
    const m = p.part, g = p.gated;
    if (!embedded.has(m.m2)) embedded.set(m.m2, out.put(new Uint8Array(m.m2)));
    const home = embedded.get(m.m2);
    const [nV, oV] = m.arr(0x3C), vb = m.bytes(oV, 48 * nV);
    for (let i = 0; i < nV; i++) for (let k = 0; k < 4; k++) vb[48 * i + 16 + k] += vb[48 * i + 12 + k] || !k ? p.meshBone : 0;
    const vBase = add('vert', vb);
    const shift = (at, by, pad, keepNeg) => {            // a lookup table moved to the merged tables, with spare entries behind it
      const [c, o] = m.arr(at);
      return i16s([...Array.from({ length: c }, (_, i) => { const v = m.i16(o + 2 * i); return keepNeg && v < 0 ? v : v + by; }), ...pad]);
    };
    const blk = add('blk', shift(0x78, p.meshBone, [p.meshBone]));
    // textures: a slot the display fills gets the scene's file, one nobody fills gets white
    const [nT, oT] = m.arr(0x50), texBase = n.tex;
    for (let i = 0; i < nT; i++) {
      const type = m.u32(oT + 16 * i), ln = m.u32(oT + 16 * i + 8), no = m.u32(oT + 16 * i + 12);
      const own = type === 0 && ln > 1 ? new TextDecoder('latin1').decode(new Uint8Array(m.m2, no, ln)).replace(/\0.*$/s, '') : '';
      const name = new TextEncoder().encode((own || p.tex[type] || WHITE) + '\0'), flags = m.u32(oT + 16 * i + 4);
      add('tex', rec(16, d => { d.setUint32(4, flags, true); d.setUint32(8, name.length, true); }), at => { const o = out.put(name); out.dv.setUint32(at + 12, o, true); });
    }
    const [nM, oM] = m.arr(0x70), matBase = add('mat', m.bytes(oM, 4 * nM));
    const tlk = add('tlk', shift(0x80, texBase, [texBase], true)), tu = add('tu', shift(0x88, 0, [0], true));
    const [nC, oC] = m.arr(0x48), colBase = n.color;
    for (let i = 0; i < nC; i++) add('color', new Uint8Array(40), at => [[0, 12], [20, 2]].forEach(([k, size]) => { const tr = m.track(oC + 40 * i + k, size, p.seq); writeTrack(out, at + k, tr.interp, onLoop(tr, p.win, loop)); }));
    const weight = (read) => add('weight', new Uint8Array(20), at => { const tr = read(); writeTrack(out, at, tr.interp, onLoop(tr, p.win, loop, g && ZERO16, ONE16)); });
    const shown = weight(() => ({ interp: 0, keys: g ? [] : [[0, ONE16]] }));          // a batch without a weight of its own
    const [nW, oW] = m.arr(0x58), wBase = n.weight;
    for (let i = 0; i < nW; i++) weight(() => m.track(oW + 20 * i, 2, p.seq));
    const [nWl, oWl] = m.arr(0x90);
    const tr = add('tr', i16s([...Array.from({ length: nWl }, (_, i) => { const v = m.i16(oWl + 2 * i); return v >= 0 && v < nW ? wBase + v : shown; }), shown, shown, shown]));
    const [nU, oU] = m.arr(0x60), uBase = n.uvt;
    for (let i = 0; i < nU; i++) add('uvt', new Uint8Array(60), at => [[0, 12], [20, 16], [40, 12]].forEach(([k, size]) => { const t = m.track(oU + 60 * i + k, size, p.seq); writeTrack(out, at + k, t.interp, onLoop(t, p.win, loop)); }));
    const uv = add('uv', shift(0x98, uBase, [-1, -1], true));
    const emit = (at, o, tracks, on) => {
      tracks.forEach(([k, size]) => { const t = m.track(o + k, size, p.seq); writeTrack(out, at + k, t.interp, onLoop(t, p.win, loop)); });
      const t = m.track(o + on, 1, p.seq); writeTrack(out, at + on, 0, onLoop(t, p.win, loop, g && OFF, ON));
    };
    const [nP, oP] = m.arr(0x128);
    for (let i = 0; i < nP; i++) {
      const o = oP + 476 * i, b = m.bytes(o, 476), d = new DataView(b.buffer);
      d.setUint16(20, d.getUint16(20, true) + p.fxBone, true); d.setUint16(22, d.getUint16(22, true) + texBase, true);
      PARTICLE_ARRAYS.forEach(k => { if (d.getUint32(k, true)) d.setUint32(k + 4, d.getUint32(k + 4, true) + home, true); });
      add('par', b, at => emit(at, o, PARTICLE_TRACKS, 456));
    }
    const [nR, oR] = m.arr(0x120);
    for (let i = 0; i < nR; i++) {
      const o = oR + 176 * i, b = m.bytes(o, 176), d = new DataView(b.buffer);
      d.setUint32(4, d.getUint32(4, true) + p.fxBone, true);
      add('rib', b, at => {
        [[20, texBase], [28, matBase]].forEach(([k, by]) => { const [c, a] = m.arr(o + k), at2 = out.put(i16s(Array.from({ length: c }, (_, j) => m.i16(a + 2 * j) + by))); out.dv.setUint32(at + k + 4, at2, true); });
        emit(at, o, RIBBON_TRACKS, 152);
      });
    }
    // the first .skin, its batches already turned into what the client draws (pane.html fixLegacySkin)
    const k = new DataView(p.part.skin), ka = (at) => [k.getUint32(at, true), k.getUint32(at + 4, true)];
    const [iv, ov] = ka(4), [ii, oi] = ka(12), [, ob] = ka(20), [is, os] = ka(28), [ib, obt] = ka(36);
    for (let i = 0; i < iv; i++) S.vtx.push(vBase + k.getUint16(ov + 2 * i, true));
    for (let i = 0; i < ii; i++) S.idx.push(S.nv + k.getUint16(oi + 2 * i, true));
    S.bon.push(new Uint8Array(p.part.skin, ob, 4 * iv));
    const subBase = S.sub.length;
    for (let i = 0; i < is; i++) {
      const b = new Uint8Array(p.part.skin, os + 48 * i, 48).slice(), d = new DataView(b.buffer), u = (o) => d.getUint16(o, true), set = (o, v) => d.setUint16(o, v, true);
      const start = u(8) + u(2) * 65536 + S.ni;
      set(0, 0); set(2, start >>> 16); set(8, start & 0xFFFF); set(4, u(4) + S.nv); set(14, u(14) + blk); set(18, u(18) + p.meshBone);
      S.sub.push(b);
    }
    for (let i = 0; i < ib; i++) {
      const b = new Uint8Array(p.part.skin, obt + 24 * i, 24).slice(), d = new DataView(b.buffer), up = (o, by) => d.setUint16(o, d.getUint16(o, true) + by, true);
      const w = d.getUint16(20, true), c = d.getInt16(8, true);
      up(4, subBase); up(6, subBase); if (c >= 0) d.setInt16(8, c + colBase, true);
      up(10, matBase); up(16, tlk); up(18, tu); d.setUint16(20, tr + Math.min(w, nWl), true); up(22, uv);
      S.bat.push(b);
    }
    S.nv += iv; S.ni += ii;
  }

  const join = (list) => { const b = new Uint8Array(list.reduce((c, x) => c + x.length, 0)); let o = 0; list.forEach(x => { b.set(x, o); o += x.length; }); return b; };
  const head = [[0x2C, 'bone'], [0x3C, 'vert'], [0x48, 'color'], [0x50, 'tex'], [0x58, 'weight'], [0x60, 'uvt'], [0x70, 'mat'], [0x78, 'blk'], [0x80, 'tlk'], [0x88, 'tu'], [0x90, 'tr'], [0x98, 'uv'], [0x120, 'rib'], [0x128, 'par']];
  const base = {};
  const set32 = (o, v) => out.dv.setUint32(o, v, true);
  set32(0, 0x3032444D); set32(4, 264); set32(0x44, 1);
  const name = out.put(new TextEncoder().encode('SpellScene\0')); set32(8, 11); set32(12, name);
  head.forEach(([at, k]) => { base[k] = n[k] ? out.put(join(T[k])) : 0; set32(at, n[k]); set32(at + 4, base[k]); });
  late.forEach(([k, i, fill]) => { let o = base[k]; for (let j = 0; j < i; j++) o += T[k][j].length; fill(o); });
  const bounds = [...box.lo, ...box.hi, Math.hypot(...box.hi.map((v, i) => v - box.lo[i])) / 2];
  const seq = out.put(rec(64, d => { d.setUint32(4, loop, true); d.setUint32(12, 0x20, true); d.setInt16(16, 32767, true); bounds.forEach((v, i) => d.setFloat32(32 + 4 * i, v, true)); d.setInt16(60, -1, true); }));
  const look = out.put(i16s([0]));
  set32(0x1C, 1); set32(0x20, seq); set32(0x24, 1); set32(0x28, look);
  bounds.forEach((v, i) => { out.dv.setFloat32(0xA0 + 4 * i, v, true); out.dv.setFloat32(0xBC + 4 * i, v, true); });

  const sk = new Out(1 << 18); sk.put(new Uint8Array(48));
  const tab = [[4, bytesOf(Uint16Array, S.vtx), S.vtx.length], [12, bytesOf(Uint16Array, S.idx), S.idx.length], [20, join(S.bon), S.nv], [28, join(S.sub), S.sub.length], [36, join(S.bat), S.bat.length]];
  sk.dv.setUint32(0, 0x4E494B53, true); sk.dv.setUint32(44, 256, true);
  tab.forEach(([at, b, c]) => { const o = sk.put(b); sk.dv.setUint32(at, c, true); sk.dv.setUint32(at + 4, o, true); });
  return { m2: out.done(), skin: sk.done(), bones: n.bone, meshBones: parts.reduce((m, p) => Math.max(m, p.meshBone + p.part.u32(0x2C)), 0) };
}

// How long what the missile left behind stays on screen: the longest particle life and ribbon edge, in ms.
function afterglow(m, seq) {
  let s = 0.3;
  const [nP, oP] = m.arr(0x128), [nR, oR] = m.arr(0x120);
  for (let i = 0; i < nP; i++) m.track(oP + 476 * i + 152, 4, seq).keys.forEach(([, b]) => { s = Math.max(s, new DataView(b.buffer).getFloat32(0, true) + Math.abs(m.f32(oP + 476 * i + 172))); });
  for (let i = 0; i < nR; i++) s = Math.max(s, m.f32(oR + 176 * i + 120));
  return 1000 * Math.min(s, 4);
}

// spec: { missile, actor: model paths, skins: [caster's, target's texture], dist, speed, scale, attach, dest, raw,
//         cast: [x, y, z], impact: [x, y, z] }; load(path) -> ArrayBuffer | null; fixSkin(skin, m2, sequence index)
async function build(spec, load, fixSkin) {
  const model = async (path) => {
    const [m2, skin] = await Promise.all([load(path), load(path.replace(/\.m2$/, '00.skin'))]);
    if (!m2 || !skin) throw new Error(`no stock file for ${path}`);
    return new Part(m2, skin);
  };
  const [man, mis] = await Promise.all([model(spec.actor), model(spec.missile)]);
  const stand = man.seq(0), fly = mis.seq(IN_FLIGHT);
  const fixed = (m, seq) => { const p = Object.create(m); p.skin = fixSkin(m.skin.slice(0), m.m2, seq.i); return p; };
  const plus = (a, b) => a.map((v, i) => v + b[i]), id = (k) => spec.raw ? k : EFFECT_ATTACH[k];
  const off = [spec.cast[0], -spec.cast[1], spec.cast[2]], hit = [spec.impact[0], -spec.impact[1], spec.impact[2]];
  const half = spec.dist / 2, height = man.f32(0xB4);
  // the scene is centred on 0: the caster at -half looks along +x, the target at +half looks back
  const from = spec.attach >= 0 ? man.attach(id(spec.attach)) : off.some(Boolean) ? man.attach(38) || [0, 0, 0] : null;
  const src = plus(from ? plus(from, off) : man.event('$CSS') || [0, 0, 0.75 * height], [-half, 0, 0]);
  const at = plus(man.attach(id(spec.dest)) || man.attach(15) || man.attach(19) || [0, 0, 0.75 * height], hit);
  const dst = [half - at[0], -at[1], at[2]];
  const flight = Math.max(50, 1000 * Math.hypot(dst[0] + half, dst[1], dst[2]) / spec.speed);
  const win = { from: LEAD, to: Math.round(LEAD + flight), rate: fly.flags & 1 && fly.ms ? fly.ms / flight : 1 };
  // whole idle cycles, so the stand-ins do not jump when the loop starts over
  const need = win.to + afterglow(mis, fly) + 200, loop = Math.ceil(need / stand.ms) * stand.ms;
  const d = dst.map((v, i) => v - src[i]), yaw = Math.atan2(d[1], d[0]) / 2, pit = -Math.atan2(d[2], Math.hypot(d[0], d[1])) / 2;
  const turn = quat(-Math.sin(yaw) * Math.sin(pit), Math.cos(yaw) * Math.sin(pit), Math.sin(yaw) * Math.cos(pit), Math.cos(yaw) * Math.cos(pit));
  const still = (x, r) => { const s = [[0, f32s([1, 1, 1])]]; return { t: [[0, f32s([x, 0, 0])]], r: [[0, r]], s, gatedScale: s }; };
  const sc = f32s([spec.scale, spec.scale, spec.scale]), none = f32s([0, 0, 0]), A = f32s(src), B = f32s(dst);
  const path = { t: [[0, A], [win.from, A], [win.to, B], [loop, B]], r: [[0, turn]], s: [[0, sc]],
    gatedScale: [[0, none], [win.from, sc], [win.to, none]] };
  const all = { from: 0, to: loop, rate: 1 }, body = fixed(man, stand);
  const out = merge([
    { part: body, seq: stand, win: all, gated: false, tex: { 11: spec.skins[0] }, place: still(-half, quat(0, 0, 0, 1)) },
    { part: body, seq: stand, win: all, gated: false, tex: { 11: spec.skins[1] }, place: still(half, quat(0, 0, 1, 0)) },
    { part: fixed(mis, fly), seq: fly, win, gated: true, tex: {}, place: path },
  ], loop, { lo: [-half - 2, -2, 0], hi: [half + 2, 2, 2.6] });
  return { ...out, loop, flight: Math.round(flight), anim: fly.id };
}
window.mvSpellScene = { build };
})();
