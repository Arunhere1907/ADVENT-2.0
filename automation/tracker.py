import os
import time
from datetime import datetime
from memory.db import Memory

# What counts as "yes" — expanded over time via memory
DEFAULT_YES = {"yes", "yep", "yeah", "yup", "sure", "okay", "ok",
               "haan", "ha", "do it", "go ahead", "open it", "yass"}
DEFAULT_NO  = {"no", "nope", "nah", "nahi", "later", "not now",
               "skip", "ignore", "cancel", "mat kar"}

class AppTracker:
    def __init__(self, memory: Memory, speaker, listener):
        self.memory   = memory
        self.speaker  = speaker
        self.listener = listener

        # Load learned yes/no from memory, fall back to defaults
        saved_yes = self.memory.get("yes_words", "")
        saved_no  = self.memory.get("no_words",  "")

        self.yes_words = DEFAULT_YES | set(saved_yes.split(",")) if saved_yes else DEFAULT_YES
        self.no_words  = DEFAULT_NO  | set(saved_no.split(","))  if saved_no  else DEFAULT_NO

    # ── LEARN YES / NO STYLE ─────────────────────────────────────────────
    def _is_yes(self, text: str) -> bool:
        t = text.lower().strip()
        return any(w in t for w in self.yes_words)

    def _is_no(self, text: str) -> bool:
        t = text.lower().strip()
        return any(w in t for w in self.no_words)

    def learn_response(self, response: str, was_yes: bool):
        """
        When user replies to a suggestion, learn their word as yes or no.
        Stores it back into memory so it persists.
        """
        word = response.lower().strip().split()[0] if response.strip() else ""
        if not word:
            return

        if was_yes:
            self.yes_words.add(word)
            self.memory.save("yes_words", ",".join(self.yes_words))
        else:
            self.no_words.add(word)
            self.memory.save("no_words", ",".join(self.no_words))

    # ── SUGGEST BASED ON HABIT ───────────────────────────────────────────
    def check_and_suggest(self, from_automation=False) -> str | None:
        """
        Called on startup and periodically.
        If ADVENT sees you always open X at this time → asks if you want to.
        Returns the app name if user confirms, else None.
        """
        suggestion = self._get_habit_suggestion()
        if not suggestion:
            return None

        self.speaker.say(f"You usually open {suggestion} around this time. Want me to open it?")

        # Listen for yes/no
        raw = self.listener.wait_for_command()
        if not raw:
            return None

        if self._is_yes(raw):
            self.learn_response(raw, was_yes=True)
            self.speaker.say(f"Opening {suggestion}.")
            return suggestion
        else:
            self.learn_response(raw, was_yes=False)
            self.speaker.say("Okay, skipping.")
            return None

    def _get_habit_suggestion(self) -> str | None:
        """
        Look at app_usage history.
        If any app was opened 3+ times in the current hour window → suggest it.
        """
        stats = self.memory.get_app_stats()
        if not stats:
            return None

        current_hour = datetime.now().hour
        conn = self.memory.conn

        # Find apps opened frequently in this hour range (±1 hour)
        for app, total in stats.items():
            if total < 3:
                continue

            # Check how many times opened in this hour window
            rows = conn.execute(
                '''SELECT COUNT(*) FROM app_usage
                   WHERE app_name=?
                   AND CAST(strftime('%H', timestamp) AS INTEGER)
                   BETWEEN ? AND ?''',
                (app, max(0, current_hour - 1), min(23, current_hour + 1))
            ).fetchone()

            hour_count = rows[0] if rows else 0
            if hour_count >= 2:
                return app

        return None

    # ── MANUAL CONFIRM ───────────────────────────────────────────────────
    def ask_before_open(self, app_name: str) -> bool:
        """
        Ask user to confirm before opening a suggested app.
        Used when ADVENT proactively suggests something mid-session.
        """
        self.speaker.say(f"Do you want me to open {app_name}?")
        raw = self.listener.wait_for_command()
        if not raw:
            return False

        confirmed = self._is_yes(raw)
        self.learn_response(raw, was_yes=confirmed)
        return confirmed