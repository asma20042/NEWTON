<div align="center">

<img src="NEWTON-banner.png" alt="NEWTON: two softly glowing white robot eyes on a black background" width="100%">

# NEWTON

**A little companion for your Windows desktop.**

[![Windows](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D4?style=flat-square&logo=windows&logoColor=white)](#requirements)
[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white)](#requirements)
[![License](https://img.shields.io/badge/License-MIT-999999?style=flat-square)](LICENSE)
[![Release](https://img.shields.io/badge/Release-v1.0.0--rc.1-F2C14E?style=flat-square)](#release-status)
[![Offline voice](https://img.shields.io/badge/Voice-Local--first-2D8C68?style=flat-square)](#privacy-and-safety)

[Features](#features) · [Getting started](#getting-started) · [Controls](#controls) · [Privacy](#privacy-and-safety) · [Credits](#credits)

</div>

---

A minimalist, interactive desktop robot with glowing white eyes, expressive
animations, and original electronic chirps. NEWTON listens when you choose to
enable its microphone and reacts to your English speech without speaking in a
human voice.


## Release status

> **Release candidate — v1.0.0-rc.1.** This project is undergoing release
> testing. It is not a security-certified product or a signed Windows installer.

## Features

- Minimal black interface with smooth white capsule eyes and adjustable glow.
- Original synthesized robot sounds and expressions.
- Offline English speech recognition using Vosk.
- Wake-word standby: say **Hey Newton**, **Hi Newton**, or **Hello Newton**.
- Continuous conversation for up to 45 seconds after the last recognized
  interaction; then returns to wake-word standby.
- Optional local emotion classification with Ollama.
- Fullscreen display, configurable idle/charging display, and system tray controls.

## Requirements

- Windows 10/11, x64
- 64-bit CPython 3.11 ([official Python downloads](https://www.python.org/downloads/))
- Internet connection for initial dependency and speech-model downloads
- Microphone and speakers for optional voice interaction

Ollama is **not required** for normal operation. NEWTON does not need
administrator privileges.

## Getting started

The first public preview is distributed as source code. The standalone Windows
executable is still being evaluated; it is not signed and is not included here.

### Run from source

1. Download **Source code (zip)** from the Releases section (or choose
   **Code → Download ZIP** on the repository page). Extract it into a folder
   you own. Do not run directly from the ZIP archive.
   Make sure 64-bit Python 3.11 is installed first.
2. Run `SETUP.cmd` once. It creates a local Python virtual environment,
   installs the hash-locked packages and downloads the English model if needed.
3. Run `START-TRAY.cmd` to start NEWTON with its system tray icon.
4. Select **Enable microphone** when you want voice interaction.
5. Say **Hey Newton** and start talking.

The release must include `requirements-lock.txt` and
`requirements-tools.txt`. If either is missing, do not bypass verification;
report the incomplete release.

Use `START.cmd` instead of `START-TRAY.cmd` when troubleshooting to view
diagnostic output. No separate tray installer is needed. Setup requires internet; ordinary offline voice interaction does not.

## Controls

| Control | Action |
| --- | --- |
| Enable microphone / M | Toggle microphone capture |
| F11 | Toggle fullscreen |
| Esc | Leave fullscreen or dismiss the current view |
| Hide to tray | Keep NEWTON available in the system tray |
| Settings | Adjust eyes, glow, idle delay, display mode and Local AI |
| Tray → Stop microphone | Stop capture without closing NEWTON |
| Tray → Quit NEWTON | Close the program |

Try saying “Hey Newton”, “You are cute”, “Thank you”, “Go to sleep”,
or “Stop listening”. Speech recognition and emotion interpretation are
approximate; use the microphone control or tray command if speech commands fail.

## Local AI (optional)

NEWTON works without an AI model using built-in English phrase and emotion
matching. To enable optional local AI:

1. Install [Ollama](https://ollama.com/) separately.
2. In a terminal, download the supported model:

   ```powershell
   ollama pull qwen2.5:0.5b
   ```

3. In NEWTON Settings, enable **Use local AI (Ollama on this PC)**, save,
   and restart the microphone.

The application uses the fixed loopback endpoint
`http://127.0.0.1:11434`. When the local model is unavailable, the built-in
reaction logic remains available. The AI selects a limited reaction label;
it does not execute system commands. Keep Ollama local and do not enable
cloud features for private speech.

## Privacy and safety

**Microphone off by default.** NEWTON opens the microphone only after a user
explicitly enables it. A visible status indicator shows its state. When enabled,
wake-word standby still captures and processes audio locally; it is **not**
the same as a muted microphone.

- Microphone audio is processed locally using Vosk. NEWTON does not intentionally
  save raw audio recordings or send them to the internet.
- Recognized text is displayed in the application's status/reply area. With
  optional Local AI enabled, selected recognized text and up to two recent
  conversational utterances may be sent to the local Ollama service for
  classification. NEWTON does not intentionally persist conversation history.
- Local AI is off by default. NEWTON does not probe Ollama unless the user opts in.
  An already-started local AI request cannot be recalled.
- NEWTON saves preferences locally in
  `%LOCALAPPDATA%\NEWTON\settings.json`, not conversation logs.
- NEWTON attempts to stop microphone capture when the Windows desktop is locked
  or a suspension gap is detected; enable it again manually after returning.
  This behavior is subject to real Windows compatibility testing.
- Setup connects to PyPI and the official Vosk model host for installation.
  The model archive is checked against a pinned SHA-256 digest corroborated by
  independent sources before extraction. No publisher-signed model checksum
  has been obtained. Third-party tools and services have their own privacy behavior.
- The app does not intentionally modify Windows power policy, registry settings,
  antivirus protection, or system startup configuration.

NEWTON is an ambient display while the computer remains awake. It cannot listen
or display animations during actual system sleep, and it is not a replacement for
the Windows lock screen. Normal Windows sleep settings remain in effect.

## Maintainer: build a portable executable

Run `BUILD-EXE.cmd` on Windows x64 with Python 3.11 x64. The build
uses a fresh isolated environment, hash-locked build tools, and a freshly
verified English speech model. Its output is `dist/NEWTON/`, containing
`NEWTON.exe` and its supporting files in `_internal/`. The executable
has the project's original NEWTON icon. Keep the entire directory together.

The source tree belongs in the GitHub repository. The portable output,
after Windows testing, vulnerability audits (including the build tools),
bundled-component license review and malware scanning, belongs in a
separate release ZIP. Do not commit dist, virtual environments, downloaded
models, or intermediate build files. This source kit contains no executable.
The executable remains unsigned until a trusted signing process is arranged.

See [PORTABLE-TEST.md](PORTABLE-TEST.md) for the build/test procedure.

## Maintainer checks

- `RUN-TESTS.cmd` — automated regression and security checks.
- `VERIFY-MODEL.cmd` — online verification of the installed model against the
  hash-verified reference archive; does not replace the existing model.
- `AUDIT-DEPENDENCIES.cmd` — known package vulnerability audit; requires internet.
- `LOCK-DEPENDENCIES.cmd` — generates the Windows x64 / Python 3.11 runtime lock
  for maintainers; review changes before committing a regenerated lock.

Before public distribution, perform a clean Windows installation, test microphone
permissions and lock/suspend/resume behavior, check network and resource use,
review dependency audit findings, and inspect the release contents. Passing tests,
a pinned hash, or a clean antivirus scan does not establish absolute safety.

See [SECURITY-REVIEW.md](SECURITY-REVIEW.md) and [DEPENDENCY-REVIEW.md](DEPENDENCY-REVIEW.md) for the review scope, and [SECURITY.md](SECURITY.md) for vulnerability reporting.

## Uninstall

Quit NEWTON using its tray menu, then remove the extracted project folder if
you no longer want it. Optional local settings are stored in the path listed
above and can be removed separately. Python and Ollama are separate applications;
NEWTON does not uninstall them.

## Credits

Created by **Asma**, with the assistance of
**ChatGPT (OpenAI)** during design, development, documentation and testing.
AI assistance does not replace human review, security evaluation or validation
on supported Windows systems.

Thanks to the maintainers of [Vosk](https://alphacephei.com/vosk/),
[Python](https://www.python.org/), [Pillow](https://python-pillow.org/),
[python-sounddevice](https://python-sounddevice.readthedocs.io/),
[pystray](https://pystray.readthedocs.io/) and [Ollama](https://ollama.com/).

## Contributing

Feedback, bug reports and constructive suggestions are welcome through GitHub
Issues. Include the version, Windows edition, clear reproduction steps and
sanitized diagnostics. Please do not submit personal recordings or private
information. For vulnerabilities, follow the private reporting procedure in
[SECURITY.md](SECURITY.md).

## License

NEWTON's original source code is licensed under the [MIT License](LICENSE).
Third-party components retain their own licenses; see
[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

---

Built for curiosity, simplicity, and local-first interaction.
