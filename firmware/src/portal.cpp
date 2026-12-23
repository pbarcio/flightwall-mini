#include "portal.h"
#include <DNSServer.h>
#include <WebServer.h>
#include <WiFi.h>
#include "page.h"
#include "store.h"
#include "words.h"

static WebServer web(80);
static DNSServer dns;
static bool open_ = false, routed = false, wished = false;
static char code[9];
static Wish wish;
static String state = "idle", said;

static void sendPage() {
  Serial.printf("setup %lu: page opened\n", millis());
  web.sendHeader("Cache-Control", "no-store");
  web.send_P(200, "text/html; charset=utf-8", PAGE);
}

static void sendNetworks() {
  // A search takes a few seconds; the page keeps asking until it is done.
  int n = WiFi.scanComplete();
  if (n == WIFI_SCAN_FAILED || (n >= 0 && web.hasArg("again"))) { WiFi.scanDelete(); WiFi.scanNetworks(true); n = WIFI_SCAN_RUNNING; }
  std::string out = "{\"ready\":";
  out += n >= 0 ? "true" : "false";
  out += ",\"server\":" + jsonText(saved.server.c_str()) + ",\"networks\":[";
  bool first = true;
  for (int i = 0; i < n; i++) {
    String name = WiFi.SSID(i);
    bool better = false;   // the same name from several access points: keep the strongest
    for (int j = 0; j < n; j++) if (j != i && WiFi.SSID(j) == name && (WiFi.RSSI(j) > WiFi.RSSI(i) || (WiFi.RSSI(j) == WiFi.RSSI(i) && j < i))) better = true;
    if (better || !name.length()) continue;
    if (!first) out += ",";
    first = false;
    out += "{\"name\":" + jsonText(name.c_str()) + ",\"signal\":" + std::to_string(WiFi.RSSI(i)) + ",\"open\":" + (WiFi.encryptionType(i) == WIFI_AUTH_OPEN ? "true" : "false") + "}";
  }
  out += "]}";
  web.sendHeader("Cache-Control", "no-store");
  web.send(200, "application/json", out.c_str());
}

static void sendState(int status = 200) {
  std::string out = "{\"state\":" + jsonText(state.c_str()) + ",\"text\":" + jsonText(said.c_str()) + "}";
  web.sendHeader("Cache-Control", "no-store");
  web.send(status, "application/json", out.c_str());
}

static void join() {
  std::string host;
  uint16_t port;
  Wish w{web.arg("ssid"), web.arg("pass"), web.arg("server")};
  w.server.trim();
  if (w.server.startsWith("http://")) w.server = w.server.substring(7);
  while (w.server.endsWith("/")) w.server.remove(w.server.length() - 1);
  const char* wrong = nullptr;
  if (state == "busy") wrong = "The wall is still busy with the last try.";
  else if (!w.ssid.length() || w.ssid.length() > 32) wrong = "Choose a network first.";
  else if (w.pass.length() && (w.pass.length() < 8 || w.pass.length() > 63)) wrong = "A Wi-Fi password has 8 to 63 characters.";
  else if (!splitHost(w.server.c_str(), host, port)) wrong = "That server address doesn't look right. It should look like 192.168.1.5:8770.";
  if (wrong) {
    std::string out = std::string("{\"state\":\"error\",\"text\":") + jsonText(wrong) + "}";
    web.send(400, "application/json", out.c_str());
    return;
  }
  wish = w;
  wished = true;
  state = "busy"; said = "Joining " + w.ssid + "...";
  sendState();
}

void portalStart() {
  if (open_) return;
  state = "idle"; said = ""; wished = false;
  WiFi.mode(WIFI_AP_STA);
  // 8 digits: long enough for WPA2, short enough to type. Drawn with the radio on, which makes it truly random.
  snprintf(code, sizeof code, "%08u", (unsigned)(esp_random() % 100000000));
  WiFi.softAP(PORTAL_NAME, code, 6, 0, 4);
  delay(100);
  WiFi.scanDelete();
  WiFi.scanNetworks(true);
  dns.start(53, "*", WiFi.softAPIP());   // every address leads to our page, so the phone opens it by itself
  if (!routed) {
    routed = true;
    web.on("/", HTTP_GET, sendPage);
    web.on("/networks", HTTP_GET, sendNetworks);
    web.on("/state", HTTP_GET, [] { sendState(); });
    web.on("/join", HTTP_POST, join);
    web.onNotFound([] {
      web.sendHeader("Location", "http://" + WiFi.softAPIP().toString() + "/");
      web.send(302, "text/plain", "");
    });
  }
  web.begin();
  open_ = true;
}

void portalStop() {
  if (!open_) return;
  open_ = false;
  web.stop();
  dns.stop();
  WiFi.scanDelete();
  WiFi.softAPdisconnect(true);
  WiFi.mode(WIFI_STA);
}

bool portalOpen() { return open_; }
const char* portalCode() { return code; }

void portalRun() {
  if (!open_) return;
  dns.processNextRequest();
  web.handleClient();
}

bool portalWish(Wish& w) {
  if (!wished) return false;
  wished = false;
  w = wish;
  return true;
}

void portalSay(const char* s, const String& text) { state = s; said = text; }
