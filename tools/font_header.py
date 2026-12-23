"""Turn the BDF fonts into firmware/src/fonts.h, so the wall's own screens look like the server's.
Run from the project folder:  python -m tools.font_header"""
import os

from app.draw import Font

WANT = [("small", "helvB08", 32, 126), ("light", "helvR08", 32, 126), ("semi", "helvB10", 32, 126), ("clock", "helvB24", 48, 58)]


def main():
    out = ["// Made by tools/font_header.py from the BDF fonts in fonts/. Don't edit by hand.", "#pragma once", "#include <stdint.h>", "",
           "struct Glyph { uint8_t w, h; int8_t x, y; uint8_t step; uint16_t at; };", "struct Font { uint8_t first, count; const Glyph* glyphs; const uint32_t* rows; };", ""]
    for name, file, first, last in WANT:
        f, glyphs, rows = Font(file), [], []
        for code in range(first, last + 1):
            w, bits, xo, yo, step = f.glyphs[code]
            glyphs.append(f"{{{w},{len(bits)},{xo},{yo},{step},{len(rows)}}}")
            rows += bits
        out += [f"static const Glyph {name}_glyphs[] = {{{','.join(glyphs)}}};", f"static const uint32_t {name}_rows[] = {{{','.join(map(hex, rows))}}};",
                f"static const Font {name.upper()} = {{{first}, {last - first + 1}, {name}_glyphs, {name}_rows}};", ""]
    path = os.path.join(os.path.dirname(__file__), "..", "firmware", "src", "fonts.h")
    with open(path, "w") as f:
        f.write("\n".join(out))


if __name__ == "__main__":
    main()
