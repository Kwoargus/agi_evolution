# tests/integration/test_knowledge_graph_repository.py
"""
[ru] Интеграционный тест PostgreSQL-хранилища графа знаний, гипотез и
трассировок их поиска. Используется одноразовая схема, живая схема не
затрагивается.
[en] PostgreSQL integration test for the knowledge graph repository:
graph, hypotheses and hypothesis-search traces. Uses a disposable schema.

Run with:
    python3 -m unittest tests.integration.test_knowledge_graph_repository -v

Connection settings come from ``AGI_DB_DSN`` or ``AGI_DB_*``. Skipped when
PostgreSQL is unavailable.
"""

from __future__ import annotations

import os
import unittest
import uuid

from agi_evolution.domain.entities.knowledge_hypothesis import (
    HypothesisStatus,
)
from agi_evolution.infrastructure.repositories.knowledge_graph_repository import (
    PostgresKnowledgeGraphRepository,
)
from agi_evolution.knowledge.graphrag import build_seed_knowledge_graph
from agi_evolution.knowledge.hypotheses import HypothesisEngine

TASK = "Разработать устройство для управляемого перемещения человека по воздуху."


class PostgresKnowledgeGraphRepositoryTests(unittest.TestCase):
    repo: PostgresKnowledgeGraphRepository
    schema: str

    @classmethod
    def setUpClass(cls) -> None:
        try:
            import psycopg2  # noqa: F401
        except Exception as exc:  # pragma: no cover - environment dependent
            raise unittest.SkipTest(f"psycopg2 is not available: {exc}")

        cls.schema = f"agi_evolution_test_{uuid.uuid4().hex[:12]}"
        cls.repo = PostgresKnowledgeGraphRepository(
            os.environ.get("AGI_DB_DSN"),
            schema=cls.schema,
            host=os.environ.get("AGI_DB_HOST", "localhost"),
            port=int(os.environ.get("AGI_DB_PORT", "5432")),
            dbname=os.environ.get("AGI_DB_NAME", "postgres"),
            user=os.environ.get("AGI_DB_USER", "postgres"),
            password=os.environ.get("AGI_DB_PASSWORD", "postgres"),
        )
        try:
            cls.repo.ensure_schema()
        except Exception as exc:  # pragma: no cover - environment dependent
            cls._drop_schema()
            raise unittest.SkipTest(f"PostgreSQL is not available: {exc}")

    @classmethod
    def tearDownClass(cls) -> None:
        cls._drop_schema()

    @classmethod
    def _drop_schema(cls) -> None:
        repo = getattr(cls, "repo", None)
        schema = getattr(cls, "schema", None)
        if repo is None or not schema:
            return
        try:
            from psycopg2 import sql

            conn = repo.connect()
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(
                            sql.Identifier(schema)
                        )
                    )
                conn.commit()
            finally:
                conn.close()
        except Exception:
            pass
        finally:
            repo._conn = None

    def _graph_id(self, suffix: str) -> str:
        return f"{suffix}-{uuid.uuid4().hex[:8]}"

    def test_graph_roundtrip_and_hypothesis_reproducibility(self) -> None:
        graph_id = self._graph_id("seed")
        graph = build_seed_knowledge_graph()
        self.repo.save_graph(graph, graph_id=graph_id)

        loaded = self.repo.load_graph(graph_id)
        self.assertIsNotNone(loaded)
        self.assertEqual(len(loaded.nodes), len(graph.nodes))
        self.assertEqual(len(loaded.edges), len(graph.edges))
        wing = loaded.get_node("крыло")
        self.assertIsNotNone(wing)
        self.assertEqual(wing.node_type, "part")
        self.assertEqual(wing.description, graph.get_node("крыло").description)
        self.assertIn("подъёмная сила", wing.properties)
        self.assertEqual(
            loaded.get_edge_between("крыло", "фюзеляж").edge_type, "connected_to"
        )
        self.assertEqual(
            loaded.get_edge_between("крыло", "подъёмная сила").edge_type,
            "causes",
        )
        self.assertEqual(
            loaded.get_edge_between("поток воздуха", "подъёмная сила").edge_type,
            "causes",
        )
        self.assertEqual(
            loaded.get_edge_between(
                "управление движением", "устойчивость"
            ).edge_type,
            "depends_on",
        )
        self.assertEqual(loaded.statistics()["edge_types"], graph.statistics()["edge_types"])

        source_engine = HypothesisEngine(graph)
        source_hypothesis = source_engine.generate_hypothesis(TASK)
        loaded_engine = HypothesisEngine(loaded)
        loaded_hypothesis = loaded_engine.generate_hypothesis(TASK)
        self.assertIsNotNone(source_hypothesis)
        self.assertIsNotNone(loaded_hypothesis)
        self.assertEqual(loaded_hypothesis.id, source_hypothesis.id)
        self.assertAlmostEqual(
            loaded_hypothesis.predicted_score,
            source_hypothesis.predicted_score,
            places=9,
        )
        self.assertEqual(loaded_hypothesis.node_names(), source_hypothesis.node_names())

        self.repo.save_graph(graph, graph_id=graph_id)
        self.assertEqual(len(self.repo.load_graph(graph_id).nodes), len(graph.nodes))

    def test_hypotheses_traces_and_filters_roundtrip(self) -> None:
        graph_id = self._graph_id("hyp")
        graph = build_seed_knowledge_graph()
        engine = HypothesisEngine(graph)
        hypothesis = engine.generate_hypothesis(TASK)
        self.assertIsNotNone(hypothesis)

        self.repo.save_hypothesis(
            hypothesis,
            graph_id=graph_id,
            trace=engine.last_trace,
        )
        loaded = self.repo.load_hypothesis(hypothesis.id, graph_id=graph_id)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.id, hypothesis.id)
        self.assertAlmostEqual(loaded.predicted_score, hypothesis.predicted_score, places=9)
        self.assertEqual(loaded.node_names(), hypothesis.node_names())
        self.assertEqual(loaded.status, HypothesisStatus.PROPOSED)
        self.assertEqual(loaded.description, hypothesis.description)
        self.assertEqual(loaded.source_combination.id, hypothesis.source_combination.id)
        self.assertEqual(loaded.source_combination.node_names(), hypothesis.source_combination.node_names())
        self.assertEqual(
            loaded.metadata["components"],
            hypothesis.metadata["components"],
        )
        self.assertAlmostEqual(loaded.created_at, hypothesis.created_at, places=6)
        self.assertTrue(loaded.metadata["is_invention"])
        self.assertEqual(
            loaded.metadata["invented_device"]["name"], "аэроплан"
        )

        rejected = hypothesis.to_dict()
        rejected["id"] = "hyp-rejected"
        rejected["status"] = HypothesisStatus.REJECTED.value
        rejected["predicted_score"] = 0.1
        self.repo.record_hypothesis(rejected, graph_id=graph_id)

        listed = self.repo.list_hypotheses(graph_id)
        self.assertEqual(
            [item.id for item in listed],
            [hypothesis.id, "hyp-rejected"],
        )
        self.assertEqual(
            [item.id for item in self.repo.load_hypotheses(graph_id, limit=1)],
            [hypothesis.id],
        )
        rejected_only = self.repo.list_hypotheses(
            graph_id, status=HypothesisStatus.REJECTED
        )
        self.assertEqual([item.id for item in rejected_only], ["hyp-rejected"])
        self.assertIsNone(
            self.repo.load_hypothesis(hypothesis.id, graph_id="missing-graph")
        )

        traces = self.repo.load_traces(graph_id)
        self.assertEqual(len(traces), 1)
        self.assertEqual(traces[0]["hypothesis_id"], hypothesis.id)
        self.assertEqual(traces[0]["task"], TASK)
        self.assertTrue(traces[0]["found"])
        self.assertGreater(traces[0]["trace_id"], 0)
        self.assertAlmostEqual(
            traces[0]["score"], float(engine.last_trace["score"]), places=9
        )
        self.assertEqual(traces[0]["trace"]["anchor_name"], "фюзеляж")
        self.assertTrue(traces[0]["trace"]["is_invention"])
        self.assertEqual(
            traces[0]["trace"]["invented_device"]["name"], "аэроплан"
        )

        # [ru] Удаление графа очищает и гипотезы, и трассировки.
        # [en] Deleting the graph removes its hypotheses and traces too.
        self.assertTrue(self.repo.delete_graph(graph_id))
        self.assertIsNone(self.repo.load_graph(graph_id))
        self.assertEqual(self.repo.list_hypotheses(graph_id), [])
        self.assertEqual(self.repo.load_traces(graph_id), [])
        self.assertFalse(self.repo.delete_graph(graph_id))

    def test_delete_graph_removes_nodes_and_edges(self) -> None:
        graph_id = self._graph_id("temp")
        graph = build_seed_knowledge_graph()
        self.repo.save_graph(graph, graph_id=graph_id)
        self.assertIsNotNone(self.repo.load_graph(graph_id))

        self.assertTrue(self.repo.delete_graph(graph_id))
        self.assertIsNone(self.repo.load_graph(graph_id))
        self.assertFalse(self.repo.delete_graph(graph_id))


if __name__ == "__main__":
    unittest.main()
