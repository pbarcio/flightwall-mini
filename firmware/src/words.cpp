#include "words.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

std::string jsonText(const std::string& s) {
  std::string out = "\"";
  for (unsigned char c : s) {
    char u[8];
    if (c == '"' || c == '\\') { out += '\\'; out += c; }
    else if (c < 32 || c == 127 || c == '<') { snprintf(u, sizeof u, "\\u%04x", c); out += u; }
    else out += c;
  }
  return out + "\"";
}

bool splitHost(const std::string& s, std::string& host, uint16_t& port) {
  size_t colon = s.find(':');
  host = s.substr(0, colon);
  port = 8770;
  if (host.empty() || host.size() > 64) return false;
  for (char c : host) if (!isalnum((unsigned char)c) && c != '.' && c != '-') return false;
  if (colon == std::string::npos) return true;
  std::string p = s.substr(colon + 1);
  if (p.empty() || p.size() > 5 || p.find_first_not_of("0123456789") != std::string::npos) return false;
  int n = atoi(p.c_str());
  port = n;
  return n > 0 && n < 65536;
}

bool readOffer(const char* s, std::string& version, std::string& sha, uint32_t& size) {
  char v[24], h[65];
  unsigned n;
  if (sscanf(s, "%23s %64s %u", v, h, &n) != 3 || strlen(h) != 64 || strspn(h, "0123456789abcdef") != 64) return false;
  version = v; sha = h; size = n;
  return n > 100000 && n < 0x330000;   // the space for one firmware in default_8MB.csv
}
