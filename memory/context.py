"""
Context Manager for ADVENT
Handles multi-step conversations, learning sessions, and entity memory.
"""
import time
from typing import Optional, Dict, Any

class ConversationContext:
    """Manages ongoing conversation state and learning sessions."""
    
    def __init__(self):
        self.active_flow = None  # 'save_contact', 'learn_location', 'multi_step_command', etc.
        self.flow_data = {}      # Data collected during the flow
        self.flow_started = None # Timestamp when flow started
        self.timeout = 60        # Flow timeout in seconds
        self.last_command = None
        self.last_intent = None
        self.conversation_history = []  # Store recent conversation for context
        self.max_history = 5     # Keep last 5 exchanges
        self.last_search_query = None  # Remember last search
        self.last_opened_app = None    # Remember last opened app
        self.last_contact = None       # Remember last mentioned contact
        
    def start_flow(self, flow_type: str, initial_data: Dict[str, Any] = None):
        """Start a new conversation flow."""
        self.active_flow = flow_type
        self.flow_data = initial_data or {}
        self.flow_started = time.time()
        print(f"[CONTEXT] Started flow: {flow_type}")
        
    def update_flow(self, key: str, value: Any):
        """Update data in the current flow."""
        if self.active_flow:
            self.flow_data[key] = value
            
    def get_flow_data(self, key: str, default=None):
        """Get data from current flow."""
        return self.flow_data.get(key, default)
    
    def is_flow_active(self, flow_type: str = None) -> bool:
        """Check if a flow is active (optionally check specific type)."""
        if not self.active_flow:
            return False
        if self.flow_started and (time.time() - self.flow_started) > self.timeout:
            self.clear_flow()
            return False
        if flow_type:
            return self.active_flow == flow_type
        return True
    
    def clear_flow(self):
        """Clear the current flow."""
        if self.active_flow:
            print(f"[CONTEXT] Cleared flow: {self.active_flow}")
        self.active_flow = None
        self.flow_data = {}
        self.flow_started = None
        
    def set_last_command(self, command: str, intent: str):
        """Remember the last command for correction."""
        self.last_command = command
        self.last_intent = intent
        
        # Add to conversation history
        self.conversation_history.append({
            'command': command,
            'intent': intent,
            'timestamp': time.time()
        })
        
        # Keep only recent history
        if len(self.conversation_history) > self.max_history:
            self.conversation_history.pop(0)
    
    def update_context_from_command(self, command: str, intent: str):
        """Extract and remember contextual information from commands."""
        command_lower = command.lower()
        
        # Remember search queries
        if intent == 'search_and_play' or 'search' in command_lower:
            # Extract what was searched
            for word in ['search', 'play', 'find', 'look for']:
                if word in command_lower:
                    parts = command_lower.split(word, 1)
                    if len(parts) > 1:
                        query = parts[1].strip()
                        # Remove platform names
                        for platform in ['on youtube', 'on spotify', 'youtube', 'spotify']:
                            query = query.replace(platform, '').strip()
                        if query:
                            self.last_search_query = query
                            break
        
        # Remember opened apps
        if intent == 'open_app' or 'open' in command_lower:
            for word in ['open', 'launch', 'start']:
                if word in command_lower:
                    app = command_lower.split(word, 1)[1].strip()
                    if app:
                        self.last_opened_app = app
                        break
        
        # Remember contacts
        if intent == 'send_message' or any(word in command_lower for word in ['text', 'message', 'whatsapp']):
            words = command_lower.split()
            for i, word in enumerate(words):
                if word in ['text', 'message', 'whatsapp', 'tell', 'send']:
                    if i + 1 < len(words):
                        self.last_contact = words[i + 1]
                        break
    
    def resolve_pronoun(self, text: str) -> str:
        """Replace pronouns with actual references from context."""
        text_lower = text.lower()
        
        # Handle "it" referring to last search
        if text_lower in ['it', 'that', 'this'] and self.last_search_query:
            return self.last_search_query
        
        if 'it' in text_lower and self.last_search_query:
            text = text.replace('it', self.last_search_query)
            text = text.replace('It', self.last_search_query)
        
        # Handle "play it" or "play that"
        if any(phrase in text_lower for phrase in ['play it', 'play that', 'play this']) and self.last_search_query:
            return f"play {self.last_search_query}"
        
        return text


class EntityMemory:
    """Remembers learned entities like folder locations, file paths, etc."""
    
    def __init__(self, db_memory):
        self.db = db_memory
        
    def save_folder_location(self, folder_name: str, path: str):
        """Save a folder location."""
        self.db.save(f"folder_{folder_name.lower()}", path)
        
    def get_folder_location(self, folder_name: str) -> Optional[str]:
        """Get a saved folder location."""
        return self.db.get(f"folder_{folder_name.lower()}")
    
    def save_file_location(self, file_name: str, path: str):
        """Save a file location."""
        self.db.save(f"file_{file_name.lower()}", path)
        
    def get_file_location(self, file_name: str) -> Optional[str]:
        """Get a saved file location."""
        return self.db.get(f"file_{file_name.lower()}")
    
    def save_app_location(self, app_name: str, path: str):
        """Save an app executable location."""
        self.db.save(f"app_{app_name.lower()}", path)
        
    def get_app_location(self, app_name: str) -> Optional[str]:
        """Get a saved app location."""
        return self.db.get(f"app_{app_name.lower()}")
    
    def save_custom_command(self, trigger: str, action: str, params: Dict[str, str] = None):
        """Save a custom command mapping."""
        import json
        data = {"action": action, "params": params or {}}
        self.db.save(f"custom_cmd_{trigger.lower()}", json.dumps(data))
        
    def get_custom_command(self, trigger: str) -> Optional[Dict[str, Any]]:
        """Get a custom command mapping."""
        import json
        data = self.db.get(f"custom_cmd_{trigger.lower()}")
        return json.loads(data) if data else None
    
    def list_all_entities(self) -> Dict[str, str]:
        """List all learned entities."""
        prefs = self.db.all_preferences()
        entities = {}
        for key, value in prefs.items():
            if key.startswith(('folder_', 'file_', 'app_', 'custom_cmd_')):
                entities[key] = value
        return entities
