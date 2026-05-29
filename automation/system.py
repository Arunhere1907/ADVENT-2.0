import subprocess
import os
import time
import pyautogui
import re
from datetime import datetime
from PIL import ImageGrab

pyautogui.FAILSAFE = True  # move mouse to top-left corner to abort

# Try to import volume control libraries
try:
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    from comtypes import CLSCTX_ALL
    from ctypes import cast, POINTER
    PYCAW_AVAILABLE = True
except ImportError:
    PYCAW_AVAILABLE = False
    print("[ADVENT] pycaw not available - volume control disabled")

# ── APP NAME → EXECUTABLE MAPPING ──────────────────────────────────────
# Add your own apps here over time. ADVENT learns your system.
APP_MAP = {
    "chrome":           "chrome",
    "google chrome":    "chrome",
    "whatsapp":         "whatsapp:",
    "spotify":          "spotify:",
    "discord":          "discord",
    "vs code":          "code",
    "visual studio code": "code",
    "notepad":          "notepad",
    "calculator":       "calc",
    "task manager":     "taskmgr",
    "telegram":         "telegram",
    "files":            "explorer",
    "file explorer":    "explorer",
    "youtube":          "https://youtube.com",
    "instagram":        "https://instagram.com",
    "leetcode":         "https://leetcode.com",
    "github":           "https://github.com",
}

# ── APP NAME → PROCESS NAME MAPPING (for closing apps) ────────────────
PROCESS_MAP = {
    "chrome":           ["chrome.exe", "chrome"],
    "google chrome":    ["chrome.exe", "chrome"],
    "whatsapp":         ["WhatsApp.exe", "whatsapp"],
    "spotify":          ["Spotify.exe", "spotify"],
    "discord":          ["Discord.exe", "discord"],
    "vs code":          ["Code.exe", "code"],
    "visual studio code": ["Code.exe", "code"],
    "notepad":          ["notepad.exe", "notepad"],
    "calculator":       ["CalculatorApp.exe", "calc.exe", "calculator"],
    "task manager":     ["Taskmgr.exe", "taskmgr"],
    "telegram":         ["Telegram.exe", "telegram"],
    # NOTE: File Explorer removed from close list - it's a critical Windows component
    # Closing explorer.exe would crash the desktop/taskbar
    "snipping tool":    ["SnippingTool.exe", "ScreenSketch.exe", "snippingtool"],
    "paint":            ["mspaint.exe", "paint"],
    "word":             ["WINWORD.EXE", "word"],
    "excel":            ["EXCEL.EXE", "excel"],
    "powerpoint":       ["POWERPNT.EXE", "powerpoint"],
    "outlook":          ["OUTLOOK.EXE", "outlook"],
    "teams":            ["Teams.exe", "teams"],
    "zoom":             ["Zoom.exe", "zoom"],
    "skype":            ["Skype.exe", "skype"],
    "firefox":          ["firefox.exe", "firefox"],
    "edge":             ["msedge.exe", "edge"],
    "slack":            ["slack.exe", "slack"],
}

SCREENSHOTS_DIR = os.path.join(os.path.dirname(__file__), '..', 'screenshots')


class SystemController:
    def __init__(self):
        os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
        self.open_apps = []  # Track opened apps for closing
        
        # Initialize volume control
        self.volume = None
        if PYCAW_AVAILABLE:
            try:
                # Get all audio devices
                devices = AudioUtilities.GetSpeakers()
                # Activate the IAudioEndpointVolume interface
                interface = devices.Activate(
                    IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                # Cast to the correct type
                self.volume = cast(interface, POINTER(IAudioEndpointVolume))
                print("[ADVENT] Volume control initialized")
            except Exception as e:
                print(f"[ADVENT] Volume control failed: {e}")
                # Try using nircmd as fallback
                self.volume = "nircmd"  # Use nircmd as fallback
        else:
            # Use nircmd as fallback
            self.volume = "nircmd"

    # ── OPEN APP ──────────────────────────────────────────────────────────
    def open_app(self, command: str) -> str:
        app_name = self._extract_app_name(command)
        if not app_name:
            return "I couldn't figure out which app to open."

        target = self._resolve_app(app_name)

        # Track opened app
        self.open_apps.append(app_name)

        # Try direct launch using os.startfile (throws error if not found)
        try:
            os.startfile(target)
            return f"Opening {app_name}."
        except Exception:
            pass

        # Fallback — Windows search
        return self._open_via_search(app_name)

    def _extract_app_name(self, command: str) -> str:
        """Strip trigger words to get app name."""
        triggers = ["open", "launch", "start", "run"]
        text = command.lower().strip()
        for t in triggers:
            if text.startswith(t):
                text = text[len(t):].strip()
                break
        return text

    def _resolve_app(self, app_name: str) -> str:
        """Return executable/URL for a given app name."""
        return APP_MAP.get(app_name.lower(), app_name)

    def _open_via_search(self, app_name: str) -> str:
        """Use Windows search as a reliable fallback."""
        pyautogui.hotkey('win', 's')
        time.sleep(0.6)
        pyautogui.write(app_name, interval=0.06)
        time.sleep(1.2)
        pyautogui.press('enter')
        return f"Searching for {app_name} and opening it."

    # ── TYPE TEXT ─────────────────────────────────────────────────────────
    def type_text(self, command: str) -> str:
        text = self._extract_type_payload(command)
        if not text:
            return "What should I type?"

        time.sleep(0.4)  # small delay so focus is in right window
        pyautogui.write(text, interval=0.04)
        return f"Typed: {text}"

    def _extract_type_payload(self, command: str) -> str:
        triggers = ["type", "write", "input"]
        text = command.lower().strip()
        for t in triggers:
            if text.startswith(t):
                return text[len(t):].strip()
        return text

    # ── SCREENSHOT ────────────────────────────────────────────────────────
    def take_screenshot(self) -> str:
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename  = f"advent_{timestamp}.png"
        filepath  = os.path.join(SCREENSHOTS_DIR, filename)

        screenshot = ImageGrab.grab()
        screenshot.save(filepath)
        return filepath  # Return the actual path instead of message
    
    def get_latest_screenshot(self) -> str:
        """Get the path to the most recent screenshot."""
        try:
            import glob
            screenshots = glob.glob(os.path.join(SCREENSHOTS_DIR, "*.png"))
            if screenshots:
                return max(screenshots, key=os.path.getctime)
            return None
        except Exception:
            return None

    # ── PARSE SEND MESSAGE ────────────────────────────────────────────────
    def parse_message_command(self, command: str) -> dict:
        """
        Tries to extract contact + message from command.
        e.g. "text deepika i'm on my way" → {contact: deepika, message: i'm on my way}
        e.g. "text aryan hello sir" → {contact: aryan, message: hello sir}
        """
        triggers = [
            "open whatsapp and text", "open whatsapp and message", "open whatsapp and send",
            "text", "message", "whatsapp", "tell", "send", "send a message to", "send message to"
        ]
        text = command.lower().strip()
        
        # Find and remove the trigger
        for t in triggers:
            if text.startswith(t):
                text = text[len(t):].strip()
                break

        # First word = contact, rest = message
        parts = text.split(maxsplit=1)
        if len(parts) == 2:
            return {"contact": parts[0], "message": parts[1]}
        elif len(parts) == 1:
            return {"contact": parts[0], "message": ""}
        return {"contact": "", "message": ""}

    # ── SEARCH AND PLAY ──────────────────────────────────────────────────
    def search_and_play(self, command: str) -> str:
        """
        Parse a command like 'search lofi on youtube and play' or
        'open spotify search ncs and play' or 'play it'.
        Extracts platform (youtube/spotify) and the search query.
        """
        text = command.lower().strip()

        # Detect platform
        platform = None
        if 'youtube' in text:
            platform = 'youtube'
        elif 'spotify' in text:
            platform = 'spotify'

        # Strip all the filler words to extract the actual query
        filler = [
            'open youtube and search', 'open youtube search', 'open youtube and play',
            'open youtube play', 'youtube search', 'youtube play',
            'search and play', 'find and play', 'look up',
            'open spotify and search', 'open spotify search', 'open spotify and play',
            'open spotify play', 'spotify search', 'spotify play',
            'search', 'play', 'and play', 'and', 'on youtube', 'on spotify',
            'just', 'the video', 'the song', 'it too', 'that', 'this',
        ]
        query = text
        # Sort by length descending so longer phrases match first
        for f in sorted(filler, key=len, reverse=True):
            query = query.replace(f, ' ')
        query = ' '.join(query.split()).strip()

        if not query:
            return "What should I search for?"

        if not platform:
            platform = 'youtube'  # default

        if platform == 'youtube':
            import urllib.parse
            # Search and get results page
            search_url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}"
            os.startfile(search_url)
            time.sleep(5.0)  # Wait for page to fully load
            
            # Click on the first video thumbnail
            # Based on the layout, first video thumbnail is in the center-left area
            try:
                screen_width, screen_height = pyautogui.size()
                # First video thumbnail is around 25% from left, 30% from top
                # This targets the thumbnail image itself
                click_x = int(screen_width * 0.25)
                click_y = int(screen_height * 0.30)
                
                pyautogui.click(click_x, click_y)
                return f"Searching and playing '{query}' on YouTube."
            except Exception as e:
                # Fallback: try clicking slightly different position
                try:
                    click_x = int(screen_width * 0.30)
                    click_y = int(screen_height * 0.25)
                    pyautogui.click(click_x, click_y)
                except:
                    pass
                return f"Searched for '{query}' on YouTube. Click the first video to play."

        elif platform == 'spotify':
            # Open Spotify app
            try:
                os.startfile('spotify:')
            except Exception:
                self._open_via_search('spotify')
            time.sleep(2.5)
            # Ctrl+L focuses the search bar in Spotify desktop
            pyautogui.hotkey('ctrl', 'l')
            time.sleep(0.5)
            pyautogui.write(query, interval=0.04)
            time.sleep(2.0)
            pyautogui.press('enter')
            time.sleep(1.5)
            # Tab to the first result and press Enter to play
            pyautogui.press('tab')
            time.sleep(0.3)
            pyautogui.press('enter')
            return f"Searching and playing '{query}' on Spotify."

        return f"Searched for '{query}'."
    
    # ── CLOSE APP ─────────────────────────────────────────────────────────
    def close_app(self, command: str) -> str:
        """Close an application by name."""
        # Extract app name from command
        triggers = ["close", "quit", "exit", "stop"]
        text = command.lower().strip()
        for t in triggers:
            if text.startswith(t):
                text = text[len(t):].strip()
                break
        
        app_name = text
        if not app_name:
            return "Which app should I close?"
        
        # SAFETY CHECK: Prevent closing critical Windows processes
        critical_apps = ["explorer", "file explorer", "files", "desktop", "taskbar", 
                        "dwm", "csrss", "winlogon", "services", "lsass", "smss"]
        
        if app_name.lower() in critical_apps:
            return f"I can't close {app_name} - it's a critical Windows component. Your desktop would disappear!"
        
        # Get possible process names from mapping
        process_names = PROCESS_MAP.get(app_name.lower(), [f"{app_name}.exe", app_name])
        
        # Filter out explorer.exe from process names to prevent accidents
        process_names = [p for p in process_names if 'explorer.exe' not in p.lower()]
        
        if not process_names:
            return f"I can't close {app_name} - it's a critical system component."
        
        # Try each possible process name
        closed = False
        closed_process = None
        
        for process_name in process_names:
            try:
                # First try graceful close without /F (force) flag
                result = subprocess.run(['taskkill', '/IM', process_name], 
                                      capture_output=True, timeout=5, text=True)
                
                # Check if successful
                if result.returncode == 0:
                    closed = True
                    closed_process = process_name
                    break
                
                # If graceful close failed, try force close (but only for non-critical apps)
                result = subprocess.run(['taskkill', '/F', '/IM', process_name], 
                                      capture_output=True, timeout=5, text=True)
                
                if result.returncode == 0:
                    closed = True
                    closed_process = process_name
                    break
            except Exception:
                continue
        
        # Remove from tracked apps
        if app_name in self.open_apps:
            self.open_apps.remove(app_name)
        
        if closed:
            return f"Closed {app_name}."
        else:
            return f"Couldn't close {app_name}. It might not be running or already closed."
    
    # ── VOLUME CONTROL ────────────────────────────────────────────────────
    def set_volume(self, level: int) -> str:
        """Set system volume (0-100)."""
        if not self.volume:
            return "Volume control not available."
        
        try:
            # Convert 0-100 to 0.0-1.0
            volume_level = max(0, min(100, level)) / 100.0
            self.volume.SetMasterVolumeLevelScalar(volume_level, None)
            return f"Volume set to {level}%."
        except Exception as e:
            return f"Failed to set volume: {str(e)}"
    
    def volume_up(self, amount: int = 10) -> str:
        """Increase volume."""
        if not self.volume:
            return "Volume control not available."
        
        # Use nircmd fallback
        if self.volume == "nircmd":
            try:
                # Use PowerShell to increase volume
                ps_cmd = "(New-Object -ComObject WScript.Shell).SendKeys([char]175)"  # Volume up key
                for _ in range(amount // 2):  # Press multiple times
                    subprocess.run(['powershell', '-Command', ps_cmd], 
                                 capture_output=True, timeout=1)
                return f"Volume increased."
            except Exception:
                return "Failed to increase volume."
        
        # Use pycaw
        try:
            current = self.volume.GetMasterVolumeLevelScalar()
            new_level = min(1.0, current + (amount / 100.0))
            self.volume.SetMasterVolumeLevelScalar(new_level, None)
            return f"Volume increased to {int(new_level * 100)}%."
        except Exception:
            return "Failed to increase volume."
    
    def volume_down(self, amount: int = 10) -> str:
        """Decrease volume."""
        if not self.volume:
            return "Volume control not available."
        
        # Use nircmd fallback
        if self.volume == "nircmd":
            try:
                # Use PowerShell to decrease volume
                ps_cmd = "(New-Object -ComObject WScript.Shell).SendKeys([char]174)"  # Volume down key
                for _ in range(amount // 2):  # Press multiple times
                    subprocess.run(['powershell', '-Command', ps_cmd], 
                                 capture_output=True, timeout=1)
                return f"Volume decreased."
            except Exception:
                return "Failed to decrease volume."
        
        # Use pycaw
        try:
            current = self.volume.GetMasterVolumeLevelScalar()
            new_level = max(0.0, current - (amount / 100.0))
            self.volume.SetMasterVolumeLevelScalar(new_level, None)
            return f"Volume decreased to {int(new_level * 100)}%."
        except Exception:
            return "Failed to decrease volume."
    
    def mute_toggle(self) -> str:
        """Toggle mute."""
        if not self.volume:
            return "Volume control not available."
        
        # Use nircmd fallback
        if self.volume == "nircmd":
            try:
                # Use PowerShell to toggle mute
                ps_cmd = "(New-Object -ComObject WScript.Shell).SendKeys([char]173)"  # Mute key
                subprocess.run(['powershell', '-Command', ps_cmd], 
                             capture_output=True, timeout=1)
                return "Volume toggled."
            except Exception:
                return "Failed to toggle mute."
        
        # Use pycaw
        try:
            current_mute = self.volume.GetMute()
            self.volume.SetMute(not current_mute, None)
            return "Muted." if not current_mute else "Unmuted."
        except Exception:
            return "Failed to toggle mute."
    
    # ── BRIGHTNESS CONTROL ────────────────────────────────────────────────
    def set_brightness(self, level: int) -> str:
        """Set screen brightness (0-100)."""
        try:
            level = max(0, min(100, level))
            # Use PowerShell to set brightness
            ps_cmd = f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{level})"
            subprocess.run(['powershell', '-Command', ps_cmd], 
                          capture_output=True, timeout=5)
            return f"Brightness set to {level}%."
        except Exception:
            return "Failed to set brightness. May not be supported on this device."
    
    # ── POWER CONTROL ─────────────────────────────────────────────────────
    def shutdown_pc(self) -> str:
        """Shutdown the computer."""
        try:
            subprocess.run(['shutdown', '/s', '/t', '5'], timeout=2)
            return "Shutting down computer in 5 seconds."
        except Exception:
            return "Failed to shutdown computer."
    
    def restart_pc(self) -> str:
        """Restart the computer."""
        try:
            subprocess.run(['shutdown', '/r', '/t', '5'], timeout=2)
            return "Restarting computer in 5 seconds."
        except Exception:
            return "Failed to restart computer."
    
    def sleep_pc(self) -> str:
        """Put computer to sleep."""
        try:
            subprocess.run(['rundll32.exe', 'powrprof.dll,SetSuspendState', '0,1,0'], timeout=2)
            return "Putting computer to sleep."
        except Exception:
            return "Failed to put computer to sleep."