# agi_evolution/applications/evolution/evolve.py
"""
[ru] Генетический алгоритм для предиктора инстинктов (FCFF): эволюция числа
слоёв/нейронов и весов. Обучается ТОЛЬКО предиктор, прочие части генома —
базовые.
[en] Genetic algorithm for the instinct predictor (FCFF): evolution of the
number of layers/neurons and the weights. Only the predictor is trained; other
genome parts stay default.

Fitness runs headless scenarios through the Universe (no pygame). Weights are
evolved, not gradient-trained, so no torch is required.
"""

from __future__ import annotations

import copy
import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.entities.predictor import Predictor, random_predictor
from agi_evolution.applications.simulation.scenario_store import normalize_definition
from agi_evolution.applications.simulation.scenario_runtime import build_universe

FitnessFn = Callable[[Predictor], float]


@dataclass
class EvolveConfig:
    population_size: int = 40
    generations: int = 50
    elite: int = 4
    tournament: int = 4
    mutation_rate: float = 0.15
    crossover_rate: float = 0.5
    seed: int = 0
    hidden: List[int] = field(default_factory=lambda: [8, 6])
    extra: Dict[str, Any] = field(default_factory=dict)


def _tournament(scored: List[tuple], rng: random.Random, k: int) -> Predictor:
    picks = [scored[rng.randrange(len(scored))] for _ in range(max(1, k))]
    return max(picks, key=lambda item: item[0])[1]


def evolve(
    fitness_fn: FitnessFn,
    config: Optional[EvolveConfig] = None,
    *,
    initial: Optional[Sequence[Predictor]] = None,
    on_generation: Optional[Callable[[int, float, float], None]] = None,
) -> Dict[str, Any]:
    """[ru] Запустить GA. Возвращает лучший предиктор и историю фитнесов."""
    """[en] Run the GA. Returns the best predictor and the fitness history."""
    config = config or EvolveConfig()
    rng = random.Random(config.seed)
    if initial:
        population = [ind.clone() for ind in initial][: config.population_size]
    else:
        population = [
            random_predictor(hidden=list(config.hidden), seed=rng.randint(0, 10 ** 9))
            for _ in range(config.population_size)
        ]
    while len(population) < config.population_size:
        population.append(
            random_predictor(hidden=list(config.hidden), seed=rng.randint(0, 10 ** 9))
        )

    best: Optional[Predictor] = None
    best_fitness = float("-inf")
    history: List[Dict[str, float]] = []

    for generation in range(max(1, config.generations)):
        scored = sorted(
            ((fitness_fn(individual), individual) for individual in population),
            key=lambda item: item[0],
            reverse=True,
        )
        top_fitness, top_individual = scored[0]
        average = sum(score for score, _ in scored) / len(scored)
        history.append(
            {"generation": generation, "best": top_fitness, "avg": average}
        )
        if top_fitness > best_fitness:
            best_fitness = top_fitness
            best = top_individual.clone()
        if on_generation is not None:
            on_generation(generation, top_fitness, average)

        elite_count = max(0, min(config.elite, len(scored)))
        next_population = [individual.clone() for _, individual in scored[:elite_count]]
        while len(next_population) < config.population_size:
            parent_a = _tournament(scored, rng, config.tournament)
            if rng.random() < config.crossover_rate:
                parent_b = _tournament(scored, rng, config.tournament)
                child = parent_a.crossover(parent_b, rng)
            else:
                child = parent_a.clone()
            child.mutate(rng, config.mutation_rate)
            next_population.append(child)
        population = next_population

    return {"best": best, "best_fitness": best_fitness, "history": history}


def _score_universe(universe: Any, bot: Any) -> float:
    metrics = universe.metrics()
    score = 0.0
    if universe.state == "finished" and universe.success:
        score += 100.0
    max_steps = max(1, int(metrics.get("max_steps", 1) or 1))
    score += 30.0 * (int(metrics.get("step", 0)) / max_steps)
    score += 2.0 * int(metrics.get("food_collected", 0))
    score += 3.0 * int(metrics.get("prey_caught", 0))
    score += 0.3 * float(metrics.get("explored_percent", 0.0))
    score += 0.2 * float(metrics.get("total_health", 0.0))
    if metrics.get("predator_struck"):
        score -= 10.0
    if int(metrics.get("alive", 0)) <= 0:
        score -= 50.0
    return score


def make_scenario_fitness(
    scenarios: Sequence[Dict[str, Any]],
    seeds: Sequence[int],
    *,
    max_steps: Optional[int] = None,
) -> FitnessFn:
    """[ru] Фитнес: сумма баллов по набору сценариев и сидов."""
    """[en] Fitness: the summed score across a set of scenarios and seeds."""
    def fitness(predictor: Predictor) -> float:
        total = 0.0
        for scenario in scenarios:
            for seed in seeds:
                definition = normalize_definition(copy.deepcopy(scenario))
                definition["seed"] = int(seed)
                if max_steps is not None:
                    definition["max_steps"] = int(max_steps)
                genome = BotGenome.default()
                genome.predictor = predictor.to_dict()
                bot = Bot.spawn(genome, seed=int(seed))
                try:
                    universe = build_universe(definition, bot)
                    universe.execute("start")
                    steps = int(definition.get("max_steps", 200) or 200)
                    for _ in range(max(1, steps)):
                        universe.execute("step")
                        if universe.state == "finished":
                            break
                    total += _score_universe(universe, bot)
                except Exception:  # pragma: no cover - keep the GA alive
                    total -= 50.0
        return total

    return fitness


def save_best_predictor(
    predictor: Predictor,
    path: str,
    *,
    fitness: Optional[float] = None,
) -> Dict[str, Any]:
    """[ru] Сохранить лучший предиктор в JSON-файл (геном рядом)."""
    """[en] Save the best predictor to a JSON file (with a genome alongside)."""
    genome = BotGenome.default()
    genome.predictor = predictor.to_dict()
    payload = {
        "fitness": fitness,
        "predictor": predictor.to_dict(),
        "genome": genome.to_dict(),
    }
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(target), "fitness": fitness, "layers": list(predictor.layers)}


# [ru] Bot импортируем лениво, чтобы не тянуть runtime на импорте модуля.
# [en] Import Bot lazily so importing this module does not pull runtime.
from agi_evolution.runtime.agent import Bot  # noqa: E402  (application layer)
