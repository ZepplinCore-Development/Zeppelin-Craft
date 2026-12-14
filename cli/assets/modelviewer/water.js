// ACF-247: liquids for offline map scenes (pane.html ?scene=map&water=1; lib/scene_water.py serves the data).
//
// The prebuilt engine never draws MH2O: its liquid materials need m_api->databaseHandler, which the web
// build leaves null. So this draws the liquids itself, INTO the engine's scene framebuffer and against its
// depth buffer, with the engine's own camera matrices:
//   * matrices: sceneWideBlockVSPS (std140: uLookAtMat at byte 0, uPMatrix at 64), read back from whatever
//     buffer range is bound at that block's binding point (getBufferSubData) - always the current frame's;
//   * where: the first framebuffer with a depth attachment that the engine LEAVES after drawing into it
//     (the scene pass, before its post passes); a frame that never leaves one draws into the default
//     framebuffer after _gameloop (pane calls mvWater.frame / mvWater.after round each _gameloop);
//   * depth test with the engine's own depth func (last one it set), depth writes off, alpha blended.
// Every GL state touched is saved and restored. Shading follows 3.3.5: river/ocean close and far colours
// and shallow/deep alphas from the zone light by water depth, the animated surface texture, the zone fog.
(function () {
  const Q = new URLSearchParams(location.search);
  if (!(Q.get('scene') === 'map' && Q.has('water'))) return;
  const P = WebGL2RenderingContext.prototype;
  const W = window.mvWater = { data: null, meshes: [], ready: false, time: 0, injected: false, stats: { draws: 0, frames: 0 } };
  const raw = {};
  for (const n of ['bindFramebuffer', 'framebufferTexture2D', 'framebufferRenderbuffer', 'drawElements', 'drawArrays',
                   'drawElementsInstanced', 'drawArraysInstanced', 'depthFunc']) raw[n] = P[n];
  let curDraw = null;                       // bound DRAW framebuffer (null = default)
  const depthFb = new WeakSet();            // framebuffers with a depth attachment
  let drawsIn = new Map();                  // fb -> draws this frame
  let engineDepthFunc = 0x0203;             // GL_LEQUAL until the engine says
  P.bindFramebuffer = function (t, fb) {
    if ((t === this.FRAMEBUFFER || t === this.DRAW_FRAMEBUFFER) && fb !== curDraw) {
      if (W.ready && !W.injected && curDraw && depthFb.has(curDraw) && (drawsIn.get(curDraw) || 0) > 20) {
        W.injected = true; draw(this, curDraw);
      }
      curDraw = fb;
    }
    return raw.bindFramebuffer.call(this, t, fb);
  };
  const markDepth = function (t, att) {
    if (att === this.DEPTH_ATTACHMENT || att === this.DEPTH_STENCIL_ATTACHMENT) {
      const fb = (t === this.READ_FRAMEBUFFER) ? null : curDraw;
      if (fb) depthFb.add(fb);
    }
  };
  P.framebufferTexture2D = function (t, att, ...a) { markDepth.call(this, t, att); return raw.framebufferTexture2D.call(this, t, att, ...a); };
  P.framebufferRenderbuffer = function (t, att, ...a) { markDepth.call(this, t, att); return raw.framebufferRenderbuffer.call(this, t, att, ...a); };
  for (const n of ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced'])
    P[n] = function (...a) { if (!W.busy) drawsIn.set(curDraw, (drawsIn.get(curDraw) || 0) + 1); return raw[n].apply(this, a); };
  P.depthFunc = function (f) { if (!W.busy) engineDepthFunc = f; return raw.depthFunc.call(this, f); };

  W.frame = (dt) => { W.time += dt || 0; W.injected = false; drawsIn = new Map(); };
  W.after = (gl) => {
    if (!W.ready || W.injected || !(drawsIn.get(null) > 20)) return;
    W.injected = true; draw(gl, null);
  };

  // ------------------------------------------------------------------ data
  fetch('__water.json').then(r => r.json()).then(async (d) => {
    W.data = d;
    for (const m of d.meshes) {
      const buf = await (await fetch(m.bin)).arrayBuffer();
      m.pos = new Float32Array(buf, 0, m.nv * 4);
      m.idx = new Uint32Array(buf, m.nv * 16, m.ni);
      m.frames = [];
      await Promise.all(m.tex.map((u, k) => new Promise((ok) => {
        const im = new Image(); im.onload = () => { m.frames[k] = im; ok(); }; im.onerror = () => ok(); im.src = u;
      })));
    }
    W.meshes = d.meshes;
    W.ready = W.meshes.length > 0;
  }).catch((e) => { W.error = String(e); });

  // ------------------------------------------------------------------ drawing
  const VS = `#version 300 es
  layout(location=0) in vec4 aPos;
  uniform mat4 uV, uP;
  out float vDepth; out vec3 vView; out vec2 vWorld;
  void main() { vec4 v = uV * vec4(aPos.xyz, 1.0); vView = v.xyz; vDepth = aPos.w; vWorld = aPos.xy; gl_Position = uP * v; }`;
  const FS = `#version 300 es
  precision highp float;
  in float vDepth; in vec3 vView; in vec2 vWorld;
  uniform sampler2D uTex; uniform vec3 uClose, uFar, uFog; uniform vec2 uAlpha, uFogRange; uniform float uKind, uScale;
  out vec4 o;
  void main() {
    vec4 t = texture(uTex, vWorld * uScale);
    vec3 c; float a;
    if (uKind < 1.5) {                              // water / ocean: colour and alpha by depth, ripples from the texture
      float f = clamp(vDepth / 12.0, 0.0, 1.0);
      c = mix(uClose, uFar, f) + vec3(0.3) * t.a;   // 3.3.5 surfaces keep the ripple pattern in ALPHA (rgb ~ black)
      a = mix(uAlpha.x, uAlpha.y, f);
    } else { c = t.rgb; a = 1.0; }                  // magma / slime: the texture, opaque
    float d = length(vView);
    float fog = clamp((d - uFogRange.x) / max(1.0, uFogRange.y - uFogRange.x), 0.0, 1.0);
    o = vec4(mix(c, uFog, fog), mix(a, 1.0, fog));
  }`;
  let prog = null, U = null;
  function setup(gl) {
    const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x);
      if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error('water shader: ' + gl.getShaderInfoLog(x)); return x; };
    prog = gl.createProgram();
    gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS));
    gl.bindAttribLocation(prog, 0, 'aPos'); gl.linkProgram(prog);
    U = {}; for (const n of ['uV', 'uP', 'uTex', 'uClose', 'uFar', 'uFog', 'uAlpha', 'uFogRange', 'uKind', 'uScale'])
      U[n] = gl.getUniformLocation(prog, n);
    for (const m of W.meshes) {
      m.vao = gl.createVertexArray(); gl.bindVertexArray(m.vao);
      const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, m.pos, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 16, 0);
      const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, m.idx, gl.STATIC_DRAW);
      m.texs = m.frames.filter(Boolean).map((im) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im); gl.generateMipmap(gl.TEXTURE_2D);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); return t; });
    }
    gl.bindVertexArray(null);
  }
  let blockBinding = -1;
  function matrices(gl) {
    if (blockBinding < 0) {                 // the scene block's binding point, from the engine's current program
      const p = gl.getParameter(gl.CURRENT_PROGRAM);
      if (!p) return null;
      const i = gl.getUniformBlockIndex(p, 'sceneWideBlockVSPS');
      if (i === gl.INVALID_INDEX) return null;
      blockBinding = gl.getActiveUniformBlockParameter(p, i, gl.UNIFORM_BLOCK_BINDING);
    }
    const b = gl.getIndexedParameter(gl.UNIFORM_BUFFER_BINDING, blockBinding);
    if (!b) return null;
    const start = gl.getIndexedParameter(gl.UNIFORM_BUFFER_START, blockBinding) || 0;
    const out = new Float32Array(32);
    const prev = gl.getParameter(gl.COPY_READ_BUFFER_BINDING);
    gl.bindBuffer(gl.COPY_READ_BUFFER, b);
    gl.getBufferSubData(gl.COPY_READ_BUFFER, start, out);
    gl.bindBuffer(gl.COPY_READ_BUFFER, prev);
    return out;
  }
  function draw(gl, fb) {
    W.busy = true;
    try {
      const M = matrices(gl);
      if (!M) return;
      const s = {                            // state to restore
        fb: gl.getParameter(gl.DRAW_FRAMEBUFFER_BINDING), prog: gl.getParameter(gl.CURRENT_PROGRAM),
        vao: gl.getParameter(gl.VERTEX_ARRAY_BINDING), ab: gl.getParameter(gl.ARRAY_BUFFER_BINDING),
        at: gl.getParameter(gl.ACTIVE_TEXTURE), blend: gl.isEnabled(gl.BLEND), depth: gl.isEnabled(gl.DEPTH_TEST),
        cull: gl.isEnabled(gl.CULL_FACE), dmask: gl.getParameter(gl.DEPTH_WRITEMASK), dfunc: gl.getParameter(gl.DEPTH_FUNC),
        bsrc: gl.getParameter(gl.BLEND_SRC_RGB), bdst: gl.getParameter(gl.BLEND_DST_RGB),
        bsa: gl.getParameter(gl.BLEND_SRC_ALPHA), bda: gl.getParameter(gl.BLEND_DST_ALPHA),
        beq: gl.getParameter(gl.BLEND_EQUATION_RGB), beqa: gl.getParameter(gl.BLEND_EQUATION_ALPHA),
        cmask: gl.getParameter(gl.COLOR_WRITEMASK), scissor: gl.isEnabled(gl.SCISSOR_TEST), stencil: gl.isEnabled(gl.STENCIL_TEST),
      };
      gl.activeTexture(gl.TEXTURE15);
      s.tex15 = gl.getParameter(gl.TEXTURE_BINDING_2D); s.smp15 = gl.getParameter(gl.SAMPLER_BINDING);
      if (!prog) setup(gl);
      raw.bindFramebuffer.call(gl, gl.DRAW_FRAMEBUFFER, fb);
      gl.useProgram(prog);
      gl.uniformMatrix4fv(U.uV, false, M.subarray(0, 16)); gl.uniformMatrix4fv(U.uP, false, M.subarray(16, 32));
      gl.uniform1i(U.uTex, 15); gl.bindSampler(15, null);
      const d = W.data;
      gl.uniform3fv(U.uFog, d.fog.colour); gl.uniform2f(U.uFogRange, d.fog.start, d.fog.end);
      gl.enable(gl.DEPTH_TEST); raw.depthFunc.call(gl, engineDepthFunc); gl.depthMask(false);
      gl.disable(gl.CULL_FACE); gl.disable(gl.SCISSOR_TEST); gl.disable(gl.STENCIL_TEST); gl.colorMask(true, true, true, false);
      gl.enable(gl.BLEND); gl.blendEquation(gl.FUNC_ADD); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      for (const m of W.meshes) {
        const L = d.colours[m.kind] || d.colours.water;
        gl.uniform3fv(U.uClose, L.close); gl.uniform3fv(U.uFar, L.far); gl.uniform2fv(U.uAlpha, L.alpha);
        gl.uniform1f(U.uKind, m.kind === 'water' ? 0 : m.kind === 'ocean' ? 1 : 2);
        gl.uniform1f(U.uScale, m.scale);
        if (m.texs.length) gl.bindTexture(gl.TEXTURE_2D, m.texs[Math.floor(W.time * m.fps) % m.texs.length]);
        gl.bindVertexArray(m.vao);
        raw.drawElements.call(gl, gl.TRIANGLES, m.ni, gl.UNSIGNED_INT, 0);
        W.stats.draws++;
      }
      W.stats.frames++;
      // restore
      gl.bindVertexArray(s.vao); gl.bindBuffer(gl.ARRAY_BUFFER, s.ab);
      gl.bindTexture(gl.TEXTURE_2D, s.tex15); gl.bindSampler(15, s.smp15); gl.activeTexture(s.at);
      gl.useProgram(s.prog);
      s.blend ? gl.enable(gl.BLEND) : gl.disable(gl.BLEND); s.depth ? gl.enable(gl.DEPTH_TEST) : gl.disable(gl.DEPTH_TEST);
      s.cull ? gl.enable(gl.CULL_FACE) : gl.disable(gl.CULL_FACE); s.scissor ? gl.enable(gl.SCISSOR_TEST) : gl.disable(gl.SCISSOR_TEST);
      s.stencil ? gl.enable(gl.STENCIL_TEST) : gl.disable(gl.STENCIL_TEST);
      gl.depthMask(s.dmask); raw.depthFunc.call(gl, s.dfunc);
      gl.blendFuncSeparate(s.bsrc, s.bdst, s.bsa, s.bda); gl.blendEquationSeparate(s.beq, s.beqa);
      gl.colorMask(...s.cmask);
      raw.bindFramebuffer.call(gl, gl.DRAW_FRAMEBUFFER, s.fb);
    } catch (e) { W.error = String(e); }
    finally { W.busy = false; }
  }
})();
