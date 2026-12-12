"""Pi 파일럿 클립을 맥북에서 실시간 루프(파일 입력)로 돌려 판정 순서와 처리 시간을 표로 저장."""
import sys, argparse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from realtime.leafscore_rt import run, parse, ROOT
PD = ROOT/"data/pilot/20261201_pi"; OUT = ROOT/"outputs/realtime"
rows = []
for f in sorted(PD.glob("*.mp4")):
    if f.stem == "focus_test": continue
    a = parse(["--source", str(f), "--bg-from", str(PD/"empty_01.mp4"), "--log", str(OUT/f"logs/{f.stem}.csv")])
    r = run(a, quiet=True); fps = r["fps"]
    seq = " → ".join(f"{d}@{n/fps:.1f}s" for n, d in r["changes"]) or "(변화 없음, X 유지)"
    rows.append((f.stem, r["frames"], seq, r["mean_ms"], r["p95_ms"]))
    print(f.stem, r["frames"], seq, f'{r["mean_ms"]:.2f} {r["p95_ms"]:.2f}', flush=True)
with open(OUT/"pi_pilot_clips.md", "w") as fh:
    fh.write("| 클립 | 프레임 | 판정 순서 (판정@시각) | 평균 처리 ms | p95 ms |\n|---|---|---|---|---|\n")
    for c, n, s, m, p in rows: fh.write(f"| {c} | {n} | {s} | {m:.2f} | {p:.2f} |\n")
