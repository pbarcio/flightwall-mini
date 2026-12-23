"""Stories, a library app for audiobooks, ebooks and comics: who is listening or reading, and which books are on their way.
Without "stories": {"url": ...} in config.json this part is off and the page doesn't mention it.
It is asked with an API key made on its website and pasted on the wall's page; the key stays in stories.json, for our eyes only."""
import datetime
import json
import os
import re
import time

import aiohttp

from .times import seconds

PAUSED = 15 * 60        # how long a paused book stays on the wall
AGAIN = 2 * 3600        # going on with the same book within this time is no news
GOING = {"pending": "STANDBY", "searching": "BOARDING", "queued": "BOARDING", "downloading": "IN FLIGHT", "processing": "LANDING", "importing": "LANDING"}


class NoKey(Exception):
    """There is no key, or Stories doesn't take it."""


class Stories:
    def __init__(self, src):
        self.src, self.state, self.path = src, src.state, os.path.join(src.data, "stories.json")
        c = src.read("stories.json", {})
        self.url, self.key = c.get("url") or (src.cfg.get("stories") or {}).get("url"), c.get("key")
        self.asks = "" if self.key else "key" if self.url else "off"      # what is missing: "key" or "refused"
        self.before = None                         # who had what on at the last look
        self.told = {}
        self.shelf = []                            # the newest books, for the samples

    async def ask(self, path, key=None, **q):
        key = key or self.key
        if not key:
            raise NoKey("no key")
        async with self.src.http.get(f"{self.url}/api/v1/{path}", params=q, headers={"Authorization": f"Bearer {key}"}) as r:
            if r.status == 401:
                raise NoKey("refused")
            r.raise_for_status()
            return await r.json(content_type=None)

    async def connect(self, key):
        """Try a key, and keep it when it is good. Gives back what is wrong with it, or nothing."""
        key = str(key or "").strip()
        if not self.url:
            return "Put the address of Stories into config.json first."
        if not re.fullmatch(r"stories_[\w-]{20,100}", key):
            return "That isn't a Stories key. It starts with stories_ and is shown once, when it is made."
        try:
            await self.ask("requests", key, scope="mine")
            await self.ask("admin/activity", key, days=1)
        except NoKey:
            return "Stories doesn't know this key. Make a new one and paste it here."
        except aiohttp.ClientResponseError as e:
            if e.status != 403:
                return f"Stories answered with an error ({e.status}). Try again in a minute."
            return "This key may not see who is listening. Make one as an admin that may do “Everything you may do”."
        except (aiohttp.ClientError, TimeoutError):
            return "Stories didn't answer. Try again in a minute."
        fd = os.open(self.path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump({"url": self.url, "key": key}, f)
        os.replace(self.path + ".tmp", self.path)
        self.key, self.asks, self.before = key, "", None
        return None

    # ---- who has a book on ----

    async def playing(self):
        if not self.key:
            return "no key yet"
        try:
            d = (await self.ask("admin/activity", days=1))["now"]
        except NoKey:
            self.asks = "refused"
            raise
        self.asks = ""
        now, out, names = time.time(), [], self.src.settings["names"]
        having = set()
        for s in sorted(d.get("listening") or [], key=lambda s: -(s.get("updatedAt") or 0)):
            if s.get("userKey") in having:
                continue        # went over to another book: that one counts
            having.add(s.get("userKey"))
            seen, long = (s.get("updatedAt") or 0) / 1000, s.get("duration") or 0
            on = bool(s.get("playing"))
            if not on and now - seen > PAUSED:
                continue
            # its player says where it is every now and then; in between it goes on
            at = (s.get("currentTime") or 0) + (max(0, now - seen) if on else 0)
            out.append(self.book(s, s.get("itemId"), names, chapter=s.get("chapter") if s.get("chapters") != 1 else None, part=min(1, at / long) if long else 0, left=max(0, long - at) if long else None, paused=not on))
        for s in d.get("reading") or []:
            if s.get("reading"):
                out.append(self.book(s, s.get("bookId"), names, reading=True, part=s.get("fraction") or 0))
        keys = {s["key"] for s in out if not s.get("paused")}
        if self.before is not None and self.src.settings["show"]["started"]:
            for s in out:
                k = s["key"]
                if k in keys and k not in self.before and not s.get("reading") and now - self.told.get(k, 0) > AGAIN:
                    self.state.alert("started", s, 9)
        self.told = {**{k: at for k, at in self.told.items() if now - at < AGAIN}, **{k: now for k in keys}}
        self.before = keys
        self.state.on["stories"] = out
        return f"{len(out)} with a book on" if out else "nobody has a book on"

    @staticmethod
    def picture(b):
        """Where the cover is: in Stories, or at the shop as long as the book isn't here yet."""
        path = str(b.get("cover") or "")
        if re.match(r"/api/(listen|library|comics)/", path):
            path = path[5:].split("?")[0]
            return {"logo": f"book:{path}", "cover": path}
        shop = re.match(r"https://m\.media-amazon\.com/images/I/([\w+-]+)\.", path)
        return {"logo": f"book:{shop[1]}", "cover": f"https://m.media-amazon.com/images/I/{shop[1]}._SL300_.jpg"} if shop else {"logo": None, "cover": ""}

    @classmethod
    def book(cls, s, num, names, **more):
        who = s.get("user") or ""
        return {"key": f"book:{s.get('userKey')}:{num}", "book": True, "who": names.get(who) or who or "Someone", "title": s.get("title") or "", "author": s.get("author") or "",
                **cls.picture(s), **more}

    async def need_cover(self, d):
        """Fetch a cover just before it is shown; a new one after a week, in case it was changed."""
        key, path = d["logo"], d.get("cover")
        if self.key and path and (self.src.logos.has(key) is None or self.src.logos.age(key) > 7 * 86400):
            ours = not path.startswith("https:")
            async with self.src.http.get(f"{self.url}/api/v1/{path}" if ours else path, **({"params": {"w": "300"}, "headers": {"Authorization": f"Bearer {self.key}"}} if ours else {})) as r:
                if r.status in (200, 404):
                    self.src.logos.keep(key, await r.read() if r.status == 200 else None)

    # ---- books on their way ----

    async def arrivals(self):
        if not self.key:
            return "no key yet"
        now = datetime.datetime.now().astimezone()
        rows = []

        def row(num, b, what, at, status, rank, **kw):
            rows.append({"title": (b.get("title") or "").split(": ")[0], "author": ", ".join((b.get("authors") or [])[:2]), "what": what, "status": status, "rank": rank,
                         "at": (at or now).timestamp(), "id": num, "app": "stories", **self.picture(b), **kw})

        def going(num, b, what, status, pct=0, eta="", stuck=False):
            word = GOING.get(status)
            if not word:
                return
            if word == "IN FLIGHT":
                word = "HOLDING" if stuck else "LANDING" if pct >= 100 else word if pct or what == "Ebook" else "BOARDING"
            left = seconds(eta)
            row(num, b, what, now + datetime.timedelta(seconds=left) if left else None, word, 0, **({"pct": round(pct)} if pct else {}))

        for r in await self.ask("requests"):
            b = r.get("book") or {}
            going(r["id"], b, "Audiobook", r.get("status"), r.get("progress") or 0, r.get("eta"), r.get("stalled"))
            going(r["id"] + "-eb", b, "Ebook", (r.get("ebook") or {}).get("status"))
            if r.get("upcoming"):
                out = datetime.datetime.fromisoformat(r["upcoming"][:10]).astimezone()
                if (out.date() - now.date()).days <= 21:
                    row(r["id"], b, "Audiobook", out, "ON TIME", 2)
        for r in await self.ask("ebooks"):
            going(r["id"], r.get("book") or {}, "Ebook", r.get("status"))
        try:
            for w in await self.ask("comics/wishes", scope="all"):
                if w.get("status") == "searching" and w.get("progress"):
                    going(w["id"], {"title": w.get("title"), "cover": w.get("image")}, f"Comic #{w['num']}" if w.get("num") else "Comic", "downloading", 100 * w["progress"])
        except aiohttp.ClientResponseError as e:
            if e.status != 404:      # 404: this library has no comics
                raise
        items = (await self.ask("shelf", sort="added", limit=20)).get("items", [])
        self.shelf = [{k: v for k, v in self.book({**b, "author": ", ".join(b.get("authors") or [])}, b.get("id"), {}).items() if k in ("title", "author", "logo", "cover")} for b in items]
        for b in items:
            at = datetime.datetime.fromtimestamp((b.get("added") or 0) / 1000).astimezone()
            if 0 <= (now - at).total_seconds() < 36 * 3600:
                row(str(b["id"]), b, "Audio + ebook" if b.get("audio") and b.get("ebook") else "Ebook" if b.get("kind") == "ebook" else "Audiobook", at, "ARRIVED", 1)
        self.state.rows["stories"] = rows
        self.src.arrived("stories")
        n = [sum(r["rank"] == k for r in rows) for k in (0, 1, 2)]
        return f"{n[0]} on the way, {n[1]} just in, {n[2]} coming up"
