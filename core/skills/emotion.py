# core/skills/emotion.py
"""Backward-compatible shim.

The implementation moved to ``agi_evolution.cognition.emotions``.
"""

from agi_evolution.cognition.emotions import (
    DEFAULT_APPRAISAL_RULES,
    Appraisal,
    EmotionSkill,
)

__all__ = ["Appraisal", "DEFAULT_APPRAISAL_RULES", "EmotionSkill"]
