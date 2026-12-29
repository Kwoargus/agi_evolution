# tests/test_genome_rule_sync.py
"""
[ru] Синхронизация сохранённого генома с базовыми правилами движателя
     (merge_default_rules из experiments/train_scenario7.py):
     - сохранённый бот получает правила, которых у него нет (rf-fire-avoid,
       in-shelter-from-predator): обучение правит только веса предиктора, а
       условия рефлексов и комплексов принадлежат движателю;
     - записанные старыми условиями правила движателя обновляются тем же id
       (rf-prey-chase 0.98 -> 1.3), иначе бот продолжает вести себя по прежним
       приоритетам;
     - повторная синхронизация ничего не добавляет и не обновляет: геном,
       который уже актуален, остаётся нетронутым вместе с выученным предиктором.
[en] Syncing a stored genome with the engine's base rules (merge_default_rules in
experiments/train_scenario7.py):
     - a stored bot receives the rules it lacks (rf-fire-avoid,
       in-shelter-from-predator): training only tunes predictor weights, while
       reflex and instinct conditions belong to the engine;
     - engine rules stored with outdated conditions are refreshed under the same id
       (rf-prey-chase 0.98 -> 1.3), otherwise the bot keeps behaving by old
       priorities;
     - a second sync adds and updates nothing: an already up to date genome keeps
       its shape together with its trained predictor.

Run with:
    python3 -m unittest tests.test_genome_rule_sync -v
"""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.cognition import InstinctSkill, ReflexSkill
from agi_evolution.domain.entities.genome import (
    BotGenome,
    _default_instinct_patterns,
    _default_reflex_rules,
)
from agi_evolution.domain.values.action import Perception
from agi_evolution.runtime.embodiment import GridBody

from agi_evolution.applications.training.scenario7 import merge_default_rules

from tests.test_fire_shelter_behaviour import TestWorld, fire, predator, shelter, skill_spec


def stale_genome() -> BotGenome:
    """[ru] Геном вида «как лежал в файле бота»: базовые правила записаны, но
         rf-fire-avoid и in-shelter-from-predator в нём отсутствуют (их добавили
         позже), а rf-prey-chase носит прежний приоритет 0.98.
     [en] A genome "as it lay in the bot file": the base rules are there, but
     rf-fire-avoid and in-shelter-from-predator are missing (the engine gained them
     later) and rf-prey-chase still carries its old priority 0.98."""
    genome = BotGenome.default()
    for rule in genome.reflex_rules:
        if rule["id"] == "rf-prey-chase":
            rule["priority"] = 0.98
    genome.reflex_rules = [r for r in genome.reflex_rules if r["id"] != "rf-fire-avoid"]
    genome.instinct_patterns = [
        p for p in genome.instinct_patterns if p["id"] != "in-shelter-from-predator"
    ]
    return genome


def rule_of(genome: BotGenome, attribute: str, rule_id: str) -> Dict[str, Any]:
    for rule in getattr(genome, attribute):
        if str(rule.get("id")) == rule_id:
            return rule
    raise AssertionError(f"{rule_id} is missing from {attribute}")


class RuleSyncReportTests(unittest.TestCase):
    """[ru] Синхронизация говорит правду о том, что она поменяла.
     [en] The sync tells the truth about what it changed."""

    def test_missing_rules_are_reported_as_added(self):
        added, updated = merge_default_rules(stale_genome())

        self.assertEqual(added, ["rf-fire-avoid", "in-shelter-from-predator"])
        self.assertEqual(updated, ["rf-prey-chase"])

    def test_up_to_date_genome_reports_nothing(self):
        # [ru] Служебные поля генома (tolerance, min_score) не должны каждый запуск
        #      выглядеть как «обновление правила»: настоящая правка утонула бы в шуме.
        # [en] The genome's bookkeeping fields (tolerance, min_score) must not look
        # like "a rule was updated" on every run: a real change would drown in noise.
        genome = BotGenome.default()

        added, updated = merge_default_rules(genome)

        self.assertEqual(added, [])
        self.assertEqual(updated, [])

    def test_syncing_twice_changes_nothing(self):
        genome = stale_genome()
        merge_default_rules(genome)
        first = copy.deepcopy(genome.reflex_rules)
        first_patterns = copy.deepcopy(genome.instinct_patterns)

        added, updated = merge_default_rules(genome)

        self.assertEqual(added, [])
        self.assertEqual(updated, [])
        self.assertEqual(genome.reflex_rules, first)
        self.assertEqual(genome.instinct_patterns, first_patterns)


class RuleSyncContentTests(unittest.TestCase):
    """[ru] Что именно становится в геноме после синхронизации.
     [en] What the genome holds after the sync."""

    def test_stale_priority_becomes_the_current_one(self):
        genome = stale_genome()
        self.assertAlmostEqual(rule_of(genome, "reflex_rules", "rf-prey-chase")["priority"], 0.98)

        merge_default_rules(genome)

        current = rule_of(genome, "reflex_rules", "rf-prey-chase")
        default = next(r for r in _default_reflex_rules() if r["id"] == "rf-prey-chase")
        self.assertEqual(current, default)
        self.assertAlmostEqual(current["priority"], 1.3)

    def test_missing_rules_arrive_with_their_conditions(self):
        genome = stale_genome()

        merge_default_rules(genome)

        fire_rule = rule_of(genome, "reflex_rules", "rf-fire-avoid")
        self.assertEqual(fire_rule["action"], "retreat")
        self.assertEqual(fire_rule["signal_type"], "fire_danger")
        shelter_pattern = rule_of(genome, "instinct_patterns", "in-shelter-from-predator")
        self.assertEqual(shelter_pattern["action"], "hide")
        self.assertAlmostEqual(shelter_pattern["priority"], 4.6)
        self.assertEqual(shelter_pattern["target_key"], "nearest_shelter_position")

    def test_every_engine_rule_matches_the_engine(self):
        genome = stale_genome()
        merge_default_rules(genome)

        for expected in _default_reflex_rules():
            current = rule_of(genome, "reflex_rules", expected["id"])
            self.assertEqual({k: current[k] for k in expected}, expected)
        for expected in _default_instinct_patterns():
            current = rule_of(genome, "instinct_patterns", expected["id"])
            self.assertEqual({k: current[k] for k in expected}, expected)

    def test_rules_the_bot_learned_itself_survive(self):
        genome = stale_genome()
        learned = {"id": "in-cross-the-water", "action": "approach", "priority": 1.8,
                   "conditions": [{"signal": "health_ratio", "op": "<", "value": 0.4, "weight": 1.0}],
                   "min_score": 0.6}
        genome.instinct_patterns.append(copy.deepcopy(learned))

        merge_default_rules(genome)

        # [ru] Ни одно поле выученного правила не меняется: добавляется только
        #      служебная запись генома (tolerance), которую дописывает сам геном.
        # [en] No field of the learned rule changes: only the genome's own
        # bookkeeping entry (tolerance) is appended, by the genome itself.
        current = rule_of(genome, "instinct_patterns", "in-cross-the-water")
        for field, value in learned.items():
            self.assertEqual(current[field], value)
        self.assertAlmostEqual(current["tolerance"], 0.3)

    def test_the_trained_predictor_is_left_alone(self):
        # [ru] Синхронизация правил не трогает выученные веса: правила — часть
        #      движателя, веса — часть бота.
        # [en] Rule syncing does not touch the learned weights: rules belong to the
        # engine, weights belong to the bot.
        genome = stale_genome()
        genome.predictor = {"layers": [24, 8, 6, 10], "features": ["a", "b"],
                            "actions": ["hide"], "weights": [[[0.1]]], "biases": [[0.0]]}
        before = copy.deepcopy(genome.predictor)

        merge_default_rules(genome)

        self.assertEqual(genome.predictor, before)

    def test_the_genome_is_edited_in_place(self):
        # [ru] merge_default_rules правит тот же геном и возвращает только списки
        #      изменённых id: результат ему присваивать нельзя.
        # [en] merge_default_rules edits the same genome and returns only the lists
        # of changed ids: its result must never be assigned back.
        genome = stale_genome()
        report = merge_default_rules(genome)

        self.assertIsInstance(report, tuple)
        self.assertTrue(all(isinstance(item, list) for item in report))
        self.assertTrue(any(r["id"] == "rf-fire-avoid" for r in genome.reflex_rules))


class SyncedRulesDriveBehaviourTests(unittest.TestCase):
    """[ru] Синхронизация видна в поведении, а не только в файле генома.
     [en] The sync shows up in behaviour, not only in the genome file."""

    def test_fire_reflex_needs_the_synced_rule(self):
        world = TestWorld([fire(0, 3)])
        body = GridBody(0, 2, heading=0, seed=1)
        perception = Perception(body.sense(world))

        old = stale_genome()
        proposal = ReflexSkill(skill_spec(old, "reflex"), old).propose(perception, None)
        self.assertTrue(proposal is None or proposal.rule_id != "rf-fire-avoid")

        fresh = stale_genome()
        merge_default_rules(fresh)
        proposal = ReflexSkill(skill_spec(fresh, "reflex"), fresh).propose(perception, None)

        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.action.kind, "retreat")
        self.assertEqual(proposal.rule_id, "rf-fire-avoid")
        self.assertEqual(proposal.action.target, (0.0, 3.0))

    def test_hide_needs_the_synced_instinct(self):
        world = TestWorld([shelter(-4, 0), predator(2, 2)])
        body = GridBody(0, 1, heading=0, seed=1)
        perception = Perception(body.sense(world))
        self.assertEqual(perception["shelter_available"], 1.0)

        old = stale_genome()
        proposal = InstinctSkill(skill_spec(old, "instinct"), old).propose(perception, None)
        self.assertTrue(proposal is None or proposal.action.kind != "hide")

        fresh = stale_genome()
        merge_default_rules(fresh)
        proposal = InstinctSkill(skill_spec(fresh, "instinct"), fresh).propose(perception, None)

        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.action.kind, "hide")
        self.assertEqual(proposal.rule_id, "in-shelter-from-predator")
        self.assertEqual(proposal.action.target, (-4.0, 0.0))

    def test_the_refreshed_chase_stays_below_the_predator_reflex(self):
        # [ru] Добыча важнее исследования, но бегство от хищника важнее добычи:
        #      обновлённый приоритет охоты не должен перебить рефлекс страха.
        # [en] Prey outranks exploring, but fleeing a predator outranks prey: the
        # refreshed chase priority must not outvote the fear reflex.
        genome = stale_genome()
        merge_default_rules(genome)

        chase = rule_of(genome, "reflex_rules", "rf-prey-chase")["priority"]
        explore = rule_of(genome, "instinct_patterns", "in-explore")["priority"]
        fear = rule_of(genome, "reflex_rules", "rf-predator-vision")["priority"]

        self.assertGreater(chase, explore)
        self.assertLess(chase, fear)


if __name__ == "__main__":
    unittest.main()
