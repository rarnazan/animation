import sys
from PIL import Image, ImageDraw
import numpy as np
f=sys.argv[1]; cx,cy=int(sys.argv[2]),int(sys.argv[3]); thr=int(sys.argv[4]) if len(sys.argv)>4 else 80
im=np.asarray(Image.open(f).convert('RGB')).astype(int)
K=im.max(-1)<thr
m=Image.fromarray(np.where(K,0,255).astype(np.uint8)).copy()
ImageDraw.floodfill(m,(cx,cy),128)
reg=np.asarray(m)==128
ys,xs=np.where(reg)
print(f, 'seed',cx,cy,'inner x',xs.min(),xs.max(),'y',ys.min(),ys.max(),'w',xs.max()-xs.min()+1,'h',ys.max()-ys.min()+1,'area',reg.sum())
# per-row widths at quartiles
for fr in (0.25,0.5,0.75):
    yy=int(ys.min()+fr*(ys.max()-ys.min())); row=np.where(reg[yy])[0]; print('  y',yy,'x',row.min(),row.max(),'w',row.max()-row.min()+1)
