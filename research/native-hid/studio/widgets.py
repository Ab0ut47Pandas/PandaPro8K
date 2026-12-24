import tkinter as tk

BG = "#0d1119"
PANEL = "#171f2b"
LINE = "#2b384a"
FG = "#f2f6fd"
MUTED = "#a3b2c6"
GREEN = "#7de6bd"
BLUE = "#97b9ff"
AMBER = "#ffcb86"
WARM = "#302820"
DARK = "#10241c"
BUTTON = "#28364a"
ACTIVE = "#354962"
OFF = "#72839a"


def box(parent, color=None, **kw):
    return tk.Frame(parent, bg=color or parent["bg"], **kw)


def label(parent, text="", size=14, color=FG, bold=False, mono=False, **kw):
    family = "Consolas" if mono else "Segoe UI"
    font = (family, -size, "bold" if bold else "normal")
    return tk.Label(parent, text=text, bg=parent["bg"], fg=color, padx=0, pady=0,
                    font=font, anchor="w", justify="left", **kw)


def button(parent, text, command, primary=False):
    bg, hover, fg = (GREEN, "#a5f4d5", DARK) if primary else (BUTTON, ACTIVE, FG)
    b = tk.Button(parent, text=text, command=command, relief="flat", bd=0, cursor="hand2",
                  bg=bg, fg=fg, activebackground=hover, activeforeground=fg,
                  disabledforeground=OFF, font=("Segoe UI", -14, "bold"),
                  padx=16, pady=8, highlightthickness=0)
    b.bind("<Enter>", lambda _: b.configure(bg=hover) if b["state"] == "normal" else None)
    b.bind("<Leave>", lambda _: b.configure(bg=bg) if b["state"] == "normal" else None)
    return b


def enable(widget, enabled):
    widget.configure(state="normal" if enabled else "disabled", bg=GREEN if enabled else BUTTON,
                     cursor="hand2" if enabled else "arrow")


def grid_cells(parent, count, gap=6):
    items = []
    for i in range(count):
        parent.columnconfigure(i, weight=1, uniform="col")
        item = box(parent, PANEL)
        item.grid(row=0, column=i, sticky="nsew", padx=(gap if i else 0, gap if i < count-1 else 0))
        items.append(item)
    return items


def badge(parent, text):
    b = label(parent, text, 12, GREEN, True)
    b.configure(padx=10, pady=5, bg="#15332d")
    return b
