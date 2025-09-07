import subprocess
import threading
import time
import os
from collections import deque
from pathlib import Path

class WindowsGameRecorder:
    def __init__(self, buffer_seconds=90, segment_seconds=5):
        self.buffer_seconds = buffer_seconds
        self.segment_seconds = segment_seconds
        self.segments = deque(maxlen=buffer_seconds // segment_seconds)
        self.recording = False
        self.saving = False  # Flag to prevent conflicts
        
        # Create directories
        self.temp_dir = Path("temp_segments")
        self.clips_dir = Path("saved_clips")
        self.temp_dir.mkdir(exist_ok=True)
        self.clips_dir.mkdir(exist_ok=True)
        
        self.recording_thread = None
        self.lock = threading.Lock()  # Thread safety
        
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
            self.recording_thread.join(timeout=3)
            
        # Cleanup temp files
        with self.lock:
            for segment in list(self.segments):
                if Path(segment).exists():
                    try:
                        Path(segment).unlink()
                    except:
                        pass
            self.segments.clear()
        
    def _record_loop(self):
        """Main recording loop - creates 5-second segments"""
        while self.recording:
            # Skip recording if currently saving
            if self.saving:
                time.sleep(0.5)
                continue
                
            timestamp = int(time.time())
            segment_file = self.temp_dir / f"segment_{timestamp}.mp4"
            
            # Working FFmpeg command for Windows screen capture
            cmd = [
                'ffmpeg', '-y', '-loglevel', 'error',
                '-f', 'gdigrab', '-i', 'desktop',
                '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p',
                '-t', str(self.segment_seconds),
                str(segment_file)
            ]
            
            try:
                result = subprocess.run(cmd, capture_output=True, timeout=self.segment_seconds + 2)
                if result.returncode == 0 and segment_file.exists() and segment_file.stat().st_size > 1000:
                    with self.lock:
                        self.segments.append(str(segment_file))
                        print(f"Recorded segment: {segment_file.name}")
                        
                        # Remove old segments beyond buffer
                        while len(self.segments) > self.buffer_seconds // self.segment_seconds:
                            old_file = self.segments.popleft()
                            if Path(old_file).exists():
                                try:
                                    Path(old_file).unlink()
                                except:
                                    pass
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
        if self.saving:
            return None, "Already saving a clip, please wait"
            
        with self.lock:
            if not self.segments:
                return None, "No recorded data to save"
            
            # Copy segments list to avoid modification during save
            segments_to_save = list(self.segments)
        
        self.saving = True
        
        try:
            timestamp = int(time.time())
            output_file = self.clips_dir / f"clip_{timestamp}.mp4"
            
            # Create file list for FFmpeg concat
            filelist_path = self.temp_dir / "filelist.txt"
            with open(filelist_path, 'w') as f:
                for segment in segments_to_save:
                    if Path(segment).exists():
                        f.write(f"file '{Path(segment).absolute()}'\n")
            
            # Concatenate segments
            cmd = [
                'ffmpeg', '-y', '-loglevel', 'error',
                '-f', 'concat', '-safe', '0',
                '-i', str(filelist_path),
                '-c', 'copy',
                str(output_file)
            ]
            
            result = subprocess.run(cmd, capture_output=True, timeout=30)
            if result.returncode == 0 and output_file.exists():
                return str(output_file), "Clip saved successfully"
            else:
                return None, f"Save failed: {result.stderr.decode()}"
                
        except Exception as e:
            return None, f"Save error: {e}"
        finally:
            self.saving = False
            
    def get_buffer_info(self):
        """Get current buffer status"""
        with self.lock:
            return {
                'segments': len(self.segments),
                'seconds': len(self.segments) * self.segment_seconds,
                'recording': self.recording,
                'saving': self.saving
            }
        
    def get_saved_clips(self):
        """Get list of saved clips"""
        if not self.clips_dir.exists():
            return []
        clips = [f.name for f in self.clips_dir.glob("*.mp4")]
        return sorted(clips, reverse=True)  # Newest first
