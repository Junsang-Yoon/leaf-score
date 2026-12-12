"""[6d] --min-conf (YOLO 확신도 문턱) 고르기: **학습 검증 데이터(p04 val 잎 ROI 크롭)로만**. lock·조명·newleaf 는 쓰지 않는다.
val 크롭(양성 = 손톱 라벨 있음, 음성 = 없음)에 YOLO 를 낮은 conf(0.01)로 돌려 두고, 문턱 격자마다 박스 단위 정밀도·재현율·F1 (IoU ≥ 0.5 로 정답 박스와 짝짓기)을 계산한다.
선택: F1 이 가장 높은 문턱 (동점이면 높은 문턱). 결과: model/fingertip_runs/<이름>/min_conf.txt (leafscore_rt.py --tip yolo 의 --min-conf 기본값이 이 파일을 읽음), outputs/<NAME>/choose_conf.md
사용: envs/yolo/bin/python pipeline1204/choose_conf.py [가중치 best.pt] [config yaml]   (기본: model/fingertip_runs/<NAME>_main/weights/best.pt, data/processed/<NAME>/config_main.yaml)"""
import sys
import numpy as np, yaml
from common import *
from fingertip.common import load_cfg, data_dir

W = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "model/fingertip_runs" / f"{NAME}_main/weights/best.pt"
cfg = load_cfg(sys.argv[2] if len(sys.argv) > 2 else OUT / "config_main.yaml"); D = data_dir(cfg)
assert not cfg.get("all_test") and "lock" not in cfg["name"], "lock(시험) 데이터셋으로 문턱을 고르지 않는다"
from ultralytics import YOLO, settings
settings.update({"sync": False})
imgs = sorted((D / "roi_dataset/images/val").glob("*.jpg")); assert imgs, "val ROI 크롭이 없음 (run.sh train 이 만든다)"
model = YOLO(str(W), task="detect"); imgsz = cfg["train"]["imgsz"]


def iou(a, b):
    ax0, ay0, ax1, ay1 = a[0] - a[2] / 2, a[1] - a[3] / 2, a[0] + a[2] / 2, a[1] + a[3] / 2; bx0, by0, bx1, by1 = b[0] - b[2] / 2, b[1] - b[3] / 2, b[0] + b[2] / 2, b[1] + b[3] / 2
    iw, ih = max(0, min(ax1, bx1) - max(ax0, bx0)), max(0, min(ay1, by1) - max(ay0, by0)); i = iw * ih
    return i / (a[2] * a[3] + b[2] * b[3] - i) if i > 0 else 0.0


preds = []
for p in imgs:
    r = model.predict(str(p), imgsz=imgsz, conf=0.01, device="cpu", verbose=False)[0]; h, w = r.orig_shape
    boxes = [(float(c), (xy[0] / w, xy[1] / h, xy[2] / w, xy[3] / h)) for c, xy in zip(r.boxes.conf.tolist(), r.boxes.xywh.tolist())]
    lab = (D / "roi_dataset/labels/val" / (p.stem + ".txt")).read_text().split(); gt = tuple(float(v) for v in lab[1:5]) if len(lab) >= 5 else None
    preds.append((boxes, gt))
npos = sum(g is not None for _, g in preds); grid = [round(x, 2) for x in np.arange(0.05, 0.96, 0.05)]; rows = []
for t in grid:
    tp = fp = fn = 0; gated_pos = 0
    for boxes, gt in preds:
        kept = sorted([b for b in boxes if b[0] >= t], key=lambda b: -b[0]); matched = False
        for c, bx in kept:
            if gt is not None and not matched and iou(bx, gt) >= 0.5: tp += 1; matched = True
            else: fp += 1
        if gt is not None and not matched: fn += 1
        if gt is not None and not kept: gated_pos += 1
    pr = tp / (tp + fp) if tp + fp else float("nan"); rc = tp / (tp + fn) if tp + fn else float("nan"); f1 = 2 * pr * rc / (pr + rc) if tp else 0.0
    rows.append((t, tp, fp, fn, pr, rc, f1, gated_pos))
best = max(rows, key=lambda r: (round(r[6], 6), r[0]))
run = W.parent.parent
if best[6] > 0: (run / "min_conf.txt").write_text(f"{best[0]}\n")
else: print("[경고] 어떤 문턱에서도 F1 이 0 → min_conf.txt 를 만들지 않음 (학습이 안 된 모델)")
RES.mkdir(parents=True, exist_ok=True)
L = ["# --min-conf 선택 (학습 val 크롭만)", "", f"- 가중치 {rel(W)}, val 크롭 {len(imgs)}장 (손톱 라벨 있음 {npos}, 없음 {len(imgs) - npos}), imgsz {imgsz}, IoU ≥ 0.5 로 짝짓기", f"- **선택 = {best[0]}** (F1 {best[6]:.3f}, 정밀도 {best[4]:.3f}, 재현율 {best[5]:.3f}; 동점이면 높은 문턱) → `{rel(run / 'min_conf.txt')}`", "",
     "| 문턱 | TP | FP | FN | 정밀도 | 재현율 | F1 | 손톱 있는 크롭 중 박스가 문턱 아래라 gated 되는 수 |", "|---|---|---|---|---|---|---|---|"] + [f"| {t} | {tp} | {fp} | {fn} | {pr:.3f} | {rc:.3f} | {f1:.3f} | {g} |" for t, tp, fp, fn, pr, rc, f1, g in rows]
L += ["", "val 이 p04 한 명이라 거칠다. 한 번 정한 문턱은 lock·조명 결과를 보고 바꾸지 않는다."]
(RES / "choose_conf.md").write_text("\n".join(L) + "\n"); print("\n".join(L[:6]))
