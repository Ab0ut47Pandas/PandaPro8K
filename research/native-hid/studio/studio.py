"""PandaPro8K Studio for Windows. Monitor, prepare and install tested HID builds."""
import csv
import ctypes
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import firmware as fw
import monitor
from live_test import Reader
import windows_hid_read as hid
from query_usb_connection import query_connection

from installer_ui import Installer
from widgets import (BG, PANEL, LINE, FG, MUTED, GREEN, BLUE, AMBER, WARM, DARK, BUTTON,
                     ACTIVE, OFF, box, label, button, enable, grid_cells, badge)


class Stick:
    def __init__(self, parent, side, color):
        self.color = color
        self.name = label(parent, side + " stick", 15, FG, True)
        self.name.pack(pady=(12, 1))
        c = self.canvas = tk.Canvas(parent, width=146, height=146, bg=PANEL, highlightthickness=0)
        c.pack()
        c.create_oval(9, 9, 137, 137, fill=BG, outline="#46566c", width=2)
        c.create_oval(41, 41, 105, 105, outline=LINE)
        c.create_line(9, 73, 137, 73, fill=LINE)
        c.create_line(73, 9, 73, 137, fill=LINE)
        self.line = c.create_line(73, 73, 73, 73, fill=color, width=2)
        self.dot = c.create_oval(67, 67, 79, 79, fill=color, outline="")
        self.coords = label(parent, size=14, color=MUTED, mono=True)
        self.coords.pack(pady=(1, 9))
        row = box(parent)
        row.pack(fill="x", padx=16, pady=(0, 14))
        label(row, "RT" if side == "Right" else "LT", 14, MUTED, True).pack(side="left")
        self.trigger = label(row, size=14, mono=True, width=3)
        self.trigger.pack(side="right")
        self.bar = box(row, LINE, height=7)
        self.bar.pack(fill="x", expand=True, side="left", padx=10)
        self.fill = box(self.bar, color)
        self.set(None, None, None)

    def set(self, x, y, trigger):
        live = x is not None
        # Raw Y is positive up in the GameSir report.
        px, py = 73 + (x or 0)/512, 73 - (y or 0)/512
        self.canvas.coords(self.line, 73, 73, px, py)
        self.canvas.coords(self.dot, px-6, py-6, px+6, py+6)
        self.canvas.itemconfigure(self.dot, fill=self.color if live else LINE)
        self.coords.configure(text=f"X {x:6d}   Y {y:6d}" if live else "X    —     Y    —")
        self.trigger.configure(text=f"{trigger:3d}" if live else "  —")
        if trigger:
            self.fill.place(x=0, y=0, relheight=1, relwidth=trigger/255)
        else:
            self.fill.place_forget()


class Studio:
    def __init__(self, root, reader):
        self.root, self.reader = root, reader
        root.title("PandaPro8K Studio 0.5.1  ·  2.4.2 / 1.4.2")
        root.configure(bg=BG)
        root.geometry("968x708" if root.winfo_screenheight() >= 800 else "948x650")
        root.minsize(920, 650)
        root.protocol("WM_DELETE_WINDOW", self.close)
        icon = fw.HERE / "data" / "studio.ico"
        if icon.is_file():
            root.iconbitmap(default=str(icon))
        self.start = None
        self.history = []
        self.inbox = queue.Queue()
        self.usb_queue = queue.Queue()
        self.usb_session = None
        self.usb_result = None
        self.usb_request = 0
        self.folder = fw.find_folder()
        self.paths = []
        self.available = {}
        self.status = ""
        self.modes = []
        header = box(root)
        header.pack(fill="x", padx=26, pady=(10, 0))
        logo = tk.Canvas(header, width=38, height=38, highlightthickness=0, bg=BG)
        logo.pack(side="left", padx=(0, 9))
        logo.create_oval(1, 1, 37, 37, fill=GREEN, outline="")
        logo.create_line(7, 20, 12, 20, 16, 11, 21, 27, 25, 17, 31, 17, width=3, fill=DARK)
        label(header, "PandaPro8K", 23, FG, True).pack(side="left")
        label(header, " Studio", 23, MUTED).pack(side="left")
        badge(header, "EXPERIMENTAL   /   0.5.1").pack(side="right")
        label(header, "GameSir G7 Pro 8K PC", 14, MUTED).pack(side="right", padx=15)
        nav = box(root)
        nav.pack(fill="x", padx=26, pady=(5, 0))
        self.pages = []
        for i, title in enumerate(["Input monitor", "Install HID", "Research", "Diagnostics"]):
            tab = box(nav)
            tab.pack(side="left", padx=(0, 26))
            navbutton = button(tab, title, lambda i=i: self.switch(i))
            navbutton.unbind("<Enter>")
            navbutton.unbind("<Leave>")
            navbutton.configure(bg=BG, activebackground=BG, activeforeground=GREEN,
                                font=("Segoe UI", -16, "bold"), padx=1, pady=7)
            navbutton.pack()
            line = box(tab, GREEN, height=3)
            line.pack(fill="x")
            self.modes.append((navbutton, line))
            self.pages.append(box(root))
        self.connection = label(nav, "Looking for controller…", 14, MUTED, True)
        self.connection.pack(side="right")
        box(root, LINE, height=1).pack(fill="x", padx=26)
        self.inputs(self.pages[0])
        self.firmware(self.pages[2])
        self.diagnostics(self.pages[3])
        self.installer = Installer(self, self.pages[1])
        self.switch(1)
        self.rescan()
        self.poll()
        self.tick()

    def switch(self, index):
        if self.installer.busy:
            return
        if index != 1 and self.installer.checked:
            self.installer.recovery("You left the review. Check the device again before writing.")
        for i, (tab, line) in enumerate(self.modes):
            tab.configure(fg=GREEN if i == index else MUTED)
            line.configure(bg=GREEN if i == index else BG)
            self.pages[i].pack_forget()
        self.pages[index].pack(fill="both", expand=True, padx=26, pady=(10, 8))
        if index in (2, 3):
            self.rescan()

    def inputs(self, page):
        top = box(page)
        top.pack(fill="x")
        self.help = label(top, "Looking for native HID input…", 14, MUTED)
        self.help.pack(side="left")
        self.run = button(top, "Start 10 s test", self.measure, True)
        self.run.pack(side="right")
        enable(self.run, False)
        self.track = box(page, LINE, height=3)
        self.track.pack(fill="x", pady=(6, 9))
        self.elapsed = box(self.track, GREEN)
        metrics = box(page)
        metrics.pack(fill="x")
        self.metrics = []
        for p, title, unit, color in zip(grid_cells(metrics, 3),
                ("USB reports", "Stick changes", "Median change interval"),
                ("/ sec", "/ sec", "ms"), (FG, GREEN, BLUE)):
            label(p, title, 14, MUTED, True).pack(anchor="w", padx=15, pady=(9, 0))
            value = label(p, "—", 29, color, True, True)
            value.pack(anchor="w", padx=(15, 7), pady=(2, 10), side="left")
            label(p, unit, 14, MUTED).pack(side="left", pady=(0, 5))
            self.metrics.append(value)

        controls = box(page)
        controls.pack(fill="x", pady=(9, 0))
        left, middle, right = grid_cells(controls, 3)
        self.sticks = [Stick(left, "Left", GREEN), Stick(right, "Right", BLUE)]
        title = box(middle)
        title.pack(fill="x", padx=13, pady=(12, 7))
        label(title, "Button check", 15, FG, True).pack(side="left")
        self.count = label(title, "0 / 20", 14, MUTED, True)
        self.count.pack(side="right")
        self.keys = {}
        for names in (monitor.EXTRAS, ("A", "B", "X", "Y"), ("LB", "RB", "L3", "R3"),
                      ("Up", "Down", "Left", "Right"), ("View", "Menu", "Home", "Capture")):
            row = box(middle)
            row.pack(fill="x", padx=10, pady=2)
            for i, name in enumerate(names):
                row.columnconfigure(i, weight=1, uniform="key")
                k = label(row, name, 13, MUTED, True, width=1)
                k.configure(anchor="center", bg=BUTTON, pady=4)
                k.grid(row=0, column=i, sticky="ew", padx=2)
                self.keys[name] = k
        label(middle, "Green = held     •     Blue = seen", 13, MUTED).pack(pady=(5, 10))

        bottom = box(page)
        bottom.pack(fill="x", pady=(7, 5))
        label(bottom, "Test results", 16, FG, True).pack(side="left")
        self.save = button(bottom, "Save CSV", self.csv)
        self.save.pack(side="right")
        self.save.configure(pady=4, state="disabled")
        self.link_info = label(bottom, "", 13, MUTED)
        self.link_info.pack(side="right", padx=14)
        self.results = box(page, PANEL)
        self.results.pack(fill="both", expand=True)
        self.summary = label(self.results, "Run a test while moving both sticks. Press L4, R4, L5 and R5 one at a time.", 14, MUTED)
        self.summary.pack(anchor="w", padx=15, pady=12)
        label(page, "A change counts when any axis value differs from the last report. Still sticks can read zero.", 13, MUTED).pack(anchor="w", pady=(8, 0))

    def firmware(self, page):
        row = box(page)
        row.pack(fill="x")
        self.packages_title = label(row, "GameSir Connect packages", 19, FG, True)
        self.packages_title.pack(side="left")
        button(row, "Rescan", self.rescan).pack(side="right")
        button(row, "Choose folder", self.choose).pack(side="right", padx=8)
        self.location = label(page, size=13, color=MUTED, mono=True)
        self.location.pack(fill="x", pady=(3, 9))
        cards = box(page)
        cards.pack(fill="x")
        self.variants, self.log, self.select, self.checks = {}, {}, {}, {}
        for kind, p in zip(fw.TARGETS, grid_cells(cards, 2)):
            top = box(p)
            top.pack(fill="x", padx=16, pady=(13, 8))
            title = "Controller" if kind == "controller" else "Wireless receiver"
            label(top, title, 17, FG, True).pack(side="left")
            badge(top, "Files   " + fw.TARGETS[kind][1]).pack(side="right")
            desc = ("Changes the radio timer and wired report check" if kind == "controller"
                    else "Changes the rate limit and source of stick values")
            label(p, desc, 14, MUTED).pack(anchor="w", padx=16, pady=(0, 10))
            for variant, text in [("Key", "Key  ·  identification only"), ("No_Key", "No_Key  ·  offline port")]:
                r = box(p)
                r.pack(fill="x", padx=16, pady=2)
                label(r, text, 14).pack(side="left")
                v = label(r, size=14, color=MUTED, bold=True)
                v.pack(side="right")
                self.variants[kind, variant] = v
            box(p, LINE, height=1).pack(fill="x", padx=16, pady=9)
            log = label(p, size=13, color=MUTED)
            log.pack(anchor="w", padx=16)
            self.log[kind] = log
            var = self.select[kind] = tk.BooleanVar()
            cb = tk.Checkbutton(p, text="Include No_Key research copies", bg=PANEL,
                                selectcolor=BG, fg=GREEN, activebackground=PANEL,
                                activeforeground=FG, disabledforeground=OFF,
                                font=("Segoe UI", -14, "bold"), variable=var, command=self.selection,
                                highlightthickness=0, bd=0, cursor="hand2")
            cb.pack(anchor="w", padx=13, pady=(8, 13))
            self.checks[kind] = cb

        warning = box(page, WARM)
        warning.pack(fill="x", pady=(9, 0))
        self.warning = label(warning, size=15, color=AMBER, bold=True)
        self.warning.pack(anchor="w", padx=16, pady=(10, 3))
        label(warning, "Do not flash research files or substitute No_Key for Key. This tab only exports files.\n"
              "History comes from Connect logs on this PC. It may refer to another unit. See Diagnostics for details.",
              14, FG).pack(anchor="w", padx=16, pady=(0, 11))
        action = box(page)
        action.pack(fill="x", pady=9)
        self.make = button(action, "Export research copies", self.export, True)
        self.make.pack(side="right")
        self.hint = label(action, size=14, color=MUTED)
        self.hint.pack(side="left")
        box(page, LINE, height=1).pack(fill="x")
        release = box(page)
        release.pack(fill="x", pady=(8, 0))
        self.check_feed = button(release, "Check GameSir release", self.latest)
        self.check_feed.pack(side="right")
        self.feed = label(release, "Checked build   /   Connect " + fw.CHECKED + "   •   Controller 2.4.2   •   Receiver 1.4.2", 14, FG, True)
        self.feed.pack(side="left")
        label(page, "The optional check reads GameSir’s release metadata. No files, device IDs or logs are uploaded.", 13, MUTED).pack(anchor="w", pady=(4, 0))

    def diagnostics(self, page):
        top = box(page)
        top.pack(fill="x", pady=(0, 9))
        label(top, "Compatibility report", 19, FG, True).pack(side="left")
        button(top, "Save report", self.save_report).pack(side="right")
        button(top, "Refresh", self.rescan).pack(side="right", padx=8)
        panel = box(page, PANEL)
        panel.pack(fill="both", expand=True)
        self.details = tk.Text(panel, height=8, bg=PANEL, fg=FG, relief="flat", bd=0, padx=14, pady=12,
                               font=("Consolas", -14), wrap="word", highlightthickness=0, state="disabled",
                               selectbackground=ACTIVE, selectforeground=FG, cursor="arrow")
        scroll = tk.Scrollbar(panel, command=self.details.yview, width=14)
        scroll.pack(side="right", fill="y")
        self.details.configure(yscrollcommand=scroll.set)
        self.details.pack(fill="both", expand=True)
        label(page, "The report omits paths, device IDs, raw logs and timestamps. It stays on this PC.",
              13, MUTED).pack(anchor="w", pady=(6, 14))
        bottom = box(page, PANEL)
        bottom.pack(fill="x")
        button(bottom, "Identify file", self.identify).pack(side="right", padx=15, pady=13)
        self.file_label = label(bottom, "Check a firmware file by SHA-256, even if it was renamed.", 14, FG, True)
        self.file_label.pack(anchor="w", padx=15, pady=(12, 1))
        self.file_note = label(bottom, "Matches recorded files only. No upload or installation.", 13, MUTED)
        self.file_note.pack(anchor="w", padx=15, pady=(0, 10))

    def identify(self):
        name = filedialog.askopenfilename(parent=self.root, title="Identify a local firmware file",
                 filetypes=[("Firmware packages", "*.ufw *.research"), ("All files", "*.*")])
        if not name:
            return
        try:
            part = fw.identify(Path(name))
        except OSError as error:
            messagebox.showerror("Cannot read file", str(error), parent=self.root)
            return
        if part:
            text = f"{part['component'].title()}  {part['version']}   /   {part['variant']}   /   {part['target']}"
            note = "SHA-256 match only. Hardware compatibility remains unverified."
        else:
            text, note = "Unrecognized file", "No exact match in the local catalog. Do not flash this file."
        self.file_label.configure(text=text, fg=FG if part else AMBER)
        self.file_note.configure(text=note)

    def show_report(self):
        self.report = fw.report(self.version, self.available, self.logs, self.history)
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("1.0", self.report)
        self.details.configure(state="disabled")
        self.details.yview_moveto(0)

    def save_report(self):
        dest = filedialog.asksaveasfilename(parent=self.root, defaultextension=".txt",
                    filetypes=[("Text", "*.txt")], initialfile="PandaPro8K-report.txt")
        if dest:
            try:
                path = Path(dest)
                if path.suffix.lower() != ".txt":
                    raise ValueError("Choose a .txt file.")
                path.write_text(self.report, encoding="utf-8")
            except (ValueError, OSError) as exc:
                messagebox.showerror("Cannot save report", str(exc), parent=self.root)

    def choose(self):
        folder = filedialog.askdirectory(parent=self.root, title="Select the folder containing GameSir .ufw files",
                                         initialdir=str(self.folder if self.folder.exists() else Path.home()))
        if folder:
            self.folder = Path(folder)
            self.rescan()

    def rescan(self):
        folder = str(self.folder)
        version = self.version = fw.connect_version(self.folder)
        self.packages_title.configure(text=f"GameSir Connect {version}   /   Local packages" if version
                                      else "Local firmware packages")
        self.location.configure(text=folder if len(folder) <= 100 else "…" + folder[-99:])
        logs = self.logs = fw.history()
        self.available = fw.packages(self.folder)
        for kind, files in self.available.items():
            for variant, state in files.items():
                self.variants[kind, variant].configure(text="Hash match" if state == "Verified" else state,
                                                       fg=GREEN if state == "Verified" else AMBER)
            event = logs.get(kind)
            msg = "Connect history unavailable for this component"
            if event:
                msg = f"{event['version']} {event['variant']}  ·  {fw.EVIDENCE[event['status']]}  ·  {event['time'][:10]}"
            self.log[kind].configure(text=msg)
            self.select[kind].set(False)
            self.checks[kind].configure(state="normal" if files["No_Key"] == "Verified" else "disabled")
        key = any(e["variant"] == "Key" for e in logs.values())
        self.warning.configure(text="Key firmware in Connect history   /   No_Key exports are for research only" if key
                               else "Experimental No_Key port   /   Hardware compatibility unknown")
        self.show_report()
        self.selection()

    def selected(self):
        return [kind for kind, value in self.select.items() if value.get()]

    def selection(self):
        selected = self.selected()
        if selected:
            msg = "Saves verified stock and modified files, plus a checksum report."
        elif any(row["No_Key"] == "Verified" for row in self.available.values()):
            msg = "Check a verified No_Key file above to export a local copy."
        else:
            msg = "No exact source match. Choose the Connect dfu\\packages folder."
        self.hint.configure(text=msg)
        enable(self.make, bool(selected))

    def export(self):
        kinds = self.selected()
        if not kinds or not messagebox.askokcancel("Experimental files only", fw.WARNING +
                "\nSave offline research copies?", default="cancel", parent=self.root):
            return
        parent = filedialog.askdirectory(parent=self.root, title="Save a new research folder", initialdir=str(Path.home()))
        if not parent:
            return
        try:
            destination = fw.export(self.folder, Path(parent), kinds)
        except (ValueError, OSError) as exc:
            messagebox.showerror("Could not export", str(exc), parent=self.root)
            self.rescan()
            return
        self.rescan()
        messagebox.showinfo("Verified research copies", f"Saved files to\n{destination}\n\nNo device changes were made.", parent=self.root)

    def latest(self):
        self.check_feed.configure(state="disabled")
        self.feed.configure(text="Reading the GameSir Connect release feed…", fg=MUTED)

        def task():
            try:
                version, exact = fw.latest()
                text = (f"Connect {version} matches the checked build  ·  Controller 2.4.2  /  Receiver 1.4.2"
                        if exact else f"Connect {version} is unverified. Bundled firmware versions are unknown.")
                self.inbox.put((text, GREEN if exact else AMBER))
            except (ValueError, OSError):
                self.inbox.put(("Could not verify the release. Local file checks still work.", AMBER))
        threading.Thread(target=task, daemon=True).start()

    def poll(self):
        # Only enumerate paths when no reports are arriving. No feature/output requests.
        if not self.reader.snapshot()["connected"]:
            try:
                self.paths = list(hid.paths())
            except OSError:
                self.paths = []
        self.root.after(1200, self.poll)

    def measure(self):
        if self.start:
            self.start = None
            self.status = "Test canceled."
            return
        state = self.reader.snapshot()
        if state["connected"]:
            self.start = monitor.TimedTest(state)
            self.status = ""

    def usb_status(self, state):
        session = (state["session"], state["device"]["revision"]) if state["connected"] else None
        if self.usb_session != session:
            self.usb_session = session
            self.usb_request += 1
            self.usb_result = None
            if session is not None:
                def probe(request, revision):
                    info = monitor.usb_details(query_connection, revision)
                    self.usb_queue.put((request, info))
                threading.Thread(target=probe, args=(self.usb_request, session[1]), daemon=True).start()
        while True:
            try:
                request, result = self.usb_queue.get_nowait()
            except queue.Empty:
                break
            if request == self.usb_request:
                self.usb_result = result
        if session is None:
            return ""
        if self.usb_result is None:
            return "Checking USB speed…"
        speed, interval = self.usb_result
        if speed == "Unknown":
            return "USB speed unavailable"
        title = f"USB {speed.lower()} speed"
        if interval != "Unknown":
            title += f"    ·    {interval} ms input endpoint interval"
        return title

    def csv(self):
        dest = filedialog.asksaveasfilename(parent=self.root, defaultextension=".csv",
                    filetypes=[("CSV", "*.csv")], initialfile="PandaPro8K-input.csv")
        if dest:
            try:
                if Path(dest).suffix.lower() != ".csv":
                    messagebox.showerror("Invalid filename", "Choose a .csv file.", parent=self.root)
                    return
                with open(dest, "w", newline="", encoding="utf-8-sig") as f:
                    writer = csv.writer(f)
                    writer.writerow(monitor.HEADERS)
                    writer.writerows(self.history)
            except OSError as exc:
                messagebox.showerror("Could not save results", str(exc), parent=self.root)

    def tick(self):
        try:
            msg, color = self.inbox.get_nowait()
            self.feed.configure(text=msg, fg=color)
            self.check_feed.configure(state="normal")
        except queue.Empty:
            pass
        s = self.reader.snapshot()
        live = s["connected"]
        self.link_info.configure(text=self.usb_status(s))
        if live:
            desc = "  ·  ".join((*monitor.transport(s), "Native HID"))
            help_text = "Move both sticks continuously to measure fresh input."
        else:
            desc, help_text = monitor.waiting(self.paths, s["status"])
        self.installer.observe(s)
        guide = self.installer
        phase = guide.stage if self.pages[1].winfo_ismapped() else ""
        notice = {"setup": "Checking setup…", "inspect": "Checking recovery…",
                  "write": "Writing   ·   Stay connected", "failed": "Write unconfirmed",
                  "review": "Recovery verified", "recovery": "Waiting for device check"}.get(phase)
        self.connection.configure(text=notice or desc, fg=BLUE if notice else GREEN if live else AMBER)
        elapsed = 0
        if self.start:
            try:
                elapsed, result, help_text = self.start.update(s)
                if result:
                    self.start = None
                    result += self.usb_result or monitor.UNKNOWN
                    self.history.append(result)
                    self.show_report()
                    self.status = ("No stick movement recorded. Move the sticks during the next test."
                                   if result[5] == "0.0" else "Test complete. Save CSV to keep all results.")
                    self.save.configure(state="normal")
                    self.summary.configure(text="\n".join(
                        f"{r[0]}    {r[1]} {r[2]}    ·    {r[4]} reports/s    ·    {r[5]} changes/s    ·    Extras  {r[6]}"
                        for r in reversed(self.history[-2:])), fg=FG)
                    self.summary.pack_configure(pady=7)
            except ValueError as exc:
                self.status = str(exc)
                self.start = None
        if self.start:
            self.elapsed.place(x=0, y=0, relwidth=elapsed / monitor.SECONDS, relheight=1)
        else:
            self.elapsed.place_forget()
            if live and self.status:
                help_text = self.status
        self.help.configure(text=help_text)
        self.run.configure(text="Cancel test" if self.start else "Start 10 s test")
        enable(self.run, live)
        values = [s["reports_last_second"], s["changes_last_second"], s["median_fresh_ms"]]
        for i, (widget, value) in enumerate(zip(self.metrics, values)):
            valid = live and value is not None
            text = (f"{value:.3f}" if i == 2 else f"{value:,}") if valid else "—"
            widget.configure(text=text)
        for i, stick in enumerate(self.sticks):
            if live:
                stick.set(*s["axes"][i*2:i*2+2], s["triggers"][i])
            else:
                stick.set(None, None, None)
        pressed = 0
        for name, key in self.keys.items():
            seen = live and s["presses"][name] > 0
            pressed += int(seen)
            bg, fg = (GREEN, DARK) if name in s["buttons"] else (BLUE, BG) if seen else (BUTTON, MUTED)
            key.configure(bg=bg, fg=fg)
        self.count.configure(text=f"{pressed} / 20")
        self.root.after(50 if live else 250, self.tick)

    def close(self):
        if self.installer.busy:
            messagebox.showwarning("Operation in progress", "Keep Studio open and the device connected until the check or write finishes.", parent=self.root)
            return
        self.reader.stop.set()
        self.root.destroy()


def main():
    ctypes.windll.user32.SetProcessDPIAware()
    root = tk.Tk()
    reader = Reader()
    app = Studio(root, reader)
    reader.thread.start()
    try:
        root.mainloop()
    finally:
        reader.stop.set()
        reader.thread.join(timeout=1)


if __name__ == "__main__":
    main()
