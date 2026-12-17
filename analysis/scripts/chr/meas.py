import sys
from PIL import Image
import numpy as np
f=sys.argv[1]; x0,y0,x1,y1=map(int,sys.argv[2:6]); mode=sys.argv[6]
im=np.asarray(Image.open(f).convert('RGB')).astype(int)[y0:y1,x0:x1]
r,g,b=im[...,0],im[...,1],im[...,2]
L=0.299*r+0.587*g+0.114*b
mx=im.max(-1);mn=im.min(-1)
if mode=='white': m=(L>215)&(mx-mn<40)
elif mode=='black': m=(mx<60)
elif mode=='blue': m=(b>150)&(b-r>60)
elif mode=='purple': m=(b>120)&(r>90)&(g<90)&(b-g>60)
step=int(sys.argv[7]) if len(sys.argv)>7 else 10
for yy in range(0,y1-y0,step):
    xs=np.where(m[yy])[0]
    if len(xs): 
        # runs
        runs=[];s=xs[0];p=xs[0]
        for x in xs[1:]:
            if x!=p+1: runs.append((s+x0,p+x0));s=x
            p=x
        runs.append((s+x0,p+x0))
        print(yy+y0,len(xs),[r for r in runs if r[1]-r[0]>=2][:8])
