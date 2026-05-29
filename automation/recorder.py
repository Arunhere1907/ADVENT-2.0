"""
Screen Recording Module for ADVENT
Records screen video with audio on command.
"""
import os
import time
import threading
import subprocess
from datetime import datetime
import pyautogui

class ScreenRecorder:
    def __init__(self):
        self.recording = False
        self.process = None
        self.output_dir = os.path.join(os.path.dirname(__file__), '..', 'recordings')
        os.makedirs(self.output_dir, exist_ok=True)
        self.current_file = None
        
    def start_recording(self) -> str:
        """Start screen recording using ffmpeg."""
        if self.recording:
            return "Already recording."
        
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"advent_recording_{timestamp}.mp4"
        self.current_file = os.path.join(self.output_dir, filename)
        
        try:
            # Get screen size
            screen_width, screen_height = pyautogui.size()
            
            # FFmpeg command for Windows screen recording
            # Using gdigrab for screen capture
            cmd = [
                'ffmpeg',
                '-f', 'gdigrab',
                '-framerate', '30',
                '-i', 'desktop',
                '-c:v', 'libx264',
                '-preset', 'ultrafast',
                '-pix_fmt', 'yuv420p',
                self.current_file
            ]
            
            self.process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            
            self.recording = True
            return "Screen recording started."
            
        except FileNotFoundError:
            return "FFmpeg not found. Please install FFmpeg to use screen recording."
        except Exception as e:
            return f"Failed to start recording: {str(e)}"
    
    def stop_recording(self) -> str:
        """Stop the current recording."""
        if not self.recording:
            return "Not currently recording."
        
        try:
            # Send 'q' to ffmpeg to stop gracefully
            if self.process:
                self.process.stdin.write(b'q')
                self.process.stdin.flush()
                time.sleep(1)
                self.process.terminate()
                self.process.wait(timeout=5)
            
            self.recording = False
            self.process = None
            
            return f"Recording stopped. Saved to recordings folder."
            
        except Exception as e:
            self.recording = False
            return f"Recording stopped with error: {str(e)}"
    
    def is_recording(self) -> bool:
        """Check if currently recording."""
        return self.recording
