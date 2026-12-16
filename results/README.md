# results/ — 결과 파일과 출처

이미지·영상·음원은 없다. 원본은 작업 폴더(`leaf-score-acdt 2`)와 `~/Desktop` 의 로그 폴더이고, 이 저장소에는 복사본만 있다.

| 위치 | 내용 | 출처 (원본) |
|---|---|---|
| `FROZEN_eval_config.json` | 최종 평가 전에 고정한 설정 (v3 d, YOLO 가중치 SHA-256, min-conf, tip-shift 등) | `outputs/day1204/FROZEN_eval_config.json` (공개 초안 단계에서 복사) |
| `DEPLOY_ncnn_1205.json` | Pi 배포용 NCNN 파일 해시 | `outputs/day1204/DEPLOY_ncnn_1205.json` (공개 초안) |
| `min_conf.txt` | YOLO 확신도 문턱 (p04 val 로 고름) | `model/fingertip_runs/…/min_conf.txt` (공개 초안) |
| `selection/` | epoch·conf·d 선택 기록, 401장 → 600장 재학습 비교 (`prev401/` = 첫 모델 기록) | `outputs/day1204/` (공개 초안) |
| `label_agreement/` | 잠금 세트 손톱 박스 이중 라벨 일치도 | `outputs/day1204/label_agreement/` (공개 초안) |
| `eval_final/report.md`, `clip_results.csv` | 최종 평가 1회 결과 (클립별 판정) | `outputs/day1204/eval_final/` (공개 초안; 원본과 `cmp` 동일 확인) |
| `eval_final/logs/` | 최종 평가 클립별 프레임 로그 333개 (v2·v3·YOLO × 111클립) | `outputs/day1204/eval_final/logs/` |
| `eval_final/tip_frames.csv` | 손끝이 손톱 박스 안인지 (프레임 단위) | `outputs/day1204/eval_final/tip_frames.csv` |
| `eval_final/mcnemar.py`, `mcnemar.md` | 평가 고정 뒤 추가한 McNemar 정확검정 (`clip_results.csv` 읽기만) | 이 저장소에서 새로 만듦 |
| `dev_p04_rerun/` | p04 개발 클립 44개 YOLO 재실행 (d=0.01, d=0), 클립별 결과, 가장자리 놓침 분석 스크립트. `rerun.py`와 `edge_miss.py`는 개인 경로를 `~`로 바꿔서 그대로는 실행되지 않고, 경로를 자기 환경에 맞게 고쳐야 한다. | 작업 폴더 `rerun_p04_1211/` |
| `live/run60/` | Pi 60분 무인 가동 로그 | `~/Desktop/run60_logs/` |
| `live/failsafe/` | fail-safe 시험 로그 | `~/Desktop/failsafe_logs/` |
| `live/session_summary.md` | 위 두 폴더 요약 (`tools/session_summary.py` 로 생성) | 이 저장소에서 생성 |
| `live/trials_1205/` | 12/5 연출 시험 30회 판정표(`trials30_run60.csv`), 조건 A·B 결과(`conditions_AB_hintswap.md`)와 그 세션 로그(`hintswap.csv`·`hintswap_arduino.csv`·`hintswap_console.txt`, 엽서 ID는 `postcard-N`으로 바꿈), 지연 17회(`latency_60fps.csv`). 설명은 폴더 안 `README.md` | `~/Downloads/trials_1205_records.zip` (표 4개), `~/Desktop/pi_bundle_1215.tgz` 의 `outputs/realtime/hintswap*` (로그 3개) |
| `demo_1208/` | 12/8 시연 로그 (csv·txt, 세션 a–d). 엽서 ID는 `postcard-N`으로 바꿈. 같은 묶음의 `hintswap` 파일 3개는 여기 대신 `live/trials_1205/` 에 있음 | `~/Desktop/pi_bundle_1215.tgz` 의 `outputs/realtime/demo1208a~d*` |
| `demo_1208/session_summary.md` | 시연 세션 요약 (`tools/session_summary.py` 로 생성) | 이 저장소에서 생성 |
| `demo_1209/` | 12/9 시연 로그 (csv·txt·log) + 그날 부위 지도 `regions_pi_1209/` (json·npy만) | `~/Desktop/demo1209_logs/` (jpg 2개 제외) |
| `demo_1209/session_summary.md` | 시연 세션 요약 (`tools/session_summary.py` 로 생성) | 이 저장소에서 생성 |
| `history/<폴더>/` | 개발 과정 기록: `outputs/` 아래 각 폴더의 .md·.csv·.json 중 1 MB 이하 (`realtime`, `review` 제외). `history/day1204/eval_final/` 은 위 `eval_final/` 과 같은 원본. `outputs/` 바로 아래에 있던 개발 메모 4개(`DEVELOP_1202.md`, `DEVELOP_1203.md`, `overnight_2026-12-02.md`, `summary_2026-12-01.md`)도 `history/` 바로 아래에 있다 | `outputs/<폴더>/`, `outputs/*.md` |
