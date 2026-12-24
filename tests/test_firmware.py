"""python -m unittest tests.test_firmware   (inside the builder image): the wall's own C++ against the server's side."""
import hashlib, os, random, struct, subprocess, tempfile, unittest
from app import feed

HERE = os.path.dirname(__file__)
SRC = os.path.join(HERE, "..", "firmware")
FRAME = 128 * 64 * 2


class Firmware(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.exe = os.path.join(cls.dir.name, "host")
        lib = os.path.join(SRC, "lib", "qrcodegen")
        flags = ["-g", "-O1", "-fsanitize=address,undefined", "-fno-sanitize-recover", "-Wall", "-I" + lib]
        subprocess.run(["gcc", *flags, "-c", os.path.join(lib, "qrcodegen.c"), "-o", cls.exe + ".qr.o"], check=True)
        subprocess.run(["g++", "-std=c++17", *flags, os.path.join(SRC, "test", "host.cpp"), *(os.path.join(SRC, "src", f) for f in ("canvas.cpp", "screens.cpp", "feed.cpp", "words.cpp")), cls.exe + ".qr.o", "-o", cls.exe], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def stream(self, data, seed=1):
        out = os.path.join(self.dir.name, "out.raw")
        r = subprocess.run([self.exe, "stream", out, str(seed)], input=data, capture_output=True)
        self.assertEqual(r.stderr, b"")
        if r.returncode:
            return r.returncode, None, None
        with open(out, "rb") as f:
            return 0, r.stdout.decode().split(), f.read()

    def test_words(self):
        self.assertEqual(subprocess.run([self.exe], capture_output=True).stdout, b"ok\n")

    def test_pictures_arrive_whole_however_they_are_cut(self):
        rnd = random.Random(4)
        for seed in range(12):
            old, data, count = None, b"", 0
            new = rnd.randbytes(FRAME)
            for step in range(25):
                part = feed.picture(old, new)
                count += bool(part)
                data += part + (feed.clock(1798000000 + step, -18000) + feed.light(step * 4) + feed.message("Z", b"something newer") + feed.message("Y", b"") if step % 3 == 0 else b"")
                old, b = new, bytearray(new)
                for y in rnd.sample(range(64), rnd.choice((0, 1, 5, 64))):
                    b[y * 256 + rnd.randrange(256)] ^= 255
                new = bytes(b)
            sha = hashlib.sha256(b"x").hexdigest()
            code, said, got = self.stream(data + feed.offer("0.2.0", sha, 900000), seed)
            self.assertEqual((code, said), (0, [str(count), "1798000024", "-18000", "96", "0.2.0", sha, "900000"]))
            self.assertEqual(got, old)

    def test_small_changes_are_small(self):
        a = bytes(FRAME); b = bytearray(a); b[5 * 256 + 7] = 1
        self.assertEqual(len(feed.picture(a, bytes(b))), 3 + 8 + 256); self.assertEqual(feed.picture(a, a), b""); self.assertEqual(len(feed.picture(None, a)), 3 + 8 + FRAME)

    def test_nonsense_is_noticed_and_never_harmful(self):
        self.assertEqual(self.stream(feed.message("F", bytes(8 + 256)))[0], 3)          # says no rows, sends one
        self.assertEqual(self.stream(feed.message("F", b"abc"))[0], 3)
        rnd = random.Random(9)
        for seed in range(60):
            self.assertIn(self.stream(rnd.randbytes(6000), seed)[0], (0, 3))

    def ask(self, question):
        r = subprocess.run([self.exe, "name"], input=question, capture_output=True)
        self.assertEqual((r.returncode, r.stderr), (0, b"")); return r.stdout

    def test_every_name_leads_to_the_setup_page(self):
        name = b"\x07captive\x05apple\x03com\x00"
        head = lambda flags=0x0100, one=1, more=0: struct.pack(">6H", 0x1234, flags, one, 0, 0, more)
        q = lambda kind: name + struct.pack(">2H", kind, 1)
        a = self.ask(head() + q(1))
        self.assertEqual(a, struct.pack(">6H", 0x1234, 0x8580, 1, 1, 0, 0) + q(1) + b"\xc0\x0c" + struct.pack(">2HIH", 1, 1, 5, 4) + bytes([192, 168, 4, 1]))
        # with the newer extras at the end the answer is the same: the library we had before said "no such name"
        self.assertEqual(self.ask(head(more=1) + q(1) + b"\x00" + struct.pack(">HHIH", 41, 1232, 0, 0)), a)
        for kind in (28, 65):                    # IPv6, and how to reach it over HTTPS: there is none
            self.assertEqual(self.ask(head() + q(kind)), struct.pack(">6H", 0x1234, 0x8580, 1, 0, 0, 0) + q(kind))
        for bad in (b"", head(), head() + name, head(0x8180) + q(1), head(0x2800) + q(1), head(one=2) + q(1) + q(1), head() + b"\xc0\x0c\x00\x01\x00\x01", head() + b"\x3f" + b"a" * 20):
            self.assertEqual(self.ask(bad), b"")
        rnd = random.Random(3)
        for _ in range(150):
            self.assertLessEqual(len(self.ask(head() + rnd.randbytes(rnd.randrange(1, 500)))), 540)
