# Leaf Score — 카메라로 잎의 어느 부위를 만졌는지 판정

> **검토하는 분은 [`REVIEW.md`](REVIEW.md)부터 읽어 주세요.** 주장별 근거 파일은 [`docs/evidence_map.md`](docs/evidence_map.md)에 정리했습니다.
>
> | 폴더 | 내용 |
> |---|---|
> | `results/` | 최종 평가·선택 기록·실시간 가동·시연 로그와 요약 ([`results/README.md`](results/README.md)) |
> | `models/` | 최종·배포 모델(`day1204_full`, NCNN 포함)과 선택용 모델(`day1204_main`), `SHA256SUMS.txt` |
> | `dataset_meta/` | 부위 지도(json·npy), 손톱 박스 라벨(txt), 클립 목록(manifest) — 이미지·영상 없음 |
> | `hardware/` | 부품·배선 표([`hardware/README.md`](hardware/README.md)), 배선도 `wiring_diagram.png`, 부품 번호를 붙인 장치 사진 `station_labelled.png`(사람 없음), SD 카드 정보 `sd_left_1208.csv`(음원 파일 이름·크기·md5·길이, 음원 자체는 없음) |
> | `docs/records/` | 실행·결정 기록 원문 ([`docs/records/README.md`](docs/records/README.md)) |
> | `tools/` | 세션 로그 요약 스크립트 `session_summary.py` |

## Quick start

- 재현: [재현 순서](#재현-순서) → [실행 명령](#실행-명령) (Pi 실시간 루프·UNO 업로드)
- 배선도: [`hardware/wiring_diagram.png`](hardware/wiring_diagram.png), 장치 사진과 부품 표: [`hardware/README.md`](hardware/README.md)
- 데이터 시트: [`docs/data_sheet.md`](docs/data_sheet.md) (보고서 4절과 같은 내용)
- 라벨링 규칙: [`docs/labeling_rulebook_draft.md`](docs/labeling_rulebook_draft.md)
- 실패 기록: [`docs/failures.md`](docs/failures.md)

보드에 고정한 잎 두 장을 위에서 찍고, 손끝이 가장자리(edge)·잎맥(vein)·잎면(blade) 중 어디를 만졌는지 판정한 뒤 Arduino UNO 로 부위 소리를 재생한다. Raspberry Pi 5 + Camera Module 3 에서 실시간으로 돈다.

> 이 저장소에는 모델 가중치(`models/`), 부위 지도(json·npy, `dataset_meta/maps/`), 손톱 박스 라벨(txt, `dataset_meta/labels/`)이 들어 있다. 원본 촬영 영상·손 이미지·라벨 이미지·음원·키 파일은 없다. 그래서 영상을 입력으로 하는 재실행은 그대로는 되지 않고, 같은 형식의 데이터를 직접 찍어야 한다.

## 방법 세 가지 (같은 판정 규칙, 손끝을 찾는 방식만 다름)

| 이름 | 손끝 | 비고 |
|---|---|---|
| v2 (기준선) | 배경차분 + 피부색 손 덩어리의 끝점 | 비-ML |
| v3 | v2 손끝을 손가락 축 따라 d × 잎 길이만큼 안쪽으로 이동 (d = 0.06) | 비-ML |
| YOLO | 손이 보이는 잎 ROI 에서만 YOLO11n 손톱 박스 → 박스 중심 (+ d = 0.01), 확신도 < 0.35 이면 그 프레임 무음 | ML |

판정 규칙(세 방법 공통, 고정값): 손끝 정사각형 박스(한 변 = 잎 길이의 10%)와 부위 영역의 겹침 비율 최대 ≥ θ=0.3 인 부위가 T=0.1초 이어지면 판정, 이동 억제 3종(속도·진입 대기 0.2초·재발화 합치기). 코드: `baseline/overlap_rule.py`, 실시간판 `realtime/leafscore_rt.py` 의 `StreamRule`.

## 결과 요약 (설정 고정 후 1회 평가, `results/eval_final/report.md`)

클립 부위 정답률 [95% 구간, 클립 부트스트랩 2000회]. 정답 = 파일명에 적힌 실제 동작. 시험 사람(p01·p02)은 학습·선택에 쓰지 않았다.

| 세트 | 클립 | v2 | v3 | YOLO |
|---|---|---|---|---|
| lock (일반 조명) | 87 | 0.529 [0.425, 0.632] | 0.701 [0.609, 0.793] | 0.759 [0.667, 0.839] |
| bright | 12 | 0.500 | 0.583 | 0.750 |
| dark | 12 | 0.500 | 0.583 | 0.917 |
| bright+dark | 24 | 0.500 [0.292, 0.708] | 0.583 [0.375, 0.792] | 0.833 [0.667, 0.958] |

- 짝지은 차이: lock 에서 YOLO−v2 +0.230 [0.115, 0.345], YOLO−v3 +0.057 [−0.023, 0.138](0 포함). 조명 합계에서 YOLO−v2 +0.333, YOLO−v3 +0.250 (둘 다 0 미포함).
- 약점: 판정 없음이 정답인 hover·pass 클립(lock 15개)은 v2·v3 10/15, YOLO 7/15.
- 고정 설정: `results/FROZEN_eval_config.json`. 선택 기록: `results/selection/`. Pi 배포용 NCNN 해시: `results/DEPLOY_ncnn_1205.json`.

## 폴더

```
realtime/       Pi 실시간 루프 leafscore_rt.py, 부위 지도 만들기, 단위 테스트 test_rule.py
baseline/       겹침 규칙(비-ML)과 그 평가 코드
fingertip/      프레임 추출·초안 박스·라벨 도구·YOLO 학습
pipeline1204/   12/4 촬영본 처리 단계 (run.sh), 선택·동결·최종 평가
arduino/        LeafScore_UNO_v5_6_guides (데모 펌웨어 v5.6), LeafScore_UNO_v5_dual·LeafScore_UNO_v4_cam (이전 버전)
docs/           지표 선언, 라벨 규칙, Pi↔UNO 프로토콜, 로그 열 정의
results/        요약 결과만 (표·설정·해시, 이미지 없음)
config.yaml, requirements.txt
```

## 재현 순서

환경: 판정·지도·분석은 `.venv`(Python 3.11/3.12, `requirements.txt`), YOLO 는 `envs/yolo`(ultralytics 8.4.224, NCNN export 때 ncnn). `pipeline1204/run.sh` 가 둘을 골라 쓴다.

1. 촬영: `data/raw_1204/{사람}_{잎}_{모드}_{L|R}_{edge|vein|blade|none}_{touch|hover|pass}_{번호}.mp4` 와 같은 조건의 `{사람}_{잎}_{모드}_empty.mp4`. 모드 `lock`(시험 사람)·`train`·`bright`·`dark`. 자세한 규칙은 `pipeline1204/README.md`.
2. `pipeline1204/run.sh prepare --val-persons p04` — 이름 점검, 사람별 부위 지도, 학습/시험 세트, 프레임 추출, 초안 박스.
3. `run.sh packs <라벨러...>`, `run.sh packs-lock <라벨러...>` → `fingertip/label_tool.py` 로 손톱 박스 수정 (`docs/labeling_rulebook_draft.md`).
4. `run.sh merge <돌려받은 폴더...>`, `run.sh merge-lock <...>` — 합치기 + 이중 라벨 일치도.
5. `run.sh train 100` → `run.sh choose-epochs` → `run.sh choose-conf` → `run.sh choosed` (v3 d) → `run.sh choosed-yolo model/fingertip_runs/day1204_main/weights/best.pt p04` (YOLO d). 모두 학습 사람(p03·p04)만 쓴다.
6. `run.sh trainfull <고른 epoch>` — 같은 설정으로 p03+p04 전체 재학습.
7. 설정 고정: `.venv/bin/python pipeline1204/freeze_eval_config.py --v3-d 0.06 --yolo-weights model/fingertip_runs/day1204_full/weights/best.pt --yolo-shift 0.01`
8. 최종 평가 1회: `envs/yolo/bin/python pipeline1204/eval_final.py` (결과 폴더가 이미 있으면 거부).
9. Pi 용 export (imgsz 320): `envs/yolo/bin/python -c "from ultralytics import YOLO; YOLO('model/fingertip_runs/day1204_full/weights/best.pt').export(format='ncnn', imgsz=320)"`

## 펌웨어

**데모 펌웨어는 v5.6** (`arduino/LeafScore_UNO_v5_6_guides/LeafScore_UNO_v5_6_guides.ino`, md5 `ad4967d63466f0076a8a22033eaeabe5`). `LeafScore_UNO_v5_dual`·`LeafScore_UNO_v4_cam` 은 이전 버전이다.

업로드: Arduino IDE 에서 보드 Arduino Uno, 라이브러리 `CapacitiveSensor`, `DFRobotDFPlayerMini` 설치 후 업로드, 시리얼 모니터 115200.

## 배선 (Arduino UNO, v5.6 기준)

| 기능 | 핀 |
|---|---|
| 힌트 / 녹음 / 정지 버튼 | D2 / D3 / D4 (INPUT_PULLUP) |
| 빨강 / 파랑 LED | D5 / D6 |
| 전극 송신 (CapacitiveSensor) | D7 |
| 전극 수신: 왼쪽 잎 / 오른쪽 잎 | A1 / A0 |
| 왼쪽 DFPlayer | DFPlayer TX → UNO RX D10, UNO TX D11 → 1kΩ → DFPlayer RX |
| 오른쪽 DFPlayer | DFPlayer TX → UNO RX D8, UNO TX D9 → 1kΩ → DFPlayer RX |
| Pi ↔ UNO | USB 시리얼 115200 (`/dev/ttyACM0`), D0/D1 은 쓰지 않음 |

- 전극 좌우는 v5.6 주석 그대로다: `leaf1 LEFT = D7/A1, leaf2 RIGHT = D7/A0. Physical wiring stays as measured.`

## 소리 파일 (SD 카드 두 장 모두 `/mp3/`)

| 파일 | 내용 |
|---|---|
| 0101 / 0102 / 0103 | LE / LV / LB (왼쪽 잎 가장자리 / 잎맥 / 잎면) |
| 0104 / 0105 / 0106 | RE / RV / RB (오른쪽 잎 가장자리 / 잎맥 / 잎면) |
| 0201 / 0202 / 0203 | 가장자리 / 잎맥 / 잎면 힌트 |
| 0301 / 0302 | 인트로 / 아웃트로 |

- 펌웨어 안의 21–23·31–33 은 내부 코드이고 파일 번호가 아니다.
- 전극이 닿았는데 카메라 부위가 400 ms 동안 없으면 그 잎의 가장자리 파일(왼쪽 0101, 오른쪽 0104)을 기본음으로 재생한다.

## 실행 명령

Pi 5 (Raspberry Pi OS 64-bit, Camera Module 3). 필요한 것: `realtime/`, `baseline/overlap_rule.py`, 부위 지도 폴더(빈 보드 영상으로 `realtime/make_regions_pi.py` 가 만듦), NCNN 모델 폴더.

```bash
# 맥 → Pi 복사 (프로젝트 폴더에서)
rsync -avR -e "ssh -6" --exclude='__pycache__' realtime baseline/overlap_rule.py data/processed/<지도 폴더> \
  model/fingertip_runs/day1204_full/weights/best_ncnn_model <user>@<pi-host>.local:~/leaf-score/

# Pi 에서 (시작 3초 동안 빈 화면 학습 — 손을 치울 것, 종료 Ctrl+C)
cd ~/leaf-score
~/venv-yolo/bin/python realtime/leafscore_rt.py --source pi --rotate180 \
  --regions data/processed/<지도 폴더>/pi_empty01 --serial /dev/ttyACM0 --arduino-log \
  --tip yolo --weights model/fingertip_runs/day1204_full/weights/best_ncnn_model \
  --min-conf 0.35 --tip-shift 0.01 --log outputs/realtime/yolo_check.csv

# 기준선 v3 로만 (YOLO 없이)
python3 realtime/leafscore_rt.py --source pi --rotate180 --regions data/processed/<지도 폴더>/pi_empty01 \
  --serial /dev/ttyACM0 --tip-shift 0.06 --log outputs/realtime/v3.csv

# 단위 테스트
python3 realtime/test_rule.py
```

- 시리얼 규약: 판정이 바뀔 때 + 0.5초마다 `LE|LV|LB|RE|RV|RB|X` 한 줄, `--dual` 이면 `STATE,<L>,<R>` (`docs/PI-PROTOCOL-v2.md`).
- **데모는 `--dual` 없이 한 줄 규약(`LE|LV|LB|RE|RV|RB|X`)으로 돌았다.**
- venv-yolo 에서 picamera2 와 numpy 2.x 가 충돌하면 `~/venv-yolo/bin/pip install "numpy<2"` (`pipeline1204/PI_YOLO_BENCH.md`).
- Pi 측정(YOLO 추론만, NCNN 320px, 잎 1개): 평균 25 ms, 95백분위 35 ms. 배경차분 루프(약 13–17 ms)를 더하면 30fps(33.3 ms)를 넘을 수 있다는 것은 추정이다(`pipeline1204/PI_YOLO_BENCH.md`).
- 12/5 Pi 60분 가동 결과 (배포 모델, 전체 루프): 108,871프레임, 3,640.8 s, 평균 29.9 fps. 프레임 처리시간 중앙값 12.49 ms·p95 29.5 ms, 손이 있는 프레임 중앙값 28.99 ms·p95 41.59 ms, 최대 1,696.51 ms 1회(손 없는 구간). 시리얼 쓰기 7,151회, 실패 0.

## 라이선스

AGPL-3.0 (`LICENSE`). 손톱 검출에 Ultralytics YOLO11(AGPL-3.0)을 쓰기 때문이다.

## 개인정보·데이터

영상에는 손만 나오도록 찍었고, 이 저장소에는 영상·이미지를 넣지 않았다. 사람은 p01–p04(시험자), labelerA–C(라벨러), packA–C(라벨 묶음)로만 표기한다. 공개본에서는 개인 경로·Pi 주소·사람 이름만 바꿨고 코드 동작은 같다.
