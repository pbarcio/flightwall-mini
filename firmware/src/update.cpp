#include "update.h"
#include <HTTPClient.h>
#include <Update.h>
#include <esp_ota_ops.h>
#include <esp_task_wdt.h>
#include <mbedtls/sha256.h>
#include "panel.h"
#include "screens.h"
#include "store.h"
#include "trial.h"
#include "words.h"

extern "C" bool verifyRollbackLater() { return true; }

static Trial trial;

void updateBoot() {
  esp_ota_img_states_t s;
  trial.on = esp_ota_get_state_partition(esp_ota_get_running_partition(), &s) == ESP_OK && s == ESP_OTA_IMG_PENDING_VERIFY;
  String trying = storeNote("trying");
  // It didn't last: don't take it again. Unless somebody pulled the plug during its trial, that says nothing about it.
  if (trying.length() && trying != FW_VERSION && esp_reset_reason() != ESP_RST_POWERON) storeNote("bad", trying);
  if (trying.length() && !trial.on) storeNote("trying", "");
}

void updateWorks() {
  if (!trial.passed(millis())) return;
  trial.on = false;
  esp_ota_mark_app_valid_cancel_rollback();
  storeNote("trying", "");
  storeNote("bad", "");
}

void updateMind() {
  if (trial.failed(millis())) esp_ota_mark_app_invalid_rollback_and_reboot();
}

static bool install(const std::string& sha, uint32_t size, Canvas& c) {
  WiFiClient net;
  HTTPClient http;
  http.useHTTP10(true);
  http.setTimeout(10000);
  if (!http.begin(net, "http://" + saved.server + "/firmware.bin") || http.GET() != 200 || http.getSize() != (int)size) { http.end(); return false; }
  if (!Update.begin(size)) { http.end(); return false; }
  static uint8_t buf[4096];
  mbedtls_sha256_context h;
  mbedtls_sha256_init(&h);
  mbedtls_sha256_starts_ret(&h, 0);
  uint32_t got = 0, last = millis();
  int shown = -1;
  while (got < size && millis() - last < 15000) {
    esp_task_wdt_reset();
    size_t n = net.available();
    if (!n) { if (!net.connected()) break; delay(2); continue; }
    int r = net.read(buf, min({n, sizeof buf, (size_t)(size - got)}));
    if (r <= 0) continue;
    if (Update.write(buf, r) != (size_t)r) break;
    mbedtls_sha256_update_ret(&h, buf, r);
    got += r;
    last = millis();
    int percent = got * 100ull / size;
    if (percent != shown) { shown = percent; screenUpdate(c, percent); panelShow(c); }
  }
  http.end();
  uint8_t sum[32];
  char hex[65];
  mbedtls_sha256_finish_ret(&h, sum);
  mbedtls_sha256_free(&h);
  for (int i = 0; i < 32; i++) sprintf(hex + i * 2, "%02x", sum[i]);
  if (got != size || sha != hex) { Update.abort(); return false; }
  return Update.end();
}

static int tries = 0;

bool updateWanted(const char* offer) {
  std::string version, sha;
  uint32_t size;
  return !trial.on && tries < 3 && readOffer(offer, version, sha, size) && version != FW_VERSION && storeNote("bad") != version.c_str();
}

void updateInstall(const char* offer, Canvas& c) {
  std::string version, sha;
  uint32_t size;
  if (!readOffer(offer, version, sha, size)) return;
  tries++;
  Serial.printf("update: %s to %s\n", FW_VERSION, version.c_str());
  if (!install(sha, size, c)) { Serial.printf("update failed: %s\n", Update.errorString()); return; }
  storeNote("trying", version.c_str());   // only now: a power cut during the download is not the new firmware's fault
  delay(300);
  ESP.restart();
}
