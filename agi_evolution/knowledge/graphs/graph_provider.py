# agi_evolution/knowledge/graphs/graph_provider.py
"""
[ru] Провайдер знаний для мышления поверх графа знаний.

Реализует порт ``domain.ports.KnowledgeProvider`` (``retrieve``, ``analogize``,
``predict``) и дополнительно умеет искать гипотезу (``hypothesize``) через
``HypothesisEngine``. Совместим с простыми записями
``InMemoryKnowledgeProvider`` через ``add_entry``: запись превращается в узел
графа с действием в метаданных.

Модуль зависит только от domain и соседних модулей слоя knowledge.
[en] Knowledge provider for thinking backed by the knowledge graph.

Implements the ``KnowledgeProvider`` port and exposes ``hypothesize`` via the
``HypothesisEngine``. Simple entry-style knowledge can be added with
``add_entry``. Knowledge layer only.
"""

from __future__ import annotations

import copy
from typing import Any, Dict, Iterable, List, Optional, Sequence

from agi_evolution.domain.entities.knowledge_graph import (
    KnowledgeEdge,
    KnowledgeGraph,
    KnowledgeNode,
    cosine_similarity,
    embed_text,
    normalize_text,
)
from agi_evolution.domain.entities.knowledge_hypothesis import Hypothesis
from agi_evolution.domain.entities.knowledge_task import TaskUnderstanding
from agi_evolution.domain.values.action import Action, Perception
from agi_evolution.knowledge.graphrag import build_seed_knowledge_graph
from agi_evolution.knowledge.hypotheses import HypothesisEngine, select_best_hypothesis
from agi_evolution.knowledge.keyword import keyword_search_nodes


def _text_tokens(text: Any) -> set:
    return {
        token
        for token in normalize_text(text).replace("-", " ").split()
        if len(token) >= 3
    }


def _task_text(task: Any, perception: Optional[Perception] = None) -> str:
    text = " ".join(str(task or "").strip().split())
    if text:
        return text
    if isinstance(perception, (dict, Perception)):
        context = perception.get("context") if isinstance(perception.get("context"), dict) else {}
        for value in (
            context.get("task"),
            context.get("goal"),
            perception.get("event_description"),
        ):
            if value:
                return " ".join(str(value).strip().split())
    return ""


class KnowledgeGraphProvider:
    """
    [ru] Источник знаний и гипотез на основе графа знаний.
    [en] Knowledge and hypothesis provider backed by a knowledge graph.
    """

    def __init__(
        self,
        graph: Optional[KnowledgeGraph] = None,
        *,
        entries: Optional[Iterable[Dict[str, Any]]] = None,
        engine: Optional[HypothesisEngine] = None,
        default_action: str = "investigate",
        hypothesis_engine_options: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.graph: KnowledgeGraph = (
            graph if graph is not None else build_seed_knowledge_graph()
        )
        self.default_action = str(default_action or "investigate")
        self.engine: HypothesisEngine = engine or HypothesisEngine(
            self.graph, **(hypothesis_engine_options or {})
        )
        self.last_hypothesis: Optional[Hypothesis] = None
        self.last_hypotheses: List[Hypothesis] = []
        self.last_understanding: Optional[TaskUnderstanding] = None
        self.last_trace: Dict[str, Any] = {}
        self.last_retrieval_trace: Dict[str, Any] = {}
        self._hypothesis_cache: Dict[str, Hypothesis] = {}
        self._hypotheses_cache: Dict[str, List[Hypothesis]] = {}
        self._hypothesis_traces: Dict[str, Dict[str, Any]] = {}
        for entry in entries or []:
            if isinstance(entry, dict):
                self.add_entry(
                    str(entry.get("task") or ""),
                    str(entry.get("action") or self.default_action),
                    tags=list(entry.get("tags") or []),
                    params=dict(entry.get("params") or {}),
                    score=float(entry.get("score", 1.0) or 1.0),
                    description=str(entry.get("description") or ""),
                )

    # ------------------------------------------------------------- compatibility
    def add_entry(
        self,
        task: str,
        action: str,
        *,
        tags: Optional[List[str]] = None,
        params: Optional[Dict[str, Any]] = None,
        score: float = 1.0,
        description: str = "",
    ) -> Optional[KnowledgeNode]:
        """[ru] Добавить запись «задача -> действие» как узел графа."""
        """[en] Add a legacy-style "task -> action" record as a graph node."""
        name = " ".join(str(task or "").strip().split())
        if not name:
            return None
        metadata = {
            "source": "entry",
            "action": str(action or self.default_action),
            "action_params": dict(params or {}),
            "entry_score": float(score),
        }
        for key, value in dict(params or {}).items():
            metadata.setdefault(f"param_{key}", value)
        node = self.graph.ensure_node(
            name,
            "task",
            description or name,
            list(tags or []),
            metadata=metadata,
            action=str(action or self.default_action),
            action_params=dict(params or {}),
            entry_score=float(score),
        )
        self._hypothesis_cache.clear()
        self._hypotheses_cache.clear()
        self._hypothesis_traces.clear()
        return node

    # ------------------------------------------------------------------ helpers
    def _node_action(self, node: KnowledgeNode) -> str:
        for value in (
            node.metadata.get("action"),
            node.parameters.get("action"),
        ):
            if value:
                return str(value)
        return self.default_action

    def _node_params(self, node: KnowledgeNode) -> Dict[str, Any]:
        params: Dict[str, Any] = {}
        for source in (node.parameters.get("action_params"), node.metadata.get("action_params")):
            if isinstance(source, dict):
                params.update(source)
        params.setdefault("node_id", node.id)
        params.setdefault("node_name", node.name)
        params.setdefault("node_type", node.node_type)
        return params

    def _candidate(
        self,
        node: KnowledgeNode,
        similarity: float,
        *,
        score_scale: float = 1.0,
    ) -> Dict[str, Any]:
        weighted = float(similarity) * float(score_scale)
        return {
            "task": node.name,
            "name": node.name,
            "node_id": node.id,
            "node_name": node.name,
            "node_type": node.node_type,
            "description": node.description,
            "tags": list(node.properties),
            "properties": list(node.properties),
            "similarity": round(float(similarity), 6),
            "retrieval_score": round(weighted, 6),
            "score": round(weighted, 6),
            "action": self._node_action(node),
            "params": self._node_params(node),
            "source": "knowledge_graph",
        }

    def _rank_nodes(self, task: str, limit: int) -> List[Any]:
        query = embed_text(task)
        excluded = self.engine.excluded_name_patterns
        keyword_matches = keyword_search_nodes(
            self.graph,
            task,
            limit=max(1, int(limit)) * 4,
            excluded_patterns=excluded or None,
        )
        keyword_ids = {node.id for node, _ in keyword_matches}
        # [ru] Неудачный keyword-поиск отключается и не сужает кандидатов.
        # [en] Failed keyword search is disabled and does not narrow candidates.
        keyword_active = bool(keyword_ids)
        self.last_retrieval_trace: Dict[str, Any] = {
            "task": task,
            "keyword_active": keyword_active,
            "keyword_disabled": not keyword_active,
            "keyword_matches": [
                node.name for node, _ in keyword_matches
            ],
        }
        scored: List[tuple] = []
        for node in self.graph.nodes.values():
            if self.graph._excluded(node.name, excluded):
                continue
            similarity = cosine_similarity(query, node.embedding)
            try:
                score_scale = float(node.metadata.get("entry_score", 1.0))
            except (TypeError, ValueError):
                score_scale = 1.0
            keyword_bonus = 1.0 if node.id in keyword_ids else 0.0
            scored.append((
                -(similarity * score_scale),
                -similarity,
                -keyword_bonus,
                node.id,
                node,
                similarity,
                score_scale,
            ))
        scored.sort(key=lambda item: item[:4])
        return [
            (node, similarity, score_scale)
            for _, _, _, _, node, similarity, score_scale in scored[: max(1, int(limit))]
        ]

    # --------------------------------------------------------------- retrieval
    def retrieve(
        self,
        task: str,
        perception: Perception,
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        """[ru] Найти узлы графа, близкие к тексту задачи."""
        """[en] Retrieve graph nodes close to the task text."""
        query = _task_text(task, perception)
        if not query or not self.graph.nodes:
            return []
        understanding = self.understand(query)
        effective = understanding.clarified_task or query
        ranked = self._rank_nodes(effective, limit)
        self.last_retrieval_trace["understanding"] = understanding.summary()
        return [
            self._candidate(node, similarity, score_scale=score_scale)
            for node, similarity, score_scale in ranked
        ]

    def analogize(
        self,
        task: str,
        candidates: List[Dict[str, Any]],
        limit: int = 3,
    ) -> List[Dict[str, Any]]:
        """[ru] Построить структурные аналогии для кандидатов."""
        """[en] Build structural analogies for retrieved candidates."""
        query_text = _task_text(task)
        task_vector = embed_text(query_text)
        task_tokens = _text_tokens(query_text)
        excluded = self.engine.excluded_name_patterns
        analogies: List[Dict[str, Any]] = []

        for candidate in candidates or []:
            if not isinstance(candidate, dict):
                continue
            node = self.graph.get_node(
                str(
                    candidate.get("node_id")
                    or candidate.get("node_name")
                    or candidate.get("name")
                    or candidate.get("task")
                    or ""
                )
            )
            if node is None:
                try:
                    similarity = float(candidate.get("similarity", candidate.get("retrieval_score", 0.0)))
                except (TypeError, ValueError):
                    similarity = 0.0
                analogies.append({
                    "source": candidate,
                    "candidate": candidate,
                    "task": candidate.get("task"),
                    "similarity": round(similarity, 6),
                    "mapping": {},
                    "action": str(candidate.get("action") or self.default_action),
                    "params": dict(candidate.get("params") or {}),
                })
                continue

            direct = cosine_similarity(task_vector, node.embedding)
            relations: List[Dict[str, Any]] = []
            neighbor_names: List[str] = []
            neighbor_sims: List[float] = []
            for edge in sorted(
                self.graph.incident_edges(node.id),
                key=lambda item: item.id,
            ):
                neighbor_id = edge.target_id if edge.source_id == node.id else edge.source_id
                neighbor = self.graph.nodes.get(neighbor_id)
                if neighbor is None or neighbor.id == node.id:
                    continue
                if self.graph._excluded(neighbor.name, excluded):
                    continue
                relation = "out" if edge.source_id == node.id else "in"
                neighbor_names.append(neighbor.name)
                neighbor_sims.append(cosine_similarity(task_vector, neighbor.embedding))
                relations.append({
                    "edge_id": edge.id,
                    "edge_type": edge.edge_type,
                    "direction": relation,
                    "neighbor_id": neighbor.id,
                    "neighbor_name": neighbor.name,
                    "weight": edge.weight,
                })
            structural = (
                sum(neighbor_sims) / len(neighbor_sims) if neighbor_sims else 0.0
            )
            similarity = 0.75 * direct + 0.25 * structural if neighbor_sims else direct
            node_tokens = _text_tokens(
                " ".join([node.name, node.description, " ".join(node.properties)])
            )
            shared_properties = sorted(task_tokens & node_tokens)
            params = self._node_params(node)
            params.update(dict(candidate.get("params") or {}))
            analogies.append({
                "source": candidate,
                "candidate": candidate,
                "node_id": node.id,
                "task": candidate.get("task") or node.name,
                "similarity": round(float(similarity), 6),
                "mapping": {
                    "node_id": node.id,
                    "node_name": node.name,
                    "node_type": node.node_type,
                    "properties": list(node.properties),
                    "shared_properties": shared_properties,
                    "neighbors": neighbor_names,
                    "relations": relations,
                },
                "action": str(candidate.get("action") or self._node_action(node)),
                "params": params,
            })

        analogies.sort(
            key=lambda item: (
                -float(item.get("similarity", 0.0)),
                str(item.get("node_id") or ""),
                str(item.get("task") or ""),
            )
        )
        return analogies[: max(1, int(limit))]

    # -------------------------------------------------------------- hypothesis
    def understand(
        self,
        task: str,
        perception: Optional[Perception] = None,
    ) -> TaskUnderstanding:
        """[ru] Понимание задачи: сущности, связи, корректировки и вопросы."""
        """[en] Understand the task: entities, relations, corrections/questions."""
        text = _task_text(task, perception)
        understanding = self.engine.understanding_engine.understand(text)
        self.last_understanding = understanding
        if understanding.questions:
            self.last_trace = {
                "found": False,
                "reason": "needs_user_input",
                "task": text,
                "clarified_task": understanding.clarified_task,
                "understanding": understanding.summary(),
            }
        return understanding

    def _remember_hypotheses(
        self,
        text: str,
        hypotheses: List[Hypothesis],
        best: Optional[Hypothesis],
        trace: Dict[str, Any],
    ) -> None:
        self.last_hypotheses = list(hypotheses)
        self.last_hypothesis = best
        self.last_trace = copy.deepcopy(trace)
        if len(self._hypotheses_cache) >= 64:
            oldest = next(iter(self._hypotheses_cache))
            self._hypotheses_cache.pop(oldest, None)
            self._hypothesis_cache.pop(oldest, None)
            self._hypothesis_traces.pop(oldest, None)
        self._hypotheses_cache[text] = copy.deepcopy(list(hypotheses))
        if best is not None:
            self._hypothesis_cache[text] = copy.deepcopy(best)
        self._hypothesis_traces[text] = copy.deepcopy(trace)

    def hypothesize(
        self,
        task: str,
        perception: Optional[Perception] = None,
    ) -> Optional[Hypothesis]:
        """[ru] Найти лучшую гипотезу для текста задачи по графу знаний."""
        """[en] Find the best hypothesis for the task text using the graph."""
        text = _task_text(task, perception)
        if not text:
            self.last_hypothesis = None
            self.last_hypotheses = []
            self.last_trace = {"found": False, "reason": "empty_task", "task": ""}
            return None
        if text in self._hypothesis_cache:
            hypotheses = self._hypotheses_cache.get(text, [])
            hypothesis = copy.deepcopy(self._hypothesis_cache[text])
            self.last_hypotheses = copy.deepcopy(hypotheses)
            self.last_hypothesis = hypothesis
            self.last_trace = copy.deepcopy(self._hypothesis_traces.get(text, {}))
            return hypothesis
        hypothesis = self.engine.generate_hypothesis(text)
        hypotheses = list(self.engine.last_hypotheses)
        trace = copy.deepcopy(self.engine.last_trace)
        if hypothesis is not None:
            self._remember_hypotheses(text, hypotheses, hypothesis, trace)
        else:
            self.last_hypothesis = None
            self.last_hypotheses = list(hypotheses)
            self.last_trace = trace
        return hypothesis

    def hypotheses(
        self,
        task: str,
        perception: Optional[Perception] = None,
        *,
        satisfactory_only: bool = False,
    ) -> List[Hypothesis]:
        """[ru] Список гипотез для задачи (опционально только >0.75)."""
        """[en] Hypothesis list for the task (optionally satisfactory only)."""
        text = _task_text(task, perception)
        if not text:
            self.last_hypotheses = []
            self.last_hypothesis = None
            self.last_trace = {"found": False, "reason": "empty_task", "task": ""}
            return []
        if text in self._hypotheses_cache:
            hypotheses = copy.deepcopy(self._hypotheses_cache[text])
            self.last_hypotheses = list(hypotheses)
            if hypotheses:
                self.last_hypothesis = select_best_hypothesis(
                    hypotheses,
                    threshold=float(
                        getattr(self.engine, "relevance_threshold", 0.75)
                    ),
                )
            self.last_trace = copy.deepcopy(self._hypothesis_traces.get(text, {}))
        else:
            hypotheses = self.engine.generate_hypotheses(text)
            trace = copy.deepcopy(self.engine.last_trace)
            best = None
            if hypotheses:
                best = select_best_hypothesis(
                    hypotheses,
                    threshold=float(
                        getattr(self.engine, "relevance_threshold", 0.75)
                    ),
                )
            self._remember_hypotheses(text, hypotheses, best, trace)
        if satisfactory_only:
            threshold = float(getattr(self.engine, "relevance_threshold", 0.75))
            return [
                item
                for item in self.last_hypotheses
                if float(item.relevance_score) > threshold
            ]
        return list(self.last_hypotheses)

    def satisfactory_hypotheses(
        self,
        task: str,
        perception: Optional[Perception] = None,
    ) -> List[Hypothesis]:
        """[ru] Только удовлетворительные гипотезы (релевантность > 0.75)."""
        """[en] Only satisfactory hypotheses (relevance > 0.75)."""
        return self.hypotheses(task, perception, satisfactory_only=True)

    def search(self, task: str) -> Optional[Hypothesis]:
        return self.hypothesize(task)

    def find_hypothesis(self, task: str) -> Optional[Hypothesis]:
        return self.hypothesize(task)

    # --------------------------------------------------------------- prediction
    def predict(
        self,
        task: str,
        analogies: List[Dict[str, Any]],
        perception: Perception,
    ) -> Optional[Action]:
        """[ru] Выбрать действие по лучшей аналогии и гипотезе."""
        """[en] Choose an action from the best analogy and hypothesis."""
        if not analogies:
            return None
        best = analogies[0]
        kind = str(best.get("action") or self.default_action)
        params = dict(best.get("params") or {})
        params["task"] = _task_text(task, perception)
        try:
            params["similarity"] = round(float(best.get("similarity", 0.0)), 6)
        except (TypeError, ValueError):
            params["similarity"] = 0.0
        if "node_id" in best:
            params.setdefault("node_id", best["node_id"])
        if "task" in best and best["task"]:
            params.setdefault("node_name", best["task"])
        hypothesis = self.hypothesize(params["task"], perception)
        if hypothesis is not None:
            metadata = hypothesis.metadata or {}
            params["hypothesis_id"] = hypothesis.id
            params["hypothesis_score"] = round(float(hypothesis.predicted_score), 6)
            params["hypothesis_relevance_score"] = round(
                float(getattr(hypothesis, "relevance_score", 0.0) or 0.0), 6
            )
            params["hypothesis_satisfactory"] = bool(
                metadata.get("satisfactory", False)
            )
            params["hypothesis_description"] = hypothesis.description
            params["hypothesis_nodes"] = list(
                metadata.get("node_names") or hypothesis.node_names()
            )
            params["hypothesis_edge_types"] = list(metadata.get("edge_types") or [])
            params["hypothesis_is_invention"] = bool(
                metadata.get("is_invention")
                or metadata.get("invented_device")
                or metadata.get("invention")
            )
            invention = metadata.get("invented_device") or metadata.get("invention")
            if isinstance(invention, dict):
                params["invented_device"] = copy.deepcopy(invention)
                params["invention"] = copy.deepcopy(invention)
            params["hypothesis_count"] = len(self.last_hypotheses)
        return Action(kind=kind, params=params)


__all__ = ["KnowledgeGraphProvider"]
