"""tools/m1plus.py's stock-free half on small synthetic inputs: its tables' resolvers, the player's address audit,
the M1's themes, its asset and page edits, the TagLib cover patch, and the commands behind its names check and
helper link, recorded instead of run. What links against V2.3 (compile_common, compile_payload, patch_player and
build) is test/m1plus's, with a stock image."""
import hashlib
import re
import struct
import sys

import pytest

import build
import ipod
import m1plus
import m1plus_ipod
import peq
import test_build
import thirdparty
from test_build import image
from test_ipod import style_file, w


def m1_t9():
    """V2.3's kb_default_t9 as far as t9_keyboard reads it: its window, its pages' names and langs, its strip."""
    pages = [w(name, **({'lang': lang} if lang else {})) for name, lang in
             (('number', ''), ('symbols', ''), ('lower', 'en_us'), ('upper', ''), ('chinese', 'zh_cn'))]
    return ['keyboard', [0, 219, 100, 261], {'name': 'kb_default_t9', 'style:normal:bg_color': '#333333'},
            [['pages', [0, 40, 100, 221], {'name': 'kb_t9cn', 'active': '4', 'value': '2'}, pages],
             ['candidates', [0, 0, 100, 40], {'name': 'can_didates', 'style:normal:bg_color': '#000000'}, []]]]


def test_the_m1s_mbedtls_has_thread_support_and_its_own_cache(monkeypatch):
    monkeypatch.setattr(thirdparty, 'MBEDTLS_SET', thirdparty.MBEDTLS_SET)  # put back after the M1's
    def keys():
        mbedtls = thirdparty.key('mbedtls', {})
        return mbedtls, thirdparty.key('curl', {'mbedtls': mbedtls}), thirdparty.key('zlib', {})
    assert thirdparty.MBEDTLS_SET == []
    q2 = keys()
    assert m1plus.m1_thirdparty() is thirdparty
    assert thirdparty.MBEDTLS_SET == ['MBEDTLS_THREADING_C', 'MBEDTLS_THREADING_PTHREAD']
    m1 = keys()
    assert m1[0] != q2[0] and m1[1] != q2[1] and m1[2] == q2[2]


def test_m1_t9_keyboard_is_upstreams_in_v23s_window():
    """Upstream's names, pages and rows, so its C finds them; the strip hidden, and under the pages, which are
    over the whole window: V2.3 shows it again at each letter typed."""
    root = ipod.decode(m1plus.t9_keyboard(ipod.encode(m1_t9())))
    strip, panel = root[3]
    assert (root[1], root[2]['name']) == ([0, 219, 100, 261], 'kb_default_t9')  # stock closes it by this name
    assert strip[2] == {'name': 'candidates', 'visible': 'false', 'style:normal:bg_color': '#333333'}  # as the window's
    assert (panel[1], panel[2]['name'], panel[2]['active'], panel[2]['value']) == ([0, 0, 100, 261], 'panel', '0', '0')
    assert {p[2]['name']: p[2].get('lang') for p in panel[3]} == {
        **dict.fromkeys(build.T9_PAGES), 'lower': 'en_us', 'chinese': 'zh_cn'}
    named = {'keyboard_del': 'key:backspace', 'keyboard_space': 'space', 'keyboard_enter': 'action',
             'keyboard_lower': 'page:upper', 'keyboard_upper': 'page:lower'}
    for page, rows in zip(panel[3], build.T9_PAGES.values()):
        assert [r[1] for r in page[3]] == [[0, y, 320, 60] for y in (4, 68, 132, 196)]
        assert [[k[2]['name'] for k in r[3]] for r in page[3]] == [
            [named.get(k, k[0] if isinstance(k, tuple) else k) for k in r] for r in rows]


def test_m1_t9_rows_fill_the_screen_and_line_up():
    pages = ipod.decode(m1plus.t9_keyboard(ipod.encode(m1_t9())))[3][1][3]
    for page in pages:
        ends = []
        for row in page[3]:
            assert row[2]['children_layout'] == 'default(r=1,c=0,xm=2,s=2)'
            x = [2 + sum(k[1][2] + 2 for k in row[3][:i]) for i in range(len(row[3]) + 1)]
            assert x[-1] == 320 and min(k[1][2] for k in row[3]) >= {4: 77, 5: 61}[len(page[3][0][3])], page[2]['name']
            ends.append(x[1:-1])
        assert all(e == ends[0][:len(e)] for e in ends)  # a short last row's keys are under the others


def test_m1_t9_keys_repeat_only_on_delete():
    keys = [n for n in ipod.walk(ipod.decode(m1plus.t9_keyboard(ipod.encode(m1_t9())))) if n[0] == 'button']
    assert {k[2]['name'] for k in keys if 'repeat' in k[2]} == {'key:backspace'}  # a held space is the trackpad's
    assert {(k[2]['name'], k[3][0][2]['image']) for k in keys if k[3]} == {('key:backspace', 'kb_del'), ('space', 'kb_space')}
    assert all(k[2].get('text') or k[3] for k in keys)
    assert {k[2]['name'] for k in keys if k[2]['style'] == 'kb_btn1_style'} == {
        'action', 'page:upper', 'page:lower', 'page:symnum', 'page:symbol'}


@pytest.mark.parametrize('change', [lambda r: r[1].__setitem__(1, 200), lambda r: r[3][0][2].update(name='panel'),
                                    lambda r: r[3][0][3].pop(), lambda r: r[3].pop()])
def test_m1_t9_keyboard_refuses_another_tree(change):
    root = m1_t9()
    change(root)
    with pytest.raises(ValueError, match='^Unexpected T9 keyboard$'):
        m1plus.t9_keyboard(ipod.encode(root))


def test_m1_english_ui_other_pages_keep_their_names_and_take_a_pack_line():
    label = test_build.label
    data = ipod.encode(test_build.ui(label('取消', name='page:chinese'), label('取消', name='opt:《》'), label('plain')))
    root = ipod.decode(m1plus.m1_english_ui('other.bin', data))
    assert [n[2] for n in root[3]] == [{'text': 'Cancel', 'name': 'page:chinese', 'tr_text': 'Cancel'},
                                       {'text': 'Cancel', 'name': 'opt:《》', 'tr_text': 'Cancel'}, {'text': 'plain'}]


def test_m1_english_ui_about_page_keeps_polish():
    label = test_build.label
    data = ipod.encode(test_build.ui(label('a，b')))
    assert test_build.texts(m1plus.m1_english_ui('systemset/screensaver_about.bin', data)) == ['a, b']
    with pytest.raises(ValueError, match=r'^Chinese left in systemset/screensaver_about.bin$'):
        m1plus.m1_english_ui('systemset/screensaver_about.bin', ipod.encode(test_build.ui(label('文件夹'))))


def test_m1_english_ui_refuses_a_file_it_cannot_rewrite():
    data = bytearray(ipod.encode(test_build.ui()))
    data[4 + 31] = 1  # stray byte in the widget type's padding
    with pytest.raises(ValueError, match=r'^x: UI round trip differs$'):
        m1plus.m1_english_ui('x', bytes(data))


def test_web_page_titles_the_transfer_page_for_the_m1():
    path = 'usr/share/web/index.html'
    text = '<title>Shanling Q2</title>\n' + '\n'.join(old for old, _ in build.WEB[path])  # the patch adds the other
    out = m1plus.web_page(path, text.encode())
    assert b'Shanling Q2' not in out and out.count(b'Shanling M1 Plus') == 2
    assert out.replace(b'Shanling M1 Plus', b'Shanling Q2') == build.patch_web(path, text.encode())


def test_web_page_wants_both_titles():
    path = 'usr/share/web/index.html'
    with pytest.raises(ValueError, match=f'^Unexpected {path}: the title$'):
        m1plus.web_page(path, '\n'.join(old for old, _ in build.WEB[path]).encode())


def test_web_page_leaves_the_scripts_as_the_q2s():
    path = 'usr/share/web/js/index.js'
    text = 'Shanling Q2\n' + '\n'.join(old for old, _ in build.WEB[path])
    assert m1plus.web_page(path, text.encode()) == build.patch_web(path, text.encode())


def test_m1_q2cgi_guards_the_m1s_update_bin():
    q2cgi = (build.ROOT/'assets/web/q2cgi').read_bytes()
    out = m1plus.m1_q2cgi(q2cgi)
    assert out != q2cgi and out.replace(b'update.bin', b'update.tar') == q2cgi
    found = re.search(rb'^firmware\(\) \{.*?^\}$', out, re.M | re.S)
    assert found
    guard = found[0]  # test/m1plus/build.py runs it
    assert b'update.tar' not in guard and guard.count(b'update.bin|update.bin.part|q2remote.key|q2remote.key.part)') == 1
    assert guard.count(b'for h in update.bin update.bin.part q2remote.key q2remote.key.part;') == 1


def test_m1_q2cgi_wants_the_q2s_guard():
    with pytest.raises(ValueError, match=r'^Unexpected q2cgi: case \$n in update\.tar\|'):
        m1plus.m1_q2cgi(b'firmware() {\n}\n')


@pytest.mark.parametrize('number,tag', [(1, 'V001m'), (36, 'V010m'), (46655, 'VZZZm')])
def test_m1_dev_tag(number, tag):
    """The Q2's dev tag but its last letter, so no M1 build's tag is a Q2 one."""
    assert m1plus.m1_dev_tag(number) == tag


def test_call_site_words_resolve_each_models_replacements(monkeypatch):
    monkeypatch.setattr(m1plus, 'CALL_SITES', {
        'm1plus': {'A': ((0x400000, 0x11, None), (0x400004, 0x22, 'fn')), 'B': ((0x400010, 0x33, 0x44), (0x400014, 0x66, 'j fn'))},
        'q2': {'C': ((0x500000, 0x55, 'other'),)}})
    ps = {'fn': 0x800100, 'other': 0x900200}
    assert m1plus.call_site_words(True, ps) == [('A', 0x400000, 0x11, 0x11), ('A', 0x400004, 0x22, 0x0c000000 | 0x800100 >> 2),
                                                ('B', 0x400010, 0x33, 0x44), ('B', 0x400014, 0x66, 0x08000000 | 0x800100 >> 2)]
    assert m1plus.call_site_words(False, ps) == [('C', 0x500000, 0x55, 0x0c000000 | 0x900200 >> 2)]


def symbol_table(*rows):
    """readelf -Ws's lines for (name, address, size, bind)."""
    return '\n'.join(f'{i:6}: {address:08x} {size:5} OBJECT  {bind:6} DEFAULT   20 {name}'
                     for i, (name, address, size, bind) in enumerate(rows))


@pytest.fixture
def tables(monkeypatch):
    """m1plus_symbols' tables, a few of each kind: an alias, a private routine, byte and word globals, a stub, a
    raw address, context data under its own name and an alias, and the M1's own context data."""
    for name, value in (('M1PLUS_FUNCTION_ALIASES', {'new_fn': 'old_fn', 'absent_fn': 'nowhere'}),
                        ('M1PLUS_PRIVATE_FUNCTIONS', {'priv_fn': 0x400100}),
                        ('GLOBALS', ['g_byte', 'g_word', 'g_none', 'g_raw']), ('M1PLUS_GLOBALS', ['g_m1']),
                        ('M1PLUS_GLOBAL_ALIASES', {'g_word': 'v21_word'}), ('M1PLUS_RAW_GLOBALS', {'g_raw': 0xa041b8}),
                        ('CONTEXT_DATA', {'ctx_ok': 8, 'ctx_none': 16}), ('M1PLUS_CONTEXT_ALIASES', {'ctx_ok': 'v21_ctx'}),
                        ('M1PLUS_CONTEXT_DATA', {'theTidal': 32})):
        monkeypatch.setattr(m1plus, name, value)
    syms = {'old_fn': 0x400000, 'g_byte': 0xa00000, 'v21_word': 0xa00004, 'g_m1': 0xa00008, 'v21_ctx': 0xa00010,
            'theTidal': 0xa00020, 'g_none': 0xa00030}
    rows = {'g_byte': ('g_byte', 0xa00000, 1, 'GLOBAL'), 'v21_word': ('v21_word', 0xa00004, 4, 'GLOBAL'),
            'g_m1': ('g_m1', 0xa00008, 1, 'GLOBAL'), 'v21_ctx': ('v21_ctx', 0xa00010, 8, 'GLOBAL'),
            'theTidal': ('theTidal', 0xa00020, 32, 'GLOBAL'), 'g_none': ('g_none', 0xa00030, 1, 'LOCAL')}
    return syms, rows


def test_m1plus_symbols(tables):
    """Aliases take their V2.3 name's address; a global or context data V2.3 lacks (a local is not V2.3's export) is a
    stub of its size; a raw global is its fixed address; the V1.32 private routines are the M1's own addresses."""
    syms, rows = tables
    got, stubs = m1plus.m1plus_symbols(syms, symbol_table(*rows.values()))
    assert stubs == [('g_none', 1), ('ctx_none', 16)]
    assert got == {**syms, 'new_fn': 0x400000, 'priv_fn': 0x400100, 'g_word': 0xa00004, 'g_raw': 0xa041b8, 'ctx_ok': 0xa00010}
    assert 'new_fn' not in syms  # a copy


@pytest.mark.parametrize('name,row,message', [
    ('g_m1', None, 'g_m1: no g_m1 in V2.3'),
    ('g_byte', ('g_byte', 0xa00000, 2, 'GLOBAL'), 'g_byte: g_byte is not a byte or word global'),
    ('v21_word', ('v21_word', 0xa00004, 8, 'GLOBAL'), 'g_word: v21_word is not a byte or word global'),
    ('v21_ctx', ('v21_ctx', 0xa00010, 4, 'GLOBAL'), 'ctx_ok: v21_ctx context data size mismatch'),
    ('theTidal', ('theTidal', 0xa00020, 16, 'GLOBAL'), 'theTidal: no 32-byte theTidal in V2.3'),
    ('theTidal', None, 'theTidal: no 32-byte theTidal in V2.3')])
def test_m1plus_symbols_wants_v21s_sizes(tables, name, row, message):
    syms, rows = tables
    rows[name] = row
    with pytest.raises(ValueError, match=f'^{message}$'):
        m1plus.m1plus_symbols(syms, symbol_table(*filter(None, rows.values())))


DEFINES = {'VIEW_LIST': 'list_view', 'ROW_TITLE': 'row_title', 'ICON_PLAY': 'ic_play', 'ROW_CHEVRON': 'chevron',
           'STYLE_CARD': 's_card', 'ABOUT_STYLE': 's_about'}


@pytest.fixture
def v21(tmp_path, monkeypatch):
    """A V2.3 rootfs as unsquashfs unpacks it: a UI page in a subfolder, the three style files (each with one of the
    names), two images; the clang -E of offsets.inc that names them. Both commands recorded."""
    calls = []
    files = {'ui/home/page.bin': ipod.encode(w('page', w('list_view', w('row_title', kind='label')))),
             'styles/default.bin': style_file({('view', 'default', 'normal'): {'bg_color': bytes(4)}}),
             'styles/home_page.bin': style_file({('view', 's_card', 'normal'): {'bg_color': bytes(4)}}),
             'styles/playing_page.bin': style_file({('label', 's_about', 'focused'): {'text_color': bytes(4)}}),
             'images/xx/ic_play.png': b'', 'images/xx/chevron.png': b''}

    def run(*args):
        calls.append(args)
        if args[0] == 'clang':
            return ''.join(f'#define {k} "{v}"\n' for k, v in defines.items()) + '#define OTHER_NAME "x"\n#define VIEW_W 4\n'
        raw = args[5]/'release/assets/default/raw'
        for name, data in files.items():
            (raw/name).parent.mkdir(parents=True, exist_ok=True)
            (raw/name).write_bytes(data)
        return ''
    defines = dict(DEFINES)
    monkeypatch.setattr(m1plus, 'run', run)
    return defines, calls


def test_m1plus_names(tmp_path, v21):
    """Every name passes, each looked for among its kind; the unpacked tree goes afterwards."""
    _, calls = v21
    m1plus.m1plus_names(tmp_path/'stock.squashfs', tmp_path)
    assert calls == [('clang', '-E', '-dM', '-DM1PLUS=1', '-x', 'c', build.ROOT/'patch/offsets.inc'),
                     ('unsquashfs', '-q', '-no-xattrs', '-f', '-d', tmp_path/'v21-assets', tmp_path/'stock.squashfs',
                      'release/assets/default/raw/ui', 'release/assets/default/raw/styles/default.bin',
                      'release/assets/default/raw/styles/home_page.bin', 'release/assets/default/raw/styles/playing_page.bin',
                      'release/assets/default/raw/images/xx')]
    assert not (tmp_path/'v21-assets').exists()


@pytest.mark.parametrize('key,kind', [('VIEW_LIST', 'widget'), ('ROW_TITLE', 'widget'), ('ICON_PLAY', 'image'),
                                      ('ROW_CHEVRON', 'image'), ('STYLE_CARD', 'style'), ('ABOUT_STYLE', 'style')])
def test_m1plus_names_wants_each_in_its_kind(tmp_path, v21, key, kind):
    """A name of another kind is no match: a style named as an image is still missing."""
    defines, _ = v21
    defines[key] = 's_card' if kind == 'image' else 'ic_play'
    with pytest.raises(ValueError, match=f"^{key}: no {kind} named '{defines[key]}' in V2.3$"):
        m1plus.m1plus_names(tmp_path/'stock.squashfs', tmp_path)


def test_m1plus_names_wants_names(tmp_path, v21):
    v21[0].clear()
    with pytest.raises(ValueError, match='^No M1 Plus asset names in patch/offsets.inc$'):
        m1plus.m1plus_names(tmp_path/'stock.squashfs', tmp_path)


@pytest.mark.parametrize('low,gp', [(0x0010, 0x600010 + 0x400100), (0x8010, 0x600000 - 0x7ff0 + 0x400100)])
def test_pic_gp(low, gp):
    """lui and a sign-extended addiu, added to the entry's own address as $t9 holds it."""
    data = image(0x1000)
    struct.pack_into('<III', data, 0x1100, 0x3c1c0060, 0x279c0000 | low, 0x0399e021)
    assert m1plus.pic_gp(data, 0x400100) == gp


@pytest.mark.parametrize('index', [0, 1, 2])
def test_pic_gp_wants_the_pic_prologue(index):
    data = image(0x1000)
    words = [0x3c1c0060, 0x279c0010, 0x0399e021]
    words[index] ^= 1 << (16 if index < 2 else 0)
    struct.pack_into('<III', data, 0x1100, *words)
    assert m1plus.pic_gp(data, 0x400100) is None


def dlna(monkeypatch):
    """demo and the DLNA library with stock's words, and the library's pin on this one."""
    demo, library = image(), image(0x200000, 0)
    for data, table in ((demo, m1plus.DLNA_COVER_DEMO), (library, (m1plus.DLNA_COVER_DMR,))):
        for address, old, _ in table:
            struct.pack_into('<I', data, build.fileoff(data, address), old)
    monkeypatch.setattr(m1plus, 'DMR_SHA', hashlib.sha256(library).hexdigest())
    return demo, library


def test_dlna_cover_address_changes_both_files(monkeypatch):
    demo, library = dlna(monkeypatch)
    want = [bytearray(demo), bytearray(library)]
    for data, table in zip(want, (m1plus.DLNA_COVER_DEMO, (m1plus.DLNA_COVER_DMR,))):
        for address, _, new in table:
            struct.pack_into('<I', data, build.fileoff(data, address), new)
    out = m1plus.dlna_cover_address(demo, bytes(library))
    assert [demo, bytearray(out)] == want and out != bytes(library)


def test_dlna_cover_address_wants_the_pinned_library(monkeypatch):
    demo, library = dlna(monkeypatch)
    library[-1] ^= 1
    with pytest.raises(ValueError, match='^Unexpected DLNA library$'):
        m1plus.dlna_cover_address(demo, bytes(library))


@pytest.mark.parametrize('address', [row[0] for row in m1plus.DLNA_COVER_DEMO])
def test_dlna_cover_address_wants_stocks_word(monkeypatch, address):
    demo, library = dlna(monkeypatch)
    demo[build.fileoff(demo, address)] ^= 1
    with pytest.raises(ValueError, match=f"^{address:#x}: unexpected instruction .DLNA cover address: its callers' room.$"):
        m1plus.dlna_cover_address(demo, bytes(library))


def test_dlna_cover_address_wants_the_librarys_word(monkeypatch):
    demo, library = dlna(monkeypatch)
    library[build.fileoff(library, m1plus.DLNA_COVER_DMR[0])] ^= 1
    monkeypatch.setattr(m1plus, 'DMR_SHA', hashlib.sha256(library).hexdigest())
    with pytest.raises(ValueError, match="^0x103d5c: unexpected instruction .DLNA cover address: the library's limit.$"):
        m1plus.dlna_cover_address(demo, bytes(library))


def test_m1plus_inc():
    """offsets.inc as the M1 compiles it: its own values where they differ."""
    assert m1plus.m1plus_inc('W_H') == 12


def test_m1plus_inc_wants_an_integer(monkeypatch):
    monkeypatch.setattr(m1plus, 'run', lambda *args: '#define A "a"\n#define B 0x10\n#define C 7\n')
    assert (m1plus.m1plus_inc('B'), m1plus.m1plus_inc('C')) == (16, 7)
    with pytest.raises(ValueError, match='^A: not defined for M1 Plus$'):
        m1plus.m1plus_inc('A')


def test_stub_asm():
    """Each stub zeroed storage of its size rounded up to 8 bytes, in .scratch."""
    assert m1plus.stub_asm([('a', 1), ('b', 8), ('c', 9)]) == (
        '.section .scratch,"aw",@nobits\n.balign 8\n'
        '.globl m1stub_a\nm1stub_a:\n.space 8\n.globl m1stub_b\nm1stub_b:\n.space 8\n.globl m1stub_c\nm1stub_c:\n.space 16\n')
    assert m1plus.stub_asm([]) == '.section .scratch,"aw",@nobits\n.balign 8\n'


def test_m1plus_libc_follows_deque_pop_back():
    """peq's imports, the M1's own after deque_pop_back: one of them already peq's moves there with the M1's type."""
    libc = {'malloc': ('void *', 'unsigned'), 'accept': ('int', 'int'), 'deque_pop_back': ('void', 'void *'), 'free': ('void', 'void *')}
    out = m1plus.m1plus_libc(libc)
    assert list(out) == ['malloc', 'deque_pop_back', *m1plus.M1PLUS_LIBC, 'free']
    assert out == {**libc, **m1plus.M1PLUS_LIBC}
    real = list(m1plus.m1plus_libc(peq.LIBC))
    at = real.index('deque_pop_back') + 1
    assert real[at:at + len(m1plus.M1PLUS_LIBC)] == list(m1plus.M1PLUS_LIBC) and len(real) == len(set(peq.LIBC) | set(m1plus.M1PLUS_LIBC))


def test_player_defaults(tmp_path, monkeypatch):
    """The hex #ifndef defaults of the player's own sources only (peq_player.c's split files too)."""
    (tmp_path/'patch').mkdir()
    for name, text in (('peq.c', '#ifndef A\n#define A 0x1F\n#endif\n#ifndef B\n#define C 0x2\n'),
                       ('m1plus_peq_player_out.c', '#ifndef D\n#define D 0x40 /* V1.32 */\n'),
                       ('peq_player.c', '#ifndef E\n#define E 12\n'), ('navigation.c', '#ifndef F\n#define F 0x8\n')):
        (tmp_path/'patch'/name).write_text(text)
    monkeypatch.setattr(m1plus, 'ROOT', tmp_path)
    assert m1plus.player_defaults() == {'A': 0x1f, 'D': 0x40}


def test_player_profile_sets_every_player_default():
    """No address the player's C takes keeps V1.32's value on the M1: player_coverage's moves come out empty."""
    assert set(m1plus.player_defaults()) <= set(dict(m1plus.PLAYER_MACROS)) | set(dict(m1plus.PLAYER_PLT_MACROS))


@pytest.fixture
def defaults(monkeypatch):
    monkeypatch.setattr(m1plus, 'player_defaults', lambda: {'MPCTX_ADDR': 0x10, 'PCM_STATE_ADDR': 0x20, 'A': 0x100, 'B': 0x200})


def test_player_coverage_moves_only_what_the_profile_lacks(tmp_path, defaults):
    calls = []
    m1plus.player_coverage(tmp_path, b'payload', lambda where, defines: calls.append((where, defines)) or b'payload')
    assert calls == [(tmp_path, ['-DA=0x104', '-DB=0x204'])]


def test_player_coverage_names_the_culprits(tmp_path, defaults):
    """A payload that changes when a name moves reads it: the refusal names it alone."""
    link = lambda where, defines: b'other' if '-DB=0x204' in defines else b'payload'
    with pytest.raises(ValueError, match='^The M1 player payload reads V1.32 addresses PLAYER_PROFILE does not set: B$'):
        m1plus.player_coverage(tmp_path, b'payload', link)


@pytest.fixture(scope='module')
def themes():
    return m1plus.m1_themes()


def test_m1_themes(themes):
    """Minimal and Modern, on the M1's screen: no raw-wheel Cover Flow, no split animator, Modern without 1.8.9's
    flat pages."""
    found, theme = themes
    assert [t['name'] for t in found] == ['Minimal', 'Modern'] and all(t['cf.thumb'] == 0 for t in found)
    assert all(t['motion.coverflow.ms'] == 0 for t in found if theme.ANIMS[t['motion.coverflow.anim']] == 'split')
    modern = found[1]
    flat = {key.field: key.default for path, key in theme.SCHEMA.items() if path.startswith(('home.pane.', 'pages.', 'dialog.confirm.', 'volume.panel.'))}
    assert flat and all(modern[k] == v for k, v in flat.items()) and 'home_pane' not in modern.get('light', {})
    assert theme.O['UI_W'] == m1plus_ipod.M1['UI_W'] and theme.O is not sys.modules['theme'].O


def test_m1_themes_load_theme_over_the_m1s_ipod(monkeypatch):
    """theme.py loads with the M1's ipod in its place, and the Q2's comes back after, or none if none was there."""
    seen = []
    real = m1plus.need
    monkeypatch.setattr(m1plus, 'need', lambda value, message: seen.append(sys.modules.get('ipod')) or real(value, message))
    m1plus.m1_themes()
    assert seen[0] is m1plus_ipod.ipod and sys.modules['ipod'] is ipod
    monkeypatch.delitem(sys.modules, 'ipod')
    m1plus.m1_themes()
    assert 'ipod' not in sys.modules


def test_m1_themes_evaluate_the_m1s_role_macros(tmp_path, monkeypatch):
    """A parenthesised macro of m1plus_offsets.inc is worked out from the M1's values; one naming a macro it can't
    read is left out."""
    (tmp_path/'tools').mkdir()
    (tmp_path/'patch').mkdir()
    (tmp_path/'tools/theme.py').symlink_to(build.ROOT/'tools/theme.py')
    (tmp_path/'patch/m1plus_offsets.inc').write_text((build.ROOT/'patch/m1plus_offsets.inc').read_text() +
                                                     '#define TEST_EDGE (UI_W - 10)\n#define TEST_UNKNOWN (NO_SUCH_MACRO + 1)\n')
    monkeypatch.setattr(m1plus, 'ROOT', tmp_path)
    _, theme = m1plus.m1_themes()
    assert theme.O['TEST_EDGE'] == m1plus_ipod.M1['UI_W'] - 10 and 'TEST_UNKNOWN' not in theme.O


def test_m1_emit_themes(tmp_path, themes):
    """theme.py's headers with no boot sites, and the left-out themes' own options past THEME_KEYS."""
    found, theme = themes
    m1plus.m1_emit_themes(found, theme, tmp_path)
    h, inc = (tmp_path/'themes.h').read_text(), (tmp_path/'themes.inc').read_text()
    assert '#define BOOT_SITES 0 /* M1 Plus: theme_boot writes no V1.32 site */' in h
    assert 'extern const boot_site_t boot_sites[1];' in h and 'boot_sites[BOOT_SITES]' not in h + inc
    assert 'const boot_site_t boot_sites[1] = {{0, 0}};' in inc
    m1_keys = list(theme.theme_keys(found))
    left = [k for k in theme.theme_keys(theme.builtins()) if k not in m1_keys]
    assert left and all(f'#define OWN_{k} (THEME_KEYS + {len(m1_keys)}) /* M1 Plus: its theme is unported */\n' in h for k in left)


@pytest.mark.parametrize('name', ['boot', 'remote', 'video'])
def test_a_helper_both_models_build_defines_m1plus_for_the_q2(name):
    # The Q2's compile_helper passes no M1PLUS and has -Wundef an error: the default comes first, outside any #if
    before, included, _ = (m1plus.ROOT/'patch'/f'{name}.c').read_text().partition('#include "m1plus_model.h"')
    assert included and '#if M1PLUS' not in before
    assert len(re.findall(r'^#if', before, re.M)) == len(re.findall(r'^#endif', before, re.M))


def test_compile_helper(tmp_path, monkeypatch):
    """build.compile_helper's link, compiled for the M1."""
    commands = []
    def run(*args):
        commands.append(args)
        if args[0] == 'ld.lld':
            (tmp_path/'helper').write_bytes(b'linked')
    monkeypatch.setattr(m1plus, 'run', run)
    monkeypatch.setattr(m1plus, 'FLAGS', ['-a', '-mno-abicalls', '-b', '-G0'])
    cat = {'lib/libc.so': b'libc', 'usr/lib/libz.so': b'libz'}.__getitem__
    assert m1plus.compile_helper(tmp_path, cat, 'tool', 'helper', ['lib/libc.so', 'usr/lib/libz.so']) == b'linked'
    assert (tmp_path/'libc.so').read_bytes() == b'libc' and (tmp_path/'libz.so').read_bytes() == b'libz'
    objs = [tmp_path/'tool.o', tmp_path/'start.o']
    flags = ('clang', '-a', '-b', '-mnan=2008', '-mabs=2008', '-mabicalls', '-DM1PLUS=1', '-c')
    assert commands[:2] == [(*flags, build.ROOT/'patch/tool.c', '-o', objs[0]), (*flags, build.ROOT/'patch/start.c', '-o', objs[1])]
    assert commands[2] == ('ld.lld', '-m', 'elf32ltsmip', '-e', '__start', '--dynamic-linker', '/lib/ld-linux-mipsn8.so.1',
                           '--image-base=0x400000', '-z', 'noexecstack', '--gc-sections', '-s', '--hash-style=sysv', '--build-id=none',
                           *objs, tmp_path/'libc.so', tmp_path/'libz.so', '-o', tmp_path/'helper')
    assert len(commands) == 3


def wifitransport(**info):
    return w('wifitransport_page', w('label_title', kind='label', length='17'), w('scrlabel_info1', kind='hscroll_label', **info))


def test_wifitransport_page():
    """The title shows whole, and the instruction scrolls as the Q2's does."""
    out = ipod.decode(m1plus.wifitransport_page(ipod.encode(wifitransport())))
    names = {n[2]['name']: n[2] for n in ipod.walk(out)}
    assert names['label_title'] == {'name': 'label_title'}
    assert names['scrlabel_info1'] == {'name': 'scrlabel_info1', 'lull': '1000', 'loop': 'true', 'ellipses': 'true'}


@pytest.mark.parametrize('root', [wifitransport(loop='false'), w('wifitransport_page', w('label_title', length='20'), w('scrlabel_info1'))])
def test_wifitransport_page_wants_stock(root):
    with pytest.raises(ValueError, match='^Unexpected wifitransport_page$'):
        m1plus.wifitransport_page(ipod.encode(root))


def userlogin(user='请输入账号', **password):
    return w('userlogin_page', w('ssid_edit', kind='edit', tips=user), w('password_edit', kind='edit', tips='请输入密码', **password))


def test_userlogin_page():
    """Both fields' tips in English, each a key a language pack translates."""
    out = ipod.decode(m1plus.userlogin_page(ipod.encode(userlogin())))
    names = {n[2]['name']: n[2] for n in ipod.walk(out)}
    assert (names['ssid_edit']['tips'], names['ssid_edit']['tr_tips']) == ('Username', 'Username')
    assert (names['password_edit']['tips'], names['password_edit']['tr_tips']) == ('Password', 'Password')


@pytest.mark.parametrize('root', [userlogin('账号'), userlogin(tr_tips='Password')])
def test_userlogin_page_wants_stock(root):
    with pytest.raises(ValueError, match='^Unexpected userlogin_page$'):
        m1plus.userlogin_page(ipod.encode(root))


def test_takes_only_an_audited_input(tmp_path, monkeypatch):
    """By its bytes' hash, not its name; a folder or a missing path goes on to build.py."""
    monkeypatch.setattr(m1plus, 'INPUTS', {hashlib.sha256(b'm1').hexdigest(): (None, '')})
    (tmp_path/'update.zip').write_bytes(b'm1')
    (tmp_path/'other.zip').write_bytes(b'q2')
    assert m1plus.takes(tmp_path/'update.zip')
    assert not any(m1plus.takes(tmp_path/name) for name in ('other.zip', 'missing.zip', ''))
