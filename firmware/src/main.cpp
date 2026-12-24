// The wall: joins the Wi-Fi, shows what the server sends, and can be set up from a phone by scanning a code.
#include <Arduino.h>
#include <HTTPClient.h>
#include <WiFi.h>
#include <esp_log.h>
#include <esp_task_wdt.h>
#include "canvas.h"
#include "feed.h"
#include "panel.h"
#include "portal.h"
#include "screens.h"
#include "store.h"
#include "update.h"
#include "words.h"

constexpr int BUTTON = 17;                  // S1 on the board
constexpr int SETUP_LIGHT = 30;
constexpr uint32_t MINUTE = 60000;

enum Mode { JOINING, LIVE, SETUP };
enum Why { NEW, ASKED, NO_WIFI, NO_SERVER };

static Canvas canvas;
static Feed feed(canvas);
static WiFiClient server;
static Mode mode;
static Why why;
static uint32_t since, lastData, lastTry, lastWifi, lastTold, noteUntil, clockAt;
static Phone shown = NOBODY;                 // what the setup screen says about a phone
static bool phoneLeft = false;
static bool fromServer = false;              // the picture on the wall came from the server
static volatile int reason = 0;             // why the last try to join failed

static void say(const char* title, const String& line1, const String& line2, uint16_t color, uint32_t ms = 0) {
  screenNote(canvas, title, line1.c_str(), line2.c_str(), color);
  panelShow(canvas);
  fromServer = false;
  noteUntil = ms ? millis() + ms : 0;
}

static void begin(const String& ssid, const String& pass) {
  reason = 0;
  WiFi.disconnect();
  WiFi.begin(ssid.c_str(), pass.length() ? pass.c_str() : nullptr);
}

static bool serverAnswers(const String& address) {
  WiFiClient net;
  HTTPClient http;
  http.setConnectTimeout(4000);
  http.setTimeout(4000);
  std::string host;
  uint16_t port;
  if (!splitHost(address.c_str(), host, port)) return false;
  bool ok = http.begin(net, host.c_str(), port, "/healthz") && http.GET() == 200 && http.getString() == "ok";
  http.end();
  return ok;
}

static void enterJoining() {
  mode = JOINING; since = lastTry = millis();
  portalStop();
  WiFi.mode(WIFI_STA);
  say("Joining Wi-Fi", saved.ssid, "", AMBER);
  begin(saved.ssid, saved.pass);
}

static void drawSetup() {
  static const char* TITLES[] = {"New here", "Set me up", "No Wi-Fi", "No server"};
  shown = portalPhone();
  if (shown == NOBODY) screenSetup(canvas, PORTAL_NAME, portalCode(), phoneLeft ? "Scan again" : TITLES[why]);
  else screenPhone(canvas, PORTAL_PAGE, shown == READING);
  phoneLeft = shown != NOBODY;
  panelLight(SETUP_LIGHT);
  panelShow(canvas);
  fromServer = false;
  noteUntil = 0;
}

static void enterSetup(Why w) {
  server.stop();
  mode = SETUP; why = w; since = lastTry = millis();
  phoneLeft = false;
  WiFi.disconnect();
  panelLight(SETUP_LIGHT);
  say("One moment", "Looking for Wi-Fi", "", AMBER);
  portalStart();
  drawSetup();
}

static void enterLive() {
  portalStop();
  mode = LIVE; since = lastWifi = lastData = millis(); lastTry = 0;
  Serial.printf("on %s as %s\n", WiFi.SSID().c_str(), WiFi.localIP().toString().c_str());
}

// ---- setup: the phone's wish, and quietly trying the network we knew ----

static bool waitForWifi(uint32_t ms) {
  uint32_t t = millis();
  while (millis() - t < ms) {
    esp_task_wdt_reset();
    portalRun();
    if (WiFi.status() == WL_CONNECTED && WiFi.localIP()) return true;
    delay(5);
  }
  return false;
}

static void tryWish(const Wish& w) {
  say("Joining", w.ssid, "", AMBER);
  begin(w.ssid, w.pass);
  if (!waitForWifi(25000)) {
    int r = reason;
    bool key = r == WIFI_REASON_4WAY_HANDSHAKE_TIMEOUT || r == WIFI_REASON_HANDSHAKE_TIMEOUT || r == WIFI_REASON_AUTH_FAIL || r == WIFI_REASON_MIC_FAILURE;
    String text = key ? "That password didn't work for " + w.ssid + "." : r == WIFI_REASON_NO_AP_FOUND ? w.ssid + " wasn't found. The wall only sees 2.4 GHz networks." : "Couldn't join " + w.ssid + ". Check the password and try again.";
    WiFi.disconnect();
    portalSay("error", text);
    say(key ? "Wrong password" : "Couldn't join", w.ssid, "Try again on your phone", RED, 8000);
    return;
  }
  bool ok = serverAnswers(w.server);
  saved.ssid = w.ssid; saved.pass = w.pass; saved.server = w.server; saved.proven = ok;
  storeSave();
  if (!ok) {
    portalSay("error", "The wall joined " + w.ssid + ", but the server didn't answer at " + w.server + ". Check that address under More, and that this network is allowed to reach the server.");
    say("No server", w.server, "Check it on your phone", RED, 8000);
    why = NO_SERVER;
    return;
  }
  portalSay("done", "The wall is on " + w.ssid + ". You can close this page.");
  say("Connected", w.ssid, "", GREEN);
  uint32_t t = millis();                    // leave the phone a moment to read it
  while (millis() - t < 5000) { portalRun(); esp_task_wdt_reset(); delay(5); }
  enterLive();
}

static void runSetup() {
  Wish w;
  if (portalWish(w)) { tryWish(w); lastTry = millis(); return; }
  if (noteUntil ? millis() > noteUntil : portalPhone() != shown) drawSetup();
  // Go back by itself when the Wi-Fi returns, unless a phone is busy here.
  uint32_t pause = why == ASKED ? 5 * MINUTE : MINUTE;
  if (!saved.ssid.length() || shown != NOBODY || millis() - lastTry < pause) return;
  lastTry = millis();
  if (WiFi.status() != WL_CONNECTED) {
    if (!portalFinds(saved.ssid)) return;     // trying to join takes the radio away from a phone for much longer
    begin(saved.ssid, saved.pass);
  }
  if (waitForWifi(12000) && (saved.proven || serverAnswers(saved.server))) { enterLive(); return; }
  WiFi.disconnect();
  lastTry = millis();
}

// ---- the link to the server ----

static unsigned wallId() { return ESP.getEfuseMac() >> 24 & 0xFFFFFF; }

// How the wall is doing: signal, free memory and the least there ever was. On its own connection, because the feed only goes one way.
static void tellServer() {
  std::string host;
  uint16_t port;
  if (!splitHost(saved.server.c_str(), host, port)) return;
  char path[96];
  snprintf(path, sizeof path, "/alive?id=%06x&rssi=%d&heap=%u&low=%u", wallId(), (int)WiFi.RSSI(), (unsigned)ESP.getFreeHeap(), (unsigned)ESP.getMinFreeHeap());
  WiFiClient net;
  HTTPClient http;
  http.setConnectTimeout(1000);
  http.setTimeout(1000);
  if (http.begin(net, host.c_str(), port, path)) http.GET();
  http.end();
}

static bool openFeed() {
  std::string host;
  uint16_t port;
  if (!splitHost(saved.server.c_str(), host, port) || !server.connect(host.c_str(), port, 3000)) return false;
  server.setNoDelay(true);
  server.printf("GET /wall?id=%06x&v=%s&rssi=%d&heap=%u&starts=%s HTTP/1.0\r\nHost: %s\r\n\r\n", wallId(), FW_VERSION, WiFi.RSSI(), ESP.getFreeHeap(), storeNote("why").c_str(), saved.server.c_str());
  server.setTimeout(4);
  String line = server.readStringUntil('\n');
  bool ok = line.startsWith("HTTP/1.") && line.indexOf(" 200") > 0;
  for (int i = 0; ok && i < 40; i++) {
    line = server.readStringUntil('\n');
    if (line == "\r") { feed.restart(); lastData = millis(); storeNote("why", ""); return true; }
  }
  server.stop();
  return false;
}

static void runLive() {
  uint32_t now = millis();
  if (WiFi.status() == WL_CONNECTED) lastWifi = now;
  else if (now - lastWifi > 2 * MINUTE) { enterSetup(NO_WIFI); return; }
  else if (now - lastWifi > 15000 && now - lastTry > 20000) { lastTry = now; begin(saved.ssid, saved.pass); }

  static uint8_t buf[2048];
  if (server.connected() || server.available()) {
    int n = server.available() ? server.read(buf, sizeof buf) : 0;
    if (n > 0) lastData = now;
    for (int at = 0; at < n;) {
      uint32_t before = feed.pictures;
      int used = feed.take(buf + at, n - at);
      if (used < 0) { Serial.println("the stream makes no sense, starting over"); server.stop(); return; }
      at += used;
      if (feed.pictures == before) continue;
      if (!fromServer) { fromServer = true; panelLight(feed.light); }
      panelShow(canvas);
      if (!saved.proven) { saved.proven = true; storeSave(); }
    }
    if (feed.gotTime) { feed.gotTime = false; clockAt = now; if (fromServer) updateWorks(); }      // comes every 5 seconds
    if (feed.gotLight) { feed.gotLight = false; panelLight(feed.light); }
    if (feed.gotOffer) {
      feed.gotOffer = false;
      if (updateWanted(feed.offer)) { server.stop(); updateInstall(feed.offer, canvas); lastTry = 0; fromServer = false; return; }
    }
    if (now - lastData > 15000) server.stop();
    if (!n && now - lastTold > 5 * MINUTE) { lastTold = now; tellServer(); }
    if (!n) delay(2);
    return;
  }

  // No link: keep the last picture for a moment, then show our own clock.
  if (now - lastData > 12000) {
    static uint32_t drawn = 0;
    if (fromServer || now - drawn > 1000) {
      drawn = now;
      screenAway(canvas, feed.epoch + feed.zone + (now - clockAt) / 1000, feed.epoch, WiFi.status() == WL_CONNECTED ? "Waiting for server" : "Waiting for Wi-Fi");
      panelShow(canvas);
      fromServer = false;
    }
    if (!saved.proven && now - since > 2 * MINUTE) { enterSetup(NO_SERVER); return; }
  }
  if (WiFi.status() == WL_CONNECTED && (!lastTry || now - lastTry > 3000)) { openFeed(); lastTry = millis(); }
  delay(5);
}

// ---- start ----

static void watchButton() {
  static uint32_t down = 0;
  static bool works = false;                // a line that never goes up isn't a button
  if (digitalRead(BUTTON)) { works = true; down = 0; return; }
  if (!works) return;
  if (!down) down = millis();
  if (millis() - down > 3000 && mode != SETUP) { down = 0; enterSetup(ASKED); }
}

void setup() {
  Serial.setTxTimeoutMs(0);                 // never wait for a computer that isn't there
  Serial.begin(115200);
  pinMode(BUTTON, INPUT_PULLUP);
  storeLoad();
  updateBoot();
  bool asked = storeThirdQuickStart();
  canvas.clear();
  if (!panelStart()) Serial.println("the panel didn't start: not enough memory?");
  panelLight(SETUP_LIGHT);
  say("Starting", "", "Version " FW_VERSION, WHITE);           // before the radio, which draws the most power: a black wall then means no power at all
  // why it started, once for every start since the server last heard from us (one hex digit each)
  String starts = storeNote("why") + String((int)esp_reset_reason() & 15, HEX);
  storeNote("why", starts.substring(starts.length() > 24 ? starts.length() - 24 : 0));
  esp_task_wdt_init(40, true);
  esp_task_wdt_add(nullptr);
  WiFi.persistent(false);
  WiFi.setHostname("flightwall");
  WiFi.setSleep(false);
  WiFi.onEvent([](arduino_event_id_t, arduino_event_info_t info) {
    int r = info.wifi_sta_disconnected.reason;
    if (r != WIFI_REASON_ASSOC_LEAVE) reason = r;
    Serial.printf("wifi: not joined, reason %d\n", r);
  }, ARDUINO_EVENT_WIFI_STA_DISCONNECTED);
  // what a phone does on our own network, for the USB log
  WiFi.onEvent([](arduino_event_id_t e, arduino_event_info_t) {
    const char* what = e == ARDUINO_EVENT_WIFI_AP_START ? "network is up" : e == ARDUINO_EVENT_WIFI_AP_STOP ? "network is down" : e == ARDUINO_EVENT_WIFI_AP_STACONNECTED ? "phone joined" : e == ARDUINO_EVENT_WIFI_AP_STADISCONNECTED ? "phone left" : e == ARDUINO_EVENT_WIFI_AP_STAIPASSIGNED ? "phone got an address" : nullptr;
    if (what) Serial.printf("setup %lu: %s\n", millis(), what);
  });
  esp_log_level_set("wifi", ESP_LOG_INFO);
  Serial.printf("wall %s, %u bytes free\n", FW_VERSION, ESP.getFreeHeap());
  if (!saved.ssid.length()) enterSetup(NEW);
  else if (asked) enterSetup(ASKED);
  else enterJoining();
}

void loop() {
  esp_task_wdt_reset();
  watchButton();
  static bool calm = false;
  if (!calm && millis() > 10000) { calm = true; storeCalm(); }
  updateMind();
  portalRun();
  if (mode == LIVE) { runLive(); return; }
  if (mode == SETUP) { runSetup(); delay(2); return; }
  if (WiFi.status() == WL_CONNECTED && WiFi.localIP()) { enterLive(); return; }
  if (millis() - since > 2 * MINUTE) { enterSetup(NO_WIFI); return; }
  if (millis() - lastTry > 20000) { lastTry = millis(); begin(saved.ssid, saved.pass); }
  delay(20);
}
