"""Domain ports implemented by runtime and infrastructure adapters."""

from agi_evolution.domain.ports.body import Body
from agi_evolution.domain.ports.knowledge import KnowledgeProvider
from agi_evolution.domain.ports.repository import BotRepository

__all__ = ["Body", "KnowledgeProvider", "BotRepository"]
