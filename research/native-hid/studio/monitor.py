"""Session-aware native HID display and timed report counts."""
from datetime import datetime
import re

KNOWN = {0x229: ("USB cable", "2.2.9"), 0x242: ("USB cable", "2.4.2"),
         0x135: ("Wireless receiver", "1.3.5"), 0x142: ("Wireless receiver", "1.4.2")}
EXTRAS = ("L4", "R4", "L5", "R5")
SECONDS = 10
HEADERS = ("Time", "Connection", "Revision", "Seconds", "Reports/s", "Stick changes/s",
           "Extras pressed", "Invalid", "USB speed", "Input endpoint interval (ms)")
UNKNOWN = ("Unknown", "Unknown")


def usb_details(query, revision):
    """Report only the native input pipe on the current device. Never infer speed from bcdUSB."""
    try:
        data = query("10b8")
        d = bytes.fromhex(data["device_descriptor"])
        if (len(d) != 18 or d[:2] != b"\x12\x01" or d[8:12] != b"\x37\x35\xb8\x10"
                or data["vid_pid"] != "3537:10b8" or int.from_bytes(d[12:14], "little") != revision):
            return UNKNOWN
        speed = {1: "Full", 2: "High"}.get(data["usb_speed_code"])
        if not speed or data["usb_speed"] != speed.lower():
            return UNKNOWN
        # Ignore the separate control interface at 0x84 and inactive/ambiguous pipes.
        endpoints = [e for e in data["configuration"] if e["type"] == 5 and
                     e["interface"] == 0 and e["address"] == "0x82" and e["transfer_type"] == 3]
        pipes = [p for p in data["open_pipes"] if p["address"] == "0x82" and p["type"] == 3]
        if len(endpoints) != 1 or len(pipes) != 1 or endpoints[0]["raw"] != pipes[0]["raw"]:
            return speed, "Unknown"
        interval = endpoints[0]["bInterval"]
        if speed == "High" and 1 <= interval <= 16:
            return speed, f"{0.125 * 2 ** (interval - 1):g}"
        if speed == "Full" and interval == 1:
            return speed, "1"
        return speed, "Unknown"
    except (KeyError, OSError, RuntimeError, TypeError, ValueError):
        return UNKNOWN


def same_session(first, current):
    if not current["connected"] or current["session"] != first["session"] or current["device"] != first["device"]:
        raise ValueError("Connection changed. Start the test again.")


class TimedTest:
    """Give the user time to pick up the pad, then exclude one second of starting motion."""
    def __init__(self, state):
        self.initial = state
        self.moving = self.baseline = None

    def update(self, state):
        same_session(self.initial, state)
        now = state["sample_time"]
        if self.moving is None:
            if now - self.initial["sample_time"] > 60:
                raise ValueError("No motion detected in 60 seconds. Start again when ready.")
            if (state["change_count"] == self.initial["change_count"]
                    or max(abs(x) for x in state["axes"]) < 12000):
                return 0, None, "Ready. Circle both sticks to begin the test."
            self.moving = now
        if self.baseline is None:
            if now - self.moving < 1:
                return 0, None, "Keep circling both sticks. Timing starts in one second."
            self.baseline = state
        elapsed, row = progress(self.baseline, state)
        return elapsed, row, f"{max(0, SECONDS - elapsed):.1f} s left     Keep circling both sticks and press the four extra buttons."


def transport(state):
    revision = (state["device"] or {}).get("revision")
    return KNOWN.get(revision, ("Unknown link", f"0x{revision:04X}" if revision else "Unknown"))


def waiting(paths, status):
    ids = {m[1] for p in paths if (m := re.search(r"vid_3537&pid_([0-9a-f]{4})", p.lower()))}
    if "10b8" in ids:
        if "Multiple" in status:
            return "Multiple devices", "Connect one controller at a time to test a single input stream."
        return "Native HID detected", "Waiting for reports. Open Steam if input stays blank."
    if "10c5" in ids or "10c6" in ids:
        label = "USB cable" if "10c5" in ids else "Receiver"
        return label + "  /  XInput", "Press GameSir logo + A until the logo turns yellow, then open Steam."
    if "0575" in ids:
        return "Receiver idle", "Press the GameSir logo to wake the controller."
    return "Disconnected", "Connect by USB or insert the receiver and wake the controller."


def progress(first, current):
    same_session(first, current)
    elapsed = current["sample_time"] - first["sample_time"]
    if elapsed < SECONDS:
        return elapsed, None
    if elapsed > SECONDS + 0.75:
        raise ValueError("The test was interrupted. Start again.")
    reports = current["total_reports"] - first["total_reports"]
    changes = current["change_count"] - first["change_count"]
    extras = [k for k in EXTRAS if current["presses"][k] > first["presses"][k]]
    invalid = current["unrecognized_reports"] - first["unrecognized_reports"]
    return elapsed, (datetime.now().strftime("%H:%M:%S"), *transport(current), f"{elapsed:.3f}",
                     f"{reports / elapsed:.1f}", f"{changes / elapsed:.1f}", " ".join(extras) or "None", str(invalid))
