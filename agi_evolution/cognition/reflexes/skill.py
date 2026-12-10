# agi_evolution/cognition/reflexes/skill.py
"""
[ru] Рефлекторный скил: пороговые правила «стимул -> реакция».
[en] Reflex skill: threshold rules "stimulus -> reaction".

Functionally equivalent to the legacy ReflexModule, but it produces the new
Proposal contract and records real outcomes.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from agi_evolution.domain.values.action import Action, Perception, Proposal
from agi_evolution.cognition.base import Skill


class ReflexSkill(Skill):
    kind = "reflex"

    def __init__(self, spec, genome, **options):
        super().__init__(spec, genome, **options)
        self.rule_stats: Dict[str, Dict[str, float]] = {}

    def _rules(self) -> List[Dict[str, Any]]:
        rules = self.spec.get("rules")
        if isinstance(rules, list):
            return rules
        return list(self.genome.get("reflex_rules", []) or [])

    @staticmethod
    def _numeric(value: Any) -> Optional[float]:
        if isinstance(value, bool):
            return 1.0 if value else 0.0
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, (list, tuple)) and value:
            numbers = [ReflexSkill._numeric(v) for v in value]
            numbers = [n for n in numbers if n is not None]
            return max(numbers) if numbers else None
        return None

    def propose(self, perception: Perception, mind: Any, existing=None) -> Optional[Proposal]:
        thresholds = dict(self.genome.get("reflex_thresholds", {}) or {})
        priorities = dict(self.genome.get("reflex_priorities", {}) or {})
        best: Optional[Proposal] = None

        for rule in sorted(self._rules(), key=lambda r: float(r.get("priority", 0.0)), reverse=True):
            action_kind = rule.get("action")
            if not action_kind:
                continue
            sense_type = rule.get("sense_type")
            signal_type = rule.get("signal_type") or rule.get("signal") or sense_type
            if signal_type in perception:
                value = perception.get(signal_type, 0.0)
            elif rule.get("signal_type") or rule.get("signal"):
                # [ru] Явно заданный сигнал отсутствует: не подменять его
                #      общим каналом (touch/hearing), иначе рефлекс ложно
                #      срабатывает на любой контакт.
                # [en] An explicit signal is absent: do not substitute the
                #      generic channel, or the reflex fires on any contact.
                value = 0.0
            else:
                value = perception.get(sense_type, 0.0)

            if isinstance(value, str):
                expected = rule.get("expected") or signal_type
                if expected and value != expected:
                    continue
                confidence = 1.0
            else:
                numeric = self._numeric(value)
                if numeric is None:
                    continue
                threshold = thresholds.get(
                    signal_type,
                    thresholds.get(
                        sense_type,
                        rule.get("signal_threshold", rule.get("threshold", 0.5)),
                    ),
                )
                try:
                    threshold = float(threshold)
                except (TypeError, ValueError):
                    threshold = 0.5
                if numeric <= threshold:
                    continue
                span = max(1.0 - threshold, 1e-6)
                confidence = min(1.0, 0.5 + 0.5 * (numeric - threshold) / span)

            priority = float(rule.get("priority", 1.0)) * float(priorities.get(action_kind, 1.0))
            context = perception.context if isinstance(perception.context, dict) else {}
            target_key = rule.get("target_key")
            if target_key:
                # [ru] Правило само указывает, откуда брать цель.
                # [en] The rule names the context key that holds the target.
                target = context.get(str(target_key))
            elif action_kind in ("flee", "run_away", "avoid", "retreat", "move_backward"):
                target = (
                    context.get("threat_position")
                    or context.get("source_position")
                    or context.get("sound_position")
                    or context.get("touch_position")
                    or context.get("nearby_position")
                )
            else:
                target = context.get("food_position") or context.get("nearby_position")
            proposal = Proposal(
                skill_id=self.skill_id,
                level=self.kind,
                action=Action(
                    kind=str(action_kind),
                    target=target,
                    params=dict(rule.get("params") or {}),
                ),
                priority=priority,
                confidence=confidence,
                latency_ms=0.2,
                risk=0.05,
                rule_id=rule.get("id"),
                explanation={
                    "signal": signal_type,
                    "value": value if isinstance(value, str) else round(float(value), 4),
                    "threshold": threshold if not isinstance(value, str) else None,
                },
            )
            if best is None or proposal.score() > best.score():
                best = proposal

        return best

    def record_outcome(self, result) -> None:
        super().record_outcome(result)
        rule_id = result.rule_id or "unknown"
        stats = self.rule_stats.setdefault(rule_id, {"total": 0.0, "success": 0.0})
        stats["total"] += 1.0
        stats["success"] += 1.0 if result.success else 0.0
