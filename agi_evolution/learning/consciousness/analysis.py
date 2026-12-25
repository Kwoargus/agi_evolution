# agi_evolution/learning/consciousness/analysis.py
"""
[ru] Блок 2: обучаемый анализ ситуации «Embedder + Multi-output Regression»
(ADR 0003, фаза 4). Признаки — частоты групп слов и объём фактов; голова —
гребневая регрессия на вектор критериев (важность, угроза, срочность,
возможность). Реализует ``SituationAnalysisPort``.
[en] Block 2: trainable situation analysis "Embedder + Multi-output Regression"
(ADR 0003, phase 4). Features are keyword-group counts and fact volume; the head
is ridge regression to a criteria vector. Implements ``SituationAnalysisPort``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Sequence

from agi_evolution.domain.values.consciousness import SituationAssessment, SituationModel
from agi_evolution.learning.consciousness._linear import Ridge
from agi_evolution.learning.consciousness.datasets import (
    OPPORTUNITY_WORDS,
    THREAT_WORDS,
    URGENCY_WORDS,
    AnalysisExample,
)

MODEL_VERSION = 1
CRITERIA = ("importance", "threat", "urgency", "opportunity")


def _hits(text: str, words: Sequence[str]) -> int:
    lowered = text.lower()
    return sum(1 for word in words if word in lowered)


class RegressionAnalysis:
    """[ru] Обучаемая оценка ситуации по критериям."""
    """[en] Trainable situation assessment along criteria."""

    def __init__(self, *, l2: float = 1e-2) -> None:
        self.head = Ridge(len(CRITERIA), l2=l2)

    @staticmethod
    def _features(task: str, facts: Sequence[str]) -> List[float]:
        text = f"{task} " + " ".join(facts)
        threat = float(_hits(text, THREAT_WORDS))
        urgency = float(_hits(text, URGENCY_WORDS))
        opportunity = float(_hits(text, OPPORTUNITY_WORDS))
        facts_n = float(len(facts))
        # [ru] Сырые счётчики и их нормированные (с капом) версии — линейная
        #      голова точно восстанавливает целевые критерии.
        # [en] Raw counts and their capped/normalised versions — the linear head
        #      recovers the target criteria exactly.
        return [
            threat, urgency, opportunity, facts_n,
            min(1.0, threat / 3.0), min(1.0, urgency / 3.0),
            min(1.0, opportunity / 3.0), min(1.0, facts_n / 5.0),
        ]

    def fit(self, examples: Sequence[AnalysisExample]) -> "RegressionAnalysis":
        features = [self._features("", e.facts) for e in examples]
        targets = [[e.importance, e.threat, e.urgency, e.opportunity] for e in examples]
        self.head.fit(features, targets)
        return self

    def assess(self, situation: SituationModel) -> SituationAssessment:
        raw = self.head.predict([self._features(situation.task, situation.facts)])[0]
        criteria = {
            name: round(max(0.0, min(1.0, value)), 6)
            for name, value in zip(CRITERIA, raw)
        }
        return SituationAssessment(criteria=criteria)

    def to_dict(self) -> Dict[str, Any]:
        return {"model_version": MODEL_VERSION, "head": self.head.to_dict(), "criteria": list(CRITERIA)}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RegressionAnalysis":
        model = cls()
        model.head = Ridge.from_dict(data.get("head", {}))
        return model

    def save(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    @classmethod
    def load(cls, path: str | Path) -> "RegressionAnalysis":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


__all__ = ["MODEL_VERSION", "CRITERIA", "RegressionAnalysis"]
