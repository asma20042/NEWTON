# NEWTON single-file Windows test build

Extract the source kit, close any previous instance, and run
`BUILD-SINGLE-EXE.cmd` as a regular user on Windows x64 with Python 3.11 x64.
The script builds in a fresh temporary environment with the same hash locks
and a freshly verified model. It checks the PyInstaller archive contents
without launching the executable.

The output is `dist-onefile/NEWTON.exe`. No external _internal directory is
necessary. Python and Ollama are not required for ordinary use of a successful
single-file build. Internally, PyInstaller still unpacks the files temporarily
when the app runs; startup may take longer and requires free disk space.

This is an unsigned private test build. Never run it as administrator or
disable Defender or SmartScreen. Test it as an ordinary user and repeat all
checks in PORTABLE-TEST.md. Test launching only the EXE from an otherwise empty
directory, microphone interaction offline, tray, exit, and clean Windows
without Python. Audit the build inventory, model and native library licenses,
including any LGPL obligations, before public redistribution. The generated
notice archive is an inventory aid, not a complete compliance assessment.
Record the checksum after the final build or after signing.

When release checks are complete, users should download only NEWTON.exe
from the GitHub release to run it; provide the license/notice archive and
checksum as separate reference assets. Keep the source and build recipe in
the public repository. Do not commit dist-onefile to the source repository.

https://pyinstaller.org/en/stable/operating-mode.html
