import ctypes
import ctypes.wintypes
import threading
import time
from datetime import datetime

# Distraction app/site keywords → max allowed minutes
DISTRACTIONS = {
    "youtube":   15,
    "instagram": 10,
    "facebook":  10,
    "twitter":   10,
    "x.com":     10,
    "netflix":   30,
    "reddit":    15,
    "reels":     10,
    "shorts":    10,
    "tiktok":    10,
    "prime video": 30,
}

CHECK_INTERVAL = 30  # seconds between window title checks

class FocusMonitor:
    def __init__(self, speaker, memory=None):
        self.speaker  = speaker
        self.memory   = memory
        self.running  = False
        self.thread   = None

        # {app_keyword: minutes_spent_so_far}
        self.time_on  = {k: 0 for k in DISTRACTIONS}
        self.last_app = None
        self.nudge_count = {k: 0 for k in DISTRACTIONS}   # avoid spamming

        # Custom nudges — makes it feel personal
        self.nudges = [
            "Bro you've been on {app} for {mins} minutes.",
            "Hey, {app} for {mins} minutes straight. Maybe take a break?",
            "{mins} minutes on {app}. Just saying.",
            "Still on {app}? That's {mins} minutes now.",
            "Aye, {app} can wait. {mins} minutes gone.",
        ]
        self._nudge_index = 0

    # ── WINDOW DETECTION ────────────────────────────────────────────────
    def _get_active_window_title(self) -> str:
        try:
            hwnd   = ctypes.windll.user32.GetForegroundWindow()
            length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            buf    = ctypes.create_unicode_buffer(length + 1)
            ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
            return buf.value.lower()
        except Exception:
            return ""

    def _detect_distraction(self, title: str) -> str | None:
        for keyword in DISTRACTIONS:
            if keyword in title:
                return keyword
        return None

    # ── NUDGE ────────────────────────────────────────────────────────────
    def _nudge(self, app: str, minutes: int):
        template = self.nudges[self._nudge_index % len(self.nudges)]
        self._nudge_index += 1
        msg = template.format(app=app, mins=minutes)
        print(f"[ADVENT Focus] {msg}")
        self.speaker.say(msg)

        if self.memory:
            self.memory.log("focus_monitor", "nudge", msg)

    # ── MAIN MONITOR LOOP ────────────────────────────────────────────────
    def _monitor_loop(self):
        print("[ADVENT] Focus monitor running in background.")
        while self.running:
            title = self._get_active_window_title()
            distraction = self._detect_distraction(title)

            if distraction:
                if self.last_app == distraction:
                    # Same app — accumulate time
                    self.time_on[distraction] += CHECK_INTERVAL / 60  # in minutes
                else:
                    # Switched to new distraction — reset others
                    for k in self.time_on:
                        if k != distraction:
                            self.time_on[k] = 0
                    self.last_app = distraction

                mins_spent = self.time_on[distraction]
                threshold  = DISTRACTIONS[distraction]

                # Nudge when threshold crossed, then every threshold/2 minutes after
                nudge_due = (
                    mins_spent >= threshold and
                    self.nudge_count[distraction] == 0
                ) or (
                    mins_spent >= threshold and
                    (mins_spent - threshold) % (threshold // 2 + 1) < (CHECK_INTERVAL / 60 + 0.1)
                )

                if nudge_due:
                    self._nudge(distraction, int(mins_spent))
                    self.nudge_count[distraction] += 1
            else:
                # Not on a distraction — reset all timers
                self.last_app = None
                for k in self.time_on:
                    self.time_on[k] = 0
                    self.nudge_count[k] = 0

            time.sleep(CHECK_INTERVAL)

    # ── START / STOP ─────────────────────────────────────────────────────
    def start(self):
        if self.running:
            return
        self.running = True
        self.thread  = threading.Thread(target=self._monitor_loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False

    # ── MANUAL STATUS ────────────────────────────────────────────────────
    def current_status(self) -> str:
        title = self._get_active_window_title()
        d     = self._detect_distraction(title)
        if d:
            mins = self.time_on.get(d, 0)
            return f"You're on {d}, {int(mins)} minutes so far."
        return "All good. No distractions detected."

    def add_distraction(self, keyword: str, limit_mins: int = 15):
        """Teach ADVENT a new distraction app."""
        DISTRACTIONS[keyword.lower()] = limit_mins
        self.time_on[keyword.lower()]   = 0
        self.nudge_count[keyword.lower()] = 0
        if self.memory:
            saved = self.memory.get("custom_distractions", "")
            entry = f"{keyword.lower()}:{limit_mins}"
            updated = saved + "," + entry if saved else entry
            self.memory.save("custom_distractions", updated)