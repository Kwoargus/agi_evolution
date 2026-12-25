# tests/integration/test_consciousness_repository.py
"""
[ru] Интеграционный тест персистентности сознания в одноразовой схеме.

Проверяет round-trip «записать опыт/цели/доверие → сохранить → загрузить →
восстановить» через ``ConsciousnessRepository`` (три подграфа на бота).
Живую схему ``agi_evolution`` не трогает: создаёт уникальную схему и удаляет её.

Run with:
    python3 -m unittest tests.integration.test_consciousness_repository -v

[en] Consciousness persistence integration test in a disposable schema. Verifies
the record -> save -> load -> restore round-trip via ``ConsciousnessRepository``
(three subgraphs per bot). It never touches the live schema.
"""

from __future__ import annotations

import os
import unittest
import uuid

from agi_evolution.applications.consciousness.consciousness_repository import (
    ConsciousnessRepository,
)
from agi_evolution.cognition.consciousness.metamodel import MetaModel


def build_metamodel(bot_id: str) -> MetaModel:
    mm = MetaModel(bot_id=bot_id)
    mm.world.add_law("Хищник нападает — встреча опасна.")
    mm.world.learn_causal_rule("predator", "подойти", "напал", 0.9)
    mm.social.observe_agent("kin-1", health=30, role="kin")
    mm.social.record_interaction("kin-1", "share_food", success=True)
    mm.set_goal_from_principle({"health": 25, "food_reserve": 0})
    mm.reflect(event="помог раненому", action="помочь",
               consequences="kin healed", success=True)
    return mm


class ConsciousnessRepositoryTests(unittest.TestCase):
    repo: ConsciousnessRepository
    schema: str
    bot_id: str

    @classmethod
    def setUpClass(cls) -> None:
        try:
            import psycopg2  # noqa: F401
        except Exception as exc:  # pragma: no cover - environment dependent
            raise unittest.SkipTest(f"psycopg2 is not available: {exc}")

        cls.schema = f"agi_evolution_test_{uuid.uuid4().hex[:12]}"
        cls.repo = ConsciousnessRepository(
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
        cls.bot_id = f"bot-{uuid.uuid4().hex[:8]}"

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

            conn = repo._graphs.connect()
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
            repo._graphs._conn = None

    def test_save_load_delete_round_trip(self) -> None:
        mm = build_metamodel(self.bot_id)
        self.repo.save(mm)

        loaded = self.repo.load(self.bot_id)
        assert loaded is not None
        self.assertEqual(loaded.bot_id, self.bot_id)
        self.assertEqual(loaded.world.laws, mm.world.laws)
        self.assertIn(("predator", "подойти"), loaded.world.causal_rules)
        self.assertEqual(set(loaded.social.agents), {"kin-1"})
        self.assertAlmostEqual(
            loaded.social.get_trust("kin-1"),
            mm.social.get_trust("kin-1"),
            places=6,
        )
        self.assertAlmostEqual(
            loaded.self_model.self_esteem,
            mm.self_model.self_esteem,
            places=6,
        )
        self.assertEqual(
            {g["goal"] for g in loaded.self_model.goals},
            {g["goal"] for g in mm.self_model.goals},
        )
        self.assertEqual(
            len(loaded.self_model.experiences),
            len(mm.self_model.experiences),
        )

        self.repo.delete(self.bot_id)
        self.assertIsNone(self.repo.load(self.bot_id))


if __name__ == "__main__":
    unittest.main()
