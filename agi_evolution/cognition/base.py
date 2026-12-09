# agi_evolution/cognition/base.py
"""
[ru] Базовый интерфейс скила-предиктора.
[en] Base interface of a skill predictor.

A skill turns perception into proposals and learns from real outcomes.
It never executes actions itself; execution belongs to Mind/Executor/Body.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from agi_evolution.domain.values.action import ActionResult, Perception, Proposal

if TYPE_CHECKING:  # pragma: no cover
    from agi_evolution.domain.entities.genome import BotGenome


class Skill(ABC):
    """[ru] Абстрактный скил психики."""
    """[en] Abstract psyche skill."""

    kind: str = "base"
    observes_all: bool = False

    def __init__(self, spec: Dict[str, Any], genome: "BotGenome", **options: Any) -> None:
        self.spec: Dict[str, Any] = dict(spec or {})
        self.genome = genome
        self.skill_id: str = str(self.spec.get("skill_id") or f"sk-{self.kind}")
        self.enabled: bool = bool(self.spec.get("enabled", True))
        self.version: int = int(self.spec.get("version", 1))
        self.hyperparams: Dict[str, Any] = dict(self.spec.get("hyperparams") or {})
        self.options: Dict[str, Any] = dict(options or {})
        self.stats: Dict[str, Any] = {
            "total": 0,
            "success": 0,
            "reward": 0.0,
            "latency_ms": 0.0,
        }
        self.last_error: Optional[str] = None

    @abstractmethod
    def propose(
        self,
        perception: Perception,
        mind: Any,
        existing: Optional[List[Proposal]] = None,
    ) -> Optional[Proposal]:
        """[ru] Предложить действие или вернуть None."""
        ...

    def modulate(self, proposals: List[Proposal], perception: Perception, mind: Any) -> List[Proposal]:
        """[ru] Необязательная модуляция чужих предложений (эмоции)."""
        return proposals

    def record_outcome(self, result: ActionResult) -> None:
        self.stats["total"] += 1
        self.stats["reward"] += float(result.reward)
        self.stats["latency_ms"] += float(result.latency_ms)
        if result.success:
            self.stats["success"] += 1

    def success_rate(self) -> float:
        total = int(self.stats.get("total", 0))
        return float(self.stats.get("success", 0)) / total if total else 0.0

    def reset(self) -> None:
        """[ru] Сбросить рантайм-состояние, сохранив обученную статистику."""
        return None

    def snapshot(self) -> Dict[str, Any]:
        return {
            "skill_id": self.skill_id,
            "kind": self.kind,
            "version": self.version,
            "enabled": self.enabled,
            "stats": dict(self.stats),
            "hyperparams": dict(self.hyperparams),
        }
