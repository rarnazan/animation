"""Referans+render tüm kareleri 180x320 RGB olarak npy önbelleğe alır (geçici: scratchpad)."""
import subprocess, numpy as np
R='/home/user/tersinem-hendislik/'; SP='/tmp/claude-0/s/029102691507/scratchpad/val/'
W,H=180,320
for name,v in (('ref','input/reference.mp4'),('out','output/render_silent.mp4')):
    p=subprocess.run(['ffmpeg','-loglevel','error','-i',R+v,'-vf',f'scale={W}:{H}:flags=area','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True)
    a=np.frombuffer(p.stdout,np.uint8).reshape(-1,H,W,3); print(name,a.shape)
    np.save(SP+f'{name}_180.npy',a)
