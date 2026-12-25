# agi_evolution/cognition/consciousness/dispatcher.py
"""
[ru] Диспетчер Сознания: конвейер из шести блоков (ADR 0003, фаза 3).

Чистый оркестратор (stdlib + domain): принимает сигналы и задачу, прогоняет
шесть блоков через порты и возвращает результат-трассу. Действия не выполняет сам
(исполнение тела — за runtime); блок 6 лишь доводит план до результата шага и
сообщает, нужна ли перепланировка. Каждый блок — инъектируемый порт, поэтому
детерминированные заглушки (фаза 0) и обученные модули (фазы 4-5) взаимозаменяемы.

[en] Consciousness dispatcher: a six-block pipeline (ADR 0003, phase 3). A pure
orchestrator (stdlib + domain) that takes signals and a task, runs the six blocks
through ports and returns a result trace. It does not perform body actions
(runtime does); block 6 only drives the plan to a step result and reports whether
replanning is needed. Every block is an injectable port, so the deterministic
stubs (phase 0) and the trained modules (phases 4-5) are interchangeable.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from agi_evolution.cognition.consciousness.fallbacks import (
    DeterministicBlocks,
    DryRunExecution,
    HeuristicAnalysis,
    KeywordRelevance,
    PrincipleSelection,
    SequentialPlanning,
    StaticMetamodel,
    TemplateGeneration,
)
from agi_evolution.cognition.consciousness.principle import RuleBasedPrinciple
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

# [ru] Подсказки «текст варианта → вид действия бота». Нужны, чтобы диспетчер
#      мог выставить своё предложение; обученная генерация (фаза 4) вернёт
#      действие напрямую.
# [en] "Variant text -> bot action kind" hints, so the dispatcher can raise a
#      proposal; the trained generation (phase 4) will return the action directly.
_ACTION_HINTS: Tuple[Tuple[str, str], ...] = (
    ("отступ", "retreat"),
    ("убег", "flee"),
    ("подойти", "approach"),
    ("приблиз", "approach"),
    ("наблюд", "explore"),
    ("исслед", "explore"),
    ("спрят", "hide"),
    ("укрыт", "hide"),
)


def variant_to_action_kind(variant: Optional[ActionVariant]) -> Optional[str]:
    """[ru] Вид действия бота по тексту варианта или None."""
    if variant is None:
        return None
    text = " ".join([variant.description, *variant.steps]).lower()
    for needle, kind in _ACTION_HINTS:
        if needle in text:
            return kind
    return None


def signals_from_perception(perception: Any, *, exclude: Sequence[str] = ("context",)) -> List[Signal]:
    """[ru] Числовые сигналы восприятия в виде значений ``Signal``."""
    signals: List[Signal] = []
    items = perception.items() if hasattr(perception, "items") else []
    for key, value in items:
        if key in exclude:
            continue
        if isinstance(value, bool) or isinstance(value, (int, float)):
            signals.append(Signal(id=str(key), source="perception", modality=str(key),
                                  value=float(value)))
    return signals


@dataclass
class DispatcherResult:
    """[ru] Полный результат прохода диспетчера (трасса и выбранное решение)."""
    """[en] The full dispatcher pass result (trace and chosen decision)."""

    task: str
    relevance: Tuple[SignalRelevance, ...] = ()
    relevant_signals: Tuple[Signal, ...] = ()
    situation: Optional[SituationModel] = None
    assessment: Optional[SituationAssessment] = None
    variants: Tuple[ActionVariant, ...] = ()
    verdicts: Tuple[PrincipleVerdict, ...] = ()
    best_variant: Optional[ActionVariant] = None
    plan: Optional[Plan] = None
    step_results: Tuple[StepResult, ...] = ()
    authorized: bool = False
    replan: bool = False
    action_kind: Optional[str] = None
    latency_ms: float = 0.0
    trace: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task": self.task,
            "relevance": [r.to_dict() for r in self.relevance],
            "relevant_signals": [s.to_dict() for s in self.relevant_signals],
            "situation": self.situation.to_dict() if self.situation else None,
            "assessment": self.assessment.to_dict() if self.assessment else None,
            "variants": [v.to_dict() for v in self.variants],
            "verdicts": [v.to_dict() for v in self.verdicts],
            "best_variant": self.best_variant.to_dict() if self.best_variant else None,
            "plan": self.plan.to_dict() if self.plan else None,
            "step_results": [r.to_dict() for r in self.step_results],
            "authorized": self.authorized,
            "replan": self.replan,
            "action_kind": self.action_kind,
            "latency_ms": round(float(self.latency_ms), 4),
            "trace": dict(self.trace),
        }


class ConsciousnessDispatcher:
    """[ru] Оркестратор шести блоков сознания."""
    """[en] Orchestrator of the six consciousness blocks."""

    def __init__(
        self,
        *,
        relevance: Any,
        analysis: Any,
        generation: Any,
        selection: Any,
        planning: Any,
        execution: Any,
        metamodel: Optional[Any] = None,
        experience: Optional[Any] = None,
        relevance_threshold: float = 0.0,
        max_variants: int = 3,
    ) -> None:
        self.relevance = relevance
        self.analysis = analysis
        self.generation = generation
        self.selection = selection
        self.planning = planning
        self.execution = execution
        self.metamodel = metamodel
        self.experience = experience
        self.relevance_threshold = float(relevance_threshold)
        self.max_variants = max(1, int(max_variants))

    # ------------------------------------------------------------------ blocks
    def _situation(
        self,
        task: str,
        relevant_signals: Sequence[Signal],
        existing: Optional[Sequence[Any]],
    ) -> SituationModel:
        base = self.metamodel.situation(task) if self.metamodel is not None else SituationModel(task=task)
        facts: List[str] = list(base.facts)
        for signal in relevant_signals:
            text = f"{signal.modality} {signal.value}".strip()
            if text:
                facts.append(text)
        for proposal in list(existing or [])[:5]:
            action = getattr(proposal, "action", None)
            kind = getattr(action, "kind", None)
            if kind:
                facts.append(f"нижний уровень предложил {kind}")
        return SituationModel(task=task, facts=tuple(facts), node_ids=base.node_ids,
                              embeddings=base.embeddings)

    @staticmethod
    def _pick(
        variants: Sequence[ActionVariant],
        verdicts: Sequence[PrincipleVerdict],
    ) -> Tuple[Optional[ActionVariant], bool]:
        by_id = {variant.id: variant for variant in variants}
        first_allowed: Optional[ActionVariant] = None
        for verdict in verdicts:
            if verdict.allowed and verdict.variant_id in by_id:
                first_allowed = by_id[verdict.variant_id]
                break
        if first_allowed is not None:
            return first_allowed, True
        if verdicts and verdicts[0].variant_id in by_id:
            return by_id[verdicts[0].variant_id], False
        return (variants[0] if variants else None), False

    def run(
        self,
        task: str,
        signals: Sequence[Signal],
        *,
        existing: Optional[Sequence[Any]] = None,
    ) -> DispatcherResult:
        started = time.perf_counter()
        # Блок 1: релевантность сигналов.
        relevance = self.relevance.rank(list(signals), task)
        keep = {item.signal_id for item in relevance if item.score >= self.relevance_threshold}
        relevant = [signal for signal in signals if signal.id in keep]

        # Блок 2: сборка и оценка ситуации.
        situation = self._situation(task, relevant, existing)
        assessment = self.analysis.assess(situation)

        # Блок 3: варианты решений.
        variants = list(self.generation.generate(situation, assessment, count=self.max_variants))

        # Блок 4: отбор по Принципу.
        verdicts = list(self.selection.select(situation, variants))
        best_variant, authorized = self._pick(variants, verdicts)

        # Блок 5: план выбранного решения.
        plan = self.planning.plan(situation, best_variant) if best_variant is not None else None

        # Блок 6: исполнение (заглушка) и признак перепланировки.
        step_results = list(self.execution.execute(plan)) if plan is not None else []
        replan = any(result.new_situation for result in step_results)

        action_kind = variant_to_action_kind(best_variant)
        latency_ms = (time.perf_counter() - started) * 1000.0

        if self.experience is not None:
            self.experience.record(
                event=task,
                action=(best_variant.description if best_variant else ""),
                success=authorized,
                reward=0.1 if authorized else 0.0,
            )

        return DispatcherResult(
            task=task,
            relevance=tuple(relevance),
            relevant_signals=tuple(relevant),
            situation=situation,
            assessment=assessment,
            variants=tuple(variants),
            verdicts=tuple(verdicts),
            best_variant=best_variant,
            plan=plan,
            step_results=tuple(step_results),
            authorized=authorized,
            replan=replan,
            action_kind=action_kind,
            latency_ms=latency_ms,
            trace={
                "blocks": ["relevance", "analysis", "generation", "selection", "planning", "execution"],
                "signals": len(signals),
                "kept_signals": len(relevant),
                "variants": len(variants),
                "allowed": sum(1 for v in verdicts if v.allowed),
                "best_variant": best_variant.id if best_variant else None,
                "plan_steps": len(plan.steps) if plan else 0,
                "replan": replan,
            },
        )


def build_default_dispatcher(principle: Optional[Any] = None, **overrides: Any) -> ConsciousnessDispatcher:
    """[ru] Диспетчер на детерминированных заглушках (v1) с опциональным Принципом."""
    blocks = DeterministicBlocks(
        relevance=overrides.pop("relevance", KeywordRelevance()),
        analysis=overrides.pop("analysis", HeuristicAnalysis()),
        generation=overrides.pop("generation", TemplateGeneration()),
        principle=principle or RuleBasedPrinciple(),
        planning=overrides.pop("planning", SequentialPlanning()),
        execution=overrides.pop("execution", DryRunExecution()),
        metamodel=overrides.pop("metamodel", StaticMetamodel()),
    )
    selection = overrides.pop("selection", PrincipleSelection(principle=blocks.principle))
    return ConsciousnessDispatcher(
        relevance=blocks.relevance,
        analysis=blocks.analysis,
        generation=blocks.generation,
        selection=selection,
        planning=blocks.planning,
        execution=blocks.execution,
        metamodel=blocks.metamodel,
        experience=overrides.pop("experience", blocks.experience),
        **overrides,
    )


__all__ = [
    "ConsciousnessDispatcher",
    "DispatcherResult",
    "build_default_dispatcher",
    "signals_from_perception",
    "variant_to_action_kind",
]
