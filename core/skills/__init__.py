# core/skills/__init__.py
"""Backward-compatible shim for the moved cognition package."""

from agi_evolution.cognition import (
    SKILL_CLASSES,
    ConsciousnessSkill,
    EmotionSkill,
    InstinctSkill,
    MoralFilter,
    ReflexSkill,
    Skill,
    ThinkingSkill,
    build_skills,
)
from agi_evolution.domain.ports.knowledge import KnowledgeProvider
from agi_evolution.knowledge.graphs import InMemoryKnowledgeProvider

__all__ = [
    "Skill",
    "ReflexSkill",
    "InstinctSkill",
    "EmotionSkill",
    "ThinkingSkill",
    "ConsciousnessSkill",
    "MoralFilter",
    "KnowledgeProvider",
    "InMemoryKnowledgeProvider",
    "SKILL_CLASSES",
    "build_skills",
]
