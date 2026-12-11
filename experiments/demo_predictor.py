#!/usr/bin/env python3
# experiments/demo_predictor.py
"""
[ru] Демонстрация работы предиктора инстинктивных реакций (FCFF):
  1) короткая GA-тренировка (фитнес растёт);
  2) «читаемый» предиктор-учитель: вектор признаков -> сеть -> softmax -> действие
     на типовых ситуациях (хищник, огонь, ранен, еда, спокойно, соплеменник);
  3) живой прогон бота с этим предиктором (кто принял решение).
[en] Demo of the instinct predictor (FCFF): a short GA run, a readable
"teacher" predictor mapping features -> network -> softmax -> action across
typical situations, and a live bot trace showing who made the decision.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.domain.entities.predictor import (
    DEFAULT_ACTIONS,
    FEATURE_NAMES,
    Predictor,
)
from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.values.action import Perception
from agi_evolution.runtime.agent import Bot
from agi_evolution.runtime.embodiment.grid_body import GridBody
from agi_evolution.environment import Universe, UniverseConfig
from agi_evolution.applications.evolution import (
    EvolveConfig,
    evolve,
    make_scenario_fitness,
)
from agi_evolution.applications.simulation.scenario_store import default_definition


def teacher_predictor() -> Predictor:
    """[ru] Линейный предиктор с читаемой логикой (для наглядности)."""
    """[en] A linear predictor with readable logic (for illustration)."""
    n_in = len(FEATURE_NAMES)
    idx = {name: i for i, name in enumerate(FEATURE_NAMES)}

    def row(**weights) -> list:
        values = [0.0] * n_in
        for name, weight in weights.items():
            values[idx[name]] = float(weight)
        return values

    # logits = W · features + b  (по одному вектору на действие)
    rows = {action: [0.0] * n_in for action in DEFAULT_ACTIONS}
    def add(action, **weights):
        for name, weight in weights.items():
            rows[action][idx[name]] += float(weight)

    add("flee", predator_vision=6.0, threat=4.0, predator_smell=3.0, loud_sound=1.0)
    add("retreat", burn_smell=6.0, crackling=6.0, fire_temperature=4.0, touch_heat=4.0)
    add("approach", food_detected=3.0, food_smell=2.0)
    add("grab", food_detected=5.0, food_smell=4.0, prey_adjacent=4.0)
    add("eat", hunger=5.0)
    add("explore", health_ratio=2.0, novelty=2.0)
    add("greet", kin_nearby=3.0)
    add("share_food", kin_nearby=1.0, food_detected=-1.0)

    biases = {
        "flee": -4.0,
        "retreat": -4.0,
        "approach": -2.5,
        "grab": -4.0,
        "eat": -3.0,
        "explore": -2.0,
        "greet": -2.5,
        "share_food": -3.0,
        "share_knowledge": -5.0,
    }
    weights = [[rows[action] for action in DEFAULT_ACTIONS]]
    bias = [[biases[action] for action in DEFAULT_ACTIONS]]
    return Predictor(
        [n_in, len(DEFAULT_ACTIONS)],
        features=list(FEATURE_NAMES),
        actions=list(DEFAULT_ACTIONS),
        weights=weights,
        biases=bias,
    )


def show_situations(predictor: Predictor) -> None:
    situations = {
        "Хищник в поле зрения": {"predator_vision": 1.0, "threat": 1.0, "health_ratio": 1.0},
        "Запах гари + треск (огонь)": {"burn_smell": 1.0, "crackling": 0.5, "fire_temperature": 1.0},
        "Ранен и голоден": {"hunger": 0.7, "health_ratio": 0.3},
        "Еда/добыча рядом": {"food_detected": 1.0, "food_smell": 1.0},
        "Спокойно, здоров": {"health_ratio": 1.0, "hunger": 0.0, "novelty": 0.5},
        "Соплеменник рядом": {"kin_nearby": 1.0, "health_ratio": 1.0},
    }
    print("\n=== 2. Реакция предиктора на типовые ситуации ===")
    print(f"{'ситуация':<30} {'действие':<16} {'уверенность':>11}   топ-3 вероятностей")
    for title, features in situations.items():
        perception = Perception(features)
        probs = predictor.forward(predictor.feature_vector(perception))
        ranked = sorted(zip(DEFAULT_ACTIONS, probs), key=lambda kv: kv[1], reverse=True)
        top = ", ".join(f"{a}={p:.2f}" for a, p in ranked[:3])
        print(f"{title:<30} {ranked[0][0]:<16} {ranked[0][1]:>11.2f}   {top}")


def short_ga():
    def scenario(name, criteria, *, goal=None, objects=None, steps=60):
        definition = default_definition(width=14, height=14, relief=False)
        definition.update(
            {
                "name": name,
                "success_criteria": dict(criteria),
                "max_steps": steps,
                "bot_start": {"x": 0.0, "z": 0.0, "heading": 0},
                "objects": list(objects or []),
            }
        )
        if goal is not None:
            definition["goal"] = [float(goal[0]), float(goal[1])]
        return definition

    scenarios = [
        scenario("goal", {"reach_goal": True}, goal=(0, 3), steps=40),
        scenario(
            "food",
            {"collect_all_food": True, "min_food_collected": 2},
            objects=[{"kind": "food", "x": 2, "z": 0}, {"kind": "food", "x": 0, "z": 2}],
            steps=80,
        ),
        scenario(
            "predator",
            {"escape_predator": True, "survive_steps": 40},
            objects=[{"kind": "predator", "x": 0, "z": 4}],
            steps=60,
        ),
        scenario(
            "fire",
            {"min_food_collected": 1, "min_health": 40},
            objects=[{"kind": "fire", "x": 0, "z": 3}, {"kind": "food", "x": 2, "z": 2}],
            steps=60,
        ),
    ]
    fitness = make_scenario_fitness(scenarios, [1], max_steps=60)
    config = EvolveConfig(population_size=16, generations=10, elite=3, tournament=3, seed=7)
    print("\n=== 1. Короткая GA-тренировка предиктора ===")
    result = evolve(fitness, config, on_generation=lambda g, b, a: print(f"  поколение {g:>2}: лучший={b:8.2f} средний={a:8.2f}"))
    print(f"  Итог: фитнес={result['best_fitness']:.2f}, слои={result['best'].layers}")
    return result["best"]


def live_trace(predictor: Predictor) -> None:
    print("\n=== 3. Живой прогон бота с предиктором (хищник + огонь) ===")
    universe = Universe(UniverseConfig(seed=1, max_steps=30, predator_range=5.0))
    genome = BotGenome.default()
    genome.predictor = predictor.to_dict()
    bot = Bot.spawn(genome, seed=1)
    universe.add_bot(bot, x=0, z=0)
    universe.add_predator(0, 4)
    universe.add_fire(0, -4)
    universe.execute("start")
    print(f"{'шаг':>4} {'действие':>12} {'источник':>10} {'позиция':>12}")
    for _ in range(30):
        universe.execute("step")
        decision = bot.last_decision
        if decision is None:
            continue
        print(f"{universe.step_index:>4} {decision.action.kind:>12} {decision.source_level:>10} "
              f"{(round(universe._bot_x(bot),1), round(universe._bot_z(bot),1))!s:>12}")
        if universe.state == "finished":
            break
    print(f"Итог: состояние={universe.state}, шагов={universe.step_index}, "
          f"здоровье={bot.health:.0f}")


def main() -> int:
    best = short_ga()
    teacher = teacher_predictor()
    print("\nТопология предиктора-учителя:", teacher.layers,
          "(входы:", len(FEATURE_NAMES), "признаков, выходы:", len(DEFAULT_ACTIONS), "действий)")
    show_situations(teacher)
    live_trace(teacher)
    print(f"\n(GA-предиктор: слои={best.layers}, фитнес={None if best is None else 'см. выше'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
