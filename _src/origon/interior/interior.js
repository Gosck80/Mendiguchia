/* Interior del coche ORIGON, visto desde dentro. Parte del gemelo digital del proyecto
   (GemeloDigital/interfaz): mismos modelos, estados y simulación de las sillas (sillas.js).
   Se empaqueta con generar.sh en /assets/vendor/origonInterior.js y se carga solo al llegar al visor. */
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import DATA from './estados.json';
import './sillas.js';

const NAMES = ['H1', 'R1', 'H2', 'R2', 'H3', 'R3', 'H4', 'R4', 'H5'];
const E = { presets: DATA.presets, states: {} };
DATA.presets.forEach(([k], j) => { const S = E.states[k] = {};
  for (const n in DATA.n) { const [u, ix] = DATA.n[n], r = u[ix[j]]; if (r) S[n] = [r[0], r[1], r[2], r[3], 0, r[4], r[5], r[6], 0, r[7], r[8], r[9], 0, r[10], r[11], r[12], 1]; } });
const hOf = k => { const h = E.presets.find(p => p[0] === k)[1], o = {}; NAMES.forEach((n, i) => o[n] = h[i]); return o; };
const tmp = new THREE.Matrix4();
const decomp = a => { const p = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3(); tmp.fromArray(a, 1).decompose(p, q, s); return { vis: !!a[0], p, q, s }; };
const yawOf = a => Math.atan2(-a[5], -a[7]);

/* host: elemento donde se pinta. o = { glb: [url...], tex: {nombre: url}, k: configuración inicial, onProgress, onReady } */
export async function mount(host, o) {
  const small = matchMedia('(hover:none),(max-width:899px)').matches, still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const R = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  R.setPixelRatio(Math.min(devicePixelRatio, small ? 1.5 : 2)); R.toneMapping = THREE.AgXToneMapping; R.toneMappingExposure = 1.35;
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0xd3dde4);
  const cam = new THREE.PerspectiveCamera(62, 1, .05, 120); cam.rotation.order = 'YXZ';
  const pm = new THREE.PMREMGenerator(R); scene.environment = pm.fromScene(new RoomEnvironment(), .04).texture; pm.dispose();
  // luz de «trabajo» del gemelo
  const K4 = new THREE.Color(1, .83, .68), add = l => { scene.add(l); return l; }, dir = (c, i, x, y, z) => add(new THREE.DirectionalLight(c, i)).position.set(x, y, z);
  add(new THREE.HemisphereLight(0xfff1e0, 0xd9cbbd, 1.0)); dir(0xffffff, .9, -6, 14, 9); dir(0xfff6ea, .48, 0, -10, 0); dir(0xd1dae5, .42, 8, 6, -10);
  (small ? [-6, 0, 6] : [-8.6, -4.6, -1.3, 1.3, 4.6, 8.6]).forEach(x => add(new THREE.PointLight(K4, 2.4, small ? 9 : 6.5, 1.6)).position.set(x, 2.05, 0));

  const nodes = {}; let floorY = .1145, dirty = true, dead = false;
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), TX = {}, tl = new THREE.TextureLoader();
  const tex = k => { if (TX[k] || !o.tex[k]) return TX[k]; const t = tl.load(o.tex[k], () => { dirty = true; }); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return TX[k] = t; };

  // ---------- materiales del gemelo
  const HSV = `vec3 o_a(vec3 c){vec4 K=vec4(0.,-1./3.,2./3.,-1.);vec4 p=mix(vec4(c.bg,K.wz),vec4(c.gb,K.xy),step(c.b,c.g));vec4 q=mix(vec4(p.xyw,c.r),vec4(c.r,p.yzx),step(p.x,c.r));float d=q.x-min(q.w,q.y);return vec3(abs(q.z+(q.w-q.y)/(6.*d+1e-10)),d/(q.x+1e-10),q.x);}
vec3 o_b(vec3 c){vec3 p=abs(fract(c.xxx+vec3(1.,2./3.,1./3.))*6.-3.);return c.z*mix(vec3(1.),clamp(p-1.,0.,1.),c.y);}
float o_h1(float n){return fract(sin(n*127.1)*43758.5453);}float o_h2(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}`;
  function floorMat() { const m = new THREE.MeshStandardMaterial({ map: tex('nogal'), roughness: .62 });
    m.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;').replace('#include <fog_vertex>', '#include <fog_vertex>\nvWP=(modelMatrix*vec4(transformed,1.)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;\n' + HSV).replace('#include <map_fragment>', `
  vec2 P=vWP.xz;vec2 gx=dFdx(P*.7),gy=dFdy(P*.7);
  vec2 hp=vec2(.2,.3464),hh=hp*.5;vec2 a=mod(P,hp)-hh,b=mod(P-hh,hp)-hh;vec2 cid=dot(a,a)<dot(b,b)?floor(P/hp):floor((P-hh)/hp)+.5;
  float rr=o_h2(cid);vec2 uv=P*.7+rr*vec2(7.3,11.9);if(o_h2(cid+3.1)>.5){uv=-uv;gx=-gx;gy=-gy;}
  vec3 wc=textureGrad(map,uv.yx,gx.yx,gy.yx).rgb;vec3 hs=o_a(wc);hs.y*=.75;hs.z*=2.1;wc=o_b(hs);
  float row=floor(P.y/.18);float L=.7+1.2*o_h1(row+.37);float u=P.x+fract(row*.618)*L;float dl=min(fract(u/L),1.-fract(u/L))*L;float dw=min(fract(P.y/.18),1.-fract(P.y/.18))*.18;
  float jw=mix(.0004,.0013,o_h1(row*3.7));float d=min(dl,dw);float fw=max(fwidth(P.x),fwidth(P.y));float j=1.-smoothstep(jw,jw+fw*1.5,d);
  diffuseColor.rgb=mix(wc,vec3(.09,.07,.05),j*.85);`); }; m.customProgramCacheKey = () => 'o_floor'; return m; }
  function woodMat(obj, tint) { const m = new THREE.MeshStandardMaterial({ map: tex('nogal'), roughness: .48, color: tint });
    m.onBeforeCompile = s => { const P = obj ? 'position' : '(modelMatrix*vec4(transformed,1.)).xyz', N = obj ? 'normal' : 'normalize(mat3(modelMatrix)*normal)';
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vOP;varying vec3 vON;').replace('#include <fog_vertex>', `#include <fog_vertex>\nvOP=${P};vON=${N};`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vOP;varying vec3 vON;').replace('#include <map_fragment>', `
  vec3 q=vOP*1.25;vec3 w=pow(abs(normalize(vON)),vec3(4.));w/=w.x+w.y+w.z;
  diffuseColor.rgb*=texture2D(map,q.yz).rgb*w.x+texture2D(map,q.zx).rgb*w.y+texture2D(map,q.yx).rgb*w.z;`); };
    m.customProgramCacheKey = () => 'o_wood' + (obj ? 1 : 0); return m; }
  // planos con imagen (pictogramas, pantallas): UV por isla, con «arriba» = +Y
  function planarUV(mesh) { const g = mesh.geometry; if (g.userData.uv) return; g.userData.uv = 1; const pos = g.attributes.position, n = pos.count, idx = g.index ? g.index.array : null;
    mesh.updateWorldMatrix(true, false); const P = []; for (let i = 0; i < n; i++) P.push(new THREE.Vector3().fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld));
    const par = [...Array(n).keys()], f = i => par[i] === i ? i : (par[i] = f(par[i])), key = new Map();
    for (let i = 0; i < n; i++) { const k = P[i].toArray().map(x => Math.round(x * 2000)).join(','); if (key.has(k)) par[f(i)] = f(key.get(k)); else key.set(k, i); }
    const tri = idx ? idx.length / 3 : n / 3, T = i => idx ? idx[i] : i; for (let t = 0; t < tri; t++) { const a = f(T(3 * t)); par[f(T(3 * t + 1))] = a; par[f(T(3 * t + 2))] = a; }
    const isl = new Map(); for (let t = 0; t < tri; t++) { const r = f(T(3 * t)); if (!isl.has(r)) isl.set(r, { t: [], vs: new Set() }); const I = isl.get(r); I.t.push(t); for (let k = 0; k < 3; k++) I.vs.add(T(3 * t + k)); }
    const uv = new Float32Array(n * 2); for (const I of isl.values()) { const nm = new THREE.Vector3(); for (const t of I.t) { const a = P[T(3 * t)]; nm.add(P[T(3 * t + 1)].clone().sub(a).cross(P[T(3 * t + 2)].clone().sub(a))); } nm.normalize();
      const up = new THREE.Vector3(0, 1, 0); if (Math.abs(nm.y) > .7) up.set(-1, 0, 0); const rt = new THREE.Vector3().crossVectors(nm.clone().negate(), up).normalize(); up.crossVectors(nm, rt).normalize(); if (up.y < 0) up.negate();
      let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; I.vs.forEach(i => { const x = P[i].dot(rt), y = P[i].dot(up); x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); });
      I.vs.forEach(i => { uv[2 * i] = (P[i].dot(rt) - x0) / (x1 - x0 || 1); uv[2 * i + 1] = (P[i].dot(up) - y0) / (y1 - y0 || 1); }); }
    g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); }
  const LUZ = new Set(['luz_luminaria_rect', 'luz_luminaria_hex', 'luz_contorno', 'luz_vestibulo', 'lente_downlight', 'linea_led', 'bano_luminaria', 'minibar_luz', 'led_almacen', 'led_pantalla']);
  const IMG = { pantalla_proyeccion: 0, salida_img: 1.4, vinilo_coche_img: 0, wc_pmr_img: .6, pis_img: 1, picto_sillas_img: .5, picto_equipaje_img: .5, pantalla_gemelo: 1.1 }, MC = {};
  const edge = new THREE.LineBasicMaterial({ color: 0x6d6a64, transparent: true, opacity: .2 });
  function fix(root, dyn) { const L = []; root.traverse(m => { if (m.isMesh) L.push(m); });
    L.forEach(m => { const mt = m.material, n = mt.name;
      if (mt.transparent) { mt.depthWrite = false; mt.opacity = Math.min(mt.opacity, .35); }
      if (LUZ.has(n)) { mt.color.setScalar(.3); mt.roughness = .4; mt.emissive = K4.clone(); mt.emissiveIntensity = n === 'linea_led' ? 2.6 : 2.9; }
      else if (n === 'suelo_vinilico') m.material = MC[n] || (MC[n] = floorMat());
      else if (n === 'nogal_real' || n === 'persiana_madera' || n === 'nogal_frente') m.material = MC[n + dyn] || (MC[n + dyn] = woodMat(dyn, n === 'persiana_madera' ? 0x8a7a6a : 0xffffff));
      else if (n === 'panel_facetado' || n === 'panel_techo') { mt.flatShading = true; mt.roughness = .92; mt.metalness = 0; mt.envMapIntensity = .6; mt.needsUpdate = true; m.add(new THREE.LineSegments(new THREE.EdgesGeometry(m.geometry, 20), edge)); }
      else if (n === 'estor_screen') m.visible = false;
      else if (n === 'fuelle_textil') { mt.color.setRGB(.52, .75, .79); mt.roughness = .95; }
      else if (n === 'vidrio' || n === 'vidrio_interior') { mt.transparent = true; mt.opacity = n === 'vidrio' ? .12 : .1; mt.roughness = .05; mt.metalness = 0; mt.depthWrite = false; }
      else if (n in IMG && tex(n)) { planarUV(m); if (!MC[n]) { const c = mt.clone(); c.map = tex(n); c.color.set(0xffffff); c.transparent = /picto|vinilo/.test(n); if (IMG[n]) { c.emissiveMap = c.map; c.emissive = new THREE.Color(0xffffff); c.emissiveIntensity = IMG[n]; } MC[n] = c; } m.material = MC[n]; }
      else if (mt.emissive && mt.emissive.getHex() > 0) mt.emissiveIntensity = 1.8; }); }
  // paisaje quieto tras las ventanas
  function land() { { const d = 7.5, w = 70, h = 16; const W = 2048, H = 512, c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d'); 
    const wave = (x, s, f) => f.reduce((a, [k, q], i) => a + q * Math.sin(x / W * Math.PI * 2 * k + s * (i + 1)), 0), band = (b, a, col, s, f) => { g.fillStyle = col; g.beginPath(); g.moveTo(0, H); for (let x = 0; x <= W; x += 4) g.lineTo(x, b - a * wave(x, s, f)); g.lineTo(W, H); g.fill(); };
    const gr = g.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, '#9fb6cf'); gr.addColorStop(.5, '#d3dde4'); gr.addColorStop(.66, '#e4e6e2'); g.fillStyle = gr; g.fillRect(0, 0, W, H); band(318, 46, '#a7b2bb', 1, [[2, .55], [5, .3], [13, .15]]); band(336, 30, '#8f9c8d', 2.4, [[3, .5], [7, .35], [17, .15]]); band(352, 14, '#b5ab83', 4.1, [[4, .6], [11, .4]]); g.fillStyle = '#c6bd96'; g.fillRect(0, 395, W, H);
    [-1, 1].forEach(sg => { const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; t.repeat.x = w / 30; const p = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: t, toneMapped: false })); p.position.set(0, floorY + 2.7, sg * d); if (sg > 0) p.rotation.y = Math.PI; scene.add(p); }); } }

  // ---------- carga
  const got = o.glb.map(() => 0), G = await Promise.all(o.glb.map((u, i) => new Promise((ok, ko) => loader.load(u, ok, e => { got[i] = e.total ? e.loaded / e.total : 0; o.onProgress && o.onProgress(got.reduce((a, b) => a + b) / got.length); }, ko))));
  const SAN = {}; for (const n in DATA.n) SAN[THREE.PropertyBinding.sanitizeNodeName(n)] = n;
  G.forEach(g => { let dyn = false; const f = []; g.scene.traverse(n => { const k = SAN[n.name]; if (k && !nodes[k]) { nodes[k] = n; f.push(k); dyn = true; } });
    // los estados se refieren al nodo original; la malla cuantizada lleva su propia escala, que se guarda en un nodo interior
    f.forEach(k => { const n = nodes[k], a = E.states.ring[k]; n.updateMatrix(); const Q = tmp.clone().fromArray(a, 1).invert().multiply(n.matrix), w = new THREE.Group(); n.parent.add(w); w.add(n); Q.decompose(n.position, n.quaternion, n.scale); nodes[k] = w; }); if (g.scene.getObjectByName('SUELO_suelo_vinilico')) floorY = new THREE.Box3().setFromObject(g.scene).max.y; scene.add(g.scene); f.forEach(k => { const d = decomp(E.states[k.startsWith('PROY') ? 'proy' : 'ring'][k]); nodes[k].position.copy(d.p); nodes[k].quaternion.copy(d.q); nodes[k].scale.copy(d.s); }); g.scene.updateMatrixWorld(true); fix(g.scene, dyn); });
  land();

  // ---------- sillas y mesas
  const CH = {}, folded = []; let FOLD, cur = o.k, PB = null, anim = null;
  const m1 = new THREE.Matrix4(), m3 = new THREE.Matrix4(), LED = [0x2bd96b, 0xffa928, 0x4a5262].map(c => new THREE.Color(c));
  for (let id = 1; id <= 20; id++) { const parts = Object.keys(nodes).filter(n => n.startsWith('SV4_' + id + '_')); if (!parts.length) continue;
    const rig = new THREE.Group(); rig.matrixAutoUpdate = false; nodes[parts[0]].parent.add(rig); parts.forEach(n => rig.add(nodes[n]));
    const led = []; ['led', 'difusor'].forEach(q => nodes[`SV4_${id}_${q}`] && nodes[`SV4_${id}_${q}`].traverse(m => { if (m.isMesh) { m.material = m.material.clone(); led.push(m.material); } })); CH[id] = { rig, parts, led }; }
  { const b = nodes.ALMA_silla_1, st = Object.keys(E.states).find(k => E.states[k].ALMA_silla_1[0]) || 'stow', a = E.states[st].ALMA_silla_1;
    FOLD = { M: new THREE.Matrix4().fromArray(a, 1), th: yawOf(a) }; FOLD.p = new THREE.Vector3().setFromMatrixPosition(FOLD.M);
    for (let i = 0; i < 20; i++) { const c = b.clone(true); c.matrixAutoUpdate = false; c.visible = false; b.parent.add(c); folded.push(c); } }
  const put = (n, d) => { const q = nodes[n]; q.position.copy(d.p); q.quaternion.copy(d.q); q.scale.copy(d.s); q.visible = d.vis; };
  const setLed = (id, k) => { const c = CH[id]; if (!c || c.k === k) return; c.k = k; c.led.forEach(m => { m.emissive.copy(LED[k]); m.emissiveIntensity = k === 2 ? .25 : 2.4; m.color.copy(LED[k]); }); };
  function settle(k) { for (const id in CH) { CH[id].rig.matrix.identity(); CH[id].rig.matrixWorldNeedsUpdate = true; CH[id].rig.visible = true; setLed(id, 0); } folded.forEach(f => f.visible = false); for (const n in nodes) if (E.states[k][n]) put(n, decomp(E.states[k][n])); PB = anim = null; cur = k; dirty = true; }
  function setRef(id, k) { const c = CH[id]; if (!c) return; c.ref = k; const a = E.states[k][`SV4_${id}_cubierta_base`]; c.MA = new THREE.Matrix4().fromArray(a, 1); c.MAi = c.MA.clone().invert(); c.p = new THREE.Vector3().setFromMatrixPosition(c.MA); c.th = yawOf(a); c.parts.forEach(n => { const v = E.states[k][n]; if (v) { put(n, decomp(v)); nodes[n].visible = true; } }); }
  function pose(M, Mi, p, th0, x, z, th, s, out) { out.multiplyMatrices(M, m1.makeScale(1, 1, s)); if (Mi) out.multiply(Mi); out.premultiply(m3.makeTranslation(-p.x, -p.y, -p.z)); out.premultiply(m3.makeRotationY(th - th0)); out.premultiply(m3.makeTranslation(x, p.y, z)); }
  function go(k) { const a = PB ? PB.k : cur; if (k === a) return; if (/^proy/.test(k) !== /^proy/.test(a)) view(k); if (PB) settle(PB.k); if (still) return settle(k);
    const sim = globalThis.ORIGON_SILLAS.simulate(E, cur, k, hOf(cur), hOf(k));
    const has = (s, id) => E.states[s][`SV4_${id}_cubierta_base`][0];
    sim.ids.forEach(id => { setRef(id, has(cur, id) ? cur : has(k, id) ? k : 'giant'); if (CH[id]) CH[id].next = has(k, id) ? k : null; });
    for (const n in nodes) if (/^ALM[AB]_silla_/.test(n)) nodes[n].visible = false;
    PB = { k, sim, f: Math.max(1, sim.tTotal / 9), t: 0 }; }
  function stepAnim(dt) { if (!anim) return; anim.t += dt; const u = Math.min(1, anim.t / anim.d), e = u < .5 ? 4 * u ** 3 : 1 - (-2 * u + 2) ** 3 / 2;
    for (const [q, a, b] of anim.L) { q.position.lerpVectors(a.p, b.p, e); q.quaternion.slerpQuaternions(a.q, b.q, e); q.scale.lerpVectors(a.s, b.s, e); q.visible = a.vis && b.vis ? true : e < .5 ? a.vis : b.vis; } if (u >= 1) anim = null; }
  function stepPB(dt) { if (!PB) return; const { sim } = PB; PB.t += dt * PB.f; const tt = Math.min(PB.t, sim.tTotal), fi = tt / sim.dt, n = sim.frames.length, i0 = Math.min(Math.floor(fi), n - 1), F0 = sim.frames[i0], F1 = sim.frames[Math.min(i0 + 1, n - 1)], a = Math.min(1, fi - i0); let fk = 0;
    sim.ids.forEach((id, j) => { const c = CH[id]; if (!c) return; const q = j * 6; let d = F1[q + 2] - F0[q + 2]; d = Math.atan2(Math.sin(d), Math.cos(d)); const mix = i => F0[q + i] + (F1[q + i] - F0[q + i]) * a, x = mix(0), z = mix(1), th = F0[q + 2] + d * a, pk = F0[q + 5] > .5, u = pk ? 1 : mix(3);
      if (u >= .5 && c.next && c.ref !== c.next) setRef(id, c.next);
      pose(c.MA, c.MAi, c.p, c.th, x, z, th, Math.max(1 - u, .03), c.rig.matrix); c.rig.matrixWorldNeedsUpdate = true; c.rig.visible = u < .5;
      if (u >= .5 && fk < 20) { const f = folded[fk++]; pose(FOLD.M, null, FOLD.p, FOLD.th, x, z, th, Math.max(u, .03), f.matrix); f.matrixWorldNeedsUpdate = true; f.visible = true; }
      setLed(id, pk ? 2 : F0[q + 4]); });
    for (let i = fk; i < 20; i++) folded[i].visible = false;
    if (sim.tables && !PB.m && tt >= sim.tables.start) { PB.m = 1; anim = { t: 0, d: Math.max(1.2, sim.tables.dur / PB.f), L: [] }; for (const n in nodes) if (/^(MESA_|ABANICO_|PROY_|PERS_)/.test(n)) { const q = nodes[n], b = E.states[PB.k][n]; if (b) anim.L.push([q, { vis: q.visible, p: q.position.clone(), q: q.quaternion.clone(), s: q.scale.clone() }, decomp(b)]); } }
    if (PB.t >= sim.tTotal && !anim) settle(PB.k); }

  // ---------- mirar y avanzar
  const HOME = k => /^proy/.test(k) ? [1.2, Math.PI / 2] : [-6.6, -Math.PI / 2], ini = HOME(o.k);
  const P = { x: ini[0], to: null, yaw: ini[1], pitch: -.1, mv: 0, v: 0 }; let drag = null;
  const view = k => { const [x, y] = HOME(k); P.to = { t: 0, x0: P.x, x, y0: P.yaw, dy: Math.atan2(Math.sin(y - P.yaw), Math.cos(y - P.yaw)), p0: P.pitch }; dirty = true; };
  const el = R.domElement; el.tabIndex = 0; el.setAttribute('role', 'application'); el.setAttribute('aria-label', o.label || ''); el.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;display:block;cursor:grab;touch-action:pan-y'; host.appendChild(el);
  el.addEventListener('pointerdown', e => { P.to = null; drag = [e.clientX, e.clientY]; el.setPointerCapture(e.pointerId); el.style.cursor = 'grabbing'; });
  el.addEventListener('pointermove', e => { if (!drag) return; const s = e.pointerType === 'mouse' ? .0032 : .0055; P.yaw += (e.clientX - drag[0]) * s; P.pitch = Math.max(-1, Math.min(.9, P.pitch + (e.clientY - drag[1]) * s)); drag = [e.clientX, e.clientY]; dirty = true; });
  ['pointerup', 'pointercancel'].forEach(n => el.addEventListener(n, () => { drag = null; el.style.cursor = 'grab'; }));
  const KEY = { ArrowUp: 1, KeyW: 1, ArrowDown: -1, KeyS: -1 }, TURN = { ArrowLeft: 1, KeyA: 1, ArrowRight: -1, KeyD: -1 }; let turn = 0;
  el.addEventListener('keydown', e => { if (KEY[e.code]) { P.mv = KEY[e.code]; P.to = null; } else if (TURN[e.code]) turn = TURN[e.code]; else return; e.preventDefault(); });
  el.addEventListener('keyup', e => { if (KEY[e.code]) P.mv = 0; else if (TURN[e.code]) turn = 0; }); el.addEventListener('blur', () => { P.mv = turn = 0; });

  const fit = () => { const w = host.clientWidth, h = host.clientHeight; if (!w || !h) return; R.setSize(w, h, false); cam.aspect = w / h; cam.fov = w < h ? 76 : 62; cam.updateProjectionMatrix(); dirty = true; };
  const ro = new ResizeObserver(fit); ro.observe(host); fit(); settle(cur);
  let seen = true; const io = new IntersectionObserver(q => { seen = q[q.length - 1].isIntersecting; dirty = true; }); io.observe(host);
  const clock = new THREE.Clock();
  function dispose() { if (dead) return; dead = true; ro.disconnect(); io.disconnect(); scene.traverse(q => { if (q.geometry) q.geometry.dispose(); if (q.material) [].concat(q.material).forEach(m => { if (m.map) m.map.dispose(); m.dispose(); }); }); scene.environment.dispose(); R.dispose(); R.forceContextLoss(); el.remove(); }
  (function loop() { if (dead) return; if (!host.isConnected) return dispose(); requestAnimationFrame(loop); const dt = Math.min(clock.getDelta(), .1); if (!seen) return;
    stepAnim(dt); stepPB(dt);
    P.v += ((P.mv * (Math.sin(P.yaw) <= 0 ? 1 : -1) * 2.2) - P.v) * Math.min(1, dt * 6); if (turn) { P.yaw += turn * 1.4 * dt; dirty = true; }
    if (Math.abs(P.v) > .002) { P.x = Math.max(-9.7, Math.min(9.7, P.x + P.v * dt)); dirty = true; }
    if (P.to) { const c = P.to; c.t = still ? 1 : Math.min(1, c.t + dt / 1.6); const e = c.t * c.t * (3 - 2 * c.t); P.x = c.x0 + (c.x - c.x0) * e; P.yaw = c.y0 + c.dy * e; P.pitch = c.p0 + (-.1 - c.p0) * e; if (c.t >= 1) P.to = null; dirty = true; }
    if (!dirty && !PB && !anim) return; dirty = false;
    cam.position.set(P.x, floorY + 1.62, 0); cam.rotation.set(P.pitch, P.yaw, 0); R.render(scene, cam); })();
  const api = { go, walk: d => { P.mv = d; if (d) P.to = null; }, reset: () => view(PB ? PB.k : cur), get state() { return { cur, busy: !!PB, x: P.x, yaw: P.yaw, tris: R.info.render.triangles, calls: R.info.render.calls }; }, dispose };
  return api;
}
