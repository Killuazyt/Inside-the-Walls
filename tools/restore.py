"""Fetch and verify the Inside the Walls release. No GitHub account or external modules required."""
from __future__ import annotations
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import sys
import time
import zipfile
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from http.client import IncompleteRead
from urllib.parse import quote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
TAG = "v1.0.0"
BASE = f"https://github.com/Killuazyt/Inside-the-Walls/releases/download/{TAG}/"
DATA = json.loads((ROOT / "manifests/release.json").read_text(encoding="utf-8"))
GROUPS = {
    "atlas": "00_Atlas.blend",
    "shiganshina": "01_Shiganshina.blend",
    "trost": "02_Trost.blend",
    "stohess": "03_Stohess.blend",
    "mitras": "04_Mitras.blend",
    "guide": "Camera_Guide.zip",
    "film": "Inside_the_Walls.mp4",
    "stills": "Stills_4K.zip",
    "edit": "Edit_and_Frames.zip",
    "textures": "Textures.zip",
}
CHUNK = 2**20


def check_name(name):
    path = PurePosixPath(name)
    if not path.parts or path.is_absolute() or ".." in path.parts or ":" in name or "\\" in name:
        raise ValueError(f"Unsafe path in manifest: {name}")
    if str(path) != name:
        raise ValueError(f"Non-canonical path in manifest: {name}")
    return path


def digest(stream, dest=None):
    result = sha256()
    while chunk := stream.read(CHUNK):
        result.update(chunk)
        if dest is not None:
            dest.write(chunk)
    return result.hexdigest()


def validate(path, expected, size=None):
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"Missing file or symbolic link: {path}")
    if size is not None and path.stat().st_size != size:
        raise ValueError(f"Unexpected size: {path}")
    with path.open("rb") as f:
        if digest(f) != expected:
            raise ValueError(f"SHA-256 mismatch: {path}")


def safe_target(root, name):
    p = root
    for component in check_name(name).parts:
        p = p / component
        if p.is_symlink():
            raise ValueError(f"Refusing symbolic link: {p}")
    return p


def fetch(name, cache, offline):
    meta = DATA[name]
    asset = safe_target(cache, name)
    expected = meta["bytes"]
    if asset.exists() or offline:
        validate(asset, meta["sha256"], expected)
        return asset
    cache.mkdir(exist_ok=True, parents=True)
    partial = safe_target(cache, name + ".part")
    for attempt in range(4):
        start = partial.stat().st_size if partial.exists() else 0
        if start == expected:
            break
        if start > expected:
            raise ValueError(f"Unexpected partial size. Select a fresh cache: {partial}")
        headers = {"User-Agent": "Inside-the-Walls-restore/1.0", "Accept-Encoding": "identity"}
        if start:
            headers["Range"] = f"bytes={start}-"
        try:
            request = Request(BASE + quote(name), headers=headers)
            with urlopen(request, timeout=120) as response:
                if urlsplit(response.geturl()).scheme != "https":
                    raise ValueError("Download did not use HTTPS")
                if response.status == 206:
                    interval = response.headers.get("Content-Range", "")
                    if not interval.startswith(f"bytes {start}-") or not interval.endswith(f"/{expected}"):
                        raise ValueError(f"Unexpected HTTP range for {name}")
                elif response.status == 200:
                    # A server can ignore Range. Restart only the tool's incomplete file.
                    start = 0
                else:
                    raise ValueError(f"Unexpected HTTP status {response.status} for {name}")
                done, mark = start, start // (64 * CHUNK)
                with partial.open("ab" if start else "wb") as f:
                    while chunk := response.read(CHUNK):
                        done += len(chunk)
                        if done > expected:
                            raise ValueError(f"Download larger than manifest: {name}")
                        f.write(chunk)
                        if done // (64 * CHUNK) > mark:
                            mark = done // (64 * CHUNK)
                            print(f"  {name}  {100 * done / expected:.0f}%", flush=True)
                if done == expected:
                    break
        except HTTPError as exc:
            if attempt == 3 or (exc.code < 500 and exc.code not in (403, 408, 429)):
                raise ValueError(f"HTTP {exc.code} downloading {name}") from None
        except (URLError, TimeoutError, ConnectionError, IncompleteRead) as exc:
            if attempt == 3:
                raise ValueError(f"Interrupted download: {name} ({type(exc).__name__})") from None
        if attempt < 3:
            time.sleep(2**attempt)
    validate(partial, meta["sha256"], expected)
    if asset.exists():
        raise FileExistsError(asset)
    partial.rename(asset)
    return asset


def extract(asset, dest):
    members = DATA[asset.name]["files"]
    if asset.suffix == ".zip":
        with zipfile.ZipFile(asset) as archive:
            listed = archive.namelist()
            if len(listed) != len(members) or set(listed) != set(members):
                raise ValueError(f"Unexpected ZIP contents: {asset.name}")
            for name, expected in members.items():
                target = safe_target(dest, name)
                target.parent.mkdir(exist_ok=True, parents=True)
                if target.exists():
                    validate(target, expected)
                    continue
                with archive.open(name) as source, target.open("xb") as out:
                    if digest(source, out) != expected:
                        raise ValueError(f"SHA-256 mismatch during extraction: {name}")
    else:
        if list(members) != [asset.name] or DATA[asset.name]["sha256"] != members[asset.name]:
            raise ValueError(f"Unexpected manifest entry: {asset.name}")
        target = safe_target(dest, asset.name)
        dest.mkdir(exist_ok=True, parents=True)
        if target.exists():
            validate(target, members[asset.name])
        else:
            with asset.open("rb") as src, target.open("xb") as out:
                if digest(src, out) != members[asset.name]:
                    raise ValueError(f"Copy mismatch: {asset.name}")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", type=str.lower, choices=tuple(GROUPS) + ("scenes",),
                        help="Pick parts of the release. The default is the complete release.")
    parser.add_argument("--dest", type=Path, default=Path("restored"),
                        help="Result folder. Existing files are checked and never replaced.")
    parser.add_argument("--cache", type=Path, default=Path("downloads"),
                        help="Directory for the downloaded Release assets.")
    parser.add_argument("--offline", action="store_true", help="Use files already in the cache.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--verify", action="store_true", help="Check the restored files, with no downloads or writes.")
    mode.add_argument("--download-only", action="store_true", help="Download and verify the assets without extracting.")
    mode.add_argument("--list", action="store_true", help="Print asset names and sizes.")
    args = parser.parse_args()
    if set(GROUPS.values()) != set(DATA):
        raise ValueError("Incomplete release manifest")
    selected = set(args.only or GROUPS)
    if "scenes" in selected:
        selected.update(n for n, file in GROUPS.items() if file.endswith(".blend"))
    entries = [(n, file) for n, file in GROUPS.items() if n in selected]
    total = sum(DATA[name]["bytes"] for _, name in entries)
    files = sum(len(DATA[name]["files"]) for _, name in entries)
    print(f"{TAG} | {len(entries)} assets | {total:,} bytes | {files} files", flush=True)
    dest, cache = args.dest.expanduser().resolve(), args.cache.expanduser().resolve()
    if args.list:
        for short, name in entries:
            print(f"{short:15} {DATA[name]['bytes'] / 2**20:7.1f} MiB  {name}")
        return
    if not args.verify and dest == cache and not args.download_only:
        raise ValueError("Keep the download cache separate from the restored folder")
    if not args.verify and not args.download_only:
        for _, name in entries:
            for member in DATA[name]["files"]:
                target = safe_target(dest, member)
                if target.exists() and not target.is_file():
                    raise ValueError(f"Not a file: {target}")
    for _, name in entries:
        print(f"Checking {name}", flush=True)
        if args.verify:
            for member, expected in DATA[name]["files"].items():
                validate(safe_target(dest, member), expected)
        else:
            asset = fetch(name, cache, args.offline)
            if not args.download_only:
                extract(asset, dest)
        print(f"  SHA-256 OK  {name}", flush=True)
    print("Verified", cache if args.download_only else dest)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, zipfile.BadZipFile, EOFError) as err:
        print(f"Stopped: {err}", file=sys.stderr)
        sys.exit(1)
