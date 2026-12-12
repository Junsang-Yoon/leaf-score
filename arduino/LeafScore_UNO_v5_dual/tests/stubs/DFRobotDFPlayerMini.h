#pragma once
#include "SoftwareSerial.h"
#include <vector>
#define DFPlayerPlayFinished 5
#define DFPlayerError 6
class DFRobotDFPlayerMini {public:
 bool ready=true; std::vector<int> plays; int stops=0; bool pending=false; int type=0,value=0;
 bool begin(SoftwareSerial&,bool,bool){return ready;}
 void setTimeOut(int){} void disableACK(){} void volume(int){}
 void stop(){++stops;delay(20);}
 void playMp3Folder(int f){plays.push_back(f);delay(20);}
 bool available(){return pending;}
 int readType(){pending=false;return type;} int read(){return value;}
};
