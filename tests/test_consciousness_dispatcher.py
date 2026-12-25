# tests/test_consciousness_dispatcher.py
"""
[ru] Тесты диспетчера Сознания (ADR 0003, фаза 3): прогон шести блоков, контроль
Принципа (вето), перепланировка и интеграция в ``Mind.decide``.

Модуль чистый: без БД, сети и тяжёлых зависимостей.
[en] Consciousness dispatcher tests (ADR 0003, phase 3): the six-block pass,
Principle control (veto), replanning and the ``Mind.decide`` integration.
"""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.cognition.consciousness.dispatcher import (
    build_default_dispatcher,
    signals_from_perception,
    variant_to_action_kind,
)
from agi_evolution.cognition.consciousness.fallbacks import DryRunExecution
from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.values.action import Perception
from agi_evolution.domain.values.consciousness import ActionVariant
from agi_evolution.runtime.cognitive_cycle import Mind, MindConfig


class _FixedGeneration:
    """[ru] Заглушка блока 3: всегда возвращает заданные варианты."""
    """[en] Block-3 stub: always returns the given variants."""

    def __init__(self, variants):
        self._variants = list(variants)

    def generate(self, situation, assessment, count: int = 3):
        return list(self._variants)


class SignalHelpersTests(unittest.TestCase):
    def test_variant_to_action_kind(self) -> None:
        self.assertEqual(variant_to_action_kind(ActionVariant("v", ("отступить к укрытию",))), "retreat")
        self.assertEqual(variant_to_action_kind(ActionVariant("v", ("наблюдать",), "наблюдать ситуацию")), "explore")
        self.assertIsNone(variant_to_action_kind(ActionVariant("v", ("беседовать",), "беседовать")))

    def test_signals_from_perception(self) -> None:
        perception = Perception({"threat": 0.7, "health_ratio": 0.5, "context": {"task": "t"}, "word": "x"})
        signals = signals_from_perception(perception)
        ids = {s.id for s in signals}
        self.assertEqual(ids, {"threat", "health_ratio"})


class DispatcherPassTests(unittest.TestCase):
    def test_full_pass_has_all_blocks(self) -> None:
        dispatcher = build_default_dispatcher()
        perception_signals = signals_from_perception(
            Perception({"threat": 0.9, "food_detected": 0.2, "hunger": 0.6})
        )
        result = dispatcher.run("обеспечить выживание группы", perception_signals)
        self.assertEqual(len(result.relevance), 3)
        self.assertIsNotNone(result.assessment)
        self.assertTrue(result.variants)
        self.assertTrue(result.verdicts)
        self.assertIsNotNone(result.best_variant)
        self.assertIsNotNone(result.plan)
        self.assertEqual(result.authorized, True)
        self.assertEqual(len(result.step_results), len(result.plan.steps))
        self.assertIn("blocks", result.trace)
        self.assertLess(result.latency_ms, 50.0)

    def test_high_threat_generates_retreat_option(self) -> None:
        dispatcher = build_default_dispatcher()
        signals = signals_from_perception(Perception({"threat": 1.0, "predator_vision": 1.0}))
        result = dispatcher.run("спасаться от хищника", signals)
        self.assertTrue(any("отступ" in v.description for v in result.variants))

    def test_replan_flag_from_execution(self) -> None:
        dispatcher = build_default_dispatcher(
            execution=DryRunExecution(handler=lambda step: (True, True))
        )
        result = dispatcher.run("идти к цели", [])
        self.assertTrue(result.replan)


class PrincipleVetoTests(unittest.TestCase):
    def test_only_harmful_variant_is_not_authorized(self) -> None:
        dispatcher = build_default_dispatcher(
            generation=_FixedGeneration([ActionVariant("bad", ("убить врага",), "убить врага")])
        )
        result = dispatcher.run("защитить группу", [])
        self.assertFalse(result.authorized)
        self.assertEqual(result.best_variant.id, "bad")
        self.assertFalse(result.verdicts[0].allowed)

    def test_allowed_variant_wins_over_harmful(self) -> None:
        dispatcher = build_default_dispatcher(
            generation=_FixedGeneration([
                ActionVariant("bad", ("убить врага",), "убить врага"),
                ActionVariant("good", ("помочь раненому",), "помочь раненому"),
            ])
        )
        result = dispatcher.run("помочь группе", [])
        self.assertTrue(result.authorized)
        self.assertEqual(result.best_variant.id, "good")
        self.assertEqual(result.verdicts[0].variant_id, "good")


class MindIntegrationTests(unittest.TestCase):
    def _perception(self) -> Perception:
        return Perception({
            "health_ratio": 1.0,
            "hunger": 0.3,
            "novelty": 0.5,
            "context": {"task": "исследовать окружение"},
        })

    def test_dispatcher_off_by_default(self) -> None:
        mind = Mind(BotGenome.default())
        decision = mind.decide(self._perception())
        self.assertIsNotNone(decision)
        self.assertIsNone(mind.last_deliberation)

    def test_dispatcher_enabled_runs_and_proposes(self) -> None:
        mind = Mind(BotGenome.default(), config=MindConfig(dispatcher_enabled=True))
        decision = mind.decide(self._perception())
        self.assertIsNotNone(decision)
        self.assertIsNotNone(mind.last_deliberation)
        self.assertIn("blocks", mind.last_deliberation.trace)
        # Предложение плана диспетчера добавлено и прошло фильтр сознания.
        self.assertTrue(
            any(getattr(p, "rule_id", None) == "consciousness:plan" for p in mind.last_proposals)
        )


if __name__ == "__main__":
    unittest.main()
