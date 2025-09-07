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

### 2025-09-07 17:42 - All-in-One Installer Created
**Files Created:**
- `installer.py` - Complete GUI installer that handles everything automatically
  - Downloads and installs Python (if needed)
  - Downloads and installs FFmpeg
  - Installs Python dependencies (PySide6, keyboard)
  - Creates Game Recorder executable using PyInstaller
  - Creates desktop shortcut
  - Configures audio capture settings
  - Professional installer GUI with progress tracking
- `build_installer.py` - Script to package installer as distributable .exe
  - Uses PyInstaller to create single executable
  - Includes all necessary files
  - Creates GameRecorderInstaller.exe for distribution

**User Experience:**
1. Download `GameRecorderInstaller.exe` (single file)
2. Double-click to run installer
3. Click "Install Game Recorder" button
4. Installer automatically handles all technical setup
5. Desktop shortcut appears when complete
6. Click shortcut to start recording games

**Technical Features:**
- Automatic Python runtime installation
- FFmpeg download and PATH configuration
- PyInstaller executable creation
- Windows registry PATH updates
- Desktop shortcut creation with proper icons
- Audio setup guidance and help files
- Error handling and progress tracking

### 2025-09-07 19:17 - Testing Results and Audio Fix Needed
**Testing Progress:**
- ✅ Installer batch file created and ran successfully
- ✅ Python installation worked (3.13.7 detected)
- ✅ PyInstaller created GameRecorder.exe successfully
- ✅ FFmpeg downloaded and extracted properly
- ✅ Game Recorder GUI launches successfully
- ❌ Recording fails - FFmpeg windows opening/closing rapidly
- ❌ Buffer counter not increasing

**Issue Identified:** Audio capture configuration
- FFmpeg command using `audio=virtual-audio-capturer` which doesn't exist
- Need to detect actual Windows audio devices
- Windows audio device names are system-specific

**Immediate Fix Needed:**
- Update recorder.py to detect available audio devices
- Provide fallback options for audio capture
- Add better error handling for FFmpeg failures

## Next Steps
1. Rebuild installer with fix: `py build_installer.py`
2. Test updated installer
3. Verify Python installation completes properly before continuing

## Notes
- Remember to update this log with every code change
- Focus on minimal viable prototype first
- Performance testing crucial for gaming use
- Audio capture may need device-specific configuration
