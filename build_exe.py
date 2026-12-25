"""Build an unsigned, private Windows x64 portable test package, not a release."""
import hashlib
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parent
DIST = BASE / "dist" / "NEWTON"
LOCKS = ("requirements-tools.txt", "requirements-lock.txt", "requirements-build-lock.txt")


def run(*args, cwd=BASE):
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("PYTHON", "PIP_"))}
    env["PIP_CONFIG_FILE"] = os.devnull
    env["PYINSTALLER_CONFIG_DIR"] = str(cwd / ".pyinstaller-cache")
    subprocess.run([str(a) for a in args], cwd=cwd, env=env, check=True)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    if sys.platform != "win32" or sys.version_info[:2] != (3, 11) or struct.calcsize("P") != 8:
        raise RuntimeError("Use Windows x64 with 64-bit CPython 3.11.")
    if DIST.exists():
        raise RuntimeError("dist/NEWTON already exists. Move that folder before rebuilding.")
    for name in LOCKS:
        if not (BASE / name).is_file():
            raise RuntimeError("Missing lock: " + name)
    if not (BASE / "NEWTON.ico").is_file():
        raise RuntimeError("Missing NEWTON.ico.")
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
        run(python, "-E", "-m", "unittest", "discover", "-v")
        # Always download a fresh hash-verified model into the temporary build
        # tree: no reuse of potentially changed files in the source folder.
        shutil.copy2(BASE / "setup_model.py", work / "setup_model.py")
        run(python, "-I", work / "setup_model.py", cwd=work)
        site = work / "venv" / "Lib" / "site-packages"
        audio_data = site / "_sounddevice_data"
        if not audio_data.is_dir():
            raise RuntimeError("Expected sounddevice native PortAudio data missing.")
        print("Building portable Windows executable...", flush=True)
        run(python, "-I", "-m", "PyInstaller", "--noconfirm", "--clean",
            "--onedir", "--windowed", "--noupx", "--name", "NEWTON",
            "--icon", BASE / "NEWTON.ico",
            "--add-data", str(BASE / "NEWTON.ico") + ":.",
            "--add-data", str(BASE / "assets") + ":assets",
            "--specpath", work / "spec", "--workpath", work / "work",
            "--distpath", work / "dist",
            "--collect-binaries", "vosk", "--collect-data", "vosk",
            "--hidden-import", "_cffi_backend", "--exclude-module", "PIL", "--exclude-module", "pystray",
            "--add-data", str(audio_data) + ":_sounddevice_data",
            "--add-data", str(work / "models") + ":models",
            BASE / "newton.py", cwd=work)
        package = work / "dist" / "NEWTON"
        if not (package / "NEWTON.exe").is_file():
            raise RuntimeError("Missing executable output.")
        internal = package / "_internal"
        if not (internal / "NEWTON.ico").is_file():
            raise RuntimeError("Missing window icon from bundle.")
        for asset in ("phrases.json", "FocusFont.ttf", "FocusFont-LICENSE.txt","tray-off.ico","tray-on.ico","window-icon.png",*(f"dock-{name}.png" for name in ("mic","full","auto","mood","tasks","focus","settings"))):
            if not (internal / "assets" / asset).is_file():raise RuntimeError("Missing focus asset: " + asset)
        required = internal / "models" / "vosk-model-small-en-us-0.15" / "am" / "final.mdl"
        if not required.is_file() or not list(internal.rglob("libvosk.dll")) or not list(internal.rglob("*portaudio*.dll")):
            raise RuntimeError("Expected native libraries or model missing from bundle.")
        # Preserve notices and package metadata for further license review.
        for name in ("LICENSE", "THIRD-PARTY-NOTICES.md", "SECURITY.md", "PORTABLE-TEST.md", *LOCKS):
            shutil.copy2(BASE / name, package / name)
        notices = package / "third-party-metadata"
        notices.mkdir()
        for directory in sorted(site.glob("*.dist-info")):
            shutil.copytree(directory, notices / directory.name)
        python_license = Path(sys.base_prefix) / "LICENSE.txt"
        if python_license.is_file():
            shutil.copy2(python_license, notices / "Python-LICENSE.txt")
        (package / "BUILD-INVENTORY.txt").write_text(
            subprocess.check_output([str(python), "-I", "-m", "pip", "list", "--format=freeze"],
                                    text=True), encoding="utf-8")
        with (package / "SHA256SUMS.txt").open("w", encoding="utf-8") as out:
            for file in sorted(package.rglob("*")):
                if file.is_file() and file.name != "SHA256SUMS.txt":
                    out.write(f"{digest(file)}  {file.relative_to(package).as_posix()}\n")
        if DIST.exists():
            raise RuntimeError("Output folder appeared during build. Not overwritten.")
        DIST.parent.mkdir(exist_ok=True)
        shutil.move(str(package), str(DIST))
    print("Unsigned test bundle:", DIST / "NEWTON.exe", flush=True)


if __name__ == "__main__":
    main()
