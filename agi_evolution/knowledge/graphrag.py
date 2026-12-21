# agi_evolution/knowledge/graphrag.py
"""
[ru] GraphRAG для графа знаний: извлечение узлов и связей из текстов и
структурированных записей (включая формат GraphRAG entities/relationships).

Поддерживаются:
  * структурированные текстовые блоки (Узел/Тип/Описание/Свойства/Связь);
  * простые русские/английские предложения с отношениями;
  * записи GraphRAG (``entities`` и ``relationships``) без тяжёлых библиотек;
  * сид-корпус по теме управляемого полёта и летательных аппаратов.

Модуль зависит только от domain и стандартной библиотеки.
[en] GraphRAG for the knowledge graph: node/edge extraction from texts and
structured records (including GraphRAG entities/relationships). Knowledge
depends on domain only.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from agi_evolution.domain.entities.knowledge_graph import (
    EdgeType,
    KnowledgeEdge,
    KnowledgeGraph,
    KnowledgeNode,
    normalize_edge_type,
)

_STRUCT_FIELD_ALIASES: Dict[str, str] = {
    "узел": "node",
    "объект": "node",
    "сущность": "node",
    "node": "node",
    "entity": "node",
    "имя": "node",
    "название": "node",
    "тип": "node_type",
    "тип узла": "node_type",
    "тип сущности": "node_type",
    "node_type": "node_type",
    "entity_type": "node_type",
    "type": "node_type",
    "описание": "description",
    "description": "description",
    "свойства": "properties",
    "свойство": "properties",
    "характеристики": "properties",
    "properties": "properties",
    "attributes": "properties",
    "связь": "edge",
    "ребро": "edge",
    "отношение": "edge",
    "edge": "edge",
    "relation": "edge",
    "relationship": "edge",
    "источник": "source",
    "от": "source",
    "source": "source",
    "source_id": "source",
    "src": "source",
    "цель": "target",
    "назначение": "target",
    "to": "target",
    "target": "target",
    "target_id": "target",
    "dst": "target",
    "тип связи": "edge_type",
    "тип отношения": "edge_type",
    "edge_type": "edge_type",
    "relation_type": "edge_type",
    "relationship_type": "edge_type",
    "вес": "weight",
    "вес связи": "weight",
    "weight": "weight",
    "описание связи": "edge_description",
    "описание отношения": "edge_description",
    "edge_description": "edge_description",
    "метаданные": "metadata",
    "metadata": "metadata",
}

_NODE_TYPE_ALIASES: Dict[str, str] = {
    "устройство": "device",
    "аппарат": "device",
    "устройство_": "device",
    "деталь": "part",
    "часть": "part",
    "элемент": "component",
    "компонент": "component",
    "узел": "component",
    "механизм": "mechanism",
    "процесс": "mechanism",
    "система": "system",
    "комплекс": "system",
    "материал": "material",
    "вещество": "material",
    "понятие": "concept",
    "концепция": "concept",
    "объект": "concept",
}

_COMMON_FIELDS = {
    "kind",
    "id",
    "node",
    "name",
    "title",
    "entity",
    "label",
    "node_id",
    "node_type",
    "type",
    "entity_type",
    "category",
    "description",
    "text",
    "summary",
    "content",
    "properties",
    "attributes",
    "tags",
    "keywords",
    "source",
    "source_id",
    "src",
    "from",
    "head",
    "source_name",
    "target",
    "target_id",
    "dst",
    "to",
    "tail",
    "target_name",
    "edge_type",
    "relation",
    "relationship_type",
    "predicate",
    "weight",
    "strength",
    "score",
    "embedding",
    "metadata",
}


def _clean_name(value: Any) -> str:
    raw = " ".join(str(value or "").strip().split())
    raw = raw.strip(" \t\r\n\"'«».,;:()[]{}")
    return raw


def _parse_weight(value: Any, default: float = 0.5) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _parse_properties(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, dict):
        return [str(key) for key in value.keys() if str(key).strip()]
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return []
        if text.startswith("[") and text.endswith("]"):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, list):
                    return _parse_properties(parsed)
            except Exception:
                text = text.strip("[]")
        parts = re.split(r"[,;|]+", text)
    elif isinstance(value, (list, tuple, set)):
        parts = [str(item) for item in value]
    else:
        parts = [str(value)]
    result: List[str] = []
    seen = set()
    for part in parts:
        clean = " ".join(part.strip().strip("\"'").split())
        if not clean or clean.lower() in seen:
            continue
        seen.add(clean.lower())
        result.append(clean)
    return result


def _parse_metadata(value: Any) -> Dict[str, Any]:
    if isinstance(value, dict):
        return dict(value)
    if isinstance(value, str) and value.strip():
        try:
            parsed = json.loads(value)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            return {}
    return {}


def normalize_node_type(value: Any) -> str:
    raw = str(value or "").strip().lower()
    if not raw:
        return "concept"
    raw = re.sub(r"[\s\-/]+", "_", raw)
    alias = _NODE_TYPE_ALIASES.get(raw)
    if alias:
        return alias
    return raw or "concept"


def infer_edge_type(description: Any, default: str = EdgeType.RELATED_TO.value) -> str:
    """[ru] Определить тип связи по тексту описания."""
    """[en] Infer an edge type from a description text."""
    text = str(description or "").lower().replace("ё", "е")
    if not text.strip():
        return normalize_edge_type(default)
    rules: Sequence[Tuple[str, str]] = (
        (r"используется\s+для|предназначен\w*\s+для|нуж\w*\s+для|служит\s+для|used\s+for", EdgeType.USED_FOR.value),
        (r"входит\s+в\s+состав|является\s+частью|часть\s+|part\s+of", EdgeType.PART_OF.value),
        (r"состоит\s+из|включает|has\s+part|includes", EdgeType.HAS_PART.value),
        (r"содержит|contains", EdgeType.CONTAINS.value),
        (r"является|представляет\s+собой|is\s+an?|разновидност", EdgeType.IS_A.value),
        (r"зависит\s+от|depends\s+on", EdgeType.DEPENDS_ON.value),
        (r"созда[её]т|создают|вызыва\w*|порожда\w*|вырабатыва\w*|формиру\w*|creates|causes|produces|generates", EdgeType.CAUSES.value),
        (r"соедин[её]н|подключ[её]н|connected\s+to", EdgeType.CONNECTED_TO.value),
        (r"использует|применяет|uses", EdgeType.USES.value),
        (r"поддерживает|supports", EdgeType.SUPPORTS.value),
        (r"хранит|stores", EdgeType.STORES.value),
        (r"способен|capable\s+of", EdgeType.CAPABLE_OF.value),
        (r"похож|similar\s+to", EdgeType.SIMILAR_TO.value),
        (r"противополож|opposite\s+to", EdgeType.OPPOSITE_TO.value),
        (r"рядом|near\s+to", EdgeType.NEAR_TO.value),
        (r"находится\s+в|расположен|located\s+at", EdgeType.AT_LOCATION.value),
        (r"связан|related\s+to", EdgeType.RELATED_TO.value),
    )
    for pattern, edge_type in rules:
        if re.search(pattern, text, re.IGNORECASE):
            return edge_type
    return normalize_edge_type(default)


def _split_arrow(value: str) -> List[str]:
    parts = [
        _clean_name(part)
        for part in re.split(r"\s*(?:->|→|=>|⟶)\s*", str(value or ""))
    ]
    return [part for part in parts if part]


def _parse_relation_expression(
    value: str,
    default_source: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    raw = str(value or "").strip()
    if not raw:
        return None
    # [ru] Явный тип: A -[type]-> B или A --type--> B
    # [en] Explicit type: A -[type]-> B or A --type--> B
    explicit = re.match(
        r"^\s*(?P<src>.*?)\s*-+\[\s*(?P<type>[^\]]+?)\s*\]+-*>\s*(?P<tgt>.+?)\s*$",
        raw,
    )
    if explicit:
        source = _clean_name(explicit.group("src")) or _clean_name(default_source)
        return {
            "source": source,
            "target": _clean_name(explicit.group("tgt")),
            "edge_type": explicit.group("type").strip(),
        }
    # [ru] A --type--> B
    # [en] A --type--> B
    explicit_arrow = re.match(
        r"^\s*(?P<src>.*?)\s*--\s*(?P<type>[A-Za-zа-яА-ЯёЁ_ -]+?)\s*-->\s*(?P<tgt>.+?)\s*$",
        raw,
    )
    if explicit_arrow:
        source = _clean_name(explicit_arrow.group("src")) or _clean_name(default_source)
        return {
            "source": source,
            "target": _clean_name(explicit_arrow.group("tgt")),
            "edge_type": explicit_arrow.group("type").strip(),
        }
    arrow = re.match(
        r"^\s*(?P<src>.*?)\s*(?:->|→|=>|⟶)\s*(?P<tgt>.+?)\s*$",
        raw,
    )
    if arrow:
        source = _clean_name(arrow.group("src")) or _clean_name(default_source)
        target_raw = arrow.group("tgt").strip()
        edge_type: Optional[str] = None
        parenthesized = re.match(r"^(?P<tgt>.+?)\s*[\(\[]\s*(?P<type>[^\)\]]+?)\s*[\)\]]\s*$", target_raw)
        if parenthesized:
            target_raw = parenthesized.group("tgt")
            edge_type = parenthesized.group("type")
        else:
            colon = re.match(r"^(?P<tgt>.+?)\s*:\s*(?P<type>[A-Za-zа-яА-ЯёЁ_ -]+)\s*$", target_raw)
            if colon:
                target_raw = colon.group("tgt")
                edge_type = colon.group("type")
        return {
            "source": source,
            "target": _clean_name(target_raw),
            "edge_type": _clean_name(edge_type) or "",
        }
    # [ru] Табличный формат: источник | цель | тип
    if "|" in raw:
        parts = [_clean_name(part) for part in raw.split("|")]
        if len(parts) >= 2 and parts[0] and parts[1]:
            return {
                "source": parts[0],
                "target": parts[1],
                "edge_type": parts[2] if len(parts) > 2 else "",
            }
    return None


def _split_part_list(value: str) -> List[str]:
    parts = [
        _clean_name(part)
        for part in re.split(r",|\s+и\s+|\s+and\s+", str(value or ""), flags=re.IGNORECASE)
    ]
    return [part for part in parts if part and len(part) <= 80]


_RAW_PATTERNS: Sequence[Tuple[str, str, bool]] = (
    # (pattern, edge_type, split_target_list)
    (r"^(.+?)\s+(?:является|служит)\s+частью\s+(.+)$", EdgeType.PART_OF.value, False),
    (r"^(.+?)\s+(?:входит|входят)\s+в\s+(?:состав\s+)?(.+)$", EdgeType.PART_OF.value, False),
    (r"^(.+?)\s*[-—:]\s*часть\s+(.+)$", EdgeType.PART_OF.value, False),
    (r"^(.+?)\s+is\s+(?:a\s+)?part\s+of\s+(.+)$", EdgeType.PART_OF.value, False),
    (r"^(.+?)\s+(?:состоит|состоят)\s+из\s+(.+)$", EdgeType.HAS_PART.value, True),
    (r"^(.+?)\s+(?:включает|включают|имеет\s+в\s+составе)\s+(.+)$", EdgeType.HAS_PART.value, True),
    (r"^(.+?)\s+(?:содержит|содержат)\s+(.+)$", EdgeType.CONTAINS.value, True),
    (r"^(.+?)\s+(?:has|includes)\s+(.+)$", EdgeType.HAS_PART.value, True),
    (r"^(.+?)\s+(?:соедин[её]н[аоы]?|подключ[её]н[аоы]?)\s+с\s+(.+)$", EdgeType.CONNECTED_TO.value, False),
    (r"^(.+?)\s+(?:связан[аоы]?)\s+с\s+(.+)$", EdgeType.CONNECTED_TO.value, False),
    (r"^(.+?)\s+is\s+connected\s+to\s+(.+)$", EdgeType.CONNECTED_TO.value, False),
    (r"^(.+?)\s+(?:зависит|зависят)\s+от\s+(.+)$", EdgeType.DEPENDS_ON.value, False),
    (r"^(.+?)\s+depends\s+on\s+(.+)$", EdgeType.DEPENDS_ON.value, False),
    (r"^(.+?)\s+(?:использует|используют|применяет|применяют)\s+(.+)$", EdgeType.USES.value, False),
    (r"^(.+?)\s+(?:используется|применяется|служит|нужен|нужна|нужно|предназначен[аоы]?)\s+для\s+(.+)$", EdgeType.USED_FOR.value, False),
    (r"^(.+?)\s+(?:is\s+used\s+for|used\s+for)\s+(.+)$", EdgeType.USED_FOR.value, False),
    (r"^(.+?)\s+uses\s+(.+)$", EdgeType.USES.value, False),
    (r"^(.+?)\s+(?:созда[её]т|создают|вырабатывает|вырабатывают|вызывает|вызывают|порождает|формирует)\s+(.+)$", EdgeType.CAUSES.value, False),
    (r"^(.+?)\s+(?:creates|causes|produces|generates)\s+(.+)$", EdgeType.CAUSES.value, False),
    (r"^(.+?)\s+(?:поддерживает|управляет|контролирует)\s+(.+)$", EdgeType.SUPPORTS.value, False),
    (r"^(.+?)\s+(?:supports|controls)\s+(.+)$", EdgeType.SUPPORTS.value, False),
    (r"^(.+?)\s+stores\s+(.+)$", EdgeType.STORES.value, False),
    (r"^(.+?)\s+(?:является|представляет\s+собой|—\s*это|-\s*это)\s+(.+)$", EdgeType.IS_A.value, False),
    (r"^(.+?)\s+is\s+(?:an?|the)\s+(.+)$", EdgeType.IS_A.value, False),
)


def _extract_raw_records(text: str) -> List[Dict[str, Any]]:
    """[ru] Извлечь узлы/связи из простых предложений."""
    """[en] Extract nodes/edges from simple natural-language sentences."""
    records: List[Dict[str, Any]] = []
    sentences = [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?;])\s+|\n+", str(text or ""))
        if sentence.strip()
    ]
    for sentence in sentences:
        clean_sentence = _clean_name(sentence)
        if len(clean_sentence) < 6:
            continue
        for pattern, edge_type, split_targets in _RAW_PATTERNS:
            match = re.match(pattern, clean_sentence, re.IGNORECASE)
            if not match:
                continue
            source = _clean_name(match.group(1))
            target_raw = _clean_name(match.group(2))
            targets = _split_part_list(target_raw) if split_targets else [target_raw]
            for target in targets:
                if not source or not target or source.lower() == target.lower():
                    continue
                if len(source) > 80 or len(target) > 80:
                    continue
                records.append({
                    "kind": "node",
                    "node": source,
                    "node_type": "concept",
                    "description": source,
                    "properties": [],
                    "metadata": {"source": "text"},
                })
                records.append({
                    "kind": "node",
                    "node": target,
                    "node_type": "concept",
                    "description": target,
                    "properties": [],
                    "metadata": {"source": "text"},
                })
                records.append({
                    "kind": "edge",
                    "source": source,
                    "target": target,
                    "edge_type": edge_type,
                    "weight": 0.6,
                    "description": clean_sentence,
                    "metadata": {"source": "text"},
                })
            break
    return records


class KnowledgeGraphRAG:
    """
    [ru] Наполнение графа знаний из текстов и записей GraphRAG.
    [en] Populates the knowledge graph from texts and GraphRAG records.
    """

    def __init__(
        self,
        graph: Optional[KnowledgeGraph] = None,
        *,
        infer_edge_types: bool = True,
    ) -> None:
        self.graph: KnowledgeGraph = graph or KnowledgeGraph()
        self.infer_edge_types = bool(infer_edge_types)
        self._aliases: Dict[str, str] = {}

    # ------------------------------------------------------------------ parse
    def parse_text(self, text: str) -> List[Dict[str, Any]]:
        """[ru] Разобрать структурированные поля и сырые предложения."""
        """[en] Parse structured fields and raw sentences."""
        records: List[Dict[str, Any]] = []
        current: Dict[str, Any] = {}
        last_edge: Optional[Dict[str, Any]] = None

        def flush() -> None:
            nonlocal current, last_edge
            if current:
                node_name = _clean_name(current.get("node"))
                if node_name:
                    records.append({
                        "kind": "node",
                        "node": node_name,
                        "node_type": normalize_node_type(current.get("node_type")),
                        "description": str(current.get("description") or node_name).strip(),
                        "properties": _parse_properties(current.get("properties")),
                        "metadata": _parse_metadata(current.get("metadata")),
                    })
                edges = list(current.get("_edges") or [])
                if current.get("source") and current.get("target"):
                    edges.append({
                        "source": current.get("source"),
                        "target": current.get("target"),
                        "edge_type": current.get("edge_type", ""),
                        "weight": current.get("weight", 0.5),
                        "description": current.get("edge_description", ""),
                    })
                for edge in edges:
                    source = _clean_name(edge.get("source")) or node_name
                    target = _clean_name(edge.get("target"))
                    if not source or not target:
                        continue
                    edge_description = str(
                        edge.get("description")
                        or current.get("edge_description")
                        or ""
                    ).strip()
                    edge_type = edge.get("edge_type") or current.get("edge_type") or ""
                    if not str(edge_type).strip() and self.infer_edge_types:
                        edge_type = infer_edge_type(edge_description)
                    records.append({
                        "kind": "edge",
                        "source": source,
                        "target": target,
                        "edge_type": normalize_edge_type(edge_type or EdgeType.RELATED_TO.value),
                        "weight": _parse_weight(edge.get("weight", current.get("weight")), 0.5),
                        "description": edge_description,
                        "metadata": _parse_metadata(current.get("metadata")),
                    })
            current = {}
            last_edge = None

        for raw_line in str(text or "").splitlines():
            line = raw_line.strip()
            if not line:
                flush()
                continue
            if line.startswith("#"):
                flush()
                continue
            if len(line) >= 3 and set(line) <= {"-", "=", "*"}:
                flush()
                continue
            separator = "：" if "：" in line and ":" not in line else ":"
            if separator in line:
                key, value = line.split(separator, maxsplit=1)
                field = _STRUCT_FIELD_ALIASES.get(key.strip().lower())
                if field is None:
                    flush()
                    records.extend(_extract_raw_records(line))
                    continue
                value = value.strip()
                if not value:
                    continue
                if field == "node":
                    if current.get("node") or current.get("source") or current.get("target") or current.get("_edges"):
                        flush()
                    current["node"] = value
                    continue
                if field == "edge":
                    parsed = _parse_relation_expression(value, current.get("node"))
                    if parsed:
                        parsed["weight"] = current.get("weight", 0.5)
                        parsed["description"] = ""
                        current.setdefault("_edges", []).append(parsed)
                        last_edge = parsed
                    continue
                if field == "node_type" and current.get("source") and not current.get("node"):
                    field = "edge_type"
                if field in ("edge_type", "weight", "edge_description"):
                    if last_edge is not None:
                        target_key = {
                            "edge_type": "edge_type",
                            "weight": "weight",
                            "edge_description": "description",
                        }[field]
                        if field == "weight":
                            last_edge[target_key] = _parse_weight(value, 0.5)
                        else:
                            last_edge[target_key] = value
                    else:
                        current[field] = _parse_weight(value, 0.5) if field == "weight" else value
                    continue
                if field == "source":
                    current["source"] = value
                    continue
                if field == "target":
                    current["target"] = value
                    continue
                current[field] = value
                continue
            flush()
            records.extend(_extract_raw_records(line))
        flush()
        return records

    def ingest_text(self, text: str) -> List[Dict[str, Any]]:
        records = self.parse_text(text)
        self.ingest_records(records)
        return records

    def ingest_file(self, path: Any) -> List[Dict[str, Any]]:
        with open(Path(path), "r", encoding="utf-8") as handle:
            return self.ingest_text(handle.read())

    # ---------------------------------------------------------------- ingest
    def _resolve_or_ensure(self, value: Any, **metadata: Any) -> Optional[KnowledgeNode]:
        key = _clean_name(value)
        if not key:
            return None
        if key in self._aliases:
            node_id = self._aliases[key]
            node = self.graph.nodes.get(node_id)
            if node is not None:
                return node
        node = self.graph.get_node(key)
        if node is not None:
            self._aliases.setdefault(key.lower(), node.id)
            return node
        node = self.graph.ensure_node(key, "concept", description="", metadata=metadata)
        self._aliases.setdefault(key.lower(), node.id)
        return node

    def ingest_node(self, record: Dict[str, Any]) -> Optional[KnowledgeNode]:
        data = dict(record or {})
        name = ""
        for key in ("node", "title", "name", "entity", "label", "node_id"):
            candidate = _clean_name(data.get(key))
            if candidate:
                name = candidate
                break
        if not name:
            return None
        node_type = normalize_node_type(
            data.get("node_type")
            or data.get("type")
            or data.get("entity_type")
            or data.get("category")
            or "concept"
        )
        description = str(
            data.get("description")
            or data.get("summary")
            or data.get("text")
            or data.get("content")
            or ""
        ).strip()
        properties = _parse_properties(
            data.get("properties")
            if data.get("properties") is not None
            else data.get("attributes")
            if data.get("attributes") is not None
            else data.get("tags") or data.get("keywords")
        )
        metadata = _parse_metadata(data.get("metadata"))
        metadata.setdefault("source", str(data.get("source") or "graphrag"))
        for key, value in data.items():
            if key not in _COMMON_FIELDS and key not in metadata:
                metadata[key] = value
        existing = self.graph.get_node(name)
        node = self.graph.ensure_node(
            name,
            node_type,
            description,
            properties,
            metadata=metadata,
        )
        for alias_key in ("id", "node_id", "name", "title", "entity"):
            alias = _clean_name(data.get(alias_key))
            if alias:
                self._aliases[alias.lower()] = node.id
        if existing is not None:
            if node_type and node.node_type == "concept" and node_type != "concept":
                node.node_type = node_type
                node.refresh_embedding()
        return node

    def ingest_relationship(self, record: Dict[str, Any]) -> Optional[KnowledgeEdge]:
        data = dict(record or {})
        source_value = None
        for key in ("source", "source_id", "src", "from", "head", "source_name"):
            if data.get(key) not in (None, ""):
                source_value = data.get(key)
                break
        target_value = None
        for key in ("target", "target_id", "dst", "to", "tail", "target_name"):
            if data.get(key) not in (None, ""):
                target_value = data.get(key)
                break
        if source_value is None or target_value is None:
            return None
        source_node = self._resolve_or_ensure(source_value, source="graphrag")
        target_node = self._resolve_or_ensure(target_value, source="graphrag")
        if source_node is None or target_node is None:
            return None
        if source_node.id == target_node.id:
            return None
        description = str(
            data.get("description")
            or data.get("summary")
            or data.get("text")
            or ""
        ).strip()
        raw_type = (
            data.get("edge_type")
            or data.get("relation")
            or data.get("relationship_type")
            or data.get("predicate")
            or data.get("type")
            or ""
        )
        if not str(raw_type).strip():
            raw_type = infer_edge_type(description) if self.infer_edge_types else EdgeType.RELATED_TO.value
        edge_type = normalize_edge_type(raw_type)
        weight = _parse_weight(
            data.get("weight", data.get("strength", data.get("score"))),
            0.5,
        )
        metadata = _parse_metadata(data.get("metadata"))
        metadata.setdefault("source", str(data.get("source") or "graphrag"))
        for key, value in data.items():
            if key not in _COMMON_FIELDS and key not in metadata:
                metadata[key] = value
        return self.graph.connect(
            source_node,
            target_node,
            edge_type,
            description=description,
            weight=weight,
            metadata=metadata,
        )

    def ingest_entities(self, entities: Iterable[Any]) -> KnowledgeGraph:
        for entity in entities or []:
            if isinstance(entity, KnowledgeNode):
                self._aliases[entity.id.lower()] = self.graph.add_node(entity).id
                self._aliases[entity.name.lower()] = entity.id
            elif isinstance(entity, dict):
                self.ingest_node(entity)
        return self.graph

    def ingest_relationships(self, relationships: Iterable[Any]) -> KnowledgeGraph:
        for relationship in relationships or []:
            if isinstance(relationship, KnowledgeEdge):
                self.ingest_relationship(relationship.to_dict())
            elif isinstance(relationship, dict):
                self.ingest_relationship(relationship)
        return self.graph

    def ingest_records(self, records: Iterable[Any]) -> KnowledgeGraph:
        for record in records or []:
            if not isinstance(record, dict):
                continue
            if "entities" in record or "relationships" in record:
                self.ingest_record_bundle(record)
                continue
            kind = str(record.get("kind") or "").strip().lower()
            if kind == "node":
                self.ingest_node(record)
                continue
            if kind == "edge":
                self.ingest_relationship(record)
                continue
            is_edge = any(
                key in record
                for key in (
                    "source",
                    "source_id",
                    "src",
                    "target",
                    "target_id",
                    "dst",
                    "relation",
                    "relationship_type",
                    "edge_type",
                )
            )
            if is_edge:
                self.ingest_relationship(record)
            else:
                self.ingest_node(record)
        return self.graph

    def ingest_record_bundle(self, bundle: Dict[str, Any]) -> KnowledgeGraph:
        if isinstance(bundle.get("entities"), (list, tuple)):
            self.ingest_entities(bundle["entities"])
        elif bundle.get("entities") is not None:
            self.ingest_entities([bundle["entities"]])
        if isinstance(bundle.get("relationships"), (list, tuple)):
            self.ingest_relationships(bundle["relationships"])
        elif bundle.get("relationships") is not None:
            self.ingest_relationships([bundle["relationships"]])
        return self.graph

    def ingest_graphrag(
        self,
        entities: Iterable[Any],
        relationships: Iterable[Any],
    ) -> KnowledgeGraph:
        """[ru] Импорт результатов GraphRAG (entities + relationships)."""
        """[en] Import GraphRAG outputs (entities + relationships)."""
        self.ingest_entities(entities)
        self.ingest_relationships(relationships)
        return self.graph

    # ------------------------------------------------------------------- seed
    def build_seed_graph(self) -> KnowledgeGraph:
        self.ingest_text(SEED_TEXTS)
        self.ingest_records(SEED_RECORDS)
        return self.graph


# ---------------------------------------------------------------------------
# Seed corpus: управляемое перемещение человека по воздуху.
# ---------------------------------------------------------------------------

def _seed_node(
    name: str,
    node_type: str,
    description: str,
    properties: Sequence[str],
) -> Dict[str, Any]:
    return {
        "name": name,
        "node_type": node_type,
        "description": description,
        "properties": list(properties),
    }


def _seed_edge(
    source: str,
    target: str,
    edge_type: str,
    weight: float,
    description: str,
) -> Dict[str, Any]:
    return {
        "source": source,
        "target": target,
        "edge_type": edge_type,
        "weight": weight,
        "description": description,
    }


_SEED_PURPOSE = "устройства для управляемого перемещения человека по воздуху"

SEED_NODES: List[Dict[str, Any]] = [
    _seed_node(
        "фюзеляж",
        "part",
        f"несущий корпус {_SEED_PURPOSE}; в нём размещают человека, закрепляют крыло, силовую установку и органы управления",
        ["корпус", "размещение человека", "крепление частей", "несущая конструкция"],
    ),
    _seed_node(
        "крыло",
        "part",
        f"аэродинамическая несущая поверхность {_SEED_PURPOSE}, создающая подъёмную силу при обтекании потоком воздуха",
        ["подъёмная сила", "аэродинамика", "несущая поверхность"],
    ),
    _seed_node(
        "двигатель внутреннего сгорания",
        "device",
        f"двигатель {_SEED_PURPOSE}, преобразующий энергию сгорания топлива в механическую работу вращения вала",
        ["топливо", "вращение вала", "механическая работа"],
    ),
    _seed_node(
        "электродвигатель",
        "device",
        f"электрический двигатель {_SEED_PURPOSE}, преобразующий энергию накопителя в механическую работу вращения вала",
        ["электричество", "вращение вала", "механическая работа"],
    ),
    _seed_node(
        "воздушный винт",
        "part",
        f"лопастной движитель {_SEED_PURPOSE}, создающий воздушную струю и тягу при вращении вала",
        ["тяга", "воздушная струя", "вращение"],
    ),
    _seed_node(
        "вал",
        "part",
        f"вращающийся вал, передающий механическую работу двигателя воздушному винту {_SEED_PURPOSE}",
        ["вращение", "передача работы"],
    ),
    _seed_node(
        "топливный бак",
        "part",
        f"ёмкость для хранения топлива и подачи его в двигатель {_SEED_PURPOSE}",
        ["топливо", "хранение"],
    ),
    _seed_node(
        "топливо",
        "material",
        f"вещество, выделяющее энергию при сгорании в двигателе {_SEED_PURPOSE}",
        ["энергия", "горение"],
    ),
    _seed_node(
        "аккумулятор",
        "component",
        f"накопитель электрической энергии для питания электродвигателя {_SEED_PURPOSE}",
        ["энергия", "электричество"],
    ),
    _seed_node(
        "подвижная поверхность",
        "part",
        f"шарнирно закреплённая поверхность крыла для изменения подъёмной силы и моментов {_SEED_PURPOSE}",
        ["шарнир", "изменение сил", "управление"],
    ),
    _seed_node(
        "орган управления",
        "part",
        f"рычаг или педаль, которыми человек задаёт направление и ориентацию {_SEED_PURPOSE}",
        ["рычаг", "педаль", "управление"],
    ),
    _seed_node(
        "тяга управления",
        "part",
        f"трос или жёсткая тяга, передающая перемещение органа управления к подвижной поверхности {_SEED_PURPOSE}",
        ["передача усилия", "трос"],
    ),
    _seed_node(
        "ось",
        "part",
        f"ось, вокруг которой поворачивается подвижная поверхность или вращается вал {_SEED_PURPOSE}",
        ["вращение", "шарнир"],
    ),
    _seed_node(
        "шасси",
        "part",
        f"колёсные опоры для разгона, взлёта и посадки {_SEED_PURPOSE}",
        ["опоры", "колёса", "взлёт", "посадка"],
    ),
    _seed_node(
        "кресло",
        "part",
        f"место размещения человека в фюзеляже рядом с органами управления {_SEED_PURPOSE}",
        ["размещение человека", "кресло"],
    ),
    _seed_node(
        "подъёмная сила",
        "mechanism",
        f"аэродинамическая сила, удерживающая {_SEED_PURPOSE} в воздухе",
        ["аэродинамика", "воздух", "удержание"],
    ),
    _seed_node(
        "тяга",
        "mechanism",
        f"сила, разгоняющая {_SEED_PURPOSE} в выбранном направлении",
        ["движение", "сила"],
    ),
    _seed_node(
        "управление движением",
        "mechanism",
        f"изменение направления, скорости и ориентации {_SEED_PURPOSE} для перемещения в любом направлении",
        ["управление", "направление", "ориентация"],
    ),
    _seed_node(
        "поток воздуха",
        "mechanism",
        f"движение воздуха относительно поверхности, создающее подъёмную силу {_SEED_PURPOSE}",
        ["воздух", "обтекание", "аэродинамика"],
    ),
    _seed_node(
        "устойчивость",
        "mechanism",
        f"способность {_SEED_PURPOSE} сохранять ориентацию и равновесие при возмущениях",
        ["равновесие", "стабилизация", "ориентация"],
    ),
    _seed_node(
        "лёгкий прочный материал",
        "material",
        f"материал для изготовления корпуса и поверхностей {_SEED_PURPOSE}",
        ["прочность", "лёгкость", "материал"],
    ),
]

SEED_EDGES: List[Dict[str, Any]] = [
    _seed_edge("крыло", "фюзеляж", "connected_to", 0.9, f"крыло прикреплено к фюзеляжу и создаёт подъёмную силу {_SEED_PURPOSE}"),
    _seed_edge("крыло", "подъёмная сила", "causes", 0.95, f"крыло создаёт подъёмную силу при обтекании потоком воздуха для {_SEED_PURPOSE}"),
    _seed_edge("поток воздуха", "подъёмная сила", "causes", 0.85, f"поток воздуха при обтекании крыла создаёт подъёмную силу для {_SEED_PURPOSE}"),
    _seed_edge("двигатель внутреннего сгорания", "вал", "connected_to", 0.9, f"двигатель вращает вал для передачи работы движителю {_SEED_PURPOSE}"),
    _seed_edge("вал", "воздушный винт", "connected_to", 0.9, f"вал передаёт вращение двигателя воздушному винту {_SEED_PURPOSE}"),
    _seed_edge("воздушный винт", "тяга", "causes", 0.95, f"воздушный винт создаёт воздушную струю и тягу для разгона и движения {_SEED_PURPOSE}"),
    _seed_edge("двигатель внутреннего сгорания", "топливо", "uses", 0.85, f"двигатель использует топливо для создания механической работы и тяги {_SEED_PURPOSE}"),
    _seed_edge("топливный бак", "топливо", "stores", 0.85, f"топливный бак хранит топливо для питания двигателя {_SEED_PURPOSE}"),
    _seed_edge("топливный бак", "двигатель внутреннего сгорания", "connected_to", 0.85, f"топливный бак соединён с двигателем и подаёт топливо {_SEED_PURPOSE}"),
    _seed_edge("аккумулятор", "электродвигатель", "connected_to", 0.85, f"аккумулятор соединён с электродвигателем и питает его энергией {_SEED_PURPOSE}"),
    _seed_edge("электродвигатель", "вал", "connected_to", 0.85, f"электродвигатель вращает вал для передачи работы движителю {_SEED_PURPOSE}"),
    _seed_edge("орган управления", "тяга управления", "connected_to", 0.9, f"орган управления соединён с тягой управления для передачи команд {_SEED_PURPOSE}"),
    _seed_edge("тяга управления", "подвижная поверхность", "connected_to", 0.9, f"тяга управления отклоняет подвижную поверхность для управления {_SEED_PURPOSE}"),
    _seed_edge("подвижная поверхность", "ось", "connected_to", 0.85, f"подвижная поверхность поворачивается на оси от органа управления {_SEED_PURPOSE}"),
    _seed_edge("подвижная поверхность", "крыло", "part_of", 0.9, f"подвижная поверхность является отклоняемой частью крыла для управления {_SEED_PURPOSE}"),
    _seed_edge("подвижная поверхность", "управление движением", "causes", 0.9, f"отклонение подвижной поверхности изменяет силы и моменты для управления движением {_SEED_PURPOSE}"),
    _seed_edge("тяга", "управление движением", "related_to", 0.8, f"тяга разгоняет устройство для управляемого перемещения человека по воздуху, а управление движением задаёт направление {_SEED_PURPOSE}"),
    _seed_edge("подъёмная сила", "устойчивость", "related_to", 0.8, f"подъёмная сила и устойчивость удерживают устройство в воздухе при {_SEED_PURPOSE}"),
    _seed_edge("орган управления", "управление движением", "connected_to", 0.85, f"орган управления передаёт команды человека на управление движением устройства {_SEED_PURPOSE}"),
    _seed_edge("шасси", "фюзеляж", "supports", 0.85, f"шасси поддерживает фюзеляж при разгоне, взлёте и посадке {_SEED_PURPOSE}"),
    _seed_edge("кресло", "фюзеляж", "part_of", 0.85, f"кресло является частью фюзеляжа и размещает человека рядом с органами управления {_SEED_PURPOSE}"),
    _seed_edge("лёгкий прочный материал", "фюзеляж", "used_in", 0.8, f"лёгкий прочный материал используется в конструкции фюзеляжа {_SEED_PURPOSE}"),
    _seed_edge("лёгкий прочный материал", "крыло", "used_in", 0.8, f"лёгкий прочный материал используется в конструкции крыла {_SEED_PURPOSE}"),
    _seed_edge("управление движением", "устойчивость", "depends_on", 0.8, f"надёжное управление движением требует устойчивости устройства {_SEED_PURPOSE}"),
]

# [ru] Убираем возможные дубликаты пар, оставляя последнюю спецификацию.
# [en] Drop duplicate pairs keeping the last specification.
_seen_pairs: set = set()
_unique_edges: List[Dict[str, Any]] = []
for _edge in reversed(SEED_EDGES):
    _key = tuple(sorted((_edge["source"], _edge["target"])))
    if _key in _seen_pairs:
        continue
    _seen_pairs.add(_key)
    _unique_edges.append(_edge)
SEED_EDGES = list(reversed(_unique_edges))


def _render_seed_texts() -> str:
    blocks: List[str] = []
    for node in SEED_NODES:
        blocks.append(
            "\n".join(
                [
                    f"Узел: {node['name']}",
                    f"Тип: {node['node_type']}",
                    f"Описание: {node['description']}",
                    f"Свойства: {'; '.join(node['properties'])}",
                ]
            )
        )
    for edge in SEED_EDGES:
        blocks.append(
            "\n".join(
                [
                    f"Связь: {edge['source']} -> {edge['target']}",
                    f"Тип связи: {edge['edge_type']}",
                    f"Вес: {edge['weight']}",
                    f"Описание связи: {edge['description']}",
                ]
            )
        )
    return "\n\n".join(blocks)


SEED_TEXTS: str = _render_seed_texts()
SEED_RECORDS: List[Dict[str, Any]] = [
    {"kind": "node", **node} for node in SEED_NODES
] + [
    {"kind": "edge", **edge} for edge in SEED_EDGES
]


def build_seed_graphrag(graph: Optional[KnowledgeGraph] = None) -> KnowledgeGraphRAG:
    rag = KnowledgeGraphRAG(graph)
    rag.build_seed_graph()
    return rag


def build_seed_knowledge_graph() -> KnowledgeGraph:
    return build_seed_graphrag().graph


__all__ = [
    "KnowledgeGraphRAG",
    "SEED_EDGES",
    "SEED_NODES",
    "SEED_RECORDS",
    "SEED_TEXTS",
    "build_seed_graphrag",
    "build_seed_knowledge_graph",
    "infer_edge_type",
    "normalize_node_type",
]
