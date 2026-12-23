"""Logos on disk: airlines from a public set, show and movie title logos from our own Sonarr/Radarr."""
import io
import os
import re
import time
from collections import OrderedDict

from PIL import Image

from .draw import cover, logo

AIRLINES = "https://raw.githubusercontent.com/Jxck-S/airline-logos/main/flightaware_logos/{}.png"


class Logos:
    def __init__(self, folder):
        self.folder = folder
        os.makedirs(folder, exist_ok=True)
        self.sized = OrderedDict()

    def path(self, key):
        return os.path.join(self.folder, re.sub(r"[^A-Za-z0-9_-]", "_", key) + ".png")

    def has(self, key):
        """True or False once we know, None when it was never asked for (or a miss is a week old)."""
        p = self.path(key)
        if os.path.exists(p):
            return True
        try:
            return False if time.time() - os.path.getmtime(p + ".none") < 7 * 86400 else None
        except OSError:
            return None

    def age(self, key):
        """Seconds since it was fetched."""
        return time.time() - os.path.getmtime(self.path(key))

    def keep(self, key, data):
        """Save a picture; None marks that there is no logo."""
        p = self.path(key)
        if data:
            try:
                Image.open(io.BytesIO(data)).verify()
            except Exception:
                data = None
        if data:
            with open(p + ".tmp", "wb") as f:
                f.write(data)
            os.replace(p + ".tmp", p)
            self.sized = OrderedDict((k, v) for k, v in self.sized.items() if k[0] != key)
        else:
            open(p + ".none", "w").close()

    def fit(self, key, w, h):
        """The logo made ready for the wall at this size, or None."""
        return self._ready((key, w, h), lambda img: logo(img, w, h))

    def cover(self, key, w, h):
        """The cover of a book: as it is, only smaller."""
        return self._ready((key, w, h, "cover"), lambda img: cover(img, w, h))

    def _ready(self, k, make):
        if k in self.sized:
            self.sized.move_to_end(k)
            return self.sized[k]
        p = self.path(k[0])
        if not os.path.exists(p):
            return None
        try:
            img = make(Image.open(p))
        except Exception:
            img = None
        self.sized[k] = img
        if len(self.sized) > 200:
            self.sized.popitem(last=False)
        return img
