"""What came to the house, what is on its way and what comes next: one card per show, movie or book."""
import datetime


def episodes(rows):
    """"S3 E4", "S3 E1-E4" or nothing."""
    n = sorted({(r["season"], r["episode"]) for r in rows if r.get("episode") is not None})
    if not n:
        return ""
    if len(n) == 1:
        return f"S{n[0][0]} E{n[0][1]}"
    if n[0][0] == n[-1][0] and n[-1][1] - n[0][1] == len(n) - 1:
        return f"S{n[0][0]} E{n[0][1]}-E{n[-1][1]}"
    return f"{len(n)} episodes"


def card(rows):
    r = rows[0]
    if r["rank"] == 0:
        r = max(rows, key=lambda r: r.get("pct") or 0)
    out = {k: r.get(k) for k in ("title", "status", "rank", "at", "logo", "cover", "author", "app")}
    if r["rank"] == 0 and len(rows) > 1 and any(x.get("pct") for x in rows):
        out["pct"] = round(sum(x.get("pct") or 0 for x in rows) / len(rows))
    else:
        out["pct"] = r.get("pct")
    many = len({x["id"] for x in rows}) > 1
    line = [episodes(rows) or r.get("what") or "", r.get("name") if not many else ""]
    return {**out, "id": f"{r['app']}:{r['title']}:{r['rank']}", "book": r["app"] == "stories", "line": " · ".join(x for x in line if x), "ids": [x["id"] for x in rows]}


def cards(rows):
    """Everything that is moving, then by turns what came (newest first) and what is next (soonest first)."""
    groups = {}
    for r in sorted(rows, key=lambda r: -r["at"] if r["rank"] == 1 else r["at"]):
        g = groups.setdefault((r["app"], r["title"], r["rank"]), [])
        day = lambda r: datetime.date.fromtimestamp(r["at"])
        if r["rank"] != 2 or not g or day(g[0]) == day(r):      # of what is next, only the first day
            g.append(r)
    all_ = [card(g) for g in groups.values()]
    moving, came, nxt = ([c for c in all_ if c["rank"] == k] for k in (0, 1, 2))
    came, nxt = came[:8], nxt[:5]
    mixed = [c for i in range(max(len(came), len(nxt))) for c in came[i:i + 1] + nxt[i:i + 1]]
    return moving[:6] + mixed
