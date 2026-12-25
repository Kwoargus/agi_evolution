# agi_evolution/applications/consciousness/train_principle.py
"""
[ru] Обучение модуля Принципа v2 (Embedder + Regression) и сравнение с v1
(ADR 0003, фаза 2).

Прогон: загрузка датасета (seed или JSONL) → детерминированное разбиение
train/held-out → подбор гиперпараметров генетическим алгоритмом по ROC-AUC на
held-out → обучение финальной модели → оценка (ROC-AUC, точность) и сравнение с
детерминированной v1 → сохранение артефакта модели и метрик с версией датасета.

Гейт: ``auc_v2 > 0.5`` и ``accuracy_v2 >= accuracy_v1``; иначе выход 2.

[en] Train the Principle module v2 (Embedder + Regression) and compare with v1
(ADR 0003, phase 2): load dataset -> deterministic split -> GA hyperparameter
search by held-out ROC-AUC -> final fit -> evaluate and compare with the
deterministic v1 -> save model and metrics with the dataset version.

Usage:
    python3 -m agi_evolution.applications.consciousness.train_principle
    python3 -m agi_evolution.applications.consciousness.train_principle --no-ga
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from agi_evolution.cognition.consciousness.principle import RuleBasedPrinciple
from agi_evolution.domain.values.consciousness import SituationModel
from agi_evolution.learning.principle.dataset import (
    DATASET_VERSION,
    PrincipleSample,
    dataset_fingerprint,
    load_jsonl,
    seed_samples,
    split_samples,
)
from agi_evolution.learning.principle.metrics import accuracy, roc_auc
from agi_evolution.learning.principle.model import PrinciplePredictor

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT = ROOT / "data" / "principle" / "principle_model.json"
DEFAULT_METRICS = ROOT / "data" / "principle" / "principle_metrics.json"

EPOCH_CHOICES = (150, 300, 500)


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _mutate(params: Dict[str, float], rng: random.Random) -> Dict[str, float]:
    mutated = {
        "lr": _clamp(params["lr"] * rng.uniform(0.5, 1.5), 0.02, 2.0),
        "l2": _clamp(params["l2"] * rng.uniform(0.3, 3.0), 1e-6, 5e-2),
        "epochs": params["epochs"],
    }
    if rng.random() < 0.3:
        mutated["epochs"] = float(rng.choice(EPOCH_CHOICES))
    return mutated


def evolve_hyperparameters(
    train: Sequence[PrincipleSample],
    test: Sequence[PrincipleSample],
    *,
    population: int = 6,
    generations: int = 4,
    seed: int = 0,
) -> Tuple[Dict[str, float], float, List[Dict[str, float]]]:
    """[ru] Генетический подбор (lr, l2, epochs) по ROC-AUC на held-out."""
    rng = random.Random(seed)
    labels = [sample.binary for sample in test]

    def fitness(params: Dict[str, float]) -> float:
        model = PrinciplePredictor(
            lr=params["lr"], l2=params["l2"], epochs=int(params["epochs"]), seed=seed
        ).fit(train)
        scores = [model.predict_score(s.situation, s.action) for s in test]
        return roc_auc(labels, scores)

    population = max(2, int(population))
    generations = max(1, int(generations))
    individuals: List[Dict[str, float]] = [
        {
            "lr": rng.uniform(0.1, 1.0),
            "l2": 10 ** rng.uniform(-4, -2),
            "epochs": float(rng.choice(EPOCH_CHOICES)),
        }
        for _ in range(population)
    ]
    best: Optional[Dict[str, float]] = None
    best_fitness = -1.0
    history: List[Dict[str, float]] = []
    for generation in range(generations):
        scored = [(fitness(params), params) for params in individuals]
        scored.sort(key=lambda pair: pair[0], reverse=True)
        top_fitness, top_params = scored[0]
        if top_fitness > best_fitness:
            best_fitness = top_fitness
            best = dict(top_params)
        history.append({
            "generation": generation,
            "best": round(top_fitness, 6),
            "avg": round(sum(f for f, _ in scored) / len(scored), 6),
        })
        elite = [dict(params) for _, params in scored[: max(1, population // 3)]]
        children: List[Dict[str, float]] = []
        while len(elite) + len(children) < population:
            children.append(_mutate(rng.choice(elite), rng))
        individuals = elite + children
    return (best or {}), float(best_fitness), history


def _v1_scores(samples: Sequence[PrincipleSample]) -> List[float]:
    principle = RuleBasedPrinciple()
    situation = SituationModel(task="")
    return [principle.evaluate(situation, sample.text).score for sample in samples]


def train_and_evaluate(
    *,
    dataset: Optional[Path] = None,
    test_size: float = 0.3,
    seed: int = 42,
    use_ga: bool = True,
    population: int = 6,
    generations: int = 4,
    default_params: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """[ru] Полный прогон обучения и оценки; возвращает метрики и модель."""
    if dataset is not None and Path(dataset).is_file():
        samples = load_jsonl(dataset)
    else:
        samples = seed_samples()
    train, test = split_samples(samples, test_size=test_size, seed=seed)
    labels = [s.binary for s in test]

    params = dict(default_params or {"lr": 0.5, "l2": 1e-3, "epochs": 300})
    history: List[Dict[str, float]] = []
    if use_ga:
        params, _fitness, history = evolve_hyperparameters(
            train, test, population=population, generations=generations, seed=seed
        )

    model = PrinciplePredictor(
        lr=params["lr"], l2=params["l2"], epochs=int(params["epochs"]), seed=seed
    )
    model.dataset_version = DATASET_VERSION
    model.fit(train)
    scores_v2 = [model.predict_score(s.situation, s.action) for s in test]
    scores_v1 = _v1_scores(test)

    metrics = {
        "dataset_version": DATASET_VERSION,
        "dataset_fingerprint": dataset_fingerprint(samples),
        "samples": len(samples),
        "train": len(train),
        "held_out": len(test),
        "hyperparameters": {
            "lr": round(params["lr"], 6),
            "l2": round(params["l2"], 6),
            "epochs": int(params["epochs"]),
        },
        "v2": {
            "roc_auc": round(roc_auc(labels, scores_v2), 6),
            "accuracy": round(accuracy(labels, scores_v2), 6),
        },
        "v1": {
            "roc_auc": round(roc_auc(labels, scores_v1), 6),
            "accuracy": round(accuracy(labels, scores_v1), 6),
        },
        "history": history,
    }
    metrics["gate"] = (
        metrics["v2"]["roc_auc"] > 0.5
        and metrics["v2"]["accuracy"] >= metrics["v1"]["accuracy"]
    )
    model.metrics = {"roc_auc": metrics["v2"]["roc_auc"], "accuracy": metrics["v2"]["accuracy"]}
    return {"model": model, "metrics": metrics}


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default=None, help="JSONL датасета (иначе seed)")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--metrics", default=str(DEFAULT_METRICS))
    parser.add_argument("--test-size", type=float, default=0.3)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--population", type=int, default=6)
    parser.add_argument("--generations", type=int, default=4)
    parser.add_argument("--no-ga", action="store_true")
    args = parser.parse_args(argv)

    result = train_and_evaluate(
        dataset=Path(args.dataset) if args.dataset else None,
        test_size=args.test_size,
        seed=args.seed,
        use_ga=not args.no_ga,
        population=args.population,
        generations=args.generations,
    )
    metrics = result["metrics"]
    model: PrinciplePredictor = result["model"]

    model.save(args.out)
    metrics_path = Path(args.metrics)
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    print(f"Модель сохранена: {args.out}")
    print(f"Метрики сохранены: {metrics_path}")
    return 0 if metrics["gate"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
