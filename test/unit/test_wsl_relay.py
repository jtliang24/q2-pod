"""tools/wsl_relay.py over socket pairs and one listener on 127.0.0.1: no device, no Windows, no arp or cmd.exe."""
import io
import os
import shutil
import socket
import subprocess
import sys
import threading

import pytest

import wsl_relay


def pair():
    """A connected pair that can't hang a test: every call gives up after 5 s."""
    a, b = socket.socketpair()
    a.settimeout(5)
    b.settimeout(5)
    return a, b


def drain(s):
    data = b''
    while chunk := s.recv(65536):
        data += chunk
    return data


def test_forward_copies_until_eof_then_half_closes_the_other_side():
    src, writer = pair()
    dst, reader = pair()
    payload = bytes(range(256)) * 1024  # four 64 KB recvs, more than either pair buffers
    got = []
    t = threading.Thread(target=lambda: got.append(drain(reader)))
    t.start()
    feed = threading.Thread(target=lambda: (writer.sendall(payload), writer.shutdown(socket.SHUT_WR)))
    feed.start()
    wsl_relay.forward(src, dst)
    feed.join(5)
    t.join(5)
    assert got == [payload]  # and then EOF: dst was shut for writing
    reader.sendall(b'back')  # only the write half went
    assert dst.recv(16) == b'back'
    for s in (src, writer, dst, reader):
        s.close()


def test_forward_still_half_closes_when_the_source_fails():
    src, writer = pair()
    dst, reader = pair()
    src.close()  # recv raises
    wsl_relay.forward(src, dst)
    assert reader.recv(16) == b''
    for s in (writer, dst, reader):
        s.close()


def test_forward_swallows_a_dead_destination():
    src, writer = pair()
    dst, reader = pair()
    writer.sendall(b'data')
    writer.shutdown(socket.SHUT_WR)
    dst.close()  # sendall and shutdown both raise
    assert wsl_relay.forward(src, dst) is None
    for s in (src, writer, reader):
        s.close()


def test_handle_client_relays_both_ways_and_closes_both(monkeypatch):
    client, user = pair()
    remote, device = pair()
    dialled = []
    monkeypatch.setattr(socket, 'create_connection', lambda address, timeout: dialled.append((address, timeout)) or remote)
    t = threading.Thread(target=wsl_relay.handle_client, args=(client, '192.168.137.7', 2302))
    t.start()
    user.sendall(b'ping')
    assert device.recv(16) == b'ping'
    device.sendall(b'pong')
    assert user.recv(16) == b'pong'
    user.shutdown(socket.SHUT_WR)
    device.shutdown(socket.SHUT_WR)
    t.join(5)
    assert not t.is_alive()
    assert dialled == [(('192.168.137.7', 2302), 10)]
    assert client.fileno() == -1 and remote.fileno() == -1
    assert user.recv(16) == b'' and device.recv(16) == b''
    user.close()
    device.close()


def test_handle_client_reports_a_failed_connect_and_drops_the_client(monkeypatch, capsys):
    client, user = pair()

    def refused(address, timeout):
        raise ConnectionRefusedError('refused')
    monkeypatch.setattr(socket, 'create_connection', refused)
    wsl_relay.handle_client(client, '192.168.137.7', 2302)
    assert capsys.readouterr().err == 'Relay connect error to 192.168.137.7:2302: refused\n'
    assert client.fileno() == -1
    assert user.recv(16) == b''
    user.close()


def test_run_relay_hands_each_client_to_a_thread_until_ctrl_c(monkeypatch, capsys):
    client, user = pair()
    servers, handled = [], []
    done = threading.Event()
    accepts = iter([(client, ('192.168.137.7', 50000))])

    def accept(self):
        servers.append(self)
        try:
            return next(accepts)
        except StopIteration:
            done.wait(5)
            raise KeyboardInterrupt from None
    monkeypatch.setattr(socket.socket, 'accept', accept)
    monkeypatch.setattr(wsl_relay, 'handle_client', lambda *args: (handled.append((args, threading.current_thread())), done.set()))
    wsl_relay.run_relay('192.168.137.7', 0, '127.0.0.1')
    assert [args for args, _ in handled] == [(client, '192.168.137.7', 0)]
    assert handled[0][1] is not threading.main_thread() and handled[0][1].daemon
    server = servers[0]
    assert server.fileno() == -1  # closed on the way out
    assert capsys.readouterr().out == ('WSL Hotspot Relay running: 127.0.0.1:0 -> 192.168.137.7:0\n'
                                       'Press Ctrl+C to stop.\n\nStopping relay.\n')
    client.close()
    user.close()


def test_run_relay_listens_on_the_bind_address_with_reuse(monkeypatch):
    servers = []

    def accept(self):
        servers.append((self.getsockname(), self.getsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR)))
        raise KeyboardInterrupt
    monkeypatch.setattr(socket.socket, 'accept', accept)
    wsl_relay.run_relay('192.168.137.7', 0, '127.0.0.1')
    [((host, port), reuse)] = servers
    assert host == '127.0.0.1' and port > 0 and reuse


def test_run_relay_exits_when_the_port_is_taken(monkeypatch, capsys):
    taken = socket.socket()
    taken.bind(('127.0.0.1', 0))
    taken.listen(1)
    port = taken.getsockname()[1]
    tried = []
    bind = socket.socket.bind
    monkeypatch.setattr(socket.socket, 'bind', lambda self, address: (tried.append(self), bind(self, address))[1])
    with pytest.raises(SystemExit) as exit:
        wsl_relay.run_relay('192.168.137.7', port, '127.0.0.1')
    assert exit.value.code == 1
    assert capsys.readouterr().err.startswith(f'Failed to bind to 127.0.0.1:{port}: ')
    for s in tried + [taken]:
        s.close()


def which(found):
    return lambda name: found.get(name)


def test_find_windows_python_takes_the_first_on_path(monkeypatch):
    monkeypatch.setattr(shutil, 'which', which({'python.exe': '/mnt/c/Python/python.exe', 'py.exe': '/mnt/c/py.exe'}))
    assert wsl_relay.find_windows_python() == '/mnt/c/Python/python.exe'
    monkeypatch.setattr(shutil, 'which', which({'py.exe': '/mnt/c/py.exe'}))
    assert wsl_relay.find_windows_python() == '/mnt/c/py.exe'


def where(monkeypatch, out, exists):
    """cmd.exe's `where python` answers out; wslpath maps C:\\x to /mnt/c/x; exists lists what is there."""
    calls = []

    def check_output(cmd, **kwargs):
        calls.append(cmd)
        if cmd[0] == 'cmd.exe':
            assert cmd == ['cmd.exe', '/c', 'where python']
            assert kwargs == {'stderr': subprocess.DEVNULL, 'stdin': subprocess.DEVNULL}
            return out.encode()
        assert cmd[:2] == ['wslpath', '-u']
        return ('/mnt/c/' + cmd[2][3:].replace('\\', '/') + '\n').encode()
    monkeypatch.setattr(shutil, 'which', which({}))
    monkeypatch.setattr(subprocess, 'check_output', check_output)
    monkeypatch.setattr(os.path, 'exists', lambda path: path in exists)
    return calls


def test_find_windows_python_asks_cmd_and_takes_the_first_that_exists(monkeypatch):
    out = ('C:\\Windows\\py.exe\r\n  C:\\Gone\\python.exe  \r\n'
           'C:\\Python312\\PYTHON.EXE\r\nC:\\Later\\python.exe\r\n')
    calls = where(monkeypatch, out, {'/mnt/c/Python312/PYTHON.EXE', '/mnt/c/Later/python.exe'})
    assert wsl_relay.find_windows_python() == '/mnt/c/Python312/PYTHON.EXE'
    assert calls[1:] == [['wslpath', '-u', 'C:\\Gone\\python.exe'], ['wslpath', '-u', 'C:\\Python312\\PYTHON.EXE']]


def test_find_windows_python_gives_up(monkeypatch):
    where(monkeypatch, 'C:\\Gone\\python.exe\r\nINFO: nothing else\r\n', set())
    assert wsl_relay.find_windows_python() is None

    def missing(cmd, **kwargs):
        raise FileNotFoundError(cmd[0])  # not WSL: no cmd.exe
    monkeypatch.setattr(subprocess, 'check_output', missing)
    assert wsl_relay.find_windows_python() is None


ARP = """
Interface: 192.168.1.20 --- 0x5
  Internet Address      Physical Address      Type
  192.168.137.50        aa-bb-cc-dd-ee-01     dynamic
  192.168.1.1           aa-bb-cc-dd-ee-02     dynamic

Interface: 192.168.137.1 --- 0x12
  Internet Address      Physical Address      Type
  192.168.137.1         aa-bb-cc-dd-ee-03     dynamic
  192.168.137.42        aa-bb-cc-dd-ee-04     dynamic
  192.168.137.255       ff-ff-ff-ff-ff-ff     static
  224.0.0.22            01-00-5e-00-00-16     static
  lonely
"""


def arp(monkeypatch, out, platform='linux'):
    calls = []

    def check_output(cmd, **kwargs):
        calls.append(cmd)
        assert kwargs == {'stderr': subprocess.DEVNULL, 'stdin': subprocess.DEVNULL}
        return out.encode()
    monkeypatch.setattr(subprocess, 'check_output', check_output)
    monkeypatch.setattr(sys, 'platform', platform)
    return calls


def test_discover_hotspot_ip_takes_the_one_device_on_the_hotspot(monkeypatch):
    calls = arp(monkeypatch, ARP)
    assert wsl_relay.discover_hotspot_ip() == '192.168.137.42'
    assert calls == [['cmd.exe', '/c', 'arp -a']]


def test_discover_hotspot_ip_runs_arp_itself_on_windows(monkeypatch):
    calls = arp(monkeypatch, ARP, 'win32')
    assert wsl_relay.discover_hotspot_ip() == '192.168.137.42'
    assert calls == [['arp', '-a']]


def test_discover_hotspot_ip_wont_guess(monkeypatch):
    arp(monkeypatch, ARP.replace('  lonely', '  192.168.137.43        aa-bb-cc-dd-ee-05     dynamic'))
    assert wsl_relay.discover_hotspot_ip() is None  # two devices
    arp(monkeypatch, ARP.replace('192.168.137.1 ---', '192.168.137.2 ---'))
    assert wsl_relay.discover_hotspot_ip() is None  # no hotspot interface

    def failed(cmd, **kwargs):
        raise subprocess.CalledProcessError(1, cmd)
    monkeypatch.setattr(subprocess, 'check_output', failed)
    assert wsl_relay.discover_hotspot_ip() is None


def no_discovery(monkeypatch, found=None):
    monkeypatch.delenv('REMOTE_HOST', raising=False)
    monkeypatch.setattr(wsl_relay, 'discover_hotspot_ip', lambda: found)


def test_resolve_remote_host_prefers_the_argument(monkeypatch):
    no_discovery(monkeypatch, '192.168.137.42')
    monkeypatch.setenv('REMOTE_HOST', '10.0.0.9')
    monkeypatch.setattr(sys, 'argv', ['wsl_relay.py', '192.168.137.7'])
    assert wsl_relay.resolve_remote_host() == '192.168.137.7'


def test_resolve_remote_host_reads_the_environment_past_a_port(monkeypatch):
    no_discovery(monkeypatch, '192.168.137.42')
    monkeypatch.setattr(sys, 'argv', ['wsl_relay.py', '2302'])
    monkeypatch.setenv('Q2_HOST', '192.168.137.8')
    assert wsl_relay.resolve_remote_host() == '192.168.137.8'
    monkeypatch.setenv('REMOTE_HOST', '192.168.137.9')
    assert wsl_relay.resolve_remote_host() == '192.168.137.9'


@pytest.mark.parametrize('local', ['127.0.0.1', 'localhost', ''])
def test_resolve_remote_host_discovers_past_a_local_host(monkeypatch, capsys, local):
    no_discovery(monkeypatch, '192.168.137.42')
    monkeypatch.setattr(sys, 'argv', ['wsl_relay.py'])
    monkeypatch.setenv('Q2_HOST', local)
    assert wsl_relay.resolve_remote_host() == '192.168.137.42'
    assert capsys.readouterr().out == 'Auto-detected hotspot device IP: 192.168.137.42\n'


def test_resolve_remote_host_finds_none(monkeypatch, capsys):
    no_discovery(monkeypatch)
    monkeypatch.setattr(sys, 'argv', ['wsl_relay.py'])
    assert wsl_relay.resolve_remote_host() is None
    assert capsys.readouterr().out == ''


def relay(monkeypatch, version=None, win_py=None, there=()):
    """main's world: /proc/version reads version (None: no such file), find_windows_python answers win_py,
    os.path.exists knows there; run_relay and subprocess.call only record."""
    ran, called = [], []
    real = os.path.exists
    exists = {'/proc/version'} if version is not None else set()
    exists |= set(there)
    monkeypatch.setattr(os.path, 'exists', lambda path: path in exists or (path not in ('/proc/version', win_py) and real(path)))
    monkeypatch.setattr(wsl_relay, 'open', lambda path: io.StringIO({'/proc/version': version}[path]), raising=False)
    monkeypatch.setattr(wsl_relay, 'find_windows_python', lambda: win_py)
    monkeypatch.setattr(wsl_relay, 'run_relay', lambda *args: ran.append(args))
    monkeypatch.setattr(subprocess, 'call', lambda cmd: called.append(cmd) or 3)
    monkeypatch.setattr(sys, 'platform', 'linux')
    return ran, called


def test_main_refuses_without_a_host(monkeypatch, capsys):
    ran, _ = relay(monkeypatch)
    monkeypatch.setattr(wsl_relay, 'resolve_remote_host', lambda: None)
    with pytest.raises(SystemExit) as exit:
        wsl_relay.main()
    assert exit.value.code == 1
    assert capsys.readouterr().err.startswith('Error: Target device IP not specified and could not be auto-detected.\n'
                                              'Usage: python3 tools/wsl_relay.py <REMOTE_HOST> [PORT]\n')
    assert ran == []


def test_main_relays_in_place_off_wsl(monkeypatch):
    ran, called = relay(monkeypatch, 'Linux version 6.18.0 (gcc)')
    monkeypatch.setattr(sys, 'argv', ['wsl_relay.py', '192.168.137.7', '2400'])
    wsl_relay.main()
    assert ran == [('192.168.137.7', 2400, wsl_relay.DEFAULT_BIND)] and called == []
    ran, called = relay(monkeypatch)  # no /proc/version at all
    monkeypatch.setattr(sys, 'argv', ['wsl_relay.py', '192.168.137.7'])
    wsl_relay.main()
    assert ran == [('192.168.137.7', wsl_relay.DEFAULT_PORT, wsl_relay.DEFAULT_BIND)] and called == []


def test_main_relays_in_place_on_windows(monkeypatch):
    ran, called = relay(monkeypatch, 'Microsoft', '/mnt/c/python.exe', {'/mnt/c/python.exe'})
    monkeypatch.setattr(sys, 'platform', 'win32')
    monkeypatch.setattr(sys, 'argv', ['wsl_relay.py', '192.168.137.7'])
    wsl_relay.main()
    assert ran == [('192.168.137.7', wsl_relay.DEFAULT_PORT, wsl_relay.DEFAULT_BIND)] and called == []


def test_main_hands_off_to_windows_python_under_wsl(monkeypatch, capsys):
    ran, called = relay(monkeypatch, 'Linux version 6.6.87.2-microsoft-standard-WSL2', '/mnt/c/python.exe',
                        {'/mnt/c/python.exe'})
    monkeypatch.setattr(sys, 'argv', ['wsl_relay.py', '192.168.137.7', '2400'])
    with pytest.raises(SystemExit) as exit:
        wsl_relay.main()
    assert exit.value.code == 3  # the Windows relay's own status
    assert called == [['/mnt/c/python.exe', os.path.abspath(wsl_relay.__file__), '192.168.137.7', '2400']]
    assert ran == []
    assert capsys.readouterr().out == 'WSL detected: launching relay via Windows host Python (/mnt/c/python.exe)...\n'


@pytest.mark.parametrize('win_py', [None, '/mnt/c/Gone/python.exe'])
def test_main_binds_in_wsl_without_windows_python(monkeypatch, capsys, win_py):
    ran, called = relay(monkeypatch, 'Linux version 5.15.0-Microsoft', win_py)
    monkeypatch.setattr(sys, 'argv', ['wsl_relay.py', '192.168.137.7'])
    wsl_relay.main()
    assert called == [] and ran == [('192.168.137.7', wsl_relay.DEFAULT_PORT, wsl_relay.DEFAULT_BIND)]
    assert capsys.readouterr().out == 'Warning: Windows python.exe not found; attempting to bind directly in WSL.\n'
