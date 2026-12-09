# agi_evolution/applications/simulation/demo_universe.py
"""
[ru] Головной демонстрационный прогон Universe без pygame.
[en] Headless Universe demo run.

Run with:
    python3 -m agi_evolution.applications.simulation.demo_universe

The demo shows the developer command API, editable terrain, object logic,
sensory injection and a complete scenario. A pygame renderer can later read
``Universe.snapshot()`` without changing the engine.
"""

from __future__ import annotations

from typing import Any, Tuple

from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.environment import Universe, UniverseConfig
from agi_evolution.runtime.agent import Bot
from agi_evolution.runtime.embodiment import GridBody


def build_demo_universe(seed: int = 7) -> Tuple[Universe, Bot]:
    """[ru] Собрать небольшую сцену: лес, вода, еда, огонь, хищник и бот."""
    """[en] Build a small scene: forest, water, food, fire, predator and bot."""
    config = UniverseConfig(
        width=20,
        height=20,
        seed=seed,
        mode="demo",
        scenario="forest-food",
        max_steps=60,
        task="найти еду и выжить",
        success_criteria={"min_food_collected": 1},
    )
    universe = Universe(config)

    universe.execute("paint", terrain="forest", x0=-9, z0=-9, x1=-2, z1=-2)
    universe.execute("paint", terrain="water", x0=3, z0=-9, x1=8, z1=-3)
    universe.execute("set_terrain", x=0, z=0, terrain="road")
    universe.execute("set_terrain", x=0, z=1, terrain="grass")

    universe.add_food(0, 1)
    universe.add_food(-5, -5)
    universe.add_food(6, 4)
    universe.add_fire(4, 4, metadata={"fuel": 12.0})
    universe.add_prey(-6, 3)
    universe.add_predator(7, 5)

    body = GridBody(x=0, z=0, heading=0, seed=seed)
    bot = Bot(BotGenome.default(), body)
    universe.add_bot(bot)
    universe.set_goal((0, 1))

    # [ru] Среда подаёт сигнал через сеттер органа чувств.
    # [en] The environment injects a signal through a sensory setter.
    universe.notify_bot(
        bot,
        "sound",
        {"value": 0.6, "text": "далёкий рык"},
        source="demo",
    )
    return universe, bot


def main() -> None:
    universe, bot = build_demo_universe()
    print(universe)
    print("start:", universe.execute("start"))
    result = universe.execute("run", steps=universe.config.max_steps)
    print(
        "result:",
        {
            "state": result["state"],
            "step": result["step"],
            "success": result["success"],
            "reason": result["finish_reason"],
            "food_collected": result["food_collected"],
            "alive": result["alive"],
        },
    )
    print("bot:", bot.summary()["body"])
    print("recent logs:")
    for entry in universe.logs_view(limit=8):
        print(f"  [{entry['step']}] {entry['scope']}/{entry['event']} {entry['data']}")


if __name__ == "__main__":
    main()
