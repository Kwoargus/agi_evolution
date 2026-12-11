# agi_evolution/cognition/memory/__init__.py
"""
[ru] Память бота: карта мира, известные клетки и объекты.
[en] Bot memory: the world map, known cells and objects.

This module is part of the pure cognition layer: it must not import pygame,
torch, numpy or any other third-party package.
"""

from __future__ import annotations

from agi_evolution.cognition.memory.map_memory import CellRecord, MapMemory
from agi_evolution.cognition.memory.knowledge_provider import MemoryKnowledgeProvider

__all__ = ["CellRecord", "MapMemory", "MemoryKnowledgeProvider"]
