# agi_evolution/learning/consciousness/_linear.py
"""
[ru] Небольшие обучаемые линейные модели для нейроблоков сознания (ADR 0003,
фаза 4): бинарная логистическая регрессия и гребневая регрессия. numpy
импортируется лениво. Служат «головой» над эмбеддером/признаками блока.
[en] Small trainable linear models for the consciousness neural blocks (ADR 0003,
phase 4): binary logistic regression and ridge regression. numpy is imported
lazily. They serve as the "head" on top of a block's embedder/features.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Sequence

MODEL_VERSION = 1


def sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + math.exp(-value))
    z = math.exp(value)
    return z / (1.0 + z)


class BinaryLogistic:
    """[ru] Логистическая регрессия (бинарная) с L2."""
    """[en] Binary logistic regression with L2."""

    def __init__(self, dim: int, *, lr: float = 0.5, l2: float = 1e-3, epochs: int = 300) -> None:
        self.dim = int(dim)
        self.lr = float(lr)
        self.l2 = float(l2)
        self.epochs = int(epochs)
        self.weights: List[float] = [0.0] * self.dim
        self.bias: float = 0.0

    def fit(self, features: Sequence[Sequence[float]], labels: Sequence[int]) -> "BinaryLogistic":
        import numpy as np

        X = np.array(features, dtype=float)
        y = np.array(labels, dtype=float)
        w = np.zeros(X.shape[1], dtype=float)
        b = 0.0
        n = max(1, X.shape[0])
        for _ in range(max(1, self.epochs)):
            p = 1.0 / (1.0 + np.exp(-(X @ w + b)))
            err = p - y
            w -= self.lr * (X.T @ err / n + self.l2 * w)
            b -= self.lr * float(err.mean())
        self.weights = [float(v) for v in w]
        self.bias = float(b)
        return self

    def predict_proba(self, features: Sequence[Sequence[float]]) -> List[float]:
        rows = list(features)
        if not rows:
            return []
        return [sigmoid(sum(w * x for w, x in zip(self.weights, row)) + self.bias) for row in rows]

    def to_dict(self) -> Dict[str, Any]:
        return {"kind": "logistic", "version": MODEL_VERSION, "weights": list(self.weights),
                "bias": self.bias}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BinaryLogistic":
        model = cls(len(data.get("weights", [])))
        model.weights = [float(v) for v in data.get("weights", [])]
        model.bias = float(data.get("bias", 0.0))
        return model


class Ridge:
    """[ru] Гребневая (линейная) регрессия, несколько выходов."""
    """[en] Ridge (linear) regression with several outputs."""

    def __init__(self, out_dim: int, *, l2: float = 1e-2) -> None:
        self.out_dim = int(out_dim)
        self.l2 = float(l2)
        self.coef: List[List[float]] = []   # (dim, out)
        self.intercept: List[float] = [0.0] * self.out_dim

    def fit(self, features: Sequence[Sequence[float]], targets: Sequence[Sequence[float]]) -> "Ridge":
        import numpy as np

        X = np.array(features, dtype=float)
        Y = np.array(targets, dtype=float)
        ones = np.ones((X.shape[0], 1))
        Xb = np.hstack([X, ones])
        reg = self.l2 * np.eye(Xb.shape[1])
        coef = np.linalg.solve(Xb.T @ Xb + reg, Xb.T @ Y)
        self.coef = coef[:-1].tolist()
        self.intercept = coef[-1].tolist()
        return self

    def predict(self, features: Sequence[Sequence[float]]) -> List[List[float]]:
        result: List[List[float]] = []
        for row in features:
            result.append([
                sum(self.coef[i][j] * row[i] for i in range(len(row))) + self.intercept[j]
                for j in range(self.out_dim)
            ])
        return result

    def to_dict(self) -> Dict[str, Any]:
        return {"kind": "ridge", "version": MODEL_VERSION, "coef": self.coef,
                "intercept": self.intercept}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Ridge":
        model = cls(len(data.get("intercept", [])))
        model.coef = [[float(v) for v in row] for row in data.get("coef", [])]
        model.intercept = [float(v) for v in data.get("intercept", [])]
        return model


__all__ = ["MODEL_VERSION", "sigmoid", "BinaryLogistic", "Ridge"]
