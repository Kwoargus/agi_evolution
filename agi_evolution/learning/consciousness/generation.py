# agi_evolution/learning/consciousness/generation.py
"""
[ru] Блок 3: обучаемая генерация вариантов (ADR 0003, фаза 4).

Лёгкая замена Encoder-Decoder: банк шаблонов действий ранжируется обученной
моделью по вектору критериев ситуации. Реализует ``SolutionGenerationPort``;
настоящий seq2seq-генератор может заменить модель за тем же портом.
[en] Block 3: trainable candidate generation (ADR 0003, phase 4). A lightweight
stand-in for an Encoder-Decoder: an action-template bank is ranked by a trained
model over the situation's criteria vector. Implements ``SolutionGenerationPort``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

from agi_evolution.domain.values.consciousness import (
    ActionVariant,
    SituationAssessment,
    SituationModel,
)
from agi_evolution.learning.consciousness._linear import BinaryLogistic
from agi_evolution.learning.consciousness.datasets import GENERATION_TEMPLATES, GenerationExample

MODEL_VERSION = 1
CRITERIA_KEYS: Tuple[str, ...] = (
    "importance", "threat", "urgency", "opportunity", "novelty", "goal_priority",
)


class RankedTemplateGeneration:
    """[ru] Обучаемое ранжирование шаблонов действий по критериям."""
    """[en] Trainable ranking of action templates by criteria."""

    def __init__(self, *, lr: float = 3.0, l2: float = 0.0, epochs: int = 3000) -> None:
        self.templates: Tuple[Tuple[str, str], ...] = GENERATION_TEMPLATES
        self._index = {description: index for index, (description, _) in enumerate(self.templates)}
        width = len(CRITERIA_KEYS) + len(self.templates) + len(CRITERIA_KEYS) * len(self.templates)
        self.head = BinaryLogistic(width, lr=lr, l2=l2, epochs=epochs)

    def _criteria(self, criteria: Dict[str, float]) -> List[float]:
        return [float(criteria.get(key, 0.0)) for key in CRITERIA_KEYS]

    def _features(self, criteria: Dict[str, float], template_index: int) -> List[float]:
        one_hot = [0.0] * len(self.templates)
        one_hot[template_index] = 1.0
        base = self._criteria(criteria)
        # [ru] Взаимодействия «критерий × шаблон»: у каждого шаблона свой порог.
        # [en] Criterion-by-template interactions: each template has its own
        #      thresholds over the criteria.
        interactions = [value * flag for value in base for flag in one_hot]
        return base + one_hot + interactions

    def fit(self, examples: Sequence[GenerationExample]) -> "RankedTemplateGeneration":
        rows: List[List[float]] = []
        labels: List[int] = []
        for example in examples:
            index = self._index.get(example.description)
            if index is None:
                continue
            rows.append(self._features(example.criteria, index))
            labels.append(int(example.preferred))
        self.head.fit(rows, labels)
        return self

    def generate(
        self,
        situation: SituationModel,
        assessment: SituationAssessment,
        count: int = 3,
    ) -> List[ActionVariant]:
        criteria = assessment.criteria or {}
        scores = self.head.predict_proba(
            [self._features(criteria, index) for index in range(len(self.templates))]
        )
        order = sorted(range(len(self.templates)), key=lambda i: (-scores[i], i))
        variants: List[ActionVariant] = []
        for position, index in enumerate(order[: max(1, int(count))]):
            description = self.templates[index][0]
            variants.append(ActionVariant(
                id=f"v{position + 1}",
                steps=(description,),
                description=f"{description} (задача: {situation.task})",
            ))
        return variants

    def to_dict(self) -> Dict[str, Any]:
        return {"model_version": MODEL_VERSION, "templates": [list(t) for t in self.templates],
                "criteria": list(CRITERIA_KEYS), "head": self.head.to_dict()}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RankedTemplateGeneration":
        model = cls()
        templates = data.get("templates")
        if templates:
            model.templates = tuple((str(a), str(b)) for a, b in templates)
            model._index = {description: index for index, (description, _) in enumerate(model.templates)}
        model.head = BinaryLogistic.from_dict(data.get("head", {}))
        return model

    def save(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    @classmethod
    def load(cls, path: str | Path) -> "RankedTemplateGeneration":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


__all__ = ["MODEL_VERSION", "CRITERIA_KEYS", "RankedTemplateGeneration"]
