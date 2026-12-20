# agi_evolution/knowledge/emotions/graphrag.py
"""
[ru] GraphRAG для двудольного графа «события -> эмоциональные реакции».

Модуль наполняет ``EmotionBigraph`` из известных текстов, описывающих
ситуации и возникающие эмоции, а также из структурированных записей.
Формат текста — поля ``Ситуация``, ``Эмоция``, ``Действие``, ``Тип действия``,
``Цепочка``, ``Переход`` (поддерживаются и английские имена полей).
Knowledge зависит только от domain и стандартной библиотеки.
[en] GraphRAG for the event -> emotional reaction bigraph. It populates an
``EmotionBigraph`` from known texts describing situations and arising emotions
and from structured records. Knowledge depends on domain only.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Optional, Sequence

from agi_evolution.domain.entities.emotion_bigraph import (
    EMBEDDING_DIM,
    EmotionBigraph,
    EmotionNode,
    EventNode,
    GraphNode,
)

_FIELD_ALIASES: Dict[str, str] = {
    "ситуация": "situation",
    "событие": "situation",
    "situation": "situation",
    "event": "situation",
    "описание": "description",
    "description": "description",
    "эмоция": "emotion",
    "эмоциональная реакция": "emotion",
    "эмоция-реакция": "emotion",
    "emotion": "emotion",
    "описание эмоции": "emotion_description",
    "emotion_description": "emotion_description",
    "действие": "action",
    "action": "action",
    "тип действия": "action_kind",
    "действие_тип": "action_kind",
    "action_kind": "action_kind",
    "цепочка": "chain",
    "цепочка событий": "chain",
    "chain": "chain",
    "переход": "transition",
    "переход эмоций": "transition",
    "transition": "transition",
    "состояние": "current_state",
    "текущее состояние": "current_state",
    "current_state": "current_state",
}

_ACTION_ALIASES: Dict[str, str] = {
    "помощь": "share_food",
    "оказание помощи": "share_food",
    "оказать помощь": "share_food",
    "поделиться едой": "share_food",
    "накормить": "share_food",
    "share_food": "share_food",
    "смех": "vocalize",
    "смеяться": "vocalize",
    "весёлые разговоры": "vocalize",
    "веселые разговоры": "vocalize",
    "смех и танцы": "vocalize",
    "vocalize": "vocalize",
    "убежать": "flee",
    "бегство": "flee",
    "flee": "flee",
    "приветствие": "vocalize",
    "поприветствовать": "vocalize",
    "пожать руку": "vocalize",
    "обнять": "vocalize",
    "беседа": "vocalize",
    "обмен мнениями": "vocalize",
    "поздравление": "vocalize",
    "радость": "vocalize",
}

_EMOTION_DESCRIPTIONS: Dict[str, str] = {
    "жалость": "эмоциональная реакция на вид нуждающегося в помощи, сочувствие",
    "сочувствие": "эмоциональная реакция на вид нуждающегося в помощи",
    "страх": "эмоциональная реакция на встречу с опасным объектом или явлением",
    "радость": "эмоциональная реакция на встречу с близким человеком или сбывшуюся мечту",
    "скука": "эмоциональная реакция на неинтересное событие",
    "интерес": "эмоциональная реакция на умного собеседника",
    "веселье": "эмоциональная реакция на празднование или радостное событие",
}

_EMOTION_META: Dict[str, Dict[str, float]] = {
    "жалость": {"intensity": 0.85, "valence": -0.2, "arousal": 0.5},
    "сочувствие": {"intensity": 0.8, "valence": -0.1, "arousal": 0.45},
    "страх": {"intensity": 0.95, "valence": -0.9, "arousal": 0.95},
    "радость": {"intensity": 0.8, "valence": 0.85, "arousal": 0.65},
    "скука": {"intensity": 0.35, "valence": -0.2, "arousal": 0.2},
    "интерес": {"intensity": 0.75, "valence": 0.55, "arousal": 0.65},
    "веселье": {"intensity": 0.9, "valence": 0.9, "arousal": 0.85},
}

# [ru] Известные тексты, описывающие ситуации и возникающие эмоции.
# [en] Known texts describing situations and arising emotions.
SEED_TEXTS: str = """
Ситуация: встреча с раненым соплеменником
Описание: рядом соплеменник с тяжёлой раной, ему нужна помощь
Эмоция: жалость
Описание эмоции: эмоциональная реакция на вид нуждающегося в помощи
Действие: помощь
Тип действия: share_food

Ситуация: встреча с хищником
Эмоция: страх
Описание эмоции: эмоциональная реакция на встречу с опасным объектом или явлением
Действие: убежать
Тип действия: flee

Ситуация: встреча с другом, с которым давно не виделся
Эмоция: радость
Описание эмоции: эмоциональная реакция на встречу с близким человеком
Действие: смех
Тип действия: vocalize

Ситуация: встреча с коллегой
Эмоция: скука
Описание эмоции: эмоциональная реакция на неинтересное событие
Действие: беседа
Тип действия: vocalize

Ситуация: встреча с приятным собеседником
Эмоция: интерес
Описание эмоции: эмоциональная реакция на умного собеседника
Действие: беседа
Тип действия: vocalize

Ситуация: празднование знаменательной даты
Эмоция: веселье
Описание эмоции: эмоциональная реакция на празднование знаменательной даты
Действие: смех и танцы
Тип действия: vocalize

Ситуация: радостное событие
Эмоция: веселье
Описание эмоции: эмоциональная реакция на радостное событие
Действие: смех
Тип действия: vocalize

Ситуация: сбывшаяся мечта
Эмоция: радость
Описание эмоции: эмоциональная реакция на сбывшуюся мечту
Действие: поздравление
Тип действия: vocalize

Цепочка: нападение хищника на соплеменника -> встреча с раненым соплеменником
Переход: страх -> жалость
Переход: жалость -> радость
Переход: радость -> веселье
Переход: интерес -> радость
Переход: скука -> интерес
"""

_SEED_CORPUS_RECORDS: List[Dict[str, Any]] = [
    {
        "situation": "встреча с раненым соплеменником",
        "description": "соплеменник ранен, ослаблен и нуждается в помощи",
        "emotion": "жалость",
        "emotion_description": "эмоциональная реакция на вид нуждающегося в помощи",
        "action": "помощь",
        "action_kind": "share_food",
    },
    {
        "situation": "встреча с раненым соплеменником",
        "description": "соплеменник ранен, ослаблен и нуждается в помощи",
        "emotion": "сочувствие",
        "emotion_description": "эмоциональная реакция на вид нуждающегося в помощи",
        "action": "оказание помощи",
        "action_kind": "share_food",
    },
    {
        "situation": "встреча с хищником",
        "description": "опасный хищник рядом, очень опасное событие",
        "emotion": "страх",
        "emotion_description": "эмоциональная реакция на встречу с опасным объектом или явлением",
        "action": "убежать",
        "action_kind": "flee",
    },
    {
        "situation": "встреча с другом, с которым давно не виделся",
        "description": "приятная встреча с близким человеком",
        "emotion": "радость",
        "emotion_description": "эмоциональная реакция на встречу с близким человеком",
        "action": "смех",
        "action_kind": "vocalize",
    },
    {
        "situation": "встреча с коллегой",
        "description": "обыденная встреча, ничем не замечательное событие",
        "emotion": "скука",
        "emotion_description": "эмоциональная реакция на неинтересное событие",
        "action": "беседа",
        "action_kind": "vocalize",
    },
    {
        "situation": "встреча с приятным собеседником",
        "description": "умный и приятный собеседник",
        "emotion": "интерес",
        "emotion_description": "эмоциональная реакция на умного собеседника",
        "action": "беседа",
        "action_kind": "vocalize",
    },
    {
        "situation": "празднование знаменательной даты",
        "description": "весёлое празднование знаменательной даты",
        "emotion": "веселье",
        "emotion_description": "эмоциональная реакция на празднование знаменательной даты",
        "action": "смех и танцы",
        "action_kind": "vocalize",
    },
    {
        "situation": "радостное событие",
        "description": "радостное событие, повод для смеха и поздравлений",
        "emotion": "веселье",
        "emotion_description": "эмоциональная реакция на радостное событие",
        "action": "смех",
        "action_kind": "vocalize",
    },
    {
        "situation": "сбывшаяся мечта",
        "description": "мечта сбылась, торжество и ликование",
        "emotion": "радость",
        "emotion_description": "эмоциональная реакция на сбывшуюся мечту",
        "action": "поздравление",
        "action_kind": "vocalize",
    },
    {
        "situation": "нападение хищника на соплеменника",
        "description": "хищник напал на соплеменника",
        "emotion": "страх",
        "emotion_description": "эмоциональная реакция на опасность для соплеменника",
    },
    {
        "causal_chain": [
            "нападение хищника на соплеменника",
            "встреча с раненым соплеменником",
        ],
    },
    {
        "transition": ["страх", "жалость"],
        "description": "после страха при виде раненого соплеменника возникает жалость",
    },
    {
        "transition": ["жалость", "радость"],
        "description": "жалость и помощь сменяются радостью",
    },
    {
        "transition": ["радость", "веселье"],
        "description": "радость перерастает в веселье",
    },
    {
        "transition": ["интерес", "радость"],
        "description": "интересный разговор приносит радость",
    },
    {
        "transition": ["скука", "интерес"],
        "description": "скука сменяется интересом",
    },
]


def _split_arrow(value: str) -> List[str]:
    parts = [
        part.strip()
        for part in re.split(r"\s*(?:->|→|=>|⟶)\s*", str(value or ""))
    ]
    return [part for part in parts if part]


def _normalize_action_kind(action: Any, action_kind: Any = None) -> Optional[str]:
    if action_kind:
        raw = str(action_kind).strip()
        return _ACTION_ALIASES.get(raw.lower(), raw)
    if action is None:
        return None
    raw = str(action).strip()
    if not raw:
        return None
    lowered = raw.lower()
    if lowered in _ACTION_ALIASES:
        return _ACTION_ALIASES[lowered]
    for phrase, kind in _ACTION_ALIASES.items():
        if phrase and phrase in lowered:
            return kind
    return lowered if re.fullmatch(r"[a-z_]+", lowered) else None


class EmotionGraphRAG:
    """
    [ru] Наполнение графа эмоций из текстов и записей.
    [en] Populates the emotion bigraph from texts and records.
    """

    def __init__(self, graph: Optional[EmotionBigraph] = None) -> None:
        self.graph: EmotionBigraph = graph or EmotionBigraph()

    # ------------------------------------------------------------------ parse
    def parse_text(self, text: str) -> List[Dict[str, Any]]:
        """[ru] Разобрать текст с полями ситуации/эмоции/действия/цепочек."""
        """[en] Parse text with situation/emotion/action/chain fields."""
        records: List[Dict[str, Any]] = []
        current: Dict[str, Any] = {}

        def flush() -> None:
            nonlocal current
            if current:
                records.append(current)
                current = {}

        for raw_line in str(text or "").splitlines():
            line = raw_line.strip()
            if not line:
                flush()
                continue
            if line.startswith("#") or set(line) <= {"-", "=", "*"} and len(line) >= 3:
                flush()
                continue
            if ":" not in line and "：" not in line:
                continue
            key, value = re.split(r"[:：]", line, maxsplit=1)
            field = _FIELD_ALIASES.get(key.strip().lower())
            if field is None:
                continue
            value = value.strip()
            if not value:
                continue
            if field == "chain":
                nodes = _split_arrow(value)
                if len(nodes) >= 2:
                    causal = current.setdefault("causal_chain", [])
                    actions = current.setdefault("_action_chain", [])
                    if causal and causal[-1] != nodes[0]:
                        flush()
                        causal = current.setdefault("causal_chain", [])
                    causal.extend(nodes)
                    actions.extend(nodes)
                continue
            if field == "transition":
                nodes = _split_arrow(value)
                if len(nodes) >= 2:
                    transition = current.setdefault("transitions", [])
                    transition.append([nodes[0], nodes[1]])
                continue
            current[field] = value
        flush()
        return records

    # ---------------------------------------------------------------- ingest
    def ingest_text(self, text: str) -> List[Dict[str, Any]]:
        records = self.parse_text(text)
        self.ingest_records(records)
        return records

    def ingest_file(self, path: Any) -> List[Dict[str, Any]]:
        with open(path, "r", encoding="utf-8") as handle:
            return self.ingest_text(handle.read())

    def ingest_records(self, records: Iterable[Dict[str, Any]]) -> EmotionBigraph:
        for record in records or []:
            if isinstance(record, dict):
                self.ingest_record(record)
        return self.graph

    def _ensure_event(self, name: str, description: str = "") -> EventNode:
        clean = str(name or "").strip()
        if not clean:
            return None  # type: ignore[return-value]
        node = self.graph.get_node(clean)
        if isinstance(node, EventNode):
            if description and len(description) > len(node.description or ""):
                node.description = description
                node.refresh_embedding()
            return node
        if isinstance(node, GraphNode) and node.graph == "event":
            return node  # type: ignore[return-value]
        existing = self.graph.get_node(clean)
        if existing is not None:
            return existing  # type: ignore[return-value]
        return self.graph.add_event(clean, description or clean)

    def _ensure_emotion(
        self, name: str, description: str = ""
    ) -> EmotionNode:
        clean = str(name or "").strip()
        if not clean:
            return None  # type: ignore[return-value]
        node = self.graph.get_node(clean)
        if isinstance(node, EmotionNode):
            if description and len(description) > len(node.description or ""):
                node.description = description
                node.refresh_embedding()
            return node
        existing = self.graph.get_node(clean)
        if existing is not None:
            return existing  # type: ignore[return-value]
        meta = _EMOTION_META.get(clean.lower(), {})
        return self.graph.add_emotion(
            clean,
            description or _EMOTION_DESCRIPTIONS.get(clean.lower(), clean),
            **meta,
        )

    def ingest_record(self, record: Dict[str, Any]) -> None:
        record = dict(record or {})
        situation = record.get("situation") or record.get("event")
        emotion = record.get("emotion")
        description = str(record.get("description") or "")
        emotion_description = str(
            record.get("emotion_description")
            or _EMOTION_DESCRIPTIONS.get(str(emotion or "").lower(), "")
        )

        # Causal chains can arrive as "causal_chain" / "chain" / "_action_chain".
        chain = record.get("causal_chain") or record.get("chain") or record.get("_action_chain")
        if isinstance(chain, str):
            chain = _split_arrow(chain)
        nodes: List[GraphNode] = []
        if isinstance(chain, (list, tuple)) and len(chain) >= 2:
            for name in chain:
                nodes.append(self._ensure_event(str(name)))
            for source, target in zip(nodes, nodes[1:]):
                if source is not None and target is not None and source.node_id != target.node_id:
                    self.graph.add_causal_link(
                        source,
                        target,
                        description=f"событие {source.name} влечёт {target.name}",
                    )

        event_node: Optional[GraphNode] = None
        if situation:
            if isinstance(situation, str) and situation in {
                node.name for node in nodes
            }:
                event_node = self._ensure_event(
                    situation,
                    description or (
                        f"{situation}: {emotion}" if emotion else situation
                    ),
                )
            else:
                event_node = self._ensure_event(situation, description or situation)
        if event_node is not None and description and not emotion:
            # [ru] Описание причинного события без эмоции.
            pass

        if event_node is not None and emotion:
            emotion_node = self._ensure_emotion(emotion, emotion_description)
            props: Dict[str, Any] = {}
            if record.get("current_state"):
                props["current_state"] = str(record["current_state"])
            self.graph.add_event_emotion_link(
                event_node,
                emotion_node,
                description=f"{event_node.name} вызывает {emotion_node.name}",
                **props,
            )

        transitions = record.get("transitions") or record.get("transition")
        if isinstance(transitions, str):
            transitions = [transitions]
        if isinstance(transitions, (list, tuple)):
            if transitions and isinstance(transitions[0], str):
                transitions = [transitions]
            for pair in transitions:
                if isinstance(pair, str):
                    parts = _split_arrow(pair)
                else:
                    parts = [str(part) for part in pair]
                if len(parts) < 2:
                    continue
                source = self._ensure_emotion(parts[0])
                target = self._ensure_emotion(parts[1])
                self.graph.add_transition_link(
                    source,
                    target,
                    description=(
                        description
                        or f"{source.name} переходит в {target.name}"
                    ),
                )

        action = record.get("action")
        action_kind = _normalize_action_kind(action, record.get("action_kind"))
        if emotion and action_kind:
            emotion_node = self._ensure_emotion(emotion, emotion_description)
            action_node = self.graph.add_action_event(
                str(action or action_kind),
                action_kind,
                description=f"действие по эмоции {emotion}: {action or action_kind}",
            )
            self.graph.add_emotion_action_link(
                emotion_node,
                action_node,
                action_kind,
                description=f"{emotion_node.name} ведёт к действию {action_node.name}",
            )

    # ------------------------------------------------------------------- seed
    def build_seed_graph(self) -> EmotionBigraph:
        self.ingest_text(SEED_TEXTS)
        self.ingest_records(_SEED_CORPUS_RECORDS)
        return self.graph


def build_seed_graphrag(graph: Optional[EmotionBigraph] = None) -> EmotionGraphRAG:
    rag = EmotionGraphRAG(graph)
    rag.build_seed_graph()
    return rag


def build_seed_emotion_graph() -> EmotionBigraph:
    return build_seed_graphrag().graph


__all__ = [
    "EMBEDDING_DIM",
    "EmotionGraphRAG",
    "SEED_TEXTS",
    "build_seed_emotion_graph",
    "build_seed_graphrag",
]
