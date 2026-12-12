"""겹침 규칙 기준선 (비-ML). 손끝 정사각형 박스와 잎 부위 영역의 2D 겹침 비율 + 지속 시간.

판정: 프레임마다 (부위별 겹침 비율 중 최대 >= theta) 이면 그 부위 프레임. 같은 부위가 T 초 이상
연속이면 터치 이벤트. 높이(z)는 보지 않는다.
  method="mask": 부위 영역 = label.npy 의 실제 픽셀 (기본)
  method="box" : 부위 영역 = 잎별·부위별 축 정렬 바운딩 박스 (교수님 설명 재현용)
이동 억제 (각각 켜고 끔): speed(a) 손끝 속도 <= vmax 인 프레임만 인정,
  entry(b) 새 부위 진입 후 entry_s 초는 세지 않음, refire(c) 같은 부위는 다른 부위 프레임이
  나오기 전까지 하나의 이벤트로 합침(재발화 금지).
"""
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
REG = {1: "edge", 2: "vein", 3: "blade"}


# ---------- 순수 함수 (단위 테스트 대상) ----------
def overlap_ratio_mask(cx, cy, side, region_mask):
    """정사각형 박스(중심 cx,cy, 한 변 side) 중 region_mask(bool HxW) 안에 있는 비율."""
    H, W = region_mask.shape
    half = side / 2.0
    x0, x1 = int(round(cx - half)), int(round(cx + half))
    y0, y1 = int(round(cy - half)), int(round(cy + half))
    area = max(1, (x1 - x0) * (y1 - y0))
    xa, xb, ya, yb = max(x0, 0), min(x1, W), max(y0, 0), min(y1, H)
    if xb <= xa or yb <= ya:
        return 0.0
    return float(region_mask[ya:yb, xa:xb].sum()) / area


def overlap_ratio_box(cx, cy, side, box):
    """박스(x0,y0,x1,y1) 와의 겹침 비율 (손끝 박스 면적 기준)."""
    half = side / 2.0
    ax0, ax1, ay0, ay1 = cx - half, cx + half, cy - half, cy + half
    iw = min(ax1, box[2]) - max(ax0, box[0])
    ih = min(ay1, box[3]) - max(ay0, box[1])
    if iw <= 0 or ih <= 0:
        return 0.0
    return iw * ih / (side * side)


def frame_region(ratios, theta):
    """ratios: {부위: 비율}. 최대 >= theta 이면 그 부위, 아니면 None. 동률은 앞선 키 우선."""
    if not ratios:
        return None
    r = max(ratios, key=lambda k: ratios[k])
    return r if ratios[r] >= theta else None


def detect_events(labels, ok, dt, T, entry=False, entry_s=0.2, refire=False):
    """labels: 프레임별 부위 문자열 또는 None(없음/미검출). ok: 프레임별 bool (속도 조건 등, 거짓이면 None 처리).
    반환: [(region, start_idx, end_idx_inclusive)] 중 지속시간 >= T 인 것."""
    lab = [l if (o and l is not None) else None for l, o in zip(labels, ok)]
    n = len(lab)
    # 연속 구간
    runs = []
    i = 0
    while i < n:
        if lab[i] is None:
            i += 1
            continue
        j = i
        while j + 1 < n and lab[j + 1] == lab[i]:
            j += 1
        runs.append([lab[i], i, j])
        i = j + 1
    if entry:  # 새 부위 진입 직후 entry_s 는 세지 않음
        k = int(math.ceil(entry_s / dt))
        runs = [[r, a + k, b] for r, a, b in runs if b - (a + k) + 1 > 0]
    if refire:  # 같은 부위는 다른 부위 구간이 사이에 끼기 전까지 합침
        merged = []
        for r in runs:
            if merged and merged[-1][0] == r[0]:
                merged[-1][2] = r[2]
            else:
                merged.append(list(r))
        runs = merged
    return [(r, a, b) for r, a, b in runs if (b - a + 1) * dt >= T - 1e-9]


def main_event_region(events):
    """가장 오래 지속된 이벤트의 부위, 없으면 'none'."""
    if not events:
        return "none"
    return max(events, key=lambda e: e[2] - e[1])[0]


# ---------- 데이터 연결 ----------
class Session:
    def __init__(self, sess, ver=None):
        import os
        ver = os.environ.get("REGION_VER", "_v2") if ver is None else ver  # 기본 v2(톱니 잎 가장자리 8px 확장, 11/30 채택). "" = v1
        d = ROOT / "data/processed/regions"
        self.sess = sess
        self.label = np.load(d / f"{sess}__label{ver}.npy")
        self.leafmap = np.load(d / f"{sess}__leafmap{ver}.npy")
        info = json.load(open(d / f"{sess}__regions.json"))
        self.length = float(np.mean([v["length_px"] for v in info["leaves"].values()]))
        self.masks = {n: (self.label == c) for c, n in REG.items()}
        self.boxes = {}  # 부위 -> [(x0,y0,x1,y1) per leaf]
        for n, c in {v: k for k, v in REG.items()}.items():
            bl = []
            for lid in np.unique(self.leafmap[self.leafmap > 0]):
                ys, xs = np.nonzero((self.label == c) & (self.leafmap == lid))
                if len(xs):
                    bl.append((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
            self.boxes[n] = bl

    def ratios(self, x, y, k, method):
        side = self.length * k
        if method == "mask":
            return {n: overlap_ratio_mask(x, y, side, m) for n, m in self.masks.items()}
        out = {}
        for n in ("edge", "vein", "blade"):  # 박스끼리 동률이면 작은 박스 우선
            out[n] = max([overlap_ratio_box(x, y, side, b) for b in self.boxes[n]] or [0.0])
        return out


def load_csv(path):
    rows = list(csv.DictReader(open(path)))
    f = lambda v: float(v) if v not in ("", None) else float("nan")
    return [{"t": f(r["t"]), "det": int(r["detected"]), "x": f(r["x"]), "y": f(r["y"]), "speed": f(r["speed"])} for r in rows]


def run_video(sess_obj, rows, theta, T, method="mask", k=0.10, speed=True, entry=True, refire=True, vmax=0.012, entry_s=0.2):
    dt = (rows[-1]["t"] - rows[0]["t"]) / max(1, len(rows) - 1) if len(rows) > 1 else 1 / 30
    labels, ok = [], []
    for r in rows:
        if not r["det"] or math.isnan(r["x"]):
            labels.append(None); ok.append(False); continue
        rat = sess_obj.ratios(r["x"], r["y"], k, method)
        if method == "box":  # 동률(예: 가장자리 박스가 잎 전체를 덮음)이면 면적 작은 부위 우선
            order = sorted(rat, key=lambda n: (-round(rat[n], 6), _box_area(sess_obj, n)))
            labels.append(order[0] if rat[order[0]] >= theta else None)
        else:
            labels.append(frame_region(rat, theta))
        ok.append((not speed) or (not math.isnan(r["speed"]) and r["speed"] <= vmax))
    ev = detect_events(labels, ok, dt, T, entry=entry, entry_s=entry_s, refire=refire)
    return ev, labels, dt


def _box_area(s, n):
    return min([(b[2] - b[0]) * (b[3] - b[1]) for b in s.boxes[n]] or [1e12])


def parse_name(stem):
    leaf, region, action, take = stem.split("__")[-1].split("_")[:4]
    return leaf, region, action
