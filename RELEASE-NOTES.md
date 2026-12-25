# NEWTON 1.1.0-rc.2 — Focus Edition

This is an unsigned release candidate, not a stable or safety-certified release. RC.2 removes Pillow and pystray in response to GHSA-rr9w-vmjp-9cg9. The audit gate remains mandatory; there is no exception or suppression. Native Windows tray and private font now have an additional frozen smoke check.

- Compact original monochrome dock.
- Task list with independent focus durations and countdowns.
- 490 locally stored English phrases, with no repetitions within one complete cycle.
- Original Newton eyes and original electronic laugh at session transitions.
- Next-task message below the eyes, visible for three seconds after fade-in.
- Optional Windows power-setting guidance; no automatic power configuration.
- Time expiry advances the timer but does not falsely mark a task complete.
- Local task storage, resume remaining time, and manual pause.
- Existing offline English voice, optional local AI, tray and ambient functionality.
- New Focus code does not use microphone or network. Focus explicitly stops voice capture and does not restart it automatically.

## Build gate

Unit tests pass in the Linux preparation environment. The maintainer supplied an already-built Windows x64 candidate. During release packaging, 64 source unit tests passed again and all three SHA-256 entries matched the supplied release artifacts. The build inventory matches the exact pinned versions. The executable was not independently run on Windows during this packaging review, and physical device compatibility remains unverified. For a new build, run the automated Windows build. It checks exact locked PyPI versions against OSV before installation, fails closed on advisories or an unavailable/invalid response, then runs the automated tests and frozen smoke test. Only package names and versions are sent to OSV. Do not publish an EXE if the build fails or if the archive verification fails. The executable, if generated, is unsigned. Keep Windows protections enabled.
