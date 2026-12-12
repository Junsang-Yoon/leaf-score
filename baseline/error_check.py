import sys, cv2, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from baseline.overlap_rule import ROOT, Session, load_csv
out = ROOT/"outputs/baseline_overlap/error_check"; out.mkdir(parents=True, exist_ok=True)
vids = [("20261123_home_s08","smooth01_edge_touch_08"),("20261123_home_s09","smooth01_edge_touch_09"),
        ("20261123_home_s09","toothed01_edge_touch_09"),("20261123_home_s09","toothed01_vein_touch_09")]
COL = {1:(0,0,255),2:(0,255,0),3:(255,0,0)}
for sess, stem in vids:
    S = Session(sess); rows = load_csv(ROOT/f"data/processed/features_bg/{sess}__{stem}.csv")
    cand = [i for i,r in enumerate(rows) if r["det"] and r["speed"] <= 0.012]
    i = cand[len(cand)//2]  # 정지 프레임 중 가운데
    cap = cv2.VideoCapture(str(ROOT/f"data/raw/{sess}/{stem}.MOV")); cap.set(cv2.CAP_PROP_POS_FRAMES, i); ok, f = cap.read()
    if f.shape[1] != 1080: f = cv2.resize(f, (1080, int(f.shape[0]*1080/f.shape[1])))
    for c, col in COL.items():
        m = (S.label == c).astype(np.uint8)
        cs,_ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(f, cs, -1, col, 2)
    x, y = int(rows[i]["x"]), int(rows[i]["y"]); s = int(S.length*0.10)
    cv2.rectangle(f, (x-s//2,y-s//2), (x+s//2,y+s//2), (0,255,255), 2); cv2.circle(f, (x,y), 6, (255,0,255), -1)
    cv2.putText(f, f"{stem} f{i} red=edge green=vein blue=blade yellow=box pink=tip", (10,30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,0,0), 2)
    r = 250; crop = f[max(0,y-r):y+r, max(0,x-r):x+r]
    cv2.imwrite(str(out/f"{stem}.jpg"), f); cv2.imwrite(str(out/f"{stem}_crop.jpg"), cv2.resize(crop, None, fx=2, fy=2))
    print(stem, i, x, y)
