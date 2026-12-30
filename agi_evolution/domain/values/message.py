# agi_evolution/domain/values/message.py
"""
[ru] Значения текстового диалога: сообщения, черновик ответа, контекст.
[en] Text dialogue values: messages, reply draft and context.

Pure module: standard library + domain only. Used by the dialogue orchestrator
in ``runtime`` and by language adapters, so it must not import cognition,
runtime, infrastructure or any third-party library.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class ChatRole(str, Enum):
    """[ru] Роль участника диалога."""
    """[en] Role of a dialogue participant."""

    USER = "user"
    BOT = "bot"
    SYSTEM = "system"


@dataclass(frozen=True)
class ChatMessage:
    """[ru] Одно сообщение в диалоге."""
    """[en] A single dialogue message."""

    role: ChatRole
    text: str
    ts: float = 0.0
    meta: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.role, ChatRole):
            object.__setattr__(self, "role", ChatRole(str(self.role)))
        object.__setattr__(self, "text", str(self.text or ""))
        if not self.ts:
            object.__setattr__(self, "ts", time.time())

    @classmethod
    def user(cls, text: str, **meta: Any) -> "ChatMessage":
        return cls(ChatRole.USER, text, meta=dict(meta))

    @classmethod
    def bot(cls, text: str, **meta: Any) -> "ChatMessage":
        return cls(ChatRole.BOT, text, meta=dict(meta))

    @classmethod
    def system(cls, text: str, **meta: Any) -> "ChatMessage":
        return cls(ChatRole.SYSTEM, text, meta=dict(meta))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "role": self.role.value,
            "text": self.text,
            "ts": self.ts,
            "meta": dict(self.meta),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ChatMessage":
        return cls(
            role=ChatRole(str(data.get("role", "user"))),
            text=str(data.get("text", "")),
            ts=float(data.get("ts", 0.0) or 0.0),
            meta=dict(data.get("meta") or {}),
        )


@dataclass
class ReplyDraft:
    """[ru] Черновик ответа: тон (эмоции), тело (мышление), обрамление (сознание)."""
    """[en] Reply draft: tone (emotion), body (thinking), framing (consciousness)."""

    tone: str = "нейтрально"
    body: str = ""
    framing: str = ""
    sources: List[str] = field(default_factory=list)

    def text(self) -> str:
        parts = [self.body.strip(), self.framing.strip()]
        return " ".join(part for part in parts if part)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tone": self.tone,
            "body": self.body,
            "framing": self.framing,
            "sources": list(self.sources),
            "text": self.text(),
        }


@dataclass
class DialogueContext:
    """[ru] История диалога с ограничением длины."""
    """[en] Dialogue history with a bounded length."""

    bot_id: str = "bot"
    session_id: str = ""
    turns: List[ChatMessage] = field(default_factory=list)
    limit: int = 40

    def add(self, message: ChatMessage) -> ChatMessage:
        self.turns.append(message)
        if self.limit and len(self.turns) > self.limit:
            self.turns = self.turns[-self.limit:]
        return message

    def recent(self, count: Optional[int] = None) -> List[ChatMessage]:
        if not count or count <= 0:
            return list(self.turns)
        return list(self.turns[-count:])

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bot_id": self.bot_id,
            "session_id": self.session_id,
            "limit": self.limit,
            "turns": [message.to_dict() for message in self.turns],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DialogueContext":
        return cls(
            bot_id=str(data.get("bot_id", "bot")),
            session_id=str(data.get("session_id", "")),
            limit=int(data.get("limit", 40) or 40),
            turns=[ChatMessage.from_dict(item) for item in (data.get("turns") or [])],
        )


@dataclass
class ReplyContext:
    """[ru] Всё, из чего собирается ответ: сообщение, история и трассы трёх уровней."""
    """[en] Everything a reply is built from: the message, history and the three
    level traces (emotion, thinking, consciousness)."""

    message: ChatMessage
    history: List[ChatMessage] = field(default_factory=list)
    emotion: Dict[str, Any] = field(default_factory=dict)
    thinking: Dict[str, Any] = field(default_factory=dict)
    consciousness: Dict[str, Any] = field(default_factory=dict)
    decision: Dict[str, Any] = field(default_factory=dict)
    knowledge: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "message": self.message.to_dict(),
            "history": [item.to_dict() for item in self.history],
            "emotion": dict(self.emotion),
            "thinking": dict(self.thinking),
            "consciousness": dict(self.consciousness),
            "decision": dict(self.decision),
            "knowledge": dict(self.knowledge),
        }


__all__ = [
    "ChatRole",
    "ChatMessage",
    "ReplyDraft",
    "DialogueContext",
    "ReplyContext",
]
