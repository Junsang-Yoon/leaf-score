# val(p04) 곡선에서 고른 epoch

- 실행 폴더 model/fingertip_runs/day1204_rehearsal_main, 전체 epoch 3, 지표 `metrics/mAP50-95(B)`
- **선택 epoch = 1** (val mAP50-95 = 0.0000, 동점이면 앞선 epoch)

| epoch | val mAP50-95 |
|---|---|
| 1 | 0.0000 |
| 2 | 0.0000 |
| 3 | 0.0000 |

val 사람이 p04 한 명이라 곡선이 거칠다. 이 epoch 은 최종 재학습(p03+p04)에 그대로 쓰고, 재학습 뒤 lock·조명 결과를 보고 바꾸지 않는다.
