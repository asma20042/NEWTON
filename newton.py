"""NEWTON — personal settings, ambient display, tray and offline voice."""
import json
from collections import OrderedDict
import os
import tempfile
from pathlib import Path
import ctypes
import sys
import threading
import math
import queue
import random
import time
import tkinter as tk
from tkinter import messagebox
from voice_service import VoiceService
from security import interactive_desktop, claim_instance

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageTk
except ImportError:
    Image = ImageDraw = ImageFilter = ImageTk = None

APP_VERSION = "1.0.0-rc.1"
ICON_PATH = Path(__file__).resolve().parent / "NEWTON.ico"

def set_window_icon(root):
    """Use the original NEWTON icon, without affecting app behavior if missing."""
    if sys.platform == "win32":
        try:
            root.iconbitmap(default=str(ICON_PATH))
            root.iconbitmap(str(ICON_PATH))
            return
        except (tk.TclError, OSError):
            pass
    if Image is not None:
        try:
            with Image.open(ICON_PATH) as icon:
                picture = ImageTk.PhotoImage(icon.convert("RGBA"), master=root)
            root.iconphoto(True, picture)
            root._newton_icon = picture
        except (tk.TclError, OSError):
            pass


BG = "#000000"
EYE = "#ffffff"
EYE_ASPECT = 2.0
EYE_SPACING = 2.42
FG = "#f5f5f5"
MUTED = "#87919a"
EXPRESSIONS = {
    # height scales, width scale, left/right vertical offsets
    "idle": (1, 1, 1, 0, 0), "curious": (.76, 1.12, 1, 3, -4),
    "happy": (.55, .55, 1.15, -1, -1), "listening": (1.1, 1.1, 1.05, 0, 0),
    "thinking": (.60, .96, 1, 3, -4), "speaking": (1, 1, 1, 0, 0),
    "surprised": (1.28, 1.28, 1.13, -3, -3), "sleepy": (.45, .45, .95, 0, 0),
    "sleeping": (.07, .07, .9, 0, 0),
    "playful": (.54, .54, 1.10, -3, -3),
    "comfort": (.68, .68, .96, 4, 4),
    "excited": (1.16, 1.16, 1.08, -4, -4),
    "shy": (.73, .73, .93, 4, 4),
    "confused": (.76, 1.05, 1.0, 3, -5),
    "calm": (.92, .92, 1.0, 0, 0)
}

IDLE_SECONDS = 60
DEFAULT_SETTINGS = {"eye_size": 100, "glow": 100, "idle_seconds": 60,
                    "ambient_mode": "off", "local_ai": False}
SETTINGS_PATH = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "NEWTON" / "settings.json"

def sanitize_settings(raw):
    result = DEFAULT_SETTINGS.copy()
    if not isinstance(raw, dict):
        return result
    for key, low, high in (("eye_size", 65, 160), ("glow", 0, 150),
                           ("idle_seconds", 15, 300)):
        value = raw.get(key)
        if type(value) is int:
            result[key] = max(low, min(high, value))
    if raw.get("ambient_mode") in ("off", "charging", "idle"):
        result["ambient_mode"] = raw["ambient_mode"]
    if type(raw.get("local_ai")) is bool:
        result["local_ai"] = raw["local_ai"]
    return result

def load_settings(path=SETTINGS_PATH):
    try:
        if path.stat().st_size > 16384:
            return DEFAULT_SETTINGS.copy()
        return sanitize_settings(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        return DEFAULT_SETTINGS.copy()

def save_settings(settings, path=SETTINGS_PATH):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Unique temporary file; do not follow a predictable temporary symlink.
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix="settings-", suffix=".tmp", delete=False) as f:
        temporary = Path(f.name)
        json.dump(sanitize_settings(settings), f, indent=2)
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class LastInputInfo(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint32), ("dwTime", ctypes.c_uint32)]

class PowerStatus(ctypes.Structure):
    _fields_ = [
        ("ACLineStatus", ctypes.c_ubyte),
        ("BatteryFlag", ctypes.c_ubyte),
        ("BatteryLifePercent", ctypes.c_ubyte),
        ("SystemStatusFlag", ctypes.c_ubyte),
        ("BatteryLifeTime", ctypes.c_uint32),
        ("BatteryFullLifeTime", ctypes.c_uint32),
    ]

def windows_activity():
    """Return seconds since input, last-input tick, and AC power state."""
    if sys.platform != "win32":
        return None
    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        info = LastInputInfo()
        info.cbSize = ctypes.sizeof(info)
        user32.GetLastInputInfo.argtypes = [ctypes.POINTER(LastInputInfo)]
        user32.GetLastInputInfo.restype = ctypes.c_int
        if not user32.GetLastInputInfo(ctypes.byref(info)):
            return None
        kernel32.GetTickCount.argtypes = []
        kernel32.GetTickCount.restype = ctypes.c_uint32
        elapsed = (kernel32.GetTickCount() - info.dwTime) & 0xffffffff
        if elapsed > 0x7fffffff:
            return None
        power = PowerStatus()
        kernel32.GetSystemPowerStatus.argtypes = [ctypes.POINTER(PowerStatus)]
        kernel32.GetSystemPowerStatus.restype = ctypes.c_int
        ac = None
        if kernel32.GetSystemPowerStatus(ctypes.byref(power)):
            ac = {0: False, 1: True}.get(power.ACLineStatus)
        return elapsed / 1000, info.dwTime, ac
    except (OSError, AttributeError):
        return None

def ambient_action(mode, snapshot, full, auto_tick, blocked_tick, idle_seconds=IDLE_SECONDS):
    """Pure policy: enter or exit only on appropriate power/input state."""
    if snapshot is None:
        return "exit" if auto_tick is not None else None
    idle, last_tick, ac = snapshot
    permitted = mode == "idle" or (mode == "charging" and ac is True)
    if auto_tick is not None:
        if not permitted or last_tick != auto_tick:
            return "exit"
    elif permitted and not full and last_tick != blocked_tick and idle >= idle_seconds:
        return "enter"
    return None


def render_eye(width, height, glow):
    """Render a continuous capsule mask at 4x resolution, then antialias.
    The blur is a real Gaussian falloff rather than stacked outlines.
    """
    width, height = max(1, min(200, int(width))), max(1, min(440, int(height)))
    strength = max(0.0, min(1.5, glow / 100))
    openness = min(1.0, height / width)
    sigma = max(1.0, width * .145) * math.sqrt(openness)
    pad = max(3, math.ceil(sigma * 3.5))
    ss = 4
    dimensions = ((width + 2 * pad) * ss, (height + 2 * pad) * ss)
    mask = Image.new("L", dimensions, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle(
        (pad * ss, pad * ss, (pad + width) * ss - 1, (pad + height) * ss - 1),
        radius=min(width, height) * ss / 2,
        fill=255,
    )
    if strength:
        halo = mask.filter(ImageFilter.GaussianBlur(sigma * ss))
        halo = halo.point(lambda value: min(255, round(value * .26 * strength * openness)))
    else:
        halo = Image.new("L", dimensions, 0)
    # Both the glow and the opaque white eye share the same exact smooth shape.
    raster = Image.composite(Image.new("L", dimensions, 255), halo, mask)
    return raster.resize((width + 2 * pad, height + 2 * pad),
                         Image.Resampling.LANCZOS).convert("RGB")


class Newton:
    def __init__(self, root):
        self.root = root
        self.settings = load_settings()
        self.settings_window = None
        self.eye_cache = OrderedDict()
        set_window_icon(root)
        root.title(f"NEWTON — v{APP_VERSION}")
        root.geometry("1000x660")
        root.minsize(880, 370)
        root.configure(bg=BG)
        self.events = queue.Queue()
        self.tray_events = queue.Queue()
        self.tray_icon = None
        self.tray_ready = False
        self.tray_image_off = None
        self.tray_image_on = None
        self.voice = VoiceService(self.events)
        self.expression = "idle"
        self.expression_started = time.monotonic()
        self.current = [1., 1., 1., 0., 0.]
        self.gaze = [0., 0.]
        self.target_gaze = [0., 0.]
        self.last_input = time.monotonic()
        self.blink_at = self.last_input + random.uniform(3, 6)
        self.blink_until = 0
        self.glance_at = self.last_input + 4
        self.revert_at = 0
        self.full = False
        self.ambient_mode = self.settings["ambient_mode"]
        self.ambient_tick = None
        self.ambient_blocked_tick = None
        self.ambient_previous_state = "normal"
        self.ambient_previous_topmost = False
        self.ambient_next_check = 0.0
        self.desktop_next_check = 0.0
        self.desktop_available = True
        self.voice_active = False
        self.voice_starting = False
        self.voice_held = False
        self.error = False
        self.closed = False
        self.auto = tk.BooleanVar(value=True)
        self.status = tk.StringVar(value="MICROPHONE OFF")
        self.reply = tk.StringVar(value="Enable microphone to begin. No audio leaves your PC.")
        self.top = tk.Frame(root, bg=BG)
        self.top.pack(fill="x", padx=24, pady=17)
        tk.Label(self.top, text="N E W T O N", fg=FG, bg=BG, font=("Segoe UI", 13, "bold")).pack(side="left")
        tk.Label(self.top, text=f"RELEASE CANDIDATE  /  {APP_VERSION}", fg=MUTED, bg=BG, font=("Segoe UI", 9)).pack(side="right")
        self.bottom = tk.Frame(root, bg=BG)
        self.bottom.pack(side="bottom", fill="x", padx=20, pady=16)
        self.controls = tk.Frame(self.bottom, bg=BG)
        self.controls.pack()
        self.mic_button = self.button("Enable microphone", self.toggle_mic)
        self.full_button = self.button("Fullscreen", self.toggle_full)
        mode_labels = {"off": "Auto: OFF", "charging": "Auto: Charging", "idle": "Auto: Idle"}
        self.auto_button = self.button(mode_labels[self.ambient_mode], self.cycle_ambient)
        self.button("Demo expression", self.demo)
        self.tray_button = self.button("Hide to tray", self.hide_to_tray)
        self.tray_button.configure(state="disabled")
        self.button("Settings", self.open_settings)
        tk.Label(self.bottom, textvariable=self.reply, fg=MUTED, bg=BG, wraplength=680, font=("Segoe UI", 10)).pack(pady=(13,0))
        self.canvas = tk.Canvas(root, bg=BG, bd=0, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Motion>", self.pointer)
        self.canvas.bind("<Leave>", self.leave)
        self.canvas.bind("<Button-1>", self.click)
        root.bind("<Escape>", self.escape)
        root.bind("<F11>", lambda _: self.toggle_full())
        root.bind("<Key-m>", lambda _: self.toggle_mic())
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.start_tray()
        self.tick()

    def start_tray(self):
        if sys.platform != "win32":
            return
        try:
            import pystray
            from PIL import Image, ImageDraw

            def image(mic):
                # Original black-and-white Newton avatar, with a mic indicator.
                im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
                draw = ImageDraw.Draw(im)
                draw.rounded_rectangle((1, 1, 62, 62), radius=14, fill="#101010")
                draw.rounded_rectangle((18, 20, 26, 42), radius=4, fill="white")
                draw.rounded_rectangle((37, 20, 45, 42), radius=4, fill="white")
                if mic:
                    draw.ellipse((48, 48, 59, 59), fill="#46d98a")
                return im

            self.tray_image_off = image(False)
            self.tray_image_on = image(True)

            def action(command):
                def callback(icon, item):
                    self.tray_events.put(command)
                return callback

            menu = pystray.Menu(
                pystray.MenuItem("Open NEWTON", action("show"), default=True),
                pystray.MenuItem("Hide to tray", action("hide")),
                pystray.MenuItem("Settings", action("settings")),
                pystray.MenuItem("Ambient mode", pystray.Menu(
                    pystray.MenuItem("Charging", action("charging")),
                    pystray.MenuItem("Idle", action("idle")),
                    pystray.MenuItem("Off", action("off")),
                )),
                pystray.MenuItem("Stop microphone", action("mute")),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Quit NEWTON", action("quit")),
            )
            self.tray_icon = pystray.Icon(
                "newton_desktop", self.tray_image_off,
                "NEWTON | Microphone off", menu
            )

            def setup(icon):
                try:
                    icon.visible = True
                    self.tray_events.put("ready")
                except Exception:
                    self.tray_events.put("failed")
                    icon.stop()

            def run():
                try:
                    self.tray_icon.run(setup=setup)
                except Exception as exc:
                    print(f"[NEWTON TRAY ERROR] {exc}", flush=True)
                finally:
                    self.tray_events.put("failed")

            threading.Thread(target=run, daemon=True, name="newton-tray").start()
        except ImportError:
            self.reply.set("Tray unavailable. Run SETUP.cmd to install the required dependencies.")
        except Exception as exc:
            print(f"[NEWTON TRAY ERROR] {exc}", flush=True)
            self.reply.set("Tray unavailable. The main app still works.")

    def update_tray_mic(self, active):
        if self.tray_ready and self.tray_icon:
            try:
                self.tray_icon.icon = self.tray_image_on if active else self.tray_image_off
                self.tray_icon.title = "NEWTON | Microphone " + ("ON" if active else "off")
            except Exception as exc:
                print(f"[NEWTON TRAY ERROR] {exc}", flush=True)

    def hide_to_tray(self):
        if not self.tray_ready:
            return
        if self.ambient_tick is not None:
            self.leave_ambient()
        if self.full:
            self.set_full(False)
        self.close_settings()
        self.root.withdraw()

    def show_from_tray(self):
        if self.ambient_tick is not None:
            self.leave_ambient()
        self.root.deiconify()
        self.root.lift()

    def process_tray_events(self):
        for _ in range(40):
            try:
                action = self.tray_events.get_nowait()
            except queue.Empty:
                break
            if action == "ready":
                self.tray_ready = True
                self.tray_button.configure(state="normal")
                self.update_tray_mic(self.voice_active)
            elif action == "failed":
                self.tray_ready = False
                self.tray_button.configure(state="disabled")
                if self.root.state() == "withdrawn":
                    self.root.deiconify()
            elif action == "show":
                self.show_from_tray()
            elif action == "hide":
                self.hide_to_tray()
            elif action == "settings":
                self.open_settings()
            elif action in ("charging", "idle", "off"):
                self.set_ambient(action)
            elif action == "mute":
                if self.voice_active or self.voice_starting:
                    self.toggle_mic()
            elif action == "quit":
                self.close()
                return

    def close_settings(self):
        if self.settings_window is not None:
            window = self.settings_window
            self.settings_window = None
            window.destroy()

    def open_settings(self):
        self.show_from_tray()
        if self.full:
            self.set_full(False)
        if self.settings_window is not None:
            self.settings_window.lift()
            return
        panel = "#111111"
        line = "#333333"
        secondary = "#aaaaaa"
        window = tk.Toplevel(self.root)
        self.settings_window = window
        window.title("NEWTON — Settings")
        window.configure(bg=panel)
        window.geometry("540x710")
        window.minsize(465, 680)
        window.transient(self.root)
        window.protocol("WM_DELETE_WINDOW", self.close_settings)
        window.bind("<Escape>", lambda event: self.close_settings())

        body = tk.Frame(window, bg=panel, padx=24, pady=19)
        body.pack(fill="both", expand=True)
        tk.Label(body, text="N E W T O N", bg=panel, fg=EYE,
                 font=("Segoe UI", 17, "bold")).pack(anchor="w")
        tk.Label(body, text="MAKE NEWTON YOURS", bg=panel, fg=secondary,
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(1, 12))
        preview = tk.Canvas(body, bg=BG, height=128, highlightthickness=0)
        preview.pack(fill="x", pady=(0, 9))

        values = {k: tk.IntVar(value=self.settings[k]) for k in
                  ("eye_size", "glow", "idle_seconds")}
        mode = tk.StringVar(value=self.ambient_mode)
        local_ai = tk.BooleanVar(value=self.settings["local_ai"])

        def redraw(*_):
            preview.delete("face")
            size = 30 * values["eye_size"].get() / 100
            gap = size * EYE_SPACING
            x = max(1, preview.winfo_width()) / 2
            y = max(1, preview.winfo_height()) / 2
            for direction in (-1, 1):
                self.glowing_eye(x + direction * gap / 2, y, size, size * EYE_ASPECT,
                                 glow=values["glow"].get(), canvas=preview)

        preview.bind("<Configure>", redraw)
        for key, label, low, high, step, unit in (
            ("eye_size", "Eye size", 65, 160, 5, "%"),
            ("glow", "Soft glow", 0, 150, 5, "%"),
            ("idle_seconds", "Activate after", 15, 300, 15, " sec"),
        ):
            row = tk.Frame(body, bg=panel)
            row.pack(fill="x", pady=(5, 0))
            tk.Label(row, text=label, bg=panel, fg=FG, font=("Segoe UI", 10, "bold")).pack(side="left")
            readout = tk.Label(row, bg=panel, fg=secondary, font=("Segoe UI", 10))
            readout.pack(side="right")
            def changed(*_, key=key, label=readout, suffix=unit):
                label.configure(text=str(values[key].get()) + suffix)
                redraw()
            values[key].trace_add("write", changed)
            readout.configure(text=str(values[key].get()) + unit)
            tk.Scale(body, from_=low, to=high, resolution=step, orient="horizontal",
                     variable=values[key], showvalue=False, bg=panel, fg=FG,
                     troughcolor=line, highlightthickness=0, bd=0, sliderlength=18,
                     activebackground="#d0d0d0").pack(fill="x")
        tk.Label(body, text="Automatic display", bg=panel, fg=FG,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(12, 6))
        choices = tk.Frame(body, bg=panel)
        choices.pack(fill="x")
        for value, label in (("off", "Off"), ("charging", "Charging"), ("idle", "Any idle")):
            tk.Radiobutton(choices, text=label, value=value, variable=mode, indicatoron=False,
                           bg="#222222", selectcolor="#414141", fg=FG, activeforeground=FG,
                           activebackground="#333333", bd=0, padx=12, pady=7,
                           font=("Segoe UI", 10)).pack(side="left", expand=True, fill="x", padx=2)
        tk.Checkbutton(body, text="Use local AI (Ollama on this PC)", variable=local_ai,
                       bg=panel, fg=FG, selectcolor="#222222", activebackground=panel,
                       activeforeground=FG, font=("Segoe UI", 10)).pack(anchor="w", pady=(8, 0))
        tk.Label(body, text="Microphone starts off. Local AI is optional; no cloud requests. Restart mic after changes.",
                 bg=panel, fg=secondary, wraplength=460, justify="left",
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(12, 10))

        buttons = tk.Frame(body, bg=panel)
        buttons.pack(fill="x", side="bottom", pady=(8, 0))
        def reset():
            for key, value in values.items():
                value.set(DEFAULT_SETTINGS[key])
            mode.set(DEFAULT_SETTINGS["ambient_mode"])
            local_ai.set(False)
        def apply():
            selected = {key: value.get() for key, value in values.items()}
            selected["ambient_mode"] = mode.get()
            selected["local_ai"] = local_ai.get()
            selected = sanitize_settings(selected)
            try:
                save_settings(selected)
            except OSError as exc:
                messagebox.showerror("NEWTON Settings", str(exc), parent=window)
                return
            self.settings = selected
            self.set_ambient(selected["ambient_mode"])
            self.close_settings()
        tk.Button(buttons, text="Reset defaults", command=reset, bg="#252525", fg=FG,
                  activebackground="#333333", activeforeground=FG, bd=0,
                  padx=12, pady=9).pack(side="left")
        tk.Button(buttons, text="Save changes", command=apply, bg="#ffffff", fg="#111111",
                  activebackground="#dddddd", bd=0, padx=17, pady=9).pack(side="right")
        window.after_idle(redraw)

    def button(self, text, fn):
        b = tk.Button(self.controls, text=text, command=fn, bg="#22252a", fg=FG,
                      activebackground="#33373d", activeforeground=FG, bd=0,
                      padx=14, pady=8, font=("Segoe UI", 10))
        b.pack(side="left", padx=4)
        return b

    def change(self, state, seconds=0):
        if state not in EXPRESSIONS:
            return
        self.expression = state
        self.expression_started = time.monotonic()
        self.revert_at = time.monotonic() + seconds if seconds else 0
        if state in ("sleepy", "sleeping"):
            self.target_gaze = [0., 0.]

    def wake(self):
        self.last_input = time.monotonic()
        if self.expression in ("sleepy", "sleeping"):
            self.change("surprised", .8)

    def pointer(self, event):
        self.wake()
        w, h = max(1,self.canvas.winfo_width()),max(1,self.canvas.winfo_height())
        self.target_gaze = [(event.x/w-.5)*35, (event.y/h-.5)*24]

    def leave(self, _):
        self.target_gaze = [0.,0.]

    def click(self, _):
        self.wake()
        if not self.voice_held:
            self.change("happy", 1.2)

    def demo(self):
        if self.voice_held:
            return
        keys = list(EXPRESSIONS)
        self.change(keys[(keys.index(self.expression)+1)%len(keys)], 2)
        self.last_input = time.monotonic()

    def toggle_mic(self):
        if self.voice_active or self.voice_starting:
            self.voice.stop()
            self.status.set("STOPPING MICROPHONE")
            self.mic_button.configure(state="disabled")
            return
        if not interactive_desktop():
            self.reply.set("Microphone unavailable outside the normal Windows desktop.")
            return
        self.error = False
        self.voice.use_local_ai = self.settings["local_ai"]
        if self.voice.start():
            self.voice_starting = True
            self.status.set("LOADING LOCAL VOICE MODEL")
            self.mic_button.configure(text="Stop microphone")
            self.reply.set("Starting local microphone. Say Hey Newton when ready.")

    def toggle_full(self):
        if self.ambient_tick is not None:
            self.leave_ambient()
        else:
            self.set_full(not self.full)

    def set_full(self, active):
        if self.full == active:
            return
        self.full = active
        self.root.attributes("-fullscreen", self.full)
        if self.full:
            self.top.pack_forget()
            self.bottom.pack_forget()
        else:
            self.top.pack(side="top", fill="x", padx=24, pady=17, before=self.canvas)
            self.bottom.pack(side="bottom", fill="x", padx=20, pady=16, before=self.canvas)
        self.wake()

    def cycle_ambient(self):
        modes = ("off", "charging", "idle")
        self.set_ambient(modes[(modes.index(self.ambient_mode) + 1) % len(modes)])

    def set_ambient(self, mode):
        self.ambient_mode = mode
        labels = {"off": "Auto: OFF", "charging": "Auto: Charging", "idle": "Auto: Idle"}
        self.auto_button.configure(text=labels[self.ambient_mode])
        messages = {
            "off": "Automatic ambient mode is off.",
            "charging": f"Auto display after {self.settings['idle_seconds']} seconds of inactivity, while plugged in.",
            "idle": f"Auto display after {self.settings['idle_seconds']} seconds of inactivity, on battery or AC.",
        }
        self.reply.set(messages[self.ambient_mode])
        self.ambient_blocked_tick = None
        if self.ambient_mode == "off" and self.ambient_tick is not None:
            self.leave_ambient()

    def enter_ambient(self, last_tick):
        self.ambient_previous_state = self.root.state()
        self.ambient_previous_topmost = bool(self.root.attributes("-topmost"))
        self.ambient_tick = last_tick
        self.root.deiconify()
        self.root.state("normal")
        self.set_full(True)
        self.root.attributes("-topmost", True)
        self.root.lift()
        self.change("idle")

    def leave_ambient(self):
        if self.ambient_tick is None:
            return
        snapshot = windows_activity()
        self.ambient_blocked_tick = snapshot[1] if snapshot is not None else self.ambient_tick
        self.ambient_tick = None
        self.root.attributes("-topmost", self.ambient_previous_topmost)
        self.set_full(False)
        previous = self.ambient_previous_state
        if previous == "withdrawn" and self.tray_ready:
            self.root.withdraw()
        elif previous == "iconic":
            self.root.iconify()
        elif previous == "zoomed":
            self.root.state("zoomed")

    def check_ambient(self, now):
        if now < self.ambient_next_check:
            return
        self.ambient_next_check = now + .25
        if not self.desktop_available:
            if self.ambient_tick is not None:
                self.leave_ambient()
            return
        if self.settings_window is not None:
            return
        if self.ambient_mode == "off" and self.ambient_tick is None:
            return
        snapshot = windows_activity()
        action = ambient_action(
            self.ambient_mode, snapshot, self.full,
            self.ambient_tick, self.ambient_blocked_tick, self.settings["idle_seconds"]
        )
        if action == "enter":
            self.enter_ambient(snapshot[1])
        elif action == "exit":
            self.leave_ambient()

    def escape(self, _):
        if self.full:
            self.toggle_full()

    def process_events(self):
        for _ in range(100):
            try: event, value = self.events.get_nowait()
            except queue.Empty: break
            if event == "mic":
                self.voice_active = bool(value)
                self.update_tray_mic(self.voice_active)
                if value:
                    self.voice_starting = False
            elif event == "status":
                self.status.set(value.upper())
            elif event == "expression":
                self.last_input = time.monotonic()
                self.voice_held = value in ("thinking","speaking","listening")
                duration = {"listening": 10, "happy": 1.7, "playful": 1.9,
                            "comfort": 2.5, "excited": 1.9, "shy": 2.0,
                            "surprised": 1.5, "curious": 1.8,
                            "confused": 1.8, "calm": 1.5}.get(value, 0)
                self.change(value, duration)
            elif event == "speech":
                self.reply.set("Heard: " + value)
            elif event == "reply":
                self.reply.set(value)
            elif event == "error":
                self.error = True
                self.status.set("VOICE ERROR • MICROPHONE OFF")
                self.reply.set(value)
                if not self.full:
                    messagebox.showerror("NEWTON voice", value)
            elif event == "finished":
                self.voice_active = self.voice_starting = self.voice_held = False
                self.mic_button.configure(text="Enable microphone", state="normal")
                if not self.error:
                    self.status.set("MICROPHONE OFF")
                self.change("idle")

    def capsule(self, x, y, w, h, color=EYE, canvas=None):
        canvas = canvas if canvas is not None else self.canvas
        # Two semicircles and a rectangle; keeps the small white capsule design.
        r = min(w, h)/2
        if h >= w:
            canvas.create_rectangle(x-w/2,y-h/2+r,x+w/2,y+h/2-r,fill=color,outline="",tags="face")
            canvas.create_oval(x-r,y-h/2,x+r,y-h/2+2*r,fill=color,outline="",tags="face")
            canvas.create_oval(x-r,y+h/2-2*r,x+r,y+h/2,fill=color,outline="",tags="face")
        else:
            canvas.create_rectangle(x-w/2+r,y-h/2,x+w/2-r,y+h/2,fill=color,outline="",tags="face")
            canvas.create_oval(x-w/2,y-r,x-w/2+2*r,y+r,fill=color,outline="",tags="face")
            canvas.create_oval(x+w/2-2*r,y-r,x+w/2,y+r,fill=color,outline="",tags="face")

    def glowing_eye(self, x, y, w, h, glow=None, canvas=None):
        glow = self.settings["glow"] if glow is None else glow
        if ImageTk is not None:
            target = canvas if canvas is not None else self.canvas
            key = (max(1, round(w)), max(1, round(h)), round(glow))
            photo = self.eye_cache.get(key)
            if photo is None:
                photo = ImageTk.PhotoImage(render_eye(*key), master=self.root)
                self.eye_cache[key] = photo
                if len(self.eye_cache) > 48:
                    self.eye_cache.popitem(last=False)
            else:
                self.eye_cache.move_to_end(key)
            target.create_image(round(x), round(y), image=photo, tags="face")
            return
        # Fallback when Pillow is missing (the tray installer includes it).
        strength = glow / 100
        # A small grayscale halo, with no bright outline or colored glow.
        # Scale it down as eyes close so blinking stays natural.
        openness = min(1.0, h / max(w, 1))
        spread = min(15.0, w * .30) * math.sqrt(openness) * math.sqrt(strength)
        for layer in range(10, 0, -1):
            fraction = layer / 10
            radius = spread * fraction
            shade = round(39 * math.exp(-5.0 * fraction * fraction) * openness * strength)
            if shade <= 0:
                continue
            color = f"#{shade:02x}{shade:02x}{shade:02x}"
            self.capsule(x, y, w + 2 * radius, h + 2 * radius, color, canvas)
        self.capsule(x, y, w, h, EYE, canvas)

    def tick(self):
        if self.closed: return
        self.process_tray_events()
        if self.closed:
            return
        self.process_events()
        t=time.monotonic()
        if t >= self.desktop_next_check:
            self.desktop_next_check = t + .5
            self.desktop_available = interactive_desktop()
            if not self.desktop_available and (self.voice_active or self.voice_starting):
                self.voice.stop()
        self.check_ambient(t)
        if self.revert_at and t>=self.revert_at:
            self.voice_held=False
            self.change("idle")
        if self.auto.get() and not self.voice_held and not self.revert_at:
            idle=t-self.last_input
            if idle>=35 and self.expression!="sleeping": self.change("sleeping")
            elif idle>=20 and self.expression=="idle": self.change("sleepy")
            if self.expression=="idle" and t>=self.glance_at:
                self.target_gaze=random.choice([[-12,0],[12,-5],[0,5],[0,0]])
                self.glance_at=t+random.uniform(3,7)
        if t>=self.blink_at:
            self.blink_until=t+.12
            self.blink_at=t+random.uniform(3,6.5)
        if self.root.state() in ("iconic", "withdrawn"):
            self.root.after(250, self.tick)
            return
        target=list(EXPRESSIONS[self.expression])
        if self.expression=="speaking":
            target[0]=1+.10*math.sin(t*12)
            target[1]=1+.10*math.sin(t*12+.8)
        elif self.expression=="idle":
            target[0]=target[1]=1+.025*math.sin(t*1.3)
        elif self.expression in ("playful", "excited"):
            phase=t-self.expression_started
            bounce=math.sin(phase*15)*math.exp(-phase*1.6)
            target[3]-=5*bounce
            target[4]-=5*bounce
            target[0]*=1+.12*bounce
            target[1]*=1+.12*bounce
        elif self.expression=="shy":
            phase=t-self.expression_started
            target[3]+=2*math.sin(phase*3)
            target[4]+=2*math.sin(phase*3)
        if t<self.blink_until and self.expression not in ("sleeping","sleepy"):
            target[0]=target[1]=.06
        for i in range(5): self.current[i]+=(target[i]-self.current[i])*.23
        for i in range(2): self.gaze[i]+=(self.target_gaze[i]-self.gaze[i])*.13
        w,h=self.canvas.winfo_width(),self.canvas.winfo_height()
        size=max(26,min(100,w*.052))*self.settings["eye_size"]/100; gap=size*EYE_SPACING
        x=w/2+self.gaze[0];y=h/2+self.gaze[1]
        self.canvas.delete("face")
        self.glowing_eye(x-gap/2,y+self.current[3],size*self.current[2],max(2,size*EYE_ASPECT*self.current[0]))
        self.glowing_eye(x+gap/2,y+self.current[4],size*self.current[2],max(2,size*EYE_ASPECT*self.current[1]))
        # Microphone state remains visible even in fullscreen.
        self.canvas.create_text(15,h-17,anchor="sw",text=self.status.get(),fill=MUTED,
                                font=("Segoe UI",9),tags="face")
        self.canvas.create_text(w-15,h-17,anchor="se",text=("AUTO  •  MOVE MOUSE TO EXIT" if self.ambient_tick is not None else "ESC  EXIT  •  M  MIC") if self.full else self.expression.upper(),
                                fill=MUTED,font=("Segoe UI",9),tags="face")
        self.root.after(33,self.tick)

    def close(self):
        self.closed = True
        self.close_settings()
        self.voice.stop()
        if self.tray_icon:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
        self.root.destroy()

if __name__ == "__main__":
    # Establish the trusted project directory once, before starting any
    # UI/audio threads. Vosk can then use an ASCII relative model path even
    # when the Windows user or project directory contains Unicode.
    os.chdir(Path(__file__).resolve().parent)
    release = claim_instance()
    if release is None:
        root = tk.Tk()
        set_window_icon(root)
        root.withdraw()
        messagebox.showinfo("NEWTON", "NEWTON is already running, or its instance guard is unavailable. Check the system tray.")
        root.destroy()
    else:
        try:
            Newton(tk.Tk()).root.mainloop()
        finally:
            release()
