"""Snow between two screens: it falls over the old one, slides down it, and the new one is behind it. What is left at the bottom melts away."""
import math
import random

from PIL import Image, ImageDraw

from .draw import H, W

LASTS = 2.4                                      # seconds
LANDS, FLAKES = 1.55, 110
TOP, MIDDLE, LOW = (215, 228, 245), (150, 172, 205), (88, 108, 145)       # not quite white: a wall full of white is a flash at night


def _hills(rnd, *waves):
    """A line that goes up and down, different every time."""
    parts = [(size, rnd.uniform(0, 6.3), long * rnd.uniform(0.8, 1.2)) for size, long in waves]
    return [sum(size * math.sin(x / long + start) for size, start, long in parts) for x in range(W)]


def snowfall(old, new, t, seed=0):
    """The picture `t` seconds after the change, or `new` when it is over."""
    if t >= LASTS:
        return new
    rnd = random.Random(seed)
    edge, thick = _hills(rnd, (6, 19), (3, 7), (1, 2.3)), _hills(rnd, (2, 13), (1.2, 4))
    p = max(0, min(1, (t - 0.25) / (LANDS - 0.25)))
    front = -22 + (H + 44) * p ** 1.35           # slow at first, like a roof that lets go of its snow
    melt = max(0, 1 - max(0, t - LANDS) / (LASTS - LANDS - 0.1)) ** 1.5
    out, mask = old.copy(), Image.new("L", (W, H))
    shown = ImageDraw.Draw(mask)
    tops = []
    for x in range(W):
        deep = 8 + thick[x]
        top = min(front + edge[x] - deep, H - (deep + edge[x] * 0.4) * melt)
        tops.append((x, round(top), round(front + edge[x])))
        if top > 0:
            shown.line((x, 0, x, round(top) - 1), fill=255)
    out.paste(new, (0, 0), mask)
    d = ImageDraw.Draw(out)
    for x, top, low in tops:
        if top < H and low > 0:
            d.line((x, top + 3, x, low), fill=LOW)
            d.line((x, top + 1, x, min(low, top + 3)), fill=MIDDLE)
            d.point((x, top), fill=TOP)
    for i in range(FLAKES):
        near, x, starts = rnd.choice((0.5, 0.75, 1)), rnd.uniform(-4, W + 4), rnd.uniform(-0.1, 1.5)
        y, x = (t - starts) * (38 + 45 * near) - 2, x + math.sin(t * rnd.uniform(2, 4) + i) * 3
        if t < starts or y > H:
            continue
        fill = tuple(int(v * near) for v in (235, 240, 255))
        if i % 9 == 0:                           # a big one, a star with six arms as well as ten dots allow
            d.line((x - 2, y, x + 2, y), fill=fill)
            d.line((x, y - 2, x, y + 2), fill=fill)
            d.point(((x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1), (x + 1, y + 1)), fill=MIDDLE)
        elif near == 1:
            d.rectangle((x, y, x + 1, y + 1), fill=fill)
        else:
            d.point((x, y), fill=fill)
    return out
