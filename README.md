<div align="center">

<img src="NEWTON-banner.png" alt="NEWTON — Focus Edition" width="100%">

# NEWTON

**A little companion for your Windows desktop — Focus Edition.**

[![Windows](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D4?style=flat-square&logo=windows&logoColor=white)](#requirements)
[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white)](#requirements)
[![License](https://img.shields.io/badge/License-MIT-999999?style=flat-square)](LICENSE)
[![Release](https://img.shields.io/badge/Release-v1.1.0--rc.2-F2C14E?style=flat-square)](#release-status)
[![Offline voice](https://img.shields.io/badge/Voice-Local--first-2D8C68?style=flat-square)](#privacy-and-safety)

[![Download NEWTON](https://img.shields.io/badge/Download-NEWTON.exe-FFFFFF?style=for-the-badge&logo=github&logoColor=black)](https://github.com/asma20042/NEWTON/releases)
[![X](https://img.shields.io/static/v1?label=X&message=%40Nyx_0ps&color=000000&style=for-the-badge&logo=x&logoColor=white)](https://x.com/Nyx_0ps)

[Features](#features) · [Getting started](#getting-started) · [Controls](#controls) · [Privacy](#privacy-and-safety) · [Credits](#credits)

</div>

---

A minimalist, interactive desktop robot with glowing white eyes, expressive
animations, and original electronic chirps. NEWTON listens when you choose to
enable its microphone and reacts to your English speech without speaking in a
human voice.


## Release status

> **Release candidate — v1.1.0-rc.2.** This project is undergoing release
> testing. It is not a security-certified product or a signed Windows installer.

## Features

- Minimal black interface with smooth white capsule eyes and adjustable glow.
- Compact monochrome dock with original icons.
- Daily tasks with independent focus timers and automatic session transitions.
- 490 original English phrases, shuffled without repetition until the full collection is exhausted.
- Fullscreen focus with a small countdown, graceful fades, Newton’s original robotic laugh and a next-task message beneath the eyes.
- Task and phrase-deck state stored locally; no cloud service is used by Focus.
- Original synthesized robot sounds and expressions.
- Offline English speech recognition using Vosk.
- Wake-word standby: say **Hey Newton**, **Hi Newton**, or **Hello Newton**.
- Continuous conversation for up to 45 seconds after the last recognized
  interaction; then returns to wake-word standby.
- Optional local emotion classification with Ollama.
- Fullscreen display, configurable idle/charging display, and system tray controls.

## Requirements

- Windows 10/11, x64
- For source builds only: 64-bit CPython 3.11 ([official Python downloads](https://www.python.org/downloads/)) and internet access for initial dependency and speech-model downloads
- Microphone and speakers for optional voice interaction

Ollama is **not required** for normal operation. NEWTON does not need
administrator privileges.

## Getting started

### Quick start — Windows

1. Open [GitHub Releases](https://github.com/asma20042/NEWTON/releases) and select **v1.1.0-rc.2 — Focus Edition**.
2. In **Assets**, download **NEWTON.exe**.
3. Open the downloaded application. No Python installation or separate speech-model download is needed for this standalone build.
4. Open **Daily tasks** to add your tasks and durations, then start a focus session.

The candidate is unsigned. Windows may display a security warning. Keep Windows protections enabled and do not run the file if security checks fail. The release's `SHA256SUMS.txt` provides checksums, and `NEWTON-Third-Party-Notices.zip` contains the bundled-component notices.

The source archive is intended for developers; it does not contain the standalone executable.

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

## Focus mode

1. Open **Daily tasks** from the dock and add a task with its duration in minutes.
2. Start Focus; review the optional Windows power settings. NEWTON never changes them.
3. The dock and eyes hide, and an English phrase and countdown appear.
4. When the timer expires, Newton returns, laughs, and announces the next task. The next timer starts automatically.
5. Mark actual task completion manually. Time up does not imply task completion. Esc ends focus and preserves remaining time. The microphone stays off during focus and does not restart automatically.

Pillow and pystray are no longer bundled or required. The same dock icon artwork is stored as static PNGs, the eyes use a bounded analytic antialiased raster, and the Windows notification icon uses the native Win32 API. The bundled serif font is registered privately for the process.

The native dock approximates the web prototype; it uses a dark translucent-looking shell on the black background rather than system-wide acrylic blur.

## Controls

| Control | Action |
| --- | --- |
| Enable microphone / M | Toggle microphone capture |
| F11 | Toggle fullscreen |
| Esc | Leave fullscreen or dismiss the current view |
| Daily tasks | Add tasks and set durations |
| Focus | Start or end a timed focus session |
| Hide to tray (tray menu) | Keep NEWTON available in the system tray |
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

For the Focus Edition single-file candidate, run `BUILD-SINGLE-EXE.cmd` on Windows. It first queries OSV for known advisories in the exact locked package versions, runs unit tests, verifies the archive and launches a synthetic native UI smoke test before creating release assets. Alternatively, upload the source including `.github/workflows/windows-build.yml` to GitHub and manually run **Actions → NEWTON Windows candidate → Run workflow**. Download the artifact only when the job succeeds. This workflow does not publish a release.
See [SINGLE-EXE-TEST.md](SINGLE-EXE-TEST.md). This creates an unsigned
`dist-onefile/NEWTON.exe` with the speech model and supporting components
embedded. Complete the separate release checks before public distribution.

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

Created by **Asma** ([X · @Nyx_0ps](https://x.com/Nyx_0ps)), with the assistance of
**ChatGPT (OpenAI)** during design, development, documentation and testing.
AI assistance does not replace human review, security evaluation or validation
on supported Windows systems.

Thanks to the maintainers of [Vosk](https://alphacephei.com/vosk/),
[Python](https://www.python.org/),
[python-sounddevice](https://python-sounddevice.readthedocs.io/),
and [Ollama](https://ollama.com/).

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
