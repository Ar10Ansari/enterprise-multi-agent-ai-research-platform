"""Config package — exports Settings singleton and logging configurator."""

from app.config.logging import configure_logging, get_logger
from app.config.settings import Settings, get_settings, settings

__all__ = [
    "Settings",
    "configure_logging",
    "get_logger",
    "get_settings",
    "settings",
]
