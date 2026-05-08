"""
Pomodoro Timer - 桌面番茄钟
A clean, full-featured Pomodoro timer application built with Python tkinter.
"""

import tkinter as tk
from tkinter import ttk
import time
import json
from pathlib import Path


class PomodoroTimer:
    # Color scheme
    COLORS = {
        "bg": "#1e1e2e",
        "fg": "#cdd6f4",
        "accent": "#f38ba8",  # pink-red for work
        "accent_break": "#a6e3a1",  # green for break
        "accent_long_break": "#89b4fa",  # blue for long break
        "button_bg": "#313244",
        "button_hover": "#45475a",
        "text_secondary": "#6c7086",
        "progress_bg": "#313244",
        "card_bg": "#181825",
        "highlight": "#f5c2e7",
    }

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Pomodoro Timer")
        self.root.geometry("480x620")
        self.root.minsize(420, 560)
        self.root.configure(bg=self.COLORS["bg"])
        self.root.resizable(False, False)

        # Settings
        self.settings_file = Path.home() / ".pomodoro_settings.json"
        self.load_settings()

        # Timer state
        self.mode = "work"  # work, break, long_break
        self.time_left = self.settings["work_time"] * 60
        self.is_running = False
        self.is_paused = False
        self.completed_sessions = 0
        self.current_session = 0
        self.timer_id = None
        self.last_tick = None
        self.settings_panel = None
        self.progress_width = 400  # cached canvas width

        # Setup UI
        self.setup_styles()
        self.build_ui()
        self.update_display()
        self.update_stats()

        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Center window after layout settles
        self.root.update_idletasks()
        self.center_window()

        # Bind canvas resize to update cached width
        self.progress_canvas.bind("<Configure>", self.on_progress_configure)

        # Keyboard shortcuts
        self.root.bind("<space>", self.toggle_timer)
        self.root.bind("<KeyPress-r>", self.reset_timer)
        self.root.bind("<KeyPress-1>", lambda e: self.switch_mode("work"))
        self.root.bind("<KeyPress-2>", lambda e: self.switch_mode("break"))
        self.root.bind("<KeyPress-3>", lambda e: self.switch_mode("long_break"))

    def center_window(self):
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"+{x}+{y}")

    def on_progress_configure(self, event):
        self.progress_width = event.width

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("Timer.TLabel",
                        background=self.COLORS["bg"],
                        foreground=self.COLORS["fg"],
                        font=("Helvetica", 14, "bold"))

        style.configure("Status.TLabel",
                        background=self.COLORS["bg"],
                        foreground=self.COLORS["accent"],
                        font=("Helvetica", 16, "bold"))

        style.configure("Tab.TButton",
                        background=self.COLORS["button_bg"],
                        foreground=self.COLORS["fg"],
                        font=("Helvetica", 11),
                        borderwidth=0,
                        padding=(16, 8))

        style.map("Tab.TButton",
                  background=[("selected", self.COLORS["accent"]),
                              ("active", self.COLORS["button_hover"])],
                  foreground=[("selected", self.COLORS["bg"]),
                              ("active", self.COLORS["fg"])])

        style.configure("TimerBtn.TButton",
                        font=("Helvetica", 12, "bold"),
                        borderwidth=0,
                        padding=(24, 10))

        style.configure("Settings.TLabel",
                        background=self.COLORS["card_bg"],
                        foreground=self.COLORS["fg"],
                        font=("Helvetica", 11))

        style.configure("Settings.TEntry",
                        fieldbackground=self.COLORS["button_bg"],
                        foreground=self.COLORS["fg"],
                        borderwidth=1)

    def build_ui(self):
        # Main container with padding
        main_frame = tk.Frame(self.root, bg=self.COLORS["bg"])
        main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=20)

        # ========== HEADER ==========
        header = tk.Frame(main_frame, bg=self.COLORS["bg"])
        header.pack(fill=tk.X, pady=(0, 10))

        tk.Label(header, text="🍅", font=("Segoe UI Emoji", 28),
                 bg=self.COLORS["bg"]).pack(side=tk.LEFT, padx=(0, 8))

        title_frame = tk.Frame(header, bg=self.COLORS["bg"])
        title_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Label(title_frame, text="Pomodoro Timer",
                 font=("Helvetica", 20, "bold"),
                 bg=self.COLORS["bg"], fg=self.COLORS["fg"],
                 anchor="w").pack(fill=tk.X)

        self.session_label = tk.Label(title_frame,
                                      text=f"Session #{self.current_session}",
                                      font=("Helvetica", 11),
                                      bg=self.COLORS["bg"],
                                      fg=self.COLORS["text_secondary"],
                                      anchor="w")
        self.session_label.pack(fill=tk.X)

        # ========== MODE TABS ==========
        self.tab_frame = tk.Frame(main_frame, bg=self.COLORS["card_bg"],
                                  highlightthickness=0)
        self.tab_frame.pack(fill=tk.X, pady=(0, 20))

        tab_inner = tk.Frame(self.tab_frame, bg=self.COLORS["card_bg"])
        tab_inner.pack(pady=4, padx=4)

        self.tab_work = self.make_tab_button(tab_inner, "  Work  ")
        self.tab_work.pack(side=tk.LEFT, padx=2)
        self.tab_work.bind("<Button-1>", lambda e: self.switch_mode("work"))

        self.tab_break = self.make_tab_button(tab_inner, "  Short Break  ")
        self.tab_break.pack(side=tk.LEFT, padx=2)
        self.tab_break.bind("<Button-1>", lambda e: self.switch_mode("break"))

        self.tab_long = self.make_tab_button(tab_inner, "  Long Break  ")
        self.tab_long.pack(side=tk.LEFT, padx=2)
        self.tab_long.bind("<Button-1>", lambda e: self.switch_mode("long_break"))

        self.update_tab_styles()

        # ========== TIMER DISPLAY ==========
        timer_container = tk.Frame(main_frame, bg=self.COLORS["card_bg"],
                                   highlightthickness=0)
        timer_container.pack(fill=tk.X, pady=(0, 20))

        self.timer_label = tk.Label(timer_container,
                                    text="25:00",
                                    font=("Helvetica", 72, "bold"),
                                    bg=self.COLORS["card_bg"],
                                    fg=self.COLORS["accent"])
        self.timer_label.pack(pady=(30, 5))

        self.status_label = tk.Label(timer_container,
                                     text="Ready to focus",
                                     font=("Helvetica", 13),
                                     bg=self.COLORS["card_bg"],
                                     fg=self.COLORS["text_secondary"])
        self.status_label.pack(pady=(0, 30))

        # Progress bar
        self.progress_frame = tk.Frame(timer_container, bg=self.COLORS["card_bg"])
        self.progress_frame.pack(fill=tk.X, padx=40, pady=(0, 25))

        self.progress_canvas = tk.Canvas(self.progress_frame,
                                         height=6,
                                         bg=self.COLORS["card_bg"],
                                         highlightthickness=0)
        self.progress_canvas.pack(fill=tk.X)

        # Draw progress bar background
        self.progress_bg = self.progress_canvas.create_rectangle(
            0, 0, 1000, 6,
            fill=self.COLORS["progress_bg"],
            outline="", tags="bg"
        )

        # Initial progress bar (empty)
        pw = self.progress_canvas.winfo_reqwidth() - 0
        if pw < 10:
            pw = 400
        self.progress_fill = self.progress_canvas.create_rectangle(
            0, 0, 0, 6,
            fill=self.COLORS["accent"],
            outline="", tags="fill"
        )

        # ========== CONTROLS ==========
        controls = tk.Frame(main_frame, bg=self.COLORS["bg"])
        controls.pack(fill=tk.X, pady=(0, 20))

        # Start / Pause button (main action)
        self.start_btn = tk.Canvas(controls, width=160, height=50,
                                    bg=self.COLORS["bg"],
                                    highlightthickness=0)
        self.start_btn.pack(side=tk.LEFT, padx=(0, 10))
        self.draw_button(self.start_btn, "▶  Start", self.COLORS["accent"])
        self.start_btn.bind("<Button-1>", self.toggle_timer)
        self.start_btn.bind("<Enter>", lambda e: self.start_btn.config(cursor="hand2"))
        self.start_btn.bind("<Leave>", lambda e: self.start_btn.config(cursor=""))

        # Reset button
        self.reset_btn = tk.Canvas(controls, width=120, height=50,
                                    bg=self.COLORS["bg"],
                                    highlightthickness=0)
        self.reset_btn.pack(side=tk.LEFT)
        self.draw_button(self.reset_btn, "↺  Reset", self.COLORS["text_secondary"])
        self.reset_btn.bind("<Button-1>", self.reset_timer)
        self.reset_btn.bind("<Enter>", lambda e: self.reset_btn.config(cursor="hand2"))
        self.reset_btn.bind("<Leave>", lambda e: self.reset_btn.config(cursor=""))

        # ========== STATISTICS ==========
        stats_frame = tk.Frame(main_frame, bg=self.COLORS["bg"])
        stats_frame.pack(fill=tk.X, pady=(0, 15))

        stat_card = tk.Frame(stats_frame, bg=self.COLORS["card_bg"])
        stat_card.pack(fill=tk.X)

        stats_content = tk.Frame(stat_card, bg=self.COLORS["card_bg"])
        stats_content.pack(pady=12, padx=20)

        # Completed sessions
        col1 = tk.Frame(stats_content, bg=self.COLORS["card_bg"])
        col1.pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Label(col1, text="Completed",
                 font=("Helvetica", 10),
                 bg=self.COLORS["card_bg"],
                 fg=self.COLORS["text_secondary"]).pack()

        self.completed_label = tk.Label(col1, text="0",
                                        font=("Helvetica", 22, "bold"),
                                        bg=self.COLORS["card_bg"],
                                        fg=self.COLORS["accent"])
        self.completed_label.pack()

        # Divider
        tk.Frame(stats_content, width=1, bg=self.COLORS["text_secondary"]).pack(
            side=tk.LEFT, fill=tk.Y, padx=15, pady=5
        )

        # Current streak
        col2 = tk.Frame(stats_content, bg=self.COLORS["card_bg"])
        col2.pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Label(col2, text="Streak",
                 font=("Helvetica", 10),
                 bg=self.COLORS["card_bg"],
                 fg=self.COLORS["text_secondary"]).pack()

        self.streak_label = tk.Label(col2, text="0",
                                     font=("Helvetica", 22, "bold"),
                                     bg=self.COLORS["card_bg"],
                                     fg=self.COLORS["highlight"])
        self.streak_label.pack()

        # Divider
        tk.Frame(stats_content, width=1, bg=self.COLORS["text_secondary"]).pack(
            side=tk.LEFT, fill=tk.Y, padx=15, pady=5
        )

        # Total time
        col3 = tk.Frame(stats_content, bg=self.COLORS["card_bg"])
        col3.pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Label(col3, text="Total Focus",
                 font=("Helvetica", 10),
                 bg=self.COLORS["card_bg"],
                 fg=self.COLORS["text_secondary"]).pack()

        self.total_time_label = tk.Label(col3, text="0m",
                                         font=("Helvetica", 22, "bold"),
                                         bg=self.COLORS["card_bg"],
                                         fg=self.COLORS["accent_break"])
        self.total_time_label.pack()

        # ========== SETTINGS ==========
        settings_container = tk.Frame(main_frame, bg=self.COLORS["bg"])
        settings_container.pack(fill=tk.X)

        # Toggle button
        self.settings_expanded = False
        settings_toggle = tk.Frame(settings_container, bg=self.COLORS["bg"])
        settings_toggle.pack(fill=tk.X)

        tk.Frame(settings_toggle, height=1, bg=self.COLORS["progress_bg"]).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10)
        )

        self.settings_toggle_label = tk.Label(settings_toggle,
                              text="⚙ Settings  ▾",
                              font=("Helvetica", 11),
                              bg=self.COLORS["bg"],
                              fg=self.COLORS["text_secondary"],
                              cursor="hand2")
        self.settings_toggle_label.pack(side=tk.RIGHT)
        self.settings_toggle_label.bind("<Button-1>", self.toggle_settings)

        tk.Frame(settings_toggle, height=1, bg=self.COLORS["progress_bg"]).pack(
            side=tk.RIGHT, fill=tk.X, expand=True, padx=(10, 0)
        )

        # Settings panel (initially hidden)
        self.settings_panel = tk.Frame(settings_container,
                                       bg=self.COLORS["card_bg"])
        # Don't pack yet

    def make_tab_button(self, parent, text):
        label = tk.Label(parent, text=text,
                         font=("Helvetica", 11),
                         bg=self.COLORS["button_bg"],
                         fg=self.COLORS["fg"],
                         padx=18, pady=6,
                         cursor="hand2")
        return label

    def update_tab_styles(self):
        """Update tab button colors based on current mode."""
        mode_map = {
            "work": (self.tab_work, self.COLORS["accent"]),
            "break": (self.tab_break, self.COLORS["accent_break"]),
            "long_break": (self.tab_long, self.COLORS["accent_long_break"]),
        }

        for label in [self.tab_work, self.tab_break, self.tab_long]:
            label.config(bg=self.COLORS["button_bg"], fg=self.COLORS["fg"])

        active_label, active_color = mode_map[self.mode]
        active_label.config(bg=active_color, fg=self.COLORS["bg"])

    def draw_button(self, canvas, text, color):
        canvas.delete("all")
        w = int(canvas.cget("width"))
        h = int(canvas.cget("height"))
        r = 8  # corner radius

        # Rounded rectangle
        points = [r, 0, w - r, 0, w, 0, w, r, w, h - r, w, h, w - r, h, r, h, 0, h, 0, h - r, 0, r]
        canvas.create_polygon(points, fill=color, smooth=True, tags="btn_bg")

        # Text
        canvas.create_text(w // 2, h // 2, text=text,
                           font=("Helvetica", 12, "bold"),
                           fill=self.COLORS["bg"],
                           tags="btn_text")

    def toggle_settings(self, event=None):
        self.settings_expanded = not self.settings_expanded
        if self.settings_expanded:
            self.build_settings_panel()
            self.settings_panel.pack(fill=tk.X, pady=(10, 0))
            self.settings_toggle_label.config(text="⚙ Settings  ▴")
        else:
            self.settings_panel.destroy()
            self.settings_panel = None
            self.settings_toggle_label.config(text="⚙ Settings  ▾")

    def build_settings_panel(self):
        self.settings_panel = tk.Frame(self.root,
                                       bg=self.COLORS["card_bg"])
        inner = tk.Frame(self.settings_panel, bg=self.COLORS["card_bg"])
        inner.pack(pady=15, padx=20, fill=tk.X)

        # Row 1: Times
        time_frame = tk.Frame(inner, bg=self.COLORS["card_bg"])
        time_frame.pack(fill=tk.X, pady=(0, 10))

        self.settings_entries = {}
        fields = [
            ("work", "Work (min)", self.settings["work_time"]),
            ("break", "Break (min)", self.settings["break_time"]),
            ("long_break", "Long Break (min)", self.settings["long_break_time"]),
            ("long_break_interval", "Long Break Every", self.settings["long_break_interval"]),
        ]

        for i, (key, label, default) in enumerate(fields):
            f = tk.Frame(time_frame, bg=self.COLORS["card_bg"])
            f.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)

            tk.Label(f, text=label,
                     font=("Helvetica", 10),
                     bg=self.COLORS["card_bg"],
                     fg=self.COLORS["text_secondary"]).pack()

            entry = tk.Entry(f, font=("Helvetica", 12),
                             bg=self.COLORS["button_bg"],
                             fg=self.COLORS["fg"],
                             relief=tk.FLAT,
                             justify=tk.CENTER,
                             width=6,
                             insertbackground=self.COLORS["fg"])
            entry.insert(0, str(default))
            entry.pack(pady=(3, 0))
            self.settings_entries[key] = entry

        # Row 2: Auto-start & Save
        options_frame = tk.Frame(inner, bg=self.COLORS["card_bg"])
        options_frame.pack(fill=tk.X)

        self.auto_start_var = tk.BooleanVar(value=self.settings.get("auto_start", False))
        auto_start_cb = tk.Checkbutton(options_frame,
                                        text="Auto-start next session",
                                        variable=self.auto_start_var,
                                        font=("Helvetica", 10),
                                        bg=self.COLORS["card_bg"],
                                        fg=self.COLORS["fg"],
                                        selectcolor=self.COLORS["button_bg"],
                                        activebackground=self.COLORS["card_bg"],
                                        activeforeground=self.COLORS["fg"],
                                        cursor="hand2")
        auto_start_cb.pack(side=tk.LEFT)

        save_btn = tk.Button(options_frame, text="Save Settings",
                             font=("Helvetica", 10, "bold"),
                             bg=self.COLORS["accent"],
                             fg=self.COLORS["bg"],
                             relief=tk.FLAT,
                             padx=16, pady=4,
                             cursor="hand2",
                             command=self.save_settings_callback)
        save_btn.pack(side=tk.RIGHT)

    def switch_mode(self, mode):
        if self.is_running:
            return  # Don't switch while timer is running
        self.mode = mode
        self.update_tab_styles()
        self.reset_timer_state()
        self.update_display()

    def reset_timer_state(self):
        if self.mode == "work":
            self.time_left = self.settings["work_time"] * 60
        elif self.mode == "break":
            self.time_left = self.settings["break_time"] * 60
        elif self.mode == "long_break":
            self.time_left = self.settings["long_break_time"] * 60
        self.is_running = False
        self.is_paused = False
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None
        self.last_tick = None
        self.update_button("start")

    def toggle_timer(self, event=None):
        if not self.is_running:
            self.start_timer()
        else:
            self.pause_timer()

    def start_timer(self):
        self.is_running = True
        self.is_paused = False
        self.last_tick = time.time()
        self.update_button("pause")
        self.update_status_text()
        self.tick()

    def pause_timer(self):
        self.is_running = False
        self.is_paused = True
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None
        self.update_button("resume")
        self.status_label.config(text="Paused")

    def tick(self):
        if not self.is_running:
            return

        now = time.time()
        elapsed = now - self.last_tick
        self.last_tick = now

        self.time_left = max(0, self.time_left - elapsed)
        self.update_display()

        if self.time_left <= 0:
            self.timer_complete()
            return

        self.timer_id = self.root.after(200, self.tick)

    def timer_complete(self):
        self.is_running = False
        self.is_paused = False
        self.update_button("start")

        if self.mode == "work":
            self.completed_sessions += 1
            self.current_session += 1
            self.play_sound()
            self.update_stats()
            self.save_stats()
            self.session_label.config(text=f"Session #{self.current_session}")

            # Check for long break
            interval = self.settings["long_break_interval"]
            if self.current_session % interval == 0:
                self.mode = "long_break"
            else:
                self.mode = "break"

            self.update_tab_styles()
            self.reset_timer_state()
            self.update_display()
            self.status_label.config(text="Time for a break! 🎉")

            # Auto-start if enabled
            if self.settings.get("auto_start", False):
                self.root.after(1000, self.start_timer)
            return

        # Break completed
        self.play_sound()
        self.mode = "work"
        self.update_tab_styles()
        self.reset_timer_state()
        self.update_display()
        self.status_label.config(text="Break over! Let's focus! 💪")

        if self.settings.get("auto_start", False):
            self.root.after(1000, self.start_timer)

    def play_sound(self):
        """Play notification sound."""
        try:
            import winsound
            winsound.PlaySound("SystemExclamation", winsound.SND_ALIAS)
        except Exception:
            pass  # Sound not available

    def reset_timer(self, event=None):
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None
        self.is_running = False
        self.is_paused = False
        self.last_tick = None
        self.update_button("start")
        self.reset_timer_state()
        self.update_display()
        self.status_label.config(text="Timer reset")

    def update_display(self):
        """Update timer display and progress bar."""
        total_seconds = int(self.time_left)
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        self.timer_label.config(text=f"{minutes:02d}:{seconds:02d}")

        # Update progress bar
        if self.mode == "work":
            total = self.settings["work_time"] * 60
            color = self.COLORS["accent"]
        elif self.mode == "break":
            total = self.settings["break_time"] * 60
            color = self.COLORS["accent_break"]
        else:
            total = self.settings["long_break_time"] * 60
            color = self.COLORS["accent_long_break"]

        self.timer_label.config(fg=color)

        # Update progress fill
        if total > 0:
            fraction = 1 - (self.time_left / total)
            fill_width = int(self.progress_width * fraction)
            self.progress_canvas.coords(self.progress_fill, 0, 0,
                                        fill_width, 6)
            self.progress_canvas.itemconfig(self.progress_fill, fill=color)

        self.update_status_text()

    def update_status_text(self):
        if not self.is_running:
            return
        status_map = {
            "work": "Focus time!",
            "break": "Take a short break",
            "long_break": "Take a long break",
        }
        self.status_label.config(text=status_map.get(self.mode, ""))

    def update_button(self, state):
        """Update the main button appearance."""
        if state == "start":
            self.draw_button(self.start_btn, "▶  Start",
                             self.COLORS["accent"])
        elif state == "pause":
            self.draw_button(self.start_btn, "⏸  Pause",
                             self.COLORS["accent_break"])
        elif state == "resume":
            self.draw_button(self.start_btn, "▶  Resume",
                             self.COLORS["highlight"])

    def update_stats(self):
        """Update statistics display."""
        self.completed_label.config(text=str(self.completed_sessions))
        total_minutes = self.completed_sessions * self.settings["work_time"]
        if total_minutes < 60:
            self.total_time_label.config(text=f"{total_minutes}m")
        else:
            h = total_minutes // 60
            m = total_minutes % 60
            self.total_time_label.config(text=f"{h}h {m}m")

        # Streak is sessions since last long break
        streak = self.current_session % self.settings["long_break_interval"]
        if streak == 0 and self.completed_sessions > 0:
            streak = self.settings["long_break_interval"]
        self.streak_label.config(text=str(streak))

    def load_settings(self):
        """Load settings from file or use defaults."""
        defaults = {
            "work_time": 25,
            "break_time": 5,
            "long_break_time": 15,
            "long_break_interval": 4,
            "auto_start": False,
            "completed_sessions": 0,
            "current_session": 0,
        }
        try:
            if self.settings_file.exists():
                with open(self.settings_file) as f:
                    saved = json.load(f)
                defaults.update(saved)
        except Exception:
            pass
        self.settings = defaults
        self.completed_sessions = defaults["completed_sessions"]
        self.current_session = defaults["current_session"]

    def save_stats(self):
        """Persist current stats to settings file."""
        self.settings["completed_sessions"] = self.completed_sessions
        self.settings["current_session"] = self.current_session
        try:
            with open(self.settings_file, "w") as f:
                json.dump(self.settings, f, indent=2)
        except Exception:
            pass

    def save_settings_callback(self):
        """Save settings from the settings panel."""
        try:
            self.settings["work_time"] = max(1, int(self.settings_entries["work"].get()))
            self.settings["break_time"] = max(1, int(self.settings_entries["break"].get()))
            self.settings["long_break_time"] = max(1, int(self.settings_entries["long_break"].get()))
            self.settings["long_break_interval"] = max(1, int(self.settings_entries["long_break_interval"].get()))
            self.settings["auto_start"] = self.auto_start_var.get()
        except ValueError:
            return

        # Persist stats along with settings
        self.settings["completed_sessions"] = self.completed_sessions
        self.settings["current_session"] = self.current_session
        try:
            with open(self.settings_file, "w") as f:
                json.dump(self.settings, f, indent=2)
        except Exception:
            pass

        self.reset_timer_state()
        self.update_display()
        self.update_stats()

        # Refresh settings panel if open
        if self.settings_expanded:
            self.settings_panel.destroy()
            self.build_settings_panel()
            self.settings_panel.pack(fill=tk.X, pady=(10, 0))

        # Show feedback
        self.status_label.config(text="Settings saved!")
        self.root.after(2000, lambda: self.status_label.config(
            text="Ready to focus"))

    def on_closing(self):
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = PomodoroTimer()
    app.run()
