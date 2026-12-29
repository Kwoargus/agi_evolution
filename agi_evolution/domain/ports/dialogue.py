# agi_evolution/domain/ports/dialogue.py
"""
[ru] Порты диалога: сборка ответа и канал сообщений.
[en] Dialogue ports: reply composition and the message channel.

The orchestrator (``runtime``) depends on ``ReplyComposer``; a runnable app or
the pygame UI implements ``MessageChannel``. Concrete composers (templates now,
LLM later) implement the same protocol without changing the orchestrator.
"""

from __future__ import annotations

from typing import Optional, Protocol, runtime_checkable

from agi_evolution.domain.values.message import ChatMessage, ReplyContext, ReplyDraft

__all__ = ["ReplyComposer", "MessageChannel"]


@runtime_checkable
class ReplyComposer(Protocol):
    """[ru] Собрать финальный ответ из трасс эмоций/мышления/сознания."""
    """[en] Compose the final reply from emotion/thinking/consciousness traces."""

    def compose(self, context: ReplyContext) -> ReplyDraft:
        ...


@runtime_checkable
class MessageChannel(Protocol):
    """[ru] Канал ввода/вывода текстовых сообщений (CLI, UI, сеть)."""
    """[en] Text message ingress/egress channel (CLI, UI, network)."""

    def receive(self) -> Optional[ChatMessage]:
        ...

    def send(self, message: ChatMessage) -> None:
        ...
