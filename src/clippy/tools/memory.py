from .registry import registry
from ..core.memory import MemoryManager

@registry.register(
    name="remember",
    description="Save a fact or information to long-term memory.",
    parameters={
        "type": "object",
        "properties": {
            "text": {"type": "string", "description": "The fact or information to remember."}
        },
        "required": ["text"]
    }
)
def remember(text: str) -> str:
    try:
        # We need a way to access the singleton MemoryManager instance 
        # or re-instantiate it (it uses persistent DB so it's safe to re-instantiate)
        memory = MemoryManager()
        memory.add_memory(text)
        return f"I have remembered: {text}"
    except Exception as e:
        return f"Error remembering: {str(e)}"
