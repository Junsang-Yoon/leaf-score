"""[6b] 검증(val, p04) 곡선에서 epoch 고르기: 학습 결과 results.csv 에서 val mAP50-95 가 가장 높은 epoch (동점이면 앞선 epoch). 결과를 <실행 폴더>/chosen_epochs.txt 와 outputs/<NAME>/choose_epochs.md 에 기록.
이 값을 '최종 재학습(p03+p04 전체)'의 epoch 로 쓴다 (run.sh trainfull). lock·조명은 쓰지 않는다 (학습용 데이터셋의 val 만).
사용: .venv/bin/python pipeline1204/choose_epochs.py [model/fingertip_runs/day1204_main]"""
import sys
from common import *

run = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "model/fingertip_runs" / f"{NAME}_main"
rows = list(csv.DictReader(open(run / "results.csv")))
key = next(k for k in rows[0] if k.strip().startswith("metrics/mAP50-95"))
vals = [(int(float(r["epoch"])), float(r[key])) for r in rows]; best = max(vals, key=lambda t: (t[1], -t[0]))
(run / "chosen_epochs.txt").write_text(f"{best[0]}\n")
RES.mkdir(parents=True, exist_ok=True)
L = ["# val(p04) 곡선에서 고른 epoch", "", f"- 실행 폴더 {rel(run)}, 전체 epoch {len(vals)}, 지표 `{key.strip()}`", f"- **선택 epoch = {best[0]}** (val mAP50-95 = {best[1]:.4f}, 동점이면 앞선 epoch)", "", "| epoch | val mAP50-95 |", "|---|---|"] + [f"| {e} | {v:.4f} |" for e, v in vals[:: max(1, len(vals) // 25)]]
L += ["", "val 사람이 p04 한 명이라 곡선이 거칠다. 이 epoch 은 최종 재학습(p03+p04)에 그대로 쓰고, 재학습 뒤 lock·조명 결과를 보고 바꾸지 않는다."]
(RES / "choose_epochs.md").write_text("\n".join(L) + "\n"); print("\n".join(L[:6]))
