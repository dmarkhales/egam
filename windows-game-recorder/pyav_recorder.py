import av
import threading
import time
from pathlib import Path
import numpy as np
import mss
import pyaudio
from collections import deque
from fractions import Fraction

# Try to import PyAudioWPatch for WASAPI loopback support
try:
    import pyaudiowpatch as pyaudio_wpatch
    WASAPI_AVAILABLE = True
    print("DEBUG: PyAudioWPatch available - WASAPI loopback enabled")
except ImportError:
    pyaudio_wpatch = None
    WASAPI_AVAILABLE = False
    print("DEBUG: PyAudioWPatch not available - using standard PyAudio")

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
        self.selected_audio_device = None
        self.selected_mic_device = None
        
        # Audio enable flags (will be set by GUI)
        self.system_audio_enabled = True
        self.mic_audio_enabled = False
        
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
            print("DEBUG: Available audio devices:")
            
            for i in range(p.get_device_count()):
                info = p.get_device_info_by_index(i)
                if info['maxInputChannels'] > 0:
                    print(f"  {i}: {info['name']} (inputs: {info['maxInputChannels']})")
                    
                    # Look for system audio devices
                    if any(keyword in info['name'].lower() for keyword in ['stereo mix', 'what u hear', 'wave out mix', 'speakers']):
                        p.terminate()
                        return info['name']
            
            p.terminate()
            print("DEBUG: No system audio device found - you may need to enable 'Stereo Mix' in Windows sound settings")
            return None
        except Exception as e:
            print(f"DEBUG: Audio detection error: {e}")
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
            
            # Start audio capture if device is selected
            if self.selected_audio_device:
                self.audio_thread = threading.Thread(target=self._capture_audio, daemon=True)
                self.audio_thread.start()
                print(f"DEBUG: Audio thread started for {self.selected_audio_device['name']}")
            else:
                print("DEBUG: No audio device selected - recording video only")
            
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
        """Encode buffered frames and audio to MP4 instantly"""
        if self.saving or not self.frame_buffer:
            return None, "Not ready to save"
        
        try:
            self.saving = True
            
            # Get current buffer state
            frames_to_save = list(self.frame_buffer)
            audio_to_save = list(self.audio_buffer) if self.audio_buffer else []
            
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
            
            print(f"DEBUG: Encoding {len(frames_to_save)} frames + {len(audio_to_save)} audio samples at {actual_fps:.1f}fps ({duration:.1f}s) resolution {width}x{height} to MP4...")
            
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
                
                # Add audio stream if we have audio data
                audio_stream = None
                if audio_to_save and (self.system_audio_enabled or self.mic_audio_enabled):
                    audio_stream = container.add_stream('aac', rate=self.audio_rate)
                    audio_stream.bit_rate = 128000
                    # Always use mono layout to avoid shape issues
                    audio_stream.layout = 'mono'
                
                # Encode all buffered frames
                for i, frame_data in enumerate(frames_to_save):
                    frame = av.VideoFrame.from_ndarray(frame_data['data'], format='rgb24')
                    frame.pts = i
                    frame.time_base = Fraction(1, actual_fps_int)
                    
                    for packet in video_stream.encode(frame):
                        container.mux(packet)
                
                # Encode audio if available
                if audio_stream and audio_to_save:
                    # Convert audio buffer to frames
                    audio_samples_per_frame = self.audio_chunk
                    for i, audio_data in enumerate(audio_to_save):
                        try:
                            # Convert bytes to numpy array
                            audio_array = np.frombuffer(audio_data['data'], dtype=np.int16)
                            
                            # Convert stereo to mono by taking left channel only
                            if self.audio_channels == 2 and len(audio_array) >= 2:
                                audio_array = audio_array[::2]  # Take every other sample (left channel)
                            
                            # Make array contiguous and reshape for mono
                            audio_array = np.ascontiguousarray(audio_array).reshape(1, -1)
                            
                            # Create audio frame
                            audio_frame = av.AudioFrame.from_ndarray(
                                audio_array, 
                                format='s16', 
                                layout='mono'  # Always use mono to avoid shape issues
                            )
                            audio_frame.sample_rate = self.audio_rate
                            audio_frame.pts = i * audio_samples_per_frame
                            
                            for packet in audio_stream.encode(audio_frame):
                                container.mux(packet)
                        except Exception as e:
                            print(f"DEBUG: Audio encoding error for frame {i}: {e}")
                
                # Flush encoders
                for packet in video_stream.encode():
                    container.mux(packet)
                
                if audio_stream:
                    for packet in audio_stream.encode():
                        container.mux(packet)
            
            file_size = output_file.stat().st_size
            audio_info = f" + audio" if audio_to_save else " (no audio)"
            print(f"DEBUG: PyAV encoding successful, file size: {file_size} bytes, duration: {duration:.1f}s, fps: {actual_fps_int}, resolution: {width}x{height}{audio_info}")
            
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
        """Capture system audio to buffer"""
        if not self.selected_audio_device:
            print("DEBUG: No audio device selected for capture")
            return
        
        try:
            # Use PyAudioWPatch for WASAPI devices, regular PyAudio for others
            is_wasapi = self.selected_audio_device.get('is_wasapi', False)
            
            if is_wasapi and WASAPI_AVAILABLE:
                p = pyaudio_wpatch.PyAudio()
                print("DEBUG: Using PyAudioWPatch for WASAPI loopback")
            else:
                p = pyaudio.PyAudio()
                print("DEBUG: Using standard PyAudio")
            
            # Use the selected audio device
            device_index = self.selected_audio_device['index']
            device_name = self.selected_audio_device['name']
            
            print(f"DEBUG: Starting audio capture from: {device_name}")
            
            # Start audio stream
            stream = p.open(
                format=self.audio_format,
                channels=self.audio_channels,
                rate=self.audio_rate,
                input=True,
                input_device_index=device_index,
                frames_per_buffer=self.audio_chunk
            )
            
            print("DEBUG: Audio capture stream opened successfully")
            
            while self.recording:
                try:
                    if not self.saving:
                        data = stream.read(self.audio_chunk, exception_on_overflow=False)
                        
                        # Add to audio buffer with timestamp
                        audio_data = {
                            'data': data,
                            'timestamp': time.time()
                        }
                        self.audio_buffer.append(audio_data)
                        
                        # Debug: Show audio level occasionally
                        if len(self.audio_buffer) % 100 == 0:  # Every ~2 seconds
                            audio_array = np.frombuffer(data, dtype=np.int16)
                            level = np.abs(audio_array).mean()
                            print(f"DEBUG: Audio level: {level}")
                
                except Exception as e:
                    print(f"DEBUG: Audio capture error: {e}")
                    time.sleep(0.1)
            
            stream.stop_stream()
            stream.close()
            p.terminate()
            print("DEBUG: Audio capture stopped")
            
        except Exception as e:
            print(f"DEBUG: Audio setup error: {e}")
    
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
    
    def get_audio_devices(self):
        """Get list of available audio input devices"""
        devices = []
        try:
            p = pyaudio.PyAudio()
            
            for i in range(p.get_device_count()):
                info = p.get_device_info_by_index(i)
                if info['maxInputChannels'] > 0:
                    devices.append({
                        'index': i,
                        'name': info['name'],
                        'channels': info['maxInputChannels']
                    })
            
            p.terminate()
            return devices
        except Exception as e:
            print(f"DEBUG: Error getting audio devices: {e}")
            return []
    
    def get_system_audio_devices(self):
        """Get system audio devices including WASAPI loopback"""
        devices = []
        
        # Try PyAudioWPatch first for proper WASAPI loopback
        if WASAPI_AVAILABLE:
            try:
                p = pyaudio_wpatch.PyAudio()
                
                # Get WASAPI loopback devices (system output capture)
                wasapi_info = p.get_wasapi_device_info()
                for device in wasapi_info:
                    if device['isLoopback']:
                        devices.append({
                            'index': device['index'],
                            'name': f"{device['name']} (WASAPI Loopback)",
                            'channels': device['maxInputChannels'],
                            'is_wasapi': True
                        })
                
                p.terminate()
                print(f"DEBUG: Found {len(devices)} WASAPI loopback devices")
                
            except Exception as e:
                print(f"DEBUG: PyAudioWPatch error: {e}")
        
        # Fallback to standard PyAudio if no WASAPI devices found
        if not devices:
            try:
                p = pyaudio.PyAudio()
                
                for i in range(p.get_device_count()):
                    info = p.get_device_info_by_index(i)
                    if info['maxInputChannels'] > 0:
                        name_lower = info['name'].lower()
                        
                        # Look for traditional system audio capture devices
                        if any(keyword in name_lower for keyword in [
                            'stereo mix', 'what u hear', 'wave out mix', 'speakers',
                            'virtual output', 'motiv mix', 'sound mapper', 'wasapi'
                        ]):
                            devices.append({
                                'index': i,
                                'name': info['name'],
                                'channels': info['maxInputChannels'],
                                'is_wasapi': False
                            })
                
                p.terminate()
                print(f"DEBUG: Found {len(devices)} standard system audio devices")
                
            except Exception as e:
                print(f"DEBUG: Error getting system audio devices: {e}")
        
        return devices
    
    def get_microphone_devices(self):
        """Get microphone input devices"""
        devices = []
        try:
            p = pyaudio.PyAudio()
            
            for i in range(p.get_device_count()):
                info = p.get_device_info_by_index(i)
                if info['maxInputChannels'] > 0:
                    # Exclude system audio devices
                    name_lower = info['name'].lower()
                    if not any(keyword in name_lower for keyword in ['stereo mix', 'what u hear', 'wave out mix', 'speakers', 'loopback']):
                        devices.append({
                            'index': i,
                            'name': info['name'],
                            'channels': info['maxInputChannels']
                        })
            
            p.terminate()
            return devices
        except Exception as e:
            print(f"DEBUG: Error getting microphone devices: {e}")
            return []
    
    def set_system_audio_device(self, device_index):
        """Set the system audio device to use"""
        devices = self.get_system_audio_devices()
        if 0 <= device_index < len(devices):
            self.selected_audio_device = devices[device_index]
            self.audio_device = devices[device_index]['name']
            return True
        return False
    
    def set_microphone_device(self, device_index):
        """Set the microphone device to use"""
        devices = self.get_microphone_devices()
        if 0 <= device_index < len(devices):
            self.selected_mic_device = devices[device_index]
            return True
        return False

    def test_video_capture(self):
        """Test video capture for 2 seconds"""
        try:
            import mss
            with mss.mss() as sct:
                monitor = sct.monitors[self.selected_monitor + 1]
                
                # Capture a few frames
                for i in range(5):
                    screenshot = sct.grab(monitor)
                    frame_array = np.array(screenshot)
                    time.sleep(0.2)
                
                print("DEBUG: Video capture test successful")
                return True
        except Exception as e:
            print(f"DEBUG: Video capture test failed: {e}")
            return False
    
    def test_system_audio(self):
        """Test system audio capture for 2 seconds"""
        try:
            if not self.selected_audio_device:
                print("DEBUG: No system audio device selected")
                return False
            
            p = pyaudio.PyAudio()
            
            stream = p.open(
                format=self.audio_format,
                channels=self.audio_channels,
                rate=self.audio_rate,
                input=True,
                input_device_index=self.selected_audio_device['index'],
                frames_per_buffer=self.audio_chunk
            )
            
            # Capture for 2 seconds
            for i in range(int(self.audio_rate / self.audio_chunk * 2)):
                data = stream.read(self.audio_chunk, exception_on_overflow=False)
            
            stream.stop_stream()
            stream.close()
            p.terminate()
            
            print("DEBUG: System audio test successful")
            return True
            
        except Exception as e:
            print(f"DEBUG: System audio test failed: {e}")
            return False
    
    def test_microphone(self):
        """Test microphone capture for 2 seconds"""
        try:
            if not self.selected_mic_device:
                print("DEBUG: No microphone device selected")
                return False
            
            p = pyaudio.PyAudio()
            
            stream = p.open(
                format=self.audio_format,
                channels=self.audio_channels,
                rate=self.audio_rate,
                input=True,
                input_device_index=self.selected_mic_device['index'],
                frames_per_buffer=self.audio_chunk
            )
            
            # Capture for 2 seconds
            for i in range(int(self.audio_rate / self.audio_chunk * 2)):
                data = stream.read(self.audio_chunk, exception_on_overflow=False)
            
            stream.stop_stream()
            stream.close()
            p.terminate()
            
            print("DEBUG: Microphone test successful")
            return True
            
        except Exception as e:
            print(f"DEBUG: Microphone test failed: {e}")
            return False

    def get_saved_clips(self):
        clips = []
        for clip_file in self.clips_dir.glob("clip_*.mp4"):
            if clip_file.is_file():
                clips.append(clip_file.name)
        return sorted(clips, reverse=True)
