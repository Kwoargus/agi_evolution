# agi_evolution/domain/entities/knowledge_graph.py
"""
[ru] Граф знаний: узлы, связи и детерминированные эмбеддинги.

Модель переносит и развивает легаси-структуры ``KnowledgeNode``,
``KnowledgeEdge`` и ``GlobalKnowledgeGraph``:
  * узлы и связи — программные объекты с get/set и сериализацией;
  * эмбеддинги детерминированные (stdlib, без numpy/sentence-transformers),
    поэтому граф можно строить, хранить и искать в БД без тяжёлых моделей;
  * поддерживаются косинусный поиск узлов/связей, обход соседей и слияние.

Модуль чистый: только стандартная библиотека.
[en] Knowledge graph: nodes, edges and deterministic embeddings.

Pure domain model: standard library only, no numpy/torch/DB imports.
"""

from __future__ import annotations

import hashlib
import math
import re
from collections import defaultdict
from enum import Enum
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple, Union

EMBEDDING_DIM = 96
"""[ru] Размерность детерминированного эмбеддинга текста."""
"""en] Dimension of the deterministic text embedding."""

_TOKEN_RE = re.compile(r"[0-9a-zA-Zа-яА-ЯёЁ]+", re.UNICODE)

# [ru] Служебные слова не несут смысла и только сближают разные запросы.
# [en] Function words carry no meaning and only blur different queries.
_STOPWORDS = {
    "без", "более", "был", "была", "были", "было", "быть", "вам", "вас",
    "ведь", "все", "всех", "всё", "где", "для", "его", "ее", "её", "ему",
    "если", "есть", "еще", "ещё", "или", "ими", "имя", "как", "какая",
    "какие", "какой", "когда", "кого", "кому", "кто", "куда", "между",
    "меня", "мне", "мной", "может", "мои", "мой", "моя", "над", "нам",
    "нас", "наш", "наша", "наши", "него", "нее", "неё", "ней", "нет",
    "ним", "них", "она", "они", "оно", "при", "про", "сам", "сама",
    "сами", "свои", "свой", "своя", "себя", "сей", "сих", "так", "там",
    "тем", "тема", "тех", "тот", "тут", "уже", "чем", "через", "что",
    "чтоб", "чтобы", "эта", "эти", "этим", "этих", "это", "этого",
    "этой", "этом", "этот", "эту", "the", "and", "for", "from", "into",
    "that", "this", "with", "are", "was", "were", "has", "have", "its",
}

_NODE_FIELDS = (
    "id",
    "name",
    "node_type",
    "description",
    "properties",
    "embedding",
    "parameters",
    "metadata",
)
_EDGE_FIELDS = (
    "id",
    "source_id",
    "target_id",
    "edge_type",
    "weight",
    "description",
    "embedding",
    "metadata",
)


def normalize_text(text: Any) -> str:
    """[ru] Нормализованная строка для сравнения имён/описаний."""
    """[en] Normalized string for name/description comparison."""
    return " ".join(str(text or "").replace("ё", "е").replace("Ё", "Е").lower().split())


def stable_id(prefix: str, *parts: Any) -> str:
    """[ru] Детерминированный идентификатор из префикса и частей."""
    """[en] Deterministic identifier from a prefix and parts."""
    payload = ":".join(str(part) for part in parts)
    digest = hashlib.sha1(payload.encode("utf-8")).hexdigest()[:16]
    return f"{prefix}-{digest}"


def embed_text(text: Any, dim: int = EMBEDDING_DIM) -> List[float]:
    """
    [ru] Детерминированный эмбеддинг текста: слова, символьные триграммы и
    префиксы слов хэшируются со знаком в вектор фиксированной размерности,
    затем выполняется L2-нормирование.
    [en] Deterministic text embedding: words, character trigrams and word
    prefixes are signed-hashed into a fixed-size vector and L2-normalized.
    """
    size = max(1, int(dim))
    vector = [0.0] * size
    raw = str(text or "").lower().replace("ё", "е")
    tokens = [
        token
        for token in _TOKEN_RE.findall(raw)
        if token not in _STOPWORDS and (len(token) >= 3 or token.isdigit())
    ]

    def add(feature: str, weight: float) -> None:
        digest = hashlib.sha256(feature.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % size
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vector[index] += sign * weight

    for token in tokens:
        add(f"w:{token}", 1.0)
        if len(token) >= 3:
            padded = f"^{token}$"
            for offset in range(len(padded) - 2):
                add(f"c:{padded[offset:offset + 3]}", 0.25)
        if len(token) >= 5:
            add(f"p:{token[:5]}", 0.5)
        elif len(token) >= 4:
            add(f"p:{token[:4]}", 0.35)

    norm = math.sqrt(sum(value * value for value in vector))
    if norm > 0.0:
        vector = [value / norm for value in vector]
    return vector


def cosine_similarity(first: Sequence[float], second: Sequence[float]) -> float:
    """[ru] Косинусное сходство двух векторов."""
    """[en] Cosine similarity of two vectors."""
    if not first or not second or len(first) != len(second):
        return 0.0
    dot = sum(float(a) * float(b) for a, b in zip(first, second))
    norm_a = math.sqrt(sum(float(a) * float(a) for a in first))
    norm_b = math.sqrt(sum(float(b) * float(b) for b in second))
    if norm_a <= 0.0 or norm_b <= 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def as_embedding(value: Any) -> Optional[List[float]]:
    """[ru] Преобразовать список/кортеж чисел в эмбеддинг."""
    """[en] Convert a numeric sequence into an embedding."""
    if value is None or isinstance(value, (str, bytes, dict)):
        return None
    if isinstance(value, (list, tuple)):
        try:
            return [float(item) for item in value]
        except (TypeError, ValueError):
            return None
    tolist = getattr(value, "tolist", None)
    if callable(tolist):
        return as_embedding(tolist())
    return None


class EdgeType(str, Enum):
    """[ru] Типы связей графа знаний (совместимы с легаси ``EdgeType``)."""
    """[en] Knowledge graph edge types (compatible with legacy ``EdgeType``)."""

    INSTANCE_OF = "instance_of"
    PART_OF = "part_of"
    HAS_PART = "has_part"
    CONTAINS = "contains"
    IS_A = "is_a"
    CAUSES = "causes"
    CAUSED_BY = "caused_by"
    DEPENDS_ON = "depends_on"
    USES = "uses"
    USED_FOR = "used_for"
    USED_IN = "used_in"
    CAPABLE_OF = "capable_of"
    CAN_HAVE = "can_have"
    STORES = "stores"
    CONNECTED_TO = "connected_to"
    SUPPORTS = "supports"
    RELATED_TO = "related_to"
    SIMILAR_TO = "similar_to"
    OPPOSITE_TO = "opposite_to"
    AT_LOCATION = "at_location"
    NEAR_TO = "near_to"

    def __str__(self) -> str:
        return self.value


_EDGE_TYPE_ALIASES: Dict[str, str] = {
    "instance_of": EdgeType.INSTANCE_OF.value,
    "экземпляр": EdgeType.INSTANCE_OF.value,
    "part_of": EdgeType.PART_OF.value,
    "часть": EdgeType.PART_OF.value,
    "частью": EdgeType.PART_OF.value,
    "входит_в": EdgeType.PART_OF.value,
    "has_part": EdgeType.HAS_PART.value,
    "имеет_часть": EdgeType.HAS_PART.value,
    "contains": EdgeType.CONTAINS.value,
    "содержит": EdgeType.CONTAINS.value,
    "includes": EdgeType.HAS_PART.value,
    "включает": EdgeType.HAS_PART.value,
    "is_a": EdgeType.IS_A.value,
    "является": EdgeType.IS_A.value,
    "это": EdgeType.IS_A.value,
    "causes": EdgeType.CAUSES.value,
    "создаёт": EdgeType.CAUSES.value,
    "создает": EdgeType.CAUSES.value,
    "вызывает": EdgeType.CAUSES.value,
    "caused_by": EdgeType.CAUSED_BY.value,
    "depends_on": EdgeType.DEPENDS_ON.value,
    "зависит_от": EdgeType.DEPENDS_ON.value,
    "uses": EdgeType.USES.value,
    "использует": EdgeType.USES.value,
    "used_for": EdgeType.USED_FOR.value,
    "используется_для": EdgeType.USED_FOR.value,
    "used_in": EdgeType.USED_IN.value,
    "используется_в": EdgeType.USED_IN.value,
    "capable_of": EdgeType.CAPABLE_OF.value,
    "can_have": EdgeType.CAN_HAVE.value,
    "stores": EdgeType.STORES.value,
    "connected_to": EdgeType.CONNECTED_TO.value,
    "соединён_с": EdgeType.CONNECTED_TO.value,
    "соединен_с": EdgeType.CONNECTED_TO.value,
    "связан_с": EdgeType.CONNECTED_TO.value,
    "supports": EdgeType.SUPPORTS.value,
    "поддерживает": EdgeType.SUPPORTS.value,
    "related_to": EdgeType.RELATED_TO.value,
    "связан": EdgeType.RELATED_TO.value,
    "similar_to": EdgeType.SIMILAR_TO.value,
    "opposite_to": EdgeType.OPPOSITE_TO.value,
    "at_location": EdgeType.AT_LOCATION.value,
    "near_to": EdgeType.NEAR_TO.value,
}


def normalize_edge_type(value: Any) -> str:
    """[ru] Привести тип связи к каноническому значению (или строке)."""
    """[en] Coerce an edge type to a canonical value (or a sanitized string)."""
    if isinstance(value, EdgeType):
        return value.value
    raw = str(value or EdgeType.RELATED_TO.value).strip().lower()
    raw = re.sub(r"[\s\-]+", "_", raw)
    if raw in _EDGE_TYPE_ALIASES:
        return _EDGE_TYPE_ALIASES[raw]
    try:
        return EdgeType(raw).value
    except ValueError:
        return raw or EdgeType.RELATED_TO.value


def _as_properties(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, dict):
        items = [str(key) for key in value.keys()]
        return list(dict.fromkeys(item for item in items if item))
    if isinstance(value, str):
        parts = re.split(r"[,;|]+", value)
    elif isinstance(value, (list, tuple, set)):
        parts = [str(item) for item in value]
    else:
        parts = [str(value)]
    result: List[str] = []
    for part in parts:
        clean = " ".join(str(part).split()).strip()
        if clean:
            result.append(clean)
    return list(dict.fromkeys(result))


class KnowledgeNode:
    """
    [ru] Узел графа знаний — модель/понятие/объект/процесс.
    [en] Knowledge graph node — a model/concept/object/process.
    """

    def __init__(
        self,
        id: Optional[str] = None,
        name: str = "",
        node_type: str = "concept",
        properties: Optional[Iterable[str]] = None,
        description: str = "",
        embedding: Optional[Sequence[float]] = None,
        parameters: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.name = " ".join(str(name or "").split())
        self.node_type = normalize_text(node_type) or "concept"
        self.properties: List[str] = _as_properties(properties)
        self.description = str(description or "").strip()
        self.id = str(
            id
            or stable_id("node", self.node_type, normalize_text(self.name))
        )
        self.parameters: Dict[str, Any] = dict(parameters or {})
        self.metadata: Dict[str, Any] = dict(metadata or {})
        parsed = as_embedding(embedding)
        if parsed is not None and parsed:
            self.embedding = parsed
        else:
            self.refresh_embedding()

    @property
    def node_id(self) -> str:
        return self.id

    @property
    def label(self) -> str:
        return self.name

    def embedding_text(self) -> str:
        parts = [self.name, self.description, self.node_type]
        parts.extend(self.properties)
        return " ".join(part for part in parts if part)

    def refresh_embedding(self, dim: int = EMBEDDING_DIM) -> None:
        self.embedding = embed_text(self.embedding_text(), dim)

    def has_property(self, property_name: str) -> bool:
        target = normalize_text(property_name)
        return any(normalize_text(prop) == target for prop in self.properties)

    def add_property(self, property_name: str) -> "KnowledgeNode":
        clean = " ".join(str(property_name or "").split())
        if clean and not self.has_property(clean):
            self.properties.append(clean)
            self.refresh_embedding()
        return self

    def get(self, key: str, default: Any = None) -> Any:
        if key in _NODE_FIELDS:
            return getattr(self, key, default)
        if key == "node_id":
            return self.id
        return self.parameters.get(key, self.metadata.get(key, default))

    def set(self, key: str, value: Any) -> "KnowledgeNode":
        if key in ("id", "node_id"):
            self.id = str(value)
        elif key in ("name", "node_type", "description"):
            setattr(self, key, value)
            if key == "node_type":
                self.node_type = normalize_text(value) or "concept"
            elif key == "name":
                self.name = " ".join(str(value or "").split())
            else:
                self.description = str(value or "").strip()
            self.refresh_embedding()
        elif key == "embedding":
            parsed = as_embedding(value)
            if parsed is not None:
                self.embedding = parsed
        elif key == "properties":
            self.properties = _as_properties(value)
            self.refresh_embedding()
        elif key == "parameters":
            self.parameters = dict(value or {})
        elif key == "metadata":
            self.metadata = dict(value or {})
        else:
            self.metadata[str(key)] = value
        return self

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "node_type": self.node_type,
            "properties": list(self.properties),
            "description": self.description,
            "embedding": list(self.embedding),
            "parameters": dict(self.parameters),
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "KnowledgeNode":
        return cls(
            id=data.get("id") or data.get("node_id"),
            name=data.get("name", ""),
            node_type=data.get("node_type", "concept"),
            properties=data.get("properties") or [],
            description=data.get("description", ""),
            embedding=data.get("embedding"),
            parameters=data.get("parameters") or {},
            metadata=data.get("metadata") or {},
        )

    def __repr__(self) -> str:
        return f"KnowledgeNode(id={self.id!r}, name={self.name!r}, type={self.node_type!r})"


class KnowledgeEdge:
    """
    [ru] Связь графа знаний между двумя узлами.
    [en] Knowledge graph edge between two nodes.
    """

    def __init__(
        self,
        id: Optional[str] = None,
        source_id: str = "",
        target_id: str = "",
        edge_type: Union[EdgeType, str] = EdgeType.RELATED_TO,
        weight: float = 0.5,
        description: str = "",
        embedding: Optional[Sequence[float]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.source_id = str(source_id or "")
        self.target_id = str(target_id or "")
        self.edge_type = normalize_edge_type(edge_type)
        try:
            self.weight = float(weight)
        except (TypeError, ValueError):
            self.weight = 0.5
        self.description = str(description or "").strip()
        self.id = str(
            id
            or stable_id(
                "edge",
                self.edge_type,
                self.source_id,
                self.target_id,
            )
        )
        self.metadata: Dict[str, Any] = dict(metadata or {})
        parsed = as_embedding(embedding)
        if parsed is not None and parsed:
            self.embedding = parsed
        else:
            self.refresh_embedding()

    def embedding_text(self) -> str:
        edge_label = str(self.edge_type).replace("_", " ")
        parts = [edge_label, self.description]
        for key, value in self.metadata.items():
            if isinstance(value, (str, int, float)) and not isinstance(value, bool):
                parts.append(f"{key} {value}")
        return " ".join(part for part in parts if part)

    def refresh_embedding(self, dim: int = EMBEDDING_DIM) -> None:
        self.embedding = embed_text(self.embedding_text(), dim)

    def get(self, key: str, default: Any = None) -> Any:
        if key in _EDGE_FIELDS:
            return getattr(self, key, default)
        if key == "edge_id":
            return self.id
        return self.metadata.get(key, default)

    def set(self, key: str, value: Any) -> "KnowledgeEdge":
        if key in ("id", "edge_id"):
            self.id = str(value)
        elif key in ("source_id", "target_id"):
            setattr(self, key, str(value))
        elif key == "edge_type":
            self.edge_type = normalize_edge_type(value)
            self.refresh_embedding()
        elif key == "weight":
            try:
                self.weight = float(value)
            except (TypeError, ValueError):
                self.weight = 0.5
        elif key == "description":
            self.description = str(value or "").strip()
            self.refresh_embedding()
        elif key == "embedding":
            parsed = as_embedding(value)
            if parsed is not None:
                self.embedding = parsed
        elif key == "metadata":
            self.metadata = dict(value or {})
            self.refresh_embedding()
        else:
            self.metadata[str(key)] = value
        return self

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source_id": self.source_id,
            "target_id": self.target_id,
            "edge_type": self.edge_type,
            "weight": self.weight,
            "description": self.description,
            "embedding": list(self.embedding),
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "KnowledgeEdge":
        return cls(
            id=data.get("id") or data.get("edge_id"),
            source_id=data.get("source_id", ""),
            target_id=data.get("target_id", ""),
            edge_type=data.get("edge_type") or data.get("type") or EdgeType.RELATED_TO.value,
            weight=data.get("weight", 0.5),
            description=data.get("description", ""),
            embedding=data.get("embedding"),
            metadata=data.get("metadata") or {},
        )

    def __repr__(self) -> str:
        return (
            f"KnowledgeEdge(id={self.id!r}, {self.source_id!r} "
            f"-{self.edge_type}-> {self.target_id!r})"
        )


class KnowledgeGraph:
    """
    [ru] Граф знаний с индексами по имени и смежности и косинусным поиском.
    [en] Knowledge graph with name/adjacency indexes and cosine search.
    """

    def __init__(
        self,
        nodes: Optional[Iterable[KnowledgeNode]] = None,
        edges: Optional[Iterable[KnowledgeEdge]] = None,
    ) -> None:
        self.nodes: Dict[str, KnowledgeNode] = {}
        self.edges: Dict[str, KnowledgeEdge] = {}
        self._name_index: Dict[str, str] = {}
        self._edge_index: Dict[str, List[str]] = defaultdict(list)
        for node in nodes or []:
            self.add_node(node)
        for edge in edges or []:
            if edge is not None:
                self.add_edge(edge, allow_missing=False)

    # ------------------------------------------------------------------ nodes
    def _index_node(self, node: KnowledgeNode) -> None:
        self.nodes[node.id] = node
        if node.name:
            self._name_index[normalize_text(node.name)] = node.id

    def add_node(self, node: KnowledgeNode) -> KnowledgeNode:
        if not isinstance(node, KnowledgeNode):
            raise TypeError("add_node expects KnowledgeNode")
        existing = self.nodes.get(node.id)
        if existing is None and node.name:
            existing = self.get_node(node.name)
        if existing is not None:
            merged = self._merge_node(existing, node)
            self._index_node(merged)
            return merged
        self._index_node(node)
        return node

    @staticmethod
    def _merge_node(existing: KnowledgeNode, incoming: KnowledgeNode) -> KnowledgeNode:
        if len(incoming.description) > len(existing.description or ""):
            existing.description = incoming.description
        for prop in incoming.properties:
            if not existing.has_property(prop):
                existing.properties.append(prop)
        for key, value in incoming.parameters.items():
            existing.parameters.setdefault(key, value)
        for key, value in incoming.metadata.items():
            existing.metadata.setdefault(key, value)
        if incoming.node_type and existing.node_type == "concept":
            existing.node_type = incoming.node_type
        existing.refresh_embedding()
        return existing

    def ensure_node(
        self,
        name: str,
        node_type: str = "concept",
        description: str = "",
        properties: Optional[Iterable[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **extra_metadata: Any,
    ) -> KnowledgeNode:
        clean = " ".join(str(name or "").split())
        merged_metadata = dict(metadata or {})
        merged_metadata.update(extra_metadata)
        existing = self.get_node(clean)
        if existing is not None:
            incoming = KnowledgeNode(
                name=clean,
                node_type=node_type,
                description=description,
                properties=properties,
                metadata=merged_metadata,
            )
            merged = self._merge_node(existing, incoming)
            self._index_node(merged)
            return merged
        node = KnowledgeNode(
            name=clean,
            node_type=node_type,
            description=description,
            properties=properties,
            metadata=merged_metadata,
        )
        return self.add_node(node)

    def get_node(self, id_or_name: str) -> Optional[KnowledgeNode]:
        key = str(id_or_name or "")
        if key in self.nodes:
            return self.nodes[key]
        node_id = self._name_index.get(normalize_text(key))
        if node_id:
            return self.nodes.get(node_id)
        return None

    def find_by_name(self, name: str) -> Optional[KnowledgeNode]:
        return self.get_node(name)

    def find_by_type(self, node_type: str) -> List[KnowledgeNode]:
        target = normalize_text(node_type)
        return [
            node
            for node in self.nodes.values()
            if normalize_text(node.node_type) == target
        ]

    def find_by_properties(self, properties: Iterable[str]) -> List[KnowledgeNode]:
        required = [normalize_text(prop) for prop in properties if str(prop or "").strip()]
        if not required:
            return list(self.nodes.values())
        return [
            node
            for node in self.nodes.values()
            if all(node.has_property(prop) for prop in required)
        ]

    # ------------------------------------------------------------------ edges
    def _link_edge(self, edge: KnowledgeEdge) -> None:
        self.edges[edge.id] = edge
        if edge.id not in self._edge_index[edge.source_id]:
            self._edge_index[edge.source_id].append(edge.id)
        if edge.id not in self._edge_index[edge.target_id]:
            self._edge_index[edge.target_id].append(edge.id)

    def add_edge(
        self,
        edge: KnowledgeEdge,
        *,
        allow_missing: bool = False,
    ) -> KnowledgeEdge:
        if not isinstance(edge, KnowledgeEdge):
            raise TypeError("add_edge expects KnowledgeEdge")
        if edge.source_id not in self.nodes or edge.target_id not in self.nodes:
            if not allow_missing:
                missing = [
                    node_id
                    for node_id in (edge.source_id, edge.target_id)
                    if node_id not in self.nodes
                ]
                raise ValueError(f"edge references missing nodes: {missing}")
            return edge
        if not edge.description:
            source = self.nodes.get(edge.source_id)
            target = self.nodes.get(edge.target_id)
            source_name = source.name if source else edge.source_id
            target_name = target.name if target else edge.target_id
            edge.description = (
                f"{source_name} {str(edge.edge_type).replace('_', ' ')} {target_name}"
            )
            edge.refresh_embedding()
        if edge.id in self.edges:
            self._link_edge(edge)
            return edge
        # [ru] Дубликат той же направленной связи того же типа обновляем.
        # [en] A duplicate directed edge of the same type is merged.
        for existing in self.edges.values():
            if (
                existing.source_id == edge.source_id
                and existing.target_id == edge.target_id
                and existing.edge_type == edge.edge_type
            ):
                if len(edge.description) > len(existing.description or ""):
                    existing.description = edge.description
                existing.weight = max(float(existing.weight), float(edge.weight))
                for key, value in edge.metadata.items():
                    existing.metadata.setdefault(key, value)
                existing.refresh_embedding()
                return existing
        self._link_edge(edge)
        return edge

    def connect(
        self,
        source: Union[str, KnowledgeNode],
        target: Union[str, KnowledgeNode],
        edge_type: Union[EdgeType, str] = EdgeType.RELATED_TO,
        *,
        description: str = "",
        weight: float = 0.5,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> KnowledgeEdge:
        source_node = source if isinstance(source, KnowledgeNode) else self.get_node(source)
        target_node = target if isinstance(target, KnowledgeNode) else self.get_node(target)
        if source_node is None or target_node is None:
            raise ValueError(
                f"cannot connect missing nodes: {source!r} -> {target!r}"
            )
        edge = KnowledgeEdge(
            source_id=source_node.id,
            target_id=target_node.id,
            edge_type=edge_type,
            weight=weight,
            description=description,
            metadata=metadata,
        )
        return self.add_edge(edge)

    def get_edge(self, edge_id: str) -> Optional[KnowledgeEdge]:
        return self.edges.get(str(edge_id))

    def get_edges_between(
        self,
        first: Union[str, KnowledgeNode],
        second: Union[str, KnowledgeNode],
    ) -> List[KnowledgeEdge]:
        first_id = first.id if isinstance(first, KnowledgeNode) else self._resolve_id(first)
        second_id = second.id if isinstance(second, KnowledgeNode) else self._resolve_id(second)
        if not first_id or not second_id:
            return []
        return [
            edge
            for edge in self.edges.values()
            if (
                edge.source_id == first_id
                and edge.target_id == second_id
            )
            or (
                edge.source_id == second_id
                and edge.target_id == first_id
            )
        ]

    def get_edge_between(
        self,
        first: Union[str, KnowledgeNode],
        second: Union[str, KnowledgeNode],
        edge_type: Optional[str] = None,
    ) -> Optional[KnowledgeEdge]:
        edges = self.get_edges_between(first, second)
        if edge_type is not None:
            normalized = normalize_edge_type(edge_type)
            edges = [edge for edge in edges if edge.edge_type == normalized]
        return edges[0] if edges else None

    def incident_edges(self, node: Union[str, KnowledgeNode]) -> List[KnowledgeEdge]:
        node_id = node.id if isinstance(node, KnowledgeNode) else self._resolve_id(node)
        if not node_id:
            return []
        result: List[KnowledgeEdge] = []
        for edge_id in self._edge_index.get(node_id, []):
            edge = self.edges.get(edge_id)
            if edge is not None:
                result.append(edge)
        return result

    def neighbors(
        self,
        node: Union[str, KnowledgeNode],
        edge_type: Optional[str] = None,
        *,
        min_weight: Optional[float] = None,
    ) -> List[KnowledgeNode]:
        node_id = node.id if isinstance(node, KnowledgeNode) else self._resolve_id(node)
        if not node_id:
            return []
        normalized_type = normalize_edge_type(edge_type) if edge_type is not None else None
        seen: Set[str] = set()
        result: List[KnowledgeNode] = []
        for edge in self.incident_edges(node_id):
            if normalized_type is not None and edge.edge_type != normalized_type:
                continue
            if min_weight is not None and float(edge.weight) < float(min_weight):
                continue
            neighbor_id = (
                edge.target_id if edge.source_id == node_id else edge.source_id
            )
            if neighbor_id == node_id or neighbor_id in seen:
                continue
            neighbor = self.nodes.get(neighbor_id)
            if neighbor is not None:
                seen.add(neighbor_id)
                result.append(neighbor)
        return result

    def get_neighbors(self, node_id: str) -> Set[str]:
        """[ru] ID соседей узла (совместимость с легаси-интерфейсом)."""
        """[en] Neighbor IDs (legacy interface compatibility)."""
        return {neighbor.id for neighbor in self.neighbors(node_id)}

    def get_degree(self, node: Union[str, KnowledgeNode]) -> int:
        node_id = node.id if isinstance(node, KnowledgeNode) else self._resolve_id(node)
        if not node_id:
            return 0
        neighbors = {
            edge.target_id if edge.source_id == node_id else edge.source_id
            for edge in self.incident_edges(node_id)
        }
        neighbors.discard(node_id)
        return len(neighbors)

    # ----------------------------------------------------------------- search
    @staticmethod
    def _vector(value: Union[str, Sequence[float]]) -> List[float]:
        if isinstance(value, str):
            return embed_text(value)
        return [float(item) for item in value]

    @staticmethod
    def _excluded(name: str, excluded_patterns: Optional[Iterable[str]]) -> bool:
        lowered = normalize_text(name)
        for pattern in excluded_patterns or []:
            token = normalize_text(pattern)
            if token and token in lowered:
                return True
        return False

    def search_nodes(
        self,
        query: Union[str, Sequence[float]],
        *,
        allowed_types: Optional[Iterable[str]] = None,
        excluded_patterns: Optional[Iterable[str]] = None,
        limit: int = 5,
        min_similarity: float = 0.0,
    ) -> List[Tuple[KnowledgeNode, float]]:
        vector = self._vector(query)
        allowed = {
            normalize_text(item) for item in (allowed_types or []) if str(item).strip()
        }
        scored: List[Tuple[KnowledgeNode, float]] = []
        for node in self.nodes.values():
            if allowed and normalize_text(node.node_type) not in allowed:
                continue
            if self._excluded(node.name, excluded_patterns):
                continue
            similarity = cosine_similarity(vector, node.embedding)
            if similarity > min_similarity:
                scored.append((node, similarity))
        scored.sort(key=lambda item: (-item[1], item[0].id))
        return scored[: max(1, int(limit))]

    def search_edges(
        self,
        query: Union[str, Sequence[float]],
        *,
        edge_types: Optional[Iterable[str]] = None,
        limit: int = 5,
        min_similarity: float = 0.0,
    ) -> List[Tuple[KnowledgeEdge, float]]:
        vector = self._vector(query)
        allowed = (
            {normalize_edge_type(item) for item in edge_types}
            if edge_types
            else set()
        )
        scored: List[Tuple[KnowledgeEdge, float]] = []
        for edge in self.edges.values():
            if allowed and edge.edge_type not in allowed:
                continue
            similarity = cosine_similarity(vector, edge.embedding)
            if similarity > min_similarity:
                scored.append((edge, similarity))
        scored.sort(key=lambda item: (-item[1], item[0].id))
        return scored[: max(1, int(limit))]

    # ------------------------------------------------------------------ utils
    def _resolve_id(self, id_or_name: str) -> Optional[str]:
        key = str(id_or_name or "")
        if key in self.nodes:
            return key
        node = self.get_node(key)
        return node.id if node is not None else None

    def edges_between_nodes(
        self,
        node_ids: Sequence[str],
    ) -> List[KnowledgeEdge]:
        wanted = set(str(node_id) for node_id in node_ids)
        return [
            edge
            for edge in self.edges.values()
            if edge.source_id in wanted and edge.target_id in wanted
        ]

    def merge(self, other: "KnowledgeGraph", *, graph_id: str = "default") -> "KnowledgeGraph":
        """[ru] Влить другой граф: узлы объединяются, связи переносятся."""
        """[en] Merge another graph: nodes merge, edges are carried over."""
        id_map: Dict[str, str] = {}
        for node in other.nodes.values():
            local = self.get_node(node.name) if node.name else None
            if local is not None:
                merged = self._merge_node(local, node)
                self._index_node(merged)
                id_map[node.id] = merged.id
            else:
                copy = KnowledgeNode.from_dict(node.to_dict())
                copy.metadata.setdefault("graph_id", graph_id)
                self.add_node(copy)
                id_map[node.id] = copy.id
        for edge in other.edges.values():
            source_id = id_map.get(edge.source_id, edge.source_id)
            target_id = id_map.get(edge.target_id, edge.target_id)
            if source_id in self.nodes and target_id in self.nodes:
                clone = KnowledgeEdge(
                    source_id=source_id,
                    target_id=target_id,
                    edge_type=edge.edge_type,
                    weight=edge.weight,
                    description=edge.description,
                    metadata=dict(edge.metadata),
                )
                self.add_edge(clone)
        return self

    def statistics(self) -> Dict[str, Any]:
        type_counts: Dict[str, int] = defaultdict(int)
        for node in self.nodes.values():
            type_counts[node.node_type] += 1
        edge_counts: Dict[str, int] = defaultdict(int)
        for edge in self.edges.values():
            edge_counts[edge.edge_type] += 1
        return {
            "nodes": len(self.nodes),
            "edges": len(self.edges),
            "node_types": dict(sorted(type_counts.items())),
            "edge_types": dict(sorted(edge_counts.items())),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "nodes": [node.to_dict() for node in self.nodes.values()],
            "edges": [edge.to_dict() for edge in self.edges.values()],
        }

    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> "KnowledgeGraph":
        data = dict(data or {})
        nodes = [
            KnowledgeNode.from_dict(item)
            for item in (data.get("nodes") or [])
            if isinstance(item, dict)
        ]
        edges = [
            KnowledgeEdge.from_dict(item)
            for item in (data.get("edges") or [])
            if isinstance(item, dict)
        ]
        graph = cls(nodes=nodes)
        for edge in edges:
            if edge.source_id in graph.nodes and edge.target_id in graph.nodes:
                graph.add_edge(edge)
        return graph

    def __len__(self) -> int:
        return len(self.nodes)

    def __repr__(self) -> str:
        return f"KnowledgeGraph(nodes={len(self.nodes)}, edges={len(self.edges)})"


__all__ = [
    "EMBEDDING_DIM",
    "EdgeType",
    "KnowledgeEdge",
    "KnowledgeGraph",
    "KnowledgeNode",
    "as_embedding",
    "cosine_similarity",
    "embed_text",
    "normalize_edge_type",
    "normalize_text",
    "stable_id",
]
