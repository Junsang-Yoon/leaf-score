"""[6a] 학습 데이터셋을 '잎 ROI 크롭'으로 바꾼다. 실시간(--tip yolo)은 손이 있는 잎의 ROI 크롭(왼 320×450, 오 340×450)을 imgsz 320 으로 넣으므로,
학습도 같은 크롭·같은 입력 크기(320)로 해야 손톱 크기(화면 픽셀 대비 비율)가 맞는다. (전체 화면 1280×720 으로 학습하고 크롭으로 추론하면 크기 분포가 어긋남.)
입력: split.py 가 만든 split.csv(사람 단위 train/val) + labels_all(사람이 고친 라벨, 가로·세로 다른 박스 가능) + images_all.
출력: <데이터셋>/roi_dataset/{images,labels}/{train,val}/ 와 data.yaml.
  - 양성 크롭: 라벨 중심이 ROI 안인 잎의 크롭 (박스는 크롭에 맞게 잘라냄)
  - 음성 크롭: 라벨이 없는 잎의 크롭(손 없는 프레임의 두 잎, 손이 반대 잎에 있는 프레임). 양성 수의 --neg-ratio(기본 1.0)배까지 무작위(seed 0)
  - test 분할은 만들지 않는다 (학습용 데이터셋에는 test 없음, lock 은 별도 데이터셋)
사용: envs/yolo/bin/python pipeline1204/make_roi_dataset.py <config yaml> [--neg-ratio 1.0]"""
import argparse, random, shutil
import cv2, yaml
from common import *
from fingertip.common import load_cfg, data_dir
import leafscore_rt as rt


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config"); ap.add_argument("--neg-ratio", type=float, default=1.0)
    ap.add_argument("--full", action="store_true", help="최종 재학습용: train 에 val 사람(p04)도 합쳐 p03+p04 전체로 학습한다. val 은 p04 그대로 두지만 train 에도 들어 있으므로 val 점수는 모니터링용일 뿐 독립 평가가 아님 → roi_dataset_full/")
    a = ap.parse_args()
    cfg = load_cfg(a.config); D = data_dir(cfg); assert not cfg.get("all_test") and "lock" not in cfg["name"], "lock(시험) 데이터셋은 학습용으로 만들지 않는다"
    rv = D / "reviewed.csv"       # 사람이 확인한 이미지만 학습에 쓴다 (돌아오지 않은 묶음의 초안 박스는 라벨이 아님)
    reviewed = {r["image"] for r in csv.DictReader(open(rv))} if rv.exists() else None
    split = {r["image"]: r["split"] for r in csv.DictReader(open(D / "split.csv")) if reviewed is None or r["image"] in reviewed}
    if reviewed is not None: print(f"사람이 확인한 이미지만 사용: {len(split)}장 (확인 목록 {len(reviewed)}장, 확인 안 된 초안은 제외)")
    O = D / ("roi_dataset_full" if a.full else "roi_dataset")
    persons = {r["person"] for r in csv.DictReader(open(D / "split.csv"))}; assert not (persons & set(LOCK_PERSONS)), f"lock 사람이 학습 데이터에 있음: {persons & set(LOCK_PERSONS)}"
    if O.exists(): shutil.rmtree(O)
    rng = random.Random(0); cnt = {}
    for sp in ("train", "val"):
        for k in ("images", "labels"): (O / k / sp).mkdir(parents=True)
        pos, neg = [], []
        for img, s in sorted(split.items()):
            if not (s == sp or (a.full and sp == "train" and s == "val")): continue
            im = None; lab = (D / "labels_all" / (Path(img).stem + ".txt"))
            t = lab.read_text().split() if lab.exists() else []
            for side, (x0, y0, x1, y1) in rt.ROI.items():
                item = (img, side, (x0, y0, x1, y1), t)
                inside = len(t) >= 5 and False
                if len(t) >= 5:
                    cx, cy = float(t[1]) * 1280, float(t[2]) * 720; inside = x0 <= cx < x1 and y0 <= cy < y1
                (pos if inside else neg).append(item)
        rng.shuffle(neg); neg = neg[: int(round(len(pos) * a.neg_ratio))]
        for img, side, (x0, y0, x1, y1), t in pos + neg:
            im = cv2.imread(str(D / "images_all" / img)); H, W = im.shape[:2]; crop = im[y0:y1, x0:x1]; cw, ch = x1 - x0, y1 - y0; name = f"{Path(img).stem}__{side}"
            cv2.imwrite(str(O / "images" / sp / f"{name}.jpg"), crop, [cv2.IMWRITE_JPEG_QUALITY, 95]); line = ""
            if len(t) >= 5 and x0 <= float(t[1]) * W < x1 and y0 <= float(t[2]) * H < y1:
                cx, cy, bw, bh = float(t[1]) * W - x0, float(t[2]) * H - y0, float(t[3]) * W, float(t[4]) * H
                bx0, by0, bx1, by1 = max(0, cx - bw / 2), max(0, cy - bh / 2), min(cw, cx + bw / 2), min(ch, cy + bh / 2)   # 크롭 밖으로 나간 부분은 자름
                line = f"0 {(bx0 + bx1) / 2 / cw:.6f} {(by0 + by1) / 2 / ch:.6f} {(bx1 - bx0) / cw:.6f} {(by1 - by0) / ch:.6f}\n"
            (O / "labels" / sp / f"{name}.txt").write_text(line)
        cnt[sp] = (len(pos), len(neg))
    yaml.safe_dump({"path": str(O.resolve()), "train": "images/train", "val": "images/val", "names": {0: "fingertip"}}, open(O / "data.yaml", "w"))
    print(f"ROI 크롭 데이터셋 {rel(O)}: " + ", ".join(f"{k} 양성 {p} + 음성 {n}" for k, (p, n) in cnt.items()))


if __name__ == "__main__":
    main()
