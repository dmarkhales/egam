def simple_save_clip(self):
    """Simple save - just copy the completed previous file"""
    print(f"DEBUG: save_clip called, saving={self.saving}")
    try:
        if self.saving:
            print("DEBUG: Already saving, returning")
            return None, "Already saving a clip, please wait"
        
        self.saving = True
        
        # Save the completed previous file (90 seconds)
        if self.previous_file and Path(self.previous_file).exists():
            timestamp = int(time.time())
            output_file = self.clips_dir / f"clip_{timestamp}.mp4"
            
            # Simple copy of the completed file
            import shutil
            shutil.copy2(self.previous_file, output_file)
            
            if output_file.exists():
                file_size = output_file.stat().st_size
                print(f"DEBUG: Save successful, file size: {file_size} bytes")
                return str(output_file), "Clip saved successfully"
            else:
                return None, "Copy failed"
        else:
            return None, "No completed recording available to save"
            
    except Exception as e:
        print(f"DEBUG: Exception in save_clip: {e}")
        return None, f"Save error: {e}"
    finally:
        print("DEBUG: Setting saving=False")
        self.saving = False
