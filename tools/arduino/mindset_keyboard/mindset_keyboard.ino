// A PS/2 keyboard and mouse for the 1984 Mindset, with an Arduino Nano or Uno (5 V, ATmega328P).
// Wiring, parts and warnings: docs/replacement-keyboard.md. Read them before you connect anything.
// Nobody has tried this on a real Mindset yet.
#include "mindset_core.h"

const uint8_t KEYBOARD_CLOCK = 2, MOUSE_CLOCK = 3;        // these two need pins with interrupts
const uint8_t KEYBOARD_DATA = 4, MOUSE_DATA = 5;
const uint8_t POWER_SWITCH = 6;                           // to ground = on
const uint8_t MINDSET_DATA = 7;                           // through 330 ohms to the Mindset

struct Port {
  uint8_t clockPin, dataPin;
  Ps2Frame frame;
  volatile uint8_t buffer[16], head = 0, tail = 0;
  volatile uint8_t sending = 0;                           // bits still to send to the mouse
  volatile uint16_t out = 0;
  Port(uint8_t c, uint8_t d) : clockPin(c), dataPin(d) {}

  void edge() {
    if (sending) {                                        // the mouse gives the clock, we change the data
      if (--sending == 0) return;                         // its answer: "received"
      if (out & 1) pinMode(dataPin, INPUT_PULLUP);
      else { pinMode(dataPin, OUTPUT); digitalWrite(dataPin, LOW); }
      out >>= 1;
      return;
    }
    uint8_t b, h = (head + 1) % 16;
    if (frame.add(digitalRead(dataPin), micros(), b) && h != tail) { buffer[head] = b; head = h; }
  }
  bool resting() const { return head == tail && !sending && frame.resting(micros()); }
  bool read(uint8_t &b) {
    if (head == tail) return false;
    b = buffer[tail]; tail = (tail + 1) % 16;
    return true;
  }
  void send(uint8_t b) {
    uint8_t p = b; p ^= p >> 4; p ^= p >> 2; p ^= p >> 1;
    noInterrupts();
    out = (uint16_t)b | (uint16_t)(~p & 1) << 8 | 0x200;  // 8 bits, odd parity, stop
    sending = 0;
    interrupts();
    pinMode(clockPin, OUTPUT); digitalWrite(clockPin, LOW);
    delayMicroseconds(110);
    pinMode(dataPin, OUTPUT); digitalWrite(dataPin, LOW);
    sending = 11;
    pinMode(clockPin, INPUT_PULLUP);
  }
  void giveUp() { sending = 0; pinMode(dataPin, INPUT_PULLUP); pinMode(clockPin, INPUT_PULLUP); }
};

Port keys(KEYBOARD_CLOCK, KEYBOARD_DATA), mouse(MOUSE_CLOCK, MOUSE_DATA);
MindsetKeyboard keyboard;
MindsetWire wire;
bool mouseReady = false;
unsigned long askedMouse = 0;
uint8_t shownLights = 0;
unsigned long lightsAt = 0;
uint8_t packet[3], have = 0;
unsigned long packetAt = 0;
bool switchState = false, switchSeen = false;
unsigned long switchAt = 0;

void keysEdge() { keys.edge(); }
void mouseEdge() { mouse.edge(); }

void readMouse(unsigned long ms) {
  uint8_t b;
  while (mouse.read(b)) {
    if (!mouseReady) { if (b == 0xFA) { mouseReady = true; have = 0; } continue; }
    if (ms - packetAt > 25) have = 0;                     // a new packet
    packetAt = ms;
    if (have == 0 && b == 0xAA) { mouseReady = false; askedMouse = ms; continue; }   // plugged in again
    if (have == 0 && !(b & 8)) continue;                  // not the start of a packet
    packet[have++] = b;
    if (have < 3) continue;
    have = 0;
    int x = packet[1] - (packet[0] & 0x10 ? 256 : 0), y = packet[2] - (packet[0] & 0x20 ? 256 : 0);
    if (!(packet[0] & 0xC0)) keyboard.mouse(x, -y, packet[0] & 3);
  }
  // Not while a byte is on its way to the Mindset: this takes too long
  if (!mouseReady && ms - askedMouse > 1000 && !wire.sending()) { askedMouse = ms; mouse.giveUp(); mouse.send(0xF4); }
}

// Caps Lock and Scroll Lock: ED and the lights, each answered by FA
void showLights(unsigned long ms) {
  static bool second = false;
  if (ms - lightsAt < 30) return;
  if (keys.sending) { keys.giveUp(); second = false; return; }        // no answer: a keyboard that does not listen, or none at all
  if (!second && keyboard.lights() == shownLights) return;
  if (!keys.resting() || wire.sending()) return;
  if (!second) shownLights = keyboard.lights();
  keys.send(second ? shownLights : 0xED);
  second = !second;
  lightsAt = ms;
}

void setup() {
  digitalWrite(MINDSET_DATA, HIGH);                       // at rest, before it becomes an output
  pinMode(MINDSET_DATA, OUTPUT);
  pinMode(POWER_SWITCH, INPUT_PULLUP);
  keys.giveUp();                                          // makes the PS/2 pins inputs
  mouse.giveUp();
  attachInterrupt(digitalPinToInterrupt(KEYBOARD_CLOCK), keysEdge, FALLING);
  attachInterrupt(digitalPinToInterrupt(MOUSE_CLOCK), mouseEdge, FALLING);
}

void loop() {
  unsigned long us = micros(), ms = millis();
  wire.tick(us);
  digitalWrite(MINDSET_DATA, wire.level);

  bool now = digitalRead(POWER_SWITCH) == LOW;
  if (now != switchSeen) { switchSeen = now; switchAt = ms; }
  if (now != switchState && ms - switchAt > 50) { switchState = now; keyboard.power(now); }

  uint8_t b;
  if (keys.read(b)) keyboard.ps2Key(b, ms);
  readMouse(ms);
  showLights(ms);
  keyboard.tick(ms);
  us = micros();
  if (!wire.busy(us) && keyboard.take(b)) { wire.start(b, us); digitalWrite(MINDSET_DATA, LOW); }
}
