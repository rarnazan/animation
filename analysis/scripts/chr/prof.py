import sys
from PIL import Image
import numpy as np
f=sys.argv[1]; axis=sys.argv[2]; c=int(sys.argv[3]); a,b=int(sys.argv[4]),int(sys.argv[5])
im=np.asarray(Image.open(f).convert('RGB')).astype(int)
line=im[a:b,c] if axis=='v' else im[c,a:b]
def cls(p):
    r,g,bb=p; mx=max(p);mn=min(p);L=.299*r+.587*g+.114*bb
    if mx<70: return 'K'
    if L>215 and mx-mn<45: return 'W'
    if bb>150 and bb-r>60: return 'B'
    if bb>110 and r>80 and g<100 and bb-g>50: return 'P'
    return '.'
prev=None;start=a
for i,p in enumerate(line):
    k=cls(p)
    if k!=prev:
        if prev is not None: print(f"{prev}:{start}-{a+i-1}({a+i-start})",end='  ')
        prev=k;start=a+i
print(f"{prev}:{start}-{b-1}")
