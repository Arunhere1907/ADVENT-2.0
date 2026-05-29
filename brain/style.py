import re
import os
import random
import pickle
from collections import defaultdict

STYLE_MODEL_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'style_model.pkl')

class StyleModel:
    """
    Markov chain trained on your WhatsApp messages.
    Learns your vocabulary, Hinglish patterns, sentence lengths,
    and generates replies that sound like you.
    """

    def __init__(self, order: int = 2):
        self.order   = order          # bigram chain by default
        self.chain   = defaultdict(list)
        self.starts  = []             # valid sentence starting tokens
        self.trained = False
        self.total_messages = 0

        if os.path.exists(STYLE_MODEL_PATH):
            self._load()
            print(f"[ADVENT] Style model loaded. Trained on {self.total_messages} messages.")
        else:
            print("[ADVENT] No style model found. Train it with: style.train_from_export('path/to/chat.txt', 'YourName')")

    # ── WHATSAPP PARSER ──────────────────────────────────────────────────
    def _parse_whatsapp_export(self, filepath: str, your_name: str) -> list:
        """
        Handles the two common WhatsApp export formats:
        Format A: [DD/MM/YYYY, HH:MM:SS] Name: message
        Format B: DD/MM/YYYY, HH:MM - Name: message
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            raw = f.read()

        # Detect format
        fmt_a = re.compile(r'\[[\d/]+,\s[\d:]+\]\s(.+?):\s(.+)')
        fmt_b = re.compile(r'[\d/]+,\s[\d:]+ [AP]M - (.+?):\s(.+)')
        fmt_c = re.compile(r'[\d/]+,\s[\d:]+ - (.+?):\s(.+)')

        messages = []

        for pattern in [fmt_a, fmt_b, fmt_c]:
            matches = pattern.findall(raw)
            if matches:
                for name, msg in matches:
                    if name.strip().lower() == your_name.strip().lower():
                        msg = msg.strip()
                        # Skip system/media messages
                        if any(skip in msg.lower() for skip in [
                            '<media omitted>', 'image omitted', 'video omitted',
                            'audio omitted', 'sticker omitted', 'document omitted',
                            'this message was deleted', 'you deleted this message',
                            'end-to-end encrypted', 'missed voice call', 'missed video call'
                        ]):
                            continue
                        messages.append(msg)
                break  # found correct format

        return messages

    # ── CHAIN BUILDER ────────────────────────────────────────────────────
    def _build_chain(self, messages: list):
        self.chain  = defaultdict(list)
        self.starts = []

        for msg in messages:
            words = msg.lower().split()
            if len(words) < 2:
                continue

            # Track valid start states
            start_key = tuple(words[:self.order])
            self.starts.append(start_key)

            # Build transitions
            for i in range(len(words) - self.order):
                key  = tuple(words[i:i + self.order])
                next_word = words[i + self.order]
                self.chain[key].append(next_word)

    # ── TRAIN ────────────────────────────────────────────────────────────
    def train_from_export(self, filepath: str, your_name: str):
        """
        Main entry point.
        filepath: path to WhatsApp exported .txt file
        your_name: exactly as it appears in the chat (e.g. 'Arun')
        """
        print(f"[ADVENT] Parsing WhatsApp export for '{your_name}'...")
        messages = self._parse_whatsapp_export(filepath, your_name)

        if not messages:
            print("[ADVENT] No messages found. Check the file path and your name spelling.")
            return

        self.total_messages = len(messages)
        print(f"[ADVENT] Found {self.total_messages} messages from {your_name}. Building style model...")

        self._build_chain(messages)
        self.trained = True
        self._save()
        print(f"[ADVENT] Style model trained on {self.total_messages} messages.")

    def train_from_multiple(self, exports: list, your_name: str):
        """Train on multiple WhatsApp exports at once."""
        all_messages = []
        for path in exports:
            msgs = self._parse_whatsapp_export(path, your_name)
            all_messages.extend(msgs)
            print(f"[ADVENT] Loaded {len(msgs)} messages from {os.path.basename(path)}")

        self.total_messages = len(all_messages)
        self._build_chain(all_messages)
        self.trained = True
        self._save()
        print(f"[ADVENT] Style model trained on {self.total_messages} total messages.")

    # ── GENERATE ─────────────────────────────────────────────────────────
    def generate(self, seed_words: list = None, max_words: int = 15) -> str:
        """Generate a message in your style."""
        if not self.trained or not self.starts:
            return ""

        # Pick starting point
        if seed_words:
            # Try to seed from context
            seed_key = tuple(w.lower() for w in seed_words[-self.order:])
            if seed_key in self.chain:
                current = list(seed_key)
            else:
                current = list(random.choice(self.starts))
        else:
            current = list(random.choice(self.starts))

        result = current[:]

        for _ in range(max_words - self.order):
            key = tuple(current[-self.order:])
            if key not in self.chain:
                break
            next_word = random.choice(self.chain[key])
            result.append(next_word)
            current.append(next_word)

            # Natural stop at sentence-ending punctuation
            if next_word.endswith(('.', '!', '?')):
                break

        return ' '.join(result)

    def generate_reply(self, max_words: int = 12) -> str:
        """
        Generate a short reply in your style.
        Keeps it natural — short like real texts.
        """
        # Try a few times to get something decent length
        for _ in range(5):
            text = self.generate(max_words=max_words)
            words = text.split()
            if 3 <= len(words) <= max_words:
                return text

        return self.generate(max_words=8)

    def get_sample_replies(self, n: int = 3) -> list:
        """Generate n sample replies — useful for testing the model."""
        return [self.generate_reply() for _ in range(n)]

    # ── SAVE / LOAD ──────────────────────────────────────────────────────
    def _save(self):
        with open(STYLE_MODEL_PATH, 'wb') as f:
            pickle.dump({
                'chain':          dict(self.chain),
                'starts':         self.starts,
                'order':          self.order,
                'trained':        self.trained,
                'total_messages': self.total_messages
            }, f)

    def _load(self):
        with open(STYLE_MODEL_PATH, 'rb') as f:
            data = pickle.load(f)
        self.chain          = defaultdict(list, data['chain'])
        self.starts         = data['starts']
        self.order          = data['order']
        self.trained        = data['trained']
        self.total_messages = data.get('total_messages', 0)