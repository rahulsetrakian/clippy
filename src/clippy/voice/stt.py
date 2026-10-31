from faster_whisper import WhisperModel
import os
import asyncio
from typing import Optional, Any

class STTEngine:
    def __init__(self, model_size: str = "base.en", device: str = "cpu", compute_type: str = "int8"):
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self.model: Optional[WhisperModel] = None

    def load(self):
        if not self.model:
            print(f"Loading Whisper model: {self.model_size}...")
            self.model = WhisperModel(self.model_size, device=self.device, compute_type=self.compute_type)
            print("Whisper model loaded.")

    def transcribe(self, audio: Any) -> str:
        """Transcribe audio file path or numpy array."""
        self.load()
        # faster-whisper handles ndarray directly
        segments, info = self.model.transcribe(audio, beam_size=5)
        text = " ".join([segment.text for segment in segments])
        return text.strip()

    async def transcribe_async(self, audio: Any) -> str:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self.transcribe, audio)
