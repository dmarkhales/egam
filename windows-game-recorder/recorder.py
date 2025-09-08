import subprocess
import threading
import time
import os
import sys
import re
from collections import deque
from pathlib import Path

class WindowsGameRecorder:
    def __init__(self, buffer_seconds=90, segment_seconds=30):
        self.buffer_seconds = buffer_seconds
        self.segment_seconds = segment_seconds
        self.segments = deque(maxlen=buffer_seconds // segment_seconds)
        self.recording = False
        self.saving = False
        self.last_save_time = 0  # Track when we last saved to implement "cut" feature
        
        # Get FFmpeg path
        if getattr(sys, 'frozen', False):
            # Running as PyInstaller exe
            self.exe_dir = Path(sys.executable).parent
        else:
            # Running as script
            self.exe_dir = Path(__file__).parent
            
        self.ffmpeg_path = self.exe_dir / "ffmpeg" / "bin" / "ffmpeg.exe"
        
        # Create directories
        self.temp_dir = Path("temp_segments")
        self.clips_dir = Path("saved_clips")
        self.temp_dir.mkdir(exist_ok=True)
        self.clips_dir.mkdir(exist_ok=True)
        
        self.recording_thread = None
        self.lock = threading.Lock()
        
        # Auto-detect optimal encoding settings based on hardware
        self.encoding_settings = self._detect_optimal_encoding()
        print(f"Auto-detected encoding: {self.encoding_settings['name']}")
        
        # Audio/Video settings
        self.microphone_device = "Microphone (Shure MV7+)"
        self.system_audio_device = None  # Will be detected
        self.selected_monitor = 0  # Default to primary monitor
        self.monitors = self.detect_monitors()
    
    def _detect_optimal_encoding(self):
        """Auto-detect best encoding settings based on system hardware"""
        try:
            # Test for NVIDIA GPU (best performance)
            result = subprocess.run([str(self.ffmpeg_path), '-hide_banner', '-encoders'], 
                                  capture_output=True, text=True, timeout=5,
                                  creationflags=subprocess.CREATE_NO_WINDOW)
            encoders = result.stdout
            
            # Check for hardware encoders in order of preference
            if 'h264_nvenc' in encoders:
                return {
                    'name': 'NVIDIA GPU Acceleration',
                    'video_codec': 'h264_nvenc',
                    'preset': 'fast',
                    'priority': subprocess.BELOW_NORMAL_PRIORITY_CLASS,
                    'cpu_usage': '~15%'
                }
            elif 'h264_amf' in encoders:
                return {
                    'name': 'AMD GPU Acceleration', 
                    'video_codec': 'h264_amf',
                    'preset': 'balanced',
                    'priority': subprocess.BELOW_NORMAL_PRIORITY_CLASS,
                    'cpu_usage': '~20%'
                }
            elif 'h264_qsv' in encoders:
                return {
                    'name': 'Intel GPU Acceleration',
                    'video_codec': 'h264_qsv',
                    'preset': 'balanced', 
                    'priority': subprocess.BELOW_NORMAL_PRIORITY_CLASS,
                    'cpu_usage': '~25%'
                }
            else:
                # Fallback to optimized CPU encoding
                return {
                    'name': 'Optimized CPU Encoding',
                    'video_codec': 'libx264',
                    'preset': 'ultrafast',
                    'priority': subprocess.BELOW_NORMAL_PRIORITY_CLASS,
                    'cpu_usage': '~30%'
                }
        except:
            # Safe fallback
            return {
                'name': 'Safe CPU Encoding',
                'video_codec': 'libx264', 
                'preset': 'ultrafast',
                'priority': subprocess.BELOW_NORMAL_PRIORITY_CLASS,
                'cpu_usage': '~40%'
            }
        
    def detect_monitors(self):
        """Detect available monitors"""
        try:
            # Use PowerShell to get monitor info
            ps_command = """
Add-Type -AssemblyName System.Windows.Forms
[System.Windows.Forms.Screen]::AllScreens | ForEach-Object {
    [PSCustomObject]@{
        DeviceName = $_.DeviceName
        Bounds = "$($_.Bounds.X),$($_.Bounds.Y),$($_.Bounds.Width),$($_.Bounds.Height)"
        Primary = $_.Primary
        WorkingArea = "$($_.WorkingArea.X),$($_.WorkingArea.Y),$($_.WorkingArea.Width),$($_.WorkingArea.Height)"
    }
} | ConvertTo-Json
"""
            
            result = subprocess.run(['powershell', '-Command', ps_command], 
                                  capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0 and result.stdout.strip():
                import json
                monitors_data = json.loads(result.stdout)
                
                # Handle single monitor case
                if isinstance(monitors_data, dict):
                    monitors_data = [monitors_data]
                
                monitors = []
                for i, monitor in enumerate(monitors_data):
                    bounds = monitor['Bounds'].split(',')
                    x, y, width, height = map(int, bounds)
                    
                    monitor_info = {
                        'index': i,
                        'name': f"Monitor {i+1} ({width}x{height})",
                        'x': x, 'y': y, 'width': width, 'height': height,
                        'primary': monitor.get('Primary', False)
                    }
                    
                    if monitor_info['primary']:
                        monitor_info['name'] += " [Primary]"
                    
                    monitors.append(monitor_info)
                
                return monitors
                
        except Exception as e:
            print(f"Monitor detection failed: {e}")
        
        # Fallback
        return [{'index': 0, 'name': 'Primary Monitor', 'x': 0, 'y': 0, 'width': 1920, 'height': 1080, 'primary': True}]
    
    def detect_system_audio_device(self):
        """Try to find system audio capture device"""
        try:
            # List audio devices
            cmd = [str(self.ffmpeg_path), '-list_devices', 'true', '-f', 'dshow', '-i', 'dummy']
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10, 
                                   creationflags=subprocess.CREATE_NO_WINDOW)
            
            lines = result.stderr.split('\n')
            audio_devices = []
            
            for line in lines:
                if '"' in line and 'audio' in line.lower():
                    match = re.search(r'"([^"]*)"', line)
                    if match:
                        device_name = match.group(1)
                        audio_devices.append(device_name)
            
            # Look for system audio devices
            system_audio_keywords = ['stereo mix', 'what u hear', 'wave out', 'speakers', 'headphones']
            
            for device in audio_devices:
                device_lower = device.lower()
                for keyword in system_audio_keywords:
                    if keyword in device_lower and 'microphone' not in device_lower:
                        print(f"Found system audio device: {device}")
                        return device
            
            print("No system audio device found - install VB-Audio Virtual Cable for system audio capture")
            return None
            
        except Exception as e:
            print(f"System audio detection failed: {e}")
            return None
    
    def set_monitor(self, monitor_index):
        """Set which monitor to record"""
        if 0 <= monitor_index < len(self.monitors):
            self.selected_monitor = monitor_index
            return True
        return False
    
    def set_system_audio_device(self, device_name):
        """Set system audio device"""
        self.system_audio_device = device_name
    
    def start_recording(self):
        """Start continuous recording to circular buffer"""
        if self.recording:
            return False
        
        # Clear old segments for fresh recording session
        with self.lock:
            # Clean up old segment files
            for segment_path in self.segments:
                try:
                    Path(segment_path).unlink()
                except:
                    pass
            self.segments.clear()
            print("DEBUG: Cleared old segments for fresh recording session")
        
        # Detect system audio if not set
        if not self.system_audio_device:
            self.system_audio_device = self.detect_system_audio_device()
            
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
        """Main recording loop - creates 30-second segments"""
        while self.recording:
            timestamp = int(time.time())
            segment_file = self.temp_dir / f"segment_{timestamp}.mp4"
            
            # Get selected monitor info
            monitor = self.monitors[self.selected_monitor]
            
            # Build FFmpeg command for specific monitor
            cmd = [
                str(self.ffmpeg_path), '-y', '-loglevel', 'error',
                '-f', 'gdigrab',
                '-offset_x', str(monitor['x']),
                '-offset_y', str(monitor['y']),
                '-video_size', f"{monitor['width']}x{monitor['height']}",
                '-i', 'desktop'
            ]
            
            # Add microphone input
            cmd.extend(['-f', 'dshow', '-i', f'audio={self.microphone_device}'])
            
            # Add system audio if available
            if self.system_audio_device:
                cmd.extend(['-f', 'dshow', '-i', f'audio={self.system_audio_device}'])
                # Mix both audio sources
                cmd.extend(['-filter_complex', '[1:a][2:a]amix=inputs=2[a]', '-map', '0:v', '-map', '[a]'])
            else:
                # Just microphone
                cmd.extend(['-map', '0:v', '-map', '1:a'])
            
            # Video/audio encoding
            cmd.extend([
                '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-ac', '2',
                '-t', str(self.segment_seconds),
                str(segment_file)
            ])
            
            try:
                result = subprocess.run(cmd, capture_output=True, timeout=self.segment_seconds + 3,
                                       creationflags=subprocess.CREATE_NO_WINDOW)
                if result.returncode == 0 and segment_file.exists() and segment_file.stat().st_size > 1000:
                    with self.lock:
                        self.segments.append(str(segment_file))
                        print(f"Recorded segment: {segment_file.name} (Monitor {self.selected_monitor + 1})")
                        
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
        """Save current buffer as a clip (while recording is active)"""
        print(f"DEBUG: save_clip called, saving={self.saving}")
        try:
            if self.saving:
                print("DEBUG: Already saving, returning")
                return None, "Already saving a clip, please wait"
                
            with self.lock:
                if not self.segments:
                    print("DEBUG: No segments to save")
                    return None, "No recorded data to save"
                
                # Copy segments to temp files for processing while recording continues
                segments_to_save = []
                timestamp = int(time.time())
                
                for i, segment_path in enumerate(self.segments):
                    if Path(segment_path).exists():
                        # Copy to temp file so recording can continue
                        temp_copy = self.temp_dir / f"save_{timestamp}_{i}.mp4"
                        import shutil
                        shutil.copy2(segment_path, temp_copy)
                        segments_to_save.append(str(temp_copy))
                
                print(f"DEBUG: Copied {len(segments_to_save)} segments for saving")
            
            self.saving = True
            print("DEBUG: Set saving=True")
            
            output_file = self.clips_dir / f"clip_{timestamp}.mp4"
            
            # Use auto-detected optimal encoding settings
            segment_count = len(segments_to_save)
            cmd = [str(self.ffmpeg_path), '-y', '-loglevel', 'error']
            
            # Add all input files
            for segment in segments_to_save:
                cmd.extend(['-i', str(Path(segment).absolute())])
            
            cmd.extend([
                '-filter_complex', f'concat=n={segment_count}:v=1:a=1[outv][outa]',
                '-map', '[outv]', '-map', '[outa]',
                '-c:v', self.encoding_settings['video_codec'],
                '-preset', self.encoding_settings['preset'],
                '-crf', '23',
                '-c:a', 'aac', '-b:a', '128k',
                str(output_file)
            ])
            
            print(f"DEBUG: Using {self.encoding_settings['name']} (Expected CPU: {self.encoding_settings['cpu_usage']})")
            result = subprocess.run(cmd, capture_output=True, timeout=60,
                                   creationflags=subprocess.CREATE_NO_WINDOW | self.encoding_settings['priority'])
            print(f"DEBUG: FFmpeg result: {result.returncode}")
            
            # Clean up temp files
            for temp_file in segments_to_save:
                try:
                    Path(temp_file).unlink()
                except:
                    pass
            
            if result.returncode == 0 and output_file.exists():
                print("DEBUG: Save successful")
                return str(output_file), "Clip saved successfully"
            else:
                print(f"DEBUG: Save failed: {result.stderr.decode()}")
                return None, f"Save failed: {result.stderr.decode()}"
                
        except Exception as e:
            print(f"DEBUG: Exception in save_clip: {e}")
            import traceback
            traceback.print_exc()
            return None, f"Save error: {e}"
        finally:
            print("DEBUG: Setting saving=False")
            self.saving = False
            
    def get_buffer_info(self):
        """Get current buffer status"""
        with self.lock:
            return {
                'segments': len(self.segments),
                'seconds': len(self.segments) * self.segment_seconds,
                'recording': self.recording,
                'saving': self.saving,
                'monitor': self.monitors[self.selected_monitor]['name'] if self.monitors else 'Unknown',
                'microphone': self.microphone_device,
                'system_audio': self.system_audio_device or 'Not available'
            }
        
    def get_saved_clips(self):
        """Get list of saved clips"""
        if not self.clips_dir.exists():
            return []
        clips = [f.name for f in self.clips_dir.glob("*.mp4")]
        return sorted(clips, reverse=True)
    
    def get_monitors(self):
        """Get list of available monitors"""
        return self.monitors
