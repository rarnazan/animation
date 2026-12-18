#!/usr/bin/env python3
"""Görsel karşılaştırma montajı (ölçüm değil, kanıt görseli): satırlar referans | iter2 (Pillow) | iter3 (Three.js),
sütunlar seçili kareler. Kullanım: side_by_side.py OUT.jpg f1,f2,...  (kareler 240x427'ye ölçeklenir)"""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
out, fs = sys.argv[1], [int(x) for x in sys.argv[2].split(",")]
VIDS = [("referans", "input/reference.mp4"), ("iter2 Pillow", "output/render_silent.mp4"), ("iter3 Three.js", "output/render_three_silent.mp4")]
w, h = 240, 427


def grab(path):
    sel = "+".join(f"eq(n\\,{f})" for f in fs)
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ROOT, path), "-vf", f"select='{sel}',scale={w}:{h}", "-vsync", "0",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(-1, h, w, 3)


canvas = Image.new("RGB", (len(fs) * (w + 6), len(VIDS) * (h + 22)), "white")
d = ImageDraw.Draw(canvas)
for ri, (name, p) in enumerate(VIDS):
    arr = grab(p)
    for ci, f in enumerate(fs):
        x, y = ci * (w + 6), ri * (h + 22)
        canvas.paste(Image.fromarray(arr[ci]), (x, y + 20))
        d.text((x + 4, y + 4), f"{name}  k{f}", fill=(0, 0, 0))
canvas.save(os.path.join(ROOT, out), quality=85)
print(out, canvas.size)
