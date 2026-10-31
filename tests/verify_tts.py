
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from clippy.voice.tts import TTSEngine

try:
    print("Initializing TTSEngine...")
    tts = TTSEngine()
    print(f"[+] Piper Path: {tts.piper_path}")
    print(f"[+] Model Path: {tts.model_path}")
    
    if not tts.piper_path.exists():
        print("[-] Piper binary NOT found!")
        sys.exit(1)
        
    if not tts.model_path.exists():
        print("[-] Model file NOT found!")
        sys.exit(1)
        
    print("[+] TTS Engine initialized successfully.")
except Exception as e:
    print(f"[-] TTS Init Failed: {e}")
    sys.exit(1)
