"""[ru] Пакет поиска гипотез по графу знаний."""
"""[en] Knowledge graph hypothesis search package."""

from agi_evolution.knowledge.hypotheses.engine import (
    ALLOWED_NODE_TYPES,
    BFS_MAX_DEPTH,
    EDGE_RELEVANCE_THRESHOLD,
    EVALUATION_WEIGHTS,
    EXCLUDED_NAME_PATTERNS,
    MAX_NODES,
    NUM_CANDIDATES,
    HypothesisEngine,
    evaluate_combination,
    find_hypothesis,
    is_excluded_name,
)

__all__ = [
    "ALLOWED_NODE_TYPES",
    "BFS_MAX_DEPTH",
    "EDGE_RELEVANCE_THRESHOLD",
    "EVALUATION_WEIGHTS",
    "EXCLUDED_NAME_PATTERNS",
    "MAX_NODES",
    "NUM_CANDIDATES",
    "HypothesisEngine",
    "evaluate_combination",
    "find_hypothesis",
    "is_excluded_name",
]
