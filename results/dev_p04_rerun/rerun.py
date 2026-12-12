"""p04 개발 클립 44개만 day1204_main 가중치, min-conf 0.35 로 d=0, 0.01 재실행. 로그·결과는 scratchpad 에만."""
import sys, csv, json
from pathlib import Path
from collections import Counter
PROJ = Path("~/Downloads/leaf-score-acdt 2")
sys.path.insert(0, str(PROJ / "pipeline1204"))
from common import load_manifest, LOCK_PERSONS
import evaluate as E

SP = Path(__file__).resolve().parent
W = "model/fingertip_runs/day1204_main/weights/best.pt"
# choose_d.py 와 같은 필터 + p04
man = [r for r in load_manifest() if r["bucket"] == "train" and r["bg_video"] and r["person"] not in LOCK_PERSONS
       and r["mode"] == "train" and r.get("excluded") != "1" and r["person"] == "p04"]
assert len(man) == 44 and all(r["bucket"] != "lock" and r["mode"] == "train" for r in man)
out = []
for d in (0.01, 0.0):
    E.YOLO_OPTS.update(shift=d, fallback="none", min_conf=0.35)
    for r in man:
        dec, _, _ = E.run_clip(r, "yolo:" + W, d, SP / f"logs_d{d}")
        on = [x for x in dec if x != "X"]; c = Counter(on).most_common()
        top, _ = E.summarize(dec, r["want"])
        tie = [k for k, v in c if c and v == c[0][1]] if len(c) > 1 and c[0][1] == c[1][1] else []
        out.append(dict(d=d, clip=r["clip"], want=r["want"], action=r["action"], top=top, ok=int(top == r["want"]),
                        counts=json.dumps(dict(c)), tie="|".join(sorted(tie))))
        print(out[-1], flush=True)
with open(SP / "yolo_p04_clips.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
for d in (0.01, 0.0):
    q = [x for x in out if x["d"] == d]; print("d", d, sum(x["ok"] for x in q), "/", len(q), "ties", [x["clip"] for x in q if x["tie"]])
