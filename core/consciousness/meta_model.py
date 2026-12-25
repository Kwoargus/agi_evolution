# core/consciousness/meta_model.py
"""Backward-compatible shim.

The meta-model moved to
``agi_evolution.cognition.consciousness.metamodel.meta_model``
(ADR 0002 phase 3, ADR 0003 phase 1). This module only re-exports; it has no
logic.
"""

from agi_evolution.cognition.consciousness.metamodel.meta_model import (
    ActionDecision,
    ExperienceRecord,
    MetaModel,
    PrincipleEvaluator,
    SelfModel,
    SocialModel,
    WorldModel,
)

__all__ = [
    "MetaModel",
    "WorldModel",
    "SocialModel",
    "SelfModel",
    "PrincipleEvaluator",
    "ExperienceRecord",
    "ActionDecision",
]
