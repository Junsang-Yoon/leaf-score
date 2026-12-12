"""평가 고정 뒤 추가한 분석: clip_results.csv 를 읽기만 해서 YOLO vs v2, YOLO vs v3 를 같은 클립끼리 짝지어 비교한다 (정확 McNemar).

- 세트: lock(잠금), 조명(bright+dark 합계), bright, dark
- 셀: 둘 다 맞음 / YOLO만 맞음(b) / 상대만 맞음(c) / 둘 다 틀림
- p값: X ~ Bin(b + c, 0.5). 양측 = min(1, 2 × P(X ≤ min(b, c))), 단측(YOLO 가 낫다) = P(X ≥ b)
- Holm 보정: lock·조명(합계)의 단측 p 4개에만 적용
표준 라이브러리만 쓴다. 사용: python3 results/eval_final/mcnemar.py  →  results/eval_final/mcnemar.md
"""
import csv
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
SETS = [("lock", ("lock",)), ("조명 (bright+dark)", ("bright", "dark")), ("bright", ("bright",)), ("dark", ("dark",))]


def binom_le(k, n):
    return sum(comb(n, i) for i in range(0, k + 1)) / 2 ** n if n else 1.0


def binom_ge(k, n):
    return sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n if n else 1.0


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i]); m = len(ps); adj = [0.0] * m; run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * ps[i])); adj[i] = run
    return adj


def main():
    rows = list(csv.DictReader(open(HERE / "clip_results.csv", encoding="utf-8")))
    ok = {(r["method"], r["clip"]): int(r["ok"]) for r in rows}
    setof = {r["clip"]: r["set"] for r in rows}
    res = []
    for name, ss in SETS:
        clips = sorted(c for c, s in setof.items() if s in ss)
        for other in ("v2", "v3"):
            both = sum(ok[("yolo", c)] and ok[(other, c)] for c in clips)
            b = sum(ok[("yolo", c)] and not ok[(other, c)] for c in clips)
            c_ = sum(not ok[("yolo", c)] and ok[(other, c)] for c in clips)
            neither = len(clips) - both - b - c_
            two = min(1.0, 2 * binom_le(min(b, c_), b + c_)); one = binom_ge(b, b + c_)
            res.append(dict(set=name, other=other, n=len(clips), both=both, b=b, c=c_, neither=neither, two=two, one=one, holm=None))
    main4 = [i for i, r in enumerate(res) if r["set"] in ("lock", "조명 (bright+dark)")]
    for i, a in zip(main4, holm([res[i]["one"] for i in main4])):
        res[i]["holm"] = a
    f = lambda p: f"{p:.2g}" if p < 0.001 else f"{p:.4f}"
    L = ["# McNemar 정확검정: YOLO vs v2 / v3", "", "**평가 고정 뒤 추가한 분석, clip_results.csv 읽기만.** 최종 평가 값은 다시 계산하지 않았다.", "",
         "- b = YOLO만 맞음, c = 상대만 맞음. X ~ Bin(b + c, 0.5).",
         "- 양측 p = min(1, 2 × P(X ≤ min(b, c))). 단측 p(YOLO 가 낫다) = P(X ≥ b).",
         "- Holm 보정은 lock·조명(합계)의 단측 p 4개에만 적용했다. bright·dark 따로는 참고용이다.", "",
         "| 세트 | 비교 | 클립 | 둘 다 맞음 | YOLO만 맞음 (b) | 상대만 맞음 (c) | 둘 다 틀림 | 양측 p | 단측 p | 단측 Holm |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        L.append(f"| {r['set']} | YOLO vs {r['other']} | {r['n']} | {r['both']} | {r['b']} | {r['c']} | {r['neither']} | {f(r['two'])} | {f(r['one'])} | {'–' if r['holm'] is None else f(r['holm'])} |")
    (HERE / "mcnemar.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
