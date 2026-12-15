"""Leaf Score 실시간 루프 첫 버전 (기준선 규칙).

흐름: 빈 화면 N초로 배경 학습 → 프레임마다 (b2) 손끝(ROI 배경차분) → 부위 지도 → 기준선 규칙(겹침·지속·억제 3종) → 판정이 바뀔 때 시리얼 한 글자.
판정 문자: E 가장자리 / V 잎맥 / B 잎면 (앞에 잎 L/R 접두, 예 "LE\\n"), X 손 없음·판정 없음 ("X\\n").

고정값(바꾸지 말 것, 사용자 승인 필요): θ=0.3, T=0.1초, k=10%(잎 길이), 억제 3종(속도·진입 대기 0.2초·재발화 금지), 마스크 방식.
결정(12/1): 손끝 = (b2) ROI 배경차분, 구리 격자 제외 없음, Pi 용 피부색 범위(Cr 125–150, Cb 95–125; 최종 촬영 때 여러 손으로 재검증 예정).
MediaPipe 는 쓰지 않는다.
"""
import argparse
import subprocess
import os
import csv
import json
import math
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from baseline.overlap_rule import frame_region, overlap_ratio_mask  # noqa: E402  (기준선 판정 함수 재사용)

BASELINE = dict(theta=0.3, T=0.1, k=0.10, entry_s=0.2, vmax_frac=0.012)   # 고정값
SKIN = dict(cr=(125, 150), cb=(95, 125), y_min=60)                         # Pi 용 피부색 범위
DIFF_THR = 20          # Lab 차이 문턱 (phase2_bgsub 와 같음)
HAND_MIN_AREA = 800    # ROI 안 손 덩어리 최소 면적(px)
ROI = {"L": (240, 150, 560, 600), "R": (820, 170, 1160, 620)}   # x0,y0,x1,y1 (empty_01 에서 정한 값, 카메라 위치 바뀌면 다시 정함)
RELEASE_FRAMES = 5     # 판정 부위 밖(또는 손 없음)이 이만큼 이어지면 X 로 풀림
SEND = {"edge": "E", "vein": "V", "blade": "B"}
REG = {1: "edge", 2: "vein", 3: "blade"}


# ---------------- 부위 지도 ----------------
class RegionMap:
    def __init__(self, prefix):
        import json
        self.label = np.load(f"{prefix}__label.npy")
        self.leafmap = np.load(f"{prefix}__leafmap.npy")
        info = json.load(open(f"{prefix}__regions.json"))["leaves"]
        self.length = float(np.mean([v["length_px"] for v in info.values()]))
        lid = {side: v["leaf_id"] for side, v in info.items()}
        self.masks = {(side, REG[c]): (self.label == c) & (self.leafmap == lid[side]) for side in lid for c in REG}

    def ratios(self, x, y, k):
        side = self.length * k
        return {key: overlap_ratio_mask(x, y, side, m) for key, m in self.masks.items()}

    def ratios_side(self, x, y, k, leaf):
        """한 잎(L/R)의 세 부위 겹침만 계산 (--dual 용)."""
        side = self.length * k
        return {key: overlap_ratio_mask(x, y, side, m) for key, m in self.masks.items() if key[0] == leaf}


# ---------------- (b2) 손끝: ROI 배경차분 ----------------
class TipFinder:
    def __init__(self, bg_frames):
        self.ref = np.median(np.stack(bg_frames), axis=0).astype(np.uint8)
        lab = cv2.cvtColor(self.ref, cv2.COLOR_BGR2Lab).astype(np.int16)
        self.ref_lab = {s: lab[y0:y1, x0:x1] for s, (x0, y0, x1, y1) in ROI.items()}
        self.d = 0.0   # 손끝 이동 거리(px). run() 이 --tip-shift × 잎 길이로 정함. 0 = 끔

    @staticmethod
    def _skin(crop):
        y = cv2.cvtColor(crop, cv2.COLOR_BGR2YCrCb)
        return ((y[..., 1] >= SKIN["cr"][0]) & (y[..., 1] <= SKIN["cr"][1]) &
                (y[..., 2] >= SKIN["cb"][0]) & (y[..., 2] <= SKIN["cb"][1]) & (y[..., 0] > SKIN["y_min"]))

    def find_side(self, frame, side, shift=True):
        """한 잎(ROI)에서만 찾는다. 반환: (side, x, y, area) 또는 None. 손 덩어리는 ROI 경계에 닿아야 하고 진입점에서 가장 먼 점 = 손끝.
        self.d > 0 이면 (--tip-shift) 손끝을 손가락 축(손끝 → 진입점) 따라 d px 안쪽으로 옮긴다. 기본 d=0 (옮기지 않음)."""
        x0, y0, x1, y1 = ROI[side]
        crop = frame[y0:y1, x0:x1]
        lab = cv2.cvtColor(crop, cv2.COLOR_BGR2Lab).astype(np.int16)
        d = np.abs(lab - self.ref_lab[side]); diff = d[..., 0] * 0.5 + d[..., 1] + d[..., 2]
        m = ((diff > DIFF_THR) & self._skin(crop)).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        h, w = m.shape
        n, cc, st, _ = cv2.connectedComponentsWithStats(m)
        comp_i = None
        for i in range(1, n):
            cx, cy, cw, ch, a = st[i]
            if a > HAND_MIN_AREA and (cx <= 2 or cy <= 2 or cx + cw >= w - 2 or cy + ch >= h - 2) and (comp_i is None or a > st[comp_i][4]):
                comp_i = i
        if comp_i is None:
            return None
        ys, xs = np.nonzero(cc == comp_i)
        bd = (xs >= w - 3) | (xs <= 2) | (ys <= 2) | (ys >= h - 3)
        ex, ey = xs[bd].mean(), ys[bd].mean()
        k = int(np.argmax((xs - ex) ** 2 + (ys - ey) ** 2))
        tx, ty = int(xs[k]), int(ys[k])
        vn = math.hypot(ex - tx, ey - ty)
        self.axis = {**getattr(self, "axis", {}), side: ((ex - tx) / vn, (ey - ty) / vn) if vn > 0 else (0.0, 1.0)}   # 손끝 → 진입점 단위벡터 (YOLO 박스 중심 이동용)
        if shift and self.d > 0:
            vx, vy = ex - tx, ey - ty; nv = math.hypot(vx, vy)
            if nv > 0:
                tx = int(round(tx + self.d * vx / nv)); ty = int(round(ty + self.d * vy / nv))
        return (side, tx + x0, ty + y0, int(st[comp_i][4]))

    def find(self, frame):
        """두 잎 중 손 덩어리가 가장 큰 쪽 하나. 반환: (side, x, y, area) 또는 None."""
        best = None
        for side in ROI:
            cand = self.find_side(frame, side)
            if cand is not None and (best is None or cand[3] > best[3]):
                best = cand
        return best


# ---------------- 손끝: 배경차분으로 손이 있는 잎만 골라 그 잎에만 YOLO (--tip yolo) ----------------
class YoloGatedFinder(TipFinder):
    """배경차분(TipFinder)으로 손이 있는 잎(ROI)을 고르고, 그 잎 ROI 한 장만 잘라 YOLO(손톱 박스)에 넣는다. 손 없는 잎은 YOLO 를 돌리지 않는다.
    손끝 = YOLO 박스 중심(손톱 중심). self.d(--tip-shift × 잎 길이, px)가 있으면 배경차분이 구한 손가락 축(손끝→진입점)을 따라 박스 중심을 d px 안쪽으로 이동.
    확신도 문턱 min_conf: 가장 높은 박스의 신뢰도가 이보다 낮으면 그 잎은 손 없음으로 처리하고 self.gated[side]=True (YOLO 가 헷갈릴 때 소리를 내지 않기 위함).
    YOLO 가 박스를 아예 못 찾으면: fallback='none' → 그 잎은 손 없음 / 'bg' → 배경차분 손끝(이동 적용)을 그대로 씀 (확신도 문턱에 걸린 경우에는 쓰지 않음).
    입력은 학습 때와 같은 방식(ROI 크롭, imgsz 기본 320). 반환 형식은 TipFinder 와 같음 (side, x, y, 면적=배경차분 손 덩어리 면적).
    프레임마다 잎별로 self.src(yolo/bg_fallback/gated/none), self.conf, self.gated, self.bg_raw(이동 전 배경차분 손끝)를 남긴다 → 로그와 그림자 기준선(ShadowBaseline)이 쓴다."""
    def __init__(self, bg_frames, weights, imgsz=320, conf=0.05, device="cpu", fallback="none", min_conf=0.25):
        super().__init__(bg_frames)
        try:
            from ultralytics import YOLO
        except ImportError as e:
            sys.exit(f"--tip yolo 는 ultralytics 가 필요합니다 ({e}). Pi: ~/venv-yolo 에서 실행 (pipeline1204/PI_YOLO_BENCH.md)")
        w = Path(weights); w = w if w.is_absolute() or w.exists() else ROOT / w
        self.model = YOLO(str(w), task="detect"); self.imgsz, self.floor, self.device, self.fallback, self.min_conf = imgsz, min(conf, min_conf), device, fallback, min_conf
        self.src = {s: "none" for s in ROI}; self.conf = {s: None for s in ROI}; self.gated = {s: False for s in ROI}; self.bg_raw = {s: None for s in ROI}
        self.n_yolo = 0; self.n_nobox = 0; self.n_gated = 0

    def baseline_tip(self, side, d_px):
        """이번 프레임의 배경차분 손끝(이동 전)을 손가락 안쪽으로 d_px 옮긴 점 (side, x, y, 면적) — 그림자 기준선용. 손이 없으면 None."""
        b = self.bg_raw.get(side)
        if b is None: return None
        ax, ay = self.axis.get(side, (0.0, 1.0))
        return (side, int(round(b[1] + d_px * ax)), int(round(b[2] + d_px * ay)), b[3]) if d_px > 0 else b

    def find_side(self, frame, side, shift=True):
        self.src[side] = "none"; self.conf[side] = None; self.gated[side] = False
        base = super().find_side(frame, side, shift=False)       # 손이 있는 잎인지 + 손가락 축 (이동 없이)
        self.bg_raw[side] = base
        if base is None:
            return None
        x0, y0, x1, y1 = ROI[side]
        crop = np.ascontiguousarray(frame[y0:y1, x0:x1])
        r = self.model.predict(crop, imgsz=self.imgsz, conf=self.floor, device=self.device, verbose=False)[0]
        self.n_yolo += 1
        if r.boxes is None or len(r.boxes) == 0:
            self.n_nobox += 1
            if self.fallback != "bg":
                return None
            self.src[side] = "bg_fallback"
            return super().find_side(frame, side, shift=True)
        i = int(r.boxes.conf.argmax()); c = float(r.boxes.conf[i]); self.conf[side] = c
        if c < self.min_conf:
            self.gated[side] = True; self.src[side] = "gated"; self.n_gated += 1
            return None
        cx, cy = r.boxes.xywh[i].tolist()[:2]; ax, ay = self.axis.get(side, (0.0, 1.0))
        if shift and self.d > 0:
            cx, cy = cx + self.d * ax, cy + self.d * ay            # 박스 중심을 손가락 안쪽으로 d px
        self.src[side] = "yolo"
        return (side, int(round(cx)) + x0, int(round(cy)) + y0, base[3])


def resolve_min_conf(weights, given):
    """--min-conf 기본값: 학습 검증 데이터로 정한 값 (pipeline1204/choose_conf.py 가 가중치 옆 실행 폴더에 쓰는 min_conf.txt). 없으면 0.25 로 대체하고 경고."""
    if given is not None: return float(given), "명령줄"
    w = Path(weights)
    for c in (w.parent / "min_conf.txt", w.parent.parent / "min_conf.txt"):
        if c.exists():
            try: return float(c.read_text().split()[0]), str(c)
            except ValueError: pass
    return 0.25, "기본 대체값(학습 검증 데이터로 정한 min_conf.txt 를 못 찾음 — choose_conf.py 로 정하고 가중치 옆에 두거나 --min-conf 지정)"


class ShadowBaseline:
    """--tip yolo 로 돌 때 같은 프레임에서 기준선(배경차분 + d-이동 v3)을 함께 계산하는 그림자 판정. 소리에는 쓰이지 않고 로그의 baseline_part 열에만 기록된다.
    YOLO 쪽 배경차분 결과(raw 손끝)를 재사용하므로 배경차분을 한 번 더 돌리지 않는다. 판정 규칙·고정값은 본 판정과 같고(StreamRule/DualTracker, 속도 억제 포함) 손끝만 다르다."""
    def __init__(self, fps, rmap, dual):
        self.rmap = rmap; self.dual = dual; self.vmax = BASELINE["vmax_frac"] * rmap.length
        self.rule = StreamRule(fps); self.prev = None; self.tracker = DualTracker(fps, rmap) if dual else None

    def update(self, tips):
        """tips: {side: (side, x, y, area) 또는 None}. 반환: 판정 문자열 (단일 'LE', dual 'LE|X')"""
        if self.dual:
            act, _ = self.tracker.update_tips({sd: (None if tips.get(sd) is None else (tips[sd][1], tips[sd][2])) for sd in ("L", "R")})
            return "|".join(decision_str(act[sd]) for sd in ("L", "R"))
        cand = [t for t in tips.values() if t is not None]; tip = max(cand, key=lambda t: t[3]) if cand else None
        ratios = None; ok = False
        if tip is not None:
            ratios = self.rmap.ratios(tip[1], tip[2], BASELINE["k"]); ok = self.prev is not None and math.hypot(tip[1] - self.prev[0], tip[2] - self.prev[1]) <= self.vmax; self.prev = (tip[1], tip[2])
        else:
            self.prev = None
        return decision_str(self.rule.update(ratios, ok))


# ---------------- Pi 전력·온도 기록 (--power-log) ----------------
class PowerLogger:
    """작동 중 N초(기본 60초)마다 `vcgencmd pmic_read_adc` 와 `vcgencmd measure_temp` 를 CSV 로 남긴다 (별도 스레드라 판정 루프를 막지 않음).
    열: ts_s(프로그램 시작 후 초), epoch_s, temp_c, ext5v_v, pmic_rail_power_w_est, pmic_json
    pmic_rail_power_w_est = 같은 이름의 전류(X_A)×전압(X_V) 쌍의 합 — **추정** (보드 레일 합이지 벽 전원 전체 전력이 아님).
    vcgencmd 가 없으면(맥북 등) 빈 값으로 쓰고 한 번만 알린다."""
    def __init__(self, path, every=60.0, vcgencmd="vcgencmd"):
        import threading
        self.path = Path(path); self.every = float(every); self.cmd = vcgencmd; self.rows = []; self._stop = threading.Event(); self._warned = False
        self.path.parent.mkdir(parents=True, exist_ok=True); self.fh = open(self.path, "w", newline=""); self.w = csv.writer(self.fh)
        self.w.writerow(["ts_s", "epoch_s", "temp_c", "ext5v_v", "pmic_rail_power_w_est", "pmic_json"]); self.fh.flush()
        self.t0 = time.time(); self.th = threading.Thread(target=self._loop, daemon=True); self.th.start()

    @staticmethod
    def parse_pmic(text):
        """'NAME current(n)=0.123A' / 'NAME volt(n)=5.1V' 줄들 → ({이름: 값}, 합계 W 추정)"""
        import re
        vals = {}
        for m in re.finditer(r"^\s*(\S+)\s+(?:current|volt)\(\d+\)=(-?[0-9.]+)[AV]", text, re.M): vals[m.group(1)] = float(m.group(2))
        tot = 0.0
        for k, a in vals.items():
            if k.endswith("_A") and k[:-2] + "_V" in vals: tot += a * vals[k[:-2] + "_V"]
        return vals, tot

    @staticmethod
    def parse_temp(text):
        import re
        m = re.search(r"temp=(-?[0-9.]+)", text); return float(m.group(1)) if m else None

    def sample(self):
        import subprocess
        try:
            pm = subprocess.run([self.cmd, "pmic_read_adc"], capture_output=True, text=True, timeout=5).stdout
            tp = subprocess.run([self.cmd, "measure_temp"], capture_output=True, text=True, timeout=5).stdout
        except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as e:
            if not self._warned: print(f"[power] vcgencmd 실행 불가 ({e}) → 빈 값으로 기록", flush=True); self._warned = True
            pm = tp = ""
        vals, tot = self.parse_pmic(pm); temp = self.parse_temp(tp); now = time.time()
        row = [f"{now - self.t0:.1f}", f"{now:.3f}", "" if temp is None else temp, vals.get("EXT5V_V", ""), f"{tot:.4f}" if vals else "", json.dumps(vals)]
        self.w.writerow(row); self.fh.flush(); self.rows.append((temp, tot if vals else None))

    def _loop(self):
        self.sample()
        while not self._stop.wait(self.every): self.sample()

    def close(self):
        self._stop.set(); self.th.join(timeout=10); self.sample(); self.fh.close()
        t = [r[0] for r in self.rows if r[0] is not None]; pw = [r[1] for r in self.rows if r[1] is not None]
        return f"[power] 표본 {len(self.rows)}개 → {self.path} | 온도 °C " + (f"최소 {min(t):.1f} / 평균 {sum(t) / len(t):.1f} / 최대 {max(t):.1f}" if t else "없음") + " | 레일 합 전력 W(추정) " + (f"평균 {sum(pw) / len(pw):.2f} / 최대 {max(pw):.2f}" if pw else "없음")


# ---------------- 기준선 규칙 (스트리밍) ----------------
class StreamRule:
    """baseline/overlap_rule.detect_events 와 같은 진입 판정을 프레임 단위로 돌리는 버전.
    진입(판정 시작): 프레임 라벨 = 부위별 겹침 최대 >= θ (속도가 vmax 이하일 때만 인정)가 같은 부위로
    (진입 대기 entry 프레임을 뺀) T 프레임 이어질 때. 이 진입 판정은 기준선 고정값 그대로.

    유지 규칙 (실시간 전용, 12/1 Pi 두 번째 실행 후 수정; hold=True 가 기본):
      - 판정이 켜진 뒤 손끝이 같은 잎·같은 부위 안(위치 라벨 == 판정)에 있으면 속도 조건과 상관없이 유지.
      - 다른 부위 안에 있어도 X 로 가지 않고 판정을 유지하다가, 새 부위가 진입 조건을 채우면 X 를 거치지 않고 바로 전환.
      - X 로 풀리는 경우는 '부위 밖(위치 라벨 없음) 또는 손 없음'이 RELEASE_FRAMES 이상 이어질 때뿐. 다시 들어오면 새 이벤트.
    hold=False 는 12/1 첫 버전(속도 실패도 부위 밖으로 세고, 다른 부위로 가면 즉시 X) 재현용."""

    def __init__(self, fps, theta=BASELINE["theta"], T=BASELINE["T"], entry_s=BASELINE["entry_s"], release=RELEASE_FRAMES, hold=True):
        dt = 1.0 / fps
        self.theta = theta
        self.t_frames = int(math.ceil(T / dt - 1e-9))
        self.entry_frames = int(math.ceil(entry_s / dt - 1e-9))
        self.release = release; self.hold = hold
        self.run_key = None; self.run_len = 0; self.none_count = 0; self.active = None

    def update(self, ratios, speed_ok):
        pos = frame_region(ratios, self.theta) if ratios is not None else None     # 손끝 위치 라벨 (속도 무관)
        key = pos if speed_ok else None                                             # 진입에 쓰는 라벨 (속도 억제 적용)
        if not self.hold:
            return self._legacy(key)
        if self.active is not None and pos is not None:
            self.none_count = 0                                                     # 어떤 부위든 안에 있으면 풀림 카운트 없음
            if pos == self.active:
                self.run_key = None; self.run_len = 0                               # 같은 부위: 유지
                return self.active
        elif pos is None:
            self.none_count += 1
            if self.active is not None and self.none_count >= self.release:
                self.active = None
        if key is None:
            self.run_key = None; self.run_len = 0
        else:
            if key == self.run_key: self.run_len += 1
            else: self.run_key = key; self.run_len = 1
            if self.run_len - self.entry_frames >= self.t_frames:
                self.active = key                                                   # 새 부위 진입 조건 충족 → 바로 전환
        return self.active

    def _legacy(self, key):
        if key is None:
            self.none_count += 1; self.run_key = None; self.run_len = 0
            if self.active is not None and self.none_count >= self.release:
                self.active = None
        else:
            self.none_count = 0
            if key == self.active:
                self.run_key = key; self.run_len = 0
            else:
                if self.active is not None:
                    self.active = None
                if key == self.run_key: self.run_len += 1
                else: self.run_key = key; self.run_len = 1
                if self.run_len - self.entry_frames >= self.t_frames:
                    self.active = key
        return self.active


def decision_str(active):
    return "X" if active is None else active[0] + SEND[active[1]]   # 예 ("L","edge") -> "LE"


# ---------------- 입력 ----------------
class FileSource:
    def __init__(self, path):
        self.cap = cv2.VideoCapture(str(path)); self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
    def read(self):
        ok, im = self.cap.read(); return im if ok else None
    def close(self): self.cap.release()


class PiSource:
    """Raspberry Pi 5 + Camera Module 3 (Picamera2), 1280x720 30fps. 녹화 때와 같은 설정: 수동 초점 LensPosition 2.5, AWB 모드 indoor.
    (이 맥북에서는 시험 못 함.) 노출은 녹화 때처럼 자동. --colour-gains 를 주면 화이트밸런스를 그 값으로 고정, --lock-ae 를 주면 노출도 고정."""
    def __init__(self, lens_position=2.5, awb="indoor", colour_gains=None, lock_ae=False, warmup_s=2.0, rotate180=False):
        from picamera2 import Picamera2
        from libcamera import controls, Transform
        self.fps = 30.0; self.cam = Picamera2()
        ctl = {"FrameRate": 30.0, "AfMode": controls.AfModeEnum.Manual, "LensPosition": float(lens_position)}
        if colour_gains is not None:
            ctl.update({"AwbEnable": False, "ColourGains": tuple(colour_gains)})
        else:
            ctl.update({"AwbEnable": True, "AwbMode": getattr(controls.AwbModeEnum, awb.capitalize())})
        # 녹화(rpicam-vid --mode 2304:1296)와 같은 전체 화면 센서 모드를 강제하고 출력만 1280x720 으로 줄인다 (크롭 모드 방지)
        cfg = self.cam.create_video_configuration(main={"size": (1280, 720), "format": "RGB888"},
                                                  sensor={"output_size": (2304, 1296), "bit_depth": 10}, controls=ctl,
                                                  transform=Transform(hflip=1, vflip=1) if rotate180 else Transform())
        self.cam.configure(cfg)
        sc = self.cam.camera_configuration().get("sensor", {})
        print(f"[pi] 센서 모드 요청 2304x1296 → 설정된 센서: output_size={sc.get('output_size')} bit_depth={sc.get('bit_depth')} | 출력 main={self.cam.camera_configuration()['main']['size']}")
        self.cam.start(); time.sleep(warmup_s)
        md0 = self.cam.capture_metadata()
        print(f"[pi] 실제 ScalerCrop={md0.get('ScalerCrop')} (전체 화면이면 센서 전체 영역, 예 (0, 0, 2304, 1296)) | 센서 모드 목록 중 선택됨: {(self.cam.camera_configuration().get('raw') or {}).get('size')}")
        if sc.get("output_size") != (2304, 1296):
            print("[pi] 경고: 센서 모드가 2304x1296 이 아님 → 화면이 녹화와 다를 수 있음")
        if lock_ae:
            md = self.cam.capture_metadata()
            self.cam.set_controls({"AeEnable": False, "ExposureTime": int(md["ExposureTime"]), "AnalogueGain": float(md["AnalogueGain"])})
        print(f"[pi] LensPosition={lens_position} AWB={'고정 ' + str(tuple(colour_gains)) if colour_gains else awb} 노출={'고정' if lock_ae else '자동'} 180도회전={'켜짐' if rotate180 else '꺼짐'}")
    def read(self):
        return self.cam.capture_array()   # RGB888 은 메모리 순서가 BGR → OpenCV 와 호환
    def close(self): self.cam.stop()


# ---------------- 스냅샷 ----------------
COLORS = {"edge": (0, 0, 255), "vein": (0, 200, 0), "blade": (255, 120, 0)}   # BGR


class Snap:
    def __init__(self, rmap, outdir):
        self.dir = Path(outdir); self.dir.mkdir(parents=True, exist_ok=True); self.rmap = rmap
        self.ov = np.zeros(rmap.label.shape + (3,), np.uint8); self.any = np.zeros(rmap.label.shape, bool)
        for (side, reg), m in rmap.masks.items():
            self.ov[m] = COLORS[reg]; self.any |= m

    def save(self, name, im, tip, dec, lines=()):
        vis = im.copy()
        blend = (0.6 * im + 0.4 * self.ov).astype(np.uint8); vis[self.any] = blend[self.any]
        for side, (x0, y0, x1, y1) in ROI.items():
            cv2.rectangle(vis, (x0, y0), (x1, y1), (255, 255, 255), 1); cv2.putText(vis, side, (x0 + 4, y0 + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        if tip is not None:
            half = int(self.rmap.length * BASELINE["k"] / 2)
            cv2.rectangle(vis, (tip[1] - half, tip[2] - half), (tip[1] + half, tip[2] + half), (0, 255, 255), 1)
            cv2.circle(vis, (tip[1], tip[2]), 6, (0, 255, 255), -1)
        cv2.putText(vis, f"decision {dec}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 0, 255), 3)
        for i, t in enumerate(lines): cv2.putText(vis, t, (20, 75 + 28 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
        cv2.imwrite(str(self.dir / f"{name}.jpg"), vis)


# ---------------- 안내 스크립트 (--script) ----------------
SCRIPT_ORDER = [("L", "edge"), ("L", "vein"), ("L", "blade"), ("R", "edge"), ("R", "vein"), ("R", "blade")]
KOR = {"L": "왼쪽", "R": "오른쪽", "edge": "가장자리", "vein": "잎맥", "blade": "잎면"}
PRESS_S, REST_S, LEAD_S = 5.0, 3.0, 3.0   # 각 5초 누르기 + 3초 쉬기, 시작 전 3초 준비


class GuideScript:
    """정해진 순서로 '지금 누를 곳' 을 출력하고 그 순서를 정답(expected)으로 기록한다. 정답의 출처는 이 안내(사람이 실제로 누른 곳)."""
    def __init__(self, person):
        self.person = person; self.steps = []; t = LEAD_S
        for side, reg in SCRIPT_ORDER:
            self.steps.append((t, t + PRESS_S, side + SEND[reg], f"{KOR[side]} {KOR[reg]}")); t += PRESS_S + REST_S
        self.end = self.steps[-1][1]; self.shown = -1; self.rest_shown = -1; self.lead_shown = False
        self.frames = {s[2]: [] for s in self.steps}     # 부위 -> [(경과초, 판정)]
        self.rest = []

    def expected(self, t):
        for i, (a, b, code, _) in enumerate(self.steps):
            if a <= t < b: return i, code
        return None, ""

    def step(self, t, dec):
        i, code = self.expected(t)
        if i is not None:
            if i != self.shown:
                self.shown = i; print(f"\n>>> 지금 누를 곳: {self.steps[i][3]} ({code}) — {PRESS_S:.0f}초 <<<", flush=True)
            self.frames[code].append((t - self.steps[i][0], dec))
        else:
            if t >= LEAD_S:
                j = max(k for k, st in enumerate(self.steps) if st[1] <= t)
                if j != self.rest_shown:
                    self.rest_shown = j; print(f"--- 손을 떼세요 ({REST_S:.0f}초 쉬기) ---", flush=True)
                self.rest.append(dec)
            elif not self.lead_shown:
                self.lead_shown = True; print(f"[준비] {LEAD_S:.0f}초 뒤 시작합니다. 손은 빈 화면에 둡니다.", flush=True)
        return code

    def done(self, t): return t >= self.end

    def summary(self):
        lines = [f"[스크립트 결과] 사람={self.person or '(미지정)'} | 정답 = 안내 순서 (부위당 {PRESS_S:.0f}초 누르기)", "부위        프레임 정답률  첫 정답까지(초)  판정에 나온 값"]
        tot = ok = 0
        for a, b, code, name in self.steps:
            fr = self.frames[code]
            if not fr: continue
            n_ok = sum(d == code for _, d in fr); first = next((t for t, d in fr if d == code), None)
            seen = {}
            for _, d in fr: seen[d] = seen.get(d, 0) + 1
            lines.append(f"{name:10s}  {n_ok / len(fr):6.1%}  {'-' if first is None else f'{first:.2f}':>14}  " + ", ".join(f"{k}:{v}" for k, v in sorted(seen.items(), key=lambda kv: -kv[1])))
            tot += len(fr); ok += n_ok
        if tot: lines.append(f"전체        {ok / tot:6.1%}  ({ok}/{tot} 프레임)")
        if self.rest: lines.append(f"쉬는 구간에서 X 가 아닌 프레임 {sum(d != 'X' for d in self.rest)}/{len(self.rest)} (누르기 직후 떼는 순간 포함)")
        return "\n".join(lines)


# ---------------- 두 잎 따로 판정 (--dual, UNO v5 dual 프로토콜: docs/PI-PROTOCOL-v2.md) ----------------
class DualTracker:
    """왼쪽·오른쪽 잎을 각각 따로 판정한다. 잎마다 손끝을 따로 찾고(해당 ROI 안에서만), 잎마다 StreamRule 을 따로 둔다.
    판정 규칙·고정값(θ, T, k, 억제 3종, 유지 규칙)은 단일 모드와 같다. 겹침은 그 잎의 세 부위만 비교한다."""
    def __init__(self, fps, rmap, finder=None):
        self.rmap = rmap; self.finder = finder
        self.rules = {s: StreamRule(fps) for s in ("L", "R")}
        self.prev = {"L": None, "R": None}
        self.vmax = BASELINE["vmax_frac"] * rmap.length

    def update_tips(self, tips):
        """tips: {"L": (x, y) 또는 None, "R": ...}. 반환: {"L": active 또는 None, "R": ...}, 잎별 진단 dict."""
        out = {}; diag = {}
        for side in ("L", "R"):
            t = tips.get(side)
            if t is None:
                self.prev[side] = None
                out[side] = self.rules[side].update(None, False); diag[side] = dict(region="-", maxr=0.0, ok=False)
                continue
            x, y = t
            ratios = self.rmap.ratios_side(x, y, BASELINE["k"], side)
            pv = self.prev[side]
            ok = pv is not None and math.hypot(x - pv[0], y - pv[1]) <= self.vmax
            key = frame_region(ratios, BASELINE["theta"])
            self.prev[side] = (x, y)
            out[side] = self.rules[side].update(ratios, ok)
            diag[side] = dict(region="-" if key is None else key[0] + SEND[key[1]], maxr=max(ratios.values()), ok=ok)
        return out, diag

    def update(self, frame):
        raw = {s: self.finder.find_side(frame, s) for s in ("L", "R")}
        actives, diag = self.update_tips({s: (None if r is None else (r[1], r[2])) for s, r in raw.items()})
        return raw, actives, diag


def state_line(actives):
    """UNO v5 dual 프로토콜: STATE,<왼쪽 X/LE/LV/LB>,<오른쪽 X/RE/RV/RB> (한 줄 = 전체 상태 스냅샷)."""
    return "STATE," + ",".join(decision_str(actives[s]) for s in ("L", "R"))


# ---------------- 소리엽서 수신 (UNO v5 → Pi) ----------------
VALID_CODES = {"L": {0, 1, 21, 22, 23}, "R": {0, 2, 31, 32, 33}}


def upload_postcard(record, path):
    """자리만 있음. 엽서 사이트 API 가 나오면 여기서 업로드(재시도·test/live 구분 포함)를 구현한다. 지금은 아무것도 하지 않고 False.
    카메라 판정 루프를 막지 않도록, 구현할 때는 큐/별도 스레드로 처리할 것."""
    return False


class PostcardReceiver:
    """UNO 가 녹음 종료 때 보내는 블록을 줄 단위로 받아, 세션·이벤트 개수가 맞는 완성 블록만 JSON 으로 저장한다.
        REC_START,2,<session>,<arduino_ms>
        POSTCARD_BEGIN,2,<session>,<duration_ms>,<count> / EV,<t_ms>,<left_code>,<right_code> × count / POSTCARD_END,<session>,<count>
    블록 사이에 낀 다른 줄(LOG 등)은 무시한다. 형식·세션·개수가 어긋나거나 중간에 끊긴 블록은 버리고 self.rejected 에 이유를 남긴다.
    같은 세션·같은 내용이 다시 오면(GET_POSTCARD 재전송 등) 저장하지 않는다 (self.duplicates)."""
    def __init__(self, out_dir, uploader=upload_postcard, wall=time.time, mode="test", device_id="leafscore-pi-01", reduce_motion=False):
        assert mode in ("test", "live")
        self.mode = mode; self.device_id = device_id; self.reduce_motion = reduce_motion
        self.dir = Path(out_dir) / mode; self.uploader = uploader; self.wall = wall
        self.rec = None; self.cur = None
        self.saved = []; self.rejected = []; self.duplicates = 0; self._seen = set()

    def _reject(self, why):
        self.rejected.append(why); self.cur = None
        return "reject:" + why

    @staticmethod
    def _ints(parts):
        try:
            return [int(p) for p in parts]
        except ValueError:
            return None

    def feed(self, line, pi_ts=None):
        """한 줄을 먹인다. 완성 블록이 저장되면 저장 경로(Path)를, 아니면 None 또는 상태 문자열을 돌려준다."""
        f = line.strip().split(",")
        tag = f[0]
        if line.startswith("CALIBRATING:"):
            self.rec = None; self.cur = None; self._seen.clear()
            return None
        if tag == "REC_START":
            v = self._ints(f[1:4])
            if v and len(f) == 4 and v[0] == 2:
                if not self.rec or (self.rec["session"], self.rec["arduino_ms"]) != (v[1], v[2]):
                    self.rec = dict(session=v[1], arduino_ms=v[2], pi_ts=pi_ts, uuid=str(uuid.uuid4()), started_at=datetime.fromtimestamp(self.wall()).astimezone().isoformat())
            return None
        if tag == "POSTCARD_BEGIN":
            if self.cur is not None:
                self._reject("이전 블록이 END 없이 끊김")
            v = self._ints(f[1:5])
            if v is None or len(f) != 5 or v[0] != 2 or not 0 < v[2] <= 120000 or not 1 <= v[3] <= 80 or not 0 <= v[1] <= 4294967295:
                return self._reject(f"BEGIN 형식/버전 이상: {line.strip()[:60]}")
            self.cur = dict(session=v[1], duration_ms=v[2], count=v[3], events=[], bad=None, pi_ts=pi_ts)
            return None
        if tag == "EV" and self.cur is not None:
            v = self._ints(f[1:4])
            c = self.cur
            if v is None or len(f) != 4:
                c["bad"] = c["bad"] or f"EV 형식 이상: {line.strip()[:40]}"; return None
            t, l, r = v
            if len(c["events"]) >= c["count"]:
                return self._reject("EV exceeds expected count")
            if t < 0:
                c["bad"] = c["bad"] or "negative event time"
            if l not in VALID_CODES["L"] or r not in VALID_CODES["R"]:
                c["bad"] = c["bad"] or f"소리 코드 이상 L={l} R={r}"
            elif c["events"] and t < c["events"][-1]["t_ms"]:
                c["bad"] = c["bad"] or "EV 시간 역행"
            elif t > c["duration_ms"]:
                c["bad"] = c["bad"] or "EV 시간이 duration 초과"
            c["events"].append(dict(t_ms=t, left=l, right=r))
            return None
        if tag == "POSTCARD_END" and self.cur is not None:
            v = self._ints(f[1:3]); c = self.cur
            if v is None or len(f) != 3:
                return self._reject("END 형식 이상")
            if c["bad"]:
                return self._reject(c["bad"])
            if v[0] != c["session"]:
                return self._reject(f"세션 불일치 BEGIN={c['session']} END={v[0]}")
            if not (v[1] == c["count"] == len(c["events"])):
                return self._reject(f"개수 불일치 BEGIN={c['count']} EV={len(c['events'])} END={v[1]}")
            if not c["events"] or c["events"][0] != dict(t_ms=0, left=0, right=0):
                return self._reject("missing initial silence")
            self.cur = None
            key = ((self.rec or {}).get("uuid"), c["session"], c["duration_ms"], tuple((e["t_ms"], e["left"], e["right"]) for e in c["events"]))
            if key in self._seen:
                self.duplicates += 1; return "duplicate"
            try:
                path = self._save(c)
            except OSError as e:
                return self._reject("save failed: " + str(e))
            self._seen.add(key)
            return path
        return None

    def _save(self, c):
        now = datetime.fromtimestamp(self.wall()).astimezone()
        matching = self.rec if self.rec and self.rec["session"] == c["session"] else None
        uid = matching["uuid"] if matching else str(uuid.uuid4())
        rec = dict(uuid=uid, protocol=2, saved_at=now.isoformat(timespec="seconds"), session=c["session"], duration_ms=c["duration_ms"],
                   event_count=c["count"], events=c["events"], rec_start=self.rec if self.rec and self.rec["session"] == c["session"] else None,
                   mode=self.mode, device_id=self.device_id, started_at=matching["started_at"] if matching else None,
                   playback_preferences={"reduce_motion": self.reduce_motion},
                   note="commanded sound states, not raw contacts or microphone recording")
        self.dir.mkdir(parents=True, exist_ok=True)
        path = self.dir / f"{uid}.json"
        if path.exists():
            old = json.loads(path.read_text())
            if old["events"] == rec["events"] and old["duration_ms"] == rec["duration_ms"]:
                return path
            raise OSError("session UUID conflict; original preserved")
        tmp = path.with_suffix(".tmp"); tmp.write_text(json.dumps(rec, ensure_ascii=False, indent=1)); tmp.replace(path)
        self.saved.append(path)
        try:
            self.uploader(rec, path)
        except Exception as e:   # 업로드 실패가 판정 루프를 막으면 안 됨
            print(f"[postcard] 업로드 훅 오류(무시): {e}", flush=True)
        return path


# ---------------- 메인 ----------------
def run(args, quiet=False):
    if getattr(args,"postcard_audio",False) and not (args.serial and (getattr(args,"dual",False) or getattr(args,"postcards_dir",None))):
        raise ValueError("--postcard-audio requires --serial and --dual (or --postcards-dir)")
    if args.source == "pi":
        src = PiSource(args.lens_position, args.awb, args.colour_gains, args.lock_ae, rotate180=args.rotate180)
    else:
        src = FileSource(args.source)
    fps = src.fps
    # 배경 학습
    if args.bg_from:
        cap = cv2.VideoCapture(str(args.bg_from)); bg = []; i = 0
        while True:
            ok, im = cap.read()
            if not ok: break
            if i % 4 == 0: bg.append(im)
            i += 1
        cap.release()
    else:
        bg = []
        if not quiet: print(f"[bg] 빈 화면 {args.bg_seconds}초 학습 중 (손을 치우세요)")
        for _ in range(int(args.bg_seconds * fps)):
            im = src.read()
            if im is None: break
            bg.append(im)
    if getattr(args, "tip", "bg") == "yolo":
        if not getattr(args, "weights", None): sys.exit("--tip yolo 에는 --weights <best.pt 또는 *_ncnn_model 폴더> 가 필요합니다")
        min_conf, mc_src = resolve_min_conf(args.weights, getattr(args, "min_conf", None))
        finder = YoloGatedFinder(bg, args.weights, imgsz=args.yolo_imgsz, conf=args.yolo_conf, device=args.yolo_device, fallback=args.yolo_fallback, min_conf=min_conf)
        if not quiet: print(f"[tip] YOLO ({args.weights}) imgsz={args.yolo_imgsz} device={args.yolo_device} 박스 없음 처리={args.yolo_fallback} | min-conf={min_conf} ({mc_src}), 게이트 방식={args.gate_mode}: 배경차분으로 손이 있는 잎만 골라 그 잎에만 실행")
    else:
        finder = TipFinder(bg)
    rmap = RegionMap(args.regions)
    rule = StreamRule(fps)
    vmax = BASELINE["vmax_frac"] * rmap.length
    dual = bool(getattr(args, "dual", False))
    tip_shift = float(getattr(args, "tip_shift", 0.0) or 0.0)
    if tip_shift > 0:
        finder.d = tip_shift * rmap.length     # 기준선 v3: 손끝을 잎 길이 × 비율만큼 손가락 안쪽으로 이동 (기본 꺼짐)
        if not quiet: print(f"[tip-shift] 손끝 이동 {tip_shift} × 잎 길이 {rmap.length:.1f}px = {finder.d:.2f}px")
    tracker = DualTracker(fps, rmap, finder) if dual else None
    yolo_mode = isinstance(finder, YoloGatedFinder)
    shadow = ShadowBaseline(fps, rmap, dual) if yolo_mode else None          # --tip yolo 일 때 기준선(v3)을 같이 계산해 로그에 나란히 남김 (소리에는 안 씀)
    base_d = float(getattr(args, "baseline_shift", 0.04)) * rmap.length if yolo_mode else 0.0
    power = PowerLogger(args.power_log, getattr(args, "power_every", 60.0)) if getattr(args, "power_log", None) else None
    run_limit = float(getattr(args, "run_minutes", 0) or 0) * 60.0
    ser = None
    if args.serial:
        import serial
        ser = serial.Serial(args.serial, args.baud, timeout=0)
    # 아두이노 로그 (LOG,…/CAM,… 줄)를 Pi 시각과 함께 저장. 판정 규칙과 무관.
    alog = None; afh = None; abuf = b""
    if args.arduino_log:
        if ser is None: sys.exit("--arduino-log 는 --serial 과 함께 써야 합니다")
        apath = Path(args.arduino_log if args.arduino_log != "auto" else
                     (str(Path(args.log).with_name(Path(args.log).stem + "_arduino.csv")) if args.log else str(ROOT / "outputs/realtime/arduino.csv")))
        apath.parent.mkdir(parents=True, exist_ok=True)
        afh = open(apath, "w", newline=""); alog = csv.writer(afh)
        alog.writerow(["pi_ts_s", "line"])
        print(f"[arduino-log] {apath}")
    audio_worker = None; audio_log = None
    pc = None   # 소리엽서 수신 (--dual 이거나 --postcards-dir 를 줬을 때, 시리얼이 있을 때만)
    if ser is not None and (dual or getattr(args, "postcards_dir", None)):
        pc = PostcardReceiver(getattr(args, "postcards_dir", None) or ROOT / "outputs/postcards",
                              mode=getattr(args,"postcard_mode","test"), device_id=getattr(args,"device_id","leafscore-pi-01"),
                              reduce_motion=getattr(args,"postcard_reduce_motion",False))
        print(f"[postcard] 완성 블록을 {pc.dir} 에 저장")
        if getattr(args,"postcard_audio",False):
            pc.dir.mkdir(parents=True,exist_ok=True)
            audio_log = open(pc.dir / "audio-worker.log", "a")
            env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
            try:
                audio_worker = subprocess.Popen([sys.executable, str(Path(__file__).with_name("postcard_worker.py")),
                    "--input",str(pc.dir),"--output",str(pc.dir / "generated"),
                    "--sounds",str(args.postcard_sounds)], stdout=audio_log,stderr=subprocess.STDOUT,env=env)
                print("[postcard] audio worker started; see audio-worker.log")
            except OSError as e:
                print(f"[postcard] worker unavailable; raw records retained: {e}")
                audio_log.close(); audio_log = None
    log = None; fh = None
    if args.log:
        Path(args.log).parent.mkdir(parents=True, exist_ok=True)
        fh = open(args.log, "w", newline=""); log = csv.writer(fh)
        log.writerow(["ts_s", "frame", "hand_found", "tip_x", "tip_y", "region", "decision", "sent", "proc_ms", "person", "expected"] +
                     (["tipL_x", "tipL_y", "tipR_x", "tipR_y", "decL", "decR"] if dual else []) +
                     (["tip_src", "model_part", "model_conf", "baseline_part", "sent_label", "gated", "serial_ok"] if yolo_mode else []))   # 열 정의: docs/loop_log_columns.md
    guide = GuideScript(args.person) if args.script else None
    snap = Snap(rmap, args.snap_dir) if args.snapshot else None
    if snap is not None:
        cv2.imwrite(str(snap.dir / "bg_ref.jpg"), finder.ref)
    last_x_snap = -1e9; last_verbose = -1e9; last_hb = -1e9
    ser_err = [False]
    def swrite(txt):
        """시리얼 쓰기. 성공 1, 실패 0 (예외로 루프가 죽지 않게 하고 처음 한 번만 알림)."""
        try:
            ser.write(txt.encode()); return 1
        except Exception as e:
            if not ser_err[0]: print(f"[serial] 쓰기 실패: {e}", flush=True); ser_err[0] = True
            return 0
    t0 = time.perf_counter(); prev = None; last_dec = "X|X" if dual else "X"; n = 0; procs = []; changes = []
    win_t = t0; win_n = 0; win_ms = []
    try:
        while True:
            im = src.read()
            if im is None: break
            ts = time.perf_counter()
            if ser is not None and (alog is not None or pc is not None):
                abuf += ser.read(4096)
                while b"\n" in abuf:
                    ln, abuf = abuf.split(b"\n", 1)
                    ln = ln.decode("ascii", "replace").strip()
                    if alog is not None and ln.startswith(("LOG,", "CAM,", "LOG2,", "CAM2,")):
                        alog.writerow([f"{ts - t0:.3f}", ln])
                    if pc is not None:
                        res = pc.feed(ln, ts - t0)
                        if isinstance(res, Path): print(f"[postcard] 저장 {res}", flush=True)
                        elif res: print(f"[postcard] {res}", flush=True)
            ratios = None; ok_speed = False; region_txt = "-"; maxr = 0.0; dual_raw = None
            if dual:
                dual_raw, actives, diag = tracker.update(im)
                cand = [r for r in dual_raw.values() if r is not None]
                tip = max(cand, key=lambda r: r[3]) if cand else None     # 화면 표시·스냅샷·verbose 용 대표 손끝 (면적 큰 쪽)
                if tip is not None:
                    dg = diag[tip[0]]; region_txt = dg["region"]; maxr = dg["maxr"]; ok_speed = dg["ok"]
                model_dec = "|".join(decision_str(actives[sd]) for sd in ("L", "R"))
                if yolo_mode and args.gate_mode == "immediate":
                    actives = {sd: (None if finder.gated[sd] else actives[sd]) for sd in ("L", "R")}     # 확신도 미달 잎은 이 프레임 X(무음)
                dec = "|".join(decision_str(actives[sd]) for sd in ("L", "R")); payload = state_line(actives)
            else:
                tip = finder.find(im)
                if tip is not None:
                    _, x, y, _ = tip
                    ratios = rmap.ratios(x, y, BASELINE["k"])
                    ok_speed = prev is not None and math.hypot(x - prev[0], y - prev[1]) <= vmax
                    key = frame_region(ratios, BASELINE["theta"]); maxr = max(ratios.values())
                    region_txt = "-" if key is None else key[0] + SEND[key[1]]
                    prev = (x, y)
                else:
                    prev = None
                active = rule.update(ratios, ok_speed)
                dec = decision_str(active); payload = dec; model_dec = dec
                if yolo_mode and args.gate_mode == "immediate" and any(finder.gated.values()):
                    dec = "X"; payload = "X"                                                              # 확신도 미달 → 이 프레임 X(무음)
            gated_any = int(yolo_mode and any(finder.gated.values())); serial_ok = ""
            base_dec = shadow.update({sd: finder.baseline_tip(sd, base_d) for sd in ROI}) if yolo_mode else ""
            sent = 0; last_dec_prev = last_dec
            if dec != last_dec:
                changes.append((n, dec))
                if not quiet: print(f"[{n/fps:6.2f}s f{n}] 판정 {last_dec} -> {dec}")
                if ser is not None:
                    serial_ok = swrite(payload + "\n"); sent = 1; last_hb = ts
                last_dec = dec
            elif ser is not None and args.heartbeat > 0 and ts - last_hb >= args.heartbeat:
                serial_ok = swrite(payload + "\n"); last_hb = ts   # 생존 신호: 같은 판정/상태를 다시 보냄 (판정 규칙 아님, sent 열에는 안 셈)
            ms = (time.perf_counter() - ts) * 1000; procs.append(ms)
            if guide:
                gt = n / fps if args.source != "pi" else ts - t0
                gdec = dec
                if dual:   # 안내 스크립트는 지금 누르는 쪽 잎의 판정으로 채점
                    exp_code = guide.expected(gt)[1]
                    gdec = dec.split("|")[0 if exp_code.startswith("L") else 1] if exp_code else dec.replace("X", "").strip("|") or "X"
                expected = guide.step(gt, gdec)
            else:
                expected = ""
            if snap is not None:
                info = [f"f{n} t={n / fps:.1f}s tip={None if tip is None else (tip[1], tip[2])} region={region_txt} max_overlap={maxr:.2f} speed_ok={int(ok_speed)}"]
                if n == 0:
                    snap.save("000_start", im, tip, dec, info)
                if dec != last_dec_prev:
                    snap.save(f"chg_f{n:04d}_{last_dec_prev}_to_{dec}", im, tip, dec, info)
                elif tip is not None and dec == "X" and ts - last_x_snap >= 1.0:   # 손끝은 ROI 안에서 잡혔는데 판정이 X (원인 확인용, 초당 1장)
                    why = "tip_outside_regions" if region_txt == "-" and maxr == 0.0 else ("overlap<theta" if region_txt == "-" else ("speed_too_fast" if not ok_speed else "waiting_entry_or_T"))
                    snap.save(f"xcase_f{n:04d}_{why}", im, tip, dec, info + [f"reason: {why}"]); last_x_snap = ts
            if args.verbose and ts - last_verbose >= 1.0:
                print(f"[{ts - t0:6.1f}s f{n}] 손끝={'없음' if tip is None else (tip[1], tip[2])} 부위={region_txt} 판정={dec} 최대겹침={maxr:.2f} 속도OK={int(ok_speed)} ({ms:.1f} ms)", flush=True); last_verbose = ts
            if log:
                row = [f"{ts - t0:.3f}", n, int(tip is not None), "" if tip is None else tip[1], "" if tip is None else tip[2], region_txt, dec, sent, f"{ms:.2f}", args.person or "", expected]
                if dual:
                    for sd in ("L", "R"):
                        r_ = dual_raw[sd]; row += ["", ""] if r_ is None else [r_[1], r_[2]]
                    row += dec.split("|")
                if yolo_mode:
                    if dual:
                        src_txt = ",".join(f"{sd}={finder.src[sd]}" for sd in ("L", "R")); conf_txt = ",".join(f"{sd}={'' if finder.conf[sd] is None else round(finder.conf[sd], 3)}" for sd in ("L", "R"))
                    else:
                        tsd = tip[0] if tip is not None else next((sd for sd in ROI if finder.src[sd] != "none"), None)
                        src_txt = finder.src[tsd] if tsd else "none"; conf_txt = "" if (tsd is None or finder.conf[tsd] is None) else round(finder.conf[tsd], 3)
                    row += [src_txt, model_dec, conf_txt, base_dec, payload, gated_any, serial_ok]
                log.writerow(row)
            if args.show:
                vis = im.copy()
                if tip: cv2.circle(vis, (tip[1], tip[2]), 8, (0, 255, 255), -1)
                cv2.putText(vis, f"{dec}  {ms:.1f}ms", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
                cv2.imshow("leafscore", vis)
                if cv2.waitKey(1) == 27: break
            n += 1; win_n += 1; win_ms.append(ms)
            if guide and guide.done(n / fps if args.source != "pi" else ts - t0): break
            if run_limit and time.perf_counter() - t0 >= run_limit: print(f"[끝] --run-minutes {run_limit / 60:g} 도달"); break
            now = time.perf_counter()
            if args.stats_every and now - win_t >= args.stats_every:
                if not quiet:
                    print(f"[통계 {now - t0:6.1f}s] 처리 평균 {np.mean(win_ms):.1f} ms (p95 {np.percentile(win_ms, 95):.1f}) | 실제 fps {win_n / (now - win_t):.1f} | 판정 {last_dec}", flush=True)
                win_t = now; win_n = 0; win_ms = []
    finally:
        if audio_worker is not None:
            audio_worker.terminate()
            try: audio_worker.wait(timeout=3)
            except subprocess.TimeoutExpired: audio_worker.kill(); audio_worker.wait()
        if audio_log: audio_log.close()
        src.close()
        if fh: fh.close()
        if afh: afh.close()
        if ser:
            swrite("STATE,X,X\n" if dual else "X\n"); ser.close()
        if power is not None: print(power.close(), flush=True)
        if args.show: cv2.destroyAllWindows()
    if not quiet and hasattr(finder, "n_yolo"):
        print(f"[tip yolo] 프레임 {n}개 중 YOLO 실행 {finder.n_yolo}회 (손이 있는 잎에만), 그중 박스 없음 {finder.n_nobox}회, 확신도 미달(gated) {finder.n_gated}회")
    if guide: print("\n" + guide.summary())
    return {"frames": n, "mean_ms": float(np.mean(procs)) if procs else float("nan"), "p95_ms": float(np.percentile(procs, 95)) if procs else float("nan"), "changes": changes, "fps": fps}


def parse(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", required=True, help="'pi' (Picamera2) 또는 mp4 파일 경로")
    ap.add_argument("--regions", default=str(ROOT / "data/processed/regions_pi/pi_empty01"), help="부위 지도 접두 경로 (<접두>__label.npy 등)")
    ap.add_argument("--bg-from", default=None, help="배경을 이 mp4(빈 화면)에서 학습. 없으면 입력의 처음 --bg-seconds 초 사용")
    ap.add_argument("--bg-seconds", type=float, default=3.0)
    ap.add_argument("--serial", default=None, help="시리얼 포트 (예 /dev/ttyACM0). 없으면 화면 출력만")
    ap.add_argument("--heartbeat", type=float, default=0.5, help="시리얼: 판정이 안 바뀌어도 이 초마다 현재 판정을 다시 보냄 (아두이노가 2초 안에 글자가 없으면 전극으로 되돌아가므로 필요). 0 이면 바뀔 때만")
    ap.add_argument("--dual", action="store_true", help="왼쪽·오른쪽 잎을 각각 따로 판정해 'STATE,<L>,<R>' 로 보냄 (UNO v5 dual, docs/PI-PROTOCOL-v2.md). 잎마다 손끝·StreamRule 따로, 규칙·고정값은 같음. 변화 즉시 + --heartbeat 초마다. 소리엽서 블록 수신·저장도 켜짐. 기본 꺼짐")
    ap.add_argument("--postcards-dir", default=None, help="UNO 소리엽서(REC_START/POSTCARD_*) 완성 블록을 저장할 폴더 (--dual 이면 기본 outputs/postcards, --serial 필요)")
    ap.add_argument("--postcard-audio", action="store_true", help="Generate postcard WAV in a separate worker; requires --serial and --dual or --postcards-dir")
    ap.add_argument("--postcard-mode", choices=["test","live"], default="test")
    ap.add_argument("--device-id", default="leafscore-pi-01")
    ap.add_argument("--postcard-sounds", default=str(ROOT / "sounds"))
    ap.add_argument("--postcard-reduce-motion", action="store_true")
    ap.add_argument("--tip", choices=["bg", "yolo"], default="bg", help="손끝 찾는 방법. bg = 배경차분 (기본, 지금 동작 그대로). yolo = 배경차분으로 손이 있는 잎만 골라 그 잎 ROI 에만 YOLO(손톱 박스) 실행, 박스 중심을 손끝으로 사용 (--tip-shift 로 손가락 안쪽 d-이동)")
    ap.add_argument("--weights", default=None, help="--tip yolo: 가중치 (.pt, 또는 NCNN 변환 폴더 예 best_ncnn_model)")
    ap.add_argument("--yolo-imgsz", type=int, default=320, help="--tip yolo: ROI 크롭을 넣는 입력 크기 (학습 때와 같게)")
    ap.add_argument("--yolo-conf", type=float, default=0.05, help="--tip yolo: YOLO 후처리 바닥값 (너무 낮은 박스를 버림). 소리를 낼지는 --min-conf 가 정한다")
    ap.add_argument("--min-conf", type=float, default=None, help="--tip yolo: 확신도 기준. 가장 높은 박스가 이보다 낮으면 그 프레임은 X(무음)로 처리하고 로그에 gated=1. 기본값 = 가중치 옆 min_conf.txt (pipeline1204/choose_conf.py 가 학습 검증 데이터로만 정함), 없으면 0.25 + 경고")
    ap.add_argument("--gate-mode", choices=["immediate", "rule"], default="immediate", help="--tip yolo: immediate = 확신도 미달 프레임의 보낸 판정을 바로 X 로 (기본), rule = 그 잎을 손 없음으로만 보고 StreamRule 의 해제 규칙(5프레임)에 맡김")
    ap.add_argument("--baseline-shift", type=float, default=0.04, help="--tip yolo 의 그림자 기준선(v3)의 손끝 이동 비율 (잎 길이 × 값, 분석 기본값 0.04)")
    ap.add_argument("--power-log", default=None, metavar="CSV", help="Pi 전력·온도 기록: --power-every 초마다(기본 60) vcgencmd pmic_read_adc 와 measure_temp 를 이 CSV 에 남김 (vcgencmd 없으면 빈 값)")
    ap.add_argument("--power-every", type=float, default=60.0, help="--power-log 간격(초)")
    ap.add_argument("--run-minutes", type=float, default=0.0, help="이 분이 지나면 자동 종료 (60분 시험용). 0 = 끝까지")
    ap.add_argument("--yolo-device", default="cpu", help="--tip yolo: ultralytics device (Pi 는 cpu, 맥은 cpu/mps)")
    ap.add_argument("--yolo-fallback", choices=["none", "bg"], default="none", help="--tip yolo: 손은 있는데 YOLO 박스가 없을 때. none = 그 잎은 손 없음, bg = 배경차분 손끝 사용")
    ap.add_argument("--tip-shift", type=float, default=0.0, metavar="FRAC", help="기준선 v3: 손끝을 손가락 축 따라 (FRAC × 잎 길이) px 안쪽으로 옮긴 뒤 지도를 읽음. 분석 기본값 0.04. 기본 0 = 끔")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--arduino-log", nargs="?", const="auto", default=None, metavar="PATH", help="아두이노가 보내는 LOG,…/CAM,… 줄을 Pi 시각(pi_ts_s, --log 의 ts_s 와 같은 기준)과 함께 CSV 로 저장. 경로 생략 시 --log 와 같은 폴더의 <로그이름>_arduino.csv. --serial 필요")
    ap.add_argument("--log", default=None, help="프레임별 로그 CSV 경로")
    ap.add_argument("--show", action="store_true", help="화면 창 표시")
    ap.add_argument("--lens-position", type=float, default=2.5, help="Pi: 수동 초점 값(디옵터), 녹화 때 값 2.5")
    ap.add_argument("--awb", default="indoor", help="Pi: AWB 모드 (auto/tungsten/fluorescent/indoor/daylight/cloudy), 녹화 때 indoor")
    ap.add_argument("--colour-gains", type=float, nargs=2, default=None, metavar=("R", "B"), help="Pi: 화이트밸런스를 이 값으로 고정 (주면 --awb 무시)")
    ap.add_argument("--rotate180", action="store_true", help="Pi: 카메라를 거꾸로 달았을 때 화면을 180도 돌림 (rec.sh 의 --hflip --vflip 과 같은 방향). 지도도 같은 방향 영상으로 만들어야 함")
    ap.add_argument("--lock-ae", action="store_true", help="Pi: 워밍업 뒤 노출·게인도 고정 (기본은 녹화 때처럼 자동)")
    ap.add_argument("--script", action="store_true", help="'지금 누를 곳: 왼쪽 잎면' 안내를 순서대로 출력(부위당 5초 누르기 + 3초 쉬기, 6부위 1회). 그 순서를 정답으로 로그(expected 열)에 기록하고 끝에 부위별 정답률 출력")
    ap.add_argument("--person", default=None, help="로그에 남길 사람 이름 (person 열, 스크립트 결과에도 표시)")
    ap.add_argument("--snapshot", action="store_true", help="시작 1장 + 판정이 바뀔 때마다 + (손끝은 잡혔는데 판정 X 일 때 초당 1장) 부위 지도·ROI·손끝·판정을 그려 저장")
    ap.add_argument("--snap-dir", default=str(ROOT / "outputs/realtime/snap"), help="--snapshot 저장 폴더")
    ap.add_argument("--verbose", action="store_true", help="1초마다 손끝 좌표 / 부위 / 판정 한 줄 출력")
    ap.add_argument("--stats-every", type=float, default=10.0, help="처리 시간·fps 를 이 초마다 출력 (0 이면 끔)")
    return ap.parse_args(argv)


if __name__ == "__main__":
    a = parse()
    print("[기준선 고정값]", BASELINE, "| 피부색", SKIN, "| ROI", ROI)
    r = run(a)
    print(f"[끝] 프레임 {r['frames']}, 평균 처리 {r['mean_ms']:.2f} ms (p95 {r['p95_ms']:.2f} ms)")
