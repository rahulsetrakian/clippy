import pytest
import shutil
from pathlib import Path
from clippy.utils.paths import get_app_dir, get_config_dir

@pytest.fixture
def mock_clippy_dirs(monkeypatch, tmp_path):
    """Mock application directories to use a temp path."""
    app_dir = tmp_path / "app_data"
    config_dir = tmp_path / "config"
    
    monkeypatch.setattr("clippy.utils.paths.get_app_dir", lambda: app_dir)
    monkeypatch.setattr("clippy.utils.paths.get_config_dir", lambda: config_dir)
    
    return app_dir, config_dir
