#include "panel.h"
#include <Arduino.h>
#include <ESP32-HUB75-MatrixPanel-I2S-DMA.h>

// Pins of the 75EX1 connector on the Huidu HD-WF2 (from mrcodetastic/HD-WF1-WF2-LED-MatrixPanel-DMA).
static const HUB75_I2S_CFG::i2s_pins PINS = {2, 6, 10, 3, 7, 11, 39, 38, 37, 36, 21, 33, 35, 34};  // R1 G1 B1 R2 G2 B2 A B C D E LAT OE CLK
constexpr int BRIGHTEST = 128;   // of 255. Half is bright indoors and keeps the power supply comfortable.

static MatrixPanel_I2S_DMA* panel;
static uint64_t waiting[2];      // rows each of the two buffers still has to get
static int back = 0, light = -1;
static uint32_t flipped = 0;

bool panelStart() {
  HUB75_I2S_CFG cfg(W, H, 1, PINS);
  cfg.double_buff = true;
  // "20M" is really 23 MHz on this chip: red then came one LED too late on a few rows of the real panel (2026-12-23).
  cfg.i2sspeed = HUB75_I2S_CFG::HZ_16M;
  cfg.min_refresh_rate = 90;
  cfg.latch_blanking = 4;
  cfg.clkphase = false;
  panel = new MatrixPanel_I2S_DMA(cfg);
  waiting[0] = waiting[1] = ~0ull;
  return panel->begin();
}

void panelShow(Canvas& c) {
  if (!c.changed) return;
  waiting[0] |= c.changed; waiting[1] |= c.changed;
  c.changed = 0;
  // the panel finishes the picture it is on before it switches; don't draw into it until then
  while (millis() - flipped < 12) delay(1);
  for (int y = 0; y < H; y++) if (waiting[back] >> y & 1) for (int x = 0; x < W; x++) {
    uint16_t p = c.px[y][x];
    uint8_t r = p >> 11, g = p >> 5 & 63, b = p & 31;
    panel->drawPixelRGB888(x, y, r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2);
  }
  waiting[back] = 0;
  panel->flipDMABuffer();
  back ^= 1;
  flipped = millis();
}

void panelLight(int percent) {
  int v = percent <= 0 ? 0 : max(2, percent * BRIGHTEST / 100);
  if (v == light) return;
  light = v;
  panel->setBrightness8(v);
}
