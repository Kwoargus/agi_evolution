# core/skills/thinking.py
"""Backward-compatible shim.

The thinking skill moved to ``agi_evolution.cognition.thinking``. The in-memory
knowledge graph moved to ``agi_evolution.knowledge.graphs``.
"""

from agi_evolution.cognition.thinking import KnowledgeProvider, ThinkingSkill
from agi_evolution.knowledge.graphs import InMemoryKnowledgeProvider

__all__ = ["ThinkingSkill", "KnowledgeProvider", "InMemoryKnowledgeProvider"]
