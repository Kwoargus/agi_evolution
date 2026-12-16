#!/usr/bin/env python3
# experiments/train_scenario7.py
"""
[ru] Обучение предиктора инстинктов на Сценарии 7 «укрытие» (укрытия, два
хищника, еда, огонь, цель) с добавлением соплеменника, и демонстрация того, как
предиктор ведёт бота (с логом решений: рефлекс/инстинкт).

Скрипт берёт сохранённого бота, приводит его геном к текущим базовым правилам
(дописывает rf-fire-avoid и in-shelter-from-predator и обновляет их условия),
дообучает предиктор на 24 признаках и 10 действиях и записывает результат в того
же бота.
[en] Train the instinct predictor on Scenario 7 (shelters, two predators, food,
fire, goal) with a kinsman added, and demonstrate how the predictor drives the
bot (with a decision log: reflex/instinct).

The script takes the stored bot, brings its genome up to date with the current
base rules (adds rf-fire-avoid and in-shelter-from-predator and refreshes their
conditions), retrains the predictor on 24 features and 10 actions, and writes the
result back into the same bot.
"""

from __future__ import annotations

import argparse
import copy
import json
import random
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.applications.evolution import EvolveConfig, evolve, save_best_predictor
from agi_evolution.applications.evolution.evolve import _criteria_progress, _score_universe
from agi_evolution.applications.simulation.scenario_store import ScenarioStore
from agi_evolution.applications.simulation.scenario_runtime import build_universe
from agi_evolution.domain.entities.genome import (
    BotGenome,
    _default_instinct_patterns,
    _default_reflex_rules,
)
from agi_evolution.domain.entities.predictor import (
    DEFAULT_ACTIONS,
    FEATURE_NAMES,
    Predictor,
    random_predictor,
)
from agi_evolution.runtime.agent import Bot

SCENARIO_ID = "c2b7bf7804bc"  # Тест7 укрытие
BOT_ID = "2393e2b8-602a-4eb2-9fd9-59d8a7d98ad6"  # Богданов Александр Дмитриевич


# ------------------------------------------------------------------ genome
# [ru] Правила, определение которых принадлежит движателю: их условия
#      перенимаются из текущих базовых правил, потому что обучение правит только
#      веса предиктора.
# [en] Rules whose definition belongs to the engine: their conditions are taken
#      from the current base rules, because training only edits predictor weights.
ENGINE_RULE_KEYS = {
    "reflex_rules": _default_reflex_rules,
    "instinct_patterns": _default_instinct_patterns,
}

# [ru] Поля, которые геном дописывает сам при загрузке (BotGenome._ensure_ids).
#      Сравнивать правило с базовым нужно уже с ними, иначе каждое сохранение
#      рапортует об «обновлении» правил, в которых поменялась только служебная
#      запись, и настоящая правка тонет в шуме.
# [en] Fields the genome appends to itself on load (BotGenome._ensure_ids). The
# comparison against the base rule must already include them, otherwise every run
# reports an "update" of rules whose only change was bookkeeping, and real drift
# gets lost in the noise.
ENGINE_BOOKKEEPING = {
    "reflex_rules": {"priority": 1.0, "params": {}},
    "instinct_patterns": {"priority": 1.0, "tolerance": 0.3, "min_score": 0.3},
}


def with_bookkeeping(key: str, rule: Dict[str, Any]) -> Dict[str, Any]:
    """[ru] Базовое правило в том виде, в каком его хранит геном.
    [en] The base rule as the genome stores it."""
    rule = copy.deepcopy(rule)
    for field, value in ENGINE_BOOKKEEPING[key].items():
        rule.setdefault(field, copy.deepcopy(value))
    if key == "reflex_rules":
        rule.setdefault("signal_threshold", rule.get("threshold", 0.5))
    return rule


def merge_default_rules(genome: BotGenome) -> Tuple[List[str], List[str]]:
    """[ru] Привести геном к текущим базовым правилам: дописать те, которых нет
    (по id), и обновить уже записанные правила движателя тем же id. Предиктор
    обучает только веса, а условия рефлексов и комплексов — часть движателя,
    поэтому старый сохранённый бот должен получить современные условия
    (rf-fire-avoid, in-shelter-from-predator), иначе он продолжает вести себя по
    прежним правилам. Возвращает (добавленные id, обновлённые id).
    [en] Bring the genome up to date with the current base rules: append the ones
    it is missing (matched by id) and refresh the stored rules that share an id
    with a default. Training only tunes the predictor weights, while reflex and
    instinct conditions belong to the engine, so an old stored bot must receive
    the modern conditions (rf-fire-avoid, in-shelter-from-predator); otherwise it
    keeps behaving by its outdated rules. Returns (added ids, updated ids)."""
    added: List[str] = []
    updated: List[str] = []
    for key, defaults_for in ENGINE_RULE_KEYS.items():
        rules = getattr(genome, key)
        if not isinstance(rules, list):
            genome.set(key, [])
            rules = getattr(genome, key)
        by_id = {str(rule.get("id")): rule for rule in rules}
        for rule in defaults_for():
            rule_id = str(rule.get("id"))
            expected = with_bookkeeping(key, rule)
            current = by_id.get(rule_id)
            if current is None:
                rules.append(copy.deepcopy(rule))
                added.append(rule_id)
            elif current != expected:
                current.clear()
                current.update(copy.deepcopy(rule))
                updated.append(rule_id)
    genome._ensure_ids()
    return added, updated


def warm_start(old: Optional[Dict[str, Any]], seed: int = 7) -> Optional[Predictor]:
    """[ru] Перенести выученные веса в новую схему (24 признака, 10 действий):
    старые колонки признаков переставляются по каноническому порядку, новые
    признаки и новое действие "hide" получают небольшие случайные веса.
    [en] Carry the learned weights into the new schema (24 features, 10 actions):
    old feature columns are reordered to the canonical order, and the new
    features plus the new "hide" action start with small random weights."""
    predictor = Predictor.from_dict(old)
    if predictor is None:
        return None
    rng = random.Random(seed)
    features, actions = list(FEATURE_NAMES), list(DEFAULT_ACTIONS)
    weights = copy.deepcopy(predictor.weights)
    biases = copy.deepcopy(predictor.biases)

    # [ru] Входной слой: канонический порядок признаков.
    # [en] Input layer: canonical feature order.
    first = weights[0]
    weights[0] = [
        [
            row[predictor.features.index(name)]
            if name in predictor.features
            else rng.uniform(-0.25, 0.25)
            for name in features
        ]
        for row in first
    ]

    # [ru] Выходной слой: канонический порядок действий, новый нейрон "hide".
    # [en] Output layer: canonical action order, a fresh neuron for "hide".
    last = len(weights) - 1
    old_rows, old_bias = weights[last], biases[last]
    width = predictor.layers[-2] if len(predictor.layers) >= 2 else len(features)
    rows: List[List[float]] = []
    out_biases: List[float] = []
    for name in actions:
        if name in predictor.actions:
            index = predictor.actions.index(name)
            rows.append(list(old_rows[index]))
            out_biases.append(old_bias[index])
        else:
            rows.append([rng.uniform(-0.2, 0.2) for _ in range(width)])
            out_biases.append(rng.uniform(-0.1, 0.1))
    weights[last], biases[last] = rows, out_biases

    layers = [len(features), *predictor.layers[1:-1], len(actions)]
    result = Predictor(
        layers,
        features=features,
        actions=actions,
        weights=weights,
        biases=biases,
        enabled=True,
    )
    errors = result.validate()
    return None if errors else result


def warm_weights(path: Optional[str], genome: BotGenome) -> Tuple[Optional[Dict[str, Any]], str]:
    # [ru] Откуда GA берёт первые веса: из файла лучшего прежнего предиктора, если он
    #      есть и подходит под схему, иначе из генома самого бота. Так обучение
    #      продолжается с выученного, а не начинается заново.
    # [en] Where the GA takes its first weights: from the file of the best previous
    #      predictor when it exists and fits the scheme, otherwise from the bot's own
    #      genome. Training then continues from what was learned instead of restarting.
    if path:
        file = Path(path)
        if not file.is_absolute():
            file = ROOT / file
        if file.is_file():
            raw = json.loads(file.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                raw = raw.get("predictor", raw)
            return raw, str(file)
        print(f"Предиктор {path} не найден: стартуем с весов бота")
    return genome.predictor, "геном бота"


# ---------------------------------------------------------------- simulation
def run_scenario(
    scenario: Dict[str, Any],
    genome: BotGenome,
    predictor: Optional[Predictor],
    *,
    seed: int,
    max_steps: int,
    kin: bool = False,
    autoplay: bool = True,
) -> Any:
    """[ru] Один честный прогон: чистая память карты, тот же геном, свой сид.
    По умолчанию без соплеменника — ровно так, как Сценарий запускается в
    приложении (один сохранённый бот). Соплеменник нужен только демо-запуску.
    [en] One clean run: fresh map memory, the same genome, its own seed. No
    kinsman by default — exactly how the scenario runs in the app (one stored
    bot). A kinsman is only for the demonstration."""
    definition = copy.deepcopy(scenario)
    definition["seed"] = int(seed)
    definition["max_steps"] = int(max_steps)
    individual = copy.deepcopy(genome)
    individual.predictor = predictor.to_dict() if predictor is not None else {}
    individual._ensure_ids()
    bot = Bot.spawn(individual, seed=int(seed))
    if hasattr(bot.body, "map_memory"):
        from agi_evolution.cognition.memory.map_memory import MapMemory

        bot.body.map_memory = MapMemory()
    universe = build_universe(definition, bot)
    if kin:
        universe.add_kin(Bot.spawn_kin(seed=int(seed)), x=0, z=0)
    universe.execute("start")
    if autoplay:
        for _ in range(int(max_steps)):
            universe.execute("step")
            if universe.state == "finished":
                break
    return universe, bot


def scenario_fitness(scenario, genome, seeds, max_steps, *, kin: bool = False):
    """[ru] Фитнес: прогон сценария так же, как его видит приложение (один бот),
    сумма баллов по сидам. Соплеменник здесь только по явной просьбе: он меняет
    поведение хищника и баллов за чужие задачи не даёт.
    [en] Fitness: run the scenario the way the app runs it (one bot), summed
    score over seeds. A kinsman only on request: it changes what the predator
    chases and cannot earn the player's tasks."""

    def fitness(predictor: Predictor) -> float:
        total = 0.0
        for seed in seeds:
            try:
                universe, bot = run_scenario(
                    scenario, genome, predictor, seed=seed, max_steps=max_steps, kin=kin
                )
                total += _score_universe(universe, bot)
            except Exception:  # pragma: no cover - keep the GA alive
                total -= 50.0
        return total

    return fitness


def describe(universe: Any, bot: Any) -> Dict[str, Any]:
    metrics = universe.metrics()
    criteria = dict(getattr(getattr(universe, "config", None), "success_criteria", None) or {})
    met, total = _criteria_progress(metrics, criteria)
    return {
        "state": universe.state,
        "reason": universe.finish_reason,
        "success": universe.success if universe.state == "finished" else None,
        "health": bot.health,
        # [ru] Еда игрока: соплеменник не закрывает задачи сценария.
        # [en] The player's food: a kinsman does not close the scenario tasks.
        "food": metrics.get("player_food_collected", metrics["food_collected"]),
        "prey": metrics["prey_caught"],
        "explored": metrics["explored_percent"],
        "goal": bool(metrics.get("goal_reached")),
        "sheltered": metrics["sheltered_steps"],
        "healed": metrics["healed_in_shelter"],
        "fire_damage": metrics["fire_damage_taken"],
        "pred_adjacent": bool(metrics.get("predator_adjacent")),
        "criteria": f"{met}/{total}",
        "steps": metrics["step"],
        "score": _score_universe(universe, bot),
    }


def report(label: str, info: Dict[str, Any]) -> None:
    print(
        f"  {label:<12} steps={info['steps']:>4} health={info['health']:6.1f} "
        f"food={info['food']} prey={info['prey']} explored={info['explored']:>5}% "
        f"goal={int(info['goal'])} sheltered_steps={info['sheltered']:>4} "
        f"healed={info['healed']:>6} fire_damage={info['fire_damage']:>6} "
        f"pred_adj={int(info['pred_adjacent'])} tasks={info['criteria']:>4} "
        f"score={info['score']:8.2f} {info['state']}/{info['reason']}"
    )


def evaluate(
    label: str,
    scenario,
    genome: BotGenome,
    predictor: Optional[Predictor],
    seeds: List[int],
    max_steps: int,
    kin: bool,
) -> List[Dict[str, Any]]:
    """[ru] Прогон по нескольким сидам: поведение не должно зависеть от удачи."""
    """[en] Runs across several seeds: behaviour must not depend on luck."""
    infos: List[Dict[str, Any]] = []
    for seed in seeds:
        universe, bot = run_scenario(
            scenario, genome, predictor, seed=int(seed), max_steps=max_steps, kin=kin
        )
        info = describe(universe, bot)
        info["seed"] = int(seed)
        infos.append(info)
        report(f"{label} {seed}", info)
    scores = [info["score"] for info in infos]
    print(
        f"  {label} итого: средних={sum(scores) / max(1, len(scores)):.2f} "
        f"мин={min(scores):.2f} макс={max(scores):.2f} "
        f"укрытий использовано={sum(1 for i in infos if i['sheltered'] > 0)}/{len(infos)}"
    )
    return infos


def demonstrate(
    scenario,
    genome: BotGenome,
    predictor: Optional[Predictor],
    seed: int,
    steps: int,
    kin: bool = False,
) -> None:
    print("\n=== Демонстрация: предиктор ведёт бота в Сценарии 7 ===")
    universe, bot = run_scenario(
        scenario, genome, predictor, seed=seed, max_steps=steps, kin=kin, autoplay=False
    )

    print(f"{'шаг':>4} {'действие':>14} {'уровень':>10} {'правило':>24} {'x,z':>12}")
    for _ in range(steps):
        universe.execute("step")
        decision = bot.last_decision
        if decision is None:
            continue
        if universe.step_index <= 40 or universe.state == "finished":
            print(
                f"{universe.step_index:>4} {decision.action.kind:>14} "
                f"{decision.source_level:>10} {str(decision.rule_id):>24} "
                f"{(round(bot.body.x), round(bot.body.z))!s:>12}"
            )
        if universe.state == "finished":
            break
    report("итог", describe(universe, bot))


def main() -> int:
    parser = argparse.ArgumentParser(description="Train predictor on Scenario 7")
    parser.add_argument("--population", type=int, default=20)
    parser.add_argument("--generations", type=int, default=18)
    parser.add_argument("--seeds", type=int, nargs="+",
                        default=[806857, 5, 6, 11, 12, 101, 202, 303],
                        help="seeds used for the fitness (training)")
    parser.add_argument("--eval-seeds", type=int, nargs="+",
                        default=[3, 7, 13, 17, 23, 29, 31, 37, 41, 43],
                        help="held-out seeds for the before/after check")
    parser.add_argument("--warm-from", default="data/predictors/best_predictor_scenario7.json",
                        help="predictor weights to start the GA from (empty string: from scratch)")
    parser.add_argument("--max-steps", type=int, default=500)
    parser.add_argument("--out", default="data/predictors/best_predictor_scenario7.json")
    parser.add_argument("--bot", default=BOT_ID, help="stored bot to retrain and overwrite")
    parser.add_argument("--bot-dir", default=None, help="bot storage directory (default: data/universe_bots)")
    parser.add_argument("--kin", action="store_true",
                        help="add a kinsman (the app runs the scenario with one bot)")
    parser.add_argument("--demo-steps", type=int, default=120)
    parser.add_argument("--skip-demo", action="store_true")
    parser.add_argument("--force", action="store_true",
                        help="overwrite the bot even if the held-out check is worse")
    parser.add_argument("--sync-only", action="store_true",
                        help="refresh the engine's rules in the stored bot and keep its learned weights")
    args = parser.parse_args()

    from agi_evolution.applications.simulation.bot_store import BotStore

    store = BotStore(Path(args.bot_dir)) if args.bot_dir else BotStore()
    scenario = ScenarioStore().load(SCENARIO_ID)
    print(
        f"Сценарий: {scenario.get('name')} (id={SCENARIO_ID}), "
        f"укрытий={sum(1 for o in scenario['objects'] if o['kind'] == 'shelter')}, "
        f"хищников={sum(1 for o in scenario['objects'] if o['kind'] == 'predator')}"
    )

    # [ru] Берём сохранённого бота: личность и геном остаются, веса дообучаются.
    # [en] Take the stored bot: identity and genome stay, the weights get retrained.
    stored = store.load(args.bot)
    raw_genome = copy.deepcopy(stored.genome)
    base_genome = copy.deepcopy(stored.genome)
    added, updated = merge_default_rules(base_genome)
    print(f"Бот: {stored.full_name} ({stored.bot_id[:8]}), геном={base_genome.genome_id[:8]}")
    print(f"Добавлены базовые правила: {', '.join(added) if added else 'нет'}")
    print(f"Обновлены базовые правила: {', '.join(updated) if updated else 'нет'}")

    old_predictor = Predictor.from_dict(base_genome.predictor)
    print(
        f"Старый предиктор: слоёв={old_predictor.layers if old_predictor else None} "
        f"признаков={len(old_predictor.features) if old_predictor else 0} "
        f"действий={len(old_predictor.actions) if old_predictor else 0}"
    )

    kin = bool(args.kin)
    max_steps = int(args.max_steps)
    eval_seeds = [int(seed) for seed in args.eval_seeds]
    scenario_seed = int(scenario.get("seed") or eval_seeds[0])
    if args.sync_only:
        # [ru] Здесь сравнивается одна только синхронизация правил: предиктор тот
        #      же, что лежит в боте, поэтому «было» берётся геном как он сохранён,
        #      а «стало» — те же веса со свежими правилами движателя.
        # [en] This compares the rule sync alone: the predictor is the stored one,
        # so "before" is the genome exactly as saved and "after" is the same weights
        # with the engine's current rules.
        print(f"\nКонтрольный прогон с прежним геномом ({max_steps} шагов):")
        baseline_infos = evaluate("было", scenario, raw_genome, old_predictor, eval_seeds, max_steps, kin)
    else:
        print(f"\nКонтрольный прогон со старым предиктором ({max_steps} шагов):")
        baseline_infos = evaluate("было", scenario, base_genome, old_predictor, eval_seeds, max_steps, kin)

    if args.sync_only:
        # [ru] Режим без обучения: меняются только условия рефлексов и комплексов,
        #      которые принадлежат движателю; выученные веса остаются прежними.
        # [en] No training in this mode: only the reflex and instinct conditions,
        # which belong to the engine, change; the learned weights stay as they are.
        print("\nРежим --sync-only: предиктор не переобучается, веса сохраняются.")
        trained_genome = base_genome
        best_predictor = old_predictor
        saved_path: Optional[Path] = None
    else:
        initial: List[Predictor] = []
        source_weights, source_name = warm_weights(args.warm_from, base_genome)
        warmed = warm_start(source_weights, seed=7)
        if warmed is not None:
            initial.append(warmed)
            print(f"Старт GA: перенесённый предиктор {warmed.layers} из {source_name} "
                  f"(признаков={len(warmed.features)}, действий={len(warmed.actions)})")
        config = EvolveConfig(
            population_size=args.population,
            generations=args.generations,
            elite=3,
            tournament=3,
            mutation_rate=0.15,
            seed=1,
            hidden=[8, 6],
        )
        fitness = scenario_fitness(scenario, base_genome, list(args.seeds), max_steps, kin=kin)
        started = time.time()
        result = evolve(
            fitness,
            config,
            initial=initial or [random_predictor(hidden=[8, 6], seed=11)],
            on_generation=lambda g, b, a: print(f"  поколение {g:>2}: лучший={b:9.2f} средний={a:9.2f}"),
        )
        saved = save_best_predictor(result["best"], args.out, fitness=result["best_fitness"])
        saved_path = Path(saved["path"])
        print(
            f"Обучение за {time.time() - started:.1f} c: фитнес={result['best_fitness']:.2f}, "
            f"слои={saved['layers']}, файл={saved['path']}"
        )

        # [ru] Обученный геном: личность и прочие гены прежние, новый только предиктор.
        # [en] Trained genome: identity and the other genes stay, only the predictor changes.
        trained_genome = copy.deepcopy(base_genome)
        trained_genome.predictor = result["best"].to_dict()
        best_predictor = result["best"]

    errors = trained_genome.validate()
    if errors:
        print("ОШИБКА генома:", errors)
        return 1

    if args.sync_only:
        print(f"\nКонтрольный прогон с обновлёнными правилами ({max_steps} шагов):")
    else:
        print(f"\nКонтрольный прогон с обученным предиктором ({max_steps} шагов):")
    trained_infos = evaluate("стало", scenario, trained_genome, best_predictor, eval_seeds, max_steps, kin)
    trained_mean = sum(info["score"] for info in trained_infos) / max(1, len(trained_infos))
    baseline_mean = sum(info["score"] for info in baseline_infos) / max(1, len(baseline_infos))

    if trained_mean + 1e-9 < baseline_mean and not args.force:
        what = "Синхронизация правил" if args.sync_only else "Обученный предиктор"
        print(
            f"\n{what} на проверке хуже прежнего "
            f"({trained_mean:.2f} против {baseline_mean:.2f}): бот не переписан."
        )
        if saved_path is not None:
            print("Файл предиктора сохранён отдельно: " + str(saved_path))
        return 2

    # [ru] Переписываем того же бота: личность прежняя, предиктор обучен.
    # [en] Overwrite the same bot: same identity, trained predictor.
    stored.genome = trained_genome
    stored.reset(full=True)
    info = store.save(stored)
    print(
        f"Бот обновлён: {info['full_name']} ({info['bot_id'][:8]}) → {info['path']} "
        f"(проверка: {trained_mean:.2f} против {baseline_mean:.2f})"
    )

    if not args.skip_demo:
        demonstrate(
            scenario, trained_genome, best_predictor,
            seed=scenario_seed, steps=args.demo_steps, kin=kin,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
