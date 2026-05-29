"""
Timer and Alarm Module for ADVENT
Sets timers and alarms that speak when done.
"""
import time
import threading
from datetime import datetime, timedelta
import winsound
import os

class TimerManager:
    def __init__(self, speaker, bridge=None):
        self.speaker = speaker
        self.bridge = bridge
        self.active_timers = {}
        self.timer_id = 0
        self.user_name = "Sir"  # Default name
        
    def set_user_name(self, name: str):
        """Set custom user name to replace 'Sir'."""
        self.user_name = name.strip().title()
        return f"I'll call you {self.user_name} from now on."
    
    def set_timer(self, duration_seconds: int, label: str = "Timer") -> str:
        """Set a timer for specified duration."""
        self.timer_id += 1
        timer_id = self.timer_id
        
        def timer_thread():
            time.sleep(duration_seconds)
            if timer_id in self.active_timers:
                # Play sound alert
                self._play_alert_sound()
                
                # Show Windows notification
                self._show_notification(f"{label} Complete!", f"Your {label.lower()} is done!")
                
                # Speak the alert with user name
                self.speaker.say(f"{self.user_name}, your {label.lower()} is done!")
                
                # Update bridge if available
                if self.bridge:
                    self.bridge.send_response(f"{label} complete!")
                
                # Clean up
                del self.active_timers[timer_id]
        
        # Use non-daemon thread so it doesn't get killed
        thread = threading.Thread(target=timer_thread, daemon=False)
        thread.start()
        
        end_time = datetime.now() + timedelta(seconds=duration_seconds)
        
        self.active_timers[timer_id] = {
            'label': label,
            'duration': duration_seconds,
            'end_time': end_time,
            'thread': thread,
            'type': 'timer'
        }
        
        minutes = duration_seconds // 60
        seconds = duration_seconds % 60
        
        if minutes > 0:
            time_str = f"{minutes} minute{'s' if minutes > 1 else ''}"
            if seconds > 0:
                time_str += f" and {seconds} second{'s' if seconds > 1 else ''}"
        else:
            time_str = f"{seconds} second{'s' if seconds > 1 else ''}"
        
        return f"Timer set for {time_str}."
    
    def set_alarm(self, target_time: datetime, label: str = "Alarm") -> str:
        """Set an alarm for a specific time."""
        now = datetime.now()
        if target_time <= now:
            # If time has passed today, set for tomorrow
            target_time += timedelta(days=1)
        
        duration = (target_time - now).total_seconds()
        
        self.timer_id += 1
        timer_id = self.timer_id
        
        def alarm_thread():
            time.sleep(duration)
            if timer_id in self.active_timers:
                # Play sound alert (louder for alarms)
                self._play_alert_sound(repeat=3)
                
                # Show Windows notification
                self._show_notification(f"{label} Alarm!", f"It's {target_time.strftime('%I:%M %p')}!")
                
                # Speak the alert with user name and time
                self.speaker.say(f"{self.user_name}, it's been {target_time.strftime('%I:%M %p')}!")
                
                # Update bridge if available
                if self.bridge:
                    self.bridge.send_response(f"Alarm! It's {target_time.strftime('%I:%M %p')}")
                
                # Clean up
                del self.active_timers[timer_id]
        
        # Use non-daemon thread so it doesn't get killed
        thread = threading.Thread(target=alarm_thread, daemon=False)
        thread.start()
        
        self.active_timers[timer_id] = {
            'label': label,
            'time': target_time,
            'thread': thread,
            'type': 'alarm'
        }
        
        return f"Alarm set for {target_time.strftime('%I:%M %p')}."
    
    def _play_alert_sound(self, repeat: int = 1):
        """Play a system alert sound."""
        try:
            for _ in range(repeat):
                # Play Windows default beep sound
                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
                time.sleep(0.5)
        except Exception as e:
            print(f"[ADVENT] Could not play sound: {e}")
    
    def _show_notification(self, title: str, message: str):
        """Show a Windows notification."""
        try:
            from win10toast import ToastNotifier
            toaster = ToastNotifier()
            toaster.show_toast(
                title,
                message,
                duration=10,
                threaded=True
            )
        except ImportError:
            # Fallback: Use PowerShell to show notification
            try:
                import subprocess
                ps_script = f"""
                [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
                [Windows.UI.Notifications.ToastNotification, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
                [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
                
                $template = @"
                <toast>
                    <visual>
                        <binding template="ToastText02">
                            <text id="1">{title}</text>
                            <text id="2">{message}</text>
                        </binding>
                    </visual>
                </toast>
"@
                
                $xml = New-Object Windows.Data.Xml.Dom.XmlDocument
                $xml.LoadXml($template)
                $toast = New-Object Windows.UI.Notifications.ToastNotification $xml
                [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("ADVENT").Show($toast)
                """
                subprocess.Popen(['powershell', '-Command', ps_script], 
                               stdout=subprocess.DEVNULL, 
                               stderr=subprocess.DEVNULL)
            except Exception as e:
                print(f"[ADVENT] Could not show notification: {e}")
    
    def parse_timer_command(self, command: str) -> tuple:
        """Parse timer command to extract duration."""
        import re
        
        # Look for patterns like "5 minutes", "30 seconds", "1 hour"
        minutes_match = re.search(r'(\d+)\s*(?:minute|min|m)', command.lower())
        seconds_match = re.search(r'(\d+)\s*(?:second|sec|s)', command.lower())
        hours_match = re.search(r'(\d+)\s*(?:hour|hr|h)', command.lower())
        
        total_seconds = 0
        
        if hours_match:
            total_seconds += int(hours_match.group(1)) * 3600
        if minutes_match:
            total_seconds += int(minutes_match.group(1)) * 60
        if seconds_match:
            total_seconds += int(seconds_match.group(1))
        
        # Extract label if present
        label_match = re.search(r'(?:for|called|named)\s+(.+?)(?:\s+timer|\s+alarm|$)', command.lower())
        label = label_match.group(1) if label_match else "Timer"
        
        return total_seconds, label
    
    def parse_alarm_command(self, command: str) -> tuple:
        """Parse alarm command to extract time."""
        import re
        
        # Look for time patterns like "7:30", "7:30 PM", "19:30"
        time_match = re.search(r'(\d{1,2}):(\d{2})\s*(am|pm)?', command.lower())
        
        if time_match:
            hour = int(time_match.group(1))
            minute = int(time_match.group(2))
            am_pm = time_match.group(3)
            
            if am_pm == 'pm' and hour < 12:
                hour += 12
            elif am_pm == 'am' and hour == 12:
                hour = 0
            
            now = datetime.now()
            target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            
            # Extract label
            label_match = re.search(r'(?:for|called|named)\s+(.+?)(?:\s+alarm|$)', command.lower())
            label = label_match.group(1) if label_match else "Alarm"
            
            return target, label
        
        return None, None
    
    def cancel_timer(self, timer_id: int = None) -> str:
        """Cancel a specific timer or all timers."""
        if timer_id:
            if timer_id in self.active_timers:
                del self.active_timers[timer_id]
                return "Timer cancelled."
            return "Timer not found."
        else:
            count = len(self.active_timers)
            self.active_timers.clear()
            return f"Cancelled {count} timer{'s' if count != 1 else ''}."
    
    def list_active(self) -> str:
        """List all active timers and alarms."""
        if not self.active_timers:
            return "No active timers or alarms."
        
        items = []
        for timer_id, info in self.active_timers.items():
            if info['type'] == 'timer':
                remaining = (info['end_time'] - datetime.now()).total_seconds()
                if remaining > 0:
                    items.append(f"{info['label']} ({int(remaining)}s remaining)")
            else:
                items.append(f"{info['label']} at {info['time'].strftime('%I:%M %p')}")
        
        return f"Active: {', '.join(items)}"
    
    def get_active_timers_for_display(self) -> list:
        """Get active timers/alarms formatted for UI display."""
        result = []
        now = datetime.now()
        
        for timer_id, info in self.active_timers.items():
            if info['type'] == 'timer':
                remaining = (info['end_time'] - now).total_seconds()
                if remaining > 0:
                    mins = int(remaining // 60)
                    secs = int(remaining % 60)
                    result.append({
                        'type': 'timer',
                        'label': info['label'],
                        'remaining': f"{mins:02d}:{secs:02d}"
                    })
            else:
                result.append({
                    'type': 'alarm',
                    'label': info['label'],
                    'time': info['time'].strftime('%I:%M %p')
                })
        
        return result
