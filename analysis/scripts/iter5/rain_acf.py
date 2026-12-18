#!/usr/bin/env python3
"""Yağmur çizgisi uzunluk/genişlik: maske (I-medyan21>14) otokorelasyonu, çizgi ekseni boyunca ve dik yönde (rastgele doğru parçaları için
otokorelasyon üçgen: C(d)=1-d/L). Eksen açısı rain_meas.py (106.8-106.9 deg; görüntü y aşağı). Kullanım: rain_acf.py video [json]"""
import cv2, numpy as np, json, subprocess, sys, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
vid = sys.argv[1]
OFF = int(sys.argv[3]) if len(sys.argv) > 3 else 0
shots = {s["id"]: s for s in json.load(open(os.path.join(ROOT, "analysis/shots.json")))["shots"]}
CROPS = {"SHOT-011": (0, 230, 100, 700), "SHOT-012": (200, 520, 1000, 1250)}
out = {}
for sid, (x0, x1, y0, y1) in CROPS.items():
    a = shots[sid]["start_frame"] + 6
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ROOT, vid), "-vf", f"select=between(n\\,{a - OFF}\\,{a - OFF + 20}),format=gray", "-vsync", "0", "-f", "rawvideo", "-"], capture_output=True, check=True)
    V = np.frombuffer(r.stdout, np.uint8).reshape(-1, 1280, 720)[:, y0:y1, x0:x1]
    ax, ac, lum, cont = [], [], [], []
    for I in V:
        med = cv2.medianBlur(I, 21); m = ((I.astype(np.int16) - med) > 14).astype(np.float32); lum.append(float(med.mean()))
        cont.append(float((I.astype(np.float32) - med)[m > 0].mean()))
        # çizgi ekseni (görüntü koordinatında yön): 106.85 deg -> (cos, sin)
        th = np.radians(106.85); h, w = m.shape
        Mrot = cv2.getRotationMatrix2D((w / 2, h / 2), 106.85 - 90, 1)  # çizgiyi dikeye getir
        mr = cv2.warpAffine(m, Mrot, (w, h)); mr = mr[h // 4:3 * h // 4, w // 4:3 * w // 4]; mr -= mr.mean()
        F = np.fft.fft2(mr, s=(mr.shape[0] * 2, mr.shape[1] * 2)); C = np.fft.ifft2(np.abs(F) ** 2).real; C /= C[0, 0]
        ax.append(C[:120, 0]); ac.append(C[0, :20])
    ax = np.mean(ax, 0); ac = np.mean(ac, 0)
    # genişlik ~ dik yönde C(d) yarı-yükseklik; uzunluk ~ C(d)->~0 e (çizgi ekseni) ilk %10 altı geçişi
    Lx = int(np.argmax(ax < 0.1 * ax[1])) if (ax < 0.1 * ax[1]).any() else None
    half = ac[0] * 0.5; Wd = float(np.argmax(ac < 0.5 * ac[1]))
    out[sid] = {"axis_len_px_C<0.1": Lx, "axis_half_decay_px": int(np.argmax(ax < 0.5 * ax[1])), "perp_half_decay_px": Wd, "bg_luma_mean": float(np.mean(lum)), "streak_excess_luma_mean": float(np.mean(cont)),
                "acf_axis": [round(float(v), 3) for v in ax[:100:5]], "acf_perp": [round(float(v), 3) for v in ac[:12]]}
    print(sid, {k: v for k, v in out[sid].items() if not k.startswith("acf")})
if len(sys.argv) > 2 and sys.argv[2] != '-': json.dump(out, open(os.path.join(ROOT, sys.argv[2]), "w"), indent=1)
