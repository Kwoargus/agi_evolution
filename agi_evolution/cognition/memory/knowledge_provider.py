# agi_evolution/cognition/memory/knowledge_provider.py
"""
[ru] Источник знаний для мышления поверх памяти карты.
[en] Knowledge provider for thinking, backed by map memory.

Implements the domain ``KnowledgeProvider`` port: retrieval and analogy simply
rank known objects from the bot's own map memory, and prediction returns an
"approach" action towards the nearest one.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from agi_evolution.domain.values.action import Action, Perception
from agi_evolution.cognition.memory.map_memory import MapMemory


class MemoryKnowledgeProvider:
    """[ru] Знания из собственной памяти карты (без внешней БД)."""
    """[en] Knowledge from the bot's own map memory (no external DB)."""

    #: kinds worth navigating to, in a stable order
    _KINDS = ("food", "prey", "shelter")

    def __init__(self, memory: Optional[MapMemory] = None) -> None:
        self.memory = memory or MapMemory()

    def _position(self, perception: Perception) -> tuple:
        value = perception.get("position") if hasattr(perception, "get") else None
        if isinstance(value, (tuple, list)) and len(value) == 2:
            try:
                return float(value[0]), float(value[1])
            except (TypeError, ValueError):
                pass
        return 0.0, 0.0

    def retrieve(self, task: str, perception: Perception, limit: int = 5) -> List[Dict[str, Any]]:
        x, z = self._position(perception)
        candidates: List[Dict[str, Any]] = []
        for kind in self._KINDS:
            near = self.memory.nearest(kind, x, z)
            if near is None:
                continue
            cx, cz, dist = near
            candidates.append(
                {
                    "task": f"reach {kind}",
                    "kind": kind,
                    "position": (cx, cz),
                    "distance": dist,
                }
            )
        candidates.sort(key=lambda item: item["distance"])
        return candidates[: max(1, int(limit))]

    def analogize(
        self,
        task: str,
        candidates: List[Dict[str, Any]],
        limit: int = 3,
    ) -> List[Dict[str, Any]]:
        result = []
        for candidate in candidates[: max(1, int(limit))]:
            mapped = dict(candidate)
            # [ru] Прямое тождественное отображение: «идти к объекту» похоже
            #      на саму задачу.
            # [en] Identity mapping: "go to the object" matches the task itself.
            mapped["similarity"] = 1.0
            result.append(mapped)
        return result

    def predict(
        self,
        task: str,
        analogies: List[Dict[str, Any]],
        perception: Perception,
    ) -> Optional[Action]:
        if not analogies:
            return None
        best = min(analogies, key=lambda item: item.get("distance", 1e9))
        position = best.get("position")
        if not position:
            return None
        return Action(kind="approach", target=(float(position[0]), float(position[1])))
