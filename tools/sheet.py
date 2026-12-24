"""Draws the sample screens onto one picture, as LEDs, to look them over (and for the README).
   docker run --rm --user 0 -v "$PWD":/srv -v /your/data:/data flightwall python -m tools.sheet out.png /data [scene ...]"""
import json
import os
import sys

from PIL import Image

from app import samples, scenes
from app.draw import H, W, Canvas
from app.logos import Logos
from tools.leds import leds

out, data, names = sys.argv[1], sys.argv[2], sys.argv[3:] or samples.NAMES
logos = Logos(os.path.join(data, "logos"))
titles = json.load(open(os.path.join(data, "sample-titles.json"))) if os.path.exists(os.path.join(data, "sample-titles.json")) else []
shots = []
for n in names:
    for scene, d in samples.make(n, titles):
        c = Canvas()
        scenes.draw(scene, c, 3.0, d, logos)
        shots.append(c.img)
k, gap = 5, 12
cols = 3
rows = (len(shots) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (W * k + gap) + gap, rows * (H * k + gap) + gap), (40, 42, 48))
for i, s in enumerate(shots):
    sheet.paste(leds(s, k), (gap + i % cols * (W * k + gap), gap + i // cols * (H * k + gap)))
sheet.save(out)
print(sheet.size, len(shots))
