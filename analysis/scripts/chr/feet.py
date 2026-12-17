import sys
from PIL import Image
import numpy as np
f=sys.argv[1]; x0,x1,y0,y1=map(int,sys.argv[2:6])
im=np.asarray(Image.open(f).convert('RGB')).astype(int)
K=im.max(-1)<60
sub=K[y0:y1,x0:x1]
rows=np.where(sub.any(1))[0]
# find last row of contiguous run downward from y0
cnt=sub.sum(1)
last=None
for i,c in enumerate(cnt):
    if c>0: last=i
print(f,'band',x0,x1,'lowest black y',y0+last if last is not None else None, 'row counts tail',[(y0+i,int(c)) for i,c in enumerate(cnt) if c>0][-6:])
