from pathlib import Path
import os
import platform

def get_app_dir() -> Path:
    """Get the application data directory."""
    if platform.system() == "Windows":
        return Path.home() / "AppData/Local/clippy"
    else:
        return Path.home() / ".local/share/clippy"

def get_config_dir() -> Path:
    """Get the configuration directory."""
    if platform.system() == "Windows":
        return Path.home() / "AppData/Roaming/clippy"
    else:
        return Path.home() / ".config/clippy"
        
def ensure_dirs():
    """Ensure all required directories exist."""
    get_app_dir().mkdir(parents=True, exist_ok=True)
    get_config_dir().mkdir(parents=True, exist_ok=True)
    (get_app_dir() / "sessions").mkdir(exist_ok=True)
    (get_app_dir() / "logs").mkdir(exist_ok=True)
