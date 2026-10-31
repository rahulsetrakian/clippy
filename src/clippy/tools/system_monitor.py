"""System monitoring tools for Clippy."""
import psutil
from .registry import registry

@registry.register(
    name="get_system_status",
    description="Get current system resource usage like CPU, RAM, and Battery.",
    parameters={
        "type": "object",
        "properties": {},
        "required": []
    }
)
def get_system_status() -> str:
    """Returns a speakable summary of CPU, RAM, and Battery status."""
    try:
        cpu = psutil.cpu_percent(interval=0.5)
        ram = psutil.virtual_memory().percent
        battery = psutil.sensors_battery()
        
        status = f"System usage is currently at {cpu} percent C.P.U. and {ram} percent memory."
        if battery:
            status += f" Your battery is at {battery.percent} percent and is {'currently charging' if battery.power_plugged else 'not charging'}."
        return status
    except Exception as e:
        return f"Could not retrieve system status: {str(e)}"

@registry.register(
    name="get_disk_usage",
    description="Check available disk space.",
    parameters={
        "type": "object",
        "properties": {},
        "required": []
    }
)
def get_disk_usage() -> str:
    """Returns available disk space in GB."""
    try:
        usage = psutil.disk_usage('C:\\') # Windows focus
        free_gb = usage.free / (1024**3)
        total_gb = usage.total / (1024**3)
        return f"You have {free_gb:.1f} gigabytes free out of {total_gb:.1f} gigabytes total on your C drive."
    except Exception as e:
        # Fallback for non-windows
        try:
            usage = psutil.disk_usage('/')
            free_gb = usage.free / (1024**3)
            return f"You have {free_gb:.1f} gigabytes free on your main drive."
        except:
            return f"Could not check disk usage: {str(e)}"
