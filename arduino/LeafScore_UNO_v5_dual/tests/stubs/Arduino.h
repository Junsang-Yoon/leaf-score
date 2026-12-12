#pragma once
#include <cstdint>
#include <string>
#include <deque>
#include <sstream>
#include <cstring>
using byte=uint8_t;
#define HIGH 1
#define LOW 0
#define INPUT_PULLUP 2
#define OUTPUT 3
#define A0 14
#define A1 15
#define F(x) x
extern uint32_t testTime;
extern int pinValues[32];
inline uint32_t millis(){return testTime;}
inline void delay(unsigned long n){testTime+=n;}
inline int digitalRead(byte n){return pinValues[n];}
inline void digitalWrite(byte n,int v){pinValues[n]=v;}
inline void pinMode(byte,int){}
struct FakeSerial {
 std::deque<char> input; std::string output;
 void begin(int){} int available(){return input.size();}
 int read(){char x=input.front();input.pop_front();return x;}
 void push(const std::string&s){for(char x:s)input.push_back(x);}
 template<class T> void print(T v){std::ostringstream ss;ss<<v;output+=ss.str();}
 void print(uint8_t v){print((unsigned)v);}
 template<class T> void println(T v){print(v);output+='\n';}
};
extern FakeSerial Serial;
