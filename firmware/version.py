# Before each build: the version from VERSION, and the phone's page as a C++ text.
Import("env")
with open("VERSION") as f:
    env.Append(BUILD_FLAGS=[f'-DFW_VERSION=\\"{f.read().strip()}\\"'])
with open("src/page.html") as f, open("src/page.h", "w") as out:
    out.write('// Made from page.html by version.py. Don\'t edit by hand.\n#pragma once\n#include <Arduino.h>\nstatic const char PAGE[] PROGMEM = R"PAGE(' + f.read() + ')PAGE";\n')
