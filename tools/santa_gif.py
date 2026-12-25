"""Santa on the wall as moving pictures for the README: one round on his way and one at your house; the globe with cities he comes into.
   docker run --rm --user 0 -e TZ=America/New_York -v "$PWD":/srv flightwall python -m tools.santa_gif docs/santa.gif docs/santa-world.gif"""
import datetime
import sys

from PIL import Image

from app import santa, scenes
from app.draw import Canvas
from app.snow import LASTS, snowfall
from tools.leds import leds

LAT, LON, FPS, ROUND = 42.37, -70.97, 10, 7.0          # Boston. After 7 seconds he is back where he was
since = {s[2]["city"]: s[0] + 20 for s in santa.route(2026, LAT, LON)}
evening = datetime.datetime(2026, 12, 24, 19, 24).timestamp()


def film(file, parts, snow=False):
    """Each part: when, from which second, how many seconds, what else the scene should know. With snow between them, as on the wall."""
    shots, img = [], None
    for n, (now, start, seconds, more) in enumerate(parts):
        old = img
        for i in range(int(seconds * FPS)):
            c = Canvas()
            scenes.draw("santa", c, start + i / FPS, {**santa.where(LAT, LON, now), **more}, None)
            img = snowfall(old, c.img, i / FPS, n) if snow and old and i / FPS < LASTS else c.img
            shots.append(leds(img, 4))
    # one palette for all, so that nothing flickers
    some = Image.new("RGB", (shots[0].width, shots[0].height * 24))
    for i in range(24):
        some.paste(shots[i * len(shots) // 24], (0, i * shots[0].height))
    colors = some.quantize(128)
    flat = [s.quantize(palette=colors, dither=Image.Dither.NONE) for s in shots]
    flat[0].save(file, save_all=True, append_images=flat[1:], duration=1000 // FPS, loop=0, optimize=False)
    print(file, len(flat), "pictures")


film(sys.argv[1], [(evening, 3, ROUND, {}), (since[santa.HOME] + 40, 3, ROUND, {})])
city = {"view": "city", "lighthouse": True}
film(sys.argv[2], [(evening, 0, 12, {"view": "globe"}), (since["Paris"], 3.4, 6.6, city), (since["Rome"], 3.4, 6.6, city), (since[santa.HOME], 0, 12, city)], snow=True)
