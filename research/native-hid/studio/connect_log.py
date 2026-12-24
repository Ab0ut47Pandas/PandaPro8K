"""Reconstruct historical G7 update attempts from local Connect logs only."""
from datetime import datetime
import json
import os
from pathlib import Path
import re

STAMP = re.compile(r"^\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)(?:\.\d{1,6})?\] ")
PACKAGE = re.compile(r"GS_G7_Pro_CE_(DV|DG)_V(\d{3})_(No_Key|Key)\.ufw")
CHIP = {"DV": "controller", "DG": "receiver"}
WORKER = "UDisk Worker: "
LOAD = "JL_loadFirmware success "
QUERY = "JL_queryDevicePidVid ret:"
BEGIN = "JL_upgrade IN "
DONE = "JL_queryUpgrade OUT ret="
READ = "[Recv] ReadFirmwareVersionAck "


def fields(raw):
    try:
        obj = json.loads(raw)
        return obj if isinstance(obj, dict) else {}
    except (ValueError, RecursionError):
        return {}


def reported_version(payload, kind):
    """The wired response has no receiver version. Both use UTF-16LE digits."""
    if len(payload) > 192 or not re.fullmatch(r"[\da-fA-F,]+", payload, re.ASCII):
        return None
    try:
        packet = bytes(int(x, 16) for x in payload.rstrip(",").split(","))
    except ValueError:
        return None
    if len(packet) != 64 or packet[:4] != b"\x10\x00\x30\x00":
        return None
    if kind == "receiver" and not re.fullmatch(rb"(?:[0-9]\x00){3}", packet[4:10]):
        return None
    start = 4 if kind == "controller" else 12
    digits = packet[start:start+6]
    if re.fullmatch(rb"(?:[0-9]\x00){3}", digits):
        return ".".join(digits[::2].decode("ascii"))
    return None


def parse(lines):
    """Follow one worker at a time. Discard uncertain cross-run associations."""
    result = {}
    pending = None
    reconnect = None
    for line in lines:
        stamp = STAMP.match(line)
        if not stamp:
            continue
        try:
            now = datetime.fromisoformat(stamp[1])
        except ValueError:
            continue
        if pending and not 0 <= (now - pending["since"]).total_seconds() <= 180:
            pending = None
        if WORKER in line:
            event = line.split(WORKER, 1)[1].strip()
            if event == "upgrade start" or event.startswith(("upgrade stopped", "upgrade error:", "JL_loadFirmware failed")):
                pending = None
            elif event.startswith(LOAD):
                pending = None
                info = fields(event[len(LOAD):])
                name = re.split(r"[/\\]", str(info.get("path", "")))[-1]
                m = PACKAGE.fullmatch(name)
                if not m:
                    continue
                kind, pid = CHIP[m[1]], "GS_G7_Pro_CE_" + m[1]
                version = ".".join(m[2])
                row = dict(time=stamp[1], version=version, variant=m[3], status="loaded")
                result[kind] = row
                if info.get("pid") == pid and info.get("vid") == m[2][0] + "." + m[2][1:]:
                    pending = dict(kind=kind, pid=pid, row=row, since=now, stage="loaded")
                else:
                    row["status"] = "conflict"
            elif pending and event.startswith(QUERY):
                if pending["stage"] == "loaded" and event == QUERY + "0":
                    pending["stage"] = "queried"
                else:
                    pending = None
            elif pending and event.startswith(BEGIN):
                target = fields(event[len(BEGIN):].partition(", DualBackupBurning:")[0])
                if (pending["stage"] != "queried" or target.get("pid") != pending["pid"]
                        or type(target.get("ret")) is not int or target["ret"] != 0):
                    pending["row"]["status"] = "conflict"
                    pending = None
                else:
                    pending["stage"] = "started"
                    pending["row"]["status"] = "started"
            elif pending and event.startswith(DONE):
                if pending["stage"] != "started":
                    pending = None
                elif event == DONE + "0":
                    pending["row"]["status"] = "completed"
                    pending.update(since=now, stage="completed")
                    reconnect = None
                else:
                    pending["row"]["status"] = "failed"
                    pending = None
            continue
        if not pending or pending["stage"] != "completed":
            continue
        if "proxy" in line and (" created:" in line or " destroy:" in line):
            m = re.search(r"\bproxyG7ProCE created: .*VID_3537&PID_(10C[56])\b", line, re.I)
            if reconnect is not None or not m:
                pending = None
            else:
                reconnect = m[1].upper()
            continue
        required = "10C5" if pending["kind"] == "controller" else "10C6"
        if reconnect != required or READ not in line:
            continue
        if (now - pending["since"]).total_seconds() > 60:
            pending = None
            continue
        version = reported_version(line.split(READ, 1)[1].strip(), pending["kind"])
        if version:
            row = pending["row"]
            row["readback"] = version
            row["status"] = "matched" if version == row["version"] else "conflict"
            pending = None
    return result


def history(log_dir=None):
    if log_dir is None:
        if not os.environ.get("APPDATA"):
            return {}
        log_dir = Path(os.environ["APPDATA"]) / "gamesir_connect/logs"
    result = {}
    # Never join a partially rotated attempt to an unrelated worker.
    for name in ("main.old.log", "main.log"):
        try:
            with (log_dir / name).open("rb") as f:
                f.seek(max(0, os.fstat(f.fileno()).st_size - 2_000_000))
                result.update(parse(f.read().decode("utf-8", "replace").splitlines()))
        except OSError:
            continue
    return result
