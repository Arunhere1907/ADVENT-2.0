import threading

HOTKEY = 'ctrl+space'   # change this if you want a different shortcut


class Listener:
    def __init__(self):
        print("[ADVENT] Loading SpeechRecognition engine...")

        import speech_recognition as sr
        self.sr          = sr
        self.recognizer  = sr.Recognizer()
        self.mic         = sr.Microphone()

        # Calibrate for ambient noise once at startup
        print("[ADVENT] Calibrating microphone for ambient noise...")
        with self.mic as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=2.0)  # Increased from 1.5
        print("[ADVENT] Microphone calibrated.")

        # Improved recognizer sensitivity for better accuracy
        self.recognizer.energy_threshold   = 400  # Increased from 300 for clearer speech
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.dynamic_energy_adjustment_damping = 0.15
        self.recognizer.dynamic_energy_ratio = 1.5
        self.recognizer.pause_threshold    = 0.8   # Reduced from 1.0 for faster response
        self.recognizer.phrase_threshold   = 0.3   # minimum seconds for a phrase
        self.recognizer.non_speaking_duration = 0.5

        self._triggered     = threading.Event()
        self._on_trigger_cb = None   # callback to notify when trigger fires

        # Register global hotkey (may need admin on some Windows configs)
        try:
            import keyboard
            keyboard.add_hotkey(HOTKEY, self._on_hotkey)
            print(f"[ADVENT] Hotkey registered: {HOTKEY}")
        except Exception as e:
            print(f"[ADVENT] WARNING: Could not register hotkey '{HOTKEY}': {e}")
            print("[ADVENT] Try running as Administrator if hotkey doesn't work.")

        print("[ADVENT] Ready.")

    def _on_hotkey(self):
        """Called when hotkey pressed — from any window."""
        self._triggered.set()

    def trigger(self):
        """Called externally (widget click) to activate listening."""
        self._triggered.set()

    def on_trigger(self, callback):
        """Register callback to be notified when trigger fires (for state updates)."""
        self._on_trigger_cb = callback

    # ── RECORD + TRANSCRIBE (SpeechRecognition handles both) ─────────────
    def _listen_and_transcribe(self, timeout=8) -> str | None:
        """
        Uses SpeechRecognition to listen via the microphone and transcribe
        using Google's free Web Speech API with Hinglish support.
        """
        print("[ADVENT] Listening for command...")
        try:
            with self.mic as source:
                # Re-adjust for ambient noise before each listen (improves accuracy)
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                
                # listen() auto-detects speech start and silence end
                audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=15)

            print("[ADVENT] Transcribing...")
            
            # Try multiple language combinations for better Hinglish support
            results = []
            
            # Method 1: Try English (US) - best for English commands
            try:
                text_en = self.recognizer.recognize_google(audio, language='en-US')
                if text_en:
                    results.append(('en-US', text_en.strip().lower()))
                    print(f"[ADVENT] English: '{text_en}'")
            except:
                pass
            
            # Method 2: Try Hindi - captures Hindi words better
            try:
                text_hi = self.recognizer.recognize_google(audio, language='hi-IN')
                if text_hi:
                    results.append(('hi-IN', text_hi.strip().lower()))
                    print(f"[ADVENT] Hindi: '{text_hi}'")
            except:
                pass
            
            # Method 3: Try English (India) - best for Hinglish
            try:
                text_in = self.recognizer.recognize_google(audio, language='en-IN')
                if text_in:
                    results.append(('en-IN', text_in.strip().lower()))
                    print(f"[ADVENT] English (India): '{text_in}'")
            except:
                pass
            
            # Choose the best result (prefer en-IN for Hinglish, then en-US)
            if results:
                # Prefer en-IN (Hinglish), then en-US, then hi-IN
                for lang, text in results:
                    if lang == 'en-IN':
                        return text
                for lang, text in results:
                    if lang == 'en-US':
                        return text
                # Return first available
                return results[0][1]
            
            return None

        except self.sr.WaitTimeoutError:
            print("[ADVENT] No speech detected (timed out).")
            return None
        except self.sr.UnknownValueError:
            print("[ADVENT] Could not understand audio.")
            return None
        except self.sr.RequestError as e:
            print(f"[ADVENT] Google API error: {e}")
            # Fallback: try offline with sphinx if available
            try:
                print("[ADVENT] Trying offline fallback (Sphinx)...")
                text = self.recognizer.recognize_sphinx(audio, language='en-US')
                return text.strip().lower() if text else None
            except Exception:
                print("[ADVENT] Offline fallback also failed.")
                return None

    # ── MAIN ENTRY POINT ─────────────────────────────────────────────────
    def wait_for_command(self) -> str | None:
        """
        Blocks until hotkey pressed or trigger() called externally.
        Then records and transcribes the command.
        Returns transcribed text or None.
        """
        print(f"[ADVENT] Waiting... (press {HOTKEY} or click reactor)")
        self._triggered.clear()
        self._triggered.wait()      # blocks here until hotkey or widget click

        # Notify that trigger fired (for state updates)
        if self._on_trigger_cb:
            try:
                self._on_trigger_cb()
            except Exception:
                pass

        text = self._listen_and_transcribe()
        print(f"[ADVENT] You said: '{text}'")
        return text if text else None