#!/usr/bin/env bash
# 12/4 촬영 데이터 처리 단계 실행기. 사용: pipeline1204/run.sh <단계> [인자...]
#   prepare  [--val-persons p05 ...]  : 이름 점검(manifest) → 사람별 지도·map_final 차이표 → 학습/lock 세트 → 프레임 추출 → 초안 박스
#   packs    <라벨러 이름 ...>        : 학습 세트를 클립 단위로 나눠 라벨링 묶음(zip) 만들기 (10% 이중 라벨). lock 세트 묶음은 packs-lock
#   packs-lock <라벨러 이름 ...>      : 시험(lock) 세트 라벨링 묶음 (초안 없음, 처음부터)
#   merge    <돌려받은 묶음 폴더 ...> : 학습 세트 라벨 합치기 + 이중 라벨 일치도   (merge-lock 도 같음)
#   train    [에폭]                   : 사람 단위 분할 → YOLO11n 학습 (lock 은 거부됨)
#   choose-epochs / choose-conf        : p04 검증으로 epoch·min-conf 고르기
#   trainfull [에폭]                  : 최종 재학습 (선택한 설정 그대로 p03+p04 전체; lock·조명 미사용)
#   choosed                           : v3 d 비율 고르기 (개발용 train 클립만)
#   choosed-yolo <가중치> <검증 사람>  : YOLO 박스 중심 d-이동 고르기 (학습에 안 쓴 사람 클립만)
#   eval     [v3 비율] [yolo 이동 비율] : v2 / v3 / YOLO 비교 + 전극 비교 (lock, bright, dark, newleaf)
# 시험용(가짜 데이터)으로 돌리려면:  DAY1204_NAME=day1204_rehearsal DAY1204_RAW=data/raw_1204_rehearsal pipeline1204/run.sh <단계>
set -euo pipefail
cd "$(dirname "$0")/.."
export DAY1204_NAME="${DAY1204_NAME:-day1204}" DAY1204_RAW="${DAY1204_RAW:-data/raw_1204}"
PY=.venv/bin/python; YPY=envs/yolo/bin/python; N="$DAY1204_NAME"; C="data/processed/$N"
stage="${1:-}"; shift || true
case "$stage" in
  prepare)
    $PY pipeline1204/index_raw.py
    $PY pipeline1204/build_maps.py
    $PY pipeline1204/make_sessions.py "$@"
    for k in main lock; do $YPY fingertip/extract_frames.py $C/config_$k.yaml; $YPY fingertip/prelabel.py $C/config_$k.yaml; done ;;
  packs)       $PY pipeline1204/make_label_packs.py $C/config_main.yaml --labelers "$@" ;;
  packs-lock)  $PY pipeline1204/make_label_packs.py $C/config_lock.yaml --labelers "$@" ;;
  merge)       $PY pipeline1204/merge_label_packs.py $C/config_main.yaml "$@" ;;
  merge-lock)  $PY pipeline1204/merge_label_packs.py $C/config_lock.yaml "$@" ;;
  train)
    if [ $# -ge 1 ]; then sed -i.bak "s/^  epochs: .*/  epochs: $1/" $C/config_main.yaml && rm $C/config_main.yaml.bak; fi
    $YPY fingertip/split.py $C/config_main.yaml; $YPY fingertip/split.py $C/config_lock.yaml
    $YPY pipeline1204/make_roi_dataset.py $C/config_main.yaml
    $YPY fingertip/train.py $C/config_main.yaml ;;
  choose-epochs) $PY pipeline1204/choose_epochs.py ;;                   # p04 val 곡선에서 epoch 선택
  choose-conf) $YPY pipeline1204/choose_conf.py ;;                       # p04 val ROI 크롭에서 --min-conf 선택
  trainfull)                                                             # 최종 재학습: 같은 설정으로 p03+p04 전체 (먼저 choose-epochs, choose-conf, choosed-yolo)
    $PY pipeline1204/make_full_config.py "$@"
    $YPY pipeline1204/make_roi_dataset.py $C/config_main.yaml --full
    $YPY fingertip/train.py $C/config_full.yaml
    [ -f model/fingertip_runs/${N}_main/min_conf.txt ] && cp model/fingertip_runs/${N}_main/min_conf.txt model/fingertip_runs/${N}_full/min_conf.txt || true ;;
  choosed)     $PY pipeline1204/choose_d.py ;;                      # (YOLO 박스 중심 d: choosed-yolo <가중치> <검증 사람>)
  choosed-yolo) $YPY pipeline1204/choose_d.py --yolo "$1" --persons "${@:2}" ;;
  eval)        # 최종 재학습 모델(_full)이 있으면 그것으로, 없으면 _main 으로 평가
    W=model/fingertip_runs/${N}_full/weights/best.pt; [ -f "$W" ] || W=model/fingertip_runs/${N}_main/weights/best.pt; echo "YOLO 가중치: $W"
    $YPY pipeline1204/evaluate.py --methods v2 v3 yolo:$W --frac "${1:-0.04}" --yolo-shift "${2:-0}" ;;
  *) sed -n 2,14p "$0"; exit 1 ;;
esac
