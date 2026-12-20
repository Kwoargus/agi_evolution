# agi_evolution/cognition/instincts/skill.py
"""
[ru] Инстинктивный скил: распознавание ситуации и поведенческий паттерн.
[en] Instinct skill: situation recognition and a behavioural pattern.

A pattern is a *complex* of signals across several sensory channels. Two forms
are supported (both may coexist):
  * legacy ``signals``: {signal: expected} matched with a tolerance (fuzzy);
  * ``conditions``: a list of {signal, op, value, weight} predicates (logical
    AND by default) that can be required to hold for ``repeat`` consecutive
    steps (temporal integration).

Functionally equivalent to the legacy InstinctModule, but it produces the new
Proposal contract and records real outcomes. This module is pure cognition:
standard library only.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from agi_evolution.domain.values.action import Action, Perception, Proposal
from agi_evolution.cognition.base import Skill

# Actions that should be directed away from a threat/source.
_AVOID_ACTIONS = ("flee", "run_away", "avoid", "retreat", "move_backward")

_OPS = (">", "<", ">=", "<=", "==")


class InstinctSkill(Skill):
    kind = "instinct"

    def __init__(self, spec, genome, **options):
        super().__init__(spec, genome, **options)
        self.pattern_stats: Dict[str, Dict[str, float]] = {}
        # [ru] Сколько шагов подряд комплекс условий держится (для repeat).
        # [en] Consecutive steps a condition complex has held (for repeat).
        self._streak: Dict[str, int] = {}

    def _patterns(self) -> List[Dict[str, Any]]:
        patterns = self.spec.get("patterns")
        if isinstance(patterns, list):
            return patterns
        return list(self.genome.get("instinct_patterns", []) or [])

    # ------------------------------------------------------------- evaluation
    @staticmethod
    def _fuzzy(actual: Any, expected: Any, tolerance: float) -> float:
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

    @staticmethod
    def _compare(actual: Any, op: str, expected: Any) -> float:
        if op in ("in", "one_of"):
            try:
                return 1.0 if actual in expected else 0.0
            except TypeError:
                return 0.0
        try:
            av = float(actual)
            ev = float(expected)
        except (TypeError, ValueError):
            return 0.0
        if op == ">":
            return 1.0 if av > ev else 0.0
        if op == "<":
            return 1.0 if av < ev else 0.0
        if op == ">=":
            return 1.0 if av >= ev else 0.0
        if op == "<=":
            return 1.0 if av <= ev else 0.0
        if op == "==":
            return 1.0 if av == ev else 0.0
        return 0.0

    def _match_conditions(self, perception: Perception, pattern: Dict[str, Any]) -> Optional[float]:
        """[ru] Степень соответствия комплекса (взвешенное среднее) или None,
        если комплекс не применим."""
        """[en] Complex match ratio (weighted mean) or None if not applicable."""
        conditions = pattern.get("conditions")
        if isinstance(conditions, list) and conditions:
            total = 0.0
            weight_sum = 0.0
            for cond in conditions:
                if not isinstance(cond, dict):
                    continue
                weight = float(cond.get("weight", 1.0) or 1.0)
                signal = str(cond.get("signal"))
                actual = perception.get(signal, 0.0)
                op = str(cond.get("op", ">"))
                expected = cond.get("value", cond.get("expected", 1.0))
                total += weight * self._compare(actual, op, expected)
                weight_sum += weight
            return total / weight_sum if weight_sum > 0 else 0.0
        signals = pattern.get("signals") or {}
        if not signals:
            return None
        tolerance = float(pattern.get("tolerance", self.hyperparams.get("tolerance", 0.3)))
        parts = [
            self._fuzzy(perception.get(key, 0.0), expected, tolerance)
            for key, expected in signals.items()
        ]
        if not parts:
            return None
        # [ru] Комплекс — это пересечение сигналов: если хотя бы один сигнал
        #      не попал в допуск, весь комплекс не сработал. Среднее позволяло
        #      одному «сильному» сигналу перевесить полностью отсутствующий
        #      (например, in-predator-low-health срабатывал без запаха хищника
        #      при одном низком здоровье).
        # [en] A complex is an intersection of signals: if any signal misses the
        #      tolerance, the whole complex does not fire. The mean let one
        #      "strong" signal outweigh a completely absent one (e.g.
        #      in-predator-low-health fired with no predator smell just from
        #      low health).
        return min(parts)

    # ------------------------------------------------------------------ propose
    def propose(self, perception: Perception, mind: Any, existing=None) -> Optional[Proposal]:
        best: Optional[Proposal] = None
        context = perception.context
        for pattern in self._patterns():
            pattern_id = str(pattern.get("id") or "unknown")
            similarity = self._match_conditions(perception, pattern)
            if similarity is None:
                continue

            min_score = float(pattern.get("min_score", self.hyperparams.get("min_score", 0.3)))
            matched = similarity >= min_score

            # [ru] Временная интеграция: комплекс должен держаться repeat шагов.
            # [en] Temporal integration: the complex must hold for repeat steps.
            repeat = max(1, int(pattern.get("repeat", 1) or 1))
            if matched:
                self._streak[pattern_id] = self._streak.get(pattern_id, 0) + 1
            else:
                self._streak[pattern_id] = 0
            if self._streak.get(pattern_id, 0) < repeat:
                continue

            priority = float(pattern.get("priority", 1.0)) * (
                0.5 + 0.5 * self._success_rate(pattern_id)
            )

            action_kind = str(pattern.get("action", "wait"))
            target_key = pattern.get("target_key")
            if target_key:
                target = context.get(str(target_key))
            elif action_kind in _AVOID_ACTIONS:
                target = context.get("threat_position") or context.get("source_position")
            else:
                target = context.get("food_position") or context.get("nearby_position")
            # [ru] Если паттерн целится в известную точку, а её нет — не срабатываем.
            # [en] A pattern aiming at a known point stays silent if it is absent.
            if target_key and target is None:
                continue
            proposal = Proposal(
                skill_id=self.skill_id,
                level=self.kind,
                action=Action(
                    kind=action_kind,
                    target=target,
                    params=dict(pattern.get("params") or {}),
                ),
                priority=priority,
                confidence=min(1.0, similarity),
                # [ru] Задержка паттерна: сложные комплексы медленнее, быстрые
                #      спасательные (спрятаться) задают latency_ms сами, чтобы
                #      успеть раньше рефлексов.
                # [en] Pattern latency: deliberate complexes are slow, quick
                #      rescue complexes (hiding) declare latency_ms themselves
                #      to act before reflexes.
                latency_ms=float(pattern.get("latency_ms", 0.6)),
                risk=0.1,
                rule_id=pattern_id,
                explanation={
                    "similarity": round(similarity, 4),
                    "streak": self._streak.get(pattern_id, 0),
                    "repeat": repeat,
                    "min_score": min_score,
                },
            )
            if best is None or proposal.score() > best.score():
                best = proposal
        return best

    def _success_rate(self, pattern_id: str) -> float:
        stats = self.pattern_stats.get(pattern_id)
        if not stats or stats["total"] <= 0:
            return 0.5
        return stats["success"] / stats["total"]

    def reset(self) -> None:
        self._streak = {}

    def record_outcome(self, result) -> None:
        super().record_outcome(result)
        pattern_id = result.rule_id or "unknown"
        stats = self.pattern_stats.setdefault(pattern_id, {"total": 0.0, "success": 0.0})
        stats["total"] += 1.0
        stats["success"] += 1.0 if result.success else 0.0
