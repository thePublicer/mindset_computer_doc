// A PS/2 mouse for the mouse socket of a Mindset keyboard.
// For an Arduino Nano or Uno (ATmega328P, 5 V, 16 MHz). Wiring and first tests: docs/mouse-and-joystick.md
//
//   A0 to A3  Q0 to Q3 (socket 3, 4, 9, 5)       D3  PS/2 clock
//   A4, A5    buttons (socket 1, 2)              D4  PS/2 data
//   D2        HC  (socket 15)                    D13 the light on the board: a mouse answers
//   D8        SHL (socket 14)
//   D9        SXY (socket 13)
//
// Every 20 ms the keyboard raises HC and reads four half bytes. SHL and SXY choose which. It waits only about 3 us for
// each, so nothing else may happen during that time. The mouse is therefore never allowed to send on its own ("remote
// mode"): it is asked right after a reading, when the next one is almost 20 ms away.
#include "socket_core.h"

const uint8_t HC = 2, CLOCK = 3, DATA = 4, SHL = 8, SXY = 9, LIGHT = 13;
const uint8_t RESOLUTION = 2;           // steps per mm: 0 = 1, 1 = 2, 2 = 4, 3 = 8. More makes the pointer faster

SocketMouse mouse;
volatile uint8_t wires[4] = {0x30, 0x30, 0x30, 0x30};
volatile bool wasRead = false;

ISR(INT0_vect) {                        // HC went high
  for (uint8_t n = 255; n && (PIND & (1 << 2)); n--) PORTC = wires[PINB & 3];     // ends by itself if HC hangs
  wasRead = true;
}

// Time in steps of 4 us. micros() cannot be used, because its interrupt would get in the way
uint16_t started;
bool late(uint32_t us) { return (uint16_t)(TCNT1 - started) > us / 4; }

const uint16_t MOST = 16000;            // us for one talk with the mouse. The next reading comes after 18800 at the earliest

void release(uint8_t pin) { pinMode(pin, INPUT_PULLUP); }
void pull(uint8_t pin) { digitalWrite(pin, LOW); pinMode(pin, OUTPUT); }
bool waitFor(uint8_t pin, uint8_t level) { while (digitalRead(pin) != level) if (late(MOST)) return false; return true; }
bool falling() { return waitFor(CLOCK, HIGH) && waitFor(CLOCK, LOW); }

int ps2Read() {                         // -1 = nothing came, or it was wrong
  uint16_t frame = 0;
  for (uint8_t i = 0; i < 11; i++) { if (!falling()) return -1; if (digitalRead(DATA)) frame |= 1 << i; }
  uint8_t ones = 0;
  for (uint8_t i = 1; i < 10; i++) ones += frame >> i & 1;
  return (frame & 1) || !(frame & 1 << 10) || !(ones & 1) ? -1 : frame >> 1 & 255;
}

bool ps2Tell(uint8_t value) {           // true = the mouse answered FA
  pull(CLOCK); delayMicroseconds(120); pull(DATA); release(CLOCK);
  uint8_t ones = 0;
  bool good = true;
  for (uint8_t i = 0; i < 9 && good; i++) {
    good = falling();
    bool one = i < 8 ? value >> i & 1 : !(ones & 1);
    ones += one;
    if (one) release(DATA); else pull(DATA);
  }
  good = good && falling();             // the stop bit
  release(DATA);
  good = good && falling() && waitFor(CLOCK, HIGH) && waitFor(DATA, HIGH);         // the mouse confirms
  return good && ps2Read() == 0xFA;
}

void show() {                           // the answer for the next reading, unless that has already begun
  SocketMouse::Answer a = mouse.next();
  noInterrupts();
  for (uint8_t i = 0; i < 4; i++) wires[i] = a.wires[i];
  interrupts();
}

void askMouse() {
  static const uint8_t SETUP[] = {0xF0, 0xE8, RESOLUTION};    // only answer when asked; resolution
  static uint8_t step = 0;
  bool good;
  if (step < sizeof SETUP) { good = ps2Tell(SETUP[step]); step++; }
  else {
    int b = -1, x = -1, y = -1;
    good = ps2Tell(0xEB) && (b = ps2Read()) >= 0 && (x = ps2Read()) >= 0 && (y = ps2Read()) >= 0 && (b & 8);
    if (good) {
      if (b & 0x10) x -= 256;
      if (b & 0x20) y -= 256;
      if (b & 0x40) x = b & 0x10 ? -255 : 255;                // it moved more than fits
      if (b & 0x80) y = b & 0x20 ? -255 : 255;
      mouse.move(x, -y, b & 1, b & 2);                        // PS/2 counts up, a Mindset down
    }
  }
  if (!good) { step = 0; release(CLOCK); release(DATA); mouse.move(0, 0, false, false); }     // start again: perhaps it was plugged in just now
  digitalWrite(LIGHT, good && step == sizeof SETUP);
}

void setup() {
  PORTC = 0x3F; DDRC = 0x3F;            // the six wires: nothing pressed, no movement
  PORTC = 0x30;
  pinMode(HC, INPUT_PULLUP); pinMode(SHL, INPUT_PULLUP); pinMode(SXY, INPUT_PULLUP); pinMode(LIGHT, OUTPUT);
  release(CLOCK); release(DATA);
  TIMSK0 = 0;                           // no interrupts but ours
  TCCR1A = 0; TCCR1B = 3;               // timer 1 counts every 4 us
  EICRA = 3; EIFR = 1; EIMSK = 1;       // INT0 when HC goes high
}

void loop() {
  started = TCNT1;
  while (!wasRead && !late(100000)) {}  // without a keyboard, ask ten times per second: then the light can be tried
  started = TCNT1;
  if (wasRead) { wasRead = false; mouse.taken(); show(); }    // at once, so that nothing is counted twice
  askMouse();
  if (!wasRead) show();
}
