"""Exercise Studio's actual Tk guide with a fake updater and synthetic HID reports."""
import os
from pathlib import Path
import subprocess
import time
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import install
from installer_ui import InputCheck, Installer


class GuideTests(unittest.TestCase):
    def test_setup_checks(self):
        build = Mock()
        with patch.object(install, "runtime") as runtime, patch.object(install, "_windows_state") as state:
            state.return_value = "CONNECTED"
            with self.assertRaises(ValueError):
                install.check_setup(build)
            state.return_value = "READY"
            install.check_setup(build)
            self.assertEqual(runtime.call_count, 2)
            self.assertEqual(build.verify.call_count, 2)
        with patch.dict(os.environ, {"SystemRoot": "Windows"}), patch.object(subprocess, "check_output") as output:
            for result in ["CONNECT", "", "H\nI", "C"]:
                output.return_value = result
                with self.assertRaises(ValueError):
                    install.drive_letter()
            output.return_value = "H\n"
            self.assertEqual(install.drive_letter(), "H")

    def test_session_and_revision(self):
        test = InputCheck("2.4.2")
        s = dict(connected=True, device={"revision": 0x142}, session=3, axes=[32767]*4,
                 triggers=[255, 255], buttons=["L4"])
        test.update(s)
        self.assertFalse(test.connected)
        s.update(device={"revision": 0x242}, buttons=["L4", "R4"])
        test.update(s)
        self.assertFalse(test.seen)
        s.update(axes=[-32768]*4, triggers=[0, 0])
        for button in ["L4", "R4", "L5", "R5"]:
            s.update(buttons=[button])
            test.update(s)
        self.assertTrue(test.complete)
        test.update(dict(s, session=4, buttons=[]))
        self.assertFalse(test.seen)
        test.update({"connected": False})
        self.assertFalse(test.complete)


@unittest.skipUnless(os.name == "nt", "Windows Tk guide")
class WizardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def setUp(self):
        self.page = tk.Frame(self.root)
        self.addCleanup(self.page.destroy)
        self.app = SimpleNamespace(root=self.root, folder=Path("mock"), switch=Mock(), reader=Mock())
        self.app.reader.snapshot.return_value = {"connected": False}
        self.setup_check = self.mock(install, "check_setup")
        self.run_mock = self.mock(install, "run")
        self.mock(install, "drive_letter").return_value = "H"
        self.mock(install.Build, "verify")
        self.mock(install.Check, "verify_backups")
        def files(kind, candidate, *, queue3):
            return install.Build(kind, Path("stock"), Path("image"), candidate, queue3)
        self.mock(install, "included_build").side_effect = files
        self.ui = Installer(self.app, self.page)
        self.addCleanup(self.clear_timers)

    def mock(self, obj, name):
        p = patch.object(obj, name)
        self.addCleanup(p.stop)
        return p.start()

    def clear_timers(self):
        for timer in self.root.tk.call("after", "info"):
            self.root.tk.call("after", "cancel", timer)

    def finish(self):
        deadline = time.monotonic() + 3
        while self.ui.busy and time.monotonic() < deadline:
            self.root.update()
            time.sleep(.005)
        self.assertFalse(self.ui.busy)

    def inspect(self, kind, mode, source):
        ui = self.ui
        if mode == "previous":
            version = install.TARGETS[kind][0]
            build = list(install.backup_choices(kind, version))[1]
            with patch.object(install, "saved_packages", return_value=(build,)):
                ui.backups(kind, version)
                ui.restore(build)
        else:
            ui.choose(kind=kind, mode=mode)
            build = ui.files[ui.key]
            ui.next.invoke()
        self.assertEqual(ui.stage, "prepare")
        ui.next.invoke()
        self.assertFalse(ui.busy)
        for item, _ in ui.items:
            item.invoke()
        ui.next.invoke()
        self.finish()
        self.assertEqual(ui.stage, "recovery")
        self.setup_check.assert_called_with(build)
        check = install.Check(build, "H", source, "a"*64, Path("mock"), time.monotonic())
        self.run_mock.return_value = check
        ui.next.invoke()
        self.finish()
        self.run_mock.assert_called_with(build, None)
        return check

    def test_only_current_pair_on_install_screen(self):
        ui = self.ui
        for kind, target in (("controller", "2.4.2"), ("receiver", "1.4.2")):
            with patch.object(install, "saved_packages", return_value=()):
                ui.backups(kind, install.TARGETS[kind][0])
                ui.next.invoke()
            self.assertEqual(ui.stage, "choose")
            self.assertEqual(ui.target, target)
            self.assertTrue(ui.files[ui.key].candidate)
            ui.choose(kind, "previous")
            self.assertEqual(ui.target, target)
            self.assertIsNone(ui.restore_build)
        ui.choose("receiver", "queue3")
        self.assertEqual(ui.target, "1.4.2")
        ui.choose("controller")
        self.assertEqual(ui.mode, "current")
        self.assertEqual(ui.target, "2.4.2")

    def test_missing_current_files_never_fall_back(self):
        ui = self.ui
        ui.files.clear()
        with patch.object(install, "included_build", return_value=None) as loader:
            ui.choose("controller")
            loader.assert_called_once_with("controller", True, queue3=False)
        self.assertEqual(ui.target, "2.4.2")
        self.assertEqual(ui.next["state"], "disabled")
        ui.next.invoke()
        self.setup_check.assert_not_called()
        self.run_mock.assert_not_called()

    def test_preview_and_preparation_hints(self):
        ui = self.ui
        for kind, mode, buttons in (("controller", "current", "Home + Menu"),
                                    ("receiver", "current", "pairing button"),
                                    ("receiver", "queue3", "pairing button")):
            ui.choose(kind, mode)
            ui.preview()
            self.assertEqual(ui.stage, "preview")
            content = " ".join(w["text"] for w in ui.content.winfo_children())
            self.assertIn(buttons, content)
            self.assertIn("format", content)
            ui.next.invoke()
            self.assertEqual(ui.key, (kind, mode))
            ui.next.invoke()
            for index, (item, _) in enumerate(ui.items):
                self.assertIn(ui.hints[index], ui.status["text"])
                self.assertEqual(ui.next["state"], "disabled")
                item.invoke()
            self.assertEqual(ui.next["state"], "normal")
            ui.items[0][0].invoke()
            self.assertEqual(ui.next["state"], "disabled")
        self.setup_check.assert_not_called()
        self.run_mock.assert_not_called()

    def test_untested_upgrade_requires_warning_and_confirm(self):
        ui = self.ui
        for kind, version in (("controller", "2.3.7"), ("receiver", "1.2.4")):
            check = self.inspect(kind, "current", version)
            self.assertEqual(ui.stage, "review")
            review = " ".join(w["text"] for w in ui.content.winfo_children() if "text" in w.keys())
            self.assertIn("Untested upgrade from " + version, review)
            self.assertIn("cannot restore " + version, review)
            self.assertNotIn("original saved for " + version, review)
            n = self.run_mock.call_count
            with patch("installer_ui.messagebox.askyesno", return_value=False) as prompt:
                ui.next.invoke()
                self.assertEqual(prompt.call_args.kwargs["default"], "no")
                self.assertIn("Untested upgrade from " + version, prompt.call_args.args[1])
                self.assertIn("cannot restore " + version, prompt.call_args.args[1])
            self.assertEqual(self.run_mock.call_count, n)
            self.run_mock.return_value = None
            with patch("installer_ui.messagebox.askyesno", return_value=True):
                ui.next.invoke()
            self.finish()
            self.run_mock.assert_called_with(check.build, check)
            self.assertEqual(ui.stage, "verify")

    def test_live_prompts(self):
        ui = self.ui
        ui.reconnect()
        s = dict(connected=True, device={"revision": 0x242}, session=7,
                 axes=[-32768]*4, triggers=[0, 0], buttons=[])
        ui.observe(s)
        self.assertIn("left", ui.next_input["text"])
        ui.observe(dict(s, axes=[32767]*4))
        self.assertIn("LT", ui.next_input["text"])
        ui.observe(dict(s, triggers=[255, 255]))
        for name in ("L4", "R4", "L5", "R5"):
            self.assertIn(name, ui.next_input["text"])
            self.assertEqual(ui.wireless["state"], "disabled")
            ui.observe(dict(s, buttons=[name]))
        self.assertEqual(ui.wireless["state"], "normal")
        self.assertIn("All eight", ui.next_input["text"])
        ui.observe(dict(s, session=8))
        self.assertEqual(ui.wireless["state"], "disabled")
        self.assertIn("left", ui.next_input["text"])

    def test_verified_discovery_and_archive_restore(self):
        from dataclasses import replace
        ui = self.ui
        for kind, (v, _, _) in install.ARCHIVED.items():
            stock, = install.backup_choices(kind, v)
            check = self.inspect(kind, "current", v)
            ui.review(replace(check, backups=(stock,)))
            with patch("installer_ui.messagebox.askyesno", return_value=False) as prompt:
                ui.next.invoke()
                self.assertIn("verified GameSir original for " + v, prompt.call_args.args[1])
                self.assertNotIn("cannot restore", prompt.call_args.args[1])
            with patch.object(install, "saved_packages", return_value=(stock,)):
                ui.backups(kind,v)
                self.assertEqual(ui.target, v)
                ui.restore(stock)
            for item, _ in ui.items:
                item.invoke()
            ui.next.invoke()
            self.finish()
            self.assertEqual(ui.stage, "recovery")
            c = install.Check(stock, "H", check.target, "a"*64, Path("mock"), time.monotonic())
            self.run_mock.return_value = c
            ui.next.invoke()
            self.finish()
            self.assertEqual(ui.stage, "review")
            self.assertEqual(ui.checked.target, v)
            with patch("installer_ui.messagebox.askyesno", return_value=False):
                ui.next.invoke()
            self.run_mock.assert_called_with(stock,None)

    def test_all_routes(self):
        ui = self.ui
        for kind, (old, new) in install.TARGETS.items():
            modes = [("current", old), ("previous", new)]
            if kind == "receiver":
                modes.append(("queue3", new))
            for mode, source in modes:
                with self.subTest(kind=kind, mode=mode):
                    check = self.inspect(kind, mode, source)
                    self.assertEqual(ui.stage, "review")
                    n = self.run_mock.call_count
                    ui.start("write")
                    with patch("installer_ui.messagebox.askyesno", return_value=False) as prompt:
                        ui.next.invoke()
                        self.assertEqual(prompt.call_args.kwargs["default"], "no")
                    self.assertEqual(self.run_mock.call_count, n)
                    self.run_mock.return_value = None
                    with patch("installer_ui.messagebox.askyesno", return_value=True):
                        ui.next.invoke()
                    self.assertTrue(ui.busy)
                    ui.choose(kind="receiver")
                    ui.confirm()
                    self.finish()
                    self.assertEqual(self.run_mock.call_count, n + 1)
                    self.run_mock.assert_called_with(check.build, check)
                    self.assertEqual(ui.stage, "verify")
                    self.assertIsNone(ui.checked)

    def test_stale_and_mismatched_receipts(self):
        c = self.inspect("receiver", "queue3", "1.4.2")
        with patch("install.time.monotonic", return_value=c.checked+121):
            ui = self.ui
            ui.expiry()
            ui.start("write", c)
        self.assertEqual(ui.stage, "recovery")
        self.assertIsNone(ui.checked)
        self.assertEqual(self.run_mock.call_count, 1)
        ui.choose(kind="controller")
        self.assertEqual(ui.mode, "current")
        with self.assertRaises(ValueError):
            ui.review(c)

    def test_restore_is_separate_and_requires_confirmation(self):
        ui = self.ui
        for kind, versions in install.TARGETS.items():
            for version in versions:
                build = next(install.backup_choices(kind, version))
                with patch.object(install, "saved_packages", return_value=(build,)):
                    ui.backups(kind, version)
                    ui.restore(build)
                self.assertEqual(ui.stage, "prepare")
                self.assertIn("original", ui.version)
                for item, _ in ui.items:
                    item.invoke()
                ui.next.invoke()
                self.finish()
                c = install.Check(build, "H", versions[1], "a"*64, Path("mock"), time.monotonic())
                self.run_mock.return_value = c
                ui.next.invoke()
                self.finish()
                self.run_mock.assert_called_with(build, None)
                self.assertEqual(ui.stage, "review")
                with patch("installer_ui.messagebox.askyesno", return_value=False):
                    ui.next.invoke()
                self.assertFalse(ui.busy)
                self.assertEqual(ui.stage, "review")
                self.run_mock.return_value = None
                with patch("installer_ui.messagebox.askyesno", return_value=True):
                    ui.next.invoke()
                self.finish()
                self.run_mock.assert_called_with(build, c)
                self.assertEqual(ui.stage, "restored")
                ui.choose()
                self.assertIsNone(ui.restore_build)

    def test_stop_on_error(self):
        ui = self.ui
        self.run_mock.side_effect = ValueError("wrong device")
        self.inspect("controller", "current", "2.4.2")
        self.assertEqual(ui.stage, "recovery")
        self.assertIn("wrong device", ui.status["text"])
        self.assertIsNone(ui.checked)
        self.run_mock.side_effect = None
        self.inspect("controller", "current", "2.4.2")
        self.run_mock.side_effect = ValueError("vendor failure")
        with patch("installer_ui.messagebox.askyesno", return_value=True):
            ui.next.invoke()
        self.finish()
        self.assertEqual(ui.stage, "failed")
        self.assertIsNone(ui.checked)
        ui.confirm()
        self.assertEqual(self.run_mock.call_count, 3)
