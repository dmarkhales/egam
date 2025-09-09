import sys
import os
import time
from pathlib import Path
from PySide6.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                               QWidget, QPushButton, QLabel, QListWidget, QComboBox,
                               QMessageBox, QGroupBox, QTextEdit, QCheckBox)
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QFont
import keyboard
import time
from pyav_recorder import PyAVRecorder

class GameRecorderGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.recorder = PyAVRecorder()
        self.setup_ui()
        self.setup_timer()
        self.setup_hotkey()
        self.load_monitors()
        
    def setup_ui(self):
        self.setWindowTitle("Windows Game Recorder - Enhanced")
        self.setGeometry(100, 100, 600, 800)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        # Status section
        status_group = QGroupBox("Recording Status")
        status_layout = QVBoxLayout(status_group)
        
        self.status_label = QLabel("Status: Stopped")
        self.status_label.setFont(QFont("Arial", 12, QFont.Bold))
        status_layout.addWidget(self.status_label)
        
        self.buffer_label = QLabel("Buffer: 0 seconds")
        status_layout.addWidget(self.buffer_label)
        
        self.monitor_status_label = QLabel("Monitor: Not selected")
        status_layout.addWidget(self.monitor_status_label)
        
        self.audio_status_label = QLabel("Audio: Checking...")
        status_layout.addWidget(self.audio_status_label)
        
        self.encoding_status_label = QLabel("Encoding: Detecting...")
        status_layout.addWidget(self.encoding_status_label)
        
        layout.addWidget(status_group)
        
        # Monitor Selection
        monitor_group = QGroupBox("Monitor Selection")
        monitor_layout = QVBoxLayout(monitor_group)
        
        monitor_select_layout = QHBoxLayout()
        monitor_select_layout.addWidget(QLabel("Monitor:"))
        self.monitor_combo = QComboBox()
        self.monitor_combo.currentIndexChanged.connect(self.on_monitor_changed)
        monitor_select_layout.addWidget(self.monitor_combo)
        
        # Test video button
        self.test_video_btn = QPushButton("Test Video")
        self.test_video_btn.clicked.connect(self.test_video_capture)
        self.test_video_btn.setMaximumWidth(100)
        monitor_select_layout.addWidget(self.test_video_btn)
        
        monitor_layout.addLayout(monitor_select_layout)
        
        layout.addWidget(monitor_group)
        
        # Audio Settings
        audio_group = QGroupBox("Audio Settings")
        audio_layout = QVBoxLayout(audio_group)
        
        # System Audio (what you hear)
        system_audio_layout = QHBoxLayout()
        self.system_audio_enabled = QCheckBox("Record System Audio")
        self.system_audio_enabled.setChecked(True)
        system_audio_layout.addWidget(self.system_audio_enabled)
        
        # System audio device dropdown (Stereo Mix, What U Hear, etc.)
        self.system_audio_combo = QComboBox()
        self.system_audio_combo.setMinimumWidth(250)
        self.system_audio_combo.currentIndexChanged.connect(self.on_system_audio_changed)
        system_audio_layout.addWidget(self.system_audio_combo)
        
        # Test system audio button
        self.test_system_audio_btn = QPushButton("Test")
        self.test_system_audio_btn.clicked.connect(self.test_system_audio)
        self.test_system_audio_btn.setMaximumWidth(60)
        system_audio_layout.addWidget(self.test_system_audio_btn)
        
        audio_layout.addLayout(system_audio_layout)
        
        # Microphone Audio (optional)
        mic_audio_layout = QHBoxLayout()
        self.mic_audio_enabled = QCheckBox("Record Microphone")
        self.mic_audio_enabled.setChecked(False)
        mic_audio_layout.addWidget(self.mic_audio_enabled)
        
        # Microphone device dropdown
        self.mic_audio_combo = QComboBox()
        self.mic_audio_combo.setMinimumWidth(250)
        self.mic_audio_combo.currentIndexChanged.connect(self.on_mic_audio_changed)
        mic_audio_layout.addWidget(self.mic_audio_combo)
        
        # Test microphone button
        self.test_mic_btn = QPushButton("Test")
        self.test_mic_btn.clicked.connect(self.test_microphone)
        self.test_mic_btn.setMaximumWidth(60)
        mic_audio_layout.addWidget(self.test_mic_btn)
        
        audio_layout.addLayout(mic_audio_layout)
        
        # System audio help
        help_label = QLabel("Note: System audio requires 'Stereo Mix' or VB-Audio Virtual Cable")
        help_label.setStyleSheet("color: gray; font-size: 10px;")
        audio_layout.addWidget(help_label)
        
        layout.addWidget(audio_group)
        
        # Control buttons
        control_group = QGroupBox("Controls")
        control_layout = QHBoxLayout(control_group)
        
        self.start_btn = QPushButton("Start Recording")
        self.start_btn.clicked.connect(self.toggle_recording)
        control_layout.addWidget(self.start_btn)
        
        self.save_btn = QPushButton("Save Clip (F9)")
        self.save_btn.clicked.connect(self.save_clip)
        control_layout.addWidget(self.save_btn)
        
        layout.addWidget(control_group)
        
        # Settings section
        settings_group = QGroupBox("Recording Settings")
        settings_layout = QVBoxLayout(settings_group)
        
        buffer_layout = QHBoxLayout()
        buffer_layout.addWidget(QLabel("Buffer Duration:"))
        self.buffer_label_setting = QLabel("90 seconds")
        buffer_layout.addWidget(self.buffer_label_setting)
        buffer_layout.addStretch()
        settings_layout.addLayout(buffer_layout)
        
        layout.addWidget(settings_group)
        
        # Saved clips section
        clips_group = QGroupBox("Saved Clips")
        clips_layout = QVBoxLayout(clips_group)
        
        self.clips_list = QListWidget()
        clips_layout.addWidget(self.clips_list)
        
        clips_btn_layout = QHBoxLayout()
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.refresh_clips)
        clips_btn_layout.addWidget(refresh_btn)
        
        open_folder_btn = QPushButton("Open Folder")
        open_folder_btn.clicked.connect(self.open_clips_folder)
        clips_btn_layout.addWidget(open_folder_btn)
        
        clips_btn_layout.addStretch()
        clips_layout.addLayout(clips_btn_layout)
        
        layout.addWidget(clips_group)
        
        # Log section
        log_group = QGroupBox("Log")
        log_layout = QVBoxLayout(log_group)
        
        self.log_text = QTextEdit()
        self.log_text.setMaximumHeight(100)
        self.log_text.setReadOnly(True)
        log_layout.addWidget(self.log_text)
        
        layout.addWidget(log_group)
        
        self.refresh_clips()
        
    def load_monitors(self):
        """Load available monitors and audio devices into combo boxes"""
        # Load monitors
        monitors = self.recorder.get_monitors()
        self.monitor_combo.clear()
        
        for monitor in monitors:
            self.monitor_combo.addItem(monitor['name'])
        
        self.log(f"Detected {len(monitors)} monitor(s)")
        
        # Load system audio devices (Stereo Mix, What U Hear, etc.)
        system_audio_devices = self.recorder.get_system_audio_devices()
        self.system_audio_combo.clear()
        
        if system_audio_devices:
            for device in system_audio_devices:
                self.system_audio_combo.addItem(device['name'])
            self.log(f"Detected {len(system_audio_devices)} system audio device(s)")
        else:
            self.system_audio_combo.addItem("No system audio - enable Stereo Mix")
            self.system_audio_enabled.setChecked(False)
            self.log("No system audio devices found - enable Stereo Mix in Windows")
        
        # Load microphone devices
        mic_devices = self.recorder.get_microphone_devices()
        self.mic_audio_combo.clear()
        
        if mic_devices:
            for device in mic_devices:
                self.mic_audio_combo.addItem(device['name'])
            self.log(f"Detected {len(mic_devices)} microphone device(s)")
        else:
            self.mic_audio_combo.addItem("No microphones found")
            self.log("No microphone devices found")
        
    def on_system_audio_changed(self, index):
        """Handle system audio device selection change"""
        if self.recorder.set_system_audio_device(index):
            device_name = self.system_audio_combo.currentText()
            self.log(f"Selected system audio device: {device_name}")
    
    def on_mic_audio_changed(self, index):
        """Handle microphone device selection change"""
        if self.recorder.set_microphone_device(index):
            device_name = self.mic_audio_combo.currentText()
            self.log(f"Selected microphone device: {device_name}")
        
    def on_monitor_changed(self, index):
        """Handle monitor selection change"""
        if self.recorder.set_monitor(index):
            monitor_name = self.recorder.get_monitors()[index]['name']
            self.log(f"Selected monitor: {monitor_name}")
        
    def setup_timer(self):
        """Setup timer to update UI every second"""
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_status)
        self.timer.start(1000)
        
    def setup_hotkey(self):
        """Setup F9 hotkey for saving clips"""
        try:
            keyboard.add_hotkey('f9', self.save_clip)
            self.log("F9 hotkey registered successfully")
        except Exception as e:
            self.log(f"Could not register F9 hotkey: {e}")
            
    def toggle_recording(self):
        """Start or stop recording"""
        if not self.recorder.recording:
            if self.recorder.start_recording(clear_buffer=True):  # Clear buffer on manual start
                self.start_btn.setText("Stop Recording")
                self.log("Recording started")
            else:
                self.log("Failed to start recording")
        else:
            self.recorder.stop_recording()
            self.start_btn.setText("Start Recording")
            self.log("Recording stopped")
            
    def save_clip(self):
        """Save current buffer as a clip with force-terminate approach"""
        if self.recorder.saving:
            return
            
        self.log("Saving clip with force-terminate...")
        
        # Run save with force-terminate in separate thread
        import threading
        def save_and_cycle_thread():
            try:
                # Step 1: Force-terminate current recording to finalize current segment
                was_recording = self.recorder.recording
                if was_recording:
                    self.log("Force-terminating current recording...")
                    self.recorder.force_terminate_current_recording()
                    
                    # Wait for recording loop to process terminated segment and add to segments list
                    self.log("Waiting for segment to be processed...")
                    time.sleep(2)
                
                # Step 2: Save all available segments (now including the just-terminated one)
                self.log("Saving finalized segments...")
                output_file, message = self.recorder.save_clip()
                
                # Step 3: Restart recording
                if was_recording:
                    self.log("Save complete, restarting recording...")
                    self.recorder.start_recording(clear_buffer=True)
                    self.log("Recording restarted successfully")
                
                # Step 4: Update GUI from main thread
                from PySide6.QtCore import QTimer
                def update_gui():
                    if output_file:
                        self.log(f"Clip saved: {Path(output_file).name}")
                        self.refresh_clips()
                        QMessageBox.information(self, "Success", f"Clip saved: {Path(output_file).name}")
                    else:
                        self.log(f"Save failed: {message}")
                        QMessageBox.warning(self, "Error", message)
                
                QTimer.singleShot(0, update_gui)
                
            except Exception as e:
                def show_error():
                    self.log(f"Save error: {e}")
                    QMessageBox.warning(self, "Error", f"Save error: {e}")
                QTimer.singleShot(0, show_error)
        
        threading.Thread(target=save_and_cycle_thread, daemon=True).start()
            
    def update_status(self):
        """Update status labels"""
        info = self.recorder.get_buffer_info()
        
        if info['recording']:
            self.status_label.setText("Status: Recording...")
            self.status_label.setStyleSheet("color: green;")
        else:
            self.status_label.setText("Status: Stopped")
            self.status_label.setStyleSheet("color: red;")
            
        self.buffer_label.setText(f"Buffer: {info['seconds']} seconds ({info['segments']} segments)")
        self.monitor_status_label.setText(f"Monitor: {info.get('monitor', 'Unknown')}")
        
        # Update encoding info
        if hasattr(self.recorder, 'encoding_settings'):
            encoding_info = self.recorder.encoding_settings
            self.encoding_status_label.setText(f"Encoding: {encoding_info['name']} ({encoding_info['cpu_usage']})")
        
        # Update audio status
        audio_parts = []
        if self.mic_audio_enabled.isChecked():
            audio_parts.append("Microphone")
        if self.system_audio_enabled.isChecked() and info.get('system_audio') != 'Not available':
            audio_parts.append("System Audio")
        
        if audio_parts:
            self.audio_status_label.setText(f"Audio: {', '.join(audio_parts)}")
        else:
            self.audio_status_label.setText("Audio: Disabled")
        
    def refresh_clips(self):
        """Refresh the clips list"""
        self.clips_list.clear()
        clips = self.recorder.get_saved_clips()
        for clip in clips:
            self.clips_list.addItem(clip)
            
    def open_clips_folder(self):
        """Open the saved clips folder"""
        clips_path = Path("saved_clips").absolute()
        os.startfile(str(clips_path))
        
    def log(self, message):
        """Add message to log"""
        self.log_text.append(f"[{time.strftime('%H:%M:%S')}] {message}")
        
    def test_video_capture(self):
        """Test video capture from selected monitor"""
        try:
            self.test_video_btn.setText("Testing...")
            self.test_video_btn.setEnabled(False)
            
            # Test capture for 2 seconds
            result = self.recorder.test_video_capture()
            
            if result:
                self.log("✅ Video capture test successful")
                QMessageBox.information(self, "Video Test", "Video capture is working correctly!")
            else:
                self.log("❌ Video capture test failed")
                QMessageBox.warning(self, "Video Test", "Video capture test failed. Check monitor selection.")
                
        except Exception as e:
            self.log(f"❌ Video test error: {e}")
            QMessageBox.critical(self, "Video Test", f"Video test error: {e}")
        finally:
            self.test_video_btn.setText("Test Video")
            self.test_video_btn.setEnabled(True)
    
    def test_system_audio(self):
        """Test system audio capture"""
        try:
            self.test_system_audio_btn.setText("Testing...")
            self.test_system_audio_btn.setEnabled(False)
            
            result = self.recorder.test_system_audio()
            
            if result:
                self.log("✅ System audio test successful")
                QMessageBox.information(self, "System Audio Test", "System audio capture is working! Play some audio to verify.")
            else:
                self.log("❌ System audio test failed")
                QMessageBox.warning(self, "System Audio Test", "System audio test failed. Enable 'Stereo Mix' in Windows sound settings.")
                
        except Exception as e:
            self.log(f"❌ System audio test error: {e}")
            QMessageBox.critical(self, "System Audio Test", f"System audio test error: {e}")
        finally:
            self.test_system_audio_btn.setText("Test")
            self.test_system_audio_btn.setEnabled(True)
    
    def test_microphone(self):
        """Test microphone capture"""
        try:
            self.test_mic_btn.setText("Testing...")
            self.test_mic_btn.setEnabled(False)
            
            result = self.recorder.test_microphone()
            
            if result:
                self.log("✅ Microphone test successful")
                QMessageBox.information(self, "Microphone Test", "Microphone capture is working! Speak to verify.")
            else:
                self.log("❌ Microphone test failed")
                QMessageBox.warning(self, "Microphone Test", "Microphone test failed. Check device selection and permissions.")
                
        except Exception as e:
            self.log(f"❌ Microphone test error: {e}")
            QMessageBox.critical(self, "Microphone Test", f"Microphone test error: {e}")
        finally:
            self.test_mic_btn.setText("Test")
            self.test_mic_btn.setEnabled(True)

    def closeEvent(self, event):
        """Handle application close"""
        self.recorder.stop_recording()
        event.accept()

def main():
    app = QApplication(sys.argv)
    
    # Check if FFmpeg is available
    try:
        import subprocess
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        QMessageBox.critical(None, "FFmpeg Required", 
                           "FFmpeg is required but not found. Please install FFmpeg and add it to your PATH.")
        sys.exit(1)
    
    window = GameRecorderGUI()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    import time
    main()
