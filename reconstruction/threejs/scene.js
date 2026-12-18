// FAZ 5 iterasyon 3 — Three.js 2.5D sahne: 3D ortam (mesh + ışık + gölge + sis) + kameraya bakan ışıksız
// 2D karakter kartları + ekran-uzayı altyazı. Deterministik: her kare yalnız timeline.json[f] durumundan üretilir.
// Girdi: /params.json (build_params.py), /timeline.json (export_timeline.py), /scene_config.json (build_scene_config.py)
import * as THREE from '/three/three.module.js';
import { makeCharPainter } from './chars.js';

const R = {};
window.R = R;

const srgb = (c) => new THREE.Color().setRGB(c[0] / 255, c[1] / 255, c[2] / 255, THREE.SRGBColorSpace);
const mix = (a, b, t) => a.map((v, i) => Math.round(v + (b[i] - v) * t));
const scl = (c, k) => c.map(v => Math.max(0, Math.min(255, Math.round(v * k))));
const css = (c, a = 1) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const U = (r, a, b) => a + (b - a) * r();

R.init = async function () {
  const [P, TL, CFG, MC] = await Promise.all(['params.json', 'timeline.json', 'scene_config.json', 'motion_config.json'].map(u => fetch(u).then(r => r.json())));
  Object.assign(R, { P, TL, CFG, MC });
  const W = P.video.width, H = P.video.height;
  R.W = W; R.H = H;
  const ff = new FontFace('InterXB', 'url(/font/caption.otf)');
  await ff.load(); document.fonts.add(ff);
  const canvas = document.createElement('canvas'); canvas.width = W; canvas.height = H;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true, alpha: false });
  renderer.setPixelRatio(1); renderer.setSize(W, H, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NoToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = CFG.key_light.shadow_edge === 'hard' ? THREE.PCFShadowMap : THREE.PCFSoftShadowMap;
  renderer.autoClear = false;
  R.renderer = renderer;
  R.out = document.createElement('canvas'); R.out.width = W; R.out.height = H; R.og = R.out.getContext('2d');
  R.charCanvas = document.createElement('canvas'); R.charCanvas.width = W; R.charCanvas.height = H;
  R.cg = R.charCanvas.getContext('2d');
  R.charCanvasF = document.createElement('canvas'); R.charCanvasF.width = W; R.charCanvasF.height = H; // FG prop'un önündeki roller
  R.cgF = R.charCanvasF.getContext('2d');
  R.painter = makeCharPainter(P, W, H);
  // ortam -> RT -> derecelendirme kazancı (MEC-LGT-001) -> ön plan prop'larının yalnız-derinlik geçişi
  // (ENV-LAYER-001/002 FG: gişe tezgâhı, masa + maketler; katman 1) -> karakter kartları (derinlik testli).
  // Not (iter3 R5 düzeltmesi): R1-R4'te derinlik, depthTest kapalı tam-ekran geçişte gl_FragDepth ile yazılmak
  // isteniyordu; GL'de derinlik testi kapalıyken derinlik tamponu güncellenmez, bu yüzden FG örtmesi çalışmıyordu.
  R.envRT = new THREE.WebGLRenderTarget(W, H, { samples: 0 });
  R.envRT.texture.colorSpace = THREE.SRGBColorSpace;
  R.gradeMat = new THREE.ShaderMaterial({
    uniforms: { tColor: { value: R.envRT.texture }, gain: { value: new THREE.Vector3(1, 1, 1) } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }',
    fragmentShader: 'uniform sampler2D tColor; uniform vec3 gain; varying vec2 vUv;' +
      'void main(){ vec4 c=linearToOutputTexel(texture2D(tColor,vUv)); gl_FragColor=vec4(clamp(c.rgb*gain,0.,1.),1.); }',
    depthTest: false, depthWrite: false,
  });
  R.depthOnlyMat = new THREE.MeshBasicMaterial({ colorWrite: false });
  R.gradeScene = new THREE.Scene();
  R.gradeScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), R.gradeMat));
  R.orthoCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  R.F = (H / 2) / Math.tan(CFG.vfov_deg.value * Math.PI / 360);
  R.shotIdx = -1;
  return { W, H, NF: P.video.frame_count };
};

// ------------------------------------------------------------------ yardımcılar
function canvasTex(w, h, draw, repeat) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(repeat[0], repeat[1]); }
  t.userData.canvas = c;
  return t;
}
function std(col, o = {}) {
  const rm = R.CFG.default_roughness_metalness.value;
  return new THREE.MeshStandardMaterial(Object.assign({ color: Array.isArray(col) ? srgb(col) : col, roughness: rm[0], metalness: rm[1] }, o));
}
const font = (px) => `${Math.max(6, Math.round(px))}px InterXB`;
function textTex(w, h, bg, lines, border) { // lines: [{t, y, size, col, stroke}]
  return canvasTex(w, h, (g) => {
    if (bg) { g.fillStyle = css(bg); g.fillRect(0, 0, w, h); }
    if (border) { g.strokeStyle = css(border[0]); g.lineWidth = border[1]; g.strokeRect(border[1] / 2, border[1] / 2, w - border[1], h - border[1]); }
    g.textAlign = 'center'; g.textBaseline = 'middle';
    for (const L of lines) {
      g.font = font(L.size);
      if (L.stroke) { g.lineWidth = L.stroke[1] * 2; g.strokeStyle = css(L.stroke[0]); g.lineJoin = 'round'; g.strokeText(L.t, (L.x ?? 0.5) * w, L.y * h); }
      g.fillStyle = css(L.col); g.fillText(L.t, (L.x ?? 0.5) * w, L.y * h);
    }
  });
}

function shotColors(shot) {
  const g = shot.grade, m = g.target_mean_rgb;
  const top = scl(m, g.luma_top_half / g.target_luma), bot = scl(m, g.luma_bottom_half / g.target_luma);
  const dom = g.dominant_colors.map(h => R.painter.hx(h));
  return { top, bot, dom };
}
function pick(cols, score, fb) { let best = null, bs = -1e9; for (const c of cols) { const s = score(c); if (s > bs) { bs = s; best = c; } } return best && bs > 0 ? best : fb; }

// ------------------------------------------------------------------ shot kurulumu
function buildShot(si) {
  const { P, TL, CFG, W, H, F } = R;
  const shot = P.shots[si], kind = shot.proxy_kind, s0 = shot.source_shots[0];
  const { top, bot, dom } = shotColors(shot);
  const reddish = pick(dom, c => c[0] - Math.max(c[1], c[2]) - 30, [176, 58, 46]);
  const yellow = pick(dom, c => c[0] + c[1] - 2.2 * c[2] - 120, [224, 165, 34]);
  const navy = pick(dom, c => c[2] - c[0] + 10, [36, 40, 62]);
  const r = rng(parseInt(s0.slice(-3)) * 7919 + 13);
  const scene = new THREE.Scene();
  const cs = new THREE.Scene(); // karakter kartı sahnesi (ışıksız)
  const highAngle = s0 === 'SHOT-003';
  const pitch = highAngle ? CFG.high_angle_pitch_deg.value * Math.PI / 180 : Math.atan((CFG.horizon_y_frac.value - 0.5) * H / F);
  const frame = new THREE.Object3D(); frame.rotation.x = pitch; frame.updateMatrixWorld(true); scene.add(frame);
  const cframe = new THREE.Object3D(); cframe.rotation.x = pitch; cs.add(cframe);
  const camPt = (u, v, D) => new THREE.Vector3((u - 0.5) * W / F * D, -(v - 0.5) * H / F * D, -D);
  const toWorld = (p) => frame.localToWorld(p.clone());
  const dirOf = (u, v) => toWorld(camPt(u, v, 1)).normalize();
  const sizeAt = (px, D) => px / F * D;
  const dyn = {}; // kare başına güncellenen nesneler
  // --- küre (ENV-PROP-001 / ENV-SPH-NNN)
  const SPH_R = Math.sqrt(Math.max(...P.props.sphere.screen_coverage_range) * W * H / Math.PI);
  const msph = shot.sphere;
  let hasSphere = ['interior_observatory'].includes(kind) || (kind === 'exterior_rooftop_site' && s0 !== 'SHOT-003') || (kind === 'interior_ticket_booth' && s0 !== 'SHOT-025');
  if (msph) hasSphere = !!msph.present;
  let sc = { cx: W / 2, cy: 0.30 * H, r: SPH_R };
  if (s0 === 'SHOT-001') sc = { cx: W / 2, cy: -0.07 * H, r: 0.75 * W };
  let measured = msph && msph.present && msph.cx_frac_W != null;
  if (measured) sc = { cx: msph.cx_frac_W * W, cy: msph.cy_frac_H * H, r: msph.r_frac_W * W };
  const ov = (R.overrides || {}).sphere && R.overrides.sphere[shot.id];
  if (ov) { sc = { cx: ov.cx * W, cy: ov.cy * H, r: ov.r * W }; hasSphere = true; }
  const Rs = CFG.sphere_world_diameter_m.value / 2;
  const Dsph = Rs * F / sc.r;
  const isExterior = kind.startsWith('exterior') && kind !== 'exterior_rooftop_site';
  const Dref = isExterior && !shot.cast.length ? CFG.exterior_ref_depth_m.value : Dsph;
  const Dc = shot.cast.length ? (isExterior ? CFG.exterior_ref_depth_m.value * 0.02 : Dsph * CFG.char_depth_over_sphere_depth.value) : Dref * CFG.char_depth_over_sphere_depth.value;
  const fd = CFG.fg_depth_factors.value;
  // --- karakter yerleşimi -> zemin yüksekliği
  const L = R.painter.layout(shot);
  let yFloor;
  if (L) {
    const feetW = toWorld(camPt(0.5, L.feet / H, Dc));
    const cl = CFG.floor_height_clamp_m_over_char_depth.value;
    yFloor = Math.max(-cl[1] * Dc, Math.min(-cl[0] * Dc, feetW.y));
  } else yFloor = -0.35 * Dc;
  if (highAngle) yFloor = -Dsph * 1.2;
  const floorHit = (u, v) => { const d = dirOf(u, v); return d.y < -1e-4 ? d.multiplyScalar(yFloor / d.y) : null; };
  // --- ışıklar (LGT-KEY-001, LGT-AMB-001)
  const LI = CFG.light_intensity.value;
  const interior = kind.startsWith('interior');
  const night = kind === 'exterior_typhoon_night' || kind === 'exterior_rain_street';
  const navyHue = scl(navy, 255 / Math.max(...navy)); // LGT-AMB-001 ambient_hue blue/navy (observed): gök rengi = baskın lacivertin tonu
  const skyPick = pick(dom, c => c[2] - c[0] - 5, top); // dış mekân gök kubbesi rengi = baskın mavi (palette.json shot baskın renkleri)
  const hemiSky = interior ? (R.CFG.interior_ambient_hue.use_navy_hue ? mix(navyHue, [255, 255, 255], 0.2) : mix(navy, [255, 255, 255], 0.35))
    : (R.CFG.exterior_sky_light_from_palette.value ? mix(skyPick, [255, 255, 255], 0.3) : mix(top, [255, 255, 255], 0.3));
  const hemi = new THREE.HemisphereLight(srgb(hemiSky), srgb(scl(bot, 0.6)), LI.hemi * (interior ? R.CFG.interior_hemi_factor.value : 1));
  scene.add(hemi);
  const key = new THREE.DirectionalLight(srgb(night ? [170, 180, 210] : [255, 244, 225]), night ? LI.key * 0.45 : LI.key);
  const sphW = toWorld(camPt(sc.cx / W, sc.cy / H, Dsph));
  const focus = isExterior ? toWorld(camPt(0.5, 0.5, Dref)) : sphW;
  const kd = new THREE.Vector3(...((interior && CFG.key_light.dir_vector_cam_space_interior) ? CFG.key_light.dir_vector_cam_space_interior.value : CFG.key_light.dir_vector_cam_space.value)).normalize(); // iç mekân: ayrı varsayım (LGT-KEY-001 yalnız k93-503 dış mekân)
  const span = isExterior ? Dref * 1.5 : Dsph * 1.6;
  key.position.copy(focus).add(kd.clone().multiplyScalar(span * 2));
  key.target.position.copy(focus); scene.add(key, key.target);
  if (CFG.cast_shadows_env.value && !isExterior) {
    key.castShadow = true; key.shadow.mapSize.set(1536, 1536);
    const c = key.shadow.camera; c.left = -span; c.right = span; c.top = span; c.bottom = -span; c.near = 0.1; c.far = span * 5;
    key.shadow.bias = -0.0008; key.shadow.normalBias = 0.02;
  }
  const add = (m, o = {}) => { m.castShadow = o.cast ?? true; m.receiveShadow = o.recv ?? true; (o.parent || scene).add(m); return m; };
  // ekran-bbox'ına oturan kutu: ön yüzü D derinliğinde bbox'ı kaplar (kamera-yerel), kalınlık geriye
  function fitBox(bb, D, thick, mat, parent = frame) {
    const p0 = camPt(bb[0], bb[1], D), p1 = camPt(bb[2], bb[3], D);
    const m = new THREE.Mesh(new THREE.BoxGeometry(Math.abs(p1.x - p0.x), Math.abs(p1.y - p0.y), thick), mat);
    m.position.set((p0.x + p1.x) / 2, (p0.y + p1.y) / 2, -D - thick / 2);
    return add(m, { parent });
  }
  function frontMats(sideMat, frontTex, o = {}) { // BoxGeometry malzeme sırası: +x,-x,+y,-y,+z(ön),-z
    const fm = std([255, 255, 255], Object.assign({ map: frontTex }, o));
    return [sideMat, sideMat, sideMat, sideMat, fm, sideMat];
  }
  // Taipei-101 benzeri bölümlü kule (ENV-LOC-003/004/006 kule bbox'ı)
  function towerFit(bb, D, col, dark, lit) {
    const g = new THREE.Group();
    const p0 = camPt(bb[0], bb[1], D), p1 = camPt(bb[2], bb[3], D);
    const w = Math.abs(p1.x - p0.x), h = Math.abs(p1.y - p0.y), segs = 8;
    const winTex = lit ? canvasTex(64, 128, (q, a, b) => { q.fillStyle = css(scl(col, 0.8)); q.fillRect(0, 0, a, b); const rr = rng(7); for (let y = 4; y < b; y += 10) for (let x = 4; x < a; x += 9) if (rr() < 0.5) { q.fillStyle = css(lit); q.fillRect(x, y, 5, 6); } }) : null;
    for (let k = 0; k < segs; k++) {
      const yb = h * k / segs * 0.9, ya = h * (k + 1) / segs * 0.9, inset = 0.06 + 0.025 * k;
      const rb = w * (0.5 - inset * 0.7), rt = w * (0.5 - inset);
      const m = new THREE.Mesh(new THREE.CylinderGeometry(rt * Math.SQRT2, rb * Math.SQRT2 * 0.92, ya - yb, 4, 1), std(k % 2 ? dark : col, lit ? { map: winTex, roughness: 0.5, metalness: 0.2, emissive: srgb([255, 255, 255]), emissiveMap: winTex, emissiveIntensity: 0.5 } : { roughness: 0.5, metalness: 0.2 }));
      m.rotation.y = Math.PI / 4; m.position.y = (ya + yb) / 2; g.add(m);
    }
    const sp = new THREE.Mesh(new THREE.CylinderGeometry(w * 0.02, w * 0.03, h * 0.18, 6), std(dark)); sp.position.y = h * 0.9 + h * 0.09; g.add(sp);
    g.position.set((p0.x + p1.x) / 2, Math.min(p0.y, p1.y), -D);
    frame.add(g); g.traverse(o => { o.castShadow = o.receiveShadow = true; });
    return g;
  }
  function city(n, vBase, hmin, hmax, Dmin, Dmax, cols, lit) {
    for (let i = 0; i < n; i++) {
      const bw = U(r, 0.08, 0.18), x = U(r, -0.05, 1.0), h = U(r, hmin, hmax), D = U(r, Dmin, Dmax), c = cols[i % cols.length];
      const tex = canvasTex(64, 128, (q, a, b) => {
        q.fillStyle = css(c); q.fillRect(0, 0, a, b);
        const rr = rng(i * 31 + 5);
        for (let y = 6; y < b - 4; y += 12) for (let xx = 5; xx < a - 6; xx += 11) if (rr() < (lit ? 0.45 : 0.8)) { q.fillStyle = lit ? css(lit) : css(scl(c, 0.82)); q.fillRect(xx, y, 6, 7); }
      });
      fitBox([x, vBase - h, x + bw, vBase], D, sizeAt(bw * W, D), std(c, lit ? { map: tex, emissive: srgb([255, 255, 255]), emissiveMap: tex, emissiveIntensity: 0.5 } : { map: tex }));
    }
  }
  function floorDecal(text, v0, v1, col, size = 0.55) { // zemin yazısı: ekran bandına düşen zemin şeridi
    const a = floorHit(0.5, v0), b = floorHit(0.5, Math.min(v1, 0.995));
    if (!a || !b) return;
    const zFar = a.z, zNear = b.z, depthMid = -((a.z + b.z) / 2);
    const wW = sizeAt(W * 1.0, depthMid);
    const tex = textTex(1024, 256, null, [{ t: text, y: 0.5, size: 256 * 0.62 * size / 0.55, col }]);
    const m = new THREE.Mesh(new THREE.PlaneGeometry(wW, Math.abs(zNear - zFar)), std([255, 255, 255], { map: tex, transparent: true, roughness: 0.6 }));
    m.rotation.x = -Math.PI / 2; m.position.set(a.x * 0 + b.x * 0, yFloor + 0.003, (zNear + zFar) / 2);
    add(m, { cast: false });
  }
  function bgGradient(c0, c1) { scene.background = canvasTex(4, 256, (q, a, b) => { const gr = q.createLinearGradient(0, 0, 0, b); gr.addColorStop(0, css(c0)); gr.addColorStop(1, css(c1)); q.fillStyle = gr; q.fillRect(0, 0, a, b); }); }
  // --- küre mesh'i: yatay plaka katmanlı lathe (ENV-PROP-001 geometry) + '660 TON' etiketi + halatlar (ENV-PROP-002)
  let sphere = null;
  if (hasSphere) {
    const gold = P.props.sphere.gold.map(h => R.painter.hx(h));
    const gLight = gold.reduce((a, b) => (a[0] + a[1] + a[2] > b[0] + b[1] + b[2] ? a : b)), gDark = gold.reduce((a, b) => (a[0] + a[1] + a[2] < b[0] + b[1] + b[2] ? a : b));
    const pts = [], N = 22;
    for (let k = 0; k < N; k++) {
      const y0 = -1 + 2 * k / N, y1 = -1 + 2 * (k + 1) / N, rr = (y) => Math.sqrt(Math.max(0, 1 - y * y));
      const gi = R.CFG.sphere_groove_inset.value; pts.push(new THREE.Vector2(rr(y0) * gi * Rs, y0 * Rs), new THREE.Vector2(rr(y0 + 0.012) * Rs, (y0 + 0.012) * Rs), new THREE.Vector2(Math.max(rr(y1 - 0.012), rr(y0 + 0.012)) * Rs * 1.0, (y1 - 0.012) * Rs), new THREE.Vector2(rr(y1) * gi * Rs, y1 * Rs));
    }
    const grm = CFG.gold_roughness_metalness.value;
    sphere = new THREE.Group();
    const body = new THREE.Mesh(new THREE.LatheGeometry(pts, 64), std(gLight, { roughness: grm[0], metalness: grm[1], emissive: srgb(scl(gDark, 0.25)) }));
    sphere.add(body);
    // '660 TON' etiketi: düz düzlem oluk sırtlarıyla kesişiyordu (penetrasyon, iter3 test karesi f765) ->
    // küre yüzeyini 1.012R yarıçapta izleyen kabuk dilimi; yükseklik CAM-RULE-002 (yazı y %20-35) -> merkezin ~0.34R üstü
    const lab = textTex(1024, 256, null, [{ t: P.props.sphere.label, y: 0.5, size: 170, col: scl(gDark, 0.45) }]);
    const lp = new THREE.Mesh(new THREE.SphereGeometry(Rs * 1.012, 48, 12, 0, R.CFG.sphere_label.phi_len.value, 0, R.CFG.sphere_label.theta_len.value),
      std([255, 255, 255], { map: lab, transparent: true, alphaTest: 0.35, roughness: 0.6, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }));
    sphere.add(lp); sphere.userData.label = lp;
    const ropeMat = std(yellow, { roughness: 0.7 });
    for (let i = 0; i < 7; i++) {
      const a = (i - 3) / 3 * 0.85, x0 = a * Rs * 0.85, len = Rs * 6;
      const rope = new THREE.Mesh(new THREE.CylinderGeometry(Rs * 0.035, Rs * 0.035, len, 8), ropeMat);
      rope.position.set(x0 * 1.15, Rs * 0.6 + len / 2, 0); rope.rotation.z = -a * 0.18; sphere.add(rope);
    }
    sphere.traverse(o => { o.castShadow = true; o.receiveShadow = true; });
    const sp = camPt(sc.cx / W, sc.cy / H, Dsph);
    sphere.position.copy(sp); frame.add(sphere); sphere.updateMatrixWorld(true);
    { // etiket kabuğunu kameraya dönük merkeze döndür (SphereGeometry: x=-cos(phi)sin(th), y=cos(th), z=sin(phi)sin(th))
      const tc = sp.clone().negate().normalize(), L = R.CFG.sphere_label;
      const phiC = Math.atan2(tc.z, -tc.x), elev = Math.asin(Math.max(-1, Math.min(1, tc.y))) + Math.asin(L.elev_over_r.value);
      lp.geometry.dispose();
      lp.geometry = new THREE.SphereGeometry(Rs * 1.012, 48, 12, phiC - L.phi_len.value / 2, L.phi_len.value, Math.PI / 2 - elev - L.theta_len.value / 2, L.theta_len.value);
    }
    dyn.sphere = { obj: sphere, base: sp.clone(), D: Dsph, amp: shot.source_shots.some(s => s in P.oscillation.amplitude_by_source_shot) };
  }
  const sphFloor = new THREE.Vector3(sphW.x, yFloor, sphW.z);
  // --- konuma göre ortam
  if (kind === 'interior_observatory' || kind === 'interior_ticket_booth') {
    const wall = R.CFG.interior_ambient_hue.use_navy_hue ? navy : mix(navy, top, 0.3); // ENV-LOC-002 walls: koyu mavi (observed)
    scene.background = null; bgGradient(scl(wall, 0.8), wall);
    const tileTex = canvasTex(128, 128, (q, a, b) => { q.fillStyle = css(scl(navy, 0.85)); q.fillRect(0, 0, a, b); q.strokeStyle = css(mix(navy, yellow, 0.55)); q.lineWidth = 5; q.strokeRect(0, 0, a, b); }, [1, 1]);
    const tile = Dc * 0.18;
    tileTex.repeat.set(1 / tile, 1 / tile);
    const holeR = Rs * 1.25;
    const shp = new THREE.Shape(); const S2 = Dsph * 8; shp.moveTo(-S2, -S2); shp.lineTo(S2, -S2); shp.lineTo(S2, S2); shp.lineTo(-S2, S2); shp.closePath();
    if (hasSphere) { const hole = new THREE.Path(); hole.absarc(sphFloor.x, -sphFloor.z, holeR, 0, Math.PI * 2, true); shp.holes.push(hole); }
    const floor = new THREE.Mesh(new THREE.ShapeGeometry(shp, 48), std(scl(navy, 0.6), { map: tileTex, roughness: 0.7, metalness: 0.0 }));
    floor.rotation.x = -Math.PI / 2; floor.position.y = yFloor; add(floor, { cast: false });
    const Rw = Dsph * 0.75;
    const wallTex = canvasTex(512, 128, (q, a, b) => { const gr = q.createLinearGradient(0, 0, 0, b); gr.addColorStop(0, css(scl(wall, 0.75))); gr.addColorStop(1, css(wall)); q.fillStyle = gr; q.fillRect(0, 0, a, b); q.strokeStyle = css(scl(wall, 0.6)); q.lineWidth = 3; for (let x = 0; x < a; x += 32) { q.beginPath(); q.moveTo(x, 0); q.lineTo(x, b); q.stroke(); } }, [6, 1]);
    const wallH = Dsph * 1.6;
    const wm = new THREE.Mesh(new THREE.CylinderGeometry(Rw, Rw, wallH, 96, 1, true), std(wall, { map: wallTex, side: THREE.BackSide, roughness: 0.6 }));
    wm.position.set(sphFloor.x, yFloor + wallH / 2, sphFloor.z); add(wm, { cast: false });
    // tavan halkası (mavi emisif) + duvar bilgi ekranları (ENV-PROP-017) / ters açıda pencereler (SHOT-025)
    const ring = new THREE.Mesh(new THREE.TorusGeometry(Rw * 0.98, Rs * 0.06, 8, 96), std(mix(navy, [120, 170, 255], 0.5), { emissive: srgb(mix(navy, [90, 140, 255], 0.5)), emissiveIntensity: 0.8 }));
    ring.rotation.x = Math.PI / 2; ring.position.set(sphFloor.x, yFloor + wallH * 0.92, sphFloor.z); add(ring, { cast: false });
    const scrY = toWorld(camPt(0.5, 0.08, Dsph + Rw)).y;
    if (s0 === 'SHOT-025') {
      const sky = pick(dom, c => c[2] - c[0] - 10, [120, 170, 220]);
      const wtex = canvasTex(256, 256, (q, a, b) => { q.fillStyle = css(mix(sky, [255, 255, 255], 0.3)); q.fillRect(0, 0, a, b); q.fillStyle = css(mix(sky, [40, 60, 70], 0.6)); q.beginPath(); q.moveTo(0, b * 0.78); q.lineTo(a * 0.4, b * 0.62); q.lineTo(a, b * 0.82); q.lineTo(a, b); q.lineTo(0, b); q.fill(); });
      for (let i = 0; i < 3; i++) fitBox([0.03 + i * 0.33, 0.08, 0.33 + i * 0.33, 0.62], Dsph * 1.3, 0.05, std([255, 255, 255], { map: wtex, emissive: srgb([255, 255, 255]), emissiveMap: wtex, emissiveIntensity: 0.9 }));
    } else {
      const stex = textTex(256, 96, scl(navy, 0.6), [{ t: '660 TON', y: 0.36, size: 30, col: [240, 240, 240] }, { t: '5,5 METRE', y: 0.72, size: 24, col: yellow }], [yellow, 6]);
      for (let i = -4; i <= 4; i++) {
        const ang = Math.PI + i * 0.32, sw = Rw * 0.28;
        const m = new THREE.Mesh(new THREE.PlaneGeometry(sw, sw * 0.375), std([255, 255, 255], { map: stex, emissive: srgb([255, 255, 255]), emissiveMap: stex, emissiveIntensity: 0.6 }));
        const px = sphFloor.x + Math.sin(ang) * Rw * 0.97, pz = sphFloor.z + Math.cos(ang) * Rw * 0.97;
        m.position.set(px, scrY, pz); m.lookAt(sphFloor.x, scrY, sphFloor.z); add(m, { cast: false });
      }
    }
    if (hasSphere) { // cam korkuluk + metal tırabzan (ENV-LOC-002 railing)
      const rh = Dc * 0.28;
      const glass = new THREE.Mesh(new THREE.CylinderGeometry(holeR * 1.02, holeR * 1.02, rh, 96, 1, true), new THREE.MeshStandardMaterial({ color: srgb(mix(top, [220, 230, 245], 0.35)), transparent: true, opacity: 0.35, roughness: 0.1, metalness: 0.0, side: THREE.DoubleSide, depthWrite: false }));
      glass.position.set(sphFloor.x, yFloor + rh / 2, sphFloor.z); add(glass, { cast: false });
      const rail = new THREE.Mesh(new THREE.TorusGeometry(holeR * 1.02, rh * 0.05, 8, 96), std([200, 205, 215], { metalness: 0.7, roughness: 0.3 }));
      rail.rotation.x = Math.PI / 2; rail.position.set(sphFloor.x, yFloor + rh, sphFloor.z); add(rail);
      const pit = new THREE.Mesh(new THREE.CylinderGeometry(holeR, holeR, Dsph, 64, 1, true), std(scl(navy, 0.5), { side: THREE.BackSide }));
      pit.position.set(sphFloor.x, yFloor - Dsph / 2, sphFloor.z); add(pit, { cast: false });
    }
    floorDecal(P.props.floor_text_B.text, P.props.floor_text_B.y_band[0], P.props.floor_text_B.y_band[1], yellow);
  } else if (kind === 'exterior_rooftop_site') {
    const sky = pick(dom, c => c[2] - c[0] - 5, top);
    const concrete = pick(dom, c => 60 - (Math.max(...c) - Math.min(...c)) + (c.reduce((a, b) => a + b) / 3 - 140) * 0.3, bot);
    bgGradient(mix(sky, top, 0.25), mix(sky, [235, 240, 245], 0.5));
    scene.fog = new THREE.Fog(srgb(mix(sky, [235, 240, 245], 0.5)), Dsph * 2, Dsph * CFG.atmospheric_perspective.fog_far_over_ref_depth.value);
    if (highAngle) { // SHOT-003: yüksek açı, kent dokusu üstünde çukur + disk yığını + vinç kancası
      const groundTex = canvasTex(512, 512, (q, a, b) => { q.fillStyle = css(mix(bot, [200, 200, 200], 0.4)); q.fillRect(0, 0, a, b); const rr = rng(3); for (let i = 0; i < 160; i++) { const c = dom[i % dom.length] || bot; q.fillStyle = css(mix(c, [200, 200, 200], 0.5)); q.fillRect(rr() * a, rr() * b, 15 + rr() * 45, 15 + rr() * 45); } }, [3, 3]);
      const g = new THREE.Mesh(new THREE.PlaneGeometry(Dsph * 20, Dsph * 20), std([255, 255, 255], { map: groundTex }));
      g.rotation.x = -Math.PI / 2; g.position.y = yFloor; add(g, { cast: false });
      const c0 = floorHit(0.5, 0.67), dist = c0.length(), pr = sizeAt(0.42 * W, dist) * 0.9;
      const pit = new THREE.Mesh(new THREE.CylinderGeometry(pr, pr, 0.2, 64), std(navy)); pit.position.set(c0.x, yFloor + 0.1, c0.z); add(pit);
      const ringY = new THREE.Mesh(new THREE.TorusGeometry(pr, pr * 0.03, 8, 64), std(yellow)); ringY.rotation.x = Math.PI / 2; ringY.position.set(c0.x, yFloor + 0.25, c0.z); add(ringY);
      const gold = P.props.sphere.gold.map(h => R.painter.hx(h)), dr = sizeAt(0.28 * W, dist) * 0.9, dh = dr * 0.12;
      for (let k = 0; k < 9; k++) { const d = new THREE.Mesh(new THREE.CylinderGeometry(dr, dr, dh * 0.9, 48), std(k % 2 ? gold[0] : gold[1], { roughness: 0.38, metalness: 0.55 })); d.position.set(c0.x, yFloor + 0.25 + dh * (k + 0.5), c0.z); add(d); }
      const cable = new THREE.Mesh(new THREE.CylinderGeometry(dr * 0.02, dr * 0.02, dist * 2, 6), std([40, 40, 40])); cable.position.set(c0.x, yFloor + dist, c0.z); add(cable);
      const hook = new THREE.Mesh(new THREE.BoxGeometry(dr * 0.3, dr * 0.2, dr * 0.3), std(yellow)); hook.position.set(c0.x, yFloor + 0.25 + dh * 12, c0.z); add(hook);
    } else {
      const holeR = Rs * 1.3;
      const shp = new THREE.Shape(); const S2 = Dsph * 8; shp.moveTo(-S2, -S2); shp.lineTo(S2, -S2); shp.lineTo(S2, S2); shp.lineTo(-S2, S2); shp.closePath();
      if (hasSphere) { const hole = new THREE.Path(); hole.absarc(sphFloor.x, -sphFloor.z, holeR, 0, Math.PI * 2, true); shp.holes.push(hole); }
      const ctex = canvasTex(256, 256, (q, a, b) => { q.fillStyle = css(mix(concrete, bot, 0.3)); q.fillRect(0, 0, a, b);  }, [1, 1]);
      ctex.repeat.set(1 / (Dc * 0.6), 1 / (Dc * 0.6));
      const floor = new THREE.Mesh(new THREE.ShapeGeometry(shp, 48), std(mix(concrete, bot, 0.3), { map: ctex }));
      floor.rotation.x = -Math.PI / 2; floor.position.y = yFloor; add(floor, { cast: false });
      if (hasSphere) {
        const pit = new THREE.Mesh(new THREE.CylinderGeometry(holeR, holeR, Dsph, 64, 1, true), std(navy, { side: THREE.BackSide })); pit.position.set(sphFloor.x, yFloor - Dsph / 2, sphFloor.z); add(pit, { cast: false });
        const rh = Dc * 0.3, rail = new THREE.Mesh(new THREE.TorusGeometry(holeR * 1.05, rh * 0.06, 8, 96), std(yellow)); rail.rotation.x = Math.PI / 2; rail.position.set(sphFloor.x, yFloor + rh, sphFloor.z); add(rail);
        for (let i = 0; i < 16; i++) { const a = i / 16 * Math.PI * 2, p = new THREE.Mesh(new THREE.CylinderGeometry(rh * 0.04, rh * 0.04, rh, 6), std(yellow)); p.position.set(sphFloor.x + Math.cos(a) * holeR * 1.05, yFloor + rh / 2, sphFloor.z + Math.sin(a) * holeR * 1.05); add(p); }
      }
      // kırmızı çelik kafes direkleri + çatı makası (ENV-LOC-001 walls)
      const Dt = Dsph * 0.9, steel = std(reddish, { roughness: 0.5, metalness: 0.3 });
      const yTopV = 0.0, floorV = (() => { const p = toWorld(camPt(0.5, 0.5, Dt)); p.y = yFloor; const l = frame.worldToLocal(p.clone()); return 0.5 - l.y / (-l.z) * F / H; })();
      for (const u of [0.04, 0.96]) fitBox([u - 16 / W, yTopV - 0.05, u + 16 / W, floorV], Dt, sizeAt(32, Dt), steel);
      fitBox([-0.1, -0.05, 1.1, 28 / H], Dt, sizeAt(40, Dt), steel);
      for (let x = -60; x < W + 60; x += 60) { const b = fitBox([x / W, 0, (x + 8) / W, 40 / H], Dt * 0.98, sizeAt(8, Dt), steel); b.rotation.z = 0.8; }
      const fa = P.props.floor_text_A; floorDecal(fa.text, fa.bbox[1], fa.bbox[3], yellow);
    }
  } else if (kind === 'exterior_panorama_day') {
    bgGradient(top, mix(top, bot, 0.5));
    scene.fog = new THREE.Fog(srgb(mix(top, [255, 255, 255], 0.3)), Dref * 0.8, Dref * CFG.atmospheric_perspective.fog_far_over_ref_depth.value);
    const green = pick(dom, c => c[1] - Math.max(c[0], c[2]) - 5, [60, 150, 70]);
    for (let i = 0; i < 7; i++) { // dağlar (ENV-LOC-003 bg)
      const u = -0.1 + i * 0.2, Dm = Dref * U(r, 2.2, 3.0), hgt = sizeAt(U(r, 0.14, 0.24) * H, Dm);
      const base = toWorld(camPt(u, 0.66, Dm));
      const m = new THREE.Mesh(new THREE.ConeGeometry(hgt * 1.6, hgt * 2, 7), std(mix(green, top, 0.45), { flatShading: true }));
      m.position.set(base.x, base.y + hgt * 0.6, base.z); add(m);
    }
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(Dref * 30, Dref * 30), std(mix(green, top, 0.3)));
    ground.rotation.x = -Math.PI / 2; ground.position.y = toWorld(camPt(0.5, 0.7, Dref * 1.2)).y; add(ground, { cast: false });
    city(16, 0.7, 0.03, 0.12, Dref * 0.9, Dref * 1.5, [mix(top, [230, 230, 230], 0.4), mix(top, [160, 170, 180], 0.5)]);
    towerFit(P.props.tower_bbox['SHOT-006'], Dref, [70, 160, 160], [50, 120, 125]);
    for (let i = 0; i < 70; i++) { // ön plan ağaç kümesi (ENV-LOC-003 fg)
      const u = U(r, -0.05, 1.05), v = U(r, 0.68, 1.02), rad = U(r, 0.05, 0.1) * W, Dt = Dref * U(r, 0.05, 0.12);
      const m = new THREE.Mesh(new THREE.IcosahedronGeometry(sizeAt(rad, Dt), 1), std(scl(green, U(r, 0.7, 1.15)), { flatShading: true }));
      m.position.copy(camPt(u, v, Dt)); frame.add(m);
    }
    const tb = P.props.title_2004;
    fitBox(tb.bbox, Dref * 0.9, 1, frontMats(std([60, 60, 60]), textTex(512, 176, null, [{ t: tb.lines[0], y: 0.28, size: 74, col: [255, 255, 255], stroke: [[40, 40, 40], 3] }, { t: tb.lines[1], y: 0.75, size: 74, col: yellow, stroke: [[40, 40, 40], 3] }]), { transparent: true }));
  } else if (kind === 'exterior_typhoon_night') {
    bgGradient(top, bot);
    scene.fog = new THREE.Fog(srgb(scl(top, 0.9)), Dref * 0.5, Dref * 3);
    city(12, 1.0, 0.15, 0.4, Dref * 0.5, Dref * 1.4, [scl(bot, 0.6), scl(bot, 0.8), scl(top, 0.7)], [230, 200, 110]);
    towerFit(P.props.tower_bbox['SHOT-011'], Dref, scl(top, 0.55), scl(top, 0.4), [240, 210, 120]);
    dyn.rain = true;
  } else if (kind === 'exterior_rain_street') { // gerçek 3D sokak: iki cephe + yol + neon + devrilen ağaç
    bgGradient(top, bot);
    const hc = CFG.street_camera_height_m.value; yFloor = -hc;
    scene.fog = new THREE.Fog(srgb(top), 25, 160);
    const facTex = (c) => canvasTex(128, 256, (q, a, b) => { q.fillStyle = css(c); q.fillRect(0, 0, a, b); const rr = rng(5); for (let y = 8; y < b; y += 22) for (let x = 6; x < a; x += 20) { q.fillStyle = rr() < 0.45 ? 'rgb(235,200,120)' : css(scl(c, 0.6)); q.fillRect(x, y, 12, 14); } }, [8, 2]);
    for (const [sx, c] of [[-1, scl(top, 0.75)], [1, scl(top, 0.65)]]) { // cepheler: ekranın sol/sağ üçte birini kaplayacak yakınlıkta (ENV-LOC-005)
      const t = facTex(c), m = new THREE.Mesh(new THREE.BoxGeometry(2, 30, 120), std(c, { map: t, emissive: srgb([255, 255, 255]), emissiveMap: t, emissiveIntensity: 0.35 })); m.position.set(sx * 3.0, yFloor + 15, -58); add(m);
    }
    const road = new THREE.Mesh(new THREE.PlaneGeometry(6.0, 140), std(scl(bot, 0.8), { roughness: 0.15, metalness: 0.2 })); road.rotation.x = -Math.PI / 2; road.position.set(0, yFloor, -62); add(road, { cast: false });
    const neon = [[230, 60, 90], [60, 200, 120], [240, 200, 60]];
    for (let i = 0; i < 8; i++) { const sx = i % 2 ? 1 : -1, m = new THREE.Mesh(new THREE.BoxGeometry(0.3, 2.2, 1.2), std(neon[i % 3], { emissive: srgb(neon[i % 3]), emissiveIntensity: 0.9 })); m.position.set(sx * 1.9, yFloor + U(r, 3, 9), -U(r, 10, 50)); add(m, { cast: false }); }
    const base = floorHit(0.8, 0.82) || new THREE.Vector3(3, yFloor, -12);
    const tree = new THREE.Group(); const th = sizeAt(260, -base.z);
    const trunk = new THREE.Mesh(new THREE.CylinderGeometry(th * 0.03, th * 0.035, th, 8), std([90, 60, 40])); trunk.position.y = th / 2; tree.add(trunk);
    const crown = new THREE.Mesh(new THREE.IcosahedronGeometry(th * 0.33, 1), std([50, 110, 60], { flatShading: true })); crown.position.y = th * 1.13; tree.add(crown);
    tree.position.copy(base); add(tree); tree.traverse(o => { o.castShadow = true; });
    dyn.tree = tree; dyn.rain = true;
  } else if (kind === 'exterior_day_street') {
    bgGradient(top, mix(top, bot, 0.6));
    scene.fog = new THREE.Fog(srgb(mix(top, [255, 255, 255], 0.3)), CFG.exterior_ref_depth_m.value * 0.5, CFG.exterior_ref_depth_m.value * 4);
    const Dx = CFG.exterior_ref_depth_m.value;
    city(12, 0.62, 0.15, 0.42, Dx * 0.4, Dx * 0.9, [mix(top, [235, 235, 235], 0.5), mix(top, [150, 160, 175], 0.5)]);
    towerFit(P.props.tower_bbox['SHOT-016'], Dx, [90, 140, 150], [60, 100, 110]);
    const road = new THREE.Mesh(new THREE.PlaneGeometry(Dc * 3, Dx * 2), std(scl(bot, 0.9))); road.rotation.x = -Math.PI / 2; road.position.set(0, yFloor, -Dx); add(road, { cast: false });
    const walk = new THREE.Mesh(new THREE.PlaneGeometry(Dx * 2, Dx * 2), std(scl(bot, 1.1))); walk.rotation.x = -Math.PI / 2; walk.position.set(-Dx - Dc * 1.5, yFloor + 0.01, -Dx); add(walk, { cast: false });
    fitBox([0, 0.5, 0.15, 0.75], Dc * 0.9, Dc * 0.2, std([40, 120, 70])); // devrik posta kutuları (ENV-LOC-006 fg_debris)
    fitBox([0.17, 0.55, 0.33, 0.75], Dc * 0.9, Dc * 0.2, std([200, 50, 50]));
    const up = camPt(0.875, 0.78, Dc * 0.85), um = new THREE.Mesh(new THREE.SphereGeometry(sizeAt(0.125 * W, Dc * 0.85), 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), std([230, 120, 40], { side: THREE.DoubleSide }));
    um.position.copy(up); um.rotation.z = Math.PI * 0.9; um.castShadow = true; frame.add(um);
    for (let i = 0; i < 60; i++) { const p = floorHit(U(r, 0, 1), U(r, 0.64, 1.0)); if (!p) continue; const l = new THREE.Mesh(new THREE.CircleGeometry(Dc * 0.012, 6), std([80, 170, 70])); l.rotation.x = -Math.PI / 2; l.position.copy(p).add(new THREE.Vector3(0, 0.002, 0)); add(l, { cast: false }); }
  }
  // --- set ve prop'lar
  const fgSnap = () => { const b = new Set(); scene.traverse(o => b.add(o)); return b; };
  const fgMark = (b) => scene.traverse(o => { if (o.isMesh && !b.has(o)) o.layers.enable(1); }); // FG örtücü (katman 1)
  let fgB = fgSnap();
  if (shot.sub_set && kind === 'exterior_rooftop_site') { // ENV-SET-001 ahşap masa + maketler (FG)
    const wood = pick(dom, c => (c[0] - c[2]) - Math.abs(c[1] - c[0] * 0.65) - 40, [150, 100, 55]);
    const Dt = Dc * fd.table;
    fitBox([-0.1, 0.66, 1.1, 0.72], Dt, Dc * 0.35, std(wood, { roughness: 0.6 }));
    fitBox([-0.1, 0.72, 1.1, 0.74], Dt, Dc * 0.05, std(scl(wood, 0.6)));
    for (const x of [0.06, 0.9]) fitBox([x, 0.74, x + 28 / W, 1.05], Dt + Dc * 0.02, sizeAt(28, Dt), std(scl(wood, 0.75)));
    const mp = P.props.models, Dm = Dc * fd.models;
    const segs = (bb, n, col, edge, inset) => { const g = new THREE.Group(); const yb = Math.min(bb[3], 0.66); for (let k = 0; k < n; k++) { const ya = yb - (yb - bb[1]) * (k + 1) / n, y0 = yb - (yb - bb[1]) * k / n; const m = fitBox([bb[0] + inset * k / W, ya + 3 / H, bb[2] - inset * k / W, y0], Dm, sizeAt((bb[2] - bb[0]) * W * 0.6, Dm), std(col), g); m.userData.k = k; } frame.add(g); return g; };
    if (s0 === 'SHOT-009') {
      let gb = mp.green_bbox; gb = [0.47 - (gb[2] - gb[0]) / 2, gb[1], 0.47 + (gb[2] - gb[0]) / 2, gb[3]];
      const pv = camPt((gb[0] + gb[2]) / 2, Math.min(gb[3], 0.66), Dm);
      const g = segs(gb, 8, [60, 160, 100], null, 4);
      const pivot = new THREE.Group(); pivot.position.copy(pv); frame.add(pivot);
      g.children.slice().forEach(m => { m.position.sub(pv); pivot.add(m); });
      dyn.sway = pivot;
      const fb = P.props.fan.bbox, fr = (fb[2] - fb[0]) / 2;
      const fan = new THREE.Mesh(new THREE.CylinderGeometry(sizeAt(fr * W, Dm), sizeAt(fr * W, Dm), sizeAt(10, Dm), 32), std([225, 230, 235]));
      fan.rotation.x = Math.PI / 2; fan.position.copy(camPt((fb[0] + fb[2]) / 2, fb[1] + fr * W / H, Dm)); frame.add(fan);
      fitBox([(fb[0] + fb[2]) / 2 - 6 / W, fb[1] + 2 * fr * W / H, (fb[0] + fb[2]) / 2 + 6 / W, 0.68], Dm, sizeAt(12, Dm), std([60, 60, 60]));
    } else {
      const gb = mp.grey_bbox;
      const g = segs(gb, 7, [150, 155, 165], null, 0);
      const pv = camPt(gb[2], Math.min(gb[3], 0.66), Dm);
      const upper = new THREE.Group(); upper.position.copy(pv); frame.add(upper);
      g.children.filter(m => m.userData.k >= 3).forEach(m => { m.position.sub(pv); upper.add(m); });
      dyn.broken = { obj: upper, pv: pv.clone(), dx: sizeAt(40, Dm), dy: sizeAt((gb[3] - gb[1]) * H * 0.45, Dm) };
      const gg = mp.green_bbox; const g2 = segs(gg, 8, [60, 160, 100], null, 4);
    }
  }
  fgMark(fgB); // ENV-LAYER-002 FG: ahşap masa + maketler (SHOT-007..009)
  const Dp = Dc * fd.info_props;
  if (shot.source_shots.includes('SHOT-013')) { // SAPMA sayacı (ENV-PROP-010; değer MOT-CNT-001)
    const b = P.oscillation.counter.bbox;
    const tex = canvasTex(512, 160, () => {});
    fitBox(b, Dp, Dc * 0.04, frontMats(std([15, 15, 18]), tex, { emissive: srgb([255, 255, 255]), emissiveMap: tex, emissiveIntensity: 0.35 }));
    fitBox([(b[0] + b[2]) / 2 - 6 / W, b[3], (b[0] + b[2]) / 2 + 6 / W, 0.86], Dp + Dc * 0.01, sizeAt(12, Dp), std([30, 30, 30]));
    dyn.counter = { tex, last: null };
  }
  if (P.props.arrow_board.shots.includes(s0)) { // KULE/TOP panosu + kaide (ENV-PROP-013)
    const ab = P.props.arrow_board;
    fitBox(ab.board_bbox, Dp, Dc * 0.03, frontMats(std([30, 60, 160]), textTex(330, 390, [30, 60, 160], [{ t: 'KULE →', x: 0.35, y: 0.1, size: 36, col: [255, 255, 255] }, { t: '← TOP', x: 0.62, y: 0.55, size: 36, col: [250, 200, 30] }], [[15, 25, 60], 6])));
    fitBox(ab.pedestal_bbox, Dp * 0.97, Dc * 0.12, std([35, 70, 170]));
    towerFit([ab.pedestal_bbox[0] + 0.05, ab.pedestal_bbox[1] - 0.16, ab.pedestal_bbox[2] - 0.05, ab.pedestal_bbox[1]], Dp * 0.97 - Dc * 0.06, [40, 140, 90], [25, 100, 60]);
  }
  if (P.props.invoice.shots.includes(s0)) { // fatura (ENV-PROP-015)
    const ib = P.props.invoice;
    fitBox(ib.bbox, Dp, Dc * 0.005, frontMats(std([250, 248, 240]), textTex(220, 230, [250, 248, 240], ib.text.map((t, k) => ({ t, y: (0.03 + k * 0.05) / (ib.bbox[3] - ib.bbox[1]) * 0.9 + 0.08, size: k < 2 ? 20 : 26, col: k !== 1 ? [200, 50, 40] : [40, 40, 40] })), [[200, 60, 50], 4])));
  }
  if (P.props.lasso.shots.includes(s0)) { // kement (ENV-PROP-011)
    const lb = P.props.lasso.bbox, D = Dc * 1.05, c = camPt((lb[0] + lb[2]) / 2, lb[1] + 0.06, D);
    const rx = sizeAt((lb[2] - lb[0]) / 2 * W, D), ry = sizeAt(0.06 * H, D);
    const t = new THREE.Mesh(new THREE.TorusGeometry(1, 0.035, 8, 64), std([150, 110, 60])); t.scale.set(rx, ry, rx); t.position.copy(c); add(t, { parent: frame });
  }
  if (shot.source_shots.includes('SHOT-010')) { // yıl tabelaları (ENV-PROP-009, MEC-TLP-001)
    const TP = P.timelapse, Dch = Dc * fd.chips, yb = P.props.year_chips.y_band;
    const cols = { 'kırmızı': [226, 54, 54], 'mor': [170, 60, 210], 'yeşil': [50, 170, 70], 'kırmızı-turuncu': [235, 80, 40], 'mavi': [40, 110, 220] };
    const goldMid = P.props.sphere.gold.map(h => R.painter.hx(h)).sort((a, b) => (a[0] + a[1] + a[2]) - (b[0] + b[1] + b[2]))[1];
    dyn.chips = TP.years.map((yr, i) => {
      const g = new THREE.Group();
      const cw = 0.28;
      const m = fitBox([0, yb[0] + 0.02, cw, yb[1] - 0.02], Dch, Dc * 0.03, frontMats(std(cols[TP.chip_colors[i]] || [200, 60, 60]), textTex(256, 100, cols[TP.chip_colors[i]] || [200, 60, 60], [{ t: String(yr), y: 0.5, size: 54, col: [255, 255, 255], stroke: [[60, 30, 30], 2] }], [[255, 255, 255], 5])), g);
      fitBox([cw / 2 - 4 / W, yb[1], cw / 2 + 4 / W, 0.62], Dch + Dc * 0.02, sizeAt(8, Dch), std(goldMid), g);
      frame.add(g); g.userData = { yr, D: Dch };
      return g;
    });
  }
  if (P.balance_board.visible_in.includes(s0) && L) { // denge tahtası + merdane (MEC-REA-001)
    const bb = P.balance_board.board_bbox_shot017, bwpx = (bb[2] - bb[0]) * W, pi = shot.cast.indexOf('patron'), D = Dc * fd.board;
    const cxp = L.xs[pi], fy = L.feet;
    const piv = camPt(cxp / W, (fy + 0.035 * H) / H, D);
    const roller = new THREE.Mesh(new THREE.CylinderGeometry(sizeAt(0.035 * H, D), sizeAt(0.035 * H, D), sizeAt(0.06 * H, D), 24), std([120, 80, 45]));
    roller.rotation.x = Math.PI / 2; roller.position.copy(piv); add(roller, { parent: frame });
    const pivot = new THREE.Group(); pivot.position.copy(piv); frame.add(pivot);
    const plank = new THREE.Mesh(new THREE.BoxGeometry(sizeAt(bwpx, D), sizeAt(0.018 * H, D), sizeAt(0.08 * H, D)), std([200, 145, 80]));
    plank.position.set(0, sizeAt(0.035 * H - 0.009 * H, D), 0); pivot.add(plank); plank.castShadow = true;
    dyn.board = pivot;
  }
  fgB = fgSnap();
  if (kind === 'interior_ticket_booth') { // gişe (ENV-PROP-016)
    const bp = P.props.booth, cy0 = s0 === 'SHOT-026' ? bp.counter_y_026[0] : 0.74, wr = s0 !== 'SHOT-024' ? 1.05 : 0.62, Db = Dc * fd.booth_counter;
    const slat = canvasTex(256, 128, (q, a, b) => { q.fillStyle = 'rgb(200,40,40)'; q.fillRect(0, 0, a, b); q.fillStyle = 'rgb(150,25,25)'; for (let x = 0; x < a; x += 16) q.fillRect(x, 0, 4, b); }, [4, 1]);
    fitBox([-0.05, cy0, wr, 1.1], Db, Dc * 0.3, std([200, 40, 40], { map: slat, roughness: 0.6 }));
    fitBox([-0.05, cy0 - 14 / H, wr, cy0], Db - Dc * 0.01, Dc * 0.32, std([240, 220, 200]));
    if (s0 !== 'SHOT-025') {
      const sb = s0 === 'SHOT-026' ? bp.sign_bbox_026 : [0.05, 0.3, 0.33, 0.38];
      fitBox(sb, Dc * fd.booth_sign, Dc * 0.04, frontMats(std([210, 35, 45]), textTex(256, 100, [210, 35, 45], [{ t: 'BİLET', y: 0.52, size: 56, col: [255, 255, 255] }], [[255, 230, 120], 7]), { emissive: srgb([255, 255, 255]), emissiveIntensity: 0.15 }));
      const pl = s0 === 'SHOT-026' ? bp.plate_bbox_026 : [0.04, 0.8, 0.36, 0.9];
      fitBox(pl, Db - Dc * 0.012, Dc * 0.008, frontMats(std([250, 250, 245]), textTex(300, 100, [250, 250, 245], [{ t: 'MERAK ETMEYİN', y: 0.3, size: 22, col: [30, 60, 160] }, { t: 'TOP DÜŞMEZ', y: 0.7, size: 32, col: [210, 35, 45] }], [[30, 60, 160], 5])));
    }
  }
  fgMark(fgB); // ENV-LAYER-001 FG: gişe tezgâhı (+ tabela, plaka)
  // --- karakter kartı: Dc derinliğinde, frustumu tam kaplayan, kameraya bakan ışıksız düzlem (CHR-RENDER-001)
  const cardTex = new THREE.CanvasTexture(R.charCanvas); cardTex.colorSpace = THREE.SRGBColorSpace; cardTex.generateMipmaps = false; cardTex.minFilter = THREE.LinearFilter;
  const card = new THREE.Mesh(new THREE.PlaneGeometry(W / F * Dc, H / F * Dc), new THREE.MeshBasicMaterial({ map: cardTex, transparent: true, toneMapped: false, depthWrite: false }));
  card.position.set(0, 0, -Dc); cframe.add(card);
  // FG prop'un ÖNÜNDE duran roller (scene_config.fg_occlusion.front_roles_by_shot; ör. SHOT-024 turist kuyruğu, EVT-EVENT-020):
  // aynı derinlik/yerleşim, derinlik testi yok (örtülmez). Diğer roller FG örtücülerin arkasında kalır.
  const fr = (CFG.fg_occlusion.front_roles_by_shot[s0] || []);
  const isFront = (role) => fr.some(p => role.startsWith(p));
  let cardF = null, cardTexF = null;
  if (shot.cast.some(isFront)) {
    cardTexF = new THREE.CanvasTexture(R.charCanvasF); cardTexF.colorSpace = THREE.SRGBColorSpace; cardTexF.generateMipmaps = false; cardTexF.minFilter = THREE.LinearFilter;
    cardF = new THREE.Mesh(new THREE.PlaneGeometry(W / F * Dc, H / F * Dc), new THREE.MeshBasicMaterial({ map: cardTexF, transparent: true, toneMapped: false, depthWrite: false, depthTest: false }));
    cardF.position.set(0, 0, -Dc); cardF.renderOrder = 1; cframe.add(cardF);
  }
  // yağmur (kare başına tohumlu çizgiler, kamera-yerel)
  if (dyn.rain) {
    const n = CFG.rain_segments.value, geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 6), 3));
    const lines = new THREE.LineSegments(geo, new THREE.LineBasicMaterial({ color: srgb([200, 210, 225]), transparent: true, opacity: 110 / 255, fog: false }));
    lines.frustumCulled = false; frame.add(lines); dyn.rainLines = lines;
  }
  return { shot, scene, cs, frame, cframe, card, cardTex, cardF, cardTexF, isFront, dyn, Dc, Dref: shot.cast.length ? Dc : Dref, Dsph, pitch, camPt, sizeAt, F, yFloor };
}

// ------------------------------------------------------------------ kare başına durum uygulama
function applyState(S, st, f) {
  const { P, W, H } = R, d = S.dyn;
  if (d.sphere) {
    const p = d.sphere.base.clone();
    if (d.sphere.amp) p.x += S.sizeAt(st.ball_dx * W, d.sphere.D);
    d.sphere.obj.position.copy(p);
  }
  if (d.counter && st.counter) {
    const [v, c] = st.counter;
    if (d.counter.last !== v) {
      const g = d.counter.tex.userData.canvas.getContext('2d'), w = 512, h = 160;
      g.fillStyle = 'rgb(15,15,18)'; g.fillRect(0, 0, w, h); g.strokeStyle = 'rgb(90,90,90)'; g.lineWidth = 8; g.strokeRect(4, 4, w - 8, h - 8);
      g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = 'rgb(240,240,240)'; g.font = font(26); g.fillText('SAPMA', w / 2, h * 0.17);
      g.fillStyle = c === 'kirmizi' ? 'rgb(230,40,40)' : 'rgb(250,200,30)'; g.font = font(86); g.fillText(`${v} CM`, w / 2, h * 0.62);
      d.counter.tex.needsUpdate = true; d.counter.last = v;
    }
  }
  if (d.chips) {
    const TP = P.timelapse, total = R.TL.chip_total_px, x_first = 0.05 * W, x_last_end = 0.38 * W;
    const ppy = (x_last_end - total - x_first) / (TP.years[TP.years.length - 1] - TP.years[0]);
    for (const g of d.chips) { const x = x_first + (g.userData.yr - TP.years[0]) * ppy + (st.chip_off_px || 0); g.position.x = S.sizeAt(x, g.userData.D); }
  }
  if (d.sway) d.sway.rotation.z = -(st.sway || 0) * Math.PI / 180;
  if (d.broken) {
    const b = d.broken;
    if (st.broken) { b.obj.rotation.z = -70 * Math.PI / 180; b.obj.position.set(b.pv.x + b.dx, b.pv.y - b.dy, b.pv.z); } else { b.obj.rotation.z = 0; b.obj.position.copy(b.pv); }
  }
  const G = R.groups();
  if (d.board) d.board.rotation.z = -((G.bal && st.mot && st.mot.bal != null) ? st.mot.bal : (st.board || 0)) * Math.PI / 180; // MOT-BAL-001/MOT-PUSH-001 ölçülen açı
  if (d.tree) d.tree.rotation.z = (st.tree_ang || 0) * Math.PI / 180;
  if (d.rainLines && !(R.groups().rain && R.TL.rain && R.TL.rain[S.shot.source_shots[0]])) {
    const rr = rng(10000 + f), a = d.rainLines.geometry.attributes.position.array, n = a.length / 6;
    for (let i = 0; i < n; i++) {
      const D = 2 + rr() * 30, u = -0.2 + rr() * 1.3, v = -0.1 + rr() * 1.1;
      const p = S.camPt(u, v, D), q = S.camPt(u + 14 / W, v + 60 / H, D);
      a.set([p.x, p.y, p.z, q.x, q.y, q.z], i * 6);
    }
    d.rainLines.geometry.attributes.position.needsUpdate = true;
  }
  if (S.cardF) {
    R.painter.paint(R.cg, S.shot, st, r => !S.isFront(r), G);
    R.painter.paint(R.cgF, S.shot, st, S.isFront, G); S.cardTexF.needsUpdate = true;
  } else R.painter.paint(R.cg, S.shot, st, null, G);
  S.cardTex.needsUpdate = true;
}

function makeCamera(S, st, withCam) {
  const { W, H, CFG } = R;
  const cam = new THREE.PerspectiveCamera(CFG.vfov_deg.value, W / H, 0.02, 20000);
  cam.rotation.x = S.pitch;
  // dolly (MEC-CAM-001, CAM-INF-002 paralaks): referans derinlikte ölçek S olacak şekilde ileri öteleme
  // İterasyon 5: st.cam2 (ölçülen yol; analysis/scripts/iter5/build_measured_motion.py) varsa ölçek (camS), öteleme (camT) ve dönme (camR) onunla değişir
  const G = R.groups(), c2 = (withCam && G.cam) ? st.cam2 : null;
  let Sc = withCam ? st.S : 1, dx = st.dx, dy = st.dy, rz = 0;
  if (c2) { if (G.camS && c2.S != null) Sc = c2.S; if (G.camT) { dx = c2.dx; dy = c2.dy; } if (G.camR) rz = c2.rot; }
  const dz = S.Dref * (1 - 1 / Sc);
  cam.position.copy(new THREE.Vector3(0, 0, -dz).applyEuler(cam.rotation));
  if (rz) cam.rotateZ(rz);
  if (withCam && (dx || dy)) cam.setViewOffset(W, H, -dx * W, -dy * H, W, H); // sarsıntı (MEC-FXS-001) / ölçülen öteleme
  cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
  return cam;
}

function renderTo(S, cam, gain) {
  const r = R.renderer;
  r.setRenderTarget(R.envRT); r.setClearColor(0x000000, 1); r.clear(true, true, true);
  r.render(S.scene, cam);
  r.setRenderTarget(null); r.clear(true, true, true);
  R.gradeMat.uniforms.gain.value.set(gain[0], gain[1], gain[2]);
  r.render(R.gradeScene, R.orthoCam);
  // FG örtücülerin yalnız-derinlik geçişi (renk yazılmaz; arka plan geçici olarak kapalı, aksi halde temizler/boyar)
  const bg = S.scene.background; S.scene.background = null; S.scene.overrideMaterial = R.depthOnlyMat; cam.layers.set(1);
  r.render(S.scene, cam);
  cam.layers.set(0); S.scene.overrideMaterial = null; S.scene.background = bg;
  r.render(S.cs, cam);
}

// MEC-LGT-001 derecelendirme kazancı: render.py grade_gains ile aynı formül; shot ortası, dolly öncesi.
// Işık yoğunlukları bilinmiyor (LGT unknowns: "luma_mean hedeflerine göre ayarla"): önce shot başı pozlama
// çarpanı ışıklara uygulanır (kazanç ~1'e yaklaşana dek, en çok 4 tur), sonra kalan kazanç sınırlanarak uygulanır.
function rawGains(S) {
  const { W, H } = R, shot = S.shot;
  const fmid = Math.floor((shot.start_frame + shot.end_frame) / 2), st = R.TL.frames[fmid];
  applyState(S, st, fmid);
  const cam = makeCamera(S, st, false);
  const r = R.renderer;
  r.setRenderTarget(R.envRT); r.setClearColor(0x000000, 1); r.clear(true, true, true); r.render(S.scene, cam);
  const px = new Uint8Array(W * H * 4); r.readRenderTargetPixels(R.envRT, 0, 0, W, H, px); r.setRenderTarget(null);
  let cd = R.cg.getImageData(0, 0, W, H).data;
  if (S.cardF) { // ön kart arka kartın üstünde: kapsama/renk birleşimi (over)
    const fd2 = R.cgF.getImageData(0, 0, W, H).data, m = new Uint8ClampedArray(cd.length);
    for (let i = 0; i < cd.length; i += 4) {
      const aF = fd2[i + 3] / 255, aB = cd[i + 3] / 255, a = aF + aB * (1 - aF);
      for (let c = 0; c < 3; c++) m[i + c] = a > 0 ? (fd2[i + c] * aF + cd[i + c] * aB * (1 - aF)) / a : 0;
      m[i + 3] = a * 255;
    }
    cd = m;
  }
  let cov = 0, ev = [0, 0, 0], ew = 0, ch = [0, 0, 0], cw = 0, n = 0;
  for (let y = 0; y < H; y += 2) for (let x = 0; x < W; x += 2) {
    const ie = ((H - 1 - y) * W + x) * 4, ic = (y * W + x) * 4, a = cd[ic + 3] / 255;
    n++; cov += a; const v = 1 - a; ew += v; cw += a;
    for (let c = 0; c < 3; c++) { ev[c] += px[ie + c] * v; ch[c] += cd[ic + c] * a; }
  }
  cov /= n; ev = ev.map(v => v / Math.max(1, ew)); ch = ch.map(v => v / Math.max(1, cw));
  const tgt = shot.grade.target_mean_rgb;
  return tgt.map((t, c) => (t - cov * ch[c]) / Math.max(1, (1 - cov) * ev[c]));
}
function gradeGains(S) {
  const cl = R.P.render_assumptions.grade_gain_clamp;
  const lights = [], emis = [];
  S.scene.traverse(o => { if (o.isLight) lights.push([o, o.intensity]); const ms = Array.isArray(o.material) ? o.material : o.material ? [o.material] : []; ms.forEach(m => { if (m.emissive && !emis.find(e => e[0] === m)) emis.push([m, m.emissiveIntensity]); }); });
  let expo = 1, g = rawGains(S);
  for (let it = 0; it < 4; it++) {
    const gm = (g[0] + g[1] + g[2]) / 3;
    if (gm >= cl[0] && gm <= cl[1]) break; // yalnız kazanç sınır dışındaysa ışık pozlaması değişir (tek tip kazanç tercih edilir)
    expo = Math.min(12, Math.max(0.2, expo * Math.pow(gm / Math.min(cl[1], Math.max(cl[0], gm)), 2.2) * (gm > 1 ? 1.15 : 0.87)));
    lights.forEach(([o, i0]) => { o.intensity = i0 * expo; }); emis.forEach(([m, e0]) => { m.emissiveIntensity = e0 * Math.min(expo, 3); });
    g = rawGains(S);
  }
  S.exposure = expo; S.rawGain = g;
  return g.map(v => Math.min(cl[1], Math.max(cl[0], v)));
}

function disposeScene(S) {
  for (const sc of [S.scene, S.cs]) sc.traverse(o => { if (o.geometry) o.geometry.dispose(); const ms = Array.isArray(o.material) ? o.material : o.material ? [o.material] : []; ms.forEach(m => { for (const k in m) if (m[k] && m[k].isTexture) m[k].dispose(); m.dispose(); }); });
  if (S.scene.background && S.scene.background.isTexture) S.scene.background.dispose();
}

// İterasyon 5: yağmur çizgileri ekran uzayında (rain_meas.py/rain_acf.py ölçümü: her karede bağımsız yeniden dağılım, ölçülen yön/uzunluk/kalınlık/yoğunluk)
function drawRain(g, rp, f) {
  const rr = rng(77000 + f), W = R.W, H = R.H, th = rp.angle_deg * Math.PI / 180, ux = Math.cos(th), uy = Math.sin(th);
  g.save(); g.lineCap = 'round'; g.strokeStyle = `rgba(${rp.color[0]},${rp.color[1]},${rp.color[2]},${rp.alpha})`;
  g.lineWidth = rp.width_px; g.beginPath();
  for (let i = 0; i < rp.count; i++) {
    const L = rp.len_px * (1 - rp.len_jitter + 2 * rp.len_jitter * rr()), x = -0.2 * W + 1.4 * W * rr(), y = -0.1 * H + 1.2 * H * rr();
    g.moveTo(x, y); g.lineTo(x + ux * L, y + uy * L);
  }
  g.stroke(); g.restore();
}
R.groups = () => Object.assign({}, R.MC.groups, (R.overrides || {}).groups || {});
R.renderFrame = function (f, opts = {}) {
  const st = R.TL.frames[f];
  if (st.si !== R.shotIdx) {
    if (R.cur) disposeScene(R.cur);
    R.cur = buildShot(st.si); R.shotIdx = st.si;
    R.cur.gain = opts.noGrade ? [1, 1, 1] : gradeGains(R.cur);
  }
  const S = R.cur;
  applyState(S, st, f);
  const cam = makeCamera(S, st, true);
  const Gf = R.groups(), fl = (Gf.flash && st.flash) ? 1 + st.flash : 1; // ölçülen şimşek ışık eğrisi (referans parlaklık)
  renderTo(S, cam, S.gain.map(x => x * fl));
  const g = R.og;
  g.drawImage(R.renderer.domElement, 0, 0);
  if (S.dyn.rain && Gf.rain && R.TL.rain && R.TL.rain[S.shot.source_shots[0]]) drawRain(g, R.TL.rain[S.shot.source_shots[0]], f); // ölçülen yağmur çizgileri (ekran uzayı)
  if (st.cap) { // MEC-CAP-001 ekran-uzayı altyazı
    const CP = R.P.captions, [txt, s] = st.cap;
    g.font = font(R.TL.caption_font_px * s); g.textAlign = 'center'; g.textBaseline = 'middle';
    g.lineJoin = 'round'; g.lineWidth = 2 * Math.max(1, Math.round(R.TL.caption_stroke_px * s)); g.strokeStyle = CP.stroke_color; g.fillStyle = CP.fill;
    g.strokeText(txt, CP.center_x_ratio * R.W, CP.center_y_ratio * R.H); g.fillText(txt, CP.center_x_ratio * R.W, CP.center_y_ratio * R.H);
  }
  return opts.raw ? null : R.out.toDataURL('image/png');
};
// İterasyon 5 (ölçüm yardımcısı): karakter kartının rol etiketli gri siluet maskesi (rol i -> gri (i+1)*40; kamera dâhil), analiz için; çıktı videosunu etkilemez.
R.renderMask = function (f) {
  const st = R.TL.frames[f];
  if (st.si !== R.shotIdx) { if (R.cur) disposeScene(R.cur); R.cur = buildShot(st.si); R.shotIdx = st.si; R.cur.gain = [1, 1, 1]; }
  const S = R.cur; applyState(S, st, f);
  const mk = () => { const c = document.createElement('canvas'); c.width = R.W; c.height = R.H; return c; };
  const acc = mk(), tmp = mk(), ag = acc.getContext('2d'), tg = tmp.getContext('2d'), G = R.groups();
  S.shot.cast.forEach((role, i) => {
    R.painter.paint(R.cg, S.shot, st, r => r === role, G);
    tg.globalCompositeOperation = 'source-over'; tg.clearRect(0, 0, R.W, R.H); tg.drawImage(R.charCanvas, 0, 0);
    tg.globalCompositeOperation = 'source-in'; const v = (i + 1) * 40; tg.fillStyle = `rgb(${v},${v},${v})`; tg.fillRect(0, 0, R.W, R.H);
    ag.drawImage(tmp, 0, 0);
  });
  R.cg.clearRect(0, 0, R.W, R.H); R.cg.drawImage(acc, 0, 0); R.cgF.clearRect(0, 0, R.W, R.H);
  S.cardTex.needsUpdate = true; if (S.cardTexF) S.cardTexF.needsUpdate = true;
  const cam = makeCamera(S, st, true), r = R.renderer;
  r.setRenderTarget(null); r.setClearColor(0x000000, 1); r.clear(true, true, true); r.render(S.cs, cam);
  R.og.fillStyle = '#000'; R.og.fillRect(0, 0, R.W, R.H); R.og.drawImage(r.domElement, 0, 0);
  return R.out.toDataURL('image/png');
};
R.shotInfo = () => R.cur ? { si: R.shotIdx, gain: R.cur.gain, exposure: R.cur.exposure, rawGain: R.cur.rawGain, Dc: R.cur.Dc, Dref: R.cur.Dref, Dsph: R.cur.Dsph, yFloor: R.cur.yFloor } : null;
