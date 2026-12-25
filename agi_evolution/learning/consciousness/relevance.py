# agi_evolution/learning/consciousness/relevance.py
"""
[ru] Блок 1: обучаемая релевантность сигналов «Dual Encoder + Regression»
(ADR 0003, фаза 4). Два энкодера — детерминированные эмбеддинги задачи и сигнала
(domain); признаки — косинус и пересечение слов; голова — логистическая регрессия.
Реализует ``SignalRelevancePort``; numpy лениво.
[en] Block 1: trainable signal relevance "Dual Encoder + Regression" (ADR 0003,
phase 4). The two encoders are deterministic task/signal embeddings (domain);
features are cosine and word overlap; the head is logistic regression.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from agi_evolution.domain.entities.knowledge_graph import cosine_similarity, embed_text
from agi_evolution.domain.values.consciousness import Signal, SignalRelevance
from agi_evolution.learning.consciousness._linear import BinaryLogistic
from agi_evolution.learning.consciousness.datasets import RelevanceExample

MODEL_VERSION = 1
_TOKEN_RE = re.compile(r"[0-9a-zA-Zа-яА-ЯёЁ]+")


def _tokens(text: str) -> List[str]:
    return [token.lower() for token in _TOKEN_RE.findall(str(text or "")) if len(token) >= 3]


class DualEncoderRelevance:
    """[ru] Обучаемая релевантность сигнала задаче."""
    """[en] Trainable signal-vs-task relevance."""

    def __init__(self, *, lr: float = 0.5, l2: float = 1e-3, epochs: int = 300) -> None:
        self.head = BinaryLogistic(2, lr=lr, l2=l2, epochs=epochs)

    # ------------------------------------------------------------- features
    @staticmethod
    def _features(task: str, signal_text: str) -> List[float]:
        task_vec = embed_text(task)
        signal_vec = embed_text(signal_text)
        cosine = float(cosine_similarity(task_vec, signal_vec))
        task_tokens = set(_tokens(task))
        signal_tokens = set(_tokens(signal_text))
        overlap = len(task_tokens & signal_tokens) / float(len(task_tokens)) if task_tokens else 0.0
        return [cosine, overlap]

    def fit(self, examples: Sequence[RelevanceExample]) -> "DualEncoderRelevance":
        features = [self._features(e.task, e.signal) for e in examples]
        labels = [int(e.label) for e in examples]
        self.head.fit(features, labels)
        return self

    # ------------------------------------------------------------- port API
    def rank(self, signals: List[Signal], task: str) -> List[SignalRelevance]:
        texts = [f"{s.modality} {s.value}".strip() for s in signals]
        scores = self.head.predict_proba([self._features(task, text) for text in texts])
        pairs = sorted(zip(signals, scores), key=lambda pair: (-pair[1], pair[0].id))
        return [
            SignalRelevance(signal_id=signal.id, score=round(float(score), 6), rank=index)
            for index, (signal, score) in enumerate(pairs)
        ]

    # ----------------------------------------------------------- (de)serial
    def to_dict(self) -> Dict[str, Any]:
        return {"model_version": MODEL_VERSION, "head": self.head.to_dict()}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DualEncoderRelevance":
        model = cls()
        model.head = BinaryLogistic.from_dict(data.get("head", {}))
        return model

    def save(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    @classmethod
    def load(cls, path: str | Path) -> "DualEncoderRelevance":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


__all__ = ["MODEL_VERSION", "DualEncoderRelevance"]
