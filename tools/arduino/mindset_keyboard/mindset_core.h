// The part of the replacement keyboard that needs no hardware, so that it can be tested on a PC.
// What it sends was read from the keyboard's own program (kbd_v3.0) and from the program
// of the chip that receives it. See docs/replacement-keyboard.md.
#pragma once
#include <stdint.h>

// ---- Codes of the Mindset's keys: like those of an IBM PC, with some of its own
enum : uint8_t {
  KEY_NONE = 0, KEY_CAPS = 0x3A, KEY_PAUSE = 0x55, KEY_START = 0x54, KEY_CONFIG = 0x56, KEY_RESET = 0x57, KEY_BREAK = 0x58,
  KEY_SCROLL = 0x46, KEY_RELEASED = 0x80, POWER_ON = 0x70, POWER_OFF = 0x7E, MOUSE_HEAD = 0x60
};

// ---- PS/2 scan codes (set 2) to the Mindset's. Change these to move a key.
struct KeyPair { uint8_t ps2, mindset; };
const KeyPair PLAIN_KEYS[] = {
  {0x76, 0x01}, {0x16, 0x02}, {0x1E, 0x03}, {0x26, 0x04}, {0x25, 0x05}, {0x2E, 0x06}, {0x36, 0x07}, {0x3D, 0x08},   // Esc 1 2 3 4 5 6 7
  {0x3E, 0x09}, {0x46, 0x0A}, {0x45, 0x0B}, {0x4E, 0x0C}, {0x55, 0x0D}, {0x66, 0x0E}, {0x0D, 0x0F},                 // 8 9 0 - = Backspace Tab
  {0x15, 0x10}, {0x1D, 0x11}, {0x24, 0x12}, {0x2D, 0x13}, {0x2C, 0x14}, {0x35, 0x15}, {0x3C, 0x16}, {0x43, 0x17},   // Q W E R T Y U I
  {0x44, 0x18}, {0x4D, 0x19}, {0x54, 0x1A}, {0x5B, 0x1B}, {0x5A, 0x1C}, {0x14, 0x1D},                               // O P [ ] Return Ctrl
  {0x1C, 0x1E}, {0x1B, 0x1F}, {0x23, 0x20}, {0x2B, 0x21}, {0x34, 0x22}, {0x33, 0x23}, {0x3B, 0x24}, {0x42, 0x25},   // A S D F G H J K
  {0x4B, 0x26}, {0x4C, 0x27}, {0x52, 0x28}, {0x0E, 0x29}, {0x12, 0x2A}, {0x5D, 0x2B},                               // L ; ' ` Shift backslash
  {0x1A, 0x2C}, {0x22, 0x2D}, {0x21, 0x2E}, {0x2A, 0x2F}, {0x32, 0x30}, {0x31, 0x31}, {0x3A, 0x32}, {0x41, 0x33},   // Z X C V B N M ,
  {0x49, 0x34}, {0x4A, 0x35}, {0x59, 0x36}, {0x11, 0x38}, {0x29, 0x39}, {0x58, KEY_CAPS},                           // . / Shift Alt Space Caps
  {0x05, 0x3B}, {0x06, 0x3C}, {0x04, 0x3D}, {0x0C, 0x3E}, {0x03, 0x3F}, {0x0B, 0x40}, {0x83, 0x41}, {0x0A, 0x42},   // F1 to F8
  {0x01, 0x43}, {0x09, 0x44}, {0x78, KEY_START}, {0x07, KEY_BREAK}, {0x7E, KEY_SCROLL}, {0x84, 0x37},               // F9 F10 F11 F12 ScrollLock PrtSc
  {0x77, KEY_CONFIG},                                                                                               // NumLock
  {0x70, 0x0B}, {0x69, 0x02}, {0x72, 0x03}, {0x7A, 0x04}, {0x6B, 0x05}, {0x73, 0x06}, {0x74, 0x07}, {0x6C, 0x08},   // the number pad
  {0x75, 0x09}, {0x7D, 0x0A}, {0x71, 0x34}, {0x7B, 0x0C}
};
const KeyPair EXTENDED_KEYS[] = {                                                // the codes after E0
  {0x11, 0x38}, {0x14, 0x1D}, {0x5A, 0x1C}, {0x4A, 0x35}, {0x7C, 0x37},                                             // Alt Ctrl Enter / PrtSc
  {0x70, 0x52}, {0x71, 0x53}, {0x6C, 0x47}, {0x69, 0x4F}, {0x7D, 0x49}, {0x7A, 0x51},                               // Ins Del Home End PgUp PgDn
  {0x75, 0x48}, {0x72, 0x50}, {0x6B, 0x4B}, {0x74, 0x4D}, {0x7E, KEY_BREAK},                                        // arrows, Ctrl+Pause
  {0x1F, KEY_CONFIG}, {0x27, KEY_RESET}, {0x2F, KEY_RESET}                                                          // Windows left, right, menu key
};
template <int N> uint8_t findKey(const KeyPair (&table)[N], uint8_t code) {
  for (int i = 0; i < N; i++) if (table[i].ps2 == code) return table[i].mindset;
  return KEY_NONE;
}

// ---- One PS/2 plug: a start bit, 8 bits, odd parity, a stop bit
class Ps2Frame {
  uint8_t count = 0, value = 0, parity = 0;
  unsigned long last = 0;
public:
  bool resting(unsigned long us) const { return us - last > 1500; }     // no bit for a while
  // Call it at each falling edge of the clock. True: `out` is a whole byte.
  bool add(bool level, unsigned long us, uint8_t &out) {
    if (us - last > 1500) count = 0;                      // a pause: whatever came before was cut off
    last = us;
    if (count == 0) { if (level) return false; value = parity = 0; count = 1; return false; }
    if (count <= 8) { value >>= 1; if (level) { value |= 0x80; parity ^= 1; } count++; return false; }
    if (count == 9) { parity ^= level; count++; return false; }
    count = 0;
    out = value;
    return level && parity;
  }
};

// ---- What the Mindset sees
class MindsetKeyboard {
  static const uint8_t SIZE = 64;                         // the original has room for 19
  uint8_t queue[SIZE], first = 0, used = 0;
  uint8_t held[16] = {0};                                 // one bit for each key
  uint8_t repeating = 0;
  unsigned long repeatAt = 0, mouseAt = 0;
  bool on = false, report = false, extended = false, released = false;
  uint8_t skip = 0, locks = 0;                            // locks: bit 0 Scroll Lock, bit 2 Caps Lock, as in the PS/2 lights
  int moveX = 0, moveY = 0;
  uint8_t buttons = 0, sentButtons = 0;                   // bit 0 left, bit 1 right

  void put(uint8_t b) { if (used < SIZE) queue[(first + used++) % SIZE] = b; }
  uint8_t room() const { return SIZE - used; }
  static int clamp(int v, int most = 127) { return v > most ? most : v < -most ? -most : v; }

public:
  uint8_t lights() const { return locks; }
  bool isOn() const { return on; }
  uint8_t waiting() const { return used; }
  bool take(uint8_t &b) { if (!used) return false; b = queue[first]; first = (first + 1) % SIZE; used--; return true; }

  // The switch on the keyboard is only a code. The original sends it 19 times, and so do we.
  void power(bool now) {
    first = used = 0; repeating = 0; moveX = moveY = 0; buttons = sentButtons = 0; extended = released = false; skip = locks = 0;
    for (uint8_t &h : held) h = 0;
    on = report = now;                                    // after switching on, it reports the sockets once
    for (uint8_t i = 0; i < 19; i++) put(now ? POWER_ON : POWER_OFF);
  }

  void key(uint8_t code, bool down, unsigned long ms) {
    if (!on || code == KEY_NONE) return;
    uint8_t &h = held[code >> 3], mask = 1 << (code & 7);
    if (down == ((h & mask) != 0)) return;                // PS/2 keyboards repeat by themselves; we do it at the Mindset's own pace
    if (down && room() < 16) return;                      // keep room for the releases: no key may hang
    if (down) h |= mask; else h &= ~mask;
    if (code == KEY_CAPS || code == KEY_SCROLL) {         // on a Mindset these two stay down until they are pressed again
      if (!down) return;
      uint8_t light = code == KEY_CAPS ? 4 : 1;
      locks ^= light;
      put(locks & light ? code : code | KEY_RELEASED);
      return;                                             // and they do not repeat
    }
    put(down ? code : code | KEY_RELEASED);
    if (down) { repeating = code; repeatAt = ms + 510; }
    else if (code == repeating) repeating = 0;
  }
  void releaseAll(unsigned long ms) { for (uint8_t c = 1; c < 128; c++) key(c, false, ms); }

  // A byte from the PS/2 keyboard
  void ps2Key(uint8_t b, unsigned long ms) {
    if (skip) { skip--; return; }
    if (b == 0xE1) { skip = 7; key(KEY_PAUSE, true, ms); key(KEY_PAUSE, false, ms); return; }   // Pause: 8 bytes, and it does not say when it is let go
    if (b == 0xE0) { extended = true; return; }
    if (b == 0xF0) { released = true; return; }
    if (b == 0xAA || b == 0x00 || b == 0xFF) releaseAll(ms);                                    // just plugged in, or it lost something
    else key(extended ? findKey(EXTENDED_KEYS, b) : findKey(PLAIN_KEYS, b), !released, ms);
    extended = released = false;
  }

  // Right and down are positive
  void mouse(int x, int y, uint8_t pressed) {
    if (!on) return;
    moveX = clamp(moveX + x, 400); moveY = clamp(moveY + y, 400);   // a fast mouse must not go on long after it stopped
    buttons = pressed;
  }

  void tick(unsigned long ms) {
    if (!on) return;
    if (repeating && (long)(ms - repeatAt) >= 0) { if (used < 4) put(repeating); repeatAt = ms + 50; }
    if ((long)(ms - mouseAt) < 0 || used > 4) return;     // never in the way of the keys
    if (!moveX && !moveY && buttons == sentButtons && !report) return;
    report = false;
    int x = clamp(moveX), y = clamp(moveY);
    moveX -= x; moveY -= y; sentButtons = buttons;
    // Socket A is empty: both buttons up, FF, FF. The mouse is in socket B. A pressed button is 0.
    put(MOUSE_HEAD | 0x0C | (~buttons & 3)); put(0xFF); put(0xFF); put((uint8_t)x); put((uint8_t)y);
    mouseAt = ms + 20;
  }
};

// ---- The wire to the Mindset. At rest it is high. A byte: low, high, 8 bits with the lowest
// first (1 = low), even parity, then high again. Times in microseconds, as in the original.
class MindsetWire {
  uint16_t bits = 0;
  uint8_t left = 0;
  unsigned long next = 0;
public:
  bool level = true;
  bool sending() const { return left; }
  bool busy(unsigned long us) const { return left || (long)(us - next) < 0; }
  void start(uint8_t b, unsigned long us) {
    uint8_t p = b; p ^= p >> 4; p ^= p >> 2; p ^= p >> 1;
    bits = (uint16_t)b | (uint16_t)(p & 1) << 8;          // then a 0
    left = 11;                                            // edges after this one
    level = false;
    next = us + 142;
  }
  void tick(unsigned long us) {
    if (!left || (long)(us - next) < 0) return;
    left--;
    if (left == 10) { level = true; next += 155; return; }
    level = !(bits & 1);
    bits >>= 1;
    next += left ? 160 : 4000 - 142 - 155 - 9 * 160;      // one byte every 4 ms
  }
};
