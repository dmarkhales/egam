#!/usr/bin/env python3
"""
Build script to create the GameRecorderInstaller.exe
Run this on Windows to create the distributable installer
"""

import subprocess
import sys
import os
from pathlib import Path

def build_installer():
    """Build the installer executable"""
    print("Building Game Recorder Installer...")
    
    # Install PyInstaller if not available
    try:
        import PyInstaller
    except ImportError:
        print("Installing PyInstaller...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)
    
    # Install additional dependencies for installer
    print("Installing build dependencies...")
    subprocess.run([sys.executable, "-m", "pip", "install", "pywin32"], check=True)
    
    # Build the installer
    print("Creating installer executable...")
    
    # PyInstaller command
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",                    # Single executable
        "--windowed",                   # No console window
        "--name", "GameRecorderInstaller",
        "--icon", "NONE",              # No icon for now
        "--add-data", "main.py;.",     # Include main.py
        "--add-data", "recorder.py;.", # Include recorder.py
        "--add-data", "requirements.txt;.", # Include requirements.txt
        "installer.py"
    ]
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("Build successful!")
        
        # Check if executable was created
        exe_path = Path("dist") / "GameRecorderInstaller.exe"
        if exe_path.exists():
            print(f"Installer created: {exe_path.absolute()}")
            print(f"File size: {exe_path.stat().st_size / 1024 / 1024:.1f} MB")
            print("\nYou can now distribute GameRecorderInstaller.exe")
            print("Users just need to download and run it - no other setup required!")
        else:
            print("Error: Executable not found in dist folder")
            
    except subprocess.CalledProcessError as e:
        print(f"Build failed: {e}")
        print(f"Error output: {e.stderr}")
        return False
        
    return True

def clean_build():
    """Clean build artifacts"""
    import shutil
    
    for cleanup_dir in ["build", "dist", "__pycache__"]:
        if Path(cleanup_dir).exists():
            shutil.rmtree(cleanup_dir)
            print(f"Cleaned {cleanup_dir}")
    
    # Remove .spec file
    spec_file = Path("GameRecorderInstaller.spec")
    if spec_file.exists():
        spec_file.unlink()
        print("Cleaned .spec file")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "clean":
        clean_build()
    else:
        if build_installer():
            print("\n" + "="*50)
            print("BUILD COMPLETE!")
            print("="*50)
            print("Next steps:")
            print("1. Test GameRecorderInstaller.exe on a clean Windows system")
            print("2. Upload to your website/platform for users to download")
            print("3. Users download and run - everything installs automatically!")
        else:
            print("Build failed. Check error messages above.")
