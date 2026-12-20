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


SEED_NODES: List[Dict[str, Any]] = [
    _seed_node(
        "летательный аппарат",
        "device",
        "устройство для управляемого перемещения человека по воздуху с помощью подъёмной силы и тяги",
        ["устройство", "управляемое перемещение", "человек", "воздух", "полёт"],
    ),
    _seed_node(
        "самолёт",
        "device",
        "летательный аппарат тяжелее воздуха с крылом и двигателем для управляемого полёта и перемещения человека по воздуху",
        ["управляемый полёт", "перемещение человека", "крыло", "двигатель", "воздух"],
    ),
    _seed_node(
        "вертолёт",
        "device",
        "летательный аппарат с несущим винтом для вертикального взлёта и управляемого перемещения человека по воздуху",
        ["вертикальный взлёт", "управляемый полёт", "перемещение человека", "несущий винт"],
    ),
    _seed_node(
        "фюзеляж",
        "part",
        "корпус самолёта или вертолёта, несущий экипаж, пассажиров и грузы",
        ["корпус", "перевозка людей", "компоновка"],
    ),
    _seed_node(
        "крыло",
        "part",
        "несущая поверхность самолёта, создающая подъёмную силу при обтекании воздухом",
        ["подъёмная сила", "аэродинамика", "несущая поверхность"],
    ),
    _seed_node(
        "элерон",
        "part",
        "подвижная часть крыла, управляющая креном летательного аппарата",
        ["управление креном", "управление полётом", "подвижная поверхность"],
    ),
    _seed_node(
        "закрылок",
        "part",
        "подвижная часть крыла, увеличивающая подъёмную силу на взлёте и посадке",
        ["подъёмная сила", "взлёт", "посадка"],
    ),
    _seed_node(
        "хвостовое оперение",
        "part",
        "стабилизатор и рули в хвостовой части для устойчивости и управления полётом",
        ["устойчивость", "управление полётом", "стабилизатор"],
    ),
    _seed_node(
        "руль высоты",
        "part",
        "орган управления тангажом и углом наклона летательного аппарата",
        ["тангаж", "управление полётом", "руль"],
    ),
    _seed_node(
        "руль направления",
        "part",
        "орган управления рысканием и направлением полёта летательного аппарата",
        ["рыскание", "направление полёта", "управление полётом"],
    ),
    _seed_node(
        "двигатель",
        "component",
        "силовая установка, преобразующая энергию топлива или аккумулятора в тягу для движения",
        ["тяга", "преобразование энергии", "силовая установка"],
    ),
    _seed_node(
        "турбореактивный двигатель",
        "component",
        "реактивный двигатель, создающий тягу струёй горячего газа",
        ["реактивная тяга", "двигатель", "сжатие воздуха"],
    ),
    _seed_node(
        "турбовинтовой двигатель",
        "component",
        "авиационный двигатель, вращающий воздушный винт для создания тяги",
        ["воздушный винт", "тяга", "двигатель"],
    ),
    _seed_node(
        "электродвигатель",
        "component",
        "электрический двигатель, преобразующий энергию аккумулятора в механическую тягу",
        ["электрическая тяга", "аккумулятор", "двигатель"],
    ),
    _seed_node(
        "воздушный винт",
        "component",
        "пропеллер, преобразующий мощность двигателя в тягу для полёта",
        ["тяга", "пропеллер", "движитель"],
    ),
    _seed_node(
        "несущий винт",
        "component",
        "вращающийся винт вертолёта, создающий подъёмную силу и тягу",
        ["подъёмная сила", "тяга", "вертикальный взлёт"],
    ),
    _seed_node(
        "топливный бак",
        "part",
        "ёмкость для хранения авиационного топлива и питания двигателя",
        ["хранение топлива", "топливо", "бак"],
    ),
    _seed_node(
        "система управления",
        "system",
        "комплекс устройств и органов управления для изменения траектории и ориентации аппарата",
        ["управление полётом", "траектория", "органы управления"],
    ),
    _seed_node(
        "система управления полётом",
        "system",
        "бортовой комплекс навигации, автопилота, датчиков и приводов для управления полётом",
        ["управление полётом", "навигация", "автопилот", "траектория"],
    ),
    _seed_node(
        "автопилот",
        "component",
        "устройство автоматического управления рулями и траекторией полёта",
        ["автоматическое управление", "управление полётом", "траектория"],
    ),
    _seed_node(
        "гироскоп",
        "component",
        "датчик ориентации и угловой скорости для стабилизации и управления полётом",
        ["ориентация", "стабилизация", "управление полётом", "датчик"],
    ),
    _seed_node(
        "акселерометр",
        "component",
        "датчик ускорения для навигации и управления движением аппарата",
        ["ускорение", "навигация", "датчик"],
    ),
    _seed_node(
        "навигационная система",
        "system",
        "система определения положения и маршрута для управления полётом",
        ["навигация", "маршрут", "управление полётом"],
    ),
    _seed_node(
        "сервопривод",
        "component",
        "исполнительный привод, отклоняющий рули по командам системы управления",
        ["привод", "руль", "управление полётом"],
    ),
    _seed_node(
        "система электроснабжения",
        "system",
        "бортовая система питания приборов, приводов и электродвигателей",
        ["электроснабжение", "энергия", "питание"],
    ),
    _seed_node(
        "аккумулятор",
        "component",
        "источник электрической энергии для электродвигателя и бортовых систем",
        ["энергия", "электричество", "накопитель"],
    ),
    _seed_node(
        "генератор",
        "component",
        "устройство выработки электрической энергии для бортовых систем",
        ["энергия", "электричество", "преобразование энергии"],
    ),
    _seed_node(
        "шасси",
        "part",
        "опоры летательного аппарата для взлёта, посадки и перемещения по земле",
        ["взлёт", "посадка", "опоры"],
    ),
    _seed_node(
        "кабина пилота",
        "part",
        "помещение с органами управления и приборами для пилота",
        ["пилот", "органы управления", "приборы"],
    ),
    _seed_node(
        "тяга",
        "mechanism",
        "сила, движущая летательный аппарат вперёд и создаваемая двигателем или винтом",
        ["движение вперёд", "сила", "полёт"],
    ),
    _seed_node(
        "подъёмная сила",
        "mechanism",
        "аэродинамическая сила крыла или несущего винта, удерживающая аппарат в воздухе",
        ["аэродинамика", "крыло", "несущий винт", "полёт"],
    ),
    _seed_node(
        "управление полётом",
        "mechanism",
        "изменение траектории и ориентации летательного аппарата рулями, тягой и автоматикой",
        ["траектория", "ориентация", "управляемое движение", "полёт"],
    ),
    _seed_node(
        "перемещение человека по воздуху",
        "mechanism",
        "управляемое перемещение человека по воздуху на летательном аппарате",
        ["перемещение человека", "воздух", "управляемый полёт", "транспортировка"],
    ),
    _seed_node(
        "преобразование энергии",
        "mechanism",
        "превращение химической или электрической энергии в механическую работу двигателя",
        ["энергия", "работа", "двигатель"],
    ),
    _seed_node(
        "авиационное топливо",
        "material",
        "жидкое топливо, выделяющее энергию при сгорании в двигателе",
        ["топливо", "энергия", "горение"],
    ),
    _seed_node(
        "алюминиевый сплав",
        "material",
        "лёгкий прочный материал для силового набора фюзеляжа",
        ["лёгкость", "прочность", "металл"],
    ),
    _seed_node(
        "углепластик",
        "material",
        "композиционный материал повышенной прочности для крыла и несущих поверхностей",
        ["композит", "прочность", "лёгкость"],
    ),
    _seed_node(
        "титановый сплав",
        "material",
        "прочный коррозионностойкий материал для ответственных деталей шасси",
        ["прочность", "коррозионная стойкость", "металл"],
    ),
    _seed_node(
        "композитный материал",
        "material",
        "искусственный материал из нескольких компонентов для облегчения конструкции",
        ["композит", "лёгкость", "конструкция"],
    ),
]

SEED_EDGES: List[Dict[str, Any]] = [
    _seed_edge("самолёт", "летательный аппарат", "is_a", 0.95, "самолёт является летательным аппаратом для управляемого перемещения человека по воздуху"),
    _seed_edge("вертолёт", "летательный аппарат", "is_a", 0.95, "вертолёт является летательным аппаратом для управляемого перемещения человека по воздуху"),
    _seed_edge("крыло", "самолёт", "part_of", 0.95, "крыло является частью самолёта и создаёт подъёмную силу для управляемого полёта"),
    _seed_edge("фюзеляж", "самолёт", "part_of", 0.9, "фюзеляж является корпусом и частью самолёта для перевозки человека по воздуху"),
    _seed_edge("двигатель", "самолёт", "part_of", 0.9, "двигатель является силовой установкой и частью самолёта, создающей тягу"),
    _seed_edge("топливный бак", "самолёт", "part_of", 0.8, "топливный бак является частью самолёта и хранит топливо для двигателя"),
    _seed_edge("шасси", "самолёт", "part_of", 0.8, "шасси является частью самолёта для взлёта и посадки"),
    _seed_edge("система управления", "самолёт", "part_of", 0.9, "система управления является частью самолёта и управляет полётом"),
    _seed_edge("система управления полётом", "самолёт", "part_of", 0.9, "система управления полётом входит в состав самолёта и управляет траекторией"),
    _seed_edge("элерон", "крыло", "part_of", 0.85, "элерон является подвижной частью крыла для управления креном и полётом"),
    _seed_edge("закрылок", "крыло", "part_of", 0.8, "закрылок является частью крыла и увеличивает подъёмную силу"),
    _seed_edge("хвостовое оперение", "фюзеляж", "part_of", 0.85, "хвостовое оперение является частью фюзеляжа для устойчивости и управления полётом"),
    _seed_edge("руль высоты", "хвостовое оперение", "part_of", 0.85, "руль высоты является частью хвостового оперения для управления тангажом"),
    _seed_edge("руль направления", "хвостовое оперение", "part_of", 0.85, "руль направления является частью хвостового оперения для управления направлением полёта"),
    _seed_edge("кабина пилота", "фюзеляж", "part_of", 0.85, "кабина пилота является частью фюзеляжа и содержит органы управления"),
    _seed_edge("автопилот", "система управления полётом", "part_of", 0.85, "автопилот является частью системы управления полётом"),
    _seed_edge("навигационная система", "система управления полётом", "part_of", 0.8, "навигационная система является частью системы управления полётом"),
    _seed_edge("гироскоп", "система управления полётом", "part_of", 0.8, "гироскоп является датчиком ориентации в системе управления полётом"),
    _seed_edge("акселерометр", "система управления полётом", "part_of", 0.75, "акселерометр является датчиком ускорения в системе управления полётом"),
    _seed_edge("сервопривод", "система управления полётом", "part_of", 0.8, "сервопривод является исполнительным приводом системы управления полётом"),
    _seed_edge("система электроснабжения", "самолёт", "part_of", 0.8, "система электроснабжения является частью самолёта и питает оборудование"),
    _seed_edge("аккумулятор", "система электроснабжения", "part_of", 0.8, "аккумулятор является частью системы электроснабжения"),
    _seed_edge("генератор", "система электроснабжения", "part_of", 0.8, "генератор является частью системы электроснабжения и вырабатывает энергию"),
    _seed_edge("воздушный винт", "самолёт", "part_of", 0.8, "воздушный винт является движителем и частью самолёта"),
    _seed_edge("несущий винт", "вертолёт", "part_of", 0.9, "несущий винт является частью вертолёта и создаёт подъёмную силу"),
    _seed_edge("фюзеляж", "вертолёт", "part_of", 0.75, "фюзеляж является корпусом и частью вертолёта"),
    _seed_edge("турбореактивный двигатель", "двигатель", "is_a", 0.9, "турбореактивный двигатель является разновидностью двигателя, создающей реактивную тягу"),
    _seed_edge("турбовинтовой двигатель", "двигатель", "is_a", 0.85, "турбовинтовой двигатель является разновидностью двигателя для воздушного винта"),
    _seed_edge("электродвигатель", "двигатель", "is_a", 0.85, "электродвигатель является разновидностью двигателя, преобразующей энергию аккумулятора в тягу"),
    _seed_edge("воздушный винт", "двигатель", "connected_to", 0.85, "воздушный винт соединён с двигателем и преобразует его мощность в тягу"),
    _seed_edge("воздушный винт", "турбовинтовой двигатель", "connected_to", 0.8, "воздушный винт приводится во вращение турбовинтовым двигателем"),
    _seed_edge("крыло", "подъёмная сила", "causes", 0.95, "крыло создаёт подъёмную силу при обтекании воздухом для полёта"),
    _seed_edge("несущий винт", "подъёмная сила", "causes", 0.9, "несущий винт создаёт подъёмную силу для вертикального взлёта и полёта"),
    _seed_edge("закрылок", "подъёмная сила", "causes", 0.8, "закрылок увеличивает подъёмную силу крыла на взлёте и посадке"),
    _seed_edge("воздушный винт", "тяга", "causes", 0.9, "воздушный винт создаёт тягу для движения самолёта вперёд"),
    _seed_edge("несущий винт", "тяга", "causes", 0.85, "несущий винт создаёт тягу для поступательного движения вертолёта"),
    _seed_edge("двигатель", "тяга", "causes", 0.9, "двигатель создаёт тягу для движения и полёта летательного аппарата"),
    _seed_edge("турбореактивный двигатель", "тяга", "causes", 0.9, "турбореактивный двигатель создаёт реактивную тягу для полёта"),
    _seed_edge("электродвигатель", "тяга", "causes", 0.85, "электродвигатель создаёт механическую тягу для полёта"),
    _seed_edge("преобразование энергии", "тяга", "causes", 0.8, "преобразование энергии двигателем создаёт тягу для движения аппарата"),
    _seed_edge("подъёмная сила", "перемещение человека по воздуху", "used_for", 0.9, "подъёмная сила удерживает летательный аппарат в воздухе для перемещения человека"),
    _seed_edge("тяга", "перемещение человека по воздуху", "used_for", 0.9, "тяга обеспечивает движение летательного аппарата при перемещении человека по воздуху"),
    _seed_edge("управление полётом", "перемещение человека по воздуху", "used_for", 0.95, "управление полётом задаёт траекторию управляемого перемещения человека по воздуху"),
    _seed_edge("самолёт", "перемещение человека по воздуху", "used_for", 0.95, "самолёт предназначен для управляемого перемещения человека по воздуху"),
    _seed_edge("вертолёт", "перемещение человека по воздуху", "used_for", 0.95, "вертолёт предназначен для управляемого перемещения человека по воздуху"),
    _seed_edge("летательный аппарат", "перемещение человека по воздуху", "used_for", 0.95, "летательный аппарат является устройством для управляемого перемещения человека по воздуху"),
    _seed_edge("система управления", "управление полётом", "used_for", 0.9, "система управления используется для управления полётом и траекторией аппарата"),
    _seed_edge("система управления полётом", "управление полётом", "used_for", 0.95, "система управления полётом используется для управления траекторией и ориентацией"),
    _seed_edge("автопилот", "управление полётом", "used_for", 0.9, "автопилот используется для автоматического управления полётом"),
    _seed_edge("автопилот", "управление полётом", "capable_of", 0.85, "автопилот способен выполнять автоматическое управление полётом"),
    _seed_edge("гироскоп", "управление полётом", "used_for", 0.8, "гироскоп используется для стабилизации и управления полётом"),
    _seed_edge("сервопривод", "управление полётом", "used_for", 0.85, "сервопривод используется для отклонения рулей при управлении полётом"),
    _seed_edge("руль высоты", "управление полётом", "used_for", 0.9, "руль высоты используется для управления тангажом и полётом"),
    _seed_edge("руль направления", "управление полётом", "used_for", 0.9, "руль направления используется для управления направлением полёта"),
    _seed_edge("элерон", "управление полётом", "used_for", 0.9, "элерон используется для управления креном и полётом"),
    _seed_edge("закрылок", "управление полётом", "used_for", 0.75, "закрылок используется для изменения подъёмной силы при управлении полётом"),
    _seed_edge("кабина пилота", "управление полётом", "used_for", 0.8, "кабина пилота используется для ручного управления полётом"),
    _seed_edge("сервопривод", "элерон", "connected_to", 0.8, "сервопривод соединён с элероном и отклоняет его"),
    _seed_edge("сервопривод", "руль высоты", "connected_to", 0.8, "сервопривод соединён с рулём высоты"),
    _seed_edge("сервопривод", "руль направления", "connected_to", 0.8, "сервопривод соединён с рулём направления"),
    _seed_edge("автопилот", "сервопривод", "connected_to", 0.85, "автопилот соединён с сервоприводом и управляет рулями"),
    _seed_edge("гироскоп", "автопилот", "connected_to", 0.8, "гироскоп соединён с автопилотом и передаёт данные ориентации"),
    _seed_edge("акселерометр", "гироскоп", "connected_to", 0.75, "акселерометр соединён с гироскопом в системе ориентации"),
    _seed_edge("кабина пилота", "система управления", "connected_to", 0.8, "кабина пилота соединена с системой управления"),
    _seed_edge("аккумулятор", "электродвигатель", "connected_to", 0.85, "аккумулятор соединён с электродвигателем и питает его энергией"),
    _seed_edge("генератор", "электродвигатель", "connected_to", 0.75, "генератор соединён с электродвигателем через систему электроснабжения"),
    _seed_edge("топливный бак", "двигатель", "connected_to", 0.85, "топливный бак соединён с двигателем и подаёт топливо"),
    _seed_edge("топливный бак", "авиационное топливо", "stores", 0.85, "топливный бак хранит авиационное топливо"),
    _seed_edge("двигатель", "авиационное топливо", "uses", 0.85, "двигатель использует авиационное топливо для создания тяги"),
    _seed_edge("турбореактивный двигатель", "авиационное топливо", "uses", 0.8, "турбореактивный двигатель использует авиационное топливо"),
    _seed_edge("турбовинтовой двигатель", "авиационное топливо", "uses", 0.8, "турбовинтовой двигатель использует авиационное топливо"),
    _seed_edge("двигатель", "преобразование энергии", "capable_of", 0.85, "двигатель способен выполнять преобразование энергии топлива в тягу"),
    _seed_edge("электродвигатель", "преобразование энергии", "capable_of", 0.85, "электродвигатель способен выполнять преобразование энергии аккумулятора в работу"),
    _seed_edge("генератор", "преобразование энергии", "capable_of", 0.8, "генератор способен выполнять преобразование механической энергии в электрическую"),
    _seed_edge("система управления полётом", "система электроснабжения", "depends_on", 0.85, "система управления полётом зависит от системы электроснабжения"),
    _seed_edge("сервопривод", "система электроснабжения", "depends_on", 0.8, "сервопривод зависит от системы электроснабжения"),
    _seed_edge("электродвигатель", "аккумулятор", "depends_on", 0.85, "электродвигатель зависит от аккумулятора"),
    _seed_edge("автопилот", "навигационная система", "depends_on", 0.8, "автопилот зависит от навигационной системы"),
    _seed_edge("шасси", "самолёт", "supports", 0.8, "шасси поддерживает самолёт на земле при взлёте и посадке"),
    _seed_edge("алюминиевый сплав", "фюзеляж", "used_in", 0.8, "алюминиевый сплав используется в конструкции фюзеляжа"),
    _seed_edge("углепластик", "крыло", "used_in", 0.85, "углепластик используется в конструкции крыла"),
    _seed_edge("титановый сплав", "шасси", "used_in", 0.8, "титановый сплав используется в конструкции шасси"),
    _seed_edge("композитный материал", "фюзеляж", "used_in", 0.75, "композитный материал используется в конструкции фюзеляжа"),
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
