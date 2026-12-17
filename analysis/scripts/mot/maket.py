#!/usr/bin/env python3
"""SHOT-019 maket: kule (yeşil/koyu, mavi panodan ayrılan) eğim açısı ve turuncu topun kule eksenine göre x ofseti.
usage maket.py start end -> JSON"""
import sys,json,numpy as np
from PIL import Image
D='/tmp/claude-0/s/029102691507/scratchpad/mot/f/'
a,b=int(sys.argv[1]),int(sys.argv[2]); out=[]
for f in range(a,b+1):
    im=np.asarray(Image.open(D+'%05d.jpg'%f).convert('RGB')).astype(int); H,W,_=im.shape
    R,G,B=im[...,0],im[...,1],im[...,2]
    tower=((G>B+5)&(R<110))|((np.maximum(np.maximum(R,G),B)<70)&(B<G+25))
    orange=(R>90)&(R-B>60)&(G<R-20)&(G>B-10)
    rows=range(int(0.33*H),int(0.60*H),4); pts=[]
    for y in rows:
        xs=np.nonzero(tower[y,int(0.52*W):int(0.82*W)])[0]
        if len(xs)>=6: pts.append((y,np.median(xs)+int(0.52*W)))
    rec={'frame':f}
    if len(pts)>8:
        P=np.array(pts,float); c=np.polyfit(P[:,0],P[:,1],1)   # x = c0*y + c1
        rec['tower_tilt_deg']=round(float(np.degrees(np.arctan(-c[0]))),2)  # + : üst sağa
        top=P[P[:,0]<0.40*H]; rec['tower_top_x']=round(float(top[:,1].mean()/W),4) if len(top) else None
        # üst/alt yarı ayrı eğim (bükülme)
        up=P[P[:,0]<0.47*H]; lo=P[P[:,0]>=0.47*H]
        if len(up)>3: rec['tilt_upper_deg']=round(float(np.degrees(np.arctan(-np.polyfit(up[:,0],up[:,1],1)[0]))),2)
        if len(lo)>3: rec['tilt_lower_deg']=round(float(np.degrees(np.arctan(-np.polyfit(lo[:,0],lo[:,1],1)[0]))),2)
    sub=orange[int(0.38*H):int(0.56*H),int(0.50*W):int(0.76*W)]; ys,xs=np.nonzero(sub)
    if len(xs)>30:
        bx=xs.mean()+int(0.50*W); by=ys.mean()+int(0.38*H)
        rec['ball_x']=round(bx/W,4); rec['ball_y']=round(by/H,4); rec['ball_px']=int(len(xs))
        if 'tower_tilt_deg' in rec: rec['ball_off_axis_x']=round(float((bx-(c[0]*by+c[1]))/W),4)
    out.append(rec)
print(json.dumps(out))
