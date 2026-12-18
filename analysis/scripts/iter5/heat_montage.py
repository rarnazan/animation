#!/usr/bin/env python3
"""Sahne başına: 3 örnek kare (başı/ortası/sonu) + kamera-telafili artık enerji ısı haritası (görsel inceleme için)."""
import numpy as np, json, cv2, subprocess, sys, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
shots = json.load(open(os.path.join(ROOT, "analysis/shots.json")))["shots"]
dc = np.load(os.path.join(os.environ.get("ITER5_CACHE", "/tmp/iter5_cache"), "ref_dcmp.npy")).astype(np.float32)
def fr(i):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ROOT, "input/reference.mp4"), "-vf", f"select=eq(n\\,{i}),scale=180:320", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(320, 180, 3).copy()
for s in shots:
    a, b = s["start_frame"] + 3, s["end_frame"]
    if b - a < 6: continue
    hm = np.nanmean(dc[a:b], axis=0); hm = np.clip(hm / 12 * 255, 0, 255).astype(np.uint8)
    hm = cv2.resize(cv2.applyColorMap(hm, cv2.COLORMAP_JET), (180, 320))
    ims = [fr(a), fr((a + b) // 2), fr(b - 1), hm]
    cv2.putText(ims[0], s["id"][-3:], (4, 16), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 255, 255), 1)
    cv2.imwrite(os.path.join(OUT, s["id"] + ".png"), np.hstack(ims))
