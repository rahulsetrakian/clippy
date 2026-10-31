import subprocess
from .registry import registry

@registry.register(
    name="execute_shell",
    description="Execute a shell command on the host system.",
    parameters={
        "type": "object",
        "properties": {
            "command": {"type": "string", "description": "The command to execute"}
        },
        "required": ["command"]
    }
)
def execute_shell(command: str) -> str:
    try:
        result = subprocess.run(
            command, 
            shell=True, 
            capture_output=True, 
            text=True, 
            timeout=60
        )
        return f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}\nReturn Code: {result.returncode}"
    except subprocess.TimeoutExpired:
        return "Error: Command timed out."
    except Exception as e:
        return f"Error executing command: {str(e)}"
