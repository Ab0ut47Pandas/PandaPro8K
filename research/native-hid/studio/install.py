"""Handle tested firmware and individually pinned experimental images."""
from dataclasses import dataclass, replace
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
import firmware_search

ROOT = fw.HERE if getattr(sys, "frozen", False) else fw.HERE.parent
HELPER = ROOT / "tools/flash_firmware.js"
HOME = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "PandaPro8K/Studio"
UPDATER = "7e2ac7c2bed6266a391c830699763706d4d5628ce1676cfc31dd763b8d3c7e78"
TARGETS = {"controller": ("2.2.9", "2.4.2"), "receiver": ("1.3.5", "1.4.2")}
# Stock Key packages from Connect 1.17.7. Never infer trust from a filename.
ARCHIVED = {
    "controller": ("2.3.9", 2185792, "aff23b623e02cd02fc510c7432a5fd0f27d071bd1eb991f9a4ae310f3e9c66f4"),
    "receiver": ("1.3.9", 1851584, "f446ab4f1c77dd7d264eaa1e4a7ee52e0aacd49928d0354a21922ee13e43796f"),
}
QUEUE3_HASH = "952bcd8c01976f17f67a0ed92cdd236b547f020a5391601b18b4626b17f67d30"
CANDIDATE_HASH = {
    "controller": "26e68401108aab40a32f3c4d50f94906c207a55a24e98b4cfce33db44a2973ce",
    "receiver": "4056b0e64fce498558564fb0257999f611f5b7a891e1469cccf394003b0caf2e",
}
RECOVERY = r"""
$ErrorActionPreference = 'Stop'
if (Get-Process -Name 'GameSir Connect' -ErrorAction SilentlyContinue) { 'CONNECT'; exit }
Get-PnpDevice -PresentOnly | Where-Object {
  $_.InstanceId -like 'SWD\WPDBUSENUM\_??_USBSTOR#DISK&VEN_BR27&PROD_UBOOT1.00&REV_1.00#*' -and
  $_.FriendlyName -match '^[D-Z]:\\$'
} | ForEach-Object { $_.FriendlyName.Substring(0,1) }
"""


def original_name(kind, version):
    if not re.fullmatch(r"[0-9]\.[0-9]\.[0-9]", version):
        raise ValueError("Unrecognized firmware version.")
    return "GS_G7_Pro_CE_" + fw.TARGETS[kind][0] + "_V" + version.replace(".", "") + "_Key.ufw"


def restore_versions(kind):
    older, current = TARGETS[kind]
    return older, ARCHIVED[kind][0], current


class MissingOriginal(ValueError):
    """No matching package was found. A damaged existing backup is a separate error."""


def manifest(kind, candidate=False, *, queue3=False):
    if queue3 and (kind != "receiver" or not candidate):
        raise ValueError("Queue3 is only available for the experimental receiver.")
    version = TARGETS[kind][int(candidate)]
    records = json.loads((fw.HERE / "data/vendor-file-checks.json").read_text(encoding="utf-8"))[kind]
    if candidate:
        code, release, size, _, _, source = fw.TARGETS[kind]
        pid = "GS_G7_Pro_CE_" + code
        stock, image = records["stock Key"], records["queue3 Key" if queue3 else "untested Key"]
        expected = QUEUE3_HASH if queue3 else CANDIDATE_HASH[kind]
        if (release != version or stock["sha256"] != source or image["sha256"] != expected
                or any(not r["parsed"] or r["size"] != size or r["pid"] != pid
                       or r["version"].replace(".", "") != version.replace(".", "") for r in (stock, image))):
            raise ValueError("Inconsistent experimental firmware catalog.")
        stem = pid + "_V" + version.replace(".", "") + "_Key"
        return dict(base_version=version, size=size, source_name=stem+".ufw", source_sha256=source,
                    result_name=stem+"-native-4k"+("-queue3" if queue3 else "")+"-UNTESTED.ufw",
                    result_sha256=expected)
    m = json.loads((ROOT / "patches" / (kind + ".json")).read_text(encoding="utf-8"))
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


def included_build(kind, candidate=False, *, queue3=False, folder=None):
    m = manifest(kind, candidate, queue3=queue3)
    if folder is None:
        folder = bundled() / "UNTESTED" if candidate else bundled()
    build = Build(kind, folder / m["source_name"], folder / m.get("result_name", kind + "-native-4k.ufw"),
                  candidate, queue3)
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
        raise ValueError("File mismatch. Expected " + (m["source_name"] if key == "source_sha256"
                         else m.get("result_name", "the tested patched image")) + ".")
    return data


@dataclass(frozen=True)
class Build:
    kind: str
    original: Path
    patched: Path
    candidate: bool = False
    queue3: bool = False
    stock: bool = False
    archived: bool = False

    @property
    def version(self):
        if self.archived:
            return ARCHIVED[self.kind][0]
        return TARGETS[self.kind][int(self.candidate)]

    def record(self):
        if self.archived:
            if self.candidate or self.queue3 or not self.stock or self.original != self.patched:
                raise ValueError("Only the original archived GameSir package can be restored.")
            version, size, digest = ARCHIVED[self.kind]
            return dict(source_name=original_name(self.kind, version), size=size, source_sha256=digest)
        return manifest(self.kind, self.candidate, queue3=self.queue3)

    @property
    def variant(self):
        return "GameSir original" if self.stock else "Queue3" if self.queue3 else "Native HID"

    @property
    def digest(self):
        m = self.record()
        return m["source_sha256" if self.stock else "result_sha256"]

    def verify(self):
        m = self.record()
        read_exact(self.original, m, "source_sha256")
        if self.stock:
            if self.queue3 or self.original != self.patched:
                raise ValueError("Restore requires the original GameSir Key file only.")
        else:
            read_exact(self.patched, m, "result_sha256")


def backup_dir(kind, version):
    if kind not in TARGETS or version not in restore_versions(kind):
        raise ValueError(f"No verified GameSir original for {kind} {version}. Write blocked.")
    return HOME / "Backups" / kind / version


def backup_choices(kind, version):
    """Only catalog paths can be restored. Never trust metadata in a backup folder."""
    folder = backup_dir(kind, version)
    if version == ARCHIVED[kind][0]:
        original = folder / original_name(kind, version)
        yield Build(kind, original, original, stock=True, archived=True)
        return
    current = version == TARGETS[kind][1]
    m = manifest(kind, current)
    original = folder / m["source_name"]
    yield Build(kind, original, original, current, stock=True)
    yield Build(kind, original, folder / m.get("result_name", kind + "-native-4k.ufw"), current)
    if kind == "receiver" and current:
        q = manifest(kind, True, queue3=True)
        yield Build(kind, original, folder / q["result_name"], True, queue3=True)


def saved_packages(kind, version):
    result = []
    for build in backup_choices(kind, version):
        if build.patched.exists():
            build.verify()
            result.append(build)
    return tuple(result)


def backup_packages(kind, version, builds=(), extra=None, *, recovery=None):
    """Preserve the original and available known variants, never a guessed flash readback."""
    folder = backup_dir(kind, version)
    roots = [bundled(), bundled() / "UNTESTED", library(), fw.find_folder()]
    if extra:
        roots.insert(0, Path(extra))
    sources = [p for b in builds if b.kind == kind and b.version == version
               for p in (b.original, b.patched)]
    for saved in backup_choices(kind, version):
        dst = saved.patched
        if dst.exists():
            saved.verify()
            continue
        m = saved.record()
        paths = sources + [root / dst.name for root in roots]
        def candidates():
            yield from paths
            if saved.stock and recovery is not None:
                yield from firmware_search.matching_files(dst.name, recovery, (b.original.parent for b in builds))
        for src in candidates():
            try:
                info = src.lstat()
                if info.st_size != m["size"] or not firmware_search.usable(info):
                    continue
                with src.open("rb") as f:
                    data = f.read(m["size"] + 1)
            except OSError:
                continue
            if len(data) != m["size"] or fw.sha(data) != saved.digest:
                continue
            folder.mkdir(parents=True, exist_ok=True)
            with dst.open("xb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            saved.verify()
            break
        else:
            if saved.stock:
                raise MissingOriginal(f"Missing verified {dst.name}. Use Backup & restore to locate it before writing.")
    return saved_packages(kind, version)


def preserve_unverified(kind, version, recovery, extra):
    """Keep a local copy for later review. Never feed these bytes to the updater."""
    filename = original_name(kind, version)
    for path in firmware_search.matching_files(filename, recovery, extra):
        try:
            info = path.lstat()
            if not firmware_search.usable(info) or not 1024**2 <= info.st_size <= 4 * 1024**2:
                continue
            with path.open("rb") as f:
                data = f.read(info.st_size + 1)
            if len(data) != info.st_size:
                continue
        except OSError:
            continue
        digest = fw.sha(data)
        folder = HOME / "Backups" / "Unverified" / kind / version / digest
        folder.mkdir(parents=True, exist_ok=True)
        copy = folder / (filename + ".unverified")
        if not copy.exists():
            with copy.open("xb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
        if copy.stat().st_size != len(data) or fw.sha(copy.read_bytes()) != digest:
            raise ValueError("Unverified package copy is damaged. Check your backups before continuing.")
        return digest
    return None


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
    backups: tuple[Build, ...] = ()
    unverified_sha256: str | None = None
    missing_original: bool = False

    @property
    def target(self):
        return self.build.version

    @property
    def source_saved(self):
        return any(b.stock and b.kind == self.build.kind and b.version == self.source for b in self.backups)

    @property
    def tested(self):
        return not self.build.stock and not self.build.candidate and self.source in TARGETS[self.build.kind]

    @property
    def untested_upgrade(self):
        # The updater returns three decimal digits. Only Standard accepts an
        # untested starting version, never a downgrade or a blank version.
        return (self.build.candidate and not self.build.stock and not self.build.queue3
                and self.source not in TARGETS[self.build.kind]
                and re.fullmatch(r"[0-9]\.[0-9]\.[0-9]", self.source) is not None
                and "0.0.0" < self.source < self.target)

    def protect(self):
        self.validate()
        kind = self.build.kind
        unverified = None
        if self.source in restore_versions(kind):
            try:
                saved = backup_packages(kind, self.source, (self.build,), recovery=self.drive)
            except MissingOriginal:
                if not self.untested_upgrade:
                    raise
                saved = ()
        else:
            if not self.untested_upgrade:
                raise ValueError("No verified original for this restore. Write blocked.")
            saved = ()
            unverified = preserve_unverified(kind, self.source, self.drive,
                                            (self.build.original.parent, bundled(), library(), fw.find_folder()))
        missing = not saved
        if self.target != self.source:
            saved += backup_packages(kind, self.target, (self.build,))
        check = replace(self, backups=saved, missing_original=missing, unverified_sha256=unverified)
        check.verify_backups()
        check.validate()
        return check

    def verify_backups(self):
        required = {self.target}
        if not self.missing_original or not self.untested_upgrade:
            required.add(self.source)
        if (any(next(backup_choices(self.build.kind, v)) not in self.backups for v in required)
                or not any(b.digest == self.build.digest for b in self.backups)):
            raise ValueError("Missing backup for the starting firmware or destination. Check the device again.")
        if self.unverified_sha256:
            name = original_name(self.build.kind, self.source) + ".unverified"
            file = HOME / "Backups" / "Unverified" / self.build.kind / self.source / self.unverified_sha256 / name
            if file.stat().st_size > 4 * 1024**2 or fw.sha(file.read_bytes()) != self.unverified_sha256:
                raise ValueError("Unverified package copy changed. Check the device again.")
        for saved in self.backups:
            saved.verify()

    def validate(self):
        if self.build.archived:
            self.build.record()
        if self.build.queue3 and (self.build.kind != "receiver" or not self.build.candidate or self.source != "1.4.2"):
            raise ValueError("Queue3 requires receiver 1.4.2.")
        if time.monotonic() - self.checked > 120:
            raise ValueError("Check expired. Run Check device again.")
        if not re.fullmatch("[a-f0-9]{64}", self.identity):
            raise ValueError("Missing recovery identity.")
        if self.build.candidate or self.build.stock:
            if self.source not in TARGETS[self.build.kind] and not self.untested_upgrade:
                raise ValueError(f"Cannot install this image over {self.source}. Check the version and selected firmware.")
        elif not re.fullmatch(self.target[0]+r"\.[0-9]\.[0-9]", self.source) or self.source < self.target:
            raise ValueError("Incompatible firmware version.")


def _windows_state(script):
    ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    try:
        value = subprocess.check_output([str(ps), "-NoProfile", "-NonInteractive", "-Command", script],
                                        creationflags=subprocess.CREATE_NO_WINDOW, text=True, timeout=25).strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError("Windows could not check USB devices. Check Device Manager before continuing.") from exc
    if value == "CONNECT":
        raise ValueError("Exit GameSir Connect from the system tray, then try the check again.")
    return value


def check_setup(build):
    """Check prerequisites before asking the user to enter recovery. No updater calls."""
    build.verify()
    runtime()
    value = _windows_state(r"""
$ErrorActionPreference = 'Stop'
if (Get-Process -Name 'GameSir Connect' -ErrorAction SilentlyContinue) { 'CONNECT'; exit }
$normal = @(Get-PnpDevice -PresentOnly | Where-Object {
    $_.InstanceId -match '^USB\\VID_3537&PID_(0575|10C5|10C6|10B8)\\'
})
if ($normal.Count) { 'CONNECTED' } else { 'READY' }
""")
    if value != "READY":
        raise ValueError("Unplug the USB cable and wireless receiver. Wait for Windows to disconnect them and check again.")


def drive_letter():
    value = _windows_state(RECOVERY)
    if not re.fullmatch("[D-Z]", value):
        raise ValueError("Windows must show exactly one BR27 recovery drive. Check the connection and cancel any format prompt.")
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
    if build.stock:
        if build.queue3 or build.original != build.patched:
            raise ValueError("Invalid original firmware selection.")
        args.append("--stock")
    if build.archived:
        build.record()
        args.append("--archived")
    if build.candidate:
        args.append("--candidate")
    if build.queue3:
        if build.kind != "receiver" or not build.candidate:
            raise ValueError("Invalid Queue3 component.")
        args.append("--queue3")
    if approved is None:
        return args + ["--inspect"]
    approved.validate()
    if (build, exe, drive) != (approved.build, approved.runtime, approved.drive):
        raise ValueError("Device or files changed. Check again.")
    if build.candidate or build.stock:
        args.extend(["--from-version", approved.source])
        if approved.untested_upgrade:
            args.append("--allow-untested")
    elif approved.source != approved.target:
        args.extend(["--rollback-from", approved.source])
    return args + ["--expect-device", approved.identity, "--write"]


def parse_check(text, build, exe, drive):
    lines = [s.removeprefix("PANDA_CHECK ") for s in text.splitlines() if s.startswith("PANDA_CHECK ")]
    if len(lines) != 1 or "Preflight complete. No firmware was written." not in text:
        raise ValueError("Incomplete device check. Installation blocked.")
    data = json.loads(lines[0])
    if data.get("stock") is not build.stock or data.get("image") != build.digest:
        raise ValueError("Device check returned a different firmware image.")
    version = build.version
    pid = "GS_G7_Pro_CE_" + fw.TARGETS[build.kind][0]
    if data["target"] != pid or data["version"] != version[0] + "." + version[2] + version[4]:
        raise ValueError("Wrong device or destination version.")
    if not isinstance(data.get("installed"), str) or not re.fullmatch(r"[0-9]\.[0-9]{2}", data["installed"]):
        raise ValueError("Unrecognized installed version.")
    check = Check(build, drive, ".".join(data["installed"].replace(".", "")), data["identity"], exe, time.monotonic())
    check.validate()
    return check


def run(build, approved=None):
    build.verify()
    if approved:
        approved.validate()
        approved.verify_backups()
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
    if approved:
        return None
    check = parse_check(text, build, exe, drive).protect()
    record = dict(component=build.kind, reported_version=check.source, destination=check.target,
                  selected_sha256=build.digest, device_readback=False,
                  untested_upgrade=check.untested_upgrade,
                  source_original_saved=check.source_saved, unverified_copy_sha256=check.unverified_sha256,
                  packages=[dict(version=b.version, variant=b.variant, file=b.patched.name,
                                 sha256=b.digest) for b in check.backups])
    with (logs / (name + "-backup.json")).open("x", encoding="utf-8") as f:
        json.dump(record, f, indent=2)
    return check
