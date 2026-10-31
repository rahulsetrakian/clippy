import numpy as np

class VADEngine:
    """Lightweight energy-based Voice Activity Detection. No extra dependencies."""
    
    def __init__(self, energy_threshold: float = 0.015):
        self.energy_threshold = energy_threshold
        self._loaded = False

    def load(self):
        """No-op for compatibility — energy VAD needs no model."""
        self._loaded = True

    def is_speech(self, audio_chunk: np.ndarray, sampling_rate: int = 16000) -> bool:
        """Return True if speech-level energy is detected in the chunk."""
        # RMS energy
        rms = np.sqrt(np.mean(audio_chunk.astype(np.float64) ** 2))
        return rms > self.energy_threshold

