"""Bounded local search for the model and version returned by recovery."""
from collections import deque
import os
from pathlib import Path
import stat
import time

# Do not follow junctions or hydrate offline cloud files.
SKIP = (getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400) |
        getattr(stat, "FILE_ATTRIBUTE_OFFLINE", 0x1000) | 0x40000 | 0x400000)


def locations():
    for key in ("LOCALAPPDATA", "ProgramFiles", "ProgramFiles(x86)", "APPDATA"):
        base = os.environ.get(key)
        if base:
            for prefix in ("Programs/GameSir Connect", "GameSir Connect", "GameSirConnect"):
                folder = Path(base) / prefix
                yield folder / "resources/dfu/packages", 0
                yield folder, 5
    home = Path.home()
    for name in ("Downloads", "Desktop", "Documents"):
        yield home / name, 5
    if os.name == "nt":
        # Account for redirected Windows folders as well as the defaults.
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as key:
                for name in ("{374DE290-123F-4565-9164-39C4925E467B}", "Desktop", "Personal"):
                    try:
                        yield Path(os.path.expandvars(winreg.QueryValueEx(key, name)[0])), 5
                    except OSError:
                        continue
        except OSError:
            pass


def local_root(path, recovery):
    if not path.is_absolute() or path == path.parent:
        return False
    if os.name == "nt":
        import ctypes
        if (len(path.drive) != 2 or path.drive[:1].upper() == recovery or
                ctypes.windll.kernel32.GetDriveTypeW(path.anchor) != 3):  # DRIVE_FIXED
            return False
    try:
        for part in reversed((path, *path.parents)):
            if part == part.parent:
                continue
            if not usable(part.lstat(), directory=True):
                return False
    except OSError:
        return False
    return True


def usable(info, directory=False):
    if getattr(info, "st_file_attributes", 0) & SKIP:
        return False
    return stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)


def matching_files(filename, recovery, extra=()):
    """Read directory entries only, opening just exact Key names in the caller."""
    deadline = time.monotonic() + 6
    queue = deque()
    seen = set()
    for folder, depth in [*((p, 3) for p in extra), *locations()]:
        if local_root(folder, recovery):
            queue.append((folder, depth))
    budget = 60000
    while queue and len(seen) < 3500 and budget > 0 and time.monotonic() < deadline:
        folder, depth = queue.popleft()
        if folder in seen:
            continue
        seen.add(folder)
        try:
            candidate = folder / filename
            try:
                if usable(candidate.lstat()):
                    yield candidate
            except OSError:
                pass
            if not depth:
                continue
            with os.scandir(folder) as entries:
                for entry in entries:
                    budget -= 1
                    if budget <= 0 or time.monotonic() >= deadline:
                        return
                    if entry.name.startswith(".") or entry.name.lower() in ("node_modules", "appdata"):
                        continue
                    try:
                        if entry.is_dir(follow_symlinks=False) and usable(entry.stat(follow_symlinks=False), True):
                            queue.append((Path(entry.path), depth-1))
                    except OSError:
                        continue
        except OSError:
            continue
