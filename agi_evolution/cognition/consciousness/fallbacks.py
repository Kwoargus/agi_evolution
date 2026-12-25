# agi_evolution/cognition/consciousness/fallbacks.py
"""
[ru] Детерминированные заглушки портов диспетчера Сознания (ADR 0003, фаза 0).

Реализуют шесть блоков конвейера и вспомогательные порты без тяжёлых
зависимостей, поэтому диспетчер тестируется и работает до появления обученных
нейромодулей. Каждый класс реализует соответствующий протокол из
``domain/ports/consciousness.py``.

Модуль чистый: только стандартная библиотека и domain.
[en] Deterministic stubs for the Consciousness dispatcher ports (ADR 0003,
phase 0). They implement the six pipeline blocks and supporting ports without
heavy dependencies, so the dispatcher is testable and usable before trained
neural modules exist. Each class implements its protocol from
``domain/ports/consciousness.py``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from agi_evolution.cognition.consciousness.principle import RuleBasedPrinciple
from agi_evolution.domain.values.consciousness import (
    ActionVariant,
    Plan,
    PlanStep,
    PrincipleVerdict,
    Signal,
    SignalRelevance,
    SituationAssessment,
    SituationModel,
    StepResult,
)

_TOKEN_RE = re.compile(r"[0-9a-zA-Zа-яА-ЯёЁ]+")

_THREAT_WORDS = ("хищник", "угроза", "опасн", "огонь", "пожар", "враг", "attack", "threat")
_URGENCY_WORDS = ("срочно", "быстро", "немедленно", "сейчас", "опасн", "urgent", "now")
_OPPORTUNITY_WORDS = ("еда", "добыча", "ресурс", "помощь", "ранен", "food", "prey", "help")


def _tokens(text: Any) -> List[str]:
    return [token.lower() for token in _TOKEN_RE.findall(str(text or "")) if len(token) >= 3]


def _hits(text: str, words: Sequence[str]) -> int:
    lowered = text.lower()
    return sum(1 for word in words if word in lowered)


class KeywordRelevance:
    """[ru] Блок 1: релевантность сигнала задаче по пересечению слов."""
    """[en] Block 1: signal-vs-task relevance by word overlap."""

    def rank(self, signals: List[Signal], task: str) -> List[SignalRelevance]:
        task_tokens = set(_tokens(task))
        scored: List[Tuple[float, Signal]] = []
        for signal in signals:
            text = f"{signal.modality} {signal.source} {signal.value}"
            signal_tokens = set(_tokens(text))
            if not task_tokens:
                score = 0.0
            else:
                overlap = len(task_tokens & signal_tokens)
                score = overlap / float(len(task_tokens))
                if signal.modality and signal.modality.lower() in task_tokens:
                    score = min(1.0, score + 0.25)
            scored.append((round(score, 6), signal))
        scored.sort(key=lambda pair: (-pair[0], pair[1].id))
        return [
            SignalRelevance(signal_id=signal.id, score=score, rank=index)
            for index, (score, signal) in enumerate(scored)
        ]


class HeuristicAnalysis:
    """[ru] Блок 2: оценка ситуации по критериям (эвристика)."""
    """[en] Block 2: situation assessment along criteria (heuristic)."""

    def assess(self, situation: SituationModel) -> SituationAssessment:
        text = f"{situation.task} " + " ".join(situation.facts)
        importance = min(1.0, len(situation.facts) / 5.0)
        threat = min(1.0, _hits(text, _THREAT_WORDS) / 3.0)
        urgency = min(1.0, _hits(text, _URGENCY_WORDS) / 3.0)
        opportunity = min(1.0, _hits(text, _OPPORTUNITY_WORDS) / 3.0)
        return SituationAssessment(criteria={
            "importance": round(importance, 6),
            "threat": round(threat, 6),
            "urgency": round(urgency, 6),
            "opportunity": round(opportunity, 6),
        })


class TemplateGeneration:
    """[ru] Блок 3: генерация вариантов действий по шаблонам."""
    """[en] Block 3: candidate action generation from templates."""

    def generate(
        self,
        situation: SituationModel,
        assessment: SituationAssessment,
        count: int = 3,
    ) -> List[ActionVariant]:
        count = max(1, int(count))
        criteria = assessment.criteria or {}
        templates: List[str] = []
        if criteria.get("threat", 0.0) > 0.5:
            templates.append("отступить к безопасному месту")
        if criteria.get("opportunity", 0.0) > 0.5:
            templates.append("подойти к ресурсу")
        templates.extend(["наблюдать ситуацию", "исследовать окружение", "приблизиться к цели"])
        variants: List[ActionVariant] = []
        for index, template in enumerate(templates[:count]):
            variants.append(ActionVariant(
                id=f"v{index + 1}",
                steps=(template,),
                description=f"{template} (задача: {situation.task})",
            ))
        while len(variants) < count:
            index = len(variants)
            variants.append(ActionVariant(id=f"v{index + 1}", steps=("наблюдать ситуацию",),
                                          description="наблюдать ситуацию"))
        return variants


class PrincipleSelection:
    """[ru] Блок 4: ранжирование вариантов по Принципу через предиктор."""
    """[en] Block 4: rank variants by the Principle via the predictor."""

    def __init__(self, principle: Optional[Any] = None) -> None:
        self.principle = principle or RuleBasedPrinciple()

    def select(
        self,
        situation: SituationModel,
        variants: List[ActionVariant],
    ) -> List[PrincipleVerdict]:
        verdicts: List[PrincipleVerdict] = []
        for variant in variants:
            action_text = " ".join([variant.description, *variant.steps])
            verdict = self.principle.evaluate(situation, action_text)
            verdicts.append(PrincipleVerdict(
                variant_id=variant.id,
                score=verdict.score,
                allowed=verdict.allowed,
                reason=verdict.reason,
            ))
        verdicts.sort(key=lambda item: (not item.allowed, -item.score, item.variant_id))
        return verdicts


class SequentialPlanning:
    """[ru] Блок 5: план из шагов выбранного варианта."""
    """[en] Block 5: a plan from the chosen variant's steps."""

    def plan(self, situation: SituationModel, variant: ActionVariant) -> Plan:
        steps = variant.steps or (variant.description,)
        return Plan(
            variant_id=variant.id,
            steps=tuple(PlanStep(action=step) for step in steps if step),
        )


class DryRunExecution:
    """[ru] Блок 6: исполнение плана (заглушка; опциональный обработчик шага)."""
    """[en] Block 6: plan execution (stub; optional per-step handler)."""

    def __init__(
        self,
        handler: Optional[Callable[[PlanStep], Tuple[bool, bool]]] = None,
        *,
        default_new_situation: bool = False,
    ) -> None:
        self.handler = handler
        self.default_new_situation = default_new_situation

    def execute(self, plan: Plan) -> List[StepResult]:
        results: List[StepResult] = []
        for step in plan.steps:
            if self.handler is not None:
                success, new_situation = self.handler(step)
            else:
                success, new_situation = True, self.default_new_situation
            results.append(StepResult(
                step=step,
                success=bool(success),
                reward=0.1 if success else 0.0,
                new_situation=bool(new_situation),
                note="выполнено" if success else "не выполнено",
            ))
        return results


class StaticMetamodel:
    """[ru] Портовый доступ к мета-модели (заглушка с заданными фактами)."""
    """[en] Port access to the meta-model (stub with supplied facts)."""

    def __init__(self, facts: Optional[Sequence[str]] = None) -> None:
        self.facts: Tuple[str, ...] = tuple(facts or ())

    def situation(self, task: str) -> SituationModel:
        return SituationModel(task=task, facts=self.facts)


class InMemoryExperience:
    """[ru] Портовый журнал опыта (заглушка в памяти)."""
    """[en] Port experience journal (in-memory stub)."""

    def __init__(self) -> None:
        self.entries: List[Dict[str, Any]] = []

    def record(
        self,
        event: str,
        action: str,
        *,
        success: bool,
        reward: float = 0.0,
    ) -> None:
        self.entries.append({
            "event": event,
            "action": action,
            "success": bool(success),
            "reward": float(reward),
        })


@dataclass
class DeterministicBlocks:
    """
    [ru] Набор детерминированных реализаций всех портов диспетчера.
    [en] A bundle of deterministic implementations of every dispatcher port.
    """

    relevance: KeywordRelevance = field(default_factory=KeywordRelevance)
    analysis: HeuristicAnalysis = field(default_factory=HeuristicAnalysis)
    generation: TemplateGeneration = field(default_factory=TemplateGeneration)
    principle: RuleBasedPrinciple = field(default_factory=RuleBasedPrinciple)
    selection: PrincipleSelection = field(default_factory=PrincipleSelection)
    planning: SequentialPlanning = field(default_factory=SequentialPlanning)
    execution: DryRunExecution = field(default_factory=DryRunExecution)
    metamodel: StaticMetamodel = field(default_factory=StaticMetamodel)
    experience: InMemoryExperience = field(default_factory=InMemoryExperience)


__all__ = [
    "KeywordRelevance",
    "HeuristicAnalysis",
    "TemplateGeneration",
    "PrincipleSelection",
    "SequentialPlanning",
    "DryRunExecution",
    "StaticMetamodel",
    "InMemoryExperience",
    "DeterministicBlocks",
]
