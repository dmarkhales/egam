#!/usr/bin/env python3
"""Test PyAudioWPatch WASAPI functionality"""

try:
    import pyaudiowpatch as pyaudio_wpatch
    print("✅ PyAudioWPatch imported successfully")
    
    p = pyaudio_wpatch.PyAudio()
    print("✅ PyAudioWPatch initialized")
    
    # Test if get_wasapi_device_info exists
    if hasattr(p, 'get_wasapi_device_info'):
        print("✅ get_wasapi_device_info method exists")
        wasapi_info = p.get_wasapi_device_info()
        print(f"✅ Found {len(wasapi_info)} WASAPI devices")
        
        for device in wasapi_info:
            if device.get('isLoopback', False):
                print(f"🎵 WASAPI Loopback: {device['name']} (index: {device['index']})")
    else:
        print("❌ get_wasapi_device_info method not found")
        print("Available methods:", [method for method in dir(p) if 'wasapi' in method.lower()])
    
    p.terminate()
    
except ImportError as e:
    print(f"❌ PyAudioWPatch import failed: {e}")
except Exception as e:
    print(f"❌ Error: {e}")
