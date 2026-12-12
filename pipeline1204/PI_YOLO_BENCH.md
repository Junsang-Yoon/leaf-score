# Pi 5 에서 YOLO 속도 측정 — 명령 정리 (이 문서의 Pi 명령은 내가 실행하지 않았음, 확인 못 함)

측정 도구: `realtime/bench_yolo_pi.py` (팀원 작성). 잎 ROI 를 잘라 320px 로 추론, 앞 20프레임은 버리고 ROI 1개/2개 시간을 따로 낸다. 판단 기준은 기준선 처리 평균 약 17ms 와 합쳐 33ms(30fps) 안인지.
학습한 모델도 쓸 수 있게 `--weights` 를 추가했다 (속도는 학습 전 yolo11n.pt 와 거의 같다는 것이 작성자 설명, 실제로 재 봐야 앎).

## 1. 맥에서 Pi 로 복사 (ssh 는 IPv6 라 `-6` 필요, 비밀번호는 팀 단톡 — 여기에 쓰지 않음)
```
cd "<프로젝트 폴더>"
rsync -avR -e "ssh -6" --exclude='__pycache__' realtime baseline/overlap_rule.py data/processed/regions_pi <user>@<pi-host>.local:~/leaf-score/
# 학습한 가중치로 재려면 (학습 뒤): best.pt 도 복사
rsync -av -e "ssh -6" model/fingertip_runs/day1204_main/weights/best.pt <user>@<pi-host>.local:~/leaf-score/best.pt
```

## 2. Pi 에서
```
ssh -6 <user>@<pi-host>.local
cd ~/leaf-score
```
| 단계 | 명령 | sudo |
|---|---|---|
| 가상환경 만들기 (apt 의 picamera2·cv2·numpy 를 같이 보게) | `python3 -m venv --system-site-packages ~/venv-yolo` | 불필요 |
| 설치 (용량 큼: torch 포함, 시간·디스크 확인 못 함) | `~/venv-yolo/bin/pip install ultralytics ncnn` | **불필요** (venv 안) |
| apt 로 카메라 패키지가 아직 없다면 | `sudo apt update && sudo apt install -y python3-picamera2 python3-opencv python3-numpy` | **필요** |
| 속도 측정 — 카메라, NCNN (권장) | `~/venv-yolo/bin/python realtime/bench_yolo_pi.py --source pi --format ncnn` | 불필요 |
| 비교: PyTorch CPU | `~/venv-yolo/bin/python realtime/bench_yolo_pi.py --source pi --format pt` | 불필요 |
| 카메라 없이 녹화 영상으로 | `~/venv-yolo/bin/python realtime/bench_yolo_pi.py --source <영상.mp4> --format ncnn` | 불필요 |
| 학습한 가중치로 | `... --weights ~/leaf-score/best.pt --format ncnn` | 불필요 |

- 결과: `outputs/bench_yolo/<format>_<host>.csv`. 맥으로 가져오기: `scp -6 <user>@<pi-host>.local:~/leaf-score/outputs/bench_yolo/*.csv outputs/bench_yolo/`
- 모델 파일이 없으면 ultralytics 가 `yolo11n.pt` 를 공식 서버에서 내려받는다 (Pi 인터넷 필요). 영상은 어디에도 올리지 않음.
- 주의(확인 못 함): `pip install ultralytics` 가 `opencv-python` 을 같이 설치해 apt 의 `python3-opencv` 와 충돌할 수 있음. 카메라(picamera2) 오류가 나면 venv 에서 `pip uninstall opencv-python` 후 다시 시도.
- 실시간 루프(`leafscore_rt.py`)에 YOLO 를 끼우는 것은 아직 안 했다 (평가는 `pipeline1204/evaluate.py` 에서 `YoloTipFinder` 로만). Pi 에서 YOLO 로 실시간 판정을 돌리려면 별도 작업이 필요하다.

---
# 12/4 추가: 실시간 `--tip yolo` 실행과 numpy 2.x 충돌 정리 (Pi 에서 실행해 보지 않음, 확인 못 함)

## 실시간에서 YOLO 쓰기
- 맥에서 NCNN 변환 (학습 끝난 뒤): `envs/yolo/bin/yolo export model=model/fingertip_runs/day1204_main/weights/best.pt format=ncnn imgsz=320` → `best_ncnn_model/` 폴더
- Pi 로 복사: `rsync -avR -e "ssh -6" model/fingertip_runs/day1204_main/weights/best_ncnn_model <user>@<pi-host>.local:~/leaf-score/`
- Pi 실행 (map·옵션은 평소와 같음):
  `~/venv-yolo/bin/python realtime/leafscore_rt.py --source pi --rotate180 --tip yolo --weights model/fingertip_runs/day1204_main/weights/best_ncnn_model --yolo-imgsz 320 --tip-shift <고른 d> --log outputs/realtime/yolo_01.csv`
  (`--rotate180` 은 카메라를 거꾸로 달았을 때, 지도는 같은 방향 영상으로 만든 것을 쓴다.)
- 동작: 배경차분으로 손이 있는 잎(ROI)을 고르고, 그 잎 한 장에만 YOLO 를 돌린다 (손 없는 프레임은 YOLO 0회). 박스 중심(손톱 중심)을 손톱 안쪽 방향(배경차분 손가락 축)으로 `--tip-shift × 잎 길이` px 이동. 박스가 안 나오면 기본은 그 잎을 손 없음으로 두고, `--yolo-fallback bg` 면 배경차분 손끝을 쓴다. 옵션 없이 쓰면 이전과 같은 배경차분 동작.
- 시간 추정 (**추정**, 단순 합): 측정값 NCNN 320px 잎 1개 평균 25 ms / 95% 35 ms + 배경차분 루프 약 13–17 ms(12/1 Pi 측정) → 손이 있는 프레임 평균 약 38–42 ms (30fps 한도 33.3 ms 초과, 약 24–26 fps), 95% 약 48–52 ms. 손이 없는 프레임은 배경차분만. 실제 `leafscore_rt.py` 의 `[통계 …]` 줄로 재 봐야 한다. 부족하면 (미구현 제안): YOLO 를 손이 있는 잎에서 2프레임에 1번만 돌리고 사이는 배경차분 손끝 사용 / 손 덩어리 주변만 더 작게 잘라 imgsz 를 낮춤(재학습 필요).
- 학습 입력과 맞추기: 학습은 `make_roi_dataset.py` 로 만든 **잎 ROI 크롭**(imgsz 320)으로 했으므로 실시간 입력(ROI 크롭, imgsz 320)과 같다. 전체 화면(1280×720)으로 학습한 가중치를 크롭에 넣으면 손톱 크기가 어긋난다.

## venv-yolo 의 numpy 2.x 가 picamera2 와 충돌 (simplejpeg dtype 오류)
- 원인(추정): `--system-site-packages` venv 에서 `pip install ultralytics` 가 numpy 2.x 를 venv 안에 깔아 apt 의 numpy 1.x 를 가린다. apt 로 깐 `simplejpeg`(picamera2 가 씀)는 numpy 1.x 용으로 컴파일돼 있어 numpy 2.x 와 만나면 dtype 크기 오류가 난다.
- 확인: `~/venv-yolo/bin/python -c "import numpy, simplejpeg; print(numpy.__version__)"` (오류가 나면 이 문제)
- **방법 1 (먼저 시도): venv 의 numpy 를 1.x 로 고정** — sudo 불필요
  ```
  ~/venv-yolo/bin/pip install "numpy<2"
  ~/venv-yolo/bin/python -c "import numpy, cv2, simplejpeg, ultralytics, ncnn; from picamera2 import Picamera2; print(numpy.__version__, 'ok')"
  ```
  ultralytics·ncnn·opencv 가 numpy 1.x 에서 도는지는 이 명령으로 확인 (확인 못 함). `pip check` 가 불평하면 그 패키지만 호환 버전으로.
- 방법 2: numpy 2 를 그대로 두고 simplejpeg 를 numpy 2 에 맞게 다시 설치 — `~/venv-yolo/bin/pip install -U --force-reinstall simplejpeg` (새 wheel 이 없으면 소스 빌드가 필요: `sudo apt install -y python3-dev build-essential` 후 `pip install --no-binary simplejpeg simplejpeg`, sudo 필요)
- 방법 3 (최후): 카메라는 apt 파이썬(`/usr/bin/python3`, numpy 1.x)으로 열고 YOLO 는 따로 venv 프로세스에서 돌려 프레임을 넘기는 구조 — 지금 코드에는 없음.
- 어느 방법이든 끝나면 `python3 realtime/test_rule.py` 와 `--source pi` 카메라 확인(`rpicam-hello -t 3000`) 후 `--tip yolo` 를 실행한다. opencv 가 pip 쪽 `opencv-python` 과 apt 쪽 `python3-opencv` 로 둘 다 있으면 `pip uninstall opencv-python` 으로 하나만 남긴다.

## 12/4 추가 2: 그림자 기준선·확신도 게이트·전력 로그 (Pi 에서 실행해 보지 않음)
- `--tip yolo` 로 돌 때는 같은 프레임의 기준선(배경차분 v3) 판정이 로그에 `baseline_part` 로 나란히 남는다 (배경차분을 한 번 더 돌리지 않고 게이트용 결과를 재사용). 열 정의는 `docs/loop_log_columns.md`.
- `--min-conf`: 기본값은 가중치 옆 `min_conf.txt`. **NCNN 폴더를 Pi 로 복사할 때 이 파일도 같은 위치(NCNN 폴더와 같은 `weights/` 안, 즉 `best_ncnn_model` 의 부모)에 두어야** 한다:
  `rsync -av -e "ssh -6" model/fingertip_runs/day1204_full/min_conf.txt <user>@<pi-host>.local:~/leaf-score/model/fingertip_runs/day1204_full/`
  (없으면 0.25 로 대체하고 시작 때 경고가 나온다.) 이 값은 p04 val 로 고른 것이고 lock·조명으로 바꾸지 않는다.
- 60분 전력·온도 기록 (sudo 불필요, `vcgencmd` 는 Pi 에 기본 설치):
  `~/venv-yolo/bin/python realtime/leafscore_rt.py --source pi --rotate180 --tip yolo --weights model/fingertip_runs/day1204_full/weights/best_ncnn_model --serial /dev/ttyACM0 --dual --power-log outputs/realtime/power_60min.csv --power-every 60 --run-minutes 60 --log outputs/realtime/yolo_60min.csv`
  결과 가져오기: `scp -6 <user>@<pi-host>.local:~/leaf-score/outputs/realtime/*60min.csv outputs/realtime/`
- `vcgencmd pmic_read_adc` 출력 형식과 값 해석은 Pi 에서 한 번 직접 확인할 것 (이 저장소의 파서는 `NAME current(n)=…A` / `NAME volt(n)=…V` 줄 형식을 가정해 맥북에서 가짜 출력으로만 시험함, 확인 못 함).
