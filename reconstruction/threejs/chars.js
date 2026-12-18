// Karakter kartı çizimi (CHR-TMPL-001, CHR-FACE-001) — reconstruction/scenes/render.py draw_char/place_cast'ın
// Canvas2D portu. Kart ekran-uzayında (dolly öncesi, sarsıntısız) çizilir; scene.js onu karakter derinliğindeki
// kameraya bakan ışıksız düzleme (billboard) doku olarak uygular (CHR-RENDER-001 hipotezi, STY-STRUCT-001).

export function makeCharPainter(P, W, H) {
  const CH = P.characters, T = CH.template;
  const TH_THIN = T.outline_thin_ratio_h * H, TH_THICK = T.outline_thick_ratio_h * H;
  const hx = (h) => { h = h.replace('#', ''); return [0, 2, 4].map(i => parseInt(h.substr(i, 2), 16)); };
  const css = (c, a = 1) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
  const ell = (cx, cy, rx, ry, n = 36, a0 = 0, a1 = 2 * Math.PI) => {
    const full = a1 - a0 >= 2 * Math.PI - 1e-6, pts = [];
    for (let i = 0; i < n + (full ? 0 : 1); i++) pts.push([cx + rx * Math.cos(a0 + (a1 - a0) * i / n), cy + ry * Math.sin(a0 + (a1 - a0) * i / n)]);
    return pts;
  };
  const pill = (cx, top, w, h, n = 12) => {
    const r = w / 2;
    return ell(cx, top + r, r, r, n, Math.PI, 2 * Math.PI).concat(ell(cx, top + h - r * 1.05, r * 1.04, r * 1.05, n, 0, Math.PI));
  };
  const rot = (pts, deg, piv) => {
    const a = deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);
    return pts.map(([x, y]) => [piv[0] + (x - piv[0]) * c - (y - piv[1]) * s, piv[1] + (x - piv[0]) * s + (y - piv[1]) * c]);
  };
  function poly(g, pts, fill, stroke, lw) {
    g.beginPath(); pts.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.closePath();
    if (fill) { g.fillStyle = fill; g.fill(); }
    if (stroke) { g.strokeStyle = stroke; g.lineWidth = lw; g.lineJoin = 'round'; g.stroke(); }
  }
  function line(g, pts, col, lw) {
    g.beginPath(); pts.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y));
    g.strokeStyle = col; g.lineWidth = lw; g.lineCap = 'round'; g.lineJoin = 'round'; g.stroke();
  }
  const dot = (g, c, r, fill = '#000') => { g.beginPath(); g.arc(c[0], c[1], Math.max(0.5, r), 0, 2 * Math.PI); g.fillStyle = fill; g.fill(); };
  function shape(g, pts, fill, k = 1) { // kalın taraf sol-alt (STY-LINE-001)
    const thin = Math.max(1, Math.round(TH_THIN * k)), off = (TH_THICK - TH_THIN) * k * 0.7;
    poly(g, pts.map(([x, y]) => [x - off, y + off]), '#000');
    poly(g, pts, css(fill), '#000', thin);
  }
  function stick(g, a, b, w) { line(g, [a, b], '#000', Math.max(1, Math.round(w))); }

  function drawChar(g, role, cx, feet_y, HU, o = {}) {
    const spec = CH[role], lean = o.lean || 0, k = 1, piv = [cx, feet_y];
    const R = (pts) => rot(pts, lean, piv);
    const leg = spec.leg_length_HU * HU, bw = spec.body_width_HU * HU, bh = spec.body_visible_height_HU * HU;
    const limb = T.limb_thickness_HU * HU;
    let body_top = feet_y - leg - bh, bob = 0, lift = [0, 0], fdx = [0, 0];
    if (o.walk != null) { const s = Math.sin(2 * Math.PI * o.walk); lift = [Math.max(0, s) * 0.12 * HU, Math.max(0, -s) * 0.12 * HU]; bob = Math.abs(s) * 0.05 * HU; }
    if (o.cyc) { // MOT-CYC-001 parmak ucu yürüyüş (bacak salınımı/kaldırma HYP.cyc_leg_swing: hypothesis)
      const sw = o.cyc.lead % 2, u = o.cyc.u, lf = 0.10 * Math.sin(Math.PI * u) * HU;
      lift = [0, 0]; lift[sw] = lf; fdx = [0, 0]; fdx[sw] = (-0.15 + 0.30 * u) * HU; fdx[1 - sw] = (0.15 - 0.30 * u) * HU;
    }
    if (o.step) { lift = [o.step.lift[1] * 0.25 * HU, o.step.lift[0] * 0.25 * HU]; } // MOT-STEP-001: [arka, ön] (HYP.step_legs)
    body_top -= bob;
    [-0.22, 0.22].forEach((sx, i) => {
      const a = R([[cx + sx * bw, feet_y - leg - bob]])[0], b = R([[cx + sx * bw * 1.2 + fdx[i], feet_y - lift[i]]])[0];
      stick(g, a, b, limb); dot(g, b, limb * 1.1);
    });
    const sh_y = body_top + bh * 0.32;
    let late = null;
    const _hh = T.head_aspect_h_over_w * HU, _hcy = body_top - _hh * 0.38;
    for (const sgn of [-1, 1]) {
      let a = [cx + sgn * bw * 0.45, sh_y], b;
      const rest = [cx + sgn * (bw * 0.5 + 0.28 * HU), sh_y + T.arm_length_HU * HU * 0.85];
      if (o.arms_up) b = [cx + sgn * bw * 0.75, body_top - 0.75 * HU];
      else if (o.arms_out) b = [cx + sgn * (bw * 0.5 + 0.75 * HU), sh_y - 0.05 * HU]; // MOT-LEAN-001: kollar açık
      else if (o.chin && sgn < 0) b = [cx - 0.2 * HU, _hcy + _hh * 0.5 + 0.03 * HU]; // CHR-EXPR-009: el çenede (ekranda sol kol)
      else if (o.push && sgn < 0) { // MOT-PUSH-001 mühendisin itme kolu (HYP.push_arm_targets)
        const bent = [a[0] - 0.15 * HU, sh_y + 0.3 * HU], tg = o.push.target, t = o.push.t, lerp = (p, q, w) => [p[0] + (q[0] - p[0]) * w, p[1] + (q[1] - p[1]) * w];
        b = o.push.arm === 'bent' ? bent : o.push.arm === 'extend' ? lerp(bent, tg, t) : o.push.arm === 'contact' ? tg : lerp(tg, rest, t);
      } else b = rest;
      [a, b] = R([a, b]);
      if (o.chin && sgn < 0) { late = [a, b]; continue; } // çene kolu yüz çizildikten sonra (gövde/kafa üstüne)
      stick(g, a, b, limb); dot(g, b, T.hand_diameter_HU * HU / 2);
    }
    const body = pill(cx, body_top, bw, bh);
    shape(g, R(body), hx(spec.body_dark), k);
    const split = cx + bw * 0.08;
    poly(g, R(body.map(([x, y]) => [Math.min(x, split), y])), css(hx(spec.body_light)));
    poly(g, R(body), null, '#000', Math.max(1, Math.round(TH_THIN * k)));
    if (role === 'patron') {
      poly(g, R([[cx - 0.12 * HU, body_top + 0.02 * HU], [cx + 0.12 * HU, body_top + 0.02 * HU], [cx, body_top + 0.35 * HU]]), '#fff');
      poly(g, R([[cx - 0.04 * HU, body_top + 0.08 * HU], [cx + 0.04 * HU, body_top + 0.08 * HU], [cx + 0.05 * HU, body_top + 0.55 * HU], [cx, body_top + 0.62 * HU], [cx - 0.05 * HU, body_top + 0.55 * HU]]), css(hx(spec.tie)));
      dot(g, R([[cx - bw * 0.28, body_top + 0.3 * HU]])[0], 0.05 * HU, css(hx(spec.boutonniere)));
    }
    const hw = HU, hh = T.head_aspect_h_over_w * HU, hcy = body_top - hh * 0.38;
    const fillc = o.green ? hx(T.green_face_hex) : T.face_fill_rgb;
    shape(g, R(ell(cx, hcy, hw / 2, hh / 2, 40)), fillc, k);
    if (role === 'patron' && o.hair) poly(g, R(ell(cx, hcy, hw / 2, hh / 2, 20, Math.PI * 1.08, Math.PI * 1.92)), css(hx(o.hair)));
    if (role === 'muhendis' || role === 'isci') {
      shape(g, R(ell(cx, hcy - hh * 0.12, hw * 0.47, hh * 0.42, 20, Math.PI, 2 * Math.PI)), hx(spec.helmet), k * 0.7);
      if (role === 'muhendis') line(g, R([[cx - hw * 0.58, hcy - hh * 0.12], [cx + hw * 0.58, hcy - hh * 0.12]]), '#000', Math.max(2, Math.floor(TH_THIN * k)));
    }
    if (role.startsWith('turist') && spec.hat) shape(g, R(ell(cx, hcy - hh * 0.2, hw * 0.42, hh * 0.32, 16, Math.PI, 2 * Math.PI)), hx(spec.hat), k * 0.7);
    const ex = o.expr || { eyes: 'normal', brows: null, mouth: 'line', sweat: false };
    const ey = hcy + hh * 0.02, lw = Math.max(2, Math.floor(TH_THIN * 0.6)), faceC = css(fillc);
    for (const sgn of [-1, 1]) {
      const e = R([[cx + sgn * 0.17 * HU, ey]])[0], kind = ex.eyes;
      if (kind === 'squeezed') {
        line(g, sgn < 0 ? [[e[0] - 0.09 * HU, e[1] - 0.04 * HU], [e[0] + 0.09 * HU, e[1]], [e[0] - 0.09 * HU, e[1] + 0.04 * HU]]
          : [[e[0] + 0.09 * HU, e[1] - 0.04 * HU], [e[0] - 0.09 * HU, e[1]], [e[0] + 0.09 * HU, e[1] + 0.04 * HU]], '#000', lw);
      } else {
        const re = 0.11 * HU * ((kind === 'wide' || kind === 'wide_up') ? 1.25 : 1);
        dot(g, e, re); dot(g, e, re - Math.max(1.5, TH_THIN * 0.45 * k), '#fff');
        if (kind === 'wide_up') dot(g, [e[0], e[1] - 0.045 * HU], 0.032 * HU); else if (kind === 'wide') dot(g, e, 0.03 * HU); else dot(g, e, 0.045 * HU);
        if (kind === 'half') { g.fillStyle = faceC; g.fillRect(e[0] - re, e[1] - re - 1, 2 * re, re + 1 - 0.01 * HU); line(g, [[e[0] - re, e[1] - 0.01 * HU], [e[0] + re, e[1] - 0.01 * HU]], '#000', lw); }
      }
      if (role === 'muhendis') { g.beginPath(); g.arc(e[0], e[1], 0.15 * HU, 0, 2 * Math.PI); g.strokeStyle = '#000'; g.lineWidth = Math.max(1, Math.floor(TH_THIN * 0.5)); g.stroke(); }
      if (ex.brows) {
        const bx0 = cx + sgn * 0.07 * HU, bx1 = cx + sgn * 0.27 * HU, by = ey - 0.22 * HU;
        const tbl = { up: [-0.06, -0.02], V: [0.07, -0.06], flat: [0, 0], worried: [-0.07, 0.04], asym: sgn < 0 ? [0.07, -0.05] : [0, 0] }[ex.brows];
        line(g, R([[bx0, by + tbl[0] * HU], [bx1, by + tbl[1] * HU]]), '#000', Math.max(3, Math.floor(TH_THIN * 1.3)));
      }
      dot(g, R([[cx + sgn * 0.3 * HU, ey + 0.16 * HU]])[0], 0.06 * HU, T.cheek_hex);
    }
    const my = hcy + 0.25 * hh, mk = o.lip === 1 ? 'open_oval' : ex.mouth; // MOT-LIP-001: açık durum (HYP.lip_open_shape)
    if (mk === 'line') line(g, R([[cx - 0.09 * HU, my], [cx + 0.09 * HU, my]]), '#000', lw);
    else if (['smile', 'wide_smile', 'frown', 'frown_small'].includes(mk)) {
      const wd = { smile: 0.11, wide_smile: 0.17, frown: 0.10, frown_small: 0.06 }[mk];
      const arc = (mk === 'smile' || mk === 'wide_smile') ? ell(cx, my - 0.05 * HU, wd * HU, 0.10 * HU * (mk === 'wide_smile' ? 1.4 : 1), 14, 20 * Math.PI / 180, 160 * Math.PI / 180)
        : ell(cx, my + 0.07 * HU, wd * HU, 0.06 * HU, 14, 200 * Math.PI / 180, 340 * Math.PI / 180);
      line(g, R(arc), '#000', lw);
    } else if (mk === 'open_oval') { poly(g, R(ell(cx, my + 0.02 * HU, 0.09 * HU, 0.10 * HU, 24)), 'rgb(60,15,30)', '#000', 1); poly(g, R(ell(cx, my + 0.07 * HU, 0.055 * HU, 0.04 * HU, 16)), 'rgb(235,120,130)'); }
    else if (mk === 'small_O') poly(g, R(ell(cx, my + 0.01 * HU, 0.045 * HU, 0.055 * HU, 18)), 'rgb(60,15,30)', '#000', 1);
    if (role === 'patron') { const mc = o.hair ? hx(o.hair) : [31, 25, 46]; for (const sgn of [-1, 1]) dot(g, R([[cx + sgn * 0.08 * HU, hcy + 0.17 * hh]])[0], 0.06 * HU, css(mc)); }
    if (late) { stick(g, late[0], late[1], limb); dot(g, late[1], T.hand_diameter_HU * HU / 2); }
  }

  // place_cast portu: CAM-SHOT kadrajı -> karakter x, ayak y, HU (ölçülen kafa genişliği varsa ondan)
  function layout(shot) {
    const fr = shot.framing, cast = shot.cast;
    if (!cast.length) return null;
    const top = (fr.head_top_y_pct ?? 36) / 100 * H, bot = (fr.bottom_y_pct ?? 85) / 100 * H, sx = (fr.subject_x_pct ?? 45) / 100 * W;
    const n = cast.length, lead = CH[cast[0]];
    const occluded = (shot.sub_set !== null || shot.proxy_kind === 'interior_ticket_booth') && bot < 0.75 * H;
    const ov = P.render_assumptions.occluded_visible_body_frac;
    const vis = (bot - top) < ov.low_span_threshold_h * H ? ov.low_span : ov.default;
    const tot = occluded ? lead.body_visible_height_HU * vis + T.head_aspect_h_over_w : lead.total_height_HU;
    let HU = (bot - top) / tot;
    let feet = bot + (occluded ? (lead.leg_length_HU + lead.body_visible_height_HU * (1 - vis)) * HU : 0);
    const mh = fr.head_w_frac_H_predolly;
    if (mh) {
      HU = mh * H + P.render_assumptions.head_blob_offset_px_at_H1280 * H / 1280;
      feet = fr.head_cy_frac_H_predolly * H + (lead.leg_length_HU + lead.body_visible_height_HU + 0.38 * T.head_aspect_h_over_w) * HU;
    }
    let xs;
    if (n === 1) xs = [sx]; else if (n === 2) xs = fr.two_subject_x_pct.map(v => v / 100 * W);
    else { const span = Math.min(0.6 * W, n * 0.2 * W); xs = cast.map((_, i) => sx - span / 2 + span * i / (n - 1)); }
    return { xs, HU, feet, occluded };
  }

  function paint(g, shot, st, sel, G = {}) { // sel: isteğe bağlı rol süzgeci (ön/arka kart ayrımı; yerleşim tüm kadroyla aynı)
    g.clearRect(0, 0, W, H);
    const L = layout(shot);
    if (!L) return null;
    const src = shot.source_shots[0], n = shot.cast.length;
    shot.cast.forEach((role, i) => {
      if (sel && !sel(role)) return;
      const hu = L.HU * (role.startsWith('turist') && n >= 3 && !shot.framing.head_w_frac_H_predolly ? 0.85 : 1);
      const o = { expr: G.expr ? (st.expr || {})[role] : undefined };
      if (role === 'patron') { o.hair = st.hair; o.green = !!st.patron_green; o.lean = st.lean || 0; o.walk = st.walk; o.arms_up = src === 'SHOT-001'; }
      if (role.startsWith('turist')) o.green = !!st.tourist_green;
      // --- iterasyon 4: MOT-*/CHR-RIG-001 hareketleri (st.mot; her grup G bayrağıyla açılır/kapanır) ---
      const m = st.mot || {}; let cx = L.xs[i], fy = L.feet;
      if (G.lip && m.lip && m.lip[role] != null) o.lip = m.lip[role];
      if (G.idle && m.idle && m.idle[role]) { cx += m.idle[role][0] * hu; fy += m.idle[role][1] * hu; }
      if (role === 'patron') {
        if (G.cyc && m.cyc) { o.cyc = m.cyc; o.walk = null; fy += m.cyc.dip_H * H; cx += m.cyc.drift_W * W; }
        if (G.chin && m.chin) o.chin = true;
        if (G.step && m.step) { o.step = m.step; cx += m.step.dx_W * W; fy += m.step.dy_H * H; }
        if (G.push && m.push) cx += m.push.patron_head_shift_W * W;
        if (G.lean && m.lean) { o.lean = m.lean.patron; o.arms_out = !!m.lean.arms_out; }
      }
      if (role === 'muhendis' && G.push && m.push) {
        cx += m.push.eng_dx_W * W;
        const pi = shot.cast.indexOf('patron'), pu = L.xs[pi], bwp = CH.patron.body_width_HU * hu;
        o.push = { arm: m.push.arm, t: m.push.arm_t, target: [pu + (m.push.patron_head_shift_W * W || 0) + bwp * 0.5 + 0.3 * hu, 0] };
        o.push.target[1] = fy - CH.muhendis.leg_length_HU * hu - CH.muhendis.body_visible_height_HU * hu * (1 - 0.32) + 0.3 * hu;
      }
      // --- iterasyon 5: ölçülen karakter eğrileri (st.chm[role] = [dx(W), dy(H), dönme°, ölçek, merkez px]; kamera telafili, >~1 Hz bant, iter4 eylem pencerelerinde kapalı)
      let hu2 = hu;
      if (G.chm && st.chm && st.chm[role]) {
        const [dxW, dyH, rotd, ds, cc] = st.chm[role], Sc = (G.cam && G.camS && st.cam2 && st.cam2.S != null) ? st.cam2.S : st.S, th = rotd * Math.PI / 180;
        let ddx = dxW * W / Sc, ddy = dyH * H / Sc;
        if (cc && th) { const ccx = (cc[0] - W / 2) / Sc + W / 2, ccy = (cc[1] - H / 2) / Sc + H / 2; ddx += -th * (fy - ccy); ddy += th * (cx - ccx); } // merkezde ölçülen dönme -> ayak pivotu
        cx += ddx; fy += ddy; o.lean = (o.lean || 0) + rotd; hu2 = hu * (1 + ds);
      }
      drawChar(g, role, cx, fy, hu2, o);
    });
    return L;
  }
  return { paint, layout, hx };
}
