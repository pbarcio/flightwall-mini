"""Whose turn it is on the wall. Everything worth showing stands in a line that the page puts in order.
News jumps the line; afterwards the screen it pushed aside comes back and the line goes on from there."""
import time
from dataclasses import dataclass, field

TURNS = ["santa", "overhead", "airport", "playing", "tracked", "pickup", "board", "home"]
NEWS = ["new_plane", "rare", "friend_overhead", "started", "arrived", "doorbell"]
MOST = {"playing": 3, "pickup": 3, "santa": 3}      # how many of one kind in a row; of the others two. The rest has its turn the next time round
STALE = 60                              # news that had to wait longer than this is no news


@dataclass
class Screen:
    key: str                # which screen, as in scenes.ALL
    id: str = ""            # which plane, person, book...
    data: dict = field(default_factory=dict)
    seconds: float = 10
    kind: str = "live"      # "live" in its turn, "news" jumped the line, "sample" asked for on the page
    began: float = 0        # when it would have come up, had nothing come in between
    came: float = 0         # when it really came up
    until: float = 0

    def same(self, other):
        return other and (self.key, self.id) == (other.key, other.id)


def order(wanted):
    """The order from the page, with whatever it doesn't know yet at the end. Only Santa goes first: he has just one day."""
    known = [k for k in dict.fromkeys(wanted if isinstance(wanted, list) else []) if k in TURNS]
    new = [k for k in TURNS if k not in known]
    return [k for k in new if k == "santa"] + known + [k for k in new if k != "santa"]


class Line:
    def __init__(self):
        self.at, self.had, self.last = None, set(), {}

    def shown(self, key, id):
        """This one was just on, in its turn or as news."""
        now = time.time()
        self.last = {k: at for k, at in self.last.items() if now - at < 6 * 3600}
        self.last[key, id] = now

    def next(self, order, items):
        """`items(key)` gives the screens of that kind there are right now. Those that waited longest come first."""
        for _ in range(len(order) + 1):
            if self.at in order and len(self.had) < MOST.get(self.at, 2):
                left = [s for s in items(self.at) if s.id not in self.had]
                if left:
                    s = min(left, key=lambda s: self.last.get((s.key, s.id), 0))
                    self.had.add(s.id)
                    self.shown(s.key, s.id)
                    return s
            self.at, self.had = order[(order.index(self.at) + 1 if self.at in order else 0) % len(order)], set()
        return None
