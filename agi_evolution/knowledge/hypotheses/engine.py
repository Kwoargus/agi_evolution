# agi_evolution/knowledge/hypotheses/engine.py
"""
[ru] Поиск гипотезы возможной реализации задачи по графу знаний.

Переносит и развивает легаси-алгоритм
``core/thinking/generate_hypothesis_with_edges.py`` без torch/numpy/
sentence-transformers:
  1. косинусный выбор якорных узлов по задаче;
  2. BFS по связям с порогом релевантности рёбер и ограничением глубины;
  3. исключение служебных имён (история, испытания, масштаб и т.п.);
  4. детерминированная оценка комбинации
     ``0.3*node_sim + 0.4*edge_sim + 0.2*edge_density + 0.1*type_diversity``;
  5. формирование ``Hypothesis`` с трассировкой пути и связей.

Модуль зависит только от domain и стандартной библиотеки.
[en] Hypothesis search over the knowledge graph.

A deterministic stdlib port of the legacy hypothesis generator with edge BFS,
relevance filtering and combination scoring. No torch/numpy/DB imports.
"""

from __future__ import annotations

from collections import defaultdict, deque
from typing import Any, Deque, Dict, Iterable, List, Optional, Sequence, Set, Tuple, Union

from agi_evolution.domain.entities.knowledge_graph import (
    KnowledgeEdge,
    KnowledgeGraph,
    KnowledgeNode,
    cosine_similarity,
    embed_text,
    normalize_text,
    stable_id,
)
from agi_evolution.domain.entities.knowledge_hypothesis import (
    Combination,
    Hypothesis,
    HypothesisStatus,
)

ALLOWED_NODE_TYPES = frozenset({
    "device",
    "part",
    "component",
    "mechanism",
    "system",
    "material",
})

EXCLUDED_NAME_PATTERNS = (
    "whirling",
    "free flight",
    "history",
    "experiment",
    "test",
    "model",
    "scale",
    "prototype",
    "steam-powered",
    "моноплан",
    "аэроплан",
)

EDGE_RELEVANCE_THRESHOLD = 0.3
BFS_MAX_DEPTH = 3
MAX_NODES = 8
NUM_CANDIDATES = 60

EVALUATION_WEIGHTS = {
    "node_sim": 0.3,
    "edge_sim": 0.4,
    "edge_density": 0.2,
    "type_diversity": 0.1,
}


def is_excluded_name(
    name: Any,
    patterns: Iterable[str] = EXCLUDED_NAME_PATTERNS,
) -> bool:
    """[ru] Имя узла содержит исключённый шаблон (история/испытание/...)."""
    """[en] Whether a node name matches an excluded pattern."""
    lowered = normalize_text(name)
    for pattern in patterns or ():
        token = normalize_text(pattern)
        if token and token in lowered:
            return True
    return False


def _as_task_vector(task: Union[str, Sequence[float]]) -> List[float]:
    if isinstance(task, str):
        return embed_text(task)
    return [float(value) for value in task]


def _unique_ids(node_ids: Iterable[Any]) -> List[str]:
    result: List[str] = []
    seen: Set[str] = set()
    for node_id in node_ids or []:
        key = str(node_id)
        if key and key not in seen:
            seen.add(key)
            result.append(key)
    return result


def _best_edge_for_pair(
    edges: Sequence[KnowledgeEdge],
    task_vector: Sequence[float],
) -> Tuple[Optional[KnowledgeEdge], float]:
    best: Optional[KnowledgeEdge] = None
    best_similarity = -1.0
    for edge in edges:
        similarity = cosine_similarity(task_vector, edge.embedding)
        if similarity > best_similarity or (
            similarity == best_similarity
            and best is not None
            and edge.id < best.id
        ):
            best = edge
            best_similarity = similarity
    if best is None:
        return None, 0.0
    return best, best_similarity


def evaluate_combination(
    graph: KnowledgeGraph,
    node_ids: Iterable[str],
    task: Union[str, Sequence[float]],
) -> Dict[str, Any]:
    """
    [ru] Оценить комбинацию узлов для задачи.

    Возвращает словарь с компонентами ``node_sim``, ``edge_sim``,
    ``edge_density``, ``type_diversity`` и итоговым ``score``.
    [en] Score a node combination for a task. Returns components and score.
    """
    ids = _unique_ids(node_ids)
    task_vector = _as_task_vector(task)
    total_pairs = len(ids) * (len(ids) - 1) / 2

    node_sims: List[float] = []
    for node_id in ids:
        node = graph.nodes.get(node_id)
        if node is not None:
            node_sims.append(cosine_similarity(task_vector, node.embedding))
    node_sim = sum(node_sims) / len(node_sims) if node_sims else 0.0

    edge_sims: List[float] = []
    edge_types: List[str] = []
    edge_ids: List[str] = []
    for index, first in enumerate(ids):
        for second in ids[index + 1:]:
            edges = graph.get_edges_between(first, second)
            if not edges:
                continue
            best, similarity = _best_edge_for_pair(edges, task_vector)
            if best is None:
                continue
            edge_sims.append(similarity)
            edge_types.append(best.edge_type)
            edge_ids.append(best.id)

    edge_sim = sum(edge_sims) / len(edge_sims) if edge_sims else 0.0
    edge_density = len(edge_sims) / total_pairs if total_pairs > 0 else 0.0
    type_diversity = (
        len(set(edge_types)) / len(edge_types) if edge_types else 0.0
    )

    score = (
        EVALUATION_WEIGHTS["node_sim"] * node_sim
        + EVALUATION_WEIGHTS["edge_sim"] * edge_sim
        + EVALUATION_WEIGHTS["edge_density"] * edge_density
        + EVALUATION_WEIGHTS["type_diversity"] * type_diversity
    )
    if len(ids) < 2:
        # [ru] Как в легаси: одиночный узел не образует комбинацию.
        # [en] As in legacy: a single node is not a combination.
        score = 0.0
    return {
        "node_sim": node_sim,
        "edge_sim": edge_sim,
        "edge_density": edge_density,
        "type_diversity": type_diversity,
        "score": score,
        "node_count": len(ids),
        "edge_count": len(edge_sims),
        "edge_types": edge_types,
        "edge_ids": edge_ids,
    }


class HypothesisEngine:
    """
    [ru] Детерминированный движок поиска гипотезы по тексту задачи.
    [en] Deterministic hypothesis search engine for a task text.
    """

    def __init__(
        self,
        graph: Optional[KnowledgeGraph] = None,
        *,
        allowed_node_types: Iterable[str] = ALLOWED_NODE_TYPES,
        excluded_name_patterns: Iterable[str] = EXCLUDED_NAME_PATTERNS,
        edge_relevance_threshold: float = EDGE_RELEVANCE_THRESHOLD,
        bfs_max_depth: int = BFS_MAX_DEPTH,
        max_nodes: int = MAX_NODES,
        num_candidates: int = NUM_CANDIDATES,
    ) -> None:
        if graph is None:
            from agi_evolution.knowledge.graphrag import build_seed_knowledge_graph

            graph = build_seed_knowledge_graph()
        self.graph = graph
        self.allowed_node_types = frozenset(
            normalize_text(item)
            for item in (allowed_node_types or [])
            if str(item).strip()
        )
        self.excluded_name_patterns = tuple(
            str(item) for item in (excluded_name_patterns or ())
        )
        self.edge_relevance_threshold = float(edge_relevance_threshold)
        self.bfs_max_depth = max(0, int(bfs_max_depth))
        self.max_nodes = max(1, int(max_nodes))
        self.num_candidates = max(1, int(num_candidates))
        self.last_trace: Dict[str, Any] = {}

    # ------------------------------------------------------------------ nodes
    def _is_excluded(self, node: Optional[KnowledgeNode]) -> bool:
        if node is None:
            return True
        return is_excluded_name(node.name, self.excluded_name_patterns)

    def candidate_nodes(self) -> List[KnowledgeNode]:
        nodes = [
            node
            for node in self.graph.nodes.values()
            if not self._is_excluded(node)
            and (
                not self.allowed_node_types
                or normalize_text(node.node_type) in self.allowed_node_types
            )
        ]
        if not nodes:
            nodes = [
                node
                for node in self.graph.nodes.values()
                if not self._is_excluded(node)
            ]
        if not nodes:
            nodes = list(self.graph.nodes.values())
        nodes.sort(key=lambda node: node.id)
        return nodes

    def _edge_relevance(self, edge: KnowledgeEdge, task_vector: Sequence[float]) -> float:
        return cosine_similarity(task_vector, edge.embedding)

    def _node_edge_relevance(
        self,
        node_id: str,
        task_vector: Sequence[float],
    ) -> float:
        best_by_neighbor: Dict[str, float] = {}
        for edge in self.graph.incident_edges(node_id):
            neighbor_id = (
                edge.target_id if edge.source_id == node_id else edge.source_id
            )
            if neighbor_id == node_id or neighbor_id not in self.graph.nodes:
                continue
            if self._is_excluded(self.graph.nodes.get(neighbor_id)):
                continue
            relevance = self._edge_relevance(edge, task_vector)
            if neighbor_id not in best_by_neighbor or relevance > best_by_neighbor[neighbor_id]:
                best_by_neighbor[neighbor_id] = relevance
        if not best_by_neighbor:
            return 0.0
        return sum(best_by_neighbor.values()) / len(best_by_neighbor)

    def _rank_anchors(
        self,
        candidates: Sequence[KnowledgeNode],
        task_vector: Sequence[float],
    ) -> List[Tuple[KnowledgeNode, Dict[str, float]]]:
        degrees = {
            node.id: self.graph.get_degree(node.id)
            for node in candidates
        }
        max_degree = max(degrees.values(), default=0)
        ranked: List[Tuple[KnowledgeNode, Dict[str, float]]] = []
        for node in candidates:
            node_similarity = cosine_similarity(task_vector, node.embedding)
            edge_relevance = self._node_edge_relevance(node.id, task_vector)
            degree_norm = (
                degrees[node.id] / max_degree if max_degree > 0 else 0.0
            )
            combined = (
                0.3 * node_similarity
                + 0.6 * edge_relevance
                + 0.1 * degree_norm
            )
            ranked.append(
                (
                    node,
                    {
                        "combined": combined,
                        "node_sim": node_similarity,
                        "edge_relevance": edge_relevance,
                        "degree_norm": degree_norm,
                    },
                )
            )
        ranked.sort(
            key=lambda item: (
                -item[1]["combined"],
                -item[1]["node_sim"],
                item[0].id,
            )
        )
        return ranked

    # -------------------------------------------------------------------- BFS
    def _neighbor_edges(
        self,
        current_id: str,
        task_vector: Sequence[float],
    ) -> List[Tuple[float, str, KnowledgeEdge]]:
        best_by_neighbor: Dict[str, Tuple[float, KnowledgeEdge]] = {}
        for edge in self.graph.incident_edges(current_id):
            neighbor_id = (
                edge.target_id if edge.source_id == current_id else edge.source_id
            )
            if neighbor_id == current_id or neighbor_id not in self.graph.nodes:
                continue
            neighbor = self.graph.nodes.get(neighbor_id)
            if self._is_excluded(neighbor):
                continue
            relevance = self._edge_relevance(edge, task_vector)
            existing = best_by_neighbor.get(neighbor_id)
            if existing is None or relevance > existing[0] or (
                relevance == existing[0] and edge.id < existing[1].id
            ):
                best_by_neighbor[neighbor_id] = (relevance, edge)
        neighbors = [
            (relevance, neighbor_id, edge)
            for neighbor_id, (relevance, edge) in best_by_neighbor.items()
        ]
        neighbors.sort(key=lambda item: (-item[0], item[1]))
        return neighbors

    def _bfs_combination(
        self,
        anchor_id: str,
        task_vector: Sequence[float],
    ) -> Dict[str, Any]:
        visited: Set[str] = {anchor_id}
        combo_ids: List[str] = [anchor_id]
        path: Dict[str, Optional[str]] = {anchor_id: None}
        edge_ids: Dict[str, str] = {}
        queue: Deque[Tuple[str, int]] = deque([(anchor_id, 0)])

        while queue and len(combo_ids) < self.max_nodes:
            current_id, distance = queue.popleft()
            if distance >= self.bfs_max_depth:
                continue
            for relevance, neighbor_id, edge in self._neighbor_edges(
                current_id, task_vector
            ):
                if len(combo_ids) >= self.max_nodes:
                    break
                if neighbor_id in visited:
                    continue
                if relevance < self.edge_relevance_threshold:
                    continue
                visited.add(neighbor_id)
                combo_ids.append(neighbor_id)
                path[neighbor_id] = current_id
                edge_ids[neighbor_id] = edge.id
                queue.append((neighbor_id, distance + 1))

        if len(combo_ids) < min(3, self.max_nodes):
            direct = self._neighbor_edges(anchor_id, task_vector)
            for relevance, neighbor_id, edge in direct[:3]:
                if len(combo_ids) >= self.max_nodes:
                    break
                if neighbor_id in combo_ids:
                    continue
                combo_ids.append(neighbor_id)
                visited.add(neighbor_id)
                path[neighbor_id] = anchor_id
                edge_ids[neighbor_id] = edge.id

        return {
            "node_ids": combo_ids,
            "anchor": anchor_id,
            "path": path,
            "edge_ids": edge_ids,
        }

    # ------------------------------------------------------------------ search
    def _build_hypothesis(
        self,
        task_text: str,
        combo: Dict[str, Any],
        task_vector: Sequence[float],
    ) -> Hypothesis:
        node_ids = combo["node_ids"]
        nodes = [
            self.graph.nodes[node_id]
            for node_id in node_ids
            if node_id in self.graph.nodes
        ]
        components = evaluate_combination(self.graph, node_ids, task_vector)
        nodes_by_id = {node.id: node for node in nodes}
        path_names: Dict[str, Optional[str]] = {}
        for node_id, parent_id in (combo.get("path") or {}).items():
            node = nodes_by_id.get(node_id) or self.graph.nodes.get(node_id)
            parent = (
                nodes_by_id.get(parent_id) or self.graph.nodes.get(parent_id)
                if parent_id
                else None
            )
            path_names[node.name if node else node_id] = (
                parent.name if parent else None
            )

        edge_records: List[Dict[str, Any]] = []
        for node_id, edge_id in (combo.get("edge_ids") or {}).items():
            edge = self.graph.edges.get(edge_id)
            if edge is None:
                continue
            source = self.graph.nodes.get(edge.source_id)
            target = self.graph.nodes.get(edge.target_id)
            edge_records.append({
                "id": edge.id,
                "source": source.name if source else edge.source_id,
                "target": target.name if target else edge.target_id,
                "edge_type": edge.edge_type,
                "weight": edge.weight,
                "description": edge.description,
            })

        node_names = [node.name for node in nodes]
        anchor_node = self.graph.nodes.get(combo["anchor"])
        anchor_name = anchor_node.name if anchor_node else combo["anchor"]
        edge_types = [record["edge_type"] for record in edge_records]
        score = float(components["score"])
        description_parts = []
        if node_names:
            description_parts.append("объединить узлы: " + ", ".join(node_names))
        if edge_records:
            description_parts.append(
                "связи: "
                + "; ".join(
                    f"{item['source']} -[{item['edge_type']}]-> {item['target']}"
                    for item in edge_records
                )
            )
        description = (
            f"Гипотеза для задачи «{task_text}»: "
            + (". ".join(description_parts) if description_parts else "комбинация узлов не найдена")
            + f". Оценка: {score:.3f}."
        )

        metadata = {
            "source": "knowledge_hypothesis_engine",
            "task": task_text,
            "anchor": combo["anchor"],
            "anchor_name": anchor_name,
            "components": {
                key: round(float(value), 6)
                for key, value in components.items()
                if isinstance(value, (int, float))
            },
            "node_ids": list(node_ids),
            "node_names": list(node_names),
            "edge_ids": [record["id"] for record in edge_records],
            "edge_types": edge_types,
            "edges": edge_records,
            "path": dict(combo.get("path") or {}),
            "path_names": path_names,
            "candidates_evaluated": int(combo.get("candidates_evaluated", 1)),
        }
        combination = Combination(
            id=stable_id("combo", *sorted(node_ids), task_text),
            nodes=nodes,
            metadata={
                "task": task_text,
                "anchor": combo["anchor"],
                "anchor_name": anchor_name,
                "components": metadata["components"],
                "path": dict(combo.get("path") or {}),
                "edge_ids": metadata["edge_ids"],
                "edge_types": edge_types,
            },
        )
        hypothesis = Hypothesis(
            id=stable_id("hyp", task_text, combination.id),
            task_description=task_text,
            source_combination=combination,
            modifications=[f"add_{name}" for name in node_names[1:]],
            description=description,
            predicted_score=score,
            status=HypothesisStatus.PROPOSED,
            metadata=metadata,
        )
        return hypothesis

    def generate_hypothesis(self, task_text: str) -> Optional[Hypothesis]:
        """[ru] Найти одну лучшую гипотезу для текста задачи."""
        """[en] Find the single best hypothesis for a task text."""
        task = " ".join(str(task_text or "").strip().split())
        if not task or not self.graph.nodes:
            self.last_trace = {
                "found": False,
                "reason": "empty_task" if not task else "empty_graph",
                "task": task,
            }
            return None

        task_vector = embed_text(task)
        candidates = self.candidate_nodes()
        if not candidates:
            self.last_trace = {
                "found": False,
                "reason": "no_candidates",
                "task": task,
            }
            return None

        ranked_anchors = self._rank_anchors(candidates, task_vector)
        anchor_limit = min(len(ranked_anchors), self.num_candidates)

        best_combo: Optional[Dict[str, Any]] = None
        best_components: Dict[str, Any] = {}
        best_score = -1.0
        seen_combinations: Set[Tuple[str, ...]] = set()
        evaluated = 0
        top_summaries: List[Dict[str, Any]] = []

        for anchor_index, (anchor, anchor_scores) in enumerate(
            ranked_anchors[:anchor_limit]
        ):
            combo = self._bfs_combination(anchor.id, task_vector)
            key = tuple(sorted(combo["node_ids"]))
            if key in seen_combinations:
                continue
            seen_combinations.add(key)
            components = evaluate_combination(
                self.graph, combo["node_ids"], task_vector
            )
            evaluated += 1
            summary = {
                "anchor": anchor.id,
                "anchor_name": anchor.name,
                "anchor_score": round(anchor_scores["combined"], 6),
                "node_ids": list(combo["node_ids"]),
                "node_names": [
                    self.graph.nodes[node_id].name
                    for node_id in combo["node_ids"]
                    if node_id in self.graph.nodes
                ],
                "score": round(float(components["score"]), 6),
                "components": {
                    key_name: round(float(value), 6)
                    for key_name, value in components.items()
                    if isinstance(value, (int, float))
                },
            }
            top_summaries.append(summary)
            if float(components["score"]) > best_score:
                best_score = float(components["score"])
                best_combo = dict(combo)
                best_combo["anchor_index"] = anchor_index
                best_combo["candidates_evaluated"] = evaluated
                best_components = components

        if best_combo is None:
            self.last_trace = {
                "found": False,
                "reason": "no_combinations",
                "task": task,
                "candidates_evaluated": evaluated,
            }
            return None

        best_combo["candidates_evaluated"] = evaluated
        top_summaries.sort(
            key=lambda item: (
                -item["score"],
                -item["components"].get("node_sim", 0.0),
                item["anchor"],
            )
        )
        hypothesis = self._build_hypothesis(task, best_combo, task_vector)
        # [ru] Сохраняем финальное число проверенных комбинаций в метаданные.
        # [en] Store the final evaluated count in metadata.
        hypothesis.metadata["candidates_evaluated"] = evaluated
        hypothesis.source_combination.metadata["candidates_evaluated"] = evaluated
        self.last_trace = {
            "found": True,
            "task": task,
            "hypothesis_id": hypothesis.id,
            "anchor": best_combo["anchor"],
            "anchor_name": self.graph.nodes[best_combo["anchor"]].name,
            "score": round(float(hypothesis.predicted_score), 6),
            "components": {
                key: round(float(value), 6)
                for key, value in best_components.items()
                if isinstance(value, (int, float))
            },
            "node_ids": list(hypothesis.metadata["node_ids"]),
            "node_names": list(hypothesis.metadata["node_names"]),
            "edge_ids": list(hypothesis.metadata["edge_ids"]),
            "edge_types": list(hypothesis.metadata["edge_types"]),
            "path": dict(best_combo.get("path") or {}),
            "candidates_evaluated": evaluated,
            "top_candidates": top_summaries[:5],
        }
        return hypothesis

    # [ru] Псевдонимы для удобства и совместимости с легаси-неймингом.
    # [en] Convenience aliases compatible with legacy naming.
    def search(self, task_text: str) -> Optional[Hypothesis]:
        return self.generate_hypothesis(task_text)

    def find_hypothesis(self, task_text: str) -> Optional[Hypothesis]:
        return self.generate_hypothesis(task_text)


def find_hypothesis(
    task_text: str,
    graph: Optional[KnowledgeGraph] = None,
    **options: Any,
) -> Optional[Hypothesis]:
    """[ru] Удобная функция: построить движок и найти гипотезу."""
    """[en] Convenience function: build an engine and find a hypothesis."""
    engine = HypothesisEngine(graph, **options)
    return engine.generate_hypothesis(task_text)


__all__ = [
    "ALLOWED_NODE_TYPES",
    "BFS_MAX_DEPTH",
    "EDGE_RELEVANCE_THRESHOLD",
    "EVALUATION_WEIGHTS",
    "EXCLUDED_NAME_PATTERNS",
    "MAX_NODES",
    "NUM_CANDIDATES",
    "HypothesisEngine",
    "evaluate_combination",
    "find_hypothesis",
    "is_excluded_name",
]
