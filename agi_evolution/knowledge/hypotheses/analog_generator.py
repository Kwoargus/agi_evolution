# agi_evolution/knowledge/hypotheses/analog_generator.py
"""
[ru] Абстракция GAN-генератора/матчера кандидатов-аналогов.

Движок гипотез не зависит от torch: он принимает объект с методом
``evaluate(task_embedding, candidate_embedding, ...)``. Детерминированный
fallback ``CosineAnalogGenerator`` оценивает кандидата косинусом между
эмбеддингом уточнённой задачи и эмбеддингом конкатенации кандидата. Тяжёлый
torch-адаптер размещается в слое ``learning/generative``.

Модуль зависит только от domain и стандартной библиотеки.
[en] GAN generator/matcher abstraction for analog candidates.

The hypothesis engine accepts any object exposing ``evaluate(...)``.
``CosineAnalogGenerator`` is the deterministic stdlib fallback. The optional
torch adapter lives in ``learning/generative``.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Protocol, Sequence, runtime_checkable

from agi_evolution.domain.entities.knowledge_graph import cosine_similarity
from agi_evolution.knowledge.hypotheses.candidate import (
    TASK_RELEVANCE_THRESHOLD,
)


@runtime_checkable
class AnalogGenerator(Protocol):
    """
    [ru] Протокол GAN-генератора/матчера аналогов.
    [en] Protocol for an analog GAN generator/matcher.
    """

    def evaluate(
        self,
        task_embedding: Sequence[float],
        candidate_embedding: Sequence[float],
        *,
        task_text: str = "",
        candidate_text: str = "",
        graph: Any = None,
        node_ids: Sequence[str] = (),
        threshold: float = TASK_RELEVANCE_THRESHOLD,
    ) -> Dict[str, Any]:
        ...


class CosineAnalogGenerator:
    """
    [ru] Детерминированный fallback: косинус эмбеддингов задачи и кандидата.

    Нормализованная оценка ``relevance_score = (cosine + 1) / 2`` позволяет
    применять порог 0.75; сырой косинус сохраняется отдельно.
    [en] Deterministic fallback: cosine of task and candidate embeddings.
    """

    def __init__(self, threshold: float = TASK_RELEVANCE_THRESHOLD) -> None:
        self.threshold = float(threshold)

    def evaluate(
        self,
        task_embedding: Sequence[float],
        candidate_embedding: Sequence[float],
        *,
        task_text: str = "",
        candidate_text: str = "",
        graph: Any = None,
        node_ids: Sequence[str] = (),
        threshold: Optional[float] = None,
    ) -> Dict[str, Any]:
        cosine = float(cosine_similarity(task_embedding, candidate_embedding))
        relevance = max(0.0, min(1.0, (cosine + 1.0) / 2.0))
        active_threshold = float(
            self.threshold if threshold is None else threshold
        )
        return {
            "generator": "cosine_fallback",
            "cosine": cosine,
            "raw_cosine": cosine,
            "relevance_score": relevance,
            "satisfactory": relevance > active_threshold,
            "threshold": active_threshold,
        }


__all__ = [
    "AnalogGenerator",
    "CosineAnalogGenerator",
    "TASK_RELEVANCE_THRESHOLD",
]
