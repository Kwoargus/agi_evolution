# agi_evolution/knowledge/understanding/engine.py
"""
[ru] Движок понимания входной задачи.

Схема:
  1. анализ формулировки задачи через эмбеддинг-поиск узлов и связей графа;
  2. keyword-поиск как вспомогательный (отключается при неудаче);
  3. выделение ключевых сущностей и связей между ними;
  4. выработка корректировок/уточнений и вопросов пользователю только при
     нехватке сущностей/связей или при наличии ответов пользователя.
     Если сущности и связи найдены, ``clarified_task`` не дополняется.

Модуль зависит только от domain и слоя knowledge (stdlib).
[en] Task-understanding engine: embedding search for key entities and relations,
auxiliary keyword fallback, corrections/questions only when needed or answered.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

from agi_evolution.domain.entities.knowledge_graph import (
    KnowledgeEdge,
    KnowledgeGraph,
    KnowledgeNode,
    cosine_similarity,
    embed_text,
    normalize_text,
)
from agi_evolution.domain.entities.knowledge_task import (
    TaskEntity,
    TaskRelation,
    TaskUnderstanding,
)
from agi_evolution.knowledge.keyword import (
    keyword_search_edges,
    keyword_search_nodes,
)


class TaskUnderstandingEngine:
    """
    [ru] Понимание задачи как эмбеддинг-поиск сущностей и связей в графе.
    [en] Embedding-based task understanding over a knowledge graph.
    """

    def __init__(
        self,
        graph: KnowledgeGraph,
        *,
        max_entities: int = 5,
        max_relations: int = 8,
        entity_min_similarity: float = 0.12,
        edge_min_similarity: float = 0.05,
        max_keyword_matches: int = 8,
        excluded_patterns: Optional[Sequence[str]] = None,
    ) -> None:
        self.graph = graph
        self.max_entities = max(1, int(max_entities))
        self.max_relations = max(1, int(max_relations))
        self.entity_min_similarity = float(entity_min_similarity)
        self.edge_min_similarity = float(edge_min_similarity)
        self.max_keyword_matches = max(1, int(max_keyword_matches))
        self.excluded_patterns = tuple(excluded_patterns or ())
        self.last_trace: Dict[str, Any] = {}

    # --------------------------------------------------------------- entities
    def _semantic_entities(
        self,
        task: str,
        task_vector: Sequence[float],
    ) -> List[Tuple[KnowledgeNode, float]]:
        if not self.graph.nodes:
            return []
        scored = self.graph.search_nodes(
            task,
            excluded_patterns=self.excluded_patterns or None,
            limit=max(self.max_entities * 3, 12),
            min_similarity=0.0,
        )
        if not scored:
            # [ru] Поиск по embed_text без порога (на случай нулевого вектора).
            # [en] Fallback cosine scan without threshold.
            scored = [
                (node, cosine_similarity(task_vector, node.embedding))
                for node in self.graph.nodes.values()
                if not (
                    self.excluded_patterns
                    and self.graph._excluded(node.name, self.excluded_patterns)
                )
            ]
            scored.sort(key=lambda item: (-item[1], item[0].id))
        return [
            (node, float(similarity))
            for node, similarity in scored
            if float(similarity) >= self.entity_min_similarity
        ]

    def _keyword_nodes(self, task: str) -> Tuple[List[Tuple[KnowledgeNode, float]], bool]:
        matches = keyword_search_nodes(
            self.graph,
            task,
            limit=self.max_keyword_matches,
            excluded_patterns=self.excluded_patterns or None,
        )
        if not matches:
            # [ru] Неудачный keyword-поиск отключается, круг не сужается.
            # [en] Failed keyword search is disabled; no narrowing.
            return [], True
        return matches, False

    # -------------------------------------------------------------- relations
    def _relations_between(
        self,
        entity_ids: Sequence[str],
        task_vector: Sequence[float],
    ) -> List[TaskRelation]:
        if len(entity_ids) < 2:
            return []
        wanted = set(entity_ids)
        relations: List[TaskRelation] = []
        seen = set()
        for edge in self.graph.edges.values():
            if edge.source_id not in wanted or edge.target_id not in wanted:
                continue
            if edge.source_id == edge.target_id or edge.id in seen:
                continue
            source = self.graph.nodes.get(edge.source_id)
            target = self.graph.nodes.get(edge.target_id)
            if source is None or target is None:
                continue
            similarity = cosine_similarity(task_vector, edge.embedding)
            relations.append(
                TaskRelation(
                    source=source.name,
                    target=target.name,
                    edge_type=edge.edge_type,
                    weight=float(edge.weight),
                    description=edge.description,
                    similarity=float(similarity),
                    edge_id=edge.id,
                )
            )
            seen.add(edge.id)
        return relations

    def _semantic_relations(
        self,
        task: str,
        task_vector: Sequence[float],
        entity_ids: Sequence[str],
    ) -> List[TaskRelation]:
        wanted = set(entity_ids)
        scored: List[Tuple[KnowledgeEdge, float]] = []
        if self.graph.edges:
            for raw in self.graph.search_edges(
                task,
                limit=max(self.max_relations * 3, 12),
                min_similarity=0.0,
            ):
                edge, similarity = raw
                if wanted and (
                    edge.source_id not in wanted or edge.target_id not in wanted
                ):
                    continue
                if wanted and edge.source_id == edge.target_id:
                    continue
                scored.append((edge, float(similarity)))
        relations: List[TaskRelation] = []
        seen = set()
        for edge, similarity in scored:
            if similarity < self.edge_min_similarity or edge.id in seen:
                continue
            source = self.graph.nodes.get(edge.source_id)
            target = self.graph.nodes.get(edge.target_id)
            if source is None or target is None:
                continue
            relations.append(
                TaskRelation(
                    source=source.name,
                    target=target.name,
                    edge_type=edge.edge_type,
                    weight=float(edge.weight),
                    description=edge.description,
                    similarity=float(similarity),
                    edge_id=edge.id,
                )
            )
            seen.add(edge.id)
        return relations

    def _sort_relations(self, relations: Sequence[TaskRelation]) -> List[TaskRelation]:
        return sorted(
            relations,
            key=lambda item: (
                -float(item.similarity),
                -float(item.weight),
                item.source,
                item.target,
                item.edge_type,
            ),
        )[: self.max_relations]

    # ------------------------------------------------------------------ public
    def understand(
        self,
        task_text: Any,
        *,
        answers: Optional[Dict[str, Any]] = None,
        corrections: Optional[Sequence[str]] = None,
    ) -> TaskUnderstanding:
        """
        [ru] Выполнить понимание задачи.

        ``answers``/``corrections`` применяются как уточнения пользователя.
        Автоматические корректировки и вопросы добавляются только когда
        найдено недостаточно сущностей или связей.
        [en] Understand the task. User answers/corrections are applied; automatic
        corrections/questions only when entities or relations are missing.
        """
        task = " ".join(str(task_text or "").strip().split())
        if not task:
            understanding = TaskUnderstanding(task="", clarified_task="")
            self.last_trace = {
                "task": "",
                "entities": [],
                "relations": [],
                "keyword_search_disabled": True,
                "corrections": [],
                "questions": [],
            }
            return understanding

        task_vector = embed_text(task)
        semantic_nodes = self._semantic_entities(task, task_vector)
        keyword_nodes, keyword_disabled = self._keyword_nodes(task)

        combined: Dict[str, Tuple[KnowledgeNode, float, str]] = {}
        for node, similarity in semantic_nodes:
            if node.id not in combined:
                combined[node.id] = (node, similarity, "semantic")
        keyword_matches_summary: List[Dict[str, Any]] = []
        for node, overlap in keyword_nodes:
            keyword_matches_summary.append({
                "node_id": node.id,
                "name": node.name,
                "overlap": round(float(overlap), 6),
            })
            if node.id not in combined:
                combined[node.id] = (node, 0.0, "keyword")

        # [ru] Семантические сущности приоритетнее keyword-only; итоговый лимит.
        # [en] Semantic entities first; keyword-only fills remaining slots.
        ordered_nodes = sorted(
            combined.values(),
            key=lambda item: (
                0 if item[2] == "semantic" else 1,
                -float(item[1]),
                item[0].id,
            ),
        )[: self.max_entities]

        entities = [
            TaskEntity(
                name=node.name,
                node_id=node.id,
                node_type=node.node_type,
                similarity=float(similarity),
                properties=list(node.properties),
                source=source,
            )
            for node, similarity, source in ordered_nodes
        ]
        entity_ids = [entity.node_id for entity in entities if entity.node_id]
        relations = self._sort_relations(
            self._relations_between(entity_ids, task_vector)
        )
        if not relations and entities:
            relations = self._sort_relations(
                self._semantic_relations(task, task_vector, entity_ids)
            )
            if not relations:
                # [ru] Если среди сущностей связей нет, берём семантические
                #     связи по задаче без ограничения на сущности.
                # [en] Fallback to semantic edges without entity restriction.
                relations = self._sort_relations(
                    self._semantic_relations(task, task_vector, [])
                )

        corrections_list: List[str] = []
        questions: List[str] = []
        if not entities:
            corrections_list.append(
                "Уточнение: в графе знаний не найдено ключевых сущностей задачи; "
                "требуется дополнительное описание объекта и цели."
            )
            questions.append("Какие ключевые объекты и условия содержит задача?")
        elif not relations:
            corrections_list.append(
                "Уточнение: между найденными сущностями не выявлено связей; "
                "уточните их отношения и роль в задаче."
            )
            questions.append("Как связаны сущности задачи между собой?")

        applied_user_corrections: List[str] = []
        normalized_answers = dict(answers or {})
        if normalized_answers:
            for key in sorted(normalized_answers, key=str):
                value = normalized_answers[key]
                if value in (None, "", [], {}):
                    continue
                applied_user_corrections.append(
                    f"Ответ пользователя ({key}): {value}"
                )
        for correction in corrections or ():
            clean = " ".join(str(correction or "").strip().split())
            if clean:
                applied_user_corrections.append(clean)
        corrections_list.extend(applied_user_corrections)

        clarified_task = task
        if corrections_list:
            clarified_task = f"{task} | " + " | ".join(corrections_list)

        metadata = {
            "semantic_entity_ids": [
                node.id for node, _ in semantic_nodes
            ],
            "keyword_matches": keyword_matches_summary,
            "keyword_search_disabled": bool(keyword_disabled),
            "entity_count": len(entities),
            "relation_count": len(relations),
            "entity_min_similarity": self.entity_min_similarity,
            "edge_min_similarity": self.edge_min_similarity,
            "search_method": "semantic+keyword" if not keyword_disabled else "semantic",
        }
        understanding = TaskUnderstanding(
            task=task,
            clarified_task=clarified_task,
            entities=entities,
            relations=relations,
            corrections=corrections_list,
            questions=questions,
            answers=normalized_answers,
            metadata=metadata,
        )
        self.last_trace = {
            "task": task,
            "clarified_task": understanding.clarified_task,
            "entities": [entity.to_dict() for entity in entities],
            "relations": [relation.to_dict() for relation in relations],
            "corrections": list(corrections_list),
            "questions": list(questions),
            "keyword_search_disabled": bool(keyword_disabled),
            "keyword_matches": keyword_matches_summary,
            "needs_user_input": understanding.needs_user_input,
            "embedding": list(understanding.embedding or []),
        }
        return understanding


__all__ = ["TaskUnderstandingEngine"]
