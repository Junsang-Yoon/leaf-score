/* LeafScore UNO v5.6 — v5.5 + fallback wait 400ms + part hints (0201-0203) + intro/outro (0301/0302), 2026-12-05
 * Guides: HINT short press = hint for the touched (or last 3 s) part on that leaf's DFPlayer;
 *         HINT again = stop hint. REC = intro 0301 then recording; STOP/end = outro 0302 (LEFT).
 * SD (both cards): /mp3/0101-0106 leaf sounds, 0201 edge, 0202 vein, 0203 blade hint, 0301 intro, 0302 outro.
 * Left DFPlayer: Arduino RX D10 <- TX, TX D11 -> 1k -> RX.
 * Right DFPlayer: Arduino RX D8 <- TX, TX D9 -> 1k -> RX.
 * leaf1 LEFT = D7/A1, leaf2 RIGHT = D7/A0. Physical wiring stays as measured.
 * No boot sound test. Buttons/recording/replay and camera protocol retained.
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
CapacitiveSensor leaf1(7,A1); // LEFT leaf
CapacitiveSensor leaf2(7,A0); // RIGHT leaf
SoftwareSerial mp3Serial1(10,11), mp3Serial2(8,9);
DFRobotDFPlayerMini player1, player2;
const float TOUCH_ON_RATIO=0.15f, TOUCH_OFF_RATIO=0.075f;
const float MIN_TOUCH_DELTA=5.0f;
const uint32_t BASELINE_CAL_MS=3000;
const float BASELINE_ALPHA=0.005f;
// True: electrodes determine contact, camera determines region.
// False: preserve v5.1 camera-priority behavior; electrodes are fallback only.
const bool REQUIRE_ELECTRODE_TOUCH=true;
float baseline[2]={1.0f,1.0f};
bool baselineReady[2]={false,false};
const byte VOLUME=25; // Original volume (0..30); lower for first bench test.
const uint32_t TOUCH_ON_DELAY=25, TOUCH_OFF_DELAY=60;
const uint32_t FALLBACK_WAIT_MS=400;
const uint32_t MIN_PLAY_TIME=350, MIN_TAP_PLAY_MS=650, CAM_TIMEOUT=2000;
const uint32_t LOG_INTERVAL=100, MAX_RECORD_TIME=120000UL;
const uint32_t INSTRUMENT_LENGTH=125000UL, HINT_SAFETY_TIMEOUT=180000UL;
const uint16_t HINT_EDGE=201, HINT_VEIN=202, HINT_BLADE=203; // Needed on BOTH SD cards.
const uint16_t INTRO_FILE=301, OUTRO_FILE=302; // Played on LEFT (RIGHT if LEFT not ready).
const uint16_t HINT_NO_PART_FILE=0; // 0 = silent when no part is known (e.g. set 1 for old /mp3/0001).
const uint32_t HINT_PART_WINDOW=3000, INTRO_MAX_MS=20000, OUTRO_MAX_MS=25000;
const byte G_NONE=0, G_HINT=1, G_INTRO=2, G_OUTRO=3;
const byte MAX_EVENTS=80;
const byte S_LE=21,S_LV=22,S_LB=23,S_RE=31,S_RV=32,S_RB=33;

// Diagnostic mode: readable logs, asynchronous DFPlayer state queries.
// NORMAL restores Pi telemetry; both modes retain STOP recovery and state polling.
bool debugMode=false;
const bool USE_BUSY_PINS=false; // Optional: LEFT BUSY->A2, RIGHT BUSY->A3, common GND.
const byte busyPins[2]={A2,A3};
const uint32_t QUERY_INTERVAL=550, QUERY_TIMEOUT=300, STATUS_SETTLE=180;
// A very short play may still be starting when STOP is first sent.
const uint32_t SHORT_PLAY_MS=900, SHORT_STOP_RETRY_MS=250;
const uint32_t STOP_RETRY_GAP=350, STOP_NO_REPLY_MS=1700;
const byte MAX_STOP_RETRIES=3;
byte stopRetries[2]={0,0};
bool shortStopGuard[2]={false,false}, stopVerify[2]={false,false};
bool stopFailureLogged[2]={false,false};
int16_t dfStatus[2]={-2,-2}; // -2 unknown, -1 timeout, otherwise raw 0x42 reply.
uint32_t lastCommand[2]={0,0}, statusAt[2]={0,0}, queryAt=0, lastQuery=0;
uint16_t commandedFile[2]={0,0};
byte listenSide=0, nextQuerySide=0;
bool queryPending=false;
bool playerReady[2]={false,false};
byte currentSound[2]={0,0}; // 0 off; 1/2 electrode unknown region; 21..33 camera.
uint32_t soundStarted[2]={0,0};
bool hintPlaying=false, waitRelease=false; // hintPlaying = any guide (hint/intro/outro) is playing.
uint32_t hintStarted=0;
byte guideType=0, guideSide=0;
byte lastPart[2]={0,0}; uint32_t lastPartAt[2]={0,0};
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
void diagPrefix(byte side);
void sendAudio(byte side,uint16_t file);
void serviceStopRecovery();
void setDebug(bool enabled);
void startRecording();
void guideFinished(const __FlashStringHelper *why);
void startGuide(byte type,byte side,uint16_t file);

DFRobotDFPlayerMini &audio(byte side) { return side==0 ? player1 : player2; }
SoftwareSerial &audioPort(byte side) { return side==0 ? mp3Serial1 : mp3Serial2; }
void diagPrefix(byte side) {
  Serial.print(F("DBG ")); Serial.print(millis());
  Serial.print(side==0 ? F(" L1 LEFT | ") : F(" L2 RIGHT | "));
}
void setDebug(bool enabled) {
  debugMode=enabled; // Keep pending state queries intact when changing log modes.
  Serial.println(enabled ? F("DBG MODE: ON") : F("DBG MODE: OFF / LEGACY LOGS ON"));
}
// Separate the intended file from the UART command and its later confirmation.
void writeAudioCommand(byte side,uint16_t file) {
  if(file) audio(side).playMp3Folder(file); else audio(side).stop();
  lastCommand[side]=millis(); dfStatus[side]=-2;
}
void sendAudio(byte side,uint16_t file) {
  if (!playerReady[side]) return;
  uint16_t previous=commandedFile[side];
  uint32_t age=(uint32_t)(millis()-lastCommand[side]);
  // A new PLAY cancels every outstanding STOP retry for this side only.
  // An explicit STOP starts a new bounded recovery cycle.
  stopRetries[side]=0; stopFailureLogged[side]=false;
  shortStopGuard[side]=!file && previous && age<SHORT_PLAY_MS;
  stopVerify[side]=!file && previous;
  commandedFile[side]=file;
  if (debugMode) {
    diagPrefix(side);
    if (file) { Serial.print(F("TX PLAY /mp3/")); if(file<1000) Serial.print('0'); if(file<100) Serial.print('0'); if(file<10) Serial.print('0'); Serial.print(file); Serial.println(F(".mp3")); }
    else { Serial.print(F("TX STOP")); if(shortStopGuard[side]) Serial.print(F(" | SHORT TAP GUARD")); Serial.println(); }
  }
  writeAudioCommand(side,file);
}
void serviceStopRecovery() {
  for (byte i=0;i<2;++i) {
    if (!playerReady[i] || commandedFile[i]) continue;
    uint32_t age=(uint32_t)(millis()-lastCommand[i]);
    bool fresh=dfStatus[i]>=0 && (uint32_t)(millis()-statusAt[i])<2500;
    bool stopped=fresh && (dfStatus[i]&0xff)==0;
    bool active=fresh && ((dfStatus[i]&0xff)==1 || (dfStatus[i]&0xff)==2);
    // Short tap: one delayed STOP even if the first STOP appeared to succeed.
    bool delayed=shortStopGuard[i] && age>=SHORT_STOP_RETRY_MS;
    if (stopped && !shortStopGuard[i]) { stopVerify[i]=false; stopFailureLogged[i]=false; }
    // Only one extra blind retry for missing feedback, never endless STOP spam.
    bool missing=stopVerify[i] && !fresh && stopRetries[i]<2 && age>=STOP_NO_REPLY_MS;
    bool mismatch=active && age>=STOP_RETRY_GAP;
    if (!(delayed || missing || mismatch)) {
      if (stopVerify[i] && !fresh && stopRetries[i]>=2 && age>=STOP_NO_REPLY_MS && !stopFailureLogged[i]) {
        stopFailureLogged[i]=true; diagPrefix(i); Serial.println(F("STOP UNCONFIRMED | NO_REPLY"));
      }
      continue;
    }
    if (stopRetries[i]>=MAX_STOP_RETRIES) {
      if (!stopFailureLogged[i]) { stopFailureLogged[i]=true; diagPrefix(i); Serial.println(F("STOP FAILED | DF STILL ACTIVE | CHECK POWER/UART")); }
      continue;
    }
    shortStopGuard[i]=false; stopVerify[i]=true; ++stopRetries[i];
    diagPrefix(i); Serial.print(F("TX STOP RETRY #")); Serial.print(stopRetries[i]);
    Serial.println(delayed ? F(" | SHORT TAP") : (mismatch ? F(" | DF STILL ACTIVE") : F(" | NO_REPLY")));
    writeAudioCommand(i,0);
  }
}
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
  if (!strcmp(line,"DEBUG")) { setDebug(true); return; }
  if (!strcmp(line,"NORMAL")) { setDebug(false); return; }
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
  if (debugMode) return; // Human snapshots show both camera labels.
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
void updateTouch(byte i,long value) {
  float delta=(float)value-baseline[i];
  float onDelta=baseline[i]*TOUCH_ON_RATIO;
  float offDelta=baseline[i]*TOUCH_OFF_RATIO;
  if (onDelta<MIN_TOUCH_DELTA) onDelta=MIN_TOUCH_DELTA;
  if (offDelta<MIN_TOUCH_DELTA*0.5f) offDelta=MIN_TOUCH_DELTA*0.5f;
  bool next=baselineReady[i] && value>=0 &&
            (touch[i] ? delta>offDelta : delta>=onDelta);
  if (next!=candidate[i]) { candidate[i]=next; touchChanged[i]=millis(); }
  if ((uint32_t)(millis()-touchChanged[i])>=(candidate[i] ? TOUCH_ON_DELAY : TOUCH_OFF_DELAY) && touch[i]!=candidate[i]) {
    touch[i]=candidate[i];
    if (debugMode) { diagPrefix(i); Serial.print(touch[i] ? F("TOUCH ON") : F("TOUCH OFF"));
      Serial.print(F(" | raw=")); Serial.print(value); Serial.print(F(" base=")); Serial.print(baseline[i],1);
      Serial.print(F(" change=")); Serial.print(100.0f*delta/baseline[i],1); Serial.println('%'); }
  }
  // Freeze during touch, pending touch, and borderline positive excursions.
  if (baselineReady[i] && value>=0 && !touch[i] && !candidate[i] && delta<offDelta) {
    baseline[i]+=BASELINE_ALPHA*delta;
    if (baseline[i]<1.0f) baseline[i]=1.0f;
  }
}
void calibrateTouch() {
  float sum[2]={0,0};
  uint16_t count[2]={0,0};
  Serial.println(F("CALIBRATING: DO NOT TOUCH EITHER LEAF"));
  uint32_t started=millis();
  while ((uint32_t)(millis()-started)<BASELINE_CAL_MS) {
    long v[2]={leaf1.capacitiveSensorRaw(30),leaf2.capacitiveSensorRaw(30)};
    for (byte i=0;i<2;++i) if (v[i]>=0) { sum[i]+=(float)v[i]; ++count[i]; }
    readCamera();
    delay(10);
  }
  for (byte i=0;i<2;++i) {
    baselineReady[i]=count[i]>=8;
    if (baselineReady[i]) {
      baseline[i]=sum[i]/count[i];
      if (baseline[i]<1.0f) baseline[i]=1.0f;
    }
    Serial.print(F("CAL,")); Serial.print(i+1); Serial.print(',');
    Serial.print(baseline[i],1); Serial.print(',');
    Serial.println(baselineReady[i] ? F("OK") : F("FAIL: RESET"));
  }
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
    if (!playerReady[i]) {
      if (debugMode && wanted[i]) { static uint32_t warningAt[2]={0,0};
        if ((uint32_t)(millis()-warningAt[i])>=1000) { warningAt[i]=millis(); diagPrefix(i); Serial.println(F("BLOCKED: DFPlayer not ready")); } }
      wanted[i]=0;
    }
    if (!force && wanted[i]==currentSound[i]) continue;
    if (playerReady[i]) {
      sendAudio(i,soundFile(wanted[i]));
    }
    changed=changed || wanted[i]!=currentSound[i];
    currentSound[i]=wanted[i]; soundStarted[i]=millis();
    if (wanted[i]>=21) { lastPart[i]=wanted[i]; lastPartAt[i]=millis(); }
  }
  // One paired state per logical change; serial start commands have a small skew.
  if (save && changed) saveState();
}
void stopAudio() {
  hintPlaying=false; guideType=G_NONE;
  setPair(0,0,false,true); // Also stop hints, which aren't in currentSound[].
}
uint16_t hintFileFor(byte code) {
  switch(code) {
    case S_LE: case S_RE: return HINT_EDGE;
    case S_LV: case S_RV: return HINT_VEIN;
    case S_LB: case S_RB: return HINT_BLADE;
    default: return 0;
  }
}
// Stops leaf sounds (recording an all-off event if recording) and plays one guide file.
void startGuide(byte type,byte side,uint16_t file) {
  hintPlaying=false; guideType=G_NONE;
  setPair(0,0,recording,true);
  if (!file || !playerReady[side]) {
    Serial.println(F("GUIDE SKIPPED"));
    if (type==G_INTRO) startRecording();
    return;
  }
  sendAudio(side,file);
  hintPlaying=true; guideType=type; guideSide=side; hintStarted=millis();
  Serial.print(F("PLAY GUIDE,")); Serial.print(type); Serial.print(',');
  Serial.print(side); Serial.print(','); Serial.println(file);
}
void guideFinished(const __FlashStringHelper *why) {
  byte t=guideType;
  hintPlaying=false; guideType=G_NONE; commandedFile[guideSide]=0;
  Serial.print(F("GUIDE DONE,")); Serial.print(t); Serial.print(','); Serial.println(why);
  if (t==G_INTRO) startRecording();
}
void startHint() {
  if (replaying) return;
  byte side=255, code=0; uint32_t best=0xFFFFFFFFUL, now=millis();
  for (byte i=0;i<2;++i) {
    uint32_t age; byte c;
    if (touch[i] && currentSound[i]>=21) { age=0; c=currentSound[i]; }
    else if (lastPart[i] && (uint32_t)(now-lastPartAt[i])<=HINT_PART_WINDOW) { age=(uint32_t)(now-lastPartAt[i]); c=lastPart[i]; }
    else continue;
    if (age<best) { best=age; side=i; code=c; }
  }
  if (side==255) {
    Serial.println(F("HINT NO PART"));
    if (HINT_NO_PART_FILE) startGuide(G_HINT,playerReady[0]?0:1,HINT_NO_PART_FILE);
    return;
  }
  startGuide(G_HINT,side,hintFileFor(code));
}
void stopHintByButton() {
  sendAudio(guideSide,0); hintPlaying=false; guideType=G_NONE;
  Serial.println(F("HINT STOP (BUTTON)"));
}
void startIntro() {
  replaying=false;
  if (!INTRO_FILE) { stopAudio(); startRecording(); return; }
  startGuide(G_INTRO,playerReady[0]?0:1,INTRO_FILE);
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
  if (OUTRO_FILE) startGuide(G_OUTRO,playerReady[0]?0:1,OUTRO_FILE);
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
// No blocking readState(): issue 0x42 with ACK disabled, collect response later.
// SoftwareSerial can receive from only one port at a time. Never claim a missing
// response proves a module failed. Right-side asynchronous events can be missed.
void printDfStatus(int16_t value) {
  if (value==-2) Serial.print(F("PENDING"));
  else if(value==-1) Serial.print(F("NO_REPLY"));
  else if((value & 0xff)==1) Serial.print(F("PLAYING"));
  else if((value & 0xff)==0) Serial.print(F("STOPPED"));
  else if((value & 0xff)==2) Serial.print(F("PAUSED"));
  else { Serial.print(F("RAW=")); Serial.print(value); }
}
void serviceAudio() {
  byte side=listenSide;
  if (playerReady[side]) {
    for (byte n=0;n<4 && audio(side).available();++n) {
      byte type=audio(side).readType();
      byte command=audio(side).readCommand();
      int value=audio(side).read();
      if (type==DFPlayerFeedBack && command==0x42 && queryPending) {
        queryPending=false;
        if ((int32_t)(queryAt-lastCommand[side])>=0) {
          bool stateChanged=dfStatus[side]!=value;
          dfStatus[side]=value; statusAt[side]=millis();
          if (debugMode && stateChanged) { diagPrefix(side); Serial.print(F("RX STATE ")); printDfStatus(value); Serial.print(F(" raw=")); Serial.println(value); }
          if (!commandedFile[side] && (value&0xff)==0 && stopVerify[side] && !shortStopGuard[side]) {
            if (debugMode) { diagPrefix(side); Serial.println(F("STOP VERIFIED")); }
            stopVerify[side]=false;
          }
          if (side==guideSide && hintPlaying && (value&0xff)==0 && (uint32_t)(millis()-hintStarted)>1000) {
            guideFinished(F("STATE"));
          }
        }
      } else if (type==DFPlayerPlayFinished) {
        if (debugMode) { diagPrefix(side); Serial.print(F("RX FINISHED index=")); Serial.println(value); }
        if(side==guideSide && hintPlaying && (uint32_t)(millis()-hintStarted)>200) guideFinished(F("FINISHED"));
      } else if (type==DFPlayerError) {
        diagPrefix(side); Serial.print(F("RX ERROR code=")); Serial.println(value);
        if(side==guideSide && hintPlaying) guideFinished(F("ERROR"));
        // Preserve v5.2 recovery behavior for LEFT only; diagnostics must not
        // make RIGHT start retrying on every error for the first time.
        if(side==0 && currentSound[0]) { currentSound[0]=0; saveState(); }
      } else if (debugMode) {
        diagPrefix(side); Serial.print(F("RX EVENT type=")); Serial.print(type); Serial.print(F(" value=")); Serial.println(value);
      }
    }
  }
  uint32_t now=millis();
  if (queryPending && (uint32_t)(now-queryAt)>=QUERY_TIMEOUT) {
    queryPending=false;
    if ((int32_t)(queryAt-lastCommand[side])>=0) { dfStatus[side]=-1; statusAt[side]=now; }
    if (debugMode) { diagPrefix(side); Serial.println(F("RX NO_REPLY (not proof of failure)")); }
  }
  if (!queryPending && (uint32_t)(now-lastQuery)>=QUERY_INTERVAL) {
    byte q=hintPlaying ? guideSide : nextQuerySide;
    if (!playerReady[q]) q=1-q;
    lastQuery=now; nextQuerySide=1-q;
    if(playerReady[q] && (uint32_t)(now-lastCommand[q])>=STATUS_SETTLE) {
      listenSide=q; audioPort(q).listen();
      // 7E FF 06 42 00 00 00 FE B9 EF: documented DFPlayer query-state frame.
      const byte frame[10]={0x7e,0xff,0x06,0x42,0,0,0,0xfe,0xb9,0xef};
      for(byte j=0;j<sizeof(frame);++j) audioPort(q).write(frame[j]);
      queryAt=millis(); queryPending=true; nextQuerySide=1-q;
    }
  }
  if (hintPlaying && !queryPending && listenSide!=guideSide) { listenSide=guideSide; audioPort(guideSide).listen(); }
  uint32_t guideMax=guideType==G_INTRO ? INTRO_MAX_MS : (guideType==G_OUTRO ? OUTRO_MAX_MS : HINT_SAFETY_TIMEOUT);
  if (hintPlaying && (uint32_t)(millis()-hintStarted)>=guideMax) {
    sendAudio(guideSide,0); guideFinished(F("TIMEOUT"));
  }
  if (!hintPlaying && !recording && !replaying) {
    for (byte i=0;i<2;++i) {
      if (currentSound[i] && (uint32_t)(millis()-soundStarted[i])>=INSTRUMENT_LENGTH) {
        sendAudio(i,soundFile(currentSound[i])); soundStarted[i]=millis();
      }
    }
  }
}
void liveUpdate(long v1,long v2) {
  bool cam=camFresh();
  if (replaying) { updateReplay(); return; }
  if (waitRelease) {
    bool released=(cam && !REQUIRE_ELECTRODE_TOUCH) ? (!camSound[0] && !camSound[1])
                     : (v1>=0 && v2>=0 && !touch[0] && !touch[1]);
    if (released && digitalRead(STOP_BTN)==HIGH) waitRelease=false;
    return;
  }
  if (hintPlaying || digitalRead(STOP_BTN)==LOW) return;
  byte wanted[2]={0,0};
  if (cam) {
    wanted[0]=(!REQUIRE_ELECTRODE_TOUCH || touch[0]) ? camSound[0] : 0;
    wanted[1]=(!REQUIRE_ELECTRODE_TOUCH || touch[1]) ? camSound[1] : 0;
  }
  else { wanted[0]=touch[0] ? 1 : 0; wanted[1]=touch[1] ? 2 : 0; }
  for (byte i=0;i<2;++i) {
    // A confirmed electrode touch must make a sound even if camera is late.
    // Keep last region while touched; otherwise use this leaf's default track.
    if (REQUIRE_ELECTRODE_TOUCH && touch[i] && !wanted[i])
      wanted[i]=currentSound[i] ? currentSound[i] : ((uint32_t)(millis()-touchChanged[i])>=FALLBACK_WAIT_MS ? i+1 : 0);
    uint32_t age=(uint32_t)(millis()-soundStarted[i]);
    // Release does not stop a newly started track before its minimum window.
    // Explicit STOP, record end, hint/replay transitions bypass liveUpdate.
    if (!wanted[i] && currentSound[i] && age<MIN_TAP_PLAY_MS)
      wanted[i]=currentSound[i];
    // Keep the existing region-switch debounce independent of release hold.
    if (wanted[i] && currentSound[i] && wanted[i]!=currentSound[i]
        && age<MIN_PLAY_TIME) wanted[i]=currentSound[i];
  }
  setPair(wanted[0],wanted[1]);
  // A held, confirmed part stays "recent" for the hint button.
  for (byte i=0;i<2;++i) if (touch[i] && currentSound[i]>=21) lastPartAt[i]=millis();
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
  if (USE_BUSY_PINS) for(byte i=0;i<2;++i) pinMode(busyPins[i],INPUT);
  pinMode(RED_LED,OUTPUT); pinMode(BLUE_LED,OUTPUT);
  digitalWrite(RED_LED,LOW); digitalWrite(BLUE_LED,LOW);
  leaf1.set_CS_Timeout_Millis(100); leaf2.set_CS_Timeout_Millis(100);
  // Initialization sends volume/STOP only; no play command or sound self-test.
  initPlayer(0); initPlayer(1);
  mp3Serial1.listen();
  delay(300);
  // Drain old initialization replies before accepting a hint.
  while (playerReady[0] && player1.available()) { player1.readType(); player1.read(); }
  calibrateTouch();
  Serial.println(F("LEAFSCORE READY V5.6 GUIDES + FALLBACK400 + MIN TAP + STOP RECOVERY DUAL"));
  Serial.println(F("MAP LEFT=A1:DF10/11 RIGHT=A0:DF8/9 ON=15% OFF=7.5%"));
  Serial.println(F("TAP ON=25ms OFF=60ms MIN PLAY=650ms"));
  Serial.println(F("BOOT SOUND TEST OFF | DEBUG / NORMAL commands"));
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
void printDiagnostic(long v1,long v2) {
  static uint32_t last=0;
  if ((uint32_t)(millis()-last)<500) return;
  last=millis();
  long raw[2]={v1,v2};
  Serial.println(F("---------------- LEAFSCORE ----------------"));
  for(byte i=0;i<2;++i) {
    diagPrefix(i);
    Serial.print(F("raw=")); Serial.print(raw[i]);
    Serial.print(F(" base=")); Serial.print(baseline[i],1);
    Serial.print(F(" change="));
    if(raw[i]>=0 && baselineReady[i]) { Serial.print(100.0f*((float)raw[i]-baseline[i])/baseline[i],1); Serial.print('%'); }
    else Serial.print(F("INVALID"));
    Serial.print(F(" | touch="));
    if(raw[i]<0 || !baselineReady[i]) Serial.print(F("ERR"));
    else Serial.print(touch[i] ? F("ON") : F("OFF"));
    Serial.print(F(" | cam=")); Serial.print(camFresh() ? camLabel[i] : "STALE");
    Serial.println();
    diagPrefix(i);
    Serial.print(F("TX=")); if(commandedFile[i]) Serial.print(commandedFile[i]); else Serial.print(F("STOP"));
    Serial.print(F(" | DF="));
    if(!playerReady[i]) Serial.print(F("INIT_FAIL")); else if(dfStatus[i]>=0 && (uint32_t)(millis()-statusAt[i])>2500) Serial.print(F("STALE")); else printDfStatus(dfStatus[i]);
    if (!commandedFile[i]) {
      if(shortStopGuard[i]) Serial.print(F(" | STOP_GUARD"));
      else if(dfStatus[i]>=0 && (dfStatus[i]&0xff)==0 && (uint32_t)(millis()-statusAt[i])<2500) Serial.print(F(" | STOP_OK"));
      else if(stopVerify[i]) Serial.print(F(" | STOP_CHECK"));
      if(stopRetries[i]) { Serial.print(F(" | retries=")); Serial.print(stopRetries[i]); }
    }
    if(USE_BUSY_PINS) { Serial.print(F(" | BUSY=")); Serial.print(digitalRead(busyPins[i])==LOW ? F("PLAY") : F("IDLE")); }
    if(!hintPlaying && !replaying && !waitRelease && touch[i] && camFresh() && !camSound[i]) Serial.print(REQUIRE_ELECTRODE_TOUCH ? F(" | CAM X: FALLBACK") : F(" | BLOCK: CAM X"));
    if(!hintPlaying && !replaying && !waitRelease && !touch[i] && currentSound[i] && digitalRead(STOP_BTN)==HIGH) {
      uint32_t age=(uint32_t)(millis()-soundStarted[i]);
      if(age<MIN_TAP_PLAY_MS) { Serial.print(F(" | TAP HOLD ms=")); Serial.print(MIN_TAP_PLAY_MS-age); }
    }
    if(waitRelease) Serial.print(F(" | WAIT_RELEASE"));
    if(digitalRead(STOP_BTN)==LOW) Serial.print(F(" | STOP_HELD"));
    if(hintPlaying) Serial.print(F(" | HINT"));
    Serial.println();
  }
}
void loop() {
  serviceAudio(); readCamera();
  long v1=leaf1.capacitiveSensorRaw(30); readCamera();
  long v2=leaf2.capacitiveSensorRaw(30); readCamera();
  updateTouch(0,v1); updateTouch(1,v2);
  byte hint=readButton(0), rec=readButton(1), stop=readButton(2);
  // A held STOP also blocks REC/HINT and any live restart.
  if (stop) stopAll();
  else if (digitalRead(STOP_BTN)==LOW) { /* wait for debounced STOP */ }
  else if (rec) {
    if (recording) finishRecording();
    else if (hintPlaying && guideType==G_INTRO) { stopAudio(); startRecording(); } // REC again skips intro
    else startIntro();
  }
  else if (hint) {
    if (hintPlaying && guideType==G_HINT) stopHintByButton();          // HINT again stops the hint
    else if (hintPlaying) { /* intro/outro playing: ignore */ }
    else if (hint==1) startHint();                                     // allowed while recording
    else if (!recording && !replaying) startReplay();                  // long press: replay
  }
  if (recording && (uint32_t)(millis()-recordStart)>=MAX_RECORD_TIME) finishRecording();
  liveUpdate(v1,v2);
  // One slot remains for the final all-off event.
  if (recording && eventCount>=MAX_EVENTS-1) finishRecording();
  // After liveUpdate: a new valid touch wins over an older scheduled STOP.
  serviceStopRecovery();
  digitalWrite(RED_LED,recording);
  // Commanded audio activity; right-module runtime feedback is not continuously read.
  digitalWrite(BLUE_LED,hintPlaying || currentSound[0] || currentSound[1]);
  if (debugMode) { printDiagnostic(v1,v2); delay(10); return; }
  printLog(v1,v2);
  static uint32_t lastCapLog=0;
  if ((uint32_t)(millis()-lastCapLog)>=500) {
    lastCapLog=millis();
    // CAP,rawLeft,baselineLeft,percentLeft,rawRight,baselineRight,percentRight
    Serial.print(F("CAP,"));
    long raw[2]={v1,v2};
    for (byte i=0;i<2;++i) {
      if (i) Serial.print(',');
      Serial.print(raw[i]); Serial.print(','); Serial.print(baseline[i],1); Serial.print(',');
      if (baselineReady[i] && raw[i]>=0) Serial.print(100.0f*((float)raw[i]-baseline[i])/baseline[i],1);
      else Serial.print(F("NA"));
    }
    Serial.println();
  }
  delay(10);
}
