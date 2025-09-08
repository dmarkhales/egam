import av
import threading
import time
from pathlib import Path
import numpy as np
import mss
import pyaudio
from collections import deque
from fractions import Fraction

class PyAVRecorder:
    def __init__(self):
        self.recording = False
        self.saving = False
        self.record_thread = None
        self.audio_thread = None
        
        # Setup directories
        self.base_dir = Path.cwd()
        self.clips_dir = self.base_dir / "saved_clips"
        self.clips_dir.mkdir(exist_ok=True)
        
        # Recording settings
        self.fps = 30
        self.selected_monitor = 0
        
        # Frame buffer - keep 90 seconds of frames
        self.buffer_seconds = 90
        self.max_frames = self.buffer_seconds * self.fps
        self.frame_buffer = deque(maxlen=self.max_frames)
        self.audio_buffer = deque(maxlen=self.max_frames * 1024)  # Rough audio buffer
        
        # Audio settings
        self.audio_format = pyaudio.paInt16
        self.audio_channels = 2
        self.audio_rate = 44100
        self.audio_chunk = 1024
        
        # Monitor detection
        self.monitors = self._get_monitors()
        self.audio_device = self._detect_audio_device()
        
        print("PyAV recorder initialized - Enterprise ready with frame buffering!")
    
    def _get_monitors(self):
        """Get available monitors"""
        with mss.mss() as sct:
            monitors = []
            for i, monitor in enumerate(sct.monitors[1:], 1):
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
    
    def detect_system_audio_device(self):
        """Detect system audio device for GUI compatibility"""
        return self.audio_device
    
    def start_recording(self, clear_buffer=False):
        """Start frame capture to buffer"""
        if self.recording:
            return True
        
        try:
            if clear_buffer:
                self.frame_buffer.clear()
                self.audio_buffer.clear()
            
            self.recording = True
            
            # Start frame capture thread
            self.record_thread = threading.Thread(target=self._capture_frames, daemon=True)
            self.record_thread.start()
            
            # Start audio capture if available
            if self.audio_device:
                self.audio_thread = threading.Thread(target=self._capture_audio, daemon=True)
                self.audio_thread.start()
            
            print("DEBUG: PyAV frame capture started")
            return True
            
        except Exception as e:
            print(f"ERROR: Failed to start PyAV recording: {e}")
            return False
    
    def stop_recording(self):
        """Stop frame capture"""
        if not self.recording:
            return
        
        print("DEBUG: Stopping PyAV frame capture...")
        self.recording = False
        
        # Wait for threads
        if self.record_thread:
            self.record_thread.join(timeout=5)
        if self.audio_thread:
            self.audio_thread.join(timeout=5)
        
        print("DEBUG: PyAV frame capture stopped")
    
    def save_clip(self):
        """Encode buffered frames to MP4 instantly"""
        if self.saving or not self.frame_buffer:
            return None, "Not ready to save"
        
        try:
            self.saving = True
            
            # Get current buffer state
            frames_to_save = list(self.frame_buffer)
            
            # Calculate actual FPS from timestamps
            if len(frames_to_save) > 1:
                time_span = frames_to_save[-1]['timestamp'] - frames_to_save[0]['timestamp']
                actual_fps = len(frames_to_save) / time_span if time_span > 0 else self.fps
                actual_fps = max(1, min(60, actual_fps))  # Clamp between 1-60 fps
                actual_fps_int = int(round(actual_fps))  # Convert to integer for Fraction
            else:
                actual_fps = self.fps
                actual_fps_int = self.fps
            
            duration = len(frames_to_save) / actual_fps
            
            # Get dimensions
            width = frames_to_save[0]['width']
            height = frames_to_save[0]['height']
            
            print(f"DEBUG: Encoding {len(frames_to_save)} frames at {actual_fps:.1f}fps ({duration:.1f}s) resolution {width}x{height} to MP4...")
            
            # Create output file
            timestamp = int(time.time())
            output_file = self.clips_dir / f"clip_{timestamp}.mp4"
            
            # Encode frames to MP4 using actual FPS
            with av.open(str(output_file), mode='w') as container:
                # Add video stream with actual FPS (as integer)
                video_stream = container.add_stream('h264', rate=actual_fps_int)
                video_stream.width = width
                video_stream.height = height
                video_stream.pix_fmt = 'yuv420p'
                video_stream.bit_rate = 30000000  # Very high bitrate for crisp text
                
                # Add H.264 options optimized for maximum text clarity
                video_stream.options = {
                    'preset': 'veryslow',    # Best quality
                    'crf': '15',             # Near-lossless quality
                    'tune': 'stillimage',    # Better for screen content
                    'profile': 'high'        # High profile for better compression
                }
                
                # Encode all buffered frames
                for i, frame_data in enumerate(frames_to_save):
                    frame = av.VideoFrame.from_ndarray(frame_data['data'], format='rgb24')
                    frame.pts = i
                    frame.time_base = Fraction(1, actual_fps_int)
                    
                    for packet in video_stream.encode(frame):
                        container.mux(packet)
                
                # Flush encoder
                for packet in video_stream.encode():
                    container.mux(packet)
            
            file_size = output_file.stat().st_size
            print(f"DEBUG: PyAV encoding successful, file size: {file_size} bytes, duration: {duration:.1f}s, fps: {actual_fps_int}, resolution: {width}x{height}")
            
            return str(output_file), "Clip saved successfully"
            
        except Exception as e:
            print(f"DEBUG: PyAV encoding error: {e}")
            return None, f"Save error: {e}"
        finally:
            self.saving = False
    
    def _capture_frames(self):
        """Capture frames to buffer continuously"""
        with mss.mss() as sct:
            # Get monitor info
            monitor_info = self.monitors[self.selected_monitor] if self.selected_monitor < len(self.monitors) else self.monitors[0]
            monitor = sct.monitors[self.selected_monitor + 1]
            
            # Get original dimensions
            orig_width = monitor_info['width']
            orig_height = monitor_info['height']
            
            # Use 3200x1333 for ultrawide (higher quality, still manageable)
            if orig_width > 3200:
                # Scale down to 3200 width, maintain aspect ratio
                scale_factor = 3200 / orig_width
                width = 3200
                height = int(orig_height * scale_factor)
            else:
                width = orig_width
                height = orig_height
            
            # Ensure even dimensions for H.264
            width = width - (width % 2)
            height = height - (height % 2)
            
            print(f"DEBUG: Capturing frames at high-res {width}x{height} (scaled from {orig_width}x{orig_height})")
            
            # Precise frame timing
            frame_interval = 1.0 / self.fps  # 0.033 seconds for 30fps
            next_frame_time = time.time()
            
            while self.recording:
                try:
                    current_time = time.time()
                    
                    # Only capture if it's time for the next frame
                    if current_time >= next_frame_time and not self.saving:
                        # Capture screen at original resolution
                        screenshot = sct.grab(monitor)
                        frame_array = np.array(screenshot)
                        
                        # Convert BGRA to RGB
                        frame_rgb = frame_array[:, :, [2, 1, 0]]
                        
                        # Scale down with high quality for text clarity
                        if frame_rgb.shape[1] != width or frame_rgb.shape[0] != height:
                            import cv2
                            # Use INTER_AREA for downscaling - best for text/sharp content
                            frame_rgb = cv2.resize(frame_rgb, (width, height), interpolation=cv2.INTER_AREA)
                        
                        # Add to buffer
                        frame_data = {
                            'data': frame_rgb,
                            'width': width,
                            'height': height,
                            'timestamp': current_time
                        }
                        
                        self.frame_buffer.append(frame_data)
                        
                        # Schedule next frame
                        next_frame_time += frame_interval
                        
                        # If we're behind, catch up
                        if next_frame_time < current_time:
                            next_frame_time = current_time + frame_interval
                    
                    # Small sleep to prevent busy waiting
                    time.sleep(0.001)  # 1ms sleep
                    
                except Exception as e:
                    print(f"DEBUG: Frame capture error: {e}")
                    time.sleep(0.1)
    
    def _capture_audio(self):
        """Capture audio to buffer (placeholder for now)"""
        # Audio capture implementation would go here
        # For now, just a placeholder since we're focusing on video
        pass
    
    # GUI compatibility methods
    def get_monitors(self):
        return self.monitors
    
    def set_monitor(self, monitor_index):
        if 0 <= monitor_index < len(self.monitors):
            self.selected_monitor = monitor_index
            return True
        return False
    
    def get_audio_device(self):
        return self.audio_device
    
    def force_terminate_current_recording(self):
        print("DEBUG: Force terminate not needed in PyAV buffer system")
        pass
    
    def get_buffer_info(self):
        monitor_name = "Unknown"
        if 0 <= self.selected_monitor < len(self.monitors):
            monitor_name = self.monitors[self.selected_monitor]['name']
        
        buffer_seconds = len(self.frame_buffer) / self.fps if self.frame_buffer else 0
        
        return {
            'recording': self.recording,
            'seconds': int(buffer_seconds),
            'segments': 1 if self.recording else 0,
            'monitor': monitor_name
        }
    
    def get_saved_clips(self):
        clips = []
        for clip_file in self.clips_dir.glob("clip_*.mp4"):
            if clip_file.is_file():
                clips.append(clip_file.name)
        return sorted(clips, reverse=True)
