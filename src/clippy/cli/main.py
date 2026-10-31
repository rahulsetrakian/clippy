import click
import asyncio
from typing import Optional
from ..config.manager import ConfigManager
from ..utils.paths import ensure_dirs
from ..core.session import SessionManager
from ..core.context import ContextManager
from ..inference.ollama_client import OllamaClient
from ..inference.engine import InferenceEngine
from ..storage.database import Database
from ..utils.paths import get_app_dir
import clippy.tools  # Register tools


pass_config = click.make_pass_decorator(ConfigManager)

from ..core.state import StateManager
from ..daemon.service import DaemonService
from .setup import run_setup

@click.group(invoke_without_command=True)
@click.pass_context
def cli(ctx):
    """Clippy - Local AI Assistant"""
    ensure_dirs()
    ctx.obj = ConfigManager()
    
    # First run check
    state_manager = StateManager()
    if state_manager.state.total_runs == 0 and not ctx.invoked_subcommand == "setup":
        if click.confirm("Welcome! It looks like your first time. Run setup?", default=True):
            ctx.invoke(setup)
            return

    if ctx.invoked_subcommand is None:
        # Default behavior if no command: show help
        click.echo(ctx.get_help())

@click.command()
def setup():
    """Run interactive setup wizard."""
    run_setup()

cli.add_command(setup)

@cli.command()
@click.argument('prompt', required=False)
@click.pass_obj
def chat(config_manager: ConfigManager, prompt: Optional[str]):
    """Start interactive chat or ask a single question."""
    
    # Initialize components
    db_path = get_app_dir() / "sessions" / "clippy.db"
    session_manager = SessionManager(db_path)
    context_manager = ContextManager()
    
    # Initialize Memory
    from ..core.memory import MemoryManager
    memory_manager = MemoryManager()
    
    ollama_client = OllamaClient(base_url=config_manager.config.model.base_url)
    engine = InferenceEngine(session_manager, context_manager, ollama_client, memory_manager)

    async def run_chat():
        session = session_manager.start_session(mode="chat", model=config_manager.config.model.name)
        
        if prompt:
            print(f"> {prompt}")
            async for chunk in engine.chat(prompt):
                print(chunk, end="", flush=True)
            print()
        else:
            print("Clippy v2.0.0 - Interactive Mode (Ctrl+C to exit)")
            while True:
                try:
                    user_input = input("\n> ")
                    if not user_input.strip():
                        continue
                    if user_input.lower() in ('exit', 'quit'):
                        break
                        
                    async for chunk in engine.chat(user_input):
                        print(chunk, end="", flush=True)
                    print()
                except KeyboardInterrupt:
                    print("\nGoodbye!")
                    break

    asyncio.run(run_chat())

@cli.command()
def version():
    """Show version information."""
    from .. import __version__
    click.echo(f"Clippy v{__version__}")

from .config import config_cli


@cli.command()
def listen():
    """Start Clippy in voice/daemon mode."""
    service = DaemonService()
    try:
        asyncio.run(service.start())
    except KeyboardInterrupt:
        service.stop()

cli.add_command(config_cli)

