# agi_evolution/cognition/instincts/skill.py
"""
[ru] Инстинктивный скил: распознавание ситуации и поведенческий паттерн.
[en] Instinct skill: situation recognition and a behavioural pattern.

Functionally equivalent to the legacy InstinctModule's similarity logic, but
with stable rule ids, explicit tolerance and real outcome feedback.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from agi_evolution.domain.values.action import Action, Perception, Proposal
from agi_evolution.cognition.base import Skill


class InstinctSkill(Skill):
    kind = "instinct"

    def __init__(self, spec, genome, **options):
        super().__init__(spec, genome, **options)
        self.pattern_stats: Dict[str, Dict[str, float]] = {}

    def _patterns(self) -> List[Dict[str, Any]]:
        patterns = self.spec.get("patterns")
        if isinstance(patterns, list):
            return patterns
        return list(self.genome.get("instinct_patterns", []) or [])

    @staticmethod
    def _value_match(actual: Any, expected: Any, tolerance: float) -> float:
        if isinstance(expected, str):
            return 1.0 if str(actual) == expected else 0.0
        if isinstance(expected, (list, tuple, set)):
            return 1.0 if actual in expected else 0.0
        try:
            av = float(actual)
            ev = float(expected)
        except (TypeError, ValueError):
            return 0.0
        if tolerance <= 0:
            return 1.0 if av == ev else 0.0
        return max(0.0, 1.0 - abs(av - ev) / tolerance)

    def _success_rate(self, pattern_id: str) -> float:
        stats = self.pattern_stats.get(pattern_id)
        if not stats or stats["total"] <= 0:
            return 0.5
        return stats["success"] / stats["total"]

    def propose(self, perception: Perception, mind: Any, existing=None) -> Optional[Proposal]:
        best: Optional[Proposal] = None
        context = perception.context
        for pattern in self._patterns():
            signals = pattern.get("signals") or {}
            if not signals:
                continue
            tolerance = float(pattern.get("tolerance", self.hyperparams.get("tolerance", 0.3)))
            parts = [
                self._value_match(perception.get(key, 0.0), expected, tolerance)
                for key, expected in signals.items()
            ]
            similarity = sum(parts) / len(parts)
            if similarity <= 0.0:
                continue
            pattern_id = str(pattern.get("id") or "unknown")
            priority = float(pattern.get("priority", 1.0)) * (0.5 + 0.5 * self._success_rate(pattern_id))
            min_score = float(pattern.get("min_score", self.hyperparams.get("min_score", 0.3)))
            if similarity * priority < min_score:
                continue
            action_kind = str(pattern.get("action", "wait"))
            if action_kind in ("flee", "run_away", "avoid", "retreat", "move_backward"):
                target = context.get("threat_position") or context.get("source_position")
            else:
                target = context.get("food_position") or context.get("nearby_position")
            proposal = Proposal(
                skill_id=self.skill_id,
                level=self.kind,
                action=Action(
                    kind=action_kind,
                    target=target,
                    params=dict(pattern.get("params") or {}),
                ),
                priority=priority,
                confidence=similarity,
                latency_ms=0.6,
                risk=0.1,
                rule_id=pattern_id,
                explanation={
                    "similarity": round(similarity, 4),
                    "signals": signals,
                    "min_score": min_score,
                },
            )
            if best is None or proposal.score() > best.score():
                best = proposal
        return best

    def record_outcome(self, result) -> None:
        super().record_outcome(result)
        pattern_id = result.rule_id or "unknown"
        stats = self.pattern_stats.setdefault(pattern_id, {"total": 0.0, "success": 0.0})
        stats["total"] += 1.0
        stats["success"] += 1.0 if result.success else 0.0
