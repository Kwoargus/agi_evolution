# core/action.py
"""Backward-compatible shim.

The implementation moved to ``agi_evolution.domain.values.action``.
Keep this module until all legacy callers import the new location.
"""

from agi_evolution.domain.values.action import (
    Action,
    ActionRegistry,
    ActionResult,
    ActionSchema,
    Decision,
    EffectorCommand,
    Perception,
    Proposal,
)

__all__ = [
    "Action",
    "ActionRegistry",
    "ActionResult",
    "ActionSchema",
    "Decision",
    "EffectorCommand",
    "Perception",
    "Proposal",
]
