import csv, sys, json
import numpy as np
from collections import Counter
from pathlib import Path
P = Path("~/Downloads/leaf-score-acdt 2")
sys.path.insert(0, str(P / "realtime")); sys.path.insert(0, str(P))
import leafscore_rt as rt
from scipy import ndimage

CASES = [("p04", f"p04_leafA_train_{c}", P / "rerun_p04_1211/logs_d0.01", P / f"outputs/day1204/choose_d_logs/v2__p04_leafA_train_{c}.csv")
         for c in ["L_edge_touch_1", "L_edge_touch_2", "L_edge_touch_3", "R_edge_touch_2", "R_edge_touch_5", "R_edge_touch_6"]]
CASES += [("lock", f"p02_leafA_lock_{c}", P / "outputs/day1204/eval_final/logs", P / f"outputs/day1204/eval_final/logs/v2__p02_leafA_lock_{c}.csv")
          for c in ["L_edge_touch_3", "L_edge_touch_4", "L_edge_touch_5", "R_edge_touch_4"]]
maps = {}
def getmap(person, mode):
    k = f"{person}_leafA_{mode}"
    if k not in maps:
        pre = P / "data/processed/day1204/maps" / k / "pi_empty01"
        m = rt.RegionMap(str(pre)); info = json.load(open(f"{pre}__regions.json"))["leaves"]
        lid = {s: v["leaf_id"] for s, v in info.items()}
        dist = {s: ndimage.distance_transform_edt(m.leafmap != lid[s]) for s in lid}   # 그 잎 밖 픽셀에서 잎까지 거리
        maps[k] = (m, lid, dist)
    return maps[k]
def loc(m, lid, dist, side, x, y):
    x, y = int(x), int(y); h, w = m.label.shape
    if not (0 <= x < w and 0 <= y < h): return "frame_out", None, 0.0
    lf = m.leafmap[y, x]; lab = int(m.label[y, x])
    r = m.ratios(x, y, rt.BASELINE["k"]); mr = max(r[(side, p)] for p in ("edge", "vein", "blade"))
    if lf == lid[side] and lab in rt.REG: where = "in:" + rt.REG[lab]
    elif lf == lid[side]: where = "in:unlabeled"
    else: where = "out"
    return where, float(dist[side][y, x]), mr
out = {}
for st, clip, ydir, v2p in CASES:
    person, _, mode = clip.split("_")[:3]; side = clip.split("_")[3]
    m, lid, dist = getmap(person, mode)
    tag = "s_day1204_main_weights_best.pt" if st == "p04" else "s_day1204_full_weights_best.pt"
    rows = list(csv.DictReader(open(ydir / f"{tag}__{clip}.csv")))
    src = Counter(r["tip_src"] for r in rows)
    confs = [float(r["model_conf"]) for r in rows if r["model_conf"] != ""]
    gconf = [float(r["model_conf"]) for r in rows if r["tip_src"] == "gated" and r["model_conf"] != ""]
    locs = Counter(); dists = []; mrs = []; regs = Counter(r["region"] for r in rows if r["tip_src"] == "yolo")
    for r in rows:
        if r["tip_src"] == "yolo" and r["tip_x"] != "":
            wh, dd, mr = loc(m, lid, dist, side, float(r["tip_x"]), float(r["tip_y"])); locs[wh] += 1; mrs.append(mr)
            if wh == "out": dists.append(dd)
    tipside = Counter(r["tip_x"] != "" and (rt.ROI["L"][0] <= float(r["tip_x"]) < rt.ROI["L"][2]) and "L" or (r["tip_x"] != "" and "R") or "-" for r in rows)
    v2 = list(csv.DictReader(open(v2p))); v2loc = Counter()
    for r in v2:
        if r["tip_x"] != "": v2loc[loc(m, lid, dist, side, float(r["tip_x"]), float(r["tip_y"]))[0]] += 1
    v2dec = Counter(r["decision"] for r in v2)
    res = dict(set=st, clip=clip, frames=len(rows), hand_bg=sum(1 for r in v2 if r["hand_found"] == "1"),
               src=dict(src), conf_max=max(confs) if confs else None, gated_conf_max=max(gconf) if gconf else None,
               yolo_loc=dict(locs), out_dist_med=float(np.median(dists)) if dists else None, maxr_ge_theta=sum(x >= 0.3 for x in mrs), maxr_med=float(np.median(mrs)) if mrs else None,
               yolo_region_col=dict(regs), yolo_dec=dict(Counter(r["decision"] for r in rows)), tip_roi_side=dict(tipside),
               v2_loc=dict(v2loc), v2_dec=dict(v2dec))
    print(json.dumps(res, ensure_ascii=False))
