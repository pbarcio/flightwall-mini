// The picture the wall is showing: 128x64, RGB565. Plain C++, so it can be tested without the wall.
#pragma once
#include <stdint.h>
#include "fonts.h"

constexpr int W = 128, H = 64;

constexpr uint16_t rgb(int r, int g, int b) { return (r & 0xF8) << 8 | (g & 0xFC) << 3 | b >> 3; }
constexpr uint16_t WHITE = rgb(255, 255, 255), SOFT = rgb(176, 184, 196), DIM = rgb(92, 100, 116), FAINT = rgb(30, 34, 42), AMBER = rgb(255, 170, 20), RED = rgb(255, 62, 50), GREEN = rgb(60, 225, 110);

struct Canvas {
  uint16_t px[H][W];
  uint64_t changed = ~0ull;  // one bit a row, bit 0 = the top row

  void clear();
  void dot(int x, int y, uint16_t color);
  void box(int x, int y, int w, int h, uint16_t color);
  int width(const char* s, const Font& f) const;
  // y is the baseline. Text too long for `room` ends in dots.
  void text(int x, int y, const char* s, const Font& f, uint16_t color, int room = W);
  void middle(int y, const char* s, const Font& f, uint16_t color, int room = W - 4);
  bool qr(const char* s);  // a code of 58 dots on a white square at the left
};
