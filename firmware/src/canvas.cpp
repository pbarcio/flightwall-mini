#include "canvas.h"
#include <string.h>
#include "qrcodegen.h"

static const Glyph& glyph(const Font& f, unsigned char c) {
  if (c < f.first || c >= f.first + f.count) c = f.first <= '?' && '?' < f.first + f.count ? '?' : f.first;
  return f.glyphs[c - f.first];
}

// The fonts only have plain letters: any other character (several bytes in UTF-8) becomes one question mark.
static bool rest(unsigned char c) { return (c & 0xC0) == 0x80; }

void Canvas::clear() { memset(px, 0, sizeof px); changed = ~0ull; }

void Canvas::dot(int x, int y, uint16_t color) {
  if (x < 0 || y < 0 || x >= W || y >= H) return;
  px[y][x] = color;
  changed |= 1ull << y;
}

void Canvas::box(int x, int y, int w, int h, uint16_t color) {
  for (int j = y; j < y + h; j++) for (int i = x; i < x + w; i++) dot(i, j, color);
}

int Canvas::width(const char* s, const Font& f) const {
  int w = 0;
  for (; *s; s++) if (!rest(*s)) w += glyph(f, *s).step;
  return w;
}

void Canvas::text(int x, int y, const char* s, const Font& f, uint16_t color, int room) {
  bool cut = width(s, f) > room;
  int end = x + room - (cut ? 3 * glyph(f, '.').step : 0);
  auto draw = [&](unsigned char c) {
    const Glyph& g = glyph(f, c);
    for (int r = 0; r < g.h; r++) for (int i = 0; i < g.w; i++)
      if (f.rows[g.at + r] >> (g.w - 1 - i) & 1) dot(x + g.x + i, y - g.y - g.h + r, color);
    x += g.step;
  };
  for (; *s; s++) {
    if (rest(*s)) continue;
    if (cut && x + glyph(f, *s).step > end) { draw('.'); draw('.'); draw('.'); return; }
    draw(*s);
  }
}

void Canvas::middle(int y, const char* s, const Font& f, uint16_t color, int room) {
  int w = width(s, f);
  text((W - (w < room ? w : room)) / 2, y, s, f, color, room);
}

bool Canvas::qr(const char* s) {
  static uint8_t code[qrcodegen_BUFFER_LEN_FOR_VERSION(3)], work[qrcodegen_BUFFER_LEN_FOR_VERSION(3)];
  if (!qrcodegen_encodeText(s, work, code, qrcodegen_Ecc_LOW, 3, 3, qrcodegen_Mask_AUTO, true)) return false;
  int n = qrcodegen_getSize(code);
  box(0, 0, 64, 64, WHITE);
  for (int y = 0; y < n; y++) for (int x = 0; x < n; x++)
    if (qrcodegen_getModule(code, x, y)) box(3 + x * 2, 3 + y * 2, 2, 2, 0);
  return true;
}
