"""Prepare the two tested packages and supervise the separate Connect updater process."""
from dataclasses import dataclass
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

import firmware as fw

ROOT = fw.HERE if getattr(sys, "frozen", False) else fw.HERE.parent
HELPER = ROOT / "tools/flash_firmware.js"
HOME = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "PandaPro8K/Studio"
UPDATER = "7e2ac7c2bed6266a391c830699763706d4d5628ce1676cfc31dd763b8d3c7e78"
TARGETS = {"controller": ("2.2.9", "2.4.2"), "receiver": ("1.3.5", "1.4.2")}
RECOVERY = r"""
$ErrorActionPreference = 'Stop'
if (Get-Process -Name 'GameSir Connect' -ErrorAction SilentlyContinue) { 'CONNECT'; exit }
Get-PnpDevice -PresentOnly | Where-Object {
  $_.InstanceId -like 'SWD\WPDBUSENUM\_??_USBSTOR#DISK&VEN_BR27&PROD_UBOOT1.00&REV_1.00#*' -and
  $_.FriendlyName -match '^[D-Z]:\\$'
} | ForEach-Object { $_.FriendlyName.Substring(0,1) }
"""


def manifest(kind):
    version = TARGETS[kind][0]
    m = json.loads((ROOT / "patches" / (kind + ".json")).read_text(encoding="utf-8"))
    records = json.loads((fw.HERE / "data/vendor-file-checks.json").read_text(encoding="utf-8"))[kind]
    stock, tested = records["previous stock Key"], records["previous tested Key"]
    name = f"{stock['pid']}_V{version.replace('.', '')}_Key.ufw"
    if (m["id"], m["component"], m["base_version"], m["source_name"], m["size"],
        m["source_sha256"], m["result_sha256"]) != (
            kind, kind, version, name, stock["size"], stock["sha256"], tested["sha256"]):
        raise ValueError("The stable firmware manifest is inconsistent.")
    return m


def library():
    return HOME / "Originals"


def bundled():
    return (Path(sys.executable).parent if getattr(sys, "frozen", False) else fw.HERE) / "Firmware"


def included_build(kind):
    m = manifest(kind)
    build = Build(kind, bundled() / m["source_name"], bundled() / (kind + "-native-4k.ufw"))
    if not build.patched.exists():
        return None
    build.verify()
    return build


def find_original(kind, packages):
    m = manifest(kind)
    sibling = (Path(sys.executable).parent.parent if getattr(sys, "frozen", False)
               else ROOT.parents[1] / "artifacts")
    for folder in (bundled(), library(), packages, sibling / "PandaPro8K-Rollback/previous-verified"):
        path = folder / m["source_name"]
        try:
            if path.is_file() and path.stat().st_size == m["size"] and fw.sha(path.read_bytes()) == m["source_sha256"]:
                return path
        except OSError:
            continue
    return None


def read_exact(path, m, key):
    with path.open("rb") as f:
        data = f.read(m["size"] + 1)
    if len(data) != m["size"] or fw.sha(data) != m[key]:
        raise ValueError("File mismatch. Use the original " + m["source_name"] + " from Connect 1.16.7.")
    return data


@dataclass(frozen=True)
class Build:
    kind: str
    original: Path
    patched: Path

    def verify(self):
        m = manifest(self.kind)
        read_exact(self.original, m, "source_sha256")
        read_exact(self.patched, m, "result_sha256")


def prepare(kind, source, parent=None):
    m = manifest(kind)
    stock = read_exact(source, m, "source_sha256")
    result = fw.transform(stock, m)
    if fw.transform(result, m, reverse=True) != stock:
        raise ValueError("The reverse check failed.")
    parent = (parent or HOME / "Builds").resolve()
    if any(p.name.lower() == "dfu" for p in (parent, *parent.parents)):
        raise ValueError("Save outside the GameSir DFU directory.")
    parent.mkdir(exist_ok=True, parents=True)
    folder = Path(tempfile.mkdtemp(prefix=kind+"-"+m["base_version"]+"-", dir=parent))
    build = Build(kind, folder / m["source_name"], folder / (kind + "-native-4k.ufw"))
    for file, data in ((build.original, stock), (build.patched, result)):
        with file.open("xb") as f:
            f.write(data)
    build.verify()
    (folder / "SHA256SUMS.txt").write_text(
        f"{m['source_sha256']}  {build.original.name}\n{m['result_sha256']}  {build.patched.name}\n",
        encoding="ascii")
    return build


@dataclass(frozen=True)
class Check:
    build: Build
    drive: str
    source: str
    identity: str
    runtime: Path
    checked: float

    @property
    def target(self):
        return TARGETS[self.build.kind][0]

    @property
    def tested(self):
        return self.source in TARGETS[self.build.kind]

    def validate(self):
        if time.monotonic() - self.checked > 120:
            raise ValueError("Check expired. Run Check device again.")
        if not re.fullmatch("[a-f0-9]{64}", self.identity):
            raise ValueError("Missing recovery identity.")
        if not re.fullmatch(self.target[0]+r"\.[0-9]\.[0-9]", self.source) or self.source < self.target:
            raise ValueError("Incompatible firmware version.")


def drive_letter():
    ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    value = subprocess.check_output([str(ps), "-NoProfile", "-NonInteractive", "-Command", RECOVERY],
                                    creationflags=subprocess.CREATE_NO_WINDOW, text=True, timeout=25).strip()
    if value == "CONNECT":
        raise ValueError("Close GameSir Connect completely before recovery.")
    if not re.fullmatch("[D-Z]", value):
        raise ValueError("No unique BR27 recovery drive. Follow the connection steps above, then check again.")
    return value


def runtime():
    directory = fw.find_folder().parents[2]
    exe = directory / "GameSir Connect.exe"
    dll = directory / "resources/dfu/jl_firmware_upgrade_x86.dll"
    if not exe.is_file() or not dll.is_file() or fw.sha(dll.read_bytes()) != UPDATER:
        raise ValueError("Install GameSir Connect with the tested updater DLL (tested on 1.17.12).")
    if not HELPER.is_file():
        raise ValueError("Recovery helper missing. Reinstall Studio.")
    return exe


def arguments(build, exe, drive, approved=None):
    if not re.fullmatch("[D-Z]", drive):
        raise ValueError("Invalid drive.")
    args = [str(exe), str(HELPER), build.kind, drive, str(build.patched), str(build.original)]
    if approved is None:
        return args + ["--inspect"]
    approved.validate()
    if (build, exe, drive) != (approved.build, approved.runtime, approved.drive):
        raise ValueError("Device or files changed. Check again.")
    if approved.source != approved.target:
        args.extend(["--rollback-from", approved.source])
    return args + ["--expect-device", approved.identity, "--write"]


def parse_check(text, build, exe, drive):
    lines = [s.removeprefix("PANDA_CHECK ") for s in text.splitlines() if s.startswith("PANDA_CHECK ")]
    if len(lines) != 1 or "Preflight complete. No firmware was written." not in text:
        raise ValueError("Incomplete device check. Installation blocked.")
    data = json.loads(lines[0])
    version = TARGETS[build.kind][0]
    pid = "GS_G7_Pro_CE_" + fw.TARGETS[build.kind][0]
    if data["target"] != pid or data["version"] != version[0] + "." + version[2] + version[4]:
        raise ValueError("Wrong device or destination version.")
    if not re.fullmatch(r"[12]\.[0-9]{2}", data["installed"]):
        raise ValueError("Unrecognized installed version.")
    check = Check(build, drive, ".".join(data["installed"].replace(".", "")), data["identity"], exe, time.monotonic())
    check.validate()
    return check


def run(build, approved=None):
    build.verify()
    exe = runtime()
    drive = drive_letter()
    args = arguments(build, exe, drive, approved)
    logs = HOME / "Logs"
    logs.mkdir(exist_ok=True, parents=True)
    name = datetime.now().strftime("%Y%m%d-%H%M%S-%f") + "-" + build.kind
    path = logs / (name + ("-write.txt" if approved else "-check.txt"))
    env = dict(os.environ, ELECTRON_RUN_AS_NODE="1")
    env.pop("NODE_OPTIONS", None)
    env.pop("NODE_PATH", None)
    # The child owns the log handle. No pipes or deadlines during a firmware write.
    with path.open("xb") as log:
        proc = subprocess.run(args, cwd=exe.parent, env=env, stdout=log, stderr=subprocess.STDOUT,
                              creationflags=subprocess.CREATE_NO_WINDOW)
    text = path.read_text(encoding="utf-8", errors="replace")
    if proc.returncode or (approved and "GameSir reported success." not in text):
        error = next((s for s in text.splitlines() if s.strip() and not s.startswith(("Verified ", "EXPERIMENTAL "))), "")
        raise ValueError((error or "Updater failed. Check the log before retrying.")[:150])
    return None if approved else parse_check(text, build, exe, drive)
