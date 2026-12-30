# Patrick UTIL

A native GTK 3 desktop utility suite for Linux Mint 22.x / Ubuntu 24.04 and compatible AMD64 systems. Built around lightweight local tools rather than a background AI service.

**Current version: 2.6.0**
## Kokoro Heart and phrase dictation

After installing the 2.6 package, run `patrick-install-heart` as your normal user.
It installs kokoro-onnx in a private environment, downloads the model and voices
from [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx), and synthesizes
a preview before enabling Heart. Restart Patrick and choose Read aloud → Phrase mode.
Try 2 seconds between groups of up to five words. Writing mode still reads single
words. Playback is local after setup. For damaged downloads run
`patrick-install-heart --repair`. Model files are separate from this package.

## Voice options

Clara (CMU SLT) and Miles (CMU RMS) are offline US English voices. Flite runs in-process. Use Previous and Next to navigate sections. The counter and timeline show the current section. There may be a brief pause as a new section loads. Listening starts at 1×. Writing starts with one second of silence between words.

## Features

| Tool | What it does |
| --- | --- |
| Patrick Reader | Read PDF, TXT or Markdown files aloud offline, or paste and edit text. |
| Listening mode | Playback speed from 0.25× to 2.0× with pause, resume and five-second seeking. |
| Writing mode | Natural-speed individual words, with adjustable 0.25–5-second gaps and an extra second at sentence endings. |
| Patrick Search | Find apps, local files and quick actions; optional Cinnamon keyboard shortcut. |
| Dynamic Island | Desktop media controls using Cinnamon and MPRIS. |
| Patrick Voice | Optional controls for an independently installed Patrick voice service and Studio. |
| Gracekit | Local single-player game tools, custom configuration switches and save backups. |

Reader uses Kokoro after setup or CMU Flite by default, with optional eSpeak NG voices, mpv and Poppler locally. No API keys, accounts, cloud speech services or GPU are needed. On-device text extraction supports selectable-text PDFs; scanned documents need OCR first. Writing mode caches individual word pronunciations; each section contains at most 80 words and advances automatically, and a gap adjustment briefly rebuilds the timeline at the current word.

## Install

Download the `patrick-util_2.6.0_amd64.deb` package from a release, if available, or build it locally using the instructions below. Then:

```sh
sudo apt install ./patrick-util_2.6.0_amd64.deb
patrick-util
```

This is an in-place upgrade from 2.3.0. The Debian package declares required dependencies.

## Reader shortcuts

| Shortcut | Action |
| --- | --- |
| Ctrl + Space | Play or pause |
| Ctrl + Left | Rewind five seconds |
| Ctrl + Right | Forward five seconds |

Select **Read aloud** from Home or the tool menu. Select **Writing mode** for handwriting and adjust the pause between words; words are not time-stretched.

## Build from source

The original third-party ermod-engine archive is not committed to the source repository. Obtain the **unmodified Linux x86-64 v0.9.0 release archive** from the [official release](https://github.com/Benehiko/elden-ring-mods/releases/tag/v0.9.0). Its SHA-256 must be:

```text
93627dbce456e9bb4f6a03ab131a898e335352280521edc15bb9b6ddfe3a519d
```

Build and test on Linux:

```sh
sudo apt install python3 python3-gi gir1.2-gtk-3.0 libflite1 espeak-ng mpv poppler-utils dpkg-dev
bash scripts/build-deb.sh /path/to/ermod-engine-release.tar.gz
bash scripts/test.sh /path/to/ermod-engine-release.tar.gz
sudo apt install ./dist/patrick-util_2.6.0_amd64.deb
```

The source-only Reader/discovery/switch tests can also run without the third-party engine:

```sh
bash scripts/test.sh
```

Python 3.12+ is required. For full details of the original game tools, data locations, limitations and credits, see [the package documentation](package/usr/lib/patrick-util/README.md).

## Safety and privacy

- Reader generates temporary audio locally and does not upload documents.
- Do not use Gracekit mods in online multiplayer. Back up saves and use a separate single-player profile.
- Live sound output and visual GTK behavior still need verification on a physical Linux Mint desktop; automated tests cover timing, extraction helpers and command handling.
- The ermod-engine archive is closed-source; its separate licence is in [ENGINE-LICENSE](ENGINE-LICENSE). It is not part of the Apache-licensed third-party example scripts. Attribution is preserved in [NOTICE](NOTICE) and [LICENSE](LICENSE).

## Repository layout

- `package/` — Debian package source tree, application, desktop launchers and tests.
- `scripts/` — engine checksum verification, package builder and test runner.
- `CHANGELOG.md` — version history.
