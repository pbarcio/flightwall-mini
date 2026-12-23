#include "store.h"
#include <Preferences.h>

Saved saved;
static Preferences p;

void storeLoad() {
  p.begin("wall", false);
  saved.ssid = p.getString("ssid", "");
  saved.pass = p.getString("pass", "");
  saved.server = p.getString("tower", SERVER_ADDRESS);     // the key keeps its first name, so that walls in use keep their address
  saved.proven = p.getBool("proven", false);
}

void storeSave() {
  p.putString("ssid", saved.ssid);
  p.putString("pass", saved.pass);
  p.putString("tower", saved.server);
  p.putBool("proven", saved.proven);
}

String storeNote(const char* key) { return p.getString(key, ""); }

void storeNote(const char* key, const String& value) {
  if (value.length()) p.putString(key, value); else if (p.isKey(key)) p.remove(key);
}

bool storeThirdQuickStart() {
  int n = p.getUChar("starts", 0) + 1;
  p.putUChar("starts", n >= 3 ? 0 : n);
  return n >= 3;
}

void storeCalm() { if (p.getUChar("starts", 0)) p.putUChar("starts", 0); }
