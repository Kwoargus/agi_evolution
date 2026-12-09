# core/scenarios/runner.py
"""Backward-compatible shim.

The implementation moved to ``agi_evolution.applications.training.runner``.
"""

from agi_evolution.applications.training.runner import (
    Scenario,
    ScenarioRunner,
    run_scenario,
)

__all__ = ["Scenario", "ScenarioRunner", "run_scenario"]
