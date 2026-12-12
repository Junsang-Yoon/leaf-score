# 실시간 루프 로그 열 정의 (`realtime/leafscore_rt.py --log <csv>`)

프레임마다 한 줄. 열은 모드에 따라 이어 붙는다 (기본 모드의 앞 11열은 항상 같다). 시간은 프로그램 시작(`t0`) 기준 초.

## 1. 기본 열 (항상, `--tip bg` 기본 모드)
| 열 | 뜻 |
|---|---|
| `ts_s` | 이 프레임 처리 시작 시각 (초). mp4 입력이어도 실제 처리 시각 |
| `frame` | 프레임 번호 (0부터) |
| `hand_found` | 이 프레임에서 손끝을 찾았나 (1/0). `--tip yolo` 에서는 확신도 미달(gated)·박스 없음이면 0 |
| `tip_x`, `tip_y` | 손끝 좌표 (px, 1280×720). 못 찾으면 빈 칸. `--tip-shift` 가 있으면 이동 후 점 |
| `region` | 이 프레임의 위치 라벨 (예 `LE`, 겹침 θ 미만이면 `-`), 속도 무관 |
| `decision` | 규칙을 거친 **현재 판정** = 실제로 보낸 값 (단일 `LE`/`X`, `--dual` 이면 `LE\|X`). `--tip yolo` 에서는 확신도 게이트 적용 후 값 |
| `sent` | 이 프레임에서 판정이 **바뀌어** 시리얼로 보냈나 (1/0). 하트비트 재전송은 안 셈 |
| `proc_ms` | 이 프레임 처리 시간 (ms, 배경차분+(YOLO)+규칙+로그 직전까지) |
| `person`, `expected` | `--person` 이름, `--script` 안내의 정답 (없으면 빈 칸) |

## 2. `--dual` 일 때 추가 (위 열 뒤)
`tipL_x, tipL_y, tipR_x, tipR_y` (잎별 손끝), `decL, decR` (잎별 판정; `decision` = `decL|decR`).

## 3. `--tip yolo` 일 때 추가 — 그림자 기준선 (shadow baseline) 열 (위 열 뒤)
같은 프레임에서 YOLO 판정과 **기준선(배경차분 + d-이동 v3, `--baseline-shift` 기본 0.04)** 판정을 함께 계산해 나란히 남긴다. 기준선은 소리에 쓰이지 않고 기록용이다. 판정 규칙·고정값은 둘 다 같다 (속도 억제, 진입 대기, 유지 규칙 포함), 손끝만 다르다.

| 열 | 뜻 |
|---|---|
| `tip_src` | 이 프레임의 손끝 출처. 단일: `yolo`(YOLO 박스 중심) / `bg_fallback`(박스 없어 배경차분, `--yolo-fallback bg` 일 때) / `gated`(확신도 미달) / `none`(손 없음 또는 박스 없음). `--dual` 이면 `L=yolo,R=none` 형식 |
| `model_part` | **게이트 적용 전** 모델(YOLO) 쪽 규칙 판정 (`LE`, `X`, dual 은 `LE\|X`) |
| `model_conf` | 손이 있는 잎에서 YOLO 가 낸 가장 높은 박스 신뢰도 (박스 없으면 빈 칸, dual 은 `L=0.81,R=`) |
| `baseline_part` | 같은 프레임의 그림자 기준선(v3) 판정 (같은 형식) |
| `sent_label` | 실제로 보낸 내용: 단일 `LE`/`X`, dual `STATE,LE,X` (게이트 적용 후) |
| `gated` | 확신도(`--min-conf`) 미달로 이 프레임을 X(무음)로 처리했나 (1/0). `--gate-mode immediate`(기본)면 `sent_label` 이 X 로 덮이고, `rule` 이면 그 잎을 손 없음으로만 보고 해제 규칙(5프레임)에 맡김 |
| `serial_ok` | 이 프레임에서 시리얼 쓰기를 했으면 성공 1 / 실패 0, 안 썼거나 `--serial` 이 없으면 빈 칸 (쓰기 실패는 프로그램을 멈추지 않고 처음 한 번만 알림) |

- 확신도 기준 `--min-conf`: 기본값은 가중치 옆 `min_conf.txt` (= `pipeline1204/choose_conf.py` 가 **학습 검증 데이터(p04 val)** 로만 정한 값, NCNN 폴더로 옮길 때는 같은 위치에 이 파일도 복사). 없으면 0.25 로 대체하고 시작할 때 경고를 출력.
- `decision` 열은 `sent_label` 의 판정 부분과 같다. 모델 단독 판정과 보낸 판정의 차이는 `model_part` 대 `decision`(또는 `sent_label`), 모델과 기준선의 차이는 `model_part` 대 `baseline_part` 로 본다.
- 종료 때 요약에 `[tip yolo] 프레임 n개 중 YOLO 실행 k회, 박스 없음, 확신도 미달(gated)` 횟수가 나온다.

## 4. 전력·온도 로그 (`--power-log <csv> [--power-every 60]`, 별도 파일)
60초(`--power-every`)마다 `vcgencmd pmic_read_adc`, `vcgencmd measure_temp` 를 읽는다 (별도 스레드, 판정 루프를 막지 않음). 60분 시험은 `--run-minutes 60` 로 자동 종료.
| 열 | 뜻 |
|---|---|
| `ts_s` | 프로그램 시작 후 초 (첫 표본은 모델 로딩 뒤라 0 이 아닐 수 있음) |
| `epoch_s` | Unix 시각 (`arduino_*.csv`, `clips_index.csv` 의 `pi_epoch_s` 와 같은 기준) |
| `temp_c` | `measure_temp` 의 SoC 온도 °C |
| `ext5v_v` | `EXT5V_V` 전압 (V) |
| `pmic_rail_power_w_est` | 같은 이름의 `X_A`(전류)×`X_V`(전압) 쌍의 합 — **추정**, 보드 레일 합이지 벽 전원 전체 전력이 아님 |
| `pmic_json` | `pmic_read_adc` 의 모든 값 (이름: 값) |
- `vcgencmd` 가 없는 환경(맥북)에서는 빈 값으로 기록하고 한 번 알린다.
- 종료 때 온도 최소/평균/최대와 레일 합 전력 평균/최대(추정)를 출력한다.

## 5. 다른 로그
- `--arduino-log`: `pi_ts_s,line` — 아두이노의 `LOG`/`CAM`/`LOG2`/`CAM2` 줄을 Pi 시각과 함께 저장.
- `--postcards-dir`: 소리엽서 JSON (`docs/PI-PROTOCOL-v2.md`).
