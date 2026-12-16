# agi_evolution/cognition/consciousness/skill.py
"""
[ru] Скил сознания: фильтр релевантности, моральное вето и контроль решения.
[en] Consciousness skill: relevance filter, moral veto and decision control.

Consciousness is a dispatcher, not a sixth action generator. It filters
proposals, checks moral principles and authorizes or blocks the final choice.
This is a functional control layer, not a claim of subjective experience.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from agi_evolution.domain.values.action import Decision, Perception, Proposal
from agi_evolution.cognition.base import Skill
from agi_evolution.cognition.consciousness.moral_control import MoralFilter


class ConsciousnessSkill(Skill):
    kind = "consciousness"
    observes_all = True

    def __init__(self, spec, genome, **options):
        super().__init__(spec, genome, **options)
        self.moral_filter: MoralFilter = options.get("moral_filter") or MoralFilter(
            forbidden_action_kinds=self.hyperparams.get("forbidden_action_kinds"),
            harmful_action_kinds=self.hyperparams.get("harmful_action_kinds"),
            protected_target_types=self.hyperparams.get("protected_target_types"),
            forbidden_intents=self.hyperparams.get("forbidden_intents"),
        )
        self.last_filtered: List[Proposal] = []
        self.last_vetoes: List[Dict[str, Any]] = []

    def propose(self, perception: Perception, mind: Any, existing=None) -> Optional[Proposal]:
        # Consciousness selects and authorizes; it does not invent actions.
        return None

    def filter(self, proposals: List[Proposal], perception: Perception, mind: Any) -> List[Proposal]:
        min_confidence = float(self.hyperparams.get("min_confidence", 0.05))
        max_risk = float(self.hyperparams.get("max_risk", 0.95))
        max_proposals = int(self.hyperparams.get("max_proposals", 32))

        deduped: Dict[Any, Proposal] = {}
        for proposal in proposals:
            if proposal.confidence < min_confidence or proposal.risk > max_risk:
                continue
            key = (proposal.action.kind, str(proposal.action.target))
            current = deduped.get(key)
            if current is None or proposal.score() > current.score():
                deduped[key] = proposal
        result = sorted(deduped.values(), key=lambda p: p.score(), reverse=True)[:max_proposals]
        self.last_filtered = result
        return result

    def allows(self, proposal: Proposal, perception: Perception, mind: Any) -> bool:
        verdict = self.moral_filter.evaluate(proposal.action)
        if not verdict.allowed:
            self.last_vetoes.append({
                "skill_id": proposal.skill_id,
                "action": proposal.action.kind,
                "reason": verdict.reason,
            })
            return False
        # Feasibility / relevance check: do not share or eat food that does not exist.
        if proposal.action.kind in ("share_food", "eat"):
            food = 0
            if hasattr(mind, "genome"):
                food = int(mind.genome.get("food_reserve", 0) or 0)
            body = getattr(mind, "body", None)
            if body is not None:
                food = int(getattr(body, "food_reserve", food) or food)
                fruits = int(getattr(body, "fruits", 0) or 0)
                meat = int(getattr(body, "meat", 0) or 0)
                food = max(food, fruits + meat)
            sheltered = bool(perception.get("in_shelter", 0.0))
            if not sheltered and body is not None:
                try:
                    sheltered = bool(body._in_shelter())
                except Exception:  # pragma: no cover - defensive
                    sheltered = False
            # [ru] В жилище запаса еды нет, но припас там бесконечный: есть
            #      можно и с пустым инвентарём — это способ восстановиться.
            # [en] A shelter holds no inventory, but its stock is unlimited: the
            #      bot may eat with an empty inventory — that is how it recovers.
            if proposal.action.kind == "eat" and sheltered:
                return True
            if food <= 0:
                self.last_vetoes.append({
                    "skill_id": proposal.skill_id,
                    "action": proposal.action.kind,
                    "reason": "no food reserve",
                })
                return False
        return True

    def authorize(self, decision: Decision, perception: Perception, mind: Any) -> bool:
        if decision.vetoed:
            return False
        if decision.action.kind == "wait" and decision.source_level == "none":
            return True
        proposal = Proposal(
            skill_id=decision.skill_id or "consciousness",
            level=decision.source_level,
            action=decision.action,
            priority=1.0,
            confidence=1.0,
            latency_ms=1.0,
            risk=0.0,
        )
        return self.allows(proposal, perception, mind)

    def filter_signals(self, perception: Perception) -> Perception:
        """[ru] Оставить только релевантные сигналы для отчёта/обучения."""
        keys = self.hyperparams.get("relevant_signals")
        if not keys:
            return perception
        return Perception({key: perception[key] for key in keys if key in perception})

    def reset(self) -> None:
        self.last_filtered = []
        self.last_vetoes = []

    def record_outcome(self, result) -> None:
        super().record_outcome(result)
        if not result.success:
            self.last_vetoes.append({
                "action": result.action.kind,
                "reason": f"execution failed: {result.reason}",
            })
