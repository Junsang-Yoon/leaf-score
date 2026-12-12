# ACDT 보고서 재료 추출 3 (2026-12-11)

- 기존 파일은 읽기만 함. 이 파일만 새로 만듦. 이미지·영상은 열지 않음(손톱 박스 프레임은 파일 **이름**과 라벨 `.txt` 만 읽음).
- 동결된 평가값은 다시 계산하지 않음. 아래 수치는 남아 있는 CSV·로그를 그대로 집계한 것. 판정 모델이나 판정 규칙은 다시 돌리지 않음.
- 입력:
  - `outputs/day1204/choose_d_clips.csv`
  - `outputs/day1204/choose_d_logs/`
  - `outputs/day1204/choose_d_yolo.md`
  - `outputs/day1204/eval_final/clip_results.csv`
  - `outputs/day1204/eval_final/logs/`
  - `data/processed/fingertip/day1204_main/{manifest,reviewed}.csv`, `labels_all/*.txt`
  - `data/processed/day1204` manifest(`pipeline1204/common.load_manifest`)

---

## 1. p04 44클립: v2·v3 vs 선택용 2차 YOLO, McNemar → **계산 불가**

결론: 선택용 2차 YOLO(600장 학습 `day1204_main` 가중치, d=0.01)의 **클립별 맞음/틀림이 어디에도 남아 있지 않아** 2×2 표와 McNemar p 를 구할 수 없음. 남은 것은 클립 44개 전체 정답률 0.591(`choose_d_yolo.md`)뿐임.

이유:

1. **클립별 CSV가 없음.**
   - `choose_d.py` 는 끝에서 `choose_d_yolo_clips.csv`(d, clip, ok)를 쓰도록 되어 있음.
   - 그러나 `outputs/day1204/` 에 이 파일이 없음. v3 쪽의 `choose_d_clips.csv` 만 있음.
   - YOLO 실행 당시의 `choose_d.py` 에 이 저장 코드가 있었는지는 확인할 수 없음. 파일 수정 시각은 12-05 11:53이고, 사본은 없음.
2. **클립별 로그는 마지막 격자값(d=0.06)으로 덮어써짐.**
   - 로그 파일 이름은 `evaluate.run_clip` 의 `tag = method…` 로 정해짐. 이름에 d 가 들어가지 않음: `s_day1204_main_weights_best.pt__<클립>.csv`.
   - 그래서 격자 `0, 0.01, …, 0.06` 을 차례로 돌 때마다 같은 파일 44개를 덮어씀.
3. **남은 로그 44개가 d=0.06 실행분이라는 근거:**
   - 수정 시각이 12-05 11:52:34–11:55:15임. 2차 학습 `best.pt`(11:36:54) 이후이고 `choose_d_yolo.md`(12:15:38) 이전임.
   - 로그를 `summarize` 와 같은 방식으로 집계하면 21/44 = 0.477임. md 의 d=0.06 값은 0.500(22/44)임.
   - 1클립 차이는 `p04_leafA_train_L_blade_touch_4` 때문임. 이 클립은 LB 27프레임, LV 27프레임으로 **동점**임.
     - `summarize` 는 `max(set(on), key=on.count)` 를 씀. 동점일 때는 set 순서, 즉 파이썬 실행마다 달라지는 문자열 해시가 판정을 정함.
     - 원 실행에서는 LB(정답)가, 이번 집계에서는 LV 가 뽑힌 것으로 보임.
   - 로그 집계가 d=0.01 값(0.591 = 26/44)과는 맞지 않음.
4. 따라서 d=0.01 의 클립별 결과를 되살리려면 같은 가중치로 다시 돌려야 함. 이번 지시("고치지 말고 읽기만")에 따라 하지 않음.
5. 첫 모델(401장, 0.659)은 클립별 결과가 남아 있지 않음. 로그도 같은 이름으로 덮어써짐(acdt_extract2.md 1.2절).

참고: 같은 p04 44클립에서 v2(d=0)·v3(d=0.06)의 클립별 결과는 `choose_d_clips.csv` 에 있음. v2 32/44, v3 33/44.

동점 점검(읽기만):
- 최종 평가 로그(`eval_final/logs/`, 333개)에는 클립 판정 동점이 **0건**임. 따라서 동결 결과는 해시 순서의 영향을 받지 않음.
- p04 v2 로그에도 동점이 없음.

---

## 2. p04 44클립 부위·동작별 맞은 개수

- 정답은 파일명 기준: touch → 그 잎·부위, hover·pass → X.
- v2·v3 는 `choose_d_clips.csv` 의 d=0, d=0.06 행임.

| 정답 | 클립 | v2 (d=0) | v3 (d=0.06) | 선택용 2차 YOLO (d=0.01) |
|---|---|---|---|---|
| LE | 6 | 5 | 5 | 계산 불가 |
| LV | 6 | 6 | 6 | 계산 불가 |
| LB | 6 | 5 | 5 | 계산 불가 |
| RE | 6 | 2 | 3 | 계산 불가 |
| RV | 6 | 3 | 2 | 계산 불가 |
| RB | 6 | 4 | 5 | 계산 불가 |
| 띄움 (blade_hover) | 4 | 3 | 3 | 계산 불가 |
| 지나감 (none_pass) | 4 | 4 | 4 | 계산 불가 |
| **합계** | **44** | **32** | **33** | 26 (0.591, md 의 전체값만) |

- 띄움 클립은 4개 모두 blade_hover 이고, 지나감 클립은 4개 모두 none_pass 임.
- YOLO 칸은 1절의 이유로 비움.

---

## 3. 잠금 세트 YOLO 오답 21개 (`eval_final/clip_results.csv`, set=lock, method=yolo, ok=0)

- 판정은 클립 판정(top)임. ✓ 는 그 방법이 맞힌 클립임.

| 클립 | 사람 | 정답 | YOLO | v2 | v3 |
|---|---|---|---|---|---|
| p01_leafA_lock_L_blade_hover_01 | p01 | X | LB | X ✓ | X ✓ |
| p01_leafA_lock_L_blade_hover_02 | p01 | X | LV | X ✓ | X ✓ |
| p01_leafA_lock_L_blade_touch_6 | p01 | LB | LV | LE | LE |
| p01_leafA_lock_R_blade_hover_01 | p01 | X | RB | RE | RE |
| p01_leafA_lock_R_blade_hover_02 | p01 | X | RV | RB | RB |
| p01_leafA_lock_R_edge_touch_1 | p01 | RE | RB | RB | RB |
| p01_leafA_lock_R_edge_touch_2 | p01 | RE | RB | RE ✓ | RE ✓ |
| p01_leafA_lock_R_edge_touch_3 | p01 | RE | RB | RB | RB |
| p02_leafA_lock_L_blade_hover_01 | p02 | X | LE | LE | LE |
| p02_leafA_lock_L_blade_hover_02 | p02 | X | LB | X ✓ | X ✓ |
| p02_leafA_lock_L_blade_touch_5 | p02 | LB | LE | LE | LE |
| p02_leafA_lock_L_edge_touch_3 | p02 | LE | X | X | X |
| p02_leafA_lock_L_edge_touch_4 | p02 | LE | X | X | X |
| p02_leafA_lock_L_edge_touch_5 | p02 | LE | X | LE ✓ | LE ✓ |
| p02_leafA_lock_R_blade_hover_01 | p02 | X | RB | RB | RB |
| p02_leafA_lock_R_blade_hover_02 | p02 | X | RB | RB | RB |
| p02_leafA_lock_R_edge_touch_1 | p02 | RE | RB | RB | RB |
| p02_leafA_lock_R_edge_touch_4 | p02 | RE | X | X | X |
| p02_leafA_lock_R_vein_touch_2 | p02 | RV | RB | RB | RB |
| p02_leafA_lock_R_vein_touch_4 | p02 | RV | RB | RB | RB |
| p02_leafA_lock_R_vein_touch_6 | p02 | RV | RE | RE | RE |

집계 (위 표에서 셈):
- 사람별: p01 8개, p02 13개.
- 정답 종류별: X(띄움) 8개, RE 5개, LE 3개, RV 3개, LB 2개.
- YOLO 판정 종류:
  - X 가 아닌데 X 로 판정(놓침): 4개(p02 L_edge 3·4·5, R_edge_4).
  - 띄움을 접촉으로 판정: 8개.
  - 부위·잎 혼동: 9개. 이 중 →RB 가 6개.
- 21개 중 v2 가 맞힌 것 5개, v3 가 맞힌 것 5개(같은 5클립). 나머지 16개는 세 방법 모두 틀림.
  - 이 값은 acdt_extract.md 의 McNemar 불일치 칸 c=5 와 일치함.
- 세 방법이 모두 틀린 16개 중 13개는 세 방법의 판정까지 같음.
- YOLO 판정이 v2·v3 와 다른 것은 3개임: p01 L_blade_touch_6, R_blade_hover_01, R_blade_hover_02.
- 21개 모두에서 v2 와 v3 의 판정은 같음.

---

## 4. p04 개발 클립: v2 손끝이 사람 손톱 박스 안에 든 비율

계산 방식: `eval_final.py` 5절과 같음.
- 정답 박스는 `data/processed/fingertip/day1204_main/labels_all/<이미지>.txt`(YOLO 형식, 1280×720 로 환산)임.
- 같은 클립·같은 프레임의 v2 로그 `choose_d_logs/v2__<클립>.csv`(d=0, 12-05 v3 격자 확장 실행분, `--tip-shift 0`)에서 `tip_x, tip_y` 를 읽음.
- `|tip − 박스중심| ≤ 박스 폭·높이의 절반` 이면 박스 안으로 셈.
- 95% 구간은 클립 단위 부트스트랩 2000회, seed 0 임.

| 세트 | 손톱 있는 프레임 | 손끝 찾음 | 손톱 박스 안 [95% 구간] | 박스 중심까지 거리 중앙값 | 손톱 없는 프레임 | 손끝 오검출 |
|---|---|---|---|---|---|---|
| p04 개발(train) 44클립 | 282 | 0.993 | **0.592 (167/282) [0.507, 0.671]** | 18.5px | 65 | 0 |
| (참고) lock v2, `eval_final/report.md` | 473 | 0.994 | 0.142 | – | 111 | 2 |

**이 두 값은 그대로 비교하면 안 됨. 정답 박스를 만든 방식이 다름(사실):**

- **lock 라벨(merge-lock):** labelerA+labelerB이 **초안 없이** 그림(analysis_log 12/5).
- **train 라벨(day1204_main):** 초안 박스(`labels_draft`, b2 배경차분 손끝에서 만든 것)에서 시작해 고침(analysis_log 12/5 "두 사람 모두 같은 b2 초안에서 시작").
  - `manifest.csv` 의 초안 손끝 좌표는 v2 로그 손끝에서 중앙값 16.1px, 최대 16.6px 떨어져 있음(280프레임, 거의 일정한 간격).
- p04 프레임을 `reviewed.csv` 상태별로 나누면 v2 손끝 박스 안 비율이 이렇게 다름:

| 라벨 상태 | 프레임 | 박스 안 | 비율 |
|---|---|---|---|
| edited (초안을 고침) | 232 | 120 | 0.517 |
| ok (초안 그대로 둠) | 50 | 47 | 0.940 |
| none (손톱 없음) | 65 | – | – |

- 라벨 묶음별(손톱 있는 프레임):

  | 묶음 | 박스 안 | 비율 |
  |---|---|---|
  | packA | 51/93 | 0.548 |
  | packC | 57/89 | 0.640 |
  | packB | 59/100 | 0.590 |

- **가설(확인 안 함):** p04 0.592 가 lock 0.142 보다 크게 높은 것은 사람 차이보다 **초안 기반 라벨의 기준점 쏠림** 때문일 수 있음. 초안을 그대로 둔 프레임(ok)에서 0.940 인 것이 이 방향을 가리키지만, 이 자료만으로 원인을 가를 수는 없음. edited 만 봐도 0.517 로 lock 보다 높음.

---

## 요약

- 1: 계산 불가. 선택용 2차 YOLO d=0.01 의 클립별 결과가 없음(클립 CSV 없음, 로그는 d=0.06 으로 덮어써짐).
- 2: v2 32/44, v3 33/44. 부위별 값은 표 참고. YOLO 칸은 불가.
- 3: 잠금 YOLO 오답 21개 표. v2·v3 가 맞힌 것은 그중 5개.
- 4: p04 v2 손끝 박스 안 0.592 [0.507, 0.671]. 다만 train 라벨이 초안 기반이라 lock 0.142 와 직접 비교할 수 없음.

---

## 5. p04 재실행 (2026-12-11, 사용자 요청)

이 절은 1절의 "계산 불가"와 2절의 YOLO 빈칸을 채운다. 1–4절 본문은 고치지 않았다.

### 5.1 실행 조건

- 가중치: `model/fingertip_runs/day1204_main/weights/best.pt`
  - 파일 수정 시각 12-05 11:36:54, sha256 앞 16자리 `05506ba5c28c2f77`
  - 600장 2차 학습분이고, p03 만으로 학습한 모델이다.
- YOLO 옵션: min-conf 0.35, 박스 없음 처리 none.
- 클립: p04 개발 클립 44개. 고른 방식은 `choose_d.py` 와 같다.
  - 조건: bucket=train, mode=train, lock 사람 제외, excluded 제외, person=p04.
  - 코드에서 assert 로 44개이고 lock 이 없음을 확인했다.
  - 잠금·조명 클립은 쓰지 않았다.
- 판정 경로: `evaluate.run_clip`(→ `leafscore_rt.run`, 고정값 그대로)과 `evaluate.summarize`.
- 저장 위치:
  - 로그·결과는 scratchpad `rerun_p04/` 에만 저장했다.
    - `logs_d0.01/`, `logs_d0.0/`
    - `yolo_p04_clips.csv`
    - `rerun.py`
  - `outputs/`·기존 파일에는 쓰지 않았다. `choose_d_logs` 최종 수정 시각은 11:55:15 그대로다.
  - `PYTHONDONTWRITEBYTECODE=1` 로 실행했다.

### 5.2 재현 확인 → 재현됨

| d | 재실행 | `choose_d_yolo.md` | 일치 |
|---|---|---|---|
| 0.01 | 26/44 = 0.591 | 0.591 | 예 |
| 0 | 25/44 = 0.568 | 0.568 | 예 |

- **클립 판정 동점(X 가 아닌 판정 중 프레임 수 1위가 둘 이상): d=0.01 0건, d=0 0건.**
- 동점이 없으므로 이 클립별 결과는 해시 순서의 영향을 받지 않는다.

### 5.3 2×2 표와 McNemar 정확검정 (YOLO d=0.01 기준, 44클립)

- v2 = `choose_d_clips.csv` d=0 행, v3 = d=0.06 행.
- 검정 방법:
  - 불일치 쌍 (b, c) 에 이항 분포(p=0.5)를 적용했다.
  - 양측 p = min(1, 2 × 작은 쪽 꼬리)로 계산했다.
  - 단측은 두 방향을 모두 적는다.

**v2 vs YOLO**

| | YOLO 맞음 | YOLO 틀림 |
|---|---|---|
| v2 맞음 | 22 | **10** (b) |
| v2 틀림 | **4** (c) | 8 |

- 양측 p = 0.180
- 단측 (H1: v2 > YOLO) p = 0.0898
- 단측 (H1: YOLO > v2) p = 0.971

**v3 vs YOLO**

| | YOLO 맞음 | YOLO 틀림 |
|---|---|---|
| v3 맞음 | 23 | **10** (b) |
| v3 틀림 | **3** (c) | 8 |

- 양측 p = 0.0923
- 단측 (H1: v3 > YOLO) p = 0.0461
- 단측 (H1: YOLO > v3) p = 0.989

해석할 때 주의할 사실:
- 이 44클립은 **선택에 쓴 데이터**다.
  - YOLO d=0.01 은 이 44클립에서 7개 격자값 중 최고로 고른 값이다.
  - v3 d=0.06 은 p03+p04 88클립에서 고른 값이다.
  - 따라서 독립 평가가 아니다.
- 이 YOLO 는 p03 만 학습한 모델이다. 최종 평가 모델(`day1204_full`, p03+p04)과 다르다.
- 단측 방향은 결과를 본 뒤에 적은 것이다. 사전에 정한 가설이 아니다.

### 5.4 부위·동작별 맞은 개수 (2절 표에 YOLO 추가)

| 정답 | 클립 | v2 (d=0) | v3 (d=0.06) | YOLO (d=0.01) | (참고) YOLO (d=0) |
|---|---|---|---|---|---|
| LE | 6 | 5 | 5 | 2 | 2 |
| LV | 6 | 6 | 6 | 5 | 5 |
| LB | 6 | 5 | 5 | 5 | 5 |
| RE | 6 | 2 | 3 | 1 | 1 |
| RV | 6 | 3 | 2 | 2 | 2 |
| RB | 6 | 4 | 5 | 6 | 6 |
| 띄움 (blade_hover) | 4 | 3 | 3 | 1 | 0 |
| 지나감 (none_pass) | 4 | 4 | 4 | 4 | 4 |
| **합계** | **44** | **32** | **33** | **26** | **25** |

### 5.5 YOLO (d=0.01) 오답 18개

- 판정은 클립 판정(top)이다.
- v2·v3 칸은 맞음(1)/틀림(0)이다. `choose_d_clips.csv` 에는 판정값 없이 ok 만 있다.

| 클립 | 정답 | YOLO | v2 | v3 |
|---|---|---|---|---|
| p04_leafA_train_L_blade_hover_02 | X | LV | 1 | 1 |
| p04_leafA_train_L_blade_touch_6 | LB | LE | 1 | 1 |
| p04_leafA_train_L_edge_touch_1 | LE | X | 1 | 0 |
| p04_leafA_train_L_edge_touch_2 | LE | X | 1 | 1 |
| p04_leafA_train_L_edge_touch_3 | LE | X | 1 | 1 |
| p04_leafA_train_L_edge_touch_4 | LE | LB | 0 | 1 |
| p04_leafA_train_L_vein_touch_3 | LV | LB | 1 | 1 |
| p04_leafA_train_R_blade_hover_01 | X | RB | 1 | 1 |
| p04_leafA_train_R_blade_hover_02 | X | RB | 1 | 1 |
| p04_leafA_train_R_edge_touch_2 | RE | X | 1 | 1 |
| p04_leafA_train_R_edge_touch_3 | RE | RB | 0 | 0 |
| p04_leafA_train_R_edge_touch_4 | RE | RB | 0 | 1 |
| p04_leafA_train_R_edge_touch_5 | RE | X | 0 | 0 |
| p04_leafA_train_R_edge_touch_6 | RE | X | 0 | 0 |
| p04_leafA_train_R_vein_touch_2 | RV | RB | 1 | 0 |
| p04_leafA_train_R_vein_touch_3 | RV | RB | 0 | 0 |
| p04_leafA_train_R_vein_touch_4 | RV | RE | 0 | 0 |
| p04_leafA_train_R_vein_touch_5 | RV | RE | 0 | 0 |

위 표에서 셈:
- 접촉을 놓침(X 로 판정): 6개. 6개 모두 가장자리 클립이다(L_edge 1·2·3, R_edge 2·5·6).
- 띄움을 접촉으로 판정: 3개.
- 부위 혼동: 9개. →RB 4개, →LB 2개, →RE 2개, →LE 1개다.

---

## 6. 가장자리 놓침 원인 (로그·부위 지도만 읽음, 보고만)

### 6.1 대상과 방법

- 대상 10클립:
  - p04 재실행에서 YOLO(d=0.01) 판정이 X 였던 가장자리 6클립.
  - 잠금 세트 YOLO(`day1204_full`) 판정이 X 였던 가장자리 4클립. 모두 p02 다.
- 읽은 것:
  - YOLO 로그(`rerun_p04_1211/logs_d0.01/`, `outputs/day1204/eval_final/logs/s_day1204_full_weights_best.pt__*.csv`)의 `tip_src`, `model_conf`, `tip_x/tip_y`, `region`, `decision`.
  - 같은 클립의 v2 로그(`choose_d_logs/v2__*`, `eval_final/logs/v2__*`).
  - 부위 지도 `data/processed/day1204/maps/<사람>_leafA_<모드>/pi_empty01__{label,leafmap,regions}`.
  - 이미지는 열지 않았다.
- 손끝 위치를 정한 방법:
  - `tip_src=yolo` 인 프레임의 손끝 점을 지도에 놓았다. 이 점은 d 이동 뒤의 점이고, 판정에 실제로 쓴 점이다.
  - 그 잎(L/R)의 잎 영역(`leafmap`) 안이면 그 픽셀의 부위(edge/vein/blade)를 적었다. 밖이면 잎까지의 거리(px, 유클리드 거리 변환)를 적었다.
  - 판정 규칙과 같은 방식(`RegionMap.ratios`, k=10%)으로 손끝 박스와 그 잎 세 부위의 최대 겹침 비율도 계산했다.
  - 잎 길이: p04 지도 L 226.0 / R 201.7px, p02 lock 지도 L 224.2 / R 202.5px. 손끝 박스 한 변은 약 21px(반 변 약 11px)이다.
- `tip_src` 값의 뜻(`leafscore_rt.py` 141–163행):
  - `yolo`: 확신도가 min-conf 이상인 박스를 손끝으로 씀.
  - `gated`: 가장 높은 박스의 확신도가 min-conf 미만 → 그 프레임은 X.
  - `none`: 배경차분이 손을 못 찾았거나, 손은 있는데 YOLO 박스가 0개.
  - 로그만으로는 `none` 의 두 경우를 나눌 수 없다. 그래서 "박스 없음(추정)" = 배경차분 손 있는 프레임(같은 클립 v2 로그의 `hand_found`) − yolo − gated 로 적었다.
  - 같은 배경차분 코드이므로 손 검출은 같다고 가정했다(가정).

### 6.2 클립별 표

| 세트 | 클립 | 프레임 | 손 있음(배경차분) | tip_src yolo / gated / none | 박스 없음(추정) | 최고 확신도 | gated 중 최고 | YOLO 손끝: 잎 밖 / 잎 안(부위) | 잎 밖 거리 중앙값 | 겹침 ≥ θ=0.3 프레임 | 겹침 중앙값 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| p04 | L_edge_touch_1 | 139 | 93 | 92 / 1 / 46 | 0 | 0.666 | 0.300 | 92 / 0 | 6.0px | 0 | 0.178 |
| p04 | L_edge_touch_2 | 141 | 92 | 92 / 0 / 49 | 0 | 0.715 | – | 92 / 0 | 7.0px | 0 | 0.182 |
| p04 | L_edge_touch_3 | 141 | 94 | 93 / 1 / 47 | 0 | 0.670 | 0.343 | 93 / 0 | 12.5px | 0 | 0.006 |
| p04 | R_edge_touch_2 | 141 | 70 | 69 / 1 / 71 | 0 | 0.696 | 0.317 | 62 / 7 (edge 4, blade 3) | 8.0px | 11 | 0.136 |
| p04 | R_edge_touch_5 | 141 | 83 | 81 / 2 / 58 | 0 | 0.675 | 0.323 | 73 / 8 (blade 5, edge 3) | 6.7px | 16 | 0.140 |
| p04 | R_edge_touch_6 | 141 | 71 | 67 / 4 / 70 | 0 | 0.713 | 0.187 | 60 / 7 (vein 3, blade 2, edge 2) | 16.1px | 7 | 0.000 |
| lock | p02 L_edge_touch_3 | 141 | 82 | 78 / 0 / 63 | 4 | 0.759 | – | 78 / 0 | 8.5px | 0 | 0.074 |
| lock | p02 L_edge_touch_4 | 141 | 72 | 67 / 5 / 69 | 0 | 0.763 | 0.301 | 67 / 0 | 11.0px | 0 | 0.000 |
| lock | p02 L_edge_touch_5 | 141 | 83 | 77 / 3 / 61 | 3 | 0.771 | 0.248 | 77 / 0 | 6.1px | 0 | 0.145 |
| lock | p02 R_edge_touch_4 | 141 | 87 | 87 / 0 / 54 | 0 | 0.787 | – | 87 / 0 | 10.8px | 0 | 0.039 |

- 10클립 모두 YOLO 의 `decision` 은 전 프레임 X 다.
- 손끝 점의 좌우 ROI 는 모두 정답 잎 쪽이다. 반대쪽 잎에서 잡힌 프레임은 0이다.
- `region` 열(규칙이 본 부위)도 대부분 `-` 다. 겹침이 문턱 아래라는 뜻이다.
  - 예외: p04 R_edge_touch_2 의 RE 8·RB 3, R_edge_touch_5 의 RE 11·RB 5, R_edge_touch_6 의 RV 4·RE 2·RB 1 프레임.

### 6.3 같은 클립의 v2 손끝 (참고, 같은 지도·같은 방법)

| 세트 | 클립 | v2 손끝: 잎 밖 / 잎 안(부위) | v2 판정 프레임 | v2 클립 판정 |
|---|---|---|---|---|
| p04 | L_edge_touch_1 | 90 / 3 (edge 3) | X 100, LE 39 | LE ✓ |
| p04 | L_edge_touch_2 | 12 / 80 (edge 80) | X 74, LE 67 | LE ✓ |
| p04 | L_edge_touch_3 | 94 / 0 | X 124, LE 17 | LE ✓ |
| p04 | R_edge_touch_2 | 54 / 16 (edge 12, blade 4) | X 102, RE 39 | RE ✓ |
| p04 | R_edge_touch_5 | 77 / 6 (blade 3, edge 3) | X 141 | X ✗ |
| p04 | R_edge_touch_6 | 64 / 7 (edge 3, blade 3, vein 1) | X 141 | X ✗ |
| lock | p02 L_edge_touch_3 | 82 / 0 | X 141 | X ✗ |
| lock | p02 L_edge_touch_4 | 72 / 0 | X 141 | X ✗ |
| lock | p02 L_edge_touch_5 | 72 / 11 (edge 11) | X 122, LE 19 | LE ✓ |
| lock | p02 R_edge_touch_4 | 87 / 0 | X 141 | X ✗ |

- p04 L_edge_touch_1·3 은 v2 손끝도 거의 다 잎 밖인데 LE 판정이 나왔다.
  - 판정은 손끝 점이 아니라 박스 겹침 비율(≥ θ)로 내려지기 때문이다.
  - v2 의 겹침 비율은 이번에 따로 계산하지 않았다.

### 6.4 로그에서 읽히는 것 (사실)

1. **확신도·게이트 때문에 놓친 것은 아니다.**
   - 10클립 모두 손이 있는 프레임 대부분에서 YOLO 박스가 min-conf 0.35 이상으로 잡혔다(`yolo` 67–93프레임).
   - 최고 확신도는 0.666–0.787 이다.
   - `gated` 는 클립당 0–5프레임이다.
   - 박스 없음(추정)은 lock L_edge_touch_3 의 4, L_edge_touch_5 의 3 외에는 0이다.
2. **YOLO 손끝 점이 잎 밖에 있다.**
   - 잠금 4클립과 p04 왼쪽 3클립은 `yolo` 프레임 **전부**에서 손끝이 그 잎 영역 밖이다. 잎까지의 거리 중앙값은 6–12.5px 다.
   - p04 오른쪽 3클립도 `yolo` 프레임의 약 90%(62/69, 73/81, 60/67)가 잎 밖이다.
   - 손끝 박스(반 변 약 11px)가 잎 가장자리 띠에 조금만 걸린다. 최대 겹침 중앙값은 0.000–0.182 로 θ=0.3 아래다. 그래서 규칙이 부위를 켜지 못했다.
3. **p04 오른쪽 3클립만 겹침 ≥ θ 프레임이 있다(7–16프레임).**
   - 그래도 판정은 X 다.
   - 규칙의 진입 조건(진입 대기 0.2초 + T=0.1초 연속 + 속도 억제)을 채울 만큼 이어지지 않은 것으로 보인다.
   - 프레임 순서·속도는 이번에 따로 보지 않았다.

### 6.5 가설 (확인 안 함)

- YOLO 박스 중심은 **손톱의 중심**이다. 가장자리를 만질 때는 손끝이 잎 바깥에서 잎 가장자리에 닿는다. 그래서 손톱 중심이 잎 밖 6–16px 에 머물 수 있다.
  - d=0.01(약 2px) 이동으로는 잎 안으로 들어오지 못한다.
  - 같은 이유로 지도의 가장자리 띠 폭, 또는 잎 윤곽이 실제보다 안쪽으로 잡힌 것도 원인일 수 있다.
- 확인하려면 다음 중 하나가 필요하다. 이번에는 하지 않았다.
  - 해당 프레임 그림을 사람이 본다.
  - lock 손톱 박스(merge-lock)와 지도 윤곽의 상대 위치를 본다.
- 이 세 가지는 lock 결과를 보고 값을 다시 고르는 것이 된다. 동결 규칙("eval 후에는 어떤 값도 다시 고르지 마")에 걸린다. 따라서 개선 실험을 하려면 새 개발 데이터로 해야 한다.
  - 가장자리 띠를 넓히는 것
  - d 를 키우는 것
  - θ 를 바꾸는 것

### 6.6 이 절의 계산 파일

- scratchpad `edge_miss.py`. 읽기 전용이며, 결과는 이 절의 표다.

- **d 이동 방향 (코드 확인, `realtime/leafscore_rt.py`, 고치지 않음):** d>0 이면 점은 **손 쪽(진입점 쪽)으로** 간다. 손끝(잎 안쪽) 쪽으로 가지 않는다. 근거: axis 는 `find_side` 93–97행에서 만들어진다. 손 덩어리 중 ROI 경계에 닿은 픽셀들의 평균 (ex, ey) 를 진입점으로 두고, 진입점에서 가장 먼 픽셀을 손끝 (tx, ty) 로 둔다. axis 는 `((ex−tx)/vn, (ey−ty)/vn)`, 즉 손끝 → 진입점 단위벡터다(vn=0 이면 (0, 1)). YOLO 는 이 axis 를 162행에서 `cx + d·ax, cy + d·ay` 로 더하고(배경차분 v3 도 101행에서 같은 방향), d 는 611행 `tip_shift × 잎 길이` 다. 따라서 6.5절의 "d=0.01(약 2px) 이동으로는 잎 안으로 들어오지 못한다"는 표현은 방향이 틀렸다. 이 이동은 손톱 중심을 잎에서 오히려 약 2px 더 멀어지게 한다.
