#!/usr/bin/env python3
"""Deterministik 2.5D proxy renderer (Pillow + numpy -> ffmpeg rawvideo pipe).

Girdi : reconstruction/scenes/params.json (build_params.py), intelligence/mechanism_library.json
        (formül kodları doğrudan exec edilir: MEC-CAM/OSC/REA/TLP/FXS/OSC-002/CAP).
Çıktı : output/render_silent.mp4 (yalnız video), output/render.mp4 (referans ses izi mux'lu;
        ses YENİDEN ÜRETİLMEDİ, yalnız dahili senkron karşılaştırması için).
Hedef : mekanizma düzeyinde yeniden üretim; 3D render, PBR materyal, gerçek karakter çizimleri yok.
Katman sırası (MEC-STY-001): env_proxy (ışıklı/derecelendirilmiş) -> char_card_unlit -> [kamera] -> caption_2d.
"""
import json, math, os, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
P = json.load(open(os.path.join(ROOT, "reconstruction/scenes/params.json"), encoding="utf-8"))
LIB = {m["id"]: m for m in json.load(open(os.path.join(ROOT, "intelligence/mechanism_library.json"), encoding="utf-8"))["mechanisms"]}


def mec(mid):
    ns = {}
    exec(LIB[mid]["formula"]["code"], ns)
    return ns


CAM, OSC, REA, TLP, FXS, OSC2, CAP = (mec(m) for m in
                                      ["MEC-CAM-001", "MEC-OSC-001", "MEC-REA-001", "MEC-TLP-001", "MEC-FXS-001", "MEC-OSC-002", "MEC-CAP-001"])

V = P["video"]
W, H, FPS, NF = V["width"], V["height"], V["fps"], V["frame_count"]
FONT_BOLD = next((f for f in ["/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
                              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"] if os.path.exists(f)))
_fonts = {}


def font(sz):
    sz = max(6, int(round(sz)))
    if sz not in _fonts:
        _fonts[sz] = ImageFont.truetype(FONT_BOLD, sz)
    return _fonts[sz]


def hx(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def scl(c, k):
    return tuple(int(max(0, min(255, round(v * k)))) for v in c)


def pick(cols, score, fallback):
    """Shot'un ölçülen baskın renklerinden skora göre seçim (palet DNA'dan)."""
    best = max(cols, key=score) if cols else None
    return best if best is not None and score(best) > 0 else fallback


# ------------------------------------------------------------------ geometri yardımcıları
def ell(cx, cy, rx, ry, n=36, a0=0.0, a1=2 * math.pi):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + (0 if a1 - a0 >= 2 * math.pi - 1e-6 else 1))]


def pill(cx, top, w, h, n=12):
    r = w / 2
    pts = ell(cx, top + r, r, r, n, math.pi, 2 * math.pi)
    pts += ell(cx, top + h - r * 1.05, r * 1.04, r * 1.05, n, 0, math.pi)
    return pts


def rot(pts, ang_deg, piv):
    a = math.radians(ang_deg)
    c, s = math.cos(a), math.sin(a)
    px, py = piv
    return [(px + (x - px) * c - (y - py) * s, py + (x - px) * s + (y - py) * c) for x, y in pts]


TH_THIN = P["characters"]["template"]["outline_thin_ratio_h"] * H
TH_THICK = P["characters"]["template"]["outline_thick_ratio_h"] * H


def shape(d, pts, fill, k=1.0):
    """Toon karakter şekli: değişken kalınlıklı siyah kontur (kalın taraf sol-alt, MEC-STY-001)."""
    thin = max(1, int(round(TH_THIN * k)))
    off = (TH_THICK - TH_THIN) * k * 0.7
    d.polygon([(x - off, y + off) for x, y in pts], fill=(0, 0, 0, 255))
    d.polygon(pts, fill=fill + (255,) if len(fill) == 3 else fill, outline=(0, 0, 0, 255), width=thin)


def stick(d, a, b, w):
    d.line([a, b], fill=(0, 0, 0, 255), width=max(1, int(round(w))))
    r = w / 2
    for (x, y) in (a, b):
        d.ellipse([x - r, y - r, x + r, y + r], fill=(0, 0, 0, 255))


def dot(d, c, r, fill=(0, 0, 0, 255)):
    d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=fill)


# ------------------------------------------------------------------ karakter (CHR-TMPL-001)
CH = P["characters"]
T = CH["template"]


def draw_char(d, role, cx, feet_y, HU, lean=0.0, hair=None, green=False, walk=None, k=1.0, arms_up=False, expr=None):
    spec = CH[role]
    piv = (cx, feet_y)
    R = lambda pts: rot(pts, lean, piv)
    leg = spec["leg_length_HU"] * HU
    bw, bh = spec["body_width_HU"] * HU, spec["body_visible_height_HU"] * HU
    limb = T["limb_thickness_HU"] * HU
    body_top = feet_y - leg - bh
    bob = 0.0
    lift = [0.0, 0.0]
    if walk is not None:  # parmak ucu yürüyüş döngüsü (MOT-CYC-001)
        s = math.sin(2 * math.pi * walk)
        lift = [max(0, s) * 0.12 * HU, max(0, -s) * 0.12 * HU]
        bob = abs(s) * 0.05 * HU
    body_top -= bob
    # bacaklar + ayaklar
    for i, sx in enumerate((-0.22, 0.22)):
        a = R([(cx + sx * bw, feet_y - leg - bob)])[0]
        b = R([(cx + sx * bw * 1.2, feet_y - lift[i])])[0]
        stick(d, a, b, limb)
        dot(d, b, limb * 1.1)
    # kollar
    sh_y = body_top + bh * 0.32
    for sgn in (-1, 1):
        a = (cx + sgn * bw * 0.45, sh_y)
        if arms_up:
            b = (cx + sgn * (bw * 0.75), body_top - 0.75 * HU)
        else:
            b = (cx + sgn * (bw * 0.5 + 0.28 * HU), sh_y + T["arm_length_HU"] * HU * 0.85)
        a, b = R([a, b])
        stick(d, a, b, limb)
        dot(d, b, T["hand_diameter_HU"] * HU / 2)
    # gövde: iki tonlu baked (sol açık, sağ koyu)
    body = pill(cx, body_top, bw, bh)
    shape(d, R(body), hx(spec["body_dark"]), k)
    split = cx + bw * 0.08
    light = [(min(x, split), y) for x, y in body]
    d.polygon(R(light), fill=hx(spec["body_light"]) + (255,))
    d.polygon(R(body), outline=(0, 0, 0, 255), width=max(1, int(round(TH_THIN * k))))
    if role == "patron":
        d.polygon(R([(cx - 0.12 * HU, body_top + 0.02 * HU), (cx + 0.12 * HU, body_top + 0.02 * HU), (cx, body_top + 0.35 * HU)]), fill=(255, 255, 255, 255))
        d.polygon(R([(cx - 0.04 * HU, body_top + 0.08 * HU), (cx + 0.04 * HU, body_top + 0.08 * HU), (cx + 0.05 * HU, body_top + 0.55 * HU), (cx, body_top + 0.62 * HU), (cx - 0.05 * HU, body_top + 0.55 * HU)]), fill=hx(spec["tie"]) + (255,))
        dot(d, R([(cx - bw * 0.28, body_top + 0.3 * HU)])[0], 0.05 * HU, hx(spec["boutonniere"]) + (255,))
    # kafa: yatay elips, ışıksız düz dolgu
    hw, hh = HU, T["head_aspect_h_over_w"] * HU
    hcy = body_top - hh * 0.38
    fillc = hx(T["green_face_hex"]) if green else tuple(T["face_fill_rgb"])
    head = ell(cx, hcy, hw / 2, hh / 2, 40)
    top_cap = ell(cx, hcy, hw / 2, hh / 2, 20, math.pi * 1.08, math.pi * 1.92)
    shape(d, R(head), fillc, k)
    if role == "patron" and hair:
        d.polygon(R(top_cap), fill=hx(hair) + (255,))
    if role == "muhendis":
        helm = ell(cx, hcy - hh * 0.12, hw * 0.47, hh * 0.42, 20, math.pi, 2 * math.pi)
        shape(d, R(helm), hx(spec["helmet"]), k * 0.7)
        d.line(R([(cx - hw * 0.58, hcy - hh * 0.12), (cx + hw * 0.58, hcy - hh * 0.12)]), fill=(0, 0, 0, 255), width=max(2, int(TH_THIN * k)))
    if role == "isci":
        helm = ell(cx, hcy - hh * 0.12, hw * 0.47, hh * 0.42, 20, math.pi, 2 * math.pi)
        shape(d, R(helm), hx(spec["helmet"]), k * 0.7)
    if role.startswith("turist") and spec.get("hat"):
        hat = ell(cx, hcy - hh * 0.2, hw * 0.42, hh * 0.32, 16, math.pi, 2 * math.pi)
        shape(d, R(hat), hx(spec["hat"]), k * 0.7)
    # yüz (CHR-FACE-001): göz, kaş, ağız, allık; expr (iterasyon 2, DEV-003) = CHR-EXPR öğe sözlüğü (None -> nötr yüz)
    ex = expr or {"eyes": "normal", "brows": None, "mouth": "line", "sweat": False}
    ey = hcy + hh * 0.02
    lw = max(2, int(TH_THIN * 0.6))
    face_c = fillc + (255,)
    for sgn in (-1, 1):
        e = R([(cx + sgn * 0.17 * HU, ey)])[0]
        kind = ex["eyes"]
        if kind == "squeezed":
            d.line([(e[0] - 0.09 * HU, e[1] - 0.04 * HU), (e[0] + 0.09 * HU, e[1]), (e[0] - 0.09 * HU, e[1] + 0.04 * HU)] if sgn < 0 else
                   [(e[0] + 0.09 * HU, e[1] - 0.04 * HU), (e[0] - 0.09 * HU, e[1]), (e[0] + 0.09 * HU, e[1] + 0.04 * HU)], fill=(0, 0, 0, 255), width=lw)
        else:
            re = 0.11 * HU * (1.25 if kind in ("wide", "wide_up") else 1.0)
            dot(d, e, re, (0, 0, 0, 255))
            dot(d, e, re - max(1.5, TH_THIN * 0.45 * k), (255, 255, 255, 255))
            if kind == "wide_up":
                dot(d, (e[0], e[1] - 0.045 * HU), 0.032 * HU)
            elif kind == "wide":
                dot(d, e, 0.03 * HU)
            else:
                dot(d, e, 0.045 * HU)
            if kind == "half":  # yarı kapalı: üst yarı yüz rengiyle kapatılır + kapak çizgisi
                d.rectangle([e[0] - re, e[1] - re - 1, e[0] + re, e[1] - 0.01 * HU], fill=face_c)
                d.line([(e[0] - re, e[1] - 0.01 * HU), (e[0] + re, e[1] - 0.01 * HU)], fill=(0, 0, 0, 255), width=lw)
        if role == "muhendis":
            d.ellipse([e[0] - 0.15 * HU, e[1] - 0.15 * HU, e[0] + 0.15 * HU, e[1] + 0.15 * HU], outline=(0, 0, 0, 255), width=max(1, int(TH_THIN * 0.5)))
        bk = ex.get("brows")
        if bk:
            bx0, bx1 = cx + sgn * 0.07 * HU, cx + sgn * 0.27 * HU   # iç uç, dış uç
            by = ey - 0.22 * HU
            dy_in, dy_out = {"up": (-0.06, -0.02), "V": (0.07, -0.06), "flat": (0.0, 0.0), "worried": (-0.07, 0.04),
                             "asym": (0.07, -0.05) if sgn < 0 else (0.0, 0.0)}[bk]
            pts = R([(bx0, by + dy_in * HU), (bx1, by + dy_out * HU)])
            d.line(pts, fill=(0, 0, 0, 255), width=max(3, int(TH_THIN * 1.3)))
        ch = R([(cx + sgn * 0.3 * HU, ey + 0.16 * HU)])[0]
        dot(d, ch, 0.06 * HU, hx(T["cheek_hex"]) + (255,))
    my = hcy + 0.25 * hh
    mk = ex["mouth"]
    blk, dark = (0, 0, 0, 255), (60, 15, 30, 255)
    if mk in ("line", "smile", "wide_smile", "frown", "frown_small"):
        if mk == "line":
            d.line(R([(cx - 0.09 * HU, my), (cx + 0.09 * HU, my)]), fill=blk, width=lw)
        else:
            wd = {"smile": 0.11, "wide_smile": 0.17, "frown": 0.10, "frown_small": 0.06}[mk]
            if mk in ("smile", "wide_smile"):
                arc = ell(cx, my - 0.05 * HU, wd * HU, 0.10 * HU * (1.4 if mk == "wide_smile" else 1.0), 14, math.radians(20), math.radians(160))
            else:
                arc = ell(cx, my + 0.07 * HU, wd * HU, 0.06 * HU, 14, math.radians(200), math.radians(340))
            d.line(R(arc), fill=blk, width=lw, joint="curve")
    elif mk == "open_oval":
        o = ell(cx, my + 0.02 * HU, 0.09 * HU, 0.10 * HU, 24)
        d.polygon(R(o), fill=dark, outline=blk)
        t = ell(cx, my + 0.07 * HU, 0.055 * HU, 0.04 * HU, 16)
        d.polygon(R(t), fill=(235, 120, 130, 255))
    elif mk == "teeth":
        box = [(cx - 0.12 * HU, my - 0.04 * HU), (cx + 0.12 * HU, my - 0.04 * HU), (cx + 0.12 * HU, my + 0.07 * HU), (cx - 0.12 * HU, my + 0.07 * HU)]
        d.polygon(R(box), fill=(255, 255, 255, 255), outline=blk)
        d.line(R([(cx - 0.12 * HU, my + 0.015 * HU), (cx + 0.12 * HU, my + 0.015 * HU)]), fill=blk, width=max(1, lw // 2))
        for q in (-0.06, 0.0, 0.06):
            d.line(R([(cx + q * HU, my - 0.04 * HU), (cx + q * HU, my + 0.07 * HU)]), fill=blk, width=max(1, lw // 2))
    elif mk == "small_O":
        d.polygon(R(ell(cx, my + 0.01 * HU, 0.045 * HU, 0.055 * HU, 18)), fill=dark, outline=blk)
    if role == "patron":
        mc = hx(hair) if hair else (31, 25, 46)
        for sgn in (-1, 1):
            dot(d, R([(cx + sgn * 0.08 * HU, hcy + 0.17 * hh)])[0], 0.06 * HU, mc + (255,))
    if ex.get("sweat"):  # mavi ter damlası (CHR-FACE-001 overlays)
        sx_, sy_ = cx + 0.44 * HU, hcy - 0.1 * hh
        drop = [(sx_, sy_ - 0.11 * HU), (sx_ - 0.055 * HU, sy_ + 0.01 * HU)] + ell(sx_, sy_ + 0.02 * HU, 0.055 * HU, 0.055 * HU, 10, math.pi, 0)[::-1] + [(sx_ + 0.055 * HU, sy_ + 0.01 * HU)]
        d.polygon(R(drop), fill=(90, 175, 240, 255), outline=blk)


def place_cast(shot, f, d, state):
    """CAM-SHOT kadrajı -> karakter konum/ölçek; HU = görünür yükseklik / şablon yüksekliği."""
    fr, cast = shot["framing"], shot["cast"]
    if not cast:
        return
    top = (fr["head_top_y_pct"] or 36) / 100 * H
    bot = (fr["bottom_y_pct"] or 85) / 100 * H
    sx = (fr["subject_x_pct"] or 45) / 100 * W
    n = len(cast)
    lead = CH[cast[0] if cast[0] in ("patron", "muhendis") else cast[0]]
    occluded = (shot["sub_set"] is not None or shot["proxy_kind"] == "interior_ticket_booth") and bot < 0.75 * H  # masa/gişe alt kesimi
    ov = P["render_assumptions"]["occluded_visible_body_frac"]
    vis_body = ov["low_span"] if (bot - top) < ov["low_span_threshold_h"] * H else ov["default"]
    tot = (lead["body_visible_height_HU"] * vis_body + T["head_aspect_h_over_w"]) if occluded else lead["total_height_HU"]
    HU = (bot - top) / tot
    feet = bot + ((lead["leg_length_HU"] + lead["body_visible_height_HU"] * (1 - vis_body)) * HU if occluded else 0)
    measured_head = fr.get("head_w_frac_H_predolly")
    if measured_head:  # iterasyon 2 (DEV-004): HU referanstan ölçülen kafa genişliğinden, dikey konum ölçülen baş merkezinden
        HU = measured_head * H + P["render_assumptions"]["head_blob_offset_px_at_H1280"] * H / 1280.0
        feet = fr["head_cy_frac_H_predolly"] * H + (lead["leg_length_HU"] + lead["body_visible_height_HU"] + 0.38 * T["head_aspect_h_over_w"]) * HU
    if n == 1:
        xs = [sx]
    elif n == 2:
        xs = [v / 100 * W for v in fr["two_subject_x_pct"]]
    else:
        span = min(0.6 * W, n * 0.2 * W)
        xs = [sx - span / 2 + span * i / (n - 1) for i in range(n)]
    src = shot["source_shots"][0]
    for i, role in enumerate(cast):
        hu = HU * (0.85 if role.startswith("turist") and n >= 3 and not fr.get("head_w_frac_H_predolly") else 1.0)
        kw = {}
        if role == "patron":
            kw["hair"] = state["hair"]
            kw["green"] = state.get("patron_green", False)
            kw["lean"] = state.get("patron_lean", 0.0)
            kw["walk"] = state.get("walk")
            kw["arms_up"] = src == "SHOT-001"
        if role.startswith("turist"):
            kw["green"] = state.get("tourist_green", False)
        kw["expr"] = state.get("expr", {}).get(role)
        fy = feet + state.get("feet_dy", {}).get(i, 0.0)
        draw_char(d, role, xs[i], fy, hu, **kw)
    state["cast_x"] = xs
    state["HU"] = HU
    state["feet"] = feet


# ------------------------------------------------------------------ küre (ENV-PROP-001)
GOLD = [hx(h) for h in P["props"]["sphere"]["gold"]]  # palette sırası: #bb6e1c, #e0a522, #7d4f29
G_LIGHT = max(GOLD, key=sum)
G_DARK = min(GOLD, key=sum)
G_MID = sorted(GOLD, key=sum)[1]
_sph = {}


def sphere_sprite(r, label=True):
    r = int(r)
    if r in _sph:
        return _sph[r]
    yy, xx = np.mgrid[-r:r, -r:r].astype(np.float32)
    dist = np.sqrt(xx ** 2 + yy ** 2) / r
    hl = np.sqrt((xx + 0.35 * r) ** 2 + (yy + 0.4 * r) ** 2) / (1.6 * r)
    t = np.clip(hl, 0, 1)[..., None]
    c = np.array(G_LIGHT, np.float32) * (1 - t) + np.array(G_DARK, np.float32) * t
    band = ((yy / r * 11.0) % 1.0) < 0.12
    c[band] *= 0.62
    a = (dist <= 1.0).astype(np.uint8) * 255
    img = Image.fromarray(np.dstack([np.clip(c, 0, 255).astype(np.uint8), a]), "RGBA")
    if label:
        dd = ImageDraw.Draw(img)
        dd.text((r, r * 0.55), P["props"]["sphere"]["label"], font=font(r * 0.24), fill=scl(G_DARK, 0.45) + (255,), anchor="mm")
    _sph[r] = img
    return img


def draw_sphere(img, d, cx, cy, r, ropes_col):
    for i in range(7):  # askı halatları (ENV-PROP-002)
        x = cx + (i - 3) / 3 * r * 0.85
        d.line([(x, cy - r * 0.6), (cx + (i - 3) / 3 * r * 1.15, -10)], fill=ropes_col, width=max(3, int(r * 0.035)))
    spr = sphere_sprite(r)
    img.paste(spr, (int(cx - r), int(cy - r)), spr)


SPH_COV = max(P["props"]["sphere"]["screen_coverage_range"])  # karakter örtmesi ölçülen kapsamayı düşürür -> üst sınır
SPH_R = math.sqrt(SPH_COV * W * H / math.pi)


# ------------------------------------------------------------------ mekân plakaları
def vgrad(top, bot, y0=0, y1=None, h=H):
    y1 = h if y1 is None else y1
    t = np.clip((np.arange(h) - y0) / max(1, (y1 - y0)), 0, 1)[:, None, None]
    g = np.array(top, np.float32) * (1 - t) + np.array(bot, np.float32) * t
    return np.repeat(g, W, axis=1)


def shot_colors(shot):
    g = shot["grade"]
    m = np.array(g["target_mean_rgb"], np.float32)
    top = scl(m, g["luma_top_half"] / g["target_luma"])
    bot = scl(m, g["luma_bottom_half"] / g["target_luma"])
    dom = [hx(c) for c in g["dominant_colors"]]
    return top, bot, dom


def perspective_floor(d, hy, col, line_col, n=14, vx=W / 2):
    d.rectangle([0, hy, W, H], fill=col)
    for i in range(-n, n + 1):
        d.line([(vx + i * 12, hy), (vx + i * W * 0.22, H)], fill=line_col, width=2)
    y = hy
    for k in range(1, 12):
        y = hy + (H - hy) * (k / 11) ** 1.8
        d.line([(0, y), (W, y)], fill=line_col, width=2)


def floor_text(d, text, y0, y1, col):
    d.text((W / 2, (y0 + y1) / 2), text, font=font((y1 - y0) * 0.55), fill=col, anchor="mm")


def tower(d, box, col, dark, lit=None, rng=None):
    x0, y0, x1, y1 = [box[0] * W, box[1] * H, box[2] * W, box[3] * H]
    segs = 8
    for k in range(segs):
        ya = y1 - (y1 - y0) * (k + 1) / segs
        yb = y1 - (y1 - y0) * k / segs
        inset = (x1 - x0) * (0.06 + 0.025 * k)
        d.polygon([(x0 + inset, yb), (x1 - inset, yb), (x1 - inset * 0.7, ya), (x0 + inset * 0.7, ya)], fill=col if k % 2 == 0 else dark)
    d.rectangle([(x0 + x1) / 2 - 3, y0 - (y1 - y0) * 0.08, (x0 + x1) / 2 + 3, y0], fill=dark)
    if lit and rng is not None:
        for _ in range(40):
            xx = rng.uniform(x0 + (x1 - x0) * 0.25, x1 - (x1 - x0) * 0.25); yy = rng.uniform(y0, y1)
            d.rectangle([xx, yy, xx + 3, yy + 4], fill=lit)


def city(d, y_base, cols, rng, lit=None, n=14, hmin=0.1, hmax=0.35):
    for i in range(n):
        bw = rng.uniform(0.08, 0.18) * W
        x = rng.uniform(-0.05, 1.0) * W
        h = rng.uniform(hmin, hmax) * H
        c = cols[i % len(cols)]
        d.rectangle([x, y_base - h, x + bw, y_base], fill=c)
        if lit:
            for yy in np.arange(y_base - h + 8, y_base - 6, 14):
                for xx in np.arange(x + 5, x + bw - 6, 12):
                    if rng.random() < 0.45:
                        d.rectangle([xx, yy, xx + 5, yy + 7], fill=lit)


def build_plate(shot):
    """Shot'un durağan ortam katmanı (dolly öncesi, derecelendirme öncesi)."""
    kind, src = shot["proxy_kind"], shot["source_shots"][0]
    top, bot, dom = shot_colors(shot)
    hy = sum(shot["camera"]["horizon_y_pct"]) / 2 / 100 * H
    rng = np.random.default_rng(int(src[-3:]))
    reddish = pick(dom, lambda c: c[0] - max(c[1], c[2]) - 30, (176, 58, 46))
    yellow = pick(dom, lambda c: c[0] + c[1] - 2.2 * c[2] - 120, (224, 165, 34))
    navy = pick(dom, lambda c: c[2] - c[0] + 10, (36, 40, 62))
    if kind == "exterior_rooftop_site":
        sky = pick(dom, lambda c: c[2] - c[0] - 5, top)
        concrete = pick(dom, lambda c: 60 - (max(c) - min(c)) + (sum(c) / 3 - 140) * 0.3, bot)
        arr = vgrad(mix(sky, top, 0.25), mix(sky, (235, 240, 245), 0.5), 0, hy)
        img = Image.fromarray(arr.astype(np.uint8), "RGB")
        d = ImageDraw.Draw(img)
        if src == "SHOT-003":  # yüksek açı: şehir dokusu
            for i in range(160):
                x, y = rng.uniform(0, W), rng.uniform(0, H)
                c = dom[i % len(dom)] if dom else bot
                d.rectangle([x, y, x + rng.uniform(15, 60), y + rng.uniform(15, 60)], fill=mix(c, (200, 200, 200), 0.5))
            d.ellipse([W * 0.08, H * 0.42, W * 0.92, H * 0.92], fill=navy, outline=yellow, width=8)
        else:
            d.rectangle([0, hy, W, H], fill=mix(concrete, bot, 0.3))
            for x in (0.04, 0.96):  # kırmızı çelik kafes direkleri
                d.rectangle([x * W - 16, 0, x * W + 16, hy + 40], fill=reddish)
            d.rectangle([0, 0, W, 28], fill=reddish)
            for k in range(0, int(W), 60):
                d.line([(k, 28), (k + 60, 0)], fill=scl(reddish, 0.7), width=5)
            fp = P["props"]["floor_text_A"]
            floor_text(d, fp["text"], fp["bbox"][1] * H, fp["bbox"][3] * H, yellow)
        return img
    if kind in ("interior_observatory", "interior_ticket_booth"):
        wall = mix(navy, top, 0.3)
        arr = vgrad(scl(wall, 0.8), wall, 0, hy)
        img = Image.fromarray(arr.astype(np.uint8), "RGB")
        d = ImageDraw.Draw(img)
        if src == "SHOT-025":  # ters açı: pencere + gök + dağ silueti
            sky = pick(dom, lambda c: c[2] - c[0] - 10, (120, 170, 220))
            for i in range(3):
                x0 = W * (0.03 + i * 0.33)
                d.rectangle([x0, H * 0.08, x0 + W * 0.3, H * 0.62], fill=mix(sky, (255, 255, 255), 0.3))
                d.polygon([(x0, H * 0.5), (x0 + W * 0.12, H * 0.42), (x0 + W * 0.3, H * 0.52), (x0 + W * 0.3, H * 0.62), (x0, H * 0.62)], fill=mix(sky, (40, 60, 70), 0.6))
        else:
            for i in range(3):  # duvar bilgi ekranları (ENV-PROP-017)
                x0 = W * (0.05 + i * 0.33)
                d.rectangle([x0, H * 0.04, x0 + W * 0.26, H * 0.12], fill=scl(navy, 0.6), outline=yellow, width=3)
                d.text((x0 + W * 0.13, H * 0.065), "660 TON", font=font(H * 0.016), fill=(240, 240, 240), anchor="mm")
                d.text((x0 + W * 0.13, H * 0.095), "5,5 METRE", font=font(H * 0.014), fill=yellow, anchor="mm")
        perspective_floor(d, hy, scl(navy, 0.85), mix(navy, yellow, 0.55))
        d.rectangle([0, hy - 0.02 * H, W, hy + 0.012 * H], fill=mix(top, (220, 230, 245), 0.35))  # cam korkuluk
        fp = P["props"]["floor_text_B"]
        floor_text(d, fp["text"], fp["y_band"][0] * H, fp["y_band"][1] * H, yellow)
        return img
    if kind == "exterior_panorama_day":
        arr = vgrad(top, mix(top, bot, 0.5), 0, H * 0.6)
        img = Image.fromarray(arr.astype(np.uint8), "RGB")
        d = ImageDraw.Draw(img)
        green = pick(dom, lambda c: c[1] - max(c[0], c[2]) - 5, (60, 150, 70))
        d.polygon([(0, H * 0.5), (W * 0.25, H * 0.38), (W * 0.5, H * 0.47), (W * 0.8, H * 0.36), (W, H * 0.45), (W, H * 0.7), (0, H * 0.7)], fill=mix(green, top, 0.45))
        city(d, H * 0.7, [mix(top, (230, 230, 230), 0.4), mix(top, (160, 170, 180), 0.5)], rng, n=16, hmin=0.03, hmax=0.12)
        tower(d, P["props"]["tower_bbox"]["SHOT-006"], (70, 160, 160), (50, 120, 125))
        for i in range(70):  # FG ağaç kümesi
            x, y = rng.uniform(-0.05, 1.05) * W, rng.uniform(0.68, 1.02) * H
            r = rng.uniform(0.05, 0.1) * W
            d.ellipse([x - r, y - r, x + r, y + r], fill=scl(green, rng.uniform(0.7, 1.15)), outline=scl(green, 0.5), width=2)
        tb = P["props"]["title_2004"]
        bx = [tb["bbox"][0] * W, tb["bbox"][1] * H, tb["bbox"][2] * W, tb["bbox"][3] * H]
        d.text(((bx[0] + bx[2]) / 2, bx[1] + (bx[3] - bx[1]) * 0.28), tb["lines"][0], font=font((bx[3] - bx[1]) * 0.42), fill=(255, 255, 255), anchor="mm", stroke_width=2, stroke_fill=(40, 40, 40))
        d.text(((bx[0] + bx[2]) / 2, bx[1] + (bx[3] - bx[1]) * 0.75), tb["lines"][1], font=font((bx[3] - bx[1]) * 0.42), fill=yellow, anchor="mm", stroke_width=2, stroke_fill=(40, 40, 40))
        return img
    if kind == "exterior_typhoon_night":
        arr = vgrad(top, bot)
        img = Image.fromarray(arr.astype(np.uint8), "RGB")
        d = ImageDraw.Draw(img)
        city(d, H * 1.0, [scl(bot, 0.6), scl(bot, 0.8), scl(top, 0.7)], rng, lit=(230, 200, 110), n=12, hmin=0.15, hmax=0.4)
        tower(d, P["props"]["tower_bbox"]["SHOT-011"], scl(top, 0.55), scl(top, 0.4), lit=(240, 210, 120), rng=rng)
        return img
    if kind == "exterior_rain_street":
        arr = vgrad(top, bot)
        img = Image.fromarray(arr.astype(np.uint8), "RGB")
        d = ImageDraw.Draw(img)
        d.polygon([(0, 0), (W * 0.42, H * 0.45), (W * 0.42, H * 0.6), (0, H * 0.95)], fill=scl(top, 0.75))
        d.polygon([(W, 0), (W * 0.58, H * 0.45), (W * 0.58, H * 0.6), (W, H * 0.95)], fill=scl(top, 0.65))
        d.polygon([(0, H), (W * 0.42, H * 0.6), (W * 0.58, H * 0.6), (W, H)], fill=scl(bot, 0.8))
        for i in range(8):  # neon tabelalar
            x = rng.uniform(0.05, 0.3) * W if i % 2 == 0 else rng.uniform(0.7, 0.92) * W
            y = rng.uniform(0.15, 0.5) * H
            d.rectangle([x, y, x + 34, y + 60], fill=[(230, 60, 90), (60, 200, 120), (240, 200, 60)][i % 3])
        return img
    if kind == "exterior_day_street":
        arr = vgrad(top, mix(top, bot, 0.6), 0, H * 0.55)
        img = Image.fromarray(arr.astype(np.uint8), "RGB")
        d = ImageDraw.Draw(img)
        city(d, H * 0.62, [mix(top, (235, 235, 235), 0.5), mix(top, (150, 160, 175), 0.5)], rng, n=12, hmin=0.15, hmax=0.42)
        tower(d, P["props"]["tower_bbox"]["SHOT-016"], (90, 140, 150), (60, 100, 110))
        d.polygon([(0, H), (W * 0.35, H * 0.62), (W * 0.65, H * 0.62), (W, H)], fill=scl(bot, 0.9))
        d.polygon([(0, H * 0.62), (W * 0.35, H * 0.62), (0, H * 0.95)], fill=scl(bot, 1.1))
        d.rectangle([0, 0.5 * H, 0.15 * W, 0.75 * H], fill=(40, 120, 70), outline=(0, 0, 0))
        d.rectangle([0.17 * W, 0.55 * H, 0.33 * W, 0.75 * H], fill=(200, 50, 50), outline=(0, 0, 0))
        d.pieslice([0.75 * W, 0.66 * H, 1.0 * W, 0.86 * H], 180, 360, fill=(230, 120, 40))
        for i in range(60):
            x, y = rng.uniform(0, W), rng.uniform(0.62, 1.0) * H
            d.ellipse([x, y, x + 12, y + 6], fill=(80, 170, 70))
        return img
    raise ValueError(kind)


def rain(d, f, density, col):
    rng = np.random.default_rng(10_000 + f)
    xs, ys = rng.uniform(-0.2, 1.1, density) * W, rng.uniform(-0.1, 1.0, density) * H
    for x, y in zip(xs, ys):
        d.line([(x, y), (x + 14, y + 60)], fill=col, width=2)


# ------------------------------------------------------------------ shot başına dinamik katman
EXPR = P["expressions"]
OSCP, REAP, TLPP, FXSP, OS2 = P["oscillation"], P["balance_board"], P["timelapse"], P["camera"]["shake"], P["model_sway"]
counter_vals = {}
_s13 = next(s for s in P["shots"] if "SHOT-013" in s["source_shots"])
for f in range(_s13["start_frame"], _s13["end_frame"] + 1):  # iterasyon 2 (DEV-010): sayaç bezier'den (MOT-CNT-001), top fazından değil
    _c = OSCP["counter"]
    counter_vals[f] = OSC["counter_bezier"](f, start=_c["start_frame"], duration=_c["duration_frames"], v0=_c["v0"], v1=_c["v1"], bez=tuple(_c["bezier"]))
CHIP_COL = {"kırmızı": (226, 54, 54), "mor": (170, 60, 210), "yeşil": (50, 170, 70), "kırmızı-turuncu": (235, 80, 40), "mavi": (40, 110, 220)}


def hair_at(f):
    st = TLP["timelapse_state"](f, f_start=TLPP["f_start"], f_end=TLPP["f_end"], hair_f0=TLPP["hair_f0"], hair_f1=TLPP["hair_f1"],
                                hair_from=TLPP["hair_from"], hair_to=TLPP["hair_to"], chip_speed_px=TLPP["chip_speed_px_per_frame_720"] * W / 720,
                                ramp_in=TLPP["ramp_in"], ramp_out=TLPP["ramp_out"], step_period=TLPP["step_period_frames"],
                                year_from=TLPP["years"][0], year_to=TLPP["years"][-1])
    return st


def render_layers(shot, f, plate):
    """-> (env RGB, char RGBA) — derecelendirme ve kamera öncesi."""
    src = shot["source_shots"]
    s0 = src[0]
    env = plate.copy()
    d = ImageDraw.Draw(env, "RGBA")
    top, bot, dom = shot_colors(shot)
    yellow = pick(dom, lambda c: c[0] + c[1] - 2.2 * c[2] - 120, (224, 165, 34))
    kind = shot["proxy_kind"]
    st = hair_at(f)
    state = {"hair": st["hair_hex"]}
    fgl = Image.new("RGBA", (W, H), (0, 0, 0, 0))  # ön plan ortam katmanı (masa, gişe tezgâhı) — karakterin önünde
    fd = ImageDraw.Draw(fgl)
    # küre
    has_sphere = kind in ("interior_observatory",) or (kind == "exterior_rooftop_site" and s0 != "SHOT-003") or \
        (kind == "interior_ticket_booth" and s0 != "SHOT-025")
    msph = shot.get("sphere")  # iterasyon 2 (DEV-005): shot başına ölçülmüş küre (ENV-SPH-NNN); yoksa eski sabit düzen
    if msph is not None:
        has_sphere = bool(msph["present"])
    if has_sphere:
        cx, cy, r = W / 2, 0.30 * H, SPH_R
        if s0 == "SHOT-001":
            cy, r = -0.07 * H, 0.75 * W
        if msph is not None and msph["present"] and "cx_frac_W" in msph:
            cx, cy, r = msph["cx_frac_W"] * W, msph["cy_frac_H"] * H, msph["r_frac_W"] * W
        amp = next((OSCP["amplitude_by_source_shot"][s] for s in src if s in OSCP["amplitude_by_source_shot"]), None)
        if amp is not None:
            cx = (cx if msph is not None and msph["present"] and "cx_frac_W" in msph else W / 2) + OSC["ball_x"](f, A=amp, T=OSCP["period_frames"], f_max=OSCP["f_max"]) * W
        draw_sphere(env, d, cx, cy, r, yellow)
    if s0 == "SHOT-003":  # disk yığını + vinç kancası
        for k in range(9):
            y = H * (0.72 - k * 0.035)
            d.ellipse([W * 0.22, y - 28, W * 0.78, y + 28], fill=G_MID if k % 2 else G_LIGHT, outline=G_DARK, width=3)
        d.line([(W * 0.5, 0), (W * 0.5, H * 0.38)], fill=(40, 40, 40), width=5)
        d.rectangle([W * 0.46, H * 0.1, W * 0.54, H * 0.15], fill=yellow)
    # tayfun yağmuru / karartma
    if kind in ("exterior_typhoon_night", "exterior_rain_street"):
        rain(d, f, 170, (200, 210, 225, 110))
    if kind == "exterior_rain_street":
        tf = P["props"]["tree_fall_frame"]
        ang = 0.0 if f < tf - 8 else min(80.0, (f - (tf - 8)) * 8.0)
        base = (W * 0.8, H * 0.82)
        trunk = rot([(base[0] - 8, base[1]), (base[0] + 8, base[1]), (base[0] + 8, base[1] - 260), (base[0] - 8, base[1] - 260)], -ang, base)
        d.polygon(trunk, fill=(90, 60, 40))
        crown = rot([(base[0], base[1] - 300)], -ang, base)[0]
        d.ellipse([crown[0] - 90, crown[1] - 80, crown[0] + 90, crown[1] + 80], fill=(50, 110, 60))
    # masa-üstü maketler (ENV-PROP-007) + sarsıntı/kırılma + esnek salınım
    if shot["sub_set"] and kind == "exterior_rooftop_site":  # ahşap masa FG (ENV-SET-001), karakterin önünde
        wood = pick(dom, lambda c: (c[0] - c[2]) - abs(c[1] - c[0] * 0.65) - 40, (150, 100, 55))
        fd.rectangle([0, 0.66 * H, W, 0.72 * H], fill=wood + (255,))
        fd.rectangle([0, 0.72 * H, W, 0.74 * H], fill=scl(wood, 0.6) + (255,))
        for x in (0.06, 0.9):
            fd.rectangle([x * W, 0.74 * H, x * W + 28, H], fill=scl(wood, 0.75) + (255,))
    if shot["sub_set"] and kind == "exterior_rooftop_site":
        mp = P["props"]["models"]
        if s0 == "SHOT-009":
            gb = mp["green_bbox"]; gb = [0.47 - (gb[2] - gb[0]) / 2, gb[1], 0.47 + (gb[2] - gb[0]) / 2, gb[3]]
            ang = OSC2["growing_sway"](f, f0=OS2["f0"], theta0=OS2["theta0_deg"], growth=OS2["growth_per_frame"], P=OS2["period_frames"])
            fb = P["props"]["fan"]["bbox"]
            fd.ellipse([fb[0] * W, fb[1] * H, fb[2] * W, fb[1] * H + (fb[2] - fb[0]) * W], fill=(225, 230, 235), outline=(60, 60, 60), width=4)
            fd.rectangle([(fb[0] + fb[2]) / 2 * W - 6, fb[1] * H + (fb[2] - fb[0]) * W, (fb[0] + fb[2]) / 2 * W + 6, 0.68 * H], fill=(60, 60, 60))
            state["sway"] = (gb, ang)
        else:
            gb = mp["grey_bbox"]
            broken = f >= FXSP["fracture_frame"]
            x0, y0, x1, y1 = gb[0] * W, gb[1] * H, gb[2] * W, gb[3] * H
            n = 7
            for k in range(n):
                ya, yb = y1 - (y1 - y0) * (k + 1) / n, y1 - (y1 - y0) * k / n
                pts = [(x0, yb), (x1, yb), (x1, ya + 3), (x0, ya + 3)]
                if broken and k >= 3:
                    pts = rot([(x + 40, y + (y1 - y0) * 0.45) for x, y in pts], 70, (x1, y1))
                fd.polygon(pts, fill=(150, 155, 165), outline=(80, 80, 90))
            state["sway"] = (mp["green_bbox"], 0.0)
    # yıl tabelaları (MEC-TLP-001)
    if "SHOT-010" in src:
        off = st["chip_offset_px"]
        travel = sum(TLPP["chip_speed_px_per_frame_720"] for _ in range(1)) * 0  # okunur değer yalnız formülden
        total = hair_at(TLPP["f_end"])["chip_offset_px"]
        y0_, y1_ = [v * H for v in P["props"]["year_chips"]["y_band"]]
        cw = 0.28 * W
        x_first, x_last_end = 0.05 * W, 0.38 * W
        ppy = (x_last_end - total - x_first) / (TLPP["years"][-1] - TLPP["years"][0])
        for yr, cname in zip(TLPP["years"], TLPP["chip_colors"]):
            x = x_first + (yr - TLPP["years"][0]) * ppy + off
            if x > W or x + cw < 0:
                continue
            d.line([(x + cw / 2, y1_), (x + cw / 2, 0.62 * H)], fill=G_MID, width=8)
            d.rounded_rectangle([x, y0_ + 0.02 * H, x + cw, y1_ - 0.02 * H], 10, fill=CHIP_COL.get(cname, (200, 60, 60)), outline=(255, 255, 255), width=5)
            d.text((x + cw / 2, (y0_ + y1_) / 2), str(yr), font=font(0.045 * H), fill=(255, 255, 255), anchor="mm", stroke_width=2, stroke_fill=(60, 30, 30))
        state["walk"] = st["step_phase"]
    # SAPMA sayacı (MEC-OSC-001, ENV-PROP-010)
    if "SHOT-013" in src and f in counter_vals:
        b = OSCP["counter"]["bbox"]
        v = counter_vals[f]
        col = (230, 40, 40) if OSC["counter_color"](v, OSCP["counter"]["color_switch_value"]) == "kirmizi" else (250, 200, 30)
        d.rectangle([(b[0] + b[2]) / 2 * W - 6, b[3] * H, (b[0] + b[2]) / 2 * W + 6, 0.86 * H], fill=(30, 30, 30))
        d.rounded_rectangle([b[0] * W, b[1] * H, b[2] * W, b[3] * H], 12, fill=(15, 15, 18), outline=(90, 90, 90), width=5)
        d.text(((b[0] + b[2]) / 2 * W, b[1] * H + 0.022 * H), "SAPMA", font=font(0.017 * H), fill=(240, 240, 240), anchor="mm")
        d.text(((b[0] + b[2]) / 2 * W, b[1] * H + 0.09 * H), f"{v} CM", font=font(0.06 * H), fill=col, anchor="mm")
    # KULE/TOP panosu + kaide (ENV-PROP-013)
    if s0 in P["props"]["arrow_board"]["shots"]:
        ab = P["props"]["arrow_board"]
        b = ab["board_bbox"]
        d.rectangle([b[0] * W, b[1] * H, b[2] * W, b[3] * H], fill=(30, 60, 160), outline=(15, 25, 60), width=6)
        d.text((b[0] * W + 20, b[1] * H + 40), "KULE →", font=font(0.03 * H), fill=(255, 255, 255), anchor="lm")
        d.text((b[2] * W - 20, b[1] * H + (b[3] - b[1]) * H * 0.55), "← TOP", font=font(0.03 * H), fill=(250, 200, 30), anchor="rm")
        pb = ab["pedestal_bbox"]
        d.rectangle([pb[0] * W, pb[1] * H, pb[2] * W, pb[3] * H], fill=(35, 70, 170), outline=(10, 20, 50), width=5)
        tower(d, [pb[0] + 0.05, pb[1] - 0.16, pb[2] - 0.05, pb[1]], (40, 140, 90), (25, 100, 60))
    if s0 in P["props"]["invoice"]["shots"]:
        ib = P["props"]["invoice"]
        b = ib["bbox"]
        d.rectangle([b[0] * W, b[1] * H, b[2] * W, b[3] * H], fill=(250, 248, 240), outline=(200, 60, 50), width=4)
        for k, line in enumerate(ib["text"]):
            d.text(((b[0] + b[2]) / 2 * W, b[1] * H + (0.03 + k * 0.05) * H), line, font=font(0.016 * H if k < 2 else 0.02 * H), fill=(200, 50, 40) if k != 1 else (40, 40, 40), anchor="mm")
    if s0 in P["props"]["lasso"]["shots"]:
        lb = P["props"]["lasso"]["bbox"]
        d.ellipse([lb[0] * W, lb[1] * H, lb[2] * W, lb[1] * H + 0.12 * H], outline=(150, 110, 60), width=10)
    # denge tahtası (MEC-REA-001)
    if s0 in REAP["visible_in"]:
        ang = REA["board_angle"](f, f0=REAP["f0"], f_peak=REAP["f_peak"], peak=REAP["peak_deg"], settle_frames=REAP["settle_frames"], end_val=REAP["end_val"])
        lean = REA["counter_lean"](f, lag=REAP["lag_frames"], gain=REAP["gain"], residual=REAP["residual_deg"], f_peak=REAP["f_peak"],
                                   settle_frames=REAP["settle_frames"], end_val=REAP["end_val"], f0=REAP["f0"], peak=REAP["peak_deg"])
        state["board"] = ang
        state["patron_lean"] = lean
    # gişe (ENV-PROP-016)
    if kind == "interior_ticket_booth":
        bp = P["props"]["booth"]
        cy0 = bp["counter_y_026"][0] if s0 == "SHOT-026" else 0.74
        fd.rectangle([0, cy0 * H, W * (1.0 if s0 != "SHOT-024" else 0.62), H], fill=(200, 40, 40))
        for k in range(0, int(W), 46):
            fd.line([(k, cy0 * H), (k, H)], fill=(150, 25, 25), width=6)
        fd.rectangle([0, cy0 * H - 14, W * (1.0 if s0 != "SHOT-024" else 0.62), cy0 * H], fill=(240, 220, 200))
        if s0 != "SHOT-025":
            sb = bp["sign_bbox_026"] if s0 == "SHOT-026" else [0.05, 0.3, 0.33, 0.38]
            fd.rounded_rectangle([sb[0] * W, sb[1] * H, sb[2] * W, sb[3] * H], 10, fill=(210, 35, 45), outline=(255, 230, 120), width=6)
            fd.text(((sb[0] + sb[2]) / 2 * W, (sb[1] + sb[3]) / 2 * H), "BİLET", font=font((sb[3] - sb[1]) * H * 0.55), fill=(255, 255, 255), anchor="mm")
            pl = bp["plate_bbox_026"] if s0 == "SHOT-026" else [0.04, 0.8, 0.36, 0.9]
            fd.rectangle([pl[0] * W, pl[1] * H, pl[2] * W, pl[3] * H], fill=(250, 250, 245), outline=(30, 60, 160), width=5)
            fd.text(((pl[0] + pl[2]) / 2 * W, pl[1] * H + (pl[3] - pl[1]) * H * 0.3), "MERAK ETMEYİN", font=font((pl[3] - pl[1]) * H * 0.22), fill=(30, 60, 160), anchor="mm")
            fd.text(((pl[0] + pl[2]) / 2 * W, pl[1] * H + (pl[3] - pl[1]) * H * 0.7), "TOP DÜŞMEZ", font=font((pl[3] - pl[1]) * H * 0.32), fill=(210, 35, 45), anchor="mm")
    # karakter durumları
    if "SHOT-009" in src and f >= OS2["green_face_frame"]:
        state["patron_green"] = True
    if any(s in ("SHOT-022",) for s in src):
        state["tourist_green"] = True
    # yüz ifadesi (DEV-003): kare f için DNA tabanlı çizelge
    state["expr"] = {}
    for grp, roles in (("patron", ["patron"]), ("muhendis", ["muhendis"]), ("turist", [r_ for r_ in shot["cast"] if r_.startswith("turist")])):
        if not EXPR.get("enabled", True):
            break
        cur = None
        for a_, b_, ex_id, _src in EXPR["schedule"][grp]:
            if a_ <= f <= b_:
                cur = ex_id
        if cur:
            for r_ in roles:
                state["expr"][r_] = EXPR["features"][cur]
    # karakter kartı katmanı
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(layer)
    if "board" in state:  # tahta ve merdane karakterle aynı katmanda, karakterin altında
        pass
    place_cast(shot, f, cd, state)
    if "board" in state:
        bb = REAP["board_bbox_shot017"]
        bw_ = (bb[2] - bb[0]) * W
        px_i = shot["cast"].index("patron")
        cxp, fy = state["cast_x"][px_i], state["feet"]
        roller = (cxp, fy + 0.035 * H)
        plank = rot([(cxp - bw_ / 2, fy), (cxp + bw_ / 2, fy), (cxp + bw_ / 2, fy + 0.018 * H), (cxp - bw_ / 2, fy + 0.018 * H)], state["board"], roller)
        bl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bl)
        bd.ellipse([roller[0] - 0.035 * H, roller[1] - 0.012 * H, roller[0] + 0.035 * H, roller[1] + 0.045 * H], fill=(120, 80, 45), outline=(40, 25, 15), width=4)
        bd.polygon(plank, fill=(200, 145, 80), outline=(60, 40, 20))
        env.paste(bl, (0, 0), bl)
    if "sway" in state:  # yeşil esnek maket (ön plan, masa üstü)
        gb, ang = state["sway"]
        x0, y0, x1, y1 = gb[0] * W, gb[1] * H, gb[2] * W, gb[3] * H
        piv = ((x0 + x1) / 2, y1)
        n = 8
        for k in range(n):
            ya, yb = y1 - (y1 - y0) * (k + 1) / n, y1 - (y1 - y0) * k / n
            # taban pivotlu eğilme: yükseklikle artan açı (MEC-OSC-002 tek açı, tepe açısı)
            pts = [(x0 + 4 * k, yb), (x1 - 4 * k, yb), (x1 - 4 * k, ya + 3), (x0 + 4 * k, ya + 3)]
            pts = rot(pts, ang, piv)
            fd.polygon(pts, fill=(60, 160, 100, 255), outline=(20, 70, 40, 255))
    return env, layer, fgl


# ------------------------------------------------------------------ derecelendirme (MEC-LGT-001 basamak; karakter etkilenmez)
def grade_gains(shot, plate):
    fmid = (shot["start_frame"] + shot["end_frame"]) // 2
    env, layer, fgl = render_layers(shot, fmid, plate)
    env.paste(fgl, (0, 0), fgl)
    e = np.asarray(env, np.float32)
    a = np.asarray(layer, np.float32)[..., 3:] / 255.0
    cvis = (1 - a)
    cov = float(a.mean())
    env_vis = (e * cvis).sum(axis=(0, 1)) / max(1.0, cvis.sum())
    ch = (np.asarray(layer, np.float32)[..., :3] * a).sum(axis=(0, 1)) / max(1.0, a.sum())
    tgt = np.array(shot["grade"]["target_mean_rgb"], np.float32)
    g = (tgt - cov * ch) / np.maximum(1.0, (1 - cov) * env_vis)
    return np.clip(g, *P["render_assumptions"]["grade_gain_clamp"])


def lut_from_gains(g):
    lut = []
    for c in range(3):
        lut += [int(min(255, round(v * g[c]))) for v in range(256)]
    return lut


# ------------------------------------------------------------------ altyazı (MEC-CAP-001)
CP = P["captions"]
_xh = font(100).getbbox("x", anchor="ls")
X_PER_PT = (-_xh[1]) / 100.0
CAP_SIZE = CP["x_height_ratio_h"] * H / X_PER_PT
CAP_STROKE = max(1, int(round(CP["stroke_ratio_h"] * H)))
cap_at = [None] * NF
for txt, on, off in CP["track"]:
    for f in range(max(0, on), min(NF, off)):
        cap_at[f] = (txt, f - on)


def draw_caption(img, f):
    c = cap_at[f]
    if not c:
        return
    txt, k = c
    s = CAP["caption_scale"](k, s0=CP["pop_s0"], pop_frames=CP["pop_frames"], p=CP["pop_power_p"])
    d = ImageDraw.Draw(img)
    d.text((CP["center_x_ratio"] * W, CP["center_y_ratio"] * H), txt, font=font(CAP_SIZE * s), fill=hx(CP["fill"]), anchor="mm",
           stroke_width=max(1, int(round(CAP_STROKE * s))), stroke_fill=hx(CP["stroke_color"]))


# ------------------------------------------------------------------ ana döngü
def main():
    out_silent = os.path.join(ROOT, "output/render_silent.mp4")
    out_av = os.path.join(ROOT, "output/render.mp4")
    t0 = time.time()
    shot_of = [None] * NF
    for s in P["shots"]:
        for f in range(s["start_frame"], s["end_frame"] + 1):
            shot_of[f] = s
    assert all(shot_of), "kapsanmayan kare var"
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(int(FPS)),
                           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(int(FPS)),
                           "-frames:v", str(NF), out_silent], stdin=subprocess.PIPE)
    cache = {}
    rate_base = P["camera"]["base_rate_pct_per_s"]
    for f in range(NF):
        s = shot_of[f]
        if s["id"] not in cache:
            cache.clear()
            plate = build_plate(s)
            cache[s["id"]] = (plate, lut_from_gains(grade_gains(s, plate)))
        plate, lut = cache[s["id"]]
        env, layer, fgl = render_layers(s, f, plate)
        env = env.point(lut)
        env.paste(layer, (0, 0), layer)
        fgl = fgl.point(lut + list(range(256)))
        env.paste(fgl, (0, 0), fgl)
        # kamera: sabit hızlı merkezî dolly-in (MEC-CAM-001) + sarsıntı (MEC-FXS-001)
        t = (f - s["start_frame"]) / FPS
        S = CAM["dolly_scale"](t, rate_pct_per_s=s["camera"]["dolly_rate_pct_per_s"])
        if s["camera"]["max_scale"]:
            S = min(S, s["camera"]["max_scale"])
        dx = FXS["shake_offset"](f, onset=FXSP["onset_frame"], amp=FXSP["amp_frame_width"], decay_frames=FXSP["decay_frames"],
                                 tau_frames=FXSP["tau_frames"]) * W
        dy = FXS["shake_offset"](f, onset=FXSP["onset_frame"], amp=FXSP["amp_y_frame_height"], decay_frames=FXSP["decay_frames"],
                                 tau_frames=FXSP["tau_frames"]) * H  # iterasyon 2 (DEV-009): ikinci eksen
        w, h = W / S, H / S
        x0, y0 = (W - w) / 2 - dx / S, (H - h) / 2 - dy / S
        if x0 < 0 or x0 + w > W or y0 < 0 or y0 + h > H:  # sarsıntı kadraj dışına taşarsa kenar pikseliyle doldur
            padx = int(math.ceil(max(-x0, x0 + w - W, 0))) + 2
            pady = int(math.ceil(max(-y0, y0 + h - H, 0))) + 2
            env = Image.fromarray(np.pad(np.asarray(env), ((pady, pady), (padx, padx), (0, 0)), mode="edge"))
            x0 += padx; y0 += pady
        frame = env.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h))
        draw_caption(frame, f)
        ff.stdin.write(frame.tobytes())
        if f % 150 == 0:
            print(f"kare {f}/{NF}  {time.time() - t0:.1f}s", flush=True)
    ff.stdin.close()
    ff.wait()
    t_render = time.time() - t0
    # ses: referans izi YALNIZ dahili senkron karşılaştırması için (yeniden üretilmedi)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", out_silent, "-i", os.path.join(ROOT, "input/reference.mp4"),
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "copy", "-shortest", out_av], check=True)
    log = {"render_seconds": round(t_render, 1), "total_seconds": round(time.time() - t0, 1), "frames": NF,
           "outputs": {"silent": "output/render_silent.mp4", "with_reference_audio": "output/render.mp4"}, "font": FONT_BOLD,
           "caption_font_size_px": round(CAP_SIZE, 2), "caption_stroke_px": CAP_STROKE}
    json.dump(log, open(os.path.join(ROOT, "reconstruction/scenes/render_log.json"), "w"), indent=1)
    print(json.dumps(log))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--preview":
        # tek kare önizleme: render.py --preview f1,f2,...  -> scratch PNG
        outd = sys.argv[3] if len(sys.argv) > 3 else "/tmp"
        shot_of = {}
        for s in P["shots"]:
            for f in range(s["start_frame"], s["end_frame"] + 1):
                shot_of[f] = s
        for f in [int(x) for x in sys.argv[2].split(",")]:
            s = shot_of[f]
            plate = build_plate(s)
            env, layer, fgl = render_layers(s, f, plate)
            lut = lut_from_gains(grade_gains(s, plate))
            env = env.point(lut)
            env.paste(layer, (0, 0), layer)
            fgl = fgl.point(lut + list(range(256)))
            env.paste(fgl, (0, 0), fgl)
            t = (f - s["start_frame"]) / FPS
            S = CAM["dolly_scale"](t, rate_pct_per_s=s["camera"]["dolly_rate_pct_per_s"])
            if s["camera"]["max_scale"]:
                S = min(S, s["camera"]["max_scale"])
            w, h = W / S, H / S
            fr = env.resize((W, H), Image.BILINEAR, box=((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2))
            draw_caption(fr, f)
            fr.save(os.path.join(outd, f"p_{f:06d}.png"))
    else:
        main()
