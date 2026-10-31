from clippy.core.session import SessionManager
from clippy.utils.paths import get_app_dir

def test_session_lifecycle(mock_clippy_dirs):
    """Test creating and interacting with a session."""
    app_dir, _ = mock_clippy_dirs
    db_path = app_dir / "test.db"
    
    manager = SessionManager(db_path)
    session = manager.start_session(mode="test")
    
    assert session.mode == "test"
    assert manager.current_session.id == session.id
    
    manager.add_interaction("user", "Hello")
    manager.add_interaction("assistant", "Hi there")
    
    history = manager.get_history()
    assert len(history) == 2
    assert history[0].role == "user"
    assert history[1].role == "assistant"
