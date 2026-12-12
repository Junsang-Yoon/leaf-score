# 이중 라벨 일치도 상세 (day1204_lock)

## 사람 간 일치도 (between_persons): 쌍 75개

- 묶음 조합: [('packA', 'packB'), ('packB', 'packA')] (실제 라벨러 [('labelerA', 'labelerB'), ('labelerB', 'labelerA')])
- **손 있음/없음 판단 일치**: 둘 다 박스 68, 둘 다 없음 7, **한쪽만 none 0** → 일치율 1.000
- **중심 거리** (위치만): 중앙값 2.6px, 90백분위 5.7px, 최대 7.6px, ≤6px 비율 0.912
- **IoU** (위치+크기): 중앙값 0.739, ≥0.5 비율 0.941 (64/68), 최소 0.420; 한쪽만 none 쌍까지 분모에 넣으면 0.941
- **위치만 IoU** (한쪽 박스 크기에 다른 쪽을 맞춘 IoU = 크기 차이를 뺀 값): 중앙값 0.832, ≥0.5 비율 1.000
- **합격선(중심 거리 중앙값 ≤ 6px 그리고 IoU≥0.5 비율 ≥ 90%)**: **통과**
- 묶음 `packA` 박스 (이 쌍들 안): 68개 중 기본 32×32 45개 (66%), 가로 32 / 세로 32 (중앙값)
- 묶음 `packB` 박스 (이 쌍들 안): 68개 중 기본 32×32 59개 (87%), 가로 32 / 세로 32 (중앙값)

| 쌍 구분 | 쌍 수 | 중심 거리 중앙값 | IoU 중앙값 | IoU≥0.5 비율 | 위치만 IoU 중앙값 |
|---|---|---|---|---|---|
| 둘 다 기본 크기(32×32) | 43 | 3.0px | 0.829 | 1.000 | 0.829 |
| 한쪽이라도 크기를 조절 | 25 | 2.5px | 0.679 | 0.840 | 0.858 |

IoU<0.5 쌍 (위치는 가깝지만 크기가 다른 경우가 많은지 확인):

| 이미지 | 중심 거리 | IoU | 박스 A(가로×세로) | 박스 B |
|---|---|---|---|---|
| p01__lock__p01_leafA_lock_R_edge_touch_5__f00000.jpg | 2.7px | 0.42 | 32×32 (packB) | 46×53 (packA) |
| p01__lock__p01_leafA_lock_R_blade_touch_2__f00104.jpg | 4.2px | 0.44 | 40×58 (packA) | 32×32 (packB) |
| p01__lock__p01_leafA_lock_L_vein_touch_6__f00112.jpg | 3.4px | 0.48 | 32×32 (packB) | 42×51 (packA) |
| p02__lock__p02_leafA_lock_R_blade_touch_4__f00016.jpg | 3.2px | 0.48 | 32×32 (packB) | 36×56 (packA) |

contact sheet (IoU 낮은 순 15 + 한쪽만 none): `outputs/day1204/label_review/test_disagreement_between_persons.jpg`

