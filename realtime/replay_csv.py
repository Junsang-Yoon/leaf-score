"""실시간 로그 CSV 를 새 유지 규칙으로 재생해 판정 변화 횟수를 비교한다 (영상 없이 로그만 사용).
사용: .venv/bin/python realtime/replay_csv.py outputs/realtime/pi_second.csv

재구성: 손끝 좌표(tip_x, tip_y) 연속 프레임 거리 <= vmax 이면 속도OK, region 열이 위치 라벨(속도 무관).
부위별 겹침 값은 로그에 없으므로 라벨 = 겹침 1.0 으로 둔다 (StreamRule 은 라벨만 쓰므로 결과 동일).
검증: 옛 규칙(hold=False)로 재생한 판정이 로그의 decision 열과 프레임마다 같은지 먼저 확인한다."""
import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from realtime.leafscore_rt import BASELINE, RegionMap, StreamRule, decision_str  # noqa: E402

LAB = {"E": "edge", "V": "vein", "B": "blade"}


def load(path):
    return list(csv.DictReader(open(path)))


def replay(rows, vmax, fps, hold):
    r = StreamRule(fps, hold=hold); out = []; prev = None
    for row in rows:
        if row["hand_found"] == "1":
            x, y = float(row["tip_x"]), float(row["tip_y"])
            ok = prev is not None and math.hypot(x - prev[0], y - prev[1]) <= vmax
            prev = (x, y)
            reg = row["region"]
            ratios = {} if reg == "-" else {(reg[0], LAB[reg[1]]): 1.0}
        else:
            prev = None; ok = False; ratios = None
        out.append(decision_str(r.update(ratios, ok)))
    return out


def stats(dec, fps):
    ch = [(i, dec[i]) for i in range(1, len(dec)) if dec[i] != dec[i - 1]]
    # 깜빡임: 같은 판정 → X → 같은 판정 이 1초 이내
    flick = 0; i = 0
    runs = []   # (판정, 시작, 끝)
    s = 0
    for i in range(1, len(dec) + 1):
        if i == len(dec) or dec[i] != dec[s]:
            runs.append((dec[s], s, i)); s = i
    for a, b, c in zip(runs, runs[1:], runs[2:]):
        if b[0] == "X" and a[0] != "X" and a[0] == c[0] and (c[1] - a[2]) / fps <= 1.0:
            flick += 1
    return len(ch), flick, sum(1 for d in dec if d != "X")


def main(path):
    rows = load(path)
    fps = 30.0
    vmax = BASELINE["vmax_frac"] * RegionMap(str(ROOT / "data/processed/regions_pi/pi_empty01")).length
    logged = [r["decision"] for r in rows]
    old = replay(rows, vmax, fps, hold=False); new = replay(rows, vmax, fps, hold=True)
    mism = sum(a != b for a, b in zip(old, logged))
    print(f"파일 {path} | 프레임 {len(rows)} | vmax {vmax:.2f}px/프레임")
    print(f"검증: 옛 규칙 재생 vs 로그 decision 불일치 프레임 {mism}/{len(rows)}")
    for name, d in (("로그(옛 규칙 실제)", logged), ("옛 규칙 재생", old), ("새 규칙 재생", new)):
        n, fl, on = stats(d, fps)
        print(f"{name:14s} 판정 변화 {n:3d}회 | 같은 판정→X→같은 판정 (1초 이내) {fl:3d}회 | X 아닌 프레임 {on}")
    diff = sum(a != b for a, b in zip(old, new))
    print(f"옛/새 규칙 판정이 다른 프레임 {diff}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "outputs/realtime/pi_second.csv"))
