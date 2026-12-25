"""Where Santa is. Nobody has to be asked: he is in every place around midnight, so the time zones tell. He leaves the North
Pole for the first midnight of December 25 on earth, goes west around the world with the night, and stops at our house too."""
import functools
import time
import zoneinfo
from datetime import datetime

from .geo import miles

POLE = {"city": "the North Pole", "lat": 90.0, "lon": 0.0}
HOME = "your house"
GIFTS = 7_900_000_000
READY, TRIP, STOP = 24 * 3600, 3600, 0.4       # packing before he leaves; from and to the Pole; how much of the time at one place he stays there
STOPS = """
Pacific/Kiritimati: Kiritimati 1.9 -157.4
Pacific/Chatham: Chatham Islands -43.9 -176.5
Pacific/Auckland: Auckland -36.8 174.8, Wellington -41.3 174.8, Christchurch -43.5 172.6
Pacific/Tongatapu: Tonga -21.1 -175.2
Pacific/Fiji: Suva -18.1 178.4
Pacific/Majuro: Majuro 7.1 171.4
Australia/Sydney: Sydney -33.9 151.2, Melbourne -37.8 145.0, Hobart -42.9 147.3
Pacific/Noumea: Noumea -22.3 166.5
Australia/Adelaide: Adelaide -34.9 138.6
Australia/Brisbane: Brisbane -27.5 153.0
Pacific/Guam: Guam 13.4 144.8
Australia/Darwin: Darwin -12.5 130.8
Asia/Tokyo: Tokyo 35.7 139.7, Osaka 34.7 135.5, Sapporo 43.1 141.4
Asia/Seoul: Seoul 37.6 127.0
Asia/Shanghai: Beijing 39.9 116.4, Shanghai 31.2 121.5
Asia/Hong_Kong: Hong Kong 22.3 114.2
Asia/Taipei: Taipei 25.0 121.6
Asia/Manila: Manila 14.6 121.0
Asia/Singapore: Singapore 1.4 103.8
Australia/Perth: Perth -31.9 115.9
Asia/Bangkok: Bangkok 13.8 100.5, Hanoi 21.0 105.8
Asia/Jakarta: Jakarta -6.2 106.8
Asia/Yangon: Yangon 16.8 96.2
Asia/Dhaka: Dhaka 23.8 90.4
Asia/Kathmandu: Kathmandu 27.7 85.3
Asia/Kolkata: Delhi 28.6 77.2, Mumbai 19.1 72.9, Kolkata 22.6 88.4, Bangalore 13.0 77.6
Asia/Karachi: Karachi 24.9 67.0, Lahore 31.5 74.3
Asia/Tashkent: Tashkent 41.3 69.2
Indian/Maldives: Maldives 4.2 73.5
Asia/Kabul: Kabul 34.5 69.2
Asia/Dubai: Dubai 25.2 55.3
Asia/Tbilisi: Tbilisi 41.7 44.8
Indian/Mauritius: Mauritius -20.2 57.5
Asia/Tehran: Tehran 35.7 51.4
Europe/Moscow: Moscow 55.8 37.6
Europe/Istanbul: Istanbul 41.0 29.0
Africa/Nairobi: Nairobi -1.3 36.8
Africa/Addis_Ababa: Addis Ababa 9.0 38.7
Europe/Helsinki: Helsinki 60.2 24.9
Europe/Kyiv: Kyiv 50.5 30.5
Europe/Athens: Athens 38.0 23.7
Africa/Cairo: Cairo 30.0 31.2
Asia/Jerusalem: Bethlehem 31.7 35.2
Africa/Johannesburg: Cape Town -33.9 18.4, Johannesburg -26.2 28.0
Europe/Stockholm: Stockholm 59.3 18.1
Europe/Berlin: Berlin 52.5 13.4, Munich 48.1 11.6
Europe/Paris: Paris 48.9 2.4
Europe/Rome: Rome 41.9 12.5
Europe/Madrid: Madrid 40.4 -3.7
Africa/Lagos: Lagos 6.5 3.4
Europe/London: London 51.5 -0.1, Edinburgh 55.9 -3.2
Europe/Dublin: Dublin 53.3 -6.3
Europe/Lisbon: Lisbon 38.7 -9.1
Atlantic/Reykjavik: Reykjavik 64.1 -21.9
Africa/Dakar: Dakar 14.7 -17.5
Atlantic/Azores: the Azores 37.7 -25.7
Atlantic/Cape_Verde: Cape Verde 14.9 -23.5
America/Nuuk: Greenland 64.2 -51.7
America/Sao_Paulo: Rio -22.9 -43.2, Sao Paulo -23.6 -46.6
America/Argentina/Buenos_Aires: Buenos Aires -34.6 -58.4
America/Santiago: Santiago -33.4 -70.7
America/St_Johns: Newfoundland 47.6 -52.7
America/Halifax: Halifax 44.6 -63.6
Atlantic/Bermuda: Bermuda 32.3 -64.8
America/Puerto_Rico: San Juan 18.5 -66.1
America/Caracas: Caracas 10.5 -66.9
America/New_York: New York 40.7 -74.0, Boston 42.4 -71.1, Washington 38.9 -77.0, Atlanta 33.7 -84.4, Miami 25.8 -80.2
America/Toronto: Toronto 43.7 -79.4
America/Bogota: Bogota 4.7 -74.1
America/Lima: Lima -12.0 -77.0
America/Chicago: Chicago 41.9 -87.6, New Orleans 30.0 -90.1, Houston 29.8 -95.4, Minneapolis 45.0 -93.3
America/Mexico_City: Mexico City 19.4 -99.1
America/Denver: Denver 39.7 -105.0, Salt Lake City 40.8 -111.9
America/Phoenix: Phoenix 33.4 -112.1
America/Edmonton: Calgary 51.0 -114.1
America/Los_Angeles: Los Angeles 34.1 -118.2, San Francisco 37.8 -122.4, Seattle 47.6 -122.3
America/Vancouver: Vancouver 49.3 -123.1
America/Anchorage: Anchorage 61.2 -149.9
Pacific/Marquesas: the Marquesas -8.9 -140.1
Pacific/Honolulu: Honolulu 21.3 -157.9
Pacific/Tahiti: Tahiti -17.5 -149.6
Pacific/Pago_Pago: Pago Pago -14.3 -170.7"""


def _places():
    for line in STOPS.strip().splitlines():
        zone, places = line.split(": ", 1)
        for p in places.split(", "):
            city, lat, lon = p.rsplit(" ", 2)
            yield zone, {"city": city, "lat": float(lat), "lon": float(lon)}


def _shortest(nights):
    """The places of each night in the order with the fewest miles for the whole trip."""
    far = lambda a, b: miles(a["lat"], a["lon"], b["lat"], b["lon"])
    ways = [(0, [])]                   # (miles, places): the best way up to now for each place the last night can end in
    for places in nights:
        n = len(places)
        between = [[far(a, b) for b in places] for a in places]
        # the best way through some of tonight's places (one bit each) that ends in place i
        best = {(1 << i, i): min(((m + (far(way[-1], p) if way else 0), way + [p]) for m, way in ways), key=lambda w: w[0]) for i, p in enumerate(places)}
        for been in range(1, 1 << n):
            for i in range(n):
                if been >> i & 1:
                    m, way = best[been, i]
                    for j in range(n):
                        if not been >> j & 1 and ((been | 1 << j, j) not in best or m + between[i][j] < best[been | 1 << j, j][0]):
                            best[been | 1 << j, j] = m + between[i][j], way + [places[j]]
        ways = [best[(1 << n) - 1, i] for i in range(n)]
    return min(ways, key=lambda w: w[0])[1]


@functools.lru_cache(maxsize=4)
def route(year, lat, lon):
    """Every stop as (from when, until when, place). Places with the same midnight share the time until the next one."""
    nights = {time.mktime((year, 12, 25, 0, 0, 0, 0, 0, -1)): [{"city": HOME, "lat": lat, "lon": lon}]}
    for zone, p in _places():
        if miles(lat, lon, p["lat"], p["lon"]) > 25:         # our own town: he comes to our house there
            nights.setdefault(datetime(year, 12, 25, tzinfo=zoneinfo.ZoneInfo(zone)).timestamp(), []).append(p)
    starts = sorted(nights)
    out, places = [], iter(_shortest([nights[s] for s in starts]))
    for start, end in zip(starts, starts[1:] + [starts[-1] + 1800]):
        each = (end - start) / len(nights[start])
        for _ in nights[start]:
            out.append((start, start + each * STOP, next(places)))
            start += each
    return out


def where(lat, lon, now=None):
    """Everything about Santa at this moment, or None when it isn't Christmas."""
    now = now or time.time()
    stops = route(time.gmtime(now).tm_year, lat, lon)
    leaves, back = stops[0][0] - TRIP, stops[-1][1] + TRIP
    after = time.mktime((time.gmtime(now).tm_year, 12, 26, 0, 0, 0, 0, 0, -1))
    if not leaves - READY <= now < max(back, after):
        return None
    ours = next(s for s in stops if s[2]["city"] == HOME)
    # for the map: every stop so far, where he is, where he goes next, and our house
    dot = lambda p: (p["lat"], p["lon"])
    d = {"trail": [(90, stops[0][2]["lon"])] + [dot(p) for since, _, p in stops if since <= now], "home": (lat, lon), "spot": (90, stops[0][2]["lon"]), "next": dot(stops[0][2]),
         "now": now, "leaves": leaves, "comes": ours[0], "been": now > ours[1], "here": ours[0] <= now <= ours[1], "part": 0,
         "gifts": round(GIFTS * max(0, min(1, (now - stops[0][0]) / (stops[-1][1] - stops[0][0]))))}
    if now < leaves:
        return {**d, "phase": "ready", "at": POLE, "miles": miles(lat, lon, 90, 0)}
    if now >= back:
        return {**d, "spot": (90, stops[-1][2]["lon"]), "next": None, "phase": "done", "at": POLE, "miles": miles(lat, lon, 90, 0)}
    way = [(leaves, leaves, POLE), *stops, (back, back, POLE)]
    i = max(k for k, s in enumerate(way) if s[0] <= now)
    since, until, a = way[i]
    nearby = lambda p, other: (p["lat"], other["lon"] if p is POLE else p["lon"])      # the Pole is straight up from anywhere
    d["next"] = nearby(way[i + 1][2], a) if i + 1 < len(way) else None
    if now <= until:
        return {**d, "spot": dot(a), "phase": "there", "at": a, "miles": miles(lat, lon, a["lat"], a["lon"])}
    b = way[i + 1]
    part = (now - until) / (b[0] - until)
    # straight across the map is good enough, the short way around
    turn = (b[2]["lon"] - a["lon"] + 180) % 360 - 180 if 90.0 not in (a["lat"], b[2]["lat"]) else 0
    east = (a["lon"] if b[2]["lat"] == 90 else b[2]["lon"]) if not turn else a["lon"] + turn * part
    north = a["lat"] + (b[2]["lat"] - a["lat"]) * part
    return {**d, "spot": (north, b[2]["lon"] if a is POLE else east), "phase": "flying", "at": a, "to": b[2], "part": part, "miles": miles(lat, lon, north, east)}
