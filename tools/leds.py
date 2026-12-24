"""Makes a picture of the wall look like LEDs. For the pictures in the instructions."""
from PIL import Image

from app.draw import H, W


def leds(img, k):
    """Every dot becomes k by k pixels, with dark lines and corners in between."""
    global grid
    if not grid or grid.width != W * k:
        dot = Image.new("L", (k, k), 255)
        for x in range(k):
            for y in range(k):
                if (x in (0, k - 1)) + (y in (0, k - 1)) == 2 or x == k - 1 or y == k - 1:
                    dot.putpixel((x, y), 60)
        grid = Image.new("L", (W * k, H * k))
        for x in range(W):
            for y in range(H):
                grid.paste(dot, (x * k, y * k))
    return Image.composite(img.resize((W * k, H * k), Image.NEAREST), Image.new("RGB", (W * k, H * k)), grid)


grid = None
