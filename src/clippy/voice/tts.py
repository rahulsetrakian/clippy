import os
import asyncio
import numpy as np
import sounddevice as sd
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

class TTSEngine:
    SAMPLE_RATE = 22050  # Amy model sample rate
    
    def __init__(self, model_path: str = None, piper_path: str = None):
        # clippy/voice/tts.py -> clippy/piper
        base_dir = Path(__file__).parent.parent / "piper"
        
        if piper_path:
             self.piper_path = Path(piper_path)
        else:
             local_piper = base_dir / "piper.exe"
             if local_piper.exists():
                 self.piper_path = local_piper
             else:
                 import shutil
                 which_piper = shutil.which("piper")
                 self.piper_path = Path(which_piper) if which_piper else local_piper
            
        if not model_path:
            self.model_path = base_dir / "amy.onnx"
        else:
            self.model_path = Path(model_path)
        
        self.espeak_data_dir = self.piper_path.parent / "espeak-ng-data"
        self._ready = self.piper_path.exists() and self.model_path.exists()
        
        if not self._ready:
            if not self.piper_path.exists():
                logger.warning(f"Piper binary not found at {self.piper_path}")
            if not self.model_path.exists():
                logger.warning(f"Voice model not found at {self.model_path}")

    async def speak(self, text: str):
        """Synthesize and play text. Uses --output_raw for zero file I/O."""
        if not self._ready:
            print(f"[Clippy]: {text}")
            return

        text = text.replace('\n', ' ').replace('\r', ' ').strip()
        if not text:
            return

        try:
            env = os.environ.copy()
            env["ESPEAK_DATA_PATH"] = str(self.espeak_data_dir)
            
            cmd = [
                str(self.piper_path),
                "--model", str(self.model_path),
                "--data-dir", str(self.espeak_data_dir),
                "--length_scale", "0.75",
                "--output_raw",
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env
            )
            
            # Pipe text in, get raw s16le audio out — no file I/O
            stdout, stderr = await process.communicate(input=text.encode('utf-8'))
            
            if process.returncode != 0:
                err = stderr.decode().strip()
                # Ignore info-level piper logs, only report real errors
                if 'error' in err.lower() and 'info' not in err.lower():
                    print(f"[TTS Error] {err}")
                    return

            if stdout:
                audio = np.frombuffer(stdout, dtype=np.int16).astype(np.float32) / 32768.0
                sd.play(audio, samplerate=self.SAMPLE_RATE)
                sd.wait()
                
        except Exception as e:
            logger.error(f"TTS failed: {e}")
            print(f"[TTS Error]: {e}")

class MockTTSEngine:
    """Fallback if Piper is not set up."""
    async def speak(self, text: str):
        print(f"[Voice Output]: {text}")
        await asyncio.sleep(len(text) * 0.05)
