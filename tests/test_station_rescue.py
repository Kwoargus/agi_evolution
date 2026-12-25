# tests/test_station_rescue.py
"""
[ru] Тесты демо-сценария «Спасение на повреждённой станции»: динамика огня и
безопасной зоны, бюджет энергии, пять уровней поведения и детерминизм прогона.

[en] Tests for the "rescue on a damaged station" demo: fire/safe-zone dynamics,
energy budget, the five behaviour levels and run determinism.
"""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.applications.simulation.station_rescue import (
    Station,
    StationRescueDemo,
    run_demo,
)


class StationTests(unittest.TestCase):
    def test_fire_grows_and_safe_zone_narrows(self) -> None:
        station = Station()
        self.assertGreater(station.fire_radius(5), station.fire_radius(0))
        self.assertLess(station.safe_fraction(5), station.safe_fraction(0))
        self.assertGreater(station.safe_fraction(0), 0.9)


class DemoBeatsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.demo_run = run_demo()

    def test_all_five_levels_present(self) -> None:
        levels = {beat.level for beat in self.demo_run.beats}
        self.assertTrue({"reflex", "instinct", "emotion", "thinking", "consciousness"} <= levels)

    def test_reflexes_dodge_spark_and_debris(self) -> None:
        reflex = [b for b in self.demo_run.beats if b.level == "reflex"]
        self.assertEqual([b.proposal["action"] for b in reflex], ["move_backward", "avoid"])

    def test_instinct_recharge_and_smoke_avoid(self) -> None:
        instinct = [b for b in self.demo_run.beats if b.level == "instinct"]
        self.assertEqual(instinct[0].proposal["action"], "approach")  # тяга к энергии
        self.assertEqual(instinct[1].proposal["action"], "avoid")     # избегание гари

    def test_emotion_anxiety_frustration_empathy(self) -> None:
        emotion = [b for b in self.demo_run.beats if b.level == "emotion"]
        self.assertGreater(emotion[0].anxiety, 0.5)
        self.assertGreater(emotion[0].frustration, 0.5)
        self.assertGreater(emotion[1].empathy, 0.7)

    def test_thinking_plans_with_tool_and_budget(self) -> None:
        thinking = [b for b in self.demo_run.beats if b.level == "thinking" and b.tool][0]
        self.assertEqual(thinking.tool, "рычаг")
        self.assertIsNotNone(thinking.budget)
        self.assertIn("cost_self_charge", thinking.budget)

    def test_consciousness_conflict_is_real(self) -> None:
        conflict = next(b for b in self.demo_run.beats if b.decision == "спасти напарника")
        budget = conflict.budget
        self.assertEqual(budget["self_feasible"], 1.0)
        self.assertEqual(budget["rescue_feasible"], 1.0)
        # Энергии не хватает на оба варианта сразу — это и есть конфликт.
        self.assertGreater(budget["cost_self_charge"] + budget["cost_rescue"], budget["energy_now"])

    def test_consciousness_self_report(self) -> None:
        reports = [b for b in self.demo_run.beats if b.self_report]
        self.assertTrue(reports)
        self.assertIn("энерг", reports[0].self_report.lower())

    def test_rescue_and_world_model(self) -> None:
        self.assertTrue(self.demo_run.summary["partner_rescued"])
        self.assertGreaterEqual(self.demo_run.summary["world_causal_rules"], 2)
        demo = StationRescueDemo()
        demo.run()
        self.assertIn(("debris", "clear_with_lever"), demo.metamodel.world.causal_rules)
        self.assertGreater(demo.metamodel.social.get_trust("partner"), 0.5)

    def test_run_is_deterministic(self) -> None:
        self.assertEqual(run_demo().to_dict(), run_demo().to_dict())


if __name__ == "__main__":
    unittest.main()
