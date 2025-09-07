import sys
import os
from pathlib import Path
from PySide6.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                               QWidget, QPushButton, QLabel, QListWidget, QComboBox,
                               QMessageBox, QGroupBox, QTextEdit, QProgressBar)
from PySide6.QtCore import QTimer, Qt, QThread, Signal
from PySide6.QtGui import QFont
import keyboard
import time
from recorder import WindowsGameRecorder
from device_detector import WindowsDeviceDetector

class DeviceDetectionThread(QThread):
    devices_detected = Signal(dict)
    
    def run(self):
        detector = WindowsDeviceDetector()
        devices = detector.detect_all_devices()
        self.devices_detected.emit(devices)

class GameRecorderGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.recorder = WindowsGameRecorder()
        self.device_detector = WindowsDeviceDetector()
        self.devices = {'audio_inputs': [], 'audio_outputs': [], 'video_sources': []}
        
        self.setup_ui()
        self.setup_timer()
        self.setup_hotkey()
        self.detect_devices()
        
    def setup_ui(self):
        self.setWindowTitle("Windows Game Recorder")
        self.setGeometry(100, 100, 600, 700)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        # Status section
        status_group = QGroupBox("Status")
        status_layout = QVBoxLayout(status_group)
        
        self.status_label = QLabel("Status: Stopped")
        self.status_label.setFont(QFont("Arial", 12, QFont.Bold))
        status_layout.addWidget(self.status_label)
        
        self.buffer_label = QLabel("Buffer: 0 seconds")
        status_layout.addWidget(self.buffer_label)
        
        layout.addWidget(status_group)
        
        # Device Settings section
        device_group = QGroupBox("Device Settings")
        device_layout = QVBoxLayout(device_group)
        
        # Detection progress
        self.detection_progress = QProgressBar()
        self.detection_progress.setVisible(False)
        device_layout.addWidget(self.detection_progress)
        
        self.detection_label = QLabel("Detecting devices...")
        self.detection_label.setVisible(False)
        device_layout.addWidget(self.detection_label)
        
        # Audio Input
        audio_input_layout = QHBoxLayout()
        audio_input_layout.addWidget(QLabel("Audio Input:"))
        self.audio_input_combo = QComboBox()
        audio_input_layout.addWidget(self.audio_input_combo)
        self.test_input_btn = QPushButton("Test")
        self.test_input_btn.clicked.connect(self.test_audio_input)
        audio_input_layout.addWidget(self.test_input_btn)
        device_layout.addLayout(audio_input_layout)
        
        # Audio Output
        audio_output_layout = QHBoxLayout()
        audio_output_layout.addWidget(QLabel("Audio Output:"))
        self.audio_output_combo = QComboBox()
        audio_output_layout.addWidget(self.audio_output_combo)
        self.test_output_btn = QPushButton("Test")
        self.test_output_btn.clicked.connect(self.test_audio_output)
        audio_output_layout.addWidget(self.test_output_btn)
        device_layout.addLayout(audio_output_layout)
        
        # Video Source
        video_layout = QHBoxLayout()
        video_layout.addWidget(QLabel("Video Source:"))
        self.video_combo = QComboBox()
        video_layout.addWidget(self.video_combo)
        self.test_video_btn = QPushButton("Test")
        self.test_video_btn.clicked.connect(self.test_video_source)
        video_layout.addWidget(self.test_video_btn)
        device_layout.addLayout(video_layout)
        
        # Save settings button
        self.save_settings_btn = QPushButton("Save Device Settings")
        self.save_settings_btn.clicked.connect(self.save_device_settings)
        device_layout.addWidget(self.save_settings_btn)
        
        layout.addWidget(device_group)
        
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
        
    def detect_devices(self):
        """Start device detection in background thread"""
        self.detection_progress.setVisible(True)
        self.detection_label.setVisible(True)
        self.detection_progress.setRange(0, 0)  # Indeterminate progress
        
        self.detection_thread = DeviceDetectionThread()
        self.detection_thread.devices_detected.connect(self.on_devices_detected)
        self.detection_thread.start()
        
    def on_devices_detected(self, devices):
        """Handle detected devices"""
        self.devices = devices
        
        # Populate combo boxes
        self.audio_input_combo.clear()
        self.audio_input_combo.addItems(devices['audio_inputs'] + ["No Audio"])
        
        self.audio_output_combo.clear()
        self.audio_output_combo.addItems(devices['audio_outputs'] + ["No Audio"])
        
        self.video_combo.clear()
        self.video_combo.addItems(devices['video_sources'])
        
        # Load saved settings
        settings = self.device_detector.load_settings()
        self.set_combo_selection(self.audio_input_combo, settings.get('audio_input', 'No Audio'))
        self.set_combo_selection(self.audio_output_combo, settings.get('audio_output', 'No Audio'))
        self.set_combo_selection(self.video_combo, settings.get('video_source', 'Desktop (Primary Monitor)'))
        
        # Hide detection progress
        self.detection_progress.setVisible(False)
        self.detection_label.setVisible(False)
        
        self.log(f"Detected {len(devices['audio_inputs'])} audio inputs, {len(devices['audio_outputs'])} audio outputs")
        
    def set_combo_selection(self, combo, value):
        """Set combo box selection if value exists"""
        index = combo.findText(value)
        if index >= 0:
            combo.setCurrentIndex(index)
            
    def test_audio_input(self):
        """Test selected audio input device"""
        device = self.audio_input_combo.currentText()
        if device == "No Audio":
            self.log("Audio input disabled")
            return
            
        self.log(f"Testing audio input: {device}")
        if self.device_detector.test_audio_device(device, 'input'):
            self.log("✓ Audio input test successful")
            QMessageBox.information(self, "Test Result", f"Audio input '{device}' works!")
        else:
            self.log("✗ Audio input test failed")
            QMessageBox.warning(self, "Test Result", f"Audio input '{device}' failed test")
            
    def test_audio_output(self):
        """Test selected audio output device"""
        device = self.audio_output_combo.currentText()
        if device == "No Audio":
            self.log("Audio output disabled")
            return
            
        self.log(f"Testing audio output: {device}")
        if self.device_detector.test_audio_device(device, 'output'):
            self.log("✓ Audio output test successful")
            QMessageBox.information(self, "Test Result", f"Audio output '{device}' works!")
        else:
            self.log("✗ Audio output test failed")
            QMessageBox.warning(self, "Test Result", f"Audio output '{device}' failed test")
            
    def test_video_source(self):
        """Test selected video source"""
        source = self.video_combo.currentText()
        self.log(f"Testing video source: {source}")
        if self.device_detector.test_video_source(source):
            self.log("✓ Video source test successful")
            QMessageBox.information(self, "Test Result", f"Video source '{source}' works!")
        else:
            self.log("✗ Video source test failed")
            QMessageBox.warning(self, "Test Result", f"Video source '{source}' failed test")
            
    def save_device_settings(self):
        """Save current device selections"""
        audio_input = self.audio_input_combo.currentText()
        audio_output = self.audio_output_combo.currentText()
        video_source = self.video_combo.currentText()
        
        if self.device_detector.save_settings(audio_input, audio_output, video_source):
            self.log("Device settings saved")
            QMessageBox.information(self, "Settings", "Device settings saved successfully!")
        else:
            self.log("Failed to save device settings")
            QMessageBox.warning(self, "Settings", "Failed to save device settings")
        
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
            # Update recorder with selected devices
            audio_input = self.audio_input_combo.currentText()
            audio_output = self.audio_output_combo.currentText()
            
            # Set audio device for recorder
            if audio_output != "No Audio":
                self.recorder.audio_device = audio_output
            else:
                self.recorder.audio_device = None
                
            if self.recorder.start_recording():
                self.start_btn.setText("Stop Recording")
                self.log("Recording started")
            else:
                self.log("Failed to start recording")
        else:
            self.recorder.stop_recording()
            self.start_btn.setText("Start Recording")
            self.log("Recording stopped")
            
    def save_clip(self):
        """Save current buffer as a clip"""
        self.log("Saving clip...")
        output_file, message = self.recorder.save_clip()
        
        if output_file:
            self.log(f"Clip saved: {Path(output_file).name}")
            self.refresh_clips()
            QMessageBox.information(self, "Success", f"Clip saved: {Path(output_file).name}")
        else:
            self.log(f"Save failed: {message}")
            QMessageBox.warning(self, "Error", message)
            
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
