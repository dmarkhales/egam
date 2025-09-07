# Windows Game Recorder - Project Log

## Project Overview
Gaming social media platform with 90-second loop recording system for Windows.

## Key Decisions Made

### 2025-09-07 - Initial Architecture Decisions
- **Platform Focus**: Windows OS (user runs WSL but targeting Windows gamers)
- **Capture Method**: OS-level screen/audio capture (no game API integration)
- **Recording Approach**: FFmpeg with Windows capture (`gdigrab` for screen, `dshow` for audio)
- **GUI Framework**: PySide6 (LGPL license, commercial-friendly)
- **Development Strategy**: Start with FFmpeg for efficiency, prototype quickly
- **Distribution**: Eventually package as standalone .exe

### Technical Stack
- **Backend**: Python + FFmpeg
- **GUI**: PySide6 (Qt for Python)
- **Screen Capture**: FFmpeg gdigrab
- **Audio Capture**: FFmpeg dshow
- **Hotkey System**: Windows global hotkeys
- **Buffer**: 90-second circular buffer (18 x 5-second segments)

### Project Structure
```
windows-game-recorder/
├── project_log.md          # This file - tracks all decisions/updates
├── main.py                 # Main GUI application
├── recorder.py             # Core recording logic
├── requirements.txt        # Python dependencies
└── README.md              # Setup instructions
```

## Code Updates Log

### 2025-09-07 17:35 - Initial Code Creation
**Files Created:**
- `requirements.txt` - Added PySide6==6.6.0 and keyboard==0.13.5
- `recorder.py` - Core recording logic with WindowsGameRecorder class
  - FFmpeg Windows capture (gdigrab for screen, dshow for audio)
  - Circular buffer with 5-second segments
  - Save clip functionality with concat
  - Buffer status tracking
- `main.py` - PySide6 GUI application
  - Status display and controls
  - Settings panel with resolution selection
  - Saved clips list with refresh/open folder
  - F9 hotkey support
  - Real-time status updates
  - Log panel for debugging

**Key Features Implemented:**
- 90-second circular buffer recording
- F9 hotkey to save clips
- Windows-specific screen/audio capture
- Professional GUI with PySide6
- Real-time buffer status display
- Saved clips management

### 2025-09-07 17:36 - Documentation Added
**Files Created:**
- `README.md` - Complete setup and usage instructions
  - Installation steps for Python dependencies and FFmpeg
  - Audio setup guidance (Stereo Mix, virtual audio cables)
  - Usage instructions and hotkey reference
  - Troubleshooting section for common issues
  - File structure documentation

## Next Steps
1. ✅ Create README.md with setup instructions
2. Test on Windows system
3. Handle audio device detection automatically
4. Add error handling for missing FFmpeg
5. Performance optimization testing
6. Package as standalone .exe for distribution

## Notes
- Remember to update this log with every code change
- Focus on minimal viable prototype first
- Performance testing crucial for gaming use
- Audio capture may need device-specific configuration
