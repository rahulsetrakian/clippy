"""Volume control tools for Clippy on Windows."""
from .registry import registry

@registry.register(
    name="set_system_volume",
    description="Set the system volume (0-100).",
    parameters={
        "type": "object",
        "properties": {
            "level": {"type": "integer", "description": "Volume level from 0 to 100"}
        },
        "required": ["level"]
    }
)
def set_system_volume(level: int) -> str:
    """Sets master volume on Windows."""
    try:
        from pycaw.pycaw import AudioUtilities
        devices = AudioUtilities.GetSpeakers()
        interface = devices.EndpointVolume
        
        # level is 0.0 to 1.0 scalar
        level = max(0, min(100, level))
        interface.SetMasterVolumeLevelScalar(level / 100.0, None)
        return f"System volume set to {level} percent."
    except Exception as e:
        return f"Could not set volume: {str(e)}"

@registry.register(
    name="mute_system",
    description="Mute or unmute the system audio.",
    parameters={
        "type": "object",
        "properties": {
            "mute": {"type": "boolean", "description": "True to mute, False to unmute"}
        },
        "required": ["mute"]
    }
)
def mute_system(mute: bool) -> str:
    """Mutes/Unmutes master audio on Windows."""
    try:
        from pycaw.pycaw import AudioUtilities
        devices = AudioUtilities.GetSpeakers()
        interface = devices.EndpointVolume
        
        interface.SetMute(1 if mute else 0, None)
        return f"System audio {'muted' if mute else 'unmuted'}."
    except Exception as e:
        return f"Could not change mute status: {str(e)}"
