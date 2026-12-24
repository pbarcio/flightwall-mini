// New firmware is on trial. It stays once the server has been heard over five minutes, and goes when the server isn't heard for six.
// If it crashes before that, the chip itself starts the old one again. Kept apart from the chip so it can be tested.
#pragma once
#include <stdint.h>

struct Trial {
  static constexpr uint32_t KEEP = 5 * 60000, LOST = 6 * 60000;
  bool on = false;
  uint32_t first = 0, last = 0;                    // when the server was heard, in milliseconds since the start

  bool passed(uint32_t now) {                      // the server is heard right now, and its picture is up
    if (!first) first = now;
    last = now;
    return on && now - first >= KEEP;
  }
  bool failed(uint32_t now) const { return on && now - last > LOST; }
};
