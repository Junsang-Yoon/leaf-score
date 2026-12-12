"""[2] 사람마다 그 사람의 empty 영상으로 부위 지도를 따로 만들고(realtime/make_regions_pi.py 그대로 호출), 각 지도가 map_final 과 몇 px 다른지 표로 만든다.
지도 위치: data/processed/day1204/maps/<사람>_<잎>_<모드>/pi_empty01__*.npy (접두 이름은 실시간 --regions 와 같은 pi_empty01).
확인 그림: outputs/day1204/maps_review/<...>/ (100px 격자 포함). 지도는 자동 초안이므로 사람이 보고 필요하면 --midrib-L/R 등으로 다시 만든다.
표(map_diff.md/csv): 잎 중심 이동(px), 주맥 두 끝점 중 큰 이동(px), 잎 길이 차(px), 빈 화면 배경 이동(phase correlation dx,dy,px).
  배경 이동은 카메라가 map_final 때와 얼마나 움직였는지에 대한 값이고, 지도 차이는 잎 자체가 바뀐 것까지 섞인 값이다.
사용: .venv/bin/python pipeline1204/build_maps.py [--map-final data/processed/regions_pi_new/pi_empty01] [--only p01] [-- --no-hull --leaf-hsv]  (-- 뒤는 make_regions_pi.py 옵션)"""
import argparse, json, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from common import *
import csv

PY = sys.executable


def median_bg(video, step=4):
    cap = cv2.VideoCapture(str(video)); fr = []; i = 0
    while True:
        ok, im = cap.read()
        if not ok: break
        if i % step == 0: fr.append(im)
        i += 1
    return np.median(np.stack(fr), axis=0).astype(np.uint8)


def final_bg(prefix):
    j = json.load(open(f"{prefix}__regions.json")); src = Path(j["source"]); src = src if src.is_absolute() else ROOT / src
    if src.suffix.lower() in (".mp4", ".mov"): return median_bg(src)
    return cv2.imread(str(src))


def leaf_stats(prefix):
    lm = np.load(f"{prefix}__leafmap.npy"); info = json.load(open(f"{prefix}__regions.json"))["leaves"]; out = {}
    for side, v in info.items():
        ys, xs = np.nonzero(lm == v["leaf_id"]); out[side] = dict(c=np.array([xs.mean(), ys.mean()]), mid=np.array(v["midrib"], float), length=v["length_px"])
    return out


def main():
    argv = sys.argv[1:]; extra = []
    if "--" in argv: i = argv.index("--"); extra = argv[i + 1:]; argv = argv[:i]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--map-final", default=None); ap.add_argument("--only", default=None, help="이 사람만"); ap.add_argument("--force", action="store_true")
    ap.add_argument("--tag", nargs="*", default=None, help="이 지도(<사람>_<잎>_<모드>)만 다시 만든다 (--force 와 함께; 나머지 지도는 그대로 두고 차이표만 다시 계산)")
    a = ap.parse_args(argv)
    MO = json.load(open(Path(__file__).with_name("map_options.json")))   # 잎별 지도 옵션·map_final (사람이 정한 값)
    if a.map_final: final = a.map_final
    elif MO.get("map_final"): final = MO["map_final"]
    else:   # 'map_final' 폴더가 따로 없으므로 가장 최근에 만든 regions_pi_* (기존 regions_pi 제외)를 쓰고, 후보를 보여 준다. 틀리면 --map-final 로 지정할 것
        cands = sorted((ROOT / "data/processed").glob("regions_pi_*/pi_empty01__label.npy"), key=lambda q: q.stat().st_mtime)
        final = str((cands[-1] if cands else ROOT / "data/processed/regions_pi/pi_empty01__label.npy")).replace("__label.npy", "")
        print("[주의] --map-final 을 안 줘서 자동 선택. 후보:", [rel(c.parent) for c in cands], "→ 선택", rel(final))
    print("map_final =", rel(final)); fs = leaf_stats(final); fbg = cv2.cvtColor(final_bg(final), cv2.COLOR_BGR2GRAY).astype(np.float32)
    rows = []
    emp = list(csv.DictReader(open(OUT / "empties.csv")))
    for e in emp:
        if a.only and e["person"] != a.only: continue
        tag = f'{e["person"]}_{e["leaf"]}_{e["mode"]}'; od = OUT / "maps" / tag; rv = RES / "maps_review" / tag
        redo = a.force and (a.tag is None or tag in a.tag)
        if not (od / "pi_empty01__label.npy").exists() or redo:
            lo = MO.get("leaf_options", {}).get(e["leaf"])
            ov = MO.get("map_overrides", {}).get(tag)
            if lo is not None and ov and "open_px" in ov:      # 이 지도만 --open-px 값을 바꿈
                lo = list(lo); lo[lo.index("--open-px") + 1] = str(ov["open_px"]); print(f"[override] {tag}: --open-px {ov['open_px']}")
            if lo is None and not extra: print(f"[경고] {tag}: 잎 '{e['leaf']}' 의 지도 옵션이 map_options.json 에 없음 → 옵션 없이 만듦 (주맥 좌표 확인 필요)")
            cmd = [PY, str(ROOT / "realtime/make_regions_pi.py"), str(ROOT / e["video"]), "--out-dir", str(od), "--review-dir", str(rv), "--grid"] + (["--force"] if redo else []) + (lo or []) + extra
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode != 0:
                rows.append(dict(map=tag, status="실패: " + (r.stdout + r.stderr).strip().splitlines()[-1][:120])); print(tag, rows[-1]["status"]); continue
        ms = leaf_stats(str(od / "pi_empty01")); bg = cv2.cvtColor(cv2.imread(str(od / "pi_empty01__bg_median.jpg")), cv2.COLOR_BGR2GRAY).astype(np.float32)
        (dx, dy), resp = cv2.phaseCorrelate(fbg, bg); row = dict(map=tag, status="ok", bg_dx=round(dx, 2), bg_dy=round(dy, 2), bg_shift_px=round(float(np.hypot(dx, dy)), 2))
        for s in ("L", "R"):
            if s in fs and s in ms:
                row[f"{s}_center_px"] = round(float(np.linalg.norm(ms[s]["c"] - fs[s]["c"])), 1)
                row[f"{s}_midrib_end_px"] = round(float(max(np.linalg.norm(ms[s]["mid"][i] - fs[s]["mid"][i]) for i in (0, 1))), 1)
                row[f"{s}_length_diff_px"] = round(ms[s]["length"] - fs[s]["length"], 1)
        rows.append(row); print(row)
    RES.mkdir(parents=True, exist_ok=True)
    cols = ["map", "status", "bg_dx", "bg_dy", "bg_shift_px", "L_center_px", "L_midrib_end_px", "L_length_diff_px", "R_center_px", "R_midrib_end_px", "R_length_diff_px"]
    with open(RES / "map_diff.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore", restval=""); w.writeheader(); w.writerows(rows)
    L = [f"# 사람별 지도 vs map_final ({rel(final)})", "", "※ 자동 초안 지도. 배경 이동 = 빈 화면 배경이 map_final 배경에서 움직인 양(카메라 위치), 나머지 = 지도의 잎 중심·주맥 끝점·잎 길이 차이(잎 자체가 달라진 것도 포함).", "",
         "| 지도 | 상태 | 배경 이동 dx,dy (px) | 배경 이동 크기 | 왼 잎 중심 | 왼 주맥 끝점 | 왼 길이차 | 오 잎 중심 | 오 주맥 끝점 | 오 길이차 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append("| " + " | ".join(str(r.get(k, "")) for k in ("map", "status")) + f" | {r.get('bg_dx','')}, {r.get('bg_dy','')} | " + " | ".join(str(r.get(k, "")) for k in ("bg_shift_px", "L_center_px", "L_midrib_end_px", "L_length_diff_px", "R_center_px", "R_midrib_end_px", "R_length_diff_px")) + " |")
    (RES / "map_diff.md").write_text("\n".join(L) + "\n"); print(f"표: {rel(RES / 'map_diff.md')}")


if __name__ == "__main__":
    import csv
    main()
