#pragma once
#include "Arduino.h"
class SoftwareSerial { public: SoftwareSerial(int,int){} void begin(int){} bool listen(){return true;} };
