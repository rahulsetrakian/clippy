from pathlib import Path
from .registry import registry

@registry.register(
    name="list_directory",
    description="List contents of a directory.",
    parameters={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Path to list"}
        },
        "required": ["path"]
    }
)
def list_directory(path: str) -> str:
    try:
        p = Path(path).expanduser().resolve()
        if not p.exists():
            return f"Error: Path {path} does not exist."
        
        items = []
        for item in p.iterdir():
            prefix = "[DIR]" if item.is_dir() else "[FILE]"
            items.append(f"{prefix} {item.name}")
            
        return "\n".join(items) if items else "(empty directory)"
    except Exception as e:
        return f"Error listing directory: {str(e)}"

@registry.register(
    name="read_file",
    description="Read contents of a file.",
    parameters={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Path to file"}
        },
        "required": ["path"]
    }
)
def read_file(path: str) -> str:
    try:
        p = Path(path).expanduser().resolve()
        if not p.exists():
            return f"Error: File {path} does not exist."
        if not p.is_file():
            return f"Error: {path} is not a file."
            
        return p.read_text(encoding="utf-8")
    except Exception as e:
        return f"Error reading file: {str(e)}"

@registry.register(
    name="write_file",
    description="Write content to a file. Overwrites if exists.",
    parameters={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Path to file"},
            "content": {"type": "string", "description": "Content to write"}
        },
        "required": ["path", "content"]
    }
)
def write_file(path: str, content: str) -> str:
    try:
        p = Path(path).expanduser().resolve()
        
        # Security check: prevent writing outside of safe areas? 
        # For a personal assistant, maybe just a warning or basic sanity check.
        # Assuming user trusts the local LLM.
        
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"Successfully wrote to {path}"
    except Exception as e:
        return f"Error writing file: {str(e)}"
