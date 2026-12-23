// Small text helpers, kept apart from the chip so they can be tested.
#pragma once
#include <stdint.h>
#include <string>

std::string jsonText(const std::string& s);                              // "..." with everything risky escaped
bool splitHost(const std::string& s, std::string& host, uint16_t& port); // "192.168.1.5:8770" or "server.local"
bool readOffer(const char* s, std::string& version, std::string& sha, uint32_t& size);
