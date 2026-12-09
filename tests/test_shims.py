# tests/test_shims.py
"""
[ru] Проверка shim-слоя на старых путях ``core.*`` и ``db.*``.
[en] Contract tests for the backward-compatible shims at old paths.

Run with:
    python3 -m unittest tests.test_shims -v
"""

from __future__ import annotations

import unittest


class ShimIdentityTests(unittest.TestCase):
    def test_action_shim_points_to_domain_value(self):
        from agi_evolution.domain.values.action import Action as NewAction
        from core.action import Action as OldAction

        self.assertIs(OldAction, NewAction)

    def test_body_shim_points_to_domain_port(self):
        from agi_evolution.domain.ports.body import Body as NewBody
        from core.body import Body as OldBody

        self.assertIs(OldBody, NewBody)

    def test_outcome_shim_points_to_experience(self):
        from agi_evolution.domain.values.experience import OutcomeLog as NewLog
        from core.outcome import OutcomeLog as OldLog

        self.assertIs(OldLog, NewLog)

    def test_identity_shim_points_to_domain_entity(self):
        from agi_evolution.domain.entities.identity import BotIdentity as NewIdentity
        from core.identity import BotIdentity as OldIdentity

        self.assertIs(OldIdentity, NewIdentity)

    def test_genome_shim_points_to_domain_entity(self):
        from agi_evolution.domain.entities.genome import BotGenome as NewGenome
        from core.bot_genome import BotGenome as OldGenome

        self.assertIs(OldGenome, NewGenome)

    def test_executor_shim_points_to_runtime(self):
        from agi_evolution.runtime.action_executor import Executor as NewExecutor
        from core.executor import Executor as OldExecutor

        self.assertIs(OldExecutor, NewExecutor)

    def test_mind_shim_points_to_cognitive_cycle(self):
        from agi_evolution.runtime.cognitive_cycle import Mind as NewMind
        from core.mind import Mind as OldMind

        self.assertIs(OldMind, NewMind)

    def test_bot_shim_points_to_runtime_agent(self):
        from agi_evolution.runtime.agent import Bot as NewBot
        from core.bot import Bot as OldBot

        self.assertIs(OldBot, NewBot)

    def test_grid_body_shim_points_to_embodiment(self):
        from agi_evolution.runtime.embodiment import GridBody as NewBody
        from core.bodies import GridBody as OldBody

        self.assertIs(OldBody, NewBody)

    def test_skill_shims_point_to_cognition(self):
        from agi_evolution.cognition import ReflexSkill as NewReflex
        from agi_evolution.cognition.base import Skill as NewSkill
        from agi_evolution.cognition.consciousness import ConsciousnessSkill as NewConsciousness
        from agi_evolution.cognition.emotions import EmotionSkill as NewEmotion
        from agi_evolution.cognition.instincts import InstinctSkill as NewInstinct
        from agi_evolution.cognition.thinking import ThinkingSkill as NewThinking
        from agi_evolution.knowledge.graphs import (
            InMemoryKnowledgeProvider as NewProvider,
        )
        from core.skills import (
            ConsciousnessSkill as OldConsciousness,
            EmotionSkill as OldEmotion,
            InstinctSkill as OldInstinct,
            ReflexSkill as OldReflex,
            ThinkingSkill as OldThinking,
        )
        from core.skills import InMemoryKnowledgeProvider as OldProvider
        from core.skills.base import Skill as OldSkill

        self.assertIs(OldSkill, NewSkill)
        self.assertIs(OldReflex, NewReflex)
        self.assertIs(OldInstinct, NewInstinct)
        self.assertIs(OldEmotion, NewEmotion)
        self.assertIs(OldThinking, NewThinking)
        self.assertIs(OldConsciousness, NewConsciousness)
        self.assertIs(OldProvider, NewProvider)

    def test_scenario_shim_points_to_applications(self):
        from agi_evolution.applications.training import Scenario as NewScenario
        from core.scenarios import Scenario as OldScenario

        self.assertIs(OldScenario, NewScenario)

    def test_repository_shim_points_to_infrastructure(self):
        from agi_evolution.infrastructure.repositories.bot_repository import (
            InMemoryBotRepository as NewRepository,
        )
        from db.bot_repository import InMemoryBotRepository as OldRepository

        self.assertIs(OldRepository, NewRepository)


class ShimFunctionalTests(unittest.TestCase):
    def test_old_imports_still_build_a_working_bot(self):
        from core.action import Perception
        from core.bodies import GridBody
        from core.bot import Bot
        from core.bot_genome import BotGenome

        bot = Bot(BotGenome.default(), GridBody(seed=1))
        perception = Perception({"event_description": "пусто", "context": {}})
        decision = bot.mind.decide(perception, bot=bot)
        self.assertIsNotNone(decision)
        self.assertTrue(bot.alive)


if __name__ == "__main__":
    unittest.main()
