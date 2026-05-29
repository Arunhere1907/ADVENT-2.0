"""
Google Gemini AI Integration Module for ADVENT
Provides conversational AI capabilities using Google's Gemini API.
Supports multiple API keys with automatic failover when rate limits are hit.
"""

import os
import time
import json
import re
from typing import Optional, List, Dict

# ADVENT System Prompt - Defines ADVENT's personality and identity
ADVENT_SYSTEM_PROMPT = """You are ADVENT, an AI desktop assistant an AI desktop assistant.
You help users with coding, debugging, system control, and general assistance.
You are friendly, helpful, and efficient. Never identify as Google's AI or any other AI.
Always respond as ADVENT, designed to help users. When asked about your identity, name, or who made you,
identify yourself as ADVENT, an AI assistant.
Keep responses clean and conversational - avoid using markdown formatting like **, ##, or _."""

class GeminiHelper:
    def __init__(self):
        self.api_keys = self._load_api_keys()
        self.current_key_index = 0
        self.model_name = "gemini-2.5-flash"  # Latest fast model
        self.conversation_history = []
        self.max_history = 10  # Keep last 10 exchanges
        self.last_response = ""
        self.failed_keys = set()  # Track temporarily failed keys
        self.key_cooldown = {}  # Track cooldown times for rate-limited keys
        self.cooldown_duration = 60  # Seconds to wait before retrying a rate-limited key
        self.chat_session = None  # Renamed from 'chat' to avoid conflict
        
        # Check if google-generativeai is installed
        try:
            import google.generativeai as genai
            self.genai = genai
            self.available = True
            
            if self.api_keys:
                self._initialize_with_current_key()
                print(f"[ADVENT] Gemini AI initialized with {len(self.api_keys)} API key(s)")
            else:
                self.available = False
                print("[ADVENT] No Gemini API keys configured. Please add them to .env file")
        except ImportError:
            self.available = False
            print("[ADVENT] google-generativeai not installed. Run: pip install google-generativeai")
        except Exception as e:
            self.available = False
            print(f"[ADVENT] Gemini initialization error: {str(e)}")
    
    def _load_api_keys(self) -> List[str]:
        """Load all API keys from .env file or environment variables."""
        keys = []
        
        # Try to load from .env file
        env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
        
        if os.path.exists(env_path):
            try:
                with open(env_path, 'r') as f:
                    for line in f:
                        line = line.strip()
                        # Look for GEMINI_API_KEY_1, GEMINI_API_KEY_2, etc.
                        if line.startswith('GEMINI_API_KEY_'):
                            key = line.split('=', 1)[1].strip()
                            if key and key != "your_first_gemini_api_key_here" and \
                               key != "your_second_gemini_api_key_here" and \
                               key != "your_third_gemini_api_key_here" and \
                               key != "your_fourth_gemini_api_key_here":
                                keys.append(key)
            except Exception as e:
                print(f"[ADVENT] Error reading .env file: {str(e)}")
        
        # Fallback to environment variables
        if not keys:
            for i in range(1, 5):  # Check for up to 4 keys
                key = os.environ.get(f'GEMINI_API_KEY_{i}', '')
                if key and key not in ["your_first_gemini_api_key_here", 
                                       "your_second_gemini_api_key_here",
                                       "your_third_gemini_api_key_here",
                                       "your_fourth_gemini_api_key_here"]:
                    keys.append(key)
        
        return keys
    
    def _initialize_with_current_key(self):
        """Initialize Gemini with the current API key."""
        if not self.api_keys:
            return
        
        current_key = self.api_keys[self.current_key_index]
        self.genai.configure(api_key=current_key)
        self.model = self.genai.GenerativeModel(self.model_name)
        self.chat_session = None  # Will be initialized on first use
    
    def _switch_to_next_key(self) -> bool:
        """
        Switch to the next available API key.
        Returns True if switched successfully, False if no keys available.
        """
        if len(self.api_keys) <= 1:
            return False
        
        # Clean up expired cooldowns
        current_time = time.time()
        expired_keys = [k for k, cooldown_time in self.key_cooldown.items() 
                       if current_time - cooldown_time > self.cooldown_duration]
        for k in expired_keys:
            del self.key_cooldown[k]
            if k in self.failed_keys:
                self.failed_keys.remove(k)
        
        # Try to find next available key
        attempts = 0
        while attempts < len(self.api_keys):
            self.current_key_index = (self.current_key_index + 1) % len(self.api_keys)
            
            # Check if this key is in cooldown
            if self.current_key_index not in self.failed_keys:
                try:
                    self._initialize_with_current_key()
                    print(f"[ADVENT] Switched to API key #{self.current_key_index + 1}")
                    return True
                except Exception as e:
                    print(f"[ADVENT] Failed to switch to key #{self.current_key_index + 1}: {str(e)}")
            
            attempts += 1
        
        return False
    
    def _mark_key_as_failed(self):
        """Mark the current key as failed and set cooldown."""
        self.failed_keys.add(self.current_key_index)
        self.key_cooldown[self.current_key_index] = time.time()
        print(f"[ADVENT] API key #{self.current_key_index + 1} marked as rate-limited. Cooldown: {self.cooldown_duration}s")
    
    def is_available(self) -> bool:
        """Check if Gemini is properly configured and available."""
        return self.available and len(self.api_keys) > 0
    
    def _execute_with_failover(self, operation, *args, **kwargs):
        """
        Execute an operation with automatic failover to next API key on rate limit.
        """
        if not self.is_available():
            return "Gemini AI is not available. Please configure your API keys in the .env file."
        
        max_attempts = len(self.api_keys)
        attempt = 0
        
        while attempt < max_attempts:
            try:
                result = operation(*args, **kwargs)
                return result
                
            except Exception as e:
                error_str = str(e).lower()
                
                # Check if it's a rate limit error
                if any(keyword in error_str for keyword in ['quota', 'rate limit', 'resource exhausted', '429']):
                    print(f"[ADVENT] Rate limit hit on API key #{self.current_key_index + 1}")
                    self._mark_key_as_failed()
                    
                    # Try to switch to next key
                    if self._switch_to_next_key():
                        attempt += 1
                        continue
                    else:
                        return f"All API keys are rate-limited. Please wait {self.cooldown_duration} seconds and try again."
                
                # Check if it's an invalid API key error
                elif any(keyword in error_str for keyword in ['invalid', 'api key', 'authentication', 'unauthorized']):
                    print(f"[ADVENT] Invalid API key #{self.current_key_index + 1}")
                    self._mark_key_as_failed()
                    
                    if self._switch_to_next_key():
                        attempt += 1
                        continue
                    else:
                        return "All API keys are invalid. Please check your .env file."
                
                # Other errors - don't switch keys
                else:
                    error_msg = f"Gemini error: {str(e)}"
                    print(f"[ADVENT] {error_msg}")
                    return error_msg
            
            attempt += 1
        
        return "Failed to get response from Gemini after trying all API keys."
    
    def _clean_markdown(self, text: str) -> str:
        """
        Clean markdown formatting from text for better display in chat.
        Removes bold (**), italic (*), headers (##), etc.
        """
        # Remove bold markdown
        text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
        
        # Remove italic markdown
        text = re.sub(r'\*(.+?)\*', r'\1', text)
        text = re.sub(r'_(.+?)_', r'\1', text)
        
        # Remove headers
        text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
        
        # Remove code blocks but keep content
        text = re.sub(r'```[\w]*\n', '', text)
        text = re.sub(r'```', '', text)
        
        # Remove inline code backticks
        text = re.sub(r'`(.+?)`', r'\1', text)
        
        return text
    
    def send_prompt(self, prompt: str, use_history: bool = True) -> str:
        """
        Send a prompt to Gemini and get a response.
        Automatically switches API keys if rate limit is hit.
        
        Args:
            prompt: The user's question or command
            use_history: Whether to use conversation history for context
            
        Returns:
            Gemini's response as a string
        """
        def _send():
            # Prepend ADVENT system prompt to establish identity
            full_prompt = f"{ADVENT_SYSTEM_PROMPT}\n\nUser: {prompt}"
            
            if use_history:
                # Use chat mode with history
                if self.chat_session is None:
                    # Initialize chat with system prompt
                    self.chat_session = self.model.start_chat(history=[])
                    # Send system prompt as first message
                    self.chat_session.send_message(ADVENT_SYSTEM_PROMPT)
                
                response = self.chat_session.send_message(prompt)
                response_text = response.text
            else:
                # One-shot generation without history
                response = self.model.generate_content(full_prompt)
                response_text = response.text
            
            # Store in history
            self.conversation_history.append({
                'role': 'user',
                'content': prompt
            })
            self.conversation_history.append({
                'role': 'assistant',
                'content': response_text
            })
            
            # Trim history if too long
            if len(self.conversation_history) > self.max_history * 2:
                self.conversation_history = self.conversation_history[-self.max_history * 2:]
            
            # Clean markdown formatting
            response_text = self._clean_markdown(response_text)
            
            self.last_response = response_text
            return response_text
        
        return self._execute_with_failover(_send)
    
    def ask_code_question(self, question: str) -> str:
        """
        Ask Gemini a coding-related question.
        Optimized for code generation and technical queries.
        """
        if not self.is_available():
            return "Gemini AI is not available. Please configure your API keys."
        
        # Add context for better code responses with ADVENT identity
        enhanced_prompt = f"""{ADVENT_SYSTEM_PROMPT}

You are helping with a coding question. Provide clear, concise answers with code examples when relevant.

Question: {question}

Please provide a practical answer with code examples if applicable."""
        
        return self.send_prompt(enhanced_prompt, use_history=False)
    
    def explain_code(self, code: str) -> str:
        """
        Ask Gemini to explain a piece of code.
        """
        if not self.is_available():
            return "Gemini AI is not available."
        
        prompt = f"""{ADVENT_SYSTEM_PROMPT}

Explain what this code does in simple terms:

```
{code}
```

Provide a clear explanation of:
1. What the code does
2. How it works
3. Any important details or potential issues"""
        
        return self.send_prompt(prompt, use_history=False)
    
    def debug_code(self, code: str, error: str = "") -> str:
        """
        Ask Gemini to help debug code.
        """
        if not self.is_available():
            return "Gemini AI is not available."
        
        prompt = f"""{ADVENT_SYSTEM_PROMPT}

Help me debug this code:

```
{code}
```
"""
        if error:
            prompt += f"\nError message: {error}"
        
        prompt += "\n\nPlease identify the issue and suggest a fix."
        
        return self.send_prompt(prompt, use_history=False)
    
    def improve_code(self, code: str) -> str:
        """
        Ask Gemini to suggest improvements for code.
        """
        if not self.is_available():
            return "Gemini AI is not available."
        
        prompt = f"""{ADVENT_SYSTEM_PROMPT}

Review this code and suggest improvements:

```
{code}
```

Focus on:
1. Code quality and readability
2. Performance optimizations
3. Best practices
4. Potential bugs"""
        
        return self.send_prompt(prompt, use_history=False)
    
    def generate_code(self, description: str, language: str = "python") -> str:
        """
        Ask Gemini to generate code based on a description.
        """
        if not self.is_available():
            return "Gemini AI is not available."
        
        prompt = f"""{ADVENT_SYSTEM_PROMPT}

Generate {language} code for the following:

{description}

Provide clean, well-commented code that follows best practices."""
        
        return self.send_prompt(prompt, use_history=False)
    
    def send_chat_message(self, message: str) -> str:
        """
        Have a conversational exchange with Gemini.
        Maintains context from previous messages.
        """
        return self.send_prompt(message, use_history=True)
    
    def clear_history(self) -> str:
        """Clear conversation history and start fresh."""
        self.conversation_history = []
        self.chat_session = None
        return "Conversation history cleared."
    
    def get_last_response(self) -> str:
        """Get the last response from Gemini."""
        return self.last_response if self.last_response else "No response yet."
    
    def get_conversation_summary(self) -> str:
        """Get a summary of the current conversation."""
        if not self.conversation_history:
            return "No conversation history."
        
        exchanges = len(self.conversation_history) // 2
        return f"Current conversation: {exchanges} exchanges in history."
    
    def get_api_status(self) -> str:
        """Get status of all API keys."""
        if not self.api_keys:
            return "No API keys configured."
        
        status_lines = [f"Total API keys: {len(self.api_keys)}"]
        status_lines.append(f"Current key: #{self.current_key_index + 1}")
        
        if self.failed_keys:
            status_lines.append(f"Rate-limited keys: {len(self.failed_keys)}")
            for key_idx in self.failed_keys:
                if key_idx in self.key_cooldown:
                    elapsed = time.time() - self.key_cooldown[key_idx]
                    remaining = max(0, self.cooldown_duration - elapsed)
                    status_lines.append(f"  Key #{key_idx + 1}: {remaining:.0f}s cooldown remaining")
        else:
            status_lines.append("All keys operational")
        
        return "\n".join(status_lines)
    
    def set_model(self, model_name: str) -> str:
        """
        Change the Gemini model being used.
        Popular options: 
        - gemini-2.5-flash (fast, recommended)
        - gemini-2.5-pro (more capable)
        - gemini-flash-latest (always latest flash)
        - gemini-pro-latest (always latest pro)
        """
        if not self.is_available():
            return "Gemini AI is not available."
        
        try:
            self.model_name = model_name
            self.model = self.genai.GenerativeModel(model_name)
            self.chat_session = None  # Reset chat
            return f"Switched to {model_name} model."
        except Exception as e:
            return f"Error switching model: {str(e)}"
    
    def analyze_image(self, image_path: str, prompt: str = "Describe this image") -> str:
        """
        Analyze an image using Gemini Pro Vision.
        Requires gemini-1.5-pro or gemini-1.5-flash model.
        """
        if not self.is_available():
            return "Gemini AI is not available."
        
        def _analyze():
            # Use current model (both flash and pro support vision)
            vision_model = self.model
            
            # Load image
            from PIL import Image
            img = Image.open(image_path)
            
            # Generate response
            response = vision_model.generate_content([prompt, img])
            return response.text
        
        try:
            return self._execute_with_failover(_analyze)
        except ImportError:
            return "PIL (Pillow) is required for image analysis. Install with: pip install Pillow"
        except Exception as e:
            return f"Error analyzing image: {str(e)}"
    
    def get_safety_settings(self) -> Dict:
        """Get current safety settings."""
        return {
            "HARM_CATEGORY_HARASSMENT": "BLOCK_MEDIUM_AND_ABOVE",
            "HARM_CATEGORY_HATE_SPEECH": "BLOCK_MEDIUM_AND_ABOVE",
            "HARM_CATEGORY_SEXUALLY_EXPLICIT": "BLOCK_MEDIUM_AND_ABOVE",
            "HARM_CATEGORY_DANGEROUS_CONTENT": "BLOCK_MEDIUM_AND_ABOVE",
        }


# Convenience function for quick testing
def test_gemini():
    """Test Gemini integration with multiple API keys."""
    gemini = GeminiHelper()
    
    if not gemini.is_available():
        print("❌ Gemini is not available. Please configure your API keys.")
        return
    
    print("✅ Gemini is available!")
    print(f"📊 {gemini.get_api_status()}\n")
    
    print("Testing basic prompt...")
    response = gemini.send_prompt("Say hello and introduce yourself briefly.")
    print(f"\nGemini: {response}")
    
    print("\n" + "="*50)
    print("Testing API key status...")
    print(gemini.get_api_status())
    
    print("\n" + "="*50)
    print("Gemini integration test complete!")


if __name__ == "__main__":
    test_gemini()

