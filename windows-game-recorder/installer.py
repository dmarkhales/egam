#!/usr/bin/env python3
"""
Game Recorder All-in-One Installer
Automatically installs Python, FFmpeg, dependencies, and creates desktop shortcut
"""

import os
import sys
import subprocess
import urllib.request
import zipfile
import shutil
import winreg
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import tempfile

class GameRecorderInstaller:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Game Recorder Installer")
        self.root.geometry("500x400")
        self.root.resizable(False, False)
        
        self.install_dir = Path.home() / "GameRecorder"
        self.progress_var = tk.DoubleVar()
        self.status_var = tk.StringVar(value="Ready to install")
        
        self.setup_ui()
        
    def setup_ui(self):
        # Header
        header_frame = tk.Frame(self.root, bg="#2c3e50", height=80)
        header_frame.pack(fill="x")
        header_frame.pack_propagate(False)
        
        title_label = tk.Label(header_frame, text="Game Recorder Installer", 
                              font=("Arial", 18, "bold"), fg="white", bg="#2c3e50")
        title_label.pack(expand=True)
        
        # Main content
        content_frame = tk.Frame(self.root, padx=20, pady=20)
        content_frame.pack(fill="both", expand=True)
        
        # Description
        desc_text = """This installer will automatically set up everything needed for Game Recorder:

• Python runtime (if not installed)
• FFmpeg for video processing
• Required Python packages
• Desktop shortcut
• Audio capture setup

Installation directory: """ + str(self.install_dir)
        
        desc_label = tk.Label(content_frame, text=desc_text, justify="left", wraplength=450)
        desc_label.pack(pady=(0, 20))
        
        # Progress section
        progress_frame = tk.Frame(content_frame)
        progress_frame.pack(fill="x", pady=(0, 20))
        
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, 
                                           maximum=100, length=400)
        self.progress_bar.pack()
        
        self.status_label = tk.Label(progress_frame, textvariable=self.status_var)
        self.status_label.pack(pady=(5, 0))
        
        # Buttons
        button_frame = tk.Frame(content_frame)
        button_frame.pack(fill="x")
        
        self.install_btn = tk.Button(button_frame, text="Install Game Recorder", 
                                    command=self.start_installation, bg="#27ae60", fg="white",
                                    font=("Arial", 12, "bold"), height=2)
        self.install_btn.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        self.cancel_btn = tk.Button(button_frame, text="Cancel", command=self.root.quit,
                                   height=2)
        self.cancel_btn.pack(side="right")
        
    def update_progress(self, value, status):
        """Update progress bar and status"""
        self.progress_var.set(value)
        self.status_var.set(status)
        self.root.update()
        
    def start_installation(self):
        """Start installation in separate thread"""
        self.install_btn.config(state="disabled")
        self.cancel_btn.config(state="disabled")
        
        install_thread = threading.Thread(target=self.install_process)
        install_thread.daemon = True
        install_thread.start()
        
    def install_process(self):
        """Main installation process"""
        try:
            # Create installation directory
            self.update_progress(5, "Creating installation directory...")
            self.install_dir.mkdir(parents=True, exist_ok=True)
            
            # Check/Install Python
            self.update_progress(10, "Checking Python installation...")
            if not self.check_python():
                self.update_progress(15, "Installing Python...")
                self.install_python()
            
            # Install/Update pip
            self.update_progress(25, "Setting up Python package manager...")
            self.setup_pip()
            
            # Download and install FFmpeg
            self.update_progress(35, "Installing FFmpeg...")
            self.install_ffmpeg()
            
            # Copy recorder files
            self.update_progress(50, "Installing Game Recorder files...")
            self.install_recorder_files()
            
            # Install Python dependencies
            self.update_progress(65, "Installing Python dependencies...")
            self.install_dependencies()
            
            # Create executable
            self.update_progress(80, "Creating executable...")
            self.create_executable()
            
            # Create desktop shortcut
            self.update_progress(90, "Creating desktop shortcut...")
            self.create_shortcut()
            
            # Setup audio
            self.update_progress(95, "Configuring audio capture...")
            self.setup_audio()
            
            self.update_progress(100, "Installation complete!")
            
            # Success message
            messagebox.showinfo("Success", 
                              "Game Recorder installed successfully!\n\n"
                              "You can now launch it from your desktop shortcut.")
            
            self.root.quit()
            
        except Exception as e:
            messagebox.showerror("Installation Error", f"Installation failed: {str(e)}")
            self.install_btn.config(state="normal")
            self.cancel_btn.config(state="normal")
            
    def check_python(self):
        """Check if Python is installed and accessible"""
        try:
            # Try multiple Python commands
            for python_cmd in ["python", "py", "python3"]:
                try:
                    result = subprocess.run([python_cmd, "--version"], 
                                          capture_output=True, text=True, timeout=10)
                    if result.returncode == 0 and "Python 3." in result.stdout:
                        return True
                except:
                    continue
            return False
        except:
            return False
            
    def install_python(self):
        """Download and install Python"""
        python_url = "https://www.python.org/ftp/python/3.11.5/python-3.11.5-amd64.exe"
        python_installer = self.install_dir / "python_installer.exe"
        
        # Download Python installer
        self.update_progress(16, "Downloading Python installer...")
        urllib.request.urlretrieve(python_url, python_installer)
        
        # Install Python silently and wait for completion
        self.update_progress(20, "Installing Python (this may take a few minutes)...")
        result = subprocess.run([str(python_installer), "/quiet", "InstallAllUsers=0", 
                               "PrependPath=1", "Include_test=0"], 
                              timeout=300)  # 5 minute timeout
        
        if result.returncode != 0:
            raise Exception("Python installation failed")
            
        # Clean up
        python_installer.unlink()
        
        # Verify Python installation
        import time
        time.sleep(2)  # Give system time to update PATH
        if not self.check_python():
            raise Exception("Python installation verification failed")
        
    def setup_pip(self):
        """Ensure pip is available and updated"""
        subprocess.run([sys.executable, "-m", "ensurepip", "--upgrade"], 
                      capture_output=True)
        subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"], 
                      capture_output=True)
                      
    def install_ffmpeg(self):
        """Download and install FFmpeg"""
        ffmpeg_url = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
        ffmpeg_zip = self.install_dir / "ffmpeg.zip"
        ffmpeg_dir = self.install_dir / "ffmpeg"
        
        # Download FFmpeg
        urllib.request.urlretrieve(ffmpeg_url, ffmpeg_zip)
        
        # Extract FFmpeg
        with zipfile.ZipFile(ffmpeg_zip, 'r') as zip_ref:
            zip_ref.extractall(self.install_dir)
            
        # Find extracted folder and rename
        for item in self.install_dir.iterdir():
            if item.is_dir() and item.name.startswith("ffmpeg-"):
                item.rename(ffmpeg_dir)
                break
                
        # Add to PATH
        self.add_to_path(str(ffmpeg_dir / "bin"))
        
        # Clean up
        ffmpeg_zip.unlink()
        
    def install_recorder_files(self):
        """Copy recorder files to installation directory"""
        # Copy main files (assuming they're in the same directory as installer)
        source_dir = Path(__file__).parent
        
        files_to_copy = ["main.py", "recorder.py", "requirements.txt"]
        
        for file_name in files_to_copy:
            source_file = source_dir / file_name
            if source_file.exists():
                shutil.copy2(source_file, self.install_dir / file_name)
                
    def install_dependencies(self):
        """Install Python dependencies"""
        requirements_file = self.install_dir / "requirements.txt"
        if requirements_file.exists():
            subprocess.run([sys.executable, "-m", "pip", "install", "-r", 
                           str(requirements_file)], check=True)
            
    def create_executable(self):
        """Create executable using PyInstaller"""
        # Install PyInstaller
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], 
                      capture_output=True)
        
        # Create executable
        main_py = self.install_dir / "main.py"
        subprocess.run([sys.executable, "-m", "PyInstaller", "--onefile", 
                       "--windowed", "--name", "GameRecorder", str(main_py)], 
                      cwd=str(self.install_dir), capture_output=True)
        
        # Move executable to main directory
        exe_source = self.install_dir / "dist" / "GameRecorder.exe"
        exe_dest = self.install_dir / "GameRecorder.exe"
        if exe_source.exists():
            shutil.move(str(exe_source), str(exe_dest))
            
        # Clean up build files
        for cleanup_dir in ["build", "dist", "__pycache__"]:
            cleanup_path = self.install_dir / cleanup_dir
            if cleanup_path.exists():
                shutil.rmtree(cleanup_path)
                
    def create_shortcut(self):
        """Create desktop shortcut"""
        desktop = Path.home() / "Desktop"
        shortcut_path = desktop / "Game Recorder.lnk"
        exe_path = self.install_dir / "GameRecorder.exe"
        
        # Create shortcut using Windows COM
        import win32com.client
        shell = win32com.client.Dispatch("WScript.Shell")
        shortcut = shell.CreateShortCut(str(shortcut_path))
        shortcut.Targetpath = str(exe_path)
        shortcut.WorkingDirectory = str(self.install_dir)
        shortcut.IconLocation = str(exe_path)
        shortcut.save()
        
    def setup_audio(self):
        """Configure audio capture settings"""
        # This would enable Stereo Mix or provide instructions
        # For now, just create a help file
        help_text = """Audio Setup Instructions:

1. Right-click the speaker icon in your system tray
2. Select "Open Sound settings"
3. Click "Sound Control Panel"
4. Go to the "Recording" tab
5. Right-click and select "Show Disabled Devices"
6. Enable "Stereo Mix" if available
7. Set it as the default recording device

If Stereo Mix is not available, you may need to:
- Install virtual audio cable software
- Use OBS Virtual Audio Cable
- Check your audio driver settings
"""
        
        help_file = self.install_dir / "Audio_Setup_Help.txt"
        help_file.write_text(help_text)
        
    def add_to_path(self, path):
        """Add directory to system PATH"""
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, 
                               winreg.KEY_ALL_ACCESS) as key:
                current_path, _ = winreg.QueryValueEx(key, "PATH")
                if path not in current_path:
                    new_path = current_path + ";" + path
                    winreg.SetValueEx(key, "PATH", 0, winreg.REG_EXPAND_SZ, new_path)
        except:
            pass  # Ignore errors, FFmpeg will still work from local directory
            
    def run(self):
        """Run the installer GUI"""
        self.root.mainloop()

if __name__ == "__main__":
    # Check if running on Windows
    if sys.platform != "win32":
        print("This installer is designed for Windows only.")
        sys.exit(1)
        
    installer = GameRecorderInstaller()
    installer.run()
