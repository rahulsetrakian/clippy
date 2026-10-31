import click
import shutil
import asyncio
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from ..config.manager import ConfigManager
from ..core.state import StateManager
from ..utils.paths import get_app_dir

console = Console()

class SetupWizard:
    def __init__(self):
        self.config_manager = ConfigManager()
        self.state_manager = StateManager()

    async def run(self):
        console.print(Panel.fit("Welcome to Clippy v2.0.0! 📎", border_style="bold blue"))
        console.print("Let's get you set up with your new local AI assistant.\n")

        # 1. Check Ollama
        if not shutil.which("ollama"):
            console.print("[bold red]Warning:[/bold red] 'ollama' is not found in your PATH.")
            console.print("Clippy needs Ollama to run local LLMs.")
            if not Confirm.ask("Do you want to continue anyway?", default=False):
                console.print("Please install Ollama from https://ollama.com and try again.")
                return False
        else:
            console.print("[green]✓[/green] Ollama detected.")

        # 2. Configure Model
        console.print("\n[bold]Model Configuration[/bold]")
        default_model = self.config_manager.config.model.name
        model_name = Prompt.ask("Enter the Ollama model to use", default=default_model)
        self.config_manager.set_value("model.name", model_name)

        # 3. Configure Voice
        console.print("\n[bold]Voice Configuration[/bold]")
        if Confirm.ask("Do you want to enable voice mode?", default=True):
            self.config_manager.set_value("voice.enabled", str(True))
            
            # Check Piper
            # In a real scenario, we might check for the binary or offer to download it
            # For now, we assume the user has the binary if they want voice, or we rely on the error message later
            pass
        else:
            self.config_manager.set_value("voice.enabled", str(False))

        # 4. Finalize
        self.state_manager.update(last_run="setup_complete", total_runs=1)
        console.print("\n[bold green]Setup Complete![/bold green]")
        console.print("You can change these settings later using `clippy config`.")
        console.print("\nTry running: [bold cyan]clippy chat[/bold cyan]")
        
        return True

def run_setup():
    wizard = SetupWizard()
    asyncio.run(wizard.run())
