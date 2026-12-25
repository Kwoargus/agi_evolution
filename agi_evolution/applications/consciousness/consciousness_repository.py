# agi_evolution/applications/consciousness/consciousness_repository.py
"""
[ru] Персистентность мета-модели сознания на графе знаний.

Сохраняет три подграфа сознания (Мир, Социум, Себя) в PostgreSQL через
``PostgresKnowledgeGraphRepository`` с отдельными ``graph_id``
``consciousness:<bot_id>:<подмодель>``. Тяжёлые зависимости (psycopg2)
импортируются лениво внутри адаптера.

[en] Persistence of the consciousness meta-model on the knowledge graph. Stores
the three subgraphs (World, Society, Self) in PostgreSQL via
``PostgresKnowledgeGraphRepository`` under ``consciousness:<bot_id>:<submodel>``
graph ids. Heavy dependencies are imported lazily.
"""

from __future__ import annotations

from typing import Optional

from agi_evolution.cognition.consciousness.metamodel.graph_model import (
    SUBMODELS,
    metamodel_from_graph,
    metamodel_to_graph,
)
from agi_evolution.cognition.consciousness.metamodel.meta_model import MetaModel
from agi_evolution.domain.entities.knowledge_graph import KnowledgeGraph


def consciousness_graph_id(bot_id: str, submodel: str) -> str:
    """[ru] Идентификатор подграфа сознания для бота и подмодели."""
    return f"consciousness:{bot_id}:{submodel}"


class ConsciousnessRepository:
    """
    [ru] Хранилище сознания поверх графа знаний (три подграфа на бота).
    [en] Consciousness store on top of the knowledge graph (three subgraphs per bot).
    """

    def __init__(
        self,
        dsn: Optional[str] = None,
        *,
        schema: str = "agi_evolution",
        host: str = "localhost",
        port: int = 5432,
        dbname: str = "postgres",
        user: str = "postgres",
        password: Optional[str] = None,
    ) -> None:
        from agi_evolution.infrastructure.repositories.knowledge_graph_repository import (
            PostgresKnowledgeGraphRepository,
        )

        self._graphs = PostgresKnowledgeGraphRepository(
            dsn,
            schema=schema,
            host=host,
            port=port,
            dbname=dbname,
            user=user,
            password=password,
        )

    def ensure_schema(self) -> None:
        self._graphs.ensure_schema()

    def save(self, metamodel: MetaModel) -> str:
        """[ru] Записать подмодели сознания в БД. Возвращает bot_id."""
        for submodel in SUBMODELS:
            graph = metamodel_to_graph(metamodel, only=(submodel,))
            self._graphs.save_graph(
                graph, graph_id=consciousness_graph_id(metamodel.bot_id, submodel)
            )
        return metamodel.bot_id

    def load(self, bot_id: str) -> Optional[MetaModel]:
        """[ru] Прочитать сознание бота из БД или None, если его нет."""
        combined = KnowledgeGraph()
        found = False
        for submodel in SUBMODELS:
            graph = self._graphs.load_graph(consciousness_graph_id(bot_id, submodel))
            if graph is None or not graph.nodes:
                continue
            found = True
            for node in graph.nodes.values():
                combined.add_node(node)
            for edge in graph.edges.values():
                combined.add_edge(edge, allow_missing=True)
        if not found:
            return None
        return metamodel_from_graph(combined, bot_id=bot_id)

    def delete(self, bot_id: str) -> bool:
        removed = False
        for submodel in SUBMODELS:
            removed = self._graphs.delete_graph(
                consciousness_graph_id(bot_id, submodel)
            ) or removed
        return removed

    def close(self) -> None:
        self._graphs.close()


__all__ = ["ConsciousnessRepository", "consciousness_graph_id"]
