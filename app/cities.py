"""What Santa sees when he comes into a city: a small picture for every stop on his way. Each one is painted once, into 128 x 64 dots.
The line with the name and the time is above row 12, the ground begins at row 58."""
import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw

from .draw import H, W

G = 58
WHITE, SNOW, STONE, SAND, BRICK = (235, 235, 240), (205, 220, 240), (200, 170, 120), (190, 150, 80), (165, 65, 40)
GREY, DARK, STEEL, BLUE, SEA = (115, 120, 135), (48, 54, 72), (75, 95, 125), (50, 110, 210), (10, 50, 110)
GREEN, PINE, LEAF, RED, GOLD = (40, 130, 60), (18, 90, 45), (50, 150, 50), (215, 35, 35), (245, 175, 40)
LIT, WOOD, PINK, ORANGE, AQUA = (255, 205, 90), (120, 75, 35), (240, 130, 150), (235, 110, 25), (60, 185, 180)
NIGHT, ROCK, SKIN = (0, 0, 0), (85, 78, 80), (180, 120, 60)
LAMP = (116, 19)                           # the light of the lighthouse at your house


class Pen:
    def __init__(self):
        self.img = Image.new("RGBA", (W, H))
        self.d = ImageDraw.Draw(self.img)
        self.rnd = random.Random(7)

    def p(self, c, *xy):                                  # a shape from its corners
        self.d.polygon(xy, fill=c)

    def r(self, c, x0, y0, x1, y1):
        self.d.rectangle((x0, y0, x1, y1), fill=c)

    def e(self, c, x0, y0, x1, y1):
        self.d.ellipse((x0, y0, x1, y1), fill=c)

    def l(self, c, *xy, w=1):
        self.d.line(xy, fill=c, width=w)

    def a(self, c, x0, y0, x1, y1, start=180, end=360, w=1):
        self.d.arc((x0, y0, x1, y1), start, end, fill=c, width=w)

    def o(self, c, *xy):                                  # single dots
        self.d.point(xy, fill=c)

    def half(self, c, x, y, r, h=None):                   # a round roof standing on row y
        h = h or r
        self.d.pieslice((x - r, y - h, x + r, y + h), 180, 360, fill=c)

    def onion(self, c, x, y, r):                          # a Russian one, with its tip
        self.e(c, x - r, y - 2 * r + 1, x + r, y + 1)
        self.p(c, x - r + 1, y - r - 1, x + r - 1, y - r - 1, x, y - 2 * r - 3)
        self.l(GOLD, x, y - 2 * r - 6, x, y - 2 * r - 3)

    def windows(self, x0, y0, x1, y1, c=LIT, dx=2, dy=3, some=0.6):
        for y in range(y0, y1 + 1, dy):
            for x in range(x0, x1 + 1, dx):
                if self.rnd.random() < some:
                    self.o(c, x, y)

    def block(self, x, w, top, c=DARK, some=0.55):        # a house block with lights on
        self.r(c, x, top, x + w - 1, G)
        self.windows(x + 1, top + 2, x + w - 2, G - 2, some=some)

    def town(self, x0, x1, low, high, c=DARK):
        x = x0
        while x < x1:
            w = min(self.rnd.randint(5, 9), x1 - x + 1)
            self.block(x, w, G - self.rnd.randint(low, high), tuple(v + self.rnd.randint(-8, 14) for v in c))
            x += w

    def palm(self, x, h, lean=0):
        top = (x + lean, G - h)
        self.l(WOOD, x, G, x + lean // 2, G - h // 2, *top, w=1)
        for dx, dy in ((-7, 3), (-6, -2), (-2, -4), (3, -4), (7, -1), (7, 4)):
            self.l(LEAF, *top, top[0] + dx * 2 // 3, top[1] + min(dy, dy - 1), top[0] + dx, top[1] + dy)

    def pine(self, x, h):
        for k in range(3):
            y, w = G - h + k * h // 4, 2 + k * h // 7
            self.p(PINE, x, y, x - w, y + h // 2 - k, x + w, y + h // 2 - k)
        self.r(WOOD, x, G - 2, x, G)
        self.o(SNOW, x, G - h, x - 1, G - h + h // 3, x + 2, G - h + h // 2)

    def peak(self, x, w, h, c=ROCK, cap=0.35, snow=SNOW):
        y = G - h
        self.p(c, x - w // 2, G, x, y, x + w // 2, G)
        if cap:
            k, dx = h * cap, w / 2 * cap
            self.p(snow, x, y, x - dx, y + k, x - dx / 3, y + k * 0.7, x, y + k * 1.1, x + dx / 3, y + k * 0.7, x + dx, y + k)

    def volcano(self, x, w, h, c=ROCK, mouth=5):          # steep at the top and flat at the foot, with fire and smoke
        for k in range(h + 1):
            up = k / h
            half = mouth + (w / 2 - mouth) * (1 - up) ** 2.1
            wild = self.rnd.randint(-1, 1) if 0 < k < h - 2 else 0
            self.l(tuple(int(v * (0.75 + 0.35 * up)) for v in c), x - half + wild, G - k, x + half + wild, G - k)
            self.l(tuple(int(v * 0.6) for v in c), x + half * 0.35, G - k, x + half + wild, G - k)
        y = G - h
        self.p(NIGHT, x - 3, y, x + 3, y, x + 1, y + 2, x - 1, y + 2)
        self.l(ORANGE, x - 2, y + 1, x + 2, y + 1)
        self.l(RED, x - 1, y + 2, x - 3, y + 7, x - 2, y + 11, x - 6, y + 17)
        self.l(ORANGE, x - 1, y + 2, x - 3, y + 7)
        self.l(RED, x + 2, y + 2, x + 3, y + 8)
        self.o(GOLD, x - 3, y - 3, x + 2, y - 5, x + 4, y - 2, x - 1, y - 2)
        for i, (dx, dy, r) in enumerate(((1, -4, 2), (4, -7, 3), (9, -9, 4), (15, -10, 4), (21, -9, 3))):
            v = 70 - i * 9
            self.e((v, v, v + 8), x + dx - r, y + dy - r, x + dx + r, y + dy + r - 1)

    def spire(self, x, top, c=STONE, w=1, tip=GOLD):      # a slim tower
        self.r(c, x - w, top + 4, x + w, G)
        self.p(c, x - w, top + 4, x + w, top + 4, x, top)
        self.r(c, x - w - 1, top + 10, x + w + 1, top + 10)
        self.o(tip, x, top)

    def ship(self, x, sail=WHITE, hull=RED):
        self.p(hull, x - 7, G - 2, x + 7, G - 2, x + 4, G + 1, x - 4, G + 1)
        self.p(sail, x - 1, G - 4, x - 1, G - 18, x - 7, G - 4)
        self.p(sail, x + 1, G - 4, x + 1, G - 14, x + 6, G - 4)

    def columns(self, c, x0, x1, top, low, n):
        for i in range(n):
            x = round(x0 + (x1 - x0) * i / (n - 1))
            self.r(c, x, top, x + 1, low)

    def cables(self, c, x, top, reach, low, n=6):         # of a bridge, both sides of its tower
        for i in range(1, n + 1):
            self.l(c, x, top, x - reach * i // n, low)
            self.l(c, x, top, x + reach * i // n, low)

    def light(self, y=18):                                # northern lights
        for x in range(W):
            m = y + math.sin(x / 11) * 5 + math.sin(x / 5 + 1) * 2
            for k in range(9):
                self.o((0, int(150 - k * 15), int(70 + k * 8)), x, m + k) if (x + k) % 2 and m + k >= 13 else None      # not into the name

    def hut(self, x, c=SAND):                             # with a roof of palm leaves
        self.r(WOOD, x - 6, G - 7, x + 6, G)
        self.p(c, x - 10, G - 7, x + 10, G - 7, x + 3, G - 17, x - 3, G - 17)
        self.r(LIT, x - 1, G - 5, x + 1, G)

    def beach_house(self, x):                             # on poles in the water
        self.l(WOOD, x - 6, G - 6, x - 6, G + 2); self.l(WOOD, x + 6, G - 6, x + 6, G + 2)
        self.r(WOOD, x - 8, G - 12, x + 8, G - 6)
        self.p(SAND, x - 11, G - 12, x + 11, G - 12, x, G - 22)
        self.r(LIT, x - 2, G - 10, x + 2, G - 7)

    def lighthouse(self, x, h, stripes=RED, beam=True):
        for y in range(h):
            w = 3 + y * 3 // h
            self.l(stripes if y // 6 % 2 else WHITE, x - w, G - h + y, x + w, G - h + y)
        self.r(LIT, x - 2, G - h - 4, x + 2, G - h - 1)
        self.p(RED, x - 4, G - h - 4, x + 4, G - h - 4, x, G - h - 9)
        if beam:
            self.p((90, 75, 25), x - 3, G - h - 3, 0, G - h - 9, 0, G - h + 3)


CITIES = {}


def city(ground, *names, snow=False):
    """What the ground is made of, and for which stops this is the picture."""
    def add(f):
        CITIES.update({n: (f, ground, snow) for n in names})
        return f
    return add


# ---- the Pacific and Australia ----

@city(SAND, "Kiritimati")
def _(p): p.palm(28, 30, 5); p.palm(40, 24, -4); p.palm(98, 32, -6); p.hut(68)
@city(GREEN, "Chatham Islands")
def _(p): p.p(ROCK, 0, G, 0, 34, 24, 32, 38, 46, 44, G); p.l(WOOD, 84, G, 86, 44); p.e(PINE, 82, 34, 112, 45); p.l(WOOD, 58, G, 59, 50); p.e(PINE, 56, 44, 74, 51)
@city(SEA, "Auckland")
def _(p): p.town(8, 96, 8, 22); p.r(GREY, 58, 26, 60, G); p.p(STEEL, 54, 28, 64, 28, 62, 34, 56, 34); p.r(LIT, 55, 30, 63, 30); p.l(WHITE, 59, 13, 59, 26); p.ship(108)
@city(GREEN, "Wellington")
def _(p):
    p.e(PINE, -20, 30, 70, 90); p.e((25, 80, 50), 60, 36, 150, 90)
    for i in range(6): p.r(STONE if i % 2 else GREY, 46 + i, 52 - i * 6, 82 - i, 57 - i * 6); p.windows(48 + i, 54 - i * 6, 80 - i, 54 - i * 6, some=0.9)
    p.r(RED, 14, 40, 26, 45); p.o(LIT, 16, 42, 19, 42, 22, 42, 25, 42); p.l(GREY, 0, 52, 40, 36)
@city(GREEN, "Christchurch")
def _(p): p.peak(24, 60, 30); p.peak(106, 56, 26); p.p(STONE, 44, G, 64, 20, 84, G); p.p(BLUE, 54, 46, 64, 28, 74, 46); p.p(RED, 58, 46, 64, 36, 70, 46); p.r(LIT, 61, 50, 67, G); p.l(WHITE, 64, 13, 64, 20); p.l(WHITE, 62, 15, 66, 15)
@city(SEA, "Tonga")
def _(p): p.palm(14, 28, 4); p.palm(116, 30, -5); p.r(STEEL, 62, 44, 67, G); p.p(STEEL, 65, 46, 40, 34, 46, 28, 58, 32, 65, 38, 72, 32, 84, 28, 90, 34); p.o(WHITE, 56, 57, 60, 55, 70, 55, 74, 57)
@city(SAND, "Suva")
def _(p): p.palm(24, 32, -4); p.hut(58); p.hut(90, (160, 120, 60)); p.palm(116, 28, 3)
@city(SEA, "Majuro")
def _(p): p.palm(100, 30, 6); p.palm(114, 24, -3); p.e(SAND, 88, 55, 130, 66); p.p(WOOD, 34, 53, 66, 53, 60, 57, 40, 57); p.l(WOOD, 50, 53, 50, 18); p.p(ORANGE, 50, 18, 74, 50, 50, 50); p.l(WOOD, 26, 57, 44, 57)
@city(SEA, "Sydney")
def _(p):
    p.a(STEEL, 62, 24, 136, 90, w=2); p.r(STEEL, 62, 46, 127, 47); p.r(STONE, 62, 38, 67, G)
    for x in range(72, 128, 6): p.l(STEEL, x, 30 + abs(x - 99) // 5, x, 46)
    p.r(STONE, 4, 53, 58, G)
    for x, h in ((8, 14), (18, 20), (30, 26), (44, 18)): p.p(WHITE, x, 53, x + 2, 53 - h // 2, x + 13, 53 - h, x + 12, 53); p.l(GREY, x + 13, 53 - h, x + 9, 53)
@city(GREY, "Melbourne")
def _(p): p.town(70, 127, 16, 32); p.r(GOLD, 6, 40, 62, G); p.windows(8, 44, 60, 54, BRICK, 4, 5, 1); p.half(AQUA, 34, 40, 9, 12); p.l(GOLD, 34, 20, 34, 28); p.r(GREEN, 72, 48, 108, 57); p.r(LIT, 75, 50, 105, 53); p.r(WHITE, 72, 47, 108, 47); p.l(GREY, 90, 47, 96, 40)
@city(SEA, "Hobart")
def _(p): p.p(ROCK, 0, G, 30, 30, 56, 20, 82, 24, 127, 48, 127, G); p.p(SNOW, 44, 25, 56, 20, 82, 24, 70, 27, 58, 25); p.ship(36); p.ship(66, GOLD, BLUE); p.ship(100, WHITE, GREEN)
@city(SAND, "Noumea")
def _(p):
    for x, h in ((36, 26), (56, 38), (78, 30)):
        for k in range(5): p.a(WOOD, x - 10 + k * 2, G - h, x + 14 - k, G + h, 180, 280)
        p.a(SAND, x - 10, G - h, x + 14, G + h, 180, 290, 2)
    p.palm(14, 28, 3); p.palm(114, 32, -5)
@city(SAND, "Adelaide")
def _(p): _kangaroo(p, 44, 1); _kangaroo(p, 86, .7); p.l(WOOD, 112, G, 112, 40); p.e(PINE, 102, 30, 124, 42)
def _kangaroo(p, x, k):
    c, q = SKIN, lambda *v: [x + n * k if i % 2 == 0 else G - n * k for i, n in enumerate(v)]
    p.p(c, *q(-6, 2, 6, 6, 10, 18, 7, 26, 2, 24, -6, 12)); p.p(c, *q(5, 24, 12, 34, 9, 24)); p.p(c, *q(8, 30, 18, 33, 17, 37, 10, 38)); p.l(c, *q(10, 38, 9, 44), w=2); p.l(c, *q(-5, 8, -16, 3, -24, 2), w=3); p.l(c, *q(-2, 4, 10, 0), w=3); p.l(c, *q(8, 22, 14, 18), w=2)
@city(SEA, "Brisbane")
def _(p):
    p.town(0, 127, 6, 18); p.r(GREY, 0, 48, 127, 49)
    for x in (34, 94): p.p(GREY, x - 14, 48, x, 24, x + 14, 48, x + 11, 48, x, 28, x - 11, 48); p.r(GREY, x - 1, 24, x + 1, G)
    p.l(GREY, 48, 48, 64, 40, 80, 48); p.l(GREY, 34, 25, 64, 40, 94, 25)
@city(SAND, "Guam")
def _(p):
    for x in (36, 60, 84): p.p(STONE, x - 4, G, x - 3, 38, x + 3, 38, x + 4, G); p.p(STONE, x - 8, 31, x + 8, 31, x + 5, 38, x - 5, 38)
    p.palm(14, 30, 3); p.palm(112, 34, -5)
@city(SAND, "Darwin")
def _(p): p.e(ORANGE, 78, 22, 104, 48); p.p(GREEN, 14, G, 22, 52, 44, 49, 78, 49, 100, 52, 116, 53, 100, 55, 84, 56, 80, G); p.p(GREEN, 86, 50, 118, 44, 120, 47, 92, 53); p.o(LIT, 88, 49); p.l(WHITE, 96, 52, 116, 49); p.l(GREEN, 14, G, 2, 54, w=2); [p.p(PINE, x, 49, x + 2, 46, x + 4, 49) for x in range(28, 80, 6)]; p.palm(12, 34, 3)


# ---- Asia ----

@city(GREY, "Osaka", snow=True)
def _(p):
    p.p(STONE, 34, G, 40, 46, 88, 46, 94, G)
    for i, (w, y) in enumerate(((24, 46), (19, 37), (14, 28))): p.r(WHITE, 64 - w + 4, y - 6, 64 + w - 4, y); p.windows(64 - w + 7, y - 3, 64 + w - 7, y - 3, LIT, 4, 3, 1); p.p((40, 120, 100), 64 - w - 3, y - 5, 64 + w + 3, y - 5, 64 + w - 7, y - 10, 64 - w + 7, y - 10)
    p.o(GOLD, 58, 17, 70, 17, 57, 16, 71, 16); p.pine(14, 22); p.pine(112, 26)
@city(GREY, "Tokyo")
def _(p):
    p.peak(96, 76, 36, (60, 75, 120), .4); p.town(0, 26, 8, 20); p.town(62, 127, 6, 13)
    p.p(RED, 32, G, 42, 34, 44, 34, 38, G); p.p(RED, 58, G, 48, 34, 46, 34, 52, G); p.p(RED, 42, 34, 48, 34, 46, 16, 44, 16); p.r(WHITE, 40, 38, 50, 40); p.r(WHITE, 43, 26, 47, 27); p.l(RED, 45, 12, 45, 16); p.a(RED, 38, 48, 52, 66); p.l(RED, 36, 47, 54, 47)
@city(SNOW, "Sapporo", snow=True)
def _(p): p.r(WHITE, 44, 40, 86, G); p.p(RED, 40, 41, 65, 28, 90, 41); p.r(WHITE, 58, 20, 72, 36); p.p(RED, 55, 21, 65, 12, 75, 21); p.e(GOLD, 61, 24, 69, 32); p.l(NIGHT, 65, 28, 65, 25); p.l(NIGHT, 65, 28, 68, 28); p.windows(48, 45, 82, 52, LIT, 5, 5, 1); p.pine(16, 28); p.pine(30, 20); _snowman(p, 106)
def _snowman(p, x): p.e(WHITE, x - 7, 45, x + 7, 59); p.e(WHITE, x - 5, 35, x + 5, 45); p.o(NIGHT, x - 2, 39, x + 2, 39, x, 49, x, 53); p.l(ORANGE, x, 41, x + 3, 41); p.r(DARK, x - 4, 34, x + 4, 34); p.r(DARK, x - 3, 29, x + 3, 34); p.l(RED, x - 5, 45, x + 5, 45)
@city(SNOW, "Seoul", snow=True)
def _(p): p.e(PINE, 60, 38, 140, 90); p.r(GREY, 99, 24, 101, 40); p.p(STEEL, 94, 24, 106, 24, 104, 29, 96, 29); p.l(WHITE, 100, 13, 100, 24); p.r(STONE, 14, 46, 74, G); p.a(NIGHT, 38, 49, 50, 68, w=6); p.p(NIGHT, 38, G, 38, 54, 50, 54, 50, G); p.r(RED, 18, 38, 70, 45); p.p((40, 100, 90), 8, 38, 80, 38, 70, 31, 18, 31); p.r(RED, 24, 28, 64, 31); p.p((40, 100, 90), 16, 28, 72, 28, 62, 21, 26, 21); p.windows(22, 41, 68, 41, GOLD, 5, 3, 1)
@city(GREEN, "Beijing", snow=True)
def _(p):
    p.r(WHITE, 34, 54, 94, G); p.r(WHITE, 40, 50, 88, 54)
    for w, y in ((20, 50), (16, 39), (11, 29)): p.r(RED, 64 - w + 3, y - 6, 64 + w - 3, y); p.windows(64 - w + 5, y - 3, 64 + w - 5, y - 3, GOLD, 3, 3, 1); p.p(BLUE, 64 - w - 2, y - 5, 64 + w + 2, y - 5, 64 + w - 6, y - 10, 64 - w + 6, y - 10)
    p.p(BLUE, 58, 20, 70, 20, 64, 15); p.o(GOLD, 64, 14, 64, 13); p.pine(16, 20); p.pine(112, 22)
@city(SEA, "Shanghai")
def _(p): p.town(0, 40, 10, 24); p.town(90, 127, 10, 26); p.p(STEEL, 74, G, 76, 18, 80, 13, 86, 20, 88, G); p.windows(78, 20, 85, 55, some=.5); p.l(PINK, 48, G, 55, 40); p.l(PINK, 62, G, 55, 40); p.r(GREY, 54, 20, 56, G); p.e(PINK, 48, 38, 62, 50); p.e(PINK, 51, 22, 59, 30); p.l(WHITE, 55, 13, 55, 22)
@city(SEA, "Hong Kong")
def _(p): p.e(PINE, -10, 26, 137, 90); p.town(0, 127, 12, 30); p.p(STEEL, 84, G, 84, 22, 89, 15, 94, 22, 94, G); p.l(WHITE, 84, 34, 94, 46); p.l(WHITE, 94, 34, 84, 46); p.p(WOOD, 26, 55, 58, 55, 52, 60, 32, 60); [p.p(RED, x, 54, x, 54 - h, x + 9, 58 - h, x + 11, 54) for x, h in ((28, 16), (40, 22))]
@city(GREY, "Taipei")
def _(p):
    p.town(0, 48, 6, 16); p.town(80, 127, 6, 16); p.r(AQUA, 58, 52, 70, G)
    for i in range(7): y = 52 - i * 5; p.p(AQUA, 59, y, 69, y, 71, y - 5, 57, y - 5); p.l(LIT, 59, y - 1, 69, y - 1)
    p.r(AQUA, 61, 14, 67, 17); p.l(WHITE, 64, 12, 64, 14)
@city(SEA, "Manila")
def _(p):
    p.palm(110, 32, -5); p.palm(122, 24, -3); p.p(WOOD, 36, 54, 82, 54, 74, G, 44, G); p.l(WOOD, 58, 54, 58, 14)
    for i, c in enumerate((RED, GOLD, GREEN, BLUE, PINK)): p.p(c, 58, 14, 58 + i * 5, 50, 63 + i * 5, 50)
    p.l(WOOD, 26, G, 48, G)
@city(SEA, "Singapore")
def _(p):
    for x in (52, 76, 100): p.p(STEEL, x, G, x + 3, 28, x + 9, 28, x + 14, G); p.windows(x + 4, 31, x + 9, 54, some=.7)
    p.p(WHITE, 46, 27, 122, 27, 116, 22, 52, 23); p.o(LEAF, *[v for x in range(56, 114, 5) for v in (x, 21)]); p.p(WHITE, 16, G, 18, 40, 28, 40, 30, G); p.e(WHITE, 14, 30, 30, 43); p.p(AQUA, 14, 38, 6, 42, 3, 50, 4, G, 6, G, 7, 46, 14, 41); p.o(NIGHT, 18, 35)
@city(SEA, "Perth")
def _(p): p.town(60, 127, 12, 32); p.e(DARK, 14, 46, 46, 60); p.p(DARK, 40, 48, 54, 42, 46, 54); p.l((90, 95, 115), 18, 50, 14, 40, 16, 32, 22, 28, 26, 30, w=3); p.p(RED, 25, 29, 32, 31, 25, 33); p.o(WHITE, 22, 28); p.a((90, 95, 115), 24, 47, 44, 58, 180, 330)
@city(SEA, "Hanoi")
def _(p):
    p.e(GREEN, 38, 54, 92, 66); p.r(STONE, 50, 46, 80, 56); p.r(STONE, 54, 36, 76, 45); p.r(STONE, 58, 28, 72, 35); p.p(BRICK, 54, 28, 76, 28, 65, 20)
    [p.half(NIGHT, x, 55, 2, 5) for x in (55, 65, 75)]; [p.half(NIGHT, x, 44, 2, 4) for x in (60, 70)]; p.o(RED, 65, 32); p.e(PINE, 4, 34, 24, 50); p.l(WOOD, 14, 46, 14, G); p.e(PINE, 104, 30, 126, 48); p.l(WOOD, 115, 44, 115, G)
@city(SEA, "Bangkok")
def _(p):
    for x, h, w in ((34, 26, 7), (94, 26, 7), (64, 44, 12)):
        p.p(STONE, x - w, G, x - w * .6, G - h * .35, x - w * .3, G - h * .6, x, G - h, x + w * .3, G - h * .6, x + w * .6, G - h * .35, x + w, G); p.l(GOLD, x, G - h - 1, x, G - h + 4)
        for k in range(3): p.l(GOLD, x - w * (1 - k * .28), G - h * k * .22 - 1, x + w * (1 - k * .28), G - h * k * .22 - 1); p.o(PINK, x - 2, G - h * k * .2 - 4, x + 2, G - h * k * .2 - 4)
    p.palm(12, 22, 2); p.palm(116, 24, -2)
@city(GREEN, "Jakarta")
def _(p): p.town(0, 40, 8, 20); p.town(88, 127, 8, 24); p.p(WHITE, 48, 50, 80, 50, 72, G, 56, G); p.p(WHITE, 62, 50, 63, 22, 65, 22, 66, 50); p.r(WHITE, 60, 21, 68, 22); p.p(GOLD, 61, 20, 60, 17, 64, 12, 68, 17, 67, 20)
@city(GREEN, "Yangon")
def _(p):
    for x, w, h in ((28, 9, 18), (100, 9, 18), (46, 6, 13), (82, 6, 13), (64, 20, 43)): p.p(GOLD, x - w, G, x - w * .8, G - h * .2, x - w * .45, G - h * .4, x - w * .2, G - h * .6, x, G - h, x + w * .2, G - h * .6, x + w * .45, G - h * .4, x + w * .8, G - h * .2, x + w, G); p.l((180, 110, 15), x - w * .7, G - h * .2, x + w * .7, G - h * .2); p.l((180, 110, 15), x - w * .4, G - h * .4, x + w * .4, G - h * .4)
    p.o(WHITE, 64, 14)
@city(GREEN, "Dhaka")
def _(p): [p.p(c, 64 - w, G, 64, y, 64 + w, G) for w, y, c in ((40, 40, GREY), (30, 32, (140, 145, 160)), (20, 23, (170, 175, 190)), (10, 14, WHITE))]; p.r(BRICK, 14, 55, 114, G); p.r(AQUA, 56, 57, 72, G); p.palm(12, 24, 2)
@city(SNOW, "Kathmandu", snow=True)
def _(p):
    p.peak(20, 60, 40); p.peak(108, 64, 44); p.r(WHITE, 34, 53, 94, G); p.half(WHITE, 64, 53, 22, 18); p.r(GOLD, 57, 26, 71, 35); p.o(NIGHT, 60, 30, 61, 30, 67, 30, 68, 30, 64, 32); p.l(RED, 59, 28, 62, 28); p.l(RED, 66, 28, 69, 28); p.p(GOLD, 58, 25, 70, 25, 64, 13)
    [p.o(c, 64 + s * (4 + i * 5), 17 + i * 4 + 1) for s in (-1, 1) for i, c in enumerate((BLUE, WHITE, RED, GREEN, GOLD, BLUE, WHITE, RED))]
@city(GREEN, "Kolkata")
def _(p):
    p.r(STEEL, 0, 49, 127, 50); [p.p(STEEL, x - 3, G, x - 1, 20, x + 1, 20, x + 3, G) for x in (32, 96)]; p.l(STEEL, 0, 48, 32, 20, 64, 38, 96, 20, 127, 48, w=2); [p.l(STEEL, x, 49, x, 20 + abs(abs(x - 64) - 32) * .55) for x in range(4, 128, 6)]; p.r(GOLD, 52, 45, 76, 48); p.o(NIGHT, 55, 46, 60, 46, 65, 46, 70, 46, 74, 46)
@city(GREEN, "Delhi")
def _(p): p.r(STONE, 42, 22, 86, G); p.r(NIGHT, 55, 36, 73, G); p.half(NIGHT, 64, 37, 9); p.r(SAND, 40, 26, 88, 27); p.r(STONE, 48, 17, 80, 21); p.r(SAND, 54, 14, 74, 16); p.r(BRICK, 46, 32, 51, 52); p.r(BRICK, 77, 32, 82, 52); p.e(PINE, 4, 42, 26, 56); p.e(PINE, 102, 42, 124, 56); p.o(ORANGE, 64, 55, 64, 56, 63, 57, 65, 57)
@city(SEA, "Mumbai")
def _(p): p.r(STONE, 36, 30, 92, G); [p.r(STONE, x, 22, x + 5, 30) or p.half(STONE, x + 2.5, 22, 3) for x in (44, 79)]; p.r(STONE, 50, 24, 78, 30); p.half(SAND, 64, 25, 8, 5); p.r(NIGHT, 56, 42, 72, G); p.half(NIGHT, 64, 42, 8, 8); [p.r(NIGHT, x, 46, x + 6, G) or p.half(NIGHT, x + 3, 46, 3) for x in (42, 80)]; p.ship(16, ORANGE); p.ship(112, WHITE, BLUE)
@city(GREEN, "Bangalore")
def _(p): p.r(STONE, 16, 38, 112, G); p.columns(WHITE, 48, 78, 38, G, 7); p.p(STONE, 44, 37, 84, 37, 80, 32, 48, 32); p.r(STONE, 54, 27, 74, 32); p.half(STONE, 64, 27, 9, 10); p.l(GOLD, 64, 13, 64, 17); [p.half(STONE, x, 38, 5) for x in (22, 106)]; p.windows(20, 42, 44, 54, LIT, 4, 6, 1); p.windows(84, 42, 108, 54, LIT, 4, 6, 1)
@city(SAND, "Karachi")
def _(p): p.p(WHITE, 40, G, 44, 36, 84, 36, 88, G); p.half(WHITE, 64, 36, 18, 19); p.r(NIGHT, 58, 48, 70, G); p.p(NIGHT, 58, 48, 64, 41, 70, 48); p.l(GOLD, 64, 13, 64, 17); p.palm(16, 24, 2); p.palm(112, 24, -2)
@city(GREEN, "Lahore")
def _(p): p.r(BRICK, 30, 42, 98, G); [p.half(WHITE, x, 42, r, h) for x, r, h in ((44, 8, 12), (84, 8, 12), (64, 11, 17))]; [p.l(GOLD, x, y, x, y + 3) for x, y in ((44, 28), (84, 28), (64, 22))]; p.r(WHITE, 58, 46, 70, G); p.r(NIGHT, 61, 50, 67, G); [p.spire(x, 14, BRICK, 2, WHITE) for x in (14, 114)]; p.windows(34, 48, 54, 54, LIT, 5, 5, 1); p.windows(76, 48, 96, 54, LIT, 5, 5, 1)
@city(SAND, "Tashkent")
def _(p): p.r(STONE, 46, 26, 82, G); p.r(BLUE, 50, 29, 78, 32); p.r(NIGHT, 56, 40, 72, G); p.p(NIGHT, 56, 40, 64, 33, 72, 40); [p.r(STONE, x, 40, x + 18, G) or p.half(AQUA, x + 9, 40, 8, 13) for x in (22, 88)]; [p.spire(x, 18, STONE, 2, AQUA) for x in (12, 116)]
@city(SEA, "Maldives")
def _(p): [p.beach_house(x) for x in (28, 60, 92)]; p.l(WOOD, 14, G - 5, 112, G - 5); p.palm(118, 30, -4)
@city(SAND, "Kabul", snow=True)
def _(p): p.peak(22, 64, 38); p.peak(74, 70, 30); p.peak(112, 60, 40); p.r(WHITE, 44, 44, 84, G); p.half(BLUE, 64, 44, 12, 15); p.r(NIGHT, 61, 50, 67, G); p.spire(38, 22, WHITE, 1, BLUE); p.spire(90, 22, WHITE, 1, BLUE)
@city(SEA, "Dubai")
def _(p): p.town(30, 100, 8, 20); p.p(STEEL, 58, G, 59, 40, 61, 40, 61, 28, 63, 28, 64, 12, 65, 28, 67, 28, 67, 40, 69, 40, 70, G); p.windows(61, 30, 67, 55, some=.7); p.p(WHITE, 100, G, 100, 20, 114, 34, 118, 46, 118, G); p.l(BLUE, 100, 20, 100, G); p.l(BLUE, 101, 42, 117, 42); p.palm(12, 24, 2); p.palm(22, 18, -2)
@city(GREEN, "Tbilisi", snow=True)
def _(p): p.p(ROCK, 30, G, 44, 38, 100, 34, 127, 44, 127, G); p.r(STONE, 48, 28, 98, 38); [p.r(STONE, x, 22, x + 7, 38) for x in (46, 68, 92)]; [p.r(NIGHT, x, 22, x + 1, 23) for x in (48, 51, 70, 73, 94, 97)]; p.r(STONE, 8, 42, 28, G); p.r(STONE, 13, 32, 23, 42); p.p(AQUA, 11, 32, 25, 32, 18, 20); p.l(GOLD, 18, 16, 18, 20); p.o(LIT, 18, 37, 18, 48)
@city(SAND, "Mauritius")
def _(p): p.p(PINE, 60, G, 74, 30, 92, 24, 108, 30, 127, 48, 127, G); p.palm(116, 34, -5); p.e(GREY, 20, 38, 46, 54); p.e(GREY, 38, 26, 50, 38); p.p(GREY, 38, 40, 46, 32, 46, 44); p.p(SAND, 47, 29, 60, 34, 58, 39, 53, 36, 47, 36); p.o(NIGHT, 45, 30); p.p(WHITE, 14, 38, 24, 38, 22, 46); p.l(ORANGE, 30, 54, 30, G, 33, G); p.l(ORANGE, 38, 54, 38, G, 41, G)
@city(GREEN, "Tehran", snow=True)
def _(p): p.peak(20, 66, 34); p.peak(110, 70, 38); p.p(WHITE, 40, G, 54, 38, 56, 18, 72, 18, 74, 38, 88, G); p.p(NIGHT, 52, G, 60, 46, 64, 41, 68, 46, 76, G); [p.l(GREY, x, 20, x, 36) for x in (59, 62, 66, 69)]; p.r(AQUA, 57, 15, 71, 17)


# ---- Europe, Africa and the Middle East ----

@city(SNOW, "Moscow", snow=True)
def _(p):
    p.r(BRICK, 28, 44, 100, G); p.windows(32, 48, 96, 54, WHITE, 6, 5, 1)
    for x, y, r, c in ((36, 40, 5, GREEN), (50, 34, 5, BLUE), (78, 34, 5, GOLD), (92, 40, 5, RED)): p.r(BRICK, x - 3, y, x + 3, 46); p.onion(c, x, y, r); p.l(WHITE, x - 4, y - 2, x + 2, y - 8)
    p.r(BRICK, 60, 30, 68, 46); p.p(BRICK, 58, 31, 70, 31, 64, 18); p.onion(GOLD, 64, 21, 2); p.r(BRICK, 112, 30, 120, G); p.p(GREEN, 111, 30, 121, 30, 116, 18); p.o(RED, 116, 17, 115, 17, 117, 17, 116, 16)
@city(SEA, "Istanbul")
def _(p): p.r(STONE, 26, 46, 102, G); p.half(STEEL, 64, 40, 17, 18); p.r(STONE, 46, 40, 82, 46); [p.half(STEEL, x, 46, 10, 9) for x in (38, 90)]; p.l(GOLD, 64, 17, 64, 22); [p.spire(x, y, WHITE) for x, y in ((12, 20), (26, 14), (102, 14), (116, 20))]; p.windows(32, 50, 96, 54, LIT, 4, 4, 1)
@city(GREEN, "Nairobi")
def _(p): _acacia(p, 100, 30); _acacia(p, 22, 22); p.town(108, 127, 8, 14); _giraffe(p, 58)
def _acacia(p, x, h): p.l(WOOD, x, G, x, G - h + 6, w=2); p.l(WOOD, x, G - h // 2, x - 8, G - h + 4); p.l(WOOD, x, G - h // 2, x + 8, G - h + 4); p.e(PINE, x - 17, G - h - 3, x + 17, G - h + 5)
def _giraffe(p, x):
    p.e(GOLD, x - 10, 36, x + 10, 47); [p.l(GOLD, x + dx, 44, x + dx, G) for dx in (-9, -7, 6, 8)]; p.l(GOLD, x + 8, 40, x + 15, 18, w=3); p.e(GOLD, x + 13, 14, x + 23, 19); p.l(GOLD, x + 15, 11, x + 15, 15); p.l(GOLD, x - 10, 40, x - 13, 48)
    p.o(WOOD, *[v for a in ((-6, 39), (-2, 42), (2, 39), (6, 42), (-5, 44), (3, 45), (10, 34), (12, 28), (13, 23), (9, 38)) for v in (x + a[0], a[1], x + a[0] + 1, a[1])]); p.o(NIGHT, x + 18, 16)
@city(GREEN, "Addis Ababa")
def _(p): p.peak(96, 80, 26, (60, 90, 60), 0); [p.r(STONE, x - 8, 46, x + 8, G) or p.p(WOOD, x - 12, 46, x + 12, 46, x, 30) or p.r(LIT, x - 2, 50, x + 2, G) for x in (40, 72)]; _acacia(p, 110, 30); _acacia(p, 12, 26)
@city(SNOW, "Helsinki", snow=True)
def _(p): p.r(WHITE, 34, 40, 94, G); p.p(SNOW, 48, 40, 80, 40, 64, 33); p.columns(GREY, 50, 77, 42, 54, 6); p.r(WHITE, 57, 27, 71, 35); p.half(GREEN, 64, 27, 9, 11); p.l(GOLD, 64, 12, 64, 16); [p.r(WHITE, x - 3, 34, x + 3, 40) or p.half(GREEN, x, 34, 4, 5) for x in (40, 88)]; p.r(GREY, 28, 55, 100, G); p.pine(14, 26); p.pine(114, 28)
@city(SNOW, "Kyiv", snow=True)
def _(p): p.r((70, 130, 200), 28, 42, 100, G); [p.r(WHITE, x - 3, y, x + 3, 42) or p.onion(GOLD, x, y, r) for x, y, r in ((36, 38, 4), (50, 34, 4), (78, 34, 4), (92, 38, 4), (64, 28, 6))]; p.windows(32, 46, 96, 54, WHITE, 6, 4, 1); p.r(WHITE, 60, 48, 68, G); p.pine(14, 22); p.pine(114, 24)
@city(SAND, "Athens")
def _(p): p.p(ROCK, 10, G, 24, 46, 106, 46, 120, G); p.r(STONE, 32, 42, 96, 46); p.columns(WHITE, 35, 91, 28, 41, 8); p.r(STONE, 32, 24, 96, 27); p.p(WHITE, 32, 23, 96, 23, 64, 14)
@city(SAND, "Cairo")
def _(p):
    for x, w, h in ((98, 44, 26), (54, 68, 42), (18, 34, 20)): p.p(SAND, x - w / 2, G, x, G - h, x + w / 2, G); p.p((120, 90, 45), x, G - h, x + w / 2, G, x + w / 8, G)
    p.l(SKIN, 96, 50, 104, 50, w=5); p.e(SKIN, 97, 44, 103, 50); p.l(SKIN, 105, 49, 109, 43, 113, 43, w=2); [p.l(SKIN, x, 52, x, G) for x in (95, 98, 103, 106)]
@city(SAND, "Bethlehem")
def _(p): p.p(GOLD, 64, 12, 66, 20, 74, 22, 66, 24, 64, 36, 62, 24, 54, 22, 62, 20); p.p((90, 70, 20), 63, 36, 65, 36, 70, 50, 58, 50); p.p(WOOD, 44, 50, 64, 41, 84, 50, 84, 53, 64, 44, 44, 53); p.l(WOOD, 48, 50, 48, G, w=2); p.l(WOOD, 80, 50, 80, G, w=2); p.r(LIT, 58, 54, 70, G); p.r(WOOD, 59, 56, 69, G); p.r(STONE, 4, 44, 22, G); p.half(STONE, 13, 44, 7); p.r(STONE, 104, 42, 124, G); p.o(LIT, 9, 50, 16, 50, 109, 48, 118, 48, 113, 52); p.palm(32, 22, 2); p.palm(96, 20, -2)
@city(SEA, "Cape Town")
def _(p): p.p(ROCK, 0, G, 14, 26, 86, 24, 100, 40, 108, 32, 127, G); p.p((60, 90, 60), 0, G, 8, 44, 100, 46, 127, G); p.l(WHITE, 14, 25, 86, 23, w=2); p.town(24, 90, 3, 9); [p.e(DARK, x - 3, 46, x + 3, 58) or p.e(WHITE, x - 1, 48, x + 2, 57) or p.e(DARK, x - 2, 42, x + 3, 47) or p.o(ORANGE, x + 4, 45, x, 59) for x in (104, 116)]
@city(GREEN, "Johannesburg")
def _(p): p.town(66, 127, 8, 22); p.r(GREY, 98, 22, 101, G); p.r(STEEL, 95, 20, 104, 26); p.l(RED, 99, 12, 99, 20); _elephant(p, 34)
def _elephant(p, x): c = (120, 115, 125); p.e(c, x - 20, 32, x + 12, 52); [p.r(c, x + dx, 46, x + dx + 4, G) for dx in (-18, -11, 0, 7)]; p.e(c, x + 6, 28, x + 22, 44); p.l(c, x + 20, 38, x + 24, 48, x + 23, 55, w=3); p.e((90, 86, 98), x + 3, 29, x + 13, 43); p.l(WHITE, x + 19, 43, x + 27, 45); p.o(NIGHT, x + 17, 34); p.l(c, x - 20, 40, x - 23, 49)
@city(SNOW, "Stockholm", snow=True)
def _(p): p.r(BRICK, 22, 42, 80, G); p.windows(26, 46, 76, 54, LIT, 4, 5, .9); p.p(AQUA, 20, 42, 82, 42, 78, 38, 24, 38); p.r(BRICK, 80, 22, 92, G); p.r(AQUA, 82, 17, 90, 21); p.l(GOLD, 86, 11, 86, 17); p.o(GOLD, 84, 13, 88, 13); p.windows(83, 27, 90, 52, LIT, 3, 6, 1); [p.r(c, x, 46, x + 7, G) or p.p(BRICK, x - 1, 46, x + 8, 46, x + 3.5, 40) for x, c in ((98, GOLD), (106, ORANGE), (114, PINK))]; p.pine(10, 20)
@city(SNOW, "Berlin", snow=True)
def _(p): p.r(GREY, 107, 28, 109, G); p.e(STEEL, 102, 22, 114, 34); p.l(RED, 108, 12, 108, 22); p.town(88, 127, 5, 10); p.r(STONE, 20, 30, 84, 36); p.columns(STONE, 22, 80, 36, G, 6); p.r(STONE, 20, 36, 26, G); p.r(STONE, 78, 36, 84, G); p.r(STONE, 38, 24, 66, 30); p.p(AQUA, 44, 23, 60, 23, 58, 18, 46, 18); p.l(AQUA, 52, 13, 52, 18); p.l(AQUA, 49, 16, 55, 16)
@city(SNOW, "Munich", snow=True)
def _(p): p.peak(18, 70, 30); p.peak(110, 76, 34); p.r(BRICK, 34, 40, 96, G); p.p((150, 50, 30), 32, 41, 98, 41, 92, 30, 40, 30); [p.r(BRICK, x, 22, x + 10, G) or p.half(AQUA, x + 5, 22, 5, 7) or p.l(GOLD, x + 5, 12, x + 5, 15) or p.windows(x + 3, 27, x + 8, 50, LIT, 4, 6, 1) for x in (48, 70)]
@city(GREEN, "Paris")
def _(p):
    p.town(0, 34, 5, 11, (70, 66, 74)); p.town(94, 127, 5, 11, (70, 66, 74)); c = (205, 150, 75)
    p.p(c, 44, G, 56, 42, 61, 26, 63, 14, 65, 14, 67, 26, 72, 42, 84, G, 76, G, 70, 48, 58, 48, 52, G); p.a(c, 52, 48, 76, 68, 180, 360, 2); p.r(LIT, 53, 42, 75, 43); p.r(LIT, 59, 29, 69, 30); p.l(LIT, 64, 12, 64, 15)
    [p.o(LIT, x, y) for x, y in ((63, 20), (65, 23), (62, 34), (66, 34), (64, 37), (60, 39), (68, 39), (57, 46), (71, 46), (53, 52), (75, 52), (49, 55), (79, 55))]; [p.o(NIGHT, x, y) for x, y in ((64, 33), (62, 38), (66, 38), (64, 41), (64, 26), (59, 45), (69, 45), (64, 46))]
@city(GREEN, "Rome")
def _(p):
    p.p(STONE, 22, G, 22, 24, 30, 20, 74, 20, 84, 32, 104, 36, 106, G); c = (150, 118, 75); p.p(c, 84, 32, 104, 36, 106, G, 84, G)
    for y, h in ((56, 7), (45, 6), (34, 5)):
        for x in range(26, 102, 7):
            if y - h > (22 if x < 76 else 33 if x < 86 else 37): p.r(NIGHT, x, y - h + 2, x + 3, y); p.r(NIGHT, x + 1, y - h, x + 2, y); p.o(LIT, x + 1, y)
    [p.l(SAND, 22, y, 104 if y > 38 else 82, y) for y in (47, 36, 26)]; [p.l(WOOD, x, G, x, 44) or p.e(PINE, x - 8, 36, x + 8, 45) for x in (10, 117)]
@city(GREEN, "Madrid")
def _(p): p.r(STONE, 20, 30, 108, G); p.r(STONE, 46, 22, 82, 30); p.p(STONE, 50, 22, 78, 22, 64, 15); [p.r(NIGHT, x, 42, x + 9, G) or p.half(NIGHT, x + 4.5, 42, 4.5) for x in (42, 59, 76)]; [p.r(NIGHT, x, 44, x + 7, G) for x in (26, 94)]; p.columns(WHITE, 37, 89, 32, G, 4); p.r(WHITE, 20, 30, 108, 31); p.o(LIT, 64, 18)
@city(SEA, "Lagos")
def _(p): p.town(0, 36, 8, 24); p.town(96, 127, 8, 20); p.r(GREY, 0, 49, 127, 50); p.p(WHITE, 62, G, 64, 14, 66, G); p.cables(WHITE, 64, 16, 54, 49, 8); p.palm(120, 24, -3)
@city(SAND, "Dakar")
def _(p): p.r(WOOD, 54, 34, 70, G); p.p(WOOD, 50, G, 54, 50, 70, 50, 74, G); [p.l(WOOD, 62, 36, x, y, w=3) or p.e(PINE, x - 8, y - 5, x + 8, y + 3) for x, y in ((36, 26), (50, 18), (74, 18), (90, 26))]; p.hut(108); p.hut(18)
@city(SEA, "Lisbon")
def _(p): p.p((90, 70, 60), 0, 48, 127, 30, 127, G, 0, G); [p.r(c, x, y, x + 9, G) or p.p(BRICK, x - 1, y, x + 10, y, x + 4.5, y - 5) or p.windows(x + 2, y + 3, x + 7, G - 8, LIT, 4, 5, 1) for x, y, c in ((74, 28, WHITE), (86, 25, PINK), (98, 22, GOLD), (110, 19, WHITE))]; p.r(GOLD, 22, 40, 60, 55); p.r(WHITE, 22, 38, 60, 40); [p.r(LIT, x, 43, x + 5, 48) for x in (25, 33, 41, 49)]; p.o(RED, 21, 52); p.e(DARK, 28, 53, 34, 59); p.e(DARK, 48, 53, 54, 59); p.l(GREY, 41, 38, 48, 28); p.l(GREY, 0, 30, 74, 26); p.r(WHITE, 22, 50, 60, 51)
@city(SEA, "London", snow=True)
def _(p):
    p.r(STONE, 18, 24, 30, G); p.r(STONE, 16, 22, 32, 24); p.p((60, 90, 70), 17, 21, 31, 21, 24, 11); p.e(WHITE, 19, 26, 29, 36); p.l(NIGHT, 24, 31, 24, 27); p.l(NIGHT, 24, 31, 27, 31); p.windows(20, 40, 28, 55, LIT, 4, 4, 1); p.r(STONE, 31, 44, 52, G); p.windows(34, 47, 50, 54, LIT, 3, 4, .9)
    for x in (70, 98): p.r(GREY, x, 26, x + 9, G); p.p(STEEL, x - 1, 26, x + 10, 26, x + 4.5, 16); p.windows(x + 2, 30, x + 8, 44, LIT, 3, 5, 1)
    p.r(BLUE, 56, 49, 127, 51); p.r(BLUE, 80, 32, 98, 34); p.l(BLUE, 56, 48, 70, 30, w=1); p.l(BLUE, 107, 30, 124, 48); p.r(RED, 82, 44, 94, 48); p.o(LIT, 84, 45, 87, 45, 90, 45)
@city(SEA, "Dublin")
def _(p): p.town(0, 127, 6, 14, (75, 55, 55)); p.r(WHITE, 20, 50, 112, 51); p.a(WHITE, 84, 12, 150, 88, 180, 262, 2); [p.l(WHITE, 85 + k * 3, 44 - k * 5, 80 - k * 10, 50) for k in range(6)]; p.p(LEAF, 38, 24, 34, 20, 38, 17, 41, 21, 44, 17, 48, 20, 44, 24, 48, 27, 42, 27, 43, 34, 41, 34, 40, 27, 34, 27)
@city(GREEN, "Edinburgh", snow=True)
def _(p): p.p(ROCK, 14, G, 28, 40, 40, 36, 96, 36, 106, 44, 116, G); p.r(STONE, 38, 28, 98, 37); p.r(STONE, 42, 20, 54, 30); p.r(STONE, 62, 23, 78, 30); p.r(STONE, 86, 18, 96, 30); [p.o(STONE, x, y) for x0, x1, y in ((42, 54, 19), (62, 78, 22), (86, 96, 17)) for x in range(x0, x1 + 1, 2)]; p.windows(42, 32, 94, 34, LIT, 4, 3, .8); p.l(WHITE, 91, 11, 91, 17); p.r(BLUE, 92, 11, 97, 14); p.o(WHITE, 92, 11, 94, 12, 95, 13, 97, 14, 97, 11, 92, 14)
@city(SNOW, "Reykjavik", snow=True)
def _(p): p.light(14); [p.r(STONE, 64 - w, y, 64 + w, G) for w, y in ((26, 53), (22, 50), (18, 46), (14, 41), (10, 35), (7, 28), (4, 20))]; p.p(STONE, 60, 20, 68, 20, 64, 13); p.r(LIT, 62, 48, 66, G); p.o(LIT, 64, 26, 64, 31, 64, 36, 64, 41); [p.r(c, x, 50, x + 9, G) or p.p(DARK, x - 1, 50, x + 10, 50, x + 4.5, 44) or p.o(LIT, x + 3, 54, x + 6, 54) for x, c in ((8, RED), (22, BLUE), (98, GOLD), (112, GREEN))]
@city(SEA, "the Azores")
def _(p): p.p((45, 95, 55), 0, G, 40, 30, 62, 15, 68, 16, 90, 34, 127, G); p.p(ROCK, 54, 20, 62, 15, 68, 16, 74, 21, 64, 24); p.e((30, 70, 45), 6, 48, 50, 70); p.p(STEEL, 88, G, 92, 50, 104, 48, 112, 52, 116, G); p.l(WHITE, 98, 47, 96, 40); p.l(WHITE, 98, 47, 101, 40); p.o(WHITE, 94, 42, 103, 42)
@city(SEA, "Cape Verde")
def _(p): p.volcano(70, 92, 33, (105, 70, 55)); p.e(SAND, 70, 54, 140, 66); p.ship(16, WHITE, BLUE); p.palm(98, 28, -4); p.palm(112, 34, 3); [p.r(c, x, 50, x + 6, 56) for x, c in ((74, PINK), (82, GOLD), (90, AQUA))]


# ---- the Americas ----

@city(SNOW, "Greenland", snow=True)
def _(p): p.light(17); p.p(SNOW, 82, G, 90, 40, 98, 45, 108, 32, 123, 46, 127, G); p.p((120, 160, 210), 108, 32, 111, G, 127, G, 123, 46); p.p((120, 160, 210), 90, 40, 92, G, 98, G, 98, 45); [p.r(c, x, 48, x + 10, G) or p.p(DARK, x - 1, 48, x + 11, 48, x + 5, 41) or p.o(LIT, x + 3, 52, x + 7, 52) for x, c in ((6, RED), (20, GOLD))]; [p.r((165, 172, 188), x, 50, x + 3, G) for x in (43, 56)]; p.e(WHITE, 38, 43, 62, 55); p.p(WHITE, 54, 44, 64, 41, 66, 50, 58, 54); [p.r(WHITE, x, 50, x + 3, G) or p.r(WHITE, x, 57, x + 4, G) for x in (39, 52)]; p.e(WHITE, 60, 40, 70, 49); p.r(WHITE, 69, 44, 74, 47); p.r(WHITE, 61, 39, 62, 40); p.r(WHITE, 66, 39, 67, 40); p.r(NIGHT, 74, 44, 75, 45); p.o(NIGHT, 67, 43); p.l((165, 172, 188), 70, 47, 73, 47); p.o(WHITE, 37, 47)
@city(SEA, "Rio")
def _(p): p.e(PINE, 82, 28, 114, 90); p.e((25, 80, 45), 104, 42, 140, 90); p.p(PINE, 4, G, 40, 34, 48, 33, 88, G); p.r(WHITE, 42, 20, 46, 34); p.r(WHITE, 32, 20, 56, 22); p.e(WHITE, 42, 14, 46, 19); p.r(GREY, 41, 32, 47, 35); p.l(GREY, 98, 28, 127, 40); p.r(RED, 110, 33, 115, 36); p.town(4, 84, 2, 6); p.palm(122, 20, -2)
@city(GREY, "Sao Paulo")
def _(p): p.town(0, 44, 14, 34); p.town(88, 127, 14, 36); p.l(GOLD, 58, G, 72, 14, w=2); p.l(GOLD, 74, G, 60, 14, w=2); [p.l(GOLD, 61 + k, 16 + k * 4, 30 - k * 2 + 6 * k, 50) or p.l(GOLD, 71 - k, 16 + k * 4, 102 - 4 * k, 50) for k in range(6)]; p.r(GREY, 20, 50, 112, 51)
@city(GREY, "Buenos Aires")
def _(p): p.town(0, 40, 12, 24); p.town(88, 127, 12, 26); p.p(WHITE, 59, G, 61, 20, 64, 13, 67, 20, 69, G); p.l(GREY, 65, 20, 67, G); p.o(LIT, 64, 18); p.e(PINE, 44, 50, 54, G); p.e(PINE, 74, 50, 84, G)
@city(GREEN, "Santiago")
def _(p): p.peak(16, 60, 36); p.peak(50, 60, 44); p.peak(92, 70, 40); p.peak(122, 50, 32); p.town(0, 127, 4, 14); p.p(STEEL, 66, G, 67, 20, 70, 16, 75, 20, 76, G); p.windows(68, 22, 74, 55, some=.7)
@city(SEA, "Newfoundland", snow=True)
def _(p): p.p(ROCK, 0, G, 0, 46, 46, 44, 60, G); p.r(WHITE, 16, 32, 36, 46); p.p(RED, 14, 32, 38, 32, 32, 26, 20, 26); p.r(WHITE, 23, 20, 29, 26); p.r(LIT, 24, 17, 28, 20); p.p(RED, 22, 17, 30, 17, 26, 12); p.o(LIT, 20, 37, 26, 37, 32, 37); p.p(SNOW, 74, G, 84, 34, 92, 40, 100, 24, 114, 44, 120, G); p.p((120, 170, 220), 100, 24, 98, G, 120, G, 114, 44)
@city(SEA, "Halifax", snow=True)
def _(p): p.p(ROCK, 60, G, 70, 50, 118, 48, 127, 54, 127, G); p.img.alpha_composite(_moved(lambda q: q.lighthouse(94, 28, WHITE), -8)); p.ship(26, WHITE, RED); p.ship(48, GOLD, GREEN)
def _moved(f, dy, dx=0):
    q = Pen(); f(q); out = Image.new("RGBA", (W, H)); out.paste(q.img, (dx, dy)); return out
@city(SEA, "Bermuda")
def _(p): p.e(SAND, -10, 53, 137, 70); [p.r(c, x, 42, x + 20, G) or p.p(WHITE, x - 2, 42, x + 22, 42, x + 16, 33, x + 4, 33) or p.windows(x + 4, 46, x + 17, 47, LIT, 6, 3, 1) or p.r(WHITE, x + 9, 50, x + 12, G) for x, c in ((22, PINK), (52, AQUA), (82, GOLD))]; p.palm(12, 30, 3); p.palm(116, 34, -4)
@city(SEA, "San Juan")
def _(p): p.p(STONE, 0, G, 0, 40, 84, 40, 92, G); p.r(SAND, 0, 38, 86, 40); p.r(STONE, 76, 26, 88, 42); p.half(STONE, 82, 26, 6, 8); p.r(NIGHT, 81, 30, 83, 35); p.o(GOLD, 82, 17); [p.r(c, x, 26, x + 9, 38) or p.windows(x + 2, 29, x + 7, 34, LIT, 4, 4, 1) for x, c in ((8, PINK), (18, BLUE), (28, GOLD), (38, AQUA), (48, ORANGE))]; p.palm(112, 32, -4)
@city(GREEN, "Caracas")
def _(p): p.p(PINE, 0, 40, 30, 24, 64, 18, 96, 26, 127, 34, 127, G, 0, G); p.town(0, 127, 6, 16); [p.block(x, 11, 26, STEEL, .7) for x in (56, 71)]; p.l(GREY, 0, 34, 64, 16); p.r(RED, 28, 27, 34, 30)
@city(GREY, "New York", snow=True)
def _(p):
    p.town(34, 127, 12, 28); p.block(70, 14, 32, GREY); p.block(73, 8, 24, GREY); p.r(GREY, 75, 19, 78, 24); p.l(WHITE, 77, 12, 77, 19); p.r(STEEL, 100, 28, 109, G); p.windows(102, 30, 108, 55, some=.7); p.p(WHITE, 100, 28, 109, 28, 105, 14); p.l(STEEL, 102, 25, 107, 25); p.l(STEEL, 103, 21, 106, 21)
    c = (80, 175, 140); p.r(STONE, 10, 50, 26, G); p.p(c, 13, 50, 15, 32, 21, 32, 23, 50); p.e(c, 15, 25, 21, 32); p.l(c, 15, 34, 10, 20, w=2); p.p(GOLD, 8, 20, 12, 20, 11, 14, 9, 15); [p.l(c, 18, 27, x, 22) for x in (14, 16, 18, 20, 22)]; p.r(c, 20, 38, 24, 43)
@city(SEA, "Boston", snow=True)
def _(p): p.town(0, 30, 10, 20, (85, 55, 50)); p.town(100, 127, 10, 22); p.r(STONE, 8, 24, 18, G); p.p(STONE, 8, 24, 18, 24, 13, 13); p.e(WHITE, 10, 27, 16, 33); p.r(GREY, 30, 49, 127, 51); [p.p(WHITE, x - 5, G, x, 14, x + 5, G, x + 3, G, x, 26, x - 3, G) or p.cables(WHITE, x, 18, 18, 49, 6) for x in (56, 92)]
@city(GREEN, "Washington", snow=True)
def _(p): p.p(WHITE, 107, G, 109, 18, 111, 13, 113, 18, 115, G); p.l(GREY, 112, 18, 114, G); p.r(WHITE, 10, 44, 92, G); p.windows(14, 48, 36, 54, LIT, 4, 5, 1); p.windows(66, 48, 88, 54, LIT, 4, 5, 1); p.columns(GREY, 42, 59, 46, G, 5); p.r(WHITE, 40, 38, 62, 44); p.r(WHITE, 43, 31, 59, 38); p.columns(GREY, 44, 57, 33, 37, 5); p.half(WHITE, 51, 31, 9, 12); p.r(WHITE, 50, 16, 52, 20); p.o(GOLD, 51, 14, 51, 15)
@city(GREEN, "Atlanta")
def _(p): p.town(0, 127, 8, 22); p.block(56, 13, 26, STEEL); p.p(GOLD, 56, 26, 68, 26, 62, 15); p.l(GOLD, 62, 12, 62, 15); p.block(84, 9, 30, GREY); p.e(ORANGE, 14, 32, 38, 56); p.e(PINK, 18, 34, 30, 50); p.a(BRICK, 20, 30, 34, 58, 100, 260); p.l(WOOD, 26, 33, 27, 28); p.p(LEAF, 27, 30, 38, 26, 36, 32)
@city(SAND, "Miami")
def _(p): [p.r(c, x, y, x + 22, G) or p.r(WHITE, x + 9, y - 6, x + 13, G) or p.windows(x + 3, y + 4, x + 20, 54, LIT, 3, 5, .9) or p.l(e, x, y + 2, x + 22, y + 2) for x, y, c, e in ((22, 34, (190, 90, 120), AQUA), (48, 28, (70, 150, 160), PINK), (74, 36, (200, 150, 70), BLUE))]; p.palm(12, 34, 3); p.palm(106, 30, -4); p.l(PINK, 116, G, 116, 48); p.e(PINK, 112, 40, 123, 48); p.l(PINK, 113, 43, 111, 36, 114, 31, 112, 28, w=1); p.o(NIGHT, 111, 30); p.o(PINK, 111, 29)
@city(SEA, "Toronto", snow=True)
def _(p): p.town(0, 46, 10, 26); p.town(98, 127, 10, 22); p.p(GREY, 60, G, 63, 28, 65, 28, 68, G); p.p(WHITE, 57, 26, 71, 26, 68, 31, 60, 31); p.r(RED, 57, 27, 71, 27); p.l(WHITE, 64, 12, 64, 26); p.half(WHITE, 86, 57, 14, 13); [p.a(GREY, 86 - r, 57 - 13, 86 + r, 57 + 13) for r in (5, 10)]
@city(GREEN, "Bogota")
def _(p): p.p(PINE, 0, G, 0, 44, 34, 34, 64, 20, 98, 38, 127, 34, 127, G); p.r(WHITE, 56, 14, 72, 24); p.r(WHITE, 60, 11, 64, 14); p.p(BRICK, 65, 14, 73, 14, 71, 11); p.r(NIGHT, 62, 19, 65, 24); p.town(0, 127, 4, 12, (95, 55, 45)); p.l(GREY, 66, 23, 110, 48); p.r(RED, 86, 35, 92, 39)
@city(SAND, "Lima")
def _(p): p.peak(22, 66, 36); p.peak(100, 80, 42); _llama(p, 58)
def _llama(p, x): c = (225, 210, 185); p.e(c, x - 14, 36, x + 10, 50); [p.r(c, x + dx, 46, x + dx + 2, G) for dx in (-12, -7, 2, 7)]; p.l(c, x + 7, 42, x + 11, 24, w=5); p.e(c, x + 8, 18, x + 20, 26); p.l(c, x + 10, 14, x + 10, 19, w=2); p.l(c, x + 13, 14, x + 13, 19); p.o(NIGHT, x + 14, 21, x + 19, 23); p.r(RED, x - 8, 35, x + 2, 42); p.l(GOLD, x - 8, 38, x + 2, 38); p.l(BLUE, x - 8, 40, x + 2, 40); p.l(RED, x + 8, 32, x + 12, 32, w=2); p.e(c, x - 17, 37, x - 11, 42)
@city(SNOW, "Chicago", snow=True)
def _(p): p.town(0, 127, 10, 26); p.r(DARK, 54, 28, 72, G); p.r(DARK, 57, 20, 69, 28); p.r(DARK, 57, 16, 63, 20); p.windows(56, 22, 70, 55, some=.55); p.l(WHITE, 59, 11, 59, 16); p.l(WHITE, 62, 11, 62, 16); p.p(STEEL, 92, G, 94, 20, 102, 20, 104, G); p.l(GREY, 94, 24, 102, 38, 93, 50); p.l(GREY, 102, 24, 94, 38, 103, 50); p.l(WHITE, 96, 13, 96, 20); p.l(WHITE, 100, 13, 100, 20); p.e((170, 190, 215), 12, 44, 42, 59); p.half(NIGHT, 27, 59, 7, 6); p.a(WHITE, 15, 46, 39, 57, 200, 300)
@city(SNOW, "Minneapolis", snow=True)
def _(p): p.town(80, 127, 12, 30); p.a((190, 200, 215), 12, 34, 76, 80, 185, 330, 4); p.e((190, 200, 215), 50, 30, 74, 42); p.e(RED, 58, 18, 72, 32); p.a(WOOD, 64, 10, 84, 30, 180, 250); p.o(WHITE, 62, 22, 63, 21); p.pine(8, 18)
@city(SNOW, "Calgary", snow=True)
def _(p): p.peak(16, 60, 36); p.peak(48, 56, 28); p.peak(116, 60, 34); p.town(54, 118, 8, 20); p.p(WHITE, 78, G, 80, 26, 82, 26, 84, G); p.p(RED, 74, 26, 88, 26, 86, 20, 76, 20); p.r(LIT, 75, 23, 87, 23); p.l(WHITE, 81, 13, 81, 20); p.p(WHITE, 14, G, 16, 46, 30, 51, 44, 46, 46, G); p.l(RED, 16, 46, 30, 51, 44, 46)
@city(GREY, "Houston")
def _(p): p.town(80, 127, 12, 28); p.p(WHITE, 36, 54, 36, 26, 40, 14, 44, 26, 44, 54); p.r(NIGHT, 36, 34, 44, 36); p.r(NIGHT, 36, 46, 39, 50); p.p(WHITE, 36, 46, 30, 56, 36, 54); p.p(WHITE, 44, 46, 50, 56, 44, 54); p.p(ORANGE, 37, 55, 43, 55, 40, 61); p.r(RED, 54, 20, 58, G); [p.l(RED, 54, y, 58, y + 5) for y in range(20, 54, 6)]; p.l(RED, 45, 28, 54, 28); p.e(WHITE, 8, 36, 20, 47); p.e(BLUE, 11, 39, 18, 44); p.r(WHITE, 9, 47, 19, 54); p.r(WHITE, 9, 54, 12, G); p.r(WHITE, 16, 54, 19, G); p.l(WHITE, 20, 48, 24, 43, w=2)
@city(SEA, "New Orleans")
def _(p):
    p.r(WHITE, 14, 46, 98, 55); p.r(WHITE, 20, 37, 90, 44); p.r(WHITE, 34, 30, 70, 35); [p.l(RED, x0, y, x1, y) for x0, x1, y in ((12, 100, 45), (18, 92, 36), (32, 72, 29), (12, 100, 56))]; p.windows(18, 50, 94, 50, LIT, 5, 3, 1); p.windows(24, 41, 86, 41, LIT, 5, 3, 1); p.windows(38, 33, 66, 33, LIT, 5, 3, 1)
    [p.r(DARK, x, 14, x + 3, 29) or p.o(ORANGE, x + 1, 13) for x in (40, 50)]; p.e(RED, 94, 36, 120, 60); p.e(NIGHT, 98, 40, 116, 56); [p.l(RED, 107, 48, 107 + math.cos(a) * 12, 48 + math.sin(a) * 11) for a in [k * math.pi / 4 for k in range(8)]]
@city(GREEN, "Mexico City")
def _(p): [p.r(STONE, 14 + i * 5, 52 - i * 6, 70 - i * 5, G - i * 6) for i in range(5)]; p.r(SAND, 38, 28, 46, G); p.r(BRICK, 36, 22, 48, 28); p.town(74, 127, 6, 18); p.r(STONE, 88, 50, 108, G); p.r(STONE, 96, 26, 100, 50); p.p(GOLD, 98, 12, 96, 25, 100, 25); p.p(GOLD, 98, 17, 90, 13, 94, 21); p.p(GOLD, 98, 17, 106, 13, 102, 21); p.e(GOLD, 96, 11, 100, 15)
@city(SNOW, "Denver", snow=True)
def _(p): p.peak(14, 56, 34); p.peak(44, 60, 42); p.peak(84, 64, 38); p.peak(116, 56, 44); p.town(24, 104, 6, 22); p.p(STEEL, 58, G, 58, 28, 66, 24, 70, 28, 70, G); p.windows(60, 30, 68, 54, some=.7)
@city(SAND, "Phoenix")
def _(p):
    p.p(BRICK, 70, G, 76, 38, 88, 32, 100, 40, 127, 44, 127, G)
    for x, k in ((34, 1), (66, .6), (112, .75)): q = lambda v: G - v * k; p.l(GREEN, x, G, x, q(42), w=max(3, round(5 * k))); p.l(GREEN, x, q(16), x - 11 * k, q(16), x - 11 * k, q(30), w=max(2, round(4 * k))); p.l(GREEN, x, q(22), x + 11 * k, q(22), x + 11 * k, q(35), w=max(2, round(4 * k))); [p.o((RED, GOLD, BLUE)[i % 3], x + (i % 2) * 2 - 1, q(6 + i * 5)) for i in range(7)]
    p.o(GOLD, 34, 13, 33, 14, 34, 14, 35, 14, 34, 15)
@city(SNOW, "Salt Lake City", snow=True)
def _(p): p.peak(16, 64, 38); p.peak(108, 72, 42); p.r(WHITE, 38, 36, 90, G); p.windows(48, 41, 80, 54, LIT, 5, 6, 1); [p.r(WHITE, x - 3, y + 10, x + 3, G) or p.p(WHITE, x - 3, y + 10, x + 3, y + 10, x, y) for x, y in ((40, 20), (50, 14), (60, 22), (70, 22), (80, 17), (90, 22))]; p.o(GOLD, 50, 13, 50, 12, 51, 12)
@city(SEA, "Vancouver", snow=True)
def _(p): p.peak(20, 60, 38, (50, 75, 85)); p.peak(62, 64, 44, (50, 75, 85)); p.peak(106, 66, 38, (50, 75, 85)); p.town(0, 52, 8, 20, (55, 85, 95)); p.r(GREY, 50, 53, 124, G); [p.p(WHITE, x, 52, x + 6, 36, x + 9, 44, x + 13, 52) for x in (54, 67, 80, 93, 106)]; p.windows(54, 55, 120, 55, LIT, 4, 3, 1)
@city(SEA, "Seattle", snow=True)
def _(p): p.peak(98, 80, 36, (85, 95, 130), .6); p.town(0, 44, 10, 26); p.town(76, 127, 5, 12); p.l(WHITE, 54, G, 58, 36, 56, 24, w=1); p.l(WHITE, 66, G, 62, 36, 64, 24, w=1); p.r(WHITE, 59, 24, 61, G); p.p(WHITE, 48, 23, 72, 23, 68, 26, 52, 26); p.p(ORANGE, 52, 21, 68, 21, 62, 17, 58, 17); p.r(LIT, 50, 22, 70, 22); p.l(WHITE, 60, 11, 60, 17)
@city(SEA, "San Francisco")
def _(p): p.e((60, 80, 50), 96, 38, 160, 90); p.town(0, 16, 6, 14); p.p(STEEL, 6, G, 10, 22, 14, G); c = (225, 70, 35); p.r(c, 0, 48, 127, 50); [p.r(c, x, 16, x + 1, G) or p.r(c, x + 5, 16, x + 6, G) or [p.r(c, x, y, x + 6, y + 1) for y in (16, 25, 34)] for x in (32, 92)]; p.l(c, 0, 36, 32, 16); p.l(c, 98, 16, 127, 36); p.a(c, 38, -14, 92, 46, 15, 165); [p.l(c, x, 48, x, 46 - abs(x - 65) ** 2 / 26) for x in range(42, 90, 5)]
@city(GREEN, "Los Angeles")
def _(p):
    p.p((70, 75, 50), 0, G, 0, 40, 30, 28, 70, 24, 104, 30, 127, 38, 127, G)
    for i, g in enumerate(("101 111 101", "111 101 111", "100 100 111", "100 100 111", "101 010 010", "101 111 111", "111 101 111", "111 101 111", "110 101 110")):
        for y, row in enumerate(g.split()):
            for x, v in enumerate(row):
                if v == "1": p.r(WHITE, 24 + i * 8 + x * 2, 33 + y * 2, 25 + i * 8 + x * 2, 34 + y * 2)
    p.palm(12, 44, 2); p.palm(108, 40, -3); p.palm(118, 32, 2); p.town(28, 98, 3, 8)
@city(SNOW, "Anchorage", snow=True)
def _(p):
    p.light(13); p.peak(20, 70, 34); p.peak(108, 76, 38); p.pine(12, 24); p.pine(116, 26); c = (125, 80, 45); x = 58
    p.e(c, x - 14, 34, x + 12, 49); [p.r(c, x + dx, 45, x + dx + 2, G) for dx in (-12, -7, 4, 8)]; p.p(c, x + 6, 36, x + 14, 26, x + 24, 32, x + 23, 38, x + 14, 36); [p.l(STONE, x + 14, 26, x + 14 + s * 4, 21, x + 14 + s * 11, 20) or p.l(STONE, x + 14 + s * 6, 21, x + 14 + s * 7, 16) or p.l(STONE, x + 14 + s * 10, 20, x + 14 + s * 12, 15) for s in (-1, 1)]; p.o(NIGHT, x + 17, 30)


# ---- the last islands, and home ----

@city(SAND, "the Marquesas")
def _(p): p.p(PINE, 50, G, 64, 26, 70, 34, 80, 16, 92, 36, 104, 24, 127, G); p.r(ROCK, 24, 28, 42, G); p.r(STONE, 27, 33, 32, 37); p.r(STONE, 35, 33, 40, 37); p.o(NIGHT, 29, 35, 30, 35, 37, 35, 38, 35); p.r(STONE, 32, 39, 34, 42); p.r(RED, 27, 46, 39, 50); p.l(WHITE, 28, 48, 38, 48); p.r(BRICK, 22, 24, 44, 28); p.palm(116, 32, -4)
@city(SEA, "Honolulu")
def _(p): p.p((95, 80, 55), 40, G, 56, 34, 66, 28, 74, 34, 88, 30, 104, 26, 127, 40, 127, G); p.e(SAND, -30, 53, 60, 70); p.palm(16, 38, 5); p.palm(32, 30, -4); p.p(GOLD, 42, 56, 40, 34, 43, 26, 46, 34, 45, 56); p.l(RED, 43, 28, 43, 55); p.town(74, 116, 5, 14)
@city(SEA, "Tahiti")
def _(p): p.p(PINE, 20, G, 48, 24, 58, 32, 70, 14, 84, 34, 98, 26, 120, G); [p.beach_house(x) for x in (26, 58, 90)]; p.l(WOOD, 10, G - 5, 108, G - 5); p.palm(118, 30, -4)
@city(SEA, "Pago Pago")
def _(p): p.p(PINE, 24, G, 40, 36, 60, 20, 72, 16, 84, 20, 104, 38, 124, G); p.o(SNOW, 66, 15, 68, 14, 70, 13, 72, 13, 74, 13, 76, 14); p.e(SAND, 0, 54, 100, 68); p.hut(42); p.palm(16, 32, 4); p.palm(70, 26, -3); p.p(WOOD, 100, 55, 122, 55, 118, G, 104, G)
def _house(p):
    p.r(BRICK, 80, 18, 87, 32); p.r(SNOW, 79, 16, 88, 18); p.r((150, 50, 45), 38, 36, 92, G); p.p(DARK, 32, 37, 98, 37, 84, 21, 46, 21); p.p(SNOW, 44, 24, 86, 24, 84, 20, 46, 20)
    [p.r(LIT, x, 42, x + 8, 49) or p.l(WHITE, x + 4, 42, x + 4, 49) or p.l(WHITE, x, 45, x + 8, 45) for x in (44, 78)]; p.r(GREEN, 61, 45, 69, G); p.e(PINE, 62, 47, 68, 53); p.e(GREEN, 64, 49, 66, 51); p.o(RED, 65, 53); p.o(GOLD, 68, 54); [p.o((RED, GOLD, BLUE, LEAF)[i % 4], 33 + i * 4, 38) for i in range(17)]
    p.pine(18, 36); [p.o((RED, GOLD, BLUE)[i % 3], 18 + dx, y) for i, (dx, y) in enumerate(((0, 28), (-2, 34), (3, 36), (-4, 41), (1, 42), (5, 45), (-5, 48), (0, 49)))]; p.o(GOLD, 18, 21, 17, 22, 18, 22, 19, 22, 18, 23)
@city(SNOW, "your house", snow=True)
def _(p): _house(p); _snowman(p, 112)
@city(SNOW, "your house by the sea", snow=True)           # its light turns, see _santa_city
def _(p): p.img.alpha_composite(_moved(_house, 0, -12)); _snowman(p, 96); p.p(ROCK, 104, G, 108, 53, 113, 51, 122, 52, 127, 55, 127, G); p.lighthouse(LAMP[0], 36, beam=False); p.o(SNOW, 107, 53, 108, 53, 123, 52, 124, 53, 126, 54)


@lru_cache(maxsize=4)
def picture(name):
    """(the city on nothing, what its ground is made of, whether it snows there). Nothing for a place we have no picture of."""
    if name not in CITIES:
        return None
    paint, ground, snow = CITIES[name]
    pen = Pen()
    paint(pen)
    pen.r(ground, 0, G + 1, W, H)
    pen.windows(0, G + 2, W, H, tuple(min(255, v + 45) for v in ground), 5, 2, 0.35)       # not quite flat
    return pen.img, ground, snow
