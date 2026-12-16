# tests/test_bot_stack.py
"""
[ru] Контрактные тесты нового стека Bot/Mind/Body/Skills.
[en] Contract tests for the new Bot/Mind/Body/Skills stack.

Run with:
    python3 -m unittest tests.test_bot_stack -v
"""

from __future__ import annotations

import random
import tempfile
import unittest
from pathlib import Path

from agi_evolution.applications.training import Scenario, run_scenario
from agi_evolution.cognition import (
    ConsciousnessSkill,
    EmotionSkill,
    InstinctSkill,
    ReflexSkill,
    ThinkingSkill,
)
from agi_evolution.cognition.base import Skill
from agi_evolution.cognition.memory import MapMemory, MemoryKnowledgeProvider
from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.entities.identity import generate_identity
from agi_evolution.domain.values.action import Action, Decision, Perception, Proposal
from agi_evolution.infrastructure.repositories.bot_repository import InMemoryBotRepository
from agi_evolution.knowledge.graphs import InMemoryKnowledgeProvider
from agi_evolution.runtime.action_executor import Executor
from agi_evolution.runtime.agent import Bot, BotConfig
from agi_evolution.runtime.cognitive_cycle import Mind
from agi_evolution.runtime.embodiment import GridBody


class WorldObject:
    def __init__(self, x, z, type="food", **kwargs):
        self.x = float(x)
        self.z = float(z)
        self.type = type
        self.active = True
        self.radius = float(kwargs.pop("radius", 0.4))
        self.size = float(kwargs.pop("size", 1.0))
        for key, value in kwargs.items():
            setattr(self, key, value)


class TestWorld:
    def __init__(self, objects=None, bots=None, size=20, task=None):
        self.objects = list(objects or [])
        self.bots = list(bots or [])
        self.world_size = size
        self.task = task

    def is_within_world(self, x, z):
        half = self.world_size // 2
        return -half <= x <= half and -half <= z <= half

    def get_object_at(self, x, z):
        for obj in self.objects:
            if not getattr(obj, "active", True):
                continue
            half = float(getattr(obj, "radius", getattr(obj, "size", 0.5)) or 0.5)
            if abs(x - obj.x) < half and abs(z - obj.z) < half:
                return obj
        return None

    def remove_object(self, obj):
        if obj in self.objects:
            self.objects.remove(obj)
            return True
        return False

    def add_object(self, obj):
        self.objects.append(obj)
        return obj


def skill_spec(genome: BotGenome, kind: str):
    spec = genome.skill_spec(kind)
    assert spec is not None
    return spec


def genome_without(kind: str) -> BotGenome:
    base = BotGenome.default()
    return BotGenome(
        params=base.params,
        reflex_rules=base.reflex_rules,
        instinct_patterns=base.instinct_patterns,
        skills=[s for s in base.skills if s["kind"] != kind],
    )


class FixedSkill(Skill):
    kind = "fixed"

    def __init__(self, spec, genome, *, action_kind="wait", priority=1.0, **options):
        super().__init__(spec, genome, **options)
        self.action_kind = action_kind
        self.fixed_priority = priority

    def propose(self, perception, mind, existing=None):
        return Proposal(
            skill_id=self.skill_id,
            level=self.kind,
            action=Action(self.action_kind),
            priority=self.fixed_priority,
            confidence=1.0,
            latency_ms=1.0,
        )


class IdentityTests(unittest.TestCase):
    def test_deterministic_fio_from_dictionaries(self):
        first = generate_identity(seed=42)
        second = generate_identity(seed=42)
        self.assertEqual(first.full_name, second.full_name)
        self.assertEqual(first.gender, second.gender)
        self.assertEqual(len(first.full_name.split()), 3)
        self.assertIn(first.gender, ("male", "female"))

    def test_identity_roundtrip(self):
        identity = generate_identity(seed="bot-seed", generation=3, parent_a="a", parent_b="b")
        restored = type(identity).from_dict(identity.to_dict())
        self.assertEqual(identity, restored)


class GenomeTests(unittest.TestCase):
    def test_default_genome_has_all_skills_and_valid_rules(self):
        genome = BotGenome.default()
        self.assertEqual(genome.validate(), [])
        self.assertEqual(
            {spec["kind"] for spec in genome.skills},
            {"reflex", "instinct", "emotion", "thinking", "consciousness"},
        )
        self.assertTrue(genome.reflex_rules)
        self.assertTrue(genome.instinct_patterns)

    def test_roundtrip_preserves_content_hash(self):
        genome = BotGenome.default()
        restored = BotGenome.from_dict(genome.to_dict())
        self.assertEqual(genome.content_hash(), restored.content_hash())
        self.assertEqual(genome.genome_id, restored.genome_id)
        self.assertEqual(restored.validate(), [])

    def test_crossover_handles_asymmetric_keys_and_lineage(self):
        left = BotGenome.default()
        right = BotGenome.default()
        left.params["left_only"] = 7
        right.params["right_only"] = 9
        right.params["max_hp"] = 200

        child = left.crossover(right, rng=random.Random(1))
        self.assertIn("left_only", child.params)
        self.assertIn("right_only", child.params)
        self.assertGreaterEqual(child.params["max_hp"], 100)
        self.assertLessEqual(child.params["max_hp"], 200)
        self.assertEqual(
            set(child.lineage["parents"]),
            {left.genome_id, right.genome_id},
        )
        self.assertEqual(child.lineage["generation"], 1)
        self.assertEqual(child.validate(), [])
        for spec in child.skills:
            self.assertTrue(spec["parent_ids"])

    def test_mutation_is_deep_and_keeps_ids_unique(self):
        genome = BotGenome.default()
        mutated = genome.mutate(1.0, rng=random.Random(2))
        self.assertEqual(mutated.validate(), [])
        self.assertNotEqual(mutated.content_hash(), genome.content_hash())
        ids = [rule["id"] for rule in mutated.reflex_rules]
        self.assertEqual(len(ids), len(set(ids)))

    def test_legacy_flat_genome_is_migrated(self):
        legacy = {
            "speed": 1.5,
            "max_steps": 500,
            "step_size": 2.0,
            "reflex_rules": [
                {
                    "id": "r1",
                    "action": "grab",
                    "signal_type": "food_smell",
                    "signal_threshold": 0.2,
                }
            ],
            "instinct_patterns": [],
        }
        genome = BotGenome.from_legacy(legacy)
        self.assertEqual(genome.get("speed"), 1.5)
        self.assertEqual(genome.get("max_steps"), 500)
        self.assertEqual(genome.reflex_rules[0]["id"], "r1")
        self.assertEqual(len(genome.skills), 6)
        self.assertEqual(genome.validate(), [])


class SkillTests(unittest.TestCase):
    def test_reflex_proposes_grab_for_food_smell(self):
        genome = BotGenome.default()
        skill = ReflexSkill(skill_spec(genome, "reflex"), genome)
        proposal = skill.propose(Perception({"food_smell": 1.0}), None)
        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.action.kind, "grab")
        self.assertEqual(proposal.level, "reflex")
        self.assertIsNone(skill.propose(Perception({}), None))

    def test_instinct_proposes_run_away_for_predator_and_low_health(self):
        genome = BotGenome(
            skills=[s for s in BotGenome.default().skills if s["kind"] == "instinct"],
            reflex_rules=[],
            instinct_patterns=[{
                "id": "in-test",
                "signals": {"predator_smell": 0.8, "health_ratio": 0.3},
                "tolerance": 0.3,
                "min_score": 0.3,
                "action": "run_away",
                "priority": 1.5,
            }],
        )
        skill = InstinctSkill(skill_spec(genome, "instinct"), genome)
        proposal = skill.propose(
            Perception({"predator_smell": 1.0, "health_ratio": 0.25, "threat": 1.0}),
            None,
        )
        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.action.kind, "run_away")
        self.assertEqual(proposal.rule_id, "in-test")

    def test_emotion_appraisal_boosts_fear_actions(self):
        genome = BotGenome.default()
        skill = EmotionSkill(skill_spec(genome, "emotion"), genome)
        perception = Perception({
            "event_description": "встреча с хищником",
            "threat": 1.0,
        })
        appraisal = skill.appraise(perception)
        self.assertIsNotNone(appraisal)
        self.assertEqual(appraisal.emotion, "fear")
        flee = Proposal(
            skill_id="test",
            level="instinct",
            action=Action("flee"),
            priority=1.0,
            confidence=1.0,
            latency_ms=1.0,
        )
        modulated = skill.modulate([flee], perception, None)
        self.assertGreater(modulated[0].priority, 1.0)
        self.assertEqual(modulated[0].explanation["emotion"], "fear")

    def test_thinking_activates_without_lower_proposals(self):
        genome = genome_without("reflex")
        genome = BotGenome(
            skills=[s for s in genome.skills if s["kind"] == "thinking"],
            reflex_rules=[],
            instinct_patterns=[],
        )
        provider = InMemoryKnowledgeProvider([
            {
                "task": "найти еду",
                "tags": ["еда", "поиск"],
                "action": "investigate",
                "params": {},
                "score": 2.0,
            }
        ])
        skill = ThinkingSkill(
            skill_spec(genome, "thinking"),
            genome,
            knowledge=provider,
        )
        proposal = skill.propose(
            Perception({"event_description": "найти еду", "context": {"task": "найти еду"}}),
            None,
            existing=[],
        )
        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.action.kind, "investigate")
        self.assertTrue(skill.last_trace["activated"])

    def test_thinking_skips_when_lower_level_is_confident(self):
        genome = BotGenome.default()
        skill = ThinkingSkill(skill_spec(genome, "thinking"), genome)
        existing = [Proposal(
            skill_id="reflex",
            level="reflex",
            action=Action("grab"),
            priority=2.0,
            confidence=1.0,
            latency_ms=0.2,
        )]
        proposal = skill.propose(Perception({}), None, existing=existing)
        self.assertIsNone(proposal)
        self.assertFalse(skill.last_trace["activated"])

    def test_consciousness_blocks_harmful_action_against_bot(self):
        genome = BotGenome.default()
        skill = ConsciousnessSkill(skill_spec(genome, "consciousness"), genome)
        harmful = Proposal(
            skill_id="x",
            level="reflex",
            action=Action("attack", target={"type": "bot"}),
        )
        benign = Proposal(
            skill_id="x",
            level="reflex",
            action=Action("grab"),
        )
        self.assertFalse(skill.allows(harmful, Perception({}), None))
        self.assertTrue(skill.allows(benign, Perception({}), None))
        self.assertTrue(skill.last_vetoes)


class MindTests(unittest.TestCase):
    def test_mind_selects_highest_authorized_score(self):
        genome = BotGenome.default()
        low = FixedSkill({"skill_id": "sk-low", "kind": "fixed"}, genome, action_kind="wait", priority=0.1)
        high = FixedSkill({"skill_id": "sk-high", "kind": "fixed"}, genome, action_kind="investigate", priority=5.0)
        mind = Mind(genome, skills={"sk-low": low, "sk-high": high})
        decision = mind.decide(Perception({}))
        self.assertEqual(decision.action.kind, "investigate")
        self.assertEqual(decision.source_level, "fixed")

    def test_mind_returns_vetoed_wait_when_all_proposals_forbidden(self):
        genome = BotGenome.default()
        harmful = FixedSkill({"skill_id": "sk-harm", "kind": "fixed"}, genome, action_kind="attack", priority=100.0)
        consciousness = ConsciousnessSkill(skill_spec(genome, "consciousness"), genome)
        mind = Mind(genome, skills={"sk-harm": harmful, "sk-cons": consciousness})
        decision = mind.decide(Perception({"context": {}}))
        self.assertEqual(decision.action.kind, "wait")
        self.assertTrue(decision.vetoed)
        self.assertIn("vetoed", decision.reason)

    def test_mind_records_outcome_only_after_execution(self):
        genome = genome_without("thinking")
        genome = BotGenome(
            skills=[s for s in genome.skills if s["kind"] in ("reflex", "consciousness")],
            reflex_rules=[{
                "id": "rf-food",
                "signal_type": "food_smell",
                "signal_threshold": 0.2,
                "action": "grab",
                "priority": 2.0,
            }],
            instinct_patterns=[],
        )
        bot = Bot(genome, GridBody())
        world = TestWorld([WorldObject(0, 1, "food", smell="food_smell")])
        self.assertEqual(len(bot.mind.outcomes), 0)
        result = bot.step(world)
        self.assertTrue(result.success)
        self.assertEqual(len(bot.mind.outcomes), 1)
        self.assertEqual(bot.mind.outcomes.all()[0]["action"]["kind"], "grab")


class BodyExecutorTests(unittest.TestCase):
    def test_move_forward_changes_position(self):
        body = GridBody(0, 0, heading=0)
        executor = Executor()
        result = executor.execute(Decision(Action("move_forward")), None, body)
        self.assertTrue(result.success)
        self.assertEqual((body.x, body.z), (0.0, 1.0))

    def test_move_is_blocked_by_object(self):
        world = TestWorld([WorldObject(0, 1, "rock")])
        body = GridBody(0, 0, heading=0)
        body.sense(world)
        result = Executor().execute(Decision(Action("move_forward")), None, body)
        self.assertFalse(result.success)
        self.assertEqual((body.x, body.z), (0.0, 0.0))

    def test_food_on_the_path_is_picked_up_not_blocked(self):
        """[ru] Еда на пути — не стена: тело подбирает её и идёт дальше."""
        """[en] Food on the path is not a wall: the body grabs it and walks on."""
        world = TestWorld([WorldObject(0, 1, "food")])
        body = GridBody(0, 0, heading=0)
        body.sense(world)
        result = Executor().execute(Decision(Action("move_forward")), None, body)
        self.assertTrue(result.success)
        self.assertEqual((body.x, body.z), (0.0, 1.0))
        self.assertEqual(result.effects.get("food_picked_up"), 1)
        self.assertEqual(body.food_collected, 1)

    def test_flee_turns_away_and_moves(self):
        body = GridBody(0, 0, heading=0)
        executor = Executor()
        result = executor.execute(
            Decision(Action("flee", target=(0, 1))),
            None,
            body,
        )
        self.assertTrue(result.success)
        self.assertLess(body.z, 0.0)

    def test_flee_uses_free_direction_when_opposite_is_blocked(self):
        world = TestWorld([
            WorldObject(0, -1, "rock", radius=0.5),
            WorldObject(0, -2, "rock", radius=0.5),
        ])
        body = GridBody(0, 0, heading=0)
        body.sense(world)
        result = Executor().execute(
            Decision(Action("flee", target=(0, 1))),
            None,
            body,
        )
        self.assertTrue(result.success)
        self.assertEqual(result.effects.get("cells"), 2)
        self.assertEqual(body.z, 0.0)
        self.assertIn((body.x, body.z), [(2.0, 0.0), (-2.0, 0.0)])

    def test_grid_body_senses_food_and_predator(self):
        food = WorldObject(0, 1, "food", smell="food_smell")
        predator = WorldObject(3, 0, "predator", smell="predator_smell", danger_level=0.9)
        body = GridBody(perception_range=8.0)
        perception = body.sense(TestWorld([food, predator]))
        self.assertEqual(perception["food_smell"], 1.0)
        self.assertEqual(perception["predator_smell"], 1.0)
        self.assertGreater(perception["threat"], 0.0)
        self.assertIn("хищник", perception["event_description"])

    def test_grab_food_adds_fruit_to_inventory(self):
        world = TestWorld([WorldObject(0, 1, "food")])
        body = GridBody(0, 0, heading=0)
        body.sense(world)
        result = Executor().execute(
            Decision(Action("grab", target=(0, 1))),
            None,
            body,
        )
        self.assertTrue(result.success)
        self.assertEqual(result.effects.get("fruits"), 1)
        self.assertEqual(body.fruits, 1)
        self.assertEqual(body.meat, 0)
        self.assertEqual(body.food_collected, 1)
        self.assertEqual(world.objects, [])

    def test_grab_prey_adds_meat_to_inventory(self):
        world = TestWorld([WorldObject(0, 1, "prey")])
        body = GridBody(0, 0, heading=0)
        body.sense(world)
        result = Executor().execute(
            Decision(Action("grab", target=(0, 1))),
            None,
            body,
        )
        self.assertTrue(result.success)
        self.assertEqual(result.effects.get("meat"), 1)
        self.assertEqual(body.meat, 1)
        self.assertEqual(body.fruits, 0)
        self.assertEqual(body.food_collected, 1)
        self.assertEqual(world.objects, [])

    def test_grab_diagonal_adjacent_prey(self):
        world = TestWorld([WorldObject(1, 1, "prey")])
        body = GridBody(0, 0, heading=0)
        body.sense(world)
        result = Executor().execute(
            Decision(Action("grab", target=(1, 1))),
            None,
            body,
        )
        self.assertTrue(result.success)
        self.assertEqual(result.effects.get("meat"), 1)
        self.assertEqual(body.meat, 1)
        self.assertEqual(world.objects, [])

    def test_approach_uses_free_direction_when_direct_path_blocked(self):
        world = TestWorld([WorldObject(0, 1, "rock", radius=0.5)])
        body = GridBody(0, 0, heading=0)
        body.sense(world)
        result = Executor().execute(
            Decision(Action("approach", target=(0, 3))),
            None,
            body,
        )
        self.assertTrue(result.success)
        self.assertNotEqual((body.x, body.z), (0.0, 0.0))

    def test_approach_does_not_step_off_target(self):
        body = GridBody(0, 0, heading=0)
        body.sense(TestWorld([]))
        result = Executor().execute(
            Decision(Action("approach", target=(0, 0))),
            None,
            body,
        )
        self.assertTrue(result.success)
        self.assertTrue(result.effects.get("arrived"))
        self.assertEqual((body.x, body.z), (0.0, 0.0))


class BotIntegrationTests(unittest.TestCase):
    def test_bot_grab_food_and_outcome_after_execution(self):
        genome = BotGenome(
            skills=[s for s in BotGenome.default().skills if s["kind"] in ("reflex", "consciousness")],
            reflex_rules=[{
                "id": "rf-food",
                "signal_type": "food_smell",
                "signal_threshold": 0.2,
                "action": "grab",
                "priority": 2.0,
            }],
            instinct_patterns=[],
        )
        food = WorldObject(0, 1, "food", smell="food_smell")
        world = TestWorld([food])
        bot = Bot(genome, GridBody(seed=1))
        result = bot.step(world)
        self.assertTrue(result.success)
        self.assertEqual(result.action.kind, "grab")
        self.assertEqual(world.objects, [])
        self.assertEqual(bot.body.food_collected, 1)
        self.assertEqual(len(bot.mind.outcomes), 1)
        self.assertGreater(bot.mind.outcomes.all()[0]["reward"], 0.0)

    def test_bot_approaches_distant_food_before_grabbing(self):
        food = WorldObject(0, 4, "food", smell="food_smell")
        world = TestWorld([food])
        bot = Bot(BotGenome.default(), GridBody(seed=1))
        perception = bot.body.sense(world)
        self.assertEqual(perception["food_smell"], 0.0)
        self.assertEqual(perception["food_detected"], 1.0)
        result = bot.step(world)
        self.assertTrue(result.success)
        self.assertEqual(result.action.kind, "approach")
        self.assertGreater(bot.z, 0.0)

    def test_bot_does_not_act_after_death(self):
        bot = Bot(BotGenome.default(), GridBody(health=0))
        result = bot.step(TestWorld())
        self.assertFalse(result.success)
        self.assertEqual(result.reason, "bot_dead")
        self.assertEqual(len(bot.mind.outcomes), 0)

    def test_bot_reset_restores_health_without_touching_genome(self):
        bot = Bot(BotGenome.default(), GridBody())
        before = bot.genome.content_hash()
        bot.health = 10
        bot.reset()
        self.assertEqual(bot.health, bot.max_hp)
        self.assertEqual(bot.genome.content_hash(), before)

    def test_bot_reproduce_creates_child_with_lineage(self):
        parent_a = Bot(BotGenome.default(), GridBody())
        parent_b = Bot(BotGenome.default(), GridBody())
        child = parent_a.reproduce(parent_b, rng=random.Random(5))
        self.assertEqual(child.identity.generation, 1)
        self.assertEqual(child.identity.parent_a, parent_a.bot_id)
        self.assertEqual(child.identity.parent_b, parent_b.bot_id)
        self.assertEqual(child.genome.lineage["generation"], 1)
        self.assertNotEqual(child.bot_id, parent_a.bot_id)


class RepositoryTests(unittest.TestCase):
    def test_bot_roundtrip_and_outcomes(self):
        repo = InMemoryBotRepository()
        genome = BotGenome(
            skills=[s for s in BotGenome.default().skills if s["kind"] in ("reflex", "consciousness")],
            reflex_rules=[{
                "id": "rf-food",
                "signal_type": "food_smell",
                "signal_threshold": 0.2,
                "action": "grab",
                "priority": 2.0,
            }],
            instinct_patterns=[],
        )
        bot = Bot(genome, GridBody(), repository=repo, config=BotConfig(save_outcomes=True))
        world = TestWorld([WorldObject(0, 1, "food", smell="food_smell")])
        bot.step(world)
        bot.save()

        loaded = Bot.load(bot.bot_id, repo, body=GridBody())
        self.assertEqual(loaded.full_name, bot.full_name)
        self.assertEqual(loaded.genome.content_hash(), bot.genome.content_hash())
        self.assertEqual(loaded.identity.parent_a, bot.identity.parent_a)
        self.assertEqual(len(repo.outcomes(bot.bot_id)), 1)
        self.assertEqual(len(repo.list_bots()), 1)

    def test_genealogy_contains_ancestors_and_skill_parents(self):
        repo = InMemoryBotRepository()
        parent_a = Bot(BotGenome.default(), GridBody(), repository=repo)
        parent_b = Bot(BotGenome.default(), GridBody(), repository=repo)
        child = parent_a.reproduce(parent_b, repository=repo, rng=random.Random(7))
        for bot in (parent_a, parent_b, child):
            repo.save_bot(bot)

        genealogy = repo.genealogy(child.bot_id)
        ids = {item["bot_id"] for item in genealogy["ancestors"]}
        self.assertIn(child.bot_id, ids)
        self.assertIn(parent_a.bot_id, ids)
        self.assertIn(parent_b.bot_id, ids)
        self.assertTrue(genealogy["skills"])
        self.assertTrue(any(skill["parent_ids"] for skill in genealogy["skills"]))


class ScenarioTests(unittest.TestCase):
    def test_runner_stops_when_success_criteria_met(self):
        food = WorldObject(0, 1, "food", smell="food_smell")
        world = TestWorld([food])
        bot = Bot(BotGenome.default(), GridBody(seed=1))
        scenario = Scenario(
            name="training-food",
            max_steps=10,
            mode="training",
            success_criteria={"min_food_collected": 1},
        )
        metrics = run_scenario(scenario, [bot], world)
        self.assertEqual(metrics["steps"], 1)
        self.assertEqual(metrics["food_collected"], 1)
        self.assertEqual(metrics["outcomes"], 1)
        self.assertGreater(metrics["fitness"], 0.0)

    def test_runner_rejects_unknown_mode(self):
        with self.assertRaises(ValueError):
            Scenario(name="bad", mode="unknown")


class MovementAndSensoryTests(unittest.TestCase):
    def test_walk_moves_one_cell_and_run_moves_two(self):
        walk_body = GridBody(0, 0, heading=0)
        walk_body.sense(TestWorld([]))
        walk = Executor().execute(Decision(Action("move_forward")), None, walk_body)
        self.assertTrue(walk.success)
        self.assertEqual((walk_body.x, walk_body.z), (0.0, 1.0))
        self.assertEqual(walk.effects.get("cells"), 1)

        run_body = GridBody(0, 0, heading=0)
        run_body.sense(TestWorld([]))
        run = Executor().execute(Decision(Action("run_forward")), None, run_body)
        self.assertTrue(run.success)
        self.assertEqual((run_body.x, run_body.z), (0.0, 2.0))
        self.assertEqual(run.effects.get("cells"), 2)

    def test_move_command_uses_run_mode(self):
        body = GridBody(0, 0, heading=0, move_mode="run")
        body.sense(TestWorld([]))
        result = Executor().execute(Decision(Action("move_forward")), None, body)
        self.assertTrue(result.success)
        self.assertEqual((body.x, body.z), (0.0, 2.0))

    def test_run_stops_at_first_blocked_cell(self):
        world = TestWorld([WorldObject(0, 2, "rock")])
        body = GridBody(0, 0, heading=0)
        body.sense(world)
        result = Executor().execute(Decision(Action("run_forward")), None, body)
        self.assertTrue(result.success)
        self.assertEqual((body.x, body.z), (0.0, 1.0))
        self.assertEqual(result.effects.get("cells"), 1)

    def test_blocked_move_turns_to_a_free_side(self):
        # [ru] Уперевшись в препятствие, тело меняет направление, а не
        #      топчется «шаг вперёд — шаг назад».
        # [en] Blocked by an obstacle the body changes direction instead of
        #      shuffling "step forward — step back".
        world = TestWorld([WorldObject(0, 1, "rock", radius=0.5)])
        body = GridBody(0, 0, heading=0)
        body.sense(world)
        result = Executor().execute(Decision(Action("move_forward")), None, body)
        self.assertFalse(result.success)
        self.assertEqual((body.x, body.z), (0.0, 0.0))
        self.assertNotEqual(body.dir_index, 0)
        self.assertTrue(result.effects.get("turned"))

    def test_flee_does_not_reverse_into_previous_cell(self):
        # [ru] Вернувшись в предыдущую клетку, бот не разворачивается назад
        #      (иначе между двумя угрозами зацикливается), а уходит в сторону.
        # [en] Having entered the previous cell, the bot does not reverse
        #      (which would loop between two threats); it steps sideways.
        body = GridBody(0, 0, heading=0)
        body.sense(TestWorld([]))
        body.last_move_dir = (1, 0)  # the bot came from the -x side
        result = Executor().execute(
            Decision(Action("flee", target=(2, 0))),
            None,
            body,
        )
        self.assertTrue(result.success)
        self.assertEqual(body.x, 0.0)  # did not step back into -x
        self.assertEqual(abs(body.z), 2.0)  # turned sideways instead

    def test_approach_does_not_reverse_into_previous_cell(self):
        # [ru] Подход к цели тоже не разворачивается назад: у препятствия или
        #      в тупике бот обходит помеху, а не топчется «туда — обратно».
        # [en] Approaching the target also avoids reversing: at an obstacle or
        #      in a dead end the bot goes around instead of shuffling back.
        body = GridBody(0, 0, heading=0)
        body.sense(TestWorld([]))
        body.last_move_dir = (0, 1)  # the bot came from the -z side
        result = Executor().execute(
            Decision(Action("approach", target=(0, -2))),
            None,
            body,
        )
        self.assertTrue(result.success)
        self.assertEqual(body.z, 0.0)  # did not step back into -z
        self.assertEqual(abs(body.x), 1.0)  # turned sideways instead

    def test_body_exposes_sized_sensory_fields(self):
        body = GridBody(0, 0, seed=1)
        self.assertEqual(body.vision_range, 5.0)
        self.assertEqual(body.hearing_range, 3.0)
        self.assertEqual(body.touch_range, 1.0)
        self.assertEqual(body.smell_range, 1.5)
        self.assertEqual(body.run_step_size, 2.0)
        self.assertEqual(body.move_mode, "walk")

    def test_genome_evolution_keeps_senses_within_caps(self):
        genome = BotGenome(params={"vision_range": 99.0, "hearing_range": 0.2})
        child = genome.mutate(mutation_rate=0.0, rng=random.Random(1))
        self.assertEqual(child.get("vision_range"), 10.0)
        self.assertEqual(child.get("hearing_range"), 3.0)
        self.assertEqual(child.get("run_step_size"), 2.0)
        self.assertEqual(child.validate(), [])

        too_big = BotGenome(params={"vision_range": 11.0})
        self.assertTrue(any("vision_range" in error for error in too_big.validate()))

    def test_sensory_field_boundaries(self):
        visible = GridBody(0, 0, vision_range=5.0).sense(
            TestWorld([WorldObject(5, 0, "food")])
        )
        self.assertEqual(visible["food_detected"], 1.0)
        hidden = GridBody(0, 0, vision_range=5.0).sense(
            TestWorld([WorldObject(6, 0, "food")])
        )
        self.assertEqual(hidden["food_detected"], 0.0)

        heard = GridBody(0, 0, hearing_range=3.0).sense(
            TestWorld([WorldObject(0, 3, "prey", sound="prey_call", loudness=1.0)])
        )
        self.assertEqual(heard["hearing"], 1.0)
        silent = GridBody(0, 0, hearing_range=3.0).sense(
            TestWorld([WorldObject(0, 4, "prey", sound="prey_call", loudness=1.0)])
        )
        self.assertEqual(silent["hearing"], 0.0)

        touched = GridBody(0, 0, touch_range=1.0).sense(
            TestWorld([WorldObject(0, 1, "food")])
        )
        self.assertEqual(touched["touch"], 1.0)
        untouched = GridBody(0, 0, touch_range=1.0).sense(
            TestWorld([WorldObject(0, 2, "food")])
        )
        self.assertEqual(untouched["touch"], 0.0)

    def test_bot_copies_genome_senses_into_body(self):
        genome = BotGenome(params={"vision_range": 7.0, "hearing_range": 5.0})
        bot = Bot(genome, GridBody())
        self.assertEqual(bot.body.vision_range, 7.0)
        self.assertEqual(bot.body.hearing_range, 5.0)
        self.assertEqual(bot.body.run_step_size, 2.0)

    def test_loud_sound_reflex_flees_opposite_direction(self):
        rule = {
            "id": "rf-loud",
            "sense_type": "hearing",
            "signal_type": "loud_sound",
            "signal_threshold": 0.3,
            "action": "flee",
            "priority": 2.0,
        }
        skill = ReflexSkill({"rules": [rule]}, BotGenome.default())
        perception = Perception({
            "loud_sound": 1.0,
            "context": {"threat_position": (0.0, 2.0)},
        })
        proposal = skill.propose(perception, None)
        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.action.kind, "flee")
        self.assertEqual(proposal.action.target, (0.0, 2.0))

        body = GridBody(0, 0, heading=0)
        body.sense(TestWorld([]))
        result = Executor().execute(Decision(proposal.action), None, body)
        self.assertTrue(result.success)
        self.assertLess(body.z, 0.0)

    def test_touch_hit_and_heat_reflexes_retreat_one_cell(self):
        for signal in ("touch_hit", "touch_heat"):
            rule = {
                "id": f"rf-{signal}",
                "sense_type": "touch",
                "signal_type": signal,
                "signal_threshold": 0.3,
                "action": "retreat",
                "priority": 2.0,
            }
            skill = ReflexSkill({"rules": [rule]}, BotGenome.default())
            perception = Perception({
                signal: 1.0,
                "context": {"threat_position": (0.0, 1.0)},
            })
            proposal = skill.propose(perception, None)
            self.assertIsNotNone(proposal, signal)
            self.assertEqual(proposal.action.kind, "retreat")

            body = GridBody(0, 0, heading=0)
            body.sense(TestWorld([]))
            result = Executor().execute(Decision(proposal.action), None, body)
            self.assertTrue(result.success)
            # [ru] Ровно одна клетка в сторону от источника угрозы.
            self.assertEqual((body.x, body.z), (0.0, -1.0))
            self.assertEqual(result.effects.get("cells"), 1)

    def test_touch_reflex_does_not_fire_on_adjacent_food(self):
        genome = BotGenome(
            skills=[
                spec
                for spec in BotGenome.default().skills
                if spec["kind"] in ("reflex",)
            ],
            instinct_patterns=[],
        )
        bot = Bot(genome, GridBody(seed=1))
        perception = bot.body.sense(TestWorld([WorldObject(0, 1, "food", smell="food_smell")]))
        self.assertEqual(perception["touch"], 1.0)
        self.assertEqual(perception.get("touch_hit", 0.0), 0.0)

    def test_prey_adjacent_triggers_grab_reflex(self):
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1))
        perception = bot.body.sense(TestWorld([WorldObject(0, 1, "prey")]))
        self.assertEqual(perception["prey_adjacent"], 1.0)
        self.assertEqual(perception["context"]["prey_position"], (0.0, 1.0))

        decision = bot.mind.decide(perception, bot=bot)
        self.assertEqual(decision.action.kind, "grab")
        self.assertEqual(decision.rule_id, "rf-prey-grab")

    def test_diagonal_prey_triggers_grab_reflex(self):
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1))
        perception = bot.body.sense(TestWorld([WorldObject(1, 1, "prey")]))
        self.assertEqual(perception["prey_adjacent"], 1.0)

        decision = bot.mind.decide(perception, bot=bot)
        self.assertEqual(decision.action.kind, "grab")
        self.assertEqual(decision.rule_id, "rf-prey-grab")

    def test_goal_approach_requires_all_other_tasks_done(self):
        world = TestWorld([], task=None)
        world.goal = (0, 3)
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1))
        perception = bot.body.sense(world)
        self.assertGreaterEqual(perception["goal_vision"], 0.3)
        self.assertEqual(perception["context"]["goal_position"], (0.0, 3.0))

        # [ru] Видеть цель недостаточно: пока не выполнены остальные задачи,
        #      бот не идёт к ней и не застревает на ней.
        # [en] Seeing the goal is not enough: until the other tasks are done the
        #      bot neither heads for the goal nor gets stuck on it.
        decision = bot.mind.decide(perception, bot=bot)
        self.assertNotEqual(decision.action.kind, "approach")
        self.assertNotEqual(decision.rule_id, "rf-goal-approach")

        # [ru] Когда Universe сообщает приоритет цели — бот идёт к ней.
        # [en] Once the Universe reports the goal priority, the bot heads for it.
        perception["goal_priority"] = 1.0
        decision = bot.mind.decide(perception, bot=bot)
        self.assertEqual(decision.action.kind, "approach")
        self.assertEqual(decision.rule_id, "rf-goal-approach")


class EatingTests(unittest.TestCase):
    def test_eat_restores_ten_percent_and_consumes_food(self):
        body = GridBody(0, 0, max_hp=100, health=50)
        body.food_reserve = 2
        body.fruits = 1
        body.meat = 1

        result = Executor().execute(Decision(Action("eat")), None, body)

        self.assertTrue(result.success)
        self.assertEqual(result.effects.get("food_eaten"), 1)
        self.assertAlmostEqual(body.health, 60.0)
        self.assertEqual(body.food_eaten, 1)
        # [ru] Единица пищи стоит 10% максимального здоровья; из инвентаря
        #      сначала тратятся фрукты, затем мясо.
        # [en] One food unit is worth 10% of max health; fruits are used
        #      before meat.
        self.assertEqual(body.fruits, 0)
        self.assertEqual(body.meat, 1)
        self.assertEqual(body.food_reserve, 1)

    def test_eat_fails_without_food_or_when_full(self):
        hungry = GridBody(0, 0, max_hp=100, health=40)
        no_food = Executor().execute(Decision(Action("eat")), None, hungry)
        self.assertFalse(no_food.success)
        self.assertEqual(no_food.reason, "no_food_inventory")

        full = GridBody(0, 0, max_hp=100, health=100)
        full.food_reserve = 1
        full.fruits = 1
        not_hungry = Executor().execute(Decision(Action("eat")), None, full)
        self.assertFalse(not_hungry.success)
        self.assertEqual(not_hungry.reason, "not_hungry")
        self.assertEqual(full.fruits, 1)
        self.assertEqual(full.food_reserve, 1)

    def test_bulk_eat_caps_at_full_health(self):
        body = GridBody(0, 0, max_hp=100, health=50)
        body.food_reserve = 9
        body.fruits = 9

        result = Executor().execute(
            Decision(Action("eat", params={"amount": 9})), None, body
        )

        self.assertTrue(result.success)
        self.assertEqual(body.health, 100.0)
        self.assertEqual(result.effects.get("food_eaten"), 5)
        self.assertEqual(body.food_eaten, 5)
        self.assertEqual(body.fruits, 4)

    def test_low_health_with_food_triggers_eat_reflex(self):
        bot = Bot(BotGenome.default(), GridBody(0, 0, max_hp=100, health=55, seed=1))
        bot.body.food_reserve = 2
        bot.body.fruits = 2

        perception = bot.body.sense(TestWorld([]))

        self.assertGreater(perception["hunger"], 0.0)
        self.assertEqual(perception["food_inventory"], 2.0)
        decision = bot.mind.decide(perception, bot=bot)
        self.assertEqual(decision.action.kind, "eat")
        self.assertEqual(decision.rule_id, "rf-eat")

    def test_full_health_does_not_trigger_eat_reflex(self):
        bot = Bot(BotGenome.default(), GridBody(0, 0, max_hp=100, health=100, seed=1))
        bot.body.food_reserve = 2
        bot.body.fruits = 2

        perception = bot.body.sense(TestWorld([]))

        self.assertEqual(perception["hunger"], 0.0)
        decision = bot.mind.decide(perception, bot=bot)
        self.assertNotEqual(decision.action.kind, "eat")


class MemoryTests(unittest.TestCase):
    def test_map_memory_records_terrain_objects_and_predators(self):
        memory = MapMemory()
        memory.mark_visited(0, 0, 1)
        memory.set_terrain(0, 0, "grass", 1)
        memory.record_object(0, 2, "food", 1)
        memory.record_object(2, 0, "predator", 1)

        self.assertEqual(memory.known_cells(), 3)
        self.assertTrue(memory.cells[(0, 0)].visited)
        self.assertEqual(memory.cells[(0, 0)].terrain, "grass")
        self.assertEqual(memory.nearest("food", 0, 0)[:2], (0, 2))
        self.assertEqual(memory.known_predators(), [(2, 0, 1)])
        self.assertIn((0, 0), memory.frontier())

    def test_map_memory_merge_and_diff(self):
        a = MapMemory()
        a.mark_visited(0, 0, 1)
        b = MapMemory()
        b.mark_visited(1, 1, 2)
        b.set_terrain(1, 1, "water", 2)

        self.assertEqual(a.diff(b).known_cells(), 1)
        self.assertEqual(a.merge(b), 1)
        self.assertEqual(a.known_cells(), 2)
        self.assertEqual(a.cells[(1, 1)].terrain, "water")

        # [ru] Сериализация/десериализация сохраняет клетки.
        # [en] Serialize/deserialize keeps the cells.
        restored = MapMemory.from_dict(a.to_dict())
        self.assertEqual(restored.known_cells(), 2)
        self.assertEqual(restored.cells[(1, 1)].terrain, "water")

    def test_memory_knowledge_provider_predicts_approach(self):
        memory = MapMemory()
        memory.record_object(0, 2, "food", 1)
        provider = MemoryKnowledgeProvider(memory)
        perception = Perception({"position": (0, 0)})

        candidates = provider.retrieve("найти еду", perception, limit=3)
        self.assertTrue(candidates)
        analogies = provider.analogize("найти еду", candidates, limit=2)
        action = provider.predict("найти еду", analogies, perception)

        self.assertIsNotNone(action)
        self.assertEqual(action.kind, "approach")
        self.assertEqual(action.target, (0.0, 2.0))


class InstinctComplexTests(unittest.TestCase):
    def _skill(self, patterns):
        return InstinctSkill({"patterns": patterns}, BotGenome.default())

    def test_fire_complex_needs_smell_and_crackling(self):
        patterns = [
            p
            for p in BotGenome.default().instinct_patterns
            if p.get("id") == "in-fire-avoid"
        ]
        skill = self._skill(patterns)

        both = Perception(
            {"burn_smell": 1.0, "crackling": 0.5, "context": {"threat_position": (3, 0)}}
        )
        proposal = skill.propose(both, None)
        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.action.kind, "retreat")
        self.assertEqual(proposal.rule_id, "in-fire-avoid")

        only_smell = Perception({"burn_smell": 1.0, "context": {"threat_position": (3, 0)}})
        self.assertIsNone(skill.propose(only_smell, None))

    def test_complex_requires_consecutive_steps(self):
        skill = self._skill(
            [
                {
                    "id": "tmp",
                    "conditions": [{"signal": "threat", "op": ">", "value": 0.5}],
                    "min_score": 1.0,
                    "repeat": 2,
                    "action": "retreat",
                    "priority": 1.0,
                }
            ]
        )
        held = Perception({"threat": 1.0, "context": {"threat_position": (1, 0)}})

        self.assertIsNone(skill.propose(held, None))  # 1st step: not enough
        self.assertIsNotNone(skill.propose(held, None))  # 2nd step: fires

        skill.propose(Perception({"threat": 0.0, "context": {}}), None)  # break
        self.assertIsNone(skill.propose(held, None))  # streak reset

    def test_shelter_instinct_targets_known_shelter(self):
        skill = self._skill(
            [
                {
                    "id": "sh",
                    "conditions": [{"signal": "health_ratio", "op": "<", "value": 0.5}],
                    "min_score": 1.0,
                    "action": "approach",
                    "priority": 1.5,
                    "target_key": "nearest_known_shelter",
                }
            ]
        )
        # [ru] Без известного укрытия инстинкт молчит.
        # [en] Without a known shelter the instinct stays silent.
        self.assertIsNone(skill.propose(Perception({"health_ratio": 0.3, "context": {}}), None))

        proposal = skill.propose(
            Perception({"health_ratio": 0.3, "context": {"nearest_known_shelter": (0, -1)}}),
            None,
        )
        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.action.target, (0, -1))


class PredictorTests(unittest.TestCase):
    def test_forward_roundtrip_and_validate(self):
        from agi_evolution.domain.entities.predictor import Predictor, random_predictor

        predictor = random_predictor(hidden=[6, 4], seed=1)
        self.assertEqual(predictor.validate(), [])
        probs = predictor.forward(predictor.feature_vector(Perception({"threat": 1.0})))
        self.assertAlmostEqual(sum(probs), 1.0, places=6)

        restored = Predictor.from_dict(predictor.to_dict())
        self.assertEqual(restored.layers, predictor.layers)
        self.assertEqual(
            restored.forward(restored.feature_vector(Perception({}))),
            predictor.forward(predictor.feature_vector(Perception({}))),
        )

    def test_mutation_and_crossover_stay_valid(self):
        from agi_evolution.domain.entities.predictor import random_predictor

        rng = random.Random(5)
        for seed in range(25):
            predictor = random_predictor(hidden=[5, 4], seed=seed)
            child = predictor.clone().mutate(rng, 0.6)
            self.assertEqual(child.validate(), [], f"seed {seed} layers {child.layers}")
        a = random_predictor(seed=1)
        b = random_predictor(seed=2)
        self.assertEqual(a.crossover(b, rng).validate(), [])

    def test_predictor_skill_proposes_when_enabled(self):
        from agi_evolution.domain.entities.predictor import (
            DEFAULT_ACTIONS,
            FEATURE_NAMES,
            Predictor,
        )

        layers = [len(FEATURE_NAMES), 3, len(DEFAULT_ACTIONS)]
        predictor = Predictor(layers, seed=1)
        # [ru] Форсируем предпочтение действия "explore".
        # [en] Force a preference for the "explore" action.
        predictor.biases[-1][DEFAULT_ACTIONS.index("explore")] = 100.0

        genome = BotGenome.default()
        genome.predictor = predictor.to_dict()
        self.assertEqual(genome.validate(), [])
        bot = Bot(genome, GridBody(0, 0, seed=1))

        perception = Perception({"health_ratio": 0.5, "context": {}})
        decision = bot.mind.decide(perception, bot=bot)
        self.assertEqual(decision.action.kind, "explore")

    def test_disabled_predictor_is_silent(self):
        bot = Bot(BotGenome.default(), GridBody(0, 0, seed=1))
        perception = Perception({"health_ratio": 0.5, "context": {}})
        decision = bot.mind.decide(perception, bot=bot)
        self.assertNotEqual(decision.rule_id, "instinct:predictor")


class EvolutionTests(unittest.TestCase):
    def _scenario(self):
        from agi_evolution.applications.simulation.scenario_store import default_definition

        scenario = default_definition(width=10, height=10, relief=False)
        scenario.update(
            {
                "name": "goal",
                "success_criteria": {"reach_goal": True},
                "max_steps": 20,
                "goal": [0.0, 3.0],
                "bot_start": {"x": 0.0, "z": 0.0, "heading": 0},
                "objects": [],
            }
        )
        return scenario

    def test_ga_keeps_best_non_decreasing_and_saves(self):
        from agi_evolution.applications.evolution import (
            EvolveConfig,
            evolve,
            make_scenario_fitness,
            save_best_predictor,
        )

        fitness = make_scenario_fitness([self._scenario()], [1], max_steps=20)
        config = EvolveConfig(
            population_size=6,
            generations=3,
            elite=2,
            tournament=2,
            mutation_rate=0.2,
            seed=1,
        )
        result = evolve(fitness, config)

        bests = [entry["best"] for entry in result["history"]]
        self.assertEqual(bests, sorted(bests))  # elitism: never worsens
        self.assertEqual(result["best"].validate(), [])
        self.assertTrue(result["best"].enabled)

        with tempfile.TemporaryDirectory() as tmp:
            saved = save_best_predictor(
                result["best"], str(Path(tmp) / "best.json"), fitness=result["best_fitness"]
            )
            self.assertTrue(Path(saved["path"]).is_file())


if __name__ == "__main__":
    unittest.main()