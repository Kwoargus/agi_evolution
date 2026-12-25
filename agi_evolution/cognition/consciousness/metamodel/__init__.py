# agi_evolution/cognition/consciousness/metamodel/__init__.py
"""
[ru] Мета-модель сознания: подмодели Мира, Социума и Себя (чистый stdlib).

Перенесено из легаси ``core/consciousness/meta_model.py`` (ADR 0002, фаза 3;
работа по ADR 0003, фаза 1). Слой cognition импортирует только stdlib и
``domain``/``perception``.
[en] Consciousness meta-model: the World, Society and Self sub-models (pure
stdlib). Moved from legacy ``core/consciousness/meta_model.py``.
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
from agi_evolution.cognition.consciousness.metamodel.graph_model import (
    SUBMODELS,
    metamodel_from_graph,
    metamodel_to_graph,
)

__all__ = [
    "ActionDecision",
    "ExperienceRecord",
    "MetaModel",
    "PrincipleEvaluator",
    "SelfModel",
    "SocialModel",
    "WorldModel",
    "SUBMODELS",
    "metamodel_from_graph",
    "metamodel_to_graph",
]
