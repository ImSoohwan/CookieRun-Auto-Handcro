import os
import time
import random
import threading
import queue
from dataclasses import dataclass
import ctypes
import platform

import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk

# Mouse automation
try:
    import pyautogui
except ImportError:
    raise SystemExit("pyautogui is required. Install: pip install pyautogui")


APP_TITLE = "카카오 쿠키런 손크로 자동화"
SETTINGS_FILE = "settings.txt"

# Keep FAILSAFE ON (recommended)
pyautogui.FAILSAFE = True


DEFAULT_SETTINGS_TEXT = """start_pos_1_x=0
start_pos_1_y=0
start_pos_2_x=0
start_pos_2_y=0
run_pos_1_x=0
run_pos_1_y=0
run_pos_2_x=0
run_pos_2_y=0
ok_pos_1_x=0
ok_pos_1_y=0
ok_pos_2_x=0
ok_pos_2_y=0
open_pos_1_x=0
open_pos_1_y=0
open_pos_2_x=0
open_pos_2_y=0
duration=300
# Optional:
# input_blocking=1
"""


# =========================
# Block user input (Windows)
# =========================
_IS_WINDOWS = platform.system().lower().startswith("win")


def block_user_input(enable: bool) -> bool:
    """
    Windows-only input block. Returns True if call succeeded.
    If not Windows or call fails, returns False (no blocking).
    """
    if not _IS_WINDOWS:
        return False
    try:
        return bool(ctypes.windll.user32.BlockInput(bool(enable)))
    except Exception:
        return False


def ensure_settings_file(path: str) -> None:
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(DEFAULT_SETTINGS_TEXT)


def read_settings(file_path: str) -> dict:
    settings = {}
    with open(file_path, "r", encoding="utf-8") as file:
        for raw in file:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            settings[key.strip()] = int(value.strip())
    return settings


def write_settings(file_path: str, settings: dict) -> None:
    order = [
        "start_pos_1_x", "start_pos_1_y", "start_pos_2_x", "start_pos_2_y",
        "run_pos_1_x", "run_pos_1_y", "run_pos_2_x", "run_pos_2_y",
        "ok_pos_1_x", "ok_pos_1_y", "ok_pos_2_x", "ok_pos_2_y",
        "open_pos_1_x", "open_pos_1_y", "open_pos_2_x", "open_pos_2_y",
        "duration",
        "input_blocking",
    ]
    with open(file_path, "w", encoding="utf-8") as file:
        for k in order:
            if k in settings:
                file.write(f"{k}={int(settings[k])}\n")


def left_click(x: int, y: int) -> None:
    pyautogui.click(x=x, y=y, button="left")


def get_random_position(x_min: int, x_max: int, y_min: int, y_max: int) -> tuple[int, int]:
    lo_x, hi_x = sorted([x_min, x_max])
    lo_y, hi_y = sorted([y_min, y_max])
    return random.randint(lo_x, hi_x), random.randint(lo_y, hi_y)


@dataclass
class RectSpec:
    key_prefix: str
    label: str


RECTS = [
    RectSpec("start_pos", "Start Button"),
    RectSpec("run_pos",   "Run Button"),
    RectSpec("ok_pos",    "OK Button"),
    RectSpec("open_pos",  "Open/Return Button"),
]


class CookieRunMacroApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)

        self.macro_stop_event = threading.Event()
        self.macro_thread: threading.Thread | None = None

        self.log_q: queue.Queue[str] = queue.Queue()

        ensure_settings_file(SETTINGS_FILE)
        self.settings = read_settings(SETTINGS_FILE)

        # Settings vars (StringVar for safe edits)
        self.setting_vars: dict[str, tk.StringVar] = {}
        for k, v in self.settings.items():
            self.setting_vars[k] = tk.StringVar(value=str(int(v)))
        if "duration" not in self.setting_vars:
            self.setting_vars["duration"] = tk.StringVar(value="360")

        # NEW: input blocking toggle
        if "input_blocking" not in self.setting_vars:
            self.setting_vars["input_blocking"] = tk.StringVar(value="0")

        # Open Mystery Box toggle
        if "open_mystery_box" not in self.setting_vars:
            self.setting_vars["open_mystery_box"] = tk.StringVar(value="0")

        # Input blocking UI state (Checkbutton expects bool/int var)
        self.input_blocking_var = tk.IntVar(value=1 if int(self.setting_vars["input_blocking"].get() or "0") else 0)
        
        # Open Mystery Box UI state (Checkbutton expects bool/int var)
        self.open_mystery_box_var = tk.IntVar(value=1 if int(self.setting_vars["open_mystery_box"].get() or "0") else 0)

        # Mouse position display
        self.mouse_pos_var = tk.StringVar(value="x=0 , y=0")

        # Build UI (RIGHT side only)
        self._build_ui()

        # Loops
        self.root.after(100, self._drain_log_queue_loop)
        self.root.after(80, self._update_mouse_position_loop)

        # Info log for input blocking availability
        if _IS_WINDOWS:
            self._log("Input blocking available: Windows BlockInput.")
        else:
            self._log("Input blocking NOT available on this OS (Windows-only).")

        self._log(f"Input blocking toggle is {'ON' if self.input_blocking_var.get() else 'OFF'}.")

    # ---------- safe parsing ----------
    def _safe_int(self, s: str, fallback: int) -> int:
        try:
            if s is None:
                return fallback
            t = str(s).strip()
            if t == "":
                return fallback
            return int(float(t))
        except Exception:
            return fallback

    def _vars_to_settings_dict(self) -> dict:
        base = {k: self._safe_int(v.get(), 0) for k, v in self.setting_vars.items()}
        base["input_blocking"] = int(self.input_blocking_var.get())
        return base

    # ---------- logging ----------
    def _log(self, msg: str, show_time=True):
        ts = time.strftime("%H:%M:%S")
        if show_time: self.log_q.put(f"[{ts}] {msg}")
        else: self.log_q.put(msg)

    def _drain_log_queue_loop(self):
        try:
            while True:
                line = self.log_q.get_nowait()
                self.log_text.configure(state="normal")
                self.log_text.insert("end", line + "\n")
                self.log_text.see("end")
                self.log_text.configure(state="disabled")
        except queue.Empty:
            pass
        self.root.after(100, self._drain_log_queue_loop)

    # ---------- mouse position loop ----------
    def _update_mouse_position_loop(self):
        try:
            x, y = pyautogui.position()
            self.mouse_pos_var.set(f"x={x} , y={y}")
        except Exception:
            self.mouse_pos_var.set("x=? , y=?")
        self.root.after(80, self._update_mouse_position_loop)

    # ---------- settings load/save ----------
    def on_reload_settings(self):
        try:
            s = read_settings(SETTINGS_FILE)
            self.settings = s
            for k, v in s.items():
                if k not in self.setting_vars:
                    self.setting_vars[k] = tk.StringVar(value=str(int(v)))
                else:
                    self.setting_vars[k].set(str(int(v)))

            if "duration" not in self.setting_vars:
                self.setting_vars["duration"] = tk.StringVar(value="360")

            if "input_blocking" not in self.setting_vars:
                self.setting_vars["input_blocking"] = tk.StringVar(value="0")

            self.input_blocking_var.set(1 if int(self.setting_vars["input_blocking"].get() or "0") else 0)

            self._log(f"Reloaded settings from {SETTINGS_FILE}")
            self._log(f"Input blocking toggle is {'ON' if self.input_blocking_var.get() else 'OFF'}.")
        except Exception as e:
            self._log(f"ERROR reloading settings: {e}")
            messagebox.showerror("Reload Error", str(e))

    def on_save_settings(self):
        try:
            s = self._vars_to_settings_dict()
            write_settings(SETTINGS_FILE, s)
            self.settings = s
            # keep setting_vars coherent
            self.setting_vars["input_blocking"].set(str(int(self.input_blocking_var.get())))
            self._log(f"Saved settings to {SETTINGS_FILE}")
        except Exception as e:
            self._log(f"ERROR saving settings: {e}")
            messagebox.showerror("Save Error", str(e))

    # ---------- input blocking aware click ----------
    def click_and_return(self, x: int, y: int) -> None:
        """
        Same behavior as before, but optionally blocks user input ONLY during click.
        """
        pos = pyautogui.position()
        blocked = False
        try:
            if self.input_blocking_var.get() == 1:
                blocked = block_user_input(True)
                if not blocked and _IS_WINDOWS:
                    # On Windows, BlockInput can fail if not elevated
                    self._log("WARN: BlockInput(True) failed (try running as Administrator). Proceeding without blocking.")
            left_click(x, y)
        finally:
            if blocked:
                block_user_input(False)
        pyautogui.moveTo(pos.x, pos.y)

    # ---------- fail-safe workaround ----------
    def _nudge_mouse_away_from_corners(self):
        try:
            x, y = pyautogui.position()
            sw, sh = pyautogui.size()
            margin = 2

            near_left = x <= margin
            near_right = x >= sw - 1 - margin
            near_top = y <= margin
            near_bottom = y >= sh - 1 - margin

            if (near_left and near_top) or (near_right and near_top) or (near_left and near_bottom) or (near_right and near_bottom):
                safe_x = min(max(x + 40, 50), sw - 50)
                safe_y = min(max(y + 40, 50), sh - 50)
                pyautogui.moveTo(safe_x, safe_y, duration=0)
                self._log(f"Mouse near corner ({x},{y}) -> nudged to ({safe_x},{safe_y})")
        except Exception:
            pass

    # ---------- macro control with countdown ----------
    def on_start_macro(self):
        if self.macro_thread and self.macro_thread.is_alive():
            self._log("Macro already running.")
            return
        threading.Thread(target=self._start_macro_with_countdown, daemon=True).start()

    def _start_macro_with_countdown(self):
        self.macro_stop_event.clear()

        for i in range(3, 0, -1):
            if self.macro_stop_event.is_set():
                self._log("Macro start cancelled.")
                return
            self._log(f"Macro starting in {i}...")
            time.sleep(1)

        if self.macro_stop_event.is_set():
            self._log("Macro start cancelled.")
            return

        self.macro_thread = threading.Thread(target=self._macro_worker, daemon=True)
        self.macro_thread.start()
        self._log("Macro started.")

    def on_stop_macro(self):
        self.macro_stop_event.set()
        self._log("Stop requested. Macro will stop safely soon.")

    def _macro_worker(self):
        count = 1
        try:
            while not self.macro_stop_event.is_set():
                s = self._vars_to_settings_dict()
                duration = int(s.get("duration", 10))

                self._log(f"--- Iteration {count} ---")
                time.sleep(1)

                self._nudge_mouse_away_from_corners()
                x, y = get_random_position(
                    s["start_pos_1_x"], s["start_pos_2_x"],
                    s["start_pos_1_y"], s["start_pos_2_y"]
                )
                self._log(f"Clicking Start Button at ({x}, {y})"
                          f"{' [input blocked]' if self.input_blocking_var.get() else ''}")
                self.click_and_return(x, y)

                if self.macro_stop_event.is_set():
                    break
                time.sleep(1)

                self._nudge_mouse_away_from_corners()
                x, y = get_random_position(
                    s["run_pos_1_x"], s["run_pos_2_x"],
                    s["run_pos_1_y"], s["run_pos_2_y"]
                )
                self._log(f"Clicking Run Button at ({x}, {y})"
                          f"{' [input blocked]' if self.input_blocking_var.get() else ''}")
                self.click_and_return(x, y)

                if self.macro_stop_event.is_set():
                    break

                for i in range(duration):
                    if self.macro_stop_event.is_set():
                        break
                    self._log(f"Waiting... {i + 1}/{duration} seconds")
                    time.sleep(1)

                if self.macro_stop_event.is_set():
                    break

                self._nudge_mouse_away_from_corners()
                x, y = get_random_position(
                    s["ok_pos_1_x"], s["ok_pos_2_x"],
                    s["ok_pos_1_y"], s["ok_pos_2_y"]
                )
                self._log(f"Clicking OK Button at ({x}, {y})"
                          f"{' [input blocked]' if self.input_blocking_var.get() else ''}")
                self.click_and_return(x, y)
                time.sleep(2)

                if self.macro_stop_event.is_set():
                    break
                
                if self.open_mystery_box_var.get() == 0:
                    self._log("Skipping Mystery Box opening as per settings.")
                    count += 1
                    continue
                
                self._nudge_mouse_away_from_corners()
                x, y = get_random_position(
                    s["open_pos_1_x"], s["open_pos_2_x"],
                    s["open_pos_1_y"], s["open_pos_2_y"]
                )
                self._log(f"Clicking Open Button at ({x}, {y})"
                          f"{' [input blocked]' if self.input_blocking_var.get() else ''}")
                self.click_and_return(x, y)
                time.sleep(3)

                if self.macro_stop_event.is_set():
                    break

                self._nudge_mouse_away_from_corners()
                x, y = get_random_position(
                    s["open_pos_1_x"], s["open_pos_2_x"],
                    s["open_pos_1_y"], s["open_pos_2_y"]
                )
                self._log(f"Clicking Return Button at ({x}, {y})"
                          f"{' [input blocked]' if self.input_blocking_var.get() else ''}")
                self.click_and_return(x, y)
                time.sleep(2)

                count += 1

        except pyautogui.FailSafeException:
            self._log("FAILSAFE triggered: mouse moved to a screen corner. Macro stopped for safety.")
            self._log("Fix: keep your mouse away from corners while macro runs (or press Stop).")
        except KeyError as e:
            self._log(f"ERROR: Missing setting key: {e}")
        except Exception as e:
            self._log(f"ERROR in macro thread: {e}")
        finally:
            # Safety: ensure input unblocked if something went wrong mid-click
            if _IS_WINDOWS:
                block_user_input(False)
            self._log("Macro stopped.")

    # ---------- UI build (RIGHT ONLY) ----------
    def _build_ui(self):
        root = self.root
        root.geometry("560x860")
        root.minsize(520, 760)

        main = ttk.Frame(root, padding=10)
        main.grid(row=0, column=0, sticky="nsew")
        root.rowconfigure(0, weight=1)
        root.columnconfigure(0, weight=1)

        main.columnconfigure(0, weight=1)
        main.rowconfigure(3, weight=1)

        # Settings
        settings_box = ttk.LabelFrame(main, text="Macro Settings (Loaded from settings.txt)")
        settings_box.grid(row=0, column=0, sticky="new")
        settings_box.columnconfigure(0, weight=1)

        editor = ttk.Frame(settings_box)
        editor.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        for c in range(4):
            editor.columnconfigure(c, weight=1)

        r = 0
        for rect in RECTS:
            ttk.Label(editor, text=f"{rect.label} [Global Pos]").grid(
                row=r, column=0, sticky="w", pady=(6, 2), columnspan=4
            )
            r += 1
            self._str_entry(editor, "x1", self.setting_vars[f"{rect.key_prefix}_1_x"], r, 0)
            self._str_entry(editor, "y1", self.setting_vars[f"{rect.key_prefix}_1_y"], r, 1)
            self._str_entry(editor, "x2", self.setting_vars[f"{rect.key_prefix}_2_x"], r, 2)
            self._str_entry(editor, "y2", self.setting_vars[f"{rect.key_prefix}_2_y"], r, 3)
            r += 1

        ttk.Separator(editor).grid(row=r, column=0, columnspan=4, sticky="ew", pady=8)
        r += 1
        ttk.Label(editor, text="duration (seconds)").grid(row=r, column=0, sticky="w")
        self._str_entry(editor, "", self.setting_vars["duration"], r, 1)

        # NEW: input blocking toggle in settings UI (keeps layout intact)
        r += 1
        toggle_row = ttk.Frame(editor)
        toggle_row.grid(row=r, column=0, columnspan=4, sticky="ew", pady=(8, 0))
        toggle_row.columnconfigure(0, weight=1)

        cb_text = "Block user input during macro clicks (Windows only)"
        ttk.Checkbutton(
            toggle_row,
            text=cb_text,
            variable=self.input_blocking_var,
            command=lambda: self._log(
                f"Input blocking toggled to {'ON' if self.input_blocking_var.get() else 'OFF'}."
            )
        ).grid(row=0, column=0, sticky="w")

        cb_text = "Open Mystery Box after Run"
        ttk.Checkbutton(
            toggle_row,
            text=cb_text,
            variable=self.open_mystery_box_var,
            command=lambda: self._log(
                f"Open Mystery Box toggled to {'ON' if self.open_mystery_box_var.get() else 'OFF'}."
            )
        ).grid(row=1, column=0, sticky="w")

        btns = ttk.Frame(settings_box)
        btns.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 8))
        btns.columnconfigure(0, weight=1)
        btns.columnconfigure(1, weight=1)
        ttk.Button(btns, text="Reload settings.txt", command=self.on_reload_settings).grid(
            row=0, column=0, sticky="ew", padx=(0, 5)
        )
        ttk.Button(btns, text="Save settings.txt", command=self.on_save_settings).grid(
            row=0, column=1, sticky="ew", padx=(5, 0)
        )

        # Controls
        controls_box = ttk.LabelFrame(main, text="Controls")
        controls_box.grid(row=1, column=0, sticky="ew", pady=(10, 10))
        controls = ttk.Frame(controls_box)
        controls.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        controls.columnconfigure(0, weight=1)
        controls.columnconfigure(1, weight=1)
        ttk.Button(controls, text="Start Macro", command=self.on_start_macro).grid(
            row=0, column=0, sticky="ew", padx=(0, 5)
        )
        ttk.Button(controls, text="Stop Macro", command=self.on_stop_macro).grid(
            row=0, column=1, sticky="ew", padx=(5, 0)
        )
        ttk.Button(controls, text="도움말", command=self.help).grid(
            row=0, column=2, sticky="ew", padx=(10, 0)
        )

        # Mouse position
        mouse_box = ttk.LabelFrame(main, text="Mouse Position (Global Screen Coords)")
        mouse_box.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        mouse_box.columnconfigure(0, weight=1)
        ttk.Label(mouse_box, textvariable=self.mouse_pos_var, font=("Consolas", 11)).grid(
            row=0, column=0, sticky="w", padx=8, pady=6
        )

        # Log
        log_box = ttk.LabelFrame(main, text="Real-time Log Output")
        log_box.grid(row=3, column=0, sticky="nsew")
        log_box.rowconfigure(0, weight=1)
        log_box.columnconfigure(0, weight=1)

        self.log_text = tk.Text(log_box, height=18, wrap="word", state="disabled")
        self.log_text.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)

        self._log(f"Loaded settings from {SETTINGS_FILE}")
        self._log("Ready.")

    def _str_entry(self, parent, label, var: tk.StringVar, r, c):
        frame = ttk.Frame(parent)
        frame.grid(row=r, column=c, sticky="ew", padx=4, pady=2)
        frame.columnconfigure(1, weight=1)
        if label:
            ttk.Label(frame, text=label).grid(row=0, column=0, sticky="w")
        ent = ttk.Entry(frame, textvariable=var, width=10)
        ent.grid(row=0, column=1, sticky="ew")
        return ent
    
    def help(self):
        self._log("================= Help ================", show_time=False)
        self._log("1. Mouse Position 값을 확인하며 쿠키런 게임 내 버튼 위치를 설정합니다.", show_time=False)
        self._log("2. 각 버튼의 첫 번째 좌표는 버튼의 좌하단, 두 번째 좌표는 우상단을 의미합니다.", show_time=False)
        self._log("3. 'duration' 값은 달리기 시간(초)을 설정합니다.", show_time=False)
        self._log("4. 'Block user input during macro clicks' 옵션을 체크하면 매크로 클릭 시 사용자 입력이 차단됩니다.", show_time=False)
        self._log("5. Start Macro 버튼을 눌러 매크로를 시작하고, Stop Macro 버튼으로 중지할 수 있습니다.", show_time=False)
        


def main():
    root = tk.Tk()
    CookieRunMacroApp(root)

    try:
        # Open the image file
        image = Image.open("app_logo.png")
        # Create a PhotoImage object compatible with Tkinter
        photo = ImageTk.PhotoImage(image)
        
        # Set the icon for the main window
        root.iconphoto(False, photo) # 'False' means not default, 'photo' is the image
    except FileNotFoundError:
        print("Image file not found. Default icon will be used.")

    root.mainloop()


if __name__ == "__main__":
    main()
