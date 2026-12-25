"""
[ru] Модуль Сознания — пятый, интегрирующий компонент психики AGI.

Backward-compatible shim: implementation moved to
``agi_evolution.cognition.consciousness.metamodel`` (ADR 0002 phase 3,
ADR 0003 phase 1). This package only re-exports.
[en] Consciousness module — the fifth, integrating component of the AGI psyche.
Shim that re-exports the new location.
"""

from agi_evolution.cognition.consciousness.metamodel import (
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
