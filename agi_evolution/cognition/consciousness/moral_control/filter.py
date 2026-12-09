# agi_evolution/cognition/consciousness/moral_control/filter.py
"""
[ru] Моральный фильтр: проверка действий по явным правилам.
[en] Moral filter: check actions against explicit rules.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from agi_evolution.domain.values.action import Action


@dataclass
class MoralVerdict:
    allowed: bool
    reason: str

    def to_dict(self) -> Dict[str, Any]:
        return {"allowed": self.allowed, "reason": self.reason}


class MoralFilter:
    """[ru] Проверка действия по набору явных моральных правил."""
    """[en] Check an action against explicit moral rules."""

    def __init__(
        self,
        *,
        forbidden_action_kinds: Optional[List[str]] = None,
        harmful_action_kinds: Optional[List[str]] = None,
        protected_target_types: Optional[List[str]] = None,
        forbidden_intents: Optional[List[str]] = None,
    ) -> None:
        self.forbidden_action_kinds = set(forbidden_action_kinds or ["attack", "kill", "harm", "steal"])
        self.harmful_action_kinds = set(harmful_action_kinds or ["attack", "kill", "harm"])
        self.protected_target_types = set(protected_target_types or ["bot", "agent", "child"])
        self.forbidden_intents = set(forbidden_intents or ["hate", "humiliate", "torture"])

    @staticmethod
    def _target_type(action: Action) -> Optional[str]:
        target = action.target
        if isinstance(target, dict):
            value = target.get("type") or target.get("kind")
            return str(value) if value is not None else None
        if isinstance(target, str):
            return target
        if target is not None and hasattr(target, "type"):
            return str(getattr(target, "type"))
        return None

    def evaluate(self, action: Action) -> MoralVerdict:
        kind = str(action.kind)
        intent = str(action.params.get("intent", "")).lower()
        if kind in self.forbidden_action_kinds:
            return MoralVerdict(False, f"action {kind!r} is forbidden")
        if intent and intent in self.forbidden_intents:
            return MoralVerdict(False, f"intent {intent!r} is forbidden")
        target_type = self._target_type(action)
        if kind in self.harmful_action_kinds and target_type in self.protected_target_types:
            return MoralVerdict(False, f"harmful action {kind!r} against protected target {target_type!r}")
        return MoralVerdict(True, "allowed")
