"""클립에서 손이 보이는 구간만 초당 N장 추출 + 비슷한 연속 프레임 제거 + 손 없는 프레임 약 20% 포함.
손 보임 판정과 손끝 초안은 기존 (b2) ROI 배경차분 (realtime.leafscore_rt.TipFinder, 읽기 전용 import).
사람/세션/클립/프레임 번호/손끝을 manifest.csv 에 보존. 원본 영상은 읽기만 한다.
사용: envs/yolo/bin/python fingertip/extract_frames.py fingertip/config_rehearsal.yaml"""
import csv, random, sys
from pathlib import Path
import cv2, numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fingertip.common import *
from realtime.leafscore_rt import TipFinder

cfg = load_cfg(sys.argv[1]); rng = random.Random(cfg["seed"])
D = data_dir(cfg); (D / "images_all").mkdir(parents=True, exist_ok=True)
sess = list(csv.DictReader(open(ROOT / cfg["sessions_csv"])))
bg_cache = {}
def finder_for(bg_video):
    if bg_video not in bg_cache:
        cap = cv2.VideoCapture(str(ROOT / bg_video)); bg = []; i = 0
        while True:
            ok, im = cap.read()
            if not ok: break
            if i % 4 == 0: bg.append(im)
            i += 1
        bg_cache[bg_video] = TipFinder(bg); bg_cache[bg_video].d = float(cfg.get("draft_inward_px", 0))   # 초안 박스 중심 = 손톱 끝에서 손가락 안쪽으로 이만큼 (0 = 손끝 점 그대로, 리허설 기본)
    return bg_cache[bg_video]

hand_rows, nohand_rows = [], []
for s in sess:
    cap = cv2.VideoCapture(str(ROOT / s["video"])); fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step = max(1, int(round(fps / cfg["frame_rate_per_s"])))
    fnd = finder_for(s["bg_video"]); clip = Path(s["video"]).stem
    last = None; i = 0; cands = []
    while True:
        ok, im = cap.read()
        if not ok: break
        r = fnd.find(im); small = cv2.cvtColor(cv2.resize(im, (64, 36)), cv2.COLOR_BGR2GRAY).astype(np.float32)
        row = dict(person=s["person"], session=s["session"], clip=clip, action=s["action"], frame=i, fps=fps,
                   hand=int(r is not None), tip_x="" if r is None else r[1], tip_y="" if r is None else r[2], w=im.shape[1], h=im.shape[0])
        if r is not None:
            if i % step == 0:
                moved = last is None or np.hypot(r[1] - last[0], r[2] - last[1]) >= cfg["dedupe_min_move_px"]
                changed = last is None or np.abs(small - last[2]).mean() >= cfg["dedupe_min_img_diff"]
                if moved or changed:
                    hand_rows.append((row, im.copy())); last = (r[1], r[2], small)
        elif i % step == 0:
            cands.append((row, im.copy()))
        i += 1
    cap.release()
    nohand_rows.extend(cands)
    # 메모리 절약: 후보가 많으면 일부만 유지
    if len(nohand_rows) > 400: rng.shuffle(nohand_rows); nohand_rows = nohand_rows[:400]
n_hand = len(hand_rows); n_no = int(round(n_hand * cfg["no_hand_fraction"] / (1 - cfg["no_hand_fraction"])))
rng.shuffle(nohand_rows); sel = hand_rows + nohand_rows[:n_no]
out = []
for row, im in sel:
    name = f'{row["person"]}__{row["session"]}__{row["clip"]}__f{row["frame"]:05d}.jpg'
    cv2.imwrite(str(D / "images_all" / name), im, [cv2.IMWRITE_JPEG_QUALITY, 95]); row["image"] = name; out.append(row)
cols = ["image", "person", "session", "clip", "action", "frame", "fps", "hand", "tip_x", "tip_y", "w", "h"]
with open(D / "manifest.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(out)
print(f"추출 {len(out)}장 (손 {n_hand}, 손 없음 {len(out) - n_hand}) → {D}")
