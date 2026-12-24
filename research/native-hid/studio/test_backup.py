"""Offline stock restore checks using temporary storage and a simulated updater."""
from dataclasses import replace
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

import install as ins


class RestoreTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.enterContext(patch.object(ins, "HOME", self.home))
        self.enterContext(patch.object(ins.fw, "find_folder", return_value=self.home/"empty"))
        self.enterContext(patch.object(ins, "bundled", return_value=self.home/"images"))
        self.search = self.enterContext(patch.object(ins.firmware_search, "locations", return_value=[]))

    def check(self, build, source):
        return ins.Check(build, "F", source, "1"*64, Path("mock"), time.monotonic())

    def test_missing_and_unsupported(self):
        with self.assertRaisesRegex(ValueError, "Missing verified"):
            ins.backup_packages("controller", "2.4.2")
        for key in [("receiver", "1.4.3"), ("controller", "1.4.2"), ("other", "../../")]:
            with self.assertRaises(ValueError):
                ins.backup_packages(*key)
        with self.assertRaisesRegex(ValueError, "Missing backup"):
            self.check(next(ins.backup_choices("receiver", "1.4.2")), "1.4.2").verify_backups()

    def test_archived_stock_only(self):
        for kind, (version, size, digest) in ins.ARCHIVED.items():
            build, = ins.backup_choices(kind, version)
            self.assertEqual(build.version, version)
            self.assertEqual(build.digest, digest)
            self.assertTrue(build.stock)
            self.assertEqual(ins.arguments(build, Path("mock"), "F")[-3:], ["--stock","--archived","--inspect"])
            for change in [dict(candidate=True),dict(stock=False),dict(queue3=True),dict(patched=Path("other"))]:
                with self.assertRaises(ValueError):
                    ins.arguments(replace(build, **change), Path("mock"), "F")
            c = self.check(build, ins.TARGETS[kind][1])
            self.assertIn("--archived", ins.arguments(build, c.runtime, "F", c))
            with self.assertRaises(ValueError):
                replace(c, source="9.9.9").validate()

    @unittest.skipUnless(os.environ.get("PANDA_ARCHIVED") and os.environ.get("PANDA_CANDIDATES"), "local Connect 1.17.7 files")
    def test_auto_discover_and_restore_archived(self):
        download = self.home/"Downloads"
        nested = download/"GameSir"/"dfu"/"packages"
        nested.mkdir(parents=True)
        self.search.return_value = [(download, 5)]
        self.enterContext(patch.object(ins, "bundled", return_value=Path(os.environ["PANDA_CANDIDATES"])))
        for kind, (v, size, digest) in ins.ARCHIVED.items():
            stock, = ins.backup_choices(kind, v)
            name = stock.original.name
            data = (Path(os.environ["PANDA_ARCHIVED"])/name).read_bytes()
            self.assertEqual(len(data), size)
            self.assertEqual(ins.fw.sha(data), digest)
            (download/name).write_bytes(b"x"*size)
            (nested/name.replace("_Key","_No_Key")).write_bytes(data)
            c = self.check(ins.included_build(kind, True),v)
            self.assertTrue(c.protect().missing_original)
            (nested/name).write_bytes(data)
            protected = c.protect()
            self.assertTrue(protected.source_saved)
            self.assertTrue(protected.untested_upgrade)
            self.assertFalse(protected.missing_original)
            self.assertEqual(stock.original.read_bytes(), data)
            self.assertIn(stock, protected.backups)
            (nested/name).unlink()
            c.protect().verify_backups()
            r = self.check(stock, c.target).protect()
            self.assertEqual(r.target, v)
            r.verify_backups()
            stock.original.write_bytes(b"x"*size)
            with self.assertRaises(ValueError):
                c.protect()
            with patch.object(ins.subprocess, "run") as runner:
                with self.assertRaises(ValueError):
                    ins.run(c.build, protected)
                runner.assert_not_called()

    @unittest.skipUnless(os.environ.get("PANDA_CANDIDATES"), "local package fixtures")
    def test_unlisted_match_is_preserved_without_becoming_flashable(self):
        self.enterContext(patch.object(ins, "bundled", return_value=Path(os.environ["PANDA_CANDIDATES"])))
        self.search.return_value = [(self.home, 3)]
        c = self.check(ins.included_build("controller",True), "2.3.7")
        path = self.home/"GS_G7_Pro_CE_DV_V237_Key.ufw"
        path.write_bytes(b"invalid")
        self.assertIsNone(c.protect().unverified_sha256)
        data = b"mock"*400000
        path.write_bytes(data)
        protected = c.protect()
        self.assertEqual(protected.unverified_sha256, ins.fw.sha(data))
        self.assertFalse(protected.source_saved)
        self.assertTrue(protected.missing_original)
        saved, = (self.home/"Backups"/"Unverified").rglob("*.unverified")
        self.assertEqual(saved.read_bytes(), data)
        self.assertNotIn(saved, [b.patched for b in protected.backups])
        self.assertTrue(all(b.version == "2.4.2" for b in protected.backups))
        with self.assertRaises(ValueError):
            ins.saved_packages("controller", "2.3.7")
        saved.write_bytes(b"damaged")
        with self.assertRaises(ValueError):
            protected.verify_backups()

    def test_search_excludes_wrong_and_inaccessible_locations(self):
        search = ins.firmware_search
        path = self.home/"nested"
        path.mkdir()
        name = "GS_G7_Pro_CE_DV_V237_Key.ufw"
        (path/name).touch()
        self.search.return_value = [(self.home/"missing", 5), (self.home, 1)]
        self.assertEqual(list(search.matching_files(name, "Z")), [path/name])
        self.assertEqual(list(search.matching_files(name.replace("DV","DG"), "Z")), [])
        self.search.return_value = [(self.home, 0)]
        self.assertEqual(list(search.matching_files(name, "Z")), [])
        if os.name == "nt":
            self.assertFalse(search.local_root(path, path.drive[0].upper()))
            self.assertFalse(search.local_root(Path(r"\\server\share\gamesir"),"F"))
        with patch.object(search.time, "monotonic", side_effect=[0,7]):
            self.assertEqual(list(search.matching_files(name, "Z")), [])

    def test_restore_identity(self):
        for kind, versions in ins.TARGETS.items():
            for version in versions:
                stock, hid, *_ = ins.backup_choices(kind, version)
                self.assertNotEqual(stock.digest, hid.digest)
                self.assertEqual(stock.digest, ins.manifest(kind, stock.candidate)["source_sha256"])
                exe = Path("mock")
                for source in versions:
                    args = ins.arguments(stock, exe, "F")
                    self.assertIn("--stock", args)
                    self.assertEqual(args[-1], "--inspect")
                    self.assertNotIn("--write", args)
                    c = self.check(stock, source)
                    args = ins.arguments(stock, exe, "F", c)
                    self.assertEqual(args[4], args[5])
                    self.assertEqual(args[-5:], ["--from-version", source, "--expect-device", c.identity, "--write"])
                    with self.assertRaises(ValueError):
                        ins.arguments(hid, exe, "F", c)
                    for bad in [replace(stock, queue3=True), replace(stock, patched=hid.patched)]:
                        with self.assertRaises(ValueError):
                            ins.arguments(bad, exe, "F")
                    with self.assertRaises(ValueError):
                        replace(c, source=version[0]+".9.9").validate()

    def test_require_exact_receipt(self):
        stock, hid, q = ins.backup_choices("receiver", "1.4.2")
        data = dict(target="GS_G7_Pro_CE_DG", installed="1.42", version="1.42", identity="1"*64,
                    image=stock.digest, stock=True)
        def parse(**change):
            text = "PANDA_CHECK " + json.dumps(dict(data, **change)) + "\nPreflight complete. No firmware was written."
            return ins.parse_check(text, stock, Path("mock"), "F")
        self.assertEqual(parse().build, stock)
        for bad in [dict(image=hid.digest), dict(image=q.digest), dict(stock=False), dict(image=None),
                    dict(target="GS_G7_Pro_CE_DV"), dict(version="1.35"), dict(installed="1.44")]:
            with self.assertRaises(ValueError):
                parse(**bad)

    @unittest.skipUnless(os.environ.get("PANDA_CANDIDATES"), "requires local package fixtures")
    def test_automatic_backup_and_original_restore(self):
        root = Path(os.environ["PANDA_CANDIDATES"])
        self.enterContext(patch.object(ins, "bundled", return_value=root))
        self.enterContext(patch.object(ins, "runtime", return_value=Path("mock")))
        self.enterContext(patch.object(ins, "drive_letter", return_value="F"))
        runner = self.enterContext(patch.object(ins.subprocess, "run"))
        def helper(args, stdout, **kwargs):
            if "--inspect" in args:
                data = dict(target="GS_G7_Pro_CE_DG", installed="1.42", version="1.35",
                            image=build.digest, stock=build.stock, identity="a"*64)
                stdout.write(("PANDA_CHECK " + json.dumps(data) +
                              "\nPreflight complete. No firmware was written.\n").encode())
            else:
                self.assertIn("--stock", args)
                self.assertIn("--write", args)
                self.assertEqual(args[4], args[5])
                self.assertIn("--expect-device", args)
                stdout.write(b"GameSir reported success.\n")
            return ins.subprocess.CompletedProcess(args, 0)
        runner.side_effect = helper
        build = ins.included_build("receiver")
        checked = ins.run(build)
        self.assertEqual(runner.call_count, 1)
        self.assertEqual(checked.source, "1.4.2")
        self.assertEqual(checked.target, "1.3.5")
        audit = json.loads(next((self.home / "Logs").glob("*-backup.json")).read_bytes())
        self.assertFalse(audit["device_readback"])
        self.assertEqual({p["version"] for p in audit["packages"]}, {"1.4.2", "1.3.5"})
        build = ins.saved_packages("receiver", "1.3.5")[0]
        with self.assertRaises(ValueError):
            ins.run(build, checked)
        runner.reset_mock()
        receipt = ins.run(build)
        self.assertTrue(receipt.build.stock)
        self.assertIsNone(ins.run(build, receipt))
        self.assertEqual(runner.call_count, 2)

    @unittest.skipUnless(os.environ.get("PANDA_CANDIDATES"), "requires local package fixtures")
    def test_untested_upgrade_requires_destination_and_logs_missing_original(self):
        root = Path(os.environ["PANDA_CANDIDATES"])
        self.enterContext(patch.object(ins, "bundled", return_value=root))
        self.enterContext(patch.object(ins, "runtime", return_value=Path("mock")))
        self.enterContext(patch.object(ins, "drive_letter", return_value="F"))
        runner = self.enterContext(patch.object(ins.subprocess, "run"))
        for kind, code, current in (("receiver", "DG", "1.38"), ("controller", "DV", "2.31")):
            build = ins.included_build(kind, True)
            def helper(args, stdout, **kwargs):
                self.assertIn("--inspect", args)
                self.assertNotIn("--allow-untested", args)
                data = dict(target="GS_G7_Pro_CE_"+code, installed=current, version=build.version[0]+".42",
                            image=build.digest, stock=False, identity="b"*64)
                stdout.write(("PANDA_CHECK " + json.dumps(data) +
                              "\nPreflight complete. No firmware was written.\n").encode())
                return ins.subprocess.CompletedProcess(args, 0)
            runner.side_effect = helper
            check = ins.run(build)
            audit = json.loads(next((self.home / "Logs").glob("*-"+kind+"-backup.json")).read_bytes())
            self.assertTrue(audit["untested_upgrade"])
            self.assertFalse(audit["source_original_saved"])
            self.assertEqual({b["version"] for b in audit["packages"]}, {build.version})
            self.assertFalse((self.home / "Backups" / kind / check.source).exists())
            check.verify_backups()
            self.assertTrue(check.backups[0].stock)
            for missing in (check.backups[0], check.backups[1]):
                with self.assertRaisesRegex(ValueError, "Missing backup"):
                    replace(check, backups=tuple(b for b in check.backups if b != missing)).verify_backups()
            with self.assertRaises(ValueError):
                replace(check, build=check.backups[0]).validate()
            check.backups[0].original.write_bytes(b"corrupt")
            runner.reset_mock()
            with self.assertRaises(ValueError):
                ins.run(build, check)
            runner.assert_not_called()

    @unittest.skipUnless(os.environ.get("PANDA_CANDIDATES"), "requires local package fixtures")
    def test_known_upgrade_cannot_skip_missing_source(self):
        with patch.object(ins, "bundled", return_value=Path(os.environ["PANDA_CANDIDATES"])):
            build = ins.included_build("controller", True)
        with self.assertRaisesRegex(ValueError, "Missing verified"):
            self.check(build, "2.2.9").protect()

    @unittest.skipUnless(os.environ.get("PANDA_CANDIDATES"), "requires local package fixtures")
    def test_preserve_before_write(self):
        root = Path(os.environ["PANDA_CANDIDATES"])
        with patch.object(ins, "bundled", return_value=root):
            for kind, (old, new) in ins.TARGETS.items():
                for destination, source in [(new, old), (old, new)]:
                    patch_image = ins.included_build(kind, destination == new)
                    check = self.check(patch_image, source).protect()
                    check.verify_backups()
                    for v in [old, new]:
                        saved = ins.saved_packages(kind, v)
                        self.assertTrue(saved[0].stock)
                        self.assertIn(saved[0], check.backups)
                        self.assertIn(saved[1], check.backups)
                        self.assertEqual(saved[0].patched.read_bytes(), ins.included_build(kind, v == new).original.read_bytes())
                        stamp = saved[0].patched.stat().st_mtime_ns
                        ins.backup_packages(kind, v)
                        self.assertEqual(stamp, saved[0].patched.stat().st_mtime_ns)
                    restore = self.check(ins.saved_packages(kind, source)[0], destination).protect()
                    restore.verify_backups()
            q = ins.included_build("receiver", True, queue3=True)
            if q:
                check = self.check(q, "1.4.2").protect()
                self.assertEqual(len(check.backups), 3)
                self.assertEqual(check.backups[2].patched.read_bytes(), q.patched.read_bytes())
            original = check.backups[0].original
            original.write_bytes(b"corrupt")
            with patch.object(ins.subprocess, "run") as runner:
                with self.assertRaises(ValueError):
                    ins.run(check.build, check)
                runner.assert_not_called()
            with self.assertRaises(ValueError):
                ins.backup_packages(check.build.kind, check.source)
            self.assertEqual(original.read_bytes(), b"corrupt")
            original.unlink()
            with self.assertRaises(FileNotFoundError):
                check.verify_backups()
