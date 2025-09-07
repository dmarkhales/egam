import subprocess
import threading
import time
import os
import re
from collections import deque
from pathlib import Path

class WindowsGameRecorder:
    def __init__(self, buffer_seconds=90, segment_seconds=5):
        self.buffer_seconds = buffer_seconds
        self.segment_seconds = segment_seconds
        self.segments = deque(maxlen=buffer_seconds // segment_seconds)
        self.recording = False
        
        # Create directories
        self.temp_dir = Path("temp_segments")
        self.clips_dir = Path("saved_clips")
        self.temp_dir.mkdir(exist_ok=True)
        self.clips_dir.mkdir(exist_ok=True)
        
        self.recording_thread = None
        self.audio_device = self._detect_audio_device()
        
    def _detect_audio_device(self):
        """Detect available Windows audio devices"""
        try:
            # List DirectShow audio devices
            cmd = ['ffmpeg', '-list_devices', 'true', '-f', 'dshow', '-i', 'dummy']
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            
            # Parse audio devices from stderr
            audio_devices = []
            lines = result.stderr.split('\n')
            
            for line in lines:
                if '"' in line and 'audio' in line.lower():
                    # Extract device name between quotes
                    match = re.search(r'"([^"]*)"', line)
                    if match:
                        device_name = match.group(1)
                        audio_devices.append(device_name)
            
            # Prefer common audio devices
            preferred_devices = [
                'Stereo Mix', 'What U Hear', 'Wave Out Mix', 
                'Speakers', 'Headphones', 'Default'
            ]
            
            for preferred in preferred_devices:
                for device in audio_devices:
                    if preferred.lower() in device.lower():
                        print(f"Using audio device: {device}")
                        return device
            
            # Use first available audio device
            if audio_devices:
                print(f"Using first available audio device: {audio_devices[0]}")
                return audio_devices[0]
                
        except Exception as e:
            print(f"Audio device detection failed: {e}")
        
        return None
        
    def start_recording(self):
        """Start continuous recording to circular buffer"""
        if self.recording:
            return False
            
        self.recording = True
        self.recording_thread = threading.Thread(target=self._record_loop)
        self.recording_thread.daemon = True
        self.recording_thread.start()
        return True
        
    def stop_recording(self):
        """Stop recording and cleanup temp files"""
        self.recording = False
        if self.recording_thread:
            self.recording_thread.join(timeout=2)
            
        # Cleanup temp files
        for segment in list(self.segments):
            if Path(segment).exists():
                Path(segment).unlink()
        self.segments.clear()
        
    def _record_loop(self):
        """Main recording loop - creates 5-second segments"""
        while self.recording:
            timestamp = int(time.time())
            segment_file = self.temp_dir / f"segment_{timestamp}.mp4"
            
            # Build FFmpeg command
            cmd = [
                'ffmpeg', '-y', '-loglevel', 'error',
                '-f', 'gdigrab', '-i', 'desktop'
            ]
            
            # Add audio if device detected
            if self.audio_device:
                cmd.extend(['-f', 'dshow', '-i', f'audio={self.audio_device}'])
                cmd.extend(['-c:a', 'aac', '-ac', '2'])
            else:
                print("Recording video only (no audio device found)")
            
            # Add video encoding and output
            cmd.extend([
                '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '23',
                '-t', str(self.segment_seconds),
                str(segment_file)
            ])
            
            try:
                result = subprocess.run(cmd, capture_output=True, timeout=self.segment_seconds + 2)
                if result.returncode == 0 and segment_file.exists():
                    self.segments.append(str(segment_file))
                    
                    # Remove old segments beyond buffer
                    while len(self.segments) > self.buffer_seconds // self.segment_seconds:
                        old_file = self.segments.popleft()
                        if Path(old_file).exists():
                            Path(old_file).unlink()
                else:
                    error_msg = result.stderr.decode() if result.stderr else "Unknown error"
                    print(f"FFmpeg error: {error_msg}")
                    
            except subprocess.TimeoutExpired:
                print("Recording segment timeout")
            except Exception as e:
                print(f"Recording error: {e}")
                time.sleep(1)
                
    def save_clip(self):
        """Save current buffer as a clip"""
        if not self.segments:
            return None, "No recorded data to save"
            
        timestamp = int(time.time())
        output_file = self.clips_dir / f"clip_{timestamp}.mp4"
        
        # Create file list for FFmpeg concat
        filelist_path = self.temp_dir / "filelist.txt"
        with open(filelist_path, 'w') as f:
            for segment in self.segments:
                f.write(f"file '{Path(segment).absolute()}'\n")
        
        # Concatenate segments
        cmd = [
            'ffmpeg', '-y', '-loglevel', 'error',
            '-f', 'concat', '-safe', '0',
            '-i', str(filelist_path),
            '-c', 'copy',
            str(output_file)
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, timeout=30)
            if result.returncode == 0 and output_file.exists():
                return str(output_file), "Clip saved successfully"
            else:
                return None, f"Save failed: {result.stderr.decode()}"
        except Exception as e:
            return None, f"Save error: {e}"
            
    def get_buffer_info(self):
        """Get current buffer status"""
        return {
            'segments': len(self.segments),
            'seconds': len(self.segments) * self.segment_seconds,
            'recording': self.recording
        }
        
    def get_saved_clips(self):
        """Get list of saved clips"""
        if not self.clips_dir.exists():
            return []
        clips = [f.name for f in self.clips_dir.glob("*.mp4")]
        return sorted(clips, reverse=True)  # Newest first
