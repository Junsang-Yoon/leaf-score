"""[6e] 재학습 비교표: 이전(401장) vs 새(600장) [+ 최종 재학습 p03+p04]. 지표는 각 실행의 results.csv 에서 best.pt 가 저장된 epoch
(ultralytics fitness = 0.1·mAP50 + 0.9·mAP50-95 최대) 의 val(p04 ROI 크롭) 값. choose-epochs 가 고른 epoch(val mAP50-95 최대)도 같이 적는다.
결과: outputs/<NAME>/retrain_compare.md"""
import re
from common import *


def best_row(run):
    rows = list(csv.DictReader(open(run / "results.csv"))); k = {n.strip(): n for n in rows[0]}
    g = lambda r, n: float(r[k[n]]); fit = lambda r: 0.1 * g(r, "metrics/mAP50(B)") + 0.9 * g(r, "metrics/mAP50-95(B)")
    b = max(rows, key=fit); return int(g(b, "epoch")), {n: g(b, n) for n in ("metrics/precision(B)", "metrics/recall(B)", "metrics/mAP50(B)", "metrics/mAP50-95(B)")}, len(rows)


def roi_counts(log):
    t = Path(log).read_text(errors="ignore") if Path(log).exists() else ""; m = re.search(r"ROI 크롭 데이터셋 \S+: train 양성 (\d+) \+ 음성 (\d+), val 양성 (\d+) \+ 음성 (\d+)", t)
    u = re.search(r"사람이 확인한 이미지만 사용: (\d+)장", t); return (tuple(map(int, m.groups())) if m else None), (int(u.group(1)) if u else None)


def rd(p, default="–"):
    return Path(p).read_text().split()[0] if Path(p).exists() else default


runs = [("이전 (TRAIN 2벌, 401장)", ROOT / "outputs/day1204/train_run_1205/prev401/model_run", ROOT / "outputs/day1204/train_run_1205/02_train.log"),
        ("새 (TRAIN 3벌, 600장)", ROOT / "model/fingertip_runs" / f"{NAME}_main", ROOT / "outputs/day1204/train_run_1205b/01_train.log"),
        ("최종 재학습 (p03+p04 전체)", ROOT / "model/fingertip_runs" / f"{NAME}_full", ROOT / "outputs/day1204/train_run_1205b/05_trainfull.log")]
L = ["# 재학습 비교: 이전(401장) vs 새(600장)", "", "지표는 val = p04 ROI 크롭 (ultralytics val, best.pt epoch). 최종 재학습 행은 p04 가 학습에도 들어가 **독립 평가가 아님**(참고).", "",
     "| 실행 | 라벨 이미지(확인됨) | 학습 크롭 (양성+음성) | val 크롭 (양성+음성) | 전체 epoch | best.pt epoch | choose-epochs | 정밀도 | 재현율 | mAP50 | mAP50-95 | min-conf |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for name, run, log in runs:
    if not (run / "results.csv").exists(): L.append(f"| {name} | (결과 없음) |" + " |" * 11); continue
    ep, m, n = best_row(run); c, u = roi_counts(log)
    tr = f"{c[0]}+{c[1]}" if c else "–"; va = f"{c[2]}+{c[3]}" if c else "–"
    L.append(f"| {name} | {u if u else '–'} | {tr} | {va} | {n} | {ep} | {rd(run / 'chosen_epochs.txt')} | {m['metrics/precision(B)']:.3f} | {m['metrics/recall(B)']:.3f} | {m['metrics/mAP50(B)']:.3f} | {m['metrics/mAP50-95(B)']:.3f} | {rd(run / 'min_conf.txt')} |")
L += ["", "- 최종 재학습의 epoch 은 '새' 실행의 choose-epochs 값을 그대로 쓴다 (p04 val 로 고름). min-conf 도 '새' 실행에서 고른 값을 복사."]
RES.mkdir(parents=True, exist_ok=True); (RES / "retrain_compare.md").write_text("\n".join(L) + "\n"); print("\n".join(L))
