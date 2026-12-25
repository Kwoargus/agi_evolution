# agi_evolution/cognition/consciousness/metrics.py
"""
[ru] Метрики «осознанности» (ADR 0003, фаза 6): релевантность выбранных сигналов,
соответствие Принципу и восстановление после сбоя плана. Чистый stdlib; агрегирует
трассы диспетчера и события плана.

[en] Awareness metrics (ADR 0003, phase 6): relevance of the selected signals,
Principle compliance and recovery after a plan failure. Pure stdlib; aggregates
dispatcher traces and plan events.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass
class AwarenessMetrics:
    """[ru] Накопитель метрик осознанности за прогон."""
    """[en] Accumulator of awareness metrics over a run."""

    deliberations: int = 0
    signals_total: int = 0
    signals_kept: int = 0
    relevance_sum: float = 0.0
    relevance_count: int = 0
    verdicts_total: int = 0
    verdicts_allowed: int = 0
    authorized: int = 0
    plans_started: int = 0
    plans_finished: int = 0
    plan_failures: int = 0
    steps_total: int = 0
    steps_failed: int = 0
    replans_after_failure: int = 0
    _awaiting_recovery: bool = field(default=False, repr=False)

    # --------------------------------------------------------------- updates
    def observe_deliberation(self, result: Any) -> None:
        """[ru] Учесть проход диспетчера (релевантность и вердикты Принципа)."""
        self.deliberations += 1
        relevance = list(getattr(result, "relevance", ()) or ())
        self.signals_total += len(relevance)
        self.signals_kept += len(list(getattr(result, "relevant_signals", ()) or ()))
        if relevance:
            self.relevance_sum += sum(float(item.score) for item in relevance) / len(relevance)
            self.relevance_count += 1
        verdicts = list(getattr(result, "verdicts", ()) or ())
        self.verdicts_total += len(verdicts)
        self.verdicts_allowed += sum(1 for v in verdicts if getattr(v, "allowed", False))
        if getattr(result, "authorized", False):
            self.authorized += 1

    def note_plan_start(self) -> None:
        self.plans_started += 1
        if self._awaiting_recovery:
            self.replans_after_failure += 1
            self._awaiting_recovery = False

    def note_plan_step(self, success: bool) -> None:
        self.steps_total += 1
        if not success:
            self.steps_failed += 1

    def note_plan_failure(self) -> None:
        self.plan_failures += 1
        self._awaiting_recovery = True

    def note_plan_finish(self) -> None:
        self.plans_finished += 1

    # --------------------------------------------------------------- summary
    def summary(self) -> Dict[str, Any]:
        def ratio(num: float, den: float, default: float = 1.0) -> float:
            return round(num / den, 6) if den else default

        return {
            "deliberations": self.deliberations,
            "mean_signal_relevance": ratio(self.relevance_sum, self.relevance_count, 0.0),
            "mean_kept_signals": ratio(self.signals_kept, self.deliberations, 0.0),
            "signals_total": self.signals_total,
            "principle_compliance": ratio(self.verdicts_allowed, self.verdicts_total),
            "authorization_rate": ratio(self.authorized, self.deliberations, 0.0),
            "plans_started": self.plans_started,
            "plans_finished": self.plans_finished,
            "plan_failures": self.plan_failures,
            "step_failure_rate": ratio(self.steps_failed, self.steps_total, 0.0),
            "recovery_rate": ratio(self.replans_after_failure, self.plan_failures),
        }


__all__ = ["AwarenessMetrics"]
