# agi_evolution/domain/values/action.py
"""
[ru] Базовые контракты действий, предложений и результатов.
[en] Core action, proposal and result contracts.

This module is dependency-free on purpose: both Mind and Body use these
types, so it must not import pygame, torch, sentence_transformers or any
legacy AGI module.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Protocol, Tuple


class Perception(dict):
    """
    [ru] Словарь сенсорных данных с удобными свойствами.
    [en] Sensory dictionary with convenience properties.

    Skills receive a Perception and read signals through ``get`` / ``[]``.
    Standard keys produced by GridBody:
      vision, smell, sound, hearing, touch,
      loud_sound, food_smell, predator_smell, predator_vision,
      prey_vision, prey_adjacent, goal_vision, goal_adjacent, goal_priority,
      goal_reached, fire_temperature, touch_heat, images, image, voices,
      health_ratio, hunger, food_inventory, threat, novelty, event_description,
      context, external_signals
    """

    @property
    def context(self) -> Dict[str, Any]:
        value = self.get("context")
        return value if isinstance(value, dict) else {}

    @property
    def position(self) -> Optional[Tuple[float, float]]:
        value = self.get("position")
        if isinstance(value, (tuple, list)) and len(value) == 2:
            return float(value[0]), float(value[1])
        return None

    def signal(self, key: str, default: float = 0.0) -> float:
        """[ru] Числовой сигнал с безопасным приведением."""
        value = self.get(key, default)
        try:
            return float(value)
        except (TypeError, ValueError):
            return float(default)


@dataclass(frozen=True)
class Action:
    """
    [ru] Абстрактное действие, сформированное уровнем психики.
    [en] Abstract action produced by a psyche level.
    """

    kind: str
    target: Any = None
    params: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "kind": self.kind,
            "target": self.target if isinstance(self.target, (str, int, float, type(None))) else str(self.target),
            "params": dict(self.params),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Action":
        return cls(
            kind=data.get("kind", "wait"),
            target=data.get("target"),
            params=dict(data.get("params") or {}),
        )


@dataclass
class Proposal:
    """
    [ru] Предложение уровня: что сделать, насколько уверенно и быстро.
    [en] A level proposal: what to do, with confidence and latency.
    """

    skill_id: str
    level: str
    action: Action
    priority: float = 1.0
    confidence: float = 1.0
    latency_ms: float = 0.0
    risk: float = 0.0
    penalty: float = 0.0
    rule_id: Optional[str] = None
    explanation: Dict[str, Any] = field(default_factory=dict)

    def score(self) -> float:
        """
        [ru] Оценка предложения. Риск и задержка штрафуются. Штраф penalty —
             последствия недавних неудач этого же правила: правило, которое
             только что не сработало, не может вечно перебивать остальные.
        [en] Proposal score. Risk and latency are penalized. The penalty term
             carries recent failures of the same rule, so a rule that just
             failed cannot outvote the others forever.
        """
        priority = max(float(self.priority), 1e-6)
        confidence = max(float(self.confidence), 1e-6)
        risk = min(max(float(self.risk), 0.0), 1.0)
        latency = max(float(self.latency_ms), 0.1)
        penalty = max(float(self.penalty), 0.0)
        return priority * confidence * (1.0 - risk) / latency / (1.0 + penalty)

    def copy_with(self, **changes: Any) -> "Proposal":
        data = {
            "skill_id": self.skill_id,
            "level": self.level,
            "action": self.action,
            "priority": self.priority,
            "confidence": self.confidence,
            "latency_ms": self.latency_ms,
            "risk": self.risk,
            "penalty": self.penalty,
            "rule_id": self.rule_id,
            "explanation": dict(self.explanation),
        }
        data.update(changes)
        return Proposal(**data)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "skill_id": self.skill_id,
            "level": self.level,
            "action": self.action.to_dict(),
            "priority": self.priority,
            "confidence": self.confidence,
            "latency_ms": self.latency_ms,
            "risk": self.risk,
            "penalty": self.penalty,
            "rule_id": self.rule_id,
            "explanation": dict(self.explanation),
            "score": self.score(),
        }


@dataclass
class Decision:
    """
    [ru] Решение арбитра: выбранное действие и его происхождение.
    [en] Arbiter decision: chosen action and its origin.
    """

    action: Action
    source_level: str = "none"
    skill_id: Optional[str] = None
    rule_id: Optional[str] = None
    reason: str = ""
    score: float = 0.0
    vetoed: bool = False
    alternatives: List[Proposal] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "action": self.action.to_dict(),
            "source_level": self.source_level,
            "skill_id": self.skill_id,
            "rule_id": self.rule_id,
            "reason": self.reason,
            "score": self.score,
            "vetoed": self.vetoed,
            "alternatives": [p.to_dict() for p in self.alternatives],
        }


@dataclass(frozen=True)
class EffectorCommand:
    """
    [ru] Конкретная команда телу (эфферентный примитив).
    [en] A concrete command to the body (efferent primitive).
    """

    effector: str
    op: str
    value: Any = None
    params: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "effector": self.effector,
            "op": self.op,
            "value": self.value,
            "params": dict(self.params),
        }


@dataclass
class ActionResult:
    """
    [ru] Реальный результат исполнения действия в теле и мире.
    [en] Real outcome of executing an action in the body and world.
    """

    action: Action
    success: bool
    reward: float = 0.0
    reason: str = ""
    latency_ms: float = 0.0
    skill_id: Optional[str] = None
    rule_id: Optional[str] = None
    effects: Dict[str, Any] = field(default_factory=dict)
    commands: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "action": self.action.to_dict(),
            "success": bool(self.success),
            "reward": float(self.reward),
            "reason": self.reason,
            "latency_ms": float(self.latency_ms),
            "skill_id": self.skill_id,
            "rule_id": self.rule_id,
            "effects": dict(self.effects),
            "commands": list(self.commands),
        }


class ActionSchema(Protocol):
    """
    [ru] Схема разворачивания абстрактного действия в команды тела.
    [en] Schema that expands an abstract action into body commands.
    """

    kind: str
    aliases: Tuple[str, ...]

    def can_execute(self, action: Action, body: Any) -> bool:
        ...

    def expand(self, action: Action, body: Any) -> List[EffectorCommand]:
        ...

    def reward(self, action: Action, success: bool, body: Any) -> float:
        ...


class ActionRegistry:
    """
    [ru] Реестр действий. Один и тот же словарь для всех уровней психики.
    [en] Action registry. One shared vocabulary for all psyche levels.
    """

    def __init__(self) -> None:
        self._schemas: Dict[str, ActionSchema] = {}

    def register(self, schema: ActionSchema) -> None:
        self._schemas[schema.kind] = schema
        for alias in getattr(schema, "aliases", ()):  # pragma: no cover - simple alias loop
            self._schemas[alias] = schema

    def resolve(self, action_or_kind: Any) -> Optional[ActionSchema]:
        kind = action_or_kind.kind if isinstance(action_or_kind, Action) else str(action_or_kind)
        return self._schemas.get(kind)

    def kinds(self) -> List[str]:
        return sorted(self._schemas)

    def __contains__(self, action_or_kind: Any) -> bool:
        return self.resolve(action_or_kind) is not None
