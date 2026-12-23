#include "feed.h"
#include <string.h>

static uint32_t u32(const uint8_t* p) { return p[0] | p[1] << 8 | p[2] << 16 | (uint32_t)p[3] << 24; }

int Feed::take(const uint8_t* data, size_t n) {
  size_t i = 0;
  while (i < n) {
    if (!kind) {
      head[have++] = data[i++];
      if (have < 3) continue;
      kind = head[0]; length = head[1] | head[2] << 8; done = have = 0;
      if (kind == 'F' && (length < 8 || (length - 8) % 256)) return -1;
      if (length) continue;
    }
    if (kind == 'F' && done >= 8) {
      size_t at = (done - 8) % 256, some = 256 - at;
      if (some > n - i) some = n - i;
      memcpy((uint8_t*)canvas.px[row] + at, data + i, some);
      i += some; done += some;
      if (at + some == 256) {
        canvas.changed |= 1ull << row;
        if (done < length) do row++; while (!(mask >> row & 1));
      }
    } else if (done < length) {
      if (done < sizeof small) small[done] = data[i];
      i++; done++;
      if (kind == 'F' && done == 8) {
        mask = u32(small) | (uint64_t)u32(small + 4) << 32;
        if (__builtin_popcountll(mask) * 256 + 8 != length) return -1;
        row = mask ? __builtin_ctzll(mask) : 0;
      }
    }
    if (done == length && finish()) return i;
  }
  return i;
}

bool Feed::finish() {
  uint8_t k = kind;
  kind = 0;
  if (k == 'F') { pictures++; return true; }
  if (k == 'T' && length == 8) { epoch = u32(small); zone = (int32_t)u32(small + 4); gotTime = true; }
  if (k == 'L' && length == 1) { light = small[0] > 100 ? 100 : small[0]; gotLight = true; }
  if (k == 'U' && length < sizeof offer) { memcpy(offer, small, length); offer[length] = 0; gotOffer = true; }
  return false;
}
