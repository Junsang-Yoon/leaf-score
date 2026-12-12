"""[7] 최종 평가 — 설정을 고정(freeze)한 뒤 **딱 한 번** 실행. 이미 결과 폴더가 있으면 실행을 거부한다 (다시 고르지 않기 위함).
입력: outputs/<NAME>/FROZEN_eval_config.json (v3 d, YOLO 가중치·min-conf·tip-shift 등, freeze_eval_config.py 가 만든다)
방법: v2 (기존 규칙) / v3 (--tip-shift d) / yolo (--tip yolo, trainfull 모델) — 모두 realtime/leafscore_rt.run 같은 판정 경로, 고정값(θ=0.3, T=0.1, k=10%, 억제 3종, 지도 규칙) 그대로.
세트: lock (p01·p02, 일반 조명, lock 모드) / bright / dark (조명 세트, 따로). exclude_clips.csv 표시 클립은 뺀다.
정답:
  (1) 부위 정답 (클립 단위) = 파일명의 동작 (사람이 실제로 한 행동, CLAUDE.md 정답 규칙). touch → 그 잎·부위, hover·pass → X.
      클립 판정 = 클립에서 X 가 아닌 판정 중 프레임 수가 가장 많은 것 (없으면 X).
  (2) 손끝 위치 정답 (프레임 단위) = merge-lock 결과 = 라벨러 2명(labelerA·labelerB)이 초안 없이 그린 손톱 박스 (data/processed/fingertip/<NAME>_lock/labels_all).
      라벨된 프레임에서 각 방법의 손끝이 사람 손톱 박스 안에 있는지, 박스 중심까지 거리, 손 없는 프레임의 오검출.
지표: 부위 정답률(전체, 좌우·부위별), 혼동표(정답 × 판정, 특히 E→B·V→B), 95% 구간(클립 단위 부트스트랩 2000회, seed 0), 방법 간 짝지은 차이.
결과: outputs/<NAME>/eval_final/ (report.md, clip_results.csv, tip_frames.csv, logs/)"""
import json, sys
from collections import Counter
import numpy as np
from common import *
import evaluate as E

B = 2000; SETS = ("lock", "bright", "dark"); CLASSES = ["LE", "LV", "LB", "RE", "RV", "RB", "X"]


def set_of(r):
    if r["mode"] in ("bright", "dark"): return r["mode"]
    return "lock" if r["bucket"] == "lock" else None


def boot_mean(v, seed=0):
    v = np.asarray(v, float)
    if not len(v): return (float("nan"),) * 3
    rng = np.random.default_rng(seed); m = v[rng.integers(0, len(v), (B, len(v)))].mean(1)
    return v.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5)


def boot_diff(a, b, seed=0):
    a, b = np.asarray(a, float), np.asarray(b, float); rng = np.random.default_rng(seed); i = rng.integers(0, len(a), (B, len(a)))
    d = a[i].mean(1) - b[i].mean(1); return (a - b).mean(), np.percentile(d, 2.5), np.percentile(d, 97.5)


f3 = lambda t: "–" if np.isnan(t[0]) else f"{t[0]:.3f} [{t[1]:.3f}, {t[2]:.3f}]"


def main():
    FZ = json.load(open(RES / "FROZEN_eval_config.json")); OUTD = RES / "eval_final"
    if OUTD.exists(): sys.exit(f"이미 평가 결과가 있음: {OUTD} — 최종 평가는 한 번만 한다 (다시 하려면 사람이 폴더를 직접 옮겨야 함)")
    OUTD.mkdir(parents=True); (OUTD / "FROZEN_eval_config.json").write_text(json.dumps(FZ, ensure_ascii=False, indent=1))
    E.YOLO_OPTS.update(shift=FZ["yolo"]["tip_shift"], fallback=FZ["yolo"]["fallback"], min_conf=FZ["yolo"]["min_conf"])
    methods = {"v2": ("v2", 0.0), "v3": ("v3", FZ["v3_d"]), "yolo": ("yolo:" + FZ["yolo"]["weights"], 0.0)}
    man = [r for r in load_manifest() if set_of(r) in SETS and r["bg_video"] and r.get("excluded") != "1"]
    excluded = [r["clip"] for r in load_manifest() if set_of(r) in SETS and r.get("excluded") == "1"]
    R = {}; LOGS = {}
    for m, (spec, frac) in methods.items():
        for r in man:
            dec, ms, fps = E.run_clip(r, spec, frac, OUTD / "logs"); top, _ = E.summarize(dec, r["want"])
            tag = spec.replace(":", "-").replace("/", "_")[-30:]; LOGS[(m, r["clip"])] = OUTD / "logs" / f"{tag}__{r['clip']}.csv"
            R[(m, r["clip"])] = dict(method=m, set=set_of(r), clip=r["clip"], person=r["person"], want=r["want"], top=top, ok=int(top == r["want"]), proc_ms_med=round(float(np.median(ms)), 2))
            print(R[(m, r["clip"])], flush=True)
    rows = list(R.values())
    with open(OUTD / "clip_results.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    L = ["# 최종 평가 (설정 고정 후 1회 실행)", "", f"- 고정 설정: `{rel(OUTD / 'FROZEN_eval_config.json')}` (v3 d = {FZ['v3_d']}, YOLO = `{FZ['yolo']['weights']}`, min-conf {FZ['yolo']['min_conf']}, YOLO tip-shift {FZ['yolo']['tip_shift']}, 박스 없음 처리 {FZ['yolo']['fallback']}, 게이트 immediate)",
         f"- 판정 경로: realtime/leafscore_rt.run, 고정값 θ=0.3, T=0.1초, k=10%, 억제 3종, 지도 규칙 그대로. 사람별 empty 지도·배경. 제외 클립: {excluded or '없음'}",
         f"- 부위 정답 = 파일명 동작(클립 단위), 손끝 정답 = merge-lock 손톱 박스(프레임 단위). 95% 구간 = 클립 단위 부트스트랩 {B}회.", ""]
    # 1) 부위 정답률
    L += ["## 1. 클립 부위 정답률 (top == 정답)", "", "| 세트 | 클립 | v2 | v3 | yolo |", "|---|---|---|---|---|"]
    for s in SETS + ("bright+dark",):
        ss = ("bright", "dark") if s == "bright+dark" else (s,); cl = sorted({r["clip"] for r in rows if r["set"] in ss})
        L.append(f"| {s} | {len(cl)} | " + " | ".join(f3(boot_mean([R[(m, c)]["ok"] for c in cl])) for m in methods) + " |")
    L += ["", "### touch 클립만 (부위를 맞혔나)", "", "| 세트 | 클립 | v2 | v3 | yolo |", "|---|---|---|---|---|"]
    for s in SETS + ("bright+dark",):
        ss = ("bright", "dark") if s == "bright+dark" else (s,); cl = sorted({r["clip"] for r in rows if r["set"] in ss and r["want"] != "X"})
        L.append(f"| {s} | {len(cl)} | " + " | ".join(f3(boot_mean([R[(m, c)]["ok"] for c in cl])) for m in methods) + " |")
    # 2) 차이
    L += ["", "## 2. 방법 간 차이 (같은 클립, 짝지은 부트스트랩; 구간이 0 을 포함하면 차이가 있다고 말할 수 없음)", "", "| 세트 | 비교 | 차이 [95% 구간] | 0 포함? |", "|---|---|---|---|"]
    for s in SETS + ("bright+dark",):
        ss = ("bright", "dark") if s == "bright+dark" else (s,); cl = sorted({r["clip"] for r in rows if r["set"] in ss})
        for a_, b_ in (("v3", "v2"), ("yolo", "v2"), ("yolo", "v3")):
            t = boot_diff([R[(a_, c)]["ok"] for c in cl], [R[(b_, c)]["ok"] for c in cl]); L.append(f"| {s} | {a_} − {b_} | {f3(t)} | {'예' if t[1] <= 0 <= t[2] else '**아니오**'} |")
    # 3) 좌우·부위별
    L += ["", "## 3. 좌우·부위별 정답률 (클립 수가 적어 구간이 매우 넓음)", ""]
    for s in SETS:
        L += [f"### {s}", "", "| 정답 | 클립 | v2 | v3 | yolo |", "|---|---|---|---|---|"]
        for cname in CLASSES:
            cl = sorted({r["clip"] for r in rows if r["set"] == s and r["want"] == cname})
            if cl: L.append(f"| {cname} | {len(cl)} | " + " | ".join(f"{sum(R[(m, c)]['ok'] for c in cl)}/{len(cl)} ({f3(boot_mean([R[(m, c)]['ok'] for c in cl]))})" for m in methods) + " |")
        L.append("")
    # 4) 혼동표
    L += ["## 4. 혼동표 (행 = 정답, 열 = 클립 판정)", ""]
    shift_rows = []
    for s in SETS:
        for m in methods:
            cm = Counter((R[(m, r["clip"])]["want"], R[(m, r["clip"])]["top"]) for r in man if set_of(r) == s)
            L += [f"### {s} · {m}", "", "| 정답＼판정 | " + " | ".join(CLASSES) + " |", "|---|" + "---|" * len(CLASSES)]
            for t in CLASSES:
                if any(cm[(t, p)] for p in CLASSES): L.append(f"| {t} | " + " | ".join(str(cm[(t, p)]) if cm[(t, p)] else "·" for p in CLASSES) + " |")
            eb = cm[("LE", "LB")] + cm[("RE", "RB")]; vb = cm[("LV", "LB")] + cm[("RV", "RB")]; ne = sum(cm[(t, p)] for t in ("LE", "RE") for p in CLASSES); nv = sum(cm[(t, p)] for t in ("LV", "RV") for p in CLASSES)
            shift_rows.append((s, m, eb, ne, vb, nv)); L += ["", f"E→B {eb}/{ne}, V→B {vb}/{nv}", ""]
    L += ["### E→B·V→B 쏠림 요약", "", "| 세트 | 방법 | E→B (가장자리 클립이 잎면으로) | V→B (잎맥 클립이 잎면으로) |", "|---|---|---|---|"] + [f"| {s} | {m} | {eb}/{ne} | {vb}/{nv} |" for s, m, eb, ne, vb, nv in shift_rows]
    # 5) 손끝 위치 (merge-lock 박스)
    D = ROOT / "data/processed/fingertip" / f"{NAME}_lock"; tipr = []
    for img in sorted((D / "images_all").glob("*.jpg")):
        p = img.stem.split("__"); clip, fr = p[2], int(p[3][1:]); lab = (D / "labels_all" / (img.stem + ".txt"))
        t = lab.read_text().split() if lab.exists() else None
        if t is None: continue
        gt = (float(t[1]) * 1280, float(t[2]) * 720, float(t[3]) * 1280, float(t[4]) * 720) if len(t) >= 5 else None
        for m in methods:
            lp = LOGS.get((m, clip))
            if lp is None: continue
            rr = next((x for x in csv.DictReader(open(lp)) if int(x["frame"]) == fr), None)
            if rr is None: continue
            tip = (float(rr["tip_x"]), float(rr["tip_y"])) if rr["tip_x"] != "" else None
            inside = int(tip is not None and gt is not None and abs(tip[0] - gt[0]) <= gt[2] / 2 and abs(tip[1] - gt[1]) <= gt[3] / 2)
            dist = float(np.hypot(tip[0] - gt[0], tip[1] - gt[1])) if (tip and gt) else ""
            tipr.append(dict(method=m, set=next(set_of(r) for r in man if r["clip"] == clip), clip=clip, frame=fr, gt=int(gt is not None), tip=int(tip is not None), inside=inside, dist=dist))
    if tipr:
        with open(OUTD / "tip_frames.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(tipr[0])); w.writeheader(); w.writerows(tipr)
    else: print("[경고] merge-lock 라벨이 붙은 프레임이 없어 손끝 위치 평가를 건너뜀")
    L += ["", "## 5. 손끝 위치 (정답 = merge-lock 손톱 박스, 라벨된 프레임)", "", "v2 손끝은 손톱 **앞끝**, v3 는 앞끝에서 d 만큼 안쪽, YOLO 는 박스 **중심**이라 '박스 중심까지 거리'는 방법마다 기준점이 달라 v2 에 불리하다 → '손톱 박스 안' 비율을 주 지표로 본다.", "",
          "| 세트 | 방법 | 손톱 있는 프레임 | 손끝 찾음 | 손톱 박스 안 [95% 구간, 클립 부트스트랩] | 박스 중심까지 거리 중앙값 | 손톱 없는 프레임 | 손끝 오검출 |", "|---|---|---|---|---|---|---|---|"]
    for s in SETS:
        for m in methods:
            q = [x for x in tipr if x["set"] == s and x["method"] == m]; g = [x for x in q if x["gt"]]; ng = [x for x in q if not x["gt"]]
            if not q: continue
            byc = {}
            for x in g: byc.setdefault(x["clip"], []).append(x["inside"])
            cl = list(byc); rng = np.random.default_rng(0); bs = []
            for _ in range(B):
                pick = [byc[cl[i]] for i in rng.integers(0, len(cl), len(cl))]; flat = [v for p_ in pick for v in p_]; bs.append(np.mean(flat))
            ins = np.mean([x["inside"] for x in g]) if g else float("nan"); dd = [x["dist"] for x in g if x["dist"] != ""]
            L.append(f"| {s} | {m} | {len(g)} | {np.mean([x['tip'] for x in g]):.3f} | {ins:.3f} [{np.percentile(bs, 2.5):.3f}, {np.percentile(bs, 97.5):.3f}] | {np.median(dd):.1f}px | {len(ng)} | {sum(x['tip'] for x in ng)} |")
    L += ["", "## 6. 처리 시간 (맥북, 클립별 중앙값의 중앙값)", "", "| 방법 | ms/프레임 |", "|---|---|"] + [f"| {m} | {np.median([x['proc_ms_med'] for x in rows if x['method'] == m]):.2f} |" for m in methods]
    (OUTD / "report.md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
