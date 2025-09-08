import cv2
import numpy as np
import threading
import time
from pathlib import Path
import mss
import pyaudio
import wave
import subprocess
import tempfile

class OpenCVRecorder:
    def __init__(self):
        self.recording = False
        self.saving = False
        self.save_requested = False
        self.video_writer = None
        self.audio_stream = None
        self.record_thread = None
        self.audio_thread = None
        self.lock = threading.Lock()
        
        # Setup directories
        self.base_dir = Path.cwd()
        self.clips_dir = self.base_dir / "saved_clips"
        self.temp_dir = self.base_dir / "temp_segments"
        self.clips_dir.mkdir(exist_ok=True)
        self.temp_dir.mkdir(exist_ok=True)
        
        # Recording settings
        self.fps = 30
        self.frame_time = 1.0 / self.fps
        self.video_codec = cv2.VideoWriter_fourcc(*'H264')  # Better compatibility
        self.selected_monitor = 0
        
        # Audio settings
        self.audio_format = pyaudio.paInt16
        self.audio_channels = 2
        self.audio_rate = 44100
        self.audio_chunk = 1024
        self.audio_frames = []
        
        # Monitor detection
        self.monitors = self._get_monitors()
        self.audio_device = self._detect_audio_device()
        
        print("OpenCV recorder initialized with audio support")
    
    def _get_monitors(self):
        """Get available monitors"""
        with mss.mss() as sct:
            monitors = []
            for i, monitor in enumerate(sct.monitors[1:], 1):  # Skip the "All monitors" entry
                monitors.append({
                    'name': f'Monitor {i}',
                    'width': monitor['width'],
                    'height': monitor['height']
                })
            
            if not monitors:
                monitors.append({'name': 'Primary Display', 'width': 1920, 'height': 1080})
            
            return monitors
    
    def _detect_audio_device(self):
        """Detect system audio device"""
        try:
            p = pyaudio.PyAudio()
            for i in range(p.get_device_count()):
                info = p.get_device_info_by_index(i)
                if info['maxInputChannels'] > 0 and 'Stereo Mix' in info['name']:
                    p.terminate()
                    return info['name']
            p.terminate()
            return None
        except:
            return None
    
    def start_recording(self):
        """Start continuous recording with video and audio"""
        if self.recording:
            return True
        
        try:
            # Clear old temp files
            for temp_file in self.temp_dir.glob("*.mp4"):
                temp_file.unlink()
            for temp_file in self.temp_dir.glob("*.wav"):
                temp_file.unlink()
            
            self.recording = True
            self.save_requested = False
            
            # Start video recording thread
            self.record_thread = threading.Thread(target=self._video_record_loop, daemon=True)
            self.record_thread.start()
            
            # Start audio recording thread if audio device available
            if self.audio_device:
                self.audio_thread = threading.Thread(target=self._audio_record_loop, daemon=True)
                self.audio_thread.start()
            
            print("DEBUG: OpenCV recording started with audio support")
            return True
            
        except Exception as e:
            print(f"ERROR: Failed to start OpenCV recording: {e}")
            return False
    
    def stop_recording(self):
        """Stop recording"""
        if not self.recording:
            return
        
        print("DEBUG: Stopping OpenCV recording...")
        self.recording = False
        
        # Stop video writer
        with self.lock:
            if self.video_writer:
                self.video_writer.release()
                self.video_writer = None
        
        # Stop audio stream
        if self.audio_stream:
            self.audio_stream.stop_stream()
            self.audio_stream.close()
            self.audio_stream = None
        
        # Wait for threads to finish
        if self.record_thread:
            self.record_thread.join(timeout=5)
        if self.audio_thread:
            self.audio_thread.join(timeout=5)
        
        print("DEBUG: OpenCV recording stopped")
    
    def save_clip(self):
        """Save current recording instantly"""
        if self.saving or not self.recording:
            return None, "Not ready to save"
        
        print("DEBUG: Requesting save...")
        self.save_requested = True
        return "pending", "Save requested - processing..."
    
    def _video_record_loop(self):
        """Main video recording loop with save handling"""
        with mss.mss() as sct:
            # Get monitor info
            monitor_info = self.monitors[self.selected_monitor] if self.selected_monitor < len(self.monitors) else self.monitors[0]
            monitor = sct.monitors[self.selected_monitor + 1]  # +1 because mss includes "All monitors"
            
            # Calculate output dimensions
            width = monitor_info['width']
            height = monitor_info['height']
            
            # Scale down if too large (keep aspect ratio)
            if width > 1920:
                scale_factor = 1920 / width
                width = 1920
                height = int(height * scale_factor)
                height = height - (height % 2)  # Ensure even number
            
            print(f"DEBUG: Recording monitor {self.selected_monitor + 1} at {width}x{height}")
            
            current_video_file = None
            frame_count = 0
            last_frame_time = time.time()
            
            while self.recording:
                try:
                    current_time = time.time()
                    
                    # Handle save request
                    if self.save_requested:
                        self._handle_save_request(current_video_file)
                        self.save_requested = False
                        current_video_file = None  # Will create new file
                        frame_count = 0
                    
                    # Create new video file if needed
                    if not current_video_file or not self.video_writer:
                        timestamp = int(time.time())
                        current_video_file = self.temp_dir / f"video_{timestamp}.mp4"
                        
                        with self.lock:
                            self.video_writer = cv2.VideoWriter(
                                str(current_video_file),
                                self.video_codec,
                                self.fps,
                                (width, height)
                            )
                    
                    # Capture and write frame
                    if self.video_writer and not self.saving:
                        screenshot = sct.grab(monitor)
                        frame = np.array(screenshot)
                        
                        # Convert BGRA to BGR
                        frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
                        
                        # Resize if needed
                        if frame.shape[1] != width or frame.shape[0] != height:
                            frame = cv2.resize(frame, (width, height), interpolation=cv2.INTER_LINEAR)
                        
                        # Write frame
                        self.video_writer.write(frame)
                        frame_count += 1
                    
                    # Frame rate control
                    elapsed = time.time() - last_frame_time
                    sleep_time = max(0, self.frame_time - elapsed)
                    if sleep_time > 0:
                        time.sleep(sleep_time)
                    last_frame_time = time.time()
                    
                except Exception as e:
                    print(f"DEBUG: Video recording error: {e}")
                    time.sleep(0.1)
            
            # Clean up
            with self.lock:
                if self.video_writer:
                    self.video_writer.release()
                    self.video_writer = None
    
    def _audio_record_loop(self):
        """Audio recording loop"""
        if not self.audio_device:
            return
        
        try:
            p = pyaudio.PyAudio()
            
            # Find audio device index
            device_index = None
            for i in range(p.get_device_count()):
                info = p.get_device_info_by_index(i)
                if self.audio_device in info['name']:
                    device_index = i
                    break
            
            if device_index is None:
                print("DEBUG: Audio device not found")
                p.terminate()
                return
            
            # Start audio stream
            self.audio_stream = p.stream(
                format=self.audio_format,
                channels=self.audio_channels,
                rate=self.audio_rate,
                input=True,
                input_device_index=device_index,
                frames_per_buffer=self.audio_chunk
            )
            
            current_audio_file = None
            audio_frames = []
            
            while self.recording:
                try:
                    # Handle save request
                    if self.save_requested and current_audio_file:
                        # Save current audio
                        self._save_audio_file(current_audio_file, audio_frames)
                        current_audio_file = None
                        audio_frames = []
                    
                    # Create new audio file if needed
                    if not current_audio_file:
                        timestamp = int(time.time())
                        current_audio_file = self.temp_dir / f"audio_{timestamp}.wav"
                    
                    # Record audio data
                    if not self.saving:
                        data = self.audio_stream.read(self.audio_chunk, exception_on_overflow=False)
                        audio_frames.append(data)
                    
                except Exception as e:
                    print(f"DEBUG: Audio recording error: {e}")
                    time.sleep(0.1)
            
            # Clean up
            if self.audio_stream:
                self.audio_stream.stop_stream()
                self.audio_stream.close()
            p.terminate()
            
        except Exception as e:
            print(f"DEBUG: Audio setup error: {e}")
    
    def _save_audio_file(self, audio_file, frames):
        """Save audio frames to WAV file"""
        try:
            with wave.open(str(audio_file), 'wb') as wf:
                wf.setnchannels(self.audio_channels)
                wf.setsampwidth(pyaudio.get_sample_size(self.audio_format))
                wf.setframerate(self.audio_rate)
                wf.writeframes(b''.join(frames))
        except Exception as e:
            print(f"DEBUG: Audio save error: {e}")
    
    def _handle_save_request(self, video_file):
        """Handle save request - combine video and audio"""
        try:
            self.saving = True
            print("DEBUG: Processing save request...")
            
            # Stop current video writer to finalize
            with self.lock:
                if self.video_writer:
                    self.video_writer.release()
                    self.video_writer = None
            
            # Wait for files to be finalized
            time.sleep(1)
            
            if video_file and video_file.exists():
                timestamp = int(time.time())
                
                # Find matching audio file
                audio_file = None
                for af in self.temp_dir.glob("audio_*.wav"):
                    if abs(int(af.stem.split('_')[1]) - int(video_file.stem.split('_')[1])) < 5:
                        audio_file = af
                        break
                
                if audio_file and audio_file.exists():
                    # Combine video and audio using FFmpeg
                    output_file = self.clips_dir / f"clip_{timestamp}.mp4"
                    ffmpeg_path = self.base_dir / "ffmpeg" / "bin" / "ffmpeg.exe"
                    
                    cmd = [
                        str(ffmpeg_path), '-y',
                        '-i', str(video_file),
                        '-i', str(audio_file),
                        '-c:v', 'copy',
                        '-c:a', 'aac',
                        '-shortest',
                        str(output_file)
                    ]
                    
                    result = subprocess.run(cmd, capture_output=True, 
                                          creationflags=subprocess.CREATE_NO_WINDOW)
                    
                    if result.returncode == 0 and output_file.exists():
                        file_size = output_file.stat().st_size
                        print(f"DEBUG: Save successful with audio, file size: {file_size} bytes")
                        
                        # Clean up temp files
                        video_file.unlink()
                        audio_file.unlink()
                    else:
                        print(f"DEBUG: FFmpeg combine failed: {result.stderr.decode()}")
                else:
                    # Video only
                    output_file = self.clips_dir / f"clip_{timestamp}.mp4"
                    import shutil
                    shutil.copy2(video_file, output_file)
                    
                    file_size = output_file.stat().st_size
                    print(f"DEBUG: Save successful (video only), file size: {file_size} bytes")
                    
                    video_file.unlink()
            else:
                print("DEBUG: No video file to save")
                
        except Exception as e:
            print(f"DEBUG: Save handling error: {e}")
        finally:
            self.saving = False
    
    # GUI compatibility methods
    def get_monitors(self):
        """Get list of available monitors"""
        return self.monitors
    
    def set_monitor(self, monitor_index):
        """Set the monitor to record from"""
        if 0 <= monitor_index < len(self.monitors):
            self.selected_monitor = monitor_index
            return True
        return False
    
    def get_audio_device(self):
        """Get current audio device"""
        return self.audio_device
    
    def force_terminate_current_recording(self):
        """Legacy method for compatibility"""
        print("DEBUG: Force terminate not needed in OpenCV system")
        pass
    
    def get_buffer_info(self):
        """Get recording status for GUI"""
        monitor_name = "Unknown"
        if 0 <= self.selected_monitor < len(self.monitors):
            monitor_name = self.monitors[self.selected_monitor]['name']
        
        return {
            'recording': self.recording,
            'seconds': 0,  # Continuous recording
            'segments': 1 if self.recording else 0,
            'monitor': monitor_name
        }
    
    def get_saved_clips(self):
        """Get list of saved clips"""
        clips = []
        for clip_file in self.clips_dir.glob("clip_*.mp4"):
            if clip_file.is_file():
                clips.append(clip_file.name)
        return sorted(clips, reverse=True)
