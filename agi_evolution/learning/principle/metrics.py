# agi_evolution/learning/principle/metrics.py
"""
[ru] Метрики качества модуля Принципа: ROC-AUC и точность (чистый python).
[en] Quality metrics of the Principle module: ROC-AUC and accuracy (pure python).
"""

from __future__ import annotations

from typing import Sequence

__all__ = ["roc_auc", "accuracy"]


def roc_auc(labels: Sequence[int], scores: Sequence[float]) -> float:
    """[ru] ROC-AUC методом рангов (статистика Манна—Уитни)."""
    pairs = list(zip(labels, scores))
    positives = sum(1 for label, _ in pairs if label == 1)
    negatives = len(pairs) - positives
    if positives == 0 or negatives == 0:
        return 0.5
    ordered = sorted(pairs, key=lambda pair: pair[1])
    ranks: dict[int, float] = {}
    index = 0
    while index < len(ordered):
        end = index
        while end + 1 < len(ordered) and ordered[end + 1][1] == ordered[index][1]:
            end += 1
        average_rank = (index + end) / 2.0 + 1.0
        for position in range(index, end + 1):
            ranks[position] = average_rank
        index = end + 1
    positive_rank_sum = sum(
        ranks[position] for position, (label, _) in enumerate(ordered) if label == 1
    )
    auc = (positive_rank_sum - positives * (positives + 1) / 2.0) / (positives * negatives)
    return float(auc)


def accuracy(labels: Sequence[int], scores: Sequence[float], *, threshold: float = 0.5) -> float:
    if not labels:
        return 0.0
    correct = sum(
        1 for label, score in zip(labels, scores) if (1 if score >= threshold else 0) == label
    )
    return correct / float(len(labels))
