# Windows Game Recorder

A 90-second loop recording system for gamers to capture and save amazing gameplay moments.

## Features

- **90-Second Buffer**: Continuously records the last 90 seconds of gameplay
- **Hotkey Capture**: Press F9 to save the current buffer as a clip
- **Professional GUI**: Clean interface built with PySide6
- **Windows Optimized**: Uses native Windows screen and audio capture
- **Clip Management**: View and organize saved clips

## Requirements

### System Requirements
- Windows 10/11
- Python 3.8+
- FFmpeg (for video processing)

### Audio Setup
The recorder captures system audio. For best results:
- Use "Stereo Mix" or install virtual audio cable software
- Or use OBS Virtual Camera/Audio for more advanced setups

## Installation

### 1. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 2. Install FFmpeg
Download FFmpeg from https://ffmpeg.org/download.html and add to PATH, or:
```bash
# Using chocolatey
choco install ffmpeg

# Using winget
winget install FFmpeg
```

### 3. Run the Application
```bash
python main.py
```

## Usage

1. **Start Recording**: Click "Start Recording" to begin the 90-second buffer
2. **Save Clips**: Press F9 or click "Save Clip" when something amazing happens
3. **View Clips**: Saved clips appear in the list and are stored in `saved_clips/` folder
4. **Settings**: Adjust resolution in the settings panel

## Hotkeys

- **F9**: Save current 90-second buffer as a clip

## Troubleshooting

### No Audio Captured
- Enable "Stereo Mix" in Windows sound settings
- Or install virtual audio cable software
- Check audio device names in Windows Device Manager

### FFmpeg Not Found
- Ensure FFmpeg is installed and added to system PATH
- Restart command prompt/application after installing FFmpeg

### Performance Issues
- Lower resolution in settings
- Close unnecessary applications
- Ensure adequate disk space for temp files

## File Structure

```
windows-game-recorder/
├── main.py              # Main GUI application
├── recorder.py          # Core recording logic
├── requirements.txt     # Python dependencies
├── temp_segments/       # Temporary recording segments (auto-created)
└── saved_clips/         # Your saved clips (auto-created)
```

## Development

This is a prototype for a larger gaming social media platform. Future features:
- Cloud upload integration
- Social sharing features
- Advanced editing tools
- Mobile companion app

## License

MIT License - See project repository for details.
