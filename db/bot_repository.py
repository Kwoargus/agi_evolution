# db/bot_repository.py
"""Backward-compatible shim.

The implementation moved to
``agi_evolution.infrastructure.repositories.bot_repository``.
"""

from agi_evolution.infrastructure.repositories.bot_repository import (
    InMemoryBotRepository,
    PostgresBotRepository,
)

__all__ = ["InMemoryBotRepository", "PostgresBotRepository"]
