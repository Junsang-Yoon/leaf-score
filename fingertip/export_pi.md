# Pi 5 용 변환 방법 (문서만 — 이 저장소에서는 변환·Pi 실행을 해 보지 않음, 확인 못 함)

모델: `model/fingertip_runs/<이름>/weights/best.pt` (Ultralytics YOLO11n 계열, 1클래스 fingertip).

## 방법 1 (권장 시도): NCNN
맥북(envs/yolo)에서:
```
envs/yolo/bin/yolo export model=model/fingertip_runs/<이름>/weights/best.pt format=ncnn imgsz=320
```
- 결과 폴더 `best_ncnn_model/` (`model.ncnn.param`, `model.ncnn.bin`)를 Pi 로 복사.
- Pi: `pip install ncnn ultralytics` (또는 apt/venv 에서 ncnn 설치) 후 `YOLO("best_ncnn_model")(frame, imgsz=320)`.
- imgsz 는 손끝 박스(약 20–30px, 1280x720 기준)가 줄어들어도 보이는지 맥북에서 먼저 확인한 뒤 정한다 (ROI 만 잘라 넣으면 더 작은 입력 가능, 이 경우 ROI 좌표를 되돌리는 코드가 필요).

## 방법 2: ONNX + onnxruntime (aarch64 휠 있음, 추정)
```
yolo export model=best.pt format=onnx imgsz=320 simplify=True
```
Pi 에서 `pip install onnxruntime` 후 직접 후처리(NMS)를 구현. NCNN 이 안 되면 대안.

## 확인할 것 (Pi 에서, 실제로 해 봐야 아는 것)
- 프레임당 추론 ms (현재 기준선 처리 평균 약 17 ms). 30 fps 목표면 기준선 + 모델 합쳐 33 ms 안이어야 함.
- 모델 손끝이 기준선과 같은 입력 크기·ROI 에서 도는지, 카메라 센서 모드 2304x1296 → 1280x720 출력 그대로인지.
- 맥북 MPS 로 학습한 가중치는 CPU/NCNN 에서도 같은 결과가 나오는지 (같은 이미지 몇 장으로 좌표 비교).
