"""공개 사전학습 모델(기본 yolo11n.pt)에서 'fingertip' 1클래스 추가 학습.
리허설(config_rehearsal)에서는 몇 epoch 만 돌려 파이프라인이 도는지만 본다 — 결과는 성능이 아님.
사용: envs/yolo/bin/python fingertip/train.py fingertip/config_rehearsal.yaml"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fingertip.common import *
from ultralytics import YOLO, settings
settings.update({"sync": False})        # 외부 전송 끔

cfg = load_cfg(sys.argv[1]); T = cfg["train"]; D = data_dir(cfg)
assert not cfg.get("all_test") and "lock" not in cfg["name"], "lock(시험) 데이터셋으로는 학습하지 않는다"
import torch
dev = T["device"] if (T["device"] != "mps" or torch.backends.mps.is_available()) else "cpu"
model = YOLO(T["base_model"])
data_yaml = D / cfg.get("roi_dataset_subdir", "roi_dataset") / "data.yaml" if cfg.get("roi_dataset") else D / "data.yaml"   # roi_dataset: 잎 ROI 크롭으로 학습 (pipeline1204/make_roi_dataset.py)
res = model.train(data=str(data_yaml), imgsz=T["imgsz"], epochs=T["epochs"], batch=T["batch"], device=dev, project=str(ROOT / "model/fingertip_runs"),
                  name=cfg["name"], exist_ok=True, workers=0, plots=False, verbose=False, amp=False, seed=0)
print("저장 폴더:", res.save_dir, "| 장치:", dev)
