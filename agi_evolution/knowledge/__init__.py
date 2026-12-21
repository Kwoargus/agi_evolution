"""Knowledge layer: graphs, analogies, hypotheses and mental models.

Concrete providers implement ``domain.ports.KnowledgeProvider``. Knowledge
depends on domain only; it does not import cognition or runtime.
"""

from agi_evolution.knowledge.flight_primitives import (
    FLIGHT_PRIMITIVE_SPECS,
    missing_flight_primitives,
    prepare_flight_graph,
    resolve_flight_primitives,
)
from agi_evolution.knowledge.graphrag import (
    KnowledgeGraphRAG,
    build_seed_knowledge_graph,
)
from agi_evolution.knowledge.graphs import (
    InMemoryKnowledgeProvider,
    KnowledgeGraphProvider,
)
from agi_evolution.knowledge.hypotheses import (
    AggregateCandidate,
    HypothesisEngine,
    RoleDiscovery,
    candidate_by_combination,
    discover_flight_roles,
    enumerate_aggregate_candidates,
    score_aggregate,
    select_best_aggregate,
)
from agi_evolution.knowledge.understanding import TaskUnderstandingEngine

__all__ = [
    "FLIGHT_PRIMITIVE_SPECS",
    "AggregateCandidate",
    "candidate_by_combination",
    "discover_flight_roles",
    "missing_flight_primitives",
    "prepare_flight_graph",
    "resolve_flight_primitives",
    "enumerate_aggregate_candidates",
    "score_aggregate",
    "select_best_aggregate",
    "KnowledgeGraphRAG",
    "build_seed_knowledge_graph",
    "InMemoryKnowledgeProvider",
    "KnowledgeGraphProvider",
    "HypothesisEngine",
    "RoleDiscovery",
    "TaskUnderstandingEngine",
]
