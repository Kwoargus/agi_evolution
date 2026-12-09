# core/bot.py
"""Backward-compatible shim.

The implementation moved to ``agi_evolution.runtime.agent``.
"""

from agi_evolution.runtime.agent import Bot, BotConfig

__all__ = ["Bot", "BotConfig"]
