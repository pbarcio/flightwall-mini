"""The board of an airport: what just landed, what is on its way in, and what takes off next. Any airport with an IATA code.

Two sources that need each other:
- the radar (ADS-B) sees planes land and leave the moment they do it, but often doesn't know where a regional flight comes from;
- the timetable (FlightAware's AeroAPI, with a key of one's own) knows cities, gates, delays and what is still to come. Every
  question costs a little of a free monthly allowance, so it is only asked by day, and there is a limit per month."""
import calendar
import datetime
import json
import os
import re
import time
import zoneinfo

import aiohttp

from .geo import bearing, miles
from .times import parse, when

API = "https://aeroapi.flightaware.com/aeroapi"
MOST = 900              # questions a month: $4.50 of the $5 that are free
PRICE, CHECK = 0.005, 6 * 3600      # what one costs, and how often we compare our count with theirs
FROM, TO, EVERY = 7, 20, 3600      # the whole day in the morning, then updates between these hours, this often at most
PAGES = 4               # for a whole day; a small airport needs two, and a big one shows only its next flights anyway
OLD = 95 * 60           # after this long without a new answer we no longer claim that a flight is on time
LANDED, LEFT = 6 * 3600, 40 * 60
# regional airlines fly under the name of a big one, and nobody knows them by their own
AIRLINES = {"AAL": ("American", "AA"), "JIA": ("American", "AA"), "PDT": ("American", "AA"), "ENY": ("American", "AA"), "UAL": ("United", "UA"), "ASH": ("United", "UA"), "GJS": ("United", "UA"),
            "DAL": ("Delta", "DL"), "EDV": ("Delta", "DL"), "SWA": ("Southwest", "WN"), "JBU": ("JetBlue", "B6"), "MXY": ("Breeze", "MX"), "ASA": ("Alaska", "AS"), "QXE": ("Alaska", "AS"), "NKS": ("Spirit", "NK"),
            "FFT": ("Frontier", "F9"), "SCX": ("Sun Country", "SY"), "AAY": ("Allegiant", "G4"), "RPA": ("Republic", None), "SKW": ("SkyWest", None), "ACA": ("Air Canada", "AC"), "JZA": ("Air Canada", "AC"),
            "BAW": ("British Airways", "BA"), "DLH": ("Lufthansa", "LH"), "AFR": ("Air France", "AF"), "KLM": ("KLM", "KL"), "FDX": ("FedEx", None), "UPS": ("UPS", None), "GTI": ("Atlas Air", None),
            "WIG": ("FedEx feeder", None), "CNS": ("PlaneSense", None), "EJA": ("NetJets", None), "LXJ": ("Flexjet", None), "VJA": ("Vista Jet", None), "KAP": ("Cape Air", "9K")}
FEEDERS = {"JIA", "PDT", "ENY", "ASH", "GJS", "EDV", "QXE", "RPA", "SKW", "JZA", "AWI", "CPZ", "UCA"}
BIG = {"UA": "UAL", "AA": "AAL", "DL": "DAL", "AS": "ASA", "AC": "ACA"}

with open(os.path.join(os.path.dirname(__file__), "airports.json"), encoding="utf-8") as f:
    AIRPORTS = json.load(f)


def find(code):
    a = AIRPORTS.get(str(code or "").strip().upper())
    return a and {"code": str(code).strip().upper(), "icao": a[0], "name": a[1], "city": a[2] or a[1], "lat": a[3], "lon": a[4], "high": a[5]}


def search(words, most=8):
    """Airports by code, city or name; the code itself first, then what begins with it."""
    q = str(words or "").strip().lower()
    if len(q) < 2:
        return []
    def rank(code, a):
        city, name = a[2].lower(), a[1].lower()
        return 0 if code.lower() == q else 1 if city == q else 2 if city.startswith(q) else 3 if name.startswith(q) else 4 if q in city or q in name else 9
    hits = sorted((rank(code, a), "International" not in a[1], len(a[1]), code) for code, a in AIRPORTS.items() if rank(code, a) < 9)
    return [{k: a[k] for k in ("code", "name", "city")} for a in (find(h[3]) for h in hits[:most])]


def nearest(lat, lon):
    return find(min(AIRPORTS, key=lambda c: miles(lat, lon, AIRPORTS[c][3], AIRPORTS[c][4])))


def number(callsign):
    """JIA5918 -> AA5918, as it is on the ticket."""
    m = re.fullmatch(r"([A-Z]{3})(\d+)", callsign or "")
    code = m and AIRLINES.get(m[1], (None, None))[1]
    return f"{code}{m[2]}" if code else callsign


def ticket(r):
    """The number people know a flight by. A regional airline flies for a big one, and others sell seats on it as well:
    the real one is the big airline of that house, and most often has the same digits as the call sign."""
    own, call = r.get("ident_iata") or r.get("ident") or "", r.get("ident_icao") or r.get("ident") or ""
    if (r.get("operator_icao") or r.get("operator") or call[:3]) not in FEEDERS:
        return own
    digits, sold = re.sub(r"\D", "", call), [c for c in r.get("codeshares_iata") or [] if c[:2] in BIG]
    best = min(sold, key=lambda c: (c[2:] != digits, list(BIG).index(c[:2])), default=None)
    return best or (number(call) if number(call) != call else own)


class NoKey(Exception):
    """FlightAware doesn't take the key."""


class Airport:
    def __init__(self, src):
        self.src, self.state = src, src.state
        self.near = nearest(src.cfg["lat"], src.cfg["lon"])        # where we ask for the planes over the house
        self.path = os.path.join(src.data, "aeroapi.json")
        self.key = src.read("aeroapi.json", {}).get("key")
        self.asks = "" if self.key else "key"
        self.craft = {}         # planes near the airport at the last look
        self.landing = []
        self.db = src.store.db
        self.db.execute("create table if not exists moves(airport text, kind text, at real, callsign text, reg text, type text)")
        self.table = src.read("timetable.json", {})

    @property
    def here(self):
        return find(self.src.settings.get("airport")) or self.near

    def times(self):
        """The timetable, if it is the one of this airport."""
        return self.table if self.table.get("airport") == self.here["code"] else {}

    # ---- the radar ----

    async def radar(self):
        """For an airport that isn't the one nearby: that one is in view anyway."""
        here = self.here
        if here["code"] != self.near["code"]:
            self.watch((await self.src.radar(f"v3/lat/{here['lat']}/lon/{here['lon']}/dist/35")).get("ac") or [])
        self.fill()
        return f"{here['code']}: {len(self.moves('in', LANDED))} landed and {len(self.moves('out', LANDED))} left in the last hours"

    def watch(self, found, now=None):
        here, now, landing, looked = self.here, now or time.time(), [], set()
        if self.craft.get("") != here["code"]:
            self.craft = {"": here["code"]}
        for a in found:
            callsign, alt = (a.get("flight") or "").strip(), a.get("alt_baro")
            if not re.fullmatch(r"[A-Z]{3}\d[A-Z0-9]*", callsign) or a.get("lat") is None or alt is None or (a.get("dbFlags") or 0) & 1:
                continue
            away, was = miles(here["lat"], here["lon"], a["lat"], a["lon"]), self.craft.get(a["hex"])
            it = {"at": now - (a.get("seen_pos") or 0), "callsign": callsign, "reg": a.get("r"), "type": a.get("t"), "away": away, "speed": a.get("gs") or 0,
                  "ground": alt == "ground", "above": 0 if alt == "ground" else alt - here["high"], "climb": a.get("baro_rate") or a.get("geom_rate") or 0}
            looked.add(a["hex"])
            if it["ground"]:
                if away > 4:
                    continue
                if was and not was["ground"] and now - was["at"] < 600:
                    self.moved("in", it)
            elif was and was["ground"]:
                if it["above"] > 150 and away < 12:
                    self.moved("out", it)
            elif not was and it["above"] < 4000 and it["climb"] > 500 and away < 8:
                self.moved("out", it)        # came into view on its way up
            if not it["ground"] and it["climb"] < 300 and it["above"] < 12000 and away < 40 and self.comes_here(it):
                # one that flies past or away from the runway still has to turn around and come back
                turned = abs((bearing(a["lat"], a["lon"], here["lat"], here["lon"]) - a["track"] + 180) % 360 - 180) if a.get("track") is not None and away < 20 else 0
                way = away + (10 if turned > 110 else 5 if turned > 60 else 0)
                landing.append({**it, "eta": now + 90 + way / max(120, it["speed"] * 1.15) * 3600})
            self.craft[a["hex"]] = it
        for hex, was in list(self.craft.items()):
            if hex and hex not in looked:
                # out of sight just above the ground: that was the runway
                if not was["ground"] and was["above"] < 1500 and was["climb"] < -200 and was["away"] < 5 and now - was["at"] > 60:
                    self.moved("in", was)
                    del self.craft[hex]
                elif now - was["at"] > 1800:
                    del self.craft[hex]
        self.landing = sorted(landing, key=lambda x: x["eta"])

    def comes_here(self, it):
        if self.planned("in", it):
            return True
        if self.times().get("in") or self.just("out", it):
            return False
        # nobody told us what is due: going down towards the airport is good enough
        return it["climb"] < -300 and it["above"] < 1000 + it["away"] * 450

    def just(self, kind, it):
        return any(m["callsign"] == it["callsign"] for m in self.moves(kind, 1800))

    def moved(self, kind, it):
        if any(m["callsign"] == it["callsign"] for m in self.moves(kind, 2 * 3600)):
            return
        self.db.execute("insert into moves values(?,?,?,?,?,?)", (self.here["code"], kind, it["at"], it["callsign"], it["reg"], it["type"]))
        self.db.execute("delete from moves where at < ?", (time.time() - 40 * 86400,))
        self.db.commit()

    def moves(self, kind, since):
        rows = self.db.execute("select at, callsign, reg, type from moves where airport=? and kind=? and at>? order by at", (self.here["code"], kind, time.time() - since))
        return [dict(zip(("at", "callsign", "reg", "type"), r)) for r in rows]

    # ---- the timetable ----

    async def connect(self, key):
        """Try a key (that is one of the questions), and keep it when it is good. Gives back what is wrong, or nothing."""
        key = str(key or "").strip()
        if not re.fullmatch(r"[\w-]{16,80}", key):
            return "That doesn't look like an AeroAPI key. It is a row of about 32 letters and digits."
        old, self.key = self.key, key
        try:
            await self.ask("out", PAGES)
        except NoKey:
            self.key = old
            return "FlightAware doesn't know this key. Copy it again from the AeroAPI portal."
        except aiohttp.ClientResponseError as e:
            self.key = old
            return f"FlightAware answered with an error ({e.status}). Try again in a minute."
        except (aiohttp.ClientError, TimeoutError):
            self.key = old
            return "FlightAware didn't answer. Try again in a minute."
        self.asks = ""
        fd = os.open(self.path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump({"key": key}, f)
        os.replace(self.path + ".tmp", self.path)
        return None

    def used(self):
        return self.table.get("used", 0) if self.table.get("month") == time.strftime("%Y-%m", time.gmtime()) else 0

    async def compare(self):
        """What FlightAware itself counted this month, with every key of the account. Of the two counts the higher one
        holds, so that neither a lost file of ours nor another use of the account can go past what is free."""
        now, month = time.time(), time.strftime("%Y-%m", time.gmtime())
        if self.table.get("month") == month and now - self.table.get("checked", 0) < CHECK:
            return
        async with self.src.http.get(f"{API}/account/usage", params={"start": f"{month}-01", "all_keys": "true"}, headers={"x-apikey": self.key}) as r:
            r.raise_for_status()
            cost = float((await r.json(content_type=None)).get("total_cost") or 0)
        self.table.update(used=max(self.used(), round(cost / PRICE)), month=month, checked=now, cost=cost)
        self.keep()

    def turn(self, now=None):
        """What to ask now: (side, pages) or nothing. In the morning the whole day, both ways. After that only the next few
        flights again, every hour, for delays, cancellations and gates. When the month's allowance gets short, arrivals wait
        a little longer: the radar sees them land anyway."""
        now = now or time.time()
        t, asked, whole = datetime.datetime.fromtimestamp(now), self.times().get("asked") or {}, self.times().get("whole") or {}
        for side in ("out", "in"):
            if side not in asked or (whole.get(side) != str(t.date()) and t.hour >= FROM):
                return side, PAGES
        minute = t.hour * 60 + t.minute
        if not FROM * 60 <= minute <= TO * 60:
            return None
        days = calendar.monthrange(t.year, t.month)[1] - t.day
        left = MOST - self.used() - days * sum((self.times().get("pages") or {}).values())      # the mornings to come are set aside
        if left <= 0:
            return None
        each = ((TO * 60 - minute) * 60 + days * (TO - FROM) * 3600) / left                      # seconds of daytime per question
        if now - asked["out"] >= max(EVERY, each) - 30:
            return "out", 1
        if each < EVERY and now - asked["in"] >= max(EVERY, 1 / (1 / max(1, each) - 1 / EVERY)) - 30:
            return "in", 1
        return None

    async def ask(self, side, pages=1):
        """What is still to come within a day, in or out, 15 flights a page. The answer goes into the timetable, for restarts too."""
        here, month = self.here, time.strftime("%Y-%m", time.gmtime())
        if self.table.get("month") != month:
            self.table.update(month=month, used=0)
        pages = min(pages, MOST - self.table["used"])
        if pages < 1:
            return
        self.table["used"] += 1
        what = "scheduled_arrivals" if side == "in" else "scheduled_departures"
        start = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=4)).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            async with self.src.http.get(f"{API}/airports/{here['icao']}/flights/{what}", params={"type": "Airline", "start": start, "max_pages": str(pages)}, headers={"x-apikey": self.key}) as r:
                if r.status in (401, 403):
                    raise NoKey()
                r.raise_for_status()
                d = await r.json(content_type=None)
                rows, had = d.get(what) or [], max(1, d.get("num_pages") or 1)
                self.table["used"] += had - 1       # every page counts as a question
        finally:
            self.keep()
        old = self.times()
        if not old:
            self.table.update(airport=here["code"], **{"in": [], "out": [], "asked": {}, "whole": {}, "pages": {}})
        new = [x for x in (self.flight(side, r) for r in rows) if x]
        ids, now = {x["id"] for x in new}, time.time()
        reach = max((x["due"] for x in new), default=0) if len(rows) >= 15 * had else now + 86400
        # What the answer should have told about but didn't has left, landed or been dropped. It stays a while, off the
        # board: its name is needed when the radar sees it.
        rest = [{**x, "gone": x.get("gone") or x["due"] < reach} for x in self.table.get(side, []) if x["id"] not in ids and x["due"] > now - 8 * 3600]
        self.table[side] = new + rest
        self.table["asked"][side] = now
        if pages > 1:
            self.table["whole"][side], self.table["pages"][side] = str(datetime.date.today()), had
        self.table["zone"] = next((r[k]["timezone"] for r in rows for k in (("destination",) if side == "in" else ("origin",)) if (r.get(k) or {}).get("timezone")), self.table.get("zone"))
        self.keep()

    def keep(self):
        path = os.path.join(self.src.data, "timetable.json")
        with open(path + ".tmp", "w") as f:
            json.dump(self.table, f)
        os.replace(path + ".tmp", path)

    @staticmethod
    def flight(side, r):
        other = r.get("origin" if side == "in" else "destination") or {}
        at = lambda *names: next((t.timestamp() for n in names if (t := parse(r.get(n)))), None)
        plan, due = (at("scheduled_in", "scheduled_on"), at("estimated_in", "estimated_on", "scheduled_in", "scheduled_on")) if side == "in" else (at("scheduled_out", "scheduled_off"), at("estimated_out", "scheduled_out", "estimated_off", "scheduled_off"))
        if not due:
            return None
        own = ticket(r)
        return {"id": r.get("fa_flight_id") or own, "calls": [x for x in {r.get("ident_icao"), r.get("ident"), r.get("atc_ident")} if x], "reg": r.get("registration"), "number": own, "city": (other.get("city") or other.get("code_iata") or "").split("/")[0].strip(), "code": other.get("code_iata"),
                "plan": plan or due, "due": due, "gate": r.get("gate_destination" if side == "in" else "gate_origin"), "cancelled": bool(r.get("cancelled")), "off": bool(r.get("actual_off"))}

    async def timetable(self):
        """Asked every minute; mostly it only looks whether it is time for a question."""
        if not self.key:
            return "no key yet"
        turn = self.turn()
        try:
            if turn:
                try:
                    await self.compare()
                except (aiohttp.ClientError, TimeoutError, ValueError):
                    pass        # then our own count has to do
                await self.ask(*turn)
        except NoKey:
            self.asks = "refused"
            raise
        self.asks = ""
        self.fill()
        return f"{self.used()} of {MOST} free questions used this month"

    def planned(self, side, it):
        """The flight in the timetable that this plane is."""
        def fits(x):
            return it["callsign"] in x["calls"] or (it.get("reg") and it["reg"] == x["reg"])
        hits = [x for x in self.times().get(side, []) if fits(x) and abs(x["due"] - it["at"]) < 4 * 3600]
        return min(hits, key=lambda x: abs(x["due"] - it["at"]), default=None)

    def about(self, callsign, reg, now=None):
        """What the timetable knows of a plane over the house: the number on its ticket, whose it is, from where and to where."""
        for side in ("in", "out"):
            x = self.planned(side, {"callsign": callsign or "-", "reg": reg, "at": now or time.time()})
            if x:
                there, icao = find(x.get("code")), BIG.get(x["number"][:2])
                ends = {} if not there else {"from": there, "to": self.here} if side == "in" else {"from": self.here, "to": there}
                return {"number": x["number"], **({"icao": icao, "airline": AIRLINES[icao][0]} if icao else {}), **ends}
        return {}

    # ---- the board ----

    def clock(self, at, now):
        try:
            zone = zoneinfo.ZoneInfo(self.times().get("zone") or "")
        except (ValueError, zoneinfo.ZoneInfoNotFoundError, OSError):
            zone = None
        return when(datetime.datetime.fromtimestamp(at).astimezone(zone), datetime.datetime.fromtimestamp(now).astimezone(zone))

    def row(self, side, it, status, at, now, **more):
        """it: from the radar, or the timetable. What the radar saw gets its name from the timetable, or from its call sign."""
        x = it if "calls" in it else self.planned(side, it)
        title = x["city"] if x else self.city(side, it) or AIRLINES.get(it["callsign"][:3], (it["callsign"],))[0]
        return {"title": title, "flight": x["number"] if x else number(it["callsign"]), "status": status, "when": self.clock(at, now), "at": at, "gate": f"GATE {x['gate']}" if x and x.get("gate") else None, **more}

    def city(self, side, it):
        """From the free lists of routes; only when one of its legs begins or ends here, for they are often out of date."""
        known, r = self.src.store.route(it["callsign"])
        code, k = self.here["code"], 1 if side == "in" else 0
        return next((leg[1 - k]["city"] for leg in (r or {}).get("legs") or [] if leg[k]["code"] == code), None)

    def named(self, side, it):
        """Business jets land here too, but a bare call sign tells nobody anything."""
        return self.planned(side, it) or it["callsign"][:3] in AIRLINES or self.city(side, it)

    def fill(self, now=None):
        now = now or time.time()
        seen = {side: [m for m in self.moves(side, LANDED + 3600) if self.named(side, m)] for side in ("in", "out")}
        done = lambda side, x: any(self.planned(side, m) is x for m in seen[side])
        old = {side: now - (self.times().get("asked") or {}).get(side, 0) > OLD for side in ("in", "out")}
        late = lambda x, side: "CANCELLED" if x["cancelled"] else "DELAYED" if x["due"] - x["plan"] >= 15 * 60 else "IN FLIGHT" if side == "in" and x["off"] else ("EXPECTED" if side == "in" else "SCHEDULED") if old[side] else "ON TIME"
        arriving = [it for it in self.landing if self.named("in", it)]
        # close by they fly around to the right end of the runway, and nobody can say how many minutes that takes
        soon = lambda it: "SOON" if it["away"] < 15 else f"{max(1, round((it['eta'] - now) / 60))} MIN"
        came = [self.row("in", m, "LANDED", m["at"], now) for m in seen["in"] if m["at"] > now - LANDED]
        landing = [self.row("in", it, "LANDING", it["eta"], now, soon=soon(it)) for it in arriving]
        flying = [self.planned("in", it) for it in arriving]
        nxt = [self.row("in", x, late(x, "in"), x["due"], now) for x in sorted(self.times().get("in", []), key=lambda x: x["due"]) if x["due"] > now - 1200 and not x.get("gone") and x not in flying and not done("in", x)]
        n = max(2, 5 - len(landing[:2]) - len(nxt[:2]))
        came = came[-n:]
        self.state.airport["in"] = came + landing[:2] + nxt[:5 - len(came) - len(landing[:2])]
        left = [self.row("out", m, "DEPARTED", m["at"], now) for m in seen["out"] if m["at"] > now - LANDED]
        taxi = {id(self.planned("out", it)) for k, it in self.craft.items() if k and it["ground"] and it["speed"] > 4 and now - it["at"] < 120}
        nxt = [self.row("out", x, "TAXIING" if id(x) in taxi else "LEAVING" if x["due"] < now and not x["cancelled"] else late(x, "out"), x["due"], now)
               for x in sorted(self.times().get("out", []), key=lambda x: x["due"]) if x["due"] > now - LEFT and not x["off"] and not x.get("gone") and not done("out", x)]
        n = 5 - min(4, len(nxt)) if nxt else 5
        left = [r for r in left if not nxt or r["at"] > now - LEFT][-n:]
        self.state.airport["out"] = left + nxt[:5 - len(left)]
