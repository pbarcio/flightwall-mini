#include "screens.h"
#include <stdio.h>

void screenSetup(Canvas& c, const char* network, const char* code, const char* title) {
  char s[64];
  snprintf(s, sizeof s, "WIFI:T:WPA;S:%s;P:%s;;", network, code);
  c.clear();
  c.qr(s);
  c.text(68, 12, title, SMALL, AMBER, 60);
  c.text(68, 23, "Scan me", LIGHT, SOFT, 60);
  c.text(68, 33, "or join", LIGHT, SOFT, 60);
  c.text(68, 47, network, SMALL, WHITE, 60);
  c.text(68, 59, code, SMALL, WHITE, 60);
}

void screenPhone(Canvas& c, const char* address, bool reading) {
  char s[64];
  snprintf(s, sizeof s, "http://%s", address);
  c.clear();
  c.qr(s);
  c.text(68, 12, reading ? "Page open" : "Phone is in", SMALL, GREEN, 60);
  c.text(68, 23, reading ? "Pick your" : "Page opens", LIGHT, SOFT, 60);
  c.text(68, 33, reading ? "Wi-Fi there" : "by itself.", LIGHT, SOFT, 60);
  c.text(68, 47, reading ? "Lost it?" : "If not, scan", LIGHT, SOFT, 60);
  c.text(68, 59, address, SMALL, WHITE, 60);
}

void screenNote(Canvas& c, const char* title, const char* line1, const char* line2, uint16_t color) {
  c.clear();
  c.middle(22, title, SEMI, color);
  c.middle(39, line1, SMALL, WHITE);
  c.middle(53, line2, LIGHT, SOFT);
}

void screenAway(Canvas& c, long t, bool known, const char* note) {
  c.clear();
  if (known) {
    int hour = t / 3600 % 24, minute = t / 60 % 60;
    char s[8];
    snprintf(s, sizeof s, "%d:%02d", hour % 12 ? hour % 12 : 12, minute);
    c.middle(38, s, CLOCK, WHITE);
    c.middle(57, note, LIGHT, DIM);
  } else {
    c.middle(36, note, SMALL, SOFT);
  }
}

void screenUpdate(Canvas& c, int percent) {
  c.clear();
  c.middle(26, "Updating", SEMI, WHITE);
  c.middle(56, "Leave it plugged in", LIGHT, SOFT);
  c.box(14, 34, 100, 4, FAINT);
  c.box(14, 34, percent, 4, AMBER);
}
