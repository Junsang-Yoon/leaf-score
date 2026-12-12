"""기존 (b2) 손끝으로 YOLO 형식 박스 초안 생성 (클래스 0 = fingertip, 박스 한 변 = config label_box_px 상수).
손 없는 프레임은 빈 라벨 파일. 사람이 고치기 전의 초안이다 (리허설에서는 수정 없이 그대로 사용).
사용: envs/yolo/bin/python fingertip/prelabel.py fingertip/config_rehearsal.yaml"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fingertip.common import *

cfg = load_cfg(sys.argv[1]); D = data_dir(cfg); (D / "labels_all").mkdir(exist_ok=True)
B = float(cfg["label_box_px"]); n = 0
if not cfg.get("draft_labels", True):
    print("draft_labels: false → 초안 라벨을 만들지 않음 (사람이 처음부터 라벨링; 시험 세트용). labels_all 은 비어 있음."); sys.exit(0)
for r in read_manifest(cfg):
    lines = []
    if r["hand"] == "1":
        W, H = float(r["w"]), float(r["h"]); cx, cy = float(r["tip_x"]), float(r["tip_y"])
        lines.append(f"0 {cx / W:.6f} {cy / H:.6f} {B / W:.6f} {B / H:.6f}")
    (D / "labels_all" / (Path(r["image"]).stem + ".txt")).write_text("\n".join(lines) + ("\n" if lines else "")); n += 1
print(f"초안 라벨 {n}개 (박스 {B:.0f}px) → {D / 'labels_all'}")
