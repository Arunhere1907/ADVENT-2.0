import pyttsx3
import threading

class Speaker:
    def __init__(self):
        self.engine = pyttsx3.init()
        # Adjust voice — find a good one on your system
        voices = self.engine.getProperty('voices')
        self.engine.setProperty('voice', voices[0].id)  # change index if you want female voice
        self.engine.setProperty('rate', 185)    # speed
        self.engine.setProperty('volume', 0.95) # volume
        self._lock = threading.Lock()

    def say(self, text):
        print(f"[ADVENT] -> {text}")
        with self._lock:
            self.engine.say(text)
            self.engine.runAndWait()