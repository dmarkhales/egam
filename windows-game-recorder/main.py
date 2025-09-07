import sys
import os
from pathlib import Path
from PySide6.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                               QWidget, QPushButton, QLabel, QListWidget, QComboBox,
                               QMessageBox, QGroupBox, QTextEdit)
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QFont
import keyboard
from recorder import WindowsGameRecorder

class GameRecorderGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.recorder = WindowsGameRecorder()
        self.setup_ui()
        self.setup_timer()
        self.setup_hotkey()
        
    def setup_ui(self):
        self.setWindowTitle("Windows Game Recorder")
        self.setGeometry(100, 100, 500, 600)
        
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
        settings_group = QGroupBox("Settings")
        settings_layout = QVBoxLayout(settings_group)
        
        resolution_layout = QHBoxLayout()
        resolution_layout.addWidget(QLabel("Resolution:"))
        self.resolution_combo = QComboBox()
        self.resolution_combo.addItems(["1920x1080", "1280x720", "1366x768", "2560x1440"])
        resolution_layout.addWidget(self.resolution_combo)
        resolution_layout.addStretch()
        settings_layout.addLayout(resolution_layout)
        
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
        
    def setup_timer(self):
        """Setup timer to update UI every second"""
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_status)
        self.timer.start(1000)  # Update every second
        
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
        os.startfile(str(clips_path))  # Windows-specific
        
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
