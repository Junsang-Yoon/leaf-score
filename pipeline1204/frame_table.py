"""[점검] 전체 클립의 프레임 수 표 + 140프레임 미만 클립 목록 (녹화가 잘렸는지 확인용). 결과: outputs/day1204/frame_counts.md / .csv
시각표(clips_index) 구간 길이 대비 영상 길이도 같이 낸다 (영상이 구간보다 짧으면 잘렸을 가능성).
사용: .venv/bin/python pipeline1204/frame_table.py [--min 140]"""
import argparse, statistics
from collections import Counter
from common import *

ap = argparse.ArgumentParser(); ap.add_argument("--min", type=int, default=140); a = ap.parse_args()
rows = load_manifest(); out = []
for r in rows:
    n = int(r["frames"]); fps = float(r["fps"]); dur = n / fps
    win = (float(r["end_epoch"]) - float(r["start_epoch"])) if r["end_epoch"] and r["start_epoch"] else float("nan")
    out.append(dict(clip=r["clip"], person=r["person"], mode=r["mode"], action=r["action"], side=r["side"], region=r["region"], frames=n, video_s=round(dur, 2), window_s=round(win, 2), window_minus_video_s=round(win - dur, 2)))
RES.mkdir(parents=True, exist_ok=True)
with open(RES / "frame_counts.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
short = [o for o in out if o["frames"] < a.min]; fr = [o["frames"] for o in out]
L = [f"# 클립 프레임 수 (전체 {len(out)}개, 30fps)", "", f"- 프레임 수 최소 {min(fr)} / 중앙 {int(statistics.median(fr))} / 최대 {max(fr)}", f"- **{a.min}프레임 미만: {len(short)}개**", ""]
L += ["| 사람 | 모드 | 클립 수 | 프레임 수 최소 | 중앙 | 최대 | 140 미만 |", "|---|---|---|---|---|---|---|"]
for (p, m), n in sorted(Counter((o["person"], o["mode"]) for o in out).items()):
    f = [o["frames"] for o in out if o["person"] == p and o["mode"] == m]
    L.append(f"| {p} | {m} | {n} | {min(f)} | {int(statistics.median(f))} | {max(f)} | {sum(x < a.min for x in f)} |")
L += ["", f"## {a.min}프레임 미만 클립", "", "| 클립 | 프레임 | 영상(초) | 시각표 구간(초) | 구간−영상(초) |", "|---|---|---|---|---|"] + [f"| {o['clip']} | {o['frames']} | {o['video_s']} | {o['window_s']} | {o['window_minus_video_s']} |" for o in short]
L += ["", "## 전체 목록", "", "| 클립 | 프레임 | 영상(초) | 시각표 구간(초) | 구간−영상(초) |", "|---|---|---|---|---|"] + [f"| {o['clip']} | {o['frames']} | {o['video_s']} | {o['window_s']} | {o['window_minus_video_s']} |" for o in out]
(RES / "frame_counts.md").write_text("\n".join(L) + "\n"); print("\n".join(L[:30]))
