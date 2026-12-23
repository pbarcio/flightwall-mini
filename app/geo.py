import math


def miles(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 3958.8 * 2 * math.asin(min(1, math.sqrt(h)))


def bearing(lat1, lon1, lat2, lon2):
    p1, p2, dl = math.radians(lat1), math.radians(lat2), math.radians(lon2 - lon1)
    return math.degrees(math.atan2(math.sin(dl) * math.cos(p2), math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl))) % 360


def on_the_way(a, b, lat, lon):
    """Is this position believable for a flight from a to b? Route lists are sometimes wrong."""
    whole = miles(a["lat"], a["lon"], b["lat"], b["lon"])
    return miles(a["lat"], a["lon"], lat, lon) + miles(lat, lon, b["lat"], b["lon"]) < whole * 1.2 + 80


def flown(a, b, lat, lon):
    """How much of the way is done, 0 to 1."""
    done, left = miles(a["lat"], a["lon"], lat, lon), miles(lat, lon, b["lat"], b["lon"])
    return done / (done + left) if done + left else 0
