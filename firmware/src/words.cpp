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

std::string formValue(const std::string& body, const std::string& name) {
  std::string out;
  size_t at = body.compare(0, name.size() + 1, name + "=") ? body.find("&" + name + "=") : 0;
  if (at == std::string::npos) return out;
  auto hex = [](char c) { return c >= '0' && c <= '9' ? c - '0' : (c | 32) >= 'a' && (c | 32) <= 'f' ? (c | 32) - 'a' + 10 : -1; };
  for (size_t i = body.find('=', at) + 1; i < body.size() && body[i] != '&'; i++) {
    int high, low;
    if (body[i] == '%' && i + 2 < body.size() && (high = hex(body[i + 1])) >= 0 && (low = hex(body[i + 2])) >= 0) { out += char(high << 4 | low); i += 2; }
    else out += body[i] == '+' ? ' ' : body[i];
  }
  return out;
}

std::string tidyHost(std::string s) {
  auto space = [](char c) { return c == ' ' || c == '\t' || c == '\r' || c == '\n'; };
  while (s.size() && space(s.back())) s.pop_back();
  while (s.size() && space(s.front())) s.erase(0, 1);
  if (s.compare(0, 7, "http://") == 0) s.erase(0, 7);
  while (s.size() && s.back() == '/') s.pop_back();
  return s;
}

size_t nameReply(const uint8_t* q, size_t n, uint8_t* out, const uint8_t ip[4]) {
  if (n < 17 || n > 512 || q[2] & 0xF8 || q[4] || q[5] != 1) return 0;       // a plain question, and only one
  size_t end = 12;
  while (end < n && q[end]) { if (q[end] > 63) return 0; end += q[end] + 1; }
  end += 5;                                                                    // the zero, the type and the class
  if (end > n) return 0;
  // Phones also ask for newer kinds of addresses, at the same time. "There is none" lets them go on at once.
  bool ours = !q[end - 4] && q[end - 3] == 1;
  memcpy(out, q, end);
  out[2] = 0x84 | (q[2] & 1); out[3] = 0x80;
  out[6] = 0; out[7] = ours;
  memset(out + 8, 0, 4);
  if (!ours) return end;
  const uint8_t a[] = {0xC0, 12, 0, 1, 0, 1, 0, 0, 0, 5, 0, 4, ip[0], ip[1], ip[2], ip[3]};   // good for 5 seconds: the phone soon wants the real one again
  memcpy(out + end, a, sizeof a);
  return end + sizeof a;
}
