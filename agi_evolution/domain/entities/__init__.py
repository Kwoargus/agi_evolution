"""Domain entities: bot identity, genome and knowledge models."""

from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.entities.identity import BotIdentity, generate_identity
from agi_evolution.domain.entities.knowledge_graph import (
    EdgeType,
    KnowledgeEdge,
    KnowledgeGraph,
    KnowledgeNode,
)
from agi_evolution.domain.entities.knowledge_hypothesis import (
    Combination,
    Hypothesis,
    HypothesisStatus,
)
from agi_evolution.domain.entities.knowledge_task import (
    TaskEntity,
    TaskRelation,
    TaskUnderstanding,
)

__all__ = [
    "BotGenome",
    "BotIdentity",
    "generate_identity",
    "EdgeType",
    "KnowledgeEdge",
    "KnowledgeGraph",
    "KnowledgeNode",
    "Combination",
    "Hypothesis",
    "HypothesisStatus",
    "TaskEntity",
    "TaskRelation",
    "TaskUnderstanding",
]
