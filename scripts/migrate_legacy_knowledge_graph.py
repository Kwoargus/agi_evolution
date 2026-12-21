# scripts/migrate_legacy_knowledge_graph.py
"""
[ru] Идемпотентная миграция легаси-графа знаний
``agi_evolution.knowledge_nodes`` / ``knowledge_edges`` в новые таблицы
``agi_evolution.knowledge_graph_nodes`` / ``knowledge_graph_edges``.

Правила:
  * легаси-таблицы только читаются и никогда не изменяются;
  * узлы и связи переносятся в ``graph_id='default'``;
  * поля приводятся к новой схеме: ``properties`` -> JSONB-массив строк,
    типы нормализуются, эмбеддинги пересчитываются в 96-мерные
    детерминированные векторы, ``theme_id`` сохраняется в ``metadata``;
  * если новый узел почти совпадает по имени с легаси-узлом (совпадает
    нормализованное имя или набор слов без учёта порядка), предпочтение
    отдаётся легаси-узлу: новый узел удаляется, а ссылки на него в новых
    связях переназначаются на ID легаси-узла;
  * повторный запуск не создаёт дублей и даёт тот же результат.

[en] Idempotent migration of the legacy knowledge graph
``agi_evolution.knowledge_nodes`` / ``knowledge_edges`` into the new
``agi_evolution.knowledge_graph_nodes`` / ``knowledge_graph_edges`` tables.

Legacy tables are read-only. Near-identical nodes already present in the new
table are dropped in favour of the legacy node, and new edges are remapped to
the legacy node IDs. The script can be run repeatedly safely.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Sequence

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.domain.entities.knowledge_graph import (  # noqa: E402
    KnowledgeEdge,
    KnowledgeNode,
    normalize_edge_type,
    normalize_text,
)

_SCHEMA_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_NAME_TOKEN_RE = re.compile(r"[0-9a-zа-яё]+", re.IGNORECASE)


def _validate_schema(schema: str) -> str:
    if not _SCHEMA_RE.fullmatch(schema or ""):
        raise ValueError(f"invalid PostgreSQL schema name: {schema!r}")
    return schema


def _name_tokens(name: Any) -> tuple[str, ...]:
    """[ru] Нормализованный неупорядоченный набор слов имени."""
    """[en] Normalized order-insensitive tuple of name tokens."""
    return tuple(sorted(_NAME_TOKEN_RE.findall(normalize_text(name))))


def _legacy_preference_key(row: Mapping[str, Any]) -> tuple[int, str]:
    """[ru] Детерминированный выбор при нескольких подходящих легаси-узлах."""
    """[en] Deterministic tie-break when several legacy nodes match."""
    description = str(row.get("description") or "").strip()
    return (-len(description), str(row.get("id") or ""))


def _transform_legacy_properties(raw_properties: Any) -> List[str]:
    """[ru] Преобразовать легаси ``text[]`` в список понятных свойств.

    Часть легаси-свойств содержит строки с JSON-объектом
    ``{"название": ..., "описание": ...}``. Они разворачиваются в читаемую
    строку, чтобы новые свойства были плоским массивом строк. Остальные
    значения сохраняются как есть.
    """
    """[en] Convert legacy ``text[]`` into a flat list of readable strings."""
    if not raw_properties:
        return []
    result: List[str] = []
    for raw in raw_properties:
        if raw is None:
            continue
        text = str(raw).strip()
        if not text:
            continue
        try:
            parsed = json.loads(text)
        except (TypeError, ValueError):
            parsed = None
        if isinstance(parsed, dict):
            name = str(
                parsed.get("название")
                or parsed.get("name")
                or ""
            ).strip()
            description = str(
                parsed.get("описание")
                or parsed.get("description")
                or ""
            ).strip()
            if name and description:
                text = f"{name}: {description}"
            elif name:
                text = name
            elif description:
                text = description
            else:
                text = "; ".join(
                    f"{key}: {value}"
                    for key, value in parsed.items()
                    if str(value or "").strip()
                )
        elif isinstance(parsed, list):
            result.extend(
                str(item).strip() for item in parsed if str(item or "").strip()
            )
            continue
        if text:
            result.append(text)
    return result


def transform_legacy_node(
    row: Mapping[str, Any],
    *,
    graph_id: str = "default",
) -> Dict[str, Any]:
    """[ru] Преобразовать строку легаси-узла в payload новой таблицы."""
    """[en] Convert a legacy node row into a new-table payload."""
    metadata: Dict[str, Any] = copy.deepcopy(dict(row.get("metadata") or {}))
    metadata["theme_id"] = row.get("theme_id")
    metadata["migration_source"] = "knowledge_nodes"
    node = KnowledgeNode(
        id=str(row.get("id") or ""),
        name=str(row.get("name") or ""),
        node_type=str(row.get("node_type") or "concept"),
        description=str(row.get("description") or ""),
        properties=_transform_legacy_properties(row.get("properties") or []),
        parameters=dict(row.get("parameters") or {}),
        metadata=metadata,
    )
    payload = node.to_dict()
    payload["graph_id"] = graph_id
    payload["created_at"] = row.get("created_at")
    payload["updated_at"] = row.get("updated_at")
    return payload


def transform_legacy_edge(
    row: Mapping[str, Any],
    *,
    graph_id: str = "default",
) -> Dict[str, Any]:
    """[ru] Преобразовать строку легаси-связи в payload новой таблицы.

    У новой таблицы связей нет колонок ``properties`` и ``theme_id``, поэтому
    они сохраняются в ``metadata``. Эмбеддинг пересчитывается моделью графа.
    """
    """[en] Convert a legacy edge row into a new-table payload."""
    raw_edge_type = str(row.get("edge_type") or "related_to")
    normalized_type = normalize_edge_type(raw_edge_type)
    metadata: Dict[str, Any] = copy.deepcopy(dict(row.get("properties") or {}))
    metadata["theme_id"] = row.get("theme_id")
    metadata["migration_source"] = "knowledge_edges"
    if raw_edge_type.strip() != normalized_type:
        metadata["legacy_edge_type"] = raw_edge_type
    raw_weight = row.get("weight")
    edge = KnowledgeEdge(
        id=str(row.get("id") or ""),
        source_id=str(row.get("source_id") or ""),
        target_id=str(row.get("target_id") or ""),
        edge_type=normalized_type,
        weight=0.5 if raw_weight is None else raw_weight,
        description=str(row.get("description") or ""),
        metadata=metadata,
    )
    payload = edge.to_dict()
    payload["graph_id"] = graph_id
    payload["created_at"] = row.get("created_at")
    payload["updated_at"] = row.get("updated_at")
    return payload


def _is_migrated_node(row: Mapping[str, Any]) -> bool:
    metadata = row.get("metadata")
    return (
        isinstance(metadata, dict)
        and metadata.get("migration_source") == "knowledge_nodes"
    )


def _is_migrated_edge(row: Mapping[str, Any]) -> bool:
    metadata = row.get("metadata")
    return (
        isinstance(metadata, dict)
        and metadata.get("migration_source") == "knowledge_edges"
    )


def choose_legacy_matches(
    existing_nodes: Sequence[Mapping[str, Any]],
    legacy_nodes: Sequence[Mapping[str, Any]],
) -> Dict[str, str]:
    """[ru] Найти новые узлы, почти совпадающие с легаси-узлами.

    Возвращает отображение ``new_node_id -> legacy_node_id``. Сначала ищется
    точное совпадение нормализованного имени (регистр/ё/пробелы), затем
    совпадение набора слов без учёта порядка (например,
    «Винт воздушный» и «воздушный винт»). При нескольких кандидатах выбор
    детерминирован.
    """
    """[en] Match near-identical new nodes to legacy nodes.

    Returns a mapping ``new_node_id -> legacy_node_id``. Exact normalized name
    matches take precedence, then order-insensitive token matches.
    """
    ordered_legacy = sorted(legacy_nodes, key=_legacy_preference_key)
    exact_index: Dict[str, Mapping[str, Any]] = {}
    token_index: Dict[tuple[str, ...], Mapping[str, Any]] = {}
    for legacy in ordered_legacy:
        exact_index.setdefault(normalize_text(legacy.get("name")), legacy)
        token_index.setdefault(_name_tokens(legacy.get("name")), legacy)

    matches: Dict[str, str] = {}
    for node in sorted(existing_nodes, key=lambda item: str(item.get("node_id") or "")):
        legacy = exact_index.get(normalize_text(node.get("name")))
        if legacy is None:
            legacy = token_index.get(_name_tokens(node.get("name")))
        if legacy is None:
            continue
        new_id = str(node.get("node_id") or "")
        legacy_id = str(legacy.get("id") or "")
        if new_id and legacy_id and new_id != legacy_id:
            matches[new_id] = legacy_id
    return matches


def _fetch_legacy_nodes(conn: Any, schema: str) -> List[Dict[str, Any]]:
    from psycopg2.extras import RealDictCursor

    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            f"""
            SELECT id::text AS id, name, node_type, properties, description,
                   parameters, metadata, created_at, updated_at, theme_id
            FROM {schema}.knowledge_nodes
            ORDER BY id::text
            """
        )
        return [dict(row) for row in cur.fetchall()]


def _fetch_legacy_edges(conn: Any, schema: str) -> List[Dict[str, Any]]:
    from psycopg2.extras import RealDictCursor

    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            f"""
            SELECT id::text AS id, source_id::text AS source_id,
                   target_id::text AS target_id, edge_type, weight, description,
                   properties, created_at, updated_at, theme_id
            FROM {schema}.knowledge_edges
            ORDER BY id::text
            """
        )
        return [dict(row) for row in cur.fetchall()]


def _fetch_graph_nodes(
    conn: Any,
    schema: str,
    graph_id: str,
) -> List[Dict[str, Any]]:
    from psycopg2.extras import RealDictCursor

    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            f"""
            SELECT node_id, name, node_type, metadata
            FROM {schema}.knowledge_graph_nodes
            WHERE graph_id = %s
            ORDER BY node_id
            """,
            (graph_id,),
        )
        return [dict(row) for row in cur.fetchall()]


def _fetch_graph_edges(
    conn: Any,
    schema: str,
    graph_id: str,
) -> List[Dict[str, Any]]:
    from psycopg2.extras import RealDictCursor

    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            f"""
            SELECT edge_id, source_id, target_id, metadata
            FROM {schema}.knowledge_graph_edges
            WHERE graph_id = %s
            ORDER BY edge_id
            """,
            (graph_id,),
        )
        return [dict(row) for row in cur.fetchall()]


def _jsonb(value: Any) -> Any:
    from psycopg2.extras import Json

    return Json(value)


def _upsert_nodes(
    conn: Any,
    schema: str,
    payloads: Iterable[Dict[str, Any]],
) -> int:
    count = 0
    with conn.cursor() as cur:
        for payload in payloads:
            cur.execute(
                f"""
                INSERT INTO {schema}.knowledge_graph_nodes
                    (graph_id, node_id, name, node_type, description,
                     properties, embedding, parameters, metadata,
                     created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb,
                        %s::jsonb, COALESCE(%s, now()), COALESCE(%s, now()))
                ON CONFLICT (graph_id, node_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    node_type = EXCLUDED.node_type,
                    description = EXCLUDED.description,
                    properties = EXCLUDED.properties,
                    embedding = EXCLUDED.embedding,
                    parameters = EXCLUDED.parameters,
                    metadata = EXCLUDED.metadata,
                    created_at = EXCLUDED.created_at,
                    updated_at = EXCLUDED.updated_at
                """,
                (
                    payload["graph_id"],
                    payload["id"],
                    payload["name"],
                    payload["node_type"],
                    payload["description"],
                    _jsonb(payload["properties"]),
                    _jsonb(payload["embedding"]),
                    _jsonb(payload["parameters"]),
                    _jsonb(payload["metadata"]),
                    payload.get("created_at"),
                    payload.get("updated_at"),
                ),
            )
            count += 1
    return count


def _upsert_edges(
    conn: Any,
    schema: str,
    payloads: Iterable[Dict[str, Any]],
) -> int:
    count = 0
    with conn.cursor() as cur:
        for payload in payloads:
            cur.execute(
                f"""
                INSERT INTO {schema}.knowledge_graph_edges
                    (graph_id, edge_id, source_id, target_id, edge_type,
                     weight, description, embedding, metadata,
                     created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb,
                        COALESCE(%s, now()), COALESCE(%s, now()))
                ON CONFLICT (graph_id, edge_id) DO UPDATE SET
                    source_id = EXCLUDED.source_id,
                    target_id = EXCLUDED.target_id,
                    edge_type = EXCLUDED.edge_type,
                    weight = EXCLUDED.weight,
                    description = EXCLUDED.description,
                    embedding = EXCLUDED.embedding,
                    metadata = EXCLUDED.metadata,
                    created_at = EXCLUDED.created_at,
                    updated_at = EXCLUDED.updated_at
                """,
                (
                    payload["graph_id"],
                    payload["id"],
                    payload["source_id"],
                    payload["target_id"],
                    payload["edge_type"],
                    payload["weight"],
                    payload["description"],
                    _jsonb(payload["embedding"]),
                    _jsonb(payload["metadata"]),
                    payload.get("created_at"),
                    payload.get("updated_at"),
                ),
            )
            count += 1
    return count


def migrate_knowledge_graph(
    conn: Any,
    *,
    schema: str = "agi_evolution",
    graph_id: str = "default",
    dry_run: bool = False,
) -> Dict[str, Any]:
    """[ru] Выполнить миграцию в переданном соединении."""
    """[en] Run the migration using the given PostgreSQL connection."""
    schema = _validate_schema(schema)
    try:
        legacy_nodes = _fetch_legacy_nodes(conn, schema)
        legacy_edges = _fetch_legacy_edges(conn, schema)
        legacy_node_ids = {str(row["id"]) for row in legacy_nodes}
        legacy_edge_ids = {str(row["id"]) for row in legacy_edges}

        for edge in legacy_edges:
            if (
                str(edge["source_id"]) not in legacy_node_ids
                or str(edge["target_id"]) not in legacy_node_ids
            ):
                raise ValueError(
                    "legacy edge references missing node: "
                    f"{edge['id']} ({edge['source_id']} -> {edge['target_id']})"
                )

        current_nodes = _fetch_graph_nodes(conn, schema, graph_id)
        current_edges = _fetch_graph_edges(conn, schema, graph_id)
        existing_new_nodes = [
            row
            for row in current_nodes
            if str(row["node_id"]) not in legacy_node_ids
            and not _is_migrated_node(row)
        ]
        existing_new_edges = [
            row
            for row in current_edges
            if str(row["edge_id"]) not in legacy_edge_ids
            and not _is_migrated_edge(row)
        ]

        id_remap = choose_legacy_matches(existing_new_nodes, legacy_nodes)
        match_details = [
            {
                "new_node_id": new_id,
                "legacy_node_id": legacy_id,
                "legacy_name": next(
                    (
                        str(row.get("name") or "")
                        for row in legacy_nodes
                        if str(row.get("id")) == legacy_id
                    ),
                    "",
                ),
            }
            for new_id, legacy_id in sorted(id_remap.items())
        ]

        deleted_new_nodes = 0
        if id_remap:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    DELETE FROM {schema}.knowledge_graph_nodes
                    WHERE graph_id = %s AND node_id = ANY(%s)
                    """,
                    (graph_id, list(id_remap.keys())),
                )
                deleted_new_nodes = cur.rowcount or 0

        remapped_new_edges = 0
        with conn.cursor() as cur:
            for edge in existing_new_edges:
                source_id = str(edge["source_id"])
                target_id = str(edge["target_id"])
                mapped_source = id_remap.get(source_id, source_id)
                mapped_target = id_remap.get(target_id, target_id)
                if mapped_source == source_id and mapped_target == target_id:
                    continue
                cur.execute(
                    f"""
                    UPDATE {schema}.knowledge_graph_edges
                    SET source_id = %s, target_id = %s
                    WHERE graph_id = %s AND edge_id = %s
                    """,
                    (mapped_source, mapped_target, graph_id, str(edge["edge_id"])),
                )
                remapped_new_edges += 1

        node_payloads = [
            transform_legacy_node(row, graph_id=graph_id) for row in legacy_nodes
        ]
        edge_payloads = [
            transform_legacy_edge(row, graph_id=graph_id) for row in legacy_edges
        ]
        upserted_nodes = _upsert_nodes(conn, schema, node_payloads)
        upserted_edges = _upsert_edges(conn, schema, edge_payloads)

        with conn.cursor() as cur:
            cur.execute(
                f"SELECT count(*) FROM {schema}.knowledge_graph_nodes WHERE graph_id = %s",
                (graph_id,),
            )
            final_nodes = int(cur.fetchone()[0])
            cur.execute(
                f"SELECT count(*) FROM {schema}.knowledge_graph_edges WHERE graph_id = %s",
                (graph_id,),
            )
            final_edges = int(cur.fetchone()[0])
            cur.execute(
                f"""
                SELECT count(*)
                FROM {schema}.knowledge_graph_edges e
                WHERE e.graph_id = %s
                  AND (
                    NOT EXISTS (
                        SELECT 1 FROM {schema}.knowledge_graph_nodes sn
                        WHERE sn.graph_id = e.graph_id AND sn.node_id = e.source_id
                    )
                    OR NOT EXISTS (
                        SELECT 1 FROM {schema}.knowledge_graph_nodes tn
                        WHERE tn.graph_id = e.graph_id AND tn.node_id = e.target_id
                    )
                  )
                """,
                (graph_id,),
            )
            orphan_edges = int(cur.fetchone()[0])
        if orphan_edges:
            raise ValueError(f"migration produced {orphan_edges} orphan edges")

        if dry_run:
            conn.rollback()
        else:
            conn.commit()
        return {
            "graph_id": graph_id,
            "dry_run": dry_run,
            "legacy_nodes": len(legacy_nodes),
            "legacy_edges": len(legacy_edges),
            "existing_new_nodes_before": len(existing_new_nodes),
            "existing_new_edges_before": len(existing_new_edges),
            "deleted_new_nodes": deleted_new_nodes,
            "matches": match_details,
            "remapped_new_edges": remapped_new_edges,
            "upserted_legacy_nodes": upserted_nodes,
            "upserted_legacy_edges": upserted_edges,
            "final_nodes": final_nodes,
            "final_edges": final_edges,
            "orphan_edges": orphan_edges,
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
            "Migrate agi_evolution.knowledge_nodes/knowledge_edges into "
            "agi_evolution.knowledge_graph_nodes/knowledge_graph_edges."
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
        help="Print the plan and roll back the transaction.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    conn = _connect(args)
    try:
        stats = migrate_knowledge_graph(
            conn,
            schema=args.schema,
            graph_id=args.graph_id,
            dry_run=args.dry_run,
        )
    finally:
        conn.close()
    mode = "DRY RUN" if stats["dry_run"] else "MIGRATED"
    print(f"[{mode}] graph_id={stats['graph_id']}")
    print(
        "legacy rows: "
        f"nodes={stats['legacy_nodes']}, edges={stats['legacy_edges']}"
    )
    print(
        "existing graph before: "
        f"new_nodes={stats['existing_new_nodes_before']}, "
        f"new_edges={stats['existing_new_edges_before']}"
    )
    print(
        "deduplicated new nodes: "
        f"{stats['deleted_new_nodes']}, "
        f"remapped new edges: {stats['remapped_new_edges']}"
    )
    for match in stats["matches"]:
        print(
            "  prefer legacy node "
            f"{match['legacy_name']!r} ({match['legacy_node_id']}) "
            f"over {match['new_node_id']}"
        )
    print(
        "upserted legacy rows: "
        f"nodes={stats['upserted_legacy_nodes']}, "
        f"edges={stats['upserted_legacy_edges']}"
    )
    print(
        "graph after: "
        f"nodes={stats['final_nodes']}, edges={stats['final_edges']}, "
        f"orphan_edges={stats['orphan_edges']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
