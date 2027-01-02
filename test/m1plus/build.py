#!/usr/bin/env python3
"""JPEG and boot script checks; --build BUILD audits a build (Q2 or M1 Plus), and a stock firmware ZIP
also tests packaging with a custom logo and quoted paths."""
import io, math, re, sys; sys.path[1:1] = [sys.path[0] + '/..']; sys.path.insert(0, sys.path[0] + '/../../tools')  # tools/ first: test/m1plus/build.py must import tools/build.py
from build import TAG, jal, j, ICONS, LABELS, relabel, ROOT, STOCK_EQ, STOCK_PAGES, dev_tag, jpeg_size, FONT, TAG_C, patch_m4b_cover, TAGLIB, patch_id3_frames, WEB, patch_web, DEFAULT_CONFIG

logo = (ROOT/'assets/boot-logo.jpg').read_bytes()
assert jpeg_size(logo) == (320, 375)
# JPEG permits extra FF fill bytes before a marker.
assert jpeg_size(logo[:2] + b'\xff' + logo[2:]) == (320, 375)
frame = b'\xff\xd8\xff\xc0\x00\x11\x08\x01\x77\x01\x40'
# The stock display_logo reads three bytes per pixel without converting grayscale/CMYK.
# It also requires the documented 8-bit baseline format.
def sof(marker=0xc0, precision=8, components=3, height=375):
    return (b'\xff\xd8\xff' + bytes([marker]) + (8+3*components).to_bytes(2,'big') +
            bytes([precision]) + height.to_bytes(2,'big') + b'\x01\x40' + bytes([components]) +
            b''.join(bytes([i+1,0x11,0]) for i in range(components)))
assert jpeg_size(sof()) == (320,375) and jpeg_size(sof(height=480)) == (320,480)  # Q2's splash, M1 Plus's
for data in (b'', b'not a JPEG', frame, frame + bytes(8),
             b'\xff\xd8\xff', b'\xff\xd8\xff\xe0\x00',
             b'\xff\xd8\xff\xe0\x00\x01', b'\xff\xd8\xff\xd9' + logo[2:],
             sof(components=1), sof(components=4), sof(precision=12),
             sof(marker=0xc2), sof(marker=0xc3)):
    try:
        jpeg_size(data)
    except ValueError:
        continue
    raise AssertionError(f'Accepted malformed JPEG header: {data!r}')
print('JPEG header regression checks passed.')

# --dev tags: five characters, one per build number, never a release's.
tags = [dev_tag(n) for n in range(1, 36**3)]
assert tags[:2] == ['V001i', 'V002i'] and tags[35] == 'V010i' and tags[-1] == 'VZZZi'
assert len(set(tags)) == len(tags) and all(len(t) == 5 for t in tags) and TAG not in tags
assert dev_tag(36**3) == 'V001i'
assert re.fullmatch(r'V\d{4}', TAG), TAG  # a release's V1800, its beta 2's V1802
from m1plus import M1_TAG, m1_dev_tag
assert m1_dev_tag(1) == 'V001m' and M1_TAG not in [m1_dev_tag(n) for n in range(1, 36**3)]
print('Dev build tag checks passed.')

# tools/ipod.py's screen (docs/m1plus-ipod-ui.md Phase 2): the Q2's by default, as patch/m1plus_q2.inc gives
# the payload, and tools/m1plus_ipod.py's second copy with the M1's, every other name still the Q2's.
import re, ipod, m1plus_ipod
def defines(name):
    text = (ROOT/'patch'/name).read_text()
    found = {m[1]: int(m[2], 0) for m in re.finditer(r'^#define\s+(\w+)\s+(0x[0-9A-Fa-f]+|\d+)\b', text, re.M)}
    # SPOT_* name Now Playing's (m1plus_offsets.inc)
    return {**found, **{m[1]: found[m[2]] for m in re.finditer(r'^#define\s+(SPOT_\w+)\s+(NP_\w+)\b', text, re.M)}}
q2, m1 = defines('m1plus_q2.inc'), defines('m1plus_offsets.inc')
SCREEN = ('UI_W', 'UI_H', 'STATUS_H', 'BOTTOM')
assert [getattr(ipod, n) for n in SCREEN] == [q2[n] for n in SCREEN] == [375, 320, 30, 290]
assert all(d['BOTTOM'] == d['UI_H'] - d['STATUS_H'] for d in (q2, m1))
# The Q2 values the screen's names replaced literals in: its update.tar is byte-identical (test/q2compare.py).
assert [ipod.CORNER_R, ipod.BC_ART, ipod.HOME_LIST_W, ipod.STATUS_MARGIN, ipod.NP_POS_X, ipod.NP_ICONS_END,
        ipod.NP_ART, ipod.NP_BAR, ipod.NP_TIME_X] == [80, 292, 375, 54, 22, 353, 166, [21, 253, 333, 4], 46]
m1ipod = m1plus_ipod.ipod
assert [getattr(m1ipod, n) for n in SCREEN] == [m1[n] for n in SCREEN] == [320, 480, 30, 450]
assert m1ipod.CORNER_R == m1['GLASS_R'] == 0 and m1ipod.HOME_LIST_W == 320
# ... and the layout names a Phase 4 item has given V2.3's (4.2: the bar's battery room, which the 320 px bar fits; 4.5:
# Home's rows and their labels' insets; 4.7: the confirm pop-up's rows).
assert {k for k in m1ipod.O if m1ipod.O[k] != ipod.O.get(k)} == {'UI_W', 'UI_H', 'GLASS_R', 'BATT_ROOM', 'SET_ROW', 'SET_ROWS',
                                                                'SET_STOCK_ROW', 'LIB_PITCH', 'LIB_BODY', 'LIB_ART', 'HOME_ROW',
                                                                'HOME_DOT_X', 'HOME_LABEL_END', 'CONFIRM_TOP'} == set(m1plus_ipod.PROFILE) - {'STATUS_H', 'SET_TOP'}
assert (m1ipod.SET0.home_row, m1ipod.HOME_TEXT_X, ipod.SET0.home_row, ipod.HOME_TEXT_X) == (64, 26, 39, 39)  # the Q2's unchanged
# 4.4: LIB_ROWS complete library rows from the top of the screen under the bar, on a body inside each row, the art inside
# the body; ipod.py's names take the M1's (the Q2's stay 72, 68 and 52).
assert (m1ipod.PITCH, m1ipod.BODY, m1ipod.ART, m1ipod.ART_INSET) == (m1['LIB_PITCH'], m1['LIB_BODY'], m1['LIB_ART'], m1['LIB_ART_INSET']) == (64, 60, 40, 10)
assert m1['LIB_ROWS'] * m1ipod.PITCH <= m1ipod.BOTTOM < (m1['LIB_ROWS'] + 1) * m1ipod.PITCH and m1ipod.ART + 2 * m1ipod.ART_INSET == m1ipod.BODY < m1ipod.PITCH
assert (ipod.PITCH, ipod.BODY, ipod.ART) == (72, 68, 52) and 'LIB_PITCH' not in ipod.O
# 4.3: six complete settings rows fit under the bar, each row's 60 px body inside it.
assert m1ipod.SET_TOP + m1ipod.SET_ROWS * m1ipod.SET_ROW <= m1ipod.BOTTOM and m1['SET_STOCK_BODY'] <= m1ipod.SET_ROW
assert (m1ipod.SET_ROW, m1ipod.SET_ROWS, m1ipod.SET_TOP, m1ipod.SET_STOCK_ROW) == (72, 6, 8, 64)
assert m1ipod.BATT_ROOM == m1['BATT_ROOM'] == 115 and m1['STATUS_MARGIN'] == m1ipod.STATUS_MARGIN == 6 and m1['BAR_BACK_W'] == m1plus_ipod.BACK_W
# 4.6's fixes: the chevron's tap, beside the play state's icon, is the chevron and its gap; Spotify's page has Now Playing's places.
assert m1['BAR_BACK_W'] == 32 and m1['BAR_BACK_HIT_W'] == 64
assert all(m1[f'SPOT_{n}'] == m1[f'NP_{n}'] for n in ('TEXT_X', 'TEXT_W', 'TITLE_Y', 'ARTIST_Y', 'ALBUM_Y', 'BAR_X', 'BAR_W', 'TIMES_Y', 'ART_X', 'ART_Y'))
assert sys.modules['ipod'] is ipod and m1ipod is not ipod
print('iPod screen profile checks passed.')

# patch/m1plus_ipod.json (Phase 3): each of V1.32's 54 audited iPod pages is mapped onto V2.3's, or is a null row
# that names the Phase 4 item deciding it. A sync that adds a page to patch/ipod.json fails here until it is mapped.
import json
AUDIT, M1_AUDIT = (json.loads((ROOT/'patch'/f).read_text()) for f in ('ipod.json', 'm1plus_ipod.json'))
SECTIONS = ('assets', 'navbar_only', 'slide_only')
assert set(M1_AUDIT['pages']) == {p for s in SECTIONS for p in AUDIT[s]} and len(M1_AUDIT['pages']) == 54
MAPPED = {p: r for p, r in M1_AUDIT['pages'].items() if r['v21']}
assert len({r['v21'] for r in MAPPED.values()}) == len(MAPPED), 'two V1.32 pages map to one V2.3 page'
for section in SECTIONS:  # each V2.3 page sits in the section of the V1.32 page it replaces
    assert set(M1_AUDIT[section]) == {r['v21'] for p, r in MAPPED.items() if p in AUDIT[section]}, section
for p, r in M1_AUDIT['pages'].items():
    assert bool(r['v21']) == bool(r['opener']) and r['why'], p
    assert r['v21'] or re.search(r'Phase 4\.\d ', r['why']), f'{p}: a null row names its Phase 4 item'
print('V2.3 iPod page inventory checks passed.')

def m1_boot_without_publisher(script):
    """The M1's boot script uses V2.3's Bluetooth metadata in place of q2mpris."""
    mpris_lines = (b'            /usr/bin/q2mpris ', b'        mkdir -m 700 -p /tmp/q2-bt ',
                   b'            rm -f /tmp/q2-bt/nowplaying', b'            kill $! 2>/dev/null; wait $! 2>/dev/null')
    return b''.join(line for line in script.splitlines(keepends=True) if not line.startswith(mpris_lines))


def boot_check(s90play=None):
    """S90play's dual boot under the host sh, with stand-in programs: build.py's BOOT_HOOK, or a
    built rootfs's whole S90play (its dbus start stubbed), run as init runs it."""
    import os, subprocess, tempfile, pathlib, shutil, time
    from build import BOOT_HOOK, WHEEL_LOG_HOOK, LOG_HOOK, TAKEOVER_FLAG, WIFI_OFF, BOOT_PICK, BOOT_CLIP_MS, STARTUP
    with tempfile.TemporaryDirectory(prefix='q2-boot-') as tmp:
        r = pathlib.Path(tmp)
        def host(hook, *beside):  # beside: the texts whose & stays, run in the background as on the Q2
            script = hook.decode()
            for text in beside: script = script.replace(text + ' &\n', text + ' @\n')
            script = script.replace(' &\n', '\n').replace(' @\n', ' &\n')
            if s90play:
                stubs = ('/usr/bin/dbus-daemon --config-file=/etc/dbus-1/system.conf', '/usr/bin/q2remote')
                assert script.count(stubs[0]) == 1, 'S90play: no dbus start'
                for stub in stubs: script = script.replace(stub, ':')
                script = script.replace('/bin/mkdir', 'mkdir').replace('/var/run/', f'{r}/var/run/')
            for old in ('/mnt/', '/tmp/mmc_add', TAKEOVER_FLAG, '/usr/bin/q2boot', '/'+STARTUP, '/usr/bin/display_logo', '/usr/bin/q2mpris', '/tmp/q2-bt', '/release/bin/demo', '/proc/mounts', '/tmp/q2-demo.log',
                        '/tmp/q2-scan-file', '/tmp/q2-scan.log', '/tmp/q2-art-file', '/tmp/q2-art.log', '/tmp/rtk_init_success', '/tmp/bt_startup'):
                script = script.replace(old, f'{r}{old}')
            script = script.replace('usleep 200000\n', ':\n').replace('usleep 500000', ':')
            # Use the same watchdog as S90play, shortened for this test.
            assert 5000 < BOOT_CLIP_MS <= 7000
            timeout = f'usleep {BOOT_CLIP_MS * 1000}; kill -9 $p'
            assert script.count(timeout) == 1
            script = script.replace(timeout, 'usleep 800000; kill -9 $p')
            assert script.count('echo 1 > /proc/sys/kernel/print-fatal-signals\n') == 1  # the PC's is left alone
            script = script.replace('/proc/sys/kernel/print-fatal-signals', f'{r}/fatal-signals')
            assert script.count('/proc/sys/') == 2 and script.count('/proc/sys/vm/') == script.count('/proc/sys/fs/') == 1
            script = script.replace('/proc/sys/vm/', f'{r}/vm-').replace('/proc/sys/fs/', f'{r}/fs-')
            # demo's stderr file, and its cap's minute: one pass here while {r}/minute exists
            script = script.replace('/tmp/q2-demo.err', f'{r}/tmp/q2-demo.err')
            # a --dev log's own tmpfs (build.py LOG_HOOK): capfs stands in for mount, failing unless {r}/capfs-ok exists
            script = script.replace('/tmp/q2-log', f'{r}/tmp/q2-log').replace('mount -t tmpfs', 'capfs')
            assert 'mount -t' not in script
            assert script.count('while sleep 60; do') == 1
            script = script.replace('while sleep 60; do', f'while [ -f {r}/minute ] && rm -f {r}/minute; do')
            # This script runs under the PC's own sh: the real killall -9 and ifconfig would take down the PC's network,
            # not a Q2's. So they never run here: a log line stands in, and the text must be gone before anything starts.
            assert script.count(WIFI_OFF) == 2  # before Rockbox, and the hand-over's late pass
            script = script.replace(WIFI_OFF, f'echo wifi >> {r}/order')
            script = script.replace('killall -9 bluetoothd bluealsa rtk_hciattach', 'kill_bluetooth')
            script = script.replace('/usr/bin/cmd_gpio set_func PD20 output0', 'reset_bluetooth')
            # Rockbox starts with charging allowed (S12 inhibits it): the Q2's PE22, the M1's charger attribute (m1plus.py)
            from m1plus import ROCKBOX_CHARGE_M1PLUS
            charge = (ROCKBOX_CHARGE_M1PLUS[1] if s90play else ROCKBOX_CHARGE_M1PLUS[0]).decode()
            assert script.count(charge) == 1 and script.count('PE22') == (0 if s90play else 1)
            script = script.replace(charge, f'echo gpio >> {r}/order')
            script = script.replace('/usr/bin/cmd_gpio', 'echo gpio >> ' + str(r) + '/order; : ')
            assert 'usleep 300000' in script  # Home's hand-over pauses before Rockbox: logged, its place is the point
            script = script.replace('usleep 300000', f'echo settle >> {r}/order')
            assert 'usleep 2000000' in script and ' ;; esac\n            kill $! 2>/dev/null\n' in script  # called off once the app is gone
            script = script.replace('usleep 2000000', f'echo late >> {r}/order')  # runs in line here: & is stripped above
            for real in ('killall -9', 'ifconfig', 'wlan0', 'wpa_supplicant', 'udhcpc', 'wifi_connect'): assert real not in script, real
            return script
        # a --dev build's whole S90play runs here with its demo loop as a release build's; its LOG_HOOK runs below
        release_log, dev_log = map(m1_boot_without_publisher, LOG_HOOK) if s90play else LOG_HOOK
        whole = (s90play or BOOT_HOOK[1]).replace(dev_log, release_log)
        script = host(whole.replace(b'usleep 200000\n', b'card\n'))  # Boot to's wait for the card: bin/card for each 0.2 s
        for d in ('proc', 'mnt/data', 'mnt/mmc/.rockbox', 'tmp', 'usr/bin', 'release/bin', 'bin'): (r/d).mkdir(parents=True)
        def exe(path, body): (r/path).write_text('#!/bin/sh\n' + body + '\n'); (r/path).chmod(0o755)
        exe('bin/card', ':')
        exe('bin/sync', f'echo >> {r}/syncs')  # not the PC's
        exe('bin/usleep', 'sleep $(printf %d.%06d $(($1/1000000)) $(($1%1000000)))')  # the bound's only one left: microseconds as seconds
        # Real host processes/GPIO must never be touched. A failed stand-in also checks that cleanup
        # cannot prevent demo from starting; reset observes whether both stale readiness files are gone.
        ready = (r/'tmp/rtk_init_success', r/'tmp/bt_startup')
        config = r/'mnt/data/config.ini'
        config.write_text('BT=1\nBTAUTOLINK=1\nBTLINKMAC=12:34:56:78:9A:BC\n')
        saved_config = config.read_bytes()
        exe('bin/kill_bluetooth', f'echo bt-stop >> {r}/order; [ ! -f {r}/bt-fail ]')
        exe('bin/reset_bluetooth', f'[ ! -e {ready[0]} ] && [ ! -e {ready[1]} ] || exit 2; echo bt-reset >> {r}/order; [ ! -f {r}/bt-fail ]')
        # demo takes a takeover app's row (leaves the flag, holding the takeover file's id) as many times as the
        # shortcuts file says
        flag, shortcuts, takeover = f'{r}{TAKEOVER_FLAG}', r/'shortcuts', r/'takeover'
        takeover.write_text('rockbox')
        # a demo that leaves q2-state (r/keep): it ended without ringnav_clean_end
        # and that finds links in /tmp guarded before it can start an app
        demo = (f'[ "$(cat {r}/fs-protected_symlinks)$(cat {r}/fs-protected_hardlinks)" = 11 ] || echo unguarded >> {r}/ran; '
                f'echo demo >> {r}/ran; echo demo >> {r}/order; n=$(cat {shortcuts}); '
                f'[ -f {r}/keep ] && echo running > {r}/mnt/data/q2-state; '
                f'[ "$n" -gt 0 ] && echo $((n - 1)) > {shortcuts} && cat {takeover} > {flag}; '
                f's=$(head -n1 {r}/code); [ $(wc -l < {r}/code) -gt 1 ] && sed -i 1d {r}/code; exit $s')  # one status per run, the last repeats
        exe('release/bin/demo', demo)
        mpris, record = r/'mpris', r/'tmp/q2-bt/nowplaying'  # q2mpris beside each demo (build.py MPRIS)
        exe('usr/bin/q2mpris', f'echo mpris >> {mpris}; echo old > {record}')
        # Rockbox's card app: its launcher, which power-on's Boot to and a takeover run, and its q2app
        launcher, manifest, target = r/'mnt/mmc/.rockbox/q2-rockbox', r/'mnt/mmc/.rockbox/q2app', r/'mnt/data/boot-target'
        def boot(held, card, code=81, shortcut=0, status=137, q2boot=None):
            shortcuts.write_text(f'{shortcut}\n')
            (r/'code').write_text(''.join(f'{c}\n' for c in (status if isinstance(status, (list, tuple)) else [status])))
            exe('usr/bin/q2boot', q2boot or 'exit ' + ('0' if held else '1'))
            if card: exe(launcher, f'pwd >> {r}/ran; echo rockbox >> {r}/order; exit {code}'); manifest.write_text('name=Rockbox\ntakeover=1\n')
            else: launcher.unlink(missing_ok=True); manifest.unlink(missing_ok=True)
            (r/'ran').write_text(''); (r/'order').write_text('')
            for marker in ready: marker.write_text('left by the preceding Bluetooth helpers\n')
            for setting in r.glob('fs-*'): setting.unlink()
            subprocess.run(['sh', '-c', script, 'S90play', 'start'], check=True, env=dict(os.environ, PATH=f'{r}/bin:' + os.environ['PATH']))
            assert (config.read_bytes() if config.exists() else None) == saved_config
            ran = (r/'ran').read_text().split()
            assert all(not marker.exists() if any(p.startswith(f'{r}/mnt/mmc/.') for p in ran) else marker.exists() for marker in ready)
            return ran, target.exists() and target.read_text().strip()
        (r/'proc/mounts').write_text('')
        rockbox = [str(launcher.parent), 'demo']
        assert boot(False, True, 1) == (['demo'], False)        # Rockbox on the card, no Boot to: Q2 Pod
        target.write_text('rockbox')
        assert boot(False, False) == (['demo'], 'rockbox')      # Boot to: Rockbox, none on the card: Q2 Pod
        assert boot(False, True, 1) == (rockbox, 'rockbox')     # Boot to: Rockbox; a crash starts Q2 Pod
        assert (r/'mnt/mmc/.rockbox/q2-rockbox.log').read_text() == 'exit 1\n'  # as a takeover's
        assert boot(False, True) == (rockbox, 'rockbox')        # Boot stock OS (0x51): Q2 Pod starts, nothing saved
        assert boot(True, True, 1) == (['demo'], 'rockbox')     # Play/Pause held: Q2 Pod, this session
        assert boot(False, True, 1) == (rockbox, 'rockbox')     # the next power-on is Rockbox again
        for value in ('q2pod', 'rockbox', 'bad', '', 'q2pod\n', 'rockbox\n', 'rockbox-extra', 'stock\n'):
            target.write_text(value)
            expected = rockbox if value.rstrip('\n') == 'rockbox' else ['demo']
            assert boot(False, True, 0) == (expected, value.strip())
            assert boot(False, True, 1) == (expected, value.strip())  # restart preserves choice
            assert boot(True, True) == (['demo'], value.strip())
            assert boot(False, False) == (['demo'], value.strip())
            assert boot(True, True, 81, 1) == (['demo', *rockbox], value.strip())
        # Boot to's app is any takeover app's id, its q2app's takeover=1 as addon.c's number() reads it
        beat = r/'mnt/mmc/.beat'
        beat.mkdir(); exe('mnt/mmc/.beat/q2-beat', f'pwd >> {r}/ran; exit 0')
        target.write_text('beat\n')
        for q2app, runs in (('name=Beat\ntakeover=1\n', True), ('takeover=01', True), ('name=Beat\r\ntakeover=1\r\n', True), ('takeover=1x\n', True),
                            (None, False), ('takeover=0\n', False), ('takeover=10\n', False), ('takeover= 1\n', False), ('notakeover=1\n', False), ('name=takeover=1\n', False)):
            if q2app is None: (beat/'q2app').unlink(missing_ok=True)
            else: (beat/'q2app').write_text(q2app)
            assert boot(False, False) == ([str(beat), 'demo'] if runs else ['demo'], 'beat'), q2app
        assert (beat/'q2-beat.log').read_text() == 'exit 0\n'
        for bad in ('x/../beat', 'Beat', 'a b', '.beat', 'beat;x'):  # an id valid_id would refuse runs nothing
            target.write_text(bad); assert boot(False, False) == (['demo'], bad.strip())
        # A Boot to app can move before the player starts. Its working directory and environment
        # agree on both paths, even with an older installation alongside it.
        target.write_text('beat')
        (beat/'q2app').write_text('takeover=1\nrelocatable=1\r\n')
        exe(beat/'q2-beat', f'[ "$PWD" = "$Q2_APP_DIR" ] && pwd >> {r}/ran; exit 0')
        assert boot(False, False) == ([str(beat), 'demo'], 'beat')
        (r/'proc/mounts').write_text(f'/dev/mmcblk0p1 {r}/mnt/mmc vfat rw 0 0\n')
        nested = r/'mnt/mmc/.q2/apps/beat'
        exe(beat/'q2-beat', f'[ "$PWD" = "$Q2_APP_DIR" ] && wc -l < {r}/syncs >> {r}/started && pwd >> {r}/ran; exit 0')
        for _ in range(2):  # the folder's new name is on the card before the app runs, once
            (r/'syncs').write_text('')
            assert boot(False, False) == ([str(nested), 'demo'], 'beat') and not beat.exists()
        moved, there = map(int, (r/'started').read_text().split())
        assert moved == there + 1, (moved, there)
        takeover.write_text('beat')  # its row runs it there too, whatever Boot to says
        assert boot(True, False, shortcut=1) == (['demo', str(nested), 'demo'], 'beat') and (nested/'q2-beat.log').read_text() == 'exit 0\n'
        takeover.write_text('rockbox')
        beat.mkdir()
        exe(beat/'q2-beat', f'pwd >> {r}/ran')
        (beat/'q2app').write_text('takeover=1\n')
        assert boot(False, False) == ([str(nested), 'demo'], 'beat')
        (nested/'q2app').write_text('takeover=1\nrelocatable=0\n')
        assert boot(False, False) == ([str(beat), 'demo'], 'beat')
        (r/'proc/mounts').write_text('')
        shutil.rmtree(beat)
        target.unlink()
        # The card's marker with nothing mounted yet (stock's script makes it at the whole disk's event): Boot to's app
        # is waited for until the mount, 15 times at most, and a mounted card isn't
        card, slot, waits, mounted = launcher.parent, r/'slot', r/'waits', f'/dev/mmcblk0p1 {r}/mnt/mmc vfat rw 0 0\n'
        (r/'tmp/mmc_add').write_text(''); target.write_text('rockbox')
        for mount_at, runs, waited in ((3, True, 3), (15, True, 15), (16, False, 15)):
            exe(launcher, f'pwd >> {r}/ran; exit 0'); manifest.write_text('takeover=1\n'); launcher.rename(launcher.with_name('later'))
            waits.write_text(''); (r/'proc/mounts').write_text('')
            exe('bin/card', f'echo >> {waits}; [ $(wc -l < {waits}) -eq {mount_at} ] || exit 0; mv {card}/later {launcher}; '
                            f'echo "{mounted.strip()}" > {r}/proc/mounts')
            (r/'ran').write_text(''); shortcuts.write_text('0\n'); (r/'code').write_text('0\n')
            subprocess.run(['sh', '-c', script, 'S90play', 'start'], check=True, env=dict(os.environ, PATH=f'{r}/bin:' + os.environ['PATH']))
            assert (r/'ran').read_text().split() == (rockbox if runs else ['demo']), mount_at
            assert len(waits.read_text()) == waited, mount_at
            (card/'later').unlink(missing_ok=True)
        waits.write_text(''); (r/'proc/mounts').write_text(mounted)
        assert boot(False, True, 1) == (rockbox, 'rockbox') and not waits.read_text()
        # A card gone read-only: its log can't be opened (a folder in its place stands in), and the app runs without it
        app_log = launcher.with_name('q2-rockbox.log')
        app_log.unlink(); app_log.mkdir()
        assert boot(False, True, 1) == (rockbox, 'rockbox')
        target.unlink()
        assert boot(True, True, 81, 1) == (['demo', *rockbox], False) and not any(app_log.iterdir())
        app_log.rmdir(); exe('bin/card', ':'); (r/'tmp/mmc_add').unlink(); (r/'proc/mounts').write_text('')
        # a takeover app's row: the app, then Q2 Pod again, as often as it is taken; the flag is gone after
        assert boot(True, True, 81, 1) == (['demo', *rockbox], False)
        assert (r/'mnt/mmc/.rockbox/q2-rockbox.log').read_text() == 'exit 81\n'  # the launcher's log, beside it
        mpris.write_text('')
        assert boot(False, True, 81, 2) == (['demo', *rockbox * 2], False) and not pathlib.Path(flag).exists()
        if s90play:
            assert not mpris.read_text() and not record.exists()  # V2.3 uses its own Bluetooth metadata
        else:
            assert mpris.read_text().split() == ['mpris'] * 3 and not record.exists()  # one a demo run, its record gone after
        assert boot(True, False, 81, 1) == (['demo', 'demo'], False)  # not on the card: Q2 Pod again
        for bad in ('', 'x/../rockbox', 'Rockbox', 'a b'):  # an id valid_id would refuse runs nothing: Q2 Pod again
            takeover.write_text(bad)
            assert boot(True, True, 81, 1) == (['demo', 'demo'], False) and not pathlib.Path(flag).exists()
        takeover.write_text('rockbox')
        # Wi-Fi goes off before every start of Rockbox and at no other time; demo follows Rockbox whatever its status
        def order(*args, **kw): boot(*args, **kw); return (r/'order').read_text().split()
        session = ['gpio', 'wifi', 'rockbox', 'bt-stop', 'bt-reset', 'demo']  # Bluetooth goes off only after Rockbox
        target.write_text('rockbox')
        for code in (0, 1, 81, 137, 255): assert order(False, True, code) == session
        handover = ['settle', 'late', 'wifi']
        assert order(False, True, 81, 2) == session + [*handover, *session] * 2  # power-on doesn't wait, the row twice does
        target.unlink()
        assert order(True, True, 81, 1) == ['demo', *handover, *session]  # a takeover waits for what demo launched
        assert order(False, False) == ['demo']                  # no Rockbox on the card
        assert order(True, False, 81, 1) == ['demo', *handover, 'demo']  # nor when the row is taken
        assert order(True, True) == ['demo']                    # Play/Pause held
        target.write_text('q2pod'); assert order(False, True) == ['demo']; target.unlink()
        assert all(marker.exists() for marker in ready)  # no actual Rockbox execution: leave Bluetooth alone
        q2mpris = '/usr/bin/q2mpris 2>>/tmp/q2-demo.err'
        if not s90play:  # the M1's has no publisher (m1_boot_without_publisher)
            # q2mpris runs beside demo. It is told to end once demo has, and waited for: its player is withdrawn before an app starts
            was, script = script, host(whole, q2mpris)
            exe('usr/bin/q2mpris', f'trap "sleep .2; echo mpris-end >> {r}/order; exit" TERM; : > {r}/up; for i in $(seq 200); do sleep .05; done')
            exe('release/bin/demo', f'for i in $(seq 100); do [ -f {r}/up ] && break; sleep .05; done; rm -f {r}/up; {demo}')
            assert order(True, True, 81, 1) == ['demo', 'mpris-end', *handover, *session, 'mpris-end']
            script = was
            exe('usr/bin/q2mpris', f'echo mpris >> {mpris}; echo old > {record}'); exe('release/bin/demo', demo)
        # Only the marked slot's MP4 starts q2startup. A still needs no player.
        mark, pid = pathlib.Path(f'{r}{BOOT_PICK}'), r/'player.pid'
        clip = pathlib.Path(f'{mark}-b.mp4')
        exe(STARTUP, f'echo "$1" >> {r}/order; grep -q hang "$1" && echo $$ > {pid} && exec sleep 30; exit 0')
        clip.write_bytes(b'clip')
        (r/'mnt/data/boot-gif').write_text('b\nold.gif')
        assert order(False, True) == ['demo']
        for bad in ('a\nstill.jpg', 'c\nbad.mp4', '../b\n', ''):
            mark.write_text(bad)
            assert order(False, True) == ['demo']
        mark.write_text('b\nwave.mp4')
        assert order(False, False) == [str(clip), 'demo']
        target.write_text('rockbox')
        assert order(False, True, 1) == [str(clip), *session]
        assert order(False, True, 1, q2boot=f'[ -e {r}/released ] && exit 1; touch {r}/released; exit 0') == [str(clip), 'demo']
        (r/'released').unlink()
        for line, plays in (('REDUCEMOTION=1', False), ('REDUCEMOTION=0', True), ('#REDUCEMOTION=1', True), ('REDUCEMOTION=10', True)):
            was = saved_config
            saved_config = was + f'{line}\nNPANIM=1\n'.encode()
            config.write_bytes(saved_config)
            assert order(False, True, 1) == [*([str(clip)] if plays else []), *session], line
            assert order(True, True) == [*([str(clip)] if plays else []), 'demo'], line
            config.write_bytes(was)
            saved_config = was
        clip.write_bytes(b'hang')
        started = time.monotonic()
        assert order(False, True, 1) == [str(clip), *session]
        assert 0.75 <= time.monotonic() - started < 2.5
        assert subprocess.run(['kill', '-0', pid.read_text().strip()], capture_output=True).returncode
        exe(STARTUP, 'exit 1')
        assert order(False, True, 1) == session
        mark.unlink()
        target.unlink()
        (r/'bt-fail').touch()
        for held, shortcut_count in ((False, 0), (True, 1)):
            target.write_text('rockbox')  # power-on's Rockbox, or a takeover's
            assert order(held, True, 137, shortcut_count) == (['demo', *handover, *session] if held else session)
            assert all(not marker.exists() for marker in ready)
            assert (r/'mnt/mmc/.rockbox/q2-rockbox.log').read_text() == 'exit 137\n'
        target.unlink()
        (r/'bt-fail').unlink()
        # an abnormal end of demo leaves its status on /mnt/data, which the next boot copies to a mounted card;
        # 0, 143 and a takeover's hand-over leave nothing
        crash, copy, mounts = r/'mnt/data/q2-crash.log', r/'mnt/mmc/q2-crash.log', r/'proc/mounts'
        def logged(status, card, shortcut=0):
            for f in (crash, copy): f.unlink(missing_ok=True)
            mounts.write_text(f'tmpfs /tmp tmpfs rw 0 0\n/dev/mmcblk0p1 {r}/mnt/mmc vfat rw 0 0\n' if card else '')
            boot(True, False, shortcut=shortcut, status=status)
            return crash.exists() and crash.read_text(), copy.exists() and copy.read_text()
        out, cp = logged(137, True)
        assert 'demo exit 137' in out and '== dmesg' in out and '== meminfo' in out and '== ps' in out and cp is False  # no card write while dying
        assert not crash.with_name('q2-crash.log.tmp').exists()  # written whole, then renamed
        mounts.write_text(''); boot(True, False, status=0); assert not copy.exists() and crash.exists()  # no card: kept for a later boot
        mounts.write_text(f'/dev/mmcblk0p1 {r}/mnt/mmc vfat rw 0 0\n'); boot(True, False, status=0)
        assert copy.read_text() == out and not crash.exists()  # the next boot with a card moves it there
        copy.write_text('kept'); boot(True, False, status=0); assert copy.read_text() == 'kept'  # and never brings it back
        # a crash before anyone reads the card keeps the one there as q2-crash.log.1, and that one as .2
        logs = copy, copy.with_name('q2-crash.log.1'), copy.with_name('q2-crash.log.2')
        def card(): return [f.exists() and f.read_text() for f in logs]
        def crashed(status): boot(True, False, status=status); return crash.read_text()
        for f in (crash, *logs): f.unlink(missing_ok=True)
        first, second = crashed(134), crashed(137)  # the second boot moves the first to the card
        boot(True, False, status=0)  # and this one the second
        assert card() == [second, first, False] and not crash.exists()
        third, fourth = crashed(138), crashed(139)
        boot(True, False, status=0)
        assert card() == [fourth, third, second]  # two kept before the newest, the oldest dropped
        boot(True, False, status=0); assert card() == [fourth, third, second]  # nothing new: nothing moves
        # a full card: the copy fails, so nothing moves and the log stays on /mnt/data for the next boot
        # and the part that did fit goes, not to hold the card's last space
        fifth = crashed(140); exe('bin/cp', 'for f; do :; done; printf part > "$f"; exit 1')
        boot(True, False, status=0); assert card() == [fourth, third, second] and crash.read_text() == fifth
        assert not copy.with_name('q2-crash.log.new').exists()
        (r/'bin/cp').unlink()
        boot(True, False, status=0); assert card() == [fifth, fourth, third] and not crash.exists()
        for f in logs: f.unlink()
        # demo starts at once, the log waiting for the card beside it: the card comes only once demo has run
        was, script = script, host(whole.replace(b'usleep 500000', b'later'), q2mpris, 'rm -f $c\n        )')
        exe('bin/later', f'sleep .05; [ ! -s {r}/ran ] || echo "/dev/mmcblk0p1 {r}/mnt/mmc vfat rw 0 0" > {mounts}')
        crash.write_text(fifth); mounts.write_text(''); boot(True, False, status=0)
        for _ in range(100):
            if copy.exists() and not crash.exists(): break
            time.sleep(.05)
        assert card() == [fifth, False, False] and not crash.exists()
        script = was; copy.unlink()
        out, cp = logged(139, False)
        assert 'demo exit 139' in out and cp is False
        assert logged(0, True) == (False, False) and logged(143, True) == (False, False)
        assert logged([137, 0], True, 1) == (False, False)  # a takeover's kill, then a clean demo
        # 0 or 143 with q2-state still there was no clean end (ringnav_clean_end removes it first): logged as a crash
        keep, state = r/'keep', r/'mnt/data/q2-state'
        keep.write_text('')
        for status in (0, 143):
            out, cp = logged(status, False)
            assert f'== demo exit {status}\n' in out and '== dmesg' in out and cp is False and state.exists()
        keep.unlink(); state.unlink()
        # a library scan's and Coverflow's art build's records (tags.c crash_note): the file in progress and
        # the last 60 memory lines
        for name, last, every in (('scan', 'last scanned', 500), ('art', 'last art', 50)):
            note_file, note_log = r/f'tmp/q2-{name}-file', r/f'tmp/q2-{name}.log'
            note_file.write_text('/mnt/mmc/Music/a.opus\n')
            note_log.write_text(''.join(f'{n * every} {91000 + n} /mnt/mmc/{n}.opus\n' for n in range(1, 71)))
            out, cp = logged(137, False)
            assert f'== {last}\n/mnt/mmc/Music/a.opus\n' in out
            lines = out.split(f'== {name}\n')[1].split('== ')[0].splitlines()
            assert len(lines) == 60 and lines[0].startswith(f'{11 * every} 91011 ') and lines[-1] == f'{70 * every} 91070 /mnt/mmc/70.opus'
            note_file.unlink(); note_log.unlink()
            out, cp = logged(137, False)
            assert f'== {last}' not in out and f'== {name}\n' not in out
        # demo's stderr (build.py BOOT_HOOK): kept in RAM across its runs, its last 60 lines end the crash log; the
        # once-a-minute cap (one pass here while {r}/minute exists) empties it past 512 KB and leaves a smaller one alone
        err, minute, noise = r/'tmp/q2-demo.err', r/'minute', ''.join(f'err {i}\n' for i in range(1, 71))
        exe('release/bin/demo', 'i=0; while [ $i -lt 70 ]; do i=$((i+1)); echo "err $i" >&2; done; ' + demo)
        err.unlink(missing_ok=True); out, cp = logged(137, False)
        assert (r/'fatal-signals').read_text() == '1\n'  # the kernel logs a fatal signal's registers, for the dmesg tail
        assert {p.name: p.read_text() for p in r.glob('vm-*')} == {
            'vm-dirty_background_bytes': '2097152\n', 'vm-dirty_bytes': '8388608\n', 'vm-watermark_boost_factor': '0\n'}
        lines = out.split('== stderr\n')[1].splitlines()
        assert len(lines) == 60 and lines[0] == 'err 11' and lines[-1] == 'err 70' and err.read_text() == noise
        out, cp = logged(137, False)
        assert err.read_text() == noise * 2 and out.split('== stderr\n')[1].splitlines() == lines  # appended across demo's runs
        err.write_bytes(b'x' * 524289); minute.write_text(''); boot(True, False, status=0)
        assert not minute.exists() and err.read_text() == noise  # past the cap: emptied before demo ran again
        err.write_bytes(b'x' * 524288); minute.write_text(''); boot(True, False, status=0)
        assert not minute.exists() and err.read_bytes() == b'x' * 524288 + noise.encode()  # at the cap: kept
        exe('release/bin/demo', demo); err.unlink(); out, cp = logged(137, False)
        assert out.endswith('== stderr\n') and err.read_text() == ''  # the shell makes the file as demo starts: an empty section says so
        err.unlink()
        # an OOM kill (5.10's wording) whose task dump is longer than the 200-line tail: its own lines, from all of
        # dmesg (a stand-in on PATH) go ahead of the tail
        head = '[  900.100000] demo invoked oom-killer: gfp_mask=0x100cca(GFP_HIGHUSER_MOVABLE), order=0, oom_score_adj=0'
        dump = [f'[  900.2{n:05}] [{300 + n:7}]     0 {300 + n:7}     2000      500    16384        0             0 task{n}' for n in range(250)]
        kill = ('[  900.300000] Out of memory: Killed process 300 (demo) total-vm:150000kB, anon-rss:92000kB, file-rss:1000kB, '
                'shmem-rss:0kB, UID:0 pgtables:120kB oom_score_adj:0')
        summary = ('[  900.290000] oom-kill:constraint=CONSTRAINT_NONE,nodemask=(null),cpuset=/,mems_allowed=0,'
                   'global_oom,task_memcg=/,task=demo,pid=300,uid=0')
        reap = '[  900.400000] oom_reaper: reaped process 300 (demo), now anon-rss:0kB, file-rss:0kB, shmem-rss:0kB'
        (r/'dmesg').write_text('\n'.join([head, *dump, summary, kill, reap]) + '\n'); exe('bin/dmesg', f'cat {r}/dmesg')
        out, cp = logged(137, False)
        assert '== oom\n' in out
        oom, tail = out.split('== oom\n')[1].split('== dmesg\n')
        assert oom == f'{head}\n{summary}\n{kill}\n{reap}\n' and head not in tail and kill in tail
        (r/'bin/dmesg').unlink(); (r/'dmesg').unlink()
        # /mnt/data/q2-state (system.c state_poll) still there at boot: the last session ended in a forced
        # restart, or the battery. It goes into q2-crash.log, a new one that says so or the crash's, and goes.
        state, line = r/'mnt/data/q2-state', 'screen:off power:suspending cable:out battery:57 play:paused out:jack\n'
        state.write_text(line); out, cp = logged(0, False)
        assert 'did not end' in out and '== last state' in out and line in out and not state.exists() and cp is False
        # a Coverflow open that never finished (coverflow.c cf_trace) goes in after the state, and goes
        trace = r/'mnt/data/q2-cf-trace'
        state.write_text(line); trace.write_text('start albums=0 0 ms\nstaged albums=20000 900 ms\n'); out, cp = logged(0, False)
        assert '== last state' in out and out.endswith('== cover flow\nstart albums=0 0 ms\nstaged albums=20000 900 ms\n') and not trace.exists()
        trace.write_text('stale\n'); out, cp = logged(0, False)
        assert out is False and not trace.exists()  # no forced restart: dropped, not reported
        # the UI loop's stall record (system.c stall_write) goes in last, and goes
        stall, record = r/'mnt/data/q2-stall', 'age 20000 ms\ntoasts 1\nstate D\nwchan wait_on_page_bit_common\n'
        state.write_text(line); trace.write_text('start albums=0 0 ms\n'); stall.write_text(record); out, cp = logged(0, False)
        assert out.endswith('== cover flow\nstart albums=0 0 ms\n== stall\n' + record) and not stall.exists() and not trace.exists()
        state.write_text(line); stall.write_text(record); out, cp = logged(0, False)
        assert out.endswith(line + '== stall\n' + record) and '== cover flow' not in out and not stall.exists()
        stall.write_text('stale\n'); out, cp = logged(0, False)
        assert out is False and not stall.exists()  # no forced restart: dropped, not reported
        for f in (crash, copy): f.unlink(missing_ok=True)
        crash.write_text('== demo exit 137\n'); state.write_text(line); boot(True, False, status=0)
        assert crash.read_text().startswith('== demo exit 137\n== last state\n') and line in crash.read_text() and not state.exists()
        for f in (crash, copy): f.unlink(missing_ok=True)
        # the wheel's stale-press notes (input_gates.c stale_note), on the Q2's BOOT_HOOK alone (the M1 takes no WHEEL_LOG_HOOK):
        # a release build leaves them alone, and a --dev one takes them to the card, appended, on their own
        if s90play is None:
            assert 'wheel' not in script
            wheel, wcopy = r/'mnt/data/q2-wheel.log', r/'mnt/mmc/q2-wheel.log'
            script = host(BOOT_HOOK[1].replace(*WHEEL_LOG_HOOK))
            wheel.write_text('== wheel: one\n'); mounts.write_text(''); boot(True, False, status=0)
            assert wheel.exists() and not wcopy.exists() and not copy.exists()  # no card: kept
            mounts.write_text(f'/dev/mmcblk0p1 {r}/mnt/mmc vfat rw 0 0\n'); wcopy.write_text('== wheel: earlier\n'); boot(True, False, status=0)
            assert wcopy.read_text() == '== wheel: earlier\n== wheel: one\n' and not wheel.exists() and not copy.exists()
            wheel.write_text('== wheel: two\n'); crash.write_text('== demo exit 137\n'); boot(True, False, status=0)
            assert wcopy.read_text().endswith('== wheel: two\n') and copy.read_text() == '== demo exit 137\n' and not wheel.exists() and not crash.exists()
            wcopy.write_bytes(b'x' * 262144); wheel.write_text('== wheel: three\n'); boot(True, False, status=0)
            assert wcopy.stat().st_size == 262144 and not wheel.exists()  # the card's file stops growing
            wcopy.write_bytes(b'x' * 262143); wheel.write_text('== wheel: four\n'); boot(True, False, status=0)
            assert wcopy.read_bytes().endswith(b'== wheel: four\n') and not wheel.exists() and not (r/'mnt/data/q2-wheel.log.m').exists()
            for f in (crash, copy, wheel, wcopy): f.unlink(missing_ok=True)
        # a release build mounts nothing for its log; a --dev one links q2-demo.log into a tmpfs of its own (LOG_HOOK),
        # and with the mount refused keeps /tmp's file as before. The crash log's tail reads it either way
        assert 'q2-log' not in BOOT_HOOK[1].decode()
        dev = s90play is None or dev_log in s90play
        assert dev or b'q2-log' not in s90play
        if dev:
            script, dlog, capped = host(s90play or BOOT_HOOK[1].replace(*LOG_HOOK)), r/'tmp/q2-demo.log', r/'tmp/q2-log/demo.log'
            exe('bin/capfs', f'[ -f {r}/capfs-ok ]'); exe('release/bin/demo', 'echo "out 1"; ' + demo)
            out, cp = logged(137, False)
            assert not dlog.is_symlink() and dlog.read_text() == 'out 1\n' and out.endswith('== q2-demo.log\nout 1\n')
            dlog.unlink(); shutil.rmtree(r/'tmp/q2-log'); (r/'capfs-ok').write_text('')
            out, cp = logged(137, False)
            assert dlog.is_symlink() and capped.read_text() == 'out 1\n' and out.endswith('== q2-demo.log\nout 1\n')
            out, cp = logged(137, False)  # a second start's mkdir fails: the link stays, nothing else is made
            assert dlog.is_symlink() and capped.read_text() == 'out 1\n' * 2
            exe('release/bin/demo', demo); dlog.unlink(); shutil.rmtree(r/'tmp/q2-log'); (r/'capfs-ok').unlink(); crash.unlink(missing_ok=True)
    print(f'Dual boot ({"built S90play" if s90play else "BOOT_HOOK"}): Q2 Pod unless Boot to names a takeover app, one-session Q2 Pod, card fallback, takeover apps by id and Wi-Fi off before an app passed.')
boot_check()

def logo_check(s11logo=None):
    """S11logo_display_shell's splash choice under the host sh: build.py's LOGO_HOOK, or a built
    rootfs's whole script (its /dev/fb0 wait and ROTATEMODE choice included)."""
    import subprocess, tempfile, pathlib
    from build import LOGO_HOOK, LOGO, LOGO_LIGHT, TIMEZONES, BOOT_PICK
    with tempfile.TemporaryDirectory(prefix='q2-logo-') as tmp:
        tmp = pathlib.Path(tmp)
        user, config, dark, light = tmp/'boot-logo.jpg', tmp/'config.ini', tmp/'logo.jpg', tmp/'logo-light.jpg'
        pick = tmp/'q2pod-theme.pick'
        script = (s11logo or LOGO_HOOK[1]).decode()
        if s11logo:
            assert script.count('"/dev/fb0"') <= 1
            script = script.replace(' &\n', '\n').replace('"/dev/fb0"', '/')
        script = (script.replace('/mnt/data/', str(tmp) + '/')
                  .replace('/'+LOGO_LIGHT, str(light)).replace('/'+LOGO, str(dark)).replace('display_logo', 'echo'))
        def shown(rotate=0, ipod=''):
            config.write_text(f'ROTATEMODE={rotate}\n' + ipod)
            return subprocess.run(['sh', '-c', script, 'S11logo', 'start'], check=True, capture_output=True, text=True).stdout.strip()
        def at(hhmm): return subprocess.run(['sh', '-c', script.replace('$(TZ=$z date +%H%M)', hhmm), 'S11logo', 'start'], check=True, capture_output=True, text=True).stdout.strip()
        assert shown() == str(dark)  # no card logo, no config: the built-in splash
        assert shown(ipod='[IPOD]\nLIGHT=1\n') == str(dark)  # Light Mode, but no light twin (custom --logo)
        light.write_bytes(b'')
        assert shown(ipod='[IPOD]\nLIGHT=1\n') == str(light)
        pick.write_text('q2theme 1\nboot dark\nend\n')
        assert shown(ipod='[IPOD]\nLIGHT=1\n') == str(light)  # a reset cleared THEME_ID
        assert shown(ipod='[IPOD]\nTHEME_ID=night\nLIGHT=1\n') == str(dark)
        user.write_bytes(b'')
        assert shown(ipod='[IPOD]\nTHEME_ID=night\nLIGHT=1\n') == str(user)
        user.unlink()
        pick.write_bytes(b'q2theme 1\r\nboot dark\r\nend\r\n')
        config.write_text('[IPOD]\nTHEME_ID=night\nLIGHT=2\nLIGHTFROM=0\nLIGHTUNTIL=2359\n')
        assert at('1200') == str(dark)
        # A standalone half can outlive its partner's move to a combined download.
        pick.write_bytes(b'q2theme 1\r\npair day\r\ncolor bg #1C1c1E\r\nend\r\n')
        assert at('1200') == str(dark)
        config.write_text('[IPOD]\nTHEME_ID=night\nLIGHT=1\n')
        assert at('1200') == str(dark)
        pair = tmp/'q2pod-theme.pick.pair'
        pair.write_text('q2theme 1\npair night\ncolor bg #fafafa\nend\n')
        assert at('1200') == str(light)
        pick.write_text('q2theme 1\nbundle night\ncolor bg #101010\nend\n')
        pair.write_text('q2theme 1\nbundle night\ncolor bg #fafafa\nend\n')
        assert at('1200') == str(light)
        pair.unlink()
        config.write_text('[IPOD]\nLIGHT=1\n')
        assert at('1200') == str(light)  # a reset left a copy without a selected theme
        config.write_text('[IPOD]\nTHEME_ID=day\nLIGHT=0\n')
        pick.write_text('q2theme 1\ncolor bg #000000\ncolor bg #7d7d7d\ncolor bg #123\nend\n')
        assert at('1200') == str(light)  # last well-formed background, exactly at the light threshold
        pick.write_text('q2theme 1\ncolor bg #ffffff\nboot dark\nend\n')
        assert at('1200') == str(dark)
        pick.unlink()
        assert shown(ipod='[IPOD]\nLIGHT=0\nBACKLIGHT=1\n') == str(dark)
        user.write_bytes(b'')
        assert shown() == str(user)
        assert shown(ipod='[IPOD]\nLIGHT=1\n') == str(user)  # the card's logo wins in either mode
        mark = tmp/pathlib.Path(BOOT_PICK).name
        image, clip = pathlib.Path(f'{mark}-a.jpg'), pathlib.Path(f'{mark}-a.mp4')
        image.write_bytes(b'picture')
        assert shown() == str(user)  # incomplete pick
        mark.write_text('a\nsky.jpg')
        assert shown() == str(image)
        assert shown(ipod='REDUCEMOTION=1\n') == str(image)  # stills stay visible
        clip.write_bytes(b'clip')
        mark.write_text('a\nwave.mp4')
        assert shown(ipod='REDUCEMOTION=1\n') == str(user)  # skip the first frame too
        assert shown(ipod='REDUCEMOTION=0\n') == str(image)
        image.unlink()
        assert shown() == str(user)
        mark.unlink()

        user.unlink()
        config.write_text('[IPOD]\nLIGHT=2\n')
        assert at('0659') == str(dark) and at('0700') == str(light) and at('1859') == str(light) and at('1900') == str(dark)
        config.write_text('[IPOD]\nLIGHT=2\nLIGHTFROM=805\nLIGHTUNTIL=1630\n')
        assert at('0804') == str(dark) and at('0805') == str(light) and at('1629') == str(light) and at('1630') == str(dark)
        config.write_text('[IPOD]\nLIGHT=2\nLIGHTFROM=2215\nLIGHTUNTIL=545\n')
        assert at('2215') == str(light) and at('0000') == str(light) and at('0545') == str(dark)
        config.write_text('[IPOD]\nLIGHT=2\nLIGHTFROM=0\nLIGHTUNTIL=0\n')
        assert at('0000') == str(dark) and at('1200') == str(dark)
        config.write_text('[IPOD]\nLIGHT=2\nLIGHTFROM=7:30\nLIGHTUNTIL=2360\n')
        assert at('0659') == str(dark) and at('0700') == str(light) and at('1900') == str(dark)
        # Auto reads the time in the saved zone: only its own TZ gets a light time. V2.3's 27 stock zones
        # are the Q2's first 27, in order (its select_timezone table at 0x980ea0).
        for i, (_, zone) in enumerate(TIMEZONES):
            config.write_text(f'[SYSSET]\nTIMEZONE={i}\n[IPOD]\nLIGHT=2\n')
            fake = f'''date() {{ [ "$TZ" = '{zone}' ] && echo 1200 || echo 2200; }}; '''
            assert subprocess.run(['sh', '-c', fake + script, 'S11logo', 'start'], check=True, capture_output=True, text=True).stdout.strip() == str(light), zone
        # No saved zone, or one past the list: stock's default, as the player reads it (config_init)
        for text in ('[IPOD]\nLIGHT=2\n', f'[SYSSET]\nTIMEZONE={len(TIMEZONES)}\n[IPOD]\nLIGHT=2\n'):
            config.write_text(text)
            fake = f'''date() {{ [ "$TZ" = '{TIMEZONES[22][1]}' ] && echo 1200 || echo 2200; }}; '''
            assert subprocess.run(['sh', '-c', fake + script, 'S11logo', 'start'], check=True, capture_output=True, text=True).stdout.strip() == str(light)
        user.write_bytes(b'')
        if 'logo180.jpg' in script:  # M1 Plus: a flipped screen keeps the stock flipped splash
            assert shown(1) == '/release/assets/default/raw/images/xx/logo180.jpg'
    print(f'Boot logo ({"built S11logo" if s11logo else "LOGO_HOOK"}): the saved card logo, else the light splash under '
          'Light Mode, else the built-in one, passed.')
logo_check()

def shared_checks(directory, manifest, stock, demo, read):
    """What both models' builds share: the identity strings in demo, the M4B cover dispatcher, the
    helpers and init scripts, bluealsa, the watchdog and hciplayer."""
    import hashlib, pathlib, re, struct, subprocess, tarfile, tempfile
    from build import (sha, run, fileoff, segments, symbols, ROOT, TAG_C, HELPER, HELPER_LIKE, BOOT, BOOT_HOOK,
                       REMOTE, REMOTE_HOOK, LOG_HOOK, S90PLAY, S11LOGO, LOGO_HOOK, RTC_WRITE, RTC_READ, WATCHDOG,
                       WATCHDOG_SLEEP, BLUEALSA, BLUEALSA2, BT_KEEPALIVE, BLUETOOTHD, BT_GRACE, STOCK_EQ)
    import build as q2, m1plus as m1, peq
    m1plus = manifest.get('model') == 'Shanling M1 Plus'  # upstream's Q2 manifest has no model
    assert manifest['version'].encode()+b'\0' in demo
    # Each of the model's call sites (m1plus.py CALL_SITES) holds stock's word, now its replacement; the
    # manifest lists the M4B extension checks among them.
    from m1plus import call_site_words
    words = call_site_words(m1plus, symbols(directory/'patch.elf'))
    for name, address, old, new in words:
        off = fileoff(stock, address)
        assert struct.unpack_from('<I', stock, off)[0] == old, f'{name}: {address:#x} is not stock\'s'
        assert struct.unpack_from('<I', demo, off)[0] == new, f'{name}: {address:#x} not patched'
    assert manifest['audio_extension_calls'] == [dict(address=hex(a), original=f'{o:#010x}', replacement=hex(n))
                                                 for name, a, o, n in words if name == 'AUDIO_EXTENSION_CALLS' and n != o]
    # The RTC is written in UTC: the one hwclock -w literal gains -u in its own padding.
    assert demo.index(RTC_WRITE[1]) == stock.index(RTC_WRITE[0])
    # and read at boot as UTC: the one hwclock -s literal gains -u the same way.
    assert demo.index(RTC_READ[1]) == stock.index(RTC_READ[0]) and RTC_READ[0] not in demo
    # V2.3's lock window's 12-hour clock reads hour:minutes (H:mm), in stock HH:TT's slot after its 24-hour hh:mm.
    if m1plus:
        assert demo.index(m1.LOCK_CLOCK_12H[1]) == stock.index(m1.LOCK_CLOCK_12H[0]) and m1.LOCK_CLOCK_12H[0] not in demo
    tag_old, tag_new = read('stock.squashfs', TAG_C), read('rootfs.squashfs', TAG_C)
    from build import zero_pdr  # the Q2 ships stock's executables' .pdr zeroed (1.9.1); the M1 only demo's
    bare = (lambda b, name: b) if m1plus else zero_pdr
    assert tag_new == bare(patch_m4b_cover(tag_old), TAG_C)
    assert manifest['changed_assets'][TAG_C] == dict(original_sha256=sha(tag_old), sha256=sha(tag_new))
    tag_segment = segments(tag_new)[-1][1]
    assert tag_segment[0] == 1 and tag_segment[2] == 0x30000 and tag_segment[4:7] == (48, 48, 5)
    # The rebuilt third-party components (tools/thirdparty.py, docs/third-party.md): every file it installs is the
    # one the manifest records, in place of stock's.
    import thirdparty
    rebuilt = manifest['thirdparty']['files']
    assert set(rebuilt) == {path for entries in thirdparty.INSTALL.values() for path in entries}
    for rel, record in rebuilt.items():
        assert sha(read('rootfs.squashfs', rel)) == record['sha256'] != record['original_sha256'], rel
        assert sha(read('stock.squashfs', rel)) == record['original_sha256'], rel
    # q2video: an ELF with the stock binaries' ABI flags (nan2008, o32, mips32r2).
    helper = read('rootfs.squashfs', HELPER)
    assert sha(helper) == manifest['q2video_sha256'] and helper[:4] == b'\x7fELF'
    assert helper[36:40] == read('stock.squashfs', HELPER_LIKE)[36:40]
    # Rockbox's dual boot: q2boot likewise, and S90play differs from stock only in starting demo.
    boot = read('rootfs.squashfs', BOOT)
    assert sha(boot) == manifest['q2boot_sha256'] and boot[:4] == b'\x7fELF' and boot[36:40] == helper[36:40]
    expected_start = read('stock.squashfs', S90PLAY).replace(*BOOT_HOOK)
    if m1plus: expected_start = expected_start.replace(*m1.ROCKBOX_CHARGE_M1PLUS)  # the charger attribute for Rockbox
    if manifest['dev']:
        remote = read('rootfs.squashfs', REMOTE)
        assert sha(remote) == manifest['q2remote_sha256'] and remote[:4] == b'\x7fELF'
        assert remote[36:40] == helper[36:40]
        expected_start = expected_start.replace(*REMOTE_HOOK).replace(*LOG_HOOK)
    else:
        assert 'q2remote_sha256' not in manifest
        assert not (directory/'q2remote').exists()
        absent = subprocess.run(['unsquashfs', '-cat', str(directory/'rootfs.squashfs'), REMOTE],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        assert absent.returncode != 0, 'release rootfs contains q2remote'
    if m1plus:  # Smart Wi-Fi's mark for a q2remote command (remote.c, smart_wifi.c): in both programs of a --dev build only
        mark = b'/run/q2remote-used\0'
        assert (mark in (directory/'demo').read_bytes()) == bool(manifest['dev']) and (not manifest['dev'] or mark in remote)
    if m1plus:
        expected_start = m1_boot_without_publisher(expected_start)
        assert 'q2mpris_sha256' not in manifest
    else:
        from build import MPRIS
        publisher = read('rootfs.squashfs', MPRIS)
        assert sha(publisher) == manifest['q2mpris_sha256'] and publisher[:4] == b'\x7fELF'
    assert read('rootfs.squashfs', S90PLAY) == expected_start
    assert read('rootfs.squashfs', S11LOGO) == read('stock.squashfs', S11LOGO).replace(*LOGO_HOOK)  # the card's logo, if saved
    # Card apps without root (build.py APP_UID): q2mount, executable, from the mdev script and USB storage's end, and
    # wpa_supplicant's saves 600; the M1's usbmode_exit line is V2.3's (m1plus.py CARD_MOUNT_M1PLUS)
    from build import SD_MOUNT, SD_MOUNT_HOOK, WIFI_CONNECT, WPA_HOOK, PASSWD, PASSWD_HOOK, GROUP, GROUP_HOOK, Q2MOUNT, Q2MOUNT_SH, CARD_MOUNT_FMT, CARD_MOUNT_LINE
    if m1plus: CARD_MOUNT_FMT = m1.CARD_MOUNT_M1PLUS[0]
    assert read('rootfs.squashfs', SD_MOUNT) == read('stock.squashfs', SD_MOUNT).replace(*SD_MOUNT_HOOK)
    wifi_hook = m1.M1PLUS_WPA_HOOK if m1plus else WPA_HOOK
    assert read('rootfs.squashfs', WIFI_CONNECT) == read('stock.squashfs', WIFI_CONNECT).replace(*wifi_hook)
    for path, hook in ((PASSWD, PASSWD_HOOK), (GROUP, GROUP_HOOK)):  # APP_UID in audio for bluealsa's dbus policy
        assert read('rootfs.squashfs', path) == read('stock.squashfs', path).replace(*hook)
    assert read('rootfs.squashfs', Q2MOUNT) == Q2MOUNT_SH
    if m1plus:  # the USB charging guard's boot script (m1plus.py S12USBCHARGE_M1PLUS), executable, after S11module_driver_default
        assert read('rootfs.squashfs', m1.S12USBCHARGE) == m1.S12USBCHARGE_M1PLUS
        assert b'start) echo 0 > /sys/class/power_supply/battery/charger ;;' in m1.S12USBCHARGE_M1PLUS
        mode = next(l for l in run('unsquashfs', '-lls', directory/'rootfs.squashfs', m1.S12USBCHARGE).splitlines()
                    if l.endswith('/'+m1.S12USBCHARGE)).split()[0]
        assert mode == '-rwxr-xr-x', mode
    mode = next(l for l in run('unsquashfs', '-lls', directory/'rootfs.squashfs', Q2MOUNT).splitlines() if l.endswith('/'+Q2MOUNT)).split()[0]
    assert mode.startswith('-rwx') and mode[9] == 'x', mode
    assert demo[fileoff(demo, CARD_MOUNT_FMT):][:20] == CARD_MOUNT_LINE[1]
    assert read('rootfs.squashfs', BLUEALSA2) == read('stock.squashfs', BLUEALSA2).replace(*BT_KEEPALIVE)  # keep-alive 5 s, Receive Audio
    if m1plus:
        old = read('stock.squashfs', q2.BLUEALSA_APLAY)
        new = read('rootfs.squashfs', q2.BLUEALSA_APLAY)
        assert new == q2.patch_bt_receive(old, 'default')
        assert manifest['changed_assets'][q2.BLUEALSA_APLAY] == dict(original_sha256=sha(old), sha256=sha(new))
        # The pairing answer runs on libbtctl's own loop, found from its symbols (peq.py idle_add_alone): V1.39's library.
        assert sha(read('rootfs.squashfs', 'usr/lib/libbtctl.so')) == sha((directory/'libbtctl.so').read_bytes()) == q2.BTCTL_SHA
        # The code's site skips from the dialog's return to stock's gp reload, past btctl_reply; no other branch lands between.
        from ipod import branch
        site = {a: n for name, a, _, n in words if name == 'BT_PAIR_CODE'}
        assert site[0x4cfd98] == branch(0x10000000, 0x4cfd98, 0x4cfdc0) and site[0x4cfd94] == struct.unpack_from('<I', stock, fileoff(stock, 0x4cfd98))[0]
        into = []
        for a in range(0x4cf480, 0x4d0100, 4):
            w = struct.unpack_from('<I', stock, fileoff(stock, a))[0]
            if w >> 26 in (1, 4, 5, 6, 7) and 0x4cfd90 < a + 4 + (((w & 0xffff) ^ 0x8000) - 0x8000) * 4 < 0x4cfdc0: into.append(a)
        assert into == [0x4d0050]  # stock's "no", which only the skipped answer reaches
    daemon = read('stock.squashfs', BLUETOOTHD)  # a connection the other side opens: 30 s to 1 s
    assert read('rootfs.squashfs', BLUETOOTHD) == bare(daemon.replace(*BT_GRACE), BLUETOOTHD) != bare(daemon, BLUETOOTHD)
    # bluealsa: the A2DP Sink default, DROP jumps, silence sites and one appended LOAD payload.
    from build import BT_DROP, BT_DROP_HANDLER, BT_DROP_PAYLOAD, BT_SILENCE_SITES, BT_SUSPEND_SITES, BT_SINK_DEFAULT, patch_bluealsa, segments
    old, new = read('stock.squashfs', BLUEALSA), read('rootfs.squashfs', BLUEALSA)
    # PT_NOTE's header on: the payload's two LOADs, the headers between moved up one
    header = next(o for o, p in segments(old) if p[0] == 4)
    allowed = set(range(header, segments(old)[-1][0]+32))
    for address, size in ((BT_DROP, 8), (BT_DROP_HANDLER, 8), (BT_SINK_DEFAULT[0], 4),
                          *((a, 4) for a, *_ in BT_SILENCE_SITES + BT_SUSPEND_SITES)):
        off = fileoff(old, address)
        allowed.update(range(off, off+size))
    plain = bare(old, BLUEALSA)
    assert {i for i in range(len(old)) if plain[i] != new[i]} <= allowed
    assert new == bare(patch_bluealsa(old), BLUEALSA)
    assert segments(new)[-2][1][2] == BT_DROP_PAYLOAD
    # No program or library with a payload has memory that is both written and run.
    for path in ('release/bin/demo', 'usr/bin/hciplayer', BLUEALSA, TAG_C):
        flags = [p[6] for _, p in segments(read('rootfs.squashfs', path)) if p[0] == 1]
        assert len(flags) > 2 and not any(f & 3 == 3 for f in flags), (path, flags)
    assert manifest['bluealsa_sha256'] == sha(new)
    from bluealsa import check as check_bluetooth_drop
    check_bluetooth_drop(directory)
    from build import SCROBBLE_CA
    assert read('rootfs.squashfs', SCROBBLE_CA) == (ROOT/'assets/scrobble-ca.pem').read_bytes()
    if m1plus:
        # Generic Streaming icon and the station fallback art.
        xx = 'release/assets/default/raw/images/xx/'
        assert struct.unpack('>II', read('rootfs.squashfs', xx+'stream_app.png')[16:24]) == (40, 40)
        assert struct.unpack('>II', read('rootfs.squashfs', xx+'stream_radio.png')[16:24]) == (52, 52)
    # The crash watchdog only sleeps longer.
    old, new = read('stock.squashfs', WATCHDOG), read('rootfs.squashfs', WATCHDOG)
    assert new == old.replace(*WATCHDOG_SLEEP) and new != old
    # hciplayer's code (.text) differs from stock only in the VBR scan branch, now a nop, the 48 kHz EQ gates,
    # the ID3v2 walker calls, now id3_gain (MP3 ReplayGain), and the player's waits (PAUSE_WAIT, CMD_DONE, IDLE_WAIT);
    # each model's at its own addresses. On the M1 also the output hooks (DAC_RELEASE, USB_BUFFER) and
    # software volume's (MIXER_VOLUME, MIXER_WORDS).
    old, new = read('stock.squashfs', 'usr/bin/hciplayer'), read('rootfs.squashfs', 'usr/bin/hciplayer')
    profile = m1.PLAYER_PROFILE if m1plus else dict(vbr_scan=peq.VBR_SCAN, eq_rate_gates=peq.EQ_RATE_GATES,
                                                    id3_calls=peq.ID3_CALLS)
    assert manifest['peq']['stock_sha256'] == sha(old) and manifest['peq']['sha256'] == sha(new)
    assert (directory/'peq'/'stock-hciplayer').read_bytes() == old
    text = re.search(r'\.text +PROGBITS +[0-9a-f]+ ([0-9a-f]+) ([0-9a-f]+) ', run('readelf', '-SW', directory/'peq'/'stock-hciplayer'))
    start, size = int(text[1], 16), int(text[2], 16)
    off = fileoff(old, profile['vbr_scan'])
    # the M1's audited words, checked as the EQ gates: get-music-info's NULL branches (MEDIA_INFO_NULL) and the
    # FLAC metadata walk's exits (FLAC_META_EOF). The pause loop's sleep is stock's: PAUSE_WAIT replaces it
    if m1plus: profile = dict(profile, eq_rate_gates=(*profile['eq_rate_gates'],
                                                      *profile['media_info_null'], *profile['flac_meta_eof']))
    gates = [fileoff(old, a) for a in (*(a for a, _, _ in profile['eq_rate_gates']), *profile['id3_calls'])]
    if m1plus:  # peq.py's bad-next, exit, preload, FLAC seek and gapless fixes at V2.3's sites: a j or jal to the payload's hook,
        # or the word peq.py writes (PLAYER_PROFILE's probe_stop .. seek_words, mp3_alloc .. mov_edits, pause_wait .. idle_wait,
        # dac_release, usb_buffer, mixer_volume, mixer_words, volume_float, pcm16, pcm16_scale)
        ps = symbols(directory/'peq'/'peq.elf')
        assert {'__stack_chk_guard', '__stack_chk_fail', 'guarded_main'} <= set(ps)
        assert '__stack_chk_fail' in run('readelf', '-sW', directory/'peq/peq_player.c.o')
        hooks = [(a, j(ps[n])) for a, _, n in (*profile['probe_stop'], profile['stop_fill'], *profile['preload_close'],
                                               profile['preload_publish'], profile['flac_gate'], profile['seek_nosync'], profile['seek_packet'])]
        hooks += [(a, jal(ps[n])) for a, _, n in (*profile['stop_sites'], *profile['stop_stores'], profile['forced_eof'], profile['exit_hold'],
                                                 profile['preload_failed'], profile['cold_clear'], profile['preload_spawn'], profile['preload_taken'],
                                                 profile['mp3_alloc'], profile['mp3_filter'], profile['mp3_read'],
                                                 *profile['stream_hooks'], profile['pause_wait'], profile['cmd_done'], profile['idle_wait'],
                                                 *profile['dac_release'], profile['mixer_volume'], profile['pcm16'])]
        hooks += [(a, w) for a, _, w in (*profile['stop_nops'], *profile['preload_fail_stores'], *profile['seek_words'], *profile['stream_words'],
                                         profile['lavf_priv'], profile['mov_edits'], *profile['usb_buffer'], *profile['mixer_words'],
                                         profile['volume_float'], profile['pcm16_scale'])]
        hooks += [(peq.MAIN_HI[0], 0x3c040000 | ps['guarded_main'] + 0x8000 >> 16),
                  (peq.MAIN_LO[0], 0x24840000 | ps['guarded_main'] & 0xffff)]
        assert len({a for a, _ in hooks}) == len(hooks) == 63
        assert [struct.unpack_from('<I', new, fileoff(old, a))[0] for a, _ in hooks] == [w for _, w in hooks]
        # the MP3 trim's fill and close slots, in the audio demuxer's descriptor (rodata, outside .text)
        assert [struct.unpack_from('<I', new, fileoff(old, a))[0] for a, _, _ in (profile['mp3_fill'], profile['mp3_close'])] == \
            [ps['mp3_fill'], ps['mp3_close']]
        # ao_alsa's init and uninit slots (rodata): ao_init, ao_uninit
        assert [struct.unpack_from('<I', new, fileoff(old, a))[0] for a, _, _ in (profile['ao_init_slot'], profile['ao_uninit_slot'])] == \
            [ps['ao_init'], ps['ao_uninit']]
        # lavcresample's open slot (rodata): rs_open
        assert struct.unpack_from('<I', new, fileoff(old, profile['rs_open_slot'][0]))[0] == ps['rs_open']
        gates += [fileoff(old, a) for a, _ in hooks]
    if not m1plus:
        from peq import IDLE_WAIT, PAUSE_WAIT, CMD_DONE, MP3_ALLOC, MP3_FILTER, MP3_CLOSE, MP3_READ
        gates += [fileoff(old, a) for a in (IDLE_WAIT[0], PAUSE_WAIT[0], CMD_DONE[0], MP3_ALLOC, MP3_FILTER, MP3_READ)]
        ps = symbols(directory/'peq'/'peq.elf')
        for address, value in ((IDLE_WAIT[0], jal(ps['hci_idle_wait'])),
                               (PAUSE_WAIT[0], jal(ps['hci_pause_wait'])), (CMD_DONE[0], jal(ps['hci_command'])),
                               (MP3_ALLOC, jal(ps['mp3_private_alloc'])),
                               (MP3_FILTER, jal(ps['mp3_filter_entry'])), (MP3_CLOSE, ps['mp3_close'])):
            assert struct.unpack_from('<I', new, fileoff(old, address))[0] == value
    # The Q2's FLAC fast paths (tools/peq.py flac_words, on by default) patch hciplayer's sync calls and LPC/output
    # pointers; unported on M1.
    from peq import flac_words
    flac = () if m1plus else flac_words(True, symbols(directory/'peq'/'peq.elf'))
    gates += [fileoff(old, a) for a, _, _ in flac]
    differ = [i for i in range(start, start+size) if old[i] != new[i]]
    assert set(differ) <= {*range(off, off+4), *(i for g in gates for i in range(g, g+4))} and not any(new[off:off+4])
    assert [struct.unpack_from('<I', new, fileoff(old, a))[0] for a, _, _ in profile['eq_rate_gates']] == [p for _, _, p in profile['eq_rate_gates']]
    assert [struct.unpack_from('<I', new, fileoff(old, a))[0] for a, _, _ in flac] == [p for _, _, p in flac]
    id3_gain = symbols(directory/'peq'/'peq.elf')['id3_gain']
    assert {struct.unpack_from('<I', new, fileoff(old, a))[0] for a in profile['id3_calls']} == {0x0c000000 | id3_gain >> 2}
    if m1plus:  # the second gate branches to the EQ's insert (a jal), as peq.py's 0x42feac, not past scaletempo's
        insert, _, _ = next(g for g in profile['eq_rate_gates'] if g[2])  # the loads and first gate are nops
        target = insert + 4 + (struct.unpack_from('<h', old, fileoff(old, insert))[0] << 2)
        assert struct.unpack_from('<I', old, fileoff(old, target))[0] >> 26 == 3, hex(target)
    if m1plus:  # the filter's decoded() calls written_audio_pts(sh, ds) on every block: a leaf, as V1.32's 0x44641c
        words = struct.unpack_from('<64I', old, fileoff(old, profile['written_audio_pts']))
        body = words[:words.index(0x03e00008)]  # up to its first jr $ra
        assert not [w for w in body if w >> 26 == 3 or w & 0xfc00003f == 9], 'written_audio_pts calls out (jal/jalr)'
    names = set(run('unsquashfs', '-l', directory/'rootfs.squashfs').splitlines())
    assert not {'squashfs-root/'+rel for rel in STOCK_EQ} & names, 'Stock EQ assets remain'
    # The kernel mounts the rootfs as it does stock's: build.py's mksquashfs options are stock's own.
    def superblock(image):
        text = run('unsquashfs', '-s', directory/image)
        return re.search(r'^Compression (\w+)$', text, re.M)[1], re.search(r'^Block size (\d+)$', text, re.M)[1]
    assert superblock('rootfs.squashfs') == superblock('stock.squashfs'), (superblock('rootfs.squashfs'), superblock('stock.squashfs'))
    # The update archive: stock's members and GNU tar headers, and the MD5s recovery checks.
    archive = directory/('update.bin' if m1plus else 'update.tar')
    assert archive.read_bytes()[257:265] == b'ustar  \0' and sha(archive.read_bytes()) == manifest['update_sha256']
    with tarfile.open(archive) as t:
        assert [(m.name, m.type) for m in t.getmembers()] == [('firmware_v20.info', tarfile.REGTYPE), ('recovery-update', tarfile.DIRTYPE),
            ('recovery-update/xImage', tarfile.REGTYPE), ('recovery-update/rootfs.squashfs', tarfile.REGTYPE)]
        kernel, rootfs = (t.extractfile('recovery-update/'+n).read() for n in ('xImage', 'rootfs.squashfs'))
        info = t.extractfile('firmware_v20.info').read().decode()
    assert rootfs == (directory/'rootfs.squashfs').read_bytes() and sha(kernel) == manifest['kernel_sha256']
    assert info == f"{manifest.get('model', 'Shanling Q2')}\n{manifest['version']}\n{hashlib.md5(kernel).hexdigest()}  recovery-update/xImage\n" \
                   f"{hashlib.md5(rootfs).hexdigest()}  recovery-update/rootfs.squashfs\n"
    # The helpers can start: their loader and every library they name are in the rootfs.
    libs = {n.rsplit('/', 1)[-1] for n in names if n.startswith(('squashfs-root/lib/', 'squashfs-root/usr/lib/'))}
    with tempfile.TemporaryDirectory(prefix='helpers-') as tmp:
        for rel in (HELPER, BOOT, *([REMOTE] if manifest['dev'] else [])):
            elf = pathlib.Path(tmp)/rel.rsplit('/', 1)[-1]
            elf.write_bytes(read('rootfs.squashfs', rel))
            interp = re.search(r'\[Requesting program interpreter: (\S+)\]', run('readelf', '-lW', elf))[1]
            needed = re.findall(r'\(NEEDED\)\s+Shared library: \[(\S+)\]', run('readelf', '-dW', elf))
            assert 'squashfs-root'+interp in names and needed and set(needed) <= libs, (rel, interp, set(needed) - libs)
    # The init scripts as the device runs them, not only build.py's fragments.
    boot_check(read('rootfs.squashfs', S90PLAY))
    logo_check(read('rootfs.squashfs', S11LOGO))

def m1plus_checks(directory, manifest, stock, demo, read):
    """An M1 Plus build changes V2.3's demo only at M1PLUS_HOOKS, window_manager_paint and the
    identity strings, and its rootfs only in the files build.py names; and V2.3 still provides
    what the boot hook relies on."""
    import filecmp, os, pathlib, re, struct, subprocess, tarfile, tempfile
    from build import (sha, run, fileoff, segments, symbols, BASE, SCRATCH, RTC_WRITE, RTC_READ, WIFI_LPS, TAG_C, ICONS, STOCK_EQ,
                       OBSOLETE, HELPER, BOOT, REMOTE, SCROBBLE_CA, BLUEALSA, BLUEALSA2, BLUEALSA_APLAY, BLUETOOTHD, WATCHDOG, S90PLAY, S11LOGO,
                       Q2MOUNT, SD_MOUNT, WIFI_CONNECT, PASSWD, GROUP)
    from m1plus import (pic_gp, M1PLUS_HOOKS, M1PLUS_GP, WM_PAINT_LEAF_M1PLUS, GRADIENT_LEAF_M1PLUS, QUEUE_LEAF_M1PLUS, FONT_GLYPH_LEAF_M1PLUS, PDR_M1PLUS, LOCK_CLOCK_12H,
                        call_site_words, M1PLUS_PRIVATE_FUNCTIONS, M1PLUS_SHIMS, M1PLUS_UNRESOLVED, m1plus_inc,
                        M1PLUS_UNPORTED_SOURCES, M1PLUS_NAV_STANDINS, m1_q2cgi, web_page,
                        CARD_MOUNT_M1PLUS, FORMAT_MOUNT_M1PLUS, DMR, DLNA_COVER_DEMO, DLNA_COVER_DMR, dlna_cover_address, S12USBCHARGE, HIFI_ACCOUNT, TIDAL_HTTP_M1PLUS, M1PLUS_QUOTE_SIZES, M1PLUS_RECORD_SORTS)
    from build import PIXEL_LEAVES, THTTPD_CONF, THTTPD_HOOK
    CGIS = ['usr/share/web/cgi-bin/%s.cgi' % n for n in ('create', 'delete', 'list', 'download', 'upload')]
    ps = symbols(directory/'patch.elf')
    from build import GUARDED
    from peq import UI_SOURCES
    assert {'__stack_chk_guard', '__stack_chk_fail', 'guarded_main', 'stock_main_trampoline'} <= set(ps)
    for name in GUARDED - M1PLUS_UNPORTED_SOURCES:
        obj = name + '.o' if name in UI_SOURCES else name[:-2] + '.o'
        assert '__stack_chk_fail' in run('readelf', '-sW', directory/obj), name
    # The local page uses the V2.3 painters, and the source page uses the shared host.
    assert '#if M1PLUS\n#include "m1plus_np_view.c"\n#else\n' in (ROOT/'patch/now_playing.c').read_text()
    view_c = (ROOT/'patch/m1plus_np_view.c').read_text()
    assert re.fullmatch(r'/\*.*?\*/\n#if M1PLUS\n.*\n#endif\n', view_c, re.S) and view_c.count('#endif') == view_c.count('#if ')
    assert {'np_write', 'np_view_theme', 'np_bar_fill', 'np_scrub_start', 'np_scrub_drag', 'np_scrub_end', 'np_scrub_gone', 'np_scrubbing',
            'np_scrub_shown', 'np_repaint', 'settle_poll', 'source_page', 'source_open', 'source_key'} <= set(ps)
    assert not {'spot_np_page', 'spot_now_playing', 'spot_open', 'spot_stop'} & set(ps)
    # A shim is a stand-in some payload source calls (a row nothing uses is dropped), and the stand-in is defined once.
    nav = (ROOT/'patch/m1plus_nav_shims.c').read_text() + (ROOT/'patch/m1plus_sha256.c').read_text()  # tk_sha256_*: its own file
    users = ''.join(f.read_text() for f in (ROOT/'patch').glob('*.[ch]') if f.name not in ('m1plus_nav.h', 'm1plus_nav_shims.c', 'm1plus_sha256.c'))
    for name in M1PLUS_SHIMS:
        assert len(re.findall(rf'^\w[\w *]* {name}\(', nav, re.M)) == 1, f'{name}: no stand-in in m1plus_nav_shims.c'
        assert re.search(rf'\b{name}\(', users), f'{name}: no payload source calls it; drop its M1PLUS_SHIMS row'
    assert not any(name in ps for name in M1PLUS_UNRESOLVED)
    # tk_sha256_* (m1plus_sha256.c), the payload's own, on FIPS 180-2's vectors under Unicorn: the context in
    # netupdate_sha256's 128 bytes, a byte past it untouched, and the input in pieces of any length.
    from mips import machine, call
    S = 0x7f000000
    u = machine((directory/'patch.elf').read_bytes(), S)
    def sha256(*pieces):
        u.mem_write(S, b'\xa5' * 0x100)
        assert call(u, ps['tk_sha256_init'], S, sp=S + 0xff00, done=S + 0xfff0) == 0
        for data, times in pieces:
            u.mem_write(S + 0x200, data)
            for _ in range(times): assert call(u, ps['tk_sha256_hash'], S, S + 0x200, len(data), sp=S + 0xff00, done=S + 0xfff0) == 0
        assert call(u, ps['tk_sha256_done'], S, S + 0x100, sp=S + 0xff00, done=S + 0xfff0) == 0
        assert u.mem_read(S + 0x80, 1) == b'\xa5'
        return bytes(u.mem_read(S + 0x100, 32)).hex()
    assert sha256() == 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
    assert sha256((b'abc', 1)) == 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'
    assert sha256((b'abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq', 1)) == (
        '248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1')
    assert sha256((b'a' * 1000, 999), (b'a' * 999, 1), (b'a', 1)) == (  # a million 'a'
        'cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0')
    payload = (directory/'patch.bin').read_bytes()
    assert (sha(stock), sha(demo), sha(payload)) == (manifest['stock_demo_sha256'], manifest['demo_sha256'], manifest['patch_sha256'])
    # The iPod UI is the only UI. Its code edits and page rewrites (tools/m1plus_ipod.py) are what each Phase 4
    # item has audited so far: the TagLib cover library, the style files (4.1) and the pages in REWRITES.
    import m1plus_ipod
    # 4.3's one code edit: V2.3's list_view layout slot is ipod_list_layout.
    slot = dict(address=hex(0x908e38), original=hex(0x60edb0), patched=hex(ps['ipod_list_layout']),
                purpose='settings lists stack SET_ROW rows and map their children')
    # 4.4's: the library rows' immediates (pitch and body, the text re-centred by half the body's growth), each row
    # constructor's layout call made compact_set_row_layout, and the two rebinds' resizes gone (pinned below).
    edits = [dict(address=a, original=hex(int(w, 16)), patched=hex(int(w, 16) & 0xffff0000 | {'pitch': m1ipod.PITCH, 'body': m1ipod.BODY}.get(g['value'], g['value'])),
                  purpose=g['purpose']) for g in M1_AUDIT['immediates'] for a, w in g['sites']]
    grown = (m1ipod.BODY - m1plus_ipod.M1['LIB_STOCK_BODY']) // 2
    assert [g['value'] for g in M1_AUDIT['immediates']] == ['pitch', 'body', 10 + grown, 30 + grown, 32 + grown]
    edits += [dict(address=a, original='0x320f809', patched=hex(m1ipod.jal(ps['compact_set_row_layout'])), purpose=M1_AUDIT['row_layout_calls']['purpose'])
              for a, _ in M1_AUDIT['row_layout_calls']['sites']]
    edits += [dict(address=hex(a), original='0x320f809', patched='0x0', purpose='library rebind retains the width owned by its row layouter')
              for a in (0x534b6c, 0x529520)]
    # The private entries the payload calls and V2.3's event ids, pinned against stock.
    # Hooked entries keep the third word after the patch replaces the first two.
    assert M1_AUDIT['private_prologues'] == {
        'stock_search': '4e001c3c9c369c2721e09903',
        'm1_home_click': '4d001c3cd02d9c2721e09903',
        'standby_row': '56001c3c2ce39c2721e09903',
        'shutdown_row': '56001c3c84e49c2721e09903',
    }
    events = {'0x536b70': 'EVT_INPUT_POINTER_DOWN', '0x536bbc': 'EVT_KEY_UP', '0x536bf4': 'EVT_POINTER_MOVE_BEFORE', '0x536c10': 'EVT_POINTER_DOWN'}
    assert M1_AUDIT['event_abi_words'] == {a: struct.pack('<I', 0x24050000 | m1plus_inc(e)).hex() for a, e in events.items()}
    assert [m1plus_inc(e) for e in events.values()] == [0xff, 0x113, 0x102, 0x100]
    pinned = [(M1PLUS_PRIVATE_FUNCTIONS[n], h, 8 if n in M1PLUS_HOOKS else 0)
              for n, h in M1_AUDIT['private_prologues'].items()]
    pinned += [(int(a, 16), h, 0) for a, h in M1_AUDIT['event_abi_words'].items()]
    for address, original, patched_prefix in pinned:
        offset = fileoff(stock, address)
        end = offset + len(original) // 2
        assert stock[offset:end].hex() == original, hex(address)
        assert demo[offset + patched_prefix:end].hex() == original[2 * patched_prefix:], hex(address)
    # 4.5's: Home's playing strip's tap is not bound, and its boot resume is ringnav_boot's; the init and refresh's
    # returns with the grid's widgets gone are pinned as they are (m1plus_ipod.json home).
    home = M1_AUDIT['home']
    home_edits = [dict(address=a, original=hex(int(w, 16)), patched='0x0', purpose=why) for _, _, a, w, why in home['unbound']]
    a, w, why = home['boot_resume']
    home_edits.append(dict(address=a, original=hex(int(w, 16)), patched=hex(m1ipod.jal(ps['ringnav_boot'])), purpose=why))
    # 4.6's: the status bar's tap opens the VOLUME page within the bar's 30 px, not 42 (the top row's first 12 px); V2.3's
    # Now Playing lookups all recurse, and the A-B dots' arithmetic is the bar's x, width and row, pinned as they are.
    playing = M1_AUDIT['playing']
    np_edits = [dict(address=a, original=w, patched=n, purpose=why) for a, w, n, why in playing['status_tap']]
    assert 'variant' not in manifest and manifest['compact_code'] == edits + [slot] + np_edits + home_edits, manifest['compact_code']
    assert len(playing['recursive_lookups']) == 38 and all(w == '0x24060001' for _, w, _ in playing['recursive_lookups'])
    assert [int(w, 16) & 0xffff for _, w, _ in playing['ab_dots']] == [
        m1plus_ipod.M1['NP_BAR_W'], m1plus_ipod.M1['NP_BAR_X'], *[m1plus_ipod.M1['NP_AB_Y']] * 3]
    for a, w, why in playing['recursive_lookups'] + playing['ab_dots']:
        assert struct.unpack_from('<I', demo, fileoff(demo, int(a, 16)))[0] == int(w, 16), why
    for a, w, why in home['safe_returns'] + [r[:2] + ['the pointer-up event id'] for r in home['unbound']]:
        assert struct.unpack_from('<I', demo, fileoff(demo, int(a, 16)))[0] == int(w, 16), why
    # 4.7's: V2.3's pull-down (dropdown_dialog) keeps V1.32's states (1 and 2 dragged or sliding, 3 open, 0 shut) and
    # opens from QUICK_EDGE_PX; the confirm's prompts and checks end above CONFIRM_TOP; the playlist page's rows are one
    # rebuild, called with any widget of its window, and it binds no key-up of its own.
    quick, confirm, playlist = M1_AUDIT['quick'], M1_AUDIT['confirm'], M1_AUDIT['playlist']
    def word_at(a): return struct.unpack_from('<I', demo, fileoff(demo, int(a, 16)))[0]
    assert symbols(directory/'stock-demo')['dialog_dropdown_dialog_init'] == int(quick['init'][0], 16)
    assert [word_at(a) & 0xffff for a, _, _ in quick['edge']] == [m1plus_ipod.M1['QUICK_EDGE_PX']]
    assert [word_at(a) & 0xffff for a, _, _ in quick['events']] == [0x103, 0xff, 0x101, m1plus_ipod.M1['EVT_WINDOW_CLOSE']]
    rows = [(word_at(y) & 0xffff, word_at(h) & 0xffff) for y, _, h, _, _ in confirm['prompt_rows']]
    assert max(y + h for y, h in rows) == m1plus_ipod.CONFIRM_PROMPTS_END < m1plus_ipod.M1['CONFIRM_TOP'], rows
    demo_syms = symbols(directory/'stock-demo')
    rebuild = int(playlist['rebuild'], 16)
    assert all(word_at(a) == 0x04110000 | ((rebuild - int(a, 16) - 4) >> 2) & 0xffff for a, _, _ in playlist['calls'])
    assert word_at(playlist['add_mode'][0]) & 0xffff == m1plus_ipod.M1['PLAYLIST_ADD_MODE'] & 0xffff
    # Add to Playlist from a hold menu (qm_run) opens V2.3's playlist_page in add mode 1, whose row click adds
    # the batch selection from pdeq_showlist as the context's class, as V1.32's does (the payload's names).
    import m1plus
    got = lambda a: word_at(hex(m1plus.M1PLUS_GP - (0x10000 - (word_at(a) & 0xffff))))
    assert [got(a) for a, _, _ in playlist['add_rows'][3:5]] == [demo_syms[m1plus.M1PLUS_CONTEXT_ALIASES.get(n, n)] for n in
                                                                ('p_vector_select_record', 'p_deque_showlist')]
    # V2.3 has no localmusic/ pages: the payload names none (V063m's hold menu opened a localmusic/playlist_page).
    assert b'localmusic/' not in payload, 'patch.bin names a localmusic/ page'
    # Inside System or Playback settings V2.3 disables that switch and binds it no click: dimmed by design.
    assert [got(quick['into'][i][0]) for i in (0, 2, 4)] == [demo_syms[n] for n in
                                                             ('syssetinto_flag', 'playsetinto_flag', 'widget_set_enable')]
    # Shut Down? below Quick Settings (1.8.0): the edge's slti tests the touch's start (pressdown_y, loaded at 0x4cdac8),
    # and ringnav_input moves a touch on a prompt down to QS_PULL_Y, that edge.
    assert got('0x4cdac8') == demo_syms['pressdown_y'] and word_at('0x4cdacc') == 0x8c440000  # lw a0,0(v0)
    assert m1plus_ipod.M1['QS_PULL_Y'] == m1plus_ipod.M1['QUICK_EDGE_PX']
    for a, w, why in (quick['edge'] + quick['states'] + quick['events'] + quick['into'] + playlist['calls'] + playlist['events'] +
                      playlist['add_rows'] + [playlist['add_mode']] + [r[:2] + [r[4]] for r in confirm['prompt_rows']] +
                      [r[2:] for r in confirm['prompt_rows']]):
        assert word_at(a) == int(w, 16), why
    raw_styles = 'release/assets/default/raw/styles/'
    # V2.3's pages in English (english_ui over M1_ENGLISH): every text and key name of every shipped page has no Chinese
    # left; a page with Chinese is its rewrite (or stock's) given in English, each English text with tr_text so a
    # language pack reaches it, or a key with that text (M1_ENGLISH_KEYS), but the T9 keyboards, which are rebuilt (M1_T9, checked below): 36 pages change, among
    # them ones only V2.3 has.
    from build import CJK
    from langpack import read_table
    from m1plus import M1_ENGLISH, M1_ENGLISH_IN, M1_ENGLISH_KEYS, M1_PAGES, M1_T9, m1_english_ui
    from ipod import decode, walk
    raw_ui = 'release/assets/default/raw/ui/'
    pages = re.findall(r'/raw/ui/(.+\.bin)$', run('unsquashfs', '-l', directory/'stock.squashfs'), re.M)  # added pages are checked below
    english = dict(read_table(read('rootfs.squashfs', 'release/assets/default/raw/strings/en_US.bin')))
    assert M1_ENGLISH_KEYS and all(english[key] == text for text, key in M1_ENGLISH_KEYS.items())
    chinese = set()
    for page in pages:
        old, new = read('stock.squashfs', raw_ui + page), read('rootfs.squashfs', raw_ui + page)
        texts = [n[2] for n in walk(decode(new))]
        assert not any(CJK.search(t.get('text', '') + t.get('name', '')) for t in texts), page
        if not CJK.search(old.decode('utf-8', 'replace')):
            continue
        chinese.add(page)
        if page in M1_T9:
            assert manifest['changed_assets'][raw_ui + page] == dict(original_sha256=sha(old), sha256=sha(new)), page
            continue
        edited = (m1plus_ipod.patch_asset(page, old) if page in m1plus_ipod.UI_ASSETS else
                  M1_PAGES[page](old) if page in M1_PAGES else old)
        assert new == m1_english_ui(page, edited, M1_ENGLISH, M1_ENGLISH_IN), page
        assert all(t.get('tr_text') == M1_ENGLISH_KEYS.get(t['text'], t['text'])
                   for e, t in zip(walk(decode(edited)), texts) if CJK.search(e[2].get('text', ''))), page
        if new != old:
            assert manifest['changed_assets'][raw_ui + page] == dict(original_sha256=sha(old), sha256=sha(new)), page
    assert len(chinese) == 38 and {'usbmode_page.bin', 'dialog/dialog_daccharge.bin', 'dialog/preequalizer_dialog.bin', 'dialog/playlist_sort_dialog.bin',
                                   'systemset/keylock_page.bin', 'search_page.bin', *M1_T9} <= chinese
    # The T9 keyboard (t9_keyboard): one tree in both of V2.3's files, upstream's keys on every page, each label inside
    # its key in the shipped font at its style's size, and the styles and pictures it names V2.3's own.
    from build import T9_PAGES
    from ipod import png_header, style_props
    from fontTools.ttLib import TTFont
    t9 = read('rootfs.squashfs', raw_ui + M1_T9[0])
    assert all(read('rootfs.squashfs', raw_ui + page) == t9 for page in M1_T9)
    styles = {(style, prop): value for widget, style, state, prop, _, value in style_props(read('rootfs.squashfs', raw_styles + 'default.bin'))
              if widget == 'button' and state == 'normal'}
    font = TTFont(io.BytesIO(read('rootfs.squashfs', FONT)))
    cmap, advances, em = font.getBestCmap(), font['hmtx'], font['head'].unitsPerEm
    assert [page[2]['name'] for page in decode(t9)[3][1][3]] == list(T9_PAGES)
    for key in (n for n in walk(decode(t9)) if n[0] == 'button'):
        text, size = key[2].get('text', ''), int.from_bytes(styles[key[2]['style'], 'font_size'], 'little')
        assert sum(advances[cmap[ord(c)]][0] for c in text) * size / em <= key[1][2] - 2, (text, key[1][2])
        for image in key[3]: assert png_header(read('stock.squashfs', f"release/assets/default/raw/images/xx/{image[2]['image']}.png"))
    changed_ui = {p for p in chinese if read('stock.squashfs', raw_ui + p) != read('rootfs.squashfs', raw_ui + p)}
    assert chinese - changed_ui == {'search_page.bin'}  # its Chinese is the edit's tips, which stock sets (search_tips1)
    keylock = {n[2]['name']: n for n in walk(decode(read('rootfs.squashfs', raw_ui + 'systemset/keylock_page.bin')))}
    for i, text in enumerate(('Lock Volume Only', 'Lock Buttons Only', 'Lock Volume & Buttons'), 1):
        label, radio = keylock[f'scrlabel{i}'], keylock[f'img_choice{i}']
        assert (label[0], label[1], label[2]['text']) == ('hscroll_label', [12, 20, 258, 20], text)
        assert radio[1] == [282, 17, 26, 26]
    # Power's standby note breaks at a space, and Update Local Music's first label uses the room up to its switch
    power = {n[2].get('name'): n[2] for n in walk(decode(read('rootfs.squashfs', raw_ui + 'systemset/powermanager_page.bin')))}
    assert power['standby_labelinfo']['word_wrap'] == 'true'
    update = {n[2].get('name'): n for n in walk(decode(read('rootfs.squashfs', raw_ui + 'systemset/updatemusic_page.bin')))}
    assert update['scrlabel_auto'][1] == [12, 20, 231, 20]
    # Full scan's place (library_scan.c ringnav_updatemusic): V2.3's own page has one scroll_view, under this name, not the
    # Q2's "scroll_view", with its three rows straight inside
    view = re.search(r'#define VIEW_UPDATEMUSIC "(\w+)"', (ROOT/'patch/m1plus_offsets.inc').read_text())[1]
    rows, = [n for n in walk(decode(read('stock.squashfs', raw_ui + 'systemset/updatemusic_page.bin'))) if n[0] == 'scroll_view']
    assert view == rows[2]['name'] == 'updatemusic_scrollview' and [n[2]['name'] for n in rows[3]] == [f'listitem_scan{i}' for i in range(3)]
    # The Albums list (navigation.c album_pitch): V2.3's page has one scroll_view, under this name, empty until its builder's rows
    view = re.search(r'#define VIEW_ALBUMS "(\w+)"', (ROOT/'patch/m1plus_offsets.inc').read_text())[1]
    rows, = [n for n in walk(decode(read('stock.squashfs', raw_ui + 'album_page.bin'))) if n[0] == 'scroll_view']
    assert view == rows[2]['name'] == 'album_scrollview' and not rows[3]
    # Wi-Fi File Transfer's title is whole (no 17-character length) and its instruction scrolls as the Q2's does
    wifits = {n[2]['name']: n[2] for n in walk(decode(read('rootfs.squashfs', raw_ui + 'systemset/wifitransport_page.bin')))
              if 'name' in n[2]}
    assert 'length' not in wifits['label_title'] and wifits['scrlabel_info1']['loop'] == 'true'
    # The playlist sort dialog's rows and OK show the selection's bar, painted on the dialog: none over it has a fill, but
    # OK's while it is pressed
    sort = decode(read('rootfs.squashfs', raw_ui + 'dialog/playlist_sort_dialog.bin'))
    listing, = [n for n in sort[3] if n[0] == 'list_view']
    rows, = listing[3]
    assert rows[0] == 'scroll_view' and [n[2]['name'] for n in rows[3]] == ['listitem_sort_alphabet', 'listitem_sort_time']
    assert {v for n in (listing, rows, *rows[3]) for k, v in n[2].items() if k.endswith(':bg_color')} == {'#00000000'}
    confirm, = [n[2] for n in sort[3] if n[2]['name'] == 'btn_confirm']
    assert {k.split(':')[1]: v for k, v in confirm.items() if k.endswith(':bg_color')} == {
        'pressed': '#362221', **dict.fromkeys(('normal', 'over', 'disable', 'focused'), '#00000000')}
    # So do ⋯'s rows, Tidal's quality rows and the queue's row: V2.3 fills each, over Modern's bar (painted on the
    # dialog), which Light Mode turned into white text on paper. Each keeps the press it had.
    def fills(page, kind, prefix):
        return [{k.split(':')[1]: v for k, v in n[2].items() if k.endswith(':bg_color')}
                for n in walk(decode(read('rootfs.squashfs', raw_ui + page)))
                if n[0] == kind and n[2].get('name', '').startswith(prefix)]
    clear = dict.fromkeys(('normal', 'over', 'disable', 'focused'), '#00000000')
    press = {**clear, 'pressed': '#362221'}
    assert fills('dialog/playmore_dialog.bin', 'list_item', 'listitem') == [
        press, {**clear, 'pressed': '#00000000'}, press, press, press, press, press]
    assert fills('tidal/tidal_playingmore_dialog.bin', 'list_item', 'listitem_') == [clear] * 4
    assert fills('dialog/playqueue_dialog.bin', 'button', 'btn_table_row') == [press]
    # CD ripping's settings rows, on the rip page's tab and on their own page: the list_item_style and
    # list_item_black_style they name are clear, their own fill isn't.
    for page in ('cdripper_page.bin', 'systemset/rippingset_page.bin'):
        assert fills(page, 'list_item', 'listitem0') + fills(page, 'list_item', 'item_timeask') == [
            {**clear, 'pressed': '#00000000'}] * 2, page
    # The Playlists page's Import and Export rows, filled by its style file: the row and its button
    from ipod import style_props
    states = ('normal', 'disable', 'focused', 'over', 'pressed')
    assert {(w, state, v.hex()) for w, st, state, p, _, v in style_props(read('rootfs.squashfs', raw_styles + 'playlist_page.bin'))
            if p == 'bg_color' and st in ('playlist_item_style', 'playlist_btnitem_style')} == {
        *(('button', s, '2e2a19ff' if s == 'pressed' else '00000000') for s in states),
        *(('list_item', s, '00000000') for s in states)}
    assert set(M1_PAGES) - chinese == {'dialog/playmore_dialog.bin', 'dialog/playqueue_dialog.bin',
                                       'tidal/tidal_playingmore_dialog.bin', 'cdripper_page.bin', 'systemset/rippingset_page.bin'}
    login = {n[2]['name']: n[2] for n in walk(decode(read('rootfs.squashfs', raw_ui + 'hifi/userlogin_page.bin'))) if 'name' in n[2]}
    assert [(login[n]['tips'], login[n]['tr_tips']) for n in ('ssid_edit', 'password_edit')] == [('Username',) * 2, ('Password',) * 2]
    # Stock's English labels (relabel over M1_LABELS): Idle reads Power, sset_prove Certification, no Chinese
    # left but the language names; the table reads back through langpack with only those values changed.
    from build import relabel
    from m1plus import M1_LABELS
    from langpack import read_table
    strings = 'release/assets/default/raw/strings/en_US.bin'
    old, new = read('stock.squashfs', strings), read('rootfs.squashfs', strings)
    assert new == relabel(old, M1_LABELS) and len(M1_LABELS) == 47
    assert manifest['changed_assets'][strings] == dict(original_sha256=sha(old), sha256=sha(new))
    before, after = read_table(old), read_table(new)
    # 405: V2.1's 404 and V2.3's playlist_sort_time (the sort dialog's Time added); every other key and value is V2.1's
    assert [k for k, _ in before] == [k for k, _ in after] and len(after) == 405
    renamed = {k.decode(): (o.decode(), n.decode()) for k, o, n in M1_LABELS}
    assert {k: (o, n) for (k, o), (_, n) in zip(before, after) if o != n} == renamed
    table = dict(after)
    assert table['sset_powermanager'] == 'Power' and table['sset_prove'] == 'Certification' and table['hifimusic'] == 'HiFi Music'
    assert table['system_reset'] == 'Backup & Reset'  # System's row and its page's title (m1plus_nav_sysset.c ringnav_reset)
    assert table['sset_carmode'] == 'In-Vehicle Mode'  # Power's row (m1plus_nav_power.c), in upstream's words
    assert table['player_multiple'] == 'Speed'  # ⋯'s speed row, whole in its 60 px label
    # Wi-Fi File Transfer's run-time lines: upstream's instruction, a three-line note
    assert (table['wifits_info1'], table['wifits_info2']) == (
        'Open this address in a browser:', 'Use the same Wi-Fi as your browser. Stay on this page: leaving it stops the transfer.')
    # Controls' Double Tap row (m1plus_nav_display.c), either GPIO's, whole before its switch
    assert (table['sset_doublewake'], table['sset_tswake']) == ('Double Tap Wake', 'Tap to Wake')
    # Folder Covers, whole before its switch, and the standby note, which the Power page's init sets over the asset's
    assert (table['playset_foldercover'], table['powerm_standbyinfo']) == (
        'Folder Covers', 'After 5 minutes without playback or input, it goes into standby.')
    # System's title and rows in upstream's words: System, Wireless, Network, Display, Lock Screen
    assert [table[k] for k in ('sysset', 'sset_wifiset', 'sset_netservice', 'sset_display', 'sset_screenlock')] == [
        'System', 'Wireless', 'Network Services', 'Display', 'Lock Screen']
    # Playback's labels in upstream's words: its title, Default Volume, Enlarged Album Art, Digital Filters, Memory Playback
    assert [table[k] for k in ('playset', 'pset_bootvol', 'pset_covermode', 'pset_filter', 'pset_memplay')] == [
        'Playback', 'Default Volume', 'Enlarged Album Art', 'Digital Filters', 'Memory Playback']
    assert {k for k, v in after if CJK.search(v)} == {'lan_japanese', 'lan_simplified', 'lan_traditional'}
    assert read('rootfs.squashfs', THTTPD_CONF) == read('stock.squashfs', THTTPD_CONF).replace(*THTTPD_HOOK)
    assert set(manifest['changed_assets']) == {TAG_C, TAGLIB, DMR, FONT, BLUEALSA_APLAY, DEFAULT_CONFIG, strings, THTTPD_CONF, *WEB, *CGIS} | {
        raw_ui + p for p in {*m1plus_ipod.REWRITES, *changed_ui, *set(M1_PAGES) - chinese}} | {
        raw_styles + p for p in M1_AUDIT['styles']} | {
        'release/assets/default/raw/images/xx/' + p for p in {**M1_AUDIT['status_icons'], **M1_AUDIT['quiet_icons'], **M1_AUDIT['clear_icons']}}
    # TagLib's ID3v2 frames: V2.3's libtag.so is V1.39's, and takes build.py's three words as the Q2's does.
    taglib_old, taglib_new = read('stock.squashfs', TAGLIB), read('rootfs.squashfs', TAGLIB)
    assert taglib_new == patch_id3_frames(taglib_old)
    assert manifest['changed_assets'][TAGLIB] == dict(original_sha256=sha(taglib_old), sha256=sha(taglib_new))
    # A DLNA cover's address: the library's limit and the room demo's callers have for it, both or neither.
    dmr_old, dmr_new = read('stock.squashfs', DMR), read('rootfs.squashfs', DMR)
    frames = bytearray((directory/'stock-demo').read_bytes())
    assert dmr_new == dlna_cover_address(frames, dmr_old) and dmr_new != dmr_old
    built = (directory/'demo').read_bytes()
    assert len(DLNA_COVER_DEMO) == 13 and all(built[fileoff(built, a):][:4] == struct.pack('<I', new) for a, _, new in DLNA_COVER_DEMO)
    assert manifest['changed_assets'][DMR] == dict(original_sha256=sha(dmr_old), sha256=sha(dmr_new))
    # Wi-Fi transfer: the Q2's page with the M1's title, and q2cgi over all five stock CGIs, which V2.3 ships as V1.36's.
    for path in WEB:
        old, new = read('stock.squashfs', path), read('rootfs.squashfs', path)
        assert new == web_page(path, old) and b'Shanling Q2' not in new
        assert manifest['changed_assets'][path] == dict(original_sha256=sha(old), sha256=sha(new))
    assert read('rootfs.squashfs', 'usr/share/web/index.html').count(b'<title>Shanling M1 Plus</title>') == 1
    q2cgi = m1_q2cgi((ROOT/'assets/web/q2cgi').read_bytes())  # its firmware() guard on update.bin, update.bin.part
    assert b'update.tar|' not in q2cgi and b'for h in update.bin update.bin.part ' in q2cgi
    for path in CGIS:
        old, new = read('stock.squashfs', path), read('rootfs.squashfs', path)
        assert new == q2cgi and old != q2cgi, path
        assert manifest['changed_assets'][path] == dict(original_sha256=sha(old), sha256=sha(q2cgi))
    # The image's firmware(), run by a POSIX shell on a stand-in card (0: the upload is refused): update.bin and
    # update.bin.part at the root, by any name FAT reads as theirs or a second name for the file; the Q2's names, a
    # folder's update.bin and other names are ordinary files.
    guard = re.search(rb'^firmware\(\) \{.*?^\}$', read('rootfs.squashfs', CGIS[0]), re.M | re.S)[0].decode()
    with tempfile.TemporaryDirectory(prefix='q2cgi-') as tmp:
        card = pathlib.Path(tmp)
        (card/'Music').mkdir(); (card/'update.bin.part').write_bytes(b'PART')
        os.link(card/'update.bin.part', card/'Second.bin')  # the part's other name, as its FAT short name is
        def refused(folder, name):
            return subprocess.run(['sh', '-c', guard + '\nfirmware "$1" "$2"', 'sh', str(folder), name],
                                  env=dict(os.environ, CARD=str(card))).returncode == 0
        for name in ('update.bin', 'UPDATE.BIN', 'update.bin. ', 'update.bin.part', 'Update.Bin.Part.', 'Second.bin'):
            assert refused(card, name) and refused(f'{card}/', name), name
        for name in ('update.tar', 'update.tar.part', 'update.bin.part2', 'firmware.bin'):
            assert not refused(card, name), name
        assert not refused(card/'Music', 'update.bin')
    # Vietnamese's letters: V2.3's default.ttf, which lacks them as V1.36's does, gains each as a composite of its own
    # base letter and marks (font_letters); curly quotes draw the straight glyphs and ♡ takes ♥'s box and advance
    # (font_quotes), as on the Q2.
    from build import font_letters, font_quotes, QUOTES, STOCK_LETTERS
    from fontTools.ttLib import TTFont
    old, new = read('stock.squashfs', FONT), read('rootfs.squashfs', FONT)
    assert new == font_letters(font_quotes(old)) and manifest['changed_assets'][FONT] == dict(original_sha256=sha(old), sha256=sha(new))
    old_font, new_font = TTFont(io.BytesIO(old)), TTFont(io.BytesIO(new))
    old_map, new_map = old_font.getBestCmap(), new_font.getBestCmap()
    letters = [u for lo, hi in STOCK_LETTERS for u in range(lo, hi + 1)]
    assert not any(u in old_map for u in letters) and all(new_font['glyf'][new_map[u]].isComposite() for u in letters)
    assert set(range(0x1ea0, 0x1efa)) <= set(letters)
    # post 3.0 (1.9.1's e6195be8): no glyph names, so glyphs compare by id; stock's mapped glyphs keep theirs
    old_id, new_id = old_font.getGlyphID, new_font.getGlyphID
    assert new_font['post'].formatType == 3
    assert {u: new_id(new_map[u]) for u in old_map} == {**{u: old_id(n) for u, n in old_map.items()},
                                                         **{c: old_id(old_map[q]) for c, q in QUOTES.items()}}
    full, empty = (new_map[c] for c in (0x2665, 0x2661))
    g = new_font['glyf']
    assert new_font['hmtx'][empty] == new_font['hmtx'][full] == (old_font['hmtx'][old_map[0x2665]][0] + 32, g[full].xMin)
    assert abs(g[empty].xMin - g[full].xMin) <= 1 and abs(g[empty].xMax - g[full].xMax) <= 1
    assert abs(g[empty].yMin - g[full].yMin) <= 1 and abs(g[empty].yMax - g[full].yMax) <= 1
    # The config a reset copies: Enlarged Album Art and Standby off, as the Q2's default_config makes it. V2.3's own
    # already says COVERMODE=0, so only STANDBYMODE and SAVEPOWERMODE change; V2.3 has no WHEELMODE.
    config, stock_config = read('rootfs.squashfs', DEFAULT_CONFIG), read('stock.squashfs', DEFAULT_CONFIG)
    assert stock_config.count(b'\nSTANDBYMODE=1\n') == stock_config.count(b'\nSAVEPOWERMODE=0\n') == 1 and b'WHEELMODE' not in stock_config and stock_config.endswith(b'\n')
    assert config == stock_config.replace(b'\nSTANDBYMODE=1\n', b'\nSTANDBYMODE=0\n').replace(b'\nSAVEPOWERMODE=0\n', b'\nSAVEPOWERMODE=4\n') and config.count(b'\nCOVERMODE=0\n') == 1
    assert manifest['changed_assets'][DEFAULT_CONFIG] == dict(original_sha256=sha(stock_config), sha256=sha(config))
    stock_syms = symbols(directory/'stock-demo')
    # Each V2.3 iPod page is the stock page the inventory hashed, decodes and re-encodes exactly, and its init
    # function is in V2.3's demo.
    from ipod import decode, encode, walk
    m1_only = {p: r['sha256'] for p, r in M1_AUDIT['m1_only'].items()}  # V2.3 pages no V1.32 page maps to
    assert all(r['why'] for r in M1_AUDIT['m1_only'].values()) and not set(m1_only) & {r['v21'] for r in MAPPED.values()}
    for section in (*SECTIONS, 'm1_only'):
        for page, digest in (m1_only if section == 'm1_only' else M1_AUDIT[section]).items():
            data = read('stock.squashfs', f'release/assets/default/raw/ui/{page}')
            assert sha(data) == digest and encode(decode(data)) == data, page
    for page, row in MAPPED.items():
        assert row['opener'] in stock_syms, f"{page}: no {row['opener']} in V2.3"
    # patch_asset returns every page no rewrite touches as the stock bytes, and refuses what the audit didn't hash,
    # bytes the codec rejects, and a page of the wrong kind (every page's round trip is checked above).
    for page in m1plus_ipod.UI_ASSETS:
        data = read('stock.squashfs', f'release/assets/default/raw/ui/{page}')
        assert page in m1plus_ipod.REWRITES or m1plus_ipod.patch_asset(page, data) == data, page
    # 4.7: Quick Settings, the built pull-down: each switch and its label on the 320 px screen and clear of the others,
    # the label under its icon; the brightness row exactly under the volume panel (vol_paint), inside the dialog; the
    # sysbar's unused widgets transparent in place, never off screen (docs/m1plus-progress.md section 63).
    qs = decode(read('rootfs.squashfs', 'release/assets/default/raw/ui/' + m1plus_ipod.QUICK))
    qs_named = {n[2].get('name'): n for n in walk(qs)}
    boxes = [qs_named[f'{k}_{v}'][1] for i, l in zip(m1plus_ipod.QS_ICONS, m1plus_ipod.QS_LABELS) for k, v in (('img', i), ('label', l))]
    assert all(x >= 0 and x + w <= m1plus_ipod.M1['UI_W'] for x, _, w, _ in boxes)
    assert not any(a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]
                   for i, a in enumerate(boxes) for b in boxes[i + 1:]), boxes
    menu, light = qs_named['view_switchs'][1], qs_named['view_backlight'][1]
    assert light[1::2] == [m1plus_ipod.M1['VOL_PANEL_Y'], m1plus_ipod.M1['VOL_PANEL_H']] and light[1] + light[3] <= qs[1][3] and menu[1] + menu[3] < light[1]
    assert all(qs_named[k][2].get('opacity') == '0' and qs_named[k][1][0] >= 0 for k in ('img_volume', 'label_volume', 'img_digital', 'img_synclink'))
    assert qs_named['slider_backlight'][2]['style'] == 's_ipod_progress' and qs_named['label_wifi'][2]['style:normal:font_size'] == '16'
    # 4.7: the confirm pop-up, the built sheet: full width from the top, Cancel and OK rows from CONFIRM_TOP to its foot,
    # under every prompt V2.3 adds; stock's names, which its init binds.
    cf = decode(read('rootfs.squashfs', 'release/assets/default/raw/ui/' + m1plus_ipod.CONFIRM))
    top, row = m1plus_ipod.M1['CONFIRM_TOP'], 48
    assert cf[1] == [0, 0, m1plus_ipod.M1['UI_W'], top + 2 * row] and cf[2]['self_layout'] == f'default(x=0,y=0,w=100%,h={top + 2 * row})'
    assert [(n[2]['name'], n[2]['text'], n[1]) for n in cf[3]] == [
        ('btn_cancel', 'Cancel', [0, top, m1plus_ipod.M1['UI_W'], row]), ('btn_enter', 'OK', [0, top + row, m1plus_ipod.M1['UI_W'], row])]
    assert not any(k.endswith(('bg_image', 'round_radius')) for k in cf[2])
    # The toast and the rip-complete prompt as built: each box black with V2.3's #666666 edge in styles, no art (the
    # style hook flips styles in Light Mode, not images), its size and place stock's; the prompt's OK button stock's.
    for page, name in ((m1plus_ipod.MSGINFO, 'msginfo_dialog'), (m1plus_ipod.RIPPED, 'rippercompleted_dialog')):
        box = decode(read('rootfs.squashfs', 'release/assets/default/raw/ui/' + page))
        art = decode(read('stock.squashfs', 'release/assets/default/raw/ui/' + page))
        assert box[1] == art[1] == [0, 0, 260, 180] and box[2]['name'] == name and box[3] == art[3], page
        assert not any(k.endswith('bg_image') for k in box[2]) and any(k.endswith('bg_image') for k in art[2]), page
        assert all([box[2][f'style:{s}:{k}'] for k in ('bg_color', 'border_color', 'border', 'border_width')] ==
                   ['#000000', '#666666', 'all', '1'] for s in ('normal', 'disable', 'focused')), page
    # ipod-ui 4.1, the styles: V2.3's default.bin is the file the audit hashed, each edit's old value is in exactly its
    # audited number of states, and the build's file differs from it in those states and nowhere else. Each edited style
    # is one a V2.3 page or its code names (a style nothing uses would edit nothing that paints).
    from ipod import style_props
    with tempfile.TemporaryDirectory(prefix='m1-ui-') as tmp:
        run('unsquashfs', '-q', '-no-xattrs', '-d', f'{tmp}/ui', directory/'stock.squashfs', 'release/assets/default/raw/ui')
        used = {n[2].get('style') for q in pathlib.Path(tmp, 'ui').rglob('*.bin') for n in walk(decode(q.read_bytes()))}
    for rel, audit in M1_AUDIT['styles'].items():
        raw = read('stock.squashfs', raw_styles + rel)
        done = m1plus_ipod.patch_style(rel, raw)
        assert sha(raw) == audit['sha256'] and len(done) == len(raw) and done != raw
        assert sha(done) == manifest['changed_assets'][raw_styles + rel]['sha256'] == sha(read('rootfs.squashfs', raw_styles + rel))
        sites, props = set(), list(style_props(raw))
        for widget, style, prop, old, new, n in audit['edits']:
            at = [a for w, st, _, p, a, v in props if (w, st, p, v) == (widget, style, prop, bytes.fromhex(old))]
            assert len(at) == n and all(done[a:a + 4] == bytes.fromhex(new) for a in at), (style, prop)
            assert style in used or b'\0' + style.encode() + b'\0' in stock, f'{style}: no page or code of V2.3 names it'
            sites.update(i for a in at for i in range(a, a + 4))
        assert {i for i in range(len(raw)) if raw[i] != done[i]} <= sites
        # Every row style of V2.3's lists, settings pages, tables and the hold menu is clear at rest, its press 333333
        # or clear: an opaque row hides the selection bar behind it, and Light Mode turns it to paper (the hold menu's,
        # 4.1's device pass).
        rows = [(st, state, v.hex()) for _, st, state, p, _, v in style_props(done) if p == 'bg_color' and st in (
            'list_item_style', 'list_item_black_style', 'list_itemsort_style', 'btn_tablerow_style')]
        assert len(rows) == (20 if rel == 'default.bin' else 0) and all(v == '00000000' or state == 'pressed' and v == '333333ff'
                                                                       for _, state, v in rows), rows
        # a wrong state count and an unaudited file are refused (patch_style's own checks)
        for bad, why in (({**audit, 'edits': [[*audit['edits'][0][:5], audit['edits'][0][5] + 1], *audit['edits'][1:]]}, 'expected'),
                         ({**audit, 'sha256': '0' * 64}, 'Unaudited')):
            try:
                m1plus_ipod.ipod.patch_style(raw, bad)
            except ValueError as e:
                assert why in str(e), e
            else:
                raise AssertionError(f'{rel}: patch_style took {why!r}')
    page = next(iter(M1_AUDIT['assets']))
    data = read('stock.squashfs', f'release/assets/default/raw/ui/{page}')
    def refuses(path, bad, message):
        try:
            m1plus_ipod.patch_asset(path, bad)
        except ValueError as e:
            assert message in str(e), e
        else:
            raise AssertionError(f'{path}: patch_asset took {message!r}')
    refuses(page, bytes([data[0] ^ 1]) + data[1:], 'unaudited')
    hashed = dict(m1plus_ipod.UI_ASSETS)
    try:  # audited, but not a UI page the codec takes (trailing bytes), or not the kind the path names
        m1plus_ipod.UI_ASSETS[page] = sha(data + bytes(4))
        refuses(page, data + bytes(4), 'Trailing UI data')
        dialog = read('stock.squashfs', 'release/assets/default/raw/ui/dialog/confirminfo_dialog.bin')
        m1plus_ipod.UI_ASSETS[page] = sha(dialog)
        refuses(page, dialog, 'expected a window')
    finally:
        m1plus_ipod.UI_ASSETS.clear(); m1plus_ipod.UI_ASSETS.update(hashed)
    assert m1plus_ipod.patch_code(bytearray(stock), ps) == edits + [slot] + np_edits + home_edits
    # the slot as audited, or nothing; and Home's pinned returns (4.5) and its edits' words likewise
    for at, what in ((0x908e38, 'a changed layout slot'), (0x4cdbd8, "a changed status bar tap's limit"),
                     (0x53d4d4, "a changed A-B dots' width"), (0x53e914, "a changed Now Playing lookup"), (0x535cdc, "a changed Home builder's return"),
                     (0x536a2c, "a changed Home pointer-up binding"), (0x536b04, 'a changed boot resume call')):
        try:
            damaged = bytearray(stock); damaged[fileoff(stock, at)] ^= 1
            m1plus_ipod.patch_code(damaged, ps)
        except ValueError as e:
            assert 'unexpected instruction' in str(e), e
        else:
            raise AssertionError(f'patch_code took {what}')
    # Native evidence for this batch: options are asset rows, not V1.32's kind table;
    # Tidal creates its URL worker on demand, and check_cpumem does only drop_caches work.
    more = list(walk(decode(read('stock.squashfs', 'release/assets/default/raw/ui/dialog/playmore_dialog.bin'))))
    assert [n[2]['name'] for n in more if n[0] == 'list_item'] == [f'listitem{i}' for i in range(7)]
    assert next(n for n in more if n[2].get('name') == 'image3')[2]['image'] == 'p_onlinesearch'
    # the rows Song Options hides by their place (PLAYMORE_PLAYLIST, _ALBUM, _ARTIST, _DELETE), and p_add for its icon
    for row, icon in ((2, 'p_add'), (4, 'player_albuminfo'), (5, 'player_songerinfo'), (6, 'p_delete')):
        assert next(n for n in more if n[2].get('name') == f'image{row}')[2]['image'] == icon
    assert next(n for n in more if n[2].get('name') == 'playmore_listview')[2]['item_height'] == '50'
    pins = {0x513fa0: 0x0320f809, 0x513fb4: 0x0320f809, 0x513fd8: 0x0320f809,
            0x513fdc: 0x24c6dd38, 0x513fe8: 0x0320f809, 0x51dda8: 0xa1230000,
            0x50bf14: 0x0320f809, 0x50bf48: 0x0320f809, 0x50bf64: 0x0320f809,
            0x5d3410: 0x24840d40,
            # V2.3 animator easing callback, not Q2's 0x38 field.
            0x677748: 0xae120044}
    assert all(struct.unpack_from('<I', stock, fileoff(stock, a))[0] == word for a, word in pins.items())
    for n in ('local_era', 'navbar_search', 'row_stream_config'):
        assert struct.unpack('>II', read('rootfs.squashfs', f'release/assets/default/raw/images/xx/{n}.png')[16:24]) == (40,40)
    # the Library's Apps and App Store rows: the card app's disc at the rows' 40 px, V2.3's System Update icon
    xx = 'release/assets/default/raw/images/xx/'
    assert read('rootfs.squashfs', xx+'local_apps.png') == read('rootfs.squashfs', xx+'stream_app.png')
    assert struct.unpack('>II', read('rootfs.squashfs', xx+'local_apps.png')[16:24]) == (40,40)
    assert read('rootfs.squashfs', xx+'local_store.png') == read('stock.squashfs', xx+'system_update.png')
    files = subprocess.run(['unsquashfs', '-l', str(directory/'rootfs.squashfs')], check=True, capture_output=True, text=True).stdout.splitlines()
    assert not {'squashfs-root/'+xx+name for name in ('store.png', 'store.list')} & set(files)  # the App Store fetches them
    # Every page m1plus_contexts.inc lets ringnav navigate is a window V2.3's assets name, as build.py
    # checks contexts.inc's against V1.32's.
    listing = subprocess.run(['unsquashfs', '-l', str(directory/'stock.squashfs')], capture_output=True, text=True).stdout
    windows = set()
    for rel in re.findall(r'squashfs-root/(release/assets/default/raw/ui/\S+\.bin)', listing):
        data = read('stock.squashfs', rel); i = data.find(b'name\0')
        if i >= 0: windows.add(data[i+5:data.index(b'\0', i+5)].decode('utf-8', 'replace'))
    m1_contexts = re.findall(r'"([^"]+)"', (ROOT/'patch/m1plus_contexts.inc').read_text())
    assert m1_contexts and not set(m1_contexts) - windows, set(m1_contexts) - windows
    # Every choice mark's image the M1's code writes or compares with is in V2.3's assets: an image it lacks draws nothing
    # ("select" is the Q2's; V2.3 checks with CHOICE_CHECK). The sources M1 Plus compiles, less their !M1PLUS branches.
    images = set(re.findall(r'raw/images/xx/(\w+)\.png', listing))
    check, = re.findall(r'#define CHOICE_CHECK "(\w+)"', (ROOT/'patch/m1plus_offsets.inc').read_text())
    marks = {check}
    for f in sorted((ROOT/'patch').glob('*.[ch]')) + sorted((ROOT/'patch').glob('*.inc')):
        if f.name in M1PLUS_UNPORTED_SOURCES or f.name in M1PLUS_NAV_STANDINS or f.name == 'm1plus_q2.inc':
            continue
        on = []  # one entry per open #if: True or False under M1PLUS's, None under any other condition
        for line in re.sub(r'/\*.*?\*/', '', f.read_text(), flags=re.S).splitlines():
            word = re.match(r'\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b\s*(!?M1PLUS\b)?', line)
            if word:
                kind, m1 = word.groups()
                if kind.startswith('if'): on.append(None if not m1 else m1 == 'M1PLUS')
                elif kind == 'else' and on[-1] is not None: on[-1] = not on[-1]
                elif kind == 'elif': on[-1] = None
                elif kind == 'endif': on.pop()
            elif False not in on:
                for text in re.findall(r'"((?:[^"\\]|\\.)*)"', line):
                    marks |= {t for t in text.split('\\0') if re.fullmatch(r'(mul)?(un)?select(ed)?', t)}
    assert {'selected', 'unselect'} <= marks and not marks - images, f'choice marks V2.3 lacks: {sorted(marks - images)}'
    allowed = set()  # demo file offsets the build may change
    def jumped(address, name):
        off = fileoff(stock, address)
        assert demo[off:off+8] == struct.pack('<II', 0x08000000 | ps[name] >> 2, 0), f'{name}: no jump at {address:#x}'
        allowed.update(range(off, off+8))
    # Each hook: V2.3's own symbol, or a private routine M1PLUS_PRIVATE_FUNCTIONS names (the gapless
    # pick and open), a PIC entry resolving V2.3's GOT base (the trampoline restores it), now a jump
    # to its payload replacement.
    for name, (address, replacement, _) in M1PLUS_HOOKS.items():
        assert stock_syms.get(name, M1PLUS_PRIVATE_FUNCTIONS.get(name)) == address and pic_gp(stock, address) == M1PLUS_GP, name
        jumped(address, replacement)
    # The call sites in V2.3's own code (CALL_SITES['m1plus']); shared_checks checks their words.
    for _, address, _, _ in call_site_words(True, ps):
        off = fileoff(stock, address)
        allowed.update(range(off, off+4))
    # Library quoting: ringnav_db_quote takes toolsReplceQuote's second argument for the buffer's size, so a caller left
    # passing strlen would have its name emptied, and its list with it. Every way in, in stock's code: each load of the GOT
    # slot (0x8f99ba68, no other register's), none by a jal, and its twin bal behind such a load.
    # 24 pass a constant (addiu $a1, $zero, size, just before the load), 25 what strlen returned: M1PLUS_QUOTE_SIZES', all of them.
    quote, text = stock_syms['toolsReplceQuote'], []
    for _, (kind, o, v, _, size, _, flags, _) in segments(stock):
        if kind == 1 and flags & 1: text += [(v + 4*i, w) for i, w in enumerate(struct.unpack_from(f'<{size//4}I', stock, o))]
    code = dict(text)
    def reaches(a, w): return (w >> 26 == 3 and (w & 0x3ffffff) << 2 == quote) or (
        w >> 16 == 0x0411 and a + 4 + (((w & 0xffff) ^ 0x8000) - 0x8000) * 4 == quote)
    loads = [a for a, w in text if w >> 26 == 0x23 and w >> 21 & 31 == 28 and w & 0xffff == 0xba68]
    assert struct.unpack_from('<I', stock, fileoff(stock, M1PLUS_GP + 0xba68 - 0x10000))[0] == quote
    assert stock.count(struct.pack('<I', quote)) == 3, 'toolsReplceQuote: its address is kept elsewhere too'  # .dynsym, .got and .pdr
    assert len(loads) == 49 and all(code[a] == 0x8f99ba68 for a in loads)
    assert all(code[a+4] == 0x0320f809 or reaches(a+4, code[a+4]) for a in loads)
    assert {a for a, w in text if reaches(a, w)} <= {a+4 for a in loads}
    fixed = {a: code[a-8] & 0xffff for a in loads if code[a-8] >> 16 == 0x2405}
    lengths = [a-16 for a in loads if (code[a-20], code[a-16], code[a+4], code[a+8]) == (0x8f99f710, 0x0320f809, 0x0320f809, 0x00402825)]
    assert len(fixed) == 24 and set(fixed.values()) == {536, 1050, 280, 150}
    assert len(lengths) == 25 and {*fixed, *(a+16 for a in lengths)} == set(loads)
    assert sorted(a for sites in M1PLUS_QUOTE_SIZES.values() for a in sites) == lengths
    for cap, sites in M1PLUS_QUOTE_SIZES.items():
        for a in sites: assert struct.unpack_from('<I', demo, fileoff(demo, a))[0] == 0x24020000 | cap, hex(a)
    # Record sorts: every load of algo_sort_if's GOT slot, each with its one jalr. All go to ringnav_record_sort but the
    # last, in 0x5f2f9c, which nothing reaches: no jal or branch to it, and its address is only in .pdr.
    sorts = sorted((a - distance, a) for distance, sites in M1PLUS_RECORD_SORTS.items() for a in sites)
    loads = [a for a, w in text if w >> 26 == 0x23 and w >> 21 & 31 == 28 and w & 0xffff == 0xf728]
    assert loads == [a for a, _ in sorts] + [0x5f3120] and all(code[a] == 0x8f99f728 for a in loads)
    for a, call in [*sorts, (0x5f3120, 0x5f3124)]:
        assert [b for b in range(a, call + 4, 4) if code[b] == 0x0320f809] == [call], hex(a)
        assert not any(code[b] >> 16 & 0xffe0 == 0x8f80 and code[b] >> 16 & 31 == 25 for b in range(a + 4, call, 4)), hex(a)
        want = 0x0c000000 | ps['ringnav_record_sort'] >> 2 if a != 0x5f3120 else 0x0320f809
        assert struct.unpack_from('<I', demo, fileoff(demo, call))[0] == want, hex(call)
    dead = 0x5f2f9c
    assert stock.count(struct.pack('<I', dead)) == 1
    assert not any((w >> 26 == 3 or w >> 26 == 2) and (w & 0x3ffffff) << 2 == dead or
                   (w >> 26 in (1, 4, 5, 6, 7)) and a + 4 + (((w & 0xffff) ^ 0x8000) - 0x8000) * 4 == dead for a, w in text)
    # The comparators' and utf8_to_pinyin's own code (SORT_SITES_M1PLUS, PINYIN_M1PLUS): V2.3's takes build.py's rewrites, a
    # build has just those, and any word they check changed is refused.
    import build
    from m1plus import SORT_SITES_M1PLUS, PINYIN_M1PLUS
    _, page_offset, cues, scans, _ = SORT_SITES_M1PLUS
    lw = {n: 0x8f990000 | o & 0xffff for n, o in build.got(directory/'stock-demo', stock_syms).items()}
    rewrites = ((build.patch_sort_digits, (stock_syms, ps, SORT_SITES_M1PLUS)), (build.patch_pinyin, (stock_syms, PINYIN_M1PLUS)))
    want = bytearray(stock)
    for patch, args in rewrites: patch(want, lw, *args)
    changed = [i for i in range(0, len(stock), 4) if want[i:i+4] != stock[i:i+4]]
    assert len(changed) == 158 and all(demo[i:i+4] == want[i:i+4] for i in changed), len(changed)
    for i in changed: allowed.update(range(i, i+4))
    pins = [[build.word(stock, M1PLUS_GP - 32736) + page_offset], []]  # the "%s"
    for at in cues: pins[0] += range(at, at + 156, 4)
    for start, _, _, _, key, jp in scans:
        setup = start - (264 if key == 'title' else 160)
        pins[0] += [*range(setup, start + (352 if key == 'folder' and not jp else 348), 4), *(setup - d for d in ((4,) if key == 'folder' else (92, 68, 64, 60, 56)))]
    first, delete, table = PINYIN_M1PLUS
    pins[1] += [*range(first - 32, delete + 104, 4), *range(table, table + 72, 4)]
    image = bytearray(stock)
    for (patch, args), sites in zip(rewrites, pins):
        for site in sites:
            at = fileoff(stock, site); image[at] ^= 1
            try: patch(image, lw, *args)
            except ValueError as error: assert 'unexpected' in str(error)
            else: raise AssertionError(f'{patch.__name__} accepted a changed word at {site:#x}')
            for i in (*changed, at): image[i:i+4] = stock[i:i+4]
        assert image == stock
    # Glyphs (raster.c): lcd_mem_draw_glyph has no symbol. Its address is kept in .pdr alone, and one addiu makes it, in the
    # BGRA8888 lcd's constructor (CALL_SITES GLYPH_DRAW), for the slot lcd_draw_glyph tail-calls. The two one-pixel blends
    # the payload calls stay stock's.
    draw = M1PLUS_HOOKS['lcd_mem_draw_glyph'][0]
    assert stock.count(struct.pack('<I', draw)) == 1 and [a for a, w in text if w & 0xfc00ffff == 0x24000000 | draw & 0xffff] == [0x69d5ec]
    assert not any(w >> 26 in (2, 3) and (w & 0x3ffffff) << 2 == draw or
                   w >> 16 == 0x0411 and a + 4 + (((w & 0xffff) ^ 0x8000) - 0x8000) * 4 == draw for a, w in text)
    assert code[stock_syms['lcd_draw_glyph'] + 8] == 0x8c990048
    for name, words in PIXEL_LEAVES.items():
        address = M1PLUS_PRIVATE_FUNCTIONS[name]
        assert tuple(code[address + 4*i] for i in range(3)) == words, name
    for name, address, replacement, words in (WM_PAINT_LEAF_M1PLUS, GRADIENT_LEAF_M1PLUS, QUEUE_LEAF_M1PLUS, FONT_GLYPH_LEAF_M1PLUS):
        assert stock_syms[name] == address and struct.unpack_from('<III', stock, fileoff(stock, address)) == words
        jumped(address, replacement)
    # The one version literal takes the 5-character tag; the byte past V2.3's NUL is padding.
    at, n = stock.index(b'V2.3\0'), len(manifest['version']) + 1
    assert stock.count(b'V2.3\0') == 1 and stock[at+5:at+n] == bytes(n-5) and demo[at:at+n] == manifest['version'].encode()+b'\0'
    allowed.update(range(at, at+n))
    # V2.3's updater (update_firmware, 0x4e16a0) takes a card's update.bin only if firmware_v20.info's
    # first line is demo's model string and its second has a V and differs from demo's version
    # literal: strcmp, strchr(line, 'V'), strcmp, each string a GOT page plus an addiu.
    updater = fileoff(stock, 0x4e1950)
    assert stock[updater:updater+0x44].hex() == ('2080858fd4f5998f09f8200398baa524a2ff40141800bc8f54f5998f5600052409f82003'
                                                '252080029cff40101800bc8f2080858f25208002d4f5998f09f82003bcbaa524'), 'update_firmware: not the audited checks'
    def compared(lw, addiu):
        page = struct.unpack_from('<I', stock, fileoff(stock, M1PLUS_GP + struct.unpack_from('<h', stock, fileoff(stock, lw))[0]))[0]
        o = fileoff(stock, page + struct.unpack_from('<h', stock, fileoff(stock, addiu))[0])
        return o, stock[o:stock.index(b'\0', o)]
    (_, model), (version_at, version) = compared(0x4e1950, 0x4e195c), compared(0x4e1980, 0x4e1990)
    assert model == manifest['model'].encode() and (version_at, version) == (at, b'V2.3')
    with tarfile.open(directory/'update.bin') as t:
        info = t.extractfile('firmware_v20.info').read().decode().splitlines()
    # This build installs over stock (and stock back over it), and the same build is refused once installed.
    assert info[0].encode() == model and 'V' in info[1] and info[1].encode() != version and info[1] == manifest['version']
    # Knob Navigation Mode remaps the knob on its release (navigation.c knob_nav_active), which is
    # enough because V2.3 turns the volume there: home_page_init binds the window manager's key-up
    # to on_wm_keyup_fun and no key-down at all, and on_wm_keyup_fun opens the volume dialog for
    # 220/221 (key - 220 < 2). V2.3 has no Key Tone (no buzzer command) to port.
    def got(lw): return struct.unpack_from('<I', stock, fileoff(stock, M1PLUS_GP + struct.unpack_from('<h', stock, fileoff(stock, lw))[0]))[0]
    def words(address, n): return struct.unpack_from(f'<{n}I', stock, fileoff(stock, address))
    # ipod-ui 4.1, the paint backbone: V2.3's own code for what the four hooks and the gradient leaf read.
    # style_get_gradient is a leaf: a null style, vtable or slot returns 0, else it tail-calls the style
    # vtable's get_gradient (+0x18), as the Q2's does. style_get_color asks it first (a bal, which returns to
    # STYLE_COLOR_GRADIENT_RET) and takes a gradient's first stop; with none it calls the vtable's get_color (+0x14).
    from ipod import branch
    gradient, color = stock_syms['style_get_gradient'], stock_syms['style_get_color']
    assert words(gradient, 11) == (0x10800009, 0, 0x8c820000, 0x10400006, 0, 0x8c590018, 0x13200003, 0, 0x03200008, 0,
                                   0x03e00008), 'style_get_gradient: not the audited leaf'  # ... lw t9, 0x18(v0); jr t9
    assert words(gradient + 0x2c, 1) == (0x00001025,)  # the null paths return 0
    assert words(color + 0x34, 2) == (0x8ca20000, 0x10400004) and words(color + 0x40, 1) == (0x8c420014,)  # the slot @0x14
    assert words(color + 0xb4, 2) == (0x8c590014, 0x0320f809), 'style_get_color: get_color slot'
    ret = m1plus_inc('STYLE_COLOR_GRADIENT_RET')
    assert ret == color + 0x84 and words(ret - 8, 1) == (branch(0x04110000, ret - 8, gradient),), 'style_get_color: gradient call'
    # gradient_t: the stop count at +8, then 8-byte {color, offset} stops from +0xc (the first stop's color is +0xc,
    # the last's is 8 * nr + 4)
    first, last = stock_syms['gradient_get_first_color'], stock_syms['gradient_get_last_color']
    assert words(first + 0x14, 2) == (0x8ca30008, 0x14600011) and words(first + 0x60, 1) == (0x8ca3000c,)
    assert words(last + 0x14, 2) == (0x8ca30008, 0x14600011) and words(last + 0x60, 2) == (0x00a32821, 0x8ca30004)
    # bitmap_t: w @0, h @4, line length @8, flags u16 @0xc, format u16 @0xe (bitmap_init); formats 1 to 4 are the
    # 4-byte ones (bitmap_get_bpp_of_format's table, whose address is a GOT page plus an addiu).
    init = stock_syms['bitmap_init']
    assert (words(init + 0x7c, 1), words(init + 0x84, 1), words(init + 0x90, 1), words(init + 0xa0, 1)) == (
        (0xae130000,), (0xae140004,), (0xa611000e,), (0xa602000c,)), 'bitmap_init: bitmap_t layout'
    assert words(stock_syms['bitmap_get_line_length'] + 0x18, 1) == (0x8c820008,)
    table = got(0x6440fc) + struct.unpack_from('<h', stock, fileoff(stock, 0x644100))[0]
    assert words(0x6440fc, 1) == (0x8f828054,) and stock[fileoff(stock, table):][:9] == bytes((4, 4, 4, 4, 2, 2, 3, 3, 1)), 'bpp table'
    # image_manager_add(manager, name, bitmap_t *): the name in a1, copied by the cache, and the bitmap in a2, whose
    # first 0x48 bytes it copies
    add = stock_syms['image_manager_add']
    assert words(add + 0x20, 1) == (0x00a09825,) and words(add + 0x40, 1) == (0x00c09025,)  # move s3, a1; move s2, a2
    assert words(add + 0x74, 2) == (0x24060048, 0x02402825) and words(add + 0x98, 1) == (0x02602025,)
    # widget_on_paint_background(widget, canvas): the widget's vtable @0x70, whose on_paint_background (+0x58) it tail-calls
    paint_bg = stock_syms['widget_on_paint_background']
    assert words(paint_bg + 0x30, 1) == (0x8c820070,) and words(paint_bg + 0x3c, 1) == (0x8c590058,)
    # ui_loader_load_widget_with_parent(name, parent): both kept in registers for the load
    load = stock_syms['ui_loader_load_widget_with_parent']
    assert words(load + 0x24, 1) == (0x00808825,) and words(load + 0x30, 1) == (0x00a0a025,)
    # ipod-ui 4.2, the status bar. systembar_timer_start (0x546fc8) arms a 1000 ms timer (addiu a2, zero, 0x3e8) on the
    # callback at 0x546f94: `bal show_sysbar_face; move a0, zero`. The face (systembar_showface, the payload's hook)
    # reads the system_bar global, not its argument, and finds each widget by name; the battery's level is power_capacity
    # and its icon names are bar_charge and bar_lowpower.
    face = stock_syms['show_sysbar_face']
    assert M1PLUS_PRIVATE_FUNCTIONS['systembar_showface'] == face == M1PLUS_HOOKS['systembar_showface'][0]
    assert words(0x547014, 1) == (0x240603e8,) and words(0x546fb0, 2) == (branch(0x04110000, 0x546fb0, face), 0x00002025)
    assert got(0x546798) == stock_syms['system_bar'] and got(0x546d20) == stock_syms['power_capacity']
    for addiu, name in ((0x5467d8, b'img_playstate'), (0x546898, b'img_btclass'), (0x5468b8, b'img_wifi'), (0x5468d8, b'img_battery'),
                        (0x5468f8, b'pgbar_battery')):
        assert compared(addiu - 0xc, addiu)[1] == name, name
    assert compared(0x546f5c, 0x546f60)[1] == b'bar_charge' and compared(0x546d60, 0x546d68)[1] == b'bar_lowpower'
    # V2.3's system_bar.bin as the rewrite takes it (its names are the audit's) and as the build ships it: the payload's
    # names are in it (label_eq and label_idle are not: V2.3 has neither, and a null lookup is tolerated), the chevron is
    # a hidden BAR_BACK_W x STATUS_H image at the far left, the clock stays centred, the groups clear it, and what the
    # iPod doesn't draw is off-screen. A bar whose widgets differ is refused.
    bar_path = 'release/assets/default/raw/ui/system_bar.bin'
    bar_raw = read('stock.squashfs', bar_path)
    bar_new = m1plus_ipod.patch_asset('system_bar.bin', bar_raw)
    assert bar_new == read('rootfs.squashfs', bar_path) != bar_raw
    named = {n[2].get('name'): n for n in walk(decode(bar_new))}
    want = dict(re.findall(r'^#define STATUSW_(\w+) "([^"]+)"', (ROOT/'patch/m1plus_offsets.inc').read_text(), re.M))
    assert {n for k, n in want.items() if k not in ('IDLE', 'EQ')} <= set(named) and not {want['IDLE'], want['EQ']} & set(named)
    assert named['img_back'][1] == [0, 0, 32, 30] and named['img_back'][2]['visible'] == 'false' and named['img_back'][2]['image'] == 'bar_back'
    # The chevron has the left group to itself; the play state sits right of Bluetooth's canvas, whose ink is at its right edge.
    assert named['view_bar_left'][3] == [named['img_back']]
    assert named['view_bar_right'][3] == [named[n] for n in ('img_btclass', 'img_playstate', 'img_wifi', 'view_battery')]
    assert [n for n in m1plus_ipod.STATUS_SHOWN if n != 'img_back'] == [n[2]['name'] for n in named['view_bar_right'][3]]
    clock = named['bar_dclock'][1]
    assert clock[0] + clock[2] // 2 == 160
    # The widgets the iPod doesn't draw stay inside the bar, transparent: on V2.3 an invalidate off the screen's left
    # loses the frame's flush (boot.py's walk saw the page stay as it was after a tap, about 9 runs in 10).
    assert all(named[n][1][0] >= 0 and named[n][1][0] + named[n][1][2] <= 320 and named[n][2].get('opacity') == '0'
               for n in m1plus_ipod.STATUS_HIDDEN)
    left, right = named['view_bar_left'][1], named['view_bar_right'][1]
    assert left[0] == 0 and left[0] + left[2] <= clock[0] and clock[0] + clock[2] <= right[0] and right[0] + right[2] == 320
    broken = decode(bar_raw); broken[3][0][2]['name'] = 'view_left'
    try:
        m1plus_ipod.status_bar(broken)
    except ValueError as e:
        assert 'Unexpected status bar' in str(e)
    else:
        raise AssertionError('status_bar took a bar with other names')
    # The status images: V2.3's own (hashed), as the iPod's slim glyphs, at the Q2's sizes (Wi-Fi 14, Bluetooth 42, 12).
    from ipod import png_header
    for icon, digest in M1_AUDIT['status_icons'].items():
        path = 'release/assets/default/raw/images/xx/' + icon
        shipped = read('rootfs.squashfs', path)
        assert sha(read('stock.squashfs', path)) == digest and sha(shipped) == manifest['changed_assets'][path]['sha256']
        assert png_header(shipped) == (14 if icon.startswith('bar_wifi') else 42 if icon.startswith('bar_bt') else 12, 16, 8, 6), icon
    assert png_header(read('rootfs.squashfs', 'release/assets/default/raw/images/xx/bar_back.png')) == (32, 30, 8, 6)
    # The play state shows the tap's action: V2.3 picks bar_play while playing (status 2, its faces' only users; no UI file names them), which ships pause's glyph.
    xx = 'release/assets/default/raw/images/xx/'
    m1ipod.STATUS_ICONS = M1_AUDIT['status_icons']
    pause_glyph, play_glyph = (m1ipod.status_icon(n, read('stock.squashfs', xx + n)) for n in ('bar_pause.png', 'bar_play.png'))
    assert play_glyph != pause_glyph and read('rootfs.squashfs', xx + 'bar_play.png') == pause_glyph and read('rootfs.squashfs', xx + 'bar_pause.png') == play_glyph
    for addiu, name in ((0x475eac, b'bar_play'), (0x475f44, b'bar_pause'), (0x546954, b'bar_play'), (0x5469ec, b'bar_pause')):
        string = 0x748948 if name == b'bar_play' else 0x748954
        assert stock[fileoff(stock, string):][:len(name) + 1] == name + b'\0'
        assert struct.unpack_from('<h', stock, fileoff(stock, addiu))[0] == (string & 0xffff ^ 0x8000) - 0x8000  # its page's low half
    # ipod-ui 4.6, Now Playing's controls: V2.3's own (hashed), as the iPod's quiet glyphs, 28 px.
    assert set(M1_AUDIT['quiet_icons']) == {f'p_{n}.png' for n in ('fav', 'unfav', 'favdown', 'unfavdown', 'cycle', 'cycle1', 'order', 'random',
                                                                   'more', 'moredown', 'playqueue', 'playqueuedown')}
    for icon, digest in M1_AUDIT['quiet_icons'].items():
        path = 'release/assets/default/raw/images/xx/' + icon
        shipped = read('rootfs.squashfs', path)
        assert sha(read('stock.squashfs', path)) == digest and sha(shipped) == manifest['changed_assets'][path]['sha256']
        assert png_header(shipped) == (28, 28, 8, 6), icon
    # The unticked ring (V064m pass): V2.3's (hashed) without its black disc, as the Q2's, so Light Mode flips it.
    assert set(M1_AUDIT['clear_icons']) == {'unselect.png'}
    for icon, digest in M1_AUDIT['clear_icons'].items():
        path = 'release/assets/default/raw/images/xx/' + icon
        original, shipped = read('stock.squashfs', path), read('rootfs.squashfs', path)
        assert sha(original) == digest and shipped == m1plus_ipod.clear_icon(icon, original) and sha(shipped) == manifest['changed_assets'][path]['sha256']
        assert png_header(shipped) == png_header(original)[:2] + (8, 6), icon
        def rgba(d):  # each pixel's (r, g, b, a)
            return [tuple(map(int, l.split('(', 1)[1].split(')')[0].split(',')))
                    for l in m1ipod.imagemagick('png:-', '-depth', '8', 'txt:-', data=d).decode().splitlines()[1:]]
        before, after = rgba(original), rgba(shipped)
        assert all(p[:3] == (255, 255, 255) for p in after)  # white alone: the ring's coverage, no disc
        assert all(abs(b[3] * b[0] / 255 - a[3]) <= 1 for b, a in zip(before, after))
        side = png_header(original)[0]
        assert before[side * (side // 2) + side // 2][3] >= 120 and after[side * (side // 2) + side // 2][3] == 0  # the disc's middle
    # ... and its page: V2.3's tree with the top row, the art slide's text, the dots, the bar, the times and the transport
    # at the layout's places. view_buttons and view_dlna are V2.3's inside.
    np_stock, np_page = (decode(read(i, 'release/assets/default/raw/ui/playing_page.bin')) for i in ('stock.squashfs', 'rootfs.squashfs'))
    np = {n[2].get('name'): n for n in walk(np_page)}
    L = m1plus_ipod.M1
    assert [n[2]['name'] for n in np['view_local'][3]] == ['slide_view_view', 'label_ipod_pos', 'img_hr', 'btn_fav', 'btn_more', 'btn_return', 'slider_play',
                                                           'img_repeata', 'img_repeatb', 'label_playtime', 'label_ipod_remain', 'view_buttons']
    for name, box in {'app_gesture': [0, 0, 320, 450], 'view_local': [0, 0, 320, 450], 'view_dlna': [0, 0, 320, 450],
                      'slide_view_view': [0, L['NP_SLIDE_Y'], 320, L['NP_DOTS_Y'] - L['NP_SLIDE_Y'] + 10],
                      'btn_return': [0, 0, L['NP_BACK_W'], L['NP_TOP_H']], 'btn_more': [320 - L['NP_ICON_W'], 0, L['NP_ICON_W'], L['NP_TOP_H']],
                      'btn_fav': [320 - 2 * L['NP_ICON_W'], 0, L['NP_ICON_W'], L['NP_TOP_H']],
                      'img_playcover': [L['NP_ART_X'], L['NP_ART_Y'] - L['NP_SLIDE_Y'], L['NP_ART'], L['NP_ART']],
                      'scrlabel_title': [L['NP_TEXT_X'], L['NP_TITLE_Y'] - L['NP_SLIDE_Y'], L['NP_TEXT_W'], 28],
                      'scrlabel_artist': [L['NP_TEXT_X'], L['NP_ARTIST_Y'] - L['NP_SLIDE_Y'], L['NP_TEXT_W'], 22],
                      'label_ipod_album': [L['NP_TEXT_X'], L['NP_ALBUM_Y'] - L['NP_SLIDE_Y'], L['NP_TEXT_W'], 22],
                      'slider_play': [L['NP_BAR_X'], L['NP_BAR_CY'] - L['NP_BAR_TOUCH'] // 2, L['NP_BAR_W'], L['NP_BAR_TOUCH']],
                      'label_playtime': [L['NP_BAR_X'], L['NP_TIMES_Y'], 80, 16], 'label_ipod_remain': [320 - L['NP_BAR_X'] - 80, L['NP_TIMES_Y'], 80, 16],
                      'view_buttons': [0, L['NP_BUTTONS_Y'], 320, 66]}.items():
        assert np[name][1] == box, (name, np[name][1])
    assert np[name][1][1] + np[name][1][3] == m1ipod.BOTTOM and L['NP_TOP_H'] <= L['NP_SLIDE_Y'] and L['NP_TIMES_Y'] + 16 == L['NP_BUTTONS_Y']
    assert [n[2]['name'] for n in np['view'][3]] == ['img_playcover', 'scrlabel_title', 'scrlabel_artist', 'label_ipod_album']
    assert np['label_index'][2]['visible'] == np['label_playlen'][2]['visible'] == 'false'
    assert np['slider_play'][2]['style'] == 's_ipod_progress' and all(np['slider_play'][2][f'style:{st}:icon'] == '' for st in ('normal', 'pressed', 'over', 'disable', 'focused'))
    np_old = {n[2].get('name'): n for n in walk(np_stock)}
    assert np['view_buttons'][3] == np_old['view_buttons'][3] and np['view_dlna'][3] == np_old['view_dlna'][3]
    # Centred Now Playing's page: V2.3's, named playing_page, its layout and transport, the iPod's bar and lyrics across their column.
    centred_page = decode(read('rootfs.squashfs', 'release/assets/default/raw/ui/' + m1plus_ipod.PLAYING_STOCK))
    assert centred_page[2]['name'] == 'playing_page' and centred_page[3][0][1] == np_stock[3][0][1]
    centred = {n[2].get('name'): n for n in walk(centred_page)}
    assert centred['img_playcover'][1] == [(320 - 254) // 2] + np_old['img_playcover'][1][1:] == [33, 0, 254, 254]
    assert centred['img_playcover'][1][0] == np_old['img_playcover1'][1][0]  # the centre line, as the DLNA twin
    for name in ('slide_view_view', 'btn_return', 'scrlabel_title', 'label_playtime', 'view_buttons', 'btn_fav', 'btn_more'):
        assert centred[name][1] == np_old[name][1], name
    assert centred['slider_play'][1] == np_old['slider_play'][1] and centred['slider_play'][2]['style'] == 's_ipod_progress'
    assert centred['view_lrc'][2]['self_layout'] == 'default(x=0,y=0,w=100%,h=-20)' and centred['label_lyricmsg'][2]['self_layout'] == 'default(x=0,y=100,w=100%,h=28)'
    assert m1plus_ipod.playing_stock(read('stock.squashfs', 'release/assets/default/raw/ui/playing_page.bin')) == read('rootfs.squashfs', 'release/assets/default/raw/ui/' + m1plus_ipod.PLAYING_STOCK)
    # Centred 1.x's page: the same, the cover and lyrics left in V2.3's places.
    original = {n[2].get('name'): n for n in walk(decode(read('rootfs.squashfs', 'release/assets/default/raw/ui/' + m1plus_ipod.PLAYING_ORIGINAL)))}
    assert original['img_playcover'][1] == np_old['img_playcover'][1] and original['slider_play'][2]['style'] == 's_ipod_progress'
    assert all(original[n][1] == np_old[n][1] for n in ('scrlabel_title', 'scrlabel_artist', 'label_playtime', 'view_buttons'))  # title, artist, times
    assert original['view_lrc'][2].get('self_layout') == np_old['view_lrc'][2].get('self_layout') and original['playing_page'][2]['style:normal:bg_color'] == '#000000'
    assert m1plus_ipod.playing_stock(read('stock.squashfs', 'release/assets/default/raw/ui/playing_page.bin'), original=True) == read('rootfs.squashfs', 'release/assets/default/raw/ui/' + m1plus_ipod.PLAYING_ORIGINAL)
    # The source page uses the portrait Now Playing geometry.
    S = defines('m1plus_offsets.inc')
    assert [S[f'SPOT_{n}'] for n in 'ART_X ART_Y ART_PX TEXT_X TEXT_W TITLE_Y ARTIST_Y ALBUM_Y BAR_X BAR_W TIMES_Y TIME_X'.split()] == [
        L[f'NP_{n}'] for n in 'ART_X ART_Y ART TEXT_X TEXT_W TITLE_Y ARTIST_Y ALBUM_Y BAR_X BAR_W TIMES_Y BAR_X'.split()]
    assert S['SPOT_BAR_Y'] == L['NP_BAR_CY'] - S['SPOT_BAR_H'] // 2 and S['SPOT_BAR_H'] == L['NP_BAR_CLASSIC']
    # ipod-ui 4.6, the big cover: V2.3's page, full screen, the art a centred square with the shade and title on its foot; the
    # artist transparent, as its refresh (0x52b18c) shows it. V2.3 opens it only from Enlarged Art's countdown, whose word and reset
    # are BC_IDLE and BC_IDLE_FULL, and its image names are the ones the payload reads.
    big = decode(read('rootfs.squashfs', 'release/assets/default/raw/ui/bigcover_page.bin'))
    assert big[2]['fullscreen'] == 'true' and [n[2]['name'] for n in big[3]] == ['img_playcover', 'view_shade', 'scrlabel_title', 'scrlabel_artist']
    art_y = (m1ipod.UI_H - m1plus_ipod.BC_ART) // 2
    foot = art_y + m1plus_ipod.BC_ART - m1plus_ipod.BC_SHADE_H
    assert big[3][0][1] == [0, art_y, 320, 320] and big[3][1][1] == [0, foot, 320, m1plus_ipod.BC_SHADE_H] and foot <= big[3][2][1][1] < art_y + 320
    assert big[3][3][2]['opacity'] == '0' and m1plus_ipod.BC_ART == m1ipod.UI_W
    assert words(0x53ecf4, 1) == (0x24020014,) and words(0x53ecfc, 1) == (0xae221350,) and L['BC_IDLE'] == 0x981350 and L['BC_IDLE_FULL'] == 20
    # ... and the volume dialog: clear and full screen for vol_paint, the strip's children hidden; view_page2, V2.3's VOLUME page, as V2.3 has it.
    vol_old, vol = (decode(read(i, 'release/assets/default/raw/ui/dialog/volume_dialog.bin')) for i in ('stock.squashfs', 'rootfs.squashfs'))
    assert 'highlight' not in vol[2] and vol[1] == [0, 0, m1ipod.UI_W, m1ipod.UI_H] and vol[3][1] == vol_old[3][1]
    assert all(vol[2][f'style:{st}:bg_color'] == vol[3][0][2][f'style:{st}:bg_color'] == '#00000000' for st in ('normal', 'disable', 'focused'))
    assert vol[3][0][2]['self_layout'] == 'default(x=0,y=0,w=100%,h=100%)'
    assert [(n[2].get('visible'), n[2].get('opacity')) for n in vol[3][0][3]] == [(None, '0'), ('false', None), ('false', None)]
    for a, w, why in playing['volume_init']:
        assert struct.unpack_from('<I', demo, fileoff(demo, int(a, 16)))[0] == int(w, 16), why
    try:
        m1plus_ipod.playing_page(['window', [0, 0, 0, 0], {'name': 'playing_page'}, []])
    except ValueError as e:
        assert 'Unexpected Now Playing' in str(e)
    else:
        raise AssertionError('playing_page took a page with other names')
    # ipod-ui 4.3, the settings pages. V2.3's list_view layouter (children_layouter_list_view_create) uses the vtable at
    # 0x908e30: its type name, then the layout slot ipod_list_layout takes (LIST_VIEW_LAYOUT_SLOT) holding
    # LIST_VIEW_LAYOUT.
    assert stock_syms['children_layouter_list_view_create'] == 0x60f99c and words(0x908e38, 1) == (0x60edb0,)
    vtable_name = words(0x908e30, 1)[0]
    assert stock[fileoff(stock, vtable_name):fileoff(stock, vtable_name) + 10] == b'list_view\0'
    # V2.3's settings rows have no inner button: a list_item_style list_item holds its children directly, centred on a
    # 60 px body in a 64 px row: a 40 px icon at 12,10, the label at 60,20 (at 12 without an icon), and trailing
    # images that end at x 308 (a 57x28 switch at 251,16, right_arrow 13 px at 295, a 26 px tick at 282,17). Each
    # pinned word is an `li` of one argument (a1 x, a2 y, a3 w) at System Setting's, Playback Setting's, Display's,
    # Bluetooth's, Time zone's and Language's builders.
    def li(reg, value): return 0x24000000 | reg << 16 | value
    shape = {0x4ae62c: li(5, 12), 0x4ae624: li(6, 10), 0x4ae620: li(7, 40),  # sysset icon
             0x4ae670: li(5, 60), 0x4ae660: li(6, 20),  # sysset label
             0x4ae73c: li(5, 251), 0x4ae734: li(6, 16), 0x4ae730: li(7, 57),  # sysset switch
             0x4a10e0: li(5, 12), 0x4a10d8: li(6, 10), 0x4a10d4: li(7, 40),  # playset icon
             0x4a11d8: li(5, 251), 0x4a11d0: li(6, 16), 0x4a11cc: li(7, 57),  # playset switch
             0x4a67e8: li(5, 12), 0x4a67e0: li(6, 20),  # display's label, no icon
             0x4a3b44: li(5, 295), 0x4a3b38: li(7, 13),  # bluetooth quality's right_arrow
             0x4a2d70: li(5, 282), 0x4a2d68: li(6, 17), 0x4a2d64: li(7, 26),  # time zone's tick
             0x4a8a00: li(5, 282), 0x4a89f8: li(6, 17), 0x4a89f4: li(7, 26)}  # language's tick
    assert all(words(a, 1) == (w,) for a, w in shape.items()), [hex(a) for a, w in shape.items() if words(a, 1) != (w,)]
    # The extra time zones (CALL_SITES TIMEZONES). select_timezone and timezone_listitem_layout are hooked (M1PLUS_HOOKS);
    # time_zone has four readers, all in the file: the layout's tick, the click, select_timezone and config_init.
    assert {i for i in range(0, len(stock) - 3, 4) if struct.unpack_from('<I', stock, i)[0] & 0xffe0ffff == 0x8f80aeac} == {
        fileoff(stock, a) for a in (0x4a2dd4, 0x4a30f8, 0x4d7458, 0x4e6a70)} and got(0x4a2dd4) == stock_syms['time_zone']
    # The layout copies the 27 labels at 0x980ea0 (NULL-ended) to its stack (memcpy of 108 bytes) and reads entry
    # i - 2 ($s4) for row i, which is named i and ticked for zone i - 2: the page builder's rows 0 and 1 are Automatic
    # and the caption (TZ_ROW), and it bals the layout from row 2 (0x4a3008). The click names zone name - 2.
    table = got(0x4a2c70) + struct.unpack_from('<h', stock, fileoff(stock, 0x4a2c78))[0]
    assert table == 0x980ea0 and words(table, 28)[27] == 0 and 0 not in words(table, 27)
    assert stock[fileoff(stock, words(table, 1)[0]):].startswith(b'timezone_gmt-12\0')
    assert words(0x4a2c3c, 1) == (0x2406006c,) and words(0x4a2c6c, 1) == (0x2674fffe,) and words(0x4a2ca0, 1) == (0x02221021,)
    assert words(0x4a2dd4, 3) == (0x8f82aeac, 0x8c420000, 0x16820026)  # the tick: time_zone == i - 2
    assert words(0x4a2da4, 1) == (0x02803825,) and words(0x4a2e14, 1) == (0x02603825,)  # image_choice{i - 2}, name i
    assert words(0x4a3008, 2) == (branch(0x04110000, 0x4a3008, 0x4a2c28), 0x00408025) and words(0x4a2ff8, 1) == (0x02402825,)
    assert words(0x4a2f70, 2) == (0x24020001, 0x1642001a) and m1plus_inc('TZ_ROW') == 2
    assert words(0x4a30fc, 1) == (0x2450fffe,) and words(0x4e6a60, 1) == (0x24040016,)  # zone = name - 2; default 22
    assert words(0x4e6a78, 1) == (branch(0x04110000, 0x4e6a78, M1PLUS_HOOKS['select_timezone'][0]),)
    # Scan Folders (scan_folders.c; M1PLUS_HOOKS). The row click (0x4ace28) takes the event's target's table_row_of, its
    # ROW_INDEX below get_specfoldersize, and ticks it (set_selectindex) when the event's x is left of TICK_COLUMN, else
    # opens it (specfolder_enter); its tick and its enter read all_selectflag into set_allchoice_btn once they return.
    assert M1PLUS_PRIVATE_FUNCTIONS['specfolder_click'] == M1PLUS_HOOKS['specfolder_click'][0] == 0x4ace28
    assert pic_gp(stock, 0x4ace28) == M1PLUS_GP and got(0x4ace38) == stock_syms['table_row_of']
    assert words(0x4ace64, 1) == (0x8ca40010,) and words(0x4ace88, 1) == (0x8e130078,) and m1plus_inc('ROW_INDEX') == 0x78
    assert got(0x4acebc) == stock_syms['get_specfoldersize'] and m1plus_inc('EVENT_X') == 0x18
    assert words(0x4aced4, 2) == (0x8e820018, 0x28420000 | m1plus_inc('TICK_COLUMN')) and m1plus_inc('TICK_COLUMN') == 91
    assert m1plus_inc('EVENT_TARGET') == 0x10
    assert got(0x4acee4) == stock_syms['set_selectindex'] and got(0x4acf1c) == stock_syms['get_indexrecord']
    assert got(0x4acfb8) == stock_syms['specfolder_enter'] == M1PLUS_HOOKS['specfolder_enter'][0]
    for at in (0x4ad03c, 0x4acd8c):  # after the enter, and after Return's specfolder_back
        assert got(at) == stock_syms['all_selectflag'] and got(at + 4) == stock_syms['set_allchoice_btn']
        assert words(at + 12, 1) == (0x8c450000,)
    assert got(0x4acd40) == stock_syms['specfolder_back'] == M1PLUS_HOOKS['specfolder_back'][0]
    # The page's init lists the card with specfolder_enter(-1); the enter and the back start the batch record again
    # (select_recordinit) and return 1.
    assert got(0x4ad8a0) == stock_syms['specfolder_enter'] and words(0x4ad8a8, 1) == (0x2404ffff,)
    for call in (0x4dcdbc, 0x4dd05c):
        assert words(call, 1) == (branch(0x04110000, call, stock_syms['select_recordinit']),)
        assert words(call + 12, 1) == (0x24020001,)
    # Scan (on_startscan_onclick): "Folder not specified" while select_recordempty, else stop_player, a char* deque of
    # every ticked row's get_specfolderurl, navigator_back, then dialog/SCAN_DIALOG with {deque, 0, 1, 0}, deque_destroy
    # and clear_specfoldervariate: ringnav_specfolder_scan's order, over every kept tick.
    assert M1PLUS_HOOKS['on_startscan_onclick'][0] == stock_syms['on_startscan_onclick'] == 0x4ad458
    assert got(0x4ad468) == stock_syms['select_recordempty'] and got(0x4ad508) == stock_syms['stop_player']
    assert got(0x4ad520) == stock_syms['_create_deque'] and got(0x4ad5bc) == stock_syms['get_indexrecord']
    assert got(0x4ad5f4) == stock_syms['get_specfolderurl'] and got(0x4ad55c) == stock_syms['navigator_back']
    assert words(0x4ad568, 1) == (0x24020001,) and words(0x4ad574, 4) == (0xafb00420, 0xafa00424, 0xafa20428, 0xafa0042c)
    dialog = got(0x4ad584) + struct.unpack_from('<h', stock, fileoff(stock, 0x4ad590))[0]
    assert stock[fileoff(stock, dialog):].startswith(b'dialog/scanmusic_dialog\0') and got(0x4ad588) == stock_syms['navigator_to_with_context']
    assert got(0x4ad598) == stock_syms['deque_destroy'] and got(0x4ad5a8) == stock_syms['clear_specfoldervariate']
    assert 'on_cancelchoice_onclick' not in stock_syms  # V2.3's page has no Cancel (M1PLUS_PORTS)
    # Its row icons (settings_icons): every 40 px pset_, sset_, system_ and playset_ image, hashed; already SET_ICON
    # square RGBA, so the build ships them as they are, and the image hook leaves their category colours alone.
    import fnmatch
    images = [p for p in re.findall(r'squashfs-root/release/assets/default/raw/images/xx/(\S+\.png)',
                                    subprocess.run(['unsquashfs', '-l', str(directory/'stock.squashfs')], capture_output=True, text=True).stdout)
              if any(fnmatch.fnmatch(p, f'{k}_*') for k in ('pset', 'sset', 'system', 'playset'))]
    square = {p for p in images if png_header(read('stock.squashfs', 'release/assets/default/raw/images/xx/' + p))[:2] == (40, 40)}
    assert set(M1_AUDIT['settings_icons']) == square and len(square) == 43
    for icon, digest in M1_AUDIT['settings_icons'].items():
        path = 'release/assets/default/raw/images/xx/' + icon
        assert sha(read('stock.squashfs', path)) == digest and png_header(read('stock.squashfs', path)) == (40, 40, 8, 6), icon
    # The settings pages as built: each navigationbar_view hidden and disabled, its return button still enabled (back_of
    # and previous_back click it); each list SET_TOP from the bar, its rows SET_ROW, as many complete ones as fit (the
    # Power page's standby list reaches its slide's foot, 434, over its slide indicator, so a drag there scrolls it).
    # The Lock Screen page keeps its toolbar.
    m1 = m1plus_ipod.M1
    assert set(m1plus_ipod.M1_SETTINGS) <= set(M1_AUDIT['m1_only'])
    for page in (*M1_AUDIT['navbar_only'], *m1plus_ipod.M1_SETTINGS):
        built = decode(read('rootfs.squashfs', 'release/assets/default/raw/ui/' + page))
        navs = [n for n in walk(built) if n[2].get('name', '').startswith('navigationbar_view')]
        lists = [n for n in walk(built) if n[0] == 'list_view']
        if page in m1plus_ipod.SETTINGS_TOOLBAR_SWITCHES:
            assert page not in m1plus_ipod.REWRITES and all(n[2].get('visible') != 'false' for n in navs), page
            continue
        assert navs and all(n[2]['visible'] == n[2]['enable'] == 'false' for n in navs), page
        backs = [b for n in navs for b in n[3] if b[2].get('style') == 'navbar_btnreturn_style']
        assert len(backs) == len(navs) and all(b[2].get('enable') == 'true' for b in backs), page
        for n in lists:
            h = 434 - m1['SET_TOP'] if n[2]['name'] == 'standby_listview' else m1['SET_ROWS'] * m1['SET_ROW']
            assert n[1][1] == m1['SET_TOP'] and n[1][3] == h and n[2]['default_item_height'] == str(m1['SET_ROW']), page
            assert [c[1][3] for c in n[3]] == [n[1][3]] * 2, page  # its scroll view and bar, as tall
    assert sum(1 for p in M1_AUDIT['navbar_only'] if p in m1plus_ipod.REWRITES) == 32 and all(p in m1plus_ipod.REWRITES for p in m1plus_ipod.M1_SETTINGS)
    # 4.4: the library pages as built: the title bar hidden and disabled (Playlists keeps its own, as the Q2's does), the
    # list from the top to BOTTOM (Playlists' under its bar), its children as tall (or following it, h=100%), rows
    # LIB_PITCH (an album's 154 px header default aside) and the table clients the screen's width.
    for page in m1plus_ipod.LIBRARY_PAGES:
        built = decode(read('rootfs.squashfs', 'release/assets/default/raw/ui/' + page))
        nav, = [n for n in built[3] if n[2].get('name') == 'navigationbar_view']
        lst, = [n for n in built[3] if n[0] in ('list_view', 'table_view')]
        top = 50 if page == 'playlist_page.bin' else 0
        assert (nav[2].get('visible') == nav[2].get('enable') == 'false') == (page != 'playlist_page.bin'), page
        assert lst[1][1] == top and lst[1][3] == m1ipod.BOTTOM - top, page
        assert lst[2].get('self_layout') in (None, f'default(x=0,y={top},w=100%,h={m1ipod.BOTTOM - top})'), page  # Folders' places itself
        assert all(c[1][3] == lst[1][3] or 'h=100%' in c[2].get('self_layout', '') for c in lst[3]), page
        assert {n[2][k] for n in walk(built) for k in ('row_height', 'default_item_height') if k in n[2]} <= {str(m1ipod.PITCH), '154'}, page
        assert all(n[1][2] == m1ipod.UI_W for n in walk(built) if n[0] == 'table_client'), page
        assert all(n[1][3] == m1ipod.PITCH and n[2].get('self_layout') == f'default(w=100%,h={m1ipod.PITCH})'
                   for n in walk(built) if n[0] == 'table_row'), page
    network = decode(read('rootfs.squashfs', 'release/assets/default/raw/ui/systemset/netservice_page.bin'))
    services, = [n for n in walk(network) if n[0] == 'scroll_view' and n[2].get('name') == 'netservice_scrollview']
    assert [n[2]['name'] for n in services[3] if n[0] == 'list_item'] == ['listitem0', 'listitem1', 'listitem2']
    # System Setting in the iPod order (m1plus_nav_sysset.c sysset_ipod_order). V2.3's builder makes a row per
    # syssetMenu entry (0..14, or 15 with sset_prove), names it by its index and draws get_systemset_showinfo's icon:
    # one of two tables, memcpy'd by a GPIO, which differ only in Double Tap's. The rows' click
    # (on_syssetback_onclick) reads the name back with atoi and indexes syssetMenu, so a restacked row keeps its click.
    def cstr(a): return stock[fileoff(stock, a):stock.index(b'\0', fileoff(stock, a))].decode()
    def half(addiu): return struct.unpack_from('<h', stock, fileoff(stock, addiu))[0]
    def gstr(lw, addiu): return cstr(got(lw) + half(addiu))  # GOT page plus low half
    tables = [[cstr(p) for p in words(t, 16)] for t in (0x981018, 0x981058)]
    assert words(stock_syms['syssetMenu'], 16) == tuple(range(16))
    assert tables[0] == ['system_language', 'sset_wifiset', 'sset_netservice', 'sset_display', 'sset_powermanager', 'system_time',
                         'sset_carmode', 'sset_tswake', 'sset_keylock', 'system_scrotate', 'sset_theme', 'system_update',
                         'system_formatcard', 'system_reset', 'sset_about', 'sset_prove']
    assert tables[1] == tables[0][:7] + ['sset_doublewake'] + tables[0][8:]
    showinfo = stock_syms['get_systemset_showinfo']
    assert [words(showinfo + o, 1)[0] & 0xffff for o in (0x70, 0xb4)] == [t & 0xffff for t in (0x981018, 0x981058)]
    assert got(showinfo + 0x80) == 0x747820  # strcpy(buf, table[id])
    click = stock_syms['on_syssetback_onclick'] + 0x260  # the row click (0x4ae210), bound at 0x4ae840
    assert click == 0x4ae210 and words(0x4ae848, 1)[0] & 0xffff == click & 0xffff and got(0x4ae83c) == 0x4b0000
    assert got(0x4ae220) == 0x747860 and words(0x4ae240, 1) == (0x8c840010,) and got(0x4ae250) == stock_syms['syssetMenu']  # atoi(name)
    sysset_c = (ROOT/'patch/m1plus_nav_sysset.c').read_text()
    # Restacked by upstream's sysset_order (m1plus_nav_sysset.c): each id's V2.3 row, then V2.3's extras by the id
    # they follow; every V2.3 row but sset_prove has a role, once.
    roles = re.findall(r'"(\w+)"', sysset_c[sysset_c.index('sysset_ids[]'):sysset_c.index('#define SYSSET_EXTRAS')])
    assert set(roles) == set(tables[0] + tables[1]) - {'sset_prove'} and len(roles) == 16, roles
    assert 'unported_sysset_order' not in sysset_c and 'sysset_order[k]' in sysset_c
    # Power (m1plus_nav_power.c, U26b): In-Vehicle Mode is pod_click's POD_CARMODE over V2.3's own row's state. That row's
    # case in the click (syssetMenu id 6, sset_carmode: the jump table at 0x74ce60) flips car_mode, saves it as SYSSET
    # CARMODE and zeroes carmode_startflag, as pod_click does g_carmode and g_carmode_state (tools/m1plus.py aliases).
    from m1plus import M1PLUS_GLOBAL_ALIASES
    assert M1PLUS_GLOBAL_ALIASES['g_carmode'] == 'car_mode' and M1PLUS_GLOBAL_ALIASES['g_carmode_state'] == 'carmode_startflag'
    assert words(0x4ae268, 2) == (0x8f828020, 0x2442ce60) and (words(0x74ce60 + 6 * 4, 1)[0] + M1PLUS_GP) & 0xffffffff == 0x4ae2ac
    assert got(0x4ae2ac) == stock_syms['car_mode'] and words(0x4ae2c0, 1) == (0x92440000,) and words(0x4ae2d0, 2)[0] == 0x38840001
    assert words(0x4ae2d8, 1) == (0xa2440000,) and got(0x4ae2bc) == stock_syms['write_int_config']  # lbu a0; xori; sb a0
    assert gstr(0x4ae2b8, 0x4ae2c8) == 'SYSSET' and gstr(0x4ae2b4, 0x4ae2c4) == 'CARMODE'
    assert got(0x4ae354) == stock_syms['carmode_startflag'] and words(0x4ae358, 1) == (0xac400000,)  # sw zero, 0(v0)
    # Controls (m1plus_nav_display.c, U26c): Buttons Lock opens what V2.3's row does (id 8: navigator_to through the
    # shared call at 0x4ae28c), and Double Tap to Turn On is a payload switch over V2.3's own row's state. That row's case
    # (id 7, get_systemset_showinfo's sset_tswake or sset_doublewake) flips doublewake_flag and saves it as SYSSET
    # DOUBLEWAKE, then only draws its switch and returns; into_standby hands the flag to the panel
    # (config_doublewake_switch). The builder draws the row's icon and label from the name get_systemset_showinfo copies
    # (move a1, s1 into each), which the payload's row takes for both.
    from m1plus import M1PLUS_FUNCTIONS
    display_c = (ROOT/'patch/m1plus_nav_display.c').read_text()
    assert re.search(r'#define SYSSET_DOUBLE_TAP (\d+)', display_c).group(1) == '7' and tables[0][7] == 'sset_tswake'
    assert M1PLUS_GLOBAL_ALIASES['g_doublewake_flag'] == 'doublewake_flag' and 'get_systemset_showinfo' in M1PLUS_FUNCTIONS
    platform = (directory/'peq_platform.h').read_text()  # the payload's names for them, as built
    assert f"#define g_doublewake_flag (*(volatile unsigned char *)0x{stock_syms['doublewake_flag']:x}u)" in platform
    assert f"#define get_systemset_showinfo ((int (*)(int, char *))0x{stock_syms['get_systemset_showinfo']:x}u)" in platform
    assert (words(0x74ce60 + 8 * 4, 1)[0] + M1PLUS_GP) & 0xffffffff == 0x4ae448 and words(0x4ae44c, 1) == (0x1000ff8f,)
    assert gstr(0x4ae448, 0x4ae450) == 'systemset/keylock_page' and got(0x4ae28c) == stock_syms['navigator_to']
    assert (words(0x74ce60 + 7 * 4, 1)[0] + M1PLUS_GP) & 0xffffffff == 0x4ae390 and got(0x4ae390) == stock_syms['doublewake_flag']
    assert words(0x4ae3a4, 1) == (0x92440000,) and words(0x4ae3b4, 1)[0] == 0x38840001 and words(0x4ae3bc, 1) == (0xa2440000,)
    assert got(0x4ae3a0) == stock_syms['write_int_config'] and gstr(0x4ae39c, 0x4ae3ac) == 'SYSSET'
    assert gstr(0x4ae398, 0x4ae3a8) == 'DOUBLEWAKE' and words(0x4ae434, 1) == (0x1000ffca,)  # b to the return
    assert got(0x4d7158) == stock_syms['doublewake_flag'] and got(0x4e7b64) == stock_syms['config_doublewake_switch']
    assert words(showinfo + 0x14, 1) == (0x2c820010,)  # sltiu v0, a0, 16: -1 past the menu
    assert got(0x4ae60c) == showinfo and got(0x4ae644) == stock_syms['image_base_set_image']
    assert got(0x4ae694) == stock_syms['widget_set_tr_text']
    assert words(0x4ae604, 1) == words(0x4ae63c, 1) == words(0x4ae688, 1) == (0x02202825,)  # move a1, s1
    # Playback and its Library & Folders (m1plus_nav_audioset.c, U26a). V2.3's list builder (0x4a0fd8) makes a row per
    # playsetMenu entry (ids 0-10 and 12-16), names it by its index ("%d" of its count) and draws
    # get_playsetset_showinfo's icon for its id; the rows' click (0x4a0a48, bound at 0x4a12dc) reads the name back with
    # atoi and indexes playsetMenu, so the rows the payload keeps keep their clicks. Folder Album Cover (15) and Folder
    # skip (16) are found by their icons, the last two rows (test/m1plus/patch.py PSET_ICONS).
    assert words(stock_syms['playsetMenu'], 16) == (*range(11), *range(12, 17))
    pshow = stock_syms['get_playsetset_showinfo']
    assert pshow == 0x4daad8 and got(pshow + 0x44) + half(pshow + 0x4c) == 0x9810d0
    pset = [cstr(p) for p in words(0x9810d0, 17)]
    assert [pset[i] for i in words(stock_syms['playsetMenu'], 16)] == [
        'pset_gain', 'pset_filter', 'pset_eq', 'pset_playmode', 'pset_maxvol', 'pset_bootvol', 'pset_dsdoutput', 'pset_usbaudiovol',
        'pset_memplay', 'pset_gapless', 'pset_replaygain', 'pset_digital', 'pset_balance', 'pset_covermode', 'playset_foldercover',
        'pset_jumpfolder']
    assert gstr(0x4a1290, 0x4a129c) == '%d' and words(0x4a1284, 1) == (0x02203825,)  # sprintf(name, "%d", count): move a3, s1
    assert got(0x4a12dc) + half(0x4a12e8) == 0x4a0a48 and words(0x4a12cc, 1) == (0x2405010c,)
    assert got(0x4a0a58) == got(0x4ae220) and words(0x4a0a78, 1) == (0x8c840010,) and got(0x4a0a88) == stock_syms['playsetMenu']  # atoi(name)
    m1_audioset = (ROOT/'patch/m1plus_nav_audioset.c').read_text()
    assert re.search(r'^#define[ \t]+ICON_FOLDERCOVER[ \t]+"playset_foldercover"',
                     m1_audioset.replace('\\\n', ''), re.M)
    # Each row's label is hscroll_label_create(row, 60, 20, w, 21), w 190 for the ids in the mask 0x15a01 (0, 9, 11, 12,
    # 14 and 16) and 220 for the rest; ids 0, 9, 11, 12, 14, 15 and 16 get a 57x28 switch at 251,16, so Folder Album
    # Cover's (15) label runs under its switch. m1plus_nav_rows.c stock_toggle_label narrows a switch row's label.
    assert got(0x4a1128) == stock_syms['hscroll_label_create'] and words(0x4a1104, 1) == (0x3c030001,)
    assert words(0x4a110c, 2) == (0x240200dc, 0x24635a01) and words(0x4a1118, 1) == (0x24060014,)
    assert words(0x4a1124, 1) == (0x240400be,) and words(0x4a1134, 1) == (0x2405003c,) and words(0x4a1140, 1) == (0x24040015,)
    assert words(0x4a1574, 1) == (0x2403000f,) and words(0x4a15f8, 3) == (0x14430021, 0x2402003c, 0x2402001c)
    assert words(0x4a1604, 2) == (0x24070039, 0x24060010) and words(0x4a1610, 1) == (0x240500fb,)
    assert 'stock_toggle_label(widget_get_child(view, i))' in m1_audioset
    assert '#define ICON_FOLDERJUMP "pset_jumpfolder"' in (ROOT/'patch/m1plus_offsets.inc').read_text()
    # ipod-ui 4.4, the Library. V2.3's library rows: each builder's own constructor makes a row 60 high (Folders' 64), and
    # All Songs' and the class lists' an inner button 56 high (Folders' 60) that holds the row's children. Each row's
    # children are laid out by its own default(r=1,c=0,...) layouter (one row, every child its height), set by a jalr
    # widget_set_children_layout with the params a GOT page plus an addiu: All Songs (music_create_tablerow), the class
    # lists (localclass_create_tablerow), Folders (folder_create_tablerow), Albums (album_listitem_layout, x=0, the cover
    # flush left), an album's tracks (albumdeinfo_listitem_layout) and Playlists (playlist_listitem_layout). All Songs'
    # title and its artist line, and Albums' two lines, sit in a text view at fixed y: 10 and 30, and 10 and 32.
    def li(reg, value): return 0x24000000 | reg << 16 | value
    library = {'music_create_tablerow': {0x52a178: li(2, 60), 0x52a1a8: li(17, 56), 0x52a33c: li(6, 10), 0x52a3c0: li(6, 30)},
               'localclass_create_tablerow': {0x5384bc: li(2, 60), 0x5384e8: li(17, 56)},
               'folder_create_tablerow': {0x534e0c: li(2, 64), 0x534e38: li(17, 60)},
               'album_listitem_layout': {0x5261a0: li(2, 60)},  # list_item_create's h, for album_listitem_layout's row
               'airplay_page_init': {0x5244c8: li(6, 10), 0x524570: li(6, 32)},  # Albums' text view (0x52444c)
               'albumdeinfo_listitem_layout': {0x52822c: li(2, 60)}}
    for fn, sites in library.items():
        start = stock_syms[fn]
        for a, w in sites.items():
            assert start < a < start + 0x1000 and words(a, 1) == (w,), (fn, hex(a))
    layouts = {0x52a22c: 'default(r=1,c=0,x=12,s=8)', 0x53856c: 'default(r=1,c=0,x=12,s=8)', 0x534ebc: 'default(r=1,c=0,x=12,s=8)',
               0x526044: 'default(r=1,c=0,x=0,s=8)', 0x5280cc: 'default(r=1,c=0,x=12,s=8)', 0x5402ec: 'default(r=1,c=0,x=12,s=8)'}
    for call, params in layouts.items():
        assert words(call, 1) == (0x0320f809,) and got(call - 4) == stock_syms['widget_set_children_layout'] and \
            compared(call - 8, call + 4)[1] == params.encode(), hex(call)
    # V2.3's default children layouter: a 0x1c-byte children_layouter_default_t whose children_layouter_t holds a 12-byte
    # str_t, so the vtable (0x908fb4, "default", its layout at [2]) is at 0xc, rows and cols at 0x10 and 0x12, and the x,
    # y and spacing bytes at 0x14, 0x15 and 0x16 (set_param's switch on the key's letter, its jump table at 0x761150).
    create = stock_syms['children_layouter_default_create']
    assert words(create + 0x1c, 1) == (0x2405001c,) and words(create + 0x6c, 2) == (0x24420000 | m1plus_inc('DEFAULT_LAYOUT_VTABLE') & 0xffff, 0xae02000c)  # calloc 0x1c; vt @0xc
    assert m1plus_inc('DEFAULT_LAYOUT_VTABLE') == 0x908fb4 and cstr(words(0x908fb4, 1)[0]) == 'default' and words(0x908fb4 + 8, 1) == (0x63e644,)
    assert m1plus_inc('CHILDREN_LAYOUT_VTABLE') == 0xc and m1plus_inc('DEFAULT_LAYOUT_X_MARGIN') == 0x14 and m1plus_inc('DEFAULT_LAYOUT_SPACING') == 0x16
    params = {chr(97 + i): (w + M1PLUS_GP) & 0xffffffff for i, w in enumerate(struct.unpack_from('<25i', stock, fileoff(stock, 0x761150)))}
    assert words(params['x'], 2) == (0x1000fff0, 0xa2020014) and words(params['y'], 2) == (0x1000ffec, 0xa2020015)
    assert words(params['s'], 2) == (0x1000ffea, 0xa2020016)  # b out; sb v0, 0x14/0x15/0x16(s0)
    # The rows' rebinds: Folders' (0x534b6c) and an album's tracks' (0x529520) resize the row's label each time (200 or
    # 220, and 200 or 250, by multi-select), as the Q2's folder rebind does (0x522410).
    for call in (0x534b6c, 0x529520):
        assert words(call, 1) == (0x0320f809,) and got(call - 8) == stock_syms['widget_resize'], hex(call)
    # Search: the library title bar's Search button (search_style, at 183) opens V2.3's search_page; its click
    # (0x524eb4) is navigator_to("search_page"), which pull to search calls (stock_search).
    assert M1PLUS_PRIVATE_FUNCTIONS['stock_search'] == 0x524eb4 and got(0x524ec8) == stock_syms['navigator_to'] and compared(0x524ec4, 0x524ed8)[1] == b'search_page'
    assert compared(0x524c2c, 0x524c38)[1] == b'search_style' and got(0x524c50) == stock_syms['widget_on'] and \
        words(0x524c3c, 1) == (0x2405010c,) and got(0x524c4c) + half(0x524c58) == M1PLUS_PRIVATE_FUNCTIONS['stock_search']
    # System Update (netupdate.c ringnav_fwupdate, Network Update): systemset_fwupdate_page_init is widget_foreach of its
    # visit (0x4a7680) with the window, and the visit binds listitem_sd's click to fwupdate_tf and listitem_online's to
    # Shanling's server (FWUPDATE_ONLINE), each by name, with widget_on (EVT_CLICK) and the window its ctx.
    init, tf, online = stock_syms['systemset_fwupdate_page_init'], M1PLUS_PRIVATE_FUNCTIONS['fwupdate_tf'], m1plus_inc('FWUPDATE_ONLINE')
    assert got(init + 0x20) == stock_syms['widget_foreach'] and got(init + 0x18) + half(init + 0x30) == 0x4a7680
    assert words(0x4a768c, 1) == (0x00803825,) and words(0x4a76f4, 1) == (0x2405010c,) and got(0x4a76f0) == stock_syms['widget_on']
    assert compared(0x4a7748, 0x4a7754)[1] == b'listitem_sd' and got(0x4a7770) + half(0x4a7778) == tf
    assert compared(0x4a777c, 0x4a7788)[1] == b'listitem_online' and got(0x4a77a4) + half(0x4a77ac) == online
    assert pic_gp(stock, tf) == pic_gp(stock, online) == M1PLUS_GP
    # fwupdate_tf asks first (msg_confirmupdate's modal confirm, OK 10), then check_updatefw_exist (the battery, unless
    # on USB, the card and update.bin), then opens cardupdate_dialog, whose thread runs update_firmware (CARD_MOUNT_M1PLUS).
    assert compared(0x4a7c0c, 0x4a7c18)[1] == b'msg_confirmupdate' and got(0x4a7c28) == stock_syms['navigator_to_with_context'] and words(0x4a7c34, 1) == (0x2403000a,)
    assert got(0x4a7c48) == stock_syms['check_updatefw_exist'] and compared(0x4a7c40, 0x4a7c4c)[1] == b'/mnt/mmc/update.bin'
    assert got(0x4a7c64) == stock_syms['navigator_to'] and compared(0x4a7c60, 0x4a7c6c)[1] == b'dialog/cardupdate_dialog'
    check = stock_syms['check_updatefw_exist']
    assert got(check + 0x10) == stock_syms['usbdet_value'] and got(check + 0x14) == stock_syms['power_capacity']
    # Shanling's server: its own check, then "Confirmed%s?" (msg_update's "%s%s?") and the download page.
    assert compared(0x4a7abc, 0x4a7ac8)[1] == b'msg_update' and compared(0x4a7b00, 0x4a7b0c)[1] == b'%s%s?' and \
        compared(0x4a7bb0, 0x4a7bbc)[1] == b'systemset/fwdownload_page'
    # Hold: AWTK's key-down arms a 1000 ms timer (0x6a8aa0) for every key; it sends EVT_KEY_LONG (0x110) for a key held
    # 1000 ms or more. on_wm_keylong_fun (ringnav_keylong) acts on the power key's (0xd2) alone, so Previous's
    # (KEY_BACK_BTN, or KEY_FWD_BTN rotated) does nothing in stock.
    assert words(0x6a8978, 1) == (0x240603e8,) and got(0x6a8980) == stock_syms['timer_add'] and words(0x6a8b64, 1) == (0x2c4203e8,)
    assert words(0x6a8b7c, 1) == (0x24050110,) and m1plus_inc('EVT_KEY_LONG') == 0x110
    keylong = stock_syms['on_wm_keylong_fun']
    assert [w & 0xffff for w in words(keylong, 0x10c // 4) if w >> 16 == 0x2403] == [2, 0xd2, 1, 10]  # standby and car mode 2, the key 0xd2
    assert words(0x536bbc, 1) == (0x24050113,) and got(0x536bc0) == stock_syms['widget_on'] and got(0x536bc4) == stock_syms['on_wm_keyup_fun']
    bound = {w & 0xffff for w in words(stock_syms['home_page_init'], 984 // 4) if w >> 16 == 0x2405}  # li $a1, event
    assert {0x10f, 0x111, 0x113} & bound == {0x113}, 'home_page_init binds a key-down handler'
    assert words(0x4cde94, 2) == (0x2443ff24, 0x2c630002) and compared(0x4cded4, 0x4cdee4)[1] == b'dialog/volume_dialog'
    assert b'buzzer' not in stock and b'cmd_mcu' not in stock
    # Coverflow's worker (coverflow.c build_art) holds parse_cover_mutex alone on M1: V2.3 has no
    # player cover lock. Its toolsGetAlbumCover calls (lw $t9 from its GOT slot) are the three in
    # parse_albumcovertask_thd and the one in parseplaycover_thd, which locks parse_cover_mutex first.
    text = next(p for _, p in segments(stock) if p[0] == 1 and p[6] & 1)  # the executable LOAD segment
    calls = [text[2] + i for i in range(0, text[4], 4) if struct.unpack_from('<I', stock, text[1] + i)[0] == 0x8f99b8a0]
    assert got(0x4dfa54) == stock_syms['toolsGetAlbumCover'] and calls == [0x4ddf10, 0x4df100, 0x4df1c8, 0x4dfa54]
    assert all(stock_syms['parse_albumcovertask_thd'] <= c < stock_syms['parseplaycover_thd'] for c in calls[:3])
    assert words(0x4dfa30, 3) == (0x8f99f940, 0x8f84b89c, 0x0320f809) and got(0x4dfa34) == stock_syms['parse_cover_mutex']
    assert got(0x4dfa30) == stock_syms['pthread_mutex_lock@GLIBC_2.0'] and stock_syms['parseplaycover_thd'] < 0x4dfa30 < 0x4dfa54
    # now_tag's ID3_ALBUM_ARTIST (coverflow.c): toolsGetMusicInfo fixes id3 field 6 (li $v1, 6) and
    # copies it to info+0x580 (addiu $a0, $s1, 0x580), MUSIC_INFO_ALBUM_ARTIST, as V1.32 does.
    assert stock_syms['toolsGetMusicInfo'] < 0x5f0cc4 and words(0x5f0cc4, 1) == (0x24030006,) and words(0x5f0ce8, 1) == (0x26240580,)
    # The online searches (onlinematch.c) read stock's keyinfo as online_setkeyword_info fills it: the
    # title at +0x200, the album at +0x400 and the artist at +0x500 (addiu $a0, $s0, ...; $s0 keyinfo).
    assert got(0x50bb6c) == stock_syms['keyinfo'] and words(0x50bba4, 1) == (0x26040200,)
    assert words(0x50bbc0, 1) == (0x26040400,) and words(0x50bbdc, 1) == (0x26040500,)
    # radio.c's and spotify.c's Search take the keyboard's OK as EVT_IM_ACTION: V2.3's
    # input_method_dispatch_action dispatches 0x13c (li $a1), V1.32's 0x13a.
    assert words(stock_syms['input_method_dispatch_action'] + 0x14, 1) == (0x2405013c,)
    # V2.3's names for two V1.32 routines (M1PLUS_FUNCTION_ALIASES), each called where V1.32 calls its
    # twin: folder_back's bal clear_foldervariate (folder_reset_variable) and delete_playqueue_file's
    # bal start_playqueue (player_start_queue).
    def bal(site, name): return words(site, 1)[0] == 0x04110000 | ((stock_syms[name] - site - 4) >> 2) & 0xffff
    # 1.7.0's oversized-Ogg tag path uses V2.3's own converter. Its six native tag reads
    # load the same GOT entry before passing the Latin-1 flag, both strings, output and field kind.
    assert stock_syms['toolsFixId3ErrorCode'] == 0x5f05e0
    for site in (0x5f09e4, 0x5f0a7c, 0x5f0b14, 0x5f0bac, 0x5f0c44, 0x5f0cdc):
        assert words(site, 1) == (0x8f99c7bc,) and got(site) == stock_syms['toolsFixId3ErrorCode']
    # usbmode_page_init branches to DAC handling on usb_mode == 1 (lb $s1; li 1; bne).
    assert got(0x547970) == stock_syms['usb_mode'] == 0xa0a1c8
    assert words(0x547974, 3) == (0x80510000, 0x24020001, 0x1622004e)
    # USB Storage's eject (navigation.c's usb_poll on usbmode_page): V2.3's storage_config.sh, which demo starts with the
    # card's path, builds the gadget storage_demo with that path as mass_storage.msg's lun.0 file, as V1.36's does, and
    # demo writes that LUN's nofua itself, so the payload polls V1.36's USB_LUN. Its OK to Disconnect covers V2.3's
    # scrlabel_info in a style V2.3's theme has (STYLE_SCRLABEL_WHITE24C), not V1.36's s_scrlabel_white24c.
    usb_lun = re.search(r'^#define USB_LUN "([^"]+)"', (ROOT/'patch/navigation.c').read_text(), re.M)[1]
    gadget = read('stock.squashfs', 'usr/bin/storage_config.sh').decode()
    assert usb_lun == '/sys/kernel/config/usb_gadget/storage_demo/functions/mass_storage.msg/lun.0/file'
    assert 'mkdir /sys/kernel/config/usb_gadget/storage_demo\n' in gadget and '\t\tadd_img lun.$num $path\n' in gadget
    assert '\t\techo $mount_path > functions/mass_storage.msg/$dev_name/file\n' in gadget and 'num=0\n' in gadget
    assert b'storage_config.sh start %s\0' in demo and usb_lun[:-len('file')].encode() + b'nofua\0' in demo
    usb_page = {n[2].get('name') for n in walk(decode(read('stock.squashfs', 'release/assets/default/raw/ui/usbmode_page.bin')))}
    assert {'usbmode_page', 'scrlabel_info'} <= usb_page
    assert '\n#define STYLE_SCRLABEL_WHITE24C "srlabel_msgwhite_style"\n' in (ROOT/'patch/m1plus_offsets.inc').read_text()
    assert usb_lun.encode() + b'\0' in payload and b'srlabel_msgwhite_style\0' in payload and b's_scrlabel_white24c' not in payload
    # Night Shift (nightshift.c; m1plus_offsets.inc LCD_*): V2.3's lcd_t and lcd_mem_t are V1.32's. lcd_end_frame calls the
    # lcd's end_frame at 0x7c; lcd_begin_frame reads w and h at 0xb0 and 0xb4, stores the draw mode at 0xcc and the dirty
    # rect at 0xf8; lcd_mem's create (0x69d490, lcd_mem_bgra8888_init's) stores w, h, line_length (0x124, w x 4) and
    # end_frame, and the format BGRA8888 at 0x128; its offline fb setter stores the buffer at 0x110. demo's main calls
    # tk_init at 320 x 480 with no arguments (S90play gives none), so the screen's buffer is portrait.
    def lcd(name, *offsets): return all(m1plus_inc(n) == o for n, o in zip(name.split(), offsets))
    assert stock_syms['lcd_end_frame'] == 0x65c3d8 and words(0x65c400, 4) == (0x8c99007c, 0x1320000b, 0x00808825, 0x0320f809)
    assert lcd('LCD_END_FRAME LCD_W LCD_H LCD_DRAW_MODE LCD_DIRTY', 0x7c, 0xb0, 0xb4, 0xcc, 0xf8)
    assert stock_syms['lcd_begin_frame'] == 0x65bd28 and words(0x65bd6c, 8) == (
        0x8c9200b0, 0x8c9300b4, 0x14a00010, 0xac8600cc, 0xac8000f8, 0xac8000fc, 0xac920100, 0xac930104)
    assert stock_syms['lcd_mem_bgra8888_init'] == 0x69ea6c and words(0x69ea78, 3)[1:] == (0x2739d490, 0x10000000 | (0x69d490 - 0x69ea84) >> 2 & 0xffff)
    assert words(0x69d568, 1) == (0x7234a002,) and words(0x69d578, 1) == (0xae1100b0,) and words(0x69d580, 1) == (0xae1200b4,)
    assert words(0x69d59c, 1) == (0xae140124,) and words(0x69d62c, 1) == (0xae02007c,) and words(0x69d6a0, 2) == (0x24020003, 0xae020128)
    assert words(0x69d47c, 1) == (0xac850110,) and lcd('LCD_OFFLINE_FB LCD_LINE_LENGTH LCD_FORMAT LCD_BGRA8888', 0x110, 0x124, 0x128, 3)
    assert words(0x470ab4, 3) == (0x24100140, 0x1000ff8f, 0x240501e0) and got(0x470908) == stock_syms['tk_init']
    assert b'    /release/bin/demo &\n' in read('stock.squashfs', S90PLAY)
    # NS_DONE (0xf7): V2.3's fill (fill_bgra8888_rect), image pixels (RGBA 0x6b8d50, BGRA 0x6b9b70) and glyph pixel (0x69d83c)
    # copy a source's alpha only above 0xf8 and blend an opaque pixel (>= 0xf5) to 0xff, as V1.32's.
    assert stock_syms['fill_bgra8888_rect'] == 0x6d3e84 and words(0x6d3ea4, 1) == (0x2e0200f9,)
    for pixel in (0x6bcf50, 0x6b9b70): assert words(pixel + 0x1c, 1) == (0x2c4300f9,), hex(pixel)
    assert words(0x69d84c, 1) == (0x2c6400f5,)
    assert bal(0x4dc778, 'clear_foldervariate') and stock_syms['folder_back'] < 0x4dc778
    assert bal(0x4e4eb0, 'start_playqueue') and stock_syms['delete_playqueue_file'] < 0x4e4eb0
    # PLAYLIST_DELETE: delete_playqueue_file keeps its "Also delete source file" argument in $s3 (move $s3, $a0),
    # which it uses again after the call site; the record is $a0 in that call's slot (move $a0, $v0).
    assert stock_syms['delete_playqueue_file'] == 0x4e4d08 and words(0x4e4d30, 1) == (0x00809825,)
    assert words(0x4e4da4, 1) == (0x00402025,) and words(0x4e4dac, 1) == (0x1260000b,)  # beqz $s3
    # 1.8.9's player_save_stop (addon.c, a game's audio) is V2.3's save_stop_player: the same calls in the same order.
    # g_lightness is V2.3's lightness, the level screen_action gives the panel plus one (lw; lw; lw $a0; addiu 1).
    stop = stock_syms['save_stop_player']
    assert [got(stop + o) for o in (0x10, 0x38, 0x54, 0x98)] == [stock_syms[n] for n in (
        'mclGetPlayStatus', 'mclGetPlayTime', 'mclSetSavePlayStatus', 'mclStop')]
    assert got(0x4e764c) == stock_syms['toolSetBackLight'] and got(0x4e7650) == stock_syms['lightness']
    assert words(0x4e7654, 3) == (0x8c440000, 0x0320f809, 0x24840001)
    # The screen dim's countdown, g_backlight_time, is V2.3's backlight_time: reset_poweroptions_timer stores the
    # Screen Off Time there, to_poweroptions and on_wm_idle_status count it down (lw; addiu -1; sw).
    for lw in (0x4d81f0, 0x4ce8ec, 0x4cf444): assert got(lw) == stock_syms['backlight_time'], hex(lw)
    assert words(0x4d81f4, 1) == (0xac620000,) and words(0x4ce8f0, 1) == (0x8c820000,)
    assert words(0x4ce8f8, 3) == (0x2442ffff, 0x14400007, 0xac820000)
    assert words(0x4cf448, 1) == (0x8c820000,) and words(0x4cf45c, 3) == (0x2442ffff, 0x1440ffa3, 0xac820000)
    # Library -> Songs (songs_load, 1.6.3): loadLocalClassList's default branch calls getAllMusic, then
    # musicNagvationTitle (music_nagvation_title) with 0xf001 (ori $a0); V2.3's getAllMusic reads sort_flag
    # (g_sort_flag) itself, so the payload's argument is ignored.
    assert bal(0x4eec88, 'getAllMusic') and bal(0x4eec9c, 'musicNagvationTitle') and words(0x4eec90, 1) == (0x3404f001,)
    assert stock_syms['loadLocalClassList'] < 0x4eec88 and got(0x4ea9b4) == stock_syms['sort_flag']
    # An artist's albums tab (1.2.9's toolsQueryContentDbTable rewrite): V2.3's getAlbumByAlbumArtist runs its query
    # through toolsQueryDbTable's jalr at 0x4eb7ec, so ringnav_library_query rewrites it.
    assert stock_syms['getAlbumByAlbumArtist'] < 0x4eb7ec and got(0x4eb7dc) == stock_syms['toolsQueryDbTable']
    assert words(0x4eb7ec, 1) == (0x0320f809,) and words(0x4eb990, 1) == (0x02801025,)  # patch.py's epilogue: move $v0, $s4
    # MQA_ACCEPT (1.6.3): mclWaitAccept's jalr is accept's, and a positive descriptor goes to MCL_FD's
    # word (sw $v0, -0x5414($s4)) after it, as V1.32's does.
    assert got(0x5d1c10) == stock_syms['accept@GLIBC_2.0'] and stock_syms['mclWaitAccept'] < 0x5d1c20
    assert words(0x5d1c28, 3) == (0x18400002, 0x8fbc0010, 0xae82f35c)
    # STOCK_DB_OPEN (1.8.1, for Playlist View): V2.3's shared database opener (0x5e07d0, a PIC entry its library
    # routines bal) returns 1 for a handle already open (lw $v0, -0xc1c($s0); bnez, li $s1, 1 in its slot), else its
    # jalr sqlite3_open opens the path in $a0 into that handle (addiu $a1, $s0, -0xc1c in the slot), a failure clears
    # it (sw $zero), and a success runs PRAGMA auto_vacuum on it, as V1.36's.
    assert pic_gp(stock, 0x5e07d0) == M1PLUS_GP and got(0x5e0800) == stock_syms['sqlite3_open']
    assert words(0x5e07f4, 4) == (0x8e02f3e4, 0x14400008, 0x24110001, 0x8f99f7b4) and words(0x5e0804, 2) == (0x0320f809, 0x2605f3e4)
    assert words(0x5e0818, 1) == (0xae00f3e4,)
    # PLAYLIST_ORDER: get_sorted_playlist_music (0x4ee3ec) snprintfs its select from GOT -0x7fe0's page (0x750000) plus
    # 0xb00, the ORDER BY id DESC one, where getMusicByPlayList's plain one is 0xb40; then bal playlist_sort_by_alphabet,
    # left as V2.3's, whose byte goes to toolsQueryDbTable as its last argument (move $a3, $v0). Its two callers load it
    # by its GOT.
    page = struct.unpack_from('<I', stock, fileoff(stock, M1PLUS_GP - 0x7fe0))[0]
    assert page == 0x750000 and stock_syms['get_sorted_playlist_music'] == 0x4ee3ec
    for at, sql in ((0xb00, b'select * from %s where id > 100 and cd_num=%d ORDER BY id DESC\0'),
                    (0xb40, b'select * from %s where id > 100 and cd_num=%d\0')):
        assert stock[fileoff(stock, page + at):fileoff(stock, page + at) + len(sql)] == sql
    assert got(0x4ee434) == stock_syms['playlist_sort_by_alphabet'] and words(0x4ee43c, 4)[1:3] == (0x02002825, 0x8fbc0018)
    assert words(0x4ee448, 1) == (0x00403825,) and got(0x4ee454) == stock_syms['toolsQueryDbTable']
    assert words(0x4ee434, 2) == (0x8f99ab38, 0x0411a3be) and bal(0x4ee438, 'playlist_sort_by_alphabet')
    assert demo[fileoff(demo, 0x4ee41c):fileoff(demo, 0x4ee41c) + 4] == struct.pack('<I', 0x24c60b40)
    assert demo[fileoff(demo, 0x4ee420):fileoff(demo, 0x4ee474)] == stock[fileoff(stock, 0x4ee420):fileoff(stock, 0x4ee474)]
    assert got(0x4eee10) == got(0x4e3b80) == stock_syms['get_sorted_playlist_music']
    # PLAYLIST_EXPORT: saveExternM3uFile (0x4ef584) lists the playlist by lw $t9 and bal, the id in the lw's next word (move
    # $a0, $s0): getMusicByPlayList's, now get_sorted_playlist_music's, whose GOT word its two callers load. SyncLink's list
    # and play (0x5104a4, 0x5110f4) keep the plain one, both.
    assert stock_syms['saveExternM3uFile'] == 0x4ef584 and words(0x4ef628, 4) == (0x8f99baf8, 0x02002025, 0x0411fb90, 0x00009025)
    assert got(0x4ef628) == stock_syms['getMusicByPlayList'] == 0x4ee474 and bal(0x4ef630, 'getMusicByPlayList')
    lw, call = (struct.unpack_from('<I', demo, fileoff(demo, at))[0] for at in (0x4ef628, 0x4ef630))
    assert (lw, call) == (words(0x4eee10, 1)[0], 0x04110000 | ((0x4ee3ec - 0x4ef634) >> 2) & 0xffff) == (0x8f99b988, 0x0411fb6e)
    for at in (0x5104a4, 0x5110f4):
        assert got(at) == stock_syms['getMusicByPlayList'] and demo[fileoff(demo, at):fileoff(demo, at) + 4] == stock[fileoff(stock, at):fileoff(stock, at) + 4]
    # XFADE_BOOT_CALL (1.8.9's xfade_boot): config_init's read of [PLAYSET] GAPLESS, its jalr toolsReadConfig with the
    # key in the slot (a GOT page plus an addiu), then atoi and mclSetGaplessMode(value & 1) in the next jalr's slot.
    assert stock_syms['config_init'] < 0x4e59dc and got(0x4e59dc) == stock_syms['toolsReadConfig']
    assert words(0x4e59d8, 4) == (0x8f868020, 0x8f99aa38, 0x0320f809, 0x24c6b83c)
    key = struct.unpack_from('<I', stock, fileoff(stock, M1PLUS_GP - 0x7fe0))[0] - 0x47c4
    assert stock[fileoff(stock, key):fileoff(stock, key) + 8] == b'GAPLESS\0' and words(0x4e59c4, 1) == (0x26458534,)
    assert got(0x4e59ec) == stock_syms['atoi@GLIBC_2.0'] and got(0x4e5a04) == stock_syms['mclSetGaplessMode']
    assert words(0x4e5a08, 2) == (0x0320f809, 0x30440001)
    # CARD_TOAST (1.7.3's ringnav_cardmount): check_cardmount_status (hooked) asks for on_wm_timer_dialogresponse's TF
    # card toast after devicemount_action with a word at GOT[-0x7f4c] - 0x7738 set to 1 (li $v1, 1; lw $v0; b; sw $v1,
    # -0x7738($v0)); on_wm_timer_dialogresponse toasts only for 1 (lw $s0; bne $s0, $v1) and clears it (sw $zero).
    # into_standby waits at most 30 x 50 ms for the card's mount after the resume: $s2 = 31, decremented first, usleep
    # (GOT[-0x85c]) and toolsCheckMount on "/mnt/mmc".
    toast = got(0x4ce784) + half(0x4ce78c)
    assert toast == m1['CARD_TOAST'] and got(0x4cf724) + half(0x4cf72c) == toast
    assert words(0x4ce774, 7) == (0x04114a9a, 0xac450fb8, 0x24030001, 0x8fbc0010, 0x8f8280b4, 0x1000fff2, 0xac4388c8)
    assert words(0x4ce774, 1)[0] == 0x04110000 | ((stock_syms['devicemount_action'] - 0x4ce774 - 4) >> 2) & 0xffff
    assert words(0x4cf724, 5) == (0x8f8280b4, 0x24030001, 0x8c5088c8, 0x16030031, 0x8f99b388)
    assert words(0x4cf740, 1) == (0xac4088c8,) and stock_syms['on_wm_timer_dialogresponse'] < 0x4cf724
    assert words(0x4e7d98, 10) == (0x0320f809, 0x3404c350, 0x8fbc0010, 0x8f99a8c4, 0x0320f809, 0x02602025, 0x1440ffb7,
                                   0x8fbc0010, 0x2652ffff, 0x1640fff6)
    assert got(0x4e7da4) == stock_syms['toolsCheckMount'] and got(0x4e7dc0) == stock_syms['usleep@GLIBC_2.0']
    assert words(0x4e7dd0, 1) == (0x2412001f,) and stock_syms['into_standby'] < 0x4e7d98
    # The charge switch (usb_charge.c ringnav_usb_charge, hooked): V2.3's toolsSetChargeSwitch(on) is memset(buf, 0,
    # 128), sprintf(buf, "echo %d > <CHARGER_SYSFS>", on), system(buf), and nothing else. Its four callers, each a GOT call
    # (GOT[-0x56d8]): usbmode_page_init (1, else 0 at 0x547aa0) and dialog_dialog_bt_test_init and allmusic_page_init (0),
    # each after testing usbdac_chargeflag (GOT[-0x56e0]) for 1 (usbmode_page_init against usb_mode's 1 in $s1), and the
    # usbmode_exit wrapper (1). config_init reads that flag as PLAYSET
    # DAC_CHARGE (toolsReadConfig, default "0"; atoi; anything but 0 or 1 is 0).
    charger = re.search(r'^#define CHARGER_SYSFS "([^"]+)"', (ROOT/'patch/m1plus_offsets.inc').read_text(), re.M)[1]
    dac_key = re.findall(r'^#define DAC_CHARGE_(SECTION|KEY) "([^"]+)"', (ROOT/'patch/m1plus_offsets.inc').read_text(), re.M)
    switch = stock_syms['toolsSetChargeSwitch']
    assert switch == M1PLUS_HOOKS['toolsSetChargeSwitch'][0] == 0x5f0444
    assert words(switch + 0xc, 26) == (0x27bdff58, 0x8f99f58c, 0x24060080, 0xafb000a0, 0x00002825, 0x00808025, 0xafbf00a4,
                                       0xafbc0010, 0x0320f809, 0x27a40018, 0x02003025, 0x8fbc0010, 0x00402025, 0xafa20098,
                                       0x8f858054, 0x8f99f650, 0x0320f809, 0x24a5c514, 0x8fbc0010, 0x8f99f328, 0x0320f809,
                                       0x8fa40098, 0x8fb000a0, 0x8fbf00a4, 0x03e00008, 0x27bd00a8), 'toolsSetChargeSwitch: not the audited body'
    assert got(switch + 0x10) == stock_syms['memset@GLIBC_2.0'] and got(switch + 0x48) == stock_syms['sprintf@GLIBC_2.0']
    assert got(switch + 0x58) == stock_syms['system@GLIBC_2.0']
    assert compared(switch + 0x44, switch + 0x50)[1] == b'echo %d > ' + charger.encode()
    for site, arg in ((0x5479b4, 0x24040001), (0x473fa4, 0x00002025), (0x52a8d4, 0x00002025), (0x547574, 0x24040001)):
        assert got(site) == switch and words(site + 4, 2)[0 if arg == 0x00002025 else 1] == arg, hex(site)
    for site in (0x5479a8, 0x473f98, 0x52a8c8):
        assert got(site) == stock_syms['usbdac_chargeflag'], hex(site)
    assert stock_syms['usbmode_page_init'] < 0x5479b4 and stock_syms['dialog_dialog_bt_test_init'] < 0x473fa4
    assert stock_syms['allmusic_page_init'] < 0x52a8d4 and stock_syms['usbmode_exit'] < 0x547574
    assert words(0x5479ac, 2) == (0x8c420000, 0x1451003b) and words(0x547564, 4)[1:] == (0x0411ff7c, 0, 0x8fbc0010)
    assert words(0x547aa0, 2) == (0x0320f809, 0x00002025)  # the bne's target: jalr $t9 (the switch, loaded in its delay slot), a0 0
    config = stock_syms['config_init']
    assert config < 0x4e5660 and got(0x4e5660) == stock_syms['toolsReadConfig'] and got(0x4e5680) == stock_syms['atoi@GLIBC_2.0']
    assert [n for n, _ in dac_key] == ['SECTION', 'KEY'] and compared(0x4e5654, 0x4e5664)[1].decode() == dac_key[0][1]
    assert compared(0x4e5658, 0x4e566c)[1].decode() == dac_key[1][1] and compared(0x4e5650, 0x4e565c)[1] == b'0'
    assert words(0x4e5694, 2) == (0x2c430002, 0x0003100a) and got(0x4e56a4) == stock_syms['usbdac_chargeflag']
    assert words(0x4e56b0, 1) == (0xac620000,)  # sw v0, 0(v1)
    # The USB charging guard (usb_charge.c), hooked at config_init, usb_detect and check_usb_status as on the Q2 (PIC entries,
    # checked with every hook). usb_detect is !toolsGpioGetValue("PD17"), the cable. check_otg_status reads the ID pin PD18
    # and, when it changed from the .data word OTG_LAST_ID (GOT[-0x5780] 0x980000, +0xfb0; 1 at boot), switches PE22 and
    # stores the reading there: 0 while it powers a USB device.
    for name, trampoline in (('config_init', 'usb_config'), ('usb_detect', 'usb_detect'), ('check_usb_status', 'usb_status')):
        assert M1PLUS_HOOKS[name][::2] == (stock_syms[name], trampoline), name
    detect = stock_syms['usb_detect']
    assert words(detect + 0xc, 11) == (0x27bdffe0, 0x8f848020, 0x8f99b38c, 0xafbf001c, 0xafbc0010, 0x0320f809, 0x2484edf0,
                                       0x8fbf001c, 0x2c420001, 0x03e00008, 0x27bd0020), 'usb_detect: not the audited body'
    assert got(detect + 0x14) == stock_syms['toolsGpioGetValue'] and compared(detect + 0x10, detect + 0x24)[1] == b'PD17'
    otg, last_id = stock_syms['check_otg_status'], defines('m1plus_offsets.inc')['OTG_LAST_ID']
    assert otg == 0x4ce1ec and last_id == 0x980fb0 and words(last_id, 1) == (1,)
    assert words(otg + 0x30, 19) == (0x8f848020, 0x8f99b38c, 0x0320f809, 0x2484df74, 0x8fbc0010, 0x00408025, 0x8f82a880,
                                     0x8c430000 | last_id & 0xffff, 0x1203000a, 0x00408825, 0x8f848020, 0x24050001, 0x12000002,
                                     0x8f99a914, 0x00002825, 0x0320f809, 0x2484df7c, 0x8fbc0010,
                                     0xae300000 | last_id & 0xffff), 'check_otg_status: not the audited body'
    assert got(otg + 0x34) == stock_syms['toolsGpioGetValue'] and compared(otg + 0x30, otg + 0x3c)[1] == b'PD18'
    assert got(otg + 0x48) == 0x980000 and got(otg + 0x64) == stock_syms['toolsGpioSetValue'] and compared(otg + 0x58, otg + 0x70)[1] == b'PE22'
    # SyncLink's keys (1.5.0's ringnav_post_key, hooked): on_wm_idle_status posts SyncLink's 0x65 (Play/Pause), 0x66 and
    # 0x67 (by rotate_mode, 0x4ceff0: 215 or 214) as a press (li $a1, 1) and a release of main_loop() through
    # main_loop_post_key_event (GOT[-0x4bbc]), each key its li $a2.
    assert words(0x4cef78, 3) == (0x24030065, 0x1443001a, 0x24030066) and stock_syms['on_wm_idle_status'] < 0x4cef78
    for site, posted in ((0x4cef84, 'KEY_PLAY'), (0x4cf000, 'KEY_FWD_BTN'), (0x4cf068, 'KEY_BACK_BTN')):
        assert words(site, 7) == (0x8f99b440, 0x0320f809, 0, 0x24060000 | m1[posted], 0x8fbc0010, 0x24050001, 0x8f99b444)
        assert got(site) == stock_syms['main_loop'] and got(site + 24) == stock_syms['main_loop_post_key_event']
    # The posted event (addiu $s3, $sp, 0x48) is stamped with time_now_ms at EVENT_TIME (sw $v0, 0x50($sp)).
    assert words(0x697fec, 1) == (0x27b30048,) and words(0x698028, 1) == (0xafa20050,) and m1['EVENT_TIME'] == 8
    assert got(0x698014) == stock_syms['time_now_ms']
    # A dark hold of Previous or Next (side_seek.c). playing_page_init binds the page's long press, key-down and key-up,
    # and the long press only sets the byte NP_KEY_LONG on 214 and 215: sb of 1 off GOT[-0x7f4c], the same byte the other
    # two test before anything else and the init clears.
    for li, lw, addiu, jalr, event, handler in ((0x53ee20, 0x53ee04, 0x53ee18, 0x53ee34, 0x110, 0x53b260),
                                                (0x53ee3c, 0x53ee4c, 0x53ee58, 0x53ee54, 0x10f, 0x53e634),
                                                (0x53ee5c, 0x53ee6c, 0x53ee78, 0x53ee74, 0x113, 0x53e208)):
        assert words(li, 1) == (0x24050000 | event,) and words(jalr, 1) == (0x0320f809,), hex(jalr)
        assert words(addiu, 1) == (0x24c60000 | handler & 0xffff,) and got(lw) == handler + 0x8000 & 0xffff0000, hex(handler)
    assert words(0x53b260, 12) == (0x3c1c004d, 0x279cd2f0, 0x0399e021, 0x8ca20018, 0x2442ff2a, 0x2c420002, 0x10400003,
                                   0x24030001, 0x8f8280b4, 0xa043b6b0, 0x03e00008, 0x00001025)
    assert all(got(lw) == 0xa10000 for lw in (0x53b280, 0x53e218, 0x53e6cc)) and m1['NP_KEY_LONG'] == 0xa0b6b0
    assert [words(k, 1)[0] for k in (0x53e244, 0x53e6d0, 0x53ee14)] == [0x9064b6b0, 0x9042b6b0, 0xa040b6b0]
    # Cover Flow's touch glides (coverflow.c release) ease cubic out: easing_get indexes its 24 callbacks (sltiu 0x18)
    # from GOT[-0x5780] - 0x6a44, and EASE_CUBIC_OUT's is 1 + (k - 1)^3 (sub.s, mul.s, then madd.s with 1).
    assert stock_syms['easing_get'] == 0x6f8308 and words(0x6f8314, 1) == (0x2c820018,)
    assert words(0x6f8320, 2) == (0x8f82a880, 0x244295bc)
    cubic = struct.unpack_from('<I', stock, fileoff(stock, got(0x6f8320) + half(0x6f8324) + 4 * m1plus_inc('EASE_CUBIC_OUT')))[0]
    assert cubic == 0x6f79c4 and words(cubic + 0x14, 4) == (0x46006301, 0x460c6042, 0x03e00008, 0x4c0c0820)
    # on_wm_keyup_fun's lock, for 213 and alike for 214 and 215 (0x4cddcc, 0x4cde2c): dark (backlight_status 0), locked
    # (keylock_flag) and a mode other than 1 (keylock_mode) end the key unplayed (0x4cf2b8); ringnav_input clears
    # keylock_flag around a posted key's dispatch.
    assert words(0x4cdce4, 10) == (0x8f83ab54, 0x90630000, 0x14600009, 0x8f83a944, 0x90630000, 0x10600007, 0x8f99b370,
                                   0x8f83ab58, 0x8c640000, 0x24030001)
    assert (got(0x4cdce4), got(0x4cdcf0), got(0x4cdd00)) == (stock_syms['backlight_status'], stock_syms['keylock_flag'],
                                                             stock_syms['keylock_mode'])
    assert words(0x4cdd0c, 1) == (0x1483005e,) and words(0x4cddcc, 1) == words(0x4cde2c, 1) == (0x8f83ab54,)
    mnt = got(0x4e7dcc) + half(0x4e7dd8)  # $s3: GOT page plus low half
    assert stock[fileoff(stock, mnt):fileoff(stock, mnt) + 9] == b'/mnt/mmc\0' and words(0x4e7dd8, 1)[0] >> 16 == 0x2673
    # DIALOG_CLOSE (1.8.1's ringnav_dialog_close): dialog_modal (a PIC entry) ends with bal idle_add(close, dialog), the
    # dialog in $a1 and the close (GOT[-0x26c0] + 0x2f04) in the slot. idle_add hands its ctx to idle_info_create as $a2,
    # which keeps it at 0x24 (IDLE_CTX; on_idle at 0x20), and idle_info_on_idle calls on_idle with the idle_info_t
    # itself, from which the close reads its dialog (lw $a1, 0x24($a0)).
    assert pic_gp(stock, stock_syms['dialog_modal']) == M1PLUS_GP
    assert stock_syms['dialog_modal'] < 0x653550 < stock_syms['dialog_quit']
    assert words(0x653540, 6) == (0x02202825, 0x8fbc0010, 0x8f84d940, 0x8f99c21c, 0x04111353, 0x24842f04)
    assert words(0x653550, 1)[0] == 0x04110000 | ((stock_syms['idle_add'] - 0x653550 - 4) >> 2) & 0xffff
    close = got(0x653548) + half(0x653554)
    assert close == 0x652f04 and pic_gp(stock, close) == M1PLUS_GP and words(close + 12, 2) == (0x8c850024, 0x10a00004)
    idle_add = stock_syms['idle_add']
    assert got(idle_add + 0x10) == stock_syms['idle_manager'] and got(idle_add + 0x44) == stock_syms['idle_manager_add']
    assert words(idle_add + 0x20, 2) == (0xafa50018, 0x0320f809)
    assert words(idle_add + 0x2c, 4) == (0x02002825, 0x8fbc0010, 0x00402025, 0x8fa60018)
    assert words(stock_syms['idle_info_create'] + 0x28, 3) == (0x00e09025, 0xafb30024, 0x00a09825)
    assert words(stock_syms['idle_info_create'] + 0x38, 1) == (0x00c0a025,)
    assert words(stock_syms['idle_info_create'] + 0x58, 2) == (0xac530020, 0xac540024) and m1['IDLE_CTX'] == 0x24
    assert words(stock_syms['idle_info_on_idle'] + 0xc, 1) == (0x8c990020,)
    assert words(stock_syms['idle_info_on_idle'] + 0x34, 1) == (0x0320f809,)
    # 1.7.0's scrolling labels' holds (m1plus_nav_marquee.inc ringnav_hscroll_start, HSCROLL_LULL, HSCROLL_ONCE): V2.3's
    # hscroll_label is V1.32's, with no delay. Its setters store loop (0x7a), yoyo (0x7b), speed (a float, 0x88) and the
    # offset (0x8c). hscroll_label_start (hooked) does nothing while its timer (0x98) runs, else zeroes the elapsed time
    # (0x9c) and keeps widget_add_timer(w, on_timer 0x60da50, 16)'s id there; stop zeroes the offset and removes that
    # timer (timer_remove, the slot cleared). The tick adds the timer_info_t's duration (0x40) to the elapsed time; at a
    # pass's end it reads loop and the lull (0x80) and, looping (its bnez, HSCROLL_ONCE) with a lull, removes its timer
    # and adds the lull's, widget_add_timer(w, 0x60d978, lull) (HSCROLL_LULL), whose callback takes the label from
    # TIMER_CTX (0x24), clears the slot and restarts the label through hscroll_label_start, focus permitting.
    hs = stock_syms['hscroll_label_start']
    assert hs == M1PLUS_HOOKS['hscroll_label_start'][0] == 0x60d848 and pic_gp(stock, hs) == M1PLUS_GP
    assert words(stock_syms['hscroll_label_set_loop'] + 0x38, 1) == (0xa070007a,)
    assert words(stock_syms['hscroll_label_set_yoyo'] + 0x38, 1) == (0xa070007b,)
    assert words(stock_syms['hscroll_label_set_speed'] + 0x48, 1) == (0xe4740088,)
    assert words(stock_syms['hscroll_label_set_xoffset'] + 0x40, 1) == (0xac51008c,)
    assert words(hs + 0x3c, 2) == (0x8c510098, 0x16200010) and words(hs + 0x58, 1) == (0xac40009c,)
    assert words(hs + 0x50, 1) == (0x8f99a840,) and got(hs + 0x50) == stock_syms['widget_add_timer']
    assert words(hs + 0x48, 1) == (0x8f85d004,) and got(hs + 0x48) + half(hs + 0x60) == 0x60da50
    assert words(hs + 0x4c, 1) == (0x24060010,) and words(hs + 0x5c, 3) == (0x0320f809, 0x24a50000 | 0x60da50 & 0xffff, 0xae020098)
    stop = stock_syms['hscroll_label_stop']
    assert words(stop + 0x38, 1) == (0xac40008c,) and words(0x60d6a8, 2) == (0x8f99c0e0, 0x0320f809)
    assert got(0x60d6a8) == stock_syms['timer_remove'] and words(0x60d6b8, 1) == (0xae000098,)
    assert words(0x60daa4, 2) == (0x8e02009c, 0x8e430040)
    assert words(0x60db54, 4) == (0x9202007a, 0x8e120080, 0x14400025, 0xae00009c) and words(0x60dbf4, 1) == (0x1a40ffe0,)
    assert words(0x60dc14, 1) == (0x8f85d004,) and got(0x60dc14) + half(0x60dc20) == 0x60d978
    assert words(0x60dc20, 1) == (0x24a50000 | 0x60d978 & 0xffff,)
    assert got(0x60dc18) == stock_syms['widget_add_timer'] and words(0x60dc18, 2) == (0x8f99a840, 0x0320f809)
    assert words(0x60d994, 1) == (0x8c840024,) and m1plus_inc('TIMER_CTX') == 0x24 and words(0x60d9c0, 1) == (0xac600098,)
    assert words(0x60d9bc, 1)[0] == branch(0x04110000, 0x60d9bc, 0x60d8d4) and words(0x60d934, 1)[0] == branch(0x04110000, 0x60d934, hs)
    assert 'ringnav_hscroll_start' in ps and 'ringnav_hscroll_lull' in ps
    # 2.0.6's both ends of a long title (marquee.c ringnav_marquee_text, HSCROLL_DRAW): that label's paint (0x60debc) draws
    # through one jalr to widget_draw_text_in_rect(w, canvas, text 0x40, length 0x38, rect, ellipsis at 0x14($sp)), where
    # both its paths meet: with the ellipsis 1 (the ellipses flag 0x7c), or 0 by a branch from 0x60e350. The ellipsis path
    # sets no alignment, so the preview takes the style's: the style is the widget's 0x60, as widget_update_style reads it
    # and the paint passes it to style_get_int for text_align_h.
    assert pic_gp(stock, 0x60debc) == M1PLUS_GP and words(0x60e1c0, 1) == (0x9242007c,)
    assert words(0x60e224, 1) == (0x24020001,) and words(0x60e22c, 1) == (0xafa20014,) and words(0x60e350, 2) == (0x1000ffb7, 0xafa00014)
    assert got(0x60e230) == stock_syms['widget_draw_text_in_rect'] and words(0x60e230, 3) == (0x8f99d100, 0x02202825, 0xafb70010)
    assert words(0x60e23c, 4) == (0x02002025, 0x8e070038, 0x0320f809, 0x8e060040)
    astyle = m1plus_inc('W_ASTYLE')
    assert astyle == 0x60 and words(stock_syms['widget_update_style'] + 0x14, 1) == (0x8c840000 | astyle,)
    assert got(0x60e2e8) == stock_syms['style_get_int'] and words(0x60e2e0, 1) == (0x8e040000 | astyle,)
    assert stock[fileoff(stock, got(0x60e2e4) + half(0x60e2f0)):].startswith(b'text_align_h\0')
    assert words(stock_syms['canvas_set_text_align'] + 0x1c, 1) == (0xac850000 | m1plus_inc('CANVAS_ALIGN_H'),)
    assert words(0x60e164, 1) == (0xe6400000 | m1plus_inc('HSCROLL_TEXT_W'),) and words(0x60e318, 1) == (0x8e450000 | m1plus_inc('HSCROLL_XOFFSET'),)
    # 1.7.0's slide motion (m1plus_nav_home_step.inc home_step): a carousel's knob step takes the theme's step or
    # Cover Flow step row, fast within HOME_FAST_WINDOW_MS. V2.3's slide_menu_scroll_to (0x616478) creates its animator
    # as widget_animator_scroll_create(w, 200, 0, 8) and keeps it at SLIDE_ANIMATOR (0xb8): the M1's themes' rows give
    # that step, 120 ms fast, so a theme that states none moves as stock's does.
    st_ = 0x616478  # unnamed in V2.3's symbols: its gp prologue
    assert words(st_, 2) == (0x3c1c003f, 0x279c20d8) and got(st_ + 0x54) == stock_syms['widget_animator_scroll_create']
    assert words(st_ + 0x58, 3) == (0x24070008, 0x00003025, 0x240500c8) and words(st_ + 0x7c, 1) == (0xae0400b8,)
    assert (m1plus_inc('HOME_SLIDE_MS'), m1plus_inc('HOME_FAST_SLIDE_MS'), m1plus_inc('SLIDE_EASING')) == (200, 120, 8)
    assert m1plus_inc('SLIDE_ANIMATOR') == 0xb8
    from theme import builtins as theme_builtins
    for t in theme_builtins():
        if t['name'].startswith('Classic'): continue  # Classic isn't the M1's (its Cover Flow step is the Q2's follow)
        assert [t[f'motion.{k}.{a}'] for k in ('step', 'step_fast', 'coverflow_step', 'coverflow_step_fast')
                for a in ('ms', 'easing')] == [200, 8, 120, 8] * 2, t['name']
    # 1.5.0's Tidal lists past 50 (tidal.c tidal_pages): the playlist, album and favourite-tracks threads (hooked) each
    # fetch one page at stTidalTracks' limit (+4) and offset (+8), the favourites' offset their argument, to
    # "/tmp/tidal_%u" by pthread_self; the parser pushes each row on the deque at +12 (parseTidalColTracksJson is a
    # branch to the playlist's). The playlist and album pages set tidaldetail_thread_run to 1, start the thread (V2.3 sets
    # 2 itself if pthread_create fails) and parse once it is 2 (0x4bf824), the threads' done store (TIDAL_PAGE_DONE,
    # nopped). My Collection keeps its favourites thread's id (0xa088a4) and parses once pthread_kill(id, 0) says ESRCH
    # (0x4c9b64): the thread has no done store, so the hook's last page is the thread's end.
    flag = stock_syms['tidaldetail_thread_run']
    for thread, store, page, slot in ((0x5183ec, 0x518590, 0x4be560, 0x4be55c), (0x519378, 0x5194e8, 0x4be5ec, 0x4be5e8)):
        assert words(store - 12, 4) == (0x24030002, 0x8fbc0020, 0x8f82b230, 0xa0430000) and got(store - 4) == flag
        assert demo[fileoff(stock, store):fileoff(stock, store) + 4] == bytes(4)
        assert words(page - 0x10, 1) == (0x8f91b230,) and words(page - 0x28, 1) == (0x24020001,) and words(page, 1) == (0xa2220000,) and got(page - 0x10) == flag
        assert got(slot) == thread and pic_gp(stock, thread) == M1PLUS_GP
    for at, n in ((0x5184e0, 0x5184f8), (0x519438, 0x519450)):
        assert got(at) == stock_syms['stTidalTracks'] and words(at + 12, 1) == (0x8c430004,) and words(n, 1) == (0x8c420008,)
    for at in (0x518524, 0x51947c, 0x51ce74):
        assert got(at) == stock_syms['pthread_self@GLIBC_2.0']
    assert words(0x4bf81c, 4) == (0x8f82b230, 0x24030002, 0x80550000, 0x16a3014a) and got(0x4bf81c) == flag
    favs = stock_syms['tidalColTracksThd']
    assert favs == 0x51cd80 and not [w for w in words(favs, 0x170 // 4) if w >> 26 in (0x28, 0x29, 0x2b) and w >> 21 & 31 != 29]  # stack stores only
    assert got(0x4c8f2c) == favs and words(0x4c8f34, 1) == (0x8c470008,) and got(0x4c8f28) == stock_syms['stTidalTracks']
    assert got(0x4c8ed8) == stock_syms['pthread_create@GLIBC_2.2'] and words(0x4c8f04, 1) == (0xae2288a4,) and got(0x4c8d94) == 0xa10000
    assert words(0x4c9b58, 1) == (0x8e8488a4,) and got(0x4c9b64) == stock_syms['pthread_kill@GLIBC_2.0']
    assert words(0x4c9b70, 3) == (0x00409025, 0x24020003, 0x1642008e) and words(0x4c9be0, 1) == (0x8c4688a4,)
    assert words(0x51da2c, 1)[0] == branch(0x10000000, 0x51da2c, stock_syms['parseTidalPlaylistDetailJson'])
    assert got(0x51da00) == stock_syms['_deque_push_back'] and words(0x51da08, 1) == (0x8c44000c,)
    assert {'ringnav_tidal_playlist', 'ringnav_tidal_album', 'ringnav_tidal_favs'} <= set(ps)
    # The login page's timer (0x4c70c0, CALL_SITES LOGIN_POLL): pthread_create(&t, 0, userRequestUriThd, 0), its jalr now
    # m1_login_request, then pthread_detach(t) (lw $a0, 0x18($sp) in the slot) and t stored to qecode_pid; each tick
    # pthread_kill(qecode_pid, 0), its jalr now m1_login_alive, and ESRCH (3) clears qecode_pid.
    assert got(0x4c7148) == stock_syms['pthread_create@GLIBC_2.2'] and got(0x4c7174) == stock_syms['userRequestUriThd']
    assert got(0x4c7188) == stock_syms['pthread_detach@GLIBC_2.0'] and words(0x4c718c, 2) == (0x0320f809, 0x8fa40018)
    assert got(0x4c7140) == stock_syms['qecode_pid'] and words(0x4c71a0, 2) == (0xae620000, 0x8e640000)
    assert got(0x4c71b0) == stock_syms['pthread_kill@GLIBC_2.0'] and words(0x4c71bc, 2) == (0x24030003, 0x14430005)
    assert words(0x4c71d0, 1) == (0xae600000,) and {'m1_login_request', 'm1_login_alive'} <= set(ps)
    # ABOUT_MAC_LABEL (1.8.9's about_mac): About's visit (0x4a1d20) gives the label strcmp names "scrlabel3" (the
    # name's addiu in the jalr's slot) getFormatString's "about_wifimac" title, and wifi_mac after it; its row's click
    # (m1plus_nav_about.c about_mac) is in the payload.
    assert got(0x4a1fb0) == stock_syms['strcmp@GLIBC_2.0'] and got(0x4a1fcc) == stock_syms['getFormatString']
    assert words(0x4a1fa8, 5) == (0x8f858020, 0x02202025, 0x8f99f5d4, 0x0320f809, 0x24a58d48)
    assert words(0x4a1fc4, 1) == (0x8f848020,) and words(0x4a1fdc, 1) == (0x2484bae0,) and got(0x4a1ff0) == stock_syms['wifi_mac']
    assert gstr(0x4a1fa8, 0x4a1fb8) == 'scrlabel3'
    assert gstr(0x4a1fc4, 0x4a1fdc) == 'about_wifimac'
    assert '#define ABOUT_MAC_LABEL "scrlabel3"' in (ROOT/'patch/m1plus_offsets.inc').read_text() and 'about_mac' in ps
    # Folder's roots (m1plus_nav_folder.c ringnav_folder_top): load_rootfolder fills pdeq_showlist (lw $s2) with three
    # rows (li 3; bne $s1 at its loop's end), the second (li 1; bne $s1) named "OTG" with /mnt/usb, both addiu off the
    # GOT page at -0x7fe0(gp) ($s6's, and $a1's for the path).
    root = stock_syms['load_rootfolder']
    assert root == 0x4dbd88 and got(root + 0x3c) == stock_syms['pdeq_showlist'] and words(root + 0x3c, 1) == (0x8f92ac0c,)
    assert words(root + 0x180, 2) == (0x24020003, 0x1622ffb6) and words(root + 0x1b4, 2) == (0x24020001, 0x16220024)
    assert words(root + 0x1d8, 1)[0] >> 16 == 0x26c5 and words(root + 0x248, 1)[0] >> 16 == 0x24a5 and words(root + 0x48, 1) == (0x8f968020,)
    page = got(root + 0x48)
    assert cstr(page + half(root + 0x1d8)) == 'OTG' and cstr(page + half(root + 0x248)) == '/mnt/usb'
    assert 'ringnav_folder_top' in ps
    # Set Time Manually (m1plus_nav_settime.c): systemset_datetime_page_init's visitor (0x4a5d40) puts 0x4a61cc on
    # btn_timereturn's and btn_datereturn's click (EVT_CLICK, 0x10c), and that reads the five selectors, sets the
    # clock (set_systime) and goes back: so Centre on the day presses Return to save.
    assert stock_syms['systemset_datetime_page_init'] == 0x4a635c and words(0x4a635c + 0x28, 1) == (0x24a50000 | 0x4a5d40 & 0xffff,)
    page = got(0x4a5d88)
    assert got(0x4a5da4) == page and words(0x4a5d98, 1) == (0x24a5bf7c,) and words(0x4a5db4, 1) == (0x24a5bf8c,)
    assert cstr(page + half(0x4a5d98)) == 'btn_timereturn' and cstr(page + half(0x4a5db4)) == 'btn_datereturn'
    assert words(0x4a5dcc, 2) == (0x24c661cc, 0x2405010c) and got(0x4a5dd4) == stock_syms['widget_on']
    assert [cstr(page + half(a)) for a in (0x4a61ec, 0x4a622c, 0x4a626c, 0x4a628c, 0x4a624c)] == \
        ['tselector_hour', 'tselector_min', 'tselector_month', 'tselector_day', 'tselector_year']
    assert got(0x4a6328) == stock_syms['set_systime'] and got(0x4a6338) == stock_syms['navigator_back']
    # HOLD_KEYS (1.4.5's, at V2.3's input_device_status): a key-down with no key-long timer (lw 0x14($s0); bnez) adds
    # one, timer_add(0x6a8aa0, ids, 1000) with the li in the jalr's slot, and keeps its id at 0x14. The timer (a PIC
    # entry, ids its ctx at 0x24) takes time_now_ms ($s2 low, high word at 0x40($sp)), then for each of the 16
    # 24-byte presses from ids + 0x18 (key at +0, fired at +4, time at +8, aborted at +0x10): Power (0xd2) on
    # every look, any other key unfired, not aborted, held 1000 ms (subu, sltu, bne, sltiu; bnez skips) sends its
    # long press (0x110, key in $a3) and marks it fired. Any key held keeps the timer (8, RET_REPEAT), none removes it.
    assert stock_syms['input_device_status_on_input_event'] == 0x6a8d0c and pic_gp(stock, 0x6a88b8) == M1PLUS_GP
    assert words(0x6a8970, 9) == (0x8e020014, 0x14400007, 0x240603e8, 0x8f84e474, 0x8f99c224, 0x02002825, 0x0320f809,
                                  0x24848aa0, 0xae020014)
    assert got(0x6a8980) == stock_syms['timer_add'] and got(0x6a897c) + half(0x6a898c) == 0x6a8aa0
    assert pic_gp(stock, 0x6a8aa0) == M1PLUS_GP and got(0x6a8ab0) == stock_syms['time_now_ms']
    assert words(0x6a8ae8, 2) == (0x0320f809, 0x8c900024) and words(0x6a8af4, 2) == (0x00409025, 0x26110018)
    assert words(0x6a8b04, 1) == (0xafa30040,) and words(0x6a8b08, 1) == (0x26170198,)
    assert words(0x6a8b1c, 20) == (0x8e820000, 0x240400d2, 0x10440006, 0, 0x10400040, 0, 0x8e820004, 0x1440003d, 0,
                                   0x92820010, 0x1440003a, 0x8fa30040, 0x8e820008, 0x8e84000c, 0x02421023, 0x00642023,
                                   0x0242282b, 0x14850003, 0x2c4203e8, 0x14400031)
    assert words(0x6a8b7c, 1) == (0x24050110,) and words(0x6a8b8c, 1) == (0x8e870000,) and m1['EVT_KEY_LONG'] == 0x110
    assert words(0x6a8c24, 5) == (0x24020001, 0x8fbc0010, 0xae820004, 0x26940018, 0x1697ffb9)
    assert words(0x6a8c4c, 4) == (0x24020007, 0x10000002, 0xae000014, 0x24020008)
    assert m1['KEY_POWER'] == 0xd2 and 'ringnav_hold_wait' in ps
    # TIMER_CTX: timer_add(on_timer, ctx, duration) hands both on to timer_manager_add, and timer_info_create(manager,
    # on_timer, ctx, duration) keeps on_timer at 0x20 (timer_info_on_timer calls it from there) and ctx at 0x24
    # (move $19, $a1; move $20, $a2; sw $19, 0x20($s0); sw $20, 0x24($s0)), which a cover hold's edit reads.
    create = stock_syms['timer_info_create']
    assert m1plus_inc('TIMER_CTX') == 0x24 and words(create + 0x30, 1) == (0x00a09825,) and words(create + 0x38, 1) == (0x00c0a025,)
    assert words(create + 0x5c, 2) == (0xae130020, 0xae140024) and words(stock_syms['timer_info_on_timer'] + 0xc, 1) == (0x8c990020,)
    # online_lyricthd: the hooked search (kugou_obtainlyric), NetEase's com163_obtainlyric on a miss and
    # again after either; LYRIC_SOURCES branches a find to the thread's end (li $v1, 1), past both.
    assert bal(0x50a888, 'kugou_obtainlyric') and bal(0x50a8a0, 'com163_obtainlyric') and bal(0x50a8b4, 'com163_obtainlyric')
    assert stock_syms['online_lyricthd'] < 0x50a888 and words(0x50a8bc, 1) == (0x24030001,)
    # mclIsUtf8WithoutBOM (hooked, its entry jumped to ringnav_lrc_utf8): the local .lrc loader's bal, and
    # online_loadexlyric's (the lyrics match page) call through its GOT slot, both with the path in $a0 (move $a0, $s0).
    assert words(0x5d3c34, 2) == (0x0411fdf9, 0x02002025) and bal(0x5d3c34, 'mclIsUtf8WithoutBOM')
    assert got(0x509470) == stock_syms['mclIsUtf8WithoutBOM'] and words(0x509474, 1) == (0x0320f809,) and words(0x509478, 1) == (0x02002025,)
    # ringnav_localclass takes an artist's albums by CLASS_ARTIST_ALBUMS (artist_tab): V2.3's loadAlbumList
    # stores 0xff01 in classinfo_save (ori $v0, 0xff01; sw $v0, 0($s0)) and branches to loadLocalClassList.
    assert words(0x4eeff8, 1) == (0x3402ff01,) and words(0x4ef004, 1) == (0xae020000,)
    assert words(0x4ef070, 1)[0] == 0x10000000 | ((stock_syms['loadLocalClassList'] - (0x4ef070 + 4)) >> 2) & 0xffff
    # SCAN_REFRESH: toolsLoadAllFile's bal toolsCheckItemExist, V1.32's word.
    assert bal(0x5f4168, 'toolsCheckItemExist') and stock_syms['toolsLoadAllFile'] < 0x5f4168
    # library_scan.c's words, each read where V2.3 uses it: SHARED_DB in toolsInitDatabase's and toolsDatabaseCommit's
    # sqlite3_exec, SCAN_PENDING in the commit and the insert (0x5f1d0c, bal'd from the walk), which counts SCAN_SONGS,
    # commits at 100 songs (slti 0x64), sets SCAN_STOP to 2 on a full /mnt/data and stores REC_CREATED.
    assert stock_syms['toolsInitDatabase'] < 0x5f1998 < stock_syms['toolsDatabaseCommit'] == 0x5f1b60 and stock_syms['toolsReplceQuote'] < 0x5f1d0c
    assert words(0x5f1d0c, 1) == (0x3c1c0041,) and words(0x5f4194, 1)[0] == 0x04110000 | ((0x5f1d0c - (0x5f4194 + 4)) >> 2) & 0xffff
    for name, uses in (('SHARED_DB', ((0x5f198c, 0x5f1998, 0x8e24f3e4), (0x5f1b8c, 0x5f1ba0, 0x8e04f3e4))),
                       ('SCAN_PENDING', ((0x5f1b74, 0x5f1b84, 0x8e22f7f0), (0x5f2128, 0x5f212c, 0x8e22f7f0))),
                       ('SCAN_SONGS', ((0x5f2234, 0x5f2240, 0x8c62f7f4),)),
                       ('SCAN_STOP', ((0x5f22c0, 0x5f22c4, 0xa043f7f8), (0x5f4048, 0x5f404c, 0x8282f7f8)))):
        for page, use, word_ in uses: assert got(page) + half(use) == m1plus_inc(name) and words(use, 1) == (word_,), name
    assert m1plus_inc('REC_CREATED') == 0x50 and words(0x5f21a4, 1) == (0x8e020050,) and words(0x5f2254, 1) == (0x28420064,)
    assert words(0x5f22b8, 1) == (0x24030002,)
    # Update Local Music: the page's init, its Scan now click's dialog, opened with four zero words (0x18 to 0x24($sp)),
    # and the dialog's thread, which passes the card and drop = 1 to the hooked scanAllMusicFile
    assert M1PLUS_HOOKS['systemset_updatemusic_page_init'][0] == stock_syms['systemset_updatemusic_page_init'] == 0x4afcbc
    assert got(0x4afae8) == stock_syms['navigator_to_with_context'] and stock[fileoff(stock, got(0x4afae0) + half(0x4afaf0)):].startswith(b'dialog/scanmusic_dialog\0')
    assert {0xafa00018, 0xafa0001c, 0xafa00020, 0xafa00024} <= set(words(0x4afad0, 19))
    assert got(0x47ba54) == stock_syms['scanAllMusicFile'] and words(0x47ba50, 1) == (0x24050001,) and got(0x47c368) == stock_syms['wait_scan'] == 0x47ba20
    assert stock[fileoff(stock, got(0x47ba4c) + half(0x47ba5c)):].startswith(b'/mnt/mmc\0')
    # FOLDER_NAME: the folder row's text (0x534a34, a PIC entry bal'd from 0x534d24, V1.32's 0x522304):
    # tk_snprintf at -0x57a0, tk_strncpy at -0x32b4 from V2.3's GOT base.
    def slot(offset): return struct.unpack_from('<I', stock, fileoff(stock, M1PLUS_GP + offset))[0]
    assert got(0x534ac0) == stock_syms['tk_snprintf'] and slot(-0x32b4) == stock_syms['tk_strncpy']
    assert words(0x534d24, 1)[0] == 0x04110000 | ((0x534a34 - (0x534d24 + 4)) >> 2) & 0xffff
    assert words(0x534a34, 3) == (0x3c1c004d, 0x279c3b1c, 0x0399e021)  # gp = 0xa08550
    # ID3_PATH: get_id3info's strcpy(playsong_id3info, record->path), the id3 info ringnav_id3_path fills.
    assert got(0x4e07ac) == stock_syms['strcpy@GLIBC_2.0'] and got(0x4e07b0) == stock_syms['playsong_id3info']
    assert stock_syms['get_id3info'] < 0x4e07b8 and words(0x4e07bc, 1) == (0x8e05000c,)  # lw $a1, REC_PATH($s0)
    # GRID_COVER: the Albums grid's toolsGetAlbumCover (0x4ddf10's lw) goes on to toolsGetExternCover, Folder view's don't.
    assert got(0x4ddf2c) == stock_syms['toolsGetExternCover'] and words(0x4df110, 1) == words(0x4df1cc, 1) == (0x0320f809,)
    # PLAYER_COVER: parseplaycover_thd's toolsGetExternCover after its toolsGetAlbumCover (0x4dfa54) missed.
    assert got(0x4dfa84) == stock_syms['toolsGetExternCover'] and stock_syms['parseplaycover_thd'] < 0x4dfa54 < 0x4dfa84
    # ONLINE_COVER: the thread's other toolsGetExternCover calls, each jalr's delay slot the cover file's path: the one
    # getparsecover_info copied to 0x28($sp), /tmp/dlnadownpic.jpg and /tmp/down_hifi_album.jpg.
    assert all(got(a) == stock_syms['toolsGetExternCover'] and stock_syms['parseplaycover_thd'] < a < 0x4dfd14 for a in (0x4df6e8, 0x4df828, 0x4dfbc4))
    assert [words(a, 1)[0] for a in (0x4df6c8, 0x4df6f0, 0x4df830, 0x4dfbcc)] == [0x27b70028, 0x02e02025, 0x26e4f564, 0x2604f5c0]
    # m1plus_online_cover's toolsTidalSpecCover, with the scale V2.3's own call of it passes on the stack: 1, the download's.
    assert got(0x4dfca4) == stock_syms['toolsTidalSpecCover'] and words(0x4dfca0, 1) == (0xafb00010,)  # sw $s0, 0x10($sp)
    assert words(0x4dfc54, 1) == (0x24150001,) and words(0x4dfc78, 2) == (0x14550016, 0x00408025)  # bne $v0, $s5 (1); $s0 = $v0
    # LYRIC_FOLLOW: Now Playing's timer's scroll_view_scroll_to(scroll_lrc, 0, y, 10).
    assert got(0x53c954) == stock_syms['scroll_view_scroll_to'] and words(0x53c958, 1) == (0x2407000a,)  # li $a3, 10
    # LYRIC_ROWS: show_player_face's bal to the lyric row builder, a PIC entry that zeroes scroll_lrc's
    # offset (scroll_view_set_offset) before it reads the lyrics.
    assert words(0x53dad0, 1)[0] == 0x04110000 | ((0x53be40 - 0x53dad4) >> 2) & 0xffff and stock_syms['show_player_face'] < 0x53dad0
    assert pic_gp(stock, 0x53be40) == M1PLUS_GP and got(0x53bfe4) == stock_syms['scroll_view_set_offset']
    assert got(0x53c02c) == stock_syms['mclGetLyricBuffer'] and got(0x53c168) == stock_syms['mclGetLyricTime']
    # BT_INIT, BT_PARAMS, BT_STATUS and BT_AUTOLINK: V1.32's calls in V2.3's platform_init, config_bt_init,
    # openBluetooth (its two callbacks PIC entries, the a2dp one btrecvA2dpFunc) and autoLinkBluetooth.
    assert got(0x50c4f4) == stock_syms['btctl_create_daemon_thread'] and stock_syms['platform_init'] < 0x50c4f8
    assert bal(0x4d73dc, 'initBluetoothParam') and stock_syms['config_bt_init'] < 0x4d73dc
    assert got(0x4d301c) == stock_syms['btctl_device_status_callback'] and got(0x4d3004) == stock_syms['btctl_set_prompt_callback']
    assert got(0x4d3018) + half(0x4d3024) == 0x4d4a68 and got(0x4d3000) + half(0x4d300c) == 0x4d2640 and stock_syms['openBluetooth'] < 0x4d3008
    assert pic_gp(stock, 0x4d4a68) == pic_gp(stock, 0x4d2640) == M1PLUS_GP and got(0x4d3034) == stock_syms['btrecvA2dpFunc']
    assert bal(0x4d4814, 'checkPairDev') and stock_syms['autoLinkBluetooth'] < 0x4d4814
    # BT_SERVICE and BT_RECEIVE_OPEN: both directions, then the receiver page's argument in the delay slot.
    assert all(bal(site, 'getBtService') for site in (0x4d6078, 0x4d6310))
    assert bal(0x4cf54c, 'navigator_to') and words(0x4cf550, 1) == (0x2484e0b4,)
    assert got(0x4d5a34) + half(0x4d5a3c) == 0x74e874 and got(0x4d59ec) + half(0x4d59f0) == 0x74e850
    # BTLINKMAC: readBtLinkMac's buffer, its GOT page and offset
    assert words(0x4d2b30, 1) == (0x8f9080b4,) and slot(-0x7f4c) == 0xa10000 and words(0x4d2b3c, 1) == (0x261088f0,)
    # FOLDER_PLAY: the Folder file click's navigator_to_with_context("playing_page", ...), after its loadSongList.
    def cstr(at): return stock[fileoff(stock, at):stock.index(b'\0', fileoff(stock, at))]
    assert cstr(0x74e874) == b'bluealsa-aplay -D default %s &' and cstr(0x74e850) == b'bluealsa-aplay -D plug:hw:1 %s &'
    assert cstr(got(0x4cf544) + half(0x4cf550)) == b'bluetoothrecv_page'
    assert got(0x533a7c) == stock_syms['navigator_to_with_context'] and got(0x533a48) == stock_syms['loadSongList']
    assert words(0x533a88, 1) == (0x24849e94,) and cstr(got(0x533a74) + half(0x533a88)) == b'playing_page'  # $a0 from -0x7fe0's page
    # Coverflow's covers (coverflow.c touch) and the photo viewer (navigation.c slide_swipe) take the
    # touch on their own view: V2.3's slide_menu steps by its height, not an item and a spacer. Its scroll-done
    # (0x6165f4, through 0x616560) commits round(xoffset @0x88 / h @0xc); its own drag stores
    # xdown (@0x84) on the press and sets xoffset to x - xdown, the finger's px one for one, once it
    # has moved 10 px.
    assert words(0x6165a0, 4) == (0x8c620088, 0x44820000, 0x8e02000c, 0x44820800)
    assert words(0x6167c8, 1) == (0xae020084,) and words(0x616b70, 1) == (0x2842000a,)
    assert words(0x616af0, 3) == (0x8e030084, 0x8e220018, 0x00431023) and words(0x616b14, 1) == (0xae020088,)
    # The payload readies the headphone DAC (radio.c dac_take) through set_outputchannel, whose third
    # argument V1.32's lacks: on the output path it calls mclSetDacPwr(a2 ? 100 : 1) (0x4d78cc), and
    # only 1 powers the DAC on in full, its FPGA loaded (0x4d1a 1, toolsDownFpgafirmware, 0x4d1a 2); V2.3's sends
    # any level as it is while its format word (0xa0f36c) is 0x16 or 0x17 (sltiu; bnez). start_player passes 0 (0x4e4ab8).
    assert words(0x4d78cc, 3) == (0x24040064, 0x16000002, 0x8fbc0010) and words(0x4d78d8, 1) == (0x24040001,)
    assert got(0x4d78dc) == stock_syms['mclSetDacPwr'] and words(0x4e4ab8, 1) == (0x00003025,)
    assert words(0x5d82c4, 6) == (0x2603ffea, 0x2c630002, 0x1460005d, 0x02403025, 0x24030001, 0x1443005b)
    assert words(0x5d82e8, 1) == (0x26854d1a,) and got(0x5d8338) == stock_syms['toolsDownFpgafirmware']
    # Bluetooth absolute volume hooks mclSetVol (navigation.c ringnav_btvol): V2.3 has no
    # mclSetLocalVol or mclSetBtVol, and its mclSetVol issues the DAC's volume ioctl (0xc0044d00)
    # and sends hciplayer {mcl-setvol%d}. set_devicevolume calls it with 0-100 (its clamps); the
    # private routine mclStartPlayer and mcl_tidalStartPlayer call (0x5d6d08) sends 255, 255,
    # which the hook passes to stock. Bluetooth's end stops the player, changes the output and
    # resets the volume before playing again, so the DAC is never left at 100 for the jack.
    assert 'mclSetLocalVol' not in stock_syms and 'mclSetBtVol' not in stock_syms
    assert words(0x5d6ac8, 1) == (0x3c05c004,) and words(0x5d6ad8, 1) == (0x24a54d00,)
    assert compared(0x5d6b1c, 0x5d6b28)[1] == b'{mcl-setvol\\%d}'
    assert got(0x4d7638) == got(0x4d7784) == got(0x5d7048) == stock_syms['mclSetVol']
    # V2.3's Home grid, which the iPod Home (ipod-ui 4.5) replaces: its pages are gone, but its init and refresh still
    # run its builder (pinned in m1plus_ipod.json home.safe_returns, returning with no home_sview). Its builder (0x535c64)
    # lays pdeq_choicemenu's ids six to a page (li $s0, 6), each page a view_create(home_sview, 0, 0,
    # 320, 364) and home_sindicator's max set to the pages; each card (0x53598c) a 154x118 view, two
    # columns from x 6, rows 0, 118 and 236, holding a 66 px image at 44, 20 and a 154x36 label at 0,
    # 92 in label_centerwhitehome_white. A card's click (0x535780) reads atoi(name) as one of 18 ids.
    assert got(0x535d00) == stock_syms['pdeq_choicemenu'] and words(0x535cf0, 1) == (0x24100006,)
    assert compared(0x535ca8, 0x535cb0)[1] == b'home_sview' and compared(0x535cc4, 0x535cd0)[1] == b'home_sindicator'
    assert words(0x535d68, 2) == (0x2402016c, 0x24070140) and got(0x535d40) == stock_syms['view_create']
    assert got(0x535d44) == stock_syms['slide_indicator_set_max']
    assert words(0x5359c0, 1) == (0x24140006,) and words(0x535c10, 1) == (0x2694009a,)  # x 6, + 154 a column
    assert words(0x535a14, 2) == (0x24020076, 0x2407009a) and got(0x535a10) == stock_syms['view_create']
    assert words(0x535c58, 1) == (0x24030076,) and words(0x535c08, 1) == (0x240300ec,)  # rows at 118, 236
    assert words(0x535a8c, 1) == (0x24020042,) and words(0x535a94, 2) == (0x24070042, 0x24060014)
    assert words(0x535aa0, 1) == (0x2405002c,) and got(0x535aa4) == stock_syms['image_create']
    assert words(0x535b80, 1) == (0x24020024,) and words(0x535b88, 2) == (0x2407009a, 0x2406005c)
    assert got(0x535b98) == stock_syms['label_create'] and compared(0x535bb0, 0x535bbc)[1] == b'label_centerwhitehome_white'
    assert words(0x535b60, 1) == (0x2405010c,) and got(0x535790) == stock_syms['atoi@GLIBC_2.0'] and words(0x5357a8, 1) == (0x2c430012,)
    # The grid is rebuilt only from home_page_init and from Home's refresh (0x536458, when
    # homemenu_changeflag is 2), which its to-foreground handler (0x536788, bound to 0x12d) runs:
    # Nothing loaded points to the builder (.pdr, which isn't loaded, describes it).
    def bal(i):
        x = struct.unpack_from('<I', stock, text[1] + i)[0]
        return x >> 16 == 0x0411 and text[2] + i + 4 + 4 * struct.unpack_from('<h', stock, text[1] + i)[0] == 0x535c64
    assert [text[2] + i for i in range(0, text[4], 4) if bal(i)] == [0x5364d0, 0x5369e4]
    loaded = [stock[o:o + f] for _, (t, o, _, _, f, *_) in segments(stock) if t == 1]
    assert stock_syms['home_page_init'] <= 0x5369e4 and not any(struct.pack('<I', 0x535c64) in p for p in loaded)
    assert words(0x536a0c, 1) == (0x2405012d,) and words(0x536840, 1) == (0x27396458,)  # 0x12d; the refresh
    assert words(0x4d775c, 1) == (0x28820065,) and words(0x4d7774, 1) == (0x28a20065,)  # slti 101
    assert words(0x5d704c, 3) == (0x240400ff, 0x0411fe8c, 0x240500ff)  # li $a0, 255; bal mclSetVol; li $a1, 255
    order = [stock_syms[n] for n in ('save_stop_player', 'set_outputchannel', 'set_devicevolume', 'save_start_player')]
    for name, size, times in (('checkBluetoothStatus', 2800, 3), ('switchBluetooth', 412, 1)):
        start = stock_syms[name]
        callees = [got(a) for a in range(start, start + size, 4) if words(a, 1)[0] >> 16 == 0x8f99]  # lw $t9, GOT
        assert [c for c in callees if c in order] == order * times, name
    # Bluetooth keeps its own level (navigation.c BT_VOLUME): on headset_output 2 the volume dialog
    # (on_volume_tsup_fun) steps btsource_volume and saves it as [PLAYSET] BTVOLUME, the jacks' volume
    # as VOLUME. Its refresh (volume_refresh) and the status bar show the output's level.
    volume, bt = stock_syms['volume'], stock_syms['btsource_volume']
    assert got(0x47e978) == got(0x47e0f8) == stock_syms['headset_output'] and words(0x47e990, 1) == words(0x47e100, 1) == (0x24020002,)
    assert got(0x47e99c) == bt and words(0x47e9bc, 1) == (0xae240000,) and got(0x47e9d0) == stock_syms['write_int_config']  # sw $a0, 0($s1)
    assert compared(0x47e9c4, 0x47e9c8)[1] == b'BTVOLUME' and compared(0x47e9cc, 0x47e9dc)[1] == b'PLAYSET'
    assert got(0x47ea50) == volume and compared(0x47ea88, 0x47ea90)[1] == b'VOLUME'
    assert got(0x47e0d4) == volume and got(0x47e10c) == bt and got(0x5469b0) == bt
    # Each of its three saves (up, down, the slider) reads the level back from memory after set_devicevolume, by its
    # own name, so the payload's hook on write_int_config (output_volume.c) holds the level the output has.
    # write_int_config itself is sprintf "%d", then toolsWriteConfig on config.ini, whose result it returns.
    for save in (0x47e9d4, 0x47eb34, 0x47eca0):
        assert got(save - 4) == stock_syms['write_int_config'] and words(save, 1) == (0x8e240000,)  # lw $a0, 0($s1)
    write = M1PLUS_HOOKS['write_int_config'][0]
    assert write == stock_syms['write_int_config'] == 0x4d7298 and got(0x4d7314) == stock_syms['toolsWriteConfig']
    assert words(write, 4) == (0x3c1c0053, 0x279c12b8, 0x0399e021, 0x27bdffb0) and words(0x4d7318, 1) == (0x0320f809,)
    assert compared(0x4d7310, 0x4d731c)[1] == b'/mnt/data/config.ini' and words(0x4d732c, 2) == (0x03e00008, 0x27bd0050)
    # mclSetOutputWay stores the way (0xa0f358) and tells hciplayer. set_outputchannel calls it only for another way and
    # sets no volume: ringnav_output does.
    way, channel = M1PLUS_HOOKS['mclSetOutputWay'][0], stock_syms['set_outputchannel']
    assert way == stock_syms['mclSetOutputWay'] == 0x5d4d14 and words(way, 4) == (0x3c1c0043, 0x279c383c, 0x0399e021, 0x27bdff98)
    assert words(0x5d4d44, 1) == (0xac44f358,) and compared(0x5d4d2c, 0x5d4d3c)[1] == b'{mcl-setoutputway\\%d}'
    loads = [got(a) for a in range(channel, channel + 324, 4) if words(a, 1)[0] >> 16 == 0x8f99]
    assert loads.count(way) == 4 and not {stock_syms['set_devicevolume'], stock_syms['mclSetVol']} & set(loads)
    assert got(0x47e1c8) == stock_syms['progress_bar_set_value'] and got(0x47e308) == stock_syms['slider_set_value']
    # The hold menu is V2.3's sortselect_dialog (navigation.c qm_sortselect_init). V2.3's navigator
    # (0x4d03c0, navigator_to's) runs its init, and when that returns 0 tail-calls dialog_modal for a
    # dialog whose to_modal reads set, by default: V2.3's init sets no property, and the asset has
    # none, so without the hook navigator_to would return only once the menu had closed. The popup is
    # 260 px wide (offsets.inc SORTSELECT_W).
    sortselect = stock_syms['dialog_sortselect_dialog_init']
    assert got(0x4d0500) == sortselect and words(0x4d0514, 2) == (0x1040ffda, 0x8f99b4b4)  # beqz $v0 to the check
    assert got(0x4d0498) == stock_syms['widget_get_prop_bool'] and words(0x4d0494, 1) == (0x24060001,)  # default 1
    assert compared(0x4d0490, 0x4d04a4)[1] == b'to_modal' and got(0x4d04b4) == stock_syms['dialog_modal']
    setters = {stock_syms[n] for n in ('widget_set_prop', 'widget_set_prop_int', 'widget_set_prop_bool') if n in stock_syms}
    assert not setters & {got(a) for a in range(sortselect, sortselect + 720, 4) if words(a, 1)[0] >> 16 == 0x8f99}
    asset = read('rootfs.squashfs', 'release/assets/default/raw/ui/dialog/sortselect_dialog.bin')
    assert b'to_modal' not in asset and b'default(x=c,y=m,w=260,h=360)' in asset
    # HiFi Music's sign-in page sets its Register button (0x74b204) and, with its account page, its title (0x74b20c)
    # from these literals, each read through one addiu off the GOT's 0x750000 page and passed to widget_set_text_utf8
    signup = 0x400000 + stock.index(HIFI_ACCOUNT[0]) + len(b'navbar_signin_style\0')
    assert fileoff(stock, signup) == signup - 0x400000
    assert stock_syms['dialog_userlogin_page_init'] == 0x49bd94 and stock_syms['dialog_userlogout_page_init'] == 0x49c250
    for addiu, literal in ((0x49be44, signup), (0x49bf14, signup + 8), (0x49c3e8, signup + 8)):
        assert words(addiu, 1) == (0x24a50000 | literal & 0xffff,) and words(addiu - 12, 1) == (0x8f858020,)
        assert got(addiu - 12) == (literal + 0x8000) & ~0xffff and got(addiu - 8) == stock_syms['widget_set_text_utf8']
    for old, new in (RTC_WRITE, RTC_READ, LOCK_CLOCK_12H, WIFI_LPS, HIFI_ACCOUNT):  # same-length literals in place
        at = stock.index(old)
        assert stock.count(old) == 1 and len(new) == len(old) and demo[at:at+len(old)] == new, old
        allowed.update(range(at, at+len(old)))
    # Card apps without root: usbmode_exit's line in place (shared_checks has its bytes), read through its one addiu,
    # and Format's addiu pointed at it
    fmt, (ref, addiu) = CARD_MOUNT_M1PLUS
    assert words(ref, 1) == (addiu,) and struct.unpack_from('<I', demo, fileoff(stock, ref))[0] == addiu
    allowed.update(range(fileoff(stock, fmt), fileoff(stock, fmt) + 20))
    site, before, after = FORMAT_MOUNT_M1PLUS
    assert words(site, 1) == (before,) and struct.unpack_from('<I', demo, fileoff(stock, site))[0] == after
    allowed.update(range(fileoff(stock, site), fileoff(stock, site) + 4))
    # A DLNA cover's address (dlna_cover_address): with the library's limit read as each frame's growth, the address ends
    # at the frame's end, past the saved registers, and the frames stay 8-byte aligned. No other code loads parseDmrMetaData.
    for site, before, after in DLNA_COVER_DEMO:
        assert words(site, 1) == (before,) and struct.unpack_from('<I', demo, fileoff(stock, site))[0] == after
        allowed.update(range(fileoff(stock, site), fileoff(stock, site) + 4))
    room = {a: new & 0xffff for a, _, new in DLNA_COVER_DEMO}
    limit = DLNA_COVER_DMR[2] & 0xffff
    for enter, leave, buffer, old in ((0x5066f4, 0x506a98, 0x506728, 0x620), (0x506aa8, 0x506b9c, 0x506bb8, 0x638)):
        assert room[enter] == 0x10000 - room[leave] and room[buffer] == old and room[leave] == old + limit and room[leave] % 8 == 0
    parse = {a for a in range(0x470820, 0x745e30, 4) if words(a, 1)[0] & 0xffe0ffff == 0x8f80f1cc}  # lw reg, -0xe34($gp)
    assert parse == {0x5067e4, 0x506c80} and got(0x5067e4) == stock_syms['parseDmrMetaData']
    # Tidal's API over https alone (TIDAL_HTTP_M1PLUS): each address is loaded for an snprintf of 255 bytes.
    for (address, url), (size, load) in zip(TIDAL_HTTP_M1PLUS, ((0x5166e4, 0x5166fc), (0x519420, 0x519448), (0x51e064, 0x51e098))):
        off, end = fileoff(stock, address), fileoff(stock, address) + len(url) + 6
        assert words(size, 1) == (0x240500ff,) and words(load, 1) == (0x24c60000 | address & 0xffff,)  # li $a1; addiu $a2
        assert stock[off:end] == b'http' + url + bytes(2) and demo[off:end] == b'https' + url + b'\0'
        assert stock[end:end+16] == demo[end:end+16]  # the string after it is stock's
        allowed.update(range(off, end))
    assert stock.count(b'http://api.tidal.com') == len(TIDAL_HTTP_M1PLUS) and b'http://api.tidal.com' not in demo
    off, size = PDR_M1PLUS  # .pdr, past every LOAD segment, ships zeroed
    assert demo[off:off+size] == bytes(size) and any(stock[off:off+size])
    assert all(p[1]+p[4] <= off for _, p in segments(stock) if p[0] == 1)
    allowed.update(range(off, off+size))
    off = fileoff(stock, 0x908e38)  # the list_view layout slot (patch_code)
    assert demo[off:off+4] == struct.pack('<I', ps['ipod_list_layout'])
    allowed.update(range(off, off+4))
    for edit in manifest['compact_code']:  # 4.4's library words (patch_code), each as the manifest lists it
        off = fileoff(stock, int(edit['address'], 16))
        assert struct.unpack_from('<I', stock, off)[0] == int(edit['original'], 16) and struct.unpack_from('<I', demo, off)[0] == int(edit['patched'], 16)
        allowed.update(range(off, off+4))
    # The payload: stock's PT_NOTE and final PT_NULL headers become its two LOAD segments after stock's bytes, the
    # headers between moved up one: the code R/X at BASE, and its state R/W at SCRATCH.
    old_segs, new_segs = segments(stock), segments(demo)
    assert [h for h, _ in old_segs] == [h for h, _ in new_segs]
    assert [p for _, p in old_segs if p[0] not in (0, 4)] == [p for _, p in new_segs[:-2]]
    assert sorted(p[0] for _, p in old_segs if p[0] in (0, 4)) == [0, 4] and old_segs[-1][1][0] == 0
    start = (len(stock) + 65535) & ~65535
    state, data = (start + len(payload) + 65535) & ~65535, (directory/'patch.data').read_bytes()
    # mapped to the payload ELF's end, past __scratch_end: link.ld leaves orphan .bss after .scratch (m1plus.build)
    payload_end = max(v + m for _, (t, _, v, _, _, m, _, _) in segments((directory/'patch.elf').read_bytes()) if t == 1)
    assert payload_end >= ps['__scratch_end']
    assert new_segs[-2][1] == (1, start, BASE, BASE, len(payload), len(payload), 5, 65536)
    assert new_segs[-1][1] == (1, state, SCRATCH, SCRATCH, len(data), payload_end - SCRATCH, 6, 65536)
    assert demo[len(stock):] == bytes(start - len(stock)) + payload + bytes(state - start - len(payload)) + data
    allowed.update(range(next(h for h, p in old_segs if p[0] == 4), new_segs[-1][0] + 32))
    def stray(image):
        changed = set()
        for block in range(0, len(stock), 4096):
            if stock[block:block+4096] != image[block:block+4096]:
                changed.update(i for i in range(block, min(block+4096, len(stock))) if stock[i] != image[i])
        return sorted(changed - allowed)
    assert not stray(demo), f'demo differs from V2.3 outside the audited sites: {[hex(i) for i in stray(demo)[:8]]}'
    damaged = bytearray(demo)  # one changed .text word next to a hook is caught
    damaged[fileoff(stock, M1PLUS_HOOKS['on_wm_keyup_fun'][0]) + 8] ^= 1
    assert stray(damaged), 'The demo audit accepted an unaudited change'
    # rootfs: the same files as V2.3 but for the ones build.py replaces, adds and removes.
    xx = 'release/assets/default/raw/images/xx/'
    added = {xx+n for n in ICONS} | {xx+f'local_{n}.png' for n in ('shuffle', 'scrobble', 'podcasts', 'audiobooks',
                                                                    'longsongs', 'era')} | {
             xx+f'stream_{n}.png' for n in ('radio', 'airplay')} | {HELPER, SCROBBLE_CA, BOOT, Q2MOUNT, S12USBCHARGE, 'etc/q2-pod-license.txt', 'etc/dse-notice.txt'} | ({REMOTE} if manifest['dev'] else set())
    added |= {xx+'bar_back.png'}  # the status bar's back chevron (ipod-ui 4.2)
    added |= {xx+'navbar_search.png'}  # the Library's Search row (2.1.1)
    added |= {xx+'row_stream_config.png'}  # the Q2 Pod page's Streaming rows, at 40 px
    added |= {xx+'stream_app.png'}  # its card apps' rows (addon.c), at 40 px too
    added |= {xx+f'local_{n}.png' for n in ('apps', 'games', 'store')}  # the Library's Apps, Games and App Store rows
    # The Library's Ratings and Most Played row icons; the iPod Home's (ipod-ui 4.5) Carousel card art, pressed too, its
    # arrows, and Split's placeholder.
    added |= {xx+f'{n}.png' for n in ('local_fav', 'local_frequentplay', 'home_left', 'home_right', 'default_album_home')}
    added |= {xx+'default_album_flow.png'}  # Cover Flow's and a card app's missing art (PLACEHOLDER)
    added |= {xx+f'home_card_{row}{s}.png' for row in m1plus_ipod.HOME_CARDS for s in ('', '_down')}  # no Pinned App card, as upstream
    added.add('release/assets/default/raw/ui/' + m1plus_ipod.PLAYING_STOCK)  # Centred Now Playing (4.6)
    added.add('release/assets/default/raw/ui/' + m1plus_ipod.PLAYING_ORIGINAL)  # Centred 1.x (upstream 8a4f0b06)
    replaced = {'release/bin/demo', 'usr/bin/hciplayer', BLUEALSA, BLUEALSA2, BLUEALSA_APLAY, BLUETOOTHD, WATCHDOG, S90PLAY, S11LOGO, TAG_C, TAGLIB, DMR, FONT, DEFAULT_CONFIG, *WEB, *CGIS,
                SD_MOUNT, WIFI_CONNECT, PASSWD, GROUP, THTTPD_CONF} | {
        'release/assets/default/raw/' + p for p in [*('ui/' + q for q in m1plus_ipod.REWRITES), *('styles/' + q for q in M1_AUDIT['styles']),
                                                                      *('images/xx/' + q for q in {**M1_AUDIT['status_icons'], **M1_AUDIT['quiet_icons'], **M1_AUDIT['clear_icons']})]} | {
        raw_ui + p for p in {*changed_ui, *set(M1_PAGES) - chinese}} | {'release/assets/default/raw/strings/en_US.bin'}  # english_ui's pages, relabel's labels
    import thirdparty
    replaced |= {path for entries in thirdparty.INSTALL.values() for path in entries}  # the rebuilt components
    logo = xx+'logo.jpg'
    with tempfile.TemporaryDirectory(prefix='m1-rootfs-') as tmp:
        trees = {}
        for image in ('stock.squashfs', 'rootfs.squashfs'):
            run('unsquashfs', '-q', '-no-xattrs', '-d', f'{tmp}/{image}', directory/image)
            files = trees[image] = {}
            for root, dirs, names in os.walk(f'{tmp}/{image}'):
                for name in dirs + names:
                    path = os.path.join(root, name)
                    files[os.path.relpath(path, f'{tmp}/{image}')] = path
        old, new = trees['stock.squashfs'], trees['rootfs.squashfs']
        # An unprivileged extraction can clear setuid. Read the modes in the images.
        for image, mode in (('stock.squashfs', '-rwsr-xr-x'), ('rootfs.squashfs', '-rwxr-xr-x')):
            listing = run('unsquashfs', '-lls', directory/image, 'bin/busybox')
            assert [line.split()[0] for line in listing.splitlines() if line.endswith(' squashfs-root/bin/busybox')] == [mode]
        # No V2.3 page holds a slide_menu (V1.32's Home and settings menus did): the payload's
        # Coverflow and photo viewer are the M1's only ones, so the Q2's next and previous on other
        # slide menus have nothing to act on (test/m1plus/patch.py, Q2 only).
        pages = [p for p in old if '/raw/ui/' in p and p.endswith('.bin')]
        assert len(pages) > 100 and not [p for p in pages if b'slide_menu' in pathlib.Path(old[p]).read_bytes()]
        removed = {p for p in STOCK_EQ + OBSOLETE if p in old}
        assert set(new) == (set(old) - removed) | added, (set(new) ^ ((set(old) - removed) | added))
        differ = {p for p in set(old) & set(new) if os.path.isfile(old[p]) and not os.path.islink(old[p])
                  and not filecmp.cmp(old[p], new[p], shallow=False)}
        assert differ - {logo} == replaced, differ ^ replaced
        # The Carousel's card art (ipod-ui 4.5): each role's V2.3 Home card art at CARD_ART, pressed too; the Shortcut's
        # its own (Phase 4.5 fixes, item 3: not Favorites' heart, whatever the Shortcut's target).
        card = lambda n: pathlib.Path(new[xx+f'home_card_{n}.png']).read_bytes()
        art_of = lambda n: m1ipod.sized_art(pathlib.Path(old[xx+n]).read_bytes(), m1plus_ipod.CARD_ART)
        assert set(m1plus_ipod.HOME_CARDS) == {*m1plus_ipod.HOME_CARD_ART, 'rockbox'}
        for s in ('', '_down'):
            for row, art in m1plus_ipod.HOME_CARD_ART.items():
                assert card(row+s) == art_of(f'{art}{s}.png'), row+s
            assert card('rockbox'+s) == m1plus_ipod.home_card_shortcut(down=bool(s))
            assert all(m1ipod.png_header(card(row+s)) == (m1plus_ipod.CARD_ART,)*2 + (8, 6) for row in m1plus_ipod.HOME_CARDS)
        assert card('rockbox') != card('rockbox_down') and card('rockbox') != art_of('fav.png')
        flow = pathlib.Path(new[xx+'default_album_flow.png']).read_bytes()  # decoded 1:1 by Cover Flow
        assert flow == m1ipod.sized_art((ROOT/'assets/icons/default_album_home.png').read_bytes(), 160)
        assert m1ipod.png_header(flow) == (160, 160, 8, 6)
        logo_new = pathlib.Path(new[logo]).read_bytes()
        assert sha(logo_new) == manifest['logo_sha256'] and (logo not in differ) == (manifest['logo_source'] == 'stock')
        # The boot hook's assumptions about V2.3: the card script announces a mounted card, and
        # q2boot's Play/Pause (KEY_PLAYPAUSE) is on the "md-gpio-keys" device.
        stock_file = lambda rel: pathlib.Path(old[rel]).read_bytes()
        assert re.search(rb'^\s*touch +/tmp/mmc_add$', stock_file('etc/mdev/add_removesd.sh'), re.M)
        # mount_check's stock lines, which SD_MOUNT_HOOK goes before, are V2.3's
        assert b'\tntfs-3g /dev/$MDEV /mnt/mmc\n\tif [ $? -ne 0 ];then\n\t\tmount /dev/$MDEV /mnt/mmc\n\tfi\n' in stock_file(SD_MOUNT)
        assert re.search(rb'mmcblk\[0-9\]p\[0-9\] .* /etc/mdev/add_removesd\.sh', stock_file('etc/mdev.conf'))
        assert re.search(rb'^echo gpio="\w+" key_code=164 tag="KEY_PLAYPAUSE"', stock_file('module_driver/keyboard_gpio_add.sh'), re.M)
        assert b'md-gpio-keys\0' in stock_file('module_driver/keyboard_gpio_add.ko')
        assert b'sh keyboard_gpio_add.sh' in stock_file('module_driver/driver_default_init_script.sh')

def mount_check():
    """q2mount (build.py Q2MOUNT_SH) and the mdev script's line before stock's under the host sh, ntfs-3g and mount
    stand-ins on PATH: the card for APP_UID, else as stock mounts it, and a failure that leaves stock's lines to run."""
    import os, subprocess, tempfile, pathlib
    from build import Q2MOUNT_SH, SD_MOUNT_HOOK, APP_UID
    with tempfile.TemporaryDirectory(prefix='q2-mount-') as tmp:
        tmp = pathlib.Path(tmp)
        (tmp/'bin').mkdir()
        log = tmp/'log'
        for name, takes in (('ntfs-3g', '$NTFS'), ('mount', '$FAT')):  # the card's kind; OPT=0: the driver refuses -o
            (tmp/'bin'/name).write_text(f'#!/bin/sh\necho "{name} $*" >> {log}\n[ "$1" = -o ] && [ "$OPT" = 0 ] && exit 1\n[ "{takes}" = 1 ]\n')
            (tmp/'bin'/name).chmod(0o755)
        (tmp/'q2mount').write_bytes(Q2MOUNT_SH)
        (tmp/'q2mount').chmod(0o755)
        def mounted(script, **card):
            log.write_text('')
            env = {**os.environ, 'PATH': f'{tmp}/bin:{os.environ["PATH"]}', 'NTFS': '0', 'FAT': '0', 'OPT': '1', **card}
            status = subprocess.run(['sh', '-c', script], env=env).returncode
            return status, log.read_text().splitlines()
        o, dev = f'-o uid={APP_UID},gid={APP_UID}', '/dev/mmcblk0p1'
        q2mount = f'{tmp}/q2mount {dev}'
        assert mounted(q2mount, NTFS='1') == (0, [f'ntfs-3g {o} {dev} /mnt/mmc'])
        assert mounted(q2mount, NTFS='1', OPT='0') == (0, [f'ntfs-3g {o} {dev} /mnt/mmc', f'ntfs-3g {dev} /mnt/mmc'])
        assert mounted(q2mount, FAT='1') == (0, [f'ntfs-3g {o} {dev} /mnt/mmc', f'ntfs-3g {dev} /mnt/mmc', f'mount {o} {dev} /mnt/mmc'])
        assert mounted(q2mount, FAT='1', OPT='0')[1][-2:] == [f'mount {o} {dev} /mnt/mmc', f'mount {dev} /mnt/mmc']
        status, tried = mounted(q2mount)  # nothing mounts: nonzero, so stock's own lines run after it
        assert status and len(tried) == 4
        # The mdev script's add: q2mount, then stock's ntfs-3g and mount only if it failed, its $? the ntfs-3g's
        stock = '\tntfs-3g /dev/$MDEV /mnt/mmc\n\tif [ $? -ne 0 ];then\n\t\tmount /dev/$MDEV /mnt/mmc\n\tfi\n'
        hooked = 'MDEV=mmcblk0p1\n' + stock.replace(*(h.decode() for h in SD_MOUNT_HOOK)).replace('/usr/bin/q2mount', f'{tmp}/q2mount')
        assert mounted(hooked, FAT='1')[1] == mounted(q2mount, FAT='1')[1]  # q2mount mounted it: stock's lines don't run
        (tmp/'q2mount').write_text('#!/bin/sh\nexit 1\n')  # one that can't mount: stock's lines, as before
        assert mounted(hooked, FAT='1')[1] == [f'ntfs-3g {dev} /mnt/mmc', f'mount {dev} /mnt/mmc']
    print('Card mount: for the card apps\' uid, else as stock mounts it, and stock\'s own lines after a failed q2mount, passed.')
mount_check()

def validate_assets(directory):
    import functools, json, re, struct, subprocess
    from build import sha, run, fileoff, symbols, BLUEALSA, GRADIENT_LEAF, WM_PAINT_LEAF, QUEUE_LEAF, HELPER, HELPER_LIKE, BOOT, BOOT_HOOK, REMOTE, REMOTE_HOOK, LOG_HOOK, WHEEL_LOG_HOOK, S90PLAY, S11LOGO, LOGO_HOOK, LOGO_LIGHT, BLUEALSA2, BT_KEEPALIVE, BLUETOOTHD, BT_GRACE, RTC_WRITE, RTC_READ, WIFI_LPS, HOOKS, WATCHDOG, WATCHDOG_SLEEP, DROP_CACHES, STREAM_POLL_CALLS, CARD_UMOUNTS, TIDAL_URL_COPY, DARK_POLLS, WHEEL_TS_READ, PDR
    from ipod import (ART_PLACEHOLDERS, sized_art, AUDIT, TOOLBAR_SWITCHES, BOTTOM, CONFIRM, VOLUME, BIGCOVER, BC_ART, BC_TITLE_PAD, QUICK_SETTINGS, QS_TOP, QS_LABEL_GAP, QS_LABEL_H,
                      QS_LABEL_W, QS_ROW_GAP, QS_PITCH, QS_BAR, QS_TOUCH, QS_EDGE, QS_SUN, HOME_LABEL_END, HOME_LIST_W, HOME_TEXT_X, HOME_TOP, PITCH, ARTIST_PAGE, HOME_OURS, HOME_PAGE, HOME_ROWS, NAVBAR_ONLY, PLAYING_PAGE, SET_ROW, SET_ROWS, SET_TOP, UI_ASSETS,
                      NP_BAR, NP_TOUCH, NP_MARGIN, NP_POS_X, NP_TOP, STATUS_BAR, STATUS_HIDDEN, STATUS_LEFT, STATUS_MARGIN, STATUS_RIGHT, CLOCK_MIN, CLOCK_TEXT, corner_inset, corner_x,
                      STATUS_ICONS, status_icon, QUIET_ICONS, quiet_icon, SET_ICON, SET_STOCK_ICON, SETTINGS_ICONS, SETTINGS_SLIDERS, decode, slider_plain, imagemagick, inc, png_header, settings_icon, walk,
                      patch_asset, patch_code, patch_style, style_props, SLIDE, SET0, STOCK_ROWS, status_metrics, CLASSIC_LIGHT_FONT_SRC, NP_IPOD_TIME_WS)
    from build import source_sha256
    manifest = json.loads((directory/'manifest.json').read_text())
    assert manifest['source_sha256'] == source_sha256(), f'{directory} was built from other sources; rebuild into a fresh directory'
    stock = (directory/'stock-demo').read_bytes()
    demo = (directory/'demo').read_bytes()
    def read(image, rel):
        return subprocess.check_output(['unsquashfs', '-cat', str(directory/image), rel])
    shared_checks(directory, manifest, stock, demo, read)
    if manifest.get('model') == 'Shanling M1 Plus':
        m1plus_checks(directory, manifest, stock, demo, read)
        print(f'M1 Plus: hook jumps, demo diff, rootfs file parity and boot scripts passed.')
        return
    # A widget's style, as stock's widget_update_style passes it to the style's notify: lw $4, W_ASTYLE($16).
    astyle = inc('W_ASTYLE')
    off = fileoff(stock, 0x675788)
    assert int.from_bytes(stock[off:off+4], 'little') == 0x8e040000 | astyle
    # .pdr (build.py PDR), past every LOAD segment, ships zeroed.
    assert demo[PDR[0]:PDR[0]+PDR[1]] == bytes(PDR[1]) and any(stock[PDR[0]:PDR[0]+PDR[1]])
    # The slide hint names a stock animator and gives it a duration (a missing one means stock's 500 ms).
    assert re.fullmatch(r'htranslate\(duration=\d+\)', SLIDE) and b'\0htranslate\0' in stock
    # The animated lookup pages need synchronous unwind.
    for address, slot in ((0x4a8044, 0x468), (0x4af9ac, 0x468), (0x53badc, 0x420)):
        off = fileoff(stock, address)
        want = struct.pack('<III', 0x8f99a91c, 0x0320f809, 0x8fa40000 | slot)
        assert demo[off:off+12] == want
    # Every hook and leaf jumps to its payload function (build.py pins the leaves' words): the
    # leaves are window_manager_paint (card games), style_get_gradient and main_loop_queue_event.
    for address, name in [*(h[:2] for h in HOOKS.values()), WM_PAINT_LEAF[1:3], GRADIENT_LEAF[1:3], QUEUE_LEAF[1:3]]:
        off = fileoff(stock, address)
        assert demo[off:off+8] == j(symbols(directory/'patch.elf')[name]).to_bytes(4, 'little') + bytes(4)
    changed = manifest['changed_assets']
    xx = 'release/assets/default/raw/images/xx/'
    STOCK_NAMED_ICONS = ('menu_coverflow.png', 'menu_coverflowdown.png')
    # Stock's other executables and libraries ship their .pdr zeroed too (build.py zero_pdr), each otherwise stock's;
    # hciplayer's, patched, too.
    from build import zero_pdr
    from build import BLUEALSA_APLAY, patch_bt_receive
    for rel in ('usr/bin/shairport', 'release/bin/libawtk.so', 'usr/lib/libasound.so.2.0.0'):
        old = read('stock.squashfs', rel)
        assert read('rootfs.squashfs', rel) == zero_pdr(old, rel) != old, rel
    player = read('rootfs.squashfs', 'usr/bin/hciplayer')
    assert zero_pdr(player, 'hciplayer') == player
    assert read('rootfs.squashfs', 'etc/q2-pod-license.txt') == (ROOT/'LICENSE').read_bytes()
    assert read('rootfs.squashfs', 'etc/dse-notice.txt') == (ROOT/'assets/surround/dse-notice.txt').read_bytes()
    # Every stock UI asset with Chinese text is given in English (english_ui), the edited ones after their edit.
    from build import CJK, english_ui
    ui = 'release/assets/default/raw/ui/'
    chinese = {l.removeprefix('squashfs-root/'+ui) for l in run('unsquashfs', '-l', directory/'stock.squashfs').splitlines()
               if l.startswith('squashfs-root/'+ui) and l.endswith('.bin') and l.removeprefix('squashfs-root/') not in STOCK_EQ + STOCK_PAGES}
    chinese = {rel for rel in chinese if CJK.search(read('stock.squashfs', ui+rel).decode('utf-8', 'replace'))}
    assert chinese and {'testmode/test_key.bin', 'kb_default_t9.bin', 'dialog/search_dialog.bin'} <= chinese
    # language.c renames the capitals' first page:lower, which must be their one case key, the arrow (t9_layout), in
    # both keyboards: kb_default_t9.bin has T9_PAGES' pages alone, kb_kana.bin (a Japanese pack's) is its tree and
    # root name with the kana pages after them
    from build import KANA_UI, KEYBOARDS, T9_KANA, T9_PAGES
    stock_keyboard = read('stock.squashfs', ui+'kb_default_t9.bin')
    for name in KEYBOARDS:
        assert read('rootfs.squashfs', ui+name) == english_ui(name, stock_keyboard), name
    t9, kana = (decode(read('rootfs.squashfs', ui+rel)) for rel in ('kb_default_t9.bin', KANA_UI))
    assert [page[2]['name'] for page in t9[3][1][3]] == list(T9_PAGES)
    assert [page[2]['name'] for page in kana[3][1][3][len(T9_PAGES):]] == list(T9_KANA)
    kana[3][1][3][len(T9_PAGES):] = []
    assert kana == t9
    upper = next(n for n in walk(t9) if n[2].get('name') == 'upper')
    assert [n[2].get('style:normal:bg_image') for n in walk(upper) if n[2].get('name') == 'page:lower'] == ['keyboard_upper']
    patched_ui = set(UI_ASSETS)
    assert set(changed) == {ui+p for p in patched_ui | set(STOCK_ROWS) | chinese} | {
        'release/assets/default/raw/styles/'+p for p in AUDIT['styles']} | {
        xx+n for n in SETTINGS_ICONS | QUIET_ICONS | STATUS_ICONS | ART_PLACEHOLDERS} | {'release/assets/default/raw/strings/en_US.bin', FONT, TAG_C, TAGLIB, *WEB} | {
        'usr/share/web/cgi-bin/%s.cgi' % n for n in ('create', 'delete', 'list', 'download', 'upload')} | {
        xx+n for n in STOCK_NAMED_ICONS}
    master = (ROOT/'assets/icons/default_album_home.png').read_bytes()
    for name, size in ART_PLACEHOLDERS.items():
        old, new = read('stock.squashfs', xx+name), read('rootfs.squashfs', xx+name)
        assert png_header(new)[:2] == (size, size), name
        assert new == sized_art(master, size), name
        assert changed[xx+name] == dict(original_sha256=sha(old), sha256=sha(new))
        # transparent corners, not black, over a selected row
        assert imagemagick('png:-', '-format', '%[fx:p{0,0}.a]', 'info:', data=new) == b'0', name
    games = read('rootfs.squashfs', xx+'local_games.png')
    assert games == (ROOT/'assets/icons/local_games.png').read_bytes()
    assert png_header(games) == (52, 52, 8, 6)
    assert imagemagick('png:-', '-format', '%[fx:p{0,0}.a]', 'info:', data=games) == b'0'
    # Library's Apps and App Store rows: the card app's 52 px square disc, stock's System Update icon
    assert read('rootfs.squashfs', xx+'local_apps.png') == (ROOT/'assets/icons/stream_app.png').read_bytes()
    assert read('rootfs.squashfs', xx+'local_store.png') == read('stock.squashfs', xx+'system_update.png')
    # The Store ships the credits. Check the published sheet's fallback and every listed square.
    art = ROOT/'assets/icons'
    assert read('rootfs.squashfs', xx+'store-NOTICE.txt') == (art/'store-NOTICE.txt').read_bytes()
    count = len((art/'store.list').read_bytes().splitlines())  # one per repo, plus the fallback in place of the digest
    visible = imagemagick('png:-', '-crop', '40x40', '-alpha', 'extract', '-format', '%[fx:maxima] ', 'info:', data=(art/'store.png').read_bytes())
    assert visible.split()[:count] == [b'1'] * count
    # Now Playing's heart: the rating fill (ratings.c) cuts play_fav's rows FAV_HEART_TOP for FAV_HEART_ROWS
    heart = imagemagick('png:-', '-format', '%@', 'info:', data=read('rootfs.squashfs', xx+'play_fav.png'))
    rows = {k: int(re.search(rf'#define {k} (\d+)', (ROOT/'patch/ratings.c').read_text())[1]) for k in ('FAV_HEART_TOP', 'FAV_HEART_ROWS')}
    assert re.fullmatch(rb'\d+x(\d+)\+\d+\+(\d+)', heart).groups() == (b'%d' % rows['FAV_HEART_ROWS'], b'%d' % rows['FAV_HEART_TOP']), heart
    flow = read('rootfs.squashfs', xx+'default_album_flow.png')
    assert flow == sized_art(master, 160) and png_header(flow) == (160, 160, 8, 6)
    assert read('rootfs.squashfs', xx+'default_album_home.png') == master
    # Home: Carousel's cards in their own colours, stock's untouched, Coverflow's and the Shortcut's added.
    for name in ICONS:
        assert read('rootfs.squashfs', xx+name) == (ROOT/'assets/icons'/name).read_bytes(), name
    for name in STOCK_NAMED_ICONS:  # stock V1.39's Album Wall card icons have Cover Flow's names: ours take their place
        assert name in ICONS and changed[xx+name] == dict(original_sha256=sha(read('stock.squashfs', xx+name)), sha256=sha((ROOT/'assets/icons'/name).read_bytes()))
    from build import DAC_LOADER, DAC_NO_BOOST
    taglib_old, taglib_new = read('stock.squashfs', TAGLIB), read('rootfs.squashfs', TAGLIB)
    assert taglib_new == patch_id3_frames(taglib_old)
    assert changed[TAGLIB] == dict(original_sha256=sha(taglib_old), sha256=sha(taglib_new))
    for path in WEB:  # Wi-Fi transfer's page: English, folder uploads
        old, new = read('stock.squashfs', path), read('rootfs.squashfs', path)
        assert new == patch_web(path, old)
        if path.endswith('/jquery.fileupload.js'):
            assert re.search(rb'\bfile,\s*file\.uploadName \|\| file\.name\s*\);', new)  # raw filename in FormData.append
        assert changed[path] == dict(original_sha256=sha(old), sha256=sha(new))
    q2cgi = (ROOT/'assets/web/q2cgi').read_bytes()  # the safe file-manager CGI replaces all five stock CGIs
    for n in ('create', 'delete', 'list', 'download', 'upload'):
        path = 'usr/share/web/cgi-bin/%s.cgi' % n
        old, new = read('stock.squashfs', path), read('rootfs.squashfs', path)
        assert new == q2cgi
        assert changed[path] == dict(original_sha256=sha(old), sha256=sha(q2cgi))
    import tempfile
    with tempfile.NamedTemporaryFile(suffix='.ttf') as font:
        font.write(read('stock.squashfs','release/assets/default/raw/fonts/default.ttf')); font.flush()
        for text,size,room in [('Q2',16,28),('12:59 PM',16,CLOCK_TEXT),('100%',inc('BATT_PCT_PX'),inc('BATT_PCT_W'))]:
            rendered=imagemagick('-font',font.name,'-pointsize',str(size),'label:'+text,'png:-',data=b'')
            assert png_header(rendered)[0]-1<=room,(text,size,room,png_header(rendered))
    # Now Playing's queue reads "Queue", Idle "Power" and standby/shutdown "Standby" (LABELS); the table's later offsets move with them and nothing else changes.
    strings = 'release/assets/default/raw/strings/en_US.bin'
    old, new = read('stock.squashfs', strings), read('rootfs.squashfs', strings)
    assert new == relabel(old)
    n = 2 * struct.unpack_from('<H', new, 2)[0]
    table = dict(zip(*[iter(new[o:new.index(b'\0', o)] for o in struct.unpack_from(f'<{n}I', new, 4))] * 2))
    assert [table[k] for k, _, _ in LABELS] == [v for _, _, v in LABELS] and table[b'powerm_sleep'] == b'Sleep Timer'
    # Settings icons: the audited 52px artwork, packaged as SET_ICON RGBA with the same transparency
    # and, on a plain background, the same average colour. Minimal greys them
    # as they load (theme_images.c ringnav_image_add: every disc MINIMAL_CHEVRON, glyphs white).
    def mean(png, bg):
        cmd = ['png:-', '-background', bg, '-flatten', '-format', '%[fx:mean.r],%[fx:mean.g],%[fx:mean.b]', 'info:']
        return [float(v) for v in imagemagick(*cmd, data=png).split(b',')]
    for name, digest in SETTINGS_ICONS.items():
        old, new = read('stock.squashfs', xx+name), read('rootfs.squashfs', xx+name)
        assert sha(old) == digest and png_header(old) == (SET_STOCK_ICON, SET_STOCK_ICON, 8, 6), name
        assert changed[xx+name] == dict(original_sha256=digest, sha256=sha(new)) and new == settings_icon(name, old), name
        assert png_header(new) == (SET_ICON, SET_ICON, 8, 6), name
        try: settings_icon(name, old[:-1] + b'x')
        except ValueError: pass
        else: raise AssertionError(f'{name}: accepted a changed icon')
        for bg in ('#000000', '#6e6e6e'):  # the list, and Classic's Graphite selection bar
            assert max(abs(a - b) for a, b in zip(mean(old, bg), mean(new, bg))) < 0.02, (name, bg)
        px = bytearray(imagemagick('png:-', '-depth', '8', 'rgba:-', data=new))
        sat = lambda i: max(px[i:i+3]) - min(px[i:i+3])
        disc = max([1] + [sat(i) for i in range(0, len(px), 4)])
        assert disc > 100, name  # a coloured disc to grey
        for i in range(0, len(px), 4): px[i:i+3] = bytes([255 - (255 - 0x77)*min(sat(i), disc)//disc])*3
        runtime = imagemagick('-size', f'{SET_ICON}x{SET_ICON}', '-depth', '8', 'rgba:-', '-define', 'png:color-type=6', 'png:-', data=bytes(px))
        values = mean(runtime, '#000000')  # Minimal's black list: neutral grey
        assert max(values) - min(values) < 0.001, name
    # Classic's bold ships, cut to what BOLD_RANGES lists
    from build import BOLD_TTF, CLASSIC_LIGHT_TTF, CLASSIC_LIGHT_NOTICE, FONT_NOTICES, bold_font, subset_font
    assert read('rootfs.squashfs', BOLD_TTF) == bold_font()[0]
    assert read('rootfs.squashfs', CLASSIC_LIGHT_TTF) == subset_font(ROOT/'assets/fonts/texgyreheros-bold.otf', 'Q2 Pod Classic Light', 'CLASSIC_LIGHT_RANGES', CLASSIC_LIGHT_NOTICE)[0]
    for name in FONT_NOTICES:
        assert read('rootfs.squashfs', 'release/assets/default/raw/fonts/' + name) == (ROOT/'assets/fonts'/name).read_bytes()
    # Centred Now Playing's page is English, as the iPod page is (english_ui)
    from build import CJK
    from ipod import PLAYING_STOCK
    stock_page = decode(read('rootfs.squashfs', 'release/assets/default/raw/ui/' + PLAYING_STOCK))
    assert not any(CJK.search(n[2].get('text', '')) for n in walk(stock_page))
    # its lyrics page follows the page's size, for full-screen lyrics (np_lyrics.c np_full)
    named = {n[2].get('name'): n[2] for n in walk(stock_page)}
    from ipod import NP_CENT_ART_Y, NP_CENT_SLIDE_H
    assert named['view_lrc']['self_layout'] == f'default(x=0,y={NP_CENT_ART_Y},w=100%,h=-20)'
    assert named['label_lyricmsg']['self_layout'] == f'default(x=0,y={(NP_CENT_SLIDE_H - 28) // 2},w=100%,h=28)'
    assert named['playing_page']['fullscreen'] == 'true'  # no status bar over it
    # Curly quotes draw the straight glyphs, ♡ takes ♥'s box and advance, and the letters stock lacks are
    # added (font_letters); other tables keep their stock bytes (head: its checksum), but for the added
    # glyphs' counts in hhea and maxp, and post, which keeps no names.
    from build import QUOTES, STOCK_LETTERS, font_quotes, font_letters, cut_font, cjk_keep, in_cjk, string_chars
    from fontTools.ttLib import TTFont
    # new is the font before the CJK cut (the glyph ids are stock's, plus the added ones); the cut is checked below
    stock_font = read('stock.squashfs', FONT)
    post = font_letters(font_quotes(stock_font))
    old, new = TTFont(io.BytesIO(stock_font)), TTFont(io.BytesIO(post))
    assert all(new.getGlyphID(new.getBestCmap()[c]) == old.getGlyphID(old.getBestCmap()[q]) for c, q in QUOTES.items())
    full, empty = (new.getBestCmap()[c] for c in (0x2665, 0x2661))
    g = new['glyf']
    assert new['hmtx'][empty] == new['hmtx'][full] == (old['hmtx'][old.getBestCmap()[0x2665]][0] + 32, g[full].xMin)
    assert abs(g[empty].xMin - g[full].xMin) <= 1 and abs(g[empty].xMax - g[full].xMax) <= 1
    assert abs(g[empty].yMin - g[full].yMin) <= 1 and abs(g[empty].yMax - g[full].yMax) <= 1
    letters = [u for lo, hi in STOCK_LETTERS for u in range(lo, hi + 1) if u not in old.getBestCmap()]
    assert len(letters) == 98 and set(map(ord, 'ȘșȚț')) <= set(letters)
    assert all(new['glyf'][new.getBestCmap()[u]].isComposite() for u in letters)
    assert new['maxp'].numGlyphs == old['maxp'].numGlyphs + len(letters)
    assert not any(hasattr(p, 'transform') for u in letters for p in new['glyf'][new.getBestCmap()[u]].components)
    assert all(new.reader[t] == old.reader[t] for t in old.reader.keys() if t not in ('cmap', 'head', 'glyf', 'loca', 'hmtx', 'hhea', 'maxp', 'post'))
    for t, grown in (('hhea', {'numberOfHMetrics'}), ('maxp', {'numGlyphs', 'maxComponentDepth', 'maxComponentElements', 'maxCompositeContours', 'maxCompositePoints'})):
        assert {k: v for k, v in vars(new[t]).items() if k not in grown} == {k: v for k, v in vars(old[t]).items() if k not in grown}
    # post 3.0: no glyph names, which stb_truetype never reads; stock's mapped glyphs keep their ids, the added ones follow
    assert new['post'].formatType == 3 and all(new.getGlyphID(new.getBestCmap()[u]) == old.getGlyphID(name)
                                               for u, name in old.getBestCmap().items() if u not in QUOTES)
    assert all(new.getGlyphID(new.getBestCmap()[u]) >= old['maxp'].numGlyphs for u in letters)
    # default.ttf is that font cut to the CJK characters cjk_keep keeps, and cjk.ttf the blocks' characters in full, both
    # with the name table whole; the build's CJK_DROPPED bitmap is checked where build.py makes it
    strings = set()
    for line in run('unsquashfs', '-l', directory/'stock.squashfs').splitlines():
        found = re.search(r'/raw/strings/(.+\.bin)$', line)
        if found: strings |= string_chars(read('stock.squashfs', 'release/assets/default/raw/strings/' + found.group(1)))
    assert read('rootfs.squashfs', FONT) == cut_font(post, cjk_keep(strings))
    assert (directory/'cjk.ttf').read_bytes() == cut_font(post, in_cjk)
    # Include every excluded UI screen and saved-preference defaults in byte parity checks.
    paths = [l.removeprefix('squashfs-root/') for l in run('unsquashfs', '-l', directory/'stock.squashfs').splitlines()
             if ('/raw/ui/' in l or '/raw/styles/' in l) and l.endswith('.bin') or l.endswith('/config.ini')]
    names = set(run('unsquashfs', '-l', directory/'rootfs.squashfs').splitlines())
    stock_names = set(run('unsquashfs', '-l', directory/'stock.squashfs').splitlines())
    # Light Mode's splash ships with the default logo only (build.py LOGO_HOOK)
    light = (ROOT/'assets/boot-logo-light.jpg').read_bytes()
    default = manifest['logo_sha256'] == sha((ROOT/'assets/boot-logo.jpg').read_bytes())
    assert ('squashfs-root/'+LOGO_LIGHT in names) == default and (not default or read('rootfs.squashfs', LOGO_LIGHT) == light)
    # Album Wall, the spectrum and the VU meter: their pages and images are gone, and no page that ships names what opened them
    assert not {'squashfs-root/'+rel for rel in STOCK_PAGES} & names and {'squashfs-root/'+rel for rel in STOCK_PAGES} <= stock_names
    for rel in (n.removeprefix('squashfs-root/') for n in names if '/raw/ui/' in n and n.endswith('.bin')):
        assert not re.search(rb'img_spectrum|img_vu|img_coverflow|label_coverflow', read('rootfs.squashfs', rel)), rel
    # The carousel's images stay (and its arrows); the Coverflow and Shortcut cards' are added.
    assert {'squashfs-root/release/assets/default/raw/images/xx/'+n for n in ICONS + ['menu_music.png', 'menu_left.png', 'menu_right.png']} <= names
    # Colours the firmware will paint (inline style props, else the theme entry for the widget's style):
    # no screen may gain a light background or border, or dark text, that stock did not already paint.
    def palette(path):
        return {(w, s, p): v.hex() for w, s, state, p, _, v in style_props(read(path, 'release/assets/default/raw/styles/default.bin'))
                if state == 'normal' and p in ('bg_color', 'border_color', 'text_color')}
    themes = palette('stock.squashfs'), palette('rootfs.squashfs')
    def painted(root, theme):
        out = set()
        for kind, _, props, _ in walk(root):
            style = props.get('style', 'default')
            for p in ('bg_color', 'border_color', 'text_color'):
                v = props.get('style:normal:'+p, '').lstrip('#').lower() or theme.get((kind, style, p))
                if v: out.add((kind, props.get('name', ''), p, v if len(v) == 8 else v+'ff'))
        return out
    def luma(v): return sum(k*int(v[i:i+2], 16) for k, i in ((0.2126, 0), (0.7152, 2), (0.0722, 4))) / 255
    def jarring(c):
        kind, _, p, v = c
        if int(v[6:], 16) <= 0x40: return False
        return luma(v) < 0.25 if p == 'text_color' else luma(v) > 0.35 and kind != 'image'
    # iPod: text and icons must clear the glass's rounded corners (ipod.CORNER_R); backgrounds,
    # bars and full-bleed art may reach into them. Content is a label's font-high band, an image drawn centred at its
    # size, a slider's bar, else the widget; the window clips it, and row layouts place their children.
    # List rows scroll, so only fixed widgets are checked.
    fonts = {(w, s): int.from_bytes(v, 'little') for w, s, state, p, _, v in style_props(
        read('rootfs.squashfs', 'release/assets/default/raw/styles/default.bin')) if state == 'normal' and p == 'font_size'}
    @functools.cache
    def image_size(name):
        try: return struct.unpack('>II', read('rootfs.squashfs', f'release/assets/default/raw/images/xx/{name}.png')[16:24])
        except subprocess.CalledProcessError: return None
    def content(kind, props, x, y, w, h):
        if kind in ('label', 'hscroll_label'):
            size = int(props.get('style:normal:font_size') or fonts.get((kind, props.get('style', 'default')), 18))
            return x, y if props.get('style:normal:text_align_v') == 'top' else y + (h - size) // 2, w, size
        if kind == 'slider':
            bar = int(props.get('bar_size', h))
            return x, y + (h - bar) // 2, w, bar
        if kind == 'progress_bar': return x, y, w, h
        name = props.get('image') or props.get('style:normal:bg_image')
        if kind not in ('image', 'gif', 'image_animation') or not name: return None
        draw = props.get('draw_type') if 'image' in props else props.get('style:normal:bg_image_draw_type', 'center')
        if draw == 'fill': return None  # full-bleed art, like a background: the glass rounds its corners
        size = image_size(name) if draw == 'center' else None
        return (x + (w - size[0]) // 2, y + (h - size[1]) // 2, *size) if size else (x, y, w, h)
    def corners(short, n, x0, y0, window, slot=None):
        kind, (x, y, w, h), props, children = n
        if props.get('visible') == 'false' or kind in ('list_item', 'table_row'): return  # hidden, or rows that scroll
        x, y, w, h = slot or (x, y, w, h)
        if at := re.match(r'default\(x=(-?\d+),y=(-?\d+),', props.get('self_layout', '')):
            x, y = int(at[1]), int(at[2])
        x, y = x0 + x, y0 + y
        if box := content(kind, props, x, y, w, h):
            bx, by, bw, bh = box
            top, bottom = max(by, window[0]), min(by + bh, window[1])
            inset = max(corner_inset(top), corner_inset(bottom))
            assert bx + bw <= 0 or bx >= 375 or top >= bottom or inset <= bx and min(bx + bw, 375) <= 375 - inset, (
                short, props.get('name'), box, inset)
        slots, row = {}, re.fullmatch(r'default\(r=1,c=0,(a=right,)?xm=(\d+),s=(\d+)\)', props.get('children_layout', ''))
        if row:  # AWTK's row layout, every child shown
            gap, cx = int(row[3]), int(row[2])
            if row[1]: cx = w - cx - sum(c[1][2] for c in children) - gap * (len(children) - 1)
            for c in children:
                slots[id(c)] = (cx, 0, c[1][2], h)
                cx += c[1][2] + gap
        for c in children: corners(short, c, x, y, window, slots.get(id(c)))
    for rel in paths:
        if rel in STOCK_EQ + STOCK_PAGES: continue
        original, new = read('stock.squashfs', rel), read('rootfs.squashfs', rel)
        if '/raw/ui/' in rel and new[:4] == bytes.fromhex('12122211'):
            now = painted(decode(new), themes[1])
            bad = [c for c in now - painted(decode(original), themes[0]) if jarring(c)
                   and (c[2] != 'text_color' or c[0] in ('label', 'hscroll_label', 'button', 'edit', 'tab_button'))]
            # The rows are transparent, so a light list container stock hid behind them would show.
            bad += [c for c in now if c[2] == 'bg_color' and jarring(c)
                    and c[0] in ('list_view', 'list_item', 'scroll_view', 'table_view', 'table_client', 'view')]
            assert not bad, (rel, bad)
        if rel not in changed:
            assert new == original, rel
            assert rel != DEFAULT_CONFIG or new.endswith(b'NAVHIDE=0\n'), rel  # a save's new section starts its own line
            continue
        assert changed[rel] == dict(original_sha256=sha(original), sha256=sha(new))
        if '/raw/styles/' in rel:
            audit = AUDIT['styles'][rel.split('/raw/styles/')[1]]
            assert new == patch_style(original, audit) and len(new) == len(original)
            wrong = [*audit['edits'][0][:3], 'ffffffff', *audit['edits'][0][4:]]
            try:
                patch_style(original, dict(audit, edits=[wrong]))
                raise AssertionError('Accepted a wrong old style value')
            except ValueError:
                pass
            continue
        if '/raw/images/' in rel:
            name=rel.rsplit('/',1)[-1]
            if name in STATUS_ICONS:
                assert new == status_icon(name, original)
                assert png_header(new) == (14 if name.startswith('bar_wifi') else 42 if name.startswith('bar_bt') else 12, 16, 8, 6)
            elif name in QUIET_ICONS:
                assert sha(original)==QUIET_ICONS[name] and new==quiet_icon(name,original)
                assert png_header(new)==(28,28,8,6)
            else: assert name in SETTINGS_ICONS and new==settings_icon(name,original)
            continue
        short = rel.split('/raw/ui/')[1]
        edited = patch_asset(short, original) if short in patched_ui or short in STOCK_ROWS else original
        assert new == (english_ui(short, edited) if short in chinese else edited), short
        if short not in patched_ui:
            continue
        if short in chinese:  # the checks below are of the edits: compare with stock given in English
            original = english_ui(short, original)
        if short == 'dialog/addplaylist_dialog.bin':
            expected = decode(original)
            expected[3][0][3][0][2]['sensitive'] = 'true'
            assert decode(new) == expected
            continue
        root = decode(new)
        if short in SETTINGS_SLIDERS:
            before = {n[2].get('name'): n for n in walk(decode(original))}
            assert not [n for n in walk(root) if n[0] == 'image' and n[2].get('image')]  # no endpoint glyphs
            gone = [n for n in walk(root) if n[2].get('name') in before and before[n[2]['name']][2].get('image')]
            assert len(gone) == 2 and all(n[1][2:] == [0, 0] and n[1][:2] == before[n[2]['name']][1][:2] for n in gone)
            for n in walk(root):
                if n[0] == 'slider':
                    props = n[2]
                    old = before[props['name']]
                    assert n[1] == old[1] and props['bar_size'] == '8'
                    assert not [k for k in props if k.endswith((':bg_image', ':fg_image', ':icon', ':y_offset'))]
                    assert props['style'] == 's_ipod_progress'
                    for state in ('normal', 'pressed', 'over', 'disable', 'focused'):
                        assert props[f'style:{state}:bg_color'] == '#1c1c1c'
                        assert props[f'style:{state}:fg_color'] == '#6e6e6e'
                        assert props[f'style:{state}:round_radius'] == '4'
                        assert props[f'style:{state}:border_color'] == '#00000000'
                    assert {k: v for k, v in props.items() if not k.startswith('style') and k != 'bar_size'} == {
                        k: v for k, v in old[2].items() if not k.startswith('style') and k != 'bar_size'}
                    continue
                if n[2].get('name') in ('img_add', 'img_dec'):
                    assert n == before[n[2]['name']]  # ranges, touch and wheel controls stay stock
        if short == VOLUME:  # Hidden before the first paint, including transition snapshots; no border, paper in Light Mode.
            plain = decode(original); del plain[2]['highlight']
            plain[2].update({f'style:{s}:border_color': '#00000000' for s in ('normal', 'disable', 'focused')})
            for child in plain[3]: child[2]['visible'] = 'false'
            assert root == plain
            continue
        # Browsing, settings and the PEQ editor slide; Home, Now Playing, the bar and dialogs don't.
        slides = short not in (HOME_PAGE, STATUS_BAR, PLAYING_PAGE, QUICK_SETTINGS, CONFIRM, BIGCOVER)
        assert root[2].get('anim_hint') == (SLIDE if slides else None), short
        # screen coordinates: the bar, full-screen dialogs (quick settings slides down from -320), windows
        origin, window = {STATUS_BAR: (0, (0, SET0.bar)), QUICK_SETTINGS: (320, (0, 320)), CONFIRM: (0, (0, 320)),
                          BIGCOVER: (0, (0, 320))}.get(short, (SET0.bar, (SET0.bar, 320)))
        corners(short, root, 0, origin, window)
        if short == QUICK_SETTINGS:  # iPod only: the stock 4x2 grid, even label areas, a slim brightness track
            menu, light = root[3]
            icons = [n for n in menu[3] if n[0] == 'image']; labels = [n for n in menu[3] if n[0] == 'label']
            assert len(icons) == len(labels) == 8 and menu[1][1] >= QS_TOP
            assert sorted({n[1][0] for n in icons}) == sorted({n[1][0] for n in decode(original)[3][0][3] if n[0] == 'image'})
            for icon, label in zip(icons, labels):
                x, y, w, h = icon[1]
                # The same 16px two-line area, top-aligned, centred under its icon and clear of the next row.
                assert label[1] == [x + (w - QS_LABEL_W) // 2, y + h + QS_LABEL_GAP, QS_LABEL_W, QS_LABEL_H]
                assert label[2]['style'] == 's_label_white16c' and label[2]['style:normal:text_align_v'] == 'top'
                assert 2 * (16 + 2) <= QS_LABEL_H and label[2]['line_wrap'] == label[2]['word_wrap'] == 'true'
            assert {n[1][1] for n in icons} == {0, QS_PITCH}
            slider, dim, bright = light[3]
            assert light[1][1] == menu[1][1] + menu[1][3] + QS_ROW_GAP and light[1][1] + light[1][3] <= 320 - 16
            assert slider[2]['bar_size'] == str(QS_BAR) and slider[1][3] == QS_TOUCH >= 44 and slider[2]['slide_with_bar'] == 'true'
            assert not [k for k in slider[2] if k.endswith((':bg_image', ':fg_image', ':icon'))]
            assert slider[2]['style'].encode() not in read('rootfs.squashfs', 'release/assets/default/raw/styles/default.bin')
            assert dim[1][0] == QS_EDGE and bright[1][0] + bright[1][2] == 375 - QS_EDGE and dim[2]['image'] == 'drop_lighleft'
            assert dim[1][0] + QS_SUN < slider[1][0] and slider[1][0] + slider[1][2] < bright[1][0]
            continue
        if short == CONFIRM:  # iPod only: the stock pair as two full-width text rows under the prompt
            cancel, enter = root[3]
            assert [n[0] for n in root[3]] == ['button', 'button'] and [n[2]['name'] for n in root[3]] == ['img_cancel', 'img_enter']
            assert cancel[1] == [0, 208, 375, 48] and enter[1] == [0, 256, 375, 48] and enter[1][1] + enter[1][3] <= 320
            assert [n[2]['text'] for n in root[3]] == ['Cancel', 'OK']
            continue
        if short == BIGCOVER:  # iPod only: a centred square of art clear of the glass (corners above), the name on its foot
            art, shade, title = root[3]
            x, y = (375 - BC_ART) // 2, (320 - BC_ART) // 2
            assert root[2] == decode(original)[2] and art[2]['image'] == 'default_bigcover' and art[2]['draw_type'] == 'scale_auto'
            assert art[1] == [x, y, BC_ART, BC_ART] and art[2]['self_layout'] == f'default(x={x},y={y},w={BC_ART},h={BC_ART})'
            assert abs((375 - x - BC_ART) - x) <= 1 and 320 - y - BC_ART == y and BC_ART > 280  # centred, and still most of the height
            assert (375 - BC_ART - 2) // 2 < corner_x((320 - BC_ART - 2) // 2, BC_ART + 2)  # the largest that clears
            assert shade[1] == [x, y + BC_ART - 50, BC_ART, 50] and shade[2] == decode(original)[3][1][2]
            assert title[1] == [x + BC_TITLE_PAD, y + BC_ART - 50 + 11, BC_ART - 2 * BC_TITLE_PAD, 28] and title[2] == decode(original)[3][2][2]
            continue
        if short == HOME_PAGE:  # eight rows with the stock names, beside the art; bytes equal patch_asset above
            art, (lv, lg, _, [sv]), (sl, sg, sp, [ss]), *carousel = root[3]
            assert lv == 'list_view' and sv[0] == 'scroll_view' and art[2]['name'] == 'img_homeart'
            # The Settings list: stock's Playback and System setting rows (stock binds them; their
            # labels are literal), hidden in the list's place until Home's Settings row slides it in.
            assert sl == 'list_view' and sp['name'] == 'list_view_homeset' and sp['visible'] == 'false'
            assert sg == [0, HOME_TOP, HOME_LIST_W, 2*SET0.home_row] and [r[2]['name'] for r in ss[3]] == ['btn_playset', 'btn_sysset']
            assert [r[3][1][2]['name'] for r in ss[3]] == ['img_playset', 'img_sysset'] and [r[3][0][2]['text'] for r in ss[3]] == ['Playback', 'System']
            # The art fills the right panel below the status bar; the payload fits and crops it.
            assert art[0] == 'image' and art[1] == [0, 0, 375, BOTTOM] and art[2]['draw_type'] == 'fill' and HOME_LIST_W == 375
            assert all(v == '#00000000' for k,v in root[3][1][2].items() if k.startswith('style:'))
            assert [r[2]['name'] for r in sv[3]] == ['btn_'+n for n in HOME_ROWS] and HOME_ROWS[2] == 'coverflow'
            for name, (_, _, _, (label, image)) in zip(HOME_ROWS, sv[3]):
                ours = HOME_OURS.get(name, name)  # stock V1.39 binds img_coverflow and translates label_coverflow: ours are named apart
                assert label[2]['name'] == ('label_library' if name == 'localmusic' else 'label_'+ours)
                assert image[2] == {'name': 'img_'+ours, 'clickable': 'true'}
                # Labels end before the chevron's glyph; longer ones scroll (only_focus) or end in an ellipsis.
                assert label[1][0] + label[1][2] == image[1][2] - HOME_LABEL_END and label[1][2] >= 100
                assert label[2]['only_focus'] == 'true' and label[2]['ellipses'] == 'true'
            assert [r[3][0][2].get('text') for r in sv[3]] == [None, 'Library', 'Cover Flow', None, 'Rockbox', None, None, 'Settings']
            assert lg == [0, HOME_TOP, HOME_LIST_W, 7*SET0.home_row] and HOME_TOP + 7*SET0.home_row <= BOTTOM - HOME_TOP
            # Home: Carousel's: stock's carousel and arrows after the lists, hidden and taking no taps
            # until chosen (coverflow_home_layout); its cards stock's in their places, Library's label
            # literal, Coverflow's after it and the Shortcut's after Folder on their own images.
            stock_root = decode(original)
            assert [n[2]['name'] for n in carousel] == ['slide_menu', 'img_left', 'img_right']
            for n, old in zip(carousel, stock_root[3]):
                assert n[:2] == old[:2] and n[2] == {**old[2], 'visible': 'false', 'sensitive': 'false'}
            slide = carousel[0]
            assert [c[2]['name'] for c in slide[3]] == ['btn_'+n for n in ('playing', 'localmusic', 'coverflow', 'folder', 'rockbox', 'stream', 'playset', 'sysset')]
            assert [c[3][1][2].get('text') for c in slide[3]] == [stock_root[3][0][3][0][3][1][2]['text'], 'Library', 'Cover Flow', None, 'Rockbox', None, None, None]
            for card in slide[3]:
                image, icon = card[3][0][2], 'menu_' + card[2]['name'][4:].replace('localmusic', 'music')
                assert image['name'] == 'img_' + HOME_OURS.get(card[2]['name'][4:], card[2]['name'][4:])
                assert {v for k, v in image.items() if k.endswith(':bg_image')} == {icon, icon + 'down'}
            dot = inc('HOME_DOT_X'), inc('HOME_DOT')
            assert HOME_TEXT_X == sum(dot) + inc('HOME_DOT_GAP')
            # The dot and the labels clear the bottom row's corner.
            assert dot[0] >= corner_x(SET0.bar + HOME_TOP + 6*SET0.home_row + (SET0.home_row - dot[1])//2, dot[1])
            assert HOME_TEXT_X >= corner_x(SET0.bar + HOME_TOP + 6*SET0.home_row + 9, 20)
            # Split (coverflow_home_layout) gives the menu half the screen, the art the rest;
            # Split's glyph ends 13px before the art, as in the Home concept.
            assert inc('HOME_SPLIT_W') == 375 // 2
            assert inc('CHEVRON_W') - 30 - inc('HOME_CHEVRON_SHIFT') == 13
            assert inc('HOME_MODERN_TEXT_X') >= corner_x(SET0.bar + HOME_TOP + 6*SET0.home_row + 9, 20)
            # Modern's labels stop short of Split's glyph (x 20 to 30 of list_into) and Full's.
            for row, shift in ((inc('HOME_SPLIT_W'), inc('HOME_CHEVRON_SHIFT')), (inc('HOME_MODERN_ROW'), inc('HOME_FULL_CHEVRON_SHIFT'))):
                assert row - inc('HOME_MODERN_LABEL_END') + 5 <= row - inc('CHEVRON_W') + shift + 20
            continue
        if short == STATUS_BAR:  # iPod only: play state left, title between, four icons right
            left, right, *rest = root[3]
            assert all(root[2][f'style:{s}:border_color'] == '#00000000' for s in ('normal', 'disable', 'focused'))  # Light Mode: no paper line
            assert [n[2]['name'] for n in left[3]] == STATUS_LEFT and [n[2]['name'] for n in right[3]] == STATUS_RIGHT
            title = rest.pop()
            assert title[0] == 'hscroll_label' and title[2]['name'] == 'label_clock'
            x, _, w, _ = title[1]
            assert x + w/2 == 375/2 and w >= CLOCK_MIN  # centred on the screen, clear of both groups (corners below)
            assert x >= corner_x((SET0.bar - 20) // 2, 20)
            assert title[2]['style:normal:font_size'] == '16'
            assert all(v[2]['children_layout'].endswith(f'xm={STATUS_MARGIN},s={inc("STATUS_GAP")})') for v in (left, right))
            idle = rest.pop()
            assert idle[1] == [STATUS_MARGIN, 0, 28, SET0.bar] and idle[2]['text'] == 'Q2' and idle[2]['visible'] == 'false'
            assert idle[2]['style:normal:font_size'] == '18' and STATUS_MARGIN >= corner_x(6, 18)
            assert STATUS_MARGIN + 28 < x
            assert [n[2]['name'] for n in rest] == STATUS_HIDDEN and all(n[1][0] + n[1][2] < 0 for n in rest)
            # The Battery setting's percentage and payload battery start hidden (status_bar.c bar_sync).
            pct, slot = right[3][2:4]
            assert pct[1][2] == inc('BATT_PCT_W') and pct[2]['visible'] == 'false' and pct[2]['style:normal:text_align_h'] == 'right' and pct[2]['style:normal:font_size'] == str(inc('BATT_PCT_PX'))
            assert slot == ['view', [0, 0, inc('BATT_BODY_W') + inc('BATT_NUB_W') + inc('BATT_GAP') + inc('BATT_PCT_W'), 0], {'name': 'view_battery', 'visible': 'false'}, []]
            continue
        if short == PLAYING_PAGE:  # see the sketch in docs/ipod.md
            named = {n[2].get('name'): n for n in walk(root)}
            # stock names kept, but the two buttons that open its spectrum and VU pages, which Q2 Pod does not offer
            assert {n[2].get('name') for n in walk(decode(original))} - set(named) == {'img_spectrum', 'img_vu'}
            assert [n[2].get('name') for n in root[3]] == ['view_buttons', 'label_playtime', 'label_playlen', 'label_ipod_remain',
                                                           'slide_view_view', 'slider_play', 'img_repeata', 'img_repeatb', 'image_wait']
            pos = named['label_ipod_pos'][1]
            assert pos[0] + pos[2] == named['img_more'][1][0] and named['img_return'][1][0] < 0
            assert not {'img_fav', 'img_playmode'} & {n[2].get('name') for n in named['view_buttons'][3]}
            assert named['img_more'][1][1:] == [0, 50, 40]
            album = named['view_album'][3]
            assert [n[2]['name'] for n in album] == ['img_cover', 'img_playstate', 'scrlabel_title', 'scrlabel_artist', 'label_ipod_album',
                                                     'label_ipod_quality', 'img_playmode', 'img_fav']
            # 16px outer margins, 12px from the art to the text, the text column 165px wide; the title larger.
            # Order and favourite glyphs level with the art's foot (frames NP_ICON_PAD lower); favourite centred below More. The art's gap to
            # the dots below (y 182) matches its gap to "3 of 12"'s text above.
            assert [n[1] for n in album] == [[16, 2, 166, 166], [39, 25, 120, 120], [194, 18, 165, 28], [194, 52, 165, 22], [194, 80, 165, 22],
                                             [194, 108, 165, 22], [247, 133, 50, 50], [303, 133, 50, 50]]
            assert album[5][2]['visible'] == 'false'  # a card theme's quality line, until a rule places it
            assert album[-1][1][0] == named['img_more'][1][0] and album[-1][1][2] == named['img_more'][1][2] == 50
            assert album[-1][1][0] - (album[-2][1][0] + album[-2][1][2]) == 6 and 80 + 22 < 118 + 13
            assert album[1][2]['opacity'] == '0'  # playback gestures retain their original target
            assert album[2][2]['style:normal:font_size'] == '22' and album[3][2]['style:normal:font_size'] == '18'
            for node, color in ((album[3], '#CCCCCC'), (album[4], '#BBBBBB')):
                assert {v for k, v in node[2].items() if k.endswith(':text_color')} == {color}
            assert pos[0] == NP_POS_X and album[0][1][0] == NP_MARGIN and 375 - 16 == album[2][1][0] + album[2][1][2]
            # Distinct bands: top row, art, page dots, bar (A-B markers y 250 to 260), then the times.
            dots = named['slide_indicator1'][1]
            assert NP_TOP + 10 + 166 < NP_TOP + dots[1] and NP_TOP + dots[1] + 10 < NP_BAR[1] - 1
            # The dots' own anchor, the slide_view's centre: stock's, with none, followed a swipe's offset.
            anchor = named['slide_indicator1'][2]
            assert anchor['anchor_x'] == f'{375 // 2 - dots[0]}px' and anchor['anchor_y'] == '0px' and 0 < dots[3] // 2
            assert named['slide_view'][1] == [0, 0, 375, 186]
            # The lyrics page (patch/lyrics.c): its rows span the page, a LYRIC_SLOT each after a blank one,
            # three to its 178px; the text, LYRIC_X in, clears the glass's corners, as the art does.
            lrc, slot = named['view_lrc'][3][0][2], inc('LYRIC_SLOT')
            assert named['view_lrc'][2]['self_layout'] == 'default(x=0,y=0,w=375,h=178)' and 3 * slot <= 178 < 4 * slot
            assert lrc['self_layout'] == 'default(x=0,y=0,w=100%,h=100%)' and lrc['children_layout'] == f'list_view(x=0,y={slot},s=0)'
            assert inc('LYRIC_X') == NP_MARGIN >= corner_x(SET0.bar + NP_TOP, 178)
            slider = named['slider_play']
            assert slider[1] == [NP_BAR[0], 233, NP_BAR[2], NP_TOUCH] and NP_TOUCH >= 44
            assert slider[2]['bar_size'] == '4' and slider[2]['slide_with_bar'] == 'true'
            assert slider[1][1] + (slider[1][3] - int(slider[2]['bar_size'])) // 2 == NP_BAR[1]
            assert NP_TOP + dots[1] + dots[3] < slider[1][1]  # page swipes and seeking have separate targets
            assert not [k for k in slider[2] if k.endswith((':bg_image', ':fg_image', ':icon'))]
            assert {v for k, v in slider[2].items() if k.endswith('_color')} == {'#1c1c1c', '#6e6e6e', '#00000000'}
            assert all(slider[2][f'style:{s}:border_color'] == '#00000000' for s in ('normal','pressed','over','disable','focused'))
            assert {v for k, v in slider[2].items() if k.endswith(':round_radius')} == {'2'}  # a slim line
            # No theme style of that name, so no thumb icon: stock fills exactly to the value.
            assert slider[2]['style'].encode() not in read('rootfs.squashfs', 'release/assets/default/raw/styles/default.bin')
            played, remain = (named[n][1] for n in ('label_playtime', 'label_ipod_remain'))
            assert played[1:] == remain[1:] == [265, 80, 16] and played[0] == 375 - remain[0] - 80 and 250 + 10 < 265
            assert named['label_playlen'][2]['visible'] == 'false'
            assert {v for n in ('label_playtime', 'label_ipod_remain') for k, v in named[n][2].items() if k.endswith(':text_color')} == {'#AAAAAA'}
            # Stock places the A-B markers at y 250 and x = 50 + t * 290 / length; iPod's follow its bar.
            assert [int.from_bytes(demo[fileoff(demo, a):fileoff(demo, a)+4], 'little') for a in (0x53f5a8, 0x53f5c0)] == [
                0x24020000 | NP_BAR[2], 0x24420000 | NP_BAR[0]]
            continue
        if short == ARTIST_PAGE:
            assert [n[2]['value'] for n in walk(root) if n[0] == 'pages'] == ['1'], 'Artist page must show Albums'
        if short in AUDIT['slide_only'] or short in TOOLBAR_SWITCHES:
            # Only the hint and settings slider styling change.
            root[2].pop('anim_hint')
            kept = decode(original)
            slider_plain(short, kept)
            assert root == kept, short
            continue
        nav = next(n for n in root[3] if n[2].get('name') == 'view_navbar')
        if short in NAVBAR_ONLY:  # content moves up 50; lists hold four whole SET_ROW rows from SET_TOP
            for old, node in zip(decode(original)[3], root[3]):
                if node is nav: continue
                if node[0] == 'list_view':
                    assert node[1] == [0, SET_TOP, 375, SET_ROWS * SET_ROW] and SET_TOP + SET_ROWS * SET_ROW <= BOTTOM, short
                    assert node[2] == {**old[2], 'default_item_height': str(SET_ROW)} and node[3] == old[3], short
                    continue
                assert node[1][1] == old[1][1] - 50 and node[1][3] == old[1][3] and node[2] == old[2], short
        if short == 'localmusic/playlist_page.bin':
            old_nav = next(n for n in decode(original)[3] if n[2].get('name') == 'view_navbar')
            gif, old = (next(n for n in p[3] if n[2].get('name') == 'gif_returnplay') for p in (nav, old_nav))
            assert gif[1] == [375 - corner_x(SET0.bar, old[1][3]) - old[1][2], *old[1][1:]]
            assert nav[2].get('visible') != 'false' and nav[2].get('enable') != 'false'
            gif[1][0] = old[1][0]
            assert nav == old_nav, 'only the right button keeps clear of the glass'
        else:
            assert nav[2]['visible'] == 'false' and nav[2]['enable'] == 'false'
        assert not [v for n in walk(root) if n[0] in ('button', 'list_item', 'table_row')
                    for k, v in n[2].items() if k.endswith(':bg_color') and v == '#000000'], 'Opaque inline row background'
        old_nodes, new_nodes = list(walk(decode(original))), list(walk(root))
        assert len(old_nodes) == len(new_nodes)
        for old, node in zip(old_nodes, new_nodes):
            for key, value in old[2].items():
                if short in SETTINGS_SLIDERS and node[0] == 'slider' and key == 'style':
                    value = 's_ipod_progress'
                if 'font' in key or key == 'style': assert node[2][key] == value
        if short in ('folder_page.bin', 'localmusic_page.bin', 'localmusic/localclass_page.bin', 'localmusic/playlist_page.bin'):
            surface = next(n for n in root[3] if n[0] in ('list_view', 'table_view'))
            top = 50 if short == 'localmusic/playlist_page.bin' else 0
            assert surface[1][1:] == [top, 375, BOTTOM-top], 'Lists must fill the client area'
            assert 4*PITCH <= BOTTOM, 'Four complete rows must fit'
        # Corrupt inputs must be rejected, never silently patched.
        try: patch_asset(short, original[:-1]+b'x')
        except ValueError: pass
        else: raise AssertionError('Accepted a changed asset')
    # Every geometry set's built list windows take the row height of the page's pitch
    # immediates (art pages take art_pitch), and its rows fit.
    from theme import builtins, geometry_sets, SCHEMA
    from ipod import CLASSIC_LIGHT_FONT_SRC, PAGE_KIND as page_kind, page_rows
    built = set(run('unsquashfs', '-l', directory/'rootfs.squashfs').split())
    # Classic's Playlists rows (pl_row) are the theme's page_detail high in a list pitched at song_pitch: one height.
    for t in builtins():
        for g in geometry_sets([t]):
            if not g.toolbar: assert g.song_pitch == t['page_detail'], (t['name'], g.name)
    for g in geometry_sets(builtins()):
        assert g.body <= g.pitch and g.art_body <= g.art_pitch and g.song_body <= g.song_pitch, g.name
        assert g.art + 2*g.art_inset <= g.art_body, g.name
        assert g.text_art + 2*g.text_art_inset <= g.body or not g.text_art, g.name   # text rows' artwork fits, or none
        for y, h, body in ((g.title24_y, 24, g.body), (g.title_y, 20, g.body), (g.meta_y, 16, g.body), (g.count_y, 16, g.body),
                           (g.art_title24_y, 24, g.art_body), (g.art_meta_y, 16, g.art_body),
                           (g.song_title24_y, 24, g.song_body), (g.song_meta_y, 16, g.song_body)):
            assert 0 <= y and y + h <= body, (g.name, y, h, body)                    # every stock row label inside its body
        checked = set()
        for short, kind in page_kind.items():
            folder, _, base = short.rpartition('/')
            mine = ui + (folder and folder + '/') + f'{g.name}_{base}'
            new = decode(read('rootfs.squashfs', mine if 'squashfs-root/' + mine in built else ui + short))
            old = {n[2].get('name'): n[2] for n in walk(decode(read('stock.squashfs', ui + short)))}
            for n in walk(new):
                for prop in ('row_height', 'default_item_height'):
                    if old.get(n[2].get('name'), {}).get(prop) == '78':
                        assert n[2][prop] == str(page_rows(g, kind)[0]), (g.name, short, prop)
                        checked.add(short)
        assert checked == set(page_kind) - {'localmusic/album_page.bin'}, checked  # album_page's grid keeps 160
        # A set without toolbars: Playlists' toolbar hides, stock's widgets alive for its rows' clicks, its list takes the
        # bar's room with rows of their own heights (no item_height forces them); More's rows start at the top.
        if not g.toolbar:
            for short in ('localmusic/playlist_page.bin', 'localmusic/playlistsmore_page.bin'):
                folder, _, base = short.rpartition('/')
                new = decode(read('rootfs.squashfs', ui + f'{folder}/{g.name}_{base}'))
                nav = next(n for n in new[3] if n[2].get('name') == 'view_navbar')
                assert nav[2]['visible'] == 'false' and nav[2]['enable'] == 'false', short
                if short == 'localmusic/playlist_page.bin':
                    surface = next(n for n in new[3] if n[0] == 'list_view')
                    assert surface[1][1] == 0 and surface[2]['default_item_height'] == str(g.song_pitch) and 'item_height' not in surface[2]
                else:
                    assert [n[1][1] for n in new[3] if n[0] == 'list_item'] == [0, g.pitch]
        assert g.set_top + g.set_rows*g.set_row <= 320 - g.bar, g.name
        # Home's rows are the set's and fit; a theme with Home's chevron ends its labels short of the
        # glyph (x 20 of list_into) in both widths, as Classic's below.
        mine = ui + f'{g.name}_{HOME_PAGE}'
        listed = {n[2].get('name'): n for n in walk(decode(read('rootfs.squashfs', mine if 'squashfs-root/' + mine in built else ui + HOME_PAGE)))}['list_view_home']
        assert listed[2]['item_height'] == str(g.home_row) and HOME_TOP + 7*g.home_row <= 320 - g.bar, g.name
        for t in builtins():
            if g in geometry_sets([t]) and t['chevron_home']:
                # a theme's own chevron in Split: the label ends at it
                assert t['home_label_end[0]'] >= (inc('HOME_SPLIT_W') - t['home_chevron_x'] if t['home_chevron_x']
                                                  else inc('CHEVRON_W') - inc('HOME_CHEVRON_SHIFT') - 15), t['id']
                assert t['home_label_end[1]'] >= inc('CHEVRON_W') - inc('HOME_FULL_CHEVRON_SHIFT') - 15, t['id']
        for rel in UI_ASSETS:
            folder, _, base = rel.rpartition('/')
            mine = ui + (folder and folder + '/') + f'{g.name}_{base}'
            if 'squashfs-root/' + mine not in built: continue
            for n in walk(decode(read('rootfs.squashfs', mine))):
                if n[0] != 'list_view' or n[2].get('default_item_height') != str(g.set_row): continue
                if rel in NAVBAR_ONLY:  # settings lists: the set's rows from its top
                    h = 320 - g.bar - g.set_top if g.list_end else g.set_rows*g.set_row
                    assert n[1] == [0, g.set_top, 375, h] and 'item_height' not in n[2], (g.name, rel)
                else:                   # any other list with that row height is not one (settings_list)
                    assert n[2].get('item_height') == str(g.set_row), (g.name, rel)
        if g.text_x:  # text from text_x clears the glass at the first row and at list_end's last; the lists take the window
            assert g.text_x >= corner_x(g.bar + 6, g.pitch - 12) and g.list_end % g.pitch == 0, g.name
            assert corner_x(g.bar + g.list_end - g.pitch + 6, g.pitch - 12) <= g.text_x < corner_x(g.bar + g.list_end + 6, g.pitch - 12), g.name
            ends = {}
            for rel in UI_ASSETS:  # every list box the transform resizes ends at the window's end
                folder, _, base = rel.rpartition('/')
                mine = ui + (folder and folder + '/') + f'{g.name}_{base}'
                if 'squashfs-root/' + mine not in built or rel in NAVBAR_ONLY: continue
                was = {n[2].get('name'): n[1] for n in decode(read('stock.squashfs', ui + rel))[3]}
                for n in decode(read('rootfs.squashfs', mine))[3]:
                    old = was.get(n[2].get('name'))
                    if n[0] in ('list_view', 'table_view') and old and old[1] in (50, 100) and n[1] != old:
                        ends[rel] = n[1][1] + n[1][3]
            assert ends and set(ends.values()) == {320 - g.bar}, (g.name, ends)
        if g.bar_px:  # Classic's bar: one cap centre, the title clear of the glass, the clock centred, no idle mark
            m = status_metrics(g, CLASSIC_LIGHT_FONT_SRC)
            bar = {n[2].get('name'): n for n in walk(decode(read('rootfs.squashfs', ui + f'{g.name}_system_bar.bin')))}
            assert bar['label_title'][1] == m['title'] and bar['label_title'][2]['ellipses'] == 'true' and bar['label_clock'][1] == m['clock'] and 'label_idle' not in bar, g.name
            assert 2 * m['cap_top'] + m['cap'] in (g.bar - 3, g.bar - 2) and m['inset'] >= corner_inset(m['cap_top']), g.name
            assert 2 * m['clock'][0] + m['clock'][2] == 375, g.name
            # the battery's nub ends clear of the glass, at its top row, above the bar's two lines
            xm = g.bar_right
            assert xm >= corner_inset((g.bar - 2 - g.batt_h) // 2) and g.batt_h <= g.bar - 1 and bar['view_right'][2]['children_layout'].endswith(f'xm={xm},s={inc("STATUS_GAP")})'), g.name
            size = SCHEMA['bar.title.font_size'].field
            assert {t[size] for t in builtins() if g in geometry_sets([t])} == {g.bar_px}, g.name  # the theme's bar text is the set's
        if g.np_ipod:  # Classic's Now Playing: its text fits, in status_metrics' model (stb scales ascent - descent to the size)
            from fontTools.ttLib import TTFont
            face = TTFont(CLASSIC_LIGHT_FONT_SRC, lazy=True)
            cmap = face.getBestCmap()
            ink = lambda text, px: math.ceil(sum(face['hmtx'][cmap[ord(c)]][0] for c in text) * px / (face['hhea'].ascent - face['hhea'].descent))
            page = {n[2].get('name'): n for n in walk(decode(read('rootfs.squashfs', ui + f'{g.name}_{PLAYING_PAGE}')))}
            # the times beside the bar in "-9:59"'s boxes (the build's class, the widest bar) hold their font's line, their outer
            # edges and the bar's ends clear of the glass; so in every length class np_bar.c ipod_times fits them to: each class's longest times, any digit, the outer
            # edges where the build put them, the gap kept, the bar between
            for name in ('label_playtime', 'label_ipod_remain'):
                x, y, w, h = page[name][1]
                assert w == NP_IPOD_TIME_WS[0] and inc('NP_IPOD_TIME_PX') <= h, (g.name, name)
                assert min(x, 375 - x - w) >= corner_x(g.bar + y, h), (g.name, name)
            (ex, ey, _, eh), (sx, sy, _, sh) = page['label_playtime'][1], page['slider_play'][1]
            for tw, longest in zip(NP_IPOD_TIME_WS, ('9:59', '59:59', '9:59:59')):
                bx = ex + tw + inc('NP_IPOD_TIME_GAP')
                for d in '0123456789':
                    assert ink('-' + re.sub(r'\d', d, longest), inc('NP_IPOD_TIME_PX')) <= tw, (g.name, tw, d)
                top = sy + (sh - inc('NP_BAR_IPOD')) // 2
                assert bx - inc('NP_IPOD_TIME_GAP') - tw == ex and bx >= corner_x(g.bar + top, inc('NP_BAR_IPOD') + inc('SCRUB_REFLECT_ROWS')), (g.name, tw)
                assert 375 - 2 * bx < page['slider_play'][1][2] or tw == NP_IPOD_TIME_WS[0], (g.name, tw)
            # the info page's rows (now_playing.c ringnav_np_info): each holds the info role's size, its name fits, the rows end above
            # the dots and both columns clear the glass
            px = {t['font_px[ROLE_INFO]'] for t in builtins() if g in geometry_sets([t])}
            assert len(px) == 1, g.name
            px = px.pop()
            info = page['view_info'][3]
            dy = g.bar + page['slide_view_view'][1][1]
            for key, n in zip((b'album', b'genre', b'player_filesize', b'player_era', b'player_encoding', b'player_bitdepth', b'player_bitrate', b'player_samplerate', b'player_location'), info):
                value = page[n[2]['name'] + '_value']
                assert n[1][3] == value[1][3] >= px and ink(table[key].decode(), px) <= n[1][2] and value[1][0] == n[1][0] + n[1][2], (g.name, table[key])
                assert min(n[1][0], 375 - value[1][0] - value[1][2]) >= corner_x(dy + n[1][1], n[1][3]), (g.name, table[key])
            assert len(info) == 18 and info[8][1][1] + info[8][1][3] <= page['slide_indicator1'][1][1], g.name
    payload_symbols = symbols(directory/'patch.elf')
    for address in [AUDIT['immediates'][0]['sites'][0][0], '0x53683c', '0x5387f8', '0x4b59e4', AUDIT['row_layout_calls']['sites'][0][0],
                    hex(inc('LIST_VIEW_LAYOUT_SLOT'))]:
        damaged = bytearray(stock)
        damaged[fileoff(stock, int(address, 16))] ^= 1
        try: patch_code(damaged, payload_symbols)
        except ValueError: pass
        else: raise AssertionError(f'Accepted a changed instruction at {address}')
    print('Asset geometry, exclusion parity and mismatch rejection passed.')

if __name__ == '__main__':
    import argparse, json, pathlib, subprocess, tempfile
    from unittest.mock import patch
    from build import build, check, run, sha
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('zip',type=pathlib.Path,nargs='?')
    ap.add_argument('--build', type=pathlib.Path)
    args=ap.parse_args()
    if args.build: validate_assets(args.build)
    if args.zip:
        # Reproducibility and update.tar's MD5s are release.py package's; this covers the logo and quoting.
        from build import ZIP_SHA, Q2_TAR_SHA
        import m1plus as m1
        m1plus = m1.takes(args.zip)
        assert m1plus or sha(args.zip.read_bytes()) in (ZIP_SHA, Q2_TAR_SHA), f'{args.zip}: not an audited firmware'
        card_logo = logo
        if m1plus:  # its splash is 320x480: a stand-in in the stock baseline RGB format
            from ipod import imagemagick
            card_logo = imagemagick('-size', '320x480', 'gradient:#335-#c96', '-type', 'TrueColor', '-strip', 'jpg:-', data=b'')
            assert jpeg_size(card_logo) == (320, 480)
        with tempfile.TemporaryDirectory(prefix='q2-package-') as tmp:
            root=pathlib.Path(tmp)
            custom=root/"custom ' logo.jpg"
            custom.write_bytes(card_logo)
            a=root/"build ' a"
            def change_source(*command):
                if command[0]=='mksquashfs':
                    custom.write_bytes(b'edited during compression')
                    (a/'demo').rename(a/'demo.gone')  # a file it can't read stops it, not packed empty
                    try: run(*command)
                    except subprocess.CalledProcessError: pass
                    else: check(False, 'mksquashfs packed a missing demo')
                    (a/'demo.gone').rename(a/'demo')
                return run(*command)
            with patch('build.run',side_effect=change_source), patch('m1plus.run',side_effect=change_source):
                build(args.zip,a,custom)
            validate_assets(a)
            manifest=json.loads((a/'manifest.json').read_text())
            assert manifest['logo_sha256']==sha(card_logo) and manifest.get('logo_source', 'custom')=='custom'
            for rel,expected in [('release/assets/default/raw/images/xx/logo.jpg',card_logo),
                                 ('release/bin/demo',(a/'demo').read_bytes())]:
                assert subprocess.check_output(['unsquashfs','-cat',str(a/'rootfs.squashfs'),rel])==expected
            if m1plus: assert manifest['version'] == M1_TAG, manifest['version']
            print('Packaging, mutable logo and quoted paths checks passed.')
