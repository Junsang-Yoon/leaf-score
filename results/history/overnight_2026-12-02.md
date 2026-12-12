# 밤샘 작업 보고 (2026-12-01 밤 ~ 12-02 새벽, 혼자 작업, 사람 확인 전)

## 한 일
- **A. 공개 손 모델 비교**: MediaPipe 와 rtmlib(RTMDet-nano + RTMPose-m hand5)를 Pi 영상 클립 10개 + empty 2개, 휴대폰 24개 + empty 2개에 실행. (b2) 손끝과 비교, 처리 시간 측정, 오버레이·표 작성.
- **B. 손끝 학습 파이프라인**: `fingertip/` 에 추출·초안 라벨·분할·학습·평가·라벨 도구·Pi 변환 문서. Pi 파일럿으로 끝까지 한 번 리허설.
- **C. 초안 문서 3개**: 라벨링 규칙서, 지표 선언, 촬영 계획 (모두 '초안').

## 실패한 것과 이유
| 항목 | 결과 | 이유 |
|---|---|---|
| Hands23 (접촉 상태 모델) | 실행 못 함 | Detectron2 설치는 성공(`envs/hands23`)했으나 가중치 서버(fouheylab.eecs.umich.edu)가 SSL 인증서 오류. 검증을 끄고 받으면 안전하지 않다고 판단해 우회하지 않음. 대체 공식 출처는 찾지 못함 |
| 100DOH, ContactHands | 시도 안 함 | 공식 환경이 Python 3.7–3.8·구버전 PyTorch·CUDA 컴파일. 이 맥북은 Python 3.14 뿐이고 conda/brew/sudo 사용 금지 |
| 접촉 상태 출력 시험 | **하나도 못 함** | 위 이유 |
| `.venv` 에 tabulate 설치 | 자동 승인 시스템이 거부 | 설치는 `envs/<이름>` 에서만이라는 규칙. 설치 없이 표를 직접 만들도록 코드 수정 |
| 라벨 도구 GUI | 확인 못 함 | 헤드리스 환경. 읽기/쓰기 함수만 시험 |
| Pi 에서의 모델·변환 | 확인 못 함 | Pi 접속 금지 |

## 작업 A 결론 표 (Pi 영상, 손 있는 프레임 = (b2) 가 찾은 852프레임; 상세 `outputs/pretrained_v2/summary.md`)
| 방법 | 손 프레임 감지율 | empty 오감지율 | (b2) 손끝과 거리 중앙값 | 맥북 ms/프레임 | Pi 5 (추정) |
|---|---|---|---|---|---|
| MediaPipe | 0.217 | 0.000 | 21.5 px | 7.3 | 약 22 ms (7.3×3 단순 적용) |
| rtmlib (검출기 ≥0.3) | 0.318 | 0.000 | 11.9 px | 25.8 | 약 77 ms → 30 fps 어려움 |
| (b2) 기준선 | 기준 | 0 | — | 2.4 | 실측 13–17 ms (루프 전체) |
- 접촉 상태 출력: 시험한 모델 없음. 휴대폰: MediaPipe 0.291 / rtmlib(0.3) 0.721 (empty 오감지 0.224) — 손 있는 프레임 정보가 없어 Pi 표와 비교 불가.
- 제안: 손 전체 모델 직접 사용은 부족, **YOLO11n 에 손끝 1클래스 추가 학습**을 출발점으로 추천. rtmlib 은 라벨링 보조·일치도 점검용 후보.

## 작업 B 리허설 결과 — ★파이프라인 시험용, 성능 아님★
- 입력: Pi 파일럿 12클립 (클립마다 가짜 사람 ID `dummy_<클립>`), 사람 수정 없는 (b2) 초안 라벨(박스 32 px), 3 epoch.
- 추출 80장 (손 64 + 손 없음 16) → 분할 train 53 / val 18 / test 9 (사람 단위: test 2명 = right_edge_touch_01, left_vein_touch_01).
- 학습: 3 epoch 약 44초(맥북 MPS), 학습 끝 val mAP50 ≈ 0 (1.4e-5) — 거의 학습 안 됨, 정상.
- 평가 단계가 끝까지 돎: 표와 부트스트랩 구간이 `outputs/fingertip/rehearsal/evaluate.md` 에 생성됨. 그 안의 숫자(모델 오차 468 px, 오검출 1.0 등)는 학습이 안 된 모델이라 **의미 없음**, 기준선 오차 0 은 정답이 (b2) 초안이라 순환.
- 확인된 것: 각 스크립트가 연결되어 실행됨. 확인 못 한 것: 라벨 도구 GUI, NCNN 변환, Pi 실행, 사람 수정 라벨 뒤 성능.

## 아침에 결정해야 할 것
1. 손끝 모델 출발점: YOLO11n 손끝 박스 학습으로 갈지 (A 결론 제안). 접촉 상태 모델 시험을 계속할지(다른 환경·가중치 출처 필요) 포기할지.
2. 라벨 위치: **손톱 앞끝이 아니라 접촉점**으로 할지, `d`(안쪽 이동 px) 정하는 방법, 박스 크기(임시 32 px).
3. 시험 세트 라벨을 (b2) 초안 없이 빈 화면에서 만들지 (공정성 제안).
4. 이중 라벨 합격선 수치, 가려짐 경계 기준.
5. 지표: 이벤트 처리 규칙(첫/가장 긴), 오프라인 vs 실시간 규칙으로 채점, 판정 지연의 '닿은 시점' 기준, 전극 로그를 정답으로 쓸지(12/2 미팅).
6. 촬영: 사람 수(4 vs 5), 동작 5종×3회 구성, 동의·안전 점검 일정, 영상–전극 시간 맞추기 방식, 카메라 이동 허용 범위.
7. 정리: `envs/`(약 2.5 GB), `third_party/hands23_detector` 를 지울지 (Hands23 를 포기하면 `envs/hands23` 1 GB 불필요).

## 산출물 경로
- 후보 조사: `outputs/pretrained_v2/candidates.md` / 결론: `outputs/pretrained_v2/summary.md` / 표: `tables.md`, `pi_summary.csv`, `clip_table.csv` / 프레임별 raw: `outputs/pretrained_v2/raw/`
- 오버레이: `outputs/pretrained_v2/overlay/contact_sheet_pi.jpg`, `contact_sheet_phone.jpg`, 클립별 `pi_*.jpg`, `phone_*.jpg`
- 코드(작업 A): `pretrained_v2/` (ref_b2, run_mediapipe, run_rtmlib, analyze, overlay) — 가상환경: `envs/rtmlib`, `envs/yolo`, `envs/hands23`
- 작업 B: `fingertip/` (extract_frames, prelabel, split, train, evaluate, label_tool, config_rehearsal.yaml, export_pi.md, LABELING_TOOL.md), 리허설 데이터 `data/processed/fingertip/rehearsal/`, 가중치 `model/fingertip_runs/rehearsal/`, 평가 `outputs/fingertip/rehearsal/evaluate.md`
- 초안 문서: `docs/labeling_rulebook_draft.md`, `docs/metrics_declaration_draft.md`, `docs/recording_plan_draft.md`
- 지키지 않은 규칙 없음: 원본 영상·baseline/·realtime/leafscore_rt.py 변경 없음, Pi 접속 없음, 영상/사진 외부 업로드 없음 (내려받은 것: pip 패키지, 공식 GitHub 코드, OpenMMLab 모델 파일, Ultralytics `yolo11n.pt`).
