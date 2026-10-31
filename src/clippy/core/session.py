import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional
from ..storage.database import Database
from ..storage.schemas import SessionMeta, Interaction

class SessionManager:
    def __init__(self, db_path: Path):
        self.db = Database(db_path)
        self.current_session: Optional[SessionMeta] = None

    def start_session(self, mode: str = "cli", model: str = "llama3.2:3b") -> SessionMeta:
        session_id = str(uuid.uuid4())
        session = SessionMeta(
            id=session_id,
            mode=mode,
            model=model,
            started_at=datetime.now()
        )
        self.db.create_session(session)
        self.current_session = session
        return session

    def add_interaction(self, role: str, content: str, metadata: dict = None) -> int:
        if not self.current_session:
            raise RuntimeError("No active session")
        
        interaction = Interaction(
            session_id=self.current_session.id,
            role=role,
            content=content,
            metadata=metadata or {}
        )
        return self.db.add_interaction(interaction)

    def get_history(self, limit: int = 10):
        if not self.current_session:
            return []
        return self.db.get_recent_interactions(self.current_session.id, limit)
