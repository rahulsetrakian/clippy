import chromadb
from chromadb.config import Settings
from pathlib import Path
from typing import List, Dict, Any
from ..utils.paths import get_app_dir

class MemoryManager:
    def __init__(self):
        self.persist_dir = get_app_dir() / "memory"
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize ChromaDB in persistent mode
        self.client = chromadb.PersistentClient(path=str(self.persist_dir))
        
        # Get or create collection for facts/memories
        self.collection = self.client.get_or_create_collection(
            name="clippy_facts",
            metadata={"hnsw:space": "cosine"}
        )

    def add_memory(self, text: str, metadata: Dict[str, Any] = None):
        """Add a text memory to the database."""
        if metadata is None:
            metadata = {}
            
        # We need IDs for Chroma. Simple implementation: use hash or uuid
        import uuid
        mem_id = str(uuid.uuid4())
        
        self.collection.add(
            documents=[text],
            metadatas=[metadata],
            ids=[mem_id]
        )

    def query_memory(self, query_text: str, n_results: int = 3) -> List[str]:
        """Retrieve relevant memories for a query."""
        results = self.collection.query(
            query_texts=[query_text],
            n_results=n_results
        )
        
        if results and results["documents"]:
            return results["documents"][0]
        return []

    def count(self) -> int:
        return self.collection.count()
