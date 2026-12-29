"""Thinking level: retrieval, analogy and action choice.

Concrete knowledge graphs live in ``knowledge.graphs``; cognition sees only
the ``KnowledgeProvider`` port.
"""

from agi_evolution.cognition.thinking.skill import ThinkingSkill
from agi_evolution.cognition.thinking.message_understanding import (
    understand_message,
    understanding_questions,
)
from agi_evolution.domain.ports.knowledge import KnowledgeProvider

__all__ = [
    "ThinkingSkill",
    "KnowledgeProvider",
    "understand_message",
    "understanding_questions",
]
