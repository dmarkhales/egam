#!/usr/bin/env python3
import subprocess
import time
from pathlib import Path

def test_simple_recording():
    """Test a simple 10-second recording to verify encoding works"""
    
    ffmpeg_path = Path.cwd() / "ffmpeg" / "bin" / "ffmpeg.exe"
    output_file = Path.cwd() / "test_recording.mp4"
    
    # Simple 10-second recording with CPU encoding and scaling
    cmd = [
        str(ffmpeg_path), '-y',
        '-f', 'gdigrab',
        '-framerate', '30',
        '-i', 'desktop',
        '-vf', 'scale=1920:1080',  # Scale to standard resolution
        '-c:v', 'libx264',
        '-preset', 'ultrafast',
        '-crf', '18',
        '-t', '10',  # 10 seconds only
        '-an',  # No audio
        str(output_file)
    ]
    
    print("Starting 10-second test recording...")
    print(f"Command: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if output_file.exists():
            file_size = output_file.stat().st_size
            print(f"Recording completed. File size: {file_size} bytes")
            
            if file_size > 100000:  # Should be at least 100KB for 10 seconds
                print("SUCCESS: File size looks good!")
                return True
            else:
                print("ERROR: File size too small")
                print(f"FFmpeg stderr: {result.stderr}")
                return False
        else:
            print("ERROR: Output file not created")
            print(f"FFmpeg stderr: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"ERROR: {e}")
        return False

if __name__ == "__main__":
    test_simple_recording()
