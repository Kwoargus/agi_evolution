# agi_evolution/domain/ports/consciousness.py
"""
[ru] Порты блоков диспетчера Сознания (ADR 0003, фаза 0).

Каждый из шести блоков конвейера — отдельный протокол. Cognition оркестрирует
блоки через эти порты; конкретные реализации (детерминированные заглушки сейчас,
нейросетевые модули позже) живут в `cognition`/`learning` и не меняют диспетчер.

Модуль чистый: только стандартная библиотека и domain.values.
[en] Ports of the Consciousness dispatcher blocks (ADR 0003, phase 0). Each of
the six pipeline blocks is a protocol. Cognition orchestrates the blocks through
these ports; concrete implementations (deterministic stubs now, neural modules
later) live in `cognition`/`learning` without changing the dispatcher.
"""

from __future__ import annotations

from typing import List, Protocol, runtime_checkable

from agi_evolution.domain.values.consciousness import (
    ActionVariant,
    Plan,
    PrincipleVerdict,
    Signal,
    SignalRelevance,
    SituationAssessment,
    SituationModel,
    StepResult,
)

__all__ = [
    "SignalRelevancePort",
    "SituationAnalysisPort",
    "SolutionGenerationPort",
    "SolutionSelectionPort",
    "PlanGenerationPort",
    "PlanExecutionPort",
    "PrincipleEvaluatorPort",
    "MetamodelPort",
    "ExperiencePort",
]


@runtime_checkable
class SignalRelevancePort(Protocol):
    """[ru] Блок 1: фильтр/ранжирование сигналов по релевантности задаче."""
    """[en] Block 1: filter and rank signals by relevance to the task."""

    def rank(self, signals: List[Signal], task: str) -> List[SignalRelevance]:
        ...


@runtime_checkable
class SituationAnalysisPort(Protocol):
    """[ru] Блок 2: оценка ситуации по набору критериев."""
    """[en] Block 2: assess the situation along a set of criteria."""

    def assess(self, situation: SituationModel) -> SituationAssessment:
        ...


@runtime_checkable
class SolutionGenerationPort(Protocol):
    """[ru] Блок 3: генерация вариантов ответных действий."""
    """[en] Block 3: generate candidate response actions."""

    def generate(
        self,
        situation: SituationModel,
        assessment: SituationAssessment,
        count: int = 3,
    ) -> List[ActionVariant]:
        ...


@runtime_checkable
class PrincipleEvaluatorPort(Protocol):
    """[ru] Модуль Принципа: степень соответствия действия Принципу."""
    """[en] Principle module: how well an action complies with the Principle."""

    def evaluate(self, situation: SituationModel, action: str) -> PrincipleVerdict:
        ...


@runtime_checkable
class SolutionSelectionPort(Protocol):
    """[ru] Блок 4: отбор и ранжирование вариантов по Принципу."""
    """[en] Block 4: select and rank variants by the Principle."""

    def select(
        self,
        situation: SituationModel,
        variants: List[ActionVariant],
    ) -> List[PrincipleVerdict]:
        ...


@runtime_checkable
class PlanGenerationPort(Protocol):
    """[ru] Блок 5: план выполнения принятого решения."""
    """[en] Block 5: the execution plan of the chosen decision."""

    def plan(self, situation: SituationModel, variant: ActionVariant) -> Plan:
        ...


@runtime_checkable
class PlanExecutionPort(Protocol):
    """[ru] Блок 6: пошаговое исполнение плана с обратной связью."""
    """[en] Block 6: step-by-step execution of the plan with feedback."""

    def execute(self, plan: Plan) -> List[StepResult]:
        ...


@runtime_checkable
class MetamodelPort(Protocol):
    """[ru] Доступ к содержимому мета-модели: сборка ситуации по задаче."""
    """[en] Access to meta-model content: assemble the situation for a task."""

    def situation(self, task: str) -> SituationModel:
        ...


@runtime_checkable
class ExperiencePort(Protocol):
    """[ru] Запись опыта/исхода в подмодель Себя."""
    """[en] Record an experience/outcome into the Self sub-model."""

    def record(
        self,
        event: str,
        action: str,
        *,
        success: bool,
        reward: float = 0.0,
    ) -> None:
        ...
