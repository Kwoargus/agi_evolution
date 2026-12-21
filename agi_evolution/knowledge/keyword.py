# agi_evolution/knowledge/keyword.py
"""
[ru] Вспомогательный keyword-поиск по графу знаний.

Используется как ускоритель/дополнение к семантическому (косинусному) поиску.
Если keyword-поиск не находит совпадений, вызывающий код обязан его отключить
и продолжить только семантический поиск, чтобы не сужать круг кандидатов.

Модуль зависит только от domain и стандартной библиотеки.
[en] Auxiliary keyword search over the knowledge graph.

If the keyword pass finds nothing callers must disable it and keep semantic
search only, so the candidate circle is never narrowed by a failed prefilter.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple, Union

from agi_evolution.domain.entities.knowledge_graph import (
    KnowledgeGraph,
    KnowledgeNode,
    normalize_text,
)

_TOKEN_RE = re.compile(r"[0-9a-zA-Zа-яА-ЯёЁ]+", re.UNICODE)

_STOPWORDS = frozenset({
    "для", "как", "или", "при", "что", "это", "его", "она", "они", "оно",
    "the", "and", "for", "with", "from", "that", "this", "into", "над",
    "под", "без", "через", "между", "чтобы", "можно", "нужно", "задача",
    "разработать", "создать", "сделать", "построить", "найти",
})


def keyword_tokens(text: Any) -> List[str]:
    """[ru] Значимые токены текста для keyword-поиска."""
    """[en] Significant text tokens for keyword matching."""
    normalized = normalize_text(text)
    result: List[str] = []
    seen: Set[str] = set()
    for match in _TOKEN_RE.finditer(normalized):
        token = match.group(0)
        if len(token) < 3 or token in _STOPWORDS or token in seen:
            continue
        seen.add(token)
        result.append(token)
    return result


def _node_keyword_text(node: KnowledgeNode) -> str:
    parts: List[str] = [
        node.name,
        node.description,
        node.node_type,
        " ".join(node.properties),
    ]
    for key, value in (node.parameters or {}).items():
        parts.append(str(key))
        if isinstance(value, (list, tuple, set)):
            parts.extend(str(item) for item in value)
        elif isinstance(value, dict):
            parts.append(" ".join(str(item) for item in value.values()))
        else:
            parts.append(str(value))
    return normalize_text(" ".join(part for part in parts if part))


def keyword_search_nodes(
    graph: KnowledgeGraph,
    text: Any,
    *,
    limit: Optional[int] = None,
    allowed_types: Optional[Iterable[str]] = None,
    excluded_patterns: Optional[Iterable[str]] = None,
    min_overlap: int = 1,
    excluded_ids: Optional[Iterable[str]] = None,
) -> List[Tuple[KnowledgeNode, float]]:
    """
    [ru] Найти узлы по пересечению ключевых слов.

    Возвращает список ``(node, overlap_score)``. Пустой список означает, что
    keyword-фильтр не сработал и должен быть отключён вызывающим кодом.
    [en] Match nodes by keyword overlap. An empty list means keyword filtering
    failed and must be disabled by the caller.
    """
    query_tokens = keyword_tokens(text)
    if not query_tokens or not graph.nodes:
        return []
    allowed = {
        normalize_text(item) for item in (allowed_types or []) if str(item).strip()
    }
    excluded_names = tuple(excluded_patterns or ())
    excluded_ids_set = {str(item) for item in (excluded_ids or ())}
    matches: List[Tuple[KnowledgeNode, float]] = []
    for node in graph.nodes.values():
        if excluded_ids_set and node.id in excluded_ids_set:
            continue
        if allowed and normalize_text(node.node_type) not in allowed:
            continue
        if excluded_names and graph._excluded(node.name, excluded_names):
            continue
        node_text = _node_keyword_text(node)
        if not node_text:
            continue
        matched = sum(1 for token in query_tokens if token in node_text)
        if matched < max(1, int(min_overlap)):
            continue
        score = matched / float(len(query_tokens))
        matches.append((node, score))
    matches.sort(key=lambda item: (-item[1], -len(item[0].name), item[0].id))
    if limit is not None:
        matches = matches[: max(1, int(limit))]
    return matches


def keyword_search_edges(
    graph: KnowledgeGraph,
    text: Any,
    *,
    limit: Optional[int] = None,
    excluded_patterns: Optional[Iterable[str]] = None,
) -> List[Tuple[Any, float]]:
    """[ru] Вспомогательный keyword-поиск по связям графа."""
    """[en] Auxiliary keyword search over graph edges."""
    query_tokens = keyword_tokens(text)
    if not query_tokens or not graph.edges:
        return []
    excluded_names = tuple(excluded_patterns or ())
    matches: List[Tuple[Any, float]] = []
    for edge in graph.edges.values():
        source = graph.nodes.get(edge.source_id)
        target = graph.nodes.get(edge.target_id)
        parts = [
            edge.edge_type,
            edge.description,
            " ".join(str(value) for value in (edge.metadata or {}).values()),
            source.name if source else "",
            target.name if target else "",
        ]
        edge_text = normalize_text(" ".join(part for part in parts if part))
        matched = sum(1 for token in query_tokens if token in edge_text)
        if matched <= 0:
            continue
        if excluded_names and any(
            graph._excluded(node.name if node else "", excluded_names)
            for node in (source, target)
        ):
            continue
        matches.append((edge, matched / float(len(query_tokens))))
    matches.sort(key=lambda item: (-item[1], item[0].id))
    if limit is not None:
        matches = matches[: max(1, int(limit))]
    return matches


__all__ = [
    "keyword_search_edges",
    "keyword_search_nodes",
    "keyword_tokens",
]
