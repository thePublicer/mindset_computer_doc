// Runs tools/arduino/mindset_keyboard on a PC: pretends to be the Arduino, a PS/2 keyboard and a PS/2 mouse.
// Input, one per line:  <time in us> K <hex bytes>  |  M <hex bytes>  |  S <0 or 1: the switch>  |  P <0 or 1: a mouse is plugged in>
// Output: every change of the wire to the Mindset, "<time in us> <level>", and "mouse <hex byte>" or "keyboard <hex byte>" for what they were told.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <map>
#include <sstream>
#include <iostream>
#include <string>
#include <vector>
#define HIGH 1
#define LOW 0
#define INPUT_PULLUP 2
#define OUTPUT 1
#define FALLING 2
static unsigned long now_us = 0;
static int mode_[20], latch[20], device[20];        // device: 0 = the other side pulls the wire down
static void (*isr[20])();
static int wireLevel = -1;
static int level(int p) { return (mode_[p] == OUTPUT && !latch[p]) || !device[p] ? 0 : 1; }
static void show() { int l = mode_[7] == OUTPUT ? latch[7] : 1; if (l != wireLevel) { printf("%lu %d\n", now_us, l); wireLevel = l; } }
static void change(int p, int &what, int value) {
  int before = level(p); what = value;
  if (before && !level(p) && isr[p]) isr[p]();
  if (p == 7) show();
}
static unsigned long micros() { return now_us; }
static unsigned long millis() { return now_us / 1000; }
static void pinMode(int p, int m) { change(p, mode_[p], m); }
static void digitalWrite(int p, int v) { change(p, latch[p], v); }
static int digitalRead(int p) { return level(p); }
static void attachInterrupt(int p, void (*f)(), int) { isr[p] = f; }
static int digitalPinToInterrupt(int p) { return p; }
static void noInterrupts() {}
static void interrupts() {}
static void advance(unsigned long us);
static void delayMicroseconds(unsigned us) { advance(us); }
// Arduino.h has these macros, too: a name that collides with one must fail here as well
#define bit(b) (1UL << (b))
#define sq(x) ((x)*(x))
#define lowByte(w) ((uint8_t)((w) & 0xff))
#define abs(x) ((x)>0?(x):-(x))
#define round(x) ((x)>=0?(long)((x)+0.5):(long)((x)-0.5))
#define min(a,b) ((a)<(b)?(a):(b))
#define max(a,b) ((a)>(b)?(a):(b))
#include "../arduino/mindset_keyboard/mindset_keyboard.ino"
#undef bit

// One end of a PS/2 cable: 80 us for each bit, or slower and faster
struct Device {
  int clock, data; unsigned long period; bool isMouse, there;
  std::deque<int> bytes; unsigned long at = 0; int step = -1; unsigned frame = 0;
  int host = -1; unsigned told = 0; unsigned long low = 0;
  Device(int c, int d, unsigned long p, bool m, bool t) : clock(c), data(d), period(p), isMouse(m), there(t) {}
  void tick() {
    if (!there) return;
    if (step < 0 && host < 0) {                            // is somebody telling us something?
      if (mode_[clock] == OUTPUT) { if (!low) low = now_us; return; }
      if (low) { if (now_us - low >= 100 && !level(data)) { host = 0; told = 0; at = now_us + 200; } low = 0; }
    }
    if (now_us < at) return;
    if (host >= 0) {
      at = now_us + period / 2;
      int bit = host / 2;
      if (host % 2 == 0) { if (bit == 10) change(data, device[data], 0); change(clock, device[clock], 0); }
      else {
        device[clock] = 1;
        if (bit < 10) told |= level(data) << bit;                     // reads the data at the rising edge
        else { device[data] = 1; host = -1; at = now_us + 500;
          int b = told & 255, ones = __builtin_popcount(told & 511);
          printf("%s %02X%s\n", isMouse ? "mouse" : "keyboard", b, (ones & 1) && (told & 512) ? "" : " BAD");
          bytes.push_back(0xFA); return; }
      }
      host++; return;
    }
    if (step < 0) {
      if (bytes.empty() || mode_[clock] == OUTPUT) return;
      int b = bytes.front(); bytes.pop_front();
      frame = b << 1 | (~__builtin_popcount(b) & 1) << 9 | 1 << 10; step = 0;
    }
    at = now_us + period / 2;
    if (step % 2 == 0) { device[data] = frame >> (step / 2) & 1; at = now_us + period / 4; step++; return; }
    if (level(clock)) { change(clock, device[clock], 0); return; }
    device[clock] = 1; step++;
    if (step == 22) { step = -1; device[data] = 1; at = now_us + 1000; }
  }
};
static Device kb{2, 4, 80, false, true}, ms{3, 5, 66, true, false};
static void advance(unsigned long us) { while (us--) { now_us++; kb.tick(); ms.tick(); } }

int main(int argc, char **argv) {
  unsigned long loopTime = argc > 1 ? atol(argv[1]) : 40, end = 0;    // how long one round of loop() takes
  for (int i = 0; i < 20; i++) { mode_[i] = 0; latch[i] = 0; device[i] = 1; }
  std::multimap<unsigned long, std::string> events; std::string line;
  while (std::getline(std::cin, line)) { unsigned long t; std::string rest; std::istringstream s(line); if (s >> t && std::getline(s, rest)) { events.insert({t, rest}); if (t > end) end = t; } }
  setup();
  auto e = events.begin();
  while (now_us < end + 400000) {
    while (e != events.end() && e->first <= now_us) {
      std::istringstream s(e->second); std::string what; s >> what >> std::hex; int v; std::vector<int> b; while (s >> v) b.push_back(v);
      if (what == "K") kb.bytes.insert(kb.bytes.end(), b.begin(), b.end());
      if (what == "M") ms.bytes.insert(ms.bytes.end(), b.begin(), b.end());
      if (what == "S") device[6] = !b[0];
      if (what == "P") ms.there = b[0];
      ++e;
    }
    loop();
    advance(loopTime);
  }
}
