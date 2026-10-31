from datetime import datetime
from typing import Optional, Any, Dict, List
from pydantic import BaseModel, Field

class SessionMeta(BaseModel):
    id: str
    started_at: datetime = Field(default_factory=datetime.now)
    ended_at: Optional[datetime] = None
    mode: str = "cli"
    model: str = "llama3.2:3b"
    total_interactions: int = 0
    total_tokens: int = 0

class Interaction(BaseModel):
    id: Optional[int] = None
    session_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    role: str
    content: str
    tokens: Optional[int] = 0
    metadata: Optional[Dict[str, Any]] = None

class ToolExecution(BaseModel):
    id: Optional[int] = None
    interaction_id: int
    tool_name: str
    arguments: Dict[str, Any]
    result: Optional[str] = None
    success: bool = False
    error: Optional[str] = None
    execution_time_ms: Optional[int] = 0
    timestamp: datetime = Field(default_factory=datetime.now)

class Fact(BaseModel):
    id: Optional[int] = None
    content: str
    category: str = "context"  # preference | knowledge | context
    confidence: float = 1.0
    source_session_id: Optional[str] = None
    source_interaction_id: Optional[int] = None
    created_at: datetime = Field(default_factory=datetime.now)
    last_accessed: Optional[datetime] = None
    access_count: int = 0
