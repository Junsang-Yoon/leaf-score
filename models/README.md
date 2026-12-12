# models/

| 폴더 | 내용 |
|---|---|
| `day1204_full/` | 최종 평가·배포 모델: `best.pt`, NCNN 변환본 `best_ncnn_model/`, `args.yaml`, `results.csv` |
| `day1204_main/` | 선택용 모델(epoch·conf·d 선택에 사용): `best.pt`, `args.yaml`, `results.csv` |

SHA-256은 `SHA256SUMS.txt`에 있다.

- `day1204_full/best.pt`와 NCNN의 `model.ncnn.bin`·`model.ncnn.param`·`model_ncnn.py`는 FROZEN·DEPLOY 기록(`results/FROZEN_eval_config.json`, `results/DEPLOY_ncnn_1205.json`)의 SHA-256과 같다.
- `best_ncnn_model/metadata.yaml`과 `args.yaml` 2개는 개인 경로를 `~`로 바꿔서 DEPLOY 기록의 해시와 다르다.
