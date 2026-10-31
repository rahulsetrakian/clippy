"""Productivity tools for Clippy — Timers and Reminders."""
import threading
import time
import winsound
from .registry import registry

@registry.register(
    name="set_timer",
    description="Set a timer for a certain number of minutes or seconds.",
    parameters={
        "type": "object",
        "properties": {
            "duration": {"type": "integer", "description": "The duration value"},
            "unit": {"type": "string", "description": "The unit of time, e.g. 'seconds' or 'minutes'"}
        },
        "required": ["duration", "unit"]
    }
)
def set_timer(duration: int, unit: str) -> str:
    """Sets a background timer that beeps when finished."""
    try:
        seconds = duration
        u = unit.lower().strip()
        if u.startswith('minute'):
            seconds = duration * 60
        elif u.startswith('hour'):
            seconds = duration * 3600
        
        if seconds <= 0:
            return "Duration must be greater than zero."
            
        def alarm():
            # Play sequence of beeps
            for _ in range(5):
                winsound.Beep(880, 400) # A5 note
                time.sleep(0.1)
                
        threading.Timer(seconds, alarm).start()
        return f"I've set a timer for {duration} {unit}."
    except Exception as e:
        return f"Could not set timer: {str(e)}"

@registry.register(
    name="set_reminder",
    description="Schedule a reminder for later.",
    parameters={
        "type": "object",
        "properties": {
            "task": {"type": "string", "description": "What to remind you about"},
            "duration": {"type": "integer", "description": "Time from now"},
            "unit": {"type": "string", "description": "Unit of time, e.g. 'minutes'"}
        },
        "required": ["task", "duration", "unit"]
    }
)
def set_reminder(task: str, duration: int, unit: str) -> str:
    """Sets a background reminder (beeps for now)."""
    # For a CLI tool, persistent reminders would need a DB, 
    # but for this session we can use a Timer.
    return set_timer(duration, unit).replace("timer", f"reminder to {task}")
