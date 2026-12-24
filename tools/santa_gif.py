"""Santa on the wall as a moving picture for the README: one round on his way, one round when he is at your house.
   docker run --rm --user 0 -e TZ=America/New_York -v "$PWD":/srv flightwall python -m tools.santa_gif docs/santa.gif"""
import datetime
import sys

from PIL import Image

from app import santa, scenes
from app.draw import Canvas
from tools.leds import leds

LAT, LON, FPS, ROUND = 42.37, -70.97, 10, 7.0          # Boston. After 7 seconds he is back where he was
home = next(s for s in santa.route(2026, LAT, LON) if s[2]["city"] == santa.HOME)
shots = []
for now in (datetime.datetime(2026, 12, 24, 19, 24).timestamp(), home[0] + 60):
    for i in range(int(ROUND * FPS)):
        c = Canvas()
        scenes.draw("santa", c, 3 + i / FPS, santa.where(LAT, LON, now), None)
        shots.append(leds(c.img, 4))
# one palette for all, so that nothing flickers
some = Image.new("RGB", (shots[0].width, shots[0].height * 10))
for i, s in enumerate(shots[::len(shots) // 10][:10]):
    some.paste(s, (0, i * s.height))
colors = some.quantize(64)
flat = [s.quantize(palette=colors, dither=Image.Dither.NONE) for s in shots]
flat[0].save(sys.argv[1], save_all=True, append_images=flat[1:], duration=1000 // FPS, loop=0, optimize=False)
print(len(flat), "pictures")
