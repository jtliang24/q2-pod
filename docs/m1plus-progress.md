# M1 Plus port: work done and why

This is the history of porting Q2 Pod to the Shanling M1 Plus (firmware V2.1): what was changed, in
what order, and why. It runs from the feasibility study on `main` to firmware verified on the device.
What is left is in [m1plus-roadmap.md](m1plus-roadmap.md). The hardware and firmware analysis is in
[m1plus.md](m1plus.md).

Commits are listed oldest first. Where a commit's message gives its reason, that reason is
summarised. Where it doesn't (several early feature commits have a subject line only), the purpose is
inferred from what the commit changed and is marked *(inferred)*.

## Timeline

| When | Stage | Commits |
|---|---|---|
| Oct 15–16 | Feasibility study, on `main` | `ac5a498`, `09020b6`, `b229c24` |
| Oct 16 | First port: every part of Q2 Pod given an M1 Plus path | `09dba3a` … `31b83db` |
| Oct 16 | Correction pass: V1.32 assumptions found and replaced with V2.1's | `c404855` … `17e143b` |
| Oct 17 | Completion and M1 Plus support in the tests | `e6032d4` … `68358fe` |
| Oct 17 | Review, then honest tests and tooling | `2aa5185` … `7893fb5` |
| Oct 17 | Assumptions turned into checks | `bed13e5` … `028a13e` |
| Oct 17 | V2.1's whole demo under emulation | `9ab2a38` … `72c3310` |
| Oct 17 | First device test, then fixes from it | `75bc4b3` … `d2fbfe5` |
| Oct 17 | Keys in the emulator, second device test | `c265690`, `15f52d2` |
| Oct 17 | A Back button replaces the edge swipe, third device test | `117bbc9` … `82c2866` |
| Oct 18 | An artist's albums on V2.1 | `063416d` … `944ac29` |
| Oct 18 | Previous is a media key again | `47ee97e` … `3f74f4c` |
| Oct 18 | The roadmap's small fixes | `5b7bb1d` … `994451b` |

The branch leaves `main` at `b229c24`. There are 85 commits on `feature/m1plus-port`.

## 1. Feasibility study (on `main`)

- **`ac5a498` M1 Plus porting document.** The first version of [m1plus.md](m1plus.md): a study of
  whether Q2 Pod could run on the M1 Plus *(inferred)*. Both players are Ingenic X2000 devices running
  the same AWTK-based `demo`, `hciplayer` and SQLite stack, so the payload approach (patch `demo`, append
  code, hook functions) should carry over. The differences that shape the port:
  - a 320x480 portrait screen instead of the Q2's 375x320 sideways one;
  - a touchscreen and a knob instead of a touch wheel;
  - no Return key;
  - a different DAC.
- **`09020b6` versioning.** Pins the port's base to an upstream Q2 Pod release (v1.2.1 at the time).
  That gives a fixed set of features to carry over.
- **`b229c24` further exploration.** Expands the study into the porting plan, which covers:
  - how `update.bin` is packaged (a plain tar of kernel, rootfs and an MD5 list);
  - the input devices and their key codes;
  - the display geometry;
  - the list of hooks and V1.32-only call sites to re-point.

  It is the branch point.

## 2. First port (Oct 16)

Each part of Q2 Pod got an M1 Plus path, mostly behind `#if M1PLUS` so the Q2 build stays as it was.

| Commit | Change | Purpose |
|---|---|---|
| `09dba3a` | q2boot, q2remote and q2video for M1 Plus | The helper programs assumed Q2 hardware *(inferred)*. q2boot reads Play/Pause at boot for the Rockbox dual boot, and the M1's key is `KEY_PLAYPAUSE` (164), not the Q2's 108. q2video checked for a 320x375 framebuffer and rotated video for the sideways screen. |
| `2f14003` | `flake.nix` devShell | A reproducible toolchain (clang, lld, squashfs-tools, Python), so builds don't depend on the host *(inferred)*. |
| `a1ac12f` | `hciplayer` and the PEQ patch for M1 Plus | V2.1's `hciplayer` is a different binary. `tools/peq.py` gained per-firmware profiles (the EQ descriptor, VBR scan, rate gates, seek slot, ID3 calls) chosen by the binary's SHA-256, so the PEQ and ReplayGain patch the right addresses. |
| `6cca35f` | Portrait 320x480 geometry without corner insets | Every payload page was laid out for the Q2's 375x320 rounded screen. `offsets.inc` gained M1 values (`UI_W`, `UI_H`, `BOTTOM`, no `CORNER_R`), and the pages (Coverflow, Photos, Books, Spotify, Radio, the PEQ editor, the lock screen) were moved to them *(inferred from the files changed)*. |
| `e9b61f7` | Return synthesis and Knob Navigation Mode | The M1 has no Return key, which Q2 Pod's own pages rely on to close. `dispatch_key_return` was added, with three ways in: a left-edge swipe, a tap on a page title and Previous. A "Knob: Volume/Navigation" setting would let the knob scroll lists. |
| `c972599` | The M1 Plus build target | `tools/build.py` learned to recognise V2.1's `update.bin`, resolve V2.1's symbols, install `M1PLUS_HOOKS`, set V2.1's version literal and pack an `update.bin`. This is the commit that makes an M1 firmware at all. |
| `aa8195c` | Docs | README, `building.md` and `m1plus.md` updated for the new target. |
| `31b83db` | graphify in the devShell | Tooling for navigating the codebase. |

## 3. Correction pass (Oct 16)

Going back over the port, many V1.32 values turned out to be wrong for V2.1. Each commit below fixes
one class of mistake, and its message records how V2.1's own code showed the right value.

| Commit | Fix | Why it mattered |
|---|---|---|
| `c404855` | `pic_gp` helper | Factors out the check that a hook target starts with a PIC prologue computing the expected GOT base, so the M1 checks can reuse it for V2.1 routines. |
| `0807405` | V2.1's `slide_menu` and animator layout | V2.1's `slide_menu` has no spacer and no item-width routine, and its fields moved. With V1.32's values, the Home wheel and Coverflow called a V1.32 address on every paint. |
| `0d78bfd` | V2.1 addresses for queue, scan, key latch, mixer and Bluetooth state | V1.32's raw addresses fall in V2.1's heap, so every read was garbage and every write corrupted memory. The values were re-derived from V2.1's getters. Code for things V2.1 doesn't have (the wheel lockout, the Return latch) is compiled out. |
| `787497b` | Symbols resolved against V2.1, not V1.32 | Missing globals had been placed inside the payload's own state (`g_carmode` landed on `st`), and V1.32 private routines were merged into V2.1's table. Names now resolve through size-checked aliases, and anything unmatched gets zeroed storage of its own (`m1stub_`). |
| `8cd5dd9` | An in-place erase instead of a `deque_pop_back` fallback | V2.1 doesn't import `deque_pop_back`. The fallback rebuilt deques with the wrong element type and freed memory twice. |
| `cd44b3d` | Payload key replays go to the stock key-up handler | On V2.1 the payload hooks `on_wm_keyup_fun` itself, so its replays re-entered the hook. |
| `24788ba` | V1.32 click handlers kept out of ratings and playlists | `FAV_CLICK` and `PLAYLIST_PICK` are V1.32 addresses, so calling them on V2.1 would jump into unrelated code. |
| `f97348e` | V2.1's sortselect dialog in the Play hold menu | V2.1 names the dialog's widgets differently, so the menu looked up missing widgets. |
| `7a658b3` | Crossfade leaves V2.1's Boot volume page alone | V2.1's page has other widgets and handlers, so it can't be re-dressed the way V1.32's was. |
| `a568a1c` | Tidal streams without the cache when the song id is unaudited | V2.1's two callers weren't checked to hold the song id where the payload reads it. |
| `044bd70` | The title-tap Return is deferred out of the click dispatch | The Return closes the page, which could free the title while its own click was still running. |
| `8d2f6e8` | The RTC is read as UTC on M1 too | The build writes the RTC in UTC. V2.1 also reads it back at each start as local time, which would shift the clock by the time-zone offset. |
| `fe4ab48` | `bluealsa` pinned by SHA-256 | Its patch uses fixed addresses, and the binary is byte-identical in V1.32 and V2.1. A different binary now fails the build. |
| `99d099d` | V2.1's AWTK event numbers | V2.1 numbers its key, focus, value and window events differently. Each value was read from the same stock function in both firmwares. |
| `f1d4b65` | V2.1's widget, emitter and canvas offsets | `widget_t` has one field fewer before `parent`, so the payload's paint paths dereferenced the wrong fields. |
| `835752f` | Previous and Next key codes | The codes were swapped, so Back-to-Return fired on Next. |
| `5e57c59` | Media keys taken before V2.1's key-up handler | V1.32 has a key-up filter the payload hooks. V2.1 has none, and its handler plays and skips as it runs, so the payload has to act first. |
| `fe4d898` | Function aliases corrected | `stop_player` matches V1.32's `player_stop`. A rounded-rect alias pointed at a function taking six arguments instead of two. |
| `17e143b` | Global aliases corrected | Matched by the functions that use them in both firmwares. Aliasing `g_artist_type` to `artist_type` would have overwritten the user's Artists setting, so it gets its own storage. |

The lesson of this pass: a V1.32 name or address that "looks right" on V2.1 is a guess until the same
code in V2.1 is read. That method (same-named function, compare its loads, stores and constants)
carried through the rest of the work.

## 4. Completion and test support (Oct 17)

| Commit | Change | Purpose |
|---|---|---|
| `e6032d4` | Ignore the build folder | Keep generated firmware out of git *(inferred)*. |
| `4033cf6` | Unicorn, fontTools and ImageMagick in the devShell | Dependencies of the test suites and the build's asset steps. |
| `3d252f6` | The ID3 ReplayGain hook and `AVDictionary` offset for M1 | MP3 ReplayGain hooks `hciplayer`'s ID3 walker. V2.1's has a third call site and a different dictionary layout *(inferred from the diff)*. |
| `bc427d6` | The last AWTK offsets, symbol bindings and input handling | More widget and animator offsets, V2.1's `input_device_status` location, and two more function aliases. The Display settings, including the knob setting, were reorganised for M1 *(inferred from the diff)*. |
| `68358fe` | M1 Plus in the MIPS test suites | `test/patch.py`, `playback.py`, `m4b.py`, `id3.py` and `headset_io.py` learned to load an M1 build: V2.1's symbols and offsets and the `M1PLUS_HOOKS` table. This is the first emulated coverage of the M1 payload. |

At this point the branch built an M1 firmware and its unit tests passed.

## 5. Review, then honest tests and tooling (Oct 17)

A code review of the branch found ten problems:
- **Silent no-ops:** features that did nothing on M1. Streaming's rows had no hook; the Knob mode
  setting could never be read; Bluetooth absolute volume wasn't hooked; most of the Q2's call-site
  patches were skipped.
- **Tests that couldn't fail:** two assertions compared a value with itself, and one test faked a hook
  the M1 build never installs.
- **No M1 support in `test/build.py`:** it crashed on an M1 build.
- **Stale build folders:** they still bound hooks to V1.32 addresses.

The decision was to make the tests and tooling honest first and boot-test on the device before fixing
features. A wrong boot path is the expensive mistake. A missing feature is not.

| Commit | Change | Why |
|---|---|---|
| `2aa5185` | Accept only audited firmware inputs, including the M1 Plus ZIP | A bare Q2 `update.tar` skipped the hash check, so hard-coded addresses could be patched into an unknown binary. |
| `21afeed` | Refuse `--ipod` for M1 | The iPod UI patches are Q2-only. An M1 "iPod" build was stock UI labelled `V122I`, and the tests then ran Q2 addresses inside V2.1. |
| `141b837` | `PDR_M1PLUS` | So the tests check the zeroed `.pdr` against the build's own constant. |
| `c64f1f3` | `logo_source` in the manifest | Without `--logo`, an M1 build silently keeps V2.1's splash, because `assets/boot-logo.jpg` is the Q2's size. |
| `c5ccdd9` | Boot and splash scenarios run on the image's whole init scripts | Testing only the hook fragments would miss a script that patches cleanly but no longer boots. |
| `64cac73` | `test/build.py` audits M1 builds | Checks the hook jumps and their GOT base, a demo diff limited to audited sites, a rootfs diff limited to named files, and the boot hook's environment. |
| `ac09714` | Hooks a test enters must be ones V2.1 installs; `known_gap()` and `not_ported()` | Replaces the faked hook and the two always-true assertions. Roughly 35 silent skips now print their reason. |
| `7e5fa57` | Tests for Return gestures, locked Back and knob mode | Navigation on the M1 depends on these, and none was tested. |
| `2d2b4d5` | `id3.py` and `playback.py` | A printed claim that wasn't checked is now asserted, and the skips are named. |
| `7893fb5` | `docs/building.md` | Inputs, the splash rule and the test markers. |

Each new check was proven able to fail against a deliberately broken copy of the build.

## 6. Assumptions turned into checks (Oct 17)

Listing how the codebase knew the M1 build would work showed several facts that had been checked only
by hand. These became tests:

| Commit | Check | Why |
|---|---|---|
| `bed13e5` | V2.1's updater rule, read from `update_firmware` | The model must match and the version must differ, or the card's `update.bin` is refused. The test pins those comparisons. This was the main unknown on the way to flashing. |
| `3ab9f3b` | The squashfs keeps stock's compression and block size; the archive keeps stock's tar layout and correct MD5s; each helper's loader and libraries exist in the rootfs | The build hard-codes lzo, which only happened to match, and the rest was unchecked. |
| `5dfe810` | The harness uses V2.1's window-manager vtable, read back from V2.1's code | It had been writing V1.32's. |
| `028a13e` | `docs/m1plus.md` | Records the updater rule, and what only the device can verify. |

## 7. V2.1's whole demo under emulation (Oct 17)

Unit tests mock the toolkit and share `offsets.inc` with the payload, so a wrong M1 offset passes both.
A crash in demo's startup would also boot-loop the device.

- **`9ab2a38`:** QEMU and bubblewrap in the devShell.
- **`edf0993`, `test/boot.py`:** runs stock and patched demo side by side under `qemu-mipsel`, sandboxed,
  with V2.1's own `dbus-daemon`.
  - A preloaded shim provides a file-backed framebuffer and the device's serial number. Without a
    serial, Home shows "SN Error" and stops setting up.
  - The patched demo must stay up as long as stock, draw the same Home, and enter the payload through
    its startup hooks.
  - It was shown to fail on a build that crashes at startup, and on one whose hook was left unpatched.
- **`72c3310`:** docs.

## 8. First device test

The build flashed through V2.1's own menu updater (System Update → TF card update) and booted, but it
looked exactly like stock:

1. **About showed `V122S` and no CFW row.** The hook looked its list up by V1.32's name.
2. **No Q2 Pod settings appeared.** Same cause, on every settings page.
3. **The PEQ editor had no way out.** The edge swipe did nothing.
4. **A boot stalled on the logo.** The cause was a diagnostic script at `/.rockbox/rockbox` that never
   exits. Q2 Pod's dual boot runs that file before demo. Its log also gave the flash layout: a 75 MiB
   rootfs partition and a separate recovery system.

Also confirmed:
- the menu updater works both ways (stock → V122S → stock);
- a card `update.bin` alone does nothing at power-on;
- the RTC-in-UTC patch keeps the clock right.

## 9. Fixes from the device test (Oct 17)

Touch input was added to the emulator first, so each fix could be checked on V2.1's real widgets
before flashing. The shim stands in for tslib and replays touch samples.

| Commit | Change | Why |
|---|---|---|
| `75bc4b3` | Nine V1.32 style names become per-model `STYLE_*` macros | V2.1 has none of them, so AWTK drew the payload's widgets in its light default. |
| `60a054e` | About and settings rows in V2.1's lists and row format | Lists, icons and row parts are named per model. About rewrites V2.1's `"%s:%s"` version row and adds a CFW row. `list_row` builds V2.1's row. Rows appear on the Playback, Idle and Display pages. Q2-only rows are dropped, as are V1.32's row orders. |
| `5b37b2e` | The edge swipe works as Return | See below. |
| `bf91fbd` | The EQ's Simple tab and tab bar derive from the screen width | They were painted for 375 px, so they were cut off at 320 px. |
| `f33a93c` | The M1 build refuses any payload name V2.1's assets lack | Makes that whole class of bug impossible to ship. |
| `6771632` | `test/boot.py` walks the UI by touch, stock against patched | Each screen must match stock or differ only where the payload changes it, and the swipe must close the EQ. |
| `07e7ca0`, `d2fbfe5` | Docs, including the flash layout | |

**Why the edge swipe failed (`5b37b2e`).** There were two causes:
- **Wrong event type:** V2.1's touch thread queues a press as `0xff`, and the code waited for the window
  manager's `0x100`.
- **Unpaired Return:** the Return was a release alone, which the window manager drops.

The fix:
- **Edge presses are held:** a press in the left edge strip is kept from the page.
- **A swipe right becomes Return:** sent as a press and release, with nothing of the touch reaching the
  page.
- **Anything else is replayed:** a tap or other drag gets the held press first, so the title-bar back
  button and sliders still work.

The original unit test had used the wrong event type and passed. It now replays V2.1's own sequence.

## 10. Keys, and the second device test (Oct 17)

**`c265690`, `15f52d2`.** The emulated button and knob devices are now FIFOs that the test writes key
events to. The walk turns the knob on both demos, and presses Previous on the patched one, which must
close the EQ.

**On the device,** the fixed build (`update.bin` `1c6512f5…`) checked out:
- About shows "FW. Version:V2.1" and "CFW. Version:1.2.2";
- the Playback, Idle and Display rows work;
- the edge swipe, the title-bar back button and Previous all act as Back;
- the PEQ fits the screen and works with music;
- settings survive a reboot.

## 11. A Back button replaces the edge swipe, and the third device test (Oct 17)

Q2 Pod's pages were left by gestures that nothing on screen showed: the left-edge swipe and a tap on
the page title. Previous also acts as Back, but only while nothing plays. So with music on, those
hidden gestures were the only way out of the PEQ editor.

The swipe also cost the most of anything in the port:
- **It sat in front of every touch, on every page, stock pages included.** It held back each press in
  the left 32 px until the touch turned out to be a swipe, then replayed it.
- **It needed a device fix.** It had the wrong event type and an unpaired Return (section 9).

V2.1's own pages use a visible title-bar back button, so Q2 Pod's pages now use the same one:
- **`back_button`** (`patch/coverflow.c`) copies V2.1's `btn_return`: the style
  `navbar_btnreturn_style`, the icons `return` and `return_down`, and its place at the top left.
  These names are in `offsets.inc`, so the build checks them against V2.1's theme.
- **Its click sends Return on a timer,** as the title tap did. The page's keyup decides what Back
  means: the PEQ's Advanced tab steps back one screen, and its Home closes.
- **`page_title` adds the button,** so every titled payload page has one. The PEQ editor's title bar
  adds it too; its tabs now start after the button.
- **`edge_swipe` and the title tap are gone.** Touches reach stock as they arrive.

**Tests.**
- `test/patch.py` checks the button's style, icons and place, that its click sends exactly one
  Return on the timer, and that a swipe from the edge now reaches stock unchanged.
- `test/boot.py` closes the EQ with the button. It also opens Advanced and its Preamp screen, and
  checks that Back returns to Advanced before a second Back closes the page.

**Commits:** `117bbc9` (the button), `ae3c58f` (the swipe removed), `d1e596b` (the boot walk) and
`82c2866` (docs).

**On the device,** a `--dev` build (`update.bin` `88246102…`, tag `V001s`) installed through the menu
updater directly over `V122S`. The updater takes a new tag, so it didn't need stock first. Then:
- About shows "CFW. Version:1.2.2 dev 1";
- the PEQ editor's Back button closes it from Simple and from Advanced's first screen;
- from Advanced's Preamp, Balance, band and Presets screens, Back returns to Advanced;
- a drag from the left edge of a stock page (a list, a slider) behaves as on stock.

From now on, every page on M1 has an explicit Back button. The rule is in
[m1plus-roadmap.md](m1plus-roadmap.md)'s ground rules and in [m1plus.md](m1plus.md) §4.1.

## 12. An artist's albums on V2.1 (Oct 18)

V1.32 lists an artist's albums through `load_localartist_list`, which Q2 Pod hooks to order them by
year (or A–Z) and to keep each row's album for Rate Album. V2.1 has no such function. Its
`album_page_init` calls `loadAlbumList`, which saves the artist in `classinfo_save` and runs
`loadLocalClassList(0xff01)`. So on M1 the albums stayed in stock's order. Every artist albums test
was V1.32-only, and the one `NOT PORTED` line named only the art keys, so nothing showed the order
was missing.

| Commit | Change | Why |
|---|---|---|
| `063416d` | The `QueueMachine` calloc mock rounds to a word | A byte-sized calloc (`coverflow_by_year`'s taken flags) left every later allocation misaligned, and the payload's next word store faulted. |
| `d28932e` | An album artist's songs come from V2.1's album query | V2.1 has no `getMusicByAlbumArtist`, and `peq.h` stood `getMusicBySonger` in for it, so with Album Artist browsing the songs came from the Artist tag. `getMusicByAlbumAndAlbumSonger`, with its drop-the-album flag set, is the query. |
| `11adf1e` | An artist's albums by year or A–Z | The work is now `artist_tab`. `ringnav_localclass` calls it for `0xff01` on M1, before `albumcoverinfo_init` builds the covers. M1's tests load the albums through the real hook. |
| `315e805` | The ranking SQL runs on SQLite with stock's `songtable` | The C tests' canned rows answered any ORDER BY, so only the SQL's text was checked. |
| `5a2c73d` | Docs | How V2.1 loads an artist's albums. |
| `3b0f6e8`, `ad6dbf4` | Rate Album on an artist's albums marked `NOT PORTED` | The hold menu acts on the highlighted row, and nothing highlights one on M1, so a Play/Pause hold falls through to V2.1's List sort order dialog. The test highlights the row itself, so it checks the wiring only. |
| `944ac29` | Roadmap: a touch long-press opens the hold menu | It is the natural way in on a touchscreen, with or without the knob. |

## 13. Previous is a media key again (Oct 18)

The M1 has no Return key. `e9b61f7` made Previous act as Return while nothing played, because
Q2 Pod's pages then had no visible way out. Since section 11 every page has a Back button, so
Previous-as-Return was a hidden second path, and it had a bug:
- **It ran before the key lock.** `ringnav` turned Previous into Return before it tested `locked`
  and before stock's key-up ran.
- **Its Return skipped the screen-off drop.** On the Q2, `wake_gate` drops Return while the screen
  is off, so a bump of Back leaves the page alone. `dispatch_key_return` calls the stock input
  handler directly and skips that check.

So with the screen off and nothing playing, a bump of Previous in a pocket closed a page nobody could
see, locked or not. The roadmap listed this as `KNOWN GAP: Back with the screen off and the keys
locked sends Return to the hidden page`.

The fix removes the path. Previous goes through the key lock and `media_key`/stock, as Next and
Play/Pause do, and acts as it does on stock V2.1. The Back button is the only Return.

**Tests.**
- `test/patch.py`: Previous dispatches no Return and reaches stock's key-up, both idle and with the
  screen off and the keys locked. On Now Playing it dispatches no Return either. The known gap is
  gone.
- `test/boot.py`'s `eq_previous` step presses Previous with the PEQ editor open, and the editor
  must stay as it was.
- Both fail against the old code.

**Commits:** `47ee97e` (the fix and its tests), `e605e6b` (Back is M1's only Return, in
m1plus.md, building.md and the roadmap's ground rule) and `3f74f4c` (the roadmap brought up to
date with the code).

## 14. The roadmap's small fixes (Oct 18)

**Crossfade's page on V2.1.** Until now Crossfade's row only switched between Off and the saved
length, because `crossfade.c` knew only V1.32's Boot volume page. V2.1's page was mapped from its
asset and its init: `playset_bootvol_page_init` binds in a `widget_foreach` visit (`0x49cf60`).
The switch is a settings row, `btn_memory` (`0x49d328`). The minus and plus are the buttons
`btn_dec` (`0x49d39c`) and `btn_add` (`0x49d4c8`). `vol_slider` has `EVT_VALUE_CHANGING` only
(`0x49d418`). `xfade_open` now re-dresses this page as it does V1.32's, with its names in
`offsets.inc` (`VIEW_BOOTVOL*`, `ICON_SWITCH_*`). Two things came out of reading V2.1's code:
- **V2.1 disables the view it hides.** With Volume memory on, V2.1 also disables `bootvol_view`,
  so a page that was only shown again would have had a dead slider. `xfade_open` enables it too.
- **The slider takes doubles.** V2.1 passes `slider_set_value` a double in `$a2:$a3`, as
  `tools/build.py`'s prototypes already said.

**Playback's rows after a sub-page.** V2.1's Playback init binds `EVT_WINDOW_FOREGROUND` (`0x12d`)
to `0x4a0c50`, which empties the list and builds stock's 16 rows again. So the payload's rows
(Year Order, Artists, Artist Album Order, Crossfade) disappeared once the page came back from any
sub-page: EQ, Default Vol, or Crossfade's own. The device test had checked them only on first open.
`ringnav_audioset` now binds its own handler, `audioset_again`, to that event, and it adds the rows
again. AWTK runs a widget's newest handler first (`emitter_on_with_tag` puts each at the head,
`0x6f4668`), so the handler is bound before stock's init runs. That makes it run after stock's
rebuild. Idle's page also binds that event, but its handler (`0x4a9924`) only refreshes the sleep
timer and keeps the rows.

**The `test:` lines.**
- **About's row:** ported. V2.1 has no row builder: the rows are in its asset, and the init's visit
  (`0x4a12c0`) fills them. The test builds the page from V2.1's asset, runs that visit for Model and
  FW. Version, then the payload's hook. The added row must match V2.1's row and label in type,
  geometry and style.
- **Display settings rows:** the check behind this line was Wheel Sensitivity's page, which is
  Q2 only. On M1 its place goes to Crossfade's page.
- **Library row title bounds** and **the info pages' Back:** not M1 work. What they test is the iPod
  UI's (`compact_row_layout`, and `tools/ipod.py`'s `navigator_close` unwind). In the Stock UI they
  run V1.32's own code as a control. They are noted under the roadmap's iPod section.

**Tests.**
- `test/patch.py`: V2.1's Boot volume page is built from its asset and bound by V2.1's own init.
  The handlers it binds must be `offsets.inc`'s. After the row's click, none of them is left (Back
  is). The view must be shown and enabled, and the switch, the slider and +/- must set and save
  Off, the length and the clamps. The Playback test pins V2.1's foreground binding, the rebuild's
  `widget_destroy_children` and the emitter's head insert. It checks that the payload's handler is
  bound before stock's init and brings the rows back as they were.
- `test/boot.py`: after the EQ steps, the walk scrolls Playback to its end and opens Crossfade. It
  taps the slider, and goes Back to the list as it was but for Crossfade's row. The run must have
  executed `xfade_open`. The walk's budget is 120 seconds.
- Each new check failed against a deliberately broken build. Binding the handler after stock's init
  was caught by `test/patch.py`, and by `test/boot.py` once it required `xfade_open`. Before that
  requirement, the tap toggled Folder Skip instead and still changed the screens. Leaving
  `bootvol_view` disabled was caught by `test/patch.py`.

**Commits:** `5b7bb1d` (Playback's rows), `54eb321` (Crossfade's page and its test), `2c3f809` (the
boot walk), `c2777fd` (About's test), `994451b` (the two iPod-UI checks) and this record.

## 15. Hardware-specific behaviour (Oct 18)

The roadmap's section 2, apart from the Coverflow and Photos scroll distance, which waits for an
entry point. Reading V2.1's code changed two of the plans before any code did.

**Knob Navigation Mode.** The roadmap planned a V2.1 key-down hook, but V2.1 has none to hook.
`home_page_init` binds the window manager's touch events, key-up (`0x113`, `on_wm_keyup_fun`) and
key-long (`0x110`), and no key-down or key-down-before. V2.1 turns the volume on the release:
`on_wm_keyup_fun` tests `key - 220 < 2` (`0x4cdbf4`) and opens `dialog/volume_dialog`. So the remap
`ringnav` already made on the release was enough. What was wrong was the setting:
- M1 builds always compile with `IPOD=0`, so the KNOB read in `accent()` and the Knob row in
  `ringnav_display` were dead code;
- `st.knob_mode` stayed 0.

The Knob row is now one of the `pod_*` settings, on M1 only. It sits after Artist Albums in Display
setting, saved as `[Q2POD] KNOB`. `knob_nav_active` reads it through `pod_settings()`. The dead
iPod-and-M1 code and `ringnav_keydown`'s unreachable M1 remap are gone. V2.1 has no buzzer command
either, so Key Tone moved from `NOT PORTED` to Q2 only.

Tests:
- `test/patch.py`: the `KNOWN GAP` is now a check. Turns become Previous and Next, and the press
  Centre. Volume mode, a dark screen, Now Playing and a press held by the boot guard keep the
  knob's keys. The Display test covers the new row, its click and its saved value.
- `test/build.py`: pins the key-up binding, the absence of a key-down binding in `home_page_init`,
  the 220/221 test, and the missing buzzer strings.
- `test/boot.py`: after Crossfade, the walk opens Display setting and taps Knob. Back on System
  Setting, two knob turns must change the list (the selection outline) and leave the status bar's
  volume as it was. With the row left at Volume, the same step fails.

**The cover-worker mutex.** It needed no alias. `/tmp/.tmp_picture` is used only by
`toolsGetAlbumCover`, which is called from two threads:
- three calls in `parse_albumcovertask_thd`;
- one in `parseplaycover_thd`, which holds `parse_cover_mutex` (`0xa04588`) around it.

V2.1 has no second, player-cover lock. Coverflow's `build_art` already held `parse_cover_mutex`, so
its worker was excluded all along. The second lock it took on M1 was the zero-filled
`m1stub_g_playcover_mutex`, which was harmless, since zeroed memory is an unlocked default mutex.
That lock is now Q2 only.

`g_lastcover_url` (V2.1's `savecover_path`) matters only to Home's split view, which is iPod-only and
not built for M1. So the roadmap's "Home never shows the playing cover" can't happen on M1.

`test/build.py` pins the four `toolsGetAlbumCover` call sites and the lock before the player
thread's call.

**Bluetooth absolute volume.** V2.1 has no `mclSetBtVol`. It merged V1.32's `mclSetLocalVol` and
`mclSetBtVol` into the exported `mclSetVol` (`0x5d4cb0`), which does two things:
- it always issues the DAC's volume ioctl (`0xc0044d00`);
- on Bluetooth, it also sends hciplayer `{mcl-setvol\%d}`.

`set_devicevolume` calls it with 0–100. Two things differ from the Q2, and the hook
(`M1PLUS_HOOKS['mclSetVol']` → `ringnav_btvol`) handles both:
- **Full scale.** A private routine that `mclStartPlayer` and `mcl_tidalStartPlayer` call
  (`0x5d4e00`) sends `mclSetVol(255, 255)`. On the Q2 that call goes to the unhooked `mclSetVol`.
  Through the hook, 255 would clamp to 100 and push the headset to AVRCP 127. So on M1 anything
  over 100 goes straight to stock.
- **The DAC.** While a headset takes absolute volume, stock gets (100, 100), which now sets the DAC
  to 100 as well. Bluetooth's end puts it back. Both `checkBluetoothStatus` (three paths) and
  `switchBluetooth` run `save_stop_player`, `set_outputchannel`, `set_devicevolume`,
  `save_start_player`, in that order, so the jack never plays at the DAC's 100. A restore in the
  payload's poll was planned and dropped: it would bypass balance and the fixed line-out level that
  `set_devicevolume` applies.

`test/build.py` pins these:
- the merged body, and that the old symbols are gone;
- `set_devicevolume`'s clamps;
- the 255 call;
- the order of the four calls on each disconnect path.

`test/patch.py`'s Bluetooth volume and volume-limit tests now run on M1 through the real hook.
`mclSetVol` stands in for both of V1.32's setters. The 255 case passes to stock and leaves the
headset as it was, and it fails without the pass-through. The device test still has to check, at
low volume, that wired headphones come back at the slider's level after a headset disconnects.

**Touch long-press.** A press held still for 500 ms on a library row or tile opens that row's hold
menu, as Play/Pause held on a highlighted row does on the Q2.
- **Arming and the row.** `lp_input` in `ringnav_input` arms on V2.1's `0xff` press, on a
  `CTX_FOLDER`/`CTX_LOCAL` page, and stops on a `0x101` move of 8 px or on the `0x103` release.
  `qm_hold` then runs with `LP_TOUCH` set and takes the row under the pressed point (`lp_entry`),
  without the pointer gate or a key latch. `LP_TOUCH` is the constant 0 on Q2, so Q2's `qm_hold` and
  both Q2 `update.tar` are byte-identical.
- **The release.** As a claimed pull does, the hold aborts the native press. `ringnav_dispatch`
  swallows clicks until the release has been through stock.
- **Its own point.** The hit test requires the point to be on the list, because a recycled table
  keeps rows past its viewport.

`test/patch.py` long-presses a row of each library page and checks four things:
- the title and the menu of the row under the finger, not the highlighted first;
- that the page got the abort;
- that the row's click was swallowed, and the next click goes through;
- that nothing else opens.

A move of 8 or 9 px, a release 1 ms early, and a press below or beside the list open nothing, and
their click reaches the row. A 7 px tremor still opens the menu, and a press on a non-library page
opens nothing. The `NOT PORTED` line for Rate Album on an artist's albums is now a long press on its
second album. `tslib_run`'s `0x101` and `0x103` are pinned beside its `0xff`. Without the swallow,
the suite fails.

**The hold menu on V2.1 (fourth device test, V004s).** The long press reached the menu's open, but
V2.1's own sort window came up. V2.1's navigator runs a dialog modally when its `to_modal` reads set,
and V2.1's sortselect init, unlike V1.32's, never clears it. So `navigator_to` returned only once the
dialog had closed, and the menu's re-dress found nothing to dress. The tests had missed it because
`test/patch.py` stood in a V1.32-style dialog.
- **The fix.** `qm_sortselect_init` (`M1PLUS_HOOKS`) clears `to_modal` for the menu's own open
  alone. The menu takes V2.1's row sizes and styles, in its 260 px popup.
- **Tests.** `test/patch.py` now opens V2.1's real dialog from its asset, through V2.1's init and the
  hook, with the navigator's modal check modelled; `QueueMachine.nested` runs stock code from inside
  a mock. Without the clear, the suite fails. `test/build.py` pins the navigator's init call, its
  `to_modal` default and `dialog_modal`, an init that sets no property, and the asset.

**Bluetooth's own level (fifth device test, V005s).** With a Sony WH-1000XM6, the headset's buttons
changed its volume but not the M1's indicator, and the knob made the headset jump back first. A
temporary log on the card showed why: V2.1 keeps Bluetooth's level apart from the jacks'.
- **V2.1's two levels.** The volume dialog (`on_volume_tsup_fun`) steps `btsource_volume` while
  `headset_output` is 2 and saves it as `[PLAYSET] BTVOLUME`. It steps `volume` (`[PLAYSET] VOLUME`)
  only for the jacks. The dialog's refresh (`0x47d664`) and the status bar show the output's level.
- **What went wrong.** The payload, as on the Q2, synced `g_volume`, which on V2.1 is the jacks'.
  On connect it put the headset at the jacks' level, so the knob, stepping from Bluetooth's own,
  jumped. The headset's own steps moved and saved the jacks' level instead of Bluetooth's.
- **The fix.** On M1, `BT_VOLUME` is `g_btvolume` (`M1PLUS_GLOBALS`, V2.1's `btsource_volume`).
  The poll and `headset_gain` use it, and it is saved as `BTVOLUME`. An open volume dialog is
  refreshed through V2.1's own routine (`volume_refresh`), since V2.1's dialog has no `slider_vol`.
  `g_volume` stays the jacks', and so does the DAC restore when a headset stops answering.
- **Tests.** `test/patch.py`'s Bluetooth tests set and read Bluetooth's level on M1. A new case
  checks four things for a headset step: Bluetooth's level, the `BTVOLUME` save, the dialog refresh,
  and the jacks' volume left alone. `test/build.py` pins the dialog's two levels and keys, the
  refresh's reads and the status bar's.

**Knob direction (after the fifth device test).** In Navigation, a turn toward volume up went down
the list. It now goes up by default (`KEY_PREV`). A new Display row under Knob, `Knob Up: List Up` or
`List Down` (`POD_KNOB_DIR`, `[Q2POD] KNOBDIR`), flips it back. `test/patch.py` checks both
directions, the default, Volume mode ignoring the row, and the row's click and saved value.

**The knob in Bluetooth receiver mode (sixth device test, V007s).** With the phone as the source,
the phone's slider worked but the knob, in Navigation, did nothing. The receiver page
(`bluetoothrecv_page`) isn't Now Playing, so the turn became Previous or Next, which neither the page
nor the payload takes there. `knob_nav_active` now remaps only where `ringnav` navigates: `usable()`
(which leaves Bluetooth receiver and USB DAC modes to stock) and a context page. So the receiver page,
USB DAC mode's `usbmode_page`, the volume dialog and Now Playing's enlarged art (`bigcover_page`,
which V007s had also lost) keep the volume. In receiver mode V2.1 scales the
jacks' `volume` by the phone's AVRCP level (`bt_recv_volume` / 127, in `set_devicevolume`), and the
payload's Bluetooth hook passes it through. `test/patch.py` checks each page and both flags. With
the old gate, the suite fails.

Confirmed on the device:
- the knob in both modes, and a long press opening the hold menu (V004s, V005s);
- Bluetooth output volume with a Sony WH-1000XM6: the headset's buttons and the knob agree (V006s);
- with Knob on Navigation, the knob's volume on the enlarged art and in Bluetooth receiver and USB
  DAC modes (V008s).

What is left for the device test, at low volume first:
- wired headphones after a headset disconnects, at the jacks' own level;
- both ways of Knob Up;
- Rate Album's hearts (V2.1 has no `play_fav`/`play_unfav` images), deferred for now.

## 16. Previous is Back in Knob: Navigation (Oct 19)

With the knob navigating, the hand is already on the hardware, and Previous is where a Back key
would be. Section 13 took Previous-as-Return away because it was a hidden path with a bug. It comes
back in a narrower form: Back, only in Knob: Navigation, and only where the knob navigates. The
on-screen Back button stays on every page in both modes, so Knob: Volume always has a visible way
out.

**Where.** `ringnav` (the `on_wm_keyup_fun` hook) takes Previous inside `knob_nav_active()`, beside
the knob's remap. That gate needs the screen on and a context page, and it excludes Now Playing,
the enlarged art, the volume dialog, and Bluetooth receiver and USB DAC modes. Section 13's two
bugs (the key lock, the screen-off drop) both need the screen off, so they can't happen. On Home
Previous stays Previous track, because there is nothing to go back to. Previous is the button stock
takes as Previous: on a rotated screen (`rotate_mode` 1) `on_wm_keyup_fun` swaps 214 and 215
(`0x4cd9f8`), so there it is 215. `rotate_mode` is a new M1 global (`M1PLUS_GLOBALS`).

**How.** The first try sent a Return, as the payload's back button does. `test/boot.py` showed
System Setting stayed open: V2.1's pages take no `KEY_RETURN` (the M1 has none, and
`on_wm_keyup_fun` has no case for 170). Their back buttons are built by each page's init: a
`button_create` in `navbar_btnreturn_style` whose click is `on_back_onclick` (`0x47f12c` is one of 42
such sites). Section 10's check that Previous closed a page only covered the PEQ, a payload page. So
Previous now presses the page's own button. A timer, after the key's dispatch, finds the top page's
first showing button in that style and dispatches a click to it. That is V2.1's own button on its
pages, and `back_button` (same style) on the payload's, which then sends its Return.

The second build crashed demo on the first Previous. `widget_get_prop_str(w, "style", "")` returns
NULL, not the default, for a widget with no style (`value_str` of a NULL `widget->style`), and the
payload's `strcmp` doesn't take NULL. The search now reads the style of buttons only and checks for
NULL. The test machine's `widget_get_prop_str` now returns NULL for an unset style too.

**Tests.**
- `test/patch.py`, with KNOB=1:
  - on System Setting, Previous clicks the showing back button, not a hidden one or a styleless
    button, and runs neither stock's key-up nor a media key;
  - the same with another source owning playback, and with the rotated screen's swapped button;
  - Next stays Next;
  - on a payload page, it clicks `back_button`'s button.

  Volume mode, Home, Now Playing, the enlarged art, and a dark screen (locked or not) keep Previous
  a media key. On Home with Spotify or Radio owning playback, it is that source's Previous.
- `test/boot.py`: after `knob_nav`, Previous closes System Setting to Home (`previous_back`), and a
  second Previous leaves Home as it was (`previous_home`). The first build (a Return) failed
  `previous_back`, and the second crashed there.

**On the device** (V009s, `update.bin` `fa861687…`, through the menu updater over V008s):
- it boots, and About shows dev 9;
- the on-screen back button works as before;
- with Knob: Navigation, Previous goes back on System Setting and its pages, V2.1's library pages and
  the PEQ editor's screens, stays Previous track on Home, Now Playing and the enlarged art, and does
  nothing to the page with the screen off;
- no crashes or freezes.

Still to check: Previous with Spotify or Internet Radio playing, once Streaming's rows are ported
(roadmap §3).

## 17. The Q2 Pod Home card and page (Oct 19)

The roadmap's section 3, the Library's extras: on M1, Shuffle, Ratings, Most Played, Long Songs, the
media folders and Coverflow had no way in. V1.32 has a Local Music menu Q2 Pod extends; V2.1 has
none, because its Home is the library. The roadmap chose one Home card opening a payload page.

**V2.1's Home, read from its code.** `home_page.bin` holds only an empty `home_sview` (a
slide_view) and `home_sindicator`. A private routine at `0x534064` builds the grid: it destroys
`home_sview`'s children and makes one 320x364 page view per six ids of `pdeq_choicemenu` (the cards
picked in V2.1's Home menu editor, `[MAIN] HOMEMENU` in config.ini), then sets the dots' count. Its
card builder (`0x533d8c`) places each card: a 154x118 view in two columns from x 6, rows at 0, 118
and 236, holding a clickable 66 px image (`home_<name>_style`: `bg_image` `<name>`, pressed
`<name>_down`) and a line-wrapped label in Home's own style file. A card's click (`0x533b80`) reads
`atoi(name)` as one of 18 ids. The grid is rebuilt only by `home_page_init` and by Home's refresh
(`0x534858`), which runs when Home comes to the front and rebuilds only after the editor or a
language change (`homemenu_changeflag` 2).

**The card.** `home_card` (`patch/coverflow.c`) adds "Q2 Pod" in the next slot exactly as V2.1
places its own, or on a new page with the dots counting it when the last page is full. Its image has
no name, so V2.1's click never sees it, and its own click opens the page. V2.1's rebuild destroys it
with the other cards. The card binds its own to-foreground handler before V2.1's init binds V2.1's,
so it runs after V2.1's rebuild (the emitter runs the newest first) and puts the card back once.
The icon pair is new art in V2.1's flat card style (a gold circle no stock card uses, with a white
iPod), added as new rootfs images.

**The page.** `library_open` (`patch/navigation.c`) opens `library_page`: `page_open` and
`page_list` (title bar and back button) over V2.1's 64 px rows (`list_row`), in the Q2 Library's
order: Shuffle, Ratings, Most Played, Long Songs, Podcasts, Audiobooks, Photos and Books (each only
with its folder), Coverflow, and Upload Scrobbles (only with an account). Videos waits for q2video on
the M1's DAC. `localclass_page_init` is no longer hooked: `ringnav_localmusic` found no Local Music
list there.

**What the page needed.**
- **Row icons.** V2.1 has no `local_fav` or `local_frequentplay`, so Ratings and Most Played had
  none: they are now V2.1's Favourites and Frequent card art at the rows' 40 px. The drawn icons
  (52 px, V1.32's size) and a Coverflow icon from its card art are resized to 40 px too.
- **Back buttons** over Coverflow's carousel, the photo viewer and the book reader. On M1 Coverflow's
  covers go back to the Q2 Pod page, not Home.
- **The name check** reads Home's style file as well as `default.bin`, since the card's label style
  is in it.

**Tests.**
- `test/patch.py`:
  - V2.1's real `home_page` asset and V2.1's real grid code, run under Unicorn for 1, 5, 6, 12, 17
    and 18 cards: the card lands where V2.1 would put the next card, with a new page and the dots'
    count when the last page is full;
  - cards turned off and on in the editor (17, then 6, then 13), through V2.1's rebuild and the
    to-foreground handler: the card comes back once, on the right page;
  - the card's image, label and click, and a grid not as V2.1 builds it getting no card;
  - the page's rows, icons, order and conditions, and the rows' clicks. The `NOT PORTED` line is
    gone. The Library tests that click rows reach their handlers, the ones this page uses, through
    Q2's builder.
- `test/build.py` pins V2.1's grid: six to a page, the page and card geometry, the label style,
  the click's 18 ids, and the builder's only two callers. The rootfs check expects the five new
  images.
- `test/boot.py`: Home's last page matches stock's but for the card; the card opens the page, its
  Shuffle row opens Shuffle, and Previous and the back button close the page. With `--home-menu`,
  V2.1's Home has six cards (seeded `[MAIN] HOMEMENU`): Home matches stock's but for the dots, and
  the card, alone on the second page, opens its page. The walk's budget is now 180 s.
- Without the to-foreground binding, the rebuild tests fail.

## 18. The dev 10 (V00A) device pass (Oct 19)

Section 17's build on the device. The card and the page worked through Home edits, themes and
languages, and nothing crashed. Three rows didn't work. Each was diagnosed in the emulator, and
Long Songs was also confirmed on the device over `q2remote`.

- **Long Songs found nothing, and never measured again.** Shanling's libtag_c `taglib_file_new`
  takes a second argument, `readAudioProperties`: it is `new FileRef(name, flag, Average)` (`0x98a0`,
  the same on V1.32), and V2.1's scanner passes 0 (`0x5ec818`). The payload declared one argument,
  which left the flag to whatever `$a1` held. On the worker thread that was 0, so no file had
  properties, and all 417 of the device's songs were cached as 0 s, which counts as measured. The
  M1 now calls `taglib_file_open(path, 1)`, an alias of the same import. A cache
  written before the fix (dev builds only) has to be deleted once, by hand (`/mnt/data/ringnav-lengths`). The worker's `$gp` is
  not V2.1's GOT pointer, which looked like a cause, but isn't: glibc's MIPS resolver finds the
  object by the stub's address. The Q2's call is unchanged: the bug is latent there.
- **Book rows and photo tiles didn't open by tap.** A tap's down and up landed on the page's hidden
  full-size view (the reader or the viewer, created after the list). AWTK's hit test
  (`widget_find_target_default`, V2.1 `0x6747d4`) skips a child by `flags & 9` (enable, sensitive),
  never by visible (bit 2), and searches the newest child first. On the M1 the pages now make hidden
  views insensitive (`view_show`, `patch/peq.h`), as Coverflow's Settings list already did. V1.32's
  hit test is the same, so the Q2 has it too, behind its wheel; its build is unchanged.
- **Shuffle Songs played the library in order.** It saves stock's Shuffle with `config_playmode`,
  which V2.1 doesn't have, and the stand-in did nothing. On the M1 it is now V2.1's Play mode page's
  own sequence (`0x49fc78`): the mode through the `mclSetPlayMode` hook (`ringnav_mode`), then
  `notifyPlayMode()`, `dmrSendPlayMode(mode)` and `write_int_config(mode, "PLAYSET", "PLAYMODE")`.
  2 is Shuffle on V2.1 too (`playset/playmode_page`'s third row).

Not bugs: Shuffle Albums and Folders work (the queue view shows the whole library, as on the Q2);
Coverflow's covers don't take taps by design (the Q2 turns them by wheel); the card isn't in V2.1's
Home menu editor, which knows only its 18 ids; long press on these rows waits for roadmap section 3.

**Tests.** `test/boot.py --media` mounts a tmpfs card in the sandbox. On ext4, a 32-bit guest's
`readdir` under qemu-user fails with EOVERFLOW, so the payload found the card empty. The card holds
two 11-minute songs (generated FLAC and MP3 headers), a book and a photo, and V2.1's `songtable`
lists the songs. The walk:
- opens Long Songs, which must cache 660 s for both;
- taps the first book and the first photo, which must reach `to_reader` and `to_viewer`;
- taps Shuffle Songs, which must save `PLAYMODE=2`.

On the unfixed build, the walk fails at the book tap.

**q2remote on M1.** The device side already ran in every M1 `--dev` build; the client
`tools/q2remote.py` is now ported to the M1 ([remote.md](remote.md#m1-plus)):
- `shot` saves the 320x480 page upright;
- `key` uses V2.1's codes;
- `knob N` turns `md-rotary-knob`;
- `tap` replays the Goodix panel's tap, as recorded on the device: upright pixels, pressure only,
  no `BTN_TOUCH`.

The device's input list also corrected `m1plus.md`: the touchscreen is event3, not
`TSLIB_TSDEVICE`'s event2, which is the knob.

**On the device (dev 11, `V00Bs`, commit `e1f897c`).** The user checked:
- Long Songs lists their four songs over 10 minutes;
- book rows and photo tiles open by touch;
- Shuffle Songs shuffles.

Over q2remote, `/mnt/data/ringnav-lengths` holds 417 lengths and no zeros, four over 600 s, and
`config.ini` has `PLAYMODE=2`. The dev 10 cache was deleted over q2remote before Long Songs first
opened. Left for later (roadmap): the Shuffle page's clipped note, Coverflow's covers by touch, long
press on these lists, a q2remote swipe, and the two latent Q2 bugs.

## 19. The touch long-press's row (Oct 20)

**The problem.** On dev 11, a touch hold on Album opened the hold menu once, then opened the album
instead. Play/Pause held on a highlighted row always worked. The menu that did open was often for a
different album from the one held: a hold on "All I Need" opened "Clair Obscur", the next row down.

**Finding it.** q2remote's new `peek` ([remote.md](remote.md#reading-variables)) read the state
around q2remote's held taps, which failed as a finger did:
- 0.6 s into a hold, `st.lp_x`/`lp_y` held the press point, and the long-press timer had fired;
- everything `usable()` reads was clear, with no pending timer, dialog or playlist, and AirPlay's
  flag was 1;
- the showlist (a libcstl deque, read on the device) had 24 rows, as `g_menu.rows` did, and
  `g_class_type` was all albums.

That left `lp_entry`, the row under the finger. V2.1's `widget_to_local` (`0x669b88`) adds each
widget's own `get_offset` (vtable +0x34), the list's own included: a `scroll_view`'s
(`SCROLL_X`, `SCROLL_Y`), a `table_client`'s (0, `TABLE_TOP`). So the point came out in the list's
content, while `bounds()` measures rows on screen. On a scrolled list the point fell a row or more
below the finger. Scrolled further, it fell past the list's height and `lp_entry` returned -1. The
first hold after opening a page worked only while the list was near the top. Play/Pause takes the
highlighted row and never maps a point.

**The fix.** `lp_entry` takes the list's own offset off the point again, as `bounds()` does.
`test/patch.py`'s stand-in `widget_to_local` now adds the offsets as V2.1's does (M1 only, pinned
against V2.1's code). Holds on a table scrolled two rows and eight rows take the row under the
finger, and both failed before the fix. The Q2's `update.tar` (Legacy and iPod) is byte-identical:
`lp_entry` is M1 only.

**On the device (dev 12, `V00Cs`, commit `76830bd`).** The user checked by finger that taps, holds
and Play/Pause held on a row behave. Over q2remote, holds on Album scrolled near its end (a scroll
view) opened "Pop 2", "Lies of P: Overture" and "No Mythologies to Follow", each the row held, one
after another with OK between. Holds on All Songs scrolled (a table) opened "Amalfi Coast" and
"All That".

## 20. The Shuffle page's note and the Photos icon (Oct 20)

Two of the roadmap's small fixes, both M1 only:
- **The Shuffle page's note** was the Q2's 335 px scrolling label at x 20, past the M1's 320 px
  screen ("…to shuf"). The whole sentence is about 290 px at 16 px, wider than the screen less its
  margins, so on M1 it is a centred label `UI_W - 40` wide that wraps onto two lines, between
  words: on dev 13, `line_wrap` alone split "shu/ffle", so dev 14 also sets `word_wrap`.
  `test/patch.py` checks the label, its width and both wraps.
- **The Photos row's icon** was a copy of V2.1's `scover_wait0.png`, a frame of the 54 px loading
  spinner. V2.1 has no photo art, so it is now `pset_covermode.png`, V2.1's 40 px cover-mode badge,
  as the Q2 uses V1.32's `playset_covermode`. `test/build.py --build` checks the copy and its size.

**On the device (dev 14, `V00Es`, commit `79bc00d`).** Over q2remote, the note reads "Albums and
folders take a moment to / shuffle", centred, and the Photos row shows the blue badge at the other
rows' size (dev 13 already had the badge). The user checked both.

## 21. Coverflow and Photos by touch (Oct 20)

The roadmap's section 2: the scroll distance, which was two `KNOWN GAP`s, and Coverflow's covers by
touch.

**The problem, read from V2.1's code.** V2.1's `slide_menu` has no spacer. Its scroll-done
(`0x6123f4`, through `0x612360`) commits `round(xoffset / h)`, and its drag sets `xoffset` to the
finger's travel one for one (`x - xdown`, `0x6128f0`), once the finger has moved 10 px. So it steps by
its own height: 260 px on Coverflow's covers, 450 px on the photo viewer. The payload draws a cover
every `CF_STRIDE` (100 px) and a photo every screen width (320 px). On the viewer, which took V2.1's own
drag, the next photo was drawn 450 px on, which left a 130 px black gap mid-swipe, and a swipe had to
travel 225 px to turn. Coverflow's covers took no touch at all: as on the Q2, the `slide_menu` is
insensitive and only the wheel (on M1, the knob in Navigation) turns them.

**What was ruled out.** A handler on the `slide_menu` can't rescale its drag: V2.1's `widget_dispatch`
(`0x66cec8`) runs the widget's own `on_event` before its emitter, and the `slide_menu` stops a drag's
moves there. Sizing the `slide_menu` to one item would leave the frame painted past its bounds and
outside its dirty rect.

**The fix.** On M1 both carousels' `slide_menu` is insensitive, and the view under it takes the
touch:
- `slide_swipe` (`patch/navigation.c`) moves the offset by `stride / px` per pixel, so the finger
  moves one item as painted: `CF_STRIDE` on the covers (the flat fallback's own stride), a screen
  width on the viewer. The release settles on the nearest item, or the next one for a flick (released
  within 300 ms). It uses the knob's animator, so `home_done` commits the index as the knob's steps do.
  A press on moving covers catches them, and the back button's press is its own.
- Coverflow (`touched`): a tap on the centre cover opens it through `pick`, as Centre does. A tap on
  a side cover brings it to the centre, by the renderer's geometry (`CF_X1`, `CF_XS`). An artist's
  albums still stop at both ends, with the knob's bounce.
- Photos (`swiped`): a tap shows or hides the caption, as the photo's own click did. The paint spaces
  the photos a screen apart, not by the `slide_menu`'s stride.

The Q2's `update.tar` (Legacy and iPod) is byte-identical: all of it is M1 only.

**Section 1's two `test:` lines that waited for this.**
- Coverflow's track queue through `mclNextSong` now runs on M1, in order (mode 0). Shuffle's pick of
  the Play next track waits for `SHUFFLE_CALL` (roadmap section 4).
- Other slide menus' next and previous is Q2 only: no V2.1 page has a `slide_menu`, so the payload's
  two carousels are the M1's only ones. `test/build.py` checks every V2.1 UI page for one.

**Tests.**
- `test/patch.py`: both `KNOWN GAP`s are now checks.
  - On Coverflow's covers: a slow drag of one cover's width moves the offset a whole step, and its
    release commits the next album. Less than half a cover goes back, and 2.4 covers moves two. A flick
    moves one, and a 7 px tremor is a tap that opens the centre album. Taps on side covers bring them
    to the centre. A press on moving covers lets them finish without opening anything. The back
    button's press, a tap under the frame and an aborted press do nothing. On an artist's albums a
    drag past either end stops at the bounce and springs back.
  - On the viewer: the photo follows the finger with the next one a screen behind it and no gap.
    Past half a screen the next photo settles in, short of it the photo returns, a flick moves one, a
    tap toggles the caption, and the back button's press moves nothing.
- `test/build.py` pins V2.1's scroll-done division by the height, the drag's `x - xdown`, its 10 px
  threshold, and that no V2.1 page holds a `slide_menu`.
- `test/boot.py --media`, on V2.1's real dispatch: a swipe of one cover turns Coverflow to the Sort
  card, a swipe back returns to the album, and a tap on the centre cover opens its tracks. The card
  now holds two photos, and swipes move the viewer to the second photo and back. qemu decodes neither
  photo, so this shows in the trace (`moved`), not on screen.

## 22. Entry points: Streaming, Videos and the long presses (Oct 21)

The roadmap's section 3, the rest of it.

**Streaming.** The roadmap planned to hook V2.1's Streaming page through its page-name table. V2.1 has
no Streaming page at all: no `stream_page` asset or init, and its Tidal is one of Home's 18 cards. It
also has no AirPlay card; AirPlay's switch is on System settings' Network service page
(`netservice_airplay`), as on V1.32. So on M1, Spotify, Internet Radio and AirPlay are rows on the Q2
Pod page, after Coverflow, with the Q2's handlers. `ringnav_stream` is Q2 only. The tests that went
through `ringnav_stream` on M1 now open the Q2 Pod page and click its rows, and the `NOT PORTED` line
is gone.

**Their Now Playing pages.** Spotify's (`spotify_page`) and Radio's (`radionp_page`) Now Playing pages
get the back button. Their title, artist and album sat at `SPOT_ART_Y + 41`, which beside the Q2's art
is right, but on the M1 put them over its 254 px art. On M1 the art is 220 px, centred, and the text,
bar and times are under it (`SPOT_TITLE_Y`, `SPOT_ARTIST_Y`, `SPOT_ALBUM_Y`). The page's tag starts
after the back button, and Radio's heart is at the top right. `test/patch.py` checks that no text or
bar meets the art or the back button.

**Videos.** The device dependency was checked over q2remote on dev 14:
- `/dev/shanling_dac` is there, and V2.1's `hciplayer` issues the two ioctls q2video does (`0x4d1b`
  once, `0x4d1f` six times);
- ALSA card 0 has `pcmC0D0p`, so `plughw:0,0`, and `aplay` and `ffmpeg` are in the rootfs;
- `/dev/fb0` is `jzfb`, 320x480 with a 320x960 virtual size at 32 bpp, which is what q2video's
  check takes.

The Videos row now shows on the Q2 Pod page with a Videos folder. The player needed a way out and its
volume:
- q2video owns the framebuffer while it plays, so no widget can show over it. On the M1 build it draws
  a back chevron at the top left of every frame (`back_glyph`, white, in V2.1's title bar's place).
  `ringnav_input` already diverts all input while a video plays: a tap pressed and lifted in the 64 px
  square there quits, as Return does (`video_touch`).
- The knob's keys (220 and 221) are the Q2's wheel: the volume, or the seek after Centre.

The Q2's q2video is unchanged: the chevron is `#if M1PLUS`, and `test/peq.py` builds it for the host.

**The long presses.** `lp_input` armed only on V2.1's library pages (`CTX_FOLDER`, `CTX_LOCAL`).
Most Played, the rated lists and Long Songs are `CTX_FIXED`, though `qm_hold` already reads their
tracks (`page_tracks`). It now arms on any page a hold can act on:
- those lists, where it opens the song menu;
- Coverflow's covers, where `qm_hold`'s album branch took only the Play key. A touch needs the finger
  on the centre cover at rest (`coverflow_centre`);
- the stations and Spotify's tracks. `radio_hold` and `spot_hold` take the highlighted row, so the
  hold highlights the row under the finger first (`lp_select`), then toasts as the key's hold does.

On Coverflow a long press's abort ends the swipe without a tap.

**Tests.**
- `test/patch.py`:
  - the Q2 Pod page's rows, Videos and Streaming's included;
  - the Now Playing pages' back buttons and layout, and Radio's heart;
  - holds on Most Played (the row under the finger, nothing on the title bar), a station, a Spotify
    track (nothing on an album row) and the centre cover (nothing on a side cover or on moving
    covers);
  - in a video, the knob's volume steps and the chevron's tap, which quits only when pressed and
    lifted in its square.
- `test/peq.py` checks the chevron's pixels and that nothing else changes.
- `test/boot.py --media`: on V2.1's real dispatch, Spotify (not on the card) shows its message, and
  Internet Radio its menu, and each closes with its back button.

The Q2's `update.tar` (Legacy and iPod) is byte-identical.

## 23. The dev 15 (V00F) device pass (Oct 21)

Sections 21 and 22 on the device. The user checked:
- Coverflow turns by swipe, and a tap opens the centre cover;
- the photo viewer's swipes and captions;
- AirPlay opens Network service;
- Spotify, not on the card, says so, and its back button closes the page.

Two bugs:
- **Internet Radio rebooted the device on a station's first play.** Reproduced over q2remote, with
  the kernel's messages and `ps` logged to the card each second. q2video started and opened the DAC
  at 48 kHz, then demo took a SIGSEGV, a NULL read in libc's `strcmp`, called from radio.c's `set()`.
  The device restarts when demo dies. `set()` compares a label's text through `tk_strcmp` before
  setting it. V2.1 has no `tk_strcmp`, so on the M1 it was glibc's `strcmp`, and V2.1's
  `widget_get_prop_str` returns NULL, not the default, for a label with no text yet. AWTK's
  `tk_strcmp`, which the Q2 calls, takes NULL. On the M1, `tk_strcmp` is now that same NULL-safe
  compare (`peq.h`), which fixes all ten such sites, Spotify's Now Playing title among them.
  `test/patch.py`'s glibc `strcmp` now fails on NULL, as libc does. Against the unfixed build it fails
  at Spotify's Now Playing, which would have crashed once a track played. The tests had missed it
  because the harness's `strcmp` was its NULL-safe `tk_strcmp`.
- **Coverflow's track list didn't scroll by swipe.** Opening an album hid the covers' view without
  making it insensitive. AWTK's hit test doesn't skip hidden views (section 18), and that view lies
  over the list. Coverflow's views now use `view_show`, and so does `page_list`'s body when it is
  shown again.

Not a bug: on Spotify's page, Previous with Knob: Navigation is a media key, not Back. It's a Now
Playing page, where Previous stays the media key (section 16).

Both fixes are M1 only, so the Q2's `update.tar` is byte-identical.

**On the device (dev 16, `V00Gs`, commit `4a343b2`).** The user played Kiss 95 through q2video on the
ES9069Q, and an album's track list scrolls in Coverflow. Over q2remote, with the kernel log on the
card, a favourite that would not play (a radio-browser `.pls` URL, which ffmpeg reads as text) showed
"Can't play this station" and demo kept running. That station is the Q2's issue too (roadmap
section 6).

**A video stopped on its first frame (dev 16).** The user's test file (640x360 H.264 with AAC) showed
its first frame and nothing more. Over q2remote, the PCM was prepared but never started:
- ffmpeg, which wrote both the picture and the sound, was blocked writing the picture's pipe;
- q2video's sound thread was waiting on an empty sound pipe;
- q2video paces frames by the sound it has played, so it took no frame past the first.

The file keeps a second of video (30 frames) ahead of its first sound chunk. ffmpeg had to write 25
frames of 614 KB, about 15 MB, before it read any sound, against the video pipe's 4 MB. Raising the
kernel's `pipe-max-size` didn't help. On M1, q2video now runs the sound through an ffmpeg of its own
(`-vn`), so neither stream waits on the other; a file without sound ends that one at once, and the
picture goes by the wall clock, as before. The new q2video was checked on the device before
flashing, bind-mounted over `/usr/bin/q2video` and played from the Videos row: the sound ran at
48,000 frames a second, the picture moved, the knob stepped the volume, and a tap on the chevron
quit to the list. The Q2's q2video is unchanged, though its one-ffmpeg design has the same latent
bug (roadmap section 6).

**Dev 17 (`V00Hs`): the video froze the device.** Flashed, so from a cold boot, the video showed
nothing and the back chevron did nothing. Over q2remote:
- the PCM was running with its buffer full (`avail 0`) and the hardware pointer never moved;
- q2video's sound thread was blocked in `snd_pcm_writei`, and its main thread waited to join it after
  a quit. While q2video lives, `ringnav_input` hands it every key and touch.

The by-hand check had passed only because music had played first. V2.1's own player powers the DAC on
before playing (`on[1]`, an FPGA load, `on[2]` in the kernel's log); a cold q2video never did.
- **The cause.** V2.1's `set_outputchannel` takes a third argument, which V1.32's lacks. On the
  output path it calls `mclSetDacPwr(a2 ? 100 : 1)` (`0x4d6fd4`), and only 1 does the full power-on
  (ioctl `0x4d1a` 1, `toolsDownFpgafirmware`, `0x4d1a` 2). `start_player` passes 0. The payload's
  `dac_take` passed V1.32's two, leaving whatever the register held. On M1 it now passes 0. Radio had
  the same gap; it played for the user only after music.
- **The freeze.** On M1, a quit (the chevron) that q2video hasn't acted on within 3 s is forced, as
  radio.c's stop forces one (`killall -9 q2video`). So the chevron and every key work again,
  whatever ALSA does.

`test/patch.py` checks the third argument and the forced quit. `test/build.py` pins
`set_outputchannel`'s choice, `start_player`'s 0 and `mclSetDacPwr`'s full path. The Q2's
`update.tar` is byte-identical.

**On the device (dev 18, `V00Is`, commit `5752670`).** Straight after a reboot, before any music, the
user played the video and an Internet Radio station. Over q2remote, the kernel's log showed the DAC's
full power-on (the FPGA load, `on[2]`) at 19 s, with no segfault, and no q2video left running.

## 24. Roadmap section 4 checked against V2.1 (Oct 21)

Before porting any of section 4's call sites, each one was looked up in V2.1's `demo`, and each
behaviour was checked against what V2.1 already does. V2.1 is newer than V1.32, so some rows might
be native there. The method:
- Find the same-named or same-role function, from its symbol, its strings or its callees.
- Compare it with V1.32's after normalising addresses and immediates.
- Where the code had changed, look at the page on the device over q2remote.

The results are in the roadmap's section 4. In summary:
- **Unchanged code.** Most of V2.1's player and library code is V1.32's, moved: `mclNextSong`, the
  shuffle pick, `switchBtPriority`, `check_cpumem` (V1.32's `check_mem_thd`), `into_standby`
  (`device_standby`), `toolsLoadAllFile`, `toolsLoadDirectory`, the folder lister and both name
  comparators. So Shuffle's Play next and history, LDAC HQ, the page cache, Standby, the scan limit,
  M4B and the article-free sort keep their V1.32 behaviour, and each port is a site and a word.
- **Native in V2.1.** An artist's page lists the artist's albums. Buttons lock has its own Volume, Keys
  and All modes. The Artists page has its own Artist/Album Artist switch (`btn_artistswitch`), which
  `config_init` reads at boot. Its Artists rows draw V2.1's own icon. Those rows are dropped from
  section 4.
- **Changed pages.** The Bluetooth list builder (`0x4a3734`), the Lock screen page (a picture grid),
  Now Playing's heart (`btn_fav`) and the cover cache (`/tmp/abp`, still keyed by the album's name
  alone) need new sites, not moved ones.

Three things turned up that the roadmap didn't list:
- **A reboot lost the advanced queue.** V2.1's `config_init` applies the saved play mode by calling
  `mclSetPlayMode` itself (`jalr` at `0x4e596c`). V1.32's called `config_playmode`, which Q2 Pod
  replaces with `ringnav_bootmode`. On M1 that call reached `ringnav_mode` as a user's choice, so
  `playback_clear` deleted `/mnt/data/ringnav-queue` before the Home page's memory play could read
  it. On dev 18, over q2remote, the queue file was there before a reboot and gone after it. The
  file was put back from a copy on the card.
- **No gapless in advanced play.** `mcl_preload` isn't hooked on M1, so stock preloads its own next
  track, and `ringnav_next` drops it and starts the right one without the gapless handoff. V2.1's
  `mcl_preload` (`0x5d0ea4`) is V1.32's.
- **The cover worker's Q2 fixes.** `COVER_PAUSE` and the stale-completion check
  (`ringnav_cover_done`) are Q2 only. Whether V2.1's album lists have the same bugs isn't known yet.

## 25. A reboot keeps the advanced queue (Oct 22)

Section 24 found that a reboot lost a Shuffle Albums or Shuffle Folders queue on M1.
- **The cause.** V2.1's `config_init` applies the saved play mode itself, with a `jalr mclSetPlayMode`
  at `0x4e596c`. V1.32's goes through `config_playmode`, which Q2 Pod replaces with `ringnav_bootmode`.
  `mclSetPlayMode` is hooked on M1 too (`ringnav_mode`), so the boot call counted as a choice:
  `playback_clear` deleted `/mnt/data/ringnav-queue` before memory play could read it.
- **The fix.** `ringnav_mode` leaves advanced play alone when it returns to `BOOT_MODE_RET`
  (`0x4e5974`), as it already does for `player_initconfig`'s call (`INITCONFIG_MODE_RET`). That
  check is M1 only, so the Q2's `update.tar` is byte-identical. `tools/build.py` pins the call as it
  pins the other two: a `jalr` after a `lw $t9` of `mclSetPlayMode`'s GOT slot.
- **The test.** `test/playback.py` now runs V2.1's own call site for each mode before memory play
  reads the queue. Its M1 test had run only the later `config_mplayer` call, and after the read. It
  failed on the unfixed build, as the device did.

`test/playback.py` hadn't run on M1 at all before this. It loads only parts of `test/patch.py`, and
`named`, which `QueueMachine`'s V2.1 sortselect dialog calls, was outside them. `named` now sits
above the slice's end, and the hold menu's choice marker is the model's `ICON_SORTSELECT_CHECK`
(V2.1's `mulselected`). Its 258 checks pass on M1.

**On the device (dev 19, `V00Js`, commit `92b3fe2`).** The device held a saved album shuffle of 417
tracks. Over q2remote:
- the queue file survived the flash's own reboot, rewritten once as the resume saved its place;
- it survived a second, plain reboot byte for byte;
- after each boot, `peek` showed the payload had restored it (`s.active` 1, `s.n` 417, `s.shuffle` 3).

The user then played on from it: Play resumed the track, and Next and Previous stayed in the album
shuffle.

## 26. The call sites whose code is V1.32's (Oct 21)

Five of section 4's rows had V2.1 code that is V1.32's, moved (section 24). Each is now a
`CALL_SITES['m1plus']` entry, with the same words as the Q2's except for addresses and offsets:
- **Shuffle's Play next and history** (`SHUFFLE_CALL`): `mclNextSong`'s `bal` to the shuffle pick at
  `0x5d5a28`. The pick (`0x5d03b0`, a PIC entry with V2.1's GOT base) is a private routine, now in
  `M1PLUS_PRIVATE_FUNCTIONS`, so `ringnav_shuffle` is built for M1 too.
- **The page cache** (`DROP_CACHES`): `check_cpumem`'s `beq` at `0x50b868` becomes `b`.
- **The 65,000-song scan** (`SCAN_LIMIT`): `toolsLoadAllFile`'s count load and `slti` at `0x5efeb4`. The
  count is `-0x4f7c($fp)`, where V1.32's is `-0x3cac($fp)`.
- **M4B in folder scans** (`AUDIO_EXTENSION_CALLS`): `toolsLoadDirectory`'s and the recursive scan's
  `strstr` calls, at `0x5e8af0` and `0x5ea840`, with their GOT loads pinned.
- **The article-free sort** (`SORT_TRIMS`): the four `toolsTrimLeft` calls in the name comparators
  `0x5e0dac` and `0x5e16c4`.

Their `test/patch.py` tests now run on M1 against V2.1's code:
- the scan test's count, stop flag, listing deque and its two private routines are V2.1's, read from
  `toolsLoadAllFile`;
- the sort test runs V2.1's two comparators;
- the M4B test takes each site's stack slot from the table's order, since V2.1's slots are V1.32's.

Coverflow's Play next test now runs in Shuffle on M1 too. `test/patch.py` on M1 has 17 `NOT PORTED`
lines, down from 22, and passes 979 scenarios. Q2 Legacy and iPod `update.tar` are byte-identical to
the previous build, and their runs still pass (1017 and 1398).

## 27. The Ratings hold on Now Playing's heart (Oct 21)

V1.32's heart is the image `img_fav`, whose click (`0x52b154`) `rate_bind` swaps for one that tells a
tap from a hold. V2.1's is a button, `btn_fav`, and nothing is bound to an `img_fav`, so on M1 the heart
had only V2.1's tap.
- **V2.1's click.** `playing_page_init` runs a `widget_foreach` visit (`0x53b190`) that binds each
  button by its name; `btn_fav`'s click is `0x53b480`, with the window as context. It toggles My Fav
  for the playing track (`manage_myfav`), and shows the result by the button's style
  (`btn_imgfav_style` or `btn_imgunfav_style`, from `styles/playing_page.bin`). It takes the button
  from the event's target (`0x10`), not from its context.
- **The port.** `offsets.inc` names the heart per model: `VIEW_FAV`, `FAV_CLICK_ADDR`, `STYLE_FAV`, and
  the picker's images `ICON_FAV` and `ICON_UNFAV` (V2.1's `p_fav`, `p_unfav`). `rate_bind` finds the
  binding in the heart's emitter as on the Q2. The badge reads the button's style. When a save changes
  My Fav, `rate_close` calls V2.1's click with an event made for the button, since V2.1's click reads
  its target. The build's V2.1 name check now reads `playing_page`'s styles too.
- **The test.** On M1, `RateMachine` builds V2.1's `playing_page` from its asset, runs V2.1's visit on
  `btn_fav` (checking it binds `0x53b480` with the window), then runs V2.1's click for real, with only
  `manage_myfav` and `notifyFavor` mocked. The harness's click now carries its target, as AWTK's does.
  The checks are the Q2's. With the made event's target set to the window instead, the save check
  fails.

`test/patch.py` on M1 passes 988 scenarios, with 16 `NOT PORTED` lines. Under QEMU, the `--media` walk
opens V2.1's Now Playing through the hook. Q2's `update.tar` files are byte-identical.

## 28. The Lock screen page and the Large clock (Oct 21)

On the device (dev 19), the Lock screen page showed the default picture and five of the six
built-ins as empty frames with check circles, the sixth and any card picture behind the Time show
and About rows, and no Clock row. V1.32's page is a list its rows builder makes, which Q2 Pod hooks;
V2.1's is different:
- **V2.1's page.** `systemset_screensaver_page_init` (`0x4abe04`) places one 90x135 `imgcover%d`
  per picture in `view_covers`, a plain 400 px view that also holds the asset's Time show and About
  rows. It lays out two rows of three: a seventh picture lands off the screen to the right. Its visit
  binds only `imgcover0` to `imgcover5`, each to V2.1's pick (`0x4ab52c`) with its index.
- **The port.** A new hook, `lockscreen_page`, runs after V2.1's init. It moves `view_covers`'
  children into a scroll view over it, keeps V2.1's grid for every picture, and puts Time show, a
  Clock row (`pod_rows`, with Time show's icon) and About under it. Pictures past the sixth get a
  click that calls V2.1's pick, now a checked private routine (`saver_pick`). The built-ins'
  thumbnails lose V2.1's `file://` name and are drawn by `lockscreen_paint`, as on the Q2.
- **The Large clock.** V2.1's lock window names its clock `dclock_time` and `dclock_date`, and its
  battery is an icon with a level bar. Large found none of V1.32's names, so it did nothing on M1.
  `offsets.inc` now names them per model, and on M1 the icon and bar sit at the top line's right end.
- **The tests.** On M1 the page test builds V2.1's `systemset/screensaver_page` from its asset and
  runs V2.1's own init and visit through the hook. It checks the layout, the Clock row, and a pick of
  pictures 9, 4, 8 and 1 through V2.1's pick, with its check marks and saved path. The lock window
  test uses V2.1's `screensaver_page` asset. It had run on M1 with V1.32's widget names, so it passed
  without testing V2.1's window. The harness gained `widget_add_child`, `widget_remove_child`,
  `scroll_view_create` and `strcpy` mocks, and its `widget_set_name` writes the name where V2.1's
  visits read it.
- **Under QEMU.** `test/boot.py`'s walk opens the page, switches it on (V2.1's grid with the
  built-ins drawn), scrolls to the Clock row, switches it off and goes back.

`test/patch.py` on M1 passes 991 scenarios, with 15 `NOT PORTED` lines. Q2's `update.tar` files are
byte-identical.

## 29. The lock window's cover is native in V2.1 (Oct 21)

On the Q2, the lock window kept the old cover after a track change. Its timer sets `img_playcover` to
the same `file:///tmp/coverpic.jpg` for every track, and V1.32's `image_base_set_image` compares the
new name with the old and skips its `widget_invalidate` when they match. `lockscreen_cover` (on the
private `saver_cover`) invalidates it after stock.

V2.1's lock window does the same (`0x53f9b4`, on `view_img_icon`, then `widget_unload_image` so the
next paint decodes the new file), but V2.1's `image_base_set_image` (`0x654910`) has no compare: it
copies the name and always invalidates. So the cover repaints on M1 without a hook, and the row moves
to the roadmap's "V2.1 has them" list. On M1, `test/patch.py` runs V2.1's own `image_base_set_image`
twice with the same name and checks both calls invalidate. 14 `NOT PORTED` lines are left; it passes
992 scenarios. To check on the device: with the lock screen on, Next on the lock window shows the new
track's cover.

## 30. The cover worker's pause and stale completion (Oct 22)

Two Q2 fixes to the album-art worker were Q2 only (`COVER_PAUSE`, `COVER_DONE`). V2.1 has both bugs:
- **The stale completion.** V2.1's `parse_albumcovertask_thd` and `set_albumcover_flag` are V1.32's. A
  job marks its row ready by index alone, so a job that finishes after the list was rebuilt marks
  another album, whose art is then never requested. `COVER_DONE` patches V2.1's local completion
  (`0x4dd630`: the key at the same `sp + 0x1688` into `a2`, then `jal ringnav_cover_done`) and the
  folder path's branch to it (`0x4de660`, one word earlier). V2.1's Tidal completion (`0x4dd8b4`) is
  new and keeps stock's.
- **The pause.** V2.1 pauses the worker at scroll start on one local list, Library Albums
  (`album_page`, `0x522870`). Its scroll end (`0x524134`) resumes it only when the first row in view
  (`yoffset / 60`) changed. So a scroll within a row, or a scroll start sent alone, left the worker
  paused. `COVER_PAUSE` makes that store a `nop`. V2.1's Songs and its artist page don't pause. The
  other pausing pages are Tidal's, search and the lock window.

On M1 the checks run V2.1's own worker code: the completion and folder paths with stale and current
keys, then V2.1's readiness check and small-cover request queue. With V2.1's words put back, the stale
job marks the new row ready, and the scroll start pauses the worker. `test/patch.py` on M1 passes 994
scenarios. Q2's `update.tar` files are byte-identical.

## 31. The hold menu's selection and the Add to Playlist guard (Oct 22)

The roadmap said M1 already selected the held row for Add to Playlist (`qm_select`). It didn't:
- **The selection.** `qm_select` puts the row alone in the batch record, which `batch_add_file`
  reads. V1.32's calls are `batch_init_selectrecord` and `batch_set_selectitem`. V2.1 has neither
  name, so `peq.h`'s stubs made `qm_select` a no-op on M1. V2.1 renamed them: `select_recordinit`
  (`0x4da3b0`, the vector cleared and `n` zeros pushed) and `set_selectindex` (`0x4da434`, one
  index toggled), both on `pvec_selectrecord`, as V1.32's on `p_vector_select_record`. V2.1's
  `batch_add_file` adds only the entries the vector flags. So on M1 the hold menu's Add to
  Favourites and Add to Playlist added nothing, or a leftover multi-selection. Both are now
  `M1PLUS_FUNCTION_ALIASES`. Five `test/patch.py` checks had encoded the empty selection on M1;
  they now expect the Q2's.
- **The guard.** Opened from Now Playing's hold, the playlist page adds the queue's selected record
  in add mode 2. If the queue changed while the page was open, the Q2 refuses ("Queue unchanged")
  rather than add another song. V2.1's row click is `0x53d300`, which its row builder (`0x53e74c`)
  binds with the row. It is V1.32's `0x4b1d24` in role: in mode 2 it calls `batch_add_file` on
  `mcl_pdeqplaylist`. `offsets.inc` names it per model (`PLAYLIST_PICK_ADDR`), and
  `qm_playlist_bind` swaps it on M1 too. The guard test runs on both models. The V1.32 rows builder
  tests stay Q2 only: V2.1's builder isn't hooked, as Legacy's isn't.

`test/patch.py` on M1 passes 996 scenarios, with 13 `NOT PORTED` lines. Q2's `update.tar` files are
byte-identical.

## 32. LDAC HQ sends 990 kbps (Oct 22)

V2.1's `switchBtPriority` (`0x4d3024`) is V1.32's moved: the same dispatch, with its jump table at
`-0x5b50` from its GOT page, where V1.32's is at `-0xfd0`. The table sends rows 0 and 1 to the same
`li $4, 0x16`, as V1.32's does. Those rows are LDAC HQ and LDAC Standard: V2.1's Quality page
(`systemset/btquality_page`) builds its rows from a label table (`0x97ca08`) that starts
`btcode_ldachq`, `btcode_ldacst`, `btcode_ldacauto`, and its click passes the row's index. So
`LDAC_HQ` is the Q2's six words at `0x4d304c`, with V2.1's table offset in the `lw`.
`test/patch.py`'s check runs V2.1's `switchBtPriority` patched and stock: HQ sends 0x15, Standard
0x16 and Auto 0x18 patched, and stock sends 0x16 for HQ. On M1 it passes 998 scenarios, with 12
`NOT PORTED` lines. To hear on the device: a WH-1000XM6 with its multipoint off reports 990 kbps on HQ.

## 33. Gapless in advanced play and across speed changes (Oct 22)

Section 24 found that Shuffle Albums and Shuffle Folders lost gapless on M1: `mcl_preload` wasn't
hooked, so stock preloaded its own next track, and `ringnav_next` dropped it and started the right
one without the handoff. V2.1's `mcl_preload` (`0x5d0ea4`) is V1.32's instruction for instruction;
its `mcl_open_preload` (`0x5d0bd8`) differs only in register allocation and its loop's tail. Neither
has a symbol. Both are now `M1PLUS_HOOKS`, as on the Q2:
- `ringnav_preload` picks advanced play's successor into `MCL_PREPOS` and opens it;
- `ringnav_open_preload` refuses to open across a speed boundary, as a gapless handoff skips
  `player_initconfig`'s speed.

They are also `M1PLUS_PRIVATE_FUNCTIONS`, so `ringnav_preload`'s own open goes through the hook, and
`test/build.py` accepts a hook named there, still a PIC entry with V2.1's GOT base.
`test/playback.py` had stood in for both on M1. It now runs them, and the open-preload check is no
longer `NOT PORTED`. To hear on the device: with Gapless on, a gapless album in Shuffle Albums plays
through without a gap.

## 34. Resume on connect (Oct 22)

Q2 Pod's Bluetooth row, **Resume on Connect** (off by default), keeps a paused queue paused when a
headphone connects, where stock restarts it unpaused. On M1 neither part was ported:
- **The restart.** V2.1's `checkBluetoothStatus` restarts the queue with `bal save_start_player` at
  `0x4d6320`, `a0 = 0`, where V1.32's has a `jalr`. `BT_CONNECT_START` makes it
  `jal ringnav_bt_connect_start`.
- **The row.** V2.1's list builder (`0x4a3734`, unnamed) is new code: five callers, 64 px rows in
  V1.32's order (switch, name, Quality, Bluetooth Headset Volume Control, search, then the devices).
  It is hooked as `btmenu_rows` with the Q2's `ringnav_btrows`, so the row goes fifth with Bluetooth
  on. V2.1 calls the builder with any widget of the page, usually the clicked row, so on M1 the hook
  finds the window first (`widget_get_window`). The row's height is `offsets.inc`'s `BT_ROW_H`.
- **The tests.** The row test runs on M1, with V2.1's label offset and row height, and once more
  with a row passed to the builder. The harness's `widget_get_window` now walks up to the window
  for every `QueueMachine`, and its settings page sets its views' parents.

`test/patch.py` on M1 passes 1002 scenarios, with 10 `NOT PORTED` lines. Q2's `update.tar` files are
byte-identical. To try on the device: with a Bluetooth headphone, pause, disconnect and reconnect it,
and the queue stays paused with the row off and plays with it on.

## 35. Same-named albums' art (Oct 22)

V2.1's cover worker names a cover by the `md5` of the album's name alone, as V1.32's does, so the
split rows of a shared name (two artists' "Greatest Hits") shared one cover. On the Q2, `ALBUM_ART`
gives such rows a key with the album artist or the folder (`art_key`), at the renderer, the cover tasks
and the album page's big cover. V2.1 differs in where those are:
- **One page for both lists.** V2.1 lists the library's albums and an artist's on the same
  `album_page`: `loadAlbumList` loads `0xf003` or `0xff01`, and `ringnav_localclass` already splits
  the first and gives the second `artist_tab`'s keys (section 21's order). So the sites serve both:
  the row renderer's `snprintf(buf, 0x100, "%s", album)` (`0x523a34`, the row in `$s2`) and the page's
  three `albumcoverinfo_init` calls (`0x524720`, `0x524760`, `0x5248d0`). On M1,
  `ringnav_art_name` and `ringnav_albumcovers` take a row's artist key when the list is the artist's,
  else `art_key`. Loading the library's Albums drops the artist's keys.
- **The album page's big cover** (`img_albumcover_m`) formats `classinfo_save + 0xd` at `0x525b84`.
  `albuminfo_page_init` (`0x526828`) keeps the row it opened, its context's high half, at `0xa06680`,
  which is V2.1's `ALBUMINFO_ROW`. So `ringnav_art_header` is the Q2's.
- **Not patched:** search results (`pdeq_searchshowlist`, `0x54149c`, `0x542a28`), which the Q2 doesn't
  patch either.

On M1 the checks run V2.1's own renderer, cover-task and header code on an artist's albums whose
"Mid" shares its name with another artist's album: the renderer and tasks give it the folder key and
leave the others, and the header follows its row's task. With V2.1's renderer words put back, it gets
the bare name. The key and header helpers' Q2 checks run on M1 too. The V1.32 artist-page checks stay
Q2 only. `test/patch.py` on M1 passes 1004 scenarios, with 8 `NOT PORTED` lines; Q2's runs are
unchanged and its `update.tar` files byte-identical.

## 36. Dev 20 (V00Ks) for the device (Oct 22)

Built from commit `f21632f` with `--dev` (`build-m1-dev20`, `update.bin` `35474ff9…`). `test/build.py`,
`test/patch.py` (1004 scenarios, 8 `NOT PORTED`), `test/playback.py` and the three `test/boot.py` walks
pass on it. It was copied to the card over q2remote, hash-checked, as `update.bin`, ready for System
Update → TF card update. What to check on it:
- **Shuffle:** in stock Shuffle, Play next from the hold menu plays next; Previous then Next returns to
  the track Previous left.
- **Ratings:** a hold on Now Playing's heart opens the picker; a tap still toggles My Fav. A saved 1-4
  shows as a badge on the empty heart.
- **Hold menu:** Add to Favourites and Add to Playlist add the held song only; Add to Playlist from Now
  Playing refuses ("Queue unchanged") when the track changed meanwhile.
- **Lock Screen page:** the built-ins show as pictures, the grid scrolls to Time show, Clock and About,
  and every picture can be picked. Clock: Large lays out the lock window's clock.
- **Lock window:** Next shows the new track's cover (V2.1's own repaint).
- **Library:** an article-free sort (The Cure under C), M4B files in folder view, and covers that load
  after a small scroll on Albums.
- **Hardware and settings:** LDAC HQ at 990 kbps (WH-1000XM6, multipoint off); gapless in Shuffle
  Albums with Gapless on; Resume on Connect off keeps a paused queue paused on reconnect; two
  same-named albums by different artists show their own covers.

**On the device (dev 20, flashed Oct 22).** The user checked the first five items: Shuffle's Play next
and history, the Ratings hold and badge, the hold menu's adds and the playlist guard, the Lock Screen
page and Large clock, the lock window's cover, and the library items. Over q2remote:
- **Gapless:** with Gapless on, Shuffle Albums started on Foxes' "Rise Up (Intro)", queue position
  291. Reading `MCL_PREPOS` and `MCL_PRELOAD` from `demo`'s memory: about 10 s before its end the
  preload opened position 38, "Better Love", the album's next track (stock would have opened 292).
  At the change `MCL_POS` became 38 and the preload was used. Gapless was set back off. By ear the
  change sounded quick, but the card has no gapless album (Paramore's live tracks fade out), so the
  listening check is kept as a later validation in the roadmap's section 4.
- **Bluetooth:** with Bluetooth off, the page shows only its switch, so no Resume on Connect row, as
  intended. Turning Bluetooth on asks to turn Wi-Fi off first, which ends q2remote.
- **LDAC HQ:** measured on the WH-1000XM6. No screen shows the bitrate, so a logger started over
  q2remote (`setsid nohup`, it outlives Wi-Fi) sampled `hciconfig`'s TX byte counter every 5 s to the
  card while the user played on Auto, then HQ, then Standard. Steady samples: HQ about 133 KB/s
  (1064 kbps on air), Standard about 89 KB/s (711 kbps), a ratio of 1.50, which is 990/660 with about
  7.5% of Bluetooth packet overhead on both. Stock sends Standard's rate for HQ too (ratio 1).
  The Auto segment was too short to read.
- **Resume on Connect:** the user confirmed it with the WH-1000XM6.
- **Same-named albums:** the card's 24 albums share no name, across artists or folders, so that check
  needs two such albums on the card. It is kept as a later validation in the roadmap's section 4.

## 37. U0: the Q2 builds are upstream's again (Oct 22)

Roadmap U0, before the branch moves its M1 code beside upstream's (U1) and merges upstream 1.3.9 (U3).
Every sync checks the Q2 build by exact equality with the upstream base's, so no known difference can
be accepted. Legacy and iPod `update.tar` are now byte-identical to `main`'s build.

| Commit | Change | Why |
|---|---|---|
| `a547843` | `release.py` reads `input_sha256` (integration item 1) | `build.py` had renamed the manifest key, so `release.py package` failed with `KeyError` after its first build. |
| `8b239c1` | Q2 resumes `HOOKS \| IPOD_HOOKS` (item 3) | Legacy's five iPod trampolines were `return 0` stubs. The stubs are M1's only. |
| `264806f` | `dispatch_key_return` M1-only (item 4) | Its only caller is M1's back button. |
| `6c4f352` | `boot_guard`'s entry read M1-only (item 5) | On Q2 it could cancel a Centre release that `main` lets through. |
| `611bdc3` | V2.1's widget checks M1-only (item 6) | `qm_open`'s and `xfade_open`'s missing-widget checks, `widget_set_enable` and `arc_out`'s zero radius ran on Q2. |
| `a400c39` | `scratch_t` as `main`'s on Q2 (item 7) | `knob_mode` and a sixth `setting_label` grew Q2's state. |
| `94ec8a0` | The helpers' M1 paths by `#if M1PLUS` (item 8) | q2boot's `KEY_PLAYPAUSE` and q2video's 480-line screen were chosen at run time. |
| `91b3dcc` | `main`'s `ringnav_artist_list` on Q2 (item 9) | On M1 the body is `artist_tab(tab, n)`, which `ringnav_localclass` also calls. |
| `a0ecac9` | `main`'s `ringnav_audioset` on Q2 | Found by the compare: the static `audioset_rows` moved its strings in `.rodata`, shifting every string address after them. |
| `b7af86f` | The EQ's tab split rounded up | Found by the compare: 187 on Q2, where `main` has 188. It is 180 on M1 either way. |
| `ef2f638` | The Q2 AirPlay icon's mode from `list_tidal.png` | Found by the compare: the rootfs differed in that one file's mode. |

How it was checked:
- A function-by-function compare of `patch.elf`, with addresses normalised, then `cmp` of `patch.bin`,
  `q2boot`, `q2video`, the unpacked rootfs (`unsquashfs -lls` for modes) and `update.tar`.
- Each commit on its own: the three builds, the Q2 suites on Legacy and iPod, the host suites and the M1
  gates. At `ef2f638`: `test/patch.py` passes Legacy 1017, iPod 1398 and M1 1004 scenarios, and
  `test/boot.py`'s walk passes.
- `tools/release.py package` from `stock/`'s `update.tar`: both variants validated and reproducible,
  their `update.tar` `main`'s, with `pdftotext` added to the devShell's `PATH` for the user guide.

Item 7 moved `setting_label` back into the iPod block, where every use is, so the M1 payload's state
shrank, with no change in behaviour. Items 8 and 9 changed the M1's code too. q2video's M1 position bar
was checked on the host before and after item 8, and paints the same pixels. Those pixels show a bug the
M1 has had since `09dba3a`: the bar runs from x 20 to 460 on a 320 px row, so it spills into the next
row. It is in the roadmap's section 1.

## 38. The M1 release, and 1.2.2-m1.1 for the device (Oct 22)

`tools/release.py` is upstream's and packages only the Q2, so the M1's release goes beside it as
`tools/release_m1.py` ([m1plus-releasing.md](m1plus-releasing.md)).

| Commit | Change | Why |
|---|---|---|
| `a4734f4` | `build()` takes `m1_release=(name, tag)` | Every M1 build had the Q2 Legacy tag, `V122S`, so a second release of one upstream version would be refused over the first. A release's tag replaces it, and About's CFW. Version row shows the name. Q2 output is unchanged, and so is the plain M1 build. |
| `ea225e4` | `tools/release_m1.py`, `test/release_m1.py`, [m1plus-changelog.md](m1plus-changelog.md) | Two builds compared byte for byte, the first validated by its manifest, V2.1's updater rule and the M1 gates, a ZIP, notes and a record, and an upload to the fork as `release.py` does upstream. |

A release is named `<VERSION>-m1.<n>` by the changelog's top entry, and its tag is `V`, `VERSION`'s
digits and `n`. The last character is a digit, so the tag never equals a Q2 tag, a `--dev` one or another
release's. `test/release_m1.py` checks that over every name, as well as the identity checks and the
build and upload failure paths.

`release_m1.py package 'stock/M1 Plus Firmware V2.1/update.bin'` at `ea225e4` gives 1.2.2-m1.1 (`V1221`):
`update.bin` `7872e551…`, `M1Plus.Firmware.1.2.2-m1.1.zip` `241b5869…`. Both builds are byte-identical,
and `peq`, `build --build`, `patch` (1004 scenarios), `boot`, `playback`, `m4b` and `ldac` pass on it. It
is not uploaded. To check on the device, over dev 20 (`V00Ks`):
- **The flash:** the updater takes `V1221` over `V00Ks`. About shows FW. Version `V1221` and CFW. Version
  `1.2.2-m1.1`, which must fit its row.
- **What U0 changed in M1 code** (section 37), which should behave as on dev 20:
  - Display's **Knob**: Navigation moves the list and Previous goes back; Volume turns the volume.
  - **Videos** from a cold boot: the picture and sound play, and a seek shows the position bar. The bar
    still spills past the screen's width (roadmap section 1).
  - An **artist's albums** (Artists → an artist): in year or A-Z order, with their own covers.
  - **Playback Setting**: Year order, Artists A-Z and Crossfade are there, and still there after the EQ
    and back.
- **A quick pass:** the Q2 Pod page, Shuffle Songs, Coverflow by touch, a touch long-press's hold menu.
- **Back to stock** (optional): the TF card update with stock V2.1's `update.bin`.

A release build has no q2remote (it is a `--dev` helper), so state can't be read over Wi-Fi while it is
installed. Flashing a `--dev` build brings it back.

**The device pass (Oct 22).** It was copied to the card over dev 20's q2remote (hash checked), and the
user flashed it with the TF card update: the updater took `V1221` over `V00Ks`, and every item above
passed. It is not uploaded: it carries 1.2.2, which upstream has moved past, so the first published M1
release is the first after the 1.3.9 sync (U3), 1.3.9-m1.1.

## 39. U2: the sync tooling, and a pilot sync to upstream 1.2.2 (Oct 23)

Roadmap U2: the tools a sync runs, then one small sync by them before 1.3.9's ~150 conflict hunks
(U3). The branch had forked at `c0a2d6b`, 13 commits before upstream's `1.2.2` tag (`87e2417`), so the
pilot merged those.

| Commit | Change | Why |
|---|---|---|
| `579f9a4` | `UPSTREAM_BASE`, `test/q2compare.py` | The Q2 byte check as one command: it builds the base from `git archive` (kept in `work/q2compare/`) and a snapshot of this tree, from the vendor ZIP, the only input upstream's trees take. On a difference it names the manifest components and the first patch symbol that moved. `--suites` runs the base's suites, failing on one it doesn't know or the tree dropped. |
| `d34c0d4` | `test/m1plus/ports.py`, `M1PLUS_PORTS`, `M1_UNPORTED` | The port report. A Q2 hook is ported when the M1 hooks it by name or by the same payload symbol, which covers V2.1's renames. Every other hook and site needs a row saying why: ported another way, native, Q2 only or unported. A name without an M1 value is used only by Q2 code, which the M1 compile proves. It found two unported hooks no doc listed: `player_play_pause` (`headset_manual`) and `folder_load_top` (OTG). |
| `c2a3e47` | The checklist, runbook and roadmap use them | |
| `facecdf` | Merge upstream 1.2.2 | No conflicts. `test/playback.py` is upstream's text again, since 1.2.2 has the same label pick. |
| `24897cc` | Every Q2 hook's trampoline stubbed on M1 | 1.2.2's `toolsGetMusicInfo` failed the M1 link (`stock_music_info_trampoline`). The stubs came from a hand-kept list; now they come from `HOOKS \| IPOD_HOOKS`, so the port report, not the linker, is where a new hook is decided. |
| `92f7282` | 1.2.2's shared C on M1 | `REC_TIDAL_ID` and `MUSIC_INFO_ALBUM_ARTIST` are `M1_UNPORTED`: their code can't run on M1. On M1 `tidal_start` passes no song id, and `toolsGetMusicInfo` isn't hooked. V2.1's `get_tidal_trackurl` (`0x512ed0`) gives its URL thread (`0x51c288`) the whole queue row, not V1.32's id at `+4`. The new `tidal_downloads` page is named from `m1plus_nav_library.c`, so `-Wunused-function` passes without a seam in `navigation.c`. |
| `77293b8` | 1.2.2's new test cases in `test/m1plus/patch.py` | The M1's copy doesn't take upstream's cases by itself. 13 of the 17 hunks of `git diff c0a2d6b 1.2.2 -- test/patch.py` applied with `patch`. The other four needed the M1's paths: Streaming rows by name, Spotify's new `Loading…`, `np_views` for the back button, and the FLAC case only where the hook is. |

Results:
- `test/q2compare.py 1.2.2 --suites`: Legacy `f617fb2a…` and iPod `16cc5ed1…` are byte-identical to
  1.2.2's build, and its 21 suite runs pass. `test/patch.py` passes 1029 and 1410 scenarios, 1.2.2's
  own.
- Against `c0a2d6b` before the merge, the compare reproduced U0's hand compare (`8190e0c8…`,
  `48784f86…`). A one-byte change to a shared string, in a scratch worktree, failed it with
  `patch_sha256` named.
- The M1: `build --build`, `patch` (1016 scenarios, 9 not ported), `boot`, `playback`, `id3`, `m4b`,
  `headset_io`, `ldac` and `bluealsa` pass.
- `test/m1plus/ports.py`: 60 hooks, 18 sites and 432 names, each classified. NOT PORTED:
  `player_play_pause`, `folder_load_top`, `toolsGetMusicInfo`, `NP_INFO_CALL`, `REC_TIDAL_ID` and
  `MUSIC_INFO_ALBUM_ARTIST` (roadmap U4).
- Footprint over 1.2.2's files: +1,416/−278 over 30, from +1,417/−279 over 31.

What the runbook needed ([m1plus-sync.md](m1plus-sync.md)):
- **The M1 follow-ups are commits after the merge commit.** The merge takes upstream's tree, so the M1
  build may fail at it.
- **An upstream static function that only Q2 code calls** fails the M1 compile as unused. Name it in the
  M1 file that stands in for its caller, rather than adding a seam.
- **Upstream's new test cases:** apply `git diff <old base> <tag> -- test/<suite>.py` to its
  `test/m1plus/` copy with `patch -p1`, then port the rejects.
- **Edit nothing between an M1 build and its gates.** They check the build's `source_sha256` against
  the tree, and a table edit made after the build fails all of them.

**On the device (dev 21, `V00Ls`, Oct 23).** The user flashed it over V1221 by hand, and the rest
was checked over q2remote. About shows CFW 1.2.2 dev 21, and demo, q2remote and the card's
`update.bin` hash as built. These work: Spotify (Loading…, then its menu, and Back), Coverflow's
album to its track list and playback in album order, Play/Pause and Next, Shuffle Songs, and the hold
menu on Album's rows. Tidal's Home card opens to its login; the device isn't signed in. Two sync
misses and one older gap were found:

| Commit | Change | Why |
|---|---|---|
| `faee011` | Coverflow's tracks in V2.1's centred label | 1.2.2's `to_tracks` names `s_scrlabel_white20c` by its string, a style V2.1's theme lacks, so the rows came out grey and left-aligned. `STYLE_SCRLABEL_WHITE20C` is that string on Q2, so both `update.tar` are unchanged. |
| `a36bb61` | The harness fails on a style V2.1's theme lacks | Its `widget_use_style` took any name. It checks the payload's calls against the build's `default.bin`; stock's own calls build names at run time, which the mocks don't. |
| `e3f6282` | A focused Spotify or radio page takes the device's playback keys | 1.2.2's key-up takes `media_focused()` in its `#if !M1PLUS` branch, and the merge left the M1's copy, `m1plus_nav_keyup.inc`, as it was. Only a headset's keys followed the page. |
| `e1ef05c` | `test/m1plus/q2only.py` | Lists each line a tag adds in a Q2-only branch, for a by-hand check of its M1 side. On `c0a2d6b..1.2.2` it lists 9: the key-up, the Tidal Downloads row (named from an M1 file), and `offsets.inc`'s Q2 values. |

- **A touch hold on an album's tracks plays the track** (roadmap U4). `load` counts 17 rows for 16
  tracks, so `qm_hold` refuses the hold. Its code is V1221's: M1 builds at `a5b0d20` (V1221),
  `7a61bf6` (U1 done) and `c2a3e47` (before the merge) have the same `patch_sha256`, `aac49259…`.
- **Not bugs:** a single knob press locked the screen, because the knob is in Volume mode. Holds failed
  at first because the screen had timed out between q2remote commands (`g_backlight_status` 0):
  touch works on a dark screen, but `usable()` refuses the hold.

After the fixes: `test/q2compare.py --suites` is exact, with 21 suite runs passing; the M1 gates pass
on a fresh build (`patch` 1017 scenarios).

**On the device (dev 22, `V00Ms`, Oct 23).** The user flashed it; About shows CFW 1.2.2 dev 22 and
`demo` hashes as built. Over q2remote: Coverflow's album tracks are white and centred under the title.
On Internet Radio's Now Playing, Play stopped a station and Play again restarted it (`rd.pid` set,
its ffmpeg back) where dev 21's key-up, which didn't check `media_focused()`, hands a stopped station's Play to
stock (read from the code, not tried on dev 21). `/dev/shanling_dac` exists on V2.1, as `q2video` expects.

## 40. U3 step 1: sync to upstream 1.2.9 (Oct 23)

Roadmap U3's first step: 1.2.9, 113 commits past 1.2.2, merged by the runbook. U3 merges 1.4.2 in steps
(1.2.9, 1.3.0, 1.3.8, 1.3.9, 1.4.2), each gated, then ports the features finished by then in one batch,
then one device pass (the user's plan, Oct 23).

| Commit | Change | Why |
|---|---|---|
| `634c702` | Merge upstream 1.2.9 | 26 hunks in 11 files, 14 in `navigation.c`. The pod rows' enum moved up and counts `POD_COUNT`, with the M1's Knob rows behind `M1PLUS` before it. Volume Guard (Power) and Hold Return (Display) are Q2 only, behind `#if !M1PLUS`: the M1 has a knob, and no Return key. Folder Root's row takes `ICON_FOLDERJUMP`. The rest are a seam beside upstream's change (`edit_create`'s width as `UI_W - 24`, `WM_KEY_SLEEP`, `PAYLOAD_WINDOWS`' `library_page`). Docs take upstream's text with the M1's additions. |
| `837116b` | 1.2.9's names and routines at their V2.1 values | `EVT_IM_ACTION` is `0x13c` on V2.1 (`0x13a` on V1.32). V2.1's `toolsGetMusicInfo` keeps the album artist at `+0x580`, as V1.32's does, so `MUSIC_INFO_ALBUM_ARTIST` has a value now. `player_start_queue` and `folder_reset_variable` are V2.1's `start_playqueue` and `clear_foldervariate`, found where V1.32 calls its twin. Each is pinned. |
| `c0c6e29` | 1.2.9's Q2-only and unported features off on M1 | `wheel_guard` stands in on M1; `stream_config` is named from `m1plus_nav_library.c`; `EXTRA_TIMEZONE_NAMES` in the M1 header; port rows for 3 hooks and 3 sites; `CALL_SITES['q2']` mirrors the new sites. |
| `458a440` | `tidal_start`'s register as a name, `TIDAL_ID_REG` | Upstream's new host test strips `tidal.c`'s `#endif`s, which left the M1's `#if`/`#else` open, so the Q2 `peq` suite failed. |
| `676406c` | 1.2.9's test cases in the M1 suites | Three-way merges (`git merge-file`). 9 new `NOT PORTED` lines; V2.1's play status word (`0xa0abe4`) and paint slot (`0x88`); an artist's covers now end in an All albums card; Folder Root is a fifth Playback row on M1 too. |
| `45dd91c` | The port report sees a site the Q2 copy lacks | It read `CALL_SITES['q2']` alone, and missed 1.2.9's three. |
| `5bafba7` | `test/m1plus/fndiff.py` | The payload functions two M1 builds differ in, for the device checklist. Dev 21 to dev 22: `to_tracks`, the key-up and About. |

Results:
- `TMPDIR=/tmp test/q2compare.py 1.2.9 --suites`: Legacy `3b4170a6…` and iPod `36589b78…` are
  byte-identical to 1.2.9's build, and its 21 suite runs pass (`patch` 1071 and 1453 scenarios).
  Under `nix develop`'s long `TMPDIR`, `test/peq.py` fails its Tidal check on `-Wformat-truncation`;
  upstream's own 1.2.9 tree does too.
- The M1, on a fresh `--dev` build (`work/u3/1.2.9`): `build --build`, `patch` (1032 scenarios, no
  `KNOWN GAP`, 16 `NOT PORTED`), `boot` and its `--home-menu` and `--media` walks, `playback`, `id3`,
  `m4b`, `headset_io`, `ldac` and `bluealsa` pass.
- `test/m1plus/ports.py`: 524 rows, 11 `NOT PORTED` (roadmap U4).
- `test/m1plus/q2only.py`: 67 lines, each Q2 only or handled: the Q2 row constructor, Streaming's rows,
  the touch wheel's guard, and `offsets.inc`'s Q2 values.
- `fndiff.py` from dev 22: 157 payload functions changed, 25 added, 1 removed (Coverflow's sorted
  album lookup and All albums card, Up Next's play order, the rating picker, Folder Root, Tidal's
  cache, Spotify's stop, crossfade and video).
- Footprint over 1.2.9's files: +1,417/−283 over 30, from +1,417/−279.

What the runbook needed ([m1plus-sync.md](m1plus-sync.md)): new `FUNCTIONS` and `GLOBALS` names found
in V2.1 by their callers and aliased; `tools/peq.py`'s changes and changed tunables in `offsets.inc`
reviewed as `build()`'s are; seams in files upstream's host tests cut as names, not `#if`s; the test
copies merged three ways; `TMPDIR=/tmp` for the Q2 suites; and `fndiff.py` for the checklist.

**On the device (dev 29, `V00Ts`, Oct 23).** The user flashed it from the card, where q2remote had put
it (hash checked on the device); About shows CFW 1.2.9 dev 29, and the running `demo` hashes as built.
Over q2remote:
- **Folder Root:** the fifth Playback row reads *Folder Root: Card*, and taps step through the card's
  folders in name order, saving each (`Audiobooks`, `Books`, `MusicLibrary`). Folder itself wasn't
  opened: this Home menu has no Folder card. The setting was put back to Card.
- **Shuffle Songs and Up Next:** Shuffle Songs plays (40 of 417); the held Play/Pause's menu offers
  Up Next, its rows the tracks to come, and Next played the first of them.
- **The heart and the picker:** a tap toggles My Fav and back; the page still swipes after it; a hold
  opens the picker (*Unrated*).
- Not checked: Tidal (no account), Search's OK, videos, crossfade, scrobbles, Coverflow's All albums.
- **Found, older than 1.2.9: the picker has no way out on M1 but a rating** (roadmap U4). A tap outside
  leaves it up; the knob's press, in Volume mode, locks the screen instead; and Now Playing's back
  button is V2.1's (`on_back_onclick`), which closes the page and the picker with it, saving nothing,
  where Return would close the picker alone (`rate_key`).

## 41. U3 step 2: sync to upstream 1.3.0 (Oct 23)

1.3.0, 32 commits past 1.2.9: Mono Audio, Resume Songs' length, Standby Limit, the Wi-Fi signal without
leaving power save, lyrics from tags, Ogg covers, podcasts kept out of the library, and the Wi-Fi
transfer page in English.

| Commit | Change | Why |
|---|---|---|
| `e10130e` | Merge upstream 1.3.0 | 23 hunks in 9 files. Standby Limit's pod row goes before the M1's Knob rows, and its Power row is Q2 only for now, beside Volume Guard. `ringnav_artist_list` is upstream's `library_music` wrapper on the Q2, the M1 keeping its own. In `video.c` upstream forks ffmpeg through `ffmpeg()`; the M1's sound is its own ffmpeg's, so the M1 passes no sound pipe, in the `#else` of the Q2-only branch (the helper has no `M1PLUS` name to test). |
| `8421512` | 1.3.0's names at their M1 values | Tunables copied. The lyrics names are `M1_UNPORTED`; the two read through `I()`/`P()` are a new `M1_UNPORTED_ADDR`, 4, since 0 there is arithmetic on a null pointer. The logo reads with `read_all`. |
| `016b7e4` | Resume Songs' and Mono Audio's icons by name | The rows are shared code the M1 runs, named by V1.32's strings: V2.1's are `pset_memplay` and `pset_balance`. |
| `6469c61` | An artist's albums scoped to music on V2.1 | Upstream's podcast fix tests V1.32's load class `0xff11`; V2.1's `loadAlbumList` loads `0xff01`. Neither `q2only.py` nor a conflict shows such a line: the M1 test's `library_music` check did. |
| `5f99009` | 1.3.0's unported hooks and sites | Lyrics, Standby Limit, the Wi-Fi signal, `FOLDER_NAME`, `ID3_PATH`, `GRID_COVER`. |
| `1337919` | 1.3.0's test cases in the M1 suites | 5 new `NOT PORTED` lines. Mono Audio, Resume Songs (its row and V2.1's Boot volume page) and Bluetooth volume's slow read-back run on M1. |

Results:
- `TMPDIR=/tmp test/q2compare.py 1.3.0 --suites`: Legacy `a89b5587…` and iPod `3aa1e288…` are
  byte-identical to 1.3.0's build, and its 21 suite runs pass (`patch` 1116 and 1498 scenarios).
- The M1 (`work/u3/1.3.0`): `build --build`, `patch` (1042 scenarios, no `KNOWN GAP`, 21 `NOT PORTED`),
  `boot` and its two walks, `playback`, `id3`, `m4b`, `headset_io`, `ldac` and `bluealsa` pass.
- `test/m1plus/ports.py`: 543 rows, 23 `NOT PORTED`.
- `test/m1plus/q2only.py`: 40 lines, each handled (the artist list, the logo, `video.c`).
- `fndiff.py` from dev 29: 145 changed, 21 added, 2 removed, among them Mono Audio, Resume Songs, the
  video's pause timeout, and Folder rows.
- Footprint over 1.3.0's files: +1,420/−286 over 30.

New to the runbook's checks: none; this step used them as they stand. Its one miss the gates didn't
name directly, the artist albums' class, came from a V1.32 literal in shared code.

**On the device (dev 5 of 1.3.0, `V00Zs`, Oct 24).** Not in U3's plan, which flashed 1.2.9 and 1.3.8: the
user chose to flash it too, so 1.3.8's checklist covers 1.3.8 alone and a regression bisects in halves.
The gated build in `work/u3/1.3.0` matched the tree's `source_sha256`; q2remote put its `update.bin`
(`439d1184…`) on the card over dev 29's, and the user flashed it. About shows CFW 1.3.0 dev 5 (the
per-version count includes the gate builds), and the running `demo` hashes as built. Over q2remote:
- **Resume Songs:** Playback Setting's row reads *Resume Songs: 30 min* with V2.1's `pset_memplay`;
  it opens V2.1's Boot volume page re-dressed, and + and − step by five, saved as `RESUMEMIN` (35, back
  to 30).
- **Mono Audio:** the row (`pset_balance`) toggles, saved as `[Q2POD] MONO`, with `/tmp/q2mono` set
  for the player's filter. The user heard it mono, and set it back to Off.
- **An artist's albums:** Taylor Swift's lists her five albums and All Songs (V2.1's `0xff01` class).
  The card has no podcasts or audiobooks, so their exclusion wasn't seen.
- **Video:** the card's MP4 plays, `q2video` owning the PCM with ffmpeg's audio on its pipe, so the M1
  path without upstream's sound pipe works. Paused, `q2video` takes no CPU (1.3.0's key wait), the PCM
  runs dry as upstream's writer is meant to, and Play resumes it; Back ends `q2video`.
- **Off on M1, as meant:** no Standby Limit row (Idle's second page keeps Charge Limit and Low Power);
  the status bar's Wi-Fi icon is stock's.
- **Bluetooth volume:** the user's headset follows volume changes.
- Not checked: Folder's rows (this Home menu has no Folder card).


## 42. U3 step 3: sync to upstream 1.3.8 (Oct 24)

1.3.8, 63 commits past 1.3.0: View Queue in a shuffle's play order and its hold moving a row up next,
Go to Folder, chapters in M4Bs, Swap L/R, EQ Auto preamp and Reset to defaults, playlist editing,
Network Update, LRCLIB and MusicBrainz lookups, quick settings' radio holds, Bluetooth's boot and
incoming links, and the payload's scratch page at 0xb60000.

| Commit | Change | Why |
|---|---|---|
| `995bc97` | Merge upstream 1.3.8 | 17 hunks in 5 files, 11 in `navigation.c`. Upstream's side wins: the new rows take `ICON_*` names; `library_music` is 1 for every class, as upstream's; `ringnav_input` is the M1's include, then upstream's text, without its `#if !M1PLUS`; the playlist row's hold stays in the Q2 branch (V2.1 has no `playlistsmore_page`), the M1's taking the new `cur < 0` return; Bluetooth volume takes upstream's `device_set_volume`, with `BT_VOLUME` and `BT_VOLUME_KEY` (`g_volume`, `"VOLUME"` on the Q2). |
| `4517813` | 1.3.8's names at their M1 values | `IM_WIDGET` is 0x04 on V2.1 too (`input_method_request` @`0x656308`). Battery tunables copied. |
| `7922406` | 1.3.8's sources and header names | Four new payload sources in the M1's copy of `peq.py`'s list, `__udivdi3`, `Q2POD_TAG`/`Q2POD_UA`, and `M1PLUS_UNRESOLVED` for Network Update's `fwupdate_tf`. |
| `20c4a42` | 1.3.8's unported hooks and sites | `write_int_config` and `mclSetOutputWay` are native (V2.1's `BTVOLUME`); the rest wait. `more_image` and `search_key` are named from M1 files. |
| `388af7c` | The knob's volume in receiver mode | 1.3.8 drops `bt__recv_pageflag` from `usable()`, which Knob Navigation leaned on. The knob test found it: a condition removed from shared code shows in neither a conflict nor `q2only.py`. |
| `c45f525` | The payload's state past `__scratch_end` | `link.ld` places only `.scratch`; statics outside it are orphan `.bss` after it, which the segment didn't cover. 1.3.8's `headroom` cache pushed the M1's `stock_rows` onto the heap's first page, and Coverflow's open wrote there. Upstream's Q2 builds are still inside the page: a fix for upstream. |
| `75d67e0` | A2DP held between songs | V2.1's `bluealsa2` starts the Q2's `bluealsa`, so 1.3.8's `--keep-alive=5` applies as is. |
| `b00f7ea` | `CLASS_LOAD_ARTIST_ALBUMS` dropped | No reader since `library_music` is always 1. |
| `f3efb72` | `chapters` in `q2compare.py` | A host suite; it runs `/usr/bin/ffmpeg`, bound in with bubblewrap here. |
| `cd02cf1` | `test/m1plus/suitemerge.py` | `git merge-file` made 16 conflicts of `patch.py`, each a guarded (re-indented) section; matching lines by text left 9 hunks to merge by hand. |
| `0571519` | 1.3.8's test cases in the M1 suites | Guards for the unported features; V2.1's play status word in the chapters case; `boot.py`'s walk taps moved for Reset to defaults and Swap L/R. |

Results:
- `test/q2compare.py 1.3.8 --suites` (under bubblewrap, `TMPDIR=/tmp`): Legacy `fb49c579…` and iPod
  `6239cbc8…` are byte-identical to 1.3.8's build, and its 22 suite runs pass (`patch` 1255 and 1642
  scenarios).
- The M1 (`work/u3/1.3.8`, 1.3.8 dev 1, `V010s`): `build --build`, `patch` (1079 scenarios, no
  `KNOWN GAP`, 31 `NOT PORTED`), `boot` and its two walks, `playback`, `id3`, `m4b`, `headset_io`,
  `ldac` and `bluealsa` pass.
- The scratch page: V2.1's `demo` maps nothing above its data segment's end (0xa10fc8), so 1.3.8's
  0xb60000 and 1.3.9's 0xb80000 only grow the payload's segment.
- `test/m1plus/ports.py`: 553 rows, 32 `NOT PORTED`.
- `test/m1plus/q2only.py`: 22 lines, each handled or Q2 only (the playlist hold, `search_key`, the USB
  prompt's keys).
- `fndiff.py` from 1.3.0 dev 5: 157 changed, 57 added, 3 removed.
- Footprint over 1.3.8's files: +1,418/−285 over 30.

New to the runbook: `suitemerge.py`; `M1PLUS_UNRESOLVED`; the payload source list and rootfs swaps
`m1plus.py` copies; `TMPDIR` set inside `nix develop`; `chapters.py` under bubblewrap.

**On the device (dev 1 of 1.3.8, `V010s`, Oct 24).** q2remote put the gated build's `update.bin`
(`68a606ae…`) on the card, and the user flashed it. The running `demo`'s payload hashes as built (peek
reads it). The user checked by ear and by hand:
- Mono Audio still works.
- Swap L/R, the new eighth row of Playback Setting, swaps the channels.
- Bluetooth keeps its own level on reconnect and holds the stream between songs.
- In receiver mode, the knob keeps the volume.

Over q2remote, with Screen Off set to Off for the pass and back to 30s after:
- **Coverflow** (the payload's `.bss` fix): it opens, swipes and turns with the knob, and opens an
  album's track list. `demo` kept its pid throughout.
- **EQ:** the Simple tab's switch reads *Enabled: Off*. Advanced has the *Reset to defaults* row, and
  Preamp reads *−3.2 dB (Auto)*. Reset wasn't pressed, as it would clear the user's curve.
- **View Queue on a shuffle** (a 1989 folder shuffle, 22 tracks): it lists the shuffle's order, not
  the folder's (07, 04, 15, 01, 12). A Play/Pause hold on the knob-selected third row says *Playing
  Next* and lists it first, and Next then plays it (15/22).
- **Go to Folder:** it opens the playing song's folder. Back walks up the folder tree to the Now
  Playing below it.
- **An artist's page:** Carly Rae Jepsen's albums, newest first (*Artist Album Order: Year*), and one
  album's tracks.
- **Not checked:** Chapters (the card has no M4B).
- **Not on the M1:** Percent Inside (the iPod theme's Battery row), and the lyrics and full-screen-art
  changes (`LYRIC_FOLLOW` unported).

The pass found three M1 gaps, all older than 1.3.8:
- **The hold menu didn't scroll past its fifth row.** V2.1's `sortselect_dialog` view, which the menu
  reuses (`f97348e`), isn't `yslidable`, since V2.1's own sort rows fit. So neither a drag nor the knob
  (a list is the knob's only when it slides: navigation.c's `kind`) reached the rows past the fifth:
  Go to Album, Go to Artist, Go to Folder, Shuffle, Repeat and Group by. Read from `demo`'s memory: the
  view held 12 rows and a 600 px content height, with byte 0x91 clear. With the byte set by hand, the
  menu scrolled, and Go to Folder was checked that way. Fixed: `qm_open` sets `yslidable` on M1
  (pinned in `test/m1plus/patch.py`). Gated on a fresh build (`work/u3/1.3.8-fix`): `build.py
  --build`, `patch.py` (1079 scenarios), `boot.py` in all three modes, `playback.py` and `ports.py`
  pass, and Q2's `update.tar` files are still byte-identical to 1.3.8's. It reaches the device with
  the next flash.
- **Quick Settings' knob stays volume.** `knob_nav_active` leaves the pull-down to stock, so 1.3.8's
  Play/Pause hold there (wheel to brightness or volume, `QSVOLUME`) has nothing to switch. The touch
  slider sets brightness. Roadmap U4.
- **A Now Playing under a folder play doesn't refresh.** Go to Folder from Now Playing, then a play
  from the folder, opens a second Now Playing. Back past the folders reaches the first, which still
  shows the old track and position (*402/417*) beside the new track's time. Roadmap U4.

## 43. U3 step 4: sync to upstream 1.3.9 (Oct 24)

1.3.9 has 17 commits past 1.3.8:
- the hold and More menus wrap, and so does the library's Albums;
- Go to Artist works from Cover Flow, and Cover Flow fits non-square covers whole;
- Frequent and Recent take the library's titles for untitled songs, as My Fav does;
- a track's start sends its folder's speed to the decoder;
- lyrics keep their place on Play/Pause;
- the Cobalt accent, a black status bar in Classic, and Games (Sudoku, Vortex, Solitaire) on the iPod;
- the payload's scratch at 0xb80000, 128 KB, with `.bss` folded into it.

| Commit | Change | Why |
|---|---|---|
| `afa1289` | Merge upstream 1.3.9 | 3 hunks in 2 files. In `build.py`, `VERSION` sits beside the fork's `Q2_TAR_SHA`, and `PAYLOAD_WINDOWS` takes `games_page` beside the M1's `library_page`. In `navigation.c`, `fav_titles` covers Frequent and Recent, after the M1's artist albums block. |
| `2e04b1a` | 1.3.9's tunables on M1 | The Cobalt row of `ACCENTS`: `accent_names`' `_Static_assert` fails the M1 compile without it. `BAR_CLASSIC` dropped, as upstream's. |
| `33b5db0` | 1.3.9's source and scratch bound | `games.c` in the M1's copy of `peq.py`'s list (it compiles to nothing at `IPOD=0`). The scratch check allows 128 KB, as `build.py`'s. The mapping still ends at the ELF's end, which is now `__scratch_end`. |
| `b744073` | `LYRIC_ROWS` unported | 1.3.9's one new site. It is mirrored in `CALL_SITES['q2']` and waits with `LYRIC_FOLLOW`. |
| `feee27a` | 1.3.9's test cases in the M1 suites | `suitemerge.py` merged `build` and `playback` cleanly and left 10 hunks of `patch`. The iPod slider case went in as upstream wrote it, under its `variant=='ipod'` guard. The `LYRIC_ROWS` case went in as `not_ported`, as `LYRIC_FOLLOW`'s is. The 8 library hunks stayed out: they shift row counts for iPod's Games row, and the M1's library cases run its own page (`LIBRARY_INIT`), where the counts are the M1's. |
| `87971d4` | The runbook's V1.32 number check | A load class or stock address in shared C fails nothing, so `docs/m1plus-sync.md` now lists the tag's hex literals for a check against V2.1's `demo`. Device passes set Screen Off to Off. |

Checked by hand:
- **`q2only.py 1.3.9`** lists 17 lines. The `offsets.inc` tunables are mirrored above, and the `playback.c`
  wheel lines are `#if IPOD` (Vortex).
- **V1.32 numbers in the tag's C:**
  - `fav_titles`' 0xf008 and 0xf007 are V2.1's Frequent and Recent too: V2.1's `guide_page_init`
    loads 0xf00a, 0xf008 and 0xf007, and so does `loadLocalClassList`.
  - `ringnav_lyric_rows` calls V1.32's lyric row builder by its address (`0x529f0c`). On M1 it links,
    since the build keeps the `ringnav_*` entry points, but nothing calls it until `LYRIC_ROWS` is
    ported (roadmap U4).
  - `list_delete` is iPod only.
- **`ring_list`** now reads the top window's name. On M1, `album_page` also holds an artist's albums
  (`0xff01`), and they keep hard ends, as an album's songs do.
- **The orphan `.bss`** that section 42 found is fixed upstream by 13f04f0, so there is no PR to send.

Results:
- **`test/q2compare.py 1.3.9 --suites`:** Legacy `cdbc6749…` and iPod `e306e72e…` are byte-identical to
  1.3.9's build, and all 22 suite runs pass (`patch` 1262 and 1679 scenarios). `coverflow`, `peq` and
  `remote` differ in text from 1.3.9's, by the same fork seams as at 1.3.8.
- **The M1** (`work/u3/1.3.9`, 1.3.9 dev 1, `V012s`, `update.bin` `a5671299…`): these pass:
  - `build --build`;
  - `patch`: 1084 scenarios, no `KNOWN GAP`, 32 `NOT PORTED`;
  - `boot` and its two walks;
  - `playback`, `id3`, `m4b`, `headset_io`, `ldac` and `bluealsa`.
- **`test/m1plus/ports.py`:** 553 rows.
- **`fndiff.py` from 1.3.8 dev 1:** 18 changed, 8 added, 0 removed. For the final device pass:
  - Cover Flow's Go to Artist (`scoped_open`, `artist_under`) and its non-square covers (`decode`);
  - the hold menu's wrap, with section 42's scroll fix (`qm_open`, `ringnav_dispatch`);
  - Albums' wrap and the Frequent and Recent titles (`ringnav_localclass`);
  - a folder's speed at a track's start (`playback_track_speed`);
  - the PEQ editor's rename (`peq_ui.c`).

  The playlist editor's changes (`ple_*`) don't run on M1.
- **Footprint over 1.3.9's files:** +1,421/−285 over 30. That is the 1.3.8 step's, plus section 42's
  three lines.

New to the runbook:
- a rule for V1.32 numbers in shared C, with the scan;
- Screen Off set to Off for a device pass.

## 44. U3 step 5: sync to upstream 1.4.2 (Oct 24)

1.4.2 has 10 commits past 1.3.9, through 1.4.0 and 1.4.1:
- EQ Advanced's Auto preamp cuts for the playing sample rate (`peq_auto`), and its row shows both cuts;
- Audio and System settings wrap at their ends (`contexts.inc`'s `RING`);
- a boot clears a Simple EQ comparison left on (`peq_boot`), and playback's checkpoint poll takes its
  lock once every 5 s;
- Audio settings' **MQA** row, off by default: hciplayer's start-of-track MQA probe broke gapless;
- System settings' **Apps** (the Q2 Shelf) installs Rockbox, its themes, Spotify and the card apps
  (Deezer, Soulseek, File Browser) from GitHub; the card app host (`addon.c`) runs them, with a
  Streaming row each, and stops them before USB storage;
- the iPod's games polished.

| Commit | Change | Why |
|---|---|---|
| `b98d548` | Merge upstream 1.4.2 | 9 hunks in 4 files. In `build.py`, `VERSION` beside `Q2_TAR_SHA`, and `PAYLOAD_WINDOWS` takes the app host's pages beside `library_page`. In `navigation.c`, `reorder`'s 32 rows keep the M1 guard, the MQA and Apps rows join the `ICON_`/`VIEW_` names, and Streaming's new comment sits inside the M1's `#if !M1PLUS`. In `peq_ui.c`, `row_dim` returns its label, with `UI_W` and the `STYLE_` names. In `playback.c`, `peq_boot` goes inside `ringnav_bootmode`'s `#if !M1PLUS`, and `ringnav_mode`'s `mqa_sync` sits beside the M1's `BOOT_MODE_RET`. |
| `019ea7d` | `addon.c` on M1, `usbmode_page_init` unported | `addon.c` in the M1's copy of `peq.py`'s list: the shared code calls its `addon_*` entry points, which do nothing with no card app running. The USB mode hook waits with the app host (U4). |
| `5c39b84` | MQA's row on M1 | `ICON_DSDOUTPUT`: V2.1's theme names it `pset_dsdoutput`. V2.1's hciplayer takes the same `{mcl-mqadecodemode\N}`, and `MCL_FD` is V2.1's, so the row and `mqa_sync` work as on the Q2. |
| `fab1e78` | No Apps row on M1 | `!M1PLUS` on `ringnav_systemset`'s Apps row: it opens the Q2 Shelf, which installs Q2 software and the card apps, all U4. |
| `e2c67a5` | `peq_boot` on M1 | V2.1's `config_init` never calls `ringnav_bootmode` (`BOOT_MODE_CALL` is native), so `ringnav_mode` runs `peq_boot` on the call that returns to `BOOT_MODE_RET`: the same point in the boot. |
| `c26f42f` | 1.4.2's test cases in the M1 suites | `suitemerge.py` merged `playback` cleanly and left 6 hunks of `patch`. The checkpoint poll's case writes V2.1's play status word (`PLAY_STATUS`), as the chapters case does. The M1's boot case checks `peq_boot` at `BOOT_MODE_RET` and MQA's mode at `config_mplayer`, as the Q2's does at `ringnav_bootmode` and `player_initconfig`; without the call, `peq_boot` isn't linked and the suite fails. MQA's cases take the M1's view and icon names, and V2.1's foreground rebuild now restores 9 rows. Spotify's browser opens from `streaming()`, through upstream's `add_on_row`. `boot_row` has no Apps row on M1. The card apps' cases and the Q2 Shelf's go behind `usbmode_page_init`, with a `not_ported` line each. |

Checked by hand:
- **`q2only.py 1.4.2`** lists 7 lines: Streaming's card app rows (U4, with the app host) and
  `ringnav_bootmode`'s `peq_boot` (`e2c67a5`).
- **V1.32 numbers in the tag's C:** colours, `MSG_NOSIGNAL` (0x4000, as on MIPS Linux), `music_records`
  no longer taking My Fav (0xf00a), and `songs_open`'s 0xf001, which only the card apps reach.
- **The settings wrap** reaches V2.1's pages as they are: their windows are named `playset_page` and
  `sysset_page` too (`raw/ui/playset/playset_page.bin`, `raw/ui/systemset/sysset_page.bin`).

Results:
- **`test/q2compare.py 1.4.2 --suites`:** Legacy `71211893…` and iPod `bcd53392…` are byte-identical to
  1.4.2's build, and all 22 suite runs pass (`patch` 1302 and 1731 scenarios). `coverflow`, `peq` and
  `remote` differ in text from 1.4.2's, by the same fork seams as before.
- **The M1** (`work/u3/1.4.2`, 1.4.2 dev 1, `V013s`, `update.bin` `0795d564…`): these pass:
  - `build --build`;
  - `patch`: 1087 scenarios, no `KNOWN GAP`, 34 `NOT PORTED`;
  - `boot` and its two walks;
  - `playback`, `id3`, `m4b`, `headset_io`, `ldac` and `bluealsa`.
- **`test/m1plus/ports.py`:** 555 rows.
- **`fndiff.py` from 1.3.8 dev 1**, the last build on the device: 62 changed, 53 added, 2 removed. For
  the final device pass:
  - section 43's list (Cover Flow's Go to Artist and covers, the hold menu's wrap and scroll, Albums'
    wrap, Frequent and Recent titles, a folder's speed at a track's start);
  - EQ Advanced's Auto preamp per rate (`peq_auto`, `autos`, `auto_text`, `peq_compile`);
  - Audio and System settings wrapping at their ends (`context_id`, `ringnav`);
  - MQA's row, its send on a connect, and a gapless album with it off (`mqa_*`, `ringnav_mode`);
  - a Simple EQ comparison left on, cleared at boot (`peq_boot`);
  - no Apps row in System settings (`ringnav_systemset`).

  `addon.c` links (its entry points are called from shared code) and does nothing with no card app.
  The playlist editor's changes (`ple_*`) don't run on M1.
- **Footprint over 1.4.2's files:** +1,429/−287 over 30. The new seams are MQA's `ICON_DSDOUTPUT`, the
  Apps row's `!M1PLUS` and `peq_boot`'s `#if M1PLUS`.

**On the device (dev 1 of 1.4.2, `V013s`, Oct 24), before the batch of ports.** This flash is the first
time the device runs 1.3.9's scratch move and 1.4.2's changes. The gated build was flashed as kept:
`test/m1plus/build.py --build work/u3/1.4.2` passed on the clean tree at `895832e`, so its
`source_sha256` is the commits'. q2remote copied its `update.bin` (`0795d564…`) over 1.3.8 dev 1's, and
the user flashed it.

The user checked by ear and by hand:
- playback;
- a Bluetooth connection and its volume;
- Mono Audio and Swap L/R.

Over q2remote, with Screen Off set to Off for the pass and back to 30s after:
- **Boot and memory:**
  - the running payload hashes as built;
  - a reboot, then about 30 minutes of playback across track changes and Cover Flow;
  - the screen going off and waking to the lock screen;
  - `demo` kept its pid, and `/proc/kmsg` (logged to the card) shows no fault.
- **Settings:** System and Playback settings carry over at both ends: the end detent stops, and the
  next one after a pause wraps (`edge_wraps`). Playback's last row is **MQA: Off**, the default.
  System settings has no Apps row.
- **EQ:**
  - A Simple comparison left on (`mode` 0, `hold` 1 in `peq-active`, set with the page open) is
    cleared by a reboot (`peq_boot`).
  - Advanced's Preamp reads *Auto (44.1: −3.2 / 48: −3.2)*, and reads the same while a 96 kHz FLAC
    plays (*Lies of P Overture*). The per-rate cut itself is hciplayer's (`prepare`), covered by the
    host's `peq` suite.
  - Saving the EQ rewrote 1.2.2's shorter `peq-active` record in the current layout. The PEQ bytes
    are unchanged.
- **Hold menu:**
  - A song's menu (Frequent) scrolls past its fifth row to Go to Album, Go to Artist and Go to Folder,
    by the knob and by a drag (section 42's fix).
  - It wraps at both ends, as does an artist's menu.
- **Albums** wraps. **Frequent** lists titles (no song on the card is untitled).
- **Cover Flow:** it opens, swipes and turns with the knob, and its menu has Go to Artist. Previous
  leaves it for the Q2 Pod page.
- **Speed:** 1× (`g_playspeed_mode` 0) after the track changes. A folder set to another speed wasn't
  tried, as it would change the user's library.
- **Not checked:**
  - Cover Flow's non-square covers (none found on the card);
  - gapless with MQA off (by ear);
  - MQA's send on a connect.

The pass found three M1 gaps, all older than 1.2.2 (roadmap U4):
- **Go to Artist does nothing**, from a song's menu and from Cover Flow's. `qm_goto` (unchanged
  since Oct 8) opens `artistinfo_page` with V1.32's context.
- **Go to Album opens the playing song's album**, not the row's: on *Comeback* (*The Loneliest Time*)
  it opened *Dedicated Side B*. `qm_goto` fills V1.32's `g_local_classinfo_save` for
  `playerjumpinfo_page`, and V2.1's page reads the playing song.
- **The hold menu closes only by OK** (V2.1's `button_return`, which `qm_back` takes). Neither a tap
  outside nor Previous closes it. This is the same as dev 29's rating picker.

The album track list's touch hold played the row again (dev 21's gap: `g_menu.rows` read 13 for 12
tracks). The Play/Pause hold fails there for the same reason.

## 45. U3's batch of ports, and 1.4.2 dev 2 and dev 3 on the device (Oct 24)

The batch ports the features that were finished by 1.4.2, whose V2.1 function has V1.32's shape and
which nothing ties to the Q2 (roadmap U3). Each was found in V2.1's `demo` before it was hooked, and each
is its own commit, so one row turns it off. The extra time zones went to U4 (the user's choice): V2.1
keeps their labels as a pointer table its row layout copies onto the stack. Chapters needed no code: it
was built and tested on M1 already, and V2.1's rootfs has `/usr/bin/ffmpeg` (FFmpeg 4.2, `ffmetadata`).

| Commit | Port | What V2.1 needed |
|---|---|---|
| `459fbb1` | Lyrics from tags (`mclLoadExLyric`, `0x5d41e4`) | The lyric list and its lock off GOT[gp−0x7f4c] (`0xa0aae4`, `0xa0aaf0`), as `mclGetLyricSize` reads them; the M1's own `libtag_c` offsets (`0x98a0`, `0xb48c`, `0xb6b0`) and demo's GOT slot for `taglib_file_new` (`0xa03584`). V2.1 has one reader of the lyric times, its row builder (`0x53a42c`), and no counterpart of V1.32's `label_title` line. |
| `a74ea07` | Online lyric and cover search (`kugou_obtainlyric` `0x509ee4`, `kugou_obtaincover` `0x50aa78`) | Both and `online_*keyword_info` are V1.32's but for data addresses. `test/m1plus/build.py` pins `keyinfo`'s title, album and artist at +0x200, +0x400, +0x500. |
| `b117f1a` | A built-in wallpaper through a reboot (`LOCKSCREEN_ACCESS`) | `config_init`'s and `get_screensaver_image`'s `access` calls (`0x4e6218`, `0x4d75b0`) to `lockscreen_access`, an M1 call site, and the link keeps the symbol. V2.1's `get_screensaver_image` also wrote `screensaver_default` to config.ini. |
| `965d9dc` | A View Queue pick in a shuffle's order (`start_playqueue`, `0x4e47d0`) | The hook's key is V2.1's name; the payload's `player_start_queue` alias reaches it. |
| `c6e60e8` | Spoken audio out of Songs by filename and format (`toolsQueryDbTableAndSort`, `0x5ee9ac`) | V2.1's title sort (`sort_first_alphabet`) runs `toolsQueryDbTable`, already hooked; only `sort_filename` and `sort_format` run this one. The case drives all three. |
| `1df6b78` | The Wi-Fi signal from the driver (`networkGetWifiSignal`, `0x5d76a8`) | The same `rtl8733bs` driver, its `wlan0` with `rx_signal`. |
| `0b0440d` | Standby Limit (`toolsIntoStandby`, `0x5e5228`) and its Power row | `into_standby` makes V1.32's `device_standby`'s calls; the M1's `rtc-ingenic` has `since_epoch` and `wakealarm`. The seam narrows to Volume Guard's row. |
| `514b4a4` | The time zones' port row | V2.1's layout, for U4. |
| `e43141a` | Online lyrics kept (`LYRIC_SOURCES`, found on dev 2) | V2.1's `online_lyricthd` runs NetEase's `com163_obtainlyric` after the search in every case (`0x50a1e4`), which overwrote LRCLIB's find. A find now branches past both NetEase calls, the Q2's order. |

Results:
- **`test/q2compare.py 1.4.2 --suites`:** Legacy and iPod `update.tar` byte-identical to 1.4.2's build, all
  22 suite runs pass.
- **The M1** (`work/u3/1.4.2-ports2`, 1.4.2 dev 3, `V015s`, `update.bin` `3ae06235…`): `build --build`,
  `patch` (1120 scenarios, from 1087; 29 `NOT PORTED`, from 34; no `KNOWN GAP`), `boot` and its two walks,
  `playback` (its View Queue pick cases now run), `id3`, `m4b`, `headset_io`, `ldac`, `bluealsa` and
  `ports.py` pass.
- **`fndiff.py` from 1.4.2 dev 1:** 3 changed (`ringnav_lyric`, `ringnav_powermanager`, `ringnav_about`), 12
  added (`onlinematch.c`, `lockscreen_access`, `ringnav_start_queue`). The Standby, Wi-Fi and sort
  functions were linked already; only their hooks are new. Dev 3 changes one `demo` word over dev 2.

**On the device (dev 2, `V014s`, then dev 3, Oct 24),** over q2remote with Screen Off set to Off for the
pass and back to 30s after:
- The running payload hashes as built; About reads 1.4.2 dev 2, then dev 3.
- **Wallpaper:** Graphite (`q2pod:graphite`) survived both flashes' reboots, on the lock screen and in
  config.ini.
- **Lyrics from tags:** a test MP3 with an ID3 USLT frame and no `.lrc` shows its lyric line, the page at
  its top.
- **Online search:** on dev 2, *Tug of War* (Carly Rae Jepsen) came back with *Bucket*'s lyrics, and the
  lyric file had no BOM: NetEase's, not the payload's. LRCLIB had the song (12 synced results), and a
  probe built against V2.1's libcurl fetched it on the device (HTTP 200, 192 KB, through the bundled CA),
  which led to `online_lyricthd`'s second NetEase call. On dev 3 the file starts with the payload's BOM
  and holds *Tug of War*'s lyrics. The covers list *Tug Of War*'s covers first, then Kugou's; the grid
  takes 30–50 s to fill, MusicBrainz's requests included. `keyinfo` on the device held the file name,
  title, album and artist at the pinned offsets.
- **View Queue in Shuffle Songs:** a pick in stock's View Queue dialog went into the order (cursor 0→1,
  `order[1]` the pick, history 166 → 169).
- **Wi-Fi signal:** the status bar reads `rx_signal` every 2 s (the cache's stamps), −58 dBm, the radio's
  own level in `/proc/net/wireless`.
- **Chapters:** the test M4B's 10 chapters list with their times (`ffmpeg` reads them in 0.9 s), and a pick
  seeks to the chapter's start (50:36).
- **Standby Limit's row** steps 1 h, 8 h, 24 h and Off, saving each.
- `demo` kept its pid, and the kernel logged no fault.

**Standby Limit at its limit** (dev 3): with the limit at 1 h, the cable out and the music paused, a
logger on `/mnt/data` wrote the time, uptime and `wakealarm` every 5 s. It stopped at 02:24:23 UTC
(Auto-standby's 5 minutes), and wrote one more line at 03:24:29, the RTC 3605 s on, with the alarm
already cleared: the alarm woke the device an hour into Standby, and it powered off, as the user saw.
The limit went back to Off, and the log was removed.

Not checked: Songs by filename and format. The user's Home has no Songs card, and their sort is by
title.

## 46. Polish before 1.4.2-m1.1: the knob on Home, the menus' exits, the look (Oct 25)

The roadmap's section 7, the knob on Home (the user's request), and the two touch gaps from earlier
passes, on `polish/1.4.2`. Each item is M1 code; the shared files gained only `#if M1PLUS` lines or
named literals.

| Commit | Change |
|---|---|
| `8420f66` | **The knob on Home** (`m1plus_nav_home.c`). V2.1's Home is a `slide_view` of card grids that no ringnav pane matches, so Knob: Navigation's turns did nothing there. A focus now steps through the cards in reading order, sliding `home_sview` to the card's page (`slide_view_set_active_ex`, animated); the press clicks the card's image; the lists' rounded frame shows it, with the lists' end detent and wrap; a touch hides it, a rebuild drops it. |
| `d0324b9` | The real-grid harness zeroes the builder's stack: its mocked `memset` had left the name buffer to chance. |
| `4b51cae` | **Exits.** A press outside the hold menu closes it, as OK does; one outside the rating picker, Now Playing's back button included, closes the picker alone. Previous closes the hold menu in Knob: Navigation. |
| `f518292` | **`page_list` rows** (Shuffle, Ratings, Long Songs, Internet Radio, Books, Spotify, View Queue, Coverflow's lists) in V2.1's 64 px row: tile, caption left at x 12, grey detail, `right_arrow` (`m1plus_coverflow_rows.c`). |
| `9cf4182` | **Streaming icons** at V2.1's 40 px (`row_spotify`, `row_radio`). |
| `b656935`, `35a54fb` | **Now Playing's info lines** (`NP_INFO_CALL`, V2.1 `0x53bebc` to its fill `0x539c40`): V2.1's five lines spaced, "File Size: 20.05 MB". The M1 link now keeps every call site's routine. |
| `8f84a10` | **Knob: Navigation on V2.1's settings pages** (`m1plus_contexts.inc`), found on dev 4: Date and time's menu is V2.1's `typedatetime_page`, which no context named, so the knob turned the volume there. An audit of V2.1's page assets added Automatic Time Set, Screen Rotation, Theme, and the DSD, USB, USB volume and ripping settings. |
| `3f8efcd` | **Pickers open on their checked option** (`CHOICE_CHECK`), found on dev 6: V2.1 marks it `selected`, not V1.32's `select`, so every M1 picker had opened on its first row. |

Results (dev 7, `V019s`, `update.bin` `19deac75…`): Q2 Legacy and iPod byte-identical to 1.4.2's
build and all 22 Q2 suite runs pass; the M1's suites pass, `patch` with 1133 scenarios and 28
`NOT PORTED` (NP_INFO_CALL's gone), and the three qemu walks, `boot.py`'s now turning the knob on Home.

**On the device**, dev 4 (`V016s`), dev 6 (`V018s`) and dev 7 (`V019s`), over q2remote:
- **Home:** the frame stepped System Setting, Recent and Q2 Pod, stopped at the end, and after a pause
  wrapped to TIDAL, Home sliding to page 1; two turns and the press opened Album; Previous came back with
  the frame kept; a touch hid it.
- **Exits:** a tap below the hold menu closed it without opening the row under the tap; Previous closed
  it; a tap outside the rating picker, and the back button, each closed the picker alone, the song
  unrated.
- **Rows:** Internet Radio's menu and stations, the Q2 Pod page's Spotify and Internet Radio icons.
- **Info:** "Album: Tug Of War", "Genres: pop", "Era: 2008", "File Size: 20.05 MB", "Location:
  SD:/MusicLibrary/…".
- **Coverflow:** a tap centres a side cover, and a 200 px swipe in 0.6 s moved two covers.
- **Settings pages** (dev 6): Date and time, Automatic Time Set, Theme and Screen Rotation navigate by
  the knob. **Pickers** (dev 7): Automatic Time Set opened on New York (checked by the user), and Screen
  Off on its checked option.
- `demo` kept its pid and the kernel logged no fault.

During dev 7's check, a chained wake-and-tap command landed on Screen Off's rows (touch works on a
dark panel) and set it to 15s; it went back to the user's 1 min.

Left for later (roadmap section 7 and U4): Coverflow's back arrow over its left cover; the picker frame
reaching into the scroll bar; Knob: Navigation on V2.1 pages outside System Setting and on Set Time
Manually.

## 47. The last of the 1.4.2 catch-up: U4's fixes, playlist editing and card apps (Oct 25)

Before 1.4.2-m1.1, the user chose the U4 rows to finish: the open device bugs, the fix call sites,
lyrics, Bluetooth, playlist editing, and card apps with System settings' Apps. Quick Settings' knob
became Q2 only. The battery and settings rows, time zones, Network Update, games and the iPod UI wait.
On `catchup/1.4.2`, with each commit gated. Every address is V2.1's, pinned in `test/m1plus/build.py`.

| Commit | Port | What V2.1 needed |
|---|---|---|
| `21b04e7` | Coverflow's track titles left-aligned | `to_tracks` restyled `page_row_detail`'s caption with the Q2's centred style, centred in a 270 px box at x 12 (x 147). The restyle is the Q2's alone. |
| `d79d5da` | A manual Play/Pause is marked (`player_play_pause`) | V2.1's `play_pause_music` (`0x4e43b4`), `(void) -> int` as V1.32's: hooked. |
| `2f83b21` | A FLAC's `ALBUM ARTIST` (`toolsGetMusicInfo`) | V2.1's `0x5ec6a8`, `(a, info, path)` and `+0x580`, as V1.32's: hooked. |
| `51631d5` | A folder scan refreshes tags (`SCAN_REFRESH`) | `toolsLoadAllFile`'s bal `toolsCheckItemExist` at `0x5eff54`, V1.32's word; the same `songtable` schema and `+0x680..0x688`. |
| `bf470a6` | A folder named with `%` (`FOLDER_NAME`) | The row text is a private PIC routine, `0x532e34` (bal'd from `0x533124`), not `folder_create_tablerow`: V1.32's three words, `tk_strncpy` at GOT −0x3300. |
| `b35a790` | A CUE track's file tags (`ID3_PATH`) | `get_id3info`'s `strcpy(playsong_id3info, path)` at `0x4dff4c`. |
| `bea081d` | Ogg and Opus art in the grids (`GRID_COVER`) | `parse_albumcovertask_thd`'s `toolsGetAlbumCover` jalrs `0x4dd6a8` (the Albums grid's), `0x4de8a4`, `0x4de960`, all under `parse_cover_mutex`. |
| `60af6ff` | Now Playing's art through ffmpeg (`PLAYER_COVER`) | `parseplaycover_thd`'s `toolsGetExternCover` at `0x4df228`, under `parse_cover_mutex`, which the grids and Coverflow share: `m1plus_player_cover` drops it around ffmpeg. |
| `9455e93` | The lyrics' top row whole (`LYRIC_FOLLOW`) | The timer's `scroll_view_scroll_to(scroll_lrc, 0, y, 10)` at `0x53ad64`. |
| `1dca7e7` | The lyrics keep their place (`LYRIC_ROWS`) | The builder is `0x53a240`, bal'd from `show_player_face` at `0x53bed0`; `LYRIC_ROW_BUILDER` names the shared literal. |
| `b0f47b0`, `210f695` | Bluetooth's boot and incoming links (`BT_INIT`, `BT_PARAMS`, `BT_STATUS`, `BT_AUTOLINK`) | V1.32's words in `platform_init`, `config_bt_init`, `openBluetooth` and `autoLinkBluetooth`. `BTLINKMAC` `0xa041d0` (`readBtLinkMac`), the callbacks `0x4d4738` and `0x4d2310`. |
| `0c5d88a` | The hold menu's Go to Album and Go to Artist | No `artistinfo_page`, and V2.1's `playerjumpinfo_page` shows the playing album: `album_page` with `{0xf004, record}` and `albuminfo_page` with the record copied last into the showlist. `cur_classtype` is put back as the page closes. |
| `c3b908b` | A hold on an album's tracks | `albuminfo_page`'s head (cover, Play All) is a tap target: its entries go before the showlist's rows. |
| `ef403a6` | A Folder play's Now Playing (`FOLDER_PLAY`) | The folder file click (`0x531e94`) opened a second `playing_page`: the open one closes first, unanimated, so Back goes to the folder. |
| `e47f232` | Knob: Navigation on V2.1's other lists | `m1plus_contexts.inc` rows: View Queue's dialog, the Home editor, `guide_page`, search, online search, CD Ripper's pages. |
| `864a3b6` | Quick Settings' wheel switch: Q2 only | The user's choice. |
| `282cd90` | Playlist editing | No `playlistsmore_page`: a playlist row's hold opens the editor. The row's `list_item` is named its `pdeq_playlist` index (`0x53e6d0`); add mode is `playlist_page_init`'s context >> 16 (`0xa06f50`). V2.1 deletes playlists itself and renames none. |
| `5efb249` | Card apps and Apps | `usbmode_page_init` (`0x545dd8`) hooked. Apps sits before System Update and offers no Rockbox. The Q2 Pod page lists the apps; the QR page is upright. The apps are static Go binaries (MIPS32, soft float), and q2-librespot needs only V2.1's glibc 2.28. |

Results (`catchup/1.4.2` at `5efb249`): Q2 Legacy and iPod byte-identical to 1.4.2's build; the M1's
suites pass, `patch` with 1222 scenarios and 17 `NOT PORTED`, and the three qemu walks, `boot.py`'s
System Setting end now with Apps. The port report has 52 hooks and 25 call sites on M1.

**On the device**, dev 8 (`V01As`, `update.bin` `dd9044ff…`), over q2remote, Screen Off set to Off for
the pass and back to 1 min after:
- **Passed:**
  - Coverflow's track titles are left at x 14.
  - From Coverflow's tracks, Go to Artist opens Carly Rae Jepsen's albums, and Back returns.
  - From Recent, Go to Album on "Porsche (feat. MØ)" opens Pop 2.
  - A hold on Pop 2's "Lucky" opens Lucky's menu (`st.qm_rows` 10, `st.qm_idx` 2).
  - After Go to Folder from Now Playing, a play of "Tell Me" leaves one Now Playing. Back goes to the
    folder, up the folders, and Home.
  - The knob moves Recent's list and the ⋯ menu's rows, and on search the volume stays.
  - Lyrics fetched from LRCLIB: the top row shows whole as the song follows, and stays through
    Play/Pause.
  - A folder "Q2Pod Test 99% Invisible" draws as written (made for the check and deleted after).
  - Apps lists Spotify and the card apps, no Rockbox; its GitHub check marks Spotify's update.
  - File Browser installs (`q2-v1.2`) and gets a row after Spotify. It opens its upright QR page and
    serves `http://192.168.1.210:8000` (200), then turns off and is removed. Its leftovers are deleted.
  - Deezer, Soulseek and File Browser each run on the M1's kernel (`-h`, exit 0).
  - The user checked Bluetooth: a headset linking during the boot reconnect, and a manual pause kept.
- **Found, then fixed:**
  - Back after a Go to showed the opened page's list in Recent (`2a2de53`): albuminfo_page's load
    replaces `pdeq_showlist`, which Recent draws from as it comes back.
  - The knob turned the volume on Now Playing's queue panel, `playqueue_dialog` (`96ed037`); the
    `playmore_dialog` row is the ⋯ menu.
  - Previous didn't close those two dialogs, which have no back button (`a416e9a`).
- **Not checked:**
  - Playlist editing and the Home editor's knob (the Playlists card isn't on the user's Home).
  - CD Ripper's pages, and `datetime_page`'s knob.
  - Ogg/Opus, CUE, WebP and rescans (the card has none).
  - A card app ending as USB storage takes the card.

**On the device**, dev 9 (`V01Bs`, `update.bin` `b59edb5e…`), a testing-only pass over q2remote, Screen
Off, the volume and the Home cards back to the user's values after:
- **Passed:**
  - The three dev 8 fixes: after Go to Album and Go to Artist from Recent, Back shows Recent's own
    list, and a hold on it reads it; the knob moves the queue panel's rows; Previous closes the queue
    panel, the ⋯ menu and the Home editor.
  - The Home editor (a swipe past the last page): its knob works.
  - The Playlist card opens V2.1's playlist page, and a hold on a playlist's row opens "Editing: tad".
  - Add Songs ticks rows with V2.1's "selected", and its Search filters. Remove from Playlist works,
    Done closes, and the playlist holds the result. The test playlist was deleted after.
- **Found, then fixed:** Move Up and Move Down said "Could not save playlist" (`c5f85c9`).
  `ple_mutate`'s temporary id came from a HAVING with no GROUP BY. V2.1's libsqlite3 is 3.19.3, as
  V1.32's is, and refuses that query ("a GROUP BY clause is required before HAVING"). Only SQLite 3.39
  and later accept it, and the harness runs the host's. On M1, `PLE_TEMP_ID_SQL` is a CASE that gives
  NULL at the top id, and the harness now refuses HAVING without GROUP BY there, which fails the old
  query's touch Move Down. The Q2 has the same bug: an upstream pull request is drafted (roadmap
  section 6).
- **Not checked:**
  - `datetime_page`'s knob: Set Time Manually is greyed while Automatic Time Set is on, and the user's
    setting was left alone.
  - CD Ripper's pages.
  - Ogg/Opus, CUE, WebP and rescans (the card has none).
  - A card app ending as USB storage takes the card.

**Dev 10** (`V01Cs`, `update.bin` `4cb5773a…`, at `e992c9b`, full gates passed), a testing-only pass of
the Move fix, with Screen Off, the Home cards and the playlist table back as they were after: in a
new playlist of "The 1", "22 (Taylor's Version)" and "26", Move Down on "The 1" and Move Up on "26"
each moved the song with no error, and after Done V2.1's own playlist page showed "22 (Taylor's
Version)", "26", "The 1".

## 48. Merge step: sync to upstream 1.4.5 (Oct 26)

The first step of the [cadence](m1plus-sync.md#cadence): `drift.py` found 1.4.8, 85 commits past 1.4.2
and 4,257 surface lines, over the trigger, and planned 1.4.2 → 1.4.5 → 1.4.8. 1.4.5 has 38 commits
past 1.4.2, through 1.4.3 and 1.4.4:
- settings in grouped lists, a switch for each on/off row (`list_toggle`) and a chevron on each row
  that opens a page (`list_row_into`, `row_into`); Play/Pause's hold at 700 ms;
- Library > Era, albums by decade; Coverflow's Sort and Refresh moved to Display settings, and Go to
  Album opens the album's tracks in Coverflow;
- Latin-1 and Windows-1252 tags and CUE sheets kept out of GBK, hidden folders out of the scan, and
  lyrics tags in LRC form timed;
- the App Store (System settings' Apps) lists `sources.list`'s apps; Spotify's Downloads hub;
  Streaming's per-service switches, and Baidu Netdisk's row gone; Tidal Downloads' Clear All;
- the PEQ's value and name edits over the title, the first key replacing the value;
- battery: Tidal's start poll, stock's pollers idle while dark, hciplayer's pause loop;
- Snake (iPod), and q2remote's exit status, `state`, `wake`, `push`, `pull`, `install`, `log`, `find`.

| Commit | Change | Why |
|---|---|---|
| `f1d8998` | Merge upstream 1.4.5 | 32 hunks in 9 files. `navigation.c` (13): Coverflow Sort and Refresh before the M1's knob rows in the enum, `pod_values`, `pod_keys` and the names; the new rows and `list_row_into` take the `VIEW_`/`ICON_` names (no icons on V2.1's Display); App Store keeps `apps_before_update`; `rate_saved`'s one argument; `svc_row` and `shows_image` inside the M1's Streaming `#if !M1PLUS`; `ple_tick` returns its tick at `PLE_TICK_X`; Go to Album's `GOTO_ALBUM_PAGE` beside `coverflow_shows_album`. `netupdate.c`: `sources.list`'s `check()`, `sh_rows` skipping Rockbox on M1. `peq_ui.c`: `row_dim`'s flags with `UI_W` and `STYLE_` names. `radio.c`: the heart at `SPOT_HEART_X/Y`, whose iPod Y `m1plus_q2.inc` follows. `build.py`: `VERSION` and `REPO` beside `Q2_TAR_SHA`, `build(repo=)` before the hand-off. `q2remote.py` (7): upstream's rework with the M1's knob, held tap, Goodix-CTP tap and swipe, and `peek`; `event_writer` takes both its 0 and the M1's delay lists. `README.md` kept ours; `internals.md` and `remote.md` took upstream's text with the M1 notes and rows. |
| `023f6da` | Compile and link | `IM_KEYBOARD` is V2.1's 0x08: its keyboard-close handler compares and closes that field (`0x69430c`), where V1.32's is 0x0c. V2.1 has no `edit_set_select`: `m1plus_peq.h` calls `text_edit_set_select` on the edit's model at +0xbc, where `edit_set_cursor` reads it (`0x62a28c`). `ALBUM_YEAR`, `ALBUM_GROUP`, `DARK_POLL_US` copied; `Q2POD_REPO` is the M1's repo; `row_into` and `page_row_detail_into` in V2.1's rows. |
| `297a5bd` | The new sites | `PLAY_HOLD`, `TAG_TEXT`, `CUE_TEXT`, `SCAN_DIRS`, `STREAM_POLLS`, `DARK_POLLS` mirrored in `CALL_SITES['q2']` and `unported` on M1. V2.1 has the routines (`toolsFixId3ErrorCode`, `toolsIconvConvert`, `toolsLoadAllFile`, `mclSyncPlayerStatus`, the cover threads); the words are to be found. |
| `317286b` | The switches | Upstream's `list_toggle` names the Q2's `switch_on`/`switch_off` and sizes from the row's height, which a V2.1 row only gets from its list: on M1 Mono, Swap, MQA, Charge Limit, Low Power, Resume on Connect, the PEQ's Enabled and Band showed no state. The M1's draws V2.1's 57x28 `sset_on`/`sset_off` at x 251, as `powermanager_page` does. |
| `8ade123` | Go to Album's body | `coverflow_goto_album` made a 375x290 body; the M1's hold menu reaches it before `m1plus_goto`. Now `UI_W` x `BOTTOM`, the Q2's same numbers. |
| `4f9515c` | q2remote `state` on M1 | 1.4.5's `state` (and `wake`, `shot`'s warning) read V1.32's addresses; an M1 reads `M1_GLOBALS`, V2.1's. |
| `0f82765` | App Store on M1 | The merge's seam skipped only Rockbox: Rockbox Themes would show with a Q2 Rockbox on the card, and the check asked GitHub for both. |
| `ad18beb` | Q2 Pod page chevrons | Most Played, Long Songs and the media rows open pages, so `m1plus_nav_library.c` takes 1.4.5's `library_into`; `page_row_detail_into` keeps an empty detail's label, as the Q2's. |
| `1cf48f2` | 1.4.5's test cases | `suitemerge.py`: `playback` clean, 7 hunks of `build` and 33 of `patch` by hand. New `NOT PORTED`: Era, `TAG_TEXT`, `CUE_TEXT`, `SCAN_DIRS`, `quick_stuck`, Streaming's Baidu row and switches, Tidal's Clear All. The switch cases read V2.1's images by upstream's names. |
| `c4d2969` | `test/coverflow.py` | The fork's ranking case (`315e805`) reads the year orders through `ALBUM_YEAR`. |
| `547b08c` | Boot walk | Display's two new rows pushed Knob: Navigation below the screen; the walk scrolls to it. |
| `f823ca1` | Media walk | Coverflow's ring is the albums alone, so the media card's one album gave the swipe nothing to turn to: its two songs are an album each. |

Checked by hand:
- **`q2only.py 1.4.5`** lists 71 lines: `row_into` and `page_row_detail_into` (`023f6da`), Streaming's
  Baidu row and `svc_row` (V2.1 has no Streaming page; the switches are U4 with Configuration), and
  `offsets.inc`'s `IM_KEYBOARD`, `DARK_POLL_US`, `ALBUM_YEAR`, `ALBUM_GROUP` (`023f6da`) and
  `NP_ART_TOP` (iPod only).
- **`offsets.inc`, `build.py`, `peq.py`:** the new sites and `PAUSE_SLEEP` are U4 rows, as are
  `english_ui` and `system_prove`'s label, and `LOG_HOOK` (q2remote's `log`). `systembar_showface` is an
  iPod hook. `PAYLOAD_WINDOWS`' Era pages and the Era icon wait with Era.
- **V1.32 numbers in the tag's C:** `0x5bccac` (`toolsIconvConvert`) only in `ringnav_cue_text`, which
  nothing calls on M1; the play class 0xf001 and 0xff10, which the M1 already uses; the rest colours.
- **Names by string in shared C:** `switch_on`/`switch_off` (`317286b`), `list_into` (the M1's
  `row_into`), `select` (`ple_tick`'s `CHOICE_CHECK`); `s_label_white20l` and `scroll_view_streamsset`
  only in Streaming's code. A 375x290 body (`8ade123`).

Results:
- **`test/q2compare.py 1.4.5 --suites`:** Legacy `bd571bdb…` and iPod `ba5174d4…` are byte-identical to
  1.4.5's build, and all 22 suite runs pass (`patch` 1373 and 1805 scenarios). `coverflow`, `peq` and
  `remote` differ in text from 1.4.5's, by the fork's seams.
- **The M1** (`work/sync/1.4.5`, 1.4.5 dev 1, `V001s`, `update.bin` `8f42236d…`): these pass:
  - `build --build`;
  - `patch`: 1251 scenarios, no `KNOWN GAP`, 24 `NOT PORTED`;
  - `boot` and its two walks;
  - `playback`, `id3`, `m4b`, `headset_io`, `ldac` and `bluealsa`.

  The gates first ran on `1cf48f2`: the Q2's `coverflow` suite failed (`c4d2969`), then the boot
  and media walks (`547b08c`, `f823ca1`), all test-only, so the build stands.
- **`test/m1plus/ports.py`:** 578 rows.
- **`fndiff.py` from dev 10** (`work/u3/1.4.2-catchup3`), the build on the device: 201 changed, 47
  added, 1 removed, of 946. For the next device pass:
  - the settings switches: Playback's Mono, Swap L/R and MQA, Power's Charge Limit and Low Power,
    Bluetooth's Resume on Connect, the PEQ's Enabled and Band, Spotify's Shuffle (`list_toggle`,
    `pod_text`, `*_text`);
  - chevrons on the Q2 Pod page's rows, Playback's Crossfade and Resume Songs, the PEQ's rows
    (`library_open`, `list_row_into`, `row_into`, `row_dim`);
  - Display's Coverflow Sort and Refresh Coverflow, Coverflow's ring of albums alone, and Go to Album
    from a Coverflow song or with Artist Albums on Coverflow (`coverflow_sort_*`,
    `coverflow_refresh_art`, `coverflow_goto_album`);
  - the PEQ's Frequency, Q and Rename edits over the title with V2.1's keyboard, the first key
    replacing the value (`render`, `numbers`, `focused`, `edit_set_select`): the edit's place is the
    Q2's (page y 2-28), unchecked against V2.1's keyboard;
  - lyrics tags in LRC form (`ringnav_lyric`);
  - the App Store from `sources.list`, without Rockbox rows (`check`, `sh_rows`);
  - Spotify's Downloads hub and a quiet Add to Queue (`spotify.c`);
  - quiet favourite and queue actions in the hold menu (`qm_run`). `time_click` acts on the Q2's
    `manualtime_page` only; V2.1's is `datetime_page`.
- **Footprint over 1.4.5's files:** +1,494/−310 over 31. The new seams are `list_toggle`'s
  `#if !M1PLUS`, the App Store's Rockbox lines, q2remote's `M1_GLOBALS` and its rows in `remote.md`.

## 49. Merge step: sync to upstream 1.5.0 (Oct 27)

`drift.py` found 1.5.0 104 commits and 2,449 surface lines past 1.4.5, over the trigger, and planned one
step; 1.5.1, 11 hours old, wasn't settled. No structural change (`patch/link.ld`, `flake.nix`,
`flake.lock` as 1.4.5's), so the step isn't flashed. 1.5.0 has, through 1.4.6 to 1.4.9:
- Display in sub-pages (Appearance, Coverflow, Controls); About the last System row; Bluetooth's Control
  Device Volume, off by default; time zones relabelled, sorted and shown at their offset now;
- lyrics: LRCLIB alone, a `.lrc` read again as a tag (milliseconds, word stamps), Download Album Lyrics,
  Download Cover & Lyrics beside the song, iPod's large word-lit lyrics page;
- Library's Videos row opening Folder view, where a video plays; a reboot keeping the place; playlists by
  name, Move Up/Down without `HAVING`; SyncLink's keys past the Buttons lock;
- Tidal's lists past 50, its stream thread parked, downloads tagged; HTTPS past 2038 (`tls_untimed`);
- power: the kernel modules' idle clocks (AIC, rotator, PWM, MCU sleep), the FLAC fast paths, Key Tone on
  a worker; iPod Light Mode, Corners and four accents; Wheel QS.

| Commit | Change | Why |
|---|---|---|
| `b686bc6` | Merge upstream 1.5.0 | 19 hunks in 7 files. `navigation.c` (9): Wheel QS before the M1's knob rows in the enum, `pod_values`, `pod_keys` and the names; Control Device Volume with `VIEW_BLUETOOTH`, `widget_get_window` and `BT_ROW_H`; the lyric rows' iPod pass through `LYRIC_ROW_BUILDER`; `accent_row` gone with upstream's; Move Up/Down takes upstream's `CASE`, the M1's own `PLE_TEMP_ID_SQL`; the SyncLink posts after `m1plus_nav_touch.c`; Display's sub-pages under `#if !M1PLUS`, the M1's one list in `m1plus_nav_display.c`. `books.c`: the Books-only `books_open`, the 30 s pause quit beside `VIDEO_QUIT_MS`. `peq_ui.c`: `UI_W` with `stock_canvas_set_fill_color`. `radio.c`: the heart at `SPOT_HEART_X/Y`, `m1plus_q2.inc`'s iPod Y with `NP_ICON_PAD`. `build.py`: `VERSION` beside `Q2_TAR_SHA`; the hand-off before the new options. `building.md` and `internals.md` took upstream's text with the M1's lines. |
| `0bba2a0` | Compile and link | The time zones' three tables in the M1's header; peq.h's Light Mode ink wraps `canvas_stroke_rounded_rect`, so the M1's `_ex` stand-in moved to `m1plus_peq.h`; `lyrics.c` among the sources. `EVENT_TIME` 0x08 (V2.1's `event_init`, `0x6f4c40`), `REC_COVER` 0x28 (`get_id3info`, `0x4e0038`); the tunables copied; `LIST_INTO_WHITE` (iPod Light Mode) and `PLAYMORE_*` `M1_UNPORTED`. |
| `c44705f` | The new hooks and sites | `CALL_SITES['q2']` mirrors `LYRIC_OPEN`, `LYRIC_SAVE`, `TIDAL_PAGE_DONE`, `STREAM_POLL_CALLS` (was `STREAM_POLLS`) and `DARK_POLLS`' cover usleeps; they and the ten new hooks are `unported`. V2.1 has `device_reboot`, `get_tidal_trackurl`, the Tidal list threads and `main_loop_post_key_event` by name. `kugou_obtainlyric` takes no trampoline, as the Q2's. |
| `884c3fd` | Videos | 1.5.0's Videos row opens Folder view, whose video click (`folder_click`) is unported: the Q2 Pod page's row opens `videos_open`, 1.4.5's list. |
| `3f9d30b` | OpenSSL | `tls_untimed` writes `SSL_CTX` fields by offset in every fetch the M1 runs; V2.1's libssl is the same 1.1.1f, and the M1 build audits the two words as build.py does. |
| `7eb58f5` | Spotify's refused account | Its note said the Q2: `SPOT_REFUSED_SUB`, as `QR_NO_WIFI`. The text came from our own upstream PR: a model-neutral one there would drop the seam. |
| `89688bb` | 1.5.0's test cases | `suitemerge.py`: `playback` 1 hunk by hand, `build` 9, `patch` 20. The lyrics search seeds V2.1's `keyinfo` (`0xa0f6f4`). Seven new `NOT PORTED`. |
| `9986837`, `12d1179` | `q2compare.py` | 1.5.0's 17 new suites: those on stock files take V1.32's unpacked rootfs (`stock_fs`); a run-once suite failing here runs again in the base's tree and, failing there too, counts as the base's. 1.5.0's own `chapters` (`tls_untimed`'s unused parameters under host `-Werror`) and its `aic_build`, `pwm_build`, `rotator_build`, `flac_build` (release guards older than 69a9cbf's options on by default) do. `flac_frame` takes upstream's fixture corpus. |
| `91edbc1` | A missing input | `takes()` passes anything but a file on to build.py's checks, as upstream's `build()` reaches them. |

Checked by hand:
- **`q2only.py 1.5.0`** lists 197 lines: Display's sub-pages (`m1plus_nav_display.c`), Streaming's
  per-app icon (#88, U4), `offsets.inc`'s new names (`0bba2a0`), the wheel's Quick Settings swipe
  (Q2 only).
- **`offsets.inc`, `build.py`, `peq.py`:** the new options (aic, rotator, PWM, MCU, FLAC), the light
  splash (iPod) and `LYRIC_SAVE_CALL`'s pin are U4 or Q2 only; `LOGO_HOOK`'s light branch finds no
  light logo on the M1 and shows V2.1's.
- **V1.32 numbers in the tag's C:** none outside comments, `tls_untimed`'s offsets (checked above) and
  the wheel swipe's ioctl; the lyric builder at `LYRIC_ROW_BUILDER`.
- **Names and sizes in shared C:** Streaming's `addon_icon` (the M1 keeps `stream_app`), Light Mode's
  `list_into` (iPod), Display's names (Q2 only now); `lyrics.c`'s 375 under `#if IPOD`; Configuration's
  375 gap row, unreachable on M1.
- **Functions the M1 stands in for:** only `ringnav_stream`'s `addon_icon` changed.

Results:
- **`test/q2compare.py 1.5.0 --suites`:** Legacy `d9ece51c…` and iPod `5936f755…` are byte-identical to
  1.5.0's build, and all 36 suite runs pass (`patch` 1417 and 1933 scenarios), five of them failing on
  1.5.0's own tree too.
- **The M1** (`work/sync/1.5.0`, 1.5.0 dev 2, `V002s`, `update.bin` `e469c954…`): these pass:
  - `build --build`;
  - `patch`: 1266 scenarios, no `KNOWN GAP`, 31 `NOT PORTED`;
  - `boot` and its two walks;
  - `playback`, `id3`, `m4b`, `headset_io`, `ldac` and `bluealsa`.
- **`test/m1plus/ports.py`:** 614 rows.
- **`fndiff.py` from dev 10** (`work/u3/1.4.2-catchup3`), the build on the device: 236 changed, 82
  added, 3 removed, of 979; from 1.4.5's gated build, 115 changed, 36 added, 3 removed. For the next
  device pass, beside section 48's list:
  - Bluetooth's Control Device Volume, off by default: the headset's own volume is left alone and the
    M1's volume is its gain alone (`bt_audio_ready`, `pod_rows`); both switches at rows 4 and 5;
  - the Q2 Pod page's Videos row, a list that plays (`videos_open`, `video_play`), and a paused video
    quitting after 30 s;
  - lyrics from a track's LRC-form tag with milliseconds and word stamps (`ringnav_lyric`, `lrc_parse`),
    and the lyrics match from LRCLIB alone (`ringnav_lyric_search`, `lrclib_search`);
  - HTTPS fetches (`tls_untimed`): Internet Radio, scrobbles, the App Store, lyrics and covers;
  - the App Store's card apps: stop rows and Retry (`app_stop`, `stop_row`);
  - the PEQ's 3EQ and Advanced pages drawn through the ink wrappers (`e3_*`, `render`);
  - Spotify's pages and its refused-account note (`spot_paint`, `spot_poll`).
- **Footprint over 1.5.0's files:** +1,474/−295 over 31. The playlist editor's SQL seam and the Accent
  row's went; new are Display's `#if !M1PLUS`, the Bluetooth row's names and `SPOT_REFUSED_SUB`.

## 50. Five-feature batch on 1.5.0 (Oct 28)

Era browsing, hidden-folder exclusions and Western tag/CUE decoding, Streaming Configuration,
user-space battery changes and lyrics improvements are implemented on `staging`. The detailed
[validation record](m1plus-validation-1.5.0.md) tracks the build, automated gates and combined device
checklist from sections 48–49. No release is published by this batch.

The native trace changes one implementation choice: V2.1's `get_tidal_trackurl` creates its URL
worker per request, rather than setting a boot worker's start flag. The native on-demand worker
stays; the M1 does not add a semaphore to a thread that does not poll. Emulation executes the
launcher with mocked network/thread endpoints, checking offline refusal and cancel/join/create/
detach ordering across track changes. Live Tidal checks still need a signed-in account.

V2.1's complete `check_cpumem` thread (`0x50b810`, platform_init's detached memory worker) opens
`drop_caches`, writes `3` every five one-second sleeps and does nothing else. Its entry now returns
NULL, replacing the old write-only bypass. The inner playback/seek settling wait in
`mclSyncPlayerStatus` stays native; only its outer wait and the cover workers' idle waits stretch.
No runtime battery-life claim is made.

The tested 1.5.0 dev 13 image (`V01Vs`, `work/batch-five/dev13`) passes all automated gates:
1,351 MIPS scenarios, build/rootfs audit, all three boot walks, playback, M4B, ID3, headset I/O,
LDAC, Bluetooth and the 615-entry port report. Both Q2 images remain byte-identical to upstream
1.5.0; the 36 suite runs retain explicit reporting of five failures reproduced in upstream's tree.
Device checks on dev 11 found a missing-key Configuration buffer and an eighth native CUE
conversion call; both are fixed and regression-tested in dev 13. The verified candidate is on the
card as `update.bin` and was flashed through the menu updater. The installed demo matches.
The CUE and Configuration fixes, persistence, playback and screen off/wake passed; temporary
media/settings are restored, and the library is back to its original 419 paths. The user also
reports the Bluetooth checklist passed on dev 13. Remaining earlier checklist items and coverage
limits are recorded separately in the validation record.

## 51. Merge step: sync to upstream 1.5.5 (Oct 30)

`drift.py --fetch` found settled 1.5.8 96 commits and 3,026 conflict-surface lines beyond 1.5.0,
past the 2,000-line trigger and the 3,000-line step limit. Its initial plan was 1.5.0 → 1.5.5 →
1.5.8. This first step takes 47 commits and 1,278 surface lines. `patch/link.ld`, `flake.nix` and
`flake.lock` did not change, so this is not a structural step and has not been flashed.

| Commit | Work |
|---|---|
| `01d94a7` | Merge upstream 1.5.5. Eight conflicted files: README keeps the M1 front page; internals takes the 15-second Crossfade range and retains the M1 explanation; remote docs keep the M1 commands and add upstream's profiler; Coverflow keeps the M1 row height and `BOTTOM` while taking iPod's page-list sizing; navigation keeps touch holds and adds the video exclusion; the player keeps the M1 seek include beside the new gapless declaration; build.py keeps the input hash beside upstream's version; q2remote keeps knob, held taps and peek alongside prof. |
| `eaf2558` | M1 build integration: import `localtime_r` through V2.1's pinned libc/tzset delta, mirror Q2's replacement hold sites and new scheduling site, classify the two playlist hooks and scheduler as unported, keep their scheduler and MP3 seek notifications inert on M1, and move Folder video's return address into the model tables (`M1_UNPORTED` on M1). |
| `9d639db` | Register upstream's new MP3 host, MP3 player and command-wait suites in q2compare. |
| `aee95fb`, `7519f54`, `de01649` | Merge upstream's build, patch and playback cases into the M1 copies. Keep new playlist and scheduler cases behind their hooks/sites, and stock-specific video/CUE cases explicit. Correct M1-only App Store title and Crossfade range/clamp expectations after the execution suite found them. |

`a2cf5cd` centers the media walk's Library and first-row taps. Its first run missed the reader
trace; a capture run showed the reader and its text opening correctly. The old Library taps sat
only two pixels below each row's top. This test-only correction leaves the gated firmware intact.

**Runbook review.** `q2only.py 1.5.5 --base 1.5.0` reports eleven lines: the Streaming spacer is
already styled and explicitly black on M1; the other ten are iPod-only constants/comments. All five
new offsets are used only on Q2. The copied M1 page-row, Library and `qm_goto` replacements have
no upstream functional changes to mirror; shared `page_list` takes its update directly. New shared
image names and screen sizes are confined to iPod, Games (unplanned) and the already-handled spacer.
The new V1.32 player and hold addresses remain behind unported sites; MP3's source is not in the M1
player pipeline. Folder video's V1.32 return address is now a per-model constant, disabled on M1.
The Bluetooth silence patch applies to the identical SHA-pinned bluealsa binary on both models.
`build.py`'s new libc extraction is in the M1 pipeline; its shared boot-logo/bluealsa changes are
inherited. Playlist failure wording belongs to the still-unported playlist hooks/English rewrite.
`tools/peq.py`'s new MP3 sites and command waits are recorded as unported; its carried PEQ filter
memory and longer Crossfade buffer are shared player code and compile on M1.

**New unported rows.** Playlist ID allocation and transactional deletion; paced player scheduling
and command-driven idle/pause waits; MP3 encoder delay/padding trim. `HOLD_KEYS` replaces the
already-unported `PLAY_HOLD`. Folder video listing remains disabled until `folder_click` is ported.

**Verification.**

- Q2 Legacy `60dc0bc8ba85…` and iPod `e4e175644a87…` are byte-identical to 1.5.5's own images.
  All 41 q2compare suite runs are accounted for; `patch` passes 1,477 Legacy and 1,996 iPod
  scenarios. Four host build-negative tests fail on upstream's own tree too (`aic_build`,
  `flac_build`, `pwm_build`, `rotator_build`). The new MP3 host suite initially lacked development
  libraries on both trees; it passes separately with FFmpeg, libmad and LAME in a temporary Nix
  shell, including 16 real encoded files. The repository toolchain files are unchanged.
- M1 `work/sync/1.5.5`, `V003s` (`update.bin` `5fd6ce131e0b…`,
  payload 376,648 bytes): `build --build`, `patch` (1,368 scenarios, zero known
  gaps, 26 explicit not-ported checks), all three `boot` modes, `playback` (341 advanced checks,
  MP4 admission and checkpoint checks), `m4b`, `id3`, `headset_io`, `ldac`, `bluealsa` and `ports`
  pass. The build source hash is `7b97279fea8c70801fa778e8efa7a82ef01d6c942ae80a24ba10bc065b23bb2b`.
- Test-only fixes retained the image: the patch gate restarted after each expectation fix;
  after the media tap correction, the media gate and all gates after it passed. Q2 logs and
  the supplemental MP3 host result are in `work/sync/1.5.5-logs/` beside the M1 gate logs.


**Device checklist.** Compare with the recorded dev 13 device build (`work/batch-five/dev13`,
`V01Vs`): `work/sync/1.5.5-fndiff.txt` keeps the full function list. Cover the queue and missing/oversize
MP4 refusal, chapters, Era shuffle, Crossfade (through 15 seconds) and PEQ track transitions,
Bluetooth skips/pause, Coverflow/knob/hold navigation, Streaming and Apps, Spotify search teardown,
Books, boot logo, and ordinary playback/resume. The diff also lists retained unhooked Q2 functions;
those are not new M1 entry points. No device pass was performed by this merge step.

<details>
<summary>Function diff against the dev 13 device build</summary>

```text
~ books.c.o: book_kind
+ books.c.o: ext_kind
~ books.c.o: measure
+ books.c.o: video_ext
+ chapters.c.o: be
+ chapters.c.o: mp4_fits
+ chapters.c.o: mp4_index_bytes
+ chapters.c.o: mp4_samples
~ coverflow.c.o: fx_close
~ crossfade.c.o: set_value
~ crossfade.c.o: settings
~ navigation.o: album_plays
~ navigation.o: artist_cf_gone
~ navigation.o: artist_cf_open
~ navigation.o: artist_key
~ navigation.o: artist_keys_free
~ navigation.o: artist_tab
~ navigation.o: audioset_rows
~ navigation.o: bounds
~ navigation.o: chapter_pick
~ navigation.o: chapter_poll
~ navigation.o: compact_now_playing
~ navigation.o: empty_toast
+ navigation.o: era_key_cmp
+ navigation.o: era_key_row
~ navigation.o: era_pick
~ navigation.o: folder_tracks
+ navigation.o: folder_videos
~ navigation.o: fx_cancel
~ navigation.o: fx_expire
~ navigation.o: fx_live
~ navigation.o: hold_wheel
~ navigation.o: knob_nav_active
~ navigation.o: library_open
~ navigation.o: load
~ navigation.o: logo_sync
~ navigation.o: long_songs
~ navigation.o: lp_entry
~ navigation.o: lp_fire
~ navigation.o: ls_poll
~ navigation.o: ls_show
~ navigation.o: media_click
~ navigation.o: most_played
~ navigation.o: mp_find
~ navigation.o: mp_play
~ navigation.o: page_closed
~ navigation.o: page_tracks
+ navigation.o: playlist_used
~ navigation.o: plays_load
~ navigation.o: pod_click
~ navigation.o: pod_rows
~ navigation.o: pod_settings
~ navigation.o: pod_text
~ navigation.o: position
~ navigation.o: previous_back
~ navigation.o: pull_cancel
~ navigation.o: pull_event
~ navigation.o: pull_live
~ navigation.o: qm_album_id
~ navigation.o: qm_back
~ navigation.o: qm_gone
~ navigation.o: qm_hold
~ navigation.o: qm_list
~ navigation.o: qm_open
~ navigation.o: qm_pick
~ navigation.o: qm_playlist_gone
~ navigation.o: qm_playlist_pick
~ navigation.o: qm_query
~ navigation.o: qm_record
~ navigation.o: qm_restore
~ navigation.o: qm_run
~ navigation.o: qm_sortselect_init
~ navigation.o: quick_volume
~ navigation.o: rate_badge
~ navigation.o: rate_close
~ navigation.o: rate_down
~ navigation.o: rate_fav_click
~ navigation.o: rate_gone
~ navigation.o: rate_io
~ navigation.o: rate_long
~ navigation.o: rate_open
~ navigation.o: rate_paint
~ navigation.o: rate_panel_gone
~ navigation.o: rate_show
~ navigation.o: rate_tap
~ navigation.o: rated_open
~ navigation.o: rates
~ navigation.o: ratings_menu
~ navigation.o: reconcile
~ navigation.o: replay_wheel
~ navigation.o: ringnav
~ navigation.o: ringnav_about
~ navigation.o: ringnav_album_detail
~ navigation.o: ringnav_artist_az
~ navigation.o: ringnav_artist_covers
~ navigation.o: ringnav_artist_view
~ navigation.o: ringnav_bt_resume
~ navigation.o: ringnav_dispatch
~ navigation.o: ringnav_folder
~ navigation.o: ringnav_folder_back
+ navigation.o: ringnav_hold_info
+ navigation.o: ringnav_hold_timer
~ navigation.o: ringnav_input
~ navigation.o: ringnav_keylong
~ navigation.o: ringnav_localclass
~ navigation.o: ringnav_lock_clock
+ navigation.o: ringnav_mainscheduling
~ navigation.o: ringnav_paint
~ navigation.o: ringnav_playing
~ navigation.o: ringnav_playlist
+ navigation.o: ringnav_playlist_create
+ navigation.o: ringnav_playlist_delete
~ navigation.o: ringnav_playlistsmore
~ navigation.o: ringnav_shuffle
~ navigation.o: ringnav_sleep
~ navigation.o: ringnav_standby
~ navigation.o: ringnav_start_player
~ navigation.o: ringnav_timezone
~ navigation.o: ringnav_timezone_row
~ navigation.o: ringnav_touch
~ navigation.o: ringnav_wheel_qs
~ navigation.o: ringnav_year_old
~ navigation.o: root_text
~ navigation.o: rt_play
~ navigation.o: sc_click
~ navigation.o: sc_text
~ navigation.o: select
~ navigation.o: shuffle_menu
~ navigation.o: slide_swipe
~ navigation.o: song_folder
~ navigation.o: songs_open
~ navigation.o: songs_rows
~ navigation.o: spot_at
~ navigation.o: spot_save
~ navigation.o: stream_config
~ navigation.o: svc
~ navigation.o: td_clear
~ navigation.o: td_play
~ navigation.o: td_show
~ netupdate.c.o: sh_rows
~ onlinematch.c.o: easy
~ playback.c.o: playback_poll
+ playback.c.o: playback_start_fits
+ playback.c.o: playback_video
~ playback.c.o: ringnav_audio_extension
~ playback.c.o: ringnav_load
~ playback.c.o: ringnav_open_preload
+ playback.c.o: track_fits
~ spotify.c.o: go
~ spotify.c.o: search_left
~ spotify.c.o: searched
133 changed, 18 added, 0 removed, of 1024 functions
```

</details>

**Footprint over 1.5.5's files:** +1,533/−314 over 32 files.

**Resume checkpoint.** The requested target remains 1.5.8 even though its remaining drift is below
cadence (49 commits, 1,770 surface lines). Work is paused after the 1.5.5 landing, before creating
`sync/1.5.8`. Preliminary review found V2.1's animator easing callback at `0x44`:
`widget_animator_init` (`0x6734b0`) stores it at `0x673548` (`0xae120044`) after calling `easing_get`
through GOT `0xa0109c` (native entry `0x6f4108`). Q2's new `ANIM_EASING = 0x38` must not be copied.
Retain M1's existing Coverflow touch implementation; the new player resampler slot needs an
unported row. Other 1.5.8 integration work and every 1.5.8 gate remain to be done.


## 52. Merge step: sync to upstream 1.5.8 (Oct 30)

The user explicitly requested 1.5.8, including after 1.5.5 put the remaining drift below the cadence
trigger (49 commits, 1,770 conflict-surface lines). Resumed from the clean 1.5.5 checkpoint on
`staging` (`7410215`), backed it up at `refs/backup/pre-sync-1.5.8`, and merged on `sync/1.5.8`.
Upstream 1.5.8 is `d7c8594` (full commit recorded in `UPSTREAM_BASE`). No `link.ld` or toolchain
change: this is not a structural step. No device flash or release is part of this merge.

**Conflict-only merge:** `b37b3d2`. Nine files:

- `README.md`: retained the M1 front page; upstream's new link is to the directory-marker feature,
  which remains unported on M1.
- `docs/internals.md`: upstream Crossfade drag/save description plus the existing V2.1 paragraph.
- `patch/coverflow.c`: upstream retitle, hidden-view sensitivity and iPod art changes, retaining
  the M1 touch include and native binding seam. The iPod-only Home implementation follows upstream.
- `patch/crossfade.c`: upstream live drag/deferred-save logic, retaining V2.1's switch row, title,
  widget names and event unbinding seams; enabling the view is now shared.
- `patch/navigation.c`: retained M1 touch include alongside the upstream chord filter.
- `patch/peq_ui.c`: upstream EQ state behavior with the existing model-width column/tab seams.
- `patch/visualizer.c`: upstream page-width behavior with model width/style and height seams.
- `test/coverflow.py`: union of upstream's new stubs/cases and the existing M1 host seams and SQL
  ranking cases. A follow-up (`f9879af`) corrected fixture boundaries: the new Discovery cases
  belong to the preceding in-memory database, before the ranking fixture starts.
- `tools/build.py`: upstream version 1.5.8 plus the Q2 input-tar pin.

**Compatibility follow-up:** `3ba13dc`.

- `carousel_glide` keeps `slide_stride(w)`: V2.1 steps its slide-menu height. Its animator's easing
  callback is `ANIM_EASING=0x44`, rather than V1.32's `0x38`. Native `widget_animator_init`
  (`0x6734b0`) calls `easing_get` (`0x6f4108`) through GOT `0xa0109c`, then stores the callback at
  `0x673548` (`0xae120044`); the build audit pins that word.
- M1 retains its existing `m1plus_coverflow_touch.c`; the new continuous drag/flick handler, resets
  and page events are Q2-only. Caption updates and the insensitive hidden-cover fix are shared.
- M1 keeps its Simple EQ Enabled/Reset buttons and wheel order in `m1plus_peq_simple.inc`, with
  portrait-width columns/tabs. The new Presets shortcut is deferred; Advanced still offers presets.
- New library-scope calls link through `m1plus_library_scope.c`: SQL is unchanged and marker hiding
  is inert. Existing `MUSIC_WHERE` spoken-word exclusions stay as they were. Automatic scrobble
  uploads are disabled on M1; manual uploads retain upstream's generalized `scrobble_flag` API.
- The new wheel Quick Settings release state is guarded with its Q2-only producer. V2.1's native
  quick settings and existing brightness work are unaffected.

**Audit beyond conflicts.** Reviewed `tools/build.py`, `tools/peq.py`, `offsets.inc`, all added shared
C lines naming images/sizes or hex literals, and upstream's changes to M1 stand-in functions.

- `easing_get` exists by name in V2.1. The new `g_slide_direction` context-data name is only used by
  Q2 wheel Quick Settings on M1 and needs no native alias. `ui_loader_load_widget_with_parent` is
  an iPod-only hook, automatically classified by the port report.
- `RS_OPEN_SLOT=0x8a4554`, `RS_OPEN=0x4ac2c0`, and the direct `0x41e2d0`, `0x4ac35c`, `0x4ac534`
  resampler callees are V1.32-only. No M1 player slot is patched and `rs_open` is discarded by the
  linker. The feature has a new U4 row. No Q2 player address is installed into V2.1.
- Bold font generation, `BOLD_RANGES`, Centred Now Playing's extra asset, Smart Awake, Home art
  drift, marquee/lyric-push tunables and visualizer page widths are iPod-only. They do not need M1
  assets or tunables. `DEFAULT_CONFIG`/`COVERMODE`'s new Q2 reset default is deferred with a U4 row.
- `library_scope.c` is the new non-player source in `peq.compile_common`; the M1 uses its inert
  stand-in for this merge. M1's `MUSIC_WHERE` deliberately lacks `LIBRARY_SCOPE_TOKEN` until ported.
- `q2only.py 1.5.8 --base 1.5.5` lists the new guarded touch, EQ shortcut and wheel QS code plus the
  iPod-only Display/tunables: each retained, deferred or ruled out above. No change to the Q2 Pod
  page/Streaming rows, `list_row_core`, page-row stand-ins or `qm_goto` needs a separate M1 mirror.
- New UI strings/sizes: Simple EQ remains model-width with two buttons; visualizer/Home/lyrics
  literals are in iPod code. `np_more` returns null off iPod, so no M1 widget lookup is added. No
  new Q2 image or style string reaches M1 without its existing model name.
- New U4 rows: Bluetooth resampler continuity, Coverflow flick gestures, directory markers,
  automatic scrobble uploads, Simple EQ Presets shortcut, enlarged-art reset default. Existing iPod
  and Quick Settings rows cover the other additions. No new feature port was undertaken.

**Suites.** `suitemerge.py 1.5.5 1.5.8` merged build (0 manual hunks), patch (2) and playback (1).
The marker-walker hunk is retained behind an M1 guard with a `NOT PORTED` line; the other patch
hunk updates the iPod-only Display expectation. Playback's View Queue ordering cases were brought
in by hand (`1eb10a9`, completed before the playback gate). New marker tests for stored lists/SQL/Era, and deferred features, have named skips.
`3f364f1` registers upstream's `library_scope` host suite and `bt_resample` per-build suite in
`q2compare.py`. M1 test changes are `b97d42e` and `2bb43f9`.
The first M1 gate run stopped at the old V2.1-specific Crossfade expectation of a config write
on value-changing. `e376d38` updates Crossfade and Resume Songs to require no writes during a drag,
one on release, and a save on close or a later unchanged step. It also checks the native page's
close-mid-drag path. This was a test-only fix: the image was retained and the patch gate and all
following gates resumed.

**Q2 gates:** both `update.tar` files byte-identical to upstream 1.5.8:
Legacy `09ef2412f036a3bf82924539c06cfdef3a451bc3ada94f6ced9cd30d791a73ce`,
iPod `08e7cd2d928bc6490c396c30f029b4b668e897fcabd0fe71e3836192be1cc1c2`.
All 44 registered suite runs accounted for: 39 passed in the comparison, Coverflow passed on rerun
with the fixture fix, and four (`aic_build`, `flac_build`, `pwm_build`, `rotator_build`) reproduce
upstream's missing-ZIP negative-test failures in its own tree. Q2 patch counts: 1,492 Legacy and
2,024 iPod. `test/patch.py` is upstream's unchanged text; no Q2 scenarios were dropped. The only
suite text differences remain `coverflow`, `peq`, `remote`. The host shell supplied FFmpeg,
libmad and LAME (no repository toolchain change); the 16 real MP3 fixtures and both new
library-scope/resampler suites passed. Logs: `work/sync/1.5.8-logs/q2.log`,
`q2-suites/` (snapshots during the run), `coverflow-rerun.log` (the latter records the corrected host run).

**Retained M1 candidate:** `work/sync/1.5.8`, `V004s`, dev 4, patch 380,248 bytes.
Source SHA-256 `4be8c0964c0f5f61bae8e30e849909fade53d6dc71f45eec0ef423c27092dbe1`;
update SHA-256 `d754bfd5f1a8d68b734ca8bc3781c8bc2c7cdcb7741c010d6cc932b2c457b9b7`.

**M1 gates:** all passed from the gate worktree, with the retained image unchanged:

- Build audit: hook jumps, demo/rootfs parity, boot scripts and V2.1 animator word pin passed.
- Patch: 1,373 MIPS scenarios, zero known gaps, 35 named not-ported checks.
- Boot default: stock/patched Home and the full settings/Knob/EQ/Crossfade/lock-screen walk passed;
  17 hooks and 263 payload functions reached. Six-card Home passed (9 hooks, 128 functions).
  Media passed through Era, Books, Photos, Coverflow touch/track list, Streaming and shuffle
  (14 hooks, 374 functions). The three independent boot runs were grouped with first-failure
  cancellation, each in its own QEMU root.
- Playback: 345 advanced checks plus queue checkpoints/polling, MP4 admission and Folder speed.
- `m4b`, `id3`, `headset_io`, `ldac`, `bluealsa`: passed.
- Port report: 645 classified entries; 88 hooks (56 ported, 8 native, 10 Q2-only, 14 unported),
  39 sites (28/5/3/3), 518 names (473 ported, 42 Q2-only, 3 unported).

Logs: `work/sync/1.5.8-logs/`; orchestrator logs `m1-first.log` and `m1-resume1.log`.
No firmware-source fixes were needed after the retained build. The test-only slider fix resumed
at patch; the completed View Queue cases were checked out before the playback gate started.

**Next device checklist:** the last device-tested build remains `work/batch-five/dev13` (V01Vs).
No device pass was done for either merge step. Against that build, the retained candidate has
194 changed, 34 added, 1 removed functions of 1,039. This includes retained unhooked Q2 code,
so an added function does not imply a newly enabled native hook. `scrobble_album_artist` is replaced
by `scrobble_flag`.

On the next authorized device pass, check the combined 1.5.5/1.5.8 surface: Home/Knob navigation
and animator completion/fallback; Coverflow touch, side/centre taps, captions and track-list swipes;
Crossfade through 15 seconds with drag/release, +/- and close-mid-drag persistence; Simple EQ's
Enabled/Reset and Advanced presets, switching modes and slider takeover; shuffle View Queue and
Play Next; Era and existing spoken/hidden-folder exclusions; manual scrobbling; MP4/chapter
admission; PEQ track transitions; Bluetooth skips, pause/resume and continuous playback; Streaming
and Spotify search teardown; Books, boot-logo selection, playback and resume. Deferred U4 features
are not expected to become active in this build.

<details>
<summary>Full payload function diff from the last device-tested build</summary>

```text
~ books.c.o: book_kind
+ books.c.o: ext_kind
~ books.c.o: measure
+ books.c.o: video_ext
+ chapters.c.o: be
+ chapters.c.o: mp4_fits
+ chapters.c.o: mp4_index_bytes
+ chapters.c.o: mp4_samples
~ coverflow.c.o: artist_under
~ coverflow.c.o: changed
~ coverflow.c.o: closed
~ coverflow.c.o: coverflow_album
~ coverflow.c.o: coverflow_artist
~ coverflow.c.o: coverflow_bounded
~ coverflow.c.o: coverflow_centre
~ coverflow.c.o: coverflow_goto_album
~ coverflow.c.o: coverflow_jump
+ coverflow.c.o: coverflow_lost_touch
~ coverflow.c.o: coverflow_paint
~ coverflow.c.o: coverflow_rated
~ coverflow.c.o: coverflow_render
~ coverflow.c.o: coverflow_row
~ coverflow.c.o: coverflow_scope
~ coverflow.c.o: coverflow_shows_album
~ coverflow.c.o: coverflow_tracks
~ coverflow.c.o: covers
~ coverflow.c.o: fx_close
~ coverflow.c.o: keyup
~ coverflow.c.o: load
+ coverflow.c.o: open_page
~ coverflow.c.o: pick
~ coverflow.c.o: poll
+ coverflow.c.o: pose
~ coverflow.c.o: resort
+ coverflow.c.o: retitle
~ coverflow.c.o: scoped_open
~ coverflow.c.o: sort_next
~ coverflow.c.o: stop
+ coverflow.c.o: titles
~ coverflow.c.o: to_tracks
~ coverflow.c.o: touched
+ coverflow.c.o: unproject
~ coverflow.c.o: worker
~ crossfade.c.o: gone
~ crossfade.c.o: mono_click
~ crossfade.c.o: mono_on
~ crossfade.c.o: mono_row
~ crossfade.c.o: mono_sync
~ crossfade.c.o: mqa_click
~ crossfade.c.o: mqa_on
~ crossfade.c.o: mqa_row
~ crossfade.c.o: mqa_text
~ crossfade.c.o: refresh
~ crossfade.c.o: resume_min
~ crossfade.c.o: set_value
~ crossfade.c.o: settings
~ crossfade.c.o: single
~ crossfade.c.o: slid
~ crossfade.c.o: step
~ crossfade.c.o: swap_click
~ crossfade.c.o: swap_on
~ crossfade.c.o: swap_row
~ crossfade.c.o: swap_text
~ crossfade.c.o: toggle
~ crossfade.c.o: xfade_key
~ crossfade.c.o: xfade_open
~ crossfade.c.o: xfade_poll
+ m1plus_library_scope.c.o: library_scope_hidden
+ m1plus_library_scope.c.o: library_scope_query
~ navigation.o: album_plays
~ navigation.o: artist_cf_gone
~ navigation.o: artist_cf_open
~ navigation.o: artist_key
~ navigation.o: artist_keys_free
~ navigation.o: artist_tab
~ navigation.o: audioset_rows
~ navigation.o: bounds
+ navigation.o: carousel_glide
~ navigation.o: chapter_pick
~ navigation.o: chapter_poll
~ navigation.o: compact_now_playing
~ navigation.o: empty_toast
+ navigation.o: era_key_cmp
+ navigation.o: era_key_row
~ navigation.o: era_pick
~ navigation.o: era_sql
~ navigation.o: folder_tracks
+ navigation.o: folder_videos
~ navigation.o: fx_cancel
~ navigation.o: fx_expire
~ navigation.o: fx_live
~ navigation.o: hold_wheel
~ navigation.o: knob_nav_active
~ navigation.o: library_open
~ navigation.o: library_query
~ navigation.o: load
~ navigation.o: logo_sync
~ navigation.o: long_songs
~ navigation.o: lp_entry
~ navigation.o: lp_fire
~ navigation.o: ls_poll
~ navigation.o: ls_show
~ navigation.o: media_click
~ navigation.o: most_played
~ navigation.o: mp_find
~ navigation.o: mp_play
+ navigation.o: music_records
~ navigation.o: page_closed
~ navigation.o: page_tracks
+ navigation.o: playlist_used
~ navigation.o: plays_load
~ navigation.o: pod_click
~ navigation.o: pod_rows
~ navigation.o: pod_settings
~ navigation.o: pod_text
~ navigation.o: position
~ navigation.o: previous_back
~ navigation.o: pull_cancel
~ navigation.o: pull_event
~ navigation.o: pull_live
~ navigation.o: qm_album_id
~ navigation.o: qm_back
~ navigation.o: qm_gone
~ navigation.o: qm_hold
~ navigation.o: qm_list
~ navigation.o: qm_open
~ navigation.o: qm_pick
~ navigation.o: qm_playlist_gone
~ navigation.o: qm_playlist_pick
~ navigation.o: qm_query
~ navigation.o: qm_record
~ navigation.o: qm_restore
~ navigation.o: qm_run
~ navigation.o: qm_sortselect_init
~ navigation.o: quick_volume
~ navigation.o: rate_badge
~ navigation.o: rate_close
~ navigation.o: rate_down
~ navigation.o: rate_fav_click
~ navigation.o: rate_gone
~ navigation.o: rate_io
~ navigation.o: rate_long
~ navigation.o: rate_open
~ navigation.o: rate_paint
~ navigation.o: rate_panel_gone
~ navigation.o: rate_show
~ navigation.o: rate_tap
~ navigation.o: rated_open
~ navigation.o: rates
~ navigation.o: ratings_menu
~ navigation.o: reconcile
~ navigation.o: replay_wheel
~ navigation.o: ringnav
~ navigation.o: ringnav_about
~ navigation.o: ringnav_album_detail
~ navigation.o: ringnav_artist_az
~ navigation.o: ringnav_artist_covers
~ navigation.o: ringnav_artist_view
~ navigation.o: ringnav_bt_resume
~ navigation.o: ringnav_dispatch
~ navigation.o: ringnav_folder
~ navigation.o: ringnav_folder_back
+ navigation.o: ringnav_hold_info
+ navigation.o: ringnav_hold_timer
~ navigation.o: ringnav_input
~ navigation.o: ringnav_keylong
~ navigation.o: ringnav_localclass
~ navigation.o: ringnav_lock_clock
+ navigation.o: ringnav_mainscheduling
~ navigation.o: ringnav_paint
~ navigation.o: ringnav_playing
~ navigation.o: ringnav_playlist
+ navigation.o: ringnav_playlist_create
+ navigation.o: ringnav_playlist_delete
~ navigation.o: ringnav_playlistsmore
~ navigation.o: ringnav_shuffle
~ navigation.o: ringnav_sleep
~ navigation.o: ringnav_standby
~ navigation.o: ringnav_start_player
~ navigation.o: ringnav_timezone
~ navigation.o: ringnav_timezone_row
~ navigation.o: ringnav_touch
~ navigation.o: ringnav_wheel_qs
~ navigation.o: ringnav_year_old
~ navigation.o: root_text
~ navigation.o: rt_play
~ navigation.o: sc_click
~ navigation.o: sc_text
+ navigation.o: scrobble_auto_ms
~ navigation.o: select
~ navigation.o: shuffle_menu
~ navigation.o: slide_swipe
~ navigation.o: song_folder
~ navigation.o: songs_open
~ navigation.o: songs_rows
~ navigation.o: spot_at
~ navigation.o: spot_save
~ navigation.o: stream_config
~ navigation.o: svc
~ navigation.o: td_clear
~ navigation.o: td_play
~ navigation.o: td_show
~ navigation.o: upload_wait
~ netupdate.c.o: sh_rows
~ onlinematch.c.o: easy
~ peq_ui.c.o: action
+ peq_ui.c.o: apply
~ peq_ui.c.o: caption
~ peq_ui.c.o: closed
~ peq_ui.c.o: e3_activate
+ peq_ui.c.o: e3_switch
+ peq_ui.c.o: e3_take
~ peq_ui.c.o: e3_touch
~ peq_ui.c.o: e3_y
~ peq_ui.c.o: peq_paint
+ playback.c.o: playback_listable
~ playback.c.o: playback_poll
+ playback.c.o: playback_start_fits
+ playback.c.o: playback_video
~ playback.c.o: ringnav_audio_extension
~ playback.c.o: ringnav_load
~ playback.c.o: ringnav_open_preload
+ playback.c.o: track_fits
~ playback.c.o: wheel_set_pct
- scrobble.c.o: scrobble_album_artist
+ scrobble.c.o: scrobble_flag
~ spotify.c.o: go
~ spotify.c.o: search_left
~ spotify.c.o: searched
194 changed, 34 added, 1 removed, of 1039 functions
```

</details>

**Footprint over 1.5.8's files:** +1,554/−310 over 32 files.

Recorded `UPSTREAM_BASE=1.5.8 d7c8594c388948b2747a813d6ae6230ad4ff841b` and the U4/footprint
rows, then landed `sync/1.5.8` on `staging` with `--no-ff`. The requested 1.5.8 target is complete;
the retained `--dev` candidate awaits its next authorized device pass. The last release remains
`1.4.2-m1.1` (Oct 25), five days ago: the weekly release is not due yet.
The post-sync drift check leaves 1.5.9 at 83 commits and 1,770 conflict-surface lines, still new;
verdict: **Not due**. The knowledge graph is refreshed with `graphify update .` after landing.

## 53. Device pass: 1.5.8 on the M1 (Nov 1)

The retained 1.5.8 candidate (`work/sync/1.5.8`, `V004s`) is the first build since dev 13 on the
device. It covers both the 1.5.5 and 1.5.8 merge steps. Its manifest says `dev: 4` (the global
development tag) and `dev_count: 1`, so About reads "CFW. Version:1.5.8 dev 1". Section 52's
"dev 4" means the tag. The pass found five issues, one of them serious (F4). No fixes were made
during the pass, and the device stays on this build.

**Flash.** The rebuilt `update.bin` matched its recorded SHA-256 (`d754bfd5…b9b7`). It went to the
card over q2remote with a hash check. The dev 13 image stays on the card as
`/mnt/mmc/.q2/update-dev13.bin` (MD5 `4065000f…`, unchanged). The user flashed through the menu
updater. The running `/release/bin/demo` MD5 `2a8c250c28deb3f3721152e050bac32f` matches the build's
`demo`. Before the pass, `config.ini` and the 419-song database were backed up, with Screen Off at 5 min
(`LIGHTTIME=4`). The kernel logs had no fault for the whole session, and `demo` never restarted.
Screenshots, logs and backups are in `work/sync/1.5.8-device/`.

**Passed:**

- Home/Knob: knob focus on Q2 Pod's list clamps at the top, moves row by row and scrolls past the
  visible rows. Each glide landed on the expected row with no half-drawn frame. Era opened from the knob's centre key.
- Era and View Queue: 2010s Shuffle played only that decade (124 songs). View Queue (the hold
  menu's Up Next) listed the shuffle's order, and Next played its first row. V2.1's own queue
  panel (the player's list button) lists queue order, as stock does.
- Coverflow: drag, side tap, centre tap to the track list, list scroll and Back. The caption
  followed each move. The sort stayed Artist.
- Crossfade: + saved 1 s at once. During a drag to 15 s the config kept the old value, and the
  release saved 15. − saved 14, and dragging to the left end restored Off/1 s. Resume Songs behaved
  the same: a mid-drag read showed 40 min on screen and the old 90 in the file, and the release saved.
  q2remote cannot close a page while a finger is down, so close-mid-drag stays with
  `e376d38`'s gate.
- EQ: Simple's Enabled/Reset, a Low drag (+3.5 dB), Advanced on, and Simple's slider taking
  over from Advanced. `peq-active`'s `hold` stays 1 while the page is open and clears when it closes.
  `peq-active`, `userequalizer` and `EQFLAG`/`EQMODE` then matched the backup. No preset files
  are on the card ("Nothing to apply").
- Library: a rescan with two temporary M4A files gave exactly 419 + 2, with nothing dropped, so the
  spoken-word and hidden-folder exclusions hold. Long Songs (no audiobook) and Most Played open.
- Scrobble (local only): fully played tracks were logged as `L` with this build's timestamps,
  and quickly skipped ones were not. Without `.scrobble.ini`, there is no Upload Scrobbles row.
- MP4 admission: a copy of *Window* with its `stsz` count set to 2³¹−1 was refused with the
  too-long toast and did not start. A scanned copy deleted afterwards was a silent no-op.
  The kernel is 5.10 and reports `MemAvailable` (84 MB).
- Chapters and Books: the M4B lists its chapters, and a pick seeks to the chapter (50:37). After a
  shell reboot, the M4B resumed at its saved point. The EPUB opened at its saved page.
- Streaming and Apps: Configuration opened. Spotify Search → Tracks → Back twice while loading
  returned safely. Liked Songs loaded, and a track showed the known refused-account note.
  Soloist playback is not in this build. The App Store catalog loaded; nothing was installed.
- Screen off/wake: with music playing and Screen Off at 15 s, the panel went dark. Centre woke it
  to the lock screen with playback continuing, and a swipe unlocked it.
- Bluetooth (user, by hand): skips, pause/resume, continuous playback, volume, screen off/wake
  and reconnect had no issues. After a power cycle the boot logo was correct and the
  song came back.

**Findings:**

| # | Finding | Evidence |
|---|---|---|
| F1 | A Play/Pause hold on a knob-focused View Queue (Up Next) row paused playback; the row did not move to next (`un_hold`). A touch long-press on a row plays it instead, like the known album-list gap. | `31-playnext.png`, `32.png`, `36.png` |
| F2 | After playing a View Queue row, Now Playing showed the new cover and length but kept the previous title, artist and position (66/124) for 15 s or more. The Home bar was right. | `37.png`, `38-stale-title.png` |
| F3 | On the M1, the MP4 refusal and chapter toasts say "on the Q2". | `83-w2b.png`, `navigation.c` `chapters_open` |
| F4 | **With Simple EQ on, even flat, FLAC does not play.** The track stays at 00:00/00:00, and the DAC is reopened about every 0.7 s (`es9069q_hw_params`) until paused. Turning the EQ on stops a FLAC that was playing. With the EQ off, the same track plays. Not compared with dev 13; M4A/MP3 with the EQ on were not checked. | `129-peq-*.png`, `138-flat-b.png`, `kmsg-part2.log` |
| F5 | After a power cycle, the 2010s Play All queue (6/124) came back as the whole library (274/419), on the same song. Not compared with dev 13. | `160-after-poweroff.png`, user report |

The q2remote client also failed during the pass. Goodix-CTP's `P: Phys=` line in
`/proc/bus/input/devices` sometimes holds garbage with blank lines. `parse_devices` then split its
block and dropped the touch device ("no Goodix-CTP input device"). The pass used a scratchpad wrapper
that strips `P:` lines first.

**Not covered:** playlist Move Up/Down, app retry/stop and album sorting are still pending from
1.5.0. A Play/Pause hold on Album with no highlight opened the first album's hold menu, not a
sort dialog. Also not covered: closing a slider page mid-drag, Spotify audio, and a live Advanced
preset.

**Restored:** `config.ini` is byte-identical to the backup, with Screen Off back to 5 min through
the UI. The database is back to 419 songs with the original path set, and the EQ files match.
The temporary folder `MusicLibrary/M158Validation` and the card's kmsg logs are removed.
The play queue is now the library, as F5 describes.

**Next:** F4 blocks 1.5.8-m1.1. F1–F5 and the client parse go to a fix plan.

## 54. Fixes for the 1.5.8 device pass (Nov 1)

Branch `fix/1.5.8-pass` off `staging` (`fda5d83`), one item per commit, test first.

| Finding | Cause | Fix | Commit |
|---|---|---|---|
| F4: FLAC with the EQ on never starts | Upstream 1.5.x's filter `play()` calls `decoded()` on every block. The M1 profile gave `written_audio_pts` as `0x4300f4`, which is `playing_audio_pts(sh, ds, ao)`: it calls `ao->get_delay` through a third argument the filter never passes. hciplayer crashed (SIGSEGV, seen on the device through a logging wrapper bound over `/usr/bin/hciplayer`), and demo restarted it every ~0.7 s. | `0x44600c`, the leaf `0x4300f4` calls. The build audit checks it is a leaf. Before flashing, the fixed hciplayer, bind-mounted on V004s, played the FLAC with Simple EQ on. | `1ec2890` |
| EQ rate gate (found in the F4 search) | The second "hi-res gate" patched `0x42e6fc`, scaletempo's (speed modes, "only files below 48khz"), not the EQ's | The `bnez` at `0x42fa78` to the insert at `0x42fbc4` becomes a `b`. Scaletempo's gate stays stock. The audit checks the gate branches to a `jal`. | `d343e26` |
| F2: Now Playing stale after a View Queue tap | Stock's queue row click sets `force_refreshflag` (`0xa05a63`) after `start_playqueue`; the hook's start did not | `ringnav_start_queue` sets `FORCE_REFRESH` (0 on the Q2) | `01c2688` |
| F5: Era Play All back as the whole library after a power-off | Subsets load class `0xf001`; without advanced play nothing is kept, and V2.1's resume rebuilds the class as the library | Power-off keeps such a queue's tracks (`ringnav-subset`), and the restore narrows stock's rebuild to them (`patch/m1plus_playback_subset.inc`, M1 only) | `9d121d7`, `56fb464` |
| F1: Play/Pause hold on a knob-focused View Queue row paused | Not reproduced on V004s with the pass's steps: paused, playing, and scrolled to row 10, the row moved next and nothing paused | Emulator coverage of the knob path. Back on the checklist. | `866274e` |
| F3: "on the Q2" toasts | Upstream literals | `TOO_LONG_PLAY`, `TOO_LONG_CHAPTERS` | `d3729ba` |
| q2remote dropped Goodix-CTP | Junk with blank lines in its `P: Phys=` value split the block | `parse_devices` drops a Phys value up to the next field | `caf38cb` |

**Build:** `work/fix/1.5.8-pass`, `V02Bs`, patch 381,944 bytes,
update SHA-256 `46bbee924966b24d7448a940e99e0fa1b944d42d3f82ede7c995bd6dd3d5aced`.
Payload functions changed from V004s (`fndiff.py`): `qm_run` (the chapters toast), `ringnav_about`,
`playback_poll`, `ringnav_savequeue`, `ringnav_start_queue`, `stock_memory`. hciplayer changes in
`written_audio_pts` and the second EQ gate.

**Gates:** all M1 gates passed:
- build audit;
- patch: 1,374 scenarios, zero known gaps, 35 not ported;
- the three boots;
- playback, m4b, id3, headset_io, ldac and bluealsa;
- ports: 648 entries.

`q2compare.py --suites`: both Q2 `update.tar` files are byte-identical to 1.5.8's. All 44 suite runs
passed; the only failures were the four BASE missing-ZIP cases, which fail on upstream's own tree.
Logs: `work/fix/logs/`.

**Device checklist** (shots before taps; Screen Off to Off first and 5 min last; back up `config.ini`,
the DB and the EQ files):
1. F4: with Simple EQ on (flat, then Low +3 dB), a FLAC, an M4A, an MP3 and a hi-res track
   (EMOTION SIDE B) start, play across a track change, and no `es9069q_hw_params` loop shows in kmsg.
   Turn the EQ on and off mid-track. Repeat with Advanced.
2. Speed modes: 1.25X on a 44.1 kHz track works, and a hi-res track still ignores it.
3. F2: a View Queue tap shows the new title, artist and position.
4. F1: a knob-focused Play/Pause hold on an Up Next row moves it next without a pause.
5. F3: the two toasts say M1 Plus, if reachable (an oversized MP4, a huge book).
6. q2remote: taps work without a wrapper.
7. Regressions: Crossfade with the EQ on, Simple/Advanced takeover.
8. By the user: after an era's Play All, and after Most Played, power off and on; the same subset
   comes back on the same song. Then Bluetooth playback with the EQ on.

**Device pass (Nov 1, over q2remote).** The user flashed V02Bs through the menu updater; About read
1.5.8 dev 12. The running `demo` (`9328d658…`) and `/usr/bin/hciplayer` (`bb51de52…`) match the
build. `config.ini`, the 419-song database and the EQ files were backed up, Screen Off went to Off
(the user's value was 5 min), and a kmsg logger ran on the card. `demo` (pid 1098) and hciplayer
(pid 1109) never restarted, and the kernel log has no fault. Shots, logs and backups:
`work/fix/1.5.8-device/`.

| # | Result | Evidence |
|---|---|---|
| 1 F4 | **Fixed.** With Simple EQ on (flat): FLAC (*Picture*, 0:45 → 0:57), about 20 Next/Previous track changes over FLAC, MP3 and M4A (one `es9069q_hw_params` each), MP3 and M4A advancing, 24-bit/44.1 kHz and 96 kHz FLAC (DAC at 96000). Off and on mid-track, Low to +3 dB, and Advanced on all kept the stream running (`hw_ptr` ~96k frames/s). At 96 kHz the filter runs: 10 of 600 program-counter samples (simple) and 35 of 600 (Advanced, after a track change) have its code on hciplayer's stack, so the second gate opens. | `12-flac-eq.png`, `14-m4a.png`, `15-mp3.png`, `30-96k.png`, `38`–`43` |
| 2 Speed | **Pass.** 1.25X on a 44.1 kHz MP3 played 26 s of track in 20.5 s, EQ on. On the 96 kHz track it played 20 s in 20 s. Set back to 1.0X. | `58-*.png`, `67-*.png` |
| 3 F2 | **Fixed.** In a 2010s Shuffle, a View Queue tap on *Native Tongue* showed its title, artist, cover and 72/124 within 2 s. | `82-f2.png` |
| 4 F1 | **Pass.** Knob: Navigation, three detents to *Rose-Colored Boy*, Play/Pause held 1 s: the row went to the top with the focus, the stream stayed RUNNING, and Next played it. | `84-knob.png`, `85-f1.png`, `87-next.png` |
| 5 F3 | **Fixed** for playback: a scanned *Window* copy with `stsz` count 2³¹−1 gave "…o play on the M1 Plus: split it int…", and the playing track went on. The chapters toast is not reachable on the device: Chapters is offered only for the playing track, and an oversized M4B is refused before it plays (a held row in Audiobooks has no Chapters). The emulator case covers it. | `103-toast.png`, `117-hold.png` |
| 6 q2remote | **Pass.** Every tap of the pass landed with no wrapper. | — |
| 7 Regressions | **Pass.** Crossfade (1 s) with the EQ on faded *Lisrim* into *Nightmare* at 96 kHz with one DAC open. A Simple drag took over from Advanced (Enabled: On; Advanced's switch Off). | `53`/`54-*.png`, `45-takeover.png`, `46.png` |
| 8 User | **Pass (F5 fixed).** By hand: after an era's Play All and after Most Played, a power cycle brought the same subset back on the same song. Bluetooth playback with the EQ on worked. | — |

**New findings:**

| # | Finding | Evidence |
|---|---|---|
| G1 | View Queue does nothing without a shuffle. `qm_run` falls back to `navigator_to("playerqueue_page")`, a Q2 page V2.1 does not have (its queue is the player's list dialog). Not new in this build. | `71-hold.png`, `72-vq.png`, `73.png` |
| G2 | After the oversized copy was refused, Now Playing and the album list showed it (2/13, row 2 highlighted) while the previous *Window* (3/13) kept playing. Cosmetic. | `103-toast-b.png`, `104.png` |

**Restored:** two rescans, with the test files removed before the second, left `songtable`
row-for-row equal to the backup (419); `recentplay` and `oftenplay` changed only by the pass's
plays. `peq-active` and `userequalizer` match the backup once the EQ page closed (`hold` clears
then). Crossfade is Off and Screen Off is 5 min. `config.ini` matches except a new `PLAYSPEED=0`
line, V2.1's own once a speed is picked (0 is 1.0X, its default). The temporary folder and the
card's kmsg log are removed.

## 55. Release 1.5.8-m1.1 (Nov 1)

The first release since 1.4.2-m1.1. It is `staging` at `f855ff0` (the changelog entry on top of
`fix/1.5.8-pass`'s merge, `28ec456`), and `main` now points there.

| What | Value |
|---|---|
| Name and tag | `1.5.8-m1.1`, `V1581` |
| `update.bin` | `874a7963e2fa2e6c2c16fc6e5ab5d13f844dded65c3c617e9d3400c5dfcf174c` (patch 381,944 bytes) |
| ZIP | `M1Plus.Firmware.1.5.8-m1.1.zip`, `56f30ad117d377dca8090599800d5f6b53b82be1683e853c8fd98de35d293c1f` |
| Output | `work/release-1.5.8-m1.1` (built from a `git worktree`, `TMPDIR=/tmp`; log beside it) |
| Packaging | two builds byte-identical; manifest, archive rule, `peq`, `build`, `patch`, `boot`, `playback`, `m4b`, `ldac` and `test/release_m1.py` passed |
| Published | https://github.com/jtliang24/q2-pod/releases/tag/1.5.8-m1.1, by the user |

**Against V02Bs (1.5.8 dev 12, the build the pass verified).** `fndiff.py` lists 3 changed functions
and 1 removed, of 1,038: `ringnav_about` (the name), `netupdate.c`'s `worker` (the tag, unported) and
`onlinematch.c`'s `easy` (the user-agent) changed, and q2remote's `line` is gone. `xImage`, `hciplayer`
(`peq`), both `bluealsa` builds, `q2boot`, `q2video`, the watchdog and `S11logo` are byte-identical.
The root filesystem differs in `demo`, `S90play` (the q2remote line) and the missing `q2remote`. So the
release is V02Bs with its identity and without q2remote; the 27,000 differing bytes of `patch.bin` are
shifted addresses.

**Device check on V1581.** The user flashed and published it; the by-hand check (About, FLAC with the
EQ, View Queue, Era resume, Bluetooth) was not reported to this log.

**Known issues in the release:** G1 and G2 ([the porting page](m1plus-unported.md#known-issues-on-the-m1)).
The changelog lists G1.

**Next:** the next release is due about Nov 8 ([the cadence](m1plus-sync.md#cadence)).

## 56. Soloify on the M1 (Nov 1)

Soloify, a second Spotify backend (Spotify's own Soloist on a computer at home; the card's relay plays
its audio), is an app of the M1 build only: [soloist.md](soloist.md#what-the-firmware-does) and
[internals.md](internals.md#spotify) describe it, and `jtliang24/q2-soloify` holds the bridge, the relay
and the card files. Branch `step5-soloify` off `staging`, three commits (`dbbba1e` the backend table, the
hidden rows and `SPOT_KILL`; `6855871` the Streaming row and the Delay and Quality settings; `9788114`
the Apps row), every change behind `M1PLUS`.

| Gate | Result |
|---|---|
| `patch.py` | 1,381 MIPS scenarios passed (1,374 before), 0 known gaps, 35 not ported |
| `build`, `boot` (three modes), `playback`, `m4b`, `id3`, `headset_io`, `ldac`, `bluealsa`, `ports` | pass |
| `q2compare.py --suites` | 44 suite runs passed; Q2 Legacy and iPod `update.tar` byte-identical to 1.5.8's build |

**Device pass on V02Ds (1.5.8 dev 14).** The user flashed it. The search fix (`2f8c003`, which step 4
found missing on dev 13) works in all four categories, Back and More…; the Soloify row, page, hidden
rows, backend switching, Stop Streaming Services, Delay and Quality (the relay's connect line and the
bridge's encoder show them) and the Apps row passed. Open: scrub through Now Playing, which a double
Centre press turns into a screen lock (Knob: Navigation on). The full table is in q2-soloify's
`docs/step5.md`; the checks were driven through q2remote. No release was cut: the changelog entry waits for one.

## 57. The M1 compiles the iPod path (Nov 2)

Phase 1 of [m1plus-ipod-ui.md](m1plus-ipod-ui.md). The M1's payload and shared C compile with `IPOD=1`,
the build is the iPod variant (`V158M`, dev tags `V001m`), and no iPod asset is patched yet. Q2 Legacy and
iPod `update.tar` stay byte-identical to 1.5.8's (`q2compare.py`).

**What the compile needed.** 46 errors from 26 names (the plan guessed 80): `patch/m1plus_offsets.inc` has
Q2's timing values, square glass corners (`GLASS_R 0`), `M1_UNPORTED` for the confirm and drift values
(inert), `M1_UNPORTED_ADDR` for the three addresses only unhooked routines read, and a permanently zero
Return latch (`m1_return_latch`). `BOLD_RANGES` is empty, so Classic's bold never applies.

**Stand-ins (`M1PLUS_SHIMS`, `patch/m1plus_nav.h`).** `navigation.c` is one section (the tests call its
unhooked routines), so every name it uses needs a definition: `buzzeer_switch` (q2only),
`playing_timer_start`/`clear` (4.6), `image_manager_unload_bitmap_by_name` (4.5, 4.6), `player_start` (native)
and `tk_str_end_with`, which is real code. The Q2 wheel's `wheel_raw`, `wheel_travel` and `wheel_held` stay
zero. `test/m1plus/build.py` checks that each shim is still called. `ports.py` reports them and each
unhooked `IPOD_HOOKS` entry as `unported`, with its Phase 4 item.

**An audit, not committed.** Building once with `M1_UNPORTED_ADDR` as an undefined symbol and the payload
compiled with `-ffunction-sections` (so `--gc-sections` drops what no hook reaches) linked cleanly: no
routine a hook reaches reads an unported address.

**Decisions on the way.**
- *Selection.* With `IPOD=1` the selection bar is drawn behind the rows by `widget_on_paint_background`.
  Hooking it showed nothing, because V2.1's rows paint an opaque background (the iPod row styles, 4.1,
  make them transparent). The hook was reverted, and `IPOD_BAR` (`navigation.c`) keeps Stock's outline and
  Home card on the M1 until 4.1. Q2's bytes are unchanged.
- *Knob: Navigation is the default* (`pod_default`), since the iPod UI has no wheel. `boot.py` seeds
  `KNOB=0` so its walk still starts on V2.1's volume knob.

**Tests.** `patch.py` drives Q2's iPod build, so most of it fails on the M1 for lack of its assets and hooks:
127 top-level checks, from about 25 causes. On the M1 `test/m1plus/gaprun.py` runs them one at a time and
`test/m1plus/patch_gaps.py` lists the expected failures under the Phase 4 item that ports each (a listed
check that passes, or a failure not listed, fails the run). The harness enters the unhooked
`IPOD_HOOKS` routines directly. `playback.py` and `headset_io.py` are unchanged.

| Gap | Checks |
|---|---|
| selection bar and paint backbone (4.1) | 27 |
| style, image and loader hooks (4.1) | 2 |
| iPod UI assets (3) | 3 |
| Library rows (4.4) | 79 |
| pull to search (4.4), hold Return (4.4) | 4 |
| Home and the Q2 Pod page, boot resume, Coverflow insets (4.5) | 5 |
| Now Playing, big cover (4.6) | 6 |
| Lock screen battery (4.2) | 1 |

Most of Library rows is two cascades (Photos, Books). Two entries hide possible real faults on the device:
the Home card's click handler (`patch.py` line 9519) and Now Playing's open (`ringnav_playing`, line 6799),
which crashes the emulator on a jump to 0 in the iPod path. The device pass checks both.

**Gates.** `build.py`, `patch.py`, `boot.py` (plain, `--home-menu`, `--media`), `playback.py`, `m4b`, `id3`,
`headset_io`, `ldac`, `bluealsa`, `ports.py` and `q2compare.py` pass.

**Device check:** passed; see [section 58](#58-device-pass-phase-1-on-the-m1-and-the-knob-scrub-nov-3).

## 58. Device pass: Phase 1 on the M1, and the knob scrub (Nov 3)

**The pass** (`V02Em`, dev 15, over q2remote, Screen Off set to Off and restored to 1 minute after): the demo
stayed up throughout (one pid), with no crash on Home, Library, Settings, Now Playing, Quick Settings or the
lyrics. Five findings:
1. A single knob press on Now Playing turned the screen off at once.
2. A double press woke the device to the lock screen.
3. and 4. Quick Settings drew Now Playing's controls. Intended: V2.1 shares them, and there is nothing to
   scroll on that page. No change.
5. One odd Home knob step. A Wi-Fi blip. No change.

**Findings 1 and 2.** Now Playing keeps the knob's volume (`knob_nav_active`), so the press stayed
`KEY_POWER`, which V2.1's `on_wm_keyup_fun` answers by turning the screen off; the Q2's rule in `np_key`
(single press sleeps, double press scrubs) was never reached on the M1. The user's call: a single press
scrubs and a double press locks, as a double Centre does on every list.
- `playing_timer_start` and `playing_timer_clear` are now aliases of V2.1's `player_timer_start` (0x53c210) and
  `player_timer_clear` (0x53c758), the same routines under new names (500 ms interval, V1.32's is 250). The
  scrub needs them: stock's timer would pull the slider back. The stand-ins in section 57 are gone.
- `scrub_start` is out of `np_key` (`patch/navigation.c`) so the M1 can call it; the Q2 build is
  byte-identical.
- `patch/m1plus_nav_np.c`, called from `m1plus_nav_keyup.inc` before V2.1's key-up: in Knob: Navigation a
  single press on the top Now Playing page starts the scrub `DOUBLE_CLICK_MS` on (`center_press`), a double
  press is left to V2.1 (screen off), and scrubbing a press seeks and ends it. The turns move the target:
  clockwise (volume up) forward, whichever way Knob Up sorts a list. A key that isn't the knob's ends the
  scrub. Knob: Volume, a dark screen and the boot guard keep V2.1's press.

**Tests.** The Q2's scrub checks sit in `patch.py`'s big `if variant=='ipod':` block at line 6046, which fails
early on the M1 (the "selection bar" gap), so they never run there. The M1's own checks are a top-level
block before `MAINSCHEDULING_CALL`'s. Not mutation-tested: their first assertion (a press returns `STOP`)
can only hold with the new code.

**Gates** (`work/ipod-p1/c6`): `build.py`, `patch.py` (127 expected-failure checks, as before), `boot.py` (three
modes), `playback`, `m4b`, `id3`, `headset_io`, `ldac`, `bluealsa`, `ports.py` and `q2compare.py --suites` pass.

**Device check (V02Gm, 1.5.8 dev 15, Nov 3): passed.** On Now Playing in Knob: Navigation:

- A single press sets `st.scrub` and the slider stops following playback.
- The turns move `scrub_to` by 5 s a detent, forward clockwise, and the volume stays put.
- A press during the scrub seeks to the target (02:43 after `knob 6`) and clears `st.scrub`.
- With no input the scrub ends `SCRUB_MS` on and commits its target (92 s, 01:34 on screen after).
- A double press turns the screen off. It did so every time at 20 and 50 ms between events, one time
  in three at 80, and never at 110 ms. At 110 ms the press-to-press time, with `q2remote`'s own overhead,
  is over `DOUBLE_CLICK_MS`, so a real double press has to land inside 250 ms, as on the lists.
- Unchanged: a list's turn and press, a list's double press (screen off), the volume bar, a press while it
  is open (stock's screen-off, no scrub), and Knob: Volume (the press turns the screen off, no scrub).

## 59. Merge step: sync to 1.5.9 on `feature/m1-ipod` (Nov 3)

1.5.9 is upstream's first iPod-only tag: `4fee7d5` deletes Legacy (`unifdef -DIPOD=1`), `d89415f` its
leftovers, and `IPOD_HOOKS` folds into `HOOKS`. The port's base moved to it ([m1plus-ipod-ui.md](m1plus-ipod-ui.md),
Phase 1.5): `sync/1.5.9` from `feature/m1-ipod` (backup `refs/backup/pre-sync-1.5.9`), not `staging`, which still
compiles Legacy and stays on 1.5.8. 83 commits, 1,770 surface lines.

**Conflicts** (`5e1536b`), 12 files: upstream's side, the seams put back, each M1 seam in an `#if IPOD` site on its
iPod side.
- `navigation.c`: upstream deletes Stock's outline from `paint_selection`, which the M1 still draws over V2.1's
  opaque rows until 4.1; it moved to `m1plus_nav_outline.c` (`outline_selection`, from `ringnav_paint` beside
  `home_paint`), and `IPOD_BAR` went. The state and keyup includes, the radio search, `LYRIC_ROW_BUILDER`.
- `coverflow.c`: `CF_ROW_X/W` fold into `CF_X/W` on `UI_W`; Split Home's `UI_W`/`BOTTOM` beside Carousel.
- `netupdate.c` (Erase's `JOB_ERASE` with `IS_SPOT`), `radio.c`, `spotify.c`, `peq_ui.c`, `books.c`,
  `lockscreen.c`, `contexts.inc`, `tools/build.py` (the hand-off without `ipod`), `docs/internals.md`, `README.md`.

**Follow-ups.**
- `b9d30be`: `m1plus.py` reads `HOOKS` alone and drops `-DIPOD=1`; `TAG` now carries the Q2's edition
  (`V159I`), so the M1's is `M1_TAG` (`V159M`) and `m1_dev_tag` (`V02Hm`). `addon_library.c` joins the payload.
  `BC_IDLE` is a payload byte nothing reads (the big cover is unported, 4.6); `library_scope_scan` a no-op beside
  the stubbed markers. New hook `mclIsUtf8WithoutBOM` and site `M3U_DIR_CALL`: unported rows.
- `9ca378f`: Erase Spotify Data moves from the App Store to Streaming's Configuration (`da50aec`), on the M1's
  page too (`m1plus_nav_stream.c`): after the cache rows, before Soloify's.
- `1cb094e`, `addon.c`: the card apps' library update (#149) stays off on M1 (`addon_poll` skips `library_poll`:
  its import reads V1.32's class `0xf00b`), and the caps the apps read leave out `library`.
- `356ee01`: 1.5.9's progress row named `s_scrlabel_white20r`, which V2.1's theme lacks; it takes
  `STYLE_SCRLABEL_WHITE20R`. The Q2-size review missed it; `test/m1plus/patch.py`'s theme check found it.
- `73ecc40`: 1.5.9's Remove deletes a card app's whole folder unless it is a `special[]` app (`9a47c87`).
  Soloify gets a `special[]` row on M1 that keeps its relay's `remote` file and its Delay and Quality.
- `1915a33`: `q2compare.py` builds the one iPod variant.
- Ruled out (`q2only.py`, 63 lines): Display's Click With Headphones (Key Tone is Q2 only), the playlist row's
  hold menu (the M1's hold opens the editor: an unported row), `list_row_core`'s compact rows (4.4), the Q2's own
  Configuration and Streaming. Carousel can't be chosen on M1 (Display is `m1plus_nav_display.c`): a 4.5 row.
  `np_art_poll` looks up `img_cover`, which V2.1's Now Playing lacks (`img_playcover`), so it is inert.

**Suites** (`99a5b4d` and after). Upstream's `test/patch.py` dedents every iPod block; `suitemerge.py` placed
that badly (170 lines lost, 572 duplicated), so the copy was merged by line text, each side's indentation shift
carried over, and its 43 conflicts by hand. The copy keeps the M1's own cases where it differs (the outline,
V2.1's Coverflow rows and row caption, the playlist editor, no marker walk, its caps, Erase's rows a row on).
`patch_gaps.py` is keyed again: the dedent splits each old iPod block into its statements, 127 entries to 887
in 14 gaps, each under its old ipod-ui item; 1.5.9's iPod cases join theirs (4.2 status bar, 4.3 Display, 4.5
Carousel, 4.6 the art follow, 3 the stream pages' times: V2.1's `toolsTimeItoa` writes 00:10 until it is
patched, 4.8 Games). `2b51872`: `test/peq.py`'s firmware-folder check leaves out Soloify's (`peq.h`).

**The gate's ffmpeg bind.** On this host (Ubuntu, merged `/usr`) the runbook's `--tmpfs /usr/bin` hid `/bin/sh`,
so mksquashfs's `F` entries wrote every swapped rootfs file empty (`release/bin/demo`, `usr/bin/bluealsa`), the
base's build and this tree's alike: `update.tar` matched, and `bluealsa`, `ldac`, `build` and `patch` failed on
the empty files. The runbook now overlays `/usr/bin` instead. R1 results on this host before Nov 3 may not
have compared real images.

**Gates** (from `work/gatetree`, `--zip` given): q2compare against 1.5.9 with a fresh base: `update.tar`
byte-identical (`1e9c789e9bc6`), all 33 suite runs pass (the base's own failures shown apart: the `*_build`
suites' release guards, `mp3_gapless`'s pkg-config, `peq`'s App Store install). M1, `--dev` V02Hm in
`work/sync/1.5.9/`: `build.py --build`, `patch.py` (887 expected failures in 14 gaps, 35 not ported), `boot.py`
plain, `--home-menu` and `--media` (one run missed `books_back` and the rerun passed: timing), `playback.py`,
`m4b`, `id3`, `headset_io`, `ldac`, `bluealsa`, `ports.py`. Footprint +1,712/−345 over 32 files.

**Function diff** against V02Gm's code (section 58's build, rebuilt from `refs/backup/pre-sync-1.5.9`): 201
changed, 26 added, 5 removed of 1,270; `navigation.o` 145 (most the unifdef), `addon.c` 33, `coverflow.c` 20,
`netupdate.c` 14. The device checklist, Screen Off set to Off for it:
- Lists: the selection outline on the Q2 Pod page, Settings and Library lists, and the knob moving it.
- Streaming's Configuration: Erase Spotify Data (two presses, Erasing…, Spotify Cache back to 2 GB); Soloify's
  rows after it; Stop Streaming Services.
- App Store: no Erase row, Subsonic listed; Remove of Soloify keeps `.soloify/remote`, `.delay`, `.quality`.
- A card app's page (Deezer or Soulseek): lists, a progress row's bar under its caption, playback.
- Library: Long Songs, Era, Books, Photos, Coverflow, Shuffle Songs.
- Now Playing and lyrics: the cover, the knob scrub, a lyric page.

**Device pass (Nov 3, over q2remote through `tools/wsl_relay.py`, the laptop's hotspot).** The user flashed
V02Hm through the menu updater; About reads 1.5.9 dev 2 and the running `/release/bin/demo` matches the build's
(`5474bd22…`). Before it, `config.ini`, the DB and the EQ files went to `.q2/backup-pre-V02Hm/` and the old image
to `.q2/update-V02Gm.bin`. Screen Off was Off for the pass and is back to 1 minute (`LIGHTTIME=3`). demo kept one
pid throughout, and kmsg had no fault (one `es9069q_hw_params` a track start). Passed:
- The outline on the Q2 Pod page, System Setting and the native lists, following the knob (Knob Up is List Up:
  the knob sits on the right side, so a clockwise turn goes up the list).
- Long Songs, Era, Photos, Books, Coverflow (the cover, its reflection, a knob turn), Shuffle Songs.
- Now Playing: the cover, the knob scrub (a press, six detents to 01:03, a press seeks); the lyric page of a
  track with an `.lrc` follows the song.
- Configuration: Erase Spotify Data's two presses ("Press again…", "Erasing…", back), `.spotify/cache` gone and
  Spotify Cache at 2 GB, the cache put back from a copy after; Soloify's rows after it; Stop Streaming Services.
- App Store: no Erase row, Subsonic listed. A card app (Podcasts): its page, a download, playback.

Not checked on the device:
- Soloify's Remove: Soloify has no release yet, so its row reads Update, never Installed, and Remove is offered
  only on an installed row. The keep list is `special[]`'s row (`73ecc40`).
- A progress row's bar: Podcasts sends none (its states are captions), and Deezer and Soulseek need accounts.
  `patch.py`'s case (`3930462`) covers it.
- Games: not reachable on the M1, the checklist's row was wrong (`m1plus-unported.md`'s Games note corrected).

Seen, not the build's: the hotspot's DHCP gave the device no DNS server (`/tmp/resolv.conf` empty; the App
Store said "Can't reach GitHub"); 1.1.1.1 was set for the pass and the file emptied after.

**Landed** in `feature/m1-ipod` (`fd53846`, `--no-ff`). `drift.py` from there: 1.5.9 → 1.6.3 due (78
commits, 2,007 surface lines), left for the iPod port's Phase 6.

## 60. Phase 2: the screen's values as names (Nov 3)

[m1plus-ipod-ui.md](m1plus-ipod-ui.md) Phase 2, on `feature/m1-ipod` after 1.5.9.

**The recount.** `navigation.c`, `coverflow.c` and `addon.c` (and what they include), preprocessed with each
device's flags, keeping the lines that survive and hold 375, 320, 290 or 30 or a width derived from them.
Compiled on the M1: `qr_open`'s default height (290), Split Home's `HOME_PW` and its eight 290s, `bc_fit`
(374, 375, 320 twice), `ringnav_playlistsmore`'s Edit Playlist row (375, 335, 253) and `bar_sync`'s 30. The
Q2-only sites (`#if !M1PLUS`: `logo_sync`, most of `qr_open`, `stream_config`, the Q2 `list_row_core`, the
Shuffle note) keep their literals. The 30s of `1 << 30`, `SA_RETRY_MIN` and the time arithmetic aren't the
status bar. A plain grep can't tell these apart: it reports the skipped `#if !M1PLUS` lines too.

**Commits.**
- `e8c1163` `refactor(seams)`: the sites above take `UI_W`, `UI_H`, `BOTTOM` and the new `STATUS_H` (30, in
  both `.inc` files; `BOTTOM` stays a number there, since `test/m1plus/patch.py` reads only integer
  `#define`s).
- `f946c64` `refactor(ipod)`: the `PROFILE` seam in `tools/ipod.py` and the `tools/m1plus_ipod.py` stub.
  The plan's "every layout name keeps the Q2's value, so the import can't fail" missed two import-time
  checks: the derived Now Playing layout against `SPOT_*` and `NP_ART_TOP`. With the M1's screen they
  can't agree until 4.3 lays out V2.1's stacked Now Playing (art 220 at x 50), so they run for the Q2 only.
- `7809395` `test(m1plus)`: `test/m1plus/build.py` pins both screens (to `test/unit` at 1.6.2). It pins the
  Q2 values the screen's names replaced literals in, not all 66 constants. A full snapshot before and
  after `f946c64` matched (the three new names apart), and q2compare pins the Q2's output anyway.

**Gates** (each commit): q2compare against 1.5.9, `update.tar` byte-identical, all 33 suite runs pass. M1
(`work/phase2/c1`, V002m, and `c2`, V003m, which this checkout's `.build-number` numbers): `build.py --build`,
`patch.py` (887 expected failures in 14 gaps, unchanged), `boot.py` plain, `--home-menu` and `--media`,
`playback.py`, `m4b`, `id3`, `headset_io`, `ldac`, `bluealsa`, `ports.py`. `--media` missed `books_back` once
per build, both times while q2compare ran alongside it; each rerun passed (timing, as in section 59).
Footprint +106/−56 over 8 files.

**Function diff** against V02Hm (`work/sync/1.5.9`): after `e8c1163` it lists `qr_open`, `coverflow_home`,
`coverflow_home_art`, `coverflow_home_clip`, `home_fit`, `home_tex`, `ringnav_paint_bg` (`bc_fit` is inlined)
and `ringnav_playlistsmore`, plus `ringnav_about`'s version string. `bar_sync` isn't listed: its 30 stays 30.
`f946c64` and `7809395` change only `ringnav_about` (the version again). The device checklist:
- A playlist's More page: the Edit Playlist row (`ringnav_playlistsmore`), now 320 wide.
- The QR page (Streaming's or an add-on's pairing page): its height.
- Split Home and the full-screen art (`bc_fit`), where the M1 reaches them.

**Device pass (Nov 3, over q2remote through `tools/wsl_relay.py`, the laptop's hotspot).** V003m
(`update.bin` `b703f864…`) went to the card over q2remote and the user flashed it through the menu updater;
the running `/release/bin/demo` is the build's (`2cadb324…`). Before it, `config.ini`, the DB and the EQ files
went to `.q2/backup-pre-V003m/` and V02Hm's image to `.q2/update-V02Hm.bin`. Screen Off was Off for the pass and
is back to 1 minute (`LIGHTTIME=3`). demo kept one pid (1099) throughout and kmsg had no fault. Screenshots are
in `work/phase2/device/`. Checked:
- **The QR page:** File Browser (Q2 Pod → File Browser) draws the title, the code, the address, the PIN and the
  note inside 320x480, with nothing clipped; `qr_open` now takes its height from `BOTTOM` (450).
- **Home, the Home editor and the library lists** paint as before (`ringnav_paint_bg`, with `bc_fit` inlined).

Not reachable on the M1, so not checked:
- **The Edit Playlist row (`ringnav_playlistsmore`):** V2.1 has no `playlistsmore_page`. A playlist row's hold
  opens the editor itself (`m1plus_nav_playlist_hold.inc`), so the row is never built. The Playlist page
  opens, with New, Import and Export rows and no playlists on this card.
- **Split Home and the full-screen art:** the M1's Home is still V2.1's own grid; the iPod Home waits for
  Phase 4.1.

The Playlists card is hidden on this Home. The pass turned it on in the Home editor and then restored the
layout: Reset gives V2.1's default cards, so Album, Artist and the rest were ticked back one by one until
`HOMEMENU` read `1|2|5|6|10|11|16|17|12|` again, as in the backup.

**For upstream** (roadmap section 6, "The seams"): `STATUS_H`, the named sites in `navigation.c`,
`coverflow.c` and `addon.c`, and `tools/ipod.py`'s `PROFILE` overlay all leave the Q2's bytes unchanged.

## 61. Phase 3: the V2.1 page inventory and the patch framework (Nov 3)

[m1plus-ipod-ui.md](m1plus-ipod-ui.md) Phase 3, on `feature/m1-ipod`. The plan's up-front audit of every key
in `patch/ipod.json` moved into the Phase 4 items (decided Nov 3): 33 of the 39 settings icons and all 8
quiet icons have other names in V2.1 (`pset_*`, `sset_*`), none of the 8 styles `default.bin` edits exist
there, and V2.1's rows are their own structure, so the V1.32 row immediates have no counterparts to find
before an item designs them. Phase 3 delivers the page inventory and the framework, and changes no M1 byte
but the version string, so it has no device pass.

**The inventory.** `patch/m1plus_ipod.json` maps each of the 54 pages of `ipod.json`'s `assets`,
`navbar_only` and `slide_only` onto V2.1's. The rows are decided by role, not path: every V2.1 page has an
exported `<dir>_<page>_init` in `.dynsym` (212 in V1.32, 222 in V2.1), and the `opener` field names the
V2.1 one. Where the init could not decide, the widgets and the Settings list handler did (V1.32's
`0x4cc134` opens `datetime_page` and `powermanager_page`; V2.1's `0x4ad7b0` opens `typedatetime_page` and
`powermanager_page`).
- 33 keep their path and role.
- 5 `localmusic/X` become the top-level `X` (V2.1 has no `localmusic/` directory): `album`, `albuminfo`,
  `allmusic`, `localclass`, `playlist`.
- 10 are renamed or moved: `statusbar_dialog` to `dropdown_dialog`, `addplaylist_dialog` to
  `kbaddplaylist_dialog`, `backlight` to `brightness`, `btadjustvol` to `btvolume`, `autotime` to
  `autosynctime`, `screensaver_about` to `screensaverabout_page`, `playset/usbvol` and `playset/dsdoutput`
  to `systemset/usbvolmode` and `systemset/dsdmode`, and two role swaps: V1.32's `datetime_page` (the
  Date & Time list) is V2.1's `typedatetime_page`, and V1.32's `manualtime_page` (the selectors) is V2.1's
  `datetime_page`.
- 6 are null rows that name their Phase 4 item: `artistinfo_page`, `playlistsmore_page` and
  `localmusic_page` (4.4; V2.1 has no init for any of them), `stream_page` (4.5), and `sleepshutdown_page`
  and `standby_page` (4.3; V2.1 folds both into `powermanager_page`).
Same-path pages are not always the same role (`datetime_page`, `powermanager_page`), which a path match alone
would have missed. The code, icon and style sections are empty.

**The framework.** `tools/m1plus_ipod.py` gains `patch_asset` (hash, round trip and root kind, then its
`REWRITES` entry, else the stock bytes) and `patch_code` (the audit's `immediates` and `row_layout_calls`
with the M1 copy of `ipod.py`'s values). `m1plus.build()` runs both: it swaps in only a page a rewrite
changed, and the manifest's `compact_code` is `patch_code`'s list. `REWRITES` and the code sections are empty,
so the output is unchanged. Each Phase 4 item adds its own audit, pins and rewrite.

**Commits.**
- `7e1ffbb` `docs(m1plus)`: Phase 3 slimmed; every Phase 4 item gains the audit step, Phase 3 is **M**.
- `36e1df6` `feat(m1plus)`: the inventory, pinned in `test/m1plus/build.py` (module level: the 54 pages,
  unique V2.1 paths, matching categories, a Phase 4 item in every null row; in `m1plus_checks`: each page's
  stock hash, round trip and init symbol).
- `9f2676d` `feat(m1plus)`: the framework, wired into `build()`; `m1plus_checks` pins that every page
  no rewrite touches comes back as the stock bytes, `compact_code` and `changed_assets` hold only what the
  audit holds, and that a changed page, trailing bytes and a wrong root kind each raise.

**Gates** (commits 2 and 3, builds in `work/phase3/c2`, V02Hm, and `c3`, V02Im): `build.py --build`,
and for `c3` `patch.py` (887 expected failures in 14 gaps, unchanged), `boot.py` plain, `--home-menu` and
`--media`, `playback.py`, `m4b`, `id3`, `headset_io`, `ldac`, `bluealsa`, `ports.py`; q2compare 1.5.9 with
`--suites`, `update.tar` byte-identical and all 33 suite runs passing. `fndiff.py c2 c3` lists only
`ringnav_about` (the version string), and `c3`'s manifest has `compact_code == []` and only the TagLib
library in `changed_assets`. Checks proved to fail: a wrong opener name and a wrong page hash each stop
`--build`, and the framework's three refusals are asserted. No device pass: the demo changes only by that
version string, and the rootfs by none of the pages.

## 62. Phase 4.1: the paint backbone and themes (Nov 3)

[m1plus-ipod-ui.md](m1plus-ipod-ui.md) Phase 4 item 1, on `feature/m1-ipod`. The M1 now paints through the iPod
hooks: the selection bar behind the rows, the accents and Light Mode on every style colour and cached image, and
each window's asset through the loader.

**The audit** (V2.1's own code, pinned in `test/m1plus/build.py` `m1plus_checks`):
- The four PIC routines resolve `M1PLUS_GP`: `widget_on_paint_background` `0x66b778`, `style_get_color` `0x659fcc`,
  `image_manager_add` `0x655638`, `ui_loader_load_widget_with_parent` `0x663a74`. Their arguments are the Q2's:
  the widget and canvas; the name and bitmap in `a1` and `a2`, the cache copying `bitmap_t`'s first `0x48` bytes;
  the name and parent.
- `style_get_gradient` `0x659f9c` is the Q2's leaf again: the same first three words (`beqz a0; nop; lw v0, 0(a0)`),
  then the style vtable's `get_gradient` at `+0x18` tail-called. `style_get_color` calls it with a `bal` at `0x65a048`,
  returning to `STYLE_COLOR_GRADIENT_RET` (`0x65a050`), and calls `get_color` at vtable `+0x14` when there is no
  gradient. `gradient_t` is the Q2's: the stop count at `+8`, 8-byte `{color, offset}` stops from `+0xc`
  (`gradient_get_first_color` and `_last_color`).
- `bitmap_t` is the Q2's: w `@0`, h `@4`, line length `@8`, flags `u16 @0xc`, format `u16 @0xe`; formats 1 to 4 are the
  4-byte ones (`bitmap_get_bpp_of_format`'s table reads `4 4 4 4 2 2 3 3 1`).
- No new M1 offset names are needed except `STYLE_COLOR_GRADIENT_RET`, which was `M1_UNPORTED_ADDR`.

**Styles** (`m1plus_ipod.json` `styles`, 7 same-size edits in `default.bin`). None of V1.32's eight styles exist in
V2.1; its rows use these:
- `list_item_style` (86 pages and dialogs; `131313` rows, a `362221` press) and `btn_tablerow_style` (the table rows
  of All Music, the queue and Jump to): the four rest states turn transparent, the press turns `333333`.
- `list_item_black_style` (the settings pages that Knob: Navigation walks): five states transparent.
- `srlabel_item_gold18_style` and `_gold20_style` (the playing item's gold title, set from about 30 sites): `fe7e40` to
  white, as the Q2's red titles.
- Left alone, with the reason in the JSON: `list_item_notpress_style` (dialogs' input rows), `list_itemsort_style` (the
  hold menu, 4.7), `list_item_cover_style` (its rest state is transparent already), `btn_tidal_more`.
- A style edit replaces every state holding the old value, so a pressed state can be told apart only by its value.

**Images.** The name rules in `ringnav_image_add` match almost nothing in V2.1: it has no `list_into`, `local_*`,
`small_*`, `navbar_*` or `img_*`, and the prefixes it has (`drop_`, `tidal_`, `bt_`, `search*`, `playlist_`) are
unrelated art. Light Mode's flip takes any plain-named image without colour that is mostly glyph, so it needs no
name. No M1 image names were added; each item that rewrites a page gives its icons names (4.3's `pset_*`/`sset_*`,
4.4's `icon_*`, 4.5's `home_*`).

**Found, not fixed.** V2.1's own accent is orange (`fe7e40`, with a brown `362221` press), not the Q2's `ff1448`
(`STOCK_RED`). `red_map` recolours only blends of `STOCK_RED`, so under a non-Crimson accent V2.1's orange text and
icons keep their colour. That is a visual matter for the final pass.

**Code.**
- `M1PLUS_HOOKS` gains the four routines, `GRADIENT_LEAF_M1PLUS` the leaf; their `M1PLUS_PORTS` rows are gone, so
  `ports.py` reports them ported.
- `tools/m1plus_ipod.py` `patch_style`; `m1plus.build()` swaps the patched `default.bin` in and records it in
  `changed_assets`.
- Centred Now Playing stays off on the M1 (`st.np_centred = M1PLUS ? 0 : ...`): its `playing_page_stock` is 4.6's.
  The settings read now makes ten config reads on the M1, not eleven.
- Retired: `m1plus_nav_outline.c` (Stock's outline over the rows). The Home card's frame colours moved into
  `m1plus_nav_home.c`.

**Tests.**
- The bar checks in `patch.py` that ran only as the M1's outline now run as the iPod's bar. Eight listed gaps pass
  and left the list: the bar behind the rows, Minimal's card geometry, the bands, and the row clip.
- The 529 others failed in set-ups of later items (V1.32's Home, Now Playing and scrub pages, the Display pages, the
  wheel's Key Tone checks that exist only for the Q2), so they were re-keyed to their items with `GAPS_DUMP`:
  Library rows 4.4 (259 with the Most Played and playlist-more ones), Now Playing 4.6 (202), Display settings 4.3
  (149), Home 4.5 (100), the wheel and Key Tone 4.8 (74), the big cover 4.6 (37), dialogs 4.7 (3). None is a check of
  pure `IPOD=1` behaviour that fails.
- `boot.py` compared Home with stock's below the status bar. With the iPod hooks on, the M1's default theme is
  Minimal, whose greys recolour the antialiased edges of Home's orange icons (140 pixels), so both runs now start
  with `[IPOD] THEME=1 ACCENT=1` (Classic, Crimson: a stock colour is left as it was; Crimson is accent 1, not 0). The
  walk's stock comparisons allow the style audit's own colours: a `131313` row pixel is black patched, `362221` is
  `333333`, and an icon's soft edge over a row may be darker by at most `0x13`.
- Proved to fail: a wrong `STYLE_COLOR_GRADIENT_RET` stops the build (`style_get_color: unexpected gradient call`);
  a style edit with a wrong state count, and an unhashed style file, are refused in `m1plus_checks`.

**Gates** (build `work/phase4/4.1/c3`, V02Mm): `build.py --build`; `patch.py` (879 expected failures in 14 gaps, none
unlisted); `boot.py` plain, `--home-menu` and `--media`; `playback.py`, `m4b`, `id3`, `headset_io`, `ldac`,
`bluealsa`; `ports.py`; `q2compare.py 1.5.9 --suites` (update.tar byte-identical, 33 suite runs).

**Commits.**
- `39e90da` `feat(m1plus)`: the four hooks, the leaf and the audit pins; the outline retired.
- `a33650c` `feat(m1plus)`: the style rewrite and its tests.
- `0ad3cbe` `test(m1plus)`: the gaps re-keyed.

**Device pass** (Nov 4, build `c3` flashed as V02Mm; `peek` accepted the payload hash; Screen Off was Off for the pass
and is back at 1min, `LIGHTTIME=3`; the `[IPOD]` theme keys added for the Classic and Light runs are removed again;
screenshots in `work/phase4/4.1/dev/`; demo never restarted outside the config reboots):
- Minimal (the default), dark: Library lists (My Fav) take the light selection bar with dark text from the knob; a
  held touch paints the `333333` press grey; the hold menu is a dialog with the same bar; System Setting, Display
  setting, Screen Off, the Q2 Pod app and Configuration rows are black with white text; Now Playing's slider is as V2.1.
- Classic with Crimson: the bar is crimson with white text (Library, and System Setting in Light Mode); Now Playing's
  slider fill is crimson.
- Light Mode: V2.1's pages flip to paper, with ink text.
- Found, not fixed (planned after the pass):
  1. Light Mode, hold menu: the selected row ("Play Next") is white on the paper dialog with no bar, so it can't be read.
  2. Light Mode, held touch on a Library row: the grey press shows as a band over the lower part of the row only
     (a screenshot taken 0.35 s into a 0.7 s hold).
  3. Crimson leaves V2.1's orange (`fe7e40`) alone: format badges, Now Playing's transport buttons, the Screen Off
     radio (already listed as the accent mapping gap).
  4. Left-clipped long labels ("nosphere Lamp Settings", "ultiple Speed", Configuration's confirm text). The
     Display setting page is walked against stock in `boot.py` and matches, so the clip is probably V2.1's own.
- Wi-Fi dropped twice ("No route to host"); a shot before the next tap kept the walk on the right page.

## 63. Phase 4.2: the status bar and the back chevron (Nov 4)

[m1plus-ipod-ui.md](m1plus-ipod-ui.md) Phase 4 item 2, on `feature/m1-ipod`. V2.1's status bar is now the iPod's: the
clock centred, the play state, Bluetooth, Wi-Fi and the payload's battery slot, and a back chevron at the far left. The
chevron is the only back on the payload's own pages, and their title-bar buttons are gone.

**The audit** (V2.1's own code, pinned in `test/m1plus/build.py` `m1plus_checks`):
- **The 1 s tick.** V2.1 has no `systembar_showface`.
  - `systembar_timer_start` (`0x5453c8`) arms a 1000 ms timer on `0x545394`, which calls `show_sysbar_face`
    (`0x544b48`) with 0. The face reads the `system_bar` global, not its argument.
  - It finds `img_playstate`, `img_volume`, `label_volume`, `img_digital`, `img_synclink`, `img_btclass`, `img_wifi`,
    `img_battery` and `pgbar_battery` by name. Each second it sets their images, text, visibility and the volume's
    size, but no position.
  - The battery's level is `power_capacity`, and its icons are `bar_charge` and `bar_lowpower`.
- **The bar** (`system_bar.bin`) holds `view_bar_left`, a `digit_clock` (`bar_dclock`), `view_bar_right`, and the
  battery as a progress bar over its icon. A bar with other names is refused.
- **Status icons:** the nine `bar_*` images the iPod redraws, hashed in `m1plus_ipod.json` `status_icons`.
- **New names:**
  - `STATUSW_*` (the bar's widgets by name, Q2 and M1);
  - `STATUS_LOWCHARGE`;
  - `BAR_BACK_W` (32);
  - `STATUS_MARGIN` 6 and `BATT_ROOM` 115, as the 320 px bar fits.

**Lost taps were a dropped flush.** `boot.py` plain failed about 9 runs in 10 on the first 4.2 builds, where 4.1
passed 4 of 4. A tap seemed to do nothing: the shot still showed the step before, from the PEQ's tabs to the Lock
screen switch.
- **The taps weren't lost.** An instrumented copy of the walk (soft failures, both framebuffer pages, the pan
  ioctls, late shots and each step's slice of the exec trace) showed what happened:
  - the handler ran;
  - the new page was drawn in page 1 (V2.1's offline buffer);
  - page 0, the panel, kept the old one, and was still unchanged 8 s later;
  - the next step's chevron went back from the screen the tap had opened.
  - V2.1 pans once, at start: page 0 is always the screen.
- **The cause.** The rewrite first moved the widgets the iPod doesn't draw to x −200, as the Q2's are. V2.1's face
  resizes and sets them every second. On V2.1, an invalidate left of the screen loses the flush of the frame it joins
  (the exact routine is not read; `soft_copy_image` has no bounds check, so the drop is earlier).
- **What it wasn't:**
  - not the tick hook: a build without it failed;
  - not `bar_sync`'s paint-time relayouts: a build with them inert failed.
  - The same widgets inside the bar at x 0 with `opacity 0` passed 3 of 3.
- **The fix.** The six widgets stay at the bar's left, transparent (AWTK paints nothing at opacity 0). They are
  pinned to stay inside the bar, with opacity 0, and the pin was proved to fail at x −200 and without the opacity.
- **On the device** this would have been the same: a tap whose page never appears until something else repaints.

**Code.**
- `REWRITES['system_bar.bin']` (`tools/m1plus_ipod.py` `status_bar`):
  - the bar black with a clear border;
  - `img_back` (`bar_back`, a slim white chevron, `BAR_BACK_W` x `STATUS_H`, hidden at boot) ahead of the play state;
  - Bluetooth, Wi-Fi and `view_battery` on the right;
  - V2.1's `digit_clock` centred;
  - the groups checked clear of the widest clock.
- The tick: `M1PLUS_HOOKS` `systembar_showface` → `ringnav_showface`, which runs `bar_state_sync` on the
  `system_bar` global.
- `tools/ipod.py`: `status_bar`'s right edge is `UI_W`, not 375. The Q2's bytes are unchanged.
- `bar_state_sync` finds the widgets through `STATUSW_*`. On the M1, `bar_sync` reads the level from
  `power_capacity` (since section 96, from the kernel's capacity through `ringnav_battery_level`).
- The chevron (`m1plus_nav_back.c`):
  - `chevron_input`, ahead of the long press in `ringnav_input`, owns a press that starts inside it until the
    release, and runs `previous_back` on a timer when the finger lifts inside it;
  - `chevron_sync` (in `bar_sync`) shows it unless Home is on top;
  - `previous_back`, shared with Previous in Knob: Navigation, now gives a payload page a Return after V2.1's
    button and the dialog cases;
  - `peq_back` steps the PEQ back as its Return does.
- Retired: `m1plus_coverflow_back.c` (`back_button`) and its calls in Coverflow, Photos, Books, the video player,
  Radio, Spotify, the QR page and the PEQ. `BACK_W` stays the room at a payload page's top left until 4.4 and 4.5 lay
  the pages out again.

**Tests.**
- `boot.py`:
  - `CHEVRON` closes the payload's pages and the PEQ;
  - Lock screen closes by the chevron (V2.1's own button, through `previous_back`);
  - `knob_home` and `display_back` keep V2.1's button;
  - `knob` checks that the patched bar draws no volume figure;
  - `eq_previous`, dropped while the taps were lost, is back.
- `patch.py`:
  - **The M1 input block** (Previous, the knob, Return) was one 4.4 gap and hid three stale checks (Knob: Volume
    as the default, and two that wanted a payload back button). It passes now, and it holds the chevron's case: the
    tap's Return, a press that slides out (nothing), a press beside it (the page's), and Home (hidden).
  - The codec and battery case names the bar's widgets through `STATUSW_*` and sets the level where each model's
    stock does.
  - Coverflow's, Spotify's and Radio's pages have no back button.
- **Gaps** (`patch_gaps.py`, 895 in 14 gaps):
  - 15 pass and are dropped, the `status bar (ipod-ui 4.2)` entry among them.
  - The Q2-shaped status bar scenarios (375 px, `view_left`, `label_clock`, `label_idle`; 20 checks) are now
    `status bar scenarios on the V2.1 bar (Phase 5)`.
  - 29 more fail inside the big cover's set-up (4.6): `b` is now the battery loop's last value.
  - `Lock screen battery (ipod-ui 4.2)` still failed here: the lock screen kept V2.1's icon and bar, and the Battery
    setting didn't reach it. Ported in section 64.

**Gates** (build `work/phase4/4.2/f3`, `V037m`):
- `build.py --build` and `patch.py`;
- `boot.py` plain 8 of 8 and `--home-menu` 3 of 3 on `f1` (the fix), then each once more on `f3`;
- `--media` 3 of 3 on `f1`, then once more on `f3`;
- `playback.py`, `m4b`, `id3`, `headset_io`, `ldac`, `bluealsa` and `ports.py`;
- `q2compare.py 1.5.9 --suites` (`update.tar` byte-identical, 33 suite runs).

`fndiff.py` from 4.1's `c3`: 123 changed, 1 added (`peq_back`) and 3 removed, most of them from `st`'s two new
fields.

**Device pass:** not done yet. It follows the commits, with the 4.1 Light Mode fixes.

## 64. The lock screen's battery and 4.1's device findings (Nov 4)

On `feature/m1-ipod`, after section 63's commits.

**Lock screen battery (ipod-ui 4.2).** The Q2's Large clock shows `label_battery`'s "88%" at the top line's right end
when the Battery setting shows a percentage, and nothing in Icon. V2.1's lock window has no such label:
- It has only `img_battery` (`screens_battery`, `screens_charge` or `screens_lowbattery`) with `pgbar_battery`
  inside it.
- Its refresh (`0x53f520`, from the lock window) sets both again as the level changes: the icon's image and the bar's
  value, never their visibility.

The port, on the M1's Large clock only (Standard stays V2.1's):
- **Icon:** V2.1's icon and its level bar, as before.
- **A percentage mode:** `lockscreen.c` hands the two widgets to `navigation.c`'s `ipod_lock_level`. That hides the
  icon and clears the bar's fill. The bar, as wide as the status bar's Percent (`BATT_PCT_W`), ends where the icon did.
- **The paint:** `ringnav_paint_bg` paints the percentage in the bar through `paint_battery`, as Percent paints it.
  The level is `power_capacity` (since section 96, `ringnav_battery_level`), green while the icon is
  `screens_charge`, red while it is `screens_lowbattery`.
- **Repaints:** V2.1's own value changes repaint it. The widget is forgotten on its `EVT_DESTROY`.
- **The Q2:** its branch is unchanged, and `update.tar` stays byte-identical.

`patch.py`'s Battery loop now has an M1 branch, so the gap is gone (894 in 13 gaps):
- Icon keeps both widgets and draws no text.
- Each percentage mode hides the icon, places the bar, and paints "88%" white, charging "7%" green and low "5%" red.
- After the window's destroy, the bar paints nothing.

In qemu (`[SYSSET] SSAVERTIMESHOW=1` and `SCREENSAVERPATH=q2pod:aurora`, `[Q2POD] LOCKCLOCK=1`), Percent showed "70%" at
the right end and Icon showed V2.1's icon. V2.1's key is `SSAVERTIMESHOW`, with the double S; with any other key, the
lock window shows no clock at all.

**4.1's device findings** (section 62, each reproduced in qemu first):
1. **Light Mode, the hold menu's selected row** (fixed).
   - **The cause:** the menu's rows are `list_itemsort_style`, which is opaque: black at rest, `362221` pressed. It
     covered the selection bar painted behind it. Dark Classic showed no bar in qemu either, only white text on every
     row. Light Mode turned the black to paper under the selected row's white text.
   - **The fix:** two more same-size edits in `m1plus_ipod.json` `styles` (now nine): rest states clear, press
     `333333`, as `list_item_style`'s.
   - **The pin:** `build.py` now asserts that all four row styles (`list_item`, `list_item_black`, `list_itemsort`,
     `btn_tablerow`) are clear at rest, with a `333333` or clear press. It fails on section 63's build, on exactly the
     hold menu's five states.
   - **In qemu:** in Light Mode the selected row now has the Crimson bar with white text.
2. **Light Mode, the press band** (not reproduced; closed with a note). In qemu, a held touch on a Library row is grey
   over the whole row at 0.2 and 0.35 s and gone by 0.6 s, as the menu opens. The device shot (0.35 s) probably read
   the panel while a frame was being copied to it. The device pass looks again.
3. **The orange accent:** stays on the final visual pass (the accent mapping gap).
4. **Clipped labels:** none is a payload clip that needs a fix now.
   - V2.1's own: "Atmosphere Lamp Settings" and Playback Setting's "Changed album art(10s wait)" show left-clipped
     identically in stock qemu. "Multiple Speed" is a 60 px `hscroll_label` in V2.1's `playmore_dialog`.
   - Configuration's "Press again to erase the login and cache" is the payload's own. It is longer than the M1 row's
     240 px scrolling label, and the device shot caught it mid-scroll. It is left for the visual pass.

**Gates** (build `work/phase4/4.2/g2`, `V039m`), run serially:
- `build.py --build`; `patch.py` (894 in 13 gaps, none unlisted);
- `boot.py` plain 3 of 3, `--home-menu` and `--media`;
- `playback.py`, `m4b`, `id3`, `headset_io`, `ldac`, `bluealsa` and `ports.py` (unchanged from section 63);
- `q2compare.py 1.5.9 --suites` on the lock screen code (`update.tar` byte-identical, 33 suite runs). The style edit
  and its pin are M1-only files.

**Device pass** (Nov 4, build `g2` flashed as `V039m`; `peek` accepted the payload hash; config backed up to
`/mnt/mmc/.q2/config-pass64.ini`; Screen Off was Off for the pass; the Battery, Large clock and Light keys were set in
`config.ini` with a reboot each, and the backup is back, byte-identical, so Screen Off is 1min again; screenshots in
`work/phase4/4.2/dev/`):
- **The bar (4.2):** Home has the clock and no chevron. System Setting, Display setting, Album, Now Playing, the
  Q2 Pod app and File Browser each show the chevron. The chevron went back one page from each; Previous (Knob:
  Navigation) went back from Display setting and the Q2 Pod app; V2.1's own navbar back still left System Setting.
- **The PEQ:** 20 taps (Preamp, chevron, Simple, Advanced, five times), a shot 1.5 s after each. Every tap changed the
  screen, with no stale frame, and each step's screen was identical in all five cycles.
- **Battery modes:** Percent ("100%"), Icon + Percent and Percent Inside in the bar. With the Large clock, Percent
  and Icon + Percent show the percentage at the top right with the icon hidden; Icon keeps V2.1's icon. The battery
  read Full on USB power, so the text was white; the charging and low colours are only covered by `patch.py`.
- **Light Mode:** the bar's glyphs, chevron and Percent Inside turn to ink; Library's knob bar is ink with paper text.
  - Finding 1 is fixed: the hold menu's selected row ("Play Next") has the ink bar with white text.
  - Finding 2 is closed: a held touch, shot at 0.2 s, is grey (`c8c8c8`) over the whole row (y 260 to 314); the menu
    is open by 0.6 s.
- Found, not fixed (planned after the pass):
  5. **Light Mode, the lock screen:** the Large clock, the date, the percentage and the `>>>` turn to ink on the
     dark Graphite wallpaper, so they can hardly be read. The mini player flips to paper.
  6. **The row arrow on the selection bar:** the `>` keeps its rest colour (white on dark Minimal's light bar, ink on
     Light's ink bar). Cosmetic, for the visual pass.
  7. **The PEQ's tabs:** after a tab tap, the other tab shows a grey box; after the chevron back from Preamp, neither
     does. Not yet compared with qemu or the Q2.
  8. **Previous as back is inconsistent** (the user, after the pass): with Knob: Navigation, Previous goes back on
     some screens and not on others, and not every time: the user found it on Playback Setting's Channel Balance and
     Crossfade pages. In the pass it went back from Display setting and the Q2 Pod app. With Knob: Volume, Previous
     is a media key by design (the PEQ stays, `boot.py`'s `eq_previous`), so the Knob setting is checked first.
  9. **Two back buttons, and a small one** (the user, for the visual pass): some pages show both the bar's chevron
     and V2.1's bigger navbar back (Now Playing's `<` below the bar). The chevron is hard to hit, more so with a
     case on. That is acceptable where Previous goes back (finding 8). Pages where the knob doesn't navigate, such
     as Now Playing, need a prominent back button.
- Wi-Fi dropped once ("No route to host"); the tap had landed, and a shot before the next tap confirmed the page.

## 65. The V039m findings: Previous on slider pages, the lock screen in Light Mode, the PEQ's tab card (Nov 6)

On `feature/m1-ipod`, before Phase 4.3. Section 64's device pass left findings 5, 7 and 8 unplanned; the user chose
to clear all three first. Each was reproduced in qemu on `g2` (`V039m`) first.

**8. Previous as back** (fixed).
- **The cause:** Previous's Back sat inside `knob_nav_active`, which passes only on a context page (`contexts.inc`,
  `m1plus_contexts.inc`). V2.1's slider pages are none: `balance_page`, `bootvol_page` (Startup Volume, and the
  payload's Crossfade, built on it), `maxvol_page`, `brightness_page`, `btvolume_page` and
  `screensaverabout_page`. There the knob keeps the volume by design, and Previous stayed Previous track. Display
  setting and the Q2 Pod app are contexts, so the pass's checks there went back.
- **In qemu:** with Knob: Navigation, Previous on Max Volume left the page as it was.
- **The fix:** `knob_gate` holds the shared tests (Navigation, `usable()`, not Now Playing, not Bluetooth receiver
  mode). `knob_nav_active` adds the context test, for the knob's turns and press. Previous's Back now asks
  `knob_back_active`: a context, or a page with a back button (`back_of`), except Now Playing's enlarged art
  (`bigcover_page`), which keeps Previous a media key, as Now Playing does. The knob's turns are unchanged: the
  slider pages keep the volume.
- **Tests:** `patch.py`: Previous clicks the back button on all six slider pages, where the knob still turns the
  volume, and the volume dialog (no context, no back button) keeps it a media key. `boot.py`: with Knob:
  Navigation, Previous leaves Max Volume and Default Vol (`maxvol_previous`, `bootvol_previous`); on `g2` the first
  fails, "not back at slider_playset". Playback Setting reopens where its list was scrolled, so the step scrolls it
  back to its start first. The walk's budget is 260 s, from 210.

**5. The lock screen in Light Mode** (fixed).
- **The cause:** Light Mode flips every neutral colour, the style hooks' and the payload's own (`ui_ink`), and the
  image hook flips white glyphs. Nothing exempted the lock window, so its white clock, date and `>>>` turned to ink
  over the wallpaper. The percentage is green or red only while charging or low.
- **In qemu** (`[IPOD] LIGHT=1`, the Large clock, `q2pod:graphite`): the clock, the date and the `>>>` were ink.
- **The fix (M1 only):** `lockscreen_init` hands the window to `ipod_lock_dark`, and `ipod_light()` reads 0 until
  its `EVT_DESTROY`. The images cached in the other mode are dropped as it opens and, on a timer after the destroy,
  as it closes, as Light Mode's Auto switch does (`light_apply`). `st.lock_win` is the last field of `scratch_t`,
  so no other field moves. The Q2's code is shared and probably has the same fault; the Q2 build is unchanged.
- **In qemu:** the lock screen is white on Graphite in Light Mode, and Home after the unlock is light again with its
  icons flipped.
- **Tests:** `patch.py`: in Light Mode the lock window reads dark, its percentage paints white, the image cache is
  dropped once at the open and once after the destroy, and `ipod_light()` is 1 again; with Light off nothing is
  dropped.

**7. The PEQ's tab card** (fixed; the user's choice).
- **The cause:** it is the Q2's focus card. `tab_to` puts the wheel on the tab bar after a tap as after Centre, and
  `tabs_paint` marks the other tab, which Centre would open. On the M1 with Knob: Volume nothing can move that
  focus.
- **In qemu:** after the walk's `advanced` tap, Simple's card was `333333`.
- **The fix:** `tabs_paint` draws it only where `peq_focus_shown()`: always on the Q2, and on the M1 while the knob
  navigates (`ringnav_knob_nav`, Knob: Navigation). The tap's behaviour is unchanged.
- **Tests:** `boot.py`: after `advanced` (Knob: Volume), Simple's card area is black.

**Gates** (build `work/phase4/4.3/a2`, `V03Bm`), run serially:
- `build.py --build`; `patch.py` (894 in 13 gaps, none unlisted);
- `boot.py` plain 3 of 3, `--home-menu` and `--media`;
- `playback.py`, `m4b`, `id3`, `headset_io`, `ldac`, `bluealsa` and `ports.py`;
- `q2compare.py 1.5.9 --suites`: `update.tar` byte-identical, 33 suite runs passed.

`fndiff.py` against `g2`: 8 changed and 5 added, of 1276. The added are `knob_gate`, `ringnav_knob_nav`,
`ipod_lock_dark`, `lock_images` and `lock_gone`. The changed are the intended `knob_nav_active`, `ringnav`,
`ipod_light`, `lockscreen_init` and `peq_paint`. `draw_spaced`, `paint_battery` and `ringnav_about` keep their
instruction bytes: only a constant-pool label's number (`$CPI305_0` to `$CPI309_0`) or a relocation record differs.

## 66. Phase 4.3: the settings pages (Nov 6)

On `feature/m1-ipod`, per the plan's Part B (the user's choices of Nov 6):
- the title bar hidden, as on the Q2, with the chevron's tap wider;
- six 72 px rows;
- each sub-page row landing with the item that makes it work.

**The audit** (pinned in `test/m1plus/build.py`):
- **The layout slot:** V2.1's `list_view` layouter (`children_layouter_list_view_create`, 0x60b79c) uses the vtable at
  0x9047a0, whose layout slot 0x9047a8 holds 0x60abb0.
- **The rows:** V2.1's settings rows have no inner button. A `list_item_style` item holds its children, centred on a
  60 px body in a 64 px row:
  - a 40 px icon at 12,10;
  - the label at 60,20 (12,20 without an icon);
  - trailing images ending at x 308: a 57x28 switch at 251, `right_arrow` at 295, a 26 px tick at 282.

  The builders make them 0 high (the list's default) or 64. The pins are the `li` words at six builders.
- **The icons:** V2.1's 43 square 40 px `pset_`, `sset_`, `system_` and `playset_` icons, already `SET_ICON`, are
  hashed in `m1plus_ipod.json`'s `settings_icons`. Several are red discs (System Update, Display).

**The pages** (`tools/m1plus_ipod.py`):
- **The rewrite:** `ipod.settings_page` is the Q2's `NAVBAR_ONLY` branch, factored out, and the Q2's pages come out
  byte-identical. 32 of V2.1's 33 `navbar_only` pages lose their `navigationbar_view`: hidden and disabled, its
  return button still enabled. A disabled bar takes no taps, so a tap at the top of the first row opens it.
- **The lists:** each list sits `SET_TOP` under the bar in Minimal (flush in Classic) and holds `SET_ROWS` 6 of
  `SET_ROW` 72. V2.1's scroll view and bar have fixed heights, so they take the list's (the Q2's follows, h=100%).
- **The Lock Screen page** keeps its title bar, which holds its on/off switch.
- **Date & Time and Power** are slide pages. Each slide is rewritten with its own bar, and the standby slide's list
  stops above the slide indicator (five rows).

**The code:**
- **The layout slot:** `patch_code` points it at `ipod_list_layout`, the manifest's one `compact_code` change.
- **The row mapping:** `set_button` takes a V2.1 row as its own button until a custom prop (`_set_row`) marks it
  mapped. Only rows V2.1 made are taken (64 high, or 0 and laid out at 72), as the Q2 leaves another builder's rows
  alone. `set_row` lines the trailing images up by their right edges.
- **Back:** `back_of` searches a hidden `navigationbar_view`, so Previous and the chevron click the page's own back
  (`on_back_onclick`). The chevron's tap is `BAR_BACK_HIT_W` (64) wide, and in Minimal it reaches `SET_TOP` into
  the page. The image stays 32 px.
- **Display:** the Q2's `ringnav_display` runs on the M1, with its icon and view names per model, and
  `m1plus_nav_display.c` is retired. After V2.1's four rows come Appearance (Theme, Light Mode, Accent, Battery),
  Coverflow (Artist Albums, Coverflow Sort, Refresh) and Controls (Smart Awake, the knob's two rows).
- **Theme's preset on the M1:** it leaves Corners and Home alone, and skips `np_theme` (Now Playing is V2.1's until
  4.6).
- **The icons:** the image hook's `SETTINGS_ICON_NAMES` now lists V2.1's icons, which keep their category colours
  under every accent.
- **Kept:** `m1plus_nav_rows.c`, `m1plus_nav_audioset.c` and `m1plus_nav_sysset.c` (see ipod-ui 4.3).

**Seen in qemu** (Classic, as `boot.py` runs it):
- six complete rows, icons at 28 and text at 80;
- the chevron and Previous going back from list pages, both slide pages and the slider pages;
- the payload's Playback rows mapped like V2.1's;
- Display's three sub-pages.

For the visual pass: labels now run from 80 to 268, 32 px narrower than V2.1's. Long ones scroll, as V2.1's
"Atmosphere Lamp Settings" already did ("Resume Songs: 30 min"). An iconless row's text starts at 22, not 20.

**Tests:**
- **`build.py`:** the slot, row and icon pins; the built pages' bars, back buttons and list geometry; the
  `SET_*` fit; one proven failing pin.
- **`patch.py`:**
  - the chevron's tap edges in both themes;
  - the M1's Display sub-pages and Theme's preset;
  - the settings icons' colours under each model's names.

  The 4.3 gap group is gone: the checks that pass left it, and the rest drive the Q2's row shape and wait for Phase 5
  (`Display and settings scenarios on V2.1's rows`).
- **`boot.py`:** past System Setting the walk is the patched demo's alone, on the 72 px rows, with the chevron (its
  far edge once) as the settings pages' back, and the knob row through Controls.

**Gates.** Every commit was built and checked by `build.py`, `patch.py` and the plain walk. The full set ran three
times, serially: on `b1` (the audit), `b5` (through the chevron) and `b8` (`V03Jm`, the last code commit). Each run:
- `q2compare.py 1.5.9 --suites`: `update.tar` byte-identical, 33 suite runs passed;
- `build.py --build`; `patch.py` (870 in 13 gaps on `b8`, none unlisted);
- `boot.py` plain 3 of 3, `--home-menu` and `--media`;
- `playback.py`, `m4b`, `id3`, `headset_io`, `ldac`, `bluealsa` and `ports.py`.

`b1`'s `--media` failed once (`books_back`) while other qemu walks ran beside it, and passed when rerun alone: the
walks share the CPU badly, so they run one at a time.

`fndiff.py` against `a2` (`V03Bm`, on the device): 9 changed and 4 added, of 1280.
- **Changed:** `back_of`, `ipod_list_layout`, `set_button`, `settings_list` (`SET_ROW`), `ringnav_display`, and
  `ringnav_input` and `ringnav_dispatch`, which inline the chevron's tap and `back_of`.
- **Added:** `setting_click`, `setting_text`, `display_open` and `keep_selected`, reachable on the M1 now.
- **Unchanged in code:** `draw_spaced` and `ringnav_about` differ only in a constant-pool label, as in section 65.

## 67. System Setting in the iPod order (Nov 7)

On `feature/m1-ipod`, Part C of `.plan/phase4-3.md`, after the 4.3 device pass on dev 39 (`b8`, `V03Jm`) found no
defects. The user's order (Nov 6): the Q2's rows by role, then V2.1's extras, then maintenance, with About last:

1. Wireless Setting, Network Service, Display setting, Idle, Buttons lock, Date and time, Language, In-Vehicle mode;
2. Boot to (only with Rockbox on the card), App Store;
3. Double Tap to Turn On, Screen Rotation, Theme;
4. System Update, Reset settings, Formatting Card, About.

The M1 has no Key tone row.

**The audit** (pinned in `test/m1plus/build.py`):
- **The rows:** V2.1's builder (`systemset_sysset_page_init`) makes a row per `syssetMenu` entry, 0 to 14 (15 with
  `sset_prove` when the language is 3). Each row draws the icon `get_systemset_showinfo` copies. That comes from one
  of two tables, picked by a GPIO, which differ only in Double Tap's icon (`sset_tswake` or `sset_doublewake`).
- **The names:** Buttons lock is `sset_keylock`, not `sset_screenlock`.
- **The click:** each row is named by its menu index, and its click (`0x4ad7b0`) reads the name back with `atoi` and
  indexes `syssetMenu`. A restacked row keeps its click, so no click depends on a row's place.

**The code** (`patch/m1plus_nav_sysset.c`):
- `sysset_ipod_order` replaces `apps_before_update`. It takes a role table of V2.1's icon names in the order above,
  and restacks the list once, after the payload's rows are added.
- **The payload's rows** are matched by pointer, not by icon: App Store draws `system_update` as Update does, and
  Boot to draws `sset_powermanager` as Idle does. `ringnav_systemset` takes each as the list's last row right after
  adding it, and hands both to the seam.
- **Unknown rows:** a row matching no role (`sset_prove`, or a later firmware's) goes after Theme, so it is never
  lost.
- **The Q2:** the shared `reorder` still takes the Q2's row ids and returns at once on the M1. The Q2 build is
  unchanged.

**Tests:**
- **`build.py`:** the two icon tables, `syssetMenu`, the click's `atoi`, and the role table's names against the
  tables.
- **`patch.py`:** `boot_row` builds V2.1's rows with their icons, `sset_prove` among them, and checks the order with
  and without Rockbox. App Store's and Boot to's clicks still reach their handlers.
- **`boot.py`:** Display is now the third row (`display` taps row 2), and the list's end is System Update, Reset,
  Formatting Card and About.

**Gates** (`c1`): `build.py --build`; `patch.py` (870 in 13 gaps, none unlisted); `boot.py` plain.

`fndiff.py` against `b8`: 4 changed, 2 added and 1 removed, of 1281.
- `ringnav_systemset` changed, `sysset_ipod_order` and `last_row` were added, and `apps_before_update` was removed.
- `draws_image` is unchanged in source but inlined differently.
- `draw_spaced` and `ringnav_about` differ only in a constant-pool label, as in section 65.

## 68. Phase 4.4: compact Library, holds and search (Nov 7)

The V2.1 library audit and 64 px stock lists landed in `27de9cd`, `0ea2b69` and `73fc9f3`.
The remaining implementation extends that layout to the payload's pages:

- **Rows:** shared page-row helpers replace `m1plus_coverflow_rows.c`; payload lists use 64 px pitch,
  the shared white caption and grey metadata styles, and V2.1's small trailing chevron. The old
  `PAGE_ROW_*` geometry is retired. `ROW_*` remains for settings rows and the Q2 Pod menu (Home, 4.5).
- **Hold Return:** V2.1's AWTK key-long at 1000 ms opens Now Playing (or Home with Hold Return: Home).
  Previous is Back only in Knob: Navigation; Home's grid and Now Playing keep stock's hold.
  A latch consumes the hold's release. The status-bar chevron also supports a hold, in either knob mode;
  moving beyond the pull threshold cancels its timer. Controls exposes Hold Return before Knob.
- **Playlist hold:** numeric playlist rows open `QM_PLAYLIST`; More… opens the editor. New, Import and
  the Add to Playlist picker are excluded.
- **Search:** a pull on the payload Library or a V2.1 library list opens V2.1's `search_page` through
  `stock_search` at `0x523304`. Internet Radio keeps its own search.
- **Media:** tests enter Photos, Books, Videos, Podcasts and Audiobooks through `library_open`.
  Photos and Books use the status-bar chevron rather than an overlay back button.

**Remaining M1 branches in coverflow.c:** the one stock cover mutex, native touch path, Q2 Pod entry and
back destination, and Home card binding preserve M1 features or ABI differences. The title's back-button
clearance is retained until Home/title layout (4.5). The alternate row styles and album-caption exception
are removed. Continuous carousel physics remains a separate unported feature.

**Verification:** the Q2 comparison passes all 33 suites with a byte-identical `update.tar`. Playback, M4B,
ID3, headset I/O, LDAC and Bluetooth silence/DROP checks pass. Moving the new chevron timer state to the end
of navigation state keeps the function diff against `b8` to 18 changed, 4 added and 2 removed; these include
System Setting's order, compact rows, holds and search. The port report classifies all 662 entries.

The playlist-picker regression now checks that Add to Playlist returns before generic song hold handling.
A stale boot-walk coordinate now taps Knob below the new Hold Return row. The expanded media walk adds the
Library steps' settling time to its observation budget and explicitly exercises pull to search and Back.

Two real input defects found in the emulator are fixed and covered by focused MIPS regressions:
- The chevron consumes its press before stock dispatch, so AWTK never sets its pointer-pressed flag. Its
  timer uses its own press state; moving or aborting cancels the timer.
- A window switch can filter Previous's held release before the navigation hook. The low-level input hook
  keeps the latch armed through stock dispatch, then clears it even if stock skipped the navigation hook.
  The next short Previous still goes Back. Both orientations are covered.

The final build, `work/phase4/4.4/final4` (`V041m`), passes the build audit and full MIPS run: 1,820 scenarios,
with 783 expected failures in 12 later-phase groups and no unlisted failures, stale entries or passing gaps.
Playback, M4B, ID3, headset I/O, LDAC, Bluetooth and the port report were rerun on this exact image and pass.
All three emulator walks (plain, Home-menu and media) pass on this exact image. The media
walk verifies both holds followed by normal Back, Playlists, Long Songs, Books, Photos, Coverflow, Streaming,
pull to V2.1 search and Back, and Shuffle. QEMU validates Photos navigation but cannot decode the fixture
images; actual PNG rendering was verified in the hardware pass below.

Four fixtures using Q2 Return/window-manager or pointer dispatch ABI move to Phase 5, with 181 Games checks
in 4.8. No 4.4 gap groups remain.

`graphify update .` refreshed the AST graph.

**Device pass (Nov 7, 1.5.9 dev 57 / V041m): passed, no defects observed.** The installed demo SHA-256
matches `final4` exactly; the pre-update demo matched `b8`, the function-comparison baseline. The 17 System
Setting roles are in order with About last; each moved row opens its own page or toggles its switch, and
Boot to and App Store work. Reset/format were checked only up to their page or confirmation.

All Songs, Albums, Artists and Folder show seven compact rows in Minimal and Classic. Previous release,
Previous hold in Navigation, the following short Back, chevron tap/hold in both knob modes, and Hold Return:
Home all work. Pull-to-search works on Artists and the payload Library and returns correctly. A temporary
playlist's hold opens the queue menu; More opens its editor. The temporary playlist was removed afterward.
Podcasts/Audiobooks open their folders; Photos decodes the existing PNGs and swipes correctly; the existing
EPUB renders within the screen margins. Captures and the detailed checklist are in
`work/phase4/4.4/device-pass/`.

The temporary Home cards were removed, Controls and Minimal restored, and Screen Off returned to 1 minute.
The original config and Rockbox boot-target files were restored byte-for-byte and synced; their hashes still
matched after an idle cycle. Backups remain in `work/phase4/4.4/device-before/` and on the card as
`.q2/config-pass-V041m.ini` and `.q2/boot-target-pass-V041m`. The previous card-root image is preserved as
`.q2/update-pre-V041m.bin`.

## 69. Phase 4.5: the portrait iPod Home (Nov 7)

The plan is `.plan/phase4-5.md`; work paused once (`docs/m1plus-phase4-5-status.md`) and resumed the same day.

**Entry pages** (`patch/m1plus_nav_library.c`). V2.1 has no Library or Streaming page: its Home grid held both
as cards. `library_open` lists upstream's rows in upstream's order with V2.1's own categories bound to its Home
card click (`m1_home_click`, `0x533b80`) by its Home ids, then Composers, the card's media, CD Ripper and Update
Local Music. `streaming_open` lists native Tidal and HiFi Music, then Spotify, Soloify, the card apps, Internet
Radio, AirPlay and Configuration, with the existing visibility keys. The ids come from V2.1's own table
(`get_homemenu_showinfo`, `0x97c940`): the paused work had Genres and Composers swapped and bound Tidal to the
CD ripper (id 15); the tests now read the table.

**The asset** (`tools/m1plus_ipod.py` `home_page`). V2.1's `home_page.bin` is a gesture view holding the grid,
its dots and the playing strip, then the serial-error label. The rewrite keeps the label (last, over everything)
and puts the Q2's Home in the gesture view's place: the art (`img_homeart`, 320x200), the main and Settings lists
(64 px rows, literal labels: V2.1 translates none of them), and a portrait carousel (290 px cards, 190 px art from
V2.1's own Home icons, arrows drawn at build time).

**V2.1's initializer and refresh** stay. Their returns with the grid gone are pinned (`m1plus_ipod.json` `home`):
the grid builder (`0x534064`) finds no `home_sview`, the strip's title and cover refreshes find no labels, and the
init's visit binds the grid's swipe only on `app_gesture`. Its pointer-up handler (`0x53439c`, Now Playing for a
release below y 415) is not bound. Its boot resume is `ringnav_boot`'s: the queue starts paused through
`start_player` (V2.1's `player_start`, now an alias) and Home stays; car mode keeps Now Playing.

**Layouts** (`patch/coverflow.c`, M1 seams; the Q2's `update.tar` is unchanged). Split: the art across the top, the
menu under it to the window's foot, scrolling; Full: the menu from the top; both full width (Full's chevron shift).
Carousel: the cards and arrows, the menus hidden and insensitive. The payload binds every row, card and arrow
through `home_click`. Settings opens Playback and System from every layout; the status bar's chevron shows while it
is open, and the chevron or Previous (Knob: Navigation) goes back to the menu it came from, its row or card kept.
On Home's own menu Previous stays a track key. Appearance has Home; Controls has Shortcut, which offers Favorites,
Shuffle, Rated Albums, Artists and Albums (no Rockbox or Games on the M1; a stored one reads as Favorites, kept until
changed). Shortcut paths are V2.1's (`LOCAL_UI`).

**Art.** The shared pan at the M1's panel: `DRIFT_TEXELS` is four panels (256,000), the player cover table is
V2.1's types (2 embedded, 3 and 5 the folder's or downloaded), `g_lastcover_url` is V2.1's `savecover_path` (its
cover thread writes the track's path after the files, `0x4df1a0`), and `image_manager_unload_bitmap_by_name` is now
V2.1's `image_manager_lookup` then `image_manager_unload_bitmap`. Missing art falls back to the Coverflow cache, then
the placeholder (`default_album_home`, shipped at 320).

**A V2.1 defect found in QEMU.** V2.1's `image_base_on_event` (`0x654444`) sets an image's press on pointer down and
clears it only on an abort, not on the clicking release. After a row had opened its page, a fling starting on the
art (which takes no touch, so nothing grabs) and released over that row opened it again. `home_click` ends the
image's press with V2.1's own abort before going on; the media walk's `art_fling` step covers it.

**Retired:** `m1plus_coverflow_home.c`, `m1plus_nav_home.c`, the grid's state, offsets and imports
(`view_create`, `slide_indicator_set_max`, `slide_view_set_active_ex`, `pdeq_choicemenu`), the Q2 Pod card's icons,
the Library's interim Coverflow and Streaming rows.

**Tests.** `patch.py`: `m1_entry_pages`, `m1_home_init` (V2.1's Home routines on the asset; the bindings and their
table; the abort), `m1_home_modes` (every layout in both themes, Settings and Back from each, knob and Centre,
carousel turns and arrows), the shared art and pan scenarios at the M1's panel and cover types, boot resume at
V2.1's addresses, and the M1 Display test with Home and Shortcut. No 4.5 gap group remains: the shared Home list
checks pass; the Q2 Display page's Home rows move to Phase 5 (its fixture), and one wheel-timed confirm to 4.8.
`boot.py`: stock is the startup control; Home is checked for itself (the accent bar on Now Playing, Split's art);
the plain walk is Full and reaches every page through Home's rows and Settings list; the media walk is Split
(Library, Folder, Coverflow, Streaming, Settings, the art fling); `--home-menu` compares the same build with and
without saved V2.1 cards. The build audit pins the Home edits and refuses a damaged pin.

**Verification:** the Q2 comparison passes all 33 suites with a byte-identical `update.tar`. The final build,
`work/phase4/4.5/h6` (`V04Hm`, dev, with q2remote; update SHA-256 `dae62c65…4aa4403`), passes the build audit
and the full MIPS run: 1,840 scenarios, with 691 expected failures in 10 later-phase groups and no unlisted
failures, stale entries or passing gaps. All three emulator walks (plain, Home-menu and media) pass on this exact
image, as do playback, M4B, ID3, headset I/O, LDAC, Bluetooth and the port report (661 entries, each classified).
The function diff against dev 57 (`work/phase4/4.4/final4`) is 66 changed, 9 added and 6 removed. The removals are
the grid (`home_card`, `home_card_again`, `home_slides`, `ink_canvas_fill_rounded_rect`), the Library's interim
Coverflow row (`coverflow_row`) and the `player_start` shim, now an alias. The additions are Home's bindings and
pages (`home_bind`, `home_click`, `home_page`, `home_playing`, `home_arrow`, `home_carousel_show`,
`coverflow_home_sets`, `m1_native_row`, `streaming_open`).

Three test faults surfaced on the final image; none was in the payload:
- `test/coverflow.py`'s host build of `coverflow.c` lacked a prototype for `pointer_event_init`, which
  `home_click` calls on the M1.
- `m1_home_modes` built the carousel from the asset without what `slide_menu_create` sets: its index read
  leftover memory (48) and stock's scroll-done commit found no child array. The fixture now sets both, as
  `Machine.page` does, and mocks the animator's start and pause so the machine's slide animator moves the cards.
- The media walk's `shuffle_again` compared against a capture with no selection, but the press that reopens
  Shuffle selects its first row. The step now checks that a page opened; the Shuffle Songs step after it is
  unchanged.

Home review sheets (`test/m1plus/home_sheets.py`, a new capture tool; `work/phase4/4.5/h6-sheets/home-minimal.png`
and `home-classic.png`) show each layout in both themes, from Home through the knob's walk, Settings, Playback, and the chevron back to the row or card it left.
Two cosmetic points remain for the aesthetics pass: the Split knob walk leaves the top row clipped, and Classic's
Settings card is grey where the other cards take the accent.

**Device pass (Nov 7, `V04Hm` flashed by the user through the TF card update; the installed `release/bin/demo`
matched `h6`'s manifest, `04f6b43b…`).** Over q2remote, with Screen Off set to Off for the pass. Screenshots:
`work/phase4/4.5/device-pass/`. Passed, with the findings below. Nothing was fixed during the pass.
- **Split, Minimal:** every Home row opened and came back to the row it left: Now Playing, Library (Albums
  opens), Coverflow, Folder, Favorites, Streaming (all eight rows scroll; Podcasts, Internet Radio, AirPlay,
  Configuration, File Browser and Soloify open; Tidal and HiFi Music open their login pages) and Settings (Playback
  and System open). Back from Settings by the status bar's chevron and by Previous, and from Playback and System.
  The art follows the track at the same cache filename (five tracks).
- **Full, Minimal and Classic:** every row, touch and knob, with Back to the row it left. **Classic Split:**
  Settings, Streaming and Back.
- **Carousel, both themes:** seven cards (Now Playing, Library, Coverflow, Folder, Favorites, Streaming, Settings),
  each opened with Centre and returned to its card by the chevron; Settings and its Back; a swipe and a card tap;
  the knob wraps.
- **Knob: Volume** (Carousel): a detent opens the volume bar, the next changes it, cards stay put; touch swipes and
  taps; Centre locks the screen, as in stock. Knob: Navigation walks every list and the carousel. The Shortcut row
  cycles Artists, Albums, Favorites, Shuffle and Rated Albums, and the Carousel card follows its label.
- **Reboot** (`reboot` from the shell): Home returned in Split and Minimal with the art up. The art is the saved
  resume track's, as a shell reboot is not a power-off.
- **Restored:** Screen Off to 1 min through the UI (`LIGHTTIME=3`), the configuration byte for byte (`0c2eac84…`;
  the pass had added `HOME=0` and `SHORTCUT=3`), the boot target to `rockbox` (`dca2f95b…`), and the volume to 21.
  The card keeps `V04Hm` as `update.bin`, and `V041m` as `.q2/update-V041m.bin`.

Findings for the fix plan (none blocks the phase):
1. Back from the Tidal and HiFi Music login pages goes to Home, past Streaming. The other Streaming pages return
   to it.
2. The Settings list's first selection differs: System on the first open, Playback after a reboot, then the last
   used.
3. The Carousel's Shortcut card takes the Shortcut's label but keeps the Favorites heart.
4. Three detents in one q2remote call moved the carousel one card (stock's tick filter); a real knob's rate is
   untested.
5. Cosmetics for the aesthetics pass: the Split knob walk clips the top row (seen on the device), Classic's
   Settings card is grey, and Classic's settings icons take different colours.

Not covered: Knob Up: List Down, car-mode boot resume (the emulator walks cover it) and a cover-less track.

`graphify update .` refreshed the AST graph.

## 70. Phase 4.5: the device-pass fixes and a second pass (Nov 8)

The plan was `.plan/phase4-5-fixes.md`, one item per commit with its test.

1. **Tidal and HiFi Music login Back** (`698976fd`, `a8ab1ec7`). Back from either login returns to Streaming on its
   row, by the page's button, the status bar's chevron and Previous. HiFi's login opens under AWTK's input-method
   keyboard, its own window, so the chevron and Previous had been a Return in the keyboard; `back_window()` now acts on
   the page under it.
2. **The Settings list's first selection:** no fix (`34dae142`, a test). The Q2 does the same: the list keeps its own
   selection for the Home window's life (Playback on the first open, then the last used). The device's "System first"
   came from the Screen Off change made through System before the pass. `m1_home_modes` pins it in all three layouts.
3. **The Carousel's Shortcut card** (`b6f9945d`, `8ef0a607`). It no longer keeps the Favorites heart. It draws V2.1's
   own Shortcut icon (the arrow-in-box glyph on the accent disc, grey in Minimal), whatever the Shortcut is; the
   caption names the target.
4. **q2remote `knob N [--step-ms MS]`** (`423e8bcd`). The plan took the old `knob` for zero-spaced; it already put
   20 ms between a press and its release, about 45 ms a detent. The default is now 40 ms and a pace is a flag.
5. **Cosmetics** went to the aesthetics queue (`m1plus-ipod-ui.md`).

**Build `V04Om`** (`work/phase4/4.5f/a7`, update SHA-256 `45b7ffc2…`, from `423e8bcd`) passed every gate: the audit,
the MIPS suite (691 expected failures in 10 later-phase groups), the boot, Home-menu and media walks (with the Tidal
and HiFi Back steps), playback, M4B, ID3, headset, LDAC, Bluetooth, the port report and the Q2 comparison (all 33
suites, `update.tar` byte-identical to 1.5.9's).

**Device pass (Nov 8).** The user flashed `V04Om` through the TF card update; the installed `release/bin/demo`
(`f27e607d…`) matches `a7`'s manifest. Over q2remote, Screen Off set to Off. Screenshots:
`work/phase4/4.5f/device-pass/`.
- **Login Back:** Tidal and HiFi Music, each by the page's button, the chevron and Previous, returned to Streaming.
- **Settings' first selection:** fresh after a reboot, Playback in Split (touch), Full (knob) and the Carousel (knob).
  Choosing System, Back and reopening gave System, by the other input; Back from Settings kept the Home row or card.
- **The Shortcut card:** the new art in both themes across all five values (Favorites, Shuffle, Rated Albums,
  Artists, Albums), the caption following. Minimal's card is grey, Classic's the accent blue.
- **Knob pace** (5 detents a turn, `--step-ms` as shown; cards or rows moved):

  | `--step-ms` | 0 | 20 | 40 | 80 | 150 | 200 | 250 | 400 | 600 |
  |---|---|---|---|---|---|---|---|---|---|
  | Carousel (7 cards), two turns each | 5, 1 | 1, 1 | 1, 1 | 2, 2 | 3, 3 | 3, 3, 3 | 5, 5 | 5, 5 | 5, 5 |
  | Full list, down and up | 5, 5 | 5, 5 | 5, 5 | 5, 5 | 5, 5 | | | | |

  The list counts every detent, even in one write. The Carousel counts only those at least about 200-250 ms after the
  last one that moved it; this is not an artifact of the tool. Whether it is stock's tick filter or the card animation
  is not established. The user judged it not an issue: the physical knob does not turn that fast.
- **Knob Up: List Down** flips the direction: on the Full list a detent that went up now goes down, and on the
  carousel the cards reverse.
- **A cover-less track** (a generated WAV on the card, since every album has art): Split's art shows the grey disc
  placeholder, and Now Playing shows one of V2.1's default covers (a different one each play). The carousel's Now
  Playing card is the generic note icon whatever plays.
- **Vehicle mode** (confirmed by the user by hand, not driven over q2remote): with it on, unplugging the charging cable
  starts a countdown and then shuts the player off, and plugging the cable back in boots it, and the boot resumes
  into Now Playing.

Seen, not changed:
- Switching the theme to Classic and back to Minimal reset Minimal's accent from Ivory to Graphite (`MINIMAL_ACCENT`
  7 to 0). Whether the Q2 does the same is unchecked.
- After a single-track queue ended (the WAV, seeked to its end), playback went on to another track: Sample Track in
  `ZZTest`, then the last Vergecast episode.
- A mistaken tap opened Playback's EQ page and its taps landed on it (Off, 0 dB shown); `peq-active` was rewritten at
  that moment and its earlier content was not saved.
- The display page's clipped label is in the aesthetics queue.

**Restored:** Screen Off to 1 min through the UI (`LIGHTTIME=3`), the configuration byte for byte (`f132ba43…`; the
pass had added `HOME=0` and `SHORTCUT=3`, and Minimal's accent), the boot target to `rockbox` (`7c538425…`, switched to
`q2pod` for three reboots), and the volume to 21. The test WAV was removed. The card keeps `V04Om` as `update.bin` and
`V04Hm` as `.q2/update-V04Hm.bin`; the playing queue is now the Vergecast, paused.

**Item 4's outcome:** closed by the user. The Carousel's loss is real in a burst, but the physical knob is slower than
any pace that loses detents, so the current setting stays and no fix is planned.

`graphify update .` refreshed the AST graph.

## 71. Phase 4.6: Now Playing on V2.1's pages (Nov 8)

The plan was `.plan/phase4-6.md`, on branch `feature/m1-ipod`, from the device-passed `V04Om`. Commits, one an item:
`59dd3a93` (names), `2c3ff785` (the iPod page), `e9566167` (Centred), `5fd095ec` (the big cover), `1827e975` (the volume),
`3dc1eb0c` (Spotify's page), then the tests and this record.

**What changed:**

1. **Name seams.** The shared hook looked up V1.32's names, so on the M1 it found no cover, big cover art, lyric page, dots,
   More or volume bar, and V2.1's page ran alone. They are `VIEW_*`/`ICON_BIGCOVER` in the device includes.
2. **The iPod page** (`tools/m1plus_ipod.py playing_page`). V2.1's tree stays (`app_gesture` > `view_local` + `view_dlna`) with its
   transport row: a top row with a 48 px `btn_return`, the position, the HR badge, the heart and More; the art slide holding a
   208 px art, title, artist and album; the dots, the bar at V2.1's x and width, and the times. The chevron hides on the page. The
   Theme preset applies again (Minimal's album capitals and bar). The controls are `ipod.quiet_icon`'s treatment of V2.1's own `p_*`.
3. **Centred Now Playing** opens V2.1's own page, emitted as `playing_page_stock.bin`, with the iPod's bar, marquee holds, the
   page's black and lyrics across their column. Its column is already the screen's width, so full-screen lyrics only reach the dots.
4. **The big cover.** `bigcover_page_init` is hooked (the port report's row is gone) and the page is the Q2's: full screen, a 320 px
   square, a shade and title on its foot. `BC_IDLE` is V2.1's word (`0x97ccd0`), reset 20, through `BC_IDLE_T`.
5. **The volume.** The dialog is full screen and clear, and `vol_paint` draws the band over Now Playing's bar and times and the panel
   elsewhere. The band follows its widgets through their parents, since Centred's times sit above its bar in the column.
6. **The Spotify page**, for Spotify and Soloify: Now Playing's positions (`SPOT_*`), its own back, V2.1's transport row (Previous,
   Play and Next send the keys' commands; Queue and Mode open the browser's levels; Mode's icon is static), a touch on the bar that seeks
   (an invisible slider, which grabs the drag itself), the knob's scrub, the band, and Previous a media key. Radio keeps its stack through
   `RADIO_*`. Heart, More, lyrics, info, the visualizer and the big cover stay out: neither backend's contract has them.

**What the audit of V2.1 found** (the plan's open questions):

- **All 38 `widget_lookup`s of Now Playing's code recurse** (`playing.recursive_lookups`), and the heart, More and transport bind in a
  `widget_foreach` visit, which recurses, so widgets can change parents.
- **`getx_by_playtime`'s A-B dots** are 296 x position / length + 12, at y 364 (`playing.ab_dots`). The layout keeps them: no code edit.
- **Cover types differ from the plan's "type 3":** on V2.1 3 is the folder's, and no cover is **4**, its own `random_cover%d`, which stays.
- **V2.1 has no tap that opens the big cover**, only Enlarged Art's countdown. `np_art_click` binds the art (`clickable`), as the Q2's stock does.
- **V2.1's big cover refresh shows the artist each time** (`0x52958c`), and the volume's refresh shows `img_vol` (`0x47d78c`), so these stay
  transparent rather than hidden.
- **The volume's openers:** the knob and keys pass context 1, the strip. `on_wm_tsup_fun` passes 2, `view_page2`, V2.1's full VOLUME page, for any
  pointer-up in x 80..270 and the top 42 px, on every window: it is a window manager handler. A tap on the strip's top 30 px switches to it too. That page
  stays V2.1's. **New code edit:** the 42 becomes 30 (`playing.status_tap`), or the top row's heart and position would open the page as well.
- **The `y=360` move the plan feared is another dialog's** (`0x47e560`, bound at `0x47e7c0`). The volume init only moves to 0,0 (`playing.volume_init`).
- **`view_tidalinfo` is never created:** `playing_choiceshowpage` only destroys it if found, so its Tidal branch is harmless on the rewrite.
- **V2.1 draws an unknown style as the widget's default**, so `s_ipod_progress` kept the slider's `rounded_*` thumb until each state's icon was emptied.
- **`btn_imgrandom_style` is only in `styles/playing_page.bin`,** which a payload page doesn't load (the suite's theme check caught it), so Spotify's Mode
  draws `p_random` itself.
- **`toolsTimeItoa` pads minutes on V2.1:** `-02:05`, not the Q2's `-2:05`.

**Tests.** `test/m1plus/patch.py` moved onto V2.1's names and the knob: all 268 of Now Playing's and the big cover's gaps pass, and 5 others with them
(4 of iPod UI assets, 1 of Display's). Known gaps went from 691 at the start of the phase to 418, with no new ones, and the scenarios from 1,842 to 1,894.

- **The plan said lyric checks needing the wheel would move to the Q2-only group.** They pass instead: the shared code still reads the raw travel, which the
  fixture sets, so they stay and pin the hold and glide that touch also reaches. The statements about wheel ticks were replaced by the M1's: a knob turn on the
  lyrics page is V2.1's volume in both modes and moves no lyric, and a scrub begun there keeps the turns.
- **New:** `boot.py --now-playing` (both themes, both layouts: no chevron, the back, the bar's row, the art, the band, the big cover and its close, Back),
  `test/m1plus/np_sheets.py` (review sheets, with `--light`; `work/phase4/4.6/i6-sheets/`), and the Spotify scenarios on both backends. These cover the page in the
  fake backend only: QEMU has no backend to show a track.
- **A deliberately broken build** (chevron always on, `spot_knob_on` always 0, no `fullscreen`) failed the audit, the boot walk (`the chevron shows on Now Playing`)
  and the suite (7 of the Spotify page's knob checks).
- **Gate coverage per commit:** items 1 and 2 ran the full set (2 without `q2compare --suites`, only its byte compare). Item 3 ran audit, patch, boot and media. Items 4, 5 and 6 ran audit and boot (6 also media),
  because `patch.py`'s gap list only agrees once all the sources are in. The full set, 14 gates with `--now-playing` and `q2compare --suites` (33 suite runs), passed on the final build `V053m`
  (`work/phase4/4.6/i7`). The Q2's `update.tar` stayed byte-identical throughout.
- **A later fix inside item 6:** the bar's seek first divided 64 bits, which calls libgcc's helper; it now uses `spot_paint`'s 32-bit form.

**Device pass (Nov 8, `V053m`, over q2remote; shots and the findings list in `work/phase4/4.6/pass/`).** The user flashed it. Screen Off was set to Off for
the pass, and the config, boot target, volume, theme, accent, Light Mode, knob mode and Play Mode were put back afterwards (the config differs by one
`NPCENTRED=0` line, the default).

- **Passed:** 1 Now Playing in Classic and Minimal (layout, labels, marquee, art for an embedded cover, a folder cover and no cover); 2 on-screen Previous, Play,
  Next, Mode and Queue, and the hardware keys, and a bar tap seeks; 3 the heart, its 5-star hold and More; 4 the top-left Back returns to the opener, no chevron,
  and the held chevron opens Now Playing from other pages; 5 the four slides, lyrics scrolling by touch and following; 6 the knob's band on all four slides in
  both modes, the Navigation scrub (press, turn, press), and a double press turning the screen off; 7 the panel over Home and a list, and V2.1's VOLUME page
  opening from the status bar and not from y 36; 8 the big cover by tap and by the countdown, a track change in it, and a tap closing it with the bar back;
  9 Centred in Minimal, Classic dark and Classic light: V2.1's page, its transport, full-screen lyrics, off again; 11 Soloify's layout in both themes, hardware
  Next, Previous (it restarts the track), the knob band, the knob scrub, and Back; 13 Internet Radio keeps its layout and panel.
- **Not reached:** 10 only Tidal's login page (no account) and its Back; no DLNA source. 12 the Soloify menu's Now Playing row opens the paused session's track,
  so the message view needs a Soloist with no session, and M1's Streaming has no separate Spotify row.
- **Failed:** the Soloify page's touch controls. On-screen Pause, Play, Next, Mode, Queue and a bar tap do nothing, in both themes, while Back works and the
  hardware keys and knob do. Everything that fails is built by `np_controls`.
- **Findings for their own plan:** the VOLUME page's buttons and slider close it without changing the volume, and a knob detent closes it too; the top
  counter lags a track change; Soloify's hardware Next leaves the page showing paused; Hold Return while Soloify is paused opens the local Now Playing;
  smaller cosmetic and "is this stock?" notes in `work/phase4/4.6/pass/findings.md`.

## 72. Phase 4.6's pass fixes: one Now Playing for local and streaming (Nov 8)

The plan was `.plan/phase4-6-fixes.md`, from the device pass on `V053m` (section 71). That pass found one blocker (the Soloify page ignored touch) and a set of smaller
findings, and showed why: `spot_np` built a second Now Playing in code, with its own labels, bar, scrub and entry point. Commits, one an item:
`50f47f19`, `6487f0cc` (F0); `5455a9ca`, `86cc398b`, `1e5f4312` (F13); `5979d81c`, `ceb67b9f`, `a7f2184a` (the shared layer); `51e62b9a` (F1), `25926b22` (F5), `2ba9faf8` (F6); then these tests and this record.

**What changed:**

1. **F0, the Soloify page's taps.** `spot_refresh` hid its message view with `widget_set_visible` alone. V2.1's hit test skips insensitive children, not hidden ones, and tries the newest child first,
   so the message view, made after the track's view and as large, took every tap on the bar and the transport row. Back is the page's own later child, so it worked. Both views now go through `view_show`.
   `qp.msg` in `addon.c` has the same pattern and no touch child, so it stays.
2. **F13, Hold Return's page.** `compact_now_playing` always opened `playing_page`. It now opens by `media_owner()`: Spotify's page for 2 (`spot_now_playing`), Radio's for 3 (`radio_now_playing`, since `radio.c` already had
   an opener), and the local page otherwise. Home's row and every other caller go through it. **An addition to the plan:** a page opened this way has no browser under it, so its Queue and Mode would have gone dead. `np_browse` closes the page
   and opens the browser at that level, and Back goes down the levels and then to where the hold began.
3. **The shared layer, `patch/m1plus_np_view.{c,h}`.** `navigation.c` includes it where the Q2 has `np_sync`, under `M1PLUS`. Each page fills an `np_src_t` from its player and owns an `np_view_t`; `np_write` writes one from the other, `np_view_theme` applies the
   Theme, `np_bar_fill` gives both bars their numbers and colours, and one state machine (`np_scrub_start`, `_drag`, `_end`, `_gone`, `settle_poll`) runs the scrub through an `np_page_t` of the page's operations. Changed from the plan: `np_src_t` has no cover or media callback, since nothing reads them, and the seek
   moved to `np_page_t`. The M1 has no on-page `img_playstate` and no bold font, so of the Theme only Minimal's album capitals and marquee reach Spotify's page. The local page's scenarios stayed unchanged through all three commits. Three of Spotify's changed on purpose: its expiry runs on a timer, a second scrub
   starts from the held target, and Minimal's bar sits at y 2 of its view.
4. **F1, the counter.** A probe on `V053m` showed that only a Next **within one album** leaves the old count on screen: `MCL_POS` changes at once and `label_ipod_pos` about 200 ms later, but the screen stays old for 4 s and more. Across albums the new cover's repaint hides it, as ten changes in a mixed queue did. `np_sync` writes during a
   paint, and AWTK drops what a paint invalidates, so `np_repaint` forces the counter and album once after the frame. The timer sits in `np_sync`, not `np_write` as the plan said: Spotify's page writes from its timer, not in a paint.
5. **F5, the visualizer.** `showing()` accepts a top window named `volume_dialog` directly over the page, so the bars keep moving under the band. They also keep running under V2.1's opaque VOLUME page for its up to 3 s.
6. **F6, the status bar's play icon.** While the icon shows, the chevron's tap inside the bar stops at x 36 (`BAR_BACK_PLAY_W`, the chevron and its gap). Minimal's strip below the bar stays 64 wide. **The plan's "stock has no handler there" was wrong:** a tap past the chevron is V2.1's `on_wm_tsup_fun`, which opens the VOLUME page. So a tap on the icon now opens VOLUME, as the rest of the bar does.

**Findings that needed no code:** F7 and F8 are V2.1's own: its volume dialog closes 3 s after it opens, and each `q.sh` call came after that. F11 and F12 were a stale favourite and a stale framebuffer. F14 (Soloify's hardware Next showing paused) has no assumed state in the payload, so a fix would belong in `q2-soloify`; F2, F3, F4 and F10 are stock comparisons. These are the device pass's probes.

**Tests.**

- **`boot.py --soloify`, new: the first test of this page under QEMU with a track on it.** `FakeSoloify` plays the backend at the page's contract: the state file, the cover and the control socket, in a directory bound to `/tmp`. For both themes it checks the layout, the bar's rows and fill, Minimal's album row against Classic's; that Previous, Play and Next each send their one command and the
  glyph follows the state; a bar tap and a drag each seek once; a paused seek holds the target and lets go once the player reports it; the knob's scrub (turns send nothing, the press sends `S65000`); the volume band; Mode and Queue; Back; Hold Return paused and playing, with no browser under it; and the message view with no session.
- **It reproduces F0:** on `V053m` it fails at the first tap, `Previous sent [], not ['b']`. `patch.py` calls the handlers directly, which is why the suite passed that build.
- **Its limit:** the fake has no browse socket, so Mode and Queue fall back to the browser's base (the old add-on's). Their real levels are the device pass's.
- **`patch.py`:** a scenario for each fix. Each new check fails on the build before its fix. Known gaps stayed at 418 throughout.
- **`build.py`:** pins the view file's seams (included under `M1PLUS` only, and guarded itself), the painters' symbols, the absence of the Q2's scrub, `SPOT_*` naming `NP_*`, and `BAR_BACK_PLAY_W`.
- **`np_sheets.py`:** a `pages-<theme>.png` sheet with the local page and Spotify's side by side.
- **The Q2's `update.tar` stayed byte-identical.** `q2compare` caught one slip on the way: a rewrite of `visualizer.c`'s `showing()` outside `#if M1PLUS`.

**Device pass on `V054m` (Nov 8), Minimal and Classic, over q2remote.** The Soloify page's Prev, Play, Next, Mode, Queue (their real browser levels), bar tap and drag, Back, knob scrub, volume band and Previous key all work, so F0 is fixed. Hold Return and Home's row open the owner's page for Soloify (playing and paused), local music and Radio, so F13 is fixed; a second Hold on Radio's page goes back. The counter follows Next at once within one album, by button and hardware key (F1), and the visualizer's bars keep moving under the band (F5). A paused seek's hold ends once the player reports it. Minimal's album capitals and bar reach the Soloify page.

What the pass found:
- **F6 is half of what item 6 above says.** A tap on the status bar's play icon no longer goes Back, but it does nothing, on a list page (x 42) as on Now Playing. VOLUME opens only from further along the bar (x 160).
- **F4, dropped.** A dot tap switches slides on Centred, V2.1's page, and does nothing on the iPod page. The dots are too small to be reasonable touch targets, so the user chose not to fix it.
- **F14, intended behaviour (the user's explanation).** A Next soon after a track start, resume or seek can leave `state=paused` and the old title (`boundary op=n`, then `pause drop`, `pause bookmark valid=0`), by touch as by key; Play then starts the next track. Pausing stops the M1's audio at once, while Soloist has to rewind a few seconds so playback can resume at the same place, and at a track's border that can mean going back to the previous track. No fix is planned.
- **The message view can't be reached from the menu.** With `state=none` the Soloify menu has no Now Playing row (`has_track`), so only a card without the browse socket or a direct call opens it. `patch.py` still covers it.
- **A paused Soloify session stops after 30 s with the browser shut** (`SPOT_IDLE_MS`, as designed). Hold then opens the local page, and reopening Soloify resumes the session.
- **A flash or a reboot returns to the last power-off's place.** `/mnt/data/memoryfile` kept its 07:10:58 record through the flash and a shell `reboot`, and both came back paused on that track and second. `A reboot keeping the place` in `docs/m1plus-unported.md` is the gap. Not prioritized.
- **Switching Minimal to Classic with Ivory set turned Light Mode on** (`LIGHT` 0 to 1), and Classic to Minimal reset `MINIMAL_ACCENT` to 0, the latter already noted in section 70. Both are upstream's theme presets (`theme_preset`), left as they are.
- **Other observations.** Four knob detents scrub 25 s on both pages, where 2 and 3 detents step 5 s each. Radio's third line can show raw stream metadata (`amgoArtistId="0"`). Queue's long label is a marquee (F2); a long-named local queue wasn't tried.

## 73. The status bar: Back gets the corner, the play icon becomes a button (Nov 8)

The plan was `.plan/status-bar-play-icon.md`, from F6 in the `V054m` pass (section 72): the chevron's tap stopped at x 36 beside the play icon, Back was still hard to hit, and a tap on the icon did nothing. This corrects section 72's item 6: `BAR_BACK_PLAY_W` is gone, and the icon's tap is no longer V2.1's.

1. **The icon moves right, but not where the plan said.** The group is Bluetooth, the icon, Wi-Fi, the battery (`view_bar_right`). The plan had the icon left of Bluetooth, which doesn't fit: Bluetooth's images are 42 px canvases with their ink at the right edge, so that order measures 142 px against `BATT_ROOM`'s 115, with the icon in the clock. This order measures 110, and the icon stays put as a codec badge fades. `bar_sync` counts the icon toward the reach while it shows, so a badge that would crowd the clock falls back to the battery's icon. V2.1 never names the groups, and all its lookups of these widgets recurse (`show_sysbar_face`, `dropdown_showface`).
2. **Back has the corner.** The chevron's tap and hold are `BAR_BACK_HIT_W` (64) wide on every page. Now Playing's local and Soloify pages hide the chevron for their own back, so the same width there runs from the screen's top to the foot of that row (`STATUS_H + NP_TOP_H`, 70), goes Back through the page's button and has the chevron's hold. Other pages keep their rows at that height, as Folder's first starts inside it. A dark screen's tap on those pages is not Back. Radio's page keeps the bar's chevron.
3. **The icon is a button.** `BAR_PLAY_HIT_W` (45) round the icon's real position, the bar's height. A still tap is the Play key's press and release (`dispatch_key`), so it follows whichever player the key does. **V2.1 keeps the press and its moves:** its dropdown opens from a pull down at any x (`on_wm_tsmove_fun`), so owning the press as the chevron does would have lost that here. Only the lift's x changes, out of the x 80 to 270 where `on_wm_tsup_fun` opens the VOLUME page; that handler still resets the power timers. A drag does nothing. There is no button with no icon, on a dark or locked screen, or with a dialog, a video or a full-screen page on top. The bar past x 270 has never opened VOLUME; V2.1's range is unchanged.
4. **The icon shows the action.** ❚❚ while playing, ▶ while paused, as the big transport button. V2.1's two faces and `bar_state_sync` pick `bar_play` while playing and no UI file names either image, so each ships the other's glyph (`STATUS_DRAWN`). Themes, Light Mode, Soloify, Radio and the dropdown's bar all follow.

5. **Found by the sheets: a second battery.** One frame showed two battery bodies beside "30%". A level with another digit count (100% to 99%, or 10% to 9%) resizes the slot and moves the whole group, but `bar_sync` invalidated only the slot, in a paint, which AWTK drops (#116). The stale pixels stayed until something else repainted the bar. It predates this work, but the play icon now moves with the group too. `bar_sync` repaints the bar once after the frame, on the M1 only.

**Tests.** `patch.py` covers the corner on a list page and Spotify's page (tap and hold at x 0, 40 and 63, not at 64), the button's edges, drag, abort, each state with no button, the reach, and the repaint when the width moves. `boot.py --now-playing` and `--soloify` tap the real UI: the corner from y 5, the icon's pause and resume, the glyph's shape in both states, Soloify's `p`, and a near miss opening VOLUME without pausing. `build.py` pins the group and the swap. `test/m1plus/bar_sheets.py` is new: the bar under QEMU with Bluetooth, Wi-Fi and percent showing, in both themes, dark and light.

**Harness notes.** V2.1's VOLUME closes itself after about 3 s, so a check for it must look within that. The sandbox's battery level is garbage that V2.1 rewrites, which moves the slot between frames: poking it made a false overlap at "100%". A `voltage_now` file steadies it (`boot.BATTERY_UV`), though the sandbox reads as charging and its level isn't under test control, so the percent at 100 isn't measured. By the numbers, Bluetooth's ink starts at x 208 there, clear of the 195 where the widest clock text ends.

**`V056m`** (`work/phase4/4.6b/k2`, `--dev`, `43e80c4c`, `update.bin` sha256 `0eef7375...`). All 15 gates exit 0 (`k2-gates`), and the Q2's `update.tar` is byte-identical. The "418 gaps, none unlisted" first written here was wrong: there were 419, one of them unlisted (section 74). `fndiff` against `V054m`, of 1331 functions: `bar_play_key` and `dispatch_key` added; `dispatch_key_return`, `ringnav_input` and `ringnav_paint_bg` changed for this work; `ringnav_about` by its version string and `draw_spaced` by a renumbered compiler label. Sheets in `k2-sheets`. `V055m` (`k1`) was built before the repaint fix and never flashed. The device pass is still to come.

**Device pass on `V056m` (Nov 8), Classic and Minimal, over q2remote.** Local music, Soloify and Radio: the icon pauses and resumes the owner (Soloify's state file confirms it) and shows ❚❚ while playing, ▶ while paused; a near miss at x 200 opens VOLUME without pausing; Back's tap and hold work across x 0-63 on the pages tried, including y 55 on local and Soloify Now Playing, and x 64 is not Back. The bar clears the clock at a true 100% with Wi-Fi on, and a tap on a dark screen or the lock screen's icon doesn't pause.

What the pass found, all fixed in section 74:
- **Back goes dead on Radio's page after a tap in the bar just past the corner.** After a tap at x 64 or x 70 (y 8), Back ignores taps, at 5 s later and on repeats, until the page itself is tapped. Reproduced every time in Classic; not tried in Minimal, and not compared with `V054m`. Section 74 corrects the scope: any tap in the bar that doesn't open a page, on every page whose Back is a Return, and `V054m` has it too.
- **The lock screen opens VOLUME.** A tap in the bar's x 80-270 range there opens V2.1's VOLUME over the lock screen (x 249 and x 120). The icon's own button stays off, but the plan's "no tap effect" isn't met. Not compared with `V054m`.
- **A restored, paused Soloify session doesn't respond.** Opened from the menu's Now Playing row while its session isn't active, the page's Play does nothing, and the icon and Play key go to local music, so the bar and the page's button can disagree. Starting a track from Liked Songs clears it.

Not run: Wi-Fi off (it would cut q2remote), Bluetooth showing, and a digit-count change of the percent (the battery stayed at 100%, so the repaint fix is still unproved).

## 74. The V056m pass's fixes: keys after a bar tap, the lock screen, a paused session (Nov 9)

The plan was `.plan/status-bar-pass-fixes.md`, from the three findings in section 73.

1. **Back after a tap in the bar: the bar kept the key target.** At the window manager, a press gives AWTK's key target to whichever window is under it (`widget_on_pointer_down_children`), the bar's as well, and only another press moves it. A shim probe under QEMU logged `wm.key_target` (`+0x54`, now `W_KEY_TARGET`) at each step: after a tap in the bar it is `system_bar`, `return_key` doesn't run, and a tap on the page puts it back.
   - **The scope was wider than section 73 said.** Radio and Coverflow at x 64, 70 and 300, and Radio after a tap on the play icon, whose press V2.1 also sees. On Radio, Previous in Knob: Navigation dies with Back. `V054m` has it too, so the corner work didn't cause it. The knob and its press still work, because ringnav handles them itself. V2.1's pages keep Back, which clicks their button, though the bar holds the target there too.
   - **Why x 80-270 never showed it:** those taps open VOLUME, whose dialog takes the target and hands it back on closing.
   - **The first miss that seemed to leave Back working was the harness.** The Return never reached the page on that tap either (`return_key` 0 times, Radio still on top). It drew ringnav's first-key highlight on the top row, and comparing the screen with the page read that as a Back. Later misses already had the highlight, so nothing changed. `--bar-keys` compares with where the control's Back landed.
   - **The fix:** after V2.1's dispatch of a lift or an abort, if the bar holds the target it goes to the page, or to the page under a keyboard (`bar_key_target`, `back_window`). This fixes every key, not only Back.
2. **No VOLUME on the lock screen.** `on_wm_tsup_fun`'s three guards are `standby_mode`, `boot_guidestep` and `carmode_startflag`, so nothing there checks the lock screen. While `lockscreen_pageflag` is set, a lift from a press in the bar moves to x 0, as the icon's does, and the handler still resets the power timers. A press or a lift below the bar is the lock screen's own gesture and isn't touched. The bar's height is V2.1's own limit here: this build already patches the handler's 42 to `STATUS_H`, which `patch.py` now pins. QEMU can't lock the screen, so the device pass checks the real page.
3. **A paused Soloify session on its own page.** `spot_poll` sets `sp.local` once local music plays and only Soloify playing clears it, so the session stayed inactive. `boot.py --soloify` shows the symptom on `V056m`: the first press meant for the session sends nothing. On that page, while the session is paused and not active, a press can now claim it (`spot_claim`). The rule is that the glyph you press is right:

   | On Soloify's page, session paused and inactive | Page's Play, Next, Previous | Icon and Play key |
   |---|---|---|
   | Local music paused or stopped | Soloify | Soloify |
   | Local music playing | Soloify, and local stops | Pause local, as the bar's ❚❚ says |

   So with local playing the icon and Play key pause local first, and the next press starts Soloify. `np_transport` stops local before its command (`spot_take`), or the next poll would set `sp.local` straight back. The browser (`spotbrowse_page`) and every other page keep today's routing. The fake backend can't show whether the relay answers `p` on a session that was only restored; the device pass decides that.

**A gate that couldn't fail.** Phase 4.6's gate script ran `patch.py` with `GAPS_DUMP` set, and `gaprun` exits 0 with that set, whatever fails, because the flag is for rekeying `patch_gaps.py`. So `V056m`'s gate passed with one unlisted failure: the repaint fix (`43e80c4c`) left `bar_repaint` pending after `battery_checks()`'s first paint, its first assert failed, and the rest of that function stopped running. The code was right and the check was stale (`bc54e824`). `work/phase4/4.6c/gates.sh` no longer sets it. The `gaps.json` files of the three gates before it (`V053m`, `V054m`, `V055m`) list nothing unlisted; older ones can't be compared, because a check's key follows its text, which has changed since. Don't set `GAPS_DUMP` in a gate.

**Tests.** `boot.py --bar-keys` is new: Coverflow, Radio and a V2.1 page, each with a control, Back after bar taps at x 64, 70 and 300 (and x 200's VOLUME on Radio), and Previous on Radio. It fails on `V056m`. `boot.py --soloify` now also runs `soloify_paused`: the table above with local music really played, what each press sends, the bar's glyph past a poll, and the browser unchanged. `patch.py` adds the key target at its seam (a lift, an abort, not a press, not while another window holds it, under a keyboard) and the lock screen's lifts, with V2.1's bytes pinned; both fail without their fix.

**`V057m`** (`work/phase4/4.6c/l1`, `--dev`, `a7b19971`, `update.bin` sha256 `0cd7f9b6...`). All 16 gates pass (`l1-gates`, `l1-gates2`), with `patch.py` able to fail this time: 418 gaps, none unlisted, and the Q2's `update.tar` byte-identical. `fndiff` against `V056m`, of 1333 functions: `spot_claim` added; `np_transport`, `spot_media` and `ringnav_input` (which `bar_play_input` and `bar_key_target` inline into) changed for this work; `spot_take` now stands alone, having a second caller, which also changes `spot_poll`; `ringnav_about` by its version string.

**Device pass on `V057m` (Nov 9), Classic and Minimal, over q2remote.** All three fixes pass.
- **Back:** on Radio, Podcasts and Coverflow, a tap at x 64, 70, 300 and on the icon, then a tap on Back, reaches the parent, against a no-miss control on each page. After a miss, the hold opens Now Playing on Radio and Coverflow, and Previous in Knob: Navigation goes back. In Classic, a settings list keeps its Back and Previous. With no icon showing, x 249 opens VOLUME, as x 80-270 should.
- **Lock screen:** on the real page, x 80, 120, 200 and 249 open nothing and don't pause. Its Play and unlock still work (Classic also tried Pause). With Screen Off at 1 min it darkens at 61 s untouched, and at 101 s after a bar tap at 41 s, so the tap resets the timer (Classic only).
- **Soloify:** on the page, session paused and inactive (`sp.local` 1, `sp.active` 0 logged). With local playing, the page's Play and Next start Soloify and leave `sp.local` 0, and the icon and Play key pause local first, then start Soloify on the next press. With local paused, Previous claims the session. Classic also ran the page's Next with local paused and Previous with local playing. The bar and page agreed after each press. The browser's Play key stays local's. **The relay answers `p` on a restored session**, with local stopped (Classic) and playing (Classic): after the relay's idle stop and a reopen, the state comes back paused and Play resumes it. Audio wasn't listened to; these results come from the state file, `sp`, and the screen.
- **Previous on a paused session** restarts the track and stays paused, while Next starts playing. No active-session control was run, so this isn't known to come from the claim.

What the pass found, not fixed: **a paused session's page can say "Soloify isn't on the card".** After 30 s paused with no browser open (`SPOT_IDLE_MS`), `spot_poll` stops the backend, and an open Now Playing page then shows the missing note, because `spot_refresh` takes `installed` from `sp.launched`. The card still holds the binary. Reproduced twice in Classic, from Home's Now Playing row. Reopening Soloify restores the session. This code isn't new in `V057m`; older builds weren't compared.

Not run: Wi-Fi off (it would cut q2remote), Bluetooth showing, and a digit-count change of the percent (the bar read 100%, on USB), so the repaint fix is still unproved. Local music's position isn't kept across a Soloify takeover (Now Playing showed 00:00, and it played from the start), which the plan's boundaries leave out. Settings and boot-target restored; the config differs from the backup only in `VOLUME`, 23 since before the pass began. A Wi-Fi drop of about a minute during the restore needed no reboot.

## 75. Soloify: an open Now Playing page keeps the session (Nov 9)

The `V057m` pass's finding (section 74). `spot_poll` held librespot past `SPOT_IDLE_MS` only for an open browser on a lit screen, so with just the Now Playing page open the session stopped under it, and `spot_refresh`, which takes `installed` from `sp.launched`, made the page say "Soloify isn't on the card". On the M1 the page (`ui.page`) now holds the idle timer while the screen is lit, as the browser does. Left open dark, it is closed unseen (`window_manager_close_window_force`, as `np_browse` does) when the timer runs out, before librespot stops. `spot_refresh` is unchanged: its note stays right for a card without the binary. The Q2 has the same logic (upstream 1.7.0 too); the change is `#if M1PLUS` for now and can be offered upstream.

The new `patch.py` scenario, for Spotify and Soloify with no browser open: lit, paused 60 s, librespot runs on; dark, nothing at 29.5 s, then at 30 s the page closes and librespot stops. It fails on the previous build at the lit check.

`V058m` (`work/before-4-7/a1`, `--dev`, update sha256 `cd0f38c3…`) passes all 16 gates (`work/before-4-7/a1-gates`, `a1-gates2`; `patch.py` without `GAPS_DUMP`: 418 gaps, none unlisted); the Q2's `update.tar` is byte-identical. Not flashed on its own: the next device pass checks it (paused 30 s or more on Soloify's page, lit, the track stays and Play resumes; with Screen Off at 1 min, the page closes after the dark idle).

## 76. Merge step: sync to 1.6.3 on `feature/m1-ipod` (Nov 9-10)

The catch-up before Phase 4.7, first step: `drift.py --fetch` planned 1.5.9 → 1.6.3 →
1.6.4 → 1.6.7 (`link.ld`, flash) → 1.7.1 (`link.ld`, flash) → 1.7.3. `sync/1.6.3` from `feature/m1-ipod`
(backup `refs/backup/pre-sync-1.6.3`). 78 commits, 63 files, +6,904/−642: Night Shift, Single Press Scrub, the
watchdog and the state record, card-app games (Buddy), sleep timers and tags, the ratings' card copy, the
restart ask, MQA sent at accept, and `test/unit` (pytest of `tools/`, mutmut weekly).

**Conflicts** (`00bf79e`), 9 files:
- `navigation.c`, 12 hunks. Display's comment and icons. The M1's controls stay `{4,7}`, because Single Press
  Scrub (10) is the knob's own behaviour already. Key Tone's code goes in `m1plus_nav_sysset.c`, and sysset's
  Key Tone rows are `#if !M1PLUS`. `ratings_copy_due` is in both `FAV_CLICK` branches. `hidden` takes
  `GOTO_ALBUM_PAGE`/`GOTO_ARTIST_SHOWN`, `away` keeps the M1's `0x88`, and the np key keeps the M1 branch.
- `addon.c`: the caps are `get goto sleep game`, without `library`. `sleep_check()` runs, then
  `if (!M1PLUS) library_poll()`.
- `crossfade.c`: Night Shift's title, with the M1's name. `xf.ctx = mode` and the `SW_ROW` refresh.
- `playback.c`: `INITCONFIG_SPEED_RET`. `ringnav_mode` keeps the M1's `BOOT_MODE_RET` `peq_boot` and takes
  upstream's `peq_chained` block. `mqa_sync` is gone. On V2.1, `set_equalizer_value` runs before
  `mclSetPlayMode`, the same order as on V1.32.
- `tools/build.py`, `internals.md`, `README.md`, `test/coverflow.py`.

**Follow-ups.**
- `80b31fe`, names and sources: `ALBUM_TRACK`, `musicNagvationTitle`, and `sort_flag` as a zero stub (V2.1 has
  no sort-flag global). `nightshift.c` joins the payload, but Night Shift, the watchdog and the state record
  return at once on M1 (unported rows). `ICON_KEYTONE`. btvol keeps its `volume_dialog` lookup.
- `08a1ffa`:
  - `MQA_ACCEPT` is V2.1's `mclWaitAccept` jalr at `0x5d0030`, so the saved mode reaches each connection, boot's
    included.
  - `GRID_COVER`'s folder row takes `coverflow_folder_cover`.
- `cb9a2d7`: the M1's caps drop `game` (the M1 has no Games row; goto and sleep run).
- `01ba89c`: the merge kept the Q2's old `scrub_start` beside upstream's moved one. That only breaks the Q2's
  build, so q2compare found it last. The runbook now puts each merged `patch/*` file through
  `unifdef -DM1PLUS=0` against the tag's own.
- Checked and fine:
  - `LOGO_HOOK`: V2.1's 27 zones are in the Q2's order.
  - The `q2only` lines (105) are all Q2-only or stand-ins.
  - The hex literals: USB DAC's `ao_init` is gc'd out of the M1 player.

**Suites.**
- `b84370b`, `64deacd`, `e2e18ae`, `338ac31`: upstream's cases merged, the card apps' goto and sleep
  re-indented into `usbmode_page_init`'s block.
- `b36acda`: gaprun keys `patch.py`'s statements in one pass (it took ~10 min before).
- `patch.py`:
  - The App Store list adds Podcasts, Live Music Archive and Buddy.
  - `getAllMusic`'s sort argument is 0 (the stub).
  - Single Press Scrub, Centre over Now Playing's volume dialog, and the watchdog are guarded and NOT PORTED.
  - 24 gap entries rekeyed where upstream rewrote the statements; 9 stale ones dropped.
  - 433 expected failures in 8 gaps, 62 checks not ported.
- `playback.py`:
  - The M1 expects no MQA send at `config_mplayer`.
  - The accept-loop scenario now runs on the M1 too.
  - The restart ask calls `change_music` and reads V2.1's M3U byte (`0xa0ab86`, `mclGetPlayM3uFlag`).
- `test/unit` (the new gate): q2remote's Q2 path is upstream's again. One cached `is_m1()` picks the M1's
  nodes, `state` sends upstream's script, and a Q2 tap takes two arguments. The conftest answers Q2, and
  `test/remote.py` checks the M1's routing.

**The host.** The first run was on a throttled host: every core at ~544 MHz, and one acpitz zone read 180 °C.
`patch.py` took 70 min, q2compare 3,734 s, and the boot walk missed `knob` and `crossfade_back` on timing. Rerun
Nov 10 at speed: `patch` 460 s, and all six boot walks pass.

**Gates** (from `work/gatetree`): q2compare against 1.6.3 with `update.tar` byte-identical (`9eeb361df580`) and
its suites passing. On the M1, `--dev` `V053m` in `work/sync/1.6.3/` (update sha256 `ec4d50ea…`) passes
`build.py --build`, `patch.py` (no `GAPS_DUMP`), `boot.py` (plain, `--home-menu`, `--media`, `--now-playing`,
`--soloify`, `--bar-keys`), `playback`, `m4b`, `id3`, `headset_io`, `ldac`, `bluealsa`, `ports.py` and
`pytest test/unit` (527). The function diff against `V057m` (`work/sync/1.6.3-gates/fndiff.txt`): 276 changed,
51 added. Not flashed: 1.6.7 is the first flash. Footprint +2,608/−490 over 34 files.

## 77. Merge step: sync to 1.6.4 on `feature/m1-ipod` (Nov 10)

The catch-up's second step. `drift.py --fetch` kept the plan: 1.6.3 → 1.6.4 → 1.6.7 (`link.ld`, flash) → 1.7.1
(`link.ld`, flash) → 1.7.3 → 1.7.6. `sync/1.6.4` from `feature/m1-ipod` (backup `refs/backup/pre-sync-1.6.4`).
14 commits: the settings restacked by use, EQ per Output, an empty Library list that closes with a toast, Recently
Added by the card's creation stamp, Wi-Fi off while Rockbox runs, and the Q2's stale press backstop with its queue
leaf (#189).

**Conflicts** (`5d875ea`), 4 files:
- `navigation.c`, 17 hunks. The settings restack (Playback's Library & Folders, System's Controls row with Key
  Tone and Buttons Lock, In-Vehicle Mode and Boot to on Power, Smart Awake on Display) is the Q2's. The M1 keeps
  its pages, whose builders move out of `navigation.c`: `m1plus_nav_display.c` (Display and its sub-pages, on
  upstream's new `setting_row`), `m1plus_nav_sysset.c` (`ringnav_systemset`: App Store, Boot to by `boot_row`,
  the iPod's order) and `m1plus_nav_audioset.c` (`audioset_rows`). `setting_row` and `boot_row` name their icons
  `ICON_*`. The pod rows take `POD_EQ_OUTPUT`, `POD_KEYTONE` and `POD_CARMODE` before the M1's knob rows.
  `ringnav_input` keeps the M1's include after upstream's `type` and `key`; the M1's gates take `pointer_down()`.
- `peq_ui.c`: the graph heads Advanced's list, with `UI_W`, `UI_H` and `STYLE_LISTITEM_BLACK`.
- `tools/build.py` (`Q2_TAR_SHA` kept) and `internals.md` (the M1 sentences after Crossfade's).
- unifdef: each merged file's Q2 side is 1.6.4's but for the seams' equivalents and formatting.

**Follow-ups.**
- `2184db5`: upstream's new static `library_open` (Library & Folders) clashed with the M1's Home Library page,
  now `library_page_open`.
- `b17ae81`:
  - `toolsGetFileCreateTime` is hooked at V2.1's `0x5e4ac8` (`ringnav_file_created`). It's V1.32's: an access
    check, then stat, with the field picked by the filesystem.
  - `WINDOW_STAGE_OPENED` is 3 on V2.1 too (`window_base_on_event` sets it on `0x12b` at `0x676c24`).
    `EVT_POINTER_FIRST` 0xff, `LOOP_POST` 0x18 (V2.1's `main_loop_queue_event` is the same leaf, not taken),
    `EMPTY_POLL_MS`, `STALE_TOUCH_MS`; `LOOP_PRESSED` unported.
  - `stale_heal` runs on the Q2 only. The M1's `ringnav_input` returns before it notes a finger, so on the M1 it
    would lift every touch held 5 s.
  - `Q2POD_DEV` in the M1's header. `g_carmode_state` is a stub (only Power's In-Vehicle row writes it).
- Checked and fine: the `q2only` lines (113) are the restack, Wheel QS's leaf and `pointer_down()`; the hex
  literals are the Q2's; no stand-in function changed; `quick_poll` matches only `statusbar_dialog`, inert on the
  M1. `BOOT_HOOK`'s Wi-Fi off reaches the M1 as is: V2.1's rootfs has `wifi_connect.sh`, `udhcpc` and
  `wpa_supplicant`. `WHEEL_LOG_HOOK` is the Q2's.
- Unported rows: the settings restack, and the stale press backstop.

**Suites.**
- `test/m1plus/build.py` (`e6800895`): `boot_check` runs S90play under the PC's own sh, so it
  replaces `WIFI_OFF` with a log line and asserts no `killall`, `ifconfig` or `wlan0` is left before it runs.
  `usleep 200000`'s replace takes its newline, or it ate the start of `usleep 2000000`.
- `patch.py`: Playback's checks keep the M1's flat rows. Boot to's `boot_row` stubs `stock_systemset` again
  (suitemerge took upstream's `stock_power`, so V2.1's real builder ran and crashed). `stale_heal`'s cases are the
  Q2's, with a `not_ported` line. 7 Display checks rekey into the Display gap, 8 stale entries dropped: 432
  expected failures in 8 gaps. EQ per Output's cases run on the M1 and pass.
- `playback.py`: the queue leaf's and Wheel QS's new cases are in its Q2-only section.

**Gates** (from `work/gatetree`): q2compare against 1.6.4, `update.tar` byte-identical (`411831e08bff`), its
suites passing. On the M1, `--dev` `V054m` in `work/sync/1.6.4/` (update sha256 `1341973b…`) passes
`build.py --build`, `patch.py`, `boot.py` (plain, `--home-menu`, `--media`, `--now-playing`, `--soloify`,
`--bar-keys`), `playback`, `m4b`, `id3`, `headset_io`, `ldac`, `bluealsa`, `ports.py` and `pytest test/unit`
(527). The function diff against `V057m` (`work/sync/1.6.4-gates/fndiff.txt`): 309 changed, 66 added, 4 removed.

**For 1.6.7's device pass**, beside 1.6.3's list: EQ per Output (Advanced EQ's switch; 3.5 mm, 4.4 mm, Bluetooth
and USB each keep their EQ), an empty Albums, Artists, Composers or Genres list closing with "No albums" (and the
rest), Recently Added after Update Local Music, Wi-Fi off under Rockbox and back after it (Bluetooth kept), and
the settings pages unchanged (Display, Controls, Playback, Power, System with Boot to).

## 78. Merge step: sync to 1.6.7 on `feature/m1-ipod` (Nov 10)

The catch-up's third step and its first flash: 1.6.7's `link.ld` moves the scratch page to `0xb90000`.
`sync/1.6.7` from `feature/m1-ipod` (backup `refs/backup/pre-sync-1.6.7`). 148 commits: the theme engine
(`assets/themes`, `tools/theme.py`, `tools/art.py`) with three built-ins, Minimal, Classic (1.6.5's Classic Light)
and Modern (1.6.4's Classic); Theme as its own page; Playlists, Podcasts and Audiobooks as Shortcuts; Low Power
removed; the press and natural-change timing; the player's DAC, stop, preload and FLAC fixes; lossy gapless; long
genres; the genre scroller on Now Playing's info page; Cover Flow's new names.

**Conflicts** (`488197c`): `navigation.c` (27 hunks), `coverflow.c`, `tools/ipod.py` (upstream's `Geometry` sets,
the M1's screen re-applied as a `PROFILE` over `SET0`), `tools/build.py`, `test/coverflow.py` and three docs.
unifdef: each merged file's Q2 side is 1.6.7's but for the seams' equivalents.

**Follow-ups** (`895f290` to `334c26f`):
- Themes: the M1 builds Minimal and Modern, the themes on `SET0` alone, from `theme.py` loaded over
  `m1plus_ipod`'s screen and evaluated against `m1plus_offsets.inc` (Coverflow's shelf and caption and Home's rows
  were the Q2's); no boot sites. Classic is unported: a stored `THEME` 1 is Modern, as 1.6.4's Classic was.
  Classic's Home pane and Library on Home stay unbound (`m1plus_coverflow_unported.c` names their statics).
- The M1's Display gets Theme's page (`DISPLAY_THEMES`); a pick relabelled options the M1 shows elsewhere or not at
  all and faulted in `list_toggle`, so each Display page now keeps only its own labels.
- Merge misses found by the suites: Modern's Now Playing album painted in capitals (`paint_caps`' M1 branch lost
  1.6.4's theme check); the lock window's percentage in the old battery key (half the level); the lock screen
  page's Clock row at 1.6.4's index (Artist Album Order); Rated Albums' Shortcut skipping Artists; `client_h()`
  from the Q2's 320 (Coverflow cut to 290 of 450).
- `tick_gate` runs on the Q2 only: it dropped every knob tick, which has no ring frame.
- Unhooked Q2 routines' trampolines call V2.1's routine where it has one: 1.6.7's Resume seeks through
  `stock_seek_time_trampoline`, which returned 0, so a saved place was never sought.
- V2.1 values: the crossfade's skip and stop flags (`0xb10e50`, `0xb10e54`; the idle loop clears both at
  `0x42d864`), the EQ gate's three `mpctx` loads (`0x42ce24`), `HSCROLL_TEXT_W` `0x90` (V1.32's `0x94`),
  `MARQUEE_PASSES`, `WHEEL_FRESH_MS`; the genre scroller's style `STYLE_SCRLABEL_WHITE16C`.
- The scratch move fits: 552 KB of text under 576 KB, 108 KB of scratch of 128 KB; V2.1's data ends at `0xa10fc8`.
- Unported rows: Classic, the press and natural-change timing, the player's 1.6.5 to 1.6.7 fixes, long genres, and
  the three new Shortcuts. The port report finds a site patched by a bare address (`SONG_UNKNOWN_CALL`).

**Suites.**
- `patch.py`: upstream's cases by suitemerge and 28 hunks by hand; `MODERN` is the M1's index; an immediates table
  had reused `SITES` and sent every later site-guarded case to NOT PORTED. The harness now stops the emulation on
  a hook's exception and refuses an odd call address: both had left unicorn to segfault at the machine's next
  call. 652 expected failures in 11 gaps, a new one for Classic (204).
- `playback.py`: the restart ask, picks and press stamps are Q2 only; `PLAY_STATUS` throughout.
- `build.py`: the second EQ gate by its patched word.
- `q2compare.py` runs `hci_ao`, `hci_natural` and `player_seam`; the gate puts ffmpeg, lame and flac on `PATH`.

**Gates** (from `work/gatetree`): q2compare against 1.6.7, `update.tar` byte-identical (`e092a7c90372`), its 37
suites passing. On the M1, `--dev` `V055m` in `work/sync/1.6.7/` (update sha256 `e13caa53…`) passes
`build.py --build`, `patch.py`, `boot.py` (plain, `--home-menu`, `--media`, `--now-playing`, `--soloify`,
`--bar-keys`), `playback`, `m4b`, `id3`, `headset_io`, `ldac`, `bluealsa`, `ports.py` and `pytest test/unit` (802).
The function diff against `V057m` (`work/sync/1.6.7-gates/fndiff.txt`): 371 changed, 141 added, 11 removed.

**For the device pass** (1.6.3's and 1.6.4's lists too): Theme's page (Minimal and Modern, a pick applied at once,
Appearance relabelled), Modern's Now Playing album as a plain label, the Coverflow page's height and caption, Home's
rows under both themes, Knob: Navigation turning lists (`tick_gate`), Resume's saved place on a book, the lock
screen's percentage and its settings' Clock row, the Shortcut cycle, Now Playing's info page genre (scrolls when
long), Cover Flow's renamed rows, Power without Low Power, crossfade at a natural end and on a skip.

**The device pass** (`V055m`, Nov 10, over q2remote; shots in `work/sync/1.6.7-device/`, settings restored after):
passed: Knob: Navigation, a theme pick applied at once with Appearance relabelled, the old `THEME=1` reading Modern,
Modern's plain album label, Coverflow's height and caption (as the 1.6.4 gate's capture), Home's rows in both themes,
Resume's place on a book (51:17), the Clock row and the Large clock's 100%, the Shortcut cycle (Rated Albums then
Artists), Cover Flow's rows, Power (Idle's second page) without Low Power. Not judged on the device: crossfade by ear
(the page changes track at 0:00, as the tail is mixed after the change), a long genre (no such track at hand).

What the pass found (follow-up below):
- **A. Theme page's mark.** The empty circle sits on the theme not in use; it was filled only right after picking
  Modern in Light Mode.
- **B. A theme pick changes Appearance's rows.** Picking Modern turned Light Mode on, twice; picking Minimal once
  reset `MINIMAL_ACCENT` from 7 (Ivory) to 0 (Graphite). Likely the pick's touch reaching Appearance under it
  (Modern's row at y 145 over Light Mode's at 137); not yet read in the code.
- **C. Minimal's focus pill** has a flat-cut bottom edge (Theme page, Appearance).
- **D. Home's Split art** shows the placeholder disc while a LibriVox book plays, which Now Playing shows with its
  cover; albums show theirs. Older builds not compared.

**Finding follow-up (Nov 10).**
- **A fixed.** The Theme constructor used Q2's `select` asset; V2.1's filled mark is `selected`
  (`CHOICE_CHECK`). The pick updater also descended through Q2's nested button, while V2.1's row owns its icon.
  The M1 now finds that direct image and uses the correct mark on construction and selection. Minimal's radio
  repaint recognizes the same name. The regression covers opening, switching both ways and reopening, including
  stored `THEME=1` as Modern.
- **B intentional.** `theme_select` explicitly applies `theme_preset`; the touch is not reaching Appearance.
  Modern's preset enables Light Mode, selects Cobalt and Split, and disables Time in Title; Minimal disables
  Light Mode, selects Graphite and Split, and enables Rounded Corners and Time in Title. Unchanged settings are
  not written again. Presets are preserved. A real V2.1 touch pass records the exact config differences in
  `work/item78/verified-renderer/config.json`; the roadmap records a follow-up if repeated resets become a
  usability problem.
- **C fixed.** V2.1's `list_item_style` has an opaque black four-pixel bottom border in every state. It painted
  over the last four scanlines of the selection after the rounded fill. Changing the rounded drawing path
  reproduced the same cutoff, ruling that path out. Mapped M1 settings rows now suppress that border, retaining
  the 72 px pitch, selection inset, radius and native renderer. `test/m1plus/theme_page.py` captures and checks
  both ends on Theme's rows and Appearance's first and last rows, using V2.1's renderer and input dispatch.
- **D explained; cover resolution retained.** The card's `TheWonderfulWizardOfOZ.m4b` contains the LibriVox
  collection, but no attached image (FFprobe evidence: `work/item78/device-book-artwork.json`). The running
  player's parsed path and `savecover_path` both match this file; its cover type is 4, with no generated cover
  file. Now Playing's blue/orange image is V2.1's random built-in fallback. Home intentionally keeps its disc
  when artwork is absent. A temporary M4B with known embedded artwork displays that artwork in both places on
  the original `V055m` too (`work/item78/covered-home-original.png`); this finding therefore does not justify a
  cover-code change. Added harness cases cover embedded, folder and downloaded artwork, delayed parsing,
  book-to-album changes, unchanged-cover caching and missing artwork, keeping the track identity guard.

**Follow-up gates.** `--dev` **V05Xm**, `work/item78/verified/`, update SHA-256
`659c6b1f787c254b4ef8d2cf1a0a9c3df8c48abf3cb8c80e2fc00faf68ae070f`. Passed: the M1 build audit,
`patch.py` (2,099 scenarios; the existing 652 expected failures in 11 gaps), `boot.py --media` and
`--now-playing`, playback, M4B extraction, the port report (729 classified entries), and 802 unit tests.
The real-renderer `theme_page.py` pass checks marks, preset tap deltas, Theme and Appearance pills and an
actually scrolled System list. Both the mark and pill regressions fail on the original `V055m`; cover tests
pass because D did not require a code fix. Evidence and logs are in `work/item78/`.

Q2's final-source build is byte-identical to 1.6.7 (`e092a7c90372…`). The 37-job comparison initially failed
four player checks for missing `ffmpeg`/`lame`; all four pass when rerun with the installed audio tools on
`PATH`. Its existing upstream host failures (`chapters`, `mp3_gapless`, `peq`, `flac_build`) are reported as
`BASE` in `q2compare.log`, not hidden or counted as new port failures.

**Device follow-up, same image.** Installed through the card updater, with the staged update hash and running
payload hash checked. Theme's mark follows both picks and reopening; Minimal's Theme and Appearance pills
have complete rounded bottoms, including the scrolled Display list. Actual preset writes are retained in
`device-config-writes.json`: Modern changes only Theme, Light Mode, Rounded Corners and Time in Title in
this customized config; Minimal also resets its customized accent to Graphite. The renderer pass separately
checks the original Ivory (7) case. Embedded M4B artwork uses type 2 and `/tmp/coverpic.jpg`; folder artwork
uses type 3 and `/tmp/externpic.jpg`. Both appear in Now Playing and Split Home. The original book remains
type 4 with the disc on Home, its random fallback on Now Playing. Paired screenshots and identity/file traces
are retained. Delayed parsing, downloaded covers and book-to-album identity changes are covered by the MIPS
harness. Temporary device media was removed. After restoring settings and restarting, all saved IPOD values
match the backup, and stored `THEME=1` opens with Modern marked (`device-saved-modern.png`).

## 79. Catch-up to 1.7.0: paused before the M1 patch gate passes (Nov 10)

**Checkpoint, not a completed sync.** The user selected one structural merge, 1.6.7 → 1.7.0,
and requested a stopping point while its gates were still being reconciled. Work is committed
on `sync/1.7.0`; `feature/m1-ipod` and `refs/backup/pre-sync-1.7.0` remain at `f7338bf9`.
`UPSTREAM_BASE` stays 1.6.7. `staging` and `main` are unchanged. The fetch succeeded and sees
tags through 1.8.0, but the user explicitly overrode the cadence recommendation with 1.7.0.
No later merge, release or Phase 4.7 work belongs to this catch-up.

**Implementation retained.** The conflict-only merge is `7f552cac`, followed by focused M1
compatibility, suite and type-check commits. Scratch follows upstream to `0xbc0000`; M1 builds
`xiph.c` and the new generated artwork constants. All 794 hook/site/alias report entries are
classified, including the new unported hooks and call sites. V2.1's USB-mode alias and ID3
converter dependencies are pinned by native-code checks. Classic-only stock functions remain
unresolved and unreachable. M1 keeps its validated selected-row marquee, knob-step navigation,
own Now Playing page, Soloify idle fix, theme marks/pills and Home artwork guards. New feature
families are listed in [the unported register](m1plus-unported.md); suite guarding is unfinished.

**Q2 verification.** The consolidated `q2compare.py 1.7.0 --suites` run completed all 37 jobs.
Its image is byte-identical to upstream (`4aa066c0e9b2…`). Two suite failures were independently
reproduced on upstream's own source and build and reported as `BASE`: `round_ring` invalid reads
for radii 14 and 5, and the player-seam fixture packing an out-of-range unsigned duration.
The root Q2 patch scenario text is unchanged. A narrowly scoped diagnostic continuation runs
the later patch scenarios: adjusted accounting is 2,856 passing scenarios and the failed
round-ring group; radius 0 completes. It does not turn that group into a pass.
Evidence: `work/sync/1.7.0-review/q2compare-gated.log`, `upstream-patch-complete.log`,
`upstream-round-ring-repro.log`, and the snapshot/builds in `work/sync/1.7.0-q2-gated/`.

**M1 verification and current blocker.** Fresh dev **V05Ym** in `work/sync/1.7.0/` builds and
passes the full build audit. Its update SHA-256 is
`46f40c22fccbeb4fb801f7db69e85277e192adbf82f2612c12bc97b4be137d71`; payload text is 653,848 bytes.
The final patch-gate attempt completes with exit 1: **337 unlisted failures, nine formerly
expected checks passing and 27 stale expected-check keys**. It ran without `GAPS_DUMP`.
Earlier attempts crashed in native emulation; the harness now refuses invalid code entries
and prevents re-entry into a failed fixture, while continuing fresh fixtures and reporting
dependent failures. No later M1 gates ran. Tools/unit type preflight passed 35 files, but that
is not a substitute for the pending full gate sequence.

Many failures are new Classic/Q2 layout fixtures or shifted duplicate check ordinals. They are
not accepted as new expected failures. A diagnostic mapping matches 627 of the previous 652
gap statements exactly, with 25 requiring review; the proposal has not been applied. Preserve
existing M1 coverage while adding explicit guards for unported features. In particular, inspect
the native tag-converter mock, paused-scrub touch input and Now Playing/folder information cases
before deciding whether they reveal model errors or payload regressions. Detailed failure lists,
the mapping proposal and gate logs are retained under `work/sync/1.7.0-review/` and
`work/sync/1.7.0-gates/`.

**Source changed after this build.** `c7f79313` separates compact payload-page row heights from
native PEQ's 48 px rows. The M1 payload compiles, but the fix has not been exercised by a fresh
firmware gate run. V05Ym therefore does not represent the checkpoint source and must not be
staged. Preserve its evidence, seed the next build counter above 214 (next V05Zm), and rebuild
before repeating every M1 gate. The main worktree's counter is still 213; do not overwrite the
gate worktree's 214 with it. Repeat the final-source Q2 byte comparison too.

**Resume and landing.** The retained runner is `work/sync/1.7.0-review/m1-gates.sh`; it stops on
the first failure. Resolve the patch integration without dumping new gaps, then complete all six
boot modes, playback, M4B, ID3, headset, LDAC, BlueALSA, ports, unit and `test/fw` tests, type
checks and the real-renderer theme regressions. V05Ym's provisional function diff against the
validated V05Xm reports 358 changed, 200 added and one removed function out of 1,662; regenerate
it for the final build and retain the device checklist. Record final footprint, conflict audit
and gate evidence, update `UPSTREAM_BASE`, then land with `--no-ff` into `feature/m1-ipod`, update
graphify and report drift without another merge. The earlier validated image in
`work/item78/verified/` remains untouched.

**Device pass has not started.** The user reconnected the M1 at `192.168.1.210`; a read-only
state request succeeded. No update was staged or flashed and no settings were changed. After
all gates pass, save settings and boot target, stage the M1 `update.bin` through q2remote, and
let the user flash. Verify installed identity, set Screen Off to Off for the structural checks,
retain Soloify lit/dark idle, theme marks/presets/pills, Home artwork, Now Playing, navigation
and status-bar regressions, then restore saved settings and boot target. Unavailable checks
remain untested; device findings get a separate fix plan. Completion still requires that
recorded device pass.

## 80. Merge step: sync to 1.7.0 on `feature/m1-ipod` (Nov 11)

Completes section 79. 1.7.0 (`85fe884`) is the endpoint the user chose; drift.py's later tags are not merged.
`sync/1.7.0` from `feature/m1-ipod` at `f7338bf9` (backup `refs/backup/pre-sync-1.7.0`). 203 upstream commits:
Classic's own pages (its iPod Now Playing, volume, bar times and scrub cue, Playlists, Search, QR and T9), the
theme engine's configurable slide motion, Cover Flow's flip, thumb, cap and letters, USB Storage's OK to
Disconnect, Chapters for any spoken file, `test/fw` (the firmware's C on the host), Ogg and FLAC tag reading in
`xiph.c`, and the queue-delete and click-queue fixes.

**Conflicts** (`7f552cac`, 16 files): resolved by the runbook's rules, upstream's side with the M1 lines back as
seams. **Follow-ups** `89b1281a` to `c7f79313` are listed in section 79. Three more came from the patch gate,
each a 1.7.0 path the M1 ran with the Q2's geometry:
- `aecec6ba`: 1.7.0's theme default `page.rows.text_x` (36, the Q2's `CF_EDGE`) moved every M1 page row and
  PEQ row's text from 16 to 36 px. `PAGE_X(T)` keeps `CF_EDGE` on the M1.
- `9a20dc00`: the merge dropped `page_list`'s `view_show` seam. Its `widget_set_visible` left the tracks body
  insensitive after Cover Flow's covers handed over, so the list took no touches.
- `1117a662`: `np_beside` (1.7.0's fit of Classic's times beside the bar) ran on the M1's Now Playing open and set
  the slider to x 0, w 375, the times to x −43 and 383. A touch at the bar's right end then landed on the slider,
  and a paused seek's settle timer was cancelled. `np_beside` returns 0 on the M1.

**Suites.** `patch.py` (`6e1276cc`, `e961fb03`): 1.7.0's slide motion and USB eject cases behind `not_ported`;
Classic's level pushes, two-line progress rows, QR page, T9 box and Search behind `if not is_m1plus`; the volume
dialog, glyph opacity and remain-text cases follow `MODERN` and the M1's `-02:04`; `home_after_hold` follows the
M1's Previous latch, spent at dispatch. `patch_gaps.py` rekeyed last (`6017b02c`), with no `GAPS_DUMP`: **694
expected failures in the same 11 gaps**, none new. The 42 added rows are shifted ordinals, Classic fixtures under
the existing Classic gap, and dependents of a failed fixture (b5883083a6.22, the Q2 wheel keys). `gaprun.py`'s
`GAPS_INSPECT` (`541732b7`) runs code after one statement in its globals, for debugging a check.

**Gates** (from `work/gatetree` at `6017b02c`). The Q2 image on the final firmware sources (`1117a662`; later
commits touch only M1 tests) is byte-identical to 1.7.0 (`4aa066c0e9b2`), as section 79's 37-job run found.
On the M1, `--dev` **V061m** in `work/sync/1.7.0/` (update sha256 `5ddac9566849…`) passes the build audit,
`patch.py`, `boot.py` (plain, `--home-menu`, `--media`, `--now-playing`, `--soloify`, `--bar-keys`), `playback`,
`m4b`, `id3`, `headset_io`, `ldac`, `bluealsa`, `ports.py`, `pytest test/unit` (1,184), `pytest test/fw` (3,638),
mypy on `tools`/`test/unit` and `test/fw`, and `theme_page.py`'s renderer checks. 1.7.0's unit tests link host
`.so` files with `clang`, and the dev shell's clang is unwrapped (no `crti.o`). The gate puts nixpkgs'
`clang-wrapper` on `PATH` alone; its `cc` would shadow gcc's, which `test/fw` needs. Logs:
`work/sync/1.7.0-gates/`. The function diff against `V05Xm` (`work/sync/1.7.0-review/fndiff-V05Xm-V061m.txt`):
358 changed, 200 added, 1 removed, of 1,662.

**Unported rows:** configurable slide motion (the M1 keeps V2.1's 200/120 ms) and USB Storage's OK to Disconnect,
beside section 79's rows (the scrolling-label pace, oversized Ogg artwork, Classic's forms, pages and Streaming
pane, Cover Flow's raw wheel).

**For the device pass** (section 78's list too, on `V05Xm`'s ground):
- page rows' text inset (16 px, as `V05Xm`) on Settings pages and PEQ;
- Cover Flow → an album's tracks: the list takes taps and scrolls;
- Now Playing: the slider's ends and the times where `V05Xm` had them; a paused scrub, then a tap at the bar's
  right end, settles at the new place;
- the selected-row marquee, knob-step navigation, Theme's marks and pills, Home's Split art, the Soloify idle,
  the status bar's play icon;
- Hold Return to Home, from a page and from Now Playing;
- Ogg and FLAC tags in the Library (album artist, long values; `xiph.c` is new in the payload);
- slide motion as `V05Xm`.

## 81. A paused drag on Now Playing's bar waits for Play (Nov 11)

Section 80's device pass on `V061m` found one bug to fix: on local Now Playing, paused at 00:20, a drag along the
bar left playback running at 01:17 (`work/sync/1.7.0-device/strip26.png`, s26–s30). The plan is
`.plan/paused-drag.md`.

**Cause.** `ringnav_touch` cancels any scrub and passes a touch on the bar to V2.1, "so a drag seeks the stock way".
V2.1's Now Playing visitor (`0x53b350`–`0x53b384` in `build-m1/stock-demo`) binds the slider's value-changing
(`0x11d`) to `0x53c834`, which resets `BC_IDLE` to 20 and, with the page's mode word (`0xa06f44`) at 0, clears
the page's timer and sets the mode. Value-changed (`0x11c`) goes to `0x53c5d0`, which acts only in that mode: it
calls `0x53c2d8`, which calls `seek_time` (V2.1's `player_seek_time`, which resumes a paused track), restarts the
timer and sets the mode back to 0. A tap takes the same two events, so a paused tap resumed too. The knob's scrub
and Soloify's bar already held a paused target through `np_scrub_end` → `seek_position` (`mclSetSeek` alone).

**Fix** (M1 only). `ringnav_playing` binds `np_bar_touch` (`patch/m1plus_np_view.c`) on `slider_play`'s
value-changing and value-changed after the trampoline's init, so it runs before V2.1's pair (AWTK's newest-first
order). `st.np_drag` records whose a touch is, decided at its first value-changing: 0 undecided (`np_cancel`, which
`ringnav_touch` calls on every touch-down on the bar, resets it), 1 the scrub's (paused), 2 V2.1's.
- Paused, value-changing resets `BC_IDLE` as V2.1's handler did, goes to `np_scrub_drag` (Soloify's path) and
  returns `STOP`. V2.1's mode stays 0, so its value-changed does nothing, and the release seeks once through
  `seek_position`; `settle_poll` keeps the bar on the target until Play, as after a paused knob scrub.
- Playing, both return 0 and the touch is V2.1's, even if playback pauses mid-drag.
- A value-changed with no touch behind it (a value set) is V2.1's, which ignores it in mode 0. If the scrub has
  already ended (`SCRUB_MS` with the finger held still), the release is V2.1's too.
- A `busy` guard skips the value-changed the preview's own value write may send.

No V2.1 address is written. On screen, a paused drag fills the bar white (the scrub's look, as on Soloify's page);
a drag while playing keeps the accent.

**Tests.** `patch.py` (five scenarios after the paused reopen checks): a paused drag previews and seeks once
(`mclSetSeek` 150 + the CUE start, no `player_seek_time`, no `mclSetResume`), holds through `SCRUB_MS` + 5 s and
gives the bar back `SETTLE_PLAY_MS` into playing; a paused tap at the right end seeks once; a playing touch stays
V2.1's when paused mid-drag, and the next paused touch is the scrub's; a value set seeks nothing; and the preview's
own value-changed (an `EchoQueue` machine echoes it) neither ends the drag nor seeks. Against `V061m` the block fails
at its first check (no handler on the bar). `patch_gaps.py` is unchanged: still **694 expected failures in the same
11 gaps**, 2,150 scenarios.

**Gates** (from `work/gatetree` at `2556458f` plus the change). On the M1, `--dev` **V062m** (About: 1.7.0 dev 5)
in `work/paused-drag/V062m/` (update sha256 `62dd2c95e5dd…`) passes the build audit, `patch.py`, `boot.py` (plain,
`--home-menu`, `--media`, `--now-playing`, `--soloify` (its drag still sends one seek), `--bar-keys`), `playback`,
`m4b`, `id3`, `headset_io`, `ldac`, `bluealsa`, `ports.py`, `pytest test/unit` (1,184) and `pytest test/fw`
(3,638), the last two with nixpkgs' wrapped `clang` on `PATH` (section 80). The Q2 image is byte-identical to
1.7.0's, and `q2compare --suites` passes all 37 runs. Logs:
`work/paused-drag/gates/`. The main tree's `.build-number` had fallen behind the gate worktree's (it built a second
`V05Ym`, not used); both now read 218.

**For the device pass** (Screen Off set to Off, restored after):
- paused: drag the bar; it stays paused, the bar holds the target, and Play starts from it;
- paused: tap the bar's right end; the same;
- paused: a knob scrub, then a tap; it settles at the new place;
- playing: a drag and a tap seek as before;
- Soloify, paused: a drag, unchanged.

**Device pass on `V062m` (Nov 11), over q2remote, all pass.** Shots: `work/paused-drag/device/` (s00–s37).
- Paused drag from 00:00 lands on 01:51 and stays paused. The bar holds 01:51 for 16 s, past `SCRUB_MS`,
  and Play starts from it (01:53 two seconds later) (s02–s06).
- Paused tap at the bar's right end lands on 03:20, holds it for 9 s, and Play starts from it (s07–s10).
- Paused knob scrub: a Centre press and six detents back take the white bar to 02:34. A tap during the scrub
  cancels it and settles at 00:43, still paused, for 9 s. Play starts from it (s11–s15).
- Playing: a drag lands on 02:21 and a tap on 01:07, and playback keeps going both times (s15–s19).
- Soloify (Motivation, Liked Songs), paused: a drag lands on 01:56, stays paused and holds it (s27–s30).

After a drag's release, the bar shows the played colour. No shot was taken during a drag, so the white
fill a drag should show wasn't seen; the knob scrub's white fill was (s12).
Screen Off was set back to 1min through the UI (`LIGHTTIME=3`).

## 82. Phase 4.7: Quick Settings, the confirm dialog and Add to Playlist (Nov 12)

The plan is `.plan/phase4-7.md`; `docs/m1plus-ipod-ui.md` item 7 records what shipped. Upstream removed the wheel's
Quick Settings in 1.6.5, so the M1's pull-down is V2.1's own, and the knob stays the volume while it is open.

**Audit** (`99d5ef82`). `patch/m1plus_ipod.json` and `test/m1plus/build.py` pin V2.1's pull-down
(`dialog_dropdown_dialog_init`, `0x475f04`, which takes the window alone; its visitor never moves widgets; states 0
shut, 1 and 2 sliding, 3 open; the pull edge is y < 81), the confirm pop-up (260x180, centred, its prompts ending by
y 106, Cancel and OK 128x48 at y 131) and the playlist page (the row builder `0x53e74c` takes any widget and uses
`widget_get_window`; the page binds no key-up of its own; `PLAYLIST_ADD_MODE` `0xa06f50`).

**Quick Settings** (`4680b1f4`, `6822f494`, `8d55ea55`, `9dbd7068`). `QUICK_NAME` names the window
(`dropdown_dialog` on the M1) at navigation.c's eight sites; `g_dropdown_menu_state` and `g_pressdown_y` alias
V2.1's. `QUICK_EDGE_PX` is 81, and pull-to-search now starts below it, since V2.1 opens its pull-down on any page.
The payload hooks the init (`ringnav_quick_settings`) for the holds on Wi-Fi, Bluetooth and Playback and for
`quick_cancel`; `quick_lock_text` does nothing on the M1 (V2.1 has no `img_lock`). `tools/m1plus_ipod.py`
lays out `dropdown_dialog.bin` as the iPod's Quick Settings.

**The confirm dialog** (`6e0a6001`, `beebec47`). `confirm_dialog` turns V2.1's pop-up into a full-width black
sheet from the top, 208 px tall: its prompts above `CONFIRM_TOP` (112) at `CONFIRM_PROMPT_PX` (22), Cancel and OK
as two full-width rows below them, keeping V2.1's names (`btn_cancel`, `btn_enter`), which V2.1 finds them by.
`test/unit/test_m1plus_ipod.py` is the first unit test of an M1 layout.

**Add to Playlist.** `playlist_rebuild` hooks V2.1's row builder (`0x53e74c`, also a private function), so
`ringnav_playlist` runs on the M1: each playlist page keeps the add mode it opened with (stock's is one global,
which a picker leaves set), and Now Playing's picker keeps its guarded pick on the rows New Playlist rebuilds. V2.1's
New Playlist passes its row, not the window, so on the M1 the hook takes the row's window (`window_of`) and hands
the trampoline the widget it got. `PLAYLIST_KEYUP` (Classic's `pl_keyup`) is `PLAYLIST_KEYUP_ADDR`, unported on
the M1. The New Playlist keyboard needs no rewrite: V2.1's `add_edit` has no `sensitive` prop. Tests: nine
scenarios run V2.1's builder for real (rows per mode, rebuilt in place, the per-page mode, New Playlist's rebuild
from its row, and Now Playing's picker with a fresh and a stale queue); against the build before the hook they fail
at the first add-mode check.

**Gates** (the last build, before the docs): the build audit, `ports.py` (`playlist_rebuild` and the pull-down's
init hooked; `PLAYLIST_KEYUP_ADDR` NOT PORTED), `patch.py` (2,172 scenarios, **689 expected failures in 10 gaps**,
down from 694 in 11: the dialogs' gap closed) and `pytest test/unit` (1,192). The Q2 `update.tar` is byte-identical
to 1.7.0's at each item, and `q2compare --suites` passes all 37 runs.

**For the device pass** (one `--dev` flash; Screen Off set to Off, restored after): the checklist in
`.plan/phase4-7.md` item 7. Two layout notes to look at: the pull-down keeps V2.1's battery, not the bar's, and
Delete File's checkbox keeps V2.1's x 0 and 260 px width, so it sits left of centre on the 320 px screen;
`CONFIRM_PROMPT_PX` 22 was not checked on a preview sheet first.

**Device pass (Nov 12, `V063m`, over q2remote; shots in the session scratchpad).** All 18 final gates passed
(`work/phase4/4.7/gates/summary.txt`). The user flashed it and set Screen Off to Off. Screen Off (1 min), the boot target
(`rockbox`), Gain, brightness, volume, Light Mode and knob mode were put back afterwards. The test playlist and a test MP3
were deleted, and `favourites.m3u` is unchanged.

- **Passed:**
  - **Pull-down:** opens from Home, a list page and Now Playing; a swipe up closes it.
  - **Switches:** a tap toggles; a hold opens the switch's page (Playback Setting → EQ).
  - **Brightness:** the slider's tap and drag both work.
  - **Knob:** turns volume with Quick Settings open, in Navigation and Volume modes.
  - **Return:** with Quick Settings open, Return restarts the track. The user wants this, for full playback control
    in Knob: Navigation.
  - **Light Mode:** the pull-down, confirm sheet and keyboard follow it.
  - **Confirm sheet:** used by Confirm Shutdown?, Delete Song? and Delete Playlist?; Cancel and OK work, and the
    22 px prompt reads well.
  - **Add to Playlist:** works from Now Playing's More menu, including New Playlist name entry.
  - **Regressions:** the volume bar, bigcover, the bar's play/pause icon and the paused drag all pass.
- **Notes confirmed:**
  - The pull-down keeps V2.1's battery.
  - Delete Song's checkbox sits left of centre.
  - The playlist picker is V2.1's stock page.
- **Findings** (to /plan):
  - **A.** With Quick Settings open, a single Centre turns the screen off and brings up the lock screen. Reproduced
    twice; on a plain page Centre selects.
  - **C.** Add to Playlist from a hold menu (All Songs, Folder) closes the menu and does nothing. Now Playing's route
    works.
  - **E.** In Light Mode the confirm sheet is the page colour and has no edge, so it runs into the rows below.
  - **F.** In Light Mode the "Added To Playlist" toast is a black box with dark text.
  - **D (minor).** The System Setting switch is drawn dimmed while you are inside System settings.
  - **B (minor).** The Home row highlight hides while Quick Settings is open and comes back when it closes.

## 83. Phase 4.7's device-pass fixes (Nov 12)

The plan is `.plan/phase4-7-fixes.md`, for §82's six findings; `docs/m1plus-ipod-ui.md` item 7 records the outcome.
Each item's new test fails on `V063m` and passes on the fix.

- **A** (`5a0ca328`). In Knob: Navigation the knob's press arrives as `KEY_POWER` and becomes Centre only where
  `knob_nav_active()` holds, which Quick Settings is kept out of so the turns stay the volume. So the press stayed
  V2.1's power key. `quick_knob_key` (`patch/m1plus_nav_back.c`, called from `m1plus_nav_knob.inc`) sends the press
  through `center_press` while `QUICK_NAME` is on top: a single press closes Quick Settings from a timer that checks
  the same window is still on top and `usable()`; a double press stays the power key. Knob: Volume is unchanged.
  `quick_cancel` stops the timer.
- **C** (`e78cd602`). The hold menu and Home's shortcut opened `localmusic/playlist_page`, which V2.1 lacks; they now
  use `LOCAL_UI "playlist_page"`. V2.1's `playlist_page_init` and row click take the held row's class and add its
  songs through `batch_add_file`, as V1.32 does; `playlist.add_rows` pins those six words, and the build audit checks
  their GOT slots. `patch.py`'s new `UI_PAGES` guard fails any `navigator_to` of a page the build doesn't ship.
- **E** (`208a3c28`). V2.1's confirm init sets the dialog's `highlight` to "", so nothing under the sheet dims, in
  either mode. `confirm_dialog` gives the sheet a 1 px bottom border (`CONFIRM_EDGE`, #666666): #666666 in Dark,
  about #9c9c9c in Light (QEMU, y 207).
- **F** (`4cfeeb34`). `msginfo_dialog.bin` drew its box from a black image. `msginfo_dialog` (checked against the
  stock tree) drops the image for a styled box with a 1 px edge, so Light Mode flips box and text together; Dark is
  unchanged. The new `m1_only` section of `m1plus_ipod.json` pins the stock file's digest. `rippercompleted_dialog`
  has a different tree and is left alone (a row in `docs/m1plus-unported.md`).
- **B** (`3c5560ed`). `paint_selection` hid the page's highlight whenever its window wasn't on top, except under a
  sliding page. `quick_over` adds Quick Settings to that exception.
- **D** (`4978200a`), by design. V2.1's dropdown visitor disables `img_sysset` and `img_playset`
  (`widget_set_enable 0`) and binds no click while `syssetinto_flag` or `playsetinto_flag` is set, so the switch
  dims inside its own settings. `quick.into` pins those words and the audit checks their GOT slots.

**A new finding, not fixed.** The `UI_PAGES` guard found that View Queue in Now Playing's hold menu, with Shuffle
off, opens `playerqueue_page`, which V2.1 lacks (its queue is `dialog/playqueue_dialog`), so it does nothing. It is
gap `07753a9258` in `test/m1plus/patch_gaps.py` and a row in `docs/m1plus-unported.md`, to plan separately.

**Gates** (`V064m`, `work/phase4/4.7b/gates/summary.txt`): all 19 pass. `patch.py` has **690 expected failures in 11
gaps** (§82's 689 in 10, plus the View Queue gap), none unlisted; `pytest test/unit` 1,197; the Q2 `update.tar` is
byte-identical to 1.7.0's and `q2compare --suites` passes all 37 runs. `fndiff.py` against `V063m`: six functions
changed (`home_shortcut_open`, `qm_run`, `quick_cancel`, `ringnav`, `ringnav_about`, `ringnav_paint_bg`) and one added
(`quick_knob_single`). QEMU shots of E and F, before and after in both modes, are in `work/phase4/4.7b/shots/`.

**For the device pass** (one `--dev` flash; Screen Off set to Off, restored after): the checklist in
`.plan/phase4-7-fixes.md`'s Device pass section.

**Device pass** (Nov 12, `V064m` = "1.7.0 dev 7", over q2remote; shots in `work/phase4/4.7b/pass/`). All six items
pass:

- **A:** in Knob: Navigation a single press closes Quick Settings on Home, a list and Now Playing, with the screen
  lit and nothing selected or paused; a double press turns the screen off; turns change the volume; in Knob: Volume
  the press is the power key; Previous restarts the track.
- **C:** Add to Playlist from the hold menu opens V2.1's playlist page from All Songs, Folder, an album and an
  artist's All Songs, to an existing playlist and through New playlist; the database held each song in the right
  playlist. Now Playing's More route still works. The test playlists were deleted (Delete Playlist? sheet too).
- **E and F:** Confirm Shutdown? and Delete Song? have their edge, and the Added To Playlist toast flips, in Dark,
  Light, and Light with Tangerine.
- **B:** Home's row stays highlighted under Quick Settings in Modern and Minimal. **D:** System Setting is dimmed
  inside System settings, as V2.1 does.
- **Regressions:** the pull-down's open and close, the Wi-Fi tile's hold, the brightness slider (back to 68), the
  bar's play icon, the back chevron and the paused drag all work.

Findings, not fixed (to plan):

1. With Quick Settings open, a knob turn's volume bar hides Home's highlight until the bar closes
   (`B-finding-volbar.png`).
2. After Add to Playlist from an album, the album page comes back with the placeholder cover
   (`finding-album-cover.png`).
3. In Light Mode, Delete Song?'s unticked checkbox is a filled grey circle that reads as ticked
   (`E-light-delsong.png`).
4. Switching Theme from Minimal to Modern turns Light Mode on (`LIGHT` 0 to 1, reproduced twice), and the first
   switch to Minimal reset `MINIMAL_ACCENT` from 7 (Ivory) to 0.

Restored afterwards: Screen Off 1 min, boot target `rockbox`, Light Mode Off, Theme Modern, both accents, Knob:
Navigation, volume 11, DLNA (a stray tap switched it off; turned back on). `config.ini` matches the pre-pass
backup byte for byte.

## 84. V064m's device-pass fixes (Nov 12)

The plan is `.plan/phase4-7-pass-fixes.md`, for §83's four findings and the View Queue gap; `docs/m1plus-ipod-ui.md`
item 7 records the outcome. Each new test fails without its fix and passes with it.

- **View Queue** (`d94b0331`). Off Shuffle, `qm_run`'s `QA_QUEUE` opened `playerqueue_page`, which V2.1 lacks. It now
  does what Now Playing's More does (`0x53b14c`): `BC_IDLE = BC_IDLE_FULL`, so the big cover doesn't open over it,
  then `navigator_to(STOCK_QUEUE_DIALOG)` (`dialog/playqueue_dialog`), whose init reads only the player's list. Gap
  `07753a9258` is gone: `patch.py` expects 689 in 10 gaps.
- **The album cover** (`68df709c`). `playlist_page_init` (`0x53eb24`) sets `cur_classtype` to `0xf00b`, so back on
  the album, `albuminfo_page`'s foreground handler (`0x5266d4`) reloads and lays out its list again (`0x526564`),
  recreating the header's `img_albumcover_m` with the placeholder. Its cover timer (`0x5261d8`) sets the art
  (`0x525b00`) only when `albumcover_finishflag` is up, and the album's task raised it long before. When Add to
  Playlist leaves an album page, `qm_cover_again` is bound once to its `EVT_WINDOW_FOREGROUND` and raises the flag
  (`ALBUM_COVER_DONE`, `0xa05a5b`), so V2.1's own setter runs again and still checks the task and the file.
  Restoring `cur_classtype` instead would leave the playlists in `pdeq_showlist`.
- **The volume over Quick Settings** (`e1f228dd`). A knob turn stacks `volume_dialog` over the pull-down, so
  `quick_over` saw the volume on top. With `volume_dialog` on top it now judges the window under it. The volume
  directly over a page still hides its row, as on the Q2.
- **Light Mode's unticked ring** (`6967c953`). V2.1's `unselect.png` is a white ring over a 50% black disc; the Q2's
  is the ring alone. Light Mode keeps mostly-dark images as plates (`LIGHT_SURFACE`), so the ring vanished and the
  disc read as ticked. The new audited `clear_icons` section of `m1plus_ipod.json` ships it un-composited
  (`clear_icon`: alpha × luminance, colour white): mean alpha 0.2238 against the Q2's 0.2229. The build audit checks
  the shipped file against `clear_icon(original)` pixel by pixel. The Theme picker's and the choice rows' rings use
  the same file.
- **Finding 4, by design.** Choosing a Theme applies its `theme.xml` preset (`theme_preset`), as on the Q2: Modern
  sets `light="on"` and Cobalt, Minimal `light="off"` and Graphite (`MINIMAL_ACCENT` 0); Light Mode's Auto is kept.
  The pass's `LIGHT` 0 to 1 and `MINIMAL_ACCENT` 7 to 0 are those presets. No change.

**Gates** (`V068m`, `work/phase4/4.7c/gates/summary.txt`): all 19 pass. `patch.py` has **689 expected failures in 10
gaps**, none unlisted; `pytest test/unit` 1,199; the Q2 `update.tar` is byte-identical to 1.7.0's and
`q2compare --suites` passes all 37 runs. `fndiff.py` against `V064m` (`work/phase4/4.7c/fndiff-V064m-V068m.txt`):
three functions changed (`qm_run`, `ringnav_about`, `ringnav_paint_bg`, the last two through the inlined
`quick_over`) and one added (`qm_cover_again`).

**For the device pass** (one `--dev` flash; Screen Off set to Off, restored after): the checklist in
`.plan/phase4-7-pass-fixes.md`'s Device pass section.

**Device pass** (Nov 12, `V068m`, over q2remote; shots in `work/phase4/4.7c/pass/`). All four fixes pass, with no
new finding:

- **View Queue** (Shuffle off, `PLAYMODE` 3): from Now Playing's hold menu (a Play/Pause hold) it opens V2.1's
  queue. Enlarged Art stayed away for 25 s over it; Previous and a tap outside close it; a row plays (the queue stays
  open, as V2.1's does). The plan's "from All Songs' hold menu" was wrong: View Queue is in Now Playing's menu only
  (`QM_PLAYING`), as on the Q2.
- **The cover:** on *After Laughter*, Add to Playlist from a track's hold menu through New playlist ("t"), then to
  that existing playlist: the album's art came back both times, and the toast showed. The database held both songs
  in "t"; the playlist was then deleted (Delete Playlist? sheet), leaving the table empty as before.
- **The volume over Quick Settings:** a knob turn keeps Home's row highlighted under the pull-down, in Modern and
  Minimal.
- **The checkbox:** Delete Song?'s unticked box is a clear ring in Light and Dark, and ticked shows the accent dot
  (then Cancel). The Theme picker's and Screen Off's rings are clear in Light.
- **Regressions:** the knob's single press closes Quick Settings with the screen lit; the confirm sheet's edge; the
  paused drag stays paused. Previous over Quick Settings on Home is the track key, as Home's Previous is by design.

Restored afterwards: Screen Off 1 min, boot target `rockbox`, Theme Modern, Light Mode Off, both accents (Cobalt,
Ivory), Shuffle, volume 11, Warm Blood paused at its start. `config.ini` matches the pre-pass backup byte for byte.

## 85. Phase 4.8: the Q2-only rows (Nov 12)

[m1plus-ipod-ui.md](m1plus-ipod-ui.md) Phase 4.8 leaves the wheel's and the Return key's features on the Q2, and
marks them `NOT PORTED` instead of listing them as gaps. The roadmap's
[Q2-only list](m1plus-roadmap.md#already-q2-only-by-design) now names them, and Games left
[m1plus-unported.md](m1plus-unported.md).

- **`chord_gate`** (`navigation.c`). It ran on the M1: a knob press (Centre) that started within `CHORD_MS` while
  Previous, Next or Play/Pause was held was dropped whole, and a side key within `CHORD_MS` of a knob press ended
  its hold timer. That is a guard for a thumb on the Q2's rim. The M1's knob and side keys are apart, so it only
  ate deliberate presses. `ringnav_input` now calls it under `!M1PLUS`, as `tick_gate`. Its Return part was inert
  on the M1: the M1's Return is `dispatch_key`'s, which calls stock past the hook. The payload is 928 bytes
  smaller, and the Q2's bytes don't change. `patch.py`'s chord checks (Return's ghost and stale latch, and the
  edge buttons) are `NOT PORTED` on the M1. Its `home_after_hold` check still runs there.
- **The gap groups.** `patch_gaps.py`'s `Games (ipod-ui 4.8, Q2 only)` (196 checks) and `Q2 wheel keys and Key
  Tone (ipod-ui 4.8, Q2 only)` (82) are gone. The Q2 scenarios they covered are now `if is_m1plus: not_ported(...)`
  branches in `patch.py`:
  - Games;
  - the wheel's ticks, Home's ends and list ends;
  - Key Tone on the row change;
  - a dropped wheel press on the idle clock.

  The Q2 runs them unchanged. A BUTTONS dialog's knob steps passed on the M1, so they stay outside the
  branches.
- **Already done.** `buzzeer_switch`, `on_wm_keydown_before_fun` and `WHEEL_TS_READ` were already `q2only` in
  `M1PLUS_PORTS`. The M1's Display has no Corners, wheel or Click With Headphones rows (4.3). Its Library and
  Shortcut have no Games (4.5).

**Gates** (`V069m`, `work/phase4/4.8/gates/summary.txt`): all 19 pass. `patch.py` has **411 expected failures in 8
gaps**, none unlisted, and 108 `NOT PORTED` lines (6 new); `pytest test/unit` 1,199; the Q2 `update.tar` is byte-identical to 1.7.0's and
`q2compare --suites` passes all 37 runs. `fndiff.py` against `V068m`
(`work/phase4/4.8/fndiff-V068m-V069m.txt`): `ringnav_input` changed (`chord_gate` was inlined into it), and
`ringnav_about` (the version).

**For the device check** (one `--dev` flash): on a list in Knob: Navigation, press Play/Pause or Next and, while
it is still down, press the knob: the knob's press opens the row (before, it was dropped). A plain knob press and
Previous's hold (Hold Return) work as before.

**Device check on `V069m` (Nov 12), over q2remote: passed, no findings.** In Knob: Navigation on Home, a knob press
while Play/Pause was held opened Now Playing, and one while Next was held opened Library; each side key still
acted on its release, as on stock (Play/Pause resumed, Next skipped). A plain knob press opened Artists, and
Previous held on a list went to Now Playing without touching the track. Restored afterwards: Screen Off 1min,
boot target Rockbox, playback paused; `config.ini` is byte-identical to the backup
(`work/phase4/4.8/device-before/`). Shots are in `work/phase4/4.8/pass/`.

## 86. Phase 5: tests, and one gate driver (Nov 13)

[m1plus-ipod-ui.md](m1plus-ipod-ui.md) Phase 5 finishes the test coverage that Phase 4 deferred and replaces the
hand-copied gate scripts. Tests and tooling only: no `patch/` source changed, so the M1 image and the Q2's bytes
are the same, and there is no device flash. Phase 6's landing on staging brings the next device pass.

- **`test/m1plus/gates.py`** (9136e1ef, 5ea41625, 9421f936). It runs all 19 gates in order on one `--dev` build and
  stops at the first failure. Per-step logs and `summary.txt` go to `--out`. There is one tier on purpose:
  - every run runs every gate;
  - `--from STEP` reruns from a failed gate on the same build, and refuses a build whose `source_sha256` no longer
    matches the sources;
  - `--release` is `tools/release_m1.py` validate()'s subset (7c88d9a7).

  It needs no hardcoded paths:
  - `patch` always runs with `GAPS_DUMP` unset;
  - q2compare's suites get an ffmpeg bound in with bwrap;
  - unit/fw get nixpkgs' wrapped clang as a short directory of two links, because the devShell's clang can't link
    a host `.so` and the wrapper's long store path breaks the build otherwise;
  - from a git worktree it finds the main checkout's `work/sync/venv`.

  The five written gate lists now point at it (60fafedc).
- **The gap groups** (6008db4d, 428617a8, daf399a5, e7b1fb0f, d477f5e5). `patch_gaps.py` went from 411
  expected failures in 8 gaps to **213 in 2**: Classic and the theme engine (203) and Shortcuts' Playlists,
  Podcasts and Audiobooks (10). Both are unported 1.6.7 features ([m1plus-unported.md](m1plus-unported.md)).
  - The status bar scenarios run on V2.1's bar.
  - Display's checks run on the V2.1 rows; the Q2 Display page is `NOT PORTED`.
  - Pointer dispatch has a V2.1 fixture.
  - The asset checks are resolved.
  - The V1.32-own checks (`config_playmode`, hscroll, the font) are `NOT PORTED`.

  `NOT PORTED` went from 108 to 121.
- **Unit tests** (f11509d1, 8259646b). `test_m1plus_ipod.py` builds a synthetic V2.1 tree for every `REWRITES`
  entry, and `test_every_rewrite_is_tested` keeps that true. `test_ipod.py`'s fit invariants run on both profiles.
  `pytest test/unit` went from 1,199 to 1,266 tests.
- **Pins** (e3943c12). `test/m1plus/build.py --build` now pins `m1plus_ipod.json`'s `private_prologues` and
  `event_abi_words`, the last two sections it didn't pin.
- **`boot.py`** (94e593a5) walks the Quick Settings pull-down and the Carousel Home layout.
- **`test/m1plus/sheets.py`** (1a8868bb) replaces the four review-sheet scripts, as
  `sheets.py BUILD OUT [bar|home|np|theme|all]`. On one build it writes the same files they did.
  `test/ui_preview.py` stays upstream's.

**Gates** (`V06Am`, `work/phase5/final-gates/summary.txt`, one `gates.py` run on a fresh build): all 19 pass, in
about 87 minutes.
- `patch.py` has 213 expected failures in 2 gaps, none unlisted, and 121 `NOT PORTED`.
- `pytest test/unit` passes 1,266 and `test/fw` 3,638.
- The Q2 `update.tar` is byte-identical to 1.7.0's, and `q2compare --suites` passes all 37 runs.

## 87. The aesthetics pass (Nov 13)

[m1plus-ipod-ui.md](m1plus-ipod-ui.md)'s Aesthetics queue was left until every M1 function was ported. This pass
closes it, together with the visual notes scattered elsewhere: roadmap §7's list, §64's findings 6 and 9, the
accent-mapping gap and Configuration's long confirm text. Each fix is its own commit, gated by `#if M1PLUS` or in
an M1-only file, so the Q2's `update.tar` stays byte-identical.

**The user's decisions:**
- Brightness reuses `sset_display`.
- Classic gives every settings icon and the Settings and Shortcut cards one disc in the live accent; Minimal stays
  mono.
- Split shows the whole cover, still, over a dimmed and blurred fill of itself that keeps panning.
- V2.1's orange (`fe7e40`) follows the accent everywhere.

**Review:**
- Step 0 recorded the scattered notes in the queue (1baf3c57).
- `sheets.py` gained a `settings` sheet: Display, System, Controls, the pickers, Configuration and Coverflow, in
  both themes, dark and Light (f133e1b3).
- Its baseline on V06Am (`work/aesthetics/base/`) showed Coverflow's back arrow already gone with the bar's chevron.
- Every item has a sheet under `work/aesthetics/<item>/`.

**The items:**
1. **Display's four V2.1 rows** (6d9963fe). Brightness, Screen Off, Lock screen and Atmosphere Lamp Settings get an
   icon at 12,10 (`DISPLAY_STOCK_ICONS`) and a label at 60, laid out as the payload's rows. The label rests at its
   start, and only the selected row's marquee scrolls it, so "Atmosphere Lamp Settings" no longer shows clipped.
2. **Classic's accent discs** (5e1b357e). `accent_disc` (`ringnav_image_add`) blends each pixel from white to the
   accent's red tone by its distance from the icon's white point, against the disc's (the commonest distance).
   - It covers the settings icons, `home_card_settings*` and `home_card_rockbox*`.
   - The glyph stays white, edges stay smooth, and a `_down` image takes half brightness.
   - Minimal's cards stay grey.
3. **V2.1's orange follows the accent** (7a7c0451). `orange_red` turns a pixel in the orange's hue band (12-23
   degrees), or the pressed rows' brown `362221`, into the same blend of `STOCK_RED`, which `red_map` then takes to
   the accent.
   - Images go through `orange_image`, and only if at least 95% of their solid coloured pixels are in the band.
     V2.1's photographs reach 85% at most and keep their colours.
   - Style colours go through `accent_map` and `ringnav_style_color`.
   - Crimson shows the red itself.
4. **Centred's cover** (a4fdeb67). `img_playcover` goes to x 33, its DLNA twin's, centring it.
5. **Split's knob walk** (e20e47cf). `reveal` scrolls Home by whole `HOME_ROW`s in Split and Full, so no row sits
   half under the art.
6. **Split's whole cover** (6cb4bb52). `home_tex` builds the backdrop and the fitted cover:
   - The backdrop is the cover zoomed to fill, box-filtered, dimmed toward black (or Light's paper) and magnified
     by a B-spline as it pans.
   - The cover is fitted whole inside the panel and stays still.

   The placeholder art is drawn `scale_auto`, as V2.1 drew a fill image at its own size and overflowed the panel.
   A frame costs 3.55M instructions, down from 5.68M.
7. **The surviving notes:**
   - a. The selected settings row's `>` takes the row's text colour (b25fb9b3).
   - b. V2.1's four pickers (Theme, Screen Rotation, USB, Update Local Music) take the settings-page rewrite
     (`m1_only`, `M1_SETTINGS`), which hides V2.1's navbar, so they show one back (1b3eff45).
     - The "frame into the scroll bar" was V2.1's full-height `scroll_bar_m` showing after a knob step on a list
       that doesn't scroll.
     - `ringnav_style_color` now clears its colours when `list_bar` says the list doesn't scroll.
   - c. Configuration's confirm reads "Press again to erase" on the M1, which fits its 240 px row (dad1a4db).
   - d. A red speck at the lower left of Previous and Next in Minimal (d9b4c32f).
     - The foot of V2.1's gradient there (`fa7332`) is deeper than the orange, so `orange_red` gave it a blend
       past red (k down to -17), outside `red_map`'s tolerance of 8, and it stayed stock red.
     - `orange_red` now clamps to red itself.
     - Found on item 4's Now Playing sheet.

**Tests:**
- `patch.py` pins each item (M1 blocks, with Python mirrors of `orange_red` and the disc).
- `test/m1plus/build.py` and `test_m1plus_ipod.py` cover the picker rewrites.
- `patch.py` keeps its 213 expected failures in 2 gaps.

**Gates** (`V06Bm`, `work/aesthetics/final-gates/summary.txt`, one `gates.py` run on a fresh build): all 19 pass,
in about 86 minutes.
- `patch.py` has 213 expected failures in 2 gaps, none unlisted, and 121 `NOT PORTED`.
- `pytest test/unit` passes 1,270 and `test/fw` 3,638.
- The Q2 `update.tar` is byte-identical to 1.7.0's, and `q2compare --suites` passes all 37 runs.
- `sheets.py … all settings` renders every review sheet (`work/aesthetics/final`).

## 88. The aesthetics pass's fixes (Nov 13)

**The device pass** on `V06Bm` (Nov 13, `work/aesthetics/device-pass/findings.md`) passed its checklist and found:
- **A.** Icons and controls changed colour, which the user didn't want.
  - Classic's settings icons all became accent discs, so every icon was one colour.
  - V2.1's radios and the Gain switch took the accent, so on the selected accent row the checked radio nearly
    vanished.
- **B.** Appearance's "Centred Now Playing" rested mid-scroll ("entred Now Playing") and kept scrolling while
  unselected, the problem §87's item 1 fixed for Display's V2.1 rows.
- **C** (Graphite's light discs with white glyphs, low contrast) went with A's fix. **D** (Split's backdrop stays dark
  until Home is rebuilt after Light Mode goes on) and **E** (Modern → Minimal → Modern resets Home to Split) are
  observations, not in scope.

**The fixes** (`.plan/aesthetics-fixes.md`), each M1-only, so the Q2's `update.tar` stays byte-identical:
1. **The accent recolouring is reverted** (finding A), newest first, each a `Revert "…"` commit:
   - ebba3240 reverts d9b4c32f (the gradient's foot follows the accent);
   - e7504eea reverts 7a7c0451 (V2.1's orange follows the accent);
   - c9251766 reverts 5e1b357e (Classic's accent discs).

   The icons are back to V2.1's category colours and the controls to its orange, and the reverts take their
   `patch.py` blocks (`disc_model`, the orange mirror, the gradient foot) with them. The queue entries those commits
   closed are now Won't do ([m1plus-ipod-ui.md](m1plus-ipod-ui.md)).
2. **Settings rows' labels rest on their start** (762c7ce0, finding B). `list_row_core` (`m1plus_nav_rows.c`), which
   every payload row goes through, sets its `hscroll_label` to `only_focus` at offset 0, as Display's V2.1 rows do.
   Stock's default left `only_focus` off, and `list_toggle` narrows a toggle's label to 183 px, so "Centred Now
   Playing" overflowed and scrolled on its own; `marq_moved` takes only `HSCROLL_ONLY_FOCUS` labels, so it also missed
   the selected row's marquee. A `patch.py` block opens Appearance and checks all six rows' labels.

**Tests:** after each item, `patch.py` kept its 213 expected failures (Classic 203, Shortcuts 10), none unlisted and
121 `NOT PORTED`; it runs 2,128 scenarios with item 2's. The unit gate passes and `q2compare` finds the Q2's
`update.tar` byte-identical.

**Gates** (`V06Cm`, `work/aesthetics-fixes/final-gates/summary.txt`, one `gates.py` run on a fresh build): all 19 pass,
in about 87 minutes.
- `patch.py` has 213 expected failures in 2 gaps, none unlisted, and 121 `NOT PORTED`.
- `pytest test/unit` passes 1,270 and `test/fw` 3,638.
- The Q2 `update.tar` is byte-identical to 1.7.0's, and `q2compare --suites` passes all 37 runs.
- `sheets.py … all settings` renders every review sheet (`work/aesthetics-fixes/final`).

**The device pass** on `V06Cm` (Nov 14, `work/aesthetics-fixes/pass/findings.md`) passed its checklist:
- System, Display, Playback and Controls keep their category colours under Cobalt and Crimson.
- The Carousel's Settings card is V2.1's grey again, and the Shortcut card keeps its own blue.
- The Screen Off and Theme pickers' checked radio and the Gain switch are orange and readable on the selected row.
- Now Playing's transport, its gradient and the "Play all" badge are orange, with no red speck; Centred's cover is
  centred.
- Unselected long labels (Centred Now Playing, Atmosphere Lamp Settings) rest on their start.

It found one thing, not a blocker: a selected long label scrolls two or three times, then stays on its end ("ntred Now
Playing") rather than returning to its start. Orange on the Crimson bar reads, with low contrast; that is V2.1's own
look. Screen Off, the accent, Home and Centred were restored afterwards, and the device stays on `V06Cm`.

## 89. Phase 6: 1.7.0-m1.1, the iPod UI's first release (Nov 14)

**The plan changed** (the user, Nov 14): `feature/m1-ipod` already carried upstream 1.7.0 (§80), so Phase 6 released
**1.7.0-m1.1**, not 1.5.9-m1.N ([m1plus-ipod-ui.md](m1plus-ipod-ui.md#phase-6-back-to-syncing)).
- ff8d08b1 planned it and wrote the changelog entry; the roadmap's §5 and the port report mark the iPod UI ported.
- 6c2d9f86 landed `feature/m1-ipod` on `staging` (`--no-ff`; `staging` had nothing the branch lacked).

**Package** (`tools/release_m1.py package`, `work/release/1.7.0-m1.1`): `V1701`, built twice with byte-identical
`update.bin` (`8002650c…`) and ZIP (`91abde4a…`); the release gates (peq, audit, patch, boot, playback, m4b, ldac) and
`test/release_m1.py` pass.

**Against the device's `V06Cm`** (§88's device pass): the source differs only in docs, and the unpacked rootfs only in
the dev flag's three parts: no `q2remote`, no line starting it in `S90play`, and `demo` built without the dev strings
and stale-press log (the patch is 624 bytes smaller). On that match the user skipped the device checklist this once.

**Released:** the draft's first upload was refused (`HTTP 422`, `target_commitish` invalid) until `staging` was on
GitHub; the user pushed `staging` and `feature/m1-ipod`, the draft verified, and it was published on Nov 14. `main`
moved from 1.5.8-m1.1 (f855ff08) to 6c2d9f86. Next: the upstream sync resumes from 1.7.0 ([m1plus-sync.md](m1plus-sync.md)).

## 90. Unported, round 1 (Nov 14)

Round 1 of the unported queue ports the crash fixes and the small upstream fixes that V2.1 also needs, on
`feature/m1-unported-r1`. V2.1 has every fault, so no row closed as native.

**The items**, each built and gated on its own and committed with its tests:
- **1.1** (a6b23d79) `MEDIA_INFO_NULL`: a status request between tracks no longer kills the player (`0x42bfcc`,
  `0x42c4ec` in `PLAYER_PROFILE`).
- **1.2** (e3c380c3) `FLAC_META_EOF`: a FLAC cut after STREAMINFO no longer loops (`0x490660`, `0x492464`). A new
  gate, `faults` (`test/m1plus/player_faults.py`), runs V2.1's own `hciplayer` under `hci_emu`: stock faults or
  loops; patched passes.
- **1.3** (b08097fd) `GENRE_COPY`: a genre over 128 bytes no longer runs into the title (`0x5ecaa0`).
- **1.4** (37895d8c) `mclIsUtf8WithoutBOM` (`0x5d1824`) is `ringnav_lrc_utf8`: an emoji or spaced Korean .lrc is
  read as UTF-8.
- **1.5** (12f3eb16, ed4cdf7a) `createPlayListItem` (`0x4eeca8`) allocates under the database lock, whatever the
  list's order; the multi-select Delete (`0x53dbcc`, `m1plus_nav_playlist_delete.inc`) deletes in one transaction.
- **1.6** (4e106470) `m1plus_nav_input.inc` notes the last pointer event, so `stale_heal` runs on the M1.
- **1.7, 1.8** (9d36d51a, 95513894) `device_reboot` (`0x4e743c`) and `dialog_cardupdate_dialog_init` (`0x471578`)
  save the queue and end cleanly; `state_poll` runs on every M1 build and `wdt_poll` on `--dev` builds only;
  `M3U_DIR_CALL` (`0x4ef434`) gives an import the watchdog's long count.

**Gates** (`V06Mm`, `work/unported/r1/final/gates/summary.txt`): all 20 pass. `patch.py` runs 2,162 scenarios, 0 known
gaps, 115 `NOT PORTED`; `pytest test/unit` passes 1,270 and `test/fw` 3,638; the Q2's `update.tar` is byte-identical
to 1.7.0's and `q2compare --suites` passes all 37 runs.

**The device pass** on `V06Mm` (flashed by the user over `V06Cm`; About: 1.7.0 dev 25), over q2remote:
- 1.1: 75 Next presses on Now Playing at 300, 150 and 80 ms: `hciplayer` kept its pid and kept playing.
- 1.2: a FLAC cut after STREAMINFO is skipped at once when picked and when reached by Next (finding G3 below).
- 1.3: a 200-byte genre: Now Playing and the Library (after Scan music now) show the title whole.
- 1.4: the emoji and spaced Korean .lrc files read as UTF-8 (the font has no emoji glyphs, so those are blank);
  a GB18030 .lrc still reads right.
- 1.5: with "a" (id 1) sorted above "b" (id 0), a New Playlist got id 2 and an import id 3, its songs under it.
  Two ticked playlists went with "Playlist Deleted" and the page reloaded; an imported one went with its songs,
  and a New Playlist reusing its id started empty.
- 1.6: a press with no release: the window manager's pressed flag (`wm+0x104`) cleared about 5 s later.
- 1.7, 1.8: the flash itself left no crash log; demo holds `/dev/jz_watchdog`. A stopped demo (`kill -STOP`)
  rebooted 64 s later with `q2-crash.log` ("demo did not end") and the watchdog reopened. A shell `reboot` with the
  watchdog running came back in 25 s and stayed up (its crash log is expected).

The M1 shows no Restart (only the unported Classic asks for one), so `device_reboot` was not reached; the card
update's hook first runs on the next flash.

Standby and power-off, by the user: after more than 5 minutes in Standby the M1 woke on the same track ("R1 Emoji
Lyrics", 5 of 7, paused). A power-off and power-on came back to that track at 00:00, as Resume Songs keeps a place
only for tracks of 30 minutes or more (the test track is 30 s). Neither left a `q2-crash.log`, and demo held the
watchdog again after the power-on. That completes the watchdog's device pass. Turning it on for release builds is a
separate change.

Restored after the pass: Screen Off at 1 min, shuffle (PLAYMODE 2) and boot-target "rockbox". The config is
byte-identical to the backup. The test folders (`MusicLibrary/R1Test`, `_explaylist_data`) were
removed and the library rescanned. Recently Played and Most Played still list the seven test tracks.

**Finding G3** ([unported doc](m1plus-unported.md#known-issues-on-the-m1)): when the track before it ends on its own,
the cut FLAC sits on Now Playing at 00:00, playing, until Next (45 s and more; the CPU idle). It goes to a fix round.

## 91. Unported, round 2 (Nov 15)

Round 2 brings the player up to the Q2's level, on `feature/m1-unported-r2` (plan `.plan/unported-r2.md`). V2.1's
`hciplayer` is V1.32's code at moved addresses, so every site exists and no row closed as native. The risk was shared
C holding V1.32 literals: step 1 named them all, and an audit now checks the player payload reads only
`PLAYER_PROFILE`'s addresses.

**The steps**, each built, gated and committed with its tests:
- **0** (c1a259d0, 79fb8f89) V2.1's track length is `0xb10e68`, not `0xb10e5c`: Crossfade, the visualizer and the EQ
  carry read the wrong word before (a shipped bug).
- **1** (84e09aa5, a2d8ddad, dc7d0028) the player's V1.32 addresses become named macros with the Q2's defaults; no
  change on either device.
- **2** (f30b5e44, d483d580, 9a037f7a) 2.1's stop, preload and seek fixes and 2.8's `EXIT_HOLD` (G3), with M1 asm
  for `probe_stop_dff`, `forced_eof`, `exit_hold` and `cold_clear`; new gate `natural`.
- **3** (27dc4282, 9487383d) the MP3 and lossy gapless trims (`mp3_gapless.c`, `lavf_gapless.c`); new gate `seam`.
- **4** (db5b0923, b4217de0, 07a27299) the player's command-driven waits (`PAUSE_WAIT`, `CMD_DONE`, `IDLE_WAIT`);
  demo's paced scheduling stays V2.1's (the user's decision); new gate `wait`.
- **5** (3bed7b03, b5a4daee, c17b9677) the press timing and Previous's restart ask; `START_MUTE_CALL` and
  `START_SLEEP_CALL` pinned.
- **6** (03351c96, d0964e92, de29f3cf) the output side: `DAC_RELEASE`, `ao_uninit`, `ao_init`, `USB_BUFFER`, and
  step 5's two start words; new gate `ao`.
- **7** (15265073, f60fa054, 6e24ac45) the Bluetooth resampler's carry (`rs_open`); new gate `resample`.
- **8** (be6be845, 340a5e62) the watchdog on release builds, and `batch_add_file` (Add to Playlist, Add to My Fav)
  under its long count.

**Gates** (`V079m`, `work/unported/r2/final/gates/summary.txt`): all 25 pass. `patch.py` runs 2,163 scenarios, 114
`NOT PORTED`; `pytest test/unit` passes 1,270 and `test/fw` 3,638; the Q2's `update.tar` is byte-identical to 1.7.0's
and `q2compare --suites` passes all 37 runs. Step 8's release build passed the gates too.

**The device pass** on `V079m` (flashed by the user over `V06Mm`), over q2remote with a USB DAC and then the jack;
results and logs in `work/unported/r2/final/pass/`:
- Gapless with no PCM reopen: LAME MP3, iTunes MP3 (iTunSMPB), AAC M4A (FFmpeg's and iTunes' shapes), Opus, Vorbis,
  FLAC. A format change (16/44 to 24/96 and back) drains the old end in full, then reopens; Next during the drain
  cuts it in 10 ms. DSD into PCM drains too. USB holds a 500 ms buffer.
- A song before a junk .dff, .dsf, .iso, frameless .aac or stream-less .wma plays whole, then "Not Supported". An MP3
  with a 3 MB cover after its audio and a FLAC whose STREAMINFO halves its length play whole. Very short and bad
  tracks in a row move on. G3's cut FLAC is skipped in 0.37 s by a natural change.
- Next in a gapless track's last second, Play Next while the next is preloaded, a scrub to 3 s from the end, Next
  onto junk bytes: all right. 281 Next/Previous presses in 3 minutes: `hciplayer` kept its pid and memory.
- 2.7 (screen off, 60 s): paused, `hciplayer`'s main thread wakes 1 a second (V06Mm 20); playing, the whole player
  105 (162); stopped, 3. Play after a 10 s pause: 0.31 to 0.33 s on the jack (V06Mm 0.20 to 0.24, the DAC wait);
  after more than ~30 s, 1.7 s, as V2.1 powers the DAC down (V06Mm the same). 12.7 minutes paused: same pid.
- Watchdog: Add to Playlist for the largest artist (165 songs) ~3 s; the whole music folder to the queue < 1 s;
  Import Playlists with 3,423 entries ~11 s; Scan music now; Refresh Cover Flow and its rebuild: no reboot.
- By ear and over Bluetooth, the user: no clicks at the changes, no burst after a tagged MP3, no pop from DSD, a short
  gap and no pop at a format change, Pause and Play, Crossfade, the EQ with gapless and Previous all right; the
  Bluetooth checks pass. USB storage, a wrong Wi-Fi password and Standby with Bluetooth are left to the user.

**Findings** ([unported doc](m1plus-unported.md#known-issues-on-the-m1)): G4, Play Next leaks the preload it replaces;
G5, View Queue's playing row restarts the song; G6, the command thread wakes ~20 a second while paused. Also seen: the
next file is often opened just after a change rather than ~5 s before the end (order and gaplessness right), and the
known-gap DSDIFF did not cut the song on the device. They go to a fix round.

Restored after the pass: Screen Off at 1 min, boot-target "rockbox". The test folders (`R2Test`,
`_explaylist_data`) and the test playlists were removed and the library rescanned.

## 92. Merge step: sync to 1.7.1 (Nov 17-18)

Step 1 of `.plan/sync-1-7-6.md` (1.7.0 → 1.7.1 → 1.7.3 → 1.7.6; 1.8.x waits for the V1.34 rebase). `sync/1.7.1`
from `staging` at `5dc9fd51` (backup `refs/backup/pre-sync-1.7.1`). 37 upstream commits: playing from a lyric line
and full-screen lyrics on every layout, the App Store's Check for Updates row, the watchdog's stall record, crash logs
kept on the card, Play Next without copying the queue, Cover Flow's big-PNG and progressive-JPEG skip, and more of
`test/fw`.

**Conflicts** (`15eafb90`, 5 files), upstream's side with the M1 lines back as seams:
- `patch/navigation.c`: `np_full`'s new layout keeps `VIEW_DOTS` and restacks the column under its parent on the M1
  (V2.1's Now Playing column is `view_local`'s child, the Q2's the window's); `ringnav_playing`'s lyric touch keeps
  `VIEW_LYRIC`; `ringnav_keylong` keeps `hold_previous`.
- `patch/netupdate.c`: Check for Updates' row map and `check()` keep the M1's Rockbox and Themes skip.
- `tools/build.py`: `VERSION = '1.7.1'` beside the fork's `Q2_TAR_SHA`.
- `docs/internals.md`: upstream's Art paragraph with the V2.1 cover-lock sentence back.
- `README.md`: ours.
An `unifdef` of the Q2 side against 1.7.1 differs only in those seam lines.

**Follow-ups:**
- `cfda9742`: playing from a lyric line on the M1 goes through its own scrub (`np_scrub_drag`, `np_scrub_end` on
  `np_local`); `lyric_seek_hold` is shared, the Q2's `lyric_seek` stays Q2-only.
- `a6f16ddb`: the stall watch's tunables (`STALL_POLL_MS`, `STALL_MS`, `STALL_AGAIN_MS`) and `REC_SIZE` 0x58 (V2.1's
  `platformTypeRegister` passes 0x58 at `0x5dbc44`) in `m1plus_offsets.inc`. The watch skips while `st.wdt_long` is
  set, so round 2's long counts hold.
- `f2b95414`: `suitemerge.py` for `build`, `patch` and `playback`, then the hand hunks: Check for Updates' row ahead
  of the apps on the M1 shelf, the lyric mock's parent, full-screen lyrics on the M1 window's size.
- `b9bc1426`: from the patch gate. `np_line_hold` added the lyric view's `SCROLL_Y` to `widget_to_local`'s answer, but
  V2.1's `widget_to_local` adds each widget's own offset already (`get_offset`), so a held line on the M1 was one
  scroll below the finger. The add is Q2-only. `1546508c` finds the held row by V2.1's geometry in the suite.

`q2only.py`, the `offsets.inc`/`build.py` diff and the hex-literal check found nothing more; 1.7.1's new shared C
names no Q2 image or screen size. `ports.py` classifies all 802 hooks, sites and names, none new.

**Gates** (from `work/gatetree` at `1546508c`): all 25 pass. The Q2's `update.tar` is byte-identical to 1.7.1's
build (`45c5f9787da5`). `--dev` **V065m** in `work/sync/1.7.1/`: `patch.py` runs 2,189 scenarios, 114 `NOT PORTED`;
`pytest test/unit` passes 1,295 and `test/fw` 4,244. Logs: `work/sync/1.7.1-gates/`. The function diff against
`V079m` (`work/sync/1.7.1-fndiff.txt`): 252 changed, 12 added, 0 removed, of 1,685. The added: `lyric_aim`,
`lyric_seek`, `np_line_hold`, `lyrics_aim`, `lyrics_start`, `stall_add`, `stall_find`, `stall_read`, `stall_watch`,
`sh_tagged`, `sh_told`, `reverse_rows`.

**Unported rows:** none; 1.7.1's features all reach the M1.

**For the device pass** (on `V079m`'s ground):
- Now Playing's lyrics: hold a line to play from it (playing and paused), the line under the finger; full-screen
  lyrics on the iPod layout and Modern, and Back to Now Playing;
- the App Store: Check for Updates as the first row, its toast with the count, no Rockbox or Themes rows;
- Play Next on a long queue, and with Crossfade (G4's ground);
- a crash log or stall record on the card after a forced stall (`/mnt/sdcard/` logs, no reboot loop).

## 93. Merge step: sync to 1.7.3 (Nov 18)

Step 2 of `.plan/sync-1-7-6.md`. `sync/1.7.3` from `staging` at `c328a273` (backup `refs/backup/pre-sync-1.7.3`).
97 upstream commits: `navigation.c` split into 13 compilation units (`tools/build.py`'s `NAVIGATION`, with
`navigation.h`), Cover Flow's thumb into `coverflow_thumb.c`, `themes.h` beside `themes.inc`, Smart Wi-Fi (1.7.2),
Groovebox and card games that own the sound, card apps' sections, covers, page windows, URL queues and search icon,
a stalled stream that carries on, Frequent hidden beside Most Played, play-from-a-line removed (a tap toggles full
screen), Classic's bar and covers, and the licence: GPL-3.0-only from 1.7.2 on.

**The split.** `git merge` can't follow functions into new files, so each function of `navigation.c` was merged
three ways (1.7.1, `staging`, 1.7.3) at its new place, the gap above it riding with it, so the M1's `#if`
wrappers, tables and M1-only functions went with their neighbours. Every one of `staging`'s 1,724 seam lines in
`navigation.c` (139 functions, 304 lines at file level) is accounted for (`work/sync/1.7.3/seams-*.txt`): the M1's
`scratch_t` fields, includes, `POD_KNOB` and `LOCAL_UI` went to `navigation.h`; `row_of` beside its one caller in
`home.c`; the M1 lines in `ratings.c`, `volume.c` and `library_lists.c` follow `st`'s fields into `ra`, `vd` and
`ll`; the thumb's M1 stubs into `coverflow_thumb.c`. The seam lines removed went with upstream code that is gone
(play-from-a-line, `home_state`). An `unifdef` of the Q2 side matches 1.7.3 but for seam lines.

**Conflicts** (`b40d4255`), upstream's side with the M1 lines back as seams:
- `navigation.c`: Smart Wi-Fi's POD row ahead of the M1's knob rows; the status bar's `STATUSW_*` names;
  `qm_run`'s V2.1 queue dialog; `shortcut_next`'s M1 row gains Groovebox's slot (never reached on the M1);
  `marq_restart` (new) is shared.
- `addon.c`: the M1 keeps its `ADDON_CAPS`; 1.7.3's `audio`, `sections`, `art`, `window` and `urls` are unported.
- `radio.c`, `tools/build.py` (`VERSION` beside `Q2_TAR_SHA`), `test/peq.py`, `docs/internals.md`: both sides.
- `test/hci_ao.py`, `test/bt_resample.py`: upstream's stall case and Bluetooth check in the fork's case functions.
- `README.md`: ours, then upstream's licence wording (`ac1c5d8f`, the user's call).

**Follow-ups:**
- `3bdd33f9`: the M1's `lyric_seek` goes with 1.7.3's play-from-a-line.
- `7bff7373`: the M1 build compiles `NAVIGATION` unit by unit. M1 code that crossed units got M1-only wrappers
  (`m1_ple_open`, `m1_rate_close`), not exports, so the Q2's objects stay as upstream's; `m1plus_nav_shims.c` holds
  the V2.1 stand-ins `navigation.c` used to define; `m1plus_nav.h` is declarations only; `m1plus_smart_wifi.c`
  stands in for `smart_wifi.c`; `themes.h` gets the M1's boot sites and `OWN_*`; `m1plus_offsets.inc` gets
  `CARD_TOAST`, `CARD_QUIET_MS`, `SMART_*` and `NET_TYPE`.
- `126ba354`: `ports.py` classifies 1.7.3's hooks (`check_cardmount_status`, Smart Wi-Fi's) and Cover Flow's
  `COVERINFO_CALL` as unported: 814 hooks, sites and names, all classified.
- `13a07b39`: `suitemerge.py` for the M1 suites, then the hand hunks: Smart Wi-Fi's and the URL queues' cases
  `not_ported`, `SHORTCUT` `'11'`.
- `0ef7fd01`: the M1's Library hides Frequent, as 1.7.3's does.
- `5a30309e`: from the patch suite. 1.7.3 moves a card app list's first search row to a title-bar icon styled
  `s_img_search`, Tidal's, which V2.1's theme hasn't; on the M1 the row stays.
- `7a6945f7`: Classic's reworded gap checks re-keyed, the cover rows' and search icon's cases `not_ported`, the
  App Store's Groovebox row.
- `592176bf`: from the media gate: the walk's Library rows one up without Frequent (18 rows).

`q2only.py` (481 lines, 41 new after the split's moves): each is Smart Wi-Fi, Groovebox, the caps, a rename or an
`offsets.inc` name, made on the M1 side or ruled out. 1.7.3's `DEFAULT_CONFIG_OFF` Standby default is ruled out: the
M1 keeps V2.1's `config.ini`. No new V1.32 hex literal in code. The stood-in functions: `list_row_core` only lost
`static`; `library_row`'s new `into` and the hidden Frequent row are in `m1plus_nav_library.c`.

**Gates** (from `work/gatetree` at `592176bf`): all 25 pass. The Q2's `update.tar` is byte-identical to 1.7.3's
build (`328c2455ea34`). `--dev` **V066m** in `work/sync/1.7.3/`: `patch.py` runs 2,189 scenarios, 117 `NOT PORTED`;
`pytest test/unit` passes 1,296 and `test/fw` 4,348. Logs: `work/sync/1.7.3-gates/`. The function diff against
`V079m` (`work/sync/1.7.3-fndiff.txt`): 466 changed, 329 added, 224 removed, of 1,778. 220 of the added and removed
are one function moved between objects by the split. Gone: `navigation.o`'s `kb_ramp`, `library_into` and `tones`
(play-from-a-line and Frequent), `upnext_closed`. New (109): the split's `classic_pages` (`kb_*`, `msg_*`, `pl_box_*`,
`search_*`, `slider_*`), the M1's wrappers (`m1_ple_open`, `m1_rate_close`, `m1_home_closed`, `tk_strcmp_m1`),
`m1plus_smart_wifi`'s 7, `addon`'s card-app code (`game_audio`, `art_*`, `search_box`, `urls_start`, ...),
`theme_engine`'s `light_apply`, `light_day`, `groovebox_available`, `np_bar`'s `paint_scrubber`, `remain_due`,
`np_fit_due`, `system`'s `power_poll`, `ringnav_cardmount` and `stall_*`, `radio`'s `fetch_run`, and the pages'
`*_closed` handlers.

**Unported rows:** Smart Wi-Fi; card games that own the sound and Groovebox as a Shortcut; card apps' sections,
covers, page windows and URL queues; card apps' search icon; no TF card toasts after a Standby resume. The App Store
lists Groovebox, as it lists Buddy, though the M1 can't play it.

**For the device pass** (on `V079m`'s ground, with 1.7.1's list in section 92):
- the Library: no Frequent row, Most Played there; every Library and Streaming row opens and Back returns (the
  pages moved to `home.c`);
- Now Playing's lyrics: a tap toggles full screen, a swipe ends it, Back returns; no line plays or is marked
  (1.7.1's hold-to-play is gone, so section 92's lyric items are void);
- Ratings, the volume panel and Playlists' hold menu (their state moved to `ratings.c`, `volume.c`, `playlists.c`);
- Wi-Fi: Spotify and Internet Radio without Wi-Fi toast "Connect to Wi-Fi first"; the radio stays as left;
- a card app's list with a search row: the row opens the search box;
- Cover Flow's thumb absent; the knob scrolls the covers in Knob: Navigation (as `docs/m1plus.md` says), volume in Knob: Volume.

## 94. Merge step: sync to 1.7.6 (Nov 18)

Step 3 of `.plan/sync-1-7-6.md`, its last. `sync/1.7.6` from `staging` at `6ac73e36` (backup
`refs/backup/pre-sync-1.7.6`). 99 upstream commits over 1.7.4, 1.7.5 and 1.7.6: the Library's leaks and full-table
reads (Songs' cover tasks, `songtable` indexes made by each scan, the Unknown row's `limit 1`), Update Local Music
waiting for a running count, Scan Folders' tap, USB Audio/DAC to a host that never reads the card, Cover Flow's
fast spin by letters, the queue's play mark, the status bar's line-up and its own Status Bar row, card apps' sort
icon and live pages, a long EQ preset name, `config.ini` readers taking 255-byte lines, demo's stderr and a
Bluetooth abnormal reboot in `q2-crash.log`, and 34 test commits.

**Conflicts** (`bea8536a`), upstream's side with the M1 lines back as seams:
- `navigation.c`: `theme_rows` moved to `theme_engine.c`, and the M1's two rows (Minimal, Modern) with it; the pull
  prompt is `band_create`'s, its style `STYLE_LABEL_WHITE18C`.
- `coverflow.c`: the M1's `CF_X`, `CF_W` and `PAGE_X` beside `BUILDING` and `CRASH_LOG`; `library_counting` after
  the M1's unported include.
- `addon.c`: the M1's `ADDON_CAPS` (1.7.6's `sort` unported) and its search row.
- `peq_ui.c`: the long preset name's `LONG` with the M1's style names and `UI_W`.
- `tools/build.py`: `VERSION` 1.7.6 beside `Q2_TAR_SHA`.
- `test/remote.py`: `upright_corners`, then the M1's portrait check; `docs/internals.md` both sides; `README.md`
  ours (upstream's licence unchanged).

**Follow-ups:**
- `82da2235`: Songs' leak (`COVER_PUSH`) on V2.1: `albumcoverinfo_init`'s push (`0x4dd17c`) and
  `folderoverinfo_init`'s (sic, `0x4e8410`), their `lw t9` of `_deque_push_back` pinned, become
  `jal ringnav_cover_push`. V2.1's `stAlbumCoverInfo` copy (`0x5db33c`, from its `_type_register` at
  `0x5dbd7c`) duplicates the name (+4) and path (+8), as the Q2's does. `ports.py` classifies
  `specfolder_click` and `check_usb_status` as unported: 817 hooks, sites and names.
- `6230ad5c`: from the patch suite: `ringnav_lyric`'s card-app lookup (`app_lyrics`) reads `REC_TIDAL_ID`, which
  is `M1_UNPORTED` (0) on V2.1, so a Tidal track's lyrics load read the record's first word. Skipped on the M1.
- `1f9f19c0`: `suitemerge.py` for `build`, `headset_io`, `patch` and `playback`, then the hand hunks: Scan Folders,
  the sort icon, a card app's lyrics and the scan's wait through Classic's dialog `not_ported`; the Unknown row's
  album-artist query is `getMusicByAlbumAndAlbumSonger("", artist)` on the M1; Songs' cover tasks on V2.1's
  addresses; the bar's slot gets its row (`batt_top`); the App Store's Apple Music and AirPlay rows; the Classic
  gaps re-keyed.

Reach the M1 unchanged: the `songtable` indexes (the M1 hooks both scans; V2.1's `songtable` has `album`,
`filename` and `time_create`), the Unknown row's `limit 1`, the scan's wait (`library_counting`, Home's count),
`config.ini`'s 255-byte lines, the EQ preset name, demo's stderr in `q2-crash.log`. Not the M1's: Cover Flow's
letters (the thumb, `coverflow_thumb.c`, is Q2-only), the queue's play mark (the Q2's stock queue rows; the M1's
queue is V2.1's `playqueue_dialog`). `q2only.py` (58 lines): Cover Flow's thumb and the M1's own wrappers. No
`offsets.inc` change; no new V1.32 hex literal in code (`0x40504506` is an ioctl).

**Gates** (from `work/gatetree` at `1f9f19c0`): all 25 pass. The Q2's `update.tar` is byte-identical to 1.7.6's
build (`4180497468b4`). `--dev` **V067m** in `work/sync/1.7.6/`: `patch.py` runs 2,200 scenarios, 121 `NOT PORTED`;
`pytest test/unit` passes 1,298 and `test/fw` 8,145 (5 xfailed; 1.7.4-1.7.6's 37 new firmware test files). Logs:
`work/sync/1.7.6-gates/`. The function diff against `V079m` (`work/sync/1.7.6-fndiff.txt`): 489 changed, 344 added,
224 removed, of 1,793. Over 1.7.3's list: 23 more changed, and 16 new: `ringnav_cover_push` (Songs' leak),
`batt_top`, `bar_geom_val`, `bar_scheme`, `bar_theme` (the status bar), `library_counting`, `library_scan`,
`msg_counting` (the scan's wait), `qm_collect`, `rate_album_favs`, `reboot_record`, `lyrics.c`'s `file_text`,
`addon`'s `bar_icon`, `bar_tapped`, `card_path`, `open_list`; `addon`'s `find_tapped` is gone.

**Unported rows:** card apps' sort icon; Display → Status Bar; Scan Folders' tap; USB Audio/DAC to a host that never
reads the card. The App Store lists Apple Music and AirPlay.

**For the device pass** (on `V079m`'s ground, with sections 92 and 93's lists):
- Library → Songs open and Back several times: no growth in `demo`'s memory (`COVER_PUSH`); a folder view's covers;
- Update Local Music, then an album open and Recently Added (the indexes); a library with an Unknown artist or album;
- the status bar's battery in each Battery mode, on Minimal and Modern;
- Settings → Display has no Status Bar row; the EQ page with a long preset name;
- the App Store lists Apple Music and AirPlay; a card app's list keeps its search and sort rows as rows.

## 95. Device pass: V067m, upstream 1.7.6 (Nov 18)

`.plan/device-pass-1-7-6.md` on `V067m` (`staging` `568de096`, `update.bin` `30a8d1300d6e…`), sections 0-7 over
`q2remote`, section 8 and the by-ear checks by hand. Notes, shots and logs: `work/sync/1.7.6-pass/`.

**Passed:** Home's three layouts in both themes; Minimal and Modern only, no Status Bar row; the battery's four modes
lined up on both themes. Every Library and Streaming row opens and Back returns. `demo`'s memory flat over 12 Songs
and 10 Albums rounds (28.5 MB). Update Local Music's wait and count, the `songtable` indexes, Unknown artist and
album. Lyrics, ratings, the volume panel, Play Next on a 491-song queue (and with Crossfade), playlist edits; a
24-character EQ preset name whole and kept over a reboot. Internet Radio plays; the App Store's Check for Updates.
A stopped `demo`: the watchdog reset at ~62 s, `q2-crash.log` written, no loop; a crashed one: its `== stderr`.
By hand: USB DAC, Bluetooth (LDAC HQ, Resume on Connect), gapless, the jack, the knob's Navigation, Scan Folders,
the Wi-Fi-off toasts, Crossfade's fade.

**Findings** (to `/plan`):
- **G (bug):** upstream's `sources.list` has 16 apps, `SH_MAX`, so `soloify_listed()` adds no Soloify.
- **H:** the stall record can't be produced: `SIGSTOP` stops `stall_watch` too; it needs a thread-stopping helper.
- **A:** while charging, the battery percentage follows the charging animation.
- **C:** Cover Flow's knob in Knob: Navigation scrolls covers; section 93 says volume.
- **D:** the lyrics page draws a stray earlier line under the last.
- **F:** an iHeart station's raw `StreamTitle` text shows as the title.
- **B, E:** Unknown Artist has no Unknown Album row; a hold in full-screen lyrics leaves it; PEQ messages break mid-word.

The plan's `/mnt/sdcard` is `/mnt/mmc` on the M1. Apple Music is absent from the App Store: upstream comments it out.
Settings restored (Screen Off 1 min, boot-target `rockbox`); the device stays on `V067m`.

## 96. Fixes from the V067m pass (Nov 18)

`.plan/device-pass-1-7-6-fixes.md` on `fix/1-7-6-pass` from `staging` `788d2bd2`, one item per commit.

- **G, the App Store's cap** (`2b440cc6`, `dbde8482`): `SH_MAX` 16 → 32, as upstream's 1.8.8 (`a8ace2ab`), so the
  live `sources.list` (18 apps) lists whole and Soloify still fits. A test/fw case lists 20 apps and Soloify.
- **H, the stall record** (`27dd431f`): `tstop`, a ptrace helper that stops one thread of `demo`
  (`PTRACE_SEIZE` + `PTRACE_INTERRUPT`), so `stall_watch` keeps running. Tooling only.
- **C** (`aa69c81c`): a doc error. Knob: Navigation scrolls Cover Flow by design (`docs/m1plus.md`); section 93's
  checklist line is fixed.
- **A, the battery while charging** (`3cc4985c`, `ffa4cac6`): V2.1's `power_capacity` never reads the fuel gauge:
  on the cable it follows the charging animation (+10 a step), off it buckets the voltage (V079m the same).
  `ringnav_battery_level` (`system.c`, M1 only) reads `/sys/class/power_supply/battery/capacity`, cached for 1 s,
  and falls back to `power_capacity`. The bar, Percent and the lock screen use it. The path is still to confirm on
  the device.
- **D, the stray lyric line** (`6cfdc48c`, `40e7b958`): AWTK's `scroll_view` relayout, also during a paint, sizes
  the content to the rows and clamps the offset, so the last lines, centred by `lyric_pad` past the end, dropped
  and an earlier line showed. The last row now holds the half view (`lyrics_fit`, `lyrics_line_h`). M1 only;
  upstream's tap-a-line (`4f0151d8`) will need `lyrics_line_h` at the next sync.
- **F, iHeart's title** (`9eceeedf`, `da077f34`): `icy_title()` in `video.c` turns a `key="value"` `StreamTitle`
  into "artist - title" (or either alone) and leaves any other title untouched. In `q2video`, not `.scratch`.
- **E** (`4a143628`, `812a062f`, `e6c2fbaa`): a lift on full-screen lyrics is a tap only before `LONG_PRESS_MS`;
  the PEQ bar has `word_wrap`, and sits 8 px in from each edge with the tabs where they were.
- **B:** closed. Upstream and V2.1 give Unknown Artist only the All Songs row, which lists untagged songs.

The first `gates.py` run failed at `q2compare`: G, D, F and E changed the Q2's `update.tar`. They are now M1 only
(`#if M1PLUS`; `7acf682b`, `2af69da6`, `d5b2683a`, `02e82085`, `724a3542`), so the Q2's stays byte-identical to
1.7.6's; upstream PRs could carry them to the Q2. test/fw builds the Q2's side, so their test/fw cases are kept and
skipped (`m1_only`); test/m1plus/patch.py checks G, D and the hold on the M1, and nothing runs the PEQ bar's tests
until test/fw has an M1 build.

The M1's `.scratch` is at 124,472 of 128 KB (about 6,600 B left).

**Device checks** (the next pass):
1. The App Store lists all 18 upstream apps and Soloify, scrolls to the last row; Check for Updates works.
2. `tstop` on `demo`'s main thread: the stall record is written before the watchdog reset.
3. `cat /sys/class/power_supply/battery/capacity` exists; on the cable the % matches it, not the animation.
4. A 10-line LRC 2 s apart: at the last line, full screen on and off leaves no stray line; the last lines don't
   drop and glide back (an ~8 px glide entering full screen is expected); iPod and Centred layouts.
5. The iHeart station shows artist and song; a normal station is unchanged; a mid-play title still refreshes.
   If the raw text shows, capture its `StreamTitle` from `/tmp/q2video.log`.
6. A ~0.7 s hold in full-screen lyrics stays, a tap leaves; a long PEQ status wraps at a space; "Preset loaded…"
   has margins and both tabs still switch, tapped near the edges.

## 97. Device pass: V07Rm, the V067m pass fixes (Nov 19)

`.plan/device-pass-1-7-6-fixes-check.md` on `V07Rm` (`fix/1-7-6-pass` `b0eed389`, `update.bin` `6819f6f62e53…`,
About "1.7.6 dev 5"), over `q2remote`; the user unplugged the cable for the battery's second half. Notes, shots and
logs: `work/sync/1.7.6-fixes-pass/`.

**Passed:**
- **G:** the App Store has 16 rows, Soloify last, and scrolls to it; Check for Updates reports. Section 96's "18
  upstream apps" counts Apple Music (commented out) and Rockbox and its Themes (hidden on the M1): 15 are listed.
- **H:** `tstop` held `demo`'s main thread 50 s: `q2-stall` at +23 s (`age 20001 ms`, `state t`,
  `wchan ptrace_stop`) and again at +48 s; after the detach the record went, `demo` kept its pid, no reset. The
  optional hold to the reset was skipped: the boot target is Rockbox, which has no `q2remote`.
- **A:** `battery/capacity` exists (100, Charging, then Full, then Discharging off the cable). Percent and the lock
  screen show 100 throughout: no animation steps.
- **D:** at the last line, playing and paused, full screen on and off leaves no stray line and the last lines
  hold, on Modern, Minimal and Centred Now Playing.
- **E:** a 0.7 s hold in full-screen lyrics stays, a tap leaves. "Folder missing or unavailable" and "Preset
  loaded; choose Apply to activate" wrap at a space, 31 and 38 px in; both tabs switch tapped at x 20 and 302.
- A normal station (SomaFM) shows artist and title, and a mid-play change refreshes. Home, Now Playing and Library
  lists open and Back returns; no `q2-crash.log`.

**Findings** (to `/plan`):
- **F (not fixed):** KIIS FM's `StreamTitle` is `Artist - text="Title" song_spot="M" MediaBaseId="…" …`: plain
  text first, then space-separated pairs with `text`, not `title`. `icy_title()` stops at the first token that
  isn't a pair, so the raw pairs still scroll on the third line (the artist shows on the second). Songs and the
  station ID (`LA's #1 Hit Music Station - text="102.7 KIIS FM" …`) both take this form; see `icy.log`.
  `/tmp/q2video.log` doesn't exist on the M1: the title is in `/tmp/q2radio.state`.
- **J (docs):** `docs/remote.md`'s `tstop` build makes a binary the M1's kernel refuses (ENOEXEC, shown as
  `syntax error: unexpected "("`): the M1's userland is NaN2008 (`e_flags` `0x70001405`), so the clang line needs
  `-mnan=2008`. Its `pgrep demo` also matches the `q2remote` shell; use `pidof demo`.
- **K:** a radio-list picker (Screen Off, Theme) sometimes closes on the press and the same touch lands on the page
  below: picking Off opened Brightness, Modern toggled Light Mode. Stock or ours is unchecked.
- **L:** when the battery went Charging → Full, the radio pages drew Percent's "1" white and "00%" still green;
  Home redrew it all white.
- **I:** the App Store's toast says "1 app can be updated" while File Browser and Soloify both say Update.

Settings restored (`config.ini` byte for byte, Screen Off 1 min, Battery Icon, boot-target `rockbox`); the test
folder was removed and the library rescanned (492 songs). The test WAV stays in V2.1's play history (`recentplay`,
`oftenplay`) and the queue. The device stays on `V07Rm`; `V067m` is kept as `/mnt/mmc/.q2/update-V067m.bin`.

## 98. Fixes from the V07Rm pass (Nov 19)

`.plan/v07rm-pass-fixes.md` on `fix/1-7-6-pass` from `d814c815` (§97), one item per commit. All of it is M1 only, so
the Q2's `update.tar` should stay upstream's.

- **J, the docs** (`e48ba6f2`): `docs/remote.md`'s `tstop` build needs `-mnan=2008`. The M1's userland is NaN2008
  (busybox `e_flags` `0x70001405`); without it the kernel refuses the binary (ENOEXEC, shown as busybox
  `syntax error`). It also says `pidof demo`, not `pgrep demo`, which matches the `q2remote` shell's own command
  line. `tools/tstop.c`'s test path is fixed too.
- **F, iHeart's title** (`efd1ae7b`, `fb26dd1c`): `icy_title()` (`patch/video.c`, M1 and the PEQ host only) also reads
  KIIS FM's `Artist - text="Title" song_spot=…` form: plain text, " - ", then pairs. `text` is a title key, and the
  plain prefix is the artist ("Rihanna - Rude Boy"); an `artist=` pair beats the prefix. The prefix counts only when
  the first pair comes right after " - ". Any other title with a " - " (`A - B`, `A - text=unquoted`, `A -text="x"`)
  stays as it is. The tests cover the KIIS song and station ID, the 255-byte cut and those negatives
  (`test/peq.py`, `test/fw/test_video.py`).
- **L, Percent half green** (`07f13673`, `e88e8f01`): `bar_sync` runs during the paint, where the M1 drops the slot's
  invalidate (#116), and `batt_key` is updated at once, so no later frame repainted it. Charging to Full at 100 %
  keeps the width, so only the "1", under another dirty rect, went white and "00%" stayed green. `bar_repaint` is now
  armed on a key or mode change too, and in the dark-bar branch. It lives in `navigation.c` because `bar_sync` does.
  The old same-width 99 to 88 assertion in `test/m1plus/patch.py` encoded the dropped invalidate; it now expects the
  repaint, and a new case turns the charge icon to the plain battery at 100 %.
- **I:** closed as intended. The card's `/mnt/mmc/.q2/apps/` has tags for `filebrowser`, `podcasts` and `spotify`
  only. Soloify was installed by hand, so it has no tag, and a manual install's Update isn't counted by the toast
  (`docs/internals.md`, App Store). No code change.
- **K:** closed, not reproduced. A finger tap's raw Goodix-CTP events have the same two-frame form as `q2remote`'s
  `m1_tap`: pressure 1 then 0 in the first frame, then 1, then 0 about 30 to 100 ms later. The Screen Off picker
  stays open after a pick, for a finger tap and in 10 `q2remote` trials alternating 5min and Off, with no
  tap-through. The user thinks spotty Wi-Fi during the pass caused the stray taps (a tap sent on a stale
  assumption) and will report it if it comes back in use. No guard added.

Gates: all 25 passed on V07Um (`work/sync/v07rm-fixes/build`, from `e88e8f01`, run `work/gates/20261119-170132`; `update.bin` `ca08836d…`). q2compare: the Q2 `update.tar` is byte-identical to 1.7.6's.

**Device checks** (the next pass, `.plan/v07rm-pass-fixes-check.md`):
1. KIIS FM (radio Favourites) shows the song alone on line 3, split into artist and song; read the title from
   `/tmp/q2radio.state`. If the marquee still looks overdrawn, it is a new finding.
2. On the next Charging to Full (or by changing Battery mode during playback), Percent is one colour.
3. Finger and `q2remote` taps on Screen Off and Theme: note any tap-through.
4. The App Store lists 15 upstream apps and Soloify; the toast doesn't count a manual install's Update.

## 99. The V07Um device pass (Nov 19)

V07Um (§98, `update.bin` `ca08836d…`) flashed by the user over V07Rm, checked over `q2remote` with
`.plan/v07rm-pass-fixes-check.md`; notes and shots in `work/sync/v07rm-fixes-pass/`.

- **F, iHeart's title: pass.** KIIS FM shows the artist on line 2 and the song alone on line 3 ("The Weeknd" /
  "Can't Feel My Face"), with no raw pairs and no overdrawn marquee. Over 15 minutes the title alternated between
  songs and the station ID ("LA's #1 Hit Music Station - 102.7 KIIS FM"), and Now Playing refreshed each time.
- **L, Percent: pass so far.** The cable was in at 100 % Full, so there was no Charging to Full to watch. Cycling
  Battery through all four modes during playback redrew the bar whole each time, one colour, with no second battery;
  the radio page drew 100 % whole. The real Charging to Full is still to be seen by hand.
- **I, App Store: as intended.** 16 rows ending in Soloify (Update); Check for Updates says "1 app can be updated";
  `.q2/apps/` has tags for File Browser, Podcasts and Spotify only.
- **K, Theme tap-through: not a bug; §98's "not reproduced" stands.** With Minimal selected, a tap on Modern
  switched the theme and Light Mode went from Off to On, over `q2remote` and by finger. That is Modern's preset,
  not a tap: `assets/themes/modern/theme.xml` has `<option setting="light" preset="on" keep="auto"/>` (Minimal's
  is `preset="off"`), and `theme_select` applies it live (`theme_preset`). The picker never closed: the shots
  after each pick (`33-theme.png`, `34-min.png`, `35-mod.png`) show it open, the rows moved to the new theme's
  layout and the new theme marked. `theme_pick` doesn't close it. The finger capture (`k-finger.bin`) is three
  ordinary taps. The first frame of each ends with no pressure, so the touch thread posts nothing for it
  (docs/internals.md, Input queue), and each tap is one click. No guard was added (plan step 3b dropped).
- **Regression: pass.** Home, Library and Now Playing open, Back returns, the play key toggles the bar's icon; demo
  kept its boot pid, and there is no new crash log or stall record. The optional stall-to-reset check was skipped
  (it passed on V07Rm and is unchanged).

A chained `q2remote` tap during the pass picked Korean on System's Language row; it was set back through the UI.
Afterwards Screen Off went back to 1min through the UI, `config.ini` is byte-identical to the backup and the
boot-target is `rockbox`. The M1 stays on V07Um.

## 100. 1.7.6-m1.1 (Nov 21)

The user (Nov 21): release what `staging` carries, upstream 1.7.6 with the unported rounds (§90, §91) and the 1.7.6
pass fixes (§96, §98).
- 18d8ea66 wrote the changelog entry; cc3dbe3e dropped its "Not on the M1 Plus yet" bullet (the user's call). The port
  report (docs/m1plus-unported.md) still lists what isn't ported.

**Package** (`tools/release_m1.py package`, from `work/gatetree` at 18d8ea66, `work/release/1.7.6-m1.1`): `V1761`,
built twice with byte-identical `update.bin` (`28ec368d…`) and ZIP (`0974613a…`); the release gates (peq, audit,
patch, boot, playback, m4b, faults, ldac) and `test/release_m1.py` pass. The source differs from §99's `V07Um`
(e88e8f01) only in docs.

**The notes change without a repackage:** `source_sha256` hashes no docs, and `upload` writes the notes from the
changelog each time, so after cc3dbe3e the package's `release.json` took cc3dbe3e as its `revision` and a second
`upload` refreshed the draft's notes and target. The tag carries the changelog its notes come from.

**Released:** the user pushed `staging` (18d8ea66, then cc3dbe3e), the draft verified (the asset downloaded back and
compared), and the user published it on Nov 21 (05:58Z). The tag `1.7.6-m1.1` is cc3dbe3e, and `main` moved from
c4cd4883 (1.7.0-m1.1 and §89's docs) to cc3dbe3e. The release build wasn't flashed; the M1 stays on V07Um. Next: the upstream sync
past 1.7.6 waits for the V1.34 rebase (`.plan/sync-1-7-6.md`).

## 101. Merge step: sync to 1.8.1, the Q2 on stock V1.36 (Nov 23)

`.plan/sync-1-8-1.md`, one step on its own: 1.8.1 rebases the Q2's patcher from stock V1.32 onto V1.36 (`ZIP_SHA`
`4e298cab…`; the user added `stock/Q2 Firmware V1.36.zip`). `sync/1.8.1` from `staging` at `37940d26` (backup
`refs/backup/pre-sync-1.8.1`). 301 upstream commits (247 not merges, 19 of them tests) over 1.8.0 and 1.8.1: Scan
Song Durations (`durations.c`), Battery History, the USB charging guard, Headphones Required, playlist Sort,
Playlist View: Cover Flow and each playlist's art, Fast Navigation's letters and years, AirPlay on Now Playing's ⋯
page, card apps' field rows, ⋯ page, hearts and now playing, the themes' Cover Flow shelf geometry, the volume
dialog with the screen off (#303), `q2cgi` in place of the Wi-Fi transfer's stock CGIs, and three shell commands
that no longer take a user's name (lyrics, a picked cover, a folder's delete).

**Conflicts** (`48a59508`, 28 files), upstream's side with the M1 lines back as seams; `unifdef -DM1PLUS=0` of each
merged `patch/*` file equals the tag's but for seam lines:
- `navigation.c` (24 hunks): `battery_now`'s M1 level, the display rows' arrays, the Shut Down?/Quick Settings hold
  code, and `np_art`'s `now_cover_written` order (the unifdef check caught it).
- `peq_player.c` (33 address hunks): the in-file V1.32 defaults carried to V1.36 by a map.
- the five suites the M1 had refactored, merged by text (`suitemerge.merge`); `system.c`'s `logo_refused` per model.

**The V1.36 rebase on the M1's side:** q2compare and the gates take the V1.36 ZIP, the stock-fs cache keyed by
`ZIP_SHA` (`92e6ff68`); `m1plus_q2.inc`'s 15 addresses and `LOAD_DIRECTORY_RET` (`fc7b9890`); `CALL_SITES['q2']`
carried word by word to V1.36's demo, 14 new sites in, `SCAN_LIMIT` and `MQA_ACCEPT` out, the M1's own
`PLAYER_BASE` 0xe10000 (upstream's is 0xe20000), shims for `check_forbid_play_no_headset` and
`sort_playlist_addtime` (`234414ba`); V2.1 values for the new `offsets.inc` names, the shelf's `CF_EYE`/`X1`/`XS`/
`Z1`/`ZS` gone into the themes (`c72fb3f9`). Upstream drops MQA and the scan limit with V1.36; the M1 keeps both in
`m1plus_mqa.c` and `m1plus_scan_room.c` (`f321f6df`).

**Follow-ups:**
- `9013d29e`, `aa0e4f8e`: the M1's playlist delete waits out playlist art's reader through `pl_db`, as upstream's
  writes do; `durations.c` waits for V2.1's `scanmusic_dialog` by its name.
- `751ed24a`: Cover Flow's side-cover taps at the theme shelf's projected places (98 and 125 px).
- `8a5c16be`: the M1's own scratch cap, `M1PLUS_SCRATCH_MAX` 160 KB (the `--dev` build was 324 B past 128 KB).
- `84a0e08f`: Home's Cover Flow row is `img_/label_cover_flow` upstream since 1.8.1 (stock V1.34's Album Wall card
  took `img_coverflow`); the M1's carousel binds `img_coverflow`, so the row had no click. `home_list` names it back.
- `4596d0ad`: 1.8.1 fills Cover Flow's frame as BGRA and makes it `LCD_BGRA8888`, which was `M1_UNPORTED` (0) on the
  M1: a frame with no format. V2.1's bitmap formats are AWTK's, 3 BGRA. The patch suite's frame check found it once
  its host render took the M1's Minimal (260 rows) instead of the Q2's.
- `d0996ffa`: 1.8.0's three shell-command fixes, which `build.py` patches outside `CALL_SITES`, so the port report
  never asked for them. V2.1 makes the same three calls with a name a user controls, run as root: no lyrics chosen
  (`rm -rf`, `0x537d24`, joined to the `LYRIC_SAVE` row), a picked cover (`cp -f … '/tmp/externpic.jpg'`,
  `parseplaycover_thd` `0x4df154`, `COVER_PICK`) and a folder's delete (`remove_file` `0x4e1364`, `FOLDER_RM`).
- `f001fcfb`: 1.8.1's `bar_sync` repaints the whole bar after the frame on any battery change, as the M1's block did
  (#116, V07Rm's L); the block goes.
- `a42244d4`, `79297dae`, `e2945148`: the suites. The merge missed upstream's `Handlers` hunk, left the duration
  helpers in a Q2-only block and split the Q2-only playlist block around the new playlist art cases; suitemerge took
  V1.36's unlimited scan. `free`'s lazy GOT slot is stubbed on every M1 machine (each shutdown path now frees the
  duration jobs), a call may run 200k instructions (the M1's theme paint is about 106k since 1.8.1), and the M1's
  shelf machine has the card mounted (`card_mounted` before a remove). The Classic gaps re-keyed (22), one passes now.

Not the M1's, each with its `not_ported` line: the volume dialog's tick before it is the key target (`VOL_DARK`: the
knob is V2.1's volume keys), More's Artist info (`MORE_ARTIST_CLOSE`: no `artistinfo_page`), Playlist View: Cover
Flow, Headphones Required. The Q2-side Playback cases in the copies still expect V1.32's 15 rows (V1.36 has 13);
the gates don't run the Q2 side of the copies.

**Decisions for the user:** `q2cgi` (the Wi-Fi transfer's CGIs build shell commands from a request, as root) is in
V2.1 too and stays unported, its row in [m1plus-unported.md](m1plus-unported.md); the M1's own 160 KB scratch cap;
Cover Flow takes the themes' new shelf geometry; Minimal's accent default is Graphite (upstream); Home's row keeps
`img_coverflow`.

`q2only.py` (481 lines): almost all the Q2's thumb (`coverflow_thumb.c`), `offsets.inc`'s Q2 values and the Q2's
Display, Power and Playback pages; the M1 follows the playlist delete's `pl_db`. No new V1.36 literal reaches M1
code; of the names `M1_UNPORTED` on the M1, only `LCD_BGRA8888` reached an M1 path (fixed above); `TIMER_CTX` in
`qm_edit_run` is reached only from the playlist covers, which nothing opens on the M1.

**Gates** (from `work/gatetree` at `cf67da7e`): all 25 pass. The Q2's `update.tar` is byte-identical to 1.8.1's build (iPod `567650b6d4a7`). `--dev`
**V07Ym** in `work/sync/1.8.1/` (`update.bin` `bfeda7129d91…`): `patch.py` runs 2,274 scenarios, 125 `NOT PORTED`, 211
checks in the two known gaps; `pytest test/unit` passes 1,519 and `test/fw` 8,580 (11 skipped, 3 xfailed). Logs:
`work/sync/1.8.1-gates/`. Four suites needed the M1's side of 1.8.1 on the way: the media walk reads Long Songs'
lengths from `durations.c`'s `ringnav-durations-v1` (`b98d5f20`) and asks for `covers_touched` (`f4d05397`); `id3.py`'s
gain slot stays V1.32's on the M1, which the rebase had moved (`30741a7b`); and the gates' pytest names nixpkgs'
SQLite to `ctypes.util.find_library` (a `sitecustomize`, `cf67da7e`), which 1.8.0's playlist art and durations tests
load for real: the lookup found nothing here (no `ldconfig` cache, no SONAME), and a preload would bind past the
harness's mocks. The function diff against `V07Um` (`work/sync/1.8.1-fndiff.txt`): 495 changed, 190 added, 22
removed, of 1,963.

**Unported rows:** Headphones Required, playlist Sort, Battery History, the USB charging guard, Playlist View: Cover
Flow and playlist art, Fast Navigation, Scan Song Durations, AirPlay on ⋯, card apps' `field more fav now`,
`DIALOG_CLOSE` (V2.1 has the same fault, `0x64f350`), `QS_PULL_Y`; the Wi-Fi transfer row gains `q2cgi`; the MQA
side chain row notes that 1.8.1's `peq.py` dropped it.

**For the device pass** (`--dev` **V07Ym**, `work/sync/1.8.1/update.bin`, on `V07Um`'s ground, the fndiff checklist):
- MQA (a file shows its badge, the MQA mode setting) and Update Local Music on a large library;
- Cover Flow: the shelf (its new geometry, the colours: the frames are BGRA now), side-cover taps, Centre;
- Home's Cover Flow row opens Cover Flow (`img_coverflow`);
- Settings → Playback's rows; the status bar's battery while charging and as the level drops;
- Download Cover & Lyrics: pick a cover, pick no lyrics; delete a folder (all three without the shell);
- Last.fm login, card apps, volume and the knob.

## 102. Device pass: V07Ym, upstream 1.8.1 (Nov 23–24)

`.plan/device-pass-1-8-1.md` on `V07Ym` (§101: `staging` `668fe0d1`, `update.bin` `bfeda7129d91…`, About "1.8.1 dev
3"), flashed by the user over V07Um. Sections 0-7 over `q2remote`; the user did section 8 by hand on Nov 24. Notes,
shots and logs: `work/sync/1.8.1-pass/`.

**Passed:**
- **0, the flash:** V07Um before (`demo` `cefb9ef4…`), `ringnav-lengths` there and no `ringnav-durations-v1`; after
  the user's OK `demo` is `7350901c…`, the build's, and About reads "1.8.1 dev 3" (`0-about.png`); no new
  `q2-crash.log`.
- **1, Home and the bar:** boot with no stall; Split, Full and Carousel on Modern and Minimal, Light Mode on and off
  (`1.1-home-*.png`). Home's Cover Flow row opens Cover Flow by a tap and by the knob and Centre in every layout, and
  Back returns (`1.2-*-coverflow.png`; `84a0e08f`). Theme offers Minimal and Modern only; no Playlist View, Fast
  Navigation or Scan Song Durations rows (`1.3-display.png`, `1.3-theme-options.png`). Minimal shows Graphite
  (`1.4-minimal-appearance.png`). Each Battery mode on both themes, with no stale digits or second battery
  (`1.5-*-battery-*.png`).
- **2, Cover Flow:** true colours on Modern, Minimal and Light Mode's paper, Lover as in Now Playing
  (`2.1-light-coverflow.png`, `2.1-lover-play.png`; `4596d0ad`); the side covers at the shelf's places, unclipped
  (`2.1-modern-coverflow.png`, `2.2-minimal-coverflow.png`); a slow swipe moves one cover, a fast one settles on one
  (`2.3-swipe-*.png`); a tap on the first or second side cover, each way and on both themes, centres it (`2.4-*.png`;
  `751ed24a`); Centre and a tap open the tracks, Back returns to the same cover, a long press opens the album menu
  (`2.5-*.png`). The track lists show no lengths, so none stale (`2.6-tracks-scrolled.png`): Long Songs hadn't
  measured yet.
- **3, the Library:** all 20 rows open and Back returns (`3.1-row-*.png`). Long Songs measures through `durations.c`
  (489 songs in 2-3 s); Cancel at 365 keeps a partial cache, the next open goes on from it, and 4 songs over 10
  minutes list (`3.2-measuring-*.png`, `3.2-reopen-b.png`). `ringnav-durations-v1` starts `Q2DUR2`, 8 + 489 × 24
  bytes, and a third open measures nothing. Update Local Music takes ~15 s, 489 songs before and after, with no
  durations pass after it (`3.3-update-*.png`, `3.4-longsongs-after-scan-a.png`). A rated song and album list in Top
  Rated, Loved and the rated albums (`3.5-*.png`), then are unrated, the rating files byte-identical to the backup.
  The card holds 489 songs, so the 65,000-song scan wasn't tried.
- **4, playback:** every Playback row and no Headphones Required (`4.1-*.png`). MQA saves at once and holds over a
  reboot (`4.2-mqa-after-reboot.png`); the card has no MQA file for the badge. Gapless and Crossfade move on to the
  next track (`4.3-gapless-c.png`, `4.4-xf-c.png`); the side keys; Play from a stopped queue. The knob: volume's first
  detent opens the bar (`4.7-vol-open.png`), Navigation on Home and the lists (`4.8-lib-knob-*.png`).
- **5, `d0996ffa`'s shell fixes** (test files ``A$x`id`.mp3``, ``B$x`id`.mp3`` and `plain.mp3`): no lyrics removes
  only that track's `.downpic` `.lrc`, with nothing made anywhere (`5.1-*-ok.png`, `5.1-snap-*.txt`); a picked cover
  shows on Now Playing and `/tmp/externpic.jpg` has its md5 (`5.2-*-np-after.png`, `5.2-snap-*.txt`). Both for a plain
  and a `$` name.
- **6, apps:** Check for Updates is first and says "1 app can be updated" (`6.1-as-check1.png`); 2048 installs and
  removes with no trace (`6.1-as-rm2.png`, `6-snap-after-remove.txt`). File Browser, Podcasts (search; a downloaded
  episode plays) and Soloify (lists, search; a track plays) work (`6.2-*.png`). Internet Radio plays at 320 kbps
  (`6.3-radio-play.png`). The Wi-Fi transfer page lists the card (`6.7-transfer.png`).
- **7, faults:** a shell reboot keeps the queue, its position and `config.ini` (`7.3-np-after-reboot.png`). Since the
  flash `q2-crash.log` has two entries, both from the shell reboots (forced restarts; `7-q2-crash.log`), and there is
  no stall record.
- **8, by hand:** Bluetooth (a sink, LDAC HQ, Resume on Connect), USB DAC, the jack, Cover Flow by touch, the bar
  while charging, the volume dialog with the screen off, and a power-off and on (the queue and settings kept).

**`demo`'s memory** (`/proc/<pid>/status`, kB):

| When | VmRSS | VmHWM |
|---|---|---|
| Home, after the section 7 reboot | 25,708 | 25,708 |
| Cover Flow, 10 swipes | 27,200 | 27,200 |
| Long Songs, from the cache | 26,236 | 27,200 |
| Library: Artists, Albums, All Songs | 26,248–27,164 | 28,452 |
| Before that reboot: Home idle (section 3), after Long Songs' pass | 27,104, 28,256 | |
| After Update Local Music (D below) | ~14,700 | 35,412 by section 7 |

§95's V067m held 28,480–28,528 over 12 Songs and 10 Albums rounds; V07Ym's Library peaks at 28,452, so no growth.
§96-§99 record no figure for V07Um, and none for Cover Flow.

**Findings** (to `/plan`, `.plan/v07ym-pass-findings.md`):
- **A (bug):** the App Store has no Soloify row; it ends at Q2 Hero (`6.1-as-p9.png`). The live `sources.list` has 32
  apps, `SH_MAX`, so `soloify_listed()` has no room: §95's G again. The list also carries AirPlay, which upstream's
  `main` listed again after 1.8.1.
- **B (the checklist):** with Wi-Fi off, Radio says "Can't play this station" and Soloify can't reach its bridge, not
  "Connect to Wi-Fi first". Neither calls `need_link`, nor does upstream's; the line came from §93's list.
- **C (a question):** a folder's delete (`FOLDER_RM`) can't be reached: Multi-select → Delete is on Folder view's
  toolbar, which the iPod pages hide (`5.3-hold.png`). Nothing was deleted.
- **D (to check):** after Update Local Music the bar's play icon went and RSS fell to ~14.7 MB, `demo`'s pid
  unchanged. V2.1's scan dialog stops the player (`stop_player`), the same code on V07Um.

Notes, not findings: on Carousel a knob call of 3 or 4 detents moved fewer rows (single steps were exact); Light Mode
has Auto; Battery has four modes (Percent Inside too); a theme pick applies its Light Mode preset (§99's K); a
reopened track list keeps its scroll; Cover Flow starts at the last-played album. Last.fm has no login page on the M1
or upstream (`tools/lastfm_key.py`), and with no `.scrobble.ini` there is no Upload Scrobbles row.

**9, after:** Screen Off back to 1 min (`LIGHTTIME=3`) and Boot to back to Rockbox, both through the UI; `/mnt/mmc/Test` and step 5's five `.downpic` files removed, and a rescan brought the count back to 489 (`9-cleanup.txt`). `config.ini` differs from `before/` only in VOLUME, BTVOLUME and USBMODE, which the user's section 8 checks moved (`9-config-diff.txt`). The old queue wasn't restored, at the user's choice.

**Decisions (Nov 24):** A waits for upstream's custom-app loading, which Soloify will likely move to once the port catches up; B follows upstream (neither page checks the link; the checklist was wrong); C and D are fine as they are. Nothing to fix from this pass. The device stays on V07Ym; V07Um is kept as `/mnt/mmc/.q2/update-V07Um.bin`.

## 103. Merge step: sync to 1.8.4, .scratch to 0xbd0000 (Nov 30)

`sync/1.8.4` from `staging` at `2dd9b5e1` (backup `refs/backup/pre-sync-1.8.4`), one step: 153 upstream commits over 1.8.1,
3,088 surface lines (`drift.py`). Upstream's one structural change is `patch/link.ld`: `.scratch` moves from `0xbc0000`
to `0xbd0000`. Features: Position Bar, Hide Streaming and Hide Folder on Home, Show Wordmark, Album View (List or Grid),
Shortcut: None, USB DAC Charging, the update notice on Home with SHA-256 checks and resumable downloads, Tidal Download
All, Wheel Sensitivity down to 10%, Centre's scrub on the lyrics page, Headphones Required's boot resume, and faux bold
(`font_weight.c`).

**`.scratch` and `link.ld`:** the M1 shares `patch/link.ld` and `build.py`'s `SCRATCH`, so its scratch moves with
upstream's. Payload text and rodata `0xb5448` (1.8.1) → `0xb84d8` (754,904 B); the room below `SCRATCH` 768 KB → 832 KB
(94.8 KB free; it would still have fit under `0xbc0000`, with 31.5 KB spare). `.scratch` is `0x20144` (131,396 B) →
`0x2070c` (132,876 B), `__scratch_end` `0xbf070c`; the M1's own `M1PLUS_SCRATCH_MAX` cap, `0x28000`, ends at `0xbf8000`,
so 30,964 B (30.2 KB) of headroom. V2.1's demo maps `0x400000`–`0x8f0990` and `0x901000`–`0xa10fc8`; the payload's LOAD
at `0xb00000` is the highest segment and the heap follows it, so nothing in V2.1 lies in `0xa10fc8`–`0xbf8000`. No M1
code hard-codes `0xbc0000`. The rule-out is noted in `tools/m1plus.py`.

**Conflicts** (`e8b042a7`, 8 files), upstream's side with the M1 lines back as seams:
- `README.md`: ours.
- `navigation.h` and `navigation.c` (10 hunks): the five new Q2 Pod rows (Position Bar, Hide Streaming, Hide Folder,
  Update Notifications, Album View) go before the M1's KNOB rows in the enum, `pod_values`, `pod_keys` and the names, so
  `POD_REMIND_DAILY` stays 26 on both models; `pod_default` takes upstream's Update Notifications On; Display's Position
  Bar row uses `VIEW_DISPLAY`. `battery_now`: the Q2 branch keeps upstream's call order (byte-identical output), the M1
  branch keeps `ringnav_battery_level()` and `STATUS_LOWCHARGE`. The M1's `shortcut_next` gets a 12th slot for None, but
  None is not in its cycle. `quick_wheel_toggle` takes upstream's `const char*` signature and keeps the M1's `return 0`
  and `QUICK_NAME`. The keyboard's Centre line (`kb`) goes after the M1's Now Playing `#endif`.
- `crossfade.c`: `WHEEL_PCT_MIN` plus the M1's `SW_ROW`.
- `peq.h`: upstream's `STR()` beside the M1's `STOP`.
- `tidal.c`: upstream's new `tidal_start` stub, with `TIDAL_ID_REG` in place of `$s2`.
- `test/peq.py`: the M1's icy cases with both versions' print words.
- `tools/build.py`: `VERSION` 1.8.4 beside `Q2_TAR_SHA`.

`unifdef` of each merged `patch/*` file (comments stripped with `gcc -fpreprocessed`) matches 1.8.4's for every file but
its seams.

**Follow-ups:**
- `0bc0635f`, `ec302457`: the build. `ALBUM_GRID` copied (3), as V2.1 has no album grid or `album_modetype`; `CF_TAP_MS`
  320 copied (`coverflow_tail` uses it and the M1 runs it). `db_song_row_callback`'s V2.1 twin is `0x4e9058`: V2.1's
  `sort_filename` passes it to `toolsQueryDbTableAndSort`, where V1.36's passes `0x506428`. V2.1's AWTK lacks
  `widget_vtable_on_paint_self`: a shim in `m1plus_nav_shims.c` on the flat vtable (`W_VT`, the new `VT_ON_PAINT_SELF`
  `0x5c`). `album_covermode` is a `q2only` no-op shim. `tk_sha256_*` is `M1PLUS_UNRESOLVED`, as only Network Update uses
  it. `font_weight.c` and `coverflow_position.c` compile through the shared `NAVIGATION` list.
- `aba1cdff`: Cover Flow's `stride_of` and `covers_live` are the M1's own, in `m1plus_coverflow_touch.c` (`slide_stride`,
  the portrait strip); upstream's sit inside the Q2-only touch block.
- `b953122e`: `TIDAL_ALL_RET` (`0x487b7c`, V1.36) is `M1_UNPORTED`: the M1's `tidal_start` passes no song id
  (`TIDAL_ID_REG` `$zero`), `tidal_play` always returns 0, and the stub never jumps there. V2.1's URL thread is a different
  one (`0x51c288`), and Download All needs Tidal Downloads, which is unported. `TIDAL_NO_URL` is mirrored in
  `CALL_SITES['q2']` and marked unported in the port report; the `tidalsongid` and `tidalmutex` zero stubs are never read.
- `386066b0`, `d46b0405`, `a1e4e852`: three `q2only` lines made on the M1: System Setting hides Language, as 1.8.4's
  System page; Stop Streaming ends Download All (`tidal_all_stop`); the update notice stays off.
- `52ee36d9`, `ba06c655`: the suites. The first gate run stopped at q2compare: "The base has suites q2compare.py does not
  run: coverflow_position, score". `q2compare.py` runs `coverflow_position` now and skips `score`.

**`q2only.py`** (21 lines). Done on the M1: the battery line, System Setting hides Language, `tidal_all_stop` in Stop
Streaming. Ruled out: Classic's `value_row` (Classic is unported); `usb_charge_row` (the USB charging guard is unported);
the Album View row (V2.1 has no grid); `shortcut_next`'s None (not ported); Display's Hide rows (the M1 has its own
Display page); the "erase login and cache" wording (the M1 already says "Press again to erase"); the `offsets.inc` lines
(Q2 values).

**`offsets.inc`, `build.py` and `peq.py`:** `peq.py` is unchanged; every `offsets.inc` and `build.py` item was followed or
ruled out. The new hex literals are all in comments except curl's `0x200002` and `0xf001` (the Tidal Downloads page,
unported). No Q2 image names or screen sizes in the new shared code the M1 runs (302 only as an HTTP code). Of the
functions the M1's files stand in for (`ringnav_localmusic`, `stream_page_init`, `list_row_core`, `page_row_detail`,
`row_into`, `qm_goto`), only one comment changed.

**Suites.** `playback`: no hand hunks; the callback address is V2.1's `0x4e9058` through a `SONG_ROWS` name. `patch`: 26
hand hunks. `not_ported` guards for Headphones Required's boot-resume skip, the bold fallback under Classic, the Q2's Now
Playing title through `np_sync`, and the Position Bar; the font-weight test uses the M1's theme ids; a shim mock acts once;
the App Store expects upstream's AirPlay row before Soloify (Soloify moves to row 11); Display's label is "Sort: Album";
the M1 guard for a settings-font check upstream deleted is gone. `patch_gaps`: 20 stale Classic keys re-keyed to 14
statements.

**Gates** (`gates.py` from `work/gatetree`, `--base 1.8.4`, out `work/sync/1.8.4-gates`): run 1 stopped at q2compare (above);
run 2 passed all 25 (seconds): q2compare 535, build 44, audit 26, patch 290, boot 413, menu 400, media 553, np 426, solo
911, bar 242, playback 68, m4b 0, id3 0, faults 4, seam 119, natural 223, wait 3, ao 161, resample 10, headset 2, ldac 0,
bluealsa 0, ports 0, unit 20, fw 59. `--dev` **V088m** in `work/sync/1.8.4/` (`update.bin` `bce79c5816b2ca00afd73f249860c35f596ee2938a315c429dda4ab1da368813`).

**The function diff** against `V07Ym` (`work/sync/1.8.4-fndiff.txt`, `fndiff.py work/sync/1.8.1` → `work/sync/1.8.4/`):
299 changed, 52 added, 2 removed, of 2,013. By file (~ changed, + new, - gone):
- `navigation.o`: ~178, +8 (`album_covermode`, `bar_charging`, `coverflow_position_enabled`, `ringnav_hide_folder`,
  `ringnav_hide_stream`, `ringnav_remind_daily`, `untitled`, `widget_vtable_on_paint_self`); the largest count.
- `theme_engine.o`: ~25, +2 (`shortcut_target`, `show_q2pod`). `classic_pages.o`: ~23 (Classic's pages, which the M1 doesn't
  run).
- `coverflow.c.o`: ~14, +5 (`coverflow_tail`, `covers_live`, `has_key`, `key_cmp`, `touched`): Cover Flow following the
  queue to the next album. `coverflow_position.o`: +5 (the Position Bar's paint, reset and tick; the M1 has no row for it).
- `library_lists.o`: ~12, +6 (`album_view_toggle`, `path_query`, `songs_by_path`, `td_all`, `td_all_text`, `tidal_all_show`),
  -1 (`era_key_cmp`).
- `usb_charge.o`: +10 (the USB charging guard, unported). `tidal.c.o`: ~4, +9 (`tidal_all`, `tidal_all_stop`, `all_drop`,
  `all_end`, `run_song`, `tidal_card_away`, `tidal_poll`, ...). `netupdate.c.o`: ~6, +3 (`netupdate_poll`).
- `np_bar.o`: ~7. `ratings.o` ~3, `playlists.o` ~6, `durations.o` ~3, `home.o` ~3, `books.c.o` ~2, `tags.o` ~2, `system.o` ~2,
  `volume.o` ~2, `games.c.o`, `onlinematch.c.o` and `scrobble.c.o` ~1 each.
- `playback.c.o`: ~3 (`ringnav_memory`, `wheel_pct`, `wheel_set_pct`), -1 (`library`). `radio.c.o`: ~1, +1 (`key_order`).
  `font_weight.o`: +2 (`font_weight_mark`, `font_weight_paint`). `video.o`: +1 (`picture`).

**New `NOT PORTED` rows** in [m1plus-unported.md](m1plus-unported.md): Position Bar (`coverflow_position.c`, `87d9a30a`,
`9f4e7fd5`: no M1 Display row, and the Q2's geometry); Hide Streaming and Hide Folder on Home (`0bbf0535`, `840f1a15`: no
M1 rows; the restack in `coverflow_home_layout` runs on the M1 and gives the same order by default); Show Wordmark
(`SHOWQ2POD`, `0bbf0535`: Classic's bar only; it may appear in the M1's Appearance list, which builds its themes from
upstream's XML); Album View: List or Grid (`05c33fd3`, `d930953e`, `q2only`: V2.1's `album_page` has no grid); Shortcut:
None (`5b5e98ab`); Wheel Sensitivity down to 10% (`2535f210`, `q2only`: the Q2's wheel); Centre's scrub takes the wheel
on the lyrics page (`254d94f3`, `q2only`: the Q2's raw wheel, and the M1's knob is volume there). Joined to existing rows:
USB DAC Charging (`d3f35329`) to the USB charging guard; the update notice on Home (`3b02d942`), SHA-256 checks and
resumable downloads (`32160de0`, `ef30467a`, `a8f70d9f`) to Network Update, where the M1 sets `Q2POD_TAG` "" (only
`netupdate.c` reads it); Tidal Download All (`362588ed`, `e308cce6`, `a0fe7702`, `548860d5`) to Tidal Downloads;
Headphones Required's boot resume (`19d9a8ee`) to its row.

**Decisions and checks for the user:** the `.scratch` move to `0xbd0000` (the M1's cap leaves 30.2 KB); the AirPlay app's
row in the M1's App Store, and faux bold on Modern, both follow upstream (below). The footprint row is in
[m1plus-sync.md](m1plus-sync.md#footprint): flat.

**For the device pass** (`--dev` **V088m**, `work/sync/1.8.4/update.bin`, flashed over V07Ym): V07Ym's checklist (§102,
`.plan/device-pass-1-8-1.md`) plus the fndiff list above, focused on state kept in `.scratch` (the queue, crossfade, Cover
Flow, the status bar). Also what follows upstream:
- faux bold on Modern: 1.8.4's `font_weight.c` runs on the M1, which has no `bold.ttf`, so a label Modern wants bold falls
  back to stock's font painted twice 1 px apart, Latin included;
- the AirPlay app is now in the M1's App Store (does it run on the M1? untested);
- Language is hidden in System Setting (watch the boot walks' row taps);
- Cover Flow follows the queue to the next album (`coverflow_tail` is live);
- Home's row order.

## 104. Device pass: V088m, upstream 1.8.4 (Nov 30)

`.plan/device-pass-1-8-4.md` on `V088m` (§103: `staging` `a7d970c3`, `update.bin` `bce79c5816b2…`, `demo` `73c9709a…`, About
"1.8.4 dev 1"), flashed by the user over V07Ym. V07Ym's checklist plus the fndiff list, weighted to the state kept in
`.scratch` (now from `0xbd0000`), plus §103's checks. Sections 0-9 over `q2remote`; section 10 is the user's. Notes, shots
and logs: `work/sync/1.8.4-pass/`. 42 items run over `q2remote`: 40 passed, none failed, 2 left for the user (a sleep, and
a non-Latin title, as the card has none); 2 findings, both upstream's behaviour.

**Passed:**
- **0, before:** `demo` is the build's; Screen Off already Off (the user's value 1 min); `config.ini`, `boot-target`,
  `q2-state`, `memoryfile` and `ringnav-*` backed up (`before/`); `q2-crash.log` had nothing since the flash; `peek` agrees
  with the build.
- **1, Home and the bar:** **(e)** Home's order is V07Ym's in Split, Full and Carousel (Now Playing, Library, Coverflow,
  Folder, Favorites, Streaming, Settings; `1.1-home-top.png`, `1.3-home-full.png`, `1.3-carousel-1..6.png`), so the Hide
  Streaming / Hide Folder restack leaves it alone by default. Battery's four modes on Modern, no stale digits or second
  battery (`1.5-battery-*.png`). Home's Cover Flow row opens Cover Flow by a tap and by the knob and Centre.
- **2, (a) faux bold:** only Now Playing's title is doubled on Modern (A below). Minimal stays regular.
- **3, settings and (c):** System Setting has no Language row (`3.2-system*.png`); the rows below the gap open their own
  pages by a tap (About, Theme, Screen Rotation, App Store) and by the knob and Centre (Date and time, App Store), so no
  row is shifted. Appearance has V07Ym's six rows, no Show Wordmark, Position Bar or Hide rows; Controls and Playback read
  the config (Knob: Navigation, Knob Up: List Up, Crossfade, Resume Songs …). **(f)** About reads "1.8.4 dev 1"; no update
  notice on Home or About.
- **4, the Library:** the rows, Long Songs from the cache (4 songs, no measuring), Most Played, Playlists, Era (2000s,
  2010s, 2020s; albums by year), Albums (List) and an album, the hold menu, a folder's song (3 of 16), Shuffle Albums
  (Next stays in the album; the queue panel shows the whole library, as before).
- **5, Now Playing and the queue:** Play, Next, Previous by the keys; Play Next lands next (13 of 490); the queue panel;
  Play Mode's four values keep the queue; Crossfade on (5 s) starts the next track before the end, then off again; the knob
  opens the volume bar and steps (36, 37, 36); ⋯ and the swipe pages.
- **6, (d) Cover Flow follows the queue:** on the playing album, Next to a far album jumps there at once (`6.2-tail-*.png`),
  to a near one glides (caught mid-glide, `6.4-tail-*-a.png`); a cover swiped away stays put on Next (`6.5-*.png`); re-entry
  opens on the playing album. Taps, swipes, Centre, Back and the long press as §102. Track lists show no lengths: Scan Song
  Durations is unported, so `duration_text` stays empty (closes §102's note).
- **7, apps:** Internet Radio plays a favourite (AAC) and stops, the queue file untouched; Soloify opens its browser; the
  Streaming page. **(b)** the App Store lists AirPlay (B below).
- **8, `.scratch` state across a screen-off and a reboot:** a Centre double press turns the screen off while playing; on
  waking, playback went on (02:22 → 03:07), and across a track change the lock screen and Now Playing show the next song
  (14 of 490). Cover Flow left open with the screen off followed the queue to the next album (`8.3-unlocked-*.png`). A shell
  reboot (Boot to: Q2 Pod for it, then back to Rockbox) kept a Shuffle Albums queue: the same song, 426 of 489, 00:52, paused;
  `peek` `s.active` 1, `s.n` 489, `s.shuffle` 3 at `0xbe0974`, inside the new `.scratch`; `ringnav-subset` and `config.ini`
  byte-identical; Next stays in the album. `q2-crash.log` has one new entry, the reboot itself.

**(g) `demo`'s memory** (`/proc/<pid>/status`, kB):

| When | VmRSS | VmHWM |
|---|---|---|
| Now Playing, after the section 8 reboot | 26,392 | 26,392 |
| Cover Flow, 10 swipes | 27,540 | 27,636 |
| Library: Artists, Albums, All Songs | 26,424–27,364 | 28,284 |
| Before that reboot (~30 min: Cover Flow, radio, Soloify, shuffles) | 30,544–30,656 | 32,636 |

§102's V07Ym: Cover Flow 27,200, the Library 26,248–27,164 with a peak of 28,452. Flat.

**Findings** (`.plan/v088m-pass-findings.md`; no regressions):
- **A (follows upstream, a look to judge):** faux bold shows on Now Playing's title only, on Modern dark and Light; legible
  and clean at 4× (`2-bold-np-compare.png`, `2-bold-minimal-vs-light-np.png`). Every other compared label is V07Ym's
  weight. A shot can catch a Now Playing line mid-repaint, the regular lines too, so that tear isn't the bold.
- **B (follows upstream):** the App Store lists AirPlay at row 11, and RockWheel, neither of which the M1 runs; the device
  listed AirPlay on V07Ym too. Soloify is still missing with the live list at `SH_MAX` (§102's A, closed), so the suite's
  "Soloify at row 11" holds only for its fixed list.

Notes, not findings: fast swipes moved two covers each; the battery stayed white with the cable in because it read Full
(V2.1's `bar_power` icon, not `bar_charge`); Previous pressed twice within half a second stayed on the track once.

**10, for the user:** a power-off and on (resume and settings); Bluetooth (a sink, LDAC HQ, Resume on Connect); the USB DAC
and the jack; the bar's charging colour with the battery below full; Cover Flow and the knob by touch at full speed; the
faux bold by eye; the volume dialog with the screen off; a sleep.

**11, after:** Screen Off back to 1 min through System Setting → Display setting → Screen Off (`LIGHTTIME=3`), Boot to
back to Rockbox, both through the UI. Crossfade, Play Mode, the volume, Home, Battery, Theme and Light Mode were changed for
checks and put back through the UI; `config.ini` differs from `before/` only in `LIGHTTIME`. Playback is paused. The queue
is now a Shuffle Albums queue, not the user's 489-song list (Play Next, a folder's song and Shuffle Albums replaced it); not
restored. The device stays on V088m.

## 105. V088m pass fixes (Nov 30)

`.plan/v088m-pass-findings.md` on `fix/v088m-pass` from `d843f344` (§104). The user's hand checks on V088m (§104's
section 10) all passed: a power-off and on, a sleep, Bluetooth with LDAC and Resume on Connect, the USB DAC, the headphone
jack, the bar's charging colour and the volume dialog with the screen off.

- **A, faux bold on Now Playing's title:** kept, by the user's decision. It is upstream 1.8.4's `font_weight.c`, and the M1
  follows upstream; no change.
- **B, the App Store's AirPlay and RockWheel** (`50a12a07`): hidden on the M1, as Rockbox is. `m1_hidden()`
  (`patch/netupdate.c`, M1 only) names `rockbox`, `themes`, `airplay` and `rockwheel`; `sh_rows` shows no row for them and
  the check fetches none of their releases. A hardware reason: AirPlay's sender was rejected on the M1 (PipeWire) and
  RockWheel is the Q2's wheel app. Hiding frees no `SH_MAX` slot, so Soloify stays off the live list (§102's A, waiting for
  upstream's 1.8.8 and 1.9.1). The suite's App Store rows drop AirPlay (Soloify at row 10 of its fixed list), the check no
  longer asks for `q2-airplay`, and a new case lists RockWheel and AirPlay with no row.

Tests on a fresh `--dev` build (`work/sync/v088m-fix-try`, V089m, `update.bin` `af0ed5984414…`): `test/m1plus/patch.py`
(2291 scenarios) and `test/m1plus/build.py --build` pass; no `boot.py` walk opens the App Store. `test/q2compare.py`: the
Q2's `update.tar` is byte-identical to 1.8.4's. To check on the device in the release pass.

## 106. Merge step: sync to 1.8.5 (Nov 30)

`sync/1.8.5` from `staging` at `7607d1e7` (§105's fixes merged in), one step: upstream 1.8.5 over 1.8.4. What it brings:
- `dbd84beb` runs clang-format over every tracked C file. Upstream's `.git-blame-ignore-revs` names it (`5c190908`).
- `tools/build.py` gains warning flags, `-Wundef` among them, and every payload unit and helper builds clean under them
  (`5b52619e`).
- `LANGUAGE_EN` (`1de83231`) patches `config_init`'s `atoi` to `li $v0, 2`: every unit boots in English, whatever an older
  version saved.
- A new `coverflow_land.c`: Classic's Cover Flow → Now Playing landing and its fixes.
- The `home_step` dead store removed.

**The merge** `0eadf43f` went in three stages around the clang-format commit (before the format, the format, after it), so
the M1's `#if M1PLUS` seams survive the reformat. The seam count matched on both sides: 443 seams over 83 files.

**Follow-ups** on `sync/1.8.5`:
- `a4c23555`: the new warnings. `home_tex`'s locals `aw` and `ah`; a cast in `m1plus_nav_sysset.c`.
- `b959effb`: `VIS_VU_REF_DB (-14)` and `VIS_LED_DB (-1)` in parentheses.
- `7437e3a7`: `coverflow_land.c` in `compile_common`.
- `75317352`: `LANGUAGE_EN` on the M1. `CALL_SITES` `0x50482c` on the Q2 and `0x4e6510` on V2.1, checked by disassembly as
  `config_init`'s `atoi`.
- `7aa5f62c`: the M1's `home_step` drops the dead store, as upstream's.
- `c14fb2c5`: `patch.py`'s 1.8.5 cases merged into the M1's copy (`suitemerge.py` placed every hunk).
- `5a7882ae`: the `LANGUAGE_EN` case at V2.1's twin.
- `fb791e3a`: the `-Wundef` fix, below.
- `9ac41483`: `ports.py` reads `M1PLUS` from `m1plus_model.h`.

**The `-Wundef` fix.** The Q2 build defines no `M1PLUS` (only the M1's passes `-DM1PLUS=1`), and the `#define M1PLUS 0`
fallback sat in `m1plus_q2.inc`, which `offsets.inc` reads at its end. By then `peq.h`, `offsets.inc`'s own top,
`m1plus_peq.h`, `m1plus_peq_decls.h`, `boot.c` and `video.c` had tested it, so 1.8.5's `-Werror,-Wundef` failed the Q2
build at q2compare. `-DM1PLUS=0` in `FLAGS` was rejected: `m1plus.py` appends `-DM1PLUS=1`, a redefinition. The new
`patch/m1plus_model.h` holds the fallback; `peq.h`, `offsets.inc`, `boot.c` and `video.c` include it before their first
test, and `m1plus_q2.inc`'s copy is gone. The follow-up's try build was M1-only and missed it: from now on a step's try
build builds the Q2 too.

**Checks.** `SUITES` is unchanged (1.8.5 adds no new q2compare suite). `.scratch` ends at `0xbf07ac`, 30,804 B under the
M1 cap.

**Gates:** all 25 pass on `--dev` V08Im (`work/sync/1.8.5/`, `update.bin` `a7b9a564…`). `natural` failed once on
`big.flac`'s preload state (`0x3` for `0`): a flake, since the patched hciplayer is byte-identical to 1.8.4's (sha
`bcc40e37…`) and `CASES=bad_next` passed 3 of 3; gates resumed `--from natural`. `ports` then failed on the `M1PLUS` pop
(fixed in `9ac41483`, test-only) and resumed `--from ports`; all passed.

**fndiff** against V088m (the last flashed build, `work/sync/1.8.4`): `work/sync/1.8.5-fndiff.txt`, 63 changed, 26 added,
1 removed of 2038 payload functions. Most of the changes are clang-format's.

**Gap.** `c14fb2c5`'s merge of `patch.py`'s cases made Classic's Modern-restart setup a gap (`patch_gaps.py`'s
`f07af0d011`, the `display({ROUNDED:1}, sub=4, cls=RestartMachine, setup=classic_light)` case): under `classic_light` its
nested run now fails on the instruction limit, where it ran out silently before. Classic is unported; not investigated.

**Not ported** (six new rows in [m1plus-unported.md](m1plus-unported.md)): Classic's Cover Flow → Now Playing landing
(`coverflow_land.c` compiles into the M1 build, but Classic isn't the M1's UI), Quick Settings closing during the Cover
Flow flip, Classic's status bar on the USB screen, the USB screen without the clock, Classic's battery % centred, and
Vortex's navy sky (Games are Q2 only).

No device pass for this step: release A's single `--dev` device pass comes at A7.

## 107. Merge step: sync to 1.8.6 (Nov 30)

`sync/1.8.6` from `staging` at `a6e3438e` (§106 landed), one step: upstream 1.8.6 over 1.8.5, 53 commits. What it brings,
all shared code the M1 already runs, so it follows upstream with no port work:
- Ogg station titles in the radio: `video.c`'s `tag_line` and `tags_feed`, with a third ffmpeg pipe.
- Quick Settings' Playback hold replaces an EQ page that sits under Now Playing (`quick_long`, `peq_page_replace`).
- Now Playing loads its song's art on opening (`np_art_load` in `ringnav_playing`; V2.1's type 4 stays a no-op).
- Most Played and its Cover Flow sort read only counted songs.
- The artist page groups only its own albums' names (`of_names` through `stock_dbquery_trampoline`, which the M1's
  `artist_tab` runs).
- Faster Ratings lists, Add Songs capped at 500, shuffle fixes (#400: Shuffle Albums and Folders don't group the library
  twice), and a cheaper EQ in `peq.c`.

**The merge** `d9a72d38` had conflicts in four files:
- `patch/video.c`: upstream's Ogg tag reader goes after the M1's `#if M1PLUS || defined(PEQ_HOST)` `icy_title` block. In
  `radio()`, upstream's `else if (tag_line(…)) ogg_title();` sits after the `#endif`. Both models' StreamTitle branches end
  in an `if (… || meta(line, "icy-br", …)) radio_state(…)`, so it binds the same way on both and the M1 gets Ogg titles in
  the merge itself. `main()`'s two video `ffmpeg()` calls take the new `-1, 0` arguments (pipe 5 unused) inside the M1's
  `#if !M1PLUS`/`#else` seam.
- `test/peq.py`: the M1's `icy_title` cases, then upstream's tag cases.
- `test/fw/test_video.py`: the M1's two `@m1_only` icy cases, then upstream's Ogg, Opus and MP3 cases.
- `tools/build.py`: `VERSION` 1.8.6 beside `Q2_TAR_SHA`.

**Seams** are unchanged: 313 `M1PLUS` lines over 40 upstream files before and after. For each of the 13 merged `patch/*`
files, `unifdef -DM1PLUS=0` against 1.8.6 leaves the same residue as `staging` against 1.8.5.

**Follow-ups** on `sync/1.8.6`:
- `0ec2285a`: 1.8.6's `patch.py` cases merged into the M1's copy. `suitemerge.py` placed all but two hunks, which were
  merged by hand: `QueueMachine` mocks `strstr` as upstream's, and Now Playing's opening-art case runs at V2.1's cover
  type 2.
- `52b3f62e`: three M1 `patch.py` cases fixed. The M1's `MUSIC_WHERE` has no scope token (Directory markers are
  unported), so the copy reads it from `m1plus_offsets.inc`. `ArtistYears` also catches the ranking query on
  `stock_dbquery_trampoline`, where 1.8.6's `of_names` sends it.

**Checks.** No new `CALL_SITES`, hooks, `FUNCTIONS` or `offsets.inc` names. One new `GLOBALS` name,
`g_block_withoutphone_flag`: V2.1's demo has no such symbol, so it is a 1-byte zero stub. Its only reader is `airplay.c`'s
`air_volume`, which saves and restores a zero. That is harmless: AirPlay is hidden on the M1 and Headphones Required is
unported. `q2only.py 1.8.6 --base 1.8.5` lists only the video `ffmpeg()` call, done in the merge. `SUITES` is unchanged
(no new test file). No new file tests `M1PLUS`. `.scratch` ends at `0xbf07bc`, 30,788 B under the cap.

**Try builds of both models first** (§106's lesson): Q2 V1860 and M1 V08Jm, both exit 0. The Q2 build takes the V1.36 ZIP.

**Gates:** all 25 pass on the first run on `--dev` V08Km (`work/sync/1.8.6/`, `update.bin` `8b960c8f…`).

**fndiff** against V088m (the build on the device, `work/sync/1.8.4`): `work/sync/1.8.6-fndiff.txt`, 94 changed, 39 added,
2 removed of 2050 payload functions (1.8.5's and 1.8.6's together).

**Not ported:** no new rows. AirPlay with Headphones Required falls under the AirPlay and Headphones Required rows,
Classic's volume % in Light Mode under Classic, and Tidal long names and Download Playing Songs under Tidal Downloads.

**For A7's device pass:** Quick Settings' Playback hold (its `quick_long` window walk assumes V2.1's status bar and overlays
aren't of type "window"), the art loading on Now Playing's opening, the artist page's album order, and Ogg radio titles.

## 108. Merge step: sync to 1.8.7, navigation.c split (Nov 30)

`sync/1.8.7` from `staging` at `9e67e296` (§107 landed), one step: upstream 1.8.7 over 1.8.6, 86 commits. Before the merge,
the seams the split moves were listed in `.plan/sync-1-8-7-seams.md`: 101 `#if` M1PLUS lines in `navigation.c`, in 72
places. What 1.8.7 brings:
- Upstream splits `navigation.c` into `queue_menu.c`, `clock.c`, `quick_settings.c` and `np_lyrics.c`, with `navigation.h`
  their header (`71be69f2`, `e752e8d6`, `db68567a`, `7bee64aa`), and moves the POD enum to `peq.h`.
- Era Shuffle and its decade pages (`SONG_YEAR` in `offsets.inc`).
- `test/patch.py` splits into `q2emu.py`, `test/scenarios/` and `patch.py`, with a new `test/mips.py` harness.
- `q2remote.py` is rewritten on argparse.
- `build.py`'s kernel-module experiments are dropped.
- `m4b_cover` and `bt_drop` assemble from `.S`.
- Ogg radio titles drop the packet scan (`tags_feed`).
- USB DAC Charging is the default.
- Streaming and Tidal fixes.

**The merge** `7bfe1f52` had conflicts in twelve files. Upstream's side was taken, with the M1's lines put back as seams:
- `README.md`: ours.
- `docs/building.md`: upstream's, with the M1 Plus bullets kept.
- `patch/lyrics.c`: a comment names `np_lyrics.c`.
- `patch/system.c`: `state_poll` takes upstream's `snprintf` reading `ringnav_battery_level()`.
- `patch/video.c`: drops the Ogg packet scan, keeps the M1's `icy_title`; `ffmpeg()` takes five arguments in both halves of
  the seam.
- `patch/spotify.c`: `SPOT_NOSOCK` and `spot_put` inside the M1's lines.
- `tools/build.py`: keeps `Q2_TAR_SHA` and the m1plus hand-off in upstream's `build(..., stock_flac)` signature.
- `tools/q2remote.py`: takes upstream's argparse rewrite, with the M1's `knob`, `peek`, M1 keys, tap hold and M1 swipe
  rebuilt as subcommands.
- `test/bt_resample.py` and `test/peq.py`: upstream's, plus the M1's `resampler()` refactor.
- `patch/navigation.h`: `POD_KNOB` and `POD_KNOB_DIR` follow the POD enum to `peq.h` under `#if M1PLUS`, after
  `POD_ALBUM_GRID`, so 1.8.7's new `_Static_assert(POD_REMIND_DAILY == 26)` holds.
- `patch/navigation.c`: 10 hunks, all upstream's deletions of moved code, except that `np_more` keeps `VIEW_MORE`,
  `np_art_click` stays, and the `m1plus_nav_goto.c` include moves to `queue_menu.c` with `qm_goto`.

**The moved seams.** Git's merge doesn't carry seams into new files, so each was carried by hand, found by a diff3
base-to-ours diff of each conflict hunk. A check that every M1-added line of 1.8.6 to `staging` still exists found none
lost.
- `queue_menu.c` takes all 15 `#if` seams of the queue menu (`qm_cover_again`, `qm_goto`, `qm_run` 3, `qm_open` 5,
  `LP_TOUCH`, `qm_hold` 4) with their names and includes.
- `quick_settings.c` takes the `quick` knob fields, `quick_cancel` and `quick_volume`.
- `np_lyrics.c` takes `lyric_centre`, `np_full`'s restack and `np_lyric_touch`'s hold check (`np_tap_at` in upstream's `nl`
  struct under `#if M1PLUS`).

Counts of `#if`-type M1PLUS lines: `navigation.c` 101 to 81, `queue_menu.c` 15, `quick_settings.c` 3, `np_lyrics.c` 3,
`clock.c` 0, `navigation.h` 9 to 7, `peq.h` 3 to 4; all upstream files 264 before and after. `unifdef -DM1PLUS=0` on all 42
touched `patch/` files against 1.8.7 leaves the same residue as `staging` against 1.8.6, except `navigation.c` (245 to
190, code moved out) and the new files (38, 13, 6), all seam equivalents.

**Two traps from the list.**
- `quick` is `static` in `quick_settings.c`, but the M1's knob press (`quick_knob_single`, `quick_knob_key`) in
  `m1plus_nav_back.c` used its knob fields. They move to the new `m1plus_quick_knob.c`, which `quick_settings.c` includes
  after `quick_cancel` (`4b1a962e`), and `quick` stays static.
- The knob default: the list feared 1.8.7 removed `pod_default`. It is the M1's own function and the merge kept it.
  `b0af1080` asserts a fresh config gives `pod_value(POD_KNOB)` 1 (Knob: Navigation) and `POD_KNOB_DIR` 0.

**Follow-ups** on `sync/1.8.7`:
- `da56a121`: Spotify's bar draws through `fill_box`, as 1.8.7's.
- `c731edc0`: `SONG_YEAR` in `m1plus_offsets.inc`, with upstream's value; `ALBUM_YEAR` is `max(SONG_YEAR)`.
- `3661eacd`: `np_lyrics.c`'s `scrub_end` is the M1's `np_scrub_end`; the `#define` moves to `m1plus_np_view.h`, so each file
  of the split gets it.
- `4b1a962e`: Quick Settings' knob press in `m1plus_quick_knob.c`, inside `quick_settings.c` (above).
- `c3c7a6d4`: `queue_menu.c`'s `qm_close` and `page_tracks` are static, so `m1plus_queue_menu.c` gives `navigation.c`'s M1
  files `m1_qm_close` and `m1_page_tracks`, as `m1_ple_open`. `lp_entry` stays in `navigation.c`, now non-static;
  `LP_TOUCH` is in `m1plus_nav.h`.
- `9cbd01b0`: `q2compare`'s `SUITES` at 1.8.7.
- `2670454b`: 1.8.7's `patch.py` cases merged into the M1's copy. `suitemerge.py` ran to `07b9f128`, the commit before
  upstream's `patch.py` split, since the M1's copy stays one file.
- `7ef5e627`: the M1's suite copies take 1.8.7's `test/mips.py` harness.
- `3672e7d8`: `q2remote`'s Q2 tap with a hold is a usage error, as 1.8.7's parser makes it.
- `0f53829e`: `playback.py` imports `pathlib` again.
- `b0af1080`: a fresh config gives `pod_value(POD_KNOB)` 1.
- `960698fa`: `m4b.py` and `id3.py` find `test/mips.py` after `tools/`.
- `59648629`: the rankings case expands `ALBUM_YEAR`'s `SONG_YEAR`.
- `e80310ca`: a Q2 tap with a hold is argparse's usage error.

**Checks.** No new `HOOKS`, `CALL_SITES`, `FUNCTIONS`, `CONTEXT_DATA` or site constants, so nothing to disassemble. One new
`GLOBALS` name, `g_last_otgid`: V2.1 has no such symbol, so it is a zero stub. Its only reader is `usb_charge.c`, whose USB
charging guard is unported. The four new files join `build.py`'s `NAVIGATION` list, which `tools/m1plus.py` imports, and
each includes `navigation.h`, which brings `m1plus_model.h` for `-Wundef`.
- `q2only.py 1.8.7 --base 1.8.6`: `SONG_YEAR` and `fill_box` followed; `spot_put` and the five-argument `ffmpeg()` were done
  in the merge. `coverflow_thumb.c`'s `pod_value(POD_BIG_LIB)` (a Q2-only file), `scrub_end` going non-static (the M1 has
  `np_scrub_end`) and the Q2 branches of moved code are ruled out. `qm_goto`, which an M1 file stands in for, changed one
  shared line (`ringnav_artist_view()` to `pod_value(POD_ARTIST_CF)`) before the M1's `m1plus_goto`.
- `SUITES`: `q2emu`, `mips`, `tracecmp`, `callcmp` and `budget` are added as non-suites. The dropped experiments' suites are
  removed (`aic`, `aic_build`, `pwm`, `pwm_mcu`, `pwm_build`, `mcu_sleep_host`, `mcu_park`, `mcu_sleep`, `rotator`,
  `rotator_build`, `module_mips`) with the `MCU` constant.
- `.scratch` ends at `0xbf07d4`, 30,764 B under the cap.

**Try builds of both models first:** Q2 V1870 and M1 V08Pm, both exit 0.

**Gates:** all 25 pass on `--dev` V08Qm (`work/sync/1.8.7/`, `update.bin` `5a90d0c6…`). The first run failed at `q2compare`
on two host suites, both the M1's own test additions:
- `coverflow`'s rankings case built its SQL from `ALBUM_YEAR`'s literals only, and 1.8.7's `ALBUM_YEAR` is
  `"max(" SONG_YEAR ")"`, so it ran `max()` (fixed `59648629`).
- `remote`'s Q2 tap-with-hold case expected a `ValueError` where argparse now exits 2 (fixed `e80310ca`).

Both fixes are test-only; the gates reran `--from q2compare` on the same build and all passed.

**fndiff** against V088m (the build on the device): `work/sync/1.8.7-fndiff.txt`, 315 changed, 134 added, 93 removed of 2054
payload functions (1.8.5's, 1.8.6's and 1.8.7's together; the split moves many).

**Not ported:** no new rows. USB DAC Charging's default and `g_last_otgid` fall under the USB charging guard row, and the
Wi-Fi transfer listing (`q2cgi`) under its existing row. Era Shuffle, Crossfade's ring, Add Songs, Shuffle Songs and the Ogg
title change are shared code the M1 already runs.

**For A7's device pass:**
- Quick Settings' knob press in Knob: Navigation: a single press closes the pull-down, a double turns the screen off.
- The hold menu: touch long-press, Previous or a tap outside closes it, playlist holds, the album page's head, Go to
  Album and Artist, View Queue, and More... opening the playlist editor.
- Now Playing lyrics: full screen on a tap, not a hold; centring; scrubbing from the lyrics.
- Spotify's progress bar.
- Era's decade pages and Shuffle.
- Ogg radio titles, now the first song's title only.
- `q2remote`'s M1 subcommands (`knob`, `peek`, `tap X Y MS`, `swipe`, M1 keys), which have no unit tests on the M1 and get
  their first real use in that pass.

## 109. Merge step: sync to 1.8.8, 64 card apps (Dec 1)

`sync/1.8.8` from `staging` at `768f1463` (§108 landed), one step: upstream 1.8.8 over 1.8.7, 74 commits. What 1.8.8 brings:
- A card holds 64 apps and games, not 8 (`5c44a4d1`), and `build.py`'s scratch check goes from 128 KB to `SCRATCH_MAX`, 192 KB.
- A card app's row in the Library, Games or Streaming, as its q2app says (`deaac0ad`).
- The App Store page in its own `app_store.c`, with Apps and Games tabs.
- A safer settings writer (`19738a90`): a save writes a copy beside `config.ini` and renames it over the file.
- PNG guards against libpng retrying a bad PNG forever.
- A `bluetoothd` patch (`BT_GRACE`).
- Scan Folders keeps its ticks (`853726a6`).
- Vietnamese letters.
- Classic's real status bar (`3af916f2`), with `bar_dark_sync` dropped.
- A new `script.c`.

**The merge** `704bacef` had conflicts in six files:
- `README.md`: ours.
- `docs/internals.md`: upstream's App Store paragraph (32 apps, the `[Games]` section), with the M1's Soloify paragraph kept above it.
- `patch/navigation.c`: in `bar_sync` upstream drops `bar_dark_sync`; the M1's `#if M1PLUS` `chevron_sync` stays around upstream's line.
- `patch/netupdate.c`: upstream now has `SH_MAX 32` and the `+8` in `check()`, so the M1's seams for both go. `m1_hidden` (§105)
  moves into `sh_shown`, which upstream's `sh_rows` and the tab and toast counts all read.
- `test/fw/test_netupdate.py`: upstream's `SH_MAX = 32`.
- `tools/build.py`: `VERSION` 1.8.8 beside `Q2_TAR_SHA`.

**Seams.** `#if`-type M1PLUS lines in upstream's files: 264 to 263 (the `SH_MAX` seam gone). `unifdef -DM1PLUS=0` on all 19 touched
`patch/` files against 1.8.8 leaves the same residue as `staging` against 1.8.7, except `netupdate.c` (18 to 13: the `SH_MAX` and
`check()` seams gone, `m1_hidden` in `sh_shown`), and `np_bar.c` (12 to 8) and `peq.h` (23 to 25), which are comment shifts after
`#endif` only. `script.c` and `app_store.c` have none. Multi-line comments on `#if` lines had to be stripped first, or unifdef
stops part way.

**`.scratch`.** The M1's old cap, `M1PLUS_SCRATCH_MAX = 0x28000` (160 KB, to `0xbf8000`), would have been left with 1,516 B under
1.8.8's table. `0de9867d` ties the M1's cap to upstream's: `SCRATCH_MAX + 0x8000` = `0x38000` (224 KB, to `0xc08000`), 32 KB for
the M1's own pages. `__scratch_end` is `0xbf7a14`, 67,052 B under; upstream's own Q2 end is `0xbf57f4` (153,588 B used). The payload
segment is still demo's last LOAD and V2.1 maps nothing above `0xa10fc8`, so the heap-after-segment reasoning of the 1.3.8 step
holds.

**Follow-ups** on `sync/1.8.8`:
- `33426d6d`: `app_store.c` compiles into the M1 payload, after `netupdate.c` in `compile_common`'s source list.
- `0de9867d`: the M1's scratch cap follows upstream's `SCRATCH_MAX` (above).
- `65ade5a0`: the `toolsWriteConfig` hook at `0x5e43f8` (`ringnav_config_write`). V2.1's `toolsWriteConfig` and `toolsCopyFile`
  (`0x5e4044`) are V1.36's instruction for instruction once `$gp`, string and GOT offsets are set aside; both addresses are
  confirmed by V2.1's dynamic symbols.
- `96a624f0`: Scan Folders' four new hooks are unported rows in `M1PLUS_PORTS`, with `specfolder_click`.
- `6b083679`: the PNG guards. V2.1's embedded-PNG reader at `0x5de1a8` and `toolsGrayPngConvRgbPng` at `0x5e0734` match V1.36's 156
  and 302 instructions. The three `jalr png_init_io` at `0x5de2d8`, `0x5e0844` and `0x5e0af4` become jumps to the guards, with new
  offsets `PNG_READ_FAIL 0x5de3dc`, `PNG_GRAY_FAIL 0x5e08ec` and `PNG_RGB_FAIL 0x5e0b80`. Before this the M1 built the guards with
  `li $t9, 0`, and `ports.py` had silently classed the names q2only because its site scan missed multi-line checks, so its regex
  is widened.
- `554dd1b2`: V2.1's `bluetoothd` is byte-identical to V1.36's (sha256 `6e6d45d6…`), so the M1 build takes the same `BT_GRACE` patch.
- `dce9c950`: 1.8.8's `build.py` cases through `suitemerge`, with one hand hunk (the `bluetoothd` check in `shared_checks`).
- `d8718ce9`: `app_store.c`'s Q2 sizes become the M1's width (`UI_W`, `UI_W / 2 + 1`, `page_row_height(64)`).
- `7c191ba6`: a card app's Library row on the M1's Library page (below).
- `ed5d8d6d`: `m1plus.py`'s list of `build()` steps the M1 doesn't take gains `font_letters` and `FACE_RANGES`, `default_config`'s final
  newline (V2.1's `config.ini` already ends with one) and `art.py`'s `DARK_STATE` (Classic only).
- `9bdec489`: 1.8.8's `patch.py` cases merged into the M1's copy (below).
- `01e18e6f`: `CALL_SITES['q2']`'s `TIDAL_NO_URL`, unwrapped since 1.8.4, is a tuple.

**Checks.**
- New functions `get_specfoldersize` and `clear_specfoldervariate` exist under those names in V2.1. New global
  `g_allselect_flag`: no V2.1 symbol, so a zero stub; only `scan_folders.c` writes it, and those hooks are unported.
- `SUITES` is unchanged: 1.8.8's new tests are `fw/test_config_write.py` and `fw/test_scan_folders.py`, both in the fw gate.
- `q2only.py 1.8.8 --base 1.8.7` lists only the four `PNG_*` offsets, done.
- Of the functions an M1 file stands in for, `qm_goto`, `list_row_core`, `row_into` and `stream_page_init` are untouched;
  `page_row_detail` is used by `app_store.c`; `ringnav_localmusic` gains the card's Library rows (below).
- The Q2's `update.tar` stays byte-identical (`84baea27…` before and after).

**`patch.py` cases.** The M1's copy stays one file. 1.8.8 changes three of upstream's split files (`test/q2emu.py`,
`test/scenarios/settings_playback.py`, `test/patch.py`); each one's 1.8.7-to-1.8.8 diff went through `suitemerge.merge` against the
single copy in turn. Seven hunks were merged by hand:
- the `q2emu` import gains `SCRATCH_MAX`;
- Classic's dark-bar cases become upstream's `bar_setup` real-bar cases behind the copy's Classic guard, and the dark-bar Light
  Mode case is dropped as upstream's;
- the App Store's "Checked just now".

The M1's App Store cases follow the tabs: Soloify on Apps, the six games on Games. `build.py`'s cases went through `suitemerge`
with one hand hunk (the `bluetoothd` check in `shared_checks`).

**Card-app rows on the M1.**
- Streaming follows by itself (`addon_name` lists only Streaming-row apps).
- `row=library` apps get a row on the M1's Library page after the card's media rows, with the shared `stream_app` icon
  (`m1plus_nav_library.c`, `7c191ba6`).
- `row=games` apps go to Games, which stays Q2-only on the M1, so the App Store's Games tab lists games that install but can't be
  opened, as Buddy already did.

**Not ported** (rows in `m1plus-unported.md`): Scan Folders' kept ticks, and Vietnamese letters. Recorded in `m1plus.py`'s list of
`build()` steps the M1 doesn't take: also `default_config`'s final newline and `art.py`'s `DARK_STATE`. Under existing rows:
`c4e8eb3d`'s cover-file lock in `ringnav_album_cover` (the `toolsGetAlbumCover` hook is unported), and Classic's real bar (Classic).

**Try builds of both models first:** Q2 V1880 and M1 V08Wm, both exit 0.

**Gates:** all 25 pass on the first run on `--dev` V08Xm (`work/sync/1.8.8/`, `update.bin` `92175b60…`).

**fndiff** against V088m (the build on the device): `work/sync/1.8.8-fndiff.txt`, 425 changed, 171 added, 106 removed of 2078
payload functions (1.8.5's through 1.8.8's together).

**Open:**
- `test/m1plus/build.py --build <a Q2 build>` stops at `ARTIST_ALBUMS: 0x4b12bc not patched`, a V1.32 address left from the V1.36
  rebase. No gate runs that path; the Q2 is checked by upstream's own suite.
- `test_netupdate.py`'s `@m1_only("netupdate.c's SH_MAX 32")` guard is stale now upstream's is 32 too; harmless.
- The `print-fatal-signals` boot line comes with `BOOT_HOOK`. Whether the M1 kernel has `/proc/sys/kernel/print-fatal-signals` is
  unchecked; if not, the echo only fails.

**For A7's device pass:**
- Settings save and survive with the `toolsWriteConfig` hook (no `config.ini.new` left behind).
- PNG covers, a damaged PNG cover among them.
- A car or sink that opens the Bluetooth connection gets its stream in about 1 s.
- The App Store at 320 px: the Apps and Games tabs and badges, and the state words at row ends.
- A `row=library` card app on the Library page.
- The crash log tail after a fatal signal.

## 110. Merge step: sync to 1.8.9, Library apps and Classic Modern (Dec 1)

`sync/1.8.9` from `staging` at `5fa8224a` (§109 landed), one step: upstream 1.8.9 over 1.8.8, 207 commits. What 1.8.9 brings:
- A Library regrouped: card apps whose q2app says `row=library` sit on an Apps page behind one Apps row, and the App Store moves
  there from System settings (`home.c`, `addon.c`). Appearance gets Hide Apps, Hide Games and Hide App Store.
- Modern's flat look (`flat.c`, `np_marks.c`): its pages, prompts, hold menu, volume panel and a flat Home pane. Classic Modern is
  the same look over Classic's sets.
- Crossfade turns stock's Gapless on and keeps its row on (`crossfade.c`).
- New store apps: Jellyfin, Utilities and Weather, with Pocket Boy and ClassiCube under Games. The check asks one redirect.
- A card app's new `ADDON_CAPS` words (`fieldtext`, `wake`, `audio2`, `dim`) and a game's sound and dim.
- Automatic scrobble uploads wake the radio through `smart_wifi_auto` and let it go (`smart_wifi_release`).
- `rotate_bgra8888_image` (a flush turned for the Q2's 270), `SCAN_CENTRE`, `LOG_HOOK`'s tmpfs, `BOOT_HOOK`'s Bluetooth cleanup.

**The merge** `2e2c0d45` had conflicts in 15 files:
- `README.md`: ours.
- `patch/addon.c`: upstream's `ADDON_CAPS` words under the M1's `#else`.
- `patch/app_store.c` and `patch/navigation.c` (`paint_caps`): upstream's code, `UI_W` for 375.
- `patch/coverflow.c`: Home's Library list's Apps row inside the existing `#if !M1PLUS` (`home.lib` is the Q2's).
- `patch/home.c`: upstream's `library_apps_show`, then `m1plus_nav_library.c`'s include.
- `patch/navigation.c` and `patch/peq.h`: the Hide Apps, Hide Games and Hide App Store rows, with the M1's knob rows after them.
- `patch/navigation.c`: `own_pages()` with `QUICK_NAME`; `about_mac` inside the existing `#if !M1PLUS`.
- `patch/netupdate.c`: upstream's check loop with the M1's `m1_hidden` skip; `custom_sources` then `soloify_listed`.
- `patch/np_bar.c`: `np_marks_page` on the Q2 side of `np_theme`.
- `patch/queue_menu.c`: `SORTSELECT_ROW`, upstream's comment.
- `patch/quick_settings.c`: upstream's swipe test with `QUICK_NAME`.
- `patch/theme_engine.c`: `theme_rows` is `{ 0, 2, 1, 3 }` on the Q2 and `{ 0, 1 }` on the M1.
- `patch/volume.c`: upstream's Quick Settings card after the M1's `#endif`.
- `test/fw/test_netupdate.py`: both sides' cases.
- `tools/build.py`: `VERSION` 1.8.9 beside `Q2_TAR_SHA`.

**Seams.** The `#if`-type M1PLUS lines in upstream's files stay at 263.

**Follow-ups** on `sync/1.8.9`:
- `0bdc268d`: `addon.c`'s game audio and dim call `player_save_stop` and read `g_lightness`. V2.1's `save_stop_player` (`0x4e2304`)
  makes V1.36's calls in the same order, less its trailing `usleep`; V2.1's lightness is the level `screen_action` gives the panel as
  `toolSetBackLight(lightness + 1)`, a word where V1.36's is a byte. Both pinned in `test/m1plus/build.py`.
- `bbf8cce9`: `rotate_bgra8888_image` and `SCAN_CENTRE` ruled out as q2only. V2.1's UI and panel are both portrait and the LCD
  orientation is 0 or 180 only, so the flush hook would always fall through to stock; V2.1's Update Local Music dialog binds no
  key-up, so there is no Centre to hold back. `CALL_SITES['q2']` gains the site.
- `890afaad`: `SMART_RELEASE_MS` and `PLAYS_FRESH` in `m1plus_offsets.inc`.
- `5cac78b4`: `smart_wifi_auto` and `smart_wifi_release` stand-ins in `m1plus_smart_wifi.c`, answering as `smart_wifi.c` does with its row
  off: no radio woken, none to release.
- `c9079a32`: the flat look is held back from the M1's Modern. It is laid out on the Q2's 375x320 screen and its `statusbar_dialog`,
  and its `flat_` images aren't in the M1's rootfs, so `m1_themes` resets Modern's `home.pane`, `pages`, `dialog.confirm` and
  `volume.panel` keys: the M1's theme table is 1.8.8's again. Classic Modern is left out with Classic by `m1_themes`' `SET0` filter.
- `15fe0150`: Crossfade keeps Gapless on, on the M1's Playback page. `GAPLESS_SW` and `ICON_SWITCH_ON` name the switch and its image per
  model. V2.1's Playback list builder (`0x4a0c50`) names the switch `img_gapless<i>` by row; Gapless (id 9) is its row 9 of 16
  (`0x97c7d0`), and it shows the switch on as `sset_on`. `m1plus_nav_audioset.c` binds the row as `ringnav_audioset` does, again after
  each of V2.1's rebuilds. `xfade_boot` stays Q2 only (below).
- `31134a54`: the Library's Apps and App Store rows, as 1.8.9's. `m1plus_nav_library.c` shows one Apps row in the shared `stream_app`
  icon in place of 1.8.8's row per app, synced as the Q2's is (`addon_apps_sync`), then App Store in V2.1's 40 px Update icon, each
  unless Appearance hides it. No Games row: `games.c` is the Q2's. System settings (`m1plus_nav_sysset.c`) loses its App Store row.
- `e7abd67d`: Appearance's Hide Apps and Hide App Store (`m1plus_nav_display.c`), which the Library page reads. Hide Games has no row to
  hide on the M1. The decision: keep this and the Library rows, and follow upstream's regrouping.
- `fb57fb75`: `fieldtext`, `wake`, `audio2` and `dim` each go with a word the M1's `ADDON_CAPS` doesn't offer, so it stays as it was.
- `8b28c5e5`: `m1plus.py`'s list of `build()` steps the M1 doesn't take gains `LOG_HOOK`'s tmpfs, the Require Output label, the
  `local_apps` and `local_store` icons, the shared-art check and the `flat_` images, and Classic Modern's theme. `BOOT_HOOK`'s Bluetooth
  cleanup after Rockbox comes with `BOOT_HOOK`, which the M1 takes whole.
- `5cd269e4`: 1.8.9's `build.py` cases through `suitemerge`: `BOOT_HOOK`'s Bluetooth reset and cleared readiness files. Two hand hunks
  are left out: they test `LOG_HOOK`'s tmpfs.
- `efb43108`: 1.8.9's `patch.py` cases merged into the M1's copy (below).

**`patch.py` cases.** The M1's copy stays one file. 1.8.9 changes `test/q2emu.py`, `test/patch.py` and six of upstream's scenario
files, and adds three (`flat_pages`, `classic_modern`, `rotate`); each changed file's 1.8.8-to-1.8.9 diff went through `suitemerge.merge`
against the one copy in turn. Hand hunks:
- `q2emu`'s flush accessors stay stock's, an image's that names none reads NULL, and a playing length can be set.
- Modern's confirm is the flat look's on the Q2; on the M1 it keeps 1.8.8's frame, with a `not_ported` line. The three new scenario
  files are the Q2's alone, with `not_ported` lines for the flat look, Classic Modern and the flush's turn.
- The Library's rows follow the regrouping (Apps, Games, App Store), with the M1's Library page its Apps and App Store rows and
  Appearance's two Hide rows; System settings loses App Store on both.
- Crossfade turns Gapless on, on the Q2's page and the M1's.
- The App Store's live list gains Jellyfin, Utilities, Weather, Pocket Boy and ClassiCube, and a check asks github.com's
  `releases/latest` redirect, headers only. The M1's recorder takes each transfer's URL at `curl_easy_perform`, so `fetch_on` sets it
  again on `tls_easy`'s handle. Soloify's row index is now computed: the eleventh.
- `patch_gaps.GAPS`: ten Classic checks rekeyed for their changed text (a fourth theme row, `THEME=4` past the themes, the Library's
  20 rows), and the Modern-from-Classic pick now fails at its `theme_pick`, not at its setup.
- `f07af0d011` is swapped for three Modern-from-Classic `theme_pick(2)` checks.

**Checks.**
- `test/m1plus/patch.py`: 2,298 scenarios, 133 not ported, 208 expected failures, all in the 2 existing gaps. `build.py`, the audit
  and `ports.py` pass.
- `q2only.py` lines ruled out: `about_mac` (the M1 uses V2.1's own About page) and `airplay_more` (the M1 has no AirPlay row in Now
  Playing's ⋯ menu). `rotate_bgra8888_image`, `SCAN_CENTRE` and `airplay_more` are q2only but not features.
- `.scratch` ends at `0xbf7aa0`: 66,912 B under `0xc08000`.
- The Q2's `update.tar` is identical to upstream 1.8.9's (`92ed37f9…`). `host-coverflow`, `host-peq` and `host-remote` pass.

**Not ported** (rows in `m1plus-unported.md`): Modern's flat look; the Classic Modern theme; Hide Games and the Games row; the card-app
words `fieldtext`, `wake`, `audio2` and `dim`; `xfade_boot` (Crossfade turning Gapless on at boot; it still happens on the next Crossfade
change); `LOG_HOOK`'s 8 MB tmpfs; the Require Output (Beta) label; the `local_apps` and `local_store` icons; `about_mac`.

**Try builds of both models first:** Q2 V098i (update `532325cb…`) and M1 V099m (update `ffdf4414…`).

**Gates:** all 25 pass (q2compare build audit patch boot menu media np solo bar playback m4b id3 faults seam natural wait ao resample
headset ldac bluealsa ports unit fw) on `--dev` V09Am (`work/sync/1.8.9/`, `update.bin` `ac0d63e1…`; logs in
`work/sync/1.8.9-gates/`).

**fndiff** against V088m (the build on the device): `work/sync/1.8.9-fndiff.txt`, 468 changed, 223 added, 109 removed of 2127
payload functions (1.8.5's through 1.8.9's together).

**For A7's device pass:**
- The Library's Apps row hidden and shown with `row=library` apps, including after an install and a remove.
- The App Store row on Library, and gone from System settings.
- Hide Apps and Hide App Store.
- Crossfade turns Gapless on, and Gapless stays on.
- New store apps (Jellyfin, Utilities, Weather; Pocket Boy and ClassiCube under Games), and the check over one connection.
- Soloify install and remove (`listed()` may refuse the install; that was so before).
- A card's `.q2/custom-sources.list` adds its apps.
- Centre during Update Local Music.
- Modern unchanged from 1.8.8.
- Books saves the page about 2 s after a turn.
- `PLAYS_FRESH`.

**Next:** land on `staging`, then A7: a port round over the NOT PORTED rows, one `--dev` device pass against V088m, and release
1.8.9-m1.1 with the user's go-ahead.

## 111. Port round: the 1.8.9 NOT PORTED rows (Dec 1-2)

`ports/1.8.9` from `staging` at `6ff955d5` (§110; backup `refs/backup/pre-ports-1.8.9`), 39 commits, A7.1 of the sync to 1.9.7.
The plan took every `NOT PORTED` row §103 to §110 added or joined, and the other rows of `m1plus-unported.md` whose upstream code
held still over 1.8.7 to 1.8.9, each with a verdict: port, stays (a reason written), close (upstream dropped it), Classic, release B
or moved. The rule is the user's decision 2: follow upstream; a row stays unported only for a hardware reason, or because V2.1
lacks the stock page or setting the feature drives. The user's answers (Dec 1):
- release 1.8.9-m1.1 after batches 1 to 4 (items 1 to 36); batch 5 is its own round before release B, with the Cover Flow flick
  (U41, port it) and item 2;
- the settings restack follows upstream's pages by role; the card-app caps go to release B; Modern's flat look comes after B;
- no Tidal account, so the Tidal checks are recorded as unchecked.

Every item had a try build of both models, `test/m1plus/patch.py` on the M1 build, a `test/m1plus/build.py` case that pins each V2.1
address by disassembly, and its new check shown failing once on the previous build. A rule from the round: an item bigger than
planned moves to the large-items round, and its agent stops and reports without a commit.

**Batch 1: build steps.**
- `5eaa99be` (U20): V2.1 ships the five stock Wi-Fi transfer CGIs that run shell commands built from the request as root. The M1
  build swaps all five for `q2cgi` and patches the page with `WEB`'s table (English, folder uploads), titled "Shanling M1 Plus"
  through `web_page()`.
- Item 2 (U16, English for V2.1's Chinese UI text): moved to the large-items round. V2.1 has about 65 untranslated texts, with T9
  keys and labels of its own, more than the one scan the plan allowed.
- `4d557203` (U14): native. V2.1's reset `config.ini` already says `COVERMODE=0`; the commit pins it in `build.py` and drops
  `patch.py`'s guard.
- `37ec5c60` (R14): Vietnamese letters. V2.1's `default.ttf` has V1.36's combining marks and base boxes (a few bases shifted one unit
  whole), so the M1 takes `font_letters` as is. `FACE_RANGES` bundles nothing: the M1 has no bold face.
- `4513e9d0` (R23): the Library's `local_apps` (the card app's disc at V2.1's 40 px row size) and `local_store` (a copy of V2.1's
  System Update icon, as upstream) icons, drawn by `m1plus_nav_library.c`.
- `d2865a3f` (R21, U15): `LOG_HOOK` with its 8 MB tmpfs on `--dev` M1 builds, since V2.1's `S90play` demo loop matches the hook's
  text. `q2remote.py log` reads `/tmp/q2-demo.log`; the `hciplayer` wrapper keeps its log. The two `build.py` hand hunks left out
  in `5cd269e4` came with it.

**Batch 2: Display rows that follow upstream** (the Cover Flow page is now Sort, Fast Navigation, Scan Song Durations, Position Bar,
and Playlist View after Artist View).
- `e343ac0a` (R2): Hide Streaming and Hide Folder in Appearance, before Hide Apps. Carousel keeps the hidden rows' cards, as upstream.
- `842ef6d8` (U38): Scan Song Durations' row. The scan was already hooked (`coverflow_scan_all`).
- `aca134b0` (R1): Position Bar's row. The shared painter is relative to the covers, so the strip lands under the M1's portrait captions.
- `8318de63` (U37): Fast Navigation, in part: the row, and Year-sorted Cover Flow jumping a year at a time on the knob's fast steps
  with the year shown big. The thumb's letter entry, hold, fold and half copies need the raw wheel (`coverflow_thumb.c`) and stay
  unported.
- `2290f1b2` (U35): Playlist View's row, and V2.1's Playlists page under the playlists' covers. V2.1's page keeps its rows in
  `playlist_scrollview`, each `list_item` its own button, a playlist's named its index; `playlist_open` and `pl_find` read those.
  `STOCK_DB_OPEN` gets V2.1's twin (`0x5ddd90`) and `TIMER_CTX` its V2.1 value (`0x24`; it was unported, and the cover hold's deferred
  New Playlist would have read the wrong word).
- `317cae14` (R5, U19): the Shortcut cycle takes upstream's, less Rockbox, Games and Groovebox: Favorites, Shuffle, Rated Albums,
  Playlists, Artists, Albums, Podcasts, Audiobooks, None. Shared code does the rest; None hides Home's Shortcut row and Carousel
  keeps its card. Eleven Shortcut gaps in `patch.py` close.

**Batch 3: V2.1 sites, small.**
- `be1c9ebf` (R20): Crossfade turns Gapless on at boot. The M1 never calls `ringnav_bootmode`, so V2.1's `config_init` read of
  `[PLAYSET] GAPLESS` (`0x4e55b0`) becomes `jal m1_gapless_read`, which runs `xfade_boot`, then stock's read.
- `400e6ae0` (R11): test only. Shared `bar_title` already blanks the clock on V2.1's `usbmode_page`.
- `45a5b95b` (R24): a tap on About's Wi-Fi MAC row toasts the address. Measured off-device: the label fits in English (237 to 273 px)
  and overruns in Chinese and Thai (up to 303 px), so the click is bound on the `list_item` and toasts the text after the `:`.
- `e185f469` (U30): no TF card toast after a Standby resume. `check_cardmount_status` (`0x4ce3f0`) is hooked; `CARD_TOAST` is the word
  at `0xa041a8` that `on_wm_timer_dialogresponse` tests for 1.
- `409e5d46` (U39): a modal dialog's late close skips one already freed. `dialog_modal`'s `bal idle_add` (`0x64f350`) becomes
  `jal ringnav_dialog_close`; `IDLE_CTX` is `0x24`.
- `2d769118` (U40): Shut Down? stays below Quick Settings. `QS_PULL_Y` is 81 (`on_wm_tsmove_fun`, `0x4cd830`), and the M1's
  `ringnav_input` path moves a touch on a `confirminfo_dialog` down to it.
- `2d033995` (U9): SyncLink's keys past the Buttons lock. V2.1's `main_loop_post_key_event` (`0x693d9c`) is hooked with `ringnav_post_key`;
  `ringnav_input` clears `keylock_flag` around a matching event's dispatch.
- `acad3fda` (U18): Folder's roots without OTG. V2.1's `load_rootfolder` (`0x4db51c`) lists OTG whatever is plugged in; the new
  `m1plus_nav_folder.c` swaps the OTG row's bytes with CD Library's when no drive is in (`g_otg_status`) and erases the last row.
- `9b90cd8c` (U22): Knob: Navigation on Set Time Manually. Not a contexts row (`datetime_page` already matched, and the knob's turns
  did nothing there): `m1plus_nav_settime.c` and small hooks in `navigation.c`'s setting editors, so the knob turns the outlined
  field and Centre walks hour, minute, year, month, day, then presses Return.
- `4cae34c3` (U23): Knob: Navigation on the Tidal and HiFi store pages: 28 `CTX_DYNAMIC` rows and 4 dialogs as `BUTTONS`; the
  login, logout and purchase pages stay on the volume.
- `7f05af03` (U21): the rip-complete toast in Light Mode: a `REWRITES` entry draws black with V2.1's `#666666` edge and its corners;
  the page joins the audit's `m1_only` list.
- `eeff0bc1` (U10): a card app's own Streaming icon: `addon_icon` (the 40 px `icon-40.png` 1:1, else `icon.png` scaled down, else
  `stream_app`) on the Q2 Pod page's rows. Library's Apps rows have none, as upstream's.

**Batch 4: V2.1 sites and pages, medium.**
- `522bfe97` (U11): Play/Pause's hold at 700 ms. V2.1 keeps one key-long timer (`0x6a48a0`); the M1 looks every 50 ms and the time test
  becomes `ringnav_hold_wait` (`m1plus_nav_back.c`): Play/Pause, and Previous where it is Return, after `KEY_HOLD_MS`, every other key
  after 1000 ms (Previous on Now Playing too), Power once a second.
- `9c9de0d4` (U6): the extra time zones, 43 where the plan's section 5 said 38 (45 rows with Automatic and the caption). `CALL_SITES`
  `TIMEZONES` takes the page builder, the click and `config_init`; `select_timezone` and `timezone_listitem_layout` are hooked, and
  the layout's label read becomes `jal m1_timezone_label`. V2.1's 27 zones are upstream's first 27, so a saved zone keeps its meaning.
  `TZ_ROW` is 2 on the M1 (1 on the Q2, whose payload is unchanged).
- Item 27 (U17): native. `getAlbumByAlbumArtist` (`0x4eb0e4`) queries through `toolsQueryDbTable`, which `ringnav_library_query`
  already rewrites; the test-only commit is f1 below.
- `83bb35dc` (R15): Scan Folders' ticks. V2.1's page is V1.36's, so its row click, `specfolder_enter`, `specfolder_back` and Scan
  (`on_startscan_onclick`) are hooked; `TICK_COLUMN` is 91 and the scan opens `scanmusic_dialog` (`SCAN_DIALOG`). V2.1's page has no
  Cancel button, so `on_cancelchoice_onclick` is q2only and the ticks go when the page is left.
- `46007aaa` (U29): OK to Disconnect after a USB eject. V2.1's gadget (`storage_demo`, the card as `mass_storage.msg`'s `lun.0`) is
  V1.36's, so `USB_LUN` is one path. The real gap was the style: V2.1's theme has no `s_scrlabel_white24c`, so the label takes
  `STYLE_SCRLABEL_WHITE24C` (one line in `navigation.c`; the Q2's payload is unchanged).
- `8f016881` (U12): directory markers. The M1 builds upstream's `library_scope.c`, the stub is deleted, and `MUSIC_WHERE` carries
  `LIBRARY_SCOPE_TOKEN`.
- `abbe437c` (U13): Simple EQ's Presets button. `peq_ui.c` is upstream's again; the M1's table is {12,130}, {151,96}, {256,52}.
- `b1b919c4` (U34): Battery History. `battery.c`'s 375 becomes `UI_W` (the Q2's `battery.o` is identical); the row follows Standby Limit
  on the Power page, last and iconless, with three lines in `navigation.c`'s existing M1 `ringnav_powermanager` branch.
- `6fbeb1ba` (U25): Night Shift. V2.1's `lcd_t` and `lcd_mem_t` are V1.32's (`lcd_end_frame` calls `end_frame` at `0x7c`), and demo's
  `tk_init` is 320 x 480, so the `LCD_*` names get V2.1's values and `night_paint` stops returning early. The row sits on the Display
  page after V2.1's four rows, before Appearance, with Brightness's icon; the setting is read at boot in `m1_gapless_read`. The
  switch row's label and images are fixed for the M1 in `crossfade.c` (the Q2's bytes are identical). The tint is unconfirmed on a device.
- `2a5a9f60` (U27): scrolling labels' delay, pace and end holds. V2.1's label has no delay field, so `ringnav_hscroll_start` holds
  `MARQUEE_HOLD_MS` on a timer in the label's slot (`0x98`) before stock's start; `HSCROLL_LULL` and `HSCROLL_ONCE` get V2.1's
  addresses. The selected row's marquee is upstream's `marq_moved`; the 1.6.7 `marq_poll` goes.
- `1c206820` (U28): a theme's slide motion. The M1's `home_step` (`m1plus_nav_home_step.inc`) takes the theme's step rows in place of
  the fixed 200/120 ms and easing 8; `EASE_FOLLOW` (Classic's) falls back to stock's easing, since the follow easing is the Q2's
  Cover Flow touch code. The touch settle still uses `HOME_SLIDE_MS`.
- `7fa25f01` (U24): Tidal's lists past 50. The playlist, album and favourite-tracks threads (`0x516b9c`, `0x5178cc`, `0x51b2d4`) are
  hooked to `tidal.c`'s routines; V2.1's pages wait for `tidaldetail_thread_run`, so `TIDAL_PAGE_DONE` nops the two threads' done
  stores (`0x516d40`, `0x517a3c`). The favourites thread has no flag: My Collection parses once `pthread_kill` says it has ended.
  Not checked on a device (no Tidal account).

**Follow-ups** the item reports left, one commit each:
- f1 `f5755ebe`: item 27's test-only pin (`getAlbumByAlbumArtist` stops at its query return `0x4eb1b4`, epilogue `0x4eb350`), and
  `patch.py` drives it in place of the not-ported guard.
- f2 `66475e9b`: `validate_assets` in `test/m1plus/build.py` left out `WEB`. Its premise was stale (item 1 already checks the M1's
  page), so the fix adds `WEB` to the Q2-copy tail the M1 return leaves unreachable.
- f3 `d7c804c8`: `font_quotes` on the M1. V2.1's `default.ttf` has V1.36's quirks (quotes on 256-unit advances, the empty heart at
  xMin 2 and yMax 159, the full heart on a 152 advance), so the build takes `font_letters(font_quotes(...))` as the Q2 does.
- f4 `944a0065`: Standby off after a reset. V2.1's reset `config.ini` says `STANDBYMODE=1`; `default_config(keys=)` takes
  `M1PLUS_CONFIG_OFF`, `(STANDBYMODE,)`, which turns it to 0 (V2.1's `config_init` reads it into `standbyflag`; `COVERMODE` is 0
  already and `WHEELMODE` stays ruled out). An existing `/mnt/data/config.ini` keeps its value.
- `7451a9f4`: the first gates run, on `944a0065`, failed at q2compare: the Q2's `update.tar` was 16 bytes off 1.8.9's. Bisected through the
  saved try builds' patch hashes to item 21: `time_form(top) || set_time_page(top)` in `field_key` and `edit_single` made the Q2
  test `time_form`'s result again (it is in `clock.c`), so `edit_single` grew by one instruction. A conditional keeps the Q2's code as it
  was. The lesson: an item compares the Q2 build's `update_sha256` with the previous item's, not "Q2 unchanged".

**Not in this round.**
- The large-items round, before release B: U36 (the USB charging guard, probing V2.1's charge enable first), U26 (the settings
  restack, following upstream), U7 (the FLAC measurement), U41 (the Cover Flow flick) and item 2 (U16).
- After release B: Modern's flat look (R16) and Classic Modern (R17, which needs it).
- Release B: the card-app words (R19, U31, U32) and Videos in Folder view (U8, which 1.9.0's App Store Videos replaces).
- Classic's rows (R3, R8, R9, R10, R12) wait for Classic.
- Stay unported, each with its reason in `m1plus-unported.md`: Album View's grid (R4), Wheel Sensitivity (R6), Centre's scrub on the lyrics
  page (R7), Vortex's sky (R13) and Hide Games (R18) (no Games on the M1), the Require Output label and the Headphones Required
  boot resume skip (R22), Playlist Sort (U33), and Fast Navigation's wheel thumb (no raw wheel).
- Closed, and out of `m1plus-unported.md`: the MQA side chain (U1, dropped upstream in 1.8.1), the kernel modules' idle clocks (U2,
  1.8.7) and USB Audio/DAC to a host that never reads the card (U3: upstream's `usb_dac.c` went in `21e6eac8`, `check_usb_status` is now
  `usb_charge.c`'s, and the user's USB DAC check passed in §105).

**Comments and the port report.** `patch/m1plus_offsets.inc`'s `STANDBY_LIMIT` comment said the M1 hadn't hooked `toolsIntoStandby`, which
it has (`0x5e5228`), and `check_usb_status`'s row in `M1PLUS_PORTS` read as 1.7.6's `usb_dac.c`; both now say what the code does. Neither
changes the payload, but both files are hashed sources, so the tree's `source_sha256` is no longer V09Dm's.
`TIMER_CTX` has a value (item 11) and is not in the port report's unported names. `ports.py --unported` and `ports.py` pass.
`docs/internals.md` gains the M1's addresses for the card toast (`check_cardmount_status`, `CARD_TOAST`) and the pull-down (`QS_PULL_Y`).

**Checks.**
- Gates on a `--dev` build of `7451a9f4`: all 25 pass (q2compare build audit patch boot menu media np solo bar playback m4b id3
  faults seam natural wait ao resample headset ldac bluealsa ports unit fw), V09Dm (`work/ports/1.8.9/`, `update.bin` `c6fa16f7...`,
  `source_sha256` `181df760...`; logs in `work/ports/1.8.9-gates/`). `test/m1plus/patch.py`: 2412 scenarios, 115 checks not ported, 198
  expected failures in the one gap left (Classic). q2compare: the Q2's `update.tar` is byte-identical to 1.8.9's (`92ed37f9...`).
  `unit` 1444 and `fw` 9754 pass. The first run, on `944a0065`, stopped at q2compare (above).
- `test/unit`'s `test_xiph.py` (16 errors) and `test_build.py::test_stock_header_is_c` fail compiling C on this host outside `gates.py`;
  they did before this round.

**fndiff** against V088m (the build on the device): `work/ports/1.8.9-fndiff.txt`, 490 changed, 260 added, 114 removed of 2159 payload
functions (1.8.5's through this round's together). Beyond §110's 468, 223 and 109, the round changes 22 more, adds 37 and removes 5:
`addon_icon`, `xfade_boot`, `night_row`, the Night Shift and `library_scope` routines, Scan Folders' five, Tidal's four, the
hscroll holds, `ringnav_hold_wait`, `m1_timezone_label` and `m1_gapless_read`; `marq_poll`, `pl_target` and the M1's library-scope stub go.

**For A7.2's device pass** (one `--dev` flash of V09Dm; Screen Off set to Off for the pass and restored after; test only, fixes after).
The checks of §110's list come first:
- The Library's Apps row hidden and shown with `row=library` apps, including after an install and a remove; the App Store row on
  Library and gone from System settings; Hide Apps and Hide App Store.
- Crossfade turns Gapless on, and Gapless stays on. New store apps (Jellyfin, Utilities, Weather; Pocket Boy and ClassiCube under
  Games), and the check over one connection. Soloify install and remove (`listed()` may refuse the install; that was so before).
  A card's `.q2/custom-sources.list` adds its apps. Centre during Update Local Music. Modern unchanged from 1.8.8. Books saves the
  page about 2 s after a turn. `PLAYS_FRESH`. The App Store lists no AirPlay, RockWheel or Rockbox row (§105 B).
- The reboot keeping the place (U5, progress 90).

The round's:
- Wi-Fi transfer (U20): upload, list, download, delete; a file named `$(touch /tmp/x)` creates nothing.
- A fresh reset leaves Enlarged Art off (U14) and Standby off (f4); an existing `config.ini` keeps its Standby value.
- A Vietnamese title (needs such a tag on the card) in lists, Now Playing and Cover Flow (R14). Curly quotes in tags show without a wide
  gap; the rating picker's empty and full hearts are the same size on one line, with a gap (f3).
- `q2remote.py log` reads `/tmp/q2-demo.log`, whose tmpfs is at most 8 MB (R21). The Library's Apps and App Store icons (R23).
- Appearance: Hide Streaming and Hide Folder in Split, Full and Carousel; Carousel keeps the cards (R2).
- Cover Flow settings (Sort, Fast Navigation, Scan Song Durations, Position Bar, Artist View, Playlist View): Position Bar shows and
  fades while browsing (R1); Sort: Year with Fast Navigation on, a fast knob spin jumps year to year with the year shown big, and off
  it goes album by album (U37); Scan Song Durations fills lengths after Update Local Music, then Long Songs (U38); Playlist View:
  playlists as covers, art for a playlist with a picture and one without, Centre on a cover, and a cover's hold menu with New
  Playlist (U35).
- Shortcut: Controls cycles Favorites, Shuffle, Rated Albums, Playlists, Artists, Albums, Podcasts, Audiobooks, None; None hides Home's
  Shortcut row (Split, Full) and Carousel's card reads Favorites; Playlists opens V2.1's page; Podcasts and Audiobooks open their
  folders or toast that there is none on the card (R5, U19).
- Crossfade on, `[PLAYSET] GAPLESS=0` in `/mnt/data/config.ini`, reboot: Gapless on, the switch too (R20).
- USB Storage under Minimal and Modern, Time in Title on and off: no clock in the bar, back after leaving (R11); eject from a host
  (macOS, Linux or Windows): "OK to Disconnect" replaces "USB Connected" (white, centred, about 20 px), and `lun.0`'s `file` holds the
  card while connected and empty after the eject; Audio/DAC mode unchanged (U29).
- About: a tap on the Wi-Fi MAC row, and Centre on it, toasts the address alone; see whether the MAC overruns (R24).
- Standby with a card in, wake: no "TF card" toast (U30). A confirm prompt closed late (screen off with it up): no crash (U39).
  Hold for Shut Down?, drag down from the status bar: no Quick Settings, and the prompt's buttons work (U40).
- Buttons Lock (Keys or All), screen off: SyncLink's play/pause, previous and next work and the real buttons stay locked; try the lock
  flipped too, if a device is at hand (U9).
- Folder: no card in, SD and CD Library without a USB drive; SD, OTG and CD Library with one (U18).
- Set Time Manually (Automatic Time Set off, restored after) in Knob: Navigation: the knob edits the outlined field, Centre walks hour,
  minute, year, month, day, and on the day saves and goes back; Previous saves too; a swipe moves the outline; a double Centre turns
  the screen off; the white outline looks right over V2.1's gold selectors (U22).
- A CD rip complete, in Light Mode and dark: black box, grey edge, readable text, OK works (U21; needs a USB CD drive).
- Streaming: a card app with `icon-40.png` and one with only a 52 px `icon.png` each show their own icon in the 40 px box (scaled, not
  cut), and one with neither shows `stream_app`; look under Minimal (greying) (U10).
- Play/Pause's hold opens the menu at about 0.7 s; Previous held where it is Back goes to Now Playing at about 0.7 s; on Now Playing
  Previous keeps 1 s, as the other keys do; Power's hold (power-off, Standby) is as before and repeats once a second (U11).
- Time zones: 43 zones (45 rows with Automatic and the caption), each label with the current offset, west to east; pick a new one
  (Kathmandu): the clock moves at once and the tick follows; a zone above 26 survives a reboot; the user's existing zone is unchanged (U6).
- An artist's albums under Album Artist include the untagged ones; no artist gives untagged music only, no audiobooks or podcasts (f1, U17).
- Scan Folders: a tap on a leaf folder's name ticks it, one with subfolders opens; tick albums under two artists, Return, Scan: both
  scanned; a revisited folder keeps its ticks and Select All lights when all are ticked; Return from the card's list forgets them; Scan
  with none says "Folder not specified" (R15).
- A `database.ignore` (or `.database.ignore`) in a folder, then Update Local Music: its songs leave the Library lists, Era and Cover
  Flow; a `database.unignore` in a subfolder brings those back; explicit playlists still play hidden songs (U12).
- Simple EQ: Enabled, Presets and R fit at 320 px ("Enabled: Off" and a long preset name not clipped); the knob goes tabs, Enabled,
  Presets, R, sliders; Presets opens Stock presets, and Return or a pick comes back to Simple with Presets focused; R resets the gains (U13).
- Power's last row, Battery History (no icon): the page opens; after an hour unplugged the graph and rows fit 320 px with the 100, 50 and
  0% labels not clipped; Export Log writes `battery-log.txt`; Back returns to Power with all rows; the knob and touch scroll the rows (U34).
- Night Shift: the screen visibly warms with On, with Auto at and after 19:00, and clears with Off; the slider drags; a reboot with On
  saved stays warm; no bright specks on icons (U25).
- Scrolling labels: a long label holds about 1.5 s at its start, scrolls at Now Playing's pace, holds about 1.5 s at its end and snaps
  back; a label that doesn't loop scrolls once and rests on its start; the selected row's title makes three passes then stops, and
  stops on a selection move or with the screen off; Display's long rows rest on their start until selected (U27).
- Slide motion per theme: the carousel's and Cover Flow's knob steps move as before, single and fast turns (U28).
- Tidal (U4, U23, U24): unchecked, no signed-in account. If one turns up: more than 50 playlists, albums and favourites listed once,
  no duplicates, 50 or fewer unchanged, reopening while loading, a spinner until the whole list (cap 2000); the store pages' knob rows.
- FLAC: no check this round; the decoder's CPU on a 24/96 and a 16/44 file against the Q2's numbers belongs to the large-items round (U7).

**Next:** merge into `staging` (`git merge --no-ff ports/1.8.9`), then A7.2's pass, then release 1.8.9-m1.1 with the user's go-ahead.
`gates.py --from` and `--only` and the release refuse V09Dm against the edited tree, so a build for the release is made again.

## 112. Device pass: V09Dm and its fixes (Dec 2)

`.plan/device-pass-1-8-9.md` on `V09Dm` (§111: a `--dev` build of `7451a9f4`, `update.bin` `c6fa16f7…`, `source_sha256` `181df760…`,
About "1.8.9 dev 2"), flashed by the user over V088m: §110's carried checks, then §111's list, with Screen Off set to Off for the
pass. Sections 0-11 over `q2remote`, section 12 the user's. Notes, shots and logs: `work/ports/1.8.9-pass/` (`notes.md`);
findings: `.plan/v09dm-pass-findings.md`. 38 items run over `q2remote`: 37 passed, 1 finding (A), 3 left unchecked (Tidal's U4, U23
and U24: no signed-in account); the rest is the user's.

**The user's checks** (§111's hands and hardware list: Bluetooth, the Power hold and Shut Down?, a prompt left up at screen-off, the
Standby toast, SyncLink under the Buttons lock, USB Storage, Folder's roots with a USB drive, Battery History after an hour, Night
Shift by eye, the knob's glides, Simple EQ's R, a power cycle) all passed but three: B, C and D below. C was found once the user
looked for it (Idle's second page); D was retested, and works on Linux and Windows.

**Findings** (no regressions among the passes; fixes on `fix/1.8.9-pass` from `dc150644`):
- **A, Centre during Update Local Music turns the screen off (closed: upstream's behaviour).** One Centre press while "Updating"
  ran turned the screen off (`g_backlight_status` 0); the scan went on and finished, and a wake came up on the lock screen
  (`1-update-centre.png`). Upstream 1.8.9's `6311b8a8` (#455) does that on purpose: Centre turns the screen off during Update Library,
  and Return or Cancel stops the scan; `SCAN_CENTRE` is what makes the Q2's dialog test never match. V2.1's dialog binds no key-up, so
  the press falls to V2.1's own knob press, the same result. No change. **The right expectation for §110's and §111's checklist line
  "Centre during Update Local Music"** (they stay as written): the screen goes off, the scan finishes, and Return stops it.
- **B, About: the knob reached only the last rows (fixed, `92b2fcd0`).** The user's find; the `q2remote` pass had tapped and Centred
  the Wi-Fi MAC row only. Cause: item 15 (`45a5b95b`, the MAC tap) bound a click on that one `list_item`, and ringnav's knob walks a
  page's clickable rows, so V2.1's About, whose rows had no clicks, went from scrolling to one target. `ringnav_about`
  (`m1plus_nav_about.c`) now binds a click that does nothing on each other row, CFW. Version's too; the highlight walks all eight rows
  down and back up. `test/m1plus/patch.py` walks V2.1's About from its asset. The Q2's `update_sha256` stays `92ed37f9…`.
- **C, Battery History is hard to find (deferred, U26).** The user looked in Idle. On the M1 it is the last row of Idle's second page
  (swipe left), below the visible area until the list scrolls (`9-battery-row-knob.png`), as the M1 has no Power page. It goes to the
  large-items round with the settings restack, which gives it its own place; `m1plus-unported.md`'s row says so.
- **D, USB Storage showed no "OK to Disconnect" (closed).** The user retested: it works on Linux and Windows, and keeps testing it.
  The host and eject of the first try weren't recorded.

**Notes, not findings:**
- The App Store's fetched list (upstream's `sources.list` today) has no Pocket Boy, and Groovebox is under Apps: §110's "Pocket Boy
  under Games" no longer applies. Apps has 20 rows, Games 8; no Rockbox, RockWheel or AirPlay row. Soloify isn't in the fetched list.
- Streaming under Minimal greys only the card apps' icons; V2.1's own rows (Tidal, HiFi Music, Soloify, Internet Radio,
  Configuration) stay coloured.
- Folder Root's cycle offers "System Volume Information" as a root.
- Switching Theme Minimal to Modern turned Light Mode On (Modern's preset, §99 K), put back through its row.
- One 600 ms Previous press on Library did nothing, then eight more at 300 to 680 ms went back, and 820 ms went to Now Playing; not
  reproduced. Cover Flow and marquee shots mid-repaint show stacked covers and sheared glyphs: `shot` reading the framebuffer, as §104.

**Not checked on the device:** Tidal's U4, U23 and U24 (no account); Vietnamese tags (R14), `database.ignore` (U12), Playlist View's
art (U35), a card app with a 52 px `icon.png` only or none (U10), a CD rip (U21) and music with no album artist (f1, U17), the card
having none; the Scan Song Durations fill after an Update with new music (U38; Long Songs shows lengths); Books, and a card's
`.q2/custom-sources.list`. Those rows keep "device check pending" in `m1plus-unported.md`.

**V09Em** (`fix/1.8.9-pass`, "1.8.9 dev 3", `work/fix/1.8.9-pass`, `update.bin` `19e767ba…`) was flashed by the user, and About's knob
walk confirmed.

**Unported doc.** The pass's confirmed rows left `m1plus-unported.md`, as its header says (a row is removed once its port has passed
on the device), and a paragraph names them with a pointer here. Battery History stays as a row with its place noted, and Fast
Navigation's row now says what passed.

**State after.** Screen Off is back to 1 min (`LIGHTTIME=3`) and Boot to stays Q2 Pod at the user's wish (`boot-target` `q2pod`).
Rating, Sort, Fast Navigation, Position Bar, the Hide rows, Shortcut, Automatic Time Set, the time zone (New York), Crossfade,
Light Mode, Night Shift (Off) and Scan Song Durations (Off) were each put back through the UI. `config.ini` differs from the
pre-pass one in `LIGHTTIME` and nine keys at their defaults (`NIGHTSHIFT`, `NIGHTK`, `HIDESTREAM`, `HIDEFOLDER`, `HIDEAPPS`,
`HIDESTORE`, `CFPOSITION`, `BIGLIBRARY`, `SCANDURATIONS`) that 1.8.9's rows wrote when touched. Ratings, cover sort, books and the EQ
files are identical. `q2-crash.log` has one new entry, the shell reboot.

**Next:** merge `fix/1.8.9-pass` into `staging`, then release 1.8.9-m1.1 with the user's go-ahead.

## 113. 1.8.9-m1.1 (Dec 2)

The user (Dec 2): release what `staging` carries, upstream 1.8.9 (§101–§110), the 1.8.9 port round (§111) and the
V09Dm pass and its fix (§112). `fix/1.8.9-pass` fast-forwarded into `staging` (139e81cf), which the user pushed.
- 09658a95 wrote the changelog entry: the upstream changes since 1.7.6 that run on the M1 Plus, this round's ports, two
  known issues (no Soloify row in the App Store's list; the Games tab lists games the M1 Plus can't open) and a "Not on
  the M1 Plus yet" bullet pointing at the port report.

**Package** (`tools/release_m1.py package`, from `work/gatetree` at 09658a95, `work/release/1.8.9-m1.1`): `V1891`,
built twice with byte-identical `update.bin` (`c1a8b560…`) and ZIP (`a9afed37…`); the release gates and
`test/release_m1.py` pass. The source differs from §112's `V09Em` (92b2fcd0) only in docs.

**Flashed:** the release `update.bin` was copied to the card over q2remote (hash checked) and the user flashed it from
V09Em and checked it by hand. Before that, at the user's request, the card's old test leftovers went: 30 old
`.q2/update-*.bin`, the earlier passes' backups and saved configs, and the Soloify step backups. `.q2` keeps `apps`,
`sources.list`, `update-V088m.bin` (a `--dev` build to flash for q2remote again), V09Dm's saved config and boot target and
`config-pre-V1891.ini`.

**Released:** the user pushed `staging` (09658a95), the draft verified (the asset downloaded back and compared), and the
user published it on Dec 2 (23:49Z). The tag `1.8.9-m1.1` is 09658a95, and `main` moved from cc3dbe3e (1.7.6-m1.1) to
09658a95. The M1 stays on V1891, a release build without q2remote: the next device pass flashes a `--dev` build by hand.
Next: the large-items round (batch 5: the USB charging guard, the settings restack with Battery History's place, the
FLAC measurement; Cover Flow's flick; English for V2.1's Chinese UI), then release B to 1.9.7 (`.plan/sync-1-9-7.md`).

## 114. Merge step: sync to 1.9.0 (Dec 5)

`sync/1.9.0` from `staging` at `f231e4e7` (§113; backup `refs/backup/pre-sync-1.9.0`), the first step of release B's sync to
1.9.7: upstream 1.9.0 over 1.8.9. Its changes that reach the M1's code:
- Stock's objects are typed (`da6a22c6`, `4c1e3406`, `d96d68d8`): most of the merge is retyping.
- Books and Videos leave the firmware for card apps (`535b6d10`, `db445835`): `books.c` and the video player are deleted.
- `systemset_netservice_page_init` is hooked (`0d7f06c8`, `netservice.c`): a card app whose q2app says `row=network` gets a row
  in Network.
- New `ADDON_CAPS` words: `gameview` (`2778f906`), `eq` (`2580f3e0`), `screen` (`9bcadeee`), `volume` (`215dc9cb`), `wifi`
  (`466dc2fe`), `network` (`0d7f06c8`), `bar` (`eeec3236`) and `switch` (`9117c8dd`), with `addon_eq.c`, `addon_wifi.c` and
  `addon_bar.c`.
- An app's slot is taken when it opens (`addon_open`).
- The Coverflow position scrub (`51276be2`, `5c476fb6`), the visualizer's Pulsar and Contour, and Play/Pause held on a list row
  playing shuffled (`1bc33a30`).

**The merge** `e29f4b38` (`Merge tag '1.9.0'`) had 32 conflicted files and 150 hunks, mostly upstream typing stock's objects. Every
resolution is in the merge message.

**Commits** on `sync/1.9.0`:
- `cbb9ef57`: the M1's handlers and stand-ins take 1.9.0's stock types.
- `f4beecf9`: the payload sources follow 1.9.0's: `books.c` out; `addon_eq.c`, `addon_wifi.c`, `netservice.c` and `addon_bar.c` in.
- `aef72c36`: the M1's rootfs keeps upstream's 512 KiB free-space floor (`ROOTFS_FREE_MIN`).
- `4d34d5fd`: the `systemset_netservice_page_init` hook is NOT PORTED (`row=network`, `0d7f06c8`); the M1's trampoline is its stub.
- `f751500b`: the M1's Streaming rows hold their app's slot, as 1.9.0's `addon_open` takes one.
- `18517cec`: the M1's QR page hides its PIN caption when there is no PIN.
- `ce4f3e15`: the M1's `ADDON_CAPS` offers none of 1.9.0's words (an app asks for a word before it uses its feature).
- `2be2326f`, `78c08c08`, `0087c408`: the suites merged: `build.py`, `patch.py` and the App Store's list (Soloify is now row 14).
- `38529771`: the Library drops Books and Videos, following upstream as release B had planned. `m1plus_books_video.c`,
  `m1plus_video_overlay.c` and `m1plus_video_sound.inc` are deleted.
- `a5bec8cd`: `LOAD_DIRECTORY_RET` and `BOOK_ROWS`, left unused, go.
- `b47fbd8a`: `boot.py`'s `--media` walk opens no Books (`LIB_ROWS` 18 to 17, `KNOB_UP` x9 to x8).
- `8727f233`: `boot.py`'s knob step waits 8 s, not 3. V2.1's volume dialog closes 3 s after the last turn, and the first gates run
  caught its band still over Playback settings under load; the same build passed unchanged when `boot.py` ran alone.

**Checks.**
- `q2only.py`: 112 lines, mostly retyping. Followed: the addon slot and the QR PIN caption. Ruled out: the `ADDON_CAPS` words and
  the Coverflow scrub.
- `offsets.inc` is unchanged, there are no new hex literals, and no Q2 images or sizes the M1 runs.
- Stand-ins: `ringnav_stream` is followed; `ringnav_localmusic` was Books and Videos, which are gone.
- `unifdef` of the Q2 side is clean.
- `SUITES` is unchanged: 1.9.0's new suites are under `test/fw/`.
- `.scratch` ends at `0xbfb310`: 52,464 B under `0xc08000` (66,912 B at 1.8.9).

**Not ported** (rows in `m1plus-unported.md`): the Network card-app rows (`systemset_netservice_page_init`); the card-app words
`gameview`, `eq`, `screen`, `volume`, `wifi`, `network`, `bar` and `switch`; the Coverflow position scrub; the Books and Videos card
apps, left for release B's card-app ports. The Videos in Folder view row is closed: the M1's Library has no Videos row any more.

**Gates:** all 19 pass (q2compare build audit patch boot menu media np solo bar playback m4b id3 faults seam natural wait ao
resample headset ldac bluealsa ports unit fw) on the build `work/sync/1.9.0`. In the first run q2compare, build, audit and patch
passed and boot failed on the flake above; after `8727f233`, boot through fw passed with `--from boot`. Logs:
`work/sync/1.9.0-gates.log` and `work/sync/1.9.0-gates2.log`.

**fndiff** against V09Em (`work/fix/1.8.9-pass`; the device runs the release V1891, the same source but for docs):
`work/sync/1.9.0-fndiff.txt`, 316 changed, 36 added, 63 removed of 2,133 payload functions. The removals are mostly `books.c`
(54); the new ones are `addon_bar`, `addon_eq`, `addon_wifi`, the addon slot and bar icon functions and `coverflow_position`'s
additions.

**For the device pass** (the user's, later):
- The Streaming rows after an App Store install and a remove.
- The QR page's PIN caption.
- The status bar with the battery and the play state.
- The visualizer's Pulsar and Contour.
- Play/Pause held on a list row plays shuffled (`1bc33a30`).
- The App Store's Apps tab now lists Books, Videos and Groovebox (untested on the M1).
- The Wi-Fi transfer takes the new video types.
- The Library without Books or Videos, and a card's Books folder adds no row.

**Next:** land on `staging`, then step 1.9.1 (structural: `link.ld`, so a flash).

## 115. Merge step: sync to 1.9.1, structural (Dec 5-6)

`sync/1.9.1` from `staging` at `6e498b97` (§114 landed; backup `refs/backup/pre-sync-1.9.1`): upstream 1.9.1 over 1.9.0, the
second step of release B's sync to 1.9.7. It is structural: the `.scratch` section grows and the payload links with
`-O2 --icf=safe`, so it takes a flash.

**The merge** `d43b339c` (`Merge tag '1.9.1'`) had 69 conflict hunks in 25 files, mostly upstream's `tr()` landing on lines
where the M1 names a view, a style, a size or a model text. Every resolution is in the merge message. Notes:
- Upstream's new `screen_off()` uses `WM_KEY_SLEEP`: `KEY_CENTER` on the Q2, `KEY_POWER` on the M1.
- `ringnav`'s double Centre keeps the M1's `stock_keyup_trampoline`.
- The four new Q2 Pod rows go before the M1's two Knob rows, so the shared indices agree.
- The Q2's `SPOT_T_*` texts are marked `N_()`, so `langpack.py` still lists them.

**Commits** on `sync/1.9.1`:
- `ccae0caa`: the M1 build gains `app_user.c`, `APP_UID`, `GLYPH_FALLBACK_RANGES` and `FONT_GET_GLYPH` (`0x24`; V2.1's
  `font_get_glyph` at `0x6508b0` is V1.36's).
- `5b6e7d56`: `screen_off`, `loop_wait` and `loop_wake` link on the M1; two `#if !M1PLUS` seams hid functions they call.
- `b052a416`: two new V1.36 addresses no longer run on the M1: `np_update_poll` called `0x53cf08` from `ringnav_wm_paint`, and
  `side_seek` wrote `0xa4e880`. The build linked, but would have crashed on the device.
- `d030d37c`: `STANDBY_UMOUNT` is ported to V2.1's `into_standby` `jalr` at `0x4e776c`.
- `bcd736d7`: the port report takes 1.9.1's hooks and sites (the Q2 mirrors for `BT_SERVICE` and `STANDBY_UMOUNT`, and the
  NOT PORTED rows below); the M1 hides the Receive Audio row.
- `89057ed2`: a card theme's widget rules leave the M1's Now Playing and lock screen alone.
- `db1a46ea`: the M1's `ADDON_CAPS` offers `playkept`, so the shared `.play` scan does what it promises.
- `13ee7953`: the M1 links with `-O2 --icf=safe` as upstream does: payload `patch_bytes` 827,208 → 821,320.
- `313b3b67`: the `build.py` suite is merged; fonts compare by glyph id; `SET0.home_row` replaces the dropped `HOME_ROW`.
- `2b338ed8`: comments in `tools/m1plus.py` and `m1plus_offsets.inc` say which of 1.9.1's build steps the M1 takes or rules out.
- `55f0fdfa`: `patch.py`, `q2emu` and the scenario cases are merged; one new Classic gap entry.
- `c488201d`: `ao`, `natural` and `seam` set `hci_emu.AUTH`, as upstream moved where the licence-check address is read.
- `9c117cb7`: the confirm rows' `tr_text` follows upstream's.

**Card apps without root**, ported at the user's request (Dec 6) after the merge first left it NOT PORTED (upstream `a53d8769`,
`5579051d`):
- `560fed3d`: all the C was already shared and compiled on the M1 (`app_user.c`, the drop, the secrets, `/dev/fb0`,
  `/dev/shanling_dac`, `/dev/snd`), but `app_card()` was 0 because the card wasn't mounted for uid 1000. Upstream's rootfs
  hooks apply unchanged: V2.1's mdev script and `mdev.conf` are line for line the Q2's; `wifi_connect.sh`, `passwd` and
  `group` (video 28, audio 29). `q2mount` is added with `S20urandom`'s metadata. `CARD_MOUNT_LINE` is written into V2.1's
  `usbmode_exit` (`0x54575c`): `ntfs-3g %s /mnt/mmc` is at `0x7523b0`, with one reference at `0x5458c8` (word `0x24a523b0`);
  its tail `mnt/mmc` at `0x7523bc` is also the System Update thread's (`0x471070`) folder, which is kept and checked.
  Standby: V2.1's `into_standby` (`0x4e7508`) unmounts (`0x4e776c`) and suspends, and the card returns as a removal and an
  insert, so the mdev script mounts it. `test/m1plus/build.py` runs the shared rootfs checks on the M1 too and asserts V2.1's
  mdev lines are the ones `mount_check` tests. `patch.py`'s NOT PORTED line became a check (NOT PORTED 117 → 116).
- `ef1434b1` (M1 only): V2.1's Format (`format_sdcard` `0x4d88c0`; V1.32 has none) unmounts, runs `mkfs.exfat`, then mounts
  with the plain line. Its `addiu` at `0x4d8a4c` (`0x24a5aa28`) now points at `q2mount`'s line (`0x24a523b0`),
  `FORMAT_MOUNT_M1PLUS`. `q2mount` reads only `$1`, and its last try is stock's plain mount.
- `d1049831`: an `#if M1PLUS` seam in `app_user.c` sets V2.1's HiFi Music login `/mnt/data/login.conf`
  (`readLoginInfoFromFile` `0x4f78a0`) to 600. V2.1 has no `baidu_token.conf`.
- `da73d1b2`: docs in `docs/m1plus.md` §6 and §8.
- q2remote is unchanged and stays root: `S90play` starts it (stock plus `BOOT_HOOK`, `REMOTE_HOOK`, `LOG_HOOK`), not
  `app_system`, in `/bin/sh` with no drop. It reads its 600 key as root, and its card check reads `/proc/mounts`.
- Known: after a HiFi Music or Tidal login while an app runs, `login.conf` and `tidal.conf` stay 644 until the next app start,
  as upstream notes for its secrets. Whether mdev makes `/dev/fb0` and `/dev/shanling_dac` root:root 660 only the device shows.

**Checks.**
- `q2only.py`: 81 lines. Followed: `screen_off`, `playkept`, the logo's `N_()` and `FONT_GET_GLYPH`. Ruled out the rest as
  `tr()` only (Languages), Classic, the flat look and `QUEUE_LEAF`.
- Hex literals: `0x53cf08` and `0xa4e880` are now guarded; flac's `DISPATCH` and `MCU_WRITE` are code the M1 doesn't take.
- Q2 sizes appear only in Classic, the games and `card_widgets`. The stand-ins are `tr()` only.
- `unifdef` of the Q2 side: staging's seams plus the new constant-folded `if (M1PLUS)` seams.
- `SUITES` is unchanged: 1.9.1 adds none, and deletes the `flac_*` lab suites and `module_regions`.
- `SH_MAX` is 48 in `patch/netupdate.c`: shared, no override.
- `2eb4894b` and `e6195be8`: the font change reaches the M1 through the shared `font_letters`; the `.pdr` change doesn't.
- `ports.py`: 866 hooks, call sites and names, all classified.
- `.scratch` is `0xbf0000`–`0xc1f694`: 194,196 B of state (176,912 B at 1.9.0), 100,716 B under `0xc38000` (`SCRATCH_MAX` + 32 KB;
  52,464 B at 1.9.0). The payload has 161,720 B of room under `SCRATCH`.
- Try builds in `work/sync/1.9.1-try`: Q2 V09Wi (`payload_room` 172,584, `state_room` 74,860); M1 V09Xm, then V09Zm with the
  root drop (`m1-noroot`). The Q2's `update.tar` is byte-identical to 1.9.1's (`q2compare`). `fw` `test_addon` and
  `test_spotify`: 1019 passed.

**Not ported** (rows in `m1plus-unported.md`): Languages (`locale_info_tr`, `systemset_language_page_init`, `FONT_GLYPH_LEAF`;
`47ccae00`, `8ef06ea8`, `e0a1cd78`); Bluetooth's Receive Audio row (`c37ef8a9`, `BT_SERVICE`); held Next and Previous seek with
the screen off (`6f440c5a`, `side_seek`); Now Playing's forced update on a title change (`65a74b38`, `0382e009`); a card theme's
widget rules on Now Playing and the lock screen (`e89cec82`; accent, page colour, battery style and Home rows still apply);
Hide Duplicate Albums, Hide Duplicate Songs and Log Failed Artwork (`eaac85b0`, `fbebee75`); a key ending the dark idle
(`e39f9287`, `DARK_IDLE_SLEEP_MS` 1000; the M1 has no `QUEUE_LEAF` and keeps 250 ms); and, build only, the stock-call stubs
(`99d35f4f`, `cf1e0a9c`) and zeroing `.pdr` in stock's other binaries (`2eb4894b`; the M1 zeroes the demo's alone and has 1.4 MB
of rootfs above the floor).

**Known gap** (a note, not a NOT PORTED feature): `langpack.py`'s template can't list three texts, `QR_NO_WIFI`, `TOO_LONG_PLAY`
and `TOO_LONG_CHAPTERS`. They are now `tr(MACRO)`, with the M1 seam's model texts defined in `patch/m1plus_q2.inc` and
`m1plus_offsets.inc`, which it doesn't scan. Builds are unaffected.

**Gates:** all pass in one run (q2compare build audit patch boot menu media np solo bar playback m4b id3 faults seam natural
wait ao resample headset ldac bluealsa ports unit fw) on the build `work/sync/1.9.1` (`--dev` **V0A0m**) at `da73d1b2`. Log:
`work/sync/1.9.1-gates.log`.

**fndiff** against V09Em (`work/fix/1.8.9-pass`): `work/sync/1.9.1-fndiff.txt`, 564 changed, 116 added, 75 removed of 2,201
functions. The new objects are `app_user` (5), `card_rules` (10), `card_theme` (11), `language` (20) and `coverflow`'s additions;
`books.c` is gone (54).

**For the device pass** (the user's: flash V0A0m, a structural step):
- `.scratch` state kept (the queue, crossfade, Cover Flow, the status bar), and the whole payload after `-O2 --icf=safe`.
- Standby's card unmount waits (no dirty card, `/tmp/q2-umount.log`).
- The bluealsa2 launcher passes `-p a2dp-sink`: send to headphones, and receive from a phone.
- Double Centre screen-off on lists, the EQ, the Crossfade and Night Shift page, and Now Playing.
- Crossfade and Night Shift values Off and Auto.
- A card's `/Q2Pod/theme.txt` under Modern: accent, page colour, battery style and Home rows.
- A card app's leftover `.play` is not replayed after a demo restart (`playkept`).
- The confirm dialog's Cancel and OK text.
- The App Store's new rows (Plex, EQ Studio, Mixtape, Tailscale, Six Track, Q2 Hero, PICO-8), and Soloify at row 18.
- Minimal and Modern album track rows (artist · length).
- Card apps without root:
  - `/proc/mounts` shows uid=1000 for `/mnt/mmc` after boot, a card insert, Standby's resume, USB storage's end and a Format
    (the riskiest: uid=1000,gid=1000 on a fresh exFAT on V2.1's kernel).
  - Apps run as uid 1000 and write the card.
  - Soloify plays through `/dev/snd` and the audio group (else its q2app needs `root=1`); Spotify; an `audio=1` game on the
    jack; Bluetooth through bluealsa.
  - `/dev/fb0` is root:video 660; `/dev/shanling_dac` and `/dev/snd/*` are root:audio 660.
  - `wpa_supplicant.conf`, `tidal.conf`, `login.conf` and `q2remote.key` are 600, and Wi-Fi saves are 600.
  - The q2remote shell works, and System Update from the card works.
- §114's 1.9.0 items, untested yet.

**Next:** land on `staging`; then the user's flash and device pass; then the large-items round.

## 116. Device pass: V0A0m (1.9.0 + 1.9.1) (Dec 6)

§115's "For the device pass" list and §114's 1.9.0 items on `V0A0m` (§115: `work/sync/1.9.1`, About "1.9.1 dev 2",
`update.bin` sha256 `f9f32950…`), flashed by the user. The system update's peek accepts the payload hash. Over `q2remote`, with the
user's hands for the card, USB storage, standby and Bluetooth. Shots are in `work/sync/1.9.1-pass/`; findings in
`.plan/v0a0m-pass-findings.md`. Three findings (A, B, C).

**A. Card apps without root.**
- **Pass:** `/mnt/mmc` mounts uid=1000,gid=1000 after boot, and after the five reboots of the pass (`ls -lnd` 1000 1000). A card out
  and in (user): uid=1000,gid=1000, and the app writes the card; dmesg's exFAT probe errors on `mmcblk4` are the whole-disk probe,
  as at every boot. USB storage plugged, ejected and unplugged (user): uid=1000,gid=1000, and the app writes (see the masks below).
  Standby and resume (user, Auto-standby On, 5 min idle): `PM: suspend entry (deep)` and `suspend exit`, the card came back as a
  removal and an insert, uid=1000,gid=1000 with boot's masks, the app writes, and there is no `/mnt/data/q2-card-busy` (it is
  written only when the umount fails; there is no `/tmp/q2-umount.log`, so §115's name for it was wrong) and no "not properly
  unmounted". Soloify's `run` and `q2-soloify` have Uid/Gid 1000 and Groups 28 29, play through `aplay` (the user heard it) and
  write spot.log on the card; File Browser and the store's installs also run and write as uid 1000. After an app start `/dev/fb0` is
  root:video 660, `/dev/shanling_dac` and `/dev/snd/*` root:audio 660; `wpa_supplicant.conf`, `tidal.conf` (644 before the start,
  600 after) and `q2remote.key` are 600, and there is no `login.conf` on this device. Soloify plays; Bluetooth through bluealsa
  works both ways (user; bluealsa runs as root). q2remote's shell is `uid=0(root)`, and System Update's TF card update finds
  `update.bin` ("Confirm Update?"); Cancel.
- **Not reached:** a Wi-Fi save staying 600 (it would re-save the user's network).
- **Dropped:** the `audio=1` game check: games are not ported to the M1 (the user, Dec 6).
- **Left to the user:** the Format check, outside this record.

**B. Structural 1.9.1.**
- **Pass:** the queue, Crossfade Off, Cover Flow (opens on the playing album) and the status bar (play/pause icon, battery, charging
  bolt) are kept across reboots; Home, the Library lists, Now Playing, the settings pages, the App Store and a Cover Flow smoke.
  Double Centre keeps the screen off on the main menu list, the EQ and Now Playing. Crossfade is Off and Night Shift is Off. A test
  `/Q2Pod/theme.txt` (accent `#c04a8a`, bg `#1e1226`, battery inside, `home_page hide btn_playing`, `text btn_folder Albums`,
  `playing_page hide img_cover`) under Modern was copied at the first boot and applied at the second: pink accent, aubergine pages,
  battery inside, the Now Playing row hidden, Folder renamed Albums; Now Playing kept its cover and the lock screen was V2.1's own.
  With the file removed and two reboots, all was back. V2.1's confirm dialog reads Cancel / OK. The App Store's rows are present,
  with Soloify last (row 24 of the live list). With Scan Song Durations on, Cover Flow's track rows read "Lorien Testard · 02:50"
  in Modern and Minimal; with it off they stay one line, as upstream `dfae3795`.
- **Fail:** double Centre on the Crossfade and Night Shift pages (finding B).
- **Fail:** the headphones' play/pause while the M1 sends (finding C). Sending to the headphones and receiving from a phone work (user).
- **Not reached:** a card app's leftover `.play` not replayed after a restart (it needs a card app's leftover `.play`); it is left to
  the gates.

**C. 1.9.0.**
- **Pass:** Subsonic installed gives its Streaming row, and removed it is gone, the other rows unchanged. Pulsar and Contour are
  among the visualizer's styles (a tap cycles them), put back to the user's radial style. Play/Pause held on Library, Ratings, Top
  Rated plays it shuffled (upstream does it on Ratings rows only; Albums' hold is its menu). Library has no Books or Videos rows,
  with `Books` and `Videos` folders on the card. The kept `.scratch` state also counts here (B above).
- **Listed, not installed:** the store's Books, Videos and Groovebox rows.
- **Not reached:** File Browser's QR page has a PIN (shown with its caption), but no app with a sign-in approved elsewhere was at hand.
- **Not tried:** Wi-Fi transfer accepting the new video types.

**Findings:**
- **A, Soloify's first start after boot gives no sound.** After boot (local music paused, hciplayer holding the PCM), Soloify, Liked
  Songs, a song: the clock ran, `aplay` (uid 1000) owned the PCM in RUNNING with `hw_ptr` stuck at 16, then `aplay: pcm_write:2051:
  write error: Input/output error` and spot.log `output lost: hardware gone`. Pause and play again: it played (the user heard it). The
  next track played, and a fresh start after local music (hciplayer) played too. dmesg: the failed start had
  `es9069q_startup`, `hw_params` and `mute[OFF]` without the `headphonetype on[2]`, `dac_set_filter`, `dac_set_gain` sequence the
  working starts had, and the next open logged `es9069q ... ASoC: error ... -5` (I2C). No permission errors are in any log, so the
  pass doesn't show whether root would have done the same. To decide: reproduce on a fresh boot as uid 1000 and with the app as
  root (q2app `root=1`, or V09Em), then fix in the app or the firmware. Shots `s11`, `s13`, `s14`.
- **B, double Centre on the Crossfade and Night Shift slider pages doesn't keep the screen off.** The panel powers off and on
  again about 0.2 s later to V2.1's lock screen (dmesg `h320qn01_power_off`, then `_power_on`): 2 of 2 on Crossfade, 1 of 1 on Night
  Shift, with a 45 ms host-sent gap. The same press stays off on the main menu list, the EQ and Now Playing. It looks like the
  slider page takes the first press as V2.1's power key and the second wakes it. Shots `s41`, `s43`.
- **C, the headphones' play/pause (AVRCP) misbehaves while the M1 sends.** A regression: it worked on 1.8.9-m1.1 (the user).
  Sending local music to Bluetooth headphones, the headphones' pause while playing seems to do nothing, and their play while
  paused plays a split second and stops. The M1's own Play/Pause works, and everything else Bluetooth does works (send, and receive
  from a phone through `bluealsa -p a2dp-sink` and `bluealsa-aplay`, all root). demo's log shows `===pause===` and `===play===` in
  pairs (copy `/mnt/mmc/.q2/bt-pass.demo.log`), which reads as each button press being taken twice, a toggle undoing itself. Logger
  output is `/mnt/mmc/.q2/bt-pass.log`. To find: where 1.9.0 or 1.9.1 changed the AVRCP key path (Play/Pause's hold at 700 ms and
  its ringnav chain, the 1.9.0 shuffle hold, or `-O2 --icf=safe`).

**Notes, not findings:**
- The App Store's Apps tab has Plex, EQ Studio, Mixtape and Tailscale, plus Books, Videos and Groovebox (listed only). Soloify is
  the last Apps row (24th), after upstream's live list. Games has Six Track and Q2 Hero but no PICO-8: the list the device fetched
  today (`/mnt/mmc/.q2/sources.list`, 45 lines) has no PICO-8 line, so the store follows upstream's current list.
- An installed Subsonic's row sits after Podcasts and before Internet Radio, and goes on its removal. The store's "Spotify
  INSTALLED" row has no Streaming row of its own: Soloify's row stands for it on the M1.
- **USB storage's masks.** After USB storage's end the card mounts with `fmask=0022,dmask=0022` (folders 755), where boot's and the
  reinsert's mount has `fmask=0000,dmask=0000,allow_utime=0022` (777). exFAT takes the caller's umask: mdev runs with 0, and
  `usbmode_exit`'s `system()` from demo with 022. It is harmless for card apps (uid 1000 owns everything) and for root; only another
  uid loses write. A note for the fix plan (`q2mount` could pass `umask=0` or match boot), not a blocker.

**Settings touched and restored:** Screen Off 1min, set to Off for the pass and back to 1min; the boot target `q2pod` kept. Year Order
was flipped by a mis-tap and put back to Newest First. Theme Modern, Minimal, Modern again (the Modern preset turned Light Mode On;
set back to Off; Accent Cobalt unchanged). Scan Song Durations Off, On, Off. The card's theme file was added and removed. Subsonic was
installed and removed. Auto-standby Off, On (the user), Off; Standby Limit Off, 24 h (the user), Off. The local queue is now Ratings,
Top Rated (shuffled), paused, and Soloify is paused on Motivation.

**Next:** the findings go to `/plan`, then the large-items round.

## 117. The V0A0m pass fixes: V0A3m and V0A4m (Dec 6)

`fix/v0a0m-pass` from `staging` (`c63cae53`, §116): the fixes to §116's three findings (`.plan/v0a0m-pass-fixes.md`), the V0A3m
device check of the first two and the investigation of the third (`.plan/v0a3m-pass-findings.md`), the two fixes that check led to
(`.plan/v0a3m-pass-fixes.md`), and the V0A4m check of those (`.plan/v0a4m-check.md`). Eight commits, `237cdfa6` to `96b47be1`. Each fix
went in with its test and its docs as separate commits.

**The fixes.**
- **C, the headset's keys acted twice (`237cdfa6`, docs `a3e28448`).** V2.1 starts the same AVRCP key thread as the Q2's V1.36
  (`bt_thread_run`, `0x63858c`, on `/dev/input/event4`; V1.36's is `btinput_thread_run`), which posts each headset press as a toggle
  beside `headset.c`'s worker. `tools/m1plus.py` had `BT_INPUT` as `q2only` ("V2.1 has no btinput_thread_run"), which was wrong. It went
  unnoticed while the worker acted 100-250 ms after stock's toggle and set to a state that agreed; upstream `7ac48f80` (the worker wakes
  the UI loop at once) puts the worker first, so stock's toggle undid it: Pause did nothing, Play played a moment and stopped, and demo's
  `===pause===` and `===play===` came in pairs. `BT_INPUT` moves to V2.1's call sites (`jr $ra; move $v0,$zero`, as `DROP_CACHES`).
  `main_loop_init` stores the NULL and `main_loop`'s teardown (`0x637178`) tests it before destroying the thread, as a failed open's. The
  patch suite's `BT_INPUT` scenario runs on both models, and the QEMU boot harness checks that stock opens `event4` at startup and the
  build does not. `docs/internals.md`'s Stock options held names V2.1's address beside V1.36's.
- **B, the knob's press on Crossfade and Night Shift (`37885557`, docs `ec9f737e`).** The page `patch/crossfade.c` re-dresses is stock's
  Boot volume page, which ringnav doesn't navigate, so in Knob: Navigation the knob keeps the volume there and its press reached V2.1
  as the power key: a single press turned the screen off, and a double press's second woke it again (§116's B; `xfade_key`'s Centre never
  saw it). `xfade_knob_key` takes the press as the page's Centre, as Quick Settings' `quick_knob_key` does: a single press turns the
  switch (after `DOUBLE_CLICK_MS`), and a double press stays V2.1's power key, the screen off, which now stays off. Knob: Volume, the
  boot guard and Resume Songs' page (no switch) keep V2.1's key. The call sits beside `quick_knob_key` in `m1plus_nav_knob.inc`. The
  M1 suite (`test/m1plus/patch.py`) has a new check for it.
- **A, Soloify's first start after boot (`e675b9d9`, docs `2c01d701`).** See the cause below. `dac_take` in `patch/radio.c` passes 0 again
  as the third argument of V2.1's `set_outputchannel` under `#if M1PLUS`, as `a03b158f` had it; the Q2's call is unchanged. The M1 suite
  checks the 0 again, now on Spotify's start (the video case it sat in went with 1.9.0's video player), and it fails on the build before.
  `docs/m1plus.md`'s `dac_take` entry says it.
- **D, the headset's Next and Previous left Now Playing on the old song (`cbd76026`, docs `96b47be1`).** Found by the user at the V0A3m
  check (below). V2.1's Now Playing shows a new track only once `force_refreshflag` (`0xa05a63`) is set, and its lock window only once
  `screensaver_refresh` (`0xa05a60`) is; the skip keys' `next_quick_click` (`0x4ccf00`) and `prev_quick_click` (`0x4cccb0`) set both
  after the change. `media_key` calls `player_next_music` and `player_prev_music` directly, and since C's fix V2.1's own thread no longer
  posts the headset's keys through the skip keys' path, so nothing set them. `media_key`'s local Next and Previous now set both after the
  change (`skip_shown`, through `FORCE_REFRESH` and the new `SCREENSAVER_REFRESH`, as `ringnav_start_queue` does), both 0 on the Q2. The M1
  suite checks both flags after a headset Next and Previous on Now Playing, and fails on the build before.

**V0A3m: the check of C and B, and A's investigation.** Build `V0A3m` (`work/fix/v0a0m-pass`, head `ec9f737e`, `update.bin` sha256
`12a33d69…`, payload `9180c1ad…`; peek accepts the payload hash), flashed by the user. Logs and shots in `work/fix/v0a3m-pass/`; every
reboot was a shell `reboot` over `q2remote`, none a power-off.
- **C, headset (item 1):** by hand (the user), Play/Pause works as expected and Next and Previous skip once. Over `q2remote` the headset
  was no longer connected (Wi-Fi on, so Bluetooth off), so the fd check couldn't be made with it present; demo's fds are `event1`,
  `event2` and `event3` only, and its startup log (`demo-boot1.log`) opens only those three. That boot's dmesg had `Lenovo Legion Tab
  (AVRCP)` as input4 and `FIIO EH11 (AVRCP)` as input5. The demo log shows single `pause` or `play` per press; two `pause` and `play`
  pairs sit before a `next` load, which reads as the skip's own sequence. **FF/RW closed:** the user's headphones have no Fast Forward or
  Rewind buttons, so there is nothing to confirm and the fix stands.
- **B, Crossfade and Night Shift (item 2):** pass. The user: the knob's presses work as expected. Over `q2remote`, a double Centre with
  a 45 ms gap on the Night Shift page: `g_backlight_status` 0 after 3.5 s, one `h320qn01_power_off` (861.98 s) and no `power_on`, the
  switch still On after waking. On the Crossfade page: 0 after 3.5 s, one `power_off` (922.18 s), still Off after waking. A single Centre
  wasn't tried over `q2remote` (it would change the user's setting); the user's check covers it.
- **A, Soloify's first start (item 3):** failed in every variant, and the cause is in the firmware. As uid 1000, 3 of 3 failed (u1-u3):
  `aplay` RUNNING, `hw_ptr` stuck at 16 for 40 s, `write error: Input/output error` about 21 s after each open, the relay's restarts the
  same. As root, 3 of 3 failed (r1-r3): no `.soloify/q2app` exists to copy (Soloify's `run` deletes it on the M1, and `spotify.c` reads
  none), so each boot bind-mounted a test `aplay.sh` that pipes into a FIFO played by a root `aplay` with the same line; `aplay` Uid 0,
  same `hw_ptr` 16, same I/O error, same dmesg. A first try at running the whole relay as root from the shell was void and discarded.
  After local music on the same boot (L) it failed too: V2.1 powered the DAC off 30 s after the pause (`on[0]` at 96.7 s), before
  Soloify's Play at 159.9 s. Every failing start lacked `on[1]`, the FPGA load, `on[2]`, `dac_set_filter` and `dac_set_gain`; the pause
  and play that recovered u1 (184-185 s) had them all.
  **Cause:** `dac_take` called V2.1's `set_outputchannel` with V1.32's two arguments, so `$a2` was whatever the register held; on the
  output path V2.1 calls `mclSetDacPwr(a2 ? 100 : 1)` (`0x4d6fd4`), and only 1 powers the DAC on in full. The payload's disassembly
  (`dac_take` at `0xb9c34c` in `work/fix/v0a0m-pass/patch.elf`) sets `$a0` and `$a1` only. A start worked only when `$a2` happened to be
  0 (the pause and play) or the DAC was still on (within 30 s of local music). This is the dev 17 freeze's fix lost: `a03b158f` (Oct 21)
  had `#if M1PLUS` pass `(g_headset_output, 2, 0)` in `books.c`'s `dac_take`; upstream `535b6d10` (books out of the firmware, 1.9.0)
  moved `dac_take` to `radio.c` without the M1 branch, and the 1.9.0 sync (`6e498b97`) took it, which is why A first showed on V0A0m.
  Internet Radio, video and an `audio=1` game from an idle DAC go through the same `dac_take`. The suite lost its check in the suite
  merge `78c08c08`. Nothing in Soloify's repo and no `q2app` key or caps word is needed.
- **D, the headset's Next and Previous leave Now Playing on the old song** (the user, by hand; found here). Leaving Now Playing and
  coming back shows the right one. Not reproducible over `q2remote` (no Bluetooth while Wi-Fi is on): the device's own Next on Now
  Playing refreshes at once (Burning Heart 6 of 24 to Wild Child 7 of 24, `s27` to `s28`). The cause is from the code, not a run: the
  one above, same kind as 1.5.8's F2 (View Queue tap, fixed by `FORCE_REFRESH` in `playback.c:968`). It is new since item 1 removed
  V2.1's own thread, which had posted the headset's keys through `next_quick_click` (inferred from the code, not run).
- **Settings touched and restored:** Screen Off 1min, Off, 1min (`LIGHTTIME=3`). `config.ini` against `config-pre-V0A3m.ini` differs in
  `VOLUME` 21 to 20, `BTVOLUME` 44 to 38, `PLAYMODE` 2 to 0, `BTLINKMAC` (the FIIO EH11's) and `NIGHTSHIFT` 0 to 2 (Auto). All were so
  when the pass began; the user's own (the `PLAYMODE` 2 to 0 too), not reverted. `.soloify/aplay.sh` is unchanged (md5 `99fd85f4…`, the
  bind mount went with the reboot) and `.soloify/q2app` was never created. The probe scripts and their logs came off the card (copies
  in `work/fix/v0a3m-pass/card-*.log`). The local queue ended on Blue Skies 5 of 24, paused, and Soloify paused on Just a Little Walk on
  the Moon. The Night Shift switch and Crossfade were untouched; the boot target `q2pod` is kept.

**Not fixed.** USB storage's end remounts the card with `fmask=0022,dmask=0022` (the umask of demo's `system()`) where boot and a
reinsert use 0000. `Q2MOUNT_SH` is upstream's, shared with the Q2, so a change is an upstream one; it is harmless for card apps (uid 1000
owns everything), and §116 keeps the note. The `/tmp/q2-umount.log` named in §115 doesn't exist: Standby's log is
`/mnt/data/q2-card-busy`, written only when the umount fails.

**V0A4m: the check of A and D.** Build `V0A4m` (`work/fix/v0a3m-fixes`, head `96b47be1`, About "dev 4", `update.bin` sha256
`18405d1e…`; peek accepts the payload hash). Gates: all pass at `96b47be1` (`work/fix/v0a3m-fixes-gates.log`, from `work/gatetree` with
`--base 1.9.1`, 25 steps). `fndiff` against V0A3m (`work/fix/v0a3m-fixes-fndiff.txt`): 3 of 2202 functions changed, `dac_take` (A),
`media_key` (D; static `skip_shown` inlined) and `ringnav_about` (the version string only). The Q2's `update.tar` is byte-identical.
Staged over `q2remote` with the hash checked, config backed up as `/mnt/mmc/.q2/config-pre-V0A4m.ini` (md5 `d4caf2f8…`), and flashed by
the user. Logs and shots in `work/fix/v0a4m-check/`.
- **A, Soloify's first start: pass, 5 of 5 over `q2remote` (shell `reboot`) plus the user's power-off.** `aplay` ran as uid 1000 each
  time, with no `aplay` I/O error, no spot.log "output lost" and no `es9069q … -5` at a start.
  - u1 (Liked Songs, Motivation): `hw_ptr` 16 to 2,141,720 over about 52 s; `on[1]` 96.06 s, `on[2]` 97.08, filter and gain 97.18,
    `es9069q_startup` 97.96.
  - u2 and u3 (Now Playing's Play): 16 to 1,845,432 over 46 s and 16 to 1,907,320 over 46 s, each with `on[1]`, the FPGA, `on[2]`, filter
    and gain.
  - L (the V0A3m failing case): local Something Tragic played 71 to 82.6 s and paused, V2.1 powered the DAC off (`on[0]` at 112.6 s),
    Soloify's Play at 161 s: 201,856 to 1,833,048, with the full power-up from `on[1]` at 162.85 s.
  - Radio (fresh reboot, Internet Radio, Favourites, 102.7 KIIS FM, `q2video -r plughw:0,0` as root): 16 to 1,997,072 at 48 kHz, with
    `on[1]` 90.28 s, `on[2]` 91.30, filter and gain 91.41. Stopped with Play.
  - Power-off (the user, by hand): Soloify played and "seems correct"; dmesg `on[1]` 22.57 s, FPGA and `on[2]` 23.56, filter and gain
    23.67, `es9069q_startup` 24.49.
- **D, the headset's Next and Previous: pass** (the user, by hand, FIIO EH11). Next and Previous show the new track on Now Playing, and
  Play/Pause acts once per press.

**Notes, not findings:**
- **A race at a start.** On u2, u3 and L, `aplay` opened the PCM (`es9069q_startup`, `hw_params`) 0.5 to 0.9 s after `on[1]`, before the
  FPGA load finished; each time five `fpga_sound_i2c_write 0x0e/0x06/0x00/0x0f/0x05 err -5!` (i2c1 NOACK) came, then `fpga=ret[1]` and
  `on[2]`. Playback was unaffected and the user heard nothing wrong. It is a race between V2.1's DAC power-up and an app opening the PCM at
  once; u1, the radio and the power-off start had the startup after `on[2]`.
- **Boot-time `es9069q … -5` lines** (the probe at about 3.1 s, hciplayer's first open at about 6 s) appear in every boot, V0A3m's too:
  boot noise. On the power-off boot, a pause and replay within 30 s (the DAC still on, no new power-up) logged `es9069q … -5` at 38.8,
  41.8 and 53.9 s; the user heard it play correctly.

**Settings touched and restored (V0A4m):** Screen Off 1min, Off, 1min (`LIGHTTIME=3`), through the UI. `config.ini` against
`config-pre-V0A4m.ini` differs only in `BTVOLUME` 38 to 57, already so before the check (the user's headset use); left. The probe scripts
and mark files (`/mnt/mmc/.q2/v0a4m-*`) came off the card; Soloify's own spot.log and aplay.log are kept. The player is paused on local
Something Tragic (9 of 24 at 0:17), Soloify on Motivation. Boot target `q2pod` kept.

**Process note: the sync recipe has no step for a moved function's M1 branch.** `a03b158f`'s fix sat in an `#if M1PLUS` branch of
`books.c`'s `dac_take`, and upstream's 1.9.0 moved the function to `radio.c`, out of that file. The upstream-sync recipe has no step that
catches an `#if M1PLUS` branch in a file upstream deletes when it moves the function elsewhere, so the 1.9.0 sync took upstream's
`radio.c` and the M1's argument was gone. The skill itself was not changed.

**Next:** land `fix/v0a0m-pass` on `staging` (pushing is the user's call), then the large-items round (the settings restack, Cover Flow's
flick, the USB charging guard, the FLAC measurement) and 1.9.2 onward.

## 118. The large-items round: U16, U26, U36, U41 (Dec 6)

`ports/large` from `staging` (`64df557c`, §117; backup `refs/backup/pre-ports-large`): the plan's four items (`.plan/large-items.md`),
thirteen commits, `7c6b0f5a` to `7c1982e5`. Upstream is still 1.9.1 (`UPSTREAM_BASE`), and each item follows that tree. U7, the FLAC
measurement, has no commit: **CLOSED by the user's decision** (Dec 6), skipped entirely, with no measurement in the device pass. Nothing
is pushed; the branch is not merged to `staging`.

| Plan item | Commit | What it does |
|---|---|---|
| 1. U16a, page texts | `7c6b0f5a` | 34 V2.1 UI pages go through `english_ui` (`english=`, `english_in=` tables), each new text with `tr_text`; 59 texts `M1_ENGLISH` adds |
| 2. U16b, T9 keys | `6596dc4a` | the two T9 keyboards take 1.9.1's renames through `english_ui`'s `keys=` table (`M1_KEYS`): no key leads to the pinyin page |
| 3. U16c, labels | `8d075ef9` | `relabel(data, labels=)` over V2.1's `strings/en_US.bin` (`M1_LABELS`): Idle reads Power, `sset_prove` reads Certification |
| 4. U26a, Library & Folders | `354e5d06` | Playback follows upstream's `ringnav_audioset`; a Library & Folders row opens stock's page again with V2.1's two library rows; `draws_image` moves to `m1plus_nav_rows.c` |
| 5. U26b, Power | `b30bcd52` | a Power page by role, the builder in the new `m1plus_nav_power.c` (`navigation.c` shrinks by 11 lines); Battery History in view |
| 6. U26c, Controls | `2d469081` | System's Controls row opens Display's Controls page; Smart Awake on Display's main page |
| 7. U26d, System order | `6ea3a381` | `m1plus_nav_sysset.c` walks upstream's `sysset_order` |
| 7+. Display order (extra) | `5a9c386f` | Display's main page follows upstream's `main_order` |
| 8. U36 probes | none | P1 to P5 over `q2remote` on V0A4m (below); decision PORT |
| 12. U41a, flick | `941ff2df` | the M1 takes `coverflow.c`'s touch block for the covers: drag, flick, rubber band, catch, taps |
| 13. U41b, scrub | `49b8aa56` | `coverflow_position_press` and `coverflow_position_touch` on the M1: 1.9.0's position bar scrub |
| 9. U36b, charge switch | `1bb277f9` | V2.1's `toolsSetChargeSwitch` hooked to a sysfs write; the model seam `charge_set` and `charge_off` |
| 10. U36c, guard | `fcae81cd` | `usb_charge.c`'s guard drives the M1's switch; four hooks; S12 and Rockbox's hand-back |
| 11. U36d, row | `7c1982e5` | USB DAC Charging on Power |

U41 ran before U36 because it is independent and the probes waited for the user, so the commit order is 1 to 7, 7+, 12, 13, 9, 10, 11.

**U16, English for V2.1's Chinese UI text (1.4.5).**
- **Page texts (1):** every V2.1 UI page with Chinese text but the T9 keyboards goes through `english_ui` after its iPod rewrite, 34 pages.
  `M1_ENGLISH` adds the 59 texts `build.py`'s tables lack (and Screen Off's `常亮` per page), in V2.1's own `en_US.bin` words for the row
  (upstream's `LABELS` rename where the key is the Q2's too), else plain English. `english_ui` takes the tables as arguments and defaults to
  `build.py`'s, so the Q2 build is unchanged.
- **T9 keys (2):** 中 (`page:chinese`) is the case toggle, ABC on lower case and on the number and symbol pages, abc on the capitals;
  英 reads abc; 《》 types «» on both keyboards; the pinyin page's ， and 。？！ keys type `,` and `.?!`. `english_ui` takes the key
  renames as a table (`KEYS`, the Q2's as before), the M1 passes `M1_KEYS`. 1.9.2's `language_keyboard` looks up the page named
  "panel"; V2.1's is `kb_t9cn`, so an M1 lookup is needed at the sync that reaches it. V2.1's own `t9_layout` waits for the release with
  upstream's (post-1.9.9). The user's check of upstream's language-pack work (Dec 6): 1.9.2 to 1.9.9 leave `english_ui` and `LABELS`
  unchanged, so U16 is not replaced by a later sync.
- **Labels (3):** `relabel` takes the table as an argument (default `LABELS`). `M1_LABELS` holds the 21 upstream rows whose key and old
  value V2.1 shares, then V2.1's own keys: `sset_powermanager` Idle reads Power (the Q2's `system_powermanager` rename), `sset_prove`
  reads Certification (a System row, as it sits before About), `hifimusic` and `home_sony` read HiFi Music and Sony Select, and
  `screenlock_info2` and `wifits_info2` lose their full-width commas. Only the language names keep their own scripts.
  Items 4, 6, 7 and 7+ add the labels of their pages in upstream's words.

**U26, the settings restack (1.6.4), by role, in upstream's pages (the user, Dec 1 and Dec 6).**
- **Library & Folders (4):** V2.1's rebuild on each return to the front means the foreground handler's ctx carries the page kind (the
  window, low bit set on Library & Folders), not `playset_sub`. V2.1's own Folder Album Cover row stands in for the Q2's `POD_FOLDERCOVER`;
  V2.1's row click reads the row's name, its `playsetMenu` index, so the rows kept keep their clicks.
- **Power (5):** V2.1's Idle page, whose System row reads Power. Rows in the order Standby Limit, Charge Limit, USB DAC Charging (item 11),
  In-Vehicle Mode, Battery History, and Boot to (with Rockbox on the card) as the sixth, below the five visible rows; then V2.1's Auto-standby,
  Auto-shutdown, minutes and note. The rows are iconless as V2.1's. In-Vehicle Mode is `pod_click`'s `POD_CARMODE` over V2.1's `car_mode`,
  labelled with `sset_carmode` (`STR_CARMODE`); `g_carmode_state` now aliases `carmode_startflag`, which V2.1's own row zeroes as the
  Q2's does, so this fixes V09Dm's finding C (Battery History below the visible area). System loses Boot to and hides V2.1's In-Vehicle row.
  The suite's NOT PORTED count falls from 116 to 95 at this item and to 93 with item 13.
- **Controls (6):** System gets a Controls row after Display that opens Display's Controls page (`display_open`, `DISPLAY_CONTROLS`): the
  knob's two rows first, in upstream's wheel slot, then Hold Return, Buttons Lock (V2.1's `keylock_page`, labelled with `system_keylock`) and
  Double Tap to Turn On in Wake's place. Double Tap is a payload switch over `doublewake_flag` that saves SYSSET DOUBLEWAKE as V2.1's System row does
  (`on_syssetback_onclick`'s case 7); `into_standby` applies it; its icon and label are the row's, which `get_systemset_showinfo` names by
  the GPIO. V2.1's Buttons lock and Double Tap rows on System are hidden. Smart Awake goes to Display's main page before Night Shift, and
  Shortcut to Appearance after Home.
- **System order (7):** `m1plus_nav_sysset.c` walks `sysset_order`, each id's V2.1 row by its icon, then V2.1's extras by the id they follow:
  Screen Rotation and Theme after Language, Format card after Reset, a row no role names (`sset_prove`) just before About. English's visible
  order: Wireless, Network, Display, Controls, Power, Date & Time, Screen Rotation, Theme, Update, Reset, Format card, About. `M1_LABELS`
  stands at 38 rows after this item.
- **Display order (7+):** Display's main page follows `main_order`: Brightness, Screen Off, Smart Awake, Night Shift, Lock screen, then V2.1's
  Atmosphere Lamp, Appearance and Cover Flow. `boot.py`'s `lockscreen` step taps row 4, where Lock screen now is.
- **Test taps:** `boot.py` and `sheets.py` reach Controls from System (item 6), tap Lock screen at row 4 (item 7+), and rest 100 ms between
  Cover Flow's drag steps (item 12).

**U41, Cover Flow's flick and scrub (1.5.7, 1.9.0).**
- **Flick (12):** the M1 takes `coverflow.c`'s touch block for the covers in place of `slide_swipe` (the photo viewer keeps it): the press on
  the covers' view, moves, release and abort on the page; a drag at `CF_DRAG_PX` an album (100 on the M1, the `CF_STRIDE`; the Q2's is 90);
  the release gliding on at the finger's speed (event stamps, a 100 ms window, `CF_VMAX`, `CF_GLIDE_MAX`); iOS's rubber band past an artist's ends and
  its inverse on a catch; taps by `coverflow_hit` on the frame; a vertical move left to stock; `coverflow_lost_touch` at a key. `stride_of` stays
  the M1's (`slide_menu`'s height), and the back button's corner is excluded from the press. `EASE_CUBIC_OUT` (5) is pinned against V2.1's
  `easing_get` table. The other tunables are upstream's until the device says otherwise.
- **Scrub (13):** the covers' touch asks `coverflow_position_press` after the back button's corner, and the page's moves and release go to
  `coverflow_position_touch`, as on the Q2. The bar's footer, under the last caption, is far from the back button's corner and from
  Quick Settings' pull. The suite's "over the captions" press sits at the last caption's foot (the M1's portrait footer is taller than 40 px).
  The unported doc's row 78 (Coverflow position scrub) is no longer NOT PORTED.

**U36, the USB charging guard (1.8.0, 1.8.4).**
- **Probes (Dec 6, V0A4m, `q2remote`, with the user's OK for P5).** The PMIC is an **AXP2101**
  (`/sys/devices/platform/i2c@0/i2c-6/6-0034/axp2101-power-supply.0`) with supplies `ac`, `battery` and `usb`. `battery/charger` is
  read-write and reads `1` for charge; `0` sets AXP register **0x62** (charge current) **0x10 to 0x00** (and 0xa1 0x58 to 0) within 6 s, `1` restores
  0x62 = 0x10; register 0x18's charge enable bit does not change. Registers read through `/sys/class/axp/axp_reg`. The battery was at
  100% (Full), so `status` could not show the stop and the register did. A host linked as a USB Audio source: ac=1, usb=1,
  `status` Charging (config.ini `DAC_CHARGE=1`), `USBMODE=1`, and `/sys/class/udc/13500000.otg/state` = `configured`: that is the host signal. The AXP
  can't tell a wall charger from a host (ac=1, usb=1 on both). No cable: ac and usb 0, Discharging, register 0 = 0x18. Persistence of
  0x62 across power-off was not tested. Decision: PORT.
- **Charge switch (9):** V2.1's `toolsSetChargeSwitch` (`0x5ec2c8`) echoes 1 or 0 to the attribute through `system()`; it is hooked and
  writes the file with `open` and `write`, for V2.1's four callers and Charge Limit's alike, and records the state so `usb_charge_held`
  reads a hold as not charging. `usb_charge.c` gains `charge_set` and `charge_off`: GPIO PE22 on the Q2 (unchanged code), the attribute on the M1. The
  DAC charging key is `DAC_CHARGE_SECTION`/`DAC_CHARGE_KEY` (PLAYSET USBDAC_CHARGE on the Q2, PLAYSET DAC_CHARGE on the M1). The build
  test pins the switch's body and format string, its four callers and arguments, `usbdac_chargeflag` and `config_init`'s `DAC_CHARGE` read.
- **Guard (10):** the hook target becomes `ringnav_usb_charge` (item 9's `ringnav_charge_switch` goes), and `config_init` (`0x4e5030`),
  `usb_detect` (`0x4d6f30`, PD17) and `check_usb_status` (`0x4ce1e8`) are hooked to `ringnav_usb_config`, `ringnav_usb_detect` and
  `ringnav_usb_status`. Charging is held while `config_init` reads `DAC_CHARGE`, and nothing charges while `check_otg_status` powers a
  USB device: its last ID reading of PD18, `OTG_LAST_ID` (`0x97c920`), is 0 then, the M1's twin of `g_last_otgid`. Each `usb_detect` and
  `check_usb_status` poll reads the sysfs attribute back. The host signal is `/sys/class/udc/13500000.otg/state` = `configured`.
  `S12usbcharge` is inline in `tools/m1plus.py`: it writes 0 to the charger before demo starts. The M1's `S90play` writes 1 to the
  charger for Rockbox, where the Q2 drives PE22 (on the M1, PE22 is the OTG pin). `M1PLUS_PORTS` drops four rows (`check_usb_status`,
  `switch_charge_enable`, `config_init`, `usb_detect`) and the S12 line of its ruled-out comments.
  - **Finding at this item.** Item 9 had read stock V2.1 as never writing the switch to 0. In fact `usbmode_page_init` calls
    `toolsSetChargeSwitch(usbdac_chargeflag == 1)` (`0x545ff8` is the switch(0) call), so a factory M1 with its shipped `DAC_CHARGE=0` stops
    charging from a DAC host, like V1.36; the probed device had `DAC_CHARGE=1`. The user, told this, kept USB DAC
    Charging default On on the M1: `dac_default` turns it On once (`DAC_CHARGE_DEFAULT` 1 in `m1plus_offsets.inc`, where the Q2's is 0;
    the once-mark is Q2POD `DACCHARGEOWN` 2 in `usb_charge.c`), then it is the user's choice, and a reset runs it again.
- **Row (11):** `usb_charge_row` after Charge Limit: Off, On and Never, saved as PLAYSET `DAC_CHARGE` (V2.1's DAC dialog's key) and Q2POD
  `DACCHARGENEVER`. A click drives the switch through the guard at once; Charge Limit's hold still wins. The row has no icon (`ICON_CHARGE` 0 on
  the M1; shared `usb_charge.c` uses the macro, and the Q2's output is unchanged). Battery History stays the fifth row, Boot to the sixth.

**Builds and the Q2.**
- **Q2 unchanged:** the Q2's `update_sha256` is `c8b1e0bdd668a8a70f8f16c38399af36b91e3ce613faaeb0be75b33b4343c53d` through every item.
- **Dev build:** `V0A5m`, `work/ports/large`, `update_sha256` `34cd66b777c6af655f16b313050d44cf3c8ab07e4e981fdc89216374ad2e03d8`.
  `fndiff` against V0A4m (`work/ports/large-fndiff.txt`): 25 changed, 9 added, 2 removed of 2209 functions.
- **Gates:** all passed on V0A5m (`work/ports/large`, from `7c1982e5`). The first run (`work/ports/large-gates.out`) failed at boot: `home_carousel` tapped Appearance's row 3, now Shortcut, since Home is row 2 after the restack; the test fix `fcea1991` and a rerun `--from boot` (`work/ports/large-gates2.out`) passed the rest. q2compare: the Q2 `update.tar` is byte-identical to 1.9.1's build.
- **Port report:** `test/m1plus/ports.py` is clean (exit 0): 872 names classified, 13 hooks, 5 sites, 8 functions and 31 names unported.

**Device pass: pending.** Screen Off to Off first through the UI (restore after); the user flashes the dev build.
- **U16:** Playback's Play Mode, the EQ presets dialog, the Buttons Lock page, the Power page, the USB screen ("USB Connected"), the Wi-Fi
  transfer page, the DAC charge dialog, the HiFi store pages (tabs, purchase and sign-in), "Options", the Search keyboard (T9: abc/ABC toggle,
  no pinyin, `,` and `.?!` and `«»` type as ASCII), About's Certification; no Chinese anywhere in English.
- **U26:** System's order by tap and by knob; Controls (Hold Return, the knob rows, Buttons Lock opens, Double Tap toggles and works dark);
  Display's main page has Smart Awake and its order; Playback's Library & Folders (rows, Folder Root, Folder skip) after returning from EQ or Default
  Volume (V2.1's rebuild); Power shows Battery History without scrolling (V09Dm C), In-Vehicle toggles and resumes in a car-mode cable test if
  possible, Boot to with Rockbox on the card; Boot to is reachable by scrolling.
- **U41:** a slow drag follows; flicks of growing speed glide one, several and many covers; the rubber band at an artist's ends; catch a glide;
  tap a side cover and the centre; long-press on the centre's menu; the knob during a glide; the position bar's scrub; its feel against V0A4m
  (the user).
- **U36, charging:**
  - a wall charger charges;
  - a DAC host with Off stops charging after the link, and with On charges;
  - Never holds from plug-in;
  - USB Storage charges under Never;
  - a USB device in OTG blocks charging, and charging returns after its removal;
  - Rockbox charges;
  - the row shows On after the one-time default;
  - cycling the row changes `battery/charger` at once;
  - V2.1's DAC dialog's switch turned off while Power is open shows Off when Power returns;
  - Charge Limit's hold sets `battery/charger` to 0 and AXP register 0x62 to 0x00;
  - boot time to the first charge with a cable in (S12's hold).
- **Risks:** the AXP keeps register 0x62 while off, so a power-off with the switch at 0 (Never, Off with a host, a Charge Limit hold) may stop
  powered-off charging until the next boot; the fix would be writing 1 at power-off, outside this round. Time S12's boot hold with a cable in.

**Next:** the device pass (§119), then a merge to `staging` (pushing is the user's call).

## 119. Device pass: V0A5m (the large-items round) (Dec 7)

§118's device-pass list on `V0A5m` (`work/ports/large`, About "1.9.1 dev 5", `update.bin` sha256 `2adff18a…`), flashed by the
user. Over `q2remote` with Screen Off at Off, then by the user's hands for cables, Rockbox, power-off and feel. Shots are in
`work/ports/large-pass/`; findings in `.plan/v0a5m-pass-findings.md`. Five findings (A-E); none in charging.

**U36, charging.**
- **Pass:** the one-time default On (`DACCHARGEOWN=2`, `DAC_CHARGE=1`, `battery/charger` 1 after the flash). The row cycles On, Never,
  Off, On, writing `battery/charger` at once: 0 under Never with a cable in, 1 under Off with no host and under On. Charge Limit on
  writes 0 and AXP register 0x62 reads 0x00; off writes 1 and 0x62 reads 0x10. After a reboot with a cable in, S12's hold was over
  when q2remote first answered (16 s uptime). By hand (user): a USB Audio host with Off, On and Never, USB Storage under Never,
  a USB device in OTG, Rockbox, and charging while powered off after a power-off with the switch at 0.
- **Not reached:** V2.1's DAC dialog's switch turned off while Power is open.

**U26, the restack.**
- **Pass:** System (Wireless, Network, Display, Controls, Power, Date & Time, Screen Rotation, Theme, System Update, Reset Settings,
  Formatting Card, About), Display (Smart Awake on its main page, Appearance and Cover Flow last), Controls (Knob, Knob Up, Hold
  Return, Buttons Lock, Double Tap: toggles `DOUBLEWAKE`, and wakes the dark screen by hand), Power's standby page (Standby Limit,
  Charge Limit, USB DAC Charging, In-Vehicle Mode, Battery History in view; V09Dm finding C closed), Boot to by the knob, Library &
  Folders after EQ's return (Folder Skip toggles `JUMPFOLDER`). In-Vehicle and Boot to Rockbox by hand.
- **Fail:** Double Tap's label is V2.1's "Tap the Screen to", cut by its switch, as is "Folder Album Cover" (finding A). Power's
  standby page doesn't scroll by touch; the knob reaches its end (finding B).

**U16, English.**
- **Pass:** Play Mode, the EQ presets, Buttons Lock, the Streaming list, the search keyboard (ABC and abc, «», a typed `,`, no
  pinyin page). Certification is listed only with language 3, so it isn't shown in English.
- **Fail:** Wi-Fi File Transfer's line and title are clipped (finding C). The HiFi Music sign-in page is mostly Chinese (finding D).

**U41, Cover Flow.**
- **Pass:** a slow drag moves one cover, faster flicks glide several and many; a side tap, the centre tap, the long-press menu, the
  knob during a glide and a catch. The rubber band, the scrub (Minimal, Modern) and the feel by hand.
- **Fail:** the long-press menu's OK also opens the album's track list (finding E).

Settings restored: Screen Off 1 min, Double Tap Off (Standby Limit 8 h is the user's own change).

## 120. The V0A5m pass's fixes (Dec 7)

Findings A-E of §119 (`.plan/v0a5m-pass-findings.md`), one commit each on `fix/v0a5m-pass` from 45ac0c9f; plan in
`.plan/v0a5m-pass-fixes.md`. The Q2's `update_sha256` stays `c8b1e0bd…` through every fix.

| Finding | Commit | What it does |
|---|---|---|
| A switch labels | 787a9cb4 | M1_LABELS names V2.1's two Double Tap rows "Double Tap Wake" and "Tap to Wake" (either GPIO's); `stock_toggle_label` (m1plus_nav_rows.c) ends V2.1's switch rows' labels 8 px before the switch, as `list_toggle` does, resting on their start (only_focus) |
| B Power's touch scroll | 96f90b88 | the standby slide's list reaches the slide's foot (434) instead of five whole rows (`ipod.settings_page`'s `bottom`, M1 only) |
| C Wi-Fi File Transfer | a0ed408b | `wifits_info1` reads upstream's "Open this address in a browser:", `wifits_info2` a shorter note (M1_LABELS, M1_ENGLISH); the page's title loses its `length='17'` and the line scrolls (M1_PAGES) |
| D HiFi sign-in | a0b1a941 | `HIFI_ACCOUNT` swaps V2.1's code literals 用户登录 and 注册 for "Account" and "Sign Up" in place; the page's `tips` read Username and Password with `tr_tips` |
| E Cover Flow's menu | 886994a8 | `lp_fire` calls upstream's `coverflow_lost_touch()` after its abort |

- **A.** The Double Tap row was 149 px beside its switch. "Double Tap to Turn On" (about 185 px) doesn't fit, so the row reads
  "Double Tap Wake" (about 144 px). V2.1's playset builder (0x4a0578) lays its switch rows' labels 190 wide at x 60, and Folder Album
  Cover's (id 15) 220, under its 57 px switch at x 251. Folder Album Cover (about 161 px) now rests cut before its switch and reads
  whole when its row is selected and the marquee scrolls it.
- **B.** Touch was never blocked. The list stopped at screen y 398, and the pass's drags started at y 420, on the bare slide below
  it. The 6th row (Boot to) now shows all but 6 px above the dots.
- **C.** V2.1 sets the page's line and note at run time from en_US.bin (`wifits_info1`, `wifits_info2`), not from the page's text,
  so item 1's M1_ENGLISH entries never reached the screen; the title was cut at 17 characters. Seven other V2.1 pages keep a
  `length='17'` title: kbaddnet_dialog, equalizer, atmosphereled, prove, screensaver, specfolder and system_page.
- **D.** `dialog_userlogin_page_init` (0x49b334) and `dialog_userlogout_page_init` (0x49b7f0) set the title and the button with
  `widget_set_text_utf8` from rodata (0x746e84, 0x746e8c), so no language key reaches them; the account page's title reads Account
  too. `hifi/serach_page.bin` and `hifi/search_result_page.bin` carry a Chinese `tips` (搜索音乐、专辑、艺术家) left as it is.
- **E.** `lp_fire`'s EVT_POINTER_ABORT goes through `widget_dispatch_event_to_target_recursive` (0x66e08c), which reaches only the
  window's grab and target chain, not the page's own handler, where Cover Flow's touch (item 12) takes its release and abort. So the
  touch stayed down and the next release on the page was a tap on the centre cover. `coverflow_lost_touch()` ends it; with no touch
  on the covers it does nothing. On the Q2 the hold is Play/Pause and isn't taken with a finger down.

Dev build: `work/ports/large2` = `V0A8m` (About "1.9.1 dev 6"), `update.bin` sha256 `498739bd…`, rebuilt by the gates' build step
(the first build there, `V0A7m` `c288cd68…`, was replaced). fndiff against V0A5m
(`work/ports/large2-fndiff.txt`): 3 changed (`audioset_rows`, `lp_fire`, `ringnav_about`), 0 added, 0 removed of 2209 functions.

Gates: all passed on `V0A8m` (`work/ports/large2`) from 886994a8, run from `work/gatetree` (`work/ports/large2-gates.out`).

Device pass: §121. Checks: Controls' row reads "Double Tap Wake" or "Tap to Wake" whole, Folder Album Cover whole when selected;
a drag from low on Power's standby page scrolls to Boot to, Auto-standby and Auto-shutdown, and the 6th row looks right above the
dots; Wi-Fi File Transfer's title, line and three-line note whole; HiFi Music's sign-in page reads Account, Sign Up, Username,
Password and Sign In, the account page's title Account; in Cover Flow, after a long press, lifting, the menu's OK and a row (Play
Next) open no album, and a centre tap still opens it. Also: §119's unreached DAC dialog switch, the seven `length='17'` titles,
and HiFi Music's search tips.

**Next:** §121.

## 121. Device pass: V0A8m (the V0A5m pass's fixes) (Dec 7)

§120's checks on `V0A8m` (`work/ports/large2`, About "1.9.1 dev 6", `update.bin` sha256 `498739bd…`), flashed by the user. Over
`q2remote` with Screen Off at Off. Shots and notes are in `work/ports/large2-pass/`; findings in `.plan/v0a8m-pass-findings.md`.
All five fixes pass; four small findings (A2, D2, F, G) are left for later.

- **Pass:** A, Controls' row reads "Tap to Wake" whole; Enlarged Album Art's label scrolls when its row is selected. B, a drag
  from y 420 on Power's standby page scrolls to Boot to, Auto-standby and Auto-shutdown, and Boot to sits clear of the dots. C, Wi-Fi
  File Transfer's title, line, address and three-line note are whole. D, the sign-in page reads Account, Sign Up, Username, Password
  and Sign In. E, after a long press on Cover Flow's centre cover, lifting, the menu's OK and a row (Rate Album) open no album; a
  tap outside the rating closes it in Cover Flow; a centre tap opens the track list. Atmosphere Lamp's and Lock Screen's titles fit.
- **Findings (later):** A2, Folder Album Cover rests cut and doesn't scroll when the knob selects it. D2, "Sign Up" runs into the
  title bar's playing icon. F, the standby page's V2.1 note, now in view, reads "After 5 minute of idle,device will go i / nto
  standby mode."; Auto-standby and Auto-shutdown sit 2 px left of the rows above. G, Previous on Cover Flow's rating closes it and
  leaves Cover Flow.
- **Not reached:** V2.1's DAC dialog's switch turned off while Power is open (a USB host); the account page's title and HiFi Music's
  search tips (a login); the `length='17'` titles of equalizer (the EQ row opens Q2 Pod's EQ), prove (not listed in English),
  system_page, kbaddnet_dialog and specfolder (its run-time title, likely "Scan specified folders", 22 characters, would be cut).

Settings restored: Screen Off 1 min; `config.ini` byte for byte as before the flash.

**Next:** merged to `staging`; the findings wait for a later round.

## 122. Merge step: sync to 1.9.2 (Dec 7)

`sync/1.9.2` from `staging` at `2f9a19fc` (§121 landed; backup `refs/backup/pre-sync-1.9.2`): upstream 1.9.2 over 1.9.1, 68
commits, drift surface 1,921, the third step of release B's sync to 1.9.7. It is not structural: `patch/link.ld` is unchanged, so
the step needs no flash of its own.

**The merge** `90a62942` (`Merge tag '1.9.2'`) had 9 conflict hunks in 8 files; the rest merged by themselves. Every resolution is
in the merge message:

| File | Resolution |
|---|---|
| `README.md` | ours |
| `tools/build.py` | `VERSION` 1.9.2 beside `Q2_TAR_SHA`; `english_ui` keeps the M1's `english`, `english_in` and `keys` arguments under upstream's new docstring (`327ed1b4`, the T9 EN key a case key) |
| `patch/crossfade.c` | upstream's `page_values(xf.was)` (`68ff9ca7`: a slider page saves once, as it closes), then the switch's row hidden through `SW_ROW`, as the M1 had |
| `patch/netupdate.c` | upstream's `spot_kill("", "")` (`7d1a50e4`) under the M1's `IS_SPOT(i)` |
| `patch/peq.h` | upstream's `SPOT_KILL_REST` (`7d1a50e4`: the pid read in C, `spot_kill`) in the M1's `#if M1PLUS` / `#else`; the M1's `killall` still names `q2-soloify` |
| `patch/peq_ui.c` | upstream's `NAME` row (`481abc44`: a preset file's long name scrolls) with `UI_W`, `STYLE_SCRLABEL_WHITE20L` and `STYLE_LABEL_WHITE20L` |
| `patch/navigation.c` | the USB page's poll takes upstream's `usb_cover` (`19d69d08`: Minimal's USB Storage says to eject first); the cover's style is `STYLE_SCRLABEL_WHITE24C`, the M1's name for the style the poll's label used |
| `test/fw/test_nav_playing.py` | upstream's `Files` import beside `m1_only` |

`unifdef -DM1PLUS=0` of each `patch/*` file the merge touched, against 1.9.2's, leaves the same seam lines as sync's base against
1.9.1's, with the `peq_ui.c` `NAME` row's two (`UI_W`, `STYLE_SCRLABEL_WHITE20L`) added.

**Commits** on `sync/1.9.2`:
- `4d526fc0`: 1.9.2's ffmpeg watchdog (`22bb40b7`) adds `FF_WAIT_MS`, `FF_GRACE_MS`, `PH_FF_WAIT_MS` and `UI_FF_WAIT_MS` to
  `offsets.inc`; `m1plus_offsets.inc` copies them. `m1plus_player_cover`, the M1's stand-in for `coverflow_player_cover`, gives
  `beside_art` and `ff_thumb` the same `FF_WAIT_MS` budget. `confirm_over` takes whether its prompt is the tray (`6d213db6`): the
  M1's playlist delete passes 1.
- `5a66e9a3`: the port report's `CALL_SITES['q2']` takes 1.9.2's `NP_TICK` site (`0x53d840`); V2.1's twin is the player timer at
  `0x53cf48`. `ringnav_np_tick` stays unreached on the M1.
- `1b216d55`: `q2only.py 1.9.2 --base 1.9.1` lists 45 lines; two are followed: the card logo's flash copy goes only when the card's
  file is ENOENT on a mounted card (`3fb405fd`), and `id3_gain` reads a TXXX frame's text only after `id3_txxx` wrote it
  (`2e730eb9`). The other 43 are ruled out.
- `68a22b6b`: 1.9.2 (`69597214`) makes every audited list carry over at its ends but those marked `MORE`, and `RING` is gone. V2.1's
  Tidal and HiFi Music lists of results, collections and albums, and its online search, are `MORE`, as upstream's Tidal and Baidu
  lists: which of them fetch at the end isn't pinned, and stopping is what they did. The M1's other pages carry over.
- `4f5968e3`: `language_keyboard` (`327ed1b4`) looks up the T9 keyboard's pages by the Q2's name `panel`; V2.1's is `kb_t9cn`.
  `VIEW_KB_PAGES` is each model's value.
- `22a4a430`: the hold menu's Play Next and Add to Queue blink (`8266d049`) finds its list through `SORTSELECT_VIEW`
  (`scrollview_sortselect` on V2.1; the Q2's value is unchanged), so the M1 lights the chosen row.
- `a0329648`: 1.9.2's `LABELS` give four stock prompts their space (`a091062c`); V2.1's `en_US.bin` has `msg_lowarn` and
  `msg_actionnotsupport`, so `M1_LABELS` takes both (41 rows to 43), and has neither `msg_noheadset` nor `msg_no_storage`. The
  Sleep Timer's `g_sleepflag` and `g_sleep_time`, and `NP_TICK`'s three flags, stay zero stubs.
- `166f6c9a`: the five NOT PORTED rows below.
- `6d79d596`: the suite is merged (`build.py`'s T9 case key, `playback.py`'s snapshot wait, `patch.py`, `q2emu.py` and eight scenario
  files). Hand hunks: `blink_out` and `columns` move to module level; `CoverflowMachine.open` picks Cover Flow's row by its image; the
  Rockbox row's shell takes `spot_kill`'s form with the M1's `KILLALL`; the Shortcut reads Favourites (`8228c45a`); `settings_page`
  has `config.ini`, so the M1's Crossfade, Resume Songs and Night Shift cases save once, at the close (`68ff9ca7`); the App Store
  lists Languages (`6213c071`) before Soloify, now row 19, and checks `q2-langs`' release; Simple EQ's `ui.from_simple` is at +88
  after 1.9.2's `ui.channel`; the Q2 Display page's Hi-Res rows and `flat_pages`' Delete verb have no M1 counterpart, and five
  Classic gap entries are rekeyed to their 1.9.2 text. `patch.py` on V0ADm: 2441 scenarios pass, 93 not ported, 197 Classic gaps.
- `be587773`: 1.9.2's Return hold opens Now Playing only with a song loaded (`d87396b0`, `queue_loaded`). The merge had put the M1's
  `media_owner` dispatch, which opens Spotify's and Internet Radio's own pages, under that test, so with a paused Spotify session
  and no local song the hold opened nothing. The dispatch is its own `#if M1PLUS` branch before it.
- `49171648`: `boot.py` follows 1.9.2's Home (`d87396b0`): no Now Playing row until a song is loaded, so the rows under it move up
  one (`home_y` takes `loaded=`); `HOME_END` counts six rows, `HOME_END_LOADED` seven; the Library and Appearance open at their tops,
  as every fixed menu does; the Soloify paused walk loads a song in its first `to_page` and finds Streaming on the loaded Home.

**Try runs.** The solo gate first failed ("the browser with local playing: the bar shows play, not pause"): `boot.py`'s Soloify
paused walk tapped Home's rows as 1.9.1 laid them out. The test was followed (`49171648`), not the firmware.

**Checks.**
- `q2only.py`: 45 lines; two followed (`3fb405fd`, `2e730eb9`), 43 ruled out.
- `.scratch` is `0xbf0000`–`0xc1f764`: 194,404 B of state (194,196 B at 1.9.1), 100,508 B under `0xc38000` (`SCRATCH_MAX` + 32 KB;
  100,716 B at 1.9.1). The payload (`patch_bytes` 835,448; 821,320 at 1.9.1) has 147,592 B of room under `SCRATCH` (161,720 B).

**Not ported** (rows in `m1plus-unported.md`): Now Playing's update resting while the screen is off (`0cf5606d`, `NP_TICK`); Power's
Sleep Timer row showing the time left (`3b0512b4`, `sleep_row.c`); Hide Hi-Res (`97d72c37`); a confirm's second button naming what
it does (`6d213db6`, `confirm_verb`); a volume change saved once it settles (`c3e00665`, `volume_save_flush`).

**Gates:** all pass in one run (q2compare build audit patch boot menu media np solo bar playback m4b id3 faults seam natural wait ao
resample headset ldac bluealsa ports unit fw) on the build `work/sync/1.9.2` (`--dev` **V0AGm**) at `49171648`, run from
`work/gatetree`. Logs and times: `work/sync/1.9.2-gates/` (`summary.txt`).

**fndiff** against V0A8m (`work/ports/large2`): `work/sync/1.9.2-fndiff.txt`, 413 changed, 33 added, 3 removed of 2,239 functions.
Added: `language_keyboard` (`language.o`), `spot_kill` and `pid_of`, `confirm_over`, `volume_save_flush`, `ringnav_np_tick`,
`usb_cover`, the queue menu's blink (`qm_*`, 6), `page_values` and `xfade_save` in `crossfade.c`, and `coverflow.c`'s `ff_reap`,
`queue_loaded` and `thumb_within`. Removed: `set_value` (`crossfade.c`), `library_apps_show` (`home.o`) and `rate_io` (`ratings.o`).

**For the device pass** (the user's: V0AGm, no structural change):
- Home shows no Now Playing row until a song is loaded, and the rows move; the Library and Appearance (fixed menus) open at their tops.
- The Return hold with nothing loaded opens nothing; with a paused Spotify or Soloify session, or the radio, it opens that page.
- Lists carry over at their ends, except V2.1's Tidal and HiFi Music online lists and search.
- The T9 keyboard's case key.
- The hold menu's Play Next and Add to Queue blink lights the chosen row.
- Slider pages (Crossfade, Resume Songs, Night Shift) save once, on close.
- A PEQ preset's long name scrolls.
- Minimal's USB Storage page says to eject first.
- Soloify and Spotify stop (`spot_kill`) from the App Store and the net update.
- The card's logo is copied to flash only when the card's file is missing.
- ReplayGain reads TXXX frames.
- Cover Flow and the player cover's thumbnails stay under the ffmpeg budget (no hang on a bad file).
- The `msg_lowarn` and `msg_actionnotsupport` prompts' text fits.
- The App Store lists Languages before Soloify.

**Next:** land on `staging`; then the user's flash and device pass.

## 123. Merge step: sync to 1.9.4 (Dec 7)

`sync/1.9.4` from `staging` at `137ba36e` (§122 landed; backup `refs/backup/pre-sync-1.9.4`): upstream 1.9.4 over 1.9.2, 207 commits,
drift surface 2,404 (`drift.py --fetch`, Dec 7), the fourth step of release B's sync. It is over the step limit; 1.9.4 is the
nearest settled tag. The later steps are 1.9.6 (127 commits, 2,622 lines), 1.9.7 (177, 1,702), 1.9.8 (87, 651) and 1.9.9 (188,
11,232); 2.0.0 was tagged Dec 7 and isn't settled, so the endpoint stays 1.9.9. It is not structural: `patch/link.ld` is unchanged
from 1.9.2 to 1.9.4, so the step needs no flash of its own.

**The merge** `800378e5` (`Merge tag '1.9.4'`) had 30 conflict hunks in 16 files; the rest merged by themselves. Every resolution is
in the merge message:

| File | Resolution |
|---|---|
| `README.md` | ours |
| `tools/build.py` | `VERSION` 1.9.4 beside `Q2_TAR_SHA` |
| `patch/addon.c` | upstream's caps line (`c29add70`: `playing`; `94f3691f`: `takeover`) in the Q2's `#else`; the M1's `ADDON_CAPS` as it was |
| `patch/app_store.c` | upstream's `tab_touch` (the second name's place, `second_x`) with `UI_W / 2 + 1` for the Q2's 188, as the M1 had |
| `patch/home.c` | upstream drops `airplay_open` for `to_page`; the M1's `#if !M1PLUS` around the Streaming page stays |
| `patch/peq.h` | upstream's `POD_SAMPLERATE` and five `POD_LOCK*` rows, then the M1's `POD_KNOB` and `POD_KNOB_DIR` under `#if M1PLUS`, last |
| `patch/navigation.c` | `reveal` takes upstream's `scroll_end(m, sel_height(m))` (`4296ece4`, `max_top` inlined) after the M1's Home whole-row block; `pod_settings` takes upstream's `pods[]` table with the M1's Knob and Knob Direction rows at its end and the knob's Navigation default as an `#if M1PLUS` term; `pod_text`'s names take upstream's six rows, then the M1's two; `setting_click` takes upstream's (`shortcut_next` gone, `94f3691f`: the Shortcut's own picker in `shortcut_pick.c`) |
| `patch/playlists.c` | upstream's `pl_add_songs` (`c8d85118`: Add to Playlist takes an album) under `PLAYLIST_PICK_ADDR` for its `0x4b4840` |
| `patch/queue_menu.c` | `qm_hold`'s two holds take upstream's `hold_taken`; a touch hold (`LP_TOUCH`) passes it no key and zeroes the latch, as the M1's `st.qm_press` did |
| `patch/ratings.c` | upstream's heart fill (`ea2f9e2b`..`d3de5826`: `rate_fill_sync`, `image_create`, `click_bound`) with `FAV_CLICK_ADDR`, `VIEW_FAV`, the M1's `STYLE_FAV` / `ICON_FAV` test of a full heart, and the M1's `#endif` around the V2.1 click before `rate_fill_sync` |
| `patch/theme_engine.c` | `shortcut()` and `shortcut_target()` take upstream's (`94f3691f`: no Rockbox default, `SHORTCUT_APP`), with an `#if M1PLUS` that reads a stored Games (6) as Favourites, as the M1 did; Rockbox and Groovebox are card apps now |
| `patch/video.c` | the M1's `icy_title` block (`#if M1PLUS \|\| PEQ_HOST`) kept, then upstream's `tag_text(out, n)` |
| `test/fw/test_netupdate.py` | upstream's `Config` and `card_fread` imports beside `m1_only` |
| `test/fw/test_peq_page.py` | upstream's `i32` import beside `m1_only` |
| `test/peq.py` | upstream's card folders less `groovebox` (`shortcut_pick`), the M1's soloify line kept |
| `test/remote.py` | upstream's (`dc82feae`: the protocol encoders are tested in `test/unit/test_q2remote.py`); the M1's encoder, device, framebuffer and peek checks follow in a `test/unit` file of their own |

`unifdef -DM1PLUS=0` of each `patch/*` file the merge touched, against 1.9.4's, leaves the same seam lines as sync's base against
1.9.2's, with `app_store.c`'s `tab_touch`, `queue_menu.c`'s two `hold_taken` and the `pods[]` seam lines in their new forms.

**Commits** on `sync/1.9.4`:
- `5b9b83f8`: the build compiles and links. Upstream inlined or removed `spot_take` (the M1 keeps its own copy in `spotify.c`);
  `keylock_open` and `airplay_open` are `to_page`; `bar_charging` is `battery_now`'s inline test; `artist_keys_free` is inlined in
  the M1's albums load; `confirm_over` takes the prompt text, and the M1's playlist delete follows. `tools/m1plus.py` takes
  `TAKEOVER_FLAG`, `addon_playing.c` and `lock_glance.c`; `saver_unlock` is V2.1's `0x53f434`, the lock window's `0x2004` slide
  handler (V1.36's is `0x53ec68`).
- `e7f52087`: the port report. `LOCK_DARK_CALL` (`90c8e103`) is followed at V2.1's `0x4e720c`, `screen_action`'s `bal disable_fb`,
  and `g_screensaver_mode` is aliased to V2.1's `screensaver_mode`; `standby_row` stays unported.
- `7a8bda8c`: `offsets.inc` and `build()`. `CLOCK_EDGE` is removed from `patch/m1plus_offsets.inc` as upstream removed it; the only
  new hex that matters is `pl_add_songs`' `0xf001` and `0xf00b`, the same class ids on V2.1.
- `124ea817`: `q2only.py` lists 39 lines, followed: the caps word `playing`; the M1's Display Shortcut row opens `shortcut_pick.c`'s
  picker (no Games row, since there are no card games on the M1); Appearance's rows hide on a Hide page; the `titles` array gains
  Hide and Shortcut (else the picker read `titles[6]` past the end); AirPlay and the key lock go through `to_page`; the battery's
  charging test. Ruled out: Show Sample Rate (a new feature), `playback.c`'s `wheel_raw` (the touch wheel) and upstream's
  delete-prompt text (the M1 keeps V2.1's `msg_delplaylist`).
- `d0fad573`: Q2 images and sizes in the new shared C. The ratings heart's fill uses `ICON_FAV`, V2.1's `p_fav` is 22x20 and the
  heart rows are 0-19 (else a rated song showed nothing on the M1, and upstream removed the number badge); `lock_glance`'s style is
  `STYLE_LABEL_WHITE20C`. Ruled out: At a Glance's 375x320, games, and Cover Flow's fly-back (`back_arm` only under Classic's panel,
  which the M1 lacks). The stand-in functions `list_row_core`, `page_row_detail`, `row_into`, `qm_goto`, `ringnav_localmusic` and
  `library_open` needed no change; `ringnav_display` followed.
- `3c971779`: the Lock screen page names `POD_LOCKCLOCK`.
- `34b84ed0`: the four NOT PORTED rows below and the Shortcut picker's note.
- `42916f7a`: the M1's q2remote checks move to `test/unit/test_m1plus_q2remote.py` (`test/remote.py` took upstream's).
- `6ec05545`: the suites are merged. `test/m1plus/patch.py` takes 18 hand hunks, plus `q2emu.py` and two scenario files;
  `build.py` 4; `playback.py`'s `fnv1a`; `hci_wait.py` follows `hci_emu`'s `block_current`; `patch_gaps.py` rekeys 10 Classic
  entries and drops 3 (they pass now).
- `e974f036`: the first gates run failed at `q2compare` (the iPod build suite, `b'24x21+2+3'`): `test/build.py` reads the first
  `FAV_HEART_TOP` / `FAV_HEART_ROWS` define in `ratings.c`, and the M1's came first. The Q2's now lead under `#if !M1PLUS`.

**Checks.**
- `q2only.py`: 39 lines, followed or ruled out as `124ea817` lists.
- `.scratch` is `0xbf0000`-`0xc1fdfc`: 196,092 B of state (194,404 B at 1.9.2), 98,820 B under `0xc38000` (`SCRATCH_MAX` + 32 KB;
  100,508 B at 1.9.2). The payload is 858,680 B (835,448 B at 1.9.2), with about 124,360 B of room under `SCRATCH` (147,592 B).
- `patch.py`: 2,441 scenarios, 95 not ported (93 at 1.9.2) and 194 Classic gaps (197).

**Not ported** (rows in `m1plus-unported.md`): At a Glance, with Return Unlocks and Wheel Unlocks (`9a8a95d2`, `cf905161`,
`03c8828c`), which stays so by the user's choice; and, to be ported in release B's port round (the user, Dec 7), Show Sample Rate
(`e1c48efd`, `799dc4b9`), Auto-standby and Auto-shutdown asking first (`1f95d191`, `b6cd3aa5`, `f018d29d`), and takeover card apps
(`94f3691f`, Rockbox).

**Decisions** (the user, Dec 7): `LOCK_DARK_CALL` is kept; a card app may be Home's Shortcut, checked on the device pass; release
B's port round takes Show Sample Rate, Auto-standby and Auto-shutdown asking, and the takeover apps.

**Gates:** all pass in one run (q2compare build audit patch boot menu media np solo bar playback m4b id3 faults seam natural wait ao
resample headset ldac bluealsa ports unit fw) on the build `work/sync/1.9.4` (`--dev` **V0AQm**) at `e974f036`, run from
`work/gatetree`; `q2compare` took 613 s. The first run failed at `q2compare` (`e974f036`'s fix). The try builds were the Q2's
V1940 and the M1's V0APm.

**fndiff** against V0AGm (`work/sync/1.9.2`, the 1.9.2 gated build; the device still runs V0A8m): `work/sync/1.9.4-fndiff.txt`, 391
changed, 72 added, 18 removed of 2,293 functions. Most of the change is `navigation.o` (153 changed), `addon.c.o` (44), `classic_pages.o`
(24), `theme_engine.o` (22), `coverflow.c.o` (21), `queue_menu.o` (13), `np_lyrics.o` (11) and `playlists.o` (10). Added files:
`lock_glance.c`, `samplerate.c`, `lockscreen.c`, `coverflow_land.c`, `addon_playing.c`, `shortcut_pick.c`, and `library_lists.o`'s
Era functions; `navigation.o` gains `to_page`, `hold_taken`, `np_art_key`, `ringnav_hand_over`, `ringnav_keep_row` and
`face_states`, and `ratings.o` the heart's `rate_fill_sync` and `rate_fill_paint`. Removed: the `addon_game_open` and `game_kill`
pair, Vortex's launch, `airplay_open`, `keylock_open`, `max_top`, `artist_keys_free`, `rockbox_open`, `spot_take`, `rate_badge` and
`groovebox_available`.

**For the device pass** (the user's; V0AQm over V0A8m, no structural change):
- A rated song's heart fills from the bottom.
- The Shortcut row opens a picker with no Games but the card's apps, and a card app can be Home's Shortcut.
- Appearance ends in a Hide row, whose page holds the four hides.
- A cover's or album's hold menu Add to Playlist adds that album.
- Waking with the lock screen shows black before the lock window.
- Era has Decades and Years tabs.
- `/tmp/q2-playing` names the local song for card apps.
- Power's Boot to defaults to Q2 Pod.
- The App Store lists the new games and repos.
- Spotify's transport still stops local music first.

**Next:** land on `staging`; the next step is 1.9.6.

## 124. Merge step to upstream 1.9.6 (Dec 9)

The fifth step of release B brings 127 upstream commits and 2,655 conflict-surface lines into
`sync/1.9.6` from `staging` at `91f5353b`. Its backup is `refs/backup/pre-sync-1.9.6`. The
upstream tag points to `539184f2b8d948a360e2569c465f2d7ab2fde4c3`. The link script and the Nix
toolchain are unchanged across the step. Release B continues through 1.9.7, 1.9.8 and 1.9.9.

The merge `a1f8c77e` resolved conflicts in nine files.

| File | Resolution |
|---|---|
| `README.md` | Kept the fork's README. |
| `patch/addon.c` | Added upstream's `player input needs bt seen secrets` words to the Q2's `ADDON_CAPS` branch. The M1 retains its existing list. |
| `patch/netupdate.c` | Kept upstream's reset of the dependency-install queue when `sh_start` starts a separate job and the M1's `IS_SPOT` seam for stopping Spotify or Soloify. |
| `patch/playlists.c` | Took the timer-sliced playlist add (up to 500 songs) and kept `PLAYLIST_PICK_ADDR` per model. |
| `patch/queue_menu.c` | Took upstream's `artist_page`, `qm_restore_on` and capped Add to Playlist path. Album and artist navigation use `m1plus_goto` on V2.1, with class state restored on close and the album cover reloaded when it comes back. |
| `patch/ratings.c` | Took upstream's heart-fill changes with `FAV_CLICK_ADDR` and each model's image dimensions, Q2 definitions first. |
| `patch/shortcut_pick.c` | Took the Rated Artists entry and kept the M1 card-game filter. The merge also brought in the fixed Games entry. `43e83f9d` guards that entry so the M1 picker again shows Rated Artists and installed card apps without a fixed Games row. |
| `tools/build.py` | Kept the audited stock `Q2_TAR_SHA` and advanced `VERSION` to 1.9.6. |
| `tools/ipod.py` | Sized both transformed `table_view` and `list_view` song lists using the model's `UI_H`. |

- `7d5e6ee3` classified the optional `test/mpris.py` in `q2compare.py`. Its separate private D-Bus run passed metadata, UTF-8 rejection, status and seek, owner changes and shutdown.
- `ba58ffc4` classified the name comparators, Japanese ordering, record sorts and Search hooks, and recorded the new Q2 call-site words. V2.1's `EVT_WINDOW_OPEN` is `0x12b` from `window_base_on_event` at `0x676c24`. Albums keep their results across the V2.1 foreground and showlist path, including the `0xff10` songs class.
- The same change uses `UI_W` for card app cover rows, V2.1's `album_page` in Rated Artists, and the new `scrobble_ready` signature without enabling Last.fm QR linking. V2.1 keeps stock Bluetooth metadata and the `BTVOLUME` setting. M1's `S90play` takes generic takeover Boot to and omits the Q2 metadata publisher's lifecycle. The split animator and card player and input paths await V2.1 ports. `m1plus_libc` retains the model's imports when upstream adds an overlapping name.
- `d4b8726c` brought 1.9.6's scenarios into the M1 build and patch suites, including generic Boot to and the M1 rootfs checks for the metadata publisher. `64873ff1` matched the built M1 boot log fragments after filtering the publisher lines from both the development and release forms.
- `dbdfbac4` updated the M1 picker and artist touch assertions, kept the album-cover leaf routines live in the emulator, rekeyed nine Classic gaps and grouped three stale restart gaps into one named unported scenario. `3a4e6312` follows `era_open_row` in the QEMU media walk, the shared handler for Decades and Years.
- `q2only.py` found 47 added lines. The layout and navigation seams follow V2.1. Raw wheel and synthesized input, Q2 Search classes and the split animator's `WA_*` structure stay on the Q2. The 1.9.6 source review covers the Q2 preprocessor seams and changed literals in `work/sync/1.9.6-try/`.

The unported additions are name, Japanese and record ordering, kept Search results, the split animator,
Bluetooth MPRIS metadata and per-device volume, Last.fm QR, card Player and Input, Bluetooth followers,
game activity stamps and secrets providers. See [the feature status table](m1plus-unported.md) for the
stock behavior and the release B card-app work. Generic Boot to and dependency handling share upstream's
code. The M1 capability announcement still awaits the card-app port round. Upstream drops Show Sample
Rate in 1.9.6 (`7229eacc`).

**Checks and gates.** The Q2 comparison at `43e83f9d` passed in 745 s with a byte-identical
`update.tar` (`5d9b06b9e5df`), all 24 suite runs and 3,274 MIPS scenarios. The post-build changes
are confined to M1 test fixtures. The M1 `--dev` build **V0AYm** is in `work/sync/1.9.6/`.
The M1 patch suite passed 2,444 MIPS scenarios, with 101 named unported cases and 191 expected
Classic failures in one gap. All M1 gates passed, and the port report classified 897 hooks, sites and names. The
firmware host gate passed on the same build after an overlay supplied the installed `setsid` at
`/usr/bin/setsid` for the upstream Bluetooth hand-over tests. The gate logs are in
`work/sync/1.9.6-gates/`.

The payload is 874,520 B with 108,520 B under `SCRATCH` (124,360 B at 1.9.4). Its `.scratch` spans
`0xbf0000`–`0xc21f7c`, uses 204,668 B and has 90,244 B under `0xc38000` (98,820 B at 1.9.4).

**Function diff.** Against the device build V0A8m, `work/sync/1.9.6-fndiff.txt` lists 571 changed,
157 added and 27 removed of 2,339 functions. From the 1.9.4 gated build V0AQm, the step adds 64,
changes 391 and removes 18 (`work/sync/1.9.6-fndiff-from-1.9.4.txt`). The largest device deltas are
in `navigation.o` (178 changed), `coverflow.c.o` (53), `addon.c.o` (47), `peq_ui.c.o` (26),
`ratings.o` and `classic_pages.o` (25 each). The step adds dependency and takeover lookup, the sliced
playlist add, kept Albums, Rated Artists, and Bluetooth hand-over. `samplerate.o` accounts for nine
of the functions removed since V0AQm.

**Device pass checklist** (against V0A8m, during release B).

- Browse Albums, open its songs and back out. Also return from Now Playing or a toast to the same
  Albums list. Check Recently Added and Era's Decades and Years tabs.
- Open Rated Artists from the Library and the Home Shortcut, rate an artist, and open its albums.
  Check the track heart's fill and the Shortcut picker with a card app installed. The picker should
  offer the app and omit the fixed Games entry.
- Add a held song or album to a playlist. Check Working…, successful write, return to the album
  with art restored, and a playlist with missing files. Check queue navigation and Cover Flow
  duplicate hiding.
- Install, open and remove a card app in the App Store and check its dependency and shortcut paths.
  Check local track reporting in `/tmp/q2-playing`. Exercise Boot to and the return from takeover
  with an app built for the M1 Plus during the card-app port round. Check no-card and Play/Pause
  fallback.
- Check headset/jack switching and Bluetooth's saved level, track metadata and reconnect after the
  hand-over. Verify Wi-Fi options and the existing linked scrobble upload path after returning.
- Follow the lock-wake, Appearance, Now Playing, Cover Flow and menu checks carried by §122 and
  §123 for the cumulative diff.

## 125. Merge step to upstream 1.9.7 (Dec 9)

The sixth step of release B brings 177 upstream commits and 1,800 conflict-surface lines into
`sync/1.9.7` from `staging` at `78b1672e`. The backup is `refs/backup/pre-sync-1.9.7`, and the
tag points to `c85ae4c0f62eff942bc376958f78d884143f5645`. The link script and Nix toolchain are
unchanged. Release B continues through 1.9.8 and 1.9.9.

The merge `42f3f3c3` resolved 23 conflict hunks in 14 files.

| File | Resolution |
|---|---|
| `README.md` | Kept the fork's README. |
| `patch/addon.c` | Took the inline call to `needs_ids` and kept the M1 guards on Bluetooth followers and secrets providers. |
| `patch/coverflow.c` | Took the updated documentation anchor and kept `UI_W` for the cover caption. |
| `patch/home.c` | Took upstream's Library upload predicate after Link Last.fm moved to Network. The M1 uses its V2.1 Library page. |
| `patch/navigation.c` | Placed Show Sample Rate before the M1 Knob rows in the settings table and labels. Kept the Bluetooth metadata guard in the simplified seek path. Kept each model's album-cover key during the merge. |
| `patch/netupdate.c` | Reset the waiting update queue after a catalogue refresh and kept the `IS_SPOT` seam for Spotify and Soloify. |
| `patch/peq.h` | Placed `POD_SAMPLERATE` before the two conditional M1 Knob slots. |
| `patch/peq_player.c` | Took upstream's named PCM and DAC calls with the existing model-specific addresses, including the status-to-available call and the V2.1 Next and Stop flags. |
| `patch/queue_menu.c` | Kept the new Search result hold on the Q2 path. Preserved V2.1's touch hold, showlist and album-header accounting. |
| `patch/scrobble.c` | Took the updated configuration reader and preserved the M1 upload path for existing credentials. |
| `patch/shortcut_pick.c` | Kept the M1 card-game filter and dropped the declaration now in `navigation.h`. |
| `patch/usb_charge.c` | Took the Q2 migration comment and retained the V2.1 `DAC_CHARGE` key and one-time On default. |
| `tools/build.py` | Kept the stock Q2 tar hash and advanced `VERSION` to 1.9.7. |
| `tools/q2remote.py` | Took the BGRA channel swap with Q2 rotation and the M1's upright PNG dimensions. |

- `3a9ec201` shares the retained album-cover task check with V2.1's `page_key`, including the
  artist-album keys. It keeps guest albums, Search result holds, Link Last.fm setup and the Show
  Sample Rate row and painter on their Q2 paths. The M1 keeps the existing scrobble backlog and
  retry handling. The port report classifies `PLAYLIST_ADD_THREAD` as native because V2.1's picker
  calls `batch_add_file` synchronously at `0x53d4d4`. `ALBUM_ROW_BOUND` is native because V2.1's
  builder checks `i < size` at `0x5245c4` before creating a row.
- `5896d63e` follows the FLAC helper into `tools/peq.py` for the Q2 build check. The MIPS suite
  takes Tamil and Devanagari lyric fixtures, guards the Q2 Albums callback and Sample Rate cases,
  follows the card-only Games chooser and rekeys eight changed Classic assertions. The App Store
  fixtures cover Deck, Vault and Devices, the available-update row and Soloify at index 23. The
  playback copy drops the upstream wheel-log fixtures and keeps the wheel input gate checks.
- `39b921ef` moved the existing card-app fixture helper before the Games case, its first use.
  `b742cb07` gives V2.1’s playback scrollbar more time to fade before the QEMU comparison after
  returning from Crossfade.
- `q2only.py` found 74 added lines. The Q2 thumb timing and raw wheel stay model-specific, as do the
  Q2 Search classes and Appearance rows. `patch/offsets.inc` changes comments only. The Q2 seam,
  image, dimension and literal reviews are in `work/sync/1.9.7-try/`.

**Deferred features.** The restored Show Sample Rate display and the card-only Games chooser
remain in release B's port round. V2.1 keeps its current Search lifecycle and hold rules, Library
and Shortcut rows, and configured scrobble uploads. The Q2's Also Appears On… card needs a V2.1
artist-page path. Link Last.fm in Network and automatic linking with the embedded pair remain
deferred.

**Checks and gates.** The Q2 comparison at `5896d63e` finished in 728 s. The `update.tar` matched
upstream 1.9.7 byte for byte (`b1e45bb6fdb8`), all 24 suite runs passed, and the patch suite ran
3,277 MIPS scenarios. The later changes affect only M1 test fixtures. The M1 `--dev` build
**V0B0m** is in `work/sync/1.9.7/`. It passed the audit and 2,446 MIPS scenarios, with 101 named
unported cases and 191 expected Classic failures in one gap. Boot passed after the scrollbar
settle adjustment, followed by the Home-menu, media, Now Playing, Soloify and status-bar walks.
All M1 gates passed. The port report classified all 899 hooks, call sites and names. The unit suite
passed 1,552 tests, and the firmware host suite passed 11,580 tests with 11 skipped and 2 expected
failures. The logs are in `work/sync/1.9.7-gates/`.

The official V0B0m payload is 856,664 B with 126,376 B under `SCRATCH`. Its `.scratch` spans
`0xbf0000`–`0xc22118`, uses 205,080 B and has 89,832 B under `0xc38000`.

**Function diff.** The official build has 602 changed, 170 added and 78 removed of 2,301 functions
against V0A8m (`work/sync/1.9.7-fndiff.txt`). Against V0AYm, it has 323 changed, 16 added and 54
removed (`work/sync/1.9.7-fndiff-from-1.9.6.txt`). The incremental removals
come from `games.c.o` as the built-in games leave. The step chiefly changes navigation, Cover Flow,
the queue menu, the theme engine, App Store updates and lyrics.

**Device pass checklist** (cumulative against V0A8m, during release B).

- Open Albums and an artist's albums, let their covers load, open tracks and back out. Return
  through Now Playing and check that the list and cover art still belong to the right album.
  Add a held song and a held album to a playlist and check the resulting order.
- Open Shortcut with a compatible card app installed. Check Rated Artists and the app. Check the
  card-only Games path and Show Sample Rate after their release B ports land.
- Use two compatible card apps with updates available. Open the App Store, check that Update All
  appears, and confirm each job's status advances in order and clears on a catalogue refresh.
  Switch Apps and Games tabs and verify the Soloify row remains reachable.
- Seek in a regular track and a CUE track while paused. Resume and change tracks on the jack and
  over Bluetooth. Verify the V2.1 volume levels and USB DAC Charging setting carried by §123–124.
- With the appropriate language-pack font available, play a timed Tamil or Hindi lyric and check
  syllable shaping and highlight alignment after a resize. Capture a q2remote screenshot and
  check that the M1 image is upright. Verify uploads with an existing scrobbler configuration.

## 126. Merge step to upstream 1.9.8 (Dec 9)

The seventh step of release B brings 87 upstream commits and 727 conflict-surface lines into
`sync/1.9.8` from `staging` at `a7579edb`. The backup is `refs/backup/pre-sync-1.9.8`, and the
tag points to `3737c637d9a09efd715a8cee27614c1808c1f80d`. The linker script and Nix toolchain
are unchanged. Release B continues through 1.9.9.

The merge `db2e1d3f` resolved eight conflict hunks across five files.

| File | Resolution |
|---|---|
| `README.md` | Kept the fork's README across three conflicts. |
| `patch/addon.c` | Took the new `places` capability for Q2 and kept V2.1's capability list. |
| `patch/netservice.c` | Took the ready state returned by `scrobble_ready(&linkable)` and kept the model guard on Link Last.fm. |
| `test/fw/test_netupdate.py` | Kept the existing twenty-app case and upstream's case for reopening the App Store while a job runs. |
| `tools/build.py` | Kept the stock Q2 tar hash, advanced to 1.9.8 and took anchored config replacement with the existing per-model `keys` argument. V2.1 resets only `STANDBYMODE`. |

- `85fa0577` mirrors `ALBUM_DATE` and its `ALBUM_YEAR` alias into the V2.1 offsets. Cover
  Flow and Era use the full date where available and rank year-only entries at the start of
  their year. The shared Now Playing info row formats an eight-digit date and the oversized
  Ogg path can supply one. V2.1's ordinary TagLib path still stores the year.
- The same change mirrors the Q2 `TAG_YEAR` and `ARTIST_ALBUM_MATCH` words in the report.
  V2.1's `taglib_tag_year` call at `0x5ecbe0` stays stock. The report classifies the ASCII
  case match as native because `getAlbumByAlbumArtist` at `0x4eb0e4` uses SQLite `LIKE`.
  The V2.1 query keeps its stock wildcard behavior.
- V2.1 follows the selection relight change using raw down `0xff` and up `0x103`. It arms
  the shared timer before stock dispatch so a tap's nested click can cancel it. Abort and
  intercepted gestures clear relight intent, and a consumed long press leaves the timer
  unarmed. The V2.1 guards keep the new `.places` request, `.open` timestamp, and Automatic
  Uploads row on their Q2 paths. CRLF sleep requests and the App Store toast fixes use shared
  code.
- `643dc1de` carries the Q2 stock asset validation and the guarded Q2 `places`,
  At a Glance slider and direct artist callback cases. The M1 fixtures cover full-date
  Cover Flow and Artist Years SQL, the updated App Store catalogue and Soloify at index 24.
  The swipe fixture exercises a lit swipe, a hidden swipe and a lit tap using nested stock
  dispatch in its input mock.
- `346f4cd5` updates the Cover Flow host fixture to check full-date ordering, name ties and
  undated albums after the Q2 gate found its old year-only assertion.
- `q2only.py` found six added lines. The `places` capability stays on Q2 and both album-date
  definitions have V2.1 equivalents. The Q2 queue-title stock patch and Minimal and Modern
  stock-row assets stay with the Q2 builder. The seam, literal and image reviews are in
  `work/sync/1.9.8-try/`.

**Deferred features.** V2.1 still needs routing for ordinary TagLib release dates, card-app resume
requests and page-open timestamps, the Network Automatic Uploads row, and the queue-title fallback
in its stock renderer. The At a Glance slider choices follow the existing unported lock-screen
layout. The M1 keeps its existing scrobble upload path for configured credentials.

**Checks and gates.** The Q2 comparison at `346f4cd5` passed in 672 s. Its `update.tar` matched
upstream 1.9.8 byte for byte (`3b531929fac3`), all 24 suite runs passed, and the patch suite ran
3,278 MIPS scenarios. The M1 `--dev` build **V0B2m** is in `work/sync/1.9.8/`.
It passed the audit and 2,449 MIPS scenarios, with 101 named unported checks and 191 expected
Classic failures in one gap. Boot, Home Menu, Media, Now Playing, Soloify and status-bar
walks passed under QEMU. All M1 gates passed. The port report classified all 902 hooks, call sites
and names. The unit suite passed 1,566 tests, and the firmware host suite passed 12,070 tests
with 11 skipped and 2 expected failures.
Verification logs are in `work/sync/1.9.8-gates/` and `work/sync/1.9.8-try/`.

The V0B2m payload is 859,208 B with 123,832 B under `SCRATCH`. Its `.scratch` spans
`0xbf0000`–`0xc22118`, uses 205,080 B and has 89,832 B under `0xc38000`.

**Function diff.** V0B2m has 613 changed, 176 added and 78 removed of 2,307 functions against
V0A8m (`work/sync/1.9.8-fndiff.txt`). Against V0B0m, it has 332 changed, 7 added and 1 removed
(`work/sync/1.9.8-fndiff-from-1.9.7.txt`).

**Device pass checklist** (cumulative against V0A8m, during release B).

- With an outline showing on a long list, swipe far enough to scroll the selection out of
  view. Check that the resting outline marks a visible row. Repeat with a hidden outline
  and check that it stays hidden. Tap a row and check that the next knob move brings the
  outline back. Check a held row before testing another swipe.
- In Cover Flow and Era, browse release-year albums with known dates and year-only tags.
  Check ordering within a year, the Artist Years path, case variants of an artist's name
  and Year formatting in Now Playing info where a full date is present.
- Reopen the App Store with an active job and check that the row follows its progress.
  Check the updated Apps and Games listings, install toasts for hidden apps, and the
  Soloify row. Check that scrobble uploads work with an existing configuration.
- Follow the album art, Playlist, playback, Shortcut, and themed page checks carried by
  §123–125 for the cumulative diff.

## 127. Merge step to upstream 1.9.9 (Dec 10)

The last upstream sync in release B brings 188 commits and 11,303 conflict-surface lines
into `sync/1.9.9` from `staging` at `9500d581`. The backup is `refs/backup/pre-sync-1.9.9`.
The upstream tag points to `c851e2bd7ea5345ee827ab25c60b415a33cdeca8`. The linker script
and Nix inputs are unchanged.

The merge `6f66fc4e` resolved 39 hunks across 13 files.

| Files | Resolution |
|---|---|
| README and Remote docs | Kept the fork's README and M1 documentation, and added the Q2 flash command. |
| Cover Flow, Home and Lock Screen | Kept the V2.1 portrait art, stock whole-card scanner, lock trampoline and model-specific rows. Carried the Cover Flow seams into the split sources. |
| Navigation and header | Moved the V2.1 includes and shared declarations with their owners. Preserved V2.1 input, settings, Now Playing, status bar, row geometry and portrait Home. |
| PEQ, Playback and Queue Menu | Kept the M1 Knob indices and V2.1 player path. The new Cover Flow Sort menu uses the existing M1 cover ordering. Library Albums keeps V2.1's order. |
| Tags | Kept V2.1's 65,000-song limit and folder tag refresh. Folder scans retain saved tags if the card disappears as the tags are read. |
| Remote suite and build | Kept both model expectations, the pinned Q2 stock hash and the 1.9.9 version. |

The port follows V2.1's Power hold timer. At `0x6a4a24`, the emitted mark is the record's key
after dispatch. When a release inside the shutdown prompt clears that record, its next use
can dispatch a hold. The M1 patch fixture exercises both stock and patched behavior.
The Q2 flash command requires a fresh Q2 input-device listing before it transfers the update.
The model checks and flash script were exercised with mocks.

**Deferred features.** V2.1 keeps its existing Library Update for whole-card scans and its
native Wi-Fi connection behavior. Incremental scanning and single listing per folder, Library
Album Sort, Album Skip, Disc Headings, Split Artists, Playlist Repair and Crossfeed remain on
Q2. The Q2 Wi-Fi name decoder and rescan watcher, TagLib ID3v2 word patch, and blank-cover
suppression after a local skip also require separate V2.1 work. The V2.1 Now Playing stock
refresh hook for the latter remains unmapped. Show Sample Rate, power confirmations and
generic card-app takeover remain in the release B port round.

**Checks and gates.** The Q2 comparison passed in 841 s. Its `update.tar` matched upstream
1.9.9 byte for byte (`f2d01d5deddf`), the patch suite ran 3,326 MIPS scenarios and all 17
TagLib ID3 cases passed. The remote fixture passed separately with the shell utilities its
fixed search path requires on NixOS. The port report classifies 915 hooks, call sites and
names. The M1 **V0B6m** build is in `work/sync/1.9.9/`. It passed the build audit and
2,455 MIPS scenarios, with 108 named unported checks and 191 expected failures in the Classic
gap. Boot, Home Menu, Media, Now Playing, Soloify and status-bar keys passed under QEMU.
All playback and host gates passed. The unit suite passed 1,586 tests and the firmware host
suite passed 12,861 tests, with 11 skipped and 2 expected failures.
Verification logs are in `work/sync/1.9.9-gates-final/` and `work/sync/1.9.9-try/`.

V0B6m's payload is 867,816 B with 115,224 B under `SCRATCH`. Its `.scratch` spans
`0xbf0000`–`0xc22168`, using 205,160 B with 89,752 B available under `0xc38000`.

**Function diff.** The object-based comparison records 310 changed, 482 added and 411 removed
of 2,378 functions against V0B2m (`work/sync/1.9.9-fndiff-from-1.9.8.txt`). After the split,
410 removal and addition pairs share a symbol name. Against the last flashed V0A8m it records
527 changed, 642 added and 473 removed (`work/sync/1.9.9-fndiff-from-v0a8m.txt`).

**Device pass checklist** (cumulative against V0A8m, after the release B port round).

- Open the shutdown prompt with Power, release Power while it is open, dismiss the prompt and
  hold Play/Pause. Check that the hold works the first time.
- In Cover Flow, hold a centered cover, open Sort, and choose a different order. Check that
  the held album stays centered. Check the portrait Home views, an artist's albums, playlists
  and cover art from local, streaming and card sources.
- Verify saved accents remain stable on restart and check Pink in Appearance. Check local
  and streaming Now Playing, scrub, big art, status-bar battery and controls, and Knob direction.
- Refresh existing tags in a folder and check that the scan preserves saved tags if the card
  is removed during a read. Check the App Store's Apps and Games listings, including Ambient,
  Wallpapers and Soloify.
- Follow the cumulative Library, playback, scrobble, Shortcut, themed page and touch checks
  in §123–126 and the new items from the release B port round.

## 128. Release B port round on 1.9.9 (Dec 11)

The V2.1 Network page now adds generic card-app rows after its stock services. Appearance
has Show Sample Rate, and the Power page asks before enabling Auto-standby or Auto-shutdown.
Native card apps can use the takeover launcher, shared EQ and Wi-Fi controls, status icons,
switch rows and dependencies. The card-player protocol reports and changes the active
wired or Bluetooth volume and posts input through V2.1's native queue.

Library and Home Shortcut open compatible full-screen card apps. The runner delivers V2.1
portrait touch and native keys, keeps stock Power and ends a run when Previous is held.
Its audio hand-back, dimming, Now Playing and activity paths share the existing app protocol.
The published Books, Videos and Arcade builds need app-side changes for V2.1's framebuffer.
Cover Flow position scrub was already ported in §118 and passed its focused replay on the
integrated build. At a Glance, Return Unlocks and Wheel Unlocks remain deferred.

The Q2 updater matched upstream 1.9.9 byte for byte (`f2d01d5deddf`). All 25 Q2 suite
runs passed, including 3,326 MIPS scenarios and all 17 patched TagLib ID3 cases. M1 dev build
**V0B8m** passed the build audit and 2,490 MIPS execution scenarios, with 106 named unported
checks and 191 pinned Classic failures. Boot, Home Menu, Media, Now Playing, Soloify and
status-bar keys passed under QEMU. Playback, track transitions, audio-output changes and
resampling passed. The port inventory classified 915 Q2 hooks, call sites and names. The
host unit suite passed 1,586 tests. The host firmware suite passed 12,861 tests, with
11 skipped and two expected failures. The build and logs are in
`work/sync/release-b-ports/final/`.

The payload uses 883,768 B with 99,272 B before `SCRATCH`. The `.scratch` section spans
`0xbf0000`–`0xc223a8`, using 205,736 B with 89,176 B free. The function diff records
225 changed, 30 added and one removed from V0B6m. The cumulative diff from the last
device build V0A8m records 528 changed, 671 added and 473 removed. Both logs are
in the same final directory.

The device pass follows the cumulative checks in §127. Exercise Sample Rate on wired and
Bluetooth playback, cancel and enable each automatic Power switch, and open a card row
in Network. Test the card player's volume and input in both rotations. With compatible
card apps, check Home Shortcut, the full-screen exit and a one-time takeover. Record and
restore Screen Off around the pass.

## 129. Python tool coverage (Dec 12)

`test/unit` covers the fork's tools again, and `pyproject.toml`'s 99.5% floor is back on (`fail_under`,
`tools/check.sh`, `tests.yml`). The figure went from 82.55% to 99.74%: new suites for `tools/m1plus.py`,
`tools/release_m1.py` and `tools/wsl_relay.py`, and the fork's paths in `tools/m1plus_ipod.py`, `tools/ipod.py`'s
`settings_page` and `library_page`, and `tools/q2remote.py`'s M1 input and `peek`. All synthetic, no V2.1 image.

`m1plus.py`'s `build`, `compile_common`, `compile_payload` and `patch_player` carry `# pragma: no mutate block`,
as their Q2 counterparts do: they link against V2.1's files or pin hciplayer's SHA-256, and `build` is too big
to mutate. They stay with the M1 build suites. What's left uncovered is upstream's own, as on the Q2, plus one
`m1_themes` branch both M1 themes skip (neither is non-split). No firmware change, so no flash.

## 130. Sync to Q2 Pod 2.0.0 and rebase to M1 stock V2.3 (Dec 12–13)

The sync merged the last V1.36 checkpoint (`029d2b0e`) and then the 2.0.0 release
(`e6045117`, Q2 stock V1.39). The M1 stock move followed in the same branch. V2.3
shares Bluetooth and TagLib binaries with V1.39, so the port uses the shared tables
for both. Its own player tables move the payload to `0xe20000`, beyond stock's
writable segment. [The sync runbook](m1plus-sync.md#rebasing-onto-a-new-m1-stock)
records the model-scoped rebase commands.

V2.3 is the M1 build and recovery input. Home follows the new stock card list,
and the Streaming page drops HiFi Music. Playlist order stays under Move Up/Down.
USB DAC follows stock’s loopback routing to the DAC or Bluetooth. The Tidal collection's User and Tidal tabs are touch
controls. The lock screen updates its title and artist through V2.3's widget
names. See the [unported list](m1plus-unported.md) for the 2.0.0 features held for
a later port round.

The device checklist covers cold boot and first audio, Bluetooth AAC, USB DAC,
playlist add/remove/reordering, Home, Time zone, Buttons lock, Bluetooth settings,
TF card update, Tidal collection, lyrics, covers, battery and charging, gapless
and the DSF/DFF error paths.

## 131. V2.3 device pass fixes (Dec 14)

The Tidal login page tracks whether its device-code request is running without polling a detached
thread handle. Quick Settings shares the status bar's battery painter. Buttons Lock gives its
three option labels room before the radio buttons. The playlist editor asks
`Remove from <playlist>?`, and holding the centre playlist cover opens its hold menu.
The Q2 updater stayed byte-identical to 2.0.0. Its copy of the playlist question is an upstream
cleanup candidate.

On the M1 Plus running V0C8m (2.0.0 dev 28), five Tidal login opens showed a QR code and two
opens held on the spinner with the device's default route removed. All seven stayed open at least
30 seconds during local playback, returned to Streaming on Back, and kept the same demo PID and
crash log. The battery icons matched in Quick Settings and the status bar when charging and
discharging. All three English Buttons Lock labels stayed fully visible. A cover hold opened the
playlist menu and release kept it open. A tap showed the songs in added order, and the editor's
confirmation removed the selected song.

The 15-second MP3 played through before both malformed DSD files showed “Not Supported.”
With Folder Skip enabled, playback continued to the next playable folder, as previously observed.
The pass also checked Home, Now Playing metadata and artwork, and advancing ALSA playback.
The test playlist and malformed files were removed. Playlist View returned to Cover Flow,
Buttons Lock to Off, and Screen Off to one minute. The backlight turned off while idle.

## 132. Network Update on the M1 Plus (Dec 14)

System Update → **Network update** fetches this fork's latest release (`M1_REPO`, `jtliang24/q2-pod`) instead of
offering Shanling's stock firmware, as upstream's does for the Q2 from DiamondBond's. V2.3's page has no row
builder: its init (`0x4a7e70`) binds `listitem_sd` to the TF card update (`fwupdate_tf`, `0x4a7bc0`, a private
function) and `listitem_online` to stock's online update (`0x4a7840`). `ringnav_fwupdate` takes the online click
off with `widget_off_by_func` and binds Network update's own (`VIEW_FWUPDATE`, `FWUPDATE_BUTTON`, `FWUPDATE_TAKE`,
the Q2's in `m1plus_q2.inc`). `NU_ASSET`, `NU_FILE` and `NU_ROOM` became model macros: the M1 fetches
`update.bin` to `/mnt/mmc/update.bin.part`, and needs the file plus the larger of the file and 40 MB, since
`update_firmware` unpacks beside it and `check_updatefw_exist` wants 0.1 GB free. A release build's `Q2POD_TAG`
is its name, so the Home notice runs there; a `--dev` build's is empty and takes any tag. V2.3's updater flashes
any tag but the installed one, so Network update's `strcmp` is the only "newer" rule.

V2.3's AWTK has no `tk_sha256_*`, so `patch/m1plus_sha256.c` provides them (`M1PLUS_SHIMS`). With them the App
Store checks a card app's zip against its release's SHA-256 on the M1 again. `tools/release_m1.py` uploads
`update.bin` alone: no ZIP, no `manifest.json` asset and no `SHA256SUMS`. Upload checks GitHub's size and digest
record for it, which Network update reads ([releasing](m1plus-releasing.md)). The M1's Wi-Fi transfer `q2cgi`
guards `update.bin` and `update.bin.part`, where the Q2's guards `update.tar` (`Q2CGI_FIRMWARE`).

The M1 suites pin it: `test/m1plus/build.py` runs the SHA-256 on the NIST vectors from `patch.elf`, pins
V2.3's bindings and `fwupdate_tf`, and runs the image's `q2cgi` guard. `test/m1plus/patch.py` covers both
rows, the download to `.part`, the rename and `fwupdate_tf`, a bad digest or size refused with the card's
`update.bin` kept, equal and older tags on a release build, `--dev` taking any tag, `NU_ROOM` for both models,
and an App Store zip with a bad digest refused. Dev build `V0CEm` passed the M1 gates build, audit, patch and
ports, and a release-mode build (`V2001`) passed the changed scenarios. test/fw's `test_netupdate` passed on the
Q2, and `test/q2compare.py` found the Q2's `update.tar` byte-identical to 2.0.0's. The unit suite passed at
99.79% coverage. Device check pending.

## 133. 2.0.0-m1.1 (Dec 15)

The user (Dec 15): release what `staging` carries, upstream 2.0.0 on stock V2.3 (§130), the V2.3 pass fixes (§131)
and Network Update (§132). It is the first M1 release whose one asset is `update.bin`.

**Device check of §132** (V0CGm, dev, from 5e147e77; all 24 M1 gates, `test/q2compare.py` and
`tools/check.sh --full` passed): System Update shows TF card update and Network update, and stock's online update is
gone. Against 1.9.9-m1.1, which has only its ZIP, Network update says "No update for this build" and writes nothing.
With the default route removed it says "Can't reach GitHub" within a second. Home shows no notice in a `--dev`
build. The App Store installed Devices with its zip's SHA-256 checked, and removed it again.
- a52bfc9b wrote the changelog entry, which keeps a "Not on the M1 Plus yet" bullet as 1.8.9-m1.1's and
  1.9.9-m1.1's do.

**Package** (`tools/release_m1.py package`, from `work/gatetree` at a52bfc9b, stock V2.3's ZIP,
`work/release/2.0.0-m1.1`): `V2001`, built twice with byte-identical `update.bin` (`94f9de73…`, 59,392,000 bytes);
the release gates (peq, audit, patch, boot, playback, m4b, faults, ldac) and `test/release_m1.py` pass. Its
`source_sha256` (`a891cd29…`) is V0CGm's. `test/peq.py` now imports pytest, which the dev shell's Python lacks:
package with a pytest appended to the dev shell's `PYTHONPATH`, not set in its place, which drops unicorn.

**Released:** `staging` pushed (a52bfc9b), the draft verified (one asset, `update.bin`, downloaded back and compared,
GitHub's digest `sha256:94f9de73…`), and published on Dec 15 (07:13Z) as Latest. The tag `2.0.0-m1.1` is a52bfc9b,
and `main` moved from 5770198d to a52bfc9b.

**Network update, end to end:** V0CGm's Network update, against the published release, showed "Downloading" with
its percentage, then "Verifying…", fetched `update.bin` to `update.bin.part` (about 10 s), found the size and
SHA-256 GitHub records, renamed it over `update.bin` and opened stock's "Confirm Update?", where Cancel left V0CGm
running (same demo pid). A second press downloaded it again and asked again: a `--dev` build takes any tag and
compares nothing with the card's `update.bin`; a release build at that tag says "Latest firmware installed".
V0CGm's `update.bin` went back on the card and Screen Off back to 1 minute. Evidence:
`work/netupdate/work/pass-v0cgm/`, `work/netupdate/work/pass-v0cgm-nu/`.

**Installed by Network update:** the user then pressed Network update on V0CGm and took stock's confirm: it
fetched 2.0.0-m1.1's `update.bin` and flashed it, so the M1 runs the release (`V2001`), installed the way a user's
would be. A release build has no q2remote: the next `--dev` build goes on by hand.

## How to check a build now

```sh
python3 test/m1plus/gates.py build-m1   # every gate, in order: q2compare --suites, a fresh --dev build, its suites
python3 test/m1plus/gates.py build-m1 --from boot  # after a test-only fix: the failed gate onward, same build
python3 test/m1plus/gates.py --list     # the steps; gates.py's STEPS says what each checks
python3 test/m1plus/sheets.py build-m1 sheets   # review sheets (bar, home, np, theme) under QEMU; checks nothing but theme's renderer
```

`gates.py` stops at the first failure and writes each step's log, its command on the first line, with a
`summary.txt` to `work/gates/<timestamp>/`. `--from` and `--only` refuse a build whose `source_sha256` no
longer matches the tree: an edit to a hashed source needs a fresh build and every gate.

On a `--dev` build, `python3 tools/q2remote.py` reaches the device over Wi-Fi: files, settings,
screenshots and input, without a manual pass ([remote.md](remote.md)).

To return a device to stock: put stock V2.1's `update.bin` at the card root and use System Update → TF
card update.

## Principles that came out of this

- **Read V2.1's own code before trusting a V1.32 value.** The correction pass (section 3) and every bug
  since came from a V1.32 address, offset, event number or name assumed to carry over.
- **Pin facts to V2.1's code in the tests, not to `offsets.inc`.** A value the payload and the tests
  both take from one file can be wrong in both.
- **Compare against stock.** In the emulator, stock under the same conditions is the control.
- **A skip has a name.** `KNOWN GAP` and `NOT PORTED` replace silent skips, and neither can quietly start
  passing.
- **Prove each new check can fail,** once, against a deliberately broken build.
- **A way out is on screen.** Every page has a visible Back button. A gesture or a key can't be the
  only exit. The hardware keys keep stock's meaning, except Previous in Knob: Navigation, which
  presses that same button.

## Upstream 2.0.1 sync

Kept V2.3's navigation, knob and Bluetooth seams through the upstream settings and
list refactor. Mirrored the red accent at the end of the existing palette. Built the
M1 Plus dev image. The Q2 comparison matched `f1aaa135cf54`.

## Upstream 2.0.2 sync

Replaced the built-in streaming backends with the upstream card browser,
source Now Playing and generic App Store lifecycle. Routed V2.3 Centre through
source scrub ahead of stock's key release. Classified the Q2 `get_mountdev` hook
in the port report. Built the M1 Plus dev image. The Q2 comparison matched
`54418b8d7bc0`.

## Upstream 2.0.3 sync

Merged the card-player heart refresh and theme changes through the V2.3 seams.
The Q2 V1.39 comparison at `b9e311f17ef8a429c8ce227b22fa717c57f9244e` matched
`da8a910e5a0f`. The M1 Plus dev build passed the binary and rootfs audit.
The port report classified 930 hooks, sites, stock functions and offsets.

## Upstream 2.0.4 sync

Merged 2.0.4 (`bd67ebcf`) in `4204f270`, resolving 58 files. The fork README stayed, and the
Soloify row moved into the upstream app catalogue. The shelf and its fixture list Bandcamp,
Listen Together, Upcoming and Soloify. The follow-ups kept each M1 path:

- V2.3's key release filter, stock sleep event, marquee, confirm button, native queue dialog and
  settings builders follow their model-specific paths. The moved marquee and confirm code carry
  their seams to upstream's new navigation owners.
- Source Now Playing keeps idle menu behaviour on the M1 only (`da696ff0`). The Q2 keeps
  upstream's. V2.3's local Now Playing animation keeps its close hint and doesn't read the Q2
  animation preference (`a1e50c19`).
- The M1 links the new shared persistence and navigation objects. V2.3 keeps its stock tag text
  call site (`bf98b693`) and its Bluetooth volume setting. The shared DAC preroll uses V2.3's
  player mappings.
- Native list loading and knob defaults (`9e9a8052`), Light Mode (`1af58e5a`) and the Accent cycle
  (`8e8ed45c`) stay V2.3's.
- Two M1 suites caught up: the solo handoff now lets the first source start settle (`55626a6f`),
  and `hci_wait` expects the jack resume's silent preroll instead of a 130 ms sleep (`25c03d76`).

The Q2 V1.39 `update.tar` matched upstream byte for byte (`e55d9d4ec28d`), and all 25 upstream
suites passed. V0D0m passed all 25 M1 gates. The port report classified 939 hooks, sites and
names. The new unported rows are in [m1plus-unported.md](m1plus-unported.md). `tools/check.sh
--full`: mypy, 2,011 unit tests, and the firmware host suite's 14,468 passed and 11 skipped. It
stopped at format violations in three files already present on staging (`patch/m1plus_nav_back.c`,
`patch/m1plus_nav_library.c`, `patch/m1plus_nav_touch.c`), so its dev-release and third-party stages
did not run.

Against V2001 (`work/release/2.0.0-m1.1/m1plus`), V0D0m changes 663 payload functions, adds 186
and removes 146 of 2,560. The device checklist for the next pass: the media walk, source Now
Playing with idle Back and the handoff between two card sources, Left, Centred and Centred 1.x in
both themes, Light Mode and Accent controls, a paused resume and a seek on the jack (the silent
preroll), the library's lists and the knob's defaults, and the App Store shelf.

## Upstream 2.0.5 sync

Merged 2.0.5 (`0d1c7bc9`) in `1d1cd708`, resolving 9 files with upstream's side and the M1 lines
kept as seams:

- `library_pages.c`: V2.3 loads `0xf001` directly and splits stock-loaded Albums with the new
  `coverflow_split`; `ringnav_cover_push` stays for V2.3's `COVER_PUSH` sites.
- `playback.c`: upstream's hashed resume lookup. `resume_cmp` and `resume_before` move into
  `m1plus_playback_subset.inc`, their last user.
- `np_lyrics.c`: upstream's tap-to-seek, with the M1's hold guard.
- `queue_menu.c`: Song Options before the M1's `qm_opening` wrapper; the `qm_search` resets stay
  off V2.3.
- `playlists.c`, `ui_loop.c`, `tools/build.py`, `test/patch.py` and `test_nav_playing.py` take
  upstream's changes beside the M1's lines.

The follow-ups:

- V2.3's Now Playing calls the shared `np_seek` that chapter and lyric seeks use (`d5c34365`), and
  pages slide over 200 ms as upstream's do (`e2392333`).
- The new `SHUFFLE_FILL` site is mirrored and classified unported (`f83b6be5`).
- A lyric tap took the scroll view's offset off a second time (`cea929cb`), which the V0D5m pass
  showed wrong; `42d47759` reverts it (below).
- The Q2's queue menu keeps upstream's chained `qm_choice = qm_search = 0`. The merge had split it
  into two stores in the other order, which q2compare caught (`08fe4213`).
- The M1 suites take upstream's new cases (`2c936cb6`), and the M1 copy of the emulator takes the
  stock queue load, `pill_row`, `memmove` and Yandex Music on the M1 shelf (`aced63cc`).

The Q2 V1.39 `update.tar` matched upstream byte for byte (`7c05717c6989`). V0D5m passed all 25 M1
gates, and the unit gate's 2,011 tests passed. The port report classified 941 hooks, sites and
names. The new unported rows are in [m1plus-unported.md](m1plus-unported.md).

Against V2001 (`work/release/2.0.0-m1.1/m1plus`), V0D5m changes 678 payload functions, adds 217
and removes 152 of 2,585. The device checklist for the next pass adds, to 2.0.4's: a tap on a
lyric line in full-screen lyrics after they have scrolled, chapter seeks, the 200 ms page slides,
Albums and a genre's lists on V2.3, and the queue menu's rows and pickers.

## The V0D5m pass fixes (Dec 19)

Findings A and B of the V0D5m pass (`work/sync/2.0.5-pass/findings.md`; C closed as intended), one
commit each on `fix/v0d5m-pass` from `e82c325a`; plan in `.plan/v0d5m-pass-fixes.md`.

| Finding | Commit | What it does |
|---|---|---|
| A lyric tap | 42d47759 | `lyrics_at` maps a tap through `widget_to_local` as upstream does, without the M1 block |
| B Go to's Back | 95ec651d | `m1plus_goto` keeps `album_page`'s and `albuminfo_page`'s class words and puts them back on close |

- **A.** V2.3's `widget_to_local` (0x66dd88) calls each widget's `get_offset` once, as upstream's
  AWTK does, so the shared code was right. The emulator's stand-in added a scroll view's offset
  twice, which hid the extra subtraction; it adds it once now, pinned to the one `jalr`. Scrolled
  taps landed as far above the finger as the lyrics had scrolled: in full screen, line 5 sought
  line 3 and line 4 found none.
- **B.** V2.3 has no `artistinfo_page`, so Go to Artist opens a second `album_page` with
  `{CLASS_ARTISTS, record}`. Its init copies `0xff01` into the page class word that the Albums
  list also uses (0x9812b0); back in front, Albums reloaded as the artist's albums. Go to Album
  did the same to `albuminfo_page`'s word (0x9812c0), `0xff11` becoming `0xff10`. The Q2 opens
  `artistinfo_page`, and Back goes artist, album, Albums, Library.

Dev build: `work/fix/v0d5m-fixes` = `V0DBm`, `update.bin` sha256 `12a7e978…`.

Gates: all 25 passed on `V0DBm` from 95ec651d, run from `work/gatetree`
(`work/fix/v0d5m-fixes-gates`).

Device checks: a tap on a line of full-screen lyrics after they have scrolled seeks that line;
Albums, an album, a song's Go to Artist, then Back three times reaches Albums and the Library; an
artist's album, a song's Go to Album, then Back returns to that album as it was.

Device check (Dec 20, V0DBm, shots `work/fix/v0dbm-check/`): all passed. Tell Me, paused with
line 4 lit after the follow: a tap on line 5 sought line 5, a tap on the lit line kept full screen
and sought it, a tap on line 4 sought line 4. Albums, Dedicated, Go to Artist, then Back went to
Dedicated, Albums at its scroll, and the Library. An artist's album kept its one-song list after
Go to Artist and Back, and after Now Playing; All Songs, Go to Album, then Back returned to All
Songs. Go to Album isn't offered on an album's own songs, so no tapped path puts it over an
artist's album; the emulator test covers that case. Albums showed placeholder covers for the
artist's three albums until scrolled, as the artist page did on the V0D5m pass. Screen Off and
the config are restored; the queue is now Tug Of War.

## 2.0.5-m1.1 (Dec 20)

The user (Dec 20): run the release book for 2.0.5. The release carries what `staging` had at 0bb61bd3:
the upstream 2.0.1–2.0.5 syncs and the V0D5m pass fixes, on stock V2.3.

**Changelog:** ba40efa2 replaced the unpublished 2.0.3-m1.1 entry (c8984b5e, never released) with
2.0.5-m1.1. It lists upstream's changes since 2.0.0 that run on the M1 Plus, the Soloify 0.0.3
package and its rollback note, and the Go to Back fix (95ec651d), since 2.0.0-m1.1 has the bug. It
keeps the "Not on the M1 Plus yet" bullet.

**Flash:** skipped, at the user's choice. The release build is V0DBm's code with only the changelog
changed, and V0DBm was device-checked on Dec 20. The M1 stays on V0DBm, which keeps q2remote, so
Network update can be tried against the published release.

**Package** (`tools/release_m1.py package`, from `work/gatetree` at ba40efa2, stock V2.3's ZIP,
`work/release/2.0.5-m1.1`, log `work/release/2.0.5-m1.1.log`): `V2051`. It built twice with
byte-identical `update.bin` (`582f6a24…`, 59,392,000 bytes). The release gates (peq, audit, patch,
boot, playback, m4b, faults, ldac) and `test/release_m1.py` passed; patch and boot took about 6 and
7 minutes. `source_sha256` is `6d7da549…`. The log's "Published:" line is from
`test/release_m1.py`, which fakes the upload.

**Released:** `staging` pushed (0bb61bd3 to ba40efa2). The draft was verified: one asset,
`update.bin`, downloaded back and compared, and GitHub's digest `sha256:582f6a24…` matches
`release.json`. It was published on Dec 20 (05:48Z) as Latest. The tag `2.0.5-m1.1` is ba40efa2,
and `main` moved from a52bfc9b to ba40efa2.

**Network update, end to end:** not yet run. The user will try it from V0DBm against this release.

## Upstream 2.0.6 sync

2.0.6 is structural: `patch/link.ld` moves the scratch area from `0xbf0000` to `0xc00000`, so its
build is flashed and device-passed before 2.0.7 is merged.

Merged 2.0.6 (`078df863`) in `99f15adf`, resolving the conflicts with upstream's side and the M1
lines kept as seams:

- `coverflow_home.c`: upstream's content height and Pinned App row; the M1's portrait
  `home_width` counts its rows into `home.content` as the Q2's does.
- `crossfade.c`, `headset.c`, `peq.h`, `peq_player.c`, `settings.c`: Night Listening, an
  hciplayer filter, stays off the M1 with Crossfeed. `headset.c` takes `BT_STATUS_CB` with
  `btmeta_link_changed`.
- `addon.c`: upstream's `.q2` icon path with the M1's Network row order.
- `coverflow.c`, `input_gates.c`, `marquee.c`, `np_bar.c`, `system.c`: Reduce Motion's wheel
  landing, the screen dim, `ringnav_detach_parent`, `card_rules_bar_moved` and Full Charge Once
  each before the M1's own seam.
- `home.c`, `library_lists.c`, `queue_menu.c`, `navigation.c`, `navigation.h`,
  `quick_settings.c`, `shortcut_pick.c`, `lyrics.c`, `visualizer.c`: upstream's changes beside
  the M1's lines.
- `tools/build.py`, `tools/ipod.py`, `test/bt_resample.py`, `test/hci_ao.py` and `test/patch.py`
  take upstream's hunks in the M1's layout.

The follow-ups:

- 2.0.6's `offsets.inc` names get their V2.3 values (`ddbc9f9e`), and the M1 build compiles and
  links (`0b906a7a`). The port report classifies the new hooks and sites (`5c9be2b8`), and the
  `build.py` changes the M1 doesn't take are ruled out in `tools/m1plus.py` (`66fbe01e`).
- Mono Audio's Off, Both, Left and Right show in the M1's row form (`1b3c850e`), and Home's Pinned
  App row stays hidden (`fa549090`).
- The Knob rows move to the end of the POD enum (`df5afec6`). The suites read that enum without
  its `#if`, so the M1's two rows in the middle put every later Q2 row two off; 2.0.6's Reduce
  Motion case was the first to read one and crashed q2compare. Settings save by name
  (`KNOB`, `KNOBDIR`), so stored values are kept.
- The M1 suites take upstream's new cases (`b218c939`): the Start Range row, eight Home rows with
  the whole-row fit, the App Store's `.q2/store` paths, `Q2_APP_DIR` launches, Home Tunnel and
  Music Sync, Mono Audio's four values and the accent cycle, with `not_ported` guards for the
  unported features below. The unit and fw copies follow (`de19bf6b`, `3d6874b1`), the latter for
  the App Store's records moving to `.q2/store/apps`.

The Q2 V1.39 `update.tar` matched upstream byte for byte (`797e2e71fc8c`). V0DKm passed all 25
M1 gates; the unit gate's 2,020 tests and the fw gate's 15,294 passed. The port report classified
953 hooks, sites and names. The new unported rows are in [m1plus-unported.md](m1plus-unported.md).

Against V2051 (`work/release/2.0.5-m1.1/m1plus`), V0DKm changes 596 payload functions, adds 161
and removes 12 of 2,733. The device checklist for the flash adds: boot and every page after the
scratch move; Home showing six whole rows with Pinned App hidden; Mono Audio Off, Both, Left and
Right; list positions kept; the accent cycle (Burgundy, Mountain Green); the Knob settings read
back after the enum move; the phone link's headset controls; the logo from `.q2`; and the card
apps: the store's files under `.q2/store`, and apps installed under 2.0.5 still shown as installed
and launching.

**Device check (V0DKm, Dec 21, q2remote):** no findings over q2remote. The build booted after the scratch move with
the Knob, Mono Audio, accent and Shortcut settings kept. Home showed its seven rows without Pinned App
and kept its place; Mono Audio cycled Off, Both, Left, Right; the accent cycled its eight 2.0.6 values.
On mount, Deck, File Browser and Podcasts moved into `.q2/apps` and every record into `.q2/store/apps`;
Podcasts and File Browser launched from there with their data, Soloify and Utilities from the card
root, and the App Store showed Deck with an update and File Browser installed. Screen Off was restored to 1 min.

By hand (Dec 21-22): the boot logo is V2.3's stock splash (now an unported row). With a headset
connected its buttons work, but the Bluetooth page shows only its toggle: no device list, no Q2 Pod
rows and no Headset Button Test (finding A, work/sync/2.0.6-pass/findings.md, to plan). Whether
2.0.5-m1.1 did the same is unknown.

## The V0DKm pass fix (Dec 22)

Finding A of the V0DKm pass (`work/sync/2.0.6-pass/findings.md`), one commit on `fix/v0dkm-pass`
from `8e82b4be`.

| Finding | Commit | What it does |
|---|---|---|
| A Bluetooth page | 3823b6ac | the Headset Button Test row sizes and places its own list_item on the M1, not the list |

- **A.** 2.0.6's Headset Button Test row (built in `ringnav_btrows` only with a headset linked)
  took its label's grandparent as the row: the Q2's label sits in a list_button inside a list_item,
  but V2.3's (`list_row_core`) sits in the list_item itself, so the grandparent was the Bluetooth
  list. Each build of the page resized the list to 78 px, leaving the toggle, and restacked it.
  On the M1 the row is now the label's parent, `BT_ROW_H` (64) high, after Q2 Pod's two rows
  (index 6); the Q2's row stays 78 high at index 8. A new `test/m1plus/patch.py` case links a
  headset and checks the list's size and place and the row's. `airpods_rows` climbs the same way;
  AirPods support is unported on the M1, so it never runs there.

Dev build: `work/sync/2.0.6-fixA` = `V0DLm`, `update.bin` sha256 `ffca6216…`.

Checks: a fresh build, `test/m1plus/patch.py` and q2compare passed on `V0DLm` (not the other gates:
one shared function changed).

Device check (Dec 22, V0DLm, by hand): passed. With a headset connected, Bluetooth shows the device
list, Resume on connect, Control Device Volume and Headset Button Test. The update was staged over
q2remote (config backup `/mnt/mmc/.q2/config-before-fixA.ini`); Screen Off stayed 1 min.

## Upstream 2.0.7 sync

2.0.7 is not structural. Merged 2.0.7 (`8f8246c3`) in `cfc9f43a`, resolving 15 files' conflicts with
upstream's side and the M1 lines kept as seams:

- `settings.c`: upstream's regrouped pages. The M1's Bluetooth rows move to `m1plus_nav_btrows.c`, and
  its Display, System and Playback builders follow the new helpers and `sysset_order`.
- `input_gates.c`: the Centre + Return gesture (`pair_input`) stays off the M1 with `chord_gate`.
- `headset.c`, `addon.c`, `tags.c`: `btmeta_refresh`, the `playernow` caps word and `ringnav_kana` on
  the Q2's side.
- `card_rules.c`, `coverflow_home.c`, `lyrics.c`, `now_playing.c`, `np_centred.c`, `usb_charge.c`,
  `visualizer.c`: upstream's changes beside the M1's lines.
- `tools/build.py`, `tools/ipod.py` and `test/fw/test_netupdate.py` take upstream's hunks.

The follow-ups:

- The M1's Appearance (`56594289`) follows 2.0.7's names: **Home Screen** opens Layout, Shortcut,
  Show Folder and Show Streaming, and **Show in Library** opens Apps, Games and App Store. The keys
  are as before, so saved choices carry over. Now Playing keeps one row: Left, Centred, Centred 1.x.
  Appearance stays on Display, and Reset Settings keeps its name.
- The Show in Library rows' labels (`64d2efcd`): 2.0.7 reads them through `locale_info_tr`'s hook,
  unported on the M1, so they were blank. The M1 suite's new case found it.
- The port report classifies the pairing prompt's two sites and the kana hook as unported.
- The M1 suites take upstream's new cases (`96fbf54b`): Start Selection, the Year ranking's row
  callback, Cover Flow's lower instruction ceilings and the settings pages.
- The unit gate compiles MIPS code with the plain clang (`fccee34d`): nixpkgs' wrapper keeps frame
  pointers, and 2.0.7's bluetoothd handler then outgrew its room in the test.

The new unported rows are in [m1plus-unported.md](m1plus-unported.md).

The Q2 V1.39 `update.tar` matched upstream byte for byte (`a70a6819782f`). V0DQm (`work/sync/2.0.7`,
`update.bin` sha256 `aa20a3be…`) passed all 25 M1 gates, run side by side from
one build: unit 2,023 tests, fw 15,502 (12 skipped), patch 2,312 scenarios. The port report classified
958 hooks, sites and names.

Against V0DLm (`work/sync/2.0.6-fixA`, on the device), V0DQm changes 107 payload functions, adds 42
and removes 6 of 2,769. The device checklist for the next flash:

- Appearance: Home Screen's Layout (Carousel hides Show Folder and Show Streaming), Shortcut, the two
  Show rows, and Show in Library's Apps, Games and App Store against the Library; earlier Hide choices
  kept, now shown the other way round; Now Playing's three layouts.
- System's order and Network Services; Bluetooth with a headset linked: devices, Q2 Pod's three rows.
- App Store: install, update and remove an app (the rollback code is new).
- Add to Playlist with several songs, a repeat of the same add, and Import Playlists' Importing….
- Start Selection to Add Selection to Playlist; Play Next with many songs while shuffled.
- Cover Flow: Sort by Artist, Year and Recently Added, spin and slant; Split Home's cover pan.
- The exact volume over the full-screen cover; lyrics and the visualizer.

V0DQm was flashed and checked over q2remote on Dec 22: the checklist passed but for one finding. By
hand, with a headset linked: Control Device Volume and Headset Button Test show on the Bluetooth
page, the headset's play/pause and track buttons work, and volume follows both ways (the test shows
no volume presses, as the headset sends a level, not a key). The finding, older than 2.0.7: a playlist
cover's hold → Import Playlists opens the Playlist page without the import prompt, as `pl_find`
finds only New Playlist on the M1. The page's own Import playlist row works.

## The V0DQm pass fix (Dec 22)

Finding A of the V0DQm pass (`work/sync/2.0.7-pass/findings.md`), one commit on
`fix/m1-import-playlists` from `5e9bcd4b`.

| Finding | Commit | What it does |
|---|---|---|
| A Import Playlists | e01a75f5 | a playlist cover's hold → Import Playlists clicks V2.3's own Import button, which asks |

- **A.** `pl_find` knew only New Playlist's row on V2.3's Playlist page, so `pl_due` had nothing to
  click for Import. It now takes the second row's button bound to V2.3's Import click
  (`PLAYLIST_IMPORT_ADDR`, 0x53fadc), and nothing on a page without it. The build checks that
  `playlist_seconditem_layout` binds that handler. A new `test/m1plus/patch.py` case runs V2.3's
  layout for real: the covers close and Import's button is clicked, with the art's builds stopped
  first; with no covers up, or no Import row, nothing is. It failed on the old code.

Dev build: `work/fix/m1-import-playlists` = `V0DTm`, `update.bin` sha256 `3af067b8…`.

Checks: all 25 M1 gates passed on `V0DTm`, and the Q2 `update.tar` is byte-identical to 2.0.7's.

Device check (Dec 22, V0DTm, q2remote): passed, no findings. A playlist cover's hold → Import Playlists
asks "Import Playlists?" once; Cancel leaves the library database's rows as they were, Previous closes
it as from the page's own row, and OK imports the test `.m3u8` and lists its playlist. The page's
own Import row and the hold's New Playlist still work. The test playlists and files were removed and
Screen Off restored to 1 min.

## Unported queue round 1 (Dec 22)

Crashes, data loss and security from [the unported list](m1plus-unported.md), on
`ports/unported-r1` from `16a22dfd`.

| Item | Commits | What it does |
|---|---|---|
| List | fd1d553b, 1a2f6ef6, fe9c0622, 6aa79c48 | the unported rows and the port report brought up to V2.3 and 2.0.7 |
| App Store and `.urls` | c4b837bd, fcb5c58c | a card app's `.urls` request is passed over, not a hang; no Themes tab |
| File names | 92f7b570, aa12a72d | card file names and CD titles can't run as commands |
| Covers | b79a878c, 4f9bcb2e, ed6a4555, 49202665, 0ec3c320 | very large pictures are made by ffmpeg, under a memory cap, one at a time |
| CD Ripper | 53218f34, 17daabad, 8dd29484 | names and replies from the CD databases stay in their buffers |
| Tidal, AirPlay | e02507dc, 321a64f9 | a URL too long for the player is passed over; only the receiver's cover names are taken |
| Battery | 9d2cdf2e | the queue and place are saved at the last battery warning |
| Play Next (G4) | 2bd4b491 | the replaced preload is closed, and not freed twice |
| Playlist Repair | a7f74919 | playlists and favourites find moved songs |
| Backup & Reset | 7e59a5a9 | settings export and import |

- **Covers took two builds.** On V0F7m a 3000 px progressive JPEG took ffmpeg over 77 MB of the M1's
  roughly 80 MB free: a 21 s stall, then a restart. A cover's ffmpeg now runs on one thread with an
  80 MiB address-space limit (`ff_capped`), and one ffmpeg runs at a time (`ff_turn`). On the M1, a
  2500 px progressive JPEG peaks at 64 MB of address space and a 3000 px PNG at 73 MB; a 3000 px
  progressive JPEG and a 3500 px PNG are refused in under 0.2 s. `toolsGetExternCover` no longer
  takes `back.jpg` in place of a cover too large to make.

Dev build: `work/unported/r1c` = `V0FIm`, `update.bin` sha256 `ba3a6c61…`.

Checks: all 25 M1 gates passed on `V0FIm`, and the Q2 `update.tar` is byte-identical to 2.0.7's.

Device checks over q2remote, Dec 22. On V0F7m: six file names that ran as commands on V0DTm did
nothing; Play Next left no file open over four rounds; a moved song and favourite were found again
after Scan music now; all 103 settings came back from an export; the App Store showed Apps and Games.
On V0FIm: the scroll past very large covers that restarted both earlier builds ran clean, with one
player process throughout, at least 38 MB available and never two ffmpegs, and Folder, Now Playing,
Home, Albums, Cover Flow and a playlist's 2x2 showed the right pictures or none.

Found on the way, not fixed: an Ogg file with very large artwork takes its full 10 s to give none each
time its row shows, and the list's other covers wait for it.

## Unported queue: the rebuilt libraries (Dec 23)

| Item | Commits | What it does |
|---|---|---|
| Tests | 15c8595a, b581be97 | the third-party suite runs on an M1 build, and checks BusyBox's links, the boot scripts and the player's SQL |
| Libraries | e916b88d | the M1 installs the Q2's 22 rebuilt files ([third-party.md](third-party.md)) |

- **HTTPS with a wrong clock works again.** 2.0.0-m1.1 dropped the code that stopped stock's curl checking
  certificate dates, as the Q2's rebuilt curl doesn't check them, but the M1 still had stock's. With the clock at 2020-01-01, the App
  Store's check failed on V0FIm and succeeds on V0FOm.
- **Room.** The rootfs image grows by 786,432 bytes and keeps 544,768 over `ROOTFS_FREE_MIN`.
- **A group shows its first song's text, not its last.** SQLite 3.55 picks the first row of a `GROUP BY`
  where 3.19 picked the last, on the Q2 too. An album of several artists can show another of them, and a genre
  another spelling. Its songs and ratings are the same.

Dev build: `work/unported/i9g` = `V0FOm`, `update.bin` sha256 `916852fa…`.

Checks: all 26 M1 gates passed on `V0FOm` (`thirdparty` is new), and the Q2 `update.tar` is byte-identical to 2.0.7's.

Device check (Dec 23, V0FOm): passed, no findings. Over q2remote: Wi-Fi scan, disconnect and rejoin;
HTTPS with the clock wrong; Update Local Music gives the same 492 rows; playlist import, Move Up/Down and
Repair Playlist from a list row's hold menu; covers, also the very large ones; two restarts. By hand: touch, knob and
buttons, a full power-off with the clock kept, Bluetooth, USB storage and USB DAC, the card out and in, and a new
Wi-Fi network. Tidal, AirPlay, lyrics and scrobbling are still to be checked on these libraries.

## Unported queue round 2 (Dec 24)

`ports/unported-r2`, then the first device pass's fixes on `fix/v0hcm-pass`.

| Item | Commits | What it does |
|---|---|---|
| Scrobbling | 67bc4b0b | Automatic Uploads and Private Session |
| Screen and charging | b25ef341, b52eae70, e9b6660a | the screen dims before it goes off; Full Charge Once |
| Library and Cover Flow | e49dac5e, bc2b2f23 | every Library row in Show in Library; Hide Duplicates and Log Failed Artwork |
| Appearance | 96cf0f10, 5759b8d8, 19d6c25b, 588f2da3, 5c821876 | its own page on System, Reduce Motion, settable Auto times |
| Home | 38433ecd, c6dfc966 | Sleep Timer as a shortcut; Pinned App |
| Playback, About | b72a8ad2, b4e3bafe | Playback's groups; Credits |
| Playlist Sort | 5a698d7e | by name or time added |
| Song Options | 575a959c, e6222847 | in Now Playing's ⋯, with Go to Artist by album artist |
| Labels | f38647a5, 32c78bd3, 55cf8e87 | confirm buttons say what they do; Previous closes only the rating popup |

The first pass, on V0HCm, found six faults, and the second, on V0HZm, two more:

| Fault | Commits | Fix |
|---|---|---|
| The knob on Power's timer worked the hidden list | 40db30f7, e8226524 | the Sleep Timer is a page of its own |
| No mark on the chosen row of Shortcut and Pinned App | 989c69b9 | V2.3's own check image |
| Now Playing's ⋯ showed no selection bar in Modern | 24ee6aaa, e48e1201, bf592040, 3f0523f8 | the rows' own fills and borders are cleared; the speeds get a frame |
| Long settings names were cut | 2a959876, 8dbe6e74 | they scroll when selected and end in "..." at rest |
| Previous skipped a track on Credits and under the volume display | ce3aa36b, b3652e70 | it is Back there, and closes the display first |
| Private Session's icon, Shut Down?'s OK, the slider pages' names | 310188dd, 1246e358, 1a3c2538 | as the pages around them |
| Power's first tap set Auto-shutdown | e64bb743 | hidden rows take no tap |

- **A hidden widget keeps its taps.** AWTK's hit test (V2.3 `0x6789d4`) takes a list's last enabled and sensitive child at the point,
  visible or not, and layout skips hidden rows, so they keep their old places. V2.3's hidden minute rows stood over the
  rows added to Power: with Auto-shutdown off, a tap on Charge Limit, Full Charge Once, USB DAC Charging or Battery History set it to 1, 3,
  5 or 10 minutes and asked nothing. ⋯'s hidden rows took Speed's and Download Album Lyrics' taps. The commit that put rows above
  V2.3's (`b30bcd52`) is in 1.9.9-m1.1, 2.0.0-m1.1 and 2.0.5-m1.1.

Dev build: `work/unported/gx` = `V0ICm`, `update.bin` sha256 `cd913907…`.

Checks: all 26 M1 gates passed on `V0ICm`, and the Q2 `update.tar` is byte-identical to 2.0.7's.

Device check (Dec 24, V0ICm): passed over q2remote. On a freshly opened Power, the first tap on each added row does its own job and
Auto-shutdown stays off; its question, minutes and switch work; Previous closes the volume display and then the page, and the song goes
on, on Resume Songs and Credits; ⋯'s speeds take a tap and its added rows' bars are whole; long names in Power, Display, Cover Flow and
Digital Filters end in "..." and scroll whole; Night Shift's Auto pages show their names; a Sleep Timer of 1 minute turned the player off.
On V0HCm, a 5 hour `.m4b` with 30 chapters and a 5000 px cover opened and jumped, with memory flat.
Not tried: Download Album Lyrics' tap, as it saves files to the card, and what needs a scrobbling, Tidal or AirPlay
account or device, or a CD drive.

## Upstream 2.0.8 sync

2.0.8 is structural: `patch/link.ld` moves the scratch area from `0xc00000` to `0xc10000`. V2.3 maps nothing past
`0xa15738`, so the M1 follows. Merged 2.0.8 in `e302b099`, with upstream's side and the M1 lines kept as seams:

- `queue_menu.c`, `now_playing.c`, `peq_ui.c`, `playback.c`: functions upstream split or moved take their M1 lines along
  (`np_bind`, `screen_rows`, `render`).
- `peq.h`, `peq_player.c`: the stereo stage (Stereo Width, Realistic Surround, Crossfeed) stays off the M1.
- `settings.c`: Show Both Ends, the keyboard rows, Stereo Width and Realistic Surround have no key on the M1.
- `library_lists.c`, `library_pages.c`, `navigation.c`: Hi-Res's Artists and Albums views stay on the Q2's side.
- `settings_backup.c` keeps the M1 file's one layout, and `tools/build.py` its hand-off to the M1's build.
- `addon.c`, `coverflow_albums.c`, `crossfade.c`, `input_gates.c`, `netupdate.c`, `np_bar.c`, `np_centred.c`, `np_lyrics.c`,
  `playlists.c`, `ratings.c`, `shortcut_pick.c`, `source.c`, `status_bar.c`, `tags.c`, `theme_engine.c`, `visualizer.c`:
  upstream's changes beside the M1's.

The follow-ups:

- `3703ff90`: the POD enum's Knob rows go back to its end, and the M1 stays off 2.0.8's Q2-only code. A preset saved on
  a Q2 plays with the M1's own output settings.
- `d7abcd5d`: USB storage's unmount waits for the card on the M1 too (`CARD_UMOUNTS`, `usbmode_page_init` at `0x547b00`). The
  five new hooks are classified, and the Wi-Fi transfer script's `update.bin` rewrite follows its new guard.
- `1cc57499`: `hires.c` opened a page path V2.3 doesn't have. The payload audit found it.
- `84d21a19`: the EQ page's Presets value ended under its row's chevron, at the Q2's 316 px.
- `11a595c5`, `f995fd98`, `73733fcc`: the suites. Upstream split `test/patch.py` into `test/scenarios/`, and `suitemerge.py` joins
  them for the M1's one file. The USB storage case runs V2.3's own branch.
- `0df36127`: `thirdparty`'s NTFS case runs with a private MIPS handler too, and the startup player's case is the Q2's alone.
- `02be66fd`, `93c9be0d`: the dev shell gains cmake, for the rebuilt libjpeg-turbo, and ffmpeg, for its test.

The App Store's icons and the rebuilt ntfs-3g and libjpeg-turbo come to the M1 with the shared code. The new unported
rows are in [m1plus-unported.md](m1plus-unported.md).

The Q2 V1.39 `update.tar` matched upstream byte for byte (`a7b690df4dcb`). V0IUm (`work/sync/2.0.8`, `update.bin` sha256
`97de0090…`) passed all 26 M1 gates from one build, `patch` with 2,722 scenarios. Two needed a second run: `boot`,
where a list's scrollbar was still fading while ten gates ran at once, passed alone, and `thirdparty` passed once its new
cases fitted the M1 and this host.

Against V0ICm (`work/unported/gx`, on the device), V0IUm changes 300 payload functions, adds 92 and removes 10 of 2,926.
The device checklist for the next flash:

- The update itself, then settings, ratings, playlists and logins as before.
- USB storage in and out, also with a song playing and with Cover Flow making art; the card is back afterwards.
- App Store: icons beside the names, also offline; install, update and remove an app; Update All.
- Now Playing: opened again through Go to Artist and Go to Folder, then back; long album, genre and folder names on the
  info page; the cover's flight between Cover Flow and Centred; the volume display over the cover.
- EQ: Presets lists the saved ones first and plays one at once; save, import and export a preset; EQ per Output.
- Library: Most Played, Era's Play All, Hi-Res, album sorting; Scan music now with the card in.
- A playlist's More… after making a new playlist; a song removed from a restored playlist queue.
- A long track's place after a power-off; Boot to Rockbox; covers from a progressive JPEG.
- Bluetooth: a headset's volume with ReplayGain on; the page with a headset linked.
- Wi-Fi transfer: an upload, and one with USB storage connected halfway.

Device check (Dec 25, V0IUm): passed over q2remote and by hand, with four faults, fixed below. The cover's flight between
Cover Flow and Centred, on the list above, is Classic's alone and off on the M1. A 3000 px progressive JPEG shows the stock
picture, as very large covers do by design; a 2000 px one shows. Boot to Rockbox wasn't tried, as the M1 has no takeover app.

## Fixes from the 2.0.8 device pass (Dec 25)

| Fault | Commits | Fix |
|---|---|---|
| Play/Pause held on New, Import or Export playlist crashed the player, in every release since 1.7.0-m1.1 | 564018b1 | the hold tests for a row with no name |
| Delete Song on a playlist's queue took the song from the library | a531dff6, d71f0d27 | it leaves the playlist, and the library only when its file goes too |
| Delete Song on the Favourites queue did the same | 4feccecb | it leaves Favourites |
| The first Now Playing kept the old song after a second one closed | c0d629e9 | the M1 binds its own foreground handler, which also keeps a paused seek's target on the bar |
| Long names on the info page didn't scroll | aee7d9a7 | a check once a second while the page is in front and lit |

- **V2.3's `delete_playqueue_file` (`0x4e4d08`) has neither of V1.39's branches**, for a playlist (class `0xff13`) and Favourites
  (`0xf00a`). Its one library call goes to `m1_delete_playing` (`PLAYLIST_DELETE`), which adds both.
- **A playlist's rows hold its number where a library row holds its disc.** `card_tags` wrote a song's disc over it when its record
  had no album. The M1 leaves it alone now, and marks the number in the saved queue. A queue file without the mark
  names no playlist, so Delete Song there takes the song out of the queue only.
- **As on the Q2:** a playlist shuffled from its hold menu, and Favourites played from Cover Flow, are plain song lists, whose Delete
  Song means the library. After a restart, a song added to a playlist's queue counts as the playlist's.

Dev build: `work/unported/vfinal` = `V0JBm`, `update.bin` sha256 `f94643e3…`.

Checks: `patch`, `playback`, `natural`, `audit`, `unit`, `ports`, `build.py` and `q2compare` passed on `V0JBm`, and the Q2 `update.tar` is
byte-identical to 2.0.8's. The other gates run at the end of the unported queue's round 3, which has the device check too.

## Unported queue round 3 (Dec 26)

`ports/unported-r3`, on upstream 2.0.8.

| Item | Commits | What it does |
|---|---|---|
| Labels | 6337f3f0 | three settings names show whole |
| Tidal | 50209221 | three requests go over https |
| Volume | 71e2be75 | software volume keeps ReplayGain and the EQ |
| ReplayGain | d84d1a2b | read from more MP3s' ID3v2 tags |
| Show Both Ends | d3f05783 | the start and end of a long name, off by default |
| Library scan | 371a7328, a78adb62, f8435474 | each folder listed once, without stock's waits |
| Order and dates | 27158dde, 192c8457, 694c9d93 | Chinese, Japanese and Korean names after Z; full release dates |
| Quick scan | eab57dd5, acc65195 | Scan music now reads new and changed songs; Full scan reads all |
| Albums | 17f875ed, fc4745bc, a8e932a6 | albums past the 512th, Sort, Recently Added: Albums |
| Hi-Res | a51ab747 | opens at its artists, albums or songs |
| Speed | 4c2d4d18, 913a62ad, 51a1b3fd, 42488f73 | drawing, kana in file names, the shuffle pool, folder sorting |

Device check (Dec 26, V0KIm): passed over q2remote and by hand, with the four faults below. On the card's 492 songs the first Scan music now
took 7.37 s, against 9.19 s on V0IUm, Full scan 4.94 and 4.78 s, and a Scan music now after them 1.31 s.
Channel Balance has no effect on Bluetooth, as V2.3 skips it there, so the changelog no longer claims it.
Not tried: Tidal, for want of an account.

| Fault | Commits | Fix |
|---|---|---|
| After the queue had ended, Now Playing's heart emptied but the song stayed in Favourites | f773f39f | V2.3's `manage_myfav` no longer refuses a stopped player |
| All Songs' letter strip landed four or five letters early, in every release since 1.7.0-m1.1 | 55b43ed6 | its handler counts from the status bar, not from the hidden title bar |
| Long messages were cut off in their box | 91dc3f33 | the message is a label that wraps |
| Minimal's Library mixed greys and colours | c396ecb9, e9ef6385 | V2.3's own ten discs count as category icons |

Dev build: `work/unported/kfinal` = `V0KVm`, `update.bin` sha256 `2174ca99…`.

Checks: all 26 M1 gates passed on `V0KVm`, and the Q2 `update.tar` is byte-identical to 2.0.8's.

Device check (Dec 26, V0KVm): passed over q2remote. With the player stopped at the end of Favourites, the heart and the hearts picker change
My Fav each time; the strip lands on every letter tried but T, and in Hi-Res's list too; a long message reads whole, in dark and Light, and a short
one stays on one line; Minimal's Library is grey, dark and Light, and Modern's keeps its colours.

- **T on the strip jumped near the top** when a song like "The 1" was in the library. The list skips the article, so it sorts under 1, but V2.3's
  stored initial for it is T, and `getsidebarbyoffset` (`0x4d9d10`) takes the first song with that initial. `ringnav_strip_initial` now
  gives such a title the letter after its article.

Dev build with that fix: `work/unported/sfinal` = `V0KXm`, `update.bin` sha256 `d1f2700d…`. All 26 M1 gates passed on it, and the Q2 `update.tar` is
byte-identical to 2.0.8's. Device check (Dec 26): passed over q2remote. In All Songs every letter tried lands on its first song, T and `*` included,
and in Hi-Res's list C finds "The Clear Blue Sky".

## 2.0.8-m1.1 (Dec 26)

The upstream 2.0.6 to 2.0.8 syncs, unported rounds 1 to 3 and their device-pass fixes, on stock V2.3.

**Changelog:** `b969f213` opens the entry with the `.q2` move, the first full scan and the 2.0.6 to 2.0.8 changes the entry had missed, and ends it
with what no device has tried and what the M1 doesn't have yet.

**Package** (`tools/release_m1.py package`, from `b969f213`, stock V2.3's ZIP): `V2081`, built twice with a byte-identical `update.bin`
(sha256 `f8b82c47…`, 60,354,560 bytes). The nine release gates and `test/release_m1.py` passed.

**Released:** the draft's asset was downloaded back and compared, and GitHub's digest matches. Published as the latest release; `main`, the tag and
the release commit are `b969f213`.

**Flash:** not before publishing, at the user's choice. Only docs differ from V0KXm, which passed its device check the same day. V0KXm takes any
release's tag, so the M1 gets this one through Network update.

## Upstream 2.0.9 sync

2.0.9 isn't structural. Merged in `d5632715`, with upstream's side and the M1 lines kept as seams in `addon.c`, `coverflow_home.c`,
`navigation.h`, `peq.h`, `settings.c`, `tools/build.py` and two test files.

The follow-ups:

- `968c1050`: **Refresh Cover Flow** leads Cover Flow's settings, as on the Q2. **Pinned App** offers All Apps, App Store and None before the
  card's apps; Games is left out, as from Shortcut, and both open as full pages, as V2.3's Home has no list for them. Split Home's backdrop
  takes `box_filter`'s new columns. `m1plus_typing.c` stands in for `typing.c`, and Shortcut Gesture's stereo choices stay off with it.
- `1a924eb6`: the suite's own cases for Cover Flow's touch menu and automatic uploads.
- `c68d38af`: 2.0.9 stops automatic uploads with Wi-Fi switched off (`g_wififlag`). The M1 build had no alias for V2.3's `wififlag`, so the
  payload read a zero stub and would never have uploaded. The `patch` gate found it on `V0L3m`. No other line 2.0.9 adds reads a stub.

The M1 gets these with the shared code: **Random Album** in Cover Flow's hold menu, more cover file names, holding **Shortcut** or **Pinned App**
on Home to change it, Split Home keeping a cover the next song shares, Private Session keeping listens out of Most Played, and no uploads
with Wi-Fi off.

The Q2 V1.39 `update.tar` matched upstream byte for byte (`101d3ee291f3`). V0L4m (`work/sync/2.0.9`, `update.bin`
sha256 `e5305035…`) passed all 26 M1 gates from one build, `patch` with 3,013 scenarios. Not flashed.

Against V0KXm (`work/unported/sfinal`), V0L4m changes 145 payload functions, adds 29 and removes 2 of 2,997. Its system image leaves
430,080 bytes under the build's cap, and its payload 50,200 bytes under `SCRATCH`.

The device checklist for the next flash:

- Cover Flow: Random Album from a hold by key and by touch; an album whose cover is `front.jpg`; Refresh as the first row.
- Home: hold Shortcut and Pinned App; pin All Apps and App Store, open each and go back; Split's cover across an album's songs, and a
  change of cover, in dark and Light.
- Private Session on for part of a song: Most Played doesn't count it.
- The volume display over Now Playing, turned quickly both ways.

## Upstream 2.1.0 sync

2.1.0 isn't structural. Merged in `866d70c8`, with upstream's side and the M1 lines kept as seams in `coverflow_home.c`, `home.c`,
`navigation.c`, `peq.h`, `peq_player.c`, `peq_ui.c`, `settings.c`, `settings_backup.c`, `ui_loop.c`, `tools/build.py` and `internals.md`.

The follow-ups:

- `04a65775`: `m1plus_sound_panel.c` stands in for `sound_panel.c`. A card theme's `playing bar` leaves the M1's Now Playing pages alone.
  **Export Settings** asks before it replaces a backup: 2.1.0 moved that question into the part of the export that the M1 leaves out, so the
  merge had lost it. The `patch` gate found it on `V0L5m`. Comparing the code the M1 compiles before and after the 2.0.9 and 2.1.0 merges
  found no other line lost.
- `f4e53989` and the commit after it: the suite's store list with Surfadelic, and an export whose settings can't be read, which now fails
  before it asks.

The M1 gets these with the shared code: steadier side covers in Cover Flow, and joining Wi-Fi networks secured with WPA3 only. The rebuilt
`wpa_supplicant` is the Q2's. V2.3's app has V1.39's Wi-Fi strings, and its `rtl8733bs.ko` (5.14, the Q2's 5.15) has the external SAE calls
the patch relies on. Smart Width, Dynamics and the DSP Panel are [unported](m1plus-unported.md). No line 2.1.0 adds reads a stub.

The Q2 V1.39 `update.tar` matched upstream byte for byte (`a2fc32278f2e`). V0L6m (`work/sync/2.1.0`, `update.bin`
sha256 `c87cf491…`) passed all 26 M1 gates from one build, `patch` with 3,013 scenarios after the suite's last fix. Not flashed.

Against V0L4m, V0L6m changes 73 payload functions and adds 13 of 3,010; against V0KXm on the device, it changes 196, adds 42 and removes 2.
Its system image leaves 425,984 bytes under the build's cap, and its payload 45,576 bytes under `SCRATCH`.

The device checklist for the next flash, with 2.0.9's:

- Cover Flow scrolled slowly and flicked: side covers steady, no slower than before.
- Export Settings with a backup on the card asks first; Cancel keeps the old one.
- Wi-Fi: the saved network joins after a restart; a WPA3-only network joins from the list and again after a restart.
- EQ: a preset saved before the update loads and plays as it did.

## Upstream 2.1.1 sync

2.1.1 is structural: `patch/link.ld` moves the scratch area from `0xc10000` to `0xc20000`, 64 KiB more for the payload. V2.3 maps nothing
past `0xa15738`, so the M1 follows. Merged in `cae5c06e`, with upstream's side and the M1 lines kept as seams in `library_lists.c`,
`navigation.c`, `peq.h`, `peq_player.c`, `playback.c`, `setting_edit.c`, `tools/build.py` and `scenarios/app_store.py`; `README.md` keeps the M1's.

The follow-ups:

- `9a50095d`: what the merge alone would have broken on the M1, and what it had to follow by hand.
  - Cover Flow's new cover loader bounds each cover by `NP_CENT_ART`, a placeholder 0 on the M1, so every cover would have been blank. The
    `patch` gate found it on `V0LBm`; it is now the texture's 160.
  - The scan message reads V1.39's whole-scan flag at every page paint. The M1 has only a placeholder address for it, so the player would
    have crashed. Its reads are left out.
  - The Library's first row is **Search**, as upstream's, in the M1's own page.
  - The previous queue's files are cleared at start, an exported playlist takes a name the card accepts (`M3U_NAME_CALL`), and the M1's own
    Sleep Timer keeps its walk to the switch's row.
- `4f6f4dce` and the commit after it: the suites' cases for 2.1.1, and the QEMU walks a row lower in the Library.

The M1 gets these with the shared code: **Restore Previous Queue** in Now Playing's hold menu, Play Next and Add to Queue kept over a restart in
queues of up to 65,536 songs, Previous and Next along the listening history under Shuffle, sharp covers in Cover Flow, no thump on an EQ
change, and Japanese names corrected by **Scan music now**. The first scan after the update reads every song again. Sleep Timer's list, Search's
categories by button, the headphone mute under Receive Audio and "Reading folders…" are [unported](m1plus-unported.md).

V2.3's `mclLoadPlayList`, `mclStartPlayer`, `home_page_init` and `playing_page_init` were read against what the restored queue asks of them, and
fit. That is from the code; the device pass is the test.

The Q2 V1.39 `update.tar` matched upstream byte for byte (`745e7af786e2`). V0LDm (`work/sync/2.1.1`, `update.bin`
sha256 `bf589cc1…`) passed all 26 M1 gates from one build, `patch` with 3,013 scenarios after the suites' last fixes.

Against V0L6m, V0LDm changes 139 payload functions, adds 49 and removes 5 of 3,054; against V0KXm on the device, it changes 300, adds 90 and
removes 6. Its system image leaves 417,792 bytes under the build's cap, and its payload 96,328 bytes under `SCRATCH`.

The device checklist for the flash, with 2.0.9's and 2.1.0's:

- Restore Previous Queue: play an album, then another; the row brings back the first at its second. The same with Shuffle on, and with
  Memory Playback off. The row is gone after one use and after a restart.
- A queue with Play Next songs survives a restart: the song, its second, the order and the picks. The same with All Songs playing.
- Shuffle: three songs on, three Previous, three Next: the same songs each way.
- Library: Search is first and opens V2.3's Search, back returns to the row; the knob's order through the rows.
- Cover Flow: covers show at once and sharp, from Home, from a row and back from an album; the frame rate as before.
- Scan music now: the first reads every song and ends; the second is quick. Playlists and My Fav are unchanged.
- EQ: change presets while playing: no thump. Export a playlist named with `?`.
- Sleep Timer by the knob: hour, minute, the switch's row.

### Device pass, Dec 26

V0LDm, over q2remote. These passed: the restored queue, its song and its second, also with Shuffle on and with Memory Playback off, its row gone
after one use and after a restart; a queue with a Play Next pick over a restart; Previous and Next under Shuffle; the Library's Search row; Cover
Flow's covers and **Random Album**; **Scan music now** (492 songs in under 9 seconds, the library's tables identical before and after); the Sleep
Timer by the knob; Export Settings' question; Pinned App's list from a hold. Two findings, both fixed:

- **A, the title after a restore** (`c2fdae46`). Now Playing kept the other song's title and artist until the next track. The restore now sets
  `force_refreshflag`, as a pick in View Queue does.
- **B, a crash in DLNA** (`f13460f4`). The player crashed once on a play mode change and the M1 restarted. V2.3's `libdmr_notqplay.so` clears its
  stop flag only in the receiver's loop. With the flag left set, the next start frees the receiver at once and the library still says it is ready,
  so the next play, pause or play mode notice calls freed memory. A start that fails leaves it so once the link drops again; what left it in the
  crash wasn't seen. `m1plus_dlna.c` clears the flag before each start, and `DLNA_START` starts nothing without an address, as on the Q2.

The fault was reproduced on V0LDm by setting the flag while DLNA was stopped: after the rejoin both of the library's callbacks pointed outside its
code. V0LHm (`work/sync/2.1.1-fix`, `update.bin` sha256 `d8c99cf7…`) passed the same 26 M1 gates as V0LDm, `media` on a second run alone after
a capture taken mid-gesture under load. Against V0LDm it changes 2 payload functions, one of them About's version, and adds 1. On the device,
V0LHm keeps both callbacks valid through the same test and four play mode changes, and a restore shows the right title and artist.

By hand on V0LHm, all good: no thump on an EQ preset change while playing, a song resuming at its second after a power-off, Cover Flow's feel, and
the volume turned on Now Playing. No WPA3-only network was at hand, so that is under
[feedback welcome](m1plus-unported.md#untested-on-a-device-feedback-welcome). Private Session and exporting a playlist named with `?` weren't tried.

## Unported queue round 4: card-app capabilities, Dec 26-27

The words a card app asks for that the M1 didn't offer, with Tidal's cache moved up from round 7 because both ride on V2.3's Tidal worker. Each
item was written on its own and its diff read before the next began; the URL queues and the Tidal cache were each read by a second reviewer too.

| Item | Commits | What |
|---|---|---|
| Pre-releases on dev builds | `507a8899` | A `--dev` build's Network update takes a pre-release too, and `release_m1.py` uploads one and promotes it. Release builds see full releases only |
| Synced music | `7856ec7d`, `bb9ecccf` | `library`: an app's sync updates the library by itself. The scan dialog is looked up by V2.3's name |
| Browsing pages | `d9e795db` to `d3bb91fd` | `sections art window field more fieldtext places typing`, and stations. `m1plus_typing.c` is gone: the shared code finds V2.3's keyboard |
| Cover Flow for apps | `0e574820`, `1f9c3e10` | `covers coverat options playernow`. An EQ band's Frequency and Q open the keyboard on its digits |
| URL queues | `42307413` to `492e6660` | `urls now wake fav`, on V2.3's Tidal player. A song without a cover's address shows the placeholder, or its own art from the card |
| Tidal cache, Downloads, sort | `30eeeaf5` to `19fc2520` | Played songs kept, Tidal Downloads under Streaming, Download Playing Songs. A skipped song's worker can no longer change the next one's state |
| Bluetooth and secrets | `e70e7fc8`, `37e529b7` | `bt` and `secrets` |
| The end of a song | `2d1aa370` | `START_MUTE_CALL` sat on a branch the M1's player type (always `0xf`) never takes; it is now at `0x5d7134` |

Two things were left out. Kept Tidal FLACs have no cover: where the Q2 gets a file from Tidal's image id wasn't settled. And **Remove**, after the
logins are in a secrets app, takes off whatever `scrobble.ini` holds at the press, so a file changed while the question is up can lose newer
logins; the Q2 has the same code.

V2.3's hciplayer prints each address it opens. On a dev build that reaches `/tmp/q2-demo.log`, and after a crash `q2-crash.log` on the card, so a
signed Tidal address can be in it. This was so before the round.

V0MXm (`work/sync/r4`, `update.bin` sha256 `6f180aad…`) passed all 26 M1 gates, `patch` with 3,184 scenarios. `media` failed first because Tidal
Downloads moved Streaming's rows down under the walk's taps; the walk now opens that page too (test only, the same build). The Q2's `update.tar` is
byte-identical to 2.1.1's (`745e7af786e2`). Against V0LHm on the device it changes 39 payload functions, adds 32 and removes 2 of 3,085. Its payload is
1,094,904 bytes, 84,744 under `SCRATCH`.

### Device pass: V0MXm, Dec 27

Over q2remote and by hand, with Bandcamp, SomaFM, Upcoming, Internet Radio, Subsonic (on Navidrome's public demo), Pocket and small test apps
installed for it. No crash or freeze.

Passed: the endings of songs, by ear; streams from an app's queue, their titles and covers, and a local song tapped over a loading one,
10 times of 10; a queue mixing card and streamed songs; Wi-Fi lost and Play after it; sections, covers and long lists; an app's Cover Flow, its hold
menu and Previous in both Knob modes; an app's library update, places and heart; Vault asked and answering; an app following Bluetooth, from Quick
Settings and at a boot; the DLNA receiver after a scan and a Wi-Fi drop; Tidal Downloads' order and switch.

| Finding | What | Cause |
|---|---|---|
| A | Advanced EQ's Frequency and Q open the keyboard on letters in 5 of 6 tries; the one that opened on digits added to the value | Not settled: `peq_ui.c` `numbers()` gives up 20 tries of 16 ms after the focus |
| B | In the last third of a second of a library scan, Centre turns the screen off and Previous skips a song | The dialog's key guard ends before V2.3's 1 s sleep does |
| C | In an app's page opened from Now Playing's ⋯, the last row with a cover is cut | Rows with covers are 78 px, in a list 192 px tall |
| D | With Shuffle off, an app's Play Next turns on Q2 Pod's album order | `addon_player.c` `playnext`; the Q2 has the same code, so it waits for a real Q2 |
| E | A streamed song's lyrics from its app never show | Not settled |
| F | A station's heart doesn't show | `source.c` names `play_fav` and `play_unfav`; V2.3 has `p_fav` and `p_unfav` |
| G | After an app's Cover Flow closes, its list's back arrow does nothing until a row has been opened | Not settled |
| H | Now Playing shows the last local cover for a DLNA track (BubbleUPnP) | The cover's address is cut to 255 characters, the phone answers with an error page, and V2.3's finder takes `/tmp`'s next picture for it |
| I | With the screen at 180°, the knob moves through lists the wrong way | Not settled |
| J | With the screen at 180°, the back arrow's touch area is at the bottom right | `m1plus_nav_back.c` `chevron_input` reads the panel's coordinates unturned |

Not run: importing an older settings backup, an app following Bluetooth through a standby, and a Bluetooth keyboard. The Tidal checks wait for an
account. A station's volume over Bluetooth can't be checked, as Bluetooth turns Wi-Fi off.

### The device pass's fixes, Dec 27

Each finding but D was traced before its fix. Four more faults came up on the way: Done in the EQ, the held touch at 180°, unchanged boxes and the
missing-art picture. K, below, was only read in the code.

| Finding | Commit | Cause and fix |
|---|---|---|
| G | `cd5a46d4` | V2.3's forced close (`0x695ed8`), unlike V1.39's, doesn't tell the window under it that it is in front, so the list had no key target. `m1_front_again` sends V2.3's own foreground event |
| J | `49f056ae` | The input hook sees the panel's point, before V2.3 turns it. `screen_point` turns it for the back arrow and the status bar's play button |
| I | `c805a434` | V2.3 swaps the knob's keys at 180° in its own handlers, after the payload's. `KNOB_UP_KEY` and `KNOB_DOWN_KEY` do it for lists, both scrubs and the Auto time pages |
| H | `a7607ca5` | V2.3 takes a server's error page for the picture, and its finder then took the folder's next one. `m1plus_online_cover` reads the one file, and only a JPEG or PNG |
| H | `50bd0a77` | `libdmr_notqplay.so` cut a cover's address at 255 characters. `dlna_cover_address` lets it have 1023 and gives demo's two callers the room, both or neither |
| E | `ffd2ebc9` | The app's lines were loaded, but V2.3's lyrics page draws none for a streamed queue (`LYRIC_GATE`, `0x53bf88`). A streamed song's lyrics now load as it is asked for, so the last song's go at once |
| A | `ca0c5a75` | V2.3's edit reports a change at every blur (`0x630984`), and a tap ends in one, so the page was drawn again over the keyboard's edit. V2.3's Done reports none, so a typed Frequency or Q was never saved: the edit takes Done's own event |
| A's cause elsewhere | `6e5a1529` | The same false change left **Rename a preset** at a tap, and sent a card app's filled box (`edit_unchanged`) |
| F | `c554d42b` | `source.c` names `ICON_FAV` and `ICON_UNFAV` |
| B | `5c68cb14` | On a dialog the knob's press stays Power and Previous isn't Return, so the end guard missed both. `m1plus_nav_scan.c` takes every key until the dialog has gone, by the key's own time |
| C | `be998a7a` | `page_row_height` gave every row 64 px. A taller one keeps its height |
| J's cause elsewhere | `e26161d9` | At 180°, touch and hold, and a press outside the hold menu or the rating picker, read the unturned point |
| Missing art | `7efc038f` | The image lacked `default_album_flow`: Cover Flow filled a missing cover grey, and an app's page showed none |

**K, not fixed:** by the code, Previous and Next are exchanged at 180° while a source with its own player has them (`media_key`, before V2.3's swap).
Podcasts was right on V0MXm, so the other apps are to be tried first.

V0NQm (`work/sync/r4b`, `update.bin` sha256 `4d733b12…`) passes all 26 M1 gates, `patch` with 3,265 scenarios. Two failed in the first run. The
host Tidal check in `q2compare` lacked a stand-in for the lyrics load (`e8d678b9`, test only). `media` caught Pull to search mid-gesture and passes
on the same build in three more runs. The Q2's `update.tar` is byte-identical to 2.1.1's (`745e7af786e2`). The payload is 1,096,520 bytes.

### Device passes: V0NQm and V0NZm, Dec 27-28

V0NQm, over q2remote and by hand, with Bandcamp, Internet Radio and SomaFM. These passed: the back arrow after an app's Cover Flow, in both Knob
modes; a streamed song's lyrics; the EQ's Frequency and Q and the Rename box; a station's heart, in Light Mode too; an app's last row with a cover;
the picture for a missing cover; DLNA covers from BubbleUPnP; the knob and touch at 180°. K was real, B was only partly fixed, and two more came up:

| Finding | Commit | Cause and fix |
|---|---|---|
| Keys in the last second of a scan's dialog still acted | `4945b1f0` | V2.3 gives a key press no time (`input_thread_run`, `0x63c070`), so the guard's comparison never matched. `scan_gone` marks the keys waiting in the main loop's queue as the dialog closes, and a key still held is dropped at its release |
| Previous during a scan, with **Knob: Navigation**, played the song before | `a4956535` | The guard began at the scan's end. Back now sets V2.3's `SCAN_STOP`, as **Cancel** does |
| K: side buttons exchanged at 180° in SomaFM and Internet Radio | `509366ed` | `side_key` turns them before `media_key` and `priority_key`, so the App Store's and Search's tabs and the time fields follow too |
| Home's **Now Playing** and a held Previous opened the last song while a station played | `0e8372d9` | `source_open_current` asked only for a source's own status. It now opens the station's page |

After **⋯** on an app's song, Now Playing's back arrow goes to Streaming, not the app's list. That is by design ([internals](internals.md#card-apps)).

V0NZm (`work/sync/r4c`, `update.bin` sha256 `20f25ac8…`) passes all 26 M1 gates, `patch` with 3,272 scenarios and `media` on a run by itself. The Q2's
`update.tar` is still byte-identical to 2.1.1's. On the device all four fixes pass: Centre, Previous, Next, Play/Pause and the knob 0.7 to 0.95
seconds after a scan's end do nothing and work afterwards; Previous stops a running scan; the station's page opens from Home, a held Previous and a
held back arrow; and, by hand at 180°, the side buttons are right in Now Playing and in the apps' own players.

Not run: the card pulled during a scan, importing an older settings backup, a card app's filled box, a cover arriving after the disc picture, and an
app following Bluetooth through a standby. The last needs Auto-standby, which its own prompt warns may leave the M1 Plus unresponsive.

## Upstream 2.1.2 sync

2.1.2 isn't structural. Merged in `03fa32f9`, with upstream's side and the M1 lines kept as seams in `addon.c`, `coverflow_home.c`,
`mp3_gapless.c`, `peq.h`, `peq_player.c`, `settings.c`, `settings_backup.c`, `status_bar.c`, `video.c`, `visualizer.c`, `tools/build.py`,
`docs/internals.md` and the suites; `README.md` keeps the M1's.

The follow-ups:

- `79711fe3`: what the M1 had to follow by hand.
  - V2.3's `hciplayer` has the four new sites at its own addresses: the mark a seek sets (`SEEKED`, `0xb11f60`), the volume filter that takes
    floats (`VOLUME_FLOAT`), the rounding to 16 bits (`PCM16`, `PCM16_SCALE`) and `swr_init`.
  - 2.1.2 marks a saved queue's row that isn't the playlist's own. The M1 keeps a mark of its own on the saved number, so every row would have
    differed and lost its playlist at a restart. The check leaves the M1's mark out. The `playback` gate found it.
  - `m1plus_glass.c` stands in for the glass controls, Blur and the album header, which are drawn for the Q2's 375 x 320.
- `b8d658b1` and the commit after it: the suites' cases for 2.1.2. The M1's Bluetooth seam now expects 17 frames short at the very end, where the
  32-tap resampler keeps its last input; the change between two songs is still exact.

The M1 gets these with the shared code: Bluetooth's treble at 48 kHz, a level at every volume step on Bluetooth and USB, EQ peaks turned down
where they clipped, filters cleared by a seek and a late next song, Previous to a Play Next song within its shuffle round, a playlist queue's added
songs kept apart from the playlist after a restart, no pause from headphones that aren't playing, Era's Play All over disc folders, 64 KB lyrics,
accented station titles, chapters in a long file, and retried downloads. Blur, Full Cover, glass, Show Action Covers, the album header and the
card apps' `dsp` request are [unported](m1plus-unported.md).

The Q2 V1.39 `update.tar` matched upstream byte for byte (`ff217f5f8712`). V0O7m (`work/sync/2.1.2`, `update.bin`
sha256 `356ca8cc…`) passed all 26 M1 gates from one build, `patch` with 3,274 scenarios. `media` and `q2compare` needed a second run: Pull to
search was caught mid-gesture, a Q2 player case ran late beside the other gates, and the `mp3` suite read an address by its old name. Not flashed.

Against V0NZm on the device, V0O7m changes 274 payload functions, adds 39 and removes 2 of 3,130. Its system image leaves 397,312 bytes
under the build's cap, and its payload 73,160 bytes under `SCRATCH`.

The device checklist, for the next flash:

- Bluetooth with **Control Device Volume** off: volume 1 is heard, and each step from 2 to 49 changes the level.
- Seek in a song on Bluetooth and on the jack, with EQ on: no old sound at the new place.
- Two songs in a row over Bluetooth at 48 kHz: no gap or click.
- A playlist's queue with one song added: after a restart, removing that song leaves the playlist as it was, and a song of the playlist's own still
  has **Delete**.
- A loud song with an EQ boost: no distortion.
- **Era → Play All** and a long lyrics file.
- Bluetooth headphones linked while the jack plays: switching them off doesn't pause.

## Upstream 2.1.3 sync

2.1.3 is structural: `patch/link.ld` gives the payload's state a segment of its own. Merged in `39f10648`, with upstream's side and the M1
lines kept as seams in `app_user.c`, `card_theme.c`, `chapters.c`, `coverflow_art.c`, `navigation.c`, `netupdate.c`, `peq.h`, `settings.c`,
`settings_backup.c`, `source.c`, `tools/build.py` and `docs/third-party.md`; `README.md` keeps the M1's.

The follow-ups:

- `a3a04261`: what the M1 had to follow by hand.
  - Code and state are separate segments in V2.3's `demo` and `hciplayer` too, so no memory is both written and run. The state's segment
    takes stock's `PT_NOTE` header, as the Q2's does.
  - The stand-ins for glass and the DSP Panel take 2.1.3's new functions, and the player leaves out the Listening Room with the other stereo
    effects.
- `fff7cdbd` and `a2a87871`: the suites' cases for 2.1.3. The audit checks both segments and every patched program's flags. The M1's own cases check
  that **Import Playlists** keeps a playlist whose file is blank and that a scrub ends with its song. `q2compare` lists the `rooms` suite, which
  needs NumPy and SciPy, so it runs by hand.

The M1 gets these with the shared code: pictures and chapters read by an `ffmpeg` that isn't root, stack checks in the rebuilt third-party
programs, **Import Playlists** leaving a playlist alone when its file is blank or can't be read, a scrub on a streaming app's page that ends with
its song, ratings read again when the card's change under the copy, a damaged WAV file with EQ on, a FLAC file of zeros, and a listening log
kept when its upload can't be copied. The Listening Room, Smooth Crossfade and themes with both looks are [unported](m1plus-unported.md).

The Q2 V1.39 `update.tar` matched upstream byte for byte (`26ddea7383a9`). V0OEm (`work/sync/2.1.3`, `update.bin`
sha256 `ecb4c73d…`) passed all 26 M1 gates from one build, `boot` and `q2compare` on a second run: the scroll bar hadn't faded when `boot`
took a picture beside the other gates, and `q2compare` didn't know the `rooms` suite, which passes by hand. Not flashed.

Against V0NZm on the device, V0OEm changes 334 payload functions, adds 76 and removes 6 of 3,163; 2.1.2's are among them. Its system image
leaves 229,376 bytes under the build's cap, 167,936 fewer than V0O7m's: the rebuilt third-party files carry stack checks, and the added segments
start on 64 KB boundaries. Its payload is 1,113,788 B, 65,860 bytes under `SCRATCH`.

The device checklist, for the next flash, with [2.1.2's](#upstream-212-sync):

- It starts, plays, and stays up overnight: the memory layout is new in `demo`, `hciplayer` and `bluealsa`.
- After **Refresh Cover Flow**, covers come back, embedded ones and a large PNG included, and an M4B file shows its chapters.
- A Tidal or Navidrome song's cover, and a playlist's own picture.
- Bluetooth playback, with a receiver switched off mid-song.
- NTFS and exFAT cards, Wi-Fi and an App Store download, whose programs are rebuilt.
- **Import Playlists** with an empty `.m3u` named as a playlist that is there: the playlist keeps its songs.
- A scrub on a streaming app's page as its song ends: the next one starts at its beginning.

### Device pass of V0OEm (Dec 28)

Flashed by hand; it covers 2.1.2's checklist and 2.1.3's. No findings and no crash.

- **Over q2remote:** playing and seeking on the jack with EQ on. **Import Playlists** with a file of two empty lines and with one of 0 bytes: the
  playlist kept its songs. A playlist's queue with a favourite added, after a restart: **Delete Song** took the favourite out of the queue only, and the
  playlist's own song out of the playlist. **Era → Play All** queued the decade's 172 songs, its one podcast left out. A 59 KB lyrics file showed to its last line.
- **Pictures:** all 29 covers came back about 5 s after **Refresh Cover Flow**. A 2400 x 2400 PNG showed beside a song and inside one, with `ffmpeg` at
  uid 1000 in no groups each of the 89 times it was seen. The M4B file resumed at its place and listed its chapters.
- **Rebuilt programs:** Wi-Fi, an App Store download, a radio station, the exFAT card, and an NTFS image mounted, written and read back.
- **By hand:** Bluetooth's volume steps and playback, EQ on the jack with no distortion, and the queue after a power-off.
- **Not tested:** a night left on, a scrub on Soloify's page as its song ends (no Spotify account), and Tidal's and Navidrome's covers. A receiver
  switched off mid-song, and Bluetooth headphones switched off while the jack plays, weren't reported on.

V2.3 has no setting for which output plays. When the output in use goes away, `judge_outputdevice` (`0x4d79a4`) takes Bluetooth, then USB, then the
jacks. A plug put into a jack takes the sound from Bluetooth (`set_hs_po_output`, `0x4e2d68`).

## Unported queue round 5: playback, battery and Bluetooth, Dec 28-29

| Item | Commits | What |
|---|---|---|
| Volume | `144fda656`, `3a43610e5` | A volume change is saved once it settles; each Bluetooth device keeps its own |
| Dark idle | `77d6a7ed2`, `c046360ae` | With the screen off, the main loop wakes on keys and once a second, and Now Playing's update rests |
| Bluetooth | `afc225346`, `8af172db7`, `52c718360` | Receive Audio, Auto Reconnect, Bluetooth Options with the devices first, and a pairing prompt that closes when its pairing ends |
| Wi-Fi | `68434f1cb`, `2fa0502e7` to `55d5b8d87` | Names with escapes, a rescan after Wi-Fi starts, Smart Wi-Fi |
| Held keys | `b50d92f6e` | Next and Previous held in the dark seek |
| Sound | `704ffa8f0`, `e5db41993` | Crossfeed, Night Listening, Stereo Width, Smart Width and Dynamics |
| Power | `11670e0f3`, `0a4741afc` | The battery's voltage in Export Log; Auto-shutdown up to 1 hour |
| Album Skip, backup | `b2709b011`, `3fe5164b0` | Album Skip, and the round's settings in Backup & Reset |

### Device pass: V0PMm, Dec 28

Over q2remote and by hand. Passed: the sound settings kept and handed to the player, with no underrun at 192 kHz; Album Skip from Albums, an
artist's albums and Cover Flow; dark holds; Auto-shutdown at 15 minutes; Smart Wi-Fi's seven steps; Receive Audio; Bluetooth headphones; a volume
change followed by a restart; settings exported, imported, and imported from an older backup. Off the cable for 10 minutes each, dark:

| | Main thread, % of a core | Its wakes a second |
|---|---|---|
| Home, paused | 0.34 → 0.27 | 3.99 → 1.00 |
| Now Playing, playing | 0.31 → 0.29 | 2.53 → 1.93 |
| Now Playing, paused | 0.40 → 0.28 | 4.78 → 1.36 |

Then Tidal, with an account for the first time since the port. It crashed twice within minutes.

| Finding | Commit | Cause and fix |
|---|---|---|
| Two crashes at Tidal's pages and a skip | `69e3114f5` | The build's own libcurl (since 2.0.0) carries mbedTLS without its thread support, so two https requests at once damaged its state. Repeated on the host: 6 of 7 runs damaged, none of 12 with threading on. The gate `tls` runs it. The Q2's build is left as it is |
| A Tidal song shown as paused while it plays | `d3f0fb720` | V2.3 marks any paused song to be paused again at its start, and a streamed song took the mark of the one before |
| The first lock screen without title and artist | `b0423a014` | V2.3 names the two buffers `song_name` and `song_artist`; the payload read stand-ins |
| The count and album line old behind View Queue | `5503ab80d` | They were synced by the top page's paint only |

### Device pass: V0PXm, Dec 29

The four fixes pass: Tidal opened after each of five restarts, no crash in the pass. Tidal's cache, its size limit, Tidal Downloads and
**Download Playing Songs** passed, with a lost connection, a restart mid-download, Wi-Fi off and a power-off among the checks, as did playlists of up
to 204 tracks. The M1 has Wi-Fi or Bluetooth, not both, so Tidal can't stream to headphones; its downloads play there.

| Finding | Commit | Cause and fix |
|---|---|---|
| The loading picture over a kept song, its button dead | `f6312384c` | V2.3 asks the player how much of an online song is buffered; it buffers no file, so the answer was 0. A song from the card counts as whole |
| No cover in kept songs | `db4d5283c`, `35b10e7e1` | V2.3's queue row holds an image id, not a file. The picture is fetched once the song is on the card |
| No cover on Home while Tidal plays | `42c660d50` | Its type was left out. The image id the cover thread asks for now names the file's song |
| The knob's highlight on Tidal's pages | not fixed | [Unported](m1plus-unported.md): the bar is painted behind the page's opaque covers and rows |

V0Q7m (`work/sync/r5d`, `update.bin` sha256 `65251bcd…`) passes all 27 M1 gates, `media` on a run by itself. The Q2's `update.tar` is still
byte-identical to 2.1.3's (`26ddea7383a9`).

### Device pass: V0Q7m, Dec 29

All three fixes pass, with no crash: a kept song first after a restart and first after a local one, paused and resumed by touch; Home's cover through
skips, another album and a local song; and the cover of new songs on Now Playing and Home, two albums each with its own. USB Storage opened during a
download ended it cleanly, with no unfinished file. At a skip, Home shows the disc for about a second, within an album too, as V2.3 removes its
picture at each song. Songs kept before this build have no cover until they are saved again.

Not run: Clear All Downloads, over 50 favourite tracks, the last battery warning during a download, Export Log's voltage (the battery stayed full),
and Tidal left alone for a day.

## 2.1.3-m1.1 (Dec 29)

The upstream 2.0.9 to 2.1.3 syncs, unported rounds 4 and 5 and their device-pass fixes, on stock V2.3. It ends the Tidal crash that 2.0.0-m1.1,
2.0.5-m1.1 and 2.0.8-m1.1 have.

**Package** (`tools/release_m1.py package`, from `ba916758`, stock V2.3's ZIP): `V2131`, built twice with a byte-identical `update.bin`
(sha256 `f3d5b93a…`, 60,569,600 bytes). The release gates and `test/release_m1.py` passed.

**Released:** published as a pre-release on Dec 29, then promoted to the latest release by the user. The asset's size and GitHub's digest match the
package. `main`, the tag and the release commit are `ba916758`.

**Flash:** only docs differ from V0Q7m, which passed its device check the same day. V0Q7m takes pre-releases, so the M1 gets this one through
Network update.

**Checks on the release, by the user:** **Clear All Downloads** passed. After a day unused, Tidal needed a restart, then played. V2.3's `load_qrcode`
(`0x516564`) renews the login (`userRefleshTokenThd`, `0x515b34`) only the first time Tidal's page opens after a start (`tidal_first_login`,
`0x98129c`); later it only checks the old one (`userRefleshSessionThd`, `0x515668`), which fits a login that ran out. The last battery warning during
a download and Export Log's voltage are left for round 6's device pass.

## Upstream 2.1.4 sync

Merged in `4f778973`, with upstream's side and the M1 lines kept as seams in `coverflow_home.c`, `mp3_gapless.c`, `peq.h`, `peq_player.c`,
`settings.c`, `settings_backup.c`, `tools/build.py` and the suites `bluealsa`, `bt_resample` and `app_store`; `README.md` keeps the M1's.

The follow-ups:

- `d63ccf99`: upstream's fix to **Import Playlists**. V2.3's `importPlayList` (`0x4efa5c`) and `toolsParseM3u8Format` (`0x5ed884`) are V1.39's
  word for word but for their calls and GOT offsets, so its fourteen patched words and eight parser calls go in at V2.3's addresses
  (`M3U_IMPORT`, `M3U_IO`). Each file is read before the playlist it replaces is deleted.
- `68f0cc76`: stand-ins for the DSE rooms' new calls, no **DSE** row in Playback, and the licence and the DSE notice in the image, as
  `stereo.c` carries its terms. Two faults of the merge on the M1, found by the suites:
  - **Dynamics** showed no value: upstream reads its words with `tr_key`, which has no text on the M1 while `locale_info_tr` isn't hooked.
  - Import Settings set aside 118 KB for themes' blur records, which only the Q2 has.
- `c90d6609`: the suites' cases for 2.1.4, with upstream's importer case run on V2.3's importer and parser.

**Smart Width** is a switch now, as upstream's.

Ruled out: `mp3_filter`'s new end-of-file branch (`peq_finish`) plays the DSE rooms' last sound and does nothing without one, so the M1 leaves it out,
and with it the decoder status that `mp3_filter_entry` passes on the Q2. DSE's page, rooms and Spectral Contrast, and the themes' choices in
Export Settings, are [unported](m1plus-unported.md).

The M1 gets these with the shared code: the EQ, Crossfade and Mono Audio fixes, AAC packets numbered in order after a pause, CUE sheets' track and
disc numbers picked up on a scan, the saved queue and favourites kept when the card can't be read, ratings copied again after a failure, a cover
splash that follows a theme with a fixed background, and Split Home's title updated on a still screen.

The dev shell's clang 21.1.8 never finishes `surround.c`, which only the Q2 builds: its SLP vectorizer doesn't end. `q2compare` ran with clang 23.1.3
from the same pinned nixpkgs, for both trees. Porting DSE needs that clang for the M1 too, which rebuilds all its code.

`38294c78` renames a loop variable in the CUE case that hid a helper from the album cases after it.

**Gates:** V0QEm (`work/sync/2.1.4/update.bin`, sha256 `f6b73584…`) passes all of them; the Q2's `update.tar` is byte-identical to 2.1.4's
(`2041d9c397ef`). Run side by side, `media` failed once, its Library Search picture taken before the page had opened; it passes alone. `patch` was run
again whole after `38294c78`, on the same build. The payload is 1,133,228 B, 46,420 B under `SCRATCH`; the rootfs is 196,608 B over its reserve.

To check on the device, with round 6's pass:

1. Import Playlists with a playlist file that can't be read or is broken UTF-16: the playlist already there stays. A good one still imports.
2. Playback's **Dynamics** shows its value, and Channels' **Smart Width** is a switch that works.
3. EQ, Crossfade and Mono Audio while songs play, over the jack and over Bluetooth (AAC, with a pause).
4. A CUE sheet's changed track number shows after a scan.
5. Export Settings, then Import Settings.
6. Split Home's title changes with the song on a still screen.

## The dev shell on LLVM 23 (Dec 30)

- `ca2c8642`: `flake.nix` names `llvmPackages_23` for clang, lld and the LLVM tools, since clang 21 never finishes upstream's `surround.c`.
  An update of `flake.lock` no longer changes the compiler's major version.
- `a8fbe292`: nixpkgs from 2026-10-14 to 2026-12-29: LLVM 23.1.7, Python 3.14.11, fontTools 4.66.0, ImageMagick 7.1.2-38, FFmpeg 9.1.
- FFmpeg 9.1 writes an M4A's last frame whole beside an edit list, where 9.0 wrote it short. Four `seam` cases break the edit list and take the end
  from that short frame, so `test/m1plus/seam.py` puts it back. An ordinary M4A from 9.1 plays gapless as it is.

**What it changes in the image:** the same source gives a payload of 1,134,100 B, from clang 21's 1,134,900 B. Between the two nixpkgs, with clang 23
on both, only the build's number and five icons' PNG encoding differ, their pixels the same.

**Gates:** V0QXm (`work/sync/r6-clang23/update.bin`, sha256 `e5df38d3…`), round 6 up to Languages, passes all of them, `seam` after its fix, and the Q2's
`update.tar` is byte-identical to 2.1.4's. `q2compare` needs no other clang now. The third-party sources and the Python and CI pins are upstream's and stay as it has them.

## Unported queue round 6: languages and the keyboard (Dec 30-31)

| Item | Commits | What |
|---|---|---|
| Home's holds | `84d22efe9`, `7ecb1d10f` | Play/Pause held on Library opens Update Local Music, whose page V2.3 names `systemset/updatemusic_page`; on Cover Flow, whose row is `img_coverflow` on the M1, its settings |
| View Queue | `85d66db18` | A song without a title shows its file's name (`QUEUE_TITLE`) |
| DLNA | `c69d17b0e` | A lost network stops the receiver on a worker, not on the UI thread (`dmr_serverstart`, `DLNA_STOP`) |
| Keyboard | `25df230e0` | One T9 keyboard for every text box, upstream's pages and rows at 320 px in V2.3's look (`t9_keyboard`) |
| Languages | `061b358fb`, `21f4dee92`, `8b9287fdc`, `1349e5fa3` | A pack's font and words, the Language row and page, V2.3's own words where the pack has none, and a card app's font for missing CJK characters |
| Left in English by a pack | `6a67b0978`, `7eb089cf2`, `81e4b9a7a` | The player's "n of m", the Library and Streaming pages, and the scan dialog's title |
| A pack's OK | `e321f2110` | Drawn at 24 px on the enter key: "Aceptar" and "D'acord" are wider than its 77 px at V2.3's 28 |

Three faults looked at with these are closed. A stale title after a skip: V2.3 reads the tags (`0x4ceb60`) before it sets the redraw flag (`0x4cec04`),
on one thread. A blank cover after a skip: the old cover stays until the parser sets `parsecover_finishflag`. Search rows' labels: V2.3's listen on
their direct parent alone and leave it as they are detached (`d219cc88a` pins it).

**Gates:** V0R2m (`work/sync/r6/update.bin`, sha256 `a2acee45…`) passes all of them, and the Q2's `update.tar` is byte-identical to 2.1.4's. Run side by
side, `media` failed on its Library Search picture, as for 2.1.4; it passes alone. The payload is 1,134,756 B, 44,892 B under `SCRATCH`.

Still English under a pack: "Formatting Card", which V2.3 translates only into Chinese and the pack lacks, Composers, and the M1's own texts.
The rest of the round (Full Keyboard and the extra layouts, Setup, Split Artists and Genres, Disc Headings, kept Search results and Tidal's login
renewal) comes after the sync to 2.1.6.

### Device pass: V0R2m, Dec 31

Over q2remote, with the round's and 2.1.4's checks. No crash. Passed: Home's two holds; file names in View Queue; the keyboard in Search, New Playlist,
Add Network and an EQ value, with Backspace held and the space bar's cursor; Languages installed, used in German, Finnish, Spanish, Chinese (pinyin
types), Japanese and Arabic, and removed; Arabic titles, and Arabic, Hindi and Tamil lyrics; Import Playlists with a broken UTF-16 file; Export and
Import Settings; Home's cover at a song's own end. Wi-Fi dropped four times with DLNA on: none of 90 knob turns took over a second to show, and the
receiver listened again after. Mono Audio switched six times over a crossfade with EQ on: the output never stopped.

| Finding | |
|---|---|
| A | A script only the pack draws, shown before Languages is installed, stays blank until a restart. Shared with the Q2: `pack_font` looks once a run |
| B | Home's Now Playing and Folder rows stay English under a pack that has both words |
| C | "Aceptar" runs over its key on the keyboard's symbols page, whose OK key is narrower than the other pages' |
| D | In Search, typing leaves the right end of a history row's highlight behind |
| E | The scan ring's "Library Updated" stays English under a pack |
| F | During DLNA playback, losing Wi-Fi brings up a persistent "File Not Found" popup that makes navigation difficult |

2.1.4's CUE change shows nothing on the M1: V2.3's `tools_parse_cue_file`, V1.39's twin, stores no track or disc number. An edited title is picked up.
The pack's font has no Hebrew. By hand, EQ, Crossfade and Mono Audio passed on headphones and over Bluetooth. A phone found the player and played
to it again after Wi-Fi returned. The last battery warning during a Tidal download and Export Log's voltage wait for a suitable battery level.

On the Q2, stock V1.39's `on_wm_timer_networkstatus` calls `player_stop` at `0x4f5a04` when the link is down and a stream of type 2, 3, 0xf1 or 0xf2
is still playing or paused. V2.3's timer at `0x4d009c` lacks that playback check. The worker in `netservice.c` stops the DLNA receiver on both players.

### Round 6 fixes

Home's list and cards use the pack's words for Now Playing and Folder (`c87b13955`). The symbols page's 61 px key draws a translated OK at
20 px (`edf192fee`). With the default font, Aceptar takes 58 px, D'acord in both Catalan packs 57 and Tamam 56. The other pages have 77 px keys.

On link loss (`8f4491da8`), `ringnav_dmr_poll` stops an active or paused DLNA stream once after stock clears the receiver flag. A retry of the
worker's start only retries the join. The scan ring's caption has its own key, `scaning_finish`. The pack translates the count below it with
`scan_updatefinish`.
## Upstream 2.1.6 sync

The merge in `8e3192bd8` takes upstream's changes to Home, the library lists, navigation, Now Playing's bar,
the player, EQ and settings, with the M1 branches restored. The build keeps the V2.3 tables and the M1
handoff. The fork keeps its README. The Q2 tests take upstream's App Store rows, Now Playing, EQ and unit
fixtures. The M1 suites use V2.3's own pages and stock words.

- `321033075` sets the stack guards at demo and hciplayer entry. It checks the network stream's waits and
  FLAC seek packets at V2.3's sites. Closing Wi-Fi transfer ends its uploads. The image limits thttpd to
  16 CGI requests at a time, sends its log to /dev/null and drops BusyBox's setuid bit.
- `47f253f5f` checks the guards, the player hooks, the BusyBox mode in the image, and the new Channels values.
  `30fc8ecc6` checks that mode in the third-party suite too.
- `7d3fc8718` keeps Genres on V2.3's loader. The new cache reads Split Genres, which has no setting on the M1.
  Channels restarts the Smart Width marquee and translates Low and High before the stock locale is available.
  `9c823a754` keeps the 21 existing width choices. The Q2's extra value selects a room's width.
- Smart Width cycles Off, On and Auto. Dynamics cycles Off, Auto, Low and High. Both use their existing backup
  slots. Setup, the DSP panel and the room convolver still use the M1 stand-ins. The Q2 action bar, visual caret
  and Genres return hooks are listed in [unported features](m1plus-unported.md).

Scratch moves to `0xc30000`. V0RCm's 1,157,260-byte payload leaves 87,924 bytes below it. The rootfs leaves
167,936 bytes over the reserve. The function comparison with V0R2m shows 663 changed, 54 added and two removed
of 3,287 functions. The list is in `work/sync/216-final-gates/fndiff.txt`.

**Gates.** V0RCm (`work/sync/216-final/update.bin`, SHA-256 `ecc28fe7df508b04716b35921cbed7c9cb232723cccfa2686ffe135e66ce51ff`)
passed the M1 gates, with the effects-off case rerun separately after the mapping fix. The Q2's `update.tar` matches 2.1.6 byte for byte (`3be7f137411c`). The comparison ran 25 suites,
with the same three failures on both trees. The host lacks libmad's pkg-config entry, the remote check raises an assertion
and the player's seam suite reports four failures. The PEQ room test passed alone and on the comparison rerun.

The audio suite follows each player's Mono and Swap mappings (`ac1e165e8`). The boot walk allows the settings scrollbars
to fade before comparing pages (`32eb2e7fb`). The MIPS suite takes the Charades row, Dynamics' extra Auto step and
the language font's free-space check (`ec4bdea6d`).

The structural device pass follows the owner's card flash. The checklist in `work/sync/216-final-gates/device.md`
includes Home's translated labels, the Symbols key, DLNA on link loss and the two deferred battery checks.
