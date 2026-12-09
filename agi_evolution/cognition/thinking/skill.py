# agi_evolution/cognition/thinking/skill.py
"""
[ru] Скил мышления: retrieval по знаниям, построение аналогий, выбор действия.
[en] Thinking skill: knowledge retrieval, analogy construction, action choice.

This is a deterministic functional pipeline. A GAN or a neural predictor can
later implement the same ``KnowledgeProvider`` protocol without changing Mind.
Thinking is activated only when lower levels do not provide a satisfactory
proposal.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from agi_evolution.domain.ports.knowledge import KnowledgeProvider

from agi_evolution.domain.values.action import Action, Perception, Proposal
from agi_evolution.cognition.base import Skill


class ThinkingSkill(Skill):
    kind = "thinking"

    def __init__(self, spec, genome, **options):
        super().__init__(spec, genome, **options)
        self.provider: Optional[KnowledgeProvider] = options.get("knowledge")
        self.last_trace: Dict[str, Any] = {}

    def propose(
        self,
        perception: Perception,
        mind: Any,
        existing: Optional[List[Proposal]] = None,
        force: bool = False,
    ) -> Optional[Proposal]:
        threshold = float(
            self.hyperparams.get(
                "activation_threshold",
                self.genome.get("thinking_threshold", 0.55),
            )
        )
        existing = existing or []
        best_existing = max((p.score() for p in existing), default=0.0)
        requires_planning = bool(perception.context.get("requires_planning"))
        if not force and existing and best_existing >= threshold and not requires_planning:
            self.last_trace = {
                "activated": False,
                "reason": "lower_levels_sufficient",
                "best_existing": round(best_existing, 4),
            }
            return None

        context = perception.context
        task = str(
            context.get("task")
            or context.get("goal")
            or perception.get("event_description")
            or "unknown"
        )
        limit = int(self.hyperparams.get("retrieval_limit", 5))
        analogy_limit = int(self.hyperparams.get("analogy_limit", 3))
        candidates = self.provider.retrieve(task, perception, limit=limit) if self.provider else []
        analogies = self.provider.analogize(task, candidates, limit=analogy_limit) if self.provider else []
        action = self.provider.predict(task, analogies, perception) if self.provider else None
        if action is None:
            action = Action(kind="investigate", params={"reason": "no_applicable_knowledge", "task": task})
            confidence = 0.35
        else:
            confidence = min(1.0, 0.45 + 0.1 * len(analogies))

        self.last_trace = {
            "activated": True,
            "task": task,
            "candidates": [c.get("task") for c in candidates],
            "analogies": [
                {
                    "source": (a.get("source") or {}).get("task"),
                    "similarity": a.get("similarity"),
                    "mapping": a.get("mapping"),
                }
                for a in analogies
            ],
            "action": action.kind,
            "forced": bool(force),
            "best_existing": round(best_existing, 4),
        }
        intellectual = float(self.genome.get("intellectual_level", 1.0))
        priority = min(1.2, 0.55 + 0.1 * max(0.0, intellectual))
        return Proposal(
            skill_id=self.skill_id,
            level=self.kind,
            action=action,
            priority=priority,
            confidence=confidence,
            latency_ms=5.0,
            risk=0.2,
            rule_id="thinking:retrieval_analogy",
            explanation=self.last_trace,
        )

    def reset(self) -> None:
        self.last_trace = {}
