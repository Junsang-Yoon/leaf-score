"""같은 test 세트에서 기준선((b2) ROI 배경차분) vs 학습한 손끝 모델 비교.
지표: 손끝 감지율, 위치 오차(px, 정답 라벨 중심 대비), 손끝을 기존 겹침 규칙(θ=0.3, k=10%, 부위 지도 v2/Pi 지도)에 넣었을 때의 프레임 단위 부위 라벨이
      파일명 정답 부위와 같은 비율(touch 클립만). 1,000회 클러스터 부트스트랩(클립 단위 재표집) 95% 신뢰구간.
주의: 프레임 단위 라벨이며 지속 시간 T·속도·진입 억제 같은 이벤트 규칙은 연속 영상이 필요해 여기서는 쓰지 않음.
리허설에서는 정답 라벨 = (b2) 초안이므로 기준선 위치 오차 0 은 의미 없음 (순환). 모든 출력에 '파이프라인 시험용, 성능 아님' 표기.
사용: envs/yolo/bin/python fingertip/evaluate.py fingertip/config_rehearsal.yaml [weights.pt]"""
import csv, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cv2, numpy as np
from fingertip.common import *
from baseline.overlap_rule import frame_region
from realtime.leafscore_rt import RegionMap, SEND
from ultralytics import YOLO, settings
settings.update({"sync": False})

cfg = load_cfg(sys.argv[1]); E = cfg["eval"]; D = data_dir(cfg); O = out_dir(cfg); O.mkdir(parents=True, exist_ok=True)
W = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "model/fingertip_runs" / cfg["name"] / "weights/best.pt"
REHEARSAL = cfg["name"] == "rehearsal"
NOTE = "※ 파이프라인 시험용, 성능 아님 (사람 수정 없는 초안 라벨, 몇 epoch 학습, 가짜 사람 ID)" if REHEARSAL else ""
rmap = RegionMap(str(ROOT / "data/processed/regions_pi/pi_empty01"))
split = {r["image"]: r["split"] for r in csv.DictReader(open(D / "split.csv"))}
rows = [r for r in read_manifest(cfg) if split[r["image"]] == "test"]
model = YOLO(str(W)); import torch
dev = "mps" if torch.backends.mps.is_available() else "cpu"

def region(x, y):
    key = frame_region(rmap.ratios(x, y, E["k"]), E["theta"])
    return None if key is None else (key[0], key[1])

res = []
for r in rows:
    img = cv2.imread(str(D / "images_all" / r["image"])); gt = None
    lab = (D / "labels_all" / (Path(r["image"]).stem + ".txt")).read_text().split()
    if lab: gt = (float(lab[1]) * img.shape[1], float(lab[2]) * img.shape[0])
    t = time.perf_counter(); p = model.predict(img, imgsz=cfg["train"]["imgsz"], conf=E["conf"], device=dev, verbose=False)[0]; ms = (time.perf_counter() - t) * 1000
    mt = None
    if len(p.boxes):
        b = p.boxes[int(p.boxes.conf.argmax())].xywh[0].tolist(); mt = (b[0], b[1])
    bt = (float(r["tip_x"]), float(r["tip_y"])) if r["hand"] == "1" else None   # 기준선 손끝 (b2)
    exp = expected_part(r["action"])
    res.append(dict(image=r["image"], clip=r["clip"], gt=gt, base=bt, model=mt, ms=ms, exp=exp))

def metrics(rs):
    h = [x for x in rs if x["gt"] is not None]; out = {}
    if h:
        out["감지율_기준선"] = np.mean([x["base"] is not None for x in h]); out["감지율_모델"] = np.mean([x["model"] is not None for x in h])
        eb = [np.hypot(x["base"][0] - x["gt"][0], x["base"][1] - x["gt"][1]) for x in h if x["base"]]; em = [np.hypot(x["model"][0] - x["gt"][0], x["model"][1] - x["gt"][1]) for x in h if x["model"]]
        out["오차중앙값px_기준선"] = np.median(eb) if eb else np.nan; out["오차중앙값px_모델"] = np.median(em) if em else np.nan
    nh = [x for x in rs if x["gt"] is None]
    if nh: out["손없음_오검출률_기준선"] = np.mean([x["base"] is not None for x in nh]); out["손없음_오검출률_모델"] = np.mean([x["model"] is not None for x in nh])
    t = [x for x in rs if x["exp"] is not None and x["gt"] is not None]
    if t:
        for nm, key in (("기준선", "base"), ("모델", "model")):
            out[f"부위라벨일치_{nm}"] = np.mean([x[key] is not None and region(*x[key]) == x["exp"] for x in t])
    return out

point = metrics(res); rng = np.random.default_rng(0); clips = sorted({x["clip"] for x in res}); by = {c: [x for x in res if x["clip"] == c] for c in clips}
boot = {k: [] for k in point}
for _ in range(E["bootstrap"]):
    s = [x for c in rng.choice(clips, len(clips)) for x in by[c]]; m = metrics(s)
    for k in point:
        if k in m and not np.isnan(m[k]): boot[k].append(m[k])
lines = [f"# 손끝 평가 ({cfg['name']}) {NOTE}", "", f"- test 이미지 {len(res)}장, 클립 {len(clips)}개 ({', '.join(clips)}), 가중치 {W.relative_to(ROOT)}", f"- 모델 추론 평균 {np.mean([x['ms'] for x in res]):.1f} ms/장 (맥북 {dev})",
         f"- 부트스트랩 {E['bootstrap']}회, 클립 단위 재표집 → 95% 구간. 클립이 {len(clips)}개뿐이라 구간은 매우 거침.", "", "| 지표 | 값 | 95% 구간 |", "|---|---|---|"]
for k, v in point.items():
    b = boot[k]; ci = f"[{np.percentile(b, 2.5):.3f}, {np.percentile(b, 97.5):.3f}]" if b else "계산 불가"
    lines.append(f"| {k} | {v:.3f} | {ci} |")
if REHEARSAL: lines += ["", "정답 라벨 = (b2) 초안이라 기준선 오차는 0 에 가깝게 나오는 것이 정상(순환). 이 표의 숫자는 어떤 결론에도 쓰지 않는다."]
(O / "evaluate.md").write_text("\n".join(lines) + "\n"); print("\n".join(lines))
