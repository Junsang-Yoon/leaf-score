"""[6c] 최종 재학습 설정 만들기: config_main.yaml 을 복사해 이름을 <NAME>_full 로 바꾸고, 같은 프레임·라벨(data_name=<NAME>_main)의 roi_dataset_full(p03+p04 전체)로 학습하게 한다.
epoch = 인자 또는 main 실행의 chosen_epochs.txt (p04 val 로 고른 값). 그 외 설정(imgsz, batch, base_model, seed)은 main 과 같다. lock·조명은 쓰지 않는다 (main 에 없고 make_roi_dataset 이 lock 사람을 거부).
사용: .venv/bin/python pipeline1204/make_full_config.py [epochs]"""
import sys, yaml
from common import *

cfg = yaml.safe_load(open(OUT / "config_main.yaml")); main_run = ROOT / "model/fingertip_runs" / cfg["name"]
ep = int(sys.argv[1]) if len(sys.argv) > 1 else int((main_run / "chosen_epochs.txt").read_text().split()[0])
assert not cfg.get("all_test") and "lock" not in cfg["name"]
cfg.update(name=f"{NAME}_full", data_name=cfg["name"], roi_dataset_subdir="roi_dataset_full"); cfg["train"] = {**cfg["train"], "epochs": ep}
cfg["_note"] = f"최종 재학습: p04 val 로 고른 설정 그대로 p03+p04 전체 학습 (epoch {ep}). val 점수는 독립 평가 아님."
yaml.safe_dump(cfg, open(OUT / "config_full.yaml", "w"), allow_unicode=True, sort_keys=False); print(f"config_full.yaml: epochs={ep}, 데이터={cfg['data_name']}/roi_dataset_full → 가중치 model/fingertip_runs/{cfg['name']}")
