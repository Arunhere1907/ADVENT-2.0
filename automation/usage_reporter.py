"""
Usage Reporter for ADVENT
Generates daily and weekly usage reports.
"""
from datetime import datetime, timedelta
from collections import defaultdict

class UsageReporter:
    def __init__(self, memory):
        self.memory = memory
    
    def daily_report(self) -> str:
        """Generate daily usage report."""
        today = datetime.now().date()
        
        # Get today's interactions
        all_interactions = self.memory.get_recent(1000)
        
        today_interactions = [
            (ts, cmd, intent, resp) 
            for ts, cmd, intent, resp in all_interactions
            if datetime.fromisoformat(ts).date() == today
        ]
        
        if not today_interactions:
            return "No activity recorded today."
        
        # Count by intent
        intent_counts = defaultdict(int)
        for _, _, intent, _ in today_interactions:
            intent_counts[intent] += 1
        
        # Get app usage
        app_stats = self.memory.get_app_stats()
        
        report = f"Today's Activity ({len(today_interactions)} commands):\n"
        
        # Top intents
        top_intents = sorted(intent_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        report += "\nTop Actions:\n"
        for intent, count in top_intents:
            action_name = intent.replace('_', ' ').title()
            report += f"  • {action_name}: {count} times\n"
        
        # Top apps
        if app_stats:
            top_apps = sorted(app_stats.items(), key=lambda x: x[1], reverse=True)[:5]
            report += "\nMost Used Apps:\n"
            for app, count in top_apps:
                report += f"  • {app.title()}: {count} times\n"
        
        return report
    
    def weekly_report(self) -> str:
        """Generate weekly usage report."""
        today = datetime.now()
        week_ago = today - timedelta(days=7)
        
        # Get week's interactions
        all_interactions = self.memory.get_recent(5000)
        
        week_interactions = [
            (ts, cmd, intent, resp)
            for ts, cmd, intent, resp in all_interactions
            if datetime.fromisoformat(ts) >= week_ago
        ]
        
        if not week_interactions:
            return "No activity recorded this week."
        
        # Count by intent
        intent_counts = defaultdict(int)
        for _, _, intent, _ in week_interactions:
            intent_counts[intent] += 1
        
        # Get app usage
        app_stats = self.memory.get_app_stats()
        
        report = f"This Week's Activity ({len(week_interactions)} commands):\n"
        
        # Top intents
        top_intents = sorted(intent_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        report += "\nTop Actions:\n"
        for intent, count in top_intents:
            action_name = intent.replace('_', ' ').title()
            report += f"  • {action_name}: {count} times\n"
        
        # Top apps
        if app_stats:
            top_apps = sorted(app_stats.items(), key=lambda x: x[1], reverse=True)[:5]
            report += "\nMost Used Apps:\n"
            for app, count in top_apps:
                report += f"  • {app.title()}: {count} times\n"
        
        # Estimate time spent (rough calculation)
        youtube_count = app_stats.get('youtube', 0)
        if youtube_count > 0:
            estimated_hours = youtube_count * 0.5  # Assume 30 min per session
            report += f"\nEstimated YouTube time: {estimated_hours:.1f} hours\n"
        
        return report
    
    def what_did_i_do_today(self) -> str:
        """Summarize today's activities."""
        today = datetime.now().date()
        
        # Get today's interactions
        all_interactions = self.memory.get_recent(1000)
        
        today_interactions = [
            (ts, cmd, intent, resp)
            for ts, cmd, intent, resp in all_interactions
            if datetime.fromisoformat(ts).date() == today
        ]
        
        if not today_interactions:
            return "You haven't used ADVENT today yet."
        
        # Summarize activities
        activities = []
        
        for ts, cmd, intent, resp in today_interactions[-10:]:  # Last 10 activities
            time_str = datetime.fromisoformat(ts).strftime('%I:%M %p')
            action = intent.replace('_', ' ')
            activities.append(f"{time_str}: {action}")
        
        summary = "Here's what you did today:\n" + "\n".join(activities)
        
        return summary
