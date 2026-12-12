# 작업 A — 공개 손/손-접촉 모델 후보 (조사일 2026-12-01 밤; 웹 검색 + 공식 저장소 README 직접 확인)

"확인함" = README/라이선스 파일을 이 세션에서 내려받아 읽음, "확인 못 함" = 못 읽었거나 실행해 보지 않음. 가중치·코드는 공식 출처만 사용, 영상·사진은 어디에도 올리지 않음.

| 후보 | 출력 | 출처 (링크) | 가중치 | 라이선스 | 맥북 실행 | 이번 시험 |
|---|---|---|---|---|---|---|
| **MediaPipe Hand Landmarker** (Tasks) | 손 21점 (검지끝=8) | [google-ai-edge/mediapipe](https://github.com/google-ai-edge/mediapipe) | [hand_landmarker.task](https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task) 7.8 MB (HTTP 200 확인) | 코드 Apache-2.0 (LICENSE 확인함); 모델 파일 조건은 확인 못 함 | 가능 (`.venv`, pip) | **실행함** |
| **rtmlib** (RTMDet-nano 손 검출 + RTMPose-m hand5 21점, ONNX) | 손 박스 + 21점 (8번 = 검지끝) | [Tau-J/rtmlib](https://github.com/Tau-J/rtmlib) (pip `rtmlib` 0.0.16) | [RTMDet-nano hand](https://download.openmmlab.com/mmpose/v1/projects/rtmposev1/onnx_sdk/rtmdet_nano_8xb32-300e_hand-267f9c8f.zip) 4.0 MB, [RTMPose-m hand5](https://download.openmmlab.com/mmpose/v1/projects/rtmposev1/onnx_sdk/rtmpose-m_simcc-hand5_pt-aic-coco_210e-256x256-74fb594_20230320.zip) 55 MB (OpenMMLab 공식 다운로드 서버) | 코드 Apache-2.0 (README 확인함). README 가 가중치는 학습 데이터셋 라이선스를 따로 보라고 경고함 (상용 시 확인 필요) | 가능 (`envs/rtmlib`, onnxruntime CPU) | **실행함** |
| **100DOH hand_object_detector** (Faster R-CNN, 손 + 접촉 상태 N/S/O/P/F) | 손 박스 + 접촉 상태 | [ddshan/hand_object_detector](https://github.com/ddshan/hand_object_detector), 논문 [arXiv 2006.06669](https://arxiv.org/abs/2006.06669) | README 의 Google Drive 링크 (faster_rcnn_1_8_132028.pth 등) + ResNet-101 caffe 가중치 별도 | MIT (LICENSE 확인함) | **어려움**: README 가 Python 3.8 · PyTorch 1.12.1 · CUDA 11.3 + CUDA 연산 컴파일(`setup.py build develop`)을 요구. 이 맥북은 Python 3.14 뿐 (conda/pyenv/brew 없음, 설치 금지 규칙) | **실행 못 함** (환경 불일치, 시도하지 않음) |
| **ContactHands** (Detectron2 기반 손 + 접촉 상태) | 손 박스 + 접촉(No/Self/Other/Object) | [cvlab-stonybrook/ContactHands](https://github.com/cvlab-stonybrook/ContactHands), 논문 NeurIPS 2020 | README 의 [Google Drive 폴더](https://drive.google.com/drive/folders/1YpH6AXdurOb0NDgzcaHmWbLDlsZeXlwr) | 라이선스 파일 확인 못 함 | **어려움**: INSTALL.md 가 Python 3.7 + Detectron2 v0.1.1 특정 커밋 + 구버전 PyTorch 요구 | **실행 못 함** (환경 불일치, 시도하지 않음) |
| **Hands23 detector** (Detectron2, 손·물체·접촉) | 손/물체 박스 + 접촉 | [EvaCheng-cty/hands23_detector](https://github.com/EvaCheng-cty/hands23_detector), 논문 NeurIPS 2023 | [model_hands23.pth](https://fouheylab.eecs.umich.edu/~dandans/projects/hands23/model_weights/model_hands23.pth) (저자 연구실 서버) | 확인 못 함 | README 는 Python 3.10 · PyTorch 2.0 · CUDA 11.8 + `detectron2` 설치를 요구 (CUDA 없이 CPU 는 가능할 수 있음, 확인 못 함). ResNeXt-101 급이라 Pi 5 실시간은 불가로 보임(추정) | **설치 시도 — 결과는 summary.md 의 '시도 기록' 참고** |
| **Ultralytics YOLO 손 키포인트** | (학습해야 함) | [Hand Keypoints 데이터셋 문서](https://docs.ultralytics.com/datasets/pose/hand-keypoints) | **공식 손 가중치 없음** (유지보수자 답변: COCO-pose 사전학습 모델에서 전이학습 권장 — 검색 결과 기준, 직접 확인 못 함) | 문서·코드 AGPL-3.0 (검색 결과 기준; 사용 전 확인) | 가능 (`envs/yolo`) | 사전학습 손 가중치가 없어 A 에서는 제외. B 의 손끝 박스 학습 출발점 (공식 `yolo11n.pt`) 으로 사용 |
| 커뮤니티 YOLO 손 가중치 (예: Hugging Face·GitHub 개인 저장소) | 박스/키포인트 | — | 출처·학습 데이터 불분명 | 불분명 | — | **사용 안 함** (출처가 불분명한 가중치 금지 규칙) |

## 접촉 모델에 대한 메모
- 100DOH/ContactHands/Hands23 의 접촉 상태는 '손이 물체에 닿았는가'(손 전체 단위)이고, 우리가 필요한 '손끝이 잎의 어느 부위에 닿았는가'(2D 겹침)와 단위가 다르다. 교수님 피드백("기존 모델을 먼저 시험")에 답하려면 최소 하나는 시험해 두는 것이 좋으나, 이 맥북 환경에서는 공식 설치 환경이 맞지 않는다.
- 접촉 상태 출력의 시험은 **이번에 못 함**이며, 결과표에 "접촉 상태 출력: 없음" 으로 표시한다.
