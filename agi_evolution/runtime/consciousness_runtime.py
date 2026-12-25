# agi_evolution/runtime/consciousness_runtime.py
"""
[ru] Исполнительные адаптеры сознания (ADR 0003, фаза 5): исполнение плана через
``runtime/action_executor.py`` и запись опыта/доверия в мета-модель.

Реализует ``PlanExecutionPort`` (блок 6) реальным исполнителем и мост
«опыт → подграф Себя, взаимодействие → доверие в Социуме». План, выбранный
диспетчером, исполняется пошагово; неудача или новая ситуация означает
перепланировку.
[en] Consciousness execution adapters (ADR 0003, phase 5): plan execution through
``runtime/action_executor.py`` and recording experience/trust into the meta-model.
Implements ``PlanExecutionPort`` (block 6) with the real executor and a bridge
"experience -> Self sub-model, interaction -> Society trust". The chosen plan runs
step by step; a failure or a new situation means replanning.
"""

from __future__ import annotations

from typing import Any, List, Optional

from agi_evolution.cognition.consciousness.dispatcher import variant_to_action_kind
from agi_evolution.domain.values.action import Action, Decision, Perception
from agi_evolution.domain.values.consciousness import (
    ActionVariant,
    Plan,
    PlanStep,
    StepResult,
)
from agi_evolution.cognition.consciousness.metamodel.meta_model import MetaModel

# [ru] Действия-взаимодействия: после них обновляется доверие к агенту.
# [en] Interaction actions: trust in an agent is updated after them.
_INTERACTION_KINDS = ("share_food", "share_knowledge", "greet")


def action_for_step(text: str) -> Optional[Action]:
    """[ru] Вид действия бота по тексту шага плана."""
    variant = ActionVariant(id="step", steps=(str(text),), description=str(text))
    kind = variant_to_action_kind(variant)
    return Action(kind) if kind else None


class ExecutorPlanExecution:
    """[ru] Блок 6: исполнение плана реальным ``Executor`` по шагам."""
    """[en] Block 6: execute a plan step by step with the real ``Executor``."""

    def __init__(self, executor: Any, mind: Any, body: Any) -> None:
        self.executor = executor
        self.mind = mind
        self.body = body

    def execute(self, plan: Plan) -> List[StepResult]:
        results: List[StepResult] = []
        for step in plan.steps:
            action = action_for_step(step.action) or Action("wait")
            decision = Decision(
                action=action,
                source_level="consciousness",
                skill_id="consciousness:plan",
                rule_id="consciousness:plan",
                reason="plan_step",
            )
            outcome = self.executor.execute(decision, self.mind, self.body)
            results.append(StepResult(
                step=step,
                success=bool(outcome.success),
                reward=float(outcome.reward),
                new_situation=not bool(outcome.success),
                note=str(outcome.reason),
            ))
            if not outcome.success:
                break
        return results


class MetamodelBridge:
    """
    [ru] Мост опыта в мета-модель: ``ExperiencePort`` + доверие в Социуме.

    Описывает ``record(...)`` (опыт в подграф Себя) и ``record_interaction(...)``
    (доверие в подграфе Социума), а также ``observe(...)`` — регистрацию
    окружения из восприятия.
    """

    def __init__(self, metamodel: MetaModel) -> None:
        self.metamodel = metamodel

    # ExperiencePort
    def record(self, event: str, action: str, *, success: bool, reward: float = 0.0) -> None:
        self.metamodel.reflect(
            event=str(event),
            action=str(action),
            consequences="успех" if success else "неудача",
            success=bool(success),
            reward=float(reward),
        )

    def record_interaction(self, agent_id: str, kind: str, success: bool) -> None:
        self.metamodel.social.record_interaction(str(agent_id), str(kind), bool(success))


def situation_changed(previous: Optional[Perception], current: Perception, *,
                      threat_delta: float = 0.2, health_delta: float = 0.05) -> bool:
    """[ru] Появилась угроза или упало здоровье — план надо пересмотреть."""
    if previous is None:
        return False
    prev_threat = previous.signal("threat", 0.0) if hasattr(previous, "signal") else 0.0
    curr_threat = current.signal("threat", 0.0)
    if curr_threat > prev_threat + threat_delta:
        return True
    prev_health = previous.signal("health_ratio", 1.0) if hasattr(previous, "signal") else 1.0
    curr_health = current.signal("health_ratio", 1.0)
    return curr_health < prev_health - health_delta


__all__ = [
    "action_for_step",
    "ExecutorPlanExecution",
    "MetamodelBridge",
    "situation_changed",
]
