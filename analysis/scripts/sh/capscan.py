import subprocess,numpy as np,json,sys
V='/home/user/tersinem-hendislik/input/reference.mp4'
W,H=600,160; X,Y=60,800
cmd=['ffmpeg','-loglevel','error','-i',V,'-vf',f'crop={W}:{H}:{X}:{Y}','-f','rawvideo','-pix_fmt','rgb24','-']
p=subprocess.Popen(cmd,stdout=subprocess.PIPE)
prev=None;out=[]
n=0
while True:
    b=p.stdout.read(W*H*3)
    if len(b)<W*H*3: break
    a=np.frombuffer(b,np.uint8).reshape(H,W,3)
    m=(a.min(axis=2)>225)
    cols=np.where(m.sum(0)>2)[0]; rows=np.where(m.sum(1)>2)[0]
    width=int(cols[-1]-cols[0]) if len(cols) else 0
    height=int(rows[-1]-rows[0]) if len(rows) else 0
    xor=float((m^prev).mean()) if prev is not None else 0
    out.append([n,round(xor,4),width,height,int(m.sum())])
    prev=m;n+=1
json.dump(out,open('capscan.json','w'))
