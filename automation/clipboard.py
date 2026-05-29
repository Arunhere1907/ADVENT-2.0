"""
Clipboard History Module for ADVENT
Tracks clipboard history and allows pasting previous items.
"""
import pyperclip
import time
import threading

class ClipboardManager:
    def __init__(self, max_history=20):
        self.history = []
        self.max_history = max_history
        self.monitoring = False
        self.monitor_thread = None
        self.last_content = ""
        
    def start_monitoring(self):
        """Start monitoring clipboard changes."""
        if self.monitoring:
            return
        
        self.monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
    
    def stop_monitoring(self):
        """Stop monitoring clipboard."""
        self.monitoring = False
    
    def _monitor_loop(self):
        """Background loop to monitor clipboard."""
        while self.monitoring:
            try:
                current = pyperclip.paste()
                if current and current != self.last_content:
                    self.add_to_history(current)
                    self.last_content = current
            except Exception:
                pass
            time.sleep(0.5)
    
    def add_to_history(self, content: str):
        """Add content to clipboard history."""
        if content and content not in self.history:
            self.history.insert(0, content)
            if len(self.history) > self.max_history:
                self.history.pop()
    
    def get_previous(self, index: int = 1) -> str:
        """Get previous clipboard item by index (1-based)."""
        if 0 < index <= len(self.history):
            return self.history[index - 1]
        return None
    
    def paste_previous(self, index: int = 1) -> str:
        """Paste a previous clipboard item."""
        content = self.get_previous(index)
        if content:
            pyperclip.copy(content)
            import pyautogui
            time.sleep(0.2)
            pyautogui.hotkey('ctrl', 'v')
            return f"Pasted item from clipboard history."
        return "No item found in clipboard history."
    
    def list_history(self, count: int = 5) -> str:
        """List recent clipboard items."""
        if not self.history:
            return "Clipboard history is empty."
        
        items = []
        for i, item in enumerate(self.history[:count], 1):
            preview = item[:50] + "..." if len(item) > 50 else item
            items.append(f"{i}. {preview}")
        
        return "Recent clipboard:\n" + "\n".join(items)
    
    def clear_history(self) -> str:
        """Clear clipboard history."""
        self.history.clear()
        return "Clipboard history cleared."
