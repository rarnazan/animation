#!/usr/bin/env python3
"""NCC template tracker with scale search (numpy+PIL only).
usage: track.py ref_frame x0,y0,x1,y1(norm) start end [search_px=12] [down=2]
Tracks patch from ref_frame in frames start..end (sequential, each search around previous
position, scale around previous scale). Prints JSON list {frame,x,y,scale,ncc} with x,y = patch
center normalized (0-1, top-left origin) in full frame."""
import sys, json
import numpy as np
from PIL import Image
from numpy.lib.stride_tricks import sliding_window_view as swv
D='/tmp/claude-0/s/029102691507/scratchpad/mot/f/'
ref=int(sys.argv[1]); box=[float(v) for v in sys.argv[2].split(',')]
a,b=int(sys.argv[3]),int(sys.argv[4]); S=int(sys.argv[5]) if len(sys.argv)>5 else 12
dn=int(sys.argv[6]) if len(sys.argv)>6 else 2
def load(f):
    im=Image.open(D+'%05d.jpg'%f).convert('L'); w,h=im.size
    return np.asarray(im.resize((w//dn,h//dn),Image.BILINEAR),dtype=np.float32)
R=load(ref); H,W=R.shape
x0,y0,x1,y1=int(box[0]*W),int(box[1]*H),int(box[2]*W),int(box[3]*H)
T0=Image.fromarray(R[y0:y1,x0:x1]); tw,th=T0.size
cx,cy,sc=(x0+x1)/2,(y0+y1)/2,1.0
frames=list(range(ref,b+1))+list(range(ref-1,a-1,-1)); out={}
state={}
for f in frames:
    if f==ref-1: cx,cy,sc=state[ref]
    I=load(f); best=(-2,)
    for s in np.arange(sc-0.02,sc+0.0201,0.005):
        nw,nh=max(4,int(round(tw*s))),max(4,int(round(th*s)))
        T=np.asarray(T0.resize((nw,nh),Image.BILINEAR),dtype=np.float32)
        T=(T-T.mean()); tn=np.sqrt((T*T).sum())+1e-6
        X0=int(cx-nw/2-S); Y0=int(cy-nh/2-S)
        X0=max(0,X0); Y0=max(0,Y0)
        sub=I[Y0:min(H,Y0+nh+2*S), X0:min(W,X0+nw+2*S)]
        if sub.shape[0]<nh or sub.shape[1]<nw: continue
        V=swv(sub,(nh,nw))
        m=V.mean(axis=(2,3)); num=(V*T).sum(axis=(2,3))
        den=np.sqrt(((V-m[...,None,None])**2).sum(axis=(2,3)))*tn+1e-6
        N=num/den; iy,ix=np.unravel_index(N.argmax(),N.shape)
        if N[iy,ix]>best[0]: best=(N[iy,ix],X0+ix+nw/2,Y0+iy+nh/2,s)
    if len(best)==1: break
    ncc,cx,cy,sc=best; state[f]=(cx,cy,sc)
    out[f]={'frame':f,'x':round(cx/W,4),'y':round(cy/H,4),'scale':round(float(sc),3),'ncc':round(float(ncc),3)}
print(json.dumps([out[k] for k in sorted(out)]))
