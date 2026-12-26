#!/usr/bin/env python3
"""tools/release_m1.py's names, identity checks and failure paths, without network access or proprietary firmware."""
import json
import pathlib
import subprocess
import tempfile
from unittest.mock import patch
import sys; sys.path.insert(0, sys.path[0] + '/../tools')  # tools/ first
import build
import m1plus
import release_m1 as r

# The tag: V, VERSION's digits and the M1 revision. Never a Q2 tag, a --dev one or another release's.
assert r.m1_tag('1.2.2-m1.1') == 'V1221' and r.m1_tag('1.3.9-m1.9') == 'V1399'
for bad in ('1.2.2', '1.2.2-m1.0', '1.2.2-m1.10', '1.2.2-m2.1', '1.2.22-m1.1', 'V1221'):
    try: r.m1_tag(bad)
    except ValueError: pass
    else: raise AssertionError(f'Accepted {bad}')
tags = {r.m1_tag(f'{x}.{y}.{z}-m1.{n}') for x in range(10) for y in range(10) for z in range(10) for n in range(1, 10)}
dev = {t for n in range(1, 36**3) for t in (build.dev_tag(n), m1plus.m1_dev_tag(n))}
assert len(tags) == 9000 and all(len(t) == 5 for t in tags)
assert not tags & dev and not tags & {f'V{x}{y}{z}{e}' for x in range(10) for y in range(10) for z in range(10) for e in 'SIM'}

with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp)
    (root/'docs').mkdir()
    changelog = root/r.CHANGELOG
    patch('release_m1.ROOT', root).start()
    v = build.VERSION
    # The top entry names the release, and must carry VERSION.
    changelog.write_text(f'# M1 Plus changelog\n\n- **{v}-m1.2**: Two. Three.\n- **{v}-m1.1**: One.\n')
    assert r.release_name() == f'{v}-m1.2' and r.notes(f'{v}-m1.2') == f'**{v}-m1.2**\n- Two.\n- Three.'
    for text in ('# M1 Plus changelog\n', '- **0.0.1-m1.1**: Old.\n', f'- **{v}**: Q2 style.\n'):
        changelog.write_text(text)
        try: r.release_name()
        except ValueError: pass
        else: raise AssertionError(f'Accepted {text!r}')
    # A nested entry keeps its bullets as written, one level out, up to the next entry.
    changelog.write_text(f'- **{v}-m1.1**:\n  - A.\n    - B.\n- **0.0.1-m1.1**: Old.\n')
    name = r.release_name()
    assert r.notes(name) == f'**{name}**\n- A.\n  - B.'

    # validate(): the release's identity, then the stock's, then the splash; then the files (absent here).
    good = dict(model=r.MODEL, release=name, version=r.m1_tag(name), dev=False, update_repo=r.REPO,
                input_sha256=m1plus.M1PLUS_BIN_SHA, stock_demo_sha256=m1plus.M1PLUS_DEMO_SHA, logo_source='stock')
    d = root/'build'
    d.mkdir()
    for change, error in ((dict(), None), (dict(input_sha256=m1plus.M1PLUS_ZIP_SHA), None),
                          (dict(model='Shanling Q2'), 'release identity'), (dict(version='V122S'), 'release identity'),
                          (dict(dev=21), 'release identity'), (dict(release=f'{v}-m1.2'), 'release identity'),
                          (dict(update_repo='DiamondBond/q2-pod'), 'Network Update fetches'),
                          (dict(input_sha256=build.Q2_TAR_SHA), 'stock identity'),
                          (dict(stock_demo_sha256=build.DEMO_SHA), 'stock identity'), (dict(logo_source='custom'), 'splash')):
        (d/'manifest.json').write_text(json.dumps(good | change))
        try:
            r.validate(d, name)
        except FileNotFoundError:
            assert error is None, change  # past the identity checks: no rootfs.squashfs here
        except ValueError as e:
            assert error and error in str(e), (change, e)
        else:
            raise AssertionError('validate() passed without a build')

    # package(): a failed or non-reproducible build leaves no release record.
    def fake_build(stock, directory, logo, m1_release=None, flip=False):
        assert m1_release == (name, r.m1_tag(name))
        directory.mkdir()
        (directory/'update.bin').write_bytes(b'b' if flip and directory.name.endswith('repeat') else b'a')
        (directory/'manifest.json').write_text(json.dumps(dict(version=m1_release[1], update_sha256='0')))
    for failure in ('build', 'reproducible'):
        out = root/f'package-{failure}'
        def builder(stock, directory, logo, m1_release=None):
            if failure == 'build' and directory.name.endswith('repeat'): raise ValueError('simulated build failure')
            fake_build(stock, directory, logo, m1_release, flip=True)
        with patch('release_m1.build', side_effect=builder), patch('release_m1.validate'), \
             patch('release_m1.run', return_value='revision'):
            try: r.package(pathlib.Path('update.bin'), out)
            except ValueError as e: assert ('simulated' if failure == 'build' else 'Non-reproducible') in str(e), e
            else: raise AssertionError(f'Accepted a {failure} failure')
        assert not (out/'release.json').exists()
    out = root/'package'
    with patch('release_m1.build', side_effect=fake_build), patch('release_m1.validate'), \
         patch('release_m1.run', return_value='revision'):
        r.package(pathlib.Path('update.bin'), out)
    record = json.loads((out/'release.json').read_text())
    assert record['tag'] == name and set(record['assets']) == {'update.bin'} == {r.ASSET}
    assert (out/'update.bin').read_bytes() == b'a' and not (out/'SHA256SUMS').exists()
    body = (out/'release-notes.md').read_text()
    assert body.startswith(f'**{name}**\n- A.\n') and 'Back to stock' in body and 'Network update' in body
    assert f'- update.bin ({r.m1_tag(name)}): `{record["assets"]["update.bin"]}`' in body and 'TF card update' in body

    # upload(): a failed step leaves the release a draft; only a verified one is published.
    data = (out/'update.bin').read_bytes()
    for failure in ('upload', 'download', 'corrupt', 'digest', None):
        calls = []
        def gh(*args):
            calls.append(args)
            command = args[4]
            if command == 'list': return '[]'
            if command == failure: raise subprocess.CalledProcessError(1, args)
            if command == 'download':
                (pathlib.Path(args[-1])/'update.bin').write_bytes(data if failure != 'corrupt' else b'bad')
            if command == 'view':  # GitHub's record, which Network Update installs from
                digest = build.sha(data if failure != 'digest' else b'bad')
                return json.dumps(dict(assets=[dict(name='update.bin', size=len(data), digest=f'sha256:{digest}')]))
            return ''
        with patch('release_m1.run', side_effect=gh):
            try: r.upload(out, True)
            except (ValueError, subprocess.CalledProcessError): assert failure
            else: assert failure is None
        assert all(c[:3] == ('gh', '--repo', r.REPO) for c in calls)
        assert any('--draft=false' in c for c in calls) == (failure is None)
    # --prerelease marks the release, and a draft edited without it loses the mark; only --publish takes it live.
    def upload_calls(existing, **kw):
        calls = []
        def gh(*args):
            calls.append(args)
            if args[4] == 'download': (pathlib.Path(args[-1])/'update.bin').write_bytes(data)
            if args[4] == 'view': return json.dumps(dict(assets=[asset]))
            return json.dumps([dict(tagName=name, isDraft=True)] if existing else []) if args[4] == 'list' else ''
        with patch('release_m1.run', side_effect=gh): r.upload(out, **kw)
        return calls
    asset = dict(name='update.bin', size=len(data), digest=f'sha256:{build.sha(data)}')
    for existing, kw, mark in ((False, dict(), []), (True, dict(), ['--prerelease=false']),
                               (False, dict(prerelease=True), ['--prerelease']),
                               (True, dict(prerelease=True, publish=True), ['--prerelease'])):
        calls = upload_calls(existing, **kw)
        assert calls[1][4] == ('edit' if existing else 'create')
        assert [a for c in calls for a in c if str(a).startswith('--prerelease')] == mark, (kw, calls)
        assert any('--draft=false' in c for c in calls) == kw.get('publish', False)
        assert not any('--latest' in c for c in calls)

    # promote(): only a published pre-release whose asset is still the local update.bin becomes the latest.
    for failure in ('draft', 'full', 'download', 'corrupt', 'size', 'digest', None):
        calls = []
        def gh(*args):
            calls.append(args)
            command = args[4]
            if command == failure: raise subprocess.CalledProcessError(1, args)
            if command == 'download':
                (pathlib.Path(args[-1])/'update.bin').write_bytes(data if failure != 'corrupt' else b'bad')
            if command == 'view' and args[-1] != 'assets':
                return json.dumps(dict(isDraft=failure == 'draft', isPrerelease=failure != 'full'))
            if command == 'view':
                changed = dict(size=dict(size=len(data) + 1), digest=dict(digest=f'sha256:{build.sha(b"bad")}'))
                return json.dumps(dict(assets=[asset | changed.get(failure, {})]))
            return ''
        with patch('release_m1.run', side_effect=gh):
            try: r.promote(out)
            except (ValueError, subprocess.CalledProcessError): assert failure
            else: assert failure is None
        assert all(c[:3] == ('gh', '--repo', r.REPO) for c in calls)
        assert {c[4] for c in calls} <= {'view', 'download', 'edit'}  # nothing created or uploaded again
        edits = [c[5:] for c in calls if c[4] == 'edit']
        assert edits == ([] if failure else [(name, '--prerelease=false', '--latest')]), (failure, edits)

    # A published release is never overwritten, and a changed update.bin fails before GitHub is contacted.
    with patch('release_m1.run', side_effect=lambda *a: json.dumps([dict(tagName=name, isDraft=False)])):
        try: r.upload(out)
        except ValueError as e: assert 'published' in str(e)
        else: raise AssertionError('Overwrote a published release')
    (out/'update.bin').write_bytes(b'changed')
    with patch('release_m1.run') as gh:
        try: r.upload(out)
        except ValueError: pass
        else: raise AssertionError('Accepted a changed update.bin')
        try: r.promote(out)
        except ValueError: pass
        else: raise AssertionError('Promoted a changed update.bin')
        gh.assert_not_called()
print('M1 Plus release: tags, changelog entry, identity checks and build, upload and promote failure paths passed.')
