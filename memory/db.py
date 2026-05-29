import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'advent.db')

class Memory:
    def __init__(self):
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self._create_tables()
        print("[ADVENT] Memory loaded.")

    def _create_tables(self):
        c = self.conn.cursor()

        # Every interaction ADVENT has
        c.execute('''
            CREATE TABLE IF NOT EXISTS interactions (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                command   TEXT,
                intent    TEXT,
                response  TEXT
            )
        ''')

        # Learned preferences — key/value store
        # e.g. "deepika_number" → "+919XXXXXXXX"
        # e.g. "yes_words" → "yep,yeah,yup,haan"
        c.execute('''
            CREATE TABLE IF NOT EXISTS preferences (
                key   TEXT PRIMARY KEY,
                value TEXT
            )
        ''')

        # App usage — for the usage tracker (Day 4)
        c.execute('''
            CREATE TABLE IF NOT EXISTS app_usage (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                app_name  TEXT,
                timestamp TEXT
            )
        ''')

        # Corrections — when user corrects ADVENT
        # Used to retrain classifier
        c.execute('''
            CREATE TABLE IF NOT EXISTS corrections (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp        TEXT,
                original_text    TEXT,
                wrong_intent     TEXT,
                correct_intent   TEXT
            )
        ''')

        self.conn.commit()

    # ── INTERACTIONS ─────────────────────────────────────────────────────
    def log(self, command: str, intent: str, response: str):
        self.conn.execute(
            'INSERT INTO interactions (timestamp, command, intent, response) VALUES (?,?,?,?)',
            (datetime.now().isoformat(), command, intent, response)
        )
        self.conn.commit()

    def get_recent(self, n: int = 10) -> list:
        rows = self.conn.execute(
            'SELECT timestamp, command, intent, response FROM interactions ORDER BY id DESC LIMIT ?', (n,)
        ).fetchall()
        return rows[::-1]  # chronological order

    # ── PREFERENCES ──────────────────────────────────────────────────────
    def save(self, key: str, value: str):
        self.conn.execute(
            'INSERT OR REPLACE INTO preferences (key, value) VALUES (?,?)', (key, value)
        )
        self.conn.commit()

    def get(self, key: str, default=None):
        row = self.conn.execute(
            'SELECT value FROM preferences WHERE key=?', (key,)
        ).fetchone()
        return row[0] if row else default

    def all_preferences(self) -> dict:
        rows = self.conn.execute('SELECT key, value FROM preferences').fetchall()
        return {k: v for k, v in rows}

    # ── APP USAGE ────────────────────────────────────────────────────────
    def log_app(self, app_name: str):
        self.conn.execute(
            'INSERT INTO app_usage (app_name, timestamp) VALUES (?,?)',
            (app_name.lower(), datetime.now().isoformat())
        )
        self.conn.commit()

    def get_app_stats(self) -> dict:
        """Returns {app_name: total_opens} sorted by frequency."""
        rows = self.conn.execute(
            'SELECT app_name, COUNT(*) as cnt FROM app_usage GROUP BY app_name ORDER BY cnt DESC'
        ).fetchall()
        return {app: cnt for app, cnt in rows}

    def get_frequent_apps(self, min_opens: int = 3) -> list:
        """Apps opened more than min_opens times — for the habit suggester."""
        stats = self.get_app_stats()
        return [app for app, cnt in stats.items() if cnt >= min_opens]

    # ── CORRECTIONS ──────────────────────────────────────────────────────
    def log_correction(self, text: str, wrong: str, correct: str):
        self.conn.execute(
            'INSERT INTO corrections (timestamp, original_text, wrong_intent, correct_intent) VALUES (?,?,?,?)',
            (datetime.now().isoformat(), text, wrong, correct)
        )
        self.conn.commit()

    # ── CONTACTS ─────────────────────────────────────────────────────────
    def save_contact(self, name: str, number: str):
        self.save(f"contact_{name.lower()}", number)

    def get_contact(self, name: str):
        return self.get(f"contact_{name.lower()}")

    def all_contacts(self) -> dict:
        prefs = self.all_preferences()
        return {
            k.replace("contact_", ""): v
            for k, v in prefs.items()
            if k.startswith("contact_")
        }

    def close(self):
        self.conn.close()