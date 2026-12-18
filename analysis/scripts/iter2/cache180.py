"""video -> 180x320 RGB npy (scratchpad önbelleği). usage: cache180.py <video> <out.npy>"""
import subprocess, sys, numpy as np
p = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', sys.argv[1], '-vf', 'scale=180:320:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
a = np.frombuffer(p.stdout, np.uint8).reshape(-1, 320, 180, 3); np.save(sys.argv[2], a); print(a.shape)
