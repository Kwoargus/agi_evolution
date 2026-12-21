# agi_evolution/domain/entities/knowledge_hypothesis.py
"""
[ru] Комбинации узлов графа знаний и гипотезы, построенные на их основе.

Модель переносит легаси-классы ``Combination`` и ``Hypothesis``:
  * комбинация — программа-объект из узлов, свойств и метаданных с
    детерминированным эмбеддингом;
  * гипотеза — предложение решения задачи с оценкой, статусом, результатами
    проверок и сериализацией.

Модуль чистый: только стандартная библиотека.
[en] Knowledge graph node combinations and hypotheses built on them.

Pure domain model: standard library only, no numpy/torch/DB imports.
"""

from __future__ import annotations

import copy
import math
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Iterable, List, Optional, Sequence

from agi_evolution.domain.entities.knowledge_graph import (
    EMBEDDING_DIM,
    KnowledgeNode,
    as_embedding,
    embed_text,
    stable_id,
)


def _as_list(value: Any) -> List[Any]:
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return list(value)
    return [value]


def _clean_list(values: Iterable[Any]) -> List[str]:
    result: List[str] = []
    seen = set()
    for value in values:
        clean = " ".join(str(value or "").split())
        if not clean:
            continue
        key = clean.lower()
        if key in seen:
            continue
        seen.add(key)
        result.append(clean)
    return result


def _normalize_vector(values: Optional[Sequence[float]]) -> List[float]:
    parsed = as_embedding(values)
    if not parsed or not any(parsed):
        return []
    norm = math.sqrt(sum(value * value for value in parsed))
    if norm <= 0.0:
        return []
    return [value / norm for value in parsed]


def _average_vectors(vectors: List[List[float]]) -> List[float]:
    usable = [vector for vector in vectors if vector]
    if not usable:
        return []
    dim = len(usable[0])
    usable = [vector for vector in usable if len(vector) == dim]
    if not usable:
        return []
    result = [0.0] * dim
    for vector in usable:
        for index, value in enumerate(vector):
            result[index] += float(value)
    return _normalize_vector(result)


def _as_node(value: Any) -> Optional[KnowledgeNode]:
    if isinstance(value, KnowledgeNode):
        return value
    if isinstance(value, dict):
        return KnowledgeNode.from_dict(value)
    return None


@dataclass
class Combination:
    """
    [ru] Комбинация узлов графа знаний — основа аналогии или гипотезы.
    [en] A combination of knowledge graph nodes behind an analogy/hypothesis.
    """

    id: str
    nodes: List[KnowledgeNode] = field(default_factory=list)
    properties: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    embedding: Optional[List[float]] = None
    created_at: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        parsed_nodes: List[KnowledgeNode] = []
        for item in self.nodes or []:
            node = _as_node(item)
            if node is not None:
                parsed_nodes.append(node)
        self.nodes = parsed_nodes
        derived_props: List[str] = []
        for node in self.nodes:
            derived_props.extend(node.properties)
        self.properties = _clean_list(list(self.properties or []) + derived_props)
        self.metadata = dict(self.metadata or {})
        if not self.id:
            self.id = stable_id(
                "combo",
                *sorted(node.id for node in self.nodes),
                *sorted(self.properties),
            )
        if self.embedding is None:
            self._compute_embedding()
        else:
            parsed = _normalize_vector(self.embedding)
            self.embedding = parsed if parsed else self._compute_embedding()
        try:
            self.created_at = float(self.created_at)
        except (TypeError, ValueError):
            self.created_at = time.time()

    def embedding_text(self) -> str:
        parts: List[str] = []
        for node in self.nodes:
            parts.append(node.embedding_text())
        parts.extend(self.properties)
        for key in ("task", "anchor_name", "summary"):
            value = self.metadata.get(key)
            if isinstance(value, str) and value.strip():
                parts.append(value)
        return " ".join(part for part in parts if part)

    def _compute_embedding(self, dim: int = EMBEDDING_DIM) -> List[float]:
        # [ru] Эмбеддинг комбинации строится по конкатенации описаний и
        #     параметров узлов/связей, а не по усреднению векторов компонентов.
        # [en] Combination embedding comes from concatenated descriptions and
        #     parameters, not from an averaged component vector.
        self.embedding = embed_text(self.embedding_text(), dim)
        return self.embedding

    def refresh_embedding(self, dim: int = EMBEDDING_DIM) -> List[float]:
        self.embedding = None
        return self._compute_embedding(dim)

    def node_names(self) -> List[str]:
        return [node.name for node in self.nodes]

    def copy(self) -> "Combination":
        return Combination.from_dict(copy.deepcopy(self.to_dict()))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "node_ids": [node.id for node in self.nodes],
            "nodes": [node.to_dict() for node in self.nodes],
            "properties": list(self.properties),
            "metadata": copy.deepcopy(self.metadata),
            "embedding": list(self.embedding or []),
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> "Combination":
        payload = dict(data or {})
        nodes = [
            item
            for item in (_as_node(node) for node in payload.get("nodes") or [])
            if item is not None
        ]
        if not nodes:
            node_ids = payload.get("node_ids") or []
            nodes = [
                KnowledgeNode(id=str(node_id), name=str(node_id))
                for node_id in node_ids
                if str(node_id)
            ]
        return cls(
            id=str(payload.get("id") or ""),
            nodes=nodes,
            properties=list(payload.get("properties") or []),
            metadata=dict(payload.get("metadata") or {}),
            embedding=payload.get("embedding"),
            created_at=payload.get("created_at", time.time()),
        )


class HypothesisStatus(str, Enum):
    """[ru] Статус гипотезы (совместим с легаси ``HypothesisStatus``)."""
    """[en] Hypothesis lifecycle status (legacy-compatible)."""

    PROPOSED = "proposed"
    TESTING = "testing"
    VALIDATED = "validated"
    REJECTED = "rejected"
    IN_PROGRESS = "in_progress"

    def __str__(self) -> str:
        return self.value


@dataclass
class Hypothesis:
    """
    [ru] Гипотеза возможной реализации задачи.
    [en] A hypothesis describing a possible solution to a task.
    """

    id: str
    task_description: str
    source_combination: Combination
    modifications: List[str] = field(default_factory=list)
    description: str = ""
    predicted_score: float = 0.0
    actual_score: float = 0.0
    relevance_score: float = 0.0
    status: HypothesisStatus = HypothesisStatus.PROPOSED
    test_results: List[Dict[str, Any]] = field(default_factory=list)
    embedding: Optional[List[float]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        if isinstance(self.source_combination, dict):
            self.source_combination = Combination.from_dict(self.source_combination)
        elif self.source_combination is None:
            self.source_combination = Combination(id="empty", nodes=[])
        if isinstance(self.status, str):
            try:
                self.status = HypothesisStatus(self.status)
            except ValueError:
                self.status = HypothesisStatus.PROPOSED
        if not self.id:
            self.id = stable_id(
                "hyp",
                self.task_description,
                self.source_combination.id,
            )
        self.task_description = str(self.task_description or "").strip()
        self.description = str(self.description or "").strip()
        self.modifications = [str(item) for item in (self.modifications or [])]
        self.test_results = [dict(item) for item in (self.test_results or [])]
        self.metadata = dict(self.metadata or {})
        try:
            self.predicted_score = float(self.predicted_score)
        except (TypeError, ValueError):
            self.predicted_score = 0.0
        try:
            self.actual_score = float(self.actual_score)
        except (TypeError, ValueError):
            self.actual_score = 0.0
        try:
            self.relevance_score = float(self.relevance_score)
        except (TypeError, ValueError):
            self.relevance_score = 0.0
        # [ru] Совместимость со старыми записями: релевантность могла быть
        #     сохранена только в metadata.
        # [en] Backward compatibility: relevance may live only in metadata.
        if not self.relevance_score:
            try:
                self.relevance_score = float(
                    self.metadata.get("relevance_score", 0.0) or 0.0
                )
            except (TypeError, ValueError):
                self.relevance_score = 0.0
        elif "relevance_score" not in self.metadata:
            self.metadata["relevance_score"] = self.relevance_score
        try:
            self.created_at = float(self.created_at)
        except (TypeError, ValueError):
            self.created_at = time.time()
        if self.embedding is None:
            self._compute_embedding()
        else:
            parsed = _normalize_vector(self.embedding)
            self.embedding = parsed if parsed else self._compute_embedding()

    def _compute_embedding(self, dim: int = EMBEDDING_DIM) -> List[float]:
        task_vector = embed_text(self.task_description, dim)
        combo_vector = self.source_combination.embedding or []
        if combo_vector and len(combo_vector) == len(task_vector):
            self.embedding = _average_vectors([task_vector, list(combo_vector)])
        else:
            self.embedding = task_vector
        return self.embedding

    def refresh_embedding(self, dim: int = EMBEDDING_DIM) -> List[float]:
        self.embedding = None
        return self._compute_embedding(dim)

    def validate(self, score: float, *, threshold: float = 0.7) -> bool:
        """[ru] Принять/отклонить гипотезу по фактической оценке."""
        """[en] Validate or reject the hypothesis by an actual score."""
        try:
            self.actual_score = float(score)
        except (TypeError, ValueError):
            self.actual_score = 0.0
        if self.actual_score >= float(threshold):
            self.status = HypothesisStatus.VALIDATED
            return True
        self.status = HypothesisStatus.REJECTED
        return False

    def add_test_result(self, result: Dict[str, Any]) -> None:
        item = dict(result or {})
        self.test_results.append(item)
        if "score" in item:
            try:
                self.actual_score = float(item["score"])
            except (TypeError, ValueError):
                pass

    def node_names(self) -> List[str]:
        return self.source_combination.node_names()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "task_description": self.task_description,
            "source_combination": self.source_combination.to_dict(),
            "source_combination_id": self.source_combination.id,
            "modifications": list(self.modifications),
            "description": self.description,
            "predicted_score": self.predicted_score,
            "actual_score": self.actual_score,
            "relevance_score": self.relevance_score,
            "status": self.status.value,
            "test_results": copy.deepcopy(self.test_results),
            "embedding": list(self.embedding or []),
            "metadata": copy.deepcopy(self.metadata),
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> "Hypothesis":
        payload = dict(data or {})
        combination = payload.get("source_combination")
        if isinstance(combination, dict):
            source_combination = Combination.from_dict(combination)
        else:
            source_combination = Combination(
                id=str(payload.get("source_combination_id") or "empty"),
                nodes=[],
            )
        return cls(
            id=str(payload.get("id") or ""),
            task_description=str(payload.get("task_description") or ""),
            source_combination=source_combination,
            modifications=list(payload.get("modifications") or []),
            description=str(payload.get("description") or ""),
            predicted_score=payload.get("predicted_score", 0.0),
            actual_score=payload.get("actual_score", 0.0),
            relevance_score=payload.get(
                "relevance_score",
                (payload.get("metadata") or {}).get("relevance_score", 0.0),
            ),
            status=payload.get("status", HypothesisStatus.PROPOSED),
            test_results=list(payload.get("test_results") or []),
            embedding=payload.get("embedding"),
            metadata=dict(payload.get("metadata") or {}),
            created_at=payload.get("created_at", time.time()),
        )


__all__ = [
    "Combination",
    "Hypothesis",
    "HypothesisStatus",
]
