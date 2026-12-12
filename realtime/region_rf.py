"""[3] 부위 RF 를 실시간 루프에 꽂기 위한 모듈. 연결(--region-model 옵션)은 leafscore_rt.py 에서 한다.

쓰는 법
    from region_rf import RegionRF, finger_width
    rf = RegionRF("model/region_rf.joblib", "data/processed/regions_pi/pi_empty01")   # 지도 prefix (RegionMap 과 같은 값)
    w  = finger_width(mask, tip_x_roi, tip_y_roi, rf.win_px)   # TipFinder 안의 손 마스크로 굵기 (아래 설명)
    code = rf.predict_region((tip_x, tip_y), w)                 # 'E' / 'V' / 'B' / 'X'

입력은 leafscore_rt.py 가 이미 가진 값만 쓴다
- 손끝 점 (x, y): TipFinder.find() 결과 (전체 화면 좌표)
- 지도: RegionMap 과 같은 prefix 의 __leafmap.npy (잎 윤곽) + __regions.json (잎별 midrib 두 점, length_px)
- 손가락 굵기: TipFinder 가 이미 만드는 손 마스크(cc == comp_i)에서 손끝 주변 창 안 distanceTransform 최댓값 × 2.
  지금 TipFinder.find() 는 마스크를 버리므로 반환값에 굵기 하나만 추가하면 된다 (finger_width 함수 그대로 호출).
  창 크기 = 0.115 × 잎 길이 (휴대폰 학습 때 45px / 평균 잎 길이 약 390px 과 같은 비율). Pi 잎 길이 약 193px → 창 약 22px.

4특징 (model/compare_region_rf.py 와 같은 정의)
  d_edge = 잎 윤곽까지 부호 거리 / 잎 길이 (안쪽 +)   d_mid = 주맥 선까지 거리 / 잎 길이
  t      = 주맥 방향 위치 (잎자루 0 → 잎끝 1)          w     = 손가락 굵기 / 잎 길이
잎은 화면 위치로 고른다 (안쪽이면 그 잎, 둘 다 밖이면 윤곽에 더 가까운 잎). 파일명·잎 종류 안 씀.

주의
- RF 출력은 프레임 하나의 부위다. 이벤트 규칙(T, 억제 3종, hold)은 지금 StreamRule 을 그대로 거친다. 'X' = 잎 밖/판정 없음.
- 지금 모델은 휴대폰 영상(1080x1920, 위에서 35cm)으로 학습. Pi 카메라 화면에 그대로 쓰면 성능 보장 없음 → 12/4 Pi 촬영 후 다시 학습.
- 지도 버전이 학습 때와 같아야 한다 (학습: v2 = 잎 윤곽 8px 바깥 확장, 휴대폰 해상도 기준 = 잎 길이의 약 2%).
"""
import json
from pathlib import Path
import numpy as np, cv2

FEAT = ["d_edge", "d_mid", "t", "w"]
CODE = {"edge": "E", "vein": "V", "blade": "B", "off": "X"}
WIN_FRAC = 0.115          # 굵기 창 반지름 / 잎 길이 (휴대폰 45px / 약 390px)


def finger_width(mask, tx, ty, win_px):
    """mask: 손 덩어리 하나만 1 인 uint8 배열 (ROI 좌표든 전체 좌표든 tx,ty 와 같은 좌표계). 반환: 굵기 px."""
    dt = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 5)
    r = int(round(win_px)); win = dt[max(0, ty - r):ty + r + 1, max(0, tx - r):tx + r + 1]
    return float(2 * win.max()) if win.size else float("nan")


class LeafGeo:
    """지도(prefix__leafmap.npy + prefix__regions.json)에서 잎 윤곽·주맥·길이. 휴대폰(leaf_order) / Pi(L,R + leaf_id) 형식 모두 읽음."""
    def __init__(self, prefix, leafmap_suffix="__leafmap.npy"):
        leafmap = np.load(f"{prefix}{leafmap_suffix}")
        info = json.load(open(f"{prefix}__regions.json"))
        if "leaf_order" in info:
            items = [(i + 1, n, info["leaves"][n]) for i, n in enumerate(info["leaf_order"])]
        else:
            items = [(v["leaf_id"], side, v) for side, v in info["leaves"].items()]     # Pi: side = "L"/"R"
        self.leaves = []
        for lid, side, v in items:
            cs, _ = cv2.findContours((leafmap == lid).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            a, b = (np.array(p, float) for p in v["midrib"])
            self.leaves.append(dict(side=side, cnt=max(cs, key=cv2.contourArea), a=a, b=b, L=float(v["length_px"])))
        self.length = float(np.mean([lf["L"] for lf in self.leaves]))

    def feats(self, x, y, width_px):
        best = None
        for lf in self.leaves:
            sd = cv2.pointPolygonTest(lf["cnt"], (float(x), float(y)), True) / lf["L"]
            if best is None or sd > best[0]: best = (sd, lf)
        sd, lf = best; a, b, L = lf["a"], lf["b"], lf["L"]
        u = (b - a) / np.linalg.norm(b - a); n = np.array([-u[1], u[0]]); p = np.array([x, y], float)
        return dict(d_edge=sd, d_mid=abs(float((p - a) @ n)) / L, t=float((p - a) @ u) / np.linalg.norm(b - a), w=width_px / L, side=lf["side"])


class FastForest:
    """sklearn RandomForest 를 한 점씩 빠르게 예측 (같은 트리를 직접 따라감, 결과는 model.predict 와 같음 — 학습 데이터 전체로 확인).
    sklearn predict 는 한 점에도 호출 비용이 커서 (이 VM 300그루 약 14 ms) 실시간 한 프레임 예산에 부담."""
    def __init__(self, model):
        self.classes = list(model.classes_); self.trees = []
        for est in model.estimators_:
            t = est.tree_; v = t.value[:, 0, :].astype(float); v = v / v.sum(1, keepdims=True)
            self.trees.append((t.children_left.tolist(), t.children_right.tolist(), t.feature.tolist(), t.threshold.tolist(), v))

    def predict_one(self, x):
        acc = 0.0
        for L, R, F, TH, V in self.trees:
            n = 0
            while L[n] != -1:
                n = L[n] if x[F[n]] <= TH[n] else R[n]
            acc = acc + V[n]
        return self.classes[int(np.argmax(acc))]


class RegionRF:
    def __init__(self, model_path, map_prefix, leafmap_suffix="__leafmap.npy"):
        import joblib
        b = joblib.load(model_path)
        self.model, self.meta = b["model"], b.get("meta", {})
        assert list(b["features"]) == FEAT, f"특징 순서 불일치: {b['features']}"
        self.fast = FastForest(self.model)
        self.geo = LeafGeo(map_prefix, leafmap_suffix)
        self.win_px = WIN_FRAC * self.geo.length

    def features(self, tip, width_px):
        return self.geo.feats(tip[0], tip[1], width_px)

    def predict_region(self, tip, width_px):
        """tip: (x, y) 전체 화면 좌표 또는 None. width_px: finger_width() 값. 반환 'E'/'V'/'B'/'X'."""
        if tip is None or width_px is None or not np.isfinite(width_px): return "X"
        f = self.features(tip, width_px)
        return CODE[self.fast.predict_one([f[k] for k in FEAT])]

    def as_ratios(self, tip, width_px):
        """StreamRule.update(ratios, speed_ok) 에 그대로 넣을 수 있는 형태. RegionMap.ratios 대신 쓰면
        frame_region(ratios, θ) 가 RF 부위를 돌려주고, 이벤트 규칙(T·억제·hold)은 지금 그대로 적용된다.
        반환: {(side, region): 1.0} 또는 {} (잎 밖/판정 없음 → frame_region 이 None)."""
        if tip is None or width_px is None or not np.isfinite(width_px): return {}
        f = self.features(tip, width_px); r = self.fast.predict_one([f[k] for k in FEAT])
        return {} if r == "off" else {(f["side"], r): 1.0}


def save_model(model, path, meta):
    import joblib
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "features": FEAT, "meta": meta}, path)
