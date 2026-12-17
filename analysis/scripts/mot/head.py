#!/usr/bin/env python3
"""Beyaz kafa (yüz) merkezi: R,G,B>215 pikseller, verilen dikdörtgen içinde (normalize x0,y0,x1,y1).
usage head.py start end x0,y0,x1,y1 -> JSON [{frame,head_x,head_y,head_px,head_w,head_h}]"""
import sys,json,numpy as np
from PIL import Image
D='/tmp/claude-0/s/029102691507/scratchpad/mot/f/'
a,b=int(sys.argv[1]),int(sys.argv[2]); bx=[float(v) for v in sys.argv[3].split(',')]
out=[]
for f in range(a,b+1):
    im=np.asarray(Image.open(D+'%05d.jpg'%f).convert('RGB')).astype(int); H,W,_=im.shape
    x0,y0,x1,y1=int(bx[0]*W),int(bx[1]*H),int(bx[2]*W),int(bx[3]*H)
    s=im[y0:y1,x0:x1]; m=(s.min(axis=2)>215)
    # en büyük satır/sütun yoğunluğu ile kaba blob: maske piksellerinin medyan merkezli kırpması
    ys,xs=np.nonzero(m)
    if len(xs)<100: out.append({'frame':f}); continue
    mx,my=np.median(xs),np.median(ys)
    k=(abs(xs-mx)<0.12*W)&(abs(ys-my)<0.08*H); xs,ys=xs[k],ys[k]
    out.append({'frame':f,'head_x':round((xs.mean()+x0)/W,4),'head_y':round((ys.mean()+y0)/H,4),'head_px':int(len(xs)),
      'head_w':round((np.percentile(xs,98)-np.percentile(xs,2))/W,4),'head_h':round((np.percentile(ys,98)-np.percentile(ys,2))/H,4)})
print(json.dumps(out))
