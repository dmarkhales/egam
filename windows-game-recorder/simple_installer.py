#!/usr/bin/env python3
"""
Simplified Game Recorder Installer
Uses batch script approach to avoid Python embedding issues
"""

import os
import sys
from pathlib import Path

def create_installer_batch():
    """Create a batch file installer that handles everything"""
    
    batch_content = '''@echo off
title Game Recorder Installer
echo ========================================
echo    Game Recorder Installer
echo ========================================
echo.

:: Create installation directory
set INSTALL_DIR=%USERPROFILE%\\GameRecorder
echo Creating installation directory...
mkdir "%INSTALL_DIR%" 2>nul

:: Check if Python is installed
echo Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Python not found. Installing Python...
    
    :: Download Python installer
    echo Downloading Python installer...
    powershell -Command "Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.5/python-3.11.5-amd64.exe' -OutFile '%INSTALL_DIR%\\python_installer.exe'"
    
    :: Install Python
    echo Installing Python (please wait)...
    "%INSTALL_DIR%\\python_installer.exe" /quiet InstallAllUsers=0 PrependPath=1 Include_test=0
    
    :: Wait for installation
    timeout /t 30 /nobreak >nul
    
    :: Clean up
    del "%INSTALL_DIR%\\python_installer.exe"
    
    :: Refresh environment
    call refreshenv 2>nul
)

:: Install pip packages
echo Installing Python packages...
python -m pip install --upgrade pip
python -m pip install PySide6==6.6.0 keyboard==0.13.5 pyinstaller

:: Download FFmpeg
echo Installing FFmpeg...
powershell -Command "Invoke-WebRequest -Uri 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip' -OutFile '%INSTALL_DIR%\\ffmpeg.zip'"

:: Extract FFmpeg
echo Extracting FFmpeg...
powershell -Command "Expand-Archive -Path '%INSTALL_DIR%\\ffmpeg.zip' -DestinationPath '%INSTALL_DIR%' -Force"

:: Find and rename FFmpeg folder
for /d %%i in ("%INSTALL_DIR%\\ffmpeg-*") do (
    move "%%i" "%INSTALL_DIR%\\ffmpeg"
)

:: Clean up FFmpeg zip
del "%INSTALL_DIR%\\ffmpeg.zip"

:: Copy recorder files
echo Installing Game Recorder files...
copy /Y "main.py" "%INSTALL_DIR%\\"
copy /Y "recorder.py" "%INSTALL_DIR%\\"
copy /Y "requirements.txt" "%INSTALL_DIR%\\"

:: Create executable
echo Creating Game Recorder executable...
cd /d "%INSTALL_DIR%"
python -m PyInstaller --onefile --windowed --name GameRecorder main.py

:: Move executable
move "dist\\GameRecorder.exe" "GameRecorder.exe"

:: Clean up build files
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
rmdir /s /q __pycache__ 2>nul
del GameRecorder.spec 2>nul

:: Create desktop shortcut
echo Creating desktop shortcut...
powershell -Command "$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%USERPROFILE%\\Desktop\\Game Recorder.lnk'); $Shortcut.TargetPath = '%INSTALL_DIR%\\GameRecorder.exe'; $Shortcut.WorkingDirectory = '%INSTALL_DIR%'; $Shortcut.Save()"

:: Add FFmpeg to PATH for current session
set PATH=%PATH%;%INSTALL_DIR%\\ffmpeg\\bin

:: Create audio setup help
echo Creating audio setup help...
echo Audio Setup Instructions: > "%INSTALL_DIR%\\Audio_Setup_Help.txt"
echo. >> "%INSTALL_DIR%\\Audio_Setup_Help.txt"
echo 1. Right-click the speaker icon in your system tray >> "%INSTALL_DIR%\\Audio_Setup_Help.txt"
echo 2. Select "Open Sound settings" >> "%INSTALL_DIR%\\Audio_Setup_Help.txt"
echo 3. Click "Sound Control Panel" >> "%INSTALL_DIR%\\Audio_Setup_Help.txt"
echo 4. Go to the "Recording" tab >> "%INSTALL_DIR%\\Audio_Setup_Help.txt"
echo 5. Right-click and select "Show Disabled Devices" >> "%INSTALL_DIR%\\Audio_Setup_Help.txt"
echo 6. Enable "Stereo Mix" if available >> "%INSTALL_DIR%\\Audio_Setup_Help.txt"
echo 7. Set it as the default recording device >> "%INSTALL_DIR%\\Audio_Setup_Help.txt"

echo.
echo ========================================
echo    Installation Complete!
echo ========================================
echo.
echo Game Recorder has been installed successfully!
echo You can now launch it from your desktop shortcut.
echo.
echo Installation location: %INSTALL_DIR%
echo.
pause
'''

    # Write batch file
    batch_file = Path("GameRecorderInstaller.bat")
    batch_file.write_text(batch_content)
    
    print("Created GameRecorderInstaller.bat")
    print("This is a simpler installer that avoids Python embedding issues.")
    print("Users can download and run the .bat file directly.")
    
    return batch_file

def create_exe_from_batch():
    """Convert batch file to exe using built-in Windows tools"""
    
    # Create a simple wrapper script
    wrapper_content = '''
import subprocess
import sys
import os
from pathlib import Path

def main():
    # Get the directory where this exe is located
    if getattr(sys, 'frozen', False):
        exe_dir = Path(sys.executable).parent
    else:
        exe_dir = Path(__file__).parent
    
    batch_file = exe_dir / "installer.bat"
    
    if not batch_file.exists():
        print("Error: installer.bat not found!")
        input("Press Enter to exit...")
        return
    
    # Run the batch file
    try:
        subprocess.run([str(batch_file)], shell=True, check=True)
    except Exception as e:
        print(f"Installation error: {e}")
        input("Press Enter to exit...")

if __name__ == "__main__":
    main()
'''
    
    wrapper_file = Path("installer_wrapper.py")
    wrapper_file.write_text(wrapper_content)
    
    print("Created installer_wrapper.py")
    print("Run: pyinstaller --onefile --add-data 'GameRecorderInstaller.bat;.' installer_wrapper.py")

if __name__ == "__main__":
    print("Creating simplified installer...")
    
    # Create batch installer
    batch_file = create_installer_batch()
    
    print(f"\\nSimplified installer created: {batch_file}")
    print("\\nThis installer:")
    print("- Doesn't require embedded Python")
    print("- Uses Windows batch commands")
    print("- Downloads and installs everything automatically")
    print("- Creates desktop shortcut")
    print("\\nUsers can run GameRecorderInstaller.bat directly!")
