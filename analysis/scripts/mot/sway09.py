#!/usr/bin/env python3
"""SHOT-009 esnek (yeşil çizgili) maket salınımı: yeşil piksellerin satır bazlı medyan x'i;
üst bant (y 0.50-0.56) ile taban bandı (y 0.68-0.72) arasındaki x farkı ve eğim açısı.
usage sway09.py start end -> JSON"""
import sys,json,numpy as np
from PIL import Image
D='/tmp/claude-0/s/029102691507/scratchpad/mot/f/'
a,b=int(sys.argv[1]),int(sys.argv[2]); out=[]
for f in range(a,b+1):
    im=np.asarray(Image.open(D+'%05d.jpg'%f).convert('RGB')).astype(int); H,W,_=im.shape
    R,G,B=im[...,0],im[...,1],im[...,2]
    g=(G>R+40)&(G>B+10)
    def band(y0,y1):
        s=g[int(y0*H):int(y1*H),int(0.25*W):int(0.8*W)]; ys,xs=np.nonzero(s)
        return (np.median(xs)+int(0.25*W))/W if len(xs)>40 else None, len(xs)
    rows=[];
    for y in np.arange(0.46,0.74,0.01):
        x,n=band(y,y+0.01)
        if x is not None: rows.append((y+0.005,x))
    rec={'frame':f}
    if len(rows)>8:
        P=np.array(rows); c=np.polyfit(P[:,0]*H,P[:,1]*W,1)
        rec['tilt_deg']=round(float(np.degrees(np.arctan(-c[0]))),2)
        rec['top_x']=round(float(P[P[:,0]<0.52][:,1].mean()),4) if (P[:,0]<0.52).any() else None
        rec['base_x']=round(float(P[P[:,0]>0.68][:,1].mean()),4) if (P[:,0]>0.68).any() else None
        rec['rows']=len(rows)
    out.append(rec)
print(json.dumps(out))
