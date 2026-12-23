"""Reading times, and saying them the way the arrivals board does."""
import datetime
import re
import time


def parse(s):
    try:
        return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None
    except ValueError:
        return None


def when(at, now):
    days = (at.date() - now.date()).days
    if days == 0:
        return at.strftime("%I:%M%p").lstrip("0")[:-1]
    return at.strftime("%a").upper() if -7 < days < 7 else at.strftime("%b%d").upper()


def seconds(text):
    """How long "0:03:12" or "1h 3m" is."""
    text = str(text or "")
    if re.fullmatch(r"\d+(:\d\d){1,2}", text):
        n = 0
        for x in text.split(":"):
            n = n * 60 + int(x)
        return n
    return sum(int(n) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[u] for n, u in re.findall(r"(\d+)\s*([dhms])", text))


def is_off(settings):
    """Whether these are the hours in which the wall is off, as set on the page. They may go past midnight."""
    now, a, b = time.strftime("%H:%M", time.localtime(time.time())), settings.get("off_from", ""), settings.get("off_to", "")
    return bool(settings.get("off")) and (a <= now < b if a < b else a != b and (now >= a or now < b))
