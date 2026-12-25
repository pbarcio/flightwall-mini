"""What moves in the cities when Santa comes, on top of their pictures from cities.py: people, animals, boats, trains, lights. `t` is in seconds."""
import math

from .cities import AQUA, BLUE, BRICK, DARK, G, GOLD, GREEN, GREY, LEAF, LIT, NIGHT, ORANGE, PINE, PINK, RED, ROCK, SAND, SEA, SHADE, SKIN, SNOW, STEEL, STONE, WHITE, WOOD, Pen, _kangaroo, _penguin

MOVES, sin = {}, math.sin


def moves(*names):
    def add(f):
        MOVES.update({n: f for n in names})
        return f
    return add


def move(city, d, t):
    if city in MOVES:
        MOVES[city](Pen(d), t)


# ---- things that many places need ----

def there(t, secs):                                       # from 0 to 1 and back again
    k = t / secs % 2
    return k if k < 1 else 2 - k


def across(t, speed, wide=12, start=0):                   # through the whole picture from the left, and again; a minus: from the right
    x = (t * abs(speed) + start) % (128 + 2 * wide) - wide
    return round(x if speed > 0 else 127 - x)


def dim(c, v):
    return tuple(int(n * v) for n in c)


def twinkle(p, t, spots, colors=(RED, GOLD, GREEN, BLUE)):
    for i, (x, y) in enumerate(spots):
        p.o(dim(colors[i % len(colors)], 1 if (i + int(t * 2)) % 2 else 0.25), x, y)


def gondola(p, t, x0, y0, x1, y1, c=RED, secs=6):         # up its cable and down again
    k = there(t, secs)
    x, y = round(x0 + (x1 - x0) * k), round(y0 + (y1 - y0) * k)
    p.l(GREY, x, y, x, y + 2); p.r(c, x - 3, y + 2, x + 3, y + 6); p.r(LIT, x - 2, y + 3, x + 2, y + 4)


def car(p, x, c, way=1, y=G):
    p.r(c, x - 5, y - 3, x + 5, y - 1); p.r(c, x - 3, y - 5, x + 2, y - 4); p.o(LIT, x - 2, y - 4, x, y - 4, x + 1, y - 4)
    p.o((255, 250, 200), x + way * 5, y - 2); p.o(RED, x - way * 5, y - 2); p.r(NIGHT, x - 3, y - 1, x - 2, y); p.r(NIGHT, x + 2, y - 1, x + 3, y)


def train(p, x, c, n=3, y=G, stripe=WHITE):
    for i in range(n):
        a = x - i * 14
        p.r(c, a - 12, y - 7, a, y - 1); p.l(stripe, a - 12, y - 2, a, y - 2); [p.r(LIT, a - 11 + k * 3, y - 6, a - 10 + k * 3, y - 4) for k in range(4)]; p.o(GREY, a - 10, y, a - 2, y)


def bird(p, x, y, t, c=WHITE, wide=3):
    up = round(sin(t * 7) * wide * 0.7)
    p.l(c, x - wide, y - up, x, y, x + wide, y - up)


def flag(p, t, x, y, wide, rows, pole=0):                 # rows from top to bottom; it waves to the right
    p.l(GREY, x, y, x, y + (pole or len(rows)))
    for i in range(1, wide + 1):
        dy = round(sin(t * 5 - i * 0.7) * min(1, i / 4))
        for k, c in enumerate(rows):
            p.o(c[(i - 1) * len(c) // wide] if isinstance(c, list) else c, x + i, y + k + dy)


def fire(p, t, x, y, h=7, w=3):
    for c, k in ((RED, 1), (ORANGE, 0.75), (LIT, 0.4)):
        p.p(c, x - w * k, y, x + w * k, y, x + sin(t * 9 + k * 5) * w * 0.5, y - h * k * (0.85 + 0.15 * sin(t * 13 + k)))


def smoke(p, t, x, y, to=8, high=12, v=110):
    for k in range(5):
        a = (t * 0.35 + k / 5) % 1
        r, g = 1 + a * 2.5, int(v * (1 - a) + 12)
        up = max(y - high * a, 14 + r)                    # never into the line with the name
        p.e((g, g, g + 6), x + to * a - r, up - r, x + to * a + r, up + r)


def person(p, x, coat, t=0, arms="down", y=G, hair=(70, 50, 40), skin=(235, 180, 130), legs=(60, 60, 80)):
    walk = int(t * 5) % 2 if arms == "walk" else 0
    p.l(legs, x - 1 - walk, y, x - 1, y - 2); p.l(legs, x + 1 + walk, y, x + 1, y - 2); p.r(coat, x - 1, y - 6, x + 1, y - 3); p.r(skin, x - 1, y - 9, x + 1, y - 7); p.l(hair, x - 1, y - 10, x + 1, y - 10)
    for s in (-1, 1):
        up = arms == "up" or arms == "wave" and s > 0
        p.l(coat, x + s * 2, y - 6, x + s * 3, y - 9 - (int(t * 5) % 2 if up else 0)) if up else p.l(coat, x + s * 2, y - 6, x + s * (4 if arms == "out" else 2), y - (5 if arms == "out" else 4))


def notes(p, t, x, y, c=GOLD):                            # music goes up
    for k in range(3):
        a = (t * 0.4 + k / 3) % 1
        nx, ny = round(x + sin(a * 7 + k) * 3 + k * 3), round(y - a * 14)
        p.o(dim(c, 1 - a * 0.7), nx, ny, nx - 1, ny, nx + 1, ny - 1, nx + 1, ny - 2, nx + 1, ny - 3, nx + 2, ny - 3)


def leap(t, x, wide, high, secs, up=0.35):                # out of the water in a bow: where, and how far it has come; nothing while it is down
    k = t / secs % 1 / up
    return (round(x + wide * k), round(G + 1 - 4 * high * k * (1 - k)), k) if k < 1 else None


def splash(p, x, k):
    for n in (-3, -1, 1, 3):
        p.o((200, 225, 255), round(x + n * (1 + k)), round(G - 5 * k * (1 - k) * 4))


def orca(p, x, y, a, c=(10, 12, 20)):                     # a is how far it is turned: up, level, down
    def at(*spots): return [n for u, v in zip(spots[::2], spots[1::2]) for n in (x + u * math.cos(a) - v * sin(a), y + u * sin(a) + v * math.cos(a))]
    p.p(c, *at(10, 0, 7, -3, 0, -4, -7, -2, -10, 0, -13, -3, -14, 0, -13, 3, -10, 1, -5, 3, 3, 3, 8, 2)); p.p(c, *at(-1, -3, -3, -9, 3, -3))
    p.p(WHITE, *at(9, 1, 3, 1, -5, 2, -4, 3, 3, 3, 8, 2)); p.l(WHITE, *at(4, -2, 6, -2))


def waves(p, t, x0, x1, c=(70, 120, 190)):
    for x in range(x0, x1, 7):
        p.l(c, x + round(sin(t + x) * 2), 60 + x % 3, x + 2 + round(sin(t + x) * 2), 60 + x % 3)


def skier(p, t, x0, y0, x1, y1, c, secs=4, wide=3):       # down the mountain in turns
    k = t / secs % 1
    x, y = round(x0 + (x1 - x0) * k + sin(k * 25) * wide), round(y0 + (y1 - y0) * k)
    p.o(c, x, y, x, y - 1); p.o((235, 180, 130), x, y - 2); p.l(NIGHT, x - 1, y + 1, x + 1, y + 1)


def skater(p, t, x0, x1, c, secs=5, y=G + 2):
    k, way = there(t, secs), 1 if t / secs % 2 < 1 else -1
    x = round(x0 + (x1 - x0) * (0.5 - math.cos(k * math.pi) / 2))
    person(p, x, c, y=y - 1, arms="out"); p.l(WHITE, x - way * 6, y, x - way * 2, y); p.l((235, 60, 60), x - way * 2, y - 7, x - way * 5, y - 7 + round(sin(t * 8)))


def outrigger(p, t, x, c=ORANGE, n=3, way=1):             # a boat with people who paddle
    y = G + round(sin(t * 2) * 0.7)
    p.p(c, x - 13, y - 2, x + 13, y - 2, x + 9, y + 1, x - 9, y + 1)
    for i in range(n):
        a = x - 7 + i * 7
        p.r((RED, GOLD, AQUA)[i % 3], a - 1, y - 6, a + 1, y - 3); p.r(SKIN, a - 1, y - 8, a + 1, y - 7); p.l(WOOD, a + 1, y - 5, a + 4 * way * (1 if int(t * 3) % 2 else -0.3), y + 1)


def fireworks(p, t, *shots):                              # (x, y, color): up they go, and open
    for k, (x, y, c) in enumerate(shots):
        a = (t / 2.4 + k / len(shots)) % 1
        if a < 0.3: p.l(GOLD, x, 48 - (48 - y) * a / 0.3, x, 50 - (48 - y) * a / 0.3)
        else: [p.o(dim(c, 1.3 - a), round(x + math.cos(n * 0.785) * r), max(14, round(y + sin(n * 0.785) * r + a * 3))) for n in range(8) for r in ((a - 0.3) * 8, (a - 0.3) * 13)]


def kite(p, t, x, y, c, hx, hy):                          # and who holds it
    x, y = x + round(sin(t * 0.9) * 5), y + round(sin(t * 1.7) * 2)
    p.l((90, 90, 100), x, y + 3, hx, hy); p.p(c, x - 3, y, x, y - 3, x + 3, y, x, y + 4); p.o(c, *[v for n in range(4) for v in (x + round(sin(t * 6 + n) * 1.5), y + 5 + n)])


def moped(p, x, c, shirt, cap=BLUE, y=G):
    p.l(c, x - 4, y - 3, x + 3, y - 3); p.l(c, x + 3, y - 3, x + 4, y - 7); p.e(GREY, x - 6, y - 3, x - 3, y); p.e(GREY, x + 3, y - 3, x + 6, y); p.r(shirt, x - 2, y - 9, x, y - 6)
    p.r(PINK, x - 2, y - 5, x + 1, y - 4); p.r(SKIN, x - 2, y - 12, x, y - 10); p.l(cap, x - 2, y - 13, x, y - 13); p.l(shirt, x, y - 8, x + 3, y - 7); p.o((255, 250, 200), x + 6, y - 5)


def aurora(p, t, y=18, x0=0, x1=0):                       # northern lights that wander, but not between x0 and x1
    for x in range(128):
        m = y + sin(x / 11 + t * 0.8) * 4 + sin(x / 5 - t * 0.5) * 1.5
        if not x0 <= x <= x1 or x0 == x1: [p.o((0, int(170 - k * 24), int(70 + k * 14)), x, round(m + k)) for k in range(6) if (x + k) % 2 and round(m + k) >= 13]


def camel(p, x, t, blanket=RED, y=G, king=None):
    c, s = (205, 135, 65), int(t * 3) % 2; p.e(c, x - 8, y - 15, x + 7, y - 7); p.e(c, x - 5, y - 21, x + 4, y - 10); p.l(c, x + 6, y - 10, x + 10, y - 14, x + 11, y - 21, w=3); p.r(c, x + 10, y - 24, x + 16, y - 21); p.o(NIGHT, x + 13, y - 23); p.o(c, x + 10, y - 25)
    [p.r(c, x + dx + (s if i % 2 else -s), y - 9, x + dx + 1 + (s if i % 2 else -s), y) for i, dx in enumerate((-7, -3, 2, 6))]; p.l(c, x - 8, y - 13, x - 10, y - 7); p.p(blanket, x - 4, y - 19, x + 3, y - 19, x + 5, y - 13, x - 6, y - 13); p.l(GOLD, x - 6, y - 13, x + 5, y - 13)
    if king: p.r(king, x - 2, y - 27, x + 1, y - 20); p.r(SKIN, x - 2, y - 30, x + 1, y - 28); p.o(GOLD, x - 2, y - 32, x, y - 32, x - 2, y - 31, x - 1, y - 31, x, y - 31, x + 1, y - 31, x + 1, y - 32)


def beast(p, x, t, c, stripes=None, y=G, big=1, horns=None, speed=4):         # four legs and a head: a zebra, a yak, a dog
    q, s = lambda v: round(v * big), int(t * speed) % 2; p.e(c, x - q(7), y - q(11), x + q(6), y - q(4)); p.l(c, x + q(4), y - q(8), x + q(9), y - q(14), w=max(2, q(3))); p.r(c, x + q(8), y - q(16), x + q(13), y - q(13)); p.o(NIGHT, x + q(10), y - q(15)); p.l(c, x - q(7), y - q(9), x - q(10), y - q(5))
    [p.l(c, x + q(dx), y - q(5), x + q(dx) + (s if i % 2 else -s), y, w=max(1, q(1.6))) for i, dx in enumerate((-6, -3, 2, 5))]; [p.l(stripes, x + dx, y - q(10), x + dx, y - q(5)) for dx in range(-5, 6, 3)] if stripes else None
    if horns: p.l(horns, x + q(8), y - q(17), x + q(6), y - q(20)); p.l(horns, x + q(11), y - q(17), x + q(13), y - q(20))


def fountain(p, t, x, high=10, c=(150, 205, 255), y=G):
    for k in range(14):
        a = (t * 0.8 + k * 0.137) % 1
        p.o(c, x + round((k % 7 - 3) * a * 2), y - round(4 * high * a * (1 - a)))


def crab(p, t, x, c=RED, y=G + 1):
    s = int(t * 6) % 2; p.r(c, x - 2, y - 2, x + 2, y - 1); p.o(c, x - 3 - s, y, x - 1, y, x + 1, y, x + 3 + s, y, x - 4, y - 3 - s, x + 4, y - 3 - (1 - s), x - 3, y - 2, x + 3, y - 2); p.o(WHITE, x - 1, y - 3, x + 1, y - 3)


def dress(p, t, x, c, y=G, hair=(45, 28, 20), skin=SKIN):          # somebody dances and the skirt swings
    s = round(sin(t * 4 + x)); p.p(c, x - 1, y - 6, x + 1, y - 6, x + 4 + s, y, x - 4 + s, y); p.r(c, x - 1, y - 9, x + 1, y - 6); p.r(skin, x - 1, y - 12, x + 1, y - 10); p.l(hair, x - 1, y - 13, x + 1, y - 13); w = 1 if sin(t * 2 + x) > 0 else -1
    p.l(skin, x + w * 2, y - 9, x + w * 4, y - 14, x + w * 2, y - 15); p.l(skin, x - w * 2, y - 8, x - w * 5, y - 6)


def lanterns(p, t, n=7, x0=6, x1=122):                    # go up into the night
    for k in range(n):
        a = (t * 0.09 + k * 0.37) % 1; x = x0 + (k * 47 + 9) % (x1 - x0) + round(sin(t + k) * 2); y = round(54 - a * 38); p.r(dim((255, 170, 60), 1 - a * 0.5), x - 1, y - 2, x + 1, y); p.o(dim(LIT, 1 - a * 0.4), x, y)


def snowballs(p, t, x0, x1, c0=RED, c1=BLUE, y=G):        # two who throw them at each other
    k = t / 1.3 % 2; way = 1 if k < 1 else -1; k %= 1; a, b = (x0, x1) if way > 0 else (x1, x0); person(p, x0, c0, t, "wave" if way > 0 and k < 0.3 else "out", y); person(p, x1, c1, t, "up" if way < 0 and k < 0.3 else "out", y)
    p.r(WHITE, round(a + (b - a) * k), round(y - 9 - 30 * k * (1 - k)), round(a + (b - a) * k) + 1, round(y - 8 - 30 * k * (1 - k)))


# ---- the places ----

@moves("Kiritimati")
def _(p, t):                                              # the lights on the palm, a frigatebird, and a crab
    twinkle(p, t, [(100 - i * 6 // 9 + (2 if i % 2 else -2) + d, 55 - i * 4) for i in range(9) for d in (0, 1)], (RED, RED, GOLD, GOLD, BLUE, BLUE, LEAF, LEAF, PINK, PINK)); bird(p, across(t, 13, 6), 20 + round(sin(t) * 3), t * 0.6, (150, 150, 170), 5); crab(p, t, 82 + round(sin(t * 0.7) * 9))
@moves("Chatham Islands")
def _(p, t):                                              # an albatross on the wind
    x, y, w = 60 + round(sin(t * 0.5) * 26), 25 + round(sin(t * 0.9) * 3), round(sin(t * 2.2) * 5)
    p.p(WHITE, x - 23, y - 4 - w, x - 9, y - 4, x, y, x + 9, y - 4, x + 23, y - 4 - w, x + 10, y, x + 3, y + 3, x - 4, y + 3, x - 11, y); p.e(WHITE, x - 6, y - 1, x + 7, y + 4); p.l((90, 92, 105), x - 23, y - 4 - w, x - 15, y - 4 - w // 2); p.l((90, 92, 105), x + 23, y - 4 - w, x + 15, y - 4 - w // 2); p.r(ORANGE, x + 8, y + 1, x + 10, y + 2); p.o(NIGHT, x + 5, y + 1)
@moves("Tonga")
def _(p, t):                                              # a humpback shows its tail and dives
    k = (t + 1.5) / 6 % 1; dy = round(34 * (1 - min(1, sin(k * math.pi) * 1.6))); c = (85, 110, 145); p.p(c, 59, G + dy, 62, 47 + dy, 65, 40 + dy, 68, 47 + dy, 71, G + dy)
    [p.p(c, 65, 44 + dy, 65 - s * 8, 38 + dy, 65 - s * 18, 35 + dy, 65 - s * 30, 37 + dy, 65 - s * 25, 29 + dy, 65 - s * 13, 27 + dy, 65 - s * 4, 32 + dy, 65, 37 + dy) or p.l((130, 155, 185), 65 - s * 24, 30 + dy, 65 - s * 13, 28 + dy, 65 - s * 5, 33 + dy) for s in (-1, 1)]
    p.r(SEA, 30, G + 1, 100, 63); [p.o(WHITE, 65 + s * (9 + n * 3), 57 - round(abs(sin(t * 4 + n)) * (7 - n))) for s in (-1, 1) for n in range(5)]; waves(p, t, 0, 127)
@moves("Auckland")
def _(p, t):                                              # somebody jumps from the Sky Tower, on a rope
    k = t / 4 % 1; y = round(34 + 18 * (abs(sin(k * 9)) * (1 - k) if k > 0.17 else k * 5)); p.l((120, 120, 130), 66, 32, 66, y); p.r(ORANGE, 65, y, 67, y + 2); p.o(SKIN, 66, y + 3); p.ship(108 + round(sin(t * 0.5) * 6), WHITE, RED, G + round(sin(t * 2))); p.o(RED if int(t * 1.5) % 2 else WHITE, 59, 13); waves(p, t, 0, 127)
@moves("Wellington")
def _(p, t):                                              # the cable car goes up into the hills
    x = 2 + round(24 * there(t, 6)); y = round(51 - x * 0.4); p.p(RED, x, y - 9, x + 14, y - 14, x + 14, y - 7, x, y - 2); p.o(LIT, x + 2, y - 7, x + 5, y - 8, x + 8, y - 9, x + 11, y - 10); flag(p, t, 70, 14, 8, [BLUE, [BLUE, BLUE, RED, BLUE], BLUE], 5)
@moves("Christchurch")
def _(p, t):                                              # a kiwi goes for a walk, and the glass shines
    twinkle(p, t, ((64, 30), (61, 35), (67, 35), (58, 42), (70, 42), (64, 40), (61, 44), (67, 44)), (AQUA, GOLD, PINK, WHITE)); x, c, s = across(t, 11, 8, 14), (135, 95, 60), int(t * 5) % 2
    p.e(c, x - 5, G - 7, x + 4, G); p.e(c, x + 2, G - 10, x + 7, G - 5); p.l(SAND, x + 7, G - 7, x + 12, G - 3); p.o(NIGHT, x + 5, G - 8); p.l(ORANGE, x - 1 - s, G, x - 1 - s, G + 3); p.l(ORANGE, x + 1 + s, G, x + 1 + s, G + 3)
@moves("Suva")
def _(p, t):                                              # the fire dance
    for x in (30, 98): fire(p, t + x, x, G, 9, 3)
    person(p, 100 - 12, (160, 60, 30), t, "up", G + 2, (30, 22, 18), (140, 90, 55), LEAF); a = t * 6; x, y = 88, G - 8; p.l(WOOD, x - math.cos(a) * 7, y - sin(a) * 7, x + math.cos(a) * 7, y + sin(a) * 7); [p.e(c, x + s * math.cos(a) * 7 - r, y + s * sin(a) * 7 - r, x + s * math.cos(a) * 7 + r, y + s * sin(a) * 7 + r) for s in (-1, 1) for c, r in ((ORANGE, 2), (LIT, 1))]
@moves("Majuro")
def _(p, t):                                              # the canoe flies over the lagoon, and so does a fish
    x, y = round(sin(t * 0.5) * 10), round(sin(t * 2)); p.p(WOOD, 34 + x, 53 + y, 66 + x, 53 + y, 60 + x, 57 + y, 40 + x, 57 + y); p.l(WOOD, 50 + x, 53 + y, 50 + x, 18 + y); p.p(ORANGE, 50 + x, 18 + y, 74 + x + round(sin(t * 3)), 50 + y, 50 + x, 50 + y); p.l(WOOD, 26 + x, 57 + y, 44 + x, 57 + y); person(p, 44 + x, RED, y=53 + y, skin=SKIN)
    o = leap(t, 4, 22, 9, 3); [p.l((150, 190, 240), o[0] - 3, o[1], o[0] + 2, o[1]), p.l(WHITE, o[0], o[1], o[0] - 2, o[1] - 3)] if o else None; waves(p, t, 0, 86)
@moves("Noumea")
def _(p, t):                                              # a kagu, the bird that lives only here
    x, s = 60 + round(sin(t * 0.6) * 40), int(t * 5) % 2; w = 1 if math.cos(t * 0.6) > 0 else -1; c = (190, 198, 212); p.e(c, x - 4, G - 9, x + 4, G - 3); p.l(c, x + w * 3, G - 7, x + w * 5, G - 13, w=2); p.r(c, x + w * 6 - 1, G - 15, x + w * 6 + 1, G - 13); p.l(RED, x + w * 8, G - 13, x + w * 10, G - 12); p.l(c, x + w * 5, G - 16, x + w * 1, G - 18 - s); p.l(c, x + w * 4, G - 15, x, G - 15 - s); p.o(RED, x + w * 6, G - 14); p.l(RED, x - 1 - s, G - 3, x - 1 - s, G); p.l(RED, x + 1 + s, G - 3, x + 1 + s, G)
@moves("Sydney")
def _(p, t):                                              # fireworks over the bridge, and a ferry
    fireworks(p, t, (84, 22, GOLD), (112, 21, PINK), (72, 24, AQUA), (99, 20, (120, 255, 140))); x = across(t, 10, 14, 30); p.p(GREEN, x - 12, G - 1, x + 12, G - 1, x + 9, G + 3, x - 9, G + 3); p.r(GOLD, x - 9, G - 4, x + 9, G - 2); p.r(WHITE, x - 5, G - 6, x + 5, G - 5); [p.o(NIGHT, x + n, G - 3) for n in range(-7, 8, 3)]; waves(p, t, 0, 127)
@moves("Hobart")
def _(p, t): [p.ship(across(t, v, 10, a), c, h, G + round(sin(t * 2 + a))) for v, a, c, h in ((9, 40, WHITE, RED), (11, 74, GOLD, BLUE), (8, 112, WHITE, GREEN))]; waves(p, t, 0, 127)      # the end of the big race
@moves("Melbourne")
def _(p, t): x = across(t, 18, 40, 100); p.r(GREEN, x - 18, 49, x + 18, 58); p.r(LIT, x - 15, 51, x + 15, 54); p.r(WHITE, x - 18, 48, x + 18, 48); p.l(GREY, x, 48, x + 5, 42); [p.l(GREEN, x + n, 51, x + n, 54) for n in range(-10, 14, 6)]; p.l((90, 90, 100), 0, 42, 127, 42); p.o(LIT if int(t * 7) % 5 == 0 else GREY, x + 5, 41); [p.r(NIGHT, x + n, 58, x + n + 4, 60) for n in (-13, 9)]
@moves("Adelaide")
def _(p, t):                                              # there they go
    for start, k, v in ((44, 0.75, 26), (4, 0.5, 26)): _kangaroo(p, across(t, v, 26, start + 26), k, G - round(abs(sin(t * 4 + start)) * 12 * k))
@moves("Brisbane")
def _(p, t): x = across(t, 16, 14, 40); p.p(BLUE, x - 12, G, x + 13, G, x + 10, G + 3, x - 12, G + 3); p.r(WHITE, x - 11, G - 4, x + 9, G - 1); [p.o(LIT, x + n, G - 3) for n in range(-9, 9, 3)]; [p.o((255, 250, 200), across(t, 20, 3, k * 26), 47) or p.o(RED, across(t, -17, 3, k * 26 + 9), 47) for k in range(5)]; waves(p, t, 0, 127)      # the CityCat
@moves("Guam")
def _(p, t):                                              # torches between the latte stones, and a coconut crab
    for x in (48, 72): p.l(WOOD, x, G, x, G - 12); fire(p, t + x, x, G - 12, 7, 2)
    crab(p, t, 64 + round(sin(t * 0.5) * 44), (120, 90, 190))
@moves("Darwin")
def _(p, t):                                              # snap!
    k = t / 3 % 1; o = 1 + sin(min(1, k * 1.6) * math.pi) * 0.9 if k < 0.6 else 0.15 if k < 0.7 else 1; y = lambda x, base: base - round((x - 82) / 40 * (o - 1) * 9); p.p(GREEN, 82, 50, 92, y(92, 46), 118, y(118, 42), 122, y(122, 44), 120, y(120, 47), 92, y(92, 53)); p.e(GREEN, 116, y(118, 40), 121, y(118, 44))
    p.o(WHITE, *[v for x in range(96, 120, 3) for v in (x, y(x, 53 - (x - 92) // 5))]); p.e(GREEN, 83, 43, 90, 50); p.r(LIT if t % 4 > 0.3 else GREEN, 86, 45, 87, 46); p.o(NIGHT, 87, 46); bird(p, across(t, 14, 6), 24, t, (90, 50, 40))
@moves("Osaka")
def _(p, t):                                              # a ninja, very quiet
    x = across(t, 34, 6); y = G - round(abs(sin(t * 5)) * 5); s = int(t * 8) % 2; c = (60, 62, 90); p.r(c, x - 1, y - 6, x + 1, y - 3); p.r(c, x - 1, y - 9, x + 1, y - 7); p.o(SKIN, x, y - 8, x + 1, y - 8); p.l(RED, x - 2, y - 9, x - 6, y - 9 - s); p.l(c, x - 1, y - 2, x - 3 - s, y); p.l(c, x + 1, y - 2, x + 3 + s, y); p.l((200, 205, 215), x - 3, y - 3, x + 3, y - 9)
    twinkle(p, t, [(x, y) for x, y in ((40, 43), (88, 43), (45, 34), (83, 34), (50, 25), (78, 25))], (RED, ORANGE))
@moves("Tokyo")
def _(p, t):                                              # the Shinkansen
    x = across(t, 58, 74); p.p(WHITE, x - 60, G - 5, x + 4, G - 5, x + 14, G, x + 12, G + 1, x - 60, G + 1); p.l(BLUE, x - 60, G - 1, x + 8, G - 1); [p.o(DARK, x - 56 + n * 5, G - 3, x - 55 + n * 5, G - 3) for n in range(12)]; p.r(DARK, x + 4, G - 4, x + 6, G - 3); p.o(RED if int(t * 1.5) % 2 else WHITE, 45, 13)
@moves("Sapporo")
def _(p, t): snowballs(p, t, 46, 92, y=G + 3); p.e(GOLD, 61, 24, 69, 32); [p.l(NIGHT, 65, 28, 65 + sin(a) * r, 28 - math.cos(a) * r) for a, r in ((t * 1.2, 3.4), (t * 0.1, 2.4))]
@moves("Seoul")
def _(p, t): gondola(p, t, 78, 42, 98, 27); twinkle(p, t, [(x, 47) for x in range(18, 74, 5)], (RED, GOLD, BLUE, GREEN)); p.o(RED if int(t * 1.5) % 2 else WHITE, 100, 14, 100, 15)
@moves("Beijing")
def _(p, t):                                              # the dragon dance
    x0 = across(t, 17, 52, 60)
    for k in range(22, -1, -1): x, y = x0 - k * 2, G - 5 + round(sin(t * 5 - k * 0.45) * 3); p.r(RED if k % 4 else GOLD, x - 1, y - 2, x + 1, y + 1); p.o(GOLD, x, y - 3) if k % 2 else None; [p.l((90, 90, 110), x, y + 2, x, G + 2) for _ in (0,) if k % 6 == 3]
    y = G - 6 + round(sin(t * 5) * 3); p.r(GOLD, x0 + 1, y - 4, x0 + 7, y + 1); p.r(RED, x0 + 5, y, x0 + 9, y + 1 + int(t * 4) % 2); p.o(NIGHT, x0 + 5, y - 3); p.l(GOLD, x0 + 2, y - 5, x0, y - 7); p.e(ORANGE, x0 + 13, G - 14 + round(sin(t * 3) * 2), x0 + 16, G - 11 + round(sin(t * 3) * 2))
@moves("Shanghai")
def _(p, t):                                              # the tower lights up, and a boat goes down the river
    c = ((240, 90, 170), (120, 110, 255), (60, 200, 220), (255, 120, 90))[int(t * 0.8) % 4]; p.e(c, 48, 38, 62, 50); p.e(c, 51, 22, 59, 30); [p.o(WHITE, 48 + (k * 5 + int(t * 6)) % 15, 44) for k in range(3)]; x = across(t, 9, 16, 24); p.p(BRICK, x - 13, G, x + 13, G, x + 10, G + 3, x - 10, G + 3); p.r((60, 40, 40), x - 10, G - 4, x + 10, G - 1); twinkle(p, t, [(x + n, G - 5) for n in range(-10, 11, 2)], (RED, GOLD)); [p.o(LIT, x + n, G - 2) for n in range(-8, 9, 3)]; waves(p, t, 0, 127)
@moves("Hong Kong")
def _(p, t):                                              # the red junk, and the lights over the harbour
    for k, (x, y) in enumerate(((14, 32), (62, 30), (89, 15), (110, 32))): a = sin(t * 0.9 + k * 1.7) * 16; p.l(((60, 190, 90), (80, 110, 255), (220, 70, 200), (60, 190, 210))[k], x, y, x + a, max(14, y - 16))
    x, y = across(t, 7, 18, 46), round(sin(t * 2)); p.p(WOOD, x - 16, 55 + y, x + 16, 55 + y, x + 10, 60 + y, x - 10, 60 + y); [p.p(RED, x + a, 54 + y, x + a, 54 - h + y, x + a + 9, 58 - h + y, x + a + 11, 54 + y) or [p.l((140, 20, 20), x + a, 54 - n + y, x + a + 9, 54 - n + y) for n in range(4, h - 4, 5)] for a, h in ((-14, 16), (-2, 22))]; waves(p, t, 0, 127)
@moves("Taipei")
def _(p, t): fireworks(p, t, (44, 22, GOLD), (86, 20, PINK), (38, 30, AQUA), (94, 32, GOLD)); [p.o(c, 64 + s * (5 + int(t * 8 + k * 3) % 9), 15 + k * 5) for s in (-1, 1) for k, c in enumerate((GOLD, WHITE, RED, WHITE, GOLD, RED, WHITE))]
@moves("Manila")
def _(p, t):                                              # a vinta on the bay, and star lanterns
    x, y = round(sin(t * 0.5) * 8), round(sin(t * 2)); p.p(WOOD, 36 + x, 54 + y, 82 + x, 54 + y, 74 + x, G + y, 44 + x, G + y); p.l(WOOD, 58 + x, 54 + y, 58 + x, 14 + y); [p.p(c, 58 + x, 15 + y, 58 + i * 5 + x, 50 + y, 63 + i * 5 + x, 50 + y) for i, c in enumerate((RED, GOLD, GREEN, BLUE, PINK))]; p.l(WOOD, 26 + x, G + y, 48 + x, G + y)
    for k, (a, b) in enumerate(((14, 24), (30, 32), (94, 20))): c = (GOLD, PINK, AQUA)[(k + int(t * 2)) % 3]; p.p(c, a, b - 6, a + 2, b - 2, a + 6, b - 2, a + 3, b + 1, a + 4, b + 5, a, b + 3, a - 4, b + 5, a - 3, b + 1, a - 6, b - 2, a - 2, b - 2); p.o(WHITE, a, b); p.l(c, a, b + 6, a, b + 8)
    waves(p, t, 0, 127)
@moves("Singapore")
def _(p, t):                                              # the Merlion spouts, and the roof lights up
    [p.o(WHITE if k % 2 else (150, 230, 240), (10, 7, 5, 4, 3, 3, 3)[a], (38, 40, 43, 46, 49, 53, 57)[a]) for k in range(4) for a in [int(t * 9 + k * 2) % 7]]; [p.o((200, 225, 255), 3 + n, G - abs(int(t * 8 + n) % 4)) for n in (-2, 0, 2, 4)]; twinkle(p, t, [(x, 25) for x in range(52, 118, 4)], (AQUA, PINK, GOLD)); a = sin(t) * 18; p.l((90, 200, 120), 84, 21, 84 + a, 14); p.l((200, 90, 200), 104, 21, 104 - a, 14)
    outrigger(p, t, across(t, 8, 16, 80), RED, 3)
@moves("Perth")
def _(p, t):                                              # a black swan and its little ones
    for k in range(3): x, y = 60 + k * 13 + round(sin(t * 0.6) * 3), G + round(sin(t * 3 + k)); p.e((165, 160, 160), x - 3, y - 4, x + 3, y); p.r((165, 160, 160), x - 4, y - 7, x - 2, y - 4); p.o(NIGHT, x - 4, y - 6); p.o((90, 60, 60), x - 5, y - 5)
    if t % 3 < 0.25: p.o((90, 95, 115), 22, 28)
    waves(p, t, 0, 127)
@moves("Jakarta")
def _(p, t):                                              # the golden flame, and a bajaj
    fire(p, t, 64, 20, 6, 3); x = across(t, 21, 8, 20); c = (240, 120, 30); p.r(c, x - 5, G - 4, x + 5, G - 1); p.p(BLUE, x - 5, G - 5, x - 4, G - 9, x + 2, G - 9, x + 5, G - 5); p.r(LIT, x, G - 8, x + 2, G - 6); p.e(DARK, x - 5, G - 2, x - 2, G + 1); p.e(DARK, x + 3, G - 2, x + 6, G + 1); car(p, across(t, -18, 8, 70), WHITE, -1, G + 4)
@moves("Hanoi")
def _(p, t):                                              # the old turtle of the lake
    x, y = across(t, 7, 12, 46), G + round(sin(t * 1.5)); p.half((60, 110, 60), x, y + 1, 9, 6); [p.o((110, 160, 80), x + n, y - 2 - (n % 2)) for n in (-5, -2, 1, 4)]; p.l((120, 160, 90), x + 8, y, x + 13, y - 3, w=2); p.r((120, 160, 90), x + 12, y - 5, x + 15, y - 3); p.o(NIGHT, x + 14, y - 4); lanterns(p, t, 5, 26, 104); waves(p, t, 0, 127)
@moves("Bangkok")
def _(p, t):                                              # a longtail boat, and lanterns
    lanterns(p, t, 8); x, y = across(t, 15, 20, 30), G + round(sin(t * 3) * 0.7); p.p(WOOD, x - 16, y - 1, x + 12, y - 1, x + 19, y - 7, x + 14, y + 2, x - 13, y + 2); p.r(ORANGE, x - 8, y - 8, x + 4, y - 7); [p.l(GREY, x + n, y - 7, x + n, y - 1) for n in (-8, 4)]; person(p, x - 11, BLUE, y=y - 1); p.l(GREY, x - 14, y - 2, x - 21, y + 2); p.r(PINK, x + 15, y - 6, x + 17, y - 5); waves(p, t, 0, 127)
@moves("Yangon")
def _(p, t):                                              # monks with their lights
    [p.o(WHITE, 64 + round(math.cos(k * 2.4) * k), 16 + k * 3) for k in range(13) if (k + int(t * 4)) % 5 == 0]; x = across(t, 8, 30, 50); [person(p, x - k * 9, (170, 45, 40), t, "walk", G + 3, (120, 80, 50), (190, 130, 80), (150, 35, 35)) or p.o(LIT, x - k * 9 + 3, G - 2) for k in range(4)]
@moves("Dhaka")
def _(p, t):                                              # rickshaws in all colors
    for start, c in ((20, PINK), (96, AQUA)):
        x = across(t, 17, 14, start); p.half(c, x - 6, G - 4, 6, 7); p.r(GOLD, x - 11, G - 4, x - 2, G - 2); p.e(GREY, x - 9, G - 3, x - 4, G + 2); p.e(GREY, x + 5, G - 3, x + 10, G + 2); p.l(GREY, x - 2, G - 2, x + 7, G); p.r(WHITE, x + 1, G - 9, x + 3, G - 5); p.r(SKIN, x + 1, G - 12, x + 3, G - 10); s = int(t * 6) % 2; p.l((60, 70, 120), x + 2, G - 4, x + 4 + s, G - s)
@moves("Kathmandu")
def _(p, t):                                              # prayer flags in the wind, and a yak
    [p.r(c, x, y, x + 1, y + 1 + int(t * 5 + i) % 2) for s in (-1, 1) for i, c in enumerate((BLUE, WHITE, RED, GREEN, GOLD, BLUE, WHITE, RED)) for x, y in [(64 + s * (5 + i * 5), 17 + i * 4 + round(sin(t * 4 + i)))]]; beast(p, across(t, 8, 16, 26), t, (95, 65, 45), y=G + 3, big=1.2, horns=(165, 150, 125))
    if t % 4 < 0.3: p.o(GOLD, 60, 30, 61, 30, 67, 30, 68, 30)
@moves("Kolkata")
def _(p, t): x = across(t, 16, 16, 60); p.r(GOLD, x - 13, 44, x + 12, 48); p.r((250, 225, 130), x - 13, 43, x + 12, 43); [p.o(NIGHT, x + n, 46, x + n + 1, 46) for n in range(-11, 12, 5)]; car(p, across(t, 23, 8, 20), GOLD, 1, G + 3); car(p, across(t, 23, 8, 96), GOLD, 1, G + 3)
@moves("Delhi")
def _(p, t):                                              # the flame, and the tuk-tuks
    fire(p, t, 64, G, 7, 2.4)
    for start, way in ((10, 1), (84, -1)): x = across(t, 20 * way, 8, start); y = G + (4 if way > 0 else 2); p.r(GREEN, x - 5, y - 4, x + 5, y - 1); p.p(GOLD, x - 5, y - 5, x - 4, y - 9, x + 4, y - 9, x + 5, y - 5); p.r(LIT, x - 1, y - 8, x + 1, y - 6); p.o(NIGHT, x - 4, y, x - 3, y, x + 3, y, x + 4, y)
@moves("Mumbai")
def _(p, t): p.ship(16 + round(sin(t * 0.5) * 4), ORANGE, RED, G + round(sin(t * 2))); p.ship(112 + round(sin(t * 0.4 + 1) * 5), WHITE, BLUE, G + round(sin(t * 2 + 2))); [bird(p, across(t, 13 + k * 2, 5, k * 38), 19 + k * 3 + round(sin(t + k) * 2), t + k, (200, 200, 215), 2) for k in range(4)]; waves(p, t, 0, 127)
@moves("Bangalore")
def _(p, t): fountain(p, t, 7, 14, y=G); fountain(p, t + 1, 120, 14, y=G); twinkle(p, t, [(x, 38) for x in range(28, 102, 5)], (GOLD, RED, AQUA)); x = across(t, 12, 8, 50); p.o((255, 170, 60), x, 24 + round(sin(t * 3) * 3)); bird(p, x, 24 + round(sin(t * 3) * 3), t, GREEN, 2)
@moves("Karachi")
def _(p, t):                                              # a truck, painted as they do it there
    x, y = across(t, 15, 20, 28), G + 3; p.r((200, 40, 60), x - 14, y - 12, x + 6, y - 2); p.r(BLUE, x + 7, y - 11, x + 13, y - 2); p.p(GOLD, x - 14, y - 13, x + 14, y - 13, x + 10, y - 16, x - 10, y - 16); p.r(LIT, x + 9, y - 9, x + 12, y - 6); [p.o((GOLD, AQUA, WHITE, PINK, GREEN)[(i + j + int(t * 3)) % 5], x - 12 + i * 3, y - 10 + j * 3) for i in range(6) for j in range(3)]; [p.e(NIGHT, x + n, y - 3, x + n + 4, y + 1) for n in (-11, -5, 7)]; p.o((255, 250, 200), x + 14, y - 3)
@moves("Lahore")
def _(p, t): kite(p, t, 30, 24, RED, 40, 56); kite(p, t + 2, 98, 20, GREEN, 88, 56); kite(p, t + 4, 44, 19, GOLD, 60, 56)
@moves("Tashkent")
def _(p, t): x = across(t, 9, 60, 96); [camel(p, x - k * 27, t + k * 0.4, (RED, BLUE, GREEN)[k], G + 3) for k in range(3)]      # a caravan on the Silk Road
@moves("Maldives")
def _(p, t):                                              # dolphins
    for start, x in ((0, 14), (0.5, 4), (2.2, 70)): o = leap(t + start, x, 26, 9, 4.2, 0.36); [p.p((130, 155, 190), ox - 6, y + round(5 * a), ox, y - 2, ox + 6, y - round(5 * a) + round(10 * max(0, a)), ox, y + 2) or p.o((130, 155, 190), ox - 1, y - 3) or splash(p, x if o[2] < 0.5 else x + 26, o[2] * 2 % 1) for ox, y, a in [(o[0], o[1], (0.5 - o[2]) * 2)]] if o else None
    waves(p, t, 0, 127)
@moves("Kabul")
def _(p, t): [bird(p, round(64 + math.cos(t * 0.9 + k * 0.5) * (24 + k * 3)), round(24 + sin(t * 0.9 + k * 0.5) * 6), t + k * 0.3, WHITE, 2) for k in range(8)]; kite(p, t, 104, 24, RED, 98, 56); kite(p, t + 3, 22, 26, GOLD, 30, 56)      # white doves and kites
@moves("Mauritius")
def _(p, t):                                              # the dodo has a little one
    if t % 3 < 0.25: p.o(GREY, 45, 30)
    x, s = 66 + round(sin(t * 0.8) * 7), int(t * 5) % 2; c = (150, 150, 165); p.e(c, x - 5, G - 8, x + 4, G - 2); p.e(c, x + 1, G - 13, x + 6, G - 8); p.p(SAND, x + 6, G - 12, x + 11, G - 9, x + 6, G - 8); p.o(NIGHT, x + 4, G - 11); p.l(ORANGE, x - 2 - s, G - 2, x - 2 - s, G); p.l(ORANGE, x + 1 + s, G - 2, x + 1 + s, G); p.o(WHITE, x - 6, G - 7, x - 7, G - 8)
@moves("Dubai")
def _(p, t):                                              # the fountains dance
    for k in range(9): h = 5 + 9 * abs(sin(t * 1.6 + k * 0.6)); x = 36 + k * 7; p.l((170, 215, 255), x, G, x + round(sin(t * 1.2 + k * 0.4) * 3), G - h); p.o(WHITE, x + round(sin(t * 1.2 + k * 0.4) * 3), G - h - 1)
    y = 55 - int(t * 14) % 42; p.o(WHITE, 64, y, 64, y + 1, 63, y + 2, 65, y + 2); waves(p, t, 0, 127)
@moves("Tbilisi")
def _(p, t): gondola(p, t, 118, 44, 84, 20); smoke(p, t, 28, 42, 8, 16, 90); car(p, across(t, 18, 8, 30), RED, 1, G + 4)
@moves("Tehran")
def _(p, t): car(p, across(t, 20, 8, 20), WHITE, 1, G + 3); car(p, across(t, 20, 8, 80), GOLD, 1, G + 3); car(p, across(t, -23, 8, 50), RED, -1, G + 5); skier(p, t, 112, 24, 122, 46, RED, 4.4); skier(p, t + 2, 20, 27, 8, 48, BLUE)


# ---- Europe, Africa and the Middle East ----

@moves("Addis Ababa")
def _(p, t): smoke(p, t, 40, 30, 7, 14, 90); smoke(p, t + 1, 72, 30, 7, 14, 90); dress(p, t, 54, WHITE, G + 2, skin=(120, 75, 45)); person(p, 88, GREEN, t, "up", G + 2, (25, 18, 15), (120, 75, 45), WHITE); notes(p, t, 60, 40); [p.o(LIT if (int(t * 6) + x) % 4 else ORANGE, x, 54) for x in (39, 40, 41, 71, 72, 73)]
@moves("Moscow")
def _(p, t): skater(p, t, 8, 104, BLUE, 6, G + 4); skater(p, t + 3, 22, 118, PINK, 7, G + 3); p.o(RED if t % 1.4 < 1 else (90, 15, 15), 116, 17, 115, 17, 117, 17, 116, 16, 116, 18); [p.o(WHITE, x, y) for k, (x, y) in enumerate(((34, 32), (52, 24), (80, 27), (93, 34), (64, 20))) if (k + int(t * 3)) % 5 == 0]
@moves("Nairobi")
def _(p, t):                                              # zebras run by, the giraffe chews
    x = across(t, 24, 30, 40); beast(p, x, t, WHITE, NIGHT, G + 3, 1, None, 8); beast(p, x - 24, t + 0.1, WHITE, NIGHT, G + 3, 0.8, None, 8); p.l((150, 100, 30), 79, 19, 81, 19 + int(t * 2) % 2)
    if t % 4 < 0.3: p.o(GOLD, 76, 16)
@moves("Istanbul")
def _(p, t): x = across(t, 10, 18, 30); p.p(DARK, x - 16, G - 1, x + 16, G - 1, x + 13, G + 3, x - 13, G + 3); p.r(WHITE, x - 13, G - 5, x + 13, G - 2); p.r(WHITE, x - 7, G - 8, x + 7, G - 6); p.r(GOLD, x - 1, G - 12, x + 2, G - 9); smoke(p, t, x, G - 13, -10, 5, 90); [p.o(LIT, x + n, G - 4) for n in range(-11, 12, 3)]; [bird(p, across(t, 14 + k, 5, k * 45), 22 + k * 4 + round(sin(t + k) * 2), t + k, WHITE, 2) for k in range(3)]; waves(p, t, 0, 127)
@moves("Bethlehem")
def _(p, t):                                              # the star shines, and the three kings are on their way
    v = 0.5 + 0.5 * sin(t * 2); [p.l(dim((255, 220, 120), v), 64 + math.cos(a) * 9, 22 + sin(a) * 7, 64 + math.cos(a) * 15, 22 + sin(a) * 11) for a in (0.7, 2.44, 3.84, 5.58)]; p.o(WHITE, 64, 21, 63, 22, 64, 22, 65, 22, 64, 23)
    k = min(1, t % 26 / 8); [camel(p, round(-34 + k * 62) - i * 24 + (20 if i == 0 else 20), t if k < 1 else 0, c, G + 3, q) for i, (c, q) in enumerate(((RED, (130, 60, 190)), (BLUE, (40, 130, 70)), (GREEN, (200, 50, 50))))]
@moves("Cairo")
def _(p, t): x = across(t, 9, 40, 110); camel(p, x, t, RED, G + 3); camel(p, x - 30, t + 0.4, BLUE, G + 3); k = t / 5 % 1; [p.o(dim(WHITE, 1 - n / 6), round(96 + k * 90) - n * 2, round(19 + k * 30) - n) for n in range(6)] if k < 0.3 else None
@moves("Kyiv")
def _(p, t):                                              # carol singers with their star
    for x, c in ((14, RED), (26, (60, 130, 220)), (104, GOLD), (114, PINK)): person(p, x, c, y=G + 3 - (int(t * 3 + x) % 4 == 0), hair=WHITE)
    a = t * 1.5; p.l(WOOD, 20, G + 2, 20, G - 14); [p.l(GOLD, 20, G - 17, 20 + math.cos(a + n * 0.785) * r, G - 17 + sin(a + n * 0.785) * r) for n in range(8) for r in [6 if n % 2 else 4]]; p.r(RED, 19, G - 18, 21, G - 16); notes(p, t, 30, 42); notes(p, t + 1, 108, 42, WHITE)
@moves("Johannesburg")
def _(p, t):                                              # the ear flaps, and it takes a shower
    w = 1.5 + 3.5 * abs(sin(t * 1.4)); p.e((120, 115, 125), 37, 29, 47, 43); p.e((90, 86, 98), 47 - w * 2, 28, 47, 44); p.o(RED if int(t * 1.5) % 2 else (90, 20, 20), 99, 13, 99, 14)
    for k in range(9): a = (t * 0.9 + k / 9) % 1; p.o((150, 205, 255), round(57 + a * 14 + k % 3), round(54 - 60 * a * (1 - a) + a * 3))
    bird(p, 22 + round(sin(t * 0.7) * 3), 29, t * 0.3, WHITE, 2)
@moves("Helsinki")
def _(p, t): x = across(t, 17, 24, 40); p.r(GREEN, x - 20, G - 5, x + 20, G + 2); p.r(LIT, x - 18, G - 4, x + 18, G - 2); [p.l(GREEN, x + n, G - 4, x + n, G - 2) for n in range(-12, 18, 6)]; p.r(GOLD, x - 20, G, x + 20, G); p.l(GREY, x, G - 6, x + 3, G - 9); [p.o(NIGHT, x + n, G + 3, x + n + 1, G + 3) for n in (-14, -8, 8, 14)]; twinkle(p, t, [(x + dx, y) for x in (14, 114) for dx, y in ((0, 36), (-3, 42), (3, 45), (-4, 50), (1, 52))])
@moves("Athens")
def _(p, t):                                              # the guard marches with his big steps
    x, w = 64 + round(sin(t * 0.5) * 40), 1 if math.cos(t * 0.5) > 0 else -1; s = max(0, sin(t * 4)); y = G + 3; p.p(WHITE, x - 1, y - 8, x + 1, y - 8, x + 3, y - 4, x - 3, y - 4); p.r((40, 60, 130), x - 1, y - 11, x + 1, y - 8); p.r((235, 180, 130), x - 1, y - 14, x + 1, y - 12); p.r(RED, x - 1, y - 16, x + 1, y - 15); p.l(NIGHT, x - w * 2, y - 15, x - w * 3, y - 11); p.l(WHITE, x, y - 4, x, y); p.l(WHITE, x, y - 4, x + w * round(4 * s), y - round(3 * s)); p.r(RED, x + w * round(4 * s), y - round(3 * s), x + w * round(4 * s), y - round(3 * s)); p.l(WOOD, x + w * 2, y - 5, x + w * 2, y - 16)
    flag(p, t, 108, 34, 10, [[BLUE, WHITE, BLUE] + [BLUE] * 5, WHITE, BLUE, WHITE, BLUE], 12)
@moves("Cape Town")
def _(p, t): gondola(p, t, 8, 38, 20, 18); [_penguin(p, x + round(sin(t * 1.5 + x) * 1.4), y - round(abs(sin(t * 3 + x)) * 3)) for x, y in ((104, 51), (117, 49))]; waves(p, t, 0, 92)
@moves("Stockholm")
def _(p, t):                                              # Lucia, with candles in her hair
    x = across(t, 7, 34, 56)
    for k in range(5): a = x - k * 9; y = G + 3; p.p(WHITE, a - 1, y - 8, a + 1, y - 8, a + 3, y, a - 3, y); p.r((235, 180, 130), a - 1, y - 11, a + 1, y - 9); p.l(GOLD, a - 1, y - 12, a + 1, y - 12); p.l(RED, a - 1, y - 6, a + 1, y - 6) if k == 0 else p.o(LIT, a + 3, y - 7); [p.o(LIT if (int(t * 7) + n) % 4 else ORANGE, a + n, y - 14) or p.o(WHITE, a + n, y - 13) for n in (-1, 1)] if k == 0 else None
    twinkle(p, t, ((10, 42), (8, 47), (12, 49), (7, 53), (13, 54), (10, 51))); notes(p, t, x + 6, 42)
@moves("Berlin")
def _(p, t):                                              # a Trabi goes through the gate
    car(p, across(t, 15, 8, 20), (120, 190, 215), 1, G + 2); car(p, across(t, -17, 8, 84), (225, 215, 180), -1, G + 5); p.o(RED if int(t * 1.5) % 2 else WHITE, 108, 14, 108, 18); twinkle(p, t, [(x, 27) for x in range(107, 111)], (RED, WHITE)); p.pine(10, 24); twinkle(p, t, ((10, 38), (8, 43), (12, 46), (6, 50), (13, 53), (9, 54)))
@moves("Rome")
def _(p, t): moped(p, across(t, 26, 10, 30), (120, 210, 180), WHITE, RED, G + 3); moped(p, across(t, 22, 10, 100), RED, BLUE, WHITE, G + 5); [p.o(LIT if (int(t * 5) + x + y) % 5 else ORANGE, x + 1, y) for y in (56, 45, 34) for x in range(26, 72, 7)]
@moves("Munich")
def _(p, t):                                              # the band plays
    for k, x in enumerate((12, 23, 106, 116)): y = G + 3 - (int(t * 4 + k * 2) % 4 == 0); person(p, x, (GREEN, RED)[k % 2], t, "out", y, (30, 80, 45), legs=(120, 80, 45)); p.l((30, 80, 45), x - 2, y - 10, x + 2, y - 10); p.o(WHITE, x + 2, y - 12); p.e(GOLD, x + 2, y - 9, x + 6, y - 5); p.o(NIGHT, x + 4, y - 7)
    notes(p, t, 20, 44); notes(p, t + 1.2, 112, 44)
@moves("Lagos")
def _(p, t): [p.r(GOLD, x - 4, 45, x + 4, 48) or p.l(DARK, x - 4, 47, x + 4, 47) or p.o(LIT, x - 2, 46, x, 46, x + 2, 46) for x in (across(t, 20, 6, 10), across(t, 20, 6, 80))]; [p.o((255, 250, 200), across(t, 24, 3, k * 31), 48) for k in range(4)]; outrigger(p, t, across(t, -9, 16, 40), (60, 150, 90), 2, -1); waves(p, t, 0, 127)
@moves("Paris")
def _(p, t):                                              # it sparkles, and somebody brings a baguette home
    n = int(t * 9); [p.o(WHITE, 64 + round((((k * 7919 + n * 104729) % 200) / 100 - 1) * (2 if y < 26 else 2 + (y - 26) * 0.35 if y < 42 else 8 + (y - 42) * 0.7)), y) for k in range(11) for y in [14 + (k * 37 + n * 17) % 42]]
    x = across(t, 14, 8, 20); y = G + 3; s = t * 7; [p.e(GREY, x + a - 3, y - 6, x + a + 3, y) or p.e(GREEN, x + a - 2, y - 5, x + a + 2, y - 1) or p.o(WHITE, round(x + a + math.cos(s) * 2), round(y - 3 + sin(s) * 2)) for a in (-5, 5)]; p.l(RED, x - 5, y - 3, x, y - 7, x + 4, y - 7, x + 5, y - 3); p.r(BLUE, x - 2, y - 13, x, y - 9); p.r((235, 180, 130), x - 1, y - 16, x + 1, y - 14); p.l(RED, x - 2, y - 17, x + 1, y - 17); p.l(BLUE, x, y - 12, x + 4, y - 9); p.l((225, 165, 80), x - 7, y - 14, x - 3, y - 8, w=2)
@moves("Madrid")
def _(p, t): dress(p, t, 14, RED, G + 3); dress(p, t + 1, 114, (225, 60, 120), G + 3); notes(p, t, 20, 42); fountain(p, t, 64, 9, y=G + 2)
@moves("London")
def _(p, t):                                              # a red bus on the bridge, and a boat below it
    x = 48 + (t * 13) % 96; a = [max(56, x - 9), 41, min(127, x + 9), 48]; [p.r(RED, *a), p.l((250, 220, 200), a[0], 45, a[2], 45), [p.o(LIT, x + n, y, x + n + 1, y) for n in range(-7, 8, 4) for y in (43, 47) if 57 < x + n < 126]] if x + 9 > 58 and x - 9 < 126 else None
    x = across(t, -8, 14, 30); p.p(WHITE, x - 11, G, x + 11, G, x + 9, G + 3, x - 9, G + 3); p.r(BLUE, x - 7, G - 3, x + 8, G - 1); [p.o(LIT, x + n, G - 2) for n in range(-5, 8, 3)]; waves(p, t, 0, 127)
@moves("Edinburgh")
def _(p, t):                                              # a piper, and the flag over the castle
    flag(p, t, 91, 14, 9, [[WHITE, BLUE, BLUE, BLUE, WHITE], [BLUE, WHITE, WHITE, WHITE, BLUE], [WHITE, BLUE, BLUE, BLUE, WHITE]], 4); x = 14 + round(sin(t * 0.6) * 5); y = G + 3; s = int(t * 3) % 2
    p.l((235, 180, 130), x - 1 - s, y, x - 1, y - 2); p.l((235, 180, 130), x + 1 + s, y, x + 1, y - 2); p.r(RED, x - 2, y - 5, x + 2, y - 3); p.o(GREEN, x - 1, y - 4, x + 1, y - 4, x, y - 3, x, y - 5); p.r((40, 60, 130), x - 1, y - 9, x + 1, y - 6); p.r((235, 180, 130), x - 1, y - 12, x + 1, y - 10); p.l((40, 40, 50), x - 1, y - 14, x + 1, y - 14); p.l((40, 40, 50), x - 1, y - 13, x + 1, y - 13); p.e((130, 40, 60), x + 2, y - 9, x + 6, y - 5); [p.l(WOOD, x + 3 + n, y - 9, x + 1 + n * 2, y - 15) for n in (0, 2)]; notes(p, t, x + 10, 44)
@moves("Dublin")
def _(p, t): notes(p, t, 22, 30); smoke(p, t, 27, 25, 8, 8, 90); dress(p, t * 1.6, 44, GREEN, G + 1, (190, 80, 30), (235, 180, 130)); person(p, 56, (30, 100, 60), t, "wave", G + 1 - int(t * 5) % 2, (190, 80, 30)); [p.o((255, 250, 200), across(t, 17, 3, 30 + k * 40), 49) for k in range(3) if across(t, 17, 3, 30 + k * 40) > 32]; bird(p, across(t, -11, 5, 20), 20 + round(sin(t) * 2), t, WHITE, 2); waves(p, t, 0, 127)
@moves("Lisbon")
def _(p, t):                                              # tram 28 climbs the hill
    x = 2 + round(31 * there(t, 6)); y = -round(x * 0.05); p.r(GOLD, x, 40 + y, x + 38, 55 + y); p.r(WHITE, x, 38 + y, x + 38, 40 + y); [p.r(LIT, x + n, 43 + y, x + n + 5, 48 + y) for n in (3, 11, 19, 27)]; p.r(WHITE, x, 50 + y, x + 38, 51 + y); p.o(RED, x, 53 + y); p.o((255, 250, 200), x + 38, 53 + y); [p.e(DARK, x + n, 53 + y, x + n + 6, 59 + y) for n in (6, 26)]; p.l(GREY, x + 19, 38 + y, x + 25, 29 + y); p.o(WHITE if int(t * 9) % 6 == 0 else GREY, x + 25, 28 + y); waves(p, t, 0, 127)
@moves("Dakar")
def _(p, t):                                              # drums under the baobab
    dark, hair = (105, 65, 40), (20, 14, 12)
    for x, c in ((36, GOLD), (90, AQUA)): person(p, x, c, y=G + 3, hair=hair, skin=dark); p.p(WOOD, x + 3, G - 3, x + 8, G - 3, x + 6, G + 3, x + 5, G + 3); p.l(WHITE, x + 3, G - 3, x + 8, G - 3); p.l(dark, x + 2, G - 3, x + 5, G - 4 - 3 * (int(t * 7 + x) % 2))
    dress(p, t * 1.5, 47, RED, G + 3, hair, dark); dress(p, t * 1.5 + 1, 80, GREEN, G + 3, hair, dark); notes(p, t, 98, 42)
@moves("Reykjavik")
def _(p, t): aurora(p, t, 17, 52, 76); [smoke(p, t + x, x + 8, 45, 5, 8, 80) for x in (22, 98)]; [p.o(LIT if (int(t * 2) + x) % 5 else (90, 70, 40), x + 3, 54, x + 6, 54) for x in (8, 22, 98, 112)]
@moves("Cape Verde")
def _(p, t):                                              # the volcano throws sparks
    for k in range(11): a = (t * 0.6 + k / 11) % 1; p.o((LIT, ORANGE, RED)[int(a * 3)], round(70 + (k % 5 - 2) * a * 9), max(14, round(25 - 34 * a * (1 - a) + a * a * 16)))
    p.o(LIT if int(t * 4) % 2 else ORANGE, 69, 27, 68, 30, 67, 33); p.ship(17 + round(sin(t * 0.5) * 6), WHITE, BLUE, G + round(sin(t * 2))); waves(p, t, 0, 70)
@moves("the Azores")
def _(p, t):                                              # there she blows
    k = t / 2.6 % 1; h = round(9 * sin(min(1, k * 1.5) * math.pi)); p.l(AQUA, 93, 43, 93, 43 - h) if h > 0 else None; [p.o((170, 225, 255), 93 + s * n, 43 - h + n * n // 3) for s in (-1, 1) for n in range(1, 5)] if h > 2 else None
    if t % 4 < 0.3: p.r((85, 110, 145), 87, 51, 88, 52)
    waves(p, t, 0, 127)
@moves("Greenland")
def _(p, t):                                              # the lights wander, the bears blink, and a sled with dogs runs by
    aurora(p, t, 17, 36, 66); f = (240, 244, 252)
    if t % 3.4 < 0.25: [p.r(f, a - 1, 25, a + 1, 26) for a in (46, 56)]; [p.r(f, a, 39, a, 39) for a in (70, 76)]
    x, y = across(t, 26, 46, 20), G + 4; [beast(p, x - 9 - k * 13, t + k * 0.13, ((150, 150, 165), (110, 80, 60), (90, 95, 115))[k], None, y, 0.6, None, 9) for k in range(3)]; p.l(WOOD, x - 1, y - 5, x - 44, y - 4); p.l(WOOD, x - 58, y, x - 40, y, x - 38, y - 2); p.r(WOOD, x - 56, y - 4, x - 43, y - 2); person(p, x - 54, RED, y=y - 3, hair=WHITE)


# ---- the Americas ----

@moves("Rio")
def _(p, t):                                              # up to the Sugarloaf, and fireworks over the beach
    gondola(p, t, 101, 29, 124, 40)
    fireworks(p, t, (70, 24, GOLD), (14, 28, PINK), (74, 20, AQUA))
@moves("Sao Paulo")
def _(p, t):                                              # cars over the bridge, and one of its many helicopters
    for k in range(6): p.r((255, 250, 200), across(t, 22, 4, k * 24), 49, across(t, 22, 4, k * 24) + 1, 49); p.o(RED, across(t, -17, 4, k * 24 + 9), 50)
    x, y = across(t, -20, 14), 24 + round(sin(t) * 2); p.e(RED, x - 5, y - 2, x + 3, y + 3); p.l(RED, x + 3, y, x + 10, y - 1); p.o(LIT, x - 4, y, x - 3, y); p.l(WHITE, x - (7 if int(t * 12) % 2 else 3), y - 4, x + (5 if int(t * 12) % 2 else 1), y - 4)
@moves("Buenos Aires")
def _(p, t):                                              # a tango at the obelisk
    x, turn = 98 + round(sin(t * 0.8) * 7), sin(t * 2.2); a, b = (-3, 3) if turn > 0 else (3, -3)
    person(p, x + a, (70, 85, 160), y=G + 3, legs=(30, 34, 60)); p.r(WHITE, x + a, G - 3, x + a, G - 1); person(p, x + b, RED, y=G + 3, hair=(40, 20, 15), legs=RED)
    p.p(RED, x + b - 2, G, x + b + 2, G, x + b + 4 * (1 if b > 0 else -1), G + 3, x + b - 1, G + 3); p.l(SKIN, x - 6, G - 4, x + 6, G - 4) if abs(turn) > 0.6 else p.l(SKIN, x - 2, G - 3, x + 2, G - 3); notes(p, t, 104, 44)
@moves("Santiago")
def _(p, t):                                              # a condor sails over the Andes
    x, y = across(t, 15, 10), 20 + round(sin(t * 0.9) * 3); p.l((150, 150, 165), x - 7, y - 1, x - 3, y, x + 3, y, x + 7, y - 1); p.o(WHITE, x - 5, y - 1, x + 5, y - 1, x + 1, y + 1); p.r((90, 90, 105), x - 1, y, x + 1, y + 1)
    for k in range(5): p.o((255, 250, 200), across(t, 24, 3, k * 30), G + 1)
@moves("Newfoundland")
def _(p, t):                                              # the light of Cape Spear, and a whale between the ice
    v = max(0, sin(t * 2.4)); p.r(dim((255, 240, 180), 0.35 + 0.65 * v), 24, 17, 28, 20)
    if v > 0.7: [p.l(dim((150, 130, 60), v), 30, 18, 60, y) for y in (15, 17, 19, 21)]
    k = t / 5 % 1
    if k < 0.5: y = 62 - round(sin(k * 2 * math.pi) * 6); p.half((110, 135, 175), 67, y, 6, 4); p.o(NIGHT, 63, y - 1); [p.o((200, 225, 255), 65 + n, y - 5 - round(4 * sin(k * 20 + n)) - abs(n)) for n in (-2, -1, 0, 1, 2)]
    waves(p, t, 62, 127)
@moves("Halifax")
def _(p, t):                                              # the light goes on and off, the boats ride the waves
    v = max(0, sin(t * 1.6)); p.p(dim((130, 110, 40), v), 91, 18, 91, 20, 0, 28, 0, 14)
    p.ship(24 + round(sin(t * 0.5) * 5), WHITE, RED, G + round(sin(t * 2))); p.ship(48 + round(sin(t * 0.4 + 2) * 4), GOLD, GREEN, G + round(sin(t * 2 + 2))); waves(p, t, 2, 60)
@moves("Bermuda")
def _(p, t):                                              # on the moped, in shorts
    moped(p, across(t, 24, 10), RED, WHITE); waves(p, t, 0, 127)
@moves("San Juan")
def _(p, t):                                              # kites in the wind over the old fort
    kite(p, t, 98, 24, RED, 72, 40); kite(p, t + 2, 62, 18, AQUA, 60, 40); kite(p, t + 4, 118, 19, GOLD, 74, 57)
    waves(p, t, 88, 127)
@moves("Caracas")
def _(p, t): gondola(p, t, 4, 33, 60, 17); gondola(p, t + 6, 4, 33, 60, 17, GOLD)
@moves("New York")
def _(p, t):                                              # the torch burns, and the yellow cabs drive
    p.r(NIGHT, 7, 13, 13, 19); fire(p, t, 10, 20, 7, 2.6)
    for k in range(3): car(p, across(t, 26, 8, k * 47), GOLD, 1, G + 4)
    p.o(RED if int(t * 1.5) % 2 else DARK, 77, 13)
@moves("Bogota")
def _(p, t): gondola(p, t, 69, 24, 107, 45); gondola(p, t + 6, 69, 24, 107, 45, GOLD)
@moves("Washington")
def _(p, t):                                              # the flag, and the tree between the Capitol and the Monument
    flag(p, t, 24, 30, 11, [[BLUE] * 4 + [RED] * 7, [WHITE, BLUE] * 2 + [WHITE] * 7, [BLUE] * 4 + [RED] * 7, WHITE, RED, WHITE, RED], 14); p.o(RED if int(t * 1.5) % 2 else WHITE, 110, 14, 111, 14)
    p.pine(99, 22); twinkle(p, t, ((99, 40), (97, 44), (101, 46), (96, 49), (100, 51), (103, 53), (95, 54), (99, 54))); p.o(GOLD, 99, 35, 98, 36, 99, 36, 100, 36)
@moves("Lima")
def _(p, t):                                              # a little one jumps around the big one
    x, y = 96 + round(sin(t * 0.7) * 14), G - round(abs(sin(t * 4)) * 4); c, s = (240, 225, 200), 1 if math.cos(t * 0.7) > 0 else -1
    p.e(c, x - 6, y - 10, x + 5, y - 4); [p.l(c, x + dx, y - 5, x + dx, y) for dx in (-4, -2, 2, 4)]; p.l(c, x + s * 4, y - 8, x + s * 6, y - 15, w=2); p.r(c, x + s * 6 - 2, y - 17, x + s * 6 + 2, y - 14); p.o(NIGHT, x + s * 7, y - 16); p.o(c, x + s * 6 - 1, y - 19, x + s * 6 + 1, y - 19, x + s * 6 - 1, y - 18, x + s * 6 + 1, y - 18); p.l(GREEN, x + s * 5 - 1, y - 11, x + s * 5 + 1, y - 11)
    p.o((225, 210, 185) if t % 3 < 0.2 else NIGHT, 72, 21)
@moves("Toronto")
def _(p, t):                                              # the tower changes its color, its lift goes up, and the ferry crosses
    p.l((RED, BLUE, GREEN, PINK)[int(t) % 4], 57, 27, 71, 27); y = round(56 - 24 * there(t, 4)); p.r(LIT, 64, y, 64, y + 1); p.o(RED if int(t * 2) % 2 else WHITE, 64, 13)
    x = across(t, 9, 16, 30); p.p(RED, x - 13, G - 1, x + 13, G - 1, x + 10, G + 3, x - 10, G + 3); p.r(WHITE, x - 10, G - 5, x + 9, G - 2); p.r(WHITE, x - 5, G - 9, x + 4, G - 6); [p.o(LIT, x + n, G - 4) for n in range(-8, 9, 3)]; waves(p, t, 0, 127)
@moves("Miami")
def _(p, t):                                              # neon lights, and a convertible on Ocean Drive
    for k, (x, y, c) in enumerate(((22, 36, AQUA), (48, 30, PINK), (74, 38, (90, 150, 255)))): p.l(dim(c, 1 if (int(t * 2) + k) % 3 else 0.3), x, y, x + 22, y)
    for start, c in ((0, PINK), (76, AQUA)):
        x = across(t, 19, 10, start); p.r(c, x - 7, G - 1, x + 7, G + 1); p.l(WHITE, x + 2, G - 4, x + 3, G - 2); p.r(SKIN, x - 2, G - 5, x - 1, G - 3); p.o(NIGHT, x - 2, G - 6, x - 1, G - 6); p.r(NIGHT, x - 5, G + 1, x - 4, G + 2); p.r(NIGHT, x + 4, G + 1, x + 5, G + 2); p.o((255, 250, 200), x + 7, G)
@moves("Atlanta")
def _(p, t):                                              # a happy peach with a bee around it
    [p.r((70, 30, 20), x, 41, x + 1, 41 if t % 3 < 0.2 else 43) for x in (21, 30)]; p.a((70, 30, 20), 21, 42, 31, 50, 20, 160, 1); p.o((255, 90, 90), 18, 46, 19, 46, 33, 46, 34, 46)
    a = t * 1.7; x, y = round(27 + math.cos(a) * 17), round(38 + sin(a * 1.6) * 12); p.r(GOLD, x - 1, y, x + 1, y + 1); p.o(NIGHT, x, y, x, y + 1); p.o(WHITE, x - 1 + int(t * 12) % 2, y - 1, x + 1, y - 1 - int(t * 12) % 2)
@moves("Chicago")
def _(p, t):                                              # the L goes around the Loop
    p.l((70, 60, 55), 44, 54, 127, 54); [p.l((70, 60, 55), x, 54, x, G) for x in range(48, 127, 13)]; x = 44 + (t * 20) % 130; [p.r((170, 175, 190), max(44, a - 11), 47, a, 53) or [p.r(LIT, a - 10 + k * 3, 48, a - 9 + k * 3, 50) for k in range(4) if a - 10 + k * 3 > 44] for a in (x, x - 13, x - 26) if a > 45]
    [p.o(RED if (int(t * 1.5) + k) % 2 else DARK, a, 13) for k, a in enumerate((59, 62, 96, 100))]
@moves("New Orleans")
def _(p, t):                                              # the wheel turns, the chimneys smoke, and there is music on board
    p.e(NIGHT, 98, 40, 116, 56); [p.l(RED, 107, 48, 107 + math.cos(k * math.pi / 4 + t * 1.6) * 11, 48 + sin(k * math.pi / 4 + t * 1.6) * 10) for k in range(8)]
    smoke(p, t, 42, 19, 14, 3, 90); smoke(p, t + 1, 52, 19, 16, 3, 90); notes(p, t, 76, 34); waves(p, t, 0, 100); [p.o((200, 225, 255), 118 + int(t * 9 + k * 3) % 9, 56 - k % 3) for k in range(5)]
@moves("Minneapolis")
def _(p, t): skater(p, t, 24, 74, BLUE); skater(p, t + 4, 34, 108, RED, 6.5, G + 4)
@moves("Houston")
def _(p, t):                                              # ready for the launch, and the astronaut waves
    fire(p, t, 40, 54, -7, 3); [p.e((g, g, g + 5), x - r, G - r / 2, x + r, G + r) for k in range(8) for a in [(t * 0.8 + k / 8) % 1] for r, g in [(1 + a * 3, int(120 * (1 - a) + 25))] for x in [40 + (1 if k % 2 else -1) * (4 + a * 16)]]
    p.l(WHITE, 20, 48, 24, 42 + round(sin(t * 6) * 2), w=2); [p.o(RED if (int(t * 3) + k) % 3 else DARK, 56, 24 + k * 8) for k in range(4)]
@moves("Mexico City")
def _(p, t):                                              # two mariachis, and fires on the pyramid
    fire(p, t, 32, 27, 6, 2); fire(p, t + 1, 52, 27, 6, 2); notes(p, t, 80, 42)
    for x, c in ((74, RED), (84, (30, 90, 200))): y = G + round(max(0, sin(t * 6 + x))); person(p, x, c, y=y + 1); p.l(GOLD, x - 4, y - 9, x + 4, y - 9); p.r(GOLD, x - 1, y - 11, x + 1, y - 10); p.e(ORANGE, x - 2, y - 5, x + 2, y - 2); p.l(WOOD, x + 2, y - 4, x + 5, y - 6)
@moves("Calgary")
def _(p, t): train(p, across(t, 24, 44) + 20, (190, 40, 45), 3, G + 3); fire(p, t, 81, 20, 6, 2)
@moves("Denver")
def _(p, t):                                              # the bear blinks and knocks, and somebody skis
    if t % 3 < 0.25: p.r((45, 115, 225), 36, 21, 38, 23); p.l(NIGHT, 36, 23, 38, 23)
    p.windows(51, 25, 61, 34, LIT if int(t) % 3 else (90, 70, 40), 3, 4, 1); k = 1 if t * 2.5 % 2 < 0.4 else 0; p.e((125, 180, 245), 45 + k, 29, 49 + k, 33); skier(p, t, 113, 20, 102, 38, RED); skier(p, t + 2, 118, 20, 126, 40, GOLD, 4.5)
@moves("Salt Lake City")
def _(p, t):                                              # lights on Temple Square, and skiers above it
    for x in (30, 98): p.pine(x, 16); twinkle(p, t, ((x, 47), (x - 1, 50), (x + 2, 52), (x - 2, 54), (x + 1, 55)))
    twinkle(p, t, [(x, 57) for x in range(38, 92, 4)]); skier(p, t, 110, 20, 122, 48, RED, 4); skier(p, t + 1.5, 14, 26, 4, 50, BLUE, 4.6)
@moves("Phoenix")
def _(p, t):                                              # the roadrunner is faster than everybody else
    twinkle(p, t, [(x + (i % 2) * 2 - 1, round(G - (6 + i * 5) * k)) for x, k in ((34, 1), (66, .6), (112, .75)) for i in range(7)]); x = across(t, 62, 70); c = (90, 130, 190)
    p.e(c, x - 5, G - 7, x + 3, G - 3); p.l(c, x - 5, G - 5, x - 11, G - 8); p.l(c, x + 2, G - 6, x + 5, G - 11, w=2); p.r(c, x + 4, G - 12, x + 7, G - 10); p.l(ORANGE, x + 8, G - 11, x + 10, G - 11); p.o(c, x + 3, G - 13, x + 2, G - 14); p.o(NIGHT, x + 6, G - 11)
    s = int(t * 14) % 2; p.l(ORANGE, x - 1, G - 3, x - 4 + s * 6, G); p.l(ORANGE, x, G - 3, x + 4 - s * 6, G); [p.o((170, 135, 80), x - 14 - k * 5, G - (k + s) % 3) for k in range(6)]
@moves("Vancouver")
def _(p, t):                                              # an orca jumps in the bay
    for start, x in ((0, 6), (2.6, 30)):
        o = leap(t + start, x, 26, 13, 5.2)
        if o:
            orca(p, o[0], o[1], (o[2] - 0.5) * 1.9); splash(p, x if o[2] < 0.5 else x + 26, o[2] * 2 % 1)
    waves(p, t, 0, 127)
@moves("Los Angeles")
def _(p, t):                                              # searchlights of a big premiere
    for x, k in ((46, 0), (64, 2), (84, 4)): a = sin(t * 0.8 + k) * 14; p.p((130, 122, 80), x - 1, 25, x + 1, 25, x + a + 3, 13, x + a - 3, 13)
    twinkle(p, t, [(x, 52 + x % 3) for x in range(30, 98, 6)], (LIT, WHITE)); [p.o((255, 250, 200), across(t, 26, 3, k * 34), G + 2) or p.o(RED, across(t, -22, 3, k * 34), G + 4) for k in range(4)]
@moves("Seattle")
def _(p, t):                                              # the ferry, and the light on the Needle
    p.o(RED if int(t * 1.5) % 2 else WHITE, 60, 13, 60, 14); twinkle(p, t, [(x, 22) for x in range(50, 71, 3)], (GOLD, RED, GREEN)); y = round(54 - 26 * there(t, 4)); p.r(LIT, 60, y, 60, y + 1)
    x = across(t, 8, 20, 34); p.p((30, 110, 70), x - 17, G - 1, x + 17, G - 1, x + 14, G + 3, x - 14, G + 3); p.r(WHITE, x - 15, G - 6, x + 15, G - 2); p.r(WHITE, x - 8, G - 9, x + 8, G - 7); [p.o(LIT, x + n, G - 4) for n in range(-13, 14, 3)]; waves(p, t, 0, 127)
@moves("San Francisco")
def _(p, t):                                              # cars go over the bridge, and the fog comes in under it
    for k in range(7): p.o((255, 250, 200), across(t, 20, 4, k * 20), 47); p.o(RED, across(t, -16, 4, k * 20 + 7), 47)
    for k in range(7): x = across(t, 6, 24, k * 25); v = 46 + k % 3 * 9; p.e((v, v, v + 8), x - 14, 52 + k % 2 * 2, x + 14, 57 + k % 2 * 2)
    bird(p, across(t, -12, 5), 24 + round(sin(t) * 2), t)
@moves("Anchorage")
def _(p, t):                                              # the northern lights wander, and the moose breathes and blinks
    aurora(p, t, 18, 58, 90)
    if t % 3 < 0.25: p.o((125, 80, 45), 75, 30)
    smoke(p, t, 84, 37, 8, 5, 70)


# ---- the last islands, and what is a little longer ----

@moves("the Marquesas")
def _(p, t):                                              # the torches burn, and the tiki looks around
    for x in (12, 53): p.r(NIGHT, x - 3, 31, x + 3, 40); fire(p, t + x, x, 40, 9, 3)
    for x in (24, 34): p.r((135, 125, 115), x + 2, 27, x + 6, 29); dx = round(sin(t * 0.9) * 1.7); p.r(NIGHT, x + 4 + dx, 28, x + 4 + dx, 28) if t % 4 > 0.25 else None
@moves("Tahiti")
def _(p, t):                                              # home over the lagoon, and a fish jumps
    outrigger(p, t, across(t, 11, 18, 26), RED); waves(p, t, 0, 127); o = leap(t, 74, 14, 9, 3.4, 0.3)
    if o: p.l(GOLD, o[0] - 2, o[1] + (1 if o[2] > .5 else -1) * -1, o[0] + 2, o[1] + (1 if o[2] > .5 else -1), w=2); splash(p, 74 if o[2] < .5 else 88, o[2] * 2 % 1)
@moves("Honolulu")
def _(p, t):                                              # a hula at the beach
    for x, k in ((58, 0), (68, 1.2)):
        s = round(sin(t * 3 + k) * 1.6); p.r(SKIN, x - 1, G - 2, x - 1, G + 2); p.r(SKIN, x + 1, G - 2, x + 1, G + 2); p.p(LEAF, x - 2 + s, G - 5, x + 2 + s, G - 5, x + 4 + s, G, x - 4 + s, G); p.r(SKIN, x - 1, G - 8, x + 1, G - 6); p.l(RED, x - 1, G - 7, x + 1, G - 7); p.r(SKIN, x - 1, G - 12, x + 1, G - 9); p.l((45, 28, 20), x - 2, G - 12, x - 2, G - 8); p.l((45, 28, 20), x - 1, G - 13, x + 2, G - 13); p.o(PINK, x + 2, G - 12)
        way = 1 if sin(t * 1.5) > 0 else -1; p.l(SKIN, x + way, G - 8, x + way * 6, G - 9 - s); p.l(SKIN, x - way, G - 8, x - way * 3, G - 7, x + way * 0, G - 6)
    waves(p, t, 50, 127); notes(p, t, 76, 46, PINK)
@moves("Pago Pago")
def _(p, t):                                              # it rains on the Rainmaker, and the boat comes home
    for k in range(16): a = (t * 1.3 + k * 0.37) % 1; x = 58 + k * 17 % 40; p.l((90, 140, 220), x - a * 2, 25 + a * 18, x - a * 2, 26 + a * 18)
    outrigger(p, t, 106 + round(sin(t * 0.4) * 5), ORANGE); waves(p, t, 20, 127)


def _chest(d, x, y, low=3):                               # of tea
    d.rectangle((x - 2, y - 2, x + 2, y - 2 + low), fill=(205, 145, 70)); d.line((x - 2, y - 2, x + 2, y - 2), fill=(240, 190, 110)); d.point((x, y), fill=(90, 50, 20))


@moves("Boston")
def _tea_party(p, t):
    """Boston, December 1773: three men on one ship and two on the other, and chest after chest goes over the side."""
    d = p.d
    for x0, x1 in ((36, 78), (94, 126)):                  # tea in the water
        for x in range(x0, x1):
            if (x * 7 + int(t * 2)) % 5 < 2: d.point((x, 60 + x % 3), fill=(125, 80, 30))
    for i, x in enumerate((38, 57, 77, 97, 122)):
        _chest(d, x, 60 + round(math.sin(t * 2 + i * 2) * 0.8), 2)
    for i, (x, coat) in enumerate(((47, (60, 100, 200)), (57, (200, 50, 50)), (67, (60, 150, 90)), (104, (200, 50, 50)), (115, (60, 100, 200)))):
        way, at = 1 if i % 2 else -1, (t / 2.6 + i * 0.37) % 1
        up = at < 0.35 or at > 0.8
        d.rectangle((x - 1, 42, x + 1, 45), fill=coat); d.line((x - 1, 46, x - 1, 47), fill=WHITE); d.line((x + 1, 46, x + 1, 47), fill=WHITE)
        d.rectangle((x - 1, 40, x + 1, 41), fill=(235, 180, 130)); d.line((x - 2, 39, x + 2, 39), fill=(70, 55, 50)); d.point((x, 38), fill=(70, 55, 50))
        for s in (-1, 1):                                 # his arms: up with the chest, out when he has let go
            d.line((x + s * 2, 42, x + s * 2, 38) if up else (x + s * 2, 43, x + s * 3, 43), fill=coat)
        if up:
            _chest(d, x, 36)
        elif at < 0.62:
            k = (at - 0.35) / 0.27; cx, cy = round(x + way * k * 6), round(36 - 12 * k + 35 * k * k)
            _chest(d, cx, cy); [d.point((cx - way * n, cy - 2 - n * 2), fill=(130, 170, 60)) for n in (1, 2)]
        else:
            k = (at - 0.62) / 0.18
            for n in (-3, -2, 2, 3): d.point((x + way * 6 + round(n * (1 + k)), 58 - round(6 * k * (1 - k) * (5 - abs(n)))), fill=(200, 225, 255))


@moves("Antarctica")
def _penguins(p, t):
    """Antarctica: they wait for him, and as soon as their presents are down they jump for joy. The little one has a hat on."""
    d = p.d
    coat, belly = (38, 44, 66), (240, 242, 248)
    for i, (x, scarf) in enumerate(((10, RED), (35, (60, 150, 230)), (64, None), (95, (60, 170, 80)), (120, GOLD))):
        glad = t - 5.6 - (x + 47) / 46                    # since when the present next to him is there
        y = G - round(abs(math.sin(glad * 5 + i)) * 5) if glad > 0 else G
        lean = 0 if glad > 0 else round(math.sin(t * 2.4 + i * 1.3) * 0.9)      # from one foot to the other
        up = glad > 0 and int(t * 6 + i) % 2
        r, h = (4, 11) if scarf else (3, 7)               # half as wide, and how high the shoulders are
        c, face = (coat, belly) if scarf else ((130, 136, 155), (225, 228, 236))
        for s in (-1, 1):                                 # feet stay on the ice while he rocks; wings go up when he is glad
            d.line((x + s * 2, y, x + s * 3, y), fill=ORANGE)
            d.line((x + s * r, y - h + 2, x + s * (r + 3), y - h - (2 if up else -1)) if glad > 0 else (x + lean + s * (r + 1), y - h + 3, x + lean + s * (r + 1), y - h + 7 - (not scarf) * 2), fill=c, width=2 if glad > 0 and scarf else 1)
        x += lean
        d.ellipse((x - r, y - h - 1, x + r, y - 1), fill=c); d.ellipse((x - r + 2, y - h + 1, x + r - 2, y - 1), fill=face)
        top = y - h - 7 if scarf else y - h - 5
        d.ellipse((x - r + (r > 3), top, x + r - (r > 3), y - h + 1), fill=c)
        d.rectangle((x - 2, top + 3, x + 2, top + 5), fill=face)
        d.point(((x - 1, top + 3), (x + 1, top + 3)), fill=NIGHT); d.line((x, top + 4, x, top + 5), fill=ORANGE)
        if scarf:
            d.line((x - 3, y - h, x + 3, y - h), fill=scarf); d.line((x + 2, y - h, x + 2, y - h + 4), fill=scarf)
        else:
            d.polygon((x - 3, top, x + 3, top, x + 1, top - 5), fill=RED); d.line((x - 3, top + 1, x + 3, top + 1), fill=WHITE); d.rectangle((x + 1, top - 6, x + 2, top - 5), fill=WHITE)
            if glad > 0.5:                                # a heart goes up
                k = (glad - 0.5) % 2.2; hx, hy = x + 9 + round(math.sin(k * 4)), round(40 - k * 9)
                if hy > 16: d.point([(hx + a, hy + b) for a, b in ((-1, -1), (1, -1), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (-1, 1), (0, 1), (1, 1), (0, 2))], fill=(255, 60, 90))
