# NEWTON v1.0.0-rc.1 — Windows portable build test

For private maintainer testing only. The executable is unsigned. This kit
does not assert that the Windows build has been tested or approved for distribution.

1. Extract the whole source ZIP to an ordinary user-owned directory; close any
   running NEWTON instance using its tray menu.
2. Run BUILD-EXE.cmd as a regular user. Windows x64 and Python 3.11 x64 are
   required on the BUILD machine only. Internet is needed for pinned packages
   and the verified speech model. A fresh, temporary venv is used automatically.
3. After success, open dist/NEWTON/NEWTON.exe. Keep the entire dist/NEWTON
   directory intact, including _internal; it is not a single-file executable.
4. Do not disable Defender, SmartScreen or hash verification. If a protection
   blocks execution, stop and inspect the warning before proceeding.
5. Test on a clean Windows VM with no Python or Ollama installed before release:
   - launch, tray and quit; no administrator rights;
   - microphone OFF initially, explicit opt-in and OFF on lock/return;
   - wake word, robot chirps, repeated English interaction, timeout, mute;
   - offline speech interaction, local AI disabled;
   - fullscreen, idle/charging and settings persistence;
   - no unexpected network traffic or system changes.
6. Audit the new build dependencies and complete the bundled native library,
   license, attribution and redistribution review before publishing. The copied
   metadata is an inventory aid, not a complete license compliance review.
7. Use Windows Security to scan the entire output folder. Use SHA256SUMS.txt to
   record integrity; it is not a signature. Recompute hashes after signing.
8. Do not publish this build until the maintainer checks have been completed.

Build tool: https://pyinstaller.org/en/stable/usage.html
Signing: https://learn.microsoft.com/windows/apps/package-and-deploy/code-signing-options
