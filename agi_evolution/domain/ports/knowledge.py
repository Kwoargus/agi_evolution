# agi_evolution/domain/ports/knowledge.py
"""
[ru] Порт источника знаний для мышления.
[en] Knowledge source port used by thinking.

Cognition depends on this protocol, not on a concrete graph implementation.
The in-memory graph lives in ``knowledge.graphs``; a GAN or neural predictor
can implement the same protocol later.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Protocol

from agi_evolution.domain.values.action import Action, Perception


class KnowledgeProvider(Protocol):
    """[ru] Источник знаний для мышления."""

    def retrieve(self, task: str, perception: Perception, limit: int = 5) -> List[Dict[str, Any]]:
        ...

    def analogize(
        self,
        task: str,
        candidates: List[Dict[str, Any]],
        limit: int = 3,
    ) -> List[Dict[str, Any]]:
        ...

    def predict(
        self,
        task: str,
        analogies: List[Dict[str, Any]],
        perception: Perception,
    ) -> Optional[Action]:
        ...
