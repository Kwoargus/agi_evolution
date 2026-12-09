# agi_evolution/applications/simulation/scenario_runtime.py
"""
[ru] Сборка Universe из сохранённого сценария.
[en] Build a Universe from a saved scenario definition.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from agi_evolution.applications.simulation.scenario_store import (
    landscape_from_definition,
    normalize_definition,
)
from agi_evolution.environment import Landscape, Universe, UniverseConfig


def _nearest_passable(
    landscape: Landscape,
    x: float,
    z: float,
) -> Optional[Tuple[float, float]]:
    """[ru] Ближайшая проходимая клетка к запрошенной позиции."""
    """[en] Nearest passable cell to the requested position."""
    min_x, min_z, max_x, max_z = landscape.bounds
    start_x = int(round(min(max(float(x), min_x), max_x)))
    start_z = int(round(min(max(float(z), min_z), max_z)))
    if landscape.is_passable(start_x, start_z):
        return float(start_x), float(start_z)
    limit = max(landscape.width, landscape.height)
    for radius in range(1, limit + 1):
        best: Optional[Tuple[float, float, int]] = None
        for dz in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                if max(abs(dx), abs(dz)) != radius:
                    continue
                cx = start_x + dx
                cz = start_z + dz
                if not landscape.is_passable(cx, cz):
                    continue
                distance = dx * dx + dz * dz
                if best is None or distance < best[2]:
                    best = (float(cx), float(cz), distance)
        if best is not None:
            return best[0], best[1]
    return None


def build_universe(definition: Dict[str, Any], bot: Any) -> Universe:
    """[ru] Создать среду и поместить в неё выбранного бота."""
    """[en] Create the environment and place the selected bot into it."""
    definition = normalize_definition(definition)
    landscape = landscape_from_definition(definition)
    goal = definition.get("goal")
    config = UniverseConfig(
        width=landscape.width,
        height=landscape.height,
        cell_size=landscape.cell_size,
        seed=int(definition.get("seed", 0) or 0),
        mode=str(definition.get("mode", "training")),
        scenario=str(definition.get("name", "universe")),
        max_steps=max(1, int(definition.get("max_steps", 200) or 200)),
        default_terrain=landscape.default_terrain,
        task=str(definition.get("task") or ""),
        goal=tuple(goal) if goal else None,
        success_criteria=dict(definition.get("success_criteria") or {}),
    )
    universe = Universe(
        config,
        landscape=landscape,
        objects=definition.get("objects") or [],
    )
    universe.set_task(config.task)
    if config.goal is not None:
        universe.set_goal(config.goal)

    start = definition.get("bot_start") or {}
    start_x = float(start.get("x", 0.0) or 0.0)
    start_z = float(start.get("z", 0.0) or 0.0)
    passable = _nearest_passable(landscape, start_x, start_z)
    if passable is not None:
        start_x, start_z = passable
    resetter = getattr(bot, "reset", None)
    if callable(resetter):
        try:
            resetter(full=False)
        except TypeError:
            resetter()
    universe.add_bot(
        bot,
        x=start_x,
        z=start_z,
        heading=int(start.get("heading", 0) or 0),
    )
    universe.view.yaw = 45.0
    universe.view.pitch = 30.0
    universe.view.zoom = 1.0
    universe.view.pan_x = 0.0
    universe.view.pan_z = 0.0
    return universe
