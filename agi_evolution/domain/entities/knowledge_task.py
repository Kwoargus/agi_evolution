"""
[ru] Понимание входной задачи: сущности, связи и уточнения.

Модель хранит результат семантического (эмбеддинг) разбора формулировки
задачи: найденные в графе знаний сущности, выделенные связи между ними,
корректировки/уточнения и итоговую уточнённую формулировку с её эмбеддингом.

Модуль чистый: только стандартная библиотека.
[en] Input task understanding: entities, relations and clarifications.

Pure domain model: standard library only.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

from agi_evolution.domain.entities.knowledge_graph import (
    EMBEDDING_DIM,
    as_embedding,
    embed_text,
)


def _clean_list(values: Sequence[Any]) -> List[str]:
    result: List[str] = []
    seen = set()
    for value in values or []:
        clean = " ".join(str(value or "").strip().split())
        if not clean:
            continue
        key = clean.lower()
        if key in seen:
            continue
        seen.add(key)
        result.append(clean)
    return result


@dataclass
class TaskEntity:
    """[ru] Ключевая сущность, выделенная в задаче."""
    """en] Key entity extracted from the task."""

    name: str
    node_id: Optional[str] = None
    node_type: str = "concept"
    similarity: float = 0.0
    properties: List[str] = field(default_factory=list)
    source: str = "semantic"

    def __post_init__(self) -> None:
        self.name = " ".join(str(self.name or "").strip().split())
        self.node_id = str(self.node_id) if self.node_id else None
        self.node_type = str(self.node_type or "concept")
        try:
            self.similarity = float(self.similarity)
        except (TypeError, ValueError):
            self.similarity = 0.0
        self.properties = _clean_list(list(self.properties or []))
        self.source = str(self.source or "semantic")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "node_id": self.node_id,
            "node_type": self.node_type,
            "similarity": self.similarity,
            "properties": list(self.properties),
            "source": self.source,
        }

    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> "TaskEntity":
        payload = dict(data or {})
        return cls(
            name=payload.get("name", ""),
            node_id=payload.get("node_id"),
            node_type=payload.get("node_type", "concept"),
            similarity=payload.get("similarity", 0.0),
            properties=list(payload.get("properties") or []),
            source=payload.get("source", "semantic"),
        )


@dataclass
class TaskRelation:
    """[ru] Связь между сущностями задачи, найденная в графе знаний."""
    """en] Relation between task entities found in the knowledge graph."""

    source: str
    target: str
    edge_type: str = "related_to"
    weight: float = 0.5
    description: str = ""
    similarity: float = 0.0
    edge_id: Optional[str] = None

    def __post_init__(self) -> None:
        self.source = " ".join(str(self.source or "").strip().split())
        self.target = " ".join(str(self.target or "").strip().split())
        self.edge_type = str(self.edge_type or "related_to")
        try:
            self.weight = float(self.weight)
        except (TypeError, ValueError):
            self.weight = 0.5
        self.description = str(self.description or "").strip()
        try:
            self.similarity = float(self.similarity)
        except (TypeError, ValueError):
            self.similarity = 0.0
        self.edge_id = str(self.edge_id) if self.edge_id else None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "source": self.source,
            "target": self.target,
            "edge_type": self.edge_type,
            "weight": self.weight,
            "description": self.description,
            "similarity": self.similarity,
            "edge_id": self.edge_id,
        }

    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> "TaskRelation":
        payload = dict(data or {})
        return cls(
            source=payload.get("source", ""),
            target=payload.get("target", ""),
            edge_type=payload.get("edge_type", "related_to"),
            weight=payload.get("weight", 0.5),
            description=payload.get("description", ""),
            similarity=payload.get("similarity", 0.0),
            edge_id=payload.get("edge_id"),
        )


@dataclass
class TaskUnderstanding:
    """
    [ru] Результат этапа понимания задачи.

    ``task`` — исходная формулировка, ``clarified_task`` — задача после
    применённых корректировок/ответов пользователя. Эмбеддинг строится именно
    по уточнённой формулировке.
    [en] Result of the task-understanding stage.
    """

    task: str
    clarified_task: str = ""
    entities: List[TaskEntity] = field(default_factory=list)
    relations: List[TaskRelation] = field(default_factory=list)
    corrections: List[str] = field(default_factory=list)
    questions: List[str] = field(default_factory=list)
    embedding: Optional[List[float]] = None
    answers: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.task = " ".join(str(self.task or "").strip().split())
        self.clarified_task = " ".join(
            str(self.clarified_task or self.task).strip().split()
        ) or self.task
        self.entities = [
            item
            for item in (
                entity
                if isinstance(entity, TaskEntity)
                else TaskEntity.from_dict(entity)
                for entity in (self.entities or [])
            )
            if item is not None
        ]
        self.relations = [
            item
            for item in (
                relation
                if isinstance(relation, TaskRelation)
                else TaskRelation.from_dict(relation)
                for relation in (self.relations or [])
            )
            if item is not None
        ]
        self.corrections = _clean_list(list(self.corrections or []))
        self.questions = _clean_list(list(self.questions or []))
        self.answers = copy.deepcopy(dict(self.answers or {}))
        self.metadata = copy.deepcopy(dict(self.metadata or {}))
        parsed = as_embedding(self.embedding)
        if parsed and len(parsed) == EMBEDDING_DIM:
            self.embedding = parsed
        else:
            self.embedding = embed_text(self.clarified_task)

    @property
    def needs_user_input(self) -> bool:
        return bool(self.questions)

    @property
    def entity_names(self) -> List[str]:
        return [entity.name for entity in self.entities]

    @property
    def relation_types(self) -> List[str]:
        return [relation.edge_type for relation in self.relations]

    @property
    def relevance_input(self) -> str:
        """[ru] Текст, эмбеддинг которого используется для сопоставления."""
        return self.clarified_task

    def add_correction(self, text: str) -> None:
        clean = " ".join(str(text or "").strip().split())
        if not clean:
            return
        if clean.lower() not in {item.lower() for item in self.corrections}:
            self.corrections.append(clean)
            self.clarified_task = f"{self.task} | {' | '.join(self.corrections)}"
            self.embedding = embed_text(self.clarified_task)

    def summary(self) -> Dict[str, Any]:
        return {
            "task": self.task,
            "clarified_task": self.clarified_task,
            "entities": [entity.to_dict() for entity in self.entities],
            "entity_names": self.entity_names,
            "relations": [relation.to_dict() for relation in self.relations],
            "relation_types": self.relation_types,
            "corrections": list(self.corrections),
            "questions": list(self.questions),
            "needs_user_input": self.needs_user_input,
            "metadata": copy.deepcopy(self.metadata),
        }

    def to_dict(self) -> Dict[str, Any]:
        payload = self.summary()
        payload.update({
            "embedding": list(self.embedding or []),
            "answers": copy.deepcopy(self.answers),
        })
        return payload

    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> "TaskUnderstanding":
        payload = dict(data or {})
        embedding = payload.get("embedding")
        if isinstance(embedding, (list, tuple)):  # pragma: no cover - defensive
            embedding = list(embedding)
        return cls(
            task=str(payload.get("task") or ""),
            clarified_task=str(payload.get("clarified_task") or ""),
            entities=[TaskEntity.from_dict(item) for item in payload.get("entities") or []],
            relations=[
                TaskRelation.from_dict(item) for item in payload.get("relations") or []
            ],
            corrections=list(payload.get("corrections") or []),
            questions=list(payload.get("questions") or []),
            embedding=embedding,
            answers=dict(payload.get("answers") or {}),
            metadata=dict(payload.get("metadata") or {}),
        )


__all__ = [
    "TaskEntity",
    "TaskRelation",
    "TaskUnderstanding",
]
