#!/usr/bin/env python3
"""Denge tahtası sahnesi (SHOT-017/018): patron mor gövde PCA ekseni, tahta (açık ahşap) PCA açısı,
mühendis mavi gövde merkezi. Açılar derece; + = saat yönünde (ekranda sağ taraf aşağı)."""
import json,sys,numpy as np
from PIL import Image
D='/tmp/claude-0/s/029102691507/scratchpad/mot/f/'
def pca(ys,xs):
    if len(xs)<50: return None
    X=np.stack([xs,ys],1).astype(float); m=X.mean(0); C=np.cov((X-m).T)
    w,V=np.linalg.eigh(C); v=V[:,1]; return m,v,w
out=[]
for f in range(int(sys.argv[1]),int(sys.argv[2])+1):
    im=np.asarray(Image.open(D+'%05d.jpg'%f).convert('RGB')).astype(int)
    H,W,_=im.shape; R,G,B=im[...,0],im[...,1],im[...,2]
    rec={'frame':f}
    pur=(R>100)&(R<200)&(G<90)&(B>170)
    ys,xs=np.nonzero(pur); p=pca(ys,xs)
    if p:
        m,v,w=p
        if v[1]<0: v=-v           # aşağı yönlü
        rec['body_cx']=round(m[0]/W,4); rec['body_cy']=round(m[1]/H,4)
        rec['body_tilt_deg']=round(float(np.degrees(np.arctan2(-v[0],v[1]))),2) # + : üst sağa yatık
        rec['body_area']=int(len(xs))
        top=ys<np.percentile(ys,25); bot=ys>np.percentile(ys,75)
        rec['body_top_x']=round(xs[top].mean()/W,4); rec['body_bot_x']=round(xs[bot].mean()/W,4)
    y0=int(float(sys.argv[3])*H) if len(sys.argv)>3 else int(0.66*H)
    y1=int(float(sys.argv[4])*H) if len(sys.argv)>4 else int(0.84*H)
    sub=im[y0:y1]; r,g,b=sub[...,0],sub[...,1],sub[...,2]
    tan=(r>170)&(g>130)&(b>90)&(b<215)&(r-b>30)&(r-g<70)
    ys,xs=np.nonzero(tan); p=pca(ys+y0,xs)
    if p:
        m,v,w=p
        if v[0]<0: v=-v
        rec['board_cx']=round(m[0]/W,4); rec['board_cy']=round(m[1]/H,4)
        rec['board_angle_deg']=round(float(np.degrees(np.arctan2(v[1],v[0]))),2)  # + : sağ uç aşağı
        rec['board_elong']=round(float(np.sqrt(w[1]/max(w[0],1e-6))),2); rec['board_px']=int(len(xs))
    blu=(B>190)&(G>130)&(G<210)&(R<130)&(B-R>90)
    ys,xs=np.nonzero(blu)
    if len(xs)>200:
        rec['eng_cx']=round(xs.mean()/W,4); rec['eng_cy']=round(ys.mean()/H,4); rec['eng_area']=int(len(xs))
    out.append(rec)
print(json.dumps(out))
