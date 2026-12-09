# core/skills/consciousness.py
"""Backward-compatible shim.

The implementation moved to ``agi_evolution.cognition.consciousness``.
"""

from agi_evolution.cognition.consciousness import (
    ConsciousnessSkill,
    MoralFilter,
    MoralVerdict,
)

__all__ = ["ConsciousnessSkill", "MoralFilter", "MoralVerdict"]
