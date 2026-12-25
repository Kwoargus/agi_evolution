# agi_evolution/domain/values/consciousness.py
"""
[ru] Контракты данных подсистемы Сознания (ADR 0003, фаза 0).

Чистые неизменяемые значения, которыми обмениваются шесть блоков диспетчера:
сигнал → его релевантность → модель ситуации → оценка ситуации → варианты
решений → вердикт Принципа → план → результат шага.

Модуль чистый: только стандартная библиотека.
[en] Data contracts of the Consciousness subsystem (ADR 0003, phase 0). Pure
immutable values exchanged by the six dispatcher blocks: signal -> relevance ->
situation model -> assessment -> variants -> principle verdict -> plan -> step
result.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, Optional, Tuple

__all__ = [
    "Signal",
    "SignalRelevance",
    "SituationModel",
    "SituationAssessment",
    "ActionVariant",
    "PrincipleVerdict",
    "PlanStep",
    "Plan",
    "StepResult",
]


@dataclass(frozen=True)
class Signal:
    """[ru] Сигнал нижнего уровня, поступивший в сознание."""
    """[en] A lower-level signal delivered to consciousness."""

    id: str
    source: str = ""
    modality: str = ""
    value: Any = None
    embedding: Optional[Tuple[float, ...]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SignalRelevance:
    """[ru] Оценка релевантности сигнала текущей задаче (блок 1)."""
    """[en] A signal's relevance to the current task (block 1)."""

    signal_id: str
    score: float
    rank: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SituationModel:
    """[ru] Собранная картина ситуации из подмоделей (факты и модели)."""
    """[en] The assembled situation picture from the sub-models."""

    task: str = ""
    facts: Tuple[str, ...] = ()
    node_ids: Tuple[str, ...] = ()
    embeddings: Tuple[Tuple[float, ...], ...] = ()

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SituationAssessment:
    """[ru] Оценка ситуации по критериям (блок 2)."""
    """[en] Situation assessment along criteria (block 2)."""

    criteria: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ActionVariant:
    """[ru] Уместный вариант ответного действия/цепочки (блок 3)."""
    """[en] A candidate response action or chain (block 3)."""

    id: str
    steps: Tuple[str, ...] = ()
    description: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class PrincipleVerdict:
    """[ru] Оценка варианта с точки зрения Принципа (блок 4)."""
    """[en] A variant's evaluation against the Principle (block 4)."""

    variant_id: str
    score: float
    allowed: bool
    reason: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class PlanStep:
    """[ru] Один шаг плана выполнения решения."""
    """[en] A single step of an execution plan."""

    action: str
    params: Dict[str, Any] = field(default_factory=dict)
    verify: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Plan:
    """[ru] План выполнения принятого решения (блок 5)."""
    """[en] The execution plan of the chosen decision (block 5)."""

    variant_id: str
    steps: Tuple[PlanStep, ...] = ()

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class StepResult:
    """[ru] Результат шага исполнения (блок 6) для обратной связи."""
    """[en] An execution step result (block 6) for feedback."""

    step: PlanStep
    success: bool
    reward: float = 0.0
    new_situation: bool = False
    note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
