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
        data = dict(target="GS_G7_Pro_CE_DV", installed="2.42", version="2.29", identity="1"*64)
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
