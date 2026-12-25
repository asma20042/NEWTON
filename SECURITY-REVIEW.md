# NEWTON — Security Review & Release Gates
**Version:** 1.0.0-rc.1  
**Date:** 2026-12-07  
**Scope:** Python source, Windows launch/setup scripts, local voice and AI
integration, settings, archive extraction, runtime resource limits, direct
dependency selection. This is a source review and simulated unit testing, not
an independent penetration test, certification, or Windows malware scan.

## Findings and remediation
| Area | Finding | Remediation |
|---|---|---|
| Microphone privacy | The previous version could continue receiving mic input on non-interactive desktops. | Mic starts off; added a normal-input-desktop guard at start and during capture, and stop on detected suspend/resume gaps. Requires manual re-enable. Real lock/suspend behavior still needs Windows testing. |
| AI privacy | AI integration automatically probed Ollama if running. | Explicit opt-in checkbox, default off. Fixed IPv4 loopback address, no proxy or redirect, no cloud model or tools; bounded response; model label allowlist. An already in-flight local request cannot be recalled when stopped. |
| Archive handling | Previous extraction accepted a broader range of ZIP entries and only checked a directory. | Rejects traversal, Windows reserved/invalid names, special/symlink and encrypted entries, case collisions, file/directory conflicts and oversized archives; checks expected model files and uses an isolated temp directory. HTTPS redirects restricted to official host. |
| Settings | Invalid or very large JSON and predictable temp file risk. | File-size cap, type/range validation, atomic save through unique temp file. |
| Startup | Multiple app instances could contend for devices. | Session-local Windows named mutex; no admin or persistence changes. |
| Resource use | Large cached raster images and indefinite queued audio/AI. | Bounds on image dimensions, smaller raster cache, bounded existing audio/reaction queues and finite AI timeout. |
| Supply chain | Unused speech synthesizer dependency, unpinned tray/image deps, outdated direct audio package. | Updated direct pins; removed unused pyttsx3 from requirements. Added separate dependency audit script; existing environments may still have unused packages. |
| Conversation | Unrestricted listening could continue indefinitely. | 45-second inactivity timeout, returns to wake-word standby; microphone remains on until explicitly muted. |
| Model integrity | Archive digest was only recorded. | Pinned independently corroborated SHA-256; installed model comparison command; no overwrite on failure. |
| Packaging | Runtime dependency versions were only partly pinned. | Maintainer-generated runtime lock with hashes and separately pinned packaging tool wheels; setup fails if lock is absent. |

## Verified in the development environment
41 automated tests passed: eight command-engine tests, twenty security and
regression tests, six dependency-lock validation tests, and seven voice/sound
tests. Includes synthetic archive extraction, traversal/name collision/symlink
rejection, size limits, pinned model hash and installed-file comparisons,
Unicode model paths, wake-word timeout, local AI endpoint and output,
settings recovery, simulated microphone lock, ambient policy and raster limits.
The maintainer reported successful installation from a clean project copy and
basic microphone operation on an existing Windows machine. This is not an
independent clean-OS or VM test.
Python source compilation succeeded. Tests use mocked Windows/audio services;
they did not execute a real Windows microphone or native Win32 lock screen.

## Outstanding / not verified
- The maintainer supplied a Windows pip-audit screenshot reporting no known
  vulnerabilities. The supplied lock contains 16 runtime packages; all 16
  archive SHA-256 values were matched against official PyPI release records.
  See DEPENDENCY-REVIEW.md for the complete list and scope. This audit was
  not independently reproduced in the development environment. Re-run before
  each release and review native libraries and transitive dependencies.
- The speech model uses the official HTTPS source. No authenticated publisher
  checksum was independently obtained. The model archive is now pinned to an
  independently corroborated SHA-256 digest and verification fails closed.
  Sources: LuneOS package recipe and Fedora package review. This is not
  publisher signature verification. Validate model provenance before bundling.
- Test fresh install, Windows Defender scan, tray, locking/unlocking (Win+L),
  UAC/secure desktop, sleep/resume, audio-device unplug, permission denial,
  no microphone activation on restart, repeated application launch, uninstall,
  CPU/RAM/battery consumption, and network traffic on Windows 10/11 VMs.
- The app uses a Python interpreter and native third-party dependencies; keep
  Python, system drivers, Ollama (if used), and all dependencies security-patched.
  PyPI audits cannot cover every native dependency or unknown vulnerability.
- No signed EXE or installer has been built or scanned yet. This package is
  source-only; build, review and sign any future executable separately.
- Threat model: this code runs as the current user. It is not a sandbox against
  malicious software already running under that account. Other local software
  could impersonate a loopback service. Keep Ollama local and disable cloud
  features if using it for private speech.
- Speech/AI recognition is approximate; continuous listening is intentional only
  after explicit activation and displays a mic indicator. The app does not
  provide speaker verification or guarantee recognition of every stop command;
  use the UI/tray stop button if needed.

## Official technical references
- LuneOS model hash: https://github.com/webOS-ports/meta-webos-ports/blob/master/meta-luneos/recipes-support/vosk/vosk-model-small-en-us_0.15.bb
- Fedora model hash: https://bugzilla.redhat.com/show_bug.cgi?id=2446523
- Vosk models: https://alphacephei.com/vosk/models
- PyPA dependency auditor: https://github.com/pypa/pip-audit
- Pillow security advisories: https://github.com/python-pillow/Pillow/security/advisories
- Pillow release 13.0.0: https://pypi.org/project/pillow/13.0.0/
- Sounddevice package: https://pypi.org/project/sounddevice/
- Windows input desktop: https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-openinputdesktop
- Windows mutex: https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-createmutexw
- Ollama local privacy/settings: https://docs.ollama.com/faq

**Release status:** Source-only development release candidate for evaluation;
not certified or approved as a stable or signed executable release. Known
remaining validation limits are listed above. No software is guaranteed 100% safe.

## Focus Edition 1.1.0-rc.1 review scope

The inherited security review above applies to the earlier source. The new focus implementation stores bounded task text, durations and the phrase deck in an atomic local JSON file under LOCALAPPDATA/NEWTON. It does not request microphone access, make network requests, or modify Windows power settings. The existing microphone is stopped when Focus begins and never automatically enabled afterward. Power settings are opened only on user action via a fixed Windows URI. Timers pause on known lock/hidden state. Original voice/model safeguards and dependency hash locks remain. The Windows frozen executable and real hardware were not tested in the Linux preparation environment; the build aborts on failing tests or the synthetic Windows GUI smoke test. The prior dependency scan is not evidence of a current scan. Review current advisories and real Windows behavior before labeling a release stable.

## RC.2 dependency removal

GHSA-rr9w-vmjp-9cg9 affected the previously locked Pillow. RC.2 removes Pillow and pystray from the runtime requirements and lock rather than suppressing the advisory. It excludes both packages from PyInstaller, checks the installed build environment and archive for removed dependency names, and leaves the live OSV gate unchanged. PNG dock artwork is static; eye rendering uses bounded grayscale output and Tk PhotoImage. The included font is registered with FR_PRIVATE for the process only. Windows notification area functionality uses Shell_NotifyIconW in a separate thread with fixed menu actions. Unit tests were run while both removed imports were blocked. Windows graphics/notification icon and live advisory verification remain build-time checks, not results from Linux. The previous RC.1 security review is historical. See https://github.com/advisories/GHSA-rr9w-vmjp-9cg9 and https://learn.microsoft.com/windows/win32/shell/taskbar.
