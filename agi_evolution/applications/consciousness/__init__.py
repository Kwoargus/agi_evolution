# agi_evolution/applications/consciousness/__init__.py
"""
[ru] Прикладной слой подсистемы Сознания: сервисы, объединяющие чистую логику
мета-модели (cognition) с адаптерами хранения (infrastructure).

Слой applications — единственный, которому разрешено зависеть и от cognition, и
от infrastructure одновременно (правила в tests/architecture).
[en] Consciousness application layer: services that combine the pure meta-model
logic (cognition) with storage adapters (infrastructure).
"""

from agi_evolution.applications.consciousness.consciousness_repository import (
    ConsciousnessRepository,
    consciousness_graph_id,
)
from agi_evolution.applications.consciousness.principle_factory import (
    default_model_path,
    make_principle,
)

__all__ = [
    "ConsciousnessRepository",
    "consciousness_graph_id",
    "make_principle",
    "default_model_path",
]
