from openwakeword.model import Model
import numpy as np

class WakeWordDetector:
    def __init__(self, model_paths: list = ["hey_jarvis"]):
        self.model_paths = model_paths
        self.model = None

    def load(self):
        if not self.model:
            self.model = Model(wakeword_models=self.model_paths, inference_framework="onnx")

    def reset(self):
        """Clear prediction buffer to prevent false triggers from echo."""
        if self.model:
            self.model.reset()

    def detect(self, audio_chunk: np.ndarray) -> bool:
        """
        Process audio chunk and return True if wake word detected.
        Audio chunk should be 16khz mono int16/float32.
        """
        self.load()
        prediction = self.model.predict(audio_chunk)
        for model_name in self.model.prediction_buffer.keys():
             score = self.model.prediction_buffer[model_name][-1]
             if score > 0.3:
                 print(f"\n  ⏳ {model_name}: {score:.2f}", end="", flush=True)
             if score > 0.5:
                 return True
        return False


