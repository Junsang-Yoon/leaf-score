import sys, csv
from pathlib import Path
import numpy as np
sys.argv=[sys.argv[0]]
exec(open(Path(__file__).parent/"eval_overlap.py").read().split("# ---- θ×T 격자")[0])
TH,TT=0.3,0.1
combos=[("없음",0,0,0),("speed",1,0,0),("entry",0,1,0),("refire",0,0,1),("entry+refire",0,1,1),("speed+entry+refire",1,1,1)]
out=[]
for nm,a,b,c in combos:
    res=evaluate(DEV,TH,TT,k=0.10,speed=bool(a),entry=bool(b),refire=bool(c))
    p=scored(res); n=len(p)
    pas=[r[5] for r in res if r[3]=="pass"]
    hov=[r for r in res if r[3]=="hover" and r[2]!="off"]
    out.append({"조합":nm,"touch macro-F1":round(macro_f1(p),3),"n_touch":n,"pass events/영상":round(float(np.mean(pas)),2),"n_pass":len(pas),
                "hover 이벤트 비율":f"{sum(r[5]>0 for r in hov)}/{len(hov)}"})
with open(OUT/"suppression_combo_s01_s07.csv","w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
for o in out: print(o)
