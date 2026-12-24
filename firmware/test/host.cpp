// Runs the wall's own code on a computer: the picture stream, the screens it draws itself and the text helpers.
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <unistd.h>
#include "../src/feed.h"
#include "../src/screens.h"
#include "../src/trial.h"
#include "../src/words.h"

static Canvas c;

static void save(const char* path) {
  FILE* f = fopen(path, "wb");
  fwrite(c.px, 1, sizeof c.px, f);
  fclose(f);
}

int main(int n, char** a) {
  if (n > 2 && !strcmp(a[1], "stream")) {       // stdin -> parser in pieces of random size -> last picture to a file
    static Feed feed(c);
    static unsigned char buf[2048];
    srand(atoi(a[3]));
    c.clear();
    for (;;) {
      ssize_t got = read(0, buf, 1 + rand() % sizeof buf);
      if (got <= 0) break;
      for (int at = 0; at < got;) {
        int used = feed.take(buf + at, got - at);
        if (used < 0) { printf("broken\n"); return 3; }
        assert(used > 0);
        at += used;
      }
    }
    save(a[2]);
    printf("%u %u %d %d %s\n", feed.pictures, feed.epoch, feed.zone, feed.light, feed.offer);
    return 0;
  }
  if (n > 2 && !strcmp(a[1], "screens")) {
    auto to = [&](const char* s) { static char p[300]; snprintf(p, sizeof p, "%s/%s.raw", a[2], s); save(p); };
    screenSetup(c, "Wall-Setup", "48213907", "New here"); to("setup");
    screenSetup(c, "Wall-Setup", "00000000", "Set me up"); to("setup2");
    screenPhone(c, "192.168.4.1", false); to("phone");
    screenPhone(c, "192.168.4.1", true); to("reading");
    screenNote(c, "Joining Wi-Fi", "A network with a very long name", "", AMBER); to("joining");
    screenNote(c, "Wrong password", "Café Wi-Fi", "Try again on your phone", RED); to("wrong");
    screenNote(c, "No server", "192.168.1.20:8770", "Check it on your phone", RED); to("notower");
    screenAway(c, 1000000 * 86400L + 12 * 3600 + 5 * 60, true, "Waiting for server"); to("away");
    screenAway(c, 0, false, "Waiting for server"); to("away0");
    screenUpdate(c, 62); to("update");
    return 0;
  }
  if (n > 1 && !strcmp(a[1], "name")) {          // one question on stdin -> the answer
    static unsigned char q[600], out[540];
    const unsigned char ip[4] = {192, 168, 4, 1};
    size_t got = fread(q, 1, sizeof q, stdin);
    unsigned char* exact = (unsigned char*)malloc(got + !got);      // so that reading too far is noticed
    memcpy(exact, q, got);
    fwrite(out, 1, nameReply(exact, got, out, ip), stdout);
    free(exact);
    return 0;
  }
  Trial t;                                       // not new: nothing to decide
  assert(!t.failed(99 * 60000) && !t.passed(1000) && !t.passed(99 * 60000));
  t = Trial(); t.on = true;                      // never hears the server
  assert(!t.failed(5 * 60000) && t.failed(6 * 60000 + 1));
  t = Trial(); t.on = true;                      // hears it after 20 seconds: five minutes later it may stay
  for (uint32_t s = 20; s < 320; s += 5) assert(!t.passed(s * 1000) && !t.failed(s * 1000));
  assert(t.passed(320 * 1000));
  t = Trial(); t.on = true;                      // hears it once and never again
  assert(!t.passed(20000) && !t.failed(6 * 60000 + 1) && t.failed(20001 + 6 * 60000));
  std::string h, v, s;
  uint16_t p;
  uint32_t size;
  assert(splitHost("192.168.1.20:8770", h, p) && h == "192.168.1.20" && p == 8770);
  assert(splitHost("server.local", h, p) && p == 8770);
  assert(splitHost("a:1", h, p) && p == 1);
  for (const char* bad : {"", ":80", "a b", "a/b", "a:", "a:0", "a:70000", "a:8x", "a\r\nX: y", "a:80:90"}) assert(!splitHost(bad, h, p));
  assert(jsonText("a\"b\\c\n<é") == "\"a\\\"b\\\\c\\u000a\\u003cé\"");
  std::string form = "ssid=My+Caf%C3%A9+%26+Bar&pass=a%2Bb%3D%25c%&server=+http%3A%2F%2F10.0.0.5%3A8770%2F";
  assert(formValue(form, "ssid") == "My Café & Bar" && formValue(form, "pass") == "a+b=%c%" && tidyHost(formValue(form, "server")) == "10.0.0.5:8770");
  assert(formValue(form, "sid") == "" && formValue("", "ssid") == "" && formValue("pass=", "pass") == "" && formValue("xssid=1&ssid=2", "ssid") == "2" && formValue("ssid=%4", "ssid") == "%4");
  assert(tidyHost(" / ") == "" && tidyHost("wall.local") == "wall.local");
  std::string sha(64, 'a');
  assert(readOffer(("0.2.0 " + sha + " 900000").c_str(), v, s, size) && v == "0.2.0" && s == sha && size == 900000);
  for (std::string bad : {std::string(""), std::string("0.2.0 abc 900000"), "0.2.0 " + sha + " 5", "0.2.0 " + sha + " 99999999", "0.2.0 " + sha, "0.2.0 " + std::string(64, 'z') + " 900000"}) assert(!readOffer(bad.c_str(), v, s, size));
  puts("ok");
}
