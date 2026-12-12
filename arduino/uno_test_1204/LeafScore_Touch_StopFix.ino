// LeafScore Touch StopFix - Arduino UNO, 2026-12-04.
// audio_cmd is desired command state, NOT confirmed physical playback.
// Reassert STOP after release; cancel retries immediately on a new PLAY.
// Pins (not physical leaf labels): A=A0+D10/D11+0101, B=A1+D8/D9+0104.
// Boot self-test: A 2s, B 2s, BOTH 3s, then automatic touch mode.
// Exact newline commands only: TEST:A / TEST:B / TEST:BOTH / TEST:TOUCH / TEST:STOP.
// Old Pi camera packets and numeric payloads are ignored. This is NOT camera firmware.
#include <Arduino.h>
#include <CapacitiveSensor.h>
#include <SoftwareSerial.h>
#include <DFRobotDFPlayerMini.h>
#include <string.h>
CapacitiveSensor sensorA(7,A0),sensorB(7,A1);
SoftwareSerial serialA(10,11),serialB(8,9);
DFRobotDFPlayerMini audioA,audioB;
const byte LED[2]={5,6},VOLUME=25; // Preserve the user's current volume setting.
const uint16_t FILE_ID[2]={101,104};
const long ON[2]={1100,1100},OFF[2]={1050,800};
const uint32_t ON_MS=60,OFF_MS=120,FAULT_MS=300,TRACK_MS=125000UL;
const bool BOOT_SOUND_TEST=true;
struct Gate {
 bool on=false,candidate=false,fault=false,errorActive=false;
 uint32_t since=0,errorSince=0;
 void update(long raw,long high,long low,uint32_t now) {
  if(raw<0) {
   if(!errorActive) {errorActive=true;errorSince=now;}
   fault=true;candidate=on;since=now;
   // Preserve state briefly through a single bad sample, never indefinitely.
   if((uint32_t)(now-errorSince)>=FAULT_MS) {on=false;candidate=false;}
   return;
  }
  errorActive=false;fault=false;
  bool next=on ? raw>low : raw>=high;
  if(next!=candidate) {candidate=next;since=now;}
  if(next!=on && (uint32_t)(now-since)>=(next ? ON_MS : OFF_MS)) on=next;
 }
};
Gate gate[2];
bool ready[2]={false,false},commanded[2]={false,false};
uint32_t started[2]={0,0};
byte stopRetries[2]={0,0};
uint32_t lastStop[2]={0,0};
const uint32_t STOP_RETRY_MS=100, IDLE_STOP_MS=1000;
long rawValue[2]={0,0};
enum Mode : byte { TOUCH_MODE, TIMED_TEST, PAUSED };
Mode mode=TOUCH_MODE;
// stage 0=A, 1=B, 2=both, 3=boot test complete.
byte bootStage=3;
uint32_t testStarted=0,testDuration=0;
byte listener=0;
uint32_t listenSince=0;
char lineBuffer[48];byte lineLength=0;bool lineOverflow=false;

DFRobotDFPlayerMini &audio(byte i) {return i==0 ? audioA : audioB;}
SoftwareSerial &port(byte i) {return i==0 ? serialA : serialB;}
void label(byte i) {Serial.print(i==0 ? F("A[A0,D10/D11]") : F("B[A1,D8/D9]"));}
void requestStop(byte i) {
 commanded[i]=false;
 stopRetries[i]=ready[i] ? 2 : 0;
 if(ready[i]) audio(i).stop();
 lastStop[i]=millis();
}
void setAudio(byte i,bool want) {
 if(!ready[i]) want=false;
 if(want==commanded[i]) return;
 if(want) {
  // Cancel previous release retries BEFORE issuing a new start.
  stopRetries[i]=0;
  audio(i).volume(VOLUME);delay(30);
  audio(i).playMp3Folder(FILE_ID[i]);started[i]=millis();
  commanded[i]=true;
 } else requestStop(i);
 label(i);Serial.print(want ? F(" CMD_PLAY file=") : F(" CMD_STOP"));
 if(want) Serial.print(FILE_ID[i]);
 Serial.println();
}
void stopAudio() {
 for(byte i=0;i<2;i++) requestStop(i);
}
void serviceStops() {
 for(byte i=0;i<2;i++) {
  if(!ready[i] || commanded[i]) continue;
  uint32_t gap=stopRetries[i] ? STOP_RETRY_MS : IDLE_STOP_MS;
  if((uint32_t)(millis()-lastStop[i])<gap) continue;
  audio(i).stop();lastStop[i]=millis();
  if(stopRetries[i]) {
   --stopRetries[i];label(i);Serial.println(F(" STOP_RETRY"));
  }
  // After the two retries, reassert silence once per second while this channel
  // is commanded off. This cannot confirm that the speaker physically stopped.
 }
}
void resetGates() {
 for(byte i=0;i<2;i++) {gate[i]=Gate();digitalWrite(LED[i],LOW);}
}
void touchMode() {
 stopAudio();bootStage=3;mode=TOUCH_MODE;resetGates();
 Serial.println(F("TOUCH MODE - automatic, no n needed"));
}
void startTimed(bool a,bool b,uint32_t duration) {
 stopAudio();mode=TIMED_TEST;resetGates();
 Serial.print(F("SOUND TEST "));Serial.println(a && b ? F("BOTH") : (a ? F("A") : F("B")));
 // Separate DFPlayers continue decoding independently after these sequential commands.
 setAudio(0,a);setAudio(1,b);
 testStarted=millis();testDuration=duration;
}
void startBootTest() {
 bootStage=0;startTimed(true,false,2000);
}
void serviceTest() {
 if(mode!=TIMED_TEST || (uint32_t)(millis()-testStarted)<testDuration) return;
 if(bootStage==0) {bootStage=1;startTimed(false,true,2000);}
 else if(bootStage==1) {bootStage=2;startTimed(true,true,3000);}
 else touchMode();
}
void initAudio(byte i) {
 port(i).begin(9600);port(i).listen();audio(i).setTimeOut(300);
 ready[i]=audio(i).begin(port(i),true,true);
 label(i);Serial.println(ready[i] ? F(" READY") : F(" INIT ERROR"));
 if(ready[i]) {
  // Verified startup first, then no-ACK mode without a second reset.
  audio(i).begin(port(i),false,false);
  delay(300);audio(i).volume(VOLUME);delay(100);audio(i).stop();delay(100);
  int reported=audio(i).readVolume();
  // If a valid readback disagrees, apply once more and report the new result.
  if(reported>=0 && reported!=VOLUME) {
   audio(i).volume(VOLUME);delay(100);reported=audio(i).readVolume();
  }
  label(i);Serial.print(F(" volume requested="));Serial.print(VOLUME);
  Serial.print(F(" readback="));Serial.println(reported);
 }
}
void feedback() {
 if(ready[listener] && audio(listener).available()) {
  byte type=audio(listener).readType();int value=audio(listener).read();
  label(listener);Serial.print(F(" feedback type="));Serial.print(type);
  Serial.print(F(" value="));Serial.println(value);
 }
 // Best-effort diagnostics only. The inactive SoftwareSerial receiver misses replies.
 // Receiving a message never turns off another channel.
 if((uint32_t)(millis()-listenSince)>=250) {
  listener=1-listener;port(listener).listen();listenSince=millis();
 }
}
void volumeReadback() {
 if(mode!=PAUSED) {Serial.println(F("Send TEST:STOP first."));return;}
 for(byte i=0;i<2;i++) {
  if(!ready[i]) continue;
  port(i).listen();delay(40);
  int reported=audio(i).readVolume();
  label(i);Serial.print(F(" volume readback="));Serial.println(reported);
 }
 listener=0;serialA.listen();listenSince=millis();
}
void dispatchLine(const char *s) {
 // No single-character/numeric aliases: Pi payloads cannot act as test controls.
 if(!strcmp(s,"TEST:BOTH")) {bootStage=3;startTimed(true,true,5000);}
 else if(!strcmp(s,"TEST:A")) {bootStage=3;startTimed(true,false,5000);}
 else if(!strcmp(s,"TEST:B")) {bootStage=3;startTimed(false,true,5000);}
 else if(!strcmp(s,"TEST:TOUCH")) touchMode();
 else if(!strcmp(s,"TEST:STOP")) {
  stopAudio();bootStage=3;mode=PAUSED;resetGates();Serial.println(F("PAUSED BY TEST:STOP"));
 }
 else if(!strcmp(s,"TEST:VOLUME")) volumeReadback();
 // All other lines, including LE/RV/STATE,... and numeric data, are ignored.
}
void readCommands() {
 while(Serial.available()) {
  char c=(char)Serial.read();
  if(c=='\r') continue;
  if(c=='\n') {
   if(!lineOverflow && lineLength) {lineBuffer[lineLength]=0;dispatchLine(lineBuffer);}
   lineLength=0;lineOverflow=false;
  } else if(!lineOverflow) {
   if(lineLength<sizeof(lineBuffer)-1) lineBuffer[lineLength++]=c;
   else lineOverflow=true;
  }
 }
}
void sensorStep() {
 rawValue[0]=sensorA.capacitiveSensorRaw(30);
 rawValue[1]=sensorB.capacitiveSensorRaw(30);
 uint32_t now=millis();
 // Independent gates; A never clears B, and B never clears A.
 for(byte i=0;i<2;i++) {
  gate[i].update(rawValue[i],ON[i],OFF[i],now);
  digitalWrite(LED[i],gate[i].on ? HIGH : LOW);
 }
 for(byte i=0;i<2;i++) {
  setAudio(i,gate[i].on);
  if(commanded[i] && (uint32_t)(millis()-started[i])>=TRACK_MS) {
   audio(i).playMp3Folder(FILE_ID[i]);started[i]=millis();
  }
 }
}
void setup() {
 Serial.begin(115200);
 for(byte i=0;i<2;i++) {pinMode(LED[i],OUTPUT);digitalWrite(LED[i],LOW);}
 sensorA.set_CS_Timeout_Millis(100);sensorB.set_CS_Timeout_Millis(100);
 initAudio(0);initAudio(1);
 serialA.listen();listener=0;listenSince=millis();
 Serial.print(F("LEAFSCORE TOUCH STOPFIX - volume="));Serial.println(VOLUME);
 Serial.println(F("RED=A0, BLUE=A1; LEDs show TOUCH only, not the sound self-test."));
 Serial.println(F("Exact newline commands: TEST:BOTH, TEST:A, TEST:B, TEST:TOUCH, TEST:STOP, TEST:VOLUME"));
 if(BOOT_SOUND_TEST) startBootTest();else touchMode();
}
void loop() {
 readCommands();feedback();serviceTest();
 if(mode==TOUCH_MODE) sensorStep();
 serviceStops();
 static uint32_t lastPrint=0;
 if((uint32_t)(millis()-lastPrint)>=500) {
  lastPrint=millis();
  if(mode==TOUCH_MODE) {
   for(byte i=0;i<2;i++) {
    Serial.print(i==0 ? F("A0=") : F("  A1="));Serial.print(rawValue[i]);
    Serial.print(F(" touch="));Serial.print(gate[i].on ? 1 : 0);
    Serial.print(F(" fault="));Serial.print(gate[i].fault ? 1 : 0);
    Serial.print(F(" audio_cmd="));Serial.print(commanded[i] ? 1 : 0);
   }
   Serial.println();
  } else if(mode==TIMED_TEST) {
   Serial.print(F("SOUND TEST (sensors OFF): A_cmd="));Serial.print(commanded[0] ? 1 : 0);
   Serial.print(F(" B_cmd="));Serial.println(commanded[1] ? 1 : 0);
  } else Serial.println(F("PAUSED - send TEST:TOUCH or reset"));
 }
 delay(10);
}
