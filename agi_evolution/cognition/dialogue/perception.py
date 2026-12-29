# agi_evolution/cognition/dialogue/perception.py
"""
[ru] Построение восприятия из текстового сообщения.
[en] Build a perception from a text message.

A user message becomes a normal ``Perception``: its text goes to
``event_description`` (read by the emotion skill) and to ``context.task`` /
``context.goal`` (read by thinking and the consciousness dispatcher). This is
how a message reaches every psyche level without changing the skills.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from agi_evolution.domain.values.action import Perception
from agi_evolution.domain.values.message import ChatMessage

# [ru] Сколько последних реплик истории кладём в восприятие.
# [en] How many recent turns of history go into the perception.
DIALOGUE_HISTORY_IN_PERCEPTION = 8


def build_message_perception(
    message: ChatMessage,
    history: Optional[Sequence[ChatMessage]] = None,
    *,
    position: Optional[Tuple[float, float]] = None,
    health_ratio: float = 1.0,
    extra: Optional[Dict[str, Any]] = None,
) -> Perception:
    """[ru] Собрать ``Perception`` из сообщения и (необязательно) истории."""
    """[en] Build a ``Perception`` from a message and (optionally) history."""
    text = (message.text or "").strip() if message is not None else ""
    turns: List[ChatMessage] = list(history or [])
    context: Dict[str, Any] = {
        "task": text,
        "goal": text,
        # [ru] Сообщение — это задача, требующая осмысления: мышление включается
        #      даже когда нижние уровни дали своё предложение.
        # [en] A message is a task that needs thought: thinking engages even when
        #      the lower levels produced their own proposal.
        "requires_planning": True,
        "dialogue": [
            item.to_dict() for item in turns[-DIALOGUE_HISTORY_IN_PERCEPTION:]
        ],
    }
    payload: Dict[str, Any] = {
        "event_description": text,
        "context": context,
        "health_ratio": float(health_ratio),
    }
    if position is not None:
        payload["position"] = (float(position[0]), float(position[1]))
    if extra:
        payload.update(extra)
    return Perception(payload)


__all__ = ["build_message_perception", "DIALOGUE_HISTORY_IN_PERCEPTION"]
