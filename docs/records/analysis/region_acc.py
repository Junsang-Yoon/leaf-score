import sys, glob, pandas as pd
from pathlib import Path
rows=[]
for fp in sorted(glob.glob(sys.argv[1]+"/*.csv")):
    sf,clip=Path(fp).stem.split("__"); s=sf.split("_")[-1]
    leaf,reg,act,_=clip.split("_")
    if act not in ("touch","hover"): continue
    d=pd.read_csv(fp)
    if "region" not in d: continue
    d=d[(d.detected==1)&(d.dwell_frames>=3)]
    if d.empty: rows.append([s,leaf,reg,act,"(no frames)","",0]); continue
    pr=(d.leaf+"/"+d.region).value_counts().idxmax()
    rows.append([s,leaf,reg,act,pr,pr==f"{leaf}/{reg}" or (reg=="off" and pr.endswith("off")),len(d)])
R=pd.DataFrame(rows,columns=["s","leaf","reg","act","pred","ok","n"])
R=R[R.pred!="(no frames)"]
print("overall",round(R.ok.mean(),3),len(R))
print(R.groupby("reg").ok.agg(["mean","count"]).round(2))
print(R.groupby("act").ok.agg(["mean","count"]).round(2))
print(R.groupby("s").ok.mean().round(2).to_dict())
print(R[~R.ok.astype(bool)].groupby(["reg","pred"]).size().sort_values(ascending=False).head(12))
