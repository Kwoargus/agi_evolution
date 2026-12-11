# agi_evolution/cognition/predictor/__init__.py
"""
[ru] Предиктор инстинктов (FCFF) — реэкспорт доменной сущности и скила.
[en] Instinct predictor (FCFF) — re-export of the domain entity and the skill.

The neural weights/topology live in ``domain.entities.predictor`` (so a genome
can own and mutate them). This package exposes them to cognition and provides
the predictor skill.
"""

from __future__ import annotations

from agi_evolution.domain.entities.predictor import (
    DEFAULT_ACTIONS,
    FEATURE_NAMES,
    Predictor,
    random_predictor,
)
from agi_evolution.cognition.predictor.skill import PredictorSkill

__all__ = [
    "Predictor",
    "PredictorSkill",
    "FEATURE_NAMES",
    "DEFAULT_ACTIONS",
    "random_predictor",
]
