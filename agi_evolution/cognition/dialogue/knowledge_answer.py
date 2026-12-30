# agi_evolution/cognition/dialogue/knowledge_answer.py
"""
[ru] Логический движок ответа по графу знаний.

Из вопроса отбираются узлы-кандидаты, каждый оценивается по релевантности
(лексическое пересечение слов + семантическая близость эмбеддингов), выбирается
лучший, и ответ собирается из описания узла и его связей. Если лучший кандидат
ниже порога — движок честно сообщает, что знаний нет.

[en] A logical answer engine over the knowledge graph: candidate nodes are
scored for relevance (lexical overlap + embedding similarity), the best is
chosen, and the answer is composed from the node's description and relations.
Below the threshold the engine reports that it has no knowledge.

Pure module (cognition + domain only).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from agi_evolution.domain.entities.knowledge_graph import (
    KnowledgeGraph,
    embed_text,
    cosine_similarity,
)

_TOKEN = re.compile(r"[0-9A-Za-zА-Яа-яЁё_]+")
_STOP = {
    "что", "как", "кто", "где", "когда", "почему", "зачем", "какой", "какая",
    "какие", "каков", "это", "ты", "вы", "мы", "он", "она", "они", "мне", "меня",
    "the", "and", "for", "you", "what", "how", "this", "that", "with", "are",
    "его", "её", "их", "от", "для", "про", "под", "над", "без", "или", "но",
    "знаешь", "скажи", "расскажи", "пожалуйста", "себе", "себя", "твой", "твоя",
}


def _tokens(text: Any) -> set:
    return {
        token.lower()
        for token in _TOKEN.findall(str(text or ""))
        if len(token) > 2 and token.lower() not in _STOP
    }


def _ngrams(text: Any, n: int = 3) -> set:
    """[ru] Символьные n-граммы значимых слов (устойчиво к падежам и морфологии)."""
    """[en] Character n-grams of significant words (robust to morphology)."""
    grams: set = set()
    for token in _TOKEN.findall(str(text or "")):
        word = token.lower()
        if len(word) < n or word in _STOP:
            continue
        grams.update(word[i:i + n] for i in range(len(word) - n + 1))
    return grams


@dataclass
class KnowledgeRelation:
    direction: str          # "out" | "in"
    edge_type: str
    other: str

    def to_dict(self) -> Dict[str, Any]:
        return {"direction": self.direction, "edge_type": self.edge_type, "other": self.other}


@dataclass
class KnowledgeCandidate:
    node_id: str
    name: str
    kind: str
    description: str
    score: float
    lexical: float
    semantic: float
    hit: bool = False
    relations: List[KnowledgeRelation] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "name": self.name,
            "kind": self.kind,
            "description": self.description,
            "score": round(self.score, 4),
            "lexical": round(self.lexical, 4),
            "semantic": round(self.semantic, 4),
            "hit": self.hit,
            "relations": [r.to_dict() for r in self.relations],
        }


@dataclass
class KnowledgeAnswer:
    question: str
    candidates: List[KnowledgeCandidate] = field(default_factory=list)
    threshold: float = 0.35
    lexical_min: float = 0.28

    @property
    def best(self) -> Optional[KnowledgeCandidate]:
        return self.candidates[0] if self.candidates else None

    @property
    def relevant(self) -> bool:
        best = self.best
        return bool(best is not None and best.score >= self.threshold and best.hit)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "question": self.question,
            "threshold": self.threshold,
            "lexical_min": self.lexical_min,
            "relevant": self.relevant,
            "best": self.best.to_dict() if self.best else None,
            "candidates": [c.to_dict() for c in self.candidates],
        }


def _node_text(node: Any) -> str:
    parts = [str(getattr(node, "name", "") or ""), str(getattr(node, "description", "") or "")]
    parts.extend(str(p) for p in (getattr(node, "properties", None) or []))
    return " ".join(parts)


def _relations_for(graph: KnowledgeGraph, node_id: str, limit: int) -> List[KnowledgeRelation]:
    relations: List[KnowledgeRelation] = []
    for edge in graph.edges.values():
        if edge.source_id == node_id:
            other = graph.nodes.get(edge.target_id)
            relations.append(KnowledgeRelation("out", str(edge.edge_type), other.name if other else ""))
        elif edge.target_id == node_id:
            other = graph.nodes.get(edge.source_id)
            relations.append(KnowledgeRelation("in", str(edge.edge_type), other.name if other else ""))
        if len(relations) >= limit:
            break
    return [r for r in relations if r.other]


def answer_from_graph(
    graph: Optional[KnowledgeGraph],
    question: str,
    *,
    limit: int = 6,
    relation_limit: int = 5,
    threshold: float = 0.35,
    lexical_min: float = 0.28,
    lexical_weight: float = 0.7,
    semantic_weight: float = 0.3,
) -> KnowledgeAnswer:
    """[ru] Найти лучший ответ в графе знаний на вопрос."""
    """[en] Find the best knowledge-graph answer to the question."""
    answer = KnowledgeAnswer(
        question=str(question or ""),
        threshold=float(threshold),
        lexical_min=float(lexical_min),
    )
    if graph is None or not getattr(graph, "nodes", None):
        return answer

    query_tokens = _tokens(question)
    long_tokens = [t for t in query_tokens if len(t) >= 4]
    query_grams = _ngrams(question)
    query_vec = embed_text(question)
    scored: List[Tuple[float, float, float, bool, Any]] = []
    for node in graph.nodes.values():
        text = _node_text(node)
        lower = text.lower()
        hit = any(token[:5] in lower for token in long_tokens)
        node_grams = _ngrams(text)
        overlap = len(query_grams & node_grams)
        lexical = overlap / max(1, len(query_grams)) if query_grams else 0.0
        semantic = max(0.0, cosine_similarity(embed_text(text), query_vec))
        score = lexical_weight * lexical + semantic_weight * semantic
        if score > 0:
            scored.append((score, lexical, semantic, hit, node))

    scored.sort(key=lambda item: item[0], reverse=True)
    for score, lexical, semantic, hit, node in scored[: max(1, limit)]:
        answer.candidates.append(
            KnowledgeCandidate(
                node_id=str(getattr(node, "id", "") or ""),
                name=str(getattr(node, "name", "") or ""),
                kind=str(getattr(node, "node_type", "") or ""),
                description=str(getattr(node, "description", "") or ""),
                score=float(score),
                lexical=float(lexical),
                semantic=float(semantic),
                hit=bool(hit),
            )
        )
    if answer.best is not None:
        answer.best.relations = _relations_for(graph, answer.best.node_id, relation_limit)
    return answer


def compose_answer_text(candidate: KnowledgeCandidate) -> str:
    """[ru] Собрать текст ответа из узла и его связей."""
    """[en] Compose the reply text from the node and its relations."""
    name = candidate.name.strip()
    description = candidate.description.strip()
    body = f"{name} — {description}." if description and description.lower() != name.lower() else f"{name}."
    if candidate.relations:
        shown = "; ".join(
            f"{r.other} ({r.edge_type})" if r.direction == "out" else f"{r.other} → {name}"
            for r in candidate.relations[:4]
        )
        body += f" Связано: {shown}."
    return body


__all__ = [
    "KnowledgeAnswer",
    "KnowledgeCandidate",
    "KnowledgeRelation",
    "answer_from_graph",
    "compose_answer_text",
]
