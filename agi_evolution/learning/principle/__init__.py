# agi_evolution/learning/principle/__init__.py
"""
[ru] Обучаемый модуль Принципа (ADR 0003, фаза 2): Embedder + Regression.

Оценка соответствия действия Принципу «всё, что способствует сохранению и
развитию жизни, — добро; всё, что вредит жизни, — зло». Слой learning может
использовать numpy/torch; домен и cognition остаются чистыми.
[en] Trainable Principle module (ADR 0003, phase 2): Embedder + Regression.
Assesses compliance of an action with the Principle. The learning layer may use
numpy/torch; domain and cognition stay pure.
"""

from agi_evolution.learning.principle.dataset import (
    DATASET_VERSION,
    PrincipleSample,
    dataset_fingerprint,
    load_jsonl,
    save_jsonl,
    seed_samples,
    split_samples,
)
from agi_evolution.learning.principle.metrics import accuracy, roc_auc
from agi_evolution.learning.principle.model import PrinciplePredictor

__all__ = [
    "DATASET_VERSION",
    "PrincipleSample",
    "dataset_fingerprint",
    "load_jsonl",
    "save_jsonl",
    "seed_samples",
    "split_samples",
    "accuracy",
    "roc_auc",
    "PrinciplePredictor",
]
