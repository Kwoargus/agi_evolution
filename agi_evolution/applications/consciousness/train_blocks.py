# agi_evolution/applications/consciousness/train_blocks.py
"""
[ru] Обучение нейроблоков сознания (ADR 0003, фаза 4) и сравнение с заглушками.

Для блоков 1 (релевантность), 2 (анализ), 3 (генерация) и 5 (план): обучение на
seed-датасете, оценка на held-out, сравнение с детерминированной заглушкой,
сохранение моделей и метрик. Гейт: каждый обученный блок не хуже заглушки.
Блок 4 (Принцип) обучается отдельно (см. train_principle.py).

[en] Train the consciousness neural blocks (ADR 0003, phase 4) and compare with
the deterministic stubs: relevance, analysis, generation and planning. Metrics on
a held-out split; a learned block must be no worse than its stub.

Usage:
    python3 -m agi_evolution.applications.consciousness.train_blocks
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from agi_evolution.cognition.consciousness.fallbacks import (
    HeuristicAnalysis,
    KeywordRelevance,
    SequentialPlanning,
    TemplateGeneration,
)
from agi_evolution.domain.values.consciousness import (
    ActionVariant,
    Signal,
    SituationAssessment,
    SituationModel,
)
from agi_evolution.learning.consciousness import (
    DATASET_VERSION,
    DualEncoderRelevance,
    RankedTemplateGeneration,
    RegressionAnalysis,
    SequencedPlanGeneration,
    make_analysis_dataset,
    make_generation_dataset,
    make_planning_dataset,
    make_relevance_dataset,
    split_dataset,
)
from agi_evolution.learning.consciousness.datasets import GENERATION_TEMPLATES, KIND_STEPS, generation_preferred
from agi_evolution.learning.principle.metrics import roc_auc

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DIR = ROOT / "data" / "consciousness"

CRITERIA_KEYS = ("importance", "threat", "urgency", "opportunity")


def _kind_of(description: str) -> Optional[str]:
    for template, kind in GENERATION_TEMPLATES:
        if template in description:
            return kind
    return None


def evaluate_relevance(train, test) -> Dict[str, Any]:
    model = DualEncoderRelevance().fit(train)
    fallback = KeywordRelevance()
    labels = [e.label for e in test]
    learned = [model.rank([Signal(id="s", modality="", value=e.signal)], e.task)[0].score for e in test]
    base = [fallback.rank([Signal(id="s", modality="", value=e.signal)], e.task)[0].score for e in test]
    auc_l, auc_f = roc_auc(labels, learned), roc_auc(labels, base)
    return {"learned_auc": round(auc_l, 6), "fallback_auc": round(auc_f, 6),
            "gate": auc_l >= auc_f - 0.02, "model": model}


def evaluate_analysis(train, test) -> Dict[str, Any]:
    model = RegressionAnalysis().fit(train)
    fallback = HeuristicAnalysis()

    def mae(predict) -> float:
        total = 0.0
        for example in test:
            target = [example.importance, example.threat, example.urgency, example.opportunity]
            got = [predict(SituationModel(task="", facts=example.facts)).criteria[k] for k in CRITERIA_KEYS]
            total += sum(abs(a - b) for a, b in zip(got, target))
        return total / (len(test) * len(CRITERIA_KEYS))

    mae_l, mae_f = mae(model.assess), mae(fallback.assess)
    return {"learned_mae": round(mae_l, 6), "fallback_mae": round(mae_f, 6),
            "gate": mae_l <= mae_f + 0.02, "model": model}


def evaluate_generation(train, test) -> Dict[str, Any]:
    model = RankedTemplateGeneration().fit(train)
    fallback = TemplateGeneration()
    unique: Dict[Any, Any] = {}
    for example in test:
        unique.setdefault(tuple(sorted(example.criteria.items())), example)

    def top1(predict) -> float:
        correct = 0
        for example in unique.values():
            variant = predict(example.criteria)[0]
            kind = _kind_of(variant.steps[0] if variant.steps else variant.description)
            correct += kind == generation_preferred(example.criteria)
        return correct / float(len(unique))

    def learned(criteria):
        return model.generate(SituationModel(task=""), SituationAssessment(criteria=criteria), count=1)

    def base(criteria):
        return fallback.generate(SituationModel(task=""), SituationAssessment(criteria=criteria), count=1)

    top_l, top_f = top1(learned), top1(base)
    return {"learned_top1": round(top_l, 6), "fallback_top1": round(top_f, 6),
            "gate": top_l >= top_f - 1e-9, "model": model}


def evaluate_planning(train, test) -> Dict[str, Any]:
    model = SequencedPlanGeneration().fit(train)
    fallback = SequentialPlanning()

    def steps(planner, example) -> tuple:
        variant = ActionVariant(id="v", steps=(), description=example.description)
        plan = planner.plan(SituationModel(task=""), variant)
        return tuple(step.action for step in plan.steps)

    learned = sum(1 for e in test if steps(model, e) == KIND_STEPS[e.kind]) / float(len(test))
    base = sum(1 for e in test if steps(fallback, e) == KIND_STEPS[e.kind]) / float(len(test))
    return {"learned_acc": round(learned, 6), "fallback_acc": round(base, 6),
            "gate": learned >= base, "model": model}


def train_and_evaluate(*, test_size: float = 0.3, seed: int = 42) -> Dict[str, Any]:
    rel_train, rel_test = split_dataset(make_relevance_dataset(seed=1), test_size=test_size, seed=seed)
    ana_train, ana_test = split_dataset(make_analysis_dataset(seed=1), test_size=test_size, seed=seed)
    gen_train, gen_test = split_dataset(make_generation_dataset(seed=1), test_size=test_size, seed=seed)
    plan_train, plan_test = split_dataset(make_planning_dataset(seed=1), test_size=test_size, seed=seed)

    relevance = evaluate_relevance(rel_train, rel_test)
    analysis = evaluate_analysis(ana_train, ana_test)
    generation = evaluate_generation(gen_train, gen_test)
    planning = evaluate_planning(plan_train, plan_test)

    models = {name: section.pop("model") for name, section in (
        ("relevance", relevance), ("analysis", analysis),
        ("generation", generation), ("planning", planning),
    )}
    metrics = {
        "dataset_version": DATASET_VERSION,
        "relevance": relevance,
        "analysis": analysis,
        "generation": generation,
        "planning": planning,
        "gate": all(section["gate"] for section in (relevance, analysis, generation, planning)),
    }
    return {"models": models, "metrics": metrics}


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", default=str(DEFAULT_DIR))
    parser.add_argument("--test-size", type=float, default=0.3)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)

    result = train_and_evaluate(test_size=args.test_size, seed=args.seed)
    models = result["models"]
    metrics = result["metrics"]

    out_dir = Path(args.dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, model in models.items():
        model.save(out_dir / f"{name}.json")
    (out_dir / "blocks_metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    print(f"Артефакты: {out_dir}")
    return 0 if metrics["gate"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
