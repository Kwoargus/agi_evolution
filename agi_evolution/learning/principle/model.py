# agi_evolution/learning/principle/model.py
"""
[ru] Модель Принципа «Embedder + Regression» (ADR 0003, фаза 2).

Эмбеддер обучается на корпусе: словарь токенов и символьных триграмм (устойчив
к морфологии и пропущенным словам). Регрессия — логистическая с логитом
``sigmoid(w·x + b)``, обучаемая градиентным спуском с L2. Цель — степень
соответствия действия Принципу. Модель реализует порт ``PrincipleEvaluatorPort``,
поэтому детерминированную v1 можно заменить обученной v2 без изменения
диспетчера. Тяжёлые зависимости (numpy) импортируются лениво.

[en] Principle model "Embedder + Regression" (ADR 0003, phase 2). The embedder is
a corpus-trained vocabulary of tokens and character trigrams (robust to
morphology and unseen words). The regressor is logistic with logit
``sigmoid(w·x + b)``, trained by gradient descent with L2. The target is the
action's compliance with the Principle. The model implements
``PrincipleEvaluatorPort`` so the deterministic v1 can be replaced by the trained
v2 without changing the dispatcher. numpy is imported lazily.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from agi_evolution.domain.values.consciousness import PrincipleVerdict, SituationModel
from agi_evolution.learning.principle.dataset import PrincipleSample

MODEL_VERSION = 2

_TOKEN_RE = re.compile(r"[0-9a-zA-Zа-яА-ЯёЁ]+")


def _sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + math.exp(-value))
    z = math.exp(value)
    return z / (1.0 + z)


def _terms(text: str) -> List[str]:
    """[ru] Признаки текста: токены и их символьные триграммы."""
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


class PrinciplePredictor:
    """[ru] Обучаемая оценка соответствия действия Принципу."""
    """[en] Trainable evaluation of an action against the Principle."""

    def __init__(
        self,
        *,
        lr: float = 1.0,
        l2: float = 1e-3,
        epochs: int = 400,
        threshold: float = 0.5,
        seed: int = 0,
    ) -> None:
        self.lr = float(lr)
        self.l2 = float(l2)
        self.epochs = int(epochs)
        self.threshold = float(threshold)
        self.seed = int(seed)
        self.vocabulary: List[str] = []
        self._index: Dict[str, int] = {}
        self.weights: List[float] = []
        self.bias: float = 0.0
        self.metrics: Dict[str, float] = {}
        self.dataset_version: Optional[str] = None

    # ------------------------------------------------------------- features
    def _vector(self, text: str) -> List[float]:
        vector = [0.0] * len(self.vocabulary)
        for term in set(_terms(text)):
            position = self._index.get(term)
            if position is not None:
                vector[position] = 1.0
        return vector

    def _build_vocabulary(self, samples: Sequence[PrincipleSample]) -> None:
        terms: set = set()
        for sample in samples:
            terms.update(_terms(sample.text))
        self.vocabulary = sorted(terms)
        self._index = {term: index for index, term in enumerate(self.vocabulary)}

    # ---------------------------------------------------------------- train
    def fit(self, samples: Sequence[PrincipleSample]) -> "PrinciplePredictor":
        """[ru] Обучить эмбеддер (словарь) и логистическую регрессию (L2)."""
        import numpy as np  # lazy heavy import

        items = list(samples)
        if not items:
            return self
        self._build_vocabulary(items)
        width = max(1, len(self.vocabulary))
        features = np.zeros((len(items), width), dtype=float)
        for row, sample in enumerate(items):
            for term in set(_terms(sample.text)):
                column = self._index.get(term)
                if column is not None:
                    features[row, column] = 1.0
        labels = np.array([sample.binary for sample in items], dtype=float)
        weights = np.zeros(width, dtype=float)
        bias = 0.0
        count = len(items)
        for _ in range(max(1, self.epochs)):
            z = features @ weights + bias
            predictions = 1.0 / (1.0 + np.exp(-z))
            error = predictions - labels
            weights -= self.lr * (features.T @ error / count + self.l2 * weights)
            bias -= self.lr * float(error.mean())
        self.weights = [float(value) for value in weights]
        self.bias = float(bias)
        return self

    # -------------------------------------------------------------- predict
    def predict_scores(self, texts: Sequence[str]) -> List[float]:
        return [
            _sigmoid(sum(w * x for w, x in zip(self.weights, self._vector(text))) + self.bias)
            for text in texts
        ]

    def predict_score(self, situation: str, action: str) -> float:
        return self.predict_scores([f"{situation} {action}".strip()])[0]

    # ------------------------------------------------------------- port API
    def evaluate(self, situation: SituationModel, action: str) -> PrincipleVerdict:
        score = self.predict_score(situation.task, action)
        allowed = score >= self.threshold
        reason = (
            f"обученная модель Принципа: соответствие {score:.3f} "
            f"({'допустимо' if allowed else 'недопустимо'})"
        )
        return PrincipleVerdict(variant_id="", score=round(score, 6), allowed=allowed, reason=reason)

    # ----------------------------------------------------------- (de)serial
    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_version": MODEL_VERSION,
            "lr": self.lr,
            "l2": self.l2,
            "epochs": self.epochs,
            "threshold": self.threshold,
            "seed": self.seed,
            "vocabulary": list(self.vocabulary),
            "weights": list(self.weights),
            "bias": self.bias,
            "metrics": dict(self.metrics),
            "dataset_version": self.dataset_version,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PrinciplePredictor":
        model = cls(
            lr=float(data.get("lr", 1.0)),
            l2=float(data.get("l2", 1e-3)),
            epochs=int(data.get("epochs", 400)),
            threshold=float(data.get("threshold", 0.5)),
            seed=int(data.get("seed", 0)),
        )
        model.vocabulary = [str(term) for term in data.get("vocabulary", [])]
        model._index = {term: index for index, term in enumerate(model.vocabulary)}
        model.weights = [float(value) for value in data.get("weights", [])]
        model.bias = float(data.get("bias", 0.0))
        model.metrics = dict(data.get("metrics", {}))
        model.dataset_version = data.get("dataset_version")
        return model

    def save(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    @classmethod
    def load(cls, path: str | Path) -> "PrinciplePredictor":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


__all__ = ["MODEL_VERSION", "PrinciplePredictor"]
