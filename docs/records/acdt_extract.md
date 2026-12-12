# ACDT 보고서 재료 추출 (Leaf Score)

- 만든 날: 2026-12-10. 기존 파일은 읽기만 했고, 동결된 평가값(`outputs/day1204/eval_final/`)은 다시 계산하지 않았다.
- 새로 계산한 것은 1절의 McNemar 정확검정과 4절의 개수 집계뿐이다. 나머지는 원문을 그대로 옮겼다.
- 이미지·영상은 열지 않았다. 키 파일(upload.json 등)은 프로젝트에서 찾지 못했다(이름에 upload/key/token/secret/credential/.env 가 들어간 파일 없음, envs·.venv·data/raw·data/stress·third_party 제외).
- `docs/failure_log.md` 는 없다.

## 1. 짝지은 McNemar 정확검정 (YOLO vs v2, YOLO vs v3)

- 입력: `outputs/day1204/eval_final/clip_results.csv` (동결 설정 1회 평가 결과, 333행 = 111클립 × 3방법). `ok` 열(클립 부위 top == 파일명 정답)을 그대로 썼다.
- 검정: 엇갈린 칸 b, c 에 대한 정확 이항검정, 양측, p = min(1, 2·P(X ≤ min(b,c))), X ~ Bin(b+c, 0.5). 여러 비교에 대한 보정은 하지 않았다.
- 계산 스크립트(프로젝트 밖, 임시): scratchpad `mcnemar.py` / 이 문서 생성 스크립트. 정답률은 report.md 와 같다(예: lock YOLO 66/87 = 0.759, v2 46/87 = 0.529).

### YOLO vs v2

| 세트 | 클립 | 둘 다 맞음 | YOLO만 맞음 (b) | v2만 맞음 (c) | 둘 다 틀림 | YOLO 정답률 | v2 정답률 | 정확 p (양측) |
|---|---|---|---|---|---|---|---|---|
| lock | 87 | 41 | 25 | 5 | 16 | 0.759 | 0.529 | 0.0003249 |
| 조명 합계 (bright+dark) | 24 | 12 | 8 | 0 | 4 | 0.833 | 0.500 | 0.007812 |
| bright | 12 | 6 | 3 | 0 | 3 | 0.750 | 0.500 | 0.25 |
| dark | 12 | 6 | 5 | 0 | 1 | 0.917 | 0.500 | 0.0625 |
| 전체 (lock+조명) | 111 | 53 | 33 | 5 | 20 | 0.775 | 0.523 | 4.256e-06 |

### YOLO vs v3

| 세트 | 클립 | 둘 다 맞음 | YOLO만 맞음 (b) | v3만 맞음 (c) | 둘 다 틀림 | YOLO 정답률 | v3 정답률 | 정확 p (양측) |
|---|---|---|---|---|---|---|---|---|
| lock | 87 | 56 | 10 | 5 | 16 | 0.759 | 0.701 | 0.3018 |
| 조명 합계 (bright+dark) | 24 | 14 | 6 | 0 | 4 | 0.833 | 0.583 | 0.03125 |
| bright | 12 | 7 | 2 | 0 | 3 | 0.750 | 0.583 | 0.5 |
| dark | 12 | 7 | 4 | 0 | 1 | 0.917 | 0.583 | 0.125 |
| 전체 (lock+조명) | 111 | 70 | 16 | 5 | 20 | 0.775 | 0.676 | 0.0266 |

2×2 표 형태 (lock, 87클립):

| lock | v2 맞음 | v2 틀림 | 합 |
|---|---|---|---|
| YOLO 맞음 | 41 | 25 | 66 |
| YOLO 틀림 | 5 | 16 | 21 |
| 합 | 46 | 41 | 87 |

| lock | v3 맞음 | v3 틀림 | 합 |
|---|---|---|---|
| YOLO 맞음 | 56 | 10 | 66 |
| YOLO 틀림 | 5 | 16 | 21 |
| 합 | 61 | 26 | 87 |

읽을 때 주의 (사실):
- report.md 의 짝지은 부트스트랩 구간과 결론 방향이 같다: lock 에서 YOLO−v2 는 차이 있음, YOLO−v3 는 차이 있다고 말할 수 없음; 조명 합계에서 YOLO−v2, YOLO−v3 모두 차이 있음.
- bright·dark 를 따로 보면 클립이 12개씩이라 엇갈린 칸이 2~5개뿐이고, 정확검정으로는 어느 쪽도 p < 0.05 가 아니다. 부트스트랩 표(report.md 2절)는 dark 에서 YOLO−v2, YOLO−v3 구간이 0 을 포함하지 않는다고 나와 두 방법의 결론이 다르다.
- 조명 세트는 lock 과 같은 사람(p01·p02)이라 '전체' 행은 독립 표본을 더한 것이 아니다.

## 2. 재학습·선택 기록 (원문)과 첫 모델 vs 최종 모델

### 2.0 첫 모델 vs 최종 모델 (아래 원문에서 옮긴 값만)

- 첫 모델 = `day1204_main` 401장 실행(보관본 `outputs/day1204/train_run_1205/prev401/`). 선택용 2차 = `day1204_main` 600장 실행. 최종 모델 = `day1204_full`(p03+p04 전체 재학습, 동결·평가·배포에 쓴 모델).
- 최종 모델의 val 지표는 p04 가 학습에도 들어가 독립 평가가 아니다(retrain_compare.md 원문 주석).

| 항목 | 첫 모델 (401장) | 선택용 2차 (600장) | 최종 모델 (day1204_full) | 출처 |
|---|---|---|---|---|
| 라벨 이미지(사람 확인) | 401 | 600 | 600 | retrain_compare.md |
| 라벨 묶음 | TRAIN 2벌 | TRAIN 3벌 | TRAIN 3벌 | retrain_compare.md |
| 학습 사람 / val 사람 | p03 / p04 | p03 / p04 | p03+p04 / (p04, 참고용) | retrain_compare.md, 학습 로그 |
| 학습 크롭 (양성+음성) | 122+122 | 187+187 | 451+451 | retrain_compare.md |
| val 크롭 (양성+음성) | 183+183 | 264+264 | 264+264 | retrain_compare.md |
| 전체 epoch | 100 | 100 | 40 | retrain_compare.md |
| choose-epochs 선택 | 32 (val mAP50-95 0.3893) | 40 (0.4739) | – (2차 값 40 사용) | choose_epochs.md |
| best.pt epoch | 32 | 40 | 38 | retrain_compare.md |
| 정밀도 / 재현율 | 0.908 / 0.891 | 0.977 / 0.958 | 0.996 / 0.992 (독립 아님) | retrain_compare.md |
| mAP50 / mAP50-95 | 0.931 / 0.389 | 0.982 / 0.474 | 0.990 / 0.597 (독립 아님) | retrain_compare.md |
| min-conf 선택 (F1) | 0.3 (F1 0.920) | 0.35 (F1 0.972) | 0.35 (2차 값 복사) | choose_conf.md |
| YOLO d (규칙 A: 최고 정답률 중 최소) | 0 (0.659) | 0.01 (0.591) | 0.01 (2차 값) | choose_d_yolo.md |
| YOLO d 규칙 B (최고값 구간과 겹치는 최소) | 기록 없음 | 0 | – (규칙 A 로 고정) | choose_d_yolo.md |
| v3 d (규칙 A) | 0.06 (0.739) | 0.06 (격자 0–0.12 확장 후도 0.06) | 0.06 | choose_d.md |
| v3 d 규칙 B | 기록 없음 | 0.0 | – (규칙 A 로 고정) | choose_d.md |

- 규칙 A/B 중 A 로 고정한 것은 12/5 사용자 결정("A로 고정")이다(`logs/analysis_log.md`).
- 선택 파일 수정 시각은 모두 동결(`FROZEN_eval_config.json`, 2026-12-05 12:23:43) 전이고, 평가 report.md 는 12:36:49 로 동결 뒤다: choose_epochs 11:37:01, choose_conf 11:37:14, retrain_compare 12:13:08, choose_d 12:15:14, choose_d_yolo 12:15:38.

### 2.x retrain_compare.md (최종 = 600장 실행)

> 원문: `outputs/day1204/retrain_compare.md` (제목 단계만 낮춤, 내용은 그대로)

#### 재학습 비교: 이전(401장) vs 새(600장)

지표는 val = p04 ROI 크롭 (ultralytics val, best.pt epoch). 최종 재학습 행은 p04 가 학습에도 들어가 **독립 평가가 아님**(참고).

| 실행 | 라벨 이미지(확인됨) | 학습 크롭 (양성+음성) | val 크롭 (양성+음성) | 전체 epoch | best.pt epoch | choose-epochs | 정밀도 | 재현율 | mAP50 | mAP50-95 | min-conf |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 이전 (TRAIN 2벌, 401장) | 401 | 122+122 | 183+183 | 100 | 32 | 32 | 0.908 | 0.891 | 0.931 | 0.389 | 0.3 |
| 새 (TRAIN 3벌, 600장) | 600 | 187+187 | 264+264 | 100 | 40 | 40 | 0.977 | 0.958 | 0.982 | 0.474 | 0.35 |
| 최종 재학습 (p03+p04 전체) | 600 | 451+451 | 264+264 | 40 | 38 | – | 0.996 | 0.992 | 0.990 | 0.597 | 0.35 |

- 최종 재학습의 epoch 은 '새' 실행의 choose-epochs 값을 그대로 쓴다 (p04 val 로 고름). min-conf 도 '새' 실행에서 고른 값을 복사.

### 2.x choose_epochs.md (최종 = 600장 실행)

> 원문: `outputs/day1204/choose_epochs.md` (제목 단계만 낮춤, 내용은 그대로)

#### val(p04) 곡선에서 고른 epoch

- 실행 폴더 model/fingertip_runs/day1204_main, 전체 epoch 100, 지표 `metrics/mAP50-95(B)`
- **선택 epoch = 40** (val mAP50-95 = 0.4739, 동점이면 앞선 epoch)

| epoch | val mAP50-95 |
|---|---|
| 1 | 0.2848 |
| 5 | 0.2597 |
| 9 | 0.4134 |
| 13 | 0.4016 |
| 17 | 0.2800 |
| 21 | 0.3170 |
| 25 | 0.3244 |
| 29 | 0.3809 |
| 33 | 0.3521 |
| 37 | 0.3126 |
| 41 | 0.4329 |
| 45 | 0.4322 |
| 49 | 0.3999 |
| 53 | 0.3846 |
| 57 | 0.4266 |
| 61 | 0.4302 |
| 65 | 0.3822 |
| 69 | 0.3884 |
| 73 | 0.4338 |
| 77 | 0.4141 |
| 81 | 0.4002 |
| 85 | 0.4395 |
| 89 | 0.4159 |
| 93 | 0.3954 |
| 97 | 0.3887 |

val 사람이 p04 한 명이라 곡선이 거칠다. 이 epoch 은 최종 재학습(p03+p04)에 그대로 쓰고, 재학습 뒤 lock·조명 결과를 보고 바꾸지 않는다.

### 2.x choose_conf.md (최종 = 600장 실행)

> 원문: `outputs/day1204/choose_conf.md` (제목 단계만 낮춤, 내용은 그대로)

#### --min-conf 선택 (학습 val 크롭만)

- 가중치 model/fingertip_runs/day1204_main/weights/best.pt, val 크롭 528장 (손톱 라벨 있음 264, 없음 264), imgsz 320, IoU ≥ 0.5 로 짝짓기
- **선택 = 0.35** (F1 0.972, 정밀도 0.973, 재현율 0.970; 동점이면 높은 문턱) → `model/fingertip_runs/day1204_main/min_conf.txt`

| 문턱 | TP | FP | FN | 정밀도 | 재현율 | F1 | 손톱 있는 크롭 중 박스가 문턱 아래라 gated 되는 수 |
|---|---|---|---|---|---|---|---|
| 0.05 | 261 | 123 | 3 | 0.680 | 0.989 | 0.806 | 0 |
| 0.1 | 260 | 37 | 4 | 0.875 | 0.985 | 0.927 | 1 |
| 0.15 | 260 | 28 | 4 | 0.903 | 0.985 | 0.942 | 2 |
| 0.2 | 257 | 16 | 7 | 0.941 | 0.973 | 0.957 | 3 |
| 0.25 | 257 | 9 | 7 | 0.966 | 0.973 | 0.970 | 5 |
| 0.3 | 256 | 8 | 8 | 0.970 | 0.970 | 0.970 | 6 |
| 0.35 | 256 | 7 | 8 | 0.973 | 0.970 | 0.972 | 6 |
| 0.4 | 253 | 6 | 11 | 0.977 | 0.958 | 0.967 | 9 |
| 0.45 | 251 | 6 | 13 | 0.977 | 0.951 | 0.964 | 11 |
| 0.5 | 246 | 4 | 18 | 0.984 | 0.932 | 0.957 | 17 |
| 0.55 | 232 | 2 | 32 | 0.991 | 0.879 | 0.932 | 31 |
| 0.6 | 183 | 1 | 81 | 0.995 | 0.693 | 0.817 | 80 |
| 0.65 | 86 | 0 | 178 | 1.000 | 0.326 | 0.491 | 178 |
| 0.7 | 16 | 0 | 248 | 1.000 | 0.061 | 0.114 | 248 |
| 0.75 | 0 | 0 | 264 | nan | 0.000 | 0.000 | 264 |
| 0.8 | 0 | 0 | 264 | nan | 0.000 | 0.000 | 264 |
| 0.85 | 0 | 0 | 264 | nan | 0.000 | 0.000 | 264 |
| 0.9 | 0 | 0 | 264 | nan | 0.000 | 0.000 | 264 |
| 0.95 | 0 | 0 | 264 | nan | 0.000 | 0.000 | 264 |

val 이 p04 한 명이라 거칠다. 한 번 정한 문턱은 lock·조명 결과를 보고 바꾸지 않는다.

### 2.x choose_d_yolo.md (최종 = 600장 실행)

> 원문: `outputs/day1204/choose_d_yolo.md` (제목 단계만 낮춤, 내용은 그대로)

#### YOLO 박스 중심 d-이동 비율 선택 (개발용 train 클립만, lock 미사용)

- 클립 44개, 사람 ['p04']

| d 비율 | 클립 정답률 [95% 구간] |
|---|---|
| 0 | 0.568 [0.432, 0.727] |
| 0.01 | 0.591 [0.455, 0.750] |
| 0.02 | 0.591 [0.455, 0.727] |
| 0.03 | 0.568 [0.432, 0.705] |
| 0.04 | 0.523 [0.364, 0.659] |
| 0.05 | 0.523 [0.386, 0.682] |
| 0.06 | 0.500 [0.341, 0.637] |

추천(최고 정답률 중 가장 작은 값): **0.01** — 사람이 확인하고 정한다.

- (12/5 추가, 위 표에서 계산) 규칙 B (최고값 0.01 의 95% 구간 [0.455, 0.750] 과 구간이 겹치는 d 중 가장 작은 값): **0** — d=0 의 구간 [0.432, 0.727] 이 겹침. 규칙 A(최고 정답률 중 가장 작은 값)는 0.01.
- 이 표는 `day1204_main`(p03 학습, p04 val) 가중치로 p04 클립 44개에서 계산했다.

### 2.x choose_d.md (최종 = 600장 실행)

> 원문: `outputs/day1204/choose_d.md` (제목 단계만 낮춤, 내용은 그대로)

#### v3 d-이동 비율 선택 (개발용 train 클립만, lock 미사용)

- 클립 88개, 사람 ['p03', 'p04']

| d 비율 | 클립 정답률 [95% 구간] |
|---|---|
| 0 | 0.682 [0.580, 0.784] |
| 0.01 | 0.693 [0.602, 0.784] |
| 0.02 | 0.705 [0.614, 0.795] |
| 0.03 | 0.682 [0.580, 0.773] |
| 0.04 | 0.716 [0.625, 0.807] |
| 0.05 | 0.727 [0.636, 0.818] |
| 0.06 | 0.739 [0.648, 0.830] |

추천(최고 정답률 중 가장 작은 값): **0.06** — 사람이 확인하고 정한다.

##### 격자 확장(1205)

- 이유: 기존 격자(0–0.06)의 최고값이 격자 끝 0.06 이라 최적이 격자 밖일 수 있어 0.12 까지 넓힘 (train 클립 p03·p04 만, lock·조명 미사용)
- 클립 88개, 사람 ['p03', 'p04'], 격자 [0.0, 0.02, 0.04, 0.06, 0.08, 0.1, 0.12]

| d 비율 | 클립 정답률 [95% 구간] |
|---|---|
| 0.0 | 0.682 [0.580, 0.784] |
| 0.02 | 0.705 [0.614, 0.795] |
| 0.04 | 0.716 [0.625, 0.807] |
| 0.06 | 0.739 [0.648, 0.830] |
| 0.08 | 0.727 [0.625, 0.818] |
| 0.1 | 0.716 [0.625, 0.807] |
| 0.12 | 0.682 [0.580, 0.784] |

- 규칙 A (최고 정답률 중 가장 작은 값, 이전 실행과 같은 코드 규칙): **0.06**
- 규칙 B (최고값 0.06 의 95% 구간 [0.648, 0.830] 과 구간이 겹치는 d 중 가장 작은 값): **0.0**

### 2.y 첫 모델(401장) 실행 때의 선택 파일 (보관본)

#### prev401/choose_epochs.md

> 원문: `outputs/day1204/train_run_1205/prev401/choose_epochs.md` (제목 단계만 낮춤, 내용은 그대로)

#### val(p04) 곡선에서 고른 epoch

- 실행 폴더 model/fingertip_runs/day1204_main, 전체 epoch 100, 지표 `metrics/mAP50-95(B)`
- **선택 epoch = 32** (val mAP50-95 = 0.3893, 동점이면 앞선 epoch)

| epoch | val mAP50-95 |
|---|---|
| 1 | 0.2865 |
| 5 | 0.0845 |
| 9 | 0.2509 |
| 13 | 0.1961 |
| 17 | 0.3433 |
| 21 | 0.2722 |
| 25 | 0.2834 |
| 29 | 0.3440 |
| 33 | 0.2965 |
| 37 | 0.2074 |
| 41 | 0.3071 |
| 45 | 0.3245 |
| 49 | 0.3020 |
| 53 | 0.2986 |
| 57 | 0.2703 |
| 61 | 0.3032 |
| 65 | 0.2970 |
| 69 | 0.2683 |
| 73 | 0.3263 |
| 77 | 0.3323 |
| 81 | 0.3395 |
| 85 | 0.3254 |
| 89 | 0.3374 |
| 93 | 0.3088 |
| 97 | 0.3372 |

val 사람이 p04 한 명이라 곡선이 거칠다. 이 epoch 은 최종 재학습(p03+p04)에 그대로 쓰고, 재학습 뒤 lock·조명 결과를 보고 바꾸지 않는다.

#### prev401/choose_conf.md

> 원문: `outputs/day1204/train_run_1205/prev401/choose_conf.md` (제목 단계만 낮춤, 내용은 그대로)

#### --min-conf 선택 (학습 val 크롭만)

- 가중치 model/fingertip_runs/day1204_main/weights/best.pt, val 크롭 366장 (손톱 라벨 있음 183, 없음 183), imgsz 320, IoU ≥ 0.5 로 짝짓기
- **선택 = 0.3** (F1 0.920, 정밀도 0.933, 재현율 0.907; 동점이면 높은 문턱) → `model/fingertip_runs/day1204_main/min_conf.txt`

| 문턱 | TP | FP | FN | 정밀도 | 재현율 | F1 | 손톱 있는 크롭 중 박스가 문턱 아래라 gated 되는 수 |
|---|---|---|---|---|---|---|---|
| 0.05 | 175 | 87 | 8 | 0.668 | 0.956 | 0.787 | 2 |
| 0.1 | 172 | 31 | 11 | 0.847 | 0.940 | 0.891 | 4 |
| 0.15 | 171 | 27 | 12 | 0.864 | 0.934 | 0.898 | 4 |
| 0.2 | 169 | 24 | 14 | 0.876 | 0.923 | 0.899 | 6 |
| 0.25 | 169 | 17 | 14 | 0.909 | 0.923 | 0.916 | 8 |
| 0.3 | 166 | 12 | 17 | 0.933 | 0.907 | 0.920 | 11 |
| 0.35 | 164 | 10 | 19 | 0.943 | 0.896 | 0.919 | 15 |
| 0.4 | 159 | 8 | 24 | 0.952 | 0.869 | 0.909 | 21 |
| 0.45 | 152 | 7 | 31 | 0.956 | 0.831 | 0.889 | 29 |
| 0.5 | 131 | 4 | 52 | 0.970 | 0.716 | 0.824 | 50 |
| 0.55 | 103 | 1 | 80 | 0.990 | 0.563 | 0.718 | 79 |
| 0.6 | 59 | 1 | 124 | 0.983 | 0.322 | 0.486 | 123 |
| 0.65 | 10 | 0 | 173 | 1.000 | 0.055 | 0.104 | 173 |
| 0.7 | 0 | 0 | 183 | nan | 0.000 | 0.000 | 183 |
| 0.75 | 0 | 0 | 183 | nan | 0.000 | 0.000 | 183 |
| 0.8 | 0 | 0 | 183 | nan | 0.000 | 0.000 | 183 |
| 0.85 | 0 | 0 | 183 | nan | 0.000 | 0.000 | 183 |
| 0.9 | 0 | 0 | 183 | nan | 0.000 | 0.000 | 183 |
| 0.95 | 0 | 0 | 183 | nan | 0.000 | 0.000 | 183 |

val 이 p04 한 명이라 거칠다. 한 번 정한 문턱은 lock·조명 결과를 보고 바꾸지 않는다.

#### prev401/choose_d_yolo.md

> 원문: `outputs/day1204/train_run_1205/prev401/choose_d_yolo.md` (제목 단계만 낮춤, 내용은 그대로)

#### YOLO 박스 중심 d-이동 비율 선택 (개발용 train 클립만, lock 미사용)

- 클립 44개, 사람 ['p04']

| d 비율 | 클립 정답률 [95% 구간] |
|---|---|
| 0 | 0.659 [0.523, 0.818] |
| 0.01 | 0.659 [0.523, 0.795] |
| 0.02 | 0.659 [0.523, 0.795] |
| 0.03 | 0.568 [0.409, 0.705] |
| 0.04 | 0.568 [0.432, 0.705] |
| 0.05 | 0.545 [0.409, 0.705] |
| 0.06 | 0.545 [0.409, 0.705] |

추천(최고 정답률 중 가장 작은 값): **0** — 사람이 확인하고 정한다.

#### prev401/choose_d.md

> 원문: `outputs/day1204/train_run_1205/prev401/choose_d.md` (제목 단계만 낮춤, 내용은 그대로)

#### v3 d-이동 비율 선택 (개발용 train 클립만, lock 미사용)

- 클립 88개, 사람 ['p03', 'p04']

| d 비율 | 클립 정답률 [95% 구간] |
|---|---|
| 0 | 0.682 [0.580, 0.784] |
| 0.01 | 0.693 [0.602, 0.784] |
| 0.02 | 0.705 [0.614, 0.795] |
| 0.03 | 0.682 [0.580, 0.773] |
| 0.04 | 0.716 [0.625, 0.807] |
| 0.05 | 0.727 [0.636, 0.818] |
| 0.06 | 0.739 [0.648, 0.830] |

추천(최고 정답률 중 가장 작은 값): **0.06** — 사람이 확인하고 정한다.

## 3. 지표 선언·라벨 규칙·라벨 일치도 (원문)

### docs/metrics_declaration_draft.md

> 원문: `docs/metrics_declaration_draft.md` (제목 단계만 낮춤, 내용은 그대로)

#### 지표 선언 — **초안** (2026-12-02 새벽 작성, 사람 승인 전, 확정 아님)

최종 촬영 **전에** 선언하고 날짜를 남긴다. 선언 뒤에는 바꾸지 않는다 (바꾸면 변경 이유·날짜 기록). `[결정 필요]` 는 사람이 정한다.

##### 1. 주 지표: 부위 판정 macro-F1
- 판정 단위: 시험 클립 1개 = 판정 1개 (클립 안에서 규칙이 낸 부위 이벤트). 클래스: `edge`, `vein`, `blade`, `none`(이벤트 없음). 잎(왼/오른)이 틀리면 오답. macro-F1 = 네 클래스 F1 의 단순 평균.
- 정답: 파일명 동작 (촬영자가 실제로 한 행동). touch 클립은 그 부위, hover·pass·빈 화면 클립은 `none`. 기준선·모델 출력으로 정답을 만들지 않는다. 구리 전극 기록은 검증용 (12/2 미팅에서 정답에 쓸지 결정).
- 이벤트가 둘 이상 나온 클립의 처리(첫 이벤트 / 가장 긴 이벤트)를 **[결정 필요]** — 기준선 평가(`baseline/overlap_rule.py` 의 이벤트 규칙)와 같은 방식으로 맞추는 것을 제안.
- 평가 규칙: 오프라인 이벤트 규칙(기준선 고정값)과 실시간 StreamRule(12/1 수정 유지 규칙 포함) 중 어느 것으로 채점할지 **[결정 필요]**. 같은 규칙을 기준선과 모델에 똑같이 적용한다.

##### 2. 보조 지표
| 지표 | 정의 | 비고 |
|---|---|---|
| 손끝 위치 오차 | 사람 라벨 접촉점 대비 거리(px), 중앙값·90 백분위, 감지율 | 시험 세트 라벨은 (b2) 초안 없이 작성 (`labeling_rulebook_draft.md` 6절) |
| hover 오판율 | hover 클립 중 touch 이벤트가 하나라도 난 비율 | 기준선 참고값: 이전 평가 hover 이벤트 비율 31/42 (s01–s07, 억제 3종, 11/29 로그) — 새 촬영에서 다시 측정 |
| 판정 지연 | 닿은 시점 → 판정이 나온 시점(초), 중앙값·95 백분위 | '닿은 시점' 기준(전극 로그 / 사람이 표시한 프레임)을 **[결정 필요]** |
| 처리 시간 | 프레임당 ms 평균·p95, 실제 fps (Pi 5) | 실시간 루프 로그 `proc_ms` |
| 부위별·사람별 정답률 | 시험 사람 각각에서 edge/vein/blade 별 | 12/1 관찰(잎맥 첫 터치 오판 가설)을 확인하기 위함, 요약 지표가 아니라 진단용 |

##### 3. 시험 세트
- 학습·튜닝·임계값 선택에 쓰지 않은 **사람 1–2명** 전체(그 사람의 모든 클립). 사람 단위 분할, 프레임·클립 무작위 분할 금지.
- 촬영 뒤, **어떤 모델도 돌려 보기 전에** test 사람 목록을 설정 파일(`fingertip/config_*.yaml`)에 적고 잠근다. 임계값은 검증 사람(val)에서만 정한다.
- 잎 지도 확정: 잎맥 띠 폭은 시험 세트를 보기 전에 실제 줄기 폭과 손가락 크기로 정한다 (12/1 결정).
- 기준선 고정값(θ=0.3, T=0.1초, k=10%, 억제 3종, 지도 v2 방식)은 바꾸지 않는다. 이미 본 세션(s08–s09, Pi 파일럿)은 시험 세트로 쓰지 않는다.

##### 4. 비교 방법
- 같은 시험 클립, 같은 항목, 같은 지표로 **기준선 (b2) 대 모델 손끝**을 채점. 차이는 손끝을 찾는 방법뿐 (같은 지도, 같은 겹침·지속·억제 규칙).
- 불확실성: 클립 단위(사람 단위가 가능하면 사람 단위) 클러스터 부트스트랩 1,000회 이상, 차이 Δ(모델 − 기준선) 의 95% 신뢰구간(루브릭: 단측). 시험 사람이 1–2명이면 구간이 넓어짐을 보고서에 그대로 쓴다.
- 판정 기준(안): 하한이 0 보다 크면 "모델이 우월함을 보임", 아니면 "차이를 보이지 못함". **모델이 못 이겨도 그대로 보고** (기준선을 약하게 만들지 않고, 평가 조건을 바꾸지 않는다).
- 보고할 것: 점추정 + 구간, n(클립·프레임), 오판 사례 10–20개 이미지, 클립별 편차.

##### 5. 선언하지 않는 것 / 주의
- 리허설 결과(`outputs/fingertip/rehearsal/`)는 파이프라인 시험용이며 어떤 지표 값에도 사용하지 않는다.
- 전극 기록 사용 방식, 합격선 수치, 이벤트 처리 규칙은 12/2 미팅 후 확정.

### docs/labeling_rulebook_draft.md

> 원문: `docs/labeling_rulebook_draft.md` (제목 단계만 낮춤, 내용은 그대로)

#### 손끝 라벨링 규칙서 — **v2.1** (2026-12-04: 라벨 = 손톱 박스, 아래 ‘12/4 결정’ 반영, 파일 이름은 초안 그대로)

##### 12/4 결정 (PM 답변, 이 문서와 `logs/analysis_log.md` 에 기록)
1. **라벨 박스 = 손톱 전체를 감싸는 최소 박스** (살이 조금 포함돼도 OK).
2. **lock 라벨은 초안 없이 처음부터** (편향 방지).
3. **일치도 합격선**: 이중 라벨 프레임에서 박스 **중심 거리 중앙값 ≤ 6 px** *그리고* **IoU ≥ 0.5 인 비율 ≥ 90%**. 못 넘으면 규칙서를 고치고 재라벨. (계산: `tools/label_agreement.py`, 합격 판정에는 ‘한쪽이라도 라벨이 있는 프레임’ 전체를 분모로 하고 한쪽만 있으면 실패로 센다. 둘 다 있는 쌍만 본 비율은 같이 출력.)


대괄호 `[결정 필요]` 는 사람이 정해야 하는 값이다. 이 문서는 `docs/03_capture_protocol.md` 를 대체하지 않는다 (손끝 라벨 규칙만 다룸). v1(12/2, 접촉점 라벨)과 달라진 점은 맨 아래.

##### 1. 무엇을 라벨하나
- 이미지 한 장에 **앞선 손가락(검지)의 손톱 박스 하나**: 잎을 가리키거나 누르는 손가락의 **손톱 전체를 감싸는 정사각형 박스**. 여러 손가락이 보여도 라벨은 하나(잎에 가장 가까운 앞선 손가락).
- 클래스 1개 `fingertip`, YOLO 형식(`0 cx cy w h`, 0–1 정규화). 박스 중심 = **손톱의 중심**.
- 손톱이 보이지 않으면(손끝이 접혀 손톱이 안 보임, 다른 손가락·손바닥에 가림, 화면 밖) **라벨 없음**.

##### 2. 박스 크기
- 박스 = **손톱 전체를 감싸는 최소 박스** (살이 조금 포함돼도 OK, 손톱이 박스 밖으로 나가면 안 됨). 손가락 마디나 지문부 전체를 넣지 않는다.
- 초안 박스(정사각형, 한 변 `label_box_px` = 32 px, 1280×720 기준)는 **출발값일 뿐**이다. **박스는 직사각형이어도 된다** (12/4): 손톱 모양에 맞게 도구에서 드래그로 새로 그리거나 `[` `]`(가로·세로 같이), `,` `.`(가로), `;` `'`(세로)로 4px 단위 조절한다. 일치도의 IoU 도 가로·세로를 따로 읽어 계산한다.
- 참고: 기준선의 겹침 판정 박스는 잎 길이의 10%(Pi 지도 약 19px)이고 **이 규칙서와 무관**하다. 모델이 낸 박스의 중심에 기준선과 같은 10% 박스를 씌워 겹침 규칙에 넣는다 (기준선 고정값 변경 없음).
- 해상도가 바뀌면 같은 비율(화면 폭 대비)로 환산한다.

##### 3. 초안(b2 배경차분)과 박스 위치
- 초안 박스: 배경차분 손끝(손톱 앞끝)에서 손가락 안쪽으로 박스 한 변의 절반(16px)만큼 들어간 점을 중심으로 한 박스 (`draft_inward_px`). 손톱 중심에 가깝다고 가정한 **초안일 뿐** — 사람이 손톱에 맞게 고친다.
- 접촉점(`d`) 라벨은 쓰지 않는다. 손끝 이동 d(v3, 잎 길이의 0.04)는 **판정 쪽**에서 따로 다룬다. YOLO 박스 중심을 그대로 손끝으로 쓰면 손톱 앞끝보다 안쪽(대략 박스 반)이라는 점은 평가에서 확인할 항목 **[확인 필요]**.

##### 4. 호버·터치
- 높이(z)는 안 보므로 **호버 프레임도 손톱 박스를 붙인다.** 2D 위치만 정의하고 닿았는지는 라벨에 넣지 않는다 (닿았는지는 파일명 동작과 전극 기록이 정함).

##### 5. 가려짐·손 없음
- 손톱이 절반 이상 보이지 않으면 라벨 없음 (빈 .txt). 경계 기준(보이는 비율 등) **[결정 필요]**, 애매한 프레임은 건너뛰기 말고 `d`(라벨 없음) 로 두고 개수를 보고한다.
- 손이 없는 프레임은 빈 라벨. 학습 데이터에 손 없는 프레임 약 20% 포함.
- 얼굴·음성이 있는 프레임을 발견하면 라벨하지 않고 즉시 보고.

##### 6. 누가 어떻게 라벨하나
- 학습용(train/val, `*_main` 데이터셋): 초안 박스에서 시작해 고친다.
- **시험(lock) 세트(p01·p02, `*_lock` 데이터셋)는 초안 없이 처음부터 라벨**한다 (12/4 결정, 기본 설정 `draft_labels: false`). 초안에서 시작하면 기준선 손끝에 정답이 끌려간다 (공정 비교 위반).
- lock 세트는 학습·d 선택·모델 선택에 쓰지 않는다. lock 라벨을 만든 뒤에는 규칙을 바꾸지 않는다. lock 라벨러는 학습 세트 라벨러와 같아도 되지만 lock 이미지로 연습하지 않는다.
- 라벨링 도구: `fingertip/label_tool.py` (묶음 모드). 하루 순서와 단축키는 `docs/labeling_howto_1204.md`.

##### 7. 10% 이중 라벨과 일치도 계산
- 전체 이미지의 10% 를 무작위(seed 0)로 뽑아 **원래 담당자와 다른 사람 한 명이 따로** 라벨 (묶음 분할 `make_label_packs.py` 가 자동 배정, 서로의 라벨은 합치기 전까지 보지 않음).
- 지표 3개, 첫 라벨 그대로 계산 (`tools/label_agreement.py`, `merge_label_packs.py` 가 자동 실행):
  1. 라벨 유무 일치: Cohen's κ 와 일치율.
  2. 위치·크기 일치: 둘 다 라벨이 있는 이미지에서 두 박스 **중심** 거리(px) — 중앙값, 90 백분위, 16px 이내 비율 — 와 **IoU**(박스 겹침, ≥ 0.5 비율).
  3. 부위 일치: 각자의 박스 중심을 기존 겹침 규칙(θ=0.3, k=10%, 부위 지도)에 넣은 부위(edge/vein/blade/none)의 Cohen's κ.
- 합격선 (12/4 결정): **박스 중심 거리 중앙값 ≤ 6 px 그리고 IoU ≥ 0.5 비율 ≥ 90%**. 못 넘으면 규칙서를 고치고 재라벨한다. κ 는 참고 지표로 계속 낸다. 보고서에는 합격 여부와 상관없이 값을 그대로 쓴다. 불일치는 일치도를 저장한 뒤에 합의로 해소한다.

##### 8. 파일·기록
- 이미지명 `<사람>__<모드>__<클립>__f<프레임>.jpg`, 라벨 `.txt` (`fingertip/extract_frames.py`). 사람 ID 는 분할의 단위.
- 묶음 폴더의 `reviewed.csv` 에 확인 상태(ok / edited / none)가 남고, 합칠 때 라벨러 이름이 같이 기록된다. 규칙서 버전은 합칠 때 사람이 적는다.

##### 9. v1 → v2 바뀐 점 (12/4)
- 라벨 대상: 접촉점 점(고정 박스) → **손톱 박스**(중심 = 손톱 중심, 크기 조절 가능).
- `d`(접촉점 이동) 라벨 결정 불필요 → 삭제. 대신 판정의 d-이동(v3)과 YOLO 박스 중심 위치 차이는 평가에서 본다.
- 초안 위치: 손톱 앞끝 → 앞끝에서 박스 절반 안쪽.
- 시험 세트 초안 없음, 라벨링 도구·묶음 분할·일치도 계산 스크립트 추가.

##### 10. 12/4 결정으로 바뀐 점 (v2 → v2.1)
- 박스 정의가 ‘약간 넉넉하게’ → ‘손톱 전체를 감싸는 최소 박스’(살 조금 포함 OK).
- lock 초안 없음 확정, 합격선 확정(위). 합격선에 IoU 추가.

### outputs/day1204/label_agreement/day1204_lock/report.md

> 원문: `outputs/day1204/label_agreement/day1204_lock/report.md` (제목 단계만 낮춤, 내용은 그대로)

#### 이중 라벨 일치도 상세 (day1204_lock)

##### 사람 간 일치도 (between_persons): 쌍 75개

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

### docs/failure_log.md

파일 없음.

## 4. 분할별·클래스별 개수

### 4.1 클립: 사람 × 세트 × 부위·동작 (출처 `data/processed/day1204/manifest.csv`, 파일명 정답)

| 사람 | 역할 | 세트 | 가장자리 touch | 잎맥 touch | 잎면 touch | 잎면 hover | 지나감 pass | 합 (평가 제외) |
|---|---|---|---|---|---|---|---|---|
| p01 | 시험(lock)·조명 | lock | 12 | 12 | 12 | 4 | 4 | 44 |
| p01 | 시험(lock)·조명 | bright | 2 | 2 | 2 | 0 | 0 | 6 |
| p01 | 시험(lock)·조명 | dark | 2 | 2 | 2 | 0 | 0 | 6 |
| p02 | 시험(lock)·조명 | lock | 12 | 12 | 12 | 4 | 4 | 44 (1) |
| p02 | 시험(lock)·조명 | bright | 2 | 2 | 2 | 0 | 0 | 6 |
| p02 | 시험(lock)·조명 | dark | 2 | 2 | 2 | 0 | 0 | 6 |
| p03 | 학습(train) | train | 12 | 12 | 12 | 4 | 4 | 44 |
| p04 | 검증(val) → 최종 재학습에 포함 | train | 12 | 12 | 12 | 4 | 4 | 44 |
| 합 | | | 56 | 56 | 56 | 16 | 16 | 200 (1) |

- 평가 제외 1개: `p02_leafA_lock_L_none_pass_02` — 녹화가 잘림: 영상 33프레임(1.1초), 시각표 구간 8.44초. 손이 마지막 몇 프레임에야 화면 왼쪽 아래에서 들어오고 지나가는 동작이 안 보임 (배경차분 손 검출 0프레임). 평가에서만 제외, 파일은 그대로. (`pipeline1204/exclude_clips.csv`)
- 왼쪽(L)·오른쪽(R) 잎은 touch 부위마다 반씩이다(평가 클립 표 기준 lock 사람당 정답 LE/LV/LB/RE/RV/RB 각 6, 조명 세트 사람·조명당 각 1).
- 평가에 들어간 클립: lock 87 (p01 44 + p02 43), bright 12, dark 12 → `clip_results.csv` 와 일치.

### 4.2 손톱 박스 이미지 (프레임) 장수

| 데이터셋 | 분할 | 사람 | 이미지 | 박스 있음 | 손 없음(박스 없음) |
|---|---|---|---|---|---|
| day1204_main | train | p03 | 253 | 201 | 52 |
| day1204_main | val | p04 | 347 | 282 | 65 |
| day1204_lock | test | p01 | 366 | 328 | 38 |
| day1204_lock | test | p02 | 388 | 284 | 104 |

- 출처: `data/processed/fingertip/<데이터셋>/images|labels/<분할>/`, 사람 확인(reviewed) 라벨만. day1204_lock 은 p01·p02 의 lock+조명 프레임이고 평가의 손끝 정답에만 쓰였다.
- YOLO 학습 입력은 이 프레임에서 잎 ROI 를 자른 크롭이다(양성 = 박스 있는 크롭, 음성 = 같은 수의 빈 크롭):

| 크롭 데이터셋 | 쓰인 모델 | train 파일 (사람) | val 파일 (사람) | 양성+음성 (retrain_compare.md) |
|---|---|---|---|---|
| `roi_dataset` | day1204_main (선택용 2차) | 374 (p03 374) | 528 (p04 528) | train 187+187, val 264+264 |
| `roi_dataset_full` | day1204_full (최종) | 902 (p03 378, p04 524) | 528 (p04 528) | train 451+451, val 264+264 |
| (보관 없음) | 첫 모델 401장 | – | – | train 122+122, val 183+183 |

### 4.3 p01·p02 가 학습·조정에 쓰이지 않았는지 확인

| 확인 대상 | 실제 값 | 판정 |
|---|---|---|
| 학습 세션 목록 `data/processed/day1204/sessions_main.csv` | p03 44, p04 44 | p01·p02 없음 |
| 손톱 학습 분할 `fingertip/day1204_main/split.csv` | p03=train 253, p04=val 347 | p01·p02 없음 |
| YOLO 크롭 `roi_dataset` 파일명 앞 사람 | p03 374, p04 528 | p01·p02 없음 |
| YOLO 크롭 `roi_dataset_full` 파일명 앞 사람 | p03 378, p04 1052 | p01·p02 없음 |
| `model/fingertip_runs/day1204_main/args.yaml` 학습 데이터 | …/day1204_main/roi_dataset/data.yaml | 위 크롭 데이터셋 |
| `model/fingertip_runs/day1204_full/args.yaml` 학습 데이터 | …/day1204_main/roi_dataset_full/data.yaml | 위 크롭 데이터셋 |
| v3 d 선택 클립 `outputs/day1204/choose_d_clips.csv` | p03 308, p04 308 | p03·p04 만 (7개 d × 88클립) |
| d 선택 클립 로그 `outputs/day1204/choose_d_logs/` 파일명 | p03 88, p04 132 | p03·p04 만 |
| min-conf 선택 (choose_conf.md) | val 크롭 528장 (= roi_dataset val, p04) | p01·p02 없음 |
| epoch 선택 (choose_epochs.md) | day1204_main 의 p04 val 곡선 | p01·p02 없음 |
| YOLO d 선택 (choose_d_yolo.md) | 클립 44개, 사람 ['p04'] | p01·p02 없음 |
| 학습 로그 `train_run_1205b/01_train.log` 3–4줄 | lock 분할 {'train': [], 'val': [], 'test': ['p01','p02']}, 이미지 train 0 / val 0 / test 754 | lock 은 test 로만 분할됨 |

- 코드에서도 막혀 있다(원문 `pipeline1204/README.md`): lock 이 학습 세트에 섞이면 `make_sessions.py` 가 중단, lock 데이터셋은 `train.py` 가 거부, `choose_d.py` 는 train 버킷만 씀.
- 결론(위 파일 기준): p01·p02 는 학습·epoch·min-conf·d 선택 어디에도 들어가지 않았다. 동결 시각(12:23:43) 이후 바뀐 선택 파일도 없다.
- 단, 이 확인은 남아 있는 파일과 로그로만 한 것이다. 첫 모델(401장)의 크롭 데이터셋은 보관돼 있지 않아 파일명으로는 확인하지 못했다(그 실행의 choose 파일은 p04 val·p03/p04 클립만 적고 있음).

## 5. 부록 G 코드 발췌 (줄 번호는 2026-12-10 현재 파일 기준)

### G-1 확신도 게이트 (YOLO 손끝, `--min-conf`)

#### YoloGatedFinder.find_side: 손 있는 잎에만 YOLO, 최고 박스 신뢰도 < min_conf 이면 gated — `realtime/leafscore_rt.py:140-164`

```python
 140      def find_side(self, frame, side, shift=True):
 141          self.src[side] = "none"; self.conf[side] = None; self.gated[side] = False
 142          base = super().find_side(frame, side, shift=False)       # 손이 있는 잎인지 + 손가락 축 (이동 없이)
 143          self.bg_raw[side] = base
 144          if base is None:
 145              return None
 146          x0, y0, x1, y1 = ROI[side]
 147          crop = np.ascontiguousarray(frame[y0:y1, x0:x1])
 148          r = self.model.predict(crop, imgsz=self.imgsz, conf=self.floor, device=self.device, verbose=False)[0]
 149          self.n_yolo += 1
 150          if r.boxes is None or len(r.boxes) == 0:
 151              self.n_nobox += 1
 152              if self.fallback != "bg":
 153                  return None
 154              self.src[side] = "bg_fallback"
 155              return super().find_side(frame, side, shift=True)
 156          i = int(r.boxes.conf.argmax()); c = float(r.boxes.conf[i]); self.conf[side] = c
 157          if c < self.min_conf:
 158              self.gated[side] = True; self.src[side] = "gated"; self.n_gated += 1
 159              return None
 160          cx, cy = r.boxes.xywh[i].tolist()[:2]; ax, ay = self.axis.get(side, (0.0, 1.0))
 161          if shift and self.d > 0:
 162              cx, cy = cx + self.d * ax, cy + self.d * ay            # 박스 중심을 손가락 안쪽으로 d px
 163          self.src[side] = "yolo"
 164          return (side, int(round(cx)) + x0, int(round(cy)) + y0, base[3])
```

#### 두 잎 모드: gated 잎은 이 프레임 X(무음) — `realtime/leafscore_rt.py:683-685`

```python
 683                  if yolo_mode and args.gate_mode == "immediate":
 684                      actives = {sd: (None if finder.gated[sd] else actives[sd]) for sd in ("L", "R")}     # 확신도 미달 잎은 이 프레임 X(무음)
 685                  dec = "|".join(decision_str(actives[sd]) for sd in ("L", "R")); payload = state_line(actives)
```

#### 단일 모드: 규칙 판정 뒤 gated 이면 X — `realtime/leafscore_rt.py:697-700`

```python
 697                  active = rule.update(ratios, ok_speed)
 698                  dec = decision_str(active); payload = dec; model_dec = dec
 699                  if yolo_mode and args.gate_mode == "immediate" and any(finder.gated.values()):
 700                      dec = "X"; payload = "X"                                                              # 확신도 미달 → 이 프레임 X(무음)
```

### G-2 결정 함수 (실시간 진입·유지·해제)

#### StreamRule.__init__ / update — `realtime/leafscore_rt.py:262-291`

```python
 262      def __init__(self, fps, theta=BASELINE["theta"], T=BASELINE["T"], entry_s=BASELINE["entry_s"], release=RELEASE_FRAMES, hold=True):
 263          dt = 1.0 / fps
 264          self.theta = theta
 265          self.t_frames = int(math.ceil(T / dt - 1e-9))
 266          self.entry_frames = int(math.ceil(entry_s / dt - 1e-9))
 267          self.release = release; self.hold = hold
 268          self.run_key = None; self.run_len = 0; self.none_count = 0; self.active = None
 269  
 270      def update(self, ratios, speed_ok):
 271          pos = frame_region(ratios, self.theta) if ratios is not None else None     # 손끝 위치 라벨 (속도 무관)
 272          key = pos if speed_ok else None                                             # 진입에 쓰는 라벨 (속도 억제 적용)
 273          if not self.hold:
 274              return self._legacy(key)
 275          if self.active is not None and pos is not None:
 276              self.none_count = 0                                                     # 어떤 부위든 안에 있으면 풀림 카운트 없음
 277              if pos == self.active:
 278                  self.run_key = None; self.run_len = 0                               # 같은 부위: 유지
 279                  return self.active
 280          elif pos is None:
 281              self.none_count += 1
 282              if self.active is not None and self.none_count >= self.release:
 283                  self.active = None
 284          if key is None:
 285              self.run_key = None; self.run_len = 0
 286          else:
 287              if key == self.run_key: self.run_len += 1
 288              else: self.run_key = key; self.run_len = 1
 289              if self.run_len - self.entry_frames >= self.t_frames:
 290                  self.active = key                                                   # 새 부위 진입 조건 충족 → 바로 전환
 291          return self.active
```

#### decision_str: 판정 → 시리얼 글자 — `realtime/leafscore_rt.py:312-313`

```python
 312  def decision_str(active):
 313      return "X" if active is None else active[0] + SEND[active[1]]   # 예 ("L","edge") -> "LE"
```

### G-3 기준선 규칙 함수 (`baseline/overlap_rule.py`)

#### overlap_ratio_mask: 손끝 정사각형 박스와 부위 영역 겹침 비율 — `baseline/overlap_rule.py:23-33`

```python
  23  def overlap_ratio_mask(cx, cy, side, region_mask):
  24      """정사각형 박스(중심 cx,cy, 한 변 side) 중 region_mask(bool HxW) 안에 있는 비율."""
  25      H, W = region_mask.shape
  26      half = side / 2.0
  27      x0, x1 = int(round(cx - half)), int(round(cx + half))
  28      y0, y1 = int(round(cy - half)), int(round(cy + half))
  29      area = max(1, (x1 - x0) * (y1 - y0))
  30      xa, xb, ya, yb = max(x0, 0), min(x1, W), max(y0, 0), min(y1, H)
  31      if xb <= xa or yb <= ya:
  32          return 0.0
  33      return float(region_mask[ya:yb, xa:xb].sum()) / area
```

#### frame_region (θ) / detect_events (T, 진입·재발화 억제) — `baseline/overlap_rule.py:47-83`

```python
  47  def frame_region(ratios, theta):
  48      """ratios: {부위: 비율}. 최대 >= theta 이면 그 부위, 아니면 None. 동률은 앞선 키 우선."""
  49      if not ratios:
  50          return None
  51      r = max(ratios, key=lambda k: ratios[k])
  52      return r if ratios[r] >= theta else None
  53  
  54  
  55  def detect_events(labels, ok, dt, T, entry=False, entry_s=0.2, refire=False):
  56      """labels: 프레임별 부위 문자열 또는 None(없음/미검출). ok: 프레임별 bool (속도 조건 등, 거짓이면 None 처리).
  57      반환: [(region, start_idx, end_idx_inclusive)] 중 지속시간 >= T 인 것."""
  58      lab = [l if (o and l is not None) else None for l, o in zip(labels, ok)]
  59      n = len(lab)
  60      # 연속 구간
  61      runs = []
  62      i = 0
  63      while i < n:
  64          if lab[i] is None:
  65              i += 1
  66              continue
  67          j = i
  68          while j + 1 < n and lab[j + 1] == lab[i]:
  69              j += 1
  70          runs.append([lab[i], i, j])
  71          i = j + 1
  72      if entry:  # 새 부위 진입 직후 entry_s 는 세지 않음
  73          k = int(math.ceil(entry_s / dt))
  74          runs = [[r, a + k, b] for r, a, b in runs if b - (a + k) + 1 > 0]
  75      if refire:  # 같은 부위는 다른 부위 구간이 사이에 끼기 전까지 합침
  76          merged = []
  77          for r in runs:
  78              if merged and merged[-1][0] == r[0]:
  79                  merged[-1][2] = r[2]
  80              else:
  81                  merged.append(list(r))
  82          runs = merged
  83      return [(r, a, b) for r, a, b in runs if (b - a + 1) * dt >= T - 1e-9]
```

## 6. 공개용 저장소 초안

- 위치: `public_repo_draft/` (새 폴더, git 저장소 아님, 커밋·푸시 안 함). 파일 94개, 648K.
- 넣은 것: realtime/ baseline/ fingertip/ pipeline1204/ (파이썬·md·설정, __pycache__ 제외), arduino/LeafScore_UNO_v5_dual (스케치·README·테스트 스텁), arduino/LeafScore_UNO_v4_cam, config.yaml, requirements.txt, docs/ 4개(지표 선언·라벨 규칙·PI-PROTOCOL-v2·loop_log_columns), results/ (eval_final report.md·clip_results.csv, FROZEN_eval_config.json, DEPLOY_ncnn_1205.json, min_conf.txt, 선택 기록 md, lock 일치도 report.md), 새 README.md(재현 순서·배선 핀표·실행 명령).
- 뺀 것: 영상·손 이미지·라벨 이미지, 모델 가중치(.pt·NCNN), 부위 지도(.npy·배경 jpg), tools/(hand_landmarker.task 포함), model/, 라벨 zip, 원본 data/. 이미지·영상·가중치 확장자 파일 0개 확인.
- 공개본 사본에서만 바꾼 것: 개인 경로 `/Users/…/leaf-score-acdt 2` → `<프로젝트 폴더>`, Pi 주소 `<user>@<pi-host>` → `<user>@<pi-host>.local` (pipeline1204/README.md, pipeline1204/PI_YOLO_BENCH.md, realtime/README.md). 원본은 그대로.
- 공개 전 사람이 정할 것: 일부 문서에 팀원 이름(라벨 묶음 이름 packA/packB/packC, 한글 이름)이 남아 있음 — docs/labeling_rulebook_draft.md, pipeline1204/README.md, realtime/REGION_RF_INTEGRATION.md, results/label_agreement/day1204_lock_report.md. 라이선스 파일 없음. 부위 지도·가중치 없이는 실행 재현이 안 됨.

파일 목록:

```
./README.md
./arduino/LeafScore_UNO_v4_cam/.DS_Store
./arduino/LeafScore_UNO_v4_cam/LeafScore_UNO_v4_cam.ino
./arduino/LeafScore_UNO_v5_dual/COMPILE-RESULTS.txt
./arduino/LeafScore_UNO_v5_dual/LeafScore_UNO_v5_dual.ino
./arduino/LeafScore_UNO_v5_dual/README-ko.md
./arduino/LeafScore_UNO_v5_dual/SHA256.json
./arduino/LeafScore_UNO_v5_dual/TEST-RESULTS.txt
./arduino/LeafScore_UNO_v5_dual/VALIDATION.txt
./arduino/LeafScore_UNO_v5_dual/tests/stubs/Arduino.h
./arduino/LeafScore_UNO_v5_dual/tests/stubs/CapacitiveSensor.h
./arduino/LeafScore_UNO_v5_dual/tests/stubs/DFRobotDFPlayerMini.h
./arduino/LeafScore_UNO_v5_dual/tests/stubs/SoftwareSerial.h
./arduino/LeafScore_UNO_v5_dual/tests/test_behavior.cpp
./baseline/.gitkeep
./baseline/error_check.py
./baseline/eval_k_and_errors.py
./baseline/eval_overlap.py
./baseline/eval_suppression_combo.py
./baseline/eval_v1_v2.py
./baseline/overlap_rule.py
./baseline/test_overlap_rule.py
./config.yaml
./docs/PI-PROTOCOL-v2.md
./docs/labeling_rulebook_draft.md
./docs/loop_log_columns.md
./docs/metrics_declaration_draft.md
./fingertip/LABELING_TOOL.md
./fingertip/common.py
./fingertip/config_rehearsal.yaml
./fingertip/evaluate.py
./fingertip/export_pi.md
./fingertip/extract_frames.py
./fingertip/label_tool.py
./fingertip/make_sessions_rehearsal.py
./fingertip/prelabel.py
./fingertip/sessions_rehearsal.csv
./fingertip/split.py
./fingertip/train.py
./pipeline1204/PI_YOLO_BENCH.md
./pipeline1204/README.md
./pipeline1204/agreement_report.py
./pipeline1204/build_maps.py
./pipeline1204/choose_conf.py
./pipeline1204/choose_d.py
./pipeline1204/choose_epochs.py
./pipeline1204/common.py
./pipeline1204/compare_runs.py
./pipeline1204/electrode_simul_touch.py
./pipeline1204/eval_final.py
./pipeline1204/evaluate.py
./pipeline1204/exclude_clips.csv
./pipeline1204/frame_table.py
./pipeline1204/freeze_eval_config.py
./pipeline1204/index_raw.py
./pipeline1204/make_full_config.py
./pipeline1204/make_label_packs.py
./pipeline1204/make_rehearsal_raw.py
./pipeline1204/make_roi_dataset.py
./pipeline1204/make_sessions.py
./pipeline1204/map_options.json
./pipeline1204/merge_label_packs.py
./pipeline1204/run.sh
./pipeline1204/unzip_done.py
./realtime/README.md
./realtime/REGION_RF_INTEGRATION.md
./realtime/bench_yolo_pi.py
./realtime/eval_pi_pilot_shift.py
./realtime/eval_tipsource.py
./realtime/leafscore_rt.py
./realtime/make_bg_median.py
./realtime/make_regions_pi.py
./realtime/region_rf.py
./realtime/replay_csv.py
./realtime/run_pilot_clips.py
./realtime/test_rule.py
./realtime/tip_shift.py
./realtime/tip_yolo.py
./requirements.txt
./results/DEPLOY_ncnn_1205.json
./results/FROZEN_eval_config.json
./results/eval_final/clip_results.csv
./results/eval_final/report.md
./results/label_agreement/day1204_lock_report.md
./results/min_conf.txt
./results/selection/choose_conf.md
./results/selection/choose_d.md
./results/selection/choose_d_yolo.md
./results/selection/choose_epochs.md
./results/selection/prev401/choose_conf.md
./results/selection/prev401/choose_d.md
./results/selection/prev401/choose_d_yolo.md
./results/selection/prev401/choose_epochs.md
./results/selection/retrain_compare.md
```

