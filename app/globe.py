"""The earth as a ball. It turns by any small part of a dot, because every dot blends what lies under it: that is why it rolls instead of jumping."""
import math
from functools import lru_cache

from PIL import Image

from .world import LAND

R = 26                                     # dots from its middle to its edge
TILT = math.radians(14)                    # we look at it from a little north
SEA, SOIL, ICE = (8, 34, 92), (38, 128, 52), (190, 208, 230)


@lru_cache(maxsize=1)
def _land():
    """How much land there is around every place, 0 to 1; one more column at the end, so that the last one has a neighbour."""
    n = len(LAND)
    bit = lambda y, x: LAND[max(0, min(n - 1, y))] >> (179 - x % 180) & 1
    rows = [[sum(bit(y + i, x + k) * w for i, k, w in ((0, 0, 4), (0, 1, 2), (0, -1, 2), (1, 0, 2), (-1, 0, 2))) / 12 for x in range(180)] for y in range(n)]
    return [row + row[:1] for row in rows]


@lru_cache(maxsize=1)
def _edge():
    """What belongs to the ball, for pasting it."""
    out = Image.new("L", (2 * R + 1, 2 * R + 1))
    for px, py in _dots():
        out.putpixel((px + R, py + R), 255)
    return out


@lru_cache(maxsize=None)
def _colors(light, cold):
    """From sea to land in 17 steps, for this much light (0 to 12). In the cold north the land is white."""
    soil = [a + (b - a) * cold / 4 for a, b in zip(SOIL, ICE)]
    return [bytes(int((a + (b - a) * min(1, v / 11)) * light / 12) for a, b in zip(SEA, soil)) for v in range(17)]


@lru_cache(maxsize=1)
def _dots():
    """For every dot of the ball: the row of the map, how far east of the middle, and its colours."""
    out, land = {}, _land()
    for py in range(-R, R + 1):
        for px in range(-R, R + 1):
            x, y = px / (R + 0.4), -py / (R + 0.4)
            if x * x + y * y > 1:
                continue
            z = math.sqrt(1 - x * x - y * y)
            lat = math.degrees(math.asin(max(-1, min(1, y * math.cos(TILT) + z * math.sin(TILT)))))
            east = math.degrees(math.atan2(x, z * math.cos(TILT) - y * math.sin(TILT)))
            light = max(2, min(12, round(12 * (0.3 + 0.75 * max(0, z * 0.85 - x * 0.3 + y * 0.35)))))
            cold = 4 if lat < -62 else max(0, min(4, round((lat - 48) / 5)))
            out[px, py] = (land[max(0, min(89, int((90 - lat) / 2)))], east / 2, _colors(light, cold))
    return out


def globe(lon):
    """The ball with this longitude in front, and its mask."""
    size, dots, middle = 2 * R + 1, _dots(), (lon + 180) / 2 - 0.5
    raw = bytearray(size * size * 3)
    for (px, py), (row, east, colors) in dots.items():
        u = (middle + east) % 180
        i = int(u)
        k = ((py + R) * size + px + R) * 3
        raw[k:k + 3] = colors[int((row[i] + (row[i + 1] - row[i]) * (u - i)) * 16)]
    return Image.frombytes("RGB", (size, size), bytes(raw)), _edge()


def spot(lat, lon, front, high=1.0):
    """Where a place is on the ball, from its middle, and whether we can see it. `high`: 1 is on the ground."""
    a, b = math.radians(lat), math.radians(lon - front)
    x, y, z = math.cos(a) * math.sin(b), math.sin(a), math.cos(a) * math.cos(b)
    up, near = y * math.cos(TILT) - z * math.sin(TILT), y * math.sin(TILT) + z * math.cos(TILT)
    return x * R * high, -up * R * high, near > 0.05 or math.hypot(x, up) * high > 1.02
