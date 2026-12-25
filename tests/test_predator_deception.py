# tests/test_predator_deception.py
"""
[ru] Тесты демо-сценария «Неизвестный хищник и обманный манёвр»: геометрия сектора
обзора, пять уровней поведения и детерминизм прогона.

[en] Tests for the "unknown predator and deceptive maneuver" demo: vision-sector
geometry, the five behaviour levels and run determinism.
"""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.applications.simulation.predator_deception import (
    Arena,
    PredatorDeceptionDemo,
    run_demo,
)


class ArenaTests(unittest.TestCase):
    def test_territory_and_cover(self) -> None:
        arena = Arena()
        self.assertTrue(arena.in_territory(5.0, 5.0))
        self.assertFalse(arena.in_territory(0.0, 1.0))
        self.assertTrue(arena.hidden_by_cover(4.0, 3.0))

    def test_vision_sector(self) -> None:
        arena = Arena()
        # Хищник смотрит на запад: агент прямо перед ним — виден.
        self.assertTrue(arena.in_sector((6.0, 4.0), 180.0, (3.0, 4.0)))
        # Тот же хищник, но смотрит на восток: агент за спиной — не виден.
        self.assertFalse(arena.in_sector((6.0, 4.0), 0.0, (3.0, 4.0)))
        # Агент в укрытии не виден даже в секторе.
        self.assertFalse(arena.in_sector((4.0, 4.0), 180.0, (4.0, 3.0)))


class DemoBeatsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.demo_run = run_demo()

    def test_all_five_levels_present(self) -> None:
        levels = {beat.level for beat in self.demo_run.beats}
        self.assertTrue({"reflex", "instinct", "emotion", "thinking", "consciousness"} <= levels)

    def test_reflex_freeze_on_sound(self) -> None:
        reflex = [b for b in self.demo_run.beats if b.level == "reflex"]
        self.assertTrue(reflex)
        self.assertEqual(reflex[0].proposal["action"], "wait")
        self.assertFalse(reflex[0].seen)

    def test_reflex_flee_on_visual_contact(self) -> None:
        reflex = [b for b in self.demo_run.beats if b.level == "reflex"]
        self.assertEqual(reflex[1].proposal["action"], "flee")
        self.assertTrue(reflex[1].seen)

    def test_instinct_hides(self) -> None:
        instinct = [b for b in self.demo_run.beats if b.level == "instinct" and b.proposal]
        self.assertTrue(instinct)
        self.assertEqual(instinct[0].proposal["action"], "hide")

    def test_emotion_fear_beats_curiosity(self) -> None:
        emotion = [b for b in self.demo_run.beats if b.level == "emotion"][0]
        self.assertGreater(emotion.fear, emotion.curiosity)
        self.assertLess(emotion.risk_appetite, 0.5)

    def test_thinking_uses_distraction(self) -> None:
        thinking = [b for b in self.demo_run.beats if b.level == "thinking" and b.proposal][-1]
        self.assertEqual(thinking.proposal["action"], "throw_object")
        self.assertTrue(thinking.distractor)

    def test_consciousness_self_as_observed_and_wait(self) -> None:
        observed = [b for b in self.demo_run.beats
                    if b.level == "consciousness" and b.proposal and b.proposal["action"] == "wait"]
        self.assertTrue(observed)
        self.assertFalse(observed[0].seen)  # скрыт укрытием, поэтому выжидание безопасно

    def test_consciousness_revises_world_model(self) -> None:
        revised = [b for b in self.demo_run.beats if b.model]
        self.assertTrue(revised)
        self.assertNotEqual(revised[0].model["old"], revised[0].model["new"])

    def test_knowledge_and_metamodel(self) -> None:
        self.assertIn("сектор", self.demo_run.summary["knowledge"].lower())
        self.assertGreaterEqual(self.demo_run.summary["world_causal_rules"], 2)
        demo = PredatorDeceptionDemo()
        demo.run()
        self.assertIn(("predator", "wait_while_unseen"), demo.metamodel.world.causal_rules)

    def test_run_is_deterministic(self) -> None:
        self.assertEqual(run_demo().to_dict(), run_demo().to_dict())


if __name__ == "__main__":
    unittest.main()
