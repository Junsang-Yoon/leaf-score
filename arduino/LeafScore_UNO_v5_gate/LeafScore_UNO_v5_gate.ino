// LeafScore UNO v5_gate (v4_cam + 전극 게이트)
// 회로·웹 담당 코드 기반 + Pi 카메라 판정(LE/LV/LB/RE/RV/RB/X) 수신.
// 우선순위: 최근 CAM_TIMEOUT 안에 Pi 글자를 받았으면 카메라 판정, 아니면 기존 전극 터치(fail-safe).
// v5: USE_ELECTRODE_GATE 를 켜면 '카메라 부위 + 그 잎 전극이 같이 닿음' 일 때만 카메라 소리 (hover 로 소리 나는 문제 차단).
//     꺼 두면 v4_cam 과 동작이 같다. 게이트 전 카메라 판정은 LOG 끝 열(camWant)에 항상 남긴다 (카메라 성능 평가용).
// 힌트·녹음·정지 버튼 동작, MIN_PLAY_TIME 은 원본 그대로.

#include <CapacitiveSensor.h>
#include <SoftwareSerial.h>
#include <DFRobotDFPlayerMini.h>

// 카메라 판정용 파일(MP3 폴더)이 SD 에 없을 때 켠다: 왼쪽=11, 오른쪽=12 로 재생.
// #define USE_LEAF_SOUND_FALLBACK

// ===== 전극 게이트 스위치 =====
// 켜기: 아래 줄 주석 해제. 끄기: 주석 처리 (v4_cam 동작).
#define USE_ELECTRODE_GATE
// 왼쪽 잎(L*) / 오른쪽 잎(R*) 이 어느 전극인지: 0 = leaf1(7,A0), 1 = leaf2(7,A1). 배선 보고 맞출 것 [확인 필요].
const byte GATE_LEFT_ELECTRODE = 0;
const byte GATE_RIGHT_ELECTRODE = 1;
// 전극 값이 음수(센서 타임아웃 = 배선 끊김 등)일 때: 1 = 카메라 판정 그대로 통과(소리 남), 0 = 막음(소리 안 남).
#define GATE_PASS_ON_SENSOR_ERROR 1

// ===== PINS =====
const byte HINT_BTN = 2;
const byte REC_BTN = 3;
const byte STOP_BTN = 4;

const byte RED_LED = 5;
const byte BLUE_LED = 6;

CapacitiveSensor leaf1(7, A0);
CapacitiveSensor leaf2(7, A1);

SoftwareSerial mp3Serial(10, 11);
DFRobotDFPlayerMini player;

// ===== THRESHOLDS =====
const long ON1 = 1500;
const long OFF1 = 1200;

const long ON2 = 1100;
const long OFF2 = 800;

const int VOLUME = 25;

const unsigned long TOUCH_DELAY = 60;
const unsigned long MIN_PLAY_TIME = 350;
const unsigned long CAM_TIMEOUT = 2000;   // 이 시간 안에 Pi 글자가 있으면 카메라 우선
const unsigned long LOG_INTERVAL = 100;   // LOG 줄 간격(ms)

// ===== AUDIO FILES =====
const int HINT_SOUND = 1;
const int LEAF1_SOUND = 11;   // 전극 1
const int LEAF2_SOUND = 12;   // 전극 2

// ===== SOUND CODES =====
// 0 = Silence, 1 = Leaf1(전극), 2 = Leaf2(전극), 3 = Hint
// 카메라: 코드 = MP3 폴더 파일 번호
const byte S_LE = 21, S_LV = 22, S_LB = 23;
const byte S_RE = 31, S_RV = 32, S_RB = 33;

// ===== STATES =====
bool playerReady = false;
bool audioPlaying = false;
bool waitRelease = false;

byte currentSound = 0;
unsigned long soundStarted = 0;

bool touch[2] = {false, false};
bool candidate[2] = {false, false};

unsigned long touchChanged[2] = {0, 0};

// ===== CAMERA (Pi) =====
char camLabel[3] = "X";          // 마지막으로 받은 글자 ("X","LE",...)
byte camSound = 0;               // 마지막 글자에 해당하는 소리 코드 (X = 0)
bool camEver = false;
unsigned long camLastMs = 0;
char rxBuf[6];
byte rxLen = 0;

// ===== BUTTONS =====
const byte buttonPins[3] = {
  HINT_BTN, REC_BTN, STOP_BTN
};

bool buttonLast[3] = {HIGH, HIGH, HIGH};
bool buttonStable[3] = {HIGH, HIGH, HIGH};

unsigned long buttonChanged[3] = {0, 0, 0};
unsigned long buttonStarted[3] = {0, 0, 0};

// ===== SOUND POSTCARD =====
const byte MAX_EVENTS = 80;
const unsigned long MAX_RECORD_TIME = 120000;

struct SoundEvent {
  unsigned long time;
  byte sound;
};

SoundEvent events[MAX_EVENTS];

byte eventCount = 0;
byte replayIndex = 0;

bool recording = false;
bool replaying = false;

unsigned long recordStart = 0;
unsigned long recordDuration = 0;
unsigned long replayStart = 0;

// ===== ELECTRODE GATE =====
// 카메라 소리 코드가 가리키는 잎의 전극이 닿아 있으면 true. 소리 0(X)은 항상 통과.
bool gatePass(byte camCode, long v1, long v2) {
#ifdef USE_ELECTRODE_GATE
  if (camCode == 0) return true;
  byte e = (camCode >= S_RE) ? GATE_RIGHT_ELECTRODE : GATE_LEFT_ELECTRODE;
  long v = (e == 0) ? v1 : v2;
  if (v < 0) return GATE_PASS_ON_SENSOR_ERROR;
  return touch[e];
#else
  return true;
#endif
}

// ===== CAMERA INPUT =====
bool camFresh() {
  return camEver && (millis() - camLastMs < CAM_TIMEOUT);
}

// 글자 -> 소리 코드. 알 수 없으면 255.
byte labelToSound(const char *s) {
  if (strcmp(s, "X") == 0)  return 0;
  if (strcmp(s, "LE") == 0) return S_LE;
  if (strcmp(s, "LV") == 0) return S_LV;
  if (strcmp(s, "LB") == 0) return S_LB;
  if (strcmp(s, "RE") == 0) return S_RE;
  if (strcmp(s, "RV") == 0) return S_RV;
  if (strcmp(s, "RB") == 0) return S_RB;
  return 255;
}

void readCamera() {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      rxBuf[rxLen] = 0;
      byte snd = labelToSound(rxBuf);
      if (rxLen > 0 && snd != 255) {
        strcpy(camLabel, rxBuf);
        camSound = snd;
        camEver = true;
        camLastMs = millis();
        Serial.print(F("CAM,"));
        Serial.print(millis());
        Serial.print(',');
        Serial.println(camLabel);
      }
      rxLen = 0;
    }
    else if (rxLen < sizeof(rxBuf) - 1) {
      rxBuf[rxLen++] = c;
    }
    else {
      rxLen = 0;   // 너무 긴 줄은 버림
    }
  }
}

// ===== BUTTON DETECTION =====
byte readButton(byte i) {
  bool reading = digitalRead(buttonPins[i]);
  unsigned long now = millis();

  if (reading != buttonLast[i]) {
    buttonLast[i] = reading;
    buttonChanged[i] = now;
  }

  if (now - buttonChanged[i] >= 30) {
    if (reading != buttonStable[i]) {
      buttonStable[i] = reading;

      if (reading == LOW) {
        buttonStarted[i] = now;

        if (i != 0) return 1;
      }

      else if (i == 0) {
        if (now - buttonStarted[i] >= 1000) {
          return 2;
        }
        return 1;
      }
    }
  }

  return 0;
}

// ===== STABLE TOUCH DETECTION =====
void updateTouch(byte i, long value,
                 long onValue, long offValue) {

  bool nextState;

  if (value < 0) {
    nextState = false;
  }

  else if (touch[i]) {
    nextState = value > offValue;
  }

  else {
    nextState = value >= onValue;
  }

  if (nextState != candidate[i]) {
    candidate[i] = nextState;
    touchChanged[i] = millis();
  }

  if (millis() - touchChanged[i] >= TOUCH_DELAY) {
    touch[i] = candidate[i];
  }
}

// ===== SAVE SOUND EVENT =====
void saveEvent(byte sound) {
  if (!recording) return;
  if (eventCount >= MAX_EVENTS) return;

  events[eventCount].time = millis() - recordStart;
  events[eventCount].sound = sound;

  eventCount++;
}

// ===== SOUND CONTROL =====
// 0 = Silence, 1 = Leaf1, 2 = Leaf2, 3 = Hint, 21..33 = 카메라 부위

int cameraFile(byte sound) {
#ifdef USE_LEAF_SOUND_FALLBACK
  return (sound >= 31) ? LEAF2_SOUND : LEAF1_SOUND;
#else
  return sound;   // 코드 = 파일 번호
#endif
}

void setSound(byte sound) {
  if (sound == currentSound) return;

  if (!playerReady) return;

  if (recording && sound != 3) {
    saveEvent(sound);
  }

  switch (sound) {
    case 0:
      player.stop();
      Serial.println(F("AUDIO STOP"));
      break;

    case 1:
      player.playMp3Folder(LEAF1_SOUND);
      Serial.println(F("PLAY LEAF1"));
      break;

    case 2:
      player.playMp3Folder(LEAF2_SOUND);
      Serial.println(F("PLAY LEAF2"));
      break;

    case 3:
      player.playMp3Folder(HINT_SOUND);
      Serial.println(F("PLAY HINT"));
      break;

    default:
      player.playMp3Folder(cameraFile(sound));
      Serial.print(F("PLAY CAM "));
      Serial.println(sound);
      break;
  }

  currentSound = sound;
  audioPlaying = sound != 0;
  soundStarted = millis();
}

// ===== RECORD START =====
void startRecording() {
  replaying = false;
  setSound(0);

  eventCount = 0;
  recordDuration = 0;
  recordStart = millis();

  recording = true;
  waitRelease = false;

  Serial.println(F("RECORD START"));
}

// ===== RECORD FINISH =====
void finishRecording() {
  if (!recording) return;

  recordDuration = millis() - recordStart;
  recording = false;

  setSound(0);
  waitRelease = true;

  Serial.println(F("RECORD SAVED"));
  Serial.print(F("Events: "));
  Serial.println(eventCount);
}

// ===== POSTCARD PLAY =====
void startReplay() {
  if (recording || !playerReady) return;

  if (eventCount == 0) {
    Serial.println(F("NO RECORDING"));
    return;
  }

  setSound(0);

  replayIndex = 0;
  replayStart = millis();
  replaying = true;

  Serial.println(F("POSTCARD PLAY"));
}

// ===== POSTCARD UPDATE =====
void updateReplay() {
  unsigned long elapsed = millis() - replayStart;

  if (elapsed >= recordDuration) {
    setSound(0);
    replaying = false;
    waitRelease = true;

    Serial.println(F("POSTCARD FINISHED"));
    return;
  }

  byte nextSound = currentSound;

  while (replayIndex < eventCount &&
         elapsed >= events[replayIndex].time) {

    nextSound = events[replayIndex].sound;
    replayIndex++;
  }

  setSound(nextSound);
}

// ===== STOP =====
void stopAll() {
  if (recording) {
    finishRecording();
  }

  replaying = false;
  setSound(0);

  waitRelease = true;

  Serial.println(F("STOP ALL"));
}

// ===== PLAYER STATUS =====
void updatePlayer() {
  if (!playerReady) return;

  if (player.available()) {
    byte type = player.readType();
    int value = player.read();

    if (type == DFPlayerPlayFinished) {
      audioPlaying = false;

      if (currentSound == 3) {
        currentSound = 0;
      }
    }

    else if (type == DFPlayerError) {
      Serial.print(F("DFPlayer ERROR: "));
      Serial.println(value);
    }
  }
}

// ===== SETUP =====
void setup() {
  Serial.begin(115200);

  pinMode(HINT_BTN, INPUT_PULLUP);
  pinMode(REC_BTN, INPUT_PULLUP);
  pinMode(STOP_BTN, INPUT_PULLUP);

  pinMode(RED_LED, OUTPUT);
  pinMode(BLUE_LED, OUTPUT);

  digitalWrite(RED_LED, LOW);
  digitalWrite(BLUE_LED, LOW);

  leaf1.set_CS_Timeout_Millis(100);
  leaf2.set_CS_Timeout_Millis(100);

  mp3Serial.begin(9600);

  playerReady = player.begin(mp3Serial);

  if (playerReady) {
    player.setTimeOut(250);
    player.volume(VOLUME);

    Serial.println(F("DFPlayer READY"));
  }

  else {
    Serial.println(F("DFPlayer CONNECTION ERROR"));
  }

  delay(1000);

  Serial.println(F("LEAFSCORE READY"));
}

// ===== MAIN LOOP =====
void loop() {

  updatePlayer();
  readCamera();

  // Read sensors
  long v1 = leaf1.capacitiveSensorRaw(30);
  long v2 = leaf2.capacitiveSensorRaw(30);

  updateTouch(0, v1, ON1, OFF1);
  updateTouch(1, v2, ON2, OFF2);

  readCamera();   // 센서 읽는 동안 쌓인 글자 처리
  bool cam = camFresh();
  byte camWant = cam ? camSound : 0;            // 게이트 전 카메라 판정 (로그용)
  bool gateOk = cam ? gatePass(camSound, v1, v2) : true;

  // Read buttons
  byte hint = readButton(0);
  byte rec = readButton(1);
  byte stop = readButton(2);

  // STOP BUTTON
  if (stop) {
    stopAll();
  }

  // RECORD BUTTON
  else if (rec) {
    if (recording) {
      finishRecording();
    }
    else {
      startRecording();
    }
  }

  // HINT / PLAY BUTTON
  else if (hint && !recording && !replaying) {

    if (hint == 1) {
      setSound(3);
    }

    else if (hint == 2) {
      startReplay();
    }
  }

  // POSTCARD PLAYBACK
  if (replaying) {
    updateReplay();
  }

  // WAIT FOR RELEASE
  else if (waitRelease) {

    // 카메라 판정이 살아 있으면 X(손 뗌), 아니면 전극이 모두 떨어졌을 때
    bool released = cam ? (camSound == 0)
                        : (v1 >= 0 && v2 >= 0 && !touch[0] && !touch[1]);

    if (released && digitalRead(STOP_BTN) == HIGH) {
      waitRelease = false;
    }
  }

  // LIVE TOUCH PLAYBACK
  else if (currentSound != 3 &&
           digitalRead(STOP_BTN) == HIGH) {

    byte wantedSound = 0;

    if (cam) {
      wantedSound = gateOk ? camSound : 0;   // 카메라 우선 (게이트 켜면 전극도 닿아야 소리)
    }
    else if (touch[0]) {
      wantedSound = 1;                 // fail-safe: 전극
    }
    else if (touch[1]) {
      wantedSound = 2;
    }

    // Prevent immediate audio cutoff
    if (wantedSound != currentSound) {

      if (currentSound == 0 ||
          millis() - soundStarted >= MIN_PLAY_TIME) {

        setSound(wantedSound);
      }
    }
  }

  // RECORDING LIMIT
  if (recording &&
      (eventCount >= MAX_EVENTS ||
       millis() - recordStart >= MAX_RECORD_TIME)) {

    finishRecording();
  }

  // LED STATES
  digitalWrite(RED_LED, recording);
  digitalWrite(BLUE_LED, audioPlaying);

  // LOG: LOG,millis,v1,v2,touch1,touch2,cam,sound,rec,play,gate,camWant,gatePass
  //   gate = 게이트 컴파일 여부(1/0), camWant = 게이트 전 카메라 소리 코드(카메라 혼자였으면 낼 소리, 0 = X 또는 카메라 꺼짐),
  //   gatePass = 지금 카메라 판정이 게이트를 통과하는지(1/0). sound 는 실제로 나는 소리.
  //   앞 10열은 v4 와 같음 → 기존 파서 그대로 동작.
  static unsigned long lastPrint = 0;

  if (millis() - lastPrint >= LOG_INTERVAL) {
    lastPrint = millis();

    Serial.print(F("LOG,"));
    Serial.print(millis());
    Serial.print(',');
    Serial.print(v1);
    Serial.print(',');
    Serial.print(v2);
    Serial.print(',');
    Serial.print(v1 < 0 ? -1 : (int)touch[0]);
    Serial.print(',');
    Serial.print(v2 < 0 ? -1 : (int)touch[1]);
    Serial.print(',');
    Serial.print(cam ? camLabel : "-");   // 카메라 글자 (오래되면 "-")
    Serial.print(',');
    Serial.print(currentSound);
    Serial.print(',');
    Serial.print((int)recording);
    Serial.print(',');
    Serial.print((int)replaying);
    Serial.print(',');
#ifdef USE_ELECTRODE_GATE
    Serial.print(1);
#else
    Serial.print(0);
#endif
    Serial.print(',');
    Serial.print(camWant);
    Serial.print(',');
    Serial.println((int)gateOk);
  }

  // 게이트가 카메라 판정을 막기 시작/끝낸 순간 (0.1초 LOG 사이 변화도 놓치지 않게)
  static bool lastGateOk = true;
  if (gateOk != lastGateOk) {
    lastGateOk = gateOk;
    Serial.print(F("GATE,"));
    Serial.print(millis());
    Serial.print(',');
    Serial.print(camLabel);
    Serial.print(',');
    Serial.println(gateOk ? F("pass") : F("block"));
  }

  delay(10);
}
