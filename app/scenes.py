"""Every screen the wall can show. A scene draws one picture for the moment t (seconds since it
came up) from a plain dict, so each one can be shown with live data or with samples."""
import math
import random
import time

import segno

from .cities import LAMP, own_house, picture as city_picture
from .draw import AMBER, BIG, DIM, FAINT, GOLD, GREEN, H, HUGE, LARGE, MEDIUM, MONO, RED, SEMI, SKY, SMALL, SMALL_LIGHT, SOFT, W, WHITE, bell, big_plane, far_santa, fit, house, open_book, plane, reindeer, sleigh, width, wrap
from .globe import R, globe, spot
from .moves import move
from .santa import HOME

TOP = W - width("12:59", SMALL) - 6     # how far the first line may go: the time is in the upper right corner of every screen
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def compass_word(deg):
    return COMPASS[int((deg + 22.5) % 360 // 45)]


def clock(at):
    s = time.strftime("%I:%M %p", time.localtime(at))
    return s.lstrip("0")


def span(seconds):
    m = max(0, round(seconds / 60))
    if m < 60:
        return f"{m} min"
    return f"{m // 60} h {m % 60} m" if m % 60 else f"{m // 60} h"


def ease(x):
    x = max(0, min(1, x))
    return 1 - (1 - x) ** 3


def blink(t, every=1.0):
    return t % every < every / 2


def _logo(c, d, logos, x, y, size):
    """The airline's logo, or a plane pointing the way it is heading."""
    img = logos.fit(d["logo"], size, size) if d.get("logo") else None
    c.picture(img or big_plane(SOFT, int(d.get("track") or 45) // 15 * 15, size - 2), x, y, size, size)
    return img is not None


def _look(d):
    """Where to look for a plane, in words only: everybody takes an arrow for the way it flies."""
    if d.get("bearing") is None:
        return None
    return "Right above you" if d["miles"] < 0.5 else f"Look {compass_word(d['bearing'])}, {d['miles']:.0f} mi away"


def _flies(c, y, d, color=AMBER, x=2, right=W - 1):
    """Last line for a plane: which way it flies and how high."""
    end = x
    if d.get("track") is not None:
        c.arrow(x + 4, y - 4, round(d["track"] / 45), color)
        end = x + 13 + c.text(x + 13, y, f"Flying {compass_word(d['track'])}", SMALL, color)
    if d.get("alt") is None:
        return
    text = f"{d['alt']:,} ft"
    left = right - width(text, SMALL_LIGHT)
    c.text(right, y, text, SMALL_LIGHT, SOFT, "r")
    climb = d.get("climb") or 0
    if abs(climb) > 250 and left - end > 8:
        cx, up = left - 5, 2 if climb > 0 else -2
        c.d.polygon([(cx - 2, y - 4 + up // 2), (cx + 2, y - 4 + up // 2), (cx, y - 4 - up // 2)], fill=GREEN if climb > 0 else AMBER)


def _route(c, x, y, d):
    a, b = d["from"]["code"], d["to"]["code"]
    size = MEDIUM if width(a, MEDIUM) + width(b, MEDIUM) + 17 <= W - x else SEMI
    w = c.text(x, y, a, size, WHITE)
    c.picture(plane(AMBER), x + w + 2, y - 10)
    c.text(x + w + 17, y, b, size, WHITE)


def _big(text, room, *names):
    """The largest of these fonts in which the text fits."""
    return next((n for n in names if width(text, n) <= room), names[-1])


# ---- planes -----------------------------------------------------------------------------------

def overhead(c, t, d, logos):
    has_logo = _logo(c, d, logos, 0, 1, 37)
    x, room = 40, W - 40
    num = d.get("number") or d.get("callsign") or d.get("reg") or ""
    c.text(x, 9, num, SMALL, SKY, room=TOP - x)
    name = d.get("type_name") or "Unknown plane"
    routed = d.get("from") and d.get("to")
    if routed:
        _route(c, x, 24, d)
        c.scroll(x, 36, room, name, SMALL_LIGHT, SOFT, t)
    else:
        c.scroll(x, 25, room, name, _big(name, room, MEDIUM, SEMI, SMALL), WHITE, t)
        if d.get("reg") and d["reg"] != num:
            c.text(x, 36, d["reg"], SMALL_LIGHT, SOFT)
    # one line for what there is to say, taking turns
    say = [(_look(d), AMBER)] if _look(d) else []
    if routed:
        say.append((f"{d['from']['city']} to {d['to']['city']}", WHITE))
    who = d.get("airline") or d.get("owner") or ("Military" if d.get("military") else None)
    if who and not (has_logo and routed):
        say.append((who, SOFT))
    if not routed and not who:
        say.append((f"{d['speed']} mph" if d.get("speed") else "Private flight", SOFT))
    k = int(t / 6) % len(say)
    c.moving = len(say) > 1
    c.scroll(2, 49, W - 4, say[k][0], SMALL_LIGHT, say[k][1], t % 6 if len(say) > 1 else t)
    _flies(c, 61, d)


def new_plane(c, t, d, logos):
    """A plane just came over: it flies in and pulls its screen along."""
    overhead(c, t, d, logos)
    if t < 1.5:
        c.moving = True
        x = int((W + 40) * t / 1.5) - 40
        if x + 16 < W:
            c.d.rectangle((max(0, x + 16), 0, W, H), fill=(0, 0, 0))
        c.picture(big_plane(AMBER, 90, 40), x, 12)


def friend_overhead(c, t, d, logos):
    """Someone you know is in the plane above the house."""
    c.frame(AMBER if blink(t, 0.8) or t > 4 else FAINT)
    c.moving = t < 4.2
    _logo(c, d, logos, 4, 15, 30)
    c.inset = 3
    c.text(5, 12, "LOOK UP!" if d.get("bearing") is None or d["miles"] < 0.5 else f"LOOK {compass_word(d['bearing'])}!", SMALL, AMBER)
    line = f"That's {d['who']}"
    c.scroll(38, 28, W - 42, line, _big(line, W - 42, MEDIUM, SEMI, SMALL), WHITE, t)
    c.scroll(38, 41, W - 42, " · ".join(s for s in (d.get("number"), f"{d['from']['city']} to {d['to']['city']}") if s), SMALL_LIGHT, SOFT, t)
    _flies(c, 57, d, x=5, right=W - 5)


def rare(c, t, d, logos):
    color = RED if d.get("squawk") in ("7500", "7600", "7700") else AMBER
    on = blink(t, 0.7) or t > 6
    c.moving = t < 6.2
    c.d.rectangle((0, 0, TOP + 2, 12), fill=color if on else FAINT)
    c.text(2, 10, d["why"], _big(d["why"], TOP - 2, SMALL, SMALL_LIGHT), (0, 0, 0) if on else color, room=TOP - 2)
    img = logos.fit(d["logo"], 32, 32) if d.get("logo") and not d.get("military") else None
    c.picture(img or big_plane(color, int(d.get("track") or 45) // 15 * 15, 32), 1, 15, 33, 33)
    name = d.get("type_name") or d.get("callsign") or "Unknown plane"
    c.scroll(38, 29, W - 39, name, _big(name, W - 39, MEDIUM, SEMI), WHITE, t)
    lines = [" · ".join(x for x in (d.get("airline") or d.get("owner"), d.get("number") or d.get("callsign")) if x)]
    if d.get("from") and d.get("to"):
        lines.append(f"{d['from']['city']} to {d['to']['city']}")
    if _look(d):
        lines.insert(1, _look(d))
    k = min(len(lines) - 1, int(t / 5))
    c.scroll(38, 42, W - 39, lines[k], SMALL_LIGHT, AMBER if lines[k] == _look(d) else SOFT, t - 5 * k)
    _flies(c, 61, d, color)


# ---- people's flights --------------------------------------------------------------------------

def tracked(c, t, d, logos):
    """One followed flight: who, the plane on its way, and when it lands."""
    now, part, status = d.get("now") or time.time(), d.get("part"), d.get("status")
    num = d.get("number") or ""
    room = TOP - width(num, SMALL_LIGHT) - 7
    x = 2 + c.text(2, 9, d["who"], _big(d["who"], room, SMALL, SMALL_LIGHT), WHITE, room=room) + 5
    c.text(x, 9, num, SMALL_LIGHT, SKY)
    # the way there
    a, b = d["from"]["code"], d["to"]["code"]
    x0 = 2 + c.text(2, 24, a, SMALL, AMBER) + 5
    x1 = W - 2 - c.text(W - 2, 24, b, SMALL, AMBER, "r") - 5
    p = 1 if status == "landed" else part or 0
    for i in range(x0, x1, 4):
        c.d.rectangle((i, 20, i + 1, 20), fill=GREEN if (i - x0) / (x1 - x0) < p else DIM)
    c.picture(plane(WHITE), int(x0 + (x1 - x0 - 13) * p), 15)
    # when
    if status == "cancelled":
        big, small, color = "Cancelled", "", RED
    elif status == "landed":
        big, small, color = "Landed", f"at {clock(d['lands'])}" if d.get("lands") else "", GREEN
    elif part is not None:
        big, small, color = (clock(d["lands"]), f"lands in {span(d['lands'] - now)}", WHITE) if d.get("lands") else ("In the air", "", GREEN)
    elif d.get("departs"):
        away = d["departs"] - now
        big, color = clock(d["departs"]), WHITE
        small = f"leaves in {span(away)}" if away < 86400 else time.strftime("leaves %a, %b %-d", time.localtime(d["departs"]))
    else:
        big, small, color = (d.get("day") or "Soon").capitalize(), "", WHITE
    img = logos.fit(d["logo"], 28, 26) if d.get("logo") else None
    x = 34 if img else 2
    c.picture(img, 1, 27, 29, 26)
    c.text(x, 41, big, _big(big, W - x - 2, BIG, MEDIUM), color)
    c.text(x, 51, small, SMALL_LIGHT, SOFT, room=W - x)
    # last line: what matters now, one thing after the other when it doesn't fit
    there, notes = part is not None or status == "landed", []
    if (d.get("late") or 0) >= 10:
        notes.append((f"{round(d['late'])} min late", RED))
    elif d.get("departs") and not there and status != "cancelled":
        notes.append(("on time", GREEN))
    if d.get("to_gate" if there else "gate"):
        notes.append((f"gate {d['to_gate' if there else 'gate']}", AMBER))
    if there and d.get("belt"):
        notes.append((f"bags at {d['belt']}", AMBER))
    if part is not None and d.get("alt"):
        notes.append((f"{d['alt']:,} ft", SOFT))
    pages, line, w = [], [], 0
    for n in notes or [(f"{d['from']['city']} to {d['to']['city']}", SOFT)]:
        if line and w + width(n[0], SMALL) > W - 4:
            pages.append(line)
            line, w = [], 0
        line.append(n)
        w += width(n[0], SMALL) + 8
    pages.append(line)
    c.moving = len(pages) > 1
    x = 2
    for text, color in pages[int(t / 3.5) % len(pages)]:
        x += c.text(x, 62, text, SMALL, color, room=W - 4) + 8


def pickup(c, t, d, logos):
    """The last hour before someone lands at the home airport."""
    leave = (d["leave_at"] - (d.get("now") or time.time())) / 60
    color = GREEN if leave > 10 else AMBER if leave > 0 else RED
    c.d.rectangle((0, 0, 2, H), fill=color)
    c.text(7, 9, f"Pick up {d['who']}", SMALL, color, room=TOP - 7)
    if leave > 0:
        big = f"Leave in {span(leave * 60)}"
    else:
        big = "Leave now" if blink(t, 1.2) or t > 8 else ""
        c.moving = t < 8.2
    c.text(7, 27, big, _big(big, W - 9, LARGE, BIG, MEDIUM, SEMI, SMALL), WHITE, room=W - 8)
    c.text(7, 40, ("landed " if d.get("status") == "landed" else "lands ") + clock(d["lands"]), SMALL, SOFT)
    bits = [f"gate {d['to_gate']}"] if d.get("to_gate") else []
    if d.get("belt"):
        bits.append(f"bags at {d['belt']}")
    if (d.get("late") or 0) >= 10:
        bits.append(f"{round(d['late'])} min late")
    c.scroll(7, 51, W - 9, " · ".join(bits) or f"from {d['from']['city']}", SMALL_LIGHT, SOFT, t)
    part = 1 if d.get("status") == "landed" else d.get("part") or 0
    c.bar(58, part, color, 2, 7, W - 2)
    c.picture(plane(WHITE), int(7 + (W - 22) * part), 53)


# ---- what's playing ----------------------------------------------------------------------------

def _episode(d):
    if d.get("season") is not None and d.get("episode") is not None:
        return f"S{d['season']} E{d['episode']}"
    return str(d["year"]) if d.get("year") else ""


def _title(c, d, logos, y, h, t, part=1.0):
    """The show's own logo, or its name in the largest letters that fit, on two lines if need be."""
    img = logos.fit(d["logo"], W - 6, h) if d.get("logo") else None
    if img:
        c.picture(img, 0, y, W, h, part=part)
        return
    words = d["title"].split()
    size = _big(d["title"], W - 6, HUGE if h > 30 else LARGE, LARGE, BIG, MEDIUM)
    if width(d["title"], size) <= W - 6:
        c.text(W // 2, y + h // 2 + {HUGE: 12, LARGE: 9, BIG: 7}.get(size, 6), d["title"], size, WHITE, "c")
    else:
        cuts = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
        two = min(cuts, key=lambda s: max(width(s[0], MEDIUM), width(s[1], MEDIUM)), default=None)
        if two and h >= 28 and max(width(s, MEDIUM) for s in two) <= W - 4:
            c.text(W // 2, y + h // 2 - 2, two[0], MEDIUM, WHITE, "c")
            c.text(W // 2, y + h // 2 + 13, two[1], MEDIUM, WHITE, "c")
        else:
            c.scroll(3, y + h // 2 + 6, W - 6, d["title"], MEDIUM, WHITE, t)
    if part < 1:
        c.d.rectangle((int(W * part), y, W, y + h), fill=(0, 0, 0))


def _cover(c, d, logos, x, y, h):
    """The book's cover (audiobooks have square ones), or an open book. Gives back how wide it is."""
    img = logos.cover(d["logo"], h, h) if d.get("logo") else None
    if img:
        c.picture(img, x, y, img.width, h)
        return img.width
    c.picture(open_book(), x, y, 28, h)
    return 28


def _book_title(c, x, y, title, most, *sizes):
    """The title on a few lines, in the largest letters it fits in. Gives back where the next line goes."""
    short = title.split(": ")[0]
    room = W - x
    for size in sizes:
        lines = wrap(short, size, room, most)
        if " ".join(lines) == " ".join(short.split()):
            break
    step = {MEDIUM: 14, SEMI: 13}.get(size, 10)
    for i, line in enumerate(lines):
        c.text(x, y + step * i, line, size, WHITE)
    return y + step * len(lines)


def started(c, t, d, logos):
    """Someone pressed play: the title takes over the wall for a moment."""
    c.moving = t < 1.1
    c.d.polygon([(2, 2), (2, 10), (8, 6)], fill=GOLD)
    line = f"{d['who']} pressed play"
    size = _big(line, TOP - 13, SMALL, SMALL_LIGHT)
    fits = width(line, size) <= TOP - 13
    c.text(13, 9, line if fits else d["who"], size if fits else SMALL, GOLD, room=TOP - 13)
    if d.get("book"):
        x = _cover(c, d, logos, 1, 15 + round(49 * (1 - ease(t / 0.8))), 48) + 5
        y = _book_title(c, x, 25, d["title"], 3, SEMI, SMALL)
        c.scroll(x, min(62, y), W - x, d.get("author") or "", SMALL_LIGHT, SOFT, t)
        return
    _title(c, d, logos, 14, 35, t, ease(t / 0.9))
    line = " · ".join(s for s in (_episode(d), d.get("name")) if s)
    if width(line, SMALL_LIGHT) <= W - 4:
        c.text(W // 2, 61, line, SMALL_LIGHT, SOFT, "c")
    else:
        c.scroll(2, 61, W - 4, line, SMALL_LIGHT, SOFT, t)


def _book_on(c, t, d, logos):
    tall = 40 if d.get("chapter") else 50
    x = _cover(c, d, logos, 0, 0, tall) + 4
    c.text(x, 9, d["who"], SMALL, GOLD, room=TOP - x)
    y = _book_title(c, x, 20, d["title"], 2 if tall < 50 else 3, SMALL)
    if y <= tall:
        c.scroll(x, y, W - x, d.get("author") or "", SMALL_LIGHT, SOFT, t)
    part = d.get("part") or 0
    if d.get("chapter"):
        c.scroll(1, 50, W - 2, d["chapter"], SMALL_LIGHT, SOFT, t)
    if d.get("paused"):
        c.d.rectangle((2, 52, 4, 59), fill=AMBER)
        c.d.rectangle((7, 52, 9, 59), fill=AMBER)
        c.text(14, 60, "paused", SMALL, AMBER)
    else:
        c.text(1, 60, "reading" if d.get("reading") else f"{span(d['left'])} left" if d.get("left") is not None else "listening", SMALL, WHITE)
    c.text(W - 1, 60, f"{int(part * 100)}%", SMALL, SKY, "r")
    c.bar(H - 2, part, GOLD, 2)


def playing(c, t, d, logos):
    """The quiet version, for while it plays."""
    if d.get("book"):
        return _book_on(c, t, d, logos)
    c.text(2, 9, d["who"], SMALL, GOLD, room=TOP - 2)
    _title(c, d, logos, 12, 26, t)
    c.scroll(2, 48, W - 4, " · ".join(x for x in (_episode(d), d.get("name") or d.get("player")) if x), SMALL_LIGHT, SOFT, t)
    if d.get("paused"):
        c.d.rectangle((2, 51, 4, 58), fill=AMBER)
        c.d.rectangle((7, 51, 9, 58), fill=AMBER)
        c.text(14, 59, "paused", SMALL, AMBER)
    elif d.get("left") is not None:
        c.text(2, 59, f"{span(d['left'])} left", SMALL, WHITE)
        c.text(W - 2, 59, clock((d.get("now") or time.time()) + d["left"]), SMALL_LIGHT, DIM, "r")
    c.bar(H - 2, d.get("part") or 0, GOLD, 2)


# ---- arrivals, at the airport and at home ---------------------------------------------------------------------

STATUS = {"LANDING": SKY, "ON TIME": WHITE, "DELAYED": RED, "IN FLIGHT": SKY,
          "LANDED": GREEN, "DEPARTED": GREEN, "TAXIING": AMBER, "LEAVING": AMBER, "CANCELLED": RED}
FLAPS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def _flap(text, t, row):
    """Letters that rattle into place, one after the other, like the old boards."""
    done = int(max(0, t - 0.1 * row) * 22)
    if done >= len(text):
        return text
    rnd = random.Random(int(t * 10) * 97 + row)
    return "".join(ch if i < done or ch == " " else rnd.choice(FLAPS) for i, ch in enumerate(text))


def _rows(c, t, rows, pages, every):
    """Five lines: the names stand still on the left, the right side flips from one thing to the next."""
    page, since = int(t / every) % len(pages), t % every
    c.moving = since < 1.4 or t < 1.4
    for i, r in enumerate(rows[:5]):
        y = 20 + i * 10
        right, color = pages[page](r)
        title = r["title"].upper()
        room = (W - 2 - 5 * 8 - 5) // 5     # the same place for every page, so the titles stand still
        if len(title) > room:
            whole = title[:room + 1].rsplit(" ", 1)[0]      # rather stop at a word than in the middle of one
            title = (whole if len(whole) >= 8 else title[:room]).rstrip(" :-,&/")
        c.text(1, y, _flap(title, t, i), MONO, WHITE)
        c.text(W - 1, y, _flap((right or "")[:9], since, i), MONO, color, "r")


def _day(at, now):
    """("Tonight", "9:00 PM"), ("Friday", "9:00 PM"), ("Jan 9", "")"""
    day, days = time.localtime(at), round((time.mktime(time.localtime(at)[:3] + (12, 0, 0, 0, 0, -1)) - time.mktime(time.localtime(now)[:3] + (12, 0, 0, 0, 0, -1))) / 86400)
    hour = clock(at) if day.tm_hour or day.tm_min else ""       # midnight: only the day is known
    if days == 0:
        return "Tonight" if day.tm_hour >= 17 else "Today", hour
    if days in (1, -1):
        return "Tomorrow" if days > 0 else "Yesterday", hour
    return (time.strftime("%A", day), hour) if -7 < days < 7 else (time.strftime("%b %-d", day), "")


def _arrival(d, now):
    """What to say about it: the headline and its colour."""
    day, hour = _day(d["at"], now)
    today = day in ("Today", "Tonight")
    if d["status"] == "ARRIVED":
        return ("Just in" if now - d["at"] < 3 * 3600 else f"New {'today' if today else day if day[-1].isdigit() else day.lower()}"), GREEN
    if d["status"] == "ON TIME":
        hour = hour.replace(":00", "")
        if hour and not today and (day != "Tomorrow" or ":" in hour):
            day = time.strftime("%a", time.localtime(d["at"]))      # the whole word leaves no room for the hour
        return f"{day} {hour}".strip(), AMBER
    if d["status"] == "DELAYED":
        return f"Due {hour if today and hour else day if day[-1].isdigit() else day.lower()}", RED
    word, color = {"IN FLIGHT": ("On its way", SKY), "LANDING": ("Almost here", GREEN), "HOLDING": ("Stuck", RED), "STANDBY": ("Asked for", AMBER)}.get(d["status"], ("Starting", SKY))
    return word + (f" {d['pct']}%" if d.get("pct") is not None and d["status"] in ("IN FLIGHT", "HOLDING") else ""), color


def board(c, t, d, logos):
    """Arrivals at home, one thing at a time: a show, movie or book that came, is on its way, or comes next."""
    word, color = _arrival(d, d.get("now") or time.time())
    c.picture(house(color), 1, 0)
    c.text(14, 9, word, _big(word, TOP - 14, SMALL, SMALL_LIGHT), color, room=TOP - 14)
    moving = d["status"] in ("IN FLIGHT", "LANDING", "HOLDING") and d.get("pct") is not None
    line = d.get("line") or ""
    if d.get("book"):
        x = _cover(c, d, logos, 0, 14, 38 if moving else 50) + 5
        y = _book_title(c, x, 24, d["title"], 2 if moving else 3, *(() if moving else (SEMI,)), SMALL)
        if d.get("author"):
            c.scroll(x, y, W - x, d["author"], SMALL_LIGHT, SOFT, t)
            y += 10
        if y <= (52 if moving else 63):
            c.scroll(x, max(y, 0 if moving else 62), W - x, line, SMALL_LIGHT, SOFT if moving else color, t)
    else:
        _title(c, d, logos, 14, 25 if moving else 34, t)
        base = 50 if moving else 60
        if width(line, SMALL_LIGHT) <= W - 4:
            c.text(W // 2, base, line, SMALL_LIGHT, SOFT, "c")
        else:
            c.scroll(2, base, W - 4, line, SMALL_LIGHT, SOFT, t)
    if moving:
        part = max(0, min(1, (d["pct"] if d["status"] != "LANDING" else 100) / 100)) * ease(t / 1.2)
        c.moving = t < 1.4
        c.bar(59, part, color, 2)
        c.picture(plane(WHITE), int((W - 13) * part), 54)


def arrived(c, t, d, logos):
    """The same, the moment it comes in: the house blinks."""
    board(c, t, d, logos)
    if t < 3 and not blink(t, 0.6):
        c.d.rectangle((0, 0, 12, 11), fill=(0, 0, 0))
    c.moving = c.moving or t < 3.2


def airport(c, t, d, logos):
    """The board in the hall of the airport."""
    into = d["side"] == "in"
    c.d.rectangle((0, 0, W, 11), fill=(0, 40, 120))
    x = 2 + c.text(2, 9, d.get("code") or "", SMALL, AMBER) + 4
    name = "ARRIVALS" if into else "DEPARTURES"
    c.text(x, 9, name, _big(name, TOP - x, SMALL, MONO), WHITE)
    c.corner = (0, 40, 120)
    color = lambda r: STATUS.get(r["status"], WHITE)
    pages = [lambda r: (r.get("soon") or r["when"], AMBER), lambda r: (r["status"], color(r)), lambda r: (r.get("flight"), SKY)]
    if not into and any(r.get("gate") for r in d["rows"]):
        pages.append(lambda r: (r.get("gate"), AMBER))
    _rows(c, t, d["rows"], pages, d.get("every") or 3.7)


# ---- small things ---------------------------------------------------------------------------------

def doorbell(c, t, d, logos):
    c.moving = t < 5
    swing = round(math.sin(t * 18) * 3 * max(0, 1 - t / 5))
    c.frame(AMBER if blink(t, 0.6) or t > 5 else FAINT, 2)
    c.inset = 4
    c.picture(bell(), 6 + swing, 8)
    c.text(59, 35, "Front", LARGE, WHITE)
    c.text(59, 55, "door", LARGE, WHITE)


def _around(p, x0=20, x1=108, y0=10, y1=52):
    """The way around the screen: along the top to the right, down, and back along the bottom. Where one is after p dots, and
    whether that is towards the left. Before the start he is still coming in from the left."""
    r = (y1 - y0) / 2
    side, bend = x1 - x0, math.pi * r
    if p < side:
        return x0 + p, y0, False
    p = (p - side) % (2 * (side + bend))
    if p < bend:
        a = p / r
        return x1 + math.sin(a) * r, y0 + r - math.cos(a) * r, a > math.pi / 2
    if p < bend + side:
        return x1 - (p - bend), y1, True
    if p < 2 * bend + side:
        a = (p - bend - side) / r
        return x0 - math.sin(a) * r, y1 - r + math.cos(a) * r, a < math.pi / 2
    return x0 + p - 2 * bend - side, y0, False


def _snow(c, t, flakes, bright):
    """Snow that never lands in the same place twice in a row; the near flakes are brighter and faster."""
    for i in range(flakes):
        rnd = random.Random(i)
        near = rnd.choice((0.45, 0.7, 1))
        y = (rnd.uniform(0, H) + t * (7 + 11 * near)) % H
        x = (rnd.uniform(0, W) + math.sin(t * rnd.uniform(0.5, 1.4) + i) * 4) % W
        v = int(bright * near)
        c.d.point((x, y), fill=(v, v, v))
        if near == 1 and i % 2:
            c.d.rectangle((x, y, x + 1, y + 1), fill=(v, v, v))


BULBS = ((255, 35, 35), (40, 215, 70), (60, 120, 255), (255, 180, 30), (235, 70, 200))
WIRE = (26, 105, 52)


def _bulb(i, t):
    """The color of the bulb: they light up one after the other, and are never quite dark."""
    v = 1 if (i + int(t * 3)) % 3 else 0.35
    return tuple(int(n * v) for n in BULBS[i % len(BULBS)]), v == 1


def _merry(c, x, y, text, name, t, anchor="l", room=W):
    """Letters in green and red, one after the other. Once a second they change places."""
    text = fit(text, name, room)
    x, i = x - width(text, name) // 2 if anchor == "c" else x, int(t)
    for n, letter in enumerate(text):
        if letter != " ":
            c.text(x + width(text[:n] + letter, name) - width(letter, name), y, letter, name, (GREEN, RED)[i % 2])
            i += 1


def _lights(c, t, way, count=8, step=8):
    """A string of Christmas lights that he pulls behind him. `way(gap)` is the place that far behind the sleigh."""
    def at(gap):
        x, y = way(gap)
        return x, y + 2 + min(1, gap / 20) * (math.sin(t * 5 - gap * 0.13) * 2 + 1.5 * abs(math.sin(math.pi * gap / step)))      # it waves, and hangs a little between the bulbs
    c.d.line([at(g) for g in range(0, count * step + 1)], fill=WIRE)
    for i in range(count):
        x, y = at((i + 1) * step)
        x, y = round(x), round(y)
        color, on = _bulb(i, t)
        if on:                                                # a little shine around it, only where it is dark
            for dx, dy in ((-2, 2), (-2, 3), (2, 2), (2, 3), (-1, 4), (1, 4), (0, 5)):
                if 0 <= x + dx < W and 0 <= y + dy < H and max(c.img.getpixel((x + dx, y + dy))) < 30:
                    c.d.point((x + dx, y + dy), fill=tuple(n // 4 for n in color))
        c.d.rectangle((x - 1, y + 2, x + 1, y + 3), fill=color)
        c.d.point((x, y + 4), fill=color)
        c.d.point((x, y + 1), fill=(150, 150, 110))
        if on:
            c.d.point((x - 1, y + 2), fill=(255, 255, 255))


def _team(c, t, lights):
    """Rudolph first, two more behind him and then the sleigh, each on the same way around the screen."""
    head = t * 44 - 6
    spots = [(*_around(head - gap), k) for k, gap in enumerate((0, 14, 28, 47))]
    bob = lambda k: math.sin(t * 5 - k * 0.9) * 1.2
    if lights:
        _lights(c, t, lambda gap: _around(head - 57 - gap)[:2])
    # the glitter he leaves behind
    for i in range(0 if lights else 16):
        rnd = random.Random(i)
        age = (t * 0.9 + i / 16) % 1
        x, y, _ = _around(head - 56 - age * 34)
        v = 1 - age
        c.d.point((x + rnd.uniform(-2, 2), y + 3 + rnd.uniform(-4, 4) + age * 4), fill=tuple(int(n * v) for n in rnd.choice(((255, 200, 60), (255, 255, 255), (255, 120, 60)))))
    c.d.line([(x, y + bob(k)) for x, y, _, k in spots], fill=(150, 105, 40))
    for x, y, left, k in reversed(spots):
        img = sleigh(left) if k == 3 else reindeer(int(t * 6 + k) % 2, left=left, **({"nose": (255, 30, 30)} if k == 0 else {}))
        px, py = round(x - img.width / 2), round(y + bob(k) - img.height / 2)
        if k == 0:
            # the nose lights the way
            nx, ny, glow = px + (0.5 if left else img.width - 1.5), py + 4.5, 0.55 + 0.45 * math.sin(t * 7)
            for r, red in ((4.5, 45), (3, 95)):
                c.d.ellipse((nx - r, ny - r, nx + r, ny + r), fill=(int(red * glow), 0, 0))
        c.picture(img, px, py)


def _santa_globe(c, t, d):
    """The earth rolls under him: first his whole trip up to now, then where he is."""
    now, trip, cx, cy = d.get("now") or time.time(), 9.0, 28, 37
    way = []                                                  # his longitudes go on westward instead of jumping at 180
    for lat, lon in [*d["trail"][1:], d["spot"], *([d["next"]] if d["next"] else [])]:
        way.append((lat, lon + round((way[-1][1] - lon) / 360) * 360 if way else lon))
    n = len(d["trail"]) - 1                                   # way[n] is where he is, before that every stop so far
    (lat0, lon0), (lat1, lon1) = way[0], way[n]
    p = min(1, t / trip) if n > 1 else 1
    p = p * p * (3 - 2 * p)
    front = lon0 + (lon1 - lon0) * p + (5 * math.sin((t - trip) * 0.7) if p == 1 and t > trip else 0)
    lat = lat0 + (lat1 - lat0) * p + 22 * math.sin(p * 9) * 4 * p * (1 - p)      # up and down a little, as on his way
    for i in range(26):
        rnd = random.Random(i)
        v = int(70 + 60 * math.sin(t * rnd.uniform(1, 3) + i))
        c.d.point((rnd.randrange(59), rnd.randrange(H)), fill=(v, v, v))
    ball, edge = globe(front)
    c.img.paste(ball, (cx - R, cy - R), edge)
    _snow(c, t, 70, 215)                                      # yes, in space too

    def dot(la, lo, color, high=1.0):
        x, y, seen = spot(la, lo, front, high)
        if seen:
            c.d.point((round(cx + x), round(cy + y)), fill=color)
        return seen
    been = 0
    for la, lo in way[:n]:
        if p == 1 or lo > front - 1:
            been += 1
            new = max(0, 1 - (lo - front) / 25) if p < 1 else 0
            dot(la, lo, tuple(int(a + (b - a) * new) for a, b in zip((235, 165, 45), (255, 255, 255))))
    if not d["here"]:
        x, y, seen = spot(*d["home"], front)
        if seen:
            color = GREEN if d["been"] and p == 1 else RED if blink(t, 1.2) else (120, 20, 20)
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                c.d.point((round(cx + x) + dx, round(cy + y) + dy), fill=color)
    ahead = -1
    if p == 1:
        lat, ahead = lat1, (way[n + 1][1] - lon1 if d["next"] else -1)
    here = lon1 if p == 1 else front
    # what he pulls behind him, around the bend of the earth
    lights, side = d.get("lights", True), -1 if ahead > 0 else 1
    for k in range(3, 24 if lights else 0):
        dot(lat + math.sin(t * 4 - k * 0.6) * 1.5, here + side * k * 3, _bulb(k // 2, t)[0] if k % 2 else WIRE, 1.1)
    for k in range(1, 0 if lights else 22):
        fade = (1 - k / 22) * (1 if p < 1 else max(0, 1 - (t - trip) / 2))
        if fade > 0.05:
            rnd = random.Random(k * 7 + int(t * 8))
            dot(lat + rnd.uniform(-3, 3), here + k * 3.4, tuple(int(v * fade) for v in rnd.choice(((255, 200, 60), (255, 255, 255), (255, 130, 60)))), 1.12)
    x, y, _ = spot(max(-60, min(78, lat)), here, front, 1.0)
    x, y = cx + x, cy + y
    if p == 1:
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            c.d.point((round(x) + dx, round(y) + dy), fill=RED if blink(t, 0.8) else WHITE)
    team = far_santa(int(t * 3) % 2 == 0, ahead <= 0)
    c.picture(team, max(0, round(x) - team.width // 2), max(11, round(y + math.sin(t * 4) * 0.7) - team.height - 2))

    left, room = 61, W - 62

    def calm(x, y, text, font):                               # no snow right at the letters
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            c.text(x + dx, y + dy, text, font, (0, 0, 0), room=room)
    if p < 1:
        for y, text, font, color in ((40, str(max(1, been)), LARGE, WHITE), (52, "stop so far" if been < 2 else "stops so far", SMALL_LIGHT, SOFT)):
            calm(left, y, text, font)
            c.text(left, y, text, font, color, room=room)
    else:
        place = ("Santa is", "here!", GREEN) if d["here"] else ("Santa is", "getting ready", WHITE) if d["phase"] == "ready" else ("Santa is", "home again", WHITE) if d["phase"] == "done" \
            else ("On to", cap(d["to"]["city"]), WHITE) if d["phase"] == "flying" else ("Now in", cap(d["at"]["city"]), WHITE)
        when = ("Now", "look up!", AMBER) if d["here"] else ("He leaves in", span(d["leaves"] - now), AMBER) if d["phase"] == "ready" else ("He was here", f"at {clock(d['comes'])}", GREEN) if d["been"] \
            else ("Here in", span(d["comes"] - now), AMBER)
        for y, (small, big, color) in ((22, place), (46, when)):
            calm(left, y, small, SMALL_LIGHT)
            c.text(left, y, small, SMALL_LIGHT, SOFT, room=room)
            font = _big(big, room, SMALL, SMALL_LIGHT)
            calm(left, y + 11, big, font) if width(big, font) <= room else None
            if color == AMBER:
                _merry(c, left, y + 11, big, font, t, room=room)
            else:
                c.scroll(left, y + 11, room, big, font, color, t - trip)
    c.text(W - 1, 9, clock(now)[:-3], SMALL, WHITE, "r")


def cap(s):
    return s[:1].upper() + s[1:]


def _gift(c, x, y, i, falls):
    """A present, on a small parachute while it falls."""
    box, tape = (((215, 35, 35), (255, 255, 255)), ((40, 140, 60), (245, 175, 40)), ((50, 110, 210), (255, 255, 255)), ((245, 175, 40), (215, 35, 35)))[i % 4]
    if falls:
        c.d.pieslice((x - 5, y - 13, x + 5, y - 3), 180, 360, fill=(235, 235, 240))
        c.d.line((x - 5, y - 8, x - 1, y - 3), fill=SOFT)
        c.d.line((x + 5, y - 8, x + 1, y - 3), fill=SOFT)
    c.d.rectangle((x - 3, y - 2, x + 3, y + 3), fill=box)
    c.d.line((x, y - 2, x, y + 3), fill=tape)
    c.d.point(((x - 1, y - 3), (x + 1, y - 3)), fill=tape)


def _santa_city(c, t, d):
    """He comes into a city: far away behind it, then close by in front of it, and presents fall. On Christmas morning he is gone: your house with its lights."""
    t -= 1                                                     # when the snow between the screens is nearly down
    morning = d["view"] == "morning"
    city = HOME if morning else d["at"]["city"]
    sea = city == HOME and bool(d.get("lighthouse"))
    img, _, snow = city_picture(HOME + " by the sea" if sea else city)
    house = city == HOME and (morning and d.get("morning") or d.get("house"))
    own = house and own_house(*house, sea)
    if own:
        at = t % sum(s for _, s in own)
        for img, seconds in own:
            at -= seconds
            if at < 0:
                break
    for i in range(30):
        rnd = random.Random(i)
        v = int(80 + 60 * math.sin(t * rnd.uniform(1, 3) + i))
        c.d.point((rnd.randrange(W), rnd.randrange(12, 50)), fill=(v, v, v))
    if 0 < t < 4.6 and not morning:
        x = 134 - t * 36
        c.picture(far_santa(int(t * 3) % 2 == 0, True), round(x), round(20 + math.sin(t * 1.4) * 5))
        for k in range(17, 45 if d.get("lights", True) else 0):
            c.d.point((round(x) + k, round(25 + math.sin((t - k * 0.028) * 1.4) * 5 + math.sin(t * 5 - k * 0.3))), fill=_bulb(k // 3, t)[0] if k % 3 == 0 else WIRE)
        for k in range(1, 0 if d.get("lights", True) else 9):
            c.d.point((round(x) + 17 + k * 2, round(23 + math.sin((t - k * 0.06) * 1.4) * 5 + (k * 7 % 3) - 1)), fill=tuple(v // k for v in GOLD))
    if sea:                                                    # the light goes round: to the left, to us, to the right, away
        turn = t * 1.7
        for k in range(1, 116):
            x, wide = LAMP[0] + round(k * math.cos(turn)), 1 + k * 0.09
            v = (1 - k / 116) * abs(math.cos(turn))
            c.d.line((x, LAMP[1] - wide, x, LAMP[1] + wide), fill=(int(120 * v), int(100 * v), int(40 * v)))
    c.img.paste(img, (0, 0), img.getchannel("A"))
    move(city, c.d, t)
    if sea and math.sin(turn) > 0.8:
        r = 1 + (math.sin(turn) - 0.8) * 20
        c.d.ellipse((LAMP[0] - r, LAMP[1] + 1 - r, LAMP[0] + r, LAMP[1] + 1 + r), fill=(255, 235, 170))
    if snow:
        _snow(c, t, 45, 200)
    if morning:
        for i in range(0 if own else 17):                      # the lights on our roof
            c.d.point((33 - 12 * sea + i * 4, 38), fill=_bulb(i, t)[0] if (i + int(t * 2)) % 2 else (40, 40, 40))
        _merry(c, 2, 9, "Merry Christmas!", _big("Merry Christmas!", TOP - 2, SMALL, SMALL_LIGHT), t, room=TOP - 2)
        return c.text(W - 1, 9, clock(d.get("now") or time.time())[:-3], SMALL, WHITE, "r")
    speed, starts = 46, 4.4
    lead = -8 + (t - starts) * speed
    high = lambda x: 45 - 14 * math.sin(math.pi * max(0, min(1, (x + 20) / (W + 40))))
    for i, gx in enumerate((22, 48, 82, 108)):
        since = t - starts - (gx + 8 + 47) / speed                 # when the sleigh is over that place
        if since > 0:
            y = high(gx) + 6 + since * 13
            _gift(c, round(gx + math.sin(since * 3 + i) * 2 * (y < 54)), round(min(54, y)), i, y < 54)
    if starts < t and lead < W + 130:
        spots = [(lead - gap, high(lead - gap) + math.sin(t * 5 - k * 0.9) * 1.2, k) for k, gap in enumerate((0, 14, 28, 47))]
        if d.get("lights", True):
            _lights(c, t, lambda gap: (lead - 58 - gap, high(lead - 58 - gap)))
        for i in range(0 if d.get("lights", True) else 14):
            rnd = random.Random(i)
            age = (t * 0.9 + i / 14) % 1
            x = lead - 57 - age * 34
            c.d.point((x, high(x) + 3 + rnd.uniform(-4, 4) + age * 5), fill=tuple(int(n * (1 - age)) for n in rnd.choice(((255, 200, 60), (255, 255, 255), (255, 120, 60)))))
        c.d.line([(x, y) for x, y, _ in spots], fill=(150, 105, 40))
        for x, y, k in reversed(spots):
            one = sleigh(False) if k == 3 else reindeer(int(t * 6 + k) % 2, **({"nose": (255, 30, 30)} if k == 0 else {}))
            left, up = round(x - one.width / 2), round(y - one.height / 2)
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):           # a dark edge, so that they stand out from the walls behind them
                c.img.paste((0, 0, 0), (left + dx, up + dy), one.getchannel("A"))
            c.picture(one, left, up)
    if t < 8.8:
        say = cap(d["at"]["city"])
        c.text(2, 9, say, _big(say, TOP - 2, SMALL, SMALL_LIGHT), WHITE, room=TOP - 2)
    else:
        _merry(c, 2, 9, "Ho ho ho!", SMALL, t)
    c.text(W - 1, 9, clock(d.get("now") or time.time())[:-3], SMALL, WHITE, "r")


def santa(c, t, d, logos):
    """Christmas Eve. He flies around the screen, and in the middle it says where he is and when he is here. The other views: the globe, a city he comes into, and Christmas morning."""
    c.moving = True
    if d.get("view") == "globe":
        return _santa_globe(c, t, d)
    if d.get("view") == "morning" or d.get("view") == "city" and city_picture(d["at"]["city"]):
        return _santa_city(c, t, d)
    now, phase, here = d.get("now") or time.time(), d["phase"], d["here"]
    _snow(c, t, 80, 230)
    # what is on the ground already
    for x in range(W):
        deep = 1.6 + math.sin(x / 9) * 0.9 + math.sin(x / 23 + 2) * 1.1
        c.d.line((x, H - 1 - max(0, round(deep)), x, H - 1), fill=(200, 215, 235))
    if here:
        say, line, color = "Santa is here!", "Shh... back to bed!", AMBER
        note = ("LOOK UP!", AMBER)
    else:
        say = "Getting ready" if phase == "ready" else "Merry Christmas!" if phase == "done" else f"On to {d['to']['city']}" if phase == "flying" else f"Now in {d['at']['city']}"
        line, color = (f"He was here at {clock(d['comes'])}", GREEN) if d["been"] else (f"Leaves in {span(d['leaves'] - now)}", AMBER) if phase == "ready" \
            else (f"Here in {span(d['comes'] - now)}", AMBER)
        notes = ["Packing the sleigh"] if phase == "ready" else [f"{d['gifts']:,} gifts", *([f"{d['miles']:,.0f} mi from here"] if phase in ("there", "flying") else [])]
        note = (notes[int(t / 5) % len(notes)], SOFT)
    for y, (text, name, ink) in zip((28, 38, 47), ((say, _big(say, W - 8, SEMI, SMALL), WHITE), (line, _big(line, W - 6, SMALL, SMALL_LIGHT), color), (note[0], SMALL_LIGHT, note[1]))):
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            c.text(W // 2 + dx, y + dy, text, name, (0, 0, 0), "c", room=W - 4)      # no snow right at the letters
        if ink == AMBER:
            _merry(c, W // 2, y, text, name, t, "c", W - 4)
        else:
            c.text(W // 2, y, text, name, ink, "c", room=W - 4)
    c.text(W - 1, 9, clock(now)[:-3], SMALL, WHITE, "r")       # here and not in draw(), so that he flies in front of it
    _team(c, t, d.get("lights", True))


SKYLINE = {"sunny": "sun", "clear-night": "moon", "partlycloudy": "part", "cloudy": "cloud", "fog": "cloud", "rainy": "rain", "pouring": "rain",
           "lightning": "bolt", "lightning-rainy": "bolt", "snowy": "snow", "snowy-rainy": "snow", "hail": "snow", "windy": "cloud", "windy-variant": "cloud"}
SKY_WORDS = {"partlycloudy": "Partly cloudy", "clear-night": "Clear", "lightning-rainy": "Thunderstorms", "snowy-rainy": "Sleet", "windy-variant": "Windy"}


def _weather(c, kind, cx, cy, t):
    d = c.d
    if kind in ("sun", "part"):
        sx, sy = (cx, cy) if kind == "sun" else (cx + 6, cy - 6)
        r = 8 if kind == "sun" else 6
        d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(255, 190, 30))
        for i in range(8):
            a = math.pi / 4 * i
            d.line((sx + math.cos(a) * (r + 3), sy + math.sin(a) * (r + 3), sx + math.cos(a) * (r + 5), sy + math.sin(a) * (r + 5)), fill=(255, 190, 30))
    if kind == "moon":
        d.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=(225, 225, 200))
        d.ellipse((cx - 3, cy - 12, cx + 14, cy + 5), fill=(0, 0, 0))
        return
    if kind != "sun":
        y = cy + (3 if kind == "part" else -3)
        for x0, y0, r in ((-8, 1, 6), (0, -3, 8), (9, 1, 6)):
            d.ellipse((cx + x0 - r, y + y0 - r, cx + x0 + r, y + y0 + r), fill=SOFT)
        d.rectangle((cx - 8, y + 1, cx + 9, y + 7), fill=SOFT)
        if kind in ("rain", "snow"):
            c.moving = True
            for i in range(5):
                fy = (t * (22 if kind == "rain" else 9) + i * 5) % 11
                x, py = cx - 9 + i * 5, y + 9 + int(fy)
                if kind == "rain":
                    d.line((x, py, x - 1, py + 2), fill=SKY)
                else:
                    d.point((x + (i % 2), py), fill=WHITE)
        if kind == "bolt":
            d.polygon([(cx + 2, y + 7), (cx - 5, y + 15), (cx, y + 15), (cx - 3, y + 21), (cx + 6, y + 12), (cx + 1, y + 12)], fill=(255, 210, 40))


def home(c, t, d, logos):
    """Clock and weather, for a quiet sky."""
    lt = time.localtime(d.get("now") or time.time())
    c.text(2, 29, time.strftime("%I:%M", lt).lstrip("0"), HUGE, WHITE)
    sky = d.get("sky") or ""
    if d.get("temp") is not None:
        _weather(c, SKYLINE.get(sky, "cloud"), W - 20, 17, t)
        w = c.text(2, 46, f"{round(d['temp'])}\u00b0", MEDIUM, WHITE)
        c.text(2 + w + 5, 46, SKY_WORDS.get(sky, sky.replace("-", " ").capitalize()), SMALL_LIGHT, SOFT, room=W - w - 9)
    c.text(2, 60, time.strftime("%A, %b %-d", lt), SMALL, AMBER)


def setup(c, t, d, logos):
    """First start: the phone's camera reads the code, joins the wall's own network and gets its page.
    On the real wall the firmware draws this itself, because there is no Wi-Fi yet."""
    code = segno.make(f"WIFI:T:WPA;S:{d['wifi']};P:{d['code']};;", error="m", micro=False)
    c.d.rectangle((0, 0, 63, 63), fill=WHITE)
    for y, row in enumerate(code.matrix):
        for x, dark in enumerate(row):
            if dark:
                c.d.rectangle((3 + x * 2, 3 + y * 2, 4 + x * 2, 4 + y * 2), fill=(0, 0, 0))
    for y, line, name, color in ((12, "New here", SMALL, AMBER), (23, "Scan me", SMALL_LIGHT, SOFT), (33, "or join", SMALL_LIGHT, SOFT), (47, d["wifi"], SMALL, WHITE), (59, d["code"], SMALL, WHITE)):
        c.text(68, y, line, name, color, room=60)


ALL = {f.__name__: f for f in (overhead, new_plane, friend_overhead, rare, tracked, pickup, started, playing, board, arrived, airport, doorbell, santa, home, setup)}


def draw(name, c, t, d, logos):
    """The screen, with the time in its upper right corner. The clock and Santa have their own, and the Wi-Fi code no room for one."""
    if name in ALL:
        ALL[name](c, t, d, logos)
    if name in ("home", "santa", "setup"):
        return
    text, x, y = clock(d.get("now") or time.time())[:-3], W - 1 - c.inset, 9 + c.inset
    c.d.rectangle((x - width(text, SMALL) - 2, y - 8, x, y), fill=c.corner)
    c.text(x, y, text, SMALL, WHITE, "r")
