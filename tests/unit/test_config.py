from clippy.config.manager import ConfigManager, Config

def test_config_defaults(mock_clippy_dirs):
    """Test that default configuration is loaded purely from defaults."""
    manager = ConfigManager()
    assert manager.config.model.provider == "ollama"
    assert manager.config.model.name == "llama3.2:3b"

def test_config_save_load(mock_clippy_dirs):
    """Test saving and loading configuration."""
    manager = ConfigManager()
    manager.config.model.name = "custom-model"
    manager.save()
    
    # Reload
    new_manager = ConfigManager()
    assert new_manager.config.model.name == "custom-model"
