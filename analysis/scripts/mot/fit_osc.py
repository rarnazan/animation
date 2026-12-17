#!/usr/bin/env python3
"""fit_osc.py samples.json key -> damped sinusoid fit  v=c+A*exp(-lam*t) (lam<0 = büyüyen genlik)*cos(2pi(t-t0)/P) (numpy grid+lstsq)"""
import json,sys,numpy as np
d=json.load(open(sys.argv[1])); k=sys.argv[2]
t=np.array([s['frame'] for s in d],float); v=np.array([s[k] for s in d],float)
best=None
for P in np.arange(20,240,0.5):
  for lam in np.concatenate([-np.geomspace(1e-4,0.05,30),[0],np.geomspace(1e-4,0.05,40)]):
    e=np.exp(-lam*(t-t[0])); w=2*np.pi/P
    M=np.stack([np.ones_like(t),e*np.cos(w*t),e*np.sin(w*t)],1)
    c,res,*_=np.linalg.lstsq(M,v,rcond=None); r=np.sqrt(((M@c-v)**2).mean())
    if best is None or r<best[0]: best=(r,P,lam,c)
r,P,lam,c=best; A=float(np.hypot(c[1],c[2])); ph=np.arctan2(c[2],c[1])
t0=(ph/(2*np.pi/P))  # cos(w(t - t0)) peak at t0 (mod P)
t0=t0%P
while t0<t[0]: t0+=P
ss=((v-v.mean())**2).mean()
print(json.dumps({'n':len(t),'frames':[int(t[0]),int(t[-1])],'period_frames':float(P),'period_s':round(P/30,3),
 'amplitude_at_start':round(A*np.exp(-lam*0),4),'offset':round(float(c[0]),4),'decay_per_frame':float(lam),
 'zeta_est':round(float(lam/(2*np.pi/P)),4),'first_peak_frame':round(float(t0)-0 ,1),
 'rmse':round(float(r),5),'r2':round(float(1-r*r/ss),4)},indent=1))
