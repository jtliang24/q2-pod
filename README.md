# Q2 Pod for the Shanling M1 Plus

<p align="center">
  An unofficial port of <a href="https://github.com/DiamondBond/q2-pod">Q2 Pod</a>, the firmware mod for the Shanling Q2, to the <b>Shanling M1 Plus</b>.<br>
  Q2 Pod's iPod UI, PEQ, Cover Flow, ratings, lyrics, Spotify and more, laid out for the M1 Plus's portrait screen and knob
  on top of its stock firmware V2.3.
</p>

<p align="center">
  <a href="https://github.com/jtliang24/q2-pod/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/jtliang24/q2-pod?style=flat-square&color=3D424B&label=release"></a>
  <a href="#features"><img alt="Device: Shanling M1 Plus" src="https://img.shields.io/badge/device-Shanling%20M1%20Plus-B99AC8?style=flat-square"></a>
  <a href="https://github.com/DiamondBond/q2-pod"><img alt="Upstream: Q2 Pod" src="https://img.shields.io/badge/upstream-Q2%20Pod-6E8BA8?style=flat-square"></a>
  <a href="LICENSE"><img alt="License: GPL-3.0" src="https://img.shields.io/badge/license-GPL--3.0-D77868?style=flat-square"></a>
</p>

<p align="center">
  <b><a href="https://github.com/jtliang24/q2-pod/releases/latest">Download</a></b> ·
  <b><a href="#install">Install</a></b> ·
  <b><a href="docs/m1plus-changelog.md">Changelog</a></b> ·
  <b><a href="docs/m1plus-unported.md">Not ported yet</a></b>
</p>

<p align="center">
  <img src="assets/screenshots/m1plus/home.png" width="200" alt="Home in Split: the playing album's cover over the menu">
  <img src="assets/screenshots/m1plus/now-playing.png" width="200" alt="Now Playing with the cover, track, progress bar and controls">
  <img src="assets/screenshots/m1plus/cover-flow.png" width="200" alt="Cover Flow browsing albums">
</p>
<p align="center">
  <img src="assets/screenshots/m1plus/streaming.png" width="200" alt="Streaming lists Tidal, Podcasts, Soloify, AirPlay and Configuration">
  <img src="assets/screenshots/m1plus/apps.png" width="200" alt="Library's Apps page lists installed card apps">
  <img src="assets/screenshots/m1plus/app-store.png" width="200" alt="The App Store's Apps tab with apps to install">
</p>

> [!NOTE]
> **Have a Shanling Q2?** This repository is the M1 Plus port. Get Q2 Pod for the Q2 from
> [DiamondBond/q2-pod](https://github.com/DiamondBond/q2-pod), and report M1 Plus problems
> [here](https://github.com/jtliang24/q2-pod/issues), not upstream.

## What it is

[Q2 Pod](https://github.com/DiamondBond/q2-pod) by DiamondBond patches the Shanling Q2's stock firmware.
The M1 Plus runs software from the same family (the same CPU, GUI toolkit, audio daemon and library database),
so this fork builds Q2 Pod's features into the M1 Plus's stock firmware: V2.3 since 2.0.0-m1.1, V2.1 before.

Since 1.7.0-m1.1 the M1 Plus runs **Q2 Pod's iPod UI** as its only UI, as the Q2 does, reflowed for the M1 Plus's
portrait touchscreen and its knob. The port came first, then the fork went back to following upstream release by
release. Releases up to 1.5.8-m1.1 kept the stock look, with Q2 Pod's features behind a **Q2 Pod** card on Home.

Each release carries an upstream Q2 Pod release and an M1 revision: `1.4.2-m1.1` is Q2 Pod 1.4.2's first M1 Plus build.
The fork follows upstream by merging each of its release tags.

## Features

- **Home:** **Split** puts the playing album's cover over the menu. **Full** and **Carousel** are the other layouts. The status bar shows the sample rate, the clock and a
  back chevron on every page.
- **Now Playing:** the cover, "11 of 33" in the queue, a heart to rate the song and **⋯** for its options, with the
  controls and View Queue underneath. In **System settings → Appearance → Now Playing**, set
  **Layout** to **Left**, **Centred** or **Centred 1.x**. Double-press Centre to scrub. In full-screen lyrics, tap a synced line to jump to it.
- **Cover Flow:** iPod-style covers, with the side covers edge-on. It opens on the playing album and follows it.
  **Fast Navigation** jumps a year at a time on a fast spin of the knob, a **Position Bar** shows where you are, and
  **Playlist View: Cover Flow**, in **Playback → Library & Folders**, shows Playlists as covers.
- **Streaming:** Tidal, AirPlay and the streaming card apps you install, each with its own icon. **Soloify** plays
  Spotify through Soloist, and Spotify (Premium) installs as a card app. Untick a service in **Configuration** to hide it.
- **Apps and the App Store:** **Library → App Store** installs card apps from GitHub over Wi-Fi, checks each zip's
  SHA-256 first, and shows **INSTALL**, **UPDATE** or **INSTALLED** on each row. **Check for Updates** checks them all
  at once. Apps with a Library row, such as File Browser, Utilities and Vault, are listed under **Library → Apps**,
  and games from the **Games** tab under **Library → Games**. The App Store's apps and games are written for the Q2.
  Most work on the M1 Plus, but that isn't guaranteed, and ones that lean on the Q2's wheel may not work as expected.
- **Themes and knob:** **Minimal** and **Modern**, in Light Mode or dark, with your accent, and Night Shift.
  **Knob: Navigation** turns the volume knob into list navigation.
- **Library:** Shuffle, Era, Ratings, Most Played, Long Songs and Hi-Res, plus Podcasts and Audiobooks when their
  folder is on the card.
- **EQ:** the 30-band parametric EQ with a live curve, Auto preamp for each sample rate, **EQ per Output**, and presets
  you can export to and import from the card.
- **Playback:** Crossfade, ReplayGain, gapless playback and Shuffle Albums and Folders. The queue survives a reboot,
  and View Queue lists it in play order, with **Save Queue as Playlist**.
- **Ratings and playlists:** rate songs and albums 0–5 hearts, then browse Top Rated, Loved and rated albums. Hold a
  playlist's row to add songs (with a search), move them and remove them.
- **Lyrics and covers:** lyrics from a track's tags, and lyrics and covers found online.
- **Audiobooks and podcasts:** `.m4b` audiobooks with chapters (including ones split by a CUE sheet), and podcasts
  resume where you stopped.
- **Lock screen, Bluetooth and battery:** a large clock and wallpapers, built-in or your own. LDAC HQ at 990 kbps and
  Resume on Connect. Battery History, and Standby Limit, which powers the player off after a long Standby.
- **Network update:** **System settings → System Update → Network update** installs new releases over Wi-Fi.

Not on the M1 Plus yet: Theme: Classic, the Theme Store and card themes.
[m1plus-unported.md](docs/m1plus-unported.md) lists each one and why.

## Install

**Requirements:** a Shanling M1 Plus on stock firmware V2.1 or V2.3 (or any build from this repository), a microSD card,
a USB-C cable and a computer.

> [!IMPORTANT]
> Charge the M1 Plus before you start, and back up anything on the card you can't lose.
> Flashing firmware carries risk.

1. **Download** `update.bin` from the [latest release](https://github.com/jtliang24/q2-pod/releases/latest). Releases up to 1.9.9-m1.1 carry it in `M1Plus.Firmware.<version>.zip`: unzip that.
2. **Plug the M1 Plus into your computer** with the USB-C cable. The card shows up as a drive.
3. **Copy `update.bin`** to the **root** of the card (not inside a folder), then eject and unplug.
4. **Update:** open **System settings → System Update → TF card update**. Leave the card in until the player restarts.

## Using it

- **Back:** tap the chevron at the top left of every page. Hold it to return to Now Playing or Home.
- **Long-press** a row, or hold Play/Pause, to open the hold menu: Go to Album and Artist, playlist and queue options, and ratings.
- **Knob: Navigation**, the default, turns the volume knob into list navigation: turn to move, press to open, and
  Previous goes back. **Knob: Volume** keeps it a volume knob. Both are in **System settings → Controls**.
- **Settings** use the iPod's rows. In **System settings**, **Appearance** holds the theme, Light Mode, accent, Home,
  Shortcut, the status bar and Now Playing, **Display → Cover Flow** its rows, and **Controls** the knob's settings.

## Updating

Repeat the [install steps](#install) with the newest release. Your settings, ratings and play counts are kept.
On a release after 1.9.9-m1.1, **System settings → System Update → Network update** does it over Wi-Fi instead: it
fetches the newest release's `update.bin` to the card, checks it and runs the same TF card update.
The updater refuses the build that's already installed, so only a different one goes on.

## Restoring stock firmware

Put the matching Shanling stock `update.bin` at the root of the card and run the same **TF card update**.
Use V2.3 for 2.0.0-m1.1 and later, and V2.1 for 1.9.9-m1.1 and earlier.

## For developers

The M1 Plus build sits beside upstream's Q2 build: `tools/build.py` hands M1 Plus input to `tools/m1plus.py`,
the M1 code lives in `patch/m1plus_*`, and its suites in `test/m1plus/`. The Q2 builds from this tree stay
byte-identical to upstream's.

- [Building](docs/building.md): `nix develop -c python3 tools/build.py "<M1 Plus Firmware V2.3.zip>" --out <fresh dir>`
- [The M1 Plus port](docs/m1plus.md): the hardware, the firmware's layout and how the port works
- [Syncing with upstream](docs/m1plus-sync.md) · [Releasing](docs/m1plus-releasing.md) · [Roadmap](docs/m1plus-roadmap.md) · [Unported features](docs/m1plus-unported.md) · [Progress log](docs/m1plus-progress.md)
- [Remote control (dev builds)](docs/remote.md) · [Internals](docs/internals.md)

## Credits and license

Q2 Pod is [DiamondBond](https://github.com/DiamondBond)'s work. This fork only ports it to the M1 Plus.
If it has made your player better, consider [supporting Q2 Pod on Ko-fi](https://ko-fi.com/diamondbond).

The code, tools, tests, documentation and artwork, Q2 Pod's and this port's, are under the
[GNU General Public License, version 3](LICENSE) (GPL-3.0-only), as upstream's are from Q2 Pod 1.7.2 on.
The fonts in `assets/fonts` keep their own licences: Liberation Sans (OFL, shipped cut down and unhinted, with a ▶
added, and renamed Q2 Pod Sans) and TeX Gyre Heros (GUST Font License, shipped cut down and unhinted, with a ▶ added,
and renamed Q2 Pod Classic Light, see `assets/fonts/README-classic-light.txt`). The Shanling firmware
included in release images remains Shanling's. Neither Q2 Pod nor this port is affiliated with Shanling or Apple.
Cover Flow, iPod and AirPlay are trademarks of Apple Inc.
