#!/usr/bin/env python3
"""test/hci_ao.py's output cases on V2.3's hciplayer, at V2.3's addresses (m1plus.PLAYER_PROFILE's dac_release,
ao_init_slot, ao_uninit_slot, usb_buffer and the globals they read), in the real player on test/hci_emu.py as on the Q2.

A natural change at another format reopens at what the file is, and one at the same format keeps the PCM whole; a kept
PCM that runs dry before the first write moves past hw_ptr (ao_write); a resume after a pause on the jack replays the
ring's frames from the fade (dac_resume); a natural start that skipped demo's mute waits for the line before frames
(dac_ioctl), and a natural end out of DSD sets ao_uninit's word. Two of V2.3's own: a USB DAC's buffer is 500 ms, not
stock's 100 ms (usb_buffer), and on a USB DAC that negotiated 48 kHz for a 44.1 kHz album the next track's same request
keeps the PCM open (ao_init's held request) where stock closes and reopens it. The jacks' DAC never stays muted after a
natural start, whatever follows it (unmuted). Bluetooth's cases compare a cold change
with a preload through stock's resampler on both routes, so they need no carry (2.6, round 2 step 7). With Crossfeed and
Night Listening off every byte is as without them, and on, neither a gapless join nor a seek loses a frame, nor do
Crossfade, a new rate, a short track, a pause or AirPlay's mute.
Usage: test/m1plus/ao.py BUILD_DIR [PLAYER]  (PLAYER: another V2.3 hciplayer, e.g. BUILD_DIR/peq/stock-hciplayer, to
see stock fail). CASES=name,... runs only those. Needs ffmpeg on PATH, as test/hci_ao.py: gates.py's step puts
nixpkgs' there."""
import array, os, pathlib, shutil, signal, struct, sys, traceback
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]/'tools'))
from build import sha
from m1plus import M1PLUS_PLAYER_SHA, PLAYER_PROFILE as P
import hci_ao as h
import hci_emu  # 1.9.1: Emu(auth_off=True) hooks hci_emu.AUTH, not the runner's

# V2.3's twins of hci_ao.py's V1.32 addresses
hci_emu.AUTH = 0x4308ac                 # the licence check, as player_faults.py's
h.WAY, h.NEXT_FLAG = P['output_way'], P['next_flag']
h.STOCK_UNINIT = P['stock_ao_uninit']
h.RG_PLAY = 0x45cc1c                    # replaygain's play, stored by its open at 0x45cb9c
h.HOLD_AFTER = P['exit_hold'][0] + 8    # past exit_hold's jal and its delay slot, as V1.32's 0x4226dc
failures = []


def usb_buffer():
    """The buffer time ao_alsa's init asks for (set_buffer_time_near): 500 ms on every way; stock cuts USB's to 100."""
    got = {}
    for way in 0, 2:
        p = h.Player(way)
        p.song('a44.flac')
        assert p.until(lambda: p.e.pcm and p.e.pcm.appl > 0, 3), way
        got[way] = p.e.pcm.buffer_us
    print(f'  buffer time by way: {got}')
    assert got == {0: 500000, 2: 500000}, got
    print('USB DAC: the PCM keeps its 500 ms buffer, as the jack.')


def held_request():
    """A USB DAC that takes only 48 kHz: a 44.1 kHz album's next track asks again for 44.1, and ao_init asks for what the
    DAC gave last time, so the PCM stays open. A cold natural change (no preload, no mark: USB has no demo mute) and a
    skip while playing. Stock compares the request with what the DAC negotiated, and reopens each time."""
    for how in 'natural', 'skip':
        p = h.Player(2, 48000)
        p.song('a44.flac')
        if how == 'natural':
            assert p.until(p.ended, 8)
        else:
            p.run(0.6)
        p.song('b44.flac')
        p.run(h.SECONDS + 0.8)
        opens = [k for _, n, k in p.e.events if n == 'pcm_open']
        print(f'  {how}: {len(p.e.streams)} PCM(s), rates {[s.rate for s in p.e.streams]}')
        assert len(p.e.streams) == 1 and p.e.pcm.rate == 48000 and len(opens) == 1, (how, len(p.e.streams), len(opens))
    print('USB DAC at 48 kHz only: a 44.1 kHz album keeps one PCM across a natural change and a skip.')


class DacEmu(h.KernelEmu):
    """The jacks' mute, one for demo and hciplayer: the last 0xc0044d1f either sent."""
    dac = 0
    def sys_ioctl(self, fd, req, arg, unused):
        if req == 0xc0044d1f: DacEmu.dac = self.r32(arg)
        return super().sys_ioctl(fd, req, arg, unused)


class Demo(h.Player):
    """demo's side of the mute at V2.3's calls and sleeps: the start routine (0x5d6d08), Pause and Stop."""
    def __init__(self, xfade=0):
        DacEmu.dac = 0
        super().__init__()
        if xfade: (self.e.tmp/'tmp_q2xfade').write_bytes(struct.pack('<i', xfade))
    def mute(self, value=1):
        DacEmu.dac = value
        self.run(0.15)
    def start(self, name, natural=False):  # from the idle player: start_mute, start_sleep
        word = self.e.tmp/'tmp_q2press'
        if natural: self.mark()
        else:
            if word.exists() and not word.read_bytes()[0] & 1: word.write_bytes(bytes(4))
            self.mute()
        self.song(name)
    def skip(self, name):  # with the player running: 0x5d7080, set-nexturl
        self.press()
        self.mute()
        self.e.send_cmd('{set-nexturl\\/mnt/mmc/%s|ss=0|0|0|1|17|90}' % name)
    def pause(self):
        self.mute()
        self.e.send_cmd('{mcl-pause\\null}')
    def play(self): self.e.send_cmd('{mcl-play\\null}')
    def stop(self):
        self.mute()
        self.e.send_cmd('{mcl-stop\\null}')
        self.run(0.2)
    def heard(self, what):
        before = self.e.pcm.appl
        self.run(0.4)
        pcm = self.e.pcm
        assert pcm.state == 3 and pcm.appl != before and DacEmu.dac == 0, (what, pcm.state, before, pcm.appl, DacEmu.dac)


def unmuted():
    """A natural start leaves demo's mute off, and a kept PCM never touches the line, so a mute landing around it must still
    be lifted: at the same format (kept) and another (reopened), right after the mark, during the drain and once it plays."""
    kernel, h.KernelEmu, done = h.KernelEmu, DacEmu, 0
    def after(second, wait=0, first='a44.flac', xfade=0):
        nonlocal done
        p = Demo(xfade)
        p.start(first)
        if xfade:
            p.run(0.3)
            p.e.send_cmd('{mcl-seteq\\0|0|0|0|0|0|0|0|0|0|1}')
        assert p.until(p.ended, 8), first
        p.start(second, natural=True)
        p.run(wait)
        done += 1
        return p
    try:
        for second in 'g44.flac', 'h48.flac':
            p = after(second); p.run(1); p.heard(('natural', second))
            assert len(p.e.streams) == (1 if second == 'g44.flac' else 2), second
            for wait in 0, 0.1, 0.6:
                p = after(second, wait); p.skip('f44.flac'); p.run(1.2); p.heard(('skip', second, wait))
                p = after(second, wait); p.pause(); p.run(1); assert p.e.pcm.state == 6; p.play(); p.run(0.6); p.heard(('pause', second, wait))
                p = after(second, wait); p.stop(); p.start('f44.flac'); p.run(1); p.heard(('stop', second, wait))
                for way in 1, 2:  # the output changed away and back, demo's stop around each
                    p = after(second, wait); p.stop(); p.e.w32(h.WAY, way); p.song('f44.flac'); p.run(0.8)
                    p.stop(); p.e.w32(h.WAY, 0); p.start('g44.flac'); p.run(1); p.heard(('way', way, second, wait))
            # The mark unspent: the file won't open, and the next start is the error's skip (muted) or a natural one.
            p = after('missing.flac', 0.02); p.start(second); p.run(1); p.heard(('unplayable, skip', second))
            p = after('missing.flac', 0.02); p.start(second, natural=True); p.run(1); p.heard(('unplayable, natural', second))
        for second in 'g44.flac', 'h48.flac':
            p = after(second, 0.8, 'f44.flac', 2); p.heard(('Crossfade', second))
            p = after(second, 0.1, 'f44.flac', 2); p.skip('f44.flac'); p.run(1.2); p.heard(('Crossfade, skip', second))
        # Pause mutes, then sleeps on the thread that makes the natural change (on_wm_idle_status), so a song ending in that
        # sleep has the pause sent before the next one's start: hciplayer starts it paused, and Play lifts the mute.
        p = Demo(); p.start('a44.flac'); assert p.until(p.ended, 8); end = p.e.clock
        for second in 'g44.flac', 'h48.flac':
            p = Demo(); p.start('a44.flac'); p.run((end - p.e.clock) / 1e9 - 0.08); assert not p.ended()
            p.pause(); assert p.ended(); p.start(second, natural=True); p.run(1); assert p.e.pcm.state == 6
            p.play(); p.run(0.6); p.heard(('pause over the end', second))
        for wait in 0, 1:  # the queue's end, then a pick
            p = Demo(); p.start('a44.flac'); assert p.until(p.ended, 8); p.run(wait); p.start('g44.flac'); p.run(1); p.heard(('end', wait))
        p = Demo(); p.start('a44.flac'); assert p.until(p.ended, 8)
        p.mute(); p.song('b44.flac'); p.run(0.4)
        assert DacEmu.dac == 0 and len(p.e.streams) == 2  # an unmarked start reopens, and that lifts the mute
    finally: h.KernelEmu = kernel
    print(f'DAC: {done} natural starts, then a skip, pause, stop, another output, an unplayable file or Crossfade: unmuted and playing.')


def put(p, name, value):
    (p.e.tmp/name).write_bytes(struct.pack('<i', value))
class SettingsEmu(h.KernelEmu):
    """The player maps a copy of each file. Follow its mappings across filter instances."""
    def __init__(self, *args, **kwargs):
        self.settings = {}
        super().__init__(*args, **kwargs)

    def _mmap(self, addr, length, prot, flags, fd, off):
        mapped = super()._mmap(addr, length, prot, flags, fd, off)
        path = self.fds.get(fd, {}).get('path')
        if path in (b'/tmp/q2mono', b'/tmp/q2swap'):
            self.settings[path] = mapped
        return mapped


h.KernelEmu = SettingsEmu


def eq_on(p, *bands):
    """An EQ preset of these (Hz, dB), or a flat one, in the chain; again for a live change."""
    rows = [(1, 0, f, g, 0.7) for f, g in bands]
    preset = lambda rows, off: struct.pack('<2id', len(rows), off, 0) + b''.join(
        struct.pack('<2i3d', *r) for r in rows + [(1, 0, 1000, 0, 1)] * (30 - len(rows))) + struct.pack('<dH6B', 0, 2, *[0] * 6)
    (p.e.tmp/'mnt_data_peq-active').write_bytes(b'Q2PEQ03\0' + struct.pack('<2i', 2, 0) + preset(rows, 0) + preset([(1, 0, 1000, 0, 1)] * 3, 0))
    p.e.send_cmd('{mcl-seteq\\0|0|0|0|0|0|0|0|0|0|1}')
def everything(p):
    """All that left the player, every PCM's chunks in order."""
    return b''.join(h.written(c) for pcm in p.e.streams for c in (*pcm.epochs, pcm.chunks))


# What peq_player.c's play does besides the effects, each run (way, then the script).
def off_plain(p, name='n1.flac'):
    eq_on(p); p.song(name); p.run(2)
def off_mp3(p): off_plain(p, 'c1.mp3')
def off_192(p): off_plain(p, 'a192.flac')
def off_mono_song(p): off_plain(p, 'd44.flac')
def off_eq_live(p):
    eq_on(p, (100, 6), (3000, -4)); p.song('n2.flac'); p.run(0.8)
    eq_on(p, (200, -5)); p.run(0.8)
    eq_on(p); p.run(1.8)
def off_gapless(p):
    eq_on(p, (60, 6)); p.preloaded('n1.flac', 'n2.flac'); p.run(1.5)
def off_mono_swap(p):
    eq_on(p, (60, 6)); put(p, 'tmp_q2mono', 1); put(p, 'tmp_q2swap', 1); p.song('n2.flac')
    for mono, swap in (2, 1), (3, 0), (0, 1), (0, 0):
        p.run(0.5)
        p.e.w32(p.e.settings[b'/tmp/q2mono'], mono)
        p.e.w32(p.e.settings[b'/tmp/q2swap'], swap)
    p.run(1.5)
def off_seek(p):
    eq_on(p, (60, 6)); p.song('n20.flac'); p.run(1)
    for to in 7, 2: p.press(); p.e.send_cmd('{mcl-seek\\%d}' % to); p.run(1.2)
def off_crossfade(p):
    put(p, 'tmp_q2xfade', 1000); eq_on(p, (60, 6)); p.song('n5.flac'); assert p.until(p.ended, 8); p.song('n6.flac'); p.run(4)
def off_mute(p):  # AirPlay's: demo holds the earphones' volume, then gives it back
    tap = bytearray(160 + 262144 * 4)
    tap[:8] = struct.pack('<2I', 0x31544351, len(tap)); tap[144:148] = struct.pack('<i', -1)
    (p.e.tmp/'tmp_q2cast').write_bytes(tap)
    eq_on(p, (60, 6)); p.song('n2.flac'); p.run(0.7)
    volume = p.e.r32(h.ps.get('cs') or h.ps['cs.0']) + 144  # cs.t, its first word, which the compiler may keep apart
    p.e.w32(volume, 40); p.run(0.8); p.e.w32(volume, 0xffffffff); p.run(2)
    assert bytes(4 * 22050) in everything(p), 'never muted'
def off_dsd(p):
    eq_on(p, (60, 6)); p.song('n1.flac'); assert p.until(p.ended, 8); p.song('z.dsf'); p.run(1.5); p.song('n1.flac'); p.run(1)
OFF = (off_plain, off_mp3, off_192, off_mono_song, off_eq_live, off_gapless, off_mono_swap, off_seek, off_crossfade, off_mute, off_dsd)
FILES = 'tmp_q2crossfeed', 'tmp_q2nightlisten'
def ran(script, way=0, **words):
    p = h.Player(way) if not way else h.heard(way)
    for name in 'tmp_q2mono', 'tmp_q2swap', 'tmp_q2cast': (p.e.tmp/name).unlink(missing_ok=True)
    for name, value in words.items(): put(p, name, value)
    script(p)
    return everything(p)
def effects_off():
    """Crossfeed's and Night Listening's files absent, then holding Off: every byte alike, whatever else play does. The
    digests are for another build's player, whose own run prints them."""
    for script in OFF:
        for way in (0, 1, 2) if script in (off_eq_live, off_gapless, off_seek) else (0,):
            none = ran(script, way)
            zero = ran(script, way, **dict.fromkeys(FILES, 0))
            print(f'  {script.__name__[4:]} on way {way}: {len(none)} bytes, {sha(none)[:16]}', flush=True)
            assert any(none) and none == zero, (script.__name__, way)
    for name in 'tmp_q2mono', 'tmp_q2swap', 'tmp_q2cast': (h.work/'tmp'/name).unlink(missing_ok=True)


def on_rates(p):
    eq_on(p, (60, 6)); p.preloaded('n1.flac', 'b48.flac'); p.run(1.7)
    for name in 'c96.flac', 'd44.flac', 'n1.flac': p.song(name); p.run(1.7)
def on_short(p):
    eq_on(p); p.preloaded('t100.flac', 't400.flac'); p.run(0.5)
    for name in 't100.flac', 't100.flac', 'n1.flac': p.song(name); p.run(0.4)
    p.run(1.3)
def on_crossfade_rate(p):
    put(p, 'tmp_q2xfade', 1000); eq_on(p); p.song('n5.flac'); assert p.until(p.ended, 8); p.song('h48.flac'); p.run(4)
def on_pause(p):
    eq_on(p); p.song('n2.flac'); p.run(0.8); p.press(); p.e.send_cmd('{mcl-pause\\null}'); p.run(0.5)
    assert p.e.pcm.state == 6; p.e.send_cmd('{mcl-play\\null}'); p.run(3)
def effects_on():
    """Everything at its highest, through Crossfade, new rates, short tracks, a pause and AirPlay's mute: as many frames as with
    it all Off, and heard in every part that isn't silent, so nothing on the way drops a frame or an effect."""
    for script, ways in (off_crossfade, (0,)), (on_crossfade_rate, (0, 1)), (on_rates, (0, 1, 2)), (on_short, (0, 1)), (on_pause, (0, 2)), (off_mute, (0,)):
        for way in ways:
            off, on = (ran(script, way, **dict(zip(FILES, words))) for words in ((0, 0), (21 << 3 | 1 << 8 | 2 << 9 | 3, 2)))
            assert any(off) and len(on) == len(off), (script.__name__, way, len(on), len(off))
            part = len(off) // 64 * 4  # 16 of them
            same = [i for i in range(0, len(off), part) if any(off[i:i + part]) and on[i:i + part] == off[i:i + part]]
            print(f'  {script.__name__.split("_", 1)[1]} on way {way}: {len(on)} bytes, unchanged parts {same}', flush=True)
            assert not same, (script.__name__, way, same)
    for name in FILES + ('tmp_q2cast',): (h.work/'tmp'/name).unlink(missing_ok=True)


def ints(data, width):
    kind = {2: 'h', 4: 'i'}[width]
    return array.array(kind, data[:len(data) // width * width])
def effects_seam():
    """One noise cut in two files, played gapless with Crossfeed, Stereo Width, and Smart Width with Dynamics: the whole
    file's output, so the filters' memory crosses the join and no frame is lost or repeated. With Night Listening it is
    within 1 %, as its steps start again at a block's edge. A seek keeps every frame's place too: as many as without
    effects, nothing in its silence and no jump after it, and past 50 ms Crossfeed and Stereo Width play it as straight."""
    make = lambda *args: h.subprocess.run(['ffmpeg', '-v', 'error', '-y', *args], check=True)
    noise = lambda seconds, seed: ['-f', 'lavfi', '-i', f'anoisesrc=d={seconds}:c=pink:r=44100:seed={seed}:a=0.4']
    for name, seconds in ('wide.flac', 5), ('wide20.flac', 20):  # its channels apart, or width has nothing to widen
        make(*noise(seconds, 31), *noise(seconds, 32), '-filter_complex', '[0][1]amerge=inputs=2', '-ac', '2', '-sample_fmt', 's32', '-c:a', 'flac', h.aud/name)
    for name, a, b in ('s0.flac', 0, 176400), ('s1.flac', 0, 88200), ('s2.flac', 88200, 176400):
        make('-i', h.aud/'wide.flac', '-af', f'atrim=start_sample={a}:end_sample={b}', '-sample_fmt', 's16', '-c:a', 'flac', h.aud/name)
    def whole(p): eq_on(p); p.song('s0.flac'); p.run(5)
    def cut(p):
        eq_on(p); p.song('s1.flac'); p.run(0.2); p.gapless('s2.flac'); assert p.until(p.ended, 5); p.run(3.5)
        assert len(p.e.streams) == 1 and not p.e.pcm.lost
    dry = ints(ran(whole), 2)
    for on, off_by in ({FILES[0]: 3}, 0), ({FILES[0]: 1 << 3}, 0), ({FILES[0]: 21 << 3 | 1 << 8 | 2 << 9}, 0), ({FILES[0]: 3, FILES[1]: 2}, 0.01):
        a, b = (ints(ran(script, **on), 2) for script in (whole, cut))
        assert len(a) == len(b) == len(dry) == 2 * 176400, (len(a), len(b), len(dry))
        worst, changed = (max(abs(x - y) for x, y in zip(a, other)) for other in (b, dry))
        print(f'  gapless, {on}: within {worst} of 32768 of the whole file; the effects change it by {changed}')
        assert worst <= off_by * max(map(abs, a)) and changed > 500, (on, worst, changed)
    def seek(p):
        eq_on(p); p.song('wide20.flac'); p.run(2.5); p.press(); p.e.send_cmd('{mcl-seek\\9}'); p.run(1.5)
    def straight(p): eq_on(p); p.song('wide20.flac'); p.run(12)
    dry = ints(ran(seek), 4)  # wide20 is 24-bit
    still = lambda s: next(i for i in range(0, len(s), 2) if not any(s[i:i + 4000]))
    gap = still(dry)  # the seek's silence, 250 ms
    start = next(i for i in range(gap, len(dry)) if dry[i]) & ~1
    for word in 3 | 21 << 3, 3 | 21 << 3 | 1 << 8 | 2 << 9:  # Crossfeed High at 145%, then with Smart Width and Dynamics High
        wet, want = (ints(ran(script, **{FILES[0]: word}), 4) for script in (seek, straight))
        assert len(wet) == len(dry) and still(wet) == gap and not any(wet[gap:start]), (word, len(wet), len(dry), gap, still(wet), start)
        loud = lambda s: max(map(abs, s[start:start + 2 * 2205]))  # Dynamics lifts a first sound by up to 40 %, as a song's start
        assert loud(wet) <= 1.45 * loud(dry), (word, 'a jump after the seek', loud(wet) / loud(dry))
        if word >> 8: continue  # Dynamics hears the level afresh
        rest = wet[start + 2 * 2205:start + 2 * 24255]
        at = next((o for o in range(2 * 8 * 44100, 2 * 10 * 44100, 2) if want[o:o + 64] == rest[:64]), None)
        assert at is not None and rest == want[at:at + len(rest)], at
        print(f'  seek: {len(wet) // 2} frames with and without; from 50 ms after it, the song at {at / 2 / 44100 - 0.05:.3f} s as played straight')


CASES = (*h.CASES, usb_buffer, held_request, unmuted, effects_off, effects_on, effects_seam)


if __name__ == '__main__':
    stock = sha((h.build/'peq'/'stock-hciplayer').read_bytes())
    assert stock == M1PLUS_PLAYER_SHA, f'not an M1 Plus build: {stock}'
    print(f'player: {h.player}', flush=True)
    only = set(filter(None, os.environ.get('CASES', '').split(',')))
    signal.alarm(3000)  # a spinning player fails the run
    h.setup()
    for case in CASES:
        if only and case.__name__ not in only: continue
        try:
            case()
            print(f'ok   {case.__name__}', flush=True)
        except Exception as e:
            traceback.print_exc()
            print(f'FAIL {case.__name__}: {e!r}'[:400], flush=True)
            failures.append(case.__name__)
    assert not failures, f'{len(failures)} failed: {failures}'
    shutil.rmtree(h.work, ignore_errors=True)
    print('ao: all passed')
