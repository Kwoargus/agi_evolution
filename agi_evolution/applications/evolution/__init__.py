# agi_evolution/applications/evolution/__init__.py
"""
[ru] Эволюция предиктора инстинктов генетическим алгоритмом.
[en] Genetic-algorithm evolution of the instinct predictor.
"""

from __future__ import annotations

from agi_evolution.applications.evolution.evolve import (
    EvolveConfig,
    evolve,
    make_scenario_fitness,
    save_best_predictor,
)

__all__ = ["EvolveConfig", "evolve", "make_scenario_fitness", "save_best_predictor"]
