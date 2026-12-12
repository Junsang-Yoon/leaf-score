"""[5b] v3 의 d-이동 비율 다시 고르기 — 개발용 클립(bucket=train, lock 아님)에서만. lock·bright·dark·newleaf 는 쓰지 않는다 (코드가 거부).
같은 판정 경로(leafscore_rt.run)로 --tip-shift 격자를 돌려 클립 정답률(top == 정답)을 표로 만든다. 가장 높은 정답률 중 가장 작은 값을 추천 (12/3 분석과 같은 타이브레이크).
추천값은 사람이 보고 정한다. 한 번 정하면 lock 시험 전에 고정하고, lock 결과를 보고 바꾸지 않는다.
사용: .venv/bin/python pipeline1204/choose_d.py [--grid 0 0.01 0.02 0.03 0.04 0.05 0.06]"""
import argparse
import numpy as np
from common import *
from evaluate import run_clip, summarize, boot, lab, fmt, YOLO_OPTS


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--grid", nargs="+", type=float, default=[0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06])
    ap.add_argument("--yolo", default=None, help="v3 대신 YOLO 박스 중심의 d-이동을 고른다: 가중치 경로. 이때는 학습에 쓰지 않은 사람(--persons)의 클립만 써야 한다")
    ap.add_argument("--persons", nargs="*", default=None, help="이 사람의 클립만 (예: 검증 사람 p04)")
    ap.add_argument("--append", default=None, metavar="절 제목", help="결과를 새 파일로 덮지 않고 기존 md 끝에 이 제목의 절로 덧붙인다")
    ap.add_argument("--reason", default="", help="--append 절에 적을 이유")
    a = ap.parse_args()
    man = [r for r in load_manifest() if r["bucket"] == "train" and r["bg_video"] and r["person"] not in LOCK_PERSONS and r["mode"] == "train" and r.get("excluded") != "1" and (not a.persons or r["person"] in a.persons)]
    if a.yolo and not a.persons: sys.exit("--yolo 는 학습에 쓰지 않은 사람만 --persons 로 지정해서 쓸 것 (학습 사람 클립으로 고르면 YOLO 가 외운 위치로 평가됨)")
    assert all(r["bucket"] != "lock" for r in man)
    if not man: sys.exit("개발용(train) 클립이 없음")
    res = {}
    for f in a.grid:
        for r in man:
            if a.yolo:
                YOLO_OPTS["shift"] = f; dec, _, _ = run_clip(r, "yolo:" + a.yolo, f, RES / "choose_d_logs")
            else:
                dec, _, _ = run_clip(r, "v3" if f > 0 else "v2", f, RES / "choose_d_logs")
            top, _ = summarize(dec, r["want"]); res[(f, r["clip"])] = int(top == r["want"])
    cl = sorted({r["clip"] for r in man}); acc = {f: np.mean([res[(f, c)] for c in cl]) for f in a.grid}; best = max(acc.values()); pick = min(f for f in a.grid if acc[f] == best)
    ci = {f: boot([res[(f, c)] for c in cl]) for f in a.grid}; fbest = pick
    pick_overlap = min(f for f in a.grid if ci[f][2] >= ci[fbest][1])      # 최고값(fbest)의 95% 구간과 구간이 겹치는 d 중 가장 작은 값
    NOTE = "※ 파이프라인 시험용, 성능 아님\n\n" if "rehearsal" in NAME else ""
    head = f"## {a.append}" if a.append else f"# {'YOLO 박스 중심' if a.yolo else 'v3'} d-이동 비율 선택 (개발용 train 클립만, lock 미사용)"
    L = [head, ""] + ([f"- 이유: {a.reason}"] if a.reason else []) + [NOTE + f"- 클립 {len(cl)}개, 사람 {sorted({r['person'] for r in man})}, 격자 {a.grid}", "", "| d 비율 | 클립 정답률 [95% 구간] |", "|---|---|"]
    L += [f"| {f} | {fmt(ci[f])} |" for f in a.grid]
    L += ["", f"- 규칙 A (최고 정답률 중 가장 작은 값, 이전 실행과 같은 코드 규칙): **{pick}**", f"- 규칙 B (최고값 {fbest} 의 95% 구간 [{ci[fbest][1]:.3f}, {ci[fbest][2]:.3f}] 과 구간이 겹치는 d 중 가장 작은 값): **{pick_overlap}**"]
    RES.mkdir(parents=True, exist_ok=True); outp = RES / ("choose_d_yolo.md" if a.yolo else "choose_d.md")
    if a.append and outp.exists(): outp.write_text(outp.read_text().rstrip() + "\n\n" + "\n".join(L) + "\n")
    else: outp.write_text("\n".join(L) + "\n")
    with open(RES / ("choose_d_yolo_clips.csv" if a.yolo else "choose_d_clips.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["d", "clip", "ok"]); [w.writerow([f, c, res[(f, c)]]) for f in a.grid for c in cl]
    print("\n".join(L))


if __name__ == "__main__":
    main()
