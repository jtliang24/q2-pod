#!/usr/bin/env python3
"""test/player_seam.py's seams on V2.3's hciplayer: the MP3 delay and padding trim (patch/mp3_gapless.c) and the
M4A, Opus and Vorbis priming and padding trim (patch/lavf_gapless.c) that tools/m1plus.py patch_player ports from
tools/peq.py, measured in samples in the real player on test/hci_emu.py as on the Q2. HE-AAC and every file whose
numbers are of no use come out as V2.3's stock player plays them (BUILD_DIR/stock.squashfs is V2.3's in an M1 build).

The only V1.32 address in player_seam.py is its licence check, AUTH; V2.3's is player_faults.py's. Every case runs;
Bluetooth's also checks that the 48 kHz resampler loses no frame at the change (rs_open, PLAYER_PROFILE's rs_open_slot).
Usage: test/m1plus/seam.py BUILD_DIR [PLAYER]  (PLAYER: another V2.3 hciplayer, e.g. BUILD_DIR/peq/stock-hciplayer,
to see stock fail). Needs ffmpeg (with libvorbis and libopus) and lame on PATH, as test/player_seam.py: gates.py's
seam step puts nixpkgs' there."""
import pathlib, struct, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import player_seam as s
import hci_emu  # 1.9.1: Emu(auth_off=True) hooks hci_emu.AUTH, not the runner's

hci_emu.AUTH = 0x4308ac  # the licence check, as player_faults.py's (V1.32's 0x43084c)
stock_bluetooth = s.bluetooth
stock_ffmpeg = s.ffmpeg


def bluetooth(exe, root, aud, tmp):
    """player_seam's, and the M4A pair's length: rs_open's carry arms in the real player (V2.3's LENGTH and decoded
    time), so the change loses none of the resampler's tail, as on the Q2: only the last file's 16 frames of input, 17 at
    48 kHz, stay in its 32-tap filter (rs_open)."""
    lengths, play = [], s.Player.play
    def recorded(self, *args, **kwargs):
        got = play(self, *args, **kwargs)
        lengths.append(len(got[0]) + 1)
        return got
    s.Player.play = recorded
    try:
        stock_bluetooth(exe, root, aud, tmp)
    finally:
        s.Player.play = play
    s.check('Bluetooth carry, M4A frames', lengths[-1], 2 * s.SAMPLES * 48000 // 44100 - 17)


def ffmpeg(*args):
    """player_seam's, and an AAC file with an edit list gets a short last stts entry, as FFmpeg wrote it before 9.1: the
    cases that break the edit list take the end from there."""
    stock_ffmpeg(*args)
    path = args[-1]
    if not str(path).endswith('.m4a') or 'aac' not in args or '-use_editlist' in args or '-movflags' in args:
        return
    at, entries = s.stts(path)
    b = pathlib.Path(path).read_bytes()
    duration, priming = struct.unpack_from('>Ii', b, b.index(b'elst', b.index(b'moov')) + 12)
    (count, delta), end = entries[-1], duration + priming
    if len(entries) > 1 or delta != 1024 or count * 1024 <= end:
        return
    s.insert_box(path, [(n, 8) for n in (b'moov', b'trak', b'mdia', b'minf', b'stbl')] + [(b'stts', 0)],
                 struct.pack('>II', 1, end - (count - 1) * 1024))
    b = bytearray(pathlib.Path(path).read_bytes())
    struct.pack_into('>III', b, at - 4, 2, count - 1, 1024)
    pathlib.Path(path).write_bytes(b)


s.bluetooth, s.ffmpeg = bluetooth, ffmpeg

if __name__ == '__main__':
    s.main()
