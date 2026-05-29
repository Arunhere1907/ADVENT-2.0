import ctypes
import ctypes.wintypes
import threading
import time
from datetime import datetime
import subprocess
import re

# Apps we watch for notification badges in their window titles
# Most apps format it as: "AppName (3)" or "(3) Gmail" or "• Discord"
WATCHED_APPS = {
    "whatsapp":  {"keywords": ["whatsapp"],  "type": "message"},
    "telegram":  {"keywords": ["telegram"],  "type": "message"},
    "discord":   {"keywords": ["discord"],   "type": "message"},
    "gmail":     {"keywords": ["gmail", "inbox"], "type": "email"},
    "chrome":    {"keywords": ["chrome"],    "type": "browser"},
    "outlook":   {"keywords": ["outlook"],   "type": "email"},
    "instagram": {"keywords": ["instagram"], "type": "social"},
    "slack":     {"keywords": ["slack"],     "type": "message"},
    "teams":     {"keywords": ["teams"],     "type": "message"},
}

CHECK_INTERVAL    = 60   # seconds between checks
ALERT_THRESHOLD   = 4    # total notifications before ADVENT speaks up

class NotificationWatcher:
    def __init__(self, speaker, memory=None):
        self.speaker  = speaker
        self.memory   = memory
        self.running  = False
        self.thread   = None
        self.last_alert_time = {}  # app → last time we alerted
        self.cooldown = 300        # 5 min cooldown per app before re-alerting

    # ── SYSTEM TRAY NOTIFICATION COUNT ──────────────────────────────────
    def _get_notification_count_from_tray(self) -> int:
        """
        Get notification count from Windows Action Center icon in system tray.
        Returns total count of unread notifications.
        """
        try:
            # Use PowerShell to check notification count
            ps_script = """
            Add-Type -AssemblyName System.Windows.Forms
            $screen = [System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea
            $notificationArea = $screen.Right - 100
            
            # Try to get notification count from registry
            $path = "HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Notifications\\Settings"
            if (Test-Path $path) {
                $count = 0
                Get-ChildItem $path | ForEach-Object {
                    $enabled = Get-ItemProperty -Path $_.PSPath -Name "Enabled" -ErrorAction SilentlyContinue
                    if ($enabled.Enabled -eq 1) {
                        $count++
                    }
                }
                Write-Output $count
            } else {
                Write-Output 0
            }
            """
            
            result = subprocess.run(
                ["powershell", "-Command", ps_script],
                capture_output=True,
                text=True,
                timeout=3
            )
            
            if result.returncode == 0 and result.stdout.strip().isdigit():
                return int(result.stdout.strip())
        except:
            pass
        
        return 0

    # ── WINDOW ENUMERATION ───────────────────────────────────────────────
    def _get_all_window_titles(self) -> list:
        """Get titles of all visible windows."""
        titles = []

        def enum_callback(hwnd, _):
            if ctypes.windll.user32.IsWindowVisible(hwnd):
                length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buf = ctypes.create_unicode_buffer(length + 1)
                    ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
                    titles.append(buf.value)

        # EnumWindows callback
        WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.c_int)
        ctypes.windll.user32.EnumWindows(WNDENUMPROC(enum_callback), 0)
        return titles

    # ── NOTIFICATION COUNT PARSER ────────────────────────────────────────
    def _extract_count(self, title: str) -> int:
        """
        Tries to find notification count in window title.
        Handles: "(3) WhatsApp", "WhatsApp (5)", "• Discord", "Telegram — 12"
        """
        title_lower = title.lower()

        # Pattern: (number) - most common
        match = re.search(r'\((\d+)\)', title)
        if match:
            return int(match.group(1))

        # Pattern: [number] - some apps use brackets
        match = re.search(r'\[(\d+)\]', title)
        if match:
            return int(match.group(1))

        # Pattern: — number or - number (Telegram style)
        match = re.search(r'[—\-]\s*(\d+)\s*$', title)
        if match:
            return int(match.group(1))

        # Pattern: number at start (e.g., "3 messages - WhatsApp")
        match = re.search(r'^(\d+)\s+', title)
        if match:
            return int(match.group(1))

        # Pattern: bullet/dot prefix (Discord unread indicator)
        if title.startswith('•') or title.startswith('·') or title.startswith('●'):
            return 1

        return 0

    # ── SCAN ─────────────────────────────────────────────────────────────
    def scan(self) -> dict:
        """
        Scans all window titles for notification counts.
        Returns {app_name: notification_count}
        """
        titles  = self._get_all_window_titles()
        results = {}

        # Check window titles for notification counts
        for app, info in WATCHED_APPS.items():
            for title in titles:
                tl = title.lower()
                if any(kw in tl for kw in info["keywords"]):
                    count = self._extract_count(title)
                    if count > 0:
                        results[app] = results.get(app, 0) + count

        # If no app-specific notifications found, check system tray
        if not results:
            tray_count = self._get_notification_count_from_tray()
            if tray_count > 0:
                results["system"] = tray_count

        return results

    # ── ALERT ────────────────────────────────────────────────────────────
    def _should_alert(self, app: str) -> bool:
        last = self.last_alert_time.get(app, 0)
        return (time.time() - last) > self.cooldown

    def _alert(self, notifications: dict):
        now = time.time()
        alerts = []

        for app, count in notifications.items():
            if count >= 1 and self._should_alert(app):
                alerts.append((app, count))
                self.last_alert_time[app] = now

        if not alerts:
            return

        # Build a natural sentence
        if len(alerts) == 1:
            app, count = alerts[0]
            app_name = app.replace("_", " ")
            msg = f"Hey, you've got {count} notification{'s' if count > 1 else ''} from {app_name}."
        else:
            parts = [f"{count} from {app.replace('_', ' ')}" for app, count in alerts]
            msg = "Notifications piling up — " + ", ".join(parts) + "."

        print(f"[ADVENT Notifier] {msg}")
        self.speaker.say(msg)

        if self.memory:
            self.memory.log("notifier", "alert", msg)

    # ── MONITOR LOOP ─────────────────────────────────────────────────────
    def _monitor_loop(self):
        print("[ADVENT] Notification watcher running in background.")
        while self.running:
            notifications = self.scan()
            total = sum(notifications.values())
            if total >= ALERT_THRESHOLD:
                self._alert(notifications)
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

    # ── MANUAL CHECK ─────────────────────────────────────────────────────
    def check_now(self) -> str:
        """Check for notifications right now and report them."""
        notifications = self.scan()
        
        if not notifications:
            return "No unread notifications detected right now."
        
        # Build a detailed response
        parts = []
        total_count = 0
        
        for app, count in notifications.items():
            total_count += count
            app_name = app.replace("_", " ")
            if count == 1:
                parts.append(f"1 from {app_name}")
            else:
                parts.append(f"{count} from {app_name}")
        
        # Format the response naturally
        if len(parts) == 1:
            return f"You have {parts[0]}."
        elif len(parts) == 2:
            return f"You have {parts[0]} and {parts[1]}."
        else:
            # Multiple apps: "You have 3 from whatsapp, 2 from telegram, and 1 from discord."
            return "You have " + ", ".join(parts[:-1]) + f", and {parts[-1]}."

    def add_watched_app(self, app_name: str, keywords: list):
        """Teach ADVENT to watch a new app."""
        WATCHED_APPS[app_name.lower()] = {
            "keywords": [k.lower() for k in keywords],
            "type": "custom"
        }
        self.last_alert_time[app_name.lower()] = 0