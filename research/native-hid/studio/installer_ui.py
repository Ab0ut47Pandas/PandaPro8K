"""Step-by-step firmware guide. Only the final confirmation can start a write."""
import os
from pathlib import Path
import queue
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import install
import monitor
from widgets import (box, label, button, enable, PANEL, GREEN, BLUE, FG,
                     MUTED, BUTTON, WARM, AMBER, LINE, DARK)

STEPS = ("Choose firmware", "Prepare", "Enter recovery", "Review & write", "Verify inputs")
COMPONENTS = {"controller": "Controller", "receiver": "Wireless receiver"}


class Installer:
    def __init__(self, app, page):
        self.app, self.root = app, app.root
        self.inbox = queue.Queue()
        self.drive_results = queue.Queue()
        self.probing = False
        self.next_probe = 0
        self.busy = False
        self.checked = None
        self.restore_build = None
        self.kind = "controller"
        self.mode = "current"
        self.files = {}
        self.stage = "choose"

        rail = box(page, PANEL, width=199)
        rail.pack(side="left", fill="y", padx=(0, 12))
        rail.pack_propagate(False)
        label(rail, "INSTALL GUIDE", 13, MUTED, True).pack(anchor="w", padx=16, pady=(19, 12))
        self.markers = []
        for text in STEPS:
            row = box(rail)
            row.pack(fill="x", pady=2)
            mark = label(row, width=3, size=14, bold=True, mono=True)
            mark.configure(anchor="center", pady=5)
            mark.pack(side="left", padx=(14, 9), pady=7)
            name = label(row, text, 14, bold=True)
            name.pack(side="left")
            self.markers.append((row, mark, name))
        button(rail, "Open logs", lambda: self.open_folder(install.HOME / "Logs")).pack(
            side="bottom", fill="x", padx=14, pady=14)
        self.destination = label(rail, size=15, bold=True)
        self.destination.pack(side="bottom", anchor="w", padx=16, pady=(3, 7))
        label(rail, "SELECTED TARGET", 12, MUTED, True).pack(side="bottom", anchor="w", padx=16)

        main = box(page)
        main.pack(fill="both", expand=True)
        self.foot = box(main)
        self.foot.pack(side="bottom", fill="x", pady=(10, 0))
        self.status = label(main, size=14, wraplength=610)
        self.status.configure(padx=13, pady=9)
        self.status.pack(side="bottom", fill="x", pady=(9, 0))
        self.body = box(main, PANEL)
        self.body.pack(fill="both", expand=True)
        self.choose()
        self.root.after(150, self.poll)

    @property
    def key(self):
        return self.kind, self.mode

    @property
    def target(self):
        if self.mode == "archived":
            return install.ARCHIVED[self.kind][0]
        return install.TARGETS[self.kind][int(self.mode != "previous")]

    @property
    def version(self):
        if self.restore_build:
            return self.restore_build.version + "  ·  " + self.restore_build.variant
        return self.target + ("  ·  Queue3" if self.mode == "queue3" else "  ·  Native HID")

    @property
    def component(self):
        return COMPONENTS[self.kind]

    def screen(self, stage, step, title, subtitle):
        self.stage = stage
        for frame in (self.body, self.foot):
            for child in frame.winfo_children():
                child.destroy()
        short = self.target + "  ·  Stock" if self.restore_build and self.restore_build.stock else self.version
        self.destination.configure(text=self.component + "\n" + short)
        for i, (row, mark, name) in enumerate(self.markers):
            active = i == step
            bg = "#203a39" if active else PANEL
            row.configure(bg=bg)
            mark.configure(text="✓" if i < step else str(i + 1), bg=GREEN if active else BUTTON,
                           fg=DARK if active else GREEN if i < step else MUTED)
            name.configure(bg=bg, fg=GREEN if active else FG if i < step else MUTED)
        self.content = box(self.body)
        self.content.pack(fill="both", expand=True, padx=20, pady=14)
        label(self.content, title, 23, FG, True).pack(anchor="w")
        self.line(subtitle, MUTED, pad=(3, 10))

    def line(self, text, color=FG, bold=False, pad=(3, 3), size=14):
        w = label(self.content, text, size, color, bold, wraplength=600)
        w.pack(anchor="w", pady=pad)
        return w

    def say(self, text, color=MUTED):
        bg = WARM if color == AMBER else "#15332d" if color == GREEN else PANEL
        self.status.configure(text=text, fg=color, bg=bg)

    def actions(self, primary, go, back=None, back_label="Back", ready=True):
        if back:
            button(self.foot, back_label, back).pack(side="left")
        self.next = button(self.foot, primary, go, True)
        self.next.pack(side="right")
        enable(self.next, ready)

    def options(self, choices, selected, command):
        row = box(self.content)
        row.pack(fill="x", pady=(2, 5))
        for i, (value, text) in enumerate(choices):
            row.columnconfigure(i, weight=1, uniform="option")
            b = button(row, text, lambda v=value: command(v))
            b.configure(padx=5, pady=9)
            if value == selected:
                b.unbind("<Enter>")
                b.unbind("<Leave>")
                b.configure(text="✓   " + text, bg=GREEN, fg=DARK)
            b.grid(row=0, column=i, sticky="ew", padx=(6 if i else 0, 0))

    def choose(self, kind=None, mode=None):
        if self.busy:
            return
        self.checked = None
        self.restore_build = None
        self.kind, self.mode = kind or self.kind, mode or self.mode
        if self.kind != "receiver" or self.mode != "queue3":
            self.mode = "current"
        self.screen("choose", 0, "What do you want to update?",
                    "G7 Pro 8K PC Aimlabs only. Start with the controller. Wired players can stop after USB testing.")
        self.options([(k, f"{name}    {install.TARGETS[k][1]}") for k, name in COMPONENTS.items()],
                     self.kind, lambda k: self.choose(kind=k))
        old, new = install.TARGETS[self.kind]
        if self.kind == "controller":
            self.line("Controller 2.4.2   ·   Native HID", FG, True, pad=(9, 6), size=18)
            self.line("Use a USB data cable for this step. Wireless setup is separate.", pad=(0, 8))
        else:
            self.line("RECEIVER PATCH", MUTED, True, size=12)
            self.options([("current", "Standard"), ("queue3", "Queue3")], self.mode,
                         lambda m: self.choose(mode=m))
        if self.mode == "queue3":
            note = f"Optional queue experiment. Requires receiver {new}. On older firmware, use Standard first."
        else:
            note = f"Upgrade older firmware or reinstall {new}. We tested the upgrade from {old}."
        self.line(note, AMBER if self.mode == "queue3" else BLUE, pad=(0, 10))
        box(self.content, LINE, height=1).pack(fill="x")
        problem = ""
        try:
            m = install.manifest(self.kind, True, queue3=self.mode == "queue3")
            build = self.files.get(self.key)
            if not build:
                build = install.included_build(self.kind, True, queue3=self.mode == "queue3")
            if build:
                build.verify()
                self.files[self.key] = build
        except (OSError, ValueError, KeyError) as exc:
            self.files.pop(self.key, None)
            build = None
            problem = str(exc)
        if build:
            self.line("✓   Original and patch hashes match", GREEN, True, pad=(8, 2))
            self.line(build.patched.name, FG, pad=(0, 2), size=13)
            self.line("SHA-256    " + m["result_sha256"][:24] + "…", MUTED, pad=(0, 5), size=13)
        elif not problem:
            self.line("Files needed", AMBER, True, pad=(9, 2))
            self.line(m["source_name"] + "\n" + m["result_name"], size=13)
        row = box(self.content)
        row.pack(fill="x", pady=(4, 0))
        if build:
            button(row, "Open folder", lambda: self.open_folder(build.patched.parent)).pack(side="left")
        button(row, "Locate files…", self.locate).pack(side="left", padx=(6 if build else 0, 0))
        button(row, "Preview steps", self.preview).pack(side="right")
        self.actions("Continue  →", self.prepare, lambda: self.app.switch(0), "Test inputs only", bool(build))
        button(self.foot, "Backup & restore", self.backups).pack(side="left", padx=8)
        if problem:
            self.say(problem[:150], AMBER)
        elif build:
            self.say("A failed write can disable your device. Studio looks for your original firmware on "
                     "this PC and warns you before writing if it cannot verify a match.", AMBER)
        else:
            self.say("Choose the folder containing both exact files. Keep the original filenames. "
                     "Research exports cannot be installed.", AMBER)

    def preview(self):
        if self.busy or self.stage != "choose":
            return
        wired = self.kind == "controller"
        self.screen("preview", 0, "Before you start",
                    f"{self.component}   /   {self.version}     ·     Preview only. No device check or write.")
        for title, detail in [
            ("1    Confirm you have the G7 Pro 8K PC Aimlabs and its receiver",
             "Record your versions and save your profiles. Studio can only save known packages."),
            ("2    Prepare the PC and disconnect both devices",
             "Install GameSir Connect (tested with 1.17.12), then exit it from the system tray."),
            ("3    Enter recovery when prompted",
             ("Hold Home + Menu as you connect the USB data cable. Leave the receiver unplugged." if wired else
              "Keep the controller off. Hold the receiver’s pairing button as you plug it into the PC.") +
             " Cancel any Windows format prompt."),
            ("4    Review before you write",
             "Check the model, version and backup. Writing requires a separate confirmation. "
             "Keep the PC awake and the device connected until Studio shows the result."),
            ("5    Test in Steam after a successful write",
             "Use Home + A for yellow mode. Test both sticks, triggers and all four extra buttons."),
        ]:
            self.line(title, GREEN, True, pad=(3, 0), size=15)
            self.line(detail, pad=(0, 4))
        self.say("Studio searches this PC for the matching original. Check the backup result before "
                 "writing. Studio cannot copy firmware off the device.", AMBER)
        self.actions("Back to installer", self.choose)

    def backups(self, kind=None, version=None, message=""):
        if self.busy:
            return
        self.checked = self.restore_build = None
        live = self.app.reader.snapshot()
        detected = monitor.transport(live)[1] if live["connected"] else None
        if not kind:
            kind = next((k for k, versions in install.TARGETS.items() if detected in versions), self.kind)
        versions = install.restore_versions(kind)
        version = version or (detected if detected in versions else versions[-1])
        self.kind = kind
        self.mode = ("previous", "archived", "current")[versions.index(version)]
        self.screen("backups", 0, "Backup & restore",
                    "Save verified packages from this PC. The device reports a version only. "
                    "It cannot export installed firmware, profiles or calibration through this updater.")
        self.destination.configure(text=self.component + "\n" + version + "  ·  Packages")
        self.options(COMPONENTS.items(), kind, lambda k: self.backups(k))
        self.options([(v, v + ("   Stock only" if v == versions[1] else "   Rollback" if v == versions[0] else "") +
                       ("   Detected" if v == detected else "")) for v in reversed(versions)],
                     version, lambda v: self.backups(kind, v))
        row = box(self.content)
        row.pack(fill="x", pady=(3, 8))
        button(row, "Save packages", self.save_packages, True).pack(side="left")
        button(row, "Locate originals…", self.import_packages).pack(side="left", padx=7)
        button(row, "Open backups", lambda: self.open_folder(install.HOME / "Backups")).pack(side="left")
        box(self.content, LINE, height=1).pack(fill="x")
        self.line("SAVED ON THIS PC     /     SHA-256", MUTED, True, pad=(5, 2), size=12)
        self.actions("Back to installer", self.choose)
        try:
            saved = install.saved_packages(kind, version)
        except (OSError, ValueError, KeyError) as exc:
            self.say("Backup check failed. " + str(exc)[:135], AMBER)
            return
        for b in saved:
            row = box(self.content)
            row.pack(fill="x", pady=2)
            label(row, b.variant, 14, GREEN if b.stock else FG, True, width=18).pack(side="left")
            label(row, b.digest[:20] + "…", 13, MUTED, mono=True).pack(side="left")
            action = button(row, "Restore original…" if b.stock else "Restore Queue3…" if b.queue3 else "Restore HID…",
                            lambda build=b: self.restore(build))
            action.configure(pady=3)
            action.pack(side="right")
        if not saved and self.mode == "archived":
            self.line("Original from Connect 1.17.7. Choose Locate originals to select its folder. "
                      "Studio also searches for it automatically when upgrading this version.")
        elif not saved:
            self.line("No backup for this version yet. Choose Save packages to search the app and GameSir Connect.")
        elif version == versions[0] and len(saved) == 1 and saved[0].stock:
            button(self.content, "Build HID rollback copy…",
                   lambda: self.make_rollback(saved[0].original)).pack(anchor="w", pady=4)
        if detected and not any(detected in pair for pair in install.TARGETS.values()):
            self.say(f"Unrecognized USB revision {detected}. The selected version is a package choice. "
                     "Only the recovery check can identify the starting firmware.", AMBER)
        else:
            self.say(message or "Select a version and choose Save packages. GameSir original removes the patch. "
                     "Restore opens the guide and requires separate confirmation.", GREEN if message else BLUE)

    def import_packages(self):
        folder = filedialog.askdirectory(parent=self.root, title="Folder with the original GameSir Key package")
        if folder:
            self.save_packages(Path(folder))

    def save_packages(self, extra=None):
        try:
            saved = install.backup_packages(self.kind, self.target, self.files.values(), extra)
            self.backups(self.kind, self.target, f"Verified {len(saved)} {'package' if len(saved) == 1 else 'packages'} for {self.target}. "
                         "Existing backups are preserved. No device write.")
        except (OSError, ValueError, KeyError) as exc:
            self.say(str(exc)[:160], AMBER)

    def restore(self, build):
        if self.busy or self.stage != "backups" or (self.kind, self.target) != (build.kind, build.version):
            return
        try:
            if build not in install.saved_packages(self.kind, self.target):
                raise ValueError("The selected backup is no longer available.")
        except (OSError, ValueError, KeyError) as exc:
            self.say(str(exc)[:160], AMBER)
            return
        self.restore_build = build
        if build.queue3:
            self.mode = "queue3"
        self.prepare()

    def open_folder(self, folder):
        try:
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(str(folder))
        except OSError as exc:
            self.say(str(exc)[:155], AMBER)

    def locate(self):
        folder = filedialog.askdirectory(parent=self.root, title="Folder with original and patched Key files")
        if folder:
            try:
                build = install.included_build(self.kind, True, queue3=self.mode == "queue3", folder=Path(folder))
                if not build:
                    raise ValueError("The selected folder is missing the exact patched file for this version.")
                self.files[self.key] = build
                self.choose()
            except (ValueError, OSError, KeyError) as exc:
                self.say(str(exc)[:150], AMBER)

    def make_rollback(self, original):
        if self.stage != "backups" or self.mode != "previous":
            return
        folder = filedialog.askdirectory(parent=self.root, title="Save the original, patch and checksums in a new folder")
        if folder:
            try:
                build = install.prepare(self.kind, original, Path(folder))
                install.backup_packages(self.kind, self.target, (build,))
                self.backups(self.kind, self.target, "Rollback copy saved and verified. No device write.")
            except (OSError, ValueError) as exc:
                self.say(str(exc)[:150], AMBER)

    def prepare(self):
        if self.busy or (not self.restore_build and self.key not in self.files):
            return
        self.checked = None
        title = ("Restore " + self.kind + "   /   " + self.version if self.restore_build
                 else "Get ready to update the " + self.kind)
        self.screen("prepare", 1, title,
                    "Click each item when done. Keep the PC awake and on reliable power throughout the update.")
        tasks = [
            ("Record your firmware versions and save your settings.",
             "Note both versions and take screenshots of your profiles in GameSir Connect. Studio cannot copy settings or calibration."),
            ("Exit GameSir Connect completely from the system tray.",
             "Keep Connect installed. Studio uses its updater, tested with 1.17.12. Right-click the tray icon and exit to prevent a second update."),
            ("Turn the controller off and disconnect its USB cable.",
             "Slide the rear switch to the middle OFF position. Disconnect the cable from the controller and leave it off."),
            ("Unplug the receiver and all other GameSir devices.",
             "Remove the receiver from the PC. Leave everything unplugged until Studio shows the recovery steps."),
        ]
        if self.kind == "receiver" and not (self.restore_build and self.restore_build.stock):
            version = "2.2.9" if self.mode == "previous" else "2.4.2"
            tasks.insert(0, (f"Confirm wired HID works on the patched {version} controller.",
                             "With the receiver unplugged, test USB first. Open Steam, hold Home + A for yellow mode and check all four extra buttons."))
        self.tasks, self.items, self.hints = [], [], []
        for task, hint in tasks:
            self.hints.append(hint)
            done = tk.BooleanVar(self.root, False)
            self.tasks.append(done)
            w = tk.Checkbutton(self.content, text=task, variable=done, command=self.update_tasks,
                               bg=BUTTON, fg=FG, activebackground=LINE, activeforeground=FG,
                               indicatoron=False, relief="flat", offrelief="flat", bd=0,
                               selectcolor="#15332d", anchor="w", padx=12, pady=10, cursor="hand2",
                               font=("Segoe UI", -14), highlightthickness=0, wraplength=558, justify="left")
            w.pack(fill="x", pady=3)
            self.items.append((w, task))
        back = (lambda: self.backups(self.kind, self.target)) if self.restore_build else self.choose
        self.actions("Check setup  →", lambda: self.start("setup"), back, ready=False)
        self.update_tasks()

    def update_tasks(self):
        count = sum(v.get() for v in self.tasks)
        for done, (item, task) in zip(self.tasks, self.items):
            item.configure(text=("✓     " if done.get() else "□     ") + task, fg=GREEN if done.get() else FG)
        enable(self.next, count == len(self.tasks))
        hint = next((tip for done, tip in zip(self.tasks, self.hints) if not done.get()),
                    "Leave both devices unplugged. Select Check setup to verify the files, updater and USB connections. No firmware will be written.")
        self.say(f"{count} of {len(self.tasks)} ready    ·    {hint}", BLUE)

    def recovery(self, problem=""):
        self.checked = None
        controller = self.kind == "controller"
        self.screen("recovery", 2, "Connect the " + self.kind + " in recovery",
                    "Keep GameSir Connect closed. Only connect the selected device.")
        self.line("If Windows asks to format a drive, choose Cancel. Never copy files to it.", AMBER, True, pad=(0, 5))
        steps = ([
            ("Hold Home + Menu", "With the controller off, hold the GameSir logo and the small Menu (☰) button together."),
            ("Plug the controller into the PC", "Use a USB data cable. Keep holding both buttons for about 5 seconds, then release."),
            ("Wait for Windows", "Look for a new drive letter. Leave the wireless receiver unplugged."),
        ] if controller else [
            ("Keep the controller off", "Leave its cable disconnected. Find the pairing button on the unplugged receiver."),
            ("Hold the receiver’s pairing button", "Keep it pressed while inserting the receiver into the PC. Release once Windows detects it."),
            ("Wait for Windows", "Look for a new drive letter. Leave the receiver connected."),
        ])
        for i, (heading, detail) in enumerate(steps, 1):
            self.line(f"{i}     {heading}", GREEN, True, pad=(7, 2), size=16)
            label(self.content, detail, 14, FG, wraplength=564).pack(anchor="w", padx=(27, 0), pady=(0, 4))
        self.drive_hint = self.line("Looking for the BR27 recovery drive…", BLUE, True, pad=(12, 0))
        self.next_probe = 0
        self.actions("Check device  →", lambda: self.start("inspect"), self.prepare)
        self.say(problem or "Select Check device to read the model and search for its original in Studio, "
                 "GameSir Connect, Downloads, Desktop and Documents. No firmware is written.", AMBER if problem else BLUE)

    def probe_drive(self, screen):
        # Only enumerate Windows devices. No updater, firmware load or automatic preflight.
        try:
            drive = install.drive_letter()
        except Exception:
            drive = None
        self.drive_results.put((screen, drive))

    def drive_status(self):
        try:
            screen, drive = self.drive_results.get_nowait()
        except queue.Empty:
            pass
        else:
            self.probing = False
            if self.stage == "recovery" and screen is self.content:
                self.drive_hint.configure(
                    text=f"BR27 drive {drive}: detected. Choose Check device to verify its identity."
                    if drive else "Waiting for one BR27 drive. Check the USB connection and button sequence.",
                    fg=GREEN if drive else BLUE)
                self.next_probe = time.monotonic() + 3
        if (self.stage == "recovery" and not self.probing and self.body.winfo_ismapped()
                and time.monotonic() >= self.next_probe):
            self.probing = True
            threading.Thread(target=self.probe_drive, args=(self.content,), daemon=True).start()

    def review(self, check):
        check.validate()
        check.verify_backups()
        if (self.restore_build or self.files.get(self.key)) != check.build:
            raise ValueError("Selected firmware changed. Run the device check again.")
        digest = check.build.digest
        self.screen("review", 3, "Review the restore" if self.restore_build else "Review the firmware write",
                    "The device check passed. Nothing has been written yet.")
        model = "GS_G7_Pro_CE_" + ("DV" if self.kind == "controller" else "DG")
        action = "Restore" if self.restore_build else "Roll back" if check.source > check.target else "Install"
        self.line(f"{self.component}    ·    {model}    ·    Drive {check.drive}:", BLUE, True)
        self.line(f"{check.source}    →    {self.version}", GREEN, True, size=22)
        if check.untested_upgrade:
            if check.source_saved:
                note = "Original verified. Stock restore is untested."
            elif check.unverified_sha256:
                note = "Filename match only. No verified rollback."
            else:
                note = f"No verified original found. Studio cannot restore {check.source}."
            self.line(f"Untested upgrade from {check.source}. " + note,
                      AMBER, True).configure(bg=WARM, padx=10, pady=7)
        else:
            self.line("This removes the HID patch. Stock restoration is untested on hardware." if check.build.stock else
                      "Versions alone cannot identify an existing patch." if check.source == check.target else
                      "This installs an earlier patched version." if check.source > check.target else "This installs a newer patched version.",
                      AMBER if check.build.stock else MUTED)
        box(self.content, LINE, height=1).pack(fill="x", pady=10)
        self.line(check.build.patched.name, FG, True, size=13)
        label(self.content, digest, 13, MUTED, mono=True).pack(anchor="w")
        if check.untested_upgrade and not check.source_saved:
            if check.unverified_sha256:
                self.line("Saved in Backups → Unverified. This file cannot be flashed.", AMBER, True, pad=(9, 0))
            else:
                self.line(f"Saved the GameSir original and HID patch for {check.target} only.", FG, True, pad=(9, 0))
        else:
            self.line(f"✓   Verified GameSir original saved for {check.source}   ·   Package backup only", GREEN, True, pad=(9, 0))
        self.line("This write affects only the selected " + self.kind + ". Keep the device connected, "
                  "the PC awake and Studio open until the updater finishes.", pad=(16, 6))
        if not check.build.candidate and not check.tested and not check.build.stock:
            self.line("This starting version has not been tested.", AMBER, True)
        self.checked = check
        self.actions(action + " " + self.kind + "…", self.confirm, self.recovery, "Back to recovery")
        button(self.foot, "Backups", lambda: self.open_folder(install.HOME / "Backups")).pack(side="left", padx=6)
        self.countdown = label(self.foot, size=13, color=BLUE)
        self.countdown.pack(expand=True)
        self.say("Check the model, versions and backup above. A failed write can disable the device. "
                 "If anything looks wrong, go back. If the timer expires, check the device again.", AMBER)
        self.expiry()

    def expiry(self):
        if self.checked is None:
            return
        left = 120 - (time.monotonic() - self.checked.checked)
        if left <= 0:
            self.recovery("The two-minute check expired. If still connected in recovery, just check the device again.")
        else:
            self.countdown.configure(text=f"Check expires in {int(left)//60}:{int(left)%60:02d}")

    def confirm(self):
        check = self.checked
        if self.busy or not check or self.stage != "review":
            return
        warning = ""
        if check.untested_upgrade:
            warning = f"Untested upgrade from {check.source}. "
            if check.source_saved:
                warning += (f"Studio saved the verified GameSir original for {check.source}. "
                            "Restoring stock firmware has only been simulated.\n\n")
            else:
                warning += ("Studio saved a file with the right name but could not verify it. "
                            if check.unverified_sha256 else "No verified original was found on this PC. ")
                warning += (f"Studio cannot restore {check.source}. The saved GameSir original is for {check.target}. "
                            f"Choose No if you need to return to {check.source}.\n\n")
        elif check.build.stock:
            warning = "Restore original GameSir firmware and remove the patch? This restore is untested.\n\n"
        prompt = (f"{self.component} only    •    Drive {check.drive}:\n"
                  f"{check.source}  →  {self.version}\n\n"
                  f"{check.build.patched.name}\n\n{warning}"
                  "A failed or interrupted write can disable this device. Do not unplug it, close Studio "
                  "or let the PC sleep until the updater returns.\n\nWrite this firmware now?")
        if messagebox.askyesno("Confirm " + self.kind + " write", prompt, parent=self.root,
                               icon="warning", default="no") and self.checked is check:
            self.start("write", check)

    def start(self, operation, approved=None):
        if self.busy or self.stage != {"setup": "prepare", "inspect": "recovery", "write": "review"}[operation]:
            return
        build = self.restore_build or self.files.get(self.key)
        if not build or (not self.restore_build and (not build.candidate or build.stock)) or (
                build.kind, build.version, build.queue3) != (
                self.kind, self.target, self.mode == "queue3"):
            self.choose()
            return
        if operation == "setup" and not all(v.get() for v in self.tasks):
            return
        if operation == "write":
            if approved is None or approved is not self.checked or approved.build != build:
                return
            try:
                approved.validate()
            except ValueError as exc:
                self.recovery(str(exc))
                return
        elif approved is not None:
            return
        self.checked = None
        self.busy = True
        step, title, detail = {
            "setup": (1, "Checking your setup", "Verifying files, GameSir Connect and USB devices. Keep everything unplugged."),
            "inspect": (2, "Checking the " + self.kind, "Reading the starting version, searching this PC for a matching original and verifying backups."),
            "write": (3, "Updating the " + self.kind, "Studio repeats the checks before writing. Wait for the GameSir updater to finish."),
        }[operation]
        self.screen(operation, step, title, detail)
        self.line(self.component + "    /    " + self.version, GREEN, True, pad=(35, 16), size=18)
        progress = ttk.Progressbar(self.content, mode="indeterminate", length=420)
        progress.pack(fill="x")
        progress.start(16)
        self.progress = progress
        if approved:
            self.line("Do not unplug the device or turn off your PC.", AMBER, True, pad=(16, 4), size=17)
            self.line("Leave Studio open and keep GameSir Connect closed. Windows may disconnect and "
                      "reconnect the device. Cancel any format prompt.")
            self.line("The bar shows activity only. Wait for Studio to show the result before touching the device.", BLUE)
        self.say("Write authorized. There is no safe cancel button during this operation." if approved
                 else "No firmware will be written during this check.", AMBER if approved else BLUE)
        threading.Thread(target=self.worker, args=(operation, build, approved), daemon=False).start()

    def worker(self, operation, build, approved):
        try:
            result = install.check_setup(build) if operation == "setup" else install.run(build, approved)
            self.inbox.put((operation, result, None))
        except Exception as exc:
            self.inbox.put((operation, None, str(exc) or "The operation stopped. Check the log."))

    def poll(self):
        self.drive_status()
        try:
            operation, result, error = self.inbox.get_nowait()
        except queue.Empty:
            self.expiry()
        else:
            self.progress.stop()
            self.busy = False
            if operation == "write":
                if error:
                    self.failed(error)
                else:
                    self.reconnect()
            elif operation == "setup":
                if error:
                    self.prepare()
                    self.say(error[:170], AMBER)
                else:
                    self.recovery()
            elif error:
                self.recovery("Check stopped. No firmware written. " + error[:145])
            else:
                try:
                    if not isinstance(result, install.Check):
                        raise ValueError("Incomplete check. Installation blocked.")
                    self.review(result)
                except (ValueError, OSError, KeyError) as exc:
                    self.recovery(str(exc)[:165])
        self.root.after(150, self.poll)

    def failed(self, error):
        self.screen("failed", 3, "Stop and check the updater log",
                    "The updater did not confirm success. The device may still be in recovery.")
        self.line(error[:280], AMBER, True, pad=(15, 15))
        self.line("Keep the device connected. Do not format the drive or retry the write blindly.")
        self.line("Open the newest " + self.kind + " write log. If you cannot confirm the device state, "
                  "save the log and seek support before proceeding.")
        self.actions("Open write logs", lambda: self.open_folder(install.HOME / "Logs"), self.choose, "Return to start")
        self.say("The previous device check is invalid. Studio will never retry a write automatically.", AMBER)

    def reconnect(self):
        if self.restore_build and self.restore_build.stock:
            self.screen("restored", 4, "GameSir reported a successful restore",
                        "Check the device in normal operation. Studio cannot read the flash contents back.")
            self.line("Reconnect by USB without holding buttons. Leave the receiver unplugged."
                      if self.kind == "controller" else
                      "Keep the receiver connected. Wake the wireless controller without its USB cable.", bold=True)
            self.line("Once Windows shows normal operation, check the version in GameSir Connect. "
                      "Test both sticks, triggers, button mappings and profiles. Check wireless pairing if applicable.",
                      pad=(12, 10))
            self.line("Stop if the device stays in recovery or fails to reconnect. Open the write log before any retry.", AMBER)
            self.actions("Finish", self.choose, lambda: self.backups(self.kind, self.target), "Backups")
            self.say("Only the selected " + self.kind + " was targeted. The stock package does not restore personal settings.", BLUE)
            return
        self.screen("verify", 4, "GameSir reported success",
                    "Verify this connection before updating anything else. Open Steam for native HID input.")
        self.line("1    Reconnect by USB without holding buttons. Keep the receiver unplugged."
                  if self.kind == "controller" else
                  "1    Leave the receiver in. With the cable out, select receiver mode and press Home.",
                  bold=True)
        self.line("2    Hold Home + A until the logo turns yellow. Wait for live input below.")
        self.live = self.line("Waiting for " + self.component.lower() + " " + self.target + "…",
                              BLUE, True, pad=(15, 6), size=16)
        self.line("3    Circle both sticks. Fully squeeze and release each trigger in long-travel mode. "
                  "Hold L4, R4, L5 and R5 one at a time until each turns green.", pad=(0, 10))
        row = box(self.content)
        row.pack(fill="x")
        self.indicators = {}
        for i, name in enumerate(("L stick", "R stick", "LT", "RT", *monitor.EXTRAS)):
            row.columnconfigure(i, weight=1, uniform="control")
            cell = label(row, name, 14, MUTED, True)
            cell.configure(anchor="center", bg=BUTTON, pady=10)
            cell.grid(row=0, column=i, sticky="ew", padx=(4 if i else 0, 0))
            self.indicators[name] = cell
        self.next_input = self.line("Waiting for the selected device…", BLUE, True, pad=(12, 4))
        self.line("In Steam, open Settings → Controller → Test Device Inputs → Begin Test. "
                  "Make sure L4, R4, L5 and R5 each register separately.", MUTED)
        self.test = InputCheck(self.target)
        self.last_display = None
        self.actions("Open input monitor", lambda: self.app.switch(0), self.choose, "Back to start")
        if self.kind == "controller":
            self.wireless = button(self.foot, "Set up receiver  →", self.receiver, True)
            self.wireless.pack(side="left", padx=8)
            enable(self.wireless, False)
        self.say("Waiting for input. A version number alone cannot confirm the patch.", BLUE)

    def receiver(self):
        if self.stage == "verify" and self.kind == "controller" and self.test.complete:
            self.choose(kind="receiver")

    def observe(self, snapshot):
        if self.stage != "verify":
            return
        self.test.update(snapshot)
        display = (snapshot["connected"], self.test.connected, frozenset(self.test.seen))
        if display == self.last_display:
            return
        self.last_display = display
        if not self.test.connected:
            self.live.configure(text="Wrong connection or revision. Check the target on the left."
                                if snapshot["connected"] else "Waiting for " + self.component.lower() + " " + self.target + "…",
                                fg=AMBER if snapshot["connected"] else BLUE)
        else:
            self.live.configure(text=f"Native HID connected    ·    {self.target}    ·    {len(self.test.seen)} of 8 inputs", fg=GREEN)
        for name, cell in self.indicators.items():
            seen = name in self.test.seen
            cell.configure(bg=GREEN if seen else BUTTON, fg=DARK if seen else MUTED)
        if self.kind == "controller":
            enable(self.wireless, self.test.complete)
        if not self.test.connected:
            self.next_input.configure(text="Waiting for the selected device…", fg=BLUE)
            self.say("Check the connection, yellow mode and Steam. If the device stays in recovery, "
                     "stop and open the write log before trying anything else.", AMBER)
        elif self.test.complete:
            self.next_input.configure(text="All eight inputs registered. Check the four extra buttons in Steam.", fg=GREEN)
            self.say("Wired players can finish here after testing in Steam. For wireless, choose Set up receiver. "
                     "It has its own checks and confirmation." if self.kind == "controller" else
                     "After testing, turn the controller off. Unplug and reinsert the receiver normally, then "
                     "press Home. Check automatic pairing, rumble and your profile.", GREEN)
        else:
            name = next(key for key in self.indicators if key not in self.test.seen)
            if name in ("L stick", "R stick"):
                tip = "Circle the " + ("left" if name == "L stick" else "right") + " stick slowly around the full edge."
            elif name in ("LT", "RT"):
                tip = f"Set {name} to full travel. Squeeze it all the way, then release it fully."
            else:
                tip = f"Release the other buttons. Hold {name} by itself until its box turns green."
            self.next_input.configure(text="Next    ·    " + tip, fg=BLUE)
            self.say("Green means detected on this connection. If any controls are missing, stop here. "
                     "Open the input monitor to check individual values.", BLUE)


class InputCheck:
    """Only count input sampled on one live native connection of the expected revision."""
    def __init__(self, target):
        self.target = target
        self.session = None
        self.connected = False
        self.seen = set()

    @property
    def complete(self):
        return self.connected and len(self.seen) == 8

    def update(self, state):
        self.connected = state["connected"] and monitor.transport(state)[1] == self.target
        if not self.connected or state["session"] != self.session:
            self.seen.clear()
            self.extremes = set()
            self.session = state["session"] if self.connected else None
        if not self.connected:
            return
        for i, value in enumerate(state["axes"]):
            if abs(value) >= 24000:
                self.extremes.add((i, value > 0))
        for i, name in enumerate(("L stick", "R stick")):
            if all((axis, sign) in self.extremes for axis in (2*i, 2*i+1) for sign in (False, True)):
                self.seen.add(name)
        for name, value in zip(("LT", "RT"), state["triggers"]):
            if value >= 250 or value <= 5:
                self.extremes.add((name, value >= 250))
            if (name, True) in self.extremes and (name, False) in self.extremes:
                self.seen.add(name)
        if len(state["buttons"]) == 1 and state["buttons"][0] in monitor.EXTRAS:
            self.seen.add(state["buttons"][0])
