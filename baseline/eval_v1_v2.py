import sys, os, csv
from pathlib import Path
import numpy as np
res_rows=[]
for ver in ("", "_v2"):
    os.environ["REGION_VER"]=ver
    sys.argv=[sys.argv[0]]
    g={"__file__": str(Path(__file__).parent/"eval_overlap.py")}
    exec(open(Path(__file__).parent/"eval_overlap.py").read().split("# ---- θ×T 격자")[0], g)
    for name,sub in (("s01-s07",g["DEV"]),("s08-s09",g["TEST"])):
        p=g["scored"](g["evaluate"](sub,0.3,0.1)); pt=[x for x in p if x[0]!="off"]
        row={"지도":"v1" if not ver else "v2","세트":name,"정답률(n=%d)"%len(pt):round(g["acc"](pt),3),"macro-F1(n=%d)"%len(p):round(g["macro_f1"](p),3)}
        for c in ("edge","vein","blade","off"):
            row[c]=f"{sum(y==pr for y,pr,_ in p if y==c)}/{sum(y==c for y,_,_ in p)}"
        res_rows.append(row); print(row)
out=Path(__file__).resolve().parents[1]/"outputs/baseline_overlap/v1_vs_v2.csv"
with open(out,"w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=sorted({k for r in res_rows for k in r},key=lambda k:list(res_rows[0]).index(k) if k in res_rows[0] else 99)); w.writeheader(); w.writerows(res_rows)
