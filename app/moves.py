"""What moves in the cities when Santa comes, on top of their pictures from cities.py: people, animals, boats, trains, lights. `t` is in seconds."""
import math

from .cities import AQUA, BLUE, BRICK, DARK, G, GOLD, GREEN, GREY, LEAF, LIT, NIGHT, ORANGE, PINE, PINK, RED, ROCK, SAND, SEA, SHADE, SKIN, SNOW, STEEL, STONE, WHITE, WOOD, Pen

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


# ---- the places ----

@moves("Rio")
def _(p, t):                                              # up to the Sugarloaf, and fireworks over the beach
    gondola(p, t, 101, 29, 124, 40)
    for k, (x, y, c) in enumerate(((70, 24, GOLD), (14, 28, PINK), (74, 18, AQUA))):
        a = (t / 2.4 + k / 3) % 1
        if a < 0.3: p.l(GOLD, x, 48 - (48 - y) * a / 0.3, x, 50 - (48 - y) * a / 0.3)
        else: [p.o(dim(c, 1.3 - a), round(x + math.cos(n * 0.785) * r), max(13, round(y + sin(n * 0.785) * r + a * 3))) for n in range(8) for r in ((a - 0.3) * 8, (a - 0.3) * 13)]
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
    x = across(t, 24, 10); p.l(RED, x - 4, G - 3, x + 3, G - 3); p.l(RED, x + 3, G - 3, x + 4, G - 7); p.e(GREY, x - 6, G - 3, x - 3, G); p.e(GREY, x + 3, G - 3, x + 6, G); p.r(WHITE, x - 2, G - 9, x, G - 6); p.r(PINK, x - 2, G - 5, x + 1, G - 4); p.r(SKIN, x - 2, G - 12, x, G - 10); p.l(BLUE, x - 2, G - 13, x, G - 13); p.l(WHITE, x, G - 8, x + 3, G - 7); waves(p, t, 0, 127)
@moves("San Juan")
def _(p, t):                                              # kites in the wind over the old fort
    for k, (x, y, c, s) in enumerate(((98, 24, RED, 72), (62, 18, AQUA, 60), (118, 19, GOLD, 74))):
        x, y = x + round(sin(t * 0.9 + k * 2) * 5), y + round(sin(t * 1.7 + k) * 2); p.l((90, 90, 100), x, y + 3, s, 40 if s < 74 else 57); p.p(c, x - 3, y, x, y - 3, x + 3, y, x, y + 4); [p.o(c, x + round(sin(t * 6 + n) * 1.5), y + 5 + n) for n in range(4)]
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
    for x in range(0, 128):
        m = 18 + sin(x / 11 + t * 0.8) * 4 + sin(x / 5 - t * 0.5) * 1.5
        if not 58 <= x <= 90: [p.o((0, int(170 - k * 24), int(70 + k * 14)), x, round(m + k)) for k in range(6) if (x + k) % 2 and m + k >= 13]
    if t % 3 < 0.25: p.o((125, 80, 45), 75, 30)
    smoke(p, t, 84, 37, 8, 5, 70)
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
