import subprocess
import threading
import time
from pathlib import Path
from collections import deque
import json
import os

class WindowsGameRecorder:
    def __init__(self, buffer_seconds=90):
        # Continuous cyclical recording system
        self.buffer_seconds = buffer_seconds  # 90-second cyclical buffer
        self.current_file = None  # Current recording file path
        self.previous_file = None  # Previous completed file path
        self.recording_start_time = 0  # When current recording started
        self.current_process = None  # Current FFmpeg process
        
        self.recording = False
        self.saving = False
        self.save_requested = False  # New flag for save requests
        self.lock = threading.Lock()
        
        # Get FFmpeg path
        self.ffmpeg_path = self._find_ffmpeg()
        if not self.ffmpeg_path:
            raise RuntimeError("FFmpeg not found")
        
        # Setup directories
        self.base_dir = Path.cwd()
        self.temp_dir = self.base_dir / "temp_segments"
        self.clips_dir = self.base_dir / "saved_clips"
        self.temp_dir.mkdir(exist_ok=True)
        self.clips_dir.mkdir(exist_ok=True)
        
        # Auto-detect optimal encoding settings
        self.encoding_settings = self._detect_optimal_encoding()
        print(f"Auto-detected encoding: {self.encoding_settings['name']}")
        
        # Monitor selection
        self.monitors = self._get_monitors()
        self.selected_monitor = 0
        
        # Audio device detection
        self.audio_device = self._detect_audio_device()
        if not self.audio_device:
            print("No system audio device found - install VB-Audio Virtual Cable for system audio capture")
    
    def _find_ffmpeg(self):
        """Find FFmpeg executable"""
        # Check local ffmpeg folder first
        local_ffmpeg = Path.cwd() / "ffmpeg" / "bin" / "ffmpeg.exe"
        if local_ffmpeg.exists():
            return str(local_ffmpeg)
        
        # Check system PATH
        try:
            result = subprocess.run(["where", "ffmpeg"], capture_output=True, text=True, shell=True)
            if result.returncode == 0:
                return result.stdout.strip().split('\n')[0]
        except:
            pass
        
        return None
    
    def _detect_optimal_encoding(self):
        """Auto-detect best encoding settings for the system"""
        encoders = [
            {
                'name': 'NVIDIA GPU Acceleration',
                'video_codec': 'h264_nvenc',
                'preset': 'fast',
                'cpu_usage': '~15%',
                'priority': subprocess.BELOW_NORMAL_PRIORITY_CLASS
            },
            {
                'name': 'AMD GPU Acceleration', 
                'video_codec': 'h264_amf',
                'preset': 'balanced',
                'cpu_usage': '~20%',
                'priority': subprocess.BELOW_NORMAL_PRIORITY_CLASS
            },
            {
                'name': 'Intel GPU Acceleration',
                'video_codec': 'h264_qsv',
                'preset': 'balanced', 
                'cpu_usage': '~25%',
                'priority': subprocess.BELOW_NORMAL_PRIORITY_CLASS
            },
            {
                'name': 'CPU Encoding (Fallback)',
                'video_codec': 'libx264',
                'preset': 'ultrafast',
                'cpu_usage': '~60%',
                'priority': subprocess.IDLE_PRIORITY_CLASS
            }
        ]
        
        for encoder in encoders:
            if self._test_encoder(encoder['video_codec']):
                return encoder
        
        # Fallback to CPU encoding
        return encoders[-1]
    
    def _test_encoder(self, codec):
        """Test if encoder is available"""
        try:
            cmd = [str(self.ffmpeg_path), '-f', 'lavfi', '-i', 'testsrc=duration=1:size=320x240:rate=1', 
                   '-c:v', codec, '-f', 'null', '-']
            result = subprocess.run(cmd, capture_output=True, timeout=10,
                                   creationflags=subprocess.CREATE_NO_WINDOW)
            return result.returncode == 0
        except:
            return False
    
    def _get_monitors(self):
        """Get available monitors"""
        monitors = [
            {'name': 'All Monitors (Desktop)', 'input': 'desktop'},
            {'name': 'Primary Monitor', 'input': 'desktop'},
            {'name': 'Monitor 1', 'input': 'desktop'},
            {'name': 'Monitor 2', 'input': 'desktop'}
        ]
        return monitors
    
    def _detect_audio_device(self):
        """Detect system audio device"""
        try:
            cmd = [str(self.ffmpeg_path), '-f', 'dshow', '-list_devices', 'true', '-i', 'dummy']
            result = subprocess.run(cmd, capture_output=True, text=True,
                                   creationflags=subprocess.CREATE_NO_WINDOW)
            
            for line in result.stderr.split('\n'):
                if 'CABLE Output' in line or 'Stereo Mix' in line or 'What U Hear' in line:
                    # Extract device name
                    if '"' in line:
                        return line.split('"')[1]
            return None
        except:
            return None
    
    def _get_optimal_resolution(self):
        """Auto-detect screen resolution and return scaling filter if needed"""
        try:
            import re
            cmd = [str(self.ffmpeg_path), '-f', 'gdigrab', '-i', 'desktop', '-t', '0.1', '-f', 'null', '-']
            result = subprocess.run(cmd, capture_output=True, text=True, 
                                   creationflags=subprocess.CREATE_NO_WINDOW)
            
            # Extract resolution from FFmpeg output
            match = re.search(r'(\d+)x(\d+)', result.stderr)
            if match:
                width, height = int(match.group(1)), int(match.group(2))
                print(f"DEBUG: Detected screen resolution: {width}x{height}")
                
                # Scale down if width exceeds NVIDIA limit (4096) - force CPU encoding
                if width > 4096:
                    scale_factor = 4096 / width
                    new_width = 4096
                    new_height = int(height * scale_factor)
                    # Ensure even numbers for encoding
                    new_height = new_height - (new_height % 2)
                    scale_filter = f"scale={new_width}:{new_height}"
                    print(f"DEBUG: Large resolution detected - switching to CPU encoding for compatibility")
                    # Override encoding settings for large resolutions
                    self.encoding_settings = {
                        'name': 'CPU Encoding (Large Resolution)',
                        'video_codec': 'libx264',
                        'preset': 'ultrafast',
                        'cpu_usage': '~60%',
                        'priority': subprocess.IDLE_PRIORITY_CLASS
                    }
                    return scale_filter
            
            return None  # No scaling needed
        except Exception as e:
            print(f"DEBUG: Resolution detection failed: {e}")
            return None
    
    def start_recording(self, clear_buffer=False):
        """Start continuous cyclical recording"""
        if self.recording:
            return True
        
        if clear_buffer:
            print("DEBUG: Cleared old files for fresh recording session")
            # Clean up old files
            if self.current_file and Path(self.current_file).exists():
                Path(self.current_file).unlink()
            if self.previous_file and Path(self.previous_file).exists():
                Path(self.previous_file).unlink()
            self.current_file = None
            self.previous_file = None
        
        self.recording = True
        self.recording_thread = threading.Thread(target=self._continuous_record_loop, daemon=True)
        self.recording_thread.start()
        return True
    
    def stop_recording(self):
        """Stop continuous recording"""
        self.recording = False
        
        # Stop current process
        if self.current_process:
            try:
                self.current_process.terminate()
                self.current_process.wait(timeout=3)
            except:
                try:
                    self.current_process.kill()
                except:
                    pass
            self.current_process = None
        
        # Wait for thread to finish
        if hasattr(self, 'recording_thread'):
            self.recording_thread.join(timeout=5)
    
    def _continuous_record_loop(self):
        """Main continuous recording loop - 90-second cycles"""
        while self.recording:
            try:
                # Start new 90-second recording
                timestamp = int(time.time())
                current_file = self.temp_dir / f"buffer_{timestamp}.mp4"
                
                # Build FFmpeg command for 90-second recording
                cmd = [str(self.ffmpeg_path), '-y', '-f', 'gdigrab', '-framerate', '30']
                
                # Monitor selection - always use desktop for now
                cmd.extend(['-i', 'desktop'])
                
                # Audio input
                if self.audio_device:
                    cmd.extend(['-f', 'dshow', '-i', f'audio="{self.audio_device}"'])
                
                # Video filters (scaling if needed)
                scale_filter = self._get_optimal_resolution()
                if scale_filter:
                    cmd.extend(['-vf', scale_filter])
                
                # Video encoding settings
                cmd.extend([
                    '-c:v', self.encoding_settings['video_codec'],
                    '-preset', self.encoding_settings['preset'],
                    '-crf', '18',  # Back to CRF but higher quality
                    '-t', str(self.buffer_seconds),  # Record for exactly 90 seconds
                ])
                
                # Audio encoding
                if self.audio_device:
                    cmd.extend(['-c:a', 'aac', '-b:a', '128k'])
                else:
                    cmd.extend(['-an'])  # No audio
                
                cmd.append(str(current_file))
                
                print(f"DEBUG: Starting 90-second recording cycle: {current_file.name}")
                print(f"DEBUG: FFmpeg command: {' '.join(cmd)}")
                self.recording_start_time = time.time()
                
                # Start recording process
                with self.lock:
                    self.current_process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                                           creationflags=subprocess.CREATE_NO_WINDOW | self.encoding_settings['priority'])
                    self.current_file = str(current_file)
                
                # Wait for recording to complete OR save request
                while self.current_process and self.current_process.poll() is None:
                    if self.save_requested:
                        print("DEBUG: Save requested - stopping recording status first...")
                        # Stop recording status BEFORE graceful shutdown
                        was_recording = self.recording
                        self.recording = False
                        self.saving = True
                        
                        print("DEBUG: Now attempting graceful shutdown...")
                        try:
                            # Send SIGINT (Ctrl+C) for graceful shutdown
                            import signal
                            self.current_process.send_signal(signal.CTRL_C_EVENT)
                            # Wait for graceful shutdown
                            self.current_process.wait(timeout=10)
                            print("DEBUG: Graceful shutdown successful!")
                        except (subprocess.TimeoutExpired, OSError):
                            print("DEBUG: Graceful shutdown failed, using terminate...")
                            self.current_process.terminate()
                            self.current_process.wait(timeout=5)
                        break
                    time.sleep(1)
                
                with self.lock:
                    if self.current_process:
                        result = self.current_process.communicate()
                        self.current_process = None
                
                # Handle save request
                if self.save_requested:
                    self._handle_save_request(current_file)
                    self.save_requested = False
                    # Restore recording status and continue
                    self.recording = True
                    self.saving = False
                    continue  # Start new recording cycle
                
                # Check if recording completed successfully
                if current_file.exists() and current_file.stat().st_size > 1000:
                    print(f"DEBUG: Completed 90-second cycle: {current_file.name}")
                    
                    # Move current to previous, set new current
                    if self.previous_file and Path(self.previous_file).exists():
                        Path(self.previous_file).unlink()  # Delete old previous file
                    
                    self.previous_file = self.current_file
                    self.current_file = None
                else:
                    print(f"DEBUG: Recording cycle failed or interrupted")
                    if result[1]:  # stderr output
                        stderr_output = result[1].decode()
                        print(f"DEBUG: FFmpeg stderr: {stderr_output}")
                    if current_file.exists():
                        print(f"DEBUG: File size: {current_file.stat().st_size} bytes")
                        current_file.unlink()
                
            except Exception as e:
                print(f"DEBUG: Recording loop error: {e}")
                time.sleep(1)
    
    def save_clip(self):
        """Request save - signal the recording loop to handle it"""
        print(f"DEBUG: save_clip called, saving={self.saving}")
        
        if self.saving or self.save_requested:
            print("DEBUG: Save already in progress")
            return None, "Save already in progress"
        
        if not self.recording:
            print("DEBUG: Not recording")
            return None, "Not currently recording"
        
        print("DEBUG: Requesting save from recording loop...")
        self.save_requested = True
        return "pending", "Save requested - will complete when current recording finishes"
    
    def _handle_save_request(self, current_file):
        """Handle save request from recording loop"""
        try:
            print("DEBUG: Handling save request...")
            
            # Wait for file to be fully written
            import time
            time.sleep(2)
            
            if Path(current_file).exists():
                file_size = Path(current_file).stat().st_size
                print(f"DEBUG: File size: {file_size} bytes")
                
                if file_size > 100000:  # At least 100KB
                    timestamp = int(time.time())
                    output_file = self.clips_dir / f"clip_{timestamp}.mp4"
                    
                    print(f"DEBUG: Copying {current_file} to {output_file}")
                    import shutil
                    shutil.copy2(current_file, output_file)
                    
                    # Clean up temp file
                    Path(current_file).unlink()
                    
                    if output_file.exists():
                        final_size = output_file.stat().st_size
                        print(f"DEBUG: Save successful, file size: {final_size} bytes")
                    else:
                        print("DEBUG: Copy failed")
                else:
                    print("DEBUG: File too small to save")
            else:
                print("DEBUG: File doesn't exist")
                
        except Exception as e:
            print(f"DEBUG: Exception in _handle_save_request: {e}")
    
    def get_monitors(self):
        """Get list of available monitors"""
        return self.monitors
    
    def set_monitor(self, monitor_index):
        """Set the monitor to record from"""
        if 0 <= monitor_index < len(self.monitors):
            self.selected_monitor = monitor_index
            return True
        return False
    
    def get_saved_clips(self):
        """Get list of saved clips"""
        try:
            clips = []
            for clip_file in self.clips_dir.glob("clip_*.mp4"):
                if clip_file.is_file():
                    clips.append(clip_file.name)
            
            # Sort by modification time (newest first)
            clips.sort(reverse=True)
            return clips
        except Exception as e:
            print(f"DEBUG: Error getting saved clips: {e}")
            return []
    
    def detect_system_audio_device(self):
        """Detect system audio device for GUI"""
        return self.audio_device
    
    def get_buffer_info(self):
        """Get buffer information for GUI status"""
        current_duration = 0
        if self.recording and self.recording_start_time:
            current_duration = time.time() - self.recording_start_time
        
        monitor_name = "Unknown"
        if 0 <= self.selected_monitor < len(self.monitors):
            monitor_name = self.monitors[self.selected_monitor]['name']
        
        return {
            'recording': self.recording,
            'seconds': min(current_duration, self.buffer_seconds),
            'segments': 1 if self.current_file else 0,
            'monitor': monitor_name
        }
    
    def force_terminate_current_recording(self):
        """Legacy method for compatibility - not needed in cyclical system"""
        print("DEBUG: Force terminate not needed in cyclical system")
        pass
