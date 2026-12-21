# agi_evolution/knowledge/hypotheses/role_discovery.py
"""[ru] Поиск в графе знаний узлов-кандидатов на роли агрегата.

Модуль связывает этап понимания задачи с перебором агрегатов:

  1. ``TaskUnderstandingEngine`` разбирает формулировку задачи, выделяет
     ключевые сущности и связи между ними;
  2. для каждой роли агрегата (несущая схема, силовая установка, движитель)
     выполняется поиск узлов-кандидатов — сначала по каноническому имени и
     псевдонимам, затем семантическим поиском по графу;
  3. результат содержит провенанс: откуда взят узел (точное совпадение имени,
     семантический поиск или сущность, выделенная на этапе понимания).

Модуль чистый (stdlib + domain + слой knowledge) и не рисует, не обращается
к БД.

[en] Graph search of aggregate-role candidate nodes. It runs task
understanding, then resolves/researches nodes for each aggregate role
(platform, motor, propulsor) via canonical/alias lookup and semantic search,
recording provenance for every resolved node.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from agi_evolution.domain.entities.knowledge_graph import KnowledgeGraph
from agi_evolution.domain.entities.knowledge_task import TaskUnderstanding
from agi_evolution.knowledge.flight_primitives import (
    FLIGHT_PRIMITIVE_SPECS,
    resolve_flight_primitives,
)
from agi_evolution.knowledge.understanding import TaskUnderstandingEngine

# [ru] Порядок ролей в агрегате и человекочитаемые названия.
ROLE_ORDER: Tuple[str, ...] = ("platform", "motor", "propulsor")

ROLE_TITLES: Dict[str, str] = {
    "platform": "несущая схема",
    "motor": "силовая установка",
    "propulsor": "движитель",
}

SOURCE_TITLES: Dict[str, str] = {
    "understanding": "сущность из понимания задачи",
    "graph_lookup": "точное совпадение имени в графе",
    "graph_search": "семантический поиск по графу",
    "vocabulary_overlay": "добавлено из словаря примитивов",
}


@dataclass(frozen=True)
class RoleCandidate:
    """[ru] Один узел графа, найденный как кандидат на роль агрегата."""

    primitive_key: str
    role: str
    kind: str
    canonical_name: str
    name: str
    node_id: str
    node_type: str
    similarity: float
    source: str
    properties: Tuple[str, ...] = ()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "primitive_key": self.primitive_key,
            "role": self.role,
            "kind": self.kind,
            "canonical_name": self.canonical_name,
            "name": self.name,
            "node_id": self.node_id,
            "node_type": self.node_type,
            "similarity": round(float(self.similarity), 6),
            "source": self.source,
            "source_title": SOURCE_TITLES.get(self.source, self.source),
            "properties": list(self.properties),
        }


@dataclass
class RoleDiscovery:
    """[ru] Результат поиска узлов-кандидатов под роли агрегата."""

    task: str
    understanding: TaskUnderstanding
    candidates: Dict[str, List[RoleCandidate]] = field(default_factory=dict)
    resolutions: Dict[str, RoleCandidate] = field(default_factory=dict)
    reports: List[Dict[str, Any]] = field(default_factory=list)
    missing: Tuple[str, ...] = ()
    trace: Dict[str, Any] = field(default_factory=dict)

    @property
    def resolved_keys(self) -> Tuple[str, ...]:
        return tuple(self.resolutions)

    def node_ids(self) -> Dict[str, str]:
        return {
            key: candidate.node_id
            for key, candidate in self.resolutions.items()
        }

    def resolved_nodes(
        self,
        graph: KnowledgeGraph,
        *,
        min_similarity: float = 0.9,
        sources: Sequence[str] = ("understanding", "graph_lookup"),
    ) -> Dict[str, Any]:
        """[ru] Узлы графа, надёжно найденные под роли (для перебора).

        Возвращаются только узлы с точным совпадением имени/псевдонима или
        выделенные на этапе понимания, присутствующие в переданном графе.
        Слабые семантические совпадения не подставляются в агрегат.
        """

        allowed = {str(item) for item in sources}
        result: Dict[str, Any] = {}
        for key, candidate in self.resolutions.items():
            if candidate.source not in allowed:
                continue
            if float(candidate.similarity) < float(min_similarity):
                continue
            node = graph.get_node(candidate.node_id)
            if node is not None:
                result[key] = node
        return result

    def summary(self) -> Dict[str, Any]:
        return {
            "task": self.task,
            "clarified_task": self.understanding.clarified_task,
            "understanding": self.understanding.summary(),
            "resolved": {
                key: candidate.to_dict()
                for key, candidate in self.resolutions.items()
            },
            "missing": list(self.missing),
            "candidates": {
                role: [candidate.to_dict() for candidate in items]
                for role, items in self.candidates.items()
            },
        }


def _candidate_from_node(
    spec: Dict[str, Any],
    node: Any,
    *,
    similarity: float,
    source: str,
) -> RoleCandidate:
    return RoleCandidate(
        primitive_key=str(spec["key"]),
        role=str(spec["role"]),
        kind=str(spec["kind"]),
        canonical_name=str(spec["name"]),
        name=str(node.name),
        node_id=str(node.id),
        node_type=str(node.node_type),
        similarity=float(similarity),
        source=str(source),
        properties=tuple(str(item) for item in (node.properties or [])),
    )


def _spec_query(spec: Dict[str, Any]) -> str:
    parts = [
        str(spec.get("name") or ""),
        str(spec.get("description") or ""),
        " ".join(str(item) for item in (spec.get("properties") or [])),
    ]
    return " ".join(part for part in parts if part.strip())


def discover_flight_roles(
    graph: KnowledgeGraph,
    task: str,
    *,
    understanding: Optional[TaskUnderstanding] = None,
    max_candidates_per_role: int = 5,
    min_similarity: float = 0.05,
    excluded_patterns: Optional[Sequence[str]] = None,
) -> RoleDiscovery:
    """[ru] Найти узлы графа под роли агрегата после понимания задачи.

    Для каждого канонического примитива сначала выполняется точная/алиасная
    проверка (узел уже есть в графе), затем семантический поиск. Первый
    найденный узел становится разрешением роли, остальные сохраняются как
    альтернативы.
    """

    text = " ".join(str(task or "").strip().split())
    engine = TaskUnderstandingEngine(
        graph, excluded_patterns=excluded_patterns or ()
    )
    realized = understanding or engine.understand(text)
    understood_ids = {
        str(entity.node_id)
        for entity in realized.entities
        if entity.node_id
    }

    looked_up = resolve_flight_primitives(graph)
    per_role: Dict[str, List[RoleCandidate]] = {}
    resolutions: Dict[str, RoleCandidate] = {}
    reports: List[Dict[str, Any]] = []
    missing: List[str] = []
    limit = max(1, int(max_candidates_per_role))

    for spec in FLIGHT_PRIMITIVE_SPECS:
        key = str(spec["key"])
        role = str(spec["role"])
        chosen: Optional[RoleCandidate] = None
        alternatives: List[RoleCandidate] = []

        node = looked_up.get(key)
        if node is not None:
            source = "understanding" if str(node.id) in understood_ids else "graph_lookup"
            chosen = _candidate_from_node(
                spec, node, similarity=1.0, source=source
            )
        else:
            query = _spec_query(spec)
            found = graph.search_nodes(query, limit=max(limit, 5), min_similarity=0.0)
            for search_node, similarity in found:
                if float(similarity) < min_similarity:
                    continue
                source = (
                    "understanding"
                    if str(search_node.id) in understood_ids
                    else "graph_search"
                )
                alternatives.append(
                    _candidate_from_node(
                        spec,
                        search_node,
                        similarity=float(similarity),
                        source=source,
                    )
                )
            if alternatives:
                chosen = alternatives[0]
                alternatives = alternatives[1:]

        if chosen is not None:
            resolutions[key] = chosen
        else:
            missing.append(key)

        role_items = per_role.setdefault(role, [])
        if chosen is not None:
            role_items.append(chosen)
        role_items.extend(alternatives)

        reports.append({
            "key": key,
            "role": role,
            "canonical_name": str(spec["name"]),
            "resolved": chosen is not None,
            "candidates": [item.to_dict() for item in ([chosen] if chosen else []) + alternatives],
        })

    # [ru] Уникализация и ранжирование кандидатов внутри каждой роли.
    for role, items in per_role.items():
        unique: Dict[str, RoleCandidate] = {}
        for item in items:
            existing = unique.get(item.node_id)
            if existing is None or item.similarity > existing.similarity:
                unique[item.node_id] = item
        per_role[role] = sorted(
            unique.values(),
            key=lambda item: (-float(item.similarity), item.primitive_key, item.node_id),
        )[:limit]

    trace = {
        "task": text,
        "clarified_task": realized.clarified_task,
        "entities": [entity.to_dict() for entity in realized.entities],
        "relations": [relation.to_dict() for relation in realized.relations],
        "corrections": list(realized.corrections),
        "questions": list(realized.questions),
        "needs_user_input": realized.needs_user_input,
        "reports": reports,
        "resolved": {key: candidate.to_dict() for key, candidate in resolutions.items()},
        "missing": list(missing),
    }
    return RoleDiscovery(
        task=text,
        understanding=realized,
        candidates=per_role,
        resolutions=resolutions,
        reports=reports,
        missing=tuple(missing),
        trace=trace,
    )


def role_provenance(
    discovery: RoleDiscovery,
    *,
    overlay_keys: Sequence[str] = (),
    min_similarity: float = 0.9,
) -> Dict[str, Dict[str, Any]]:
    """[ru] Провенанс узлов, реально подставленных в агрегат.

    Узел считается «взятым из графа», только если он найден по точному
    имени/псевдониму (``graph_lookup``) или выделен на этапе понимания
    (``understanding``). Слабые семантические совпадения в агрегат не идут —
    роль заполняется примитивом словаря, и это честно помечается как
    ``vocabulary_overlay``.
    """

    overlay = {str(key) for key in overlay_keys}
    provenance: Dict[str, Dict[str, Any]] = {}
    reliable_keys = {
        key
        for key, candidate in discovery.resolutions.items()
        if candidate.source in ("understanding", "graph_lookup")
        and float(candidate.similarity) >= float(min_similarity)
    }
    for key, candidate in discovery.resolutions.items():
        if key in reliable_keys:
            provenance[key] = {
                "source": candidate.source,
                "source_title": SOURCE_TITLES.get(candidate.source, candidate.source),
                "name": candidate.name,
                "node_id": candidate.node_id,
                "similarity": round(float(candidate.similarity), 6),
                "adopted": True,
            }
        elif key in overlay:
            provenance[key] = {
                "source": "vocabulary_overlay",
                "source_title": SOURCE_TITLES["vocabulary_overlay"],
                "name": candidate.canonical_name,
                "node_id": "",
                "similarity": 0.0,
                "adopted": True,
            }
    for report in discovery.reports:
        key = str(report["key"])
        if key in provenance:
            continue
        if key in overlay:
            provenance[key] = {
                "source": "vocabulary_overlay",
                "source_title": SOURCE_TITLES["vocabulary_overlay"],
                "name": str(report["canonical_name"]),
                "node_id": "",
                "similarity": 0.0,
                "adopted": True,
            }
    return copy.deepcopy(provenance)


__all__ = [
    "ROLE_ORDER",
    "ROLE_TITLES",
    "SOURCE_TITLES",
    "RoleCandidate",
    "RoleDiscovery",
    "discover_flight_roles",
    "role_provenance",
]
