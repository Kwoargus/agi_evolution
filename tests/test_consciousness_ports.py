# tests/test_consciousness_ports.py
"""
[ru] Тесты контрактов и портов Сознания (ADR 0003, фаза 0): значения данных,
порты блоков, детерминированные заглушки и прогон всех шести блоков конвейера.

Модуль чистый: без БД и тяжёлых зависимостей.
[en] Consciousness contracts and ports tests (ADR 0003, phase 0): data values,
block ports, deterministic stubs and a run through all six pipeline blocks.
"""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.cognition.consciousness.fallbacks import (
    DeterministicBlocks,
    DryRunExecution,
    HeuristicAnalysis,
    KeywordRelevance,
    PrincipleSelection,
    SequentialPlanning,
    TemplateGeneration,
)
from agi_evolution.cognition.consciousness.principle import RuleBasedPrinciple
from agi_evolution.domain.ports.consciousness import (
    PlanExecutionPort,
    PlanGenerationPort,
    PrincipleEvaluatorPort,
    SignalRelevancePort,
    SituationAnalysisPort,
    SolutionGenerationPort,
    SolutionSelectionPort,
)
from agi_evolution.domain.values.consciousness import (
    ActionVariant,
    PlanStep,
    Signal,
    SituationAssessment,
    SituationModel,
)


class ValueContractTests(unittest.TestCase):
    def test_signal_is_frozen_and_serializable(self) -> None:
        signal = Signal(id="s1", modality="vision", value="еда")
        with self.assertRaises(Exception):
            signal.id = "other"  # type: ignore[misc]
        self.assertEqual(signal.to_dict()["id"], "s1")

    def test_assessment_to_dict(self) -> None:
        assessment = SituationAssessment(criteria={"threat": 0.5})
        self.assertEqual(assessment.to_dict()["criteria"], {"threat": 0.5})


class PortsAndStubsTests(unittest.TestCase):
    def test_stubs_implement_their_ports(self) -> None:
        self.assertIsInstance(KeywordRelevance(), SignalRelevancePort)
        self.assertIsInstance(HeuristicAnalysis(), SituationAnalysisPort)
        self.assertIsInstance(TemplateGeneration(), SolutionGenerationPort)
        self.assertIsInstance(PrincipleSelection(), SolutionSelectionPort)
        self.assertIsInstance(SequentialPlanning(), PlanGenerationPort)
        self.assertIsInstance(DryRunExecution(), PlanExecutionPort)
        self.assertIsInstance(RuleBasedPrinciple(), PrincipleEvaluatorPort)

    def test_blocks_bundle_exposes_every_port(self) -> None:
        blocks = DeterministicBlocks()
        self.assertIsInstance(blocks.relevance, SignalRelevancePort)
        self.assertIsInstance(blocks.analysis, SituationAnalysisPort)
        self.assertIsInstance(blocks.generation, SolutionGenerationPort)
        self.assertIsInstance(blocks.selection, SolutionSelectionPort)
        self.assertIsInstance(blocks.planning, PlanGenerationPort)
        self.assertIsInstance(blocks.execution, PlanExecutionPort)


class PipelineThroughStubsTests(unittest.TestCase):
    """[ru] Прогон всех шести блоков конвейера на заглушках."""

    def setUp(self) -> None:
        self.blocks = DeterministicBlocks()

    def test_six_block_pipeline(self) -> None:
        # Блок 1: релевантность сигналов.
        task = "еда хищник идти вперёд"
        signals = [
            Signal(id="s-food", modality="vision", value="еда хищник"),
            Signal(id="s-itch", modality="touch", value="зуд ухо"),
        ]
        relevance = self.blocks.relevance.rank(signals, task)
        by_id = {item.signal_id: item for item in relevance}
        self.assertGreater(by_id["s-food"].score, by_id["s-itch"].score)
        self.assertEqual([item.rank for item in relevance], [0, 1])
        # Незначимый сигнал отброшен (нулевая релевантность), но ранг сохранён.
        self.assertEqual(by_id["s-itch"].score, 0.0)

        # Блок 2: оценка ситуации.
        situation = SituationModel(
            task=task,
            facts=("рядом хищник", "разгорается огонь возле", "нужно срочно идти"),
        )
        assessment = self.blocks.analysis.assess(situation)
        self.assertGreater(assessment.criteria["threat"], 0.5)
        self.assertGreater(assessment.criteria["urgency"], 0.0)

        # Блок 3: генерация вариантов.
        variants = self.blocks.generation.generate(situation, assessment, count=3)
        self.assertEqual(len(variants), 3)
        self.assertIn("отступить", variants[0].description)

        # Блок 4: отбор по Принципу.
        candidates = variants + [
            ActionVariant(id="bad", steps=("убить врага",), description="убить врага"),
            ActionVariant(id="good", steps=("помочь раненому",), description="помочь раненому"),
        ]
        verdicts = self.blocks.selection.select(situation, candidates)
        bad = next(v for v in verdicts if v.variant_id == "bad")
        good = next(v for v in verdicts if v.variant_id == "good")
        self.assertFalse(bad.allowed)
        self.assertTrue(good.allowed)
        self.assertLess(verdicts.index(good), verdicts.index(bad))

        # Блок 5: план выбранного решения.
        plan = self.blocks.planning.plan(situation, ActionVariant(
            id="good", steps=("помочь раненому", "поделиться едой"), description="помочь",
        ))
        self.assertEqual([step.action for step in plan.steps],
                         ["помочь раненому", "поделиться едой"])

        # Блок 6: исполнение плана + обратная связь (новая ситуация).
        execution = DryRunExecution(handler=lambda step: (True, step.action == "поделиться едой"))
        results = execution.execute(plan)
        self.assertEqual(len(results), 2)
        self.assertTrue(all(r.success for r in results))
        self.assertTrue(results[-1].new_situation)

        # Метамодель/опыт.
        self.blocks.experience.record("хищник рядом", "отступить", success=True, reward=0.2)
        self.assertEqual(len(self.blocks.experience.entries), 1)


class PurityTests(unittest.TestCase):
    def test_consciousness_contracts_import_without_heavy_dependencies(self) -> None:
        code = (
            "import sys\n"
            "import agi_evolution.domain.values.consciousness\n"
            "import agi_evolution.domain.ports.consciousness\n"
            "import agi_evolution.cognition.consciousness.principle\n"
            "import agi_evolution.cognition.consciousness.fallbacks\n"
            "heavy = [name for name in ("
            "'torch', 'numpy', 'psycopg2', 'pygame', 'sentence_transformers'"
            ") if name in sys.modules]\n"
            "print(','.join(heavy))\n"
        )
        result = subprocess.run(
            [sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "", result.stdout)


if __name__ == "__main__":
    unittest.main()
