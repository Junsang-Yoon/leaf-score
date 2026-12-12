import sys, glob, json, numpy as np, pandas as pd
from pathlib import Path
from sklearn.metrics import f1_score
root=Path(sys.argv[1]); rows=[]
for fp in sorted(glob.glob(str(root/"data/processed/features_bg/*.csv"))):
    sf,clip=Path(fp).stem.split("__"); sid=sf.split("_")[-1]
    reg=json.load(open(root/f"data/processed/regions/{sf}__regions.json"))
    Lm=np.mean([v["length_px"] for v in reg["leaves"].values()])
    leaf,region,action,take=clip.split("_")
    df=pd.read_csv(fp)
    if "x" not in df: continue
    df=df[(df.detected==1)&(df.dwell_frames>=3)].copy()
    df["w"]=df.width_tip45/Lm*100; df["s"]=sid; df["clip"]=clip; df["a"]=action; df["leaf"]=leaf; df["reg"]=region
    rows.append(df)
D=pd.concat(rows); TH=D[D.a.isin(["touch","hover"])].copy(); TH["y"]=(TH.a=="touch").astype(int)
out=[]
for s,g in TH.groupby("s"):
  for mode in ["hover1","2pt"]:
    # calibration clips: smooth01 blade hover (+ touch for 2pt)
    hc=g[(g.leaf=="smooth01")&(g.reg=="blade")&(g.a=="hover")]
    tc=g[(g.leaf=="smooth01")&(g.reg=="blade")&(g.a=="touch")]
    if hc.empty or tc.empty: continue
    ev=g[~g["clip"].isin(set(hc["clip"])|set(tc["clip"]))]
    h=hc.w.median(); t=tc.w.median()
    thr=(h+t)/2 if mode=="2pt" else None
    if mode=="hover1": continue
    p=(ev.w>=thr).astype(int)
    f=f1_score(ev.y,p,average="macro")
    ca=ev.assign(p=p).groupby("clip").agg(y=("y","first"),p=("p","mean"))
    acc=((ca.p>=.5).astype(int)==ca.y).mean()
    out.append([s,round(t-h,2),round(f,3),round(acc,2),len(ca)])
R=pd.DataFrame(out,columns=["sess","calib touch-hover","macroF1","clip acc","n eval clips"])
print(R.to_string(index=False)); print("mean F1",R.macroF1.mean().round(3),"mean acc",R["clip acc"].mean().round(3))
# near false-touch under 2pt threshold
nr=[]
for s,g in D.groupby("s"):
    hc=g[(g.leaf=="smooth01")&(g.reg=="blade")&(g.a=="hover")].w.median(); tc=g[(g.leaf=="smooth01")&(g.reg=="blade")&(g.a=="touch")].w.median()
    n=g[g.a=="near"]
    if len(n) and not np.isnan(hc) and not np.isnan(tc): nr.append((s,round(float((n.w>=(hc+tc)/2).mean()),2)))
print("near false-touch",nr)
