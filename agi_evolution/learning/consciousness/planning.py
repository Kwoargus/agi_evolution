# agi_evolution/learning/consciousness/planning.py
"""
[ru] Блок 5: обучаемая генерация плана (ADR 0003, фаза 4).

Лёгкая замена Encoder-Decoder: по тексту выбранного варианта предсказывается вид
действия, затем разворачивается в шаги плана. Реализует ``PlanGenerationPort``;
настоящий seq2seq-планировщик может заменить модель за тем же портом.
[en] Block 5: trainable plan generation (ADR 0003, phase 4). A lightweight
stand-in for an Encoder-Decoder: predicts the action kind from the chosen
variant's text, then expands it into plan steps. Implements ``PlanGenerationPort``.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Sequence

from agi_evolution.domain.values.consciousness import ActionVariant, Plan, PlanStep, SituationModel
from agi_evolution.learning.consciousness._linear import BinaryLogistic
from agi_evolution.learning.consciousness.datasets import KIND_STEPS, PlanningExample

MODEL_VERSION = 1
_TOKEN_RE = re.compile(r"[0-9a-zA-Zа-яА-ЯёЁ]+")
KINDS: tuple = tuple(KIND_STEPS.keys())


def _terms(text: str) -> List[str]:
    tokens = [token.lower() for token in _TOKEN_RE.findall(str(text or ""))]
    terms: List[str] = []
    for token in tokens:
        if len(token) >= 3:
            terms.append(f"w:{token}")
        if len(token) >= 4:
            padded = f"^{token}$"
            for offset in range(len(padded) - 2):
                terms.append(f"c:{padded[offset:offset + 3]}")
    return terms


class SequencedPlanGeneration:
    """[ru] Обучаемый план: вид действия по тексту варианта, затем шаги."""
    """[en] Trainable plan: action kind from the variant text, then steps."""

    def __init__(self, *, lr: float = 0.6, l2: float = 1e-3, epochs: int = 300) -> None:
        self.vocabulary: List[str] = []
        self._index: Dict[str, int] = {}
        self.heads: Dict[str, BinaryLogistic] = {kind: BinaryLogistic(1, lr=lr, l2=l2, epochs=epochs)
                                                 for kind in KINDS}

    def _vector(self, text: str) -> List[float]:
        vector = [0.0] * max(1, len(self.vocabulary))
        for term in set(_terms(text)):
            position = self._index.get(term)
            if position is not None:
                vector[position] = 1.0
        return vector

    def fit(self, examples: Sequence[PlanningExample]) -> "SequencedPlanGeneration":
        terms: set = set()
        for example in examples:
            terms.update(_terms(example.description))
        self.vocabulary = sorted(terms)
        self._index = {term: index for index, term in enumerate(self.vocabulary)}
        width = max(1, len(self.vocabulary))
        rows = [self._vector(example.description) for example in examples]
        for kind in KINDS:
            labels = [1 if example.kind == kind else 0 for example in examples]
            self.heads[kind] = BinaryLogistic(width).fit(rows, labels)
        return self

    def predict_kind(self, text: str) -> str:
        vector = self._vector(text)
        best_kind, best_score = KINDS[0], -1.0
        for kind in KINDS:
            score = self.heads[kind].predict_proba([vector])[0]
            if score > best_score:
                best_kind, best_score = kind, score
        return best_kind

    def plan(self, situation: SituationModel, variant: ActionVariant) -> Plan:
        text = " ".join([variant.description, *variant.steps]).strip()
        kind = self.predict_kind(text)
        steps = KIND_STEPS.get(kind) or (variant.description or "наблюдать ситуацию",)
        return Plan(variant_id=variant.id, steps=tuple(PlanStep(action=step) for step in steps))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_version": MODEL_VERSION,
            "vocabulary": list(self.vocabulary),
            "kinds": list(KINDS),
            "heads": {kind: head.to_dict() for kind, head in self.heads.items()},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SequencedPlanGeneration":
        model = cls()
        model.vocabulary = [str(term) for term in data.get("vocabulary", [])]
        model._index = {term: index for index, term in enumerate(model.vocabulary)}
        for kind, payload in (data.get("heads", {}) or {}).items():
            model.heads[kind] = BinaryLogistic.from_dict(payload)
        return model

    def save(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    @classmethod
    def load(cls, path: str | Path) -> "SequencedPlanGeneration":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


__all__ = ["MODEL_VERSION", "KINDS", "SequencedPlanGeneration"]
