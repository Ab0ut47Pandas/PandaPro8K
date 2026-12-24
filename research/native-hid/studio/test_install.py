"""Offline tests. No real vendor process or recovery-device calls."""
from dataclasses import replace
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import install as ins


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.exe = Path("Connect/GameSir Connect.exe")
        self.build = ins.Build("controller", Path("stock"), Path("patched"))

    def receipt(self, kind="controller", **override):
        data = dict(target="GS_G7_Pro_CE_DV", installed="2.42", version="2.29", identity="1"*64,
                    image=ins.manifest(kind)["result_sha256"], stock=False)
        data.update(override)
        text = "PANDA_CHECK " + json.dumps(data) + "\nPreflight complete. No firmware was written."
        return ins.parse_check(text, replace(self.build, kind=kind), self.exe, "F")

    def test_destinations(self):
        for kind in ins.TARGETS:
            self.assertEqual(ins.manifest(kind)["base_version"], ins.TARGETS[kind][0])
        self.assertTrue(ins.HELPER.is_file())

    def test_inspect_only(self):
        args = ins.arguments(self.build, self.exe, "F")
        self.assertEqual(args[-1], "--inspect")
        self.assertNotIn("--write", args)
        for drive in ("", "C", "F:", "F\nG"):
            with self.assertRaises(ValueError):
                ins.arguments(self.build, self.exe, drive)

    def test_exact_write_binding(self):
        for c in (self.receipt(), self.receipt("receiver", target="GS_G7_Pro_CE_DG", installed="1.42", version="1.35")):
            self.assertEqual(ins.arguments(c.build, self.exe, "F", c)[-5:],
                             ["--rollback-from", c.source, "--expect-device", c.identity, "--write"])
            self.assertTrue(c.tested)
        same = self.receipt(installed="2.29")
        self.assertNotIn("--rollback-from", ins.arguments(self.build, self.exe, "F", same))
        self.assertFalse(self.receipt(installed="2.55").tested)

    def test_reject_invalid_check(self):
        for data in (dict(installed="1.42"), dict(version="2.42"), dict(identity=""), dict(installed="2.25"),
                     dict(installed="2.4.2"), dict(target="GS_G7_Pro_CE_DG")):
            with self.assertRaises(ValueError):
                self.receipt(**data)
        with self.assertRaises(ValueError):
            ins.parse_check("", self.build, self.exe, "F")

    def test_reject_changed_or_stale_check(self):
        c = self.receipt()
        for bad in (replace(c, checked=c.checked-200), replace(c, drive="G"), replace(c, runtime=Path("other")),
                    replace(c, build=replace(self.build, original=Path("new")))):
            with self.assertRaises(ValueError):
                ins.arguments(self.build, self.exe, "F", bad)

    @unittest.skipUnless(os.environ.get("PANDA_STABLE"), "requires the local tested pair")
    def test_real_archived_images(self):
        with TemporaryDirectory() as tmp, patch.object(ins, "bundled", return_value=Path(os.environ["PANDA_STABLE"])):
            for kind in ins.TARGETS:
                saved = ins.included_build(kind)
                rebuilt = ins.prepare(kind, saved.original, Path(tmp))
                self.assertEqual(saved.original.read_bytes(), rebuilt.original.read_bytes())
                self.assertEqual(saved.patched.read_bytes(), rebuilt.patched.read_bytes())
                with self.assertRaises(ValueError):
                    ins.prepare(kind, saved.patched, Path(tmp))
                rebuilt.patched.write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    rebuilt.verify()
                with self.assertRaises(ValueError):
                    ins.prepare(kind, saved.original, Path(tmp)/"dfu"/"packages")

    def test_candidate_route(self):
        for kind, version, source, pid in [('controller','2.42','2.29','DV'),('receiver','1.42','1.35','DG')]:
            b = replace(self.build, kind=kind, candidate=True)
            exe = self.exe
            def receipt(current, destination=version):
                data = dict(target="GS_G7_Pro_CE_"+pid, installed=current, version=destination, identity="1"*64,
                            image=b.digest, stock=False)
                text = "PANDA_CHECK " + json.dumps(data) + "\nPreflight complete. No firmware was written."
                return ins.parse_check(text, b, exe, "F")
            args = ins.arguments(b, exe, "F")
            self.assertEqual(args[-2:], ["--candidate","--inspect"])
            for current in (version,source):
                c = receipt(current)
                self.assertFalse(c.tested)
                self.assertFalse(c.untested_upgrade)
                self.assertEqual(c.target, ins.TARGETS[kind][1])
                self.assertEqual(ins.arguments(b, exe, "F", c)[-6:],
                                 ["--candidate","--from-version",c.source,"--expect-device",c.identity,"--write"])
                with self.assertRaises(ValueError):
                    ins.arguments(replace(b, candidate=False),exe,"F",c)
            with self.assertRaises(ValueError):
                receipt(source,source)
            for current in ("0.01", "0.99", "1.00", version[0]+".41"):
                c = receipt(current)
                self.assertTrue(c.untested_upgrade)
                self.assertEqual(ins.arguments(b, exe, "F", c)[-7:],
                                 ["--candidate", "--from-version", c.source, "--allow-untested",
                                  "--expect-device", c.identity, "--write"])
                with self.assertRaises(ValueError):
                    ins.arguments(b, exe, "F", replace(c, checked=c.checked-125))
            for bad in ("0.00", "0.0", "1.4.1", "1.4x", version[0]+".43", "3.00", None):
                with self.assertRaises(ValueError):
                    receipt(bad)

    def test_queue3_receiver_only(self):
        b = replace(self.build, kind="receiver", candidate=True, queue3=True)
        m = ins.manifest("receiver", True, queue3=True)
        self.assertEqual(m["result_sha256"], "952bcd8c01976f17f67a0ed92cdd236b547f020a5391601b18b4626b17f67d30")
        self.assertNotEqual(m["result_sha256"], ins.manifest("receiver", True)["result_sha256"])
        self.assertEqual(ins.arguments(b, self.exe, "F")[-3:], ["--candidate", "--queue3", "--inspect"])
        for invalid in (replace(b, kind="controller"), replace(b, candidate=False)):
            with self.assertRaises(ValueError):
                invalid.verify()
            with self.assertRaises(ValueError):
                ins.arguments(invalid, self.exe, "F")
        def receipt(version):
            data = dict(target="GS_G7_Pro_CE_DG", installed=version, version="1.42", identity="1"*64,
                        image=b.digest, stock=False)
            text = "PANDA_CHECK " + json.dumps(data) + "\nPreflight complete. No firmware was written."
            return ins.parse_check(text, b, self.exe, "F")
        with self.assertRaises(ValueError):
            receipt("1.35")
        c = receipt("1.42")
        self.assertEqual(ins.arguments(b, self.exe, "F", c)[-7:],
                         ["--candidate", "--queue3", "--from-version", "1.4.2", "--expect-device", c.identity, "--write"])
        with self.assertRaises(ValueError):
            ins.arguments(replace(b, queue3=False), self.exe, "F", c)

    @unittest.skipUnless(os.environ.get("PANDA_CANDIDATES"), "requires local finished files")
    def test_supplied_pairs(self):
        with patch.object(ins,"bundled",return_value=Path(os.environ["PANDA_CANDIDATES"])):
            for kind in ins.TARGETS:
                b = ins.included_build(kind, True)
                self.assertEqual(ins.fw.identify(b.patched)["variant"], "untested Key")
                self.assertEqual(ins.fw.identify(b.original)["variant"], "stock Key")
                old = ins.included_build(kind)
                for invalid in [replace(b, patched=b.original), replace(b, patched=old.patched),
                                replace(b, original=old.original), replace(b, candidate=False)]:
                    with self.assertRaises(ValueError):
                        invalid.verify()
