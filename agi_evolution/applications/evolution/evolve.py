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
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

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


def _criteria_progress(metrics: Dict[str, Any], criteria: Dict[str, Any]) -> Tuple[int, int]:
    """[ru] Сколько задач сценария уже выполнено: (выполнено, всего).
    Это частичный кредит: он ведёт алгоритм к задачам сценария, а не только
    к выживанию на месте.
    [en] How many scenario tasks are already met: (met, total). This partial
    credit steers the algorithm towards the scenario tasks instead of merely
    surviving in place."""
    if not criteria:
        return (0, 0)
    checks: List[bool] = []
    # [ru] Те же правила, что и у Вселенной: задачи проверяются по игрокам,
    #      соплеменник не помогает их закрыть.
    # [en] The same rules as the Universe: tasks are judged on player bots, a
    #      kinsman does not help to close them.
    alive = int(metrics.get("player_alive", metrics.get("alive", 0)))
    players = max(1, int(metrics.get("players", 0) or 1))
    collected = int(metrics.get("player_food_collected", metrics.get("food_collected", 0)))
    if criteria.get("collect_all_food"):
        remaining = int(metrics.get("food", 0)) + int(metrics.get("prey", 0))
        initial = int(metrics.get("initial_food", 0)) + int(metrics.get("initial_prey", 0))
        checks.append(initial > 0 and remaining == 0)
    if "min_food_collected" in criteria:
        checks.append(collected >= int(criteria["min_food_collected"]))
    if "min_prey_caught" in criteria:
        checks.append(int(metrics.get("prey_caught", 0)) >= int(criteria["min_prey_caught"]))
    if "min_alive" in criteria:
        checks.append(alive >= int(criteria["min_alive"]))
    if "min_health" in criteria:
        total_health = float(
            metrics.get("player_total_health", metrics.get("total_health", 0.0))
        )
        health = total_health / max(1, alive or players)
        checks.append(alive > 0 and health >= float(criteria["min_health"]))
    if "survive_steps" in criteria:
        checks.append(int(metrics.get("step", 0)) >= int(criteria["survive_steps"]))
    if "min_explored_percent" in criteria:
        checks.append(float(metrics.get("explored_percent", 0.0)) >= float(criteria["min_explored_percent"]))
    if criteria.get("reach_goal"):
        checks.append(bool(metrics.get("goal_reached")))
    if criteria.get("escape_predator"):
        checks.append(
            int(metrics.get("initial_predators", 0)) > 0
            and not metrics.get("predator_adjacent")
            and alive > 0
        )
    return (sum(1 for ok in checks if ok), len(checks))


def _score_universe(universe: Any, bot: Any) -> float:
    metrics = universe.metrics()
    score = 0.0
    if universe.state == "finished" and universe.success:
        score += 100.0
    max_steps = max(1, int(metrics.get("max_steps", 1) or 1))
    score += 30.0 * (int(metrics.get("step", 0)) / max_steps)
    score += 2.0 * int(metrics.get("food_collected", 0))
    score += 3.0 * int(metrics.get("prey_caught", 0))
    # [ru] Исследование важно: без него бот не находит укрытия, еду и цель,
    #      поэтому блуждание вознаграждается сильнее, чем простой набор шагов.
    # [en] Exploration matters: without it the bot finds no shelters, food or
    #      goal, so roaming is rewarded more than merely accumulating steps.
    score += 0.5 * float(metrics.get("explored_percent", 0.0))
    score += 0.2 * float(metrics.get("total_health", 0.0))
    # [ru] Огонь калечит: за каждый потерянный от ожога пункт здоровья штраф.
    #      Укрытие поощряется умеренно и с потолком: оно спасает, но не должно
    #      становиться домом на весь прогон — иначе алгоритм просто прячется и
    #      не выполняет сценарий.
    # [en] Fire maims: every health point lost to a burn is a penalty. Shelter
    #      use is rewarded mildly and only up to a cap — it saves the bot but
    #      must not become a home for the whole episode, otherwise the algorithm
    #      just hides instead of completing the scenario.
    score -= 2.0 * float(metrics.get("fire_damage_taken", 0.0))
    score += 0.2 * min(40.0, float(metrics.get("sheltered_steps", 0.0)))
    score += 0.3 * min(30.0, float(metrics.get("healed_in_shelter", 0.0)))
    if metrics.get("goal_reached"):
        score += 15.0
    if metrics.get("predator_struck"):
        score -= 10.0
    # [ru] Задача «уйти от хищника» считается по всей истории: если хоть раз
    #      хищник встал впритык, бот уже не выполнил условие.
    # [en] The "escape the predator" task is judged over the whole history: if a
    #      predator ever came adjacent, the condition is already broken.
    if metrics.get("predator_adjacent"):
        score -= 15.0
    if int(metrics.get("alive", 0)) <= 0:
        score -= 50.0
    # [ru] Частичный кредит за выполненные задачи сценария.
    # [en] Partial credit for the scenario tasks that are already met.
    criteria = {}
    config = getattr(universe, "config", None)
    if config is not None:
        criteria = dict(getattr(config, "success_criteria", None) or {})
    met, total = _criteria_progress(metrics, criteria)
    if total:
        score += 8.0 * met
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
