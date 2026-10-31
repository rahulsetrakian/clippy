import sqlite3
import json
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Any, Dict
from .schemas import SessionMeta, Interaction, ToolExecution, Fact

class Database:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Session metadata
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS session_meta (
                id TEXT PRIMARY KEY,
                started_at DATETIME,
                ended_at DATETIME,
                mode TEXT,
                model TEXT,
                total_interactions INTEGER DEFAULT 0,
                total_tokens INTEGER DEFAULT 0
            )
        """)
        
        # Interactions
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                timestamp DATETIME,
                role TEXT CHECK(role IN ('user', 'assistant', 'system', 'tool')),
                content TEXT NOT NULL,
                tokens INTEGER,
                metadata JSON,
                FOREIGN KEY (session_id) REFERENCES session_meta(id)
            )
        """)
        
        # Tool executions
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tool_executions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                interaction_id INTEGER,
                tool_name TEXT NOT NULL,
                arguments JSON NOT NULL,
                result TEXT,
                success BOOLEAN,
                error TEXT,
                execution_time_ms INTEGER,
                timestamp DATETIME,
                FOREIGN KEY (interaction_id) REFERENCES interactions(id)
            )
        """)
        
        # Facts
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS facts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                category TEXT,
                confidence REAL DEFAULT 1.0,
                source_session_id TEXT,
                source_interaction_id INTEGER,
                created_at DATETIME,
                last_accessed DATETIME,
                access_count INTEGER DEFAULT 0
            )
        """)

        conn.commit()
        conn.close()

    def create_session(self, session: SessionMeta):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO session_meta (id, started_at, mode, model) VALUES (?, ?, ?, ?)",
                (session.id, session.started_at, session.mode, session.model)
            )

    def add_interaction(self, interaction: Interaction) -> int:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO interactions (session_id, timestamp, role, content, tokens, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    interaction.session_id,
                    interaction.timestamp,
                    interaction.role,
                    interaction.content,
                    interaction.tokens,
                    json.dumps(interaction.metadata) if interaction.metadata else None
                )
            )
            return cursor.lastrowid

    def add_tool_execution(self, tool_exec: ToolExecution) -> int:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO tool_executions (interaction_id, tool_name, arguments, result, success, error, execution_time_ms, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tool_exec.interaction_id,
                    tool_exec.tool_name,
                    json.dumps(tool_exec.arguments),
                    tool_exec.result,
                    tool_exec.success,
                    tool_exec.error,
                    tool_exec.execution_time_ms,
                    tool_exec.timestamp
                )
            )
            return cursor.lastrowid
            
    def get_recent_interactions(self, session_id: str, limit: int = 10) -> List[Interaction]:
         with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT * FROM interactions WHERE session_id = ? ORDER BY timestamp DESC LIMIT ?",
                (session_id, limit)
            )
            rows = cursor.fetchall()
            return [
                Interaction(
                    id=row['id'],
                    session_id=row['session_id'],
                    timestamp=datetime.fromisoformat(row['timestamp']) if isinstance(row['timestamp'], str) else row['timestamp'], # Handle sqlite datetime inconsistencies if any
                    role=row['role'],
                    content=row['content'],
                    tokens=row['tokens'],
                    metadata=json.loads(row['metadata']) if row['metadata'] else None
                )
                for row in reversed(rows) # Return in chronological order
            ]
