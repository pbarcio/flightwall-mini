// What the wall remembers without power.
#pragma once
#include <Arduino.h>

struct Saved {
  String ssid, pass, server;
  bool proven = false;   // this server address has worked before
};
extern Saved saved;

void storeLoad();
void storeSave();
String storeNote(const char* key);                   // small notes about updates
void storeNote(const char* key, const String& value);
bool storeThirdQuickStart();                         // turned on three times within seconds of each other
void storeCalm();                                    // been on for a while: forget the count
