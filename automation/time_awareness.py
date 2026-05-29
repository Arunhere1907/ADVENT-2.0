"""
Time Awareness for ADVENT
Provides context-aware greetings based on time of day.
"""
from datetime import datetime

class TimeAwareness:
    @staticmethod
    def get_greeting() -> str:
        """Get time-appropriate greeting."""
        hour = datetime.now().hour
        
        if 5 <= hour < 12:
            greetings = [
                "Good morning! Ready to start the day?",
                "Morning! Let's make today productive.",
                "Good morning! What can I help you with today?",
                "Rise and shine! How can I assist you?"
            ]
        elif 12 <= hour < 17:
            greetings = [
                "Good afternoon! How's your day going?",
                "Afternoon! What do you need?",
                "Good afternoon! Ready to get things done?",
                "Hey there! How can I help this afternoon?"
            ]
        elif 17 <= hour < 21:
            greetings = [
                "Good evening! Winding down or still working?",
                "Evening! What can I do for you?",
                "Good evening! How can I assist?",
                "Hey! Evening plans or work mode?"
            ]
        else:
            greetings = [
                "Working late? I'm here to help.",
                "Burning the midnight oil? What do you need?",
                "Late night session? Let's get it done.",
                "Night owl mode activated. How can I help?"
            ]
        
        import random
        return random.choice(greetings)
    
    @staticmethod
    def get_time_context() -> str:
        """Get current time context."""
        hour = datetime.now().hour
        
        if 5 <= hour < 12:
            return "morning"
        elif 12 <= hour < 17:
            return "afternoon"
        elif 17 <= hour < 21:
            return "evening"
        else:
            return "night"
