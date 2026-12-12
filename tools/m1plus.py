#!/usr/bin/env python3
"""The M1 Plus target: its V2.1 tables and its own build pipeline, beside upstream's tools/build.py.

build.py keeps upstream's Q2 code; its build() hands an M1 Plus input to build() here
(docs/m1plus-roadmap.md U1). The pipeline reuses build.py's helpers and tables where V2.1 matches the Q2's stock
(V1.36 since upstream 1.8.1; V2.1 is V1.32's twin, as the comments here name it), and every V2.1 address here was
found in V2.1's own code."""
import hashlib, io, json, re, shlex, struct, subprocess, tarfile, zipfile
from typing import Any, cast
from build import (ROOT, NAVIGATION, TIMEZONES, TIMEZONE_ORDER, VERSION, TAG, BASE, SCRATCH, SCRATCH_MAX, RING_STEP, FLAGS, FUNCTIONS, GLOBALS, CONTEXT_DATA, HELPER,
                   HELPER_LIKE, HELPER_LIBS, BOOT, REMOTE, S90PLAY, TAKEOVER_FLAG, BOOT_HOOK, S11LOGO, LOGO_HOOK,
                   REMOTE_HOOK, LOG_HOOK, BLUEALSA, BLUEALSA2, BT_KEEPALIVE, BLUETOOTHD, BT_GRACE, SCROBBLE_CA, WATCHDOG, WATCHDOG_SLEEP, RTC_WRITE, WIFI_LPS, ICONS,
                   STOCK_EQ, OBSOLETE, TAG_C, WEB, FONT, append_payload, check, check_rootfs_size, need, dev_build, dev_tag, fileoff, jpeg_size, patch_bluealsa,
                   font_letters, font_quotes, patch_web, run, segments, sha, source_sha256, symbols, DEFAULT_CONFIG, default_config,
                   APP_UID, GLYPH_FALLBACK_MACRO, Q2MOUNT, Q2MOUNT_SH, SD_MOUNT, SD_MOUNT_HOOK, WIFI_CONNECT, PASSWD,
                   PASSWD_HOOK, GROUP, GROUP_HOOK, CARD_MOUNT_LINE, CJK, ENGLISH, ENGLISH_IN,
                   LABELS, relabel)

MODEL = 'Shanling M1 Plus'
M1PLUS_BIN_SHA = '1ccb4667e3e9bdf9a35be4dc58d09b898ca53c5fd58396b7667fb91fe895f925'
M1PLUS_ZIP_SHA = 'db7bdbc42ffe6d5c1e3fdca9363edb78a01898b9a725c34793394cf6abfa33c0'
M1PLUS_DEMO_SHA = '29e23119bc2a0f153f3ea0ba942a39754d1aab0879c1040fae2269df8bd9b3f1'
M1PLUS_GP = 0xa03ed0
# V2.1 keeps the supplicant's credential permissions without Q2's rescan watcher.
M1PLUS_WPA_HOOK = (b'\twpa_supplicant -Dnl80211', b'\tumask 077\n\tchmod 600 $WPA_CONF\n\twpa_supplicant -Dnl80211')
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

def m1_dev_tag(number):
    return dev_tag(number)[:-1] + 'm'

INPUTS = {M1PLUS_ZIP_SHA: ('M1 Plus Firmware V2.1/update.bin', M1PLUS_BIN_SHA), M1PLUS_BIN_SHA: (None, M1PLUS_BIN_SHA)}
# Stock routines only the M1 Plus payload calls, beside build.py's FUNCTIONS (compile_common merges them).
M1PLUS_FUNCTIONS = {
 'm1_home_click': ('int', 'void *, event_t *'),
 'main_loop_queue_event': ('int', 'void *, const void *'),  # card-player touch requests
 'toolsThumbSpecCover': ('int', 'const char *, const char *, int, int'),
 'set_hscroll_label_attribute': ('void', 'widget_t *'),
 'label_set_line_wrap': ('int', 'widget_t *, int'),
 # Home's art (ipod-ui 4.5): image_manager_unload_bitmap_by_name (patch/m1plus_nav_shims.c) is V2.1's lookup by name, which
 # copies the cached bitmap_t, then its unload of that bitmap's entries
 'image_manager_lookup': ('int', 'image_manager_t *, const char *, void *'),
 'image_manager_unload_bitmap': ('int', 'image_manager_t *, void *'),
 # its four corner radii, the width and the edges (0xffff all), as V1.32's wrapper (0x63d034) passes them
 'canvas_stroke_rounded_rect_ex': ('int', 'canvas_t *, const void *, const void *, const void *, unsigned, unsigned, unsigned, unsigned, unsigned, unsigned'),
 # the library scan's count at the M1's 65,000-song limit (m1plus_scan_room.c; upstream dropped its own at 1.8.1)
 'toolsGetMusicNum': ('int', 'void'),
 'widget_add_child': ('int', 'widget_t *, widget_t *'),
 'widget_remove_child': ('int', 'widget_t *, widget_t *'),  # out of its parent, not destroyed
 'widget_get_window': ('widget_t *', 'widget_t *'),
 # V2.1's Lock screen page: its pick of picture index (lockscreen.c lockscreen_page)
 'saver_pick': ('int', 'widget_t *, int'),
 # V2.1's Play mode page's other two calls (0x49fc88): the M1 Plus's config_playmode (patch/peq.h)
 'notifyPlayMode': ('int', 'void'),
 'dmrSendPlayMode': ('int', 'int'),
 'volume_refresh': ('void', 'widget_t *'),  # the volume dialog shows the output's level
 'text_edit_set_select': ('int', 'widget_t *, unsigned, unsigned'),  # the M1 Plus's edit_set_select (patch/m1plus_peq.h)
 'navigator_replace': ('int', 'const char *'),  # Tidal's login in its main page's place (m1_tidal_login)
 # a System row's icon and label name by its syssetMenu id, -1 past the menu (Controls' Double Tap to Turn On)
 'get_systemset_showinfo': ('int', 'int, char *'),
 # Delete Playlist's ticked rows (m1plus_nav_playlist_delete.inc): pvec_selectrecord, a libcstl vector of int
 # (1 ticked), as V2.1's own select_recordempty (1 when none is) and batch_delete_file walk it
 'select_recordempty': ('int', 'void'),
 'vector_size': ('unsigned', 'void *'),
 'vector_at': ('void *', 'void *, unsigned'),
}
WM_PAINT_LEAF_M1PLUS = ('window_manager_paint', 0x677b44, 'ringnav_wm_paint', (0x10800009, 0, 0x8c820088))
# style_get_gradient (docs/m1plus-ipod-ui.md 4.1) is the Q2's leaf again: beqz a0; nop; lw v0, 0(a0), then the
# style vtable's get_gradient (+0x18) tail-called. style_get_color's own bal to it returns to
# STYLE_COLOR_GRADIENT_RET (offsets.inc), which the payload's leaf tells apart.
GRADIENT_LEAF_M1PLUS = ('style_get_gradient', 0x659f9c, 'ringnav_style_gradient', (0x10800009, 0, 0x8c820000))
BLUEALSA_SHA = '0a4ffb7cc8207a46a3568440c5f31022b7125befd164e2f1af52537340a9892a'  # the same binary in Q2 V1.32 and M1 Plus V2.1
# V2.1 also reads the RTC back each time demo starts (platform_init's toolsGetRtcTime), local time
# too: it reads UTC as well, or every start would shift the clock by the zone's offset.
RTC_READ_M1PLUS = (b'hwclock -s\0\0', b'hwclock -su\0')
# V2.1's lock clock formats: its 12-hour clock_time pair written as the 24-hour one (build.py's until 2.0.0, whose
# V1.39 lock clock is 24-hour only).
LOCK_CLOCK_12H = (b'hh:mm\0\0\0HH:TT\0', b'hh:mm\0\0\0H:mm\0\0')
# HiFi Music's sign-in and account pages' title and Register button, which V2.1 sets from literals in its code
# (widget_set_text_utf8 in dialog_userlogin_page_init and dialog_userlogout_page_init): Account and Sign Up, in place.
HIFI_ACCOUNT = (b'navbar_signin_style\0' + '注册\0\0用户登录\0'.encode(), b'navbar_signin_style\0Sign Up\0Account\0\0\0\0\0\0')
# Call-site patches: stock calls and words the payload replaces, per model, each found in that model's
# own demo (docs/m1plus-roadmap.md section 4). Each entry is (address, original word, replacement): a str
# replacement is a jal to that payload symbol, None pins the word unchanged. A model without an entry
# leaves that behaviour stock. build.py applies the Q2's with upstream's own code; build() here applies
# the M1's; test/m1plus/build.py and test/m1plus/patch.py read both.
CALL_SITES: dict[str, dict[str, tuple[tuple[int, int, int | str | None], ...]]] = {
    'q2': {
        'AB_X_CALLS': tuple((a, 0x04110000 | ((0x53b9d8-a-4)//4 & 0xffff), 'ringnav_ab_x') for a in (0x53bb78, 0x53bbf4, 0x53bc04)),
        'TABLE_LOAD_CALL': ((0x5dcdac, 0x0320f809, 'ringnav_table_load'),),
        'COVERINFO_CALL': ((0x493708, 0x0320f809, 'app_coverinfo_call'),),
        # albumcoverinfo_init's and foldercoverinfo_init's jalr _deque_push_back -> jal ringnav_cover_push (1.7.6)
        'COVER_PUSH': ((0x4f79b8, 0x8f99f7f8, None), (0x4f79c4, 0x0320f809, 'ringnav_cover_push'),
                       (0x4f7b64, 0x8f99f7f8, None), (0x4f7b6c, 0x0320f809, 'ringnav_cover_push')),
        'HSCROLL_LULL': ((0x5fb958, 0x0320f809, 'ringnav_hscroll_lull'),),
        'HSCROLL_ONCE': ((0x5fb870, 0x1440002f, 0x1000002f),),
        # config_init's bal config_playmode becomes jal ringnav_bootmode, which keeps the saved queue
        # while it applies the boot play mode, and reads Artists.
        'BOOT_MODE_CALL': ((0x504188, 0x0411e963, 'ringnav_bootmode'),),
        # Stock init builds the Songs view (0x4af8ac); it calls the stock Albums tab click handler
        # (0x4aeb1c) instead, which sets the tab state, queries the artist's albums and builds them.
        'ARTIST_ALBUMS': ((0x4b12bc, 0x2739f8ac, 0x2739c7ec), (0x4b12c0, 0x0411f97a, 0x0411f705)),
        # mclNextSong's bal mcl_shuffle_pick; the payload calls the stock pick, then applies a pending
        # Play next. Its delay slot (a0=1) stays.
        'SHUFFLE_CALL': ((0x5c0870, 0x0411e7d7, 'ringnav_shuffle'),),
        # Hold Return: only on_wm_keylong_fun's final Home call (bal) changes; all stock gates and its
        # release guard precede it (docs/ipod.md#hold-return).
        'HOLD_RETURN': ((0x4f29cc, 0x0411117c, 'compact_now_playing'),),
        # device_standby's bal awake_screen after the resume from Standby becomes li $v0, 1: the screen
        # stays dark, so the resuming key acts as it does dark (Play plays, centre wakes).
        'STANDBY_WAKE': ((0x5024b4, 0x0411ff26, 0x24020001),),
        # checkBluetoothStatus' jalr player_save_start once a headset's A2DP comes up (a0 0: the queue
        # restarts unpaused, whatever it was doing) (docs/internals.md#resume-on-connect).
        'BT_CONNECT_START': ((0x4fdcbc, 0x0320f809, 'ringnav_bt_connect_start'),),
        # check_mem_thd (platform_init's detached thread) returns at once: it never opens drop_caches,
        # writes 3 to it or wakes each second. lui/addiu $gp -> jr $ra; move $v0,$zero.
        'DROP_CACHES': ((0x51cd00, 0x3c1c0052, 0x03e00008), (0x51cd04, 0x279cdde0, 0x00001025)),
        # player_parsecover_thd's jalr toolsGetExternCover (Now Playing's folder art, after its embedded
        # art failed) becomes jal coverflow_player_cover, which gives ffmpeg what stock's decoder refuses.
        'PLAYER_COVER': ((0x51dccc, 0x0320f809, 'coverflow_player_cover'),),
        # platform_init's control thread start: install callbacks before it discovers boot connections,
        # and config_bt_init's reset moves before it too (1.3.8, in place of 1.2.9's BT_POWER).
        'BT_INIT': ((0x51d248, 0x0320f809, 'headset_bt_init'),),
        'BT_PARAMS': ((0x4fe1e4, 0x0411f5ef, 0),),
        # openBluetooth's jalr btctl_device_status_callback registers headset_bt_status instead, and
        # autoLinkBluetooth's bal checkPairDev also skips while the link list holds a connected link.
        'BT_STATUS': ((0x4fa700, 0x0320f809, 'headset_status_register'),),
        'BT_AUTOLINK': ((0x4fbf2c, 0x0411fd04, 'headset_bt_autolink'),),
        # toolsLoadAllFile's existing-song check, folder scans only.
        'SCAN_REFRESH': ((0x5dc4d8, 0x0411fd8d, 'ringnav_scan_refresh'),),
        'SCAN_SUBFOLDER': ((0x5dc5d0, 0x0320f809, 'ringnav_scan_subfolder'),),
        'SCAN_RELIST': ((0x5dc5fc, 0x0411e7c8, 0),),
        'WIFI_NAME_CALLS': ((0x5c376c, 0x0320f809, 'wifi_name_scan'),
                            (0x5c2bac, 0x0411fac3, 'wifi_name_scan'),
                            (0x5c4f20, 0x0320f809, 'wifi_name_close'),
                            (0x5c5094, 0x0320f809, 'wifi_name_close')),
        'KEY_EMITTED': ((0x6b3ac8, 0x24020001, 0x8ea20000),),
        'DISC_ROWS': ((0x4a8d6c, 0x0411fc75, 'ringnav_album_row'),
                      (0x538ca4, 0x0411fdb0, 'ringnav_songlist_row')),
        # Folder row names are text, not printf formats ("99% Invisible" crashes stock's formatter):
        # tk_snprintf becomes tk_strncpy of record->name, 511 bytes and the terminator.
        'FOLDER_NAME': ((0x532cb0, 0x24050200, 0x240601ff), (0x532cbc, 0x8f99a7c4, 0x8f99b200),
                        (0x532cc4, 0x8e260008, 0x8e250008)),
        # player_get_id3info's jalr strcpy of the parsed path: a CUE track without sheet tags takes its file's.
        'ID3_PATH': ((0x51f5d0, 0x0320f809, 'ringnav_id3_path'),),
        # The Now Playing timer's jalr scroll_view_scroll_to, its lyric follow: whole rows at the top.
        'LYRIC_FOLLOW': ((0x53d6e4, 0x0320f809, 'ringnav_lyric_follow'),),
        # The page refresh's bal to the lyric row builder: the lyrics keep their place on a refresh.
        'LYRIC_ROWS': ((0x53d10c, 0x0411f95b, 'ringnav_lyric_rows'),),
        # Stock's .lrc loader's jalr fopen: a copy that ringnav_lyric reads again, as a tag's.
        'LYRIC_OPEN': ((0x5bc30c, 0x0320f809, 'ringnav_lrc_open'),),
        # parse_albumcovertask_thd's jalr toolsGetAlbumCover calls: Ogg pictures through ffmpeg.
        'GRID_COVER': ((0x4f863c, 0x0320f809, 'coverflow_album_cover'), (0x4f9738, 0x0320f809, 'coverflow_folder_cover'),
                       (0x4f97f4, 0x0320f809, 'coverflow_grid_cover')),
        # 1.8.8's PNG_GUARDS: each jalr png_init_io after a libpng _setjmp -> jal its guard (coverflow.c), in the
        # embedded-PNG reader (0x5c91bc) and toolsGrayPngConvRgbPng's read and write (0x5cb7b4).
        'PNG_GUARDS': ((0x5c92ec, 0x0320f809, 'png_read_guard'), (0x5cb8c4, 0x0320f809, 'png_gray_guard'),
                       (0x5cbb74, 0x0320f809, 'png_rgb_guard')),
        # Now Playing's info page: its one fill (bal 0x53bc78) goes through ringnav_np_info, which tidies
        # the lines.
        'NP_INFO_CALL': ((0x53d308, 0x0411fa5b, 'ringnav_np_info'),),
        # switchBtPriority sends LDAC quality 0x16 (SQ, 660 kbps) for both HQ (row 0) and Standard (row
        # 1). The dispatch keeps 0x15 + row in its free 0x14($sp) slot, so HQ sends 0x15 (990 kbps); see
        # docs/internals.md.
        'LDAC_HQ': ((0x4faa5c, 0x00042080, 0x00041880),   # sll $3,$4,2
                    (0x4faa60, 0x24422e30, 0x00431021),   # addu $2,$2,$3
                    (0x4faa64, 0x00442021, 0x8c42f030),   # lw $2,-0xfd0($2)
                    (0x4faa68, 0x8c820000, 0x24840015),   # addiu $4,$4,0x15
                    (0x4faa74, 0x00000000, 0xafa40014),   # sw $4,0x14($sp), jr's delay slot
                    (0x4faa80, 0x24040016, 0x8fa40014)),  # lw $4,0x14($sp), was li $4,0x16
        # The encoder thread's ts_read call (jalr $t9) becomes jal ringnav_ts_read, which makes the
        # wheel's ticks from the samples (playback.c wheel_sample).
        'WHEEL_TS_READ': ((0x638a4c, 0x0320f809, 'ringnav_ts_read'),),
        # The extension checks' jalr strstr (its lw $t9 two words before) in toolsLoadDirectory and the
        # recursive scan also accept M4B (manifest audio_extension_calls).
        'AUDIO_EXTENSION_CALLS': ((0x5d4ca4, 0x8f99fa14, None), (0x5d4cac, 0x0320f809, 'ringnav_audio_extension'),
                                  (0x5d69f4, 0x8f99fa14, None), (0x5d69fc, 0x0320f809, 'ringnav_audio_extension')),
        # The bal toolsTrimLeft on each name copy in the two library name comparators (0x5cc870, 0x5cd188,
        # the Chinese and other-language sorts) becomes jal ringnav_sort_key, which also drops a leading
        # article.
        'SORT_TRIMS': ((0x5cc968, 0x0411ff86, 'ringnav_sort_key'), (0x5cc9d4, 0x0411ff6b, 'ringnav_sort_key'),
                       (0x5cd280, 0x0411fd40, 'ringnav_sort_key'), (0x5cd2ec, 0x0411fd25, 'ringnav_sort_key')),
        # Library Albums' cover cache names (navigation.c art_key): the row renderer's snprintf of the
        # name, with a2 the row (addiu a2,"%s" becomes move a2,s3), the Albums page's
        # albumcoverinfo_init calls and the album page's big cover snprintf become jal to the payload;
        # so do an artist page's albums renderer (its row in s2) and albumcoverinfo_init calls on tab
        # entry, return and init.
        'ALBUM_ART': ((0x4a52bc, 0x0320f809, 'ringnav_art_name'), (0x4a52c0, 0x24c6ae54, 0x02603025),
                      (0x4a5c00, 0x0320f809, 'ringnav_albumcovers'), (0x4a5c68, 0x0320f809, 'ringnav_albumcovers'),
                      (0x4a757c, 0x0320f809, 'ringnav_albumcovers'), (0x4a910c, 0x0320f809, 'ringnav_art_header'),
                      (0x4adb4c, 0x0320f809, 'ringnav_artist_art_name'), (0x4adb50, 0x24c6ae54, 0x02403025),
                      (0x4aeb70, 0x0320f809, 'ringnav_artist_covers'), (0x4b07f0, 0x0320f809, 'ringnav_artist_covers'),
                      (0x4b12ac, 0x0320f809, 'ringnav_artist_covers')),
        # Library Artists rows: the row bind's bal to class_icon becomes jal ringnav_class_icon, which
        # hides the head.
        'CLASS_ICON': ((0x4b37e4, 0x0411faa0, 'ringnav_class_icon'),),
        # Album grids' and Songs' scroll start no longer pauses the cover worker (sw $3,0($2) -> nop); see
        # docs/internals.md.
        'COVER_PAUSE': ((0x4ace50, 0xac430000, 0), (0x4a3930, 0xac430000, 0), (0x4a9c20, 0xac430000, 0)),
        # An artist's albums scroll end divides yoffset by its 160 px rows, not 256; see docs/internals.md.
        'ARTIST_COVER_ROW': ((0x4b0adc, 0x244400ff, 0x240400a0),   # addiu $4,$2,0xff -> li $4,160
                             (0x4b0ae4, 0x28430000, 0x0044001a),   # slti $3,$2,0 -> div $zero,$2,$4
                             (0x4b0ae8, 0x0043200a, 0),            # movz $4,$2,$3 -> nop
                             (0x4b0af0, 0x00042203, 0x00002012)),  # sra $4,$4,8 -> mflo $4
        # input_device_status' timer and threshold lookup: Play/Pause and Return hold at 700 ms.
        'HOLD_KEYS': ((0x6b3658, 0x8f99b228, 0x02603825),
                      (0x6b3668, 0x0320f809, 'ringnav_hold_timer'),
                      (0x6b39b8, 0x0411ffa4, 'ringnav_hold_info')),
        # on_wm_idle_status' player_mainscheduling call, paced by the payload.
        'MAINSCHEDULING_CALL': ((0x4f42a4, 0x0320f809, 'ringnav_mainscheduling'),),
        # toolsFixId3ErrorCode's jalr strcmp of the GBK round trip: GBK only when the bytes read as GBK.
        'TAG_TEXT': ((0x5d8ad4, 0x0320f809, 'ringnav_gbk_tag'),),
        # The CUE sheet parser's seven bal toolsIconvConvert: UTF-8, GBK or Windows-1252.
        'CUE_TEXT': ((0x5d3328, 0x0411f144, 'ringnav_cue_text'), (0x5d33ec, 0x0411f113, 'ringnav_cue_text'),
                     (0x5d34a4, 0x0411f0e5, 'ringnav_cue_text'), (0x5d3560, 0x0411f0b6, 'ringnav_cue_text'),
                     (0x5d3820, 0x0411f006, 'ringnav_cue_text'), (0x5d3bdc, 0x0411ef17, 'ringnav_cue_text'),
                     (0x5d3f64, 0x0411ee35, 'ringnav_cue_text')),
        # The library scan's folder walk: its first strcmp (jalr, "." in its delay slot, pinned) skips
        # every hidden folder.
        'SCAN_DIRS': ((0x5d6864, 0x0320f809, 'ringnav_scan_dir'), (0x5d6868, 0x24a59870, None)),
        # Baidu Pan's and Tidal's start-flag polls' jalr usleep: their threads park (tidal.c).
        'STREAM_POLL_CALLS': ((0x4805b8, 0x0320f809, 'ringnav_baidu_poll'), (0x4871a4, 0x0320f809, 'ringnav_tidal_poll')),
        # mclSyncPlayerStatus' jalr usleep: at least DARK_POLL_US while the Q2 is dark and quiet;
        # parse_albumcovertask_thd's and player_parsecover_thd's whenever it is dark.
        'DARK_POLLS': ((0x5bbc3c, 0x0320f809, 'ringnav_dark_usleep'), (0x4f8300, 0x0320f809, 'ringnav_dark_cover_usleep'),
                       (0x51dc5c, 0x0320f809, 'ringnav_dark_cover_usleep')),
        # Download Cover & Lyrics' accept: its jalr snprintf of the cp command, its format's addiu pinned.
        'LYRIC_SAVE': ((0x536488, 0x0320f809, 'ringnav_lyric_save'), (0x536484, 0x24c667f0, None)),
        # Tidal's playlist, album and favourite-tracks threads' done store: sb $3,0($2) -> nop.
        'TIDAL_PAGE_DONE': ((0x48c31c, 0xa0430000, 0), (0x48c4ac, 0xa0430000, 0), (0x4891d4, 0xa0430000, 0)),
        # The stream-URL thread's beqz past mcl_tidalStartPlayer -> nop: tidal_start answers without a URL too (1.8.4).
        'TIDAL_NO_URL': ((0x487b20, 0x10400006, 0),),
        # importPlayList's jalr toolsGetDirectoryM3u8, its lw $t9 pinned: a card app's own playlists only.
        'M3U_DIR_CALL': ((0x518768, 0x0320f809, 'addon_m3u_dir'), (0x518764, 0x8f99bb64, None)),
        'JAPANESE_ORDER': ((0x5cb494, 0xa044011d, 0xa040011d),),
        'TAG_YEAR': ((0x5d9070, 0x8f99f610, 0x02602825), (0x5d9074, 0x0320f809, 'ringnav_tag_year')),
        'ARTIST_ALBUM_MATCH': ((0x507134, 0x8f99f8dc, 0x8f99f72c),),
        'PLAYLIST_ADD_THREAD': ((0x4b4b60, 0x0320f809, 'ringnav_playlist_add'),),
        'ALBUM_ROW_BOUND': ((0x4a56a8, 0x0050102b, 0x0202102b), (0x4a56ac, 0x10400009, 0x14400009)),
        'RECORD_SORTS': tuple((a, 0x0320f809, 'ringnav_record_sort') for a in (0x5dae90, 0x5db0c8, 0x5db494)),
        # mclStartPlayer's mute and its 100 ms sleep, a natural change's (1.6.7: start_mute, start_sleep); the tag
        # reader's genre copy (ringnav_genre_copy, 1.6.7). build() patches each by its constant.
        'START_MUTE_CALL': ((0x5bf8c4, 0x0411fefa, 'start_mute'),),
        'START_SLEEP_CALL': ((0x5bf8dc, 0x0320f809, 'start_sleep'),),
        'GENRE_COPY': ((0x5d8f34, 0x0320f809, 'ringnav_genre_copy'),),
        # Songs' bind's jalr getFormatString when the record has no artist (ringnav_song_unknown, 1.6.7)
        'SONG_UNKNOWN_CALL': ((0x4ab424, 0x0320f809, 'ringnav_song_unknown'),),
        # 1.8.1's V1.36 sites, each holding V1.36's behaviour back to V1.34's or fixing a stock fault (build.py
        # has why). V2.1 behaves as V1.32 at each; M1PLUS_PORTS says which the M1 needs.
        'ALBUM_LABELS': tuple((a, 0x0320f809, 'ringnav_album_label') for a in (0x4a6cb8, 0x4a6f9c, 0x4a71e4, 0x4a742c)),
        'BT_INPUT': ((0x639320, 0x3c1c0040, 0x03e00008), (0x639324, 0x279c17c0, 0x00001025)),
        'DIALOG_CLOSE': ((0x652874, 0x04110eea, 'ringnav_dialog_close'),),  # bal idle_add
        'FOCUS_RESTORE': ((0x4a8ee4, 0x1040000c, 0x1000000c), (0x4b5948, 0x14400061, 0)),
        'HOME_KEYUP': ((0x534c28, 0x0320f809, 0),),
        'HSCROLL_GAP': ((0x4f1f4c, 0x0320f809, 0),),
        'KEYLOCK_LIT': ((0x4f2728, 0x10400010, 0x10000010),),
        'KEY_ABORTED': ((0x6b35fc, 0x10400011, 0x10000011),),
        'MORE_ARTIST_CLOSE': ((0x5399d4, 0x2624ccf8, 0x26246994), (0x539a00, 0x2484ccdc, 0x24849d3c)),
        'NAV_SHOWN': ((0x504b5c, 0xa0620000, 0xa0600000),),
        'NP_CENTRE': ((0x53dbac, 0x1443000d, 0x1000000d),),
        'SCAN_CENTRE': ((0x4a2acc, 0x14430009, 0x10000009),),  # 1.8.9
        'STOCK_DB_OPEN': ((0x5c8d64, 0x0320f809, 'stock_db_open'),),
        'VOL_DARK': ((0x4a36b4, 0x10400045, 0),),
        'WHEEL_MODE': ((0x504ba4, 0x0003100a, 0x24020001),),
        # 1.8.5: config_init's jalr atoi of SYSSET LANGUAGE becomes li $v0, 2 (en_US), whatever an older version saved.
        'LANGUAGE_EN': ((0x50482c, 0x0320f809, 0x24020002),),
        # 1.9.1: checkBluetoothStatus' two bal getBtService -> jal headset_bt_service (Receive Audio), and device_standby's
        # jalr system("umount /mnt/mmc") -> jal ringnav_standby_umount, the command still in $a0 from the delay slot.
        'BT_SERVICE': ((0x4fd764, 0x0411f6a0, 'headset_bt_service'), (0x4fd9fc, 0x0411f5fa, 'headset_bt_service')),
        'STANDBY_UMOUNT': ((0x502438, 0x0320f809, 'ringnav_standby_umount'),),
        # 1.9.2: Now Playing's 250 ms timer (0x53d810): its bal to the page update (0x53cf08) -> jal ringnav_np_tick.
        'NP_TICK': ((0x53d840, 0x0411fdb1, 'ringnav_np_tick'),),
        # 1.9.4: screen_action(0)'s bal disable_fb -> jal lockscreen_dark (black under the next lock screen).
        'LOCK_DARK_CALL': ((0x501ff0, 0x0411f0c2, 'lockscreen_dark'),),
        # 2.0.0, at V1.39's addresses (tools/build.py's): stock's cp commands -> jal ringnav_cover_copy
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
    # V2.1's routines are V1.32's, moved: each site is its Q2 counterpart's word in V2.1's copy.
    'm1plus': {
        # V2.1's mclWaitAccept's jalr accept (its lw $t9 accept@GLIBC at 0x5d0020); the delay slot's store of the
        # address length stays, and a positive descriptor is published at MCL_FD after it, as V1.32's.
        'MQA_ACCEPT': ((0x5d0030, 0x0320f809, 'mqa_accept'),),
        # V2.1 toolsFixId3ErrorCode's round-trip strcmp, with the Latin-1 source in a1.
        'TAG_TEXT': ((0x5ec5e4, 0x0320f809, 'ringnav_gbk_tag'),),
        # V2.1 toolsGetMusicInfo's genre strcpy (dst info+0x200, the 0x80-byte style field before the title at
        # +0x280; its delay slot moves the joined genre into a1), its lw $t9 strcpy pinned (1.6.7).
        'GENRE_COPY': ((0x5ecaa0, 0x0320f809, 'ringnav_genre_copy'), (0x5eca9c, 0x8f99f324, None)),
        # V2.1 importPlayList's (0x4ef394) jalr toolsGetDirectoryM3u8, its lw $t9 pinned; the delay slot's addiu
        # of the export folder stays. The card apps' library update is unported (addon.c library_poll), so
        # addon_m3u_dir lists the whole folder: on M1 it is the watchdog's long count for the import (1.6.2).
        'M3U_DIR_CALL': ((0x4ef434, 0x0320f809, 'addon_m3u_dir'), (0x4ef430, 0x8f99bad8, None)),
        # V2.1's CUE parser has seven bal conversions plus a shared jalr for track titles.
        # The jalr can call toolsIconvConvert or toolsIconvConvertNew (UTF-8 <- GBK).
        'CUE_TEXT': ((0x5e72dc, 0x0411f1b4, 'ringnav_cue_text'),
                     (0x5e73a0, 0x0411f183, 'ringnav_cue_text'),
                     (0x5e7458, 0x0411f155, 'ringnav_cue_text'),
                     (0x5e7514, 0x0411f126, 'ringnav_cue_text'),
                     (0x5e77d4, 0x0411f076, 'ringnav_cue_text'),
                     (0x5e7b90, 0x0411ef87, 'ringnav_cue_text'),
                     (0x5e7de4, 0x0320f809, 'ringnav_cue_text'),
                     (0x5e7f18, 0x0411eea5, 'ringnav_cue_text')),
        # toolsLoadAllFile's recursive directory walk (0x5ea364), first directory strcmp, ".".
        'SCAN_DIRS': ((0x5ea6a8, 0x0320f809, 'ringnav_scan_dir'), (0x5ea6ac, 0x24a53ed4, None)),
        # mclLoadExLyric's private loader: fopen of the final (possibly converted) .lrc.
        'LYRIC_OPEN': ((0x5d3bdc, 0x0320f809, 'ringnav_lrc_open'),),
        # onlinesearch's accept: snprintf(cp -rf tmp, .downpic/name), after both access checks; and no lyrics chosen,
        # snprintf(rm -rf ".downpic/name") for the same system(), its format's addiu in the delay slot (1.8.1's
        # LYRIC_DROP_CALL: the name never reaches the shell)
        'LYRIC_SAVE': ((0x537ca0, 0x0320f809, 'ringnav_lyric_save'), (0x537c9c, 0x24c61b90, None),
                       (0x537d24, 0x0320f809, 'ringnav_lyric_drop'), (0x537d28, 0x24c61bb4, None)),
        # parseplaycover_thd's snprintf(cp -f ".downpic/<file name>.jpg" '/tmp/externpic.jpg') for system(), its
        # format's addiu (0x74afb8) in the delay slot: the pick copied without the shell (1.8.1's COVER_PICK_CALL)
        'COVER_PICK': ((0x4df154, 0x0320f809, 'ringnav_cover_copy'), (0x4df158, 0x24c6afb8, None)),
        # remove_file's snprintf(rm -rf "<folder>") for system(), its format's addiu (0x74b294) in the delay slot: the
        # path single-quoted (1.8.1's FOLDER_RM_CALL, folder_delete.c)
        'FOLDER_RM': ((0x4e1364, 0x0320f809, 'ringnav_folder_rm'), (0x4e1368, 0x24c6b294, None)),
        # Cover accept: preserve its native thumbnail and also save the JPEG beside the song.
        'COVER_SAVE': ((0x537b10, 0x0320f809, 'm1plus_cover_save'),),
        # mclNextSong's bal to the shuffle pick (0x5d03b0).
        'SHUFFLE_CALL': ((0x5d5a28, 0x0411ea61, 'ringnav_shuffle'),),
        # V2.1's check_cpumem is the complete detached memory thread: open drop_caches,
        # write "3" every five one-second sleeps, forever; no other work. Return NULL at entry.
        'DROP_CACHES': ((0x50b810, 0x3c1c0050, 0x03e00008), (0x50b814, 0x279c86c0, 0x00001025)),
        # V2.1's bt_thread_run is V1.36's btinput_thread_run: main_loop_init starts it on /dev/input/event4, BlueZ's
        # AVRCP device, which headset.c's worker reads too, so each press would act twice. It returns NULL at entry,
        # which main_loop_init stores and main_loop's teardown (0x637178) tests, as a failed open's.
        'BT_INPUT': ((0x63858c, 0x3c1c003d, 0x03e00008), (0x638590, 0x279cb944, 0x00001025)),
        # mclSyncPlayerStatus's outer 200 ms wait, and both cover workers' idle waits.
        # Its inner 10 ms playback/seek settling wait stays native.
        'DARK_POLLS': ((0x5d1814, 0x0320f809, 'ringnav_dark_usleep'),
                       (0x4dd4b4, 0x0320f809, 'ringnav_dark_cover_usleep'),
                       (0x4deef0, 0x0320f809, 'ringnav_dark_cover_usleep')),
        # toolsLoadAllFile's count check, the count at -0x4f7c($fp).
        'SCAN_LIMIT': ((0x5efeb4, 0x8fc2b084, 'ringnav_scan_room'), (0x5efeb8, 0x28424e20, 0x8fc4b084)),
        # toolsLoadDirectory's and the recursive scan's (0x5ea364) extension checks.
        'AUDIO_EXTENSION_CALLS': ((0x5e8ae8, 0x8f99f694, None), (0x5e8af0, 0x0320f809, 'ringnav_audio_extension'),
                                  (0x5ea838, 0x8f99f694, None), (0x5ea840, 0x0320f809, 'ringnav_audio_extension')),
        # The two name comparators, 0x5e0dac and 0x5e16c4.
        'SORT_TRIMS': ((0x5e0ea4, 0x0411ff86, 'ringnav_sort_key'), (0x5e0f10, 0x0411ff6b, 'ringnav_sort_key'),
                       (0x5e17bc, 0x0411fd40, 'ringnav_sort_key'), (0x5e1828, 0x0411fd25, 'ringnav_sort_key')),
        # album_page, which lists the library's albums and an artist's: its row renderer's snprintf of the
        # name (the row in s2), its three albumcoverinfo_init calls, and the album page's big cover's.
        'ALBUM_ART': ((0x523a34, 0x0320f809, 'ringnav_art_name'), (0x523a38, 0x24c61158, 0x02403025),
                      (0x524720, 0x0320f809, 'ringnav_albumcovers'), (0x524760, 0x0320f809, 'ringnav_albumcovers'),
                      (0x5248d0, 0x0320f809, 'ringnav_albumcovers'), (0x525b84, 0x0320f809, 'ringnav_art_header')),
        # The Albums list's (album_page) scroll start (0x522870); V2.1's Songs and artist page don't pause.
        'COVER_PAUSE': ((0x522890, 0xac430000, 0),),
        # parse_albumcovertask_thd's local completion and its folder path's branch to it (0x4de660).
        # albumcoverinfo_init's and folderoverinfo_init's (sic) jalr _deque_push_back of each row's cover
        # task, after its lw t9 (pinned), becomes jal ringnav_cover_push: stAlbumCoverInfo's copy
        # (0x5db33c) duplicates the task's name and path, so stock's own copies leaked.
        'COVER_PUSH': ((0x4dd170, 0x8f99f488, None), (0x4dd17c, 0x0320f809, 'ringnav_cover_push'),
                       (0x4e8408, 0x8f99f488, None), (0x4e8410, 0x0320f809, 'ringnav_cover_push')),
        'COVER_DONE': ((0x4dd630, 0x8f99b86c, 0x27a61688), (0x4dd634, 0x0411fde3, 'ringnav_cover_done'),
                       (0x4de660, 0x1000fbf4, 0x1000fbf3)),
        # checkBluetoothStatus' bal save_start_player once a headset's A2DP comes up (a0 0).
        'BT_CONNECT_START': ((0x4d6320, 0x04113031, 'ringnav_bt_connect_start'),),
        # switchBtPriority's dispatch, its jump table at -0x5b50 from its GOT page: HQ and Standard (rows 0
        # and 1, btquality_page's btcode_ldachq and btcode_ldacst) share the li $4,0x16.
        'LDAC_HQ': ((0x4d304c, 0x00042080, 0x00041880),   # sll $3,$4,2
                    (0x4d3050, 0x2442a4b0, 0x00431021),   # addu $2,$2,$3
                    (0x4d3054, 0x00442021, 0x8c42a4b0),   # lw $2,-0x5b50($2)
                    (0x4d3058, 0x8c820000, 0x24840015),   # addiu $4,$4,0x15
                    (0x4d3064, 0x00000000, 0xafa40014),   # sw $4,0x14($sp), jr's delay slot
                    (0x4d3070, 0x24040016, 0x8fa40014)),  # lw $4,0x14($sp), was li $4,0x16
        # The lock screen picture's access checks, config_init's (0x4e5030) and get_screensaver_image's
        # (0x4d7524), access from -0x834($gp): a built-in wallpaper isn't a file. The Q2's build()
        # patches its two with upstream's code, as LOCKSCREEN_ACCESS's words.
        'LOCKSCREEN_ACCESS': ((0x4e6218, 0x0320f809, 'lockscreen_access'), (0x4d75b0, 0x0320f809, 'lockscreen_access')),
        # online_lyricthd (0x50a048) runs the hooked kugou_obtainlyric (LRCLIB, then Kugou), then NetEase's
        # com163_obtainlyric if it found nothing, as V1.32's does, but then NetEase again in every case
        # (0x50a1e4), which overwrote a found lyric. A find now branches past both (bnez $v0, 0x50a1ec).
        'LYRIC_SOURCES': ((0x50a1c0, 0x14400006, 0x1440000a),),
        # Now Playing's info page: show_player_face's bal to its fill (np_info, 0x539c40; $t9 is set
        # before it), as the Q2's one call.
        'NP_INFO_CALL': ((0x53bebc, 0x0411f760, 'ringnav_np_info'),),
        # platform_init's jalr btctl_create_daemon_thread: the callbacks before the control thread, and
        # config_bt_init's bal initBluetoothParam moves before it too (headset_bt_init), as V1.32's.
        'BT_INIT': ((0x50be24, 0x8f99f2c0, None), (0x50be28, 0x0320f809, 'headset_bt_init')),
        'BT_PARAMS': ((0x4d6ae4, 0x0411f51d, 0),),
        # openBluetooth's btctl_device_status_callback(BT_STATUS_CB, 0) registers headset_bt_status, and
        # autoLinkBluetooth's bal checkPairDev also skips while the link list holds a connected link.
        'BT_STATUS': ((0x4d2cec, 0x8f99f888, None), (0x4d2cf0, 0x0320f809, 'headset_status_register'),
                      (0x4d2cf4, 0x24844738, None)),
        'BT_AUTOLINK': ((0x4d44e4, 0x0411fd04, 'headset_bt_autolink'),),
        # 1.9.1's STANDBY_UMOUNT: into_standby (V2.1's device_standby) runs system("umount /mnt/mmc") at its jalr, the
        # command loaded in the delay slot (0x4e7770), before toolsIntoStandby's suspend: jal ringnav_standby_umount.
        'STANDBY_UMOUNT': ((0x4e776c, 0x0320f809, 'ringnav_standby_umount'),),
        # Now Playing's timer: scroll_view_scroll_to(scroll_lrc, 0, y, 10), its lyric follow, as V1.32's.
        'LYRIC_FOLLOW': ((0x53ad54, 0x8f99acfc, None), (0x53ad64, 0x0320f809, 'ringnav_lyric_follow')),
        # show_player_face's bal to the lyric row builder (LYRIC_ROW_BUILDER, $t9 set before it), after
        # NP_INFO_CALL's: the rebuild ends at offset 0.
        'LYRIC_ROWS': ((0x53bed0, 0x0411f8db, 'ringnav_lyric_rows'),),
        # The Folder file click's navigator_to_with_context("playing_page", ...) (0x531c38's), which doesn't
        # look for an open one as the album track click does: m1plus_play_page closes it first.
        'FOLDER_PLAY': ((0x531e7c, 0x8f99a980, None), (0x531e94, 0x0320f809, 'm1plus_play_page')),
        # toolsLoadAllFile's existing-song check (bal toolsCheckItemExist), folder scans only: V1.32's word.
        'SCAN_REFRESH': ((0x5eff54, 0x0411fd88, 'ringnav_scan_refresh'),),
        # The folder row's text (0x532e34, bal'd from 0x533124; V1.32's 0x522304): tk_snprintf(buf, 512,
        # name) becomes tk_strncpy(buf, name, 511), its GOT slot -0x3300.
        'FOLDER_NAME': ((0x532eb4, 0x24050200, 0x240601ff), (0x532ec0, 0x8f99a868, 0x8f99cd00),
                        (0x532ec8, 0x8e260008, 0x8e250008)),
        # get_id3info's strcpy(playsong_id3info, record->path), its lw $t9 pinned.
        'ID3_PATH': ((0x4dff40, 0x8f99f324, None), (0x4dff4c, 0x0320f809, 'ringnav_id3_path')),
        # parse_albumcovertask_thd's toolsGetAlbumCover calls, under parse_cover_mutex: the Albums grid's,
        # before its toolsGetExternCover, then Folder view's two (40 px): the folder row's (1.6.3: its folder's first
        # song by name first), then the track row's.
        'GRID_COVER': ((0x4dd6a8, 0x0320f809, 'coverflow_album_cover'), (0x4de8a4, 0x0320f809, 'coverflow_folder_cover'),
                       (0x4de960, 0x0320f809, 'coverflow_grid_cover')),
        # 1.8.8's PNG_GUARDS at V2.1's twins: its embedded-PNG reader (0x5de1a8) and toolsGrayPngConvRgbPng (0x5e0734)
        # are V1.36's instruction for instruction ($gp's base, strings' and GOT offsets aside), the stack frame too.
        # Each jalr png_init_io becomes jal its guard, the lw $t9 _setjmp and lw $t9 png_init_io before it pinned; then
        # pinned, as build.py checks them: each ending's first words (PNG_*_FAIL, patch/m1plus_offsets.inc), the gray
        # read's sw of the height (0x54) and rows (0x4c) that png_gray_guard reads, and its fclose ending's lw $t9.
        'PNG_GUARDS': ((0x5de2c0, 0x8f99f5d8, None), (0x5de2d4, 0x8f99f530, None), (0x5de2d8, 0x0320f809, 'png_read_guard'),
                       (0x5e082c, 0x8f99f5d8, None), (0x5e0840, 0x8f99f530, None), (0x5e0844, 0x0320f809, 'png_gray_guard'),
                       (0x5e0ad8, 0x8f99f5d8, None), (0x5e0af0, 0x8f99f530, None), (0x5e0af4, 0x0320f809, 'png_rgb_guard'),
                       (0x5de3dc, 0xafa00028, None), (0x5de3e0, 0x8f99f780, None),
                       (0x5e08ec, 0x8fbc0028, None), (0x5e08f0, 0x8f99f780, None),
                       (0x5e0b80, 0x8fbc0028, None), (0x5e0b84, 0x8fa20054, None),
                       (0x5e08bc, 0xafa20054, None), (0x5e098c, 0xafa2004c, None), (0x5e07b8, 0x8f99f704, None)),
        # parseplaycover_thd's toolsGetExternCover after a local track's embedded art failed (0x4df1e8),
        # under parse_cover_mutex: m1plus_player_cover drops it for ffmpeg (patch/m1plus_player_cover.c).
        'PLAYER_COVER': ((0x4df218, 0x8f99b880, None), (0x4df228, 0x0320f809, 'm1plus_player_cover')),
        # Tidal's main page with no session opens its login page from its init (tidal_tidal_main_init, 0x4b9e44):
        # bal navigator_to("tidal/tidal_userlongin"), its lw $t9 pinned, becomes jal m1_tidal_login, which replaces
        # the page when it stays unbuilt under the login (no saved login), as HiFi Music's page replaces itself
        # with its login (0x487eec). Back from the login then unwinds to the page that opened Tidal.
        'TIDAL_LOGIN': ((0x4b9e94, 0x8f99a704, None), (0x4b9e98, 0x04115fb9, 'm1_tidal_login')),
        # Tidal's playlist and album threads' done store, tidaldetail_thread_run = 2 (sb $3,0($2) -> nop): their hooks
        # (tidal.c tidal_pages) run them once per page and set the flag after the last. V2.1's favourite-tracks thread
        # (0x51b2d4) has no done store: My Collection's poll (0x4c973c) parses once the thread has ended.
        'TIDAL_PAGE_DONE': ((0x516d40, 0xa0430000, 0), (0x517a3c, 0xa0430000, 0)),
        # The Tidal and HiFi Music login pages' back buttons (0x4c703c, 0x49aa54; HiFi's dialog_quit first, which
        # returns at once on a window) call navigator_back_to_home: they call navigator_back (GOT -0x5528)
        # instead. Tidal's is a bal with its $t9, HiFi's a jalr; login success and logout keep their Home.
        'LOGIN_BACK': ((0x4c704c, 0x8f99ade4, 0x8f99aad8), (0x4c7058, 0x04112c11, 0x04112c20),
                       (0x49aa7c, 0x8f99ade4, 0x8f99aad8)),
        # 1.6.7's natural start (crossfade.c start_mute, start_sleep) at V2.1's twins of the Q2's, in the static start
        # routine (0x5d4e00) that mclStartPlayer and mcl_tidalStartPlayer bal: the idle branch's bal mclSetMute (a0=1
        # in its slot) and its jalr usleep (100000), which the 0xf/0x12 branch's 150000 also reaches. Skipping demo's
        # mute leans on ao_init's after the drain and dac_ioctl's wait (PLAYER_PROFILE's ao_init_slot, dac_release).
        'START_MUTE_CALL': ((0x5d50fc, 0x0411ff2b, 'start_mute'),),
        'START_SLEEP_CALL': ((0x5d5114, 0x0320f809, 'start_sleep'),),
        # 1.8.5's LANGUAGE_EN at V2.1's twin: config_init (0x4e5030) reads [SYSSET] LANGUAGE from /mnt/data/config.ini,
        # then jalr atoi, its result stored to language (0xa05ab8) in the next jalr's slot. V2.1's switch_language
        # takes en_US at 2, as V1.36's, and the M1 hides System Setting's Language row as the Q2 does (1.8.4).
        'LANGUAGE_EN': ((0x4e6510, 0x0320f809, 0x24020002),),
        # 1.8.9's xfade_boot (crossfade.c), which the Q2 runs from ringnav_bootmode: V2.1's config_init reads [PLAYSET]
        # GAPLESS (0x4e55a8: toolsReadConfig, its lw $t9 pinned, the key's addiu in the jalr's slot), then atoi and
        # mclSetGaplessMode. The jalr becomes jal m1_gapless_read, which saves Gapless on for Crossfade saved on first,
        # then reads it for stock.
        'XFADE_BOOT_CALL': ((0x4e55ac, 0x8f99aa40, None), (0x4e55b0, 0x0320f809, 'm1_gapless_read')),
        # 1.8.1's STOCK_DB_OPEN at V2.1's twin: stock's shared database connection, opened lazily by 0x5ddd50 (V1.32's
        # shape: no auto_vacuum after it), its jalr sqlite3_open (lw $t9 = GOT[-0x8c8] at 0x5ddd78, the beqz's slot,
        # pinned; a1 the handle in the jalr's slot) becomes jal stock_db_open, so stock's writers wait out playlist
        # art's reader (Playlist View, 1.8.0).
        'STOCK_DB_OPEN': ((0x5ddd90, 0x0320f809, 'stock_db_open'), (0x5ddd78, 0x8f99f738, None)),
        # 1.8.1's DIALOG_CLOSE at V2.1's twin: dialog_modal (0x64f230) ends with bal idle_add(close, dialog), the close
        # (0x64ed04) in its slot's addiu (pinned); it becomes jal ringnav_dialog_close (system.c), which closes only a
        # dialog still open. V2.1's idle_info_t holds the dialog at 0x24 (IDLE_CTX).
        'DIALOG_CLOSE': ((0x64f350, 0x04111353, 'ringnav_dialog_close'), (0x64f354, 0x2484ed04, None)),
        # 1.7.0's HSCROLL_LULL and HSCROLL_ONCE at V2.1's twins (test/m1plus/build.py): hscroll_label's timer (0x609850),
        # at a looping label's end of pass, adds its lull (lw $t9 widget_add_timer pinned) with that jalr, which becomes
        # jal ringnav_hscroll_lull; its bnez on loop (lbu 0x7a) becomes b, so a label that doesn't loop holds its end too.
        'HSCROLL_LULL': ((0x609a18, 0x8f99a848, None), (0x609a1c, 0x0320f809, 'ringnav_hscroll_lull')),
        'HSCROLL_ONCE': ((0x60995c, 0x14400025, 0x10000025),),
        # 1.9.4's LOCK_DARK_CALL at V2.1's twin: screen_action (0x4e71a4) with 0 ends in bal disable_fb (0x4e7088), as
        # V1.36's (0x501ff0); it becomes jal lockscreen_dark, which clears the framebuffer first while the lock screen
        # is on (screensaver_mode) and no lock window is up (lockscreen_pageflag).
        'LOCK_DARK_CALL': ((0x4e720c, 0x0411ff9e, 'lockscreen_dark'),),
        # 1.2.9's extra time zones (build.py patch_timezones) at V2.1's twins. Time zone's page builder (0x4a2424) makes
        # Automatic and the caption, then timezone_listitem_layout(item, i) for zone i - 2, up to its li 29; the click
        # (0x4a25b8) takes a row name below 30 as zone name - 2; config_init keeps a saved zone below 27, else 22. Each
        # count takes all of TIMEZONES. The layout reads its label from its stack's copy of the 27-entry table
        # (0x97c810): its jalr strcpy(buf, table[i - 2]), lw $t9 pinned, becomes jal m1_timezone_label(buf, i - 2).
        'TIMEZONES': ((0x4a246c, 0x2402001d, 0x24020000 | (len(TIMEZONES) + 2)),  # li $v0, 29
                      (0x4a2604, 0x2c43001e, 0x2c430000 | (len(TIMEZONES) + 3)),  # sltiu $v1, $v0, 30
                      (0x4e65dc, 0x2c43001b, 0x2c430000 | len(TIMEZONES)),        # sltiu $v1, $v0, 27
                      (0x4a2244, 0x8f99f324, None), (0x4a2248, 0x0320f809, 'm1_timezone_label'),
                      (0x4a224c, 0x8c450080, 0x02802825)),                        # lw $a1, 0x80($v0) -> move $a1, $s4
        # 1.4.5's HOLD_KEYS at V2.1's twin: input_device_status has one key-long timer for all held keys (0x6a48a0),
        # added on a key-down with 1000 ms (li $a2 in timer_add's slot, 0x6a4778) and kept while one is held; it
        # fires a press's long press once it is held 1000 ms (sltiu 0x3e8, 0x6a4964). The timer looks every 50 ms,
        # and the press's time test (lw its time; subu, sltu, bne, sltiu) becomes jal ringnav_hold_wait(press, now's
        # low and high words: $s2, $v1), whose answer the bnez that skips the press reads (m1plus_nav_back.c).
        'HOLD_KEYS': ((0x6a4778, 0x240603e8, 0x24060032),   # li $a2, 1000 -> li $a2, 50
                      (0x6a494c, 0x8e820008, 0x02802025),   # lw $v0, 8($s4) -> move $a0, $s4
                      (0x6a4950, 0x8e84000c, 0x02402825),   # lw $a0, 0xc($s4) -> move $a1, $s2
                      (0x6a4954, 0x02421023, 'ringnav_hold_wait'),
                      (0x6a4958, 0x00642023, 0x00603025),   # subu $a0, $v1, $a0 -> move $a2, $v1, the jal's slot
                      (0x6a495c, 0x0242282b, 0x10000002),   # sltu -> b 0x6a4968, the bnez
                      (0x6a4960, 0x14850003, 0)),           # bne -> nop, the b's slot
        # Like V1.36's KEY_EMITTED, V2.1's timer marks the record after dispatch. A modal
        # release can have cleared it and a fresh key-down does not clear the emitted word.
        # Store the record's key as its mark: 0 leaves an empty record ready for reuse.
        'KEY_EMITTED': ((0x6a4a24, 0x24020001, 0x8e820000),),  # li v0,1 -> lw v0,0(s4)
    },
}
CALL_SITE_PURPOSES = {
    'LANGUAGE_EN': 'every unit boots in English',
    'XFADE_BOOT_CALL': 'Crossfade saved on boots with Gapless on',
    'START_MUTE_CALL': 'natural start: no mute before the end',
    'START_SLEEP_CALL': 'natural start: no sleep before the end',
    'BOOT_MODE_CALL': 'config_init preserves the saved queue when applying the boot play mode',
    'ARTIST_ALBUMS': 'artist detail opens on Albums',
    'SHUFFLE_CALL': 'shuffle honours Play next',
    'HOLD_RETURN': 'long Return destination after stock input gates',
    'STANDBY_WAKE': 'Standby resume stays dark',
    'BT_CONNECT_START': 'Bluetooth: Resume on connect',
    'SCAN_LIMIT': 'scan up to 65,000 songs',
    'DROP_CACHES': 'keep the page cache',
    'BT_INPUT': "a headset's keys are read once",
    'PLAYER_COVER': 'Now Playing art through ffmpeg',
    'BT_INIT': 'Bluetooth callbacks before control thread',
    'BT_PARAMS': 'Bluetooth state initialized before control thread',
    'BT_STATUS': 'Bluetooth: incoming link during a connect',
    'BT_AUTOLINK': 'Bluetooth: auto-link keeps an incoming link',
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
    'SORT_TRIMS': 'sort without a leading article',
    'ALBUM_ART': 'same-named albums apart in art',
    'CLASS_ICON': 'Artists rows without the head picture',
    'COVER_PAUSE': 'album grids never pause the cover worker',
    'COVER_PUSH': "a cover task's name and path freed once copied",
    'ARTIST_COVER_ROW': "an artist's albums request the covers in view",
    'COVER_DONE': 'discard stale cover completion',
    'LOCKSCREEN_ACCESS': 'a built-in wallpaper survives a reboot',
    'LYRIC_SOURCES': "a found lyric isn't overwritten by NetEase's",
    'FOLDER_PLAY': 'a Folder play replaces the open Now Playing',
    'HOLD_KEYS': 'Play/Pause and Return hold time',
    'KEY_EMITTED': 'A hold released inside its own dispatch leaves no mark',
    'MAINSCHEDULING_CALL': 'pace player scheduling',
    'TAG_TEXT': 'tag text GBK only when it reads as GBK',
    'GENRE_COPY': 'long genre tags stay inside the style field',
    'CUE_TEXT': 'CUE text read as UTF-8, GBK or Windows-1252',
    'SCAN_DIRS': 'the library scan skips hidden folders',
    'STREAM_POLL_CALLS': 'stream threads park while idle',
    'DARK_POLLS': 'stock polls idle while dark',
    'LYRIC_OPEN': 'lyric files read as tags are',
    'LYRIC_SAVE': 'lyrics saved beside the song',
    'COVER_PICK': "a picked cover's file name never reaches the shell",
    'FOLDER_RM': "a folder's delete quotes its path",
    'COVER_SAVE': 'covers saved beside the song',
    'TIDAL_PAGE_DONE': 'Tidal lists load every page',
    'TIDAL_NO_URL': 'the Tidal URL thread answers without a URL too',
    'M3U_DIR_CALL': 'card apps import only their own playlists',
    'TIDAL_LOGIN': "Tidal's login replaces its unbuilt main page",
    'LOGIN_BACK': 'Back from the Tidal and HiFi Music logins goes back, not Home',
    'MQA_ACCEPT': 'saved MQA mode on every player connection, including boot',
    'STOCK_DB_OPEN': "stock's database waits out a reader",
    'DIALOG_CLOSE': "a modal dialog's close skips one already gone",
    'HSCROLL_LULL': 'a scrolling label holds at its start',
    'HSCROLL_ONCE': 'a single pass holds its end',
    'TIMEZONES': 'the extra time zones',
    'BT_SERVICE': 'Bluetooth: Receive Audio off sends',
    'STANDBY_UMOUNT': "Standby's unmount waits for the card",
    'NP_TICK': "Now Playing's update rests while dark",
    'LOCK_DARK_CALL': 'black under the next lock screen',
}
def call_sites(m1plus): return CALL_SITES['m1plus' if m1plus else 'q2']
def call_site_words(m1plus, ps):
    """Each of the model's call-site words as (name, address, original, replacement), the
    replacement resolved against the payload's symbols ps (a pin's is its original)."""
    return [(name, address, old, old if new is None else 0x0c000000 | ps[new] >> 2 if isinstance(new, str) else new)
            for name, words in call_sites(m1plus).items() for address, old, new in words]
# The port report (test/m1plus/ports.py): each Q2 hook and call site the M1 doesn't have by the same
# name, or for a hook the same payload symbol, as (status, why). ported: by another route; native: V2.1
# does it itself; q2only: by design (docs/m1plus-roadmap.md, "Already Q2-only by design"); unported:
# a roadmap U4 row. Each IPOD_HOOKS entry the M1 doesn't hook has its own unported row, naming the
# docs/m1plus-ipod-ui.md item that ports it. A sync adds a row for each
# new upstream hook or site it doesn't port, and the report fails until it has one.
M1PLUS_PORTS = {
    'updatemusic_page_init': ('unported', "1.9.9: V2.1 keeps stock Library Update"),
    'SCAN_SUBFOLDER': ('unported', "1.9.9: V2.1's subfolder listing frames are not mapped"),
    'SCAN_RELIST': ('unported', "1.9.9: V2.1's subfolder listing frames are not mapped"),
    'WIFI_NAME_CALLS': ('unported', "1.9.9: the V2.1 supplicant name decoder calls are not mapped"),
    'DISC_ROWS': ('unported', "1.9.9: V2.1 keeps its stock album and song rows"),
    'TAG_YEAR': ('unported', "1.9.8: V2.1's TagLib call at 0x5ecbe0 still stores only the year"),
    'ARTIST_ALBUM_MATCH': ('native', "V2.1's getAlbumByAlbumArtist matches ASCII case variants with LIKE and no second comparison"),
    'PLAYLIST_ADD_THREAD': ('native', "V2.1's playlist picker calls batch_add_file synchronously at 0x53d4d4"),
    'ALBUM_ROW_BOUND': ('native', "V2.1's Albums builder checks i < size at 0x5245c4 before creating a row"),
    'library_name_cmp_pinyin': ('unported', "1.9.6: V2.1's pinyin comparator remains stock"),
    'library_name_cmp': ('unported', "1.9.6: V2.1's name comparator remains stock"),
    'JAPANESE_ORDER': ('unported', "1.9.6: V2.1's Japanese ordering flag and writer not pinned"),
    'RECORD_SORTS': ('unported', "1.9.6: V2.1's sort call sites and deque record layout not pinned"),
    'search_load_results': ('unported', "1.9.6: Search's kept results; V2.1 search paths not pinned"),
    'search_dialog_on_foreground': ('unported', "1.9.6: Search's kept results; V2.1 search paths not pinned"),
    'search_run_query': ('unported', "1.9.6: Search's kept results; V2.1 search paths not pinned"),
    'toolsGetAlbumCover': ('unported', '1.7.0: oversized Ogg embedded artwork; V2.1 cover hook not pinned'),
    'dialog_search_dialog_init': ('unported', '1.7.0: Classic Search; Classic is unported'),
    'systemset_sleepshutdown_page_init': ('unported', '1.7.0: Classic sleep timer; Classic is unported'),
    'systemset_manualtime_page_init': ('unported', '1.7.0: Classic date and time; Classic is unported'),
    'AB_X_CALLS': ('unported', '1.7.0: Classic A-B fitted bar; Classic is unported'),
    'TABLE_LOAD_CALL': ('unported', '1.7.0: Classic pooled-row faces; Classic is unported'),

    # Hooks
    'on_wm_keydown_before_fun': ('q2only', "Key Tone's click on the wheel's press; V2.1 has no buzzer command (progress 15)"),
    'buzzeer_switch': ('q2only', 'Key Tone; V2.1 has no buzzer command (progress 15)'),
    'localmusic_page_init': ('ported', "the Library's rows are the Q2 Pod page's Library page (progress 17)"),
    'load_localartist_list': ('ported', "V2.1 has no such function: an artist's albums are loadLocalClassList(0xff01), "
                              'hooked as ringnav_localclass (progress 12)'),
    'screensaver_rows': ('ported', "V2.1 has no rows hook: the Lock screen page's rows are lockscreen_page's (progress 28)"),
    'stream_page_init': ('ported', 'V2.1 has no native Streaming page: streaming_open provides native Tidal, Spotify, '
                         'optional backends and apps, AirPlay and Configuration'),
    'keylock_rows': ('native', "V2.1's Buttons lock has a switch and Volume, Keys and All modes (roadmap 4)"),
    'quick_lock': ('native', "V2.1's Buttons lock (roadmap 4)"),
    'read_artistype_value': ('native', "V2.1's Artists page has its own Artist/Album Artist switch (roadmap 4)"),
    'saver_cover': ('native', "V2.1's image_base_set_image always invalidates (progress 29)"),
    'toolsQueryContentDbTable': ('native', "an artist's albums tab's album-artist rewrite (1.2.9); V2.1's "
                                 'getAlbumByAlbumArtist queries through toolsQueryDbTable (0x4eb1ac), which '
                                 'ringnav_library_query rewrites'),
    'write_int_config': ('native', "Bluetooth's own saved level (1.3.8); V2.1 keeps it apart, [PLAYSET] BTVOLUME, "
                         '(m1plus_nav_btvol.c)'),
    'mclSetOutputWay': ('native', "each output's own level on a switch (1.3.8); V2.1's set_devicevolume takes "
                        "btsource_volume while the output is Bluetooth"),
    'localmusic_playlistsmore_page_init': ('ported', "V2.1 has no playlistsmore_page: a playlist row's hold opens "
                                           "the hold menu's playlist rows, whose More… is its editor "
                                           '(m1plus_nav_playlist_hold.inc, ipod-ui 4.4)'),
    'systemset_fwupdate_page_init': ('unported', "Network Update (1.3.8) fetches DiamondBond's Q2 update.tar; off "
                                     "until it points at the M1 releases. fwupdate_tf is M1PLUS_UNRESOLVED"),
    # The iPod UI's hooks (docs/m1plus-ipod-ui.md Phase 4): the shared C compiles with IPOD=1, but each of these is
    # unhooked until its item ports it
    'list_get_img_pic': ('native', "song rows' format badge, which the iPod hides: V2.1 has no list_get_img_pic, and "
                         "its song rows draw no badge but img_mqa (music_create_tablerow) (ipod-ui 4.4)"),
    # Call sites
    'SONG_UNKNOWN_CALL': ('q2only', "a song row's empty artist line under a set without text-row artwork: Classic's only (1.6.7)"),
    'ARTIST_ALBUMS': ('native', "V2.1's artist page lists the artist's albums (roadmap 4)"),
    'BOOT_MODE_CALL': ('native', 'V2.1 saves ARTISTTYPE and reads it in config_init (roadmap 4)'),
    'CLASS_ICON': ('native', 'V2.1 draws its own artist icon (roadmap 4)'),
    'ARTIST_COVER_ROW': ('native', "V2.1 has no artist page of 160 px rows: an artist's albums are an album list, "
                         'whose covers COVER_PAUSE and ALBUM_ART cover (progress 12, 30)'),
    'HOLD_RETURN': ('ported', "long Return's Now Playing (compact_now_playing): on the M1, Previous's hold where it "
                    "is Back (ringnav_keylong's hold_previous, AWTK's 1000 ms key-long) and the chevron's (chevron_hold) "
                    '(ipod-ui 4.4)'),
    'STANDBY_WAKE': ('q2only', "Standby resume staying dark goes with the Q2's Centre-key Wake; V2.1 has Double wake"),
    'WHEEL_TS_READ': ('q2only', 'the touch wheel'),
    'MAINSCHEDULING_CALL': ('native', "demo's paced player scheduling (1.5.5), left V2.1's by decision (Nov 14): V2.1 inlines "
                            "player_mainscheduling in on_wm_idle_status, its round trip mclAutoChange's call at 0x4ce834; "
                            "the player's command-driven waits are ported (PLAYER_PROFILE's pause_wait, cmd_done, idle_wait)"),
    'STREAM_POLL_CALLS': ('native', "V2.1 creates a Tidal URL worker per request (get_tidal_trackurl, 0x512ed0); "
                          "no boot worker or idle start-flag poll, and no Baidu Pan"),
    'TIDAL_NO_URL': ('unported', "Download All (1.8.4): V2.1's URL thread is another (0x51c288); goes with Tidal "
                     'Downloads (REC_TIDAL_ID)'),
    'folder_click': ('unported', "Folder view's row click, a folder entered pushing its list in (1.9.0 dropped its "
                     "videos); V2.1's folder row click is not yet found"),
    'get_tidal_trackurl': ('native', "V2.1 launches an on-demand URL worker instead of waking a polling worker"),
    # 1.7.3
    'COVERINFO_CALL': ('unported', "1.7.3: a card app's cover by URL (addon.c art); the M1's ADDON_CAPS offers no art"),
    'systemset_wifi_page_init': ('unported', '1.7.3: Smart Wi-Fi; its stand-ins are m1plus_smart_wifi.c'),
    'stream_row': ('unported', "1.7.3: Smart Wi-Fi's held Tidal row; Smart Wi-Fi is unported"),
    'netservice_row': ('unported', "1.7.3: Smart Wi-Fi's held Network service rows; Smart Wi-Fi is unported"),
    # 1.8.8's 853726a6: Scan Folders' Cancel drops every kept tick (scan_folders.c ringnav_cancelchoice)
    'on_cancelchoice_onclick': ('q2only', "1.8.8: Scan Folders' Cancel; V2.1's page has none (its navbar holds Return, "
                                          'Now Playing and Select All): the kept ticks go when the page is left'),
    # 1.7.6
    'playermore_online': ('unported', "1.7.3: Smart Wi-Fi's held online match; Smart Wi-Fi is unported"),
    # 1.8.1's V1.36 sites. Most hold V1.36's own behaviour back to V1.34's: V2.1 behaves as V1.32 there.
    'ALBUM_LABELS': ('q2only', "V1.36's Albums rows set their labels' focus through set_hscroll_label_attribute; "
                               'V2.1 has no such function'),
    'FOCUS_RESTORE': ('q2only', "V1.36's Menu Mode focus restore on a reloaded page; V2.1 has none"),
    'HOME_KEYUP': ('q2only', "V1.36's home_page_init binds a key-up of its own; V2.1's binds none"),
    'HSCROLL_GAP': ('q2only', "V1.36's set_hscroll_label_attribute loop gap; V2.1 has no such function"),
    'KEYLOCK_LIT': ('q2only', "V1.36 applies Buttons lock on the lit lock window; V2.1's lock is V1.32's"),
    'KEY_ABORTED': ('q2only', "V1.36's input_device_status times an ended press again; V2.1's keeps V1.32's record"),
    'MORE_ARTIST_CLOSE': ('q2only', "Now Playing More's Artist info pages; V2.1 has no artistinfo_page"),
    'NAV_SHOWN': ('q2only', "V1.36's Show Navigation Bar (SYSSET NAVHIDE); V2.1 has none"),
    'NP_CENTRE': ('q2only', "V1.36's Now Playing key-up takes Centre; V2.1's is V1.32's"),
    # 1.8.9
    'SCAN_CENTRE': ('q2only', "V1.34's Update Library key-up (updatemusic_dialog_on_keyup) stops the scan on Centre; "
                              "V2.1's Update Local Music (dialog_scanmusic_dialog_init, 0x47bba8) binds no key-up and "
                              'tests no key'),
    'rotate_bgra8888_image': ('q2only', "the flush's word-a-pixel turn is the Q2's 270 alone (the UI landscape, the "
                                        "panel portrait); V2.1's panel and UI are both portrait, and its flush turns "
                                        '0 or 180 only (tk_set_lcd_orientation from main, awtk_configinit and the '
                                        'screen-rotate page), so ringnav_rotate would always fall through to stock'),
    'VOL_DARK': ('q2only', "V1.36's volume dialog leaves at once with the screen off; V2.1 has no "
                           'volume_dialog_on_keyup, its knob is the volume'),
    'WHEEL_MODE': ('q2only', "V1.36's Wheel Function (SYSSET WHEELMODE); V2.1 has none"),
    # 1.9.1
    'locale_info_tr': ('unported', "1.9.1's Languages (language.c): a card language pack's translation of every stock "
                                   'text; V2.1 has locale_info_tr (0x658db4), not pinned; a new feature, not ported in a '
                                   'merge step'),
    'systemset_language_page_init': ('unported', "1.9.1's Languages: the Language page's rows of the card's packs; "
                                                 "V2.1's page is its own (0x4a80b0), and the M1's System Setting hides "
                                                 'Language (1.8.4)'),
    'BT_SERVICE': ('unported', "1.9.1's Receive Audio (c37ef8a9): checkBluetoothStatus' getBtService sites at V2.1's "
                               "0x4d5a10 not pinned; the Bluetooth page's row is hidden on the M1"),
    # 1.9.2
    'NP_TICK': ('unported', "1.9.2's 0cf5606d: Now Playing's update skipped while the screen is off. V2.1's twin is its "
                            "500 ms player timer (0x53cf48, player_timer_start's), whose bal show_player_face (0x53bab4) "
                            "at 0x53cffc passes no force; which of V2.1's flags (autochange_refresh, "
                            "parsecover_finishflag, albumcover_finishflag) its update consumes isn't pinned, and the "
                            "M1's np_update_poll, which runs the owed update, returns at once (m1plus_np_view.c); "
                            'a new feature, not ported in a merge step'),
    # 2.0.0
    'toolsParseM3u8Format': ('unported', "2.0.0's ae7c1e2a: stock's converted and copied files take any name; V2.1's "
                                         "M3U8 parser's system() calls are not pinned"),
    'toolsLoadDirectory': ('unported', "2.0.0's ae7c1e2a: stock's converted and copied files take any name; V2.1's "
                                       "directory loader's calls are not pinned"),
    'COPY_CALLS': ('unported', "2.0.0's ae7c1e2a: the .lrc and thumbnail cp commands; V2.1's are not pinned"),
    'png_thumb': ('unported', "2.0.0's a98e3a2c: an oversized embedded picture made by ffmpeg; V2.1 has no "
                              'png_thumb symbol and its thumbnailers are not pinned'),
    'jpeg_thumb': ('unported', "2.0.0's a98e3a2c: an oversized embedded picture made by ffmpeg; V2.1 has no "
                               'jpeg_thumb symbol and its thumbnailers are not pinned'),
    'toolsGetTidalPictureInfo': ('unported', "2.0.0's e3205bf6: a folder image or online cover too big for stock's "
                                             'decoders goes to ffmpeg; V2.1 is not pinned'),
    'toolsGetPictureInfo': ('unported', "2.0.0's fa398930: the thumbnailer's probe keeps big pictures from stock; "
                                        'V2.1 is not pinned'),
    'airplaySetArtcoverInfo': ('unported', "2.0.0's fb70d09e: an AirPlay cover's name passed on only as the receiver "
                                           'writes it; V2.1 has no airplaySetArtcoverInfo symbol'),
    'systemset_datetime_page_init': ('native', "2.0.0's 295a38e1 Date & Time 24-Hour row: V2.1's page keeps its own "
                                               '(datetime_24h, TIME24H)'),
    'LOCK_CLOCK_FORMAT': ('native', "2.0.0's 295a38e1: V2.1's lock clock keeps its 12-hour pair (m1plus.py "
                                    'LOCK_CLOCK_12H) and follows its own 24-hour row'),
    'setsavepower_time': ('unported', "2.0.0's cba09d3d: Auto-shutdown's added times; V2.1's power settings are "
                                      'not pinned'),
    'SHUTDOWN_KEEP': ('unported', "2.0.0's cba09d3d: Auto-shutdown's added times; V2.1's config_init is not pinned"),
    'SHUTDOWN_ROWS': ('unported', "2.0.0's cba09d3d: Auto-shutdown's added times; V2.1's Standby rows are not pinned"),
    'SHUTDOWN_LABEL': ('unported', "2.0.0's cba09d3d: Auto-shutdown's added times; V2.1's Standby rows are not "
                                   'pinned'),
    'SHUTDOWN_LABEL_CALL': ('unported', "2.0.0's cba09d3d: Auto-shutdown's added times; V2.1's Standby rows are not "
                                        'pinned'),
    'MORE_ARTIST_ROW': ('unported', "2.0.0's 9b71dbfc: Now Playing's Artist info by album artist; V2.1's playermore "
                                    'row is not pinned'),
    'HOST_UART': ('native', "2.0.0's 384c0650: V2.1 has no AT command poll on a USB serial adapter (no ttyUSB0)"),
    'TIDAL_URL_COPY': ('unported', "2.0.0's aa1875a9: a Tidal stream address too long for the player; V2.1's URL "
                                   'worker (get_tidal_trackurl) is another and not pinned'),
}
# 1.8.1's other build() steps, each ruled out for the M1 (the rows docs/m1plus-unported.md takes):
#   check_layout: build() here checks the same three (payload below SCRATCH, scratch start, M1PLUS_SCRATCH_MAX:
#     SCRATCH_MAX plus the M1's 32 KB);
#   STOCK_PAGES: stock V1.36's coverflow, spectrum and vu pages, dropped from its image; V2.1 has none;
#   WHEELMODE (DEFAULT_CONFIG_OFF): V1.36's Wheel Function key; V2.1 has none;
#   pane_icon: Classic's Streaming pane icons; Classic is unported.
# 1.8.4's, each ruled out likewise:
#   TIDAL_NO_URL and the TIDAL_ALL_RET checks: V1.36's stream-URL thread answers Download All without a URL; V2.1's
#     URL thread is another (0x51c288) and Download All rides on Tidal Downloads, unported (TIDAL_ALL_RET M1_UNPORTED);
#   CONTEXT_DATA's tidalsongid and tidalmutex: zero stubs on the M1 (V2.1 has tidalStreamingLevelNext); only
#     tidal_poll reads them, which returns at once with no Download All run;
#   SCRATCH 0xbd0000: link.ld and SCRATCH are shared, so the M1's moves with it; V2.1's demo maps nothing past its
#     data's end (0xa10fc8) and the payload's segment is its last, so the room above stays the M1's own.
# 1.8.8's (PNG_GUARDS, BT_GRACE and toolsWriteConfig are ported; BOOT_HOOK's print-fatal-signals comes with BOOT_HOOK):
#   FACE_RANGES: Vietnamese's letters kept in the bundled faces; the M1 has no bold face (BOLD_RANGES);
#   default_config's final newline: V2.1's config.ini already ends with one;
#   art.py's DARK_STATE (Classic's dark bar's play state, dropped): Classic is unported.
# 1.8.9's (rotate_bgra8888_image and SCAN_CENTRE are q2only above; BOOT_HOOK's Bluetooth cleanup after Rockbox comes
# with BOOT_HOOK):
#   LABELS' Require Output (Beta): V2.1 has no Headphones Required row (check_forbid_play_no_headset);
#   drawn's check that themes sharing art draw it alike, and art.py's flat_ images: the M1 takes no theme art, and
#     the flat look is held back from its Modern (m1_themes);
#   assets/themes/classic-modern: Classic's sets, left out with Classic (m1_themes).
# 1.9.1's (BT_SERVICE, locale_info_tr and systemset_language_page_init are unported above; STANDBY_UMOUNT and card apps
# without root, CARD_MOUNT_M1PLUS below, are ported; the A2DP Sink default, BT_SINK_DEFAULT in patch_bluealsa and BT_KEEPALIVE's BTRECEIVE test, comes with them, and with no
# Receive Audio row BTRECEIVE stays unset, so bluealsa starts as the Q2's with Receive Audio on):
#   SCRATCH 0xbf0000 and SCRATCH_MAX 256 KB: shared, as 1.8.4's move; V2.1 maps nothing in 0xa10fc8-0xc38000;
#   FONT_GLYPH_LEAF: Languages' glyph fallback (script.c ringnav_font_glyph); V2.1's font_get_glyph (0x6508b0) is the
#     same leaf, left unhooked with Languages;
#   STOCK_BY_ADDRESS and the stock_call_ stubs (99d35f4f, cf1e0a9c): the M1's stock calls stay direct casts
#     (compile_common), with about 158 KB of room under SCRATCH;
#   zero_pdr on stock's other executables and libraries, bluealsa, bluetoothd and libtag_c (2eb4894b): the M1 zeroes
#     demo's alone (PDR_M1PLUS); its rootfs has 1.4 MB over ROOTFS_FREE_MIN;
#   the build summary's room line: m1plus.build prints none.
# 1.9.2's (NP_TICK is unported above; LABELS' msg_lowarn and msg_actionnotsupport are in M1_LABELS, V2.1's en_US.bin
# holding both with the Q2's old text):
#   LABELS' msg_noheadset and msg_no_storage: V2.1's en_US.bin has neither key;
#   GLOBALS g_sleepflag and CONTEXT_DATA g_sleep_time (sleep_row.c): zero stubs, as Power's Sleep Timer row is unported
#     (ringnav_powermanager is m1plus_nav_power.c's); V2.1's are sleepflag (1 B) and sleep_time (4 B);
#   GLOBALS g_autochange_flag, g_forcerefresh_flag and g_playcover_finishflag: zero stubs, read only by
#     ringnav_np_tick (NP_TICK).
# 1.9.4's (LOCK_DARK_CALL and the Power switch callbacks are ported; BOOT_HOOK's takeover hand-over, TAKEOVER_FLAG for
# ROCKBOX_FLAG, comes with BOOT_HOOK; saver_unlock is in M1PLUS_PRIVATE_FUNCTIONS):
#   WHEEL_LOG_HOOK's new anchor: --dev's wheel log is the touch wheel's; the M1 takes no WHEEL_LOG_HOOK;
#   GLOBALS g_standbyflag and g_savepower_mode: V2.1's standbyflag byte and savepowermode word.
#   offsets.inc's CLOCK_EDGE (3376e0b6, the iPod bar's clock edge checked in test/build.py instead): gone from
#     m1plus_offsets.inc too.
# Card apps without root (1.9.1's a53d8769 and 5579051d, build.py APP_UID): V2.1 mounts the card as V1.32 does. Its mdev
# script (SD_MOUNT: boot, a card put in, and Standby's resume, where the card drops out over into_standby's suspend and
# the script mounts it again, as into_standby's toolsCheckMount wait shows), wifi_connect.sh, passwd and group hold the
# Q2's lines, so build.py's hooks and q2mount go in unchanged. usbmode_exit (0x54575c) sprintfs the same
# "ntfs-3g %s /mnt/mmc" for system() through its one addiu, and its plain "mount %s /mnt/mmc" (0x74aa28) only when that
# fails. The line's tail "mnt/mmc" (0x7523bc) is also the folder the System Update thread (0x471070) hands
# update_firmware (its addiu at 0x47109c), so CARD_MOUNT_LINE keeps it there, as on the Q2.
CARD_MOUNT_M1PLUS = (0x7523b0, (0x5458c8, 0x24a523b0))  # addiu $a1, $a1, 0x23b0
# M1 only: V2.1's Format (format_sdcard, 0x4d88c0; V1.32 has none) mounts the new volume with that plain mount line, which
# would leave a formatted card root's and every app root until the next mount. Its addiu at 0x4d8a4c takes q2mount's line
# instead (q2mount reads only $1), so it mounts for APP_UID too, with stock's plain mount as q2mount's last try.
FORMAT_MOUNT_M1PLUS = (0x4d8a4c, 0x24a5aa28, 0x24a523b0)  # addiu $a1, $a1, -0x55d8 -> 0x23b0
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
# The config a reset copies to /mnt/data, as build.py's default_config: Standby starts off (V2.1's config_init reads
# STANDBYMODE into standbyflag, and to_poweroptions never stands by with it 0). V2.1's says COVERMODE=0 already, and
# WHEELMODE is ruled out above.
M1PLUS_CONFIG_OFF = (b'STANDBYMODE',)
PDR_M1PLUS = (0x5f388c, 0x65800)  # demo's .pdr, as build.py's PDR
M1PLUS_GLOBAL_ALIASES = {
    'g_usbmode': 'usb_mode',  # V2.1 usbmode_page_init's saved storage/DAC choice

    'g_playspeed_mode': 'playspeed_mode',
    'g_backlight_status': 'backlight_status',
    'g_lockscreen_pageflag': 'lockscreen_pageflag',
    # The Lock screen's switch (lockscreen.c lockscreen_dark, 1.9.4): a byte, as V1.36's; config_init sets it, the Lock
    # screen page (0x4ab2a8) flips it, and on_wm_keyup_fun's wake (0x4cdca0) and into_standby read it
    'g_screensaver_mode': 'screensaver_mode',
    'g_keylock_flag': 'keylock_flag',
    'g_keylock_mode': 'keylock_mode',
    'g_bluetoothflag': 'bluetoothflag',
    'g_usblink_status': 'usblink_status',
    'g_equalizer_flag': 'equalizer_flag',
    'g_playcover_type': 'playcover_type',
    'g_folder_layer': 'folder_layer',
    'g_otg_status': 'otg_status',
    'g_delete_flag': 'delete_flag',
    'g_volume': 'volume',
    'g_po_status': 'po_status',
    'g_bal_status': 'bal_status',
    'g_usbvol_mode': 'usbvol_mode',
    'g_usbdac_chargeflag': 'usbdac_chargeflag',
    'g_memory_play': 'memory_play',
    'g_headset_output': 'headset_output',
    'g_usbdet_value': 'usbdet_value',
    'g_time24h_flag': 'time24hflag',
    'bt__recv_pageflag': 'btrecv_pageflag',
    'g_maxvolume': 'max_volume',
    'g_carmode': 'car_mode',
    'g_standbyflag': 'standbyflag',
    'g_savepower_mode': 'savepowermode',
    # In-Vehicle Mode's row (pod_click) zeroes it as V2.1's System row does (on_syssetback_onclick, 0x4ad8f8): a word of
    # 0-2 that the window manager's handlers read, so the payload's byte write of 0 clears it.
    'g_carmode_state': 'carmode_startflag',
    # Controls' Double Tap to Turn On (m1plus_nav_display.c), as V2.1's System row flips it (0x4ad930)
    'g_doublewake_flag': 'doublewake_flag',
    # Matched by their users in both firmwares (config_init's first-boot guide; folder_enter and
    # folder_back clear the navbar state).
    'g_guideflag': 'first_guideflag',
    'g_navbar_status': 'navigation_status',
    'g_btvolume': 'btsource_volume',
    'g_rotate_mode': 'rotate_mode',
    'g_time_zone': 'time_zone',
    # A game's dim (addon.c, 1.8.9): the Brightness level, which V2.1 gives the panel as toolSetBackLight(lightness + 1)
    # (screen_action, 0x4e71c0), as V1.36's config_lightness does g_lightness. V2.1's is a word, V1.36's a byte: 0-100
    # either way, so the low byte the payload reads is the level.
    'g_lightness': 'lightness',
    # Songs' sort (navigation.c songs_sorted, 1.6.3): V2.1's getAllMusic takes no argument and reads it itself
    'g_sort_flag': 'sort_flag',
    # Tidal's playlist and album pages wait for 2 in it (tidal.c ringnav_tidal_playlist, ringnav_tidal_album). V2.1 has
    # no tidal_collection_thread_run: its My Collection waits for the thread's end, so the payload's flag is a stub.
    'tidal_albuminfo_thread_run': 'tidaldetail_thread_run',
    # A multi-select page's select-all picture (scan_folders.c): set_selectindex's "every row is ticked"
    # (on_allchoice_onclick toggles it, set_allchoice_btn draws it). V2.1's is a word of 0 or 1, the payload's write its
    # low byte.
    'g_allselect_flag': 'all_selectflag',
}
# V2.1 globals V1.32 lacks, read as GLOBALS are. Bluetooth keeps its own level, [PLAYSET] BTVOLUME:
# the volume dialog (on_volume_tsup_fun), status bar and set_devicevolume use it while headset_output
# is 2, and `volume` stays the jacks'. on_wm_keyup_fun swaps Previous and Next, and the volume keys,
# while rotate_mode is 1 (the rotated screen, 0x4cd9f8). doublewake_flag is Double Tap to Turn On's (SYSSET DOUBLEWAKE).
M1PLUS_GLOBALS = ['g_btvolume', 'g_rotate_mode', 'g_doublewake_flag']
# V2.1 data V1.32 lacks, read as CONTEXT_DATA is (sizes checked). The grid's cards (pdeq_choicemenu) left with the iPod
# Home (ipod-ui 4.5); Tidal's session holds the saved login m1_tidal_login reads (TIDAL_SAVED_LOGIN).
M1PLUS_CONTEXT_DATA = {'theTidal': 2628}
# Renamed in V2.1; each has the size of its V1.32 counterpart (checked in m1plus_symbols).
M1PLUS_CONTEXT_ALIASES = {
    # The track whose cover the player's files hold (ipod-ui 4.5, Home's art): parseplaycover_thd clears it while it
    # parses (0x4defec) and writes the track's path once its files are written (0x4df1a0), as V1.32's g_lastcover_url.
    'g_lastcover_url': 'savecover_path',
    'g_folder_path': 'folder_path',
    'g_dacoff_time': 'dacoff_time',
    'g_power_capacity': 'power_capacity',
    'g_screensaver_picture': 'screensaver_picture',
    'g_memory_info': 'meminfo_save',
    'g_class_type': 'cur_classtype',
    'g_local_classinfo_save': 'classinfo_save',
    'p_deque_showlist': 'pdeq_showlist',
    'p_deque_playlist': 'pdeq_playlist',  # the playlists getAllPlayList loads (loadLocalClassList, 0x4ee634)
    'p_vector_select_record': 'pvec_selectrecord',
    'g_play_id3_info': 'playsong_id3info',
    'p_deque_screensaverlist': 'pdeq_screensaverlist',
    'g_power_chargestate': 'pmucharge_status',  # get_battery_capacity keeps 0-2 in both
    # The pull-down (ipod-ui 4.7): on_wm_tsmove_fun and dropdown_dialog's handlers keep V1.32's states (1 and 2 dragged
    # or sliding, 3 open, 0 shut; m1plus_ipod.json quick), and the window manager's pointer-down the touch's start
    'g_dropdown_menu_state': 'dropdown_menu_state',
    'g_pressdown_y': 'pressdown_y',
}
# V1.32's g_artist_type (load_localclass_list's flag) has no V2.1 twin: loadLocalClassList reads
# artist_type itself, which home_page_init saves, so the payload's flag keeps its own storage.
# A V1.32 global with no V2.1 counterpart gets zeroed storage of its own in the payload's .scratch
# (m1stub_<name>), never a guessed address. Every reader must treat zero as "off" or "none".
M1PLUS_STUB = 'm1stub_'
# V2.1 globals without a symbol. on_wm_keylong_fun sets this byte on a long power (knob) press
# (0x4cde14) and on_wm_keyup_fun drops that release and clears it (0x4cdc5c), as V1.32 does.
M1PLUS_RAW_GLOBALS = {'g_power_longkey': 0xa041b8}
# Local V2.1 routines, each checked to be a PIC entry with V2.1's GOT base.
M1PLUS_PRIVATE_FUNCTIONS = {
    'm1_home_click': 0x533b80,  # V2.1 Home destination dispatcher; widget name is the native menu id
    'playlist_delete_click': 0x53dbcc,  # playlist_page's Delete button click (widget_on at 0x53d78c), hooked
    'standby_row': 0x4a97c4,  # Power's standby_listitem0 with the window as ctx
    'shutdown_row': 0x4a966c,  # Power's standby_listitem1, Auto-shutdown

    # The status bar's 1 s tick (docs/m1plus-ipod-ui.md 4.2): systembar_timer_start (0x5453c8) arms a 1000 ms timer on
    # 0x545394, which calls this with 0. It finds the bar's widgets by name from the system_bar global, as the Q2's
    # systembar_showface finds them from its argument, and sets their images and text but not their geometry.
    'systembar_showface': 0x544b48,
    'slide_menu_on_scroll_done': 0x6123f4,  # what slide_menu's scroll_to binds to its animator's end (0x612320)
    'folder_refresh': 0x5318ac,  # folder_page_init's (0x53354c): navbar and table from pdeq_showlist
    'album_row': 0x4e93c8,  # getAllAlbum's toolsQueryDbTable callback (0x4ea458): a record to tools_pdeq_directory
    # select * rows' sqlite3_exec callback, a song record from each songtable row (library_lists.c songs_by_path): what
    # sort_filename (0x4ea138) hands toolsQueryDbTableAndSort, as V1.36's sort_filename hands it 0x506428
    'db_song_row_callback': 0x4e9058,
    'gif_image_create': 0x5fb69c,
    'mcl_shuffle_pick': 0x5d03b0,  # mclNextSong's and mclPrevSong's shuffle pick (SHUFFLE_CALL)
    # The Lock screen page's pick (systemset_screensaver_page_init's visit binds the first six
    # pictures' clicks to it): the picture's index into pdeq_screensaverlist, saved and checked
    'saver_pick': 0x4ab52c,
    'mcl_preload': 0x5d0ea4,  # the gapless pick and its open, hooked (M1PLUS_HOOKS) as on the Q2
    'mcl_open_preload': 0x5d0bd8,
    'btmenu_rows': 0x4a3734,  # the Bluetooth page's list: switch, name, quality, volume, search, devices
    # Now Playing's info page: its labels from the playing track, "Label:value" (show_player_face's bal, NP_INFO_CALL)
    'np_info': 0x539c40,
    'volume_refresh': 0x47d664,  # the volume dialog's label, bar and slider from the output's level (on_volume_tsup_fun)
    # The library title bar's Search button (0x5230a8 binds it, in search_style): navigator_to("search_page"), V2.1's
    # library search, which pull to search opens (ipod-ui 4.4; m1plus_ipod.json private_prologues).
    'stock_search': 0x523304,
    # playlist_page's rows (playlist_page_init's, its to-foreground's and New Playlist's bal): V1.32's 0x4b2dac but for
    # its argument, any of the page's widgets (New Playlist passes its row), whose window it takes (widget_get_window)
    'playlist_rebuild': 0x53e74c,
    # Scan Folders' row click: the table's on_create_row (0x4ac378) binds it to a row's click (widget_child_on, 0x10c),
    # the window its ctx. Left of TICK_COLUMN it ticks the row (set_selectindex), past it opens it (specfolder_enter)
    'specfolder_click': 0x4ac3c8,
    # The lock window's slide (event 0x2004), as V1.36's saver_unlock (0x53ec68): screensaver_page_init's visit
    # (0x53f1bc) binds it with the window (0x53f3a8); it ends the window's timer_id timer, then closes the window
    # (0x53f4f8). lock_glance.c's unlock calls it (1.9.4).
    'saver_unlock': 0x53f434,
}
# V1.32 routines V2.1 has no twin of yet, called only from a Q2 hook the M1 leaves unported: declared
# with no address, so the page compiles and --gc-sections drops it. The link fails if live code
# reaches one (not for navigation.c: M1PLUS_SHIMS). Each goes with its hook's U4 row.
M1PLUS_UNRESOLVED = {
    'on_home_stream_onclick': "Classic Home Streaming pane; Classic is unported",
    'ab_x': "Classic A-B fitted bar; AB_X_CALLS is unported",
    'fwupdate_tf': 'Network Update (netupdate.c): stock\'s TF card update, systemset_fwupdate_page_init unported',
    # 1.8.4: Network Update checks a download's SHA-256 with stock V1.36's AWTK (netupdate.c netupdate_sha256); V2.1's
    # AWTK has no tk_sha256_*. 029d2b0e's App Store install checks its zip with it too: on M1 netupdate.c's
    # install() skips that check (!M1PLUS), as before
    'tk_sha256_init': 'Network Update and the App Store\'s zip check (netupdate.c netupdate_sha256): unported',
    'tk_sha256_hash': 'Network Update and the App Store\'s zip check (netupdate.c netupdate_sha256): unported',
    'tk_sha256_done': 'Network Update and the App Store\'s zip check (netupdate.c netupdate_sha256): unported',
    # Home's Library list in Split (coverflow.c home_library, 1.6.7): bound only where Home's asset has
    # list_view_homelib, a geometry set's home_lib, which only Classic's has (unported on M1)
    'on_home_music_onclick': "Classic's Home Library list (coverflow.c home_library): Classic is unported",
}
# V1.32 routines V2.1 has no twin of that navigation.c names, which is one section (the tests call its unhooked
# routines, so --gc-sections cannot drop any): a stand-in in patch/m1plus_nav_shims.c under the same name, as (status, why).
# The shipped payload drops the ones nothing calls. native: V2.1 does it itself; q2only: by design; unported: the
# docs/m1plus-ipod-ui.md item that ports it. test/m1plus/ports.py reports them.
# NAVIGATION files the M1 compiles an M1 file of stand-ins for: the feature is unported (M1PLUS_PORTS' rows of its hooks)
M1PLUS_NAV_STANDINS = {
    'smart_wifi.c': 'm1plus_smart_wifi.c',  # Smart Wi-Fi (1.7.3): the radio as the user left it
    'setup.c': 'm1plus_setup.c',  # first-run Setup (2.0.0): it never opens
    'startup_pick.c': 'm1plus_startup_pick.c',  # Startup Screen (2.0.0): no row, no GIF at boot
}
# No V2.1 hooks or live callers for these new Q2 features yet.
M1PLUS_UNPORTED_SOURCES = {
    'album_sort.c', 'albumskip.c', 'btmeta.c', 'discs.c', 'lastfm_link.c', 'library_scan.c',
    'name_sort.c', 'playlist_repair.c', 'record_sort.c', 'scan_subfolder.c',
    'tag_split.c', 'wifi_name.c', 'window_split.c',
}
M1PLUS_SHIMS = {
    'buzzeer_switch': ('q2only', 'Key Tone; V2.1 has no buzzer command (progress 15)'),
    'tk_str_end_with': ('ported', "its own C: V2.1's AWTK lacks it"),
    'image_manager_unload_bitmap_by_name': ('ported', "its own C on V2.1's image_manager_lookup and "
                                            'image_manager_unload_bitmap (ipod-ui 4.5)'),
    # 1.8.1's V1.36 routines
    'check_forbid_play_no_headset': ('unported', "1.8.1: Headphones Required; V2.1 has no such setting, so nothing "
                                                 'is forbidden'),
    'sort_playlist_addtime': ('ported', "V2.1's getMusicByPlayList, whose one order is V1.36's Time added"),
    # 1.8.4's V1.36 routines
    'album_covermode': ('q2only', "1.8.4: Album View's grid (library_lists.c album_view_toggle); V2.1's album_page has "
                                  'no grid or switch'),
    'widget_vtable_on_paint_self': ('ported', "1.8.4: script.c's bold fallback (font_weight.c's until 1.8.8); its own C "
                                              "on V2.1's flat vtable (W_VT, VT_ON_PAINT_SELF), as V2.1's "
                                              'widget_on_paint_self calls it'),
    # 2.0.0's
    'stbtt_FindGlyphIndex': ('unported', "2.0.0's store theme fonts (theme_fonts.c picked_face): no glyph of a face's "
                                         'own, as the Theme Store is unported; V2.1\'s stb_truetype is static'),
}
M1PLUS_FUNCTION_ALIASES = {
    'device_set_volume': 'set_devicevolume',
    'config_outputchannel': 'set_outputchannel',
    # ringnav_boot's paused boot resume (ipod-ui 4.5): (queue, index, class, mode), as playing_page_init (0x53d28c) calls it
    'player_start': 'start_player',
    'player_stop': 'stop_player',  # mclStop with the mute, seek, play status and headset updates (V1.32 has both)
    'player_play_pause': 'play_pause_music',
    'player_prev_music': 'prev_music',
    'player_next_music': 'next_music',
    'player_save_start': 'save_start_player',
    # A game's audio (addon.c, 1.8.9): V2.1's save_stop_player (0x4e2304) is V1.36's player_save_stop, call for call
    # (mclGetPlayStatus, then unless 1 mclGetPlayTime, mclSetSavePlayStatus, mclSetStartSeekTime, ..., mclStop), less
    # V1.36's trailing 300 ms usleep
    'player_save_stop': 'save_stop_player',
    'folder_reload_data': 'folder_reload',
    'player_playtime_and_length': 'get_playtimeandlength',
    'player_seek_time': 'seek_time',
    # Previous's restart ask (playback.c ringnav_seek_start, 1.6.7): prev_music's bal seek_starttime (0x4e4320),
    # whose own bal get_playtime (0x4e0430) is V1.32's player_playtime but for its end: V2.1 returns the raw
    # difference, no clamp at 0, which "> 10" reads alike
    'player_seek_start': 'seek_starttime',
    'player_playtime': 'get_playtime',
    'switch_charge_enable': 'toolsSetChargeSwitch',
    # Now Playing's position timer, which the scrub stops and restarts: V2.1's playing_page_init starts
    # player_timer_start (0x53c210) and player_timer_clear (0x53c758) ends it. V1.32's shape; the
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
    # V2.1's clears one enter-history deque where V1.32's clears two, and its flags are words.
    'folder_reset_variable': 'clear_foldervariate',
    # Library -> Songs' load (navigation.c songs_load, 1.6.3): loadLocalClassList's default calls it with
    # 0xf001 after getAllMusic, where V1.32's load_localclass_list calls music_nagvation_title
    'music_nagvation_title': 'musicNagvationTitle',
}
M1PLUS_HOOKS = {
    'widget_on_paint_border': (0x668810, 'ringnav_paint', 'paint'),
    'systembar_showface': (0x544b48, 'ringnav_showface', 'showface'),  # V2.1's show_sysbar_face (ipod-ui 4.2)
    # The iPod UI's paint backbone (ipod-ui 4.1): the selection bar behind the rows, the accents and Light Mode on every
    # style colour and cached image, and each window's asset
    'widget_on_paint_background': (0x66b778, 'ringnav_paint_bg', 'paint_bg'),
    'style_get_color': (0x659fcc, 'ringnav_style_color', 'color'),
    'image_manager_add': (0x655638, 'ringnav_image_add', 'image'),
    'ui_loader_load_widget_with_parent': (0x663a74, 'ringnav_ui_load', 'ui_load'),
    'widget_dispatch': (0x66cec8, 'ringnav_dispatch', 'dispatch'),
    # Quick Settings (ipod-ui 4.7): V2.1's pull-down, dialog/dropdown_dialog, for V1.32's statusbar_dialog: the holds
    # (Wi-Fi, Bluetooth, the EQ page) and quick_cancel; the lock label stays V2.1's (quick_lock is native)
    'dialog_dropdown_dialog_init': (0x475f04, 'ringnav_quick_settings', 'quicksettings'),
    'on_wm_keylong_fun': (0x4cdd9c, 'ringnav_keylong', 'keylong'),
    'playset_equalizer_page_init': (0x49e358, 'peq_page_init', None),
    'set_equalizer_value': (0x4d851c, 'peq_stock_eq', 'eq'),
    'home_page_init': (0x534cd4, 'coverflow_home', 'home'),
    'toolsQueryDbTable': (0x5ee77c, 'ringnav_library_query', 'dbquery'),
    # Songs by filename and by format (sort_filename, sort_format); V2.1's title sort runs toolsQueryDbTable
    'toolsQueryDbTableAndSort': (0x5ee9ac, 'ringnav_sorted_query', 'sorted_query'),
    'scanAllMusicFile': (0x4e9df4, 'coverflow_scan_all', 'scan_all'),
    'scanSpecFolder': (0x4e9e90, 'coverflow_scan_folder', 'scan_folder'),
    'deleteMusicFromMusicDb': (0x4ede44, 'coverflow_delete_song', 'delete_song'),
    'main_loop_sleep_default': (0x658f70, 'ringnav_sleep', 'sleep'),
    'systemset_about_page_init': (0x4a170c, 'ringnav_about', 'about'),
    'folder_page_init': (0x53349c, 'ringnav_folder', 'folder'),
    'folder_back': (0x4dbecc, 'ringnav_folder_back', 'folder_back'),
    # Folder's roots (V1.36's folder_load_top): OTG only with a drive plugged in (g_otg_status)
    'load_rootfolder': (0x4db51c, 'ringnav_folder_top', 'folder_top'),
    'window_manager_dispatch_input_event': (0x677b74, 'ringnav_input', 'input'),
    # SyncLink's (Eddict Player's) play/pause, previous and next pass the Buttons lock (#113): on_wm_idle_status posts
    # them as 213, 214 and 215, a press and a release (0x4cec70), and on_wm_keyup_fun drops them dark, locked, in a mode
    # other than 1 (0x4cda44), as it does the buttons
    'main_loop_post_key_event': (0x693d9c, 'ringnav_post_key', 'post_key'),
    'systemset_sysset_page_init': (0x4ada78, 'ringnav_systemset', 'systemset'),
    'systemset_display_page_init': (0x4a5eb8, 'ringnav_display', 'display'),
    'get_screensaver_image': (0x4d7524, 'lockscreen_images', 'saverlist'),
    'save_memoryplay_info': (0x4e3340, 'ringnav_savequeue', 'savequeue'),
    # A reboot and the card update are clean ends (ringnav_clean_end: the watchdog stops, no crash log at the next
    # boot) and save the queue first, as power-off does (1.5.0). V2.1's update is the card's alone: its dialog's
    # init stops the player and starts the update_firmware thread (0x471070), whose timer (0x471198) reboots; it
    # stands for V1.32's dialog_checkfw_dialog_init. A power key held (on_poweroff_keylong_fun, 0x53ebf0) runs
    # reboot itself: a forced restart, logged as one.
    'device_reboot': (0x4e743c, 'ringnav_reboot', 'reboot'),
    'dialog_cardupdate_dialog_init': (0x471578, 'ringnav_checkfw', 'checkfw'),
    'mclLoadPlayList': (0x5d1f28, 'ringnav_load', 'load'),
    'mclNextSong': (0x5d5800, 'ringnav_next', 'next'),
    'mclPrevSong': (0x5d56dc, 'ringnav_prev', 'prev'),
    'mclSetPlayMode': (0x5d278c, 'ringnav_mode', 'mode'),
    'mclSetPlaySpeed': (0x5d281c, 'ringnav_speed', 'speed'),
    # A queue row's pick (View Queue, stock's View Queue dialog, a queue delete) in a shuffle's play
    # order: V1.32's player_start_queue. The payload's player_start_queue calls reach it by alias.
    'start_playqueue': (0x4e47d0, 'ringnav_start_queue', 'start_queue'),
    # 1.6.7's press timing and restart ask: a pick of the playing file keeps it playing (its callers' return
    # addresses, m1plus_offsets.inc PAGE_PICK_RET and ALBUM_PLAY_RET), Previous past 10 s asks before it
    # restarts a held place (prev_music's only call), and a user's seek stamps a press (the slider's two
    # GOT calls, 0x53c5bc and 0x53c70c). V1.32's player_start, player_seek_start and player_seek_time.
    'start_player': (0x4e4648, 'ringnav_player_start', 'player_start'),
    'seek_starttime': (0x4e03cc, 'ringnav_seek_start', 'seek_start'),
    'seek_time': (0x4e0544, 'ringnav_seek_time', 'seek_time'),
    # A track's LYRICS tag without a .lrc; stock's loader runs first, from every caller's GOT call
    'mclLoadExLyric': (0x5d41e4, 'ringnav_lyric', 'lyric'),
    # An .lrc's UTF-8 test (1.5.9), the local loader's (bal at 0x5d3d34) and the match page's (online_loadexlyric,
    # GOT call at 0x508da0): V2.1's reads 6 bytes from the first non-ASCII one and no 4-byte character, as V1.32's did
    'mclIsUtf8WithoutBOM': (0x5d1824, 'ringnav_lrc_utf8', None),
    # Online lyric and cover search: LRCLIB, then MusicBrainz and iTunes, before stock's Kugou. Both,
    # online_getkeyword_info and online_setkeyword_info are V1.32's but for their data addresses.
    'kugou_obtainlyric': (0x509ee4, 'ringnav_lyric_search', None),  # LRCLIB alone (1.5.0): no stock trampoline
    'kugou_obtaincover': (0x50aa78, 'ringnav_cover_search', 'kugoucover'),
    # The status bar's Wi-Fi signal from rtl8733bs's rx_signal, which keeps the radio's power save;
    # V2.1's asks the radio (SIOCGIWSTATS), as V1.32's does
    'networkGetWifiSignal': (0x5d76a8, 'ringnav_wifi_signal', None),
    # Standby Limit: into_standby's suspend to RAM (V1.32's device_standby's), V1.32's instruction for
    # instruction; the M1's rtc-ingenic has the same wakealarm
    'toolsIntoStandby': (0x5e5228, 'ringnav_standby', 'standby'),
    # The USB charging guard (usb_charge.c): V2.1's toolsSetChargeSwitch (V1.36's switch_charge_enable) echoes 1 or 0 to the
    # AXP2101's battery/charger through system(); ringnav_usb_charge writes the file as the guard allows, for its callers
    # (usbmode_page_init's usbdac_chargeflag once a host links, the usbmode_exit wrapper's 1, allmusic_page_init's and
    # dialog_dialog_bt_test_init's 0) and Charge Limit's. config_init reads DAC_CHARGE with charging held; usb_detect is
    # PD17, a cable; check_usb_status, USB mode's poll.
    'toolsSetChargeSwitch': (0x5ec2c8, 'ringnav_usb_charge', None),
    'config_init': (0x4e5030, 'ringnav_usb_config', 'usb_config'),
    'usb_detect': (0x4d6f30, 'ringnav_usb_detect', 'usb_detect'),
    'check_usb_status': (0x4ce1e8, 'ringnav_usb_status', 'usb_status'),
    # Standby's resume waits at most 30 x 50 ms for the card's mount (into_standby's toolsCheckMount loop, 0x4e790c), as
    # the Q2's device_standby does: no removed and inserted toasts on the wake. V2.1's check_cardmount_status asks for
    # the toast with a word set to 1 (CARD_TOAST), where V1.36's stores a byte.
    'check_cardmount_status': (0x4ce3f0, 'ringnav_cardmount', 'cardmount'),
    # 1.8.8's settings writer (system.c ringnav_config_write): every save on a copy that replaces config.ini by rename.
    # V2.1's toolsWriteConfig and the toolsCopyFile it ends with are V1.36's instruction for instruction (only $gp's
    # base, strings' and GOT offsets differ): /tmp/tmp.cfg, then toolsCopyFile($s5, path) at 0x5e4684 and 0x5e4818.
    'toolsWriteConfig': (0x5e43f8, 'ringnav_config_write', 'config_write'),
    # Add to Playlist and Add to My Fav (2.9): batch_add_file commits one song at a time on the UI thread, so it runs
    # under the watchdog's long count (m1plus_batch_add.c). The Q2 doesn't hook it (V1.32's 0x4f4be8).
    'batch_add_file': (0x4da7dc, 'ringnav_batch_add', 'batchadd'),
    # Gapless: the next track's pick and its decoder's open, V1.32's moved
    'mcl_preload': (0x5d0ea4, 'ringnav_preload', 'preload'),
    'mcl_open_preload': (0x5d0bd8, 'ringnav_open_preload', 'open_preload'),
    # The Bluetooth page's list builder, rebuilt whole on every search and switch: Resume on Connect
    'btmenu_rows': (0x4a3734, 'ringnav_btrows', 'btrows'),
    'memeory_startplayer': (0x4e34dc, 'ringnav_memory', 'memory'),
    'systemset_netservice_page_init': (0x4a8c90, 'ringnav_netservice', 'netservice'),
    'systemset_powermanager_page_init': (0x4a9d18, 'ringnav_powermanager', 'power'),
    'standby_row': (0x4a97c4, 'ringnav_m1_standby_row', 'standby_row'),
    'shutdown_row': (0x4a966c, 'ringnav_m1_shutdown_row', 'shutdown_row'),
    'playset_playset_page_init': (0x4a0c88, 'ringnav_audioset', 'audioset'),
    'mclStartPlayer': (0x5d5300, 'ringnav_start_player', 'start_player'),
    'mcl_tidalStartPlayer': (0x5d5184, 'tidal_start', 'tidal'),
    # Tidal's playlist, album and favourite-tracks threads: every page, not stock's first 50 (tidal.c tidal_pages)
    'tidalPlaylistDetailThd': (0x516b9c, 'ringnav_tidal_playlist', 'tidalplaylist'),
    'tidalAlbumDetailThd': (0x5178cc, 'ringnav_tidal_album', 'tidalalbum'),
    'tidalColTracksThd': (0x51b2d4, 'ringnav_tidal_favs', 'tidalfavs'),
    'playing_page_init': (0x53d1e4, 'ringnav_playing', 'playing'),
    'bigcover_page_init': (0x529a24, 'ringnav_bigcover', 'bigcover'),
    'on_wm_keyup_fun': (0x4cd9ac, 'ringnav', 'keyup'),
    'on_wm_before_tsdown_fun': (0x4cd608, 'ringnav_touch', 'touch'),
    'screensaver_page_init': (0x53fd44, 'lockscreen_init', 'saver'),
    # The Lock screen page: its picture grid, Time show and About; V2.1 has no rows hook
    'systemset_screensaver_page_init': (0x4abe04, 'lockscreen_page', 'saverpage'),
    'loadLocalClassList': (0x4ee504, 'ringnav_localclass', 'localclass'),
    'loadAlbumdetailList': (0x4eea98, 'ringnav_album_detail', 'detail'),
    'change_music': (0x4e3cec, 'ringnav_change', 'change'),
    # Bluetooth absolute volume: V2.1 merged V1.32's mclSetLocalVol and mclSetBtVol into mclSetVol
    'mclSetVol': (0x5d4cb0, 'ringnav_btvol', 'btvol'),
    # The hold menu: its sortselect_dialog opens non-modal, as V1.32's init leaves it
    'dialog_sortselect_dialog_init': (0x47d358, 'qm_sortselect_init', 'sortselect'),
    # A manual Play/Pause (V2.1's playpause_quick_click, DLNA, the payload's own) is marked, so a
    # headset's automatic resume doesn't undo it: V1.32's player_play_pause, (void) -> int as V2.1's
    'play_pause_music': (0x4e43b4, 'ringnav_play_pause', 'pause'),
    # A FLAC's ALBUM ARTIST when libtag finds no ALBUMARTIST; V2.1's (a, info, path), V1.32's
    # instruction for instruction, keeps the album artist at +0x580
    'toolsGetMusicInfo': (0x5ec6a8, 'ringnav_music_info', 'music_info'),
    # A song's added date: the card's creation stamp, not the access time (coverflow.c, 1.6.4). V2.1's is V1.32's
    # (access check, then stat), its three callers in the library scan's song records.
    'toolsGetFileCreateTime': (0x5e4ac8, 'ringnav_file_created', 'file_created'),
    # USB mode's page, as a cable to a computer opens it, before stock unmounts the card for USB
    # storage: the card apps end first (addon_card_away). V2.1's init binds its window as V1.32's.
    'dialog_playmore_dialog_init': (0x479cc4, 'ringnav_playermore', 'playermore'),
    'usbmode_page_init': (0x545dd8, 'ringnav_usbmode', 'usbmode'),
    # Add to Playlist (ipod-ui 4.7): each playlist_page keeps the add mode it opened with, and Now Playing's picker
    # keeps its guarded pick on the rows New Playlist rebuilds
    'playlist_rebuild': (0x53e74c, 'ringnav_playlist', 'playlist'),
    # New Playlist and importPlayList's create (1.5.5): V2.1's allocator takes the first row whose id isn't its
    # index (0x4eed5c), so the name-ordered list (ringnav_library_query) gives it an occupied id, and it returns
    # that id although addPlayList ignored the failed insert. The Q2's allocator reads the ids under BEGIN IMMEDIATE.
    'createPlayListItem': (0x4eeca8, 'ringnav_playlist_create', None),
    # Delete Playlist (1.5.5): playlist_page's Delete button click, V2.1's own multi-select (no playlistsmore_page);
    # every ticked playlist in one transaction (m1plus_nav_playlist_delete.inc), where stock's batch_delete_file
    # (0x4e1408) deletes each header and its entries apart and says success whatever happened.
    'playlist_delete_click': (0x53dbcc, 'ringnav_playlist_delete', None),
    # The extra time zones (1.2.9, 1.5.0; CALL_SITES TIMEZONES): every saved index's TZ, and Time zone's rows, each
    # the offset in effect now, west to east. V2.1's timezone_listitem_layout is only the zone rows' (i from TZ_ROW).
    'select_timezone': (0x4d6b2c, 'ringnav_timezone', 'timezone'),
    'timezone_listitem_layout': (0x4a21c8, 'ringnav_timezone_row', 'timezone_row'),
    # Scan Folders (1.7.6, 1.8.8; scan_folders.c): a tap on a folder with no folders inside ticks it, and the ticks last
    # from folder to folder until a scan. V2.1's page is V1.36's: specfolder_enter and specfolder_back start the batch
    # record again (select_recordinit), its Scan button (on_startscan_onclick) scans the listed folder's ticks, and
    # set_allchoice_btn reads all_selectflag (g_allselect_flag) once the enter or back returns.
    'specfolder_click': (0x4ac3c8, 'ringnav_specfolder_click', 'specfolder_click'),
    'specfolder_enter': (0x4dc384, 'ringnav_specfolder_enter', 'specfolder_enter'),
    'specfolder_back': (0x4dc6ec, 'ringnav_specfolder_back', 'specfolder_back'),
    'on_startscan_onclick': (0x4ac9f8, 'ringnav_specfolder_scan', 'specfolder_scan'),
    # Every scrolling label's start (1.7.0): its hold and pace (m1plus_nav_marquee.inc ringnav_hscroll_start)
    'hscroll_label_start': (0x609648, 'ringnav_hscroll_start', 'hscroll_start'),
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
        check(name not in M1PLUS_GLOBALS or size(alias) is not None, f'{name}: no {alias} in V2.1')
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
        check(size(name) == want, f'{name}: no {want}-byte {name} in V2.1')
    return syms, stubs

def m1plus_names(sq, out):
    """Every stock widget, image and style the M1 Plus payload names (patch/offsets.inc VIEW_, ICON_,
    STYLE_, ROW_ and ABOUT_, as it compiles them) is in V2.1's rootfs: a V1.32 name there finds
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
        check(value in kind[1], f'{key}: no {kind[0]} named {value!r} in V2.1')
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

# hciplayer: the PEQ, ReplayGain and MP3 seek patch (tools/peq.py) at V2.1's addresses, each found in V2.1's
# binary; peq.py's constants are V1.32's.
M1PLUS_PLAYER_SHA = 'a64503746862af3e69b57f2e06167351b30cda28479348a845be5172e083a8c6'
PLAYER_PROFILE: dict[str, Any] = {  # heterogeneous audited words, word groups and identity bytes
    'desc': 0x893808,
    'desc_bytes': 'bc3789002c5e88004c358900b8c388000100000014fd4400',
    'open_slot': 0x89381c,
    'vbr_scan': 0x48f5fc,
    # mpctx's three loads fed only the gate and fault with no sh_audio (Q2 0x42cec0, docs/internals.md#music-info-between-songs)
    'eq_rate_gates': ((0x42ce24, 0x8c429e30, 0), (0x42ce28, 0x8c42002c, 0), (0x42ce2c, 0x8c42003c, 0),
                      (0x42ce34, 0x10400098, 0),
                      (0x42fa78, 0x14400052, 0x10000052)),  # bnez $v0 to the insert -> b
    # peq.py's MEDIA_INFO_NULL: get-music-info's NULL sh_audio branch answers as with no stream (the block is V1.32's
    # 0x42c030 less 0x9c; the reply at 0x42c3c0 sends "{media-info\no-playing-status}", 0x8864e0)
    'media_info_null': ((0x42bfcc, 0x10600008, 0x106000fc),   # beqz $v1, 0x42bff0 -> 0x42c3c0 (Q2 0x42c068)
                        (0x42c4ec, 0x8fa21b20, 0x1060ffb4)),  # lw $v0 (dead) -> beqz $v1, 0x42c3c0 (Q2 0x42c588)
    # peq.py's FLAC_META_EOF: demux_audio_open's FLAC metadata walk ends on a length read past the file's end (V1.32's
    # walk less 0x540; 0x490704 follows the last block's branch, as V1.32's 0x490c44)
    'flac_meta_eof': ((0x490660, 0x06000163, 0x06000028),   # bltz $s0, 0x490bf0 -> 0x490704 (Q2 0x490ba0)
                      (0x492464, 0x1000f9e2, 0x1000f8a7)),  # b 0x490bf0 -> b 0x490704 (Q2 0x4929a4)
    'seek_slot': 0x89f76c,
    'stock_seek': 0x48cc6c,
    'id3_calls': (0x48ee74, 0x492028, 0x492ab4),
    'stock_id3': 0x48b760,
    'written_audio_pts': 0x44600c,
    # the length in whole seconds, Q2 0xb10e84: get-music-info's third field (0x42bfbc), stored at 0x421d74; 0xb10e5c
    # next to it is the bitrate, its first field
    'length_addr': 0xb10e68,
    # the skip and stop flags, Q2 0xb10e6c and 0xb10e70: the idle loop clears both at 0x42d864 (Q2 0x42da10),
    # set-nexturl sets the first at 0x42d304 (Q2 0x42d3a0)
    'next_flag': 0xb10e50,
    'stop_flag': 0xb10e54,
    'av_dict_set': 0x6ea1a4,
    'av_dict_free': 0x6ea65c,
    'rg_export': 0x5381c4,
    'hr_mp3_seek': 0xb15298,
    # peq.py's PROBE_STOP: the DSF, DFF and ISO checks' failure stores of the stop code (V2.1's 0xb10e58). DFF's no
    # longer has its epilogue inline (a b to the shared one at 0x479e64, the flag store in its delay slot): an M1 hook
    'probe_stop': ((0x47b4cc, 0xac640e58, 'probe_stop_dsf'), (0x47a4d8, 0xac640e58, 'probe_stop_dff'),
                   (0x478800, 0xac640e58, 'probe_stop_iso')),  # sw $a0, 0xe58($v1)
    # peq.py's STOP_SITES, STOP_NOPS and STOP_FILL: the ISO TOC's, the AAC scan's and the ASF open's stores (lui $v0, 0xb1)
    'stop_sites': ((0x478730, 0x3c0200b1, 'stop_iso'), (0x47fc44, 0x3c0200b1, 'stop_aac'), (0x482164, 0x3c0200b1, 'stop_asf')),
    'stop_nops': ((0x478740, 0x3c0200b1, 0), (0x47fc50, 0x3c0200b1, 0), (0x482170, 0x3c0200b1, 0)),
    'stop_fill': (0x46bd74, 0xac430e58, 'stop_fill'),  # sw $v1, 0xe58($v0)
    # peq.py's FORCED_EOF: mpctx in $v1 and 1 in $a0, and the jal's delay slot (lw $v1, 0x1058($sp)) overwrites mpctx: an M1 hook
    'forced_eof': (0x423310, 0xac640014, 'forced_eof'),  # sw $a0, 0x14($v1)
    # peq.py's EXIT_HOLD: {player-status\exit}'s lui is $a1's here, and $a0 is kept: an M1 hook
    'exit_hold': (0x4226fc, 0x3c050089, 'exit_hold'),  # lui $a1, 0x89
    # peq.py's PRELOAD_*: the preload thread (V1.32's less 0x9c) and the cold path's clear (base $s6: an M1 hook)
    'preload_publish': (0x42ba7c, 0xac440dd0, 'preload_publish'),  # sw $a0, 0xdd0($v0)
    'preload_failed': (0x42bb08, 0x00001025, 'preload_failed'),    # move $v0, $zero
    'preload_fail_stores': ((0x42bae4, 0xac430dd0, 0), (0x42bb50, 0xac430dd0, 0), (0x42bb78, 0xac430dd0, 0)),  # sw $v1, 0xdd0($v0)
    'cold_clear': (0x421a20, 0xaec00dd0, 'cold_clear'),            # sw $zero, 0xdd0($s6)
    'preload_close': ((0x42c1c8, 0x24030002, 'preload_close'), (0x42c8f8, 0x24030002, 'preload_stop')),  # li $v1, 2
    # peq.py's FLAC_GATE (the decoder less 0x5a0), SEEK_NOSYNC and SEEK_WORDS (demux_audio_seek less 0x540); the
    # branches' sites and targets move together, so their words are V1.32's
    'flac_gate': (0x5b7824, 0x1000fd74, 'flac_gate'),     # b 0x5b6df8
    'seek_nosync': (0x48d0ac, 0x8fa20030, 'seek_nosync'), # lw $v0, 0x30($sp)
    'seek_words': ((0x48d0b0, 0x00822023, 0), (0x48ced8, 0x03c0a825, 0), (0x48cedc, 0x02e08825, 0),
                   (0x48d7a0, 0x1440fdcd, 0x14400003), (0x48d2cc, 0x188002d5, 0)),
    # The addresses those hooks read, as peq_player.c's macros (PLAYER_MACROS); pinned by player_words
    'mpctx': 0xaf9e30,
    'player_globals': 0xb10000,
    'stop_code': 0xb10e58,
    'dsd_file': 0xb10e44,
    'audio_demuxer': 0x89f740,  # demux_audio's desc: its seek slot is seek_slot
    'probe_loop_ra': 0x485464,
    'probe_open_ra': 0x4854b0,
    'preload_state': 0xb10dd0,
    'preload_free': 0x42a9cc,
    'preload_publish_ret': 0x42ba80,
    'preload_close_ret': 0x42c1d0,
    'preload_stop_ret': 0x42c900,
    'flac_target': 0xb15290,
    'flac_pass_ret': 0x5b6518,
    'flac_epilogue_ret': 0x5b6b88,
    'seek_nosync_ret': 0x48d0b4,
    # peq.py's MP3_* (patch/mp3_gapless.c): demux_audio_open's malloc(16) of its private state, filter_n_bytes' af_play
    # call, ad_libmad read_frame's demux_read_data call (V1.32's less 0x540, 0x540 and 0x580), and the audio
    # demuxer's fill and close slots (audio_demuxer + 0x20, + 0x28)
    'mp3_alloc': (0x48f650, 0x0c2b69e0, 'mp3_private_alloc'),  # jal 0xada780, malloc's PLT stub
    'mp3_filter': (0x47f3a0, 0x0c1133d0, 'mp3_filter_entry'),  # jal af_play
    'mp3_read': (0x4b1f0c, 0x0c1211b3, 'mp3_read'),            # jal demux_read_data
    'mp3_fill': (0x89f760, 0x48bc44, 'mp3_fill'),
    'mp3_close': (0x89f768, 0x48b2a4, 'mp3_close'),
    # peq.py's LAVF_PRIV and MOV_EDITS (patch/lavf_gapless.c): lavf_check_file's calloc of lavf_priv_t (V1.32's less
    # 0x540), and mov_read_trak's av_freep(&sc->elst_data) (FFmpeg's less 0x5a0)
    'lavf_priv': (0x4ae50c, 0x24040c38, 0x24040c58),  # addiu $a0, $zero, 0xc38 -> 0xc58
    'mov_edits': (0x516358, 0x0c1bcede, 0),           # jal 0x6f3b78, av_freep
    # The addresses those two read, as their macros (PLAYER_MACROS)
    'af_play': 0x44cf40,
    'demux_read_data': 0x4846cc,
    'stock_mp3_fill': 0x48bc44,
    'stock_mp3_close': 0x48b2a4,
    'mp3_seek_fill': 0xb15294,  # stock's fill-after-seek flag, V1.32's 0xb152b4
    'lavf_pref_desc': 0x8a431c,
    'lavf_desc': 0x8a4350,
    'mov_format': 0xafc030,
    'ogg_format': 0xafc250,
    'av_dict_get': 0x6ea068,
    'ds_get_next_pts': 0x485968,
    # peq.py's PAUSE_WAIT, CMD_DONE and IDLE_WAIT (patch/peq_player.c's hci_*): the paused loop's usec_sleep(20000), the
    # command thread's handler call (its $a0 set in the blez's slot before it, its own slot a nop) and the stopped
    # loop's usleep(10000), V1.32's less 0x308, 0xcc and 0x190. V2.1's command thread has no heartbeat to keep
    'pause_wait': (0x42ff28, 0x0c1291cc, 'hci_pause_wait'),  # jal 0x4a4730, usec_sleep
    'cmd_done': (0x42d6f8, 0x0c10af61, 'hci_command'),       # jal cmd_handler
    'idle_wait': (0x42d838, 0x0c2b6a14, 'hci_idle_wait'),    # jal 0xada850, usleep's PLT stub
    'play_flag': 0xb10e1c,    # V1.32's 0xb10e34: the idle loop waits on it, the handler sets it
    'cmd_handler': 0x42bd84,  # V1.32's 0x42be20
    # peq.py's DAC_RELEASE (the wired outputs' release wait): init's end jal ioctl (its DAC_MUTE 0 after the sw $zero to
    # the mute flag), seek's jal to the DAC helper, resume's jal snd_pcm_pause and play's jal snd_pcm_writei (V1.32's
    # 0x4391b0, 0x42b164, 0x43881c, 0x43afa4)
    'dac_release': ((0x438e64, 0x0c2b6d0c, 'dac_ioctl'), (0x42b184, 0x0c10eb9d, 'dac_unmute'),
                    (0x4384dc, 0x0c2b695c, 'dac_resume'), (0x43ab98, 0x0c2b6aa8, 'ao_write')),
    # peq.py's AO_INIT_SLOT and AO_UNINIT_SLOT: ao_alsa's descriptor (0x88f168, V1.32's 0x88f758), init and uninit
    'ao_init_slot': (0x88f170, 0x438648, 'ao_init'),
    'ao_uninit_slot': (0x88f174, 0x43834c, 'ao_uninit'),
    # peq.py's USB_BUFFER: one site on V2.1, hw:2,0's and hw:1,0's blocks merged; the bne's delay slot after
    # lui/ori 100000 (V1.32's 0x43977c and 0x439a60)
    'usb_buffer': ((0x439580, 0xafc4017c, 0),),  # sw $a0, 0x17c($fp) -> nop
    # peq.py's RS_OPEN_SLOT: lavcresample's af_info (0x8a3ef0, V1.32's 0x8a4540), its open at + 0x14; rs_open sets the
    # instance's play and uninit to rs_play and rs_uninit, which call stock's (the addresses open stores) and swr_free
    'rs_open_slot': (0x8a3f04, 0x4abd80, 'rs_open'),
    'stock_rs_open': 0x4abd80, 'stock_rs_play': 0x4abe1c, 'stock_rs_uninit': 0x4abff4, 'swr_free': 0x41e2d0,
    # The addresses the output hooks read, as their macros (PLAYER_MACROS). ao_data and the MQA words are V1.32's
    'output_way': 0xb10e3c,   # V1.32's 0xb10e54 (V2.1's stop flag there)
    'alsa_pcm': 0xb11588,     # V1.32's 0xb115a8
    'ao_bytes': 0xb11578,     # V1.32's 0xb11598
    'dac_fd': 0xb1156c,       # V1.32's 0xb1158c
    'dac_muted': 0xb11564,    # V1.32's 0xb11584
    'keep_gapless': 0xb10e40, # V1.32's 0xb10e58 (V2.1's stop code there)
    'dac_helper': 0x43ae74,   # V1.32's 0x43b280
    'stock_ao_init': 0x438648, 'stock_ao_uninit': 0x43834c, 'ao_get_space': 0x437e1c,
    'ao_rate': 0xafa1a0, 'ao_channels': 0xafa1a4, 'ao_format': 0xafa1a8, 'ao_outburst': 0xafa1b0, 'ao_buffersize': 0xafa1b4,
    'prev_format': 0xafa164, 'prev_rate': 0xafa168, 'prev_channels': 0xafa16c,
    'mqa_mode': 0xb10c54, 'mqa_width': 0xb10b6c, 'seek_pending': 0xb10c38,
    # the PLT stubs, checked by their JUMP_SLOT symbols
    'plt': {'snd_pcm_state': 0xadaf00, 'snd_pcm_status': 0xada450, 'snd_pcm_status_get_avail': 0xadb030,
            'snd_pcm_drain': 0xadaf20, 'snd_pcm_drop': 0xada7e0, 'snd_pcm_writei': 0xadaaa0, 'snd_pcm_pause': 0xada570,
            'snd_pcm_prepare': 0xadab30, 'ioctl': 0xadb430},
    # Stock words that pin them (address, word): patch_player checks each
    'player_words': ((0x423308, 0x8ea39e30),  # forced EOF's lw $v1, -0x61d0($s5): mpctx, 0xb00000 - 0x61d0
                     (0x409144, 0xaca40e44),  # sw $a0, 0xe44($a1): the DSD flag, V1.32's 0xe5c at the same address
                     (0x4853f4, 0x8e420e54),  # the probe loop's lw $v0, 0xe54($s2): the stop flag, through $18
                     (0x48545c, 0x0320f809), (0x485464, 0x1440ffcd),  # jalr $t9; the unsafe pass's return: bnez $v0
                     (0x4854a8, 0x0320f809), (0x4854b0, 0x1040ffa3),  # jalr $t9; the open's return: beqz $v0
                     (0x42a9cc, 0x27bdffd8),  # the context free's addiu $sp, -0x28
                     (0x42ba80, 0x3c0200b1),  # after the publish: lui $v0, 0xb1
                     (0x42c1cc, 0x8c440dd0), (0x42c1d0, 0x1483ff4f),  # mcl-closegapless: lw $a0, 0xdd0($v0); bne $a0, $v1
                     (0x42c8fc, 0x8c440dd0), (0x42c900, 0x14830002),  # the direct stop's: the same
                     (0x5b6508, 0xc4415290),  # the gate's lwc1 $f1, 0x5290($v0): the seek's target
                     (0x5b6510, 0x450104c4), (0x5b6518, 0x8e02000c),  # bc1t to the gate's failure; the pass: lw $v0, 0xc($s0)
                     (0x5b6b88, 0x02801025),  # the decoder's epilogue: move $v0, $s4
                     (0x48d0b4, 0x000417c3),  # after the scan's subtraction: sra $v0, $a0, 31
                     (0xada784, 0x8df99744),  # malloc's PLT stub: lw $t9, -0x68bc($t7), GOT 0xaf9744 as V1.32's
                     (0x48be78, 0x8c425294), (0x48be90, 0xac405294),  # the fill reads and clears the seek flag
                     (0x48d2b4, 0xac445294),  # the seek sets it
                     (0x4ae5cc, 0x0c1ba81a),  # lavf_check_file's jal av_dict_get (V1.32's 0x4aeb0c)
                     (0x492e54, 0x0c12165a),  # jal ds_get_next_pts (V1.32's 0x493394)
                     (0x42d82c, 0x8e020e1c), (0x42d840, 0x8e020e1c),  # the idle loop's lw $v0, 0xe1c($s0): the play flag
                     (0x42d2e0, 0xaca60e1c), (0x42d51c, 0xaca60e1c),  # the handler's two sw $a2, 0xe1c($a1) (V1.32's less 0x9c)
                     (0x42fd80, 0x8e029e30), (0x42fd88, 0x8c450004),  # the pause loop's mpctx, then its state (MPCTX_STATE)
                     (0x42ff2c, 0x24044e20),  # the pause wait's slot: a0 = 20000, which hci_pause_wait ignores
                     (0x42d6f4, 0x27a40020), (0x42d6fc, 0x00000000),  # the handler's buffer in the slot before; its own slot
                     (0x438928, 0x8e820e3c), (0x438964, 0x8e820e3c),  # init's lw $v0, 0xe3c($s4): the output way
                     (0x4389a0, 0x8ea41588), (0x437e68, 0x8c441588),  # init's and get_space's lw $a0, 0x1588: the PCM
                     (0x439094, 0xae021578), (0x437ea8, 0x8c631578),  # init's sw $v0, 0x1578($s0): bytes a frame; get_space's lw
                     (0x438950, 0x8c420e40), (0x43920c, 0x8c420e40),  # init's lw $v0, 0xe40($v0): Gapless kept
                     (0x438988, 0x8c64156c), (0x43ae7c, 0x8c64156c),  # init's and the DAC helper's lw $a0, 0x156c($v1): the fd
                     (0x438e58, 0xae001564), (0x438a30, 0x8e121564),  # sw $zero, 0x1564($s0) before init's unmute; the mute flag
                     (0x439614, 0xaee2a1a0), (0x4393a4, 0x8c63a164),  # ao_data's rate store; the triple's lw -0x5e9c: PREV_FORMAT
                     (0x43ab24, 0x8c42a1b0),  # play's lw -0x5e50: ao_data's outburst
                     (0x439574, 0x3c040001), (0x439578, 0x348486a0),  # USB's 100000 us, stored in usb_buffer's slot
                     (0x43908c, 0x27c6017c), (0x439098, 0x0c2b6c8c),  # &0x17c($fp) to set_buffer_time_near (0xadb230)
                     (0x88f17c, 0x437e1c),  # the descriptor's get_space
                     (0x4abd84, 0x24050048),  # lavcresample's open: calloc(1, 0x48), the lavc_resample peq_player.c asserts
                     (0x4abdc0, 0x2463bff4), (0x4abdc8, 0xae030008),  # addiu $v1, -0x400c: uninit, stored at af + 8
                     (0x4abdd0, 0x2463be1c), (0x4abddc, 0xae03000c),  # addiu $v1, -0x41e4: play, stored at af + 0xc
                     (0x4ac030, 0x0c1078b4))  # uninit's jal swr_free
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
    ('PRELOAD_PUBLISH_RET', 'preload_publish_ret'), ('PRELOAD_CLOSE_RET', 'preload_close_ret'),
    ('PRELOAD_STOP_RET', 'preload_stop_ret'), ('FLAC_TARGET_ADDR', 'flac_target'), ('FLAC_PASS_RET', 'flac_pass_ret'),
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
    ('STOCK_RS_UNINIT_ADDR', 'stock_rs_uninit'), ('SWR_FREE_ADDR', 'swr_free'))
# peq_player.c's PLT stub macros and the symbols PLAYER_PROFILE['plt'] holds them by
PLAYER_PLT_MACROS = (('PCM_STATE_ADDR', 'snd_pcm_state'), ('PCM_STATUS_ADDR', 'snd_pcm_status'),
                     ('PCM_STATUS_AVAIL_ADDR', 'snd_pcm_status_get_avail'), ('PCM_DRAIN_ADDR', 'snd_pcm_drain'),
                     ('PCM_DROP_ADDR', 'snd_pcm_drop'), ('PCM_WRITEI_ADDR', 'snd_pcm_writei'), ('PCM_PAUSE_ADDR', 'snd_pcm_pause'),
                     ('PCM_PREPARE_ADDR', 'snd_pcm_prepare'))
# libc/libcstl imports only the M1 payload uses, placed after peq.py's deque_pop_back.
M1PLUS_LIBC = {
    # V2.1 imports no deque_pop_back; navigation.c erases the last element through these
    'deque_begin': ('cstl_iter', 'const void *'), 'deque_end': ('cstl_iter', 'const void *'),
    'deque_erase': ('cstl_iter', 'void *, cstl_iter'), 'iterator_next': ('cstl_iter', 'cstl_iter'),
    'iterator_equal': ('int', 'cstl_iter, cstl_iter'),
    # mqa_accept's (m1plus_mqa.c): peq.py's LIBC dropped it with V1.36's MQA at 1.8.1; V2.1 keeps MQA
    'accept': ('int', 'int, void *, unsigned *'),
}

def m1plus_libc(libc):
    """peq.py's LIBC with M1PLUS_LIBC after deque_pop_back: the import stubs' order is the payload's layout."""
    out = {}
    for name, value in libc.items():
        if name not in M1PLUS_LIBC:
            out[name] = value
        if name == 'deque_pop_back': out.update(M1PLUS_LIBC)
    return out

def compile_common(out, binary, player=False, defines=()):  # pragma: no mutate block
    """peq.compile_common for V2.1: its imports, V2.1's symbols, and the player's addresses. defines: more -D flags."""
    from peq import LIBC
    got = {}
    for line in run('readelf', '-AW', binary).splitlines():
        words = line.split()
        if len(words) >= 6 and 'UND' in words and re.fullmatch('[0-9a-f]{8}', words[0]):
            got[words[-1].split('@')[0]] = int(words[0], 16)
    gp = 0xb16750 if player else M1PLUS_GP
    header = ['struct dirent { unsigned ino, off; unsigned short reclen; unsigned char d_type; char d_name[256]; };',
              'typedef struct { void *w[7]; } cstl_iter; /* libcstl 2.2 iterator_t, passed by value */']
    asm = ['.set noreorder', '.text']
    for name, (ret, args) in m1plus_libc(LIBC).items():
        # Unused I/O is removed by --gc-sections in the player payload.
        alias = {'fopen': 'fopen64', 'readdir': 'readdir64', 'pow': '__pow_finite'}.get(name, name) if player else name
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
        # V1.32's private routines are V1.32 code: never merged into V2.1's table
        syms, stubs = m1plus_symbols(symbols(binary), run('readelf', '-Ws', binary))
        # A routine V2.1 hooks where V1.32 does not (on_wm_keyup_fun, ringnav's): the payload's own
        # replays reach stock through its trampoline, not back into the hook.
        from build import HOOKS
        # batch_add_file's hook only adds the watchdog's long count: the payload's own adds go through it too.
        resumed = {n: x for n, (_, _, x) in M1PLUS_HOOKS.items() if x and n not in HOOKS and n != 'batch_add_file'}
        for name, (ret, args) in (FUNCTIONS | M1PLUS_FUNCTIONS).items():
            if name in resumed:
                header += [f'extern {ret} stock_{resumed[name]}_trampoline({args});',
                           f'#define {name} stock_{resumed[name]}_trampoline']
            elif name in syms and syms[name]:
                header.append(f'#define {name} (({ret} (*)({args}))0x{syms[name]:x}u)')
            elif name in M1PLUS_UNRESOLVED or name in M1PLUS_SHIMS:
                header.append(f'extern {ret} {name}({args});')
        # build.py has already checked each is a one-byte global (or, on V2.1, a byte or word).
        stubbed = dict(stubs)
        for name in GLOBALS + M1PLUS_GLOBALS:
            if name in stubbed:
                header += [f'extern volatile unsigned char {M1PLUS_STUB}{name};', f'#define {name} {M1PLUS_STUB}{name}']
            else:
                header.append(f'#define {name} (*(volatile unsigned char *)0x{syms[name]:x}u)')
    (out/'peq_platform.h').write_text('\n'.join(header)+'\n')
    (out/'peq_imports.S').write_text('\n'.join(asm)+'\n')
    flags = [*FLAGS, '-fno-math-errno', '-ffunction-sections', '-fdata-sections', '-DM1PLUS=1', *defines]
    if player: flags += ['-mnan=2008', '-DPEQ_PLAYER=1']
    objects = []
    for name in ['peq.c', 'peq_player.c', 'mp3_gapless.c', 'lavf_gapless.c'] if player else ['peq.c', 'peq_ui.c', 'coverflow.c', 'coverflow_home.c', 'coverflow_art.c', 'coverflow_albums.c', 'coverflow_render.c', 'coverflow_thumb.c', 'coverflow_letters.c', 'coverflow_loader.c', 'coverflow_land.c', 'playlist_art.c', 'library_scope.c', 'm1plus_batch_add.c', 'scrobble.c', 'secrets.c', 'games.c', 'visualizer.c', 'playback.c', 'upnext.c', 'spotify.c', 'addon.c', 'addon_library.c', 'addon_eq.c', 'addon_wifi.c', 'addon_playing.c', 'addon_player.c', 'app_user.c', 'tidal.c', 'netupdate.c', 'app_store.c', 'onlinematch.c', 'crossfade.c', 'nightshift.c', 'headset.c', 'lockscreen.c', 'lock_glance.c', 'chapters.c', 'lyrics.c', 'xiph.c', 'airplay.c', 'm1plus_mqa.c', 'm1plus_scan_room.c']:
        obj = out/(name+'.o')
        run('clang', *flags, '-I', out, '-c', ROOT/'patch'/name, '-o', obj)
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
        if path.name in ('peq.c', 'peq_player.c', 'mp3_gapless.c', 'lavf_gapless.c') or path.name.startswith('m1plus_peq_player_'):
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
# The player payload's base: V2.1's hciplayer's last LOAD ends at 0xe03b38. peq.py's is V1.36's (0xe20000, since 1.8.1).
PLAYER_BASE = 0xe10000

def patch_player(raw, out):  # pragma: no mutate block
    """peq.patch_player for V2.1's hciplayer, at PLAYER_PROFILE's addresses."""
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
    for address, word in prof['player_words']:
        check(struct.unpack_from('<I', raw, fileoff(raw, address))[0] == word, f'hciplayer 0x{address:x}: not 0x{word:08x}')
    # the globals and targets the hooks take, against the stock words they replace
    check(prof['seek_slot'] - prof['audio_demuxer'] == 0x2c, 'Audio demuxer desc')
    check(all(w & 0xffff == prof['stop_code'] - prof['player_globals'] for _, w, _ in prof['probe_stop']), 'Stop code')
    check(prof['stop_fill'][1] & 0xffff == prof['stop_code'] - prof['player_globals'], 'Stop code')
    check({w for _, w, _ in prof['stop_sites']} == {0x3c020000 | prof['player_globals'] >> 16}, 'Player globals')
    check(prof['stop_flag'] - prof['player_globals'] == 0xe54 and prof['mpctx'] == 0xb00000 - 0x61d0, 'Stop flag, mpctx')
    check(all(w & 0xffff == prof['preload_state'] - prof['player_globals'] for _, w, _ in
              (prof['preload_publish'], prof['cold_clear'], *prof['preload_fail_stores'])), 'Preload state')
    check(prof['flac_target'] - prof['player_globals'] == 0x5290 and prof['dsd_file'] & 0xffff == 0xe44, 'FLAC target, DSD flag')
    check(prof['preload_publish_ret'] == prof['preload_publish'][0] + 4 and prof['seek_nosync_ret'] == prof['seek_nosync'][0] + 8 and
          [r - 8 for r in (prof['preload_close_ret'], prof['preload_stop_ret'])] == [a for a, _, _ in prof['preload_close']], 'Return targets')
    check(prof['mp3_alloc'][1] == jal(0xada780) and prof['mp3_filter'][1] == jal(prof['af_play']) and
          prof['mp3_read'][1] == jal(prof['demux_read_data']), 'MP3 gapless calls')
    check([prof[k][0] - prof['audio_demuxer'] for k in ('mp3_fill', 'mp3_close')] == [0x20, 0x28] and
          (prof['mp3_fill'][1], prof['mp3_close'][1]) == (prof['stock_mp3_fill'], prof['stock_mp3_close']), 'MP3 gapless slots')
    check(prof['mp3_seek_fill'] - prof['player_globals'] == 0x5294, 'MP3 seek fill flag')
    check(prof['pause_wait'][1] == jal(0x4a4730) and prof['cmd_done'][1] == jal(prof['cmd_handler']) and
          prof['idle_wait'][1] == jal(0xada850) and prof['play_flag'] - prof['player_globals'] == 0xe1c, 'Player waits')
    # each PLT stub the output hooks call, by the JUMP_SLOT symbol its .got.plt slot (lui $t7; lw $t9) holds
    slots = dict((int(m[1], 16), m[2].split('@')[0]) for m in
                 re.finditer(r'^([0-9a-f]{8})\s+\S+\s+R_MIPS_JUMP_SLOT\s+\S+\s+(\S+)', run('readelf', '-rW', binary), re.M))
    for name, stub in prof['plt'].items():
        hi, lo = struct.unpack_from('<II', raw, fileoff(raw, stub))
        check(hi >> 16 == 0x3c0f and lo >> 16 == 0x8df9 and slots.get(((hi & 0xffff) << 16) + ((lo & 0xffff) ^ 0x8000) - 0x8000) == name,
              f'hciplayer 0x{stub:x}: not the {name} PLT stub')
    ao_slot, ao_init_stock, _ = prof['ao_init_slot']
    check(prof['ao_uninit_slot'][0] == ao_slot + 4 and (ao_init_stock, prof['ao_uninit_slot'][1]) == (prof['stock_ao_init'], prof['stock_ao_uninit']),
          'ao_alsa descriptor')
    check([w for _, w, _ in prof['dac_release']] == [jal(prof['plt']['ioctl']), jal(prof['dac_helper']), jal(prof['plt']['snd_pcm_pause']),
                                                    jal(prof['plt']['snd_pcm_writei'])], 'DAC release calls')
    check([prof[k] - prof['player_globals'] for k in ('output_way', 'keep_gapless', 'dac_muted', 'dac_fd', 'ao_bytes', 'alsa_pcm')] ==
          [0xe3c, 0xe40, 0x1564, 0x156c, 0x1578, 0x1588] and prof['usb_buffer'][0][1] == 0xafc4017c, 'Output globals')
    def text(address):
        at = fileoff(raw, address)
        return raw[at:raw.index(0, at)].decode()
    word = lambda address: struct.unpack_from('<I', raw, fileoff(raw, address))[0]
    check([text(word(prof[k] + 4)) for k in ('lavf_pref_desc', 'lavf_desc')] == ['lavfpref', 'lavf'] and
          [text(word(prof[k])) for k in ('mov_format', 'ogg_format')] == ['mov,mp4,m4a,3gp,3g2,mj2', 'ogg'], 'lavf demuxers')
    # lavcresample: the slot's af_info names it, and its open stores the play and uninit the profile names (lui $v1, 0x4b)
    rs_slot, rs_stock, _ = prof['rs_open_slot']
    low = lambda address: ((word(address) & 0xffff) ^ 0x8000) - 0x8000
    check(text(word(rs_slot - 0x10)) == 'lavcresample' and rs_stock == prof['stock_rs_open'] and
          [0x4b0000 + low(rs_stock + d) for d in (0x40, 0x50)] == [prof['stock_rs_uninit'], prof['stock_rs_play']] and
          word(prof['stock_rs_uninit'] + 0x3c) == jal(prof['swr_free']), 'lavcresample')
    script = out/'link.ld'
    script.write_text(f'SECTIONS {{ . = {PLAYER_BASE:#x}; .text : {{ *(.text*) }} .rodata : {{ *(.rodata*) }} '
                      '.data : { *(.data*) *(.sdata*) } .bss : { *(.bss*) *(.sbss*) } '
                      '__end = .; /DISCARD/ : { *(.comment) *(.note*) *(.pdr) *(.mdebug*) '
                      '*(.MIPS.abiflags) *(.reginfo) } }')
    # peq.py's bad-next, exit and preload hooks, its FLAC seek's, its MP3 trim's and its player waits (each (address,
    # stock word, symbol))
    hooks = (*prof['probe_stop'], *prof['stop_sites'], prof['stop_fill'], *prof['preload_close'], prof['forced_eof'],
             prof['exit_hold'], prof['preload_publish'], prof['preload_failed'], prof['cold_clear'], prof['flac_gate'],
             prof['seek_nosync'], *(prof[k] for k in ('mp3_alloc', 'mp3_filter', 'mp3_read', 'mp3_fill', 'mp3_close')),
             prof['pause_wait'], prof['cmd_done'], prof['idle_wait'], *prof['dac_release'], prof['ao_init_slot'],
             prof['ao_uninit_slot'], prof['rs_open_slot'])
    def link(where, defines=()):
        """Compile and link the payload in where; its bytes."""
        where.mkdir(exist_ok=True)
        objects = compile_common(where, binary, True, defines)
        run('ld.lld', '-m', 'elf32ltsmip', '--gc-sections', '-T', script, '-e', 'peq_open', '--undefined=mp3_seek', '--undefined=id3_gain',
            *(f'--undefined={name}' for _, _, name in hooks), *objects, '-o', where/'peq.elf')
        run('llvm-objcopy', '-O', 'binary', where/'peq.elf', where/'peq.bin')
        return (where/'peq.bin').read_bytes()
    payload = link(out)
    player_coverage(out/'coverage', payload, link)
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
    for address, stock, patched in prof['stop_nops']:
        patch_word(data, address, stock, patched, 'Stop base')
    patch_site('stop_fill', j(ps['stop_fill']), 'Stop in a fill')
    for address, stock, name in prof['preload_close']:
        patch_word(data, address, stock, j(ps[name]), 'Preload close')
    patch_site('cold_clear', jal(ps['cold_clear']), 'Cold clear')
    patch_site('flac_gate', j(ps['flac_gate']), 'FLAC gate')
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
    append_payload(data, payload, PLAYER_BASE, max(len(payload), ps['__end']-PLAYER_BASE), 'player')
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
    # navigation.c and the files 1.7.3 split from it; Smart Wi-Fi is unported, its stand-ins in smart_wifi.c's place
    sources = [M1PLUS_NAV_STANDINS.get(name, name) for name in NAVIGATION if name not in M1PLUS_UNPORTED_SOURCES]
    nav = [out/f'{name[:-2]}.o' for name in sources]
    for name, o in zip(sources, nav):
        run('clang',*flags,'-I',out,'-c',ROOT/'patch'/name,'-o',o)
    asm = ['.set noreorder', '.text']
    active_hooks = M1PLUS_HOOKS
    gp = M1PLUS_GP
    resume = {x: address for address, _, x in M1PLUS_HOOKS.values() if x}
    for x, address in resume.items():
        asm += [f'.globl stock_{x}_trampoline', f'stock_{x}_trampoline:', f'lui $gp, {gp >> 16}',
                f'ori $gp, $gp, {gp & 65535}', f'j 0x{address + 12:x}', 'nop']
    # A Q2 hook the M1 doesn't take: V2.1's routine unpatched, so its trampoline calls the whole routine (its PIC
    # prologue takes $gp from $t9), as payload code that goes past the hook expects (1.6.7's Resume seeks through
    # stock_seek_time_trampoline). With no V2.1 routine of the name (peq_platform.h), it returns 0. Every Q2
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
    undefined += [f'--undefined={leaf_paint[2]}', f'--undefined={GRADIENT_LEAF_M1PLUS[2]}', '--undefined=ringnav_audio_extension', '--undefined=ringnav_bootmode', '--undefined=playback_set',
                  '--undefined=ringnav_boot']
    # every call site's payload routine: a jal from stock code is no reference the linker sees
    undefined += [f'--undefined={new}' for words in CALL_SITES['m1plus'].values() for _, _, new in words if isinstance(new, str)]
    # and each pinned site's, which nothing reaches until its word is switched on: test/m1plus/playback.py runs it in V2.1's code
    run('ld.lld','-m','elf32ltsmip','--gc-sections','-O2','--icf=safe','-T',ROOT/'patch/link.ld','-e','ringnav',
        *undefined, *nav,out/'trampoline.o',*extra,'-o',out/'patch.elf')
    run('llvm-objcopy','-O','binary',out/'patch.elf',out/'patch.bin')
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

TAG_C_SHA = '2541a577c124d62221c15d68a92ca72d7395b43ead3ed9968aa78c0f28e21dce'

def patch_m4b_cover(raw):
    """Extend the pinned TagLib cover dispatcher with its existing MP4 extractor."""
    from ipod import branch
    check(sha(raw) == TAG_C_SHA, 'Unexpected TagLib cover library')
    image = bytearray(raw)
    base, site, mp4, next_format, gp = 0x30000, 0x1255c, 0x12688, 0x12564, 0x32770
    # Keep M4A's successful comparison, then compare M4B before the original MP4 check.
    # GP-relative data and PC-relative branches work at any shared-library load address.
    words = [branch(0x10400000, base, mp4), 0,
             0x8f998170, 0x02002025, 0x27850000 | ((base + 44 - gp) & 0xffff),
             0x0320f809, 0,
             branch(0x10400000, base + 28, mp4), 0x8fbc0010,
             branch(0x10000000, base + 36, next_format), 0]
    payload = struct.pack('<11I', *words) + b'm4b\0'
    append_payload(image, payload, base, len(payload), 'TagLib cover')
    struct.pack_into('<I', image, segments(image)[-1][0] + 24, 5)  # immutable code/data
    check(struct.unpack_from('<I', raw, fileoff(raw, site))[0] == 0x1040004a,
          'Unexpected TagLib M4A cover branch')
    struct.pack_into('<I', image, fileoff(raw, site), branch(0x10000000, site, base))
    return bytes(image)


# V2.1's UI pages in English as the Q2's are (build.py english_ui, with tr_text so a language pack reaches them): the
# texts build.py's tables lack, each in V2.1's own en_US.bin words for the row where it has them (upstream's LABELS
# rename where the key is the Q2's too), else plain English. V2.1's two T9 keyboards take the Q2's renames (M1_KEYS): 中
# is the case toggle, so the pinyin page is never reached, 英 reads abc, and the full-width punctuation keys type ASCII.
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
        'After a minute with no playback or input, it goes into standby: it wakes at once, no power-off needed.',
    '开始扫描': 'Scan', '自动更新曲库': 'Automatic Update', '指定文件夹更新': 'Scan specified folders',
    '请在浏览器中输入以下网址:': 'Open this address in a browser:',
    '请确定此设备与浏览器处于同一WiFi下，请保持在当前页面，关闭页面将中断传输':
        'Use the same Wi-Fi as your browser. Stay on this page: leaving it stops the transfer.',
    'USB已连接': 'USB Connected'}
M1_ENGLISH_IN = {**ENGLISH_IN, 'systemset/lighttime_page.bin': {'常亮': 'Off'},  # Screen Off: never (powerm_lighton)
                 'kb_default_t9.bin': {'中': 'abc', '《》': '«»', '英': 'abc', '，': ',', '。？！': '.?!'},
                 'kb_ascii_t9.bin': {'《》': '«»'}}
# V2.1's Wi-Fi File Transfer page: its title label shows the whole title (V2.1's length cuts it at 17 characters),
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
# V2.1's HiFi Music sign-in page: its fields' tips in English, each with tr_tips so a language pack reaches it.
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
M1_PAGES = {'systemset/wifitransport_page.bin': wifitransport_page,  # V2.1 page -> its edit, before english_ui
            'hifi/userlogin_page.bin': userlogin_page}
M1_KEYS = {'kb_default_t9.bin': {'opt:《》': 'opt:«»', '，': ',', 'opt:。？！': 'opt:.?!'},
           'kb_ascii_t9.bin': {'opt:《》': 'opt:«»'}}


def m1_english_ui(rel, data, english=M1_ENGLISH, english_in=M1_ENGLISH_IN, keys=M1_KEYS):
    """build.py english_ui as it was before 2.0.0's keyboard (unported on the M1): rel's widgets' Chinese text in
    English, and on a keyboard of keys its EN key a case key and its keys renamed with their text."""
    from ipod import decode, encode, walk
    root = decode(data)
    check(encode(root) == data, f'{rel}: UI round trip differs')
    upper = {id(n) for page in walk(root) if page[2].get('name') == 'upper' for n in walk(page)}
    for n in walk(root):
        props = n[2]
        if rel in keys and props.get('name') == 'page:chinese':  # EN: the case toggle
            props['name'], props['text'] = ('page:lower', 'abc') if id(n) in upper else ('page:upper', 'ABC')
        if rel in keys and props.get('name') in keys[rel]:
            props['name'] = keys[rel][props['name']]
        text = props.get('text', '')
        if not CJK.search(text):
            continue
        if rel == 'systemset/screensaver_about.bin':  # Polish, with a full-width comma
            props['text'] = text.replace('，', ', ')
        else:
            props['text'] = english_in.get(rel, {}).get(text) or english[text]
            if rel not in keys:  # a language pack's line for it (language.c); the keyboard's keys stay
                props['tr_text'] = props['text']
    check(not any(CJK.search(n[2].get('text', '')) for n in walk(root)), f'Chinese left in {rel}')
    return encode(root)
# V2.1's strings/en_US.bin relabelled as the Q2's is (build.py relabel): upstream's LABELS rows whose key and old value
# V2.1 shares, then V2.1's own keys: Idle is Power (as the Q2's system_powermanager), the System row sset_prove
# (Chinese in stock's English) Certification, and V2.1's other Chinese values and full-width commas in English. The
# language names (lan_*) stay in their own scripts.
M1_LABELS = tuple(label for label in LABELS if label[0].decode() in {
    'msg_playlistfull', 'powerm_deep_off', 'replaygain_track', 'system_time', 'netservice_wifitrans', 'system_keylock',
    'system_reset', 'reset_initset', 'reset_factory', 'screenlock_timeshow', 'screenlock_about', 'screenlock_info1',
    'screenlock_info3', 'about_sn', 'about_version', 'msg_poweroff', 'genre', 'player_era', 'batch_addplaylist',
    'msg_importplaylist', 'scan_startscan', 'msg_lowarn', 'msg_actionnotsupport'}) + tuple((k.encode(), o.encode(), n.encode()) for k, o, n in (
    ('sset_powermanager', 'Idle', 'Power'), ('sset_prove', '技术证明', 'Certification'),
    ('sset_carmode', 'In-Vehicle mode', 'In-Vehicle Mode'),  # Power's row (LABELS' system_carmode)
    # Controls' Double Tap row (m1plus_nav_display.c), either GPIO's name, short enough to read whole before its switch
    ('sset_doublewake', 'Double Tap to Turn Screen On', 'Double Tap Wake'),
    ('sset_tswake', 'Tap the Screen to Activate Screen', 'Tap to Wake'),
    # System's title and rows in upstream's words (LABELS' small_sysset, system_wifiset, system_netservice,
    # system_display and display_screenlock)
    ('sysset', 'System Setting', 'System'), ('sset_wifiset', 'Wireless Setting', 'Wireless'),
    ('sset_netservice', 'Network Service', 'Network'), ('sset_display', 'Display setting', 'Display'),
    ('sset_screenlock', 'Lock screen', 'Lock Screen'),
    # Playback's title and rows in upstream's words (LABELS' playset_ rows and small_playset)
    ('playset', 'Playback Setting', 'Playback'), ('pset_bootvol', 'Default Vol', 'Default Volume'),
    ('pset_covermode', 'Enlarged album art(10s wait)', 'Enlarged Album Art'),
    ('pset_filter', 'Digital filters', 'Digital Filters'), ('pset_memplay', 'Memory playback', 'Memory Playback'),
    ('screenlock_info2', '2.Supports PNG and JPG，resolution exactly 320 x 480，under 1MB;',
     '2. PNG or JPG, exactly 320 x 480 pixels, under 1 MB each.'),
    # Wi-Fi File Transfer's lines, which V2.1 sets at run time: upstream's instruction (build.py ENGLISH), and a note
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
    check(stock_version == 'V2.1', f'Unsupported M1 Plus version: {stock_version}')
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
    # peq.h tls_untimed writes OpenSSL 1.1.1f's SSL_CTX->param (0x100) and its ->flags (0xc) itself, as
    # build.py audits on the Q2: V2.1's rootfs has the same 1.1.1f, and these must still read those fields.
    for lib, fn, at, word in (('libssl.so.1.1', 'SSL_CTX_get0_param', 4, 0x8c820100),         # lw v0, 0x100(a0)
                              ('libcrypto.so.1.1', 'X509_VERIFY_PARAM_set_flags', 0, 0x8c86000c)):  # lw a2, 0xc(a0)
        data = cat('usr/lib/'+lib); (out/lib).write_bytes(data)
        address = symbols(out/lib)[fn+'@@OPENSSL_1_1_0']
        check(struct.unpack_from('<I', data, address + at)[0] == word, f'{lib}: {fn} layout changed')
    from ipod import imagemagick, patch_word, sized_art
    import m1plus_ipod
    m1plus_names(sq, out)  # every V2.1 name the payload uses is in V2.1's rootfs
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
    # iPod's image hook leaves the settings icons' category colours alone (navigation.c settings_icon): V2.1's own
    # (m1plus_ipod.json's settings_icons, ipod-ui 4.3), which its settings rows and the payload's draw.
    names = ''.join(n.removesuffix('.png') + '\\0' for n in m1plus_ipod.AUDIT['settings_icons'])
    header.append(f'#define SETTINGS_ICON_NAMES "{names}"')
    header.append(f'#define TAKEOVER_FLAG "{TAKEOVER_FLAG}"')  # a takeover app's id, for S90play
    header.append(f'#define APP_UID {APP_UID}')  # card apps' uid (app_user.c), the card's at each mount (CARD_MOUNT_M1PLUS)
    # script.c's fallback ranges: ringnav_font_glyph is unhooked on the M1 (Languages, FONT_GLYPH_LEAF unported)
    header.append(GLYPH_FALLBACK_MACRO)
    # script.c's CJK cut (2.0.0's build.py cjk_fonts): the M1 keeps V2.1's whole default.ttf, so no character is dropped
    header += ['#define CJK_DROPPED {{0}}', '#define CJK_PAGES {0}']
    # About: the stock firmware's version on its own row, and this build's on the CFW. Version row.
    release = m1_release[0] if m1_release else VERSION
    header += [f'#define STOCK_VERSION "{stock_version}"', f'#define Q2POD_VERSION "{release}{f" dev {dev_count}" if dev else ""}"',
               # netupdate.c (unported on M1): none, so 1.8.4's notice on Home (netupdate_poll, from power_poll) checks
               # nothing, as in a --dev build: it would point to Network update, which the M1's System Update lacks
               '#define Q2POD_TAG ""',
               f'#define Q2POD_DEV {1 if dev else 0}',  # navigation.c stale_note (Q2 only: the M1's stale_heal logs nothing)
               '#define Q2POD_REPO "jtliang24/q2-pod"',  # netupdate.c (unported on M1): the repo of its releases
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
    # --dev build 324 bytes past 1.8.1's 128 KB; 1.8.8's 64 card-app slots, upstream's 192 KB). V2.1's demo maps nothing
    # above its data's end (0xa10fc8), and the heap starts past the payload's segment (docs/m1plus-roadmap.md, the 1.3.8
    # step), so the bound is headroom, not a neighbour.
    check(ps['__scratch_end'] <= payload_end <= SCRATCH + M1PLUS_SCRATCH_MAX, f'Scratch state exceeds its {M1PLUS_SCRATCH_MAX >> 10} KB')
    patched = bytearray(raw_demo)
    def jump(off, name): patched[off:off+8] = struct.pack('<II', 0x08000000 | (ps[name] >> 2), 0)
    for name, (address, replacement, _) in M1PLUS_HOOKS.items():
        check(syms[name] == address, f'{name}: callback address mismatch')
        check(pic_gp(patched, address) == M1PLUS_GP, f'{name}: unexpected PIC prologue or GOT base')
        jump(fileoff(patched, address), replacement)
    for name, address, replacement, words in [WM_PAINT_LEAF_M1PLUS, GRADIENT_LEAF_M1PLUS]:
        off = fileoff(patched, address)
        check(syms[name] == address and struct.unpack_from('<III', patched, off) == words, f'{name}: unexpected code')
        jump(off, replacement)
    # style_get_color's own bal style_get_gradient, returning to STYLE_COLOR_GRADIENT_RET, stays unmapped.
    from ipod import branch
    ret = m1plus_inc('STYLE_COLOR_GRADIENT_RET')
    check(struct.unpack_from('<I', patched, fileoff(patched, ret - 8))[0] ==
          branch(0x04110000, ret - 8, GRADIENT_LEAF_M1PLUS[1]), 'style_get_color: unexpected gradient call')
    for name, address in M1PLUS_PRIVATE_FUNCTIONS.items():
        check(pic_gp(raw_demo, address) == M1PLUS_GP, f'{name}: not a V2.1 PIC entry')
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
    # The unplayable skip's entry branches to the toast's jalr with next_music's slot in its delay slot (1.6.7).
    ret = m1plus_inc('UNPLAYABLE_NEXT_RET')
    entry = struct.unpack_from('<2I', raw_demo, fileoff(raw_demo, 0x4cfd3c))
    check(struct.unpack_from('<I', raw_demo, fileoff(raw_demo, ret - 8))[0] == 0x0320f809 and
          entry[0] == 0x10000000 | ((ret - 8 - 0x4cfd40) >> 2) & 0xffff and entry[1] >> 16 == 0x8f99 and
          got_word(entry[1]) == syms['next_music'], 'on_wm_timer_dialogresponse: unexpected unplayable skip')
    raw_player = cat('usr/bin/hciplayer')
    audio = patch_player(raw_player, out/'peq')
    check(sha(cat(BLUEALSA)) == BLUEALSA_SHA, 'Unexpected bluealsa')
    bluealsa = patch_bluealsa(cat(BLUEALSA))
    (out/'bluealsa').write_bytes(bluealsa)
    # A2DP's transport stays open 5 s between songs (1.3.8): V2.1's bluealsa2 starts the Q2's bluealsa
    bluealsa2 = cat(BLUEALSA2)
    check(bluealsa2.count(BT_KEEPALIVE[0]) == 1, 'Unexpected bluealsa2')
    (out/'bluealsa2').write_bytes(bluealsa2.replace(*BT_KEEPALIVE))
    # A connection the other side opens gets its stream in 1 s, not 30 (1.8.8): V2.1's bluetoothd is V1.36's binary
    bluetoothd = cat(BLUETOOTHD)
    check(bluetoothd.count(BT_GRACE[0]) == 1, 'Unexpected bluetoothd')
    (out/'bluetoothd').write_bytes(bluetoothd.replace(*BT_GRACE))
    (out/'watchdog').write_bytes(cat(WATCHDOG).replace(*WATCHDOG_SLEEP))
    for name, address, old, new in call_site_words(True, ps):
        patch_word(patched, address, old, new, CALL_SITE_PURPOSES[name])
    fmt, (ref, addiu) = CARD_MOUNT_M1PLUS
    check(struct.unpack_from('<I', patched, fileoff(patched, ref))[0] == addiu, "Unexpected USB storage's card mount")
    at = fileoff(patched, fmt)
    check(patched[at:at+20] == CARD_MOUNT_LINE[0], "Unexpected USB storage's card mount line")
    patched[at:at+20] = CARD_MOUNT_LINE[1]  # the card mounted for card apps (q2mount)
    check(patched[at+12:at+20] == b'mnt/mmc\0', "the System Update's folder (0x7523bc) overwritten")
    patch_word(patched, *FORMAT_MOUNT_M1PLUS, "Format mounts the new volume for card apps")
    # The iPod UI's private entries and the event ids its code reads (m1plus_ipod.json), as V2.1 has them.
    for name, original in m1plus_ipod.AUDIT['private_prologues'].items():
        check(M1PLUS_PRIVATE_FUNCTIONS[name] == syms[name] and
              raw_demo[fileoff(raw_demo, syms[name]):][:12].hex() == original, f'{name}: unexpected stock entry')
    for address, original in m1plus_ipod.AUDIT['event_abi_words'].items():
        check(raw_demo[fileoff(raw_demo, int(address, 16)):][:4].hex() == original, f'{address}: unexpected event ABI instruction')
    compact_code = m1plus_ipod.patch_code(patched, ps)  # the iPod UI's audited code edits
    # Single shared version literal: V2.1's updater refuses an equal firmware_v20.info version (update_firmware,
    # 0x4e0e34; docs/m1plus.md), so it carries the build tag and stock V2.1 can be flashed back. About's FW.
    # Version row reads it too; ringnav_about shows STOCK_VERSION there instead.
    check(patched.count(b'V2.1\0') == 1, 'Version literal is not unique')
    off = patched.find(b'V2.1\0')
    patched[off:off+len(version)+1] = version.encode() + b'\0'
    for rtc in [RTC_WRITE, RTC_READ_M1PLUS, WIFI_LPS]:
        check(patched.count(rtc[0]) == 1, f'Unexpected RTC command {rtc[0]!r}')
        patched = patched.replace(*rtc)
    check(patched.count(LOCK_CLOCK_12H[0]) == 1, 'Unexpected lock clock formats')
    patched = patched.replace(*LOCK_CLOCK_12H)
    check(patched.count(HIFI_ACCOUNT[0]) == 1, "Unexpected HiFi Music sign-in titles")
    patched = patched.replace(*HIFI_ACCOUNT)
    check(re.search(r'\.pdr +PROGBITS +0+ +0*%x +0*%x ' % (pdr_off, pdr_size), run('readelf', '-SW', demo)) and
          all(p[1]+p[4] <= pdr_off for _,p in segments(patched) if p[0] == 1), '.pdr: not the audited section')
    patched[pdr_off:pdr_off+pdr_size] = bytes(pdr_size)
    append_payload(patched, payload, BASE, payload_end-BASE, 'demo')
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
    # V2.1 keeps its own Bluetooth metadata. The Q2 helper and its lifecycle are absent.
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
    # assets/boot-logo.jpg is 320x375: an M1 Plus build without --logo keeps V2.1's own splash.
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
    # and Streaming's rows' icons (drawn in assets/icons/, or a copy of the V2.1 image named), Home's card art, arrows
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
    for n in ('spotify', 'radio'):  # Streaming's Spotify row, and a station's Now Playing art (station.c station_art)
        icons[f'stream_{n}.png'] = ('tidal.png', (ROOT/'assets/icons'/f'stream_{n}.png').read_bytes())
    # the Q2 Pod page's Spotify row at V2.1's 40 px (list_row_core)
    icons['row_spotify.png'] = ('tidal.png', sized_art((ROOT/'assets/icons/stream_spotify.png').read_bytes(), 40))
    # V2.1's rows draw a 40 px icon (list_row_core) where V1.32's drew 52: the drawn ones at its size.
    for n in drawn:
        like, data = icons[f'local_{n}.png']
        icons[f'local_{n}.png'] = (like, sized_art(data, 40))
    # V1.32's Local Music icons Ratings and Most Played name, which V2.1 lacks: its Favourites and
    # Frequent cards' art at the rows' size.
    icons['local_era.png'] = ('pset_playmode.png', sized_art(cat(xx+'genre.png'), 40))
    icons['local_fav.png'] = ('pset_playmode.png', sized_art(cat(xx+'fav.png'), 40))
    icons['local_frequentplay.png'] = ('pset_playmode.png', sized_art(cat(xx+'many.png'), 40))
    # The iPod Home (ipod-ui 4.5): each Carousel card's art, its role's V2.1 Home card art at 190 px, pressed too, and the
    # Shortcut card's own; the carousel's arrows; Split's placeholder at the panel's width (coverflow.c HOME_PLACEHOLDER).
    for row, art in m1plus_ipod.HOME_CARD_ART.items():
        for s in ('', '_down'):
            icons[f'home_card_{row}{s}.png'] = (f'{art}{s}.png', sized_art(cat(f'{xx}{art}{s}.png'), m1plus_ipod.CARD_ART))
    for s in ('', '_down'):
        icons[f'home_card_rockbox{s}.png'] = (f'fav{s}.png', m1plus_ipod.home_card_shortcut(down=bool(s)))
    for n in ('home_left', 'home_right'):
        icons[f'{n}.png'] = ('arrow_left_n.png', m1plus_ipod.home_arrow(n))
    icons['default_album_home.png'] = ('defaultcover.png', sized_art((ROOT/'assets/icons/default_album_home.png').read_bytes(),
                                                                      m1plus_ipod.ipod.UI_W))
    icons['row_stream_config.png'] = ('pset_playmode.png', sized_art(cat(xx+'sset_netservice.png'), 40))
    icons['bar_back.png'] = ('bar_play.png', m1plus_ipod.back_chevron())  # the status bar's back chevron (ipod-ui 4.2)
    icons['stream_airplay.png'] = ('airplay.png', cat(xx+'airplay.png'))
    # the card apps' rows on the Q2 Pod page (addon.c), at V2.1's 40 px as row_spotify
    icons['stream_app.png'] = ('tidal.png', sized_art((ROOT/'assets/icons/stream_app.png').read_bytes(), 40))
    # the Library's Apps and App Store rows (m1plus_nav_library.c): the card app's disc at 40 px, V2.1's Update icon
    icons['local_apps.png'] = ('system_language.png', icons['stream_app.png'][1])
    icons['local_games.png'] = ('system_language.png', sized_art((ROOT/'assets/icons/local_games.png').read_bytes(), 40))
    icons['local_store.png'] = ('system_update.png', cat(xx+'system_update.png'))
    added = []
    ui = 'release/assets/default/raw/ui/'
    helper_items = {
        ui+m1plus_ipod.PLAYING_STOCK: (ui+m1plus_ipod.PLAYING_PAGE, m1plus_ipod.playing_stock(cat(ui+m1plus_ipod.PLAYING_PAGE))),  # Centred Now Playing (ipod-ui 4.6)
        HELPER: (HELPER_LIKE, compile_helper(out, cat, 'video', 'q2video', HELPER_LIBS)),
        SCROBBLE_CA: ('etc/hosts', (ROOT/'assets/scrobble-ca.pem').read_bytes()),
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
    changed_assets = {}
    # V2.1's default.ttf gains Vietnamese's letters as the Q2's does (font_letters): its combining marks and the bases'
    # boxes are V1.36's, give or take a unit, so the marks' offsets hold. Its curly quotes and hearts are V1.36's too,
    # so font_quotes maps the quotes to the straight glyphs and fits ♡ to ♥, as on the Q2.
    patch_list = [(TAG_C, patch_m4b_cover, 'libtag_c.so.2.0.1'), (FONT, lambda d: font_letters(font_quotes(d)), 'default.ttf'),
                  (DEFAULT_CONFIG, lambda d: default_config(d, M1PLUS_CONFIG_OFF), 'config.ini'),
                  *((w, lambda d, w=w: web_page(w, d), w.rsplit('/', 1)[-1]) for w in WEB)]
    for path, fix, name in patch_list:
        original = cat(path)
        data = fix(original)
        (out/name).write_bytes(data)
        p = swap_inode(p, path.encode(), out/name)
        changed_assets[path] = dict(original_sha256=sha(original), sha256=sha(data))
    # Wi-Fi transfer file manager (docs/internals.md#wi-fi-transfer): V2.1 ships the Q2's five stock CGIs,
    # which pass a request's path or filename to system() inside shell commands, so a name with $(...) runs
    # as root. q2cgi replaces all five, as on the Q2: one script over every cgi-bin/*.cgi inode.
    q2cgi = (ROOT/'assets/web/q2cgi').read_bytes()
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
                M1_PAGES[rel](original) if rel in M1_PAGES else original)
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
    # ... and its status bar's images (4.2): V2.1's play state, Bluetooth and Wi-Fi glyphs as the iPod's slim ones.
    for n in m1plus_ipod.AUDIT['status_icons']:
        path = 'release/assets/default/raw/images/xx/' + n
        original = cat(path)
        data = m1plus_ipod.status_icon(n, original)
        target = out/'status'/n; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
        p = swap_inode(p, path.encode(), target)
        changed_assets[path] = dict(original_sha256=sha(original), sha256=sha(data))
    # ... and Now Playing's controls (4.6): V2.1's heart, play mode, More and queue glyphs as the iPod's quiet ones.
    for n in m1plus_ipod.AUDIT['quiet_icons']:
        path = 'release/assets/default/raw/images/xx/' + n
        original = cat(path)
        data = m1plus_ipod.quiet_icon(n, original)
        target = out/'quiet'/n; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
        p = swap_inode(p, path.encode(), target)
        changed_assets[path] = dict(original_sha256=sha(original), sha256=sha(data))
    # ... and the unticked ring (V064m pass): V2.1's without the black disc under it, as the Q2's, so Light Mode flips it.
    for n in m1plus_ipod.AUDIT['clear_icons']:
        path = 'release/assets/default/raw/images/xx/' + n
        original = cat(path)
        data = m1plus_ipod.clear_icon(n, original)
        target = out/'clear'/n; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
        p = swap_inode(p, path.encode(), target)
        changed_assets[path] = dict(original_sha256=sha(original), sha256=sha(data))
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
        version=version, **({'release': m1_release[0]} if m1_release else {}), dev=dev, **({'dev_count': dev_count} if dev else {}), peq=audio, bluealsa_sha256=sha(bluealsa), q2video_sha256=sha((out/'q2video').read_bytes()), q2boot_sha256=sha((out/'q2boot').read_bytes()), **({'q2remote_sha256': sha((out/'q2remote').read_bytes())} if dev else {}), compact_code=compact_code, changed_assets=changed_assets, logo_sha256=sha(logo_data), logo_source=logo_source,
        patch_symbols={n:hex(v) for n,v in ps.items() if n.startswith('stock_')},
        tools={t:run(t,'--version').splitlines()[0] for t in ['clang','ld.lld','llvm-objcopy']} |
              {'imagemagick': imagemagick('-version', data=b'').decode().splitlines()[0]})
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({k:manifest[k] for k in ['update_sha256','patch_bytes','version']},indent=2))
