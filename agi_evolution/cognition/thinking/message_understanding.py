# agi_evolution/cognition/thinking/message_understanding.py
"""
[ru] Понимание текстового сообщения как задачи.
[en] Understanding a text message as a task.

A thin, pure wrapper over a ``KnowledgeProvider``'s understanding capability.
If the provider can parse the text (``understand``), we return its normalized
summary (entities, relations, clarifications, questions); otherwise we return a
minimal summary so the pipeline degrades gracefully without any knowledge.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from agi_evolution.domain.values.action import Perception


def _empty(text: str) -> Dict[str, Any]:
    return {
        "task": text,
        "clarified_task": text,
        "entities": [],
        "relations": [],
        "questions": [],
    }


def understand_message(
    provider: Any,
    text: str,
    perception: Optional[Perception] = None,
) -> Dict[str, Any]:
    """[ru] Разобрать сообщение через провайдер знаний (или вернуть минимум)."""
    """[en] Parse a message through the knowledge provider (or return a minimum)."""
    task = " ".join(str(text or "").split())
    if not task:
        return _empty(task)

    understand = getattr(provider, "understand", None) if provider is not None else None
    if callable(understand):
        try:
            result = understand(task, perception) if perception is not None else understand(task)
        except TypeError:
            result = understand(task)
        except Exception:  # noqa: BLE001 - understanding must not break the turn
            result = None
        if result is not None:
            if hasattr(result, "summary"):
                summary = dict(result.summary())
                summary.setdefault("task", task)
                summary.setdefault("clarified_task", task)
                return summary
            if isinstance(result, dict):
                summary = dict(result)
                summary.setdefault("task", task)
                summary.setdefault("clarified_task", summary.get("clarified_task") or task)
                summary.setdefault("questions", [])
                return summary
    return _empty(task)


def understanding_questions(understanding: Optional[Dict[str, Any]]) -> List[str]:
    """[ru] Уточняющие вопросы из разбора сообщения."""
    """[en] Clarifying questions from the message understanding."""
    return list((understanding or {}).get("questions") or [])


__all__ = ["understand_message", "understanding_questions"]
