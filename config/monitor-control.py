#!/usr/bin/python
"""Configure and control one verified DDC/CI monitor from i3blocks."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
from time import monotonic
import tkinter as tk
from tkinter import messagebox, ttk

STATE = Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state") / "monitor-control.json"
FEATURES = {"10": "Brightness", "12": "Contrast"}
ERRORS = (OSError, ValueError, subprocess.SubprocessError, KeyError, TypeError)


def ddc(*args):
    result = subprocess.run(
        ["ddcutil", *args], capture_output=True, text=True, timeout=12,
        env={**os.environ, "LC_ALL": "C"},
    )
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()
        raise ValueError(detail[:320] or "Check the cable and DDC/CI setting.")
    return result.stdout


def selector(monitor):
    brand, model, serial = monitor.split(":", 2)
    if not (brand and model and serial.strip()):
        raise ValueError("A monitor with an EDID serial number is required.")
    return [f"--mfg={brand}", f"--model={model}", f"--sn={serial}"]


def read_levels(monitor):
    output = ddc(*selector(monitor), "getvcp", *FEATURES, "--terse")
    levels = {}
    limits = {}
    for code, value, maximum in re.findall(r"VCP (10|12) C (\d+) (\d+)", output):
        levels[code], limits[code] = int(value), int(maximum)
    if levels.keys() != FEATURES.keys() or any(
        not 0 <= levels[k] <= limits[k] or not limits[k] for k in FEATURES
    ):
        raise ValueError("Cannot read both brightness and contrast. Check DDC/CI in ddcui.")
    return levels, limits


def save(monitor, levels):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    temp = STATE.with_suffix(".tmp")
    temp.write_text(json.dumps({"monitor": monitor, "default": levels}) + "\n")
    temp.replace(STATE)


def setup():
    output = ddc("detect", "--brief")
    monitors = re.findall(r"^\s*Monitor:[ \t]+(.+)$", output, re.M)
    if not monitors:
        raise ValueError("No DDC/CI monitor found. Check ddcui.")
    for index, name in enumerate(monitors, 1):
        print(f"{index}. {name}")
    choice = input("Monitor number to enable (Enter cancels) > ").strip()
    if not choice.isdecimal() or not 1 <= int(choice) <= len(monitors):
        sys.exit("No monitor selected.")
    monitor = monitors[int(choice) - 1]
    if monitors.count(monitor) > 1:
        raise ValueError("Multiple displays have the same identifier.")
    levels, _ = read_levels(monitor)
    if not STATE.exists() or json.loads(STATE.read_text())["monitor"] != monitor:
        save(monitor, levels)
    print(f"Verified {monitor} · brightness {levels['10']} · contrast {levels['12']}")


def bar_bounds(x, y, screen_width):
    """Find the top dock under the original i3blocks click."""
    try:
        tree = json.loads(subprocess.check_output(["i3-msg", "-t", "get_tree"], timeout=1))
        for output in tree["nodes"]:
            for node in output["nodes"]:
                if node["name"] != "topdock":
                    continue
                rect = node["rect"]
                left, top = rect["x"], rect["y"]
                right, bottom = left + rect["width"], top + rect["height"]
                if left <= x < right and top <= y < bottom:
                    return left, right, bottom
    except ERRORS:
        pass
    return 0, screen_width, y + 1


def popup(root):
    px, py = root.winfo_pointerxy()
    x = int(os.getenv("BLOCK_X") or px)
    y = int(os.getenv("BLOCK_Y") or py)
    left, right, bottom = bar_bounds(x, y, root.winfo_screenwidth())
    state = json.loads(STATE.read_text())
    monitor, default = state["monitor"], state["default"]
    current, limits = read_levels(monitor)
    root.title("Monitor controls")
    root.overrideredirect(True)
    root.attributes("-type", "popup_menu")
    base, overlay, text = "#191724", "#26233a", "#e0def4"
    iris, gold = "#c4a7e7", "#f6c177"
    font = ("Noto Sans", 10)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TFrame", background=base)
    style.configure("TLabel", background=base, foreground=text, font=font)
    style.configure("TButton", background=overlay, foreground=text, font=font,
                    borderwidth=0, padding=(9, 5), relief="flat")
    style.map("TButton", background=[("pressed", "#31748f"), ("active", "#524f67")])
    root.configure(background=overlay)
    panel = ttk.Frame(root, padding=(14, 10, 14, 14))
    panel.pack(padx=1, pady=(0, 1))
    ttk.Label(panel, text=monitor.split(":")[1], foreground=gold,
              font=(*font, "bold")).pack(anchor="w")
    values = {}
    pending = None
    confirming = False
    dragging = False
    status = tk.StringVar()

    def activity(*_):
        nonlocal last_activity
        last_activity = monotonic()

    def show_default(label="Default"):
        status.set(f"{label}     Brightness {default['10']}     Contrast {default['12']}")

    def confirm_save():
        nonlocal confirming
        confirming = True
        try:
            return messagebox.askyesno(
                "Save as default?",
                f"Replace your saved default with brightness {current['10']} "
                f"and contrast {current['12']}?",
                parent=root, default=messagebox.NO,
            )
        finally:
            confirming = False
            activity()
            root.focus_force()

    def apply(save_default=False):
        nonlocal pending, current, default
        if pending:
            root.after_cancel(pending)
            pending = None
        try:
            wanted = {k: v.get() for k, v in values.items()}
            changes = []
            for key, value in wanted.items():
                if current.get(key) != value:
                    changes.extend([key, str(value)])
            if changes:
                current = {}
                ddc(*selector(monitor), "setvcp", *changes)
            if changes or save_default:
                current, _ = read_levels(monitor)
                if current != wanted:
                    raise ValueError("Monitor values changed. Reopen controls to refresh.")
            if save_default:
                if not confirm_save():
                    show_default()
                    return True
                save(monitor, current)
                default = current.copy()
            show_default("Saved" if save_default else "Default")
            return True
        except ERRORS as error:
            status.set(f"Could not apply settings. {error}")
            return False

    def start_drag(event):
        nonlocal dragging, pending
        dragging = True
        if pending:
            root.after_cancel(pending)
            pending = None

    def release(event):
        nonlocal dragging
        if dragging:
            dragging = False
            apply()
        activity()

    def schedule(*_):
        nonlocal pending
        if dragging:
            return
        if pending:
            root.after_cancel(pending)
        pending = root.after(300, apply)

    for key, label in FEATURES.items():
        values[key] = tk.IntVar(value=current[key])
        line = ttk.Frame(panel)
        line.pack(fill="x", pady=(9, 0))
        ttk.Label(line, text=label).pack(side="left")
        ttk.Label(line, textvariable=values[key], foreground=iris).pack(side="right")
        slider = tk.Scale(panel, orient="horizontal", length=340, showvalue=False,
                          bg=iris, fg=text, troughcolor=overlay, activebackground=iris,
                          sliderlength=16, width=12, relief="flat", sliderrelief="flat",
                          borderwidth=0,
                          to=limits[key], variable=values[key], highlightthickness=0)
        slider.pack(fill="x", pady=(4, 0))
        slider.bind("<ButtonPress-1>", start_drag)
        slider.bind("<ButtonPress-2>", start_drag)
        values[key].trace_add("write", schedule)

    def restore():
        current.clear()  # Reapply both values even after changes via the monitor menu.
        for key in FEATURES:
            values[key].set(default[key])
        if apply():
            show_default("Restored")

    def close(*_):
        if not pending or apply():
            root.destroy()

    show_default()
    ttk.Label(panel, textvariable=status, wraplength=340).pack(anchor="w", pady=14)
    ttk.Button(panel, text="Restore default", command=restore).pack(side="left", padx=(0, 6))
    ttk.Button(panel, text="Close", command=close).pack(side="right", padx=(10, 0))
    ttk.Button(panel, text="Save as default", command=lambda: apply(True)).pack(side="right")
    root.protocol("WM_DELETE_WINDOW", close)
    root.bind("<Escape>", close)
    root.update_idletasks()
    width = root.winfo_reqwidth()
    start = max(left, min(x - width // 2, right - width))
    root.geometry(f"+{start}+{bottom}")
    root.deiconify()
    root.wait_visibility()
    root.focus_force()
    last_activity = monotonic()
    root.bind("<ButtonPress>", activity)
    root.bind("<ButtonRelease-1>", release)
    root.bind("<ButtonRelease-2>", release)
    root.bind("<KeyPress>", activity)

    # Tk can miss FocusOut after a modal confirmation on X11.
    def dismiss_if_inactive():
        if confirming or dragging or (root.focus_displayof() and monotonic() - last_activity < 10):
            root.after(150, dismiss_if_inactive)
        else:
            close()

    root.after(150, dismiss_if_inactive)


if __name__ == "__main__":
    if sys.argv[1:] == ["--setup"]:
        try:
            setup()
        except ERRORS as error:
            sys.exit(f"Monitor setup failed. {error}")
    else:
        window = tk.Tk()
        window.withdraw()
        try:
            popup(window)
        except ERRORS as error:
            messagebox.showerror("Monitor unavailable", str(error))
            sys.exit(1)
        window.mainloop()
