# core/bot_genome.py
"""Backward-compatible shim.

The implementation moved to ``agi_evolution.domain.entities.genome``.
"""

from agi_evolution.domain.entities.genome import (
    ACTION_KINDS,
    DEFAULT_PARAMS,
    SCHEMA_VERSION,
    SKILL_KINDS,
    BotGenome,
)

__all__ = [
    "SCHEMA_VERSION",
    "SKILL_KINDS",
    "ACTION_KINDS",
    "DEFAULT_PARAMS",
    "BotGenome",
]
