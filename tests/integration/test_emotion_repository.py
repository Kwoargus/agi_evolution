# tests/integration/test_emotion_repository.py
"""
[ru] Интеграционный тест PostgreSQL-хранилищ подсистемы эмоций: двудольного
графа «события -> эмоциональные реакции», обучающих примеров и предиктора
эмоций в геноме бота. Используется одноразовая схема, живая схема не
затрагивается.
[en] PostgreSQL integration test for the emotion subsystem repositories: the
event -> emotional reaction bigraph, training samples and the emotion
predictor in the bot genome. Uses a disposable schema.

Run with:
    python3 -m unittest tests.integration.test_emotion_repository -v

Connection settings come from ``AGI_DB_DSN`` or ``AGI_DB_*``. Skipped when
PostgreSQL is unavailable.
"""

from __future__ import annotations

import os
import unittest
import uuid

from agi_evolution.applications.evolution.emotion_evolution import (
    attach_emotion_predictor,
)
from agi_evolution.domain.entities.emotion_predictor import random_emotion_predictor
from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.infrastructure.repositories.bot_repository import (
    PostgresBotRepository,
)
from agi_evolution.infrastructure.repositories.emotion_graph_repository import (
    PostgresEmotionGraphRepository,
)
from agi_evolution.knowledge.emotions.graphrag import build_seed_emotion_graph
from agi_evolution.runtime.agent import Bot, BotConfig
from agi_evolution.runtime.embodiment import GridBody


class PostgresEmotionRepositoryTests(unittest.TestCase):
    repo: PostgresEmotionGraphRepository
    schema: str

    @classmethod
    def setUpClass(cls) -> None:
        try:
            import psycopg2  # noqa: F401
        except Exception as exc:  # pragma: no cover - environment dependent
            raise unittest.SkipTest(f"psycopg2 is not available: {exc}")

        cls.schema = f"agi_evolution_test_{uuid.uuid4().hex[:12]}"
        cls.repo = PostgresEmotionGraphRepository(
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

    def test_graph_and_training_samples_roundtrip(self) -> None:
        graph = build_seed_emotion_graph()
        samples = graph.training_samples()
        self.repo.save_graph(graph, graph_id="seed")

        loaded = self.repo.load_graph("seed")
        self.assertIsNotNone(loaded)
        self.assertEqual(len(loaded.events()), len(graph.events()))
        self.assertEqual(len(loaded.emotions()), len(graph.emotions()))
        self.assertEqual(len(loaded.links), len(graph.links))
        self.assertEqual(
            [item["action_kind"] for item in loaded.actions_for_emotion("жалость")],
            [item["action_kind"] for item in graph.actions_for_emotion("жалость")],
        )
        self.assertEqual(
            [item["action_kind"] for item in loaded.actions_for_emotion("радость")],
            [item["action_kind"] for item in graph.actions_for_emotion("радость")],
        )
        matches = loaded.search_nodes("раненым соплеменником", graph="event", limit=3)
        self.assertTrue(matches)
        self.assertIn("ранен", matches[0][0].name)
        link_matches = loaded.search_links(
            "поделиться едой", link_type="emotion_action", limit=3
        )
        self.assertTrue(link_matches)

        stored = self.repo.load_training_samples("seed")
        self.assertEqual(len(stored), len(samples))
        self.assertEqual(self.repo.training_pairs("seed")[0], (samples[0]["input"], "жалость"))
        self.assertTrue(
            any(
                item["situation"] == "встреча с раненым соплеменником"
                and item["current_state"] == "страх"
                and item["label"] == "жалость"
                for item in stored
            )
        )
        self.assertTrue(
            all(item["label"] for item in stored),
            "every training sample must retain its emotional reaction",
        )

        self.repo.save_training_samples(samples[:2], graph_id="seed")
        self.assertEqual(len(self.repo.load_training_samples("seed")), 2)
        self.repo.save_graph(graph, graph_id="seed")
        self.assertEqual(len(self.repo.load_training_samples("seed")), len(samples))

    def test_delete_graph_removes_nodes_links_and_samples(self) -> None:
        graph = build_seed_emotion_graph()
        self.repo.save_graph(graph, graph_id="temp")
        self.assertIsNotNone(self.repo.load_graph("temp"))

        self.assertTrue(self.repo.delete_graph("temp"))

        self.assertIsNone(self.repo.load_graph("temp"))
        self.assertEqual(self.repo.load_training_samples("temp"), [])
        self.assertFalse(self.repo.delete_graph("temp"))

    def test_bot_repository_persists_emotion_predictor(self) -> None:
        bot_repo = PostgresBotRepository(
            self.repo.dsn,
            schema=self.schema,
            host=self.repo.host,
            port=self.repo.port,
            dbname=self.repo.dbname,
            user=self.repo.user,
            password=self.repo.password,
        )
        self.repo.ensure_schema()
        try:
            genome = BotGenome.default()
            predictor = random_emotion_predictor(hidden=[4], seed=11)
            attach_emotion_predictor(
                genome, predictor, fitness=1.25, examples=4
            )
            bot = Bot(
                genome,
                GridBody(seed=3),
                repository=bot_repo,
                config=BotConfig(save_outcomes=False),
            )
            bot.save()

            loaded = Bot.load(bot.bot_id, bot_repo, body=GridBody(seed=3))
            self.assertEqual(loaded.genome.emotion_predictor, genome.emotion_predictor)
            restored = loaded.genome.emotion_predictor
            self.assertEqual(restored["layers"], predictor.layers)
            self.assertEqual(restored["weights"], predictor.weights)
            self.assertEqual(restored["actions"], predictor.actions)
            emotion_spec = next(
                spec for spec in loaded.genome.skills if spec["kind"] == "emotion"
            )
            self.assertTrue(emotion_spec.get("enabled", True))
            self.assertEqual(emotion_spec["training"]["examples"], 4)
            loaded_genome = bot_repo.load_genome(genome.genome_id)
            self.assertEqual(
                loaded_genome["emotion_predictor"], genome.emotion_predictor
            )
        finally:
            bot_repo.close()


if __name__ == "__main__":
    unittest.main()
