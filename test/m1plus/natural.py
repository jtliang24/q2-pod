#!/usr/bin/env python3
"""test/hci_natural.py's natural changes on V2.3's hciplayer, at V2.3's addresses (m1plus.PLAYER_PROFILE): the fixes
tools/m1plus.py patch_player ports from tools/peq.py, run in the real player on test/hci_emu.py as on the Q2.

A next file no demuxer knows leaves the song playing to its last frame, then reports (PROBE_STOP, STOP_SITES,
STOP_FILL); a stop landing in that open still stops. A next file that ends as it starts sends its exit no sooner than
300 ms after the song's (EXIT_HOLD): the FLAC cut inside its metadata reached by a natural change, G3, is one. A header
that understates the length cuts nothing, and an MP3's frame count ends the junk after it (FORCED_EOF). A preload the
song outran or the queue closed is dropped (PRELOAD_*, COLD_CLEAR), and one closed once open is freed (PRELOAD_SPAWN,
PRELOAD_TAKEN). A FLAC seek near the end keeps that end (FLAC_GATE, SEEK_NOSYNC, SEEK_WORDS).
Usage: test/m1plus/natural.py BUILD_DIR [PLAYER]  (PLAYER: another V2.3 hciplayer, e.g. BUILD_DIR/peq/stock-hciplayer,
to see stock fail). CASES=name,... runs only those (hci_natural.py's function names). Needs ffmpeg and flac on PATH,
as test/hci_natural.py: gates.py's natural step puts nixpkgs' there."""
import os, pathlib, shutil, sys, traceback
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]/'tools'))
from build import sha
from m1plus import M1PLUS_PLAYER_SHA, PLAYER_PROFILE as P
import hci_natural as n
import hci_emu  # 1.9.1: Emu(auth_off=True) hooks hci_emu.AUTH, not the runner's

# V2.3's twins of hci_natural.py's V1.32 addresses: the profile's where it has them; the rest found as the first checks
# found the sites (work/unported/r2/2.1a), a 49-word window matched at the same delta as the code around them
hci_emu.AUTH = 0x4308ac                   # the licence check, as player_faults.py's
n.STOP, n.NEXT, n.LENGTH = P['stop_flag'], P['preload_state'], P['length_addr']
n.COLD_PATH, n.FREE_PRELOAD = P['cold_clear'][0], P['preload_free']
n.LAVF_CHECK, n.LAVF_PREFERRED = 0x4af794, 0x4b016c  # V1.32's less 0x540
n.STOP_READ = 0x422428                    # lw $a1, 0x2070($s2), V1.39's at the same address
n.FORCED = (0x48647c, 0x486484)           # the probe loop's, V1.32's less 0x540
n.ISO_STOP, n.AAC_STOP, n.ASF_STOP = (a for a, _, _ in P['stop_sites'])
n.ISO_TOC, n.ISO_ZEROS = 0x46a530, (0x46c238, 0x46a3b0)  # V1.32's 0x46a010 (less 0x410); its two jal targets
n.DAC_HELPER = 0x43b7a4                   # V1.32's 0x43b280
# V2.3's list tries lavf ahead of the DSD checks (stock's order): a thread that gives up at one has met lavf first.
# A junk .iso or .dff its forced check (0x48647c) let by meets lavf, too, and the thread gives up there
n.LAVF_LAST = False


def g3():
    """2.8: the natural change onto cutblock.flac, a FLAC cut where its next metadata header should be. Its preload
    succeeds, the song's end swaps it in, it ends at once, and stock sends both exits in one 10 ms poll: demo keeps
    the newest status only, so the queue sat on it at 00:00 until a key. Now they come at least 0.3 s apart."""
    n.next_ends_at_once('cutblock.flac', 0.3)


CLOSE = '{mcl-closegapless\\null}'
CONTEXT = P['preload_ctx']  # the preload's context, its demuxer at + 0x28
OPEN_FLAG = 0xb11fe4       # stock's "the preload's context is open"
TAKEN = 0x4222f8           # the swap, just past its clear of that flag
OPEN_STORE = 0x42bb84      # the preload thread's store of 1 to it, after its state's


def preloaded(p, name):
    """set-gapless, then until its thread is done: open once, ready."""
    p.gapless(name)
    return p.until(lambda: p.e.r32(n.NEXT) == 2, 1) and p.fds(name) == 1


def files(p):
    return sum(1 for f in p.e.fds.values() if f.get('path', b'').endswith(b'.flac'))


def played(p, label, *names):
    """The output is these songs whole, in order, with no underrun."""
    p.until(lambda: p.frames() >= len(names) * n.N, len(names) * n.SECONDS + 3)
    want = b''.join(map(n.source, names))
    n.check(bytes(p.pcm[:len(want)]) == want, f'{label}: {", ".join(names)} bit-exact, {p.frames()} frames')
    n.check(not p.events('xrun'), f"{label}: no underrun ({p.events('xrun')})")


def closed_preload(again):
    """Play Next once b is preloaded: demo closes b (mcl-closegapless) and sends c, at a's end or, again, as the next
    set-gapless. c follows a, and b's file is closed by the time c starts or its preload has."""
    label = 'closed, then c preloaded' if again else 'closed, then c at the end'
    p = n.Player()
    p.song('a.flac')
    p.run(1)
    n.check(preloaded(p, 'b.flac'), f'{label}: b preloaded')
    p.e.send_cmd(CLOSE)
    p.run(0.1)
    n.check(p.e.r32(n.NEXT) == 0, f'{label}: closed ({p.e.r32(n.NEXT):#x})')
    if again: n.check(preloaded(p, 'c.flac'), f'{label}: c preloaded')
    else:
        p.until(lambda: p.frames() >= n.N, n.SECONDS + 1)
        p.song('c.flac')
        p.run(0.5)
    n.check(p.fds('b.flac') == 0 and p.fds('c.flac') == 1, f"{label}: open b {p.fds('b.flac')}, c {p.fds('c.flac')}")
    played(p, label, 'a', 'c')


def closed_rounds():
    """Six edits in one song, then one in each of four songs: as many files open after the last as after the first."""
    p = n.Player()
    p.song('a.flac')
    p.run(0.5)
    counts = []
    for i in range(6):
        preloaded(p, 'bc'[i % 2] + '.flac')
        counts.append(files(p))
        p.e.send_cmd(CLOSE)
        p.run(0.1)
    n.check(counts == [2] * 6, f'edits in one song: files open {counts}')
    songs, counts = ['a'], []
    for name in 'bcab':
        preloaded(p, ('c' if name == 'b' else 'b') + '.flac')
        p.e.send_cmd(CLOSE)
        p.until(lambda: p.frames() >= len(songs) * n.N, n.SECONDS + 1)
        p.song(f'{name}.flac')
        songs.append(name)
        p.run(0.5)
        counts.append(files(p))
    n.check(counts == [1] * 4, f'an edit in each song: files open {counts}')
    played(p, 'edits', *songs)


def closed_stop():
    """A close, then demo's stop: stock's stop path frees the context, once, and the next song and its preload play."""
    p = n.Player()
    freed = []
    p.e.watch_fn(n.FREE_PRELOAD, lambda e: freed.append((e.cur.tid, e.r32(CONTEXT + 0x28))))
    p.song('a.flac')
    p.run(1)
    n.check(preloaded(p, 'b.flac'), 'close, stop: b preloaded')
    p.e.send_cmd(CLOSE)
    p.run(0.1)
    p.e.send_cmd('{mcl-stop\\null}')
    p.run(0.5)
    n.check(files(p) == 0, f'close, stop: files open {files(p)}')
    del p.pcm[:]
    p.song('c.flac')
    p.run(1)
    n.check(preloaded(p, 'b.flac'), 'close, stop: the next preload')
    n.check(len([d for _, d in freed if d]) == 1 and {t for t, _ in freed} == {1}, f'close, stop: freed once, by the main thread ({freed})')
    played(p, 'close, stop', 'c', 'b')


def late_flag(then):
    """The thread is held between its two stores, so the swap has taken b's context when the open flag is set: b is the
    playing song's then, and neither the next preload nor the next cold start frees it, nor stock's stop frees it twice."""
    label = f'late flag, then {then}'
    p = n.Player()
    held = []
    p.e.watch_fn(OPEN_STORE + 4, lambda e: (held.append(1), e.w32(OPEN_FLAG, 0)))
    p.e.watch_fn(TAKEN, lambda e: held and e.w32(OPEN_FLAG, 1))
    p.song('a.flac')
    p.run(1)
    n.check(preloaded(p, 'b.flac'), f'{label}: b preloaded')
    p.until(lambda: p.frames() >= n.N + n.RATE, n.SECONDS + 1)
    n.check(p.fds('b.flac') == 1 and p.fds('a.flac') == 0, f'{label}: b taken')
    if then == 'stop':
        p.e.send_cmd('{mcl-stop\\null}')
        p.run(0.5)
        n.check(files(p) == 0, f'{label}: files open {files(p)}')
        del p.pcm[:]
        p.song('c.flac')
        played(p, label, 'c')
        return
    if then == 'preload': n.check(preloaded(p, 'c.flac'), f'{label}: c preloaded')
    else:
        p.until(lambda: p.frames() >= 2 * n.N, n.SECONDS + 1)
        p.song('c.flac')
    played(p, label, 'a', 'b', 'c')


def closed_early():
    """The close lands between the thread's two stores, and c cold-starts before the second: b's is freed all the same."""
    p = n.Player()
    held = []
    p.e.watch_fn(OPEN_STORE + 4, lambda e: (held.append(1), e.w32(OPEN_FLAG, 0)))
    p.song('a.flac')
    p.run(1)
    n.check(preloaded(p, 'b.flac') and held, 'closed before the flag: b preloaded')
    p.e.send_cmd(CLOSE)
    p.until(lambda: p.frames() >= n.N, n.SECONDS + 1)
    p.song('c.flac')
    p.run(0.5)
    n.check(p.fds('b.flac') == 0, f"closed before the flag: open b {p.fds('b.flac')}")
    p.e.w32(OPEN_FLAG, 1)  # the thread's store, at last
    n.check(preloaded(p, 'b.flac'), 'closed before the flag: the next preload')
    played(p, 'closed before the flag', 'a', 'c', 'b')


CASES = [
    ('seam', ()), ('bad_next', ('junk.flac',)), ('bad_next', ('empty.flac',)), ('bad_next', ('junk.dff',)),
    ('bad_next', ('junk.iso',)), ('bad_next', ('big.flac',)), ('bad_next', ('big.aac', n.AAC_STOP)),
    ('bad_next', ('nostreams.wma', n.ASF_STOP)),
    ('bad_next', ('magic.dsf', P['stop_stores'][0][0])), ('bad_next', ('rate.dff', P['stop_stores'][2][0])), ('iso_no_tracks', ()), ('exit_apart', ()), ('g3', ()), ('metadata_cut', ()),
    ('next_whole', ('x.wma', 8)), ('next_whole', ('bigmeta.flac',)), ('stop_in_failed_open', ()), ('stop_while_open', ()),
    ('understated', ()), ('late', (1.5,)), ('late', (0,)), ('late_failed', ()), ('second_cold', ()), ('race_publish', ()),
    ('race_cold', ()), ('close_while_open', (False,)), ('close_while_open', (True,)), ('close_while_open', ('race',)),
    ('closed_preload', (False,)), ('closed_preload', (True,)), ('closed_rounds', ()), ('closed_stop', ()),
    ('late_flag', ('preload',)), ('late_flag', ('song',)), ('late_flag', ('stop',)), ('closed_early', ()),
    *(('tail_noise', c) for c in (('junkx.mp3', 1), ('junkx.m4a', 0.1), ('junkx.ogg', 0.1), ('junkx.wv', 0.1),
                                  ('junkx.flac', 0.1), ('junkx.wav', 0.1), ('junkx.wma', 0.1), ('junkh.mp3', None))),
    ('understated_mp3', ('off.mp3',)), ('understated_mp3', ('cut.mp3',)), ('understated_mp3', ('x.mp3',)),
    ('past_the_count', ()), ('dsd', ()), *(('seek_flac', c) for c in n.SEEKS),
    ('seek_flac', ('s44m', 44100, 215 * 4096 + 3000, 4096)), ('seek_next', ()), ('seek_past_end', ()), ('seek_filtered', (0,)),
]


if __name__ == '__main__':
    stock = sha((n.build/'peq'/'stock-hciplayer').read_bytes())
    assert stock == M1PLUS_PLAYER_SHA, f'not an M1 Plus build: {stock}'
    print(f'player: {n.player}', flush=True)
    n.failures = []
    only = set(filter(None, os.environ.get('CASES', '').split(',')))
    n.setup()
    for name, args in CASES:
        if only and name not in only: continue
        try:
            (globals().get(name) or getattr(n, name))(*args)
        except Exception as x:  # stock lacks the payload's symbols race_* inject at, and a stock hang can fault
            traceback.print_exc()
            n.check(False, f'{name}{args}: {type(x).__name__}: {x}')
    assert not n.failures, f'{len(n.failures)} failed: {n.failures}'
    shutil.rmtree(n.work)
    print('natural: all passed')
