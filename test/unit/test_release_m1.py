"""tools/release_m1.py with fake builds and a fake gh: nothing is packaged for real or sent anywhere."""
import hashlib
import io
import json
import pathlib
import re
import subprocess
import tarfile
import zipfile

import pytest

import release_m1


def sha(data):
    return hashlib.sha256(data).hexdigest()


def md5(data):
    return hashlib.md5(data).hexdigest()


NAME, TAG = '1.2.2-m1.1', 'V1221'
ASSET = f'M1Plus.Firmware.{NAME}.zip'
MEMBERS = ['firmware_v20.info', 'recovery-update', 'recovery-update/xImage', 'recovery-update/rootfs.squashfs']
KERNEL, ROOTFS = b'kernel', b'rootfs'
INFO = (f'Shanling M1 Plus\n{TAG}\n{md5(KERNEL)} recovery-update/xImage\n'
        f'{md5(ROOTFS)} recovery-update/rootfs.squashfs\n')


def update_bin(path, info=INFO, members=MEMBERS, dirs=('recovery-update',)):
    contents = {'firmware_v20.info': info.encode(), 'recovery-update/xImage': KERNEL,
                'recovery-update/rootfs.squashfs': ROOTFS}
    with tarfile.open(path, 'w') as t:
        for name in members:
            entry = tarfile.TarInfo(name)
            if name in dirs:
                entry.type = tarfile.DIRTYPE
                t.addfile(entry)
            else:
                entry.size = len(contents[name])
                t.addfile(entry, io.BytesIO(contents[name]))


def built(directory, manifest=None, **tar):
    directory.mkdir(parents=True, exist_ok=True)
    (directory/'rootfs.squashfs').write_bytes(ROOTFS)
    update_bin(directory/'update.bin', **tar)
    fields = {**dict(model=release_m1.MODEL, release=NAME, version=TAG, input_sha256=release_m1.M1PLUS_ZIP_SHA,
                  stock_demo_sha256=release_m1.M1PLUS_DEMO_SHA, logo_source='stock', rootfs_sha256=sha(ROOTFS),
                  kernel_sha256=sha(KERNEL), update_sha256=sha((directory/'update.bin').read_bytes())),
              **(manifest or {})}
    (directory/'manifest.json').write_text(json.dumps(fields))
    return directory


@pytest.fixture
def gates(monkeypatch):
    """Every test/m1plus/gates.py run validate started, as (args, check)."""
    calls = []
    monkeypatch.setattr(subprocess, 'run', lambda args, check: calls.append((args, check)))
    return calls


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """release_m1's module globals pointed at a temporary checkout whose changelog tops with 1.2.2-m1.1."""
    (tmp_path/'docs').mkdir()
    (tmp_path/release_m1.CHANGELOG).write_text(f'# M1 Plus changelog\n\n- **{NAME}**: One. Two.\n- **1.2.1-m1.1**: Old.\n')
    monkeypatch.setattr(release_m1, 'ROOT', tmp_path)
    monkeypatch.setattr(release_m1, 'VERSION', '1.2.2')
    monkeypatch.setattr(release_m1, 'source_sha256', lambda: 'source')
    return tmp_path


@pytest.mark.parametrize('name,tag', [('1.2.2-m1.1', 'V1221'), ('9.0.7-m1.9', 'V9079')])
def test_m1_tag(name, tag):
    assert release_m1.m1_tag(name) == tag


@pytest.mark.parametrize('name', ['1.2.2-m1.0', '1.2.2-m1.10', '1.22.2-m1.1', '1.2.2', '1.2.2-m2.1', 'x1.2.2-m1.1'])
def test_m1_tag_refuses_other_names(name):
    with pytest.raises(ValueError, match='^' + re.escape(f'{name}: not an M1 release name (x.y.z-m1.n, n 1-9)') + '$'):
        release_m1.m1_tag(name)


def test_asset():
    assert release_m1.asset(NAME) == ASSET


def test_release_name_is_the_top_entry(repo):
    assert release_m1.release_name() == NAME


def test_release_name_needs_an_entry(repo):
    (repo/release_m1.CHANGELOG).write_text('# M1 Plus changelog\n\n**1.2.2-m1.1**: not a bullet.\n')
    with pytest.raises(ValueError, match='^' + re.escape('docs/m1plus-changelog.md has no - **<version>-m1.<n>**: entry') + '$'):
        release_m1.release_name()


def test_release_name_needs_an_m1_name(repo):
    (repo/release_m1.CHANGELOG).write_text('- **1.2.2**: One.\n')
    with pytest.raises(ValueError, match='^1.2.2: not an M1 release name'):
        release_m1.release_name()


def test_release_name_needs_this_version(repo, monkeypatch):
    monkeypatch.setattr(release_m1, 'VERSION', '1.2.3')
    with pytest.raises(ValueError, match='^' + re.escape(f'docs/m1plus-changelog.md: the top entry {NAME} is not for VERSION 1.2.3') + '$'):
        release_m1.release_name()


def test_notes_one_bullet_a_sentence(repo):
    (repo/release_m1.CHANGELOG).write_text(f'- **{NAME}**: Covers load. **Coverflow** opens faster! "Wake" works? '
                                           'It stays on, e.g. after a restart, as in 1.6.3. Done.\n- **1.2.1-m1.1**: Old.\n')
    assert release_m1.notes(NAME) == (f'**{NAME}**\n- Covers load.\n- **Coverflow** opens faster!\n- "Wake" works?\n'
                                      '- It stays on, e.g. after a restart, as in 1.6.3.\n- Done.')


def test_notes_nested_bullets_as_written(repo):
    (repo/release_m1.CHANGELOG).write_text(f'- **{NAME}**:\n  - One. Two.\n    - Deeper.\n\n- **1.2.1-m1.1**:\n  - Old.\n')
    assert release_m1.notes(NAME) == f'**{NAME}**\n- One. Two.\n  - Deeper.'


def test_notes_nested_bullets_to_the_end_of_the_file(repo):
    (repo/release_m1.CHANGELOG).write_text(f'- **1.2.3-m1.1**:\n  - Newer.\n- **{NAME}**:\n  - Last.')
    assert release_m1.notes(NAME) == f'**{NAME}**\n- Last.'


def test_notes_needs_the_entry(repo):
    with pytest.raises(StopIteration):
        release_m1.notes('1.0.0-m1.1')


def test_release_body(repo):
    out = repo/'out'
    built(out/'m1plus')
    manifest = json.loads((out/'m1plus/manifest.json').read_text())
    body = release_m1.release_body(out, dict(tag=NAME, assets={ASSET: 'abc'}))
    assert body == '\n'.join([
        f'**{NAME}**\n- One.\n- Two.', '', 'Q2 Pod 1.2.2 for the Shanling M1 Plus, built on its stock firmware V2.3.', '',
        'Install, on stock V2.3 or any Q2 Pod build:',
        f'1. Unzip `{ASSET}` and copy `update.bin` to the root of the card.',
        '2. Open **System settings → System Update → TF card update**, and leave the card in until the player restarts.',
        '', "Back to stock: put Shanling's V2.3 `update.bin` at the root of the card and run the same TF card update.", '',
        'SHA-256:', f'- {ASSET}: `abc`', f'- update.bin ({TAG}): `{manifest["update_sha256"]}`']) + '\n'


@pytest.mark.parametrize('stock', [release_m1.M1PLUS_ZIP_SHA, release_m1.M1PLUS_BIN_SHA])
def test_validate_runs_the_release_gates(tmp_path, gates, stock):
    d = built(tmp_path/'out/m1plus', dict(input_sha256=stock))
    release_m1.validate(d, NAME)
    assert gates == [([release_m1.sys.executable, release_m1.ROOT/'test/m1plus/gates.py', d, '--release',
                       '--out', tmp_path/'out/gates'], True)]


def test_validate_refuses_a_name(tmp_path, gates):
    with pytest.raises(ValueError, match='^1.2.2: not an M1 release name'):
        release_m1.validate(built(tmp_path/'b'), '1.2.2')
    assert not gates


@pytest.mark.parametrize('field,value,message', [
    ('model', 'Shanling Q2', '^Wrong release identity$'),
    ('release', '1.2.2-m1.2', '^Wrong release identity$'),
    ('version', 'V1222', '^Wrong release identity$'),
    ('dev', True, '^Wrong release identity$'),
    ('input_sha256', 'x', '^Wrong stock identity$'),
    ('stock_demo_sha256', 'x', '^Wrong stock identity$'),
    ('logo_source', 'assets/boot-logo.jpg', "^A release keeps V2.3's own splash$"),
    ('rootfs_sha256', 'x', 'rootfs.squashfs: hash mismatch$'),
    ('update_sha256', 'x', 'update.bin: hash mismatch$'),
    ('kernel_sha256', 'x', '^Update payload mismatch$'),
])
def test_validate_refuses_a_manifest(tmp_path, gates, field, value, message):
    d = built(tmp_path/'b', {field: value})
    with pytest.raises(ValueError, match=message):
        release_m1.validate(d, NAME)
    assert not gates


def test_validate_refuses_other_members(tmp_path, gates):
    with pytest.raises(ValueError, match='^Unexpected update members$'):
        release_m1.validate(built(tmp_path/'b', members=MEMBERS[::-1]), NAME)
    assert not gates


@pytest.mark.parametrize('member,message', [('firmware_v20.info', '^Missing firmware identity$'),
                                            ('recovery-update/xImage', '^Missing recovery-update/xImage$'),
                                            ('recovery-update/rootfs.squashfs', '^Missing recovery-update/rootfs.squashfs$')])
def test_validate_refuses_a_member_that_is_not_a_file(tmp_path, gates, member, message):
    d = built(tmp_path/'b', dirs=('recovery-update', member))
    with pytest.raises(ValueError, match=message):
        release_m1.validate(d, NAME)
    assert not gates


@pytest.mark.parametrize('info', [
    'Shanling Q2\nV1221\nx\ny\n',
    INFO.replace(TAG, 'V1222'),
    f'Shanling M1 Plus\n{TAG}\n{md5(KERNEL)} recovery-update/xImage\n',
    INFO + 'more\n',
])
def test_validate_refuses_a_wrong_identity(tmp_path, gates, info):
    with pytest.raises(ValueError, match='^Wrong update identity$'):
        release_m1.validate(built(tmp_path/'b', info=info), NAME)
    assert not gates


@pytest.mark.parametrize('line2,line3', [
    (f'{md5(b"x")} recovery-update/xImage', f'{md5(ROOTFS)} recovery-update/rootfs.squashfs'),
    (f'{md5(KERNEL)} other', f'{md5(ROOTFS)} recovery-update/rootfs.squashfs'),
    (f'{md5(KERNEL)} recovery-update/xImage', f'{md5(ROOTFS)} recovery-update/xImage'),
])
def test_validate_refuses_wrong_checksum_lines(tmp_path, gates, line2, line3):
    with pytest.raises(ValueError, match='^Update payload mismatch$'):
        release_m1.validate(built(tmp_path/'b', info=f'Shanling M1 Plus\n{TAG}\n{line2}\n{line3}\n'), NAME)
    assert not gates


def test_archive_bytes(tmp_path):
    a, b = built(tmp_path/'a'), built(tmp_path/'b')
    (a/'rootfs.squashfs').write_bytes(b'not packed')
    data = release_m1.archive_bytes(a)
    assert data == release_m1.archive_bytes(b)  # same files, same bytes: no timestamps or modes of their own
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert z.namelist() == ['update.bin', 'manifest.json']
        assert all(i.date_time == (2026, 1, 1, 0, 0, 0) and i.compress_type == zipfile.ZIP_DEFLATED and
                   i.external_attr == 0o100644 << 16 for i in z.infolist())
        assert z.read('update.bin') == (a/'update.bin').read_bytes()
        assert z.read('manifest.json') == (a/'manifest.json').read_bytes()


class Packaging:
    def __init__(self, monkeypatch, sources=('source',) * 2, revisions=('rev\n',) * 2, repeat=None, manifest=None):
        self.calls, self.builds, self.validated = [], [], []
        sources, revisions = iter(sources), iter(revisions)
        def run(*args):
            self.calls.append(args)
            return next(revisions)
        def builder(stock, directory, logo, m1_release):
            self.builds.append((stock, directory, logo, m1_release))
            built(directory, manifest if directory.name.endswith('-repeat') else None)
            if repeat and directory.name.endswith('-repeat'):
                (directory/'update.bin').write_bytes(repeat)
        monkeypatch.setattr(release_m1, 'run', run)
        monkeypatch.setattr(release_m1, 'build', builder)
        monkeypatch.setattr(release_m1, 'validate', lambda d, name: self.validated.append((d, name)))
        monkeypatch.setattr(release_m1, 'source_sha256', lambda: next(sources))


def test_package(repo, monkeypatch, tmp_path, capsys):
    p = Packaging(monkeypatch)
    out = tmp_path/'nested/release'
    release_m1.package(pathlib.Path('stock.zip'), out)
    assert p.calls == [('git', '-C', repo, 'rev-parse', 'HEAD')] * 2
    logo = repo/'assets/boot-logo.jpg'
    assert p.builds == [(pathlib.Path('stock.zip'), out/'m1plus', logo, (NAME, TAG)),
                        (pathlib.Path('stock.zip'), out/'m1plus-repeat', logo, (NAME, TAG))]
    assert p.validated == [(out/'m1plus', NAME)]
    data = (out/ASSET).read_bytes()
    assert data == release_m1.archive_bytes(out/'m1plus')
    assert (out/'SHA256SUMS').read_text() == f'{sha(data)}  {ASSET}\n'
    record = json.loads((out/'release.json').read_text())
    assert record == dict(tag=NAME, revision='rev', source_sha256='source', assets={ASSET: sha(data)})
    assert (out/'release.json').read_text().endswith('}\n') and '\n  "tag"' in (out/'release.json').read_text()
    assert (out/'release-notes.md').read_text() == release_m1.release_body(out, record)
    assert capsys.readouterr().out == f'{NAME} ({TAG}) validated and reproducible: {out}\n'


def test_package_wants_a_fresh_directory(repo, monkeypatch, tmp_path):
    p = Packaging(monkeypatch)
    with pytest.raises(ValueError, match='^Release output must be a fresh directory$'):
        release_m1.package(pathlib.Path('stock.zip'), tmp_path)
    assert not p.calls


def test_package_wants_a_release_name_first(repo, monkeypatch, tmp_path):
    # refused before the output folder is made, so a rerun with a fixed changelog finds it fresh
    p = Packaging(monkeypatch)
    monkeypatch.setattr(release_m1, 'VERSION', '1.2.3')
    with pytest.raises(ValueError, match='is not for VERSION 1.2.3$'):
        release_m1.package(pathlib.Path('stock.zip'), tmp_path/'out')
    assert not (tmp_path/'out').exists() and not p.calls


def test_package_wants_identical_builds(repo, monkeypatch, tmp_path):
    p = Packaging(monkeypatch, repeat=b'other')
    with pytest.raises(ValueError, match='^Non-reproducible update.bin$'):
        release_m1.package(pathlib.Path('stock.zip'), tmp_path/'out')
    assert p.validated and not (tmp_path/'out'/ASSET).exists()


def test_package_wants_identical_zips(repo, monkeypatch, tmp_path):
    Packaging(monkeypatch, manifest=dict(extra=1))
    with pytest.raises(ValueError, match='^Non-reproducible ZIP$'):
        release_m1.package(pathlib.Path('stock.zip'), tmp_path/'out')
    assert not (tmp_path/'out'/ASSET).exists()


@pytest.mark.parametrize('kwargs', [dict(sources=('a', 'b')), dict(revisions=('a', 'b'))])
def test_package_wants_a_steady_source(repo, monkeypatch, tmp_path, kwargs):
    Packaging(monkeypatch, **kwargs)
    with pytest.raises(ValueError, match='^Source changed during release build$'):
        release_m1.package(pathlib.Path('stock.zip'), tmp_path/'out')
    assert not (tmp_path/'out/release.json').exists()


def packaged(root):
    out = root/'package'
    data = release_m1.archive_bytes(built(out/'m1plus'))
    (out/ASSET).write_bytes(data)
    (out/'SHA256SUMS').write_text(f'{sha(data)}  {ASSET}\n')
    (out/'release.json').write_text(json.dumps(dict(tag=NAME, revision='rev', source_sha256='source',
                                                    assets={ASSET: sha(data)})))
    return out


class Gh:
    def __init__(self, monkeypatch, out, releases='[]', corrupt=False):
        self.calls, self.out, self.releases, self.corrupt = [], out, releases, corrupt
        monkeypatch.setattr(release_m1, 'run', self)

    def __call__(self, *args):
        self.calls.append(args)
        if args[4:5] == ('list',):
            return self.releases
        if 'download' in args:
            (pathlib.Path(args[-1])/ASSET).write_bytes(b'bad' if self.corrupt else (self.out/ASSET).read_bytes())
        return ''


PREFIX = ('gh', '--repo', release_m1.REPO, 'release')


def test_upload_draft(repo, monkeypatch, capsys):
    out = packaged(repo)
    gh = Gh(monkeypatch, out)
    release_m1.upload(out)
    assert gh.calls[0] == (*PREFIX, 'list', '--limit', '1000', '--json', 'tagName,isDraft')
    assert gh.calls[1] == (*PREFIX, 'create', NAME, '--draft', '--target', 'rev', '--title', f'{NAME} (M1 Plus)',
                           '--notes-file', out/'release-notes.md')
    assert gh.calls[2] == (*PREFIX, 'upload', NAME, out/ASSET, '--clobber')
    assert gh.calls[3][:6] == (*PREFIX, 'download', NAME) and gh.calls[3][6] == '--dir' and len(gh.calls) == 4
    assert not pathlib.Path(gh.calls[3][7]).exists()  # the download's folder goes with the check
    record = json.loads((out/'release.json').read_text())
    assert (out/'release-notes.md').read_text() == release_m1.release_body(out, record)
    assert capsys.readouterr().out == f'Verified draft: https://github.com/{release_m1.REPO}/releases/tag/{NAME}\n'


def test_upload_publish(repo, monkeypatch, capsys):
    out = packaged(repo)
    gh = Gh(monkeypatch, out)
    release_m1.upload(out, publish=True)
    assert gh.calls[-1] == (*PREFIX, 'edit', NAME, '--draft=false') and len(gh.calls) == 5
    assert capsys.readouterr().out == f'Published: https://github.com/{release_m1.REPO}/releases/tag/{NAME}\n'


def test_upload_updates_a_draft(repo, monkeypatch):
    out = packaged(repo)
    gh = Gh(monkeypatch, out, json.dumps([{'tagName': 'old', 'isDraft': False}, {'tagName': NAME, 'isDraft': True}]))
    release_m1.upload(out)
    assert gh.calls[1][4:6] == ('edit', NAME)


def test_upload_never_overwrites_a_published_release(repo, monkeypatch):
    out = packaged(repo)
    gh = Gh(monkeypatch, out, json.dumps([{'tagName': NAME, 'isDraft': False}]))
    with pytest.raises(ValueError, match='^Refusing to overwrite a published release$'):
        release_m1.upload(out)
    assert len(gh.calls) == 1


def test_upload_checks_what_landed(repo, monkeypatch):
    out = packaged(repo)
    gh = Gh(monkeypatch, out, corrupt=True)
    with pytest.raises(ValueError, match=f'^Remote asset mismatch: {re.escape(ASSET)}$'):
        release_m1.upload(out, publish=True)
    assert not any('--draft=false' in c for c in gh.calls)


@pytest.mark.parametrize('change,message', [
    (dict(tag='1.2.1-m1.1'), '^Wrong release source/tag$'),
    (dict(source_sha256='other'), '^Wrong release source/tag$'),
    (dict(assets={ASSET: 'x', 'extra.zip': 'y'}), '^Wrong release assets$'),
    (dict(assets={ASSET: 'x'}), '^Release ZIP mismatch$'),
])
def test_upload_checks_the_record_first(repo, monkeypatch, change, message):
    out = packaged(repo)
    record = json.loads((out/'release.json').read_text())
    (out/'release.json').write_text(json.dumps({**record, **change}))
    gh = Gh(monkeypatch, out)
    with pytest.raises(ValueError, match=message):
        release_m1.upload(out)
    assert not gh.calls


def test_upload_wants_the_build_tree_unchanged(repo, monkeypatch):
    out = packaged(repo)
    (out/'m1plus/update.bin').write_bytes(b'other')
    gh = Gh(monkeypatch, out)
    with pytest.raises(ValueError, match='^Release ZIP mismatch$'):
        release_m1.upload(out)
    assert not gh.calls


def test_upload_wants_the_checksums_unchanged(repo, monkeypatch):
    out = packaged(repo)
    (out/'SHA256SUMS').write_text('x  other.zip\n')
    gh = Gh(monkeypatch, out)
    with pytest.raises(ValueError, match='^Release checksums mismatch$'):
        release_m1.upload(out)
    assert not gh.calls
