#!/usr/bin/env python3
"""세션 로그 요약: 실시간 루프 CSV + UNO CSV.

사용:
    python3 tools/session_summary.py results/demo_1209 results/live/run60 results/live/failsafe

폴더 안의 <이름>_arduino.csv(UNO 로그)와 <이름>.csv(실시간 루프 로그)를 짝지어 요약을 Markdown으로 출력한다.
- 실시간 CSV 열: docs/loop_log_columns.md
- UNO 줄 형식(LOG, LOG2, CAM): arduino/LeafScore_UNO_v5_6_guides 의 printLog()
- 원본 파일은 읽기만 한다. 표준 라이브러리만 쓴다.

주의:
- 시간(초)은 Pi가 줄을 받은 시각(pi_ts_s)과 UNO millis 두 가지다. 가이드 재생 길이는 UNO millis로 잰다.
- UNO 로그는 약 100 ms 간격 표본이라, 그보다 짧은 상태 변화는 놓칠 수 있다.
- "가이드"는 힌트·인트로·아웃트로를 모두 뜻한다(LOG2의 hintPlaying 플래그). 종류는 로그에 없다.
"""
import csv
import math
import statistics as st
import sys
from collections import Counter
from pathlib import Path


def pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return float("nan")
    k = (len(xs) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def rt_summary(path):
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8")))
    if not rows:
        return {}
    ts = [float(r["ts_s"]) for r in rows]
    proc = [float(r["proc_ms"] or 0) for r in rows]
    dur = ts[-1]
    order = sorted(range(len(rows)), key=lambda i: -proc[i])
    i1, i2 = order[0], (order[1] if len(order) > 1 else order[0])
    first_conf = next((i for i, r in enumerate(rows) if r.get("model_conf", "") != ""), None)
    hand = [i for i, r in enumerate(rows) if r["hand_found"] in ("1", "True", "true")]
    hproc = [proc[i] for i in hand]
    sent = [r for r in rows if r["sent"] == "1"]
    ser = Counter(r["serial_ok"] for r in rows)
    either = [r for r in rows if r["model_part"] not in ("X", "") or r["baseline_part"] not in ("X", "")]
    agree = sum(1 for r in either if r["model_part"] == r["baseline_part"])
    wins = Counter(int(t) for t in ts)
    low25 = sum(1 for s in range(int(dur)) if wins.get(s, 0) < 25)
    over100 = sum(1 for i, v in enumerate(proc) if v > 100 and i != i1)
    return {
        "프레임 / 기록 시간 / 평균 fps": f"{len(rows):,} / {dur:,.1f} s / {len(rows) / dur:.2f}" if dur else f"{len(rows):,}",
        "처리 시간 중앙값 / p95 / p99 (ms)": f"{st.median(proc):.1f} / {pct(proc, 0.95):.1f} / {pct(proc, 0.99):.1f}",
        "가장 긴 처리 (ms, 시각, 프레임)": f"{proc[i1]:,.1f} ms, {ts[i1]:.2f} s, frame {rows[i1]['frame']}",
        "그 프레임 = 확신도가 처음 기록된 프레임?": "예" if first_conf == i1 else f"아니요 (처음 기록 frame {rows[first_conf]['frame'] if first_conf is not None else '-'})",
        "두 번째로 긴 처리 (ms)": f"{proc[i2]:.1f}",
        "가장 긴 1회를 뺀 100 ms 초과 프레임": over100,
        "손 있는 프레임 / 처리 중앙값 / p95 (ms)": f"{len(hand):,} / {st.median(hproc):.1f} / {pct(hproc, 0.95):.1f}" if hproc else "0",
        "확신도 미달(gated) 프레임": sum(1 for r in rows if r["gated"] == "1"),
        "판정 변경 전송": len(sent),
        "전송 라벨": dict(Counter(r["sent_label"] for r in sent).most_common()),
        "시리얼 쓰기 성공 / 실패 행": f"{ser.get('1', 0):,} / {ser.get('0', 0)}",
        "25 fps 미만 1초 구간": f"{low25} / {int(dur)}",
        "모델·섀도 일치 (둘 중 하나라도 부위)": f"{agree:,}/{len(either):,} = {agree / len(either):.3f}" if either else "-",
    }


def uno_pairs(path):
    pairs, bad, last = [], 0, None
    for row in csv.reader(open(path, newline="", encoding="utf-8")):
        if len(row) < 2 or row[0] == "pi_ts_s":
            continue
        f = row[1].split(",")
        if f[0] == "LOG":
            last = (float(row[0]), f) if len(f) >= 10 else None
            bad += 0 if len(f) >= 10 else 1
        elif f[0] == "LOG2":
            if len(f) >= 9 and last is not None and abs(int(f[1]) - int(last[1][1])) <= 3:
                pairs.append((last[0], int(f[1]), last[1], f))
            else:
                bad += 1
            last = None
    return pairs, bad


def uno_summary(path):
    P, bad = uno_pairs(path)
    if not P:
        return {"LOG/LOG2 짝": 0, "짝 없는 줄": bad}
    resets = [round(b[0], 1) for a, b in zip(P, P[1:]) if b[1] < a[1]]
    starts, fallback = Counter(), 0
    no_touch, no_touch_prev = 0, 0
    onsets, onsets_guide, both = [0, 0], 0, 0
    rec_starts = 0
    runs, cur = [], None
    prev_cs, prev_t, prev_rec = [0, 0], [0, 0], 0
    for ts, ms, f, g in P:
        t = [int(f[4]), int(f[5])]
        cs = [int(g[2]), int(g[3])]
        guide, rec = g[4] == "1", g[5] == "1"
        both += t[0] == 1 and t[1] == 1
        for s in (0, 1):
            if t[s] == 1 and prev_t[s] != 1:
                onsets[s] += 1
                onsets_guide += guide
            if cs[s] and not prev_cs[s]:
                starts[cs[s]] += 1
                fallback += cs[s] in (1, 2)
                if t[s] != 1:
                    no_touch += 1
                    no_touch_prev += prev_t[s] == 1
        rec_starts += rec and not prev_rec
        if guide and cur is None:
            cur = [ms, ms]
        elif guide:
            cur[1] = ms
        elif cur is not None:
            runs.append((cur[1] - cur[0]) / 1000)
            cur = None
        prev_cs, prev_t, prev_rec = cs, t, rec
    if cur is not None:
        runs.append((cur[1] - cur[0]) / 1000)
    total = sum(starts.values())
    return {
        "LOG/LOG2 짝 / 짝 없는 줄": f"{len(P):,} / {bad}",
        "재시작(millis 되감김) 시각 (s)":(f"{resets} — 시작 직후 것은 포트를 열 때의 정상 리셋" if resets else "없음"),
        "터치 시작 왼쪽 / 오른쪽": f"{onsets[0]} / {onsets[1]}",
        "두 잎 동시 터치 표본": both,
        "소리 시작 (기본음)": f"{total} ({fallback}, {fallback / total:.0%})" if total else "0",
        "소리 코드별 시작": dict(sorted(starts.items())),
        "터치 없이 시작 (바로 앞 표본엔 터치)": f"{no_touch} ({no_touch_prev})",
        "가이드 재생 횟수 / 길이 (s)": f"{len(runs)} / {sorted(round(r, 1) for r in runs)}",
        "가이드 재생 중 터치 시작 (무음)": onsets_guide,
        "녹음 시작": rec_starts,
    }


def main(dirs):
    for d in map(Path, dirs):
        for ar in sorted(d.glob("*_arduino.csv")):
            name = ar.name[: -len("_arduino.csv")]
            rt = ar.with_name(name + ".csv")
            print(f"\n## {d.name} / {name}\n\n| 항목 | 값 |\n|---|---|")
            if rt.exists():
                for k, v in rt_summary(rt).items():
                    print(f"| {k} | {v} |")
            for k, v in uno_summary(ar).items():
                print(f"| UNO {k} | {v} |")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
