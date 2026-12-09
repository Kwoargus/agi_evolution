# agi_evolution/domain/values/experience.py
"""
[ru] Журнал реальных исходов действий.
[en] Journal of real action outcomes.

Outcomes are appended only after the body has executed a decision. This is
the feedback path used by skills and by the repository.
"""

from __future__ import annotations

from collections import deque
from typing import Any, Deque, Dict, Iterable, List, Optional

from agi_evolution.domain.values.action import ActionResult


class OutcomeLog:
    """[ru] Ограниченный журнал исходов с агрегированной статистикой."""
    """[en] Bounded outcome log with aggregate statistics."""

    def __init__(self, maxlen: int = 10000) -> None:
        self.maxlen = max(1, int(maxlen))
        self._items: Deque[Dict[str, Any]] = deque(maxlen=self.maxlen)

    def append(
        self,
        result: ActionResult,
        *,
        scenario: Optional[str] = None,
        step: Optional[int] = None,
        bot_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        record = result.to_dict()
        record["scenario"] = scenario
        record["step"] = step
        record["bot_id"] = bot_id
        self._items.append(record)
        return record

    def extend(self, results: Iterable[ActionResult], **kwargs: Any) -> None:
        for result in results:
            self.append(result, **kwargs)

    def recent(self, limit: int = 20) -> List[Dict[str, Any]]:
        if limit <= 0:
            return []
        return list(self._items)[-limit:]

    def all(self) -> List[Dict[str, Any]]:
        return list(self._items)

    def clear(self) -> None:
        self._items.clear()

    def stats(self) -> Dict[str, Any]:
        total = len(self._items)
        success = sum(1 for item in self._items if item.get("success"))
        reward = sum(float(item.get("reward", 0.0)) for item in self._items)
        by_action: Dict[str, Dict[str, float]] = {}
        by_skill: Dict[str, Dict[str, float]] = {}
        for item in self._items:
            action = str(item.get("action", {}).get("kind", "unknown"))
            skill = str(item.get("skill_id") or "none")
            for bucket, key in ((by_action, action), (by_skill, skill)):
                entry = bucket.setdefault(key, {"total": 0.0, "success": 0.0, "reward": 0.0})
                entry["total"] += 1.0
                entry["success"] += 1.0 if item.get("success") else 0.0
                entry["reward"] += float(item.get("reward", 0.0))
        return {
            "total": total,
            "success": success,
            "success_rate": success / total if total else 0.0,
            "reward": reward,
            "by_action": by_action,
            "by_skill": by_skill,
        }

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self):
        return iter(self._items)
