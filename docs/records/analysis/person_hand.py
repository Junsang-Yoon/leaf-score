import sys, runpy, numpy as np, pandas as pd
from pathlib import Path
from sklearn.metrics import roc_auc_score, f1_score
root = Path(sys.argv[1])
import glob, json
rows=[]
for fp in sorted(glob.glob(str(root/"data/processed/features_bg/*.csv"))):
    sf, clip = Path(fp).stem.split("__"); sid=sf.split("_")[-1]
    reg=json.load(open(root/f"data/processed/regions/{sf}__regions.json"))
    Lm=np.mean([v["length_px"] for v in reg["leaves"].values()])
    leaf,region,action,take=clip.split("_")
    df=pd.read_csv(fp)
    if "x" not in df: continue
    df=df[(df.detected==1)&(df.dwell_frames>=3)].copy()
    df["w"]=df.width_tip45/Lm*100; df["session"]=sid; df["clip"]=clip; df["action"]=action; df["pos"]=leaf+"_"+region
    rows.append(df)
D=pd.concat(rows)
P={"s01":("제안서·음성 담당(11/21)","R"),"s02":("분석 담당","R"),"s03":("분석 담당","L"),"s04":("디자인 담당","R"),"s05":("디자인 담당","L"),
   "s06":("제안서·음성 담당","R"),"s07":("제안서·음성 담당","L"),"s08":("PM","R"),"s09":("PM","L")}
D["person"]=D.session.map(lambda s:P[s][0]); D["hand"]=D.session.map(lambda s:P[s][1])
D["Lpx"]=0
out=[]
for s,g in D.groupby("session"):
    th=g[g.action.isin(["touch","hover"])]
    c=th.groupby(["clip","action","pos"]).w.median().reset_index()
    auc=roc_auc_score((c.action=="touch").astype(int), c.w)
    t=c[c.action=="touch"].w.median(); h=c[c.action=="hover"].w.median()
    out.append([s,*P[s],round(g.w.median(),2),round(t-h,2),round(auc,2)])
print(pd.DataFrame(out,columns=["sess","person","hand","level(median)","touch-hover","clip AUC"]).to_string(index=False))
# leave-one-person-out, session-median calibration, threshold baseline vs logreg
from sklearn.linear_model import LogisticRegression
S=D[D.action.isin(["touch","hover"])].copy(); S["y"]=(S.action=="touch").astype(int)
for f in ["width_tip45","width_30","width_60"]:
    pass
allmed=D.groupby("session").w.median(); S["wc"]=S.w-S.session.map(allmed)
S["p2"]=S.person.replace({"제안서·음성 담당(11/21)":"제안서·음성 담당"})
res=[]
for p in S.p2.unique():
    tr,te=S[S.p2!=p],S[S.p2==p]
    best=(-1,0)
    for t in np.unique(np.round(tr.wc,2)):
        sc=f1_score(tr.y,(tr.wc>=t).astype(int),average="macro")
        if sc>best[0]: best=(sc,t)
    fb=f1_score(te.y,(te.wc>=best[1]).astype(int),average="macro")
    fr=f1_score(te.y,(te.w>=np.median(tr.w)).astype(int),average="macro")
    res.append([p,round(fr,3),round(fb,3)])
print(pd.DataFrame(res,columns=["held-out person","threshold raw","threshold calibrated"]).to_string(index=False))
