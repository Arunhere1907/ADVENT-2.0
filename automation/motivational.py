"""
Motivational Quotes for ADVENT
Fetches and delivers motivational quotes.
"""
import random
import requests
import json

class MotivationalQuotes:
    def __init__(self):
        self.fallback_quotes = [
            "The only way to do great work is to love what you do.",
            "Believe you can and you're halfway there.",
            "Success is not final, failure is not fatal: it is the courage to continue that counts.",
            "The future belongs to those who believe in the beauty of their dreams.",
            "It always seems impossible until it's done.",
            "Don't watch the clock; do what it does. Keep going.",
            "The harder you work for something, the greater you'll feel when you achieve it.",
            "Dream bigger. Do bigger.",
            "Don't stop when you're tired. Stop when you're done.",
            "Wake up with determination. Go to bed with satisfaction.",
            "Do something today that your future self will thank you for.",
            "Little things make big days.",
            "It's going to be hard, but hard does not mean impossible.",
            "Don't wait for opportunity. Create it.",
            "Sometimes we're tested not to show our weaknesses, but to discover our strengths."
        ]
    
    def get_quote(self) -> str:
        """Get a motivational quote."""
        try:
            # Try to fetch from API
            response = requests.get('https://api.quotable.io/random?tags=inspirational', timeout=3)
            if response.status_code == 200:
                data = response.json()
                return f"{data['content']} — {data['author']}"
        except Exception:
            pass
        
        # Fallback to local quotes
        return random.choice(self.fallback_quotes)
    
    def get_sarcastic_quote(self) -> str:
        """Get a sarcastic/funny quote."""
        sarcastic_quotes = [
            "I'm not lazy, I'm on energy-saving mode.",
            "I'm not arguing, I'm just explaining why I'm right.",
            "I'm not procrastinating, I'm doing side quests.",
            "Coffee: because adulting is hard.",
            "I'm not weird, I'm limited edition.",
            "I'm not short, I'm concentrated awesome.",
            "I don't need anger management, I need people to stop annoying me.",
            "I'm not always sarcastic. Sometimes I'm sleeping.",
            "I'm not bossy, I just have better ideas.",
            "I'm not clumsy, the floor just hates me."
        ]
        return random.choice(sarcastic_quotes)
