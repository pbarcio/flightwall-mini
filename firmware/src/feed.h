// Reads what the server sends. The stream is a row of messages: one letter, a length (2 bytes, low byte first), then that many bytes.
//   F  picture: 8 bytes saying which rows changed (bit 0 = top row), then 256 bytes (RGB565) for each of those rows
//   T  time: seconds since 1970 (4 bytes) and seconds to add for local time (4 bytes, signed)
//   L  brightness: 1 byte, 0 to 100
//   U  newest firmware: "version sha256 size"
// Letters the wall doesn't know are skipped, so the server can learn new ones first.
#pragma once
#include <stddef.h>
#include "canvas.h"

struct Feed {
  Canvas& canvas;
  uint32_t pictures = 0;     // how many whole pictures came in
  uint32_t epoch = 0;
  int32_t zone = 0;
  uint8_t light = 70;
  char offer[112] = "";
  bool gotTime = false, gotLight = false, gotOffer = false;  // the reader sets these back

  explicit Feed(Canvas& c) : canvas(c) {}
  void restart() { have = 0; kind = 0; }
  // Takes bytes as they come. Stops after a whole picture so it can be shown; gives back how many bytes it used, or -1 when the stream makes no sense.
  int take(const uint8_t* data, size_t n);

 private:
  uint8_t head[3], small[111], kind = 0;
  uint16_t length = 0, done = 0, have = 0;
  uint64_t mask = 0;
  int row = 0;
  bool finish();
};
