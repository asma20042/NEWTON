"""Bounded, validated one-time download from the official Vosk model site."""
from pathlib import Path, PurePosixPath
import hashlib
import hmac
import argparse
import shutil
import stat
import tempfile
import urllib.parse
import urllib.request
import zipfile

NAME = "vosk-model-small-en-us-0.15"
URL = "https://alphacephei.com/vosk/models/" + NAME + ".zip"
# Independently corroborated upstream archive fingerprint (not a publisher signature):
# https://github.com/webOS-ports/meta-webos-ports/blob/master/meta-luneos/recipes-support/vosk/vosk-model-small-en-us_0.15.bb
# https://bugzilla.redhat.com/show_bug.cgi?id=2446523
EXPECTED_SHA256 = "30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498"
MAX_DOWNLOAD = 80 * 1024**2
MAX_EXTRACT = 300 * 1024**2
REQUIRED = ("am/final.mdl", "conf/model.conf", "graph/Gr.fst", "graph/HCLr.fst")
RESERVED = {"CON", "PRN", "AUX", "NUL", *("COM"+str(i) for i in range(1,10)), *("LPT"+str(i) for i in range(1,10))}

class OfficialRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urllib.parse.urlsplit(newurl)
        if parsed.scheme != "https" or parsed.hostname != "alphacephei.com" or parsed.username or parsed.password or parsed.port not in (None,443):
            raise ValueError("Unexpected model download redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def complete(path):
    return all((path / part).is_file() and (path / part).stat().st_size > 0 for part in REQUIRED)

def validate_archive(z):
    infos = z.infolist()
    if len(infos) > 2048 or sum(i.file_size for i in infos) > MAX_EXTRACT:
        raise ValueError("Archive exceeds limits")
    seen = set()
    files = set()
    dirs = set()
    for item in infos:
        name = item.orig_filename
        if not name or "\\" in name or any(c in name for c in '<>:"|?*') or name.startswith("/") or "\x00" in name:
            raise ValueError("Unsafe archive path")
        parts = name.rstrip("/").split("/")
        if parts[0] != NAME or any(not p or p in (".","..") or p.endswith((" ",".")) or p.split(".")[0].upper() in RESERVED for p in parts):
            raise ValueError("Unsafe archive path")
        key = "/".join(parts).casefold()
        if key in seen:
            raise ValueError("Duplicate archive path")
        seen.add(key)
        mode = (item.external_attr >> 16) & 0o170000
        if mode not in (0, stat.S_IFREG, stat.S_IFDIR) or item.flag_bits & 1:
            raise ValueError("Special or encrypted archive entry")
        parents = ["/".join(parts[:i]).casefold() for i in range(1,len(parts))]
        if any(parent in files for parent in parents):
            raise ValueError("Archive file/directory conflict")
        dirs.update(parents)
        if item.is_dir():
            if key in files:
                raise ValueError("Archive file/directory conflict")
            dirs.add(key)
        else:
            if key in dirs:
                raise ValueError("Archive file/directory conflict")
            files.add(key)
    if not all((NAME+"/"+part).casefold() in files for part in REQUIRED):
        raise ValueError("Missing expected model files")
    return infos

def extract_model(archive, work):
    with zipfile.ZipFile(archive) as z:
        infos = validate_archive(z)
        total = 0
        for item in infos:
            dest = work.joinpath(*PurePosixPath(item.filename).parts)
            if item.is_dir():
                dest.mkdir(parents=True, exist_ok=True)
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(item) as source, dest.open("xb") as out:
                for chunk in iter(lambda: source.read(65536), b""):
                    total += len(chunk)
                    if total > MAX_EXTRACT:
                        raise ValueError("Extracted data exceeds limits")
                    out.write(chunk)
        source = work / NAME
        if not complete(source):
            raise ValueError("Incomplete model")
        return source

def require_archive_hash(actual):
    if not hmac.compare_digest(actual, EXPECTED_SHA256):
        raise ValueError("Model SHA-256 mismatch. Installation stopped. Do not bypass the verification.")

def download_archive(archive):
    opener = urllib.request.build_opener(OfficialRedirect())
    digest = hashlib.sha256()
    print("Downloading English model from the official HTTPS endpoint...", flush=True)
    with opener.open(URL, timeout=60) as response, archive.open("xb") as out:
        size = 0
        for chunk in iter(lambda: response.read(65536), b""):
            size += len(chunk)
            if size > MAX_DOWNLOAD:
                raise RuntimeError("Unexpected download size")
            digest.update(chunk)
            out.write(chunk)
    require_archive_hash(digest.hexdigest())
    print("Archive SHA-256 verified:", digest.hexdigest(), flush=True)

def verify_installed(archive, target):
    """Compare the existing model against the already hash-verified archive."""
    def fingerprint(stream):
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)
        return digest.digest()
    with zipfile.ZipFile(archive) as z:
        infos = validate_archive(z)
        expected = set()
        for item in infos:
            if item.is_dir():
                continue
            relative = PurePosixPath(item.filename).parts[1:]
            path = target.joinpath(*relative)
            expected.add("/".join(relative))
            if not path.is_file() or path.is_symlink() or path.stat().st_size != item.file_size:
                raise ValueError("Existing model file missing or changed: " + "/".join(relative))
            if not path.resolve().is_relative_to(target.resolve()):
                raise ValueError("Model path points outside the model directory")
            with z.open(item) as source, path.open("rb") as installed:
                if not hmac.compare_digest(fingerprint(source), fingerprint(installed)):
                    raise ValueError("Existing model file differs: " + "/".join(relative))
        actual = set()
        for path in target.rglob("*"):
            if path.is_symlink():
                raise ValueError("Unexpected symbolic link in existing model")
            if path.is_file():
                actual.add(path.relative_to(target).as_posix())
        if actual != expected:
            raise ValueError("Existing model contains unexpected files or is incomplete")
    print("Existing model matches the verified archive. No model files changed.", flush=True)

def main():
    parser = argparse.ArgumentParser(description="Install or verify the English speech model")
    parser.add_argument("--verify-existing", action="store_true")
    args = parser.parse_args()
    base = Path(__file__).resolve().parent / "models"
    target = base / NAME
    if complete(target) and not args.verify_existing:
        print("Existing English speech model found. Not overwritten.")
        print("Run VERIFY-MODEL.cmd to verify the installed files against the pinned archive.")
        return
    if args.verify_existing and not complete(target):
        raise RuntimeError("No complete existing model to verify. Run SETUP.cmd.")
    if target.exists() and not args.verify_existing:
        raise RuntimeError("Incomplete model folder. Rename it before retrying.")
    base.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as temp:
        work = Path(temp)
        archive = work / "model.zip"
        download_archive(archive)
        if args.verify_existing:
            verify_installed(archive, target)
            return
        source = extract_model(archive, work)
        if target.exists():
            raise RuntimeError("Model appeared during setup; will not overwrite.")
        shutil.move(str(source),str(target))
    print("Model ready. Speech processing is offline.")

if __name__ == "__main__":
    main()
