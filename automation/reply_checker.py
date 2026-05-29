"""
Reply Detection for ADVENT
Checks if contacts have replied on WhatsApp.
"""
import time
import pyautogui
import os

class ReplyChecker:
    def __init__(self, memory):
        self.memory = memory
        self.last_checked = {}
    
    def check_reply(self, contact_name: str) -> str:
        """Check if a contact has replied."""
        # Get contact number
        number = self.memory.get_contact(contact_name.lower())
        if not number:
            return f"I don't have {contact_name}'s number saved."
        
        try:
            # Open WhatsApp
            os.startfile("whatsapp:")
            time.sleep(3.0)
            
            # Search for contact
            pyautogui.hotkey('ctrl', 'f')
            time.sleep(0.5)
            pyautogui.write(contact_name, interval=0.05)
            time.sleep(1.5)
            pyautogui.press('enter')
            time.sleep(1.0)
            
            # Take a screenshot of the chat to analyze
            # For now, we'll use a simple heuristic:
            # Check if there are unread messages (green dot indicator)
            
            # This is a simplified version - in production you'd use OCR or WhatsApp API
            return f"Checking {contact_name}'s chat. Please check WhatsApp manually for now."
            
        except Exception as e:
            return f"Couldn't check replies: {str(e)}"
    
    def parse_reply_command(self, command: str) -> str:
        """Extract contact name from reply check command."""
        import re
        
        # Patterns like "did X reply", "has X replied", "any reply from X"
        patterns = [
            r'did\s+(\w+)\s+reply',
            r'has\s+(\w+)\s+replied',
            r'any\s+reply\s+from\s+(\w+)',
            r'(\w+)\s+reply'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, command.lower())
            if match:
                return match.group(1)
        
        return None
