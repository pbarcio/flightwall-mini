"""python -m unittest tests.test_wall   (inside the image, no network needed)"""
import asyncio, datetime, json, os, sqlite3, subprocess, sys, tempfile, time, unittest, zoneinfo
import aiohttp
from PIL import Image
from app import samples, scenes, server
from app.cards import cards
from app.draw import H, W, Canvas, font, logo, rgb565
from app import airport
from app.geo import bearing, flown, miles, on_the_way
from app.logos import Logos
from app.stories import Stories
from app.times import seconds, when
from app.sources import Sources, State, Store
from app.turns import NEWS, TURNS, Line, Screen, order

BOS = {"code": "BOS", "city": "Boston", "lat": 42.3643, "lon": -71.0052}
JFK = {"code": "JFK", "city": "New York", "lat": 40.6398, "lon": -73.7789}
LHR = {"code": "LHR", "city": "London", "lat": 51.4706, "lon": -0.4619}


def source(folder, **settings):
    s = {"show": {k: True for k in scenes.ALL}, "stay": 15, "radius": 8, "names": {}, "drive": 15, "curb": 15, **settings}
    return Sources({"stories": {"url": "http://stories:5057"}, "lat": 42.37, "lon": -70.97, "airport": BOS}, s, State(), Store(os.path.join(folder, "w.db")), Logos(os.path.join(folder, "logos")), folder)


class Drawing(unittest.TestCase):
    def test_every_sample_draws_at_every_moment(self):
        with tempfile.TemporaryDirectory() as d:
            for name in samples.NAMES:
                for scene, data in samples.make(name):
                    for t in [i / 12 for i in range(40)] + [7, 12.9]:
                        c = Canvas(); scenes.draw(scene, c, t, data, Logos(d))
                        self.assertEqual(c.img.size, (W, H))
                    self.assertTrue(c.img.getbbox(), name)

    def test_odd_data(self):
        with tempfile.TemporaryDirectory() as d:
            L = Logos(d)
            for scene, data in (("overhead", {"miles": 0.2, "bearing": 0}), ("overhead", {"type_name": "A very long aircraft name that never ends at all", "callsign": "X", "alt": 100}),
                                ("playing", {"who": "Zoë", "title": "Amélie → 千と千尋の神隠し", "left": None}), ("started", {"who": "A" * 60, "title": "W" * 80}), ("board", {"title": "", "status": "ARRIVED", "at": 0}), ("board", {"title": "W" * 60, "book": True, "status": "IN FLIGHT", "pct": 5, "at": 9e9, "line": "L" * 60, "author": "A" * 60}), ("home", {}), ("airport", {"side": "in", "rows": []}), ("airport", {"side": "out", "code": "BOS", "rows": [{"title": "", "when": "", "status": "?"}]}),
                                ("playing", {"book": True, "who": "Zoë", "title": "Supercalifragilisticexpialidocious and then some more words to fill it: a novel", "author": "A" * 60, "left": None, "logo": "book:none"}),
                                ("playing", {"book": True, "who": "", "title": "", "paused": True, "left": 9}), ("started", {"book": True, "who": "A" * 40, "title": "One " * 40}),
                                ("tracked", {"who": "Ann", "from": JFK, "to": LHR}), ("tracked", {"who": "Ann", "from": JFK, "to": LHR, "status": "cancelled"})):
                c = Canvas(); scenes.draw(scene, c, 3, data, L)

    def test_the_arrow_shows_the_way_it_flies(self):
        for track, word, tip in ((0, "N", (6, 53)), (34, "NE", (10, 53)), (90, "E", (10, 57)), (135, "SE", (10, 61)), (180, "S", (6, 61)), (225, "SW", (2, 61)), (270, "W", (2, 57)), (315, "NW", (2, 53)), (350, "N", (6, 53)), (359.9, "N", (6, 53))):
            c, said = Canvas(), []; real = c.text; c.text = lambda x, y, text, *a, **k: said.append(text) or real(x, y, text, *a, **k)
            scenes._flies(c, 61, {"track": track, "alt": 38000}); self.assertEqual(said, ["Flying " + word, "38,000 ft"])
            ink = [(x, y) for x in range(12) for y in range(50, 64) if c.img.getpixel((x, y)) == scenes.AMBER]
            self.assertIn(tip, ink); back = (12 - tip[0], 114 - tip[1]); near = lambda p: sum(abs(x - p[0]) < 3 and abs(y - p[1]) < 3 for x, y in ink); self.assertGreater(near(tip), near(back), track)

    def test_the_last_line_never_runs_together(self):
        for x, right in ((2, W - 1), (5, W - 5)):
            for track in range(0, 360, 45):
                for alt in (900, 9400, 38000, 45000):
                    c = Canvas(); scenes._flies(c, 61, {"alt": alt, "track": track, "climb": -900}, scenes.SKY, x, right)
                    at = lambda ink: [i for i in range(W) if any(c.img.getpixel((i, y)) == ink for y in range(48, H))]
                    self.assertGreaterEqual(min(at(scenes.SOFT) + at(scenes.AMBER)) - max(at(scenes.SKY)), 3, (x, track, alt))

    def test_where_to_look(self):
        self.assertEqual([scenes._look(d) for d in ({"bearing": 180, "miles": 2.2}, {"bearing": 10, "miles": 0.3}, {})], ["Look S, 2 mi away", "Right above you", None])

    def test_frame_bytes(self):
        img = Image.new("RGB", (W, H)); img.putpixel((0, 0), (255, 0, 0)); img.putpixel((1, 0), (0, 255, 0)); img.putpixel((2, 0), (0, 0, 255))
        b = rgb565(img)
        self.assertEqual(len(b), W * H * 2)
        self.assertEqual([b[i] | b[i + 1] << 8 for i in (0, 2, 4, 6)], [0xF800, 0x07E0, 0x001F, 0])

    def test_dark_logo_becomes_light_and_card_goes(self):
        im = Image.new("RGB", (200, 100), "white"); im.paste((0, 0, 0), (50, 30, 150, 70))
        out = logo(im, 50, 50)
        self.assertGreater(min(out.getpixel((out.width // 2, out.height // 2))[:3]), 200)
        self.assertEqual(out.width, 50)


class Sky(unittest.TestCase):
    def test_geo(self):
        self.assertAlmostEqual(miles(JFK["lat"], JFK["lon"], LHR["lat"], LHR["lon"]), 3451, delta=20)
        self.assertAlmostEqual(bearing(43, -70, 44, -70), 0, delta=.1)
        self.assertTrue(on_the_way(LHR, JFK, 43.8, -69.9)); self.assertFalse(on_the_way(JFK, {"lat": 25.8, "lon": -80.3}, 47, -60))
        self.assertAlmostEqual(flown(LHR, JFK, JFK["lat"], JFK["lon"]), 1, delta=.001)

    def test_only_what_is_over_the_house_and_home_stays_private(self):
        with tempfile.TemporaryDirectory() as d:
            s, asked = source(d), []
            async def get(url, **k):
                asked.append(url)
                return {"ac": [{"hex": "a1", "flight": "BAW117 ", "t": "B77W", "alt_baro": 36000, "lat": 42.42, "lon": -70.95, "gs": 480, "track": 230},
                               {"hex": "a2", "alt_baro": "ground", "lat": 42.37, "lon": -70.97}, {"hex": "a3", "alt_baro": 9000, "lat": 42.92, "lon": -70.97},
                               {"hex": "a4", "t": "K35R", "dbFlags": 1, "flight": "PINE51", "alt_baro": 20000, "lat": 42.38, "lon": -71.0}]}
            async def route(cs): return {"number": "BA117", "callsign": "BAW117", "airline": "British Airways", "icao": "BAW", "from": LHR, "to": JFK}
            async def airline(i): return None
            s.get, s.route, s.airline = get, route, airline
            asyncio.run(s.sky())
            self.assertEqual([p["hex"] for p in s.state.planes], ["a4", "a1"])
            self.assertNotIn("been", s.state.planes[1])
            self.assertEqual([a[0] for a in s.state.alerts], ["rare"])
            self.assertNotIn("42.37/", asked[0]); self.assertIn("lat/42.362/lon/-71.0079/", asked[0])
            asyncio.run(s.sky()); self.assertEqual(len(s.state.alerts), 1)

    def test_asks_less_often_when_a_service_says_no(self):
        self.assertEqual([Sources.pause(12, n) for n in (0, 1, 2, 3, 4, 6, 50)], [12, 12, 12, 24, 48, 192, 600]); self.assertEqual(Sources.pause(3600, 9), 3600); self.assertEqual(Sources.pause(300, 1), 20)

    def test_weather_is_kept_through_a_restart_and_a_hiccup(self):
        with tempfile.TemporaryDirectory() as d:
            s = source(d); s.cfg["ha"] = {"weather": "weather.home"}
            answers = [{"state": "cloudy", "attributes": {"temperature": 45}}, {"state": "unavailable", "attributes": {}}]
            async def ha(e): return answers.pop(0)
            s.ha = ha
            asyncio.run(s.sky_report()); self.assertEqual(s.state.weather["temp"], 45)
            with self.assertRaises(ValueError): asyncio.run(s.sky_report())
            self.assertEqual(s.state.weather["sky"], "cloudy"); self.assertEqual(source(d).state.weather["temp"], 45)

    def test_a_plane_is_news_once(self):
        with tempfile.TemporaryDirectory() as d:
            s = source(d); p = lambda h, m=1, told=False: {"hex": h, "miles": m, "told": told}
            look = lambda *planes: (setattr(s.state, "planes", list(planes)), s.newcomers())
            look(p("a")); self.assertEqual(s.state.alerts, [])
            look(p("a"), p("b", told=True), p("c"), p("d")); look(p("a"), p("e")); self.assertEqual([a[1]["hex"] for a in s.state.alerts], ["c"])
            s.state.alerts.clear(); s.settings["show"]["new_plane"] = False; look(p("f")); self.assertEqual(s.state.alerts, [])

    def test_right_leg_of_a_route(self):
        TPA, RDU = {"code": "TPA", "lat": 27.98, "lon": -82.53}, {"code": "RDU", "lat": 35.88, "lon": -78.79}
        r = {"from": TPA, "to": RDU, "legs": [[TPA, RDU], [RDU, BOS]]}
        self.assertEqual(Sources.leg(r, 41.9, -71.3)["from"]["code"], "RDU"); self.assertEqual(Sources.leg(r, 30.0, -81.6)["to"]["code"], "RDU"); self.assertIsNone(Sources.leg(r, 47.6, -122.3))
        far = {"legs": [[TPA, JFK]]}; self.assertIsNone(Sources.leg(far, 42.4, -71.0, 1000)); self.assertIsNotNone(Sources.leg(far, 41.1, -73.3, 12000)); self.assertIsNotNone(Sources.leg(r, 42.4, -71.0, 1000))

    def test_friend_in_that_plane(self):
        with tempfile.TemporaryDirectory() as d:
            s = source(d); s.state.people = [{"who": "Sarah", "callsign": "DAL225", "from": LHR, "to": JFK}]
            p = {"hex": "x", "callsign": "DAL225", "reg": None, "type": "A339", "miles": 2, "bearing": 10, "alt": 30000, "squawk": None, "military": False}
            s.notice(p, False); s.notice(p, False)
            self.assertEqual([(a[0], a[1]["who"]) for a in s.state.alerts], [("friend_overhead", "Sarah")])


class AtTheAirport(unittest.TestCase):
    def plane(self, callsign, away, alt, climb=0, **k):
        return {"hex": callsign.lower(), "flight": callsign + " ", "t": "E75L", "lat": 42.3643 + away / 69.1, "lon": -71.0052, "alt_baro": alt, "gs": 140, "baro_rate": climb, **k}

    def test_the_radar_sees_them_land_and_leave(self):
        with tempfile.TemporaryDirectory() as d:
            s = source(d); a, t0 = s.airport, time.time() - 1200
            self.assertEqual((a.near["code"], a.here["code"]), ("BOS", "BOS"))
            look = lambda sec, *planes: a.watch(list(planes), t0 + sec)
            look(0, self.plane("JIA5918", 9, 2800, -700), self.plane("ASH6136", 0.3, "ground"), self.plane("N123AB", 1, 900, -500), self.plane("UAL53", 2, 30000), self.plane("EDV5399", 6, 1700, -800), self.plane("SWA1", 1, "ground"))
            self.assertEqual([x["callsign"] for x in a.landing], ["EDV5399", "JIA5918"])
            look(120, self.plane("JIA5918", 0.4, "ground"), self.plane("ASH6136", 2, 1500, 2200), self.plane("EDV5399", 1.5, 500, -700), self.plane("SWA1", 1, "ground"), self.plane("MXY606", 4, 2500, 2000))
            look(150, self.plane("JIA5918", 0.4, "ground")); look(240); look(250)
            self.assertEqual([m["callsign"] for m in a.moves("in", 9999)], ["JIA5918", "EDV5399"]); self.assertEqual([m["callsign"] for m in a.moves("out", 9999)], ["ASH6136", "MXY606"])
            a.fill()
            self.assertEqual([(r["title"], r["flight"], r["status"]) for r in s.state.airport["in"]], [("American", "AA5918", "LANDED"), ("Delta", "DL5399", "LANDED")])
            self.assertEqual([r["title"] for r in s.state.airport["out"]], ["United", "Breeze"])
            s.settings["airport"] = "JFK"; self.assertEqual(a.moves("in", 9999), []); self.assertEqual(a.here["city"], "New York")

    def test_the_timetable_gives_names_and_what_is_next(self):
        with tempfile.TemporaryDirectory() as d:
            s, now = source(d), time.time(); a = s.airport
            iso = lambda minutes: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now + 60 * minutes))
            def out(n, city, plan, due, **k): return {"fa_flight_id": n, "ident": n, "ident_icao": n, "ident_iata": n.replace("JIA", "OH"), "operator_icao": n[:3], "codeshares_iata": ["AA" + n[3:]], "scheduled_out": iso(plan), "estimated_out": iso(due),
                                                      "destination": {"city": city}, "origin": {"timezone": "America/New_York"}, "gate_origin": "10", "cancelled": False, **k}
            pages = {"out": [out("JIA1", "Washington", -30, -30), out("JIA2", "Philadelphia", 10, 70), out("SWA3", "Baltimore", 20, 20), out("JIA4", "Charlotte", 90, 90, cancelled=True), out("JIA5", "Miami", 100, 100), out("JIA6", "Dallas", 200, 200)],
                     "in": [{"fa_flight_id": "x", "ident_icao": "EDV9", "ident_iata": "9E9", "operator_icao": "EDV", "codeshares_iata": ["AF1", "DL9"], "scheduled_in": iso(-10), "estimated_in": iso(-5), "origin": {"city": "New York"}, "registration": "N9"}, {"ident": "bad"}]}
            asked = []
            class Reply:
                status = 200
                def __init__(self, side): self.side = side
                async def __aenter__(self): return self
                async def __aexit__(self, *x): pass
                def raise_for_status(self): pass
                async def json(self, content_type=None): return {"total_cost": cost[0]} if self.side == "usage" else {"scheduled_arrivals" if self.side == "in" else "scheduled_departures": pages[self.side]}
            class Http:
                def get(self, url, params, headers):
                    if url.endswith("/account/usage"): self.params = params; return Reply("usage")
                    asked.append(url); return Reply("in" if "arrivals" in url else "out")
            cost = [0.005]
            s.http = Http()
            self.assertEqual(asyncio.run(a.timetable()), "no key yet"); self.assertEqual(asked, [])
            self.assertIn("doesn't look", asyncio.run(a.connect("x"))); self.assertIsNone(asyncio.run(a.connect("k" * 32))); self.assertEqual(os.stat(a.path).st_mode & 0o777, 0o600)
            for _ in range(4): asyncio.run(a.timetable())
            self.assertEqual([u.split("/")[-3:] for u in asked], [["KBOS", "flights", "scheduled_departures"], ["KBOS", "flights", "scheduled_arrivals"]]); self.assertEqual(a.used(), 2)
            a.watch([self.plane("JIA1", 3, 2000, 1500), self.plane("EDV9", 0.2, "ground", r="N9")], now - 700); a.watch([self.plane("XXX9", 0.2, "ground", r="N9")], now - 600)
            a.db.execute("insert into moves values('BOS','in',?,'EDV9','N9','E75L')", (now - 300,)); a.fill()
            o, i = s.state.airport["out"], s.state.airport["in"]
            self.assertEqual([(r["title"], r["flight"], r["status"]) for r in o], [("Washington", "AA1", "DEPARTED"), ("Baltimore", "SWA3", "ON TIME"), ("Philadelphia", "AA2", "DELAYED"), ("Charlotte", "AA4", "CANCELLED"), ("Miami", "AA5", "ON TIME")])
            self.assertEqual(o[1]["gate"], "GATE 10"); self.assertEqual([(r["title"], r["flight"], r["status"]) for r in i], [("New York", "DL9", "LANDED")])
            # a restart keeps it, another airport has its own, and the allowance is never passed
            b = source(d).airport; self.assertEqual((b.used(), len(b.times()["out"])), (2, 6))
            a.table["used"] = airport.MOST; asyncio.run(a.ask("out")); self.assertEqual(len(asked), 2)
            # FlightAware's own count holds when it is higher, also after ours was lost; a lower one (it lags behind) changes nothing
            a.table.update(used=2, checked=0); asyncio.run(a.compare()); self.assertEqual((a.used(), s.http.params["all_keys"], s.http.params["start"][-3:]), (2, "true", "-01"))
            cost[0] = 4.5; asyncio.run(a.compare()); self.assertEqual(a.used(), 2); a.table = {}; asyncio.run(a.timetable()); self.assertEqual((a.used(), len(asked)), (900, 2))
            a.table = {**b.table, "asked": {"in": now, "out": now}}
            self.assertEqual(a.about("JIA6", None), {"number": "AA6", "icao": "AAL", "airline": "American"}); self.assertEqual((a.about("XXX1", None), a.about(None, None)), ({}, {}))
            next(x for x in a.table["out"] if x["number"] == "AA6")["code"] = "DFW"; x = a.about("JIA6", None); self.assertEqual((x["from"]["code"], x["to"]["code"]), ("BOS", "DFW"))
            s.settings["airport"] = "JFK"; self.assertEqual(a.times(), {})

    def test_a_plane_that_flies_past_takes_longer(self):
        with tempfile.TemporaryDirectory() as d:
            def eta(track):
                a = source(d).airport; a.watch([self.plane("JIA7", 6, 2000, -500, track=track)]); return a.landing[0]["eta"] - time.time()
            self.assertTrue(eta(180) < eta(270) < eta(0))

    def test_a_whole_month_of_questions(self):
        with tempfile.TemporaryDirectory() as d:
            a = source(d).airport
            for pages, days in ((2, 31), (2, 30), (2, 28), (4, 31)):
                month = {31: 12, 30: 11, 28: 2}[days]
                t, end, log = datetime.datetime(2026, month, 1).timestamp(), datetime.datetime(2026, month, days, 23, 59).timestamp(), []
                a.used = lambda: sum(n for _, _, n in log)
                a.table = {"airport": "BOS", "asked": {"out": t - 9e4, "in": t - 9e4}, "whole": {}, "pages": {}}
                while t < end:
                    turn = a.turn(t)
                    if turn:
                        side, most = turn
                        log.append((t, side, pages if most > 1 else 1)); a.table["asked"][side] = t
                        if most > 1: a.table["whole"][side], a.table["pages"][side] = str(datetime.datetime.fromtimestamp(t).date()), pages
                    t += 60
                at = {s: [x for x, y, _ in log if y == s] for s in ("out", "in")}
                wait = {s: max(b - a for a, b in zip(v, v[1:]) if b - a < 3e4) / 60 for s, v in at.items()}
                print(f"{days} days, {pages} pages a morning each way: {a.used()} questions, ${a.used() * .005:.2f}; longest wait by day: departures {wait['out']:.0f} min, arrivals {wait['in']:.0f} min")
                self.assertLessEqual(a.used(), airport.MOST); self.assertLessEqual(wait["out"], 62); self.assertTrue({datetime.datetime.fromtimestamp(x).hour for x, _, _ in log} <= set(range(7, 21)))
                self.assertEqual(len({datetime.datetime.fromtimestamp(x).date() for x, _, n in log if n > 1}), days)

    def test_what_the_timetable_drops_leaves_the_board_but_keeps_its_name(self):
        with tempfile.TemporaryDirectory() as d:
            s, now = source(d), time.time(); a = s.airport; a.key = "k"
            flight = lambda n, minutes: {"fa_flight_id": n, "ident_icao": n, "ident_iata": n, "operator_icao": "AAL", "scheduled_out": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now + 60 * minutes)), "destination": {"city": "To " + n}}
            said = [flight(f"AAL{i}", 10 + 10 * i) for i in range(20)]
            class Reply:
                status = 200
                def __init__(self, n): self.n = n
                async def __aenter__(self): return self
                async def __aexit__(self, *x): pass
                def raise_for_status(self): pass
                async def json(self, content_type=None): return {"num_pages": -(-min(len(said), 15 * self.n) // 15), "scheduled_departures": said[:15 * self.n]}
            class Http:
                def get(self, url, params, headers): return Reply(int(params["max_pages"]))
            s.http = Http()
            asyncio.run(a.ask("out", 4)); self.assertEqual((a.used(), a.table["pages"]["out"], len(a.table["out"])), (2, 2, 20))
            del said[1]; asyncio.run(a.ask("out")); a.fill()
            self.assertEqual((a.used(), [x["id"] for x in a.table["out"] if x.get("gone")]), (3, ["AAL1"]))       # 19 is further off than this page: still on
            self.assertEqual([r["title"] for r in s.state.airport["out"]], ["To AAL0", "To AAL2", "To AAL3", "To AAL4", "To AAL5"]); self.assertEqual(a.planned("out", {"callsign": "AAL1", "at": now})["city"], "To AAL1")

    def test_the_radar_is_asked_once_a_second(self):
        with tempfile.TemporaryDirectory() as d:
            s, times = source(d), []
            async def get(url, **k): times.append(time.monotonic()); return {}
            s.get = get
            async def both(): await asyncio.gather(s.radar("a"), s.radar("b"))
            asyncio.run(both()); self.assertGreater(times[1] - times[0], 1.2)

    def test_the_number_on_the_ticket(self):
        f = lambda call, iata, *sold: airport.ticket({"ident_icao": call, "ident_iata": iata, "operator_icao": call[:3], "codeshares_iata": list(sold)})
        self.assertEqual([f("RPA3705", "YX3705", "AC3567", "UA3705", "LH7"), f("PDT5918", "PT5918", "AS4362", "BA1", "AA5918"), f("ENY3478", "MQ3478"), f("RPA3501", "YX3501"), f("DAL1515", "DL1515", "AF9", "AA1"), f("SKW1", "OO1", "AC5", "DL9")],
                         ["UA3705", "AA5918", "AA3478", "YX3501", "DL1515", "DL9"])

    def test_every_airport(self):
        self.assertEqual((airport.find("bos")["icao"], airport.find("nope"), airport.nearest(51.5, -.3)["code"], airport.number("JIA5918"), airport.number("RPA12")), ("KBOS", None, "LHR", "AA5918", "RPA12"))
        self.assertEqual([airport.search(q)[0]["code"] for q in ("den", "Boston", "heathrow")], ["DEN", "BOS", "LHR"]); self.assertIn("LGW", [a["code"] for a in airport.search("london")]); self.assertEqual(airport.search("x"), [])


class InTurn(unittest.TestCase):
    def test_order(self):
        self.assertEqual(order(["home", "nope", "board", "home"]), ["santa", "home", "board", "overhead", "airport", "playing", "tracked", "pickup"]); self.assertEqual(order("x"), TURNS)

    def test_the_line_goes_round_and_nobody_waits_twice(self):
        have = {"overhead": "abc", "home": "h", "playing": "1234"}
        items = lambda k: [Screen(k, x) for x in have.get(k, "")]
        line = Line(); self.assertEqual("".join(line.next(TURNS, items).id for _ in range(12)), "ab123hca412h")
        have.clear(); self.assertIsNone(line.next(TURNS, items))
        have["home"] = "h"; self.assertEqual([line.next(TURNS, items).key for _ in range(3)], ["home"] * 3)

    def wall(self, d, **settings):
        old, server.DATA = server.DATA, d
        self.addCleanup(setattr, server, "DATA", old)
        json.dump({"lat": 42.37, "lon": -70.97, "airport": BOS}, open(d + "/config.json", "w")); json.dump(settings, open(d + "/settings.json", "w"))
        w = server.Wall(); w.clock = 1e6; w.drew = []; draw = w.draw
        def drew(key, began, data): w.drew.append((key, w.clock - began)); return draw(key, began, data)
        w.draw = drew
        async def ready(data): pass
        w.ready = ready
        real = time.time
        self.addCleanup(setattr, time, "time", real)
        time.time = lambda: w.clock
        def go(seconds, step=.25):
            """The screens that come up in that time, with how long each was there."""
            seen, end = [], w.clock + seconds
            while w.clock < end - 1e-6:
                asyncio.run(w.step())
                if not seen or seen[-1][0] != (w.now.key, w.now.id, w.now.kind): seen.append([(w.now.key, w.now.id, w.now.kind), 0])
                seen[-1][1] += step; w.clock += step
            return [(k, i, kind[0], n) for (k, i, kind), n in seen]
        return w, go

    def test_news_jumps_the_line_and_the_line_goes_on(self):
        with tempfile.TemporaryDirectory() as d:
            w, go = self.wall(d, order=["home", "overhead"], stay=20, show={"airport": False})
            plane = lambda h: {"hex": h, "miles": 2, "bearing": 10, "type_name": "Boeing"}
            w.state.planes = [plane("a"), plane("b")]
            self.assertEqual(w.settings["order"][:4], ["santa", "home", "overhead", "airport"]); self.assertEqual(w.round(), 60)
            self.assertEqual(go(28), [("home", "", "l", 20), ("overhead", "a", "l", 8)])
            w.state.alert("started", {"who": "Ann", "title": "Dune"}, 9); w.state.alert("doorbell", {}, 12); began = w.now.began
            self.assertEqual(go(21 + 12 + 5), [("doorbell", "", "n", 12), ("started", "", "n", 9), ("overhead", "a", "l", 12), ("overhead", "b", "l", 5)])
            # what went on under the news has the time it had left, and goes on at the same place
            self.assertEqual(began, 1e6 + 20)
            # the bell also cuts into other news, which then comes back; a screen that lost its subject doesn't
            w.state.alert("started", {"who": "Ann", "title": "Dune"}, 9); go(4); w.state.alert("doorbell", {}, 12); w.state.planes = [plane("a")]
            self.assertEqual(go(12 + 5 + 2), [("doorbell", "", "n", 12), ("started", "", "n", 5), ("home", "", "l", 2)])

    def test_old_news_and_what_is_already_up_is_no_news(self):
        with tempfile.TemporaryDirectory() as d:
            w, go = self.wall(d, order=["overhead"], show={"airport": False, "home": False})
            a = {"hex": "a", "miles": 1, "bearing": 1}; w.state.planes = [a]
            self.assertEqual(go(40), [("overhead", "a", "l", 40)])              # nothing else to show: it stays, without starting over
            w.state.alert("new_plane", a, 15); go(1); self.assertEqual((w.now.kind, w.state.alerts), ("live", []))
            w.state.alert("new_plane", {**a, "hex": "gone"}, 15); w.state.alerts.append(("started", {"who": "x", "title": "y"}, 9, w.clock - 61)); go(1); self.assertEqual((w.now.kind, w.state.alerts), ("live", []))
            b = {**a, "hex": "b"}; w.state.planes.append(b); w.state.alert("new_plane", b, 15); w.state.alert("new_plane", a, 15)
            self.assertEqual(go(16)[0], ("new_plane", "b", "n", 15)); self.assertEqual(w.now.id, "a")
            w.settings["show"]["overhead"] = False; w.settled(); go(1); self.assertEqual(w.now.key, "blank")

    def test_the_wall_is_off_at_set_hours(self):
        with tempfile.TemporaryDirectory() as d:
            w, go = self.wall(d, brightness=40, dim_for_tv=False); self.assertFalse(w.off())          # nobody asked for it
            def at(text, a, b):
                w.settings.update(off=True, off_from=a, off_to=b); w.clock = time.mktime(time.strptime("2026-12-23 " + text, "%Y-%m-%d %H:%M")); return w.off()
            self.assertEqual([at(t, "23:00", "07:00") for t in ("22:59", "23:00", "03:00", "06:59", "07:00", "12:00")], [False, True, True, True, False, False])
            self.assertEqual([at(t, "09:00", "17:30") for t in ("08:59", "09:00", "17:29", "17:30")], [False, True, True, False])
            self.assertFalse(at("09:00", "09:00", "09:00"))
            self.assertTrue(at("10:00", "09:00", "17:30")); self.assertEqual((w.light(), w.status()["off"]), (0, True))
            w.settings["off"] = False; self.assertEqual((w.light(), w.status()["off"]), (40, False))

    def test_santa_goes_around_the_world_and_comes_here_too(self):
        from app import santa
        at = lambda *x: datetime.datetime(*x, tzinfo=datetime.timezone.utc).timestamp()
        midnight = time.mktime((2026, 12, 25, 0, 0, 0, 0, 0, -1))
        for lat, lon in ((42.37, -70.97), (39.74, -104.99), (51.5, -0.1), (-36.8, 174.8)):
            r = santa.route(2026, lat, lon); names = [p["city"] for _, _, p in r]
            self.assertEqual((r[0][0], len(names)), (at(2026, 12, 24, 10), len(set(names)))); self.assertGreater(len(names), 95)
            self.assertTrue(all(a[0] < a[1] <= b[0] for a, b in zip(r, r[1:])))                                     # never in two places
            here = [s for s in r if s[2]["city"] == santa.HOME]; self.assertEqual(len(here), 1); self.assertTrue(midnight <= here[0][0] < midnight + 3600)
            self.assertFalse(any(miles(lat, lon, p["lat"], p["lon"]) < 25 for _, _, p in r if p["city"] != santa.HOME))
            # with the night: every place at its own midnight, and among those with the same one never back to the east
            night = {p["city"]: datetime.datetime(2026, 12, 25, tzinfo=zoneinfo.ZoneInfo(zone)).timestamp() for zone, p in santa._places()} | {santa.HOME: midnight}
            self.assertEqual([night[c] for c in names], sorted(night[c] for c in names))
            for (_, _, a), (_, _, b) in zip(r, r[1:]):
                if night[a["city"]] == night[b["city"]]: self.assertLess((a["lon"] - b["lon"]) % 360, 180, (a["city"], b["city"]))
            # every ten minutes: only at Christmas, a picture each time, and the gifts only get more
            had, seen = 0, set()
            for now in range(int(at(2026, 12, 22)), int(at(2026, 12, 28)), 600):
                d = santa.where(lat, lon, now)
                self.assertEqual(bool(d), at(2026, 12, 23, 9) <= now < max(r[-1][1] + 3600, midnight + 86400), now)
                if d:
                    self.assertGreaterEqual(d["gifts"], had); had = d["gifts"]; seen.add(d["phase"]); self.assertTrue(0 <= d["part"] <= 1 and 0 <= d["miles"] < 12500)
                    scenes.draw("santa", Canvas(), now % 40 / 2, d, None)
                    for t in (0, 4.4, 8.9, 9.1, 12, 90): scenes.draw("santa", Canvas(), t, {**d, "view": "globe"}, None)
                    self.assertEqual(len(d["trail"]), 1 + sum(s[0] <= now for s in r)); self.assertTrue(-90 <= d["spot"][0] <= 90)
                    if d["phase"] == "there": self.assertEqual(d["spot"], (d["at"]["lat"], d["at"]["lon"]))
            self.assertEqual((had, seen), (santa.GIFTS, {"ready", "flying", "there", "done"}))
        self.assertIsNone(santa.where(42.37, -70.97, at(2026, 7, 4)))

    def test_santa_on_the_globe(self):
        from app import globe, santa
        at = lambda ball, x, y: ball[0].getpixel((round(globe.R + x), round(globe.R + y)))
        # land is green or white and the sea is blue, wherever the ball stands
        for lat, lon, land in ((40, -100, 1), (-10, -55, 1), (48, 10, 1), (0, 25, 1), (60, 100, 1), (-25, 135, 1), (72, -40, 1), (0, -140, 0), (30, -40, 0), (-40, 80, 0), (10, 60, 0)):
            for turned in (-25, 0, 25, 360, -720):
                x, y, seen = globe.spot(lat, lon, lon + turned); r, g, b = at(globe.globe(lon + turned), x, y)
                self.assertTrue(seen); self.assertEqual(g > b * 0.7, bool(land), (lat, lon, turned, (r, g, b)))
        self.assertFalse(globe.spot(0, 0, 180)[2]); self.assertTrue(globe.spot(90, 0, 77)[2])
        # it rolls: a small turn changes every dot only a little
        a, b = globe.globe(10)[0].tobytes(), globe.globe(10.2)[0].tobytes(); self.assertNotEqual(a, b); self.assertLess(max(abs(x - y) for x, y in zip(a, b)), 25)
        with tempfile.TemporaryDirectory() as d:
            w, go = self.wall(d, stay=10); since = next(s[0] for s in santa.route(2026, 42.37, -70.97) if s[2]["city"] == "Paris"); w.clock = since
            seen = go(120); self.assertEqual([s for s in seen if s[2] == "n"], [("santa", "", "n", 13)])
            seen = [s for s in seen if s[0] == "santa" and s[2] == "l"]; self.assertEqual([s[1] for s in seen[:6]], ["", "globe", "city"] * 2); self.assertEqual([s[3] for s in seen[:3]], [10, 20, 13])
            # on his way to the next place there is no city to show
            w.clock = next(s[1] for s in santa.route(2026, 42.37, -70.97) if s[2]["city"] == "Paris") + 5; w.now = None; self.assertEqual([s.id for s in w.screens("santa")], ["", "globe"])

    def test_santa_comes_into_every_city(self):
        from app import cities, moves, santa
        for lat, lon in ((42.37, -70.97), (51.5, -0.1), (-36.8, 174.8)):
            for _, _, p in santa.route(2026, lat, lon): self.assertIsNotNone(cities.picture(p["city"]), p["city"])
        self.assertIsNone(cities.picture("Nowhere")); self.assertNotEqual(cities.picture(santa.HOME)[0].tobytes(), cities.picture(santa.HOME + " by the sea")[0].tobytes())
        for city in cities.CITIES:
            for t in (0, 2, 5, 7, 11.9, 40): scenes.draw("santa", Canvas(), t, {"now": 1.0, "at": {"city": city}, "view": "city", "lighthouse": city == santa.HOME}, None)
        # people and things that move, all the time, below the line with the name and the time
        for city in moves.MOVES:
            self.assertIn(city, cities.CITIES); seen = set()
            for i in range(-12, 160, 2):
                c = Canvas(); moves.move(city, c.d, i / 12); seen.add(c.img.tobytes()); self.assertIsNone(c.img.crop((0, 0, W, 13)).getbbox(), (city, i))
            self.assertGreater(len(seen), 20, city)

    def test_lights_or_sparkles_behind_santa(self):
        from app import santa
        where = santa.where(42.37, -70.97, next(s for s in santa.route(2026, 42.37, -70.97) if s[2]["city"] == "Paris")[0] + 5)
        def blue(view, t, **d):
            c = Canvas(); scenes.draw("santa", c, t, {**where, "view": view, **d}, None); return sum(p[2] > 180 and p[0] < 100 for p in c.img.getdata())
        for view, t in ((None, 3), ("city", 8.4)): self.assertGreater(max(blue(view, t + i / 6, lights=True) for i in range(6)), max(blue(view, t + i / 6, lights=False) for i in range(6)) + 4)
        with tempfile.TemporaryDirectory() as d:
            w, go = self.wall(d, lights=False); w.clock = time.mktime((2026, 12, 24, 20, 0, 0, 0, 0, -1)); self.assertEqual([s.data["lights"] for s in w.screens("santa")][:2], [False, False])
            w.settings["lights"] = True; self.assertTrue(w.santa()["lights"]); self.assertFalse(w.santa()["lighthouse"])

    def test_santa_comes_to_your_own_house(self):
        from app import santa
        red, blue = (Image.new("RGBA", (W, H), (0, 0, 0, 0)) for _ in range(2)); red.paste((255, 0, 0, 255), (30, 30, 60, 58)); blue.paste((0, 0, 255, 255), (30, 30, 60, 58))
        with tempfile.TemporaryDirectory() as d:
            w, go = self.wall(d); w.clock = next(s for s in santa.route(2026, 42.37, -70.97) if s[2]["city"] == santa.HOME)[0] + 5; path = os.path.join(server.DATA, "house.png")
            def look(t):
                c = Canvas(); scenes.draw("santa", c, t, {**w.santa(), "view": "city", "lighthouse": True}, None); return c.img.getpixel((45, 57)), c.img.getpixel((116, 40))
            ours = look(1); red.save(path, save_all=True, append_images=[blue], duration=500, blend=0)
            self.assertEqual([look(t)[0] for t in (1.1, 1.6, 2.1)], [(255, 0, 0), (0, 0, 255), (255, 0, 0)]); self.assertEqual(look(1.1)[1], ours[1])      # and the lighthouse still stands
            # when he is home again it is Christmas morning: only the house, with its lights blinking, all day long
            back = santa.route(2026, 42.37, -70.97)[-1][1] + 3600; w.clock = back + 600; self.assertEqual([(s.id, s.data["view"]) for s in w.screens("santa")], [("morning", "morning")])
            def morning(t):
                c = Canvas(); scenes.draw("santa", c, t, w.screens("santa")[0].data, None); return c.img
            self.assertEqual([morning(t).getpixel((45, 57)) for t in (1.1, 1.6)], [(255, 0, 0), (0, 0, 255)])
            w.settings["order"] = ["santa"]; w.clock, w.now = back - 30, None; seen = [x[1] for x in go(120) if x[0] == "santa"]; self.assertEqual((seen[0], seen[-1]), ("", "morning")); self.assertEqual(seen.count("morning"), 1)
            w.clock = back + 600; red.save(os.path.join(server.DATA, "house-morning.png"), save_all=True, append_images=[blue], duration=100, blend=0)      # as fast as the picture says
            self.assertEqual([morning(t).getpixel((45, 57)) for t in (1.05, 1.15, 1.25)], [(255, 0, 0), (0, 0, 255), (255, 0, 0)]); os.utime(os.path.join(server.DATA, "house-morning.png"), (1, 1)); w.now = None
            blue.save(os.path.join(server.DATA, "house-morning.png")); self.assertEqual(morning(1.1).getpixel((45, 57)), (0, 0, 255))
            os.remove(os.path.join(server.DATA, "house-morning.png")); w.clock = time.mktime((2026, 12, 26, 0, 1, 0, 0, 0, -1)); self.assertEqual(w.screens("santa"), [])
            w.clock = next(s for s in santa.route(2026, 42.37, -70.97) if s[2]["city"] == santa.HOME)[0] + 5; self.assertEqual(look(1.1)[0], (255, 0, 0))
            # not a picture at all: he comes to ours
            with open(path, "w") as f: f.write("no picture")
            os.utime(path, (1, 1)); self.assertEqual(look(1), ours)

    def test_santa_is_news_when_he_is_here(self):
        from app import santa
        with tempfile.TemporaryDirectory() as d:
            w, go = self.wall(d, order=["home"], show={"airport": False})
            since, until, _ = next(s for s in santa.route(2026, 42.37, -70.97) if s[2]["city"] == santa.HOME)
            # first how he comes in, then that he is here, and each only once
            w.clock = since - 1; seen = go(90); self.assertEqual([(k, s) for k, _, kind, s in seen if kind == "n"], [("santa", 13 + 25)]); self.assertIn("Here around", w.where_santa())
            w.settings["show"]["santa"] = False; w.settled(); w.clock = until + 60; self.assertNotIn("santa", [s[0] for s in go(60)]); self.assertIn("He was here at", w.where_santa())
            w.clock += 3 * 86400; self.assertIsNone(w.where_santa()); self.assertEqual(w.screens("santa"), [])

    def test_snow_between_the_screens(self):
        from app import snow
        from PIL import Image
        red, blue = Image.new("RGB", (W, H), (200, 0, 0)), Image.new("RGB", (W, H), (0, 0, 200)); count = lambda img, c: sum(p == c for p in img.getdata())
        olds, news = zip(*[(count(i, (200, 0, 0)), count(i, (0, 0, 200))) for i in (snow.snowfall(red, blue, t / 12, 5) for t in range(40))])
        self.assertGreater(olds[0], W * H * .97); self.assertEqual((olds[-1], news[0], news[-1]), (0, 0, W * H)); self.assertEqual(max(i for i, n in enumerate(olds) if n), 16, olds)
        with tempfile.TemporaryDirectory() as d:
            w, go = self.wall(d, order=["home", "santa"], stay=10, show={"airport": False})
            def change(when, **settings):
                w.clock, w.now, w.held = time.mktime(when + (0, 0, -1)), None, None; w.settings.update(settings); go(5); w.state.alert("started", {"who": "Ann", "title": "Dune"}, 9); w.drew.clear(); go(4); return [t for k, t in w.drew if k == "home"]
            july, january = (2026, 7, 4, 12, 0, 0), (2027, 1, 20, 12, 0, 0)
            # the old screen goes on moving until the snow is over it; without snow it is gone in half a second
            self.assertEqual([change(january), change(july), change(january, snow=False)], [[5 + i / 4 for i in range(10)], [5, 5.25], [5, 5.25]])

    def test_nobody_is_asked_while_the_wall_is_off(self):
        with tempfile.TemporaryDirectory() as d:
            w, go = self.wall(d, off=True, off_from="23:00", off_to="07:00", order=["overhead", "home"], show={"airport": False}); s = w.src; asked = []
            at = lambda text: setattr(w, "clock", time.mktime(time.strptime("2026-12-23 " + text, "%Y-%m-%d %H:%M")))
            async def job(): asked.append(w.clock); return "fine"
            nap = asyncio.sleep
            async def loop(rounds):
                t = asyncio.create_task(s.keep_doing("plex", job, 5))
                for _ in range(rounds): await nap(0)
                t.cancel()
            async def quick(seconds): w.clock += seconds; await nap(0)
            def run():
                asyncio.sleep = quick
                try: asyncio.run(loop(60))
                finally: asyncio.sleep = nap
            # all night nothing, and from 7:00 on again
            at("06:59"); s.cfg["tautulli"] = {}; s.cfg["tautulli"] = {"url": "", "key": ""}; first = w.clock + 60
            s.state.planes = [{"hex": "a", "miles": 1, "bearing": 1}]; s.state.on["plex"] = [{"key": "1"}]; s.over, s.playing, s.airport.craft = True, set(), {"": "BOS", "x": {}}
            run(); self.assertTrue(asked and first <= asked[0] <= first + 2, (asked[:2], first)); self.assertGreater(len(asked), 5)
            self.assertEqual((s.state.planes, s.state.on, s.over, s.playing, s.airport.craft), ([], {}, None, None, {}))
            # somebody who was playing all along isn't news in the morning
            at("23:30"); w.now = None; self.assertEqual(go(30), [("home", "", "l", 30)])
            w.queue = samples.make("doorbell"); self.assertEqual(go(9)[0], ("doorbell", "", "s", 9))          # an example still shows on the page

    def test_the_real_wall_gets_nothing_but_black_while_it_is_off(self):
        from aiohttp.test_utils import TestClient, TestServer
        with tempfile.TemporaryDirectory() as d:
            w, go = self.wall(d, off=True, off_from="00:00", off_to="23:59", brightness=40); w.clock = time.mktime((2026, 12, 23, 12, 0, 0, 0, 0, -1)); w.frame = b"\x55" * 16384
            async def run():
                old, server.wall = server.wall, w
                app = server.web.Application(middlewares=[server.guard]); app.add_routes(server.routes)
                async with TestClient(TestServer(app)) as c:
                    async def look():
                        r = await c.get("/wall?id=abc"); b = await r.content.readexactly(4 + 11 + 3 + 8 + 16384); r.close(); return b[3], b[26:]
                    self.assertEqual(await look(), (0, bytes(16384)))
                    save = lambda b: c.post("/api/settings", json=b, headers={"X-Wall": "1"})
                    s = await (await save({"off": False, "off_from": "25:00", "off_to": "6:00"})).json(); self.assertEqual([s["settings"][k] for k in ("off", "off_from", "off_to")], [False, "00:00", "23:59"])
                    self.assertEqual(await look(), (40, b"\x55" * 16384))
                    s = await (await save({"off": True, "off_from": "11:30", "off_to": "13:00"})).json(); self.assertTrue(s["off"]); self.assertEqual(json.load(open(d + "/settings.json"))["off_from"], "11:30")
                server.wall = old
            asyncio.run(run())

    def test_only_our_own_names(self):
        for good in ("192.168.1.20:8770", "127.0.0.1", "[fd00::1]:8770", "[::1]", "nas:8770", "localhost:8770", "NAS.local:8770", "nas.lan", "nas.home.arpa", "wall.example.com", "Wall.Example.com:443", "wall.example.com."):
            self.assertTrue(server.ours(good, ["wall.example.com"]), good)
        for bad in ("evil.com", "evil.com:8770", "192.168.1.20.evil.com", "nas.local.evil.com", "xwall.example.com", "x.wall.example.com", "evil.com#.local", "a b", "", "evil.com:8770:1", "[evil.com]", "local.", "1.2.3.4.5"):
            self.assertEqual(server.ours(bad, ["wall.example.com"]), bad == "local.", bad)

    def test_says_when_it_isnt_well(self):
        from aiohttp.test_utils import TestClient, TestServer
        with tempfile.TemporaryDirectory() as d:
            w, go = self.wall(d); w.cfg = {**w.cfg, "hosts": ["wall.example.com"]}
            async def run():
                old, server.wall = server.wall, w
                app = server.web.Application(middlewares=[server.guard]); app.add_routes(server.routes)
                async with TestClient(TestServer(app)) as c:
                    async def ask(path="/healthz", **h):
                        r = await c.get(path, headers=h); return r.status, await r.text()
                    self.assertEqual((await ask())[0], 503)                     # nothing drawn yet
                    w.drawn = time.monotonic(); self.assertEqual(await ask(), (200, "ok"))
                    w.drawn -= server.SICK + 1; self.assertEqual(await ask(), (503, "no picture for 31 s"))
                    w.drawn = time.monotonic()
                    for path in ("/", "/api/status", "/frame", "/ws", "/healthz"):
                        self.assertEqual((await ask(path, Host="evil.com:8770"))[0], 403)
                    self.assertEqual((await ask("/api/status", Host="wall.example.com"))[0], 200)
                    async with c.get("/wall?id=abc&rssi=-50&heap=90000") as r:
                        await r.content.readexactly(10)
                        self.assertEqual((await ask("/alive?id=abc&rssi=-71&heap=80000&low=70000"))[0], 200); await ask("/alive?id=nobody&rssi=1"); await ask("/alive?id=abc&rssi=x")
                        self.assertEqual([(l["signal"], l["free"], l["low"]) for l in w.status()["walls"]], [(-71, 80000, 70000)])
                server.wall = old
            asyncio.run(run())

    def test_starts_over_when_no_picture_comes(self):
        code = "import threading,time\nfrom app import server\nclass W:\n  still=lambda s: 121\nserver.watch(W(), type('E',(),{'wait':lambda s,t: time.sleep(.01)})())"
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=20, cwd=os.path.join(os.path.dirname(__file__), ".."))
        self.assertEqual((r.returncode, r.stdout), (1, "no picture for 120 seconds, starting over\n"))

    def test_an_example_doesnt_cost_the_line_its_place(self):
        with tempfile.TemporaryDirectory() as d:
            w, go = self.wall(d, order=["home", "airport"], stay=10)
            w.state.airport = {"in": [{"title": "A", "when": "1:00P", "status": "LANDED"}], "out": [{"title": "B", "when": "1:00P", "status": "ON TIME", "gate": "GATE 1"}]}
            go(3); w.queue = samples.make("doorbell")
            self.assertEqual(go(9 + 7 + 10.5 + 14), [("doorbell", "", "s", 9), ("home", "", "l", 7), ("airport", "in", "l", 10.5), ("airport", "out", "l", 14)])
            w.settings["stay"] = 60; self.assertEqual([(s.seconds, round(s.data["every"], 1)) for s in w.screens("airport")], [(60, 6.7), (60, 7.5)])


class People(unittest.TestCase):
    def test_play_is_news_only_when_it_starts(self):
        with tempfile.TemporaryDirectory() as d:
            s = source(d, names={"u1": "Robin"}); s.cfg["tautulli"] = {"url": "", "key": ""}
            now = []
            async def get(url, **k): return {"response": {"data": {"sessions": now}}}
            s.get = get
            ep = {"session_key": "7", "rating_key": "1", "media_type": "episode", "user": "u1", "friendly_name": "u1", "grandparent_title": "The Bear", "title": "Fishes", "parent_media_index": "2", "media_index": "6",
                  "state": "playing", "view_offset": "60000", "duration": "1860000", "grandparent_guids": ["tvdb://42"]}
            s.state.titles = {("tv", "42"): "tv:9"}
            now[:] = [ep]; asyncio.run(s.plex()); self.assertEqual(s.state.alerts, [])          # was on before we looked
            self.assertEqual((s.state.sessions[0]["who"], s.state.sessions[0]["left"], s.state.sessions[0]["logo"]), ("Robin", 1800, "tv:9"))
            now[:] = []; asyncio.run(s.plex()); now[:] = [ep]; asyncio.run(s.plex()); asyncio.run(s.plex())
            self.assertEqual([a[0] for a in s.state.alerts], ["started"])

    def test_books(self):
        with tempfile.TemporaryDirectory() as d:
            s = source(d, names={"pat": "Pat"}); b, now = s.stories, time.time() * 1000
            self.assertEqual(asyncio.run(b.playing()), "no key yet"); self.assertEqual(b.asks, "key")
            b.key, on = "stories_x", []
            one = {"user": "pat", "userKey": "u1", "itemId": "a-1", "title": "Dune: Book One", "author": "Frank Herbert", "cover": "/api/listen/a-1/cover", "currentTime": 1000, "duration": 5000, "chapter": "Two", "playing": True, "updatedAt": now - 60000}
            async def ask(path, key=None, **q): return {"now": {"listening": on, "reading": [{"user": "sam", "userKey": "u2", "bookId": 5, "title": "Emma", "author": "Jane Austen", "fraction": .4, "cover": "http://elsewhere/x", "reading": True}]}}
            b.ask = ask
            on[:] = [one]; asyncio.run(b.playing()); self.assertEqual(s.state.alerts, [])
            p, r = s.state.sessions
            self.assertEqual((p["who"], p["logo"], round(p["left"], -1), r["who"], r["reading"], r["logo"]), ("Pat", "book:listen/a-1/cover", 3940, "sam", True, None))
            on[:] = [{**one, "itemId": "a-2"}]; asyncio.run(b.playing()); asyncio.run(b.playing()); self.assertEqual([(a[0], a[1]["who"]) for a in s.state.alerts], [("started", "Pat")])
            on[:] = [{**one, "playing": False, "updatedAt": now - 300000}]; asyncio.run(b.playing()); self.assertTrue(s.state.sessions[0]["paused"])
            on[:] = [{**one, "playing": False, "updatedAt": now - 3600000}]; asyncio.run(b.playing()); self.assertEqual(len(s.state.sessions), 1)
            on[:] = [one]; asyncio.run(b.playing()); self.assertEqual(len(s.state.alerts), 1)      # went on with it: no news

    def test_books_on_the_board(self):
        with tempfile.TemporaryDirectory() as d:
            s = source(d); b, now, day = s.stories, time.time() * 1000, datetime.date.today()
            b.key = "stories_x"
            wish = lambda n, status, **k: {"id": n, "status": status, "book": {"title": f"Book {n}: more"}, **k}
            said = {"requests": [wish("1", "downloading", progress=41.6, eta="0:10:00"), wish("2", "available", ebook={"status": "downloading"}), wish("3", "not_found"), wish("4", "not_found", upcoming=str(day + datetime.timedelta(days=3))),
                                 wish("5", "not_found", upcoming=str(day + datetime.timedelta(days=90))), wish("6", "pending"), wish("7", "downloading", stalled=True, progress=2)],
                    "ebooks": [wish("8", "done"), wish("9", "not_found")], "comics/wishes": [{"id": "c", "status": "searching", "progress": .5, "title": "Saga", "num": "49"}, {"id": "e", "status": "searching", "progress": 0, "title": "Old", "num": "1"}],
                    "shelf": {"items": [{"id": "z", "kind": "audio", "title": "New", "authors": ["A"], "added": now - 60000, "audio": {}, "cover": "/api/listen/z/cover?v=1"}, {"id": 7, "kind": "ebook", "title": "Older", "added": now - 90 * 3600e3, "ebook": {}}]}}
            async def ask(path, key=None, **q): return said[path]
            b.ask = ask
            self.assertEqual(asyncio.run(b.arrivals()), "5 on the way, 1 just in, 1 coming up")
            self.assertEqual([(r["title"], r["what"], r["status"], r.get("pct")) for r in s.state.rows["stories"]], [("Book 1", "Audiobook", "IN FLIGHT", 42), ("Book 2", "Ebook", "IN FLIGHT", None), ("Book 4", "Audiobook", "ON TIME", None), ("Book 6", "Audiobook", "STANDBY", None),
                             ("Book 7", "Audiobook", "HOLDING", 2), ("Saga", "Comic #49", "IN FLIGHT", 50), ("New", "Audiobook", "ARRIVED", None)])
            self.assertEqual((b.shelf[0]["author"], b.shelf[0]["logo"]), ("A", "book:listen/z/cover")); self.assertEqual([seconds(x) for x in ("0:10:00", "3m", "1h 2m", "", None)], [600, 180, 3720, 0, 0])
            self.assertEqual(s.state.alerts, [])                                # was there before we looked
            said["shelf"]["items"][:0] = [{"id": n, "kind": "ebook", "title": n, "added": now, "ebook": {}} for n in "xy"]
            asyncio.run(b.arrivals()); asyncio.run(b.arrivals()); self.assertEqual([(a[0], a[1]["title"]) for a in s.state.alerts], [("arrived", "x")])
            pic = lambda c: b.picture({"cover": c})["cover"]
            self.assertEqual([pic(c) for c in ("/api/listen/a/cover?v=1", "/api/admin/x", "https://m.media-amazon.com/images/I/61s-k+L._SL1024_.jpg", "https://evil.example/images/I/6._SL1_.jpg", None)], ["listen/a/cover", "", "https://m.media-amazon.com/images/I/61s-k+L._SL300_.jpg", "", ""])

    def test_one_card_for_each_show_movie_and_book(self):
        now = datetime.datetime.now().replace(hour=12, minute=0, second=0, microsecond=0).timestamp()
        ep = lambda n, rank, at, title="Show", **k: {"app": "sonarr", "id": n, "title": title, "season": 2, "episode": n, "name": f"Name {n}", "status": "?", "rank": rank, "at": now + at, **k}
        c = cards([ep(4, 1, -90), ep(5, 1, -80), ep(6, 1, -70), ep(8, 2, 3600), ep(9, 2, 8 * 86400), ep(1, 0, 5, "Other", pct=20), ep(2, 0, 9, "Other", pct=60), ep(3, 1, -10, "Third"), {"app": "radarr", "id": 1, "title": "Film", "what": "Movie · 2026", "status": "?", "rank": 2, "at": now + 60}])
        self.assertEqual([(x["title"], x["rank"], x["line"], x["pct"]) for x in c], [("Other", 0, "S2 E1-E2", 40), ("Third", 1, "S2 E3 · Name 3", None), ("Film", 2, "Movie · 2026", None), ("Show", 1, "S2 E4-E6", None), ("Show", 2, "S2 E8 · Name 8", None)])
        say = lambda status, at, **k: scenes._arrival({"status": status, "at": now + at, **k}, now)
        midnight = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).timestamp() - now
        self.assertEqual([say(*x)[0] for x in (("ARRIVED", -60), ("ARRIVED", -5 * 3600), ("ARRIVED", -86400), ("ON TIME", 9 * 3600), ("ON TIME", 86400 + 1800), ("ON TIME", midnight + 86400), ("DELAYED", midnight), ("DELAYED", midnight - 86400))] + [say("IN FLIGHT", 0, pct=7)[0]],
                         ["Just in", "New today", "New yesterday", "Tonight 9 PM", time.strftime("%a", time.localtime(now + 86400)) + " 12:30 PM", "Tomorrow", "Due today", "Due yesterday", "On its way 7%"])
        for days in range(2, 9):
            word = say("ON TIME", 86400 * days + 1800)[0]; self.assertLessEqual(scenes.width(word, scenes.SMALL), scenes.TOP - 14, word)

    def test_the_time_is_on_every_screen(self):
        with tempfile.TemporaryDirectory() as d:
            for name in samples.NAMES:
                for scene, data in samples.make(name):
                    if scene in ("home", "setup"): continue
                    corner = []
                    for now in (1798049400, 1798049460):       # one minute apart, at the same moment of the screen
                        c = Canvas(); scenes.draw(scene, c, 9.9, {**data, "now": now}, Logos(d)); corner.append(c.img.crop((scenes.TOP, 0, W, 13)))
                    self.assertNotEqual(corner[0].tobytes(), corner[1].tobytes(), name)

    def test_a_key_is_tried_before_it_is_kept(self):
        with tempfile.TemporaryDirectory() as d:
            b = source(d).stories
            async def ask(path, key=None, **q):
                if key.endswith("no"): raise aiohttp.ClientResponseError(None, (), status=403)
                return {}
            b.ask = ask
            self.assertIn("starts with", asyncio.run(b.connect("hello"))); self.assertIn("may not see", asyncio.run(b.connect("stories_" + "a" * 30 + "no"))); self.assertFalse(os.path.exists(b.path))
            self.assertIsNone(asyncio.run(b.connect(" stories_" + "a" * 40 + " "))); self.assertEqual(os.stat(b.path).st_mode & 0o777, 0o600); self.assertEqual(source(d).stories.asks, "")

    def test_followed_flight_and_pickup(self):
        with tempfile.TemporaryDirectory() as d:
            s, now = source(d), time.time()
            async def route(cs): return {"number": "DL9", "callsign": "DAL9", "airline": "Delta", "icao": "DAL", "from": LHR, "to": BOS}
            async def airline(i): return None
            async def get(url, **k): return {"ac": [{"lat": 45.5, "lon": -66.0, "alt_baro": 34000, "gs": 440, "r": "N1", "t": "A339"}]}
            s.route, s.airline, s.get = route, airline, get
            json.dump([{"id": "1", "who": "Sarah", "flight": "DL9", "date": str(datetime.date.today())}, {"who": "Old", "flight": "DL9", "date": "2020-01-01"}, {"who": "Bad"}], open(d + "/flights.json", "w"))
            asyncio.run(s.people()); self.assertEqual(len(s.state.people), 1)
            p = s.state.people[0]
            self.assertTrue(p["pickup"]); self.assertGreater(p["part"], .85); self.assertTrue(now + 1500 < p["lands"] < now + 3600)

    def test_flighty_database(self):
        with tempfile.TemporaryDirectory() as d:
            now = int(time.time()); c = sqlite3.connect(d + "/f.db")
            c.executescript("""create table Airport(id,iata,city,latitude,longitude,timeZoneIdentifier); create table Airline(id,iata); create table Profile(userId,firstName,fullName);
              create table UserFlight(flightId,userId,deleted); create table ConnectedFriendRelationship(senderUserId,receiverUserId,deleted);
              create table Flight(id,number,airlineId,departureAirportId,scheduledArrivalAirportId,equipmentTailNumber,isCancelled,departureGate,arrivalGate,arrivalBaggageBelt,deleted,
                departureScheduleGateOriginal,departureScheduleGateEstimated,departureScheduleGateActual,arrivalScheduleGateOriginal,arrivalScheduleGateEstimated,arrivalScheduleGateActual);
              insert into Airport values('b','JFK','New York',40.64,-73.78,'America/New_York'),('l','LHR','London',51.47,-0.46,'Europe/London'); insert into Airline values('d','DL');
              insert into Profile values('s','Sarah','Sarah Example'); insert into ConnectedFriendRelationship values('me','s',null),('t','me',null);
              insert into UserFlight values('1','me',null),('2','s',null),('3','s',1);""")
            f = "insert into Flight values(?,?,'d',?,?,'N1',0,'C21','7','2',null,?,?,?,?,?,null)"
            c.execute(f, ("1", "58", "b", "l", now + 7200, now + 9000, None, now + 30000, None)); c.execute(f, ("2", "59", "l", "b", now - 7200, None, now - 7000, now + 20000, now + 21800)); c.execute(f, ("3", "60", "l", "b", now, None, None, now, None)); c.commit()
            out = subprocess.run([sys.executable, "tools/flighty_sync.py", d + "/o.json", "--db", d + "/f.db"], capture_output=True, text=True); self.assertEqual(out.stdout, "2 flights, Flighty is open\n", out.stderr)
            a, b = json.load(open(d + "/o.json"))["flights"]
            self.assertEqual((a["who"], a["flight"], a["late"]), ("Sarah", "DL59", 30)); self.assertEqual((b["who"], b["flight"], b["late"], b["gate"], b["pickup"]), ("Me", "DL58", 30, "C21", False))

    def test_times(self):
        n = datetime.datetime(2026, 12, 23, 9, 0)
        self.assertEqual([when(n.replace(hour=16, minute=5), n), when(n.replace(hour=0), n), when(n + datetime.timedelta(days=1), n), when(n + datetime.timedelta(days=9), n)], ["4:05P", "12:00A", "THU", "JAN01"])


if __name__ == "__main__":
    unittest.main()
