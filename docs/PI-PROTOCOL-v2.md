# Pi ↔ LeafScore UNO v5 Dual protocol

115200 baud, ASCII, newline terminated. CRLF also accepted.
이 문서는 제공한 UNO v5 코드와 일치합니다. Pi 코드/HTTP API 구현은 포함하지 않습니다.

## Pi → UNO: 카메라 상태

`STATE,<left>,<right>\n`

- left: X / LE / LV / LB
- right: X / RE / RV / RB
- E 가장자리, V 잎맥, B 잎 면, X 미접촉.
- 두 상태를 항상 한 줄로 보냅니다. 이것은 전체 상태 스냅샷입니다.
- 상태 변화 즉시 + 0.5초 하트비트. 같은 상태는 재생을 재시작하지 않습니다.
- 양쪽 모두 미접촉은 `STATE,X,X`.
- 각 잎에서 손이 사라지면 그 잎을 X로 갱신합니다.
- 유효한 상태가 2초 넘게 없으면 양쪽 모두 전극 판정으로 전환합니다.
- 잘못된 값/좌우 바뀐 값/항목 추가/31자를 넘는 줄은 폐기하며 freshness를 갱신하지 않습니다.
- 기존 LE/LV/LB/RE/RV/RB/X도 허용. 매 줄은 단일 접촉 전체 상태이며
  LE 다음 RV를 보낸다고 두 소리가 쌓이지 않습니다. 이전 왼쪽은 해제됩니다.

## UNO → Pi: 체험

녹음 시작: `REC_START,2,<session>,<arduino_millis>`
녹음 종료 시 아래 블록을 자동 전송합니다.

```text
POSTCARD_BEGIN,2,1,2500,4
EV,0,0,0
EV,40,21,32
EV,1500,0,32
EV,2500,0,0
POSTCARD_END,1,4
```

BEGIN: 프로토콜 버전, session, 전체 duration_ms, 이벤트 개수.
EV: 체험 시작부터 상대 시간 ms, 왼쪽 소리 코드, 오른쪽 소리 코드.
END: session, 이벤트 개수. 개수와 세션이 일치하는 완성 블록만 저장/업로드합니다.
같은 시각의 이벤트는 수신 순서를 유지하고, 마지막 상태를 다음 시각까지 유지합니다.
양쪽이 0이 아닌 구간은 두 소리를 합쳐 재생합니다. duration_ms에 반드시 모두 종료합니다.
session은 UNO 부팅 후 카운터이므로 영구 고유 ID가 아닙니다.
Pi는 연결/부팅 세션과 묶어 재전송을 중복 제거하고, 별도 UUID를 체험 ID로 발급해야 합니다.

녹음/재생 중이 아닐 때 `GET_POSTCARD\n`을 보내면 마지막 블록을 다시 받을 수 있습니다.
저장된 이벤트가 없으면 NO RECORDING, 작업 중이면 POSTCARD_BUSY.
UNO는 마지막 체험 한 개만 RAM에 보관합니다. 새 녹음/전원 차단 전에 Pi가 반드시 저장해야 합니다.
자동 HTTP 업로드, UUID, test/live 구분, 재시도는 Pi/사이트에서 구현할 항목입니다.
안내 힌트는 EV에 포함되지 않습니다. 데이터 역할은 instrument이며 test/live와 별개입니다.

## 소리 코드

| code | side | region | /mp3 file | pitch |
|---|---|---|---|---|
| 0 | 각 side | 없음 | stop | - |
| 1 | L | unknown, 전극 대체 | 0101 | C5 |
| 2 | R | unknown, 전극 대체 | 0104 | D5 |
| 21 | L | edge | 0101 | C5 |
| 22 | L | vein | 0102 | A5 |
| 23 | L | surface | 0103 | G5 |
| 31 | R | edge | 0104 | D5 |
| 32 | R | vein | 0105 | E5 |
| 33 | R | surface | 0106 | B5 |

코드 1/2를 가장자리 판정으로 변환하지 마세요. 소리 파일만 같고 부위는 모릅니다.
부위 변경 시 해당 side 파일을 처음부터 재생합니다. 다른 side는 유지합니다.
반복되는 같은 상태는 새 노트가 아닙니다. 0은 반드시 보존해야 합니다.
웹/MP4도 sustain-v2 음원을 사용해야 실제 체험의 지속음과 맞습니다.

## 진단 (엽서는 위 블록 사용)

- CAM,millis,primary_label : 기존 3필드 유지, 양쪽 동시는 왼쪽 우선 축약.
- CAM2,millis,left_label,right_label : 새 양쪽 상태.
- LOG,millis,v1,v2,touch1,touch2,cam,sound,rec,play : 기존 11필드 유지.
  sound는 힌트면3, 아니면 왼쪽 우선. play는 녹음 재생 모드 여부(실제 출력 여부 아님).
- LOG2,millis,left_code,right_code,hint,recording,replaying,cam_fresh,cam_dual
- 기타 READY/ERROR/STOP 등의 텍스트는 별도 진단 메시지로 취급.

기존 Pi의 LOG/CAM만 받는 필터에 POSTCARD_BEGIN/EV/POSTCARD_END/REC_START 등을 추가해야 합니다.
단일 USB 시리얼 reader를 유지하고 업로드 처리는 큐/별도 작업에서 수행해 카메라 판정을 막지 마세요.
기록은 명령된 재생 상태이며 DFPlayer의 물리 출력이나 디코딩 지연을 측정한 값이 아닙니다.
