#include "portal.h"
#include <WiFi.h>
#include <WiFiUdp.h>
#include <esp_http_server.h>
#include <mutex>
#include "page.h"
#include "store.h"
#include "words.h"

// Phones open several connections at once and leave some of them silent. This server listens to all of them, in a task of
// its own; one that takes them in turn lets the page wait for seconds behind a silent one.
static httpd_handle_t web;
static WiFiUDP names;
static std::mutex guard;                  // for everything below: that task uses it too
static bool open_ = false, wished = false, reading = false, looking = false;
static char code[9];
static Wish wish;
static std::string state = "idle", said, address, networks;

// ---- the networks around ----

// While the radio listens on other channels, a phone can't reach the wall: keep it short.
constexpr uint32_t LISTEN = 120;           // ms a channel, about 1.6 s in all

static void look() { WiFi.scanDelete(); WiFi.scanNetworks(true, false, false, LISTEN); looking = true; }

static void found() {
  if (!looking) return;
  int n = WiFi.scanComplete();
  if (n == WIFI_SCAN_RUNNING) return;
  if (n < 0) { look(); return; }
  networks.clear();
  for (int i = 0; i < n; i++) {
    String name = WiFi.SSID(i);
    bool better = !name.length();          // the same name from several access points: keep the strongest
    for (int j = 0; j < n; j++) if (j != i && WiFi.SSID(j) == name && (WiFi.RSSI(j) > WiFi.RSSI(i) || (WiFi.RSSI(j) == WiFi.RSSI(i) && j < i))) better = true;
    if (better) continue;
    if (networks.size()) networks += ",";
    networks += "{\"name\":" + jsonText(name.c_str()) + ",\"signal\":" + std::to_string(WiFi.RSSI(i)) + ",\"open\":" + (WiFi.encryptionType(i) == WIFI_AUTH_OPEN ? "true" : "false") + "}";
  }
  WiFi.scanDelete();
  looking = false;
}

bool portalFinds(const String& ssid) {
  { std::lock_guard<std::mutex> hold(guard); if (looking) return false; }
  int n = WiFi.scanNetworks(false, true, false, LISTEN, 0, ssid.c_str());
  WiFi.scanDelete();
  return n > 0;
}

// ---- the page ----

static esp_err_t answer(httpd_req_t* r, const std::string& json, const char* status = "200 OK") {
  httpd_resp_set_status(r, status);
  httpd_resp_set_type(r, "application/json");
  httpd_resp_set_hdr(r, "Cache-Control", "no-store");
  return httpd_resp_send(r, json.data(), json.size());
}

// Any address at all gets the page itself. A phone asks its maker's address whether there is internet, and opens what comes instead.
static esp_err_t sendPage(httpd_req_t* r) {
  Serial.printf("setup %lu: page for %.40s\n", millis(), r->uri);
  httpd_resp_set_type(r, "text/html; charset=utf-8");
  httpd_resp_set_hdr(r, "Cache-Control", "no-store");
  return httpd_resp_send(r, PAGE, HTTPD_RESP_USE_STRLEN);
}

static esp_err_t sendNetworks(httpd_req_t* r) {
  std::string out;
  {
    std::lock_guard<std::mutex> hold(guard);
    reading = true;
    if (!looking && httpd_req_get_url_query_len(r)) look();      // "?again=1"
    found();
    out = std::string("{\"ready\":") + (looking ? "false" : "true") + ",\"server\":" + jsonText(address) + ",\"networks\":[" + (looking ? "" : networks) + "]}";
  }
  return answer(r, out);
}

static std::string stateNow() { return "{\"state\":" + jsonText(state) + ",\"text\":" + jsonText(said) + "}"; }

static esp_err_t sendState(httpd_req_t* r) {
  std::string out;
  { std::lock_guard<std::mutex> hold(guard); out = stateNow(); }
  return answer(r, out);
}

static esp_err_t join(httpd_req_t* r) {
  std::string body(std::min<size_t>(r->content_len, 1200), 0), host, out;
  for (size_t have = 0; have < body.size();) {
    int n = httpd_req_recv(r, &body[have], body.size() - have);
    if (n <= 0) return ESP_FAIL;
    have += n;
  }
  uint16_t port;
  std::string ssid = formValue(body, "ssid"), pass = formValue(body, "pass"), server = tidyHost(formValue(body, "server"));
  const char* wrong = nullptr;
  {
    std::lock_guard<std::mutex> hold(guard);
    if (state == "busy") wrong = "The wall is still busy with the last try.";
    else if (ssid.empty() || ssid.size() > 32) wrong = "Choose a network first.";
    else if (pass.size() && (pass.size() < 8 || pass.size() > 63)) wrong = "A Wi-Fi password has 8 to 63 characters.";
    else if (!splitHost(server, host, port)) wrong = "That server address doesn't look right. It should look like 192.168.1.5:8770.";
    if (!wrong) {
      wish = {ssid.c_str(), pass.c_str(), server.c_str()};
      address = server;
      wished = true;
      state = "busy"; said = "Joining " + ssid + "...";
    }
    out = wrong ? "{\"state\":\"error\",\"text\":" + jsonText(wrong) + "}" : stateNow();
  }
  return answer(r, out, wrong ? "400 Bad Request" : "200 OK");
}

static void serve() {
  httpd_config_t c = HTTPD_DEFAULT_CONFIG();
  c.stack_size = 8192;
  c.lru_purge_enable = true;               // a new connection is worth more than the one that was silent the longest
  c.uri_match_fn = httpd_uri_match_wildcard;
  if (httpd_start(&web, &c) != ESP_OK) { web = nullptr; Serial.println("the setup page didn't start"); return; }
  static const httpd_uri_t ways[] = {{"/networks", HTTP_GET, sendNetworks, nullptr}, {"/state", HTTP_GET, sendState, nullptr}, {"/join", HTTP_POST, join, nullptr}, {"/*", HTTP_GET, sendPage, nullptr}};
  for (auto& w : ways) httpd_register_uri_handler(web, &w);
}

// ---- on and off ----

void portalStart() {
  if (open_) return;
  WiFi.setAutoReconnect(false);            // it would go on searching on every channel after a failed try
  WiFi.mode(WIFI_STA);
  // The list first, and only then our own network: a phone that joins in the middle of a search gets lost.
  look();
  for (uint32_t t = millis(); looking && millis() - t < 4000;) { delay(20); found(); }
  state = "idle"; said = ""; wished = reading = false; address = saved.server.c_str();
  WiFi.mode(WIFI_AP_STA);
  // 8 digits: long enough for WPA2, short enough to type. Drawn with the radio on, which makes it truly random.
  snprintf(code, sizeof code, "%08u", (unsigned)(esp_random() % 100000000));
  WiFi.softAP(PORTAL_NAME, code, 6, 0, 4);
  delay(100);
  names.begin(53);                         // every name leads to our page, so the phone opens it by itself
  serve();
  open_ = true;
}

void portalStop() {
  if (!open_) return;
  open_ = false;
  if (web) httpd_stop(web);
  web = nullptr;
  names.stop();
  WiFi.scanDelete();
  looking = false;
  WiFi.softAPdisconnect(true);
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
}

bool portalOpen() { return open_; }
const char* portalCode() { return code; }

void portalRun() {
  if (!open_) return;
  IPAddress ip = WiFi.softAPIP();
  const uint8_t us[4] = {ip[0], ip[1], ip[2], ip[3]};
  for (int i = 0; i < 10 && names.parsePacket(); i++) {
    uint8_t q[512], a[540];
    int n = names.read(q, sizeof q);
    size_t len = n > 0 ? nameReply(q, n, a, us) : 0;
    names.flush();
    if (!len) continue;
    names.beginPacket(names.remoteIP(), names.remotePort());
    names.write(a, len);
    names.endPacket();
  }
}

Phone portalPhone() {
  std::lock_guard<std::mutex> hold(guard);
  if (!WiFi.softAPgetStationNum()) { reading = false; return NOBODY; }
  return reading ? READING : JOINED;
}

bool portalWish(Wish& w) {
  std::lock_guard<std::mutex> hold(guard);
  if (!wished) return false;
  wished = false;
  w = wish;
  return true;
}

void portalSay(const char* s, const String& text) {
  std::lock_guard<std::mutex> hold(guard);
  state = s; said = text.c_str();
}
