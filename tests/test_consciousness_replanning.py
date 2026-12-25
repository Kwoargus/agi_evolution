# tests/test_consciousness_replanning.py
"""
[ru] Тесты исполнения плана и перепланирования (ADR 0003, фаза 5): исполнение
через Executor, продвижение/сброс плана, перепланировка при неудаче и смене
ситуации, запись опыта в подграф Себя и доверия в Социуме.

[en] Plan execution and replanning tests (ADR 0003, phase 5): execution via the
Executor, plan advance/reset, replanning on failure and situation change, and
recording experience into Self and trust into Society.
"""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.cognition.consciousness.metamodel import MetaModel
from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.values.action import Action, ActionResult, Perception
from agi_evolution.domain.values.consciousness import Plan, PlanStep
from agi_evolution.runtime.consciousness_runtime import (
    ExecutorPlanExecution,
    MetamodelBridge,
    action_for_step,
    situation_changed,
)
from agi_evolution.runtime.cognitive_cycle import Mind, MindConfig


class _FakeExecutor:
    def __init__(self, fail_at: int | None = None) -> None:
        self.fail_at = fail_at
        self.calls = 0

    def execute(self, decision, mind, body):
        self.calls += 1
        ok = self.calls != self.fail_at
        return ActionResult(action=decision.action, success=ok, reward=0.1 if ok else -0.1,
                            reason="ok" if ok else "blocked")


class ExecutionAdapterTests(unittest.TestCase):
    def test_action_for_step(self) -> None:
        self.assertEqual(action_for_step("отступить к безопасному месту").kind, "retreat")
        self.assertEqual(action_for_step("наблюдать ситуацию").kind, "explore")
        self.assertIsNone(action_for_step("размышлять"))

    def test_plan_execution_all_steps(self) -> None:
        plan = Plan("v1", (PlanStep("наблюдать ситуацию"), PlanStep("исследовать окружение")))
        adapter = ExecutorPlanExecution(_FakeExecutor(), mind=None, body=None)
        results = adapter.execute(plan)
        self.assertEqual(len(results), 2)
        self.assertTrue(all(r.success for r in results))

    def test_plan_execution_stops_on_failure(self) -> None:
        plan = Plan("v1", (PlanStep("наблюдать ситуацию"), PlanStep("исследовать окружение")))
        adapter = ExecutorPlanExecution(_FakeExecutor(fail_at=2), mind=None, body=None)
        results = adapter.execute(plan)
        self.assertEqual(len(results), 2)
        self.assertTrue(results[0].success)
        self.assertFalse(results[1].success)
        self.assertTrue(results[1].new_situation)

    def test_situation_changed(self) -> None:
        calm = Perception({"threat": 0.0, "health_ratio": 1.0})
        danger = Perception({"threat": 0.5, "health_ratio": 1.0})
        hurt = Perception({"threat": 0.0, "health_ratio": 0.5})
        self.assertFalse(situation_changed(None, danger))
        self.assertTrue(situation_changed(calm, danger))
        self.assertTrue(situation_changed(calm, hurt))
        self.assertFalse(situation_changed(calm, Perception({"threat": 0.0, "health_ratio": 1.0})))


class MetamodelBridgeTests(unittest.TestCase):
    def test_record_and_trust(self) -> None:
        metamodel = MetaModel(bot_id="b")
        bridge = MetamodelBridge(metamodel)
        bridge.record("испытание", "explore", success=True, reward=0.2)
        self.assertEqual(len(metamodel.self_model.experiences), 1)
        bridge.record_interaction("peer-1", "share_food", True)
        self.assertGreater(metamodel.social.get_trust("peer-1"), 0.5)


class MindReplanningTests(unittest.TestCase):
    def _mind(self) -> Mind:
        return Mind(
            BotGenome.default(),
            config=MindConfig(dispatcher_enabled=True),
            metamodel=MetaModel(bot_id="b"),
        )

    @staticmethod
    def _perception(**extra) -> Perception:
        data = {"health_ratio": 1.0, "hunger": 0.3, "novelty": 0.5,
                "context": {"task": "исследовать окружение"}}
        data.update(extra)
        return Perception(data)

    def test_plan_is_built_and_proposed(self) -> None:
        mind = self._mind()
        mind.decide(self._perception())
        self.assertIsNotNone(mind.active_plan)
        self.assertTrue(any(getattr(p, "rule_id", None) == "consciousness:plan" for p in mind.last_proposals))

    def test_failed_step_triggers_replan(self) -> None:
        mind = self._mind()
        mind.decide(self._perception())
        self.assertIsNotNone(mind.active_plan)
        result = ActionResult(action=Action("explore"), success=False, reward=-0.1, reason="blocked")
        mind.observe(result)
        self.assertIsNone(mind.active_plan)

    def test_completed_plan_is_replaced(self) -> None:
        mind = self._mind()
        mind.decide(self._perception())
        steps = len(mind.active_plan.steps)
        for _ in range(steps):
            mind.observe(ActionResult(action=Action("explore"), success=True, reward=0.1, reason="ok"))
        self.assertIsNone(mind.active_plan)

    def test_situation_change_triggers_replan(self) -> None:
        mind = self._mind()
        mind.decide(self._perception())
        first_deliberation = mind.last_deliberation
        threat = self._perception(threat=0.9, predator_vision=1.0)
        mind.decide(threat)
        self.assertIsNot(mind.last_deliberation, first_deliberation)
        self.assertIs(mind._plan_start_perception, threat)

    def test_experience_recorded_into_metamodel(self) -> None:
        mind = self._mind()
        mind.decide(self._perception())
        before = len(mind.metamodel.self_model.experiences)
        mind.observe(ActionResult(action=Action("explore"), success=True, reward=0.1, reason="ok"))
        self.assertEqual(len(mind.metamodel.self_model.experiences), before + 1)

    def test_share_updates_social_trust(self) -> None:
        mind = self._mind()
        mind.decide(self._perception())
        mind.observe(ActionResult(action=Action("share_food", target="kin-1"), success=True,
                                  reward=0.3, reason="ok"))
        self.assertGreater(mind.metamodel.social.get_trust("kin-1"), 0.5)


class EndToEndTests(unittest.TestCase):
    def test_bot_with_consciousness_over_universe(self) -> None:
        from agi_evolution.environment import Universe, UniverseConfig
        from agi_evolution.runtime.agent import Bot
        from agi_evolution.runtime.embodiment import GridBody

        metamodel = MetaModel(bot_id="b")
        genome = BotGenome.default()
        mind = Mind(genome, config=MindConfig(dispatcher_enabled=True), metamodel=metamodel)
        bot = Bot(genome, GridBody(seed=1), mind=mind)
        universe = Universe(UniverseConfig(seed=1, max_steps=30, predator_range=5.0))
        universe.add_bot(bot, x=0, z=0)
        universe.add_fire(0, -4)
        universe.add_predator(0, 4)
        universe.execute("start")
        for _ in range(30):
            universe.execute("step")
            if universe.state == "finished":
                break
        self.assertGreaterEqual(len(metamodel.self_model.experiences), 1)


if __name__ == "__main__":
    unittest.main()
