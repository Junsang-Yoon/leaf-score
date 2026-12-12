import sys, math
from collections import Counter
from pathlib import Path
import numpy as np
sys.argv=[sys.argv[0]]
exec(open(Path(__file__).parent/"eval_overlap.py").read().split("# ---- θ×T 격자")[0])
TH, TT = 0.3, 0.1
import csv
rows=[]
for k in (0.05,0.10,0.15):
    p=scored(evaluate(DEV,TH,TT,k=k)); pt=[x for x in p if x[0]!="off"]
    ev=np.mean([r[5] for r in evaluate(DEV,TH,TT,k=k)])
    rows.append({"k":k,"정답률(n=42)":round(acc(pt),3),"macro-F1(n=56)":round(macro_f1(p),3),"events/영상":round(float(ev),2)})
with open(OUT/"k_compare_s01_s07.csv","w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print(rows)
# s08-s09 오판 진단
for sess,stem,region,action,row in TEST:
    if action!="touch": continue
    ev,labels,dt=run_video(sessions[sess],row,TH,TT)
    pred=main_event_region(ev); pred="off" if pred=="none" else pred
    if pred==region: continue
    det=sum(r["det"] for r in row)/len(row)
    # 정지 프레임(속도 낮음) 에서 손끝 위치의 지도 라벨 분포
    S=sessions[sess]; c=Counter()
    for r in row:
        if r["det"] and r["speed"]<=0.012:
            c[{0:"off",1:"edge",2:"vein",3:"blade"}[int(S.label[min(1919,int(r["y"])),min(1079,int(r["x"]))])]]+=1
    print(stem,"정답",region,"예측",pred,f"검출{det:.0%}","정지프레임 지도라벨",dict(c),"프레임라벨",dict(Counter(labels)))
print("--- 억제 끄고 재판정")
for sess,stem,region,action,row in TEST:
    if action!="touch" or region=="off": continue
    for nm,kw in [("억제없음",dict(speed=False,entry=False,refire=False)),("속도만끔",dict(speed=False))]:
        ev,_,_=run_video(sessions[sess],row,TH,TT,**kw); p=main_event_region(ev)
        if p!=region and nm=="억제없음" or nm=="속도만끔" and p!=region: print(stem,nm,"예측",p)
