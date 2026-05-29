"""
ADVENT Conversational AI Module
Provides natural conversation, emotional awareness, debate mode, and more.
"""

import os
import re
from typing import Optional, Dict, List

class ConversationManager:
    def __init__(self, gemini):
        self.gemini = gemini
        self.mode = 'normal'  # normal, debate, vent, chat
        self.debate_topic = None
        self.debate_side = None
        self.conversation_context = []
        self.user_tone = 'neutral'  # neutral, stressed, tired, excited, sad
        
    def detect_hinglish(self, text: str) -> bool:
        """Detect if text contains Hinglish (Hindi + English mix)."""
        hinglish_words = [
            'yaar', 'kya', 'hai', 'haan', 'nahi', 'acha', 'theek', 'chal',
            'bhai', 'dost', 'kaise', 'kahan', 'kyun', 'matlab', 'bas', 'abhi',
            'kal', 'aaj', 'raha', 'rahe', 'rahi', 'kar', 'karo', 'karna',
            'dekh', 'dekho', 'suno', 'bolo', 'batao', 'samajh', 'pata', 'pta'
        ]
        
        text_lower = text.lower()
        return any(word in text_lower for word in hinglish_words)
    
    def detect_emotional_state(self, text: str) -> str:
        """Detect user's emotional state from text."""
        text_lower = text.lower()
        
        # Stressed indicators
        stressed_words = ['stressed', 'pressure', 'overwhelmed', 'anxious', 'worried',
                         'tension', 'exhausted', 'frustrated', 'can\'t handle']
        if any(word in text_lower for word in stressed_words):
            return 'stressed'
        
        # Tired indicators
        tired_words = ['tired', 'sleepy', 'exhausted', 'drained', 'fatigue',
                      'can\'t focus', 'need rest', 'worn out']
        if any(word in text_lower for word in tired_words):
            return 'tired'
        
        # Sad indicators
        sad_words = ['sad', 'depressed', 'down', 'upset', 'hurt', 'crying',
                    'lonely', 'miserable', 'unhappy']
        if any(word in text_lower for word in sad_words):
            return 'sad'
        
        # Excited indicators
        excited_words = ['excited', 'amazing', 'awesome', 'great', 'fantastic',
                        'wonderful', 'happy', 'thrilled', 'pumped']
        if any(word in text_lower for word in excited_words):
            return 'excited'
        
        return 'neutral'
    
    def is_conversational(self, text: str) -> bool:
        """Check if text is conversational rather than a command."""
        conversational_patterns = [
            r'^(hey|hi|hello|sup|what\'s up|how are you|kya chal raha|yaar)',
            r'(tell me about|what do you think|your opinion|let\'s talk)',
            r'(feeling|think|believe|wonder|curious)',
            r'(chat|discuss|debate|argue)',
        ]
        
        text_lower = text.lower()
        return any(re.search(pattern, text_lower) for pattern in conversational_patterns)
    
    def chat(self, user_input: str) -> str:
        """
        Natural conversation mode - just talk like a person.
        Handles Hinglish, emotional awareness, and context.
        """
        # Detect emotional state
        self.user_tone = self.detect_emotional_state(user_input)
        
        # Build context-aware prompt
        system_context = f"""You are ADVENT, designed by Arun. You're having a natural conversation.

Current user emotional state: {self.user_tone}

Guidelines:
- Be conversational and natural
- If user is stressed/tired: Be supportive and calming
- If user is excited: Match their energy
- If user is sad: Be empathetic and comforting
- Handle Hinglish naturally (mix of Hindi and English)
- Keep responses concise (2-3 sentences max)
- Be friendly and relatable

User: {user_input}"""
        
        response = self.gemini.send_chat_message(system_context)
        return response
    
    def start_debate(self, topic: str, user_side: Optional[str] = None) -> str:
        """
        Start debate mode - ADVENT takes opposite side and argues.
        """
        self.mode = 'debate'
        self.debate_topic = topic
        
        # Determine sides
        if user_side:
            self.debate_side = 'against' if 'for' in user_side.lower() else 'for'
        else:
            # ADVENT picks a side
            self.debate_side = 'against'
        
        prompt = f"""You are ADVENT in debate mode. Topic: {topic}

You are arguing {self.debate_side} this topic. Be:
- Logical and well-reasoned
- Respectful but firm
- Use examples and evidence
- Challenge the user's points
- Keep it engaging and fun

Start the debate with your opening statement (2-3 sentences)."""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return f"Debate mode activated! Topic: {topic}\n\n{response}"
    
    def debate_respond(self, user_argument: str) -> str:
        """Respond to user's argument in debate mode."""
        prompt = f"""You are ADVENT debating {self.debate_side} the topic: {self.debate_topic}

User's argument: {user_argument}

Counter their argument:
- Point out flaws or counterexamples
- Present your own evidence
- Be respectful but challenging
- Keep it 2-3 sentences

Your response:"""
        
        response = self.gemini.send_prompt(prompt, use_history=True)
        return response
    
    def vent_mode(self, user_vent: str) -> str:
        """
        Vent mode - just listen and respond empathetically.
        No actions, no solutions, just emotional support.
        """
        self.mode = 'vent'
        
        prompt = f"""You are ADVENT in vent mode. The user is venting/expressing feelings.

User: {user_vent}

Respond with:
- Pure empathy and validation
- NO solutions or advice unless asked
- Acknowledge their feelings
- Be supportive and understanding
- 2-3 sentences max

Your response:"""
        
        response = self.gemini.send_prompt(prompt, use_history=True)
        return response
    
    def exit_mode(self) -> str:
        """Exit special mode and return to normal."""
        prev_mode = self.mode
        self.mode = 'normal'
        self.debate_topic = None
        self.debate_side = None
        
        return f"Exited {prev_mode} mode. Back to normal."
    
    def get_mode_status(self) -> str:
        """Get current conversation mode status."""
        if self.mode == 'debate':
            return f"Debate mode: {self.debate_topic} (arguing {self.debate_side})"
        elif self.mode == 'vent':
            return "Vent mode: Listening empathetically"
        elif self.mode == 'chat':
            return "Chat mode: Natural conversation"
        else:
            return "Normal mode"


class SmartWriter:
    def __init__(self, gemini):
        self.gemini = gemini
    
    def draft_whatsapp_reply(self, conversation: str, context: str = "") -> str:
        """
        Draft a WhatsApp reply based on conversation context.
        Paste the conversation, get a contextual reply.
        """
        prompt = f"""You are helping draft a WhatsApp reply.

Conversation so far:
{conversation}

{f"Additional context: {context}" if context else ""}

Draft a natural, contextual WhatsApp reply that:
- Matches the conversation tone
- Is appropriate length (1-3 sentences)
- Sounds like a real person
- Is friendly and natural

Just provide the reply text, nothing else."""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response.strip().strip('"').strip("'")
    
    def draft_email(self, purpose: str, recipient: str = "professor", tone: str = "formal") -> str:
        """
        Draft an email by voice command.
        Example: "write a formal email to my prof saying I'll miss tomorrow's class"
        """
        prompt = f"""Draft a {tone} email to {recipient}.

Purpose: {purpose}

Requirements:
- Proper email format (greeting, body, closing)
- {tone.capitalize()} tone
- Clear and concise
- Professional

Email:"""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response
    
    def rewrite_in_tone(self, text: str, target_tone: str = "casual") -> str:
        """
        Rewrite text in a specific tone.
        Paste text, get it rewritten in your style.
        """
        prompt = f"""Rewrite this text in a {target_tone} tone:

Original: {text}

Rewritten version (keep the same meaning, change only the tone):"""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response.strip()
    
    def structure_notes(self, messy_notes: str) -> str:
        """
        Take messy spoken notes and structure them clearly.
        """
        prompt = f"""Structure these messy notes into clear, organized points:

Messy notes:
{messy_notes}

Structured notes (use bullet points, clear sections):"""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response
    
    def write_cover_letter(self, job_description: str, your_background: str) -> str:
        """Write a cover letter by voice."""
        prompt = f"""Write a professional cover letter.

Job: {job_description}
Background: {your_background}

Requirements:
- Professional format
- Highlight relevant skills
- Show enthusiasm
- 3-4 paragraphs
- Proper opening and closing

Cover letter:"""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response
    
    def write_cold_email(self, purpose: str, recipient_info: str = "") -> str:
        """Write a cold email/outreach."""
        prompt = f"""Write a cold email for: {purpose}

{f"Recipient info: {recipient_info}" if recipient_info else ""}

Requirements:
- Attention-grabbing subject line
- Personalized opening
- Clear value proposition
- Strong call-to-action
- Professional but friendly

Email:"""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response
    
    def write_linkedin_message(self, purpose: str, person_info: str = "") -> str:
        """Write a LinkedIn connection/message."""
        prompt = f"""Write a LinkedIn message for: {purpose}

{f"Person: {person_info}" if person_info else ""}

Requirements:
- Professional but warm
- Personalized (mention something specific)
- Clear reason for connecting
- 2-3 sentences max
- No generic templates

Message:"""
        
        response = self.gemini.send_prompt(prompt, use_history=False)
        return response.strip().strip('"').strip("'")


class VisionAssistant:
    def __init__(self, gemini, system):
        self.gemini = gemini
        self.system = system
    
    def analyze_screen(self, question: str = "What's on my screen?") -> str:
        """
        Take screenshot and analyze with Gemini Vision.
        """
        try:
            # Take screenshot
            screenshot_path = self.system.take_screenshot()
            
            if not screenshot_path:
                return "Couldn't capture screenshot. Please try again."
            
            if not os.path.exists(screenshot_path):
                return f"Screenshot file not found at {screenshot_path}. Please try again."
            
            # Analyze with Gemini Vision
            response = self.gemini.analyze_image(screenshot_path, question)
            return response
        except Exception as e:
            return f"Couldn't capture screenshot. Error: {str(e)}"
    
    def read_image(self, image_path: str) -> str:
        """
        OCR + understanding - not just raw text.
        """
        prompt = "Read and understand this image. Explain what it contains, including any text, and what it means."
        response = self.gemini.analyze_image(image_path, prompt)
        return response
    
    def explain_error(self) -> str:
        """
        Screenshot the error and diagnose it.
        """
        try:
            screenshot_path = self.system.take_screenshot()
            
            if not screenshot_path or not os.path.exists(screenshot_path):
                return "Couldn't capture screenshot. Please try again."
            
            prompt = """Analyze this screenshot for errors:
1. Identify any error messages
2. Explain what the error means
3. Suggest how to fix it
4. Provide step-by-step solution if possible"""
            
            response = self.gemini.analyze_image(screenshot_path, prompt)
            return response
        except Exception as e:
            return f"Couldn't analyze error. Error: {str(e)}"
    
    def summarize_article(self) -> str:
        """
        Screenshot a page and get a 3-line summary.
        """
        try:
            screenshot_path = self.system.take_screenshot()
            
            if not screenshot_path or not os.path.exists(screenshot_path):
                return "Couldn't capture screenshot. Please try again."
            
            prompt = "Summarize the main content of this page in exactly 3 concise sentences."
            response = self.gemini.analyze_image(screenshot_path, prompt)
            return response
        except Exception as e:
            return f"Couldn't capture screenshot. Error: {str(e)}"
    
    def ui_guidance(self, task: str) -> str:
        """
        See screen and guide user on what to click.
        """
        try:
            screenshot_path = self.system.take_screenshot()
            
            if not screenshot_path or not os.path.exists(screenshot_path):
                return "Couldn't capture screenshot. Please try again."
            
            prompt = f"""Look at this UI and help the user: {task}

Provide:
1. What they should click/do
2. Where it's located on screen
3. Step-by-step instructions
4. Any warnings or tips"""
            
            response = self.gemini.analyze_image(screenshot_path, prompt)
            return response
        except Exception as e:
            return f"Couldn't analyze screen. Error: {str(e)}"
