"""사람(세션) 단위 분할: 같은 사람이 train/val/test 두 곳에 들어가지 않는다 (프레임 무작위 분할 금지).
test_persons 는 설정 파일에서만 정한다. val_persons 가 비어 있으면 남은 사람 중 약 20% 를 사전순으로 선택.
YOLO 데이터셋 폴더(images/{train,val,test}, labels/..., data.yaml)를 심볼릭 링크로 만든다."""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import yaml
from fingertip.common import *

cfg = load_cfg(sys.argv[1]); D = data_dir(cfg); rows = read_manifest(cfg)
persons = sorted({r["person"] for r in rows}); test = list(cfg.get("test_persons") or []); val = list(cfg.get("val_persons") or [])
ALL_TEST = bool(cfg.get("all_test"))      # 시험(lock) 세트: 모든 사람이 test, train/val 없음
NO_TEST = bool(cfg.get("no_test"))        # 학습용 세트: test 는 별도 데이터셋(lock)이므로 여기엔 없음
if ALL_TEST: test = persons; val = []
assert not (ALL_TEST and NO_TEST), 'all_test 와 no_test 를 같이 쓸 수 없음'
assert set(test) <= set(persons), f"test_persons 가 manifest 에 없음: {set(test) - set(persons)}"
assert set(val) <= set(persons) and not (set(val) & set(test)), "val/test 사람이 겹치거나 없음"
rest = [p for p in persons if p not in test and p not in val]
if not val and not ALL_TEST:
    k = max(1, round(len(rest) * 0.2)); val = rest[:k]; rest = rest[k:]
train = rest
if ALL_TEST: assert test and not train and not val
elif NO_TEST: assert train and val and not test, 'no_test: train/val 이 필요하고 test 는 비어야 함'
else: assert train and val and test, "train/val/test 중 빈 분할"
who = {p: "train" for p in train}; who.update({p: "val" for p in val}); who.update({p: "test" for p in test})
assert not (set(train) & set(val)) and not (set(train) & set(test)) and not (set(val) & set(test))
for sp in ("train", "val", "test"):
    for kind in ("images", "labels"):
        d = D / kind / sp
        if d.exists():
            for f in d.iterdir(): f.unlink()
        d.mkdir(parents=True, exist_ok=True)
cnt = {"train": 0, "val": 0, "test": 0}
with open(D / "split.csv", "w") as fh:
    fh.write("image,person,split\n")
    for r in rows:
        sp = who[r["person"]]; stem = Path(r["image"]).stem
        os.symlink((D / "images_all" / r["image"]).resolve(), D / "images" / sp / r["image"])
        os.symlink((D / "labels_all" / (stem + ".txt")).resolve(), D / "labels" / sp / (stem + ".txt"))
        fh.write(f'{r["image"]},{r["person"]},{sp}\n'); cnt[sp] += 1
yaml.safe_dump({"path": str(D.resolve()), "train": "images/train", "val": "images/val", "test": "images/test", "names": {0: "fingertip"}}, open(D / "data.yaml", "w"))
print("분할(사람 단위):", {"train": train, "val": val, "test": test}); print("이미지 수:", cnt)
