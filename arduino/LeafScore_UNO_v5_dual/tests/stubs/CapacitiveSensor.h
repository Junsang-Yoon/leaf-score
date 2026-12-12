#pragma once
class CapacitiveSensor {public: long value=0; CapacitiveSensor(int,int){} void set_CS_Timeout_Millis(int){} long capacitiveSensorRaw(int){return value;} };
