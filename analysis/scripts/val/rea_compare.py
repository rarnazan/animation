"""Denge tahtası eğimi (MEC-REA-001, kare 1036-1103): render pikselinden tahta PCA açısı vs referans (DNA s17/s18_board.json, board.py yöntemi)."""
import json, subprocess, numpy as np
R='/home/user/tersinem-hendislik/'; SP='/tmp/claude-0/s/029102691507/scratchpad/val/'
W,H=720,1280; a,b=1030,1110
p=subprocess.run(['ffmpeg','-loglevel','error','-i',R+'output/render_silent.mp4','-vf',f'select=between(n\\,{a}\\,{b})','-vsync','0','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True)
fr=np.frombuffer(p.stdout,np.uint8).reshape(-1,H,W,3).astype(int)
out={}
for i,f in enumerate(range(a,b+1)):
    m=(np.abs(fr[i]-np.array([236,164,68])).max(-1)<22); m[:int(0.55*H)]=False; m[int(0.855*H):]=False
    ys,xs=np.nonzero(m)
    if len(xs)<800: continue
    X=np.stack([xs,ys],1).astype(float); mu=X.mean(0); w,V=np.linalg.eigh(np.cov((X-mu).T)); v=V[:,1]
    if v[0]<0: v=-v
    out[f]=round(float(np.degrees(np.arctan2(v[1],v[0]))),2)
ref={}
for fn in ('s17_board','s18_board'):
    for x in json.load(open(R+f'analysis/scripts/mot/data/{fn}.json')):
        if 'board_angle_deg' in x: ref[x['frame']]=x['board_angle_deg']
def pk(d,lo,hi):
    ks=[k for k in d if lo<=k<=hi]; k=max(ks,key=lambda k:d[k]); return k,d[k]
res={'ref_peak':pk(ref,1036,1103),'out_peak':pk(out,1036,1103)}
# ortak kareler: RMSE ve gecikme taraması (1040-1103)
common=[f for f in range(1042,1104) if f in ref and f in out]
for L in range(-8,9):
    pass
best=None
for L in range(-10,11):
    ps=[(ref[f],out[f+L]) for f in common if f+L in out]
    if len(ps)>40:
        e=np.sqrt(np.mean([(x-y)**2 for x,y in ps]));
        if best is None or e<best[0]: best=(float(e),L)
res['rmse_deg_lag0']=round(float(np.sqrt(np.mean([(ref[f]-out[f])**2 for f in common]))),2)
res['best_lag_out_minus_ref_frames']=best[1]; res['rmse_at_best_lag']=round(best[0],2)
res['ref_series']={f:ref[f] for f in common[::4]}; res['out_series']={f:out[f] for f in common[::4]}
res['ref_first_rise_frame_gt5deg']=next((f for f in sorted(ref) if f>=1040 and ref[f]>5),None); res['out_first_rise_frame_gt5deg']=next((f for f in sorted(out) if f>=1030 and out[f]>5),None)
res['ref_end_angle_1103']=ref.get(1103); res['out_end_angle_1103']=out.get(1103)
print(json.dumps(res,indent=1)); json.dump(res,open(SP+'rea_compare.json','w'),indent=1)

# --- patron gövde eğimi (karşı eğilme, 9 kare gecikme): board.py'deki mor maske PCA (body_tilt_deg) ---
tilt={}
for i,f in enumerate(range(a,b+1)):
    im=fr[i]; R_,G_,B_=im[...,0],im[...,1],im[...,2]
    pur=(R_>100)&(R_<200)&(G_<90)&(B_>170)
    ys,xs=np.nonzero(pur)
    if len(xs)<2000: continue
    X=np.stack([xs,ys],1).astype(float); mu=X.mean(0); w_,V_=np.linalg.eigh(np.cov((X-mu).T)); v=V_[:,1]
    if v[1]<0: v=-v
    tilt[f]=round(float(np.degrees(np.arctan2(-v[0],v[1]))),2)
rt={}
for fn in ('s17_board','s18_board'):
    for x in json.load(open(R+f'analysis/scripts/mot/data/{fn}.json')):
        if 'body_tilt_deg' in x: rt[x['frame']]=x['body_tilt_deg']
cm=[f for f in range(1047,1104) if f in rt and f in tilt]
ra=np.array([rt[f] for f in cm]); oa=np.array([tilt[f] for f in cm])
lean={'n':len(cm),'ref_range_deg':[round(float(ra.min()),2),round(float(ra.max()),2)],'out_range_deg':[round(float(oa.min()),2),round(float(oa.max()),2)],
      'ref_std':round(float(ra.std()),2),'out_std':round(float(oa.std()),2),'corr_detrended':round(float(np.corrcoef(ra,oa)[0,1]),3) if oa.std()>0 and ra.std()>0 else None,
      'ref_min_frame':cm[int(ra.argmin())],'out_min_frame':cm[int(oa.argmin())],'ref_max_frame':cm[int(ra.argmax())],'out_max_frame':cm[int(oa.argmax())]}
print('lean',json.dumps(lean)); res['body_tilt']=lean; json.dump(res,open(SP+'rea_compare.json','w'),indent=1)
