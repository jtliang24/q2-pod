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
with a preload through stock's resampler on both routes, so they need no carry (2.6, round 2 step 7).
Usage: test/m1plus/ao.py BUILD_DIR [PLAYER]  (PLAYER: another V2.3 hciplayer, e.g. BUILD_DIR/peq/stock-hciplayer, to
see stock fail). CASES=name,... runs only those. Needs ffmpeg on PATH, as test/hci_ao.py: gates.py's step puts
nixpkgs' there."""
import os, pathlib, shutil, signal, struct, sys, traceback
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


# Night Listening (2.0.6) is not ported: the M1's player builds without its lift (peq_player.c's !M1PLUS block).
NOT_PORTED = {'night_listening': "2.0.6 Night Listening (the M1's player has no lift)"}
CASES = (*(c for c in h.CASES if c.__name__ not in NOT_PORTED), usb_buffer, held_request, unmuted)


if __name__ == '__main__':
    stock = sha((h.build/'peq'/'stock-hciplayer').read_bytes())
    assert stock == M1PLUS_PLAYER_SHA, f'not an M1 Plus build: {stock}'
    print(f'player: {h.player}', flush=True)
    only = set(filter(None, os.environ.get('CASES', '').split(',')))
    signal.alarm(3000)  # a spinning player fails the run
    h.setup()
    for reason in NOT_PORTED.values(): print(f'NOT PORTED: {reason}', flush=True)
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
