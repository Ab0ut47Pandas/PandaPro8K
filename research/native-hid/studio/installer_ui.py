"""Install and rollback panel. Writes require a fresh check and explicit confirmation."""
import os
from pathlib import Path
import queue
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox

import install
from widgets import box, label, button, enable, badge, PANEL, BG, GREEN, BLUE, FG, MUTED, BUTTON, WARM, AMBER, LINE, DARK


class Installer:
    def __init__(self, app, page):
        self.app = app
        self.root = app.root
        self.busy = False
        self.checked = None
        self.inbox = queue.Queue()
        self.builds, self.sources, self.tabs = {}, {}, {}
        self.kind = "controller"
        header = box(page)
        header.pack(fill="x", pady=(2, 10))
        label(header, "Native HID", 21, FG, True).pack(side="left")
        label(header, "   /   4K stick updates", 17, MUTED).pack(side="left")
        button(header, "Test inputs  →", lambda: app.switch(0)).pack(side="right")
        button(header, "Open logs", self.logs).pack(side="right", padx=8)
        cards = box(page)
        cards.pack(fill="x")
        for i, (kind, (version, tested)) in enumerate(install.TARGETS.items()):
            cards.columnconfigure(i, weight=1, uniform="components")
            name = ("01    Controller" if i == 0 else "02    Wireless receiver")
            btn = self.tabs[kind] = button(cards, name + "     /     " + version, lambda k=kind: self.select(k))
            btn.unbind("<Enter>")
            btn.unbind("<Leave>")
            btn.configure(anchor="w", pady=11, font=("Segoe UI", -16, "bold"))
            btn.grid(row=0, column=i, sticky="ew", padx=(5 if i else 0, 0 if i else 5))
        panel = box(page, PANEL)
        panel.pack(fill="x", pady=(10, 9))
        row = box(panel)
        row.pack(fill="x", padx=16, pady=(12, 4))
        self.title = label(row, size=16, bold=True)
        self.title.pack(side="left")
        self.badge = badge(row, "")
        self.badge.pack(side="right")
        self.description = label(panel, size=14, color=MUTED)
        self.description.pack(anchor="w", padx=16)
        row = box(panel)
        row.pack(fill="x", padx=16, pady=(9, 12))
        self.pick = button(row, "Choose original", self.choose)
        self.pick.pack(side="left")
        self.make = button(row, "Build copy", self.prepare)
        self.make.pack(side="left", padx=8)
        self.browse = button(row, "Open folder", self.browse_files)
        self.browse.pack(side="left")
        self.proof = label(row, size=13, mono=True, color=GREEN)
        self.proof.pack(side="right")
        recovery = box(page, PANEL)
        recovery.pack(fill="x")
        self.heading = label(recovery, size=16, bold=True)
        self.heading.pack(anchor="w", padx=16, pady=(11, 4))
        self.steps = label(recovery, size=14, color=FG, wraplength=815)
        self.steps.pack(anchor="w", padx=16, pady=(0, 10))
        note = box(page, WARM)
        note.pack(fill="x", pady=(9, 8))
        label(note, "Experimental firmware  •  A failed write can disable the device. Save settings and cancel any format prompt.",
              14, AMBER, True).pack(anchor="w", padx=14, pady=9)
        foot = box(page)
        foot.pack(fill="x", side="bottom")
        self.check = button(foot, "Check device", lambda: self.start(False), True)
        self.check.pack(side="left")
        self.write = button(foot, "Install HID…", self.confirm, True)
        self.write.pack(side="right")
        self.route = label(foot, size=15, color=BLUE, bold=True)
        self.route.pack(expand=True, pady=7)
        self.status = label(page, size=14, color=MUTED, wraplength=845)
        self.status.pack(fill="x", pady=(0, 6))
        self.select("controller")
        self.root.after(150, self.poll)

    def say(self, text, color=MUTED):
        self.status.configure(text=text, fg=color)

    def select(self, kind):
        if self.busy:
            return
        self.kind = kind
        self.checked = None
        version, tested = install.TARGETS[kind]
        for key, tab in self.tabs.items():
            tab.configure(fg=DARK if kind == key else FG, bg=GREEN if kind == key else BUTTON)
        controller = kind == "controller"
        self.description.configure(text=(
            "Adjusts wireless timing and removes the wired report delay. Keeps the four extra buttons independent."
            if controller else "Updates the receiver’s report timing and stick data source. Use with the patched 2.2.9 controller."))
        self.heading.configure(text="Recovery   /   " + ("USB cable" if controller else "Receiver only"))
        self.steps.configure(text=(
            "Close GameSir Connect. Unplug the receiver and turn the controller off.\n"
            "Hold GameSir logo + Menu while connecting USB for five seconds, then release."
            if controller else
            "Verify wired HID first. Close GameSir Connect, unplug the controller and turn it off.\n"
            "Hold the receiver’s pairing button while inserting it into the PC. Release once detected."))
        try:
            if kind not in self.builds:
                build = install.included_build(kind)
                if build:
                    self.builds[kind] = build
                    self.sources[kind] = build.original
                elif kind not in self.sources:
                    self.sources[kind] = install.find_original(kind, self.app.folder)
            if kind in self.builds:
                self.builds[kind].verify()
                self.say(f"Ready for a read-only check. Tested rollback from {tested} to {version}. Already on {version}? Test inputs before reinstalling.", GREEN)
            elif self.sources[kind]:
                self.say("Matching original found. Build a patched copy before entering recovery.")
            else:
                self.say("Select the matching original from GameSir Connect 1.16.7 or a saved backup. Newer packages cannot replace this file.", AMBER)
        except (ValueError, OSError) as exc:
            self.builds.pop(kind, None)
            self.sources.pop(kind, None)
            self.say(str(exc)[:175], AMBER)
        self.refresh()

    def refresh(self):
        kind = self.kind
        ready = kind in self.builds
        found = bool(self.sources.get(kind))
        m = install.manifest(kind)
        self.title.configure(text=m["source_name"])
        self.badge.configure(text="ORIGINAL + PATCH VERIFIED" if ready else "ORIGINAL VERIFIED" if found else "ORIGINAL NEEDED",
                             fg=GREEN if found else AMBER, bg="#15332d" if found else WARM)
        self.proof.configure(text=("SHA-256    " + m["result_sha256"][:16] + "…") if ready else "")
        for widget, on in [(self.make, found), (self.browse, ready), (self.pick, True)]:
            widget.configure(state="normal" if on and not self.busy else "disabled")
        enable(self.check, ready and not self.busy)
        enable(self.write, bool(self.checked) and not self.busy)
        self.route.configure(text=(f"{self.checked.drive}:   ·   {self.checked.source}   →   {self.checked.target} patched"
                                   if self.checked else "Check before installing" if not self.busy else "Keep the device connected"))
        self.write.configure(text="Roll back…" if self.checked and self.checked.target != self.checked.source else "Install HID…")
        for widget in self.tabs.values():
            widget.configure(state="disabled" if self.busy else "normal")

    def choose(self):
        path = filedialog.askopenfilename(parent=self.root, title="Select the original " + install.manifest(self.kind)["source_name"],
                                          filetypes=[("GameSir firmware", "*.ufw"), ("All files", "*.*")])
        if not path:
            return
        self.checked = None
        try:
            install.read_exact(Path(path), install.manifest(self.kind), "source_sha256")
            self.sources[self.kind] = Path(path)
            self.builds.pop(self.kind, None)
            self.say("Original verified. Build a copy to create a separate patched file and backup.", GREEN)
        except (ValueError, OSError) as exc:
            self.say(str(exc)[:170], AMBER)
        self.refresh()

    def prepare(self):
        folder = filedialog.askdirectory(parent=self.root, title="Choose where to save a new firmware folder")
        if not folder:
            return
        self.checked = None
        try:
            self.builds[self.kind] = install.prepare(self.kind, self.sources[self.kind], Path(folder))
            self.say("Patched copy, untouched original and checksums saved. Both files verified. No device write.", GREEN)
        except (OSError, ValueError) as exc:
            self.say(str(exc)[:170], AMBER)
        self.refresh()

    def open_folder(self, folder):
        try:
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(str(folder))
        except OSError as exc:
            self.say(str(exc)[:155], AMBER)

    def browse_files(self):
        self.open_folder(self.builds[self.kind].patched.parent)

    def logs(self):
        self.open_folder(install.HOME / "Logs")

    def confirm(self):
        check = self.checked
        if self.busy or not check:
            return
        warning = "This starting version is untested.\n\n" if not check.tested else ""
        prompt = (f"{self.kind.title()} on {check.drive}:    {check.source} → patched {check.target}\n\n"
                  f"{warning}An incompatible or interrupted write can disable this device. "
                  "Keep it connected, keep this PC awake and leave Studio open until the updater finishes.\n\n"
                  "Write experimental firmware now?")
        if messagebox.askyesno("Confirm firmware write", prompt, parent=self.root, icon="warning", default="no"):
            if self.checked is check:
                self.start(True)

    def start(self, write):
        if self.busy or self.kind not in self.builds or (write and not self.checked):
            return
        approved = self.checked if write else None
        self.checked = None
        self.busy = True
        self.refresh()
        self.say("Final checks and firmware write in progress. Do not unplug the device." if write
                 else "Verifying the recovery drive, model and files. No firmware will be written.", AMBER)
        threading.Thread(target=self.worker, args=(self.builds[self.kind], approved), daemon=False).start()

    def worker(self, build, approved):
        try:
            self.inbox.put((install.run(build, approved), None))
        except Exception as exc:
            message = str(exc) or "The updater stopped. Check the log."
            if approved:
                message = "Stop and review the log before retrying. " + message
            self.inbox.put((None, message))

    def poll(self):
        try:
            self.checked, error = self.inbox.get_nowait()
        except queue.Empty:
            if self.checked and time.monotonic() - self.checked.checked > 120:
                self.checked = None
                self.say("Device check expired. Check the device again before writing.", AMBER)
                self.refresh()
        else:
            self.busy = False
            if error:
                self.say(error[:170], AMBER)
            elif self.checked:
                self.say("Device and files verified. Review the versions below. No write yet." if self.checked.tested
                         else "Untested source version. Passing the device check cannot guarantee a successful downgrade.",
                         GREEN if self.checked.tested else AMBER)
            else:
                self.say("GameSir reported success. Reconnect normally, use Logo + A until yellow and choose Test inputs.", GREEN)
            self.refresh()
        self.root.after(150, self.poll)
