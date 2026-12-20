"""Knowledge layer: graphs, analogies, hypotheses and mental models.

Concrete providers implement ``domain.ports.KnowledgeProvider``. Knowledge
depends on domain only; it does not import cognition or runtime.
"""

from agi_evolution.knowledge.graphrag import (
    KnowledgeGraphRAG,
    build_seed_knowledge_graph,
)
from agi_evolution.knowledge.graphs import (
    InMemoryKnowledgeProvider,
    KnowledgeGraphProvider,
)
from agi_evolution.knowledge.hypotheses import HypothesisEngine

__all__ = [
    "KnowledgeGraphRAG",
    "build_seed_knowledge_graph",
    "InMemoryKnowledgeProvider",
    "KnowledgeGraphProvider",
    "HypothesisEngine",
]
