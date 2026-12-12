# [3] 부위 RF 실시간 연결 메모 (연결 담당용)

파일: `realtime/region_rf.py` (모듈), `model/region_rf.joblib` (모델), `model/train_region_rf.py` (다시 학습)

## 함수
```python
from region_rf import RegionRF, finger_width
rf = RegionRF("model/region_rf.joblib", args.regions)       # args.regions = RegionMap 과 같은 prefix
code = rf.predict_region((x, y), width_px)                    # 'E' / 'V' / 'B' / 'X'
ratios = rf.as_ratios((x, y), width_px)                       # StreamRule.update 에 바로 넣는 형태 {(side, region): 1.0} 또는 {}
```
`as_ratios` 를 쓰면 이벤트 규칙(T=0.1s, 억제 3종, hold/RELEASE_FRAMES)은 지금 코드 그대로 돈다. 바뀌는 건 '프레임 부위' 하나뿐.

## 4특징이 leafscore_rt.py 값만으로 계산되는지 — 확인함
| 특징 | 필요한 값 | leafscore_rt.py 에 있나 |
|---|---|---|
| d_edge 윤곽까지 부호 거리 / 잎 길이 | 손끝 (x,y), `__leafmap.npy` | 있음 (TipFinder, RegionMap 과 같은 파일) |
| d_mid 주맥까지 거리 / 잎 길이 | 손끝, `__regions.json` 의 midrib 두 점·length_px | 있음 (make_regions_pi.py 가 이미 저장) |
| t 주맥 방향 위치 | 위와 같음 | 있음 |
| w 손가락 굵기 / 잎 길이 | **손 마스크** | TipFinder.find() 안에서 만들고 버림 → 아래 2줄 추가 |

Pi 파일럿 영상 7개로 실제 계산 확인: 손끝 잡힌 프레임 전부에서 특징·판정 나옴, RF 한 프레임 약 1 ms (이 VM).

## 손가락 굵기 구하는 법 (TipFinder.find 수정 2줄)
휴대폰 학습 때와 같은 정의: 손 덩어리 마스크의 거리 변환(distanceTransform) 최댓값 × 2, 손끝 주변 창 안에서.
창 반지름 = 0.115 × 잎 길이 (휴대폰 45px / 잎 약 390px). Pi 지도(잎 약 194px)에서는 약 22px.
```python
# TipFinder.find() 안, k 를 구한 바로 다음 줄
wpx = finger_width(cc == comp_i, int(xs[k]), int(ys[k]), WIN_PX)      # WIN_PX = rf.win_px (RF 안 쓰면 0 → 계산 생략해도 됨)
cand = (side, int(xs[k]) + x0, int(ys[k]) + y0, int(st[comp_i][4]), wpx)   # 반환값에 굵기 추가 (5번째)
```
호출하는 쪽은 `_, x, y, _ = tip` → `_, x, y, _, wpx = tip` 로.
주의: 350번째 줄 `maxr = max(ratios.values())` 는 RF 가 `{}` 를 주면 에러 → `max(ratios.values(), default=0.0)`.

## 꼭 알아야 할 것
- **[1] 결과상 RF 는 기본값으로 쓰지 않는 것을 추천.** s08–09 에서 v2 + d-이동 0.867 > RF 0.626. `--region-model` 은 꺼 두는 게 기본.
- 모델은 휴대폰 영상(s01–s07)으로 학습. Pi 화면 손가락 굵기/잎 길이 중앙값 약 0.20 (휴대폰 약 0.14) → 분포가 다름. Pi 데이터로 다시 학습 전엔 성능 보장 없음.
- sklearn `predict` 를 한 점씩 부르면 300그루에 이 VM 에서 약 11–14 ms → `FastForest` 로 직접 트리를 따라가게 바꿈 (학습 데이터 2547 프레임 전부 sklearn 과 같은 답, 약 0.4 ms).
- 지도 버전이 학습 때와 같아야 함 (학습: v2 = 윤곽 8px 확장, 휴대폰 해상도 = 잎 길이의 약 2%). Pi 지도에 v2 규칙을 어떻게 적용할지는 PM 결정 사항.
