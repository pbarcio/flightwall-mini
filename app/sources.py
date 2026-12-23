"""Where the wall gets its news. Each source runs on its own clock and leaves its last answer in
`State`; if one is down, the others go on and the page says which one it is."""
import asyncio
import datetime
import json
import os
import re
import sqlite3
import time

import aiohttp

from . import planes
from .airport import Airport
from .cards import cards
from .geo import bearing, flown, miles, on_the_way
from .logos import AIRLINES
from .stories import Stories
from .times import is_off, parse

ADSB = "https://opendata.adsb.fi/api"   # one request a second, personal use, wants to be named (the page does). adsb.lol allows only 500 a day
ROUTES = "https://api.adsbdb.com/v0"
LEGS = "https://vrs-standing-data.adsb.lol/routes"


class State:
    def __init__(self):
        self.planes = []        # overhead, nearest first
        self.on = {}            # what is playing: app -> list
        self.rows = {}          # arrivals at home: app -> list
        self.people = []        # followed flights
        self.airport = {}       # its board: "in" and "out"
        self.weather = {}
        self.tv = False         # the living room TV is playing
        self.health = {}        # source -> {ok, at, note}
        self.alerts = []        # news: (scene, data, seconds, at), newest last
        self.titles = {}        # ("tv", tvdb id) / ("movie", tmdb id) / ("name", title) -> logo key

    def alert(self, scene, data, seconds=10):
        """News, to be shown right away. The door comes first; of planes and new arrivals one at a time is enough."""
        if scene in ("new_plane", "arrived") and any(a[0] == scene for a in self.alerts):
            return
        self.alerts.insert(0 if scene == "doorbell" else len(self.alerts), (scene, data, seconds, time.time()))

    @property
    def sessions(self):
        return [s for app in ("plex", "stories") for s in self.on.get(app, [])]

    @property
    def cards(self):
        """Arrivals at home."""
        return cards([r for app in self.rows.values() for r in app])


class Store:
    """Routes we already looked up, and a log of every plane that came over."""

    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
            create table if not exists routes(callsign text primary key, at real, body text);
            create table if not exists seen(hex text, day text, first real, last real, callsign text, reg text, type text, miles real, primary key(hex, day));
            create index if not exists seen_type on seen(type);""")

    def route(self, callsign):
        """(known, route or None)"""
        row = self.db.execute("select at, body from routes where callsign=?", (callsign,)).fetchone()
        if not row or time.time() - row[0] > (3 * 86400 if row[1] else 21600):
            return False, None
        return True, json.loads(row[1]) if row[1] else None

    def keep_route(self, callsign, route):
        self.db.execute("replace into routes values(?,?,?)", (callsign, time.time(), json.dumps(route) if route else None))
        self.db.commit()

    def saw(self, p):
        """Log it. True when this type of plane never came over before (once the log is a month old)."""
        now, day = time.time(), datetime.date.today().isoformat()
        first = self.db.execute("select min(first) from seen").fetchone()[0]
        new_type = bool(p["type"]) and not self.db.execute("select 1 from seen where type=? limit 1", (p["type"],)).fetchone()
        self.db.execute("""insert into seen values(?,?,?,?,?,?,?,?) on conflict(hex, day) do update set last=excluded.last,
                           callsign=coalesce(excluded.callsign, callsign), miles=min(miles, excluded.miles)""",
                        (p["hex"], day, now, now, p.get("callsign"), p.get("reg"), p["type"], p["miles"]))
        self.db.commit()
        return new_type and first is not None and now - first > 30 * 86400

    def counts(self):
        day = datetime.date.today().isoformat()
        return {"today": self.db.execute("select count(*) from seen where day=?", (day,)).fetchone()[0],
                "ever": self.db.execute("select count(distinct hex) from seen").fetchone()[0],
                "types": self.db.execute("select count(distinct type) from seen where type is not null").fetchone()[0]}


def airport(a):
    return {"code": a.get("iata_code") or a.get("icao_code"), "city": a.get("municipality") or a.get("name"), "lat": a["latitude"], "lon": a["longitude"]}


class Sources:
    def __init__(self, cfg, settings, state, store, logos, data):
        self.cfg, self.settings, self.state, self.store, self.logos, self.data = cfg, settings, state, store, logos, data
        self.playing = None      # session keys at the last look; None = first look, nothing is news yet
        self.rang = None
        self.told = {}           # what we already made an alert for
        self.over = None         # planes over the house at the last look
        self.here = {}           # app -> what had arrived at the last look
        self.library = []
        self.radar_line, self.radar_last = asyncio.Lock(), 0
        self.stories = Stories(self)
        self.airport = Airport(self)
        state.weather = self.read("weather.json", {})

    def read(self, name, empty):
        try:
            with open(os.path.join(self.data, name)) as f:
                return json.load(f)
        except (OSError, ValueError):
            return empty

    async def start(self):
        self.http = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15), headers={"User-Agent": "led-wall/1.0"})
        self.jobs = [("planes", self.sky, 12), ("plex", self.plex, 5), ("titles", self.title_logos, 3600), ("board", self.arrivals, 60),
                ("home", self.house, 3), ("weather", self.sky_report, 300), ("people", self.people, 45), ("stories", self.stories.playing, 8), ("books", self.stories.arrivals, 60),
                     ("radar", self.airport.radar, 15), ("timetable", self.airport.timetable, 60)]
        return [asyncio.create_task(self.keep_doing(*j)) for j in self.jobs]

    async def again(self, *names):
        """Don't wait for their turn."""
        for name, job, _ in self.jobs:
            if name in names:
                await self.do(name, job)

    def off(self, name):
        """The app this job asks isn't in config.json."""
        need = {"plex": ("tautulli",), "titles": ("sonarr", "radarr"), "board": ("sonarr", "radarr"), "home": ("ha",), "weather": ("ha",)}.get(name)
        return bool(need) and not any(self.cfg.get(k) for k in need)

    async def do(self, name, job):
        """Whether it went well."""
        if self.off(name):
            self.state.health[name] = {"ok": True, "off": True, "note": "not in config.json", "at": time.time()}
            return True
        try:
            self.state.health[name] = {"ok": True, "note": await job() or "", "at": time.time()}
            return True
        except Exception as e:
            # the kind of error only: messages can hold addresses with keys in them
            self.state.health[name] = {"ok": False, "at": time.time(), "note": f"HTTP {e.status}" if isinstance(e, aiohttp.ClientResponseError) else type(e).__name__}
            return False

    async def keep_doing(self, name, job, every):
        failed = 0
        while True:
            if is_off(self.settings):
                self.rest()
                failed = 0
                await asyncio.sleep(2)
                continue
            if await self.do(name, job):
                failed = 0
            else:
                failed += 1
                if failed > 2:
                    self.state.on.pop(name, None)
                    if name == "planes":
                        self.state.planes = []      # old positions are worse than none
            await asyncio.sleep(self.pause(every, failed))

    def rest(self):
        """The wall is off: nobody is asked anything. Afterwards it is like after a start: what is old by then is gone, and
        what is there already isn't news."""
        self.state.planes = []
        self.state.on.clear()
        self.over = self.playing = self.rang = self.stories.before = None
        self.airport.craft = {}

    @staticmethod
    def pause(every, failed):
        """Try again soon after a hiccup. After a few failures in a row, ask less and less often: up to every 10 minutes."""
        return (min(every, 20) if failed else every) if failed < 3 else max(every, min(600, every * 2 ** min(failed - 2, 9)))

    async def get(self, url, **kw):
        async with self.http.get(url, **kw) as r:
            r.raise_for_status()
            return await r.json(content_type=None)

    async def radar(self, path):
        """The public radar answers one question a second: ours queue up."""
        async with self.radar_line:
            await asyncio.sleep(max(0, self.radar_last + 1.3 - time.monotonic()))
            try:
                return await self.get(f"{ADSB}/{path}")
            finally:
                self.radar_last = time.monotonic()

    async def logo(self, key, url, **kw):
        """Fetch a logo once. Gives back its key when there is one."""
        known = self.logos.has(key)
        if known is None:
            async with self.http.get(url, **kw) as r:
                if r.status == 200:
                    self.logos.keep(key, await r.read())
                elif r.status in (403, 404):
                    self.logos.keep(key, None)
                else:
                    return None
            known = self.logos.has(key)
        return key if known else None

    async def airline(self, icao):
        return await self.logo(f"airline:{icao}", AIRLINES.format(icao)) if re.fullmatch(r"[A-Z]{3}", icao or "") else None

    # ---- planes ----

    async def route(self, callsign):
        known, route = self.store.route(callsign)
        if known:
            return route
        async with self.http.get(f"{ROUTES}/callsign/{callsign}") as r:
            f = None
            if r.status != 404:
                r.raise_for_status()
                f = (await r.json(content_type=None))["response"]["flightroute"]
        icao, legs = (f or {}).get("callsign_icao") or callsign, []
        if re.fullmatch(r"[A-Z]{3}\d[A-Z0-9]*", icao):
            async with self.http.get(f"{LEGS}/{icao[:2]}/{icao}.json") as r:
                if r.status == 200:
                    stops = [{"code": a.get("iata") or a.get("icao"), "city": a.get("location") or a.get("name"), "lat": a["lat"], "lon": a["lon"]} for a in (await r.json(content_type=None)).get("_airports") or []]
                    legs = [[a, b] for a, b in zip(stops, stops[1:])]
        if f:
            own = [airport(f["origin"]), airport(f["destination"])]
            if [x["code"] for x in own] not in [[a["code"], b["code"]] for a, b in legs]:
                legs.append(own)
        if not legs:
            self.store.keep_route(callsign, None)
            return None
        al = (f or {}).get("airline") or {}
        route = {"number": (f or {}).get("callsign_iata"), "callsign": icao, "airline": al.get("name"), "icao": al.get("icao") or icao[:3], "from": legs[0][0], "to": legs[0][1], "legs": legs}
        self.store.keep_route(callsign, route)
        return route

    @staticmethod
    def leg(route, lat, lon, alt=None):
        """The part of the route this plane can be on, or None: route lists are often out of date.
        A low airliner is landing or taking off, so one end of its leg has to be close by."""
        for a, b in route.get("legs") or [[route["from"], route["to"]]]:
            if not on_the_way(a, b, lat, lon):
                continue
            if alt is not None and alt < 9000 and min(miles(x["lat"], x["lon"], lat, lon) for x in (a, b)) > 45:
                continue
            return {**route, "from": a, "to": b}
        return None

    async def sky(self):
        # We ask for everything around the airport and pick what is over the house here,
        # so the public service never hears where the house is.
        ap, home = self.airport.near, (self.cfg["lat"], self.cfg["lon"])
        reach = self.settings["radius"]
        around = min(100, int(miles(ap["lat"], ap["lon"], *home) + reach) // 5 * 5 + 10)
        if self.airport.here["code"] == ap["code"]:
            around = max(around, 35)
        found = (await self.radar(f"v3/lat/{ap['lat']}/lon/{ap['lon']}/dist/{around}")).get("ac") or []
        if self.airport.here["code"] == ap["code"]:
            self.airport.watch(found)
        out = []
        for a in found:
            alt = a.get("alt_baro")
            if alt == "ground" or alt is None or a.get("lat") is None or a.get("seen_pos", 0) > 40 or a.get("t") in ("TWR", "GND"):
                continue
            away = miles(*home, a["lat"], a["lon"])
            if away > reach:
                continue
            callsign = (a.get("flight") or "").strip() or None
            p = {"hex": a["hex"], "callsign": callsign, "reg": a.get("r"), "type": a.get("t"), "type_name": planes.name(a.get("t"), a.get("desc")),
                 "alt": round(max(0, alt) / 100) * 100, "speed": round((a.get("gs") or 0) * 1.15078), "climb": a.get("baro_rate") or a.get("geom_rate") or 0, "track": a.get("track") or a.get("true_heading"),
                 "miles": away, "bearing": bearing(*home, a["lat"], a["lon"]), "squawk": a.get("squawk"), "military": bool((a.get("dbFlags") or 0) & 1), "owner": a.get("ownOp")}
            if callsign and re.fullmatch(r"[A-Z]{3}\d[A-Z0-9]*", callsign) and not p["military"]:
                p["logo"] = await self.airline(callsign[:3])
                r = await self.route(callsign)
                if r:
                    p.update(airline=r["airline"], number=r["number"])
                    r = self.leg(r, a["lat"], a["lon"], alt)
                    if r:
                        p.update({"from": r["from"], "to": r["to"]})
                # the timetable of the airport knows better: regional airlines fly under the number of a big one
                x = self.airport.about(callsign, p["reg"])
                if x.get("icao"):
                    p["logo"] = await self.airline(x["icao"]) or p["logo"]
                p.update(x)
            new_type = self.store.saw(p)
            p["told"] = self.notice(p, new_type)
            out.append(p)
        self.state.planes = sorted(out, key=lambda p: p["miles"])
        self.newcomers()
        n = self.store.counts()
        return f"{len(out)} within {reach} miles now, {n['today']} today"

    def newcomers(self):
        """A plane that wasn't there a moment ago is news, unless we just said something else about it."""
        fresh = [p for p in self.state.planes if self.once(("plane", p["hex"]), 1) and self.over is not None and not p["told"]]
        self.over = True
        if fresh and self.settings["show"]["new_plane"]:
            self.state.alert("new_plane", fresh[0], max(8, min(20, self.settings["stay"])))

    def once(self, key, hours):
        now = time.time()
        self.told = {k: v for k, v in self.told.items() if v > now}
        if key in self.told:
            return False
        self.told[key] = now + hours * 3600
        return True

    def notice(self, p, new_type):
        """Whether we had something to say about this plane."""
        on = self.settings["show"]
        for f in self.state.people:
            same = p["callsign"] and p["callsign"] == f.get("callsign") or f.get("reg") and p["reg"] == f["reg"]
            if same and f.get("status") not in ("landed", "cancelled"):
                if on["friend_overhead"] and self.once(("friend", p["hex"]), 3):
                    self.state.alert("friend_overhead", {**p, "who": f["who"], "number": f.get("number") or p.get("number"), "from": f["from"], "to": f["to"], "logo": f.get("logo") or p.get("logo")}, 16)
                    return True
                return False
        why = None
        if p["squawk"] in ("7500", "7600", "7700"):
            why = {"7500": "Hijack code 7500", "7600": "Lost radio 7600", "7700": "Emergency 7700"}[p["squawk"]]
        elif p["military"]:
            why = "Military overhead"
        elif p["type"] in planes.SPECIAL:
            why = "Rare plane overhead"
        elif new_type:
            why = "First one ever here"
        if why and on["rare"] and self.once(("rare", p["hex"], why), 6):
            self.state.alert("rare", {**p, "why": why}, 12)
            return True
        return False

    # ---- people's flights ----

    async def people(self):
        """Flights added on the page (flights.json) and those from Flighty (flighty.json)."""
        out, today = [], datetime.date.today()
        for f in self.read("flights.json", []) + self.flighty():
            try:
                day = datetime.date.fromisoformat(f["date"])
            except (KeyError, ValueError):
                continue
            if not -1 <= (day - today).days <= 14 or f.get("status") == "archived":
                continue
            item = await self.follow(f, day, today)
            if item:
                out.append(item)
        self.state.people = sorted(out, key=lambda x: (x.get("departs") or x["sort"]))
        self.time_to_go()
        return f"{len(out)} followed"

    def flighty(self):
        d = self.read("flighty.json", {})
        return d.get("flights") or [] if isinstance(d, dict) else []

    def time_to_go(self):
        """Ten minutes before we have to leave for the airport, and when we do."""
        for p in self.state.people:
            left = p.get("pickup") and (p["leave_at"] - time.time()) / 60
            if p.get("pickup") and self.settings["show"]["pickup"] and -30 < left < 10 and self.once(("leave", p["who"], p["number"], left < 0), 12):
                self.state.alert("pickup", p, 14)

    async def follow(self, f, day, today):
        number = re.sub(r"\s", "", f["flight"].upper())
        r = await self.route(number)
        item = {**{k: f.get(k) for k in ("departs", "lands", "gate", "to_gate", "belt", "late", "reg")}, "who": f["who"], "number": number, "status": f.get("status"), "sort": time.mktime(day.timetuple())}
        if r:
            item.update({"callsign": r["callsign"], "from": r["from"], "to": r["to"], "logo": await self.airline(r["icao"])})
        for end in ("from", "to"):
            if f.get(end):
                item[end] = f[end]
        if not item.get("from") or not item.get("to"):
            return None
        item["day"] = "TODAY" if day == today else "TOMORROW" if (day - today).days == 1 else day.strftime("%a %b %-d").upper()
        now = time.time()
        starts = item.get("departs") or item["sort"]
        if item["status"] in ("landed", "cancelled"):
            return item if now - (item.get("lands") or starts) < 3 * 3600 else None
        if day <= today and (not item.get("departs") or now > item["departs"] - 1800):
            await self.locate(item, now)
        if item.get("lands") and now > item["lands"] + 1500 and item.get("part") is None:
            item["status"] = "landed"
            if now - item["lands"] > 3 * 3600:
                return None
        elif day < today and item.get("part") is None and not item.get("lands"):
            return None
        ap = self.airport.here
        if item.get("lands") and item["to"]["code"] == ap["code"]:
            item["leave_at"] = item["lands"] + (self.settings["curb"] - self.settings["drive"]) * 60
            item["pickup"] = f.get("pickup", True) and now > item["lands"] - 5400
        return item

    async def locate(self, item, now):
        """Find the plane itself, so this works without any airline data."""
        where = f"registration/{item['reg']}" if item.get("reg") else f"callsign/{item['callsign']}" if item.get("callsign") else None
        if not where:
            return
        for a in (await self.radar(f"v2/{where}")).get("ac") or []:
            if a.get("lat") is None or a.get("alt_baro") == "ground" or not on_the_way(item["from"], item["to"], a["lat"], a["lon"]):
                continue
            left, speed = miles(a["lat"], a["lon"], item["to"]["lat"], item["to"]["lon"]), (a.get("gs") or 0) * 1.15078
            item.update(part=flown(item["from"], item["to"], a["lat"], a["lon"]), alt=round((a.get("alt_baro") or 0) / 100) * 100, speed=round(speed), reg=a.get("r"), type_name=planes.name(a.get("t")))
            if speed > 80:
                item["lands"] = now + (left * 1.04 / max(speed, 250) * 3600) + 420
            return

    # ---- Plex ----

    async def plex(self):
        t = self.cfg["tautulli"]
        d = (await self.get(t["url"] + "/api/v2", params={"apikey": t["key"], "cmd": "get_activity"}))["response"]["data"]
        out, names = [], self.settings["names"]
        for s in d.get("sessions") or []:
            show = s.get("media_type") == "episode"
            if s.get("media_type") not in ("episode", "movie"):
                continue
            num = lambda k: int(s[k]) if str(s.get(k) or "").isdigit() else None
            total, at = num("duration") or 0, num("view_offset") or 0
            title = s.get("grandparent_title") if show else s.get("title")
            out.append({"key": str(s.get("session_key")), "item": s.get("rating_key"), "who": names.get(s.get("user")) or s.get("friendly_name") or "Someone", "title": title or "",
                        "name": s.get("title") if show else None, "season": num("parent_media_index") if show else None, "episode": num("media_index") if show else None,
                        "year": None if show else num("year"), "player": s.get("player"), "paused": s.get("state") == "paused", "left": max(0, total - at) / 1000 if total else None,
                        "part": at / total if total else 0, "logo": self.title_logo(s, show, title)})
        keys = {(s["key"], s["item"]) for s in out}
        if self.playing is not None and self.settings["show"]["started"]:
            for s in out:
                if (s["key"], s["item"]) not in self.playing and not s["paused"]:
                    self.state.alert("started", s, 9)
        self.playing = keys
        self.state.on["plex"] = out
        return f"{len(out)} playing" if out else "nothing playing"

    def title_logo(self, s, show, title):
        ids = s.get("grandparent_guids" if show else "guids") or []
        for g in ids if isinstance(ids, list) else []:
            kind, _, num = str(g).partition("://")
            key = self.state.titles.get(("tv" if show else "movie", num) if kind == ("tvdb" if show else "tmdb") else None)
            if key:
                return key
        return self.state.titles.get(("tvname" if show else "moviename", plain(title)))

    async def title_logos(self):
        """Which shows and movies have a title logo; the pictures come when they are needed."""
        titles, library = {}, []
        for app, what, idname in (("sonarr", "tv", "tvdbId"), ("radarr", "movie", "tmdbId")):
            c = self.cfg.get(app)
            if not c:
                continue
            lib = await self.get(f"{c['url']}/api/v3/{'series' if what == 'tv' else 'movie'}", headers={"X-Api-Key": c["key"]})
            for x in lib:
                if any(i["coverType"] == "clearlogo" for i in x.get("images", [])):
                    key = f"{what}:{x['id']}"
                    titles[(what, str(x.get(idname)))] = titles[(what + "name", plain(x["title"]))] = key
                    library.append({"title": x["title"], "logo": key})
        self.state.titles, self.library = titles, library
        return f"{len(library)} title logos"

    async def need_title(self, key):
        what, num = key.split(":")
        c = self.cfg["sonarr" if what == "tv" else "radarr"]
        return await self.logo(key, f"{c['url']}/api/v3/mediacover/{num}/clearlogo.png", headers={"X-Api-Key": c["key"]})

    # ---- arrivals ----

    async def arrivals(self):
        now = datetime.datetime.now().astimezone()
        rows, logos = [], set(self.state.titles.values())
        for app in ("sonarr", "radarr"):
            c, tv = self.cfg.get(app), app == "sonarr"
            if not c:
                continue
            ask = lambda path, **q: self.get(f"{c['url']}/api/v3/{path}", params=q, headers={"X-Api-Key": c["key"]})
            more = {"includeSeries": "true", "includeEpisode": "true"} if tv else {"includeMovie": "true"}

            def row(r, at, status, rank, **kw):
                ep, x = r.get("episode") or r, (r.get("series") if tv else r.get("movie")) or r
                logo = f"{'tv' if tv else 'movie'}:{x.get('id')}"
                kind = {"season": ep.get("seasonNumber", 0), "episode": ep.get("episodeNumber", 0), "name": ep.get("title")} if tv else {"what": " · ".join(s for s in ("Movie", str(x.get("year") or "")) if s)}
                return {"title": x.get("title") or r.get("title") or "", **kind, "logo": logo if logo in logos else None, "status": status, "rank": rank, "at": at.timestamp(),
                        "id": r.get("episodeId") or r.get("movieId") or r.get("id"), "app": app, **kw}

            coming = set()
            for r in (await ask("queue", pageSize="30", **more)).get("records", []):
                size, left = r.get("size") or 0, r.get("sizeleft") or 0
                pct, step = round(100 * (1 - left / size)) if size else 0, r.get("trackedDownloadState") or ""
                eta = parse(r.get("estimatedCompletionTime")) or now
                bad = r.get("trackedDownloadStatus") in ("warning", "error") or r.get("status") in ("warning", "failed")
                status = "HOLDING" if bad else "LANDING" if step.startswith("import") or pct >= 100 else "IN FLIGHT" if pct else "BOARDING"
                rows.append(row(r, eta, status, 0, pct=pct))
                coming.add(rows[-1]["id"])
            hist = await ask("history", pageSize="12", sortKey="date", sortDirection="descending", eventType="3", **more)
            for r in hist.get("records", []):
                at = parse(r.get("date"))
                if at and (now - at).total_seconds() < 36 * 3600:
                    rows.append(row(r, at.astimezone(now.tzinfo), "ARRIVED", 1))
                    coming.add(rows[-1]["id"])
            day = now.date()
            cal = await ask("calendar", start=str(day - datetime.timedelta(days=1)), end=str(day + datetime.timedelta(days=5 if tv else 21)), **({"includeSeries": "true"} if tv else {}))
            for r in cal:
                # a movie comes out on a day, not at an hour: midnight here
                day_out = "" if tv else str(r.get("digitalRelease") or r.get("physicalRelease") or "")[:10]
                at = parse(r.get("airDateUtc")) if tv else day_out and parse(day_out).astimezone()
                if not at or r["id"] in coming or r.get("hasFile") or not r.get("monitored", True):
                    continue
                at, gone = at.astimezone(now.tzinfo), (now - at).total_seconds()
                if gone < 86400 * 2 and (at - now).days <= (5 if tv else 21):
                    rows.append(row(r, at, "DELAYED" if gone > (4 if tv else 30) * 3600 else "ON TIME", 2))
        one = {}
        for r in sorted(rows, key=lambda r: (r["rank"], -r["at"] if r["rank"] == 1 else r["at"])):
            one.setdefault((r["app"], r["title"], r.get("season"), r.get("episode"), r["status"]), r)
        rows = self.state.rows["plex"] = list(one.values())
        self.arrived("plex")
        moving, came, nxt = ([r for r in rows if r["rank"] == k] for k in (0, 1, 2))
        return f"{len(moving)} on the way, {len(came)} just in, {len(nxt)} coming up"

    def arrived(self, source):
        """Something new in the house is news. Ten books at once are news only once."""
        rows, before = self.state.rows[source], self.here.get(source)
        self.here[source] = {(r["app"], r["id"]) for r in rows if r["rank"] == 1} | (before or set())
        new = {(r["app"], r["id"]) for r in rows if r["rank"] == 1 and time.time() - r["at"] < 2 * 3600} - (before or set())
        if before is None or not new or not self.settings["show"]["arrived"]:
            return
        card = next((c for c in self.state.cards if c["rank"] == 1 and any((c["app"], i) in new for i in c["ids"])), None)
        if card and self.once("arrived", 0.1):
            self.state.alert("arrived", card, max(8, min(20, self.settings["stay"])))

    # ---- the house ----

    async def ha(self, entity):
        h = self.cfg["ha"]
        return await self.get(f"{h['url']}/api/states/{entity}", headers={"Authorization": "Bearer " + h["token"]})

    async def house(self):
        bell, screen = self.cfg["ha"].get("bell"), self.cfg["ha"].get("tv")
        ringing = bool(bell) and (await self.ha(bell))["state"] == "on"
        if ringing and self.rang is False and self.settings["show"]["doorbell"]:
            self.state.alert("doorbell", {}, 12)
        self.rang = ringing
        self.state.tv = bool(screen) and (await self.ha(screen))["state"] == "playing"
        return "TV is playing" if self.state.tv else "TV is quiet"

    async def sky_report(self):
        if not self.cfg["ha"].get("weather"):
            return "no weather in config.json"
        w = await self.ha(self.cfg["ha"]["weather"])
        temp = w["attributes"].get("temperature")
        if temp is None:
            raise ValueError("no temperature")      # Home Assistant is starting: keep what we had and ask again soon
        self.state.weather = {"temp": temp, "sky": w["state"], "at": time.time()}
        with open(os.path.join(self.data, "weather.json"), "w") as f:
            json.dump(self.state.weather, f)
        return f"{temp} degrees, {w['state']}"


def plain(title):
    return re.sub(r"[^a-z0-9]", "", re.sub(r"\(\d{4}\)", "", (title or "").lower()))
