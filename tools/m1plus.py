#!/usr/bin/env python3
"""The M1 Plus target: its V2.3 tables and its own build pipeline, beside upstream's tools/build.py.

build.py keeps upstream's Q2 code; its build() hands an M1 Plus input to build() here
(docs/m1plus-roadmap.md U1). V2.3 and Q2 stock V1.39 share the Bluetooth and TagLib binaries, so both targets use
the same patch tables for them. The M1's demo and hciplayer tables use addresses from its own V2.3 binaries."""
import hashlib, io, json, re, shlex, struct, subprocess, tarfile, zipfile
from typing import Any, cast
from build import (BTCTL_SHA, THTTPD_CONF, THTTPD_HOOK, BUSYBOX, guard, ROOT, NAVIGATION, GENRE_ALBUMS, QUOTE_SIZES, RECORD_SORTS, SCAN_SLEEPS, SHUFFLE_FILL, TIMEZONES, TIMEZONE_ORDER, VERSION, TAG, BASE, SCRATCH, SCRATCH_MAX, RING_STEP, FLAGS, FUNCTIONS, GLOBALS, CONTEXT_DATA, HELPER,
                   HELPER_LIKE, HELPER_LIBS, BOOT, REMOTE, S90PLAY, TAKEOVER_FLAG, BOOT_HOOK, S11LOGO, LOGO_HOOK,
                   REMOTE_HOOK, LOG_HOOK, BLUEALSA, BLUEALSA2, BLUEALSA_APLAY, patch_bt_receive, BT_KEEPALIVE, BLUETOOTHD, BT_GRACE, SCROBBLE_CA, WATCHDOG, WATCHDOG_SLEEP, RTC_WRITE, RTC_READ, WIFI_LPS, ICONS,
                   STOCK_EQ, OBSOLETE, TAG_C, TAGLIB, WEB, FONT, append_payload, check, check_rootfs_size, need, dev_build, dev_tag, fileoff, jpeg_size, patch_bluealsa, patch_m4b_cover, patch_id3_frames,
                   font_letters, font_quotes, patch_web, run, segments, sha, source_sha256, symbols, DEFAULT_CONFIG, default_config,
                   APP_UID, GLYPH_FALLBACK_MACRO, cjk_drop_bits, cjk_drop_macro, Q2MOUNT, Q2MOUNT_SH, SD_MOUNT, SD_MOUNT_HOOK, WIFI_CONNECT, PASSWD,
                   PASSWD_HOOK, GROUP, GROUP_HOOK, CARD_MOUNT_LINE, WIFI_RESCAN, CJK, ENGLISH, ENGLISH_IN,
                   T9_H, T9_PAGES, T9_ROWS, LABELS, relabel, PIXEL_LEAVES, check_words, got, patch_pinyin, patch_sort_digits, CUE_SORT_PATHS, SORT_DIGITS, j, jal)

MODEL = 'Shanling M1 Plus'
M1PLUS_BIN_SHA = 'eddbec78d1994e64973461fe46ebcfad5022a448bde529fd0cbadbf6e183aef4'
M1PLUS_ZIP_SHA = '794e36a70515fd77bfe40ee519be31bb9dff53f2c5d0cd864d152ee54365d437'
M1PLUS_DEMO_SHA = 'e6d2f957a9b7c9812aae8c9e81c477de9907954a995f7a545d9740f639974bd1'
M1PLUS_GP = 0xa08550
# V2.3's wifi_connect.sh is V1.39's, and gets what build.py's WPA_HOOK adds but q2wlan: the saved passwords root's alone,
# and the rescan watcher (WIFI_RESCAN) after the supplicant.
WPA_LINE = b'\twpa_supplicant -Dnl80211 -i$INTERFACE -c$WPA_CONF -B\n'
M1PLUS_WPA_HOOK = (WPA_LINE, b'\tumask 077\n\tchmod 600 $WPA_CONF\n' + WPA_LINE + WIFI_RESCAN)
# The M1's edition letter in the tag where the Q2's is I (build.py TAG, V159I): V159M, and dev builds
# end in m (V02Gm), so no M1 tag equals a Q2 one.
M1_TAG = TAG[:-1] + 'M'

def web_page(path, data):
    """The Wi-Fi transfer page as the Q2's (build.py WEB), its title the M1's."""
    data = patch_web(path, data)
    if path == 'usr/share/web/index.html':
        check(data.count(b'Shanling Q2') == 2, f'Unexpected {path}: the title')
        data = data.replace(b'Shanling Q2', MODEL.encode())
    return data

# Wi-Fi transfer's firmware() guard (assets/web/q2cgi) refuses uploads over the card root's update image and Network
# Update's part, the Q2's update.tar and update.tar.part. The M1's are update.bin and update.bin.part (NU_FILE in
# patch/m1plus_offsets.inc), so its q2cgi names those; the comment above the guard still names the Q2's.
Q2CGI_FIRMWARE = [(b'case $n in update.tar|update.tar.part|', b'case $n in update.bin|update.bin.part|'),
                  (b'for h in update.tar update.tar.part ', b'for h in update.bin update.bin.part ')]

def m1_q2cgi(data):
    """The Q2's safe file-manager CGI with its firmware() guard on the M1's update.bin (Q2CGI_FIRMWARE)."""
    for old, new in Q2CGI_FIRMWARE:
        check(data.count(old) == 1, f'Unexpected q2cgi: {old.decode()}')
        data = data.replace(old, new)
    return data

# V2.3's Tidal pages make several HTTPS requests at once. mbedTLS's connections share state (PSA's), which it locks only
# with these (docs/third-party.md#curl-and-mbedtls).
MBEDTLS_THREADS = ['MBEDTLS_THREADING_C', 'MBEDTLS_THREADING_PTHREAD']

def m1_thirdparty():
    """tools/thirdparty.py with the M1's mbedTLS options, so its components and their cache keys are the M1's."""
    import thirdparty
    thirdparty.MBEDTLS_SET = [*MBEDTLS_THREADS]
    return thirdparty

def m1_dev_tag(number):
    return dev_tag(number)[:-1] + 'm'

INPUTS = {M1PLUS_ZIP_SHA: ('M1 Plus Firmware V2.3/update.bin', M1PLUS_BIN_SHA), M1PLUS_BIN_SHA: (None, M1PLUS_BIN_SHA)}
# Stock routines only the M1 Plus payload calls, beside build.py's FUNCTIONS (compile_common merges them).
M1PLUS_FUNCTIONS = {
 'get_id3info': ('int', 'void'),  # the playing song's tags, into playsong_id3info, song_name and song_artist
 'm1_home_click': ('int', 'void *, event_t *'),
 'dmrStartService': ('int', 'const char *, int'),  # the DLNA receiver's start, always 1 (m1plus_dlna.c)
 'main_loop_queue_event': ('int', 'void *, const void *'),  # card-player touch requests
 'toolsThumbSpecCover': ('int', 'const char *, const char *, int, int'),
 # the one file's cover; the last divides its limit of 1 MiB a PNG, 1 as V2.3's own call has it (0x4dfca0)
 'toolsTidalSpecCover': ('int', 'const char *, const char *, int, int, int'),
 'set_hscroll_label_attribute': ('void', 'widget_t *'),
 'label_set_line_wrap': ('int', 'widget_t *, int'),
 # Home's art (ipod-ui 4.5): image_manager_unload_bitmap_by_name (patch/m1plus_nav_shims.c) is V2.3's lookup by name, which
 # copies the cached bitmap_t, then its unload of that bitmap's entries
 'image_manager_lookup': ('int', 'image_manager_t *, const char *, void *'),
 'image_manager_unload_bitmap': ('int', 'image_manager_t *, void *'),
 # its four corner radii, the width and the edges (0xffff all), as V1.32's wrapper (0x63d034) passes them
 'canvas_stroke_rounded_rect_ex': ('int', 'canvas_t *, const void *, const void *, const void *, unsigned, unsigned, unsigned, unsigned, unsigned, unsigned'),
 'widget_add_child': ('int', 'widget_t *, widget_t *'),
 'widget_remove_child': ('int', 'widget_t *, widget_t *'),  # out of its parent, not destroyed
 'widget_get_window': ('widget_t *', 'widget_t *'),
 'window_manager_dispatch_window_event': ('int', 'widget_t *, int'),  # a window's open, background, foreground or close event
 # Now Playing's refresh (now_playing.c np_front_m1): a non-zero second argument redraws the whole page
 'show_player_face': ('int', 'widget_t *, int'),
 'text_selector_get_value': ('int', 'widget_t *'),  # the Sleep Timer's (m1plus_nav_power.c), as V2.3's Back reads them
 # V2.3's Lock screen page: its pick of picture index (lockscreen.c lockscreen_page)
 'saver_pick': ('int', 'widget_t *, int'),
 'shutdown_pick': ('int', 'widget_t *, int'),
 # V2.3's Play mode page's other two calls (0x4a06e8): the M1 Plus's config_playmode (patch/peq.h)
 'notifyPlayMode': ('int', 'void'),
 'dmrSendPlayMode': ('int', 'int'),
 'deleteMusicFromPlaylist': ('int', 'void *'),  # the record's row in the playlist its cd_num names
 'playlist_sort_by_alphabet': ('int', 'void'),  # a playlist's Sort: 1 by name, 0 Time added
 'volume_refresh': ('void', 'widget_t *'),  # the volume dialog shows the output's level
 'text_edit_set_select': ('int', 'widget_t *, unsigned, unsigned'),  # the M1 Plus's edit_set_select (patch/m1plus_peq.h)
 'text_edit_get_cursor': ('unsigned', 'void *'),  # and its edit_get_cursor
 'navigator_replace': ('int', 'const char *'),  # Tidal's login in its main page's place (m1_tidal_login)
 # a System row's icon and label name by its syssetMenu id, -1 past the menu (Controls' Double Tap to Turn On)
 'get_systemset_showinfo': ('int', 'int, char *'),
 # Delete Playlist's ticked rows (m1plus_nav_playlist_delete.inc): pvec_selectrecord, a libcstl vector of int
 # (1 ticked), as V2.3's own select_recordempty (1 when none is) and batch_delete_file walk it
 'select_recordempty': ('int', 'void'),
 # libcstl's vector_size, named apart: the name is also clang's vector attribute (nightshift.c's warm_four, 2.0.6)
 'cstl_vector_size': ('unsigned', 'void *'),
 'vector_at': ('void *', 'void *, unsigned'),
 # Bluetooth Options' rows of V2.3's (settings.c bt_setting): each one's builder, and the click the page binds
 'btname_listitem_layout': ('void', 'widget_t *'),
 'bluetoothquality_listitem_layout': ('void', 'widget_t *'),
 'btvoladj_listitem_layout': ('void', 'widget_t *'),
 'btmenu_row_click': ('int', 'void *, event_t *'),
}
WM_PAINT_LEAF_M1PLUS = ('window_manager_paint', 0x67bd44, 'ringnav_wm_paint', (0x10800009, 0, 0x8c820088))
# style_get_gradient (docs/m1plus-ipod-ui.md 4.1) is the Q2's leaf again: beqz a0; nop; lw v0, 0(a0), then the
# style vtable's get_gradient (+0x18) tail-called. style_get_color's own bal to it returns to
# STYLE_COLOR_GRADIENT_RET (offsets.inc), which the payload's leaf tells apart.
GRADIENT_LEAF_M1PLUS = ('style_get_gradient', 0x65e19c, 'ringnav_style_gradient', (0x10800009, 0, 0x8c820000))
QUEUE_LEAF_M1PLUS = ('main_loop_queue_event', 0x65d118, 'ringnav_queue_event', (0x10800008, 0, 0x8c990018))
# font_get_glyph is the Q2's leaf again (build.py FONT_GLYPH_LEAF), replaced whole: a language pack's font (script.c)
FONT_GLYPH_LEAF_M1PLUS = ('font_get_glyph', 0x654ab0, 'ringnav_font_glyph', (0x10800008, 0, 0x8c990024))
# Hooked bodies whose whole code is checked first: words and their SHA-256. lcd_mem_draw_glyph (raster.c) has no symbol in
# V2.3; CALL_SITES' GLYPH_DRAW pins the store that puts it in the screen's lcd. The kana loop is V1.39's (build.py check_kana).
BODIES_M1PLUS = {
    'lcd_mem_draw_glyph': (247, '9c702bdb9660a5356da0e7446591fda46ff5d88376584a9505fb782cae677aee'),
    'tools_fix_kana_combining_marks': (67, 'ebd1b930df64d86dbcf287afb37b12146f2d2ee7f2a1e8df5680ad332df61ae1'),
}
# build.py's patch_sort_digits and patch_pinyin at V2.3's twins. The six comparators (folder_cmp_pinyin 0x5de810 to
# library_name_cmp 0x5e4df0) are V1.39's code 0x13cd0 on, but for GOT slots and the "%s" they load; utf8_to_pinyin is at
# 0x73e7f0. SORT_TRIMS' four calls are CALL_SITES'.
SORT_SITES_M1PLUS = (M1PLUS_GP, 0x5a08, tuple(a + 0x13cd0 for a in CUE_SORT_PATHS),
                     tuple((a + 0x13cd0, *scan) for a, *scan in SORT_DIGITS), ())
PINYIN_M1PLUS = (0x73e828, 0x73e890, 0x73e9ac)
BLUEALSA_SHA = '23a586376a3a90364247fe339419eec3b71a28d97e5daac768b937f5c48a8bb7'  # the same binary in Q2 V1.39 and M1 Plus V2.3
# V2.3's lock clock formats: its 12-hour clock_time pair written as the 24-hour one (build.py's until 2.0.0, whose
# V1.39 lock clock is 24-hour only).
LOCK_CLOCK_12H = (b'hh:mm\0\0\0HH:TT\0', b'hh:mm\0\0\0H:mm\0\0')
# HiFi Music's sign-in and account pages' title and Register button, which V2.3 sets from literals in its code
# (widget_set_text_utf8 in dialog_userlogin_page_init and dialog_userlogout_page_init): Account and Sign Up, in place.
HIFI_ACCOUNT = (b'navbar_signin_style\0' + '注册\0\0用户登录\0'.encode(), b'navbar_signin_style\0Sign Up\0Account\0\0\0\0\0\0')
# Call-site patches: stock calls and words the payload replaces, per model, each found in that model's
# own demo (docs/m1plus-roadmap.md section 4). Each entry is (address, original word, replacement): a str
# replacement is a jal to that payload symbol ('j name': a j), None pins the word unchanged. A model without an entry
# leaves that behaviour stock. build.py applies the Q2's with upstream's own code; build() here applies
# the M1's; test/m1plus/build.py and test/m1plus/patch.py read both.
# V2.3's QUOTE_SIZES (build.py): the list and search queries that pass toolsReplceQuote (0x5f1be8) strlen, by the
# room each cleared. Its other 24 callers pass their buffer's size (test/m1plus/build.py counts them all).
M1PLUS_QUOTE_SIZES = {
    150: (0x4ec2ac,),  # getAlbumByGenre
    300: (0x4eb5a8, 0x4eb9d8, 0x4ebe30,  # getAlbumByArtist, ByAlbumArtist, ByComposer
          0x4ecf08, 0x4ed030, 0x4ed158, 0x4ed324,  # getMusicBySonger, ByComposer, ByGenre, ByAlbum
          0x4ed444, 0x4ed59c, 0x4ed5d4, 0x4ed710, 0x4ed868, 0x4ed8a0,  # getMusicByAlbumAndSonger, ...AndAlbumSonger
          0x4ed9dc, 0x4edb34, 0x4edb6c, 0x4edca8, 0x4ede00, 0x4ede38),  # ...AndComposer, ...AndGenre
    512: (0x4edf3c, 0x4ee04c, 0x4ee158, 0x4ee264, 0x4ee370),  # Search
}
# V2.3's RECORD_SORTS (build.py): each jalr algo_sort_if on a list just read, by its distance from the lw $t9 it takes.
# The tenth and last load of the import, 0x5f3120, is in a copy of toolsQueryDbTable's code (0x5f2f9c) nothing calls,
# where V1.39 has toolsQueryContentDbTable: it stays stock's.
M1PLUS_RECORD_SORTS = {
    4: (0x5f2b20, 0x5f2d58, 0x5ed1f0),  # toolsQueryDbTable, toolsQueryDbTableAndSort, toolsLoadDirectory
    36: (0x4ecdec, 0x4ed2e8, 0x4ed53c, 0x4ed808, 0x4edad4, 0x4edda0),  # getAllOftenRecord, the five getMusicByAlbum's
}
# The status bar's height, the screen y the iPod pages' lists start at (LETTER_STRIP).
STATUS_H = int(need(re.search(r'^#define STATUS_H (\d+)', (ROOT/'patch/m1plus_offsets.inc').read_text(), re.M),
                    'Missing M1 STATUS_H')[1])
CALL_SITES: dict[str, dict[str, tuple[tuple[int, int, int | str | None], ...]]] = {
    'q2': {
        'TRANSFER_CLOSE': ((0x51d638, 0x0320f809, 'ringnav_transfer_close'),),
        'GENRE_ALBUMS': GENRE_ALBUMS,
        'SCAN_SLEEPS': tuple((site, 0x0320f809, 0) for site, _ in SCAN_SLEEPS),
        'AB_X_CALLS': tuple((a, 0x04110000 | ((0x53f4f8-a-4)//4 & 0xffff), 'ringnav_ab_x') for a in (0x53f698, 0x53f714, 0x53f724)),
        'TABLE_LOAD_CALL': ((0x5e0d5c, 0x0320f809, 'ringnav_table_load'),),
        'COVERINFO_CALL': ((0x493888, 0x0320f809, 'app_coverinfo_call'),),
        # albumcoverinfo_init's and foldercoverinfo_init's jalr _deque_push_back -> jal ringnav_cover_push (1.7.6)
        'COVER_PUSH': ((0x4f8258, 0x8f99f81c, None), (0x4f8264, 0x0320f809, 'ringnav_cover_push'),
                       (0x4f8404, 0x8f99f81c, None), (0x4f840c, 0x0320f809, 'ringnav_cover_push')),
        'HSCROLL_LULL': ((0x5ff908, 0x0320f809, 'ringnav_hscroll_lull'),),
        'HSCROLL_ONCE': ((0x5ff820, 0x1440002f, 0x1000002f),),
        # config_init's bal config_playmode becomes jal ringnav_bootmode, which keeps the saved queue
        # while it applies the boot play mode, and reads Artists.
        'BOOT_MODE_CALL': ((0x507c2c, 0x0411e93a, 'ringnav_bootmode'),),
        # Stock init builds the Songs view (0x4afa1c); it calls the stock Albums tab click handler
        # (0x4aec8c) instead, which sets the tab state, queries the artist's albums and builds them.
        'ARTIST_ALBUMS': ((0x4b142c, 0x2739fa1c, 0x2739c7ec), (0x4b1430, 0x0411f97a, 0x0411f705)),
        # saveExternM3uFile's snprintf of the exported file's path (build.py M3U_NAME_CALL): a name FAT takes.
        'M3U_NAME_CALL': ((0x51bd14, 0x0320f809, 'ringnav_m3u_name'),),
        # mclNextSong's bal mcl_shuffle_pick; the payload calls the stock pick, then applies a pending
        # Play next. Its delay slot (a0=1) stays.
        'SHUFFLE_CALL': ((0x5c43a4, 0x0411e7ca, 'ringnav_shuffle'),),
        # Hold Return: only on_wm_keylong_fun's final Home call (bal) changes; all stock gates and its
        # release guard precede it (docs/ipod.md#hold-return).
        'HOLD_RETURN': ((0x4f305c, 0x04111201, 'compact_now_playing'),),
        # device_standby's bal awake_screen after the resume from Standby becomes li $v0, 1: the screen
        # stays dark, so the resuming key acts as it does dark (Play plays, centre wakes).
        'STANDBY_WAKE': ((0x505ed8, 0x0411ff1d, 0x24020001),),
        # checkBluetoothStatus' jalr player_save_start once a headset's A2DP comes up (a0 0: the queue
        # restarts unpaused, whatever it was doing) (docs/internals.md#resume-on-connect).
        'BT_CONNECT_START': ((0x5016bc, 0x0320f809, 'ringnav_bt_connect_start'),),
        # check_mem_thd (platform_init's detached thread) returns at once: it never opens drop_caches,
        # writes 3 to it or wakes each second. lui/addiu $gp -> jr $ra; move $v0,$zero.
        'DROP_CACHES': ((0x5207b0, 0x3c1c0052, 0x03e00008), (0x5207b4, 0x279cf970, 0x00001025)),
        # player_parsecover_thd's jalr toolsGetExternCover (Now Playing's folder art, after its embedded
        # art failed) becomes jal coverflow_player_cover, which gives ffmpeg what stock's decoder refuses.
        'PLAYER_COVER': ((0x52178c, 0x0320f809, 'coverflow_player_cover'),),
        # platform_init's control thread start: install callbacks before it discovers boot connections,
        # and config_bt_init's reset moves before it too (1.3.8, in place of 1.2.9's BT_POWER).
        'BT_INIT': ((0x520cf8, 0x0320f809, 'headset_bt_init'),),
        'BT_PARAMS': ((0x501be4, 0x0411f5ef, 0),),
        # openBluetooth's jalr btctl_device_status_callback registers headset_bt_status instead, and
        # autoLinkBluetooth's bal checkPairDev also skips while the link list holds a connected link.
        'BT_STATUS': ((0x4fe100, 0x0320f809, 'headset_status_register'),),
        'BT_AUTOLINK': ((0x4ff92c, 0x0411fd04, 'headset_bt_autolink'),),
        # toolsLoadAllFile's existing-song check: Update Library's songs (library_scan.c) and a folder scan's.
        'SCAN_REFRESH': ((0x5e0488, 0x0411fd8d, 'ringnav_scan_refresh'),),
        'SCAN_SUBFOLDER': ((0x5e0580, 0x0320f809, 'ringnav_scan_subfolder'),),
        'SCAN_RELIST': ((0x5e05ac, 0x0411e7c8, 0),),
        'WIFI_NAME_CALLS': ((0x5c72ac, 0x0320f809, 'wifi_name_scan'),
                            (0x5c66ec, 0x0411fac3, 'wifi_name_scan'),
                            (0x5c8a60, 0x0320f809, 'wifi_name_close'),
                            (0x5c8bd4, 0x0320f809, 'wifi_name_close')),
        'KEY_EMITTED': ((0x6b7a78, 0x24020001, 0x8ea20000),),
        'DISC_ROWS': ((0x4a8edc, 0x0411fc75, 'ringnav_album_row'),
                      (0x53c7c4, 0x0411fdb0, 'ringnav_songlist_row')),
        # Folder row names are text, not printf formats ("99% Invisible" crashes stock's formatter):
        # tk_snprintf becomes tk_strncpy of record->name, 511 bytes and the terminator.
        'FOLDER_NAME': ((0x5367b0, 0x24050200, 0x240601ff), (0x5367bc, 0x8f99a7c8, 0x8f99b200),
                        (0x5367c4, 0x8e260008, 0x8e250008)),
        # player_get_id3info's jalr strcpy of the parsed path: a CUE track without sheet tags takes its file's.
        'ID3_PATH': ((0x523090, 0x0320f809, 'ringnav_id3_path'),),
        # The Now Playing timer's jalr scroll_view_scroll_to, its lyric follow: whole rows at the top.
        'LYRIC_FOLLOW': ((0x541204, 0x0320f809, 'ringnav_lyric_follow'),),
        # The page refresh's bal to the lyric row builder: the lyrics keep their place on a refresh.
        'LYRIC_ROWS': ((0x540c2c, 0x0411f95b, 'ringnav_lyric_rows'),),
        # Stock's .lrc loader's jalr fopen: a copy that ringnav_lyric reads again, as a tag's.
        'LYRIC_OPEN': ((0x5bfe0c, 0x0320f809, 'ringnav_lrc_open'),),
        # parse_albumcovertask_thd's jalr toolsGetAlbumCover calls: Ogg pictures through ffmpeg.
        'GRID_COVER': ((0x4f8edc, 0x0320f809, 'coverflow_album_cover'), (0x4f9fd8, 0x0320f809, 'coverflow_folder_cover'),
                       (0x4fa094, 0x0320f809, 'coverflow_grid_cover')),
        # 1.8.8's PNG_GUARDS: each jalr png_init_io after a libpng _setjmp -> jal its guard (coverflow.c), in the
        # embedded-PNG reader (0x5ccf8c) and toolsGrayPngConvRgbPng's read and write (0x5cf74c).
        'PNG_GUARDS': ((0x5cd0bc, 0x0320f809, 'png_read_guard'), (0x5cf85c, 0x0320f809, 'png_gray_guard'),
                       (0x5cfb0c, 0x0320f809, 'png_rgb_guard')),
        # Now Playing's info page: its one fill (bal 0x53f798) goes through ringnav_np_info, which tidies
        # the lines.
        'NP_INFO_CALL': ((0x540e28, 0x0411fa5b, 'ringnav_np_info'),),
        # switchBtPriority sends LDAC quality 0x16 (SQ, 660 kbps) for both HQ (row 0) and Standard (row
        # 1). The dispatch keeps 0x15 + row in its free 0x14($sp) slot, so HQ sends 0x15 (990 kbps); see
        # docs/internals.md.
        'LDAC_HQ': ((0x4fe45c, 0x00042080, 0x00041880),   # sll $3,$4,2
                    (0x4fe460, 0x24427b10, 0x00431021),   # addu $2,$2,$3
                    (0x4fe464, 0x00442021, 0x8c42f030),   # lw $2,-0xfd0($2)
                    (0x4fe468, 0x8c820000, 0x24840015),   # addiu $4,$4,0x15
                    (0x4fe474, 0x00000000, 0xafa40014),   # sw $4,0x14($sp), jr's delay slot
                    (0x4fe480, 0x24040016, 0x8fa40014)),  # lw $4,0x14($sp), was li $4,0x16
        # The encoder thread's ts_read call (jalr $t9) becomes jal ringnav_ts_read, which makes the
        # wheel's ticks from the samples (playback.c wheel_sample).
        'WHEEL_TS_READ': ((0x63c9fc, 0x0320f809, 'ringnav_ts_read'),),
        # The extension checks' jalr strstr (its lw $t9 two words before) in toolsLoadDirectory and the
        # recursive scan also accept M4B (manifest audio_extension_calls).
        'AUDIO_EXTENSION_CALLS': ((0x5d8c54, 0x8f99fa38, None), (0x5d8c5c, 0x0320f809, 'ringnav_audio_extension'),
                                  (0x5da9a4, 0x8f99fa38, None), (0x5da9ac, 0x0320f809, 'ringnav_audio_extension')),
        # The bal toolsTrimLeft on each name copy in the two library name comparators (0x5d0808, 0x5d1120,
        # the Chinese and other-language sorts) becomes jal ringnav_sort_key, which also drops a leading
        # article.
        'SORT_TRIMS': ((0x5d0900, 0x0411ff86, 'ringnav_sort_key'), (0x5d096c, 0x0411ff6b, 'ringnav_sort_key'),
                       (0x5d1218, 0x0411fd40, 'ringnav_sort_key'), (0x5d1284, 0x0411fd25, 'ringnav_sort_key')),
        # Library Albums' cover cache names (navigation.c art_key): the row renderer's snprintf of the
        # name, with a2 the row (addiu a2,"%s" becomes move a2,s3), the Albums page's
        # albumcoverinfo_init calls and the album page's big cover snprintf become jal to the payload;
        # so do an artist page's albums renderer (its row in s2) and albumcoverinfo_init calls on tab
        # entry, return and init.
        'ALBUM_ART': ((0x4a542c, 0x0320f809, 'ringnav_art_name'), (0x4a5430, 0x24c6fb64, 0x02603025),
                      (0x4a5d70, 0x0320f809, 'ringnav_albumcovers'), (0x4a5dd8, 0x0320f809, 'ringnav_albumcovers'),
                      (0x4a76ec, 0x0320f809, 'ringnav_albumcovers'), (0x4a927c, 0x0320f809, 'ringnav_art_header'),
                      (0x4adcbc, 0x0320f809, 'ringnav_artist_art_name'), (0x4adcc0, 0x24c6fb64, 0x02403025),
                      (0x4aece0, 0x0320f809, 'ringnav_artist_covers'), (0x4b0960, 0x0320f809, 'ringnav_artist_covers'),
                      (0x4b141c, 0x0320f809, 'ringnav_artist_covers')),
        # Library Artists rows: the row bind's bal to class_icon becomes jal ringnav_class_icon, which
        # hides the head.
        'CLASS_ICON': ((0x4b3954, 0x0411faa0, 'ringnav_class_icon'),),
        # Album grids' and Songs' scroll start no longer pauses the cover worker (sw $3,0($2) -> nop); see
        # docs/internals.md.
        'COVER_PAUSE': ((0x4acfc0, 0xac430000, 0), (0x4a3aa0, 0xac430000, 0), (0x4a9d90, 0xac430000, 0)),
        # An artist's albums scroll end divides yoffset by its 160 px rows, not 256; see docs/internals.md.
        'ARTIST_COVER_ROW': ((0x4b0c4c, 0x244400ff, 0x240400a0),   # addiu $4,$2,0xff -> li $4,160
                             (0x4b0c54, 0x28430000, 0x0044001a),   # slti $3,$2,0 -> div $zero,$2,$4
                             (0x4b0c58, 0x0043200a, 0),            # movz $4,$2,$3 -> nop
                             (0x4b0c60, 0x00042203, 0x00002012)),  # sra $4,$4,8 -> mflo $4
        # input_device_status' timer and threshold lookup: Play/Pause and Return hold at 700 ms.
        'HOLD_KEYS': ((0x6b7608, 0x8f99b228, 0x02603825),
                      (0x6b7618, 0x0320f809, 'ringnav_hold_timer'),
                      (0x6b7968, 0x0411ffa4, 'ringnav_hold_info')),
        # on_wm_idle_status' player_mainscheduling call, paced by the payload.
        'MAINSCHEDULING_CALL': ((0x4f4ac4, 0x0320f809, 'ringnav_mainscheduling'),),
        # toolsFixId3ErrorCode's jalr strcmp of the GBK round trip: GBK only when the bytes read as GBK.
        # The CUE sheet parser's seven bal toolsIconvConvert: UTF-8, GBK or Windows-1252.
        'CUE_TEXT': ((0x5d72d8, 0x0411f144, 'ringnav_cue_text'), (0x5d739c, 0x0411f113, 'ringnav_cue_text'),
                     (0x5d7454, 0x0411f0e5, 'ringnav_cue_text'), (0x5d7510, 0x0411f0b6, 'ringnav_cue_text'),
                     (0x5d77d0, 0x0411f006, 'ringnav_cue_text'), (0x5d7b8c, 0x0411ef17, 'ringnav_cue_text'),
                     (0x5d7f14, 0x0411ee35, 'ringnav_cue_text')),
        # The library scan's folder walk: its first strcmp (jalr, "." in its delay slot, pinned) skips
        # every hidden folder.
        'SCAN_DIRS': ((0x5da814, 0x0320f809, 'ringnav_scan_dir'), (0x5da818, 0x24a5e620, None)),
        # Baidu Pan's and Tidal's start-flag polls' jalr usleep: their threads park (tidal.c).
        'STREAM_POLL_CALLS': ((0x480738, 0x0320f809, 'ringnav_baidu_poll'), (0x487324, 0x0320f809, 'ringnav_tidal_poll')),
        # mclSyncPlayerStatus' jalr usleep: at least DARK_POLL_US while the Q2 is dark and quiet;
        # parse_albumcovertask_thd's and player_parsecover_thd's whenever it is dark.
        'DARK_POLLS': ((0x5bf73c, 0x0320f809, 'ringnav_dark_usleep'), (0x4f8ba0, 0x0320f809, 'ringnav_dark_cover_usleep'),
                       (0x52171c, 0x0320f809, 'ringnav_dark_cover_usleep')),
        # Download Cover & Lyrics' accept: its jalr snprintf of the cp command, its format's addiu pinned.
        'LYRIC_SAVE': ((0x539fa8, 0x0320f809, 'ringnav_lyric_save'), (0x539fa4, 0x24c6b510, None)),
        # Tidal's playlist, album and favourite-tracks threads' done store: sb $3,0($2) -> nop.
        'TIDAL_PAGE_DONE': ((0x48c49c, 0xa0430000, 0), (0x48c62c, 0xa0430000, 0), (0x489354, 0xa0430000, 0)),
        # The stream-URL thread's beqz past mcl_tidalStartPlayer -> nop: tidal_start answers without a URL too (1.8.4).
        'TIDAL_NO_URL': ((0x487ca0, 0x10400006, 0),),
        # importPlayList's jalr toolsGetDirectoryM3u8, its lw $t9 pinned: a card app's own playlists only.
        'M3U_DIR_CALL': ((0x51c218, 0x0320f809, 'addon_m3u_dir'), (0x51c214, 0x8f99bb8c, None)),
        'JAPANESE_ORDER': ((0x5cf42c, 0xa0445d5d, 0xa040011d),),
        'TAG_YEAR': ((0x5dd020, 0x8f99f634, 0x02602825), (0x5dd024, 0x0320f809, 'ringnav_tag_year')),
        'ARTIST_ALBUM_MATCH': ((0x50abe4, 0x8f99f900, 0x8f99f72c),),
        'PLAYLIST_ADD_THREAD': ((0x4b4cd0, 0x0320f809, 'ringnav_playlist_add'),),
        'ALBUM_ROW_BOUND': ((0x4a5818, 0x0050102b, 0x0202102b), (0x4a581c, 0x10400009, 0x14400009)),
        'RECORD_SORTS': tuple((a, 0x0320f809, 'ringnav_record_sort') for sites in RECORD_SORTS.values() for a in sites),
        'QUOTE_SIZES': tuple((a, 0x0320f809, 0x24020000 | capacity) for capacity, sites in QUOTE_SIZES.items() for a in sites),
        'SHUFFLE_FILL': SHUFFLE_FILL,
        # 2.0.6's: the last battery warning's save, Hide Track Info, the receiver's prompt, Reduce Motion's carousel
        # landing and a long title's two ends
        'LOW_BATTERY': ((0x4f214c, 0x04111572, 'ringnav_low_battery'),),
        'BT_TRACK': ((0x4feab8, 0x0320f809, 'btmeta_refresh'),),
        'BT_RECEIVE_OPEN': ((0x4f5104, 0x04110992, 'headset_bt_receive'),),
        # 2.0.7's: the pairing prompt's entry (a j, over its addiu $sp) and its code (a jal, the rest of the stock
        # call skipped to BT_PAIR_RESUME)
        'BT_PROMPT': ((0x4fd738, 0x27bdffe0, 'headset_pair_prompt'),),
        'BT_PAIR_CODE': ((0x4f563c, 0x8f99a870, 'headset_pair_code'),),
        'SLIDE_START': ((0x60a32c, 0x0320f809, 'ringnav_slide_start'),),
        'HSCROLL_DRAW': ((0x600024, 0x0320f809, 'ringnav_marquee_text'), (0x600148, 0x0320f809, 'ringnav_marquee_text')),
        # mclStartPlayer's mute and its 100 ms sleep, a natural change's (1.6.7: start_mute, start_sleep); the tag
        # reader's genre copy (ringnav_genre_copy, 1.6.7). build() patches each by its constant.
        'START_MUTE_CALL': ((0x5c33f8, 0x0411fefa, 'start_mute'),),
        'START_SLEEP_CALL': ((0x5c3410, 0x0320f809, 'start_sleep'),),
        'GENRE_COPY': ((0x5dcee4, 0x0320f809, 'ringnav_genre_copy'),),
        # Songs' bind's jalr getFormatString when the record has no artist (ringnav_song_unknown, 1.6.7)
        'SONG_UNKNOWN_CALL': ((0x4ab594, 0x0320f809, 'ringnav_song_unknown'),),
        # 1.8.1's V1.39 sites, each holding V1.39's behaviour back to V1.34's or fixing a stock fault (build.py
        # has why). V2.3 behaves as V1.32 at each; M1PLUS_PORTS says which the M1 needs.
        'ALBUM_LABELS': tuple((a, 0x0320f809, 'ringnav_album_label') for a in (0x4a6e28, 0x4a710c, 0x4a7354, 0x4a759c)),
        'BT_INPUT': ((0x63d2d0, 0x3c1c0040, 0x03e00008), (0x63d2d4, 0x279c2e50, 0x00001025)),
        'DIALOG_CLOSE': ((0x656824, 0x04110eea, 'ringnav_dialog_close'),),  # bal idle_add
        'FOCUS_RESTORE': ((0x4a9054, 0x1040000c, 0x1000000c), (0x4b5ab8, 0x14400061, 0)),
        'HOME_KEYUP': ((0x538728, 0x0320f809, 0),),
        'HSCROLL_GAP': ((0x4f25dc, 0x0320f809, 0),),
        'KEYLOCK_LIT': ((0x4f2db8, 0x10400010, 0x10000010),),
        'KEY_ABORTED': ((0x6b75ac, 0x10400011, 0x10000011),),
        'MORE_ARTIST_CLOSE': ((0x53d4f4, 0x26240cd8, 0x26246994), (0x53d520, 0x24840cbc, 0x2484dd1c)),
        'NAV_SHOWN': ((0x50860c, 0xa0620000, 0xa0600000),),
        'NP_CENTRE': ((0x5416cc, 0x1443000d, 0x1000000d),),
        'SCAN_CENTRE': ((0x4a2c4c, 0x14430009, 0x10000009),),  # 1.8.9
        'STOCK_DB_OPEN': ((0x5ccb34, 0x0320f809, 'stock_db_open'),),
        'WHEEL_MODE': ((0x508650, 0x0003100a, 0x24020001),),
        # 1.8.5: config_init's jalr atoi of SYSSET LANGUAGE becomes li $v0, 2 (en_US), whatever an older version saved.
        'LANGUAGE_EN': ((0x5082d0, 0x0320f809, 0x24020002),),
        # 1.9.1: checkBluetoothStatus' two bal getBtService -> jal headset_bt_service (Receive Audio), and device_standby's
        # jalr system("umount /mnt/mmc") -> jal ringnav_card_umount, the command still in $a0 from the delay slot; 2.0.8's
        # usbmode_page_init runs the same (CARD_UMOUNTS).
        'BT_SERVICE': ((0x501164, 0x0411f6a0, 'headset_bt_service'), (0x5013fc, 0x0411f5fa, 'headset_bt_service')),
        'CARD_UMOUNTS': ((0x505e5c, 0x0320f809, 'ringnav_card_umount'), (0x546b48, 0x0320f809, 'ringnav_card_umount')),
        # 1.9.2: Now Playing's 250 ms timer (0x541330): its bal to the page update (0x540a28) -> jal ringnav_np_tick.
        'NP_TICK': ((0x541360, 0x0411fdb1, 'ringnav_np_tick'),),
        # 1.9.4: screen_action(0)'s bal disable_fb -> jal lockscreen_dark (black under the next lock screen).
        'LOCK_DARK_CALL': ((0x5059f0, 0x0411f0c2, 'lockscreen_dark'),),
        # 2.0.0, at V1.39's addresses (tools/build.py's): stock's cp commands -> jal ringnav_cover_copy
        'FOLDER_MEMORY': ((0x536d44, 0x0320f809, 'mem_available_kb'),),
        'COPY_CALLS': ((0x5bfda4, 0x24c6fb5c, 'ringnav_cover_copy'), (0x5cdc24, 0x24c606ac, 'ringnav_cover_copy'),
                       (0x5cf378, 0x24c606ac, 'ringnav_cover_copy')),
        'HOST_UART': ((0x5389c0, 0x0320f809, 0),),  # home_page_init's timer_add of the AT command poll goes
        'LOCK_CLOCK_FORMAT': ((0x542ba4, 0x0320f809, 'lock_clock_format'),),
        'MORE_ARTIST_ROW': ((0x53d550, 0x0320f809, 'ringnav_more_artist'),),
        # Auto-shutdown's times past stock's four
        'SHUTDOWN_KEEP': ((0x5088d4, 0x2c430005, None),),
        'SHUTDOWN_ROWS': ((0x4d2420, 0x24020006, None),),
        'SHUTDOWN_LABEL': ((0x4d1f80, 0x00122980, 0x02402821), (0x4d1f94, 0x02852821, 0x02803021)),
        'SHUTDOWN_LABEL_CALL': ((0x4d1f90, 0x0320f809, 'ringnav_standby_label'),),
        'TIDAL_URL_COPY': ((0x487c48, 0x0320f809, 'ringnav_tidal_url'),),
    },
    # V2.3's routines are V1.32's, moved: each site is its Q2 counterpart's word in V2.3's copy.
    'm1plus': {
        # switch_wifitransport's system call on close, as on V1.39.
        'TRANSFER_CLOSE': ((0x507d0c, 0x0320f809, 'ringnav_transfer_close'), (0x507d08, 0x8f99f328, None)),
        # V2.3's mclWaitAccept's jalr accept (its lw $t9 accept@GLIBC at 0x5d1c10); the delay slot's store of the
        # address length stays, and a positive descriptor is published at MCL_FD after it, as V1.32's.
        'MQA_ACCEPT': ((0x5d1c20, 0x0320f809, 'mqa_accept'),),
        # V2.3 slide_menu_scroll_to's (0x616478) jalr widget_animator_start; its delay slot loads the animator.
        'SLIDE_START': ((0x616538, 0x0320f809, 'ringnav_slide_start'),),
        # V2.3 toolsGetMusicInfo's genre strcpy (dst info+0x200, the 0x80-byte style field before the title at
        # +0x280; its delay slot moves the joined genre into a1), its lw $t9 strcpy pinned (1.6.7).
        'GENRE_COPY': ((0x5f0bc4, 0x0320f809, 'ringnav_genre_copy'), (0x5f0bc0, 0x8f99f384, None)),
        # V2.3 importPlayList's (0x4efa5c) jalr toolsGetDirectoryM3u8, its lw $t9 pinned; the delay slot's addiu
        # of the export folder stays. addon_m3u_dir lists only a card app's request's files while its library update
        # imports (addon_library.c), else the whole folder, and gives the import the watchdog's long count (1.6.2).
        'M3U_DIR_CALL': ((0x4efafc, 0x0320f809, 'addon_m3u_dir'), (0x4efaf8, 0x8f99bb00, None)),
        # build.py's patch_m3u_import (2.1.4): each file is parsed before checkPlayListByName can lead to a deletion, so
        # one that can't be read leaves the old playlist. V2.3's importPlayList and toolsParseM3u8Format are V1.39's,
        # word for word but for the GOT offsets and calls. The first deque_at becomes addon_m3u_at(files, index), whose
        # null skips to the next file (0x4efc74); the reload after the deletion, which would empty the parsed songs,
        # goes; and the second parse's place checks the new playlist's id, reloading the list before stock's exit.
        'M3U_IMPORT': ((0x4efb48, 0x8f99f5dc, 0x02802825), (0x4efb4c, 0x02802825, 'addon_m3u_at'),
                       (0x4efb50, 0x0320f809, 0x02202025), (0x4efb54, 0x02202025, 0x10400047),  # beqz $v0, 0x4efc74
                       (0x4efb98, 0x0411fc0c, 0),
                       (0x4efbd8, 0x16a20017, 0x10000017),  # bne $s5, $v0 -> b 0x4efc38
                       (0x4efc38, 0x8f99f5dc, 0x06a10009),  # bgez $s5, 0x4efc60, the song count
                       (0x4efc3c, 0x02802825, 0x8f92b800),  # lw $s2, tools_pdeq_directory's, in its delay slot
                       (0x4efc40, 0x0320f809, 'ringnav_localclass'), (0x4efc44, 0x02202025, 0x3404f00b),
                       (0x4efc48, 0x8fbc0010, 0x0813bef8), (0x4efc4c, 0x8f99b850, 0x8fbc0010),  # j 0x4efbe0, the exit
                       (0x4efc50, 0x8f92b800, None), (0x4efc60, 0x8f99f37c, None), (0x4efc74, 0x8f99ac30, None)),
        # build.py's M3U_IO: the parser ignores these calls' failures, and its loop's feof must stop on a read error.
        'M3U_IO': ((0x5eda14, 0x0320f809, 'addon_m3u_close'), (0x5edb6c, 0x0320f809, 'addon_m3u_close'),
                   (0x5edc80, 0x0320f809, 'addon_m3u_close'), (0x5edbc8, 0x0320f809, 'addon_m3u_open'),
                   (0x5edab0, 0x0320f809, 'addon_m3u_convert'), (0x5edc20, 0x0320f809, 'addon_m3u_convert'),
                   (0x5edc50, 0x0320f809, 'addon_m3u_seek'), (0x5edb58, 0x0320f809, 'addon_m3u_end'),
                   (0x5eda10, 0x8f99f780, None), (0x5edb68, 0x8f99f780, None), (0x5edc7c, 0x8f99f780, None),
                   (0x5edbb8, 0x8f99f2b8, None), (0x5edaac, 0x8f99f328, None), (0x5edc1c, 0x8f99f328, None),
                   (0x5edc44, 0x8f99f18c, None), (0x5edb54, 0x8f99f984, None)),
        # saveExternM3uFile's (0x4ef584) snprintf(path, 0x100, "%s/%s.m3u", folder, the playlist's name), build.py's
        # M3U_NAME_CALL (2.1.1): the characters FAT refuses become _. Its lw $t9 snprintf is pinned.
        'M3U_NAME_CALL': ((0x4ef5f8, 0x0320f809, 'ringnav_m3u_name'), (0x4ef5f4, 0x8f99f64c, None)),
        # dmr_serverstart's start of the DLNA receiver (m1plus_dlna.c), build.py's "DLNA address and start" (2.0.8):
        # no start and no running flag while networkGetIPAddr finds no address (v0 0). The sw of the flag after it
        # stores the call's own 1.
        'DLNA_START': ((0x508b5c, 0x8f99bd78, 0x1040ffc7), (0x508b60, 0x0411a28b, 0),
                       (0x508b64, 0x02002025, 'ringnav_dlna_start'), (0x508b68, 0x24020001, 0x02002025),
                       (0x508b48, 0x8f99ae90, None), (0x508b70, 0xae220000, None)),
        # Its one stop of the receiver, for the DLNA switch off and a lost link alike (V1.39 has one for each): a lost
        # link's goes to a worker (ringnav_dlna_stop). The lw $t9 dmrStopService before it is pinned.
        'DLNA_STOP': ((0x508a70, 0x0411a2d4, 'ringnav_dlna_stop'), (0x508a6c, 0x8f99bd5c, None)),
        # View Queue's rows (0x47a7ac): their title's tk_snprintf "%s", ipod.json's stock_row_title_calls, its lw $t9
        # and the title's load pinned.
        'QUEUE_TITLE': ((0x47a960, 0x0320f809, 'stock_row_title'), (0x47a950, 0x8f99a860, None),
                        (0x47a958, 0x8e470010, None)),
        # V2.3's CUE parser has seven bal conversions plus a shared jalr for track titles.
        # The jalr can call toolsIconvConvert or toolsIconvConvertNew (UTF-8 <- GBK).
        'CUE_TEXT': ((0x5eafb8, 0x0411f140, 'ringnav_cue_text'),
                     (0x5eb07c, 0x0411f10f, 'ringnav_cue_text'),
                     (0x5eb134, 0x0411f0e1, 'ringnav_cue_text'),
                     (0x5eb1f0, 0x0411f0b2, 'ringnav_cue_text'),
                     (0x5eb4b0, 0x0411f002, 'ringnav_cue_text'),
                     (0x5eb86c, 0x0411ef13, 'ringnav_cue_text'),
                     (0x5ebac0, 0x0320f809, 'ringnav_cue_text'),
                     (0x5ebbf4, 0x0411ee31, 'ringnav_cue_text')),
        # toolsLoadAllFile's recursive directory walk (0x5ee1b0), first directory strcmp, ".".
        'SCAN_DIRS': ((0x5ee4f4, 0x0320f809, 'ringnav_scan_dir'), (0x5ee4f8, 0x24a581a4, None)),
        # V2.3 toolsLoadAllFile's (0x5f3fc0) call of itself for a subfolder: its address, kept at sp+0x418, and its
        # arguments (table, path) pinned, with the listing deque's address (SCAN_LISTING) at its first deque_size.
        'SCAN_SUBFOLDER': ((0x5f4260, 0x0320f809, 'ringnav_scan_subfolder'), (0x5f4064, 0x24423fc0, None),
                           (0x5f4258, 0x8fb90418, None), (0x5f425c, 0x02602825, None), (0x5f4264, 0x8fa4041c, None),
                           (0x5f402c, 0x8f9180b4, None), (0x5f4038, 0x8e24f3e8, None)),
        # ... its second listing of the folder after it (0x5ee1b0), and its usleep(1) an entry and usleep(2) a subfolder.
        'SCAN_RELIST': ((0x5f428c, 0x0411e7c8, 0), (0x5f4290, 0x02402025, None)),
        'SCAN_SLEEPS': ((0x5f41a4, 0x0320f809, 0), (0x5f41a0, 0x8f99f824, None), (0x5f41a8, 0x24040001, None),
                        (0x5f4270, 0x0320f809, 0), (0x5f426c, 0x8f99f824, None), (0x5f4274, 0x24040002, None)),
        # Each jalr strlen becomes li $v0, size; its lw $t9 and the quote call after it (lw, jalr, move $a1, $v0) pinned.
        'QUOTE_SIZES': tuple(word for capacity, sites in M1PLUS_QUOTE_SIZES.items() for a in sites
                             for word in ((a, 0x0320f809, 0x24020000 | capacity), (a - 4, 0x8f99f710, None),
                                          (a + 16, 0x8f99ba68, None), (a + 20, 0x0320f809, None), (a + 24, 0x00402825, None))),
        # mclLoadExLyric's private loader: fopen of the final (possibly converted) .lrc.
        'LYRIC_OPEN': ((0x5d3adc, 0x0320f809, 'ringnav_lrc_open'),),
        # onlinesearch's accept: snprintf(cp -rf tmp, .downpic/name), after both access checks; and no lyrics chosen,
        # snprintf(rm -rf ".downpic/name") for the same system(), its format's addiu in the delay slot (1.8.1's
        # LYRIC_DROP_CALL: the name never reaches the shell)
        'LYRIC_SAVE': ((0x5398a0, 0x0320f809, 'ringnav_lyric_save'), (0x53989c, 0x24c66440, None),
                       (0x539924, 0x0320f809, 'ringnav_lyric_drop'), (0x539928, 0x24c66464, None)),
        # parseplaycover_thd's snprintf(cp -f ".downpic/<file name>.jpg" '/tmp/externpic.jpg') for system(), its
        # format's addiu (0x74f4ac) in the delay slot: the pick copied without the shell (1.8.1's COVER_PICK_CALL)
        'COVER_PICK': ((0x4df9c0, 0x0320f809, 'ringnav_cover_copy'), (0x4df9c4, 0x24c6f4ac, None)),
        # remove_file's snprintf(rm -rf "<folder>") for system(), its format's addiu (0x74f788) in the delay slot: the
        # path single-quoted (1.8.1's FOLDER_RM_CALL, folder_delete.c)
        'FOLDER_RM': ((0x4e1bd0, 0x0320f809, 'ringnav_folder_rm'), (0x4e1bd4, 0x24c6f788, None)),
        # The iconv commands that toolsParseM3u8Format (0x400 bytes), the lyrics loader (0x5d3598, 0x600) and
        # tools_parse_cue_file (0x200) sprintf for system() (2.0.0, playlists.c): each entry single-quotes the path
        # within the bytes its name gives. Pinned: on each way to a call, the lw of sprintf, the output's name
        # (addiu $a3) and cmd's size (its memset's addiu $a2). Last, the 0x400-byte path copies ringnav_m3u_parse rests
        # on, and toolsLoadDirectory's length test (slti) ringnav_load_directory does.
        'ICONV_CMD_CALLS': ((0x5edaa0, 0x0320f809, 'ringnav_iconv_cmd_0x400'), (0x5edc10, 0x0320f809, 'ringnav_iconv_cmd_0x400'),
                            (0x5d39c4, 0x0320f809, 'ringnav_iconv_cmd_0x600'), (0x5d3d08, 0x0320f809, 'ringnav_iconv_cmd_0x600'),
                            (0x5ead64, 0x0320f809, 'ringnav_iconv_cmd_0x200'),
                            (0x5eda7c, 0x8f99f650, None), (0x5edc08, 0x8f99f650, None), (0x5d39a4, 0x8f99f650, None),
                            (0x5d3c70, 0x8f99f650, None), (0x5d3d04, 0x8f99f650, None), (0x5ead40, 0x8f99f650, None),
                            (0x5eda84, 0x2687c470, None), (0x5edc0c, 0x2627c470, None), (0x5d398c, 0x262737b8, None),
                            (0x5d3c58, 0x262737b8, None), (0x5d3cec, 0x262737b8, None), (0x5ead48, 0x2647c334, None),
                            (0x5eda5c, 0x24060400, None), (0x5edbe0, 0x24060400, None), (0x5edd34, 0x24060400, None),
                            (0x5d3980, 0x24060600, None), (0x5d3c48, 0x24060600, None), (0x5d3cdc, 0x24060600, None),
                            (0x5ead20, 0x24060200, None),
                            (0x5ed904, 0x24060400, None), (0x5ed930, 0x24060400, None), (0x5eca3c, 0x2ab50400, None)),
        # The cp commands that the lyrics loader (a UTF-8 .lrc) and the JPEG (0x5e15d8) and PNG (0x5e2e40) thumbnailers
        # (a picture already small enough) snprintf for system(), each format's addiu in the delay slot: copied in C.
        'COPY_CALLS': ((0x5d3a74, 0x0320f809, 'ringnav_cover_copy'), (0x5d3a78, 0x24c6ac08, None),
                       (0x5e18f4, 0x0320f809, 'ringnav_cover_copy'), (0x5e18f8, 0x24c6b74c, None),
                       (0x5e3048, 0x0320f809, 'ringnav_cover_copy'), (0x5e304c, 0x24c6b74c, None)),
        # CD Ripper (m1plus_cd_rip.c), V2.3's own: the rip thread's (0x531138) two ffmpeg snprintfs for popen() quote
        # every name, its two strcpys of a title into 0x80 bytes and its bal to the output folder's helper (the album,
        # in $a1) are bounded, and the pgrep (0x52e800) for that ffmpeg quotes its pattern. Pinned: the lws of snprintf
        # and strcpy, cmd's size (addiu $a1) before each command, the title's buffer (addiu $s6,$sp,0x133c).
        'CD_RIP': ((0x5315a0, 0x0320f809, 'ringnav_rip_cmd'), (0x531690, 0x0320f809, 'ringnav_rip_cmd'),
                   (0x53128c, 0x0320f809, 'ringnav_rip_text'), (0x531460, 0x0320f809, 'ringnav_rip_text'),
                   (0x5311c4, 0x0411ff40, 'ringnav_rip_dir'), (0x52e840, 0x0320f809, 'ringnav_rip_pgrep'),
                   (0x53155c, 0x8f99f64c, None), (0x53126c, 0x8f99f384, None), (0x52e818, 0x8f99f64c, None),
                   (0x531574, 0x24050800, None), (0x531664, 0x24050800, None), (0x52e814, 0x24050200, None),
                   (0x531260, 0x27b6133c, None),
                   # The names' own buffers. extractSongName's three calls (parseCdInfo, the other lookup, the list
                   # builder) split within their 0x40 bytes; parseCdInfo's two strcpys into the disc's details split
                   # DTITLE again, at their 0x80. The list builder's call makes its row's heap copies itself, and a b
                   # (its delay slot a nop) passes over stock's to 0x530218. The details' other copies, from a picked
                   # row, the release's album and DGENRE, are cut as a title is. Pinned: the list builder's title
                   # buffer and its row's two slots, and DTITLE's load.
                   (0x4e7fc0, 0x04112d01, 'ringnav_rip_split'), (0x4f4928, 0x0411faa7, 'ringnav_rip_split'),
                   (0x5303cc, 0x0320f809, 'ringnav_rip_row'), (0x5303d8, 0x8f99f710, 0x1000ff8f),
                   (0x5303dc, 0x0320f809, 0), (0x4e80b4, 0x0320f809, 'ringnav_rip_title'),
                   (0x4e80cc, 0x0320f809, 'ringnav_rip_artist'), (0x4e805c, 0x0320f809, 'ringnav_rip_text'),
                   (0x5307ec, 0x0320f809, 'ringnav_rip_text'), (0x530800, 0x0320f809, 'ringnav_rip_text'),
                   (0x530eb0, 0x0320f809, 'ringnav_rip_text'),
                   (0x53038c, 0x27be0a00, None), (0x530408, 0xafa20ac4, None), (0x530440, 0xafa20acc, None),
                   (0x4e7f64, 0x8e300004, None),
                   # The replies' other writes. parsecdentryfile indexes two arrays with a gnudb line's number: its
                   # bal to extractKeyValue drops a line no CD has, and its realloc of the EXTT array makes one of
                   # every track. Two MusicBrainz lookups and the release's cover request sprintf their path into 0x100
                   # bytes of stack. Pinned: the lw of realloc and of sprintf, and each path's buffer
                   # (addiu $s0,$sp,0x420).
                   (0x4f1d38, 0x0411ff81, 'ringnav_rip_key'), (0x4f1fb8, 0x0320f809, 'ringnav_rip_extt'),
                   (0x505e30, 0x0320f809, 'ringnav_rip_url'), (0x505f38, 0x0320f809, 'ringnav_rip_url'),
                   (0x505d34, 0x0320f809, 'ringnav_rip_url'), (0x505d30, 0x8f99f650, None), (0x505d24, 0x27b00420, None),
                   (0x4f1fb4, 0x8f99f8b4, None), (0x505e2c, 0x8f99f650, None), (0x505f34, 0x8f99f650, None),
                   (0x505e1c, 0x27b00420, None), (0x505f20, 0x27b00420, None)),
        # Cover accept: preserve its native thumbnail and also save the JPEG beside the song.
        'COVER_SAVE': ((0x539710, 0x0320f809, 'm1plus_cover_save'),),
        # mclNextSong's bal to the shuffle pick (0x5d1fa0).
        'SHUFFLE_CALL': ((0x5d8074, 0x0411e7ca, 'ringnav_shuffle'),),
        # mclLoadPlayList's fill of the shuffle pool (build.py SHUFFLE_FILL): the queue's size read once, into $s3
        'SHUFFLE_FILL': ((0x5d4828, 0x0222102b, 0x00409825), (0x5d482c, 0x14400008, 0x16330008),
                         (0x5d4864, 0x1000ffed, 0x1000fff1), (0x5d4868, 0x8fbc0010, 0x00001025)),
        # V2.3's check_cpumem is the complete detached memory thread: open drop_caches,
        # write "3" every five one-second sleeps, forever; no other work. Return NULL at entry.
        'DROP_CACHES': ((0x50bee0, 0x3c1c0050, 0x03e00008), (0x50bee4, 0x279cc670, 0x00001025)),
        # V2.3's bt_thread_run is V1.36's btinput_thread_run: main_loop_init starts it on /dev/input/event4, BlueZ's
        # AVRCP device, which headset.c's worker reads too, so each press would act twice. It returns NULL at entry,
        # which main_loop_init stores and main_loop's teardown (0x63b378) tests, as a failed open's.
        'BT_INPUT': ((0x63c78c, 0x3c1c003d, 0x03e00008), (0x63c790, 0x279cbdc4, 0x00001025)),
        # 2.0.8's GLYPH_ADDED at V2.3's twin: glyph_cache_add's jalr time_now_ms, its $t9 loaded at the first address
        # (pinned), stamps a glyph by raster.c's count, as ringnav_glyph_lookup does its hits.
        'GLYPH_ADDED': ((0x6a8330, 0x8f99c944, None), (0x6a83ec, 0x0320f809, 'ringnav_glyph_added')),
        # Pinned: the BGRA8888 lcd's constructor (0x69d490) stores lcd_mem_draw_glyph (0x69dab8) in its draw_glyph (+0x48),
        # which lcd_draw_glyph calls. Nothing else names it.
        'GLYPH_DRAW': ((0x69d5e8, 0x8f82e2c0, None), (0x69d5ec, 0x2442dab8, None), (0x69d5f0, 0xae020048, None)),
        # mclSyncPlayerStatus's outer 200 ms wait, and both cover workers' idle waits.
        # Its inner 10 ms playback/seek settling wait stays native.
        'DARK_POLLS': ((0x5d340c, 0x0320f809, 'ringnav_dark_usleep'),
                       (0x4ddd20, 0x0320f809, 'ringnav_dark_cover_usleep'),
                       (0x4df75c, 0x0320f809, 'ringnav_dark_cover_usleep')),
        # The library's and folders' lists sorted by record_sort.c, which moves a row's bytes where libcstl copies and
        # frees its strings.
        'RECORD_SORTS': tuple(word for distance, sites in M1PLUS_RECORD_SORTS.items() for a in sites
                              for word in ((a - distance, 0x8f99f728, None), (a, 0x0320f809, 'ringnav_record_sort'))),
        # toolsLoadDirectory's and the recursive scan's (0x5ee1b0) extension checks.
        'AUDIO_EXTENSION_CALLS': ((0x5ec934, 0x8f99f704, None), (0x5ec93c, 0x0320f809, 'ringnav_audio_extension'),
                                  (0x5ee684, 0x8f99f704, None), (0x5ee68c, 0x0320f809, 'ringnav_audio_extension')),
        # 1.9.8's TAG_YEAR at V2.3's twin: toolsGetMusicInfo's taglib_tag_year(tag), whose result it keeps as the year.
        # The lw $t9 becomes move $a1, $s3, the TagLib file; the tag's move $a0, $s0 stays in the slot.
        'TAG_YEAR': ((0x5f0d00, 0x8f99f318, 0x02602825), (0x5f0d04, 0x0320f809, 'ringnav_tag_year')),
        # The two name comparators, 0x5e44d8 and 0x5e4df0.
        'SORT_TRIMS': ((0x5e45d0, 0x0411ff86, 'ringnav_sort_key'), (0x5e463c, 0x0411ff6b, 'ringnav_sort_key'),
                       (0x5e4ee8, 0x0411fd40, 'ringnav_sort_key'), (0x5e4f54, 0x0411fd25, 'ringnav_sort_key')),
        # 1.9.6's JAPANESE_ORDER at V2.3's twin: set_jplanguage's (0x5e30e8) sb $a0 becomes sb $zero, so the flag
        # (0xa0f3ed) the lists' queries read never picks stock's Japanese orders. It is the flag's only writer.
        'JAPANESE_ORDER': ((0x5e30fc, 0xa044f3ed, 0xa040f3ed),),
        # album_page, which lists the library's albums and an artist's: its row renderer's snprintf of the
        # name (the row in s2), its three albumcoverinfo_init calls, and the album page's big cover's.
        'ALBUM_ART': ((0x5255e4, 0x0320f809, 'ringnav_art_name'), (0x5255e8, 0x24c65a08, 0x02403025),
                      (0x5262d0, 0x0320f809, 'ringnav_albumcovers'), (0x526310, 0x0320f809, 'ringnav_albumcovers'),
                      (0x526480, 0x0320f809, 'ringnav_albumcovers'), (0x527734, 0x0320f809, 'ringnav_art_header')),
        # The Albums list's (album_page) scroll start (0x523f40); V2.3's Songs and artist page don't pause.
        'COVER_PAUSE': ((0x524440, 0xac430000, 0),),
        # parse_albumcovertask_thd's local completion and its folder path's branch to it (0x4deecc).
        # albumcoverinfo_init's and folderoverinfo_init's (sic) jalr _deque_push_back of each row's cover
        # task, after its lw t9 (pinned), becomes jal ringnav_cover_push: stAlbumCoverInfo's copy
        # (0x5ddbac) duplicates the task's name and path, so stock's own copies leaked.
        'COVER_PUSH': ((0x4dd9dc, 0x8f99f4f0, None), (0x4dd9e8, 0x0320f809, 'ringnav_cover_push'),
                       (0x4e8894, 0x8f99f4f0, None), (0x4e889c, 0x0320f809, 'ringnav_cover_push')),
        'COVER_DONE': ((0x4dde9c, 0x8f99b890, 0x27a61688), (0x4ddea0, 0x0411fde3, 'ringnav_cover_done'),
                       (0x4deecc, 0x1000fbf4, 0x1000fbf3)),
        # checkBluetoothStatus' bal save_start_player once a headset's A2DP comes up (a0 0).
        'BT_CONNECT_START': ((0x4d6650, 0x04113180, 'ringnav_bt_connect_start'),),
        # switchBtPriority's dispatch, its jump table at 0x74e9a0 off its GOT page: HQ and Standard (rows 0
        # and 1, btquality_page's btcode_ldachq and btcode_ldacst) share the li $4,0x16.
        'LDAC_HQ': ((0x4d337c, 0x00042080, 0x00041880),   # sll $3,$4,2
                    (0x4d3380, 0x2442e9a0, 0x00431021),   # addu $2,$2,$3
                    (0x4d3384, 0x00442021, 0x8c420000 | 0x74e9a0 & 0xffff),   # lw $2,<the table's low half>($2)
                    (0x4d3388, 0x8c820000, 0x24840015),   # addiu $4,$4,0x15
                    (0x4d3394, 0x00000000, 0xafa40014),   # sw $4,0x14($sp), jr's delay slot
                    (0x4d33a0, 0x24040016, 0x8fa40014)),  # lw $4,0x14($sp), was li $4,0x16
        # The lock screen picture's access checks, config_init's (0x4e5460) and get_screensaver_image's
        # (0x4d7e1c), access from -0x7b4($gp): a built-in wallpaper isn't a file. The Q2's build()
        # patches its two with upstream's code, as LOCKSCREEN_ACCESS's words.
        'LOCKSCREEN_ACCESS': ((0x4e66a4, 0x0320f809, 'lockscreen_access'), (0x4d7ea8, 0x0320f809, 'lockscreen_access')),
        # online_lyricthd (0x50a718) runs the hooked kugou_obtainlyric (LRCLIB, then Kugou), then NetEase's
        # com163_obtainlyric if it found nothing, as V1.32's does, but then NetEase again in every case
        # (0x50a8b4), which overwrote a found lyric. A find now branches past both (bnez $v0, 0x50a8bc).
        'LYRIC_SOURCES': ((0x50a890, 0x14400006, 0x1440000a),),
        # The lyric row builder (LYRIC_ROW_BUILDER) with lines in the list: mclGetPlayType() == 0xf1 (li at
        # 0x53bf84) branched to No Lyrics, which V1.39's has not. A card app's streamed song has its own
        # (lyrics.c); a Tidal song's list is empty from the ask on (tidal.c ringnav_tidal_track).
        'LYRIC_GATE': ((0x53bf84, 0x240300f1, None), (0x53bf88, 0x1043ffd8, 0)),
        # player_timer_tick's 500 ms update, with force 0.
        'NP_TICK': ((0x53ebfc, 0x0411faad, 'ringnav_np_tick'),),
        # Now Playing's info page: show_player_face's bal to its fill (np_info, 0x53b840; $t9 is set
        # before it), as the Q2's one call.
        'NP_INFO_CALL': ((0x53dabc, 0x0411f760, 'ringnav_np_info'),),
        # platform_init's jalr btctl_create_daemon_thread: the callbacks before the control thread, and
        # config_bt_init's bal initBluetoothParam moves before it too (headset_bt_init), as V1.32's.
        'BT_INIT': ((0x50c4f4, 0x8f99f320, None), (0x50c4f8, 0x0320f809, 'headset_bt_init')),
        'BT_PARAMS': ((0x4d73dc, 0x0411f3ab, 0),),
        # openBluetooth's btctl_device_status_callback(BT_STATUS_CB, 0) registers headset_bt_status, and
        # autoLinkBluetooth's bal checkPairDev also skips while the link list holds a connected link.
        'BT_STATUS': ((0x4d301c, 0x8f99f910, None), (0x4d3020, 0x0320f809, 'headset_status_register'),
                      (0x4d3024, 0x24844a68, None)),
        'BT_AUTOLINK': ((0x4d4814, 0x0411fd04, 'headset_bt_autolink'),),
        # checkBluetoothStatus' two calls, for the player's own link and the incoming one.
        'BT_SERVICE': ((0x4d6078, 0x0411f695, 'headset_bt_service'), (0x4d6310, 0x0411f5ef, 'headset_bt_service')),
        # on_wm_timer_dialogresponse's navigator_to("bluetoothrecv_page"), with the argument in the delay slot.
        'BT_RECEIVE_OPEN': ((0x4cf54c, 0x04110ad9, 'headset_bt_receive'), (0x4cf550, 0x2484e0b4, None)),
        # Wi-Fi names (wifi_name.c): V2.3's copies of the Q2 table's four calls, the decoder's (networkGetWifiResult's
        # jalr, networkGetConnectName's bal) and networkGetSsidList's two strchr jalrs for a closing quote.
        'WIFI_NAME_CALLS': ((0x5daf7c, 0x0320f809, 'wifi_name_scan'),
                            (0x5da3bc, 0x0411fac3, 'wifi_name_scan'),
                            (0x5dc730, 0x0320f809, 'wifi_name_close'),
                            (0x5dc8a4, 0x0320f809, 'wifi_name_close')),
        # The prompt callback past its type 5 check: a j over its addiu $sp, as $ra is still its caller's.
        'BT_PROMPT': ((0x4d264c, 0x24030005, None), (0x4d2650, 0x1483001b, None), (0x4d2654, 0, None),
                      (0x4d2658, 0x27bdffe0, 'j headset_pair_prompt'), (0x4d265c, 0x8f82b478, None)),
        # on_wm_timer_dialogresponse's navigator_to_with_context(confirminfo_dialog, $s1): the call and its delay slot move
        # over the load of $t9, then b 0x4cfdc0 skips the answer's btctl_reply to stock's gp reload.
        'BT_PAIR_CODE': ((0x4cfd84, 0x02202825, None), (0x4cfd8c, 0x8f848020, None),
                         (0x4cfd90, 0x8f99a978, 'headset_pair_code'), (0x4cfd94, 0x041108b9, 0x24848840),
                         (0x4cfd98, 0x24848840, 0x10000009), (0x4cfd9c, 0x2403000a, None),
                         (0x4cfdb8, 0x0320f809, None), (0x4cfdbc, 0, None), (0x4cfdc0, 0x8fbc0018, None)),
        # 1.9.1's and 2.0.8's CARD_UMOUNTS: into_standby (V2.3's device_standby) runs system("umount /mnt/mmc") at its jalr,
        # the command loaded in the delay slot (0x4e7bfc), before toolsIntoStandby's suspend, and usbmode_page_init runs it
        # (0x547b04) with the card exported already: jal ringnav_card_umount.
        'CARD_UMOUNTS': ((0x4e7bf8, 0x0320f809, 'ringnav_card_umount'), (0x547b00, 0x0320f809, 'ringnav_card_umount')),
        # Now Playing's timer: scroll_view_scroll_to(scroll_lrc, 0, y, 10), its lyric follow, as V1.32's.
        'LYRIC_FOLLOW': ((0x53c954, 0x8f99ad00, None), (0x53c964, 0x0320f809, 'ringnav_lyric_follow')),
        # show_player_face's bal to the lyric row builder (LYRIC_ROW_BUILDER, $t9 set before it), after
        # NP_INFO_CALL's: the rebuild ends at offset 0.
        'LYRIC_ROWS': ((0x53dad0, 0x0411f8db, 'ringnav_lyric_rows'),),
        # The Folder file click's navigator_to_with_context("playing_page", ...) (0x533838's), which doesn't
        # look for an open one as the album track click does: m1plus_play_page closes it first.
        'FOLDER_PLAY': ((0x533a7c, 0x8f99a978, None), (0x533a94, 0x0320f809, 'm1plus_play_page')),
        # toolsLoadAllFile's existing-song check (bal toolsCheckItemExist), Update Local Music's songs
        # (library_scan.c) and a folder scan's: V1.32's word.
        'SCAN_REFRESH': ((0x5f4168, 0x0411fd8d, 'ringnav_scan_refresh'),),
        # The folder row's text (0x534a34, bal'd from 0x534d24; V1.32's 0x522304): tk_snprintf(buf, 512,
        # name) becomes tk_strncpy(buf, name, 511), its GOT slot -0x32b4 (checked in build).
        'FOLDER_NAME': ((0x534ab4, 0x24050200, 0x240601ff), (0x534ac0, 0x8f99a860, 0x8f99cd4c),
                        (0x534ac8, 0x8e260008, 0x8e250008)),
        # get_id3info's strcpy(playsong_id3info, record->path), its lw $t9 pinned.
        'ID3_PATH': ((0x4e07ac, 0x8f99f384, None), (0x4e07b8, 0x0320f809, 'ringnav_id3_path')),
        # parse_albumcovertask_thd's toolsGetAlbumCover calls, under parse_cover_mutex: the Albums grid's,
        # before its toolsGetExternCover, then Folder view's two (40 px): the folder row's (1.6.3: its folder's first
        # song by name first), then the track row's.
        'GRID_COVER': ((0x4ddf14, 0x0320f809, 'coverflow_album_cover'), (0x4df110, 0x0320f809, 'coverflow_folder_cover'),
                       (0x4df1cc, 0x0320f809, 'coverflow_grid_cover')),
        # 1.8.8's PNG_GUARDS at V2.3's twins: its embedded-PNG reader (0x5e0c5c) and toolsGrayPngConvRgbPng (0x5e341c)
        # are V1.36's instruction for instruction ($gp's base, strings' and GOT offsets aside), the stack frame too.
        # Each jalr png_init_io becomes jal its guard, the lw $t9 _setjmp and lw $t9 png_init_io before it pinned; then
        # pinned, as build.py checks them: each ending's first words (PNG_*_FAIL, patch/m1plus_offsets.inc), the gray
        # read's sw of the height (0x54) and rows (0x4c) that png_gray_guard reads, and its fclose ending's lw $t9.
        'PNG_GUARDS': ((0x5e0d74, 0x8f99f640, None), (0x5e0d88, 0x8f99f598, None), (0x5e0d8c, 0x0320f809, 'png_read_guard'),
                       (0x5e3514, 0x8f99f640, None), (0x5e3528, 0x8f99f598, None), (0x5e352c, 0x0320f809, 'png_gray_guard'),
                       (0x5e37c0, 0x8f99f640, None), (0x5e37d8, 0x8f99f598, None), (0x5e37dc, 0x0320f809, 'png_rgb_guard'),
                       (0x5e0e90, 0xafa00028, None), (0x5e0e94, 0x8f99f800, None),
                       (0x5e35d4, 0x8fbc0028, None), (0x5e35d8, 0x8f99f800, None),
                       (0x5e3868, 0x8fbc0028, None), (0x5e386c, 0x8fa20054, None),
                       (0x5e35a4, 0xafa20054, None), (0x5e3674, 0xafa2004c, None), (0x5e34a0, 0x8f99f780, None)),
        # parseplaycover_thd's toolsGetExternCover after a local track's embedded art failed (0x4dfa54),
        # under parse_cover_mutex: m1plus_player_cover drops it for ffmpeg (patch/m1plus_player_cover.c).
        'PLAYER_COVER': ((0x4dfa84, 0x8f99b8a4, None), (0x4dfa94, 0x0320f809, 'm1plus_player_cover')),
        # Its three others, for a cover file downloaded by AirPlay's receiver, DLNA and HiFi, each lw $t9 pinned:
        # m1plus_online_cover has toolsTidalSpecCover read the one file, or ffmpeg one demo would hold whole, as the
        # finder would take another picture for one it can't read.
        'ONLINE_COVER': ((0x4df6e8, 0x8f99b8a4, None), (0x4df6ec, 0x0320f809, 'm1plus_online_cover'),
                         (0x4df828, 0x8f99b8a4, None), (0x4df82c, 0x0320f809, 'm1plus_online_cover'),
                         (0x4dfbc4, 0x8f99b8a4, None), (0x4dfbc8, 0x0320f809, 'm1plus_online_cover')),
        # Tidal's main page with no session opens its login page from its init (tidal_tidal_main_init, 0x4ba564):
        # bal navigator_to("tidal/tidal_userlongin"), its lw $t9 pinned, becomes jal m1_tidal_login, which replaces
        # the page when it stays unbuilt under the login (no saved login). Back from the login then unwinds to the
        # page that opened Tidal.
        'TIDAL_LOGIN': ((0x4ba5b4, 0x8f99a700, None), (0x4ba5b8, 0x04115ebe, 'm1_tidal_login')),
        # get_id3info's bal setparsecover_info(REC_COVER, REC_NAME, type) for a record that is no local file's, the
        # record in $s0: its lw $t9, the REC_COVER load before it and the empty slot pinned. A card app's song takes
        # its cover's URL (tidal.c app_coverinfo); DLNA, HiFi and Tidal go on as they were.
        'COVERINFO_CALL': ((0x4e08a8, 0x0411fadd, 'app_coverinfo_call'), (0x4e0898, 0x8f99ac8c, None),
                           (0x4e08a4, 0x8e040028, None), (0x4e08ac, 0x00000000, None)),
        # The URL thread's (tidal_trackurl_thread, 0x51dd38) strcpy of the manifest's urls[0] into 1,024 bytes of its
        # stack -> jal ringnav_tidal_url (tidal.c), which copies only a URL the player has room for. The URL comes on
        # into the row's 0x400-byte path only when it isn't empty.
        'TIDAL_URL_COPY': ((0x51e4fc, 0x0320f809, 'ringnav_tidal_url'), (0x51e4f0, 0x8f99f384, None),
                           (0x51e500, 0xa3a01028, None)),
        # tidal_trackurl_thread's jalr mcl_tidalStartPlayer(url), made without a URL too -> jal tidal_worker_play
        # (m1plus_tidal.c), which keeps the song. Pinned: the frame, the request's text (sp + 0x1828) and its format
        # (0x754f28, TIDAL_HTTP_M1PLUS), the playback reply's file name (sp + 0x1a68), the call's lw $t9 and slot, and
        # the epilogue it goes on at for a song not to start (TIDAL_ALL_RET), which needs no $gp.
        'TIDAL_START': ((0x51e260, 0x0320f809, 'tidal_worker_play'), (0x51dd44, 0x27bde4e8, None), (0x51e08c, 0x27b61828, None),
                        (0x51e098, 0x24c64f28, None), (0x51e11c, 0x27a41a68, None), (0x51e25c, 0x8f99bbf0, None),
                        (0x51e264, 0x02002025, None), (0x51e324, 0x8fb01af0, None)),
        # tidal_trackurl_thread's writes that a cancelled worker, detached and still running, could make over the next
        # song's (m1plus_tidal.c tidal_worker_*): onlinewait raised at its start (dropped: tidal_song raises it), the
        # favourites check's isFav_playing, the URL copied to its queue row's path, and from its tidal_playurl(1) to its
        # end, which tidal_worker_end does whole (b 0x51e320), autochange_refresh's store still in the jal's slot.
        # Pinned: each call's lw $t9 and argument, and the stores passed over.
        'TIDAL_WORKER_CALLS': (
            (0x51dda8, 0xa1230000, 0), (0x51df00, 0x8f82c0c0, None), (0x51df04, 0x0411fecb, 'tidal_worker_heart'),
            (0x51df08, 0xafa20010, None), (0x51e248, 0x8f99f384, None), (0x51e24c, 0x02002825, None),
            (0x51e250, 0x0320f809, 'tidal_worker_path'), (0x51e254, 0x8e64000c, None), (0x51e2e4, 0x8f99bb74, None),
            (0x51e2e8, 0x0320f809, 'tidal_worker_end'), (0x51e2ec, 0xa2a20000, None), (0x51e2f0, 0x8fbc0020, 0x1000000b),
            (0x51e2f4, 0x8f82b964, 0), (0x51e304, 0x8f99b960, None), (0x51e314, 0x8f82b430, None),
            (0x51e318, 0xa2800000, None), (0x51e31c, 0xac400000, None), (0x51e320, 0x00001025, None)),
        # parseplaycover_thd's jalr tidalDownloadImage(id, 320, 320, file) for the playing Tidal song -> jal
        # tidal_cover_get (m1plus_tidal.c), which keeps the id for Home's art. Pinned: the call's lw $t9 and its slot,
        # playcover_type = 1 while the picture loads.
        'TIDAL_COVER': ((0x4dfc6c, 0x0320f809, 'tidal_cover_get'), (0x4dfc58, 0x8f99b8b0, None), (0x4dfc70, 0xaed50000, None)),
        # The play button's update in show_player_face (0x53ca54), for the online types alone: its jalr mclGetCacheBuffer
        # -> jal tidal_cache_buffer (m1plus_tidal.c). Pinned: the call's lw $t9, its slot and the blez on the answer.
        'TIDAL_BUFFER': ((0x53cbc0, 0x0320f809, 'tidal_cache_buffer'), (0x53cb34, 0x8f99c294, None),
                         (0x53cbc4, 0x00000000, None), (0x53cbc8, 0x18400031, None)),
        # on_wm_idle_status's stop of an online song with Wi-Fi gone: its jalr pthread_cancel(playurl_id) -> jal
        # tidal_fetch_end, which joins and clears the handle too, and its jalr pthread_join -> nop. Stock left the dead
        # handle. Pinned: the handle's lw, and both calls' lw $t9.
        'TIDAL_OFFLINE': ((0x4ceda8, 0x8f90b430, None), (0x4cedb8, 0x8f99f5a8, None), (0x4cedbc, 0x0320f809, 'tidal_fetch_end'),
                          (0x4cedcc, 0x8f99f770, None), (0x4cedd0, 0x0320f809, 0)),
        # on_wm_idle_status's last battery warning (under 3.45 V with no cable, 5 passes counted): its
        # navigator_to_with_context of msg_autoshutdown -> jal ringnav_low_battery (system.c), which saves first;
        # poweroff_page opens next.
        'LOW_BATTERY': ((0x4cf1d8, 0x04110ba8, 'ringnav_low_battery'), (0x4cf1d4, 0x8f99a978, None),
                        (0x4cf1dc, 0x24848894, None)),
        # Tidal's playlist and album threads' done store, tidaldetail_thread_run = 2 (sb $3,0($2) -> nop): their hooks
        # (tidal.c tidal_pages) run them once per page and set the flag after the last. V2.3's favourite-tracks thread
        # (0x51cd80) has no done store: My Collection's poll (0x4c99f8) parses once the thread has ended.
        'TIDAL_PAGE_DONE': ((0x518590, 0xa0430000, 0), (0x5194e8, 0xa0430000, 0)),
        # The Tidal login page's back button (0x4c708c) calls navigator_back_to_home: it calls navigator_back
        # (GOT -0x5530, at 0x4d2410) instead, a bal with its $t9; login success and logout keep their Home.
        'LOGIN_BACK': ((0x4c709c, 0x8f99ade0, 0x8f99aad0),
                       (0x4c70a8, 0x04112cca, 0x04110000 | ((0x4d2410 - 0x4c70ac) >> 2) & 0xffff)),
        # The login page's 500 ms timer (0x4c70c0, widget_add_timer from tidal_tidal_userlongin_init) starts its
        # device-code request, pthread_create(&t, 0, userRequestUriThd, 0) and pthread_detach(t), keeps t in
        # qecode_pid, and polls pthread_kill(qecode_pid, 0) each tick until ESRCH (3). A detached thread's handle is
        # freed with it: a failing request (curl fail, retried every 3 s) ends at once, and the poll then reads the
        # gone thread's descriptor (V0BWm's segfault, ra 0x4c71bc). V2.1's timer is the same code. The jalr
        # pthread_create becomes jal m1_login_request, which runs the request through a wrapper that marks its end,
        # and the jalr pthread_kill jal m1_login_alive, which answers from that mark and never reads the handle.
        # Pinned: the lw $t9 of each, the request's routine and argument (lw $a2, move $a3, $zero), the signal 0.
        'LOGIN_POLL': ((0x4c7148, 0x8f99f3bc, None), (0x4c7170, 0x00003825, None), (0x4c7174, 0x8f86b2a8, None),
                       (0x4c717c, 0x0320f809, 'm1_login_request'),
                       (0x4c71b0, 0x8f99f4ec, None), (0x4c71b4, 0x0320f809, 'm1_login_alive'), (0x4c71b8, 0x00002825, None)),
        # 1.6.7's natural start (crossfade.c start_mute, start_sleep) in the static start routine (0x5d6d08) that
        # mclStartPlayer and mcl_tidalStartPlayer bal, at the idle player's bal mclSetMute (a0=1 in its slot) and
        # the jalr usleep after it. The player type (0xa0f36c) picks the mute: 0xd, 0x15, 0x17 and 0x18 take 0x5d70c8
        # with 100 ms; 0xf and 0x12 take 0x5d7134 with 150 ms. The M1's is always 0xf (platform_init,
        # 0x50c338, its one store at 0x5d4370), so the other stays stock's. Skipping demo's mute leans on ao_init's
        # after the drain and dac_ioctl's wait (PLAYER_PROFILE's ao_init_slot, dac_release).
        'START_MUTE_CALL': ((0x5d7134, 0x0411fedf, 'start_mute'), (0x50c338, 0x2404000f, None)),
        'START_SLEEP_CALL': ((0x5d70e0, 0x0320f809, 'start_sleep'),),
        # 1.8.5's LANGUAGE_EN at V2.3's twin: config_init (0x4e5460) reads [SYSSET] LANGUAGE from /mnt/data/config.ini,
        # then jalr atoi, its result stored to language (0xa0a1d8) in the next jalr's slot. V2.3's switch_language
        # takes en_US at 2, as V1.36's, and the M1 hides System Setting's Language row as the Q2 does (1.8.4).
        'LANGUAGE_EN': ((0x4e699c, 0x0320f809, 0x24020002),),
        # 2.0.0's SHUTDOWN_KEEP at V2.3's twin: config_init's sltiu of [SYSSET] SAVEPOWERMODE, 5 -> SHUTDOWN_TIMES + 1.
        'SHUTDOWN_KEEP': ((0x4e64c0, 0x2c430005, 0x2c43000b),),
        # 1.8.9's xfade_boot (crossfade.c), which the Q2 runs from ringnav_bootmode: V2.3's config_init reads [PLAYSET]
        # GAPLESS (0x4e59d8: toolsReadConfig, its lw $t9 pinned, the key's addiu in the jalr's slot), then atoi and
        # mclSetGaplessMode. The jalr becomes jal m1_gapless_read, which saves Gapless on for Crossfade saved on first,
        # then reads it for stock.
        'XFADE_BOOT_CALL': ((0x4e59dc, 0x8f99aa38, None), (0x4e59e0, 0x0320f809, 'm1_gapless_read')),
        # 1.8.1's STOCK_DB_OPEN at V2.3's twin: stock's shared database connection, opened lazily by 0x5e07d0 (V1.36's
        # shape: its PRAGMA auto_vacuum runs on a new connection after it), its jalr sqlite3_open (lw $t9 = GOT[-0x84c]
        # at 0x5e0800, pinned; a1 the handle in the jalr's slot) becomes jal stock_db_open, so stock's writers wait out
        # playlist art's reader (Playlist View, 1.8.0).
        'STOCK_DB_OPEN': ((0x5e0804, 0x0320f809, 'stock_db_open'), (0x5e0800, 0x8f99f7b4, None)),
        # V2.3's playlist sort (playlist_sort_dialog, [SYSSET] PLAYLISTSORTSELECT) with upstream's two orders: by name,
        # or Time added, the stored one, which Edit Playlist's Move Up/Down edits (playlists.c ple_query). A playlist's
        # songs (loadLocalClassList's playlist class, 0x4eee10) and its resume (memeory_startplayer, 0x4e3b80) load
        # through get_sorted_playlist_music (0x4ee3ec), whose last argument to the query is the saved byte (1 by name);
        # its select adds ORDER BY id DESC, newest first. The format's addiu takes getMusicByPlayList's plain one on the
        # same page (0x750b00 -> 0x750b40), so ringnav_library_query adds its order by id asc (after the DESC SQLite
        # would refuse it). The dialog's button is on the album pages' title bar (0x528a1c), which the iPod pages hide:
        # a playlist song's hold menu opens it (queue_menu.c QA_SORT).
        'PLAYLIST_ORDER': ((0x4ee41c, 0x24c60b00, 0x24c60b40),),
        # Its M3U export too, as upstream's: saveExternM3uFile's (0x4ef584) lw $t9 and bal, getMusicByPlayList's to
        # get_sorted_playlist_music's.
        'PLAYLIST_EXPORT': ((0x4ef628, 0x8f99baf8, 0x8f99b988), (0x4ef630, 0x0411fb90, 0x0411fb6e)),
        # manage_myfav (0x4eff4c, Now Playing's heart and SyncLink's) returns -5 with the player stopped
        # (mclGetPlayStatus 1) before touching My Fav, and the heart draws that as a removal. Its bne past the return
        # becomes b. The play position, which the queue's end leaves on the last song, is still checked against the
        # queue, so an empty queue changes nothing. The Q2's has no such test.
        'STOPPED_FAVOURITE': ((0x4eff8c, 0x14430007, 0x10000007),),  # bne $v0, $v1 -> b 0x4effac
        # All Songs' letter strip (Hi-Res's too): the move handler (0x529a3c, getsidebarbyoffset's only caller) ignores
        # a touch above y 80 and takes 80 from the rest, the status bar and V2.3's 50 px title bar. The iPod pages hide
        # that bar, so the strip starts under the status bar (m1plus_ipod.library_page checks it). The strip's image
        # keeps its place in the table view, so both words take the status bar's height alone. getsidebarbyoffset takes
        # the first song whose stored initial is the letter's: its deque_at call and the lb of that initial become
        # ringnav_strip_initial (name_sort.c), which skips the article as the list's order does.
        'LETTER_STRIP': ((0x529a74, 0x28420050, 0x28420000 | STATUS_H),             # slti $v0, $v0, 80 -> STATUS_H
                         (0x529ab4, 0x2484ffb0, 0x24840000 | -STATUS_H & 0xffff),   # addiu $a0, -80 -> -STATUS_H
                         (0x4d9f78, 0x0320f809, 'ringnav_strip_initial'),           # jalr deque_at -> jal
                         (0x4d9f80, 0x80430054, 0x00401825)),                       # lb $v1, 0x54($v0) -> move $v1, $v0
        # Now Playing's Delete Song: delete_playqueue_file (0x4e4d08) takes a local queue's track out of the library (bal
        # deleteMusicFromMusicDb), a playlist's and Favourites' included. The bal goes to m1_delete_playing (playback.c),
        # and the unused lw $t9 before it to move $a1, $s3: the function's "Also delete source file" argument, as it came.
        'PLAYLIST_DELETE': ((0x4e4d9c, 0x8f99b940, 0x02602825), (0x4e4da0, 0x041125da, 'm1_delete_playing')),
        # 1.8.1's DIALOG_CLOSE at V2.3's twin: dialog_modal (0x653430) ends with bal idle_add(close, dialog), the close
        # (0x652f04) in its slot's addiu (pinned); it becomes jal ringnav_dialog_close (system.c), which closes only a
        # dialog still open. V2.3's idle_info_t holds the dialog at 0x24 (IDLE_CTX).
        'DIALOG_CLOSE': ((0x653550, 0x04111353, 'ringnav_dialog_close'), (0x653554, 0x24842f04, None)),
        # 1.7.0's HSCROLL_LULL and HSCROLL_ONCE at V2.3's twins (test/m1plus/build.py): hscroll_label's timer (0x60da50),
        # at a looping label's end of pass, adds its lull (lw $t9 widget_add_timer pinned) with that jalr, which becomes
        # jal ringnav_hscroll_lull; its bnez on loop (lbu 0x7a) becomes b, so a label that doesn't loop holds its end too.
        'HSCROLL_LULL': ((0x60dc18, 0x8f99a840, None), (0x60dc1c, 0x0320f809, 'ringnav_hscroll_lull')),
        'HSCROLL_ONCE': ((0x60db5c, 0x14400025, 0x10000025),),
        # 2.0.6's HSCROLL_DRAW at V2.3's twin: hscroll_label's paint (0x60debc) has one draw, a jalr
        # widget_draw_text_in_rect (lw $t9 pinned) that its ellipsis and plain paths share; it becomes jal
        # ringnav_marquee_text (marquee.c).
        'HSCROLL_DRAW': ((0x60e230, 0x8f99d100, None), (0x60e244, 0x0320f809, 'ringnav_marquee_text')),
        # 1.9.4's LOCK_DARK_CALL at V2.3's twin: screen_action (0x4e7630) with 0 ends in bal disable_fb (0x4e7514), as
        # V1.39's (0x5059f0); it becomes jal lockscreen_dark, which clears the framebuffer first while the lock screen
        # is on (screensaver_mode) and no lock window is up (lockscreen_pageflag).
        'LOCK_DARK_CALL': ((0x4e7698, 0x0411ff9e, 'lockscreen_dark'),),
        # V2.3's message box (dialog_msginfo_dialog_init, 0x478c20) puts a plain message's text (its kinds but 2's two
        # lines and 4's A/B) in one hscroll_label: its jalr hscroll_label_create(dialog, 0, 80, 260, 20), lw $t9 shared
        # with kind 2 above, becomes jal ringnav_toast_label (dialogs.c), a wrapping label.
        'TOAST_WRAP': ((0x478f8c, 0x0320f809, 'ringnav_toast_label'),),
        # 1.2.9's extra time zones (build.py patch_timezones) at V2.3's twins. Time zone's page builder (0x4a2e84) makes
        # Automatic and the caption, then timezone_listitem_layout(item, i) for zone i - 2, up to its li 29; the click
        # (0x4a3018) takes a row name below 30 as zone name - 2; config_init keeps a saved zone below 27, else 22. Each
        # count takes all of TIMEZONES. The layout reads its label from its stack's copy of the 27-entry table
        # (0x980ea0): its jalr strcpy(buf, table[i - 2]), lw $t9 pinned, becomes jal m1_timezone_label(buf, i - 2).
        'TIMEZONES': ((0x4a2ecc, 0x2402001d, 0x24020000 | (len(TIMEZONES) + 2)),  # li $v0, 29
                      (0x4a3064, 0x2c43001e, 0x2c430000 | (len(TIMEZONES) + 3)),  # sltiu $v1, $v0, 30
                      (0x4e6a68, 0x2c43001b, 0x2c430000 | len(TIMEZONES)),        # sltiu $v1, $v0, 27
                      (0x4a2ca4, 0x8f99f384, None), (0x4a2ca8, 0x0320f809, 'm1_timezone_label'),
                      (0x4a2cac, 0x8c450080, 0x02802825)),                        # lw $a1, 0x80($v0) -> move $a1, $s4
        # 1.4.5's HOLD_KEYS at V2.3's twin: input_device_status has one key-long timer for all held keys (0x6a8aa0),
        # added on a key-down with 1000 ms (li $a2 in timer_add's slot, 0x6a8978) and kept while one is held; it
        # fires a press's long press once it is held 1000 ms (sltiu 0x3e8, 0x6a8b64). The timer looks every 50 ms,
        # and the press's time test (lw its time; subu, sltu, bne, sltiu) becomes jal ringnav_hold_wait(press, now's
        # low and high words: $s2, $v1), whose answer the bnez that skips the press reads (m1plus_nav_back.c).
        'HOLD_KEYS': ((0x6a8978, 0x240603e8, 0x24060032),   # li $a2, 1000 -> li $a2, 50
                      (0x6a8b4c, 0x8e820008, 0x02802025),   # lw $v0, 8($s4) -> move $a0, $s4
                      (0x6a8b50, 0x8e84000c, 0x02402825),   # lw $a0, 0xc($s4) -> move $a1, $s2
                      (0x6a8b54, 0x02421023, 'ringnav_hold_wait'),
                      (0x6a8b58, 0x00642023, 0x00603025),   # subu $a0, $v1, $a0 -> move $a2, $v1, the jal's slot
                      (0x6a8b5c, 0x0242282b, 0x10000002),   # sltu -> b 0x6a8b68, the bnez
                      (0x6a8b60, 0x14850003, 0)),           # bne -> nop, the b's slot
        # Like V1.36's KEY_EMITTED, V2.3's timer marks the record after dispatch. A modal
        # release can have cleared it and a fresh key-down does not clear the emitted word.
        # Store the record's key as its mark: 0 leaves an empty record ready for reuse.
        'KEY_EMITTED': ((0x6a8c24, 0x24020001, 0x8e820000),),  # li v0,1 -> lw v0,0(s4)
    },
}
CALL_SITE_PURPOSES = {
    'TRANSFER_CLOSE': 'Closing Wi-Fi transfer ends its uploads',
    'LANGUAGE_EN': 'every unit boots in English',
    'JAPANESE_ORDER': "a Japanese pick keeps the lists' usual order",
    'XFADE_BOOT_CALL': 'Crossfade saved on boots with Gapless on',
    'START_MUTE_CALL': 'natural start: no mute before the end',
    'START_SLEEP_CALL': 'natural start: no sleep before the end',
    'BOOT_MODE_CALL': 'config_init preserves the saved queue when applying the boot play mode',
    'ARTIST_ALBUMS': 'artist detail opens on Albums',
    'SHUFFLE_CALL': 'shuffle honours Play next',
    'SHUFFLE_FILL': 'read the queue size once when filling the shuffle pool',
    'SLIDE_START': 'Reduce Motion lands a stock carousel glide at once',
    'HOLD_RETURN': 'long Return destination after stock input gates',
    'STANDBY_WAKE': 'Standby resume stays dark',
    'BT_CONNECT_START': 'Bluetooth: Resume on connect',
    'DROP_CACHES': 'keep the page cache',
    'BT_INPUT': "a headset's keys are read once",
    'PLAYER_COVER': 'Now Playing art through ffmpeg',
    'ONLINE_COVER': 'AirPlay, DLNA and HiFi covers from their own file, through ffmpeg when very large',
    'BT_INIT': 'Bluetooth callbacks before control thread',
    'BT_PARAMS': 'Bluetooth state initialized before control thread',
    'BT_STATUS': 'Bluetooth: incoming link during a connect',
    'BT_AUTOLINK': 'Bluetooth: auto-link keeps an incoming link',
    'BT_RECEIVE_OPEN': 'Bluetooth: ask before interrupting local music',
    'BT_PROMPT': 'Bluetooth: publish the complete code',
    'BT_PAIR_CODE': 'Bluetooth: pair code and reply',
    'WIFI_NAME_CALLS': 'Wi-Fi names: escapes and quotes',
    'SCAN_REFRESH': 'folder scan refreshes existing tags',
    'FOLDER_NAME': 'folder names are literal text',
    'ID3_PATH': "a CUE track's file tags",
    'LYRIC_FOLLOW': 'lyric rows whole at the top',
    'LYRIC_ROWS': 'lyrics keep their place on a refresh',
    'GRID_COVER': 'Ogg art in Albums and Folder view',
    'PNG_GUARDS': 'Album art: a PNG libpng refuses ends its read',
    'NP_INFO_CALL': "Now Playing's info lines",
    'LDAC_HQ': 'LDAC HQ sends 990 kbps',
    'WHEEL_TS_READ': 'wheel ticks',
    'AUDIO_EXTENSION_CALLS': 'recognize M4B alongside existing audio extensions',
    'RECORD_SORTS': "a list's rows sorted by moving their bytes",
    'SORT_TRIMS': 'sort without a leading article',
    'TAG_YEAR': "a song's full release date",
    'ALBUM_ART': 'same-named albums apart in art',
    'CLASS_ICON': 'Artists rows without the head picture',
    'COVER_PAUSE': 'album grids never pause the cover worker',
    'COVER_PUSH': "a cover task's name and path freed once copied",
    'ARTIST_COVER_ROW': "an artist's albums request the covers in view",
    'COVER_DONE': 'discard stale cover completion',
    'LOCKSCREEN_ACCESS': 'a built-in wallpaper survives a reboot',
    'LYRIC_SOURCES': "a found lyric isn't overwritten by NetEase's",
    'LYRIC_GATE': "a streamed song's lyrics show",
    'FOLDER_PLAY': 'a Folder play replaces the open Now Playing',
    'HOLD_KEYS': 'Play/Pause and Return hold time',
    'KEY_EMITTED': 'A hold released inside its own dispatch leaves no mark',
    'MAINSCHEDULING_CALL': 'pace player scheduling',
    'GENRE_COPY': 'long genre tags stay inside the style field',
    'CUE_TEXT': 'CUE text read as UTF-8, GBK or Windows-1252',
    'SCAN_DIRS': 'the library scan skips hidden folders',
    'SCAN_SUBFOLDER': 'a subfolder is listed into its own deque',
    'SCAN_RELIST': 'a folder is listed once by the scan',
    'SCAN_SLEEPS': "no wait between the library scan's entries",
    'QUOTE_SIZES': 'a library query quotes within its buffer',
    'STREAM_POLL_CALLS': 'stream threads park while idle',
    'GLYPH_ADDED': 'a cached glyph is stamped by a count',
    'GLYPH_DRAW': 'the screen draws its glyphs by lcd_mem_draw_glyph',
    'DARK_POLLS': 'stock polls idle while dark',
    'LYRIC_OPEN': 'lyric files read as tags are',
    'LYRIC_SAVE': 'lyrics saved beside the song',
    'COVER_PICK': "a picked cover's file name never reaches the shell",
    'FOLDER_RM': "a folder's delete quotes its path",
    'ICONV_CMD_CALLS': "a file's iconv command single-quotes its path",
    'COPY_CALLS': "a file's copy is made in C",
    'CD_RIP': "CD Ripper's disc names never reach the shell, nor overflow its buffers",
    'COVER_SAVE': 'covers saved beside the song',
    'TIDAL_PAGE_DONE': 'Tidal lists load every page',
    'TIDAL_URL_COPY': 'a Tidal URL too long for the player is none',
    'TIDAL_START': 'played Tidal songs are kept on the card',
    'TIDAL_WORKER_CALLS': "a cancelled Tidal worker changes nothing of the next song's",
    'TIDAL_COVER': "Home shows the playing Tidal song's cover",
    'TIDAL_BUFFER': 'a Tidal song played from the card has a play button, not the loading picture',
    'TIDAL_OFFLINE': 'the Tidal worker ended offline leaves no handle',
    'LOW_BATTERY': 'save before the final battery warning',
    'COVERINFO_CALL': "a card app's streamed song takes its cover's URL",
    'TIDAL_NO_URL': 'the Tidal URL thread answers without a URL too',
    'M3U_DIR_CALL': 'card apps import only their own playlists',
    'M3U_NAME_CALL': "an exported playlist's file name is one FAT takes",
    'DLNA_START': 'the DLNA receiver starts with an address and no stale stop',
    'DLNA_STOP': "a lost link's DLNA stop waits for the receiver on a worker",
    'QUEUE_TITLE': 'an untitled song in View Queue is named by its file',
    'TIDAL_LOGIN': "Tidal's login replaces its unbuilt main page",
    'LOGIN_BACK': 'Back from the Tidal login goes back, not Home',
    'LOGIN_POLL': "the Tidal login's poll never reads an ended request thread",
    'SHUTDOWN_KEEP': "a saved Auto-shutdown time past V2.3's four stays",
    'M3U_IMPORT': 'a playlist file is parsed before the playlist it replaces is deleted',
    'M3U_IO': "a playlist file's read errors stop its import",
    'STOPPED_FAVOURITE': "a stopped player's heart still adds and removes",
    'LETTER_STRIP': "a drag on All Songs' letter strip lands on the letter touched",
    'PLAYLIST_ORDER': "a playlist's Time added is its stored order",
    'PLAYLIST_EXPORT': "a playlist's export follows its Sort",
    'PLAYLIST_DELETE': "Delete Song on a playlist's or Favourites' queue takes it out of that list",
    'MQA_ACCEPT': 'saved MQA mode on every player connection, including boot',
    'STOCK_DB_OPEN': "stock's database waits out a reader",
    'DIALOG_CLOSE': "a modal dialog's close skips one already gone",
    'HSCROLL_LULL': 'a scrolling label holds at its start',
    'HSCROLL_ONCE': 'a single pass holds its end',
    'HSCROLL_DRAW': 'both ends of a long title',
    'TIMEZONES': 'the extra time zones',
    'TOAST_WRAP': 'a long message wraps in its box',
    'BT_SERVICE': 'Bluetooth: Receive Audio off sends',
    'CARD_UMOUNTS': "Standby's and USB storage's unmount waits for the card",
    'NP_TICK': "Now Playing's update rests while dark",
    'LOCK_DARK_CALL': 'black under the next lock screen',
}
def call_sites(m1plus): return CALL_SITES['m1plus' if m1plus else 'q2']
def dlna_cover_address(demo, library):
    """Patch demo in place for a DLNA cover's address of 1023 characters, and return the library that writes one. Both
    or neither: the library's longer address in stock's frames would run over the album and the artist."""
    from ipod import patch_word
    check(sha(library) == DMR_SHA, 'Unexpected DLNA library')
    library = bytearray(library)
    patch_word(library, *DLNA_COVER_DMR, "DLNA cover address: the library's limit")
    for word in DLNA_COVER_DEMO:
        patch_word(demo, *word, "DLNA cover address: its callers' room")
    return bytes(library)
def call_site_words(m1plus, ps):
    """Each of the model's call-site words as (name, address, original, replacement), the
    replacement resolved against the payload's symbols ps (a pin's is its original): a jal to the
    routine it names, or a j for 'j name'."""
    def call(new): return j(ps[new[2:]]) if new.startswith('j ') else jal(ps[new])
    return [(name, address, old, old if new is None else call(new) if isinstance(new, str) else new)
            for name, words in call_sites(m1plus).items() for address, old, new in words]
# The port report (test/m1plus/ports.py): each Q2 hook and call site the M1 doesn't have by the same
# name, or for a hook the same payload symbol, as (status, why). ported: by another route; native: V2.3
# does it itself; q2only: by design (docs/m1plus-roadmap.md, "Already Q2-only by design"); unported:
# a roadmap U4 row. Each IPOD_HOOKS entry the M1 doesn't hook has its own unported row, naming the
# docs/m1plus-ipod-ui.md item that ports it. A sync adds a row for each
# new upstream hook or site it doesn't port, and the report fails until it has one.
M1PLUS_PORTS = {
    'localmusic_localclass_row_bind': ('unported', "2.1.6: the genre albums' row guard waits for Split Genres"),
    'localmusic_localclass_page_on_foreground': ('unported', "2.1.6: restoring the Genres list waits for Split Genres"),
    'BT_TRACK': ('unported', "2.0.6's Hide Track Info (btmeta.c, unported): V2.3 keeps stock Bluetooth metadata"),
    'playing_page_resume_timer': ('ported', "V2.3's playing_page has no foreground handler: ringnav_playing binds its "
                                            'own (now_playing.c np_front_m1), which shows a paused seek\'s target again '
                                            '(2.0.6) and refreshes a page that another Now Playing covered'),
    'widget_vtable_on_detach_parent': ('native', "2.0.6: not needed. V2.3's scrolling labels listen on their direct parent "
                                                 'alone (0x60d200) and leave it as they are detached (0x60d1b0), so '
                                                 "nothing of a Search row's stays on the list"),
    'GENRE_ALBUMS': ('unported', "2.0.4: a genre's albums before its songs; V2.3's genre page navigation is not "
                                 'mapped'),
    'get_mountdev': ('unported', "2.0.2: USB Storage exports the card's largest partition (system.c "
                                 "ringnav_mountdev); V2.3's get_mountdev (0x4d7cf0) names the first readable one"),
    'FOLDER_MEMORY': ('unported', '2.0.3: with Folder Album Cover on, the folder scroll keeps the image cache while '
                                  "memory is available (chapters.c mem_available_kb), not only free; V2.3's site is "
                                  'not mapped'),
    'DISC_ROWS': ('unported', "1.9.9: V2.3 keeps its stock album and song rows"),
    'ARTIST_ALBUM_MATCH': ('native', "V2.3's getAlbumByAlbumArtist matches ASCII case variants with LIKE and no second comparison"),
    'PLAYLIST_ADD_THREAD': ('native', "V2.3's playlist picker calls batch_add_file synchronously at 0x53f0d4"),
    'ALBUM_ROW_BOUND': ('native', "V2.3's Albums builder checks i < size at 0x526174 before creating a row"),
    'search_load_results': ('unported', "1.9.6: Search's kept results; V2.3 search paths not pinned"),
    'search_dialog_on_foreground': ('unported', "1.9.6: Search's kept results; V2.3 search paths not pinned"),
    'search_run_query': ('unported', "1.9.6: Search's kept results; V2.3 search paths not pinned"),
    'dialog_search_dialog_init': ('unported', '1.7.0: Classic Search; Classic is unported'),
    'systemset_sleepshutdown_page_init': ('unported', '1.7.0: Classic sleep timer; Classic is unported'),
    'systemset_manualtime_page_init': ('unported', '1.7.0: Classic date and time; Classic is unported'),
    'AB_X_CALLS': ('unported', '1.7.0: Classic A-B fitted bar; Classic is unported'),
    'TABLE_LOAD_CALL': ('unported', '1.7.0: Classic pooled-row faces; Classic is unported'),

    # Hooks
    'on_wm_keydown_before_fun': ('q2only', "Key Tone's click on the wheel's press; V2.3 has no buzzer command (progress 15)"),
    'buzzeer_switch': ('q2only', 'Key Tone; V2.3 has no buzzer command (progress 15)'),
    'localmusic_page_init': ('ported', "the Library's rows are the Q2 Pod page's Library page (progress 17)"),
    'load_localartist_list': ('ported', "V2.3 has no such function: an artist's albums are loadLocalClassList(0xff01), "
                              'hooked as ringnav_localclass (progress 12)'),
    'screensaver_rows': ('ported', "V2.3 has no rows hook: the Lock screen page's rows are lockscreen_page's (progress 28)"),
    'stream_page_init': ('ported', 'V2.3 has no native Streaming page: streaming_open provides native Tidal, '
                         'optional backends and apps, AirPlay and Configuration'),
    'keylock_rows': ('native', "V2.3's Buttons lock has a switch and Volume, Keys and All modes (roadmap 4)"),
    'quick_lock': ('native', "V2.3's Buttons lock (roadmap 4)"),
    'read_artistype_value': ('native', "V2.3's Artists page has its own Artist/Album Artist switch (roadmap 4)"),
    'saver_cover': ('native', "V2.3's image_base_set_image always invalidates (progress 29)"),
    'toolsQueryContentDbTable': ('native', "an artist's albums tab's album-artist rewrite (1.2.9); V2.3's "
                                 'getAlbumByAlbumArtist queries through toolsQueryDbTable (0x4eb7ec), which '
                                 'ringnav_library_query rewrites'),
    'localmusic_playlistsmore_page_init': ('ported', "V2.3 has no playlistsmore_page: a playlist row's hold opens "
                                           "the hold menu's playlist rows, whose More… is its editor "
                                           '(m1plus_nav_playlist_hold.inc, ipod-ui 4.4)'),
    # The iPod UI's hooks (docs/m1plus-ipod-ui.md Phase 4): the shared C compiles with IPOD=1, but each of these is
    # unhooked until its item ports it
    'list_get_img_pic': ('native', "song rows' format badge, which the iPod hides: V2.3 has no list_get_img_pic, and "
                         "its song rows draw no badge but img_mqa (music_create_tablerow) (ipod-ui 4.4)"),
    # Call sites
    'SONG_UNKNOWN_CALL': ('q2only', "a song row's empty artist line under a set without text-row artwork: Classic's only (1.6.7)"),
    'ARTIST_ALBUMS': ('native', "V2.3's artist page lists the artist's albums (roadmap 4)"),
    'BOOT_MODE_CALL': ('native', 'V2.3 saves ARTISTTYPE and reads it in config_init (roadmap 4)'),
    'CLASS_ICON': ('native', 'V2.3 draws its own artist icon (roadmap 4)'),
    'ARTIST_COVER_ROW': ('native', "V2.3 has no artist page of 160 px rows: an artist's albums are an album list, "
                         'whose covers COVER_PAUSE and ALBUM_ART cover (progress 12, 30)'),
    'HOLD_RETURN': ('ported', "long Return's Now Playing (compact_now_playing): on the M1, Previous's hold where it "
                    "is Back (ringnav_keylong's hold_previous, AWTK's 1000 ms key-long) and the chevron's (chevron_hold) "
                    '(ipod-ui 4.4)'),
    'STANDBY_WAKE': ('q2only', "Standby resume staying dark goes with the Q2's Centre-key Wake; V2.3 has Double wake"),
    'WHEEL_TS_READ': ('q2only', 'the touch wheel'),
    'MAINSCHEDULING_CALL': ('native', "demo's paced player scheduling (1.5.5), left V2.3's by decision (Nov 14): V2.3 inlines "
                            "player_mainscheduling in on_wm_idle_status, its round trip mclAutoChange's call at 0x4ceb3c; "
                            "the player's command-driven waits are ported (PLAYER_PROFILE's pause_wait, cmd_done, idle_wait)"),
    'STREAM_POLL_CALLS': ('native', "V2.3 creates a Tidal URL worker per request (get_tidal_trackurl, 0x513ed8); "
                          "no boot worker or idle start-flag poll, and no Baidu Pan"),
    'TIDAL_NO_URL': ('native', "V2.3's URL worker (0x51dd38) makes the call without a URL too (TIDAL_START)"),
    'folder_click': ('unported', "Folder view's row click, a folder entered pushing its list in (1.9.0 dropped its "
                     "videos); V2.3's folder row click is not yet found"),
    # 1.7.3
    'stream_row': ('native', "1.7.3: Smart Wi-Fi's held Tidal row; the M1's Streaming is the payload's page, whose own row "
                             'holds the press (m1plus_nav_library.c m1_tidal_row)'),
    # 1.8.8's 853726a6: Scan Folders' Cancel drops every kept tick (scan_folders.c ringnav_cancelchoice)
    'on_cancelchoice_onclick': ('q2only', "1.8.8: Scan Folders' Cancel; V2.3's page has none (its navbar holds Return, "
                                          'Now Playing and Select All): the kept ticks go when the page is left'),
    # 1.8.1's V1.36 sites. Most hold V1.36's own behaviour back to V1.34's: V2.3 behaves as V1.32 there.
    'ALBUM_LABELS': ('q2only', "V1.36's Albums rows set their labels' focus through set_hscroll_label_attribute; "
                               'V2.3 has no such function'),
    'FOCUS_RESTORE': ('q2only', "V1.36's Menu Mode focus restore on a reloaded page; V2.3 has none"),
    'HOME_KEYUP': ('q2only', "V1.36's home_page_init binds a key-up of its own; V2.3's binds none"),
    'HSCROLL_GAP': ('q2only', "V1.36's set_hscroll_label_attribute loop gap; V2.3 has no such function"),
    'KEYLOCK_LIT': ('q2only', "V1.36 applies Buttons lock on the lit lock window; V2.3's lock is V1.32's"),
    'KEY_ABORTED': ('q2only', "V1.36's input_device_status times an ended press again; V2.3's keeps V1.32's record"),
    'MORE_ARTIST_CLOSE': ('q2only', "Now Playing More's Artist info pages; V2.3 has no artistinfo_page"),
    'NAV_SHOWN': ('q2only', "V1.36's Show Navigation Bar (SYSSET NAVHIDE); V2.3 has none"),
    'NP_CENTRE': ('q2only', "V1.36's Now Playing key-up takes Centre; V2.3's is V1.32's"),
    # 1.8.9
    'SCAN_CENTRE': ('q2only', "V1.34's Update Library key-up (updatemusic_dialog_on_keyup) stops the scan on Centre; "
                              "V2.3's Update Local Music (dialog_scanmusic_dialog_init, 0x47c1b8) binds no key-up and "
                              'tests no key'),
    'rotate_bgra8888_image': ('q2only', "the flush's word-a-pixel turn is the Q2's 270 alone (the UI landscape, the "
                                        "panel portrait); V2.3's panel and UI are both portrait, and its flush turns "
                                        '0 or 180 only (tk_set_lcd_orientation from main, awtk_configinit and the '
                                        'screen-rotate page), so ringnav_rotate would always fall through to stock'),
    'WHEEL_MODE': ('q2only', "V1.36's Wheel Function (SYSSET WHEELMODE); V2.3 has none"),
    # 2.0.0
    'systemset_datetime_page_init': ('native', "2.0.0's 295a38e1 Date & Time 24-Hour row: V2.3's page keeps its own "
                                               '(datetime_24h, TIME24H)'),
    'LOCK_CLOCK_FORMAT': ('native', "2.0.0's 295a38e1: V2.3's lock clock keeps its 12-hour pair (m1plus.py "
                                    'LOCK_CLOCK_12H) and follows its own 24-hour row'),
    'SHUTDOWN_ROWS': ('native', "2.0.0's cba09d3d: V2.3's Power rows come from its page's asset; the added times are "
                                "ringnav_powermanager's (m1plus_nav_power.c)"),
    'SHUTDOWN_LABEL': ('native', "2.0.0's cba09d3d: V2.3's Power rows have their own labels, SHUTDOWN_ROWS"),
    'SHUTDOWN_LABEL_CALL': ('native', "2.0.0's cba09d3d: V2.3's Power rows have their own labels, SHUTDOWN_ROWS"),
    'MORE_ARTIST_ROW': ('native', "2.0.0's 9b71dbfc: V2.3's loadAlbumList reads a Library record's album artist "
                                  'itself; Artist info shows only for DLNA and AirPlay (m1plus_playermore.c)'),
    'HOST_UART': ('native', "2.0.0's 384c0650: V2.3 has no AT command poll on a USB serial adapter (no ttyUSB0)"),
}
# 1.8.1's other build() steps, each ruled out for the M1 (the rows docs/m1plus-unported.md takes):
#   check_layout: build() here checks the same three (payload below SCRATCH, scratch start, M1PLUS_SCRATCH_MAX:
#     SCRATCH_MAX plus the M1's 32 KB);
#   STOCK_PAGES: stock V1.36's coverflow, spectrum and vu pages, dropped from its image; V2.3 has none;
#   WHEELMODE (DEFAULT_CONFIG_EDITS): V1.36's Wheel Function key; V2.3 has none;
#   pane_icon: Classic's Streaming pane icons; Classic is unported.
# 1.8.4's, each ruled out likewise:
#   the TIDAL_ALL_RET checks: V1.36's stream-URL thread's frame; V2.3's is TIDAL_START's;
#   CONTEXT_DATA's tidalsongid and tidalmutex: zero stubs on the M1 (V2.3 has tidalStreamingLevelNext); only
#     tidal_poll reads them, on its stream-thread path, which the M1 never takes (tidal_ask);
#   SCRATCH 0xbd0000: link.ld and SCRATCH are shared, so the M1's moves with it; V2.1's demo maps nothing past its
#     data's end (0xa10fc8; V2.3's 0xa15738) and the payload's segment is its last, so the room above stays the M1's own.
# 1.8.8's (PNG_GUARDS, BT_GRACE and toolsWriteConfig are ported; BOOT_HOOK's print-fatal-signals comes with BOOT_HOOK):
#   FACE_RANGES: Vietnamese's letters kept in the bundled faces; the M1 has no bold face (BOLD_RANGES);
#   default_config's final newline: V2.3's config.ini already ends with one;
#   art.py's DARK_STATE (Classic's dark bar's play state, dropped): Classic is unported.
# 1.8.9's (rotate_bgra8888_image and SCAN_CENTRE are q2only above; BOOT_HOOK's Bluetooth cleanup after Rockbox comes
# with BOOT_HOOK):
#   LABELS' Require Output (Beta): V2.3 has no Headphones Required row (check_forbid_play_no_headset);
#   drawn's check that themes sharing art draw it alike, and art.py's flat_ images: the M1 takes no theme art, and
#     the flat look is held back from its Modern (m1_themes);
#   assets/themes/classic-modern: Classic's sets, left out with Classic (m1_themes).
# 1.9.1's (CARD_UMOUNTS and card apps
# without root, CARD_MOUNT_M1PLUS below, are ported; BT_SERVICE, BT_SINK_DEFAULT in patch_bluealsa and
# BT_KEEPALIVE's BTRECEIVE test follow the Receive Audio row):
#   SCRATCH 0xbf0000 and SCRATCH_MAX 256 KB: shared, as 1.8.4's move; V2.1 maps nothing in 0xa10fc8-0xc38000 (V2.3 nothing past 0xa15738);
#   STOCK_BY_ADDRESS and the stock_call_ stubs (99d35f4f, cf1e0a9c): the M1's stock calls stay direct casts
#     (compile_common), with about 158 KB of room under SCRATCH;
#   zero_pdr on stock's other executables and libraries, bluealsa, bluetoothd and libtag_c (2eb4894b): the M1 zeroes
#     demo's alone (PDR_M1PLUS); its rootfs has 0.5 MB over ROOTFS_FREE_MIN, with the rebuilt third-party files in;
#   the build summary's room line: m1plus.build prints none.
# 1.9.2's (LABELS' msg_lowarn and msg_actionnotsupport are in M1_LABELS, V2.3's en_US.bin
# holding both with the Q2's old text):
#   LABELS' msg_noheadset and msg_no_storage: V2.3's en_US.bin has neither key;
# 1.9.4's (LOCK_DARK_CALL and the Power switch callbacks are ported; BOOT_HOOK's takeover hand-over, TAKEOVER_FLAG for
# ROCKBOX_FLAG, comes with BOOT_HOOK; saver_unlock is in M1PLUS_PRIVATE_FUNCTIONS):
#   WHEEL_LOG_HOOK's new anchor: --dev's wheel log is the touch wheel's; the M1 takes no WHEEL_LOG_HOOK;
#   GLOBALS g_standbyflag and g_savepower_mode: V2.3's standbyflag byte and savepowermode word.
#   offsets.inc's CLOCK_EDGE (3376e0b6, the iPod bar's clock edge checked in test/build.py instead): gone from
#     m1plus_offsets.inc too.
# 2.0.6's (BT_TRACK is unported
# above; link.ld's SCRATCH move to 0xc00000 follows, V2.3 mapping nothing past 0xa15738; the Auto-shutdown default is at
# M1PLUS_CONFIG_EDITS):
#   AIC (soc_aic.ko's clocks): V1.39's kernel module; the M1's kernel is another SoC's.
#   DIRECTORY_STRINGS, DIRECTORY_FREE, M3U_STRINGS and QUEUE_ROWS' size load: V1.39's listing and queue speed-ups, unplanned
#     (docs/m1plus-unported.md). PINYIN_APPENDS, CUE_SORT_PATHS and SORT_DIGITS are ported (SORT_SITES_M1PLUS, PINYIN_M1PLUS).
#   GLOBALS bt_a2dp_direction: V2.3's own (headset.c headset_phone_link).
#   LABELS' local_fav (Favourites): V2.3 has no such key; its fav is in M1_LABELS.
#   thirdparty.py's WPA_RECONNECT: comes with the M1's rebuilt wpa_supplicant, which writes /run/q2-wifi-joined at a join
#     and takes smart_wifi.c's /run/q2-wifi-first.
#   BOOT_HOOK's portable apps, Q2_APP_DIR and the splash's REDUCEMOTION test: the M1 takes BOOT_HOOK as it is.
# 2.0.7's:
#   DEQUE_STRINGS, DIRECTORY_BUFFER, DIRECTORY_FREE and patch_library_rows: V1.39's listing and queue speed-ups again,
#     unplanned; PINYIN_APPENDS is ported (PINYIN_M1PLUS);
#   patch_avrcp (btitem.c, btposition.c: Now Playing's attributes and position over AVRCP): it patches bluetoothd, V2.3's
#     the same file as V1.39's;
#   rewrite_pseudo, pseudo_inodes and pdr_span: build.py's own repack of root.pseudo; m1plus.build has its own.
# 2.0.8's (dmr_mainscheduling is dmr_serverstart; CARD_UMOUNTS' second call is ported; link.ld's SCRATCH move to 0xc10000 follows, V2.3 mapping nothing past 0xa15738):
#   LISTING_SUFFIXES, CUE_MATCHES, SCAN_STRINGS, IMAGE_SUFFIX and QUEUE_ROWS' push: V1.39's listing and queue speed-ups again,
#     unplanned;
#   DAC_HOOK and dac_no_boost (DAC Boost), KEYBOARDS (the extra layouts, Full Keyboard and Wheel Typing), assets/surround (Realistic Surround):
#     unported with their settings rows (docs/m1plus-unported.md);
#   Q2WLAN and WLAN_ON, patch_msc_remove: unported, and possible: V2.3's soc_msc.ko, rtl8733bs.sh and cmd_gpio are V1.39's,
#     byte for byte, but its rtl8733bs.ko is an older driver, whose unbind and rebind need a trial on a device;
#   the clock module's cs43131_shutdown: V1.39's soc_aic.ko; the M1's differs;
#   STARTUP (q2startup): Startup Screen is unported, so BOOT_HOOK and LOGO_HOOK find no BOOT_PICK and pass over it.
# build.py's NET_TYPE_READS, the same pair in networkStart and networkStop: lw $v1,-0xc5c($v0) off GOT page 0xa10000
# (NET_TYPE 0xa0f3a4); li $v0,2.
NET_TYPE_READS_M1PLUS = (0x8c43f3a4, 0x24020002)
# build.py's TIDAL_HTTP at V2.3's strings (2.0.8): getTidalSubscriptionInfo, tidalAlbumDetailThd and
# tidal_trackurl_thread ask over plain http with the login token in their headers. Each string has a NUL to spare before
# the next and is snprintf'd into 255 bytes; httpRequest (0x4f7244), as for its https requests, checks no certificate.
TIDAL_HTTP_M1PLUS = ((0x754400, b'://api.tidal.com/v1/users/%u/subscription'),
                     (0x75475c, b'://api.tidal.com/v1/albums/%u/tracks?offset=%d&limit=%d&countryCode=%s'),
                     (0x754f28, b'://api.tidal.com/v1/tracks/%lld/playbackinfopostpaywall?playbackmode=STREAM&assetpresentation=FULL'
                                b'&audioquality=%s'))
# Card apps without root (1.9.1's a53d8769 and 5579051d, build.py APP_UID): V2.3 mounts the card as V1.32 does. Its mdev
# script (SD_MOUNT: boot, a card put in, and Standby's resume, where the card drops out over into_standby's suspend and
# the script mounts it again, as into_standby's toolsCheckMount wait shows), wifi_connect.sh, passwd and group hold the
# Q2's lines, so build.py's hooks and q2mount go in unchanged. usbmode_exit (0x54735c) sprintfs the same
# "ntfs-3g %s /mnt/mmc" for system() through its one addiu, and its plain "mount %s /mnt/mmc" (0x74ef2c) only when that
# fails. The line's tail "mnt/mmc" (0x756c28) is also the folder the System Update thread (0x471680) hands
# update_firmware (its addiu at 0x4716ac), so CARD_MOUNT_LINE keeps it there, as on the Q2.
CARD_MOUNT_M1PLUS = (0x756c1c, (0x5474b8, 0x24a50000 | 0x756c1c & 0xffff))  # addiu $a1, $a1, <the line's low half>
# M1 only: V2.3's Format (format_sdcard, 0x4d912c; V1.32 has none) mounts the new volume with that plain mount line, which
# would leave a formatted card root's and every app root until the next mount. Its addiu at 0x4d92b8 takes q2mount's line
# instead (q2mount reads only $1), so it mounts for APP_UID too, with stock's plain mount as q2mount's last try.
FORMAT_MOUNT_M1PLUS = (0x4d92b8, 0x24a50000 | 0x74ef2c & 0xffff, 0x24a50000 | 0x756c1c & 0xffff)  # both on the 0x750000 page
# M1 only: a DLNA cover's address of up to 1023 characters, not 255. V2.3's parseDmrMetaData cuts it to 0x100 bytes, the room
# demo's two callers have for it (0x5066e8, one track; 0x506a9c, a list) at 0x228($sp), before the album and artist. Each
# frame grows 0x400 and the address moves to its new top, past the saved registers; everything else keeps its offset, but
# the list's $a0, in its caller's frame. What takes the address from there has room: a malloc for the record, 0x400 for
# the request (setparsecover_info). (address, stock's word, its own) each.
DMR = 'usr/lib/libdmr_notqplay.so'
DMR_SHA = '9306848419570d4b0f5e701eee2caf00af5c5790a58c5adfa2f926d946e9b72f'
DLNA_COVER_DEMO = (
    (0x5066f4, 0x27bdf9e0, 0x27bdf5e0), (0x506a98, 0x27bd0620, 0x27bd0a20),  # one track's frame, 0x620
    (0x506728, 0x27b30228, 0x27b30620),  # addiu $s3, $sp: the address
    (0x506840, 0x83a20228, 0x83a20620), (0x50685c, 0x83a20228, 0x83a20620),  # lb $v0: is there one?
    (0x506aa8, 0x27bdf9c8, 0x27bdf5c8), (0x506b9c, 0x27bd0638, 0x27bd0a38),  # a list's frame, 0x638
    (0x506bb8, 0x27b30228, 0x27b30638), (0x506cd4, 0x83a20228, 0x83a20638), (0x506cec, 0x83a20228, 0x83a20638),
    (0x506ab0, 0xafa40638, 0xafa40a38), (0x506b28, 0x8fa40638, 0x8fa40a38), (0x506ba8, 0x8fa40638, 0x8fa40a38))  # its $a0
DLNA_COVER_DMR = (0x103d5c, 0x24050100, 0x24050400)  # li $a1: the address's snprintf in parseDmrMetaData
# The USB charging guard's boot script and Rockbox's hand-back (build.py's S12usbcharge and BOOT_HOOK's PE22 line): the
# M1's charge switch is the AXP2101's attribute (m1plus_offsets.inc CHARGER_SYSFS), a built-in driver's, so S12 holds
# charging off before demo reads its DAC charging choice, and Rockbox, which never writes it, starts with charging on.
CHARGER_SYSFS_M1PLUS = need(re.search(r'^#define CHARGER_SYSFS "([^"]+)"',
                                     (ROOT/'patch/m1plus_offsets.inc').read_text(), re.M), 'Missing M1 CHARGER_SYSFS')[1]
S12USBCHARGE = 'etc/init.d/S12usbcharge'
S12USBCHARGE_M1PLUS = f'''#!/bin/sh
# S12: the charger's driver is in, but the player has not read its saved DAC charging choice.
case "$1" in
    start) echo 0 > {CHARGER_SYSFS_M1PLUS} ;;
esac
'''.encode()
ROCKBOX_CHARGE_M1PLUS = (b'/usr/bin/cmd_gpio set_func PE22 output0', f'echo 1 > {CHARGER_SYSFS_M1PLUS}'.encode())
# The config a reset copies to /mnt/data, as build.py's default_config: Standby starts off (V2.3's config_init reads
# STANDBYMODE into standbyflag, and to_poweroptions never stands by with it 0), and Auto-shutdown at 10 minutes (2.0.6;
# V2.3's modes are the Q2's). V2.3's says COVERMODE=0 already, and WHEELMODE is ruled out above.
M1PLUS_CONFIG_EDITS = ((b'STANDBYMODE=1', b'STANDBYMODE=0'), (b'SAVEPOWERMODE=0', b'SAVEPOWERMODE=4'))
PDR_M1PLUS = (0x5f7f98, 0x660c0)  # demo's .pdr, as build.py's PDR
M1PLUS_GLOBAL_ALIASES = {
    'g_usbmode': 'usb_mode',  # V2.1 usbmode_page_init's saved storage/DAC choice

    'g_playspeed_mode': 'playspeed_mode',
    'g_backlight_status': 'backlight_status',
    'g_lockscreen_pageflag': 'lockscreen_pageflag',
    # The Lock screen's switch (lockscreen.c lockscreen_dark, 1.9.4): a byte, as V1.36's; config_init sets it, the Lock
    # screen page (0x4abd08) flips it, and on_wm_keyup_fun's wake (0x4cdf40) and into_standby read it
    'g_screensaver_mode': 'screensaver_mode',
    'g_keylock_flag': 'keylock_flag',
    'g_keylock_mode': 'keylock_mode',
    'g_bluetoothflag': 'bluetoothflag',
    'g_btcoding': 'btcoding',  # Bluetooth Quality's choice, an int below 8: its low byte (settings.c bt_options)
    # Wi-Fi's switch, which wifi_switch flips: automatic uploads stop with it off (scrobble_ui.c scrobble_auto, 2.0.9)
    'g_wififlag': 'wififlag',
    # What Smart Wi-Fi keeps the radio on for (smart_wifi.c smart_needed, 1.7.3), and nothing else reads: AirPlay's and
    # DLNA's switches (airplay_switch, dlna_switch), SyncLink's (2: over Wi-Fi) and its session, Wi-Fi transfer running
    # (switch_wifitransport), and a time sync pending (the time zone row, networktime_adjust_thd). One left out reads 0.
    'g_airplayflag': 'airplayflag',
    'g_dlnaflag': 'dlnaflag',
    'g_synclinkflag': 'synclinkflag',
    'g_syncLink_status': 'syncLinkStatus',
    'g_wifitransport_flag': 'wifitransport_flag',
    'g_syncnettime_flag': 'sync_nettime_flag',
    'g_usblink_status': 'usblink_status',
    'g_equalizer_flag': 'equalizer_flag',
    'g_playcover_type': 'playcover_type',
    'g_folder_layer': 'folder_layer',
    'g_otg_status': 'otg_status',
    'g_delete_flag': 'delete_flag',
    'g_volume': 'volume',
    'g_po_status': 'po_status',
    'g_bal_status': 'bal_status',
    # Line Out (headset.c headset_headphones), the byte V2.3's config_init reads from [SYSSET] OUTPUTWAY
    'g_output_way': 'output_way',
    'g_usbvol_mode': 'usbvol_mode',
    'g_usbdac_chargeflag': 'usbdac_chargeflag',
    'g_memory_play': 'memory_play',
    'g_headset_output': 'headset_output',
    'g_usbdet_value': 'usbdet_value',
    'g_time24h_flag': 'time24hflag',
    'bt__recv_pageflag': 'btrecv_pageflag',
    'g_maxvolume': 'max_volume',
    'g_carmode': 'car_mode',
    # Enlarged Album Art (pod_click), a byte V2.3's row flips (0x4a0af8) and saves in [SYSSET]
    'g_bigcovermode': 'cover_mode',
    'g_standbyflag': 'standbyflag',
    'g_savepower_mode': 'savepowermode',
    # The sleep timer's switch (sleep_row.c, m1plus_nav_power.c), which the page's row flips (0x4aa540); its seconds left
    # are g_sleep_time's (M1PLUS_CONTEXT_ALIASES)
    'g_sleepflag': 'sleepflag',
    # In-Vehicle Mode's row (pod_click) zeroes it as V2.3's System row does (on_syssetback_onclick, 0x4ae358): a word of
    # 0-2 that the window manager's handlers read, so the payload's byte write of 0 clears it.
    'g_carmode_state': 'carmode_startflag',
    # Controls' Double Tap to Turn On (m1plus_nav_display.c), as V2.3's System row flips it (0x4ae390)
    'g_doublewake_flag': 'doublewake_flag',
    # show_player_face clears these three bytes; albumcover_finishflag is the grids' own.
    'g_autochange_flag': 'autochange_refresh',
    'g_forcerefresh_flag': 'force_refreshflag',
    'g_playcover_finishflag': 'parsecover_finishflag',
    # Matched by their users in both firmwares (config_init's first-boot guide; folder_enter and
    # folder_back clear the navbar state).
    'g_guideflag': 'first_guideflag',
    'g_navbar_status': 'navigation_status',
    'g_btvolume': 'btsource_volume',
    'g_rotate_mode': 'rotate_mode',
    'g_time_zone': 'time_zone',
    # A game's dim (addon.c, 1.8.9): the Brightness level, which V2.3 gives the panel as toolSetBackLight(lightness + 1)
    # (screen_action, 0x4e764c), as V1.36's config_lightness does g_lightness. V2.3's is a word, V1.36's a byte: 0-100
    # either way, so the low byte the payload reads is the level.
    'g_lightness': 'lightness',
    # Songs' sort (navigation.c songs_sorted, 1.6.3): V2.3's getAllMusic takes no argument and reads it itself
    'g_sort_flag': 'sort_flag',
    # Tidal's playlist and album pages wait for 2 in it (tidal.c ringnav_tidal_playlist, ringnav_tidal_album). V2.3 has
    # no tidal_collection_thread_run: its My Collection waits for the thread's end, so the payload's flag is a stub.
    'tidal_albuminfo_thread_run': 'tidaldetail_thread_run',
    # A multi-select page's select-all picture (scan_folders.c): set_selectindex's "every row is ticked"
    # (on_allchoice_onclick toggles it, set_allchoice_btn draws it). V2.3's is a word of 0 or 1, the payload's write its
    # low byte.
    'g_allselect_flag': 'all_selectflag',
}
# V2.3 globals V1.32 lacks, read as GLOBALS are. Bluetooth keeps its own level, [PLAYSET] BTVOLUME:
# the volume dialog (on_volume_tsup_fun), status bar and set_devicevolume use it while headset_output
# is 2, and `volume` stays the jacks'. on_wm_keyup_fun swaps Previous and Next, and the volume keys,
# while rotate_mode is 1 (the rotated screen, 0x4cdc98). doublewake_flag is Double Tap to Turn On's (SYSSET DOUBLEWAKE).
# standby_mode is 2 from poweroff_page_init on, where the Q2's g_poweroff_state is (smart_wifi.c smart_ready).
M1PLUS_GLOBALS = ['g_btvolume', 'g_rotate_mode', 'g_doublewake_flag', 'standby_mode']
# V2.3 data V1.32 lacks, read as CONTEXT_DATA is (sizes checked). The grid's cards (pdeq_choicemenu) left with the iPod
# Home (ipod-ui 4.5); Tidal's session holds the saved login m1_tidal_login reads (TIDAL_SAVED_LOGIN).
M1PLUS_CONTEXT_DATA = {'theTidal': 2628}
# Renamed in V2.3; each has the size of its V1.32 counterpart (checked in m1plus_symbols).
M1PLUS_CONTEXT_ALIASES = {
    # Screen Off Time's countdown, seconds left: reset_poweroptions_timer stores it, to_poweroptions and on_wm_idle_status
    # count it down (the screen dim reads it).
    'g_backlight_time': 'backlight_time',
    # The sleep timer's, which to_poweroptions counts down (0x4ceaa0), opening poweroff_page at 0.
    'g_sleep_time': 'sleep_time',
    # The track whose cover the player's files hold (ipod-ui 4.5, Home's art): parseplaycover_thd clears it while it
    # parses (0x4df858) and writes the track's path once its files are written (0x4dfa0c), as V1.32's g_lastcover_url.
    'g_lastcover_url': 'savecover_path',
    'g_folder_path': 'folder_path',
    'g_dacoff_time': 'dacoff_time',
    'g_power_capacity': 'power_capacity',
    'g_screensaver_picture': 'screensaver_picture',
    'g_memory_info': 'meminfo_save',
    'g_class_type': 'cur_classtype',
    'g_local_classinfo_save': 'classinfo_save',
    'p_deque_showlist': 'pdeq_showlist',
    'p_deque_playlist': 'pdeq_playlist',  # the playlists getAllPlayList loads (loadLocalClassList, 0x4eecfc)
    'p_vector_select_record': 'pvec_selectrecord',
    'g_play_id3_info': 'playsong_id3info',
    'g_song_name': 'song_name',  # get_id3info writes both (0x4e07f0, 0x4e080c), and the lock window draws them (0x54137c)
    'g_song_artist': 'song_artist',
    'p_deque_screensaverlist': 'pdeq_screensaverlist',
    'g_power_chargestate': 'pmucharge_status',  # get_battery_capacity keeps 0-2 in both
    # The pull-down (ipod-ui 4.7): on_wm_tsmove_fun and dropdown_dialog's handlers keep V1.32's states (1 and 2 dragged
    # or sliding, 3 open, 0 shut; m1plus_ipod.json quick), and the window manager's pointer-down the touch's start
    'g_dropdown_menu_state': 'dropdown_menu_state',
    'g_pressdown_y': 'pressdown_y',
}
# V1.32's g_artist_type (load_localclass_list's flag) has no V2.3 twin: loadLocalClassList reads
# artist_type itself, which home_page_init saves, so the payload's flag keeps its own storage.
# A V1.32 global with no V2.3 counterpart gets zeroed storage of its own in the payload's .scratch
# (m1stub_<name>), never a guessed address. Every reader must treat zero as "off" or "none".
M1PLUS_STUB = 'm1stub_'
# V2.3 globals without a symbol. on_wm_keylong_fun sets this byte on a long power (knob) press
# (0x4ce0b4) and on_wm_keyup_fun drops that release and clears it (0x4cdefc), as V1.32 does.
M1PLUS_RAW_GLOBALS = {'g_power_longkey': 0xa088d8}
# Local V2.3 routines, each checked to be a PIC entry with V2.3's GOT base.
M1PLUS_PRIVATE_FUNCTIONS = {
    'm1_home_click': 0x535780,  # V2.1 Home destination dispatcher; widget name is the native menu id
    'playlist_delete_click': 0x53f7cc,  # playlist_page's Delete button click (widget_on at 0x53f38c), hooked
    # Two clicks that check the link once, hooked (Smart Wi-Fi's held presses): Network Services' Wi-Fi transfer row
    # (listitem2, bound at 0x4a93e0), and Now Playing More's Download Cover & Lyrics (listitem3, bound at 0x479250), its
    # window the ctx.
    'netservice_row': 0x4a968c,
    'playermore_online': 0x479cdc,
    'standby_row': 0x4aa224,  # Power's standby_listitem0 with the window as ctx
    'shutdown_row': 0x4aa0cc,  # Power's standby_listitem1, Auto-shutdown
    'shutdown_pick': 0x4a9d04,  # Power's window and a mode: its mark moved to standby_imgchoice<mode + 1>, the mode saved

    # The status bar's 1 s tick (docs/m1plus-ipod-ui.md 4.2): systembar_timer_start (0x546fc8) arms a 1000 ms timer on
    # 0x546f94, which calls this with 0. It finds the bar's widgets by name from the system_bar global, as the Q2's
    # systembar_showface finds them from its argument, and sets their images and text but not their geometry.
    'systembar_showface': 0x546748,
    'slide_menu_on_scroll_done': 0x6165f4,  # what slide_menu's scroll_to binds to its animator's end (0x616520)
    'folder_refresh': 0x5334ac,  # folder_page_init's (0x53514c): navbar and table from pdeq_showlist
    'album_row': 0x4e9a08,  # getAllAlbum's toolsQueryDbTable callback (0x4eaa98): a record to tools_pdeq_directory
    # select * rows' sqlite3_exec callback, a song record from each songtable row (library_lists.c songs_by_path): what
    # sort_filename (0x4ea778) hands toolsQueryDbTableAndSort, as V1.39's sort_filename hands it 0x509ed8
    'db_song_row_callback': 0x4e9698,
    'gif_image_create': 0x5ff89c,
    # The library's name comparators, V1.39's 0x5d0808 and 0x5d1120 but for their addresses, hooked (M1PLUS_HOOKS):
    # the usual order, and the one the Japanese flag picks. toolsQueryDbTable, toolsQueryDbTableAndSort and the format
    # comparator (0x5e5674) pass or call their entries.
    'library_name_cmp_pinyin': 0x5e44d8,
    'library_name_cmp': 0x5e4df0,
    'mcl_shuffle_pick': 0x5d1fa0,  # mclNextSong's and mclPrevSong's shuffle pick (SHUFFLE_CALL)
    # The Lock screen page's pick (systemset_screensaver_page_init's visit binds the first six
    # pictures' clicks to it): the picture's index into pdeq_screensaverlist, saved and checked
    'saver_pick': 0x4abf8c,
    'mcl_preload': 0x5d2a9c,  # the gapless pick and its open, hooked (M1PLUS_HOOKS) as on the Q2
    'mcl_open_preload': 0x5d27c8,
    'png_thumb': 0x5e2e40,  # stock's PNG and JPEG thumbnailers, hooked (M1PLUS_HOOKS) as on the Q2
    'jpeg_thumb': 0x5e1928,
    'btmenu_rows': 0x4a4194,  # the Bluetooth page's list: switch, name, quality, volume, search, devices
    # Its rows' click, the row its ctx: by the row's name, 2 opens Quality and 3 Bluetooth Headset Volume Control.
    'btmenu_row_click': 0x4a44dc,
    # Now Playing's info page: its labels from the playing track, "Label:value" (show_player_face's bal, NP_INFO_CALL)
    'np_info': 0x53b840,
    'volume_refresh': 0x47e0c4,  # the volume dialog's label, bar and slider from the output's level (on_volume_tsup_fun)
    # The library title bar's Search button (0x524c58 binds it, in search_style): navigator_to("search_page"), V2.3's
    # library search, which pull to search opens (ipod-ui 4.4; m1plus_ipod.json private_prologues).
    'stock_search': 0x524eb4,
    # playlist_page's rows (playlist_page_init's, its to-foreground's and New Playlist's bal): V1.32's 0x4b2dac but for
    # its argument, any of the page's widgets (New Playlist passes its row), whose window it takes (widget_get_window)
    'playlist_rebuild': 0x54034c,
    # Scan Folders' row click: the table's on_create_row (0x4acdd8) binds it to a row's click (widget_child_on, 0x10c),
    # the window its ctx. Left of TICK_COLUMN it ticks the row (set_selectindex), past it opens it (specfolder_enter)
    'specfolder_click': 0x4ace28,
    # The lock window's slide (event 0x2004), as V1.39's saver_unlock (0x542788): screensaver_page_init's visit
    # (0x540dbc) binds it with the window (0x540fa8); it ends the window's timer_id timer, then closes the window
    # (0x5410f8). lock_glance.c's unlock calls it (1.9.4).
    'saver_unlock': 0x541034,
    # System Update's TF card update, V1.36's fwupdate_tf (0x4c7fb4): listitem_sd's click, as systemset_fwupdate_page_init's
    # visit (0x4a7680) binds it. It asks first (msg_confirmupdate, a modal confirminfo_dialog, OK 10), then
    # check_updatefw_exist (0x4d9474: the battery unless on USB, the card, update.bin, room), and on 1 opens
    # dialog/cardupdate_dialog, whose init (ringnav_checkfw) starts the update_firmware thread (0x471680). It reads
    # neither argument, so Network Update (netupdate.c) calls it with none.
    'fwupdate_tf': 0x4a7bc0,
    # Text and pictures (raster.c): the glyph draw, hooked (M1PLUS_HOOKS), and what the payload's own bodies call: the
    # screen's line length, and V1.39's two one-pixel blends word for word, leaves with no $gp (build.py PIXEL_LEAVES)
    'lcd_mem_draw_glyph': 0x69dab8,
    'lcd_mem_get_line_length': 0x69cdf0,
    'glyph_pixel_bgra8888': 0x69d83c,
    'blend_pixel_bgra8888': 0x6b9b70,
    # The combining kana loop toolsLoadDirectory (its bals at 0x5eca08 and 0x5ed014) and toolsFixId3ErrorCode (0x5f0780) call
    'tools_fix_kana_combining_marks': 0x5dfa9c,
}
# V1.32 routines V2.3 has no twin of yet, called only from a Q2 hook the M1 leaves unported: declared
# with no address, so the page compiles and --gc-sections drops it. The link fails if live code
# reaches one (not for navigation.c: M1PLUS_SHIMS). Each goes with its hook's U4 row.
M1PLUS_UNRESOLVED = {
    'on_home_stream_onclick': "Classic Home Streaming pane; Classic is unported",
    'ab_x': "Classic A-B fitted bar; AB_X_CALLS is unported",
    # Home's Library list in Split (coverflow.c home_library, 1.6.7): bound only where Home's asset has
    # list_view_homelib, a geometry set's home_lib, which only Classic's has (unported on M1)
    'on_home_music_onclick': "Classic's Home Library list (coverflow.c home_library): Classic is unported",
}
# V1.32 routines V2.3 has no twin of that navigation.c names, which is one section (the tests call its unhooked
# routines, so --gc-sections cannot drop any): a stand-in in patch/m1plus_nav_shims.c under the same name, as (status, why).
# The shipped payload drops the ones nothing calls. native: V2.3 does it itself; q2only: by design; unported: the
# docs/m1plus-ipod-ui.md item that ports it. test/m1plus/ports.py reports them.
# NAVIGATION files the M1 compiles an M1 file of stand-ins for: the feature is unported (M1PLUS_PORTS' rows of its hooks)
M1PLUS_NAV_STANDINS = {
    'setup.c': 'm1plus_setup.c',  # first-run Setup (2.0.0): it never opens
    'sound_panel.c': 'm1plus_sound_panel.c',  # Centre + Return's DSP Panel (2.1.0): it never opens
    'glass.c': 'm1plus_glass.c',  # card themes' glass, cover_blur.c's backgrounds and album_header.c (2.1.2): never on
    'startup_pick.c': 'm1plus_startup_pick.c',  # Startup Screen (2.0.0): no row, no GIF at boot
}
# No V2.3 hooks or live callers for these new Q2 features yet.
M1PLUS_UNPORTED_SOURCES = {
    'album_header.c', 'btmeta.c', 'cover_blur.c', 'discs.c', 'lastfm_link.c',
    'tag_split.c', 'window_split.c',
}
M1PLUS_SHIMS = {
    'buzzeer_switch': ('q2only', 'Key Tone; V2.1 has no buzzer command (progress 15)'),
    'tk_str_end_with': ('ported', "its own C: V2.1's AWTK lacks it"),
    'image_manager_unload_bitmap_by_name': ('ported', "its own C on V2.1's image_manager_lookup and "
                                            'image_manager_unload_bitmap (ipod-ui 4.5)'),
    # 1.8.1's V1.36 routines
    'check_forbid_play_no_headset': ('unported', "1.8.1: Headphones Required; V2.1 has no such setting, so nothing "
                                                 'is forbidden'),
    # 1.8.4's V1.36 routines
    'album_covermode': ('q2only', "1.8.4: Album View's grid (library_lists.c album_view_toggle); V2.1's album_page has "
                                  'no grid or switch'),
    'widget_vtable_on_paint_self': ('ported', "1.8.4: script.c's bold fallback (font_weight.c's until 1.8.8); its own C "
                                              "on V2.1's flat vtable (W_VT, VT_ON_PAINT_SELF), as V2.1's "
                                              'widget_on_paint_self calls it'),
    # 2.0.0's
    'stbtt_FindGlyphIndex': ('unported', "2.0.0's store theme fonts (theme_fonts.c picked_face): no glyph of a face's "
                                         'own, as the Theme Store is unported; V2.1\'s stb_truetype is static'),
    # 1.8.4: Network Update checks a download's SHA-256 with stock V1.36's AWTK (netupdate.c netupdate_sha256), and
    # 029d2b0e's App Store install its zip; V2.3's AWTK has no tk_sha256_*, so they are patch/m1plus_sha256.c's
    'tk_sha256_init': ('ported', "its own C in m1plus_sha256.c: V2.3's AWTK lacks it"),
    'tk_sha256_hash': ('ported', "its own C in m1plus_sha256.c: V2.3's AWTK lacks it"),
    'tk_sha256_done': ('ported', "its own C in m1plus_sha256.c: V2.3's AWTK lacks it"),
}
M1PLUS_FUNCTION_ALIASES = {
    # A playlist's songs (CALL_SITES PLAYLIST_ORDER): V2.3's getMusicByPlayList has only the stored order, V1.36's Time
    # added, and get_sorted_playlist_music follows the Sort, as V1.36's getMusicByPlayList. Applied in order: the first
    # takes V2.3's own before the second renames it.
    'sort_playlist_addtime': 'getMusicByPlayList',
    'getMusicByPlayList': 'get_sorted_playlist_music',
    'cstl_vector_size': 'vector_size',  # M1PLUS_FUNCTIONS' libcstl vector_size
    'device_set_volume': 'set_devicevolume',
    'config_outputchannel': 'set_outputchannel',
    # ringnav_boot's paused boot resume (ipod-ui 4.5): (queue, index, class, mode), as playing_page_init (0x53ee8c) calls it
    'player_start': 'start_player',
    'player_stop': 'stop_player',  # mclStop with the mute, seek, play status and headset updates (V1.32 has both)
    'player_play_pause': 'play_pause_music',
    'player_prev_music': 'prev_music',
    'player_next_music': 'next_music',
    'player_save_start': 'save_start_player',
    # A game's audio (addon.c, 1.8.9): V2.3's save_stop_player (0x4e2b70) is V1.36's player_save_stop, call for call
    # (mclGetPlayStatus, then unless 1 mclGetPlayTime, mclSetSavePlayStatus, mclSetStartSeekTime, ..., mclStop), less
    # V1.36's trailing 300 ms usleep
    'player_save_stop': 'save_stop_player',
    'folder_reload_data': 'folder_reload',
    'player_playtime_and_length': 'get_playtimeandlength',
    'player_seek_time': 'seek_time',
    # Previous's restart ask (playback.c ringnav_seek_start, 1.6.7): prev_music's bal seek_starttime (0x4e4750),
    # whose own bal get_playtime (0x4e0c9c) is V1.32's player_playtime but for its end: V2.3 returns the raw
    # difference, no clamp at 0, which "> 10" reads alike
    'player_seek_start': 'seek_starttime',
    'player_playtime': 'get_playtime',
    'switch_charge_enable': 'toolsSetChargeSwitch',
    # Now Playing's position timer, which the scrub stops and restarts: V2.3's playing_page_init starts
    # player_timer_start (0x53de10) and player_timer_clear (0x53e358) ends it. V1.32's shape; the
    # interval is 500 ms where V1.32's is 250.
    'playing_timer_start': 'player_timer_start',
    'playing_timer_clear': 'player_timer_clear',
    # The batch record (pvec_selectrecord): n rows unselected, then one row's selection toggled
    'batch_init_selectrecord': 'select_recordinit',
    'batch_set_selectitem': 'set_selectindex',
    'batch_get_selectitem': 'get_indexrecord',  # a row's tick: its record word, 0 past the end
    # delete_playqueue_file calls it where V1.32's calls player_start_queue (0x4e4a80): the queue row's play
    'player_start_queue': 'start_playqueue',
    # folder_back calls it where V1.32's calls folder_reset_variable (0x4dbf0c): a fresh Folder visit.
    # V2.3's clears one enter-history deque where V1.32's clears two, and its flags are words.
    'folder_reset_variable': 'clear_foldervariate',
    # Library -> Songs' load (navigation.c songs_load, 1.6.3): loadLocalClassList's default calls it with
    # 0xf001 after getAllMusic, where V1.32's load_localclass_list calls music_nagvation_title
    'music_nagvation_title': 'musicNagvationTitle',
}
M1PLUS_HOOKS = {
    'main': (0x470890, 'guarded_main', 'main'),
    'widget_on_paint_border': (0x66ca10, 'ringnav_paint', 'paint'),
    'systembar_showface': (0x546748, 'ringnav_showface', 'showface'),  # V2.1's show_sysbar_face (ipod-ui 4.2)
    # The iPod UI's paint backbone (ipod-ui 4.1): the selection bar behind the rows, the accents and Light Mode on every
    # style colour and cached image, and each window's asset
    'widget_on_paint_background': (0x66f978, 'ringnav_paint_bg', 'paint_bg'),
    'style_get_color': (0x65e1cc, 'ringnav_style_color', 'color'),
    'image_manager_add': (0x659838, 'ringnav_image_add', 'image'),
    'ui_loader_load_widget_with_parent': (0x667c74, 'ringnav_ui_load', 'ui_load'),
    'widget_dispatch': (0x6710c8, 'ringnav_dispatch', 'dispatch'),
    # Quick Settings (ipod-ui 4.7): V2.3's pull-down, dialog/dropdown_dialog, for V1.32's statusbar_dialog: the holds
    # (Wi-Fi, Bluetooth, the EQ page) and quick_cancel; the lock label stays V2.3's (quick_lock is native)
    'dialog_dropdown_dialog_init': (0x476514, 'ringnav_quick_settings', 'quicksettings'),
    'on_wm_keylong_fun': (0x4ce03c, 'ringnav_keylong', 'keylong'),
    'playset_equalizer_page_init': (0x49edb8, 'peq_page_init', None),
    'set_equalizer_value': (0x4d8d88, 'peq_stock_eq', 'eq'),
    'home_page_init': (0x5368d4, 'coverflow_home', 'home'),
    'toolsReplceQuote': (0x5f1be8, 'ringnav_db_quote', None),  # with QUOTE_SIZES
    'toolsQueryDbTable': (0x5f29a4, 'ringnav_library_query', 'dbquery'),
    # Songs by filename and by format (sort_filename, sort_format); V2.3's title sort runs toolsQueryDbTable
    'toolsQueryDbTableAndSort': (0x5f2bd4, 'ringnav_sorted_query', 'sorted_query'),
    # The library's name order (name_sort.c). Stock's bodies, on SORT_TRIMS' calls, still answer the pairs it hands back.
    'library_name_cmp_pinyin': (0x5e44d8, 'ringnav_name_cmp_pinyin', 'name_cmp_pinyin'),
    'library_name_cmp': (0x5e4df0, 'ringnav_name_cmp', 'name_cmp'),
    'scanAllMusicFile': (0x4ea434, 'coverflow_scan_all', 'scan_all'),
    'scanSpecFolder': (0x4ea4d0, 'coverflow_scan_folder', 'scan_folder'),
    'deleteMusicFromMusicDb': (0x4ee50c, 'coverflow_delete_song', 'delete_song'),
    'main_loop_sleep_default': (0x65d170, 'ringnav_sleep', 'sleep'),
    'systemset_about_page_init': (0x4a216c, 'ringnav_about', 'about'),
    'folder_page_init': (0x53509c, 'ringnav_folder', 'folder'),
    'folder_back': (0x4dc738, 'ringnav_folder_back', 'folder_back'),
    # Folder's roots (V1.36's folder_load_top): OTG only with a drive plugged in (g_otg_status)
    'load_rootfolder': (0x4dbd88, 'ringnav_folder_top', 'folder_top'),
    # A playlist's path and a folder's bounded before stock's 0x400-byte copies (2.0.0), as V1.39's
    'toolsParseM3u8Format': (0x5ed884, 'ringnav_m3u_parse', 'm3u_parse'),
    'toolsLoadDirectory': (0x5ec414, 'ringnav_load_directory', 'load_directory'),
    'window_manager_dispatch_input_event': (0x67bd74, 'ringnav_input', 'input'),
    # SyncLink's (Eddict Player's) play/pause, previous and next pass the Buttons lock (#113): on_wm_idle_status posts
    # them as 213, 214 and 215, a press and a release (0x4cef78), and on_wm_keyup_fun drops them dark, locked, in a mode
    # other than 1 (0x4cdce4), as it does the buttons
    'main_loop_post_key_event': (0x697f9c, 'ringnav_post_key', 'post_key'),
    'systemset_sysset_page_init': (0x4ae4d8, 'ringnav_systemset', 'systemset'),
    # Languages (language.c): the Language page's rows of the card's packs, and a pack's line for each of V2.3's texts
    'systemset_language_page_init': (0x4a8b10, 'ringnav_language', 'language'),
    'locale_info_tr': (0x65cfb4, 'ringnav_locale_tr', 'locale_tr'),
    # Update Local Music's page: Full scan (library_scan.c)
    'systemset_updatemusic_page_init': (0x4afcbc, 'ringnav_updatemusic', 'updatemusic'),
    'systemset_display_page_init': (0x4a6918, 'ringnav_display', 'display'),
    'systemset_reset_page_init': (0x4aad98, 'ringnav_reset', 'reset'),
    'get_screensaver_image': (0x4d7e1c, 'lockscreen_images', 'saverlist'),
    'save_memoryplay_info': (0x4e3770, 'ringnav_savequeue', 'savequeue'),
    # A reboot and the card update are clean ends (ringnav_clean_end: the watchdog stops, no crash log at the next
    # boot) and save the queue first, as power-off does (1.5.0). V2.3's update is the card's alone: its dialog's
    # init stops the player and starts the update_firmware thread (0x471680), whose timer (0x4717a8) reboots; it
    # stands for V1.32's dialog_checkfw_dialog_init. A power key held (on_poweroff_keylong_fun, 0x5407f0) runs
    # reboot itself: a forced restart, logged as one.
    'device_reboot': (0x4e78c8, 'ringnav_reboot', 'reboot'),
    'dialog_cardupdate_dialog_init': (0x471b88, 'ringnav_checkfw', 'checkfw'),
    # System Update: its visit (0x4a7680) binds listitem_sd to fwupdate_tf and listitem_online to Shanling's server
    # (FWUPDATE_ONLINE), which ringnav_fwupdate takes off for Network Update's own (netupdate.c)
    'systemset_fwupdate_page_init': (0x4a7e70, 'ringnav_fwupdate', 'fwupdate'),
    'mclLoadPlayList': (0x5d4798, 'ringnav_load', 'load'),
    # The DLNA receiver's scheduler, on the UI thread (on_wm_timer_networkstatus): V1.39's dmr_mainscheduling. With
    # DLNA_STOP, a lost link's stop runs on a worker (netservice.c)
    'dmr_serverstart': (0x508a24, 'ringnav_dmr_poll', 'dmr_poll'),
    'mclNextSong': (0x5d7e40, 'ringnav_next', 'next'),
    'mclPrevSong': (0x5d7d1c, 'ringnav_prev', 'prev'),
    'mclSetPlayMode': (0x5d5150, 'ringnav_mode', 'mode'),
    'mclSetPlaySpeed': (0x5d51e0, 'ringnav_speed', 'speed'),
    # A queue row's pick (View Queue, stock's View Queue dialog, a queue delete) in a shuffle's play
    # order: V1.32's player_start_queue. The payload's player_start_queue calls reach it by alias.
    'start_playqueue': (0x4e4c00, 'ringnav_start_queue', 'start_queue'),
    # 1.6.7's press timing and restart ask: a pick of the playing file keeps it playing (its callers' return
    # addresses, m1plus_offsets.inc PAGE_PICK_RET and ALBUM_PLAY_RET), Previous past 10 s asks before it
    # restarts a held place (prev_music's only call), and a user's seek stamps a press (the slider's two
    # GOT calls, 0x53e1bc and 0x53e30c). V1.32's player_start, player_seek_start and player_seek_time.
    'start_player': (0x4e4a78, 'ringnav_player_start', 'player_start'),
    'seek_starttime': (0x4e0c38, 'ringnav_seek_start', 'seek_start'),
    'seek_time': (0x4e0db0, 'ringnav_seek_time', 'seek_time'),
    # A track's LYRICS tag without a .lrc; stock's loader runs first, from every caller's GOT call
    'mclLoadExLyric': (0x5d4b54, 'ringnav_lyric', 'lyric'),
    # An .lrc's UTF-8 test (1.5.9), the local loader's (bal at 0x5d3c34) and the match page's (online_loadexlyric,
    # GOT call at 0x509470): V2.3's reads 6 bytes from the first non-ASCII one and no 4-byte character, as V1.32's did
    'mclIsUtf8WithoutBOM': (0x5d341c, 'ringnav_lrc_utf8', None),
    # Online lyric and cover search: LRCLIB, then MusicBrainz and iTunes, before stock's Kugou. Both,
    # online_getkeyword_info and online_setkeyword_info are V1.32's but for their data addresses.
    'kugou_obtainlyric': (0x50a5b4, 'ringnav_lyric_search', None),  # LRCLIB alone (1.5.0): no stock trampoline
    'kugou_obtaincover': (0x50b148, 'ringnav_cover_search', 'kugoucover'),
    # The status bar's Wi-Fi signal from rtl8733bs's rx_signal, which keeps the radio's power save;
    # V2.3's asks the radio (SIOCGIWSTATS), as V1.32's does
    'networkGetWifiSignal': (0x5d9de8, 'ringnav_wifi_signal', None),
    # Standby Limit: into_standby's suspend to RAM (V1.32's device_standby's), V1.32's instruction for
    # instruction; the M1's rtc-ingenic has the same wakealarm
    'toolsIntoStandby': (0x5e8d90, 'ringnav_standby', 'standby'),
    # The USB charging guard (usb_charge.c): V2.3's toolsSetChargeSwitch (V1.36's switch_charge_enable) echoes 1 or 0 to the
    # AXP2101's battery/charger through system(); ringnav_usb_charge writes the file as the guard allows, for its callers
    # (usbmode_page_init's usbdac_chargeflag once a host links, the usbmode_exit wrapper's 1, allmusic_page_init's and
    # dialog_dialog_bt_test_init's 0) and Charge Limit's. config_init reads DAC_CHARGE with charging held; usb_detect is
    # PD17, a cable; check_usb_status, USB mode's poll.
    'toolsSetChargeSwitch': (0x5f0444, 'ringnav_usb_charge', None),
    'config_init': (0x4e5460, 'ringnav_usb_config', 'usb_config'),
    'usb_detect': (0x4d7828, 'ringnav_usb_detect', 'usb_detect'),
    'check_usb_status': (0x4ce488, 'ringnav_usb_status', 'usb_status'),
    # Standby's resume waits at most 30 x 50 ms for the card's mount (into_standby's toolsCheckMount loop, 0x4e7d98), as
    # the Q2's device_standby does: no removed and inserted toasts on the wake. V2.3's check_cardmount_status asks for
    # the toast with a word set to 1 (CARD_TOAST), where V1.36's stores a byte.
    'check_cardmount_status': (0x4ce6f8, 'ringnav_cardmount', 'cardmount'),
    # 1.8.8's settings writer (system.c ringnav_config_write): every save on a copy that replaces config.ini by rename.
    # V2.3's toolsWriteConfig and the toolsCopyFile it ends with are V1.36's instruction for instruction (only $gp's
    # base, strings' and GOT offsets differ): /tmp/tmp.cfg, then toolsCopyFile($s5, path) at 0x5e8190 and 0x5e8324.
    'toolsWriteConfig': (0x5e7f04, 'ringnav_config_write', 'config_write'),
    # Add to Playlist and Add to My Fav (2.9): batch_add_file commits one song at a time on the UI thread, so it runs
    # under the watchdog's long count (m1plus_batch_add.c). The Q2 doesn't hook it (V1.32's 0x4f4be8).
    'batch_add_file': (0x4db048, 'ringnav_batch_add', 'batchadd'),
    # Gapless: the next track's pick and its decoder's open, V1.32's moved
    'mcl_preload': (0x5d2a9c, 'ringnav_preload', 'preload'),
    'mcl_open_preload': (0x5d27c8, 'ringnav_open_preload', 'open_preload'),
    # An embedded picture (coverflow_art.c): none from stock for an .ogg whose comment header is over OGG_TAGS_MAX, nor
    # one demo would hold whole at the PNG and JPEG thumbnailers, which are V1.39's; ffmpeg reads the track instead
    'toolsGetAlbumCover': (0x5eed2c, 'ringnav_album_cover', 'album_cover'),
    'png_thumb': (0x5e2e40, 'ringnav_png_thumb', 'png_thumb'),
    'jpeg_thumb': (0x5e1928, 'ringnav_jpeg_thumb', 'jpeg_thumb'),
    # Stock's two picture probes, before any decoder: such a folder image or online cover is no picture to it
    'toolsGetTidalPictureInfo': (0x5eef40, 'ringnav_picture_info', 'picture_info'),
    'toolsGetPictureInfo': (0x5e3100, 'ringnav_picture_probe', 'picture_probe'),
    # Stock's folder-image finder: none beside such a cover or folder image, whose place its next picture would take
    'toolsGetExternCover': (0x5ef2d0, 'ringnav_extern_cover', 'extern_cover'),
    # The Bluetooth page's list builder, rebuilt whole on every search and switch: Resume on Connect
    'btmenu_rows': (0x4a4194, 'ringnav_btrows', 'btrows'),
    'memeory_startplayer': (0x4e390c, 'ringnav_memory', 'memory'),
    'systemset_netservice_page_init': (0x4a96f0, 'ringnav_netservice', 'netservice'),
    'systemset_powermanager_page_init': (0x4aa778, 'ringnav_powermanager', 'power'),
    'standby_row': (0x4aa224, 'ringnav_m1_standby_row', 'standby_row'),
    'shutdown_row': (0x4aa0cc, 'ringnav_m1_shutdown_row', 'shutdown_row'),
    'setsavepower_time': (0x4d8134, 'ringnav_shutdown_time', None),
    'playset_playset_page_init': (0x4a16e8, 'ringnav_audioset', 'audioset'),
    'mclStartPlayer': (0x5d791c, 'ringnav_start_player', 'start_player'),
    'mcl_tidalStartPlayer': (0x5d714c, 'tidal_start', 'tidal'),
    # The 0xf1 queue's getinfo callback: a card app's song is answered in the payload (tidal.c app_track)
    'get_tidal_trackurl': (0x513ed8, 'ringnav_tidal_track', 'tidaltrack'),
    # The AirPlay receiver's artwork= name: passed on only in the form the receiver writes (coverflow_art.c)
    'airplaySetArtcoverInfo': (0x5d0f3c, 'ringnav_airplay_art', 'airplay_art'),
    # Tidal's playlist, album and favourite-tracks threads: every page, not stock's first 50 (tidal.c tidal_pages)
    'tidalPlaylistDetailThd': (0x5183ec, 'ringnav_tidal_playlist', 'tidalplaylist'),
    'tidalAlbumDetailThd': (0x519378, 'ringnav_tidal_album', 'tidalalbum'),
    'tidalColTracksThd': (0x51cd80, 'ringnav_tidal_favs', 'tidalfavs'),
    'playing_page_init': (0x53ede4, 'ringnav_playing', 'playing'),
    'bigcover_page_init': (0x52b624, 'ringnav_bigcover', 'bigcover'),
    'on_wm_keyup_fun': (0x4cdc4c, 'ringnav', 'keyup'),
    'on_wm_before_tsdown_fun': (0x4cd8a8, 'ringnav_touch', 'touch'),
    'screensaver_page_init': (0x541944, 'lockscreen_init', 'saver'),
    # The Lock screen page: its picture grid, Time show and About; V2.3 has no rows hook
    'systemset_screensaver_page_init': (0x4ac864, 'lockscreen_page', 'saverpage'),
    'loadLocalClassList': (0x4eebcc, 'ringnav_localclass', 'localclass'),
    'loadAlbumdetailList': (0x4ef160, 'ringnav_album_detail', 'detail'),
    'change_music': (0x4e411c, 'ringnav_change', 'change'),
    # Bluetooth absolute volume: V2.3 merged V1.32's mclSetLocalVol and mclSetBtVol into mclSetVol
    'mclSetVol': (0x5d6a84, 'ringnav_btvol', 'btvol'),
    # A volume change is saved once it has settled (output_volume.c). Every other key goes straight to V2.3's writer.
    'write_int_config': (0x4d7298, 'ringnav_write_config', 'write_config'),
    # Smart Wi-Fi (1.7.3): the Wi-Fi page wakes the radio before it reads wififlag, and two presses wait for the link
    'systemset_wifi_page_init': (0x4b1aac, 'ringnav_wifi_page', 'wifi_page'),
    'netservice_row': (0x4a968c, 'ringnav_netservice_row', 'netservice_row'),
    'playermore_online': (0x479cdc, 'ringnav_online_match', 'online_match'),
    # Each Bluetooth device its own level, applied as the output changes (output_volume.c, bt_volume.c)
    'mclSetOutputWay': (0x5d4d14, 'ringnav_output', 'output'),
    # The hold menu: its sortselect_dialog opens non-modal, as V1.32's init leaves it
    'dialog_sortselect_dialog_init': (0x47db48, 'qm_sortselect_init', 'sortselect'),
    # A manual Play/Pause (V2.3's playpause_quick_click, DLNA, the payload's own) is marked, so a
    # headset's automatic resume doesn't undo it: V1.32's player_play_pause, (void) -> int as V2.3's
    'play_pause_music': (0x4e47e4, 'ringnav_play_pause', 'pause'),
    'toolsFixId3ErrorCode': (0x5f05e0, 'ringnav_tag_text', 'tag_text'),
    # Combining kana in a file's shown name (toolsLoadDirectory's two calls, each on its own copy); tags go by ringnav_tag_text
    'tools_fix_kana_combining_marks': (0x5dfa9c, 'ringnav_kana', None),
    # A FLAC's ALBUM ARTIST when libtag finds no ALBUMARTIST; V2.3's (a, info, path), V1.32's
    # instruction for instruction, keeps the album artist at +0x580
    'toolsGetMusicInfo': (0x5f0828, 'ringnav_music_info', 'music_info'),
    # A song's added date: the card's creation stamp, not the access time (coverflow.c, 1.6.4). V2.3's is V1.32's
    # (access check, then stat), its three callers in the library scan's song records.
    'toolsGetFileCreateTime': (0x5e85d4, 'ringnav_file_created', 'file_created'),
    # USB mode's page, as a cable to a computer opens it, before stock unmounts the card for USB
    # storage: the card apps end first (addon_card_away). V2.3's init binds its window as V1.32's.
    'dialog_playmore_dialog_init': (0x47a2d4, 'ringnav_playermore', 'playermore'),
    'usbmode_page_init': (0x5478e4, 'ringnav_usbmode', 'usbmode'),
    # Add to Playlist (ipod-ui 4.7): each playlist_page keeps the add mode it opened with, and Now Playing's picker
    # keeps its guarded pick on the rows New Playlist rebuilds
    'playlist_rebuild': (0x54034c, 'ringnav_playlist', 'playlist'),
    # New Playlist and importPlayList's create (1.5.5): V2.3's allocator takes the first row whose id isn't its
    # index (0x4ef424), so the name-ordered list (ringnav_library_query) gives it an occupied id, and it returns
    # that id although addPlayList ignored the failed insert. The Q2's allocator reads the ids under BEGIN IMMEDIATE.
    'createPlayListItem': (0x4ef370, 'ringnav_playlist_create', None),
    # Delete Playlist (1.5.5): playlist_page's Delete button click, V2.3's own multi-select (no playlistsmore_page);
    # every ticked playlist in one transaction (m1plus_nav_playlist_delete.inc), where stock's batch_delete_file
    # (0x4e1c74) deletes each header and its entries apart and says success whatever happened.
    'playlist_delete_click': (0x53f7cc, 'ringnav_playlist_delete', None),
    # The extra time zones (1.2.9, 1.5.0; CALL_SITES TIMEZONES): every saved index's TZ, and Time zone's rows, each
    # the offset in effect now, west to east. V2.3's timezone_listitem_layout is only the zone rows' (i from TZ_ROW).
    'select_timezone': (0x4d7424, 'ringnav_timezone', 'timezone'),
    'timezone_listitem_layout': (0x4a2c28, 'ringnav_timezone_row', 'timezone_row'),
    # Scan Folders (1.7.6, 1.8.8; scan_folders.c): a tap on a folder with no folders inside ticks it, and the ticks last
    # from folder to folder until a scan. V2.3's page is V1.36's: specfolder_enter and specfolder_back start the batch
    # record again (select_recordinit), its Scan button (on_startscan_onclick) scans the listed folder's ticks, and
    # set_allchoice_btn reads all_selectflag (g_allselect_flag) once the enter or back returns.
    'specfolder_click': (0x4ace28, 'ringnav_specfolder_click', 'specfolder_click'),
    'specfolder_enter': (0x4dcbf0, 'ringnav_specfolder_enter', 'specfolder_enter'),
    'specfolder_back': (0x4dcf58, 'ringnav_specfolder_back', 'specfolder_back'),
    'on_startscan_onclick': (0x4ad458, 'ringnav_specfolder_scan', 'specfolder_scan'),
    # Every scrolling label's start (1.7.0): its hold and pace (m1plus_nav_marquee.inc ringnav_hscroll_start)
    'hscroll_label_start': (0x60d848, 'ringnav_hscroll_start', 'hscroll_start'),
    # Text and pictures (raster.c): glyph lookup and ink, and pictures that need blending
    'glyph_cache_lookup': (0x6a8404, 'ringnav_glyph_lookup', None),
    'lcd_mem_draw_glyph': (0x69dab8, 'ringnav_draw_glyph', 'draw_glyph'),
    'blend_image_bgra8888_rgba8888': (0x6bd7f4, 'ringnav_blend', 'blend_rgba'),
    'blend_image_bgra8888_bgra8888': (0x6ba414, 'ringnav_blend', 'blend_bgra'),
}

def m1plus_symbols(syms, symbol_table):
    """Resolve V1.32 names against the V2.1 demo: aliases (size-checked), then stubs.

    Returns syms with the aliases applied and the [(name, size)] that get m1stub_ storage. Private
    V1.32 routines are never merged: their addresses are V1.32 code."""
    syms = dict(syms)
    def size(name):
        found = re.search(rf'\b(\d+)\s+OBJECT\s+GLOBAL\s+DEFAULT\s+\d+\s+{re.escape(name)}$', symbol_table, re.M)
        return int(found.group(1)) if found else None
    for k, v in M1PLUS_FUNCTION_ALIASES.items():
        if v in syms: syms[k] = syms[v]
    syms.update(M1PLUS_PRIVATE_FUNCTIONS)
    stubs = []
    for name in GLOBALS + M1PLUS_GLOBALS:  # payload reads one byte: little-endian, a 4-byte flag's low byte
        alias = M1PLUS_GLOBAL_ALIASES.get(name, name)
        if name in M1PLUS_RAW_GLOBALS:
            syms[name] = M1PLUS_RAW_GLOBALS[name]
            continue
        check(name not in M1PLUS_GLOBALS or size(alias) is not None, f'{name}: no {alias} in V2.3')
        if size(alias) is None:
            stubs.append((name, 1))
            continue
        check(size(alias) in (1, 4), f'{name}: {alias} is not a byte or word global')
        syms[name] = syms[alias]
    for name, want in CONTEXT_DATA.items():
        alias = M1PLUS_CONTEXT_ALIASES.get(name, name)
        if size(alias) is None:
            stubs.append((name, want))
            continue
        check(size(alias) == want, f'{name}: {alias} context data size mismatch')
        syms[name] = syms[alias]
    for name, want in M1PLUS_CONTEXT_DATA.items():
        check(size(name) == want, f'{name}: no {want}-byte {name} in V2.3')
    return syms, stubs

def m1plus_names(sq, out):
    """Every stock widget, image and style the M1 Plus payload names (patch/offsets.inc VIEW_, ICON_,
    STYLE_, ROW_ and ABOUT_, as it compiles them) is in V2.3's rootfs: a V1.32 name there finds
    nothing, and a missing style draws AWTK's light default."""
    from ipod import decode, walk, style_props
    defines = dict(re.findall(r'^#define ((?:VIEW|ICON|STYLE|ROW|ABOUT)_\w+) "([^"]+)"$',
                              run('clang', '-E', '-dM', '-DM1PLUS=1', '-x', 'c', ROOT/'patch/offsets.inc'), re.M))
    check(defines, 'No M1 Plus asset names in patch/offsets.inc')
    tree = out/'v21-assets'
    run('unsquashfs', '-q', '-no-xattrs', '-f', '-d', tree, sq, 'release/assets/default/raw/ui',
        'release/assets/default/raw/styles/default.bin', 'release/assets/default/raw/styles/home_page.bin',
        'release/assets/default/raw/styles/playing_page.bin',
        'release/assets/default/raw/images/xx')
    raw = tree/'release/assets/default/raw'
    widgets = {n[2].get('name') for p in raw.glob('ui/**/*.bin') for n in walk(decode(p.read_bytes()))}
    # Home's cards and Now Playing's heart are styled from their pages' own files, which those pages'
    # widgets use.
    styles = {s for f in ('default', 'home_page', 'playing_page') for _, s, *_ in style_props((raw/f'styles/{f}.bin').read_bytes())}
    images = {p.stem for p in raw.glob('images/xx/*')}
    for key, value in sorted(defines.items()):
        kind = ('image', images) if key.startswith('ICON_') or key == 'ROW_CHEVRON' else \
               ('style', styles) if key.startswith('STYLE_') or key.endswith('_STYLE') else ('widget', widgets)
        check(value in kind[1], f'{key}: no {kind[0]} named {value!r} in V2.3')
    import shutil
    shutil.rmtree(tree)

def pic_gp(image, address):
    """The GOT base a PIC entry (lui $gp; addiu $gp; addu $gp, $t9) computes, else None."""
    lui, addiu, addu = struct.unpack_from('<III', image, fileoff(image, address))
    if lui >> 16 != 0x3c1c or addiu >> 16 != 0x279c or addu != 0x0399e021: return None
    low = addiu & 65535
    return ((lui & 65535) << 16) + (low if low < 32768 else low - 65536) + address

def m1plus_inc(name):
    """An integer #define of patch/offsets.inc as the M1 Plus payload compiles it."""
    found = re.search(rf'^#define {name} (0x[0-9a-f]+|\d+)$', run('clang', '-E', '-dM', '-DM1PLUS=1', '-x', 'c',
                                                              ROOT/'patch/offsets.inc'), re.M)
    found = need(found, f'{name}: not defined for M1 Plus')
    return int(found.group(1), 0)

def stub_asm(stubs):
    """Zeroed .scratch storage for the stubbed globals (link.ld maps .scratch R/W, zero-filled)."""
    asm = ['.section .scratch,"aw",@nobits', '.balign 8']
    for name, size in stubs:
        asm += [f'.globl {M1PLUS_STUB}{name}', f'{M1PLUS_STUB}{name}:', f'.space {(size + 7) & ~7}']
    return '\n'.join(asm) + '\n'

# hciplayer: the PEQ, ReplayGain and MP3 seek patch (tools/peq.py) at V2.3's addresses, each found in V2.3's
# binary; peq.py's constants are V1.32's.
M1PLUS_PLAYER_SHA = '1091fcd76eea50e038fff1883790159677b6220dac25fa41725763618acf6a40'
PLAYER_PROFILE: dict[str, Any] = {  # heterogeneous audited words, word groups and identity bytes
    'desc': 0x895058,
    'desc_bytes': '0c5089000c7588009c4d890098db88000100000044064500',
    'open_slot': 0x89506c,
    'vbr_scan': 0x4904cc,
    # mpctx's three loads fed only the gate and fault with no sh_audio (Q2 0x42cec0, docs/internals.md#music-info-between-songs)
    'eq_rate_gates': ((0x42cf20, 0x8c42b030, 0), (0x42cf24, 0x8c42002c, 0), (0x42cf28, 0x8c42003c, 0),
                      (0x42cf30, 0x10400098, 0),
                      (0x42fde4, 0x1440003b, 0x10000000 | 0x1440003b & 0xffff)),  # bnez $v0 to the insert (0x42fed4) -> b
    # peq.py's MEDIA_INFO_NULL: get-music-info's NULL sh_audio branch answers as with no stream (the block is V1.32's
    # 0x42c010 less 0x9c; the reply at 0x42c4bc sends "{media-info\no-playing-status}", 0x887bc0)
    'media_info_null': ((0x42c0c8, 0x10600008, 0x106000fc),   # beqz $v1, 0x42c0ec -> 0x42c4bc (Q2 0x42c068)
                        (0x42c5e8, 0x8fa21b20, 0x1060ffb4)),  # lw $v0 (dead) -> beqz $v1, 0x42c4bc (Q2 0x42c588)
    # peq.py's FLAC_META_EOF: demux_audio_open's FLAC metadata walk ends on a length read past the file's end (V1.32's
    # walk less 0x540; 0x4915d4 follows the last block's branch, as V1.32's 0x490c44)
    'flac_meta_eof': ((0x491530, 0x06000163, 0x06000028),   # bltz $s0, 0x491ac0 -> 0x4915d4 (Q2 0x490d20)
                      (0x493334, 0x1000f9e2, 0x1000f8a7)),  # b 0x491ac0 -> b 0x4915d4 (Q2 0x492b24)
    'seek_slot': 0x8a100c,
    'stock_seek': 0x48db3c,
    'id3_calls': (0x48fd44, 0x492ef8, 0x493984),
    'stock_id3': 0x48c630,
    'written_audio_pts': 0x44693c,
    # the length in whole seconds, Q2 0xb10e84: get-music-info's third field (0x42bfbc), stored at 0x421e64; 0xb12078
    # next to it is the bitrate, its first field
    'length_addr': 0xb12084,
    # the skip and stop flags, Q2 0xb10e6c and 0xb10e70: the idle loop clears both at 0x42d864 (Q2 0x42da10),
    # set-nexturl sets the first at 0x42d400 (Q2 0x42d380)
    'next_flag': 0xb1206c,
    'stop_flag': 0xb12070,
    'seeked': 0xb11f60,  # seek's own mark (0x42b0a4), which stock never reads; V1.39's less 0x240
    'av_dict_set': 0x6eb874,
    'av_dict_free': 0x6ebd2c,
    'rg_export': 0x539894,
    'hr_mp3_seek': 0xb26458,
    # peq.py's PROBE_STOP: the ISO check's failure store of the stop code (0xb12074)
    'probe_stop': ((0x479130, 0xac642074, 'probe_stop_iso'),),  # sw $a0, 0x2074($v1)
    # peq.py's STOP_STORES: V2.3's DSF and DFF checks are V1.39's, each storing the stop twice mid-function
    'stop_stores': ((0x47cb9c, 0xac432074, 'stop_dsf'), (0x47d35c, 0xac432074, 'stop_dsf'),     # sw $v1, 0x2074($v0)
                    (0x47b4ac, 0xac432074, 'stop_dff'), (0x47b7f8, 0xac432074, 'stop_dff')),
    # peq.py's STOP_SITES, STOP_NOPS and STOP_FILL: the ISO TOC's, the AAC scan's and the ASF open's stores (lui $v0, 0xb1)
    'stop_sites': ((0x479060, 0x3c0200b1, 'stop_iso'), (0x480b14, 0x3c0200b1, 'stop_aac'), (0x483034, 0x3c0200b1, 'stop_asf')),
    'stop_nops': ((0x479070, 0x3c0200b1, 0), (0x480b20, 0x3c0200b1, 0), (0x483040, 0x3c0200b1, 0)),
    'stop_fill': (0x46c6a4, 0xac432074, 'stop_fill'),  # sw $v1, 0x2074($v0)
    # peq.py's FORCED_EOF and EXIT_HOLD: V2.3's sites are V1.39's ({player-status\exit} at 0x889b54)
    'forced_eof': (0x42331c, 0xac850014, 'forced_eof'),  # sw $a1, 0x14($a0)
    'exit_hold': (0x422734, 0x3c040089, 'exit_hold'),  # lui $a0, 0x89
    # peq.py's PRELOAD_*: the preload thread and the cold path's clear, at V1.39's addresses
    'preload_publish': (0x42bb78, 0xac441fe8, 'preload_publish'),  # sw $a0, 0x1fe8($v0)
    'preload_failed': (0x42bc04, 0x00001025, 'preload_failed'),    # move $v0, $zero
    'preload_fail_stores': ((0x42bbe0, 0xac431fe8, 0), (0x42bc4c, 0xac431fe8, 0), (0x42bc74, 0xac431fe8, 0)),  # sw $v1, 0x1fe8($v0)
    'cold_clear': (0x421a9c, 0xac601fe8, 'cold_clear'),            # sw $zero, 0x1fe8($v1)
    'preload_close': ((0x42c2c4, 0x24030002, 'preload_close'), (0x42c9f4, 0x24030002, 'preload_stop')),  # li $v1, 2
    # The M1's: a closed preload is freed when the next one starts (cold_clear frees it at a cold start), and the swap
    # empties the context it copied
    'preload_spawn': (0x423634, 0x0c2b72c0, 'preload_spawn'),      # jal 0xadcb00, pthread_create's PLT stub
    'preload_taken': (0x4222e0, 0xac401fe8, 'preload_taken'),      # sw $zero, 0x1fe8($v0)
    # peq.py's FLAC_GATE (the decoder less 0x5a0), SEEK_NOSYNC and SEEK_WORDS (demux_audio_seek less 0x540); the
    # branches' sites and targets move together, so their words are V1.32's
    'flac_gate': (0x5b8ef4, 0x1000fd74, 'flac_gate'),     # b 0x5b84c8
    # The FLAC probe and HTTP reads in V2.3 are 0x220 before V1.39's, and the retry loop 0x21c before.
    'seek_packet': (0x48c1c0, 0x3406fff8, 'seek_packet'),
    'seek_packet_ret': 0x48c1c8, 'seek_packet_bad': 0x48c2ac,
    'stream_hooks': ((0x4c2350, 0x0c2b73bc, 'hci_stream_header'), (0x4c2964, 0x0c2b7084, 'hci_stream_wait'),
                     (0x4a60d4, 0x8e42b030, 'hci_stream_end')),
    'stream_words': ((0x4a60d8, 0x8c420014, 0x8e040018), (0x4a613c, 0x1622ffe6, 0x1622ffe5)),
    'seek_nosync': (0x48df7c, 0x8fa20030, 'seek_nosync'), # lw $v0, 0x30($sp)
    'seek_words': ((0x48df80, 0x00822023, 0), (0x48dda8, 0x03c0a825, 0), (0x48ddac, 0x02e08825, 0),
                   (0x48e670, 0x1440fdcd, 0x14400003), (0x48e19c, 0x188002d5, 0)),
    # The addresses those hooks read, as peq_player.c's macros (PLAYER_MACROS); pinned by player_words
    'mpctx': 0xafb030,
    'player_globals': 0xb10000,
    'stop_code': 0xb12074,
    'dsd_file': 0xb1205c,
    'audio_demuxer': 0x8a0fe0,  # demux_audio's desc: its seek slot is seek_slot
    'probe_loop_ra': 0x486334,
    'probe_open_ra': 0x486380,
    'preload_state': 0xb11fe8,
    'preload_free': 0x42aa0c,
    'preload_ctx': 0xafad90,
    'preload_publish_ret': 0x42bb7c,
    'preload_close_ret': 0x42c2cc,
    'preload_stop_ret': 0x42c9fc,
    'flac_target': 0xb26450,
    'flac_pass_ret': 0x5b7be8,
    'flac_epilogue_ret': 0x5b8258,
    'seek_nosync_ret': 0x48df84,
    # peq.py's MP3_* (patch/mp3_gapless.c): demux_audio_open's malloc(16) of its private state, filter_n_bytes' af_play
    # call, ad_libmad read_frame's demux_read_data call (V1.32's less 0x540, 0x540 and 0x580), and the audio
    # demuxer's fill and close slots (audio_demuxer + 0x20, + 0x28)
    'mp3_alloc': (0x490520, 0x0c2b70f8, 'mp3_private_alloc'),  # jal 0xadc3e0, malloc's PLT stub
    'mp3_filter': (0x480270, 0x0c11361c, 'mp3_filter_entry'),  # jal af_play
    'mp3_read': (0x4b35bc, 0x0c121567, 'mp3_read'),            # jal demux_read_data
    'mp3_fill': (0x8a1000, 0x48cb14, 'mp3_fill'),
    'mp3_close': (0x8a1008, 0x48c174, 'mp3_close'),
    # peq.py's LAVF_PRIV and MOV_EDITS (patch/lavf_gapless.c): lavf_check_file's calloc of lavf_priv_t (V1.32's less
    # 0x540), and mov_read_trak's av_freep(&sc->elst_data) (FFmpeg's less 0x5a0)
    'lavf_priv': (0x4afb7c, 0x24040c38, 0x24040c58),  # addiu $a0, $zero, 0xc38 -> 0xc58
    'mov_edits': (0x517a28, 0x0c1bd492, 0),           # jal 0x6f5248, av_freep
    # The addresses those two read, as their macros (PLAYER_MACROS)
    'af_play': 0x44d870,
    'demux_read_data': 0x48559c,
    'stock_mp3_fill': 0x48cb14,
    'stock_mp3_close': 0x48c174,
    'mp3_seek_fill': 0xb26454,  # stock's fill-after-seek flag, V1.32's 0xb152b4
    'lavf_pref_desc': 0x8a5d0c,
    'lavf_desc': 0x8a5d40,
    'mov_format': 0xafd230,
    'ogg_format': 0xafd450,
    'av_dict_get': 0x6eb738,
    'ds_get_next_pts': 0x486838,
    # peq.py's PAUSE_WAIT, CMD_DONE and IDLE_WAIT (patch/peq_player.c's hci_*): the paused loop's usec_sleep(20000), the
    # command thread's handler call (its $a0 set in its own delay slot) and the stopped loop's usleep(10000): V1.39's
    # code, the pause wait 0x28 past V1.39's. The stopped loop sets the command thread's heartbeat (0xb12068), as V1.39's
    'pause_wait': (0x430290, 0x0c129580, 'hci_pause_wait'),  # jal 0x4a5600, usec_sleep
    'cmd_done': (0x42d824, 0x0c10afa0, 'hci_command'),       # jal cmd_handler
    'idle_wait': (0x42da28, 0x0c2b712c, 'hci_idle_wait'),    # jal 0xadc4b0, usleep's PLT stub
    'play_flag': 0xb12034,    # V1.32's 0xb10e34: the idle loop waits on it, the handler sets it
    'cmd_handler': 0x42be80,  # V1.32's 0x42be20
    # peq.py's DAC_RELEASE (the wired outputs' release wait): init's end jal ioctl (its DAC_MUTE 0 after the sw $zero to
    # the mute flag), seek's jal to the DAC helper, resume's jal snd_pcm_pause and play's jal snd_pcm_writei (V1.32's
    # 0x439574, 0x42b1a4, 0x438bbc, 0x43b8d4)
    'dac_release': ((0x439210, 0x0c2b7430, 'dac_ioctl'), (0x42b1c4, 0x0c10ede9, 'dac_unmute'),
                    (0x43887c, 0x0c2b7074, 'dac_resume'), (0x43b4ac, 0x0c2b71c8, 'ao_write')),
    # peq.py's AO_INIT_SLOT and AO_UNINIT_SLOT: ao_alsa's descriptor (0x8908f4, V1.32's 0x88f758), init and uninit
    'ao_init_slot': (0x8908fc, 0x4389e8, 'ao_init'),
    'ao_uninit_slot': (0x890900, 0x4386ec, 'ao_uninit'),
    # peq.py's USB_BUFFER: hw:2,0's and hw:1,0's blocks, each the bne's delay slot after lui/ori 100000 (V1.39's
    # 0x4397ac and 0x439a90)
    'usb_buffer': ((0x4397dc, 0xafc2017c, 0),    # sw $v0, 0x17c($fp) -> nop (hw:2,0)
                   (0x439ac0, 0xafc3017c, 0)),   # sw $v1, 0x17c($fp) -> nop (hw:1,0)
    # peq.py's MIXER_VOLUME and MIXER_WORDS: mixer_setvolume is V1.39's, but for the first word's saved-level offset
    'mixer_volume': (0x428828, 0x45010003, 'mixer_volume'),  # bc1t
    'mixer_words': ((0x428820, 0xc460755c, 0x00402025),   # move $a0, $v0
                    (0x428824, 0x4600a032, 0x27a50038),   # addiu $a1, $sp, 0x38
                    (0x42882c, 0x4600b132, 0x27a60018),   # addiu $a2, $sp, 0x18 (delay slot)
                    (0x428830, 0x4504004d, 0x10400026),   # beqz $v0, 0x4288cc (delay slot already nop)
                    (0x428838, 0x8c500004, 0x10000064),   # b 0x4289cc
                    (0x42883c, 0x12000023, 0)),
    # peq.py's VOLUME_FLOAT, PCM16 and PCM16_SCALE: V1.39's words 0x30 on, lrintf at V2.3's PLT stub
    'volume_float': (0x45ca54, 0x10600009, 0x10000009),   # beqz $v1, 0x45ca7c -> b
    'pcm16': (0x4521d0, 0x0c2b720c, 's16'),               # jal lrintf
    'pcm16_scale': (0x4521d4, 0x46146302, 0),             # mul.s $f12, $f12, $f20
    # The addresses mixer_volume reads, as its macros (PLAYER_MACROS): the af_info descriptors V1.39's less 0x220
    'af_volume': 0x899740, 'af_format': 0x895280, 'af_dummy': 0x894f80, 'af_remove': 0x44c634,
    'volume_curve': 0xafad04,  # 20.0f
    # peq.py's RS_OPEN_SLOT: lavcresample's af_info (0x8a58e0, V1.32's 0x8a4540), its open at + 0x14; rs_open sets the
    # instance's play and uninit to rs_play and rs_uninit, which call stock's (the addresses open stores) and swr_free
    'rs_open_slot': (0x8a58f4, 0x4ad3f0, 'rs_open'),
    'stock_rs_open': 0x4ad3f0, 'stock_rs_play': 0x4ad48c, 'stock_rs_uninit': 0x4ad664, 'swr_free': 0x41e330,
    'swr_init': 0x41e38c,  # V1.39's, the routine after swr_free and swr_close
    # The addresses the output hooks read, as their macros (PLAYER_MACROS): V1.39's less 0x240, as V2.3's RW segment
    'output_way': 0xb12054,   # V1.32's 0xb10e54 (V2.1's stop flag there)
    'alsa_pcm': 0xb22740,     # V1.32's 0xb115a8
    'ao_bytes': 0xb22730,     # V1.32's 0xb11598
    'dac_fd': 0xb22724,       # V1.32's 0xb1158c
    'dac_muted': 0xb12714,    # V1.32's 0xb11584
    'keep_gapless': 0xb12058, # V1.32's 0xb10e58 (V2.1's stop code there)
    'dac_helper': 0x43b7a4,   # V1.32's 0x43b280
    'stock_ao_init': 0x4389e8, 'stock_ao_uninit': 0x4386ec, 'ao_get_space': 0x4381bc,
    'ao_rate': 0xafb3a0, 'ao_channels': 0xafb3a4, 'ao_format': 0xafb3a8, 'ao_outburst': 0xafb3b0, 'ao_buffersize': 0xafb3b4,
    'prev_format': 0xafb364, 'prev_rate': 0xafb368, 'prev_channels': 0xafb36c,
    'mqa_mode': 0xb11e5c, 'mqa_width': 0xb11d74, 'seek_pending': 0xb11e40,
    # the PLT stubs, checked by their JUMP_SLOT symbols
    'plt': {'snd_pcm_state': 0xadcb70, 'snd_pcm_status': 0xadc0a0, 'snd_pcm_status_get_avail': 0xadccc0,
            'snd_pcm_drain': 0xadcba0, 'snd_pcm_drop': 0xadc440, 'snd_pcm_writei': 0xadc720, 'snd_pcm_pause': 0xadc1d0,
            'snd_pcm_prepare': 0xadc7b0, 'ioctl': 0xadd0c0, 'pthread_create': 0xadcb00},
    # Stock words that pin them (address, word[, the key whose address's low half the word's immediate is]):
    # patch_player checks each
    'player_words': ((0x423314, 0x8ea4b030, 'mpctx'),  # forced EOF's lw $a0, -0x4fd0($s5): mpctx, $s5 0xb00000
                     (0x4091a4, 0xaca4205c, 'dsd_file'),  # sw $a0, 0x205c($a1): the DSD flag
                     (0x4862c4, 0x8e422070, 'stop_flag'),  # the probe loop's lw $v0, 0x2070($s2): the stop flag, through $18
                     (0x48632c, 0x0320f809), (0x486334, 0x1440ffcd),  # jalr $t9; the unsafe pass's return: bnez $v0
                     (0x486378, 0x0320f809), (0x486380, 0x1040ffa3),  # jalr $t9; the open's return: beqz $v0
                     (0x42aa0c, 0x27bdffd8),  # the context free's addiu $sp, -0x28
                     (0x42aa14, 0x3c1000b0), (0x42aa20, 0x2610ad90, 'preload_ctx'),  # its lui, addiu $s0: the context
                     (0x422284, 0x3c0200b0), (0x422288, 0x2442ad90, 'preload_ctx'),  # the swap's
                     (0x42aa84, 0x8e040028), (0x42aa98, 0xae000028),  # the free reads and clears + 0x28, the demuxer
                     (0x42bad0, 0xae020028), (0x42bc94, 0xae000028),  # the thread's open sets it, its failure exit clears it
                     (0x42bb7c, 0x3c0200b1),  # after the publish: lui $v0, 0xb1
                     (0x42c2c8, 0x8c441fe8, 'preload_state'), (0x42c2cc, 0x1483ff4f),  # mcl-closegapless: lw $a0, 0x1fe8($v0); bne $a0, $v1
                     (0x42c9f8, 0x8c441fe8, 'preload_state'), (0x42c9fc, 0x14830002),  # the direct stop's: the same
                     (0x5b7bd8, 0xc4416450, 'flac_target'),  # the gate's lwc1 $f1, 0x6450($v0): the seek's target
                     (0x5b7be0, 0x450104c4), (0x5b7be8, 0x8e02000c),  # bc1t to the gate's failure; the pass: lw $v0, 0xc($s0)
                     (0x5b8258, 0x02801025),  # the decoder's epilogue: move $v0, $s4
                     (0x48df84, 0x000417c3),  # after the scan's subtraction: sra $v0, $a0, 31
                     (0xadc3e4, 0x8df9a954),  # malloc's PLT stub: lw $t9, -0x56ac($t7), its GOT slot 0xafa954
                     (0x48cd48, 0x8c426454, 'mp3_seek_fill'), (0x48cd60, 0xac406454, 'mp3_seek_fill'),  # the fill reads and clears the seek flag
                     (0x48e184, 0xac446454, 'mp3_seek_fill'),  # the seek sets it
                     (0x4afc3c, 0x0c1badce),  # lavf_check_file's jal av_dict_get (V1.32's 0x4aeb0c)
                     (0x493d24, 0x0c121a0e),  # jal ds_get_next_pts (V1.32's 0x493394)
                     (0x42da10, 0x8e222034, 'play_flag'), (0x42da4c, 0x8e222034, 'play_flag'),  # the idle loop's lw $v0, 0x2034($s1)
                     (0x42d3dc, 0xaca62034, 'play_flag'), (0x42d618, 0xaca62034, 'play_flag'),  # the handler's two sw $a2, 0x2034($a1)
                     (0x430074, 0x8e02b030, 'mpctx'), (0x43007c, 0x8c450004),  # the pause loop's mpctx, then its state (MPCTX_STATE)
                     (0x430294, 0x24044e20),  # the pause wait's slot: a0 = 20000, which hci_pause_wait ignores
                     (0x42d820, 0x00000000), (0x42d828, 0x27a40020),  # the blez's slot; the handler's buffer in its own slot
                     (0x438cd8, 0x8e822054, 'output_way'), (0x438d14, 0x8e822054, 'output_way'),  # init's lw $v0, 0x2054($s4)
                     (0x438d50, 0x8ea42740, 'alsa_pcm'), (0x438208, 0x8c442740, 'alsa_pcm'),  # init's and get_space's lw $a0, 0x2740: the PCM
                     (0x439458, 0xae022730, 'ao_bytes'), (0x438248, 0x8c632730, 'ao_bytes'),  # init's sw $v0, 0x2730($s0): bytes a frame; get_space's lw
                     (0x438d00, 0x8c422058, 'keep_gapless'), (0x4395d0, 0x8c422058, 'keep_gapless'),  # init's lw $v0, 0x2058($v0): Gapless kept
                     (0x438d38, 0x8c642724, 'dac_fd'), (0x43b7ac, 0x8c642724, 'dac_fd'),  # init's and the DAC helper's lw $a0, 0x2724($v1): the fd
                     (0x439204, 0xae002714, 'dac_muted'), (0x438de0, 0x8e122714, 'dac_muted'),  # sw $zero, 0x2714($s0) before init's unmute; the mute flag
                     (0x4399fc, 0xaee2b3a0, 'ao_rate'), (0x439788, 0x8c63b364, 'prev_format'),  # ao_data's rate store; the triple's lw -0x4c9c
                     (0x43b42c, 0x8c42b3b0, 'ao_outburst'),  # play's lw -0x4c50: ao_data's outburst
                     (0x4397d0, 0x3c020001), (0x4397d4, 0x344286a0),  # USB's 100000 us, stored in usb_buffer's slots
                     (0x439ab4, 0x3c030001), (0x439ab8, 0x346386a0),
                     (0x439450, 0x27c6017c), (0x43945c, 0x0c2b73b0),  # &0x17c($fp) to set_buffer_time_near (0xadcec0)
                     (0x890908, 0x4381bc),  # the descriptor's get_space
                     (0x428834, 0x00000000), (0x428920, 0x1440ffbf),  # mixer_volume's branch slot; the filter walk's bnez to 0x428820
                     (0x4288cc, 0xae20000c), (0x4289cc, 0x3c020088),  # its two ways on: done; the dB conversion
                     (0x428a44, 0xc442ad04, 'volume_curve'),  # the conversion's lwc1 $f2, -0x52fc($v0)
                     (0x4ad3f4, 0x24050048),  # lavcresample's open: calloc(1, 0x48), the lavc_resample peq_player.c asserts
                     (0x4ad430, 0x2463d664), (0x4ad438, 0xae030008),  # addiu $v1, -0x299c: uninit, stored at af + 8
                     (0x4ad440, 0x2463d48c), (0x4ad44c, 0xae03000c),  # addiu $v1, -0x2b74: play, stored at af + 0xc
                     (0x42b09c, 0xafb20020), (0x42b0a4, 0xac431f60, 'seeked'),  # seek's sw $v1, 0x1f60($v0)
                     (0x41e384, 0x0810788b), (0x41e38c, 0x27bdf798),  # swr_close's jump; swr_init's frame
                     (0x4ad6a0, 0x0c1078cc))  # uninit's jal swr_free
}
# peq_player.c's address macros (V1.32's values by default) and the PLAYER_PROFILE keys the M1 sets them from.
# patch_player checks that the code it links reads no other (player_coverage).
PLAYER_MACROS = (
    ('WRITTEN_AUDIO_PTS', 'written_audio_pts'), ('LENGTH_ADDR', 'length_addr'), ('STOCK_ID3_ADDR', 'stock_id3'),
    ('AV_DICT_SET_ADDR', 'av_dict_set'), ('AV_DICT_FREE_ADDR', 'av_dict_free'), ('RG_EXPORT_ADDR', 'rg_export'),
    ('STOCK_SEEK_ADDR', 'stock_seek'), ('HR_MP3_SEEK_ADDR', 'hr_mp3_seek'),
    ('NEXT_FLAG_ADDR', 'next_flag'), ('STOP_FLAG_ADDR', 'stop_flag'),
    ('MPCTX_ADDR', 'mpctx'), ('PLAYER_GLOBALS', 'player_globals'), ('STOP_CODE_ADDR', 'stop_code'),
    ('DSD_FILE_ADDR', 'dsd_file'), ('AUDIO_DEMUXER', 'audio_demuxer'),
    ('PROBE_LOOP_RA', 'probe_loop_ra'), ('PROBE_OPEN_RA', 'probe_open_ra'),
    ('PRELOAD_STATE_ADDR', 'preload_state'), ('PRELOAD_FREE_ADDR', 'preload_free'),
    ('PRELOAD_CTX_ADDR', 'preload_ctx'),
    ('PRELOAD_PUBLISH_RET', 'preload_publish_ret'), ('PRELOAD_CLOSE_RET', 'preload_close_ret'),
    ('PRELOAD_STOP_RET', 'preload_stop_ret'), ('FLAC_TARGET_ADDR', 'flac_target'), ('FLAC_PASS_RET', 'flac_pass_ret'),
    ('SEEK_PACKET_RET', 'seek_packet_ret'), ('SEEK_PACKET_BAD', 'seek_packet_bad'),
    ('FLAC_EPILOGUE_RET', 'flac_epilogue_ret'), ('SEEK_NOSYNC_RET', 'seek_nosync_ret'),
    ('STOCK_AF_PLAY_ADDR', 'af_play'), ('DEMUX_READ_DATA_ADDR', 'demux_read_data'),
    ('STOCK_MP3_FILL_ADDR', 'stock_mp3_fill'), ('STOCK_MP3_CLOSE_ADDR', 'stock_mp3_close'),
    ('MP3_SEEK_FILL_ADDR', 'mp3_seek_fill'), ('LAVF_PREF_DESC', 'lavf_pref_desc'), ('LAVF_DESC', 'lavf_desc'),
    ('MOV_FORMAT_ADDR', 'mov_format'), ('OGG_FORMAT_ADDR', 'ogg_format'), ('AV_DICT_GET_ADDR', 'av_dict_get'),
    ('DS_GET_NEXT_PTS_ADDR', 'ds_get_next_pts'), ('PLAY_FLAG', 'play_flag'), ('STOCK_CMD_HANDLER_ADDR', 'cmd_handler'),
    ('OUTPUT_WAY_ADDR', 'output_way'), ('ALSA_PCM_ADDR', 'alsa_pcm'), ('AO_BYTES_ADDR', 'ao_bytes'), ('DAC_FD_ADDR', 'dac_fd'),
    ('DAC_MUTED_ADDR', 'dac_muted'), ('KEEP_GAPLESS_ADDR', 'keep_gapless'), ('DAC_HELPER_ADDR', 'dac_helper'),
    ('STOCK_AO_INIT_ADDR', 'stock_ao_init'), ('STOCK_AO_UNINIT_ADDR', 'stock_ao_uninit'), ('STOCK_GET_SPACE_ADDR', 'ao_get_space'),
    ('AO_RATE_ADDR', 'ao_rate'), ('AO_CHANNELS_ADDR', 'ao_channels'), ('AO_FORMAT_ADDR', 'ao_format'),
    ('AO_OUTBURST_ADDR', 'ao_outburst'), ('AO_BUFFERSIZE_ADDR', 'ao_buffersize'), ('PREV_FORMAT_ADDR', 'prev_format'),
    ('PREV_RATE_ADDR', 'prev_rate'), ('PREV_CHANNELS_ADDR', 'prev_channels'), ('MQA_MODE_ADDR', 'mqa_mode'),
    ('MQA_WIDTH_ADDR', 'mqa_width'), ('SEEK_PENDING_ADDR', 'seek_pending'),
    ('STOCK_RS_OPEN_ADDR', 'stock_rs_open'), ('STOCK_RS_PLAY_ADDR', 'stock_rs_play'),
    ('STOCK_RS_UNINIT_ADDR', 'stock_rs_uninit'), ('SWR_FREE_ADDR', 'swr_free'), ('SWR_INIT_ADDR', 'swr_init'),
    ('SEEKED_ADDR', 'seeked'),
    ('AF_VOLUME_ADDR', 'af_volume'), ('AF_FORMAT_ADDR', 'af_format'), ('AF_DUMMY_ADDR', 'af_dummy'),
    ('AF_REMOVE_ADDR', 'af_remove'), ('VOLUME_CURVE_ADDR', 'volume_curve'))
# peq_player.c's PLT stub macros and the symbols PLAYER_PROFILE['plt'] holds them by
PLAYER_PLT_MACROS = (('PCM_STATE_ADDR', 'snd_pcm_state'), ('PCM_STATUS_ADDR', 'snd_pcm_status'),
                     ('PCM_STATUS_AVAIL_ADDR', 'snd_pcm_status_get_avail'), ('PCM_DRAIN_ADDR', 'snd_pcm_drain'),
                     ('PCM_DROP_ADDR', 'snd_pcm_drop'), ('PCM_WRITEI_ADDR', 'snd_pcm_writei'), ('PCM_PAUSE_ADDR', 'snd_pcm_pause'),
                     ('PCM_PREPARE_ADDR', 'snd_pcm_prepare'), ('PTHREAD_CREATE_ADDR', 'pthread_create'))
# build.py's APP_URL_CALLS and V2.3's own Tidal player's data, at V2.3's symbols: m1plus_tidal.h's eight routines,
# player_set_coverinfo by its V2.3 name, and patch/m1plus_offsets.inc's addresses.
APP_URL_CALLS_M1PLUS = {'mclSetPause': 0x5d4fc8, 'tidal_playurl': 0x5d40e4, 'curl_stop_httpget': 0x4e93d8,
                        'toolsFreeStSongInfo': 0x5eaaa0, 'setparsecover_info': 0x4df420,
                        'tidalCheckIsUserFavorites': 0x51da34, 'mclGetCacheBuffer': 0x5d69a8,
                        'tidalDownloadImage': 0x518114}
TIDAL_DATA_M1PLUS = {'playurl_id': 'PLAYURL_ID', 'onlinewait': 'ONLINEWAIT', 'autochange_refresh': 'AUTOCHANGE_REFRESH'}

# libc/libcstl imports only the M1 payload uses, placed after peq.py's deque_pop_back.
M1PLUS_LIBC = {
    # V2.3 imports no deque_pop_back; navigation.c erases the last element through these and peq.py's iterators
    'deque_erase': ('row_it', 'void *, row_it'), 'iterator_equal': ('int', 'row_it, row_it'),
    # mqa_accept's (m1plus_mqa.c): peq.py's LIBC dropped it with V1.36's MQA at 1.8.1; V2.3 keeps MQA
    'accept': ('int', 'int, void *, unsigned *'),
    'pthread_cancel': ('int', 'unsigned long'),  # m1plus_tidal.c ends V2.3's Tidal worker, as stock does
}

def m1plus_libc(libc):
    """peq.py's LIBC with M1PLUS_LIBC after deque_pop_back: the import stubs' order is the payload's layout."""
    out = {}
    for name, value in libc.items():
        if name not in M1PLUS_LIBC:
            out[name] = value
        if name == 'deque_pop_back': out.update(M1PLUS_LIBC)
    return out

# peq.py's player files less Realistic Surround's two (m1plus_peq_player_room.c)
PLAYER_SOURCES = ('peq.c', 'peq_player.c', 'crossfeed.c', 'stereo.c', 'night_listening.c', 'mp3_gapless.c', 'lavf_gapless.c', 'stack_guard.c')

def compile_common(out, binary, player=False, defines=()):  # pragma: no mutate block
    """peq.compile_common for V2.1: its imports, V2.1's symbols, and the player's addresses. defines: more -D flags."""
    from peq import AUDIO_FLAGS, LIBC, idle_add_alone
    got = {}
    for line in run('readelf', '-AW', binary).splitlines():
        words = line.split()
        if len(words) >= 6 and 'UND' in words and re.fullmatch('[0-9a-f]{8}', words[0]):
            got[words[-1].split('@')[0]] = int(words[0], 16)
    gp = 0xb17950 if player else M1PLUS_GP
    header = ['struct dirent { unsigned ino, off; unsigned short reclen; unsigned char d_type; char d_name[256]; };']
    asm = ['.set noreorder', '.text']
    for name, (ret, args) in m1plus_libc(LIBC).items():
        # Unused I/O is removed by --gc-sections in the player payload.
        alias = {'fopen': 'fopen64', 'readdir': 'readdir64', 'pow': '__pow_finite'}.get(name, name) if player else name
        if name == 'g_idle_add_alone' and not player:
            header += idle_add_alone(out, got)
            continue
        if name == 'localtime_r' and not player:
            libc = symbols(out/'libc-2.28.so')
            delta = libc['localtime_r@@GLIBC_2.0'] - libc['tzset@@GLIBC_2.0']
            check(delta == -7724, 'Unexpected libc localtime_r offset')
            header.append(f'extern {ret} peq_lib_{name}({args});')
            header.append(f'#define {name} peq_lib_{name}')
            address = got['tzset']
            asm += ['.section .scratch,"aw",@nobits', '.align 2',
                    'localtime_r_target: .space 4', f'.section .text.peq_lib_{name},"ax",@progbits',
                    f'.globl peq_lib_{name}', f'peq_lib_{name}:',
                    'lui $t8, %hi(localtime_r_target)', 'lw $t9, %lo(localtime_r_target)($t8)',
                    'bnez $t9, 1f', 'nop',
                    # Resolve tzset's lazy GOT entry once: unlike localtime, it writes no shared buffer.
                    'addiu $sp, $sp, -32', 'sw $ra, 28($sp)', 'sw $a0, 20($sp)', 'sw $a1, 24($sp)',
                    'jal peq_lib_tzset', 'nop', 'lw $ra, 28($sp)', 'lw $a0, 20($sp)',
                    'lw $a1, 24($sp)', 'addiu $sp, $sp, 32',
                    f'lui $t8, {address >> 16}', f'ori $t8, $t8, {address & 65535}',
                    'lw $t9, 0($t8)', f'addiu $t9, $t9, {delta}',
                    'lui $t8, %hi(localtime_r_target)', 'sw $t9, %lo(localtime_r_target)($t8)',
                    '1:', 'jr $t9', 'nop']
            continue
        if alias not in got:
            header.append(f'extern {ret} {name}({args});')
            continue
        address = got[alias]
        header += [f'extern {ret} peq_lib_{name}({args});', f'#define {name} peq_lib_{name}']
        asm += [f'.section .text.peq_lib_{name},"ax",@progbits', f'.globl peq_lib_{name}',
                f'peq_lib_{name}:', f'lui $gp, {gp >> 16}', f'ori $gp, $gp, {gp & 65535}',
                f'lui $t8, {address >> 16}', f'ori $t8, $t8, {address & 65535}',
                'lw $t9, 0($t8)', 'jr $t9', 'nop']
        if name in ('memcpy', 'memset', '__udivdi3'):
            asm += [f'.globl {name}', f'.set {name}, peq_lib_{name}']
    if player:  # peq_player.c's stock addresses, V1.32's by default; unsuffixed, as asm text takes some
        header += [f'#define {macro} 0x{PLAYER_PROFILE[key]:x}' for macro, key in PLAYER_MACROS]
        header += [f'#define {macro} 0x{PLAYER_PROFILE["plt"][key]:x}' for macro, key in PLAYER_PLT_MACROS]
        # filter_n_bytes keeps sh_audio in $fp; af_play's two arguments stay intact (peq.py's)
        asm += ['.section .text.mp3_filter_entry,"ax",@progbits', '.globl mp3_filter_entry',
                'mp3_filter_entry:', 'move $a2, $fp', 'j mp3_filter', 'nop']
    if not player:
        # V1.32's private routines are V1.32 code: never merged into V2.3's table
        syms, stubs = m1plus_symbols(symbols(binary), run('readelf', '-Ws', binary))
        # A routine V2.3 hooks where V1.32 does not (on_wm_keyup_fun, ringnav's): the payload's own
        # replays reach stock through its trampoline, not back into the hook.
        from build import HOOKS
        # batch_add_file's hook only adds the watchdog's long count: the payload's own adds go through it too. So do
        # its folder-image finds (toolsGetExternCover), which the hook keeps from a folder with a very large cover.
        resumed = {n: x for n, (_, _, x) in M1PLUS_HOOKS.items()
                   if x and n not in HOOKS and n not in ('batch_add_file', 'toolsGetExternCover')}
        for name, (ret, args) in (FUNCTIONS | M1PLUS_FUNCTIONS).items():
            if name in resumed:
                header += [f'extern {ret} stock_{resumed[name]}_trampoline({args});',
                           f'#define {name} stock_{resumed[name]}_trampoline']
            elif name in syms and syms[name]:
                header.append(f'#define {name} (({ret} (*)({args}))0x{syms[name]:x}u)')
            elif name in M1PLUS_UNRESOLVED or name in M1PLUS_SHIMS:
                header.append(f'extern {ret} {name}({args});')
        # build.py has already checked each is a one-byte global (or, on V2.3, a byte or word).
        stubbed = dict(stubs)
        for name in GLOBALS + M1PLUS_GLOBALS:
            if name in stubbed:
                header += [f'extern volatile unsigned char {M1PLUS_STUB}{name};', f'#define {name} {M1PLUS_STUB}{name}']
            else:
                header.append(f'#define {name} (*(volatile unsigned char *)0x{syms[name]:x}u)')
    (out/'peq_platform.h').write_text('\n'.join(header)+'\n')
    (out/'peq_imports.S').write_text('\n'.join(asm)+'\n')
    flags = [*FLAGS, '-fno-math-errno', '-ffunction-sections', '-fdata-sections', '-DM1PLUS=1', *defines]
    if player: flags += ['-mnan=2008', '-DPEQ_PLAYER=1', '-fstack-protector-strong']
    objects = []
    for name in PLAYER_SOURCES if player else ['peq.c', 'peq_ui.c', 'persistence.c', 'coverflow.c', 'coverflow_home.c', 'coverflow_art.c', 'coverflow_albums.c', 'coverflow_render.c', 'coverflow_thumb.c', 'coverflow_letters.c', 'coverflow_loader.c', 'coverflow_land.c', 'playlist_art.c', 'library_scope.c', 'm1plus_batch_add.c', 'scrobble.c', 'secrets.c', 'games.c', 'visualizer.c', 'playback.c', 'upnext.c', 'q2spot.c', 'addon.c', 'addon_library.c', 'addon_eq.c', 'addon_wifi.c', 'addon_playing.c', 'addon_player.c', 'app_user.c', 'tidal.c', 'm1plus_tidal.c', 'netupdate.c', 'app_store.c', 'onlinematch.c', 'crossfade.c', 'nightshift.c', 'headset.c', 'lockscreen.c', 'lock_glance.c', 'chapters.c', 'lyrics.c', 'xiph.c', 'airplay.c', 'm1plus_mqa.c', 'm1plus_sha256.c', 'm1plus_cd_rip.c', 'stack_guard.c']:
        obj = out/(name+'.o')
        run('clang', *flags, *AUDIO_FLAGS.get(name, []), *([] if player else guard(name)), '-I', out, '-c', ROOT/'patch'/name, '-o', obj)
        objects.append(obj)
    obj = out/'peq_imports.o'
    run('clang', *flags, '-c', out/'peq_imports.S', '-o', obj)
    objects.append(obj)
    if not player:
        (out/'m1stubs.S').write_text(stub_asm(stubs))
        run('clang', *flags, '-c', out/'m1stubs.S', '-o', out/'m1stubs.o')
        objects.append(out/'m1stubs.o')
    return objects

def player_defaults():
    """The address macros the player's C defaults to V1.32's values (#ifndef NAME / #define NAME 0x...), by name."""
    found = {}
    for path in (ROOT/'patch').glob('*.c'):
        if path.name in PLAYER_SOURCES or path.name.startswith('m1plus_peq_player_'):
            for name, value in re.findall(r'^#ifndef (\w+)\n#define \1 (0x[0-9a-fA-F]+)\b', path.read_text(), re.M):
                found[name] = int(value, 16)
    return found


def player_coverage(where, payload, link):
    """Every address macro the linked player code reads comes from PLAYER_PROFILE (PLAYER_MACROS): with every other
    one moved by 4, the payload links to the same bytes. Without this a name the profile lacks keeps V1.32's value on
    the M1, silently. A difference is narrowed to the names that make it."""
    others = {n: v for n, v in player_defaults().items() if n not in dict(PLAYER_MACROS) | dict(PLAYER_PLT_MACROS)}
    moved = lambda names: [f'-D{n}=0x{others[n] + 4:x}' for n in names]
    if link(where, moved(others)) == payload: return
    culprits = [n for n in others if link(where, moved([n])) != payload]
    check(False, f'The M1 player payload reads V1.32 addresses PLAYER_PROFILE does not set: {", ".join(culprits)}')


# The demo payload's scratch state, past SCRATCH (build()): upstream's SCRATCH_MAX, plus 32 KB for the M1's own pages'
# state (Now Playing, Home, the visualizer), so the M1's cap moves with upstream's (1.8.8's 128 to 192 KB, 1.9.1's to
# 256 KB: 288 KB from 0xbf0000, to 0xc38000).
M1PLUS_SCRATCH_MAX = SCRATCH_MAX + 0x8000
# The player payload's base, peq.py's: V2.3's hciplayer's last LOAD ends at 0xe14cf8 (V1.39's 0x240 higher).
PLAYER_BASE = 0xe20000

def patch_player(raw, out):  # pragma: no mutate block
    """peq.patch_player for V2.3's hciplayer, at PLAYER_PROFILE's addresses."""
    from ipod import jal, patch_word
    from build import j
    out.mkdir(exist_ok=True)
    binary = out/'stock-hciplayer'
    binary.write_bytes(raw)
    raw_sha = sha(raw)
    check(raw_sha == M1PLUS_PLAYER_SHA, f'Unknown hciplayer sha256: {raw_sha}')
    prof = PLAYER_PROFILE
    check(raw[fileoff(raw, prof['desc']):fileoff(raw, prof['desc'])+24].hex() ==
          prof['desc_bytes'], 'EQ descriptor mismatch')
    for address, word, *key in prof['player_words']:
        check(struct.unpack_from('<I', raw, fileoff(raw, address))[0] == word, f'hciplayer 0x{address:x}: not 0x{word:08x}')
        for name in key:
            check(word & 0xffff == prof[name] & 0xffff, f'hciplayer 0x{address:x}: not {name}\'s low half')
    # the globals and targets the hooks take, against the stock words they replace
    check(prof['seek_slot'] - prof['audio_demuxer'] == 0x2c, 'Audio demuxer desc')
    check(all(w & 0xffff == prof['stop_code'] - prof['player_globals'] for _, w, _ in (*prof['probe_stop'], *prof['stop_stores'])), 'Stop code')
    check(prof['stop_fill'][1] & 0xffff == prof['stop_code'] - prof['player_globals'], 'Stop code')
    check({w for _, w, _ in prof['stop_sites']} == {0x3c020000 | prof['player_globals'] >> 16}, 'Player globals')
    check(all(w & 0xffff == prof['preload_state'] - prof['player_globals'] for _, w, _ in
              (prof['preload_publish'], prof['cold_clear'], prof['preload_taken'], *prof['preload_fail_stores'])), 'Preload state')
    check(prof['preload_spawn'][1] == jal(prof['plt']['pthread_create']), 'Preload thread')
    check(prof['preload_publish_ret'] == prof['preload_publish'][0] + 4 and prof['seek_nosync_ret'] == prof['seek_nosync'][0] + 8 and
          [r - 8 for r in (prof['preload_close_ret'], prof['preload_stop_ret'])] == [a for a, _, _ in prof['preload_close']], 'Return targets')
    check(prof['mp3_alloc'][1] == jal(0xadc3e0) and prof['mp3_filter'][1] == jal(prof['af_play']) and
          prof['mp3_read'][1] == jal(prof['demux_read_data']), 'MP3 gapless calls')
    check([prof[k][0] - prof['audio_demuxer'] for k in ('mp3_fill', 'mp3_close')] == [0x20, 0x28] and
          (prof['mp3_fill'][1], prof['mp3_close'][1]) == (prof['stock_mp3_fill'], prof['stock_mp3_close']), 'MP3 gapless slots')
    check(prof['pause_wait'][1] == jal(0x4a5600) and prof['cmd_done'][1] == jal(prof['cmd_handler']) and
          prof['idle_wait'][1] == jal(0xadc4b0), 'Player waits')
    # each PLT stub the output hooks call, by the JUMP_SLOT symbol its .got.plt slot (lui $t7; lw $t9) holds
    slots = dict((int(m[1], 16), m[2].split('@')[0]) for m in
                 re.finditer(r'^([0-9a-f]{8})\s+\S+\s+R_MIPS_JUMP_SLOT\s+\S+\s+(\S+)', run('readelf', '-rW', binary), re.M))
    for name, stub in prof['plt'].items():
        hi, lo = struct.unpack_from('<II', raw, fileoff(raw, stub))
        check(hi >> 16 == 0x3c0f and lo >> 16 == 0x8df9 and slots.get(((hi & 0xffff) << 16) + ((lo & 0xffff) ^ 0x8000) - 0x8000) == name,
              f'hciplayer 0x{stub:x}: not the {name} PLT stub')
    check(prof['pcm16_scale'][0] == prof['pcm16'][0] + 4, '16-bit output')
    ao_slot, ao_init_stock, _ = prof['ao_init_slot']
    check(prof['ao_uninit_slot'][0] == ao_slot + 4 and (ao_init_stock, prof['ao_uninit_slot'][1]) == (prof['stock_ao_init'], prof['stock_ao_uninit']),
          'ao_alsa descriptor')
    check([w for _, w, _ in prof['dac_release']] == [jal(prof['plt']['ioctl']), jal(prof['dac_helper']), jal(prof['plt']['snd_pcm_pause']),
                                                    jal(prof['plt']['snd_pcm_writei'])], 'DAC release calls')
    check({w & 0xffe0ffff for _, w, _ in prof['usb_buffer']} == {0xafc0017c}, 'USB buffer')  # each a sw to 0x17c($fp)
    def text(address):
        at = fileoff(raw, address)
        return raw[at:raw.index(0, at)].decode()
    word = lambda address: struct.unpack_from('<I', raw, fileoff(raw, address))[0]
    check([text(word(prof[k] + 4)) for k in ('lavf_pref_desc', 'lavf_desc')] == ['lavfpref', 'lavf'] and
          [text(word(prof[k])) for k in ('mov_format', 'ogg_format')] == ['mov,mp4,m4a,3gp,3g2,mj2', 'ogg'], 'lavf demuxers')
    # lavcresample: the slot's af_info names it, and its open stores the play and uninit the profile names (lui $v1 at
    # + 0x38 and + 0x4c, each addiu $v1 after it)
    rs_slot, rs_stock, _ = prof['rs_open_slot']
    low = lambda address: ((word(address) & 0xffff) ^ 0x8000) - 0x8000
    high = (word(rs_stock + 0x38) & 0xffff) << 16
    check(text(word(rs_slot - 0x10)) == 'lavcresample' and rs_stock == prof['stock_rs_open'] and
          word(rs_stock + 0x4c) == word(rs_stock + 0x38) and
          [high + low(rs_stock + d) for d in (0x40, 0x50)] == [prof['stock_rs_uninit'], prof['stock_rs_play']] and
          word(prof['stock_rs_uninit'] + 0x3c) == jal(prof['swr_free']), 'lavcresample')
    check([text(word(prof[k] + 4)) for k in ('af_volume', 'af_format', 'af_dummy')] == ['volume', 'format', 'dummy'] and
          word(0x4288b0) == word(0x428950) == jal(prof['af_remove']) and
          struct.unpack_from('<f', raw, fileoff(raw, prof['volume_curve']))[0] == 20, 'Software volume')
    script = out/'link.ld'
    script.write_text(f'SECTIONS {{ . = {PLAYER_BASE:#x}; .text : {{ *(.text*) }} .rodata : {{ *(.rodata*) }} '
                      '.data ALIGN(0x10000) : { __data = .; *(.data*) *(.sdata*) *(.got) } .bss : { *(.bss*) *(.sbss*) } '
                      '__end = .; /DISCARD/ : { *(.comment) *(.note*) *(.pdr) *(.mdebug*) '
                      '*(.MIPS.abiflags) *(.reginfo) } }')
    # peq.py's bad-next, exit and preload hooks, its FLAC seek's, its MP3 trim's and its player waits (each (address,
    # stock word, symbol))
    hooks = (prof['seek_packet'], *prof['stream_hooks'], *prof['probe_stop'], *prof['stop_sites'], *prof['stop_stores'], prof['stop_fill'], *prof['preload_close'], prof['forced_eof'],
             prof['exit_hold'], prof['preload_publish'], prof['preload_failed'], prof['cold_clear'], prof['preload_spawn'],
             prof['preload_taken'], prof['flac_gate'],
             prof['seek_nosync'], *(prof[k] for k in ('mp3_alloc', 'mp3_filter', 'mp3_read', 'mp3_fill', 'mp3_close')),
             prof['pause_wait'], prof['cmd_done'], prof['idle_wait'], *prof['dac_release'], prof['ao_init_slot'],
             prof['ao_uninit_slot'], prof['rs_open_slot'], prof['mixer_volume'], prof['pcm16'])
    def link(where, defines=()):
        """Compile and link the payload in where; its code's bytes, and its writable data's."""
        where.mkdir(exist_ok=True)
        objects = compile_common(where, binary, True, defines)
        run('ld.lld', '-m', 'elf32ltsmip', '--gc-sections', '-T', script, '-e', 'peq_open',
            '--undefined=guarded_main', '--defsym=stock_main_trampoline=0x420918', '--undefined=mp3_seek', '--undefined=id3_gain',
            *(f'--undefined={name}' for _, _, name in hooks), *objects, '-o', where/'peq.elf')
        run('llvm-objcopy', '-O', 'binary', '-R', '.data', where/'peq.elf', where/'peq.bin')
        run('llvm-objcopy', '-O', 'binary', '-j', '.data', where/'peq.elf', where/'peq.data')
        return (where/'peq.bin').read_bytes(), (where/'peq.data').read_bytes()
    payload, state = linked = link(out)
    player_coverage(out/'coverage', linked, link)
    ps = symbols(out/'peq.elf')
    data = bytearray(raw)
    off = fileoff(raw, prof['open_slot'])
    data[off:off+4] = struct.pack('<I', ps['peq_open'])

    def patch_site(name, replacement, label):
        address, stock = prof[name][:2]
        patch_word(data, address, stock, replacement, label)

    patch_word(data, prof['vbr_scan'], 0x144008a8, 0, 'VBR scan')  # bnez $v0, ... -> nop
    for address, stock, patched in prof['eq_rate_gates']:
        patch_word(data, address, stock, patched, 'Equalizer rate gate')
    patch_site('pause_wait', jal(ps['hci_pause_wait']), 'pause loop waits for a command')
    patch_site('cmd_done', jal(ps['hci_command']), 'a command wakes the idle and pause loops')
    patch_site('idle_wait', jal(ps['hci_idle_wait']), 'idle loop waits on the play flag')
    for address, stock, patched in prof['usb_buffer']:
        patch_word(data, address, stock, patched, 'USB DAC buffer')
    for address, stock, name in prof['dac_release']:
        patch_word(data, address, stock, jal(ps[name]), 'DAC release wait')
    patch_site('mixer_volume', jal(ps['mixer_volume']), 'Software volume')
    for address, stock, patched in prof['mixer_words']:
        patch_word(data, address, stock, patched, 'Software volume')
    patch_site('pcm16', jal(ps['s16']), '16-bit output')
    for name in ('volume_float', 'pcm16_scale'):
        address, stock, patched = prof[name]
        patch_word(data, address, stock, patched, 'Float volume and 16-bit output')
    patch_site('ao_init_slot', ps['ao_init'], 'Output init slot')
    patch_site('ao_uninit_slot', ps['ao_uninit'], 'Output uninit slot')
    patch_site('rs_open_slot', ps['rs_open'], 'Resampler open slot')
    for address, stock, patched in prof['media_info_null']:
        patch_word(data, address, stock, patched, 'Music info with no stream')
    for address, stock, patched in prof['flac_meta_eof']:
        patch_word(data, address, stock, patched, 'FLAC metadata at EOF')
    for address, stock, name in prof['probe_stop']:
        patch_word(data, address, stock, j(ps[name]), 'Probe stop')
    patch_site('preload_publish', j(ps['preload_publish']), 'Preload publish')
    patch_site('preload_failed', jal(ps['preload_failed']), 'Preload failed')
    for address, stock, patched in prof['preload_fail_stores']:
        patch_word(data, address, stock, patched, 'Preload failed')
    patch_site('forced_eof', jal(ps['forced_eof']), 'Forced EOF')
    patch_site('exit_hold', jal(ps['exit_hold']), 'Exit hold')
    for address, stock, name in prof['stop_sites']:
        patch_word(data, address, stock, jal(ps[name]), 'Stop base')
    for address, stock, name in prof['stop_stores']:
        patch_word(data, address, stock, jal(ps[name]), 'Stop store')
    for address, stock, patched in prof['stop_nops']:
        patch_word(data, address, stock, patched, 'Stop base')
    patch_site('stop_fill', j(ps['stop_fill']), 'Stop in a fill')
    for address, stock, name in prof['preload_close']:
        patch_word(data, address, stock, j(ps[name]), 'Preload close')
    patch_site('cold_clear', jal(ps['cold_clear']), 'Cold clear')
    patch_site('preload_spawn', jal(ps['preload_spawn']), 'Preload thread')
    patch_site('preload_taken', jal(ps['preload_taken']), 'Preload taken')
    patch_site('flac_gate', j(ps['flac_gate']), 'FLAC gate')
    # V2.3's entry loads main at 0x423a6c as on the Q2.
    from peq import MAIN_HI, MAIN_LO
    for site, value in ((MAIN_HI, 0x3c040000 | ps['guarded_main'] + 0x8000 >> 16),
                        (MAIN_LO, 0x24840000 | ps['guarded_main'] & 0xffff)):
        patch_word(data, *site, value, 'main sets the stack guard first')
    patch_site('seek_packet', j(ps['seek_packet']), 'FLAC packet bounds')
    for address, stock, name in prof['stream_hooks']:
        patch_word(data, address, stock, jal(ps[name]), 'HTTP stream read')
    for address, stock, patched in prof['stream_words']:
        patch_word(data, address, stock, patched, 'HTTP stream retry')
    patch_site('seek_nosync', j(ps['seek_nosync']), 'Seek no sync')
    for address, stock, patched in prof['seek_words']:
        patch_word(data, address, stock, patched, 'Seek no sync')
    patch_word(data, prof['seek_slot'], prof['stock_seek'], ps['mp3_seek'], 'Audio demuxer seek slot')
    patch_site('mp3_alloc', jal(ps['mp3_private_alloc']), 'MP3 gapless private state')
    patch_site('mp3_filter', jal(ps['mp3_filter_entry']), 'MP3 gapless PCM')
    patch_site('mp3_close', ps['mp3_close'], 'MP3 gapless cleanup')
    patch_site('mp3_read', jal(ps['mp3_read']), 'MP3 last frame')
    patch_site('mp3_fill', ps['mp3_fill'], 'MP3 tail tags')
    for name, label in (('lavf_priv', 'lavf gapless window'), ('mov_edits', 'M4A edit list kept')):
        address, stock, replacement = prof[name]
        patch_word(data, address, stock, replacement, label)
    for address in prof['id3_calls']:
        patch_word(data, address, jal(prof['stock_id3']), jal(ps['id3_gain']), 'MP3 ReplayGain')
    append_payload(data, payload, PLAYER_BASE, 'player', (ps['__data'], state, ps['__end']-ps['__data']))
    (out/'hciplayer').write_bytes(data)
    return dict(stock_sha256=raw_sha, sha256=sha(data), payload_sha256=sha(payload))

def m1_themes():
    """The built-in themes the M1 offers, and tools/theme.py loaded over the M1's screen (m1plus_ipod's copy of
    tools/ipod.py, so its SET0 is the M1's rows and bar, and its macros patch/m1plus_offsets.inc's). Only the themes on SET0 alone: Classic boots its own
    geometry set, whose row immediates are V1.32's (ipod.json), so it is unported (docs/m1plus-unported.md)."""
    import importlib.util, sys, m1plus_ipod
    saved = sys.modules.get('ipod')
    sys.modules['ipod'] = m1plus_ipod.ipod
    try:
        spec = need(importlib.util.spec_from_file_location('m1plus_theme', ROOT/'tools/theme.py'), 'Missing M1 theme module')
        theme = cast(Any, importlib.util.module_from_spec(spec))  # module attributes come from exec_module
        need(spec.loader, 'Missing M1 theme loader').exec_module(theme)
        # Role macros (Coverflow's CF_*, Home's HOME_*, the accents' fills) are the M1's: theme.py evaluates
        # them against its O, the Q2's offsets.inc but for the screen
        m1 = dict(m1plus_ipod.M1)
        for name, expr in re.findall(r'^#define\s+(\w+)\s+\(([\w\s+*/-]+)\)', (ROOT/'patch/m1plus_offsets.inc').read_text(), re.M):
            try: m1[name] = eval(expr, {'__builtins__': {}}, m1)  # (CHEVRON_W - 10) and the like
            except NameError: pass
        theme.O = {**theme.O, **m1}
    finally:
        if saved is None: sys.modules.pop('ipod', None)
        else: sys.modules['ipod'] = saved
    themes = [t for t in theme.builtins() if theme.geometry(t) == theme.SET0 and not any(o.get('sets') for o in t['opts'])]
    check([t['name'] for t in themes] == ['Minimal', 'Modern'], f'M1 themes: {[t["name"] for t in themes]}')
    for t in themes:
        t['cf.thumb'] = 0  # raw-wheel Cover Flow is unported on the M1 volume knob
        if theme.ANIMS[t['motion.coverflow.anim']] == 'split':
            t['motion.coverflow.ms'] = 0  # window_split.c's animator is unported
        # Status Bar's names stay four, as Export Settings takes a stored 3; its row takes the first three, and a stored
        # 3 (Classic, unported) reads as the theme's own (theme_engine.c theme_rows has no third theme)
        for o in t['opts']:
            if o.get('key') == 'STATUSBAR': o['values'] = 0b0111
    # 1.8.9's flat look (patch/flat.c, np_marks.c): Modern's own pages, prompts, hold menu, volume panel and Home pane in
    # flat painters. Laid out on the Q2's 375x320 screen and its statusbar_dialog, its flat_ images not in the M1's
    # rootfs (the M1 takes no theme art): not ported in this step (docs/m1plus-unported.md), so the M1's Modern keeps
    # 1.8.8's stock pages and Home placeholder. Classic Modern, the flat look over Classic, is on Classic's sets and is
    # left out above with Classic.
    for t in themes:
        if t['name'] != 'Modern': continue
        for path, key in theme.SCHEMA.items():
            if path.startswith(('home.pane.', 'pages.', 'dialog.confirm.', 'volume.panel.')): t[key.field] = key.default
        t.get('light', {}).pop('home_pane', None)
    return themes, theme


def m1_emit_themes(themes, theme, out):
    """out/'themes.h' and 'themes.inc' for the M1: tools/theme.py's, with no boot sites. theme_boot rewrites ipod.json's
    immediates, V1.32 code addresses, where a set differs from SET0; the M1 has one set, so nothing may differ, and with
    no sites nothing is touched even if it did."""
    theme.emit(themes, out)
    h, inc = (out/'themes.h').read_text(), (out/'themes.inc').read_text()
    check(len(theme.geometry_sets(themes)) == 1, 'M1 themes: one geometry set')
    sites = need(re.search(r'^#define BOOT_SITES (\d+)$', h, re.M), 'themes.h: no BOOT_SITES')
    decl = need(re.search(r'^extern const boot_site_t boot_sites\[BOOT_SITES\];$', h, re.M), 'themes.h: no boot_sites')
    table = need(re.search(r'^const boot_site_t boot_sites\[BOOT_SITES\] = \{.*\};$', inc, re.M), 'themes.inc: no boot sites table')
    inc = inc[:table.start()] + 'const boot_site_t boot_sites[1] = {{0, 0}}; /* M1 Plus: none (BOOT_SITES 0) */' + inc[table.end():]
    h = h[:decl.start()] + 'extern const boot_site_t boot_sites[1]; /* M1 Plus: none (BOOT_SITES 0) */' + h[decl.end():]
    h = h.replace(sites.group(0), '#define BOOT_SITES 0 /* M1 Plus: theme_boot writes no V1.32 site */')
    # The own options of the themes the M1 leaves out (Classic's OWN_HOMELIB, OWN_ROWPREVIEW): past theme_keys, so
    # theme_own finds no option for them and reads 0
    m1_keys = list(theme.theme_keys(themes))
    for k in theme.theme_keys(theme.builtins()):
        if k not in m1_keys: h += f'#define OWN_{k} (THEME_KEYS + {len(m1_keys)}) /* M1 Plus: its theme is unported */\n'
    (out/'themes.h').write_text(h)
    (out/'themes.inc').write_text(inc)


def compile_payload(out):  # pragma: no mutate block
    """Compile and link the payload."""
    extra = compile_common(out, out/'stock-demo')  # also writes the libc/libcstl imports navigation.c uses
    # -Wno-unused-function: the Q2 pages M1 replaces (ringnav_display) are out, and their iPod helpers (setting_click) with no caller
    flags = [*FLAGS, '-DM1PLUS=1', '-Wno-unused-function']
    # navigation.c and the files 1.7.3 split from it
    sources = [M1PLUS_NAV_STANDINS.get(name, name) for name in NAVIGATION if name not in M1PLUS_UNPORTED_SOURCES]
    nav = [out/f'{name[:-2]}.o' for name in sources]
    for name, o in zip(sources, nav):
        run('clang',*flags,*guard(name),'-I',out,'-c',ROOT/'patch'/name,'-o',o)
    asm = ['.set noreorder', '.text']
    active_hooks = M1PLUS_HOOKS
    gp = M1PLUS_GP
    resume = {x: address for address, _, x in M1PLUS_HOOKS.values() if x}
    for x, address in resume.items():
        asm += [f'.globl stock_{x}_trampoline', f'stock_{x}_trampoline:', f'lui $gp, {gp >> 16}',
                f'ori $gp, $gp, {gp & 65535}', f'j 0x{address + 12:x}', 'nop']
    # A Q2 hook the M1 doesn't take: V2.3's routine unpatched, so its trampoline calls the whole routine (its PIC
    # prologue takes $gp from $t9), as payload code that goes past the hook expects (1.6.7's Resume seeks through
    # stock_seek_time_trampoline). With no V2.3 routine of the name (peq_platform.h), it returns 0. Every Q2
    # hook's gets one, so a new upstream hook's payload links on M1 before it is ported (M1PLUS_PORTS).
    from build import HOOKS
    stock = {m[1]: int(m[2], 16) for m in re.finditer(r'^#define (\w+) \(\([^()]*\(\*\)\([^()]*\)\)0x([0-9a-f]+)u\)$',
                                                       (out/'peq_platform.h').read_text(), re.M)}
    done = set(resume)
    for name, (_, _, x) in HOOKS.items():
        if not x or x in done: continue
        done.add(x)
        if name in stock:
            asm += [f'.globl stock_{x}_trampoline', f'stock_{x}_trampoline:', f'lui $t9, {stock[name] >> 16}',
                    f'ori $t9, $t9, {stock[name] & 65535}', 'jr $t9', 'nop']
        else:
            asm += [f'.globl stock_{x}_trampoline', f'stock_{x}_trampoline:', 'jr $ra', 'move $v0, $zero']
    (out/'trampoline.S').write_text('\n'.join(asm)+'\n')
    run('clang',*flags,'-c',out/'trampoline.S','-o',out/'trampoline.o')
    leaf_paint = WM_PAINT_LEAF_M1PLUS
    undefined = [f'--undefined={name}' for _, name, _ in active_hooks.values()]
    undefined += [f'--undefined={leaf_paint[2]}', f'--undefined={GRADIENT_LEAF_M1PLUS[2]}', f'--undefined={QUEUE_LEAF_M1PLUS[2]}', f'--undefined={FONT_GLYPH_LEAF_M1PLUS[2]}',
                  '--undefined=ringnav_audio_extension', '--undefined=ringnav_bootmode', '--undefined=playback_set',
                  '--undefined=ringnav_boot', '--undefined=ringnav_sort_numbers', '--undefined=ringnav_sort_copy', '--undefined=ringnav_sort_file']
    # every call site's payload routine: a jal from stock code is no reference the linker sees
    undefined += [f'--undefined={new.split()[-1]}' for words in CALL_SITES['m1plus'].values() for _, _, new in words if isinstance(new, str)]
    # and each pinned site's, which nothing reaches until its word is switched on: test/m1plus/playback.py runs it in V2.3's code
    run('ld.lld','-m','elf32ltsmip','--gc-sections','-O2','--icf=safe','-T',ROOT/'patch/link.ld','-e','ringnav',
        *undefined, *nav,out/'trampoline.o',*extra,'-o',out/'patch.elf')
    run('llvm-objcopy','-O','binary','-R','.data',out/'patch.elf',out/'patch.bin')
    run('llvm-objcopy','-O','binary','-j','.data',out/'patch.elf',out/'patch.data')
    return symbols(out/'patch.elf')

def compile_helper(out, cat, src, name, rels):
    """Link patch/src (and start.c) as name against the stock rootfs's libraries rels."""
    libs = []
    for rel in rels:
        libs.append(out/rel.rsplit('/', 1)[-1])
        libs[-1].write_bytes(cat(rel))
    objs = [out/f'{s}.o' for s in (src, 'start')]
    cflags = [f for f in FLAGS if f not in ('-mno-abicalls', '-G0')] + ['-mnan=2008', '-mabs=2008', '-mabicalls', '-DM1PLUS=1']
    for o in objs:
        run('clang', *cflags, '-c', ROOT/'patch'/f'{o.stem}.c', '-o', o)
    run('ld.lld', '-m', 'elf32ltsmip', '-e', '__start', '--dynamic-linker', '/lib/ld-linux-mipsn8.so.1',
        '--image-base=0x400000', '-z', 'noexecstack', '--gc-sections', '-s', '--hash-style=sysv', '--build-id=none',
        *objs, *libs, '-o', out/name)
    return (out/name).read_bytes()


# V2.3's UI pages in English as the Q2's are (build.py english_ui, with tr_text so a language pack reaches them): the
# texts build.py's tables lack, each in V2.3's own en_US.bin words for the row where it has them (upstream's LABELS
# rename where the key is the Q2's too), else plain English. V2.3's two T9 keyboards are rebuilt (t9_keyboard).
M1_ENGLISH = {
    **ENGLISH, '这是我的歌曲': 'Title', '添加到播放列表': 'Add to Playlist', '添加到我的最爱': 'Add To Favorites',
    '自动关机': 'Shutdown', '下一曲键退出': 'Press Next to exit', 'USB DAC供电开关': 'USB DAC Charging',
    '选择项': 'Options', '自定义1': 'Custom1', '自定义2': 'Custom2', '流行': 'Pop', '摇滚': 'Rock', '舞曲': 'Dance',
    '蓝调': 'Blues', '金属': 'Metal', '人声': 'Vocal', '古典': 'Classical', '爵士': 'Jazz',
    '扫码下载APP': 'Scan to get the app',
    '*HIFI云曲库用户注册、激活曲库功能需在Eddict Player APP进行，请扫码下载。':
        '*Sign up for HiFi Music and activate it in the Eddict Player app: scan to download it.',
    '按字母排序': 'Alphabetical', '下载': 'Download', '已完成': 'Completed', '推荐': 'For You', '分类': 'Genres',
    '艺术家': 'Artist', '电台': 'Radio', '我的': 'Mine', '音乐': 'Music', '会员套餐购买': 'Buy a Membership',
    '请扫描二维码完成支付': 'Scan the QR code to pay', '微信支付': 'WeChat Pay',
    '请勿重复扫码，支付成功后将自动跳转，请稍后...': 'Scan once: the page moves on when paid. Please wait...',
    '用户名': 'User Name', '昵称': 'Nickname', '注销': 'Sign Out', '封面': 'Cover', '歌词': 'Lyrics',
    '记忆音量': 'Vol. Memory', '关闭': 'Off', '曲目': 'Track', '顺序播放': 'List Play', '单曲循环': 'Repeat Track',
    '随机播放': 'Shuffle', '循环播放': 'Repeat All', '音轨': 'Song', '仅锁定音量': 'Lock Volume Only',
    '仅锁定按键': 'Lock Buttons Only', '锁定音量与按键': 'Lock Volume & Buttons',
    '仅在熄屏状态下生效': 'Only effective when the screen is off', 'WiFi传歌': 'Wi-Fi File Transfer',
    '深度待机': 'Auto-standby', '省电关机': 'Auto-shutdown',
    '无播放或操作时,一分钟后进入深度待机，随时开启,无需关机':
        'After 5 minutes without playback or input, it goes into standby.',
    '开始扫描': 'Scan', '自动更新曲库': 'Automatic Update', '指定文件夹更新': 'Scan specified folders',
    '请在浏览器中输入以下网址:': 'Open this address in a browser:',
    '请确定此设备与浏览器处于同一WiFi下，请保持在当前页面，关闭页面将中断传输':
        'Use the same Wi-Fi as your browser. Stay on this page: leaving it stops the transfer.',
    'USB已连接': 'USB Connected',
    # V2.3's playlist sort dialog, in its en_US.bin words (title_sort, sort_alphabet, playlist_sort_time)
    '排序方式': 'List sort order', '首字母排序': 'Alphabetical', '添加时间排序': 'Time added'}
M1_ENGLISH_IN = {**ENGLISH_IN, 'systemset/lighttime_page.bin': {'常亮': 'Off'}}  # Screen Off: never (powerm_lighton)
# V2.3's Wi-Fi File Transfer page: its title label shows the whole title (V2.3's length cuts it at 17 characters),
# and its instruction scrolls when a language's line is wider than the screen, as the Q2's (wifits_info1) does.
def wifitransport_page(data):
    from ipod import decode, encode, walk
    root = decode(data)
    named = {n[2].get('name'): n[2] for n in walk(root)}
    check(encode(root) == data and named['label_title'].get('length') == '17' and
          named['scrlabel_info1'].get('loop') is None, 'Unexpected wifitransport_page')
    del named['label_title']['length']
    named['scrlabel_info1'].update(lull='1000', loop='true', ellipses='true')
    return encode(root)
# V2.3's HiFi Music sign-in page: its fields' tips in English, each with tr_tips so a language pack reaches it.
def userlogin_page(data):
    from ipod import decode, encode, walk
    root = decode(data)
    named = {n[2].get('name'): n[2] for n in walk(root)}
    tips = {'ssid_edit': ('请输入账号', 'Username'), 'password_edit': ('请输入密码', 'Password')}
    check(encode(root) == data and all(named[n].get('tips') == old and 'tr_tips' not in named[n]
                                       for n, (old, _) in tips.items()), 'Unexpected userlogin_page')
    for n, (_, new) in tips.items():
        named[n].update(tips=new, tr_tips=new)
    return encode(root)
# V2.3's playlist sort dialog: the selection's bar is painted on the dialog, behind its rows and OK (m1plus_contexts.inc,
# BUTTONS), so neither the list nor OK has a fill of its own over the dialog's black. OK keeps its pressed one.
def playlist_sort_dialog(data):
    from ipod import decode, encode, walk
    root = decode(data)
    fills = [(n[2], k) for n in walk(root) if n[2].get('name') in ('list_view', 'btn_confirm')
             for k, v in n[2].items() if k.endswith(':bg_color') and v == '#000000']
    check(encode(root) == data and len(fills) == 7, 'Unexpected playlist_sort_dialog')
    for props, key in fills: props[key] = '#00000000'
    return encode(root)
# Likewise the rows of ⋯, the queue and CD ripping's settings, whose own fill is over Modern's bar (white text on paper
# in Light Mode). Their pages are black, so only a queue row looks different at rest: it loses its grey.
def clear_rows(data, prefix, fill, count):
    from ipod import decode, encode, walk
    root = decode(data)
    fills = [(n[2], k) for n in walk(root) if n[2].get('name', '').startswith(prefix)
             for k, v in n[2].items() if k.endswith(':bg_color') and v == fill]
    check(encode(root) == data and len(fills) == count, f'Unexpected {prefix} rows')
    for props, key in fills: props[key] = '#00000000'
    return encode(root)
# Tidal's quality rows name no fill, so they take the theme's white one.
def tidal_playingmore_dialog(data):
    from ipod import decode, encode, walk
    root = decode(data)
    rows = [n[2] for n in walk(root) if n[2].get('name', '').startswith('listitem_')]
    check(encode(root) == data and len(rows) == 4 and not any(k.startswith('style') for r in rows for k in r),
          'Unexpected tidal_playingmore_dialog')
    for row in rows:
        row.update({f'style:{state}:bg_color': '#00000000' for state in ('normal', 'over', 'disable', 'focused')})
    return encode(root)

# V2.3's T9 keyboard rebuilt with upstream's pages, names and four rows (build.py T9_PAGES), so the shared code
# (kb_cursor.c, language.c, typing.c, peq_ui.c) finds its widgets: the strip is candidates, hidden, the pages panel, over
# the whole window. The strip comes first and in the window's grey, as upstream's: V2.3 shows it again at each letter
# (0x6024dc), under the keys then. A key is upstream's in V2.3's own look (kb_ascii_t9's two styles, texts for the page
# keys and OK, pictures for delete and space), a page's first row setting its columns and a shorter last row's space
# filling them. Space has no repeat: held, it is the trackpad (kb_cursor.c). ringnav_ui_load opens this one for
# kb_ascii_t9 too, whose file is the same.
M1_T9, M1_T9_W, M1_T9_GAP = ('kb_default_t9.bin', 'kb_ascii_t9.bin'), 320, 2
M1_T9_KEYS = {'keyboard_del': ('key:backspace', ''), 'keyboard_space': ('space', ''), 'keyboard_enter': ('action', 'OK'),
              'keyboard_lower': ('page:upper', 'ABC'), 'keyboard_upper': ('page:lower', 'abc')}
M1_T9_IMAGES = {'key:backspace': 'kb_del', 'space': 'kb_space'}


def t9_keyboard(data):
    from ipod import decode, encode
    root = decode(data)
    check(encode(root) == data and root[1] == [0, 219, 100, 261] and [n[2].get('name') for n in root[3]] ==
          ['kb_t9cn', 'can_didates'] and [n[2].get('name') for n in root[3][0][3]] ==
          ['number', 'symbols', 'lower', 'upper', 'chinese'], 'Unexpected T9 keyboard')
    panel, strip = root[3]
    lang = {page[2]['name']: page[2]['lang'] for page in panel[3] if 'lang' in page[2]}

    def key(spec, w):
        name, text = M1_T9_KEYS.get(spec) or (spec if isinstance(spec, tuple) else (spec, spec.removeprefix('opt:')))
        props = {'name': name, 'style': 'kb_btn1_style' if name == 'action' or name.startswith('page:') else 'kb_btn2_style'}
        if text: props['text'] = text
        if name == 'key:backspace': props['repeat'] = '300'
        image = [['image', [0, 0, 100, 100], {'self_layout': 'default(x=center,y=middle,w=100%,h=100%)', 'draw_type': 'icon',
                                              'image': M1_T9_IMAGES[name]}, []]] if name in M1_T9_IMAGES else []
        return ['button', [0, 0, w, 0], props, image]

    def row(y, keys, columns):
        each, left = divmod(M1_T9_W - M1_T9_GAP * (columns + 1), columns)
        widths = [each + (i < left) for i in range(columns)]
        widths[len(keys) - 1:] = [sum(widths[len(keys) - 1:]) + M1_T9_GAP * (columns - len(keys))]
        return ['view', [0, y, M1_T9_W, T9_H], {'children_layout': f'default(r=1,c=0,xm={M1_T9_GAP},s={M1_T9_GAP})'},
                [key(k, w) for k, w in zip(keys, widths)]]

    panel[3] = [['view', [0, 0, 100, 100], {'self_layout': 'default(x=0,y=0,w=100%,h=100%)', 'name': name,
                                            **({'lang': lang[name]} if name in lang else {})},
                 [row(y, keys, len(rows[0])) for y, keys in zip(T9_ROWS, rows)]] for name, rows in T9_PAGES.items()]
    panel[1] = [0, 0, 100, 261]
    panel[2].update(name='panel', active='0', value='0', self_layout='default(x=0,y=0,w=100%,h=261)')
    strip[2].update({'name': 'candidates', 'visible': 'false', 'style:normal:bg_color': root[2]['style:normal:bg_color']})
    root[3] = [strip, panel]
    return encode(root)

M1_PAGES = {'systemset/wifitransport_page.bin': wifitransport_page,  # V2.3 page -> its edit, before english_ui
            'dialog/playlist_sort_dialog.bin': playlist_sort_dialog,
            'dialog/playmore_dialog.bin': lambda data: clear_rows(data, 'listitem', '#000000', 29),
            'cdripper_page.bin': lambda data: clear_rows(data, ('listitem0', 'item_timeask'), '#000000', 10),
            'systemset/rippingset_page.bin': lambda data: clear_rows(data, ('listitem0', 'item_timeask'), '#000000', 10),
            'dialog/playqueue_dialog.bin': lambda data: clear_rows(data, 'btn_table_row', '#141414', 4),
            'tidal/tidal_playingmore_dialog.bin': tidal_playingmore_dialog,
            'hifi/userlogin_page.bin': userlogin_page, **dict.fromkeys(M1_T9, t9_keyboard)}


M1_ENGLISH_KEYS = {'Add To Favorites': 'batch_addfav'}  # its V2.3 key, of the same English


def m1_english_ui(rel, data, english=M1_ENGLISH, english_in=M1_ENGLISH_IN):
    """build.py english_ui without the keyboards, which t9_keyboard rebuilds: rel's widgets' Chinese text in English."""
    from ipod import decode, encode, walk
    root = decode(data)
    check(encode(root) == data, f'{rel}: UI round trip differs')
    for n in walk(root):
        props = n[2]
        text = props.get('text', '')
        if not CJK.search(text):
            continue
        if rel == 'systemset/screensaver_about.bin':  # Polish, with a full-width comma
            props['text'] = text.replace('，', ', ')
        else:
            props['text'] = english_in.get(rel, {}).get(text) or english[text]
            # a language pack's line for it, or V2.3's own word (language.c)
            props['tr_text'] = M1_ENGLISH_KEYS.get(props['text'], props['text'])
    check(not any(CJK.search(n[2].get('text', '')) for n in walk(root)), f'Chinese left in {rel}')
    return encode(root)
# V2.3's strings/en_US.bin relabelled as the Q2's is (build.py relabel): upstream's LABELS rows whose key and old value
# V2.3 shares, then V2.3's own keys: Idle is Power (as the Q2's system_powermanager), the System row sset_prove
# (Chinese in stock's English) Certification, and V2.3's other Chinese values and full-width commas in English. The
# language names (lan_*) stay in their own scripts.
M1_LABELS = tuple(label for label in LABELS if label[0].decode() in {
    'msg_playlistfull', 'powerm_deep_off', 'replaygain_track', 'system_time', 'netservice_wifitrans', 'system_keylock',
    'reset_initset', 'reset_factory', 'screenlock_timeshow', 'screenlock_about', 'screenlock_info1',
    'screenlock_info3', 'about_sn', 'about_version', 'msg_poweroff', 'genre', 'player_era', 'batch_addplaylist',
    'msg_importplaylist', 'scan_startscan', 'fav', 'msg_lowarn', 'msg_actionnotsupport', 'system_reset'}) + tuple((k.encode(), o.encode(), n.encode()) for k, o, n in (
    ('sset_powermanager', 'Idle', 'Power'), ('sset_prove', '技术证明', 'Certification'),
    ('sset_carmode', 'In-Vehicle mode', 'In-Vehicle Mode'),  # Power's row (LABELS' system_carmode)
    # Controls' Double Tap row (m1plus_nav_display.c), either GPIO's name, short enough to read whole before its switch
    ('sset_doublewake', 'Double Tap to Turn Screen On', 'Double Tap Wake'),
    ('sset_tswake', 'Tap the Screen to Activate Screen', 'Tap to Wake'),
    # Playback's Folder Album Cover row, short enough to read whole before its switch
    ('playset_foldercover', 'Folder Album Cover', 'Folder Covers'),
    # ⋯'s speed row: its label is 60 px wide
    ('player_multiple', 'Multiple Speed', 'Speed'),
    # Power's standby note, which the page's init sets over the asset's: 5 minutes is setstandby_time's 300 s
    ('powerm_standbyinfo', 'After 5 minute of idle,device will go into standby mode.',
     'After 5 minutes without playback or input, it goes into standby.'),
    # System's title and rows in upstream's words (LABELS' small_sysset, system_wifiset, system_netservice,
    # system_display and display_screenlock)
    ('sysset', 'System Setting', 'System'), ('sset_wifiset', 'Wireless Setting', 'Wireless'),
    ('sset_netservice', 'Network Service', 'Network Services'), ('sset_display', 'Display setting', 'Display'),
    ('sset_screenlock', 'Lock screen', 'Lock Screen'),
    # Playback's title and rows in upstream's words (LABELS' playset_ rows and small_playset)
    ('playset', 'Playback Setting', 'Playback'), ('pset_bootvol', 'Default Vol', 'Default Volume'),
    ('pset_covermode', 'Enlarged album art(10s wait)', 'Enlarged Album Art'),
    ('pset_filter', 'Digital filters', 'Digital Filters'), ('pset_memplay', 'Memory playback', 'Memory Playback'),
    ('screenlock_info2', '2.Supports PNG and JPG，resolution exactly 320 x 480，under 1MB;',
     '2. PNG or JPG, exactly 320 x 480 pixels, under 1 MB each.'),
    # Wi-Fi File Transfer's lines, which V2.3 sets at run time: upstream's instruction (build.py ENGLISH), and a note
    # three lines long, as its label holds (wifitransport_page)
    ('wifits_info1', 'Enter the following URL into your internet browser:', 'Open this address in a browser:'),
    ('wifits_info2', 'Make sure the player is connected to the same Wi-Fi network as your other device.Please stay on '
     'opened page until file transfer is finished，otherwise file transfer might be interrupted.',
     'Use the same Wi-Fi as your browser. Stay on this page: leaving it stops the transfer.'),
    ('hifimusic', 'HiFi云曲库', 'HiFi Music'), ('home_sony', '索尼精选', 'Sony Select')))

def takes(path):
    """Whether path is an audited M1 Plus input (build.py's build() hands it here). Anything else, a
    missing file too, goes on to build.py's own checks, as upstream's tests expect."""
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() in INPUTS


M1_REPO = 'jtliang24/q2-pod'  # Network Update's releases (netupdate.c Q2POD_REPO, manifest update_repo): the M1's own


def build(target_path, out, logo, dev=False, m1_release=None):  # pragma: no mutate block
    """m1_release: an M1 Plus release's (name, tag), from tools/release_m1.py: the tag instead of
    the build's own, and the name in About and the manifest."""
    version = M1_TAG
    out.mkdir(parents=True, exist_ok=True)
    dev_count = 0
    if dev:  # upstream's next number (1.8.1): past this tree's .build-number and the one its worktrees share
        dev = dev_build()
        version = m1_dev_tag(dev)
        # About's "dev N" counts from 1 for each upstream VERSION; the tag keeps the global number, so
        # the updater, which refuses the installed tag, still takes each dev build over any other.
        per = ROOT/'work/dev-count'
        last = per.read_text().split() if per.exists() else []
        dev_count = int(last[1]) + 1 if last[:1] == [VERSION] else 1
        per.parent.mkdir(exist_ok=True)
        per.write_text(f'{VERSION} {dev_count}\n')
    source = source_sha256()
    raw = target_path.read_bytes()
    input_sha = sha(raw)
    check(input_sha in INPUTS, 'Unsupported input: SHA-256 differs from every audited original')
    member, archive_sha = INPUTS[input_sha]
    if member:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            tarbytes = z.read(member)
    else:
        tarbytes = raw
    check(sha(tarbytes) == archive_sha, 'Unsupported update archive: SHA-256 differs from audited original')
    with tarfile.open(fileobj=io.BytesIO(tarbytes)) as t:
        meta = t.getmembers()
        check([m.name for m in meta] == ['firmware_v20.info','recovery-update',
              'recovery-update/xImage','recovery-update/rootfs.squashfs'], 'Unexpected package members')
        blobs = {m.name:need(t.extractfile(m), f'Unreadable {m.name}').read() for m in meta if m.isfile()}
    info = blobs['firmware_v20.info'].decode().splitlines()
    check(info[0] == MODEL, f'Unsupported model: {info[0]}')
    model = MODEL
    stock_version = info[1]
    check(stock_version == 'V2.3', f'Unsupported M1 Plus version: {stock_version}')
    archive_name = 'update.bin'
    expected_logo = (320, 480)
    if m1_release:  # tools/release_m1.py's (name, tag)
        check(not dev and len(m1_release[1]) == 5, 'An M1 release is no dev build, and its tag is 5 characters')
        version = m1_release[1]
    pdr_off, pdr_size = PDR_M1PLUS
    check(not (out/archive_name).exists(), 'Output already exists; use a fresh --out directory')
    sq = out/'stock.squashfs'; sq.write_bytes(blobs['recovery-update/rootfs.squashfs'])
    def cat(path): return subprocess.check_output(['unsquashfs', '-cat', str(sq), path])
    raw_demo = cat('release/bin/demo')
    (out/'libc-2.28.so').write_bytes(cat('lib/libc-2.28.so'))
    btctl = cat('usr/lib/libbtctl.so')
    check(sha(btctl) == BTCTL_SHA, 'Unexpected Bluetooth control library for the pairing reply loop')
    (out/'libbtctl.so').write_bytes(btctl)
    from ipod import PNG_OUT, imagemagick, patch_word, sized_art
    import m1plus_ipod
    m1plus_names(sq, out)  # every V2.3 name the payload uses is in V2.3's rootfs
    demo = out/'stock-demo'; demo.write_bytes(raw_demo)
    symbol_table = run('readelf', '-Ws', demo)
    syms = symbols(demo, symbol_table)
    from art import corner_table, qs_lit
    header = [f'#define RING_STEP {RING_STEP}', f'#define ROUND_COVER {corner_table()}',
              f'#define QS_LIT "{qs_lit()}"']
    # Classic's bold font (4.1) comes with the iPod assets: no range, so bold_label never picks it
    header.append('#define BOLD_RANGES {0, 0}')
    header.append('#define CLASSIC_LIGHT_RANGES {0, 0}')  # Classic's face (1.6.7): Classic is unported
    # clock.c's ringnav_timezone and ringnav_timezone_row name them, m1_timezone_label the labels (CALL_SITES TIMEZONES)
    header.append('#define TIMEZONE_NAMES {' + ','.join(json.dumps(zone) for _, zone in TIMEZONES) + '}')
    header.append('#define TIMEZONE_ORDER {' + ','.join(map(str, TIMEZONE_ORDER)) + '}')
    header.append('#define TIMEZONE_CITIES {' + ','.join(json.dumps(label.split(' ', 1)[1]) for label, _ in TIMEZONES) + '}')
    header.append('#define TIMEZONE_LABELS {' + ','.join(json.dumps(label) for label, _ in TIMEZONES) + '}')
    syms, stubs = m1plus_symbols(syms, symbol_table)
    stubbed = dict(stubs)
    for name in [*CONTEXT_DATA, *M1PLUS_CONTEXT_DATA]:
        if name in stubbed:
            header += [f'extern unsigned char {M1PLUS_STUB}{name}[{stubbed[name]}];',
                       f'#define {name} ((const unsigned char *){M1PLUS_STUB}{name})']
        else:
            header.append(f'#define {name} ((const unsigned char *)0x{syms[name]:x}u)')
    # iPod's image hook leaves the settings icons' category colours alone (navigation.c settings_icon): V2.3's own
    # (m1plus_ipod.json's settings_icons, ipod-ui 4.3), which its settings rows and the payload's draw.
    names = ''.join(n.removesuffix('.png') + '\\0' for n in m1plus_ipod.AUDIT['settings_icons'])
    header.append(f'#define SETTINGS_ICON_NAMES "{names}"')
    header.append(f'#define TAKEOVER_FLAG "{TAKEOVER_FLAG}"')  # a takeover app's id, for S90play
    header.append(f'#define APP_UID {APP_UID}')  # card apps' uid (app_user.c), the card's at each mount (CARD_MOUNT_M1PLUS)
    # script.c's fallback ranges: the characters a language pack's font draws
    header.append(GLYPH_FALLBACK_MACRO)
    # language.c: the keys whose English isn't V2.3's any more, so V2.3's other tables don't translate it
    header.append('#define STOCK_RELABELLED {' + ','.join(f'"{key.decode()}"' for key, _, _ in M1_LABELS) + '}')
    # script.c's cjk_dropped: V2.3's default.ttf is kept whole, so these are the CJK characters it never had, which a card
    # app's font draws (cjkcustom)
    from fontTools.ttLib import TTFont
    cmap = TTFont(io.BytesIO(cat(FONT)), lazy=True).getBestCmap()
    check(max(cmap) < 0x10000, "V2.3's default.ttf has a character above U+FFFF")  # cjk_dropped's range test
    header.append(cjk_drop_macro(cjk_drop_bits(lambda c: c not in cmap)))
    # About: the stock firmware's version on its own row, and this build's on the CFW. Version row.
    release = m1_release[0] if m1_release else VERSION
    header += [f'#define STOCK_VERSION "{stock_version}"', f'#define Q2POD_VERSION "{release}{f" dev {dev_count}" if dev else ""}"',
               # netupdate.c: the release's tag, <VERSION>-m1.<n>, which Network update and 1.8.4's notice on Home
               # (netupdate_poll, from power_poll) compare with the latest; none in any other build, which checks
               # nothing on Home and takes any tag. ponytail: strcmp orders x.y.z-m1.n while each field is one
               # digit (m1_tag in release_m1.py holds the release to that); a numeric compare when one isn't.
               f'#define Q2POD_TAG "{m1_release[0] if m1_release else ""}"',
               f'#define Q2POD_DEV {1 if dev else 0}',  # navigation.c stale_note (Q2 only: the M1's stale_heal logs nothing)
               f'#define Q2POD_REPO "{M1_REPO}"',  # netupdate.c: the repo of its releases
               f'#define Q2POD_UA "Q2Pod/{release} (https://github.com/jtliang24/q2-pod)"']  # onlinematch.c, as MusicBrainz asks
    themes, theme = m1_themes()
    header.append(f'#define THEME_N {len(themes)}')  # navigation.c setting_counts[]
    header.append(f'#define THEME_KEYS {len(theme.theme_keys(themes))}')  # navigation.c st.own[], themes.inc theme_keys[]
    (out/'stock.h').write_text('\n'.join(header)+'\n')
    m1_emit_themes(themes, theme, out)
    ps = compile_payload(out)
    payload = (out/'patch.bin').read_bytes()
    check(len(payload) < SCRATCH-BASE, 'Payload overlaps its scratch page')
    check(ps['__scratch_start'] == SCRATCH, 'Scratch state moved')
    # Map to the ELF's end, not __scratch_end: up to 1.3.8 link.ld placed only .scratch, and a static
    # outside it (coverflow.c's stock_rows, 1.3.8's headroom cache in peq.c) was an orphan .bss after it,
    # which put 1.3.8's on the heap's first page on M1. 1.3.9's link.ld takes .bss into .scratch, so the
    # two now agree; the ELF's end stays the bound if a section lands past it again.
    payload_end = max(v + m for _, (t, _, v, _, _, m, _, _) in segments((out/'patch.elf').read_bytes()) if t == 1)
    # The M1's cap is upstream's plus its own: its scratch is upstream's plus the M1's pages' (Now Playing, Home, the
    # visualizer), so M1PLUS_SCRATCH_MAX is SCRATCH_MAX and 32 KB more (1.8.1's Cover Flow letters and loader had put a
    # --dev build 324 bytes past 1.8.1's 128 KB; 1.8.8's 64 card-app slots, upstream's 192 KB). V2.3's demo maps nothing
    # above its data's end (0xa15738), and the heap starts past the payload's segment (docs/m1plus-roadmap.md, the 1.3.8
    # step), so the bound is headroom, not a neighbour.
    check(ps['__scratch_end'] <= payload_end <= SCRATCH + M1PLUS_SCRATCH_MAX, f'Scratch state exceeds its {M1PLUS_SCRATCH_MAX >> 10} KB')
    patched = bytearray(raw_demo)
    def jump(off, name): patched[off:off+8] = struct.pack('<II', 0x08000000 | (ps[name] >> 2), 0)
    for name, (address, replacement, _) in M1PLUS_HOOKS.items():
        check(syms[name] == address, f'{name}: callback address mismatch')
        check(pic_gp(patched, address) == M1PLUS_GP, f'{name}: unexpected PIC prologue or GOT base')
        jump(fileoff(patched, address), replacement)
    for name, address, replacement, words in [WM_PAINT_LEAF_M1PLUS, GRADIENT_LEAF_M1PLUS, QUEUE_LEAF_M1PLUS, FONT_GLYPH_LEAF_M1PLUS]:
        off = fileoff(patched, address)
        check(syms[name] == address and struct.unpack_from('<III', patched, off) == words, f'{name}: unexpected code')
        jump(off, replacement)
    # style_get_color's own bal style_get_gradient, returning to STYLE_COLOR_GRADIENT_RET, stays unmapped.
    from ipod import branch
    ret = m1plus_inc('STYLE_COLOR_GRADIENT_RET')
    check(struct.unpack_from('<I', patched, fileoff(patched, ret - 8))[0] ==
          branch(0x04110000, ret - 8, GRADIENT_LEAF_M1PLUS[1]), 'style_get_color: unexpected gradient call')
    for name, address in M1PLUS_PRIVATE_FUNCTIONS.items():
        if name in PIXEL_LEAVES:
            check_words(raw_demo, address, PIXEL_LEAVES[name], f'{name}: a one-pixel blend')
        else:
            check(pic_gp(raw_demo, address) == M1PLUS_GP, f'{name}: not a V2.3 PIC entry')
    for name, (words, digest) in BODIES_M1PLUS.items():
        check(sha(raw_demo[fileoff(raw_demo, M1PLUS_HOOKS[name][0]):][:4*words]) == digest, f'{name}: unexpected code')
    draw = M1PLUS_HOOKS['lcd_mem_draw_glyph'][0]
    # ringnav_speed and ringnav_mode tell config_mplayer's re-applying calls, and config_init's
    # boot one, from a choice by their return addresses: each a jalr $t9 after lw $t9, <callee's
    # GOT slot>($gp). So do ringnav_player_start and ringnav_start_queue their picks (1.6.7).
    def got_word(load): return struct.unpack_from('<I', raw_demo, fileoff(raw_demo, M1PLUS_GP + (load & 0xffff) - (0x10000 if load & 0x8000 else 0)))[0]
    for ret, callee in (('INITCONFIG_SPEED_RET', 'mclSetPlaySpeed'), ('INITCONFIG_MODE_RET', 'mclSetPlayMode'),
                        ('BOOT_MODE_RET', 'mclSetPlayMode'), ('PAGE_PICK_RET', 'start_player'),
                        ('ALBUM_PLAY_RET', 'start_player'), ('VIEW_QUEUE_RET', 'start_playqueue')):
        ret = m1plus_inc(ret)
        words = struct.unpack_from('<5I', raw_demo, fileoff(raw_demo, ret - 24))
        load = next((w for w in reversed(words[:4]) if w >> 16 == 0x8f99), 0)
        check(load and words[4] == 0x0320f809 and got_word(load) == syms[callee], f'{ret:#x}: unexpected {callee} call')
    # playlist_page's Import click, which a playlist cover's hold looks up (playlists.c pl_find): the handler
    # playlist_seconditem_layout's lw/addiu pass widget_on, its button in the page's second row.
    load, hi, call, low = struct.unpack_from('<4I', raw_demo, fileoff(raw_demo, 0x53fe4c))
    target = m1plus_inc('PLAYLIST_IMPORT_ADDR')
    check(load >> 16 == 0x8f86 and hi >> 16 == 0x8f99 and got_word(hi) == syms['widget_on'] and call == 0x0320f809 and
          low >> 16 == 0x24c6 and got_word(load) + ((low & 0xffff) ^ 0x8000) - 0x8000 == target and
          pic_gp(raw_demo, target) == M1PLUS_GP, "playlist_seconditem_layout: unexpected Import click")
    # btmenu_rows binds a row's click to btmenu_row_click ($s4) with the row as its ctx; Bluetooth Options does too.
    load, = struct.unpack_from('<I', raw_demo, fileoff(raw_demo, 0x4a4248))
    low, = struct.unpack_from('<I', raw_demo, fileoff(raw_demo, 0x4a4254))
    on, *bind = struct.unpack_from('<6I', raw_demo, fileoff(raw_demo, 0x4a42d0))
    check(load >> 16 == 0x8f94 and low >> 16 == 0x2694 and got_word(load) + (low & 0xffff) == syms['btmenu_row_click'] and
          on >> 16 == 0x8f99 and got_word(on) == syms['widget_on'] and
          bind == [0x2405010c, 0x02003825, 0x02803025, 0x0320f809, 0x02002025], "btmenu_rows: unexpected row click")
    # A card app's URL queue (m1plus_tidal.c): stock's routines and data by symbol; get_tidal_trackurl's worker and
    # its record's id (lw $a0, REC_TIDAL_ID($s3)); mclGetChangeFlag's byte.
    for name, address in APP_URL_CALLS_M1PLUS.items():
        check(syms.get(name) == address, f'{name}: not at {address:#x} in V2.3')
    for name, macro in TIDAL_DATA_M1PLUS.items():
        check(syms.get(name) == m1plus_inc(macro), f'{name}: not at {macro}')
    check(pic_gp(raw_demo, m1plus_inc('TIDAL_WORKER')) == M1PLUS_GP and
          struct.unpack_from('<I', raw_demo, fileoff(raw_demo, 0x51ddc0))[0] == 0x8e640000 | m1plus_inc('REC_TIDAL_ID'),
          'Unexpected Tidal URL worker')
    hi, _, low = struct.unpack_from('<3I', raw_demo, fileoff(raw_demo, syms['mclGetChangeFlag'] + 12))
    check(low >> 16 == 0x9042 and got_word(hi) + (low & 0xffff) - 0x10000 == m1plus_inc('MCL_CHANGED'),
          'mclGetChangeFlag: unexpected byte')
    # The unplayable skip's entry branches to the toast's jalr with next_music's slot in its delay slot (1.6.7).
    ret = m1plus_inc('UNPLAYABLE_NEXT_RET')
    entry = struct.unpack_from('<2I', raw_demo, fileoff(raw_demo, 0x4d0044))
    check(struct.unpack_from('<I', raw_demo, fileoff(raw_demo, ret - 8))[0] == 0x0320f809 and
          entry[0] == 0x10000000 | ((ret - 8 - (0x4d0044 + 4)) >> 2) & 0xffff and entry[1] >> 16 == 0x8f99 and
          got_word(entry[1]) == syms['next_music'], 'on_wm_timer_dialogresponse: unexpected unplayable skip')
    check_words(raw_demo, 0x5d957c, NET_TYPE_READS_M1PLUS, 'networkStart type test')
    check_words(raw_demo, 0x5d9888, NET_TYPE_READS_M1PLUS, 'networkStop type test')
    raw_player = cat('usr/bin/hciplayer')
    audio = patch_player(raw_player, out/'peq')
    check(sha(cat(BLUEALSA)) == BLUEALSA_SHA, 'Unexpected bluealsa')
    bluealsa = patch_bluealsa(cat(BLUEALSA))
    (out/'bluealsa').write_bytes(bluealsa)
    # A2DP's transport stays open 5 s between songs (1.3.8): V2.3's bluealsa2 starts the Q2's bluealsa
    bluealsa2 = cat(BLUEALSA2)
    check(bluealsa2.count(BT_KEEPALIVE[0]) == 1, 'Unexpected bluealsa2')
    (out/'bluealsa2').write_bytes(bluealsa2.replace(*BT_KEEPALIVE))
    # bt_usb_output's jack command, loaded in the branch's delay slot. USB uses plug:hw:1.
    jack = 'default'
    check_words(raw_demo, 0x4d5a34, (0x8f868020, 0x1000ffee, 0x24c6e874), 'Bluetooth receiver jack')
    command = f'bluealsa-aplay -D {jack} %s &\0'.encode()
    check(raw_demo[fileoff(raw_demo, 0x74e874):][:len(command)] == command, 'Unexpected Bluetooth receiver jack')
    # A connection the other side opens gets its stream in 1 s, not 30 (1.8.8): V2.3's bluetoothd is V1.39's binary
    bluetoothd = cat(BLUETOOTHD)
    check(bluetoothd.count(BT_GRACE[0]) == 1, 'Unexpected bluetoothd')
    (out/'bluetoothd').write_bytes(bluetoothd.replace(*BT_GRACE))
    (out/'watchdog').write_bytes(cat(WATCHDOG).replace(*WATCHDOG_SLEEP))
    lw = {n: 0x8f990000 | o & 0xffff for n, o in got(demo, syms).items()}
    patch_sort_digits(patched, lw, syms, ps, SORT_SITES_M1PLUS)
    patch_pinyin(patched, lw, syms, PINYIN_M1PLUS)
    for name, address, old, new in call_site_words(True, ps):
        patch_word(patched, address, old, new, CALL_SITE_PURPOSES[name])
    # The GOT load FOLDER_NAME writes, as build.py checks the Q2's: no stock word beside it names its slot.
    check(got_word(CALL_SITES['m1plus']['FOLDER_NAME'][1][2]) == syms['tk_strncpy'],
          'tk_strncpy: the GOT load written for it names another slot')
    check(got_word(CALL_SITES['m1plus']['GLYPH_ADDED'][0][1]) == syms['time_now_ms'], 'glyph_cache_add: unexpected clock')
    page, low = (w for _, w, _ in CALL_SITES['m1plus']['GLYPH_DRAW'][:2])
    check(got_word(page) + (low & 0xffff) - 0x10000 == draw, "lcd_mem_draw_glyph: the lcd's constructor stores another")
    (_, _, load), (bal_at, _, bal) = CALL_SITES['m1plus']['LOGIN_BACK']
    check(isinstance(load, int) and isinstance(bal, int) and
          got_word(load) == syms['navigator_back'] == bal_at + 4 + ((bal & 0xffff) ^ 0x8000) * 4 - 0x20000,
          'navigator_back: the GOT load or bal written for it names another function')
    fmt, (ref, addiu) = CARD_MOUNT_M1PLUS
    check(struct.unpack_from('<I', patched, fileoff(patched, ref))[0] == addiu, "Unexpected USB storage's card mount")
    at = fileoff(patched, fmt)
    check(patched[at:at+20] == CARD_MOUNT_LINE[0], "Unexpected USB storage's card mount line")
    patched[at:at+20] = CARD_MOUNT_LINE[1]  # the card mounted for card apps (q2mount)
    check(patched[at+12:at+20] == b'mnt/mmc\0', "the System Update's folder (0x756c28) overwritten")
    check((0x74ef2c + 0x8000) >> 16 == (fmt + 0x8000) >> 16, "Format's mount lines are on two GOT pages")  # one lw, its addiu
    patch_word(patched, *FORMAT_MOUNT_M1PLUS, "Format mounts the new volume for card apps")
    dmr = dlna_cover_address(patched, cat(DMR))
    for address, url in TIDAL_HTTP_M1PLUS:  # build.py's TIDAL_HTTP loop
        at = fileoff(patched, address)
        size = len(url) + 6
        check(patched[at:at+size] == b'http' + url + bytes(2), f'Unexpected Tidal address at {address:#x}')
        patched[at:at+size] = b'https' + url + bytes(1)
    # The iPod UI's private entries and the event ids its code reads (m1plus_ipod.json), as V2.3 has them.
    for name, original in m1plus_ipod.AUDIT['private_prologues'].items():
        check(M1PLUS_PRIVATE_FUNCTIONS[name] == syms[name] and
              raw_demo[fileoff(raw_demo, syms[name]):][:12].hex() == original, f'{name}: unexpected stock entry')
    for address, original in m1plus_ipod.AUDIT['event_abi_words'].items():
        check(raw_demo[fileoff(raw_demo, int(address, 16)):][:4].hex() == original, f'{address}: unexpected event ABI instruction')
    compact_code = m1plus_ipod.patch_code(patched, ps)  # the iPod UI's audited code edits
    # Single shared version literal: V2.3's updater refuses an equal firmware_v20.info version (update_firmware,
    # 0x4e16a0; docs/m1plus.md), so it carries the build tag and stock V2.3 can be flashed back. About's FW.
    # Version row reads it too; ringnav_about shows STOCK_VERSION there instead.
    check(patched.count(b'V2.3\0') == 1, 'Version literal is not unique')
    off = patched.find(b'V2.3\0')
    patched[off:off+len(version)+1] = version.encode() + b'\0'
    for rtc in [RTC_WRITE, RTC_READ, WIFI_LPS]:  # RTC_READ: V2.3's boot read is V1.39's (build.py's, ffddb65d)
        check(patched.count(rtc[0]) == 1, f'Unexpected RTC command {rtc[0]!r}')
        patched = patched.replace(*rtc)
    check(patched.count(LOCK_CLOCK_12H[0]) == 1, 'Unexpected lock clock formats')
    patched = patched.replace(*LOCK_CLOCK_12H)
    check(patched.count(HIFI_ACCOUNT[0]) == 1, "Unexpected HiFi Music sign-in titles")
    patched = patched.replace(*HIFI_ACCOUNT)
    check(re.search(r'\.pdr +PROGBITS +0+ +0*%x +0*%x ' % (pdr_off, pdr_size), run('readelf', '-SW', demo)) and
          all(p[1]+p[4] <= pdr_off for _,p in segments(patched) if p[0] == 1), '.pdr: not the audited section')
    patched[pdr_off:pdr_off+pdr_size] = bytes(pdr_size)
    append_payload(patched, payload, BASE, 'demo', (SCRATCH, (out/'patch.data').read_bytes(), payload_end-SCRATCH))
    (out/'demo').write_bytes(patched)
    # Pseudo-file round trip preserves every original inode's metadata and hardlinks.
    pseudo = out/'root.pseudo'
    run('unsquashfs','-pf',pseudo,sq)
    p = pseudo.read_bytes()
    # mksquashfs takes "/" from the source dir, not the pseudo file; carry stock values over.
    root = re.search(rb'^/ D (\d+) (\d+) (\d+) (\d+)$',p,re.M)
    root = need(root, 'Missing root pseudo inode')
    t,mode,uid,gid = (x.decode() for x in root.groups())
    rootargs = ['-root-time',t,'-root-mode',mode,'-root-uid',uid,'-root-gid',gid]
    # Paths are passed through a shell by mksquashfs F entries; quote them explicitly.
    def inode(p, path): return re.search(rb'^'+re.escape(path)+rb' R (\d+) (\d+) (\d+) (\d+) .+$',p,re.M)
    def swap_inode(p, path, src):
        line = inode(p, path)
        line = need(line, f'Missing {path.decode()} pseudo inode')
        return p[:line.start()]+path+b' F '+b' '.join(line.groups())+b' cat '+shlex.quote(str(src)).encode()+p[line.end():]
    s90play = cat(S90PLAY)
    check(s90play.count(BOOT_HOOK[0]) == 1 and s90play.count(REMOTE_HOOK[0]) == 1, 'Unexpected S90play')
    s90play = s90play.replace(*BOOT_HOOK)
    check(s90play.count(ROCKBOX_CHARGE_M1PLUS[0]) == 1, 'Unexpected Rockbox charge line')
    s90play = s90play.replace(*ROCKBOX_CHARGE_M1PLUS)
    check(s90play.count(LOG_HOOK[0]) == 1, 'Unexpected demo loop')
    if dev:
        s90play = s90play.replace(*REMOTE_HOOK).replace(*LOG_HOOK)
    # V2.3 keeps its own Bluetooth metadata. The Q2 helper and its lifecycle are absent.
    s90play = re.sub(rb'^ +(?:/usr/bin/q2mpris .*|mkdir -m 700 -p /tmp/q2-bt .*|rm -f /tmp/q2-bt/nowplaying|'
                     rb'kill \$! 2>/dev/null; wait \$! 2>/dev/null)\n', b'', s90play, flags=re.M)
    (out/'S90play').write_bytes(s90play)
    s11logo = cat(S11LOGO)
    check(s11logo.count(LOGO_HOOK[0]) == 1, 'Unexpected S11logo_display_shell')
    (out/'S11logo').write_bytes(s11logo.replace(*LOGO_HOOK))
    for path, hook in ((SD_MOUNT, SD_MOUNT_HOOK), (WIFI_CONNECT, M1PLUS_WPA_HOOK), (PASSWD, PASSWD_HOOK), (GROUP, GROUP_HOOK)):
        script = cat(path)
        check(script.count(hook[0]) == 1, f'Unexpected {path}')
        (out/path.rsplit('/', 1)[-1]).write_bytes(script.replace(*hook))
    # assets/boot-logo.jpg is 320x375: an M1 Plus build without --logo keeps V2.3's own splash.
    logo_source = 'stock' if logo == ROOT/'assets/boot-logo.jpg' else 'custom'
    if logo_source == 'stock':
        logo_data = cat('release/assets/default/raw/images/xx/logo.jpg')
    else:
        logo_data = logo.read_bytes()
    check(jpeg_size(logo_data) == expected_logo, f'Logo must be {expected_logo[0]}x{expected_logo[1]} like the stock splash')
    # Package exactly the validated bytes, even if the input is edited during compression.
    logo_target = out/'logo.jpg'
    logo_target.write_bytes(logo_data)
    for path, src in ((b'release/bin/demo', out/'demo'), (b'usr/bin/hciplayer', out/'peq/hciplayer'),
                      (BLUEALSA.encode(), out/'bluealsa'), (BLUEALSA2.encode(), out/'bluealsa2'), (BLUETOOTHD.encode(), out/'bluetoothd'),
                      (WATCHDOG.encode(), out/'watchdog'), (S90PLAY.encode(), out/'S90play'), (S11LOGO.encode(), out/'S11logo'),
                      (SD_MOUNT.encode(), out/'add_removesd.sh'), (WIFI_CONNECT.encode(), out/'wifi_connect.sh'),
                      (PASSWD.encode(), out/'passwd'), (GROUP.encode(), out/'group'),
                      (b'release/assets/default/raw/images/xx/logo.jpg', logo_target)):
        p = swap_inode(p, path, src)
    # New inodes, each with its stock image's metadata, as build.py adds them: the Coverflow icons, the Library's
    # and Streaming's rows' icons (drawn in assets/icons/, or a copy of the V2.3 image named), Home's card art, arrows
    # and placeholder, and the helpers.
    xx = 'release/assets/default/raw/images/xx/'
    mapping = dict(
        shuffle='pset_playmode.png', scrobble='drop_wifi.png', podcasts='dlna.png',
        audiobooks='playset_foldercover.png',
        longsongs='system_time.png', era='genre.png')
    icons = {n: ('system_language.png', (ROOT/'assets/icons'/n).read_bytes()) for n in ICONS}
    drawn = ('podcasts', 'audiobooks')
    icons.update({f'local_{n}.png': (like, (ROOT/'assets/icons'/f'local_{n}.png').read_bytes() if n in drawn
                                     else cat(xx+like)) for n, like in mapping.items()})
    for n in ('radio',):  # a station's Now Playing art (station.c station_art)
        icons[f'stream_{n}.png'] = ('tidal.png', (ROOT/'assets/icons'/f'stream_{n}.png').read_bytes())
    # V2.3's rows draw a 40 px icon (list_row_core) where V1.32's drew 52: the drawn ones at its size.
    for n in drawn:
        like, data = icons[f'local_{n}.png']
        icons[f'local_{n}.png'] = (like, sized_art(data, 40))
    # V1.32's Local Music icons Ratings and Most Played name, which V2.3 lacks: its Favourites and
    # Frequent cards' art at the rows' size.
    # The Library's Search row (2.1.1) names V1.39's title-bar glass, which V2.3 lacks: its own, unscaled on the rows' 40 px.
    icons['navbar_search.png'] = ('search.png', imagemagick('png:-', '-background', 'none', '-gravity', 'center',
                                                            '-extent', '40x40', *PNG_OUT, data=cat(xx+'search.png')))
    icons['local_era.png'] = ('pset_playmode.png', sized_art(cat(xx+'genre.png'), 40))
    icons['local_fav.png'] = ('pset_playmode.png', sized_art(cat(xx+'fav.png'), 40))
    icons['local_frequentplay.png'] = ('pset_playmode.png', sized_art(cat(xx+'many.png'), 40))
    # The iPod Home (ipod-ui 4.5): each Carousel card's art, its role's V2.3 Home card art at 190 px, pressed too, and the
    # Shortcut card's own; the carousel's arrows; Split's placeholder at the panel's width (coverflow.c HOME_PLACEHOLDER).
    for row, art in m1plus_ipod.HOME_CARD_ART.items():
        for s in ('', '_down'):
            icons[f'home_card_{row}{s}.png'] = (f'{art}{s}.png', sized_art(cat(f'{xx}{art}{s}.png'), m1plus_ipod.CARD_ART))
    for s in ('', '_down'):
        icons[f'home_card_rockbox{s}.png'] = (f'fav{s}.png', m1plus_ipod.home_card_shortcut(down=bool(s)))
    for n in ('home_left', 'home_right'):
        icons[f'{n}.png'] = ('arrow_left_n.png', m1plus_ipod.home_arrow(n))
    disc = (ROOT/'assets/icons/default_album_home.png').read_bytes()
    icons['default_album_home.png'] = ('defaultcover.png', sized_art(disc, m1plus_ipod.ipod.UI_W))
    # Cover Flow's and a card app's missing art (PLACEHOLDER), at a Cover Flow texture's side as build.py's
    icons['default_album_flow.png'] = ('defaultcover.png', sized_art(disc, 160))
    icons['row_stream_config.png'] = ('pset_playmode.png', sized_art(cat(xx+'sset_netservice.png'), 40))
    icons['bar_back.png'] = ('bar_play.png', m1plus_ipod.back_chevron())  # the status bar's back chevron (ipod-ui 4.2)
    icons['stream_airplay.png'] = ('airplay.png', cat(xx+'airplay.png'))
    # the card apps' rows on the Q2 Pod page (addon.c), at V2.3's 40 px
    icons['stream_app.png'] = ('tidal.png', sized_art((ROOT/'assets/icons/stream_app.png').read_bytes(), 40))
    # the Library's Apps and App Store rows (m1plus_nav_library.c): the card app's disc at 40 px, V2.3's Update icon
    icons['local_apps.png'] = ('system_language.png', icons['stream_app.png'][1])
    icons['local_games.png'] = ('system_language.png', sized_art((ROOT/'assets/icons/local_games.png').read_bytes(), 40))
    icons['local_store.png'] = ('system_update.png', cat(xx+'system_update.png'))
    added = []
    ui = 'release/assets/default/raw/ui/'
    helper_items = {
        ui+m1plus_ipod.PLAYING_STOCK: (ui+m1plus_ipod.PLAYING_PAGE, m1plus_ipod.playing_stock(cat(ui+m1plus_ipod.PLAYING_PAGE))),  # Centred Now Playing (ipod-ui 4.6)
        ui+m1plus_ipod.PLAYING_ORIGINAL: (ui+m1plus_ipod.PLAYING_PAGE, m1plus_ipod.playing_stock(cat(ui+m1plus_ipod.PLAYING_PAGE), original=True)),  # Centred 1.x
        HELPER: (HELPER_LIKE, compile_helper(out, cat, 'video', 'q2video', HELPER_LIBS)),
        SCROBBLE_CA: ('etc/hosts', (ROOT/'assets/scrobble-ca.pem').read_bytes()),
        # the licence, and the notice its additional terms keep with stereo.c (DSE); the rooms and their notices are unported
        'etc/q2-pod-license.txt': ('etc/hosts', (ROOT/'LICENSE').read_bytes()),
        'etc/dse-notice.txt': ('etc/hosts', (ROOT/'assets/surround/dse-notice.txt').read_bytes()),
        Q2MOUNT: ('etc/init.d/S20urandom', Q2MOUNT_SH),  # an executable script's, as build.py's
        S12USBCHARGE: ('etc/init.d/S20urandom', S12USBCHARGE_M1PLUS),
        BOOT: (HELPER_LIKE, compile_helper(out, cat, 'boot', 'q2boot', HELPER_LIBS[:1])),
        **({REMOTE: (HELPER_LIKE, compile_helper(out, cat, 'remote', 'q2remote', HELPER_LIBS[:1]))} if dev else {})
    }
    for path, (like, data) in {**{xx+n: (xx+l, d) for n, (l, d) in icons.items()}, **helper_items}.items():
        stock = inode(p, like.encode())
        check(stock is not None, f'Missing stock inode for {path}')
        name = path.rsplit('/', 1)[-1]
        if path not in (HELPER, BOOT, REMOTE): (out/name).write_bytes(data)  # package the hashed bytes, as the logo
        path = path.encode()
        entry = path+b' F '+b' '.join(stock.groups())+b' cat '+shlex.quote(str(out/name)).encode()+b'\n'
        at = p.index(b'# START OF DATA')  # definitions precede the embedded data
        p = p[:at]+entry+p[at:]
        added.append([path, b'R', *stock.groups()])
    removed = []
    to_remove = STOCK_EQ + OBSOLETE
    for path in to_remove:
        line = re.search(rb'^'+re.escape(path.encode())+rb' R .+\n', p, re.M)
        if line is None and path in STOCK_EQ:
            continue
        line = need(line, f'Missing stock inode {path}')
        removed.append(line.group().split()[:6])
        p = p[:line.start()]+p[line.end():]
    # V2.3 ships the same setuid BusyBox and thttpd log setting as V1.39.
    line = need(inode(p, BUSYBOX), 'Missing busybox pseudo inode')
    check(line[2] == b'4755', 'Unexpected busybox mode')
    stock_row = line.group().split()[:6]
    removed.append(stock_row)
    added.append([*stock_row[:3], b'755', *stock_row[4:]])
    p = p[:line.start(2)]+b'755'+p[line.end(2):]
    changed_assets = {}
    # V2.3's default.ttf gains Vietnamese's letters as the Q2's does (font_letters): its combining marks and the bases'
    # boxes are V1.36's, give or take a unit, so the marks' offsets hold. Its curly quotes and hearts are V1.36's too,
    # so font_quotes maps the quotes to the straight glyphs and fits ♡ to ♥, as on the Q2. V2.3's libtag.so is V1.39's
    # (bed4f264), so its ID3v2 frames take the Q2's three words (patch_id3_frames, 1.9.9's 2b3769c5).
    patch_list = [(TAG_C, patch_m4b_cover, 'libtag_c.so.2.0.1'), (TAGLIB, patch_id3_frames, 'libtag.so.2.0.1'), (DMR, lambda d: dmr, 'libdmr_notqplay.so'), (FONT, lambda d: font_letters(font_quotes(d)), 'default.ttf'),
                  (BLUEALSA_APLAY, lambda d: patch_bt_receive(d, jack), 'bluealsa-aplay'),
                  (DEFAULT_CONFIG, lambda d: default_config(d, M1PLUS_CONFIG_EDITS), 'config.ini'),
                  (THTTPD_CONF, lambda d: d.replace(*THTTPD_HOOK), 'thttpd.conf'),
                  *((w, lambda d, w=w: web_page(w, d), w.rsplit('/', 1)[-1]) for w in WEB)]
    for path, fix, name in patch_list:
        original = cat(path)
        data = fix(original)
        (out/name).write_bytes(data)
        p = swap_inode(p, path.encode(), out/name)
        changed_assets[path] = dict(original_sha256=sha(original), sha256=sha(data))
    # Wi-Fi transfer file manager (docs/internals.md#wi-fi-transfer): V2.3 ships the Q2's five stock CGIs,
    # which pass a request's path or filename to system() inside shell commands, so a name with $(...) runs
    # as root. q2cgi replaces all five, as on the Q2: one script over every cgi-bin/*.cgi inode.
    q2cgi = m1_q2cgi((ROOT/'assets/web/q2cgi').read_bytes())
    (out/'q2cgi').write_bytes(q2cgi)
    for n in ('create', 'delete', 'list', 'download', 'upload'):
        path = 'usr/share/web/cgi-bin/%s.cgi' % n
        changed_assets[path] = dict(original_sha256=sha(cat(path)), sha256=sha(q2cgi))
        p = swap_inode(p, path.encode(), out/'q2cgi')
    # The iPod UI's pages (docs/m1plus-ipod-ui.md Phase 3), then every page with Chinese text given in English
    # (english_ui, after the rewrite, which takes stock's bytes): only a page an edit changed is swapped in.
    chinese = {rel for rel in re.findall(r'/raw/ui/(.+\.bin)$', run('unsquashfs', '-l', sq), re.M) if
               CJK.search(cat('release/assets/default/raw/ui/' + rel).decode('utf-8', 'replace'))}
    check(chinese, 'No Chinese UI text found')
    for rel in sorted(set(m1plus_ipod.UI_ASSETS) | chinese | set(M1_PAGES)):
        path = 'release/assets/default/raw/ui/' + rel
        original = cat(path)
        data = (m1plus_ipod.patch_asset(rel, original) if rel in m1plus_ipod.UI_ASSETS else
                M1_PAGES[rel](cat('release/assets/default/raw/ui/' + M1_T9[0]) if rel in M1_T9 else original)
                if rel in M1_PAGES else original)
        if rel in chinese:
            data = m1_english_ui(rel, data)
        if data == original:
            continue
        target = out/'ui'/rel; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
        p = swap_inode(p, path.encode(), target)
        changed_assets[path] = dict(original_sha256=sha(original), sha256=sha(data))
    # ... and stock's English labels (M1_LABELS).
    path = 'release/assets/default/raw/strings/en_US.bin'
    original = cat(path)
    data = relabel(original, M1_LABELS)
    (out/'en_US.bin').write_bytes(data)
    p = swap_inode(p, path.encode(), out/'en_US.bin')
    changed_assets[path] = dict(original_sha256=sha(original), sha256=sha(data))
    # ... and its styles (4.1): the rows the selection bar shows through, and the press greys.
    for rel in m1plus_ipod.AUDIT['styles']:
        path = 'release/assets/default/raw/styles/' + rel
        original = cat(path)
        data = m1plus_ipod.patch_style(rel, original)
        check(data != original, f'{path}: the audited edits changed nothing')
        target = out/'styles'/rel; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
        p = swap_inode(p, path.encode(), target)
        changed_assets[path] = dict(original_sha256=sha(original), sha256=sha(data))
    # ... and its status bar's images (4.2): V2.3's play state, Bluetooth and Wi-Fi glyphs as the iPod's slim ones.
    for n in m1plus_ipod.AUDIT['status_icons']:
        path = 'release/assets/default/raw/images/xx/' + n
        original = cat(path)
        data = m1plus_ipod.status_icon(n, original)
        target = out/'status'/n; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
        p = swap_inode(p, path.encode(), target)
        changed_assets[path] = dict(original_sha256=sha(original), sha256=sha(data))
    # ... and Now Playing's controls (4.6): V2.3's heart, play mode, More and queue glyphs as the iPod's quiet ones.
    for n in m1plus_ipod.AUDIT['quiet_icons']:
        path = 'release/assets/default/raw/images/xx/' + n
        original = cat(path)
        data = m1plus_ipod.quiet_icon(n, original)
        target = out/'quiet'/n; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
        p = swap_inode(p, path.encode(), target)
        changed_assets[path] = dict(original_sha256=sha(original), sha256=sha(data))
    # ... and the unticked ring (V064m pass): V2.3's without the black disc under it, as the Q2's, so Light Mode flips it.
    for n in m1plus_ipod.AUDIT['clear_icons']:
        path = 'release/assets/default/raw/images/xx/' + n
        original = cat(path)
        data = m1plus_ipod.clear_icon(n, original)
        target = out/'clear'/n; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
        p = swap_inode(p, path.encode(), target)
        changed_assets[path] = dict(original_sha256=sha(original), sha256=sha(data))
    # Shanling's outdated OpenSSL, curl, zlib and the rest, rebuilt from upstream (docs/third-party.md), as build.py's
    p, thirdparty = m1_thirdparty().install(p, out, cat, swap_inode, sq)
    pseudo.write_bytes(p)
    (out/'empty').mkdir(exist_ok=True)
    newsq = out/'rootfs.squashfs'
    epoch = struct.unpack_from('<I',sq.read_bytes(),8)[0]
    run('mksquashfs',out/'empty',newsq,'-pf',pseudo,'-noappend','-comp','lzo',
        '-b','131072','-Xcompression-level','9','-tailends','-mkfs-time',epoch,*rootargs,'-processors','1','-no-progress')
    # All inodes, including demo and the logo, keep name/type/mtime/mode/uid/gid (sizes/offsets shift).
    def inodes(image):
        text = subprocess.check_output(['unsquashfs','-pf','-',str(image)]).split(b'\n# START OF DATA')[0]
        return sorted(l.split()[:6] for l in text.splitlines() if l and not l.startswith(b'#'))
    check(inodes(newsq) == sorted([i for i in inodes(sq) if i not in removed]+added),
          'Repacked rootfs metadata differs from stock')
    blobs['recovery-update/rootfs.squashfs'] = newsq.read_bytes()
    # Stock image proves this size fits; do not enlarge beyond its padded size, and keep upstream's floor
    # (ROOTFS_FREE_MIN) free under it, as build.py does.
    check_rootfs_size(len(blobs['recovery-update/rootfs.squashfs']), sq.stat().st_size)
    blobs['firmware_v20.info'] = (f'{model}\n{version}\n'+''.join(
        hashlib.md5(blobs[n]).hexdigest()+'  '+n+'\n' for n in [
            'recovery-update/xImage','recovery-update/rootfs.squashfs'])).encode()
    out_archive = out/archive_name
    with tarfile.open(out_archive,'w',format=tarfile.GNU_FORMAT) as t:
        for m in meta:
            data = blobs.get(m.name)
            if data is not None: m.size=len(data)
            t.addfile(m,io.BytesIO(data) if data is not None else None)
    manifest = dict(model=model, input_sha256=input_sha, stock_demo_sha256=M1PLUS_DEMO_SHA,
        source_sha256=source, demo_sha256=sha(patched), patch_sha256=sha(payload),
        update_sha256=sha(out_archive.read_bytes()), rootfs_sha256=sha(newsq.read_bytes()),
        kernel_sha256=sha(blobs['recovery-update/xImage']), patch_bytes=len(payload), ring_step_pixels=RING_STEP,
        audio_extension_calls=[dict(address=hex(a), original=f'{o:#010x}', replacement=hex(n)) for name, a, o, n in call_site_words(True, ps) if name == 'AUDIO_EXTENSION_CALLS' and n != o],
        version=version, **({'release': m1_release[0]} if m1_release else {}), dev=dev, **({'dev_count': dev_count} if dev else {}), update_repo=M1_REPO, peq=audio, bluealsa_sha256=sha(bluealsa), q2video_sha256=sha((out/'q2video').read_bytes()), q2boot_sha256=sha((out/'q2boot').read_bytes()), **({'q2remote_sha256': sha((out/'q2remote').read_bytes())} if dev else {}), compact_code=compact_code, changed_assets=changed_assets, thirdparty=thirdparty, logo_sha256=sha(logo_data), logo_source=logo_source,
        patch_symbols={n:hex(v) for n,v in ps.items() if n.startswith('stock_')},
        tools={t:run(t,'--version').splitlines()[0] for t in ['clang','ld.lld','llvm-objcopy']} |
              {'imagemagick': imagemagick('-version', data=b'').decode().splitlines()[0]})
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({k:manifest[k] for k in ['update_sha256','patch_bytes','version']},indent=2))
