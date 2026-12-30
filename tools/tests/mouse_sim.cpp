// Runs tools/arduino/mindset_mouse on a PC: pretends to be the Arduino, a PS/2 mouse, and the keyboard that reads the socket.
// The keyboard's times are those of the original program (kbd_v3.0), measured in an emulator.
// Input, one per line:  <time in ms> X <right> | Y <down> | B <buttons: 1 left, 2 right> | P <0 or 1: the mouse is plugged in> | K <0 or 1: a keyboard reads the socket> | E end
// Argument: how long the mouse takes for a bit, in us.
// Output for each reading: "= <x low> <x high> <y low> <y high> <buttons> <ms>", "mouse <hex byte>" for what the mouse was told, "light <0 or 1> <ms>".
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <map>
#include <sstream>
#include <iostream>
#include <string>
#define HIGH 1
#define LOW 0
#define INPUT_PULLUP 2
#define OUTPUT 1
static double now_us = 0;
static int mode_[20], latch[20], device[20], lightWas = 0;
static bool allowed = true, inside = false, pending = false;
static void advance(double us);
static int level(int p) { return (mode_[p] == OUTPUT && !latch[p]) || !device[p] ? 0 : 1; }
static void light() { int l = latch[13]; if (l != lightWas) { printf("light %d %.1f\n", l, now_us / 1000); lightWas = l; } }
static void pinMode(int p, int m) { advance(4); mode_[p] = m; }
static void digitalWrite(int p, int v) { advance(4); latch[p] = v; if (p == 13) light(); }
static int digitalRead(int p) { advance(4); return level(p); }
static void delayMicroseconds(unsigned us) { advance(us); }
static uint8_t PORTC, DDRC, TIMSK0, TCCR1A, TCCR1B, EICRA, EIFR, EIMSK;
static struct { operator uint8_t() { advance(0.5); return device[2] << 2; } } PIND;                       // together about one round of the loop
static struct { operator uint8_t() { uint8_t v = device[8] | device[9] << 1; advance(0.7); return v; } } PINB;   // the wires change this long after it looked
static struct { operator uint16_t() { advance(0.5); return (uint16_t)(unsigned long)(now_us / 4); } } TCNT1;
#define ISR(name) static void name()
static void INT0_vect();
static void fire() { if (pending && allowed && !inside && EIMSK) { pending = false; inside = true; advance(3); INT0_vect(); advance(1); inside = false; } }
static void noInterrupts() { allowed = false; }
static void interrupts() { allowed = true; fire(); }
#include "../arduino/mindset_mouse/mindset_mouse.ino"

static struct Mouse {                                         // the other end of the PS/2 cable, only as a slave: it never talks unasked
  double at = 0, low = 0, half = 40; bool there = true, remote = false, value = false;
  int host = -1, step = -1; unsigned told = 0, frame = 0, buttons = 0; int x = 0, y = 0;
  std::deque<int> bytes;
  int part(int &v) { int p = v > 255 ? 255 : v < -255 ? -255 : v; v -= p; return p; }
  void off() { device[3] = device[4] = 1; host = step = -1; bytes.clear(); remote = value = false; }
  void order(int b) {
    printf("mouse %02X\n", b);
    bytes.push_back(0xFA);
    if (value) { value = false; return; }
    if (b == 0xF0) remote = true;
    if (b == 0xE8) value = true;
    if (b == 0xEB) { int dx = part(x), dy = -part(y); bytes.push_back(8 | buttons | (dx < 0) << 4 | (dy < 0) << 5); bytes.push_back(dx & 255); bytes.push_back(dy & 255); }
  }
  void tick() {
    if (!there) return;
    if (step < 0 && host < 0) {
      if (mode_[3] == OUTPUT) { if (!low) low = now_us; return; }
      if (low) { if (now_us - low >= 100 && !level(4)) { host = 0; told = 0; at = now_us + 600; } low = 0; }
    }
    if (now_us < at) return;
    at = now_us + half;
    if (host >= 0) {
      int n = host / 2;
      if (host % 2 == 0) { if (n == 10) device[4] = 0; device[3] = 0; }
      else {
        device[3] = 1;
        if (n < 10) told |= level(4) << n;
        else { device[4] = 1; host = -1; at = now_us + 300;
          if (!((__builtin_popcount(told & 511) & 1) && (told & 512))) printf("mouse BAD\n"); else order(told & 255);
          return; }
      }
      host++; return;
    }
    if (step < 0) {
      if (bytes.empty()) return;
      int b = bytes.front(); bytes.pop_front();
      frame = b << 1 | (~__builtin_popcount(b) & 1) << 9 | 1 << 10; step = 0; device[4] = 0; at = now_us + half / 2; return;
    }
    if (step % 2 == 0) device[3] = 0;                         // the data changes while the clock is high
    else { device[3] = 1; if (step == 21) { step = -1; at = now_us + 200; return; } device[4] = frame >> (step / 2 + 1) & 1; }
    step++;
  }
} ps2;

static struct Keyboard {
  bool there = false; int gap = 0, step = 0; double begin = 0; uint8_t got[5] = {};
  void tick() {
    // us after HC, what: 1 to 5 = read, the others set SXY and SHL. The chip looks 2.5 us after it changed them, at the earliest
    static const struct { double us; int what; } PLAN[] = {{0, 100}, {10, 1}, {25, 101}, {27.5, 2}, {50, 111}, {52.5, 3}, {70, 110}, {72.5, 4}, {102.5, 5}, {127.5, 0}};
    static const double GAPS[] = {20200, 21300, 19100, 18800, 21900};
    if (!there && !step) { begin = now_us; return; }
    if (now_us < begin + PLAN[step].us) return;
    int w = PLAN[step++].what;                                // first the step: the program may run while this one waits
    if (w > 0 && w < 6) got[w - 1] = PORTC & DDRC;
    else { device[2] = w >= 100; device[9] = w / 10 % 10; device[8] = w % 10; }
    if (w == 0) { step = 0; begin += GAPS[gap++ % 5];
      printf("= %02X %02X %02X %02X %02X %.1f\n", got[0], got[1], got[3], got[2], got[4], now_us / 1000); }
    if (w == 100) { pending = true; fire(); }
  }
} keyboard;

static std::multimap<double, std::string> events;
static void advance(double us) {
  for (double end = now_us + us; now_us < end;) {
    now_us += 0.1;
    while (!events.empty() && events.begin()->first * 1000 <= now_us) {
      std::istringstream s(events.begin()->second); events.erase(events.begin()); char w; int v = 0; s >> w >> v;
      if (w == 'X') ps2.x += v;
      if (w == 'Y') ps2.y += v;
      if (w == 'B') ps2.buttons = v;
      if (w == 'P') { ps2.off(); ps2.there = v; }
      if (w == 'K') { if (!v) { device[2] = device[8] = device[9] = 1; } else { device[2] = device[8] = device[9] = 0; } keyboard.there = v; }
      if (w == 'E') exit(0);
    }
    ps2.tick(); keyboard.tick();
  }
}

int main(int argc, char **argv) {
  if (argc > 1) ps2.half = atof(argv[1]) / 2;
  for (int i = 0; i < 20; i++) device[i] = 1;
  std::string line;
  while (std::getline(std::cin, line)) { double t; std::string rest; std::istringstream s(line); if (s >> t && std::getline(s, rest)) events.insert({t, rest}); }
  setup();
  for (;;) { loop(); advance(5); }
}
