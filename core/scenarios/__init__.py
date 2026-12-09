# core/scenarios/__init__.py
"""Backward-compatible shim for the moved training applications package."""

from agi_evolution.applications.training import (
    Scenario,
    ScenarioRunner,
    run_scenario,
)

__all__ = ["Scenario", "ScenarioRunner", "run_scenario"]
