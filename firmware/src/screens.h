// The few screens the wall draws by itself. Everything else comes from the server.
#pragma once
#include "canvas.h"

void screenSetup(Canvas& c, const char* network, const char* code, const char* title);
void screenPhone(Canvas& c, const char* address, bool reading);   // a phone is on our network
void screenNote(Canvas& c, const char* title, const char* line1, const char* line2, uint16_t color);
void screenAway(Canvas& c, long localSeconds, bool known, const char* note);
void screenUpdate(Canvas& c, int percent);
