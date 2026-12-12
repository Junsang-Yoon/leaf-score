# Pi 첫 실행 체크리스트 (화면 출력만, 시리얼 없음)

Pi: `<user>@<pi-host>.local` (맥에서 ssh 키로 접속). 영상 데이터는 복사하지 않는다. 배경은 Pi 에서 시작할 때 빈 화면으로 직접 학습하므로 배경 파일은 필요 없다.

**맥에서 (프로젝트 폴더 `leaf-score-acdt 2` 안에서)**
1. [ ] 접속 확인: `ssh <user>@<pi-host>.local 'hostname && uname -m && python3 --version'`
2. [ ] 복사 (realtime, 기준선 판정 함수, Pi 부위 지도 3개 파일만):
   `rsync -avR --exclude='__pycache__' realtime baseline/overlap_rule.py data/processed/regions_pi <user>@<pi-host>.local:~/leaf-score/`

**Pi 에서 (`ssh <user>@<pi-host>.local` 로 들어간 뒤)**
3. [ ] 설치 확인: `python3 -c "import picamera2, cv2, numpy; print('picamera2 ok, cv2', cv2.__version__)"` → 에러 없으면 설치돼 있음 (이미 설치돼 있으면 4번 건너뜀)
4. [ ] 모자란 것만 설치: `sudo apt update && sudo apt install -y python3-picamera2 python3-opencv python3-numpy` (시리얼은 이번에 안 쓰므로 `python3-serial` 은 나중에)
5. [ ] 카메라 확인: `rpicam-hello -t 3000` (영상이 뜨거나 에러 없이 끝나면 OK)
6. [ ] 단위 테스트: `cd ~/leaf-score && python3 realtime/test_rule.py` → "StreamRule 단위 테스트 통과"
7. [ ] 실행 (시작하면 3초 동안 빈 화면 학습, **손을 치울 것**; 종료 Ctrl+C):
   `cd ~/leaf-score && python3 realtime/leafscore_rt.py --source pi --log outputs/realtime/pi_first.csv`
   - 녹화 때와 같은 카메라 값이 기본: `--lens-position 2.5`, `--awb indoor`, 노출 자동
   - 센서 모드는 녹화 때와 같은 전체 화면 2304x1296 으로 강제하고 출력만 1280x720 (시작 때 `[pi] 센서 모드 …`, `ScalerCrop=…` 줄로 확인; `Selected sensor format: 2304x1296` 이어야 함)
   - 원인 확인용 옵션: `--snapshot`(outputs/realtime/snap/ 에 지도·ROI·손끝·판정 그림 저장, bg_ref.jpg 는 학습된 배경), `--verbose`(1초마다 손끝/부위/판정 한 줄)
   - 10초마다 `[통계 …] 처리 평균 … ms | 실제 fps …` 가 나온다. 판정이 바뀔 때 `판정 X -> LE` 같은 줄이 나온다.
8. [ ] 확인할 것: 손 없을 때 `X` 유지 / 왼쪽·오른쪽 잎을 5초쯤 눌러 `L…` `R…` 가 나오는지 / 실제 fps 가 30 근처인지 / 처리 시간(ms)
9. [ ] 끝난 뒤 맥에서 로그 가져오기: `scp <user>@<pi-host>.local:~/leaf-score/outputs/realtime/pi_first.csv outputs/realtime/`

---

# Leaf Score 실시간 루프 (realtime/leafscore_rt.py)

기준선 규칙(겹침 θ=0.3, 지속 T=0.1초, 손끝 박스 k=10%, 억제 3종)을 프레임마다 돌려, **판정이 바뀔 때만** 시리얼로 한 줄을 보낸다.
손끝은 (b2) ROI 배경차분(구리 격자 제외 없음, Pi 용 피부색 Cr 125–150·Cb 95–125). MediaPipe 는 쓰지 않는다.
고정값은 `leafscore_rt.py` 맨 위 `BASELINE`, `SKIN`, `ROI`. **바꾸려면 먼저 사용자 승인.**

## 시리얼 규약 (한 줄 = 문자 + `\n`, 판정이 바뀔 때만)
| 보내는 값 | 뜻 |
|---|---|
| `LE` `LV` `LB` | 왼쪽 잎의 가장자리 / 잎맥 / 잎면 |
| `RE` `RV` `RB` | 오른쪽 잎의 가장자리 / 잎맥 / 잎면 |
| `X` | 손 없음 · 판정 없음 (프로그램 종료 때도 보냄) |

## Pi 5 에서 실행
Raspberry Pi OS 64-bit (Bookworm), Camera Module 3 연결 상태. (이 문서의 Pi 경로는 맥북에서 시험하지 못함: 맥북 시험은 mp4 입력만.)
```bash
# 1) 패키지 (Picamera2·OpenCV 는 apt 로 설치하는 것이 안전)
sudo apt update
sudo apt install -y python3-picamera2 python3-opencv python3-numpy python3-serial python3-yaml
rpicam-hello -t 3000          # 카메라가 보이는지 확인
sudo usermod -aG dialout $USER   # 시리얼 권한, 한 번만 하고 재로그인

# 2) 저장소 복사 (필요한 것: baseline/, realtime/, data/processed/regions_pi/)
cd ~/leaf-score
python3 realtime/test_rule.py     # StreamRule 단위 테스트

# 3) 실행: 시작하면 --bg-seconds 초 동안 빈 화면을 학습한다 → 이때 손을 치울 것
python3 realtime/leafscore_rt.py --source pi --log outputs/realtime/live.csv                       # 화면(터미널) 출력만
python3 realtime/leafscore_rt.py --source pi --serial /dev/ttyACM0 --log outputs/realtime/live.csv   # 시리얼 전송
python3 realtime/leafscore_rt.py --source pi --show            # 모니터 연결 시 영상 창 (Esc 로 종료)
```
- 기본값은 녹화 때와 같다: `--lens-position 2.5 --awb indoor`, 노출 자동. 화이트밸런스를 값으로 고정하려면 `--colour-gains R B`, 노출도 고정하려면 `--lock-ae`.
- 파이썬 가상환경을 쓰려면 `python3 -m venv --system-site-packages .venv-pi` (apt 로 깐 picamera2 가 보여야 함).
- `pip install pyserial` 로도 되지만 apt 의 `python3-serial` 이 간단하다. `--serial` 을 안 쓰면 없어도 된다.

## 맥북에서 mp4 로 시험
```bash
.venv/bin/python realtime/leafscore_rt.py --source data/pilot/20261201_pi/left_edge_touch_01.mp4 \
    --bg-from data/pilot/20261201_pi/empty_01.mp4 --log outputs/realtime/logs/test.csv
.venv/bin/python realtime/run_pilot_clips.py       # 파일럿 전부 → outputs/realtime/pi_pilot_clips.md
```

## 부위 지도 (잎을 바꾸면 다시 만든다)
```bash
python3 realtime/make_bg_median.py empty.mp4 bg.jpg          # 빈 화면 영상 → 중앙값 이미지
python3 realtime/make_regions_pi.py bg.jpg                  # 자동 초안 → data/processed/regions_pi/ + outputs/review/regions_pi/
```
초안이므로 `outputs/review/regions_pi/*.jpg` 를 사람이 확인한 뒤에 쓴다. 카메라·받침대 위치가 바뀌면 `ROI` 도 다시 정한다.

## 로그 CSV 열
`ts_s, frame, hand_found, tip_x, tip_y, region(프레임 라벨), decision(현재 판정), sent(시리얼 전송 여부), proc_ms(프레임 처리 시간), person, expected(--script 정답)`

## 규칙 해석 (오프라인 `detect_events` 와 다른 점)
- 진입(판정 시작): 같은 부위 라벨이 진입 대기 0.2초(6프레임) 뒤 T=0.1초(3프레임) 이어질 때 (속도 억제 적용, 기준선 그대로).
- 유지 (실시간 전용, 12/1 수정): 판정이 켜진 뒤 손끝이 같은 잎·같은 부위 안에 있으면 속도 조건과 상관없이 유지. 다른 부위로 가면 X 를 거치지 않고, 새 부위가 진입 조건을 채울 때 바로 전환.
- `X` 는 부위 밖 또는 손 없음이 `RELEASE_FRAMES=5` 프레임 이상일 때만. 다시 들어오면 새 이벤트. (`StreamRule(hold=False)` 는 첫 버전 재현용)
- `RELEASE_FRAMES=5` 는 실시간용 값(오프라인 평가에는 없음). 바꾸려면 승인 필요.

## 안내 스크립트로 시험 (--script, --person)
`--script` 는 "지금 누를 곳: 왼쪽 잎면" 을 순서대로 출력한다(왼 가장자리→잎맥→잎면, 오른 가장자리→잎맥→잎면, 각 5초 누르기 + 3초 쉬기, 시작 전 3초 준비). 이 순서가 정답이며 로그 `expected` 열에 기록된다. 끝나면 부위별 프레임 정답률·첫 정답까지 시간·나온 판정값을 출력한다. `--person` 은 로그 `person` 열.
로그 재생 비교: `.venv/bin/python realtime/replay_csv.py outputs/realtime/pi_second.csv`

## 아두이노 연동 (12/2)
- `--serial /dev/ttyACM0` (기본 115200). `--heartbeat 0.5`(기본): 판정이 안 바뀌어도 0.5초마다 현재 판정을 다시 보낸다. 아두이노는 2초 안에 글자가 없으면 전극으로 되돌아가므로, 이게 없으면 한 부위를 2초 넘게 누를 때 전극 소리로 바뀐다. `--heartbeat 0` 이면 바뀔 때만 전송(`sent` 열은 바뀔 때만 1).
- `--arduino-log [경로]`: 아두이노의 `LOG,…`/`CAM,…` 줄을 Pi 시각(`pi_ts_s`, `--log` 의 `ts_s` 와 같은 기준)과 함께 저장. 경로를 생략하면 `--log` 와 같은 폴더의 `<로그이름>_arduino.csv`.
- 아두이노 `LOG,millis,v1,v2,touch1,touch2,cam,sound,rec,play` (0.1초마다), 소리 코드: 1·2 전극, 3 힌트, 21/22/23=LE/LV/LB, 31/32/33=RE/RV/RB.

## 두 잎 따로 판정 · 소리엽서 · 손끝 이동 (12/4, 모두 기본 꺼짐)
- `--dual`: 왼쪽·오른쪽 잎을 각각 따로 판정해 `STATE,<L>,<R>` 로 보낸다 (예 `STATE,LE,X`, UNO v5 dual 프로토콜 `docs/PI-PROTOCOL-v2.md`). 잎마다 손끝을 그 잎 ROI 안에서 따로 찾고 `StreamRule` 도 따로 둔다(규칙·고정값은 단일 모드와 같음). 변화 즉시 + `--heartbeat` 초(기본 0.5)마다 전체 상태를 다시 보낸다. 종료 때 `STATE,X,X`. 로그 CSV 에 `tipL_x,tipL_y,tipR_x,tipR_y,decL,decR` 열이 추가되고 `decision` 은 `LE|X` 형식.
- 소리엽서: `--dual` 이고 `--serial` 이 있으면 UNO 가 보내는 `REC_START` / `POSTCARD_BEGIN` / `EV` / `POSTCARD_END` 블록을 받아, 세션·이벤트 개수가 맞는 완성 블록만 `outputs/postcards/<시각>_<uuid>.json` 으로 저장한다(`--postcards-dir` 로 폴더 변경, `--dual` 없이도 이 옵션만 주면 저장). 중복 블록·끊긴 블록·코드 이상은 저장하지 않는다. 업로드는 `upload_postcard()` 자리만 있다(엽서 사이트 API 나오면 구현).
- `--arduino-log` 는 `LOG`, `CAM`, `LOG2`, `CAM2` 줄을 남긴다.
- `--tip-shift 0.04`: 기준선 v3. 손끝을 손가락 축 따라 (비율 × 잎 길이) px 안쪽으로 옮긴 뒤 지도를 읽는다(분석 기본값 0.04, Pi 지도에서 약 7.7px). 기본 0 = 끔.

## 알려진 한계
- Pi 에서의 처리 시간·Picamera2 경로·시리얼 연결은 아직 실제로 못 돌려 봄.
- 부위 지도는 초안(사람 확인 전), 피부색 범위는 한 장으로 정한 값(최종 촬영 때 여러 손으로 재검증 예정).
