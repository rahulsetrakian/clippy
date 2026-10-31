import tomli
import tomli_w
from pathlib import Path
from pydantic import BaseModel
from typing import Optional
from ..utils.paths import get_config_dir

class ModelConfig(BaseModel):
    provider: str = "ollama"
    name: str = "llama3.2:3b"
    base_url: str = "http://localhost:11434"

class VoiceConfig(BaseModel):
    enabled: bool = False
    stt_engine: str = "faster-whisper"
    tts_engine: str = "piper"
    wakeword_model: str = "hey_jarvis"

class Config(BaseModel):
    model: ModelConfig = ModelConfig()
    voice: VoiceConfig = VoiceConfig()
    
class ConfigManager:
    def __init__(self):
        self.config_path = get_config_dir() / "config.toml"
        self._config = Config()
        self.load()

    def load(self):
        if self.config_path.exists():
            with open(self.config_path, "rb") as f:
                data = tomli.load(f)
                self._config = Config(**data)
        else:
            self.save()

    def save(self):
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, "wb") as f:
            tomli_w.dump(self._config.model_dump(), f)

    @property
    def config(self) -> Config:
        return self._config

    def get_value(self, key: str):
        """Get config value using dot notation (e.g. 'model.name')"""
        parts = key.split('.')
        obj = self._config
        for part in parts:
            if hasattr(obj, part):
                obj = getattr(obj, part)
            else:
                return None
        return obj

    def set_value(self, key: str, value: str):
        """Set config value using dot notation. Attempts type conversion."""
        parts = key.split('.')
        obj = self._config
        
        # Traverse to parent
        for part in parts[:-1]:
            if hasattr(obj, part):
                obj = getattr(obj, part)
            else:
                raise KeyError(f"Invalid config key: {key}")
        
        last_part = parts[-1]
        if not hasattr(obj, last_part):
             raise KeyError(f"Invalid property: {last_part}")

        # Type conversion (basic)
        current_val = getattr(obj, last_part)
        target_type = type(current_val)
        
        try:
            if target_type == bool:
                if value.lower() in ('true', '1', 'yes'):
                    new_val = True
                elif value.lower() in ('false', '0', 'no'):
                    new_val = False
                else:
                    raise ValueError("Invalid boolean")
            else:
                new_val = target_type(value)
            
            setattr(obj, last_part, new_val)
            self.save()
        except ValueError:
            raise ValueError(f"Cannot convert '{value}' to {target_type.__name__}")

