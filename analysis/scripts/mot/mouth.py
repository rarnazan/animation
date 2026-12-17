#!/usr/bin/env python3
"""Konuşma idle/lip-sync ölçümü: beyaz yüz blobu (min(RGB)>215) merkezi/boyutu ve yüz alt bölgesindeki koyu piksel oranı (ağız açıklığı vekili).
usage mouth.py start end x0,y0,x1,y1 -> JSON [{frame, head_x, head_y, head_w, head_h, mouth_dark}]"""
import sys,json,numpy as np
from PIL import Image
D='/tmp/claude-0/s/029102691507/scratchpad/mot/f/'
a,b=int(sys.argv[1]),int(sys.argv[2]); bx=[float(v) for v in sys.argv[3].split(',')]
out=[]
for f in range(a,b+1):
    im=np.asarray(Image.open(D+'%05d.jpg'%f).convert('RGB')).astype(int); H,W,_=im.shape
    x0,y0,x1,y1=int(bx[0]*W),int(bx[1]*H),int(bx[2]*W),int(bx[3]*H)
    s=im[y0:y1,x0:x1]; m=s.min(axis=2)>215
    ys,xs=np.nonzero(m)
    if len(xs)<200: out.append({'frame':f}); continue
    mx,my=np.median(xs),np.median(ys); k=(abs(xs-mx)<0.15*W)&(abs(ys-my)<0.09*H); xs,ys=xs[k],ys[k]
    l,r=np.percentile(xs,2),np.percentile(xs,98); t,bt=np.percentile(ys,2),np.percentile(ys,98)
    cx,cy,w,h=(l+r)/2,(t+bt)/2,r-l,bt-t
    # ağız bölgesi: yüz alt-orta
    X0,X1=int(cx-0.22*w),int(cx+0.22*w); Y0,Y1=int(cy+0.12*h),int(cy+0.45*h)
    reg=s[Y0:Y1,X0:X1]; dark=(reg.min(axis=2)<110).mean() if reg.size else None
    out.append({'frame':f,'head_x':round((cx+x0)/W,4),'head_y':round((cy+y0)/H,4),'head_w':round(w/W,4),'head_h':round(h/H,4),'mouth_dark':round(float(dark),4)})
print(json.dumps(out))
