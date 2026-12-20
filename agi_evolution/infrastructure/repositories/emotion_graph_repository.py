# agi_evolution/infrastructure/repositories/emotion_graph_repository.py
"""
[ru] Хранилища двудольного графа «события -> эмоциональные реакции» (ЭР) и
обучающей выборки предиктора эмоций.

``InMemoryEmotionGraphRepository`` используется в тестах,
``PostgresEmotionGraphRepository`` — production-адаптер (psycopg2 создаётся
лениво). Схема описана в ``persistence/migrations/0003_emotion_bigraph.sql``.
[en] Repositories for the event -> emotional reaction bipartite graph and the
emotion predictor training samples. In-memory for tests, lazy-PostgreSQL for
production. Infrastructure layer depends on domain only.
"""

from __future__ import annotations

import copy
import os
import re
from typing import Any, Dict, List, Optional, Tuple

from agi_evolution.domain.entities.emotion_bigraph import EmotionBigraph


def _sample_row(sample: Dict[str, Any]) -> Dict[str, Any]:
    situation = str(sample.get("situation") or "").strip()
    current_state = str(sample.get("current_state") or "").strip()
    label = str(sample.get("label") or sample.get("emotion") or "").strip()
    text = str(sample.get("input") or "").strip()
    if not text:
        text = situation
        if current_state:
            text = f"{situation} [состояние: {current_state}]"
    core = {
        "input",
        "situation",
        "current_state",
        "label",
        "emotion",
        "event_id",
        "emotion_id",
        "link_id",
        "source",
    }
    metadata = {
        key: value for key, value in sample.items() if key not in core
    }
    return {
        "situation": situation,
        "current_state": current_state,
        "label": label,
        "input": text,
        "event_id": sample.get("event_id"),
        "emotion_id": sample.get("emotion_id"),
        "link_id": sample.get("link_id"),
        "source": str(sample.get("source") or ""),
        "metadata": metadata,
    }


class InMemoryEmotionGraphRepository:
    """[ru] In-memory хранилище графа эмоций и обучающих примеров."""
    """[en] In-memory repository for the emotion graph and training samples."""

    def __init__(self) -> None:
        self.graphs: Dict[str, Dict[str, Any]] = {}
        self.samples: Dict[str, List[Dict[str, Any]]] = {}

    def save_graph(
        self,
        graph: EmotionBigraph,
        *,
        graph_id: str = "default",
        training_samples: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        self.graphs[graph_id] = copy.deepcopy(graph.to_dict())
        if training_samples is None:
            training_samples = graph.training_samples()
        self.samples[graph_id] = [
            copy.deepcopy(_sample_row(sample))
            for sample in (training_samples or [])
        ]
        return graph_id

    def load_graph(self, graph_id: str = "default") -> Optional[EmotionBigraph]:
        data = self.graphs.get(graph_id)
        if data is None:
            return None
        return EmotionBigraph.from_dict(copy.deepcopy(data))

    def save_training_samples(
        self,
        samples: List[Dict[str, Any]],
        *,
        graph_id: str = "default",
    ) -> int:
        rows = [copy.deepcopy(_sample_row(sample)) for sample in (samples or [])]
        self.samples[graph_id] = rows
        return len(rows)

    def load_training_samples(self, graph_id: str = "default") -> List[Dict[str, Any]]:
        return copy.deepcopy(self.samples.get(graph_id, []))

    def training_pairs(self, graph_id: str = "default") -> List[Tuple[str, str]]:
        return [
            (str(sample.get("input") or ""), str(sample.get("label") or ""))
            for sample in self.load_training_samples(graph_id)
        ]

    def delete_graph(self, graph_id: str = "default") -> bool:
        existed = graph_id in self.graphs or graph_id in self.samples
        self.graphs.pop(graph_id, None)
        self.samples.pop(graph_id, None)
        return existed


class PostgresEmotionGraphRepository:
    """[ru] PostgreSQL-адаптер графа эмоций. Соединение создаётся лениво."""
    """[en] PostgreSQL adapter for the emotion graph. Lazy connection."""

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

    # ------------------------------------------------------------------ connect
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

    # -------------------------------------------------------------------- save
    def save_graph(
        self,
        graph: EmotionBigraph,
        *,
        graph_id: str = "default",
        training_samples: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        from psycopg2.extras import Json

        payload = graph.to_dict()
        if training_samples is None:
            training_samples = graph.training_samples()
        nodes = [node for node in payload.get("nodes", []) if isinstance(node, dict)]
        links = [link for link in payload.get("links", []) if isinstance(link, dict)]
        samples = [_sample_row(item) for item in (training_samples or [])]
        conn = self.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    f"DELETE FROM {self.schema}.emotion_graph_links WHERE graph_id = %s",
                    (graph_id,),
                )
                cur.execute(
                    f"DELETE FROM {self.schema}.emotion_graph_nodes WHERE graph_id = %s",
                    (graph_id,),
                )
                cur.execute(
                    f"DELETE FROM {self.schema}.emotion_training_samples WHERE graph_id = %s",
                    (graph_id,),
                )
                for node in nodes:
                    node_graph = str(node.get("graph") or "event")
                    node_type = "emotion" if node_graph == "emotion" else "event"
                    cur.execute(
                        f"""
                        INSERT INTO {self.schema}.emotion_graph_nodes
                            (graph_id, node_id, node_type, graph, name, description,
                             embedding, properties)
                        VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb)
                        """,
                        (
                            graph_id,
                            str(node.get("node_id") or ""),
                            node_type,
                            node_graph,
                            str(node.get("name") or ""),
                            str(node.get("description") or ""),
                            Json(node.get("embedding") or []),
                            Json(node.get("properties") or {}),
                        ),
                    )
                for link in links:
                    cur.execute(
                        f"""
                        INSERT INTO {self.schema}.emotion_graph_links
                            (graph_id, link_id, link_type, source_id, target_id,
                             description, embedding, properties)
                        VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb)
                        """,
                        (
                            graph_id,
                            str(link.get("link_id") or ""),
                            str(link.get("link_type") or "causal"),
                            str(link.get("source_id") or ""),
                            str(link.get("target_id") or ""),
                            str(link.get("description") or ""),
                            Json(link.get("embedding") or []),
                            Json(link.get("properties") or {}),
                        ),
                    )
                for sample in samples:
                    cur.execute(
                        f"""
                        INSERT INTO {self.schema}.emotion_training_samples
                            (graph_id, situation, current_state, label, input,
                             event_id, emotion_id, link_id, source, metadata)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
                        """,
                        (
                            graph_id,
                            sample["situation"],
                            sample["current_state"],
                            sample["label"],
                            sample["input"],
                            sample["event_id"],
                            sample["emotion_id"],
                            sample["link_id"],
                            sample["source"],
                            Json(sample["metadata"]),
                        ),
                    )
            conn.commit()
            return graph_id
        except Exception:
            conn.rollback()
            raise

    def save_training_samples(
        self,
        samples: List[Dict[str, Any]],
        *,
        graph_id: str = "default",
    ) -> int:
        from psycopg2.extras import Json

        rows = [_sample_row(item) for item in (samples or [])]
        conn = self.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    f"DELETE FROM {self.schema}.emotion_training_samples WHERE graph_id = %s",
                    (graph_id,),
                )
                for sample in rows:
                    cur.execute(
                        f"""
                        INSERT INTO {self.schema}.emotion_training_samples
                            (graph_id, situation, current_state, label, input,
                             event_id, emotion_id, link_id, source, metadata)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
                        """,
                        (
                            graph_id,
                            sample["situation"],
                            sample["current_state"],
                            sample["label"],
                            sample["input"],
                            sample["event_id"],
                            sample["emotion_id"],
                            sample["link_id"],
                            sample["source"],
                            Json(sample["metadata"]),
                        ),
                    )
            conn.commit()
            return len(rows)
        except Exception:
            conn.rollback()
            raise

    # -------------------------------------------------------------------- load
    def load_graph(self, graph_id: str = "default") -> Optional[EmotionBigraph]:
        from psycopg2.extras import RealDictCursor

        conn = self.connect()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                f"""
                SELECT node_id, graph, name, description, embedding, properties
                FROM {self.schema}.emotion_graph_nodes
                WHERE graph_id = %s
                ORDER BY node_type, node_id
                """,
                (graph_id,),
            )
            node_rows = [dict(row) for row in cur.fetchall()]
            cur.execute(
                f"""
                SELECT link_id, link_type, source_id, target_id, description,
                       embedding, properties
                FROM {self.schema}.emotion_graph_links
                WHERE graph_id = %s
                ORDER BY link_type, link_id
                """,
                (graph_id,),
            )
            link_rows = [dict(row) for row in cur.fetchall()]
        if not node_rows and not link_rows:
            return None
        return EmotionBigraph.from_dict({
            "nodes": node_rows,
            "links": link_rows,
        })

    def load_training_samples(self, graph_id: str = "default") -> List[Dict[str, Any]]:
        from psycopg2.extras import RealDictCursor

        conn = self.connect()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                f"""
                SELECT situation, current_state, label, input, event_id,
                       emotion_id, link_id, source, metadata
                FROM {self.schema}.emotion_training_samples
                WHERE graph_id = %s
                ORDER BY sample_id
                """,
                (graph_id,),
            )
            rows = [dict(row) for row in cur.fetchall()]
        result: List[Dict[str, Any]] = []
        for row in rows:
            sample = {
                "input": row["input"],
                "situation": row["situation"],
                "current_state": row["current_state"],
                "label": row["label"],
                "event_id": row["event_id"],
                "emotion_id": row["emotion_id"],
                "link_id": row["link_id"],
                "source": row["source"],
            }
            metadata = row.get("metadata")
            if isinstance(metadata, dict):
                for key, value in metadata.items():
                    sample.setdefault(key, value)
            result.append(sample)
        return result

    def training_pairs(self, graph_id: str = "default") -> List[Tuple[str, str]]:
        return [
            (str(sample.get("input") or ""), str(sample.get("label") or ""))
            for sample in self.load_training_samples(graph_id)
        ]

    def delete_graph(self, graph_id: str = "default") -> bool:
        conn = self.connect()
        try:
            with conn.cursor() as cur:
                deleted = 0
                for table in (
                    "emotion_graph_links",
                    "emotion_graph_nodes",
                    "emotion_training_samples",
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


__all__ = [
    "InMemoryEmotionGraphRepository",
    "PostgresEmotionGraphRepository",
]
