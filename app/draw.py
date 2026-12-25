"""Drawing on a 128x64 LED wall (FlightWall Mini): bitmap fonts (BDF), logos and small pictures."""
import os
import unicodedata
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H = 128, 64
FONT_DIR = os.environ.get("WALL_FONTS", os.path.join(os.path.dirname(__file__), "..", "fonts"))

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
AMBER = (255, 170, 20)
SKY = (90, 195, 255)
GREEN = (60, 225, 110)
RED = (255, 62, 50)
GOLD = (240, 160, 10)
SOFT = (176, 184, 196)
DIM = (92, 100, 116)
FAINT = (30, 34, 42)


class Font:
    """A BDF font. Glyphs are kept as (width, rows, x offset, y offset, advance)."""

    def __init__(self, name):
        self.glyphs = {}
        code = None
        with open(os.path.join(FONT_DIR, name + ".bdf"), encoding="latin-1") as f:
            lines = iter(f.read().splitlines())
        for line in lines:
            word = line.split(" ")
            if word[0] == "FONT_ASCENT":
                self.ascent = int(word[1])
            elif word[0] == "ENCODING":
                code = int(word[1])
            elif word[0] == "DWIDTH":
                advance = int(word[1])
            elif word[0] == "BBX":
                w, h, xo, yo = map(int, word[1:5])
            elif word[0] == "BITMAP":
                rows = []
                for _ in range(h):
                    row = next(lines).strip()
                    rows.append(int(row, 16) >> (len(row) * 4 - w) if w else 0)
                if code is not None and code >= 0:
                    self.glyphs[code] = (w, rows, xo, yo, advance)

    def clean(self, text):
        """Swap characters the font doesn't have for the closest one it has."""
        out = []
        for ch in str(text):
            if ord(ch) in self.glyphs:
                out.append(ch)
                continue
            ch = {"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", "…": "..."}.get(ch, ch)
            out.append("".join(c for c in unicodedata.normalize("NFKD", ch) if ord(c) in self.glyphs))
        return "".join(out)

    @lru_cache(maxsize=2048)
    def mask(self, text):
        """(image, x offset, rows above the baseline, advance) for a line of text."""
        glyphs = [self.glyphs[ord(c)] for c in self.clean(text)]
        if not glyphs:
            return Image.new("L", (1, 1)), 0, 0, 0
        top = max(yo + len(rows) for _, rows, _, yo, _ in glyphs)
        low = min(yo for _, _, _, yo, _ in glyphs)
        pad = 4
        width = sum(g[4] for g in glyphs)
        img = Image.new("L", (width + 2 * pad, max(1, top - low)))
        px = img.load()
        x = pad
        for w, rows, xo, yo, advance in glyphs:
            for r, bits in enumerate(rows):
                y = top - (yo + len(rows)) + r
                for c in range(w):
                    if bits >> (w - 1 - c) & 1 and 0 <= x + xo + c < img.width:
                        px[x + xo + c, y] = 255
            x += advance
        return img, pad, top, width


@lru_cache(maxsize=None)
def font(name):
    return Font(name)


SMALL, SMALL_LIGHT, SEMI, MEDIUM, BIG, LARGE, HUGE = "helvB08", "helvR08", "helvB10", "helvB12", "helvB14", "helvB18", "helvB24"
MONO, TINY = "5x8", "4x6"


def width(text, name):
    return font(name).mask(str(text))[3]


def fit(text, name, room):
    """Shorten a line so that it fits, with dots at the end."""
    text = str(text)
    if width(text, name) <= room:
        return text
    while text and width(text.rstrip() + "...", name) > room:
        text = text[:-1]
    return text.rstrip(" ,.:-") + "..."


def wrap(text, name, room, most):
    """The text on at most so many lines, broken between words; the last one is shortened when it doesn't fit."""
    lines, words = [], str(text).split()
    while words and len(lines) < most - 1:
        n = next((n for n in range(len(words), 0, -1) if width(" ".join(words[:n]), name) <= room), 1)
        lines.append(fit(" ".join(words[:n]), name, room))
        words = words[n:]
    return lines + [fit(" ".join(words), name, room)] if words else lines


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W, H))
        self.d = ImageDraw.Draw(self.img)
        self.moving = False   # a scene sets this when it wants to be drawn again right away
        self.corner, self.inset = (0, 0, 0), 0      # what is behind the clock in the upper right, and how far it keeps from the edge

    def text(self, x, y, text, name=SMALL, color=WHITE, anchor="l", room=None):
        """One line of text; y is the baseline. Gives back its width."""
        if room is not None:
            text = fit(text, name, room)
        mask, pad, top, w = font(name).mask(str(text))
        left = x if anchor == "l" else x - w if anchor == "r" else x - w // 2
        self.img.paste(color, (int(left) - pad, y - top), mask)
        return w

    def scroll(self, x, y, room, text, name, color, t):
        """Text that slides by when it is too long for its place."""
        w = width(text, name)
        if w <= room:
            self.text(x, y, text, name, color)
            return
        self.moving = True
        gap, wait, speed = 28, 1.6, 26
        way = w + gap
        off = int(max(0, (t % (wait + way / speed)) - wait) * speed)
        mask, pad, top, _ = font(name).mask(str(text))
        strip = Image.new("L", (room, mask.height))
        for start in (-off, way - off):
            if start < room:
                strip.paste(mask, (start - pad, 0), mask)
        self.img.paste(color, (x, y - top), strip)

    def picture(self, img, x, y, w=None, h=None, part=1.0):
        """A logo, centred in its box. `part` < 1 shows only its left part (used to reveal it)."""
        if img is None:
            return
        w, h = w or img.width, h or img.height
        left, up = x + (w - img.width) // 2, y + (h - img.height) // 2
        if part < 1:
            img = img.crop((0, 0, max(1, int(img.width * part)), img.height))
        self.img.paste(img, (left, up), img.getchannel("A"))

    def bar(self, y, part, color, h=2, x0=0, x1=W):
        self.d.rectangle((x0, y, x1 - 1, y + h - 1), fill=FAINT)
        if part > 0:
            self.d.rectangle((x0, y, x0 + max(1, round((x1 - x0) * min(1, part))) - 1, y + h - 1), fill=color)

    def arrow(self, cx, cy, step, color=AMBER, r=4):
        """An arrow in one of eight directions, clockwise from straight up."""
        dx, dy = ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1))[step % 8]
        tip = (cx + dx * r, cy + dy * r)
        self.d.line(((cx - dx * r, cy - dy * r), tip), fill=color)
        for ex, ey in ((-dx, 0), (0, -dy)) if dx and dy else ((-dx - dy, -dy - dx), (-dx + dy, -dy + dx)):
            self.d.line((tip, (tip[0] + ex * (r if dx and dy else r - 1), tip[1] + ey * (r if dx and dy else r - 1))), fill=color)

    def frame(self, color, n=1):
        for i in range(n):
            self.d.rectangle((i, i, W - 1 - i, H - 1 - i), outline=color)


def sprite(rows, color, more=None):
    """A little picture from text: '#' is the colour, other letters come from `more`."""
    img = Image.new("RGBA", (max(map(len, rows)), len(rows)))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "#":
                img.putpixel((x, y), color + (255,))
            elif more and ch in more:
                img.putpixel((x, y), more[ch] + (255,))
    return img


PLANE_ROWS = [
    "......#......",
    ".....##......",
    "#....##......",
    "##...###.....",
    "############.",
    "#############",
    "############.",
    "##...###.....",
    "#....##......",
    ".....##......",
    "......#......",
]


@lru_cache(maxsize=32)
def plane(color=WHITE):
    """Seen from above, flying to the right."""
    return sprite(PLANE_ROWS, color)


SLEIGH_ROWS = [
    "...........RR......",
    "..........RRRR.....",
    "..BBBB...WRRRRR....",
    ".BBBBBB..WWWWWW....",
    ".BGBBBB...FFFE.....",
    ".BGGBBBB..WFFF.....",
    ".BBBBBBB.WWWWW.....",
    "SBBBBBBBRRWWWRRRW..",
    "SSBBBBBSRRRRRRRRR..",
    "SSSSSSSSSSSSSSS..SS",
    ".SSSSSSSSSSSSSSSSS.",
    ".GGGGGGGGGGGGGGGG..",
    "..SSSSSSSSSSSSSS...",
    "...Y........Y.....Y",
    ".YYYYYYYYYYYYYYYYY.",
]
DEER_ROWS = [
    ".......A.A.A",
    ".......AAAA.",
    ".........DD.",
    "........DEDD",
    "W.......DDNN",
    "DDDDDDDDDDNN",
    ".DDDDDDDD...",
    ".DDDDDDDD...",
]
LEGS = [[".D.D...D.D..", "D..D...D..D."], ["..DD..DD....", "..D.D.D.D..."]]
PAINT = {"R": (225, 25, 25), "W": (255, 255, 255), "B": (150, 95, 40), "G": (250, 180, 30), "F": (255, 190, 150), "E": (20, 20, 20), "S": (170, 15, 30), "Y": (230, 170, 40), "A": (215, 175, 120), "D": (185, 115, 55)}


def _facing(img, left):
    return img.transpose(Image.FLIP_LEFT_RIGHT) if left else img


@lru_cache(maxsize=2)
def sleigh(left=False):
    return _facing(sprite(SLEIGH_ROWS, WHITE, PAINT), left)


@lru_cache(maxsize=16)
def reindeer(step=0, nose=(70, 45, 30), left=False):
    return _facing(sprite(DEER_ROWS + LEGS[step], WHITE, {**PAINT, "N": nose}), left)


FAR_ROWS = [          # Rudolph and the sleigh from far away, for the map
    ".............RR..",
    "..A.A.......WRR..",
    "..DDA.......FFWBB",
    "NDDDDDD....RWWWBB",
    "..DDDDDYYYYRRRRRR",
    "..D...D....RRRRR.",
    "..........YYYYYYY",
]


@lru_cache(maxsize=8)
def far_santa(glow=True, left=True):
    return _facing(sprite(FAR_ROWS, WHITE, {**PAINT, "N": (255, 40, 40) if glow else (120, 10, 10)}), not left)


HOUSE_ROWS = [
    ".....#.....",
    "....###....",
    "...#####...",
    "..#######..",
    ".#########.",
    "###########",
    "..#######..",
    "..##...##..",
    "..##...##..",
    "..##...##..",
]


@lru_cache(maxsize=8)
def house(color=WHITE):
    return sprite(HOUSE_ROWS, color)


@lru_cache(maxsize=8)
def big_plane(color=SOFT, heading=45, size=52):
    """For planes without an airline logo; the nose points along `heading`."""
    s = 8 * size
    img = Image.new("L", (s, s))
    d = ImageDraw.Draw(img)
    def p(*pts):
        d.polygon([(x * s / 100, y * s / 100) for x, y in pts], fill=255)
    p((46, 14), (50, 4), (54, 14), (55, 88), (50, 97), (45, 88))
    p((46, 34), (54, 34), (96, 62), (96, 70), (54, 56), (46, 56), (4, 70), (4, 62))
    p((46, 76), (54, 76), (70, 88), (70, 94), (50, 88), (30, 94), (30, 88))
    img = img.rotate(-heading, Image.BICUBIC).resize((size, size), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), color + (0,))
    out.putalpha(img)
    return on_black(out)


@lru_cache(maxsize=4)
def bell(color=AMBER, size=48):
    s = size * 8
    img = Image.new("L", (s, s))
    d = ImageDraw.Draw(img)
    u = s / 48
    d.pieslice((10 * u, 6 * u, 38 * u, 34 * u), 180, 360, fill=255)
    d.polygon([(10 * u, 19 * u), (38 * u, 19 * u), (40 * u, 34 * u), (44 * u, 38 * u), (4 * u, 38 * u), (8 * u, 34 * u)], fill=255)
    d.ellipse((21 * u, 2 * u, 27 * u, 9 * u), fill=255)
    d.pieslice((19 * u, 35 * u, 29 * u, 45 * u), 0, 180, fill=255)
    out = Image.new("RGBA", (size, size), color + (0,))
    out.putalpha(img.resize((size, size), Image.LANCZOS))
    return on_black(out)


@lru_cache(maxsize=2)
def open_book(color=SOFT, w=26, h=20):
    img = Image.new("L", (w * 8, h * 8))
    d = ImageDraw.Draw(img)
    for s in (1, -1):
        x = lambda v: w * 4 + s * v * 8
        d.polygon([(x(1), 32), (x(4), 12), (x(12.4), 12), (x(12.4), 132), (x(4), 132), (x(1), 152)], fill=255)
    out = Image.new("RGBA", (w, h), color + (0,))
    out.putalpha(img.resize((w, h), Image.LANCZOS))
    return on_black(out)


def on_black(img):
    """LEDs have no grey edges to blend into: soft edges become darker colour, not see-through."""
    base = Image.new("RGBA", img.size, (0, 0, 0, 255))
    base.alpha_composite(img)
    base.putalpha(img.getchannel("A").point(lambda a: 255 if a > 40 else 0))
    return base


def logo(img, w, h):
    """Make a logo readable on LEDs: trimmed, sized, white cards removed, dark colours lifted."""
    img = img.convert("RGBA")
    if max(img.size) > 900:
        img.thumbnail((900, 900), Image.LANCZOS)
    corners = [img.getpixel(p) for p in ((0, 0), (img.width - 1, 0), (0, img.height - 1), (img.width - 1, img.height - 1))]
    if all(c[3] > 200 and min(c[:3]) > 235 for c in corners):
        # a logo on a white card: white around it becomes nothing
        r, g, b, a = img.split()
        darkest = ImageChops.darker(ImageChops.darker(r, g), b)
        img.putalpha(ImageChops.multiply(a, darkest.point(lambda v: max(0, min(255, (250 - v) * 6)))))
    box = img.getchannel("A").point(lambda a: 255 if a > 24 else 0).getbbox()
    if not box:
        return None
    img = img.crop(box)
    k = min(w / img.width, h / img.height)
    size = (max(1, round(img.width * k)), max(1, round(img.height * k)))
    # shrink colour and transparency together, so that edges don't pick up hidden colours
    img = img.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")
    a = img.getchannel("A")
    hue, sat, val = img.convert("RGB").convert("HSV").split()
    solid = a.point(lambda v: 255 if v > 128 else 0)
    hist = val.histogram(solid)
    n = sum(hist) or 1
    mean = sum(i * c for i, c in enumerate(hist)) / n
    if mean < 150:
        # dark wordmarks are drawn for white paper; on black LEDs they need light
        if mean < 70 and sum(i * c for i, c in enumerate(sat.histogram(solid))) / n < 110:
            sat, val = sat.point(lambda v: 0), val.point(lambda v: 235)
        else:
            lift = 105 if mean > 90 else 150
            val = val.point(lambda v: round(lift + v * (255 - lift) / 255))
    rgb = Image.merge("HSV", (hue, sat, val)).convert("RGB")
    # pure blues still look dim to the eye: mix in some white until they carry
    bright = sum(i * c for i, c in enumerate(rgb.convert("L").histogram(solid))) / n
    red, blue = (sum(i * c for i, c in enumerate(rgb.getchannel(ch).histogram(solid))) / n for ch in "RB")
    if bright < 120 and blue > red * 1.3:
        rgb = Image.blend(rgb, Image.new("RGB", rgb.size, WHITE), min(0.45, (120 - bright) / 150))
    out = rgb.convert("RGBA")
    out.putalpha(a)
    return on_black(out)


def cover(img, w, h):
    """A picture made small, a little crisper than it would be: there are only a few LEDs to tell it with."""
    img = img.convert("RGB")
    k = min(w / img.width, h / img.height)
    img = img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.LANCZOS)
    return img.filter(ImageFilter.UnsharpMask(1, 60, 0)).convert("RGBA")


def rgb565(img):
    """The frame as the wall wants it: 2 bytes a pixel, low byte first."""
    raw = img.tobytes()
    out = bytearray(W * H * 2)
    r, g, b = raw[0::3], raw[1::3], raw[2::3]
    out[0::2] = bytes((gg << 3 & 0xE0) | bb >> 3 for gg, bb in zip(g, b))
    out[1::2] = bytes((rr & 0xF8) | gg >> 5 for rr, gg in zip(r, g))
    return bytes(out)
