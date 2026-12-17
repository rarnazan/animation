#!/usr/bin/env python3
"""Yatay bant kaydırma: ardışık karelerde yatay bant (y0-y1 normalize) için 1D NCC ile x kayması (px, tam çözünürlük).
usage strip_shift.py start end y0 y1 [maxshift=60] -> JSON [{frame, dx_px, cum_px}]"""
import sys,json,numpy as np
from PIL import Image
D='/tmp/claude-0/s/029102691507/scratchpad/mot/f/'
a,b=int(sys.argv[1]),int(sys.argv[2]); y0,y1=float(sys.argv[3]),float(sys.argv[4]); M=int(sys.argv[5]) if len(sys.argv)>5 else 60
def L(f):
    im=np.asarray(Image.open(D+'%05d.jpg'%f).convert('L'),float); H,W=im.shape
    return im[int(y0*H):int(y1*H)]
prev=L(a); out=[{'frame':a,'dx_px':0.0,'cum_px':0.0}]; cum=0.0
for f in range(a+1,b+1):
    cur=L(f); W=cur.shape[1]; best=(-2,0); sc={}
    for s in range(-M,M+1):
        A=prev[:,max(0,s):W+min(0,s)]; B=cur[:,max(0,-s):W-max(0,s)]
        A=A-A.mean(); B=B-B.mean(); n=(A*B).sum()/np.sqrt((A*A).sum()*(B*B).sum()+1e-9); sc[s]=n
        if n>best[0]: best=(n,s)
    s=best[1]; d=0.0
    if -M<s<M:
        y_1,y0_,y1_=sc[s-1],sc[s],sc[s+1]; den=(y_1-2*y0_+y1_); d=0.5*(y_1-y1_)/den if den!=0 else 0
    dx=-(s+d)  # içerik sağa kayarsa +
    cum+=dx; out.append({'frame':f,'dx_px':round(dx,2),'cum_px':round(cum,1),'ncc':round(best[0],3)}); prev=cur
print(json.dumps(out))
