# WASAPI System Audio Setup

## Install PyAudioWPatch for System Audio Capture

Run this command in Windows (not WSL):

```cmd
pip install pyaudiowpatch
```

## What This Enables

- **True system audio capture** - Records exactly what you hear through headphones
- **WASAPI loopback devices** - Shows "Headphones (Shure MV7+) - WASAPI Loopback" in dropdown
- **Perfect audio sync** - Both microphone and system audio in recordings

## How It Works

1. **PyAudioWPatch** detects WASAPI loopback devices automatically
2. **Fallback support** - Uses regular PyAudio if PyAudioWPatch unavailable
3. **Smart detection** - Code automatically uses the best available method

## Expected Result

After installation, your system audio dropdown should show:
- `Headphones (Shure MV7+) (WASAPI Loopback)` ✅
- Instead of: `Microsoft Sound Mapper` ❌

## Test Steps

1. Install PyAudioWPatch on Windows
2. Run the game recorder
3. Select WASAPI loopback device from system audio dropdown
4. Test system audio - should capture game/music audio perfectly
5. Record with both microphone + system audio
