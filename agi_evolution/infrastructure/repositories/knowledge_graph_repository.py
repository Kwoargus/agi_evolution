# agi_evolution/infrastructure/repositories/knowledge_graph_repository.py
"""
[ru] Хранилища графа знаний, гипотез и трассировки их поиска.

``InMemoryKnowledgeGraphRepository`` используется в тестах,
``PostgresKnowledgeGraphRepository`` — production-адаптер (psycopg2
создаётся лениво). Схема описана в
``persistence/migrations/0004_knowledge_thinking.sql``.
[en] Repositories for the knowledge graph, hypotheses and search traces.

In-memory implementation for tests, lazy-PostgreSQL adapter for production.
Infrastructure layer depends on domain only.
"""

from __future__ import annotations

import copy
import os
import re
from typing import Any, Dict, List, Optional, Sequence

from agi_evolution.domain.entities.knowledge_graph import KnowledgeGraph
from agi_evolution.domain.entities.knowledge_hypothesis import (
    Hypothesis,
    HypothesisStatus,
)


def _as_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _hypothesis_payload(hypothesis: Any) -> Dict[str, Any]:
    if isinstance(hypothesis, Hypothesis):
        return copy.deepcopy(hypothesis.to_dict())
    if isinstance(hypothesis, dict):
        return copy.deepcopy(dict(hypothesis))
    if hasattr(hypothesis, "to_dict"):
        return copy.deepcopy(dict(hypothesis.to_dict()))
    raise TypeError("hypothesis must be a Hypothesis or a dict")


def _trace_row(
    trace: Dict[str, Any],
    *,
    task: Optional[str] = None,
    hypothesis_id: Optional[str] = None,
) -> Dict[str, Any]:
    payload = copy.deepcopy(dict(trace or {}))
    row_task = task if task is not None else payload.get("task")
    row_hypothesis = (
        hypothesis_id if hypothesis_id is not None else payload.get("hypothesis_id")
    )
    return {
        "task": str(row_task or ""),
        "hypothesis_id": (
            str(row_hypothesis) if row_hypothesis not in (None, "") else None
        ),
        "score": _as_float(payload.get("score"), 0.0),
        "found": bool(payload.get("found", False)),
        "trace": payload,
    }


def _status_value(status: Any) -> Optional[str]:
    if status is None:
        return None
    if isinstance(status, HypothesisStatus):
        return status.value
    return str(status)


class InMemoryKnowledgeGraphRepository:
    """[ru] In-memory хранилище графа знаний, гипотез и трассировок."""
    """[en] In-memory repository for knowledge graph, hypotheses and traces."""

    def __init__(self) -> None:
        self.graphs: Dict[str, Dict[str, Any]] = {}
        self.hypotheses: Dict[str, Dict[str, Dict[str, Any]]] = {}
        self.traces: Dict[str, List[Dict[str, Any]]] = {}
        self._trace_seq: Dict[str, int] = {}

    def save_graph(
        self,
        graph: KnowledgeGraph,
        *,
        graph_id: str = "default",
    ) -> str:
        if not isinstance(graph, KnowledgeGraph):
            raise TypeError("graph must be a KnowledgeGraph")
        self.graphs[graph_id] = copy.deepcopy(graph.to_dict())
        return graph_id

    def load_graph(self, graph_id: str = "default") -> Optional[KnowledgeGraph]:
        data = self.graphs.get(graph_id)
        if data is None:
            return None
        return KnowledgeGraph.from_dict(copy.deepcopy(data))

    def delete_graph(self, graph_id: str = "default") -> bool:
        existed = (
            graph_id in self.graphs
            or graph_id in self.hypotheses
            or graph_id in self.traces
        )
        self.graphs.pop(graph_id, None)
        self.hypotheses.pop(graph_id, None)
        self.traces.pop(graph_id, None)
        self._trace_seq.pop(graph_id, None)
        return existed

    # -------------------------------------------------------------- hypotheses
    def save_hypothesis(
        self,
        hypothesis: Any,
        *,
        graph_id: str = "default",
        trace: Optional[Dict[str, Any]] = None,
    ) -> str:
        payload = _hypothesis_payload(hypothesis)
        hypothesis_id = str(payload.get("id") or "")
        if not hypothesis_id:
            raise ValueError("hypothesis has no id")
        payload["id"] = hypothesis_id
        self.hypotheses.setdefault(graph_id, {})[hypothesis_id] = payload
        if trace is not None:
            self.save_trace(
                trace,
                graph_id=graph_id,
                task=payload.get("task_description"),
                hypothesis_id=hypothesis_id,
            )
        return hypothesis_id

    def load_hypothesis(
        self,
        hypothesis_id: str,
        graph_id: str = "default",
    ) -> Optional[Hypothesis]:
        payload = self.hypotheses.get(graph_id, {}).get(str(hypothesis_id))
        if payload is None:
            return None
        return Hypothesis.from_dict(copy.deepcopy(payload))

    def list_hypotheses(
        self,
        graph_id: str = "default",
        *,
        status: Any = None,
        limit: Optional[int] = None,
    ) -> List[Hypothesis]:
        target_status = _status_value(status)
        items = [
            copy.deepcopy(item)
            for item in self.hypotheses.get(graph_id, {}).values()
            if target_status is None
            or str(item.get("status") or "") == target_status
        ]
        items.sort(
            key=lambda item: (
                -_as_float(item.get("predicted_score")),
                str(item.get("id") or ""),
            )
        )
        if limit is not None:
            items = items[: max(0, int(limit))]
        return [Hypothesis.from_dict(item) for item in items]

    def load_hypotheses(self, graph_id: str = "default", **kwargs: Any) -> List[Hypothesis]:
        return self.list_hypotheses(graph_id, **kwargs)

    def record_hypothesis(
        self,
        hypothesis: Any,
        *,
        graph_id: str = "default",
        trace: Optional[Dict[str, Any]] = None,
    ) -> str:
        return self.save_hypothesis(hypothesis, graph_id=graph_id, trace=trace)

    # ------------------------------------------------------------------ traces
    def save_trace(
        self,
        trace: Dict[str, Any],
        *,
        graph_id: str = "default",
        task: Optional[str] = None,
        hypothesis_id: Optional[str] = None,
    ) -> int:
        row = _trace_row(trace, task=task, hypothesis_id=hypothesis_id)
        seq = int(self._trace_seq.get(graph_id, 0)) + 1
        self._trace_seq[graph_id] = seq
        row["trace_id"] = seq
        self.traces.setdefault(graph_id, []).append(row)
        return seq

    def load_traces(
        self,
        graph_id: str = "default",
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        rows = self.traces.get(graph_id, [])
        max_rows = max(0, int(limit))
        if max_rows == 0:
            return []
        return copy.deepcopy(rows[-max_rows:])


class PostgresKnowledgeGraphRepository:
    """[ru] PostgreSQL-адаптер графа знаний. Соединение создаётся лениво."""
    """[en] PostgreSQL adapter for the knowledge graph. Lazy connection."""

    def __init__(
        self,
        dsn: Optional[str] = None,
        *,
        schema: str = "agi_evolution",
        host: str = "localhost",
        port: int = 5432,
        dbname: str = "postgres",
        user: str = "postgres",
        password: Optional[str] = None,
    ) -> None:
        self.dsn = dsn or os.environ.get("AGI_DB_DSN")
        self.schema = schema
        self.host = host
        self.port = port
        self.dbname = dbname
        self.user = user
        self.password = (
            password
            if password is not None
            else os.environ.get("AGI_DB_PASSWORD", "postgres")
        )
        self._conn = None

    # ---------------------------------------------------------------- connect
    def connect(self):
        if self._conn is not None and getattr(self._conn, "closed", 0) == 0:
            return self._conn
        import psycopg2  # local import: infrastructure stays import-safe

        if self.dsn:
            self._conn = psycopg2.connect(self.dsn)
        else:
            self._conn = psycopg2.connect(
                host=self.host,
                port=self.port,
                dbname=self.dbname,
                user=self.user,
                password=self.password,
            )
        self._conn.autocommit = False
        return self._conn

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def ensure_schema(self) -> None:
        from agi_evolution.infrastructure.repositories.bot_repository import (
            apply_schema_migrations,
        )

        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", self.schema) is None:
            raise ValueError(f"invalid PostgreSQL schema name: {self.schema!r}")
        conn = self.connect()
        try:
            apply_schema_migrations(conn, self.schema)
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    # ------------------------------------------------------------------- graph
    def save_graph(
        self,
        graph: KnowledgeGraph,
        *,
        graph_id: str = "default",
    ) -> str:
        if not isinstance(graph, KnowledgeGraph):
            raise TypeError("graph must be a KnowledgeGraph")
        from psycopg2.extras import Json

        payload = graph.to_dict()
        nodes = [node for node in payload.get("nodes", []) if isinstance(node, dict)]
        edges = [edge for edge in payload.get("edges", []) if isinstance(edge, dict)]
        conn = self.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    f"DELETE FROM {self.schema}.knowledge_graph_edges WHERE graph_id = %s",
                    (graph_id,),
                )
                cur.execute(
                    f"DELETE FROM {self.schema}.knowledge_graph_nodes WHERE graph_id = %s",
                    (graph_id,),
                )
                for node in nodes:
                    cur.execute(
                        f"""
                        INSERT INTO {self.schema}.knowledge_graph_nodes
                            (graph_id, node_id, name, node_type, description,
                             properties, embedding, parameters, metadata)
                        VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s::jsonb,
                                %s::jsonb, %s::jsonb)
                        """,
                        (
                            graph_id,
                            str(node.get("id") or ""),
                            str(node.get("name") or ""),
                            str(node.get("node_type") or "concept"),
                            str(node.get("description") or ""),
                            Json(node.get("properties") or []),
                            Json(node.get("embedding") or []),
                            Json(node.get("parameters") or {}),
                            Json(node.get("metadata") or {}),
                        ),
                    )
                for edge in edges:
                    cur.execute(
                        f"""
                        INSERT INTO {self.schema}.knowledge_graph_edges
                            (graph_id, edge_id, source_id, target_id, edge_type,
                             weight, description, embedding, metadata)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb)
                        """,
                        (
                            graph_id,
                            str(edge.get("id") or ""),
                            str(edge.get("source_id") or ""),
                            str(edge.get("target_id") or ""),
                            str(edge.get("edge_type") or "related_to"),
                            _as_float(edge.get("weight"), 0.5),
                            str(edge.get("description") or ""),
                            Json(edge.get("embedding") or []),
                            Json(edge.get("metadata") or {}),
                        ),
                    )
            conn.commit()
            return graph_id
        except Exception:
            conn.rollback()
            raise

    def load_graph(self, graph_id: str = "default") -> Optional[KnowledgeGraph]:
        from psycopg2.extras import RealDictCursor

        conn = self.connect()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                f"""
                SELECT node_id, name, node_type, description, properties,
                       embedding, parameters, metadata
                FROM {self.schema}.knowledge_graph_nodes
                WHERE graph_id = %s
                ORDER BY node_id
                """,
                (graph_id,),
            )
            node_rows = [dict(row) for row in cur.fetchall()]
            cur.execute(
                f"""
                SELECT edge_id, source_id, target_id, edge_type, weight,
                       description, embedding, metadata
                FROM {self.schema}.knowledge_graph_edges
                WHERE graph_id = %s
                ORDER BY edge_id
                """,
                (graph_id,),
            )
            edge_rows = [dict(row) for row in cur.fetchall()]
        if not node_rows and not edge_rows:
            return None
        nodes = [
            {
                "id": row["node_id"],
                "name": row["name"],
                "node_type": row["node_type"],
                "description": row["description"],
                "properties": list(row.get("properties") or []),
                "embedding": list(row.get("embedding") or []),
                "parameters": dict(row.get("parameters") or {}),
                "metadata": dict(row.get("metadata") or {}),
            }
            for row in node_rows
        ]
        edges = [
            {
                "id": row["edge_id"],
                "source_id": row["source_id"],
                "target_id": row["target_id"],
                "edge_type": row["edge_type"],
                "weight": _as_float(row.get("weight"), 0.5),
                "description": row["description"],
                "embedding": list(row.get("embedding") or []),
                "metadata": dict(row.get("metadata") or {}),
            }
            for row in edge_rows
        ]
        return KnowledgeGraph.from_dict({"nodes": nodes, "edges": edges})

    def delete_graph(self, graph_id: str = "default") -> bool:
        conn = self.connect()
        try:
            with conn.cursor() as cur:
                deleted = 0
                for table in (
                    "knowledge_thinking_traces",
                    "knowledge_hypotheses",
                    "knowledge_graph_edges",
                    "knowledge_graph_nodes",
                ):
                    cur.execute(
                        f"DELETE FROM {self.schema}.{table} WHERE graph_id = %s",
                        (graph_id,),
                    )
                    deleted += cur.rowcount or 0
            conn.commit()
            return deleted > 0
        except Exception:
            conn.rollback()
            raise

    # -------------------------------------------------------------- hypotheses
    def save_hypothesis(
        self,
        hypothesis: Any,
        *,
        graph_id: str = "default",
        trace: Optional[Dict[str, Any]] = None,
    ) -> str:
        from psycopg2.extras import Json

        payload = _hypothesis_payload(hypothesis)
        hypothesis_id = str(payload.get("id") or "")
        if not hypothesis_id:
            raise ValueError("hypothesis has no id")
        payload["id"] = hypothesis_id
        combination = payload.get("source_combination")
        if not isinstance(combination, dict):
            combination = {"id": str(payload.get("source_combination_id") or ""), "node_ids": []}
        combination_id = str(
            payload.get("source_combination_id") or combination.get("id") or ""
        )
        node_ids = [
            str(node.get("id"))
            for node in combination.get("nodes") or []
            if isinstance(node, dict) and node.get("id")
        ]
        if not node_ids:
            node_ids = [
                str(node_id)
                for node_id in combination.get("node_ids") or []
                if str(node_id)
            ]
        status = _status_value(payload.get("status")) or HypothesisStatus.PROPOSED.value
        conn = self.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    DELETE FROM {self.schema}.knowledge_hypotheses
                    WHERE graph_id = %s AND hypothesis_id = %s
                    """,
                    (graph_id, hypothesis_id),
                )
                cur.execute(
                    f"""
                    INSERT INTO {self.schema}.knowledge_hypotheses
                        (graph_id, hypothesis_id, combination_id, task_description,
                         node_ids, description, modifications, predicted_score,
                         actual_score, status, combination, embedding,
                         test_results, metadata, hypothesis_created_at)
                    VALUES (%s, %s, %s, %s, %s::jsonb, %s, %s::jsonb, %s, %s,
                            %s, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb, %s)
                    """,
                    (
                        graph_id,
                        hypothesis_id,
                        combination_id,
                        str(payload.get("task_description") or ""),
                        Json(node_ids),
                        str(payload.get("description") or ""),
                        Json(payload.get("modifications") or []),
                        _as_float(payload.get("predicted_score")),
                        _as_float(payload.get("actual_score")),
                        status,
                        Json(combination),
                        Json(payload.get("embedding") or []),
                        Json(payload.get("test_results") or []),
                        Json(payload.get("metadata") or {}),
                        _as_float(payload.get("created_at")),
                    ),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        if trace is not None:
            self.save_trace(
                trace,
                graph_id=graph_id,
                task=payload.get("task_description"),
                hypothesis_id=hypothesis_id,
            )
        return hypothesis_id

    _HYPOTHESIS_COLUMNS = """
        hypothesis_id, combination_id, task_description, node_ids, description,
        modifications, predicted_score, actual_score, status, combination,
        embedding, test_results, metadata, hypothesis_created_at
    """

    @staticmethod
    def _row_to_hypothesis(row: Dict[str, Any]) -> Hypothesis:
        combination = row.get("combination")
        if not isinstance(combination, dict) or not combination:
            combination = {
                "id": str(row.get("combination_id") or ""),
                "node_ids": list(row.get("node_ids") or []),
            }
        payload = {
            "id": str(row.get("hypothesis_id") or ""),
            "task_description": str(row.get("task_description") or ""),
            "source_combination": combination,
            "source_combination_id": str(
                row.get("combination_id") or combination.get("id") or ""
            ),
            "modifications": list(row.get("modifications") or []),
            "description": str(row.get("description") or ""),
            "predicted_score": _as_float(row.get("predicted_score")),
            "actual_score": _as_float(row.get("actual_score")),
            "status": str(row.get("status") or HypothesisStatus.PROPOSED.value),
            "test_results": list(row.get("test_results") or []),
            "embedding": list(row.get("embedding") or []),
            "metadata": dict(row.get("metadata") or {}),
            "created_at": row.get("hypothesis_created_at"),
        }
        if payload["created_at"] in (None, "", 0, 0.0):
            payload.pop("created_at", None)
        return Hypothesis.from_dict(payload)

    def load_hypothesis(
        self,
        hypothesis_id: str,
        graph_id: str = "default",
    ) -> Optional[Hypothesis]:
        from psycopg2.extras import RealDictCursor

        conn = self.connect()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                f"""
                SELECT {self._HYPOTHESIS_COLUMNS}
                FROM {self.schema}.knowledge_hypotheses
                WHERE graph_id = %s AND hypothesis_id = %s
                """,
                (graph_id, str(hypothesis_id)),
            )
            row = cur.fetchone()
        if row is None:
            return None
        return self._row_to_hypothesis(dict(row))

    def list_hypotheses(
        self,
        graph_id: str = "default",
        *,
        status: Any = None,
        limit: Optional[int] = None,
    ) -> List[Hypothesis]:
        from psycopg2.extras import RealDictCursor

        target_status = _status_value(status)
        query = (
            f"SELECT {self._HYPOTHESIS_COLUMNS} "
            f"FROM {self.schema}.knowledge_hypotheses WHERE graph_id = %s"
        )
        params: List[Any] = [graph_id]
        if target_status is not None:
            query += " AND status = %s"
            params.append(target_status)
        query += " ORDER BY predicted_score DESC, hypothesis_id ASC"
        if limit is not None:
            query += " LIMIT %s"
            params.append(max(0, int(limit)))
        conn = self.connect()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, tuple(params))
            rows = [dict(row) for row in cur.fetchall()]
        return [self._row_to_hypothesis(row) for row in rows]

    def load_hypotheses(self, graph_id: str = "default", **kwargs: Any) -> List[Hypothesis]:
        return self.list_hypotheses(graph_id, **kwargs)

    def record_hypothesis(
        self,
        hypothesis: Any,
        *,
        graph_id: str = "default",
        trace: Optional[Dict[str, Any]] = None,
    ) -> str:
        return self.save_hypothesis(hypothesis, graph_id=graph_id, trace=trace)

    # ------------------------------------------------------------------ traces
    def save_trace(
        self,
        trace: Dict[str, Any],
        *,
        graph_id: str = "default",
        task: Optional[str] = None,
        hypothesis_id: Optional[str] = None,
    ) -> int:
        from psycopg2.extras import Json

        row = _trace_row(trace, task=task, hypothesis_id=hypothesis_id)
        conn = self.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    INSERT INTO {self.schema}.knowledge_thinking_traces
                        (graph_id, task, hypothesis_id, score, found, trace)
                    VALUES (%s, %s, %s, %s, %s, %s::jsonb)
                    RETURNING trace_id
                    """,
                    (
                        graph_id,
                        row["task"],
                        row["hypothesis_id"],
                        row["score"],
                        row["found"],
                        Json(row["trace"]),
                    ),
                )
                trace_id = int(cur.fetchone()[0])
            conn.commit()
            return trace_id
        except Exception:
            conn.rollback()
            raise

    def load_traces(
        self,
        graph_id: str = "default",
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        from psycopg2.extras import RealDictCursor

        max_rows = max(0, int(limit))
        if max_rows == 0:
            return []
        conn = self.connect()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                f"""
                SELECT trace_id, task, hypothesis_id, score, found, trace,
                       EXTRACT(EPOCH FROM created_at) AS created_at
                FROM {self.schema}.knowledge_thinking_traces
                WHERE graph_id = %s
                ORDER BY trace_id DESC
                LIMIT %s
                """,
                (graph_id, max_rows),
            )
            rows = [dict(row) for row in cur.fetchall()]
        rows.reverse()
        result: List[Dict[str, Any]] = []
        for row in rows:
            result.append({
                "trace_id": int(row["trace_id"]),
                "task": str(row.get("task") or ""),
                "hypothesis_id": row.get("hypothesis_id"),
                "score": _as_float(row.get("score")),
                "found": bool(row.get("found")),
                "trace": dict(row.get("trace") or {}),
                "created_at": _as_float(row.get("created_at")),
            })
        return result


__all__ = [
    "InMemoryKnowledgeGraphRepository",
    "PostgresKnowledgeGraphRepository",
]
