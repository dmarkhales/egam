import gi
gi.require_version('Gst', '1.0')
from gi.repository import Gst, GLib
import threading
import time
from pathlib import Path

class GStreamerRecorder:
    def __init__(self):
        # Initialize GStreamer
        Gst.init(None)
        
        self.pipeline = None
        self.loop = None
        self.recording = False
        self.saving = False
        self.save_requested = False
        self.selected_monitor = 0
        self.lock = threading.Lock()
        
        # Setup directories
        self.base_dir = Path.cwd()
        self.clips_dir = self.base_dir / "saved_clips"
        self.temp_dir = self.base_dir / "temp_segments"
        self.clips_dir.mkdir(exist_ok=True)
        self.temp_dir.mkdir(exist_ok=True)
        
        # Monitor detection
        self.monitors = self._get_monitors()
        self.audio_device = "Default Audio Device"
        
        print("GStreamer recorder initialized - Enterprise ready!")
    
    def _get_monitors(self):
        """Get available monitors"""
        # For now, return basic monitor info
        # GStreamer can detect actual monitors via ximagesrc/dx9screencapsrc
        return [
            {'name': 'Primary Display'},
            {'name': 'Secondary Display'},
            {'name': 'All Displays'}
        ]
    
    def start_recording(self):
        """Start continuous recording with GStreamer pipeline"""
        if self.recording:
            return True
        
        try:
            # Clear old temp files
            for temp_file in self.temp_dir.glob("*.mp4"):
                temp_file.unlink()
            
            # Create GStreamer pipeline for Windows screen capture with audio
            pipeline_str = (
                "dx9screencapsrc ! "
                "videoconvert ! "
                "videoscale ! "
                "video/x-raw,width=1920,height=1080,framerate=30/1 ! "
                "queue ! "
                "x264enc bitrate=8000 speed-preset=ultrafast tune=zerolatency ! "
                "queue ! "
                "mp4mux name=mux ! "
                "filesink location=buffer_continuous.mp4 "
                
                "wasapisrc ! "
                "audioconvert ! "
                "audioresample ! "
                "audio/x-raw,rate=44100,channels=2 ! "
                "queue ! "
                "voaacenc bitrate=128000 ! "
                "queue ! "
                "mux."
            )
            
            print(f"DEBUG: Creating GStreamer pipeline...")
            self.pipeline = Gst.parse_launch(pipeline_str)
            
            # Set up message handling
            bus = self.pipeline.get_bus()
            bus.add_signal_watch()
            bus.connect("message", self._on_message)
            
            # Start pipeline
            ret = self.pipeline.set_state(Gst.State.PLAYING)
            if ret == Gst.StateChangeReturn.FAILURE:
                print("ERROR: Failed to start GStreamer pipeline")
                return False
            
            self.recording = True
            print("DEBUG: GStreamer recording started with audio")
            
            # Start GLib main loop in separate thread
            self.loop = GLib.MainLoop()
            self.loop_thread = threading.Thread(target=self._run_loop, daemon=True)
            self.loop_thread.start()
            
            # Start save request handler
            self.save_thread = threading.Thread(target=self._save_handler, daemon=True)
            self.save_thread.start()
            
            return True
            
        except Exception as e:
            print(f"ERROR: Failed to start GStreamer recording: {e}")
            return False
    
    def _run_loop(self):
        """Run GLib main loop"""
        try:
            self.loop.run()
        except Exception as e:
            print(f"DEBUG: GLib loop error: {e}")
    
    def _save_handler(self):
        """Handle save requests in separate thread"""
        while self.recording:
            if self.save_requested:
                self._handle_save_request()
                self.save_requested = False
            time.sleep(0.1)
    
    def stop_recording(self):
        """Stop recording"""
        if not self.recording:
            return
        
        print("DEBUG: Stopping GStreamer recording...")
        self.recording = False
        
        if self.pipeline:
            # Send EOS (End of Stream) for clean shutdown
            self.pipeline.send_event(Gst.Event.new_eos())
            time.sleep(2)  # Wait for EOS processing
            
            # Stop pipeline
            self.pipeline.set_state(Gst.State.NULL)
            self.pipeline = None
        
        if self.loop:
            self.loop.quit()
            self.loop = None
        
        print("DEBUG: GStreamer recording stopped")
    
    def save_clip(self):
        """Request instant save"""
        if self.saving or not self.recording:
            return None, "Not ready to save"
        
        print("DEBUG: Requesting GStreamer save...")
        self.save_requested = True
        return "pending", "Save requested - processing..."
    
    def _handle_save_request(self):
        """Handle save request - GStreamer instant save"""
        try:
            self.saving = True
            print("DEBUG: Processing GStreamer save...")
            
            # Create new pipeline for current recording
            timestamp = int(time.time())
            output_file = self.clips_dir / f"clip_{timestamp}.mp4"
            
            # Send EOS to current pipeline to finalize file
            if self.pipeline:
                self.pipeline.send_event(Gst.Event.new_eos())
                time.sleep(1)  # Wait for EOS
            
            # Copy the finalized buffer
            buffer_file = Path("buffer_continuous.mp4")
            if buffer_file.exists():
                import shutil
                shutil.copy2(buffer_file, output_file)
                
                file_size = output_file.stat().st_size
                print(f"DEBUG: GStreamer save successful, file size: {file_size} bytes")
                
                # Restart recording pipeline
                self._restart_pipeline()
            else:
                print("DEBUG: No buffer file found")
                
        except Exception as e:
            print(f"DEBUG: GStreamer save error: {e}")
        finally:
            self.saving = False
    
    def _restart_pipeline(self):
        """Restart pipeline after save"""
        try:
            print("DEBUG: Restarting GStreamer pipeline...")
            
            # Stop current pipeline
            if self.pipeline:
                self.pipeline.set_state(Gst.State.NULL)
            
            time.sleep(0.5)
            
            # Create new pipeline (same as start_recording but without full setup)
            pipeline_str = (
                "dx9screencapsrc ! "
                "videoconvert ! "
                "videoscale ! "
                "video/x-raw,width=1920,height=1080,framerate=30/1 ! "
                "queue ! "
                "x264enc bitrate=8000 speed-preset=ultrafast tune=zerolatency ! "
                "queue ! "
                "mp4mux name=mux ! "
                "filesink location=buffer_continuous.mp4 "
                
                "wasapisrc ! "
                "audioconvert ! "
                "audioresample ! "
                "audio/x-raw,rate=44100,channels=2 ! "
                "queue ! "
                "voaacenc bitrate=128000 ! "
                "queue ! "
                "mux."
            )
            
            self.pipeline = Gst.parse_launch(pipeline_str)
            bus = self.pipeline.get_bus()
            bus.add_signal_watch()
            bus.connect("message", self._on_message)
            
            # Start new pipeline
            self.pipeline.set_state(Gst.State.PLAYING)
            print("DEBUG: GStreamer pipeline restarted")
            
        except Exception as e:
            print(f"DEBUG: Pipeline restart error: {e}")
    
    def _on_message(self, bus, message):
        """Handle GStreamer messages"""
        t = message.type
        if t == Gst.MessageType.EOS:
            print("DEBUG: GStreamer EOS received")
        elif t == Gst.MessageType.ERROR:
            err, debug = message.parse_error()
            print(f"ERROR: GStreamer error: {err}")
            if debug:
                print(f"DEBUG: {debug}")
        elif t == Gst.MessageType.WARNING:
            warn, debug = message.parse_warning()
            print(f"WARNING: GStreamer warning: {warn}")
    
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
        print("DEBUG: Force terminate not needed in GStreamer system")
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
