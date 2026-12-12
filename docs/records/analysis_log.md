# 분석 실행 기록

의미 있는 실행을 할 때마다 맨 아래에 항목을 추가한다. 지우거나 고쳐 쓰지 않는다. 틀린 내용은 새 항목에서 정정한다.

## 항목 양식

```
## YYYY-MM-DD HH:MM — 한 줄 제목
- 단계: Phase N
- 입력: 어떤 세션, 어떤 파일
- 실행: 명령 또는 스크립트
- 결과: 수치와 산출물 경로 (실제로 나온 값만)
- 관찰: 사실 / [가설] 구분
- 바꾼 설정: config.yaml 의 무엇을 왜
- 다음: 할 일 또는 사람 확인이 필요한 것
```

---

## 2026-11-13 21:40 — 저장소 뼈대 작성
- 단계: 시작 전
- 입력: 없음 (촬영 자료 0건)
- 실행: 폴더 구조, 문서 3종, config.yaml, tools/naming.py, tools/inventory.py 작성
- 결과: 파일명 파서와 점검 스크립트는 가짜 파일로 동작 확인. 분석 코드는 아직 없음.
- 다음: 첫 촬영 자료를 data/raw/ 에 넣고 Phase 0 부터 시작

## 2026-11-18 15:30 — 설계 확정에 맞춰 문서·설정 갱신
- 단계: 시작 전
- 입력: 11/15 허들 메모, 11/18 면담 메모, 팀 단톡 (사용자 전달)
- 실행: docs 01~03, config.yaml, CLAUDE.md, tools/naming.py, tools/inventory.py 수정
- 결과: 학습 모델의 역할을 "접촉 / 비접촉 판정"으로 확정. 부위는 잎끝·주맥·가장자리 + 잎 안쪽·잎 밖. 동작에 near, pass 추가. 파일명의 blade 는 inner 로 읽음. 가짜 파일로 점검 스크립트 재확인.
- 다음: 휴대폰 고정 스모크 세션(조건별 2회) 촬영 → Phase 0~3 → Gate 2

## 2026-11-21 10:00 — 부위 변경(가장자리·잎맥·잎면)과 잎 두 장 촬영 반영
- 단계: 시작 전 (촬영 자료 0건)
- 입력: 11/20 교수님 피드백(소리·전극 담당 전달), 분석 담당 출력 제안, 팀 단톡 (사용자 전달)
- 실행: docs 01~03, config.yaml, CLAUDE.md, README.md, tools/naming.py, tools/inventory.py 수정
- 결과: 부위를 edge / vein / blade / off 로 변경 (잎끝 tip 은 가장자리에 포함, 파일명에 쓰면 오류). midrib·주맥·잎결 → vein, inner·잎몸·잎면 → blade 로 읽음. 세션 기준 사진 ref.jpg 허용. 촬영 목록을 잎 2장 × 25 = 50개로 변경. inventory 가 세션당 잎 수(2장)를 점검. 가짜 파일로 동작 확인.
- 관찰: "잎결" = 잎맥이 만드는 결로 해석 [가설]. 팀 확인 필요.
- 바꾼 설정: regions, voiced_regions, leaves_per_frame 추가, regions_rule (r_tip_frac·w_midrib_frac 삭제, w_vein_frac 추가, priority)
- 다음: 휴대폰 거치대 확보 → 잎 두 장 시험 촬영(잎마다 조건별 1회) → Phase 0~3 → Gate 2

## 2026-11-21 (분석 담당 촬영분, 클라우드 세션에서 실행)

- 입력: 20261121_home_s01 영상 20개(본 촬영), 20261121_home_x01 영상 10개(거칠게 만지기, data/stress/ 에 별도 보관). iPhone 4K(2160×3840 세로) 30fps HEVC, 길이 1.9~3.9초. ref.jpg 없음.
- config.yaml leaf_species 에 toothed, smooth 추가.
- 환경: Python 3.12 가상환경 + mediapipe 0.10.14 (mp.solutions.hands). 0.10.32 는 solutions 가 없고 Tasks 모델 파일을 내려받을 수 없어서 바꿈.
- Phase 0: inventory 통과(이름 오류 0, 조건 각 1개). 오디오 트랙 있음 → 가공본(data/processed/video, 1080×1920 H.264)에서 제거. 기준 사진 대신 각 영상 첫 프레임의 중앙값으로 data/processed/ref/*_ref_median.jpg 생성. 영상 간 카메라 이동: pass 4개만 약 (6, 8)px 이동, 나머지 1px 안팎.
- Phase 1 (초안): HSV 초록 분할 + PCA 장축으로 윤곽·주맥 자동 생성(toothed01 은 테이프 반사로 윤곽이 파여 볼록껍질 사용). 잎 길이 333px(smooth01), 356px(toothed01), 가장자리 띠 17~18px, 잎맥 띠 ±13~14px. Gate 1 사람 확인 전.
- Phase 2: 손끝 검출률 — touch/hover/near/off 16개 영상 모두 0%. pass 2개 53%, 69%, 나머지 pass 0%. 원인: 손이 화면 오른쪽 끝 밖에서 들어와 손끝만 화면에 들어옴(손등·손바닥이 안 보임). outputs/phase0/framing_problem.jpg.
- stress(x01): 검출률 grab 78~81%, rub 78~92%, bend 0~65%, pinch 16%, pull 1%, fast·twohands 0%. 첫 프레임 잎 영역 IoU(기준 대비) s01 중앙값 0.937, x01 은 smooth 0.58~0.85, toothed 0.35~0.68 → 거칠게 만진 뒤 잎이 밀리거나 변형됨.
- 판단: Gate 2 를 진행할 수 없음(손끝 데이터 없음). 촬영 구도를 먼저 고쳐야 함.
- 다음 할 일: 가로 촬영 또는 카메라 위치 이동으로 손 전체가 화면에 들어오게 재촬영 → 시험 영상 1개로 검출률 확인 후 20개.

## 2026-11-22 — 기존 s01 영상 살리기: 배경 차분 + 피부색으로 손끝 검출
- 단계: Phase 2 (대안 방법) → Phase 3 Gate 2 예비 확인
- 이유: MediaPipe 검출 0% (손 전체가 화면 밖). 재촬영 전에 기존 영상으로 Gate 2 가능성을 보려고 함.
- 실행: tools/phase2_bgsub.py — 기준 중앙값 이미지와의 Lab 차이(>20) ∩ YCrCb 피부색, 오른쪽 가장자리에 닿은 가장 큰 덩어리 = 손, 진입점에서 가장 먼 점 = 손끝. 특징: width_tip45(손끝 주변 91px 창 안 최대 굵기), width_30/60(손끝에서 30/60px 뒤 굵기), area. 정지 프레임 = 속도 ≤ 0.012·잎길이/프레임이 4프레임 이상 연속.
- 결과: 손끝 위치를 20개 영상 모두에서 눈으로 확인(outputs/phase2_bg/tip_check_s01.jpg). 같은 자리 touch vs hover AUC(width_tip45): 0.90~0.97 (6쌍 모두 touch 가 더 굵음). 6쌍을 합치면 0.74 — 위치(잎)마다 굵기 기준이 달라 임계값 하나로는 부족. width_30·width_60 은 쌍마다 방향이 바뀜. near 2개는 hover 쪽 값. 표: outputs/phase3/gate2_s01_auc.csv, 그림: outputs/phase3/gate2_s01_pairs.png
- 관찰 [가설]: 손끝이 눌리며 퍼지는 효과로 보임. hover 가 카메라에 더 가까운데도 더 작게 나와 원근 효과와 반대 방향 → 손가락 각도(자세) 차이일 수도 있음.
- 한계: 조건마다 영상 1개라 '접촉 효과'와 '영상마다 다른 손 자세'를 구분할 수 없음. 세션 1개뿐이라 학습/검증/시험 분할 불가. 이 방법은 배경·조명 고정과 맨손을 전제로 함.
- 다음: 같은 구도(높이 35cm, 손 전체가 들어오게)로 세션 2개 이상, 조건마다 영상 2~3개 → 영상 단위로 재확인 후 Gate 2 판정.

## 2026-11-22 — s01 ref.jpg 수령
- 분석 담당이 촬영 당시 ref 사진(IMG_8213, 1449×2576)을 보내 data/raw/20261121_home_s01/ref.jpg 로 추가.
- SIFT 호모그래피로 영상 좌표에 정렬(인라이어 80/218). 잎 영역 IoU: smooth01 0.946, toothed01 0.931, 중심 차이 2~3px → 영상 기준 중앙값 이미지와 잎 위치가 일치. 사진 모드라 화각·색이 영상과 달라(정렬 후 평균 화소 차 24.7) 배경 차분용 기준으로는 쓰지 않고, 기존 중앙값 기준과 부위 지도를 유지. 결과 수치 변동 없음.

## 2026-11-24 01:00~ — s02~s09 (11/23 촬영 160개) 분석, 기준선 vs 모델 첫 비교
- 입력: 세션 8개 × 20개(조건마다 1개, take 번호 = 세션 번호). 11/23 17:23~18:16 사이 촬영, iPhone 17, s02~s07 4K / s08·s09 1080p, 길이 0.8~4.9초. ref.jpg·session_notes 없음. 잎 이름은 s01 과 같은 toothed01 / smooth01 (실제 잎이 같은지 미확인). 많은 영상이 손이 이미 들어온 상태로 시작.
- 가공: 1080×1920 H.264 무음 변환, 세션별 첫 프레임 중앙값 기준 이미지, 자동 부위 지도(초안), 배경 차분+피부색 손끝 검출. 기준 이미지에서 이미 피부색인 물체(주황 부품 등)는 제외하도록 수정(s02 오검출 1건 때문). MediaPipe 는 s05 에서 20개 모두 0% — 손이 여전히 화면 오른쪽 끝에서 손가락만 들어옴.
- 손끝 검출 확인: outputs/phase2_bg/tip_check_s01~s09.jpg 육안 확인. pass 영상 일부에서 손목 팔찌 등 오검출 있음(주 지표에 안 씀).
- Gate 2 (영상 단위, 세션별): 같은 자리 touch>hover 인 쌍 s01 6/6, s02 3/6, s03 2/6, s04 6/6, s05 6/6, s06 3/4, s07 3/5, s08 5/6, s09 6/6. 차이 중앙값 −0.09~0.63 (잎길이 100 기준), 세션 간 수준 차이(약 12~17)가 이보다 큼. 그림 outputs/phase6/summary_s01_s09.png
- 비교 1 (보정 없음, model/run_compare.py): 학습 s01~s07, 시험 s08~s09. macro-F1 기준선 0.373 [0.281, 0.445], 랜덤포레스트 0.551 [0.368, 0.745] (영상 부트스트랩 95% CI). 영상 다수결 정확도 0.571 / 0.607 (28개). near 를 닿음으로 판단 97.7% / 84.8%.
- 비교 2 (세션 보정, model/run_compare_calib.py): 세션마다 정지 프레임 전체 굵기 중앙값을 뺌(동작 라벨 사용 안 함). 세션 빼기 교차검증 평균 기준선 0.547, logreg 0.626, rf 0.596. 시험: 기준선 0.636 [0.437, 0.826], logreg 0.654 [0.507, 0.801], 영상 정확도 0.786 / 0.714. near 오판 47.4% / 62.0%.
- 주의: 비교 2 는 비교 1 의 시험 결과를 본 뒤 만든 설정이라 s08~s09 는 더 이상 깨끗한 잠근 시험셋이 아님. 최종 수치는 새 세션으로 다시 시험해야 함.
- 판단: 위에서 찍은 손가락 굵기만으로는 세션이 바뀌면 닿음/띄움 구분이 약함. 보정을 넣어도 모델이 기준선을 의미 있게 이기지 못함(신뢰구간 겹침). CLAUDE.md 규칙대로 촬영·센싱 방식 수정이 먼저.
- 다음 할 일(팀 결정 필요): (1) 옆 조명으로 손끝 그림자 단서 추가 + 손 전체가 화면에 들어오게 재촬영, 또는 (2) MPR121 정전식 신호를 닿음 판단의 주 신호로 쓰고 ML 역할 재정의. 촬영자·세션 정보(session_notes) 확인.

## 2026-11-24 오후~11-29 — 사람·손 정보 반영 분석, 방향 전환
- 입력: 세션별 사람·손 (s01 제안서·음성 담당 R, s02·s03 분석 담당 R/L, s04·s05 디자인 담당 R/L, s06·s07 제안서·음성 담당 R/L, s08·s09 PM R/L)
- 실행: analysis/person_hand.py, analysis/calib_sim.py, analysis/region_acc.py (클라우드 세션)
- 결과: 굵기 수준이 사람별로 다름(디자인 담당 약 12, 제안서·음성 담당 13–15, 분석 담당 약 15, PM 약 16; 제안서·음성 담당 R 은 11/21 15.2 vs 11/23 13.3). 사람 빼기 평가(임계값): 보정 없음 0.27–0.54, 사람별 보정 0.51–0.64. 2점 보정 시뮬레이션 평균 macro-F1 0.59(s06 제외). 비-ML 부위 판정 touch/hover 123개: 전체 0.756, 가장자리 0.49, 잎맥 0.74, 잎면 0.91, 잎 밖 1.00.
- 판단: 카메라 굵기 특징만으로 접촉 판정은 부족. 11/27 교수님 면담으로 방향 전환 → docs/04_direction_1127.md
- 다음: TASK_2026-11-29.md (pre-trained 모델 테스트, 겹침 규칙 기준선)

## 2026-11-29 — T1~T3 (pre-trained 손 모델 확인)
- 0단계: tools/inventory.py 통과 (세션 9개, 영상 180개, stress x01 10개). mediapipe 1.2.3, opencv 5.1.0 (.venv).
- T1: outputs/pretrained/candidates.md (웹 검색 없이, 미확인 칸 표시). T2: outputs/pretrained/test_clips.txt (11개). T4(100DOH) 이번엔 안 함.
- T3: tools/test_mediapipe_hands.py (모델 tools/hand_landmarker.task 다운로드, width 1080). 11개 중 손 검출 프레임이 있는 영상은 toothed01_blade_touch_06 1개(2/53 = 3.8%), 나머지 10개 0%. 처리 fps 11.8~63.3 (Mac, 영상별 편차 큼; Pi 실측 아님). 오버레이: outputs/pretrained/mediapipe/
- 검지 끝(8번) 육안 확인: 검출된 2프레임(f12, f13) 모두 8번 점이 실제 손끝에서 약 100px 뒤(손가락 중간)에 찍힘. 손톱에 맞은 것 0/2. 표본이 2장뿐이라 일반화 불가.
- 다음: T5 겹침 규칙 기준선

## 2026-11-29 — T5 겹침 규칙 기준선, T6 요약
- 코드: baseline/overlap_rule.py (순수 함수 + 마스크/박스 방식), baseline/eval_overlap.py (평가), baseline/test_overlap_rule.py (합성 사각형 단위 테스트, 통과). 입력: data/processed/features_bg, regions.
- 설정: 손끝 박스 한 변 = 잎 길이의 10%, 속도 기준 0.012·잎길이/프레임, 진입 대기 0.2초. 정답 = 파일명 부위(touch 영상), off_touch 정답은 이벤트 없음.
- θ×T 격자(s01–s07, 마스크, 억제 3종): 최고 θ=0.3, T=0.1 macro-F1 0.803, 정답률 0.738(n=42). 같은 값으로 s08–s09: macro-F1 0.543, 정답률 0.50(n=12) — 이미 본 세션이라 주의.
- 억제 효과: pass 영상 이벤트 3.58→0.11/영상, touch macro-F1 0.889→0.759 (선택값 기준). 마스크 vs 박스: 정답률 0.685 vs 0.611, 박스는 vein 4/18.
- hover 영상 54개 중 36개에서 이벤트 발생 (z 안 봄).
- 결과: outputs/baseline_overlap/, outputs/summary_2026-12-01.md. 한계: 부위 지도가 자동 초안, θ·T 선택 후 s08–s09 는 깨끗한 시험셋 아님.
- 다음: 사용자 검토(지표 선언, 손톱 라벨링 수량), 12/2 미팅.

## 2026-11-29 — T5 후속 확인 (baseline/eval_k_and_errors.py)
- 지표 묶음 명시: 0.803 = s01–s07 touch 56개(touch 42 + off_touch 14); 0.889→0.759 = s01–s09 touch 72개(54 + off_touch 18).
- k 비교(s01–s07, θ=0.3 T=0.1): 5% 0.803, 10% 0.803, 15% 0.731 (macro-F1). 표: outputs/baseline_overlap/k_compare_s01_s07.csv
- s08–s09 오판 6/12: 지도 문제 의심 4(edge 3 + vein 1, 정지 프레임이 지도상 잎 밖/다른 부위), 속도 억제 문제 2. 손끝 검출 실패 0. 육안 확인은 안 함.
- 반영: outputs/summary_2026-12-01.md 5절.

## 2026-11-29 — 오판 이미지 + 이동 억제 조합 (baseline/error_check.py, eval_suppression_combo.py)
- s08–s09 오판 4개를 정지 프레임에 지도·손끝 점·박스를 겹쳐 확인(outputs/baseline_overlap/error_check/). smooth01 edge 08·09: 지도는 맞고 손끝이 윤곽 바로 밖. toothed01 edge 09·vein 09: 지도가 실제 잎보다 큼(볼록껍질 초안), vein 띠가 박스보다 좁음. 손끝 점은 4개 모두 손가락 맨 끝(손톱 위치는 육안 구분 어려움).
- 억제 조합(s01–s07 만, θ=0.3 T=0.1 k=10%): touch macro-F1 없음 0.909 / speed 0.818 / entry 0.835 / refire 0.890 / entry+refire 0.835 / 셋 다 0.803. pass 이벤트 3.57→0.11 (셋 다). hover 이벤트 비율 40/42→31/42 (셋 다). 추천: 셋 다. s08–s09 미사용.
- 다음: 지도 수정 여부(toothed 볼록껍질 초안)와 억제 조합 선택은 사용자 결정.

## 2026-11-30 — 사람 확인 → 톱니 끝 누락 → 가장자리 띠 확장 v2
- 확인(수정 없음): 잎 이름은 세션마다 화면 위치로 정함(tools/phase1_regions_auto.py 인자 "위→아래 순서 잎 ID"). 9개 세션 모두 leaf_order = [smooth01(위), toothed01(아래)]. s02·s03 포함, 파일명의 잎 이름과 손끝이 실제로 있던 지도상 잎이 모두 일치(touch 영상 프레임 집계, 불일치 0). 카드 이름과는 무관. review 이미지와 baseline_overlap 은 같은 data/processed/regions/<세션>__label.npy 를 Session 클래스로 읽음.
- 사람 확인: 톱니 잎의 톱니 끝이 가장자리 띠 밖. 조치: toothed01 만 윤곽을 8px 바깥으로 확장해 v2 저장(v1 유지). 폭은 s01·s03·s05·s07 확대 이미지로 결정(s08–s09 미사용). 코드: tools/make_regions_v2.py, baseline/overlap_rule.py 에 REGION_VER 선택 추가(기본 v1, 단위 테스트 통과), baseline/eval_v1_v2.py.
- 기준선(θ=0.3 T=0.1 k=10% 고정): s01–s07 macro-F1 v1 0.803 → v2 0.839, 정답률 0.738→0.786. s08–s09 0.543→0.656, 0.50→0.583 (이미 본 세션, n 작음).
- 다음: v2 확인 이미지(outputs/review/regions_v2/) 사람 확인.

## 2026-11-30 — regions_v2 사람 확인 통과 → 기본 지도 채택, 기준선 확정
- regions_v2 사람 확인 완료(9세션 통과, 톱니 끝 덮임, 하트 잎 변화 없음). baseline/overlap_rule.py 의 REGION_VER 기본값을 v2 로 변경(v1 은 REGION_VER="" 로 선택 가능). 단위 테스트 재실행 통과. checklist.md 지도 칸 9세션 "v2 통과" 기입.
- 기준선 확정: θ=0.3, T=0.1초, k=10%(잎 길이), 억제 3종(speed+entry+refire), 마스크 방식, 지도 v2. 이후 지도와 θ/T/k 는 사용자 승인 없이 변경하지 않음.

## 2026-11-30 — 손끝 점 사람 확인 완료
- 손끝 점 52/52 손톱 앞끝에 정확 (s06·s07 은 각 1칸 멈춘 프레임 없음: s06 smooth01_vein, s07 smooth01_edge; 나머지 7세션 6/6). 단, 점은 손톱 앞끝이고 실제 접촉점은 그보다 손가락 안쪽(지문부)이라 가장자리 터치에서 점이 잎 윤곽 밖으로 나갈 수 있음(예: s03 smooth01 edge f38). s08–s09 가장자리 오류 2건과 같은 원인으로 추정 → 손끝 라벨 규칙에서 '접촉점' 정의 필요(기준선은 변경 안 함).

## 2026-11-30 — 파일럿 영상 입수 (data/pilot/20261130_pilot/, 26개)
- 1080×1920 30fps .MOV, 구도가 이전과 다름(손목은 거의 안 보이고 손등·손가락 위주). 종류: touch 12, hover 4, slide 4, pass 4, empty 2 (smooth01 13 / toothed01 11 + empty 2).
- 원본 번호 대응(사용자 전달): IMG_7364→empty_01, IMG_7391→empty_02, IMG_7370·IMG_7377 없음 (7364–7391 에서 2개 빠져 26개). 중간 24개의 번호↔파일명 순서표는 전달받지 못해 여기 기록하지 못함(추정해서 적지 않음).

## 2026-11-30 — 파일럿 26개 분석 (outputs/pilot/summary.md)
- 기준선 값·지도·data/raw 는 안 건드림. 배경 = empty_01 중앙값. MediaPipe(tools/hand_landmarker.task) + 배경차분 손끝을 프레임마다 기록.
- MediaPipe 감지: 4,426프레임 중 1,293 (29.2%), 지난번 0.3% (구도·클립 다름). 빈 영상 잘못 감지 empty_01 0/317, empty_02 0/323. 종류별(손 있는 프레임 기준 클립 평균) touch 0.277, hover 0.224, pass 0.559, slide 0.443. 잎별 smooth01 59.5% vs toothed01 12.1%.
- 배경차분 vs MediaPipe 거리: 30px 이하 459/1,293. 육안으로 배경차분 점이 손등·손목 쪽에 찍힌 경우가 많아 큰 거리는 대부분 배경차분 오류로 보임.
- 카메라: empty_01 vs empty_02 가 약 31–33px(가로) 어긋남(위상 상관·ORB 일치). 새 부위 지도 필요(만들지 않음).
- 손 보이는 범위(육안): 손가락만 2 / 손등까지 14 / 손목까지 8, 감지율 0.397 / 0.251 / 0.489. 잎(위/아래 보드)과 섞여 있고 같은 잎 안에서는 효과 없음 → 넓게 찍는 배수 추정 불가.
- 다음: toothed01 에서 감지가 낮은 원인 확인, 새 부위 지도 여부 결정.

## 2026-11-30 — 파일럿 원본 번호(IMG) ↔ 파일명 대응 (사용자 전달, 전체)
7364 empty_01 / 7365 smooth01_blade_touch_01 / 7366 smooth01_edge_touch_01 / 7367 smooth01_vein_touch_01 / 7368 smooth01_blade_touch_02 / 7369 smooth01_edge_touch_02 / 7371 smooth01_vein_touch_02 / 7372 smooth01_blade_hover_01 / 7373 smooth01_blade_hover_02 / 7374 smooth01_none_pass_01 / 7375 smooth01_none_pass_02 / 7376 smooth01_blade_slide_01 / 7378 smooth01_edge_slide_01 / 7379 toothed01_blade_touch_01 / 7380 toothed01_edge_touch_01 / 7381 toothed01_vein_touch_01 / 7382 toothed01_blade_touch_02 / 7383 toothed01_edge_touch_02 / 7384 toothed01_vein_touch_02 / 7385 toothed01_blade_hover_01 / 7386 toothed01_blade_hover_02 / 7387 toothed01_none_pass_01 / 7388 toothed01_none_pass_02 / 7389 toothed01_blade_slide_01 / 7390 toothed01_edge_slide_01 / 7391 empty_02 (7370·7377 없음)
- 비교용 원본 프레임(점 없음, 1080×1920 PNG): outputs/pilot/compare/ — smooth01_edge_touch_01, smooth01_blade_touch_01(MediaPipe 감지 높음), toothed01_edge_touch_01, toothed01_blade_touch_02(0%). 같은 동작(edge/blade touch)끼리 짝지음.

## 2026-12-01 — Pi 5 + Camera Module 3 시험 영상 분석 (data/pilot/20261201_pi → outputs/pilot_pi/summary.md)
- 카메라 설정(사용자 전달): Raspberry Pi 5 + Camera Module 3, 1280×720 30fps 가로, 초점·화이트밸런스 고정, 받침대 좌우 잎 1장씩(구리 격자 위), 손은 아래에서 진입. 영상 12개(left/right × blade_touch·edge_touch·vein_touch·blade_hover·none_pass 중 10개 + empty 2) 분석, focus_test 제외. 기준선 값·지도·data/raw·20261130_pilot 은 안 건드림. 분석은 Mac(Pi 아님).
- 폰 피부색 범위(Cr 138–180)로는 (a) 손 검출 0/932 프레임 → Pi 용 Cr 125–150, Cb 95–125 로 좁혀 재계산(손 픽셀 Cr≈132–138 한 장 측정; 이 분석용, 기준선 값 아님).
- MediaPipe: 오감지 empty 0/289·0/289. 손 있는 프레임 932 중 185 감지(19.8%), 폰 파일럿 36.9%. 감지된 클립 2/10(left_blade_touch 93.3%, left_edge_touch 89.7%), 오른쪽 5개 모두 0%, hover·pass 0%.
- 배경차분: (a) 전체 화면은 손등·손목 쪽에 찍힘. (b) ROI 사양대로는 구리 격자 제외 때문에 손끝이 손가락 뒤쪽에 찍힘(MP 와 30px 이내 2/185). (b2) 구리 격자 제외를 뺀 변형은 MP 와 30px 이내 178/185, 육안 9/10 손끝.
- 화면 이동 empty_01 vs empty_02: 약 1px (폰 파일럿 31–33px). 대표 프레임 10개 모두 손이 아래에서 잘림(손목 안 보임), 오른쪽 클립 4개는 오른쪽 가장자리에서도 잘림.
- 결론: 기준선(ROI 배경차분)은 (i) Pi 피부색 범위 (ii) ROI 에서 구리 격자 제외 해제 조건으로 먼저 돌릴 수 있음. MediaPipe 는 보조. 카메라 높이를 바꿀 근거 없음, 오른쪽 여유 고려.
- 다음: 기준선 실시간 루프에 (b2)·Pi 피부색 범위 반영 여부 결정(사용자), 실제 잎·여러 사람 손으로 피부색 범위 검증.

## 2026-12-01 — 결정 사항 (사람 확인 후)
- Pi 카메라 손끝 찾기 = (b2) ROI 배경차분, 구리 격자 제외 없음, Pi 용 피부색 범위(Cr 125–150, Cb 95–125). 피부색 범위는 최종 촬영 때 여러 손으로 재검증 예정.
- MediaPipe 는 주 방법에서 제외, 보조로만.
- 카메라 위치·배경은 그대로(ROI 가 검은 받침대 위라 배경 영향 작음). 오른쪽 잎에서 손등이 잘리는 건 (b2) 에 영향 없음.
- 기준선 고정값(θ=0.3, T=0.1, k=10%, 억제 3종)과 data/raw 는 변경 없음.

## 2026-12-01 — 실시간 루프 첫 버전 (realtime/leafscore_rt.py)
- 구성: (b2) ROI 배경차분 손끝 → 부위 지도 → 기준선 규칙(스트리밍 StreamRule) → 판정이 바뀔 때 시리얼 (LE/LV/LB/RE/RV/RB/X). 고정값 θ=0.3 T=0.1 k=10% 억제 3종 그대로(baseline.overlap_rule 의 frame_region·overlap_ratio_mask 재사용). 입력: --source pi(Picamera2, 초점·WB·노출 고정) 또는 mp4. 프레임 로그 CSV(ts, frame, hand_found, tip, region, decision, sent, proc_ms).
- 규칙 해석: 실시간용으로 RELEASE_FRAMES=5(판정 부위 밖 5프레임 이상이면 X, 재진입은 새 이벤트)를 새로 둠(오프라인 평가에는 없음). 합성 단위 테스트(realtime/test_rule.py) 통과, 기존 baseline 테스트도 통과.
- 부위 지도 자동 초안: realtime/make_regions_pi.py (Pi empty_01, Lab a* 로 잎 분할 + 볼록껍질, 왼잎 길이 190.6px / 오른잎 196.8px, 가장자리 10px·잎맥 ±8px). 확인용 이미지 outputs/review/regions_pi/pi_empty01.jpg. **사람 확인 전, 확정 아님.**
- 맥북에서 Pi 파일럿 12개로 시험(--bg-from empty_01): outputs/realtime/pi_pilot_clips.md, 로그 outputs/realtime/logs/. 평균 처리 4.6–5.5 ms/프레임 (맥북, Pi 아님). 판정 순서와 정답은 점수로 보지 않음(지도 초안·잎 최종 아님).
- 안 된 것: Pi 하드웨어에서 실행, Picamera2 경로, 시리얼 전송 실제 연결은 시험 못 함.

## 2026-12-01 — 실시간 설정 승인·Pi 준비
- RELEASE_FRAMES=5 승인(사용자). 실시간 전용 값이며 최종 데이터 평가 전에 정함. 오프라인 평가(detect_events)에는 쓰지 않음. 바꾸려면 승인 필요.
- Pi 카메라 값(녹화 때): 수동 초점 LensPosition 2.5, AWB 모드 indoor. --source pi 기본값을 이에 맞춤(노출은 녹화 때처럼 자동, 이전 코드의 노출 고정은 기본에서 뺌; --colour-gains, --lock-ae 로 선택). 프레임 처리 시간(ms)과 실제 fps 를 10초마다 출력(--stats-every). 맥북 파일 입력으로 동작 확인, Pi 경로는 미시험.
- realtime/README.md 맨 위에 "Pi 첫 실행" 체크리스트 추가(rsync 복사 대상: realtime, baseline/overlap_rule.py, data/processed/regions_pi; 영상 데이터 제외).

## 2026-12-01 — Pi 첫 실행 결과 → 센서 모드 수정
- Pi 첫 실행(사용자 보고): 30fps, 처리 평균 약 13ms(p95 13–22ms). 로그 "Selected sensor format: 1536x864" = 크롭 모드. 녹화는 rpicam-vid --mode 2304:1296(전체 화면). 지도·ROI 는 전체 화면 기준이라 어긋났을 가능성, 잎을 3–5초 눌러도 판정이 계속 X.
- 수정(realtime/leafscore_rt.py): --source pi 에서 센서 모드를 2304x1296(10bit)로 강제, 출력 1280x720, 시작 때 설정된 센서 모드·ScalerCrop 출력. --snapshot(시작·판정 변화·손끝 잡혔는데 X 일 때 초당 1장, outputs/realtime/snap/), --verbose(1초마다 손끝/부위/판정). 고정값(θ/T/k, 억제 3종, RELEASE_FRAMES=5)은 그대로. 맥북 파일 입력으로 스냅샷·verbose 동작 확인, Pi 센서 모드 코드는 미시험.

## 2026-12-01 — 실시간 사람 관찰 (터미널을 보며 누르기 시험)
- 가장자리·잎면은 대부분 바로 맞게 판정.
- 잎맥: 제안서·음성 담당은 첫 터치가 잎면(LB)으로 판정, PM은 바로 잎맥(LV). 이후에는 둘 다 정상.
- 추정 원인(가설, 검증 전): 잎맥 띠 폭이 손끝 박스(약 19px) 대비 좁아 손끝이 줄기에서 조금만 비켜도 잎면 겹침이 더 커짐 + 사람별 손끝 위치·각도 차이.
- 조치: 지금 지도·고정값은 바꾸지 않음. 최종 촬영에서 부위별·사람별 정답률을 따로 세고, 최종 지도의 잎맥 띠 폭은 시험 세트를 보기 전에 실제 줄기 폭과 손가락 크기로 정함.

## 2026-12-01 — Pi 두 번째 실행 결과 + 실시간 유지 규칙 수정 (outputs/realtime/pi_second.csv)
- 결과(사용자 보고): 센서 2304x1296 적용, 지도가 실제 잎에 잘 겹침. 29–30fps, 처리 평균 약 17ms(p95 약 26ms). 6개 부위 모두 판정됨, 손 없을 때 X 유지.
- 문제: 손을 가만히 두는데 LB→X→LB 가 0.3–0.4초 간격으로 반복(27.6s, 30.9s, 51.8s 등). 원인 추정: 속도OK=0 프레임이 부위 밖 프레임처럼 RELEASE_FRAMES 에 세어짐.
- 수정(realtime/leafscore_rt.py StreamRule, **실시간 전용 유지 규칙**; θ=0.3, T=0.1, k=10%, 억제 3종의 진입 판정은 그대로, RELEASE_FRAMES=5 그대로):
  1. 판정이 켜진 뒤 손끝이 같은 잎·같은 부위 안(위치 라벨 == 판정)에 있으면 속도 조건 실패로 X 가 되지 않음.
  2. 다른 부위 안에 있어도 X 를 거치지 않고 기존 판정 유지 → 새 부위가 진입 조건(대기 0.2초+T)을 채우면 바로 전환.
  3. X 는 '부위 밖(위치 라벨 없음) 또는 손 없음'이 5프레임 이상일 때만. 이전 규칙은 hold=False 로 재현 가능.
- 단위 테스트(realtime/test_rule.py) 새 규칙에 맞춰 수정·추가, 통과. baseline 단위 테스트 통과.
- 재생 비교(realtime/replay_csv.py, pi_second.csv 2598프레임, 로그만 사용·겹침값은 라벨로 재구성): 옛 규칙 재생이 로그 decision 과 0/2598 프레임 불일치(재구성 검증). 판정 변화 횟수 옛 32회 → 새 20회. 같은 판정→X→같은 판정(1초 이내) 2회 → 0회. X 아닌 프레임 1436 → 1756(옛/새 판정이 다른 프레임 320). 새 규칙에서 손 없는데 판정이 유지된 최대 연속 2프레임.
- 주의: 이 재생은 같은 입력에 규칙만 바꾼 것. 어느 판정이 정답이었는지는 이 로그에 정답이 없어 채점하지 않음. 새 규칙은 다른 부위로 옮길 때 0.3초 안팎 이전 판정이 남을 수 있음(X 를 안 거치므로). 실제 영향은 --script 시험으로 확인.
- 추가: --script (안내 순서 = 정답, 부위당 5초 누르기 + 3초 쉬기, 6부위 1회, 로그 expected 열, 끝에 부위별 프레임 정답률·첫 정답까지 시간), --person 이름(로그 person 열). 맥북 mp4 로 동작만 확인, Pi 는 미시험.
- 다음: Pi 에서 사람별 --script 실행(PM, 제안서·음성 담당) → 부위별·사람별 정답률 비교. 지도·고정값은 최종 촬영 전까지 유지.

## 2026-12-02 새벽 — 밤샘 작업 (혼자, 상세: outputs/overnight_2026-12-02.md)
- 작업 A (공개 손 모델 시험, 코드 `pretrained_v2/`, 결과 `outputs/pretrained_v2/`): MediaPipe, rtmlib(RTMDet-nano + RTMPose-m hand5, `envs/rtmlib`)을 Pi 클립(10 + empty 2)·휴대폰 클립(24 + empty 2)에 실행. Pi, (b2) 가 손을 찾은 852프레임 기준 감지율 MediaPipe 0.217 / rtmlib(검출기≥0.3) 0.318, empty 578프레임 오감지 0 / 0. (b2) 손끝과 거리 중앙값 21.5 px / 11.9 px (정답 아님). 맥북 ms/프레임 7.3 / 25.8 ((b2) 2.4). 휴대폰(전체 프레임 기준) 0.291 / 0.721 (rtmlib empty 오감지 0.224). rtmlib 은 검출기 실패 시 전체 화면으로 대체해 항상 21점을 냄(검출기 점수 따로 기록). Pi 5 시간은 맥북×3 단순 추정.
- 접촉 상태 모델: 시험 못 함. Hands23 는 Detectron2 설치 성공했으나 가중치 서버 SSL 인증서 오류(우회 안 함), 100DOH·ContactHands 는 공식 환경(Python 3.7–3.8, 구 PyTorch, CUDA)이 맞지 않아 시도 안 함. 조사표 `outputs/pretrained_v2/candidates.md`.
- 제안(승인 필요): 손끝 YOLO11n 1클래스 추가 학습을 출발점으로, rtmlib 은 라벨링 보조.
- 작업 B (`fingertip/`): 추출·초안 라벨·사람 단위 분할·학습·평가·라벨 도구·Pi 변환 문서. 리허설(Pi 파일럿, 가짜 사람 ID, 초안 라벨, 3 epoch)로 끝까지 실행됨 — **파이프라인 시험용, 성능 아님**. 추출 80장(손 64), 분할 53/18/9, val mAP50≈0, 평가표는 의미 없음. 라벨 도구 GUI·NCNN·Pi 는 확인 못 함.
- 작업 C: docs/labeling_rulebook_draft.md, metrics_declaration_draft.md, recording_plan_draft.md (초안, 결정 필요 항목 표시).
- 변경 없음: 기준선 고정값·지도 v2, baseline/, realtime/leafscore_rt.py, data/raw·stress·pilot. 외부 업로드 없음, Pi 접속 없음. `.venv` 패키지 설치 시도는 거부되어 하지 않음(설치는 envs/ 에서만).
- 다음: 사용자 결정 목록(overnight_2026-12-02.md) 확인 → 라벨 규칙·지표 승인 → 최종 촬영.

## 2026-12-02 현장 전 — 아두이노 합치기 + Pi 시리얼 로그
- 만든 것: `arduino/LeafScore_UNO_v4_cam/LeafScore_UNO_v4_cam.ino` (회로·웹 담당 코드 + Pi 글자 LE/LV/LB/RE/RV/RB/X 수신, 2초 안에 글자가 있으면 카메라 우선, 아니면 전극, `if (stop)` 수정, 0.1초마다 `LOG,…`, 수신 시 `CAM,millis,글자`, `USE_LEAF_SOUND_FALLBACK`).
- `realtime/leafscore_rt.py`: `--baud` 기본은 이미 115200 이라 그대로. `--arduino-log` 추가, 그리고 `--heartbeat 0.5`(기본) 추가 — 판정이 안 바뀌어도 현재 판정을 다시 보냄. 판정 규칙(StreamRule, 기준선 값)은 변경 없음, `test_rule.py` 통과.
- 확인한 것: g++ 스텁으로 문법 검사 통과(fallback 켠 경우 포함, 스텁이라 실제 보드 컴파일은 아님). 가짜 시리얼(pty)로 Pi 쪽 `--arduino-log` 저장 확인. 실제 UNO·DFPlayer·Pi 시리얼은 확인 못 함.
- 확인 못 함: SD 카드에 21~33번 파일이 있는지, UNO 가 센서 읽기(30샘플×2)+시리얼 처리를 한 루프에 감당하는지(루프 시간 미측정).
- pyserial 은 `.venv` 가 아닌 `envs/serialtest` 에 설치해 시험함(Mac 시험용, Pi 에는 apt `python3-serial`).

## 2026-12-02 오후 — 분석 담당 쪽: PM 요청 [1]–[6] (Claude 실행)
- [1] 공정 비교 `model/compare_region_rf.py` → `outputs/compare_region_rf/{loso.csv, summary.csv, detail.json}`. 준비: `tools/make_regions_v2_rebuild.py`(v2 지도 재생성, `baseline/eval_v1_v2.py` 로 dev 0.839 / test 0.656 PM 로그와 일치), `tools/phase2_axis.py`(같은 검출 규칙으로 손 진입점 ex,ey 추가 → `data/processed/features_axis/`, 180개, 손끝 좌표 불일치 0/10716).
  - 채점: touch 72클립(s01–s07 56, s08–09 16), 이벤트 규칙 고정값 그대로, macro-F1 4클래스, 부트스트랩 1000(seed 0).
  - 결과: v2 규칙 LOSO 0.836 / 시험 0.656 [0.37, 0.88] / edge 1/4 vein 2/4 blade 4/4 off 4/4. v2 + d-이동(d=16px, s01–s07 격자 0–40 에서 16–30 동점 0.931, 작은 값) 0.910 / 0.867 [0.66, 1.00] / 2/4 4/4 4/4 4/4. RF 4특징(잎 종류 뺌) 0.817 / 0.626 [0.34, 0.84] / 3/4 2/4 3/4 2/4.
  - RF − d-이동 = −0.24 [−0.53, 0.003]. RF − v2 규칙 = −0.03 [−0.36, 0.29]. 특징 중요도 d_edge 0.49, d_mid 0.34, t 0.10, w 0.07.
  - 해석(사실만): 이 데이터에서는 임계값 규칙(d-이동)이 RF 보다 높다. 시험 16클립이라 CI 넓음. 같은 잎 2장만 썼으므로 새 잎 일반화는 여전히 미확인.
- [2] `realtime/bench_yolo_pi.py` (yolo11n.pt 학습 전, ROI 잘라 imgsz 320, ncnn/pt/onnx). 이 VM(x86)에서 세 형식 모두 끝까지 도는 것만 확인. Pi 수치 없음 (Pi 접속 안 함).
- [3] `realtime/region_rf.py`(predict_region, as_ratios, finger_width, FastForest), `model/train_region_rf.py` → `model/region_rf.joblib`(s01–s07, 2547프레임). FastForest = sklearn 과 2547/2547 같은 답, 0.4 ms (sklearn 한 점 예측 11–14 ms). Pi 파일럿 7클립에서 leafscore_rt 값만으로 계산되는 것 확인. Pi w/L 중앙값 약 0.20 vs 휴대폰 약 0.14. 연결 메모 `realtime/REGION_RF_INTEGRATION.md`.
- [4] `tools/label_agreement.py` (유무 κ, 거리 중앙값·90%·16px 이내, 부위 κ). 합성 라벨로만 시험.
- [5] `arduino/LeafScore_UNO_v5_gate/` (`#define USE_ELECTRODE_GATE`, LOG 끝에 gate,camWant,gatePass 3열 추가 — 앞 10열 v4 와 같음, 게이트 변화 시 `GATE,millis,글자,pass|block`). g++ 스텁 문법 검사만 (켜기/끄기 둘 다). 전극↔좌우 잎 대응은 [확인 필요].
- [6] `tools/score_script_runs.py`. 파일럿 클립을 이어 붙인 영상으로 `leafscore_rt.py --script --log` 실제 로그를 만들어 채점 → leafscore_rt 자체 요약과 숫자 일치.
- 변경 없음: 고정값, 지도 v2 규칙, baseline/, realtime/leafscore_rt.py, arduino v4, data/raw·stress. 외부 업로드 없음.
- [1-추가] `model/compare_region_rf_v2.py` → `outputs/compare_region_rf/{summary_rf_v2.csv, loso_rf_v2.csv}`. RF-shift(d-이동한 점에서 4특징) LOSO 0.873 / 시험 0.937 [0.71, 1.00] (edge 3/4, 나머지 4/4). RF-stack(+v2 겹침 비율 3개) LOSO 0.891 / 시험 0.867. d-이동 규칙 LOSO 0.910 / 시험 0.867. RF-shift − d-이동 = +0.07 [0, 0.24] (클립 1개 차이).
  - 주의: s08–09 를 변형 비교에 두 번째로 씀 → 이 시험 점수로 방법을 고르면 안 됨. 선택 기준은 LOSO (d-이동 0.910 이 가장 높음).

## 2026-12-02 저녁 — 분석 담당 쪽 디벨롭 (Claude 실행, 요약 outputs/DEVELOP_1202.md)
- `model/loso9.py` → `outputs/loso9/`: 9세션 LOSO 72 touch 클립, 중첩 선택. v2 규칙 0.804 [0.70, 0.89], d-이동(px·잎 길이 비율 둘 다) 0.906 [0.83, 0.96], RF 0.848, RF-이동점 0.906, RF-5점 0.906. d-이동 − 규칙 +0.102 [0.037, 0.180]. RF 변형 − d-이동 ≈ 0 (CI ±0.05). d 비율 = 0.040 (8 fold), 0.035 (1 fold).
- `realtime/tip_shift.py` (ShiftTipFinder), `realtime/eval_pi_pilot_shift.py` → `outputs/pi_pilot_shift/`: Pi 파일럿에서 d = 0.04·L 은 6 touch 클립 중 1개만 달라졌고 그 1개(왼 잎면)가 나빠짐. 왼 잎맥·잎면 뒤바뀜은 이동과 무관. 오른 잎면 hover 20% 프레임 소리.
- `tools/stress_light.py`, `tools/score_stress_light.py` → `outputs/stress_light/`: 조명 시뮬레이션(영상만 변경, s08–09 touch 16). normal 재현 0.656/0.867. d-이동 점수: 어둡게 0.867, 밝게 0.643 (손끝 이동 13.5px), 전구색 0.671, 형광등색 0.879.
- 버림: 잎맥 자동 검출(오른 잎 7° 틀어짐), Pi 지도 볼록껍질 제거안(효과 없음, 파일 삭제).
- 다음: 12/4 Pi 데이터로 d 비율 다시 선택(개발 인원만), YOLO 학습 후 같은 조명 5조건으로 기준선과 비교.

## 2026-12-03 — 분석 담당 쪽 디벨롭 2 (Claude 실행, 요약 outputs/DEVELOP_1203.md)
- 9세션 LOSO d-이동 오류 7개 분석: 전부 '판정 없음(off)'. 손끝 검출 실패 3 (s06 vein 7%, s07 edge 21%, s06 blade 52%), 잎 바깥에서 가장자리 접근 2 (s08), 잎맥/잎면 경계 번갈아 1 (s07 vein), fold d 0.035 1 (s03).
- `tools/mp_pi_pilot.py` → `outputs/mp_pi/`: MediaPipe Hands(solutions, 학습 없음) Pi 파일럿 검출률 — 손등 보이는 왼쪽 2클립 0.44/0.49, 손가락만 보이는 7클립 0.00. 보드 영역 잘라 넣기 시험도 개선 없음.
- `realtime/tip_yolo.py` (YoloTipFinder, TipFinder 대체 형식), `realtime/eval_tipsource.py` (손끝 방법 × 조명 5조건 × Pi 클립, leafscore_rt.run 경로). YoloTipFinder 는 형식 확인만 (COCO 가중치).
- `realtime/eval_tipsource.py` Pi 파일럿 조명 5조건 (leafscore_rt.run 경로, 배경 = 정상 빈 화면). touch 6클립 맞음 — bg: 정상 4, 밝게 2, 어둡게 0, 전구색 1, 형광등색 0. bgshift 0.04: 4, 2, 1, 0, 0. 손 찾은 프레임: 형광등색 0.02, 전구색 0.91 (pass·hover 에서도 0.85–0.97 = 오검출). → `outputs/eval_tipsource/`.
- 다음: 12/4 YOLO 학습 후 `--src yolo:<best.pt>` 로 같은 표. 12/4 촬영 때 실제 조명 변경 세트 추가 제안.

## 2026-12-04 — 분석 담당 zip(leaf-score-acdt_1203_분석담당.zip) 합치기 (PM 쪽 Claude)
- 임시 폴더에 풀어 저장소와 비교: 226개 중 새 파일 225개를 복사(기존 파일 덮어쓰기 없음, `rsync --ignore-existing`), 겹치는 파일은 `logs/analysis_log.md` 하나뿐이라 분석 담당 쪽 12/2 오후·12/2 저녁·12/3 항목만 위에 이어 붙임(앞 206줄은 동일).
- 압축 파일에 `realtime/leafscore_rt.py`, `baseline/`, `arduino/LeafScore_UNO_v4_cam/` 은 없었음 → 내 버전 유지, 비교할 diff 없음.
- 주의: `model/region_rf.joblib` 은 분석 담당이 만든 pickle 파일. 내가 열어 보지 않았음(신뢰하는 팀원 파일이지만 모르는 출처가 아니라는 가정). 실시간에는 연결하지 않음.

## 2026-12-04 — UNO v5 dual 반영, 실시간 옵션 추가, 기준선 v3 기록 (PM 쪽 Claude)
- 회로·웹 담당 `LeafScore-UNO-v5-dual.zip` → `arduino/LeafScore_UNO_v5_dual/` (.ino, README, 시험 결과 문서, tests/), `PI-PROTOCOL-v2.md` → `docs/`. 보드 컴파일·업로드는 내가 하지 않음(UNO 에는 이미 v5 가 올라가 있음).
- `realtime/leafscore_rt.py` 옵션 추가(기본값은 이전 동작 그대로): `--dual`(잎별 StreamRule·손끝, `STATE,<L>,<R>` 변화 즉시 + 하트비트), 소리엽서 수신·저장(`outputs/postcards/<시각>_<uuid>.json`, 완성 블록만, `upload_postcard()` 는 자리만), `--arduino-log` 에 LOG2/CAM2, `--tip-shift FRAC`(기본 0). 판정 규칙·고정값(θ=0.3, T=0.1, k=10%, 억제 3종, 유지 규칙)은 건드리지 않음.
- 확인: 옵션 없이 Pi 파일럿 5클립(`left_edge_touch_01`, `right_vein_touch_01`, `left_blade_hover_01`, `right_blade_touch_01`, `left_none_pass_01`)의 로그 CSV 가 수정 전과 모든 열(처리 시간·시각 제외) 같음. `test_rule.py` 에 dual 판정·POSTCARD 파싱·tip-shift 테스트 추가, 전부 통과. 가짜 시리얼(pty)로 `--dual --arduino-log --postcards-dir --tip-shift` 종단 시험(엽서 JSON 저장, 중복 무시). 실제 UNO·Pi 는 확인 못 함.
- 기준선 v3 = v2 + d-이동 0.04, s01–07 LOSO로 선택(분석 담당, 12/3). 근거 수치는 분석 담당 기록(위 12/2·12/3 항목, `outputs/loso9/`, `outputs/DEVELOP_1203.md`). 이 repo 에서는 `--tip-shift 0.04` 로 켜며 기본은 꺼짐. Pi 파일럿(6 touch 클립)에서는 이동이 6개 중 1개만 바꿨고 그 1개가 나빠졌다는 분석 담당 기록이 있음 → Pi 에서 d 는 12/4 데이터로 다시 선택해야 함.
- 지도 개선 (`realtime/make_regions_pi.py`, 12/4): `--leaf-hsv [H0,H1,S0,V0]`(시든 부분용 색 범위 합집합), `--no-hull`(볼록껍질 끔), `--midrib-L/--midrib-R x1,y1,x2,y2`(주맥 직접 지정, 길이·띠 폭 규칙은 그대로), `--grid`(확인 그림 100px 격자). 기본값은 이전과 같음: 옵션 없이 만든 지도가 기존 `regions_pi` 와 label·leafmap 픽셀 단위로 동일함을 확인. `--leaf-hsv` 기본 범위 15,70,90,60 은 현재 장면(시든 부분 없음)에서 오른쪽 잎 면적이 +11% 늘어나는 정도로 정한 값이고 시든 잎으로는 확인 못 함. `scripts/new_leaf_map.sh` 가 옵션을 넘기고 `--grid` 를 항상 켬.

## 2026-12-04 — 촬영 데이터 처리 파이프라인 (`pipeline1204/`), 아직 진짜 촬영본으로는 안 돌림
- 만든 것: `pipeline1204/` (index_raw → build_maps → make_sessions → [fingertip/extract_frames, prelabel] → make_label_packs → (라벨링) → merge_label_packs → split → train → choose_d → evaluate), 실행기 `run.sh`, 설명 `README.md`, Pi 속도 측정 명령 `PI_YOLO_BENCH.md`. 라벨링 규칙서를 v2(라벨 = 손톱 박스)로 고치고 `docs/labeling_howto_1204.md` 작성.
- lock(p01·p02, 모드 lock)은 별도 버킷·별도 데이터셋(`*_lock`)으로 분리, `train.py` 가 거부, `choose_d.py` 는 train 버킷만 사용. 평가는 사람별 empty 로 만든 지도·배경으로 v2 / v3(--tip-shift) / YOLO 를 같은 `leafscore_rt.run` 경로로 채점, 클립 단위 부트스트랩 CI, 전극(`arduino_<사람>.csv`) 비교 포함.
- 수정한 기존 파일(동작 기본값 유지): `fingertip/extract_frames.py`(draft_inward_px), `prelabel.py`(draft_labels), `split.py`(all_test/no_test), `train.py`(lock 거부), `label_tool.py`(묶음 모드, 박스 크기 조절), `realtime/bench_yolo_pi.py`(--weights).
- 시험: data/pilot/20261201_pi 를 가짜 사람 ID(p01·p02=lock 흉내, p91–p94)로 심볼릭 링크(`data/raw_1204_rehearsal/`)해 `run.sh` 전 단계를 처음부터 끝까지 실행(3 epoch 학습). **파이프라인 시험용, 성능 아님.** 가짜 시각표·전극 기록 사용. 라벨링 GUI 는 못 띄워 봄(묶음 로딩·라벨 읽기/쓰기와 합치기·일치도만 시험).
- 확인 필요: map_final 폴더 이름(자동으로 가장 최근 regions_pi_* 를 고름: 시험 때 regions_pi_final2), clips_index.csv 열 이름, 전극↔잎 대응, YOLO 박스 중심 ≈ 손톱 중심이라 손끝 위치가 v2 와 다를 수 있음.

## 2026-12-04 — 확인 항목 답변 반영 + p01(lock) 이름 점검·지도 단계 (진짜 데이터 첫 확인)
**PM의 결정 (기록)**
- map_final = `data/processed/regions_pi_final2` (map_final.mp4 에서 `--no-hull --midrib-L 373,430,382,189 --midrib-R 1000,424,1000,236`). 사람별 지도도 같은 옵션 (leafA 만 해당, 잎을 바꾸면 좌표 다시). → `pipeline1204/map_options.json`.
- `clips_index.csv` 열: name,person,mode,leaf,side,part,type,rep,t_start,t_end (Pi epoch 초). 전극: touch1 = 왼쪽(A0), touch2 = 오른쪽(A1), UNO v5_dual, LOG 형식 같음.
- 라벨 박스 = 손톱 전체를 감싸는 최소 박스(살 조금 포함 OK). lock 라벨은 초안 없이 처음부터(편향 방지). 일치도 합격선: 이중 라벨 프레임에서 박스 중심 거리 중앙값 ≤ 6 px 그리고 IoU ≥ 0.5 비율 ≥ 90%, 못 넘으면 규칙서 고치고 재라벨. → `docs/labeling_rulebook_draft.md`(v2.1) 와 `tools/label_agreement.py`(IoU·합격 판정 추가).
**p01 점검 결과 (`run.sh` 의 index_raw, build_maps 만 실행, 추출·학습·평가는 안 함)**
- `data/raw_1204`: 클립 44개 + empty 1개 (모두 p01·leafA·lock, 버킷 lock 44), clips_index 에 모두 있음, 이름 점검 문제 0건, 1280×720 30fps. 정답 분포: LE/LV/LB/RE/RV/RB 각 6, X 8.
- 지도: 사람별 지도 `data/processed/day1204/maps/p01_leafA_lock`. 사용자가 준 옵션만으로는 p01 empty 에서 왼쪽 잎 오른쪽의 배경 덩어리가 잎과 함께 잡혀(왼 잎 길이 346px, 잎 폭 규칙도 따라 커짐) 내가 `--open-px 15` 를 추가(`make_regions_pi.py` 새 옵션, 기본 5 는 이전과 동일)해 떼어 냄 → 길이 L 224.2 / R 203.4 px. map_final 대비: 배경 이동 1.58 px, 잎 중심 L 0.5 / R 1.8 px, 길이차 L −42.9 / −9.4 px. ※ map_final 쪽 왼 잎(267.1px)에는 잎자루 꼬리·작은 돌기가 포함돼 있어 길이가 더 큼(확인 그림 비교). 길이는 k 박스(잎 길이 10%)에 들어가므로 map_final 과 p01 지도의 k 박스가 L 에서 약 4px 차이 날 수 있음 → 확인 필요.
- lock 분리 재확인: 학습용 데이터셋(`*_main`)은 bucket=train 만 받고 lock 사람/모드가 섞이면 `make_sessions.py` 가 중단, `train.py` 는 lock 데이터셋을 거부 (시험용 가짜 데이터로 거부 동작 확인), `choose_d.py` 는 train 버킷만 사용. p01 은 전부 lock 이라 현재 학습용 클립은 0개.
- 전극 파일 형식이 'LOG,…' 가 아니라 'A0=1037 touch=0 fault=0 audio_cmd=0  A1=1270 touch=1 …' (샘플 간격 중앙값 0.50초, 클립당 약 11샘플) 였음 → `evaluate.py` 가 두 형식을 읽도록 고침. **p01 touch 클립에서 전극 응답이 파일명 잎과 반대**: L_* touch 클립 18개 모두 touch2(A1)만, R_* touch 클립 18개 모두 touch1(A0)만 닿음 (구간 평균 0.36–0.70, hover·pass 는 0). 즉 'touch1 = 왼쪽' 이 이 데이터의 파일명 L/R 과 반대 → 영상 L/R 이 180° 회전 후 기준이라서일 수 있음(추정). `evaluate.py` 가 이 불일치를 자동 경고함. 어느 쪽 L/R 이 맞는지는 사람이 정해야 함.
- 시각표: t_end−t_start 중앙값 5.47초, 영상 길이 4.63–4.70초 (약 0.8초 차이) → 전극과 프레임 정렬 오프셋 확인 필요. 전극 간격 0.5초라 프레임 단위 일치율은 거칠다.

## 2026-12-04 — 전극 배선·시각 오프셋·라벨 도구 직사각형 (PM 답변 반영)
- **12/4 배선: A1=L, A0=R, v5 코드 가정과 반대, 촬영 후 수정 예정.** (touch2(A1) = 왼쪽 잎, touch1(A0) = 오른쪽 잎. 오늘은 배선을 안 바꿈.) `pipeline1204/evaluate.py --electrode-map` 기본값을 `L=2,R=1` 로 바꿈. 이 기본값으로 p01 touch 클립 36개를 다시 점검: 지정 전극이 반대 전극보다 더 닿은 클립 36개, 반대인 클립 0개.
- 전극 기록 형식: p01 은 v5 가 아닌 시험용 스케치(`A0=… touch=… fault=… A1=…`, 샘플 1754개, 간격 중앙값 0.50초). 사람마다 UNO 코드 버전이 다를 수 있어 `evaluate.py` 가 형식별로 읽고(스케치 / LOG 만 = v4 또는 v5 구분 못 함 / LOG+LOG2 = v5 dual) 평가 표에 사람별 형식·샘플 수·간격을 남김.
- 시각 오프셋: 영상 첫 프레임 시각 = `t_end` − 영상 길이 (rec.sh 카메라 시작 지연으로 추정), manifest `cam_start_epoch`. p01 에서 이 구간(영상 시작~t_end)의 전극 touch 비율 평균 0.631, 이전 구간(t_start~t_end) 0.537 (touch 클립 36개).
- 라벨 도구 직사각형 지원: 드래그로 박스 그리기, `,` `.` 가로, `;` `'` 세로, `[` `]` 같이 조절. 창 없이 `BoxEditor`(클릭·드래그·키) 시험 통과, 창 자체는 실제로 못 띄워 봄. 일치도(IoU)는 이미 가로·세로를 따로 읽음.

## 2026-12-04 — 전극 동시 터치 분석 (`pipeline1204/electrode_simul_touch.py` → `outputs/day1204/electrode_simul_touch.md`)
- 입력: `data/raw_1204/elec_{1_none,2a_A0only,2b_A1only,3_A0first,4_A1first}.csv` (읽기만), UNO 코드 `arduino/uno_test_1204/LeafScore_Touch_StopFix.ino` (수정 안 함). 'SOUND TEST' 부팅 점검 줄(파일마다 17줄, 약 6.9초), 재부팅 직전 버퍼의 이전 실행 센서 줄(12–26줄), TOUCH MODE 첫 샘플은 분석에서 뺌. 샘플 간격 0.5초라 조건당 샘플이 11–35개로 적음.
- 결과: 동시 터치에서 두 채널 raw 가 단독 터치 때보다 모두 낮아져 비슷해짐 (A0 단독 중앙 1513 → 양쪽 1086/1083, A1 단독 중앙 1179 → 양쪽 1040/1046). 나중에 누른 쪽 최대 raw: A1 1057, A0 1090 → 현재 ON 1100 미달 → touch=0, 먼저 누른 쪽은 OFF(A0 1050, A1 800) 위라 유지. ino Gate.update 재현이 기록과 일치(첫 샘플 4개 제외 290/294), audio_cmd = touch 294/294. 판정: **센서(값) 문제, 코드 로직 문제는 이 데이터에서 안 보임.** 원인 메커니즘(공유 송신핀 D7 등)은 확인 못 함(가설).
- 추천: A1 ON 800/OFF 700 (여유 큼), A0 ON 1060/OFF 1040 (현장 시험 5개 파일 전 구간 맞음; 여유는 상대 센서 터치 중 A0 최대 1042 까지 18, 양쪽 최소 1076 까지 16 — 좁음). p01 왼쪽 잎 터치 클립에서 A0 가 최대 1042 까지 올라가는 것을 보고 A0 ON 을 1050 → 1060 으로 올림(p01 은 lock 영상 세트라 카메라 쪽 선택에는 쓰지 않음, 전극 문턱 참고로만). ino 의 `ON[2]/OFF[2]` 를 고치는 것은 하지 않았음(원본 보존), 반영은 사람이 결정.

## 2026-12-04 저녁 — 촬영 종료, `run.sh prepare` 실행, 라벨 묶음, `--tip yolo`
- 촬영본 `data/raw_1204`: lock p01·p02 각 44 + empty, train p03·p04 각 44 + empty, 조명 p01·p02 의 bright·dark 각 touch 6 + empty (사용자 말의 '7개'는 empty 포함). p02 `L_none_pass_01` 은 clips_index 에 2개 기록 → 나중 기록(t_start 1796365676…) 사용. 맨 위에 같이 있던 비촬영 영상(map_*, empty_0*, left_/right_* 파일럿, focus_test) 16개는 무시 목록으로 처리.
- 버킷 규칙 수정: 모드가 bright/dark 이면 p01·p02 가 찍었어도 `light` 버킷(조명 세트), 모드 lock·p01·p02 는 `lock`. lock·light·newleaf 는 학습·선택 금지. `evaluate.py` 세트 이름도 bright/dark 로.
- `run.sh prepare --val-persons p04`: 사람별 지도 8개(옵션 `--no-hull --open-px 15 --midrib-L 373,430,382,189 --midrib-R 1000,424,1000,236`), map_final = regions_pi_final2 대비 배경 이동 1.58–2.56 px, 잎 중심 이동 0.5–1.8 px(왼)·0.9–6.1 px(오), 왼 잎 길이차 −41~−43 px, 오른 잎 길이차 −9~−13 px — **예외: `p01_leafA_dark` 오른 잎 +31.8 px(길이 244.6, 확인 그림에서 테이프 조각이 윤곽에 붙음) → 지도 확인 필요**. 프레임 추출 학습용 600장(손 480/없음 120), 시험용 754장(손 603/없음 151).
- 라벨 묶음: 학습용 3명(labelerA 223 / packB 224 / packC 213장, 초안 있음, 이중 라벨 60장), 시험용 2명(labelerA 413 / packB 416장, 초안 없음, 이중 라벨 75장). zip 이름 `<이름>_TRAIN.zip` / `<이름>_TEST.zip`.
- 학습 데이터셋을 잎 ROI 크롭(imgsz 320)으로 바꿈 (`make_roi_dataset.py`): 실시간은 ROI 크롭을 320 으로 넣으므로 전체 화면 640 학습과 입력 스케일이 어긋나는 문제를 막기 위함.
- `leafscore_rt.py --tip yolo --weights <best.pt|ncnn 폴더>` 추가 (기본 `--tip bg` = 이전 동작): 배경차분으로 손이 있는 잎만 골라 그 잎 ROI 에만 YOLO, 박스 중심에 `--tip-shift` d-이동(손가락 축 안쪽), 박스 없으면 `--yolo-fallback none|bg`. 확인: 기본 동작은 Pi 파일럿 5클립 로그가 수정 전과 같음, 리허설 가중치로 `--tip yolo` 실행(199프레임 중 YOLO 95회). 이 가중치는 3 epoch·전체화면 학습이라 성능 의미 없음(파이프라인 시험용). Pi 에서는 실행 못 함. numpy 2.x 충돌 정리는 `pipeline1204/PI_YOLO_BENCH.md`.

## 2026-12-04 밤 — 확인 항목 답변 반영 + ACDT 가이드 추가 요구
- (a) `p01_leafA_dark` 지도만 다시 만듦: `--open-px` 15 → **17** (15: 오른 잎 길이 244.6px 에 테이프 조각, 16: 작은 돌기가 남음 208.0px, 17 부터 분리 187.3px; 오른 잎 면적 21509 ≈ p01_lock 21386, 20 과 면적 IoU 0.965 → 떨어지는 최소값 17). 다른 사람 지도는 그대로(md5 확인). `pipeline1204/map_options.json` 의 `map_overrides`, `build_maps.py --force --tag p01_leafA_dark`. map_final 대비 오른 잎 길이차 −25.5px (17 에서 잎 끝이 조금 깎임).
- (b) 프레임 수 표(`outputs/day1204/frame_counts.md`): 200클립 중 141프레임 160개, 139프레임 38개(≈ 정상, 140 미만으로 잡히지만 영상 4.63초로 같은 길이), **실제로 짧은 것은 2개뿐**: `p02_leafA_lock_L_none_pass_02` 33프레임(시각표 구간 8.44초) — 손이 마지막 몇 프레임에야 화면 밖에서 들어오고 지나가는 동작이 안 보임(배경차분 손 검출 0프레임) → **평가 제외 표시**; `p02_leafA_lock_R_none_pass_01` 112프레임(구간 12.01초) — 손이 화면 아래에서 들어와 오른 잎 옆으로 지나가는 장면이 보임(손 검출 61프레임, 34–94번) → 그대로 사용. 제외는 `pipeline1204/exclude_clips.csv` 표시만(파일 삭제 없음), 평가·d 선택에서 빠짐.
- (c) 검증 한 명(p04) 문제 처리 순서: **p04 로 epoch(`choose_epochs.py`)·conf(`choose_conf.py`)·d(`choose_d.py --yolo`) 를 고른 뒤 같은 설정으로 p03+p04 전체 재학습** (`run.sh trainfull`, 가중치 `day1204_full`, val 점수는 독립 평가가 아님). lock·조명·newleaf 는 어느 단계에서도 사용 금지(`make_roi_dataset.py` 가 lock 사람을 거부, 학습용 데이터셋에 시험 데이터 없음). 파이프라인은 리허설 데이터로 시험(분할→ROI 크롭→학습→epoch·conf 선택→재학습), 진짜 라벨이 아직 없어 진짜 학습은 안 함.
- (5) `--tip yolo` 그림자 기준선: 같은 프레임에서 기준선(배경차분+d-이동 v3, `--baseline-shift` 0.04)을 같이 계산해 로그 `baseline_part` 에 나란히 기록 (YOLO 게이트용 배경차분 결과 재사용, 소리에는 안 씀). 추가 열 `tip_src, model_part, model_conf, baseline_part, sent_label, gated, serial_ok`, 정의는 `docs/loop_log_columns.md`. 시리얼 쓰기 실패는 예외로 죽지 않고 `serial_ok=0` 으로 기록.
- (6) `--min-conf`: 가장 높은 박스 신뢰도가 이보다 낮으면 그 프레임은 X(무음), 로그 `gated=1` (`--gate-mode immediate` 기본, `rule` 은 해제 규칙에 맡김). 기본값은 가중치 옆 `min_conf.txt` = `choose_conf.py` 가 **학습 val(p04) ROI 크롭**으로만 정한 값, 없으면 0.25 + 경고. 주의: immediate 모드에서 한 프레임만 확신도가 떨어져도 그 프레임은 X 가 되어 시리얼에 `X`→`LE` 가 번갈아 나갈 수 있음(소리 끊김 위험) — `rule` 모드가 대안.
- (7) `--power-log`(+`--power-every 60`, `--run-minutes 60`): 별도 스레드가 1분마다 `vcgencmd pmic_read_adc`·`measure_temp` 기록. 맥북에서 가짜 `vcgencmd` 로 파서·CSV 만 시험(확인 못 함: 실제 Pi 출력 형식).
- 시험: 기본 모드는 Pi 파일럿 5클립 로그가 수정 전과 같음(처리 시간 제외), `test_rule.py` 에 그림자 기준선·전력 파싱·min-conf 파일 테스트 추가 및 통과, 리허설 가중치로 `--tip yolo`(단일·dual, 게이트 0.9 에서 gated 95회, 로그 열 확인).

## 2026-12-05 — 라벨 도착(TRAIN 2벌) 합치기·학습·선택 (시험 세트 미사용)
- 도착: `packA_TRAIN_done.zip`(labelerA 223장), `packB_TRAIN_done.zip`(실제 라벨러 labelerB, 224장, `~/Downloads` 에 있었고 zip 안 경로가 `labels\파일명` 이라 파이썬으로 정규화해 풂), `packA_TEST_done.zip`(labelerA 413장, `data/processed/fingertip/day1204_lock/returned/packA_TEST/` 에 보관만, `merge-lock`·평가 안 함). 미도착: `packC_TRAIN`(실제 labelerC), `packB_TEST`(실제 labelerB). 담당 기록 `docs/label_assignments.md`.
- merge(TRAIN 2벌): 401장 합침, labelerC 몫 primary 199장은 초안이라 학습 제외(`make_roi_dataset.py` 가 `reviewed.csv` 의 이미지만 사용하도록 수정). 이중 라벨 쌍(labelerA primary/labelerB second) 25장(손 있음 20): 중심 거리 중앙값 2.4px, 90% 6.0px, IoU≥0.5 비율 0.95 → 합격선(≤6px, ≥90%) 통과, 부위 κ 0.854. 두 사람 모두 같은 b2 초안에서 시작해 독립 일치도는 아님.
- labelerB TRAIN 박스 크기 점검(수정 안 함): 180개 중 26개가 세로<20px(15)·가로 또는 세로>48px(12)(겹침 1). 그림 `outputs/day1204/label_review/packB_size_outliers.jpg`.
- v3 d 선택(`choosed`, train 클립 88개 = p03·p04, 581초): d 0 → 0.06 정답률 0.682, 0.693, 0.705, 0.682, 0.716, 0.727, 0.739, 구간이 많이 겹침. 추천 0.06 이지만 격자 끝값이라 최적이 격자 밖일 수 있음.
- 학습(`train 100`, 646초, mps, YOLO11n, 잎 ROI 크롭 imgsz 320, train p03 양성 122+음성 122 / val p04 양성 183+음성 183): best epoch 32 (`choose-epochs`), best.pt 의 val(p04) P 0.919 / R 0.872 / mAP50 0.931 / mAP50-95 0.388 (ultralytics val, 크롭 366장).
- `choose-conf`(p04 val 크롭): min_conf **0.3** (F1 0.920, 정밀도 0.933, 재현율 0.907) → `model/fingertip_runs/day1204_main/min_conf.txt`.
- `choosed-yolo`(p04 클립 44개, 584초): YOLO 박스 중심 d-이동 0, 0.01, 0.02 에서 클립 정답률 0.659 (동점), 0.03 부터 0.568–0.545 로 하락 → 추천 0 (이동 없음). 클립 44개라 구간이 넓음(예: 0.659 [0.523, 0.818]).
- 아직 안 한 것: `trainfull`(labelerC TRAIN 이 와서 `merge`·`train` 을 다시 한 뒤), `merge-lock`, `eval` (labelerB TEST 도착 후 한 번에).

## 2026-12-05 — TEST 일치도, TRAIN 3벌 재학습, d 격자 확장, 설정 고정
- 라벨 묶음 5개 모두 도착·확인 완료 (`pipeline1204/unzip_done.py` 로 풂, Windows zip 백슬래시 경로 정규화). 담당: TRAIN = labelerA / labelerB(packB) / labelerA(packC), TEST = labelerA / labelerB(packB) (`docs/label_assignments.md`).
- TEST `merge-lock` (labelerA+labelerB, 둘 다 초안 없이 그림 → 독립 일치도, 75쌍): 손 있음/없음 75/75 일치(한쪽만 none 0), 중심 거리 중앙값 2.6px / 90% 5.7px, IoU 중앙값 0.739 / IoU≥0.5 0.941 (64/68) → 합격. labelerB 박스 347개 중 305개(88%)가 기본 32×32. IoU<0.5 4쌍은 모두 중심 거리 ≤4.2px 이고 labelerA이 손톱 크기로 키운 박스(46×53 등) vs labelerB 32×32 → 위치가 아니라 크기 차이. 위치만 IoU(크기 맞춤) ≥0.5 비율 1.000. `outputs/day1204/label_agreement/day1204_lock/report.md`, sheet `outputs/day1204/label_review/test_disagreement_between_persons.jpg`.
- TRAIN `merge` 3벌 600장: 사람 간(labelerA↔labelerB) 39쌍 중심 거리 중앙값 2.2px, IoU≥0.5 0.909 → 합격. 같은 사람 재현성(labelerA↔labelerA, packC/packA 묶음) 21쌍 중심 거리 중앙값 2.7px / 90% 7.9px, IoU≥0.5 0.875 (사람 간 일치도에서 분리, 참고). `merge_label_packs.py --actual` 로 그룹 분리.
- 재학습 (`retrain_compare.md`): 이전 401장(학습 크롭 122+122, val 183+183) best epoch 32, P 0.908 / R 0.891 / mAP50 0.931 / mAP50-95 0.389, min-conf 0.3 → 새 600장(187+187, val 264+264) best epoch 40, P 0.977 / R 0.958 / mAP50 0.982 / mAP50-95 0.474, min-conf 0.35 (모두 p04 val). trainfull(p03+p04, 40 epoch, 1060초) 생성 — val 이 학습에 포함돼 지표는 참고만.
- YOLO 박스 중심 d (`choosed-yolo`, day1204_main 가중치, p04 44클립): 0 0.568, 0.01 0.591, 0.02 0.591, 0.03 0.568, 0.04 0.523, 0.05 0.523, 0.06 0.500.
- v3 d 격자 확장 (train 88클립, 이유: 기존 최고값이 격자 끝 0.06): 0 0.682, 0.02 0.705, 0.04 0.716, 0.06 0.739, 0.08 0.727, 0.10 0.716, 0.12 0.682 → 최고 0.06 (격자 안 최고값으로 확인).
- 선택 규칙 확인: 사용자 문구 "최고값과 신뢰구간 겹치는 것 중 최소 d" 로는 모든 d 가 겹쳐 0 이 됨(v3 = v2). 이전 코드 규칙(최고 정답률 중 최소 d)과 달라 사용자에게 물었고 **규칙 A(최고 정답률 중 최소 d)로 고정** 답을 받음 → v3 d = 0.06, YOLO tip-shift = 0.01.
- 설정 고정: `outputs/day1204/FROZEN_eval_config.json` (12-05 12:23:43) — v3 d 0.06, YOLO `model/fingertip_runs/day1204_full/weights/best.pt` (sha256 8b7818d4…), min-conf 0.35, tip-shift 0.01, 박스 없음 처리 none, 게이트 immediate, 기준선 고정값·지도 옵션·manifest·lock 라벨 해시. 이후 재선택 금지. 최종 평가 `pipeline1204/eval_final.py` 1회 실행(결과 폴더가 있으면 거부).
- **최종 평가 1회 실행 결과** (`outputs/day1204/eval_final/report.md`, 고정 설정 그대로, 이후 재선택 없음). 클립 정답률 [95% 구간, 클립 부트스트랩 2000]:
  - lock(87클립): v2 0.529 [0.425, 0.632], v3 0.701 [0.609, 0.793], YOLO 0.759 [0.667, 0.839]. 차이: v3−v2 +0.172 [0.092, 0.253], YOLO−v2 +0.230 [0.115, 0.345] (둘 다 0 미포함), YOLO−v3 +0.057 [−0.023, 0.138] (0 포함).
  - bright(12): 0.500 / 0.583 / 0.750, dark(12): 0.500 / 0.583 / 0.917, 조명 합(24): 0.500 / 0.583 / 0.833. 조명 합 YOLO−v2 +0.333 [0.167, 0.542], YOLO−v3 +0.250 [0.083, 0.417] (0 미포함), dark 에서도 YOLO−v2·YOLO−v3 0 미포함.
  - lock 오른쪽 잎 약점: RV v2 2/12, v3 4/12, YOLO 9/12; RE 3/12, 6/12, 7/12. V→B lock 7/24 → 5/24 → 2/24.
  - hover·pass(판정 없음이 정답) lock 15클립: v2·v3 10/15, YOLO 7/15 — 오판은 모두 blade_hover (YOLO 가 hover 를 접촉으로 더 자주 판정).
  - 손끝 위치(merge-lock 손톱 박스 안 비율, lock 473프레임): v2 0.142 (손톱 앞끝을 잡는 방식이라 박스 밖이 많음), v3 0.829, YOLO 0.915; 손 없는 프레임 오검출 v2·v3 2/111, YOLO 0/111. YOLO 손끝 찾음 0.920 (v2·v3 0.994).
  - 처리 시간(맥북): v2 5.25, v3 5.38, YOLO 21.93 ms/프레임.

## 2026-12-05 — Pi 배포용 NCNN export (고정 설정 그대로)
- `model/fingertip_runs/day1204_full/weights/best.pt` (sha256 8b7818d4…, FROZEN 과 일치) → NCNN imgsz 320 `best_ncnn_model/` (ultralytics 8.4.224, ncnn 1.0.20261020 를 envs/yolo 에 pip 설치). 파일 sha256: model.ncnn.bin 8ac727e9…, model.ncnn.param 7ee99b3f…, metadata.yaml e2efc763… → `outputs/day1204/DEPLOY_ncnn_1205.json`.
- 맥북 확인(학습 클립 p03_leafA_train_R_vein_touch_2): .pt 와 NCNN 판정 139/139 같음, 손끝 차 최대 1.4px, 신뢰도 차 최대 0.010. 처리 21.4 → 16.8 ms/프레임(맥북). Pi 에서는 실행 못 함.

## 2026-12-10 — ACDT 보고서 재료 추출·공개 초안
- McNemar 정확검정(`outputs/day1204/eval_final/clip_results.csv`, 동결 결과 재계산 없음): lock YOLO vs v2 b=25 c=5 p=0.00032, YOLO vs v3 b=10 c=5 p=0.30; 조명 합계 YOLO vs v2 8/0 p=0.0078, YOLO vs v3 6/0 p=0.031 → `acdt_extract.md` 1절.
- 개수 집계: 클립 200(평가 제외 1), 손톱 박스 이미지 p03 253(박스 201)·p04 347(282)·p01 366(328)·p02 388(284); p01·p02 가 학습·선택 입력에 없음 확인 → `acdt_extract.md` 4절.
- 공개 초안 생성: `public_repo_draft/` (코드·설정·UNO 스케치·요약 결과·README, 영상·이미지·가중치·지도 제외, 커밋·푸시 안 함).
- 공개 초안 수정: 데모 펌웨어 v5.6(md5 b987694b…) 추가, README 배선·소리 파일·60분 가동 결과(사용자 제공 수치)·한 줄 규약 데모 기재, LICENSE(AGPL-3.0)·.gitignore 추가.

## 2026-12-11 — p04 개발 클립 YOLO d 재실행 (선택용 2차 가중치, 재현 확인 + McNemar)
- 이유: `choose_d_yolo.md` 의 클립별 결과가 남아 있지 않았다. `choose_d_yolo_clips.csv` 가 없고, 로그는 d 값마다 같은 이름으로 덮어써져 d=0.06 분만 남았다.
- 실행 조건:
  - 가중치 `model/fingertip_runs/day1204_main/weights/best.pt`(600장 2차, p03 학습, sha256 05506ba5…), min-conf 0.35, 박스 없음 처리 none.
  - p04 개발 클립 44개만 썼다(`choose_d.py` 와 같은 필터, lock·조명 미사용).
  - d = 0.01, 0 두 번 실행했다.
  - 판정 경로는 `evaluate.run_clip` / `summarize` 이고, 고정값은 그대로다.
- 재현: d=0.01 26/44 = 0.591, d=0 25/44 = 0.568 → `choose_d_yolo.md` 와 같다. 클립 판정 동점 0건(두 d 모두).
- McNemar 정확검정(YOLO d=0.01 기준, v2·v3 클립별 결과는 `choose_d_clips.csv`):
  - v2(d=0) vs YOLO: 둘 다 맞음 22 / v2만 10 / YOLO만 4 / 둘 다 틀림 8. 양측 p=0.180, 단측(v2>YOLO) 0.090.
  - v3(d=0.06) vs YOLO: 23 / 10 / 3 / 8. 양측 p=0.092, 단측(v3>YOLO) 0.046.
  - 이 44클립은 YOLO d 를 고른 데이터라 독립 평가가 아니다. 단측 방향은 결과를 본 뒤 적은 것이다.
- 부위·동작별 YOLO(d=0.01) 맞은 개수: LE 2/6, LV 5/6, LB 5/6, RE 1/6, RV 2/6, RB 6/6, 띄움 1/4, 지나감 4/4.
- 결과 폴더: `rerun_p04_1211/`(scratchpad 에서 복사; `logs_d0.01/`, `logs_d0.0/`, `yolo_p04_clips.csv`, `rerun.py`, `run.log`). 표는 `acdt_extract3.md` 5절. `outputs/`·기존 결과는 건드리지 않았다.
- 다음: 가장자리 놓침 원인 정리(`acdt_extract3.md` 6절, 보고만).
