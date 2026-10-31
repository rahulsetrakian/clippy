import re
from typing import List

class CommandValidator:
    def __init__(self):
        self.dangerous_patterns = [
            r"rm\s+(-rf|-fr)\s+/",
            r"dd\s+.*of=/dev/",
            r"chmod\s+-R\s+777",
            r"mkfs\.",
            r":\(\)\{\s*:\|:\s*&\s*\};:"
        ]

    def is_safe(self, command: str) -> bool:
        """Check if a command is safe to execute."""
        for pattern in self.dangerous_patterns:
            if re.search(pattern, command):
                return False
        return True

    def validate(self, command: str) -> List[str]:
        """Return a list of warnings if any."""
        warnings = []
        if not self.is_safe(command):
            warnings.append("Command matches dangerous pattern.")
        return warnings
