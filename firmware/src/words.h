// Small text helpers, kept apart from the chip so they can be tested.
#pragma once
#include <stddef.h>
#include <stdint.h>
#include <string>

std::string jsonText(const std::string& s);                              // "..." with everything risky escaped
bool splitHost(const std::string& s, std::string& host, uint16_t& port); // "192.168.1.5:8770" or "server.local"
std::string formValue(const std::string& body, const std::string& name); // from "ssid=My+Wi-Fi&pass=..."
std::string tidyHost(std::string s);                                      // " http://server:8770/" -> "server:8770"
// Answers a phone that asks for the address behind any name: ours. `out` needs 540 bytes. 0: nothing to say.
size_t nameReply(const uint8_t* question, size_t n, uint8_t* out, const uint8_t ip[4]);
bool readOffer(const char* s, std::string& version, std::string& sha, uint32_t& size);
