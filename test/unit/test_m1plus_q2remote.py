"""q2remote's M1 Plus paths with no device: its globals, input devices and encoders, its 320x480 shots and peek.

The M1's checks that sat in test/remote.py until upstream 1.9.4 moved its protocol checks to test_q2remote.py (dc82feae)."""
import contextlib
import hashlib
import io
import json
import os
import pathlib
import re
import struct
import subprocess
import tempfile
import zlib

import pytest

import q2remote as q


def test_m1_globals():
    assert q.M1_GLOBALS.keys() == q.GLOBALS.keys()  # parse_state names the M1's bytes alike


def test_m1_devices_and_input():
    # The M1 Plus's devices as its kernel lists them (V00A): the buttons, the knob and the touch panel.
    m1 = {d["name"]: d for d in q.parse_devices('''N: Name="md-gpio-keys"
H: Handlers=kbd event1
B: KEY=38 0 100000 0 0 0

N: Name="md-rotary-knob"
H: Handlers=kbd event2
B: KEY=c0000 0 0 0

N: Name="Goodix-CTP"
H: Handlers=kbd event3
B: KEY=20 0 0 0 0 0 0 100000 0 0 0
B: ABS=2008000 1000003
''')}
    assert q.bits(m1["md-gpio-keys"]["KEY"]) == set(q.M1_KEYS.values()) == {116, 163, 164, 165}
    assert q.bits(m1[q.M1_KNOB]["KEY"]) == {q.KEY_VOLUMEUP, q.KEY_VOLUMEDOWN}
    assert {q.ABS_X, q.ABS_Y, q.ABS_PRESSURE} <= q.bits(m1["Goodix-CTP"]["ABS"]) and 330 not in q.bits(m1["Goodix-CTP"]["KEY"])
    # The device answers once whether it is an M1 Plus (its knob); input then goes to the M1's own nodes:
    # Goodix-CTP for tap and swipe, the knob for knob, and tap X Y MS holds. A Q2 keeps upstream's paths.
    M1_DEVICES = """N: Name="md-gpio-keys"\nH: Handlers=kbd event1\n\nN: Name="md-rotary-knob"\nH: Handlers=kbd event2\n
N: Name="Goodix-CTP"\nH: Handlers=kbd event3\n"""
    real_shell, sent = q.shell, []
    def fake_shell(cmd, data=b"", *a, **k):
        sent.append((cmd, data)); return M1_DEVICES.encode() if "input/devices" in cmd else b""
    q.shell, q._M1 = fake_shell, None
    try:
        assert q.is_m1() and q.is_m1() and len(sent) == 1  # asked once
        for argv, node in ((["tap", "10", "20", "500"], 3), (["swipe", "1", "2", "3", "400"], 3), (["knob", "-2"], 2),
                           (["key", "play"], 1)):
            del sent[:]; assert q.main(argv) == 0
            assert f"/dev/input/event{node}".encode() in sent[-1][1] and sent[-1][0] == "sh", argv
        for argv, why in ((["wheel", "1"], "use knob N"), (["key", "return"], "key must be one of")):
            try: q.main(argv)
            except ValueError as e: assert why in str(e), e
            else: raise AssertionError(argv)
        q._M1 = False
        err = io.StringIO()  # since 1.8.7's argparse, a usage error exits 2 and says why on stderr
        try:
            with contextlib.redirect_stderr(err): q.main(["tap", "1", "2", "3"])
        except SystemExit as e: assert e.code == 2 and "the Q2's tap takes no hold" in err.getvalue(), (e.code, err.getvalue())
        else: raise AssertionError("a Q2 tap took a hold")
    finally:
        q.shell, q._M1 = real_shell, None
    # Goodix-CTP's Phys can hold junk, blank lines too (the 1.5.8 pass): the block stays whole.
    junk = q.parse_devices('N: Name="Goodix-CTP"\nP: Phys=\x01\x7f\n\n\x02junk\n\nS: Sysfs=/devices/virtual/input/input3\n'
                           'H: Handlers=kbd event3\nB: ABS=2008000 1000003\n\nN: Name="md-rotary-knob"\nP: Phys=\nH: Handlers=kbd event2\n')
    assert [(d["name"], d["event"]) for d in junk] == [("Goodix-CTP", 3), ("md-rotary-knob", 2)] and junk[0]["ABS"]
    # A tap as the panel sent the user's: point, pressure 1 then 0, pressure 1, then 0 at the release.
    tap = [q.decode_events(b) for b in q.m1_tap(29, 462)]
    assert [[e[2:] for e in b] for b in tap] == [
        [(q.EV_ABS, q.ABS_X, 29), (q.EV_ABS, q.ABS_Y, 462), (q.EV_ABS, q.ABS_PRESSURE, 1), (q.EV_ABS, q.ABS_PRESSURE, 0), (q.EV_SYN, 0, 0)],
        [(q.EV_ABS, q.ABS_PRESSURE, 1), (q.EV_SYN, 0, 0)], [(q.EV_ABS, q.ABS_PRESSURE, 0), (q.EV_SYN, 0, 0)]]
    # A swipe: the tap's two down frames, moves with only the axes that changed, then the release. A
    # vertical drag's moves carry Y alone, as the panel's did; 120 ms is ten 12 ms frames.
    swipe = [q.decode_events(b) for b in q.m1_swipe(160, 400, 160, 100, 120)]
    assert swipe[:2] == tap[:2] or [[e[2:] for e in b] for b in swipe[:2]] == [
        [(q.EV_ABS, q.ABS_X, 160), (q.EV_ABS, q.ABS_Y, 400), (q.EV_ABS, q.ABS_PRESSURE, 1), (q.EV_ABS, q.ABS_PRESSURE, 0), (q.EV_SYN, 0, 0)],
        [(q.EV_ABS, q.ABS_PRESSURE, 1), (q.EV_SYN, 0, 0)]]
    moves = [[e[2:] for e in b] for b in swipe[2:-1]]
    assert len(moves) == 10 and all(m[0][:2] == (q.EV_ABS, q.ABS_Y) and len(m) == 2 for m in moves)
    assert [m[0][2] for m in moves] == [400 - 30 * i for i in range(1, 11)]
    assert [e[2:] for e in swipe[-1]] == [(q.EV_ABS, q.ABS_PRESSURE, 0), (q.EV_SYN, 0, 0)]
    diagonal = [[e[2:] for e in q.decode_events(b)] for b in q.m1_swipe(0, 0, 3, 30, 120)[2:-1]]
    end = {}
    for m in diagonal: end.update({code: value for _, code, value in m[:-1]})
    assert all(m[-1] == (q.EV_SYN, 0, 0) for m in diagonal) and end == {q.ABS_X: 3, q.ABS_Y: 30}
    assert sum(1 for m in diagonal if m[0][1] == q.ABS_X) == 3  # X changes three times, Y every frame
    # Per-gap delays: a held tap waits the hold before its release.
    writer = q.event_writer("/dev/input/event3", q.m1_tap(1, 2), [12000, 1000000])
    assert writer.count("usleep") == 2 and "usleep 12000" in writer and writer.index("usleep 1000000") > writer.index("usleep 12000")
    assert q.event_writer("/dev/null", q.key_events(116), 5).count("usleep 5;") == 1
    # Opened once: one exec, every frame to fd 3; otherwise each frame reopens the path, as the Q2's did.
    once = q.event_writer("/dev/input/event3", q.m1_swipe(0, 0, 0, 100, 120), q.M1_FRAME_US, once=True)
    assert once.startswith("exec 3> /dev/input/event3;") and once.count(">&3") == 13 and once.count("/dev/input/event3") == 1
    assert q.event_writer("/dev/input/event1", q.key_events(116)).count("> /dev/input/event1") == 2
    # Two detents clockwise, one back: a press and a release each.
    assert [q.decode_events(b)[0][2:] for b in q.knob_events(2)] == [(q.EV_KEY, 115, 1), (q.EV_KEY, 115, 0)] * 2
    assert [q.decode_events(b)[0][2:] for b in q.knob_events(-1)] == [(q.EV_KEY, 114, 1), (q.EV_KEY, 114, 0)]
    # Paced (--step-ms): a gap between each of the turn's batches, a detent every step with its release half way, each
    # less usleep's start-up; the default is the 20 ms press and 20 ms gap knob always sent; 0 is one write.
    assert q.knob_delays(3, 80) == [40000 - q.USLEEP_US] * 5 and len(q.knob_delays(-3, 80)) == len(q.knob_events(-3)) - 1
    assert q.knob_delays(1) == [20000 - q.USLEEP_US] and q.knob_delays(2, 3) == [0, 0, 0] and q.knob_delays(2, 0) == 0
    paced = q.event_writer("/dev/input/event2", q.knob_events(5), q.knob_delays(5, 150), once=True)
    assert paced.count("usleep 72500") == 9 and paced.count(">&3") == 10
    assert q.event_writer("/dev/input/event2", q.knob_events(5), q.knob_delays(5, 0), once=True).count(">&3") == 1


def test_m1_framebuffer():
    # The M1 Plus's 320x480 page stays upright: the same corners where they were.
    w1, h1, stride1 = 320, 480, 320 * 4
    page1 = bytearray(stride1 * h1)
    for x, y, bgra in ((0, 0, bytes((0, 0, 255, 255))), (319, 0, bytes((0, 255, 0, 255))),
                       (0, 479, bytes((255, 0, 0, 255))), (319, 479, bytes((255, 255, 255, 255)))):
        page1[y * stride1 + x * 4:y * stride1 + x * 4 + 4] = bgra
    png1 = q.framebuffer_png(b"Q2FB\0" + struct.pack("<IIII", w1, h1, stride1, len(page1)) + page1)
    assert struct.unpack_from(">II", png1, 16) == (320, 480)
    at, compressed = 8, bytearray()
    while at < len(png1):
        n = struct.unpack_from(">I", png1, at)[0]; tag = png1[at + 4:at + 8]; body = png1[at + 8:at + 8 + n]
        if tag == b"IDAT": compressed.extend(body)
        at += n + 12
    decoded1 = zlib.decompress(compressed)
    def pixel1(x, y): return decoded1[y * (1 + 320 * 4) + 1 + x * 4:y * (1 + 320 * 4) + 1 + x * 4 + 4]
    assert pixel1(0, 0) == bytes((255, 0, 0, 255)) and pixel1(319, 0) == bytes((0, 255, 0, 255))
    assert pixel1(0, 479) == bytes((0, 0, 255, 255)) and pixel1(319, 479) == bytes((255, 255, 255, 255))


def test_peek():
    # peek: names parse into the base, the path before ->, and each path after one.
    assert q.peek_parse("st.qm_timer") == (None, "st", ".qm_timer", [])
    assert q.peek_parse("coverflow.c:cf.jobs->key") == ("coverflow.c", "cf", ".jobs", ["key"])
    assert q.peek_parse("g_menu.at[3]->a.b[2]->c") == (None, "g_menu", ".at[3]", ["a.b[2]", "c"])
    for bad in ("st.", "st->", "1st", "st.a-b", "st[x]", "st;rm"):
        try: q.peek_parse(bad)
        except ValueError: pass
        else: raise AssertionError(f"peek accepted {bad!r}")
    assert q.short_type("struct (unnamed at /a/b/navigation.c:4799:8)") == "struct (unnamed at navigation.c:4799)"
    assert q.peek_value("unsigned char", b"\xff") == "255 (0xff)" and q.peek_value("char", b"\xff") == "-1"
    assert q.peek_value("unsigned int", b"\x07\0\0\0") == "7" and q.peek_value("struct x *", b"\x10\0\xb5\0") == "0x00b50010"
    assert q.peek_value("int[20]", bytes(80)) == "[" + ", ".join(["0"] * 16) + ", … 4 more, all 0]"

    # A payload of two files, linked where the M1's is: peek reads it as patch.elf and patch.bin, and a
    # stand-in device serves patch.bin's bytes as demo's memory.
    with tempfile.TemporaryDirectory(prefix="q2-peek-") as td:
        root = pathlib.Path(td); (root / "patch").mkdir(); out = root / "build"; out.mkdir()
        (root / "patch/main.c").write_text('''#define g_flag (*(volatile unsigned char *)0x97cae4u)
#define g_stub m1stub_g_stub
#define read peq_lib_read
extern volatile unsigned char m1stub_g_stub;
typedef struct node { struct node *next; int v; } node_t;
typedef struct { int ctx, id; } pos_t;
static node_t tail = { 0, 7 }, head = { &tail, 5 };
static int fx = 1;
static struct {
    unsigned char flag; unsigned hi : 3, lo : 5; signed s : 4;
    union { int i; float f; };
    struct { short x, y; } pt;
    pos_t at[3]; char name[8]; double d; long long q; _Bool b; unsigned read; node_t *list, *none;
} st = { 200, 5, 17, -3, { 12 }, { -2, 9 }, { { 1, 2 } }, "hello", 1.5, -40, 1, 3, &head, 0 };
int main_use(void) { return st.flag + fx + g_flag + g_stub; }
''')
        (root / "patch/other.c").write_text("static int fx = 2;\nint other_use(void) { return fx; }\n")
        (root / "stub.S").write_text(".data\n.globl m1stub_g_stub\nm1stub_g_stub:\n.byte 9\n")
        flags = ["--target=mipsel-linux-gnu", "-mabi=32", "-mno-abicalls", "-fno-pic", "-G0", "-O0", "-w", "-c"]
        for src in ("patch/main.c", "patch/other.c", "stub.S"):
            subprocess.run(["clang", *flags, str(root / src), "-o", str(root / (pathlib.Path(src).stem + ".o"))], check=True)
        subprocess.run(["ld.lld", "-m", "elf32ltsmip", "-e", "0", "-Ttext=0xb00000", *(str(root / f"{n}.o") for n in ("main", "other", "stub")),
                        "-o", str(out / "patch.elf")], check=True)
        subprocess.run(["llvm-objcopy", "-O", "binary", str(out / "patch.elf"), str(root / "patch.bin")], check=True)
        image = (root / "patch.bin").read_bytes()
        base = min(s[3] for s in q.elf_sections((out / "patch.elf").read_bytes()) if s[1] == 1 and s[2] & 2 and s[5])
        manifest = {"model": "Shanling M1 Plus", "variant": "stock", "patch_bytes": len(image), "patch_sha256": hashlib.sha256(image).hexdigest()}
        (out / "manifest.json").write_text(json.dumps(manifest))
        memory = {base + i: b for i, b in enumerate(image)} | {0x97cae4: 4}
        calls = []
        def device(reads, payload=None):
            calls.append((list(reads), payload and list(payload)))
            digest = hashlib.sha256(bytes(memory[a] for a in range(payload[0], payload[0] + payload[1]))).hexdigest() if payload else None
            return digest, [bytes(memory[a] for a in range(at, at + n) if a in memory) for at, n in reads]
        q.ROOT, q.PEEK_SOURCE = root, "main.c"
        symbols = q.elf_symbols((out / "patch.elf").read_bytes())
        assert [f for f, _, _ in symbols["fx"]] == ["main.c", "other.c"] and symbols["m1stub_g_stub"][0][0] is None
        lines, failed = q.peek(["st", "st.name", "st.at[1].id", "st.list->v", "st.list->next->v", "st.list->next->next->v",
                                "g_flag", "g_stub", "other.c:fx", "main.c:fx"], out, device)
        assert failed == 1, lines
        text = "\n".join(lines)
        st_line = next(l for l in lines if l.startswith("st @ "))
        assert re.fullmatch(r"st @ 0x00b[0-9a-f]{5}  \(struct \(unnamed at main\.c:9\), \d+ bytes\)", st_line), st_line
        for want in ("  flag = 200 (0xc8)", "  hi = 5", "  lo = 17 (0x11)", "  s = -3", "  i = 12 (0xc)", "  f = 1.6815581571897805e-44",
                     "  pt:\n    x = -2\n    y = 9", '  name = "hello"', "  d = 1.5", "  q = -40", "  b = 1", "  read = 3",
                     "  none = 0x00000000"):
            assert want in text, want
        assert "\n  at = 01 00 00 00 02 00 00 00" + " 00" * 16 + "  (pos_t[3])\n" in text, text  # records: hex and the type
        assert re.search(r'^st\.name = "hello"  \(char\[8\] @ 0x00b', text, re.M)
        assert re.search(r"^st\.at\[1\]\.id = 0  \(int @ ", text, re.M)
        assert re.search(r"^st\.list->v = 5  \(int @ ", text, re.M) and re.search(r"^st\.list->next->v = 7  \(int @ ", text, re.M)
        assert re.search(r"^st\.list->next->next->v: NULL pointer at 0x00b", text, re.M)
        assert "g_flag = 4  (volatile unsigned char @ 0x0097cae4)" in text
        assert re.search(r"^g_stub = 9  \(volatile unsigned char @ 0x00b", text, re.M)
        assert re.search(r"^other\.c:fx = 2  ", text, re.M) and re.search(r"^main\.c:fx = 1  ", text, re.M)
        # One round per -> level; the first also checks the payload, and only the first.
        assert [len(r) for r, _ in calls] == [3, 2, 1, 9] and calls[0][1] == [base, len(image)] and not any(p for _, p in calls[1:])
        def refuses(names, why, build=out, dev=device):
            try: q.peek(names, build, dev)
            except ValueError as e: assert why in str(e), e
            else: raise AssertionError(f"peek {names} accepted")
        refuses(["fx"], "fx is defined in main.c, other.c: name one, as main.c:fx")
        refuses(["st.nope"], "probing patch/main.c: no member named 'nope'")
        refuses(["nothing"], "probing patch/main.c: use of undeclared identifier 'nothing'")
        refuses(["main_use"], "field 'v' declared as a function")
        refuses(["st"], "the device doesn't run", dev=lambda reads, payload=None: ("0" * 64, [b""] * len(reads)))
        memory.pop(0x97cae4)
        assert q.peek(["g_flag"], out, device)[0] == ["g_flag: can't read 1 bytes at 0x0097cae4"]
        # The source changed since the build: st's size in the probe no longer matches patch.elf's.
        (root / "patch/main.c").write_text((root / "patch/main.c").read_text().replace("*none;", "*none; int added;"))
        refuses(["st.flag"], "st is ")
        saved_build = os.environ.pop("Q2_BUILD", None)
        refuses(["st"], "set Q2_BUILD", build=None)
        if saved_build is not None: os.environ["Q2_BUILD"] = saved_build
        q.ROOT, q.PEEK_SOURCE = pathlib.Path(__file__).resolve().parents[2], "navigation.c"


@pytest.fixture
def m1(monkeypatch):
    """An M1 Plus: is_m1 answers yes, and every script handed to `sh` is recorded."""
    sent = []
    monkeypatch.setattr(q, '_M1', True)
    monkeypatch.setattr(q, 'input_path', lambda kind: '/dev/in')
    monkeypatch.setattr(q, 'shell', lambda cmd, data=b'', *a, **k: sent.append((cmd, data)))
    return sent


@pytest.mark.parametrize('argv,message', [
    (['tap', '320', '0'], r'^coordinates must be x=0..319, y=0..479$'),
    (['tap', '0', '480'], r'^coordinates must be x=0..319, y=0..479$'),
    (['tap', '1', '2', '0'], r'^tap hold must be 1..10000 ms$'),
    (['tap', '1', '2', '10001'], r'^tap hold must be 1..10000 ms$'),
    (['swipe', '0', '0', '320', '0'], r'^coordinates must be x=0..319, y=0..479$'),
    (['swipe', '0', '480', '0', '0'], r'^coordinates must be x=0..319, y=0..479$'),
    (['swipe', '0', '0', '1', '1', '49'], r'^swipe duration must be 50..5000 ms$'),
    (['swipe', '0', '0', '1', '1', '5001'], r'^swipe duration must be 50..5000 ms$'),
    (['knob', '1', '--step-ms', '1001'], r'^--step-ms must be 0..1000$'),
    (['knob', '0'], r'^knob turn must be -100..100 detents, not 0$'),
    (['knob', '101'], r'^knob turn must be -100..100 detents, not 0$'),
])
def test_m1_input_errors(m1, argv, message):
    with pytest.raises(ValueError, match=message):
        q.main(argv)
    assert not m1


def test_m1_input_bounds(m1):
    for argv in (['tap', '319', '479', '1'], ['tap', '0', '0', '10000'], ['swipe', '0', '0', '319', '479', '50'],
                 ['swipe', '0', '0', '1', '1', '5000'], ['knob', '100', '--step-ms', '1000'], ['knob', '-100', '--step-ms', '0']):
        assert q.main(argv) == 0, argv
    assert len(m1) == 6 and all(cmd == 'sh' for cmd, _ in m1)


def test_q2_has_no_knob(monkeypatch):
    monkeypatch.setattr(q, 'shell', lambda *a, **k: pytest.fail('a Q2 knob reached the device'))
    with pytest.raises(ValueError, match=r'^the Q2 has a wheel: use wheel N$'):
        q.main(['knob', '1'])


def test_m1_swipe_sends_only_the_frames_that_move():
    # A 2-pixel drag over ten frames moves twice; the frames between repeat the point and are dropped.
    moves = [q.decode_events(b) for b in q.m1_swipe(5, 5, 5, 7, 120)[2:-1]]
    assert [[e[2:] for e in b] for b in moves] == [[(q.EV_ABS, q.ABS_Y, 6), (q.EV_SYN, 0, 0)], [(q.EV_ABS, q.ABS_Y, 7), (q.EV_SYN, 0, 0)]]
    assert q.m1_swipe(5, 5, 5, 5) == q.m1_tap(5, 5)  # no move at all: a tap


def test_main_peek(monkeypatch, capsys):
    asked = []
    replies = [(['st.a = 1', 'st.b = 2'], 0), (['st.a = 1', 'st.c: NULL pointer at 0x00b00010'], 1)]
    monkeypatch.setattr(q, 'peek', lambda names: asked.append(names) or replies.pop(0))
    assert q.main(['peek', 'st.a', 'st.b']) == 0 and capsys.readouterr().out == 'st.a = 1\nst.b = 2\n'
    assert q.main(['peek', 'st.a', 'st.c']) == 1 and capsys.readouterr().out.endswith('NULL pointer at 0x00b00010\n')
    assert asked == [['st.a', 'st.b'], ['st.a', 'st.c']]


def test_elf_sections_wants_a_32_bit_little_endian_elf():
    for data in (b'', b'\x7fELF\x02\x01' + bytes(64), b'\x7fELF\x01\x02' + bytes(64)):
        with pytest.raises(ValueError, match=r'^not a 32-bit little-endian ELF$'):
            q.elf_sections(data)


def test_peek_layouts_ending_on_a_field():
    # clang's dump cut off after the value's last field, with no [sizeof=…] line to end it
    dump = "*** Dumping AST Record Layout\n         0 | struct peek_v3\n         0 |   int v"
    assert q.peek_layouts(dump) == {3: {"type": "int", "name": "v", "offset": 0, "bits": None, "children": []}}


def test_peek_value_short_array_and_record():
    assert q.peek_value("int[2]", struct.pack("<ii", 1, -2)) == "[1, -2]"  # PEEK_SHOWN or fewer: no "… more"
    assert q.peek_value("struct pos", b"\x01\x02") == "01 02"  # a record is a hex dump


@pytest.mark.parametrize('macros', [{"g": "h", "h": "g"}, {"g": "(g_base + 4)"}])
def test_peek_address_unresolved(macros):
    # a #define that renames in a circle, or to an expression that is no address
    with pytest.raises(ValueError, match=r'^g is neither a payload symbol in out/patch.elf nor a demo global$'):
        q.peek_address("g", "main.c", {}, macros, 4, "out")


def test_peek_compile_needs_clang(monkeypatch):
    def missing(*a, **k):
        raise FileNotFoundError("clang")
    monkeypatch.setattr(subprocess, 'run', missing)
    with pytest.raises(ValueError, match=r'^peek needs clang: run it inside nix develop$'):
        q.peek_compile("navigation.c", [(0, "st", "", [])], [])


def test_peek_device(monkeypatch):
    sent, reply = [], [b'']
    monkeypatch.setattr(q, 'shell', lambda cmd, data=b'': sent.append((cmd, data)) or reply[0])
    # the payload's 8 KB from 16 bytes into its page take three pages; its digest, then a line per read
    reply[0] = b'c0ffee  -\n0102\n\n'
    assert q.peek_device([(0x10, 2), (0x20, 1)], (0x1010, 0x2000)) == ('c0ffee', [b'\x01\x02', b''])
    (cmd, script), = sent
    assert cmd == 'sh' and script.decode().splitlines() == [
        'p=$(pidof demo)', '[ -n "$p" ] || { echo none; exit; }', 'm=/proc/$p/mem',
        'dd if=$m bs=4096 skip=1 count=3 2>/dev/null | tail -c +17 | head -c 8192 | sha256sum',
        "dd if=$m bs=1 skip=16 count=2 2>/dev/null | xxd -p | tr -d '\\n'; echo",
        "dd if=$m bs=1 skip=32 count=1 2>/dev/null | xxd -p | tr -d '\\n'; echo"]
    reply[0] = b'ff\n'
    assert q.peek_device([(4, 1)]) == (None, [b'\xff']) and b'sha256sum' not in sent[-1][1]
    reply[0] = b'none\n'
    with pytest.raises(ValueError, match=r"^demo isn't running$"):
        q.peek_device([(4, 1)])
    reply[0] = b'01\n'
    with pytest.raises(ValueError, match=r"^unexpected reply reading demo's memory$"):
        q.peek_device([(4, 1), (8, 1)])


def test_peek_wants_a_build_directory(tmp_path):
    with pytest.raises(ValueError, match=r"isn't a build directory: "):
        q.peek(["st"], tmp_path)
    (tmp_path / "manifest.json").write_text("{")
    (tmp_path / "patch.elf").write_bytes(b"")
    with pytest.raises(ValueError, match=r"isn't a build directory: "):
        q.peek(["st"], tmp_path)


@pytest.mark.parametrize('manifest,ipod,m1', [({"variant": "ipod"}, 1, False), ({"variant": "stock"}, 0, False),
                                              ({"variant": "stock", "model": "Shanling M1 Plus"}, 0, True)])
def test_peek_compiles_as_the_build_did(tmp_path, monkeypatch, manifest, ipod, m1):
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    (tmp_path / "patch.elf").write_bytes(b"")
    monkeypatch.setattr(q, 'elf_symbols', lambda elf: {})
    with pytest.raises(ValueError, match=r'^no patch/nofile\.c$'):
        q.peek(["nofile.c:x"], tmp_path)
    flags = []
    def compile(source, entries, f, defines=False):
        flags.extend(f); raise ValueError("compiled")
    monkeypatch.setattr(q, 'peek_compile', compile)
    with pytest.raises(ValueError, match=r'^compiled$'):
        q.peek(["navigation.c:x"], tmp_path)
    assert f"-DIPOD={ipod}" in flags and flags[len(flags) - 2 - m1:] == ["-I", str(tmp_path)] + ["-DM1PLUS=1"] * m1
    assert "-O0" in flags and not {"-Oz", "-Wall", "-Wextra", "-Werror"} & set(flags)
