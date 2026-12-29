# M1 Plus: unported features

The upstream Q2 Pod features still unported or awaiting validation through the 2.1.3 sync, against the M1's stock V2.3.
Each row has a status:

- **Planned:** to be ported. Most have a known way in on M1 stock, or a check to make first. The Status column's addresses
  are V2.3's unless the row says otherwise.
- **Ported; device check pending:** on the M1 and passing the suites, but no device pass has checked it yet.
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
| A reboot keeping the place | 1.5.0 | `device_reboot`, `dialog_checkfw_dialog_init` (the M1's `dialog_cardupdate_dialog_init`) | Ported; device check pending (§90). A shell reboot kept the place (§112), but it runs neither hook: a flash from the card is still to be checked |
| [A card app's own Streaming icon](#a-card-apps-own-icon) | 1.5.0 | `addon_icon` (#88) | Ported; device check pending (§111) |
| [Directory markers](#directory-markers) | 1.5.8 | `library_scope.c`, `MUSIC_WHERE`, `music_records`, Era SQL | Ported; device check pending (§111) |
| [Automatic scrobble uploads](#automatic-scrobble-uploads) and their Network switch | 1.5.8, 1.9.8 | `scrobble_auto`, `[SCROBBLE] AUTO`; 1.9.8's Automatic Uploads switch in Network, `ringnav_netservice` (`316dea23`) | Ported; device check pending. To check: Automatic Uploads shows in Network Services only with an account, keeps its setting across a restart, and an upload arrives by itself with the screen on and off (at least 1 h after a listen; needs an account) |
| [An artist's albums tab's album-artist rewrite](#an-artists-albums-tab) | 1.2.9 | `toolsQueryContentDbTable` | Ported; device check pending (§111). Native: V2.3's `getAlbumByAlbumArtist` queries through `toolsQueryDbTable`, which `ringnav_library_query` already rewrites |
| [The rip-complete toast in Light Mode](#the-rip-complete-toast) | the M1's own | `dialog/rippercompleted_dialog.bin` (`tools/m1plus_ipod.py` `REWRITES`) | Ported; device check pending (§111) |
| [Tidal's cache and Tidal Downloads](#tidal) | 1.2.2, 1.8.4 | `tidal_play`, `tidal_downloads`, `REC_TIDAL_ID`; Download All (`362588ed`, `e308cce6`, `a0fe7702`, `548860d5`: `tidal_all`, `TIDAL_ALL_RET` `0x487cfc`, `TIDAL_NO_URL`) | Ported; device check pending: needs a Tidal account. To check: a played song is one finished file in `.tidal`, plays from it the second time, and gets a second file at another quality; a skip, a stop, Wi-Fi gone or USB Storage mid-download leaves no file and no `.tmp`; past Configuration's size the oldest go. **Tidal Downloads**: with Wi-Fi off its songs play with their title and artist, both orders are the page's and the queue's, its switch in Configuration hides only its row, and **Clear All Downloads…** asks first. **Download Playing Songs**: with an album playing its count rises while the music and its heart stay as they are; songs skipped to, or a local album, play during it, and no Tidal song starts by itself; a second press, **Stop Streaming Services** and Wi-Fi off end it with a count; **Finish Paused Downloads** after the last battery warning. A kept FLAC has its album's cover, in the list and on Now Playing; an `.m4a` has none, as on the Q2 |
| [Tidal's lists past 50](#tidal) | 1.5.0 | `tidalPlaylistDetailThd`, `tidalAlbumDetailThd`, `tidalColTracksThd`, `TIDAL_PAGE_DONE` | Ported; device check pending (§111): needs a Tidal account |
| [Knob: Navigation on the Tidal store pages](#tidal) | the M1's own | `m1plus_contexts.inc` rows | Ported; device check pending (§111): needs a Tidal account |
| [Card apps' library update](#card-apps-library-update) | 1.5.9 | `addon_library.c` (`library_poll`, `library_safe`'s V2.3 page names), the caps' `library` | Ported and checked on the device ([progress](m1plus-progress.md#device-pass-v0mxm-dec-27)): an app's request waits while music plays or the screen is on, then the scan runs and is answered |
| [Classic](#classic) | 1.6.5 to 1.8.9 | `assets/themes/classic-light`, its geometry sets and `theme_boot`'s `boot_sites`, `home_pane_read`, `home_library` (`HOMELIB`, `ROWPREVIEW`, `ROWART`), `CLASSIC_LIGHT_RANGES`, `SONG_UNKNOWN_CALL`, `tools/art.py` | Planned. The last of the looks, one row until it starts: its base geometry comes first, then the parts the note lists |
| Oversized Ogg embedded artwork | 1.6.8–1.7.0 | `toolsGetAlbumCover` (`ringnav_album_cover`); `xiph.c` | Ported; device check pending. To check: an `.ogg` with over 4 MB of artwork shows it, or none, in Now Playing and Cover Flow, and the player stays up |
| Smart Wi-Fi: the radio off when nothing uses it, held presses that need the link | 1.7.2 | `smart_wifi.c`, `POD_SMART_WIFI`, `systemset_wifi_page_init`, `stream_row`, `netservice_row`, `playermore_online` | Ported; device check pending: with **Power > Smart Wi-Fi** on, Wi-Fi goes off after 5 minutes unused and comes back for Streaming, the Wi-Fi page and a held press (Tidal, Wi-Fi transfer, Download Cover & Lyrics), which runs once when it connects; AirPlay, DLNA, SyncLink, Wi-Fi transfer and a time sync keep it on; it never comes back while Bluetooth is on, where those presses answer at once, and does once Bluetooth is off; with both saved on at a start, Bluetooth still connects; the Wi-Fi setting is the same after a restart |
| Card apps' sections, covers beside rows and page windows | 1.7.3 | `addon.c`'s caps `sections`, `art`, `window` | Ported; sections (also at 180°), vertical drags, covers and a 208-song list passed ([progress](m1plus-progress.md#device-pass-v0mxm-dec-27)). A list with covers can cut its last row in a page opened from Now Playing's ⋯. Device check pending for **Next page** and **Previous page** (Jellyfin) |
| Card apps' URL queues | 1.7.3 | `addon.c`'s cap `urls`; `tidal.c` `app_urls_play`; `COVERINFO_CALL`, a URL queue's cover; `m1plus_tidal.c` ([Tidal](#tidal)) | Ported; checked on the device with Bandcamp and Subsonic ([progress](m1plus-progress.md#device-pass-v0mxm-dec-27)); a streamed song's lyrics from its app show too ([progress](m1plus-progress.md#device-passes-v0nqm-and-v0nzm-dec-27-28)). Device check pending for a Tidal song played and skipped as before (needs an account) |
| Card apps' search icon in the title bar | 1.7.3 | `take_find`, `find_icon` (`s_img_search`) | Unplanned: V2.3's theme has no `s_img_search`, so the search row stays a row |
| Card apps' sort icon beside the search icon | 1.7.6 | `addon.c`'s cap `sort`, `take_sort`, `find_icon` (`s_img_order_navbar`) | Unplanned: it follows a taken search, which the M1 never takes |
| Playlist View: Cover Flow, and each playlist's art | 1.8.0 | `playlist_art.c`, `POD_PL_CF`, `STOCK_DB_OPEN` (stock's database waits out its reader) | Ported; device check pending (§111): the covers and their hold menu passed (§131); a playlist's own art is unchecked |
| Scan Song Durations: lengths for every song after an update | 1.8.1 | `durations.c`'s background pass, `POD_SCAN_DURATIONS` | Ported; device check pending (§111): the rows show lengths (§116); the fill after an update with new music is unchecked |
| AirPlay on Now Playing's ⋯ page | 1.8.1 | `airplay.c`, `airplay_more` (`onlinematch.c`) | Unplanned: blocked on the app. `q2-airplay` was rejected on the M1 (PipeWire), so the App Store hides it (`m1_hidden`, `netupdate.c`). V2.3 has its own AirPlay, which the Streaming page opens |
| Card apps' field rows and ⋯ page | 1.8.0 | `addon.c`'s caps `field`, `more`; `q2app`'s `more=` | Ported; the ⋯ page passed ([progress](m1plus-progress.md#device-pass-v0mxm-dec-27)). Device check pending for a field row (Jellyfin, Attune or Home Tunnel): it opens the keyboard and its text is taken |
| Card apps' hearts and now playing | 1.8.0 | `addon.c`'s caps `fav`, `now` | Ported; a streamed song's heart fills at a tap and its app keeps it (Bandcamp, [progress](m1plus-progress.md#device-pass-v0mxm-dec-27)). Device check pending with Jellyfin (needs a server): Jellyfin shows what plays, its place and the pause; a Tidal song played next has its own heart |
| Vietnamese letters in the font | 1.8.8 | `font_letters`, `FACE_RANGES` (`77e8b660`) | Ported; device check pending (§111). V2.3's `default.ttf` takes `font_letters` as is, and `FACE_RANGES` bundles nothing (the M1 has no bold face) |
| Modern's flat look: pages, prompts, hold menu, volume panel, the flat Home pane and `np_marks` | 1.8.9 | `flat.c`, `np_marks.c`, `flat_` images, Modern's theme.xml keys `home.pane`, `pages`, `dialog.confirm`, `volume.panel` | Planned. With the looks, last (the user, Dec 1). The painters are laid out for the Q2's 375x320 screen and its `statusbar_dialog`, and the `flat_` images aren't in the M1's rootfs, so `m1_themes` resets those keys and the M1's Modern draws as in 1.8.8 (`c9079a32`) |
| Card-app word `fieldtext` | 1.8.9 | `addon.c`'s `ADDON_CAPS` | Ported; device check pending. To check: a field with a value to edit (Jellyfin, Attune or Home Tunnel) opens with it, the caret at its end |
| Card-app word `wake` | 1.8.9 | `addon.c`'s `ADDON_CAPS` | Ported; device check pending. To check, with Jellyfin or Plex (needs a server): left alone until the app has ended, the next song starts it and plays within about 5 seconds. The M1 already advertises `audio2` and `dim` |
| `systemset_netservice_page_init`'s hook, the network card-app rows | 1.9.0 | `systemset_netservice_page_init` (`0d7f06c8`), `row=network` | Ported; device check pending. A card app whose q2app says `row=network` gets a row after V2.3's stock entries on its Network page |
| Card-app words `gameview`, `eq`, `screen`, `volume`, `wifi`, `network`, `bar` and `switch` | 1.9.0 | `addon.c`'s `ADDON_CAPS`: `gameview` (`2778f906`), `eq` (`2580f3e0`), `screen` (`9bcadeee`), `volume` (`215dc9cb`), `wifi` (`466dc2fe`), `network` (`0d7f06c8`), `bar` (`eeec3236`), `switch` (`9117c8dd`); `addon_eq.c`, `addon_wifi.c`, `addon_bar.c` | Ported; device check pending. EQ, Wi-Fi, network rows, status icons and switches use the common card-app path. `gameview`, `screen` and `volume` use the full-screen runner |
| [Books and Videos card apps](#books-and-videos) | 1.9.0 | App Store rows `535b6d10`, `db445835` (the firmware's `books.c` and video player are deleted) | Unplanned: blocked on the apps. The App Store lists them, but Books v2.1.6 and Videos v1.0.4's full-screen playback need the Q2's 320×375 framebuffer, where the M1's is 320×480 |
| Languages: a language pack and the Language row | 1.9.1 | `locale_info_tr`, `systemset_language_page_init`, `FONT_GLYPH_LEAF`, `language.c` (`47ccae00`, `8ef06ea8`, `e0a1cd78`) | Planned. V2.3 has the routines: `locale_info_tr` (`0x65cfb4`), `systemset_language_page_init` (`0x4a8b10`) and `font_get_glyph` (`0x654ab0`). System settings hides Language since 1.8.4 |
| Bluetooth's Receive Audio row | 1.9.1 | `BT_SERVICE` (`c37ef8a9`) | Ported; device check pending. Turn Receive Audio off, cycle Bluetooth and check that a phone can link without opening the receiver. Headphones still play |
| Held Next and Previous seek with the screen off | 1.9.1 | `side_seek.c` (`6f440c5a`) | Ported; device check pending. Dark holds on every page and the lock screen, one seek at the release. To check, with the screen off hold each key about 2 s on Home, Now Playing and the lock screen, then press each once; also turned 180 degrees, under each Buttons lock mode, and paused, where a hold skips |
| Now Playing's forced update on a title change | 1.9.1 | `65a74b38`, `0382e009` | Planned. Reproduce a stale title first, and close this if there is none: the M1's own Now Playing page writes its labels (`np_write`) |
| A card theme's widget rules on Now Playing and the lock screen | 1.9.1, 2.0.9 | `card_theme.c`, `card_rules.c` (`e89cec82`), 2.0.9's `align`, `volume beside` and `volume font 0` (`725b5f14`, `37c634a8`) | Planned. With the Theme Store. A card theme's widget rules leave the M1's Now Playing and lock screen alone (`89057ed2`). Its accent, page colour, battery style and Home rows still apply |
| Hide Duplicate Albums, Hide Duplicate Songs and Log Failed Artwork | 1.9.1 | `eaac85b0`, `fbebee75` | Ported; device check pending. Display's Cover Flow page has the three switches. Log Failed Artwork lists covers whose making was stopped, not ones refused for their size. To check, turn each by knob and touch, restart, and reopen Cover Flow with an album or a song held twice |
| A key ending the dark idle | 1.9.1 | `DARK_IDLE_SLEEP_MS` 1000 (`e39f9287`) | Ported; device check pending. Check keys mid-track and stopped, and Double Tap Wake with its 250 ms cap |
| Build only: stock-call stubs, and zeroing `.pdr` in stock's other binaries | 1.9.1 | the stubs `99d35f4f`, `cf1e0a9c`; `.pdr` zeroing `2eb4894b` | Unplanned until rootfs space is short: the M1 zeroes the demo's `.pdr` alone and has 1.4 MB of rootfs above the floor. Portable, with its test changes |
| Now Playing's update resting while the screen is off | 1.9.2 | `NP_TICK` (V1.36 `0x53d840`), `ringnav_np_tick` (`0cf5606d`) | Ported; device check pending. Check the first lit frame after a song change, and the spinner on a stream |
| A volume change saved once it settles | 1.9.2 | `volume_save_flush`, `ringnav_write_config` (`c3e00665`) | Ported; device check pending. The jacks' level and Bluetooth's are each written 3 s after their last change, and at once at a power-off, a restart, an update or Standby. A crash, the watchdog's restart or a sudden power loss within the 3 s keeps the level from before. To check, change the level and power off within 3 s, on a jack and on Bluetooth, and go into Standby and back |
| At a Glance, the Lock Screen's other layout, and its Return Unlocks and Wheel Unlocks | 1.9.4, 1.9.8 | `lock_glance.c` (`9a8a95d2`), `POD_LOCKLAYOUT` to `POD_LOCKWHEEL` (`cf905161`, `03c8828c`), the Flat, Classic and Off slider choices (`6ce8575b`) | Unplanned (the user, Dec 7). The M1 keeps V2.3's lock window and Return, as `m1plus_lockscreen_page.c` doesn't list these rows. The shared `lock_glance.c` links on the M1 with V2.3's unlock at `0x541034` |
| Show Sample Rate in the status bar | 1.9.4, restored in 1.9.7 | `samplerate.c`, `POD_SAMPLERATE` (`27070350`, `350d101c`, `4d7c98aa`) | Ported; device check pending. Show Sample Rate is in Appearance → Status Bar. The bar reads the ALSA rate on its tick and fits the label beside V2.3's clock |
| Turning Auto-standby or Auto-shutdown on asks first | 1.9.4 | `standby_row` (V1.36 `0x4d1e48`), `ringnav_standby_row` (`1f95d191`, `b6cd3aa5`, `f018d29d`) | Ported; device check pending. The Power page asks before enabling either switch. Turning it off goes straight through the stock callback |
| Card apps that take over the device | 1.9.4 | `takeover=1`, `TAKEOVER_FLAG`, caps word `takeover` (`94f3691f`) | Ported; device check pending, for native apps. `takeover` uses the shared Boot to picker and `S90play` hand-over |
| Library name and Japanese ordering | 1.9.6 | `library_name_cmp_pinyin`, `library_name_cmp`, `JAPANESE_ORDER` (`c409ec44`, `d920dba6`, `920bfbfe`) | Ported and checked on the device: in Songs, Albums, Artists, Genres and Cover Flow's Album sort, names led by Chinese, Japanese or Korean characters come after Z, by code point, and other names keep their order. A known limit: All Songs' letter strip still goes by a Chinese title's pinyin letter (国 is G), so a letter that only such songs have jumps to the end of the list |
| Kept Search results and hold menu | 1.9.6, 1.9.7 | `search_load_results`, `search_dialog_on_foreground`, `search_run_query` (`e314c22f`), `search_rows`, `qm_search` (`4e52d218`, `2478792e`) | Planned. V2.3 keeps its stock Search lifecycle and hold rules, whose paths are still to be mapped. The shared kept Albums path has its V2.3 cover-task keys |
| Split window animator | 1.9.6 | `window_split.c`, `WA_*` (`b8e8fad0`, `fb23157c`) | Unplanned: V2.3's animator structure and layout are unresolved. The M1's theme skips the split hint and runs its existing transitions |
| Bluetooth track metadata publisher | 1.9.6 | `btmeta.c`, `q2mpris` (`77ba9506`, `3525adc0`) | Planned. V2.3 keeps its stock Bluetooth metadata, and its boot script starts demo without the Q2's publisher. Needs a car or a display to check |
| Per-device Bluetooth volume | 1.9.6 | `bt_volume.c`, `bt_device_poll` (`37f06394`) | Ported; device check pending. A device's first level is the lower of the jacks' and the old shared `[PLAYSET] BTVOLUME`, and no level above the device's own is sent while Bluetooth plays. To check, set two devices to clearly different levels and swap them, by disconnecting one and by tapping the other in the list; with the jacks loud and Bluetooth low, start a station and turn Control Device Volume on and off; and pull and plug in a jack while playing |
| Link Last.fm by QR | 1.9.6, 1.9.7 | `lastfm_link.c` (`37393cff`), Network's Link Last.fm (`050d94cf`), rejected-login recovery (`d9c28603`) and the embedded pair (`8a25b38e`) | Planned. The Network row and the embedded pair are the Q2's; whether an M1 build carries the pair is to be decided. Uploads from an existing configuration work, and a failed one keeps the backlog. Needs a Last.fm account |
| Card player control and input | 1.9.6 | `addon_player.c`, `player=1` and caps `player input` (`f6c3dc64`, `28f163ab`) | Ported; device check pending. `player` shares playback state and commands with independent jack and Bluetooth levels. `input` uses V2.3's key and touch queue, with coordinates in its 320×480 view |
| Bluetooth-following card apps | 1.9.6 | `bt=1`, `addon_wifi_poll` (`53c5c239`, `abafff53`, `611276ce`) | Ported; starting with Bluetooth from Quick Settings and at a boot, and stopping with Wi-Fi, passed ([progress](m1plus-progress.md#device-pass-v0mxm-dec-27)). A standby wasn't tried: it needs Auto-standby, which its own prompt warns may leave the M1 Plus unresponsive. Devices, the listed app that says `bt=1`, drives the Q2's wheel and key codes, so on the M1 it only partly works. |
| Scrobble credentials from a card provider | 1.9.6 | `secrets=1`, `secrets.c` (`8666ba62`, `c3e279b3`) | Ported; the check without an account passed ([progress](m1plus-progress.md#device-pass-v0mxm-dec-27)). Going back to an older M1 build after **Remove** needs the logins typed back into `scrobble.ini`. The round trip has [feedback welcome](#untested-on-a-device-feedback-welcome) |
| Cover Flow's Also Appears On… | 1.9.7 | `coverflow_artist`, `coverflow_guest_row`, the artist-filtered query (`522e2753`, `5d7fe50c`, `0a92b64b`) | Planned. The Q2's card is tied to `artistinfo_page`. V2.3 uses `album_page` and its own artist-album flow, which keeps the existing album list |
| Card-app resume places and page-open timestamps | 1.9.8 | `places` capability, `places_read`, `page_opened` (`bbac7fe0`) | Ported; a place handed over resumes in the player ([progress](m1plus-progress.md#device-pass-v0mxm-dec-27)). Device check pending for Pocket's own sync at its page's opening (needs an account) |
| File name for an untitled track in View Queue | 1.9.8 | `stock_row_title_calls` (`8746f769`) | Planned. Reproduce it on V2.3's queue first, and close this if it doesn't show. The Q2 patches the stock queue's title call at `0x53ea90`; V2.3's is `0x47a960` |
| Album Skip | 1.9.9 | `albumskip.c` (`e9e2cd40`) | Ported; device check pending: with **Playback > Resume & Skip > Album Skip** on, an album played from Albums, from an artist's albums and from Cover Flow goes on to the next one when it ends by itself, dark too; View Queue open over the change lists the new album; an album from search or from Go to Album stops at its end |
| Split Artists | 1.9.9 | `tag_split.c` (`e9e2cd40`, `7b15636c`) | Planned. V2.3 keeps its artist list paths; `tag_split.c` isn't built for the M1, and Album Skip goes by the whole artist tag until it is |
| Disc Headings | 1.9.9 | `discs.c`, `DISC_ROWS` (`cc499418`) | Planned. V2.3 keeps its stock row geometry; `discs.c` isn't built for the M1 |
| Playlist Repair, and favourites repaired after an update | 1.9.9, 2.0.0 | `playlist_repair.c`, `QA_REPAIR_PLAYLIST`, `favourites_scanned`, `favourites_poll` (`e9e2cd40`, `7b15636c`) | Ported; device check pending for one part, the rest passed ([progress](m1plus-progress.md#unported-queue-round-1-dec-22)): a moved favourite has its heart again after Scan Folders. V2.3's Playlists page has no title widget, so nothing says Working… while it runs; the toast still gives the counts |
| Crossfeed | 1.9.9 | `crossfeed.c`, `POD_CROSSFEED` (`e9e2cd40`) | Ported; one listener heard nothing wrong, [feedback welcome](#untested-on-a-device-feedback-welcome) from a trained ear: heard on the 3.5 mm and 4.4 mm jacks and on Bluetooth headphones, gone on the USB DAC and a phone playing to the M1 |
| Wi-Fi names with escapes, and a rescan when turning Wi-Fi on joins nothing | 1.9.9 | `WIFI_NAME_CALLS`, `WIFI_RESCAN` (`e9e2cd40`) | Ported; [feedback welcome](#untested-on-a-device-feedback-welcome): a hotspot named with a quote and a backslash, its password holding a quote, lists, joins, rejoins after a power-off and forgets; with it the only saved network, turned on within 20 s of turning Wi-Fi on, it joins by itself |
| TagLib ID3v2 frame parsing | 1.9.9 | `patch_id3_frames` (`2b3769c5`) | Ported; device check pending. Ported with the V2.3 rebase: V2.3's `libtag.so` is V1.39's, so the Q2's three words apply as they are |
| Blank cover suppression after a local skip | 1.9.9 | `np_update_poll`, `NP_TICK` (`55058f95`) | Planned. Reproduce a blank cover on the M1 first, and close this if there is none. The Q2 arms the hold in its stock update wrapper; V2.3 follows its native refresh |
| Third-party components rebuilt from current releases (OpenSSL, curl, zlib, SQLite, libpng, BusyBox, wpa_supplicant, FFmpeg) | 2.0.0 | `tools/thirdparty.py` (`f5bae722`), `test/thirdparty.py` | Ported; device check pending for Tidal, AirPlay, lyrics and scrobbling, the rest passed ([progress](m1plus-progress.md#unported-queue-the-rebuilt-libraries-dec-23)). To check: each still connects and plays, shows or uploads |
| The Theme Store and store themes: the App Store's Themes tab, a card theme by name in Theme, its colours, fonts, pictures and motion, the format line on Now Playing | 2.0.0, 2.1.3 | `theme_pick.c`, `theme_fonts.c`, `theme_pictures.c`, `theme_motion.c` (`c00412de`, `acd94121`, `70e73064`), `netupdate.c`'s themes fetch (`TH_ROW`), 2.1.3's themes with a light and a dark look in one download | Planned. With the looks, after the accent picker. The M1's Appearance lists Minimal and Modern (`THEME_ROWS` 2) and builds no picker rows for card themes |
| USB Storage's export of the card's largest partition | 2.0.2 | `get_mountdev` (`ringnav_mountdev`, `system.c`) | Planned. V2.3's `get_mountdev` (`0x4d7cf0`) isn't hooked, so USB Storage gives the computer the card's first readable partition. On a card a Mac formatted with the GUID scheme, that is its small EFI one |
| Folder Album Cover's scroll keeping its cached covers | 2.0.3 | `FOLDER_MEMORY` (`mem_available_kb`, `chapters.c`) | Planned. Stock's folder scroll clears the image cache when free memory (`toolsGetSysMemFree`) is low, though Linux could give back memory it caches files in; the Q2 reads what is available instead. V2.3's site is at `0x53401c` |
| First-run Setup and System settings' Tips row | 2.0.0 | `setup.c` (`3461f616`, `ebe22bb3`, `f8f22961`, `44732387`), `settings.c` `tips_click`, `system.c` `shutdown_asked` | Planned. The Tips first. Setup's screens are the Q2's settings pages; `m1plus_setup.c` never opens it, and `tips_click` and the Tips row are under `#if !M1PLUS` |
| About's Credits row | 2.0.0 | `settings.c` `about_credits` (`6227d1fd`) | Ported; device check pending for its text in Light Mode, the rest passed ([progress](m1plus-progress.md#unported-queue-round-2-dec-24)). The last row of V2.3's About, in its own rows' widgets; the thanks name the M1 Plus |
| Startup Screen: a short video or a picture at power-on | 2.0.0, 2.0.8 | `startup_pick.c`, `startup_play.c` (`q2startup`), `BOOT_PICK` in `BOOT_HOOK` (`a35dfd7e`, `718a8f97`, `8817e0ff`), Display's Startup Screen row | Planned. 2.0.8 plays a clip where 2.0.0 played a GIF. The M1's Appearance has no Startup Screen row, and its boot hook finds no `BOOT_PICK` (`m1plus_startup_pick.c`) |
| Keyboard rework: bigger keys, one case key, and Japanese kana pages | 2.0.0 | `english_ui`'s T9 pages (`d8cff54f`, `41dc66f4`), `KANA_UI`, `language.c` | Planned. At 320 px, the kana pages after Languages. The M1 keeps V2.3's two T9 keyboards as before (`m1plus.py` `m1_english_ui`, `M1_KEYS`) |
| Card apps as Now Playing's source, and their station lists | 2.0.0 | `source.c`, `station.c` (`6dbe8336`, `da249e55`, `b02828e6`), caps word `source` | Ported; SomaFM and Internet Radio play, and Next moves on ([progress](m1plus-progress.md#device-pass-v0mxm-dec-27)). A station's heart is V2.3's `p_fav`/`p_unfav`, and passed in Light Mode too ([progress](m1plus-progress.md#device-passes-v0nqm-and-v0nzm-dec-27-28)). The volume over Bluetooth doesn't apply, as Bluetooth turns Wi-Fi off. The heart's 50 px box overlaps the art's lower right corner by 16 px; a station's art is its small centred icon, which the heart doesn't reach |
| Smart Wi-Fi's `wifiplay=1` and `wifi_hold=1` for card apps | 2.0.0 | `smart_wifi.c`, caps words `wifiplay` and `wifihold` (`5aff2e2a`, `914bd63b`, `4e979bd3`) | Ported; device check pending: with Smart Wi-Fi on, an app with `wifiplay=1` keeps Wi-Fi on while music plays, and a running one's `wifi_hold=1` keeps a connection that is up |
| Card apps' lists as Cover Flow | 2.0.0 | `2b7cd0ee` | Ported and checked on the device with Upcoming and Bandcamp ([progress](m1plus-progress.md#device-pass-v0mxm-dec-27)). Its fix for the list's keys after the covers close waits for a device check: from the covers, the back arrow or Previous, then again on the list, goes back a level each time. `addon.c`'s caps `covers`, `coverat`, `options`, `playernow`, and a finger held on the centre cover opens the app's options, as Play/Pause held does |
| Centred Now Playing filling the screen, on its cover's colour | 2.0.0 | `np_centred.c` (`0692b462`, `4e917d4b`), `NP_CENT_*` | Planned. The M1's Now Playing is its own page (`m1plus_np_view.c`), and the `NP_CENT_*` names are Q2-only |
| Bluetooth's Auto Reconnect row | 2.0.0 | `POD_BT_AUTO`, `BTAUTO`, `headset_bt_autolink` (`8d1e461f`) | Ported; device check pending. With Auto Reconnect off, restart and cycle Bluetooth. Check that a tap still links the saved device, then turn it on and repeat |
| Auto-shutdown's 15 min to 1 h times | 2.0.0 | `setsavepower_time`, `SHUTDOWN_*` (`cba09d3d`) | Ported; device check pending: on **Power**, 15 min to 1 h show under 10 min while Auto-shutdown is on and hide while it is off; 15 min stays chosen after a restart and powers an idle M1 off, dark, after 15 to 16 min, and not while a song plays |
| Very large pictures made by ffmpeg, not stock's decoders | 2.0.0 | `png_thumb`, `jpeg_thumb`, `toolsGetPictureInfo`, `toolsGetTidalPictureInfo` (`a98e3a2c`, `e3205bf6`, `fa398930`, `125921c1`) | Ported; device check pending for online covers, the rest passed ([progress](m1plus-progress.md#unported-queue-round-1-dec-22)). A downloaded file that is no JPEG or PNG, such as a sender's error page or a WebP, shows no cover (`m1plus_online_cover`); it showed the last local cover before ([progress](m1plus-progress.md#device-pass-v0mxm-dec-27)). A DLNA cover's address may have 1023 characters (`dlna_cover_address`); stock's library, as the Q2's, cuts it at 255. To check: a DLNA track's cover over 1024 px shows its own art, and one that can't be fetched shows none, never the last track's. Limits: a progressive JPEG over 2500 px, a PNG over 3000 px and a large picture inside a very long `.m4a` (from about 11 hours) show none, as a cover's ffmpeg gets 80 MiB. Chapters' ffmpeg, which decodes the file's cover as it probes, gets the file's MP4 index and 48 MiB (`chapters.c`): device check pending. To check: **Chapters** on a long `.m4b` with a 5000 px PNG cover lists its chapters, also while a large cover loads, and the player stays up |
| AirPlay covers only by the receiver's own names | 2.0.0 | `airplaySetArtcoverInfo` (`fb70d09e`) | Ported; device check pending. V2.3's `airplaySetArtcoverInfo` (`0x5d0f3c`) is hooked. To check, with a phone on V2.3's own AirPlay receiver: its cover shows, and changes with the track |
| A Tidal URL too long for the player passed over | 2.0.0 | `TIDAL_URL_COPY` (`aa1875a9`) | Ported; device check pending. `ringnav_tidal_url` takes the URL thread's `strcpy` at `0x51e4fc`. To check, with a Tidal account: a track still plays and skips. Only the emulator tests reach a URL that long |
| EQ: Export to SD /EQ | 2.0.0 | `peq_ui.c` (`0605570d`) | Ported; device check pending, in the shared M1 EQ page |
| Ratings and favourites carried on the card between Q2s | 2.0.0 | `ratings.c` (`8695ad7f`, `bb5bd8a7`) | Ported; device check pending, in the shared M1 build |
| A shuffle counting 1, 2, 3, View Queue in play order, Save Queue as Playlist, Cover Flow's Favourites card | 2.0.0 | `b2cfbac9`, `upnext.c`, `queue_menu.c`, `coverflow.c` | Ported; device check pending, in the shared M1 build |
| Wi-Fi transfer: no framing, and no `update.tar` to the card's top | 2.0.0 | `WEB`'s frame guard (`3bab9b3b`), `assets/web/q2cgi` (`423657ba`) | Ported; device check pending. The M1 takes the shared `WEB` and `q2cgi` changes, its `q2cgi`'s guard on `update.bin` and `update.bin.part` (`Q2CGI_FIRMWARE`) |
| A genre's albums before its songs | 2.0.4 | `GENRE_ALBUMS` (`59f76983`) | Planned. V2.3's `getAlbumByGenre` (`0x4ebfe4`) and `getMusicByAlbumAndGenre` (`0x4edbe0`) hold the queries; its genre page's navigation is still to be mapped |
| Battery voltage recorded on drops | 2.0.4 | `8e508fc5`, `3ef8db1f` | Ported; device check pending: after a drop of 1 or 2 % off the cable, one with the screen off, Export Log shows 3300 to 4300 mV beside the new rows |
| Recently Added albums and Tidal's sort order | 2.0.4 | `9cb9f6be` | Ported. The albums are checked on the device; Tidal's order (**Streaming → Configuration → Tidal Downloads**) has its device check pending. Its choice stays out of Backup & Reset, whose file keeps its layout |
| AirPods listening mode and battery levels | 2.0.4 | `18f742e3`, `5d71b23e` | Planned. Needs V2.3 page work and AirPods to check |
| Card theme marks, cover mask and overlay, cover spin, and a custom CJK font | 2.0.4 | `05424ffb`, `170b6570`, `21379246`, `9160b419`, `ab1f04ad`, `3b28f3e6` | Planned. The theme parts with the Theme Store, and `cjkcustom` after Languages. The M1 advertises none of these until each is checked on V2.3 |
| Shuffle pool fill in one pass | 2.0.5 | `SHUFFLE_FILL` (`a93c8864`) | Ported; device check pending. To check: with Shuffle on, a list of thousands of songs plays each once, and the next list too |
| V1.39 song, queue and cover row copies cut | 2.0.5 | `QUEUE_ROWS`, `DEQUE_STRINGS` (`5228ed5a`), `ROW_STRINGS` (`a52b6645`), `COVER_ROWS` (`0e387219`) | Unplanned: about 500 changed words of V2.3 to save a few small copies a song. The M1's `COVER_PUSH` already frees the cover task's copies, and an album artist's albums don't match V1.39's code |
| Night Listening | 2.0.6 | `10e3b32f`, `010b50a1` | Ported; one listener heard nothing wrong, [feedback welcome](#untested-on-a-device-feedback-welcome) from a trained ear: a quiet passage lifted on the jacks, Bluetooth and the USB DAC, with no click at a gapless change or a seek |
| Reduce Motion | 2.0.6 | `58e98458`, `SLIDE_START` | Ported; device check pending for the lock screen; Home's carousel, Cover Flow and Now Playing passed ([progress](m1plus-progress.md#unported-queue-round-2-dec-24)). Turn on **Appearance → Reduce Motion**: pages, Now Playing (also one already open), the lock screen, Home's carousel (knob, arrows, swipe) and Cover Flow move in one step. The queue and Home menu dialogs still slide, by their own assets |
| Q2 Pod's boot logo | 0.9.9 | `assets/boot-logo.jpg`, `tools/m1plus.py` `build` | Planned. It needs 320x480 artwork: the Q2 Pod logo is 320x375, so an M1 build without `--logo` keeps V2.3's stock splash. A card logo (`.q2/boot/boot-logo.jpg`, 320x480, `system.c` `logo_sync`) still replaces it but is unchecked on the device |
| Custom accent editor and per-theme accent memory | 2.0.6 | `fc0bb3e7`, `992c3732` | Planned. The first of the looks. The M1 keeps its accent cycle |
| Screen dim before off | 2.0.6 | `0a87610b` | Ported; device check pending for a tap, a knob turn and a button while it is dim; the dimming passed ([progress](m1plus-progress.md#unported-queue-round-2-dec-24)). To check: a tap then only wakes, and a knob turn or side button restores brightness and acts |
| Hide Track Info for Bluetooth | 2.0.6 | `cb2adf3b`, `BT_TRACK` | Planned. With the Bluetooth metadata publisher. V2.3 keeps stock Bluetooth metadata |
| Ask before a phone interrupts | 2.0.6 | `2c71ab69`, `BT_RECEIVE_OPEN` | Ported; device check pending. Refuse a phone during local playback and check the jacks after unplugging and reconnecting. Accept on a new link and check that the phone plays |
| Save at the last battery warning | 2.0.6 | `053715e2`, `LOW_BATTERY` | Ported; device check pending. V2.3's call in `on_wm_idle_status` (`0x4cf1d8`) goes to `ringnav_low_battery`. To check, off the cable, run the battery down while a long track plays: one auto-shutdown message, power off, and after charging the queue and the track's place are back |
| Paused seek target kept on the bar | 2.0.6 | `ddaea2ff` | Ported; device check pending. V2.3's Now Playing has no foreground handler, so the M1 binds its own, which also refreshes a Now Playing that a newer one covered. Check: pause, seek, open and close a dialog over Now Playing, and the bar stays on the target |
| Search rows' labels detached | 2.0.6 | `ded0cd67` | Planned. Reproduce it on V2.3 first, and close this if it doesn't show: `widget_vtable_on_detach_parent` has no symbol there |
| V1.39 sort speedups | 2.0.6, 2.0.7 | `SORT_DIGITS`, `CUE_SORT_PATHS`, `PINYIN_APPENDS` (`4207194f`, `3ee4aaf6`, `5a7ffe8b`, `122583bd`) | Ported; device check pending. To check: a folder of a few thousand numbered files lists in the same order as before, and Chinese folder names stay among A to Z by pinyin |
| V1.39 file listing and queue path speedups | 2.0.6, 2.0.7 | `DIRECTORY_STRINGS`, `M3U_STRINGS`, `DIRECTORY_FREE`, `QUEUE_ROWS`' size load (`1697d301`, `1cb16e3e`, `52e69400`) | Unplanned: two or three small copies a file, where reading the folder and the tags takes the time. The sites sit beside the M1's own patches of the same functions |
| Bluetooth Options page, with devices first | 2.0.7 | `2ce7afb6`, `btmenu_setting_row_build` | Ported; device check pending. Without its AirPods rows and Hide Track Info, which have their own lines here. To check: with Bluetooth on the page is the switch, Bluetooth Options, Scan now and the devices, and each row answers its own tap, also right after a scan; Quality and, with a headset linked, Bluetooth Headset Volume Control open from Bluetooth Options and Back returns to it; Headset Button Test names each button; and the headset's rows come and go as it connects and disconnects |
| Pairing prompts closed when the pairing ends | 2.0.7 | `6e8c2165`, `15084d6f`, `BT_PROMPT`, `BT_PAIR_CODE` | Ported; [feedback welcome](#untested-on-a-device-feedback-welcome) from a device that pairs with a code. To check: the prompt shows all six digits, Accept pairs and Cancel doesn't; cancelled on the other side, it closes by itself, once, also with the screen dark or locked; and again after Bluetooth was turned off and on with a headset linked. If the other side stays linked after a timeout, the prompt stays until answered, as on the Q2 |
| Song, length and playback clock on car displays | 2.0.7 | `2283d5c6`, `da41de01`, `patch_avrcp` | Planned. It patches `bluetoothd`, and V2.3's is V1.39's file. Needs a car or a display to check |
| Appearance on System, and grouped Playback pages | 2.0.7 | `a854e1d3` | Partly ported. Following upstream's pages by role. Appearance is on System, with its Home Screen, Status Bar (Style, Battery, Show Sample Rate) and Now Playing (Layout, Enlarged Album Art) pages; Time in Title, Show Wordmark and Show EQ need widgets V2.3's bar doesn't have. Playback has upstream's five groups, with Digital Output (V2.3's) and MQA on Audio Output, and Library & Folders has Show in Library and Tags & Sorting; the rows upstream has there and the M1 doesn't have their own lines here. Power has no Battery & Charging page, which would take Battery History off its first screen. To check: Back returns to the same row from three levels down, Appearance's rows follow a change made on a sub-page, and Enlarged Album Art holds after a restart |
| Now Playing's Show Status Bar, Fade Buttons and Coloured Background | 2.0.7 | `774da08e` | Planned. After the full-screen Centred. The M1 keeps one Now Playing row: Left, Centred and Centred 1.x |
| Card themes' page dots, later pages, layout lock, `switch stock` and status bar lock (`playing bar`) | 2.0.7, 2.1.0 | `f05286ad`, `4aed860a`, 2.1.0's `card_theme_bar_locked` | Planned. With the Theme Store |
| V1.39 kana in file names | 2.0.7, 2.0.8 | `a2b88d64`, `tools_fix_kana_combining_marks` | Ported. Checked on the device: in Folders, such a file shows its letter and plays. Still to check: a playlist and a favourite made before still open it |
| V1.39 library row copies cut again | 2.0.7 | `patch_library_rows` (`999fa134`) | Unplanned, with the row copies of 2.0.5 above |
| Tidal's playback, subscription and album requests over https | 2.0.8 | `TIDAL_HTTP` (`2fbee896`) | Ported; device check pending, as it needs a Tidal account. `TIDAL_HTTP_M1PLUS` makes V2.3's three `http://` addresses `https`. To check: sign in, open an album (its tracks list) and play a track |
| Bluetooth volume keeping ReplayGain, EQ and Balance | 2.0.8 | `mixer_volume`, `MIXER_VOLUME`, `MIXER_WORDS` (`58687c14`) | Ported. V2.3's `mixer_setvolume` (`0x4287a4`) calls `mixer_volume` for Bluetooth and USB DAC volume. Checked on Bluetooth: the volume, ReplayGain and the EQ. Balance has no effect there: V2.3's `set_devicevolume` (`0x4d75f0`) skips it when the output is Bluetooth. That waits for a check of Balance over Bluetooth on a Q2 |
| DLNA's stop off the player's thread | 2.0.8 | `dmr_mainscheduling`, `netservice.c` (`e48e8242`) | Planned. Reproduce the stall when DLNA loses its network first. V2.3 has no such symbol; its `dmrStopService` is at `0x4f15c4`. The start only with an address is ported (`DLNA_START`, `m1plus_dlna.c`) |
| Text, icons and covers drawn without a call a pixel | 2.0.8 | `raster.c`: `glyph_cache_lookup`, `lcd_mem_draw_glyph`, `blend_image_bgra8888_rgba8888`, `blend_image_bgra8888_bgra8888` (`c2fbc110`) | Ported. Checked on the device: the Library page is pixel-identical, and lists, covers and Now Playing look as before. Still to check: the lock screen, a wallpaper, and Chinese or Japanese names after a long scroll |
| Opaque covers decoded in the screen's pixel order | 2.0.8 | `stb_load_image`'s channel test (`b558679a`) | Planned. The row above draws a cover pixel by pixel until then. V2.3's `stb_load_image` (`0x68cf7c`) has no exact twin of the patched word: it decodes RGB to RGBA8888. Every reader of a picture's pixels must go by its format first |
| Keyboard: 35 extra layouts, Full Keyboard and Wheel Typing | 2.0.8 | `tools/keyboards.py`, `hangul.c`, `KEYBOARDS` (`4f9c941a`, `45e5e084`) | Planned. V2.3's keyboard page and its layout files are still to be mapped. `kb_cursor.c` (the space-bar trackpad, Wheel Typing, Hangul) looks up `panel`, a name neither of V2.3's keyboards has: each one's pages are its first child (`typing.c`) |
| An EQ preset's own output gain, Crossfeed, Surround and Width | 2.0.8 | `4b326146`, `123ed706` | Planned. Until then the M1 plays such a preset with its own output settings |
| Realistic Surround with its Listening Room | 2.0.8, 2.1.2, 2.1.3 | `surround.c`, `stereo.c`, `assets/surround` (`123ed706`, `4925e01e`), 2.1.2's Diamond Sound Engine (`stereo_dsp`), 2.1.3's Listening Room (`room_loader.c`, `POD_ROOM`) | Planned. Its convolver's cost on the M1 isn't measured yet |
| DAC Boost (+1 dB) | 2.0.8 | `DAC_HOOK`, `dac_no_boost` (`03c3851c`) | Unplanned: it is the Q2's CS43131 driver's, and the M1's DAC is an ES9069Q |
| V1.39 CUE and suffix speedups | 2.0.8 | `CUE_MATCHES` (`fb77da54`), `LISTING_SUFFIXES` (`3a625385`), `SCAN_STRINGS` (`f75e3e5c`) | Unplanned: as the file listing's above. The release's sorted row references (`c8e3bfd9`) and queue tables (`83ea585f`) are shared code, which the M1 already runs |
| The Wi-Fi chip off with Wi-Fi and Bluetooth off, the card reader's removal and the headphone clock wait | 2.0.8 | `Q2WLAN`, `patch_msc_remove`, `cs43131_shutdown` (`a89c421a`, `a40be55e`) | Unplanned. The M1's card reader module (`soc_msc.ko`), `rtl8733bs.sh` and `cmd_gpio` are the Q2's, byte for byte. Its Wi-Fi module (`rtl8733bs.ko`) is an older one, and whether it survives the unbind and rebind that `q2wlan` does needs a trial on a device. The headphone clock wait is for the Q2's `soc_aic.ko`; the M1's differs |
| Typing in a text field from a card app's keyboard | 2.0.9 | `typing.c`, `q2app`'s `typing=1`, caps word `typing` (`5080e611`) | Ported; device check pending. To check: with Devices' page open and a keyboard paired to it, letters, Backspace and Enter in a search box and in the Wi-Fi password box, and Esc and the arrows |
| Stereo Width, Smart Width and Dynamics, with their rows in Channels (a saved EQ preset's are above) | 2.0.8, 2.1.0, 2.1.2 | `stereo.c`, `peq_player.c`, `POD_WIDTH`, `POD_WIDTH_MODE`, `POD_DYNAMICS`, `settings_backup.c`'s `LAYOUT_DSP` | Ported; one listener heard nothing wrong, [feedback welcome](#untested-on-a-device-feedback-welcome) from a trained ear: each heard on the jacks, Bluetooth and the USB DAC, the width's slider by knob and touch while a song plays |
| The DSP Panel | 2.1.0 | `sound_panel.c`, `peq_ui.c` `sound_eq_toggle` | Planned. With Shortcut Gesture and Realistic Surround. `m1plus_sound_panel.c` stands in for it |
| Joining WPA3-only Wi-Fi networks | 2.1.0 | `tools/thirdparty.py` `WPA_WPA3` | Ported; [feedback welcome](#untested-on-a-device-feedback-welcome) from a WPA3-only network. V2.3's app has V1.39's security names, and its older driver (5.14 to the Q2's 5.15) has the same external SAE path |
| Sleep Timer's list of durations, with Custom and the last one remembered | 2.1.1 | `sleep_row.c`, `POD` key `SLEEPMIN` (`e52f7304`) | Planned. The M1's Sleep Timer is V2.3's page with its switch and two fields (`m1plus_nav_settime.c`) |
| Choosing Library Search's categories with the buttons, and typing in it with the wheel | 2.1.1 | `kb_cursor.c` `search_controls` (`a22e34bd`) | Planned. With the keyboard rows. The Library's Search row is ported and opens V2.3's Search |
| Headphone jacks muted while Receive Audio is idle | 2.1.1 | `patch_bt_receive` (`e26b4c8b`) | Ported; device check pending. Pause the phone for five seconds, then resume. Listen for hiss, a pop or a missing first note on each jack |
| "Reading folders…" on the first library scan | 2.1.1 | `SCAN_WHOLE` | Planned. It needs V2.3's word for the Q2's whole-scan flag, not found yet; its reads are left out |
| Blur, Popup Blur, Cover Flow's Blurred Background and Split Home's Full Cover | 2.1.2 | `cover_blur.c`, `POD_BLUR`, `POD_POPUP_BLUR`, `POD_CF_BLUR` (`5d45052d`), `POD_FULL_COVER` (`402511fa`) | Planned. Drawn for the Q2's 375 x 320. `m1plus_glass.c` stands in for it and `theme_blur_load` reads every theme's as off |
| Card themes' glass and raised controls | 2.1.2 | `glass.c` (`5ac33db8`), `card_theme_raised` (`5d45052d`) | Planned. With the Theme Store, after Blur. `peq.h` answers 0 for both on the M1 |
| Compact's inset album covers and its album header with track numbers | 2.1.2 | `card_theme_album_px` (`eb858c5f`), `album_header.c` (`5318fd2b`) | Planned. With the Theme Store and `discs.c` |
| Show Action Covers | 2.1.2 | `POD_CF_CARDS` (`1dd04e0e`) | Planned. Display's Cover Flow rows are the M1's own page (`m1plus_nav_display.c`). The shared code reads `CFCARDS`, so only the row is missing |
| A card app reading and changing the stereo effects | 2.1.2 | `addon_eq.c` `dsp_request`, caps word `dsp` (`3d4820aa`) | Planned. With the stereo effects. The M1's caps leave the word out and its `.eq` file answers `dsp` as a bad line |
| Smooth Crossfade | 2.1.3 | `POD_XFADE_SMOOTH`, `show_smooth_crossfade`, `peq_player.c`'s `XF_SMOOTH` | Planned. The M1's player has the curve with the shared code. Its key isn't read, and the row under Crossfade is missing: Playback's page is the M1's own (`m1plus_nav_audioset.c`) |

Ported since, and passed on the device:
- Network Update, with its update notice, SHA-256 checks and resumable downloads, and the App Store's SHA-256 check of
  an install ([progress section 133](m1plus-progress.md#133-200-m11-dec-15)).
- Cover Flow's flick gestures and position scrub, the settings restack, Battery History's place on Power, the USB
  charging guard with USB DAC Charging, and stock's Chinese text in English
  ([progress section 119](m1plus-progress.md#119-device-pass-v0a5m-the-large-items-round-dec-7), its fixes in
  [section 121](m1plus-progress.md#121-device-pass-v0a8m-the-v0a5m-passs-fixes-dec-7)).
- Now Playing's Centred 1.x layout ([progress, the 2.0.7 sync](m1plus-progress.md#upstream-207-sync)).

Closed without a port: the FLAC fast paths (the user's decision,
[progress section 118](m1plus-progress.md#118-the-large-items-round-u16-u26-u36-u41-dec-6)); Videos in Folder view, Photos,
Internet Radio and the built-in games, which upstream removed; HiFi Music, which V2.3's Home drops; and three that V2.3
does itself: Date & Time's 24-Hour row, no AT command poll on a USB serial adapter, and no Tidal boot worker to park
([Tidal](#tidal)).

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
`IDLE_WAIT`, `CMD_DONE`; demo's paced scheduling, `MAINSCHEDULING_CALL`, stays V2.3's by the user's decision), the
press and natural-change timing with Previous's restart ask (the jacks' natural start came later: V2.3 mutes it at
`0x5d7134` for the M1's player type, `START_MUTE_CALL`), a USB DAC across a gapless change (`ao_init`,
`USB_BUFFER`), the Bluetooth resampler's carry (`rs_open`), and the watchdog on release builds with Add to Playlist's
long count.

Ported in round 1 and passed on the device ([progress section 90](m1plus-progress.md#90-unported-round-1-nov-14)):
playlist allocation and deletion, an .lrc's UTF-8 test, the stale press backstop (`stale_heal`; `stale_note`,
`LOOP_PRESSED` and `WHEEL_LOG_HOOK` stay the Q2's), long multi-value genres, and the player's
`MEDIA_INFO_NULL` and `FLAC_META_EOF`.

Ported and passed on the device earlier:
- The iPod UI: ipod-ui Phases 1 to 5, first released in 1.7.0-m1.1
  ([progress section 89](m1plus-progress.md#89-phase-6-170-m11-the-ipod-uis-first-release-nov-14)). The looks
  left open are in [m1plus-ipod-ui.md](m1plus-ipod-ui.md)'s Aesthetics queue.
- Display's sub-pages (Appearance, Coverflow and Controls): ipod-ui 4.3
  ([progress section 66](m1plus-progress.md#66-phase-43-the-settings-pages-nov-6)), then 4.5 and 4.6.
- View Queue off Shuffle opens V2.3's queue (`dialog/playqueue_dialog`), which fixed G1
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

Found on the device, not fixed yet unless its entry says so:
- **G2. Now Playing shows a refused track.** After the player refuses a file (the oversized copy in
  section 54), Now Playing's position and the album list's highlight move to it while the previous
  track keeps playing. Cosmetic.
- **G5. View Queue's playing row restarts the song.** Upstream's design, not a fault of the port: a tap on the playing
  row of Now Playing's queue ("List Play") starts an ordinary song again, as stock does. Only a song that holds a place
  (`resume_held`: a long or spoken one, not near an end) plays on, and Now Playing opens (`VIEW_QUEUE_RET`'s branch in
  `ringnav_start_queue`). Seen in round 2's pass. Still to check: that the dialog closes for a song that holds a place.
- **G6. Paused, the player's command thread wakes about 20 times a second.** Round 2 brought the main thread from
  20 to 1 a second, but the command thread rose from 11 to 18 (jack) or 21 (USB), in step with demo's 20/s polls.
  Stopped, the whole player wakes 3 times a second. Round 2's pass. It stays: the fix would reverse the user's
  decision to leave demo's paced scheduling stock's (Nov 15).

G3 (a natural change onto a FLAC cut after STREAMINFO stalled) is fixed: `EXIT_HOLD`, round 2; skipped in 0.37 s on
the device.

## Ported, not yet checked on the device

These are on the M1 and pass the suites, but the passes so far had nothing to check them on:
- **CD Ripper's pages with Knob: Navigation** (`cdripper_page`, `searchcdripper_page`, `e47f232`): no
  CD drive at hand.
- **A card app ending before USB storage takes the card** (`usbmode_page_init`, `5efb249`).
- **Ogg and Opus covers, a CUE track's file tags, WebP art and a folder rescan's refreshed tags**
  (`GRID_COVER`, `PLAYER_COVER`, `ID3_PATH`, `SCAN_REFRESH`): the card has none of these files.

## Untested on a device: feedback welcome

Tidal, AirPlay, DLNA, USB CD drives, WPA3-only Wi-Fi, Wi-Fi names with symbols, Bluetooth pairing by code, MQA files with the sound effects and keeping scrobbling logins in Vault are untested with the current port: its changes to them pass the
emulator tests, but nobody has tried them on an M1 Plus. The sound effects have had one casual listen. If you use one, feedback is very welcome, whether it works or not. These are the
parts most worth trying:

| Feature | What to try |
|---|---|
| **Tidal** (needs an account) | Sign in, play a track and skip. Open a playlist, an album or your favourites with more than 50 tracks: the list goes past 50. With **Knob: Navigation**, move around the store's pages by the knob. Skip while a song loads, and start a local song then: only the last one asked for plays. Now Playing's ⋯ has V2.3's own rows. Then the songs kept, Tidal Downloads and **Download Playing Songs** (the Tidal row above) |
| **AirPlay** (the M1 as the receiver, from a phone) | The phone connects and plays. The cover shows, and changes with the track |
| **DLNA** | A track plays and skips. One with a cover over 1024 px shows its own art, never the last track's |
| **USB CD drive** | A disc plays, its names are found, and a rip finishes with the right titles, including names with quotes or accents. The message at the end is readable in Light Mode. With **Knob: Navigation**, CD Ripper's pages work by the knob |
| **WPA3-only Wi-Fi** (a router set to WPA3, not WPA2/WPA3) | The network joins from the Wi-Fi list with its password, and joins again by itself after a restart |
| **Wi-Fi names with symbols** (a network or hotspot with a quote, a backslash or spaces in its name or password) | It shows its real name, joins, joins again by itself after a restart, and can be forgotten |
| **Bluetooth pairing by code** (a device that shows a six-digit code) | All six digits show. Accept pairs and Cancel doesn't. Cancelled on the other device, the prompt closes by itself, also with the screen dark |
| **Sound effects** (a good ear and headphones) | Crossfeed, Stereo Width, Smart Width and Dynamics (Playback > Channels) and Night Listening (Playback > Volume), on the 3.5 mm and 4.4 mm jacks, Bluetooth and a USB DAC: each does what its name says, with no click at a song change or a seek. A USB DAC plays without Crossfeed |
| **MQA with the sound effects** (an MQA file, with V2.3's MQA setting on) | It plays as MQA with the effects off. With Crossfeed on, say whether it still shows as MQA and whether it sounds right |
| **Scrobbling logins in Vault** (the card app Vault, and a ListenBrainz or Last.fm account) | With your logins in `scrobble.ini` and a listen to send, **Upload Scrobbles**, then **Remove** at the prompt: the file keeps `SECRETS=1` in place of the login. After another listen, **Upload Scrobbles** still sends it |

Please [open an issue](https://github.com/jtliang24/q2-pod/issues). Say which version you have (**System → About → CFW. Version**), what you did, what you expected and what
happened. Leave out any account details.

## Test cases that need V1.32 code

These features run on the M1, but a few of their suite cases can't run there:
- Folder Root's open and Back, and Go to Folder's, through stock `folder_back`. V2.3 keeps one history
  stack, `yoffset_rowsave` and `m3ufile_path`, where the cases read V1.32's history globals.
- Shuffle Songs being one-shot. V2.3 has no `config_playmode` symbol to stand for the user's mode
  choice.

## Notes

### Now Playing's owners and pages

`compact_now_playing` opens the page of `media_owner()` (progress 72), with these left as they are:
- **A video (owner 4) keeps the local path.** It has no Now Playing of its own to open, so Hold Return and Home's row open `playing_page` as before.
- **Hold Return again, to go back,** is reachable on a device only from Radio's page, by the held chevron. The chevron is hidden on the local and Spotify pages, and Previous's hold skips both. The suite checks those two by a direct call.
- **Spotify's page has no heart, More, lyrics, info, visualizer or big cover,** and its Mode icon is static: neither backend's contract carries them (progress 71).
- **The Theme's glyph and bold title do nothing on the M1.** It has no on-page `img_playstate` and no bold font (`BOLD_RANGES` is empty), so `np_view_theme` reaches only the album.
- **V2.3's VOLUME page closes 3 s after it opens,** with no check of what is happening on it. That's stock's timer (`0x47e458`, in `dialog_volume_dialog_init`). Cancelling it in `vol_paint`'s page 2 branch would keep the page open, if that is ever wanted.

### Games

The built-in games were Q2 only from Phase 4.8 of the iPod UI port
([m1plus-ipod-ui.md](m1plus-ipod-ui.md), progress 85 and the roadmap's
[Q2-only list](m1plus-roadmap.md#already-q2-only-by-design)). Upstream 1.9.7 removes them
(`b21be27f`). The Library and Home Shortcut can open the card-only Games chooser on Q2.
The M1 shows Games in Library when the card has a game and lists games by name in the Shortcut picker.
Full-screen apps use the V2.3 touch and key protocol documented in [Card apps](internals.md#card-apps).
The published [Arcade](https://github.com/lampsonlnguyen/q2-arcade) app requires the Q2's framebuffer
and key mapping. Its M1 compatibility needs changes in the app.

### The extra time zones

The M1 takes upstream's 43 time zones (`TIMEZONES`; 45 rows with Automatic and the caption). V2.3's `select_timezone`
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
zone counts, so they stay. V2.3's zone rows start at row 2 (Automatic, then the caption) and hold their own label and
tick (`TZ_ROW`). V2.3's 27 zones are upstream's first 27, so a saved zone keeps its meaning.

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

### Books and Videos

1.9.0 deletes `books.c` and the video player (`535b6d10`, `db445835`): Books and Videos are card apps now, and the M1's Library
follows (`38529771`), with no Books or Videos row. The published binaries load their dependencies from the M1's userland, but
their full-screen code requires a 320×375 framebuffer, where the M1's is 320×480. The display and controls belong in the
[Books](https://github.com/lampsonlnguyen/q2-books/releases/tag/v2.1.6) and
[Videos](https://github.com/DiamondBond/q2-videos/releases/tag/v1.0.4) apps.

### SyncLink's keys

Eddict Player's play/pause and track keys pass the Buttons lock with the screen off. V2.3 posts them as stock does:
`on_wm_idle_status` sends 213, 214 and 215 as a press and a release through `main_loop_post_key_event` (`0x697f9c`), and
`on_wm_keyup_fun` drops them dark, locked, in a mode other than 1 (`0x4cdce4`). The poster is hooked with upstream's
`ringnav_post_key`, and the M1's `ringnav_input` clears `keylock_flag` around a matching event's dispatch, then restores it.

### A card app's own icon

A card app shipping `icon.png` or `icon-40.png` shows it on its Streaming row (#88). The M1's Q2 Pod page rows take
`addon_icon`: the 40 px `icon-40.png` drawn 1:1, else `icon.png` scaled down to the row's 40 px box, else the shared
`stream_app`. The Library's Apps rows have no icons, as upstream's.

### Play/Pause's hold

1.4.5 moves Play/Pause's and Return's long press to 700 ms (`HOLD_KEYS`, in V1.32's `input_device_status`). V2.3's AWTK keeps
one key-long timer for all held keys (`0x6a8aa0`), which fires a press held 1000 ms. The M1 looks every 50 ms, and the press's
time test becomes `ringnav_hold_wait` (`m1plus_nav_back.c`): Play/Pause, and Previous where it is Return, fire after
`KEY_HOLD_MS` (700 ms), every other key after 1000 ms (Previous on Now Playing included), and Power still once a second. The
hold menu also opens with a touch long-press, unchanged.

### q2remote's demo log

`LOG_HOOK` sends demo's output to `/tmp/q2-demo.log` on `--dev` builds, in its own 8 MB tmpfs (1.8.9), which `q2remote.py log`
reads. V2.3's `S90play` demo loop matches the hook's text, so `--dev` M1 builds take it as the Q2's do; `hciplayer` still logs
through its wrapper. Release builds keep `q2-demo.err`.

### An artist's albums tab

V2.3 has no `toolsQueryContentDbTable`, and needs none: `getAlbumByAlbumArtist` (`0x4eb724`) runs its query through
`toolsQueryDbTable`'s `jalr` (`0x4eb7ec`), which `ringnav_library_query` already rewrites, so 1.2.9's rewrite is native on the
M1 (pinned in `test/m1plus/build.py`).

### Folder's roots without OTG

Without a drive, the Q2 lists the card alone. V2.3's `load_rootfolder` (`0x4dbd88`) lists SD, OTG (`/mnt/usb`) and CD Library
(`/mnt/mmc/Ripper`) whatever is plugged in, so the M1 hooks it (`ringnav_folder_top`, `m1plus_nav_folder.c`): with no drive
(`g_otg_status`) the OTG row's bytes swap with CD Library's and the last row is erased. CD Library stays.

### The Wi-Fi transfer page

The M1 takes the Q2's page: V2.3's `/usr/share/web` files patched with `WEB`'s table (English, folder uploads), titled
"Shanling M1 Plus".

1.8.1's `q2cgi` replaces the five stock CGIs (`usr/share/web/cgi-bin/{create,delete,list,download,upload}.cgi`),
which build shell commands from the request and pass a name with `$(...)` or a backtick to `system()` as root.
V2.1 shipped the same five, so the M1 had the same hole while Wi-Fi transfer ran; its `build()` now swaps all five.
2.0.0's `firmware()` guard refuses uploads over the card's `update.tar` and `update.tar.part`; the M1's `q2cgi`
names `update.bin` and `update.bin.part` instead (`m1_q2cgi`, `Q2CGI_FIRMWARE`).

### The rip-complete toast

V2.3's `rippercompleted_dialog` used the same black-box art as the toast (`confirminfo_bg`), so in Light Mode its flipped
text could sit dark on black, as the toast's did before progress §83. Its tree differs from `msginfo_dialog`'s (an OK button
over the art, the art in one state), so `msginfo_dialog`'s rewrite didn't apply. A `REWRITES` entry
(`tools/m1plus_ipod.py`) now draws the box in styles (black, V2.3's `#666666` edge and its corners) and keeps the OK button,
size and place. It shows only after a CD rip.

### CD Ripper's disc names

A fault in V2.3's own code (V1.39 has no CD Ripper): the rip thread put a disc's titles, which come from gnudb and
MusicBrainz over plain HTTP, in double quotes into the `ffmpeg` command it runs as root, and copied them into fixed
buffers. `patch/m1plus_cd_rip.c` (`CD_RIP`) single-quotes every name in that command and in the `pgrep` that finds the
`ffmpeg` again, writes `:` for a command that doesn't fit (that track is passed over, as when `ffmpeg` fails), and cuts
the title and the folder's album at 127 bytes between characters; the tags keep the whole names. It's checked in the
emulator tests only: a device check needs a USB CD drive.

The same code copied a disc's names into fixed buffers elsewhere with no bound: gnudb's "Artist / Title" into two of
0x40 bytes each time it is split, and names from gnudb and MusicBrainz into the 0x80-byte fields of a disc's details.
`CD_RIP` cuts those at 63 and 127 bytes between characters. The details and the list still show what they showed whole,
the list at any length, but MusicBrainz is searched and matched with the 63-byte cut, so a disc whose title or artist is
longer finds no match. Device check, with a disc: its details and list show the names, and MusicBrainz's cover arrives.

A reply also wrote outside buffers two other ways. gnudb's `TTITLE<n>` and `EXTT<n>` index an array with `n` unchecked,
and fewer `EXTT` lines than titles made V2.3 free, and clear, past the `EXTT` array. `CD_RIP` passes over a line whose
`n` isn't 0 to 98 and gives `EXTT` an array of every track. Two MusicBrainz lookups, by release id and by name, and the
request for a release's cover printed their path into 0x100 bytes of stack; it is cut there. Device check, with a disc:
its track list shows every title, MusicBrainz's search still answers and its cover arrives.

### Set Time Manually

V2.3's `datetime_page` has two text-selector views in a `slide_view`; it isn't the Q2's `manualtime_page`. In Knob: Volume
the knob turns the volume there. In Knob: Navigation the setting editors take it as upstream's do `manualtime_page`
(`m1plus_nav_settime.c`): the knob turns the outlined field, Centre moves to the next, and on the day presses Return, which
sets the clock. Its row is greyed while Automatic Time Set is on, so a device check needs that setting off.

### Tidal

V2.3 makes a URL worker for each request (`0x51dd38`, from `get_tidal_trackurl`, `0x513ed8`), so there is no boot worker polling
a start flag to park, as 1.4.5 does on the Q2, and no Baidu Pan. The suites run that worker with mocked network and thread
calls; a live start, change and stop still needs a signed-in account.

Card apps' URL queues play through the same start, hooked as `ringnav_tidal_track`. A Tidal song goes on to stock's routine:
the suites check the same calls, order and stores as V2.3's own. An app's song first ends a worker still fetching, as stock
does before its next (`tidal_fetch_end` in `m1plus_tidal.c`: `playurl_id` cancelled, joined and cleared, `onlinewait` down),
then sends its URL to the player and sets what the worker sets after its start (`tidal_url_started`). The URL never goes into
the song's record, as stock's worker writes its own, since V2.3 saves that path and sends it to SyncLink.

V2.3 detaches each worker, so one it cancels at a skip runs on to its next cancellation point, perhaps past the start of the
next song's. `tidal_worker` in `m1plus_tidal.c` holds the worker whose song is still wanted, under a lock of its own: the
worker's heart, its queue row's path and its end (`TIDAL_WORKER_CALLS`) are made only while it is that one, so a late one
starts no advance, pauses nothing and leaves the newer one's `playurl_id` and `onlinewait` alone. `onlinewait` is raised when
the song is asked for, not by the worker. The stop with Wi-Fi gone clears `playurl_id` too (`TIDAL_OFFLINE`).

A played Tidal song is kept on the card as on the Q2 ([Tidal cache](internals.md#tidal-cache)). The worker's call of the
player (`0x51e260`, `TIDAL_START`) goes to `tidal_worker_play`, which passes the id in the worker's own request
(`/tracks/<id>/`), so the file is the song its URL is of whatever its queue row holds by then; without a whole id the song
only streams. A worker whose song is no longer wanted starts and saves nothing: `tidal_play` looks last right
before V2.3's start, which mutes the jacks and takes the start seek ahead of its first cancellation point. V2.3's other caller (`0x50142c`), HiFi
Music's, goes through `tidal_start` with no id, and its songs aren't kept. The
store pages' knob rows are in (`m1plus_contexts.inc`), unchecked without an account.

Now Playing's play button (`0x53ca54`) asks the player how much of an online song is buffered (`mclGetCacheBuffer`) and has the
loading picture in its place at 0. The player buffers no file, so `tidal_cache_buffer` (`TIDAL_BUFFER`) answers 100 for a song
that plays from the card, as `tidal_from_card` was set at its start.

V2.3's queue row holds Tidal's image id, not a picture file, so `tidal_cover_thumb` fetches the 640 px picture with stock's
`tidalDownloadImage` (`0x518114`) once a FLAC's copy is on the card, for `tag` to put in it. Songs of one album saved in a row
share one fetch. A failed one leaves the copy without a cover. Copies made before this keep none until they are saved again.

Home's art takes the playing Tidal song's cover from Now Playing's file (`/tmp/album_tidal.jpg`, type 7). `tidal_cover_get` keeps
the image id the cover thread asks for (`TIDAL_COVER`, `0x4dfc6c`), and `tidal_home_cover` gives the file only to that image's songs.

**Tidal Downloads** is a row on the M1's own Streaming page (`streaming_open`), after the card apps, with the page, the switch
and the order of the Q2's. **Download Playing Songs** has no stream thread to ask, so `tidal_poll` runs V2.3's worker itself
(`tidal_ask` in `m1plus_tidal.c`), on a thread with a queue row of its own on its stack, while no other worker runs. Its
handle is in `playurl_id`, so whatever ends a song's worker ends this one. The answer is Download All's by the worker it comes
from, never by its id: `tidal_answer` saves the song and goes on past the worker's ending (`TIDAL_ALL_RET`, `0x51e320`), and
the worker's heart and path writes are skipped. A worker ended before it answers is asked again at the next pass. An expired
sign-in gives no URL: V2.3 renews one only as Tidal's own page opens, and nothing here does.

1.5.0 loads Tidal's playlists, albums and favourite tracks past stock's first 50: the three list
threads run once a page and the hooks set the page's flag after the last. V2.3's playlist and album pages wait for
`tidaldetail_thread_run`, so the two threads' done stores (`0x518590`, `0x5194e8`) are nopped (`TIDAL_PAGE_DONE`). The
favourite-tracks thread has no flag: My Collection parses once `pthread_kill` says the thread has ended (`0x4c99f8`), so the
hook's last page is the thread's end. Unchecked on a device (no Tidal account).

The device check needs a signed-in Tidal account.

### Directory markers

The M1 builds upstream's `library_scope.c`, and its `MUSIC_WHERE` carries `LIBRARY_SCOPE_TOKEN`: a `database.ignore` or
`database.unignore` marker hides or restores a folder's songs in the Library, Era and stored library lists after Update Local
Music, beside the M1's spoken-word and hidden-folder filtering. Indexing and explicit playlists continue to use their existing
rules.

### Automatic scrobble uploads

`ringnav_sleep` runs `scrobble_auto` on the M1 too, so `[SCROBBLE] AUTO=1` in an existing configuration uploads by
itself, and `ringnav_netservice` shows the Automatic Uploads switch while an upload is possible. The M1 has no Smart
Wi-Fi, so an upload waits for a link. Link Last.fm stays the Q2's. A live upload needs an account.

### Simple EQ's Presets shortcut

The M1's Simple EQ takes upstream's three buttons (Enabled, Presets and the small R box) at 320 px, from
`m1plus_peq_simple.inc`: 130, 96 and 52 px wide, 12 px in from each side. The wheel's order is tabs, Enabled, Presets, R, then
the three sliders; Presets opens Advanced's Stock presets, and Return or a pick comes back to Simple.

### Card apps' library update

1.5.9's request file (`/tmp/q2-<id>.library`: Update Local Music and the app's own playlist import) is
answered on the M1 as on the Q2, and the caps the apps read include `library`. The scan is V2.3's
`dialog/scanmusic_dialog` (`SCAN_DIALOG`) with sixteen zero bytes as its context, a whole quick scan. The import reads
V1.32's Playlists class (`0xf00b`) and patches `importPlayList`'s listing call (`M3U_DIR_CALL`, `0x4efafc` on
V2.3), listing only the request's files, under the watchdog's long count (progress 90). A request waits until
every open window is one that holds no library records (`library_safe`): the list has V2.3's page names, with the
M1's Streaming page, and not `screensaver_page`, which V2.3 names both its lock screen and that setting's page.

### Night Shift

1.6.0's Display row warms the screen (`nightshift.c`): while it is on, the screen's lcd `end_frame` is replaced by `night_end`,
which warms the frame's dirty rect in `lcd_mem` (`LCD_OFFLINE_FB`, `LCD_DIRTY`, `LCD_LINE_LENGTH`; `offsets.inc`). V2.3's `lcd_t`
and `lcd_mem_t` are V1.32's, and its 320x480 panel is portrait where the Q2's buffer is 375 x 320, so the M1's rows are 4 x
320 bytes. `night_paint` runs on the M1, the setting is read at boot in V2.3's `config_init` (`m1_gapless_read`), and Display's
row sits on the main page after V2.3's four rows, before Appearance, with Brightness's icon. The tint passed on the
device (§112).

### Enlarged art's reset default

1.5.6's Q2 build changes its default `COVERMODE` from 1 to 0 in the reset config. V2.3's own reset `config.ini` already says
`COVERMODE=0`, so the M1 ships it as stock's (`test/m1plus/build.py` pins it); existing saved settings are unaffected.

### Classic

1.6.7 has three built-in themes: Minimal, Classic (index 1: 1.6.5's Classic Light, `assets/themes/classic-light`)
and Modern (index 2: 1.6.4's Classic). Classic boots its own geometry sets: `theme_boot` rewrites V1.32's row immediates (`boot_sites`, from
`ipod.json`) where a set differs from SET0, and its asset pages load as the set's own copies. With it come its
bar and battery art (`tools/art.py`), its face (`CLASSIC_LIGHT_RANGES`), Split's pane (`home_pane_read`), Library
on Home (`home_library`, stock's `on_home_music_onclick`), Row Preview, Row Art and a song row's empty artist line
(`SONG_UNKNOWN_CALL`). The M1 builds Minimal and Modern only (`tools/m1plus.py` `m1_themes`, the themes on SET0
alone) with no boot sites, and a stored `THEME` 1 is Modern there, as 1.6.4's Classic was. Porting it needs V2.3's
row immediates for each set, its pages' copies at the M1's sizes, and the pane and Library on Home in portrait.

These parts of upstream's Classic wait for it, and have no row of their own:
- Search, the sleep timer and the date and time forms (1.6.8 to 1.7.0): `dialog_search_dialog_init`,
  `systemset_sleepshutdown_page_init`, `systemset_manualtime_page_init`.
- Its painters for Quick Settings, the dialogs, Playlists and the lock screen (1.6.8 to 1.7.0): `AB_X_CALLS`,
  `TABLE_LOAD_CALL`, `batch_get_selectitem`, `ab_x`, `PLAYLIST_KEYUP_ADDR` (`pl_dress`). Modern's are ported (progress 82).
- Home's Streaming pane (1.6.8 to 1.7.0): `home_streaming`, `stream_rows`, `on_home_stream_onclick`, `STREAM_BG`.
- Show Wordmark (1.8.4): `show_q2pod` (`0bbf0535`), its bar's.
- The Cover Flow to Now Playing landing (1.8.5): `coverflow_land.c` (`5733fa86`, `4ae24ac4`), `coverflow.land`, and Quick
  Settings closing on Return or Centre during its flip (`73907692`). The file compiles into the M1 build.
- Its status bar on the USB screen (1.8.5: `86df4701`, `6b92d665`) and its battery % centred on the icons' row (`2338a377`).
- The Classic Modern theme, the flat look over Classic (1.8.9): `assets/themes/classic-modern`, which `m1_themes`' `SET0` filter
  leaves out with Classic.

### Playlists, Podcasts and Audiobooks as Shortcuts

1.6.5 and 1.6.7 add three Shortcuts (stored values 7 to 9): Playlists opens the Library's list, Podcasts and Audiobooks the
card's folders. Since 1.9.4 the Shortcut row opens a picker (`shortcut_pick.c`): on the M1 it lists Favourites, Shuffle, Rated
Albums, Playlists, Artists, Albums, Podcasts, Audiobooks, Sleep Timer and None, then the card's apps and games.
A stored Games, or no key, reads as Favourites. Card apps and games are chosen by id (`SHORTCUT_APP`),
shown while the card has them. Playlists opens V2.3's `playlist_page`, and Podcasts and Audiobooks open the folder view's entry, as the Library's
rows do. None hides Home's Shortcut row, and Carousel keeps its card.

