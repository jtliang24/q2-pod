# Syncing with upstream

How to bring one upstream Q2 Pod release (DiamondBond/q2-pod) into `staging`, where the next M1
release is made (`main` is the last one). It was `feature/m1plus-port` until Oct 26, as the progress log
still calls it. Why the branch works this way, and what has to be in place first, is in the roadmap's section U
([m1plus-roadmap.md](m1plus-roadmap.md#u-tracking-upstream)). The Q2 rule a sync must keep is in
[m1plus-integration.md](m1plus-integration.md#rule-for-future-work-dont-break-q2).

The M1 code sits in `tools/m1plus.py`, `patch/m1plus_*` and `test/m1plus/` (U1). These tools check a
sync (U2):
- `UPSTREAM_BASE`, at the repo's root, names the upstream tag or commit the branch is level with;
- `test/q2compare.py` builds it and this tree (the one iPod build since 1.5.9) and requires byte-identical `update.tar`;
- `test/m1plus/ports.py`, the port report, classifies every Q2 hook, call site and `offsets.inc` name for
  M1. It fails on any it can't place;
- `test/m1plus/q2only.py` lists the tag's changes inside Q2-only branches, whose M1 side the merge
  leaves as it was;
- `test/m1plus/fndiff.py` lists the payload functions two M1 builds differ in, for the device checklist;
- `test/m1plus/suitemerge.py` brings a tag's new test cases into an M1 suite copy;
- `test/m1plus/drift.py` measures upstream's drift past `UPSTREAM_BASE` and plans the next merge by the
  [cadence](#cadence).

## Once

```sh
git remote add upstream https://github.com/DiamondBond/q2-pod.git
```

`test/q2compare.py` builds upstream's trees, whose `tools/build.py` takes only the vendor ZIP
(`stock/Q2 Firmware V1.39.zip` since 2.0.0), beside `stock/M1 Plus Firmware V2.3.zip`.
Use `--zip` for a different path or to compare against an older base. Releases from 1.8.1 to 1.9.9
use Q2 stock V1.36, and earlier releases use V1.32.

## Rebasing onto a new M1 stock

Apply [the stock rebase rules](rebasing.md) to the M1 worktree with both vendor ZIPs on hand.
`tools/m1plus_rebase.py` runs the shared rebase engine on one model at a time. Use `--side m1`
for the M1 patch, tests and stock tables. Use `--side q2` for Q2 addresses in mixed M1 files
when upstream changes its stock base. Run `report` first, commit the `apply` output on its own,
then verify rewritten functions, unresolved sites and asset names against the new binaries.

```sh
python3 -I tools/m1plus_rebase.py --side m1 report OLD.zip NEW.zip
python3 -I tools/m1plus_rebase.py --side m1 apply OLD.zip NEW.zip
python3 -I tools/m1plus_rebase.py --side m1 check OLD.zip NEW.zip
python3 -I tools/m1plus_rebase.py --side m1 sites NEW.zip
python3 -I tools/m1plus_rebase.py --side m1 sites NEW.zip --check
```

V2.3 shares V1.39's Bluetooth and TagLib binaries. The catch-up to 2.0.0 and the M1 stock rebase
therefore belong in the same step, with the upstream merge first. Check each stock option against
the port's existing behaviour, audit the build and keep the Q2 comparison byte-identical. Run the
M1 gates on a fresh dev build, then flash and pass the device checklist before landing.

## Cadence

Upstream tags several patch releases a day: 1.4.2 to 1.4.9 took three days, 111 commits. A minor
version doesn't mark a size or a risk (1.3.9, a patch release, moved the payload's scratch state), so
merges follow the drift, and releases the calendar. The user chose this on Oct 26.

- **Merge** about every 100 commits, two or three times a week. `python3 test/m1plus/drift.py --fetch`
  says whether a merge is due and to which tag. A merge is due when the drift to the newest settled tag
  reaches 100 commits or 2,000 conflict-surface lines, when a structural change has come, or 14 days
  after the base's tag. The surface is the lines upstream changed in its files that the M1 also changes
  (the [footprint](#footprint)'s files, but `README.md`): those are where conflicts come from. A
  change to an upstream file the M1 doesn't touch merges by itself.
- **Merge settled tags.** A tag is settled 12 hours after it, if no tag followed it sooner. A tag
  followed within 12 hours is superseded: upstream fixed it fast (1.4.0, 1.4.1 and 1.4.2 came the same
  day).
- **A step** goes to the furthest settled tag within 150 commits and 3,000 surface lines: a little past
  the trigger, so it doesn't leave a stub behind. Each step is a full pass of [the runbook
  below](#each-release) up to landing (steps 1–4 and 6), with no feature ports. It is gated and its
  `--dev` build kept in `work/sync/<tag>/`. It isn't flashed.
- **A merge past due**, more than one step to the newest settled tag, leapfrogs: `drift.py` lists the
  steps, and each lands before the next starts. U3 did this by hand (1.2.9 → 1.3.0 → 1.3.8 → 1.3.9 →
  1.4.2); `drift.py` over a 1.2.2 base plans nearly the same.
- **A structural change** gets a step of its own, flashed once it is gated: the memory layout
  (`patch/link.ld`: each scratch move so far, 1.3.9's among them) or the toolchain (`flake.nix`,
  `flake.lock`). The step before it stops at the last settled tag ahead of it. A change reverted
  before its step ends isn't one.
- **Release** about weekly, from the last landed step, never from upstream's head: port the U4 rows
  whose upstream code didn't change across the last two merges, then one `--dev` build and device pass
  ([step 5](#each-release), the function diff against the build on the device), then
  `<tag>-m1.1` (step 7). A dev build that passed on the device with nothing landed since counts as the
  week's pass. Skip a week when nothing that reaches the M1 has landed.

`TRIGGER`, `LIMIT`, `SETTLE`, `MAX_DAYS` and `STRUCTURAL` at the top of `drift.py` hold these numbers.

## Each release

Run these in `nix develop`. `<tag>` is the upstream release tag, for example `1.3.9`. A merge step of
the [cadence](#cadence) runs steps 1–4 and 6; the device pass (5) and release (7) come at the weekly
release, or at once after a structural step.

1. **Merge.**

   ```sh
   git fetch upstream --tags
   git switch -c sync/<tag> staging
   git merge <tag>
   ```

   Merge the tag; don't rebase. [m1plus-progress.md](m1plus-progress.md) cites the branch's commit
   hashes, and a merge commit records which release the branch took. The merge commit resolves only
   conflicts. The M1 follow-ups below are commits after it, so the M1 build may fail at the merge itself
   (the 1.2.2 pilot's did).
2. **Resolve conflicts by these rules.**
   - **Upstream's side wins in upstream's files.** Take upstream's text, then put back only the seam
     lines: an `#include` of an M1 file, an `#if M1PLUS` / `#if !M1PLUS` wrapper, a `STYLE_*`-style
     name for a literal, `build.py`'s hand-off to `m1plus`. Any other M1 line
     in the conflict belongs in an M1 file.
   - **A new upstream hook or call site** needs nothing for the Q2: `tools/build.py` is upstream's. For
     the M1, it gets V2.3 words in `tools/m1plus.py` (`M1PLUS_HOOKS`, `CALL_SITES['m1plus']`), or a row in
     `M1PLUS_PORTS` saying why not: `native`, `q2only`, or `unported` (a U4 row). The port report fails
     until it has one or the other. Its trampoline is stubbed on M1 by itself, so its payload links
     either way. A new site also goes into `CALL_SITES['q2']`, the copy of build.py's sites the
     report reads; the report fails on a site constant `build()` patches that the copy lacks.
   - **A new stock routine in `FUNCTIONS`** that shared code calls fails the M1 compile if V2.3 has no
     symbol of that name. Find V2.3's by its callers (V1.32's `folder_reset_variable` is V2.3's
     `clear_foldervariate`, called at the same place in `folder_back`), alias it in
     `M1PLUS_FUNCTION_ALIASES` and pin the call in `test/m1plus/build.py`. A new `GLOBALS` name likewise
     goes in `M1PLUS_GLOBAL_ALIASES` (`g_time_zone` is `time_zone`). A routine only an unported hook's
     code calls can wait in `M1PLUS_UNRESOLVED` (1.3.8's `fwupdate_tf`, Network Update's): declared with
     no address, so the page compiles and `--gc-sections` drops it; the link fails if live code reaches
     it. A new `CONTEXT_DATA` name V2.3 lacks becomes a zero stub by itself: check what reads it.
   - **Upstream's other changes to `build()`**, those not at a V1.32 address (a new asset, helper, input
     or packing step): review `git diff <old base> <tag> -- tools/build.py`, and port each into
     `m1plus.build()` or give it a U4 row. The M1's pipeline doesn't take them by itself. The same
     goes for `tools/peq.py`, the player patch: `m1plus.PLAYER_PROFILE` takes none of its new words
     (1.2.9's MQA side chain), and for a new `#define` the M1 compile needs from build.py's header
     (1.2.9's `EXTRA_TIMEZONE_NAMES`, 1.3.8's `Q2POD_TAG` and `Q2POD_UA`). `m1plus.compile_common`
     copies `peq.py`'s list of payload sources and its `memcpy`/`memset` aliases: a new source (1.3.8's
     `upnext.c`, `chapters.c`, `netupdate.c`, `onlinematch.c`) fails the M1 link until it is listed. A
     rootfs file `build()` now patches (1.3.8's `bluealsa2`) goes in the M1's swap list and
     `test/m1plus/build.py`'s `replaced`.
   - **A new `offsets.inc` name** gets a V2.3 value in `patch/m1plus_offsets.inc`, found in V2.3's code
     by the roadmap's ground rules, or `M1_UNPORTED` (defined at the top of that file). `M1_UNPORTED` is
     only for a name whose code can't run on M1, because the hook or site that reaches it is unported.
     The M1 compile fails until each new name has one or the other. A name only Q2 code uses needs
     neither. A changed value counts too: `patch/m1plus_offsets.inc` copies upstream's tunables, so
     `git diff <old base> <tag> -- patch/offsets.inc` shows each `-#define` to follow there or rule out
     (1.2.9's `RESUME_SLOTS` 32 to 512). Nothing fails on a missed one.
     Nor does anything fail on a name that is `M1_UNPORTED` already and that the tag's shared code starts to use: look for
     those names among the tag's added `patch/` lines. 2.1.1's `cf_pixels` bounds every Cover Flow cover by `NP_CENT_ART`, 0 on
     the M1 until then, so each cover would have been blank.
   - **A seam must survive upstream's host tests.** `test/peq.py` and `test/coverflow.py` compile
     shared C on the host after cutting it by text; 1.2.9's strips every `#endif` from `tidal.c`, which
     left an M1 `#if`/`#else` open. Prefer a name with each model's value over an `#if` in such a file.
   - **A new upstream static function that only Q2 code calls** fails the M1 compile as unused
     (`-Werror`). Name it from the M1 file that stands in for its caller, with why, as
     `m1plus_nav_library.c` names `tidal_downloads`. Don't wrap upstream's function in `#if`.
   - **Upstream's changes to Q2-only code.** The merge takes them in an `#if !M1PLUS` branch (or the
     `#else` of `#if M1PLUS`) and leaves its M1 side, often a `patch/m1plus_*` file it includes, as it
     was. `python3 test/m1plus/q2only.py <tag>` lists each line the tag added in such a branch: make the
     same change on the M1 side, or rule it out. The 1.2.2 pilot missed one, `navigation.c`'s key-up
     taking `media_focused()`, which `m1plus_nav_keyup.inc` didn't until dev 21's device pass.
   - **A style, view or icon named by a string in shared C** uses its `STYLE_*`, `VIEW_*` or `ICON_*`
     name (`patch/m1plus_q2.inc` has the Q2's, `patch/m1plus_offsets.inc` V2.3's), adding one for a new
     string. On M1 the Q2's string is a style V2.3's theme lacks, and the widget stays unstyled: 1.2.2's
     Coverflow tracks came out grey and left-aligned on dev 21. `test/m1plus/patch.py` fails on a style
     the payload sets that V2.3's theme lacks; nothing checks views and icons.
   - **A Q2 image or screen size in new shared C** reaches the M1 with no conflict. Review the tag's
     added lines that the M1 runs, `git diff <old base> <tag> -- 'patch/*.c' | grep '^+'`, for quoted
     image names and the Q2's sizes (375, 320, 335, 302, 290): name each with each model's value
     (`UI_W`, `BOTTOM`, an `ICON_*`), or give the M1 its own function where V2.3 lays it out
     differently. 1.4.5's `list_toggle` named `switch_on` and sized its switch from a row height a
     V2.1 row only gets from its list, so the M1's rows showed no state; its `coverflow_goto_album`
     made a 375x290 body.
   - **Upstream's changes to a function an M1 file stands in for.** The merge takes them into the
     Q2's function and leaves the M1's file as it was, and `q2only.py` sees only `#if` branches. Read
     the tag's diff of each: `m1plus_nav_library.c` (the Q2 Pod page, for `ringnav_localmusic` and
     `stream_page_init`'s rows), `m1plus_nav_rows.c` (`list_row_core`), `m1plus_coverflow_rows.c`
     (`page_row_detail`, `row_into`), `m1plus_nav_goto.c` (`qm_goto`). 1.4.5's Library gave its rows
     that open a page a chevron; the Q2 Pod page followed by hand.
   - **A V1.32 number in shared C**: a load class, or a stock address called directly. Nothing fails on
     one. List the tag's hex literals with `git diff <old base> <tag> -- 'patch/*.c' | grep '^+' | grep
     -E '0x[0-9a-f]{4,}'`, and check each against V2.3's `demo` (`llvm-objdump -d` on the gated build's
     `stock-demo`). 1.3.0's artist albums took V1.32's `0xff11` where V2.1 loads `0xff01`; 1.3.9's
     Frequent and Recent (`0xf008`, `0xf007`) are V2.1's too (`guide_page_init`). An address goes in
     `offsets.inc` before its code runs on M1; until then the hook or site that reaches it stays
     unported (1.3.9's `ringnav_lyric_rows`).
   - **The Q2 side of each merged file.** A hunk the merge kept on both sides compiles on the M1 and
     breaks only the Q2 build, which q2compare reaches last: 1.6.3's merge kept the Q2's old
     `scrub_start` beside upstream's moved one (a redefinition). Before the gates, put each
     `patch/*` file the merge touched through `unifdef -DM1PLUS=0` and diff it with the tag's own;
     what's left should be the seams' equivalent Q2 lines. Strip comments after `#if`/`#else`/`#endif`
     first: unifdef refuses one that runs onto the next line ("Obfuscated preprocessor control line").
   - **A test conflict** keeps upstream's case as upstream wrote it. Its M1 path, if any, goes in
     `test/m1plus/`. `test/m1plus/boot.py`'s walks tap screen positions: an upstream row added above
     one they tap moves it (1.4.5's Coverflow Sort and Refresh pushed Knob: Navigation off Display's
     screen).
   - **Upstream's new test cases**, conflict or not: review `git diff <old base> <tag> -- test/`. The
     M1's copies in `test/m1plus/` don't take them. Merge each copy with `python3
     test/m1plus/suitemerge.py <old base> <tag> <suite>`. It places each upstream hunk by its lines'
     text, at the copy's indentation, so a section the copy guards (and indents) takes upstream's
     changes too; `git merge-file --diff3` made 16 conflicts of 1.3.8's `patch.py`, `suitemerge.py` 9
     hunks to merge by hand. It prints those: a hunk whose lines the M1 copy changed or moved. Keep the
     M1 side there and bring in upstream's new cases and changed expectations; upstream's equivalent
     rewrites (`jal()`, `self.returns()`) can stay out. New cases land unguarded where upstream put
     them: the suite run on M1 names those that need a guard. A case for code the M1 doesn't run, or one that needs V1.32 code,
     goes behind its hook or site (`if 'NAME' in HOOKS`) with a `not_ported` line. Then run the copies
     on a fresh M1 build: they find the rest. The M1's `patch.py` is one file: for it, `suitemerge.py`
     joins upstream's `q2emu.py` and `scenarios/` in case order. While fixing it, `GAPS_FROM` and
     `GAPS_TO` (`gaprun.py`) run a range of its lines; the gate runs it whole.
   - **A conflict in a doc** takes upstream's text. The M1 docs are the `m1plus-*.md` files. `README.md`
     is the fork's own front page, so its conflicts keep ours; read upstream's changes to it for
     anything the M1 section should say. An upstream PR of the port takes upstream's README back.
3. **Gates, in order.** `python3 test/m1plus/gates.py work/sync/<tag> --base <tag>`, inside the shell,
   runs gates 1, 3 and 4 below in order (`--list` names its steps), stops at the first failure, and logs
   to `work/gates/<timestamp>/`.
   1. **Q2 output and suites.** gates.py's `q2compare` step runs `test/q2compare.py <tag> --suites` with
      `TMPDIR=/tmp`: `nix develop` sets its own `TMPDIR` over one set outside it, and
      under that long `TMPDIR` 1.2.9's `test/peq.py` fails its Tidal check on `-Wformat-truncation`,
      upstream's own tree too. 1.3.8's `test/chapters.py` runs `/usr/bin/ffmpeg`, which NixOS lacks, so
      the step binds one in with bubblewrap (and 1.6.7's player suites take lame and flac from `PATH`). An
      overlay, not a tmpfs: on a merged-`/usr` host (Ubuntu) a tmpfs `/usr/bin` hides `/bin/sh`, so
      mksquashfs's `F` entries (`cat` through a shell) write every swapped rootfs file empty, the base's
      build and this tree's alike, and their `update.tar` still match (found Nov 3, at 1.5.9). It passes
      `--zip` (a fresh `work/gatetree`'s `stock/` is the main tree's), not a `stock` link, which its
      snapshot would copy. The `update.tar` must be byte-identical to `<tag>`'s own build, and the tag's
      suites must pass on it ([the checklist](m1plus-integration.md#checklist)). It fails on a suite the
      tag adds that it doesn't know how to run (`SUITES`), and names the suites whose text differs from the
      tag's.
   2. **Q2 scenario counts.** `test/patch.py`'s counts are at least the tag's own: no case dropped or
      skipped.
   3. **M1 gates.** The V2.3 name check (the M1 build itself: `m1plus_names` fails on a V2.3 name the
      rootfs lacks), then gates.py's steps on that fresh `--dev` build. Edit no source between the build
      and its gates: they check its `source_sha256` against the tree, and a table edit after the build
      fails every one. A failing gate is fixed in a follow-up commit. A fix to tests alone keeps the
      build: `gates.py <build> --from <step>` reruns the failed gate and those after it on it. A fix to a
      hashed source (`tools/*`, `patch/*`, `assets/**`) needs a fresh build and every gate: run gates.py
      without `--from`, which refuses the stale build anyway.
   4. **Port report.** gates.py's `ports` step (`python3 test/m1plus/ports.py`) passes: every hook, site
      and name is classified (ported, native in V2.3, Q2 only, or `NOT PORTED`). `--unported` prints the rows for
      [m1plus-unported.md](m1plus-unported.md).
   5. **What changed on M1.** Keep the gated `--dev` build (`work/sync/<tag>/`; U3's are in
      `work/u3/<tag>/`), and list
      `python3 test/m1plus/fndiff.py <the last flashed build> <this build>`: the payload functions the
      device checklist covers.
4. **Record.**
   - Set `UPSTREAM_BASE` to `<tag>` and its commit.
   - Add a row to [m1plus-unported.md](m1plus-unported.md) (roadmap U4) for each new `NOT PORTED`
     feature, with its status.
   - Add the footprint to the [table below](#footprint).
   - Add a section to [m1plus-progress.md](m1plus-progress.md) naming the tag, the conflicts and how
     each was resolved.
5. **Device pass.** Flash a `--dev` M1 build through the menu updater and run the checklist of features
   the sync touched, over q2remote where it can reach them. Stay on the build afterwards; the menu
   updater with stock `update.bin` is only for a catastrophic error (a boot loop, demo crashing at
   start, dead touch input). Keep the screen awake for touch checks: touch still works on a dark
   screen, but the hold menu and other gated input refuse it. Set System Setting → Display setting →
   Screen Off to Off for the pass (`[SYSSET] LIGHTTIME` 0), and put the user's value back after.
6. **Land.** Merge `sync/<tag>` into `staging` with `--no-ff`.
7. **Release.** Add a `- **<tag>-m1.1**:` entry to [m1plus-changelog.md](m1plus-changelog.md), then
   release by [m1plus-releasing.md](m1plus-releasing.md).

## Now Playing's Q2-only code

Since progress 72 the M1's Now Playing is `patch/m1plus_np_view.c`. Upstream's edits to these merge cleanly and **don't reach the M1**:
- in `np_bar.c`: `np_sync` and the `glyph` and album branch of `np_theme`;
- in `navigation.c`: `scrub_start`, `scrub_end`, `settle_poll` and `np_key`;
- in `spotify.c`: `scrub_commit`, the `#if !M1PLUS` key and scrub functions, and `spot_refresh`'s label loop.

One M1 seam binds into the page: `ringnav_playing`'s `#if M1PLUS` block binds `np_bar_touch` on `slider_play` (value-changing
and value-changed) after `stock_playing_trampoline`, so a paused touch on the bar scrubs (progress 81). Keep it after the
trampoline: AWTK runs the newest handler first, and the binding must come after V2.3's.

`test/m1plus/q2only.py <tag>` lists them, as it does any change in a Q2-only branch. Make each in `m1plus_np_view.c`, or rule it out, before `UPSTREAM_BASE` moves. A new label or Theme rule belongs in `np_write` or `np_view_theme`, where both of the M1's pages get it.

## Footprint

How much of upstream's own files the M1 changes, after U1 and after each sync:

```sh
git diff --stat <UPSTREAM_BASE> -- $(git ls-tree -r --name-only <UPSTREAM_BASE> | grep -v '^docs/m1plus\|^README.md$') | tail -1
```

`<UPSTREAM_BASE>` is the commit in `UPSTREAM_BASE`. Before the 1.2.2 pilot sync it was the fork point,
compared through `main`, whose M1 docs are the fork's and are left out. `README.md` is left out
since Oct 26, when it became the fork's front page.

Each changed line in an upstream file is a possible conflict in the next sync, so this number should
stay flat or fall.

| After | Upstream base | Lines changed in upstream's files |
|---|---|---|
| Before U1 (Oct 22) | 1.2.2 (`c0a2d6b`, through `main`) | +6,417/−2,036 over 38 files |
| U1a's `build.py` split (Oct 22) | 1.2.2 (`c0a2d6b`, through `main`) | +5,767/−1,765 over 38 files; `tools/build.py` +10/−4 |
| U1a done: `peq.py`, `ipod.py` upstream's (Oct 22) | 1.2.2 (`c0a2d6b`, through `main`) | +5,639/−1,729 over 36 files |
| U1b: `offsets.inc` split (Oct 22) | 1.2.2 (`c0a2d6b`, through `main`) | +5,172/−1,696 over 36 files; `patch/offsets.inc` +5/−0 |
| U1c: the M1 blocks out of `patch/*.c` (Oct 22) | 1.2.2 (`c0a2d6b`, through `main`) | +4,368/−1,665 over 36 files; `patch/` +671/−226 |
| After U1 (U1d: the M1 suites in `test/m1plus/`, Oct 23) | 1.2.2 (`c0a2d6b`, through `main`) | +1,417/−279 over 31 files |
| Pilot sync to 1.2.2 (U2, Oct 23) | 1.2.2 (`87e2417`) | +1,416/−278 over 30 files |
| Dev 21's fixes (Oct 23) | 1.2.2 (`87e2417`) | +1,417/−279 over 30 files: Coverflow's `STYLE_SCRLABEL_WHITE20C` |
| U3 step 1: sync to 1.2.9 (Oct 23) | 1.2.9 (`7116f34`) | +1,417/−283 over 30 files: `tidal.c`'s seam now one line (`TIDAL_ID_REG`) |
| U3 step 2: sync to 1.3.0 (Oct 23) | 1.3.0 (`92112b8`) | +1,420/−286 over 30 files |
| U3 step 3: sync to 1.3.8 (Oct 24) | 1.3.8 (`3744dac`) | +1,418/−285 over 30 files: `ringnav_input` and `library_music` lost a seam each |
| U3 step 4: sync to 1.3.9 (Oct 24) | 1.3.9 (`41844cc`) | +1,421/−285 over 30 files: the hold menu's `yslidable` (3 lines, `qm_open`) |
| U3 step 5: sync to 1.4.2 (Oct 24) | 1.4.2 (`7efbff5`) | +1,429/−287 over 30 files: MQA's icon name, the Apps row's `!M1PLUS`, `peq_boot` at `BOOT_MODE_RET` |
| The fork's README, left out (Oct 26) | 1.4.2 (`7efbff5`) | +1,468/−300 over 31 files: the polish and catch-up's seams since step 5; `README.md` had +7/−7 |
| Merge step: sync to 1.4.5 (Oct 26) | 1.4.5 (`6d50dc6`) | +1,494/−310 over 31 files: `list_toggle`'s `#if !M1PLUS`, the App Store's Rockbox rows, q2remote's `M1_GLOBALS` and its M1 rows in `remote.md` |
| Merge step: sync to 1.5.0 (Oct 27) | 1.5.0 (`d774d76`) | +1,474/−295 over 31 files: Display's sub-pages under `#if !M1PLUS`, Control Device Volume's row names, `SPOT_REFUSED_SUB`; the playlist editor's SQL seam gone |
| Five-feature batch (Oct 28; dev 13 device checks, manual exceptions recorded) | 1.5.0 (`d774d76`) | +1,485/−296 over 32 files: the CUE converter address and M1-only Streaming/Now Playing seams |
| Merge step: sync to 1.5.5 (Oct 30) | 1.5.5 (`4a23606`) | +1,533/−314 over 32 files: model-specific Folder video return address; existing navigation/seek include seams retained |
| Merge step: sync to 1.5.8 (Oct 30) | 1.5.8 (`d7c8594`) | +1,554/−310 over 32 files: deferred Coverflow gestures, Simple EQ shortcut and wheel QS seams; native animator easing field |
| 1.5.8 device-pass fixes (Nov 1) | 1.5.8 (`d7c8594`) | +1,573/−313 over 32 files: `FORCE_REFRESH` after a queue start, the subset resume's three `M1PLUS` lines, `TOO_LONG_PLAY` and `TOO_LONG_CHAPTERS`, and q2remote's Phys parsing |
| Merge step: sync to 1.5.9 on `feature/m1-ipod` (Nov 3) | 1.5.9 (`43a611f`) | +1,712/−345 over 32 files: Stock's outline moved to `m1plus_nav_outline.c`, Soloify's `special[]` row, the card apps' caps and `library_poll` seams |
| Phases 2 to 4.6 and Soloify on `feature/m1-ipod` (Nov 9) | 1.5.9 (`43a611f`) | +2,599/−499 over 33 files |
| Merge step: sync to 1.6.3 on `feature/m1-ipod` (Nov 9) | 1.6.3 (`cea52bb`) | +2,608/−490 over 34 files: `nightshift.c`'s and the watchdog's `M1PLUS` returns, the btvol `volume_dialog` seam, `ADDON_CAPS` without `game` |
| Merge step: sync to 1.6.4 on `feature/m1-ipod` (Nov 10) | 1.6.4 (`fb1890d`) | +2,579/−480 over 35 files: the M1's Display, System and Playback builders moved to `m1plus_nav_display.c`, `m1plus_nav_sysset.c` and `m1plus_nav_audioset.c`; `stale_heal`'s `!M1PLUS` |
| Merge step: sync to 1.6.7 on `feature/m1-ipod` (Nov 10) | 1.6.7 (`bf471b5`) | +2,598/−479 over 36 files: the theme engine's tables built for the M1 in `m1plus.py` (Minimal and Modern), Classic's Home bindings and `tick_gate` behind `!M1PLUS`, `client_h()`'s `UI_H`, `HSCROLL_*` and the player's flags as names |
| Merge step: sync to 1.7.0 on `feature/m1-ipod` (Nov 11) | 1.7.0 (`85fe884`) | +2,668/−425 over 36 files: `PAGE_X`'s CF_EDGE for page rows, `np_beside`'s M1 return, `M1_BACK_W` apart from Classic's `BACK_W`, the new Classic and raw-wheel paths behind `!M1PLUS` |
| Unported rounds 1 and 2 (Nov 15) | 1.7.0 (`85fe884`) | +4,616/−1,758 over 42 files |
| Merge step: sync to 1.7.1 (Nov 18) | 1.7.1 (`dc1c017`) | +4,620/−1,755 over 42 files: `np_full`'s restack under the column's parent, `np_line_hold`'s Q2-only `SCROLL_Y`, `lyric_seek` Q2-only beside the M1 scrub's |
| Merge step: sync to 1.7.3 (Nov 18) | 1.7.3 (`01a48b2`) | +4,631/−1,746 over 53 files: the same seams spread over 1.7.3's split `navigation.c` (`navigation.h`, `home.c`, `ratings.c`, `volume.c`, `library_lists.c`, `np_bar.c`, `playlists.c`, `theme_engine.c`, `coverflow_thumb.c`); `take_find`'s M1 line |
| Merge step: sync to 1.7.6 (Nov 18) | 1.7.6 (`37a37bd`) | +4,633/−1,747 over 54 files: `theme_rows`' M1 pair moved to `theme_engine.c`, the pull prompt's style in `band_create`, `lyrics.c`'s card-app lookup Q2-only |
| Merge step: sync to 1.8.1, stock V1.36 (Nov 23) | 1.8.1 (`272f6c6`) | +5,041/−1,768 over 60 files: about as before (staging over 1.7.6 was +5,044/−1,772 over 59); MQA and the scan limit moved into `m1plus_mqa.c` and `m1plus_scan_room.c` as V1.36 drops them, `bar_sync`'s M1 repaint gone into upstream's own |
| Merge step: sync to 1.8.4, `.scratch` to `0xbd0000` (Nov 30) | 1.8.4 (`69b92d6`) | +5,040/−1,768 over 60 files: flat (1.8.1's was +5,041/−1,768 over 60); the new seams are the five Q2 Pod rows' places in the enums and tables, `battery_now`'s M1 branch, `tidal_start`'s `TIDAL_ID_REG` and the M1's `SW_ROW` in `crossfade.c`; `patch/link.ld` and `build.py`'s `SCRATCH` are upstream's `0xbd0000` |
| Merge step: sync to 1.8.5, upstream's clang-format (Nov 30) | 1.8.5 (`ed18975`) | +5,170/−1,779 over 60 files: +130/−11 on 1.8.4's +5,040/−1,768, no new seam in upstream's files. clang-format wraps the M1's existing seams onto more lines (`spotify.c` +48, `coverflow.c` +34, `peq_player.c` +9/−3, `peq_ui.c` +7); `netupdate.c`'s `m1_hidden` (§105) is +8; and `peq.h`, `offsets.inc`, `boot.c` and `video.c` each include `m1plus_model.h` |
| Merge step: sync to 1.8.6 (Nov 30) | 1.8.6 (`839f6f8`) | +5,171/−1,779 over 60 files: flat (1.8.5's was +5,170/−1,779 over 60); the one new line is a blank line in `test/fw/test_video.py`, after the M1's two `@m1_only` icy cases |
| Merge step: sync to 1.8.7, navigation.c split (Nov 30) | 1.8.7 (`35da769`) | +5,181/−1,777 over 63 files (1.8.6's +5,171/−1,779 over 60): the three new files are upstream's `queue_menu.c`, `quick_settings.c` and `np_lyrics.c`, which now hold the seams that moved with their functions; the M1 seam count in upstream's files is unchanged at 264 |
| Merge step: sync to 1.8.8, 64 card apps (Dec 1) | 1.8.8 (`5c44a4d`) | +5,184/−1,787 over 64 files (1.8.7's +5,181/−1,777 over 63): the new file is `patch/app_store.c` (+14/−13, the M1's width: `UI_W`, `UI_W / 2 + 1` and `page_row_height(64)` in place of the Q2's 375, 188 and 64 px rows); `netupdate.c` is +39/−3 where it was +49/−5, losing its `SH_MAX` and `check()` seams now upstream has `SH_MAX 32`; `test/fw/test_netupdate.py` is one line fewer (+14/−1 from +15/−2), its `SH_MAX` now upstream's. The M1 seam count in upstream's files goes 264 → 263 |
| Merge step: sync to 1.8.9, Library apps and Classic Modern (Dec 1) | 1.8.9 (`dce673c`) | +5,187/−1,789 over 64 files (1.8.8's +5,184/−1,787 over 64): no new file in upstream's files and no new seam (the seam count stays 263); `addon.c` is +24/−5 (one more line under the M1's `#else` for 1.8.9's `ADDON_CAPS` words) and `crossfade.c` +31/−15 (from +29/−13: `GAPLESS_SW` and `ICON_SWITCH_ON` name the switch per model). The flat look, the Library's Apps row and Hide Apps are upstream's code in files the M1 already touches, with the M1's rows beside them |
| Merge step: sync to 1.9.0, Books and Videos out (Dec 5) | 1.9.0 (`afaeac7`) | +5,099/−1,796 over 65 files (1.8.9's +5,187/−1,789 over 64): upstream now types stock's objects, which the M1's seams follow, so most of the 32 conflicted files were retyping; `.scratch` ends at `0xbfb310`, 52,464 B under `0xc08000` (66,912 B at 1.8.9) |
| Merge step: sync to 1.9.1, `.scratch` to `0xc1f694` (Dec 5-6) | 1.9.1 (`d96058c`) | +5,116/−1,800 over 68 files (1.9.0's +5,099/−1,796 over 65): the three new files with M1 lines are `app_user.c` (+4), `card_rules.c` (+1) and `side_seek.c` (+1); the other upstream files that are new in 1.9.1 (`language.c`, `card_theme.c`) carry none. `.scratch` is `0xbf0000`–`0xc1f694`, 194,196 B of state (176,912 B at 1.9.0), 100,716 B under `0xc38000` (`SCRATCH_MAX` + 32 KB; 52,464 B at 1.9.0); the payload's room under `SCRATCH` is 161,720 B |
| Merge step: sync to 1.9.2 (Dec 7) | 1.9.2 (`0cf5606`) | +5,184/−1,827 over 71 files (1.9.1's +5,116/−1,800 over 68): the one new upstream file, `sleep_row.c`, carries no M1 line; `language.c`, new in 1.9.1, gains one (+1/−1). `.scratch` is `0xbf0000`–`0xc1f764`, 194,404 B of state (194,196 B at 1.9.1), 100,508 B under `0xc38000` (`SCRATCH_MAX` + 32 KB; 100,716 B at 1.9.1); the payload's room under `SCRATCH` is 147,592 B (161,720 B at 1.9.1) |
| Merge step: sync to 1.9.4 (Dec 7) | 1.9.4 (`90c01a7`) | +4,998/−1,824 over 73 files (1.9.2's +5,184/−1,827 over 71): the two new upstream files with M1 lines are `lock_glance.c` (+1/−1) and `shortcut_pick.c` (+10/−1); `test/remote.py` falls from +200/−1 to +1/−1 (upstream's own, the M1's checks moved to `test/unit/test_m1plus_q2remote.py`), and `navigation.c` is +603/−93 (+609/−96). `.scratch` is `0xbf0000`–`0xc1fdfc`, 196,092 B of state (194,404 B at 1.9.2), 98,820 B under `0xc38000` (`SCRATCH_MAX` + 32 KB; 100,508 B at 1.9.2); the payload's room under `SCRATCH` is about 124,360 B (147,592 B at 1.9.2) |
| Merge step to upstream 1.9.6 (Dec 9) | 1.9.6 (`539184f`) | +5,033/−1,843 over 77 upstream files, from +4,998/−1,824 over 73. The payload spans 874,520 B with 108,520 B before `SCRATCH`. `.scratch` is `0xbf0000`–`0xc21f7c`, with 204,668 B of state and 90,244 B of room under `0xc38000`. |
| Merge step to upstream 1.9.7 (Dec 9) | 1.9.7 (`c85ae4c`) | +5,064/−1,845 over 78 upstream files, from +5,033/−1,843 over 77. `netservice.c` adds the V2.1 guard for the Q2's Link Last.fm row (+1/−1). V0B0m's payload is 856,664 B with 126,376 B under `SCRATCH`. `.scratch` spans `0xbf0000`–`0xc22118`, using 205,080 B with 89,832 B of room under `0xc38000`. |
| Merge step to upstream 1.9.8 (Dec 9) | 1.9.8 (`3737c637`) | +5,068/−1,848 over 78 upstream files, from +5,064/−1,845 over 78. The new guards keep the two card resume and page-open call sites and the Automatic Uploads row on Q2. V0B2m's payload is 859,208 B with 123,832 B under `SCRATCH`. `.scratch` is `0xbf0000`–`0xc22118`, with 205,080 B in use and 89,832 B under `0xc38000`. |
| Merge step to upstream 1.9.9 (Dec 10) | 1.9.9 (`c851e2bd`) | +5,203/−1,858 over 93 upstream files, from +5,068/−1,848 over 78. The navigation and Cover Flow splits spread the V2.1 seams across their new owners. V0B6m's payload is 867,816 B with 115,224 B under `SCRATCH`. Its `.scratch` uses 205,160 B with 89,752 B free ([progress §127](m1plus-progress.md#127-merge-step-to-upstream-199-dec-10)). |
| Release B port round (Dec 11) | 1.9.9 (`c851e2bd`) | +5,370/−1,866 over 96 upstream files. V0B8m uses 883,768 B with 99,272 B under `SCRATCH`. `.scratch` spans `0xbf0000`–`0xc223a8`, using 205,736 B with 89,176 B available under `0xc38000`. |
| Merge step to upstream 2.0.0, stock V1.39 (Dec 12) | 2.0.0 (`e6045117`) | +5,646/−1,920 over 96 upstream files, from +5,706/−1,956 over 97 at 029d2b0e: `photos.c` and `radio.c` went with their seams, and `test/bt_resample.py` (+982/−968) stays the most changed. The Q2 update.tar is 2.0.0's byte for byte; the M1 build stops at V1.39's bluealsa words (the V2.3 rebase's Part B). |
| Merge step to upstream 2.0.4 (Dec 19) | 2.0.4 (`bd67ebcf`) | +5,514/−1,987 over 103 upstream files, from +5,301/−1,867 over 100 at 2.0.3. The new guards keep Q2-only settings, stock queries and idle source controls on Q2, and the moved marquee, confirm and navigation seams follow upstream's new owners. V0D0m's payload is 922,936 B ([progress](m1plus-progress.md#upstream-204-sync)). |
| Merge step to upstream 2.0.5 (Dec 19) | 2.0.5 (`0d1c7bc9`) | +5,540/−1,987 over 103 upstream files, from +5,514/−1,987 at 2.0.4. The lyric tap and the Q2 queue menu's reset add their seams. V0D5m's payload is 929,416 B ([progress](m1plus-progress.md#upstream-205-sync)). |
| Merge step to upstream 2.0.6 (Dec 21) | 2.0.6 (`078df863`) | +5,584/−2,017 over 103 upstream files, from +5,540/−1,987 at 2.0.5. Mono Audio's row form, the Pinned App guard and the Knob rows' move to the end of the POD enum add their seams. V0DKm's payload is 981,144 B ([progress](m1plus-progress.md#upstream-206-sync)). |
| Merge step to upstream 2.0.7 (Dec 22) | 2.0.7 (`8f8246c3`) | +5,702/−2,090 over 104 upstream files, from +5,584/−2,017 over 103 at 2.0.6. The M1's Bluetooth rows move to `m1plus_nav_btrows.c`, and Now Playing's page name and layout count become names (`NP_PAGE_BAR`, `NP_LAYOUTS`). V0DQm's payload is 990,952 B ([progress](m1plus-progress.md#upstream-207-sync)). |
| Merge step to upstream 2.0.8 (Dec 25) | 2.0.8 (`3e91ffef`) | +6,134/−2,156 over 115 upstream files, from +6,040/−2,091 over 113 after the unported queue's round 2. The guards for the stereo stage, the keyboard rows and Hi-Res's views add their seams. V0IUm's payload is 1,036,936 B ([progress](m1plus-progress.md#upstream-208-sync)). |
| Merge step to upstream 2.0.9 (Dec 26) | 2.0.9 (`96429d86`) | +6,333/−2,186 over 119 upstream files, from +6,321/−2,185 over 119 at 2.0.8-m1.1. The guards for Pinned App's Games, Home's Streaming list and the stereo shortcuts add their seams. V0L4m's payload is 1,063,912 B ([progress](m1plus-progress.md#upstream-209-sync)). |
| Merge step to upstream 2.1.0 (Dec 26) | 2.1.0 (`0d329e1c`) | +6,348/−2,192 over 120 upstream files, from +6,333/−2,186 over 119. The guards for Smart Width, Dynamics and the DSP Panel add their seams, and the M1's export keeps its own question. V0L6m's payload is 1,068,536 B ([progress](m1plus-progress.md#upstream-210-sync)). |
| Merge step to upstream 2.1.1 (Dec 26) | 2.1.1 (`351ff8a7`) | +6,369/−2,203 over 122 upstream files, from +6,348/−2,192 over 120. The guards for the whole-scan flag and the M1's Sleep Timer add their seams. V0LDm's payload is 1,083,320 B ([progress](m1plus-progress.md#upstream-211-sync)). |
| Merge step to upstream 2.1.2 (Dec 28) | 2.1.2 (`29d7e33b`) | +6,662/−2,302 over 129 upstream files, from +6,369/−2,203 over 122. The round 4 ports since 2.1.1 are in it. V0O7m's payload is 1,106,488 B ([progress](m1plus-progress.md#upstream-212-sync)). |
| Merge step to upstream 2.1.3 (Dec 28) | 2.1.3 (`17c7890c`) | +6,666/−2,304 over 129 upstream files, from +6,662/−2,302 over 129. The guards for the Listening Room and Smooth Crossfade add their seams. V0OEm's payload is 1,113,788 B, with its state in a segment of its own ([progress](m1plus-progress.md#upstream-213-sync)). |
| Merge step to upstream 2.1.4 (Dec 30) | 2.1.4 (`bb6b0606`) | +7,144/−2,415 over 136 upstream files, from +6,666/−2,304 over 129. Import Playlists' sites, the DSE rooms' guards and the settings backup's blur records add their seams. V0QEm's payload is 1,133,228 B |
| Merge step to upstream 2.1.6 (Jan 2) | 2.1.6 (`ac074a4c`) | +7,312/−2,432 over 138 upstream files. The stack guards, stream checks and transfer shutdown use V2.3's sites. V0RCm's payload is 1,157,260 B ([progress](m1plus-progress.md#upstream-216-sync)). |
