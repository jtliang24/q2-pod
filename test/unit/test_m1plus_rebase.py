"""tools/m1plus_rebase.py on synthetic files and test_rebase.py's toy program: no stock file involved."""
import io
import tarfile
import types
import zipfile

import pytest

import m1plus_rebase as mr
import rebase
from test_rebase import Toy

M, Q, P, X = 'mqpx'


def at(rel, text, needle, q2_version=None, nth=0):
    """What the first character of needle's nth occurrence in text is: M, Q, P or X."""
    i = -1
    for _ in range(nth + 1):
        i = text.index(needle, i + 1)
    return chr(mr.classify(rel, text, q2_version)[i])


def test_files():
    text = 'A = 0x401000\n'
    assert at('test/m1plus/x.py', text, '0x') == M and at('tools/release_m1.py', text, '0x') == M
    assert at('patch/m1plus_q2.inc', text, '0x') == Q and at('tools/build.py', text, '0x') == Q
    assert at('tools/m1plus_stock_map.tsv', 'demo\t0x401000\n', '0x') == M


def test_call_sites_q2_are_the_q2s():
    text = ("CALL_SITES: dict = {\n    'q2': {\n        'A': ((0x401048, 0x0, None),),\n    },\n"
            "    'm1plus': {\n        'A': ((0x401064, 0x0, None),),\n    },\n}\n")
    assert at('tools/m1plus.py', text, '0x401048') == Q and at('tools/m1plus.py', text, '0x401064') == M
    assert at('tools/m1plus_ipod.py', text, '0x401048') == M  # only tools/m1plus.py's
    assert mr.call_sites_q2('A = 1\n') is None


C = '''int a = 0x401000;
#if M1PLUS /* V2.1's 0x401010 \\
   continued 0x401014 */
int b = 0x401020;
#if FOO /* 0x401028 */
int c = 0x401024;
#endif
#else
int d = 0x401030;
#endif
#if !M1PLUS
int e = 0x401040;
#elif BAR
int f = 0x401044;
#endif
#ifdef M1PLUS
int g = 0x401050;
#endif
#if M1PLUS && X
int h = 0x401054;
#endif
#endif
int i = 0x401058;'''


@pytest.mark.parametrize('needle,side', [
    ('0x401000', Q), ('0x401010', M), ('0x401014', M), ('0x401020', M), ('0x401028', M), ('0x401024', M), ('0x401030', Q),
    ('0x401040', Q), ('0x401044', M), ('0x401050', Q), ('0x401054', Q), ('0x401058', Q), ('#else', M), ('#endif\n#if !', M)])
def test_c_regions(needle, side):
    assert at('patch/x.c', C, needle) == side


PY = '''if is_m1plus:
    A = 0x401000

    B = 0x401004

else:
    C = 0x401008
if not is_m1plus: D = 0x40100c
elif x:
    E = 0x401010
if is_m1plus and y:
    F = 0x401014
else:
    G = 0x401018
if a or is_m1plus:
    H = 0x40101c
if not m1plus:  # the suites' other name for it
    I = 0x401020
if is_m1plus:
    pass
elif y:
  T = 0x40105c
J = 0x401024
K = (0x401028 if is_m1plus else 0x40102c, f(0x401030))
L = f(x=0x401034 if not is_m1plus else '0x401038', y=a==0x401058)
N = 0x40103c if is_m1plus and z else 0x401040
O = (0x401044,
     0x401048) if is_m1plus else g(0x40104c,
                                    0x401050)  # done 0x401060
R = [s for s in 'a,b' if s] if is_m1plus else 0x401054
while is_m1plus:
    S = 0x401064
if m1plus.takes(zip_path):
    U = 0x401068
if x and not is_m1plus: V = 0x40106c
'''


@pytest.mark.parametrize('needle,side', [
    ('0x401000', M), ('0x401004', M), ('0x401008', Q), ('0x40100c', Q), ('0x401010', M), ('0x401014', M), ('0x401018', M),
    ('0x40101c', M), ('0x401020', Q), ('0x40105c', Q), ('0x401024', M), ('0x401028', M), ('0x40102c', Q), ('0x401030', M),
    ('0x401034', Q), ('0x401038', M), ('0x401058', M), ('0x40103c', M), ('0x401040', M), ('0x401044', M), ('0x401048', M),
    ('0x40104c', Q), ('0x401050', Q), ('0x401060', M), ('0x401054', Q), ('0x401064', M), ('0x401068', M), ('0x40106c', Q)])
def test_python_regions(needle, side):
    assert at('test/m1plus/x.py', PY, needle) == side


def test_python_regions_in_shared_files_and_at_the_text_edges():
    assert at('tools/x.py', PY, '0x401000') == M and at('tools/x.py', PY, '0x401018') == Q and at('tools/x.py', PY, '0x401024') == Q
    text = '0x401000 if is_m1plus else 0x401004'
    assert (at('tools/x.py', text, '0x401000'), at('tools/x.py', text, '0x401004')) == (M, Q)
    assert mr.skip_string("'abc", 0, 1) == 4 and mr.skip_string("ab'", 2, -1) == -1


TAGS = ("# as V1.32's 0x401000, and Q2 0x401004 and 0x401008; V1.36's saver_unlock (0x40100c)\n"
        "# (Q2: 0x401010, M1 Plus: 0x401014) Q2 Pod's 0x401018 V2.1's 0x40101c, the Q2's first one, in order (at 0x401020)\n")


@pytest.mark.parametrize('needle,q2_version,side', [
    ('0x401000', 'V1.36', X), ('0x401000', None, Q), ('V1.32', 'V1.36', X), ('0x401004', 'V1.36', Q), ('0x401008', 'V1.36', Q),
    ("V1.36's", 'V1.36', Q), ('0x40100c', 'V1.36', Q), ('0x401010', None, Q), ('0x401014', None, M), ('0x401018', None, M),
    ('0x40101c', None, M), ('0x401020', None, M)])
def test_tags(needle, q2_version, side):
    assert at('docs/m1plus.md', TAGS, needle, q2_version) == side


def test_tags_in_the_other_models_lines():
    assert at('patch/m1plus_q2.inc', '/* V2.1 0x401020; 0x401024 */', '0x401020') == M
    assert at('patch/m1plus_q2.inc', '/* V2.1 0x401020; 0x401024 */', '0x401024') == Q
    assert at('tools/build.py', '# V2.1 has 0x401020\n', '0x401020') == M


HOMED = '''A = 0x401000
PLAYER_PROFILE: dict = {
    'x': 0x401004,  # (Q2 0x401008) and V2.1's 0x40100c
}
def compile_common():
    gp = 0x401010
    s = """
unindented 0x401018
"""
B = 0x40101c
def patch_player(raw):
    return 0x401014'''


@pytest.mark.parametrize('needle,side', [('0x401000', M), ('0x401004', P), ('0x401008', Q), ('0x40100c', P), ('0x401010', M),
                                         ('0x401018', M), ('0x40101c', M), ('0x401014', P)])
def test_hciplayers_blocks(needle, side):
    assert at('tools/m1plus.py', HOMED, needle) == side


def test_homes(monkeypatch):
    mr.configure('m1', monkeypatch.setattr)
    A = lambda rel: (rebase.about(rel)['home'], rebase.about(rel)['table'])
    assert A('tools/m1plus.py@hciplayer') == ('hciplayer', True) and A('patch/m1plus_peq_player_hooks.c') == ('hciplayer', False)
    assert A('tools/m1plus.py') == ('demo', True) and A('patch/m1plus_ipod.json') == ('demo', True)
    assert A('patch/navigation.c') == ('demo', False) and A('tools/peq.py') == ('hciplayer', True)


def test_shared_lines():
    text = 'M1_GLOBALS = {"a": 0x401000}\nGLOBALS = {"a": 0x401004}\n'
    assert (at('tools/q2remote.py', text, '0x401000'), at('tools/q2remote.py', text, '0x401004')) == (M, Q)
    text = '- **M1 Plus:** `0x401000`\n- **Q2:** `0x401004`\n'
    assert (at('docs/building.md', text, '0x401000'), at('docs/building.md', text, '0x401004')) == (M, Q)


def test_views_mask_the_other_models_lines_and_merge_back():
    rel, text = 'tools/m1plus.py', HOMED + '\n\nC = 0x401020 if m1plus else 0x401024\n'
    codes = mr.classify(rel, text)
    seen, segs = mr.views(rel, text, codes, 'm1')
    assert list(seen) == [rel, rel + '@hciplayer']
    assert all(v.count('\n') == text.count('\n') for v in seen.values())
    assert '0x401004' not in seen[rel] and '0x401004' in seen[rel + '@hciplayer'] and '0x401008' not in seen[rel + '@hciplayer']
    assert '0x401020' in seen[rel] and '0x401024' not in seen[rel] and not [lit for lit in rebase.literals(seen[rel]) if lit.value == 0x401024]
    assert mr.merge(text, segs, seen) == text
    edited = {rel: seen[rel].replace('0x401020', '0x4010200'), rel + '@hciplayer': seen[rel + '@hciplayer'].replace('0x401004', '0x9')}
    assert mr.merge(text, segs, edited) == text.replace('0x401020', '0x4010200').replace('0x401004', '0x9')
    q2, segs = mr.views(rel, text, codes, 'q2')
    assert list(q2) == [rel] and '0x401008' in q2[rel] and '0x401024' in q2[rel] and '0x401000' not in q2[rel]
    assert mr.merge(text, segs, {rel: q2[rel].replace('0x401024', '0x401028')}) == text.replace('0x401024', '0x401028')
    assert mr.views('x.py', '', mr.classify('x.py', ''), 'm1') == ({}, [[]])


def test_scope_skips_history_and_the_unit_suites():
    texts = {'docs/m1plus-progress.md': 'V2.1 0x401000', 'docs/m1plus-validation-1.5.0.md': '0x401000', 'docs/m1plus.md': '0x401000',
             'test/unit/test_m1plus.py': '0x401000', 'tools/m1plus_rebase.py': '0x401000', 'patch/home.c': '0x401000\n',
             'patch/coverflow.c': '#if M1PLUS\n0x401000\n#endif\n', 'tools/m1plus_stock_map.tsv': '# V2.1\n',
             'patch/m1plus_q2.inc': '0x401004\n'}
    m1, cuts = mr.scope(texts, 'm1')
    assert sorted(m1) == ['docs/m1plus.md', 'patch/coverflow.c', 'tools/m1plus_stock_map.tsv'] and sorted(cuts) == sorted(m1)
    q2, _ = mr.scope(texts, 'q2')
    assert sorted(q2) == ['patch/m1plus_q2.inc']


@pytest.fixture
def toy():
    old, new = Toy(), Toy(order=('alpha', 'two', 'one', 'beta', 'gamma'), pad=3, shift=0x100, slot=1)
    return types.SimpleNamespace(old=old, new=new, mp=rebase.Map(old.elf, new.elf))


A64, B64 = 'a' * 64, 'b' * 64
M1PLUS = f'''M1PLUS_ZIP_SHA = '{A64}'
INPUTS = {{M1PLUS_ZIP_SHA: ('M1 Plus Firmware V2.1/update.bin', 1)}}
ONE = 0x401048  # V1.36 and V2.1 stay prose
CALL_SITES = {{
    'q2': {{
        'ONE': 0x401048,  # V1.36's static
        'LUI': (0x401068, 0x3c040040),
    }},
    'm1plus': {{
        'ONE': 0x401048,
        'LUI': (0x401068, 0x3c040040),
    }},
}}
check(version == 'V2.1', 'V2.1 only')
'''
SUITE = 'ONE = 0x401048 if is_m1plus else 0x401048\n'
MAP = "# Our names, at stock V2.1's addresses\nbinary\taddress\tsize\tname\twhat\ndemo\t0x401048\t0x1c\tone\tthe toy's static\n"


def tree(monkeypatch, tmp_path, toy, side, versions):
    """tmp_path as the repo, holding the M1's files, with rebase.py pointed at side and the toy's map."""
    files = {'tools/m1plus.py': M1PLUS, 'test/m1plus/x.py': SUITE, 'tools/m1plus_stock_map.tsv': MAP}
    for rel, text in files.items():
        (tmp_path/rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path/rel).write_text(text)
    monkeypatch.setattr(mr, 'ROOT', tmp_path)
    monkeypatch.setattr(rebase, 'ROOT', tmp_path)
    mr.configure(side, monkeypatch.setattr)
    monkeypatch.setattr(rebase, 'tracked', lambda: list(files))
    monkeypatch.setattr(rebase, 'open_maps', lambda old, new: {'demo': toy.mp})
    folder = 'M1 Plus Firmware' if side == 'm1' else 'Q2 Firmware'
    stock = lambda v, sha: types.SimpleNamespace(version=v, member=f'{folder} {v}/update.bin', hashes=lambda: {sha: 'the ZIP'})
    return stock(versions[0], A64), stock(versions[1], B64)


def test_an_m1_run_moves_only_the_m1s_lines(monkeypatch, tmp_path, toy, capsys):
    old, new = tree(monkeypatch, tmp_path, toy, 'm1', ('V2.1', 'V2.3'))
    assert rebase.check_tree(old, new) == 2  # the map's version, and the M1's lui by the word beside it
    assert "tools/m1plus.py:11: 0x401068 is demo's" in capsys.readouterr().out
    rebase.apply(old, new)
    assert (tmp_path/'tools/m1plus.py').read_text() == (
        M1PLUS.replace(A64, B64).replace('V2.1/update.bin', 'V2.3/update.bin').replace("'V2.1'", "'V2.3'")
        .replace('ONE = 0x401048', 'ONE = 0x401080')
        .replace("'ONE': 0x401048,\n        'LUI': (0x401068, 0x3c040040),\n    },\n}", "'ONE': 0x401080,\n        'LUI': (0x401058, 0x3c040040),\n    },\n}"))
    assert (tmp_path/'test/m1plus/x.py').read_text() == 'ONE = 0x401080 if is_m1plus else 0x401048\n'
    assert (tmp_path/'tools/m1plus_stock_map.tsv').read_text() == MAP.replace("V2.1's", "V2.3's").replace('0x401048', '0x401080')
    assert 'files rewritten' in capsys.readouterr().out
    assert rebase.check_tree(old, new) == 0


def test_a_q2_run_moves_only_the_q2s_lines(monkeypatch, tmp_path, toy, capsys):
    old, new = tree(monkeypatch, tmp_path, toy, 'q2', ('V1.36', 'V1.39'))
    assert rebase.check_tree(old, new) == 1
    assert "tools/m1plus.py:7: 0x401068 is demo's" in capsys.readouterr().out
    rebase.apply(old, new)
    assert (tmp_path/'tools/m1plus.py').read_text() == M1PLUS.replace("'ONE': 0x401048,  # V1.36's", "'ONE': 0x401080,  # V1.39's").replace(
        "'LUI': (0x401068, 0x3c040040),\n    },\n    'm1plus'", "'LUI': (0x401058, 0x3c040040),\n    },\n    'm1plus'")
    assert (tmp_path/'test/m1plus/x.py').read_text() == 'ONE = 0x401048 if is_m1plus else 0x401080\n'
    assert (tmp_path/'tools/m1plus_stock_map.tsv').read_text() == MAP
    assert rebase.check_tree(old, new) == 0


def test_m1_pins():
    old = types.SimpleNamespace(version='V2.1', member='M1 Plus Firmware V2.1/update.bin')
    new = types.SimpleNamespace(version='V2.3', member='M1 Plus Firmware V2.3/update.bin')
    hashes = ({A64: 'the update.bin'}, {B64: 'the update.bin'})
    text = f"BIN = '{A64}'\nV2.1's demo, 'V2.1', b\"V2.1\", 'V2.1 only', \"V2.1's page\"\n'M1 Plus Firmware V2.1/update.bin'\n"
    assert mr.m1_pins(text, old, new, hashes) == (
        f"BIN = '{B64}'\nV2.1's demo, 'V2.3', b\"V2.3\", 'V2.1 only', \"V2.1's page\"\n'M1 Plus Firmware V2.3/update.bin'\n", [])
    table = "# at stock V2.1's addresses\nbinary\taddress\tsize\tfunction\tV2.1\n"
    assert mr.m1_pins(table, old, new, hashes)[0] == table.replace("V2.1's", "V2.3's")
    assert mr.m1_pins(text, old, old, hashes)[0] == text.replace(A64, B64)


def test_configure(monkeypatch):
    mr.configure('q2', monkeypatch.setattr)
    assert rebase.TABLES == () and not rebase.STOCK_SITES.exists() and rebase.STOCK_MAP.name == 'stock_map.tsv'
    assert rebase.pins is mr.UPSTREAM['pins'] and rebase.Stock is mr.Stock and 'test/unit/test_m1plus.py' in rebase.SKIPPED
    mr.configure('m1', monkeypatch.setattr)
    assert rebase.TABLES == mr.M1_TABLES and rebase.STOCK_MAP.name == 'm1plus_stock_map.tsv' and rebase.pins is mr.m1_pins
    assert mr.site_table('demo\t0x1\t0x4\tf\tx; tools/m1plus.py@hciplayer PLAYER_PROFILE\n') == 'demo\t0x1\t0x4\tf\tx; tools/m1plus.py PLAYER_PROFILE\n'


def stock_zip(path, folder, member='update.bin'):
    """A ZIP laid out as the M1's, with nothing of a firmware in it."""
    tar = io.BytesIO()
    with tarfile.open(fileobj=tar, mode='w') as t:
        for name, data in (('firmware_v20.info', b'Shanling M1 Plus\nV2.1\n'), ('recovery-update/rootfs.squashfs', b'')):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr(f'{folder}/{member}', tar.getvalue())
    return path, tar.getvalue()


def test_an_m1_zips_update_bin_opens(tmp_path):
    path, tar = stock_zip(tmp_path/'m1.zip', 'M1 Plus Firmware V2.1')
    stock = mr.Stock(path, tmp_path)
    assert (stock.version, stock.member) == ('V2.1', 'M1 Plus Firmware V2.1/update.bin')
    assert stock.member_sha == __import__('hashlib').sha256(tar).hexdigest()
    with pytest.raises(ValueError, match='no single update.tar or update.bin'):
        mr.Stock(stock_zip(tmp_path/'other.zip', 'f', 'update.img')[0], tmp_path)
