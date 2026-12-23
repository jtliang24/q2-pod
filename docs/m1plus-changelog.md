# M1 Plus changelog

Releases of Q2 Pod for the Shanling M1 Plus, newest first. Each is named after the upstream release it
carries and an M1 revision, `<version>-m1.<n>`. `tools/release_m1.py` takes the top entry's name and
turns its text into the release notes, as `tools/release.py` does with [changelog.md](changelog.md).
Upstream's changes are in that file.

- **2.0.7-m1.1**:
  - Playlists: holding a playlist's cover and choosing **Import Playlists** asks and imports. It closed the covers and did nothing.
  - Playlists: hold a playlist and choose **Repair Playlist** to find songs whose files you moved or renamed. Run **Update Local Music** first.
  - Library: after **Update Local Music** or **Scan Folders**, a favourite whose file you moved finds its song again. The 2.0.0-m1.1 notes said so, but it didn't work until now.
  - System: **Reset Settings** is **Backup & Reset**, with **Export Settings** and **Import Settings**. The backup is `M1 Plus Settings.q2` at the top of the card. It leaves out volume, sound output, Wi-Fi, Bluetooth, accounts, the lamp, Auto Scan, automatic time, library sort order and CD settings, and the M1 doesn't take a Q2's.
  - Covers: a very large picture, or an Ogg file with very large artwork, is read outside the player, which it could end. If there isn't enough memory for it, the song shows no cover.
  - Playback: **Play Next** no longer leaves the replaced song's file open in the player. A stop just after a song change no longer frees that song twice.
  - Battery: the queue and a long track's place are saved when the last low-battery message opens.
  - Chapters: the program that reads a file's chapters has a memory limit, so a very large cover in the file can't use up the player's memory.
  - Card apps: an app that asks for a queue of web addresses, which the M1 can't play yet, no longer hangs the player. The App Store no longer shows **Themes**, as the M1 has no theme picker.
  - Security: names of files on the card, and of a CD's album and songs, can't run as commands. Long names and bad replies from the CD databases, too-long Tidal addresses and odd AirPlay cover names no longer reach the player's fixed buffers. A CD whose title or artist is over 63 bytes gets no cover from MusicBrainz.

- **2.0.5-m1.1**:
  - Q2 Pod 2.0.5 for the Shanling M1 Plus, based on stock firmware V2.3. Upstream's changes since 2.0.0 that run on the M1 Plus are below; Q2 Pod's own changelog has the rest.
  - Spotify and Soloify are card apps on the same card-app host as the Q2. After you update, install Spotify's `.librespot` package from **Library → App Store**. Soloify 0.0.3 uses its own `.soloify` ZIP and keeps existing pairing, Delay and Quality. Install [Soloify v0.0.2](https://github.com/jtliang24/q2-soloify/releases/tag/v0.0.2) if you roll back to M1 Plus firmware before this release.
  - **Streaming → Soloify → Configuration** follows Account. Changes apply on the next relay connection. Stop and reopen Soloify to apply them immediately.
  - Double-press Centre on a seekable source's Now Playing page to scrub.
  - In **Display → Appearance → Now Playing**, choose **Left**, **Centred** or **Centred 1.x**. Reopen Now Playing to see the change.
  - In full-screen lyrics, tap a synced line to jump to it. If the song is paused, it stays paused until you press Play.
  - Page and Now Playing slides take 200 ms.
  - **Accent: Red**, after Pink, is the red of the red Q2.
  - The App Store lists **Bandcamp**, **Listen Together**, **Upcoming** and **Yandex Music**.
  - **Memory Playback** restores long queues faster when the songs are on the card but outside the library.
  - Library: after **Go to Artist** or **Go to Album**, Back returns through the pages you came from. Albums reopened as the artist's albums.
  - Not on the M1 Plus yet: a genre's albums in **Library → Genres**, **Song Options** from Now Playing's **⋯**, Export and Import Settings and **Run Setup Again**, the **NOS** digital filter, AirPods listening modes and battery levels, separate Light Mode and Night Shift Auto times, Recently Added albums, card themes' Now Playing artwork and icons, card apps' station lists and Cover Flow, and the rest of the port report (docs/m1plus-unported.md).

- **2.0.0-m1.1**:
  - Q2 Pod 2.0.0 for the Shanling M1 Plus, now based on stock firmware V2.3. Upstream's changes since 1.9.9 that run on the M1 Plus are below; Q2 Pod's own changelog has the rest.
  - Updating from 1.9.9-m1.1: copy `update.bin` to the root of the card and run **TF card update**, as before. It moves the player from V2.1 to V2.3 in one step, with no stock V2.3 to install first.
  - **System Update → Network update** installs new M1 Plus releases over Wi-Fi: it fetches the latest release's `update.bin` to the card, checks its size and SHA-256, and runs **TF card update**. Home tells you when a newer release is out. Shanling's online update, which offered stock firmware on that row, is gone.
  - A release's download is `update.bin` alone, with no ZIP and no `SHA256SUMS`. The release notes list its SHA-256.
  - V2.3: Home and Streaming have no HiFi Music, as stock V2.3's Home and upstream have none. **Update Local Music** no longer stops at 65,000 songs. A playlist keeps the order Edit Playlist's Move Up/Down gives it: V2.3's playlist sort isn't offered.
  - Photos and Internet Radio are no longer built in, as in Q2 Pod 2.0.0: the Library has no **Photos** row, and Streaming and its Configuration no **Internet Radio**. The card's `Photos` and `Radio` folders stay as they are.
  - Library: an MP3 whose ID3v2 tag has an empty frame, or an old ID3v2.2 cover picture, shows its artist, album and title, where it showed under **Unknown Artist**. Run **Update Local Music** once.
  - Playback: with a shuffle on, Now Playing's "1 of 600" counts the songs in the order they play, and **View Queue** lists them in that order: the songs that played, the playing one, then the next. Hold Play/Pause and pick **Save Queue as Playlist** to save the queue as **Queue 1**, **Queue 2** and so on in Playlists.
  - Lock screen: a song changed while it is up, by a skip or at a song's end, shows its own title and artist. It kept the last song's.
  - Ratings: the card's `.ratings.tsv` carries your ratings and favourites to another player with Q2 Pod. After **Update Local Music**, a favourite whose song you moved or renamed finds it again. An artist's covers in Cover Flow end with a **Favourites** card when any of the artist's songs is a favourite.
  - EQ: **Export to SD /EQ**, under **Import from SD /EQ** in the presets, writes every saved preset to the card's `EQ` folder as a `.txt` file that Import reads back.
  - Defaults: **Scan Song Durations** is on, **Playlist View** is **Cover Flow** and Home's **Shortcut** is **Playlists**. A setting you made before stays as you set it.
  - Playlists: Edit Playlist names the playlist when it asks before it takes a song out, and holding the centre cover in Playlists' Cover Flow opens its menu.
  - App Store: an app's zip is checked against the SHA-256 its release records before it installs, as on the Q2.
  - Wi-Fi transfer refuses an upload named `update.bin` or `update.bin.part` to the top of the card, and another website can no longer use the transfer page in a frame.
  - Not on the M1 Plus yet: 2.0.0's Theme Store and card themes, first-run Setup with its Tips, About's Credits, Startup Screen, the new keyboard, the full-screen Centred Now Playing, Bluetooth's Auto Reconnect row, Auto-shutdown's longer times, the Sleep Timer as a Shortcut, card apps that play on Now Playing or hand it stations, such as the Internet Radio app, Link Last.fm, the rebuilt open-source libraries, and the rest of the port report (docs/m1plus-unported.md).

- **1.9.9-m1.1**:
  - Q2 Pod 1.9.9 for the Shanling M1 Plus, based on stock firmware V2.1.
  - Home Shortcut has a picker with library destinations and compatible card apps. Cover Flow's optional Position Bar now supports touch scrubbing.
  - Appearance adds **Show Sample Rate** for wired playback. Power asks for confirmation when enabling Auto-standby or enabling Auto-shutdown with Charge Limit on.
  - Compatible M1 Plus card apps can add rows to Network, use shared player controls and EQ, and open full-screen from Library or Home Shortcut.
  - **App compatibility:** Custom apps written for the Q2 may not work on the M1 Plus. Apps that use the Q2's screen, controls, or other hardware may need an M1 Plus build.
  - The Auto-standby and Auto-shutdown warning text can be clipped on the M1 Plus screen. Both buttons remain visible.

- **1.8.9-m1.1**:
  - Q2 Pod 1.8.9 on the M1 Plus's stock firmware V2.1. Upstream's changes since 1.7.6 that run on the M1 Plus are below; Q2 Pod's own changelog has the rest.
  - Library: **Apps** and **App Store** are on the Library page, each with its own icon. **App Store** moved here from System settings. **Apps** lists the card apps that have a Library row, such as Utilities and Weather, and shows once one is installed. **Hide Apps** and **Hide App Store** in Display → Appearance take each row away.
  - App Store: two tabs, **Apps** and **Games**, with each app's developer under its name and its state at the row's end: **INSTALL**, **UPDATE** or **INSTALLED**. One **Check for Updates** checks both tabs over one connection, says **Can't reach GitHub** soon when it can't, and a press stops it at once. An app that isn't in Q2 Pod's list installs from `.q2/custom-sources.list` on the card, one `owner/repo Name` a line. AirPlay and RockWheel, which don't run on the M1 Plus, have no row.
  - Home: **Hide Streaming** and **Hide Folder** in Appearance take those rows off Home's list; Carousel keeps their cards. **Shortcut** in Controls cycles Favorites, Shuffle, Rated Albums, Playlists, Artists, Albums, Podcasts, Audiobooks and **None**, which takes the Shortcut row off Home.
  - Display: **Night Shift**, on Display's page before Appearance, warms the screen, On or Auto in the evening, with a slider for how warm. Modern draws Now Playing's title bold.
  - Cover Flow: the covers stand as an iPod's do, the side covers edge-on and closer together; Minimal and Modern keep them dimmed with rounded corners. It opens on the playing album, and while it rests there it follows the song to its next album.
  - Cover Flow: Display → Cover Flow adds **Fast Navigation**, **Scan Song Durations** and **Position Bar**. With Fast Navigation on and **Sort: Year**, a fast spin of the knob jumps a year at a time, the year shown big. Scan Song Durations measures new songs after each **Update Local Music**, so an album's songs show their lengths. The Position Bar shows where you are as you browse, then fades.
  - Cover Flow: **Playlist View: Cover Flow** opens Playlists as covers: a playlist's own picture (`name.jpg` or `name.png` in `_explaylist_data`), else the covers of its first albums. Centre opens a playlist, and a cover's hold offers **New Playlist**.
  - Library: a `database.ignore` file in a folder keeps its songs out of the Library, Era and Cover Flow after the next **Update Local Music**, and a `database.unignore` in a subfolder brings those back. **Scan Folders** keeps your ticks as you move between folders, until you leave the page.
  - Library: **Most Played** takes in new songs again once its 512 places are full. Era, Most Played, the Ratings lists, an artist's page, **Shuffle Albums** and **Shuffle Folders** open sooner and need less memory on a big library, and Edit Playlist's **Add Songs** lists the first 500 songs, with a search for the rest.
  - Playback: turning **Crossfade** on turns **Gapless** on, and Gapless stays on while Crossfade is, after a restart too. Simple EQ gets a **Presets** button between Enabled and R, which opens the stock presets, and both EQs take less of the processor, with the same sound.
  - Streaming: a card app's own icon shows on its Streaming row. Ogg Vorbis and Opus radio stations show the song their stream names. Tidal lists playlists, albums and favourite tracks past the first 50.
  - Battery: **Battery History**, the last row of Idle's second page (swipe left, then scroll down), graphs and lists how the battery has fallen since the charger was unplugged, kept through Standby and power-off. **Export Log** saves it as `battery-log.txt` on the card.
  - Date and time: 43 time zones, each with its offset now, west to east; the zone you had is kept. With **Knob: Navigation**, the knob sets **Set Time Manually**'s outlined field and Centre moves to the next, saving on the day.
  - Controls: holding Play/Pause opens the hold menu after 0.7 s, as holding Previous does where it is Back. SyncLink's play/pause and track keys work under **Buttons Lock** with the screen off. Knob: Navigation moves through Tidal's and HiFi Music's store pages.
  - Text: Vietnamese letters show in titles, artists, file names and lyrics. Curly quotes in tags show without a wide gap, and the rating picker's hearts are one size. A long label holds about 1.5 s at its start and its end, and the selected row's title scrolls three times, then rests.
  - Wi-Fi transfer: the page is in English, takes folder uploads, and keeps every name as typed: a file or folder named with `$(…)` or a backtick no longer runs as a command on the M1 Plus. Choosing no lyrics, or picking a cover, in **Download Cover & Lyrics** is just as safe with such a name.
  - USB and Bluetooth: once the computer ejects the card, USB Storage reads **OK to Disconnect**, and the USB screen shows no clock. Folder lists OTG only with a USB drive in. A car that connects by itself plays within a second or two, where it could run silent for half a minute.
  - System: a crash or an empty battery while a setting is saved no longer resets every setting, and a damaged PNG cover counts as missing instead of running the player out of memory. A reset leaves Standby off. The M1 Plus always starts in English, and System Setting has no Language row.
  - System: no "TF card" message after waking from Standby; a prompt closed late, as when the screen turns off under it, no longer risks a restart; Quick Settings can't be pulled down over **Shut Down?**; and the CD rip's closing message reads in Light Mode. About: tap **Wi-Fi MAC**, or press Centre on it, to see the whole address.
  - Known issues: the App Store's list has no Soloify row, though an installed Soloify keeps its Streaming row; the **Games** tab lists games that install but can't be opened on the M1 Plus; and, as in 1.7.6-m1.1, a tap on View Queue's playing row starts the song again, and a **Play Next** while the next song is ready keeps that song's file open until the player restarts.
  - Not on the M1 Plus yet: **Theme: Classic** and Classic Modern, Modern's flat look, the settings restack's page order (which gives Battery History a place of its own), the USB charging guard, Cover Flow's flick, English for V2.1's remaining Chinese text, the card-app capabilities that come with the next release, Network Update, Tidal Downloads, automatic scrobble uploads, Games, and the rest of the port report (docs/m1plus-unported.md).

- **1.7.6-m1.1**:
  - Q2 Pod 1.7.6 on the M1 Plus's stock firmware V2.1. Upstream's changes since 1.7.0 that run on the M1 Plus are below; Q2 Pod's own changelog has the rest.
  - Playback: the player catches up with the Q2's. MP3, AAC, Opus and Vorbis albums play gapless with no click between tracks, a change of sample rate lets the last track finish before it switches, and Pause, Play, Next and Previous answer sooner. A stream that stops for a while, as when Wi-Fi drops out, carries on from where it stopped.
  - Playback: Crossfade, the visualizer and the EQ read each track's length right. They read the wrong value before.
  - Playback: a FLAC cut short, a broken DSD, ISO, AAC or WMA file, a genre tag over 128 characters or a status check between tracks no longer stalls or stops the player, and the song before a broken file plays to its end. **Play Next** on a long queue no longer risks a restart.
  - System: if the M1 Plus freezes, a watchdog restarts it and `q2-crash.log` on the card says what it was doing. The card keeps the two logs before the newest as `q2-crash.log.1` and `q2-crash.log.2`. A restart or a card update saves the queue first.
  - Battery: the status bar, **Percent** and the lock screen show the battery's real charge. On the cable they used to follow the charging animation. Percent stays one colour when charging ends.
  - Library: Songs and the other lists no longer hold on to more memory each time they open. On a big library, opening an album, **Go to Album** and **Recently Added** are faster after the next **Update Local Music**, which no longer sometimes skips the update without a word. **Frequent** is gone: **Most Played** lists your most played songs.
  - Library: adding an album to your favourites, or rating it five hearts, makes its songs favourites too.
  - Playlists: a new or imported playlist never takes another's place, and deleting several ticked playlists at once deletes them all.
  - Lyrics: tap the lyrics to fill the screen in every layout; a hold there keeps them full screen. The last lines stay in the middle, with no stray earlier line under them, and lyrics you scrolled stay where you left them. An .lrc with emoji or Korean text reads right.
  - Internet Radio: iHeart stations, such as KIIS FM, show the artist and song instead of raw text.
  - App Store: **Check for Updates** is the first row and says how many apps can be updated. The list holds up to 32 apps, so Soloify still fits beside upstream's.
  - Cover Flow: a large PNG or progressive JPEG cover no longer risks a restart while Cover Flow builds its covers.
  - EQ: a long preset name stays on the right, cut short with an ellipsis. The PEQ's messages break between words and keep clear of the screen's edges.
  - Bluetooth: the buttons of a headset whose name is longer than 55 characters work.
  - Known issues: a tap on View Queue's playing row starts the song again, and a **Play Next** while the next song is ready keeps that song's file open until the player restarts.

- **1.7.0-m1.1**:
  - Q2 Pod 1.7.0 on the M1 Plus's stock firmware V2.1, now with Q2 Pod's iPod UI as its only UI, laid out for the portrait screen and the knob. Upstream's changes since 1.5.8 that run on the M1 Plus are below; Q2 Pod's own changelog has the rest.
  - Home: **Split** shows the playing album's whole cover across the top, over a blurred copy of it, with the menu below; **Full** is the menu alone and **Carousel** a row of cards. Display → Appearance → Home chooses.
  - Every page has a status bar with the clock, a back chevron at the top left, and Bluetooth, play/pause, Wi-Fi and the battery on the right. Tap the chevron to go back, or hold it to return to Now Playing or Home. **Knob: Navigation** is the default: the knob moves through the rows, its press opens one, and Previous goes back.
  - Settings, the Library and their lists use the iPod's rows. Display's **Appearance**, **Cover Flow** and **Controls** hold Theme, Light Mode, Accent, Home, Shortcut, Battery and the knob's settings.
  - Now Playing: the iPod's layout with V2.1's transport buttons and a large Back at the top. **Centred Now Playing** in Appearance opens V2.1's own page instead. Spotify's page takes the same layout.
  - Quick Settings is V2.1's pull-down from the top of the screen, laid out as the iPod's. Confirm prompts are a sheet across the top with Cancel and OK as rows.
  - Themes: **Minimal** and **Modern**, each in Light Mode or dark, with your accent. Choosing one applies its look at once.
  - Spotify: **Soloify** plays a Spotify account through Soloist. Install it from **System settings → Apps**; it gets its own Streaming row.
  - EQ: **EQ per Output** keeps a separate EQ for the 3.5 mm and 4.4 mm jacks, USB and each Bluetooth device.
  - Library: **Recently Added** goes by the date the card created each file, and Cover Flow's rows have new names, among them **Artist View**.
  - Not on the M1 Plus yet: **Theme: Classic**, Night Shift, the extra time zones, Network Update, Playlists, Podcasts and Audiobooks as Shortcuts, Games (they need the wheel), and the rest of the port report (docs/m1plus-unported.md).

- **1.5.8-m1.1**:
  - Q2 Pod 1.5.8 on the M1 Plus's stock firmware V2.1. Upstream's changes since 1.4.2 that run on the M1 Plus are below; Q2 Pod's own changelog has the rest.
  - Library: **Era**, after Genre, lists each decade with dated albums. A decade has **Play All**, **Shuffle** and its albums by year.
  - Library: titles, artists and albums with accented letters (Café, Canção) show as tagged instead of as Chinese characters, in tags and in CUE sheets. **Update Local Music** skips hidden folders, such as apps' caches.
  - Streaming: **Configuration** lists the services, each with a tick. Untick the ones you don't use to hide them from Streaming.
  - Lyrics: **Download Album Lyrics** saves synced lyrics from LRCLIB beside every song of the playing album. **Download Cover & Lyrics** saves the lyrics you accept in the song's own folder, and blank lines in lyrics no longer show as gaps.
  - EQ: with the EQ on, FLAC plays again, and the EQ also applies to hi-res tracks. Gapless albums no longer click between tracks with the EQ or PEQ on.
  - Crossfade goes up to 15 s. Skipping a track over Bluetooth no longer crackles.
  - Spotify: when Spotify refuses to unlock your account's tracks, the player says so within a second instead of "Loading…".
  - Battery: the player and the cover loaders wait longer between checks while paused or with the screen off, and a memory-cleaning thread that woke every few seconds is gone.
  - View Queue: holding Play/Pause on a row moves it to play next instead of pausing, and Now Playing follows a tapped row at once.
  - A queue started from Era, Most Played, Ratings or Long Songs comes back after a power-off as that queue, at the same song, instead of the whole library.
  - Known issue: View Queue opens only while a shuffle is on.
  - Not on the M1 Plus yet: the iPod UI, Network Update, the extra time zones, `database.ignore` folders, automatic scrobble uploads, Simple EQ's Presets button, Coverflow's flick gestures and games.

- **1.4.2-m1.1**:
  - Q2 Pod 1.4.2 on the M1 Plus's stock firmware V2.1, in V2.1's own look: the first published M1 Plus release. A Q2 Pod card on Home opens its page: Shuffle, Ratings, Most Played, Long Songs, Podcasts, Audiobooks, Photos, Books, Videos, Coverflow, Spotify, Internet Radio and AirPlay.
  - Upstream's changes since 1.2.2 that run on the M1 Plus, among them EQ Advanced's Auto preamp for each sample rate, Audio and System settings wrapping at their ends, the MQA switch, and Mono Audio and Swap L/R. Q2 Pod's own changelog has the rest.
  - Lyrics from a track's tags, and lyrics and covers found online (LRCLIB, then MusicBrainz and iTunes, before Kugou and NetEase). Chapters for M4B audiobooks. Standby Limit powers the player off after a long Standby.
  - A built-in lock screen wallpaper now survives a reboot, and picks from View Queue keep a shuffle's order.
  - Display's **Knob: Navigation** now moves through Home's cards (the press opens one) and V2.1's own settings pages, Date and time among them, and pickers open on their current option.
  - A tap outside the hold menu or the rating picker closes it. The Q2 Pod pages' lists use V2.1's rows, Coverflow's track titles among them, and Now Playing's info page reads more cleanly.
  - **System settings → Apps**, before System Update, installs, updates and removes Spotify, Deezer, Soulseek and File Browser from their GitHub releases. The card apps get rows on the Q2 Pod page, after Spotify, and end before USB storage takes the card.
  - **Edit Playlist**: hold a playlist's row to add songs (with a search), move them and remove them.
  - The hold menu's Go to Album and Go to Artist open the held song's album and artist, a hold on an album's tracks opens the track's menu, and a play from Folder replaces the open Now Playing.
  - Knob: Navigation moves through View Queue's dialog, the Home editor, Recent and Frequent, search and CD Ripper.
  - Folder names with `%` no longer crash Folder's rows. A folder scan refreshes tags that changed. A CUE track without sheet tags takes its file's. Ogg and Opus covers show in the album grids and Folder, and Now Playing gets the art stock's decoder refuses. A FLAC's ALBUM ARTIST is read.
  - Lyrics: the top row is never cut, and Play/Pause no longer flicks them to the top.
  - Bluetooth: earbuds that connect while the player reconnects the last device are kept, and a pause you make isn't undone by the earbuds' automatic resume.
  - Not on the M1 Plus yet: the iPod UI, the Q2's touch wheel settings, Network Update, Streaming's Configuration, games, and the extra time zones.
- **1.2.2-m1.1**:
  - Q2 Pod 1.2.2 on the M1 Plus's stock firmware V2.1, in V2.1's own look. A Q2 Pod card on Home opens its page: Coverflow, Shuffle, Ratings, Most Played, Long Songs, Books, Photos, Videos, Spotify, Internet Radio and AirPlay.
  - Every Q2 Pod page has V2.1's title-bar back button. A touch long-press opens the hold menu, where the Q2 holds Play/Pause.
  - Display's **Knob** setting can turn the volume knob into list navigation, with Previous as Back.
  - From Q2 Pod: the 30-band PEQ, Crossfade, ReplayGain, gapless Shuffle Albums and Folders, LDAC HQ at 990 kbps, Resume on Connect, a queue that survives a reboot, the Lock screen's clock and pictures, and the Rockbox dual boot.
  - Not on the M1 Plus: the iPod UI, and the Q2's touch wheel settings.
