"""[3] manifest.csv → 손끝(손톱 박스) 파이프라인 입력: 학습용(main, lock 제외) 과 시험용(lock) 두 데이터셋의 sessions CSV 와 config.
  <NAME>_main : bucket=train 클립만. 사람 단위로 train/val 분할 (test 없음). 초안 박스 있음.
  <NAME>_lock : 시험용 = bucket lock + light (p01·p02 의 lock, bright, dark). 전부 test. 학습·d 선택·모델 선택에 쓰지 않음 (train.py 가 거부). 기본은 초안 박스를 만들지 않음 (--draft-lock 으로 켬).
bright/dark/newleaf 클립은 라벨링·학습에 넣지 않고 평가(evaluate)에서만 쓴다.
각 클립의 배경 = 그 사람·잎·모드의 empty 영상 (없으면 그 클립 제외).
초안 박스: 배경차분 손톱 끝에서 손가락 안쪽으로 draft_inward_px(=label_box_px/2) 이동한 점을 중심으로 한 정사각형 (손톱 박스 초안, 사람이 고침).
사용: .venv/bin/python pipeline1204/make_sessions.py [--val-persons p05] [--epochs 100] [--device mps] [--draft-lock]
이어서: envs/yolo/bin/python fingertip/extract_frames.py <config> ; prelabel.py <config> ; (라벨링) ; split.py <config> ; train.py <main config>"""
import argparse
import yaml
from common import *


def action_name(r):
    return f'{"left" if r["side"] == "L" else "right"}_{r["region"]}_{r["action"]}_{r["idx"]}'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--val-persons", nargs="*", default=[]); ap.add_argument("--epochs", type=int, default=100); ap.add_argument("--device", default="mps")
    ap.add_argument("--box", type=float, default=32.0); ap.add_argument("--draft-lock", action="store_true"); ap.add_argument("--imgsz", type=int, default=320, help="학습 입력 크기. 실시간은 잎 ROI 크롭을 320 으로 넣으므로 같게 (roi_dataset)")
    a = ap.parse_args(); rows = load_manifest(); out = []
    for kind, bks in (("main", ("train",)), ("lock", ("lock", "light"))):    # lock 데이터셋 = 시험용 (lock + 조명 bright/dark)
        sel = [r for r in rows if r["bucket"] in bks and r["bg_video"]]
        skipped = [r["clip"] for r in rows if r["bucket"] in bks and not r["bg_video"]]
        if kind == "main" and any(r["person"] in LOCK_PERSONS or r["mode"] in ("lock", "bright", "dark") for r in sel): raise SystemExit("lock/조명 클립이 학습용에 섞임 — 중단")
        name = f"{NAME}_{kind}"; csvp = OUT / f"sessions_{kind}.csv"
        with open(csvp, "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["video", "person", "session", "bg_video", "action"])
            for r in sel: w.writerow([r["video"], r["person"], r["mode"], r["bg_video"], action_name(r)])
        cfg = dict(name=name, sessions_csv=rel(csvp), frame_rate_per_s=4, no_hand_fraction=0.20, dedupe_min_move_px=6, dedupe_min_img_diff=3.0, seed=0,
                   label_box_px=a.box, draft_inward_px=a.box / 2, draft_labels=(kind == "main" or a.draft_lock),
                   test_persons=[], val_persons=a.val_persons if kind == "main" else [],
                   train=dict(base_model="model/pretrained/yolo11n.pt", imgsz=a.imgsz, epochs=a.epochs, batch=16, device=a.device),
                   eval=dict(conf=0.25, bootstrap=1000, theta=0.3, k=0.10))
        cfg["no_test" if kind == "main" else "all_test"] = True
        if kind == "main": cfg["roi_dataset"] = True    # 잎 ROI 크롭으로 학습 (실시간 --tip yolo 입력과 같은 방식)
        cp = OUT / f"config_{kind}.yaml"; yaml.safe_dump(cfg, open(cp, "w"), allow_unicode=True, sort_keys=False)
        print(f"{name}: 클립 {len(sel)}개, 사람 {sorted({r['person'] for r in sel})}, empty 없어 제외 {skipped} → {rel(cp)}"); out.append(cp)
    print("config:", [rel(c) for c in out])


if __name__ == "__main__":
    main()
