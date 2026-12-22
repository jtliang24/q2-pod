# M1 Plus: unported features

The upstream Q2 Pod features still unported or awaiting validation through the 2.0.0 sync. Each row has a status:

- **Planned:** to be ported. Most have a known way in on M1 stock, or a check to make first.
- **Native; live validation pending:** the firmware already provides the behavior; account-dependent checks remain.
- **In progress:** being ported on a branch, per its plan.
- **Unplanned:** not to be ported for now, for the reason given.

Features left out of the M1 on purpose are listed in
[m1plus-roadmap.md](m1plus-roadmap.md#already-q2-only-by-design) instead.

This doc replaces the roadmap's U4 list. Machines keep two other lists:
- the port report, `test/m1plus/ports.py --unported`;
- `test/m1plus/patch.py`'s `NOT PORTED` lines.

A sync's new rows go here (roadmap U5). A port follows the ground rules: find the feature in the current stock
code, then pin it in a test. A row is removed once its port has passed on the device, with a pointer
to its [progress](m1plus-progress.md) section.

| Feature | Since | Q2 Pod's pieces | Status |
|---|---|---|---|
| [Network Update](#network-update) | 1.3.8 | `systemset_fwupdate_page_init`, `netupdate.c`, `fwupdate_tf`; 1.8.4: the update notice on Home (`3b02d942`), SHA-256 checks (`tk_sha256_*`, the M1's in `m1plus_sha256.c`) and resumable downloads (`32160de0`, `ef30467a`, `a8f70d9f`) | Ported (§132), device-checked (§133): it fetches this fork's `update.bin`, and the notice is on in release builds |
| [Battery: Tidal's stream thread parked](#battery-fixes) | 1.4.5 | `STREAM_POLL_CALLS` and `get_tidal_trackurl` (1.5.0; 1.4.5's `STREAM_POLLS`) | Native; live validation pending |
| [FLAC fast paths](#flac-fast-paths) | 1.5.0 | `tools/flac.py`, `patch/flac_*.c` (`tools/peq.py`, `--flac-experiments`) | Closed (§118): the user's decision (Dec 6), skipped entirely, with no measurement |
| [Videos in Folder view](#videos-in-folder-view) | 1.5.0 | `folder_click`, `books_video`, `LOAD_DIRECTORY_RET` (1.5.5) | Closed (§114): 1.9.0 deletes `books.c` and the video player, and the M1's Library no longer has a Videos row (`38529771`); `LOAD_DIRECTORY_RET` went with it (`a5bec8cd`) |
| [A reboot keeping the place](#a-reboot-keeping-the-place) | 1.5.0 | `device_reboot`, `dialog_checkfw_dialog_init` (V2.1's `dialog_cardupdate_dialog_init`) | Ported; device check pending (progress 90) |
| [A card app's own Streaming icon](#a-card-apps-own-icon) | 1.5.0 | `addon_icon` (#88) | Ported; device check pending (§111) |
| [Coverflow flick gestures](#coverflow-flick-gestures) | 1.5.7 | `touch`, `carousel_glide`, `CF_DRAG_*` and `CF_*` gesture tunables | Ported; device check pending (§118) |
| [Directory markers](#directory-markers) | 1.5.8 | `library_scope.c`, `MUSIC_WHERE`, `music_records`, Era SQL | Ported; device check pending (§111) |
| [Automatic scrobble uploads](#automatic-scrobble-uploads) | 1.5.8 | `scrobble_auto`, `[SCROBBLE] AUTO` | Planned |
| [Stock's Chinese UI text in English](#stocks-chinese-ui-text) | 1.4.5 | `english_ui`, the `system_prove` label (`tools/build.py`) | Ported; device check pending (§118): 34 pages, the two T9 keyboards and V2.1's labels (Power, Certification) |
| [An artist's albums tab's album-artist rewrite](#an-artists-albums-tab) | 1.2.9 | `toolsQueryContentDbTable` | Native; device check pending (§111): V2.1's `getAlbumByAlbumArtist` queries through `toolsQueryDbTable`, which `ringnav_library_query` already rewrites |
| [The rip-complete toast in Light Mode](#the-rip-complete-toast) | the M1's own | `dialog/rippercompleted_dialog.bin` (`tools/m1plus_ipod.py` `REWRITES`) | Ported; device check pending (§111) |
| [Tidal's cache and Tidal Downloads](#tidal) | 1.2.2, 1.8.4 | `tidal_play`, `tidal_downloads`, `REC_TIDAL_ID`; Download All (`362588ed`, `e308cce6`, `a0fe7702`, `548860d5`: `tidal_all`, `TIDAL_ALL_RET` `0x487b7c`, `TIDAL_NO_URL`) | Planned; Download All needs Downloads. The M1's `tidal_start` passes no song id and `tidal_play` returns 0, so the stub never jumps to `TIDAL_ALL_RET`; V2.1's URL thread (`0x51dd38`) is another one. Stop Streaming's `tidal_all_stop` runs |
| [Tidal's lists past 50](#tidal) | 1.5.0 | `tidalPlaylistDetailThd`, `tidalAlbumDetailThd`, `tidalColTracksThd`, `TIDAL_PAGE_DONE` | Ported; device check pending (§111); no Tidal account, so unchecked |
| [Knob: Navigation on the Tidal and HiFi store pages](#tidal) | the M1's own | `m1plus_contexts.inc` rows | Ported; device check pending (§111); no Tidal account, so unchecked |
| [Card apps' library update](#card-apps-library-update) | 1.5.9 | `addon_library.c` (`library_poll`), the caps' `library` | Planned (`M3U_DIR_CALL` ported, progress 90) |
| [The settings restack](#the-settings-restack) | 1.6.4 | `library_open`, `playset_sub`, `library_order`, `keylock_open`, `boot_row` on Power, `POD_KEYTONE`, `POD_CARMODE` (`navigation.c`) | Ported; device check pending (§118), following upstream's pages by role (the user, Dec 1) |
| [Classic](#classic) | 1.6.5, 1.6.7 | `assets/themes/classic-light`, its geometry sets and `theme_boot`'s `boot_sites`, `home_pane_read`, `home_library` (`HOMELIB`, `ROWPREVIEW`, `ROWART`), `CLASSIC_LIGHT_RANGES`, `SONG_UNKNOWN_CALL`, `tools/art.py` | Planned |
| Oversized Ogg embedded artwork | 1.6.8–1.7.0 | `toolsGetAlbumCover` (`ringnav_album_cover`); `xiph.c` builds, V2.1 hook not pinned | NOT PORTED |
| Classic Search, sleep timer and date/time forms | 1.6.8–1.7.0 | `dialog_search_dialog_init`, `systemset_sleepshutdown_page_init`, `systemset_manualtime_page_init` | NOT PORTED; Classic remains unavailable |
| Classic's painters for Quick Settings, the dialogs, Playlists and the lock screen | 1.6.8–1.7.0 | Classic painters; `AB_X_CALLS`, `TABLE_LOAD_CALL`, `batch_get_selectitem`, `ab_x`, `PLAYLIST_KEYUP_ADDR` (`pl_dress`) | NOT PORTED; Classic remains unavailable (Phase 4.7 ported the Modern ones) |
| Classic Home Streaming pane | 1.6.8–1.7.0 | `home_streaming`, `stream_rows`, `on_home_stream_onclick`, `STREAM_BG` | NOT PORTED; M1 Streaming keeps its existing page |
| Smart Wi-Fi: the radio off when nothing uses it, held presses that need the link | 1.7.2 | `smart_wifi.c`, `POD_SMART_WIFI`, `systemset_wifi_page_init`, `stream_row`, `netservice_row`, `playermore_online` | NOT PORTED; `m1plus_smart_wifi.c` stands in (the radio as the user left it, `need_link` toasts without Wi-Fi) |
| Card games that own the sound (`audio=1`) and Groovebox as a Shortcut | 1.7.2 | `addon_game_open`'s sound, `SHORTCUT_GROOVEBOX`, `groovebox_available` | NOT PORTED; the M1's `ADDON_CAPS` offers no `audio` (the App Store still lists Groovebox, as it lists Buddy) |
| Card apps' sections, covers beside rows, page windows and URL queues | 1.7.3 | `addon.c`'s caps `sections`, `art`, `window`, `urls`, `audio`; `COVERINFO_CALL` | NOT PORTED; release B, with 1.9.0's and 1.9.1's `addon.c` rework; the M1's `ADDON_CAPS` stays `playlist progress pages goto sleep` |
| Card apps' search icon in the title bar | 1.7.3 | `take_find`, `find_icon` (`s_img_search`) | NOT PORTED; release B, with the caps it follows; V2.1's theme has no `s_img_search`, so the search row stays a row |
| Card apps' sort icon beside the search icon | 1.7.6 | `addon.c`'s cap `sort`, `take_sort`, `find_icon` (`s_img_order_navbar`) | NOT PORTED; release B: it follows a taken search, which the M1 never takes, and the M1's `ADDON_CAPS` offers no `sort` |
| Display → Status Bar: the bar's look picked on its own | 1.7.4 | `OWN_STATUSBAR`, `bar_theme`, Display's `status_row` | NOT PORTED; the M1's Display page keeps its rows, so the bar follows the theme |
| Headphones Required | 1.8.0, 1.8.4 | stock V1.36's setting: `check_forbid_play_no_headset` in `headset.c`, `upnext.c`; 1.8.4's boot resume skip (`19d9a8ee`) | NOT PORTED, and stays so: V2.1 has no such setting, and the M1's stand-in (`m1plus_nav_shims.c`) never forbids; 1.8.4's boot resume skip joins it |
| Playlist Sort (Time added, or by name) | 1.8.0 | stock V1.36's `sort_playlist_addtime`, `g_playlistsort_flag` | NOT PORTED, and stays so: V2.1 has one order, Time added, and no such setting: `sort_playlist_addtime` stands in as its `getMusicByPlayList` |
| Battery History | 1.8.0 | `battery.c` (`battery_page`, laid out at `UI_W`), Power's row (`ringnav_power`) | Ported; the page passed on the device (§112), the hour unplugged by the user. Its place on Power (the fifth of five visible rows, Idle's page renamed) is ported; device check pending (§118) |
| The USB charging guard (DAC charging before insertion) | 1.8.0, 1.8.4 | `usb_charge.c`, the hooks `switch_charge_enable`, `config_init`, `usb_detect`, `S12usbcharge`; USB DAC Charging (`d3f35329`), `usb_charge_row` | Ported; device check pending (§118): the hooks `toolsSetChargeSwitch` (V1.36's `switch_charge_enable`), `config_init`, `usb_detect` and `check_usb_status`, `S12usbcharge` (inline in `tools/m1plus.py`), and USB DAC Charging's row on Power (`usb_charge_row`), default On once on the M1 (the user, Dec 6) |
| Playlist View: Cover Flow, and each playlist's art | 1.8.0 | `playlist_art.c`, `POD_PL_CF`, `STOCK_DB_OPEN` (stock's database waits out its reader) | Ported; device check pending (§111) |
| Fast Navigation: Cover Flow's letters, years and half copies | 1.8.0 | `coverflow_letters.c`, `coverflow_loader.c`, `POD_BIG_LIB` (`ringnav_big_library`) | Ported in part, and passed on the device (§112): the row and the Year sort's jumps on the knob's fast steps. The thumb's letter entry, hold, fold and half copies stay unported: the M1 has no raw wheel |
| Scan Song Durations: lengths for every song after an update | 1.8.1 | `durations.c`'s background pass, `POD_SCAN_DURATIONS` | Ported; device check pending (§111) |
| AirPlay on Now Playing's ⋯ page | 1.8.1 | `airplay.c`, `airplay_more` (`onlinematch.c`) | NOT PORTED; V2.1 has its own AirPlay, which the M1's Streaming page opens. The App Store hides `q2-airplay` (rejected on the M1: PipeWire) and `q2-rockwheel` (the Q2's wheel app), as it hides Rockbox (`m1_hidden`, `netupdate.c`) |
| Card apps' field rows, ⋯ page, hearts and now playing | 1.8.0 | `addon.c`'s caps `field`, `more`, `fav`, `now` | NOT PORTED; release B, with the caps; the M1's `ADDON_CAPS` stays `playlist progress pages goto sleep` |
| Show Wordmark (SHOWQ2POD) | 1.8.4 | `show_q2pod` (`0bbf0535`) | NOT PORTED; Classic's bar only, under the Classic row. It may show in the M1's Appearance list, which builds its themes from upstream's XML |
| Album View: List or Grid | 1.8.4 | `album_view_toggle`, `album_covermode` (`05c33fd3`, `d930953e`); `ALBUM_GRID` | NOT PORTED, and stays so: it toggles stock V1.36's `album_modetype` grid; V2.1's `album_page` has no grid, so `album_covermode` is a Q2-only no-op shim |
| Wheel Sensitivity down to 10% | 1.8.4 | `wheel_pct`, `WHEEL_PCT_MIN` (`2535f210`) | NOT PORTED, and stays so: it scales the Q2's capacitive wheel, and the M1 has a detent knob |
| Centre's scrub takes the wheel on the lyrics page | 1.8.4 | `254d94f3` | NOT PORTED, and stays so: the shared code is in the M1 build (`np_lyrics.c`) but hands wheel ticks to a Centre scrub; the M1 has no wheel, scrubs by touch (`np_scrub_end`) and its knob is volume on Now Playing |
| Classic's Cover Flow → Now Playing landing | 1.8.5 | `coverflow_land.c` (`5733fa86`, `4ae24ac4`), `coverflow.land` | NOT PORTED; the file compiles into the M1 build, but Classic isn't the M1's UI |
| Quick Settings closes on Return or Centre during the Cover Flow flip | 1.8.5 | `73907692` | NOT PORTED; part of the Cover Flow landing's flip, above |
| Classic's status bar on the USB screen | 1.8.5 | `86df4701`, `6b92d665` | NOT PORTED; Classic is unported |
| Classic's battery % centred on the icons' row | 1.8.5 | `2338a377` | NOT PORTED; Classic is unported |
| Vortex's sky one flat navy, no gradient | 1.8.5 | `bfe41486`, `games.c` | Upstream removed the built-in games in 1.9.7. The M1 has the shared card-only [Games](#games) chooser. |
| Vietnamese letters in the font | 1.8.8 | `font_letters`, `FACE_RANGES` (`77e8b660`) | Ported; device check pending (§111); V2.1's `default.ttf` takes `font_letters` as is, and `FACE_RANGES` bundles nothing (the M1 has no bold face) |
| Modern's flat look: pages, prompts, hold menu, volume panel, the flat Home pane and `np_marks` | 1.8.9 | `flat.c`, `np_marks.c`, `flat_` images, Modern's theme.xml keys `home.pane`, `pages`, `dialog.confirm`, `volume.panel` | Planned, after release B (the user, Dec 1: aesthetics last; upstream changes `flat.c` and `np_marks.c` again in 1.9.x). The painters are laid out for the Q2's 375x320 screen and its `statusbar_dialog`, and the `flat_` images aren't in the M1's rootfs, so `m1_themes` resets those keys and the M1's Modern draws as in 1.8.8 (`c9079a32`) |
| The Classic Modern theme (the flat look over Classic) | 1.8.9 | `assets/themes/classic-modern` | NOT PORTED; Classic is unported, and `m1_themes`' `SET0` filter already leaves it out with Classic |
| Hide Games and the Library's Games row | 1.8.9, 1.9.7 | `HIDEGAMES`, `games_open`, `addon_games_last` (`b21be27f`) | Ported. Library shows the card-only chooser when a game is available. Appearance → Hide has Hide Games, and Home Shortcut can pick a card game by name. |
| Card-app words `fieldtext`, `wake`, `audio2` and `dim` | 1.8.9 | `addon.c`'s `ADDON_CAPS` | `audio2` and `dim` use the full-screen runner. `fieldtext` and `wake` await `field` and `urls`. |
| The Require Output (Beta) label | 1.8.9 | `LABELS`' Require Output (Beta) | NOT PORTED, and stays so: V2.1 has no Headphones Required row (`check_forbid_play_no_headset`), so there is nothing to relabel |
| `systemset_netservice_page_init`'s hook, the network card-app rows | 1.9.0 | `systemset_netservice_page_init` (`0d7f06c8`), `row=network` | Ported. A card app whose q2app says `row=network` gets a row after V2.1's stock entries on its Network page. |
| Card-app words `gameview`, `eq`, `screen`, `volume`, `wifi`, `network`, `bar` and `switch` | 1.9.0 | `addon.c`'s `ADDON_CAPS`: `gameview` (`2778f906`), `eq` (`2580f3e0`), `screen` (`9bcadeee`), `volume` (`215dc9cb`), `wifi` (`466dc2fe`), `network` (`0d7f06c8`), `bar` (`eeec3236`), `switch` (`9117c8dd`); `addon_eq.c`, `addon_wifi.c`, `addon_bar.c` | Ported. EQ, Wi-Fi, network rows, status icons and switches use the common card-app path. `gameview`, `screen` and `volume` use the full-screen runner. |
| Coverflow position scrub | 1.9.0 | `coverflow_position` (`51276be2`, `5c476fb6`) | Ported; device check pending (§118), with the flick gestures: the covers' touch asks `coverflow_position_press` and the page's moves go to `coverflow_position_touch` |
| Books and Videos card apps | 1.9.0 | App Store rows `535b6d10`, `db445835` (the firmware's `books.c` and video player are deleted) | The App Store's Apps tab lists them. The released apps require the Q2's 320×375 framebuffer, so Books v2.1.6 and full-screen playback in Videos v1.0.4 require app-side changes for V2.1's 320×480 display. See [Videos in Folder view](#videos-in-folder-view). |
| Languages: a language pack and the Language row | 1.9.1 | `locale_info_tr`, `systemset_language_page_init`, `FONT_GLYPH_LEAF`, `language.c` (`47ccae00`, `8ef06ea8`, `e0a1cd78`) | NOT PORTED; V2.1 has the routines (`locale_info_tr` `0x65cfb4`, `systemset_language_page_init` `0x4a8b10`), not pinned; the M1's System Setting hides Language since 1.8.4 |
| Bluetooth's Receive Audio row | 1.9.1 | `BT_SERVICE` (`c37ef8a9`) | NOT PORTED; V2.1's `checkBluetoothStatus` (`0x4d5d40`) isn't pinned, so the Bluetooth page hides the row on the M1 and lays out its two rows as before. The shared bluealsa patch and launcher still apply: they start bluealsa as the Q2 does with Receive Audio on, and the launcher passes `-p a2dp-sink` |
| Held Next and Previous seek with the screen off | 1.9.1 | `side_seek.c` (`6f440c5a`) | NOT PORTED; `side_seek.c` compiles into the M1 build, but its write to the Q2's `0xa4e880` doesn't run on the M1 (`b052a416`) |
| Now Playing's forced update on a title change | 1.9.1 | `65a74b38`, `0382e009` | NOT PORTED; the M1's own Now Playing page writes its labels (`np_write`) |
| A card theme's widget rules on Now Playing and the lock screen | 1.9.1 | `card_theme.c`, `card_rules.c` (`e89cec82`) | NOT PORTED; a card theme's widget rules leave the M1's Now Playing and lock screen alone (`89057ed2`). Its accent, page colour, battery style and Home rows still apply |
| Hide Duplicate Albums, Hide Duplicate Songs and Log Failed Artwork | 1.9.1 | `eaac85b0`, `fbebee75` | NOT PORTED; the M1's Display page has no rows for them, so all three stay off |
| A key ending the dark idle | 1.9.1 | `DARK_IDLE_SLEEP_MS` 1000 (`e39f9287`) | NOT PORTED; the M1 has no `QUEUE_LEAF`, and keeps 250 ms |
| Build only: stock-call stubs, and zeroing `.pdr` in stock's other binaries | 1.9.1 | the stubs `99d35f4f`, `cf1e0a9c`; `.pdr` zeroing `2eb4894b` | NOT PORTED; the M1 zeroes the demo's `.pdr` alone and has 1.4 MB of rootfs above the floor. Portable, with its test changes |
| Now Playing's update resting while the screen is off | 1.9.2 | `NP_TICK` (V1.36 `0x53d840`), `ringnav_np_tick` (`0cf5606d`) | NOT PORTED; V2.1's twin is its 500 ms player timer (`0x53eb48`), whose `bal show_player_face` (`0x53d6b4`) at `0x53ebfc` passes no force. Which of V2.1's flags its update consumes (`autochange_refresh`, `parsecover_finishflag`, `albumcover_finishflag`) isn't pinned, and the M1's `np_update_poll`, which runs the owed update, returns at once (`m1plus_np_view.c`) |
| Power's Sleep Timer row showing the time left | 1.9.2 | `sleep_row.c` (`3b0512b4`), `g_sleepflag`, `g_sleep_time` | NOT PORTED; Power is `m1plus_nav_power.c`'s, which doesn't call `sleep_row`. V2.1 has `sleepflag` (1 B) and `sleep_time` (4 B); the M1 reads zero stubs |
| Hide Hi-Res | 1.9.2 | `POD_HIDE_HIRES`, `HIDEHIRES` (`97d72c37`) | NOT PORTED; the M1's Appearance rows (`m1plus_nav_display.c`) don't list it, so it stays off |
| A confirm's second button naming what it does | 1.9.2 | `confirm_verb`, `confirm_over`'s verb (`6d213db6`) | NOT PORTED; `confirm_verb` looks for the Q2's `img_enter`, and V2.1's confirm keeps `btn_enter` (`tools/m1plus_ipod.py` `confirm_dialog`), whose row still reads OK |
| A volume change saved once it settles | 1.9.2 | `volume_save_flush`, `ringnav_write_config` (`c3e00665`) | NOT PORTED; `write_int_config` is native on the M1 (V2.1 keeps Bluetooth's own BTVOLUME), so its hook doesn't run and V2.1 saves each step as before |
| At a Glance, the Lock Screen's other layout, and its Return Unlocks and Wheel Unlocks | 1.9.4, 1.9.8 | `lock_glance.c` (`9a8a95d2`), `POD_LOCKLAYOUT` to `POD_LOCKWHEEL` (`cf905161`, `03c8828c`), the Flat, Classic and Off slider choices (`6ce8575b`) | NOT PORTED, and stays so (the user, Dec 7). V2.1 keeps its stock lock window and Return because `m1plus_lockscreen_page.c` does not list these rows. The shared `lock_glance.c` links on M1 with V2.1's unlock at `0x541034`. |
| Show Sample Rate in the status bar | 1.9.4, restored in 1.9.7 | `samplerate.c`, `POD_SAMPLERATE` (`27070350`, `350d101c`, `4d7c98aa`) | Ported. Show Sample Rate is in Appearance. The bar reads the ALSA rate on its tick and fits the label beside V2.1's clock. |
| Turning Auto-standby or Auto-shutdown on asks first | 1.9.4 | `standby_row` (V1.36 `0x4d1e48`), `ringnav_standby_row` (`1f95d191`, `b6cd3aa5`, `f018d29d`) | Ported. The V2.1 Power page asks before enabling either switch. Turning it off goes straight through the stock callback. |
| Card apps that take over the device | 1.9.4 | `takeover=1`, `TAKEOVER_FLAG`, caps word `takeover` (`94f3691f`) | Ported for native apps. `takeover` uses the shared Boot to picker and `S90play` hand-over. |
| Library name, Japanese and record ordering | 1.9.6 | `library_name_cmp_pinyin`, `library_name_cmp`, `JAPANESE_ORDER`, `RECORD_SORTS` (`c409ec44`, `d920dba6`, `920bfbfe`, `3fca6466`) | NOT PORTED. V2.1 keeps its comparators and sort paths. Its Japanese config writer, equivalent sort call sites and record layout still need mapping. |
| Kept Search results and hold menu | 1.9.6, 1.9.7 | `search_load_results`, `search_dialog_on_foreground`, `search_run_query` (`e314c22f`), `search_rows`, `qm_search` (`4e52d218`, `2478792e`) | NOT PORTED. V2.1 keeps its stock Search lifecycle and hold rules. The shared kept Albums path has its V2.1 cover-task keys. |
| Split window animator | 1.9.6 | `window_split.c`, `WA_*` (`b8e8fad0`, `fb23157c`) | NOT PORTED. V2.1's animator structure and layout are unresolved. Its theme skips the split hint and runs its existing transitions. |
| Bluetooth track metadata publisher | 1.9.6 | `btmeta.c`, `q2mpris` (`77ba9506`, `3525adc0`) | NOT PORTED. V2.1 keeps its stock Bluetooth metadata and its boot script starts demo without the Q2 publisher. |
| Per-device Bluetooth volume | 1.9.6 | `bt_volume.c`, `bt_device_poll` (`37f06394`) | NOT PORTED. V2.1 uses its shared Bluetooth level in `[PLAYSET] BTVOLUME`. |
| Link Last.fm by QR | 1.9.6, 1.9.7 | `lastfm_link.c` (`37393cff`), Network's Link Last.fm (`050d94cf`), rejected-login recovery (`d9c28603`) and the embedded pair (`8a25b38e`) | NOT PORTED. The M1 retains scrobble uploads using an existing configuration and preserves the backlog after a failed upload. The Network setup row and embedded pair remain on Q2. |
| Card player control and input | 1.9.6 | `addon_player.c`, `player=1` and caps `player input` (`f6c3dc64`, `28f163ab`) | Ported. `player` shares playback state and commands with independent jack and Bluetooth levels. `input` uses V2.1's key and touch queue, with coordinates in its 320×480 view. |
| Bluetooth-following card apps and game activity stamps | 1.9.6 | `bt=1`, `addon_wifi_poll`, `/tmp/q2-addon.seen` (`53c5c239`, `abafff53`, `611276ce`) | `seen` extends a full-screen app's idle timer. The Bluetooth follower and the `bt` word remain unported. |
| Scrobble credentials from a card provider | 1.9.6 | `secrets=1`, `secrets.c` (`8666ba62`, `c3e279b3`) | NOT PORTED. The provider is disabled on M1 and scrobbling reads its existing configuration. |
| Cover Flow's Also Appears On… | 1.9.7 | `coverflow_artist`, `coverflow_guest_row`, the artist-filtered query (`522e2753`, `5d7fe50c`, `0a92b64b`) | NOT PORTED. The Q2 card is tied to `artistinfo_page`. V2.1 uses `album_page` and its own artist-album flow, which keeps the existing album list. |
| Full release dates through TagLib | 1.9.8 | `TAG_YEAR`, `ringnav_tag_year` (`1c543010`) | NOT PORTED. V2.3's ordinary TagLib call at `0x5f0d04` stores a year. Its oversized Ogg reader can supply a full date, and Cover Flow and Era use it where present. |
| Card-app resume places and page-open timestamps | 1.9.8 | `places` capability, `places_read`, `page_opened` (`bbac7fe0`) | NOT PORTED. Both the `.places` request and the `.open` timestamp await the V2.1 card-app path. |
| Automatic Uploads in Network | 1.9.8 | `ringnav_netservice`, `[SCROBBLE] AUTO` (`316dea23`) | NOT PORTED. The switch awaits the V2.1 Network page hook. Uploads from an existing configuration continue to use the shared scrobble path. |
| File name for an untitled track in View Queue | 1.9.8 | `stock_row_title_calls` (`8746f769`) | NOT PORTED. The Q2 builder patches the stock queue title call at `0x53af70`. The V2.1 stock renderer needs its own call site. |
| Incremental Update Library | 1.9.9 | `updatemusic_page_init`, `library_scan.c`, `SCAN_REFRESH` (`4e56cabc`) | NOT PORTED. The V2.1 whole-card scan is stock. Its existing folder refresh continues to update known tags in place. |
| Single listing per subfolder | 1.9.9 | `SCAN_SUBFOLDER`, `SCAN_RELIST`, `scan_subfolder.c` (`0f49a992`) | NOT PORTED. V2.1's nested scanner keeps its own deque and call frames. |
| Library Albums sorting | 1.9.9 | `album_sort.c`, `album_order`, `REC_TWIN` (`800ed5e0`) | NOT PORTED. V2.1 keeps its stock Library Albums order. Cover Flow has a Sort row backed by its existing ordering. |
| Album Skip and Split Artists | 1.9.9 | `albumskip.c`, `tag_split.c` (`e9e2cd40`, `7b15636c`) | NOT PORTED. V2.1 retains its previous playback and artist list paths. |
| Disc Headings | 1.9.9 | `discs.c`, `DISC_ROWS` (`cc499418`) | NOT PORTED. V2.1 retains its stock row geometry. |
| Playlist Repair | 1.9.9 | `playlist_repair.c`, `QA_REPAIR_PLAYLIST` (`e9e2cd40`, `7b15636c`) | NOT PORTED. The repair action is absent from the V2.1 hold menu. |
| Crossfeed | 1.9.9 | `crossfeed.c`, `POD_CROSSFEED` (`e9e2cd40`) | NOT PORTED. The V2.1 demo and player retain their existing EQ and output path. |
| Wi-Fi names with escapes and post-disconnect rescan | 1.9.9 | `WIFI_NAME_CALLS`, `WIFI_RESCAN` (`e9e2cd40`) | NOT PORTED. V2.1 retains its native decoder and the existing supplicant permissions hook. |
| TagLib ID3v2 frame parsing | 1.9.9 | `patch_id3_frames` (`2b3769c5`) | Ported with the V2.3 rebase: V2.3's `libtag.so` is V1.39's, so the Q2's three words apply as they are. Device check pending |
| Blank cover suppression after a local skip | 1.9.9 | `np_update_poll`, `NP_TICK` (`55058f95`) | NOT PORTED. The new hold is armed in the Q2 stock update wrapper. V2.1 follows its native refresh. |
| App Store install checked against the release's SHA-256 | 029d2b0e | `netupdate.c` `install`, `asset_sha`, `netupdate_sha256` (`bceef22f`) | Ported: V2.3's AWTK has no `tk_sha256_*`, so the M1 has its own in `m1plus_sha256.c` (`M1PLUS_SHIMS`), and the install checks its zip as the Q2's does. Device check pending (§132) |
| V1.39 as the Q2's stock base (64-bit samples, the Certification page) | 2.0.0 | `841d008c`, `9662e5df`; `tools/build.py` `ZIP_SHA`, `patch/offsets.inc` | Q2 stock is V1.39. The M1 uses V2.3 and shares V1.39's Bluetooth and TagLib tables. |
| Third-party components rebuilt from current releases (OpenSSL, curl, zlib, SQLite, libpng, BusyBox, wpa_supplicant, FFmpeg) | 2.0.0 | `tools/thirdparty.py` (`f5bae722`), `test/thirdparty.py` | NOT PORTED. The M1 keeps V2.3's third-party components. |
| The Theme Store and store themes: the App Store's Themes tab, a card theme by name in Theme, its colours, fonts, pictures and motion, the format line on Now Playing | 2.0.0 | `theme_pick.c`, `theme_fonts.c`, `theme_pictures.c`, `theme_motion.c` (`c00412de`, `acd94121`, `70e73064`), `netupdate.c`'s themes fetch (`TH_ROW`) | NOT PORTED. The M1's Appearance lists Minimal and Modern (`THEME_ROWS` 2) and builds no picker rows for card themes |
| First-run Setup and System settings' Tips row | 2.0.0 | `setup.c` (`3461f616`, `ebe22bb3`, `f8f22961`, `44732387`), `settings.c` `tips_click`, `system.c` `shutdown_asked` | NOT PORTED. Its screens are the Q2's settings pages; `tips_click` and the Tips row are under `#if !M1PLUS` |
| About's Credits row | 2.0.0 | `settings.c` `about_credits` (`6227d1fd`) | NOT PORTED; the M1's About is V2.3's page, and the row is in a Q2-only branch |
| Startup Screen: a GIF from the card's `bootanimations` at power-on | 2.0.0 | `startup_pick.c`, `BOOT_GIF` in `BOOT_HOOK` (`b340ee18`, `b2df9909`, `13c75a8f`), Display's Startup Screen row | NOT PORTED; the M1's Appearance has no Startup Screen row, and its boot hook plays no GIF |
| Keyboard rework: bigger keys, one case key, and Japanese kana pages | 2.0.0 | `english_ui`'s T9 pages (`d8cff54f`, `41dc66f4`), `KANA_UI`, `language.c` | NOT PORTED. The M1 keeps V2.3's two T9 keyboards as before (`m1plus.py` `m1_english_ui`, `M1_KEYS`) |
| Card apps as Now Playing's source, and their station lists | 2.0.0 | `source.c`, `station.c` (`6dbe8336`, `da249e55`, `b02828e6`), caps words `source` and `covers` | Source Now Playing and scrub are shared as of 2.0.3-m1.1. The M1 advertises `source nowplaying`; station-list and Cover Flow capabilities are still on the Q2 |
| Smart Wi-Fi's `wifiplay=1` and `wifi_hold=1` for card apps | 2.0.0 | `smart_wifi.c`, caps words `wifiplay` and `wifihold` (`5aff2e2a`, `914bd63b`, `4e979bd3`) | NOT PORTED; Smart Wi-Fi is unported on the M1 (`m1plus_smart_wifi.c`) |
| Card apps' lists as Cover Flow | 2.0.0 | `2b7cd0ee` | NOT PORTED; with the card-app caps of release B |
| Centred Now Playing filling the screen, on its cover's colour | 2.0.0 | `np_centred.c` (`0692b462`, `4e917d4b`), `NP_CENT_*` | NOT PORTED; the M1's Now Playing is its own page (`m1plus_np_view.c`), and the `NP_CENT_*` names are Q2-only |
| Now Playing's Centred 1.x layout | 2.0.3 | `np_pages`' `playing_page_original` (`8a4f0b06`) | In progress: `m1plus_ipod.playing_stock(original=True)` builds the M1's page, V2.3's Now Playing in its own places; device check pending |
| Shortcut: the Sleep Timer, and Playlists first | 2.0.0 | `SHORTCUT_SLEEP` (`429a9295`), `a465f1c1` | NOT PORTED; the M1's Shortcut picker has no Sleep Timer row (`shortcut_pick.c`'s `#if !M1PLUS`) and defaults to Playlists. A saved Games shortcut still resolves to Favourites (`theme_engine.c`). |
| Bluetooth's Auto Reconnect row | 2.0.0 | `POD_BT_AUTO`, `BTAUTO`, `headset_bt_autolink` (`8d1e461f`) | NOT PORTED: the M1 stores `BTAUTO` and its headset code reads it, but the Bluetooth page adds no row on the M1 (`ours = M1PLUS ? 2 : 4`) |
| Date & Time's 24-Hour row and the lock clock following it | 2.0.0 | `systemset_datetime_page_init`, `LOCK_CLOCK_FORMAT` (`295a38e1`) | Native: V2.3's Date & Time has its own 24-hour row (`TIME24H`), and the M1 keeps its 12-hour lock clock pair (`m1plus.py` `LOCK_CLOCK_12H`) |
| Auto-shutdown's 15 min to 1 h times | 2.0.0 | `setsavepower_time`, `SHUTDOWN_*` (`cba09d3d`) | NOT PORTED; V2.3's Standby rows and config read are not pinned |
| Go to Artist and Artist info by album artist | 2.0.0 | `MORE_ARTIST_ROW` (`9b71dbfc`) | NOT PORTED; V2.3's ⋯ page row is not pinned |
| Stock's file commands taking any name: lyrics, playlists, CUE sheets, covers | 2.0.0 | `toolsParseM3u8Format`, `toolsLoadDirectory`, `COPY_CALLS` (`ae7c1e2a`) | NOT PORTED; V2.3's sites are not pinned |
| Very large pictures made by ffmpeg, not stock's decoders | 2.0.0 | `png_thumb`, `jpeg_thumb`, `toolsGetPictureInfo`, `toolsGetTidalPictureInfo` (`a98e3a2c`, `e3205bf6`, `fa398930`, `125921c1`) | NOT PORTED; V2.1 has no `png_thumb` or `jpeg_thumb` symbol, and its thumbnailers are not pinned |
| AirPlay covers only by the receiver's own names | 2.0.0 | `airplaySetArtcoverInfo` (`fb70d09e`) | Planned for the next port round. V2.3 exports `airplaySetArtcoverInfo`, and the port still needs its hook and tests. |
| A Tidal URL too long for the player passed over | 2.0.0 | `TIDAL_URL_COPY` (`aa1875a9`) | NOT PORTED; V2.3's URL worker (`get_tidal_trackurl`) is another |
| Stock's AT command poll on a USB serial adapter held | 2.0.0 | `HOST_UART` (`384c0650`) | Native: V2.3 has no such poll (no `ttyUSB0`) |
| EQ: Export to SD /EQ | 2.0.0 | `peq_ui.c` (`0605570d`) | In the shared M1 EQ page. Device check pending. |
| Ratings and favourites carried on the card between Q2s | 2.0.0 | `ratings.c` (`8695ad7f`, `bb5bd8a7`) | In the shared M1 build. Device check pending. |
| A shuffle counting 1, 2, 3, View Queue in play order, Save Queue as Playlist, Favourites repaired after an update, Cover Flow's Favourites card | 2.0.0 | `b2cfbac9`, `upnext.c`, `queue_menu.c`, `coverflow.c` | In the shared M1 build. Device check pending. |
| Wi-Fi transfer: no framing, and no `update.tar` to the card's top | 2.0.0 | `WEB`'s frame guard (`3bab9b3b`), `assets/web/q2cgi` (`423657ba`) | The M1 takes the shared `WEB` and `q2cgi` changes, its `q2cgi`'s guard on `update.bin` and `update.bin.part` (`Q2CGI_FIRMWARE`). Device check pending. |
| Photos and Internet Radio removed from the firmware | 2.0.0 | `photos.c`, `radio.c` deleted | Followed: the M1's Library, Streaming page, Configuration and touch hold drop them too |
| A genre's albums before its songs | 2.0.4 | `GENRE_ALBUMS` (`59f76983`) | NOT PORTED. V2.3's genre album navigation is unmapped. |
| Stock library scan delays skipped | 2.0.4 | `SCAN_SLEEPS` (`4c542d55`) | NOT PORTED. V2.3's library scan sleep sites are unmapped. |
| Stock library quoting streamlined | 2.0.4 | `toolsReplceQuote`, `QUOTE_SIZES` (`db5e1bf5`) | NOT PORTED. V2.3's quote-helper callers and buffer sizes are unmapped. |
| Redundant tag text conversions skipped | 2.0.4 | `toolsFixId3ErrorCode` (`5f50eb10`) | NOT PORTED. V2.3 keeps its stock tag text decoding and its stock call site with the existing GBK test. |
| Player preferences backed up, settings import and export | 2.0.4 | `systemset_reset_page_init` (`529233bf`) | NOT PORTED. V2.3 keeps its stock reset actions. |
| CS43131 NOS emulation and the DAC filter driver | 2.0.4 | `41a6aacc` | NOT PORTED. The M1 keeps its existing EQ filter; the Q2 driver patch needs separate V2.3 work. |
| Wheel and screen releases kept apart, the two-input touchscreen filter | 2.0.4 | `de4f730a` | NOT PORTED. The M1 keeps its touch pipeline and V2.3's key release filter path. |
| Battery voltage recorded on drops | 2.0.4 | `8e508fc5`, `3ef8db1f` | NOT PORTED. The sample needs V2.3's battery path and unit. |
| Settable Light Mode and Night Shift Auto times, and the new picker pages | 2.0.4 | `23d7a53e`, `88bd75f7`, `ee369de9` | NOT PORTED. The M1 keeps its native Light Mode, Accent cycle and Night Shift rows. |
| Recently Added albums and Tidal's sort order | 2.0.4 | `9cb9f6be` | NOT PORTED. The M1 keeps its recent-song lists and stock Tidal browsing. |
| AirPods listening mode and battery levels | 2.0.4 | `18f742e3`, `5d71b23e` | NOT PORTED. Needs separate V2.3 UI work. |
| Card theme marks, cover mask and overlay, cover spin, a custom CJK font, and card app covers and options | 2.0.4 | `05424ffb`, `170b6570`, `21379246`, `9160b419`, `ab1f04ad`, `3b28f3e6` | NOT PORTED. The M1 doesn't advertise `covers`, `cjkcustom`, `coverat` or `options` until each is checked on V2.3; its existing capabilities stay. |
| Shuffle pool fill in one pass | 2.0.5 | `SHUFFLE_FILL` (`a93c8864`) | NOT PORTED. V2.3's shuffle pool fill is unmapped. |
| V1.39 song, queue and cover row copies cut | 2.0.5 | `QUEUE_ROWS`, `DEQUE_STRINGS` (`5228ed5a`), `ROW_STRINGS` (`a52b6645`), `COVER_ROWS` (`0e387219`) | NOT PORTED. They patch V1.39's copy sites, and V2.3's are unmapped. |
| Song Options from Now Playing's ⋯ | 2.0.5 | `65f2f878` | NOT PORTED. V2.3's ⋯ page keeps its stock rows. |
| Go to Artist kept in the hold menu for local playback | 2.0.5 | `53767e9d` | NOT PORTED. The M1's hold menu keeps its own rows. |
| Night Listening | 2.0.6 | `10e3b32f`, `010b50a1` | NOT PORTED. It is an hciplayer filter, and the M1's player stays off the Q2's DSP chain, as Crossfeed does. |
| Reduce Motion | 2.0.6 | `58e98458`, `SLIDE_START` | NOT PORTED. The M1's Appearance has no row, and V2.3's carousel and page glides (`slide_menu_scroll_to`) are unmapped. |
| Pinned App on Home | 2.0.6 | `2d27838b` | NOT PORTED. The row stays in Home's list for the restack and is hidden (`pinned_shown`); the M1 has no pinned picker. Seen on V0DKm (Dec 21): Home shows no Pinned App row. |
| Q2 Pod's boot logo | 0.9.9 | `assets/boot-logo.jpg`, `tools/m1plus.py` `build` | NOT PORTED. The Q2 Pod logo is 320x375 and the M1's splash 320x480, so an M1 build without `--logo` keeps V2.3's stock splash. A card logo (`.q2/boot/boot-logo.jpg`, 320x480, `system.c` `logo_sync`) still replaces it but is unchecked on the device. Seen on V0DKm (Dec 21): the stock splash at power-on. |
| Custom accent editor and per-theme accent memory | 2.0.6 | `fc0bb3e7`, `992c3732` | NOT PORTED. The M1 keeps its accent cycle. |
| Full Charge Once | 2.0.6 | `be617113` | NOT PORTED. The M1 has no Charge Limit. |
| Private Session | 2.0.6 | `f6163aca` | NOT PORTED. The row goes with scrobbling's Q2 page. |
| Screen dim before off | 2.0.6 | `0a87610b` | NOT PORTED. V2.3's backlight timer (`g_backlight_time`) is unmapped. |
| Hide Track Info for Bluetooth | 2.0.6 | `cb2adf3b`, `BT_TRACK` | NOT PORTED. V2.3 keeps stock Bluetooth metadata. |
| Ask before a phone interrupts | 2.0.6 | `2c71ab69`, `BT_RECEIVE_OPEN` | NOT PORTED. It goes with Receive Audio (`BT_SERVICE`), unported. |
| Save at the last battery warning | 2.0.6 | `053715e2`, `LOW_BATTERY` | NOT PORTED. V2.3's `check_lowbattery_state` site is unmapped. |
| Both ends of long titles | 2.0.6 | `8cbdf909`, `HSCROLL_DRAW` | NOT PORTED. V2.3's `hscroll_label` draw calls are unmapped. |
| Paused seek target kept on the bar | 2.0.6 | `ddaea2ff` | NOT PORTED. V2.3's page resume timer is unmapped. |
| Search rows' labels detached | 2.0.6 | `ded0cd67` | NOT PORTED. V2.3's `widget_vtable_on_detach_parent` is not pinned. |
| Favourites in the Library | 2.0.6 | `4e772ff3` | NOT PORTED. The M1's Library keeps V2.3's rows. |
| V1.39 sort, scan and queue speedups | 2.0.6 | `4207194f`, `3ee4aaf6`, `1cb16e3e` and others | NOT PORTED. They patch V1.39's library code; V2.3's is unmapped. |
| Shortcut Gesture (Centre + Return) | 2.0.7 | `d23777cd`, `7127e494`, `centre_return.c` | NOT PORTED. The gesture reads the Q2's wheel and button gate (`pair_input`), which the M1 doesn't run, so Controls has no row. |
| Bluetooth Options page, with devices first | 2.0.7 | `2ce7afb6`, `btmenu_setting_row_build` | NOT PORTED. The M1 keeps V2.3's Bluetooth page with Q2 Pod's three rows (`m1plus_nav_btrows.c`). |
| Pairing prompts closed when the pairing ends | 2.0.7 | `6e8c2165`, `15084d6f`, `BT_PROMPT`, `BT_PAIR_CODE` | NOT PORTED. V2.3 keeps stock pairing; its prompt sites are not pinned. |
| Song, length and playback clock on car displays | 2.0.7 | `2283d5c6`, `da41de01`, `patch_avrcp` | NOT PORTED. It patches V1.39's bluetoothd; V2.3's is another binary. |
| Appearance on System, and grouped Playback pages | 2.0.7 | `a854e1d3` | NOT PORTED. Appearance stays on the M1's Display page and Playback stays one list. Home Screen (Layout, Shortcut, Show Folder, Show Streaming) and Show in Library (Apps, Games, App Store) are followed there; the Status Bar, Battery & Charging and Tags & Sorting pages are not. |
| Now Playing's Show Status Bar, Fade Buttons and Coloured Background | 2.0.7 | `774da08e` | NOT PORTED. The M1 keeps one Now Playing row: Left, Centred and Centred 1.x. |
| Backup & Reset's name | 2.0.7 | `a854e1d3`, `systemset_reset_page_init` | NOT PORTED. The settings backup is unported, so the row stays Reset Settings. |
| Card themes' page dots, later pages, layout lock and `switch stock` | 2.0.7 | `f05286ad`, `4aed860a` | NOT PORTED. Card themes are unported. |
| The filter restored after a failed NOS switch | 2.0.7 | `3fae648d`, `dac_filter.S` | NOT PORTED. It drives the Q2's DACs. |
| V1.39 kana, pinyin, listing and row-copy speedups | 2.0.7 | `a2b88d64`, `122583bd`, `52e69400`, `999fa134` and others, `tools_fix_kana_combining_marks` | NOT PORTED. They patch V1.39's library code; V2.3's is unmapped. |
| HiFi Music, V2.1's own store, off the Streaming page | V2.3 | none: upstream has no HiFi Music row, and V2.3's Home drops it (`HOMEMENU` starts at 1) | Followed: the Streaming page has no HiFi Music row, and its login's Back word (`LOGIN_BACK`) and store pages' contexts go. Its pages' English and the `login.conf` mode (`app_user.c`) stay |
| V2.3's playlist sort: Alphabetical, or Time added newest first | V2.3 | none: upstream has no sort dialog | Held at V2.1's stored order, which Edit Playlist's Move Up/Down keeps: no row opens `playlist_sort_dialog`, its key (`PLAYLISTSORTSELECT`) is never written, and `PLAYLIST_ORDER` gives a playlist's songs and its resume `getMusicByPlayList`'s select and no alphabet sort |

Ported in the 1.8.9 round and passed on the device ([progress section 112](m1plus-progress.md#112-device-pass-v09dm-and-its-fixes-dec-2)):
the extra time zones, SyncLink's keys past the Buttons lock, Play/Pause's hold at 700 ms, Simple EQ's Presets button, Enlarged
art's reset default, `LOG_HOOK`'s 8 MB tmpfs, Folder's roots without OTG, the Wi-Fi transfer page, Set Time Manually with the knob,
Night Shift, the Shortcut cycle and None, the scrolling labels' holds, the themes' slide motion, USB Storage's eject, the TF card
toast after Standby, Scan Folders' ticks, a modal dialog's late close, Shut Down? below Quick Settings, Position Bar, Hide
Streaming and Hide Folder, the USB screen without the clock, Crossfade turning Gapless on at boot, the Library's two icons and
About's Wi-Fi MAC tap.

Ported in round 2 and passed on the device ([progress section 91](m1plus-progress.md#91-unported-round-2-nov-15)):
the player's 1.6.5 to 1.6.7 fixes (stop, preload, seek, DSD/ISO probes, forced end, the DAC release wait), the MP3
and lossy gapless trims (`mp3_gapless.c`, `lavf_gapless.c`), the command-driven player waits (`PAUSE_WAIT`,
`IDLE_WAIT`, `CMD_DONE`; demo's paced scheduling, `MAINSCHEDULING_CALL`, stays V2.1's by the user's decision), the
press and natural-change timing with Previous's restart ask, a USB DAC across a gapless change (`ao_init`,
`USB_BUFFER`), the Bluetooth resampler's carry (`rs_open`), and the watchdog on release builds with Add to Playlist's
long count.

Ported in round 1 and passed on the device ([progress section 90](m1plus-progress.md#90-unported-round-1-nov-14)):
playlist allocation and deletion, an .lrc's UTF-8 test, the stale press backstop (`stale_heal`; `stale_note`,
`LOOP_PRESSED`, `QUEUE_LEAF` and `WHEEL_LOG_HOOK` stay the Q2's), long multi-value genres, and the player's
`MEDIA_INFO_NULL` and `FLAC_META_EOF`.

Ported and passed on the device earlier:
- The iPod UI: ipod-ui Phases 1 to 5, first released in 1.7.0-m1.1
  ([progress section 89](m1plus-progress.md#89-phase-6-170-m11-the-ipod-uis-first-release-nov-14)). The looks
  left open are in [m1plus-ipod-ui.md](m1plus-ipod-ui.md)'s Aesthetics queue.
- Display's sub-pages (Appearance, Coverflow and Controls): ipod-ui 4.3
  ([progress section 66](m1plus-progress.md#66-phase-43-the-settings-pages-nov-6)), then 4.5 and 4.6.
- View Queue off Shuffle opens V2.1's queue (`dialog/playqueue_dialog`), which fixed G1
  ([progress section 84](m1plus-progress.md#84-v064ms-device-pass-fixes-nov-12)).
- Quick Settings' brightness through a swipe up (`g_dropdown_menu_state`, `quick_stuck`): ipod-ui 4.7
  ([progress section 82](m1plus-progress.md#82-phase-47-quick-settings-the-confirm-dialog-and-add-to-playlist-nov-12)).
- A playlist row's hold menu (`QM_PLAYLIST`): ipod-ui 4.4, dev 57
  ([progress section 68](m1plus-progress.md#68-phase-44-compact-library-holds-and-search-nov-7)).

Era, Western tag/CUE text, hidden-folder exclusions, Streaming Configuration, user-space idle
changes and lyrics passed the combined device checks in [progress section 50](m1plus-progress.md#50-five-feature-batch-on-150-oct-28).
The [validation record](m1plus-validation-1.5.0.md) retains limits of the hardware pass, including
album-worker cancellation and USB-storage shutdown covered in emulation, and the live Tidal exception.

## Known issues on the M1

Found on the device and not fixed yet. Each goes to a fix round of its own:
- **G2. Now Playing shows a refused track.** After the player refuses a file (the oversized copy in
  section 54), Now Playing's position and the album list's highlight move to it while the previous
  track keeps playing. Cosmetic.
- **G4. Play Next leaks the preload it replaces.** A Play Next while the next track is already preloaded plays the
  edited-in song, as it should, but `hciplayer` keeps the abandoned preload's file open for good, and its memory
  grows (13.2 to 14.9 MB after two). A plain new pick closes a preload. Found in round 2's pass
  ([progress section 91](m1plus-progress.md#91-unported-round-2-nov-15)).
- **G5. View Queue's playing row restarts the song.** Now Playing's queue ("List Play"), a tap on the playing row:
  the PCM reopens at 00:00 and the dialog stays on top, where 1.6.7 keeps it playing (`VIEW_QUEUE_RET`'s branch in
  `ringnav_start_queue` doesn't take). Round 2's pass.
- **G6. Paused, the player's command thread wakes about 20 times a second.** Round 2 brought the main thread from
  20 to 1 a second, but the command thread rose from 11 to 18 (jack) or 21 (USB), in step with demo's 20/s polls.
  Stopped, the whole player wakes 3 times a second. Round 2's pass.
- **Known gap: a DSDIFF at a rate V2.1 doesn't take, next.** On V2.1 the probe list reaches lavf, whose decoder
  stores the stop (`0x5084a0`), so in the emulator the song before it is cut about 5 s short (`natural.py`'s
  `rate_dff`, the user's decision Nov 15: no M1-only cover). On the device (FS 44100) the song played whole.

G3 (a natural change onto a FLAC cut after STREAMINFO stalled) is fixed: `EXIT_HOLD`, round 2; skipped in 0.37 s on
the device.

## Ported, not yet checked on the device

These are on the M1 and pass the suites, but the passes so far had nothing to check them on:
- **CD Ripper's pages with Knob: Navigation** (`cdripper_page`, `searchcdripper_page`, `e47f232`): no
  CD drive at hand.
- **A card app ending before USB storage takes the card** (`usbmode_page_init`, `5efb249`).
- **Ogg and Opus covers, a CUE track's file tags, WebP art and a folder rescan's refreshed tags**
  (`GRID_COVER`, `PLAYER_COVER`, `ID3_PATH`, `SCAN_REFRESH`): the card has none of these files.

## Test cases that need V1.32 code

These features run on the M1, but a few of their suite cases can't run there:
- Folder Root's open and Back, and Go to Folder's, through stock `folder_back`. V2.1 keeps one history
  stack, `yoffset_rowsave` and `m3ufile_path`, where the cases read V1.32's history globals.
- Shuffle Songs being one-shot. V2.1 has no `config_playmode` symbol to stand for the user's mode
  choice.

## Notes

### Now Playing's owners and pages

`compact_now_playing` opens the page of `media_owner()` (progress 72), with these left as they are:
- **A video (owner 4) keeps the local path.** It has no Now Playing of its own to open, so Hold Return and Home's row open `playing_page` as before.
- **Hold Return again, to go back,** is reachable on a device only from Radio's page, by the held chevron. The chevron is hidden on the local and Spotify pages, and Previous's hold skips both. The suite checks those two by a direct call.
- **Spotify's page has no heart, More, lyrics, info, visualizer or big cover,** and its Mode icon is static: neither backend's contract carries them (progress 71).
- **The Theme's glyph and bold title do nothing on the M1.** It has no on-page `img_playstate` and no bold font (`BOLD_RANGES` is empty), so `np_view_theme` reaches only the album.
- **V2.1's VOLUME page closes 3 s after it opens,** with no check of what is happening on it. That's stock's timer (`0x47e458`, in `dialog_volume_dialog_init`). Cancelling it in `vol_paint`'s page 2 branch would keep the page open, if that is ever wanted.

### Games

The built-in games were Q2 only from Phase 4.8 of the iPod UI port
([m1plus-ipod-ui.md](m1plus-ipod-ui.md), progress 85 and the roadmap's
[Q2-only list](m1plus-roadmap.md#already-q2-only-by-design)). Upstream 1.9.7 removes them
(`b21be27f`). The Library and Home Shortcut can open the card-only Games chooser on Q2.
The M1 shows Games in Library when the card has a game and lists games by name in the Shortcut picker.
Full-screen apps use the V2.1 touch and key protocol documented in [Card apps](internals.md#card-apps).
The published [Arcade](https://github.com/lampsonlnguyen/q2-arcade) app requires the Q2's framebuffer
and key mapping. Its M1 compatibility needs changes in the app.

### The extra time zones

The M1 takes upstream's 43 time zones (`TIMEZONES`; 45 rows with Automatic and the caption). V2.1's `select_timezone`
(`0x4d7424`) and its row layout (`timezone_listitem_layout`, `0x4a2c28`) are hooked to `ringnav_timezone` and
`ringnav_timezone_row`, so each saved index sets its TZ and each row shows the offset in effect now, sorted west to east
(`TIMEZONE_ORDER`, 1.5.0). The layout copies its 27-entry label table (`0x980ea0`) onto its stack (108 bytes, under another
buffer), so the table can't grow: its label read (`0x4a2ca4` to `0x4a2cac`) becomes a `jal` to `m1_timezone_label`, which
returns the payload's label.

The counts take all 43 (`CALL_SITES` `TIMEZONES`):
- the page builder's `li` (`0x4a2ecc`), 45;
- the click's `sltiu` (`0x4a3064`), 46;
- `config_init`'s `sltiu` (`0x4e6a68`), 43;
- `select_timezone`'s own (`0x4d7460`), which the hook covers.

`set_systime` (`0x4d80a8`) and `networktime_adjust_thd` (`0x4d9cc0`) each have a `sltiu 28`, which are struct copies, not
zone counts, so they stay. V2.1's zone rows start at row 2 (Automatic, then the caption) and hold their own label and
tick (`TZ_ROW`). V2.1's 27 zones are upstream's first 27, so a saved zone keeps its meaning.

### Network Update

Ported (§132). System Update → Network update fetches the latest release of this fork
(`Q2POD_REPO`, `M1_REPO` in `tools/m1plus.py`), whose one asset is `update.bin`
([releasing](m1plus-releasing.md)), to `/mnt/mmc/update.bin.part`. It checks the size and SHA-256 GitHub
records, renames it to `update.bin` and calls `fwupdate_tf`. `NU_ASSET`, `NU_FILE` and `NU_ROOM` are model
macros (`m1plus_offsets.inc`; the Q2's in `m1plus_q2.inc`). Releases up to 1.9.9-m1.1 carry only a zip, so
Network update says "No update for this build" for them.

- **The page.** V2.3's System Update is its asset's `fwupdate_scrollview`, two list items, `listitem_sd` and
  `listitem_online`, with no row builder. Its init (`0x4a7e70`) visits them (`0x4a7680`) and binds each click
  by name: `listitem_sd` to the TF card update (`fwupdate_tf`, `0x4a7bc0`, in `M1PLUS_PRIVATE_FUNCTIONS`),
  `listitem_online` to Shanling's server (`FWUPDATE_ONLINE`, `0x4a7840`). `ringnav_fwupdate` takes that click
  off (`FWUPDATE_TAKE`, `widget_off_by_func`) and binds Network update's own.
- **`fwupdate_tf`** asks first (`msg_confirmupdate`), then `check_updatefw_exist` (`0x4d9474`: the battery
  unless on USB, the card, `update.bin`, room) and opens `cardupdate_dialog`, whose thread (`0x471680`) runs
  `update_firmware`. It reads neither argument.
- **Room.** `update_firmware` unpacks `update.bin` beside itself, as the Q2's does, and `check_updatefw_exist`
  refuses under 0.1 GB free with `update.bin` in place. `NU_ROOM(size)` is the file plus the larger of the
  file and 40 MB, so with `SH_RESERVE`'s 64 MB stock keeps its 0.1 GB.
- **The tag.** A release build's `Q2POD_TAG` is its name, `<VERSION>-m1.<n>`, so Network update says a tag
  that isn't newer is installed and the Home notice runs; any other build's is "", which takes any tag and
  has no notice. V2.3's updater has no order of its own: it flashes any tag but the installed one
  ([m1plus.md](m1plus.md#checksum--verification-mechanism)).
- **SHA-256.** V2.3's AWTK has no `tk_sha256_*`, so `patch/m1plus_sha256.c` gives them, with stock V1.36's
  signatures (`M1PLUS_SHIMS`). Network update and the App Store's zip check both use them.

### Battery fixes

- **Tidal's stream thread parked.** V2.1 instead creates an on-demand URL worker, at
  `0x51dd38`, from `get_tidal_trackurl` (`0x513ed8`). It has no boot worker polling a start
  flag, nor Baidu Pan. The native lifecycle stays and is executed in emulation with mocked
  network/thread endpoints. Live Tidal start/change/stop still needs a signed-in account.

### FLAC fast paths

1.5.0 patches the Q2's `hciplayer` FLAC decoder (frame sync, LPC and output, on by default) through
`tools/flac.py`. V2.1's `hciplayer` is another build: `PLAYER_PROFILE` takes none of its words, and its
decoder's routines are to be found by the same callers. The port starts with a measurement: profile V2.1's
decoder on the device, and port only if the gain is like the Q2's (the user's choice, Nov 14). The user closed it in the
large-items round (Dec 6, [progress 118](m1plus-progress.md#118-the-large-items-round-u16-u26-u36-u41-dec-6)): skipped
entirely, with no measurement.

### Videos in Folder view

1.5.0's Library Videos row opens Folder view, where `folder_click` (V1.32's `0x521bc4`) plays a video
row in q2video. 1.9.0 deletes `books.c` and the video player (`535b6d10`, `db445835`): Books and Videos are card apps now,
and q2video plays only Internet Radio and Spotify's sink. The M1's Library follows (`38529771`): no Books row, no Videos row and
its 1.4.5 list (`videos_open`), and no `LOAD_DIRECTORY_RET`, `video_touch` or video overlay and sound. A card's Books and Videos
folders add no row. Library → Apps opens the shared card-app list. The published Books and Videos binaries load their dependencies from the V2.1 userland. Their full-screen code requires a 320×375 framebuffer. V2.1 uses 320×480. The display and controls belong in the [Books](https://github.com/lampsonlnguyen/q2-books/releases/tag/v2.1.6) and [Videos](https://github.com/DiamondBond/q2-videos/releases/tag/v1.0.4) apps.

### A reboot keeping the place

Restart and the firmware update's dialog save the queue first, as power-off does. V2.1's
`device_reboot` is `0x4e78c8`; V2.1 has no `dialog_checkfw_dialog_init` by name, and its updates come
from the card.
On `V054m` a flash and a shell `reboot` both came back to `memoryfile`'s last power-off (progress §72).
Centre's long press offers only Shutdown, and `device_reboot`'s one direct caller is `on_wm_idle_status`, so the
M1 shows no Restart to hook there.
Ported in round 1 (progress 90): `device_reboot` (`0x4e78c8`) and the card update's dialog
(`dialog_cardupdate_dialog_init`, `0x471b88`) save the queue and end the session cleanly. The update path first
runs on the flash after `V06Mm`; the row leaves once that flash keeps the place with no crash log.

### SyncLink's keys

Eddict Player's play/pause and track keys pass the Buttons lock with the screen off. V2.1 posts them as stock does:
`on_wm_idle_status` sends 213, 214 and 215 as a press and a release through `main_loop_post_key_event` (`0x697f9c`), and
`on_wm_keyup_fun` drops them dark, locked, in a mode other than 1 (`0x4cdce4`). The poster is hooked with upstream's
`ringnav_post_key`, and the M1's `ringnav_input` clears `keylock_flag` around a matching event's dispatch, then restores it.

### A card app's own icon

A card app shipping `icon.png` or `icon-40.png` shows it on its Streaming row (#88). The M1's Q2 Pod page rows take
`addon_icon`: the 40 px `icon-40.png` drawn 1:1, else `icon.png` scaled down to the row's 40 px box, else the shared
`stream_app`. The Library's Apps rows have no icons, as upstream's.

### Play/Pause's hold

1.4.5 moves Play/Pause's and Return's long press to 700 ms (`HOLD_KEYS`, in V1.32's `input_device_status`). V2.1's AWTK keeps
one key-long timer for all held keys (`0x6a8aa0`), which fires a press held 1000 ms. The M1 looks every 50 ms, and the press's
time test becomes `ringnav_hold_wait` (`m1plus_nav_back.c`): Play/Pause, and Previous where it is Return, fire after
`KEY_HOLD_MS` (700 ms), every other key after 1000 ms (Previous on Now Playing included), and Power still once a second. The
hold menu also opens with a touch long-press, unchanged.

### Stock's Chinese UI text

1.4.5's `english_ui` gives every Chinese text in stock's UI assets in English, and relabels About's
`system_prove`. The M1's pipeline takes neither: V2.1's assets are to be checked for Chinese text
first. The large-items round ported it (progress 118): V2.1 had about 65 untranslated texts, with T9 keys and labels of its own.
34 pages go through `english_ui`, the two T9 keyboards take 1.9.1's key renames, and `relabel` runs over V2.1's `en_US.bin`
(Power, Certification). 1.9.2's `language_keyboard` looks up the page "panel", which V2.1 names `kb_t9cn`: an M1 lookup is
needed at the sync that reaches it.

### q2remote's demo log

`LOG_HOOK` sends demo's output to `/tmp/q2-demo.log` on `--dev` builds, in its own 8 MB tmpfs (1.8.9), which `q2remote.py log`
reads. V2.1's `S90play` demo loop matches the hook's text, so `--dev` M1 builds take it as the Q2's do; `hciplayer` still logs
through its wrapper. Release builds keep `q2-demo.err`.

### An artist's albums tab

V2.1 has no `toolsQueryContentDbTable`, and needs none: `getAlbumByAlbumArtist` (`0x4eb724`) runs its query through
`toolsQueryDbTable`'s `jalr` (`0x4eb7ec`), which `ringnav_library_query` already rewrites, so 1.2.9's rewrite is native on the
M1 (pinned in `test/m1plus/build.py`).

### Folder's roots without OTG

Without a drive, the Q2 lists the card alone. V2.1's `load_rootfolder` (`0x4dbd88`) lists SD, OTG (`/mnt/usb`) and CD Library
(`/mnt/mmc/Ripper`) whatever is plugged in, so the M1 hooks it (`ringnav_folder_top`, `m1plus_nav_folder.c`): with no drive
(`g_otg_status`) the OTG row's bytes swap with CD Library's and the last row is erased. CD Library stays.

### The Wi-Fi transfer page

The M1 takes the Q2's page: V2.1's `/usr/share/web` files patched with `WEB`'s table (English, folder uploads), titled
"Shanling M1 Plus".

1.8.1's `q2cgi` replaces the five stock CGIs (`usr/share/web/cgi-bin/{create,delete,list,download,upload}.cgi`),
which build shell commands from the request and pass a name with `$(...)` or a backtick to `system()` as root.
V2.1 shipped the same five, so the M1 had the same hole while Wi-Fi transfer ran; its `build()` now swaps all five.
2.0.0's `firmware()` guard refuses uploads over the card's `update.tar` and `update.tar.part`; the M1's `q2cgi`
names `update.bin` and `update.bin.part` instead (`m1_q2cgi`, `Q2CGI_FIRMWARE`).

### The rip-complete toast

V2.1's `rippercompleted_dialog` used the same black-box art as the toast (`confirminfo_bg`), so in Light Mode its flipped
text could sit dark on black, as the toast's did before progress §83. Its tree differs from `msginfo_dialog`'s (an OK button
over the art, the art in one state), so `msginfo_dialog`'s rewrite didn't apply. A `REWRITES` entry
(`tools/m1plus_ipod.py`) now draws the box in styles (black, V2.1's `#666666` edge and its corners) and keeps the OK button,
size and place. It shows only after a CD rip.

### Set Time Manually

V2.1's `datetime_page` has two text-selector views in a `slide_view`; it isn't the Q2's `manualtime_page`. In Knob: Volume
the knob turns the volume there. In Knob: Navigation the setting editors take it as upstream's do `manualtime_page`
(`m1plus_nav_settime.c`): the knob turns the outlined field, Centre moves to the next, and on the day presses Return, which
sets the clock. Its row is greyed while Automatic Time Set is on, so a device check needs that setting off.

### Tidal

On the M1, `tidal_start` passes no song id, because neither of V2.1's two callers (`0x50142c`,
`0x51e260`) keeps one. So Tidal streams uncached, and there is no Downloads row. V2.1's
`get_tidal_trackurl` (`0x513ed8`) hands its URL thread (`0x51dd38`) the queue row, so the id is to
be found there. The store pages' knob rows are in (`m1plus_contexts.inc`), unchecked without an account.

1.5.0 loads Tidal's playlists, albums and favourite tracks past stock's first 50: the three list
threads run once a page and the hooks set the page's flag after the last. V2.1's playlist and album pages wait for
`tidaldetail_thread_run`, so the two threads' done stores (`0x518590`, `0x5194e8`) are nopped (`TIDAL_PAGE_DONE`). The
favourite-tracks thread has no flag: My Collection parses once `pthread_kill` says the thread has ended (`0x4c99f8`), so the
hook's last page is the thread's end. Unchecked on a device (no Tidal account).

Nothing in the M1's hardware blocks the cache or Downloads. The way in:
1. Read both callers and the URL thread for where the id is and how long it stays valid.
2. Find the id's offset in V2.1's queue row for `REC_TIDAL_ID`.
3. Size the cache by Streaming's Configuration, whose cache size caps `trim`. It is already on the M1
   ([progress section 50](m1plus-progress.md#50-five-feature-batch-on-150-oct-28)).
4. Put the Downloads row on the Q2 Pod page, as V2.1 has no Streaming page.

Steps 1 and 2 can be done from the code. The device check needs a signed-in Tidal account.

### Coverflow flick gestures

The large-items round ported it (progress 118): the M1 takes upstream's continuous drag, velocity, rubber band and
catch-a-glide handler for the covers (`CF_DRAG_PX` 100, the M1's `CF_STRIDE`), and 1.9.0's position bar scrub; the photo viewer
keeps `slide_swipe`. The shared wheel animator uses V2.1's easing callback field at `0x44`, pinned in the build audit, and
`EASE_CUBIC_OUT` is pinned against `easing_get`. Tunables other than `CF_DRAG_PX` are upstream's until the device says
otherwise. It was unplanned until feedback said the M1's flick felt worse than the Q2's (the user's choice, Nov 14); the user's
Dec 1 answer was to port it.

### Directory markers

The M1 builds upstream's `library_scope.c`, and its `MUSIC_WHERE` carries `LIBRARY_SCOPE_TOKEN`: a `database.ignore` or
`database.unignore` marker hides or restores a folder's songs in the Library, Era and stored library lists after Update Local
Music, beside the M1's spoken-word and hidden-folder filtering. Indexing and explicit playlists continue to use their existing
rules.

### Automatic scrobble uploads

The existing manual upload path remains. `ringnav_sleep` does not call the new `scrobble_auto`
scheduler on M1; `[SCROBBLE] AUTO=1` therefore does not start automatic uploads. Scheduling arithmetic
can be tested without enabling the feature.

### Simple EQ's Presets shortcut

The M1's Simple EQ takes upstream's three buttons (Enabled, Presets and the small R box) at 320 px, from
`m1plus_peq_simple.inc`: 130, 96 and 52 px wide, 12 px in from each side. The wheel's order is tabs, Enabled, Presets, R, then
the three sliders; Presets opens Advanced's Stock presets, and Return or a pick comes back to Simple.

### Card apps' library update

1.5.9's request file (`/tmp/q2-<id>.library`: Update Local Music and the app's own playlist import) is
answered on the Q2 alone: `addon_poll` skips `library_poll` on M1, and the caps the apps read leave out
`library`, so an app doesn't ask. The import reads V1.32's Playlists class (`0xf00b`) and patches
`importPlayList`'s listing call (`M3U_DIR_CALL`). On V2.1 that call is at `0x4efafc` and is ported (progress 90),
listing the whole folder under the watchdog's long count; `library_poll` and the caps stay Q2 only for now.

### Night Shift

1.6.0's Display row warms the screen (`nightshift.c`): while it is on, the screen's lcd `end_frame` is replaced by `night_end`,
which warms the frame's dirty rect in `lcd_mem` (`LCD_OFFLINE_FB`, `LCD_DIRTY`, `LCD_LINE_LENGTH`; `offsets.inc`). V2.1's `lcd_t`
and `lcd_mem_t` are V1.32's, and its 320x480 panel is portrait where the Q2's buffer is 375 x 320, so the M1's rows are 4 x
320 bytes. `night_paint` runs on the M1, the setting is read at boot in V2.1's `config_init` (`m1_gapless_read`), and Display's
row sits on the main page after V2.1's four rows, before Appearance, with Brightness's icon. The tint passed on the
device (§112).

### Enlarged art's reset default

1.5.6's Q2 build changes its default `COVERMODE` from 1 to 0 in the reset config. V2.1's own reset `config.ini` already says
`COVERMODE=0`, so the M1 ships it as stock's (`test/m1plus/build.py` pins it); existing saved settings are unaffected.

### The settings restack

1.6.4 restacks the settings by use. Playback's library rows move to a Library & Folders page (stock's Playback
page opened again, `library_open` and `playset_sub`, keeping its rows 13 and 14). System gets a Controls row, which
opens Display's Controls page; Key Tone, Click With Headphones, Buttons Lock, Wake and Volume Guard move there.
In-Vehicle Mode (`POD_CARMODE`) and Boot to (`boot_row`) move to Power, and Smart Awake to Display's own page.
Stock's System rows stay, hidden. The M1 keeps its pages as they were: `m1plus_nav_display.c`,
`m1plus_nav_sysset.c` (the iPod's order by role) and `m1plus_nav_audioset.c` (V2.1 rebuilds Playback on each
return to the front). V2.1's System rows differ (Double Tap, the rotation, Format card), its Power page has
no icons, and `reorder`'s row ids are V1.32's. The large-items round ported it (progress 118), following upstream's pages by
role (the user, Dec 1), as `sysset_ipod_order` does: Power (V2.1's Idle page, renamed) holds Standby Limit, Charge Limit,
USB DAC Charging, In-Vehicle Mode, Battery History and Boot to, in view. Phase 4.7's Quick Settings, which it waited for, landed (progress 82).

### Classic

1.6.7 has three built-in themes: Minimal, Classic (index 1: 1.6.5's Classic Light, `assets/themes/classic-light`)
and Modern (index 2: 1.6.4's Classic). Classic boots its own geometry sets: `theme_boot` rewrites V1.32's row immediates (`boot_sites`, from
`ipod.json`) where a set differs from SET0, and its asset pages load as the set's own copies. With it come its
bar and battery art (`tools/art.py`), its face (`CLASSIC_LIGHT_RANGES`), Split's pane (`home_pane_read`), Library
on Home (`home_library`, stock's `on_home_music_onclick`), Row Preview, Row Art and a song row's empty artist line
(`SONG_UNKNOWN_CALL`). The M1 builds Minimal and Modern only (`tools/m1plus.py` `m1_themes`, the themes on SET0
alone) with no boot sites, and a stored `THEME` 1 is Modern there, as 1.6.4's Classic was. Porting it needs V2.1's
row immediates for each set, its pages' copies at the M1's sizes, and the pane and Library on Home in portrait.

### Playlists, Podcasts and Audiobooks as Shortcuts

1.6.5 and 1.6.7 add three Shortcuts (stored values 7 to 9): Playlists opens the Library's list, Podcasts and Audiobooks the
card's folders. Since 1.9.4 the Shortcut row opens a picker (`shortcut_pick.c`): on the M1 it lists Favourites, Shuffle, Rated
Albums, Playlists, Artists, Albums, Podcasts, Audiobooks and None, then the card's apps and games.
A stored Games, or no key, reads as Favourites. Card apps and games are chosen by id (`SHORTCUT_APP`),
shown while the card has them. Playlists opens V2.1's `playlist_page`, and Podcasts and Audiobooks open the folder view's entry, as the Library's
rows do. None hides Home's Shortcut row, and Carousel keeps its card.

