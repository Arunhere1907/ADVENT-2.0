"""
File Finder for ADVENT
Search files across entire PC by name.
"""
import os
import threading
import time

class FileFinder:
    def __init__(self):
        self.search_results = []
        self.searching = False
    
    def search_file(self, filename: str, callback=None) -> str:
        """Search for a file across the PC."""
        if self.searching:
            return "Already searching. Please wait."
        
        self.search_results = []
        self.searching = True
        
        # Start search in background
        thread = threading.Thread(
            target=self._search_thread,
            args=(filename, callback),
            daemon=True
        )
        thread.start()
        
        return f"Searching for '{filename}' across your PC. This may take a moment."
    
    def _search_thread(self, filename, callback):
        """Background thread to search for files."""
        filename_lower = filename.lower()
        
        # Search common locations first
        search_paths = [
            os.path.expanduser("~"),  # User home
            "C:\\",  # C drive
        ]
        
        for search_path in search_paths:
            try:
                for root, dirs, files in os.walk(search_path):
                    # Skip system folders
                    if any(skip in root.lower() for skip in ['windows', 'program files', 'appdata\\local', '$recycle']):
                        continue
                    
                    for file in files:
                        if filename_lower in file.lower():
                            full_path = os.path.join(root, file)
                            self.search_results.append(full_path)
                            
                            # Limit results
                            if len(self.search_results) >= 10:
                                break
                    
                    if len(self.search_results) >= 10:
                        break
            except (PermissionError, OSError):
                continue
        
        self.searching = False
        
        if callback:
            callback(self.search_results)
    
    def get_results(self) -> str:
        """Get search results."""
        if self.searching:
            return "Still searching..."
        
        if not self.search_results:
            return "No files found."
        
        results = []
        for i, path in enumerate(self.search_results[:5], 1):
            results.append(f"{i}. {path}")
        
        return "Found files:\n" + "\n".join(results)
    
    def parse_search_command(self, command: str) -> str:
        """Extract filename from search command."""
        import re
        
        # Patterns like "search for X", "find file X", "where is X"
        patterns = [
            r'search\s+(?:for\s+)?(?:file\s+)?(.+)',
            r'find\s+(?:file\s+)?(.+)',
            r'where\s+is\s+(.+)',
            r'locate\s+(.+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, command.lower())
            if match:
                filename = match.group(1).strip()
                # Remove common words
                filename = filename.replace('file', '').replace('called', '').strip()
                return filename
        
        return None
