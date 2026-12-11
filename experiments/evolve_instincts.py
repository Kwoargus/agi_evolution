#!/usr/bin/env python3
# experiments/evolve_instincts.py
"""
[ru] Обучение предиктора инстинктов генетическим алгоритмом (50 поколений по
умолчанию). Обучается только предиктор FCFF; результат — JSON с весами и геномом.
[en] Train the instinct predictor with a genetic algorithm (50 generations by
default). Only the FCFF predictor is trained; the result is a JSON with weights
and a genome.

Usage:
    python3 experiments/evolve_instincts.py --generations 50 --population 40
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.applications.simulation.scenario_store import default_definition
from agi_evolution.applications.evolution import (
    EvolveConfig,
    evolve,
    make_scenario_fitness,
    save_best_predictor,
)


def _scenario(name, criteria, *, goal=None, objects=None, max_steps=200):
    definition = default_definition(width=16, height=16, relief=False)
    definition.update(
        {
            "name": name,
            "success_criteria": dict(criteria),
            "max_steps": int(max_steps),
            "bot_start": {"x": 0.0, "z": 0.0, "heading": 0},
            "objects": list(objects or []),
        }
    )
    if goal is not None:
        definition["goal"] = [float(goal[0]), float(goal[1])]
    return definition


def default_scenarios():
    """[ru] Небольшой набор тренировочных сценариев для GA."""
    """[en] A small set of training scenarios for the GA."""
    return [
        _scenario("goal", {"reach_goal": True}, goal=(0, 3), max_steps=60),
        _scenario(
            "food",
            {"collect_all_food": True, "min_food_collected": 3},
            objects=[
                {"kind": "food", "x": 2, "z": 0},
                {"kind": "food", "x": 0, "z": 2},
                {"kind": "food", "x": -2, "z": 0},
            ],
            max_steps=120,
        ),
        _scenario(
            "predator",
            {"escape_predator": True, "survive_steps": 60},
            objects=[{"kind": "predator", "x": 0, "z": 4}],
            max_steps=90,
        ),
        _scenario(
            "fire",
            {"min_food_collected": 1, "min_health": 50},
            objects=[{"kind": "fire", "x": 0, "z": 3}, {"kind": "food", "x": 2, "z": 2}],
            max_steps=90,
        ),
    ]


def load_scenarios(paths):
    import json

    scenarios = []
    for path in paths or []:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        scenarios.append(data)
    return scenarios


def main() -> int:
    parser = argparse.ArgumentParser(description="Evolve the instinct predictor")
    parser.add_argument("--population", type=int, default=40)
    parser.add_argument("--generations", type=int, default=50)
    parser.add_argument("--elite", type=int, default=4)
    parser.add_argument("--tournament", type=int, default=4)
    parser.add_argument("--mutation", type=float, default=0.15)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--max-steps", type=int, default=120)
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    parser.add_argument("--scenarios", nargs="*", default=None)
    parser.add_argument("--out", default="data/predictors/best_predictor.json")
    args = parser.parse_args()

    scenarios = load_scenarios(args.scenarios) or default_scenarios()
    seeds = list(args.seeds)
    print(f"Эволюция предиктора: pop={args.population} gen={args.generations} "
          f"scenarios={len(scenarios)} seeds={seeds}")

    fitness = make_scenario_fitness(scenarios, seeds, max_steps=args.max_steps)
    config = EvolveConfig(
        population_size=args.population,
        generations=args.generations,
        elite=args.elite,
        tournament=args.tournament,
        mutation_rate=args.mutation,
        seed=args.seed,
    )

    started = time.time()

    def on_generation(generation, best, average):
        print(f"gen {generation:>3}: best={best:8.2f} avg={average:8.2f}")

    result = evolve(fitness, config, on_generation=on_generation)
    saved = save_best_predictor(result["best"], args.out, fitness=result["best_fitness"])
    print(f"Готово за {time.time() - started:.1f} c. Лучший фитнес={result['best_fitness']:.2f}, "
          f"слои={saved['layers']}, файл={saved['path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
