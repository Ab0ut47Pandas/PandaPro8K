"""File-only operations for PandaPro8K Studio. No updater or device access."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.request import urlopen

from connect_log import history

HERE = Path(__file__).resolve().parent
if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(HERE.parent / "tools"))
from patch_firmware import sha, transform

FEED = "https://pc-connect-update.gamesir-cdn.com/latest.yml"
CHECKED = "1.17.12"
INSTALLER = "3j1Bia2aurz1qnsIF9/lQuzKxCrYgl42MC743pwnahjXCoHkwY0dgIXy0APq+JpCTxPfvasMB/eVdSA7elgBtA=="
# Pin both identities independently of the file containing the edits.
TARGETS = {
    "controller": ("DV", "2.4.2", 2192704,
                   "dbafef51e9d617f00865c811354536e4f9157a163826fae10ce0c54b4d156400",
                   "16e519c80c281ec155465bdcaca7537f010c475713ae3a14368bbe1b3f07de56",
                   "df349e29366f13a6d2e6d366cd9d6fcf14d80f4b902f31e878564eaf11e07466"),
    "receiver": ("DG", "1.4.2", 1481440,
                 "04b3a0362cd4b96619840c9627c686220f53654611974c32fb117fddcf6836f0",
                 "e1fa277b641a04619dac3ab501976aa1b2de4b2fc34cde641cfd6687f8126ce4",
                 "1e9948c8d84e4235f36cb5f6a5c12e337a05b9e4fe523577ae782b7f49887a9f")
}
WARNING = ("EXPERIMENTAL • DO NOT FLASH\nThese No_Key files are for offline analysis only. "
           "They have never been tested on hardware. Do not substitute them for Key files. "
           "Stock copies are from the package folder, not backups of your device.\n")


def manifest(kind):
    m = json.loads((HERE / "data" / (kind + "-manifest.json")).read_text(encoding="utf-8"))
    part, version, length, source, result, _ = TARGETS[kind]
    name = f"GS_G7_Pro_CE_{part}_V{version.replace('.', '')}_No_Key.ufw"
    if (m["schema"], m["id"], m["component"], m["source_name"], m["base_version"],
        m["size"], m["source_sha256"], m["result_sha256"]) != (1, kind, kind, name, version, length, source, result):
        raise ValueError("Unexpected patch data for " + kind)
    return m


def find_folder():
    choices = [Path(os.environ.get(k, "")) / sub / "GameSir Connect/resources/dfu/packages"
               for k, sub in (("LOCALAPPDATA", "Programs"), ("ProgramFiles", ""), ("ProgramFiles(x86)", ""))
               if os.environ.get(k)]
    return next((p for p in choices if p.is_dir()), choices[0] if choices else Path.home())


def connect_version(folder):
    """Read the executable's fixed version resource without running Connect."""
    if os.name != "nt" or tuple(x.lower() for x in folder.parts[-3:]) != ("resources", "dfu", "packages"):
        return None
    import ctypes as c
    path = folder.parents[2] / "GameSir Connect.exe"
    if not path.is_file():
        return None
    api = c.WinDLL("version")
    size = api.GetFileVersionInfoSizeW(str(path), None)
    if not 0 < size <= 2_000_000:
        return None
    data = c.create_string_buffer(size)
    if not api.GetFileVersionInfoW(str(path), 0, size, data):
        return None
    info = c.POINTER(c.c_uint32)()
    length = c.c_uint()
    if not api.VerQueryValueW(data, "\\", c.byref(info), c.byref(length)):
        return None
    if length.value < 16 or info[0] != 0xFEEF04BD:
        return None
    return f"{info[2] >> 16}.{info[2] & 0xffff}.{info[3] >> 16}"


def packages(folder):
    """Resolve only the exact audited filenames. Check bytes again when exporting."""
    rows = {}
    for kind in TARGETS:
        m = manifest(kind)
        row = {}
        for label, name, digest in [
            ("No_Key", m["source_name"], m["source_sha256"]),
            ("Key", m["source_name"].replace("_No_Key", "_Key"), TARGETS[kind][5])
        ]:
            path = folder / name
            try:
                if not path.is_file():
                    status = "Missing"
                elif path.stat().st_size != m["size"]:
                    status = "Size mismatch"
                else:
                    status = "Verified" if sha(path.read_bytes()) == digest else "Hash mismatch"
            except OSError:
                status = "Unreadable"
            row[label] = status
        rows[kind] = row
    return rows


def identify(path):
    """Match a file by content even if it was renamed. Read known sizes only."""
    records = json.loads((HERE / "data/vendor-file-checks.json").read_text(encoding="utf-8"))
    candidates = [(kind, title, record) for kind, bucket in records.items()
                  for title, record in bucket.items()]
    if not path.is_file() or path.stat().st_size not in {r["size"] for _, _, r in candidates}:
        return None
    with path.open("rb") as f:
        raw = f.read(3_000_001)
    digest = sha(raw)
    for kind, title, row in candidates:
        if row["size"] == len(raw) and row["sha256"] == digest:
            return dict(component=kind, variant=title, version=".".join(row["version"].replace(".", "")),
                        sha256=digest, target=row["pid"])
    return None


EVIDENCE = {
    "loaded": "File loaded only",
    "started": "Result missing",
    "completed": "Success, no readback",
    "failed": "Update failed",
    "conflict": "Conflicting records",
    "matched": "Success + readback",
}


def report(version, files, logs, runs):
    """Limit report content to structured diagnostics. No paths or raw logs."""
    lines = ["PandaPro8K Studio 0.5.1  /  G7 Pro 8K PC", "",
             f"Connect version at scan    {version or 'Unknown'}",
             "Check scope    Local files and past updates on this PC",
             "Install HID    2.4.2 + 1.4.2    /    Queue3 for receiver 1.4.2 only",
             "Rollback only    2.2.9 + 1.3.5 via Backup & restore",
             "Research exports are No_Key only. Do not flash research files.",
             "Past updates may be from another unit. File hashes cannot identify installed firmware."]
    for kind, (_, target, *_) in TARGETS.items():
        lines.extend(["", f"{kind.title()}  /  researched version {target}"])
        event = logs.get(kind)
        if event:
            lines.append(f"Connect history    {event['version']} {event['variant']}    {EVIDENCE[event['status']]}")
            if "readback" in event:
                lines.append(f"Recorded version after update    {event['readback']}")
            if event["variant"] == "Key":
                lines.append("Connect history alone cannot verify a patch.")
        else:
            lines.append("Connect history    Unknown")
        for variant in ("Key", "No_Key"):
            state = files[kind][variant]
            lines.append(f"Local {target} {variant} file    " +
                         ("Exact stock SHA-256 match" if state == "Verified" else state))
    lines.extend(["", "Completed native HID tests in this session",
                  "Link | USB revision | Seconds | Reports/s | Stick changes/s | Extras | Invalid | USB speed | Endpoint ms"])
    lines.extend(" | ".join(row[1:]) for row in runs)
    if not runs:
        lines.append("No runs recorded")
    lines.extend(["", "Stick changes count reports where at least one axis changed.",
                  "The USB input endpoint interval describes scheduling. Actual reports can arrive less often.",
                  "Repeat with both sticks moving throughout the test. This does not measure physical latency."])
    return "\n".join(lines) + "\n"


def release(raw):
    versions = re.findall(rb"(?m)^version:[ \t]*(\d+\.\d+\.\d+)[ \t]*\r?$", raw)
    hashes = re.findall(rb"(?m)^sha512:[ \t]*([A-Za-z0-9+/]{86}==)[ \t]*\r?$", raw)
    if len(raw) > 32768 or len(versions) != 1 or len(hashes) != 1:
        raise ValueError("Connect returned an unfamiliar release format.")
    version = versions[0].decode("ascii")
    return version, (version, hashes[0].decode("ascii")) == (CHECKED, INSTALLER)


def latest():
    with urlopen(FEED, timeout=7) as response:
        if response.url != FEED:
            raise ValueError("Unexpected update location.")
        return release(response.read(32769))


def prepare(folder, kind):
    m = manifest(kind)
    with (folder / m["source_name"]).open("rb") as f:
        stock = f.read(m["size"] + 1)
    modified = transform(stock, m)
    if transform(modified, m, reverse=True) != stock:
        raise ValueError("Reverse check failed for " + kind)
    return m, stock, modified


def export(folder, parent, selected):
    """Create a unique directory. Never replace a user file or write in the DFU tree."""
    folder, parent = folder.resolve(), parent.resolve()
    if not selected or len(set(selected)) != len(selected) or not set(selected) <= TARGETS.keys():
        raise ValueError("Select a controller or receiver package.")
    if parent.is_relative_to(folder) or any(p.name.lower() == "dfu" for p in (parent, *parent.parents)):
        raise ValueError("Choose a destination outside the firmware folder.")
    ready = [prepare(folder, kind) for kind in selected]
    receipt = {"warning": WARNING, "created_utc": datetime.now(timezone.utc).isoformat(), "copies": []}
    with tempfile.TemporaryDirectory(dir=parent, prefix=".PandaPro8K-") as tmp:
        tmp = Path(tmp)
        (tmp / "READ FIRST.txt").write_text(WARNING, encoding="utf-8")
        for m, stock, modified in ready:
            for suffix, data, digest in (("stock", stock, m["source_sha256"]),
                                         ("experimental", modified, m["result_sha256"])):
                name = m["source_name"].removesuffix(".ufw") + "." + suffix + ".ufw.research"
                p = tmp / name
                with p.open("xb") as f:
                    f.write(data)
                if sha(p.read_bytes()) != digest:
                    raise OSError("Saved file failed verification.")
                receipt["copies"].append({"file": name, "sha256": digest, "bytes": len(data)})
        (tmp / "checksums.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
        destination = parent / ("PandaPro8K-RESEARCH-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
        tmp.rename(destination)
    return destination
