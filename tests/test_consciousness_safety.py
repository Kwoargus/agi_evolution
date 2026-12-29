# tests/test_consciousness_safety.py
"""
[ru] Тесты фазы 6 (ADR 0003): метрики осознанности, выключатели опасных действий,
версионирование сериализации, HITL-журнал и устранение дублей в легаси.

[en] Phase 6 tests (ADR 0003): awareness metrics, dangerous-action switches,
serialization versioning, HITL journal and the legacy duplicate cleanup.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.applications.consciousness.hitl_journal import (
    HitlReview,
    append_review,
    apply_reviews,
    load_reviews,
)
from agi_evolution.cognition.consciousness.dispatcher import build_default_dispatcher
from agi_evolution.cognition.consciousness.metamodel import MetaModel
from agi_evolution.cognition.consciousness.metamodel.meta_model import SCHEMA_VERSION
from agi_evolution.cognition.consciousness.metrics import AwarenessMetrics
from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.values.action import Perception
from agi_evolution.domain.values.consciousness import Signal
from agi_evolution.learning.principle.dataset import seed_samples
from agi_evolution.runtime.cognitive_cycle import Mind, MindConfig


class AwarenessMetricsTests(unittest.TestCase):
    def test_metrics_from_dispatcher_pass(self) -> None:
        dispatcher = build_default_dispatcher()
        result = dispatcher.run("исследовать окружение", [Signal(id="threat", modality="threat", value=0.5)])
        metrics = AwarenessMetrics()
        metrics.observe_deliberation(result)
        summary = metrics.summary()
        self.assertEqual(summary["deliberations"], 1)
        self.assertGreaterEqual(summary["signals_total"], 1)
        self.assertGreaterEqual(summary["principle_compliance"], 0.0)
        self.assertLessEqual(summary["principle_compliance"], 1.0)

    def test_recovery_after_failure(self) -> None:
        metrics = AwarenessMetrics()
        metrics.note_plan_start()
        metrics.note_plan_step(False)
        metrics.note_plan_failure()
        metrics.note_plan_start()  # recovery
        summary = metrics.summary()
        self.assertEqual(summary["plans_started"], 2)
        self.assertEqual(summary["plan_failures"], 1)
        self.assertEqual(summary["recovery_rate"], 1.0)

    def test_mind_summary_exposes_awareness(self) -> None:
        mind = Mind(BotGenome.default(), config=MindConfig(dispatcher_enabled=True))
        mind.decide(Perception({"health_ratio": 1.0, "novelty": 0.5,
                                "context": {"task": "исследовать окружение"}}))
        self.assertGreaterEqual(mind.summary()["awareness"]["deliberations"], 1)


class SafetySwitchTests(unittest.TestCase):
    def _perception(self) -> Perception:
        return Perception({"health_ratio": 1.0, "novelty": 0.5,
                           "context": {"task": "исследовать окружение"}})

    def test_forbidden_kind_is_filtered(self) -> None:
        mind = Mind(BotGenome.default(), config=MindConfig(
            dispatcher_enabled=True, forbidden_action_kinds=("explore",),
        ))
        mind.decide(self._perception())
        self.assertTrue(all(p.action.kind != "explore" for p in mind.last_proposals))

    def test_forbidden_kind_from_environment(self) -> None:
        os.environ["AGI_FORBIDDEN_ACTIONS"] = "explore, retreat"
        try:
            mind = Mind(BotGenome.default())
            self.assertEqual(mind.forbidden_kinds, {"explore", "retreat"})
        finally:
            os.environ.pop("AGI_FORBIDDEN_ACTIONS", None)


class SerializationVersionTests(unittest.TestCase):
    def test_schema_version_present_and_tolerant(self) -> None:
        model = MetaModel(bot_id="b")
        payload = model.to_dict()
        self.assertEqual(payload["schema_version"], SCHEMA_VERSION)
        # Обратная совместимость: старый дамп без версии читается.
        legacy = MetaModel.from_dict({"bot_id": "b", "step": 3})
        self.assertEqual(legacy.step, 3)
        restored = MetaModel.from_dict(payload)
        self.assertEqual(restored.bot_id, "b")


class HitlJournalTests(unittest.TestCase):
    def test_apply_reviews(self) -> None:
        samples = seed_samples()[:6]
        reviews = [
            HitlReview(index=0, decision="accept", reviewer="expert"),
            HitlReview(index=1, decision="correct", corrected_label=0.1, reviewer="expert"),
            HitlReview(index=2, decision="exclude", reviewer="expert"),
        ]
        updated, summary = apply_reviews(samples, reviews)
        self.assertEqual(summary["reviewed"], 3)
        self.assertEqual(summary["corrected"], 1)
        self.assertEqual(summary["excluded"], 1)
        self.assertEqual(summary["kept"], 5)
        self.assertEqual(updated[1].label, 0.1)
        self.assertEqual(updated[1].source, "hitl")

    def test_journal_append_and_load(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reviews.jsonl"
            append_review(path, HitlReview(index=0, decision="accept"))
            append_review(path, HitlReview(index=1, decision="correct", corrected_label=0.2))
            loaded = load_reviews(path)
        self.assertEqual(len(loaded), 2)
        self.assertEqual(loaded[1].corrected_label, 0.2)


class LegacyCleanupTests(unittest.TestCase):
    def test_individual_has_single_metamodel_init(self) -> None:
        text = (ROOT / "legacy" / "core" / "individual.py").read_text(encoding="utf-8")
        self.assertEqual(text.count("MetaModel("), 1)
        self.assertEqual(text.count("ConsciousnessDB()"), 1)


if __name__ == "__main__":
    unittest.main()
