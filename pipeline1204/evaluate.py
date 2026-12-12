"""[5] 기준선 v2 / v3 / YOLO 를 같은 클립·같은 판정 경로(realtime/leafscore_rt.run, 판정 규칙·고정값 그대로)로 채점하고 비교한다.
방법:  v2 = 기본 (배경차분 손끝) | v3 = v2 + --tip-shift (기본 0.04) | yolo:<가중치.pt> = 학습한 손톱 박스 모델 (박스 중심을 손끝으로)
세트:  lock(p01·p02, 시험) / bright / dark / newleaf  (train 모드 클립은 학습에 쓰므로 채점하지 않음; --sets 로 바꿀 수 있지만 lock 은 학습·선택에 쓰는 코드가 없다)
지도·배경: 사람마다 그 사람의 empty 영상으로 만든 지도(data/processed/day1204/maps/<사람>_<잎>_<모드>)와 같은 empty 를 배경으로 쓴다.
정답: 파일명. touch → 그 잎·부위, hover·pass → 판정 없음(X). 클립 판정(top) = 클립에서 X 가 아닌 판정 중 프레임 수가 가장 많은 것(없으면 X). clip_ok = top == 정답.
신뢰구간: 클립 단위 클러스터 부트스트랩 1000회 (클립을 복원추출해 비율 재계산, seed 0). 차이(v3−v2, yolo−v2)는 같은 재표집으로 짝지어 계산.
전극 비교: arduino_<사람>.csv(pi_epoch_s,line) 의 LOG 줄 touch1/touch2 와 clips_index.csv 의 클립 시각으로 '잎 단위 닿음'을 카메라 판정과 비교 (아래 가정은 확인 필요).
  배선(12/4 확인): touch2(A1) = 왼쪽 잎 L, touch1(A0) = 오른쪽 잎 R (v5 코드 가정과 반대, 촬영 후 수정 예정; --electrode-map 기본값) · 영상 첫 프레임 시각 = t_end − 영상 길이 (rec.sh 카메라 시작 지연으로 추정) · 닿음 = 구간의 {thr:.0%} 이상 (임시값, 결정 필요).
사용: envs/yolo/bin/python pipeline1204/evaluate.py --methods v2 v3 yolo:model/fingertip_runs/day1204_main/weights/best.pt [--sets lock bright dark newleaf]
(yolo 를 쓰지 않으면 .venv/bin/python 도 됨)"""
import argparse, bisect, math
import numpy as np
from common import *
import leafscore_rt as rt

THR = 0.2


def set_of(r):
    if r["mode"] in ("bright", "dark"): return r["mode"]      # p01·p02 가 찍은 조명 세트도 bright/dark
    if r["bucket"] == "lock": return "lock"
    return {"newleaf": "newleaf", "train": "train"}[r["mode"]]


YOLO_OPTS = dict(shift=0.0, fallback="none", min_conf=None)


def run_clip(r, method, frac, logdir):
    """방법별로 leafscore_rt.run 에 같은 인자 경로로 넘긴다 (판정 규칙·고정값은 그대로).
    v2 = 기본 | v3 = --tip-shift frac | yolo:<가중치> = --tip yolo (배경차분으로 손이 있는 잎만 골라 그 잎 ROI 에만 YOLO, 박스 중심 + --tip-shift YOLO_OPTS['shift'])"""
    tag = method.replace(":", "-").replace("/", "_")[-30:]
    log = logdir / f"{tag}__{r['clip']}.csv"; logdir.mkdir(parents=True, exist_ok=True)
    reg = OUT / "maps" / f'{r["person"]}_{r["leaf"]}_{r["mode"]}' / "pi_empty01"
    argv = ["--source", str(ROOT / r["video"]), "--bg-from", str(ROOT / r["bg_video"]), "--regions", str(reg), "--log", str(log), "--stats-every", "0"]
    if method == "v2": argv += ["--tip-shift", "0"]
    elif method == "v3": argv += ["--tip-shift", str(frac)]
    elif method.startswith("yolo:"): argv += ["--tip", "yolo", "--weights", str(ROOT / method.split(":", 1)[1]), "--tip-shift", str(YOLO_OPTS["shift"]), "--yolo-fallback", YOLO_OPTS["fallback"]] + (["--min-conf", str(YOLO_OPTS["min_conf"])] if YOLO_OPTS["min_conf"] is not None else [])   # min_conf 를 안 주면 가중치 옆 min_conf.txt (학습 val 로 정한 값)
    else: raise SystemExit(f"모르는 방법 {method}")
    res = rt.run(rt.parse(argv), quiet=True)
    rows = list(csv.DictReader(open(log))); dec = [x["decision"] for x in rows]
    return dec, [float(x["proc_ms"]) for x in rows], res["fps"]


def summarize(dec, want):
    on = [d for d in dec if d != "X"]
    top = max(set(on), key=on.count) if on else "X"
    return top, len(on) / max(1, len(dec))


def boot(vals, B=1000, seed=0):
    """vals: 클립별 0/1 (클러스터 = 클립). 반환 (평균, lo, hi)"""
    v = np.asarray(vals, float)
    if len(v) == 0: return float("nan"), float("nan"), float("nan")
    rng = np.random.default_rng(seed); m = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(B)]
    return v.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5)


def boot_diff(a, b, B=1000, seed=0):
    a, b = np.asarray(a, float), np.asarray(b, float); rng = np.random.default_rng(seed); d = []
    for _ in range(B):
        i = rng.integers(0, len(a), len(a)); d.append(a[i].mean() - b[i].mean())
    return (a - b).mean(), np.percentile(d, 2.5), np.percentile(d, 97.5)


def lab(m): return "yolo" if m.startswith("yolo:") else m


def fmt(t): return "–" if math.isnan(t[0]) else f"{t[0]:.3f} [{t[1]:.3f}, {t[2]:.3f}]"


ELINFO = {}   # 사람 → 전극 기록 형식·샘플 수·간격 (표에 남김)
_EL = __import__("re").compile(r"A0=(-?\d+)\s+touch=(\d)\s+fault=(\d).*?A1=(-?\d+)\s+touch=(\d)\s+fault=(\d)")


def read_electrode(person, raw):
    """arduino_<사람>.csv (pi_epoch_s,line). 두 형식을 읽는다: (1) 12/4 현장 형식 'A0=1037 touch=0 fault=0 audio_cmd=0  A1=1270 touch=1 fault=0 audio_cmd=1'
    (2) v4/v5 'LOG,millis,v1,v2,touch1,touch2,...'. 센서 오류(fault=1 또는 touch<0)인 샘플은 버린다. touch1=A0, touch2=A1."""
    p = raw / f"arduino_{person}.csv"
    if not p.exists(): return None
    ts, t1, t2 = [], [], []; kinds = {"sketch": 0, "log": 0, "log2": 0}
    for r in csv.DictReader(open(p, encoding="utf-8-sig")):
        line = r["line"].strip()
        if line.startswith("LOG2,"): kinds["log2"] += 1
        elif line.startswith("LOG,"): kinds["log"] += 1
        elif _EL.search(line): kinds["sketch"] += 1
        try: t = float(r["pi_epoch_s"])
        except ValueError: continue
        m = _EL.search(line)
        if m:
            if m.group(3) != "0" or m.group(6) != "0": continue
            a_, b_ = int(m.group(2)), int(m.group(5))
        else:
            f = line.split(",")
            if f[0] != "LOG" or len(f) < 6: continue
            try: a_, b_ = int(f[4]), int(f[5])
            except ValueError: continue
            if a_ < 0 or b_ < 0: continue
        ts.append(t); t1.append(a_); t2.append(b_)
    if not ts: return None
    fmt = "시험용 스케치 (A0=… touch=… 형식)" if kinds["sketch"] >= max(kinds["log"], 1) and kinds["sketch"] > 0 else ("v5 dual (LOG+LOG2)" if kinds["log2"] else "v4 또는 v5 (LOG 형식, LOG2 없음 → 버전 구분 못 함)")
    ELINFO[person] = dict(fmt=fmt, n=len(ts), dt=float(np.median(np.diff(np.sort(ts)))) if len(ts) > 1 else float("nan"), kinds=dict(kinds))
    o = np.argsort(ts); return np.array(ts)[o], {"1": np.array(t1)[o], "2": np.array(t2)[o]}


def electrode_series(el, which, t_frames):
    ts, ch = el; idx = np.searchsorted(ts, t_frames); idx = np.clip(idx, 1, len(ts) - 1)
    near = np.where(np.abs(ts[idx - 1] - t_frames) <= np.abs(ts[idx] - t_frames), idx - 1, idx); ok = np.abs(ts[near] - t_frames) <= 0.5
    return ch[which][near], ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.replace("{thr:.0%}", f"{THR:.0%}"), formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--methods", nargs="+", default=["v2", "v3"]); ap.add_argument("--frac", type=float, default=0.04, help="v3 의 --tip-shift 값")
    ap.add_argument("--sets", nargs="+", default=["lock", "bright", "dark", "newleaf"]); ap.add_argument("--electrode-map", default="L=2,R=1", help="전극 번호→잎. 12/4 실제 배선: touch2(A1)=왼쪽 L, touch1(A0)=오른쪽 R (v5 코드 가정과 반대, 촬영 후 수정 예정)")
    ap.add_argument("--raw", default=str(RAW)); ap.add_argument("--bootstrap", type=int, default=1000)
    ap.add_argument("--yolo-shift", type=float, default=0.0, help="yolo 방법의 박스 중심 d-이동 비율 (잎 길이 × 값, 기본 0). 값은 train 클립으로만 고를 것")
    ap.add_argument("--yolo-fallback", choices=["none", "bg"], default="none"); ap.add_argument("--min-conf", type=float, default=None, help="yolo 확신도 문턱 (기본: 가중치 옆 min_conf.txt = 학습 val 로 정한 값)")
    a = ap.parse_args(); YOLO_OPTS.update(shift=a.yolo_shift, fallback=a.yolo_fallback, min_conf=a.min_conf); raw = Path(a.raw); logdir = RES / "eval_logs"; man = [r for r in load_manifest() if set_of(r) in a.sets and r["bg_video"]]
    skipped = [r["clip"] for r in load_manifest() if set_of(r) in a.sets and not r["bg_video"]]
    excluded = [(r["clip"], r.get("exclude_reason", "")) for r in man if r.get("excluded") == "1"]; man = [r for r in man if r.get("excluded") != "1"]   # 평가 제외 표시된 클립 (exclude_clips.csv)
    emap = dict(x.split("=") for x in a.electrode_map.split(","))
    if not man: sys.exit("채점할 클립이 없음 (세트/empty 확인)")
    res = {}; cam = {}
    for m in a.methods:
        for r in man:
            dec, ms, fps = run_clip(r, m, a.frac, logdir); top, frac_on = summarize(dec, r["want"])
            sides = {s: sum(1 for d in dec if d != "X" and d[0] == s) / len(dec) for s in ("L", "R")}
            res[(m, r["clip"])] = dict(method=m, clip=r["clip"], set=set_of(r), person=r["person"], mode=r["mode"], want=r["want"], top=top, ok=int(top == r["want"]), sound_frac=round(frac_on, 3),
                                       leaf_L=int(sides["L"] >= THR), leaf_R=int(sides["R"] >= THR), proc_ms_med=round(float(np.median(ms)), 2))
            cam[(m, r["clip"])] = (dec, fps); print(res[(m, r["clip"])], flush=True)
    RES.mkdir(parents=True, exist_ok=True); R = list(res.values())
    with open(RES / "clip_results.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(R[0].keys())); w.writeheader(); w.writerows(R)
    NOTE = "※ 파이프라인 시험용, 성능 아님 (시험용 가짜 사람 ID·시각표·전극 기록, 3 epoch 학습). 이 표의 숫자는 어떤 결론에도 쓰지 않는다." if "rehearsal" in NAME else ""
    L = ["# 기준선 v2 / v3 / YOLO 비교 (같은 클립·같은 판정 경로 leafscore_rt.run)", "", NOTE, "",
         f"- 방법 {[lab(m) for m in a.methods]} (v3 = --tip-shift {a.frac}), 세트 {a.sets}. 사람마다 그 사람 empty 로 만든 지도·배경. 정답 = 파일명.",
         f"- 클립 단위 클러스터 부트스트랩 {a.bootstrap}회, 95% 구간. 클립 수가 적으면 구간이 넓다. empty 없어 제외한 클립: {skipped or '없음'}", f"- 평가 제외 표시(녹화 잘림 등, 파일은 그대로): {[c for c, _ in excluded] or '없음'}", "",
         "## 클립 정답률 (top == 정답)", "", "| 세트 | 클립 수 | " + " | ".join(lab(m) for m in a.methods) + " |", "|---|---|" + "---|" * len(a.methods)]
    for s in a.sets:
        cl = sorted({r["clip"] for r in R if r["set"] == s})
        if not cl: continue
        L.append(f"| {s} | {len(cl)} | " + " | ".join(fmt(boot([res[(m, c)]["ok"] for c in cl], a.bootstrap)) for m in a.methods) + " |")
    L += ["", "## 방법 차이 (같은 클립, 짝지은 부트스트랩)", "", "| 세트 | 비교 | 차이 [95% 구간] |", "|---|---|---|"]
    for s in a.sets:
        cl = sorted({r["clip"] for r in R if r["set"] == s})
        for m in a.methods:
            if m == "v2" or not cl or "v2" not in a.methods: continue
            L.append(f"| {s} | {lab(m)} − v2 | {fmt(boot_diff([res[(m, c)]['ok'] for c in cl], [res[('v2', c)]['ok'] for c in cl], a.bootstrap))} |")
    L += ["", "## 정답 종류별 (touch 부위 / 판정 없음) 클립 정답 수", "", "| 세트 | 정답 | 클립 수 | " + " | ".join(lab(m) for m in a.methods) + " |", "|---|---|---|" + "---|" * len(a.methods)]
    for s in a.sets:
        wants = sorted({r["want"] for r in R if r["set"] == s})
        for wv in wants:
            cl = sorted({r["clip"] for r in R if r["set"] == s and r["want"] == wv})
            L.append(f"| {s} | {wv} | {len(cl)} | " + " | ".join(f"{sum(res[(m, c)]['ok'] for c in cl)}/{len(cl)}" for m in a.methods) + " |")
    L += ["", "## 처리 시간 (이 컴퓨터, 클립 중앙값의 중앙값)", "", "| 방법 | ms/프레임 |", "|---|---|"] + [f"| {lab(m)} | {np.median([x['proc_ms_med'] for x in R if x['method'] == m]):.2f} |" for m in a.methods]
    # 전극 비교
    L += ["", "## 전극 기록 vs 카메라 판정 (잎 단위 닿음)", f"가정(확인 필요): {a.electrode_map} (전극 번호→잎), 클립 시작 시각 = 첫 프레임, 닿음 = 구간의 {THR:.0%} 이상(임시값). 시각표·전극 파일이 없으면 해당 클립은 비교에서 빠진다.", ""]
    els = {}; rows_e = []
    for r in man:
        if r.get("cam_start_epoch", "") == "": continue
        els.setdefault(r["person"], read_electrode(r["person"], raw))
        el = els[r["person"]]
        if el is None: continue
        for m in a.methods:
            dec, fps = cam[(m, r["clip"])]; n = len(dec); t0 = float(r.get("cam_start_epoch", ""))
            for s in ("L", "R"):
                cs = np.array([1 if (d != "X" and d[0] == s) else 0 for d in dec]); best = None
                for lag in np.arange(-1.0, 1.01, 0.1):
                    es, ok = electrode_series(el, emap[s], t0 + np.arange(n) / fps + lag)
                    if ok.mean() < 0.5: continue
                    agr = float((es[ok] == cs[ok]).mean()); best = max(best or (agr, lag), (agr, lag))
                es0, ok0 = electrode_series(el, emap[s], t0 + np.arange(n) / fps)
                if ok0.mean() < 0.5: continue
                truth = int(r["action"] == "touch" and r["side"] == s)
                rows_e.append(dict(method=m, clip=r["clip"], set=set_of(r), person=r["person"], el_format=ELINFO[r["person"]]["fmt"], leaf=s, truth=truth, elec=int(es0[ok0].mean() >= THR), cam=int(cs.mean() >= THR), agree0=round(float((es0[ok0] == cs[ok0]).mean()), 3),
                                   best_lag=None if best is None else round(float(best[1]), 1), agree_best=None if best is None else round(best[0], 3)))
    # 전극↔잎 대응 점검 (카메라와 무관): touch 클립에서 지정한 전극이 반대 전극보다 더 많이 닿았는지
    win = [0, 0]
    for r in man:
        if r["action"] != "touch" or r.get("cam_start_epoch", "") == "" or r["end_epoch"] == "" or els.get(r["person"]) is None: continue
        ts_, ch_ = els[r["person"]]; mk = (ts_ >= float(r.get("cam_start_epoch", ""))) & (ts_ <= float(r["end_epoch"]))
        if not mk.any(): continue
        mine = ch_[emap[r["side"]]][mk].mean(); other = ch_["2" if emap[r["side"]] == "1" else "1"][mk].mean()
        if mine > other: win[0] += 1
        elif other > mine: win[1] += 1
    if sum(win):
        msg = f"전극 대응 점검: touch 클립 {sum(win)}개 중 지정한 전극({a_map})이 더 많이 닿은 클립 {win[0]}개, 반대 전극이 더 많이 닿은 클립 {win[1]}개." if (a_map := a.electrode_map) else ""
        if win[1] > win[0]: msg += " **⚠ 대응이 반대일 가능성 (--electrode-map 확인)**"
        L += [msg, ""]; print(msg)
    if ELINFO:
        L += ["| 사람 | 전극 기록 형식 (UNO 코드 버전) | 샘플 수 | 샘플 간격 중앙값(s) |", "|---|---|---|---|"] + [f"| {pp} | {v['fmt']} | {v['n']} | {v['dt']:.2f} |" for pp, v in sorted(ELINFO.items())] + [""]
    if rows_e:
        with open(RES / "electrode_vs_camera.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows_e[0].keys())); w.writeheader(); w.writerows(rows_e)
        L += ["| 방법 | 세트 | 전극 형식 | 잎 단위 비교 수 | 실제 닿음 | 전극이 닿음으로 본 것 | 카메라가 닿음으로 본 것 | 전극=카메라 일치 | 프레임 일치율(지연 0) 중앙값 | 프레임 일치율(지연 최적) 중앙값 |", "|---|---|---|---|---|---|---|---|---|---|"]
        for m in a.methods:
            for s in a.sets:
                q = [x for x in rows_e if x["method"] == m and x["set"] == s]
                if not q: continue
                L.append(f"| {lab(m)} | {s} | {'; '.join(sorted({ELINFO[x['person']]['fmt'].split(' (')[0] for x in q}))} | {len(q)} | {sum(x['truth'] for x in q)} | {sum(x['elec'] for x in q)} | {sum(x['cam'] for x in q)} | {sum(x['elec'] == x['cam'] for x in q)}/{len(q)} | {np.median([x['agree0'] for x in q]):.3f} | {np.median([x['agree_best'] for x in q if x['agree_best'] is not None] or [float('nan')]):.3f} |")
    else: L += ["(전극·시각표 짝이 있는 클립이 없어 비교 못 함)"]
    (RES / "evaluate.md").write_text("\n".join(L) + "\n"); print("\n".join(L)); print("→", rel(RES / "evaluate.md"))


if __name__ == "__main__":
    main()
