import sys; sys.path.insert(0,'.')
from grid import grid
W={'w_boss':range(210,246,3),'w_scroll':range(237,273,3),'w_fan':range(432,504,6),'w_years':range(504,605,9),'w_sapma':range(711,777,6),'w_lasso':range(777,849,6),'w_jump':range(830,866,3),'w_push':range(1011,1059,4),'w_tilt':range(1104,1170,6),'w_ticket':range(1535,1607,6),'w_end':range(1590,1665,6)}
for k,r in W.items(): grid(list(r),k+'.jpg')
