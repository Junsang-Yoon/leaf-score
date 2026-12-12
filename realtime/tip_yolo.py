"""학습한 YOLO 손끝 모델을 leafscore_rt.TipFinder 자리에 그대로 끼우는 클래스 (연결은 PM 결정, leafscore_rt.py 수정 없음).

    from tip_yolo import YoloTipFinder
    finder = YoloTipFinder(bg_frames, weights="model/fingertip_runs/<이름>/weights/best.pt")   # TipFinder(bg) 대신
    tip = finder.find(frame)      # (side, x, y, area) 또는 None — TipFinder 와 같은 형식. area 자리 = 신뢰도×1000

- 입력: leafscore_rt.ROI 두 곳을 잘라 imgsz(기본 320)로 추론 (bench_yolo_pi.py 와 같은 조건). 두 ROI 중 신뢰도 높은 박스 1개.
- 박스 중심 = 손끝 접촉점 (라벨 규칙서: 손톱 앞끝이 아니라 잎에 닿는 점). 그래서 d-이동은 필요 없음 (shift_px 기본 0).
- bg_frames 는 받기만 하고 안 씀 (인터페이스 맞춤용). 배경 학습이 필요 없다는 게 배경차분 대비 장점.
- conf 문턱은 val 세트에서만 고를 것 (기본 0.25 = ultralytics 기본값).
"""
import numpy as np
import leafscore_rt as rt


class YoloTipFinder:
    def __init__(self, bg_frames=None, weights="yolo11n.pt", imgsz=320, conf=0.25, device="cpu"):
        from ultralytics import YOLO, settings
        settings.update({"sync": False})
        self.model = YOLO(str(weights)); self.imgsz, self.conf, self.device = imgsz, conf, device
        self.last_conf = None

    def find(self, frame):
        best = None
        for side, (x0, y0, x1, y1) in rt.ROI.items():
            crop = np.ascontiguousarray(frame[y0:y1, x0:x1])
            r = self.model.predict(crop, imgsz=self.imgsz, conf=self.conf, device=self.device, verbose=False)[0]
            if r.boxes is None or len(r.boxes) == 0: continue
            i = int(r.boxes.conf.argmax()); c = float(r.boxes.conf[i])
            bx = r.boxes.xywh[i].tolist()
            cand = (side, int(round(bx[0])) + x0, int(round(bx[1])) + y0, int(c * 1000))
            if best is None or cand[3] > best[3]: best = cand
        self.last_conf = None if best is None else best[3] / 1000
        return best
