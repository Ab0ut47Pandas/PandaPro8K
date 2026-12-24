"""Offline tests. Set PANDA_PACKAGES to test a local copy of the four original files."""
import json
import os
from pathlib import Path
import shutil
import struct
import tempfile
import unittest
from unittest.mock import patch

import firmware as fw
import connect_log
import monitor


def sample(kind="receiver", variant="Key", readback=None):
    code, version = fw.TARGETS[kind][:2]
    pid = "GS_G7_Pro_CE_" + code
    version = version.replace(".", "")
    load = dict(pid=pid, vid=version[0] + "." + version[1:], path=f"C:\\private\\{pid}_V{version}_{variant}.ufw")
    begin = dict(ret=0, pid=pid)
    events = ["upgrade start", "JL_loadFirmware success " + json.dumps(load),
              "JL_queryDevicePidVid ret:0", "JL_upgrade IN " + json.dumps(begin) + ", DualBackupBurning: false",
              "JL_queryUpgrade OUT ret=0"]
    packet = bytearray(64)
    packet[0:4] = b"\x10\x00\x30\x00"
    packet[4:10] = "242".encode("utf-16-le")
    offset = 4 if kind == "controller" else 12
    packet[offset:offset+6] = (readback or version).encode("utf-16-le")
    port = "10C5" if kind == "controller" else "10C6"
    lines = ["UDisk Worker: " + e for e in events]
    lines.extend(["proxyG7ProCE created: VID_3537&PID_" + port + "&MI_00",
                  "[Recv] ReadFirmwareVersionAck " + ",".join(f"{b:x}" for b in packet)])
    return [f"[2026-12-24 06:50:0{i}.100] [info] {event}" for i, event in enumerate(lines)]


class LogChecks(unittest.TestCase):
    def test_both_variants(self):
        for kind in fw.TARGETS:
            for variant in ("Key", "No_Key"):
                r = connect_log.parse(sample(kind, variant))[kind]
                self.assertEqual(r["status"], "matched")
                self.assertEqual(r["variant"], variant)
                self.assertEqual(r["readback"], fw.TARGETS[kind][1])

    def test_missing_and_failed(self):
        lines = sample()
        for length, status in [(2, "loaded"), (4, "started"), (5, "completed"), (7, "matched")]:
            self.assertEqual(connect_log.parse(lines[:length])["receiver"]["status"], status)
        lines[4] = lines[4].replace("ret=0", "ret=-3")
        self.assertEqual(connect_log.parse(lines)["receiver"]["status"], "failed")
        self.assertEqual(connect_log.parse(sample(readback="135"))["receiver"]["status"], "conflict")

    def test_unrelated_session(self):
        for i, a, b in [(1, "1.42", "2.42"), (2, "ret:0", "ret:-3"), (3, "_DG", "_DV"),
                        (5, "10C6", "10C5"), (5, "G7ProCE", "Another"), (6, "06:50", "06:55"),
                        (6, "10,0,30,0", "0,0,30,0"), (6, "10,0,30,0", "aabb")]:
            lines = sample()
            lines[i] = lines[i].replace(a, b)
            self.assertNotEqual(connect_log.parse(lines)["receiver"]["status"], "matched")
        lines = sample()
        self.assertEqual(connect_log.parse(lines[:4] + [lines[0]] + lines[4:])["receiver"]["status"], "started")
        self.assertEqual(connect_log.parse(lines[:6] + lines[5:])["receiver"]["status"], "completed")

    def test_report_data(self):
        files = {k: {"No_Key": "Missing", "Key": "Verified"} for k in fw.TARGETS}
        logs = connect_log.parse(sample())
        report = fw.report("1.17.12", files, logs, [("01:33:42", "USB cable", "2.4.2", "10", "1000", "99",
                                                   "L5", "0", "High", "0.125")])
        self.assertIn("High | 0.125", report)
        self.assertIn("Success + readback", report)
        self.assertIn("USB cable | 2.4.2", report)
        for private in ("private", "2026-12-24", "VID_3537", "01:33:42", "UDisk Worker"):
            self.assertNotIn(private, report)


class FileChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name)
        self.folder = self.parent / "packages"
        self.folder.mkdir()

    def test_manifests(self):
        for kind in fw.TARGETS:
            m = fw.manifest(kind)
            v = json.loads((fw.HERE / "data" / (kind + "-validation.json")).read_text())
            self.assertFalse(v["hardware_tested"])
            self.assertEqual(v["source_file"], m["source_name"])
            for key in ["source_sha256", "result_sha256"]:
                self.assertEqual(v[key], m[key])
            end = 0
            total = 0
            for change in m["changes"]:
                delta = bytes.fromhex(change["xor"])
                self.assertTrue(delta and all(delta))
                self.assertGreaterEqual(change["offset"], end)
                end = change["offset"] + len(delta)
                total += len(delta)
            self.assertLessEqual(end, m["size"])
            self.assertEqual(total, m["changed_package_bytes"])

    def test_bad_source(self):
        m = fw.manifest("controller")
        self.assertEqual(fw.packages(self.folder)["controller"]["No_Key"], "Missing")
        f = self.folder / m["source_name"]
        f.write_bytes(b"x")
        self.assertEqual(fw.packages(self.folder)["controller"]["No_Key"], "Size mismatch")
        f.write_bytes(bytes(m["size"]))
        self.assertEqual(fw.packages(self.folder)["controller"]["No_Key"], "Hash mismatch")
        with self.assertRaises(ValueError):
            fw.export(self.folder, self.parent, ["controller"])
        self.assertEqual(list(self.parent.iterdir()), [self.folder])

    def test_unsafe_location_and_empty_selection(self):
        for location, chosen in [(self.folder, ["receiver"]), (self.parent / "dfu", ["controller"]),
                                 (self.parent, []), (self.parent, ["other"])]:
            with self.assertRaises(ValueError):
                fw.export(self.folder, location, chosen)

    def test_release(self):
        feed = f"version: {fw.CHECKED}\r\nsha512: {fw.INSTALLER}\r\n".encode()
        self.assertEqual(fw.release(feed), (fw.CHECKED, True))
        self.assertFalse(fw.release(feed.replace(b"1.17.12", b"1.17.13"))[1])
        self.assertFalse(fw.release(feed.replace(b"3j1B", b"3j2B"))[1])
        for invalid in [feed * 2, b"no feed", feed + b"x" * 33000]:
            with self.assertRaises(ValueError):
                fw.release(invalid)

    def test_history(self):
        self.assertEqual(fw.history(self.parent), {})
        (self.parent / "main.old.log").write_text("\n".join(sample()))
        (self.parent / "main.log").write_text("\n".join(sample("receiver", "No_Key")[:2]))
        self.assertEqual(fw.history(self.parent)["receiver"]["variant"], "No_Key")
        self.assertEqual(fw.history(self.parent)["receiver"]["status"], "loaded")

    def test_file_checks(self):
        catalog = json.loads((fw.HERE / "data/vendor-file-checks.json").read_text())
        digests = set()
        for kind, rows in catalog.items():
            code, version, size, no_key, candidate, key = fw.TARGETS[kind]
            for title, expected in (("stock Key", key), ("stock No_Key", no_key), ("experimental No_Key", candidate)):
                row = rows[title]
                self.assertEqual(row["sha256"], expected)
                self.assertEqual(row["size"], size)
                self.assertEqual(row["version"].replace(".", ""), version.replace(".", ""))
            for row in rows.values():
                self.assertTrue(row["parsed"])
                self.assertEqual(row["pid"], "GS_G7_Pro_CE_" + code)
                self.assertNotIn(row["sha256"], digests)
                digests.add(row["sha256"])
        self.assertEqual(len(digests), 13)
        self.assertNotIn("queue3 Key", catalog["controller"])
        q = catalog["receiver"]["queue3 Key"]
        self.assertEqual(q["sha256"], "952bcd8c01976f17f67a0ed92cdd236b547f020a5391601b18b4626b17f67d30")
        self.assertEqual((q["size"], q["version"], q["fileLoad"], q["metadata"], q["checksums"]),
                         (1481440, "1.42", 0, 0, 0))
        f = self.folder / "unknown.ufw"
        f.write_bytes(bytes(100))
        self.assertIsNone(fw.identify(f))

    @unittest.skipUnless(os.environ.get("PANDA_PACKAGES"), "requires local Connect packages")
    def test_real_files(self):
        originals = Path(os.environ["PANDA_PACKAGES"])
        for kind in fw.TARGETS:
            m = fw.manifest(kind)
            for name in (m["source_name"], m["source_name"].replace("_No_Key", "_Key")):
                shutil.copyfile(originals / name, self.folder / name)
        self.assertTrue(all(s == "Verified" for both in fw.packages(self.folder).values() for s in both.values()))
        before = {f.name: fw.sha(f.read_bytes()) for f in self.folder.iterdir()}
        with patch.object(fw, "transform", wraps=fw.transform) as transform:
            outputs = [fw.export(self.folder, self.parent, list(fw.TARGETS)) for _ in range(2)]
            self.assertEqual(transform.call_count, 8)
        self.assertNotEqual(*outputs)
        for output in outputs:
            receipt = json.loads((output / "checksums.json").read_text(encoding="utf-8"))
            self.assertEqual(len(receipt["copies"]), 4)
            self.assertFalse(list(output.glob("*.ufw")))
            for record in receipt["copies"]:
                self.assertEqual(fw.sha((output / record["file"]).read_bytes()), record["sha256"])
        self.assertEqual(before, {f.name: fw.sha(f.read_bytes()) for f in self.folder.iterdir()})
        for kind in fw.TARGETS:
            name = fw.manifest(kind)["source_name"]
            src = self.folder / name
            self.assertEqual(fw.identify(src)["variant"], "stock No_Key")
            shutil.copyfile(self.folder / name.replace("_No_Key", "_Key"), src)
            self.assertEqual(fw.identify(src)["variant"], "stock Key")
            with self.assertRaises(ValueError):
                fw.export(self.folder, self.parent, [kind])
            data = bytearray((originals / name).read_bytes())
            data[-1] ^= 1
            src.write_bytes(data)
            self.assertIsNone(fw.identify(src))
            with self.assertRaises(ValueError):
                fw.export(self.folder, self.parent, [kind])
        self.assertEqual(len(list(self.parent.iterdir())), 3)


class InputChecks(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "the Studio reader requires Windows")
    def test_axis_changes_exclude_buttons_hat_and_triggers(self):
        from live_test import Reader
        reader = Reader()
        packet = bytearray(37)
        packet[:3] = b"\x43\xa1\xc8"
        reader.ingest(bytes(packet), 0)
        for mask in range(16):
            for hat in range(9):
                packet[5] = hat | ((mask & 3) << 6)
                packet[6] = mask >> 2
                packet[15:17] = bytes([0, 255] if hat % 2 else [255, 0])
                reader.ingest(bytes(packet), reader.total / 4000)
                self.assertEqual(reader.triggers, list(packet[15:17]))
                expected = {name for i, name in enumerate(monitor.EXTRAS) if mask & (1 << i)}
                self.assertEqual(reader.buttons.intersection(monitor.EXTRAS), expected)
        self.assertEqual(reader.change_count, 0)
        count = 0
        for axis in range(4):
            for value in (-32768, -1, 1, 32767, 0):
                axes = [0] * 4
                axes[axis] = value
                struct.pack_into(">hhhh", packet, 7, *axes)
                for _ in range(2):
                    reader.ingest(bytes(packet), reader.total / 4000)
                count += 1
                self.assertEqual(tuple(reader.axes), tuple(axes))
                self.assertEqual(reader.change_count, count)

    @unittest.skipUnless(os.name == "nt" and os.environ.get("PANDA_REFERENCE_CAPTURES"),
                         "requires the October native HID captures")
    def test_release_capture_replay(self):
        """Accept public or private filenames, require a recorded hash and every second's count."""
        from live_test import Reader
        evidence = fw.HERE.parent / "evidence"
        index = json.loads((evidence / "capture-index.json").read_text(encoding="utf-8"))
        self.assertEqual(index["tag"], "native-hid-research-2026-10-21")
        records = [r for r in index["captures"] if "-native-" in r["file"]]
        self.assertEqual(len(records), 7)
        expected = {r[key]: r for r in records for key in ("published_sha256", "original_private_file_sha256")}
        sizes = {r["published_bytes"] for r in records}
        replayed = set()
        for file in Path(os.environ["PANDA_REFERENCE_CAPTURES"]).glob("*.json"):
            if not min(sizes) <= file.stat().st_size <= max(sizes) * 2:
                continue
            raw = file.read_bytes()
            record = expected.get(fw.sha(raw))
            if not record or record["file"] in replayed:
                continue
            with self.subTest(capture=record["file"]):
                reader = Reader()
                bins = {}
                for ns, data in json.loads(raw)["reports"]:
                    before = reader.change_count
                    reader.ingest(bytes.fromhex(data), ns / 1e9)
                    if reader.change_count > before:
                        sec = str(ns // 1_000_000_000)
                        bins[sec] = bins.get(sec, 0) + 1
                summary = json.loads((evidence / record["summary"]).read_text(encoding="utf-8"))
                self.assertEqual(reader.total, record["reports"])
                self.assertEqual(reader.invalid, 0)
                self.assertEqual(bins, summary["changed_states_per_1s_bin"])
                replayed.add(record["file"])
        self.assertEqual(replayed, {r["file"] for r in records})

    def test_modes(self):
        for pid, title in [("0575", "Receiver idle"), ("10C5", "USB cable"), ("10c6", "Receiver"),
                           ("10b8", "Native HID"), ("0000", "Disconnected")]:
            self.assertIn(title, monitor.waiting(["VID_3537&PID_" + pid], "")[0])
        self.assertEqual(monitor.transport({"device": {"revision": 0x242}}), ("USB cable", "2.4.2"))
        self.assertEqual(monitor.transport({"device": {"revision": 0x142}}), ("Wireless receiver", "1.4.2"))
        self.assertEqual(monitor.transport({"device": {"revision": 0x333}})[0], "Unknown link")

    def test_counts_and_disconnect(self):
        start = dict(session=1, connected=True, device={"revision": 0x142}, sample_time=2.0,
                     total_reports=302, change_count=50, presses=dict.fromkeys(monitor.EXTRAS, 0),
                     unrecognized_reports=2)
        end = dict(start, sample_time=12.0, total_reports=10302, change_count=1050,
                   presses=dict(start["presses"], L4=2))
        self.assertEqual(monitor.progress(start, end)[1][4:], ("1000.0", "100.0", "L4", "0"))
        self.assertIsNone(monitor.progress(start, start)[1])
        for change in [dict(session=2), dict(connected=False), dict(device={"revision": 0x242}), dict(sample_time=25)]:
            with self.assertRaises(ValueError):
                monitor.progress(start, dict(end, **change))

    def test_motion_start(self):
        start = dict(session=1, connected=True, device={"revision": 0x142}, sample_time=2.0,
                     total_reports=302, change_count=50, presses=dict.fromkeys(monitor.EXTRAS, 0),
                     unrecognized_reports=2, axes=[13000, 0, 0, 0])
        run = monitor.TimedTest(start)
        self.assertIn("Ready", run.update(start)[2])
        noise = dict(start, sample_time=2.2, change_count=53, axes=[90, 80, 0, 10])
        self.assertIn("Ready", run.update(noise)[2])
        moving = dict(start, sample_time=3.5, change_count=100)
        self.assertIn("one second", run.update(moving)[2])
        baseline = dict(moving, sample_time=4.5, change_count=200, total_reports=2100)
        self.assertEqual(run.update(baseline)[0], 0)
        end = dict(start, sample_time=14.5, change_count=1200, total_reports=12100)
        row = run.update(end)[1] + monitor.UNKNOWN
        self.assertEqual(len(row), len(monitor.HEADERS))
        self.assertEqual(row[4:6], ("1000.0", "100.0"))
        for change in (dict(connected=False), dict(session=2), dict(sample_time=63)):
            with self.assertRaises(ValueError):
                monitor.TimedTest(start).update(dict(start, **change))

    def test_usb_selection(self):
        pipe = dict(address="0x82", type=3, raw="07058203400001")
        ep = dict(pipe, type=5, transfer_type=3, bInterval=1, interface=0)
        data = dict(device_descriptor="12011101000000403735b810420200020301",
                    vid_pid="3537:10b8", usb_speed_code=2, usb_speed="high",
                    configuration=[dict(ep, interface=1, address="0x84", bInterval=4), ep],
                    open_pipes=[pipe])
        self.assertEqual(monitor.usb_details(lambda pid: data, 0x242), ("High", "0.125"))
        self.assertEqual(monitor.usb_details(lambda pid: data, 0x142), monitor.UNKNOWN)
        self.assertEqual(monitor.usb_details(lambda pid: {}, 0x242), monitor.UNKNOWN)
        data.update(usb_speed_code=1, usb_speed="full")
        self.assertEqual(monitor.usb_details(lambda pid: data, 0x242), ("Full", "1"))
        data["open_pipes"] = []
        self.assertEqual(monitor.usb_details(lambda pid: data, 0x242), ("Full", "Unknown"))
        def disconnected(pid):
            raise RuntimeError("disconnected")
        self.assertEqual(monitor.usb_details(disconnected, 0x242), monitor.UNKNOWN)

    @unittest.skipUnless(os.environ.get("PANDA_PROFILE_TESTS") and os.name == "nt", "requires local profile tests")
    def test_profile_measurements(self):
        from live_test import Reader
        directory = Path(os.environ["PANDA_PROFILE_TESTS"])
        for stem, revision, speed, reports, changes in (
            ("wired-prof2", 0x242, ("High", "0.125"), 10001, 10001),
            ("rx-prof2", 0x142, ("Full", "1"), 9992, 1001)
        ):
            usb = json.loads((directory / (stem + "-usb.json")).read_bytes())
            self.assertEqual(monitor.usb_details(lambda pid: usb, revision), speed)
            saved = json.loads((directory / (stem + ".json")).read_bytes())
            self.assertEqual(int(saved["rev"], 16), revision)
            reader = Reader()
            counts = None
            for ns, packet in saved["streams"]["37"]:
                if ns >= 11_000_000_000:
                    break
                if counts is None and ns >= 1_000_000_000:
                    counts = (reader.total, reader.change_count)
                reader.ingest(bytes.fromhex(packet), ns / 1e9)
            self.assertEqual((reader.total - counts[0], reader.change_count - counts[1]), (reports, changes))
            self.assertEqual(reader.invalid, 0)

    @unittest.skipUnless(os.environ.get("PANDA_CAPTURES") and os.name == "nt", "requires Windows and local captures")
    def test_capture_replay(self):
        from live_test import Reader
        directory = Path(os.environ["PANDA_CAPTURES"])
        evidence = json.loads((directory / "comparison-verified.json").read_text(encoding="utf-8-sig"))
        for kind in ("wired", "wireless"):
            expected = evidence[kind]
            raw = (directory / expected["capture"]).read_bytes()
            self.assertEqual(fw.sha(raw), expected["sha256"])
            packets = json.loads(raw)["reports"]
            reader = Reader()
            first = None
            for ns, data in packets:
                if ns >= 11_000_000_000:
                    break
                if ns >= 1_000_000_000 and first is None:
                    first = (reader.total, reader.change_count)
                reader.ingest(bytes.fromhex(data), ns / 1e9)
            self.assertEqual(reader.total - first[0], expected["reports"])
            self.assertEqual(reader.change_count - first[1], expected["changes"])
            self.assertEqual(reader.invalid, 0)


if __name__ == "__main__":
    unittest.main()
