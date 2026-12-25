# tests/test_consciousness_blocks.py
"""
[ru] Тесты нейроблоков сознания (ADR 0003, фаза 4): датасеты, обучение каждого
блока, превосходство над заглушкой, порты, сериализация, ленивый numpy и сборка
диспетчера с обученными блоками.

[en] Consciousness neural-block tests (ADR 0003, phase 4): datasets, per-block
training, beating the stub, ports, serialization, lazy numpy and dispatcher
assembly with trained blocks.
"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.applications.consciousness.blocks_factory import build_dispatcher
from agi_evolution.applications.consciousness.train_blocks import train_and_evaluate
from agi_evolution.cognition.consciousness.fallbacks import (
    HeuristicAnalysis,
    KeywordRelevance,
    SequentialPlanning,
    TemplateGeneration,
)
from agi_evolution.domain.ports.consciousness import (
    PlanGenerationPort,
    SignalRelevancePort,
    SituationAnalysisPort,
    SolutionGenerationPort,
)
from agi_evolution.learning.consciousness import (
    DualEncoderRelevance,
    RankedTemplateGeneration,
    RegressionAnalysis,
    SequencedPlanGeneration,
)


class BlockTrainingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.result = train_and_evaluate()

    def test_gate_passes_for_all_blocks(self) -> None:
        metrics = self.result["metrics"]
        self.assertTrue(metrics["gate"])
        for name in ("relevance", "analysis", "generation", "planning"):
            self.assertTrue(metrics[name]["gate"], msg=name)

    def test_learned_not_worse_than_fallback(self) -> None:
        metrics = self.result["metrics"]
        self.assertGreaterEqual(metrics["relevance"]["learned_auc"], metrics["relevance"]["fallback_auc"] - 0.02)
        self.assertLessEqual(metrics["analysis"]["learned_mae"], metrics["analysis"]["fallback_mae"] + 0.02)
        self.assertGreaterEqual(metrics["generation"]["learned_top1"], metrics["generation"]["fallback_top1"])
        self.assertGreaterEqual(metrics["planning"]["learned_acc"], metrics["planning"]["fallback_acc"])

    def test_models_implement_ports(self) -> None:
        models = self.result["models"]
        self.assertIsInstance(models["relevance"], SignalRelevancePort)
        self.assertIsInstance(models["analysis"], SituationAnalysisPort)
        self.assertIsInstance(models["generation"], SolutionGenerationPort)
        self.assertIsInstance(models["planning"], PlanGenerationPort)

    def test_models_save_load_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for name, model in self.result["models"].items():
                path = model.save(Path(tmp) / f"{name}.json")
                restored = type(model).load(path)
                self.assertEqual(restored.to_dict(), model.to_dict(), msg=name)


class FactoryTests(unittest.TestCase):
    def test_fallback_dispatcher_uses_stubs(self) -> None:
        dispatcher = build_dispatcher(use_learned=False)
        self.assertIsInstance(dispatcher.relevance, KeywordRelevance)
        self.assertIsInstance(dispatcher.analysis, HeuristicAnalysis)
        self.assertIsInstance(dispatcher.generation, TemplateGeneration)
        self.assertIsInstance(dispatcher.planning, SequentialPlanning)

    def test_learned_dispatcher_uses_trained_blocks(self) -> None:
        models = train_and_evaluate()["models"]
        with tempfile.TemporaryDirectory() as tmp:
            for name, model in models.items():
                model.save(Path(tmp) / f"{name}.json")
            dispatcher = build_dispatcher(use_learned=True, model_dir=tmp)
        self.assertIsInstance(dispatcher.relevance, DualEncoderRelevance)
        self.assertIsInstance(dispatcher.analysis, RegressionAnalysis)
        self.assertIsInstance(dispatcher.generation, RankedTemplateGeneration)
        self.assertIsInstance(dispatcher.planning, SequencedPlanGeneration)
        result = dispatcher.run("исследовать окружение", [])
        self.assertIsNotNone(result.best_variant)
        self.assertIsNotNone(result.plan)


class PurityTests(unittest.TestCase):
    def test_learning_consciousness_imports_without_numpy(self) -> None:
        code = (
            "import sys\n"
            "import agi_evolution.learning.consciousness\n"
            "print('numpy' in sys.modules)\n"
        )
        result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "False")


if __name__ == "__main__":
    unittest.main()
