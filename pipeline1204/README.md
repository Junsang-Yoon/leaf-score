# 12/4 촬영 데이터 처리 파이프라인

촬영본이 `data/raw_1204/` 에 들어온 뒤 **한 단계씩** 실행한다 (`pipeline1204/run.sh <단계>`). 원본은 읽기만 하고 가공물은 `data/processed/day1204/`, 표는 `outputs/day1204/` 에 쓴다.
**이 파이프라인은 data/pilot/20261201_pi 로 가짜 이름·가짜 사람 ID 를 붙여 끝까지 도는지만 시험했다 (파이프라인 시험용, 성능 아님).** 진짜 촬영본으로는 아직 한 번도 안 돌렸다.

## 입력 이름 규칙 (`common.py` 가 검사, 어긋나면 `index_problems.txt` 에 기록)
- 클립: `{사람}_{잎}_{모드}_{L|R}_{edge|vein|blade|none}_{touch|hover|pass}_{번호}.mp4` — 사람·잎·모드에 밑줄(`_`) 금지
- 빈 화면: `{사람}_{잎}_{모드}_empty.mp4` (사람·잎·모드가 같은 클립의 배경과 지도에 쓰임)
- 모드: `lock`(시험용, p01·p02) / `train` / `bright` / `dark` / `newleaf`
- `clips_index.csv`(클립 시각), `arduino_{사람}.csv`(`pi_epoch_s,line`) 도 `data/raw_1204/` 에 둔다.
- 영상은 카메라 180° 뒤집기가 이미 적용된 것으로 가정 (확인 못 함, 지도도 같은 영상으로 만들므로 일관되면 됨).
- 정답: touch → 그 잎·부위(예 `L_edge_touch` → `LE`), hover·pass → 판정 없음(`X`). 출처는 파일명.

## lock 분리 (코드로 강제)
- 사람이 p01·p02 이거나 모드가 lock 이면 모든 클립이 `lock` 버킷. 학습용 데이터셋(`*_main`)에는 `train` 모드만 들어가고, lock 이 섞이면 `make_sessions.py` 가 중단한다.
- lock 데이터셋(`*_lock`)은 `train.py` 가 거부하고, `choose_d.py` 는 train 버킷만 쓴다. lock 은 `evaluate.py` 에서 채점에만 쓰인다. lock 프레임·라벨은 `data/processed/fingertip/<이름>_lock/` 에 따로 있다.
- lock 라벨은 기본적으로 초안 없이 만든다 (`draft_labels: false`, 켜려면 `make_sessions.py --draft-lock`) — 규칙서 6절 **[결정 필요]**.

## 단계 순서
| 순서 | 명령 | 하는 일 | 결과 |
|---|---|---|---|
| 1 | `pipeline1204/run.sh prepare [--val-persons p05]` | 이름 점검 → 사람별 지도(+map_final 과 차이표) → 학습/lock 세트 → 프레임 추출 → 초안 박스 | `manifest.csv`, `index_problems.txt`, `maps/`, `outputs/day1204/map_diff.md`, `data/processed/fingertip/day1204_{main,lock}/` |
| 2 | `run.sh packs 이름1 이름2 [이름3]` | 학습 세트를 클립 단위로 나눠 라벨 묶음 zip (10% 이중 라벨) | `.../day1204_main/label_packs/<이름>.zip` |
| 2b | `run.sh packs-lock 이름1 이름2` | 시험(lock) 세트 묶음 (초안 없음) | `.../day1204_lock/label_packs/` |
| 3 | 라벨러가 `fingertip/label_tool.py` 로 수정 | `docs/labeling_howto_1204.md` | 돌려받은 `labels/ reviewed.csv pack.json` |
| 4 | `run.sh merge <돌려받은 묶음 폴더들>` (lock 은 `merge-lock`) | 라벨 합치기, 이중 라벨 일치도 | `labels_all/`, `reviewed.csv`, `outputs/day1204/label_agreement/` |
| 5 | `run.sh choosed` | v3 의 d 비율을 train 클립으로만 다시 고르기 | `outputs/day1204/choose_d.md` |
| 6 | `run.sh train [에폭]` | 사람 단위 train/val 분할 → YOLO11n(`model/pretrained/yolo11n.pt`) 학습 | `model/fingertip_runs/day1204_main/weights/best.pt` |
| 7 | `run.sh eval [v3 비율]` | v2 / v3 / YOLO 를 같은 클립·같은 판정 경로로 채점 (lock, bright, dark, newleaf) + 클립 부트스트랩 CI + 전극 비교 | `outputs/day1204/evaluate.md`, `clip_results.csv`, `electrode_vs_camera.csv` |

파이썬은 `.venv`(판정·지도·분석)와 `envs/yolo`(ultralytics) 를 `run.sh` 가 알아서 고른다. 라벨링 도구는 라벨러 컴퓨터에서 OpenCV 만 있으면 된다.
시험용 실행: `DAY1204_NAME=day1204_rehearsal DAY1204_RAW=data/raw_1204_rehearsal pipeline1204/run.sh <단계>` (먼저 `.venv/bin/python pipeline1204/make_rehearsal_raw.py`).

## 알아 둘 가정·미확인 (추정/확인 못 함)
- `map_final` = `data/processed/regions_pi_final2`, 사람별 지도 옵션 = `pipeline1204/map_options.json` (leafA 만; 잎을 바꾸면 주맥 좌표를 다시 정해 이 파일을 고친다). 이 파일의 `--open-px 15` 는 사용자가 준 옵션이 아니라 12/4 p01 점검에서 내가 추가한 값(없으면 배경 덩어리가 잎에 붙음) — 확인 필요.
- `clips_index.csv` 열 = `name,person,mode,leaf,side,part,type,rep,t_start,t_end` (Pi epoch 초, 사용자 확인). 영상 길이가 시각표 구간보다 약 0.8초 짧음 → 전극 정렬 오프셋 확인 필요.
- **전극 배선 (12/4 사용자 확인)**: touch2(A1) = 왼쪽 잎 L, touch1(A0) = 오른쪽 잎 R — v5 코드 가정과 반대, 오늘은 배선을 안 바꾸고 `--electrode-map` 기본값을 `L=2,R=1` 로 함, 촬영 후 수정 예정.
- 전극 파일 `arduino_<사람>.csv`: `A0=… touch=… fault=… A1=…` (시험용 스케치, p01, 간격 약 0.5초)와 `LOG,…`(v4/v5, `LOG2` 가 있으면 v5 dual) 를 형식별로 읽고, 평가 표(`evaluate.md`)에 사람별 형식·샘플 수·간격을 남긴다. 사람마다 UNO 코드 버전이 다를 수 있다.
- **영상 시작 시각 = `t_end` − 영상 길이** (rec.sh 카메라 시작 지연으로 추정, 12/4 결정): manifest 의 `cam_start_epoch` 열. 전극 비교와 배선 점검은 이 시각부터 `t_end` 까지를 쓴다.
- YOLO 박스 중심을 손끝으로 쓴다(`realtime/tip_yolo.py`). 손톱 박스 중심은 손톱 앞끝보다 안쪽이라 판정 위치가 달라질 수 있다 — 평가에서 v2/v3 와 같이 비교되므로 결과로 확인한다.
- 시험(lock) 클립 수가 적으면 부트스트랩 구간이 매우 넓다. 숫자는 구간과 함께만 읽는다.
- 라벨 도구 창(GUI)은 이 환경에서 실제로 띄워 보지 못했다 (묶음 로딩·라벨 읽기/쓰기만 시험).

## 12/4 저녁 현재 상태와 라벨이 온 뒤 순서
**지금까지 한 것 (진짜 촬영본)**: `run.sh prepare --val-persons p04` 완료 → 클립 200개(lock 88 = p01·p02 각 44, 조명 light 24 = p01·p02 의 bright·dark 각 6, train 88 = p03·p04 각 44) + empty 8개, 이름 점검 문제 0건, 사람별 지도 8개, 프레임 추출: 학습용 600장 (손 480 / 손 없음 120), 시험용(lock + 조명) 754장 (손 603 / 손 없음 151). 학습 세트에 lock·조명은 들어가지 않는다 (`make_sessions.py` 가 섞이면 중단, `train.py` 가 시험 데이터셋을 거부).
라벨 묶음(zip)은 `data/processed/fingertip/day1204_main/label_packs/<이름>_TRAIN.zip` (packA·packB·packC, 초안 있음), `data/processed/fingertip/day1204_lock/label_packs/<이름>_TEST.zip` (packA·packB, 초안 없음). 이중 라벨 10% 포함.

**라벨이 온 뒤 순서** (돌려받은 `<이름>_TRAIN_done.zip` / `<이름>_TEST_done.zip` 을 `returned/` 아래에 풀어 놓았다고 가정, 예: `returned/packA_TRAIN/{labels,reviewed.csv,pack.json,pack.csv}`)
```
cd "<프로젝트 폴더>"
# 1) 학습용 라벨 합치기 + 이중 라벨 일치도 (부위 κ 용 지도는 아무 학습 사람 지도)
pipeline1204/run.sh merge returned/packA_TRAIN returned/packB_TRAIN returned/packC_TRAIN --map-prefix data/processed/day1204/maps/p03_leafA_train/pi_empty01
#    → "사람이 확인 안 한 primary 0장" 이어야 함. 합격 여부: outputs/day1204/label_agreement/day1204_main/summary.csv (중심 거리 중앙값 ≤ 6px 그리고 IoU≥0.5 비율 ≥ 90%). 불합격이면 규칙서를 고치고 재라벨.
# 2) 시험용(lock + 조명) 라벨 합치기 + 일치도
pipeline1204/run.sh merge-lock returned/packA_TEST returned/packB_TEST --map-prefix data/processed/day1204/maps/p01_leafA_lock/pi_empty01
#    → outputs/day1204/label_agreement/day1204_lock/summary.csv
# 3) v3 의 d 비율 고르기 (학습 클립 p03·p04 만, lock·조명 미사용). 추천을 보고 사람이 정함
pipeline1204/run.sh choosed
# 4) 사람 단위 분할(train p03 / val p04) → 잎 ROI 크롭 데이터셋 → YOLO11n 학습 (에폭 인자, 예 100). 시험용 데이터셋은 학습 안 함
pipeline1204/run.sh train 100
# 5) YOLO 박스 중심 d-이동 고르기 (학습에 안 쓴 사람 p04 클립만)
pipeline1204/run.sh choosed-yolo model/fingertip_runs/day1204_main/weights/best.pt p04
# 6) 평가: v2 / v3 / YOLO 를 lock, bright, dark 세트에서 같은 판정 경로로 (v3 d, YOLO d 는 3·5번에서 정한 값)
pipeline1204/run.sh eval <v3 d> <yolo d>        # 예: pipeline1204/run.sh eval 0.04 0.02
#    → outputs/day1204/evaluate.md (클립 부트스트랩 CI, 전극 비교, 전극 기록 형식)
```
- 3번 → 6번 사이에 lock·조명 결과를 보고 d·conf·fallback 을 바꾸지 않는다 (한 번 정한 값 고정).
- `val` 사람이 p04 한 명뿐이라 val 점수가 거칠다. 최종 모델을 p03+p04 로 다시 학습할지는 사람이 결정 (지금은 구현 안 함).
- p02 의 `L_none_pass_02`(영상 33프레임), `R_none_pass_01`(112프레임)은 시각표 구간(약 5.5초)보다 영상이 훨씬 짧다 — 확인 필요.

## 12/4 밤: 최종 재학습 순서 · 평가 제외 · 로그
- **epoch·conf·d 를 p04 한 명(val)으로 고른 뒤, 그 설정 그대로 p03+p04 전체로 최종 모델을 다시 학습한다** (lock·조명·newleaf 는 어느 단계에서도 쓰지 않음):
  ```
  pipeline1204/run.sh train 100                          # p03 학습 / p04 val
  pipeline1204/run.sh choose-epochs                      # p04 val mAP50-95 최고 epoch → model/fingertip_runs/day1204_main/chosen_epochs.txt
  pipeline1204/run.sh choose-conf                        # p04 val ROI 크롭에서 --min-conf (F1 최고) → .../day1204_main/min_conf.txt
  pipeline1204/run.sh choosed-yolo model/fingertip_runs/day1204_main/weights/best.pt p04     # YOLO 박스 중심 d (p04 클립)
  pipeline1204/run.sh trainfull                          # 같은 설정(epoch = chosen_epochs)으로 p03+p04 전체 → model/fingertip_runs/day1204_full (min_conf.txt 복사)
  pipeline1204/run.sh eval <v3 d> <yolo d>               # day1204_full 가중치가 있으면 그것으로, 없으면 day1204_main 으로 평가
  ```
  재학습한 모델의 val(p04) 점수는 train 에도 p04 가 들어 있어 **독립 평가가 아니다** (모니터링용). 한 번 고른 epoch·conf·d 는 lock·조명 결과를 보고 바꾸지 않는다.
- **평가 제외 표시**: `pipeline1204/exclude_clips.csv` 에 적힌 클립은 평가·d 선택에서 빠진다 (파일은 지우지 않음). 현재 `p02_leafA_lock_L_none_pass_02` (영상 33프레임, 손 동작이 안 보임). `p02_leafA_lock_R_none_pass_01` (112프레임)은 지나가는 손이 보여서 그대로 사용.
- 프레임 수 표: `outputs/day1204/frame_counts.md` (`pipeline1204/frame_table.py`).
- 실시간 `--tip yolo` 로그의 그림자 기준선·gated·serial_ok·전력 열은 `docs/loop_log_columns.md`.

## 12/5: 라벨 담당과 부분 합치기
- 담당 기록: `docs/label_assignments.md` (TRAIN = labelerA(`packA`) / labelerB(`packB`) / labelerC(`packC`, 미도착), TEST = labelerA(`packA`) / labelerB(`packB`, 미도착)). 묶음 이름은 처음 배정 그대로이고 실제 라벨러는 그 문서의 표를 본다.
- Windows `Compress-Archive` 로 만든 zip 은 안 경로가 `labels\파일명` 이라 `unzip` 이 못 푼다 → 파이썬 `zipfile` 로 `\` 를 `/` 로 바꿔(`..` 경로는 거부) 풀었다.
- **일부 묶음만 왔을 때**: `merge` 는 온 묶음의 라벨만 `labels_all` 에 넣고 안 온 묶음 몫은 초안으로 남는다. `make_roi_dataset.py` 는 `reviewed.csv`(사람이 확인한 이미지 목록)에 있는 이미지만 학습에 쓴다 — 확인 안 된 초안은 학습하지 않는다. packC 묶음이 오면 `merge` 를 3벌로 다시 돌리고 `train` 을 다시 해야 한다.
- 시험(TEST) 세트: 온 묶음은 `data/processed/fingertip/day1204_lock/returned/` 에 풀어서 보관만 한다. packB TEST 가 올 때까지 `merge-lock`·`eval` 은 돌리지 않는다.
