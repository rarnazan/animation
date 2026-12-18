"""DEV-003 değerlendirme: lead kafa blob kutusu (head_meas.py) içi gri kırpma (48x48) benzerliği ref vs render (SSIM global + MSE), ifade AÇIK vs KAPALI.
Yalnız ifade çizelgesinde (patron/mühendis/turist) bir ifade tanımlı kareler (ifade etkin) ve tüm kareler ayrı raporlanır.
usage: face_eval.py   (scratchpad/it2/f/{fr,fe,fx}_NNN.png + face_*.json)"""
import json, numpy as np, statistics as st
from PIL import Image
SP = "/tmp/claude-0/s/029102691507/scratchpad/it2/"
R = "/home/user/tersinem-hendislik/"
P = json.load(open(R + "reconstruction/scenes/params.json")); fr = json.load(open(SP + "frames_face.json"))
sch = P["expressions"]["schedule"]
def active(f): return any(a <= f <= b for g in sch.values() for a, b, *_ in g)
def lead(rows):
    c = [r for r in rows if 0.28 <= r["cy_frac_H"] <= 0.80]; return max(c, key=lambda r: r["w_px"]) if c else None
def crop(tag, i, b):
    im = Image.open(f"{SP}f/{tag}_{i:03d}.png").convert("L"); W, H = im.size
    x0, x1 = (b["cx_frac_W"] * W - b["w_px"] / 2), (b["cx_frac_W"] * W + b["w_px"] / 2); y0, y1 = b["top_frac_H"] * H, b["bottom_frac_H"] * H
    return np.asarray(im.crop((int(x0), int(y0), int(x1), int(y1))).resize((48, 48), Image.BILINEAR), np.float64)
def ssim(x, y):
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2; mx, my = x.mean(), y.mean(); vx, vy, cxy = x.var(), y.var(), ((x - mx) * (y - my)).mean()
    return ((2 * mx * my + c1) * (2 * cxy + c2)) / ((mx ** 2 + my ** 2 + c1) * (vx + vy + c2))
data = {t: json.load(open(f"{SP}face_{t}.json")) for t in ("fr", "fe", "fx")}
out = {}
for name, sel in (("expr_frames", True), ("all_frames", None)):
    rows = []
    for i, f in enumerate(fr):
        if sel and not active(f): continue
        a, e, x = (lead(data[t][str(f)]) for t in ("fr", "fe", "fx"))
        if not (a and e and x): continue
        cr = crop("fr", i, a); ce = crop("fe", i, e); cx = crop("fx", i, x)
        rows.append({"frame": f, "ssim_on": ssim(cr, ce), "ssim_off": ssim(cr, cx), "mse_on": float(((cr - ce) ** 2).mean()), "mse_off": float(((cr - cx) ** 2).mean())})
    out[name] = {"n": len(rows), "ssim_expr_on": round(st.mean(r["ssim_on"] for r in rows), 4), "ssim_expr_off": round(st.mean(r["ssim_off"] for r in rows), 4),
                 "mse_expr_on": round(st.mean(r["mse_on"] for r in rows), 1), "mse_expr_off": round(st.mean(r["mse_off"] for r in rows), 1),
                 "frac_frames_improved_ssim": round(sum(r["ssim_on"] > r["ssim_off"] for r in rows) / len(rows), 3)}
print(json.dumps(out, indent=1)); json.dump(out, open(SP + "face_eval.json", "w"), indent=1)
