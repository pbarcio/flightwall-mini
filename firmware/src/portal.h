// The wall's own Wi-Fi network and the page a phone gets after scanning the code.
#pragma once
#include <Arduino.h>

constexpr const char* PORTAL_NAME = "Wall-Setup";
constexpr const char* PORTAL_PAGE = "192.168.4.1";

struct Wish { String ssid, pass, server; };
enum Phone { NOBODY, JOINED, READING };   // READING: the page is really open there

void portalStart();                    // takes about two seconds: looks for networks first
void portalStop();
bool portalOpen();
void portalRun();                      // call often
const char* portalCode();              // the network's password, new each time
Phone portalPhone();
bool portalFinds(const String& ssid);  // a short look for one network, hidden ones too
bool portalWish(Wish& w);              // true once when somebody pressed Connect
void portalSay(const char* state, const String& text);  // "busy", "error" or "done"; the page shows it
