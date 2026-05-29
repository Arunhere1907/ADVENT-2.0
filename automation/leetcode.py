"""
ADVENT LeetCode Integration
Helps with LeetCode problems, explanations, and solutions.
Connects to your LeetCode account for personalized tracking.
"""

import os
import re
import requests
from typing import Optional, Dict, List
from datetime import datetime

class LeetCodeHelper:
    def __init__(self, gemini):
        self.gemini = gemini
        self.current_problem = None
        self.current_language = "python"
        self.username = None
        self.session = None
        
        # Load LeetCode credentials
        self._load_credentials()
        
        # Initialize username mappings storage
        from memory.db import Memory
        self.memory = Memory()
    
    def save_username_mapping(self, name: str, leetcode_username: str) -> str:
        """Save a mapping from a friendly name to LeetCode username."""
        key = f"leetcode_user_{name.lower()}"
        self.memory.save(key, leetcode_username)
        return f"Saved: {name} → {leetcode_username}"
    
    def get_username_mapping(self, name: str) -> Optional[str]:
        """Get LeetCode username for a friendly name."""
        key = f"leetcode_user_{name.lower()}"
        return self.memory.get(key)
    
    def _load_credentials(self):
        """Load LeetCode username from .env file."""
        env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
        
        if os.path.exists(env_path):
            try:
                with open(env_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        # Skip empty lines and comments
                        if not line or line.startswith('#'):
                            continue
                        if line.startswith('LEETCODE_USERNAME='):
                            username_value = line.split('=', 1)[1].strip()
                            # Remove any quotes if present
                            username_value = username_value.strip('"').strip("'")
                            if username_value and username_value != "your_leetcode_username_here":
                                self.username = username_value
                                print(f"[ADVENT] LeetCode account connected: {self.username}")
                                return
            except Exception as e:
                print(f"[ADVENT] Error loading LeetCode credentials: {e}")
        
        # If we get here, username wasn't loaded
        if not self.username:
            print("[ADVENT] LeetCode username not configured. Use: set leetcode username [your_username]")
    
    def set_username(self, username: str) -> str:
        """Set LeetCode username."""
        self.username = username
        
        # Save to .env
        env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
        try:
            # Read existing content
            with open(env_path, 'r') as f:
                lines = f.readlines()
            
            # Update or add username
            found = False
            for i, line in enumerate(lines):
                if line.startswith('LEETCODE_USERNAME='):
                    lines[i] = f'LEETCODE_USERNAME={username}\n'
                    found = True
                    break
            
            if not found:
                lines.append(f'\nLEETCODE_USERNAME={username}\n')
            
            # Write back
            with open(env_path, 'w') as f:
                f.writelines(lines)
            
            return f"LeetCode account connected: {username}"
        except Exception as e:
            return f"Error saving username: {str(e)}"
    
    def get_user_stats(self, username: str = None) -> str:
        """
        Get LeetCode statistics for any user.
        
        Args:
            username: LeetCode username to query. If None, uses configured username.
        
        Returns:
            Formatted stats string or tuple (needs_username, name) if username not found
        """
        # Use provided username or fall back to configured username
        target_username = username if username else self.username
        
        if not target_username:
            return "No LeetCode username provided. Say: show leetcode stats of [username]"
        
        try:
            # LeetCode GraphQL API
            url = "https://leetcode.com/graphql"
            
            query = """
            query getUserProfile($username: String!) {
                matchedUser(username: $username) {
                    username
                    submitStats {
                        acSubmissionNum {
                            difficulty
                            count
                        }
                    }
                    profile {
                        ranking
                        reputation
                    }
                }
            }
            """
            
            response = requests.post(
                url,
                json={"query": query, "variables": {"username": target_username}},
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                user = data.get('data', {}).get('matchedUser')
                
                if not user:
                    # Return special marker for username not found
                    return ("NEEDS_USERNAME", target_username)
                
                stats = user.get('submitStats', {}).get('acSubmissionNum', [])
                profile = user.get('profile', {})
                
                # Parse stats
                easy = next((s['count'] for s in stats if s['difficulty'] == 'Easy'), 0)
                medium = next((s['count'] for s in stats if s['difficulty'] == 'Medium'), 0)
                hard = next((s['count'] for s in stats if s['difficulty'] == 'Hard'), 0)
                total = easy + medium + hard
                
                ranking = profile.get('ranking', 'N/A')
                
                # Check if this is the user's own stats
                is_own_stats = (target_username == self.username)
                
                result = f"""LeetCode Stats for {target_username}:

📊 Problems Solved: {total}
   • Easy: {easy}
   • Medium: {medium}
   • Hard: {hard}

🏆 Ranking: {ranking}

{'Keep grinding! 💪' if is_own_stats else 'Impressive progress! 🎯'}"""
                
                return result
            else:
                return f"Failed to fetch stats. Status: {response.status_code}"
                
        except requests.exceptions.RequestException as e:
            return f"Network error: {str(e)}"
        except Exception as e:
            return f"Error fetching stats: {str(e)}"
    
    
    def compare_users(self, username1: str, username2: str = None) -> str:
        """
        Compare LeetCode stats between two users with formatted table.
        
        Args:
            username1: First username to compare
            username2: Second username (defaults to configured username)
        
        Returns:
            Comparison result with formatted table or tuple if username needed
        """
        # Use configured username as second user if not provided
        if not username2:
            username2 = self.username
            if not username2:
                return "Please configure your username first or provide two usernames to compare."
        
        try:
            # Fetch stats for both users
            url = "https://leetcode.com/graphql"
            
            query = """
            query getUserProfile($username: String!) {
                matchedUser(username: $username) {
                    username
                    submitStats {
                        acSubmissionNum {
                            difficulty
                            count
                        }
                    }
                    profile {
                        ranking
                    }
                }
            }
            """
            
            # Fetch user 1
            response1 = requests.post(
                url,
                json={"query": query, "variables": {"username": username1}},
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            # Fetch user 2
            response2 = requests.post(
                url,
                json={"query": query, "variables": {"username": username2}},
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response1.status_code != 200 or response2.status_code != 200:
                return "Failed to fetch stats for comparison."
            
            user1_data = response1.json().get('data', {}).get('matchedUser')
            user2_data = response2.json().get('data', {}).get('matchedUser')
            
            if not user1_data:
                return ("NEEDS_USERNAME", username1)
            if not user2_data:
                return ("NEEDS_USERNAME", username2)
            
            # Parse stats for user 1
            stats1 = user1_data.get('submitStats', {}).get('acSubmissionNum', [])
            easy1 = next((s['count'] for s in stats1 if s['difficulty'] == 'Easy'), 0)
            medium1 = next((s['count'] for s in stats1 if s['difficulty'] == 'Medium'), 0)
            hard1 = next((s['count'] for s in stats1 if s['difficulty'] == 'Hard'), 0)
            total1 = easy1 + medium1 + hard1
            ranking1 = user1_data.get('profile', {}).get('ranking', 'N/A')
            
            # Parse stats for user 2
            stats2 = user2_data.get('submitStats', {}).get('acSubmissionNum', [])
            easy2 = next((s['count'] for s in stats2 if s['difficulty'] == 'Easy'), 0)
            medium2 = next((s['count'] for s in stats2 if s['difficulty'] == 'Medium'), 0)
            hard2 = next((s['count'] for s in stats2 if s['difficulty'] == 'Hard'), 0)
            total2 = easy2 + medium2 + hard2
            ranking2 = user2_data.get('profile', {}).get('ranking', 'N/A')
            
            # Determine who's ahead
            if total1 > total2:
                leader = username1
                diff = total1 - total2
            elif total2 > total1:
                leader = username2
                diff = total2 - total1
            else:
                leader = "Tie"
                diff = 0
            
            # Create formatted table
            result = f"""
╔══════════════════════════════════════════════════════════════╗
║           🔥 LEETCODE STATS COMPARISON 🔥                    ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  👤 {username1:<25}  👤 {username2:<25} ║
║  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━  ║
║                                                              ║
║  📊 Total:      {total1:<6}          📊 Total:      {total2:<6}       ║
║  🟢 Easy:       {easy1:<6}          🟢 Easy:       {easy2:<6}       ║
║  🟡 Medium:     {medium1:<6}          🟡 Medium:     {medium2:<6}       ║
║  🔴 Hard:       {hard1:<6}          🔴 Hard:       {hard2:<6}       ║
║  🏆 Rank:       {str(ranking1):<6}          🏆 Rank:       {str(ranking2):<6}       ║
║                                                              ║
╠══════════════════════════════════════════════════════════════╣
"""
            
            if leader == "Tie":
                result += "║  🤝 It's a tie! Both have solved the same number!       ║\n"
            else:
                result += f"║  🏆 {leader} is ahead by {diff} problem{'s' if diff != 1 else ''}!{' ' * (25 - len(leader) - len(str(diff)))}║\n"
            
            result += "╚══════════════════════════════════════════════════════════════╝"
            
            return result
            
        except Exception as e:
            return f"Error comparing users: {str(e)}"
    
    def get_recent_submissions(self, limit: int = 5) -> str:
        """Get user's recent submissions."""
        if not self.username:
            return "No LeetCode username configured."
        
        try:
            url = "https://leetcode.com/graphql"
            
            query = """
            query getRecentSubmissions($username: String!, $limit: Int!) {
                recentSubmissionList(username: $username, limit: $limit) {
                    title
                    titleSlug
                    timestamp
                    statusDisplay
                    lang
                }
            }
            """
            
            response = requests.post(
                url,
                json={"query": query, "variables": {"username": self.username, "limit": limit}},
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                submissions = data.get('data', {}).get('recentSubmissionList', [])
                
                if not submissions:
                    return "No recent submissions found."
                
                result = f"Recent Submissions for {self.username}:\n\n"
                
                for i, sub in enumerate(submissions, 1):
                    title = sub.get('title', 'Unknown')
                    status = sub.get('statusDisplay', 'Unknown')
                    lang = sub.get('lang', 'Unknown')
                    timestamp = sub.get('timestamp', 0)
                    
                    # Convert timestamp
                    time_str = datetime.fromtimestamp(int(timestamp)).strftime('%Y-%m-%d %H:%M')
                    
                    status_emoji = "✅" if status == "Accepted" else "❌"
                    
                    result += f"{i}. {status_emoji} {title}\n"
                    result += f"   Status: {status} | Language: {lang}\n"
                    result += f"   Time: {time_str}\n\n"
                
                return result
            else:
                return f"Failed to fetch submissions. Status: {response.status_code}"
                
        except Exception as e:
            return f"Error fetching submissions: {str(e)}"
    
    def get_daily_challenge(self) -> str:
        """Get today's LeetCode daily challenge."""
        try:
            url = "https://leetcode.com/graphql"
            
            query = """
            query questionOfToday {
                activeDailyCodingChallengeQuestion {
                    date
                    link
                    question {
                        title
                        titleSlug
                        difficulty
                        content
                    }
                }
            }
            """
            
            response = requests.post(
                url,
                json={"query": query},
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                challenge = data.get('data', {}).get('activeDailyCodingChallengeQuestion')
                
                if not challenge:
                    return "No daily challenge found."
                
                question = challenge.get('question', {})
                title = question.get('title', 'Unknown')
                difficulty = question.get('difficulty', 'Unknown')
                link = challenge.get('link', '')
                
                result = f"""📅 Today's LeetCode Daily Challenge:

🎯 {title}
📊 Difficulty: {difficulty}
🔗 Link: https://leetcode.com{link}

Want me to explain this problem? Say: explain daily challenge"""
                
                return result
            else:
                return f"Failed to fetch daily challenge. Status: {response.status_code}"
                
        except Exception as e:
            return f"Error fetching daily challenge: {str(e)}"
    
    def recommend_problems(self, difficulty: str = "medium", topic: str = "") -> str:
        """Recommend problems based on user's progress."""
        if not self.username:
            return "Connect your LeetCode account first to get personalized recommendations."
        
        prompt = f"""Based on a LeetCode user's profile, recommend 5 {difficulty} difficulty problems{f' on {topic}' if topic else ''}.

For each problem, provide:
1. Problem name
2. Why it's good practice
3. Key concepts it covers
4. Estimated time to solve

Make recommendations progressive and educational."""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response
    
    def explain_problem(self, problem_text: str) -> str:
        """
        Explain a LeetCode problem in simple terms.
        """
        prompt = f"""Explain this LeetCode problem in simple, clear terms:

Problem:
{problem_text}

Provide:
1. What the problem is asking (in plain English)
2. Key constraints to remember
3. Example walkthrough
4. Common edge cases to consider

Keep it beginner-friendly and clear."""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response
    
    def suggest_approach(self, problem_text: str, difficulty: str = "medium") -> str:
        """
        Suggest approach/algorithm for solving the problem.
        """
        prompt = f"""Suggest an approach to solve this LeetCode problem:

Problem:
{problem_text}

Difficulty: {difficulty}

Provide:
1. Intuition/thought process
2. Algorithm/approach name (if applicable)
3. Step-by-step approach
4. Time and space complexity
5. Why this approach works

Don't write code yet, just explain the strategy."""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response
    
    def generate_solution(self, problem_text: str, language: str = "python", 
                         approach: str = "") -> str:
        """
        Generate solution code for a LeetCode problem.
        """
        self.current_language = language
        
        prompt = f"""Write a clean, optimized solution for this LeetCode problem in {language}:

Problem:
{problem_text}

{f"Approach: {approach}" if approach else ""}

Requirements:
- Clean, readable code
- Proper comments explaining logic
- Optimal time/space complexity
- Handle edge cases
- Follow {language} best practices

Solution:"""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response
    
    def explain_solution(self, code: str) -> str:
        """
        Explain how a LeetCode solution works.
        """
        prompt = f"""Explain how this LeetCode solution works:

Code:
```
{code}
```

Provide:
1. Line-by-line explanation of key parts
2. Why this approach works
3. Time complexity analysis
4. Space complexity analysis
5. Any optimizations used

Make it clear and educational."""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response
    
    def debug_solution(self, code: str, error: str = "", test_case: str = "") -> str:
        """
        Debug a LeetCode solution that's not working.
        """
        prompt = f"""Debug this LeetCode solution:

Code:
```
{code}
```

{f"Error: {error}" if error else ""}
{f"Failing test case: {test_case}" if test_case else ""}

Provide:
1. What's wrong with the code
2. Why it's failing
3. How to fix it
4. Corrected code
5. Explanation of the fix"""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response
    
    def optimize_solution(self, code: str, current_complexity: str = "") -> str:
        """
        Optimize a working LeetCode solution.
        """
        prompt = f"""Optimize this LeetCode solution:

Current code:
```
{code}
```

{f"Current complexity: {current_complexity}" if current_complexity else ""}

Provide:
1. Current approach analysis
2. Optimization opportunities
3. Optimized code
4. New time/space complexity
5. Trade-offs (if any)"""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response
    
    def similar_problems(self, problem_text: str) -> str:
        """
        Suggest similar LeetCode problems for practice.
        """
        prompt = f"""Based on this LeetCode problem:

{problem_text}

Suggest 5 similar problems that use:
- Same data structures
- Same algorithms
- Similar patterns
- Progressive difficulty

For each, provide:
- Problem name
- Why it's similar
- Key concept it practices"""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response
    
    def pattern_recognition(self, problem_text: str) -> str:
        """
        Identify the pattern/category of a LeetCode problem.
        """
        prompt = f"""Identify the pattern/category for this LeetCode problem:

{problem_text}

Provide:
1. Pattern name (e.g., Two Pointers, Sliding Window, DP, etc.)
2. Why this pattern applies
3. Key indicators that suggest this pattern
4. Template/framework for this pattern
5. Other problems that use this pattern"""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response
    
    def interview_tips(self, problem_text: str) -> str:
        """
        Get interview tips for discussing this problem.
        """
        prompt = f"""Provide interview tips for this LeetCode problem:

{problem_text}

Include:
1. How to approach it in an interview
2. What to clarify with interviewer
3. How to think out loud
4. Common mistakes to avoid
5. Follow-up questions interviewer might ask
6. How to discuss trade-offs"""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response
    
    def test_cases(self, problem_text: str, solution_code: str = "") -> str:
        """
        Generate comprehensive test cases.
        """
        code_section = f"Solution code:\n```\n{solution_code}\n```" if solution_code else ""
        
        prompt = f"""Generate comprehensive test cases for this LeetCode problem:

Problem:
{problem_text}

{code_section}

Provide:
1. Basic test cases
2. Edge cases
3. Large input cases
4. Corner cases
5. Expected outputs for each

Format as: Input -> Expected Output"""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response
    
    def complexity_analysis(self, code: str) -> str:
        """
        Analyze time and space complexity of solution.
        """
        prompt = f"""Analyze the complexity of this solution:

Code:
```
{code}
```

Provide:
1. Time complexity (with explanation)
2. Space complexity (with explanation)
3. Best case, average case, worst case
4. Why this complexity
5. Can it be improved?"""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response
    
    def convert_language(self, code: str, from_lang: str, to_lang: str) -> str:
        """
        Convert solution from one language to another.
        """
        prompt = f"""Convert this {from_lang} solution to {to_lang}:

{from_lang} code:
```
{code}
```

Requirements:
- Maintain same logic and approach
- Use {to_lang} idioms and best practices
- Add comments for {to_lang}-specific features
- Keep it clean and readable

{to_lang} code:"""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response
