"""파이프라인 시험용: data/pilot/20261201_pi 영상을 새 이름 규칙으로 심볼릭 링크해 data/raw_1204_rehearsal/ 을 만든다 (원본은 읽기만, 복사·이동 없음).
사람 ID 는 가짜(p01·p02=lock 흉내, p91–p94). 전극 기록(arduino_p01.csv)과 시각표(clips_index.csv)도 시험용 가짜 값 — 성능·결론에 쓰지 않는다 (파일 안에도 표시).
사용: .venv/bin/python pipeline1204/make_rehearsal_raw.py"""
import os, csv
from pathlib import Path
from common import *
SRC = ROOT / "data/pilot/20261201_pi"; DST = ROOT / "data/raw_1204_rehearsal"; DST.mkdir(exist_ok=True)
MAP = {  # 새 이름 : 원본 이름
    "p01_leafA_lock_L_edge_touch_01": "left_edge_touch_01", "p01_leafA_lock_R_vein_touch_01": "right_vein_touch_01",
    "p02_leafA_lock_L_blade_touch_01": "left_blade_touch_01", "p02_leafA_lock_R_blade_touch_01": "right_blade_touch_01",
    "p91_leafA_train_L_vein_touch_01": "left_vein_touch_01", "p91_leafA_train_R_edge_touch_01": "right_edge_touch_01",
    "p92_leafA_train_L_blade_hover_01": "left_blade_hover_01", "p92_leafA_train_R_blade_hover_01": "right_blade_hover_01",
    "p93_leafA_bright_L_none_pass_01": "left_none_pass_01", "p94_leafA_dark_R_none_pass_01": "right_none_pass_01",
    "p01_leafA_lock_empty": "empty_01", "p02_leafA_lock_empty": "empty_02", "p91_leafA_train_empty": "empty_01",
    "p92_leafA_train_empty": "empty_01", "p93_leafA_bright_empty": "empty_01", "p94_leafA_dark_empty": "empty_02"}
for new, old in MAP.items():
    l = DST / f"{new}.mp4"
    if l.is_symlink() or l.exists(): l.unlink()
    os.symlink(SRC / f"{old}.mp4", l)
# 가짜 시각표·전극 기록 (시험용)
t = 1_800_000_000.0; idx = []; lines = []
for new in [k for k in MAP if not k.endswith("empty")]:
    d, _ = parse_name(new); t0 = t; t1 = t + 6.6; t += 10
    idx.append((new, t0, t1))
    if d["person"] == "p01":
        for k in range(int(10 * 8)):   # 0.1 초마다 LOG 한 줄: 터치 클립이면 가운데 구간에서 해당 잎 전극이 닿음 (가짜)
            ts = t0 - 0.5 + k * 0.1; touch = int(d["action"] == "touch" and t0 + 1.5 < ts < t0 + 5.0)
            lines.append((f"{ts:.3f}", f"LOG,{int(ts*1000)%100000},1000,1000,{touch if d['side']=='L' else 0},{touch if d['side']=='R' else 0},-,0,0,0"))
with open(DST / "clips_index.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["clip", "start_epoch_s", "end_epoch_s"]); w.writerows(idx)
with open(DST / "arduino_p01.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["pi_epoch_s", "line"]); w.writerows(lines)
(DST / "README_REHEARSAL.txt").write_text("파이프라인 시험용 (성능 아님). 영상은 data/pilot/20261201_pi 의 심볼릭 링크, 사람 ID·시각표·전극 기록은 가짜.\n")
print("만듦:", DST, len(MAP), "링크")
