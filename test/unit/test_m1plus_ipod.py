"""tools/m1plus_ipod.py's page rewrites on small synthetic V2.3 trees built to the shape each one checks for."""
import copy
import re
import struct

import pytest

import m1plus_ipod
from test_build import image
from test_ipod import CLEAR, CLEAR_ROWS, list_styles, style_audit

STATES = ('normal', 'disable', 'focused')


def confirm():
    """V2.3's confirminfo_dialog.bin: a centred 260x180 box, its art and corners, Cancel and OK along its foot."""
    style = {f'style:{s}:{k}': v for s in STATES for k, v in (('round_radius', '12'), ('bg_color', '#00000000'),
                                                              ('bg_image', 'confirminfo_bg'), ('border_color', '#00000000'))}
    root = ['dialog', [0, 0, 260, 180], {'self_layout': 'default(x=c,y=m,w=260,h=180)', 'name': 'confirminfo_dialog', **style}, []]
    root[3] = [['button', [1, 131, 128, 48], {'name': 'btn_cancel', 'tr_text': 'msg_no'}, []],
               ['button', [131, 131, 128, 48], {'name': 'btn_enter', 'tr_text': 'msg_yes'}, []]]
    return root


def test_confirm_dialog():
    root = confirm()
    m1plus_ipod.confirm_dialog(root)
    top, w = m1plus_ipod.M1['CONFIRM_TOP'], m1plus_ipod.M1['UI_W']
    assert top == 112 and root[1] == [0, 0, w, top + 96] and root[2]['self_layout'] == 'default(x=0,y=0,w=100%,h=208)'
    assert all(root[2][f'style:{s}:bg_color'] == '#000000' for s in STATES)
    # its foot's 1 px rule: Light Mode flips the sheet to the page's paper (V063m pass, finding E)
    assert all((root[2][f'style:{s}:border_color'], root[2][f'style:{s}:border'], root[2][f'style:{s}:border_width']) ==
               ('#666666', 'bottom', '1') for s in STATES)
    assert not any(k.endswith(('round_radius', 'bg_image')) for k in root[2])
    for i, (n, name, text) in enumerate(zip(root[3], ('btn_cancel', 'btn_enter'), ('Cancel', 'OK'))):
        assert n[0] == 'button' and n[1] == [0, top + 48 * i, w, 48]
        # tr_text: the English, which a language pack translates (1.9.1); V2.3's table, lacking it, shows it as is
        assert (n[2]['name'], n[2]['text'], n[2]['tr_text'], n[2]['focusable']) == (name, text, text, 'false')


@pytest.mark.parametrize('change', [lambda r: r[2].update(name='x'), lambda r: r[1].__setitem__(3, 181),
                                    lambda r: r[3][0][2].update(name='img_cancel'), lambda r: r[3].pop(),
                                    lambda r: r[3][1][1].__setitem__(1, 130), lambda r: r[3][0].__setitem__(0, 'image')])
def test_confirm_dialog_wants_stock(change):
    root = confirm()
    change(root)
    with pytest.raises(ValueError, match='^Unexpected confirm dialog$'):
        m1plus_ipod.confirm_dialog(root)


def test_confirm_dialog_rows_clear_the_prompts(monkeypatch):
    """A CONFIRM_TOP over Delete File's check (y 66, 40 tall) would put a row on it."""
    monkeypatch.setitem(m1plus_ipod.M1, 'CONFIRM_TOP', m1plus_ipod.CONFIRM_PROMPTS_END - 1)
    monkeypatch.setattr(m1plus_ipod.ipod, 'CONFIRM_TOP', m1plus_ipod.CONFIRM_PROMPTS_END - 1)
    with pytest.raises(ValueError, match='^Unexpected confirm dialog$'):
        m1plus_ipod.confirm_dialog(confirm())


def msginfo():
    """V2.3's msginfo_dialog.bin: a clear 260x180 dialog over msginfo_bg, its corners; its init adds the labels."""
    style = {f'style:{s}:{k}': v for s in STATES for k, v in (('bg_color', '#00000000'), ('bg_image', 'msginfo_bg'),
                                                              ('border_color', '#00000000'), ('round_radius', '12'))}
    return ['dialog', [0, 0, 260, 180], {'highlight': 'default(alpha=100)', 'name': 'msginfo_dialog',
                                         'self_layout': 'default(x=c,y=m,w=260,h=180)', **style}, []]


def test_msginfo_dialog():
    """The toast's box in styles, so Light Mode flips it with its text (V063m pass, finding F)."""
    root = msginfo()
    m1plus_ipod.msginfo_dialog(root)
    assert root[1] == [0, 0, 260, 180] and root[3] == []
    assert (root[2]['name'], root[2]['highlight'], root[2]['self_layout']) == (
        'msginfo_dialog', 'default(alpha=100)', 'default(x=c,y=m,w=260,h=180)')
    assert not any(k.endswith('bg_image') for k in root[2])
    for s in STATES:
        assert [root[2][f'style:{s}:{k}'] for k in ('bg_color', 'border_color', 'border', 'border_width', 'round_radius')] == [
            '#000000', '#666666', 'all', '1', '12']
    assert m1plus_ipod.REWRITES[m1plus_ipod.MSGINFO] is m1plus_ipod.msginfo_dialog


@pytest.mark.parametrize('change', [lambda r: r[2].update(name='x'), lambda r: r[1].__setitem__(3, 181),
                                    lambda r: r[3].append(['button', [0, 128, 100, 52], {}, []]),
                                    lambda r: r[2].update({'style:normal:bg_image': 'confirminfo_bg'})])
def test_msginfo_dialog_wants_stock(change):
    """rippercompleted_dialog's tree, a button over confirminfo_bg, isn't this one."""
    root = msginfo()
    change(root)
    with pytest.raises(ValueError, match='^Unexpected toast dialog$'):
        m1plus_ipod.msginfo_dialog(root)


def ripped():
    """V2.3's rippercompleted_dialog.bin: the toast's clear 260x180 dialog over confirminfo_bg, an OK button along its
    foot."""
    button = ['button', [0, 128, 100, 52], {'name': 'btn_enter', 'tr_text': 'msg_yes', 'style:normal:bg_color': '#000000',
                                            'style:normal:border_color': '#666666'}, []]
    return ['dialog', [0, 0, 260, 180], {'highlight': 'default(alpha=100)', 'name': 'rippercompleted_dialog',
                                         'self_layout': 'default(x=c,y=m,w=260,h=180)',
                                         **{f'style:{s}:{k}': '#00000000' for s in STATES for k in ('bg_color', 'border_color')},
                                         'style:normal:bg_image': 'confirminfo_bg', 'style:normal:round_radius': '12'}, [button]]


def test_rippercompleted_dialog():
    """The rip-complete box in styles, as the toast's, so Light Mode flips it with its text; the OK button as stock's."""
    root = ripped()
    button = copy.deepcopy(root[3])
    m1plus_ipod.rippercompleted_dialog(root)
    assert root[1] == [0, 0, 260, 180] and root[3] == button
    assert (root[2]['name'], root[2]['highlight'], root[2]['self_layout']) == (
        'rippercompleted_dialog', 'default(alpha=100)', 'default(x=c,y=m,w=260,h=180)')
    assert not any(k.endswith('bg_image') for k in root[2])
    for s in STATES:
        assert [root[2][f'style:{s}:{k}'] for k in ('bg_color', 'border_color', 'border', 'border_width', 'round_radius')] == [
            '#000000', '#666666', 'all', '1', '12']
    assert m1plus_ipod.REWRITES[m1plus_ipod.RIPPED] is m1plus_ipod.rippercompleted_dialog


@pytest.mark.parametrize('change', [lambda r: r[2].update(name='x'), lambda r: r[1].__setitem__(3, 181),
                                    lambda r: r[3].clear(), lambda r: r[3][0][1].__setitem__(1, 120),
                                    lambda r: r[2].update({'style:normal:bg_image': 'msginfo_bg'})])
def test_rippercompleted_dialog_wants_stock(change):
    """Another tree, a moved button or the toast's art isn't V2.3's rip-complete prompt."""
    root = ripped()
    change(root)
    with pytest.raises(ValueError, match='^Unexpected rip-complete dialog$'):
        m1plus_ipod.rippercompleted_dialog(root)


def test_clear_icon_is_audited(monkeypatch):
    """The unticked ring is rewritten only from V2.3's audited bytes (V064m pass)."""
    monkeypatch.setattr(m1plus_ipod.ipod, 'imagemagick', lambda *a, data: pytest.fail('ran ImageMagick'))
    with pytest.raises(ValueError, match='^unselect.png: unaudited ring icon$'):
        m1plus_ipod.clear_icon('unselect.png', b'not V2.3')


def test_clear_icon(monkeypatch):
    """White, alpha times grey: ImageMagick's arguments on the audited bytes."""
    calls = []
    monkeypatch.setitem(m1plus_ipod.AUDIT['clear_icons'], 'unselect.png', m1plus_ipod.sha(b'ring'))
    monkeypatch.setattr(m1plus_ipod.ipod, 'imagemagick', lambda *a, data: calls.append((a, data)) or b'png')
    assert m1plus_ipod.clear_icon('unselect.png', b'ring') == b'png'
    (args, data), = calls
    assert data == b'ring' and args[-1] == 'png:-' and ('-alpha', 'shape') in zip(args, args[1:])


def test_quiet_icon(monkeypatch):
    """Trimmed, shrunk to 24 px and coloured as the quiet glyphs, centred in 28 px: greyer when pressed."""
    calls = []
    for name in ('p_fav.png', 'p_favdown.png'):
        monkeypatch.setitem(m1plus_ipod.AUDIT['quiet_icons'], name, m1plus_ipod.sha(name.encode()))
    monkeypatch.setattr(m1plus_ipod.ipod, 'imagemagick', lambda *a, data: calls.append((a, data)) or b'png')
    assert m1plus_ipod.quiet_icon('p_fav.png', b'p_fav.png') == m1plus_ipod.quiet_icon('p_favdown.png', b'p_favdown.png') == b'png'
    (plain, data), (down, _) = calls
    assert data == b'p_fav.png' and plain[:3] == ('png:-', '-trim', '+repage') and plain[-len(m1plus_ipod.ipod.PNG_OUT):] == tuple(m1plus_ipod.ipod.PNG_OUT)
    assert ('-resize', '24x24') in zip(plain, plain[1:]) and ('-extent', '28x28') in zip(plain, plain[1:])
    assert plain[plain.index('-fill') + 1] == '#eeeeee' and down[down.index('-fill') + 1] == '#aaaaaa'
    assert [a for a in plain if a not in ('#eeeeee',)] == [a for a in down if a not in ('#aaaaaa',)]


@pytest.mark.parametrize('name,data', [('p_fav.png', b'not V2.3'), ('p_other.png', b'p_fav.png')])
def test_quiet_icon_is_audited(monkeypatch, name, data):
    monkeypatch.setitem(m1plus_ipod.AUDIT['quiet_icons'], 'p_fav.png', m1plus_ipod.sha(b'p_fav.png'))
    monkeypatch.setattr(m1plus_ipod.ipod, 'imagemagick', lambda *a, data: pytest.fail('ran ImageMagick'))
    with pytest.raises(ValueError, match=f'^{name}: unaudited control icon$'):
        m1plus_ipod.quiet_icon(name, data)


def w(name, *children, kind='view', at=None, **props):
    return [kind, list(at or [0, 0, 10, 10]), {'name': name, **props}, list(children)]


def names(nodes):
    return [n[2].get('name') for n in nodes]


def bar_groups():
    """V2.3's bar groups: view_bar_left's play state and volume badges, view_bar_right's Bluetooth, link and Wi-Fi."""
    left = w('view_bar_left', *(w(n, kind='image', at=[0, 0, 20, 30]) for n in m1plus_ipod.STATUS_LEFT))
    right = w('view_bar_right', *(w(n, kind='image', at=[0, 0, 20, 30]) for n in m1plus_ipod.STATUS_RIGHT))
    return [left, w('bar_dclock', kind='digit_clock', at=[115, 0, 90, 30]), right,
            w('pgbar_battery', kind='progress_bar', at=[280, 8, 22, 12]), w('img_battery', kind='image', at=[278, 6, 30, 18])]


def status_bar():
    """V2.3's system_bar.bin: the two groups, its digit clock between them and the battery as a bar over its icon."""
    return ['system_bar', [0, 0, 320, 30], {'name': 'system_bar'}, bar_groups()]


def test_status_bar():
    """The chevron alone on the left; Bluetooth, the play state, Wi-Fi and the payload's battery slot on the right; the
    clock centred; the badges V2.3 still updates transparent in place at the bar's left."""
    root = m1plus_ipod.status_bar(status_bar())
    ui_w, height = m1plus_ipod.ipod.UI_W, m1plus_ipod.ipod.STATUS_H
    left, clock, right, pgbar, battery, *moved = root[3]
    assert names(left[3]) == ['img_back'] and left[3][0][1] == [0, 0, m1plus_ipod.BACK_W, height]
    assert left[3][0][2]['visible'] == 'false' and left[3][0][2]['image'] == 'bar_back'
    assert names(right[3]) == m1plus_ipod.STATUS_SHOWN[1:]
    assert [n[1][2] for n in right[3][:3]] == [42, 12, 14] and right[3][3][2]['visible'] == 'false'
    half = m1plus_ipod.CLOCK_W // 2
    assert left[1] == [0, 0, ui_w // 2 - half, height] and right[1] == [ui_w // 2 + half, 0, ui_w // 2 - half, height]
    assert clock[1][0] * 2 + clock[1][2] == ui_w and clock[2]['self_layout'].startswith(f'default(x={clock[1][0]},y=0,')
    assert right[2]['children_layout'].startswith('default(r=1,c=0,a=right,')
    assert names(moved) == ['img_volume', 'label_volume', 'img_digital', 'img_synclink']
    assert {n[2]['name'] for n in [*moved, pgbar, battery]} == set(m1plus_ipod.STATUS_HIDDEN)
    assert all(n[1][:2] == [0, 0] and n[1][3] == height and n[2]['opacity'] == '0' for n in [*moved, pgbar, battery])
    assert root[2]['style:normal:bg_color'] == '#000000' and root[2]['style:focused:border_color'] == '#00000000'


@pytest.mark.parametrize('change,message', [
    (lambda r: r[3].reverse(), 'Unexpected status bar'), (lambda r: r.__setitem__(0, 'view'), 'Unexpected status bar'),
    (lambda r: r[3][0][3].pop(), 'Unexpected status bar widgets'),
    (lambda r: r[3][2][3][0][2].update(name='img_bt'), 'Unexpected status bar widgets')])
def test_status_bar_wants_stock(change, message):
    root = status_bar()
    change(root)
    with pytest.raises(ValueError, match=f'^{message}$'):
        m1plus_ipod.status_bar(root)


def test_status_bar_battery_room(monkeypatch):
    """BATT_ROOM is what the 320 px bar leaves the right group, and the widest group must fit it."""
    monkeypatch.setattr(m1plus_ipod.ipod, 'BATT_ROOM', m1plus_ipod.ipod.BATT_ROOM + 1)
    with pytest.raises(ValueError, match='^Status bar battery needs'):
        m1plus_ipod.status_bar(status_bar())
    monkeypatch.setattr(m1plus_ipod.ipod, 'BATT_ROOM', m1plus_ipod.ipod.BATT_ROOM - 1)
    monkeypatch.setattr(m1plus_ipod.ipod, 'CLOCK_GAP', m1plus_ipod.ipod.CLOCK_GAP + 1)
    with pytest.raises(ValueError, match='^Status bar battery needs'):
        m1plus_ipod.status_bar(status_bar())


def test_back_chevron(monkeypatch):
    """A slim `<` drawn on a clear canvas four times BACK_W x STATUS_H, then shrunk to it: nothing of V2.3's kept."""
    calls = []
    monkeypatch.setattr(m1plus_ipod.ipod, 'imagemagick', lambda *a, data: calls.append((a, data)) or b'png')
    assert m1plus_ipod.back_chevron() == b'png'
    (args, data), = calls
    back_w, height = m1plus_ipod.BACK_W, m1plus_ipod.ipod.STATUS_H
    assert data == b'' and args[:3] == ('-size', f'{back_w * 4}x{height * 4}', 'xc:none')
    draw = args[args.index('-draw') + 1]
    assert draw.startswith('scale 4,4 ') and 'stroke white' in draw and draw.endswith("path 'M17,7 L9,15 L17,23'")
    assert args[args.index('-resize') + 1] == f'{back_w}x{height}!' and args[-len(m1plus_ipod.ipod.PNG_OUT):] == tuple(m1plus_ipod.ipod.PNG_OUT)


def test_status_icon_ships_the_tap_glyph(monkeypatch):
    """bar_play.png, checked against V2.3's hash, is drawn as the copy's pause glyph and bar_pause.png as its play; any
    other is its own."""
    calls = []
    monkeypatch.setattr(m1plus_ipod.ipod, 'STATUS_ICONS', {})  # status_icon replaces it; restored after
    monkeypatch.setattr(m1plus_ipod.ipod, 'imagemagick', lambda *a, data: calls.append((a, data)) or b'png')
    names = ('bar_play.png', 'bar_pause.png', 'bar_bt.png')
    for name in names:
        monkeypatch.setitem(m1plus_ipod.AUDIT['status_icons'], name, m1plus_ipod.sha(name.encode()))
        assert m1plus_ipod.status_icon(name, name.encode()) == b'png'
    shipped = dict(zip(names, calls))
    calls.clear()
    m1plus_ipod.ipod.STATUS_ICONS = {name: m1plus_ipod.sha(b'drawn') for name in names}
    for name in names:
        m1plus_ipod.ipod.status_icon(name, b'drawn')
    drawn = dict(zip(names, calls))
    assert shipped['bar_play.png'] == drawn['bar_pause.png'] and shipped['bar_pause.png'] == drawn['bar_play.png']
    assert shipped['bar_bt.png'] == drawn['bar_bt.png'] and drawn['bar_play.png'] != drawn['bar_pause.png']


def test_status_icon_is_audited(monkeypatch):
    """The drawn glyph is made only from V2.3's audited bytes of the shipped name; a name V2.3's audit lacks is refused."""
    monkeypatch.setattr(m1plus_ipod.ipod, 'STATUS_ICONS', {})
    monkeypatch.setitem(m1plus_ipod.AUDIT['status_icons'], 'bar_play.png', m1plus_ipod.sha(b'bar_play.png'))
    monkeypatch.setattr(m1plus_ipod.ipod, 'imagemagick', lambda *a, data: pytest.fail('ran ImageMagick'))
    with pytest.raises(ValueError, match='^bar_pause.png: unaudited status icon$'):
        m1plus_ipod.status_icon('bar_play.png', b'not V2.3')
    with pytest.raises(KeyError):
        m1plus_ipod.status_icon('bar_other.png', b'bar_play.png')


def volume():
    """V2.3's volume_dialog.bin: a 42 px strip of its icon, bar and level over a full page under the bar."""
    ui_w, top, bottom = m1plus_ipod.ipod.UI_W, m1plus_ipod.ipod.STATUS_H, m1plus_ipod.ipod.BOTTOM
    strip = w('view_page1', *(w(n) for n in ('img_vol', m1plus_ipod.M1_STR['VIEW_VOL'], 'label_vol')))
    page = w('view_page2', self_layout=f'default(x=0,y={top},w=100%,h={bottom})')
    return ['dialog', [0, 0, ui_w, 42], {'name': 'volume_dialog', 'highlight': 'default(alpha=0)'}, [strip, page]]


def test_volume_dialog():
    """Clear and full screen, unhighlighted, its strip filling it with nothing of V2.3's drawn: vol_paint draws it."""
    root = m1plus_ipod.volume_dialog(volume())
    strip, page = root[3]
    assert root[1] == [0, 0, m1plus_ipod.ipod.UI_W, m1plus_ipod.ipod.UI_H] and 'highlight' not in root[2]
    assert all(n[2][f'style:{s}:bg_color'] == '#00000000' for n in (root, strip) for s in STATES)
    assert all(root[2][f'style:{s}:border_color'] == '#00000000' for s in STATES)
    assert strip[2]['self_layout'] == 'default(x=0,y=0,w=100%,h=100%)'
    icon, bar, label = strip[3]
    assert icon[2]['opacity'] == '0' and bar[2]['visible'] == label[2]['visible'] == 'false'
    assert page == volume()[3][1]


@pytest.mark.parametrize('change,message', [
    (lambda r: r[2].update(highlight='default(alpha=100)'), 'Unexpected volume dialog'),
    (lambda r: r[1].__setitem__(3, 43), 'Unexpected volume dialog'), (lambda r: r[3].reverse(), 'Unexpected volume pages'),
    (lambda r: r[3][0][3].pop(), 'Unexpected volume strip'), (lambda r: r[3][1][2].update(self_layout=''), 'Unexpected volume strip')])
def test_volume_dialog_wants_stock(change, message):
    root = volume()
    change(root)
    with pytest.raises(ValueError, match=f'^{message}$'):
        m1plus_ipod.volume_dialog(root)


def bigcover():
    """V2.3's bigcover_page.bin: the art, a square from the top left, then the title at y 340 and the artist."""
    art = w(m1plus_ipod.M1_VIEW_BIGCOVER, kind='image', at=[0, 0, m1plus_ipod.BC_ART, m1plus_ipod.BC_ART], draw_type='scale_auto',
            image=m1plus_ipod.M1_STR['ICON_BIGCOVER'])
    return ['window', [0, 0, 320, 480], {'name': 'bigcover_page'},
            [art, w('scrlabel_title', kind='hscroll_label', at=[0, 340, m1plus_ipod.BC_ART, 22]), w('scrlabel_artist', kind='hscroll_label')]]


def test_bigcover_page():
    """Full screen and black, the art a centred square, a shade over its foot with the title centred in it, the artist
    transparent (V2.3's refresh shows it)."""
    root = m1plus_ipod.bigcover_page(bigcover())
    art, shade, title, artist = root[3]
    ui_h, side, shade_h = m1plus_ipod.ipod.UI_H, m1plus_ipod.BC_ART, m1plus_ipod.BC_SHADE_H
    y = (ui_h - side) // 2
    assert root[2]['fullscreen'] == 'true' and all(root[2][f'style:{s}:bg_color'] == '#000000' for s in STATES)
    assert art[1] == [0, y, side, side] and art[2]['self_layout'] == f'default(x=0,y={y},w={side},h={side})'
    assert shade[1] == [0, y + side - shade_h, side, shade_h] and shade[2]['name'] == 'view_shade'
    pad = m1plus_ipod.ipod.inc('BC_TITLE_PAD')
    assert title[1] == [pad, y + side - shade_h + (shade_h - 22) // 2, side - 2 * pad, 22]
    assert artist[2]['opacity'] == '0'


@pytest.mark.parametrize('change,message', [
    (lambda r: r[2].update(fullscreen='true'), 'Unexpected big cover'), (lambda r: r[3].pop(), 'Unexpected big cover'),
    (lambda r: r[3][0][2].update(draw_type='center'), 'Unexpected big cover layout'),
    (lambda r: r[3][1][1].__setitem__(1, 300), 'Unexpected big cover layout')])
def test_bigcover_page_wants_stock(change, message):
    root = bigcover()
    change(root)
    with pytest.raises(ValueError, match=f'^{message}$'):
        m1plus_ipod.bigcover_page(root)


def quick():
    """V2.3's dropdown_dialog.bin: the sysbar, the eight switches over their labels in two rows (y 14 and 114), and the
    brightness row of the slider between its two suns."""
    controls = []
    for i, (icon, label) in enumerate(zip(m1plus_ipod.QS_ICONS, m1plus_ipod.QS_LABELS)):
        controls += [w('img_' + icon, kind='image', at=[i % 4 * 80, (14, 114)[i // 4], 50, 50]),
                     w('label_' + label, kind='label', **{'style:normal:font_size': '18'})]
    light = w('view_backlight', w('image0', kind='image', at=[0, 0, 20, 20]), w('slider_backlight', kind='slider', slide_with_bar='true'),
              w('image1', kind='image', at=[0, 0, 20, 20]), **{'style:normal:bg_image': 'pill', 'style:normal:round_radius': '8'})
    sysbar = w('view_sysbar', *bar_groups())
    return ['dialog', [0, -340, m1plus_ipod.ipod.UI_W, 340], {'name': 'dropdown_dialog'}, [sysbar, w('view_switchs', *controls), light]]


def test_quick_settings():
    """Four columns of icons with 16 px labels under them, the brightness row plain under them where the volume panel
    covers it, and the sysbar as the bar's: the clock centred, Bluetooth, the play state, Wi-Fi and the bar's battery
    slot right of it, V2.3's battery clear."""
    root = m1plus_ipod.quick_settings(quick())
    sysbar, menu, light = root[3]
    col, pitch = m1plus_ipod.QS_COLUMN, m1plus_ipod.QS_PITCH
    named = {n[2]['name']: n for n in menu[3]}
    for i, (icon, label) in enumerate(zip(m1plus_ipod.QS_ICONS, m1plus_ipod.QS_LABELS)):
        x, y = i % 4 * col, i // 4 * pitch
        assert named['img_' + icon][1] == [x + (col - 50) // 2, y, 50, 50], icon
        text = named['label_' + label]
        assert text[1][1] == y + 50 + m1plus_ipod.QS_LABEL_GAP and text[1][0] * 2 + text[1][2] == 2 * x + col, label
        assert all(text[2][f'style:{s}:font_size'] == '16' and text[2][f'style:{s}:text_align_h'] == 'center' for s in STATES)
    assert menu[1] == [0, m1plus_ipod.QS_TOP, m1plus_ipod.ipod.UI_W, 2 * pitch - m1plus_ipod.QS_ROW_GAP]
    assert light[1][1] == m1plus_ipod.M1['VOL_PANEL_Y'] and light[1][3] == m1plus_ipod.M1['VOL_PANEL_H']
    assert not any('bg_image' in k or 'round_radius' in k for k in light[2])
    dim, slider, bright = light[3]
    assert dim[1][0] + bright[1][0] + 20 == m1plus_ipod.ipod.UI_W and slider[1][0] * 2 + slider[1][2] == m1plus_ipod.ipod.UI_W
    left, clock, right, pgbar, battery, *hidden = sysbar[3]
    assert left[3] == [] and names(right[3]) == ['img_btclass', 'img_playstate', 'img_wifi', 'view_battery']
    assert right[3][-1] == m1plus_ipod.battery_slot()  # the bar's slot, the payload's battery (quick_battery)
    assert clock[1][0] * 2 + clock[1][2] == m1plus_ipod.ipod.UI_W and right[1][0] == clock[1][0] + clock[1][2]
    assert sum(right[1][::2]) == m1plus_ipod.ipod.UI_W and f'xm={m1plus_ipod.ipod.STATUS_MARGIN},' in right[2]['children_layout']
    assert names(hidden) == ['img_volume', 'label_volume', 'img_digital', 'img_synclink']
    assert all(n[2]['opacity'] == '0' for n in [pgbar, battery, *hidden])


@pytest.mark.parametrize('change,message', [
    (lambda r: r[1].__setitem__(1, -300), 'Unexpected quick settings'),
    (lambda r: r[3][1][3].pop(), 'Unexpected quick settings controls'),
    (lambda r: r[3][1][3][0][1].__setitem__(2, 40), 'wifiswitch: unexpected quick settings control'),
    (lambda r: r[3][2][3][1][2].pop('slide_with_bar'), 'Unexpected brightness row'),
    (lambda r: r[3][0][3].pop(), 'Unexpected quick settings sysbar'),
    (lambda r: r[3][0][3][2][3].pop(), 'Unexpected quick settings sysbar widgets')])
def test_quick_settings_wants_stock(change, message):
    root = quick()
    change(root)
    with pytest.raises(ValueError, match=f'^{message}$'):
        m1plus_ipod.quick_settings(root)


def test_quick_settings_brightness_under_the_volume_panel(monkeypatch):
    """vol_paint's panel must cover the brightness row exactly."""
    monkeypatch.setitem(m1plus_ipod.M1, 'VOL_PANEL_Y', m1plus_ipod.M1['VOL_PANEL_Y'] + 1)
    with pytest.raises(ValueError, match='^The volume panel must cover the brightness row$'):
        m1plus_ipod.quick_settings(quick())


def home():
    """V2.3's home_page.bin: the gesture view of the card grid and the playing strip, then the serial-error label."""
    gesture = w('app_gesture', w('home_svview'), w('home_bottomview'), kind='gesture')
    return ['window', [0, 0, 320, 480], {'name': 'home_page'}, [gesture, w('label_snerr', kind='label', text='SN Error')]]


def test_home_page():
    """The art across the top, the main and Settings lists (every label V2.3's style and its text), the hidden Carousel
    and its arrows, and the serial-error label still last."""
    root = m1plus_ipod.home_page(home())
    ipod = m1plus_ipod.ipod
    art, main, sets, menu, left, right, snerr = root[3]
    assert art[1] == [0, 0, ipod.UI_W, m1plus_ipod.M1['HOME_ART_H']] and art[2]['name'] == 'img_homeart'
    for lst, rows in ((main, ipod.HOME_ROWS), (sets, ipod.HOME_SETS)):
        labels = [view[3][0] for view in lst[3][0][3]]
        assert [l[2]['text'] for l in labels] == [m1plus_ipod.HOME_TEXT[r] for r in rows]
        assert all(l[2]['style'] == m1plus_ipod.HOME_LABEL_STYLE for l in labels)
    assert main[2]['name'] == 'list_view_home' and sets[2]['name'] == 'list_view_homeset' and sets[2]['visible'] == 'false'
    card = m1plus_ipod.CARD
    assert menu[0] == 'slide_menu' and menu[1][1] * 2 + card == ipod.BOTTOM and menu[1][0] * 2 + menu[1][2] == ipod.UI_W
    assert names(menu[3]) == ['btn_' + r for r in m1plus_ipod.HOME_CARDS]  # no Pinned App card
    for row in ('playing', 'folder'):
        label = main[3][0][3][ipod.HOME_ROWS.index(row)][3][0]
        caption = menu[3][m1plus_ipod.HOME_CARDS.index(row)][3][1]
        assert label[2]['tr_text'] == caption[2]['tr_text'] == m1plus_ipod.HOME_TEXT[row]
    assert all(n[2]['visible'] == n[2]['sensitive'] == 'false' for n in (menu, left, right))
    assert (left[1][0], right[1][0] + right[1][2]) == (0, ipod.UI_W) and (left[2]['image'], right[2]['image']) == ('home_left', 'home_right')
    assert snerr == home()[3][1]


@pytest.mark.parametrize('change,message', [
    (lambda r: r[3].reverse(), 'Unexpected Home'), (lambda r: r[3][0].__setitem__(0, 'view'), 'Unexpected Home grid'),
    (lambda r: r[3][0][3].pop(), 'Unexpected Home grid'), (lambda r: r[3][1][2].update(text=''), 'Unexpected serial-error label')])
def test_home_page_wants_stock(change, message):
    root = home()
    change(root)
    with pytest.raises(ValueError, match=f'^{message}$'):
        m1plus_ipod.home_page(root)


def test_home_card():
    """A Carousel card: its art clickable, pressed showing the _down art, the caption under it."""
    art, label = m1plus_ipod.home_card('folder')[3]
    assert art[2]['clickable'] == 'true' and art[2]['style:pressed:bg_image'] == 'home_card_folder_down'
    assert art[1][0] * 2 + art[1][2] == m1plus_ipod.CARD and label[2]['text'] == 'Folder'


def test_home_arrow(monkeypatch):
    """The carousel's arrows: slim white chevrons pointing out, drawn at four times ARROW_W, then shrunk to it."""
    calls = []
    monkeypatch.setattr(m1plus_ipod.ipod, 'imagemagick', lambda *a, data: calls.append((a, data)) or b'png')
    assert m1plus_ipod.home_arrow('home_left') == m1plus_ipod.home_arrow('home_right') == b'png'
    (left, data), (right, _) = calls
    side = m1plus_ipod.ARROW_W
    for args in (left, right):
        assert args[:3] == ('-size', f'{side * 4}x{side * 4}', 'xc:none') and args[args.index('-resize') + 1] == f'{side}x{side}!'
        assert args[args.index('-draw') + 1].startswith('scale 4,4 ') and args[-len(m1plus_ipod.ipod.PNG_OUT):] == tuple(m1plus_ipod.ipod.PNG_OUT)
    xs = [[int(x) for x in re.findall(r'[ML](\d+),', args[args.index('-draw') + 1])] for args in (left, right)]
    assert data == b'' and xs[0][1] < xs[0][0] == xs[0][2] and xs[1][1] > xs[1][0] == xs[1][2]  # < then >


def test_home_card_shortcut(monkeypatch):
    """The Shortcut card: an accent disc filling CARD_ART with the white glyph, drawn at 4x; pressed, the same at half
    brightness."""
    calls = []
    monkeypatch.setattr(m1plus_ipod.ipod, 'imagemagick', lambda *a, data: calls.append((a, data)) or b'png')
    assert m1plus_ipod.home_card_shortcut() == m1plus_ipod.home_card_shortcut(down=True) == b'png'
    (up, data), (down, _) = calls
    side, half = m1plus_ipod.CARD_ART, m1plus_ipod.CARD_ART / 2
    assert data == b'' and up[:3] == ('-size', f'{side * 4}x{side * 4}', 'xc:none') and up[up.index('-resize') + 1] == f'{side}x{side}!'
    assert up[up.index('-fill') + 1] == '#5B7CF9' and up[up.index('-draw') + 1] == f'scale 4,4 circle {half},{half} {half},0.5'
    assert up[up.index('-stroke') + 1] == 'white' and up[-len(m1plus_ipod.ipod.PNG_OUT):] == tuple(m1plus_ipod.ipod.PNG_OUT)
    shade = ('-channel', 'RGB', '-evaluate', 'multiply', '0.5', '+channel')
    at = down.index('-channel')
    assert '-evaluate' not in up and down[at:at + len(shade)] == shade and down[:at] + down[at + len(shade):] == up


def playing():
    """V2.3's playing_page.bin: app_gesture > view_local (its widgets as NP_LOCAL) and view_dlna, 438 high."""
    M1 = m1plus_ipod.M1
    cover = w(m1plus_ipod.M1_VIEW_COVER, kind='image')
    lyrics = w('view_lyrics', w('view_lrc', w('scroll_lrc', kind='scroll_view', self_layout='default(x=0,y=0,w=100%,h=100%)'), at=[33, 26, 254, 228]),
               w('label_lyricmsg', kind='label', at=[0, 100, 320, 28]))
    slide = w('slide_view', w('view', cover), lyrics, w('view_info'), kind='slide_view', self_layout='default(x=0,y=0,w=100%,h=254)')
    dots = w('slide_indicator', kind='slide_indicator', **{'style:normal:fg_color': '#000', 'style:normal:selected_fg_color': '#fff'})
    column = w('slide_view_view', slide, dots, *(w(n, kind='label') for n in ('label_playtime', 'label_playlen', 'label_index')),
               w('btn_more', kind='button'), w('btn_fav', kind='button'))
    buttons = w('view_buttons', *(w(n, kind='button') for n in m1plus_ipod.NP_BUTTONS), at=[0, 372, 320, 66])
    local = w('view_local', column, w('img_hr', kind='image', at=[280, 10, 28, 18], visible='false'),
              w('scrlabel_title', kind='hscroll_label'), w('scrlabel_artist', kind='hscroll_label'),
              w('btn_return', kind='button', at=[0, 0, 80, 36]),
              w('slider_play', kind='slider', at=[M1['NP_BAR_X'], 342, M1['NP_BAR_W'], 30], **{'style:normal:icon': 'thumb'}),
              w('img_repeata', kind='image', at=[M1['NP_BAR_X'], 380, 8, 8]), w('img_repeatb', kind='image', at=[M1['NP_BAR_X'], 380, 8, 8]),
              buttons, at=[0, 0, 320, 438])
    gesture = w('app_gesture', local, w('view_dlna', at=[0, 0, 320, 438]), kind='gesture', at=[0, 0, 320, 438])
    return ['window', [0, 0, 320, 480], {'name': 'playing_page'}, [gesture]]


def test_playing_page():
    """The top row (back, position, HR badge, heart, More), the art slide with the title, artist and album, the dots, the
    bar between the times and the transport row, all where m1plus_offsets.inc places them."""
    M1, ipod = m1plus_ipod.M1, m1plus_ipod.ipod
    root = m1plus_ipod.playing_page(playing())
    gesture, = root[3]
    local, dlna = gesture[3]
    assert gesture[1] == local[1] == dlna[1] == [0, 0, ipod.UI_W, ipod.BOTTOM] and root[2]['style:normal:bg_color'] == '#000000'
    assert names(local[3]) == ['slide_view_view', 'label_ipod_pos', 'img_hr', 'btn_fav', 'btn_more', 'btn_return', 'slider_play',
                               'img_repeata', 'img_repeatb', 'label_playtime', 'label_ipod_remain', 'view_buttons']
    column, pos, badge, fav, more, back, slider, a, b, elapsed, remain, buttons = local[3]
    assert names(column[3]) == ['slide_view', 'slide_indicator', 'label_playlen', 'label_index']
    slide_h = M1['NP_DOTS_Y'] - M1['NP_SLIDE_Y']
    slide, dots, total, index = column[3]
    assert column[1] == [0, M1['NP_SLIDE_Y'], ipod.UI_W, slide_h + 10] and slide[1][3] == slide_h and dots[1] == [0, slide_h, ipod.UI_W, 10]
    cover, title, artist, album = slide[3][0][3]
    assert cover[2]['clickable'] == 'true' and cover[1] == [M1['NP_ART_X'], M1['NP_ART_Y'] - M1['NP_SLIDE_Y'], M1['NP_ART'], M1['NP_ART']]
    assert names([title, artist, album]) == ['scrlabel_title', 'scrlabel_artist', 'label_ipod_album'] and album[2]['text'] == ''
    assert title[2]['delay'] == title[2]['lull'] == str(ipod.inc('MARQUEE_HOLD_MS'))
    assert (dots[2]['style:normal:fg_color'], dots[2]['style:normal:selected_fg_color']) == ('#555555', '#eeeeee')
    top = M1['NP_TOP_H']
    assert back[1] == [0, 0, M1['NP_BACK_W'], top] and more[1][0] + more[1][2] == ipod.UI_W and fav[1][0] + fav[1][2] == more[1][0]
    assert badge[1][0] + badge[1][2] + 4 == fav[1][0] and pos[1][0] == M1['NP_BACK_W'] + 8 and pos[1][0] + pos[1][2] == badge[1][0]
    assert index[2]['visible'] == total[2]['visible'] == 'false'
    assert slider[1] == [M1['NP_BAR_X'], M1['NP_BAR_CY'] - M1['NP_BAR_TOUCH'] // 2, M1['NP_BAR_W'], M1['NP_BAR_TOUCH']]
    assert slider[2]['style'] == 's_ipod_progress' and slider[2]['style:normal:icon'] == ''
    assert a[1][1] == b[1][1] == M1['NP_AB_Y'] and elapsed[1][1] == remain[1][1] == M1['NP_TIMES_Y']
    assert elapsed[1][0] == M1['NP_BAR_X'] and remain[1][0] + remain[1][2] == ipod.UI_W - M1['NP_BAR_X']
    assert buttons[1][1] == M1['NP_BUTTONS_Y'] and names(buttons[3]) == m1plus_ipod.NP_BUTTONS
    view_lrc, msg = slide[3][1][3]
    assert view_lrc[1] == [0, 0, ipod.UI_W, slide_h - 20] and view_lrc[3][0][2]['children_layout'].startswith('list_view(x=0,y=')
    assert msg[1][1] == (slide_h - 28) // 2


def _child(root, *path):
    node = root
    for name in path:
        node = next(n for n in node[3] if n[2].get('name') == name)
    return node


@pytest.mark.parametrize('change,message', [
    (lambda r: r[2].update(name='x'), 'Unexpected Now Playing page'),
    (lambda r: r[3][0][3].reverse(), 'Unexpected Now Playing views'),
    (lambda r: _child(r, 'app_gesture', 'view_local')[3].pop(), 'Unexpected Now Playing view'),
    (lambda r: _child(r, 'app_gesture', 'view_local', 'slide_view_view')[3].pop(), 'Unexpected Now Playing column'),
    (lambda r: _child(r, 'app_gesture', 'view_local', 'view_buttons')[3].pop(), 'Unexpected transport row'),
    (lambda r: _child(r, 'app_gesture')[1].__setitem__(3, 440), 'Unexpected Now Playing size'),
    (lambda r: _child(r, 'app_gesture', 'view_local', 'slide_view_view', 'slide_view')[2].update(self_layout=''), 'Unexpected Now Playing slides'),
    (lambda r: _child(r, 'app_gesture', 'view_local', 'slider_play')[1].__setitem__(1, 340), 'Unexpected progress bar'),
    (lambda r: _child(r, 'app_gesture', 'view_local', 'img_hr')[2].update(visible='true'), 'Unexpected top row'),
    (lambda r: _child(r, 'app_gesture', 'view_local', 'img_repeatb')[1].__setitem__(0, 0), 'Unexpected img_repeatb')])
def test_playing_page_wants_stock(change, message):
    root = playing()
    change(root)
    with pytest.raises(ValueError, match=f'^{message}$'):
        m1plus_ipod.playing_page(root)


def test_playing_page_lyrics_fit(monkeypatch):
    """Three lyric slots must fit the page above its 20 px foot."""
    monkeypatch.setitem(m1plus_ipod.ipod.O, 'LYRIC_SLOT', (m1plus_ipod.M1['NP_DOTS_Y'] - m1plus_ipod.M1['NP_SLIDE_Y'] - 20) // 3 + 1)
    with pytest.raises(ValueError, match='^Three lyric lines must fit the page$'):
        m1plus_ipod.playing_page(playing())


def test_playing_stock(monkeypatch):
    """Centred Now Playing: V2.3's audited page, its black under the art, the cover clickable on the centre line, the
    marquee holds, the iPod's bar on V2.3's row and the lyrics across their column."""
    M1, ipod = m1plus_ipod.M1, m1plus_ipod.ipod
    root = playing()
    _child(root, 'app_gesture', 'view_local', 'slide_view_view', 'slide_view', 'view', m1plus_ipod.M1_VIEW_COVER)[1] = [36, 0, 254, 254]
    data = ipod.encode(root)
    monkeypatch.setitem(m1plus_ipod.UI_ASSETS, m1plus_ipod.PLAYING_PAGE, m1plus_ipod.sha(data))
    out = ipod.decode(m1plus_ipod.playing_stock(data))
    named = {n[2].get('name'): n for n in ipod.walk(out)}
    assert out[2]['style:normal:bg_color'] == '#000000' and out[1] == root[1]
    cover = named[m1plus_ipod.M1_VIEW_COVER]
    assert cover[2]['clickable'] == 'true' and cover[1] == [(ipod.UI_W - 254) // 2, 0, 254, 254]
    hold = str(ipod.inc('MARQUEE_HOLD_MS'))
    assert all(named[n][2]['delay'] == named[n][2]['lull'] == hold for n in ('scrlabel_title', 'scrlabel_artist'))
    slider = named['slider_play']
    assert slider[1] == [M1['NP_BAR_X'], m1plus_ipod.NP_STOCK_BAR_CY - 15, M1['NP_BAR_W'], 30] and slider[2]['style:normal:icon'] == ''
    assert named['view_lrc'][2]['self_layout'] == 'default(x=0,y=0,w=100%,h=-20)'
    assert named['label_lyricmsg'][2]['self_layout'] == 'default(x=0,y=100,w=100%,h=28)'
    assert named['view_buttons'][1] == [0, 372, 320, 66] and named['app_gesture'][1] == [0, 0, 320, 438]  # V2.3's layout


@pytest.mark.parametrize('change,message', [
    (lambda r: r[2].update(extra='1'), 'playing_page.bin: unaudited UI asset'),
    (lambda r: _child(r, 'app_gesture', 'view_local', 'slide_view_view', 'slide_view', 'view', 'img_playcover')[1].__setitem__(0, 33),
     'Unexpected Centred cover'),
    (lambda r: _child(r, 'app_gesture', 'view_local', 'slider_play')[1].__setitem__(1, 340), 'Unexpected progress bar'),
    (lambda r: _child(r, 'app_gesture', 'view_local', 'slide_view_view', 'slide_view', 'view_lyrics', 'label_lyricmsg')[2].update(
        self_layout='default(x=0,y=0,w=100%,h=28)'), 'Unexpected lyrics page')])
def test_playing_stock_wants_stock(monkeypatch, change, message):
    root = playing()
    _child(root, 'app_gesture', 'view_local', 'slide_view_view', 'slide_view', 'view', m1plus_ipod.M1_VIEW_COVER)[1] = [36, 0, 254, 254]
    audited = m1plus_ipod.sha(m1plus_ipod.ipod.encode(root))
    change(root)
    data = m1plus_ipod.ipod.encode(root)
    monkeypatch.setitem(m1plus_ipod.UI_ASSETS, m1plus_ipod.PLAYING_PAGE, audited if 'unaudited' in message else m1plus_ipod.sha(data))
    with pytest.raises(ValueError, match=f'^{message}$'):
        m1plus_ipod.playing_stock(data)


def settings(rows=64):
    """A V2.3 settings page: the 50 px toolbar, then its list of rows a scroll view and V2.3's scroll bar, each 400 high."""
    lst = w('list_view', w('scroll_view', kind='scroll_view', at=[0, 0, 320, 400]), w('scroll_bar', kind='scroll_bar_m', at=[314, 0, 6, 400]),
            kind='list_view', at=[0, 50, 320, 400], default_item_height=str(rows))
    return ['window', [0, 0, 320, 480], {'name': 'audiosetting_page'}, [w(m1plus_ipod.NAVBAR, at=[0, 0, 320, 50]), lst]]


def test_settings_page():
    """The toolbar hidden and disabled, the list SET_ROWS rows of SET_ROW from SET_TOP, its scroll view and bar as tall."""
    ipod = m1plus_ipod.ipod
    root = m1plus_ipod.REWRITES['audiosetting_page.bin'](settings())
    nav, lst = root[3]
    assert nav[2]['visible'] == nav[2]['enable'] == 'false'
    g = ipod.SET0
    assert lst[1] == [0, g.set_top, 320, g.set_rows * g.set_row] and lst[2]['default_item_height'] == str(g.set_row)
    assert [c[1][3] for c in lst[3]] == [g.set_rows * g.set_row] * 2
    assert g.set_top + g.set_rows * g.set_row <= ipod.BOTTOM


def test_keylock_asset_widens_only_the_option_labels(monkeypatch):
    ipod = m1plus_ipod.ipod
    root = settings()
    rows = [w('listitem0', w('scrlabel0', kind='hscroll_label', at=[12, 20, 160, 20]), kind='list_item')]
    rows += [w(f'listitem{i}',
               w(f'scrlabel{i}', kind='hscroll_label', at=[12, 20, 160, 20], text=f'Option {i}'),
               w(f'img_choice{i}', kind='image', at=[282, 17, 26, 26]), kind='list_item')
             for i in (1, 2, 3)]
    root[3][1][3][0][3] = rows
    path = 'systemset/keylock_page.bin'
    stock = ipod.encode(root)
    monkeypatch.setitem(m1plus_ipod.UI_ASSETS, path, m1plus_ipod.sha(stock))
    out = ipod.decode(m1plus_ipod.patch_asset(path, stock))
    for row in rows[1:]:
        row[3][0][1][2] = 258
    assert out[3][1][3][0][3] == rows


@pytest.mark.parametrize('page', m1plus_ipod.M1_SETTINGS)
def test_m1_settings_pickers(page):
    """V2.3's own pickers (aesthetics 7b) take the settings rewrite: no toolbar, and the scroll bar (Update Local
    Music's is 372 high) as tall as the list."""
    g = m1plus_ipod.ipod.SET0
    root = settings()
    root[3][1][3][1][1][3] = 372
    label = w('scrlabel_auto', kind='hscroll_label', at=[12, 20, 160, 20])
    if page == 'systemset/updatemusic_page.bin':
        root[3][1][3][0][3].append(w('listitem_auto', label, w('img_autoswitch', kind='image', at=[251, 16, 57, 28]),
                                     kind='list_item'))
    nav, lst = m1plus_ipod.REWRITES[page](root)[3]
    assert label[1][2] == (231 if page == 'systemset/updatemusic_page.bin' else 160)  # up to the switch
    assert nav[2]['visible'] == nav[2]['enable'] == 'false' and page in m1plus_ipod.AUDIT['m1_only']
    assert lst[2]['default_item_height'] == str(g.set_row) and [c[1][3] for c in lst[3]] == [g.set_rows * g.set_row] * 2


@pytest.mark.parametrize('change,message', [
    (lambda r: r[3][0][1].__setitem__(2, 300), 'audiosetting_page.bin: unexpected toolbar'),
    (lambda r: r[3][0][2].update(name=m1plus_ipod.NAVBAR + '_x'), 'audiosetting_page.bin: unexpected toolbar'),
    (lambda r: r[3][1][2].update(default_item_height='78'), 'audiosetting_page.bin: unexpected settings list'),
    (lambda r: r[3][1][3].pop(), 'audiosetting_page.bin: unexpected settings list')])
def test_settings_page_wants_stock(change, message):
    root = settings()
    change(root)
    with pytest.raises(ValueError, match=f'^{message}$'):
        m1plus_ipod.REWRITES['audiosetting_page.bin'](root)


def slides():
    """A V2.3 Date & Time page: a slide view of two slides, each its own numbered 50 px toolbar over a list of 64 px
    rows to the slide's foot, the indicator under the slides."""
    def slide(i, height):
        lst = w('list_view', w('scroll_view', kind='scroll_view', at=[0, 0, 320, height - 50]),
                w('scroll_bar', kind='scroll_bar_m', at=[314, 0, 6, height - 50]), kind='list_view', at=[0, 50, 320, height - 50],
                default_item_height='64')
        return w(f'view_slide{i}', w(f'{m1plus_ipod.NAVBAR}{i}', at=[0, 0, 320, 50]), lst, at=[0, 0, 320, height])
    holder = w('slide_view_view', w('slide_view', slide(1, 400), slide(2, 380), kind='slide_view'), w('slide_indicator', kind='slide_indicator'))
    return ['window', [0, 0, 320, 480], {'name': 'datetime_page'}, [holder]]


@pytest.mark.parametrize('page', m1plus_ipod.SETTINGS_SLIDES)
def test_settings_page_slides(page):
    """Each slide loses its own toolbar, and its list runs from SET_TOP to the slide's foot, its scroll view and bar as
    tall."""
    g = m1plus_ipod.ipod.SET0
    stock = slides()
    note = w('standby_labelinfo', kind='label', line_wrap='true')
    if page == 'systemset/powermanager_page.bin':
        stock[3][0][3][0][3][1][3][1][3][0][3].append(note)  # in the second slide's scroll view
    root = m1plus_ipod.REWRITES[page](stock)
    assert note[2].get('word_wrap') == ('true' if page == 'systemset/powermanager_page.bin' else None)
    holder, = root[3]
    for slide, height in zip(holder[3][0][3], (400, 380)):
        nav, lst = slide[3]
        assert nav[2]['visible'] == nav[2]['enable'] == 'false' and slide[1][3] == height
        assert lst[1] == [0, g.set_top, 320, height - g.set_top] and lst[2]['default_item_height'] == str(g.set_row)
        assert [c[1][3] for c in lst[3]] == [height - g.set_top] * 2
    assert holder[3][1] == slides()[3][0][3][1]


@pytest.mark.parametrize('change,message', [
    (lambda r: r[3][0][3][0][3][1][3][0][1].__setitem__(3, 40), 'unexpected toolbar'),
    (lambda r: r[3][0][3][0][3][0][3].append(w(m1plus_ipod.NAVBAR + '9', at=[0, 0, 320, 50])), 'unexpected toolbar'),
    (lambda r: r[3][0][3][0][3][1][3][1][2].update(default_item_height='78'), 'unexpected settings list')])
def test_settings_page_slides_want_stock(change, message):
    """A slide whose toolbar isn't one 320x50 navigationbar_view, or whose list isn't V2.3's, is refused."""
    path = m1plus_ipod.SETTINGS_SLIDES[0]
    root = slides()
    change(root)
    with pytest.raises(ValueError, match=f'^{path}: {message}$'):
        m1plus_ipod.REWRITES[path](root)


def library():
    """A V2.3 library page: an empty toolbar V2.3 fills at run time, then a table of 60 px rows from y 50 to BOTTOM, its
    310 px client and its scroll bar."""
    tall = m1plus_ipod.ipod.BOTTOM - 50
    pitch = m1plus_ipod.M1['LIB_STOCK_PITCH']
    row = w('table_row', kind='table_row', at=[0, 0, 310, pitch], self_layout=f'default(w=100%,h={pitch})')
    table = w('table_view', w('table_client', row, kind='table_client', at=[0, 0, 310, tall]),
              w('scroll_bar', kind='scroll_bar_m', at=[310, 0, 10, tall]), kind='table_view', at=[0, 50, 320, tall])
    return ['window', [0, 0, 320, 480], {'name': 'allmusic_page'}, [w(m1plus_ipod.NAVBAR, at=[0, 0, 320, 50]), table]]


def test_library_page():
    """The toolbar hidden, the table from the top to BOTTOM, its client the screen's width, the rows at the iPod pitch."""
    ipod = m1plus_ipod.ipod
    root = m1plus_ipod.REWRITES['allmusic_page.bin'](library())
    nav, table = root[3]
    assert nav[2]['visible'] == nav[2]['enable'] == 'false'
    assert table[1] == [0, 0, 320, ipod.BOTTOM]
    client, bar = table[3]
    assert client[1] == [0, 0, ipod.UI_W, ipod.BOTTOM] and bar[1][3] == ipod.BOTTOM
    assert client[3][0][2]['self_layout'] == f'default(w=100%,h={ipod.PITCH})'


def test_library_page_folders_layout():
    """Folders' table places itself over its geometry, so its layout follows."""
    root = library()
    root[3][1][2]['self_layout'] = f'default(x=0,y=50,w=100%,h={m1plus_ipod.ipod.BOTTOM - 50})'
    table = m1plus_ipod.REWRITES['folder_page.bin'](root)[3][1]
    assert table[2]['self_layout'] == f'default(x=0,y=0,w=100%,h={m1plus_ipod.ipod.BOTTOM})'


def test_library_page_keeps_a_childs_own_height():
    """Only a child as tall as V2.3's list takes the new list's height; one of its own height keeps it."""
    root = library()
    root[3][1][3][1][1][3] = 200
    table = m1plus_ipod.REWRITES['allmusic_page.bin'](root)[3][1]
    client, bar = table[3]
    assert client[1][3] == m1plus_ipod.ipod.BOTTOM and bar[1][3] == 200


@pytest.mark.parametrize('change,message', [
    (lambda r: r[3][0][3].append(w('btn')), 'allmusic_page.bin: unexpected toolbar'),
    (lambda r: r[3][1][1].__setitem__(3, 300), 'allmusic_page.bin: unexpected list'),
    (lambda r: r[3].append(w('list_view', kind='list_view')), 'allmusic_page.bin: unexpected list'),
    (lambda r: r[3][1][2].update(self_layout='default(x=0,y=50,w=100%,h=300)'), 'allmusic_page.bin: unexpected list layout'),
    (lambda r: r[3][1][3].append(w('x', kind='label')), 'allmusic_page.bin: unexpected list child')])
def test_library_page_wants_stock(change, message):
    root = library()
    change(root)
    with pytest.raises(ValueError, match=f'^{message}$'):
        m1plus_ipod.REWRITES['allmusic_page.bin'](root)


@pytest.mark.parametrize('path', ['dialog/kbaddplaylist_dialog.bin', 'playset/equalizer_page.bin'])
def test_patch_asset_leaves_a_page_without_a_rewrite(monkeypatch, path):
    """An audited page that REWRITES doesn't name ships as it is, once it round-trips as its kind."""
    root = w(path, kind='dialog' if path.startswith('dialog/') else 'window')
    data = m1plus_ipod.ipod.encode(root)
    monkeypatch.setitem(m1plus_ipod.UI_ASSETS, path, m1plus_ipod.sha(data))
    assert path not in m1plus_ipod.REWRITES and m1plus_ipod.patch_asset(path, data) == data


def test_patch_asset_applies_the_rewrite(monkeypatch):
    """A REWRITES page is decoded, rewritten and encoded: the bytes of its rewritten tree."""
    data = m1plus_ipod.ipod.encode(settings())
    monkeypatch.setitem(m1plus_ipod.UI_ASSETS, 'audiosetting_page.bin', m1plus_ipod.sha(data))
    out = m1plus_ipod.patch_asset('audiosetting_page.bin', data)
    assert out != data and out == m1plus_ipod.ipod.encode(m1plus_ipod.REWRITES['audiosetting_page.bin'](settings()))


@pytest.mark.parametrize('path,root,message', [
    ('audiosetting_page.bin', settings(), 'audiosetting_page.bin: unaudited UI asset'),
    ('dialog/kbaddplaylist_dialog.bin', w('x', kind='window'), 'dialog/kbaddplaylist_dialog.bin: expected a dialog page'),
    ('system_bar.bin', w('system_bar'), 'system_bar.bin: expected a system_bar page'),
    ('playset/equalizer_page.bin', w('x', kind='dialog'), 'playset/equalizer_page.bin: expected a window page')])
def test_patch_asset_wants_stock(monkeypatch, path, root, message):
    """The bytes must be the audited ones, and the page the kind its path says."""
    data = m1plus_ipod.ipod.encode(root)
    monkeypatch.setitem(m1plus_ipod.UI_ASSETS, path, m1plus_ipod.sha(b'' if 'unaudited' in message else data))
    with pytest.raises(ValueError, match=f'^{message}$'):
        m1plus_ipod.patch_asset(path, data)


def test_patch_asset_wants_a_round_trip(monkeypatch):
    """A page whose bytes don't come back from its decoded tree (here, bytes after a type's NUL) is refused."""
    data = bytearray(m1plus_ipod.ipod.encode(w('x', kind='window')))
    data[4 + len('window') + 1] = ord('!')
    monkeypatch.setitem(m1plus_ipod.UI_ASSETS, 'home_page.bin', m1plus_ipod.sha(bytes(data)))
    with pytest.raises(ValueError, match='^home_page.bin: UI round trip differs$'):
        m1plus_ipod.patch_asset('home_page.bin', bytes(data))


def test_patch_style(monkeypatch):
    """A style file takes its audited edits through the copy's patch_style."""
    monkeypatch.setitem(m1plus_ipod.AUDIT['styles'], 'other.bin', style_audit(CLEAR_ROWS))
    assert m1plus_ipod.patch_style('other.bin', list_styles()) == list_styles(normal=CLEAR, focused=CLEAR)
    with pytest.raises(KeyError):
        m1plus_ipod.patch_style('unaudited.bin', list_styles())


SYMBOLS = {'compact_set_row_layout': 0x40a000, 'ipod_list_layout': 0x40b000, 'ringnav_boot': 0x40c000}


def code_patches():
    """(address, V2.3 word, patched word, purpose) for each word patch_code changes, in its order."""
    audit, M1 = m1plus_ipod.AUDIT, m1plus_ipod.M1
    values = {'pitch': M1['LIB_PITCH'], 'body': M1['LIB_BODY']}
    immediates = [(int(at, 16), int(old, 16), int(old, 16) & 0xffff0000 | values.get(group['value'], group['value']), group['purpose'])
                  for group in audit['immediates'] for at, old in group['sites']]
    rows = audit['row_layout_calls']
    playing, home = audit['playing'], audit['home']
    return [*immediates, *[(int(at, 16), int(old, 16), 0x0c102800, rows['purpose']) for at, old in rows['sites']],
            *[(at, 0x0320f809, 0, 'library rebind retains the width owned by its row layouter') for at in (0x534b6c, 0x529520)],
            (M1['LIST_VIEW_LAYOUT_SLOT'], M1['LIST_VIEW_LAYOUT'], 0x40b000, 'settings lists stack SET_ROW rows and map their children'),
            *[(int(at, 16), int(old, 16), int(new, 16), why) for at, old, new, why in playing['status_tap']],
            *[(int(at, 16), int(old, 16), 0, why) for _, _, at, old, why in home['unbound']],
            (int(home['boot_resume'][0], 16), int(home['boot_resume'][1], 16), 0x0c103000, home['boot_resume'][2])]


def code_pins():
    """(address, V2.3 word, purpose) for each word patch_code needs as it is."""
    playing, home = m1plus_ipod.AUDIT['playing'], m1plus_ipod.AUDIT['home']
    return [*[(int(at, 16), int(old, 16), why) for group in ('recursive_lookups', 'ab_dots', 'volume_init') for at, old, why in playing[group]],
            *[(int(at, 16), int(old, 16), why) for at, old, why in home['safe_returns']],
            *[(int(at, 16), int(event, 16), 'the pointer-up event id') for at, event, *_ in home['unbound']]]


def demo():
    """A synthetic demo holding V2.3's word at every patched and pinned site."""
    data = image(0x510000)
    for at, old, *_ in [*code_patches(), *code_pins()]:
        struct.pack_into('<I', data, at - 0x3ff000, old)
    return data


def test_patch_code():
    """Every audited word patched in order, each in the manifest; every pinned word left as it is."""
    patches, pins = code_patches(), code_pins()
    assert len({at for at, *_ in patches + pins}) == len(patches) + len(pins)
    data = demo()
    assert m1plus_ipod.patch_code(data, dict(SYMBOLS)) == [{'address': hex(at), 'original': hex(old), 'patched': hex(new), 'purpose': why}
                                                           for at, old, new, why in patches]
    assert [struct.unpack_from('<I', data, at - 0x3ff000)[0] for at, *_ in patches] == [new for _, _, new, _ in patches]
    assert [struct.unpack_from('<I', data, at - 0x3ff000)[0] for at, *_ in pins] == [old for _, old, _ in pins]


@pytest.mark.parametrize('pinned', [0, -1])
def test_patch_code_wants_the_pinned_words(pinned):
    """A pinned word that isn't V2.3's stops the patch, naming its address and why it's pinned."""
    at, old, why = code_pins()[pinned]
    data = demo()
    struct.pack_into('<I', data, at - 0x3ff000, old ^ 1)
    with pytest.raises(ValueError, match='^' + re.escape(f'{at:#x}: unexpected instruction ({why})') + '$'):
        m1plus_ipod.patch_code(data, dict(SYMBOLS))


def test_pin():
    data = image(0x1000)
    struct.pack_into('<I', data, 0x1010, 0x24060001)
    assert m1plus_ipod.pin(data, 0x400010, 0x24060001, 'kept') is None
    with pytest.raises(ValueError, match=r'^0x400010: unexpected instruction \(kept\)$'):
        m1plus_ipod.pin(data, 0x400010, 0x24060000, 'kept')
    with pytest.raises(ValueError, match='^Unmapped address 402000$'):
        m1plus_ipod.pin(data, 0x402000, 0, 'kept')


def test_every_rewrite_is_tested():
    """Each REWRITES entry's function has a synthetic tree here: the nine pages, the settings pages and the library."""
    tested = {m1plus_ipod.status_bar, m1plus_ipod.home_page, m1plus_ipod.playing_page, m1plus_ipod.bigcover_page,
              m1plus_ipod.volume_dialog, m1plus_ipod.quick_settings, m1plus_ipod.confirm_dialog, m1plus_ipod.msginfo_dialog,
              m1plus_ipod.rippercompleted_dialog}
    pages = set(m1plus_ipod.REWRITES)
    factories = pages - {p for p, f in m1plus_ipod.REWRITES.items() if f in tested}
    assert factories == {p for p in m1plus_ipod.AUDIT['navbar_only'] if p not in m1plus_ipod.SETTINGS_TOOLBAR_SWITCHES} | set(
        m1plus_ipod.M1_SETTINGS) | set(m1plus_ipod.LIBRARY_PAGES)
