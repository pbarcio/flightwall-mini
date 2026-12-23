// The wall's own Wi-Fi network and the page a phone gets after scanning the code.
#pragma once
#include <Arduino.h>

constexpr const char* PORTAL_NAME = "Wall-Setup";

struct Wish { String ssid, pass, server; };

void portalStart();
void portalStop();
bool portalOpen();
void portalRun();                      // call often
const char* portalCode();              // the network's password, new each time
bool portalWish(Wish& w);              // true once when somebody pressed Connect
void portalSay(const char* state, const String& text);  // "busy", "error" or "done"; the page shows it
