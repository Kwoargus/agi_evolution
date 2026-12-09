# agi_evolution/applications/training/runner.py
"""
[ru] Прогон сценария: тренировочного, демонстрационного или тестового.
[en] Scenario runner: training, demo or test episodes.

The runner owns the episode loop and metrics. Bot/Mind do not know whether
the episode is training or demo; they only execute the control loop.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Scenario:
    name: str
    max_steps: int = 100
    mode: str = "training"  # training | demo | test
    seed: int = 0
    success_criteria: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.mode not in ("training", "demo", "test"):
            raise ValueError(f"unknown scenario mode: {self.mode!r}")
        self.max_steps = max(0, int(self.max_steps))


class ScenarioRunner:
    """[ru] Внешний цикл эпизода и расчёт метрик."""
    """[en] External episode loop and metrics."""

    def __init__(
        self,
        scenario: Scenario,
        *,
        on_step: Optional[Callable[[int, Any, List[Any]], None]] = None,
        stop_when: Optional[Callable[[Any, List[Any]], bool]] = None,
    ) -> None:
        self.scenario = scenario
        self.on_step = on_step
        self.stop_when = stop_when

    def run(self, bots: List[Any], world: Any) -> Dict[str, Any]:
        steps = 0
        for step in range(self.scenario.max_steps):
            alive = [bot for bot in bots if getattr(bot, "alive", False)]
            if not alive:
                break
            for bot in alive:
                bot.step(world, scenario=self.scenario.name)
            steps = step + 1
            if self.on_step is not None:
                self.on_step(step, world, bots)
            if self._done(world, bots):
                break
        return self.metrics(world, bots, steps)

    def _done(self, world: Any, bots: List[Any]) -> bool:
        if self.stop_when is not None and self.stop_when(world, bots):
            return True
        criteria = self.scenario.success_criteria or {}
        if criteria.get("all_dead") and not any(getattr(bot, "alive", False) for bot in bots):
            return True
        min_food = criteria.get("min_food_collected")
        if min_food is not None:
            collected = sum(int(getattr(getattr(bot, "body", None), "food_collected", 0) or 0) for bot in bots)
            if collected >= int(min_food):
                return True
        min_alive = criteria.get("min_alive")
        if min_alive is not None:
            alive = sum(1 for bot in bots if getattr(bot, "alive", False))
            if alive >= int(min_alive):
                return True
        return False

    def metrics(self, world: Any, bots: List[Any], steps: int) -> Dict[str, Any]:
        alive = [bot for bot in bots if getattr(bot, "alive", False)]
        total_food = sum(
            int(getattr(getattr(bot, "body", None), "food_collected", 0) or 0)
            for bot in bots
        )
        total_health = sum(float(getattr(bot, "health", 0.0) or 0.0) for bot in bots)
        visited = sum(
            int(getattr(getattr(bot, "body", None), "visited_count", 0) or 0)
            for bot in bots
        )
        outcomes = sum(len(getattr(getattr(bot, "mind", None), "outcomes", [])) for bot in bots)
        fitness = (
            total_food * 10.0
            + len(alive) * 50.0
            + visited * 0.1
            + total_health * 0.1
        )
        return {
            "scenario": self.scenario.name,
            "mode": self.scenario.mode,
            "steps": steps,
            "max_steps": self.scenario.max_steps,
            "bots": len(bots),
            "alive": len(alive),
            "dead": len(bots) - len(alive),
            "food_collected": total_food,
            "total_health": total_health,
            "visited_nodes": visited,
            "outcomes": outcomes,
            "fitness": fitness,
            "per_bot": [
                {
                    "bot_id": getattr(bot, "bot_id", None),
                    "alive": bool(getattr(bot, "alive", False)),
                    "health": float(getattr(bot, "health", 0.0) or 0.0),
                    "food_collected": int(getattr(getattr(bot, "body", None), "food_collected", 0) or 0),
                }
                for bot in bots
            ],
        }


def run_scenario(
    scenario: Scenario,
    bots: List[Any],
    world: Any,
    *,
    on_step: Optional[Callable[[int, Any, List[Any]], None]] = None,
    stop_when: Optional[Callable[[Any, List[Any]], bool]] = None,
) -> Dict[str, Any]:
    return ScenarioRunner(scenario, on_step=on_step, stop_when=stop_when).run(bots, world)
