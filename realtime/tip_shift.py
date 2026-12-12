"""v2 + d-이동을 실시간에 쓰기 위한 TipFinder 대체 (leafscore_rt.py 는 그대로 두고, 연결은 PM이 결정).

d-이동: 배경차분 손끝(손톱 끝)을 손가락 축(손끝 → 손이 ROI 로 들어온 점) 따라 d 만큼 안쪽으로 옮긴 뒤 지도를 읽는다.
d = frac × 잎 길이. frac = 0.04 (휴대폰 9세션 LOSO 9개 fold 중 8개에서 같은 값으로 골라짐, 나머지 1개 0.035).
Pi 지도(잎 약 194px)에서는 약 7.7px. 판정 규칙(θ, T, k, 억제 3종, hold)은 그대로.

    from tip_shift import ShiftTipFinder
    finder = ShiftTipFinder(bg, frac=0.04, leaf_len=rmap.length)     # TipFinder(bg) 대신
    # find() 반환 형식은 TipFinder 와 같음: (side, x, y, area). x,y 가 이동된 점.
    # finder.last_raw = 이동 전 손톱 끝 (로그용)
"""
import cv2, numpy as np
import leafscore_rt as rt


class ShiftTipFinder(rt.TipFinder):
    def __init__(self, bg_frames, frac=0.04, leaf_len=None):
        super().__init__(bg_frames)
        self.d = float(frac) * float(leaf_len) if leaf_len else 0.0
        self.last_raw = None

    def find(self, frame):
        best = None
        for side, (x0, y0, x1, y1) in rt.ROI.items():
            crop = frame[y0:y1, x0:x1]
            lab = cv2.cvtColor(crop, cv2.COLOR_BGR2Lab).astype(np.int16)
            d = np.abs(lab - self.ref_lab[side]); diff = d[..., 0] * 0.5 + d[..., 1] + d[..., 2]
            m = ((diff > rt.DIFF_THR) & self._skin(crop)).astype(np.uint8)
            m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
            m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
            h, w = m.shape
            n, cc, st, _ = cv2.connectedComponentsWithStats(m)
            ci = None
            for i in range(1, n):
                cx, cy, cw, ch, a = st[i]
                if a > rt.HAND_MIN_AREA and (cx <= 2 or cy <= 2 or cx + cw >= w - 2 or cy + ch >= h - 2) and (ci is None or a > st[ci][4]):
                    ci = i
            if ci is None:
                continue
            ys, xs = np.nonzero(cc == ci)
            bd = (xs >= w - 3) | (xs <= 2) | (ys <= 2) | (ys >= h - 3)
            ex, ey = xs[bd].mean(), ys[bd].mean()
            k = int(np.argmax((xs - ex) ** 2 + (ys - ey) ** 2))
            tx, ty = float(xs[k]), float(ys[k])
            v = np.array([ex - tx, ey - ty]); nv = np.linalg.norm(v)
            sx, sy = (tx + self.d * v[0] / nv, ty + self.d * v[1] / nv) if (self.d and nv > 0) else (tx, ty)
            cand = (side, int(round(sx)) + x0, int(round(sy)) + y0, int(st[ci][4]), (int(tx) + x0, int(ty) + y0))
            if best is None or cand[3] > best[3]:
                best = cand
        if best is None:
            self.last_raw = None; return None
        self.last_raw = best[4]
        return best[:4]
