"""겹침 규칙 기준선 평가 (T5). 실행: .venv/bin/python baseline/eval_overlap.py"""
import csv, itertools, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from baseline.overlap_rule import ROOT, Session, load_csv, run_video, main_event_region, parse_name

OUT = ROOT / "outputs/baseline_overlap"; OUT.mkdir(parents=True, exist_ok=True)
THETAS, TS = [0.3, 0.5, 0.8], [0.1, 0.3, 0.5]
CLS = ["edge", "vein", "blade", "off"]
files = sorted((ROOT / "data/processed/features_bg").glob("*.csv"))
sessions = {}
data = []  # (sess, leaf, region, action, rows)
for f in files:
    sess, stem = f.stem.split("__")
    if sess not in sessions: sessions[sess] = Session(sess)
    leaf, region, action = parse_name(stem)
    data.append((sess, stem, region, action, load_csv(f)))
sid = lambda s: int(s.split("_s")[-1])
DEV = [d for d in data if sid(d[0]) <= 7]; TEST = [d for d in data if sid(d[0]) >= 8]

def evaluate(subset, theta, T, **kw):
    """touch(+off_touch) 영상: 가장 오래 지속된 이벤트 부위 vs 파일명 부위."""
    res = []
    for sess, stem, region, action, rows in subset:
        ev, _, _ = run_video(sessions[sess], rows, theta, T, **kw)
        res.append((sess, stem, region, action, main_event_region(ev), len(ev)))
    return res

def scored(res):  # 정답 있는 영상: *_touch (off_touch 의 정답은 off = 이벤트 없음)
    return [(r[2], "off" if r[4] == "none" else r[4], r) for r in res if r[3] == "touch"]

def macro_f1(pairs):
    f = []
    for c in CLS:
        tp = sum(1 for y, p, _ in pairs if y == c and p == c); fp = sum(1 for y, p, _ in pairs if y != c and p == c)
        fn = sum(1 for y, p, _ in pairs if y == c and p != c)
        f.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    return float(np.mean(f))

def acc(pairs): return float(np.mean([y == p for y, p, _ in pairs])) if pairs else float("nan")

def boot_ci(pairs, fn, n=1000, seed=0):
    rng = np.random.default_rng(seed); idx = np.arange(len(pairs))
    v = [fn([pairs[i] for i in rng.choice(idx, len(idx))]) for _ in range(n)]
    return float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))

# ---- θ×T 격자 (s01–s07, 마스크, 억제 3종 모두 켬) ----
grid = []
for th, T in itertools.product(THETAS, TS):
    res = evaluate(DEV, th, T); p = scored(res)
    grid.append({"theta": th, "T": T, "acc_touch": round(acc([x for x in p if x[0] != "off"]), 3), "macro_f1": round(macro_f1(p), 3),
                 "events_per_video": round(float(np.mean([r[5] for r in res])), 2)})
with open(OUT / "grid_s01_s07.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(grid[0])); w.writeheader(); w.writerows(grid)
best = max(grid, key=lambda g: (g["macro_f1"], -g["events_per_video"]))
TH, TT = best["theta"], best["T"]
print("선택 θ,T =", TH, TT, best)

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
M = np.array([[next(g["macro_f1"] for g in grid if g["theta"] == th and g["T"] == T) for T in TS] for th in THETAS])
fig, ax = plt.subplots(figsize=(4, 3.2)); im = ax.imshow(M, cmap="viridis", vmin=0, vmax=1)
ax.set_xticks(range(3), TS); ax.set_yticks(range(3), THETAS); ax.set_xlabel("T (s)"); ax.set_ylabel("theta")
for i in range(3):
    for j in range(3): ax.text(j, i, f"{M[i,j]:.2f}", ha="center", va="center", color="w")
ax.set_title("macro-F1 (s01-s07, mask)"); plt.colorbar(im); plt.tight_layout(); plt.savefig(OUT / "heatmap_theta_T.png", dpi=150); plt.close()

# ---- 선택값으로 세션별·부위별 정답률, s08–s09 따로 ----
rows_out = []
for name, subset in [("s01-s07 (선택에 사용)", DEV), ("s08-s09 (이미 본 세션 주의)", TEST)]:
    p = scored(evaluate(subset, TH, TT)); pt = [x for x in p if x[0] != "off"]
    lo, hi = boot_ci(p, macro_f1)
    rows_out.append({"세트": name, "n_touch영상": len(p), "정답률(edge/vein/blade)": round(acc(pt), 3), "macro-F1": round(macro_f1(p), 3), "F1_CI95": f"[{lo:.2f},{hi:.2f}]"})
with open(OUT / "summary_selected.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows_out[0]), delimiter=","); w.writeheader(); w.writerows(rows_out)
per = []
res_all = evaluate(data, TH, TT)
for s in sorted(sessions):
    r = {"session": s}
    for reg in CLS:
        q = [(y, pr) for y, pr, x in scored(res_all) if x[0] == s and y == reg]
        r[reg] = f"{sum(y == p for y, p in q)}/{len(q)}"
    per.append(r)
with open(OUT / "per_session_region.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(per[0])); w.writeheader(); w.writerows(per)
# 혼동행렬 (전체, s01-s07 / s08-s09 따로)
for name, subset in [("dev", DEV), ("test", TEST)]:
    p = scored(evaluate(subset, TH, TT)); M2 = np.zeros((4, 4), int)
    for y, pr, _ in p: M2[CLS.index(y), CLS.index(pr)] += 1
    np.savetxt(OUT / f"confusion_{name}.csv", M2, fmt="%d", delimiter=",", header="rows=true,cols=pred," + ",".join(CLS), comments="")

# ---- 이동 억제 효과 (선택값, 전체 영상 평균 이벤트 수; pass/hover/touch 따로) ----
abl = []
for nm, kw in [("없음", dict(speed=False, entry=False, refire=False)), ("(a) 속도", dict(speed=True, entry=False, refire=False)),
               ("(b) 진입 대기", dict(speed=False, entry=True, refire=False)), ("(c) 재발화 금지", dict(speed=False, entry=False, refire=True)),
               ("(a)+(b)+(c)", dict(speed=True, entry=True, refire=True))]:
    res = evaluate(data, TH, TT, **kw); r = {"억제": nm}
    for a in ["touch", "hover", "near", "pass"]:
        v = [x[5] for x in res if x[3] == a]; r[f"events/영상({a})"] = round(float(np.mean(v)), 2)
    r["touch macro-F1"] = round(macro_f1(scored(res)), 3); abl.append(r)
with open(OUT / "suppression_ablation.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(abl[0])); w.writeheader(); w.writerows(abl)

# ---- 마스크 vs 박스 (같은 θ,T) ----
mb = []
for m in ["mask", "box"]:
    p = scored(evaluate(data, TH, TT, method=m)); pt = [x for x in p if x[0] != "off"]
    mb.append({"method": m, "정답률(edge/vein/blade)": round(acc(pt), 3), "macro-F1": round(macro_f1(p), 3),
               **{c: f"{sum(y==pr for y,pr,_ in p if y==c)}/{sum(y==c for y,_,_ in p)}" for c in CLS}})
with open(OUT / "mask_vs_box.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(mb[0])); w.writeheader(); w.writerows(mb)

# hover/near/pass 에서 이벤트가 나오는 비율 (2D 규칙은 z 를 못 봄)
nz = {}
for a in ["touch", "hover", "near", "pass"]:
    v = [x for x in res_all if x[3] == a and x[2] != "off"]
    nz[a] = f"{sum(x[5] > 0 for x in v)}/{len(v)}"
with open(OUT / "event_rate_by_action.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["action", "이벤트 1개 이상인 영상"]); [w.writerow([k, v]) for k, v in nz.items()]
# 오판 예시 이미지
import cv2
bad = [r for y, pr, r in scored(res_all) if y != pr][:0]
wrong = [(y, pr, r) for y, pr, r in scored(res_all) if y != pr and y != "off"]
rng = np.random.default_rng(0); pick = [wrong[i] for i in rng.choice(len(wrong), min(4, len(wrong)), replace=False)] if wrong else []
colors = {"edge": (0, 0, 255), "vein": (0, 255, 0), "blade": (255, 0, 0), None: (160, 160, 160)}
for y, pr, r in pick:
    sess, stem = r[0], r[1]; S = sessions[sess]
    refp = ROOT / "data/processed/ref" / f"{sess}.jpg"
    cand = sorted((ROOT / "data/processed/ref").glob(f"{sess}__ref_median.jpg"))
    img = cv2.imread(str(cand[0])) if cand else np.zeros((1920, 1080, 3), np.uint8)
    ov = img.copy(); ov[S.label == 1] = (0, 0, 255); ov[S.label == 2] = (0, 255, 0); ov[S.label == 3] = (255, 0, 0)
    img = cv2.addWeighted(img, 0.6, ov, 0.4, 0)
    rows = next(d[4] for d in data if d[0] == sess and d[1] == stem)
    ev, labels, dt = run_video(S, rows, TH, TT)
    side = int(S.length * 0.10)
    for rr, l in zip(rows, labels):
        if rr["det"] and not np.isnan(rr["x"]):
            cv2.rectangle(img, (int(rr["x"]) - side // 2, int(rr["y"]) - side // 2), (int(rr["x"]) + side // 2, int(rr["y"]) + side // 2), colors[l], 2)
    cv2.putText(img, f"{stem}  truth={y} pred={pr}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)
    cv2.imwrite(str(OUT / f"wrong_{stem}.jpg"), cv2.resize(img, (540, 960)))
print("끝", OUT)
