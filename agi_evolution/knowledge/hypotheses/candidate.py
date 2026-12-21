# agi_evolution/knowledge/hypotheses/candidate.py
"""
[ru] Кандидат-агрегат узлов/связей графа и его эмбеддинг.

Ключевое требование: эмбеддинг кандидата строится по КОНКАТЕНАЦИИ описаний и
значений параметров узлов и связей кандидата, а не по усреднённому вектору
эмбеддингов компонентов. Релевантность — косинус между эмбеддингом
уточнённой задачи и этим эмбеддингом.

Модуль зависит только от domain и стандартной библиотеки.
[en] Candidate aggregate of graph nodes/edges and its embedding.

The candidate embedding is built from the CONCATENATION of descriptions and
parameter values of its nodes/edges, not from an averaged component vector.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from agi_evolution.domain.entities.knowledge_graph import (
    KnowledgeEdge,
    KnowledgeGraph,
    KnowledgeNode,
    cosine_similarity,
    embed_text,
    normalize_text,
)

TASK_RELEVANCE_THRESHOLD = 0.75


def _unique_ids(values: Iterable[Any]) -> List[str]:
    result: List[str] = []
    seen = set()
    for value in values or []:
        key = str(value or "")
        if key and key not in seen:
            seen.add(key)
            result.append(key)
    return result


def _scalar_text(prefix: str, value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, dict):
        parts = []
        for key in sorted(value, key=str):
            item = value[key]
            if isinstance(item, (dict, list, tuple, set)):
                nested = _scalar_text(str(key), item)
                if nested:
                    parts.append(nested)
            elif str(item).strip():
                parts.append(f"{key} {item}")
        return " ".join(parts)
    if isinstance(value, (list, tuple, set)):
        parts = [_scalar_text(prefix, item) for item in value]
        return " ".join(part for part in parts if part)
    clean = " ".join(str(value).strip().split())
    if not clean:
        return ""
    return f"{prefix} {clean}" if prefix else clean


def node_text_parts(node: KnowledgeNode) -> List[str]:
    """[ru] Описание узла и значения его параметров для конкатенации."""
    """[en] Node description and parameter values for concatenation."""
    parts: List[str] = [node.name, node.description, node.node_type]
    parts.extend(str(item) for item in node.properties or [])
    for key in sorted(node.parameters or {}, key=str):
        value = (node.parameters or {})[key]
        rendered = _scalar_text(str(key), value)
        if rendered:
            parts.append(rendered)
    return [part for part in parts if str(part).strip()]


def edge_text_parts(edge: KnowledgeEdge) -> List[str]:
    """[ru] Описание связи и значения её метаданных/параметров."""
    """[en] Edge description and metadata/parameter values."""
    parts: List[str] = [
        edge.id,
        str(edge.edge_type).replace("_", " "),
        edge.description,
    ]
    parts.extend(str(item) for item in edge.metadata.keys())
    for key in sorted(edge.metadata or {}, key=str):
        value = (edge.metadata or {})[key]
        rendered = _scalar_text(str(key), value)
        if rendered:
            parts.append(rendered)
    return [part for part in parts if str(part).strip()]


def candidate_text(
    graph: KnowledgeGraph,
    node_ids: Iterable[str],
    *,
    edge_ids: Optional[Iterable[str]] = None,
) -> str:
    """
    [ru] Собрать конкатенированный текст кандидата из узлов и связей.

    Узлы перечисляются в переданном порядке, связи — детерминированно по id:
    либо явно переданные ``edge_ids``, либо все внутренние связи между узлами
    кандидата.
    [en] Build the concatenated candidate text from its nodes and edges.
    """
    ids = _unique_ids(node_ids)
    node_id_set = set(ids)
    parts: List[str] = []
    for node_id in ids:
        node = graph.nodes.get(node_id)
        if node is None:
            continue
        parts.extend(node_text_parts(node))

    wanted_edges = _unique_ids(edge_ids or [])
    if wanted_edges:
        edges = [
            graph.edges[edge_id]
            for edge_id in wanted_edges
            if edge_id in graph.edges
        ]
    else:
        edges = [
            edge
            for edge in graph.edges.values()
            if edge.source_id in node_id_set and edge.target_id in node_id_set
        ]
    edges.sort(key=lambda item: item.id)
    for edge in edges:
        parts.extend(edge_text_parts(edge))
    return " ".join(part for part in parts if part)


def candidate_embedding(
    graph: KnowledgeGraph,
    node_ids: Iterable[str],
    *,
    edge_ids: Optional[Iterable[str]] = None,
) -> List[float]:
    """[ru] Нормированный эмбеддинг конкатенации описаний кандидата."""
    """[en] Normalized embedding of the concatenated candidate text."""
    return embed_text(candidate_text(graph, node_ids, edge_ids=edge_ids))


def candidate_relevance(
    task_embedding: Sequence[float],
    graph: KnowledgeGraph,
    node_ids: Iterable[str],
    *,
    edge_ids: Optional[Iterable[str]] = None,
    threshold: float = TASK_RELEVANCE_THRESHOLD,
) -> Dict[str, Any]:
    """
    [ru] Оценка релевантности кандидата уточнённой задаче.

    Возвращает сырой косинус ``cosine`` между эмбеддингом задачи и эмбеддингом
    конкатенации, нормализованную оценку ``relevance_score = (cosine + 1) / 2``
    (используется для порога 0.75) и флаг ``satisfactory``.
    [en] Candidate relevance to the clarified task: raw cosine and normalized
    relevance score ``(cosine + 1) / 2`` used for the 0.75 threshold.
    """
    text = candidate_text(graph, node_ids, edge_ids=edge_ids)
    vector = embed_text(text)
    cosine = float(cosine_similarity(task_embedding, vector))
    relevance = max(0.0, min(1.0, (cosine + 1.0) / 2.0))
    return {
        "cosine": cosine,
        "raw_cosine": cosine,
        "relevance_score": relevance,
        "satisfactory": relevance > float(threshold),
        "threshold": float(threshold),
        "candidate_text": text,
        "candidate_embedding": vector,
    }


__all__ = [
    "TASK_RELEVANCE_THRESHOLD",
    "candidate_embedding",
    "candidate_relevance",
    "candidate_text",
    "edge_text_parts",
    "node_text_parts",
]
