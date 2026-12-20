# agi_evolution/infrastructure/repositories/bot_repository.py
"""
[ru] Хранилище ботов, геномов, скилов и исходов.
[en] Repository for bots, genomes, skills and outcomes.

The domain layer depends on the repository interface, not on psycopg2.
``InMemoryBotRepository`` is used in tests; ``PostgresBotRepository`` is the
production adapter. Schema DDL lives in
``agi_evolution/infrastructure/persistence/migrations/*.sql`` and is applied
as an ordered list of additive, idempotent migrations.
"""

from __future__ import annotations

import copy
import json
import os
import re
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from agi_evolution.domain.values.action import ActionResult
from agi_evolution.domain.entities.genome import BotGenome


MIGRATIONS_DIR = Path(__file__).resolve().parents[1] / "persistence" / "migrations"


def apply_schema_migrations(conn: Any, schema: str = "agi_evolution") -> None:
    """[ru] Создать схему и применить все SQL-миграции по порядку."""
    """[en] Create the schema and apply every SQL migration in sorted order."""
    from psycopg2 import sql

    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", schema) is None:
        raise ValueError(f"invalid PostgreSQL schema name: {schema!r}")
    with conn.cursor() as cur:
        cur.execute(
            sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(sql.Identifier(schema))
        )
        for sql_path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            ddl = sql_path.read_text(encoding="utf-8")
            if schema != "agi_evolution":
                ddl = ddl.replace("agi_evolution.", f"{schema}.")
            cur.execute(ddl)


class InMemoryBotRepository:
    """[ru] In-memory реализация для тестов и отладки."""
    """[en] In-memory implementation for tests and debugging."""

    def __init__(self) -> None:
        self.bots: Dict[str, Dict[str, Any]] = {}
        self.genomes: Dict[str, Dict[str, Any]] = {}
        self.skills: Dict[str, Dict[str, Any]] = {}
        self._outcomes: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

    def save_genome(self, genome: BotGenome) -> str:
        self.genomes[genome.genome_id] = copy.deepcopy(genome.to_dict())
        for spec in genome.get("skills", []):
            self.skills[spec["skill_id"]] = {
                "skill_id": spec["skill_id"],
                "genome_id": genome.genome_id,
                "kind": spec.get("kind"),
                "version": spec.get("version", 1),
                "parent_ids": list(spec.get("parent_ids", [])),
                "origin_bot_id": spec.get("origin_bot_id"),
                "spec": copy.deepcopy(spec),
                "stats": {},
            }
        return genome.genome_id

    def save_bot(self, bot: Any) -> str:
        self.save_genome(bot.genome)
        skills = []
        for skill in getattr(bot.mind, "skills", {}).values():
            snapshot = skill.snapshot()
            skills.append(snapshot)
            if snapshot["skill_id"] in self.skills:
                self.skills[snapshot["skill_id"]]["stats"] = copy.deepcopy(snapshot.get("stats", {}))
        self.bots[bot.bot_id] = {
            "identity": copy.deepcopy(bot.identity.to_dict()),
            "genome": copy.deepcopy(bot.genome.to_dict()),
            "skills": skills,
            "body": bot.body.status() if hasattr(bot.body, "status") else {},
            "saved_at": bot.step_index,
        }
        return bot.bot_id

    def load_bot(self, bot_id: str) -> Dict[str, Any]:
        if bot_id not in self.bots:
            raise KeyError(f"bot {bot_id!r} not found")
        return copy.deepcopy(self.bots[bot_id])

    def load_genome(self, genome_id: str) -> Dict[str, Any]:
        if genome_id not in self.genomes:
            raise KeyError(f"genome {genome_id!r} not found")
        return copy.deepcopy(self.genomes[genome_id])

    def log_outcome(
        self,
        bot_id: str,
        result: ActionResult,
        *,
        scenario: Optional[str] = None,
        step: Optional[int] = None,
    ) -> None:
        record = result.to_dict()
        record.update({"bot_id": bot_id, "scenario": scenario, "step": step})
        self._outcomes[bot_id].append(record)

    def outcomes(self, bot_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        return copy.deepcopy(self._outcomes.get(bot_id, [])[-max(0, int(limit)):])

    def list_bots(self) -> List[Dict[str, Any]]:
        return [
            {
                "bot_id": bot_id,
                "full_name": data["identity"].get("full_name"),
                "generation": data["identity"].get("generation", 0),
                "genome_id": data["identity"].get("genome_id"),
            }
            for bot_id, data in self.bots.items()
        ]

    def genealogy(self, bot_id: str) -> Dict[str, Any]:
        if bot_id not in self.bots:
            raise KeyError(f"bot {bot_id!r} not found")
        ancestors: List[Dict[str, Any]] = []
        frontier = [bot_id]
        seen = set()
        while frontier:
            current = frontier.pop(0)
            if current in seen or current not in self.bots:
                continue
            seen.add(current)
            identity = self.bots[current]["identity"]
            ancestors.append({
                "bot_id": current,
                "full_name": identity.get("full_name"),
                "generation": identity.get("generation", 0),
                "parent_a": identity.get("parent_a"),
                "parent_b": identity.get("parent_b"),
                "genome_id": identity.get("genome_id"),
            })
            for parent in (identity.get("parent_a"), identity.get("parent_b")):
                if parent:
                    frontier.append(parent)
        genome_id = self.bots[bot_id]["identity"].get("genome_id")
        skills = [
            copy.deepcopy(skill)
            for skill in self.skills.values()
            if skill.get("genome_id") == genome_id
        ]
        return {"bot": ancestors[0] if ancestors else None, "ancestors": ancestors, "skills": skills}


class PostgresBotRepository:
    """[ru] PostgreSQL-адаптер. Соединение создаётся лениво."""
    """[en] PostgreSQL adapter. Connection is created lazily."""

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
        self.dsn = dsn or os.environ.get("AGI_DB_DSN")
        self.schema = schema
        self.host = host
        self.port = port
        self.dbname = dbname
        self.user = user
        self.password = password if password is not None else os.environ.get("AGI_DB_PASSWORD", "postgres")
        self._conn = None

    # ------------------------------------------------------------------ connect
    def connect(self):
        if self._conn is not None and getattr(self._conn, "closed", 0) == 0:
            return self._conn
        import psycopg2  # local import: domain import must not require the driver

        if self.dsn:
            self._conn = psycopg2.connect(self.dsn)
        else:
            self._conn = psycopg2.connect(
                host=self.host,
                port=self.port,
                dbname=self.dbname,
                user=self.user,
                password=self.password,
            )
        self._conn.autocommit = False
        return self._conn

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def ensure_schema(self) -> None:
        """Create the configured schema and apply the additive DDL migrations.

        Migration files are written against the default ``agi_evolution``
        schema. For disposable test schemas the qualified table names are
        rewritten to ``self.schema``. The schema name is validated as a plain
        SQL identifier before interpolation.
        """
        conn = self.connect()
        try:
            apply_schema_migrations(conn, self.schema)
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    # -------------------------------------------------------------------- save
    def save_genome(self, genome: BotGenome, *, cur=None) -> str:
        from psycopg2.extras import Json

        payload = genome.to_dict()
        own = cur is None
        if own:
            conn = self.connect()
            cur = conn.cursor()
        try:
            cur.execute(
                f"""
                INSERT INTO {self.schema}.bot_genomes
                    (genome_id, schema_version, params, reflex_rules, instinct_patterns,
                     skills, predictor, emotion_predictor, lineage, content_hash)
                VALUES (%s::uuid, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb, %s)
                ON CONFLICT (genome_id) DO UPDATE SET
                    schema_version = EXCLUDED.schema_version,
                    params = EXCLUDED.params,
                    reflex_rules = EXCLUDED.reflex_rules,
                    instinct_patterns = EXCLUDED.instinct_patterns,
                    skills = EXCLUDED.skills,
                    predictor = EXCLUDED.predictor,
                    emotion_predictor = EXCLUDED.emotion_predictor,
                    lineage = EXCLUDED.lineage,
                    content_hash = EXCLUDED.content_hash
                """,
                (
                    genome.genome_id,
                    genome.schema_version,
                    Json(payload["params"]),
                    Json(payload["reflex_rules"]),
                    Json(payload["instinct_patterns"]),
                    Json(payload["skills"]),
                    Json(payload["predictor"]),
                    Json(payload.get("emotion_predictor") or {}),
                    Json(payload["lineage"]),
                    genome.content_hash(),
                ),
            )
            if own:
                conn.commit()
            return genome.genome_id
        except Exception:
            if own:
                conn.rollback()
            raise
        finally:
            if own:
                cur.close()

    def save_bot(self, bot: Any) -> str:
        from psycopg2.extras import Json

        conn = self.connect()
        try:
            with conn.cursor() as cur:
                self.save_genome(bot.genome, cur=cur)
                for spec in bot.genome.get("skills", []):
                    cur.execute(
                        f"""
                        INSERT INTO {self.schema}.bot_skills
                            (skill_id, genome_id, kind, version, architecture, weights_ref,
                             training, hyperparams, parent_skill_ids, origin_bot_id, stats)
                        VALUES (%s, %s::uuid, %s, %s, %s::jsonb, %s, %s::jsonb, %s::jsonb, %s, %s, %s::jsonb)
                        ON CONFLICT (skill_id) DO UPDATE SET
                            version = EXCLUDED.version,
                            architecture = EXCLUDED.architecture,
                            weights_ref = EXCLUDED.weights_ref,
                            training = EXCLUDED.training,
                            hyperparams = EXCLUDED.hyperparams,
                            parent_skill_ids = EXCLUDED.parent_skill_ids,
                            origin_bot_id = EXCLUDED.origin_bot_id,
                            stats = EXCLUDED.stats
                        """,
                        (
                            spec["skill_id"],
                            bot.genome.genome_id,
                            spec.get("kind"),
                            spec.get("version", 1),
                            Json(spec.get("architecture") or {}),
                            spec.get("weights_ref"),
                            Json(spec.get("training") or {}),
                            Json(spec.get("hyperparams") or {}),
                            list(spec.get("parent_ids") or []),
                            spec.get("origin_bot_id"),
                            Json(
                                bot.mind.skills[spec["skill_id"]].snapshot().get("stats", {})
                                if spec.get("skill_id") in getattr(bot.mind, "skills", {})
                                else {}
                            ),
                        ),
                    )
                identity = bot.identity
                cur.execute(
                    f"""
                    INSERT INTO {self.schema}.bots
                        (bot_id, full_name, genome_id, generation, parent_a, parent_b, status, created_at)
                    VALUES (%s::uuid, %s, %s::uuid, %s, %s, %s, %s, COALESCE(%s::timestamptz, now()))
                    ON CONFLICT (bot_id) DO UPDATE SET
                        full_name = EXCLUDED.full_name,
                        genome_id = EXCLUDED.genome_id,
                        generation = EXCLUDED.generation,
                        parent_a = EXCLUDED.parent_a,
                        parent_b = EXCLUDED.parent_b,
                        status = EXCLUDED.status
                    """,
                    (
                        identity.bot_id,
                        identity.full_name,
                        bot.genome.genome_id,
                        identity.generation,
                        identity.parent_a,
                        identity.parent_b,
                        "alive" if bot.alive else "dead",
                        identity.created_at,
                    ),
                )
            conn.commit()
            return bot.bot_id
        except Exception:
            conn.rollback()
            raise

    # -------------------------------------------------------------------- load
    def load_bot(self, bot_id: str) -> Dict[str, Any]:
        from psycopg2.extras import RealDictCursor

        conn = self.connect()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                f"""
                SELECT b.bot_id, b.full_name, b.genome_id, b.generation, b.parent_a, b.parent_b,
                       b.status, b.created_at,
                       g.schema_version, g.params, g.reflex_rules, g.instinct_patterns,
                       g.skills, g.predictor, g.emotion_predictor, g.lineage, g.content_hash
                FROM {self.schema}.bots b
                JOIN {self.schema}.bot_genomes g ON g.genome_id = b.genome_id
                WHERE b.bot_id = %s
                """,
                (bot_id,),
            )
            row = cur.fetchone()
            if row is None:
                raise KeyError(f"bot {bot_id!r} not found")
            cur.execute(
                f"""
                SELECT skill_id, kind, version, architecture, weights_ref, training,
                       hyperparams, parent_skill_ids, origin_bot_id, stats
                FROM {self.schema}.bot_skills
                WHERE genome_id = %s
                ORDER BY kind, version
                """,
                (row["genome_id"],),
            )
            skills = [dict(skill) for skill in cur.fetchall()]
        for skill in skills:
            skill["parent_ids"] = skill.pop("parent_skill_ids", [])
            skill["stats"] = skill.pop("stats", {})
        return {
            "identity": {
                "bot_id": str(row["bot_id"]),
                "full_name": row["full_name"],
                "generation": row["generation"],
                "parent_a": str(row["parent_a"]) if row["parent_a"] else None,
                "parent_b": str(row["parent_b"]) if row["parent_b"] else None,
                "genome_id": str(row["genome_id"]),
                "created_at": row["created_at"].isoformat() if row["created_at"] else None,
            },
            "genome": {
                "schema_version": row["schema_version"],
                "genome_id": str(row["genome_id"]),
                "params": row["params"],
                "reflex_rules": row["reflex_rules"],
                "instinct_patterns": row["instinct_patterns"],
                "skills": row["skills"],
                "predictor": row["predictor"] or {},
                "emotion_predictor": row["emotion_predictor"] or {},
                "lineage": row["lineage"],
            },
            "skills": skills,
        }

    def load_genome(self, genome_id: str) -> Dict[str, Any]:
        from psycopg2.extras import RealDictCursor

        conn = self.connect()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                f"SELECT * FROM {self.schema}.bot_genomes WHERE genome_id = %s",
                (genome_id,),
            )
            row = cur.fetchone()
            if row is None:
                raise KeyError(f"genome {genome_id!r} not found")
            return dict(row)

    # ----------------------------------------------------------------- outcome
    def log_outcome(
        self,
        bot_id: str,
        result: ActionResult,
        *,
        scenario: Optional[str] = None,
        step: Optional[int] = None,
    ) -> None:
        from psycopg2.extras import Json

        conn = self.connect()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    f"""
                    INSERT INTO {self.schema}.bot_outcomes
                        (bot_id, skill_id, rule_id, scenario, step, action, success,
                         reward, latency_ms, context)
                    VALUES (%s::uuid, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
                    """,
                    (
                        bot_id,
                        result.skill_id,
                        result.rule_id,
                        scenario,
                        step,
                        result.action.kind,
                        bool(result.success),
                        float(result.reward),
                        float(result.latency_ms),
                        Json({"effects": result.effects, "reason": result.reason}),
                    ),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    def outcomes(self, bot_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        from psycopg2.extras import RealDictCursor

        conn = self.connect()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                f"""
                SELECT * FROM {self.schema}.bot_outcomes
                WHERE bot_id = %s ORDER BY id DESC LIMIT %s
                """,
                (bot_id, int(limit)),
            )
            return [dict(row) for row in cur.fetchall()]

    # --------------------------------------------------------------- genealogy
    def genealogy(self, bot_id: str) -> Dict[str, Any]:
        from psycopg2.extras import RealDictCursor

        conn = self.connect()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                f"""
                WITH RECURSIVE ancestors AS (
                    SELECT bot_id, full_name, generation, parent_a, parent_b, genome_id, 0 AS depth
                    FROM {self.schema}.bots WHERE bot_id = %s
                    UNION ALL
                    SELECT b.bot_id, b.full_name, b.generation, b.parent_a, b.parent_b, b.genome_id, a.depth + 1
                    FROM {self.schema}.bots b
                    JOIN ancestors a ON b.bot_id = a.parent_a OR b.bot_id = a.parent_b
                )
                SELECT * FROM ancestors ORDER BY depth, bot_id
                """,
                (bot_id,),
            )
            ancestors = [dict(row) for row in cur.fetchall()]
            if not ancestors:
                raise KeyError(f"bot {bot_id!r} not found")
            genome_id = ancestors[0]["genome_id"]
            cur.execute(
                f"""
                WITH RECURSIVE lineage AS (
                    SELECT skill_id, kind, parent_skill_ids, origin_bot_id, 0 AS depth
                    FROM {self.schema}.bot_skills WHERE genome_id = %s
                    UNION ALL
                    SELECT s.skill_id, s.kind, s.parent_skill_ids, s.origin_bot_id, l.depth + 1
                    FROM {self.schema}.bot_skills s
                    JOIN lineage l ON s.skill_id = ANY(l.parent_skill_ids)
                )
                SELECT * FROM lineage ORDER BY depth, skill_id
                """,
                (genome_id,),
            )
            skills = [dict(row) for row in cur.fetchall()]
        for item in ancestors + skills:
            for key, value in list(item.items()):
                if hasattr(value, "isoformat"):
                    item[key] = value.isoformat()
                elif hasattr(value, "hex"):
                    item[key] = str(value)
        return {"bot": ancestors[0], "ancestors": ancestors, "skills": skills}
