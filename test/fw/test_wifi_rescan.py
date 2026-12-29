"""tools/build.py's WIFI_RESCAN in the Q2's wifi_connect.sh: a supplicant that stays DISCONNECTED gets one scan at 15, 30 and
60 s while a network with an SSID is saved, and the watcher ends at COMPLETED, once the supplicant it started is gone or
another start has one, and never holds the script. The M1's hook (tools/m1plus.py M1PLUS_WPA_HOOK) is run the same
way, V2.3's script being V1.39's byte for byte. Runs the stock script under the host's sh with fake wpa_cli,
pidof, sleep, killall, ifconfig and wpa_supplicant first on PATH. Each fake sleep takes no time and runs the step a
test scripted for that checkpoint (a state, a supplicant that is gone), so the watcher's three checkpoints are seen
in order."""
import os, signal, subprocess, time

import pytest

from host import tools_build
import m1plus as tools_m1plus  # noqa: E402: tools/, which host puts on the path

WPA_HOOK = tools_build.WPA_HOOK
M1_HOOK = tools_m1plus.M1PLUS_WPA_HOOK

# usr/bin/wifi_connect.sh as V1.39 ships it, before the hook
STOCK = '''#!/bin/sh
#
#
INTERFACE=wlan0
WPA_CONF=/mnt/data/wpa_supplicant.conf

# stop already exist process
killall udhcpc > /dev/null
killall wpa_supplicant > /dev/null

# wpa_supplicant config file
if [ ! -f "$WPA_CONF" ]; then
	echo "No configuration file"
	exit 0
fi
	ifconfig $INTERFACE up
	wpa_supplicant -Dnl80211 -i$INTERFACE -c$WPA_CONF -B
	touch /tmp/wpasupplicant_initsuccess
exit 0
'''

NETWORK = 'network id / ssid / bssid / flags\n0\tHome\tany\t[ENABLED]\n'
SSIDLESS = 'network id / ssid / bssid / flags\n0\t\tany\t[DISABLED]\n'


def fake(bin_dir, name, body):
    path = bin_dir/name
    path.write_text('#!/bin/sh\n' + body + '\n')
    path.chmod(0o755)


def world(tmp, state='DISCONNECTED', nets=NETWORK, blocking=False):
    """Fake commands in tmp/bin and the state files they read: state, nets, pidfile (the supplicant, if any).
    A step N is a shell file tmp/stepN that the Nth fake sleep runs before the checkpoint it ends."""
    bin_dir = tmp/'bin'
    bin_dir.mkdir(parents=True, exist_ok=True)
    (tmp/'state').write_text(state + '\n')
    (tmp/'nets').write_text(nets)
    (tmp/'wpa.conf').write_text('network={\n\tssid="Home"\n}\n')
    fake(bin_dir, 'wpa_supplicant', f'umask > {tmp}/umask; echo "$@" > {tmp}/args; echo 4321 > {tmp}/pidfile')
    fake(bin_dir, 'pidof', f'cat {tmp}/pidfile 2>/dev/null')
    fake(bin_dir, 'wpa_cli', f'''echo "$1" >> {tmp}/ifaces
case "$*" in
  *status*) cat {tmp}/ssid 2>/dev/null; echo "wpa_state=$(cat {tmp}/state)" ;;
  *list_networks*) cat {tmp}/nets ;;
  *scan*) echo scan >> {tmp}/log; echo OK ;;
esac''')
    fake(bin_dir, 'killall', f'echo killall "$@" >> {tmp}/log')
    fake(bin_dir, 'ifconfig', 'exit 0')
    if blocking:
        # the real sleep, which never ends in time: a watcher that holds the script holds the test too
        fake(bin_dir, 'sleep', 'exec /bin/sleep 100')
    else:
        fake(bin_dir, 'sleep', f'''echo "$1" >> {tmp}/sleeps
n=$(cat {tmp}/n 2>/dev/null || echo 0); n=$((n+1)); echo $n > {tmp}/n
[ -f {tmp}/step$n ] && sh {tmp}/step$n
exit 0''')
    return bin_dir


def script_text(tmp, wait, hook):
    text = STOCK.encode().replace(b'WPA_CONF=/mnt/data/wpa_supplicant.conf', f'WPA_CONF={tmp}/wpa.conf'.encode())
    text = text.replace(b'/tmp/wpasupplicant_initsuccess', f'{tmp}/init'.encode())
    assert text.count(hook[0]) == 1
    text = text.replace(*hook)
    text = text.replace(b'/sys/class/net/$INTERFACE', str(tmp).encode())  # wlan0 is there (test_wlan_power.py has it gone)
    if wait:  # the script's own last line waits for the watcher, so the test sees its end
        assert text.count(b'\nexit 0\n') == 1
        text = text.replace(b'\nexit 0\n', b'\nwait\nexit 0\n')
    return text


def run(tmp, steps=None, wait=True, hook=WPA_HOOK, **kw):
    bin_dir = world(tmp, **kw)
    for n, body in (steps or {}).items():
        (tmp/f'step{n}').write_text(body + '\n')
    env = dict(os.environ, PATH=f'{bin_dir}:' + os.environ['PATH'])
    done = subprocess.run(['sh', '-c', script_text(tmp, wait, hook)], env=env, capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr
    read = lambda name: (tmp/name).read_text().splitlines() if (tmp/name).exists() else []
    return dict(scans=read('log').count('scan'), sleeps=read('sleeps'))


def test_a_saved_network_gets_a_scan_at_15_30_and_60_seconds(tmp_path):
    assert run(tmp_path) == dict(scans=3, sleeps=['15', '15', '30'])


def test_completed_at_the_first_check_asks_nothing_and_ends(tmp_path):
    assert run(tmp_path, state='COMPLETED') == dict(scans=0, sleeps=['15'])


def test_no_saved_network_asks_nothing(tmp_path):
    assert run(tmp_path, nets='network id / ssid / bssid / flags\n') == dict(scans=0, sleeps=['15', '15', '30'])


def test_a_network_without_an_ssid_does_not_count_as_saved(tmp_path):
    # the stock config's network={ key_mgmt=NONE } has no ssid
    assert run(tmp_path, nets=SSIDLESS) == dict(scans=0, sleeps=['15', '15', '30'])


def test_a_join_in_progress_is_left_alone_until_the_state_settles(tmp_path):
    steps = {1: 'echo ASSOCIATING > %s/state' % tmp_path, 2: 'echo DISCONNECTED > %s/state' % tmp_path}
    assert run(tmp_path, steps=steps) == dict(scans=2, sleeps=['15', '15', '30'])


def test_the_watcher_ends_at_completed_after_a_scan(tmp_path):
    steps = {2: 'echo COMPLETED > %s/state' % tmp_path}
    assert run(tmp_path, steps=steps) == dict(scans=1, sleeps=['15', '15'])


def test_a_supplicant_gone_ends_the_watcher(tmp_path):
    steps = {2: 'rm -f %s/pidfile' % tmp_path}
    assert run(tmp_path, steps=steps) == dict(scans=1, sleeps=['15', '15'])


def test_a_second_start_ends_the_first_watcher(tmp_path):
    # a new supplicant has another pid: the watcher of the old one does not ask it to scan
    steps = {1: 'echo 5555 > %s/pidfile' % tmp_path}
    assert run(tmp_path, steps=steps) == dict(scans=0, sleeps=['15'])


@pytest.mark.parametrize('hook', [WPA_HOOK, M1_HOOK], ids=['q2', 'm1'])
@pytest.mark.parametrize('step', ['rm -f %s/pidfile', 'echo 5555 > %s/pidfile'], ids=['rest', 'rest and wake'])
def test_wi_fi_resting_while_the_watcher_sleeps_ends_it(tmp_path, hook, step):
    # Smart Wi-Fi's rest kills the supplicant, and a wake starts another, whose own watcher looks after it
    assert run(tmp_path, steps={1: step % tmp_path}, hook=hook) == dict(scans=0, sleeps=['15'])


def test_the_script_returns_while_the_watcher_still_sleeps(tmp_path):
    bin_dir = world(tmp_path, blocking=True)
    env = dict(os.environ, PATH=f'{bin_dir}:' + os.environ['PATH'])
    started = time.monotonic()
    # a group of its own: the watcher and its sleeps end with it
    script = subprocess.Popen(['sh', '-c', script_text(tmp_path, False, WPA_HOOK)], env=env, start_new_session=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        script.communicate(timeout=20)
        assert script.returncode == 0
        assert time.monotonic() - started < 15
    finally:
        try:
            os.killpg(script.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        script.wait()


def test_the_m1s_script_looks_again_after_a_supplicant_only_its_user_can_read(tmp_path):
    assert run(tmp_path, hook=M1_HOOK) == dict(scans=3, sleeps=['15', '15', '30'])
    assert (tmp_path/'umask').read_text().strip() == '0077'
    assert (tmp_path/'wpa.conf').stat().st_mode & 0o777 == 0o600
    assert (tmp_path/'args').read_text().startswith('-Dnl80211 -iwlan0 ')
    # the watcher is a subshell of the script: it asks the script's own interface
    assert set((tmp_path/'ifaces').read_text().split()) == {'-iwlan0'}


def test_the_m1s_script_without_a_configuration_starts_no_watcher(tmp_path):
    bin_dir = world(tmp_path)
    (tmp_path/'wpa.conf').unlink()
    env = dict(os.environ, PATH=f'{bin_dir}:' + os.environ['PATH'])
    done = subprocess.run(['sh', '-c', script_text(tmp_path, True, M1_HOOK)], env=env, capture_output=True, timeout=30)
    assert done.returncode == 0 and done.stdout == b'No configuration file\n'
    assert not (tmp_path/'sleeps').exists() and not (tmp_path/'args').exists()


@pytest.mark.parametrize('hook', [WPA_HOOK, M1_HOOK], ids=['q2', 'm1'])
def test_a_network_name_is_never_run_as_shell_code(tmp_path, hook):
    name = f'$(touch {tmp_path}/a)`touch {tmp_path}/b`"; touch {tmp_path}/c; "'
    bin_dir = tmp_path/'bin'
    bin_dir.mkdir()
    (tmp_path/'ssid').write_text(f'ssid={name}\n')
    nets = f'network id / ssid / bssid / flags\n0\t{name}\tany\t[ENABLED]\n'
    assert run(tmp_path, hook=hook, nets=nets) == dict(scans=3, sleeps=['15', '15', '30'])
    assert not any((tmp_path/n).exists() for n in 'abc')
