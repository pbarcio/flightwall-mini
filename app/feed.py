"""What the server tells the real wall. The other end is firmware/src/feed.h; the messages are described there."""
import struct

ROW, ROWS = 256, 64


def message(kind, body):
    return struct.pack("<cH", kind.encode(), len(body)) + body


def picture(old, new):
    """Only the rows that differ from what the wall already has. Nothing changed: no bytes."""
    rows = [y for y in range(ROWS) if old is None or old[y * ROW:(y + 1) * ROW] != new[y * ROW:(y + 1) * ROW]]
    if not rows:
        return b""
    return message("F", struct.pack("<Q", sum(1 << y for y in rows)) + b"".join(new[y * ROW:(y + 1) * ROW] for y in rows))


def clock(epoch, zone):
    return message("T", struct.pack("<Ii", int(epoch), int(zone)))


def light(percent):
    return message("L", bytes([max(0, min(100, int(percent)))]))


def offer(version, sha256, size):
    return message("U", f"{version} {sha256} {size}".encode())
