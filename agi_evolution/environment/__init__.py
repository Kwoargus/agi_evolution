# agi_evolution/environment/__init__.py
"""
[ru] Виртуальная среда Universe: ландшафт, объекты и логический движок.
[en] Universe virtual environment: landscape, objects and logic engine.

This package is pure Python. Rendering and input belong to an application
adapter and are not imported here.
"""

from agi_evolution.environment.landscape import (
    TERRAIN_PRESETS,
    Landscape,
    TerrainCell,
)
from agi_evolution.environment.objects import (
    DEFAULT_OBJECTS,
    UniverseObject,
    distance,
    make_object,
)
from agi_evolution.environment.universe import (
    Universe,
    UniverseConfig,
    ViewState,
)

__all__ = [
    "DEFAULT_OBJECTS",
    "Landscape",
    "TERRAIN_PRESETS",
    "TerrainCell",
    "Universe",
    "UniverseConfig",
    "UniverseObject",
    "ViewState",
    "distance",
    "make_object",
]
