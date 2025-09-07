import subprocess
import re
import json
from pathlib import Path

class WindowsDeviceDetector:
    def __init__(self):
        self.audio_inputs = []
        self.audio_outputs = []
        self.video_sources = []
        self.settings_file = Path("device_settings.json")
        
    def detect_all_devices(self):
        """Detect all available audio and video devices"""
        self.detect_audio_devices()
        self.detect_video_sources()
        return {
            'audio_inputs': self.audio_inputs,
            'audio_outputs': self.audio_outputs,
            'video_sources': self.video_sources
        }
    
    def detect_audio_devices(self):
        """Detect Windows audio devices using FFmpeg"""
        try:
            cmd = ['ffmpeg', '-list_devices', 'true', '-f', 'dshow', '-i', 'dummy']
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            
            lines = result.stderr.split('\n')
            current_section = None
            
            for line in lines:
                line = line.strip()
                
                # Identify sections
                if 'DirectShow video devices' in line:
                    current_section = 'video'
                elif 'DirectShow audio devices' in line:
                    current_section = 'audio'
                
                # Extract device names
                if current_section and '"' in line and '] "' in line:
                    match = re.search(r'\] "([^"]*)"', line)
                    if match:
                        device_name = match.group(1)
                        
                        if current_section == 'audio':
                            # Categorize audio devices
                            if any(keyword in device_name.lower() for keyword in 
                                   ['microphone', 'mic', 'input', 'capture']):
                                self.audio_inputs.append(device_name)
                            elif any(keyword in device_name.lower() for keyword in 
                                     ['speakers', 'headphones', 'output', 'stereo mix', 'what u hear']):
                                self.audio_outputs.append(device_name)
                            else:
                                # Add to both if unclear
                                self.audio_inputs.append(device_name)
                                self.audio_outputs.append(device_name)
                                
        except Exception as e:
            print(f"Audio device detection failed: {e}")
            # Add fallback options
            self.audio_inputs = ["Default Microphone", "No Audio"]
            self.audio_outputs = ["Default Speakers", "Stereo Mix", "No Audio"]
    
    def detect_video_sources(self):
        """Detect available video sources (monitors)"""
        try:
            # Use FFmpeg to detect video sources
            cmd = ['ffmpeg', '-list_devices', 'true', '-f', 'gdigrab', '-i', 'dummy']
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            
            # Default video sources
            self.video_sources = [
                "Desktop (Primary Monitor)",
                "Desktop (All Monitors)"
            ]
            
            # Try to detect multiple monitors
            try:
                import tkinter as tk
                root = tk.Tk()
                root.withdraw()  # Hide the window
                
                screen_width = root.winfo_screenwidth()
                screen_height = root.winfo_screenheight()
                
                self.video_sources.append(f"Desktop ({screen_width}x{screen_height})")
                root.destroy()
                
            except:
                pass
                
        except Exception as e:
            print(f"Video source detection failed: {e}")
            self.video_sources = ["Desktop (Primary Monitor)"]
    
    def save_settings(self, audio_input, audio_output, video_source):
        """Save user device selections"""
        settings = {
            'audio_input': audio_input,
            'audio_output': audio_output,
            'video_source': video_source
        }
        
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(settings, f, indent=2)
            return True
        except Exception as e:
            print(f"Failed to save settings: {e}")
            return False
    
    def load_settings(self):
        """Load saved device selections"""
        try:
            if self.settings_file.exists():
                with open(self.settings_file, 'r') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Failed to load settings: {e}")
        
        # Return defaults
        return {
            'audio_input': 'No Audio',
            'audio_output': 'No Audio', 
            'video_source': 'Desktop (Primary Monitor)'
        }
    
    def test_audio_device(self, device_name, device_type='input'):
        """Test if an audio device works"""
        try:
            cmd = [
                'ffmpeg', '-y', '-loglevel', 'error',
                '-f', 'dshow', '-i', f'audio={device_name}',
                '-t', '1', '-f', 'null', '-'
            ]
            
            result = subprocess.run(cmd, capture_output=True, timeout=5)
            return result.returncode == 0
            
        except Exception as e:
            print(f"Audio test failed: {e}")
            return False
    
    def test_video_source(self, source_name):
        """Test if video source works"""
        try:
            cmd = [
                'ffmpeg', '-y', '-loglevel', 'error',
                '-f', 'gdigrab', '-i', 'desktop',
                '-t', '1', '-f', 'null', '-'
            ]
            
            result = subprocess.run(cmd, capture_output=True, timeout=5)
            return result.returncode == 0
            
        except Exception as e:
            print(f"Video test failed: {e}")
            return False
    
    def get_ffmpeg_audio_input(self, device_name):
        """Convert device name to FFmpeg audio input format"""
        if device_name == "No Audio":
            return None
        return f'audio={device_name}'
    
    def get_ffmpeg_video_input(self, source_name):
        """Convert source name to FFmpeg video input format"""
        if "All Monitors" in source_name:
            return "desktop"
        else:
            return "desktop"  # Default to primary desktop
