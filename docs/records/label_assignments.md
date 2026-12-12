# 라벨 담당 기록 (12/4 촬영, 2026-12-05 기준)

묶음 이름(파일·폴더·`pack.json` 의 `labeler`·`assignment.csv`)은 처음 배정한 이름 그대로이고, **실제로 작업한 사람**은 아래 표와 같다. 이름을 바꾸지 않는 이유: `assignment.csv`·`reviewed.csv`·묶음 폴더가 이 이름으로 맞물려 있다.

**TRAIN = labelerA / labelerB(`packB`) / labelerA(`packC`),  TEST = labelerA / labelerB(`packB`)**

| 세트 | 묶음 이름 | 실제 라벨러 | 장수 | 확인 상태 (ok / edited / none) | 도착·위치 |
|---|---|---|---|---|---|
| TRAIN (`day1204_main`, 초안 박스 있음) | `packA_TRAIN` | labelerA | 223 | 223/223 (27 / 152 / 44) | `returned/packA_TRAIN/` |
| TRAIN | `packB_TRAIN` | **labelerB** (packB 몫을 대신함) | 224 | 224/224 (38 / 142 / 44) | `returned/packB_TRAIN/` (Windows zip, 백슬래시 경로 224개 정규화) |
| TRAIN | `packC_TRAIN` | **labelerA** (packC 몫을 labelerA이 라벨) | 213 | 213/213 (18 / 155 / 40) | `returned/packC_TRAIN/` (12-05 11:06) |
| TEST (`day1204_lock` = lock + 조명, 초안 없음) | `packA_TEST` | labelerA | 413 | 413/413 (0 / 333 / 80) | `data/processed/fingertip/day1204_lock/returned/packA_TEST/` |
| TEST | `packB_TEST` | **labelerB** (packB 몫을 대신함) | 416 | 416/416 (0 / 347 / 69) | `data/processed/fingertip/day1204_lock/returned/packB_TEST/` (12-05 11:06, Windows zip, 백슬래시 경로 416개 정규화) |

- 풀기: 프로젝트 루트의 `*_done.zip` 은 그대로 두고 `pipeline1204/unzip_done.py` 로 푼다 (백슬래시 → `/` 정규화, `..`·절대 경로 거부, 파일 이름 불변).
- 이중 라벨 쌍 해석 (`merge_label_packs.py --actual packA=labelerA packB=labelerB packC=labelerA`): 담당 순서가 `packA_TRAIN → packB_TRAIN → packC_TRAIN → packA_TRAIN` 이므로
  - 사람 간 일치도 = labelerA↔labelerB 쌍 (packA primary/packB second 25쌍, packB primary/packC second 14쌍) = 39쌍
  - **같은 사람 재현성** = packC primary / packA second (둘 다 labelerA) 21쌍 — 사람 간 일치도에서 뺐다
  - TEST 는 labelerA↔labelerB 75쌍 (둘 다 초안 없이 그림 → 독립 일치도)
- labelerB TEST 박스 347개 중 305개(88%)가 기본 크기(32×32)다 → 일치도는 중심 거리(위치)와 IoU(위치+크기)를 따로 읽는다 (`pipeline1204/agreement_report.py`).
- TEST 의 `merge-lock` 은 실행했다(라벨 합치기·일치도). **`eval` 은 아직 실행하지 않았다** — labelerC 몫을 labelerA이 라벨한 TRAIN 3벌로 재학습한 최종 모델이 나온 뒤 한 번만 한다.
