/* LeafScore UNO v5_dual — 2026-12-04
 * Left DFPlayer: Arduino RX D10 <- TX, TX D11 -> 1k -> RX.
 * Right DFPlayer: Arduino RX D8 <- TX, TX D9 -> 1k -> RX.
 * Existing buttons, LEDs and electrode wiring are unchanged.
 * Sound pack: LeafScore sustain-v2, MP3 folder 0101..0106 (125 s).
 * Pi input: STATE,LE,RV\n (whole-state snapshot), or old LE/LV/.../X.
 * Requires CapacitiveSensor and DFRobotDFPlayerMini libraries.
 * No String/dynamic allocation. USB Serial reserved for Pi (115200).
 */
#include <Arduino.h>
#include <CapacitiveSensor.h>
#include <SoftwareSerial.h>
#include <DFRobotDFPlayerMini.h>
#include <string.h>

const byte HINT_BTN=2, REC_BTN=3, STOP_BTN=4;
const byte RED_LED=5, BLUE_LED=6;
CapacitiveSensor leaf1(7,A0), leaf2(7,A1);
SoftwareSerial mp3Serial1(10,11), mp3Serial2(8,9);
DFRobotDFPlayerMini player1, player2;
const long ON1=1500, OFF1=1200, ON2=1100, OFF2=800;
const byte VOLUME=25; // Original volume (0..30); lower for first bench test.
const uint32_t TOUCH_DELAY=60, MIN_PLAY_TIME=350, CAM_TIMEOUT=2000;
const uint32_t LOG_INTERVAL=100, MAX_RECORD_TIME=120000UL;
const uint32_t INSTRUMENT_LENGTH=125000UL, HINT_SAFETY_TIMEOUT=180000UL;
const uint16_t HINT_SOUND=1; // Keep existing /mp3/0001.mp3 on LEFT SD.
const byte MAX_EVENTS=80;
const byte S_LE=21,S_LV=22,S_LB=23,S_RE=31,S_RV=32,S_RB=33;

bool playerReady[2]={false,false};
byte currentSound[2]={0,0}; // 0 off; 1/2 electrode unknown region; 21..33 camera.
uint32_t soundStarted[2]={0,0};
bool hintPlaying=false, waitRelease=false;
uint32_t hintStarted=0;
bool touch[2]={false,false}, candidate[2]={false,false};
uint32_t touchChanged[2]={0,0};
const byte buttonPins[3]={HINT_BTN,REC_BTN,STOP_BTN};
bool buttonLast[3]={HIGH,HIGH,HIGH},buttonStable[3]={HIGH,HIGH,HIGH};
uint32_t buttonChanged[3]={0,0,0},buttonStarted[3]={0,0,0};
byte camSound[2]={0,0};
char camLabel[2][3]={"X","X"};
bool camEver=false, camDual=false;
uint32_t camLastMs=0;
char rxBuf[32];
byte rxLen=0;
bool rxOverflow=false;
struct SoundEvent { uint32_t time; byte left; byte right; };
SoundEvent events[MAX_EVENTS];
byte eventCount=0,replayIndex=0;
bool recording=false,replaying=false;
uint32_t recordStart=0,recordDuration=0,replayStart=0,sessionNumber=0;

// Explicit declarations also allow building this source in host simulation tests.
bool camFresh();
byte labelToSound(const char *s);
void readCamera();
void handleLine(char *line);
void finishRecording();
void exportPostcard();
void setPair(byte left,byte right,bool save=true,bool force=false);
void stopAudio();
void saveState();

DFRobotDFPlayerMini &audio(byte side) { return side==0 ? player1 : player2; }
uint16_t soundFile(byte code) {
  switch(code) {
    case 1: case S_LE: return 101;
    case S_LV: return 102;
    case S_LB: return 103;
    case 2: case S_RE: return 104;
    case S_RV: return 105;
    case S_RB: return 106;
    default: return 0;
  }
}
bool validSide(byte side,byte code) {
  return code==0 || (side==0 ? (code==1 || (code>=21 && code<=23))
                                   : (code==2 || (code>=31 && code<=33)));
}
bool camFresh() { return camEver && (uint32_t)(millis()-camLastMs)<CAM_TIMEOUT; }
byte labelToSound(const char *s) {
  if (!strcmp(s,"X")) return 0;
  if (!strcmp(s,"LE")) return S_LE;
  if (!strcmp(s,"LV")) return S_LV;
  if (!strcmp(s,"LB")) return S_LB;
  if (!strcmp(s,"RE")) return S_RE;
  if (!strcmp(s,"RV")) return S_RV;
  if (!strcmp(s,"RB")) return S_RB;
  return 255;
}
void handleLine(char *line) {
  if (!strcmp(line,"GET_POSTCARD")) {
    if (!recording && !replaying) exportPostcard();
    else Serial.println(F("POSTCARD_BUSY"));
    return;
  }
  byte l=0,r=0;
  bool dual=false;
  const char *ls="X",*rs="X";
  if (!strncmp(line,"STATE,",6)) {
    char *a=line+6,*sep=strchr(a,',');
    if (!sep || strchr(sep+1,',')) return;
    *sep=0; char *b=sep+1;
    l=labelToSound(a); r=labelToSound(b);
    if (l==255 || r==255 || !validSide(0,l) || !validSide(1,r)) return;
    ls=a; rs=b; dual=true;
  } else {
    byte s=labelToSound(line);
    if (s==255) return;
    // Legacy input is a complete single-contact snapshot, never an additive event.
    if (s>=31) { r=s; rs=line; }
    else if (s) { l=s; ls=line; }
  }
  strcpy(camLabel[0],ls); strcpy(camLabel[1],rs);
  camSound[0]=l; camSound[1]=r;
  camDual=dual; camEver=true; camLastMs=millis();
  // Retain CAM's original three columns for the existing Pi logger.
  Serial.print(F("CAM,")); Serial.print(millis()); Serial.print(',');
  Serial.println(l ? camLabel[0] : camLabel[1]);
  Serial.print(F("CAM2,")); Serial.print(millis()); Serial.print(',');
  Serial.print(camLabel[0]); Serial.print(','); Serial.println(camLabel[1]);
}
void readCamera() {
  while (Serial.available()>0) {
    char c=(char)Serial.read();
    if (c=='\r') continue;
    if (c=='\n') {
      if (!rxOverflow && rxLen) { rxBuf[rxLen]=0; handleLine(rxBuf); }
      rxLen=0; rxOverflow=false;
    } else if (!rxOverflow) {
      if (rxLen<sizeof(rxBuf)-1) rxBuf[rxLen++]=c;
      else rxOverflow=true; // Discard the ENTIRE overlong line until newline.
    }
  }
}
byte readButton(byte i) {
  bool reading=digitalRead(buttonPins[i]);
  uint32_t now=millis();
  if (reading!=buttonLast[i]) { buttonLast[i]=reading; buttonChanged[i]=now; }
  if ((uint32_t)(now-buttonChanged[i])>=30 && reading!=buttonStable[i]) {
    buttonStable[i]=reading;
    if (reading==LOW) { buttonStarted[i]=now; if (i!=0) return 1; }
    else if (i==0) return (uint32_t)(now-buttonStarted[i])>=1000 ? 2 : 1;
  }
  return 0;
}
void updateTouch(byte i,long value,long onValue,long offValue) {
  bool next=value<0 ? false : (touch[i] ? value>offValue : value>=onValue);
  if (next!=candidate[i]) { candidate[i]=next; touchChanged[i]=millis(); }
  if ((uint32_t)(millis()-touchChanged[i])>=TOUCH_DELAY) touch[i]=candidate[i];
}
void saveState() {
  if (!recording || eventCount>=MAX_EVENTS) return;
  if (eventCount && events[eventCount-1].left==currentSound[0]
                 && events[eventCount-1].right==currentSound[1]) return;
  uint32_t elapsed=(uint32_t)(millis()-recordStart);
  events[eventCount].time=elapsed>MAX_RECORD_TIME ? MAX_RECORD_TIME : elapsed;
  events[eventCount].left=currentSound[0];
  events[eventCount].right=currentSound[1];
  ++eventCount;
}
void setPair(byte left,byte right,bool save,bool force) {
  byte wanted[2]={left,right};
  bool changed=false;
  for (byte i=0;i<2;++i) {
    if (!validSide(i,wanted[i])) wanted[i]=0;
    if (!playerReady[i]) wanted[i]=0;
    if (!force && wanted[i]==currentSound[i]) continue;
    if (playerReady[i]) {
      if (wanted[i]) audio(i).playMp3Folder(soundFile(wanted[i]));
      else audio(i).stop();
    }
    changed=changed || wanted[i]!=currentSound[i];
    currentSound[i]=wanted[i]; soundStarted[i]=millis();
  }
  // One paired state per logical change; serial start commands have a small skew.
  if (save && changed) saveState();
}
void stopAudio() {
  hintPlaying=false;
  setPair(0,0,false,true); // Also stop hints, which aren't in currentSound[].
}
void startHint() {
  if (recording || replaying || !playerReady[0]) return;
  stopAudio();
  player1.playMp3Folder(HINT_SOUND);
  hintPlaying=true; hintStarted=millis();
  Serial.println(F("PLAY HINT"));
}
void startRecording() {
  replaying=false; stopAudio();
  eventCount=0; recordDuration=0; ++sessionNumber;
  recordStart=millis(); recording=true; waitRelease=false;
  // Initial silence anchors the session. Instrument start is added by live update.
  saveState();
  Serial.println(F("RECORD START"));
  Serial.print(F("REC_START,2,")); Serial.print(sessionNumber);
  Serial.print(','); Serial.println(recordStart);
}
void exportPostcard() {
  if (!eventCount) { Serial.println(F("NO RECORDING")); return; }
  Serial.print(F("POSTCARD_BEGIN,2,")); Serial.print(sessionNumber);
  Serial.print(','); Serial.print(recordDuration); Serial.print(','); Serial.println(eventCount);
  for (byte i=0;i<eventCount;++i) {
    Serial.print(F("EV,")); Serial.print(events[i].time);
    Serial.print(','); Serial.print(events[i].left);
    Serial.print(','); Serial.println(events[i].right);
  }
  Serial.print(F("POSTCARD_END,")); Serial.print(sessionNumber);
  Serial.print(','); Serial.println(eventCount);
}
void finishRecording() {
  if (!recording) return;
  // Reserve the final slot for an explicit all-off state, at the session endpoint.
  recordDuration=(uint32_t)(millis()-recordStart);
  if (recordDuration>MAX_RECORD_TIME) recordDuration=MAX_RECORD_TIME;
  if (eventCount<MAX_EVENTS && (currentSound[0] || currentSound[1])) {
    events[eventCount].time=recordDuration;
    events[eventCount].left=0; events[eventCount].right=0; ++eventCount;
  }
  recording=false; stopAudio(); waitRelease=true;
  Serial.println(F("RECORD SAVED"));
  Serial.print(F("Events: ")); Serial.println(eventCount);
  exportPostcard();
}
void startReplay() {
  if (recording || (!playerReady[0] && !playerReady[1])) return;
  if (!eventCount) { Serial.println(F("NO RECORDING")); return; }
  stopAudio(); replayIndex=0; replayStart=millis(); replaying=true; waitRelease=false;
  Serial.println(F("POSTCARD PLAY"));
}
void updateReplay() {
  uint32_t elapsed=(uint32_t)(millis()-replayStart);
  if (elapsed>=recordDuration) {
    stopAudio(); replaying=false; waitRelease=true;
    Serial.println(F("POSTCARD FINISHED")); return;
  }
  byte l=currentSound[0],r=currentSound[1];
  while (replayIndex<eventCount && elapsed>=events[replayIndex].time) {
    l=events[replayIndex].left; r=events[replayIndex].right; ++replayIndex;
  }
  setPair(l,r,false);
}
void stopAll() {
  if (recording) finishRecording();
  else stopAudio();
  replaying=false; waitRelease=true;
  Serial.println(F("STOP ALL"));
}
void serviceAudio() {
  // Keep the sole SoftwareSerial receiver on LEFT during runtime.
  // Both ports can transmit. ACK is disabled after sequential verified startup.
  // This preserves hint completion feedback without losing it through listen() switching.
  if (playerReady[0] && player1.available()) {
    byte type=player1.readType(); int value=player1.read();
    if (type==DFPlayerPlayFinished && hintPlaying
        && (uint32_t)(millis()-hintStarted)>200) {
      hintPlaying=false; Serial.println(F("HINT FINISHED"));
    } else if (type==DFPlayerError) {
      Serial.print(F("DFPlayer LEFT ERROR: ")); Serial.println(value);
      hintPlaying=false;
      if (currentSound[0]) { currentSound[0]=0; saveState(); }
    }
  }
  if (hintPlaying && (uint32_t)(millis()-hintStarted)>=HINT_SAFETY_TIMEOUT) {
    player1.stop(); hintPlaying=false;
    Serial.println(F("HINT TIMEOUT"));
  }
  // Free exploration can exceed 125 seconds. Restart only that held leaf.
  // A restart can have an audible gap. A 120-second recording needs no restart.
  if (!hintPlaying && !recording && !replaying) {
    for (byte i=0;i<2;++i) {
      if (currentSound[i] && (uint32_t)(millis()-soundStarted[i])>=INSTRUMENT_LENGTH) {
        audio(i).playMp3Folder(soundFile(currentSound[i])); soundStarted[i]=millis();
      }
    }
  }
}
void liveUpdate(long v1,long v2) {
  bool cam=camFresh();
  if (replaying) { updateReplay(); return; }
  if (waitRelease) {
    bool released=cam ? (!camSound[0] && !camSound[1])
                     : (v1>=0 && v2>=0 && !touch[0] && !touch[1]);
    if (released && digitalRead(STOP_BTN)==HIGH) waitRelease=false;
    return;
  }
  if (hintPlaying || digitalRead(STOP_BTN)==LOW) return;
  byte wanted[2]={0,0};
  if (cam) { wanted[0]=camSound[0]; wanted[1]=camSound[1]; }
  else { wanted[0]=touch[0] ? 1 : 0; wanted[1]=touch[1] ? 2 : 0; }
  for (byte i=0;i<2;++i) {
    // Preserve original 350ms minimum only for nonzero-to-nonzero changes.
    // Releases are never delayed by this minimum.
    if (wanted[i] && currentSound[i] && wanted[i]!=currentSound[i]
        && (uint32_t)(millis()-soundStarted[i])<MIN_PLAY_TIME) wanted[i]=currentSound[i];
  }
  setPair(wanted[0],wanted[1]);
}
void initPlayer(byte i) {
  SoftwareSerial &port=i==0 ? mp3Serial1 : mp3Serial2;
  port.begin(9600); port.listen();
  audio(i).setTimeOut(250);
  playerReady[i]=audio(i).begin(port,true,true);
  // begin() with ACK=false would claim success even for a disconnected module.
  // Switch to no-ACK WITHOUT resetting, only after successful checked startup.
  // disableACK() is private in the official library; begin(false,false) is public.
  if (playerReady[i]) audio(i).begin(port,false,false);
  if (playerReady[i]) { audio(i).volume(VOLUME); delay(50); audio(i).stop(); }
  Serial.print(F("DFPlayer ")); Serial.print(i+1);
  Serial.println(playerReady[i] ? F(" READY") : F(" CONNECTION ERROR"));
}
void setup() {
  Serial.begin(115200);
  for (byte i=0;i<3;++i) pinMode(buttonPins[i],INPUT_PULLUP);
  pinMode(RED_LED,OUTPUT); pinMode(BLUE_LED,OUTPUT);
  digitalWrite(RED_LED,LOW); digitalWrite(BLUE_LED,LOW);
  leaf1.set_CS_Timeout_Millis(100); leaf2.set_CS_Timeout_Millis(100);
  initPlayer(0); initPlayer(1);
  mp3Serial1.listen();
  delay(300);
  // Drain old initialization replies before accepting a hint.
  while (playerReady[0] && player1.available()) { player1.readType(); player1.read(); }
  Serial.println(F("LEAFSCORE READY V5 DUAL"));
}
void printLog(long v1,long v2) {
  static uint32_t last=0;
  if ((uint32_t)(millis()-last)<LOG_INTERVAL) return;
  last=millis(); bool cam=camFresh();
  byte primary=hintPlaying ? 3 : (currentSound[0] ? currentSound[0] : currentSound[1]);
  // Legacy LOG has the old number/order of fields. It CANNOT describe overlaps.
  Serial.print(F("LOG,")); Serial.print(millis()); Serial.print(',');
  Serial.print(v1); Serial.print(','); Serial.print(v2); Serial.print(',');
  Serial.print(v1<0 ? -1 : (int)touch[0]); Serial.print(',');
  Serial.print(v2<0 ? -1 : (int)touch[1]); Serial.print(',');
  Serial.print(cam ? (camSound[0] ? camLabel[0] : camLabel[1]) : "-");
  Serial.print(','); Serial.print(primary); Serial.print(',');
  Serial.print((int)recording); Serial.print(','); Serial.println((int)replaying);
  Serial.print(F("LOG2,")); Serial.print(millis()); Serial.print(',');
  Serial.print(currentSound[0]); Serial.print(','); Serial.print(currentSound[1]);
  Serial.print(','); Serial.print((int)hintPlaying); Serial.print(',');
  Serial.print((int)recording); Serial.print(','); Serial.print((int)replaying);
  Serial.print(','); Serial.print((int)cam); Serial.print(','); Serial.println((int)camDual);
}
void loop() {
  serviceAudio(); readCamera();
  long v1=leaf1.capacitiveSensorRaw(30); readCamera();
  long v2=leaf2.capacitiveSensorRaw(30); readCamera();
  updateTouch(0,v1,ON1,OFF1); updateTouch(1,v2,ON2,OFF2);
  byte hint=readButton(0), rec=readButton(1), stop=readButton(2);
  // A held STOP also blocks REC/HINT and any live restart.
  if (stop) stopAll();
  else if (digitalRead(STOP_BTN)==LOW) { /* wait for debounced STOP */ }
  else if (rec) { if (recording) finishRecording(); else startRecording(); }
  else if (hint && !recording && !replaying) {
    if (hint==1) startHint(); else startReplay();
  }
  if (recording && (uint32_t)(millis()-recordStart)>=MAX_RECORD_TIME) finishRecording();
  liveUpdate(v1,v2);
  // One slot remains for the final all-off event.
  if (recording && eventCount>=MAX_EVENTS-1) finishRecording();
  digitalWrite(RED_LED,recording);
  // Commanded audio activity; right-module runtime feedback is not continuously read.
  digitalWrite(BLUE_LED,hintPlaying || currentSound[0] || currentSound[1]);
  printLog(v1,v2);
  delay(10);
}
