# Releasing for the M1 Plus

The Q2's release is upstream's ([releasing.md](releasing.md), `tools/release.py`). The M1 Plus's is this
fork's: `tools/release_m1.py` packages one M1 Plus `update.bin` and publishes it to
[jtliang24/q2-pod](https://github.com/jtliang24/q2-pod/releases).

A release's one asset is `update.bin`, with no version in its name, as upstream's is `update.tar`.
**System Update → Network update** finds it by that name in the latest release, with the size and SHA-256
GitHub records for it, and fetches it to the card ([m1plus-unported.md](m1plus-unported.md#network-update)).
Releases up to 1.9.9-m1.1 carry a zip instead, which Network update doesn't take.

## Names and tags

An M1 release carries an upstream release and an M1 revision: `<VERSION>-m1.<n>`, for example `1.2.2-m1.1`.
`VERSION` is upstream's (`tools/build.py`), and `n` counts the M1 releases of it from 1.

The updater needs a 5-character tag that differs from the installed one
([building.md](building.md#versioning)). An M1 release's tag is `V`, `VERSION`'s digits and `n`:
`1.2.2-m1.1` is `V1221`. Its last character is a digit, so it never equals a Q2 tag (`V122S`, `V122I`), a
`--dev` tag (`V00Ks`, lowercase last) or another release's. The updater takes each release over the last,
over stock and over a dev build. `n` is one digit, so an upstream release can have nine M1 releases.
A release build's Network update takes a release whose name sorts after its own (`strcmp`, as upstream's),
which orders `x.y.z-m1.n` while every field is one digit. A `--dev` build's has no name to compare: it
takes the greatest tag among the ten releases GitHub lists first, pre-releases included.

About's **CFW. Version** row shows the name, and **FW. Version** the tag.

## Procedure

1. Add a `- **<VERSION>-m1.<n>**:` entry to the top of [m1plus-changelog.md](m1plus-changelog.md). Its
   text becomes the release notes: one bullet a sentence, or nested bullets as written. After a sync
   that changed `VERSION`, `n` starts again at 1.
2. Commit, then package in `nix develop`, from stock V2.3's `update.bin` (or the vendor ZIP):

   ```sh
   python3 tools/release_m1.py package 'stock/M1 Plus Firmware V2.3/update.bin' --out <fresh dir>
   python3 test/release_m1.py
   ```

   Package with `TMPDIR=/tmp` (`nix develop -c env TMPDIR=/tmp sh`). Inside `nix develop`, `TMPDIR`
   is `/tmp/nix-shell.XXXXXX`, and `test/peq.py` compiles `tidal_dl.c` with its Tidal folder under it.
   That path is long enough for GCC's `-Werror=format-truncation` to refuse the build (1.4.2-m1.1,
   GCC 16).

   Packaging builds twice and compares `update.bin` byte for byte. It validates the first
   build: the manifest's model, release, tag, update repo, stock input and splash; the archive against
   V2.3's updater rule; then `peq`, `build --build`, `patch`, `boot`, `playback`, `m4b`, `faults`, `ldac` and `thirdparty`. It
   writes `update.bin`, `release-notes.md` and `release.json`. It uses no network once the third-party
   components are cached ([third-party.md](third-party.md#the-build-step)).
3. Upload a draft pre-release, check it on GitHub, then publish it as a pre-release:

   ```sh
   python3 tools/release_m1.py upload <dir> --prerelease
   python3 tools/release_m1.py upload <dir> --prerelease --publish
   ```

   Upload checks `update.bin` against `release.json` and the build's own, and the sources, refuses a
   published release, downloads the asset again and compares it, and checks the size and digest GitHub
   records for it, which Network update reads, before `--publish` takes the draft live. A failure leaves
   the draft unpublished; run upload again to repair it.
4. Check it on the M1. On a `--dev` build, **System Update → Network update** takes the newest of the
   releases and pre-releases; a release build's takes only the latest full release. It installs the
   release build over the dev build. Run the device checklist and stay on it: stock's `update.bin` is
   only for a catastrophic error (the roadmap's loop). A dev build goes back on from the card.
5. Promote the same file:

   ```sh
   python3 tools/release_m1.py promote <dir>
   ```

   Promote takes only a published pre-release whose asset, size and digest still match `<dir>`'s
   `update.bin`, and makes it the latest full release. A pre-release that fails on the M1 is never
   promoted: delete it on GitHub, or release the fix as the next `n`.

The release notes end with the install steps (copy `update.bin` to the card root and run TF card update,
or press Network update) and the way back to stock: Shanling's V2.3 `update.bin` at the card root, then the
same TF card update. They list `update.bin`'s SHA-256.
