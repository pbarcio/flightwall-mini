#!/usr/bin/env python3
"""Reads the Flighty app's database on a Mac (read-only, over SSH) and writes the flights of the next months, yours and
your friends', to flighty.json for the wall. When the Mac doesn't answer nothing changes: the wall keeps following the
planes it already knows. The app only gets news while it is open, so we also say whether it is.
Let it run every 15 minutes on the server, see docs/setup.md.

   flighty_sync.py OUT.json --mac USER@MAC [--key SSH_KEY] [--me NAME]
   flighty_sync.py OUT.json --db LOCAL.db                                   (reads a local copy, for tests)

Which tables and columns to read comes from github.com/LukasHaas/flighty-mcp (MIT)."""
import argparse, datetime, json, os, sqlite3, subprocess, sys, time
from zoneinfo import ZoneInfo

DB = "Library/Containers/com.flightyapp.flighty/Data/Documents/MainFlightyDatabase.db"
OWNER = """select userId from (select senderUserId as userId from ConnectedFriendRelationship where deleted is null
  union all select receiverUserId from ConnectedFriendRelationship where deleted is null) group by userId order by count(*) desc limit 1"""
QUERY = f"""select coalesce(({OWNER}), (select userId from UserFlight where deleted is null group by userId order by count(*) desc limit 1)) = uf.userId as mine,
  p.firstName as first, p.fullName as full, al.iata as airline, f.number as number, f.equipmentTailNumber as reg, f.isCancelled as cancelled,
  f.departureGate as gate, f.arrivalGate as to_gate, f.arrivalBaggageBelt as belt,
  f.departureScheduleGateOriginal as dep0, f.departureScheduleGateEstimated as dep1, f.departureScheduleGateActual as dep2,
  f.arrivalScheduleGateOriginal as arr0, f.arrivalScheduleGateEstimated as arr1, f.arrivalScheduleGateActual as arr2,
  d.iata as a_code, d.city as a_city, d.latitude as a_lat, d.longitude as a_lon, d.timeZoneIdentifier as a_zone,
  a.iata as b_code, a.city as b_city, a.latitude as b_lat, a.longitude as b_lon
from Flight f join UserFlight uf on uf.flightId = f.id join Airport d on d.id = f.departureAirportId join Airport a on a.id = f.scheduledArrivalAirportId
join Airline al on al.id = f.airlineId left join Profile p on p.userId = uf.userId
where uf.deleted is null and f.deleted is null and f.departureScheduleGateOriginal between {{low}} and {{high}} order by f.departureScheduleGateOriginal"""


def rows(o, sql):
    """(whether the app is open, what its database says)"""
    if o.db:
        c = sqlite3.connect(f"file:{o.db}?mode=ro", uri=True)
        c.row_factory = sqlite3.Row
        return True, [dict(r) for r in c.execute(sql)]
    ssh = ["ssh", *(["-i", o.key] if o.key else []), "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", o.mac]
    r = subprocess.run(ssh + [f'pgrep -xq Flighty && echo open || echo closed; /usr/bin/sqlite3 -readonly -json "$HOME/{DB}"'], input=sql + ";", capture_output=True, text=True, timeout=60)
    if r.returncode:
        sys.exit("Flighty can't be read: " + (r.stderr.strip().splitlines() or ["no answer"])[-1])
    first, _, rest = r.stdout.partition("\n")
    return first == "open", json.loads(rest.strip() or "[]")


def flight(r, me):
    dep, arr = r["dep2"] or r["dep1"] or r["dep0"], r["arr2"] or r["arr1"] or r["arr0"]
    in_air = r["dep2"] and not r["arr2"]
    late = ((arr - r["arr0"]) if in_air and arr and r["arr0"] else (dep - r["dep0"]) if dep and r["dep0"] else 0) / 60
    return {"who": me if r["mine"] else r["first"] or (r["full"] or "A friend").split(" ")[0], "flight": f"{r['airline'] or ''}{r['number']}",
            "date": datetime.datetime.fromtimestamp(r["dep0"], ZoneInfo(r["a_zone"] or "UTC")).date().isoformat(), "departs": dep, "lands": arr, "late": round(late),
            "gate": r["gate"], "to_gate": r["to_gate"], "belt": r["belt"], "reg": r["reg"], "status": "cancelled" if r["cancelled"] else "landed" if r["arr2"] else None,
            "pickup": not r["mine"], "from": {"code": r["a_code"], "city": r["a_city"], "lat": r["a_lat"], "lon": r["a_lon"]}, "to": {"code": r["b_code"], "city": r["b_city"], "lat": r["b_lat"], "lon": r["b_lon"]}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--mac"); ap.add_argument("--key"); ap.add_argument("--me", default="Me"); ap.add_argument("--db")
    o = ap.parse_args()
    if not o.mac and not o.db:
        ap.error("which Mac? --mac USER@MAC")
    now = int(time.time())
    is_open, found = rows(o, QUERY.format(low=now - 86400, high=now + 90 * 86400))
    out = [flight(r, o.me) for r in found]
    tmp = o.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"open": is_open, "flights": out}, f)
    if os.geteuid() == 0:
        folder = os.stat(os.path.dirname(os.path.abspath(o.out)))      # the wall runs as somebody else: whoever has the folder
        os.chown(tmp, folder.st_uid, folder.st_gid)
    os.replace(tmp, o.out)
    print(len(out), "flights,", "Flighty is open" if is_open else "Flighty is closed")


if __name__ == "__main__":
    main()
