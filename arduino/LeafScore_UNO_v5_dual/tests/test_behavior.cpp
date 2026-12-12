#include <cassert>
#include <iostream>
#include <algorithm>
#include "Arduino.h"
uint32_t testTime=10000; int pinValues[32]; FakeSerial Serial;
#include "../LeafScore_UNO_v5_dual/LeafScore_UNO_v5_dual.ino"
void reset(){
 testTime=10000;std::fill(pinValues,pinValues+32,HIGH);Serial=FakeSerial();
 player1=DFRobotDFPlayerMini();player2=DFRobotDFPlayerMini();
 for(int i=0;i<2;i++){playerReady[i]=true;currentSound[i]=0;soundStarted[i]=0;touch[i]=candidate[i]=false;touchChanged[i]=0;camSound[i]=0;strcpy(camLabel[i],"X");}
 for(int i=0;i<3;i++){buttonLast[i]=buttonStable[i]=HIGH;buttonChanged[i]=buttonStarted[i]=0;}
 hintPlaying=waitRelease=recording=replaying=camEver=camDual=rxOverflow=false;
 eventCount=replayIndex=rxLen=0;recordDuration=0;sessionNumber=0;
}
void feed(const char *s){Serial.push(s);readCamera();}
int main(){
 reset();feed("STATE,LE,RV\n");liveUpdate(0,0);
 assert(currentSound[0]==S_LE && currentSound[1]==S_RV);
 assert(player1.plays.back()==101 && player2.plays.back()==105);
 auto a=player1.plays.size(),b=player2.plays.size();
 feed("STATE,LE,RV\n");liveUpdate(0,0);
 assert(a==player1.plays.size() && b==player2.plays.size());
 feed("STATE,X,RV\n");liveUpdate(0,0);
 assert(currentSound[0]==0 && currentSound[1]==S_RV && b==player2.plays.size());
 testTime+=400;feed("STATE,X,RB\n");liveUpdate(0,0);assert(player2.plays.back()==106);
 std::cout<<"PASS independent playback, heartbeat, release, right B5 mapping\n";
 reset();feed("LE\n");liveUpdate(0,0);assert(currentSound[0]==21 && currentSound[1]==0);
 testTime+=400;feed("RV\n");liveUpdate(0,0);assert(currentSound[0]==0 && currentSound[1]==32);
 feed("X\n");liveUpdate(0,0);assert(!currentSound[0]&&!currentSound[1]);
 std::cout<<"PASS legacy snapshots\n";
 reset();feed("STATE,LV,RB\n");auto stamp=camLastMs;
 testTime+=10;feed("STATE,RE,LV\nSTATE,LE,RV,extra\nSTATE,,X\nSTATE,LE,\n");
 assert(camLastMs==stamp && camSound[0]==22 && camSound[1]==33);
 Serial.push(std::string(80,'Z')+"LE\n");readCamera();assert(camLastMs==stamp);
 feed("STATE,X,X\n");assert(camLastMs==testTime);
 std::cout<<"PASS invalid/overlong serial lines never update camera state\n";
 reset();touch[0]=touch[1]=true;feed("STATE,X,X\n");liveUpdate(2000,2000);assert(!currentSound[0]&&!currentSound[1]);
 testTime+=2001;liveUpdate(2000,2000);assert(currentSound[0]==1 && currentSound[1]==2);
 touch[0]=false;liveUpdate(0,2000);assert(!currentSound[0] && currentSound[1]==2);
 std::cout<<"PASS camera freshness and dual electrode fallback\n";
 reset();feed("STATE,LE,RE\n");liveUpdate(0,0);feed("STATE,LV,RV\n");liveUpdate(0,0);
 assert(currentSound[0]==21&&currentSound[1]==31);
 feed("STATE,X,X\n");liveUpdate(0,0);assert(!currentSound[0]&&!currentSound[1]);
 std::cout<<"PASS minimum applies to part changes, never release\n";
 reset();startRecording();assert(eventCount==1);
 feed("STATE,LE,RV\n");liveUpdate(0,0);testTime+=500;
 feed("STATE,X,RV\n");liveUpdate(0,0);testTime+=300;finishRecording();
 assert(!recording && waitRelease && eventCount==4);
 assert(events[1].left==21&&events[1].right==32);
 assert(events[2].left==0&&events[2].right==32);
 assert(events[3].left==0&&events[3].right==0&&events[3].time==recordDuration);
 assert(Serial.output.find("POSTCARD_BEGIN,2,1,")!=std::string::npos);
 startReplay();testTime=replayStart+events[1].time;updateReplay();assert(currentSound[0]==21&&currentSound[1]==32);
 testTime=replayStart+events[2].time;updateReplay();assert(currentSound[0]==0&&currentSound[1]==32);
 testTime=replayStart+recordDuration;updateReplay();assert(!replaying&&!currentSound[0]&&!currentSound[1]);
 std::cout<<"PASS overlap recording/export/replay and endpoint stop\n";
 reset();startRecording();feed("STATE,LE,RV\n");liveUpdate(0,0);
 for(int i=0;recording && i<100;i++){testTime+=400;setPair(i%2?21:22,32);if(eventCount>=MAX_EVENTS-1)finishRecording();}
 assert(!recording && eventCount==80 && events[79].left==0 && events[79].right==0);
 std::cout<<"PASS 80-event capacity reserves final stop\n";
 reset();startRecording();setPair(21,31);testTime=recordStart+120000;loop();
 assert(!recording && recordDuration==120000 && !currentSound[0]&&!currentSound[1]);
 std::cout<<"PASS 120-second automatic finish\n";
 reset();startHint();assert(hintPlaying && player1.plays.back()==1 && player2.plays.empty());
 feed("STATE,LE,RV\n");liveUpdate(0,0);assert(!currentSound[0]&&!currentSound[1]);
 testTime+=500;player1.type=DFPlayerPlayFinished;player1.pending=true;serviceAudio();assert(!hintPlaying);
 startRecording();auto count=eventCount;startHint();assert(!hintPlaying && eventCount==count);
 std::cout<<"PASS hint exclusion and end-of-hint feedback\n";
 reset();setPair(21,32);stopAll();assert(waitRelease&&!currentSound[0]&&!currentSound[1]);
 feed("STATE,LE,RV\n");liveUpdate(0,0);assert(waitRelease&&!currentSound[0]&&!currentSound[1]);
 feed("STATE,X,X\n");liveUpdate(0,0);assert(!waitRelease);
 feed("STATE,LE,RV\n");liveUpdate(0,0);assert(currentSound[0]==21&&currentSound[1]==32);
 std::cout<<"PASS stop requires release before live restart\n";
 reset();playerReady[1]=false;setPair(21,32);assert(currentSound[0]==21&&!currentSound[1]);
 std::cout<<"PASS one disconnected module doesn't block other leaf\n";
 reset();setPair(21,32);a=player1.plays.size();b=player2.plays.size();testTime+=125000;serviceAudio();
 assert(player1.plays.size()==a+1&&player2.plays.size()==b+1);
 std::cout<<"PASS long free-play renewal\n";
 reset();testTime=0xfffffff0UL;feed("STATE,LE,RV\n");testTime+=100;assert(camFresh());testTime+=2000;assert(!camFresh());
 std::cout<<"PASS millis rollover\n";
 reset();pinValues[HINT_BTN]=LOW;assert(readButton(0)==0);testTime+=31;assert(readButton(0)==0);
 testTime+=200;pinValues[HINT_BTN]=HIGH;readButton(0);testTime+=31;assert(readButton(0)==1);
 pinValues[HINT_BTN]=LOW;readButton(0);testTime+=31;readButton(0);testTime+=1100;
 pinValues[HINT_BTN]=HIGH;readButton(0);testTime+=31;assert(readButton(0)==2);
 std::cout<<"PASS short hint / long replay button\n";
}
