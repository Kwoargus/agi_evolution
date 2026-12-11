# agi_evolution/cognition/predictor/skill.py
"""
[ru] Скил-предиктор инстинктов: выбирает действие нейросетью (FCFF), обученной
генетическим алгоритмом. Работает рядом с правиловым InstinctSkill (гибрид).
[en] Instinct predictor skill: chooses an action with an FCFF network trained by
a genetic algorithm. Coexists with the rule-based InstinctSkill (hybrid).

Pure cognition layer: it only reads the predictor stored in the genome.
"""

from __future__ import annotations

from typing import Any, Optional

from agi_evolution.domain.values.action import Action, Perception, Proposal
from agi_evolution.domain.entities.predictor import Predictor
from agi_evolution.cognition.base import Skill


class PredictorSkill(Skill):
    kind = "instinct"

    def __init__(self, spec, genome, **options):
        super().__init__(spec, genome, **options)
        raw = genome.get("predictor") if hasattr(genome, "get") else None
        self.predictor: Optional[Predictor] = Predictor.from_dict(raw) if raw else None

    def _target(self, kind: str, context: Any) -> Any:
        if not isinstance(context, dict):
            return None
        if kind in ("flee", "retreat", "run_away", "avoid", "move_backward"):
            return context.get("threat_position") or context.get("source_position")
        if kind == "approach":
            return (
                context.get("nearest_known_food")
                or context.get("food_position")
                or context.get("nearby_position")
            )
        if kind == "grab":
            return (
                context.get("food_position")
                or context.get("prey_position")
                or context.get("nearby_position")
            )
        return None

    def propose(self, perception: Perception, mind: Any, existing=None) -> Optional[Proposal]:
        if self.predictor is None or not self.predictor.enabled:
            return None
        result = self.predictor.predict(perception)
        if result is None:
            return None
        kind, confidence = result
        base = float(self.hyperparams.get("predictor_priority", 2.5))
        # [ru] Решающий инстинкт-предиктор: низкая задержка и высокая база
        #      приоритета, чтобы он выбирал действие. Рефлексы безопасности
        #      (бегство при угрозе) всё равно побеждают через safety-фильтр.
        # [en] The predictor is the deciding instinct: low latency and a high
        #      priority base so it picks the action. Safety reflexes (fleeing
        #      under threat) still win via the arbiter's safety filter.
        proposal = Proposal(
            skill_id=self.skill_id,
            level=self.kind,
            action=Action(kind=str(kind), target=self._target(str(kind), perception.context)),
            priority=base,
            confidence=max(0.5, float(confidence)),
            latency_ms=0.2,
            risk=0.1,
            rule_id="instinct:predictor",
            explanation={
                "action": kind,
                "confidence": round(float(confidence), 4),
                "layers": list(self.predictor.layers),
            },
        )
        return proposal
