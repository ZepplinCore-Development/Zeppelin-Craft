// Spell scenes (ACT-216A). The engine draws one model per pane and has no call to place or move a second one, so a
// scene is ONE model built here: caster, target, missile and every cast / impact effect merged into a v264 M2 whose
// single sequence is the whole loop. Every track of every part is re-timed onto that loop (global sequences too). The
// missile's bones hang under a bone keyed along the flight path, an effect's under the bone of the stand-in's
// attachment - ribbons and particles are emitted from bones, so trails form and hand effects follow the hands as in
// game. pane.html loads it with ?spellscene=<spec>; spec fields are read in build().
//
// Rules from the client source (wowdecomp Unit_C::CreateMissile, Missile_C.cpp, Object_C::PlaySpellVisualKit, Effect_C.cpp):
//   * precast kit: its animation and effects repeat until the cast ends; cast kit: both play once, at the cast;
//   * the missile leaves at the cast animation's $CSL / $CSR / $CST event (RELEASE), at once without an animation;
//   * impact kit (the target's own, else the common one): once, on arrival; at the cast when the spell has no speed.
//     A hit by a missile also plays the wound animation;
//   * an effect played once runs animation 0, then 159 (Decay) when it has one; emitters stop, live particles stay;
//   * area kits stand on the ground at the destination (here the target's feet), facing as the caster does;
//   * flight time = distance from the caster's feet to the impact point / the spell's speed;
//   * the missile model plays animation 144 (Stand when it has none); a sequence with flag 1 is stretched to last
//     exactly the flight, any other runs at normal speed and repeats;
//   * +x of the model points along the path; it is scaled by SpellVisualEffectName.scale;
//   * attachments go through s_effectAttachmentIds; an attachment the target lacks becomes 15, else 19, else 3/4 of its
//     height; cast attachment -1 = where the event sits, or offset from attachment 38.
// Limits: the shader has 220 bone matrices, so the bones meshes need come first and effect-only bones last.
(() => {
const EFFECT_ATTACH = [20, 34, 19, 21, 22, 17, 23, 24, 25, 15, 16, 37, 38, 22, 47, 48];
const IN_FLIGHT = 144, DECAY = 159, WOUND = 8, CRIT = 10, CHEST = 34;
const MAX_BONES = 220;
const LEAD = 300, BLEND = 150, LONGEST = 10000;        // ms: before anything happens, the client's blend between animations, the most shown of one effect
// when the missile leaves, ms into the cast animation: the events of the human male player model (the stand-in has none)
const RELEASE = { 16: 300, 17: 400, 18: 533, 19: 567, 46: 100, 53: 200, 54: 300, 57: 500, 58: 900, 59: 267, 85: 300, 87: 534, 88: 533, 95: 266, 107: 167, 118: 333, 181: 167 };
const FROM_HAND = { 46: 22, 53: 21, 107: 22 };         // and the hand it leaves from; any other: in front of the chest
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

const unq = (b) => { const d = new DataView(b.buffer, b.byteOffset); return [0, 1, 2, 3].map(i => { const v = d.getInt16(2 * i, true); return (v < 0 ? v + 32768 : v - 32767) / 32767; }); };
const turnBy = (q, v) => {                              // v turned by the quaternion q
  const [x, y, z, w] = q, c = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const t = c([x, y, z], v).map(k => 2 * k), u = c([x, y, z], t);
  return v.map((k, i) => k + w * t[i] + u[i]);
};
// a value between two keys; by size: 12 and 4 = floats, 16 = float quaternion, 8 = M2CompQuat, 2 = int16, 1 = a switch
function between(a, b, k) {
  const n = a.length;
  if (n === 1 || k <= 0) return a;
  if (n === 2) return i16s([0].map(() => { const g = (x) => new DataView(x.buffer, x.byteOffset).getInt16(0, true); return Math.round(g(a) + (g(b) - g(a)) * k); }));
  const fl = (x) => { const d = new DataView(x.buffer, x.byteOffset); return Array.from({ length: n / 4 }, (_, i) => d.getFloat32(4 * i, true)); };
  const p = n === 8 ? unq(a) : fl(a), q = n === 8 ? unq(b) : fl(b), flip = n !== 12 && n !== 4 && p.reduce((s, v, i) => s + v * q[i], 0) < 0 ? -1 : 1;
  let r = p.map((v, i) => v + (flip * q[i] - v) * k);
  if (n === 8 || n === 16) { const l = Math.hypot(...r) || 1; r = r.map(v => v / l); }
  return n === 8 ? quat(...r) : f32s(r);
}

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
  // the sequences whose keys are in the file (flag 0x20)
  get seqs() {
    const [n, o] = this.arr(0x1C);
    return Array.from({ length: n }, (_, i) => ({ i, id: this.dv.getUint16(o + 64 * i, true), ms: this.u32(o + 64 * i + 4), flags: this.u32(o + 64 * i + 12) })).filter(s => s.flags & 0x20);
  }
  has(anim) { return this.seqs.find(s => s.id === anim); }
  // the sequence for an animation, else Stand, else the first that is there
  seq(anim) { const all = this.seqs; return all.find(s => s.id === anim) || all.find(s => s.id === 0) || all[0] || { i: 0, id: 0, ms: 0, flags: 0 }; }
  // { bone, at } of an attachment. The stand-in has no 34 (chest), which most impacts use: halfway between 15 and 16.
  held(id) {
    const [n, o] = this.arr(0xF0);
    for (let i = 0; i < n; i++) if (this.u32(o + 40 * i) === id) return { bone: this.dv.getUint16(o + 40 * i + 4, true), at: [0, 1, 2].map(k => this.f32(o + 40 * i + 8 + 4 * k)) };
    const a = id === CHEST && this.held(15), b = a && this.held(16);
    return b ? { bone: a.bone, at: a.at.map((v, i) => (v + b.at[i]) / 2) } : null;
  }
  attach(id) { const h = id === CHEST ? null : this.held(id); return h && h.at; }
  // where a point held by a bone is, ms into a sequence
  pose(h, seq, ms) {
    const [nB, oB] = this.arr(0x2C);
    let p = h.at;
    for (let b = h.bone, n = 0; b >= 0 && b < nB && n < nB; n++) {
      const o = oB + 88 * b, piv = [0, 1, 2].map(k => this.f32(o + 76 + 4 * k));
      const get = (k, size) => { const tr = this.track(o + k, size, seq); return tr.keys.length ? sample(tr.keys, tr.period ? ms % tr.period : 0, tr.interp) : null; };
      const fl = (v) => [0, 1, 2].map(i => new DataView(v.buffer, v.byteOffset).getFloat32(4 * i, true)), t = get(16, 12), r = get(36, 8), s = get(56, 12);
      p = p.map((v, i) => v - piv[i]);
      if (s) { const k = fl(s); p = p.map((v, i) => v * k[i]); }
      if (r) p = turnBy(unq(r), p);
      p = p.map((v, i) => v + piv[i]);
      if (t) { const k = fl(t); p = p.map((v, i) => v + k[i]); }
      b = this.i16(o + 8);
    }
    return p;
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

function sample(keys, t, interp) {
  const i = keys.findIndex(k => k[0] > t);
  if (i < 0) return keys[keys.length - 1][1];
  if (i === 0) return keys[0][1];
  const [a, b] = [keys[i - 1], keys[i]];
  return interp ? between(a[1], b[1], (t - a[0]) / (b[0] - a[0])) : a[1];
}
// keys of one track from `from` to `to`; its sequence started at `origin`, runs at `rate` and repeats
function play(tr, from, to, origin, rate) {
  if (tr.keys.length === 1 || !(tr.period > 0)) return [[from, tr.keys[0][1]], [to, tr.keys[0][1]]];
  const step = tr.period / rate, end = tr.keys[tr.keys.length - 1], keys = [];
  for (let at = origin + Math.floor((from - origin) / step) * step; at < to; at += step) {
    for (const [ms, v] of tr.keys) keys.push([at + ms / rate, v]);
    if (end[0] < tr.period) keys.push([at + step - 1, end[1]]);                     // held to the end
  }
  return [[from, sample(keys, from, tr.interp)], ...keys.filter(k => k[0] > from && k[0] < to), [to, sample(keys, to - 0.5, tr.interp)]];
}
// One source track of a part -> { interp, keys } on the loop. p.segs: [{ seq, from, to, origin, rate }] = what the part
// plays, without gaps; p.blend = ms to change from one into the next. gate (a value's bytes) is set before the first
// and after the last, with no ramp into it. dflt = the value where a sequence has no keys.
function onLoop(p, at, size, loop, dflt, gate) {
  const trs = p.segs.map(s => p.part.track(at, size, s.seq)), first = p.segs[0].from, last = p.segs[p.segs.length - 1].to, interp = trs[0].interp;
  let keys = [];
  if (trs[0].global) keys = trs[0].keys.length ? play(trs[0], first, last, first, 1) : [];
  else if (trs.some(t => t.keys.length)) trs.forEach((tr, i) => {
    const s = p.segs[i], from = i ? Math.min(s.from + p.blend, s.to) : s.from;
    keys.push(...(tr.keys.length ? play(tr, from, s.to, s.origin, s.rate) : [[from, dflt], [s.to, dflt]]));
  });
  const same = (a, b) => a.every((v, i) => v === b[i]);
  if (keys.length && keys.every(k => same(k[1], keys[0][1]))) keys = [keys[0]];
  if (gate) {
    if (!keys.length) keys = [[first, dflt]];
    const end = keys[keys.length - 1][1];
    if (first > 0) keys = [[0, gate], [first - 1, gate], ...keys];
    if (last < loop) keys.push([last, end], [last + 1, gate], [loop, gate]);
  }
  const out = [];
  for (const [ms, v] of keys) {
    let t = Math.round(ms);
    if (out.length && t <= out[out.length - 1][0]) t = out[out.length - 1][0] + 1;
    if (t <= loop) out.push([t, v]);
  }
  return { interp, keys: out };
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
const NONE3 = f32s([0, 0, 0]), ONE3 = f32s([1, 1, 1]);
const DFLT = { 12: NONE3, 8: quat(0, 0, 0, 1), 16: f32s([0, 0, 0, 1]), 4: f32s([0]), 2: ZERO16, 1: ON };

// parts: [{ part, segs, blend, gated, tex: {type: path}, place: {t, r, s, gatedScale} = keys of its placement,
//   on: { p: an earlier part, bone: its bone, absent = the part's own placement } }]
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

  const write = (at, tr) => writeTrack(out, at, tr.interp, tr.keys);
  const placeBone = (p, scaled) => { const par = !p.on ? -1 : p.on.bone === undefined ? p.on.p.root : p.on.p.bones[p.on.bone];
    return add('bone', rec(88, d => { d.setInt32(0, -1, true); d.setUint32(4, 0x200, true); d.setInt16(8, par, true); }), at => {     // 0x200: has transforms
      writeTrack(out, at + 16, 1, p.place.t); writeTrack(out, at + 36, 1, p.place.r); writeTrack(out, at + 56, 0, scaled ? p.place.gatedScale : p.place.s);
    }); };
  // copies bone i of a part, its parents first, under `root`; map = source bone -> bone of the scene
  const addBone = (p, i, map, root) => {
    if (map[i] !== undefined) return map[i];
    const m = p.part, [nB, oB] = m.arr(0x2C), o = oB + 88 * i, b = m.bytes(o, 88), d = new DataView(b.buffer), par = d.getInt16(8, true);
    map[i] = root;                                       // a loop in the file ends here
    d.setInt32(0, -1, true); d.setInt16(8, par < 0 || par >= nB ? root : addBone(p, par, map, root), true);
    return (map[i] = add('bone', b, at => BONE_TRACKS.forEach(([k, size]) => write(at + k, onLoop(p, o + k, size, loop, k === 56 ? ONE3 : DFLT[size])))));
  };
  const every = (p, map, root) => { for (let i = 0; i < p.part.u32(0x2C); i++) addBone(p, i, map, root); };
  parts.forEach(p => {                                   // first what the meshes need, and the bones other parts hang on
    const m = p.part, [nV, oV] = m.arr(0x3C), need = new Set(parts.filter(x => x.on && x.on.p === p && x.on.bone !== undefined).map(x => x.on.bone));
    for (let i = 0; i < nV; i++) for (let k = 0; k < 4; k++) if (m.dv.getUint8(oV + 48 * i + 12 + k)) need.add(m.dv.getUint8(oV + 48 * i + 16 + k));
    p.root = placeBone(p, true); p.bones = [];
    [...need].sort((a, b) => a - b).forEach(i => { if (i < m.u32(0x2C)) addBone(p, i, p.bones, p.root); });
  });
  const meshBones = n.bone;
  parts.forEach(p => { every(p, p.bones, p.root); p.fx = p.bones; });
  parts.forEach(p => { const m = p.part; if (p.place.gatedScale !== p.place.s && (m.u32(0x128) || m.u32(0x120))) every(p, p.fx = [], placeBone(p, false)); });

  for (const p of parts) {
    const m = p.part, g = p.gated;
    if (!embedded.has(m.m2)) embedded.set(m.m2, out.put(new Uint8Array(m.m2)));
    const home = embedded.get(m.m2), bone = (i) => p.bones[i] === undefined ? p.root : p.bones[i];
    const [nV, oV] = m.arr(0x3C), vb = m.bytes(oV, 48 * nV);
    for (let i = 0; i < nV; i++) for (let k = 0; k < 4; k++) { const j = 48 * i + 16 + k, w = vb[j - 4]; vb[j] = w || !k ? bone(vb[j]) : 0; }
    const vBase = add('vert', vb);
    const shift = (at, by, pad, keepNeg) => {            // a lookup table moved to the merged tables, with spare entries behind it
      const [c, o] = m.arr(at);
      return i16s([...Array.from({ length: c }, (_, i) => { const v = m.i16(o + 2 * i); return keepNeg && v < 0 ? v : v + by; }), ...pad]);
    };
    const [nK, oK] = m.arr(0x78), blk = add('blk', i16s([...Array.from({ length: nK }, (_, i) => bone(m.i16(oK + 2 * i))), p.root]));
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
    for (let i = 0; i < nC; i++) add('color', new Uint8Array(40), at => [[0, 12], [20, 2]].forEach(([k, size]) => write(at + k, onLoop(p, oC + 40 * i + k, size, loop, k ? ONE16 : ONE3))));
    const weight = (o) => add('weight', new Uint8Array(20), at => write(at, o ? onLoop(p, o, 2, loop, ONE16, g && ZERO16)
      : { interp: 0, keys: !g ? [[0, ONE16]] : [[0, ZERO16], [p.segs[0].from, ONE16], [p.segs[p.segs.length - 1].to, ZERO16]] }));
    const shown = weight(0);                             // for a batch without a weight of its own
    const [nW, oW] = m.arr(0x58), wBase = n.weight;
    for (let i = 0; i < nW; i++) weight(oW + 20 * i);
    const [nWl, oWl] = m.arr(0x90);
    const tr = add('tr', i16s([...Array.from({ length: nWl }, (_, i) => { const v = m.i16(oWl + 2 * i); return v >= 0 && v < nW ? wBase + v : shown; }), shown, shown, shown]));
    const [nU, oU] = m.arr(0x60), uBase = n.uvt;
    for (let i = 0; i < nU; i++) add('uvt', new Uint8Array(60), at => [[0, 12], [20, 16], [40, 12]].forEach(([k, size]) => write(at + k, onLoop(p, oU + 60 * i + k, size, loop, k === 40 ? ONE3 : DFLT[size]))));
    const uv = add('uv', shift(0x98, uBase, [-1, -1], true));
    const fxBone = (i) => p.fx[i] === undefined ? p.root : p.fx[i];
    const emit = (at, o, tracks, on) => {
      tracks.forEach(([k, size]) => write(at + k, onLoop(p, o + k, size, loop, DFLT[size])));
      write(at + on, { interp: 0, keys: onLoop(p, o + on, 1, loop, ON, g && OFF).keys });
    };
    const [nP, oP] = m.arr(0x128);
    for (let i = 0; i < nP; i++) {
      const o = oP + 476 * i, b = m.bytes(o, 476), d = new DataView(b.buffer);
      d.setUint16(20, fxBone(d.getUint16(20, true)), true); d.setUint16(22, d.getUint16(22, true) + texBase, true);
      PARTICLE_ARRAYS.forEach(k => { if (d.getUint32(k, true)) d.setUint32(k + 4, d.getUint32(k + 4, true) + home, true); });
      add('par', b, at => emit(at, o, PARTICLE_TRACKS, 456));
    }
    const [nR, oR] = m.arr(0x120);
    for (let i = 0; i < nR; i++) {
      const o = oR + 176 * i, b = m.bytes(o, 176), d = new DataView(b.buffer);
      d.setUint32(4, fxBone(d.getUint32(4, true)), true);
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
      set(0, 0); set(2, start >>> 16); set(8, start & 0xFFFF); set(4, u(4) + S.nv); set(14, u(14) + blk); set(18, bone(u(18)));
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
  return { m2: out.done(), skin: sk.done(), bones: n.bone, meshBones, verts: n.vert };
}

// How long what the missile left behind stays on screen: the longest particle life and ribbon edge, in ms.
function afterglow(m, seq) {
  let s = 0.3;
  const [nP, oP] = m.arr(0x128), [nR, oR] = m.arr(0x120);
  for (let i = 0; i < nP; i++) m.track(oP + 476 * i + 152, 4, seq).keys.forEach(([, b]) => { s = Math.max(s, new DataView(b.buffer).getFloat32(0, true) + Math.abs(m.f32(oP + 476 * i + 172))); });
  for (let i = 0; i < nR; i++) s = Math.max(s, m.f32(oR + 176 * i + 120));
  return 1000 * Math.min(s, 4);
}

// spec: { actor, skins: [caster's, target's texture], dist, speed (0 = no flight), missile: its model or null, scale,
//         attach, dest, raw, cast: [x, y, z], impact: [x, y, z],
//         pre: { start, anim, ms, fx }, go: { anim, fx }, hit: { anim, fx }, areaGo: fx, areaHit: fx (all optional),
//         calm: 1 = a missile's hit does not play the wound animation, anims: { animation: [its fallbacks] } }
//   fx: [[model path, attachment id or -1 = at the unit's feet, scale, [offset x y z, yaw, pitch, roll] or absent]]
// load(path) -> ArrayBuffer | null; fixSkin(skin, m2, sequence index)
async function build(spec, load, fixSkin) {
  const files = new Map(), gone = [];
  const model = (path) => {
    if (!files.has(path)) files.set(path, Promise.all([load(path), load(path.replace(/\.m2$/, '00.skin'))]).then(([m2, skin]) => m2 && skin ? new Part(m2, skin) : null));
    return files.get(path);
  };
  const must = async (path) => { const m = await model(path); if (!m) throw new Error(`no stock file for ${path}`); return m; };
  const fixed = (m, seq) => { const p = Object.create(m); p.skin = fixSkin(m.skin.slice(0), m.m2, seq.i); return p; };
  const man = await must(spec.actor), mis = spec.missile ? await must(spec.missile) : null;
  const { pre, go = {}, hit = {} } = spec, stand = man.seq(0), fly = mis && mis.seq(IN_FLIGHT);
  // the stand-in's sequence for an animation or the first fallback it has; null = it keeps standing
  const act = (anim) => { if (!(anim > 0)) return null; for (const a of [anim, ...((spec.anims || {})[anim] || [])]) { const s = a && man.has(a); if (s && s.ms) return s; } return null; };

  // when: the precast from LEAD, the cast at `cast`, the missile off at `leave`, the impact at `land`
  const cast = LEAD + (pre ? pre.ms : 0), castSeq = act(go.anim), leave = cast + (castSeq && mis ? RELEASE[castSeq.id] || 0 : 0);
  const plus = (a, b) => a.map((v, i) => v + b[i]), id = (k) => spec.raw ? k : EFFECT_ATTACH[k];
  const off = [spec.cast[0], -spec.cast[1], spec.cast[2]], into = [spec.impact[0], -spec.impact[1], spec.impact[2]];
  const half = spec.dist / 2, height = man.f32(0xB4);
  // the scene is centred on 0: the caster at -half looks along +x, the target at +half looks back
  const posed = (k) => { const h = man.attach(k) && man.held(k); return h && (castSeq ? man.pose(h, castSeq, leave - cast) : h.at); };
  const from = spec.attach >= 0 ? posed(id(spec.attach)) : off.some(Boolean) ? posed(38) || [0, 0, 0] : castSeq && FROM_HAND[castSeq.id] ? posed(FROM_HAND[castSeq.id]) : null;
  const src = plus(from ? plus(from, off) : man.event('$CSS') || [0, 0, 0.75 * height], [-half, 0, 0]);
  const at = plus(man.attach(id(spec.dest)) || man.attach(15) || man.attach(19) || [0, 0, 0.75 * height], into);
  const dst = [half - at[0], -at[1], at[2]];
  const flight = spec.speed > 0 ? Math.max(50, 1000 * Math.hypot(dst[0] + half, dst[1], dst[2]) / spec.speed) : 0;
  const land = flight ? Math.round(leave + flight) : cast;

  const seg = (seq, a, b, rate = 1, origin = a) => ({ seq, from: a, to: b, rate, origin });
  const still = (t, r, scale = 1) => { const s = [[0, f32s([scale, scale, scale])]]; return { t: [[0, f32s(t)]], r: [[0, r]], s, gatedScale: s }; };
  const shownFrom = (a, b, sc) => [[0, NONE3], [a, sc], [b, NONE3]];
  const effects = [], held = []; let cut = 0;
  // one effect: looped until `until`, or played once
  const effect = async (body, [path, where, scale, turn], a, until) => {
    const m = await model(path);
    if (!m) { gone.push(path); return; }
    const h = where >= 0 ? man.held(where) : { at: [0, 0, 0] };
    if (!h) { held.push(where); return; }                // the client drops an effect its unit has no place for
    const s0 = m.seq(0), s1 = until ? null : m.has(DECAY), b = until || a + Math.min(s0.ms || 1000, LONGEST), segs = [seg(s0, a, b)];
    if (!until && s0.ms > LONGEST) cut = Math.max(cut, s0.ms);
    if (s1 && s1.ms && s1 !== s0) segs.push(seg(s1, b, b + s1.ms));
    const [x, y, z, yaw, pitch, roll] = turn || [0, 0, 0, 0, 0, 0], ax = (k, v) => [0, 1, 2].map(i => i === k ? Math.sin(v / 2) : 0).concat(Math.cos(v / 2));
    const mul = (p, q) => [0, 1, 2, 3].map(i => i < 3
      ? p[3] * q[i] + q[3] * p[i] + p[(i + 1) % 3] * q[(i + 2) % 3] - p[(i + 2) % 3] * q[(i + 1) % 3] : p[3] * q[3] - p[0] * q[0] - p[1] * q[1] - p[2] * q[2]);
    const place = still(plus(plus(h.at, [x, -y, z]), body ? [0, 0, 0] : [half, 0, 0]), quat(...mul(mul(ax(2, -yaw), ax(1, pitch)), ax(0, roll))), scale);
    place.gatedScale = shownFrom(a, segs[segs.length - 1].to, place.s[0][1]);
    effects.push({ part: fixed(m, s0), segs, blend: 0, gated: true, tex: {}, place, on: body && { p: body, bone: h.bone } });
  };
  // what a stand-in plays: [[sequence, from, to]] in order, standing in between
  const acts = (list, loop) => {
    const out = []; let t = 0;
    list.forEach(([s, a, b], i) => { const n = list[i + 1], e = n ? Math.min(b, n[1]) : Math.min(b, loop - BLEND); if (a > t) out.push(seg(stand, t, a, 1, 0)); out.push(seg(s, a, e)); t = e; });
    if (t < loop) out.push(seg(stand, t, loop, 1, 0));
    return out;
  };
  const caster = { part: fixed(man, stand), blend: BLEND, gated: false, tex: { 11: spec.skins[0] }, place: still([-half, 0, 0], quat(0, 0, 0, 1)) };
  const target = { part: caster.part, blend: BLEND, gated: false, tex: { 11: spec.skins[1] }, place: still([half, 0, 0], quat(0, 0, 1, 0)) };
  for (const f of (pre && pre.fx) || []) await effect(caster, f, LEAD, cast);
  for (const f of go.fx || []) await effect(caster, f, cast);
  for (const f of spec.areaGo || []) await effect(null, f, cast);
  for (const f of hit.fx || []) await effect(target, f, land);
  for (const f of spec.areaHit || []) await effect(null, f, land);

  const does = [], first = pre && act(pre.start), wait = pre && act(pre.anim);
  if (first) does.push([first, LEAD, Math.min(LEAD + first.ms, cast)]);
  if (wait && (!first || LEAD + first.ms < cast)) does.push([wait, first ? LEAD + first.ms : LEAD, cast]);
  if (castSeq) does.push([castSeq, cast, cast + castSeq.ms]);
  const wound = hit.anim >= 8 && hit.anim <= 10 ? hit.anim === CRIT ? CRIT : WOUND : hit.anim > 0 ? hit.anim : mis && !spec.calm ? WOUND : 0, hurt = act(wound);
  // whole idle cycles, so the stand-ins do not jump when the loop starts over
  const ends = [land, ...does.map(d => d[2] + BLEND), hurt ? land + hurt.ms + BLEND : 0, mis ? land + afterglow(mis, fly) : 0,
    ...effects.map(e => e.segs[e.segs.length - 1].to + Math.max(...e.segs.map(s => afterglow(e.part, s.seq))))];
  const loop = Math.ceil((Math.max(...ends) + 200) / stand.ms) * stand.ms;
  caster.segs = acts(does, loop); target.segs = acts(hurt ? [[hurt, land, land + hurt.ms]] : [], loop);
  const parts = [caster, target, ...effects];
  if (mis) {
    const d = dst.map((v, i) => v - src[i]), yaw = Math.atan2(d[1], d[0]) / 2, pit = -Math.atan2(d[2], Math.hypot(d[0], d[1])) / 2;
    const turn = quat(-Math.sin(yaw) * Math.sin(pit), Math.cos(yaw) * Math.sin(pit), Math.sin(yaw) * Math.cos(pit), Math.cos(yaw) * Math.cos(pit));
    const sc = f32s([spec.scale, spec.scale, spec.scale]), A = f32s(src), B = f32s(dst);
    parts.push({ part: fixed(mis, fly), segs: [seg(fly, leave, land, fly.flags & 1 && fly.ms ? fly.ms / flight : 1)], blend: 0, gated: true, tex: {},
      place: { t: [[0, A], [leave, A], [land, B], [loop, B]], r: [[0, turn]], s: [[0, sc]], gatedScale: shownFrom(leave, land, sc) } });
  }
  const out = merge(parts, loop, { lo: [-half - 2, -2, 0], hi: [half + 2, 2, 2.6] });
  if (out.meshBones > MAX_BONES) throw new Error(`too many moving parts for one scene (${out.meshBones} bones, the shader holds ${MAX_BONES})`);
  if (out.verts > 65535) throw new Error(`too many vertices for one scene (${out.verts})`);
  return { ...out, loop, flight: mis ? land - leave : 0, anim: fly && fly.id, times: { pre: pre ? LEAD : -1, cast, leave: mis ? leave : -1, land }, effects: effects.length, gone, held, cut };
}
window.mvSpellScene = { build };
})();
