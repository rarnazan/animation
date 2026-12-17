"""Referans | render yan yana montaj. usage: montage.py out.png f1 f2 ... (kare no)"""
import sys, subprocess, numpy as np
from PIL import Image, ImageDraw
R='/home/user/tersinem-hendislik/'
out=sys.argv[1]; frames=[int(x) for x in sys.argv[2:]]
def grab(v,f):
    p=subprocess.run(['ffmpeg','-loglevel','error','-i',R+v,'-vf',f'select=eq(n\\,{f}),scale=270:480','-frames:v','1','-f','image2pipe','-vcodec','png','-'],capture_output=True).stdout
    import io; return Image.open(io.BytesIO(p)).convert('RGB')
rows=[]
for i in range(0,len(frames),3):
    row=Image.new('RGB',(270*2*3+20,480),(30,30,30))
    for j,f in enumerate(frames[i:i+3]):
        a=grab('input/reference.mp4',f); b=grab('output/render_silent.mp4',f)
        row.paste(a,(j*(540+10),0)); row.paste(b,(j*(540+10)+270,0))
        d=ImageDraw.Draw(row); d.text((j*550+4,4),f'REF f{f}',fill=(255,255,0)); d.text((j*550+274,4),f'OUT f{f}',fill=(0,255,255))
    rows.append(row)
M=Image.new('RGB',(rows[0].width,sum(r.height for r in rows)))
y=0
for r in rows: M.paste(r,(0,y)); y+=r.height
M.save(out)
