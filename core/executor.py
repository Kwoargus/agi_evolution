# core/executor.py
"""Backward-compatible shim.

The implementation moved to ``agi_evolution.runtime.action_executor``.
"""

from agi_evolution.runtime.action_executor import (
    ApproachSchema,
    AvoidSchema,
    BaseSchema,
    Executor,
    FleeSchema,
    GrabSchema,
    InvestigateSchema,
    MoveBackwardSchema,
    MoveForwardSchema,
    MoveOnSchema,
    ReleaseSchema,
    ShareFoodSchema,
    ThinkSchema,
    TurnLeftSchema,
    TurnRightSchema,
    TurnToSchema,
    VocalizeSchema,
    WaitSchema,
    build_default_registry,
)

__all__ = [
    "BaseSchema",
    "MoveForwardSchema",
    "MoveBackwardSchema",
    "TurnRightSchema",
    "TurnLeftSchema",
    "TurnToSchema",
    "MoveOnSchema",
    "AvoidSchema",
    "FleeSchema",
    "ApproachSchema",
    "InvestigateSchema",
    "GrabSchema",
    "ReleaseSchema",
    "ShareFoodSchema",
    "VocalizeSchema",
    "WaitSchema",
    "ThinkSchema",
    "Executor",
    "build_default_registry",
]
