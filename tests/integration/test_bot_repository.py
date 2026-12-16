# tests/integration/test_bot_repository.py
"""
[ru] Интеграционный тест PostgreSQL-репозитория в одноразовой схеме.
[en] PostgreSQL repository integration test in a disposable schema.

The test never touches the live ``agi_evolution`` schema. It creates a unique
schema, applies ``0002_bot_tables.sql`` there, exercises the repository and
drops the schema afterwards.

Run with:
    python3 -m unittest tests.integration.test_bot_repository -v

Connection settings come from ``AGI_DB_DSN`` or the usual ``AGI_DB_*``
environment variables. If PostgreSQL is unavailable the test is skipped.
"""

from __future__ import annotations

import os
import unittest
import uuid

from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.entities.predictor import random_predictor
from agi_evolution.domain.values.action import Action, ActionResult
from agi_evolution.infrastructure.repositories.bot_repository import (
    PostgresBotRepository,
)
from agi_evolution.runtime.agent import Bot, BotConfig
from agi_evolution.runtime.embodiment import GridBody


class PostgresBotRepositoryTests(unittest.TestCase):
    repo: PostgresBotRepository
    schema: str

    @classmethod
    def setUpClass(cls) -> None:
        try:
            import psycopg2  # noqa: F401
        except Exception as exc:  # pragma: no cover - environment dependent
            raise unittest.SkipTest(f"psycopg2 is not available: {exc}")

        cls.schema = f"agi_evolution_test_{uuid.uuid4().hex[:12]}"
        cls.repo = PostgresBotRepository(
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

    def test_save_load_outcomes_and_genealogy(self) -> None:
        repo = self.repo
        genome = BotGenome.default()
        trained = random_predictor(hidden=[5, 4], seed=7)
        genome.predictor = trained.to_dict()
        bot = Bot(
            genome,
            GridBody(seed=3),
            repository=repo,
            config=BotConfig(save_outcomes=False),
        )
        bot.save()

        loaded = Bot.load(bot.bot_id, repo, body=GridBody(seed=3))
        self.assertEqual(loaded.full_name, bot.full_name)
        self.assertEqual(loaded.genome.content_hash(), bot.genome.content_hash())
        self.assertEqual(loaded.genome.predictor, bot.genome.predictor)
        self.assertEqual(loaded.genome.predictor["weights"], trained.weights)
        self.assertEqual(len(loaded.mind.skills), len(bot.mind.skills))

        loaded_genome = repo.load_genome(bot.genome.genome_id)
        self.assertEqual(loaded_genome["predictor"], genome.predictor)

        skill_id = next(iter(bot.mind.skills))
        result = ActionResult(
            action=Action("wait"),
            success=True,
            reward=1.25,
            reason="integration",
            skill_id=skill_id,
            rule_id="test-rule",
            effects={"ok": True},
        )
        repo.log_outcome(
            bot.bot_id,
            result,
            scenario="integration",
            step=0,
        )

        outcomes = repo.outcomes(bot.bot_id)
        self.assertEqual(len(outcomes), 1)
        self.assertEqual(outcomes[0]["action"], "wait")
        self.assertEqual(outcomes[0]["scenario"], "integration")
        self.assertTrue(outcomes[0]["success"])

        genealogy = repo.genealogy(bot.bot_id)
        self.assertEqual(genealogy["bot"]["bot_id"], bot.bot_id)
        self.assertEqual(genealogy["bot"]["genome_id"], bot.genome.genome_id)
        self.assertTrue(
            any(skill["skill_id"] == skill_id for skill in genealogy["skills"])
        )

    def test_ensure_schema_is_idempotent(self) -> None:
        self.repo.ensure_schema()
        self.repo.ensure_schema()

    def test_ensure_schema_adds_predictor_to_existing_table(self) -> None:
        from psycopg2 import sql

        schema = f"agi_evolution_test_old_{uuid.uuid4().hex[:12]}"
        repo = PostgresBotRepository(
            self.repo.dsn,
            schema=schema,
            host=self.repo.host,
            port=self.repo.port,
            dbname=self.repo.dbname,
            user=self.repo.user,
            password=self.repo.password,
        )
        conn = repo.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema))
                )
                cur.execute(
                    sql.SQL(
                        """
                        CREATE TABLE {}.bot_genomes (
                            genome_id uuid PRIMARY KEY,
                            schema_version int NOT NULL,
                            params jsonb NOT NULL DEFAULT '{{}}'::jsonb,
                            reflex_rules jsonb NOT NULL DEFAULT '[]'::jsonb,
                            instinct_patterns jsonb NOT NULL DEFAULT '[]'::jsonb,
                            skills jsonb NOT NULL DEFAULT '[]'::jsonb,
                            lineage jsonb NOT NULL DEFAULT '{{}}'::jsonb,
                            content_hash text NOT NULL,
                            created_at timestamptz NOT NULL DEFAULT now(),
                            updated_at timestamptz NOT NULL DEFAULT now()
                        )
                        """
                    ).format(sql.Identifier(schema))
                )
            conn.commit()
            repo.ensure_schema()
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT 1 FROM information_schema.columns
                    WHERE table_schema = %s
                      AND table_name = 'bot_genomes'
                      AND column_name = 'predictor'
                    """,
                    (schema,),
                )
                self.assertIsNotNone(cur.fetchone())
        finally:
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
                repo._conn = None


if __name__ == "__main__":
    unittest.main()
