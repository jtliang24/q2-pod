# q2remote: drive a development Q2 or M1 Plus over Wi-Fi

`q2remote` gives a developer, or an AI agent working on the project, a root shell, screenshots and input on a Q2 over the local network, so a change can be tried and checked without touching the device. It ships **only in `--dev` builds** ([building.md](building.md)): `tools/build.py --dev` compiles `patch/remote.c` into `/usr/bin/q2remote` and starts it from `S90play` after dbus; release builds don't contain it, and `test/build.py` checks that.

It listens on TCP port 2302 and sends the key and every command **unencrypted**. Use it only on a network you trust, such as your own phone's hotspot, and never leave a key on a card you lend or sell.

## Setup

1. Install a `--dev` update on the Q2 and join it to the same Wi-Fi network as your PC.
2. Connect the Q2 over USB storage. If `q2remote.key` is a symbolic link, remove the link first so the command below leaves its target untouched. Save the key in a regular file at the card's root, on one line of 16-126 characters from `A-Z a-z 0-9 _ -`.

   ```sh
   openssl rand -hex 16 > "/run/media/$USER/<card>/q2remote.key"
   ```

3. **Eject, then unplug the cable or restart the Q2.** While the card is shared over USB storage the Q2 unmounts it, so a new key is read only once the cable is out, or at the next boot, before USB storage takes the card. q2remote keeps a copy in `/mnt/data/q2remote.key` and uses it while the card is away, so a cable in, even from boot, doesn't lock you out.
4. Find the Q2's address: `python3 tools/q2remote.py find` tries every address of each /24 your PC is on (on Linux every interface's, so a Q2 on a hotspot is found while Ethernet stays the default route; elsewhere the default route's), without sending the key, and lists those where q2remote answers, or use the hotspot's or router's client list.
5. Load the key into the environment without echoing it:

   ```sh
   export Q2_HOST=10.0.0.42
   export Q2_KEY="$(cat path/to/q2remote.key)"
   python3 tools/q2remote.py sh id        # uid=0(root) gid=0(root)
   ```

   If you keep a copy of the key on the workstation, a temporary location such as
   `$XDG_RUNTIME_DIR/q2remote.key` is a good fit: it may be cleared at logout or reboot.
   Instead of `Q2_KEY`, `Q2_KEY_FILE` can name the file, and without either the client reads
   `q2remote.key` from the repository root, which git ignores.

Each connection rereads `/mnt/mmc/q2remote.key` while the card is mounted, so replacing the file rotates the key and deleting it revokes access. The internal copy follows at the next connection or restart with the card mounted, if internal storage can be written. The Wi-Fi transfer page neither sends the file nor accepts one: change it over USB storage or with `push`. A change made over USB storage applies once the cable is out.

## Commands

| Command                      | Does                                                                                                                                                                                                                                       |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `sh [--timeout S] 'COMMAND'` | Runs `COMMAND` with busybox `sh` as root, printing stdout and stderr together, and exits with its status. After `S` seconds without output (default 30) the client gives up and names the process group still running it; Ctrl-C kills it. |
| `shot [--settle] OUT.png`    | Saves the displayed framebuffer as an upright 375×320 PNG, and warns if the screen is off. `--settle` first waits, up to 5 s, until the screen stops changing.                                                                             |
| `state`                      | Prints demo's pid, the uptime, and from demo's memory the backlight, USB, key lock, lock screen and volume bytes.                                                                                                                          |
| `wake`                       | Lights the screen with Centre (twice with **Wake: Double Press**) only if it is off, and checks it came on.                                                                                                                                |
| `key NAME [MS]`              | Presses a button for `MS` ms (default 80).                                                                                                                                                                                                 |
| `wheel N [--step-ms MS]`     | Turns the wheel `N` ticks: positive is down/next, negative up/back. A sample every `MS` ms (default 20); 0 sends the whole turn in one write.                                                                                              |
| `tap X Y`                    | Taps the screen at upright screenshot coordinates (0-374, 0-319).                                                                                                                                                                          |
| `swipe X1 Y1 X2 Y2 [MS]`     | Drags from one point to the other over `MS` ms (default 300).                                                                                                                                                                              |
| `peek NAME...`               | Prints payload or `demo` variables by name from the running `demo`, field by field ([below](#reading-variables)). Needs `Q2_BUILD`.                                                                                                        |
| `push LOCAL REMOTE`          | Copies a file to the Q2 through `REMOTE.part`, synced, and checks its MD5. Refuses `/mnt/mmc` while USB storage has the card.                                                                                                              |
| `pull REMOTE LOCAL`          | Copies a file from the Q2.                                                                                                                                                                                                                 |
| `install UPDATE.TAR`         | Replaces the card's `update.tar`, checks it as read back from the card, and names the menu that flashes it.                                                                                                                                |
| `flash [--wait] UPDATE.TAR`    | Q2 only. `install`, then flashes it with no menus, as TF card update does: unpacks it on the card, checks it, and restarts into the recovery system, which flashes it. Refuses under 16% battery, cable or not. `--wait` is `reboot`'s. It flashes a version equal to the installed one too, and does not save the queue's place as the menu does.                                                                                                                                                                                                    |
| `log [LINES\|-f\|--clear]`   | Prints the last `LINES` (default 100) of demo's output, follows it, or empties it.                                                                                                                                                         |
| `events N [S]`               | Prints raw events from `/dev/input/eventN` for `S` seconds (default 5).                                                                                                                                                                    |
| `devices`                    | Lists the input devices and their key and axis codes.                                                                                                                                                                                      |
| `find`                       | Lists the addresses on this network where q2remote answers.                                                                                                                                                                                |
| `reboot [--wait]`            | Syncs and reboots into the saved boot target; q2remote answers again once the Q2 rejoins Wi-Fi, which can take a few minutes. `--wait` returns once it does and names a new boot id. |
| `prof S [--all] [--build DIR]` | Samples demo's main thread (`--all`: every thread, at 20 Hz) at 100 Hz for `S` seconds through `q2remote --prof`, which stops each thread for an instant with ptrace, and prints the most frequent stacks by state (running, blocked in D, sleeping). `--build` (or `Q2_BUILD`) names the installed build's directory for demo's and the payload's symbols; libraries are pulled once into `~/.cache/q2-prof`. Callers past `$ra` come from a scan of the stack and may include a stale word. `Q2_PROF_BIN` runs another copy of the helper. |

## Input

| Control        | How                                                                | Device                                                    |
| -------------- | ------------------------------------------------------------------ | --------------------------------------------------------- |
| Centre         | `key centre`; hold 5 s (`key centre 5000`) for the shutdown prompt | `md-gpio-keys`, `KEY_POWER` 116                           |
| Return         | `key return`                                                       | `md-gpio-keys`, `KEY_UP` 103                              |
| Play/Pause     | `key play`                                                         | `md-gpio-keys`, `KEY_DOWN` 108                            |
| Next, Previous | `key next`, `key prev`                                             | `md-gpio-keys`, 163, 165                                  |
| Wheel          | `wheel N`                                                          | `hyn_sliderbar`: x 1-200 a turn, read through tslib       |
| Touch          | `tap X Y`, `swipe X1 Y1 X2 Y2`                                     | `hyn_ts`: the portrait panel's axes, which `tap` converts |

All of it is injected by writing input events to `/dev/input/eventN`, so the firmware sees exactly what the hardware would send and `demo` needs no change. `wheel` reads the saved **Wheel Sensitivity** from `/mnt/data/config.ini`, so one tick is one tick of the firmware at any setting ([internals.md](internals.md), the wheel). A 10-15 s Centre hold cuts the power in the PMIC itself ([hardware.md](hardware.md)) and can't be injected; use `reboot`.

## M1 Plus

M1 Plus `--dev` builds ship the same helper, started the same way, and the setup is the same. The
client tells the models apart by their devices (the M1's `md-rotary-knob`) and by the
framebuffer's size:

| Command | On the M1 Plus |
| --- | --- |
| `shot OUT.png` | An upright 320×480 PNG, as the screen is: no rotation. |
| `state` | Reads the same bytes at V2.1's addresses (`M1_GLOBALS`), so `wake` and `shot`'s screen-off warning work too. |
| `log` | The same: `LOG_HOOK` starts V2.1's demo with its output, and its hciplayer's, in `/tmp/q2-demo.log`, in its own 8 MB tmpfs ([log](#log)). |
| `key NAME [MS]` | `centre` (the knob's press, KEY_POWER 116), `play` (KEY_PLAYPAUSE 164), `next` 163, `prev` 165, on `md-gpio-keys`. There is no Return button. With Knob: Navigation a single `centre` is a select, and turning the screen off needs a double press within 250 ms, which two client calls are too slow for. With Knob: Volume (the default) a single `centre` wakes or sleeps the screen, as stock; a wake shows V2.1's lock screen, which `swipe 40 458 300 458 500` unlocks. |
| `knob N [--step-ms MS]` | Turns the knob `N` detents on `md-rotary-knob`: positive is clockwise (KEY_VOLUMEUP 115), negative anticlockwise (114). A detent every `MS` ms (default 40, 0..1000), its release half way; 0 sends the whole turn in one write. It is the volume, or moves the selection with Knob: Navigation. With the volume bar closed, stock's first detent only opens it, so `knob 1` from a closed bar changes nothing; the bar closes again after a few seconds. |
| `tap X Y [MS]` | Upright screen pixels (0-319, 0-479) on `Goodix-CTP`, sent as the panel sends a real tap (see [m1plus.md](m1plus.md), the input table). `MS` holds the finger down that long, 100 ms by default: `tap X Y 1000` is a long press. The screen times out between commands and touch still works on a dark panel, but the hold menu refuses a dark screen's press: `state` (backlight=1 is lit) or `wake` before a touch check. |
| `swipe X0 Y0 X1 Y1 [MS]` | A drag from one point to the other over `MS` (300 ms by default; 50-5000). It sends a move frame every 12 ms, as the panel does, carrying only the axes that changed. A short one flings a list or turns Home's page (`swipe 280 250 40 250`); a long one (`800` and up) drags with little fling. |

`wheel` is the Q2's only and `knob` the M1's; each says so if it's used on the other model. `swipe` works on both,
with the panel's own frames on the M1. The M1's input commands open the device once and write every frame to it: opening `Goodix-CTP` costs about 45 ms, which would stretch a 12 ms frame to 60. With
**Knob: Navigation** on, `key prev` is Back.

## Reading variables

`peek` reads the running `demo`'s memory and prints what the payload's variables hold, so a check
like "is a long-press timer pending?" needs no extra logging. Set `Q2_BUILD` to the `--out` directory of
the build on the device, and run it inside `nix develop`: it needs clang.

```sh
export Q2_BUILD=build-m1-dev
python3 tools/q2remote.py peek st.qm_timer st.qm_dialog g_menu.n g_backlight_status
python3 tools/q2remote.py peek st              # every field, nested records indented
python3 tools/q2remote.py peek 'ls.tab->sec'   # through a pointer; quote ->, or the shell redirects it
python3 tools/q2remote.py peek coverflow.c:fx  # a static named in two files: say which
```

A name is a payload variable (from the build's `patch.elf`) or a `demo` global (`peq_platform.h`'s
`#define`s, such as `g_backlight_status`), followed by `.FIELD`, `[N]` and `->FIELD`. `->` reads the
pointer and goes on from what it points to; an index into a pointer (`p[3]`) isn't supported.

To find each name's address, offset and type, `peek` compiles a probe with the build's flags that
includes the source file that defines it. Numbers print in decimal and hex, pointers in hex, `char`
arrays as strings, and arrays as their first 16 elements. An array of records prints as hex with its
type: peek one element (`st.pos[0]`) to see its fields. Each call checks two things before it prints:

- the payload `demo` holds matches the build manifest's `patch_sha256`, or it refuses: the addresses
  would be another build's;
- each variable's size from the source matches its size in `patch.elf`, which tells if the source has
  changed since that build.

A `NULL` or unmapped pointer is reported for its name alone, and the exit status is 1. Checked on an M1
Plus (dev 11). The Q2's payload is built and linked the same way, but `peek` hasn't been run on one.

## Working with it

- Take a `shot --settle` after every action and look at it before the next step.
- If input seems to do nothing, the screen may be off: `shot` warns then, and `wake` lights it. While it's dark the wheel changes the volume. Don't wake it with `key centre`: on a lit screen that clicks the selected row.
- Quick Settings opens with `swipe 187 5 187 220` and closes with a swipe up from the bottom edge, `swipe 187 310 187 0`.
- With a cable in, the Q2 shows **USB Connected** and the wheel changes the volume. `key return` ends USB storage and the Q2 mounts its card again; eject it on the PC first.
- With **Wake: Double Press** on, a dark Q2 needs two Centre presses to wake.
- A tap hides the wheel's selection, and the next tick only shows it again without moving.
- Busybox has no `timeout`, `pkill` or `killall -r`. Background a command and `kill $!` it. Redirect a job you leave running in the background (`>/dev/null 2>&1 &`): its output has nowhere to go once `sh` returns.
- Settings: `/mnt/data/config.ini`; the card is at `/mnt/mmc`. A changed demo pid in `state` means demo restarted.

## Stopping one thread

`kill -STOP` stops every thread of demo, including `stall_watch`, the thread that writes the stall record (`/mnt/data/q2-stall`), so a stopped demo ends in the watchdog's reset with no record. `tools/tstop.c` stops one thread with `ptrace` (`PTRACE_SEIZE` and `PTRACE_INTERRUPT`) and lets it go with `PTRACE_DETACH`. Stopping demo's main thread (its tid is its pid) is the UI loop, the watchdog's only feeder, and `stall_watch` keeps running.

```sh
clang --target=mipsel-linux-gnu -march=mips32r2 -mnan=2008 -mno-abicalls -G0 -fno-pic -msoft-float -Os \
      -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables -c tools/tstop.c -o tstop.o
ld.lld -m elf32ltsmip -static -e _start --gc-sections tstop.o -o tstop
python3 tools/q2remote.py push tstop /tmp/tstop && python3 tools/q2remote.py sh 'chmod +x /tmp/tstop'
python3 tools/q2remote.py sh 'P=$(pidof demo); /tmp/tstop -l $P'     # tid and comm of each thread
python3 tools/q2remote.py sh 'P=$(pidof demo); /tmp/tstop $P 50 >/dev/null 2>&1 & sleep 30; cat /mnt/data/q2-stall; wait'
```

`tstop -l PID` lists the threads (a thread keeps its creator's comm unless it sets one, so most of demo's say `demo`; the main thread is the one whose tid is the pid). `tstop TID [SECONDS]` holds the thread 30 s by default, `0` until tstop is killed, then detaches; a killed or crashed tstop lets go too. The binary is freestanding (raw syscalls, no libc), so it runs on any M1 userland, but it must be NaN2008 like that userland (busybox's `e_flags` are `0x70001405`): without `-mnan=2008` the kernel refuses it (ENOEXEC) and busybox `sh` then reports `syntax error: unexpected "("`. Use `pidof`, not `pgrep`: `pgrep demo` also matches the q2remote shell's own command line. Stop the main thread (`$P`), not another: the stall thread reads `/proc/self`, which is the main thread, and `stat` then says `t`. The first record comes `STALL_MS` (20 s) plus up to `STALL_POLL_MS` (5 s) after the stop and the second at 45 s; the watchdog resets at about 60 s, so hold 50 s to see both records and detach before it. The first pass after the detach removes the record, so read it while the thread is held. To see `S90play` put it in `q2-crash.log` as `== stall`, hold with `0` and let the reset come. `python3 test/tstop.py` builds the helper for the host and runs it against a two-thread dummy.

## Log

`--dev` builds start demo with its output, and that of the hciplayer it starts, appended to `/tmp/q2-demo.log` instead of the serial console; release builds keep its stderr alone, in `/tmp/q2-demo.err`, capped at 512 KB ([boot.md](boot.md#apps-that-take-over-the-device)). The file is in RAM: once a minute it is emptied if it has grown past 4 MB, and it is gone after a reboot. Before demo first starts, the start script mounts an 8 MB tmpfs at `/tmp/q2-log` and makes `/tmp/q2-demo.log` a link to `demo.log` in it, so something writing without end between those minutes fills that and not `/tmp`, which shares the Q2's RAM with demo; writes past 8 MB are lost until the next emptying. If the `mkdir`, the `mount` or the link fails, the log is a file in `/tmp`, as before. demo's stdout is block-buffered once it goes to a file, so its lines arrive in batches rather than as they are printed; stderr arrives at once.

## Troubleshooting

- **`authentication rejected`:** the key differs from the card's file, the file is malformed, or the key is new and the USB cable is still connected (setup step 3).
- **`cannot reach Q2` / `No route to host`:** the Q2 isn't on the network yet (after a boot or a reboot it can take a few minutes), or is in Rockbox, which has no q2remote. Make sure the PC is on the same network and not still on wired Ethernet.
- **`cannot reach Q2` from WSL on Windows (Mobile Hotspot):** when the player connects to a Windows Mobile Hotspot (`192.168.137.x`), Windows isolates the hotspot on a virtual Wi-Fi Direct adapter that WSL 2 cannot route to directly. Run the relay to bridge port 2302 through the Windows host:
  ```sh
  python3 tools/wsl_relay.py [DEVICE_IP]
  ```
  *(The relay automatically detects Windows Python and discovers connected hotspot devices if the IP is omitted).*
  Then in WSL, point `Q2_HOST` to localhost (with WSL mirrored networking) or the default gateway (in standard NAT mode):
  ```sh
  export Q2_HOST=127.0.0.1   # or $(ip route show default | awk '{print $3}')
  export Q2_KEY="$(cat q2remote.key)"
  python3 tools/q2remote.py sh id
  ```
  Through the relay, a command that runs for more than a few seconds can lose its reply (`the Q2 closed the
  connection`, or `push failed:` with nothing after it) while the command itself finishes: check the result
  with a second command (`md5sum` of a pushed file), or background a long job and read its output after.
- **No internet on a Windows Mobile Hotspot:** the hotspot's DHCP can leave the player without a DNS server
  (`/tmp/resolv.conf` empty, the App Store saying `Can't reach GitHub`), and the hotspot's own address may
  not answer DNS. For a session, `q2remote.py sh 'echo nameserver 1.1.1.1 >/tmp/resolv.conf'`; the file is in
  RAM and goes at a reboot.
- **`no md-gpio-keys input device`:** run `devices`; the firmware may name its devices differently.
- **`no Goodix-CTP input device` on the M1 Plus:** its `P: Phys=` line in `/proc/bus/input/devices` can hold junk, blank lines too; `parse_devices` drops a Phys value up to the next field, so check `devices` lists the touch panel.

## Protocol

The client sends the key, a newline, the command, a newline, then any stdin. `sh` sends its script as that stdin and runs it under `setsid`, recording its pid in `/tmp/q2remote-*.pid` so Ctrl-C can kill its process group, and ends the output with `\n\0q2rc=STATUS\n`, where the client stops reading: a job left in the background doesn't hold the reply. The script isn't exported, so it may be any size. The helper answers `OK\n` and then streams the command's output until it exits, or answers `ERR\n` and closes. A handshake has to arrive within 10 seconds. `q2remote --shot` writes `Q2FB\0`, then the width, height, stride and size as little-endian 32-bit integers, then the displayed page; the client has it gzipped on the Q2, then rotates and encodes it. `state` reads demo's byte globals with `dd` from `/proc/<pid>/mem` at stock V1.39's addresses (`GLOBALS` in `tools/q2remote.py`). `python3 test/remote.py` builds the helper for the host and checks authentication, rotation, revocation, the internal copy and framing; the input encoders are checked by `test/unit/test_q2remote.py`.
