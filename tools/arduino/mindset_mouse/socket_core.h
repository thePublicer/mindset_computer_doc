// What the socket on a Mindset keyboard gets to see from a mouse. Nothing here depends on the Arduino.
#pragma once
#include <stdint.h>

class SocketMouse {
public:
  // What to put on the six wires, for each state of the two selecting wires (bit 0 = SHL, bit 1 = SXY):
  // X low, X high, Y low, Y high. Bits 0 to 3 are Q0 to Q3, bits 4 and 5 the buttons (0 = pressed)
  struct Answer { uint8_t wires[4]; };

  // Movement since the last call: right and down are positive
  void move(int x, int y, bool left, bool right) {
    restX = clamp(restX + x, 255); restY = clamp(restY + y, 255);     // a fast mouse must not go on long after it stopped
    buttons = (left ? 0 : 1) | (right ? 0 : 2);
  }

  // The answer for the next reading. The movement is kept until taken() says that it was read
  Answer next() {
    x = clamp(restX, 127); y = clamp(restY, 127);
    // The keyboard takes a reading for a joystick or an empty socket, and ignores it, if nothing changed since the
    // last one and both hex digits of each byte are the same, like FF. So send 0 instead, and the movement next time
    if (x == lastX && y == lastY && buttons == lastButtons && sameDigits(x) && sameDigits(y)) x = y = 0;
    uint8_t b = buttons << 4, ux = (uint8_t)x, uy = (uint8_t)y;
    return Answer{{(uint8_t)(b | (ux & 15)), (uint8_t)(b | ux >> 4), (uint8_t)(b | (uy & 15)), (uint8_t)(b | uy >> 4)}};
  }

  // The answer of the latest next() was read
  void taken() { restX -= x; restY -= y; lastX = x; lastY = y; lastButtons = buttons; }

private:
  int restX = 0, restY = 0, x = 0, y = 0, lastX = 0, lastY = 0;
  uint8_t buttons = 3, lastButtons = 3;
  static int clamp(int v, int most) { return v > most ? most : v < -most ? -most : v; }
  static bool sameDigits(int v) { return ((uint8_t)v & 15) == (uint8_t)v >> 4; }
};
