from pydantic import BaseModel
from typing import Optional, Dict, Any
import json
from pathlib import Path
from ..utils.paths import get_app_dir

class AppState(BaseModel):
    last_run: str = ""
    total_runs: int = 0
    voice_enabled: bool = False
    current_mode: str = "cli"
    custom_data: Dict[str, Any] = {}

class StateManager:
    def __init__(self):
        self.state_path = get_app_dir() / "state.json"
        self._state = AppState()
        self.load()

    def load(self):
        if self.state_path.exists():
            try:
                data = json.loads(self.state_path.read_text(encoding="utf-8"))
                self._state = AppState(**data)
            except Exception:
                # If corrupt, start fresh
                self.save()
        else:
            self.save()

    def save(self):
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(
            self._state.model_dump_json(indent=2), 
            encoding="utf-8"
        )

    @property
    def state(self) -> AppState:
        return self._state

    def update(self, **kwargs):
        """Update state attributes and save."""
        updated = False
        for key, value in kwargs.items():
            if hasattr(self._state, key):
                setattr(self._state, key, value)
                updated = True
        
        if updated:
            self.save()
