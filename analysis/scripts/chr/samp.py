import sys
from PIL import Image
import numpy as np
f=sys.argv[1]; x0,y0,x1,y1=map(int,sys.argv[2:6]); lo=int(sys.argv[6]) if len(sys.argv)>6 else 0
im=np.asarray(Image.open(f).convert('RGB')).astype(int)[y0:y1,x0:x1].reshape(-1,3)
L=im.mean(1); sel=im[(L>lo)&(L<245)]
med=np.median(sel,0).astype(int); print(f,(x0,y0,x1,y1),'n',len(sel),'median','#%02x%02x%02x'%tuple(med),med)
