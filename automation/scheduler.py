"""
Message Scheduler for ADVENT
Schedule WhatsApp messages to send later.
"""
import time
import threading
from datetime import datetime, timedelta
import json
import os

class MessageScheduler:
    def __init__(self, whatsapp, speaker):
        self.whatsapp = whatsapp
        self.speaker = speaker
        self.scheduled_messages = []
        self.schedule_file = os.path.join(os.path.dirname(__file__), '..', 'data', 'scheduled_messages.json')
        self.load_scheduled()
        self.monitoring = False
        self.start_monitoring()
    
    def schedule_message(self, contact: str, message: str, send_time: datetime) -> str:
        """Schedule a message to send later."""
        scheduled = {
            'id': len(self.scheduled_messages) + 1,
            'contact': contact,
            'message': message,
            'send_time': send_time.isoformat(),
            'status': 'pending'
        }
        
        self.scheduled_messages.append(scheduled)
        self.save_scheduled()
        
        time_str = send_time.strftime('%I:%M %p on %B %d')
        return f"Message scheduled to {contact} at {time_str}."
    
    def parse_schedule_command(self, command: str) -> tuple:
        """Parse schedule command to extract time."""
        import re
        
        # Look for time patterns
        time_match = re.search(r'(\d{1,2}):(\d{2})\s*(am|pm)?', command.lower())
        
        # Look for relative time (in X minutes/hours)
        relative_match = re.search(r'in\s+(\d+)\s+(minute|hour|min|hr)', command.lower())
        
        if time_match:
            hour = int(time_match.group(1))
            minute = int(time_match.group(2))
            am_pm = time_match.group(3)
            
            if am_pm == 'pm' and hour < 12:
                hour += 12
            elif am_pm == 'am' and hour == 12:
                hour = 0
            
            now = datetime.now()
            send_time = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            
            if send_time <= now:
                send_time += timedelta(days=1)
            
            return send_time
        
        elif relative_match:
            amount = int(relative_match.group(1))
            unit = relative_match.group(2)
            
            now = datetime.now()
            if 'hour' in unit or 'hr' in unit:
                send_time = now + timedelta(hours=amount)
            else:
                send_time = now + timedelta(minutes=amount)
            
            return send_time
        
        return None
    
    def start_monitoring(self):
        """Start monitoring scheduled messages."""
        if self.monitoring:
            return
        
        self.monitoring = True
        thread = threading.Thread(target=self._monitor_loop, daemon=True)
        thread.start()
    
    def _monitor_loop(self):
        """Check for messages to send."""
        while self.monitoring:
            now = datetime.now()
            
            for msg in self.scheduled_messages[:]:
                if msg['status'] == 'pending':
                    send_time = datetime.fromisoformat(msg['send_time'])
                    
                    if now >= send_time:
                        # Send the message
                        result = self.whatsapp.send_with_search(msg['contact'], msg['message'])
                        msg['status'] = 'sent'
                        self.save_scheduled()
                        self.speaker.say(f"Sent scheduled message to {msg['contact']}.")
            
            time.sleep(30)  # Check every 30 seconds
    
    def save_scheduled(self):
        """Save scheduled messages to file."""
        try:
            with open(self.schedule_file, 'w') as f:
                json.dump(self.scheduled_messages, f, indent=2)
        except Exception:
            pass
    
    def load_scheduled(self):
        """Load scheduled messages from file."""
        try:
            if os.path.exists(self.schedule_file):
                with open(self.schedule_file, 'r') as f:
                    self.scheduled_messages = json.load(f)
        except Exception:
            self.scheduled_messages = []
    
    def list_scheduled(self) -> str:
        """List pending scheduled messages."""
        pending = [m for m in self.scheduled_messages if m['status'] == 'pending']
        
        if not pending:
            return "No scheduled messages."
        
        items = []
        for msg in pending:
            send_time = datetime.fromisoformat(msg['send_time'])
            time_str = send_time.strftime('%I:%M %p on %b %d')
            items.append(f"{msg['contact']}: '{msg['message'][:30]}...' at {time_str}")
        
        return "Scheduled messages:\n" + "\n".join(items)
