# tests/test_anomaly_scout.py
"""
[ru] Тесты демо-сценария «Автономный исследователь в аномальной зоне»: ландшафт,
пять уровней поведения и детерминизм прогона.

[en] Tests for the "autonomous explorer in an anomaly zone" demo: landscape, the
five behaviour levels and run determinism.
"""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.applications.simulation.anomaly_scout import (
    AnomalyScoutDemo,
    Landscape,
    run_demo,
)


class LandscapeTests(unittest.TestCase):
    def test_radiation_and_novelty(self) -> None:
        land = Landscape()
        self.assertAlmostEqual(land.radiation(*land.anomaly_center), 1.0, places=6)
        self.assertEqual(land.radiation(0.0, 0.0), 0.0)
        self.assertGreater(land.novelty(*land.anomaly_center), land.novelty(0.0, 0.0))


class DemoBeatsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.demo_run = run_demo()

    def test_all_five_levels_present(self) -> None:
        levels = {beat.level for beat in self.demo_run.beats}
        self.assertTrue({"reflex", "instinct", "emotion", "thinking", "consciousness"} <= levels)

    def test_reflex_retreats_from_radiation(self) -> None:
        reflex = [b for b in self.demo_run.beats if b.level == "reflex"]
        self.assertTrue(reflex)
        self.assertEqual(reflex[0].proposal["action"], "retreat")
        self.assertGreater(reflex[0].radiation, 0.3)

    def test_instinct_seeks_shelter(self) -> None:
        instinct = [b for b in self.demo_run.beats if b.level == "instinct" and b.proposal]
        self.assertTrue(instinct)
        self.assertEqual(instinct[0].proposal["action"], "hide")

    def test_emotion_conflict_interest_wins(self) -> None:
        emotion = [b for b in self.demo_run.beats if b.level == "emotion"][0]
        self.assertGreater(emotion.fear, 0.1)
        self.assertGreater(emotion.interest, emotion.fear)

    def test_thinking_runs_safe_experiment(self) -> None:
        thinking = [b for b in self.demo_run.beats if b.level == "thinking" and b.proposal][0]
        self.assertEqual(thinking.proposal["action"], "push_object")

    def test_consciousness_integrates_knowledge(self) -> None:
        conscious = [b for b in self.demo_run.beats if b.level == "consciousness" and b.knowledge]
        self.assertTrue(conscious)
        self.assertIn("аномал", conscious[0].knowledge.lower())
        self.assertEqual(conscious[0].verdict, "допустимо")
        self.assertGreaterEqual(self.demo_run.summary["world_causal_rules"], 1)
        self.assertGreaterEqual(self.demo_run.summary["experiences"], 1)

    def test_metamodel_holds_new_rule(self) -> None:
        demo = AnomalyScoutDemo()
        demo.run()
        self.assertIn(("anomaly", "approach"), demo.metamodel.world.causal_rules)

    def test_run_is_deterministic(self) -> None:
        self.assertEqual(run_demo().to_dict(), run_demo().to_dict())


if __name__ == "__main__":
    unittest.main()
