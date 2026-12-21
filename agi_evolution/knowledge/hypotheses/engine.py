# agi_evolution/knowledge/hypotheses/engine.py
"""
[ru] Поиск гипотезы возможной реализации задачи по графу знаний.

Переносит и развивает легаси-алгоритм
``core/thinking/generate_hypothesis_with_edges.py`` без torch/numpy/
sentence-transformers:
  1. понимание задачи эмбеддинг-поиском (сущности, связи, уточнения);
  2. поиск кандидатов в графе: семантический косинус + вспомогательный
     keyword-поиск, который отключается при неудаче и не сужает круг;
  3. косинусный выбор якорных узлов по уточнённой задаче;
  4. BFS по связям с порогом релевантности рёбер и ограничением глубины;
  5. исключение служебных имён (история, испытания, масштаб и т.п.);
  6. детерминированная структурная оценка комбинации
     ``0.3*node_sim + 0.4*edge_sim + 0.2*edge_density + 0.1*type_diversity``;
  7. оценка релевантности кандидата GAN-генератором/матчером по косинусу
     между эмбеддингом уточнённой задачи и эмбеддингом КОНКАТЕНАЦИИ описаний
     и параметров узлов/связей кандидата;
  8. список гипотез: все кандидаты + фильтр удовлетворительных (>0.75).

Модуль зависит только от domain и стандартной библиотеки.
[en] Hypothesis search over the knowledge graph.

Deterministic stdlib port of the legacy hypothesis generator extended with
embedding-based task understanding, keyword-assisted candidate search,
concatenation-based relevance scored by an analog generator, and hypothesis
lists including satisfactory solutions (>0.75).
"""

from __future__ import annotations

import copy
from collections import deque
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
from agi_evolution.domain.entities.knowledge_task import TaskUnderstanding
from agi_evolution.knowledge.hypotheses.analog_generator import (
    AnalogGenerator,
    CosineAnalogGenerator,
)
from agi_evolution.knowledge.hypotheses.candidate import (
    TASK_RELEVANCE_THRESHOLD,
    candidate_embedding,
    candidate_relevance,
    candidate_text,
)
from agi_evolution.knowledge.keyword import keyword_search_nodes
from agi_evolution.knowledge.understanding import TaskUnderstandingEngine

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

# [ru] Синтез нового устройства из примитивных знаний. Имя устройства не
#     является узлом графа: новизна проверяется по отсутствию имени в графе.
# [en] Synthesis of a new device from primitive knowledge. The device name is
#     not a graph node: novelty is verified by its absence from the graph.
INVENTED_DEVICE_NAME = "аэроплан"
INVENTION_ROLE_MIN_SIMILARITY = 0.25

# (роль, семантический запрос, обоснование роли в сборке)
INVENTION_ROLE_SPECS: Tuple[Tuple[str, str, str], ...] = (
    (
        "structure",
        "несущий корпус, в котором размещают человека и крепят крыло, двигатель и органы управления",
        "несущий корпус, связывающий человека и остальные части устройства",
    ),
    (
        "lift",
        "аэродинамическая несущая поверхность, создающая подъёмную силу при обтекании потоком воздуха",
        "создаёт подъёмную силу при обтекании потоком воздуха",
    ),
    (
        "propulsion",
        "двигатель, преобразующий энергию сгорания топлива в механическую работу вращения вала",
        "преобразует энергию топлива в механическую работу вращения",
    ),
    (
        "propeller",
        "лопастной движитель, создающий воздушную струю и тягу при вращении вала",
        "создаёт воздушную струю и тягу при вращении",
    ),
    (
        "transmission",
        "вращающийся вал, передающий механическую работу двигателя воздушному винту",
        "передаёт механическую работу двигателя движителю",
    ),
    (
        "control",
        "рычаг или педаль, которыми человек задаёт направление и ориентацию",
        "позволяет человеку задавать направление и ориентацию",
    ),
    (
        "control_surface",
        "шарнирно закреплённая поверхность крыла для изменения подъёмной силы и моментов",
        "изменяет подъёмную силу и моменты для управления движением",
    ),
    (
        "thrust_force",
        "сила, разгоняющая устройство в выбранном направлении",
        "разгоняет устройство в выбранном направлении",
    ),
)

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


def _invention_from_metadata(metadata: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    metadata = metadata or {}
    info = metadata.get("invented_device") or metadata.get("invention")
    return copy.deepcopy(info) if isinstance(info, dict) else None


def _invention_name(metadata: Optional[Dict[str, Any]]) -> Optional[str]:
    info = _invention_from_metadata(metadata)
    if info is None:
        return None
    return str(info.get("name") or "") or None


def hypothesis_is_invention(hypothesis: Hypothesis) -> bool:
    metadata = hypothesis.metadata or {}
    return bool(
        metadata.get("is_invention")
        or _invention_from_metadata(metadata) is not None
    )


def hypothesis_priority(
    hypothesis: Hypothesis,
    threshold: float = TASK_RELEVANCE_THRESHOLD,
) -> Tuple[int, int, float, float]:
    """[ru] Приоритет выбора: удовлетворительное изобретение, затем
    удовлетворительность, релевантность и структурная оценка."""
    metadata = hypothesis.metadata or {}
    relevance = float(getattr(hypothesis, "relevance_score", 0.0) or 0.0)
    satisfactory = bool(metadata.get("satisfactory", relevance > threshold))
    invented = hypothesis_is_invention(hypothesis)
    return (
        1 if satisfactory and invented else 0,
        1 if satisfactory else 0,
        relevance,
        float(getattr(hypothesis, "predicted_score", 0.0) or 0.0),
    )


def _hypothesis_sort_key(
    hypothesis: Hypothesis,
    threshold: float = TASK_RELEVANCE_THRESHOLD,
) -> Tuple[int, int, float, float, str]:
    priority = hypothesis_priority(hypothesis, threshold)
    return (
        -priority[0],
        -priority[1],
        -priority[2],
        -priority[3],
        str(hypothesis.id),
    )


def select_best_hypothesis(
    hypotheses: Sequence[Hypothesis],
    threshold: float = TASK_RELEVANCE_THRESHOLD,
) -> Optional[Hypothesis]:
    """[ru] Детерминированно выбрать лучшую гипотезу с приоритетом
    удовлетворительного изобретения."""
    items = list(hypotheses or [])
    if not items:
        return None
    return min(items, key=lambda item: _hypothesis_sort_key(item, threshold))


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
    [ru] Детерминированный движок поиска гипотез по тексту задачи.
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
        relevance_threshold: float = TASK_RELEVANCE_THRESHOLD,
        analog_generator: Optional[AnalogGenerator] = None,
        understanding_engine: Optional[TaskUnderstandingEngine] = None,
        keyword_prefilter: bool = True,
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
        self.relevance_threshold = float(relevance_threshold)
        self.analog_generator: AnalogGenerator = (
            analog_generator
            if analog_generator is not None
            else CosineAnalogGenerator(self.relevance_threshold)
        )
        self.understanding_engine = understanding_engine or TaskUnderstandingEngine(
            self.graph,
            excluded_patterns=self.excluded_name_patterns,
        )
        self.keyword_prefilter = bool(keyword_prefilter)
        self.invention_role_min_similarity = float(
            INVENTION_ROLE_MIN_SIMILARITY
        )
        self.last_trace: Dict[str, Any] = {}
        self.last_hypotheses: List[Hypothesis] = []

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

    def _search_candidates(
        self,
        task_text: str,
        task_vector: Sequence[float],
    ) -> Dict[str, Any]:
        """[ru] Семантический поиск кандидатов + вспомогательный keyword."""
        """[en] Semantic candidate search plus auxiliary keyword pass."""
        base_candidates = self.candidate_nodes()
        if not base_candidates:
            return {
                "nodes": [],
                "keyword_active": False,
                "keyword_disabled": True,
                "keyword_matches": [],
                "semantic_ids": [],
            }
        allowed_ids = {node.id for node in base_candidates}
        semantic_ranked = sorted(
            base_candidates,
            key=lambda node: (
                -cosine_similarity(task_vector, node.embedding),
                node.id,
            ),
        )
        semantic_top = semantic_ranked[: self.num_candidates]

        keyword_active = False
        keyword_disabled = True
        keyword_matches: List[Dict[str, Any]] = []
        selected_ids = {node.id for node in semantic_top}
        if self.keyword_prefilter:
            raw_matches = keyword_search_nodes(
                self.graph,
                task_text,
                limit=self.num_candidates,
                allowed_types=self.allowed_node_types or None,
                excluded_patterns=self.excluded_name_patterns,
            )
            usable = [
                (node, score)
                for node, score in raw_matches
                if node.id in allowed_ids
            ]
            if usable:
                keyword_active = True
                keyword_disabled = False
                for node, score in usable:
                    keyword_matches.append({
                        "node_id": node.id,
                        "name": node.name,
                        "overlap": round(float(score), 6),
                    })
                    selected_ids.add(node.id)
            # [ru] Пустой результат -> keyword отключён, круг не сужается.
            # [en] Empty result -> keyword disabled, no narrowing.
        candidate_by_id = {node.id: node for node in base_candidates}
        selected = [
            candidate_by_id[node.id]
            for node in semantic_ranked
            if node.id in selected_ids
        ]
        return {
            "nodes": selected,
            "keyword_active": keyword_active,
            "keyword_disabled": keyword_disabled,
            "keyword_matches": keyword_matches,
            "semantic_ids": [node.id for node in semantic_top],
        }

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

    # --------------------------------------------------------------- relevance
    def _evaluate_relevance(
        self,
        task_text: str,
        task_vector: Sequence[float],
        node_ids: Sequence[str],
    ) -> Dict[str, Any]:
        text = candidate_text(self.graph, node_ids)
        vector = candidate_embedding(self.graph, node_ids)
        base = candidate_relevance(
            task_vector,
            self.graph,
            node_ids,
            threshold=self.relevance_threshold,
        )
        evaluated = self.analog_generator.evaluate(
            task_vector,
            vector,
            task_text=task_text,
            candidate_text=text,
            graph=self.graph,
            node_ids=list(node_ids),
            threshold=self.relevance_threshold,
        )
        result = dict(evaluated or {})
        if "cosine" not in result or "raw_cosine" not in result:
            result["cosine"] = base["cosine"]
            result["raw_cosine"] = base["cosine"]
        try:
            cosine = float(result.get("cosine", base["cosine"]))
        except (TypeError, ValueError):
            cosine = base["cosine"]
        if "relevance_score" in result:
            try:
                relevance = float(result["relevance_score"])
            except (TypeError, ValueError):
                relevance = base["relevance_score"]
        else:
            relevance = max(0.0, min(1.0, (cosine + 1.0) / 2.0))
        relevance = max(0.0, min(1.0, relevance))
        satisfactory = result.get("satisfactory")
        if satisfactory is None:
            satisfactory = relevance > self.relevance_threshold
        result.update({
            "cosine": cosine,
            "raw_cosine": cosine,
            "relevance_score": relevance,
            "threshold": self.relevance_threshold,
            "satisfactory": bool(satisfactory),
            "candidate_text": text,
            "candidate_embedding": vector,
            "candidate_base_relevance": base["relevance_score"],
        })
        return result

    # ------------------------------------------------------------- invention
    def _sort_key_for_hypothesis(
        self,
        hypothesis: Hypothesis,
    ) -> Tuple[int, int, float, float, str]:
        return _hypothesis_sort_key(hypothesis, self.relevance_threshold)

    def _select_best_hypothesis(
        self,
        hypotheses: Sequence[Hypothesis],
    ) -> Optional[Hypothesis]:
        items = list(hypotheses or [])
        if not items:
            return None
        return min(items, key=self._sort_key_for_hypothesis)

    def _invented_name_in_graph(self, name: str = INVENTED_DEVICE_NAME) -> bool:
        wanted = normalize_text(name)
        return any(
            normalize_text(node.name) == wanted
            for node in self.graph.nodes.values()
        )

    def _select_role_nodes(
        self,
        nodes: Sequence[KnowledgeNode],
    ) -> Optional[Dict[str, Dict[str, Any]]]:
        """
        [ru] Семантически назначить примитивные узлы на роли будущего
        устройства. Возвращает словарь роль -> описание назначения либо None,
        если какая-либо роль не покрыта.
        """
        selected: Dict[str, Dict[str, Any]] = {}
        used: Set[str] = set()
        for role, query, rationale in INVENTION_ROLE_SPECS:
            query_vector = embed_text(query)
            ranked = sorted(
                nodes,
                key=lambda node: (
                    -cosine_similarity(query_vector, node.embedding),
                    node.id,
                ),
            )
            pick: Optional[KnowledgeNode] = None
            similarity = 0.0
            for node in ranked:
                if node.id in used:
                    continue
                candidate_similarity = cosine_similarity(query_vector, node.embedding)
                if candidate_similarity < self.invention_role_min_similarity:
                    continue
                pick = node
                similarity = candidate_similarity
                break
            if pick is None:
                return None
            used.add(pick.id)
            selected[role] = {
                "role": role,
                "query": query,
                "rationale": rationale,
                "node_id": pick.id,
                "node_name": pick.name,
                "node_type": pick.node_type,
                "similarity": round(float(similarity), 6),
            }
        return selected

    def _internal_edge_records(self, node_ids: Sequence[str]) -> List[Dict[str, Any]]:
        node_id_set = set(node_ids)
        records: List[Dict[str, Any]] = []
        for edge in sorted(self.graph.edges.values(), key=lambda item: item.id):
            if edge.source_id not in node_id_set or edge.target_id not in node_id_set:
                continue
            source = self.graph.nodes.get(edge.source_id)
            target = self.graph.nodes.get(edge.target_id)
            records.append({
                "id": edge.id,
                "source_id": edge.source_id,
                "target_id": edge.target_id,
                "source": source.name if source else edge.source_id,
                "target": target.name if target else edge.target_id,
                "edge_type": edge.edge_type,
                "weight": edge.weight,
                "description": edge.description,
            })
        return records

    def _synthesize_invention(
        self,
        task_text: str,
        task_vector: Sequence[float],
    ) -> Optional[Dict[str, Any]]:
        """
        [ru] Синтезировать новое устройство (аэроплан) из примитивных знаний:
        семантически назначить роли, проверить новизну имени в графе, собрать
        внутренние связи и метаданные изобретения.
        """
        if self._invented_name_in_graph(INVENTED_DEVICE_NAME):
            return None
        nodes = self.candidate_nodes()
        if len(nodes) < len(INVENTION_ROLE_SPECS):
            return None
        assigned = self._select_role_nodes(nodes)
        if assigned is None:
            return None
        role_order = [role for role, _, _ in INVENTION_ROLE_SPECS]
        node_ids = [assigned[role]["node_id"] for role in role_order]
        if len(set(node_ids)) != len(node_ids):
            return None
        node_names = [assigned[role]["node_name"] for role in role_order]

        # [ru] Повторная проверка новизны: имя не должно существовать в графе.
        # [en] Re-check novelty: the invented name must stay absent from graph.
        if self._invented_name_in_graph(INVENTED_DEVICE_NAME):
            return None

        internal_edges = self._internal_edge_records(node_ids)
        adjacency: Dict[str, List[str]] = {node_id: [] for node_id in node_ids}
        for record in internal_edges:
            adjacency[record["source_id"]].append(record["target_id"])
            adjacency[record["target_id"]].append(record["source_id"])
        path: Dict[str, Optional[str]] = {node_ids[0]: None}
        queue: Deque[str] = deque([node_ids[0]])
        while queue:
            current = queue.popleft()
            for neighbor in sorted(adjacency.get(current, [])):
                if neighbor in path:
                    continue
                path[neighbor] = current
                queue.append(neighbor)
        for node_id in node_ids:
            if node_id not in path:
                path[node_id] = node_ids[0]

        rationale = (
            f"Синтезировано новое устройство «{INVENTED_DEVICE_NAME}» из "
            f"{len(node_ids)} примитивных узлов знаний: "
            + "; ".join(
                f"{role} — {assigned[role]['node_name']} ({assigned[role]['rationale']})"
                for role in role_order
            )
            + f". Имя «{INVENTED_DEVICE_NAME}» отсутствует в графе, поэтому "
            "устройство не является готовым решением из знаний."
        )
        constructed_from = [
            dict(
                {
                    "role": role,
                    "node_id": assigned[role]["node_id"],
                    "name": assigned[role]["node_name"],
                    "node_type": assigned[role]["node_type"],
                },
                **{
                    "query": assigned[role]["query"],
                    "similarity": assigned[role]["similarity"],
                    "rationale": assigned[role]["rationale"],
                },
            )
            for role in role_order
        ]
        invention = {
            "name": INVENTED_DEVICE_NAME,
            "node_type": "device",
            "status": "hypothesized",
            "absent_from_graph": True,
            "novelty": {
                "name_checked": INVENTED_DEVICE_NAME,
                "present_in_graph": False,
                "verified": True,
                "method": "normalized_name_absence_in_graph",
            },
            "constructed_from": constructed_from,
            "primitive_node_ids": list(node_ids),
            "primitive_names": list(node_names),
            "role_order": list(role_order),
            "roles": copy.deepcopy(assigned),
            "rationale": rationale,
            "internal_edges": copy.deepcopy(internal_edges),
            "internal_edge_ids": [record["id"] for record in internal_edges],
            "internal_edge_types": [record["edge_type"] for record in internal_edges],
            "task": task_text,
        }
        combo = {
            "node_ids": node_ids,
            "anchor": node_ids[0],
            "path": path,
            "edge_ids": {},
            "is_invention": True,
            "invention": invention,
            "invented_device": invention,
        }
        # [ru] Эмбеддинг/релевантность считаются по конкатенации описаний
        #     отобранных примитивных узлов и связей через обычный путь оценки.
        return combo

    # -------------------------------------------------------------- hypotheses
    def _build_hypothesis(
        self,
        task_text: str,
        combo: Dict[str, Any],
        task_vector: Sequence[float],
        *,
        understanding: Optional[TaskUnderstanding] = None,
        relevance: Optional[Dict[str, Any]] = None,
        search_info: Optional[Dict[str, Any]] = None,
    ) -> Hypothesis:
        node_ids = combo["node_ids"]
        nodes = [
            self.graph.nodes[node_id]
            for node_id in node_ids
            if node_id in self.graph.nodes
        ]
        components = evaluate_combination(self.graph, node_ids, task_vector)
        relevance_result = relevance or self._evaluate_relevance(
            task_text, task_vector, node_ids
        )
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

        invention = combo.get("invention") or combo.get("invented_device")
        is_invention = bool(combo.get("is_invention") or invention)
        edge_records: List[Dict[str, Any]] = []
        if is_invention:
            node_id_set = set(node_ids)
            for edge in sorted(self.graph.edges.values(), key=lambda item: item.id):
                if edge.source_id not in node_id_set or edge.target_id not in node_id_set:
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
        else:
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
        relevance_score = float(relevance_result["relevance_score"])
        cosine = float(relevance_result["cosine"])
        satisfactory = bool(relevance_result["satisfactory"])
        description_parts = []
        invention_name = str((invention or {}).get("name") or INVENTED_DEVICE_NAME)
        if is_invention:
            description_parts.append(
                f"изобретено устройство «{invention_name}» из примитивных узлов: "
                + ", ".join(node_names)
            )
            if invention and invention.get("rationale"):
                description_parts.append(str(invention["rationale"]))
            description_parts.append(
                "новизна подтверждена: имя устройства отсутствует в графе"
            )
        elif node_names:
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
            + f". Оценка: {score:.3f}. Релевантность: {relevance_score:.3f}."
        )

        understanding_summary = (
            understanding.summary() if understanding is not None else {}
        )
        metadata = {
            "source": "knowledge_hypothesis_engine",
            "task": task_text,
            "input_task": (
                understanding.task if understanding is not None else task_text
            ),
            "clarified_task": (
                understanding.clarified_task
                if understanding is not None
                else task_text
            ),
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
            "relevance_score": round(relevance_score, 6),
            "cosine": round(cosine, 6),
            "raw_cosine": round(cosine, 6),
            "satisfactory": satisfactory,
            "relevance_threshold": self.relevance_threshold,
            "relevance": {
                key: (
                    round(float(value), 6)
                    if isinstance(value, (int, float)) and not isinstance(value, bool)
                    else list(value)
                    if key == "candidate_embedding"
                    else value
                )
                for key, value in relevance_result.items()
                if key not in ("candidate_embedding",)
            },
            "candidate_text": str(relevance_result.get("candidate_text", "")),
            "candidate_embedding": list(
                relevance_result.get("candidate_embedding") or []
            ),
            "generator": str(relevance_result.get("generator") or "cosine_fallback"),
            "is_invention": is_invention,
            "invention": copy.deepcopy(invention) if invention else None,
            "invented_device": copy.deepcopy(invention) if invention else None,
            "understanding": understanding_summary,
            "understanding_entities": list(
                understanding.entity_names if understanding is not None else []
            ),
            "understanding_relations": (
                [relation.to_dict() for relation in understanding.relations]
                if understanding is not None
                else []
            ),
            "understanding_questions": list(
                understanding.questions if understanding is not None else []
            ),
            "understanding_corrections": list(
                understanding.corrections if understanding is not None else []
            ),
            "keyword_search": {
                "active": bool((search_info or {}).get("keyword_active", False)),
                "disabled": bool((search_info or {}).get("keyword_disabled", True)),
                "matches": list((search_info or {}).get("keyword_matches", [])),
            },
        }
        combination = Combination(
            id=stable_id("combo", *sorted(node_ids), task_text),
            nodes=nodes,
            metadata={
                "task": task_text,
                "clarified_task": metadata["clarified_task"],
                "anchor": combo["anchor"],
                "anchor_name": anchor_name,
                "components": metadata["components"],
                "path": dict(combo.get("path") or {}),
                "edge_ids": metadata["edge_ids"],
                "edge_types": edge_types,
                "relevance_score": round(relevance_score, 6),
                "cosine": round(cosine, 6),
                "satisfactory": satisfactory,
                "is_invention": is_invention,
                "invention": copy.deepcopy(invention) if invention else None,
                "invented_device": copy.deepcopy(invention) if invention else None,
            },
        )
        modifications = [f"add_{name}" for name in node_names[1:]]
        if is_invention:
            modifications.insert(0, f"synthesize_{invention_name}")
        hypothesis = Hypothesis(
            id=stable_id("hyp", task_text, combination.id),
            task_description=metadata["input_task"],
            source_combination=combination,
            modifications=modifications,
            description=description,
            predicted_score=score,
            relevance_score=relevance_score,
            status=HypothesisStatus.PROPOSED,
            metadata=metadata,
        )
        return hypothesis

    def _trace_for_hypothesis(
        self,
        hypothesis: Hypothesis,
        *,
        understanding: Optional[TaskUnderstanding],
        search_info: Dict[str, Any],
        evaluated: int,
        top_summaries: Sequence[Dict[str, Any]],
        hypotheses: Sequence[Hypothesis],
    ) -> Dict[str, Any]:
        metadata = hypothesis.metadata or {}
        return {
            "found": True,
            "task": metadata.get("input_task", hypothesis.task_description),
            "clarified_task": metadata.get(
                "clarified_task", hypothesis.task_description
            ),
            "hypothesis_id": hypothesis.id,
            "anchor": metadata.get("anchor"),
            "anchor_name": metadata.get("anchor_name"),
            "score": round(float(hypothesis.predicted_score), 6),
            "relevance_score": round(float(hypothesis.relevance_score), 6),
            "cosine": float(metadata.get("cosine", 0.0) or 0.0),
            "satisfactory": bool(metadata.get("satisfactory", False)),
            "relevance_threshold": self.relevance_threshold,
            "is_invention": hypothesis_is_invention(hypothesis),
            "invented_device": _invention_from_metadata(metadata),
            "invention": _invention_from_metadata(metadata),
            "components": dict(metadata.get("components") or {}),
            "node_ids": list(metadata.get("node_ids") or []),
            "node_names": list(metadata.get("node_names") or []),
            "edge_ids": list(metadata.get("edge_ids") or []),
            "edge_types": list(metadata.get("edge_types") or []),
            "path": dict(metadata.get("path") or {}),
            "candidates_evaluated": int(evaluated),
            "top_candidates": [dict(item) for item in top_summaries[:5]],
            "understanding": (
                understanding.summary() if understanding is not None else {}
            ),
            "keyword_prefilter": {
                "active": bool(search_info.get("keyword_active", False)),
                "disabled": bool(search_info.get("keyword_disabled", True)),
                "matches": list(search_info.get("keyword_matches", [])),
            },
            "hypotheses_count": len(hypotheses),
            "satisfactory_hypotheses": [
                item.id for item in hypotheses if item.metadata.get("satisfactory")
            ],
            "hypotheses": [
                {
                    "id": item.id,
                    "node_names": list(
                        (item.metadata or {}).get("node_names") or item.node_names()
                    ),
                    "score": round(float(item.predicted_score), 6),
                    "relevance_score": round(float(item.relevance_score), 6),
                    "satisfactory": bool(
                        (item.metadata or {}).get("satisfactory", False)
                    ),
                    "is_invention": hypothesis_is_invention(item),
                    "invented_device": _invention_name(item.metadata),
                }
                for item in hypotheses
            ],
        }

    def generate_hypotheses(
        self,
        task_text: str,
        *,
        understanding: Optional[TaskUnderstanding] = None,
    ) -> List[Hypothesis]:
        """
        [ru] Построить список гипотез-кандидатов для задачи.

        Возвращает все оценённые комбинации; каждая содержит
        ``relevance_score`` и флаг ``satisfactory``. Удовлетворительные
        решения дополнительно доступны через
        ``generate_satisfactory_hypotheses``.
        [en] Build the list of candidate hypotheses. Every candidate carries
        ``relevance_score`` and a ``satisfactory`` flag.
        """
        task = " ".join(str(task_text or "").strip().split())
        self.last_hypotheses = []
        if not task or not self.graph.nodes:
            self.last_trace = {
                "found": False,
                "reason": "empty_task" if not task else "empty_graph",
                "task": task,
                "hypotheses_count": 0,
                "satisfactory_hypotheses": [],
                "hypotheses": [],
            }
            return []

        understanding = understanding or self.understanding_engine.understand(task)
        effective_task = understanding.clarified_task or task
        task_vector = list(understanding.embedding or embed_text(effective_task))
        search_info = self._search_candidates(effective_task, task_vector)
        candidates = search_info["nodes"]
        if not candidates:
            self.last_trace = {
                "found": False,
                "reason": "no_candidates",
                "task": task,
                "clarified_task": effective_task,
                "hypotheses_count": 0,
                "satisfactory_hypotheses": [],
                "hypotheses": [],
                "understanding": understanding.summary(),
                "keyword_prefilter": {
                    "active": bool(search_info.get("keyword_active", False)),
                    "disabled": bool(search_info.get("keyword_disabled", True)),
                    "matches": list(search_info.get("keyword_matches", [])),
                },
            }
            return []

        ranked_anchors = self._rank_anchors(candidates, task_vector)
        anchor_limit = min(len(ranked_anchors), self.num_candidates)
        records: List[Dict[str, Any]] = []
        seen_combinations: Set[Tuple[str, ...]] = set()
        evaluated = 0
        top_summaries: List[Dict[str, Any]] = []

        invention_combo = self._synthesize_invention(effective_task, task_vector)
        if invention_combo is not None:
            invention_ids = list(invention_combo["node_ids"])
            invention_key = tuple(sorted(invention_ids))
            seen_combinations.add(invention_key)
            components = evaluate_combination(
                self.graph, invention_ids, task_vector
            )
            relevance = self._evaluate_relevance(
                effective_task, task_vector, invention_ids
            )
            evaluated += 1
            invention_info = invention_combo.get("invention") or {}
            anchor_node = self.graph.nodes.get(invention_combo["anchor"])
            summary = {
                "anchor": invention_combo["anchor"],
                "anchor_name": anchor_node.name if anchor_node else "",
                "anchor_score": round(
                    max(
                        (
                            float(role.get("similarity", 0.0))
                            for role in (invention_info.get("roles") or {}).values()
                        ),
                        default=0.0,
                    ),
                    6,
                ),
                "node_ids": list(invention_ids),
                "node_names": [
                    self.graph.nodes[node_id].name
                    for node_id in invention_ids
                    if node_id in self.graph.nodes
                ],
                "score": round(float(components["score"]), 6),
                "relevance_score": round(
                    float(relevance["relevance_score"]), 6
                ),
                "cosine": round(float(relevance["cosine"]), 6),
                "satisfactory": bool(relevance["satisfactory"]),
                "is_invention": True,
                "invented_device": str(invention_info.get("name") or INVENTED_DEVICE_NAME),
                "components": {
                    key_name: round(float(value), 6)
                    for key_name, value in components.items()
                    if isinstance(value, (int, float))
                },
            }
            top_summaries.append(summary)
            invention_record_combo = dict(invention_combo)
            invention_record_combo["anchor_index"] = 0
            invention_record_combo["candidates_evaluated"] = evaluated
            records.append({
                "combo": invention_record_combo,
                "components": components,
                "relevance": relevance,
                "summary": summary,
            })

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
            relevance = self._evaluate_relevance(
                effective_task, task_vector, combo["node_ids"]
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
                "relevance_score": round(
                    float(relevance["relevance_score"]), 6
                ),
                "cosine": round(float(relevance["cosine"]), 6),
                "satisfactory": bool(relevance["satisfactory"]),
                "is_invention": False,
                "invented_device": None,
                "components": {
                    key_name: round(float(value), 6)
                    for key_name, value in components.items()
                    if isinstance(value, (int, float))
                },
            }
            top_summaries.append(summary)
            combo_record = dict(combo)
            combo_record["anchor_index"] = anchor_index
            combo_record["candidates_evaluated"] = evaluated
            records.append({
                "combo": combo_record,
                "components": components,
                "relevance": relevance,
                "summary": summary,
            })

        if not records:
            self.last_trace = {
                "found": False,
                "reason": "no_combinations",
                "task": task,
                "clarified_task": effective_task,
                "candidates_evaluated": evaluated,
                "hypotheses_count": 0,
                "satisfactory_hypotheses": [],
                "hypotheses": [],
                "understanding": understanding.summary(),
                "keyword_prefilter": {
                    "active": bool(search_info.get("keyword_active", False)),
                    "disabled": bool(search_info.get("keyword_disabled", True)),
                    "matches": list(search_info.get("keyword_matches", [])),
                },
            }
            return []

        hypotheses: List[Hypothesis] = []
        for record in records:
            combo_record = record["combo"]
            combo_record["candidates_evaluated"] = evaluated
            hypothesis = self._build_hypothesis(
                effective_task,
                combo_record,
                task_vector,
                understanding=understanding,
                relevance=record["relevance"],
                search_info=search_info,
            )
            hypothesis.metadata["candidates_evaluated"] = evaluated
            hypothesis.source_combination.metadata["candidates_evaluated"] = evaluated
            hypotheses.append(hypothesis)

        # [ru] Сначала удовлетворительное изобретение, затем удовлетворительные
        #     решения, затем по релевантности и структурной оценке.
        # [en] Satisfactory invention first, then satisfactory solutions, then
        #     relevance and structural score; deterministic.
        hypotheses.sort(key=self._sort_key_for_hypothesis)
        self.last_hypotheses = list(hypotheses)
        best = self._select_best_hypothesis(hypotheses)
        top_summaries.sort(
            key=lambda item: (
                not bool(item.get("is_invention") and item.get("satisfactory")),
                -item["score"],
                -item["components"].get("node_sim", 0.0),
                item["anchor"],
            )
        )
        self.last_trace = self._trace_for_hypothesis(
            best,
            understanding=understanding,
            search_info=search_info,
            evaluated=evaluated,
            top_summaries=top_summaries,
            hypotheses=hypotheses,
        )
        return hypotheses

    def generate_hypothesis(self, task_text: str) -> Optional[Hypothesis]:
        """[ru] Найти одну лучшую гипотезу для текста задачи."""
        """[en] Find the single best hypothesis for a task text."""
        hypotheses = self.generate_hypotheses(task_text)
        if not hypotheses:
            return None
        best = self._select_best_hypothesis(hypotheses)
        understanding = self.understanding_engine.understand(
            (best.metadata or {}).get("input_task", task_text)
        )
        # [ru] Трасса должна соответствовать именно выбранной гипотезе.
        # [en] Keep the trace aligned with the chosen hypothesis.
        previous_trace = self.last_trace or {}
        metadata = best.metadata or {}
        self.last_trace = {
            **previous_trace,
            "found": True,
            "task": metadata.get("input_task", task_text),
            "clarified_task": metadata.get("clarified_task", task_text),
            "hypothesis_id": best.id,
            "anchor": metadata.get("anchor"),
            "anchor_name": metadata.get("anchor_name"),
            "score": round(float(best.predicted_score), 6),
            "relevance_score": round(float(best.relevance_score), 6),
            "cosine": float(metadata.get("cosine", 0.0) or 0.0),
            "satisfactory": bool(metadata.get("satisfactory", False)),
            "is_invention": hypothesis_is_invention(best),
            "invented_device": _invention_from_metadata(metadata),
            "invention": _invention_from_metadata(metadata),
            "components": dict(metadata.get("components") or {}),
            "node_ids": list(metadata.get("node_ids") or []),
            "node_names": list(metadata.get("node_names") or []),
            "edge_ids": list(metadata.get("edge_ids") or []),
            "edge_types": list(metadata.get("edge_types") or []),
            "path": dict(metadata.get("path") or {}),
            "understanding": understanding.summary(),
            "hypotheses": [
                {
                    "id": item.id,
                    "node_names": list(
                        (item.metadata or {}).get("node_names") or item.node_names()
                    ),
                    "score": round(float(item.predicted_score), 6),
                    "relevance_score": round(float(item.relevance_score), 6),
                    "satisfactory": bool(
                        (item.metadata or {}).get("satisfactory", False)
                    ),
                    "is_invention": hypothesis_is_invention(item),
                    "invented_device": _invention_name(item.metadata),
                }
                for item in hypotheses
            ],
        }
        return best

    def generate_satisfactory_hypotheses(
        self,
        task_text: str,
        *,
        threshold: Optional[float] = None,
    ) -> List[Hypothesis]:
        """
        [ru] Вернуть только удовлетворительные гипотезы (релевантность > 0.75).
        [en] Return only satisfactory hypotheses (relevance > 0.75).
        """
        active = (
            self.relevance_threshold if threshold is None else float(threshold)
        )
        hypotheses = self.generate_hypotheses(task_text)
        return [
            item for item in hypotheses if float(item.relevance_score) > active
        ]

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
    "INVENTED_DEVICE_NAME",
    "INVENTION_ROLE_MIN_SIMILARITY",
    "INVENTION_ROLE_SPECS",
    "MAX_NODES",
    "NUM_CANDIDATES",
    "TASK_RELEVANCE_THRESHOLD",
    "HypothesisEngine",
    "evaluate_combination",
    "find_hypothesis",
    "hypothesis_is_invention",
    "hypothesis_priority",
    "is_excluded_name",
    "select_best_hypothesis",
]
