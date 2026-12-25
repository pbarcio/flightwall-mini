"""Makes app/world.py: the land of the earth in 128 x 52 dots, from the public domain map of naturalearthdata.com (ne_110m_land.geojson).
   docker run --rm --user 0 -v "$PWD":/srv -v /folder/with/the/map:/map flightwall python -m tools.world_map /map/ne_110m_land.geojson app/world.py"""
import json
import sys

from PIL import Image, ImageDraw

W, ROWS, TOP, LOW, K = 128, 52, 80, -56, 8       # K: drawn this much larger first, then a dot is land when a third of it is
img = Image.new("L", (W * K, ROWS * K))
d = ImageDraw.Draw(img)
at = lambda lon, lat: ((lon + 180) / 360 * W * K, (TOP - lat) / (TOP - LOW) * ROWS * K)
for f in json.load(open(sys.argv[1]))["features"]:
    g = f["geometry"]
    for poly in [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]:
        d.polygon([at(*p[:2]) for p in poly[0]], fill=255)
        for hole in poly[1:]:
            d.polygon([at(*p[:2]) for p in hole], fill=0)
small = img.resize((W, ROWS), Image.BOX)
rows = [f"{sum((small.getpixel((x, y)) > 85) << (W - 1 - x) for x in range(W)):032x}" for y in range(ROWS)]
with open(sys.argv[2], "w") as out:
    out.write(f'"""The land of the earth, made by tools/world_map.py. One row of dots each line, {TOP} degrees north to {-LOW} south. Map: Natural Earth."""\n')
    out.write(f"NORTH, SOUTH = {TOP}, {LOW}\nLAND = [\n" + "".join(f'    0x{r},\n' for r in rows) + "]\n")
