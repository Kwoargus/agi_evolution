# agi_evolution/knowledge/graphs/in_memory.py
"""
[ru] Локальный граф знаний: записи и поиск по пересечению токенов.
[en] Local knowledge graph: records and token-overlap retrieval.

This is a real deterministic implementation behind the KnowledgeProvider
port. It can be replaced by a database graph or a trained GAN predictor.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from agi_evolution.domain.values.action import Action, Perception


def _tokens(text: str) -> set:
    return {token for token in re.split(r"[^0-9a-zA-Zа-яА-ЯёЁ_]+", text.lower()) if len(token) > 2}


class InMemoryKnowledgeProvider:
    """
    [ru] Простой локальный граф знаний.
    [en] Simple local knowledge graph.
    """

    def __init__(
        self,
        entries: Optional[List[Dict[str, Any]]] = None,
        *,
        emotion_graph: Any = None,
    ) -> None:
        self.entries: List[Dict[str, Any]] = list(entries or [])
        # [ru] Двудольный граф «события -> эмоциональные реакции» (GraphRAG).
        # [en] Bipartite "events -> emotional reactions" graph (GraphRAG).
        self.emotion_graph = emotion_graph

    def add(self, task: str, action: str, *, tags: Optional[List[str]] = None, params: Optional[Dict[str, Any]] = None, score: float = 1.0) -> None:
        self.entries.append({
            "task": task,
            "tags": list(tags or []),
            "action": action,
            "params": dict(params or {}),
            "score": float(score),
        })

    def retrieve(self, task: str, perception: Perception, limit: int = 5) -> List[Dict[str, Any]]:
        task_tokens = _tokens(task)
        scored: List[Dict[str, Any]] = []
        for entry in self.entries:
            entry_tokens = _tokens(str(entry.get("task", ""))) | _tokens(" ".join(entry.get("tags", [])))
            overlap = len(task_tokens & entry_tokens)
            if overlap == 0 and task_tokens:
                continue
            score = float(entry.get("score", 1.0)) + overlap / max(len(task_tokens), 1)
            scored.append({**entry, "retrieval_score": round(score, 4)})
        scored.sort(key=lambda item: item["retrieval_score"], reverse=True)
        return scored[:max(1, int(limit))]

    def analogize(
        self,
        task: str,
        candidates: List[Dict[str, Any]],
        limit: int = 3,
    ) -> List[Dict[str, Any]]:
        task_tokens = _tokens(task)
        analogies: List[Dict[str, Any]] = []
        for candidate in candidates:
            candidate_tokens = _tokens(str(candidate.get("task", ""))) | _tokens(" ".join(candidate.get("tags", [])))
            shared = task_tokens & candidate_tokens
            structural = 1.0 + 0.1 * len(candidate.get("params", {}))
            similarity = float(candidate.get("retrieval_score", 1.0)) * structural
            analogies.append({
                "source": candidate,
                "similarity": round(similarity, 4),
                "mapping": {"shared_tokens": sorted(shared)},
                "action": candidate.get("action"),
                "params": dict(candidate.get("params") or {}),
            })
        analogies.sort(key=lambda item: item["similarity"], reverse=True)
        return analogies[:max(1, int(limit))]

    def predict(
        self,
        task: str,
        analogies: List[Dict[str, Any]],
        perception: Perception,
    ) -> Optional[Action]:
        if not analogies:
            return None
        best = analogies[0]
        action = best.get("action")
        if not action:
            return None
        params = dict(best.get("params") or {})
        params.setdefault("analogy_source", (best.get("source") or {}).get("task"))
        params.setdefault("similarity", best.get("similarity", 0.0))
        return Action(kind=str(action), params=params)


