"""[1] data/raw_1204/ 를 훑어 클립 목록(manifest.csv)과 점검 결과를 만든다. 원본은 읽기만 한다.
점검: 이름 규칙 위반, lock 섞임(lock 사람이 다른 모드/ lock 모드가 다른 사람), 짝 맞는 empty 영상 없음, 영상 길이·해상도, clips_index.csv 에 없는 클립.
clips_index.csv: 클립 시각표. 열 이름은 확인 못 함 → 'clip|file|name' 이 들어간 열 = 클립 이름, 'start' 가 들어간 열 = 시작 epoch(초), 'end|stop' 이 들어간 열 = 끝 epoch(초).
사용: .venv/bin/python pipeline1204/index_raw.py [--raw data/raw_1204] [--out data/processed/day1204]"""
import argparse, csv
from collections import Counter
from pathlib import Path
import cv2
from common import *


import re
IGNORE = re.compile(r"^(map_.*|empty_\d+|focus_test|(left|right)_(edge|vein|blade|none)_(touch|hover|pass)_\d+)$")   # raw_1204 맨 위에 같이 있는 비촬영 영상


def read_clips_index(raw):
    p = raw / "clips_index.csv"
    if not p.exists(): return {}, "clips_index.csv 없음"
    rows = list(csv.DictReader(open(p, encoding="utf-8-sig"))); out = {}
    if not rows: return {}, "clips_index.csv 비어 있음"
    cols = list(rows[0].keys()); low = {c: c.lower() for c in cols}
    cn = next((c for c in cols if any(k in low[c] for k in ("clip", "file", "name"))), cols[0])
    cs = next((c for c in cols if "start" in low[c]), None); ce = next((c for c in cols if "end" in low[c] or "stop" in low[c]), None)
    if cs is None: return {}, f"clips_index.csv 에서 start 열을 못 찾음 (열: {cols})"
    for r in rows:
        name = Path(r[cn]).stem
        try: out[name] = (float(r[cs]), float(r[ce]) if ce and r[ce] != "" else None)
        except ValueError: pass
    return out, f"열: 이름={cn} 시작={cs} 끝={ce}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", default=str(RAW)); ap.add_argument("--out", default=str(OUT)); a = ap.parse_args()
    raw = Path(a.raw); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    files = sorted([p for p in raw.rglob("*") if p.suffix.lower() in (".mp4", ".mov") and not p.name.startswith(".")])
    cidx, cmsg = read_clips_index(raw); problems = []; rows = []; empties = {}
    excl = {r["clip"]: r["reason"] for r in csv.DictReader(open(Path(__file__).with_name("exclude_clips.csv"), encoding="utf-8"))} if Path(__file__).with_name("exclude_clips.csv").exists() else {}   # 평가 제외 표시(파일은 그대로)
    if not files: problems.append(f"영상 없음: {raw}")
    ignored = []
    for p in files:
        if p.parent == raw and IGNORE.match(p.stem): ignored.append(p.name); continue   # 12/1 파일럿·지도용 영상 등 (촬영 클립 아님)
        d, why = parse_name(p.stem)
        if d is None: problems.append(f"[이름] {p.name}: {why}"); continue
        if d["kind"] == "empty": empties[(d["person"], d["leaf"], d["mode"])] = p; continue
        d["bucket"] = bucket(d); d["path"] = p; d["clip"] = p.stem; rows.append(d)
    names = Counter(r["clip"] for r in rows)
    for n, c in names.items():
        if c > 1: problems.append(f"[중복] {n} 이 {c}개 폴더에 있음")
    out_rows = []
    for d in rows:
        key = (d["person"], d["leaf"], d["mode"]); e = empties.get(key)
        if e is None: problems.append(f"[empty 없음] {d['clip']}: {d['person']}_{d['leaf']}_{d['mode']}_empty 영상이 없어 채점에서 제외")
        if d["person"] in LOCK_PERSONS and d["mode"] not in ("lock", "bright", "dark"): problems.append(f"[lock 섞임] {d['clip']}: lock 사람인데 모드가 {d['mode']} → lock 버킷으로 분류(학습 제외)")
        if d["mode"] == "lock" and d["person"] not in LOCK_PERSONS: problems.append(f"[lock 섞임] {d['clip']}: 모드 lock 인데 사람이 {LOCK_PERSONS} 가 아님 → lock 버킷으로 분류")
        cap = cv2.VideoCapture(str(d["path"])); n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); fps = cap.get(cv2.CAP_PROP_FPS) or 0; w = int(cap.get(3)); h = int(cap.get(4)); cap.release()
        if (w, h) != (1280, 720): problems.append(f"[해상도] {d['clip']}: {w}x{h} (1280x720 아님)")
        if n <= 0: problems.append(f"[읽기 실패] {d['clip']}")
        t0, t1 = cidx.get(d["clip"], (None, None))
        if cidx and t0 is None: problems.append(f"[시각표 없음] {d['clip']} 이 clips_index.csv 에 없음 (전극 비교에서 제외)")
        out_rows.append(dict(clip=d["clip"], person=d["person"], leaf=d["leaf"], mode=d["mode"], bucket=d["bucket"], side=d["side"], region=d["region"], action=d["action"], idx=d["idx"],
                             want=want_code(d), video=rel(d["path"]), bg_video=rel(e) if e else "", frames=n, fps=round(fps, 3), width=w, height=h,
                             start_epoch="" if t0 is None else t0, end_epoch="" if t1 is None else t1,
                             excluded=int(d["clip"] in excl), exclude_reason=excl.get(d["clip"], ""),
                             cam_start_epoch="" if t1 is None or n <= 0 or not fps else round(t1 - n / fps, 3)))   # 영상 첫 프레임 시각 = t_end − 영상 길이 (rec.sh 카메라 시작 지연으로 추정, 12/4 결정)
    cols = list(out_rows[0].keys()) if out_rows else ["clip"]
    with open(out / "manifest.csv", "w", newline="") as fh:
        w_ = csv.DictWriter(fh, fieldnames=cols); w_.writeheader(); w_.writerows(out_rows)
    with open(out / "empties.csv", "w", newline="") as fh:
        w_ = csv.writer(fh); w_.writerow(["person", "leaf", "mode", "video"]); [w_.writerow([*k, rel(v)]) for k, v in sorted(empties.items())]
    (out / "index_problems.txt").write_text("\n".join(problems) + ("\n" if problems else ""))
    cnt = Counter((r["bucket"], r["person"]) for r in out_rows)
    (out / "ignored_files.txt").write_text("\n".join(ignored) + "\n")
    print(f"클립 {len(out_rows)}개, empty {len(empties)}개 | 무시한 비촬영 영상 {len(ignored)}개 {ignored} | clips_index: {cmsg}")
    print("버킷×사람:", dict(sorted(cnt.items()))); print(f"점검 문제 {len(problems)}건 → {out/'index_problems.txt'}")
    for p in problems[:15]: print("  ", p)


if __name__ == "__main__":
    main()
