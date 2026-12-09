# core/identity.py
"""Backward-compatible shim.

The implementation moved to ``agi_evolution.domain.entities.identity``.
"""

from agi_evolution.domain.entities.identity import (
    NAMES_F,
    NAMES_M,
    PATRONYMICS_F,
    PATRONYMICS_M,
    SURNAMES_F,
    SURNAMES_M,
    BotIdentity,
    generate_identity,
)

__all__ = [
    "SURNAMES_M",
    "SURNAMES_F",
    "NAMES_M",
    "NAMES_F",
    "PATRONYMICS_M",
    "PATRONYMICS_F",
    "BotIdentity",
    "generate_identity",
]
