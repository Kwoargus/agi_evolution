#!/usr/bin/env python3
"""
[ru] Идемпотентная запись недостающих примитивов словаря полёта в новую
таблицу ``agi_evolution.knowledge_graph_nodes``.

Скрипт:
  * читает только новую таблицу узлов (и, для сводки, считает строки легаси-
    таблиц, не изменяя их);
  * переиспользует уже существующие узлы (ДВС «двигатель внутреннего
    сгорания», «Винт воздушный» и любые алиасы примитивов);
  * добавляет отсутствующие канонические русские примитивы
    (воздушный шар, конная упряжка, паровой двигатель, воздушный змей,
    большой воздушный змей, резиномотор) с детерминированными ID и
    метаданными ``source=flight_vocabulary_overlay``;
  * при повторном запуске вставляет 0 строк.

[en] Idempotently persist missing flight-vocabulary primitives into the new
``agi_evolution.knowledge_graph_nodes`` table. Existing nodes are reused;
the legacy ``knowledge_nodes`` / ``knowledge_edges`` tables are never written.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Sequence

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.domain.entities.knowledge_graph import (  # noqa: E402
    KnowledgeGraph,
    KnowledgeNode,
)
from agi_evolution.knowledge.flight_primitives import (  # noqa: E402
    prepare_flight_graph,
)

_SCHEMA_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _validate_schema(schema: str) -> str:
    if not _SCHEMA_RE.fullmatch(schema or ""):
        raise ValueError(f"invalid PostgreSQL schema name: {schema!r}")
    return schema


def _jsonb(value: Any) -> Any:
    from psycopg2.extras import Json

    return Json(value)


def _fetch_existing_names(conn: Any, schema: str, graph_id: str) -> List[str]:
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT name
            FROM {schema}.knowledge_graph_nodes
            WHERE graph_id = %s
            ORDER BY node_id
            """,
            (graph_id,),
        )
        return [str(row[0] or "") for row in cur.fetchall()]


def _count_rows(conn: Any, schema: str, table: str, graph_id: str | None = None) -> int:
    if table not in (
        "knowledge_graph_nodes",
        "knowledge_graph_edges",
        "knowledge_nodes",
        "knowledge_edges",
    ):
        raise ValueError(f"unexpected table name: {table!r}")
    with conn.cursor() as cur:
        if graph_id is None:
            cur.execute(f"SELECT count(*) FROM {schema}.{table}")
        else:
            cur.execute(
                f"SELECT count(*) FROM {schema}.{table} WHERE graph_id = %s",
                (graph_id,),
            )
        return int(cur.fetchone()[0])


def _primitive_payloads(existing_names: Sequence[str]) -> List[Dict[str, Any]]:
    """Return payloads for flight primitives absent from ``existing_names``."""
    mini = KnowledgeGraph()
    for name in existing_names:
        if str(name or "").strip():
            mini.add_node(KnowledgeNode(name=str(name), node_type="concept"))
    working, _primitives, overlay_keys = prepare_flight_graph(mini)
    added_ids = set(working.nodes) - set(mini.nodes)
    payloads: List[Dict[str, Any]] = []
    for key in overlay_keys:
        matches = [
            node
            for node_id, node in working.nodes.items()
            if node_id in added_ids
            and (node.metadata or {}).get("primitive_key") == key
        ]
        if not matches:
            raise RuntimeError(f"overlay primitive {key!r} was not materialised")
        payloads.append(matches[0].to_dict())
    return payloads


def _insert_nodes(
    conn: Any,
    schema: str,
    graph_id: str,
    payloads: Sequence[Dict[str, Any]],
) -> int:
    inserted = 0
    with conn.cursor() as cur:
        for payload in payloads:
            cur.execute(
                f"""
                INSERT INTO {schema}.knowledge_graph_nodes
                    (graph_id, node_id, name, node_type, description,
                     properties, embedding, parameters, metadata)
                VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb,
                        %s::jsonb)
                ON CONFLICT (graph_id, node_id) DO NOTHING
                """,
                (
                    graph_id,
                    payload["id"],
                    payload["name"],
                    payload["node_type"],
                    payload["description"],
                    _jsonb(payload["properties"]),
                    _jsonb(payload["embedding"]),
                    _jsonb(payload["parameters"]),
                    _jsonb(payload["metadata"]),
                ),
            )
            inserted += int(cur.rowcount or 0)
    return inserted


def ensure_flight_primitives(
    conn: Any,
    *,
    schema: str = "agi_evolution",
    graph_id: str = "default",
    dry_run: bool = False,
) -> Dict[str, Any]:
    """[ru] Добавить отсутствующие примитивы в новую таблицу узлов."""
    """[en] Insert missing flight primitives into the new node table."""
    schema = _validate_schema(schema)
    try:
        existing_names = _fetch_existing_names(conn, schema, graph_id)
        payloads = _primitive_payloads(existing_names)
        inserted = _insert_nodes(conn, schema, graph_id, payloads) if payloads else 0
        final_nodes = _count_rows(conn, schema, "knowledge_graph_nodes", graph_id)
        final_edges = _count_rows(conn, schema, "knowledge_graph_edges", graph_id)
        legacy_nodes = _count_rows(conn, schema, "knowledge_nodes")
        legacy_edges = _count_rows(conn, schema, "knowledge_edges")
        if dry_run:
            conn.rollback()
        else:
            conn.commit()
        return {
            "graph_id": graph_id,
            "dry_run": dry_run,
            "existing_nodes_before": len(existing_names),
            "missing_primitives": [str(item["name"]) for item in payloads],
            "inserted_nodes": inserted,
            "inserted": [
                {
                    "key": (item.get("metadata") or {}).get("primitive_key"),
                    "node_id": item["id"],
                    "name": item["name"],
                    "node_type": item["node_type"],
                }
                for item in payloads
            ],
            "final_nodes": final_nodes,
            "final_edges": final_edges,
            "legacy_nodes": legacy_nodes,
            "legacy_edges": legacy_edges,
        }
    except Exception:
        conn.rollback()
        raise


def _connect(args: argparse.Namespace) -> Any:
    import psycopg2

    dsn = args.dsn or os.environ.get("AGI_DB_DSN")
    if dsn:
        return psycopg2.connect(dsn)
    return psycopg2.connect(
        host=args.host or os.environ.get("AGI_DB_HOST", "localhost"),
        port=int(args.port or os.environ.get("AGI_DB_PORT", "5432")),
        dbname=args.dbname or os.environ.get("AGI_DB_NAME", "postgres"),
        user=args.user or os.environ.get("AGI_DB_USER", "postgres"),
        password=args.password
        if args.password is not None
        else os.environ.get("AGI_DB_PASSWORD", "postgres"),
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Ensure missing flight-vocabulary primitives exist in "
            "agi_evolution.knowledge_graph_nodes (idempotent; legacy tables "
            "are never modified)."
        )
    )
    parser.add_argument("--dsn", default=None, help="PostgreSQL DSN")
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", default=None)
    parser.add_argument("--dbname", default=None)
    parser.add_argument("--user", default=None)
    parser.add_argument("--password", default=None)
    parser.add_argument("--schema", default="agi_evolution")
    parser.add_argument("--graph-id", default="default")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would be inserted and roll back.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    conn = _connect(args)
    try:
        stats = ensure_flight_primitives(
            conn,
            schema=args.schema,
            graph_id=args.graph_id,
            dry_run=args.dry_run,
        )
    finally:
        conn.close()
    mode = "DRY RUN" if stats["dry_run"] else "ENSURED"
    print(f"[{mode}] graph_id={stats['graph_id']}")
    print(
        "graph before: "
        f"nodes={stats['existing_nodes_before']}; "
        f"missing flight primitives={len(stats['missing_primitives'])}"
    )
    for item in stats["inserted"]:
        print(
            f"  + {item['name']} ({item['key']}, {item['node_type']}) "
            f"-> {item['node_id']}"
        )
    print(
        f"inserted nodes: {stats['inserted_nodes']} "
        f"(planned {len(stats['missing_primitives'])})"
    )
    print(
        "new graph after: "
        f"nodes={stats['final_nodes']}, edges={stats['final_edges']}; "
        "legacy tables untouched: "
        f"nodes={stats['legacy_nodes']}, edges={stats['legacy_edges']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
