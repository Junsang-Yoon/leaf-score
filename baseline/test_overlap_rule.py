"""합성 사각형으로 겹침 비율·시간 판정 검증. 실행: .venv/bin/python baseline/test_overlap_rule.py"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from baseline.overlap_rule import (overlap_ratio_mask, overlap_ratio_box, frame_region,
                                   detect_events, main_event_region)

def approx(a, b, tol=1e-6): assert abs(a - b) < tol, (a, b)

# 영역: 100x100 캔버스, x 40~80, y 40~80 의 40x40 사각형
reg = np.zeros((100, 100), bool); reg[40:80, 40:80] = True
# 손끝 박스 20x20 을 x 방향으로 움직이며 겹침 비율
approx(overlap_ratio_mask(60, 60, 20, reg), 1.0)       # 완전히 안
approx(overlap_ratio_mask(40, 60, 20, reg), 0.5)       # 왼쪽 경계에 걸침
approx(overlap_ratio_mask(10, 60, 20, reg), 0.0)       # 밖
approx(overlap_ratio_mask(40, 40, 20, reg), 0.25)      # 모서리
approx(overlap_ratio_box(40, 60, 20, (40, 40, 80, 80)), 0.5)
approx(overlap_ratio_box(60, 60, 20, (40, 40, 80, 80)), 1.0)
approx(overlap_ratio_box(0, 0, 20, (40, 40, 80, 80)), 0.0)
# 박스 가장자리 밖으로 나간 손끝(이미지 경계)도 오류 없이
approx(overlap_ratio_mask(-50, 60, 20, reg), 0.0)

# theta 판정
assert frame_region({"edge": 0.2, "blade": 0.6}, 0.5) == "blade"
assert frame_region({"edge": 0.2, "blade": 0.4}, 0.5) is None
# 경계 theta: 0.5 는 포함
assert frame_region({"edge": 0.5}, 0.5) == "edge"

# 시간: 박스가 x=10 → 70 까지 1프레임당 +1 이동, 겹침이 0.5 이상인 연속 프레임 수를 직접 센다
dt = 0.1
xs = np.arange(10, 71)
labels = ["blade" if overlap_ratio_mask(x, 60, 20, reg) >= 0.5 else None for x in xs]
n_in = sum(l is not None for l in labels)
assert n_in == 31, n_in                    # x=40..70 (x=40 에서 정확히 0.5)
ok = [True] * len(xs)
ev = detect_events(labels, ok, dt, T=0.5)
assert len(ev) == 1 and ev[0][0] == "blade" and (ev[0][2] - ev[0][1] + 1) == n_in
assert detect_events(labels, ok, dt, T=5.0) == []          # 3.1초 < 5초 → 이벤트 없음
# 지나가기만 하는 짧은 구간: 3프레임(0.3초)은 T=0.5 에서 걸러짐
short = ["edge"] * 3 + [None] * 5
assert detect_events(short, [True] * 8, dt, T=0.5) == []
assert len(detect_events(short, [True] * 8, dt, T=0.3)) == 1

# 속도 조건: 빠른 프레임은 None 처리
lab = ["vein"] * 10; ok = [True] * 4 + [False] * 2 + [True] * 4
assert len(detect_events(lab, ok, dt, T=0.4)) == 2         # 둘로 쪼개짐
assert len(detect_events(lab, ok, dt, T=0.4, refire=True)) == 1  # 재발화 금지로 합침(사이에 다른 부위 없음)
# 재발화: 사이에 다른 부위가 끼면 합치지 않음
lab = ["vein"] * 5 + ["blade"] * 5 + ["vein"] * 5
assert len(detect_events(lab, [True] * 15, dt, T=0.4, refire=True)) == 3
# 진입 대기: 0.2초(2프레임) 제외 후 남은 프레임이 T 이상이어야
lab = ["edge"] * 5
assert len(detect_events(lab, [True] * 5, dt, T=0.3)) == 1
assert len(detect_events(lab, [True] * 5, dt, T=0.4, entry=True, entry_s=0.2)) == 0
assert len(detect_events(lab, [True] * 5, dt, T=0.3, entry=True, entry_s=0.2)) == 1
# 가장 오래 지속된 이벤트
ev = detect_events(["edge"] * 4 + [None] + ["vein"] * 7, [True] * 12, dt, T=0.3)
assert main_event_region(ev) == "vein" and main_event_region([]) == "none"
print("모든 단위 테스트 통과")
