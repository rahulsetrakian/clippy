import click
from ..config.manager import ConfigManager
from .main import pass_config

@click.group(name="config")
def config_cli():
    """Manage configuration."""
    pass

@config_cli.command()
@click.argument("key")
@click.argument("value")
@pass_config
def set(config_manager, key, value):
    """Set a configuration value (e.g. 'model.name llama3')."""
    try:
        config_manager.set_value(key, value)
        click.echo(f"Updated {key} = {value}")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)

@config_cli.command()
@click.argument("key")
@pass_config
def get(config_manager, key):
    """Get a configuration value."""
    val = config_manager.get_value(key)
    if val is not None:
        click.echo(f"{key} = {val}")
    else:
        click.echo(f"Key '{key}' not found.", err=True)
