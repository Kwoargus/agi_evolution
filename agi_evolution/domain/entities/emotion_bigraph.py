# agi_evolution/domain/entities/emotion_bigraph.py
"""
[ru] Двудольный граф «события -> эмоциональные реакции» (ЭР).

Граф состоит из:
  * графа событий: узлы-события и причинные связи событие -> событие;
  * графа эмоций: узлы-эмоции и связи эмоция -> эмоция (одна ЭР порождает другую);
  * двунаправленных перекрёстных связей: событие -> эмоция (событие порождает ЭР)
    и эмоция -> событие-действие (ЭР ведёт к действию).

Узлы и связи — программные объекты с полями/свойствами и методами get/set,
векторизованы (детерминированные эмбеддинги) и поддерживают поиск по косинусу.
Модуль чистый: только стандартная библиотека.
[en] Bipartite "events -> emotional reactions (ER)" graph with an event graph,
an emotion graph, bidirectional cross-links, programmable node/link objects
with get/set, deterministic text embeddings and cosine search. Pure stdlib.
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple, Union

EMBEDDING_DIM = 48
"""[ru] Размерность детерминированного эмбеддинга текста."""
"""en] Dimension of the deterministic text embedding."""

_TOKEN_RE = re.compile(r"[0-9a-zA-Zа-яА-ЯёЁ]+", re.UNICODE)

_NODE_FIELDS = ("node_id", "graph", "name", "description", "embedding", "properties")
_LINK_FIELDS = (
    "link_id",
    "link_type",
    "source_id",
    "target_id",
    "description",
    "embedding",
    "properties",
)


def _normalize_text(text: Any) -> str:
    return str(text or "").strip().lower()


def embed_text(text: Any, dim: int = EMBEDDING_DIM) -> List[float]:
    """
    [ru] Детерминированный эмбеддинг текста: слова и символьные триграммы
    хэшируются со знаком в вектор фиксированной размерности, затем L2-норма.
    [en] Deterministic text embedding: words and character trigrams are signed-
    hashed into a fixed-size vector and L2-normalized.
    """
    size = max(1, int(dim))
    vector = [0.0] * size
    raw = str(text or "").lower()
    # [ru] Односложные предлоги и союзы («в», «с», «на») не несут смысла и
    #      только сближают разные ситуации; в эмбеддинг идут слова от трёх букв.
    # [en] One/two-letter prepositions carry no meaning and only blur distinct
    #      situations; the embedding uses tokens of three or more characters.
    tokens = [
        token
        for token in _TOKEN_RE.findall(raw)
        if len(token) >= 3 or token.isdigit()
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
        # [ru] Грубая основа для русских словоформ: первые 5 символов.
        # [en] Rough stem for Russian word forms: the first 5 characters.
        if len(token) >= 4:
            add(f"p:{token[:5]}", 0.55)

    norm = math.sqrt(sum(value * value for value in vector))
    if norm > 0.0:
        vector = [value / norm for value in vector]
    return vector


def embed_pair(
    situation: Any,
    current_state: Any = "",
    dim: int = EMBEDDING_DIM,
) -> List[float]:
    """[ru] Вектор входа предиктора: эмбеддинг ситуации + эмбеддинг состояния."""
    """[en] Predictor input vector: situation embedding + state embedding."""
    return embed_text(situation, dim) + embed_text(current_state, dim)


def cosine_similarity(first: Sequence[float], second: Sequence[float]) -> float:
    """[ru] Косинусное расстояние между двумя векторами."""
    """[en] Cosine similarity between two vectors."""
    if not first or not second or len(first) != len(second):
        return 0.0
    dot = sum(float(a) * float(b) for a, b in zip(first, second))
    norm_a = math.sqrt(sum(float(a) * float(a) for a in first))
    norm_b = math.sqrt(sum(float(b) * float(b) for b in second))
    if norm_a <= 0.0 or norm_b <= 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _stable_id(prefix: str, *parts: Any) -> str:
    payload = ":".join(str(part) for part in parts)
    digest = hashlib.sha1(payload.encode("utf-8")).hexdigest()[:12]
    return f"{prefix}-{digest}"


def _as_embedding(value: Any, dim: int = EMBEDDING_DIM) -> Optional[List[float]]:
    if value is None or isinstance(value, str):
        return None
    if isinstance(value, (list, tuple)):
        try:
            return [float(item) for item in value]
        except (TypeError, ValueError):
            return None
    return None


class GraphNode:
    """[ru] Узел графа (событие или эмоция) с полями и get/set."""
    """[en] Graph node (event or emotion) with fields and get/set."""

    graph: str = "event"

    def __init__(
        self,
        name: str,
        description: str = "",
        *,
        graph: Optional[str] = None,
        node_id: Optional[str] = None,
        embedding: Optional[Sequence[float]] = None,
        properties: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.graph = str(graph or self.graph or "event")
        self.name = str(name or "").strip()
        self.description = str(description or self.name)
        self.node_id = str(
            node_id or _stable_id(self.graph[:3] if self.graph != "event" else "evt", self.graph, _normalize_text(self.name))
        )
        self.properties: Dict[str, Any] = dict(properties or {})
        parsed = _as_embedding(embedding)
        if parsed is not None:
            self.embedding = parsed
        else:
            self.embedding = embed_text(f"{self.name} {self.description} {self._properties_text()}")

    def _properties_text(self) -> str:
        parts: List[str] = []
        for key, value in self.properties.items():
            if isinstance(value, (str, int, float)) and not isinstance(value, bool):
                parts.append(f"{key} {value}")
        return " ".join(parts)

    def refresh_embedding(self, dim: int = EMBEDDING_DIM) -> None:
        self.embedding = embed_text(
            f"{self.name} {self.description} {self._properties_text()}", dim
        )

    def get(self, key: str, default: Any = None) -> Any:
        if key in _NODE_FIELDS:
            return getattr(self, key, default)
        return self.properties.get(key, default)

    def set(self, key: str, value: Any) -> "GraphNode":
        if key in ("node_id", "graph", "name", "description", "embedding"):
            setattr(self, key, value)
        elif key == "properties":
            self.properties = dict(value or {})
        else:
            self.properties[str(key)] = value
            if key in ("action_kind", "valence", "arousal", "intensity"):
                self.refresh_embedding(len(self.embedding) or EMBEDDING_DIM)
        return self

    @property
    def label(self) -> str:
        return self.name

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "graph": self.graph,
            "name": self.name,
            "description": self.description,
            "embedding": list(self.embedding),
            "properties": dict(self.properties),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GraphNode":
        graph = str(data.get("graph") or "event")
        target = EmotionNode if graph == "emotion" else EventNode
        return target(
            data.get("name", ""),
            data.get("description", ""),
            graph=graph,
            node_id=data.get("node_id"),
            embedding=data.get("embedding"),
            properties=data.get("properties") or {},
        )

    def __repr__(self) -> str:
        return f"{type(self).__name__}(id={self.node_id}, name={self.name!r})"


class EventNode(GraphNode):
    """[ru] Узел графа событий. Событие-действие несёт action_kind."""
    """[en] Event graph node. An action event carries action_kind."""

    graph = "event"

    @property
    def is_action(self) -> bool:
        return bool(self.properties.get("is_action") or self.properties.get("action_kind"))

    @property
    def action_kind(self) -> Optional[str]:
        value = self.properties.get("action_kind")
        return str(value) if value else None

    def set(self, key: str, value: Any) -> "EventNode":
        super().set(key, value)
        if key == "action_kind" and value:
            self.properties["is_action"] = True
        return self


class EmotionNode(GraphNode):
    """[ru] Узел графа эмоциональных реакций."""
    """[en] Emotional reaction node."""

    graph = "emotion"

    @property
    def valence(self) -> float:
        try:
            return float(self.properties.get("valence", 0.0))
        except (TypeError, ValueError):
            return 0.0

    @property
    def arousal(self) -> float:
        try:
            return float(self.properties.get("arousal", 0.5))
        except (TypeError, ValueError):
            return 0.5


class GraphLink:
    """[ru] Связь графа с полями, свойствами и get/set."""
    """[en] Graph link with fields, properties and get/set."""

    link_type: str = "causal"

    def __init__(
        self,
        source_id: Union[str, GraphNode],
        target_id: Union[str, GraphNode],
        *,
        description: str = "",
        link_type: Optional[str] = None,
        link_id: Optional[str] = None,
        embedding: Optional[Sequence[float]] = None,
        properties: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.link_type = str(link_type or self.link_type or "causal")
        self.source_id = source_id.node_id if isinstance(source_id, GraphNode) else str(source_id)
        self.target_id = target_id.node_id if isinstance(target_id, GraphNode) else str(target_id)
        self.description = str(
            description
            or f"{self.link_type}: {self.source_id} -> {self.target_id}"
        )
        self.properties: Dict[str, Any] = dict(properties or {})
        self.link_id = str(
            link_id
            or _stable_id(
                "lnk",
                self.link_type,
                self.source_id,
                self.target_id,
                self.properties.get("action_kind", ""),
            )
        )
        parsed = _as_embedding(embedding)
        if parsed is not None:
            self.embedding = parsed
        else:
            self.embedding = embed_text(f"{self.link_type} {self.description}")

    def refresh_embedding(self, dim: int = EMBEDDING_DIM) -> None:
        self.embedding = embed_text(f"{self.link_type} {self.description}", dim)

    def get(self, key: str, default: Any = None) -> Any:
        if key in _LINK_FIELDS:
            return getattr(self, key, default)
        return self.properties.get(key, default)

    def set(self, key: str, value: Any) -> "GraphLink":
        if key in ("link_id", "link_type", "source_id", "target_id", "description", "embedding"):
            setattr(self, key, value)
            if key in ("link_type", "description"):
                self.refresh_embedding(len(self.embedding) or EMBEDDING_DIM)
        elif key == "properties":
            self.properties = dict(value or {})
        else:
            self.properties[str(key)] = value
            if key == "action_kind":
                self.refresh_embedding(len(self.embedding) or EMBEDDING_DIM)
        return self

    @property
    def weight(self) -> float:
        try:
            return float(self.properties.get("weight", 1.0))
        except (TypeError, ValueError):
            return 1.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "link_id": self.link_id,
            "link_type": self.link_type,
            "source_id": self.source_id,
            "target_id": self.target_id,
            "description": self.description,
            "embedding": list(self.embedding),
            "properties": dict(self.properties),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GraphLink":
        link_type = str(data.get("link_type") or "causal")
        target = _LINK_CLASSES.get(link_type, GraphLink)
        return target(
            data.get("source_id", ""),
            data.get("target_id", ""),
            description=data.get("description", ""),
            link_type=link_type,
            link_id=data.get("link_id"),
            embedding=data.get("embedding"),
            properties=data.get("properties") or {},
        )

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(id={self.link_id}, "
            f"{self.source_id} -> {self.target_id})"
        )


class CausalLink(GraphLink):
    """[ru] Причинная связь событие -> событие внутри графа событий."""
    """[en] Causal event -> event link inside the event graph."""

    link_type = "causal"


class EmotionTransitionLink(GraphLink):
    """[ru] Связь эмоция -> эмоция: одна эмоциональная реакция порождает другую."""
    """[en] Emotion -> emotion link: one ER generates another."""

    link_type = "emotion_transition"


class EventEmotionLink(GraphLink):
    """[ru] Связь событие -> эмоция: событие порождает ЭР."""
    """[en] Event -> emotion link: an event generates an ER."""

    link_type = "event_emotion"


class EmotionActionLink(GraphLink):
    """[ru] Связь эмоция -> событие-действие: ЭР ведёт к действию."""
    """[en] Emotion -> action-event link: an ER causes an action."""

    link_type = "emotion_action"

    @property
    def action_kind(self) -> Optional[str]:
        value = self.get("action_kind")
        return str(value) if value else None

    def set(self, key: str, value: Any) -> "EmotionActionLink":
        super().set(key, value)
        return self


_LINK_CLASSES = {
    "causal": CausalLink,
    "emotion_transition": EmotionTransitionLink,
    "event_emotion": EventEmotionLink,
    "emotion_action": EmotionActionLink,
}


class EmotionBigraph:
    """
    [ru] Двудольный граф событий и эмоциональных реакций.
    [en] Bipartite graph of events and emotional reactions.
    """

    def __init__(
        self,
        nodes: Optional[Iterable[GraphNode]] = None,
        links: Optional[Iterable[GraphLink]] = None,
    ) -> None:
        self.nodes: Dict[str, GraphNode] = {}
        self.links: List[GraphLink] = []
        for node in nodes or []:
            self.add_node(node)
        for link in links or []:
            self.links.append(link)

    # ------------------------------------------------------------------ nodes
    def add_node(self, node: GraphNode) -> GraphNode:
        existing = self.nodes.get(node.node_id)
        if existing is not None:
            if node.description and len(str(node.description)) > len(str(existing.description)):
                existing.description = node.description
                existing.refresh_embedding()
            for key, value in node.properties.items():
                existing.properties.setdefault(key, value)
            return existing
        self.nodes[node.node_id] = node
        return node

    def add_event(
        self,
        name: str,
        description: str = "",
        *,
        node_id: Optional[str] = None,
        **properties: Any,
    ) -> EventNode:
        node = EventNode(
            name,
            description or name,
            node_id=node_id,
            properties=dict(properties),
        )
        return self.add_node(node)  # type: ignore[return-value]

    def add_emotion(
        self,
        name: str,
        description: str = "",
        *,
        node_id: Optional[str] = None,
        **properties: Any,
    ) -> EmotionNode:
        node = EmotionNode(
            name,
            description or name,
            node_id=node_id,
            properties=dict(properties),
        )
        return self.add_node(node)  # type: ignore[return-value]

    def add_action_event(
        self,
        name: str,
        action_kind: str,
        description: str = "",
        *,
        node_id: Optional[str] = None,
        **properties: Any,
    ) -> EventNode:
        props = dict(properties)
        props["action_kind"] = str(action_kind)
        props["is_action"] = True
        return self.add_event(
            name,
            description or f"действие: {name}",
            node_id=node_id,
            **props,
        )

    def get_node(self, node_id_or_name: Union[str, GraphNode]) -> Optional[GraphNode]:
        if isinstance(node_id_or_name, GraphNode):
            return self.nodes.get(node_id_or_name.node_id)
        key = str(node_id_or_name)
        if key in self.nodes:
            return self.nodes[key]
        normalized = _normalize_text(key)
        for node in self.nodes.values():
            if _normalize_text(node.name) == normalized:
                return node
        return None

    def events(self) -> List[EventNode]:
        return [node for node in self.nodes.values() if node.graph == "event"]  # type: ignore[misc]

    def emotions(self) -> List[EmotionNode]:
        return [node for node in self.nodes.values() if node.graph == "emotion"]  # type: ignore[misc]

    def event_names(self) -> List[str]:
        return [node.name for node in self.events()]

    def emotion_names(self) -> List[str]:
        return [node.name for node in self.emotions()]

    # ------------------------------------------------------------------ links
    def add_link(self, link: GraphLink) -> GraphLink:
        for existing in self.links:
            if (
                existing.link_type == link.link_type
                and existing.source_id == link.source_id
                and existing.target_id == link.target_id
                and existing.get("action_kind") == link.get("action_kind")
            ):
                for key, value in link.properties.items():
                    existing.properties.setdefault(key, value)
                return existing
        self.links.append(link)
        return link

    def add_causal_link(
        self,
        source: Union[str, GraphNode],
        target: Union[str, GraphNode],
        description: str = "",
        **properties: Any,
    ) -> CausalLink:
        return self.add_link(  # type: ignore[return-value]
            CausalLink(source, target, description=description, properties=properties)
        )

    def add_transition_link(
        self,
        source: Union[str, GraphNode],
        target: Union[str, GraphNode],
        description: str = "",
        **properties: Any,
    ) -> EmotionTransitionLink:
        return self.add_link(  # type: ignore[return-value]
            EmotionTransitionLink(
                source, target, description=description, properties=properties
            )
        )

    def add_event_emotion_link(
        self,
        event: Union[str, GraphNode],
        emotion: Union[str, GraphNode],
        description: str = "",
        **properties: Any,
    ) -> EventEmotionLink:
        return self.add_link(  # type: ignore[return-value]
            EventEmotionLink(event, emotion, description=description, properties=properties)
        )

    def add_emotion_action_link(
        self,
        emotion: Union[str, GraphNode],
        action: Union[str, GraphNode],
        action_kind: str,
        description: str = "",
        **properties: Any,
    ) -> EmotionActionLink:
        props = dict(properties)
        props["action_kind"] = str(action_kind)
        return self.add_link(  # type: ignore[return-value]
            EmotionActionLink(
                emotion, action, description=description, properties=props
            )
        )

    def links_of_type(self, link_type: str) -> List[GraphLink]:
        return [link for link in self.links if link.link_type == link_type]

    def outgoing_links(
        self, node: Union[str, GraphNode], link_type: Optional[str] = None
    ) -> List[GraphLink]:
        node_id = node.node_id if isinstance(node, GraphNode) else str(node)
        if node_id not in self.nodes:
            found = self.get_node(node_id)
            node_id = found.node_id if found else node_id
        return [
            link
            for link in self.links
            if link.source_id == node_id
            and (link_type is None or link.link_type == link_type)
        ]

    def incoming_links(
        self, node: Union[str, GraphNode], link_type: Optional[str] = None
    ) -> List[GraphLink]:
        node_id = node.node_id if isinstance(node, GraphNode) else str(node)
        if node_id not in self.nodes:
            found = self.get_node(node_id)
            node_id = found.node_id if found else node_id
        return [
            link
            for link in self.links
            if link.target_id == node_id
            and (link_type is None or link.link_type == link_type)
        ]

    # ----------------------------------------------------------------- search
    @staticmethod
    def _vector(value: Union[str, Sequence[float]]) -> List[float]:
        if isinstance(value, str):
            return embed_text(value)
        return [float(item) for item in value]

    def search_nodes(
        self,
        query: Union[str, Sequence[float]],
        *,
        graph: Optional[str] = None,
        limit: int = 5,
    ) -> List[Tuple[GraphNode, float]]:
        vector = self._vector(query)
        scored: List[Tuple[GraphNode, float]] = []
        for node in self.nodes.values():
            if graph is not None and node.graph != graph:
                continue
            similarity = cosine_similarity(vector, node.embedding)
            if similarity > 0.0:
                scored.append((node, similarity))
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[: max(1, int(limit))]

    def search_links(
        self,
        query: Union[str, Sequence[float]],
        *,
        link_type: Optional[str] = None,
        limit: int = 5,
    ) -> List[Tuple[GraphLink, float]]:
        vector = self._vector(query)
        scored: List[Tuple[GraphLink, float]] = []
        for link in self.links:
            if link_type is not None and link.link_type != link_type:
                continue
            similarity = cosine_similarity(vector, link.embedding)
            if similarity > 0.0:
                scored.append((link, similarity))
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[: max(1, int(limit))]

    def find_emotion(self, name_or_text: str) -> Optional[EmotionNode]:
        normalized = _normalize_text(name_or_text)
        for node in self.emotions():
            if _normalize_text(node.name) == normalized:
                return node
        matches = self.search_nodes(name_or_text, graph="emotion", limit=1)
        if matches:
            return matches[0][0]  # type: ignore[return-value]
        return None

    def find_event(self, name_or_text: str) -> Optional[EventNode]:
        normalized = _normalize_text(name_or_text)
        for node in self.events():
            if _normalize_text(node.name) == normalized:
                return node
        matches = self.search_nodes(name_or_text, graph="event", limit=1)
        if matches:
            return matches[0][0]  # type: ignore[return-value]
        return None

    # ------------------------------------------------------- cross-link lookup
    def emotions_for_event(
        self, event: Union[str, GraphNode], *, limit: int = 3
    ) -> List[Tuple[EmotionNode, float]]:
        node = event if isinstance(event, GraphNode) else self.get_node(event)
        if node is None:
            node = self.find_event(str(event))
        if node is None:
            return []
        result: List[Tuple[EmotionNode, float]] = []
        for link in self.outgoing_links(node, "event_emotion"):
            target = self.nodes.get(link.target_id)
            if isinstance(target, EmotionNode):
                result.append((target, link.weight))
        if result:
            result.sort(key=lambda item: item[1], reverse=True)
            return result[: max(1, int(limit))]
        # [ru] Fallback: косинусный поиск по узлам эмоций.
        # [en] Fallback: cosine search over emotion nodes.
        return [
            (item[0], item[1])  # type: ignore[misc]
            for item in self.search_nodes(node.embedding, graph="emotion", limit=limit)
        ]

    def action_links_for_emotion(
        self, emotion: Union[str, GraphNode]
    ) -> List[Tuple[EventNode, EmotionActionLink]]:
        node = emotion if isinstance(emotion, GraphNode) else self.get_node(emotion)
        if node is None and isinstance(emotion, str):
            node = self.find_emotion(emotion)
        if node is None:
            return []
        pairs: List[Tuple[EventNode, EmotionActionLink]] = []
        for link in self.outgoing_links(node, "emotion_action"):
            target = self.nodes.get(link.target_id)
            if isinstance(target, EventNode):
                pairs.append((target, link))  # type: ignore[arg-type]
        return pairs

    def actions_for_emotion(self, emotion: Union[str, GraphNode]) -> List[Dict[str, Any]]:
        result: List[Dict[str, Any]] = []
        for action_node, link in self.action_links_for_emotion(emotion):
            action_kind = link.get("action_kind") or action_node.get("action_kind")
            if not action_kind:
                continue
            result.append({
                "action_kind": str(action_kind),
                "action_name": action_node.name,
                "action_id": action_node.node_id,
                "link_id": link.link_id,
                "description": link.description,
                "link": link,
                "target_node": action_node,
            })
        return result

    def emotions_for_action(self, action_kind: str) -> List[EmotionNode]:
        result: List[EmotionNode] = []
        for link in self.links_of_type("emotion_action"):
            if str(link.get("action_kind") or "") != str(action_kind):
                continue
            source = self.nodes.get(link.source_id)
            if isinstance(source, EmotionNode) and source not in result:
                result.append(source)
        return result

    # ---------------------------------------------------------- training data
    @staticmethod
    def _event_text(node: GraphNode) -> str:
        name = str(node.name or "").strip()
        description = str(node.description or "").strip()
        if description and _normalize_text(description) != _normalize_text(name):
            return f"{name} — {description}"
        return name

    def _causal_chain(
        self, event_node: GraphNode, max_depth: int = 2
    ) -> List[GraphNode]:
        """[ru] Цепочка причинных событий (от корня к событию)."""
        """[en] Causal event chain (from root to the event)."""
        chain: List[GraphNode] = []
        seen = {event_node.node_id}
        frontier = [(event_node, 0)]
        while frontier:
            node, depth = frontier.pop()
            if depth >= max_depth:
                continue
            for link in self.incoming_links(node, "causal"):
                parent = self.nodes.get(link.source_id)
                if parent is None or parent.node_id in seen:
                    continue
                seen.add(parent.node_id)
                chain.append(parent)
                frontier.append((parent, depth + 1))
        chain.reverse()
        chain.append(event_node)
        return chain

    def event_emotion_for_node(
        self, event_node: Union[str, GraphNode]
    ) -> Optional[Tuple[EmotionNode, EventEmotionLink]]:
        node = (
            event_node
            if isinstance(event_node, GraphNode)
            else self.get_node(event_node)
        )
        if node is None:
            return None
        for link in self.outgoing_links(node, "event_emotion"):
            target = self.nodes.get(link.target_id)
            if isinstance(target, EmotionNode):
                return target, link  # type: ignore[return-value]
        return None

    def training_samples(self, max_depth: int = 2) -> List[Dict[str, Any]]:
        """
        [ru] Обучающие примеры вида
        ``(описание ситуации + текущее эмоциональное состояние) -> ЭР``.
        Строятся из связей графа событий/эмоций и переходов между эмоциями.
        [en] Training examples ``(situation description + current emotional
        state) -> ER`` built from event/emotion graph links and transitions.
        """
        samples: List[Dict[str, Any]] = []
        seen = set()

        def add(
            situation: str,
            current_state: str,
            label: str,
            *,
            event_id: Optional[str] = None,
            emotion_id: Optional[str] = None,
            link_id: Optional[str] = None,
            source: str = "event_emotion",
        ) -> None:
            situation = str(situation or "").strip()
            current_state = str(current_state or "").strip()
            label = str(label or "").strip()
            if not situation or not label:
                return
            key = (_normalize_text(situation), _normalize_text(current_state), _normalize_text(label))
            if key in seen:
                return
            seen.add(key)
            combined = situation
            if current_state:
                combined = f"{situation} [состояние: {current_state}]"
            samples.append({
                "input": combined,
                "situation": situation,
                "current_state": current_state,
                "label": label,
                "event_id": event_id,
                "emotion_id": emotion_id,
                "link_id": link_id,
                "source": source,
            })

        event_emotions = []
        for link in self.links_of_type("event_emotion"):
            event_node = self.nodes.get(link.source_id)
            emotion_node = self.nodes.get(link.target_id)
            if event_node is None or not isinstance(emotion_node, EmotionNode):
                continue
            event_emotions.append((event_node, emotion_node, link))

        def state_for(event_node: GraphNode, link: GraphLink) -> str:
            explicit = str(link.get("current_state") or "").strip()
            if explicit:
                return explicit
            predecessor = None
            for item in self.incoming_links(event_node, "causal"):
                candidate = self.nodes.get(item.source_id)
                if candidate is not None and candidate.node_id != event_node.node_id:
                    predecessor = candidate
                    break
            if predecessor is not None:
                found = self.event_emotion_for_node(predecessor)
                if found is not None:
                    return found[0].name
            return ""

        # [ru] Базовые примеры: чистое имя события (без состояния) и его
        #      описание, затем причинная цепочка с состоянием предыдущего
        #      события. Чистые пары критичны: без них запрос по короткому
        #      названию ситуации «уезжает» к длинной цепочке другой ситуации.
        # [en] Base samples: bare event name (no state) and its description,
        #      then the causal chain with the previous event's emotion state.
        #      Bare pairs are essential: without them a short situation query
        #      drifts toward another situation's long chain.
        for event_node, emotion_node, link in event_emotions:
            explicit_state = str(link.get("current_state") or "").strip()
            current_state = state_for(event_node, link)
            # [ru] Базовый пример события — без текущего состояния, если оно не
            #      задано явно: чистое «событие -> ЭР» должно узнаваться и при
            #      пустом эмоциональном состоянии.
            # [en] A base event sample has no current state unless explicitly
            #      set: a plain "event -> ER" must be recognized with an empty
            #      emotional state too.
            add(
                event_node.name,
                explicit_state,
                emotion_node.name,
                event_id=event_node.node_id,
                emotion_id=emotion_node.node_id,
                link_id=link.link_id,
                source="event_emotion",
            )
            description = str(event_node.description or "").strip()
            if description and _normalize_text(description) != _normalize_text(event_node.name):
                add(
                    description,
                    explicit_state,
                    emotion_node.name,
                    event_id=event_node.node_id,
                    emotion_id=emotion_node.node_id,
                    link_id=link.link_id,
                    source="event_emotion_description",
                )
            chain = self._causal_chain(event_node, max_depth=max_depth)
            if len(chain) > 1:
                situation = ". ".join(self._event_text(node) for node in chain)
                chain_state = current_state
                for predecessor in reversed(chain[:-1]):
                    found = self.event_emotion_for_node(predecessor)
                    if found is not None:
                        chain_state = found[0].name
                        break
                add(
                    situation,
                    chain_state,
                    emotion_node.name,
                    event_id=event_node.node_id,
                    emotion_id=emotion_node.node_id,
                    link_id=link.link_id,
                    source="event_emotion_chain",
                )

        # [ru] Переходы эмоций привязываем к ситуациям, вызывающим целевую
        #      эмоцию (а не исходную): «страх -> жалость» — это ситуация
        #      раненого соплеменника при текущем состоянии страха, а не
        #      ситуация хищника (иначе хищник обучался бы на жалость).
        # [en] Emotion transitions attach to situations that cause the target
        #      emotion (not the source): "fear -> pity" is the injured kin
        #      situation under current state fear, not the predator situation
        #      (otherwise a predator would be trained to map to pity).
        for link in self.links_of_type("emotion_transition"):
            source_node = self.nodes.get(link.source_id)
            target_node = self.nodes.get(link.target_id)
            if not isinstance(source_node, EmotionNode) or not isinstance(target_node, EmotionNode):
                continue
            target_events = [
                event_node
                for event_node, emotion_node, _ in event_emotions
                if emotion_node.node_id == target_node.node_id
            ]
            if target_events:
                for event_node in target_events:
                    add(
                        event_node.name,
                        source_node.name,
                        target_node.name,
                        event_id=event_node.node_id,
                        emotion_id=target_node.node_id,
                        link_id=link.link_id,
                        source="emotion_transition",
                    )
                    description = str(event_node.description or "").strip()
                    if description and _normalize_text(description) != _normalize_text(event_node.name):
                        add(
                            description,
                            source_node.name,
                            target_node.name,
                            event_id=event_node.node_id,
                            emotion_id=target_node.node_id,
                            link_id=link.link_id,
                            source="emotion_transition_description",
                        )
            else:
                add(
                    f"{target_node.name}: {target_node.description}",
                    source_node.name,
                    target_node.name,
                    emotion_id=target_node.node_id,
                    link_id=link.link_id,
                    source="emotion_transition",
                )
        return samples

    def training_pairs(self, max_depth: int = 2) -> List[Tuple[str, str]]:
        return [
            (sample["input"], sample["label"])
            for sample in self.training_samples(max_depth=max_depth)
        ]

    # ------------------------------------------------------------- (de)serialize
    def to_dict(self) -> Dict[str, Any]:
        return {
            "nodes": [node.to_dict() for node in self.nodes.values()],
            "links": [link.to_dict() for link in self.links],
        }

    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> "EmotionBigraph":
        data = dict(data or {})
        nodes = [
            GraphNode.from_dict(item)
            for item in (data.get("nodes") or [])
            if isinstance(item, dict)
        ]
        links = [
            GraphLink.from_dict(item)
            for item in (data.get("links") or [])
            if isinstance(item, dict)
        ]
        return cls(nodes=nodes, links=links)

    def __repr__(self) -> str:
        return (
            f"EmotionBigraph(events={len(self.events())}, "
            f"emotions={len(self.emotions())}, links={len(self.links)})"
        )
