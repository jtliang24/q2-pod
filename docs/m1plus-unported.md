# M1 Plus: unported features

The upstream Q2 Pod features still unported or awaiting validation after the 1.5.8 sync (`staging`;
`1.5.8-m1.1` is the last release). Each row has a status:

- **Planned:** to be ported. Most have a known way in on V2.1, or a check to make first.
- **Native; live validation pending:** the firmware already provides the behavior; account-dependent checks remain.
- **In progress:** being ported on a branch, per its plan.
- **Unplanned:** not to be ported for now, for the reason given.

Features left out of the M1 on purpose are listed in
[m1plus-roadmap.md](m1plus-roadmap.md#already-q2-only-by-design) instead.

This doc replaces the roadmap's U4 list. Machines keep two other lists:
- the port report, `test/m1plus/ports.py --unported`;
- `test/m1plus/patch.py`'s `NOT PORTED` lines.

A sync's new rows go here (roadmap U5). A port follows the ground rules: find the feature in V2.1's
code, then pin it in a test. A row is removed once its port has passed on the device, with a pointer
to its [progress](m1plus-progress.md) section.

| Feature | Since | Q2 Pod's pieces | Status |
|---|---|---|---|
| [The extra time zones](#the-extra-time-zones) | 1.2.9 | `select_timezone`; `timezone_row`, `TIMEZONES` (1.5.0) | Planned |
| [Network Update](#network-update) | 1.3.8 | `systemset_fwupdate_page_init`, `netupdate.c`, `fwupdate_tf`; 1.8.4: the update notice on Home (`3b02d942`), SHA-256 checks (`tk_sha256_*`, `M1PLUS_UNRESOLVED`) and resumable downloads (`32160de0`, `ef30467a`, `a8f70d9f`) | Planned; the M1 sets `Q2POD_TAG` "" (only `netupdate.c` reads it), so the notice stays off |
| [Battery: the MQA side chain](#battery-fixes) | 1.2.9 | `MQA_GATE`, `MQA_PROBE` (`tools/peq.py` up to 1.7.6: 1.8.1 dropped them with stock V1.36's MQA) | Planned |
| [Battery: Tidal's stream thread parked](#battery-fixes) | 1.4.5 | `STREAM_POLL_CALLS` and `get_tidal_trackurl` (1.5.0; 1.4.5's `STREAM_POLLS`) | Native; live validation pending |
| [Battery: the kernel modules' idle clocks](#battery-fixes) | 1.5.0 | `tools/aic.py`, `rotator.py`, `pwm.py`, `mcu_park.py` (`--aic-idle-wait`, `--rotator-lazy-clock`, `--pwm-idle-clock`, `--mcu-idle-sleep`) | Unplanned: experiments on the Q2 too, off by default and `--dev` only |
| [FLAC fast paths](#flac-fast-paths) | 1.5.0 | `tools/flac.py`, `patch/flac_*.c` (`tools/peq.py`, `--flac-experiments`) | Planned (measure V2.1's decoder first) |
| [Videos in Folder view](#videos-in-folder-view) | 1.5.0 | `folder_click`, `books_video`, `LOAD_DIRECTORY_RET` (1.5.5) | Planned |
| [A reboot keeping the place](#a-reboot-keeping-the-place) | 1.5.0 | `device_reboot`, `dialog_checkfw_dialog_init` (V2.1's `dialog_cardupdate_dialog_init`) | Ported; device check pending (progress 90) |
| [SyncLink's keys past the Buttons lock](#synclinks-keys) | 1.5.0 | `main_loop_post_key_event` | Planned |
| [A card app's own Streaming icon](#a-card-apps-own-icon) | 1.5.0 | `addon_icon` (#88) | Planned |
| [Play/Pause's hold at 700 ms](#playpauses-hold) | 1.4.5 | `HOLD_KEYS` (replaces `PLAY_HOLD` in 1.5.5) | Planned |
| [Coverflow flick gestures](#coverflow-flick-gestures) | 1.5.7 | `touch`, `carousel_glide`, `CF_DRAG_*` and `CF_*` gesture tunables | Unplanned until feedback asks for it |
| [Directory markers](#directory-markers) | 1.5.8 | `library_scope.c`, `MUSIC_WHERE`, `music_records`, Era SQL | Planned |
| [Automatic scrobble uploads](#automatic-scrobble-uploads) | 1.5.8 | `scrobble_auto`, `[SCROBBLE] AUTO` | Planned |
| [Simple EQ's Presets shortcut](#simple-eqs-presets-shortcut) | 1.5.7 | `E3_PRESETS`, three-button Simple EQ layout | Planned |
| [Enlarged art's reset default](#enlarged-arts-reset-default) | 1.5.6 | `DEFAULT_CONFIG`, `COVERMODE` (`tools/build.py`) | Planned |
| [Stock's Chinese UI text in English](#stocks-chinese-ui-text) | 1.4.5 | `english_ui`, the `system_prove` label (`tools/build.py`) | Planned |
| [q2remote's demo log](#q2remotes-demo-log) | 1.4.5 | `LOG_HOOK` (`tools/build.py`) | Planned |
| [An artist's albums tab's album-artist rewrite](#an-artists-albums-tab) | 1.2.9 | `toolsQueryContentDbTable` | Planned |
| [Folder's roots without OTG](#folders-roots-without-otg) | 1.2.2 | `folder_load_top` | Planned |
| [The Wi-Fi transfer page](#the-wi-fi-transfer-page) | 1.3.0, 1.8.1 | `WEB`; `assets/web/q2cgi` over the five stock CGIs (1.8.1) | Planned |
| [The rip-complete toast in Light Mode](#the-rip-complete-toast) | the M1's own | `dialog/rippercompleted_dialog.bin` (`tools/m1plus_ipod.py` `REWRITES`) | Planned |
| [Knob: Navigation on Set Time Manually](#set-time-manually) | the M1's own | an `m1plus_contexts.inc` row | Planned |
| [Tidal's cache and Tidal Downloads](#tidal) | 1.2.2, 1.8.4 | `tidal_play`, `tidal_downloads`, `REC_TIDAL_ID`; Download All (`362588ed`, `e308cce6`, `a0fe7702`, `548860d5`: `tidal_all`, `TIDAL_ALL_RET` `0x487b7c`, `TIDAL_NO_URL`) | Planned; Download All needs Downloads. The M1's `tidal_start` passes no song id and `tidal_play` returns 0, so the stub never jumps to `TIDAL_ALL_RET`; V2.1's URL thread (`0x51c288`) is another one. Stop Streaming's `tidal_all_stop` runs |
| [Tidal's lists past 50](#tidal) | 1.5.0 | `tidalPlaylistDetailThd`, `tidalAlbumDetailThd`, `tidalColTracksThd`, `TIDAL_PAGE_DONE` | Planned |
| [Knob: Navigation on the Tidal and HiFi store pages](#tidal) | the M1's own | `m1plus_contexts.inc` rows | Planned |
| [Card apps' library update](#card-apps-library-update) | 1.5.9 | `addon_library.c` (`library_poll`), the caps' `library` | Planned (`M3U_DIR_CALL` ported, progress 90) |
| [Night Shift](#night-shift) | 1.6.0 | `nightshift.c`, `night_row`, `LCD_*` (`offsets.inc`) | Planned |
| [The settings restack](#the-settings-restack) | 1.6.4 | `library_open`, `playset_sub`, `library_order`, `keylock_open`, `boot_row` on Power, `POD_KEYTONE`, `POD_CARMODE` (`navigation.c`) | Planned |
| [Classic](#classic) | 1.6.5, 1.6.7 | `assets/themes/classic-light`, its geometry sets and `theme_boot`'s `boot_sites`, `home_pane_read`, `home_library` (`HOMELIB`, `ROWPREVIEW`, `ROWART`), `CLASSIC_LIGHT_RANGES`, `SONG_UNKNOWN_CALL`, `tools/art.py` | Planned |
| [Playlists, Podcasts and Audiobooks as Shortcuts](#playlists-podcasts-and-audiobooks-as-shortcuts) | 1.6.5, 1.6.7 | `ipod_home_shortcut`'s values 7 to 9, `home_shortcut_open` | Planned |
| Global scrolling-label delay, pace and end holds | 1.6.8–1.7.0 | `hscroll_label_start`, `HSCROLL_LULL`, `HSCROLL_ONCE`; V2.1 has a different timer layout | NOT PORTED; existing M1 selected-row marquee retained |
| Oversized Ogg embedded artwork | 1.6.8–1.7.0 | `toolsGetAlbumCover` (`ringnav_album_cover`); `xiph.c` builds, V2.1 hook not pinned | NOT PORTED |
| Classic Search, sleep timer and date/time forms | 1.6.8–1.7.0 | `dialog_search_dialog_init`, `systemset_sleepshutdown_page_init`, `systemset_manualtime_page_init` | NOT PORTED; Classic remains unavailable |
| Classic's painters for Quick Settings, the dialogs, Playlists and the lock screen | 1.6.8–1.7.0 | Classic painters; `AB_X_CALLS`, `TABLE_LOAD_CALL`, `batch_get_selectitem`, `ab_x`, `PLAYLIST_KEYUP_ADDR` (`pl_dress`) | NOT PORTED; Classic remains unavailable (Phase 4.7 ported the Modern ones) |
| Classic Home Streaming pane | 1.6.8–1.7.0 | `home_streaming`, `stream_rows`, `on_home_stream_onclick`, `STREAM_BG` | NOT PORTED; M1 Streaming keeps its existing page |
| Configurable slide motion (a theme's step and fast-step ms and easing, ms 0 an immediate move) | 1.6.8–1.7.0 | the theme's motion rows (`THEME_MOTION_OFF`, `MOTION_WIDGET`); the M1's slide_menu keeps V2.1's 200/120 ms and easing | NOT PORTED |
| USB Storage eject: OK to Disconnect | 1.6.8–1.7.0 | `usb_poll` (`navigation.c`), the Q2 gadget's `USB_LUN` configfs path; V2.1's gadget layout not checked | NOT PORTED |
| Smart Wi-Fi: the radio off when nothing uses it, held presses that need the link | 1.7.2 | `smart_wifi.c`, `POD_SMART_WIFI`, `systemset_wifi_page_init`, `stream_row`, `netservice_row`, `playermore_online` | NOT PORTED; `m1plus_smart_wifi.c` stands in (the radio as the user left it, `need_link` toasts without Wi-Fi) |
| Card games that own the sound (`audio=1`) and Groovebox as a Shortcut | 1.7.2 | `addon_game_open`'s sound, `SHORTCUT_GROOVEBOX`, `groovebox_available` | NOT PORTED; the M1's `ADDON_CAPS` offers no `audio` (the App Store still lists Groovebox, as it lists Buddy) |
| Card apps' sections, covers beside rows, page windows and URL queues | 1.7.3 | `addon.c`'s caps `sections`, `art`, `window`, `urls`, `audio`; `COVERINFO_CALL` | NOT PORTED; the M1's `ADDON_CAPS` stays `playlist progress pages goto sleep` |
| Card apps' search icon in the title bar | 1.7.3 | `take_find`, `find_icon` (`s_img_search`) | NOT PORTED; V2.1's theme has no `s_img_search`, so the search row stays a row |
| No TF card toasts after a Standby resume | 1.7.3 | `check_cardmount_status` | NOT PORTED; V2.1's `check_cardmount_status` not pinned |
| Card apps' sort icon beside the search icon | 1.7.6 | `addon.c`'s cap `sort`, `take_sort`, `find_icon` (`s_img_order_navbar`) | NOT PORTED; it follows a taken search, which the M1 never takes, and the M1's `ADDON_CAPS` offers no `sort` |
| Display → Status Bar: the bar's look picked on its own | 1.7.4 | `OWN_STATUSBAR`, `bar_theme`, Display's `status_row` | NOT PORTED; the M1's Display page keeps its rows, so the bar follows the theme |
| Scan Folders: a tap on a folder with no folders inside ticks it, and the ticks stay from folder to folder | 1.7.4, 1.8.8 | `scan_folders.c`, `specfolder_click`; 1.8.8's `specfolder_enter`, `specfolder_back`, `on_cancelchoice_onclick`, `specfolder_scan` (`853726a6`) | NOT PORTED; V2.1's Scan Folders page not pinned |
| USB Audio/DAC to a host that never reads the card | 1.7.5 | `usb_dac.c`, `check_usb_status` | NOT PORTED; V2.1's `check_usb_status` not pinned |
| Headphones Required | 1.8.0, 1.8.4 | stock V1.36's setting: `check_forbid_play_no_headset` in `headset.c`, `upnext.c`; 1.8.4's boot resume skip (`19d9a8ee`) | NOT PORTED; V2.1 has no such setting, and the M1's stand-in (`m1plus_nav_shims.c`) never forbids |
| Playlist Sort (Time added, or by name) | 1.8.0 | stock V1.36's `sort_playlist_addtime`, `g_playlistsort_flag` | NOT PORTED; V2.1 has one order, Time added: `sort_playlist_addtime` stands in as its `getMusicByPlayList` |
| Battery History | 1.8.0 | `battery.c` (`battery_page`, 375 px wide), Power's row (`ringnav_power`) | NOT PORTED; its row is the Q2's Power page's |
| The USB charging guard (DAC charging before insertion) | 1.8.0, 1.8.4 | `usb_charge.c`, the hooks `switch_charge_enable`, `config_init`, `usb_detect`, `S12usbcharge`; USB DAC Charging (`d3f35329`), `usb_charge_row` | NOT PORTED; the M1's charge enable GPIO and V2.1's usbmode page not pinned |
| Playlist View: Cover Flow, and each playlist's art | 1.8.0 | `playlist_art.c`, `POD_PL_CF`, `STOCK_DB_OPEN` (stock's database waits out its reader) | NOT PORTED; the M1's Display page has no Playlist View row. The M1's own playlist writes take the wait (`pl_db`) |
| Fast Navigation: Cover Flow's letters, years and half copies | 1.8.0 | `coverflow_letters.c`, `coverflow_loader.c`, `POD_BIG_LIB` (`ringnav_big_library`) | NOT PORTED; the files build, but the M1's Display page has no row |
| Scan Song Durations: lengths for every song after an update | 1.8.1 | `durations.c`'s background pass, `POD_SCAN_DURATIONS` | NOT PORTED; no row on the M1's Display page. Long Songs' own pass runs, as before |
| AirPlay on Now Playing's ⋯ page | 1.8.1 | `airplay.c`, `airplay_more` (`onlinematch.c`) | NOT PORTED; V2.1 has its own AirPlay, which the M1's Streaming page opens. The App Store hides `q2-airplay` (rejected on the M1: PipeWire) and `q2-rockwheel` (the Q2's wheel app), as it hides Rockbox (`m1_hidden`, `netupdate.c`) |
| Card apps' field rows, ⋯ page, hearts and now playing | 1.8.0 | `addon.c`'s caps `field`, `more`, `fav`, `now` | NOT PORTED; the M1's `ADDON_CAPS` stays `playlist progress pages goto sleep` |
| A modal dialog's late close skips one already freed | 1.8.0 | `DIALOG_CLOSE`, `ringnav_dialog_close` (`system.c`), `IDLE_CTX` | NOT PORTED; V2.1's `dialog_modal` queues its close the same way (`bal idle_add`, `0x64f350`), its `idle_info_t` not pinned |
| Shut Down? kept below Quick Settings' pull-down | 1.8.0 | `QS_PULL_Y` (`ringnav_input`) | NOT PORTED; V2.1's pull band not pinned |
| Position Bar (Cover Flow's position strip) | 1.8.4 | `coverflow_position.c`, `87d9a30a`, `9f4e7fd5`, Display's row (`VIEW_DISPLAY`) | NOT PORTED; no M1 Display row, and the strip's geometry is the Q2's |
| Hide Streaming and Hide Folder on Home | 1.8.4 | `ringnav_hide_stream`, `ringnav_hide_folder` (`0bbf0535`, `840f1a15`) | NOT PORTED; the M1's Display page has no rows. The restack in `coverflow_home_layout` runs on the M1 and gives the same order by default |
| Show Wordmark (SHOWQ2POD) | 1.8.4 | `show_q2pod` (`0bbf0535`) | NOT PORTED; Classic's bar only, under the Classic row. It may show in the M1's Appearance list, which builds its themes from upstream's XML |
| Album View: List or Grid | 1.8.4 | `album_view_toggle`, `album_covermode` (`05c33fd3`, `d930953e`); `ALBUM_GRID` | NOT PORTED; V2.1's `album_page` has no grid, so `album_covermode` is a Q2-only no-op shim |
| Shortcut: None | 1.8.4 | `shortcut_target`, `shortcut_next`'s 12th slot (`5b5e98ab`) | NOT PORTED; the slot is in the M1's table but not its cycle |
| Wheel Sensitivity down to 10% | 1.8.4 | `wheel_pct`, `WHEEL_PCT_MIN` (`2535f210`) | NOT PORTED; the Q2's wheel |
| Centre's scrub takes the wheel on the lyrics page | 1.8.4 | `254d94f3` | NOT PORTED; the Q2's raw wheel, and the M1's knob is volume there |
| Classic's Cover Flow → Now Playing landing | 1.8.5 | `coverflow_land.c` (`5733fa86`, `4ae24ac4`), `coverflow.land` | NOT PORTED; the file compiles into the M1 build, but Classic isn't the M1's UI |
| Quick Settings closes on Return or Centre during the Cover Flow flip | 1.8.5 | `73907692` | NOT PORTED; part of the Cover Flow landing's flip, above |
| Classic's status bar on the USB screen | 1.8.5 | `86df4701`, `6b92d665` | NOT PORTED; Classic is unported |
| The USB screen without the clock, in any theme | 1.8.5 | `ed189751` | NOT PORTED; not yet looked at on V2.1's USB screen |
| Classic's battery % centred on the icons' row | 1.8.5 | `2338a377` | NOT PORTED; Classic is unported |
| Vortex's sky one flat navy, no gradient | 1.8.5 | `bfe41486`, `games.c` | NOT PORTED; Games are Q2 only on the M1 ([Games](#games)) |
| Vietnamese letters in the font | 1.8.8 | `font_letters`, `FACE_RANGES` (`77e8b660`) | NOT PORTED; V2.1's own font is kept and lacks them, as V1.36's did; the mark offsets are tuned on V1.36's font, and the M1 has no bold face |
| Modern's flat look: pages, prompts, hold menu, volume panel, the flat Home pane and `np_marks` | 1.8.9 | `flat.c`, `np_marks.c`, `flat_` images, Modern's theme.xml keys `home.pane`, `pages`, `dialog.confirm`, `volume.panel` | NOT PORTED; the painters are laid out for the Q2's 375x320 screen and its `statusbar_dialog`, and the `flat_` images aren't in the M1's rootfs, so `m1_themes` resets those keys and the M1's Modern draws as in 1.8.8 (`c9079a32`) |
| The Classic Modern theme (the flat look over Classic) | 1.8.9 | `assets/themes/classic-modern` | NOT PORTED; Classic is unported, and `m1_themes`' `SET0` filter already leaves it out with Classic |
| Hide Games, and the Library's Games row | 1.8.9 | `HIDEGAMES`, `games.c`'s Library row | NOT PORTED; Games are Q2 only on the M1 ([Games](#games)), so there is no row to hide |
| Card-app words `fieldtext`, `wake`, `audio2` and `dim` | 1.8.9 | `addon.c`'s `ADDON_CAPS` | NOT PORTED; each goes with a word the M1's `ADDON_CAPS` doesn't offer (`field`, `urls`, a game's `audio`), so the list stays as it was |
| Crossfade turning Gapless on at boot | 1.8.9 | `xfade_boot` (`crossfade.c`) | NOT PORTED; the M1 makes no call from V2.1's `config_init` (`BOOT_MODE_CALL` is native), so an older config with Crossfade on and Gapless off gets Gapless at Crossfade's next change |
| `LOG_HOOK`'s 8 MB tmpfs for `q2-demo.log` | 1.8.9 | `LOG_HOOK` | NOT PORTED; the M1 takes no `LOG_HOOK`: its `--dev` log is the `hciplayer` wrapper's |
| The Require Output (Beta) label | 1.8.9 | `LABELS`' Require Output (Beta) | NOT PORTED; V2.1 has no Headphones Required row (`check_forbid_play_no_headset`), see Headphones Required above |
| The Library's `local_apps` and `local_store` icons | 1.8.9 | `art.py`'s two icons | NOT PORTED; the M1's Library draws Apps in its `stream_app` and App Store in V2.1's own 40 px `system_update` (`m1plus_nav_library.c`) |
| A tap on the Wi-Fi MAC on About | 1.8.9 | `about_mac` | NOT PORTED; Q2 only: the M1 uses V2.1's own About page |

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
  stores the stop (`0x507dd0`), so in the emulator the song before it is cut about 5 s short (`natural.py`'s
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
- **V2.1's VOLUME page closes 3 s after it opens,** with no check of what is happening on it. That's stock's timer (`0x47d9f8`, in `dialog_volume_dialog_init`). Cancelling it in `vol_paint`'s page 2 branch would keep the page open, if that is ever wanted.

### Games

Q2 only since Phase 4.8 of the iPod UI port ([m1plus-ipod-ui.md](m1plus-ipod-ui.md), progress 85), so the
row moved to the roadmap's [Q2-only list](m1plus-roadmap.md#already-q2-only-by-design). `games.c` has compiled
on the M1 since the iPod path did, but its Library row is `ringnav_localmusic`'s, which the M1 doesn't hook:
its Library rows are the Q2 Pod page's (`m1plus_nav_library.c`), which has no Games row, and its Shortcut has
no Games either, so they can't be opened. They use the Return key, which the M1 lacks, so they would need a
touch design first. Card-app games (`addon_game_*`, 1.6.x) have no row either, and the M1's addon caps leave
out `game`; the App Store still lists 1.6.3's Buddy (`q2-fidget`), which installs but can't be opened.
`patch.py` prints the Games scenario as `NOT PORTED` on the M1.

### The extra time zones

V2.1's `select_timezone` is `0x4d6b2c`. It keeps its 27 labels as a `const char *` table at
`0x97c810`, NULL-ended, with the `lan_*` table right after it. Its row layout
(`timezone_listitem_layout`, `0x4a21c8`) copies the table onto its stack (108 bytes, under another
buffer), so the table can't grow. A jal at the label read (`0x4a224c`) that returns the payload's
labels would work instead.

The counts to raise by 11:
- the page builder's `li 29` (`0x4a246c`);
- the click's `sltiu 30` (`0x4a2604`);
- `config_init`'s `sltiu 27` (`0x4e65dc`);
- `select_timezone`'s own (`0x4d6b68`), which the hook covers.

`set_systime` (`0x4d77b0`) and `networktime_adjust_thd` (`0x4d9454`) each have a `sltiu 28` to read
first.

1.5.0 rewrote the table: `TIMEZONES` relabels every row, stock's 27 included ("GMT-12 Baker Island"),
adds five, and `timezone_row` (`autotime_page`'s row builder) shows each row the offset in effect now,
sorted west to east (`TIMEZONE_ORDER`). The M1's header carries the tables; V2.1's row builder is to be
found beside `timezone_listitem_layout`.

### Network Update

It fetches DiamondBond's Q2 `update.tar`, so it stays off until it points at this fork's M1
releases. Its `fwupdate_tf`, stock's TF card update, is `M1PLUS_UNRESOLVED`. V2.1's twin is to be
traced from its updater thread (`0x471070`, which calls `update_firmware`) back to the System Update
row's click.

### Battery fixes

- **The MQA side chain.** The decoder runs only on MQA streams, and the probe is sized to the
  detector. V2.1's `hciplayer` takes `PLAYER_PROFILE`'s words, which don't have these yet.
- **Tidal's stream thread parked.** V2.1 instead creates an on-demand URL worker, at
  `0x51c288`, from `get_tidal_trackurl` (`0x512ed0`). It has no boot worker polling a start
  flag, nor Baidu Pan. The native lifecycle stays and is executed in emulation with mocked
  network/thread endpoints. Live Tidal start/change/stop still needs a signed-in account.
- **The kernel modules' idle clocks** (1.5.0). The Q2 build patches V1.32's `soc_aic.ko` (the stopped
  PCM notifier sleeps), `soc_rotator.ko` (its clock taken at first use) and the PWM driver and MCU
  image (idle clocks gated; MCU sleep, dev only). Each pins the stock module's SHA-256. V2.1's
  modules are to be compared with V1.32's first: the M1's pipeline swaps none. Since 1.6.x (`0405c29`)
  all four are experiments, off by default and `--dev` only, on the Q2 too, so they are Unplanned on the M1
  (the user's choice, Nov 14).


### FLAC fast paths

1.5.0 patches the Q2's `hciplayer` FLAC decoder (frame sync, LPC and output, on by default) through
`tools/flac.py`. V2.1's `hciplayer` is another build: `PLAYER_PROFILE` takes none of its words, and its
decoder's routines are to be found by the same callers. The port starts with a measurement: profile V2.1's
decoder on the device, and port only if the gain is like the Q2's (the user's choice, Nov 14).

### Videos in Folder view

1.5.0's Library Videos row opens Folder view, where `folder_click` (V1.32's `0x521bc4`) plays a video
row in q2video. The M1's Videos row keeps 1.4.5's list (`videos_open`). V2.1's folder row click, bound in
`folder_page_init`'s refresh (`0x5318ac`), is to be found, and whether V2.1's Folder lists video files.
1.5.5's new Folder video listing stays disabled through `LOAD_DIRECTORY_RET = M1_UNPORTED`
until that click handler is ported; shared queue filtering still excludes video records.

### A reboot keeping the place

Restart and the firmware update's dialog save the queue first, as power-off does. V2.1's
`device_reboot` is `0x4e743c`; V2.1 has no `dialog_checkfw_dialog_init` by name, and its updates come
from the card.
On `V054m` a flash and a shell `reboot` both came back to `memoryfile`'s last power-off (progress §72).
Centre's long press offers only Shutdown, and `device_reboot`'s one direct caller is `on_wm_idle_status`, so the
M1 shows no Restart to hook there.
Ported in round 1 (progress 90): `device_reboot` (`0x4e743c`) and the card update's dialog
(`dialog_cardupdate_dialog_init`, `0x471578`) save the queue and end the session cleanly. The update path first
runs on the flash after `V06Mm`; the row leaves once that flash keeps the place with no crash log.

### SyncLink's keys

Eddict Player's play/pause and track keys pass the Buttons lock with the screen off. V2.1's
`main_loop_post_key_event` is `0x693d9c`, but its Buttons lock is its own (`keylock_rows` is native):
check how V2.1's lock treats posted keys first.

### A card app's own icon

A card app shipping `icon.png` or `icon-40.png` shows it on its Streaming row (#88). The M1's Q2 Pod
page draws V2.1's 40 px `stream_app` for every app; `addon_icon` would need the 40 px edition.

### Play/Pause's hold

1.4.5 moves the long press of a spare key code (232, 500 ms) to Play/Pause at 700 ms, in V1.32's
unnamed `input_device_status`. On the M1 the hold menu also opens with a touch long-press. V2.1 uses AWTK's
key-long event after 1000 ms for Play/Pause and Previous; the Q2's 700 ms `HOLD_KEYS` rewrite remains unported.

### Stock's Chinese UI text

1.4.5's `english_ui` gives every Chinese text in stock's UI assets in English, and relabels About's
`system_prove`. The M1's pipeline takes neither: V2.1's assets are to be checked for Chinese text
first.

### q2remote's demo log

`LOG_HOOK` sends demo's output to `/tmp/q2-demo.log` on `--dev` builds, which `q2remote.py log`
reads. The M1's `S90play` is V2.1's; its demo loop is to be checked against the hook's text.

### An artist's albums tab

V2.1 has no `toolsQueryContentDbTable`. Find what V2.1's `getAlbumByAlbumArtist` queries through
first.

### Folder's roots without OTG

Without a drive, the Q2 lists the card alone. Check whether V2.1's Folder lists OTG at all before
porting.

### The Wi-Fi transfer page

The Q2's page is in English and takes folder uploads. V2.1 has `/usr/share/web`, whose files are to be
checked against the patch's strings.

1.8.1's `q2cgi` replaces the five stock CGIs (`usr/share/web/cgi-bin/{create,delete,list,download,upload}.cgi`),
which build shell commands from the request and pass a name with `$(...)` or a backtick to `system()` as root.
V2.1 ships the same five, so the M1 has the same hole while Wi-Fi transfer runs; the swap is a `build()` step the
M1's pipeline doesn't take yet (`tools/m1plus.py`'s list of 1.8.1's steps ruled out).

### The rip-complete toast

V2.1's `rippercompleted_dialog` uses the same black-box art as the toast (`confirminfo_bg`), so in Light Mode its
flipped text may sit dark on black, as the toast's did before progress §83. Its tree differs from
`msginfo_dialog`'s (an OK button over the art, the art in one state), so `msginfo_dialog`'s rewrite doesn't
apply. It shows only after a CD rip.

### Set Time Manually

V2.1's `datetime_page` has two text-selector views in a `slide_view`; it isn't the Q2's
`manualtime_page`. There, the knob turns the volume. Its row is greyed while Automatic Time Set is
on, so a device check needs that setting off.

### Tidal

On the M1, `tidal_start` passes no song id, because neither of V2.1's two callers (`0x500d5c`,
`0x51c7b0`) keeps one. So Tidal streams uncached, and there is no Downloads row. V2.1's
`get_tidal_trackurl` (`0x512ed0`) hands its URL thread (`0x51c288`) the queue row, so the id is to
be found there. The store pages' knob rows wait for the same check.

1.5.0 loads Tidal's playlists, albums and favourite tracks past stock's first 50: the three list
threads run once a page, their done store nopped (`TIDAL_PAGE_DONE`), and the hooks set the page's flag
after the last. V2.1 has the threads (`0x516b9c`, `0x5178cc`, `0x51b2d4`) and parsers by name, but no
`tidal_albuminfo_thread_run` or `tidal_collection_thread_run`: their flags are to be found.

Nothing in the M1's hardware blocks either. The way in:
1. Read both callers and the URL thread for where the id is and how long it stays valid.
2. Find the id's offset in V2.1's queue row for `REC_TIDAL_ID`.
3. Size the cache by Streaming's Configuration, whose cache size caps `trim`. It is already on the M1
   ([progress section 50](m1plus-progress.md#50-five-feature-batch-on-150-oct-28)).
4. Put the Downloads row on the Q2 Pod page, as V2.1 has no Streaming page.

Steps 1 and 2 can be done from the code. The device check needs a signed-in Tidal account.

### Coverflow flick gestures

M1 retains `m1plus_coverflow_touch.c` and the existing native `slide_swipe` path. Upstream's new
continuous drag, velocity, rubber band and catch-a-glide handler are Q2-only until adapted to V2.1's
portrait touch events and vertical `slide_menu` layout. Shared caption updates and the insensitive
hidden-covers fix are inherited. The shared wheel animator uses V2.1's easing callback field at
`0x44`, pinned in the build audit; this alone does not enable the new touch handler. Unplanned until
feedback says the M1's flick feels worse than the Q2's (the user's choice, Nov 14).

### Directory markers

The sync retains M1's existing spoken-word and hidden-folder filtering. The new `database.ignore`
and `database.unignore` rules await an M1 port: `m1plus_library_scope.c` keeps ordinary SQL unchanged
and leaves stored Favourites, Recent and Frequent lists intact. Its SQL and Era tests explicitly
report `NOT PORTED`. Indexing and explicit playlists continue to use their existing rules.

### Automatic scrobble uploads

The existing manual upload path remains. `ringnav_sleep` does not call the new `scrobble_auto`
scheduler on M1; `[SCROBBLE] AUTO=1` therefore does not start automatic uploads. Scheduling arithmetic
can be tested without enabling the feature.

### Simple EQ's Presets shortcut

M1 keeps its two buttons (Enabled and Reset) and its existing wheel order in
`m1plus_peq_simple.inc`. Presets remain available through Advanced. The new three-button shortcut
needs a portrait layout and a device check; the other shared EQ state improvements are inherited.

### Card apps' library update

1.5.9's request file (`/tmp/q2-<id>.library`: Update Local Music and the app's own playlist import) is
answered on the Q2 alone: `addon_poll` skips `library_poll` on M1, and the caps the apps read leave out
`library`, so an app doesn't ask. The import reads V1.32's Playlists class (`0xf00b`) and patches
`importPlayList`'s listing call (`M3U_DIR_CALL`). On V2.1 that call is at `0x4ef434` and is ported (progress 90),
listing the whole folder under the watchdog's long count; `library_poll` and the caps stay Q2 only for now.

### Night Shift

1.6.0's Display row warms the screen (`nightshift.c`): while it is on, the screen's lcd `end_frame` is
replaced by `night_end`, which warms the frame's dirty rect in V1.32's `lcd_mem` (`LCD_OFFLINE_FB`,
`LCD_DIRTY`, `LCD_LINE_LENGTH`; `offsets.inc`). The M1's `LCD_*` are `M1_UNPORTED`, `night_paint` returns
at once on M1, and Display's row is the Q2's only: V2.1's `lcd_mem` layout is to be read first (its
`lcd_mem` create and `lcd_end_frame`), and its 320x480 panel is portrait where the Q2's buffer is 375 x 320.

### Enlarged art's reset default

1.5.6's Q2 build changes its default `COVERMODE` from 1 to 0 in the reset config. The M1 build does
not copy that Q2 asset edit. Audit V2.1's own reset defaults before applying it; existing saved
settings are unaffected.

### The settings restack

1.6.4 restacks the settings by use. Playback's library rows move to a Library & Folders page (stock's Playback
page opened again, `library_open` and `playset_sub`, keeping its rows 13 and 14). System gets a Controls row, which
opens Display's Controls page; Key Tone, Click With Headphones, Buttons Lock, Wake and Volume Guard move there.
In-Vehicle Mode (`POD_CARMODE`) and Boot to (`boot_row`) move to Power, and Smart Awake to Display's own page.
Stock's System rows stay, hidden. The M1 keeps its pages as they were: `m1plus_nav_display.c`,
`m1plus_nav_sysset.c` (the iPod's order by role) and `m1plus_nav_audioset.c` (V2.1 rebuilds Playback on each
return to the front). V2.1's System rows differ (Double Tap, the rotation, Format card), its Power page has
no icons, and `reorder`'s row ids are V1.32's. Port it with the next settings pass, by role as
`sysset_ipod_order` does. Phase 4.7's Quick Settings, which it waited for, landed (progress 82).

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

1.6.5 and 1.6.7 add three Shortcuts (stored values 7 to 9): Playlists opens the Library's list, Podcasts and
Audiobooks the card's folders. The M1's Shortcut keeps Favorites, Shuffle, Rated Albums, Artists and Albums
(`shortcut()`); a stored 7 to 9 reads as Favorites. Port with V2.1's playlist page and the folder view's entry.

