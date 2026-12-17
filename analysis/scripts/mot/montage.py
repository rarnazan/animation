#!/usr/bin/env python3
"""montage.py out.jpg start end step [crop x0,y0,x1,y1 normalized] [cols] [w]"""
import sys
from PIL import Image, ImageDraw
D='/tmp/claude-0/s/029102691507/scratchpad/mot/f/'
out,a,b,s=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4])
crop=[float(v) for v in sys.argv[5].split(',')] if len(sys.argv)>5 and sys.argv[5]!='-' else [0,0,1,1]
cols=int(sys.argv[6]) if len(sys.argv)>6 else 6
W=int(sys.argv[7]) if len(sys.argv)>7 else 200
fr=list(range(a,b+1,s)); ims=[]
for f in fr:
    im=Image.open(D+'%05d.jpg'%f); w,h=im.size
    im=im.crop((int(crop[0]*w),int(crop[1]*h),int(crop[2]*w),int(crop[3]*h)))
    im=im.resize((W,int(W*im.size[1]/im.size[0])))
    ImageDraw.Draw(im).text((3,3),str(f),fill=(255,0,0)); ims.append(im)
rows=(len(ims)+cols-1)//cols; H=ims[0].size[1]
M=Image.new('RGB',(cols*W,rows*H),'white')
for i,im in enumerate(ims): M.paste(im,((i%cols)*W,(i//cols)*H))
M.save(out,quality=85)
