from typing import List, Dict
from ..storage.schemas import Interaction

class ContextManager:
    def __init__(self, max_tokens: int = 4096):
        self.max_tokens = max_tokens

    def prune_context(self, interactions: List[Interaction], system_prompt: str) -> List[Dict[str, str]]:
        """
        Convert recent interactions to LLM message format, pruning to fit context window.
        Simple logic for now: keep system prompt + recent N messages.
        TODO: Implement actual token counting.
        """
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add history (reversed from DB, so we reverse back to chronological)
        for interaction in interactions:
            messages.append({
                "role": interaction.role,
                "content": interaction.content
            })
            
        return messages
