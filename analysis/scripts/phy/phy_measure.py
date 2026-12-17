#!/usr/bin/env python3
"""PHYSICS AGENT ölçümleri (deterministik, numpy + ffmpeg).
Kullanım: python3 analysis/scripts/phy/phy_measure.py
Çıktı: analysis/scripts/phy/data/*.json
 1) pendulum_arc.json   : küre (SHOT-013/014/015) y vs x — sarkaç yayı var mı (parabol eğriliği)
 2) phase_s19.json      : SHOT-019 kule tepe yer değiştirmesi vs topun kule eksenine göre ofseti (faz)
 3) board_lean_lag.json : SHOT-017+018 tahta açısı vs patron eğilmesi çapraz korelasyon gecikmesi
 4) pendulum_equiv.json : T -> eşdeğer basit sarkaç boyu L=gT²/4π², frekans oranları
 5) shake_*.json        : faz korelasyonuyla global kare kayması (deprem k400-431, turist SHOT-022, tayfun SHOT-012)
 6) tree_fall.json      : SHOT-012 ağaç yeşil maske ağırlık merkezi (k660-709)
"""
import json, os, subprocess
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
MOT = os.path.join(ROOT, "analysis/scripts/mot/data")
OUT = os.path.join(ROOT, "analysis/scripts/phy/data")
VID = os.path.join(ROOT, "input/reference.mp4")
FPS = 30.0
G = 9.81
os.makedirs(OUT, exist_ok=True)


def load(n):
    return json.load(open(os.path.join(MOT, n)))


def dump(n, d):
    json.dump(d, open(os.path.join(OUT, n), "w"), indent=1, ensure_ascii=False)
    print(n, json.dumps(d, ensure_ascii=False)[:400])


def frames(start, end, w=180, h=320):
    """start..end (dahil) gri kareler, küçültülmüş."""
    cmd = ["ffmpeg", "-loglevel", "error", "-i", VID, "-vf",
           f"select='between(n,{start},{end})',scale={w}:{h},format=gray", "-vsync", "0",
           "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(float)
    return a


def frames_rgb(start, end, w=180, h=320):
    cmd = ["ffmpeg", "-loglevel", "error", "-i", VID, "-vf",
           f"select='between(n,{start},{end})',scale={w}:{h}", "-vsync", "0",
           "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(float)


def phase_shift(a, b):
    """b'nin a'ya göre (dy, dx) kayması, alt-piksel (parabolik tepe)."""
    win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    A = np.fft.fft2((a - a.mean()) * win); B = np.fft.fft2((b - b.mean()) * win)
    R = A.conj() * B; R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real
    iy, ix = np.unravel_index(np.argmax(r), r.shape)
    def sub(c, m, n):
        cm, cp = r[(c[0] - (m == 0)) % r.shape[0], (c[1] - (m == 1)) % r.shape[1]], r[(c[0] + (m == 0)) % r.shape[0], (c[1] + (m == 1)) % r.shape[1]]
        c0 = r[c]; den = cm - 2 * c0 + cp
        return 0.0 if den == 0 else 0.5 * (cm - cp) / den
    dy = iy + sub((iy, ix), 0, 0); dx = ix + sub((iy, ix), 1, 0)
    if dy > a.shape[0] / 2: dy -= a.shape[0]
    if dx > a.shape[1] / 2: dx -= a.shape[1]
    return float(dy), float(dx), float(r.max())


# 1) sarkaç yayı
arc = {}
for s in ("s13_ball.json", "s14_ball.json", "s15_ball.json"):
    d = load(s)
    k = [x for x in d if x.get("ball_rel_x") is not None and x.get("ball_y") is not None]
    x = np.array([q["ball_rel_x"] for q in k]); y = np.array([q["ball_y"] for q in k])
    sc = np.array([q.get("sign_scale", 1.0) for q in k])
    fr = np.array([q["frame"] for q in k], float)
    # dolly etkisini kaba gidermek için y'yi zamana doğrusal detrend et, sonra x'e karşı parabol
    yt = y - np.polyval(np.polyfit(fr, y, 1), fr)
    c2, c1, c0 = np.polyfit(x, yt, 2)
    pred = np.polyval([c2, c1, c0], x); ss = ((yt - yt.mean()) ** 2).sum()
    r2 = float(1 - ((yt - pred) ** 2).sum() / ss) if ss > 0 else None
    xr = float(x.max() - x.min())
    arc[s[:3]] = {"n": len(k), "x_range_framew": round(xr, 4), "y_range_detrended_frameh": round(float(yt.max() - yt.min()), 4),
                  "parabola_c2": round(float(c2), 4), "r2_y_vs_x": None if r2 is None else round(r2, 3),
                  "rise_at_extremes_frameh": round(float(c2 * (xr / 2) ** 2), 4),
                  "note": "c2<0 => uçlarda küre ekranda yukarı (y küçülür) = sarkaç yayı; |rise| ~0 => saf yatay öteleme"}
dump("pendulum_arc.json", arc)

# 2) SHOT-019 faz
d = load("s19_maket.json")
fr = np.array([q["frame"] for q in d], float)
top = np.array([q["tower_top_x"] for q in d]); ball = np.array([q["ball_x"] for q in d]); off = np.array([q["ball_off_axis_x"] for q in d])
tdisp = top - top[:10].mean(); bdisp = ball - ball[:10].mean(); odisp = off - off[:10].mean()
dump("phase_s19.json", {
    "frames": [int(fr[0]), int(fr[-1])],
    "tower_top_disp_max": round(float(tdisp.max()), 4),
    "ball_abs_disp_range": round(float(bdisp.max() - bdisp.min()), 4),
    "ball_rel_axis_disp_min": round(float(odisp.min()), 4),
    "corr_tower_vs_ball_abs": round(float(np.corrcoef(tdisp, bdisp)[0, 1]), 3),
    "corr_tower_vs_ball_rel_axis": round(float(np.corrcoef(tdisp, odisp)[0, 1]), 3),
    "ratio_ball_rel_over_tower": round(float(np.polyfit(tdisp, odisp, 1)[0]), 3),
    "note": "top mutlak konumda ~sabit; kuleye göre ofset = -kule yer değiştirmesi => göreli 180°; mutlak top salınımı yok (sıfır genlik)"})

# 3) tahta–eğilme gecikmesi
b = load("s17_lean.json") + load("s18_lean.json")
b = sorted(b, key=lambda q: q["frame"])
fr = np.array([q["frame"] for q in b], float)
ang = np.array([q["board_angle_deg"] for q in b]); lean = np.array([q["lean_deg"] for q in b])
m = fr >= 1030
fa, aa, ll = fr[m], ang[m], lean[m]
best = None; res = []
for lag in range(-5, 21):
    if lag >= 0:
        x, y = aa[:len(aa) - lag], ll[lag:]
    else:
        x, y = aa[-lag:], ll[:lag]
    r = float(np.corrcoef(x, y)[0, 1]); res.append({"lag_frames": lag, "r": round(r, 3)})
    if best is None or r < best[1]: best = (lag, r)
dump("board_lean_lag.json", {"frames": [int(fa[0]), int(fa[-1])], "board_peak": [int(fa[aa.argmax()]), round(float(aa.max()), 2)],
                             "lean_min": [int(fa[ll.argmin()]), round(float(ll.min()), 2)],
                             "best_anticorr_lag_frames": best[0], "best_r": round(best[1], 3),
                             "gain_lean_per_board_deg": round(float(ll.min() / aa.max()), 3),
                             "xcorr": res,
                             "note": "negatif r = eğilme tahtaya zıt; lag>0 = eğilme tahtadan sonra"})

# 4) eşdeğer sarkaç
def L(T): return G * T * T / (4 * np.pi ** 2)
T_vid = 88.4 / FPS; T_real = 1 / 0.15
dump("pendulum_equiv.json", {
    "T_video_ball_s": round(T_vid, 3), "L_equiv_video_m": round(L(T_vid), 2),
    "T_real_ref_s": round(T_real, 2), "T_real_source": "Taipei 101 temel mod frekansı ~0.15 Hz (ESC2016-603 özeti, web araması) -> T=1/f; TMD bu moda ayarlı",
    "L_equiv_real_m": round(L(T_real), 2),
    "time_scale_real_over_video": round(T_real / T_vid, 2),
    "T_s09_flex_model_s": round(47.5 / FPS, 3), "L_equiv_s09_m": round(L(47.5 / FPS), 2),
    "ratio_ball_over_s09": round(88.4 / 47.5, 3),
    "max_speed_video_if_A1m_mps": round(2 * np.pi * 1.0 / T_vid, 2),
    "max_speed_real_if_A1m_mps": round(2 * np.pi * 1.0 / T_real, 2),
    "max_acc_video_if_A1m_mps2": round((2 * np.pi / T_vid) ** 2 * 1.0, 2),
    "max_acc_real_if_A1m_mps2": round((2 * np.pi / T_real) ** 2 * 1.0, 2),
    "note": "A=1 m anlatı değeri ('tam 1 metre'); sinüs için v=Aω, a=Aω²"})

# 5) global kayma (sarsıntı)
def shake(start, end, name, roi=None):
    a = frames(start, end)
    if roi: a = a[:, roi[0]:roi[1], roi[2]:roi[3]]
    out = []
    for i in range(1, len(a)):
        dy, dx, pk = phase_shift(a[i - 1], a[i])
        out.append({"frame": start + i, "dx_px180": round(dx, 2), "dy_px320": round(dy, 2), "peak": round(pk, 3),
                    "absdiff": round(float(np.abs(a[i] - a[i - 1]).mean()), 2)})
    dx = np.array([o["dx_px180"] for o in out]); dy = np.array([o["dy_px320"] for o in out])
    cx = np.cumsum(dx); cy = np.cumsum(dy)
    # işaret değişimi sayısı (salınım)
    sgn = np.sign(dx[np.abs(dx) > 0.3]); flips = int((np.diff(sgn) != 0).sum()) if len(sgn) > 1 else 0
    dump(name, {"frames": [start, end], "per_frame": out, "max_abs_dx": round(float(np.abs(dx).max()), 2),
                "max_abs_dy": round(float(np.abs(dy).max()), 2), "cum_dx_range": round(float(cx.max() - cx.min()), 2),
                "cum_dy_range": round(float(cy.max() - cy.min()), 2), "dx_sign_flips": flips,
                "unit": "px (180x320 küçültülmüş kare); 1 px = 1/180 kare gen. (x), 1/320 kare yük. (y)"})
shake(398, 431, "shake_quake.json")
shake(1260, 1304, "shake_s22_tourists.json")
shake(653, 709, "shake_s12_typhoon.json")

# 6) ağaç devrilmesi: yeşil (taç) maske
a = frames_rgb(655, 709)
res = []
for i, im in enumerate(a):
    r, g, bb = im[..., 0], im[..., 1], im[..., 2]
    msk = (g > r * 1.15) & (g > bb * 1.05) & (g > 60)
    msk[:, :int(0.30 * msk.shape[1])] = False  # sol arka plan ağaçlarını dışla
    msk[int(0.62 * msk.shape[0]):, :] = False   # zemin/yansıma
    ys, xs = np.nonzero(msk)
    if len(xs) < 50:
        res.append({"frame": 655 + i, "px": int(len(xs))}); continue
    cx, cy = xs.mean() / msk.shape[1], ys.mean() / msk.shape[0]
    top = np.percentile(ys, 3) / msk.shape[0]
    res.append({"frame": 655 + i, "px": int(len(xs)), "cx": round(float(cx), 4), "cy": round(float(cy), 4), "top_y": round(float(top), 4)})
dump("tree_fall.json", res)
# ilerleme eğrisi (fit_easing girdisi)
k = [q for q in res if "cy" in q]
json.dump([{"frame": q["frame"], "value": q["cy"]} for q in k], open(os.path.join(OUT, "tree_cy_samples.json"), "w"))

# 7) türetilmiş istatistikler: küre katılığı (NCC), ağaç hız evreleri, turist sahnesi kamera salınım periyodu, sarsıntı sönümü
extra = {}
for s in ("s13_ball.json", "s14_ball.json", "s15_ball.json"):
    v = [q["ncc_ball"] for q in load(s) if q.get("ncc_ball") is not None]
    extra[f"ncc_min_{s[:3]}"] = round(float(min(v)), 3)
tf = [q for q in json.load(open(os.path.join(OUT, "tree_fall.json"))) if "cx" in q]
def vel(a, b):
    qa = [q for q in tf if q["frame"] == a][0]; qb = [q for q in tf if q["frame"] == b][0]
    return round((qb["cx"] - qa["cx"]) / (b - a), 4)
extra["tree_cx_vel_k655_670"] = vel(655, 670)
extra["tree_cx_vel_k670_688"] = vel(670, 688)
extra["tree_cx_vel_k688_695"] = vel(688, 695)
extra["tree_top_y_vel_k696_704"] = round((0.2281 - 0.1219) / 8, 4)
sh = json.load(open(os.path.join(OUT, "shake_s22_tourists.json")))["per_frame"]
t = np.array([p["frame"] for p in sh], float); x = np.cumsum([p["dx_px180"] for p in sh])
best = None
for P in np.arange(20, 120, 0.5):
    w = 2 * np.pi / P; M = np.stack([np.ones_like(t), t - t[0], np.cos(w * t), np.sin(w * t)], 1)
    c, *_ = np.linalg.lstsq(M, x, rcond=None); r = float(np.sqrt(((M @ c - x) ** 2).mean()))
    if best is None or r < best[0]: best = (r, P, c)
r, P, c = best
extra["s22_camera_sway"] = {"period_frames": float(P), "period_s": round(P / FPS, 3), "amp_px180": round(float(np.hypot(c[2], c[3])), 2),
                            "amp_frame_w": round(float(np.hypot(c[2], c[3])) / 180, 4), "rmse_px": round(r, 3),
                            "r2": round(1 - r * r / float(((x - x.mean()) ** 2).mean()), 3), "n_cycles_visible": round((t[-1] - t[0]) / P, 2)}
q = json.load(open(os.path.join(OUT, "shake_quake.json")))["per_frame"]
amp = [(p["frame"], float(np.hypot(p["dx_px180"], p["dy_px320"]))) for p in q if p["frame"] >= 408]
extra["quake_shake"] = {"onset_frame": 408, "peak_frame": max(amp, key=lambda a: a[1])[0], "peak_px": round(max(a[1] for a in amp), 2),
                        "frames_until_below_0p3px": next(f for f, a in amp if f > 412 and a < 0.3 and all(b < 0.4 for g, b in amp if g > f)) - 408,
                        "dx_alternates_every_frame_k408_411": True, "dominant_freq_hz": 15.0,
                        "note": "işaret her kare değişiyor => Nyquist (15 Hz) civarı titreşim; prosedürel kamera sarsıntısı"}
dump("derived.json", extra)
