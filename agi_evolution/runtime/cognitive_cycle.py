# agi_evolution/runtime/cognitive_cycle.py
"""
[ru] Психика бота: пять уровней, арбитраж, исполнение и обратная связь.
[en] Bot psyche: five levels, arbitration, execution and feedback.

Mind owns skills, the action registry, the executor and the outcome log.
It does not know how the body is built and does not render anything.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from agi_evolution.domain.values.action import Action, Decision, Perception, Proposal
from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.runtime.action_executor import Executor
from agi_evolution.domain.values.experience import OutcomeLog
from agi_evolution.cognition import Skill, build_skills


@dataclass
class MindConfig:
    safety_priority: float = 0.85
    max_proposals: int = 64
    memory_size: int = 5000
    thinking_on_veto: bool = True


class Mind:
    """[ru] Координатор уровней психики."""
    """[en] Coordinator of psyche levels."""

    def __init__(
        self,
        genome: BotGenome,
        *,
        skills: Optional[Dict[str, Skill]] = None,
        executor: Optional[Executor] = None,
        outcomes: Optional[OutcomeLog] = None,
        config: Optional[MindConfig] = None,
        body: Any = None,
        knowledge: Any = None,
        moral_filter: Any = None,
    ) -> None:
        self.genome = genome
        self.body = body
        self.config = config or MindConfig()
        self.skills: Dict[str, Skill] = skills if skills is not None else build_skills(
            genome,
            knowledge=knowledge,
            moral_filter=moral_filter,
        )
        self.executor = executor or Executor()
        self.outcomes = outcomes or OutcomeLog()
        self.memory: deque = deque(maxlen=max(1, self.config.memory_size))
        self.last_proposals: List[Proposal] = []
        self.last_decision: Optional[Decision] = None
        self.last_perception: Optional[Perception] = None
        self.step_count = 0

    # ------------------------------------------------------------------ lookup
    def skills_by_kind(self, kind: str) -> List[Skill]:
        return [skill for skill in self.skills.values() if skill.kind == kind and skill.enabled]

    def skill(self, kind: str) -> Optional[Skill]:
        skills = self.skills_by_kind(kind)
        return skills[0] if skills else None

    def add_skill(self, skill: Skill) -> None:
        self.skills[skill.skill_id] = skill

    def remove_skill(self, skill_id: str) -> bool:
        return self.skills.pop(skill_id, None) is not None

    # ------------------------------------------------------------------ decide
    def _collect_proposals(self, perception: Perception) -> List[Proposal]:
        proposals: List[Proposal] = []
        for skill in self.skills.values():
            if not skill.enabled or skill.kind in ("thinking", "consciousness"):
                continue
            try:
                proposal = skill.propose(perception, self, existing=proposals)
            except Exception as exc:  # pragma: no cover - defensive
                skill.last_error = f"{type(exc).__name__}: {exc}"
                continue
            if proposal is not None:
                proposals.append(proposal)
        return proposals

    def _modulate(self, proposals: List[Proposal], perception: Perception) -> List[Proposal]:
        result = proposals
        for skill in self.skills_by_kind("emotion"):
            try:
                result = skill.modulate(result, perception, self)
            except Exception as exc:  # pragma: no cover - defensive
                skill.last_error = f"{type(exc).__name__}: {exc}"
        return result

    def _think(
        self,
        perception: Perception,
        proposals: List[Proposal],
        *,
        force: bool = False,
    ) -> Optional[Proposal]:
        for skill in self.skills_by_kind("thinking"):
            try:
                return skill.propose(perception, self, existing=proposals, force=force)
            except Exception as exc:  # pragma: no cover - defensive
                skill.last_error = f"{type(exc).__name__}: {exc}"
        return None

    def _consciousness(self) -> Optional[Skill]:
        return self.skill("consciousness")

    def decide(self, perception: Perception, bot: Any = None) -> Decision:
        self.last_perception = perception
        self.step_count += 1

        proposals = self._collect_proposals(perception)
        proposals = self._modulate(proposals, perception)

        thinking_proposal = self._think(perception, proposals)
        if thinking_proposal is not None:
            proposals.append(thinking_proposal)

        consciousness = self._consciousness()
        if consciousness is not None and hasattr(consciousness, "filter"):
            proposals = consciousness.filter(proposals, perception, self)
        proposals = proposals[: max(1, self.config.max_proposals)]
        proposals.sort(key=lambda proposal: proposal.score(), reverse=True)
        self.last_proposals = proposals

        if not proposals:
            decision = Decision(
                action=Action("wait"),
                reason="no_proposal",
                alternatives=[],
            )
            self.last_decision = decision
            return decision

        threat = perception.signal("threat", 0.0)
        safety = [
            proposal for proposal in proposals
            if proposal.action.kind in ("flee", "run_away", "avoid", "retreat", "move_backward")
            and proposal.priority >= self.config.safety_priority
            and threat > 0.0
        ]
        candidates = safety or proposals

        authorized: List[Proposal] = []
        for proposal in candidates:
            if consciousness is not None and hasattr(consciousness, "allows"):
                if not consciousness.allows(proposal, perception, self):
                    continue
            authorized.append(proposal)

        if not authorized and self.config.thinking_on_veto:
            forced = self._think(perception, [], force=True)
            if forced is not None:
                allowed = True
                if consciousness is not None and hasattr(consciousness, "allows"):
                    allowed = consciousness.allows(forced, perception, self)
                if allowed:
                    authorized = [forced]
                    proposals.append(forced)

        if not authorized:
            vetoed = bool(self.last_proposals)
            decision = Decision(
                action=Action("wait"),
                reason="vetoed_or_no_authorized_proposal",
                vetoed=vetoed,
                alternatives=proposals,
            )
            self.last_decision = decision
            return decision

        best = authorized[0]
        decision = Decision(
            action=best.action,
            source_level=best.level,
            skill_id=best.skill_id,
            rule_id=best.rule_id,
            reason="best_authorized_score",
            score=best.score(),
            alternatives=[p for p in authorized[1:]],
        )
        if consciousness is not None and hasattr(consciousness, "authorize"):
            if not consciousness.authorize(decision, perception, self):
                decision.vetoed = True
                decision.reason = "consciousness_veto"
                decision.action = Action("wait")
        self.last_decision = decision
        return decision

    # ----------------------------------------------------------------- observe
    def observe(
        self,
        result,
        *,
        scenario: Optional[str] = None,
        step: Optional[int] = None,
        bot_id: Optional[str] = None,
    ) -> None:
        self.outcomes.append(result, scenario=scenario, step=step, bot_id=bot_id)
        self.memory.append({
            "step": step,
            "action": result.action.kind,
            "success": result.success,
            "reward": result.reward,
            "effects": dict(result.effects),
        })
        for skill in self.skills.values():
            if result.skill_id is None or result.skill_id == skill.skill_id or skill.observes_all:
                try:
                    skill.record_outcome(result)
                except Exception as exc:  # pragma: no cover - defensive
                    skill.last_error = f"{type(exc).__name__}: {exc}"

    def reset_runtime(self, *, full: bool = False) -> None:
        self.last_proposals = []
        self.last_decision = None
        self.last_perception = None
        self.step_count = 0
        for skill in self.skills.values():
            skill.reset()
        if full:
            self.memory.clear()
            self.outcomes.clear()

    def summary(self) -> Dict[str, Any]:
        return {
            "step_count": self.step_count,
            "skills": {
                skill.skill_id: {
                    "kind": skill.kind,
                    "enabled": skill.enabled,
                    "success_rate": round(skill.success_rate(), 4),
                    "stats": dict(skill.stats),
                    "last_error": skill.last_error,
                }
                for skill in self.skills.values()
            },
            "last_decision": self.last_decision.to_dict() if self.last_decision else None,
            "outcomes": self.outcomes.stats(),
        }
