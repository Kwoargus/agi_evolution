#!/usr/bin/env python3
# experiments/train_scenario7.py
"""
[ru] Обучение предиктора инстинктов на Сценарии 7 «укрытие» (укрытия, два
хищника, еда, огонь, цель) с добавлением соплеменника, и демонстрация того, как
предиктор ведёт бота (с логом решений: рефлекс/инстинкт).
[en] Train the instinct predictor on Scenario 7 (shelters, two predators, food,
fire, goal) with a kinsman added, and demonstrate how the predictor drives the
bot (with a decision log: reflex/instinct).
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.applications.evolution import EvolveConfig, evolve, save_best_predictor
from agi_evolution.applications.evolution.evolve import _score_universe
from agi_evolution.applications.simulation.scenario_store import ScenarioStore
from agi_evolution.applications.simulation.scenario_runtime import build_universe
from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.entities.predictor import Predictor
from agi_evolution.runtime.agent import Bot

SCENARIO_ID = "c2b7bf7804bc"  # Тест7 укрытие


def scenario_fitness(scenario, seeds, max_steps):
    """[ru] Фитнес: прогон сценария с соплеменником, сумма баллов по сидам."""
    """[en] Fitness: run the scenario with a kinsman, summed score over seeds."""
    import copy

    def fitness(predictor: Predictor) -> float:
        total = 0.0
        for seed in seeds:
            definition = copy.deepcopy(scenario)
            definition["seed"] = int(seed)
            definition["max_steps"] = int(max_steps)
            genome = BotGenome.default()
            genome.predictor = predictor.to_dict()
            bot = Bot.spawn(genome, seed=int(seed))
            universe = build_universe(definition, bot)
            # [ru] Соплеменник (помощник) рядом со стартом.
            universe.add_kin(Bot.spawn_kin(seed=int(seed)), x=0, z=0)
            universe.execute("start")
            for _ in range(int(max_steps)):
                universe.execute("step")
                if universe.state == "finished":
                    break
            total += _score_universe(universe, bot)
        return total

    return fitness


def demonstrate(scenario, predictor: Predictor, seed: int = 1, steps: int = 60) -> None:
    print("\n=== Демонстрация: предиктор ведёт бота в Сценарии 7 ===")
    import copy

    definition = copy.deepcopy(scenario)
    definition["seed"] = seed
    definition["max_steps"] = steps
    genome = BotGenome.default()
    genome.predictor = predictor.to_dict()
    bot = Bot.spawn(genome, seed=seed)
    universe = build_universe(definition, bot)
    universe.add_kin(Bot.spawn_kin(seed=seed), x=0, z=0)
    universe.execute("start")

    print(f"{'шаг':>4} {'действие':>14} {'уровень':>10} {'правило':>22}")
    for _ in range(steps):
        universe.execute("step")
        decision = bot.last_decision
        if decision is None:
            continue
        if universe.step_index <= 40 or universe.state == "finished":
            print(f"{universe.step_index:>4} {decision.action.kind:>14} "
                  f"{decision.source_level:>10} {str(decision.rule_id):>22}")
        if universe.state == "finished":
            break
    metrics = universe.metrics()
    print(f"Итог: состояние={universe.state} success={universe.success} reason={universe.finish_reason}")
    print(f"  еда={metrics['food_collected']} добыча={metrics['prey_caught']} "
          f"карта={metrics['explored_percent']}% цель={universe._goal_reached} "
          f"здоровье={bot.health:.0f} greetings={metrics['greetings']} "
          f"food_shared={metrics['food_shared']} knowledge_shared={metrics['knowledge_shared']}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Train predictor on Scenario 7")
    parser.add_argument("--population", type=int, default=16)
    parser.add_argument("--generations", type=int, default=10)
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2])
    parser.add_argument("--max-steps", type=int, default=150)
    parser.add_argument("--out", default="data/predictors/best_predictor_scenario7.json")
    args = parser.parse_args()

    scenario = ScenarioStore().load(SCENARIO_ID)
    print(f"Сценарий: {scenario.get('name')} (id={SCENARIO_ID}), "
          f"укрытий={sum(1 for o in scenario['objects'] if o['kind']=='shelter')}, "
          f"хищников={sum(1 for o in scenario['objects'] if o['kind']=='predator')}")

    fitness = scenario_fitness(scenario, list(args.seeds), args.max_steps)
    config = EvolveConfig(
        population_size=args.population,
        generations=args.generations,
        elite=3,
        tournament=3,
        mutation_rate=0.15,
        seed=1,
    )
    started = time.time()
    result = evolve(
        fitness,
        config,
        on_generation=lambda g, b, a: print(f"  поколение {g:>2}: лучший={b:9.2f} средний={a:9.2f}"),
    )
    saved = save_best_predictor(result["best"], args.out, fitness=result["best_fitness"])
    print(f"Обучение за {time.time()-started:.1f} c: фитнес={result['best_fitness']:.2f}, "
          f"слои={saved['layers']}, файл={saved['path']}")

    # [ru] Сохраняем бота с обученным предиктором в хранилище ботов, чтобы его
    #      можно было выбрать в приложении ("Выбрать сохранённого").
    # [en] Store a bot with the trained predictor so it can be picked in the app.
    from agi_evolution.applications.simulation.bot_store import BotStore

    genome = BotGenome.default()
    genome.predictor = result["best"].to_dict()
    trained_bot = Bot.spawn(genome, seed=1)
    bot_info = BotStore().save(trained_bot)
    print(f"Бот с предиктором сохранён: {bot_info['full_name']} ({bot_info['bot_id'][:8]})")

    demonstrate(scenario, result["best"], seed=1, steps=60)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
