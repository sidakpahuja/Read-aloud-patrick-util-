"""Read-only Steam discovery. No Steam client or third-party VDF module required."""
import os
from pathlib import Path
import re

_PAIR = re.compile(r'"((?:\\.|[^"\\])*)"\s*"((?:\\.|[^"\\])*)"')


def _pairs(file):
    try:
        data = file.read_text(encoding="utf-8-sig", errors="surrogateescape")
    except OSError:
        return
    for key, raw in _PAIR.findall(data):
        if "\0" not in raw:
            yield key.lower(), re.sub(r'\\(["\\])', r'\1', raw)


def _libraries():
    home = Path.home()
    roots = [home / p for p in (
        ".local/share/Steam", ".steam/steam", ".steam/root", ".steam/debian-installation",
        ".var/app/com.valvesoftware.Steam/.local/share/Steam",
        ".var/app/com.valvesoftware.Steam/data/Steam",
        "snap/steam/common/.local/share/Steam", "snap/steam/common/.steam/steam")]
    if os.getenv("XDG_DATA_HOME"):
        roots.insert(0, Path(os.environ["XDG_DATA_HOME"]) / "Steam")
    seen = set()
    for root in roots:
        try:
            root = root.resolve(strict=True)
        except (OSError, RuntimeError):
            continue
        if root in seen:
            continue
        seen.add(root)
        yield root / "steamapps"
        for file in (root / "steamapps/libraryfolders.vdf", root / "config/libraryfolders.vdf"):
            for key, value in _pairs(file):
                if key != "path" and not key.isdecimal():
                    continue
                path = Path(value)
                if not path.is_absolute():
                    continue
                try:
                    path = path.resolve(strict=True)
                except (OSError, RuntimeError):
                    continue
                if path not in seen:
                    seen.add(path)
                    yield path / "steamapps"


def games() -> dict[str, Path]:
    """Map Steam app IDs to installed directories, skipping stale manifests."""
    found = {}
    for library in _libraries():
        try:
            for file in library.glob("appmanifest_*.acf"):
                appid = file.stem.removeprefix("appmanifest_")
                fields = dict(_pairs(file))
                folder = fields.get("installdir", "")
                if not appid.isdecimal() or fields.get("appid", appid) != appid:
                    continue
                if not folder or folder in (".", "..") or "/" in folder:
                    continue
                directory = library / "common" / folder
                if directory.is_dir():
                    found.setdefault(appid, directory)
        except OSError:
            continue
    return found


def prefixes(appid: str) -> list[Path]:
    """Find existing Proton prefixes, even if the game has moved libraries."""
    if not re.fullmatch(r"[0-9]+", appid):
        return []
    result = []
    for library in _libraries():
        prefix = library / "compatdata" / appid / "pfx"
        try:
            if prefix.is_dir():
                result.append(prefix)
        except OSError:
            continue
    return result
