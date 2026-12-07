"""Maintainer-only runtime lock generator for Windows / CPython 3.11.

Resolves the pinned direct requirements without installing runtime packages,
then verifies the selected archives using pip's hash-checking mode.
"""
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

BASE = Path(__file__).resolve().parent
DIRECT = BASE / "requirements.txt"
LOCK = BASE / "requirements-lock.txt"
INDEX = "https://pypi.org/simple"

def canonical(name):
    return re.sub(r"[-_.]+", "-", name).lower()

def direct_pins(content):
    pins = {}
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9._-]*)==([A-Za-z0-9][A-Za-z0-9.+!-]*)", line)
        if not m:
            raise ValueError("Direct requirements must use exact name==version pins.")
        name = canonical(m[1])
        if name in pins:
            raise ValueError("Duplicate direct requirement: " + name)
        pins[name] = m[2]
    if not pins:
        raise ValueError("Empty requirements")
    return pins

def build_lock(report, requested):
    if report.get("version") != "1":
        raise ValueError("Unsupported pip installation report version")
    env = report.get("environment", {})
    if env.get("sys_platform") != "win32" or env.get("python_version") != "3.11" or env.get("implementation_name") != "cpython":
        raise ValueError("Expected Windows CPython 3.11 resolution")
    selected = {}
    for item in report["install"]:
        if item.get("is_direct") or item.get("is_yanked"):
            raise ValueError("Direct URL or yanked distribution is not permitted")
        meta = item["metadata"]
        name, version = canonical(meta["name"]), meta["version"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.+!-]*", version):
            raise ValueError("Unexpected package metadata")
        if name in selected:
            raise ValueError("Duplicate package: " + name)
        info = item["download_info"]
        url = urlsplit(info["url"])
        if url.scheme != "https" or url.hostname != "files.pythonhosted.org" or url.username or url.password or url.port not in (None, 443):
            raise ValueError("Distribution not on official PyPI file host: " + name)
        digest = info["archive_info"]["hashes"]["sha256"]
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("Missing or invalid SHA-256: " + name)
        selected[name] = (version, digest)
    for name, version in requested.items():
        if name not in selected or selected[name][0] != version:
            raise ValueError("Resolution does not match direct pin: " + name)
    if not selected:
        raise ValueError("Empty dependency resolution")
    header = "# NEWTON runtime lock: Windows x64, CPython 3.11.\n# Review and audit before public release. Regenerate only as a deliberate maintainer action.\n# Selected artifact SHA-256 hashes; source build tools are not locked here.\n"
    return header + "".join(f"{name}=={version} --hash=sha256:{digest}\n" for name, (version, digest) in sorted(selected.items()))

def pip_run(*args):
    # Do not inherit index URLs, trusted-host overrides or other pip settings.
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("PIP_")}
    env["PIP_CONFIG_FILE"] = os.devnull
    subprocess.run([sys.executable, "-E", "-m", "pip", "--isolated", "--disable-pip-version-check", *args], cwd=BASE, env=env, check=True)

def main():
    if sys.platform != "win32" or sys.version_info[:2] != (3, 11) or struct.calcsize("P") != 8:
        raise RuntimeError("Run on 64-bit Windows with Python 3.11")
    if LOCK.exists():
        raise RuntimeError("Lock already exists. Keep it; rename it only for an intentional update.")
    requested = direct_pins(DIRECT.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="newton-lock-", dir=BASE) as tmp:
        work = Path(tmp)
        report = work / "report.json"
        candidate = work / "requirements-lock.txt"
        print("Resolving exact packages from PyPI (no runtime installation)...", flush=True)
        pip_run("install", "--dry-run", "--ignore-installed", "--no-cache-dir",
                "--index-url", INDEX, "--report", str(report), "-r", str(DIRECT))
        content = build_lock(json.loads(report.read_text(encoding="utf-8")), requested)
        candidate.write_text(content, encoding="utf-8")
        print("Downloading and verifying each selected artifact against its hash...", flush=True)
        pip_run("download", "--require-hashes", "--no-cache-dir", "--index-url", INDEX,
                "--dest", str(work / "downloads"), "-r", str(candidate))
        if LOCK.exists():
            raise RuntimeError("Lock appeared during generation; not overwritten.")
        # Exclusive creation prevents accidentally overwriting an approved lock.
        with LOCK.open("x", encoding="utf-8") as output:
            output.write(content)
    print("Lock created and artifact hashes verified: requirements-lock.txt")
    print("Review and run dependency vulnerability audit before public release.")

if __name__ == "__main__":
    main()
