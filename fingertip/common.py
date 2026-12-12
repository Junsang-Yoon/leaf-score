import csv, sys
from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

def load_cfg(path):
    return yaml.safe_load(open(path))

def data_dir(cfg):
    return ROOT / "data/processed/fingertip" / cfg.get("data_name", cfg["name"])   # data_name: 다른 학습 설정이 같은 데이터(프레임·라벨)를 쓸 때 (최종 재학습)

def out_dir(cfg):
    return ROOT / "outputs/fingertip" / cfg["name"]

def read_manifest(cfg):
    return list(csv.DictReader(open(data_dir(cfg) / "manifest.csv")))

def expected_part(action):
    """파일명 동작에서 정답 부위 (touch 클립만). 예 left_edge_touch_01 -> ('L','edge'). 그 외 None."""
    p = action.split("_")
    if len(p) >= 3 and p[2] == "touch" and p[0] in ("left", "right") and p[1] in ("edge", "vein", "blade"):
        return ("L" if p[0] == "left" else "R", p[1])
    return None
