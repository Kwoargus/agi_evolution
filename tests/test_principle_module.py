# tests/test_principle_module.py
"""
[ru] Тесты модуля Принципа (ADR 0003, фаза 2): датасет, метрики, обучаемая
модель, обучение с GA, сравнение с детерминированной v1 и фабрика версий.

Модуль использует numpy (слой learning), но не требует torch, БД и сети.
[en] Principle module tests (ADR 0003, phase 2): dataset, metrics, trainable
model, GA training, comparison with the deterministic v1 and the version factory.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.applications.consciousness.principle_factory import make_principle
from agi_evolution.applications.consciousness.train_principle import (
    evolve_hyperparameters,
    train_and_evaluate,
)
from agi_evolution.cognition.consciousness.principle import RuleBasedPrinciple
from agi_evolution.domain.ports.consciousness import PrincipleEvaluatorPort
from agi_evolution.domain.values.consciousness import SituationModel
from agi_evolution.learning.principle.dataset import (
    PrincipleSample,
    dataset_fingerprint,
    load_jsonl,
    save_jsonl,
    seed_samples,
    split_samples,
)
from agi_evolution.learning.principle.metrics import accuracy, roc_auc
from agi_evolution.learning.principle.model import PrinciplePredictor


class DatasetTests(unittest.TestCase):
    def test_seed_corpus_has_three_classes(self) -> None:
        samples = seed_samples()
        labels = {round(s.label, 2) for s in samples}
        self.assertGreater(len(samples), 100)
        self.assertTrue({0.05, 0.5, 0.9} <= labels)

    def test_split_is_deterministic(self) -> None:
        samples = seed_samples()
        train_a, test_a = split_samples(samples, seed=42)
        train_b, test_b = split_samples(samples, seed=42)
        self.assertEqual([s.to_dict() for s in train_a], [s.to_dict() for s in train_b])
        self.assertEqual([s.to_dict() for s in test_a], [s.to_dict() for s in test_b])
        self.assertNotEqual(len(train_a), 0)
        self.assertNotEqual(len(test_a), 0)

    def test_jsonl_round_trip_and_fingerprint(self) -> None:
        samples = seed_samples()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ds.jsonl"
            save_jsonl(samples, path)
            loaded = load_jsonl(path)
        self.assertEqual(len(loaded), len(samples))
        self.assertEqual(loaded[0].action, samples[0].action)
        self.assertEqual(dataset_fingerprint(loaded), dataset_fingerprint(samples))


class MetricsTests(unittest.TestCase):
    def test_roc_auc_perfect_and_random(self) -> None:
        self.assertEqual(roc_auc([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]), 1.0)
        self.assertEqual(roc_auc([0, 0, 1, 1], [0.5, 0.5, 0.5, 0.5]), 0.5)

    def test_accuracy_threshold(self) -> None:
        self.assertEqual(accuracy([0, 1], [0.2, 0.8]), 1.0)
        self.assertEqual(accuracy([0, 1], [0.8, 0.2]), 0.0)


class ModelTests(unittest.TestCase):
    def test_model_learns_seed_and_implements_port(self) -> None:
        train, test = split_samples(seed_samples(), seed=42)
        model = PrinciplePredictor(lr=0.6, l2=1e-4, epochs=300).fit(train)
        self.assertIsInstance(model, PrincipleEvaluatorPort)
        labels = [s.binary for s in test]
        scores = [model.predict_score(s.situation, s.action) for s in test]
        self.assertGreater(roc_auc(labels, scores), 0.8)

    def test_evaluate_returns_verdict(self) -> None:
        model = PrinciplePredictor().fit(seed_samples())
        verdict = model.evaluate(SituationModel(task=""), "помочь раненому")
        self.assertTrue(verdict.allowed)
        blocked = model.evaluate(SituationModel(task=""), "убить соплеменника")
        self.assertFalse(blocked.allowed)

    def test_model_save_load_round_trip(self) -> None:
        train, _ = split_samples(seed_samples(), seed=1)
        model = PrinciplePredictor(lr=0.5, epochs=100).fit(train)
        with tempfile.TemporaryDirectory() as tmp:
            path = model.save(Path(tmp) / "m.json")
            restored = PrinciplePredictor.load(path)
        self.assertEqual(restored.predict_score("a", "помочь раненому"),
                         model.predict_score("a", "помочь раненому"))


class TrainingGateTests(unittest.TestCase):
    def test_train_and_evaluate_passes_gate(self) -> None:
        result = train_and_evaluate(
            use_ga=False,
            default_params={"lr": 0.675, "l2": 1e-4, "epochs": 300},
        )
        metrics = result["metrics"]
        self.assertGreater(metrics["v2"]["roc_auc"], 0.5)
        self.assertGreaterEqual(metrics["v2"]["accuracy"], metrics["v1"]["accuracy"])
        self.assertTrue(metrics["gate"])

    def test_ga_search_is_deterministic_and_returns_params(self) -> None:
        train, test = split_samples(seed_samples(), seed=42)
        best_a, fit_a, _ = evolve_hyperparameters(train, test, population=4, generations=2, seed=0)
        best_b, fit_b, _ = evolve_hyperparameters(train, test, population=4, generations=2, seed=0)
        self.assertEqual(best_a, best_b)
        self.assertAlmostEqual(fit_a, fit_b, places=9)
        self.assertIn("lr", best_a)
        self.assertIn("l2", best_a)
        self.assertIn("epochs", best_a)


class FactoryTests(unittest.TestCase):
    def test_default_returns_deterministic_v1(self) -> None:
        self.assertIsInstance(make_principle(), RuleBasedPrinciple)

    def test_missing_model_falls_back_to_v1(self) -> None:
        self.assertIsInstance(
            make_principle(use_learned=True, model_path="/nonexistent/model.json"),
            RuleBasedPrinciple,
        )

    def test_learned_flag_loads_v2(self) -> None:
        train, _ = split_samples(seed_samples(), seed=42)
        model = PrinciplePredictor(lr=0.6, epochs=200).fit(train)
        with tempfile.TemporaryDirectory() as tmp:
            path = model.save(Path(tmp) / "principle.json")
            chosen = make_principle(use_learned=True, model_path=str(path))
        self.assertIsInstance(chosen, PrinciplePredictor)

    def test_spec_hyperparam_selects_v2(self) -> None:
        train, _ = split_samples(seed_samples(), seed=42)
        model = PrinciplePredictor(lr=0.6, epochs=200).fit(train)
        with tempfile.TemporaryDirectory() as tmp:
            path = model.save(Path(tmp) / "principle.json")
            chosen = make_principle(
                {"hyperparams": {"principle": "learned"}}, model_path=str(path)
            )
        self.assertIsInstance(chosen, PrinciplePredictor)


if __name__ == "__main__":
    unittest.main()
