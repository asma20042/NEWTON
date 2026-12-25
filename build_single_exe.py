"""Build a single-file unsigned Windows test executable from verified inputs."""
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

from build_exe import BASE, LOCKS, run, digest
from audit_locked import audit

OUTPUT = BASE / "dist-onefile"


def verify_contents(listing):
    """Validate the expected embedded file names, not just the presence of an EXE."""
    names = json.loads(listing)
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        raise RuntimeError("Unexpected archive viewer result.")
    entries = {n.replace("\\", "/").lower() for n in names}
    required = {"newton.ico", "models/vosk-model-small-en-us-0.15/am/final.mdl",
                "models/vosk-model-small-en-us-0.15/conf/model.conf",
                "models/vosk-model-small-en-us-0.15/graph/gr.fst",
                "models/vosk-model-small-en-us-0.15/graph/hclr.fst",
                "notices/license", "notices/third-party-notices.md", "assets/phrases.json", "assets/focusfont.ttf", "assets/focusfont-license.txt", "assets/tray-off.ico", "assets/tray-on.ico", "assets/window-icon.png", *(f"assets/dock-{name}.png" for name in ("mic","full","auto","mood","tasks","focus","settings"))}
    if any(n.startswith(("pil/","pystray/","pillow-","pystray-")) or "/pil/" in n or "/pystray/" in n for n in entries):
        raise RuntimeError("Removed image or tray dependency found in archive.")
    missing = required - entries
    if missing:
        raise RuntimeError("Missing embedded files: " + ", ".join(sorted(missing)))
    if not any(n.endswith("/libvosk.dll") or n == "libvosk.dll" for n in entries):
        raise RuntimeError("Missing embedded Vosk DLL")
    if not any("portaudio" in n and n.endswith(".dll") for n in entries):
        raise RuntimeError("Missing embedded PortAudio DLL")


def main():
    if sys.platform != "win32" or sys.version_info[:2] != (3, 11) or struct.calcsize("P") != 8:
        raise RuntimeError("Use Windows x64 with 64-bit CPython 3.11.")
    if OUTPUT.exists():
        raise RuntimeError("dist-onefile already exists. Move or rename it before rebuilding.")
    for name in (*LOCKS, "NEWTON.ico", "LICENSE", "THIRD-PARTY-NOTICES.md"):
        if not (BASE / name).is_file():
            raise RuntimeError("Missing required file: " + name)

    audit(BASE)  # Build-time only; a failed or unavailable check blocks output.
    with tempfile.TemporaryDirectory(prefix="newton-build-", dir=BASE) as tmp:
        work = Path(tmp)
        print("Creating isolated build environment...", flush=True)
        run(sys.executable, "-I", "-m", "venv", work / "venv", cwd=work)
        python = work / "venv" / "Scripts" / "python.exe"
        pip = (python, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check")
        common = ("install", "--index-url", "https://pypi.org/simple",
                  "--require-hashes", "--no-cache-dir")
        run(*pip, *common, "--only-binary=:all:", "-r", BASE / LOCKS[0], cwd=work)
        run(*pip, *common, "--no-build-isolation", "-r", BASE / LOCKS[1], cwd=work)
        run(*pip, *common, "--only-binary=:all:", "-r", BASE / LOCKS[2],
            "-r", BASE / LOCKS[0], cwd=work)
        run(*pip, "check", cwd=work)
        installed=json.loads(subprocess.check_output([str(python),"-I","-m","pip","list","--format=json"],cwd=work,text=True))
        if any(item["name"].lower() in ("pillow","pystray") for item in installed):raise RuntimeError("Removed dependency installed unexpectedly.")
        run(python, "-E", "-m", "unittest", "discover", "-v")

        # Fetch and validate the exact speech model, not a personal installation.
        shutil.copy2(BASE / "setup_model.py", work / "setup_model.py")
        run(python, "-I", work / "setup_model.py", cwd=work)
        site = work / "venv" / "Lib" / "site-packages"
        audio_data = site / "_sounddevice_data"
        if not audio_data.is_dir():
            raise RuntimeError("Expected sounddevice native PortAudio data missing.")

        # Preserve the notice texts and installed package metadata for review.
        notices = work / "notices"
        notices.mkdir()
        shutil.copy2(BASE / "assets" / "FocusFont-LICENSE.txt", notices / "FocusFont-LICENSE.txt")
        for name in ("LICENSE", "THIRD-PARTY-NOTICES.md", "SECURITY.md", *LOCKS):
            shutil.copy2(BASE / name, notices / name)
        for directory in sorted(site.glob("*.dist-info")):
            shutil.copytree(directory, notices / directory.name)
        python_license = Path(sys.base_prefix) / "LICENSE.txt"
        if python_license.is_file():
            shutil.copy2(python_license, notices / "Python-LICENSE.txt")
        (notices / "BUILD-INVENTORY.txt").write_text(
            subprocess.check_output([str(python), "-I", "-m", "pip", "list", "--format=freeze"],
                                    text=True), encoding="utf-8")
        print("Building single-file executable...", flush=True)
        run(python, "-I", "-m", "PyInstaller", "--noconfirm", "--clean",
            "--onefile", "--windowed", "--noupx", "--name", "NEWTON",
            "--icon", BASE / "NEWTON.ico",
            "--add-data", str(BASE / "NEWTON.ico") + ":.",
            "--add-data", str(BASE / "assets") + ":assets",
            "--specpath", work / "spec", "--workpath", work / "work",
            "--distpath", work / "dist",
            "--collect-binaries", "vosk", "--collect-data", "vosk",
            "--hidden-import", "_cffi_backend", "--exclude-module", "PIL", "--exclude-module", "pystray",
            "--add-data", str(audio_data) + ":_sounddevice_data",
            "--add-data", str(work / "models") + ":models",
            "--add-data", str(notices) + ":notices",
            BASE / "newton.py", cwd=work)
        exe = work / "dist" / "NEWTON.exe"
        if not exe.is_file():
            raise RuntimeError("Missing executable output.")
        # Inspect the bundled archive without executing the resulting application.
        result = subprocess.check_output([
            str(python), "-I", "-c",
            "import json,sys; from PyInstaller.archive.readers import CArchiveReader; "
            "print(json.dumps(list(CArchiveReader(sys.argv[1]).toc)))", str(exe)],
            cwd=work, text=True, encoding="utf-8")
        verify_contents(result)
        # Verify actual frozen GUI initialization and synthetic focus transitions.
        # No microphone, network call, power changes or personal data are used by this smoke test.
        subprocess.run([str(exe), "--smoke-test"], cwd=work, check=True, timeout=120)
        print("Frozen Windows UI smoke test passed.", flush=True)
        print("Embedded icon, speech model, DLLs and notices found.", flush=True)

        out = work / "verified-output"
        out.mkdir()
        shutil.copy2(exe, out / "NEWTON.exe")
        shutil.copy2(notices / "BUILD-INVENTORY.txt", out / "BUILD-INVENTORY.txt")
        shutil.make_archive(str(out / "NEWTON-Third-Party-Notices"), "zip", notices)
        (out / "SHA256SUMS.txt").write_text(
            "".join(f"{digest(file)}  {file.name}\n" for file in sorted(out.iterdir())),
            encoding="ascii")
        if OUTPUT.exists():
            raise RuntimeError("Output directory appeared during build. Not overwritten.")
        shutil.move(str(out), str(OUTPUT))
    print("Build complete. Unsigned test executable:", OUTPUT / "NEWTON.exe", flush=True)

if __name__ == "__main__":
    main()
