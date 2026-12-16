import ctypes
import sys
import tkinter as tk
from tkinter import ttk, colorchooser
from datetime import datetime

if sys.platform == "win32":
    import winsound
else:
    winsound = None


def _enable_dpi_awareness():
    """Enable sharp high-DPI rendering on Windows 10/11."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


_enable_dpi_awareness()

UI_FONT = "Segoe UI" if sys.platform == "win32" else ("Helvetica Neue" if sys.platform == "darwin" else "DejaVu Sans")
MONO_FONT = "Consolas" if sys.platform == "win32" else ("Menlo" if sys.platform == "darwin" else "DejaVu Sans Mono")


class TimerApp:
    MIN_FONT_SIZE = 12
    MAX_FONT_SIZE = 500
    MAX_HOURS = 9999

    # Restrained dark-slate palette
    UI_BG = "#131417"
    SURFACE_BG = "#1b1d22"
    SURFACE_ALT = "#22252c"
    BORDER = "#2b2e37"
    BORDER_FOCUS = "#5a6270"
    INPUT_BG = "#111215"
    TEXT_PRIMARY = "#eceff4"
    TEXT_SECONDARY = "#9aa1ad"
    TEXT_MUTED = "#68707d"
    BTN_BG = "#252830"
    BTN_HOVER = "#30343f"
    PRIMARY_BG = "#f0f2f5"
    PRIMARY_HOVER = "#ffffff"
    PRIMARY_FG = "#111215"
    TOGGLE_ON = "#3b82f6"
    TOGGLE_OFF = "#2b2e37"
    ERROR_BG = "#2c181b"
    ERROR_BORDER = "#7f1d1d"
    ERROR_FG = "#fca5a5"

    MODE_LABELS = {
        "before_start": "BEFORE",
        "remaining": "REM",
        "elapsed": "ELP",
        "after_finish": "AFTER",
    }

    def __init__(self):
        self.settings = {
            "hours": 3,
            "minutes": 0,
            "seconds": 0,
            "message": "Time's up!",
            "font_name": UI_FONT,
            "font_size": 120,
            "text_color": "#000000",  # black
            "bg_color": "#FFFF00",    # yellow
            "alarm_sound": True,
            "scheduled_messages": []  # list of {"mode": str, "trigger": int, "duration": int, "text": str}
        }
        self.tick_after_id = None
        self.clock_after_id = None
        self.show_setup()

    # ---------------- Helpers ----------------
    @staticmethod
    def format_hms(total_seconds):
        hrs, rem = divmod(total_seconds, 3600)
        mins, secs = divmod(rem, 60)
        return f"{hrs:02d}:{mins:02d}:{secs:02d}"

    def parse_hms(self, h_str, m_str, s_str, label):
        """Parse and normalize H/M/S strings into (hours, minutes, seconds, total_seconds)."""
        try:
            h = int(h_str.strip())
            m = int(m_str.strip())
            s = int(s_str.strip())
        except ValueError:
            raise ValueError(f"{label} hours, minutes, and seconds must be whole numbers.")

        if h < 0 or m < 0 or s < 0:
            raise ValueError(f"{label} values cannot be negative.")

        extra_min, s = divmod(s, 60)
        m += extra_min
        extra_hr, m = divmod(m, 60)
        h += extra_hr

        if h > self.MAX_HOURS:
            raise ValueError(f"{label} hours cannot exceed {self.MAX_HOURS}.")

        total = h * 3600 + m * 60 + s
        return h, m, s, total

    @staticmethod
    def add_hover(widget, normal_bg, hover_bg):
        widget.bind("<Enter>", lambda _e: widget.config(bg=hover_bg))
        widget.bind("<Leave>", lambda _e: widget.config(bg=normal_bg))

    def make_button(self, parent, text, command, bg=None, fg=None, hover_bg=None,
                    font=("Segoe UI", 10), padx=14, pady=6, border=None):
        bg = bg or self.BTN_BG
        fg = fg or self.TEXT_PRIMARY
        hover_bg = hover_bg or self.BTN_HOVER
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=hover_bg,
            activeforeground=fg,
            relief="flat",
            bd=0,
            font=font,
            padx=padx,
            pady=pady,
            cursor="hand2",
            takefocus=0
        )
        if border:
            btn.config(highlightbackground=border, highlightthickness=1)
        self.add_hover(btn, bg, hover_bg)
        return btn

    def make_entry(self, parent, width=10, font=("Segoe UI", 10), justify="left", bg=None):
        bg = bg or self.INPUT_BG
        return tk.Entry(
            parent,
            width=width,
            bg=bg,
            fg=self.TEXT_PRIMARY,
            insertbackground=self.TEXT_PRIMARY,
            relief="flat",
            highlightbackground=self.BORDER,
            highlightcolor=self.BORDER_FOCUS,
            highlightthickness=1,
            font=font,
            justify=justify
        )

    def make_section(self, parent, title):
        """Create a clean, understated section with a subtle label and surface."""
        wrapper = tk.Frame(parent, bg=self.UI_BG)
        wrapper.pack(fill="x", padx=24, pady=(0, 14))

        tk.Label(
            wrapper,
            text=title.upper(),
            bg=self.UI_BG,
            fg=self.TEXT_MUTED,
            font=("Segoe UI", 8, "bold")
        ).pack(anchor="w", pady=(0, 6))

        surface = tk.Frame(
            wrapper,
            bg=self.SURFACE_BG,
            highlightbackground=self.BORDER,
            highlightthickness=1,
            padx=18,
            pady=14
        )
        surface.pack(fill="x")
        return surface

    def show_setup_error(self, msg):
        self.setup_error_label.config(text=msg)
        if not self.setup_error_frame.winfo_ismapped():
            self.setup_error_frame.pack(fill="x", padx=24, pady=(0, 8), before=self.start_btn)

    def clear_setup_error(self):
        if self.setup_error_frame.winfo_ismapped():
            self.setup_error_frame.pack_forget()

    # ---------------- Setup Window ----------------
    def show_setup(self):
        self.setup_root = tk.Tk()
        self.setup_root.title("Timer")
        self.setup_root.geometry("680x820")
        self.setup_root.minsize(540, 600)
        self.setup_root.configure(bg=self.UI_BG)

        self.setup_fullscreen = True
        self.setup_root.attributes("-fullscreen", True)
        self.setup_root.bind("<F11>", self.toggle_setup_fullscreen)
        self.setup_root.bind("<Escape>", self.exit_setup_fullscreen)

        screen_w = self.setup_root.winfo_screenwidth()
        screen_h = self.setup_root.winfo_screenheight()
        content_w = min(660, max(500, int(screen_w * 0.86)))
        compact = screen_h < 840

        outer = tk.Frame(self.setup_root, bg=self.UI_BG)
        outer.pack(fill="both", expand=True)

        # Minimal top bar
        header_wrap = tk.Frame(outer, bg=self.UI_BG)
        header_wrap.pack(fill="x", pady=(14 if compact else 24, 8))
        header = tk.Frame(header_wrap, bg=self.UI_BG, width=content_w)
        header.pack(anchor="center")
        header.pack_propagate(False)
        header.config(width=content_w, height=38)

        tk.Label(
            header,
            text="Timer",
            bg=self.UI_BG,
            fg=self.TEXT_PRIMARY,
            font=("Segoe UI", 16, "bold")
        ).pack(side="left", padx=24)

        exit_btn = tk.Label(
            header,
            text="Exit",
            bg=self.UI_BG,
            fg=self.TEXT_MUTED,
            font=("Segoe UI", 10),
            cursor="hand2",
            padx=10,
            pady=4
        )
        exit_btn.pack(side="right", padx=20)
        exit_btn.bind("<Button-1>", lambda _e: self.setup_root.destroy())
        exit_btn.bind("<Enter>", lambda _e: exit_btn.config(fg=self.TEXT_PRIMARY))
        exit_btn.bind("<Leave>", lambda _e: exit_btn.config(fg=self.TEXT_MUTED))

        # Pinned footer with inline error banner and primary action
        footer_wrap = tk.Frame(outer, bg=self.UI_BG)
        footer_wrap.pack(side="bottom", fill="x", pady=(6, 16 if compact else 24))
        footer = tk.Frame(footer_wrap, bg=self.UI_BG, width=content_w)
        footer.pack(anchor="center")

        self.setup_error_frame = tk.Frame(
            footer,
            bg=self.ERROR_BG,
            highlightbackground=self.ERROR_BORDER,
            highlightthickness=1,
            padx=12,
            pady=6
        )
        self.setup_error_label = tk.Label(
            self.setup_error_frame,
            text="",
            bg=self.ERROR_BG,
            fg=self.ERROR_FG,
            font=("Segoe UI", 9),
            wraplength=content_w - 80,
            justify="center"
        )
        self.setup_error_label.pack()

        self.start_btn = self.make_button(
            footer,
            "Start Timer",
            self.start_timer,
            bg=self.PRIMARY_BG,
            fg=self.PRIMARY_FG,
            hover_bg=self.PRIMARY_HOVER,
            font=("Segoe UI", 11, "bold"),
            padx=40,
            pady=10
        )
        self.start_btn.pack(anchor="center")

        # Scrollable middle area
        scroll_outer = tk.Frame(outer, bg=self.UI_BG)
        scroll_outer.pack(fill="both", expand=True)

        canvas = tk.Canvas(scroll_outer, bg=self.UI_BG, highlightthickness=0, bd=0)
        v_scroll = ttk.Scrollbar(scroll_outer, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=v_scroll.set)
        canvas.pack(side="left", fill="both", expand=True)

        container = tk.Frame(canvas, bg=self.UI_BG, width=content_w)
        win_id = canvas.create_window((0, 0), window=container, anchor="nw")

        def _sync_scroll(_event=None):
            canvas_w = canvas.winfo_width()
            if canvas_w <= 1:
                return
            target_w = min(content_w, max(460, canvas_w - 20))
            x_pos = max(0, (canvas_w - target_w) // 2)
            canvas.itemconfig(win_id, width=target_w)
            canvas.coords(win_id, x_pos, 0)
            req_h = container.winfo_reqheight()
            canvas.configure(scrollregion=(0, 0, canvas_w, req_h))
            if req_h > canvas.winfo_height() > 1:
                if not v_scroll.winfo_ismapped():
                    v_scroll.pack(side="right", fill="y")
            else:
                if v_scroll.winfo_ismapped():
                    v_scroll.pack_forget()

        container.bind("<Configure>", _sync_scroll)
        canvas.bind("<Configure>", _sync_scroll)
        canvas.bind_all(
            "<MouseWheel>",
            lambda e: canvas.yview_scroll(int(-1 * (e.delta / 120)), "units") if v_scroll.winfo_ismapped() else None
        )

        # ---- Section 1: Duration & Finish Message ----
        dur_sec = self.make_section(container, "Duration")

        hms_row = tk.Frame(dur_sec, bg=self.SURFACE_BG)
        hms_row.pack(pady=(2, 12))

        self.hours_entry = self._create_hms_box(hms_row, "HRS", self.settings["hours"], 0)
        tk.Label(hms_row, text=":", bg=self.SURFACE_BG, fg=self.TEXT_MUTED, font=("Consolas", 20)).grid(row=0, column=1, padx=8, pady=(0, 14))
        self.minutes_entry = self._create_hms_box(hms_row, "MIN", self.settings["minutes"], 2)
        tk.Label(hms_row, text=":", bg=self.SURFACE_BG, fg=self.TEXT_MUTED, font=("Consolas", 20)).grid(row=0, column=3, padx=8, pady=(0, 14))
        self.seconds_entry = self._create_hms_box(hms_row, "SEC", self.settings["seconds"], 4)

        tk.Frame(dur_sec, bg=self.BORDER, height=1).pack(fill="x", pady=(0, 12))

        finish_row = tk.Frame(dur_sec, bg=self.SURFACE_BG)
        finish_row.pack(fill="x")
        tk.Label(finish_row, text="Finish message", bg=self.SURFACE_BG, fg=self.TEXT_SECONDARY, font=("Segoe UI", 10)).pack(side="left", padx=(0, 12))
        self.message_entry = self.make_entry(finish_row, width=36)
        self.message_entry.insert(0, self.settings["message"])
        self.message_entry.pack(side="left", fill="x", expand=True, ipady=5)

        # ---- Section 2: Display & Sound ----
        disp_sec = self.make_section(container, "Display & Sound")

        top_row = tk.Frame(disp_sec, bg=self.SURFACE_BG)
        top_row.pack(fill="x", pady=(0, 12))

        tk.Label(top_row, text="Font size", bg=self.SURFACE_BG, fg=self.TEXT_SECONDARY, font=("Segoe UI", 10)).pack(side="left")
        self.font_size_entry = self.make_entry(top_row, width=6, font=("Consolas", 10), justify="center")
        self.font_size_entry.insert(0, str(self.settings["font_size"]))
        self.font_size_entry.pack(side="left", padx=(8, 4), ipady=4)
        tk.Label(top_row, text=f"({self.MIN_FONT_SIZE}–{self.MAX_FONT_SIZE})", bg=self.SURFACE_BG, fg=self.TEXT_MUTED, font=("Segoe UI", 9)).pack(side="left")

        self.alarm_enabled = bool(self.settings["alarm_sound"])
        alarm_wrap = tk.Frame(top_row, bg=self.SURFACE_BG, cursor="hand2")
        alarm_wrap.pack(side="right")
        tk.Label(alarm_wrap, text="Alarm sound", bg=self.SURFACE_BG, fg=self.TEXT_SECONDARY, font=("Segoe UI", 10)).pack(side="left", padx=(0, 8))
        self.alarm_pill = tk.Label(
            alarm_wrap,
            text="ON" if self.alarm_enabled else "OFF",
            bg=self.TOGGLE_ON if self.alarm_enabled else self.TOGGLE_OFF,
            fg=self.TEXT_PRIMARY,
            font=("Segoe UI", 8, "bold"),
            width=5,
            pady=3,
            cursor="hand2"
        )
        self.alarm_pill.pack(side="left")
        alarm_wrap.bind("<Button-1>", self.toggle_alarm)
        self.alarm_pill.bind("<Button-1>", self.toggle_alarm)

        tk.Frame(disp_sec, bg=self.BORDER, height=1).pack(fill="x", pady=(0, 12))

        color_row = tk.Frame(disp_sec, bg=self.SURFACE_BG)
        color_row.pack(fill="x")

        self.text_swatch, self.text_hex_lbl = self._make_color_picker(
            color_row, "Text colour", self.settings["text_color"], self.pick_text_color
        )
        self.bg_swatch, self.bg_hex_lbl = self._make_color_picker(
            color_row, "Background colour", self.settings["bg_color"], self.pick_bg_color, padx=(12, 0)
        )

        # ---- Section 3: Scheduled Messages ----
        sched_sec = self.make_section(container, "Scheduled Messages")

        msg_row = tk.Frame(sched_sec, bg=self.SURFACE_BG)
        msg_row.pack(fill="x", pady=(0, 10))
        tk.Label(msg_row, text="Message", bg=self.SURFACE_BG, fg=self.TEXT_SECONDARY, font=("Segoe UI", 10)).pack(side="left", padx=(0, 10))
        self.sched_msg_entry = self.make_entry(msg_row, width=40)
        self.sched_msg_entry.pack(side="left", fill="x", expand=True, ipady=5)

        mode_row = tk.Frame(sched_sec, bg=self.SURFACE_BG)
        mode_row.pack(fill="x", pady=(0, 10))

        self.sched_mode = "remaining"
        seg_track = tk.Frame(mode_row, bg=self.INPUT_BG, highlightbackground=self.BORDER, highlightthickness=1, padx=2, pady=2)
        seg_track.pack(side="left")

        self.mode_buttons = {}
        for mode_key, label in (
            ("before_start", "Before start"),
            ("remaining", "Remaining"),
            ("elapsed", "Elapsed"),
            ("after_finish", "After finish"),
        ):
            btn = tk.Label(
                seg_track,
                text=label,
                bg=self.INPUT_BG,
                fg=self.TEXT_MUTED,
                font=("Segoe UI", 9),
                padx=9,
                pady=4,
                cursor="hand2"
            )
            btn.pack(side="left")
            btn.bind("<Button-1>", lambda _e, m=mode_key: self.set_sched_mode(m))
            self.mode_buttons[mode_key] = btn
        self.set_sched_mode("remaining")

        self.make_button(
            mode_row,
            "Add",
            self.add_scheduled_message,
            font=("Segoe UI", 9, "bold"),
            padx=16,
            pady=4
        ).pack(side="right")

        timing_row = tk.Frame(sched_sec, bg=self.SURFACE_BG)
        timing_row.pack(fill="x", pady=(0, 10))

        tk.Label(timing_row, text="At (H:M:S)", bg=self.SURFACE_BG, fg=self.TEXT_SECONDARY, font=("Segoe UI", 9)).pack(side="left")
        self.sched_trig_h = self._make_small_num_entry(timing_row, "0")
        self.sched_trig_m = self._make_small_num_entry(timing_row, "0")
        self.sched_trig_s = self._make_small_num_entry(timing_row, "0")

        tk.Label(timing_row, text="Show for (H:M:S)", bg=self.SURFACE_BG, fg=self.TEXT_SECONDARY, font=("Segoe UI", 9)).pack(side="left", padx=(20, 0))
        self.sched_dur_h = self._make_small_num_entry(timing_row, "0")
        self.sched_dur_m = self._make_small_num_entry(timing_row, "0")
        self.sched_dur_s = self._make_small_num_entry(timing_row, "10")

        self.sched_list_frame = tk.Frame(
            sched_sec,
            bg=self.INPUT_BG,
            highlightbackground=self.BORDER,
            highlightthickness=1,
            padx=8,
            pady=6
        )
        self.sched_list_frame.pack(fill="x")
        self.refresh_scheduled_list()

        self.setup_root.mainloop()

    def _create_hms_box(self, parent, label_text, default_val, col):
        box = tk.Frame(parent, bg=self.SURFACE_BG)
        box.grid(row=0, column=col)
        entry = self.make_entry(box, width=4, font=("Consolas", 20, "bold"), justify="center")
        entry.insert(0, str(default_val))
        entry.pack(ipady=6)
        tk.Label(box, text=label_text, bg=self.SURFACE_BG, fg=self.TEXT_MUTED, font=("Segoe UI", 7, "bold")).pack(pady=(4, 0))
        return entry

    def _make_small_num_entry(self, parent, default_val):
        e = self.make_entry(parent, width=3, font=("Consolas", 9), justify="center")
        e.insert(0, default_val)
        e.pack(side="left", padx=(4, 0), ipady=3)
        return e

    def _make_color_picker(self, parent, label, initial_hex, command, padx=(0, 0)):
        tile = tk.Frame(
            parent,
            bg=self.SURFACE_ALT,
            highlightbackground=self.BORDER,
            highlightthickness=1,
            padx=10,
            pady=6,
            cursor="hand2"
        )
        tile.pack(side="left", fill="x", expand=True, padx=padx)

        swatch = tk.Label(tile, bg=initial_hex, width=2, highlightbackground=self.BORDER, highlightthickness=1)
        swatch.pack(side="left", padx=(0, 10), ipady=2)

        text_lbl = tk.Label(tile, text=label, bg=self.SURFACE_ALT, fg=self.TEXT_PRIMARY, font=("Segoe UI", 9))
        text_lbl.pack(side="left")

        hex_lbl = tk.Label(tile, text=initial_hex.upper(), bg=self.SURFACE_ALT, fg=self.TEXT_MUTED, font=("Consolas", 9))
        hex_lbl.pack(side="right")

        for w in (tile, swatch, text_lbl, hex_lbl):
            w.bind("<Button-1>", lambda _e: command())
        return swatch, hex_lbl

    def toggle_alarm(self, _event=None):
        self.alarm_enabled = not self.alarm_enabled
        self.alarm_pill.config(
            text="ON" if self.alarm_enabled else "OFF",
            bg=self.TOGGLE_ON if self.alarm_enabled else self.TOGGLE_OFF
        )

    def set_sched_mode(self, mode):
        self.sched_mode = mode
        for key, btn in self.mode_buttons.items():
            if key == mode:
                btn.config(bg=self.SURFACE_ALT, fg=self.TEXT_PRIMARY, font=("Segoe UI", 9, "bold"))
            else:
                btn.config(bg=self.INPUT_BG, fg=self.TEXT_MUTED, font=("Segoe UI", 9))

    def toggle_setup_fullscreen(self, event=None):
        self.setup_fullscreen = not self.setup_fullscreen
        self.setup_root.attributes("-fullscreen", self.setup_fullscreen)

    def exit_setup_fullscreen(self, event=None):
        if self.setup_fullscreen:
            self.setup_fullscreen = False
            self.setup_root.attributes("-fullscreen", False)

    def refresh_scheduled_list(self):
        for w in self.sched_list_frame.winfo_children():
            w.destroy()

        if not self.settings["scheduled_messages"]:
            tk.Label(
                self.sched_list_frame,
                text="No scheduled messages added.",
                bg=self.INPUT_BG,
                fg=self.TEXT_MUTED,
                font=("Segoe UI", 9),
                pady=10
            ).pack(anchor="center")
            return

        for idx, item in enumerate(self.settings["scheduled_messages"]):
            row = tk.Frame(self.sched_list_frame, bg=self.INPUT_BG)
            row.pack(fill="x", pady=2)

            mode_tag = self.MODE_LABELS.get(item.get("mode", "remaining"), "REM")
            trig = self.format_hms(item["trigger"])
            dur = self.format_hms(item["duration"])

            tk.Label(
                row,
                text=mode_tag,
                bg=self.SURFACE_ALT,
                fg=self.TEXT_SECONDARY,
                font=("Consolas", 8, "bold"),
                width=6,
                pady=1
            ).pack(side="left", padx=(0, 6))

            tk.Label(
                row,
                text=f"{trig}  (+{dur})",
                bg=self.INPUT_BG,
                fg=self.TEXT_MUTED,
                font=("Consolas", 9)
            ).pack(side="left", padx=(0, 10))

            tk.Label(
                row,
                text=item["text"],
                bg=self.INPUT_BG,
                fg=self.TEXT_PRIMARY,
                font=("Segoe UI", 9),
                anchor="w"
            ).pack(side="left", fill="x", expand=True)

            rm = tk.Label(
                row,
                text="×",
                bg=self.INPUT_BG,
                fg=self.TEXT_MUTED,
                font=("Segoe UI", 11, "bold"),
                padx=6,
                cursor="hand2"
            )
            rm.pack(side="right")
            rm.bind("<Button-1>", lambda _e, i=idx: self.remove_scheduled_index(i))
            rm.bind("<Enter>", lambda _e, w=rm: w.config(fg=self.TEXT_PRIMARY))
            rm.bind("<Leave>", lambda _e, w=rm: w.config(fg=self.TEXT_MUTED))

    def remove_scheduled_index(self, idx):
        if 0 <= idx < len(self.settings["scheduled_messages"]):
            del self.settings["scheduled_messages"][idx]
            self.refresh_scheduled_list()

    def add_scheduled_message(self):
        self.clear_setup_error()
        text = self.sched_msg_entry.get().strip()
        if not text:
            self.show_setup_error("Scheduled message text cannot be empty.")
            return

        mode = self.sched_mode
        try:
            _, _, _, trigger_secs = self.parse_hms(
                self.sched_trig_h.get(),
                self.sched_trig_m.get(),
                self.sched_trig_s.get(),
                "Trigger time"
            )
            _, _, _, duration_secs = self.parse_hms(
                self.sched_dur_h.get(),
                self.sched_dur_m.get(),
                self.sched_dur_s.get(),
                "Display duration"
            )
        except ValueError as exc:
            self.show_setup_error(str(exc))
            return

        if mode == "remaining" and trigger_secs <= 0:
            self.show_setup_error("Remaining trigger time must be at least 1 second (00:00:00 is reserved for the finish message).")
            return
        if duration_secs <= 0:
            self.show_setup_error("Display duration must be at least 1 second.")
            return

        self.settings["scheduled_messages"].append({
            "mode": mode,
            "trigger": trigger_secs,
            "duration": duration_secs,
            "text": text
        })
        self.refresh_scheduled_list()
        self.sched_msg_entry.delete(0, tk.END)

    def pick_text_color(self):
        c = colorchooser.askcolor(initialcolor=self.settings["text_color"])
        if c[1]:
            self.settings["text_color"] = c[1]
            self.text_swatch.config(bg=c[1])
            self.text_hex_lbl.config(text=c[1].upper())

    def pick_bg_color(self):
        c = colorchooser.askcolor(initialcolor=self.settings["bg_color"])
        if c[1]:
            self.settings["bg_color"] = c[1]
            self.bg_swatch.config(bg=c[1])
            self.bg_hex_lbl.config(text=c[1].upper())

    def start_timer(self):
        self.clear_setup_error()
        try:
            self.hours, self.minutes, self.seconds, total_seconds = self.parse_hms(
                self.hours_entry.get(),
                self.minutes_entry.get(),
                self.seconds_entry.get(),
                "Timer"
            )
        except ValueError as exc:
            self.show_setup_error(str(exc))
            return

        if total_seconds <= 0:
            self.show_setup_error("Timer duration must be at least 1 second.")
            return

        try:
            font_size = int(self.font_size_entry.get().strip())
        except ValueError:
            self.show_setup_error("Font size must be a whole number.")
            return

        if not (self.MIN_FONT_SIZE <= font_size <= self.MAX_FONT_SIZE):
            self.show_setup_error(
                f"Font size must be between {self.MIN_FONT_SIZE} and {self.MAX_FONT_SIZE}."
            )
            return

        finish_message = self.message_entry.get().strip()
        if not finish_message:
            self.show_setup_error("Finish message cannot be empty.")
            return

        for item in self.settings["scheduled_messages"]:
            mode = item.get("mode", "remaining")
            if mode == "remaining" and item["trigger"] > total_seconds:
                self.show_setup_error(
                    f"Scheduled message '{item['text']}' triggers at {self.format_hms(item['trigger'])} remaining, "
                    f"which exceeds the timer duration ({self.format_hms(total_seconds)})."
                )
                return
            if mode == "elapsed" and item["trigger"] >= total_seconds:
                self.show_setup_error(
                    f"Scheduled message '{item['text']}' triggers at {self.format_hms(item['trigger'])} elapsed, "
                    f"which must be less than the timer duration ({self.format_hms(total_seconds)})."
                )
                return

        self.settings["hours"] = self.hours
        self.settings["minutes"] = self.minutes
        self.settings["seconds"] = self.seconds
        self.settings["message"] = finish_message
        self.settings["font_size"] = font_size
        self.settings["alarm_sound"] = self.alarm_enabled

        self.setup_root.destroy()
        self.show_timer()

    # ---------------- Fullscreen Timer ----------------
    def show_timer(self):
        self.root = tk.Tk()
        self.root.title("Timer")
        self.root.attributes("-fullscreen", True)
        self.root.configure(bg=self.settings["bg_color"])
        self.root.bind("<Escape>", self.return_to_setup)
        self.root.bind("<space>", self.toggle_start_pause)
        self.root.protocol("WM_DELETE_WINDOW", self.return_to_setup)

        self.wrap_width = max(300, self.root.winfo_screenwidth() - 160)
        self.sched_font_size = max(16, self.settings["font_size"] // 3)

        # Stacked container anchored above the main timer so multiple active messages never overlap
        self.messages_container = tk.Frame(self.root, bg=self.settings["bg_color"])
        self.messages_container.place(relx=0.5, rely=0.31, anchor="s")

        # Timer label
        self.timer_label = tk.Label(
            self.root,
            text="",
            font=(self.settings["font_name"], self.settings["font_size"], "bold"),
            fg=self.settings["text_color"],
            bg=self.settings["bg_color"]
        )
        self.timer_label.place(relx=0.5, rely=0.45, anchor="center")

        # Finish message label (hidden initially)
        self.message_label = tk.Label(
            self.root,
            text="",
            font=(self.settings["font_name"], self.settings["font_size"], "bold"),
            fg=self.settings["text_color"],
            bg=self.settings["bg_color"],
            wraplength=self.wrap_width,
            justify="center"
        )

        # Current system time (HH:MM)
        clock_font_size = max(12, self.settings["font_size"] // 7)
        self.clock_label = tk.Label(
            self.root,
            text="",
            font=(self.settings["font_name"], clock_font_size),
            fg=self.settings["text_color"],
            bg=self.settings["bg_color"]
        )
        self.clock_label.place(relx=0.5, rely=0.59, anchor="center")
        self.update_clock()

        # Minimal bottom control bar
        bottom_frame = tk.Frame(self.root, bg=self.settings["bg_color"])
        bottom_frame.pack(side="bottom", pady=34)

        button_frame = tk.Frame(bottom_frame, bg=self.settings["bg_color"])
        button_frame.pack()

        ctrl_font = ("Segoe UI", 11, "bold")
        self.make_button(
            button_frame, "Start", self.start_countdown,
            bg="#18191d", fg="#f0f2f5", hover_bg="#282b33",
            border="#343842", font=ctrl_font, padx=26, pady=9
        ).grid(row=0, column=0, padx=8)

        self.make_button(
            button_frame, "Pause", self.pause_timer,
            bg="#18191d", fg="#f0f2f5", hover_bg="#282b33",
            border="#343842", font=ctrl_font, padx=26, pady=9
        ).grid(row=0, column=1, padx=8)

        self.make_button(
            button_frame, "Reset", self.reset_timer,
            bg="#18191d", fg="#f0f2f5", hover_bg="#282b33",
            border="#343842", font=ctrl_font, padx=26, pady=9
        ).grid(row=0, column=2, padx=8)

        tk.Label(
            bottom_frame,
            text="Space to start/pause  ·  Esc for setup",
            font=("Segoe UI", 10),
            fg=self.settings["text_color"],
            bg=self.settings["bg_color"]
        ).pack(pady=(10, 0))

        # Timer state
        self.total_seconds = self.hours * 3600 + self.minutes * 60 + self.seconds
        self.seconds_left = self.total_seconds
        self.phase = "before_start"  # "before_start" -> "running" -> "finished"
        self.running = False
        self.pre_start_elapsed = 0
        self.post_finish_elapsed = 0
        self.triggered_indices = set()
        self.active_messages = []  # list of {"text": str, "remaining": int}

        self.update_label()
        self.check_phase_messages()
        self.tick_after_id = self.root.after(1000, self.tick)
        self.root.focus_force()
        self.root.mainloop()

    def update_label(self):
        self.timer_label.config(text=self.format_hms(self.seconds_left))

    def update_clock(self):
        now = datetime.now().strftime("%H:%M")
        self.clock_label.config(text=now)
        self.clock_after_id = self.root.after(500, self.update_clock)

    def render_active_messages(self):
        """Render all active messages in a non-overlapping vertical stack."""
        for w in self.messages_container.winfo_children():
            w.destroy()

        for msg in self.active_messages:
            tk.Label(
                self.messages_container,
                text=msg["text"],
                font=(self.settings["font_name"], self.sched_font_size, "bold"),
                fg=self.settings["bg_color"],
                bg=self.settings["text_color"],
                padx=28,
                pady=10,
                wraplength=self.wrap_width,
                justify="center"
            ).pack(pady=4)

    def age_active_messages(self):
        """Decrement remaining display time for active messages and remove expired ones."""
        if not self.active_messages:
            return
        updated = []
        changed = False
        for msg in self.active_messages:
            if msg["remaining"] > 1:
                updated.append({"text": msg["text"], "remaining": msg["remaining"] - 1})
            else:
                changed = True
        self.active_messages = updated
        if changed:
            self.render_active_messages()

    def check_phase_messages(self):
        """Trigger any scheduled messages matching the current phase and timestamp."""
        added = False
        elapsed_seconds = self.total_seconds - self.seconds_left

        for idx, item in enumerate(self.settings["scheduled_messages"]):
            if idx in self.triggered_indices:
                continue
            mode = item.get("mode", "remaining")
            matched = False
            if self.phase == "before_start" and mode == "before_start":
                matched = (self.pre_start_elapsed == item["trigger"])
            elif self.phase == "running":
                if mode == "remaining":
                    matched = (self.seconds_left == item["trigger"])
                elif mode == "elapsed":
                    matched = (elapsed_seconds == item["trigger"])
            elif self.phase == "finished" and mode == "after_finish":
                matched = (self.post_finish_elapsed == item["trigger"])

            if matched:
                self.triggered_indices.add(idx)
                self.active_messages.append({"text": item["text"], "remaining": item["duration"]})
                added = True

        if added:
            self.render_active_messages()

    # ---------------- Countdown & Tick ----------------
    def toggle_start_pause(self, event=None):
        if self.running:
            self.pause_timer()
        else:
            self.start_countdown()
        return "break"

    def start_countdown(self):
        if self.phase == "finished":
            return
        if not self.running and self.seconds_left > 0:
            self.phase = "running"
            self.running = True
            self.check_phase_messages()

    def pause_timer(self):
        if self.running:
            self.running = False

    def reset_timer(self):
        self.running = False
        self.phase = "before_start"
        self.seconds_left = self.total_seconds
        self.pre_start_elapsed = 0
        self.post_finish_elapsed = 0
        self.triggered_indices.clear()
        self.active_messages.clear()
        self.render_active_messages()
        self.message_label.place_forget()
        self.update_label()
        self.timer_label.place(relx=0.5, rely=0.45, anchor="center")
        self.check_phase_messages()

    def tick(self):
        """Unified 1-second tick handling active messages and before/during/after phases."""
        self.age_active_messages()

        if self.phase == "before_start":
            self.pre_start_elapsed += 1
            self.check_phase_messages()
        elif self.phase == "running" and self.running:
            if self.seconds_left > 0:
                self.seconds_left -= 1
                self.update_label()
                if self.seconds_left > 0:
                    self.check_phase_messages()
                else:
                    self.finish_countdown()
        elif self.phase == "finished":
            self.post_finish_elapsed += 1
            self.check_phase_messages()

        self.tick_after_id = self.root.after(1000, self.tick)

    def finish_countdown(self):
        self.running = False
        self.phase = "finished"
        self.post_finish_elapsed = 0
        self.timer_label.place_forget()
        self.message_label.config(text=self.settings["message"])
        self.message_label.place(relx=0.5, rely=0.45, anchor="center")
        if self.settings["alarm_sound"]:
            if winsound is not None:
                try:
                    winsound.Beep(1000, 1200)
                except RuntimeError:
                    self.root.bell()
            else:
                self.root.bell()
        self.check_phase_messages()

    # ---------------- Return to setup ----------------
    def return_to_setup(self, event=None):
        self.running = False
        if self.tick_after_id is not None:
            self.root.after_cancel(self.tick_after_id)
            self.tick_after_id = None
        if self.clock_after_id is not None:
            self.root.after_cancel(self.clock_after_id)
            self.clock_after_id = None
        self.root.destroy()
        self.show_setup()


if __name__ == "__main__":
    TimerApp()
