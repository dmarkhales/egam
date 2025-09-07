@echo off
title Game Recorder Installer
echo ========================================
echo    Game Recorder Installer
echo ========================================
echo.

:: Create installation directory
set INSTALL_DIR=%USERPROFILE%\GameRecorder
echo Creating installation directory: %INSTALL_DIR%
mkdir "%INSTALL_DIR%" 2>nul

:: Check if Python is installed
echo Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo Python not found. Installing Python...
    
    :: Download Python installer
    echo Downloading Python installer...
    powershell -Command "Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.5/python-3.11.5-amd64.exe' -OutFile '%INSTALL_DIR%\python_installer.exe'"
    
    :: Install Python
    echo Installing Python please wait...
    "%INSTALL_DIR%\python_installer.exe" /quiet InstallAllUsers=0 PrependPath=1 Include_test=0
    
    :: Wait for installation
    echo Waiting for Python installation to complete...
    timeout /t 30 /nobreak >nul
    
    :: Clean up
    del "%INSTALL_DIR%\python_installer.exe"
) else (
    echo Python found!
)

:: Install pip packages
echo Installing Python packages...
python -m pip install --upgrade pip
python -m pip install PySide6==6.6.0 keyboard==0.13.5 pyinstaller

:: Download FFmpeg
echo Installing FFmpeg...
powershell -Command "Invoke-WebRequest -Uri 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip' -OutFile '%INSTALL_DIR%\ffmpeg.zip'"

:: Extract FFmpeg
echo Extracting FFmpeg...
powershell -Command "Expand-Archive -Path '%INSTALL_DIR%\ffmpeg.zip' -DestinationPath '%INSTALL_DIR%' -Force"

:: Find and rename FFmpeg folder
for /d %%i in ("%INSTALL_DIR%\ffmpeg-*") do (
    move "%%i" "%INSTALL_DIR%\ffmpeg"
)

:: Clean up FFmpeg zip
del "%INSTALL_DIR%\ffmpeg.zip"

:: Copy recorder files
echo Installing Game Recorder files...
copy /Y "main.py" "%INSTALL_DIR%\"
copy /Y "recorder.py" "%INSTALL_DIR%\"
copy /Y "requirements.txt" "%INSTALL_DIR%\"

:: Create executable
echo Creating Game Recorder executable...
cd /d "%INSTALL_DIR%"
python -m PyInstaller --onefile --windowed --name GameRecorder main.py

:: Move executable
move "dist\GameRecorder.exe" "GameRecorder.exe"

:: Clean up build files
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
rmdir /s /q __pycache__ 2>nul
del GameRecorder.spec 2>nul

:: Create desktop shortcut
echo Creating desktop shortcut...
powershell -Command "$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%USERPROFILE%\Desktop\Game Recorder.lnk'); $Shortcut.TargetPath = '%INSTALL_DIR%\GameRecorder.exe'; $Shortcut.WorkingDirectory = '%INSTALL_DIR%'; $Shortcut.Save()"

echo.
echo ========================================
echo    Installation Complete!
echo ========================================
echo.
echo Game Recorder has been installed successfully!
echo Desktop shortcut: Game Recorder
echo Installation location: %INSTALL_DIR%
echo.
pause
