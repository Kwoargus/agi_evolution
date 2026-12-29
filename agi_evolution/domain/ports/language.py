# agi_evolution/domain/ports/language.py
"""
[ru] Порты языкового уровня: кодирование текста и генерация текста.
[en] Language ports: text encoding and text generation.

Cognition/runtime depend on these protocols, never on a concrete LLM or
embedding implementation. The adapters (``infrastructure``, ``learning``) live
outside the pure layers.
"""

from __future__ import annotations

from typing import Any, Dict, List, Protocol, runtime_checkable

__all__ = ["TextEncoder", "TextGenerator"]


@runtime_checkable
class TextEncoder(Protocol):
    """[ru] Текст → вектор (эмбеддинг) для семантического поиска."""
    """[en] Text -> vector (embedding) for semantic search."""

    def encode(self, text: str) -> List[float]:
        ...


@runtime_checkable
class TextGenerator(Protocol):
    """[ru] Текст → текст: формулировка ответа по промпту и контексту."""
    """[en] Text -> text: phrase a reply from a prompt and context."""

    def generate(self, prompt: str, context: Dict[str, Any]) -> str:
        ...
