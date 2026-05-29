"""
Advanced Command Parser for ADVENT
Handles complex, multi-step commands and extracts structured information.
"""
import re
from typing import List, Dict, Any, Optional

class CommandParser:
    """Parses complex commands into structured actions."""
    
    def __init__(self):
        self.action_keywords = {
            'open': ['open', 'launch', 'start', 'run'],
            'search': ['search', 'find', 'look for', 'look up'],
            'text': ['text', 'message', 'send', 'tell', 'whatsapp'],
            'type': ['type', 'write', 'input'],
            'play': ['play'],
            'save': ['save', 'remember', 'store', 'add'],
        }
        
    def parse_multi_step(self, command: str) -> List[Dict[str, Any]]:
        """
        Parse commands with multiple steps.
        Example: "open whatsapp, search deepika, and text her hiii baby"
        Returns: [
            {'action': 'open', 'target': 'whatsapp'},
            {'action': 'search', 'query': 'deepika'},
            {'action': 'text', 'contact': 'her', 'message': 'hiii baby'}
        ]
        """
        # Split by common separators
        steps = re.split(r',\s*(?:and\s+)?|(?:\s+and\s+)', command.lower())
        
        parsed_steps = []
        context = {}  # Carry context between steps
        
        for step in steps:
            step = step.strip()
            if not step:
                continue
                
            parsed = self._parse_single_step(step, context)
            if parsed:
                parsed_steps.append(parsed)
                # Update context for next step
                if parsed['action'] == 'open':
                    context['app'] = parsed.get('target')
                elif parsed['action'] == 'search':
                    context['search_query'] = parsed.get('query')
                    
        return parsed_steps
    
    def _parse_single_step(self, step: str, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Parse a single step of a command."""
        step = step.strip()
        
        # Detect action type
        action = None
        for action_type, keywords in self.action_keywords.items():
            if any(step.startswith(kw) for kw in keywords):
                action = action_type
                break
        
        if not action:
            # Try to infer from context
            if context.get('app') == 'whatsapp' and any(word in step for word in ['her', 'him', 'them']):
                action = 'text'
            elif 'search' in context and 'play' in step:
                action = 'play'
        
        if not action:
            return None
        
        # Parse based on action type
        if action == 'open':
            return self._parse_open(step)
        elif action == 'search':
            return self._parse_search(step, context)
        elif action == 'text':
            return self._parse_text(step, context)
        elif action == 'type':
            return self._parse_type(step)
        elif action == 'play':
            return self._parse_play(step, context)
        elif action == 'save':
            return self._parse_save(step)
            
        return None
    
    def _parse_open(self, step: str) -> Dict[str, Any]:
        """Parse 'open X' command."""
        for kw in self.action_keywords['open']:
            if step.startswith(kw):
                target = step[len(kw):].strip()
                return {'action': 'open', 'target': target}
        return {'action': 'open', 'target': step}
    
    def _parse_search(self, step: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Parse 'search X' command."""
        for kw in self.action_keywords['search']:
            if step.startswith(kw):
                query = step[len(kw):].strip()
                # Remove 'for' if present
                query = re.sub(r'^for\s+', '', query)
                return {
                    'action': 'search',
                    'query': query,
                    'platform': context.get('app', 'youtube')
                }
        return {'action': 'search', 'query': step, 'platform': context.get('app', 'youtube')}
    
    def _parse_text(self, step: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Parse 'text X Y' command."""
        # Handle pronouns
        if step.startswith(('her', 'him', 'them')):
            contact = context.get('search_query', 'unknown')
            message = step.split(maxsplit=1)[1] if ' ' in step else ''
            return {'action': 'text', 'contact': contact, 'message': message}
        
        for kw in self.action_keywords['text']:
            if step.startswith(kw):
                rest = step[len(kw):].strip()
                parts = rest.split(maxsplit=1)
                contact = parts[0] if parts else ''
                message = parts[1] if len(parts) > 1 else ''
                return {'action': 'text', 'contact': contact, 'message': message}
        
        # Default: first word is contact, rest is message
        parts = step.split(maxsplit=1)
        return {
            'action': 'text',
            'contact': parts[0] if parts else '',
            'message': parts[1] if len(parts) > 1 else ''
        }
    
    def _parse_type(self, step: str) -> Dict[str, Any]:
        """Parse 'type X' command."""
        for kw in self.action_keywords['type']:
            if step.startswith(kw):
                text = step[len(kw):].strip()
                return {'action': 'type', 'text': text}
        return {'action': 'type', 'text': step}
    
    def _parse_play(self, step: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Parse 'play X' command."""
        query = context.get('search_query', '')
        if 'play' in step:
            rest = step.split('play', 1)[1].strip() if 'play' in step else ''
            if rest:
                query = rest
        return {
            'action': 'play',
            'query': query,
            'platform': context.get('app', 'youtube')
        }
    
    def _parse_save(self, step: str) -> Dict[str, Any]:
        """Parse 'save X' command."""
        for kw in self.action_keywords['save']:
            if step.startswith(kw):
                rest = step[len(kw):].strip()
                return {'action': 'save', 'data': rest}
        return {'action': 'save', 'data': step}
    
    def is_multi_step(self, command: str) -> bool:
        """Check if command has multiple steps."""
        # Look for separators
        return bool(re.search(r',\s*(?:and\s+)?|(?:\s+and\s+then)', command.lower()))
    
    def extract_entities(self, command: str) -> Dict[str, Any]:
        """Extract named entities from command."""
        entities = {
            'contacts': [],
            'apps': [],
            'numbers': [],
            'locations': []
        }
        
        # Extract phone numbers
        phone_pattern = r'[\+]?[\d\s\-]{10,}'
        entities['numbers'] = re.findall(phone_pattern, command)
        
        # Extract common app names
        apps = ['whatsapp', 'spotify', 'youtube', 'chrome', 'discord', 'telegram']
        for app in apps:
            if app in command.lower():
                entities['apps'].append(app)
        
        return entities
