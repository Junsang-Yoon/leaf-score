# T1. pre-trained 후보표 (웹 검색 없이 작성, 사용자 제공 정보 + 미확인 표기)

| 후보 | 출력 | 설치 | 가중치 | 라이선스 | Mac/CPU | Pi 5 CPU 예상 fps | 역할 |
|---|---|---|---|---|---|---|---|
| MediaPipe Hands (Tasks `hand_landmarker.task`) | 손 관절 21개 (검지 끝 = 8번), 손 검출 | `pip install mediapipe` | hand_landmarker.task (스크립트 주석의 URL) | 미확인 | 가능 (CPU) | 9.5 fps 실측(s01 영상, 손 검출 0%) | **1순위, Pi 가능**. 손등이 화면에 있어야 검출됨 |
| 100DOH hand_object_detector (`ddshan/hand_object_detector`) | 손 박스 + 접촉 상태 | CUDA 빌드 필요 | 미확인 | 미확인 | Mac 어려움 | 실행 불가(Faster R-CNN) | 노트북/Colab 참고용, **이번에는 미실행** |
| ContactHands | 손 박스 + 접촉 상태 | 미확인 | 미확인 | 미확인 | 미확인 | 무거운 검출기 계열, 미확인 | 참고용, **미실행** |
| YOLO nano (Ultralytics) | 박스(손톱 박스는 추가 학습 필요) | `pip install ultralytics` | 손톱용은 직접 학습 | 미확인 | 가능 (미실측) | 미확인 (nano 급이라 실행 가능 크기) | 손톱 박스 추가 학습 후보 |
