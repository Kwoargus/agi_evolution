"""
[ru] Сохранение/загрузка Сознания (MetaModel) в таблицу agi_evolution.mental_models.

Таблица mental_models имеет поля:
    id            uuid
    name          varchar(100)
    model_type    varchar(30)
    properties    jsonb
    related_models uuid[]
    embedding     double precision[]
    created_at    timestamp
    sequence      text[]
    description   text
    metadata      jsonb
    updated_at    timestamp

Мы используем:
    id            — UUID сознания (стабильный per-bot)
    name          — "consciousness:<bot_id>"
    model_type    — "consciousness"
    properties    — полное состояние MetaModel.to_dict() (jsonb)
    sequence      — список последних событий (text[])
    embedding     — агрегированный вектор самооценки/эмоций (double precision[])
    description   — краткое текстовое описание состояния
    metadata      — {bot_id, step, version}

[en] Saving/loading Consciousness (MetaModel) to/from agi_evolution.mental_models.

The mental_models table has columns:
    id            uuid
    name          varchar(100)
    model_type    varchar(30)
    properties    jsonb
    related_models uuid[]
    embedding     double precision[]
    created_at    timestamp
    sequence      text[]
    description   text
    metadata      jsonb
    updated_at    timestamp

We use:
    id            — consciousness UUID (stable per-bot)
    name          — "consciousness:<bot_id>"
    model_type    — "consciousness"
    properties    — full MetaModel.to_dict() state (jsonb)
    sequence      — list of recent events (text[])
    embedding     — aggregated self-esteem/emotion vector (double precision[])
    description   — short textual state description
    metadata      — {bot_id, step, version}
"""

from __future__ import annotations

import json
import uuid
import time
import hashlib
from typing import Optional, List, Dict, Any

from agi_evolution.cognition.consciousness.metamodel import MetaModel


# ============================================================
# [ru] КОНФИГУРАЦИЯ БД
# [en] DB CONFIG
# ============================================================

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "postgres",
    "user": "postgres",
    "password": "postgres",
}

SCHEMA = "agi_evolution"
TABLE = "mental_models"


class ConsciousnessDB:
    """
    [ru] Класс для сохранения/загрузки MetaModel в/из БД.
    [en] Class for saving/loading MetaModel to/from the DB.
    """

    def __init__(self, conn_params: Optional[Dict[str, Any]] = None,
                 schema: str = SCHEMA):
        self.conn_params = conn_params or DB_CONFIG
        self.schema = schema
        self.table = TABLE

    def _get_connection(self):
        import psycopg2  # lazy: keep the adapter import-safe

        return psycopg2.connect(**self.conn_params)

    # ------------------------------------------------------------
    # [ru] ДЕТЕРМИНИРОВАННЫЙ UUID ДЛЯ БОТА
    # [en] DETERMINISTIC UUID FOR BOT
    # ------------------------------------------------------------
    @staticmethod
    def _bot_uuid(bot_id: str) -> str:
        """
        [ru] Детерминированный UUID на основе bot_id.
        [en] Deterministic UUID based on bot_id.
        """
        h = hashlib.md5(f"consciousness:{bot_id}".encode()).hexdigest()
        return str(uuid.UUID(h))

    # ------------------------------------------------------------
    # [ru] АГРЕГИРОВАННЫЙ ВЕКТОР ДЛЯ embedding
    # [en] AGGREGATED VECTOR FOR embedding
    # ------------------------------------------------------------
    @staticmethod
    def _build_embedding(mm: MetaModel) -> List[float]:
        """
        [ru] Строит компактный вектор (64 числа) из состояния сознания.
        Вектор пригоден для поиска похожих сознаний (cosine).
        [en] Builds a compact vector (64 numbers) from the consciousness state.
        The vector is suitable for finding similar consciousnesses (cosine).
        """
        import numpy as np  # lazy: keep the adapter import-safe

        emb = np.zeros(64)
        # [ru] 0: самооценка
        emb[0] = float(mm.self_model.self_esteem)
        # [ru] 1: текущая интенсивность
        # [en] 1: current intensity
        emb[1] = float(mm.current_intensity)
        # [ru] 2: текущая валентность
        # [en] 2: current valence
        emb[2] = float(mm.current_valence)
        # [ru] 3: количество целей (норм. к 10)
        # [en] 3: number of goals (normalized to 10)
        emb[3] = min(1.0, len(mm.self_model.get_active_goals()) / 10.0)
        # [ru] 4: количество опыта (норм. к 1000)
        # [en] 4: number of experiences (normalized to 1000)
        emb[4] = min(1.0, len(mm.self_model.experiences) / 1000.0)
        # [ru] 5: количество объектов в мире
        # [en] 5: number of objects in the world
        emb[5] = min(1.0, len(mm.world.objects) / 100.0)
        # [ru] 6: количество агентов в социуме
        # [en] 6: number of agents in the society
        emb[6] = min(1.0, len(mm.social.agents) / 50.0)
        # [ru] 7: количество союзников
        # [en] 7: number of allies
        emb[7] = min(1.0, len(mm.social.get_allies()) / 20.0)
        # [ru] 8-63: эмоциональные паттерны (усреднённые)
        # [en] 8-63: emotional patterns (averaged)
        patterns = mm.self_model.emotional_patterns
        for i, (emotion, data) in enumerate(list(patterns.items())[:56]):
            emb[8 + i] = float(data.get("avg_intensity", 0.0))
        # [ru] Нормализуем
        # [en] Normalize
        norm = np.linalg.norm(emb) + 1e-8
        return (emb / norm).tolist()

    # ------------------------------------------------------------
    # [ru] КРАТКОЕ ОПИСАНИЕ
    # [en] SHORT DESCRIPTION
    # ------------------------------------------------------------
    @staticmethod
    def _build_description(mm: MetaModel) -> str:
        state = mm.get_state()
        emotion = state.get("emotion", {})
        goals = state.get("goals", [])
        top_goal = goals[0]["goal"] if goals else "нет целей"
        return (
            f"Сознание бота {mm.bot_id}. "
            f"Эмоция: {emotion.get('type', 'neutral')} "
            f"({emotion.get('intensity', 0.0):.2f}). "
            f"Самооценка: {state.get('self_esteem', 0.5):.2f}. "
            f"Цель: {top_goal}. "
            f"Опыт: {state.get('experiences', 0)} записей."
        )

    # ------------------------------------------------------------
    # [ru] СОХРАНЕНИЕ
    # [en] SAVE
    # ------------------------------------------------------------
    def save(self, mm: MetaModel) -> bool:
        """
        [ru] Сохраняет сознание в БД (upsert по детерминированному UUID).
        [en] Saves consciousness to the DB (upsert by deterministic UUID).
        """
        try:
            conn = self._get_connection()
            cur = conn.cursor()

            model_id = self._bot_uuid(mm.bot_id)
            name = f"consciousness:{mm.bot_id}"[:100]
            model_type = "consciousness"

            # [ru] properties — полное состояние (jsonb)
            # [en] properties — full state (jsonb)
            properties_json = json.dumps(mm.to_dict(), ensure_ascii=False, default=str)

            # [ru] sequence — последние 50 событий (text[])
            # [en] sequence — last 50 events (text[])
            recent = mm.self_model.get_recent_experiences(50)
            seq_list = [
                f"{r.timestamp:.0f}|{r.event[:60]}|{r.action[:40]}|{'OK' if r.success else 'FAIL'}"
                for r in recent
            ]
            sequence_array = "{" + ",".join(f'"{self._escape(s)}"' for s in seq_list) + "}"

            # [ru] embedding — double precision[]
            # [en] embedding — double precision[]
            emb = self._build_embedding(mm)
            embedding_array = "{" + ",".join(str(float(x)) for x in emb) + "}"

            description = self._build_description(mm)

            # [ru] metadata — jsonb
            # [en] metadata — jsonb
            metadata_json = json.dumps({
                "bot_id": mm.bot_id,
                "step": mm.step,
                "version": 1,
                "saved_at": time.time(),
                "attention_focus": mm.attention_focus,
                "current_emotion": mm.current_emotion,
            }, ensure_ascii=False)

            cur.execute(f"""
                INSERT INTO {self.schema}.{self.table}
                    (id, name, model_type, properties, sequence, embedding,
                     description, metadata, created_at, updated_at)
                VALUES
                    (%s::uuid, %s, %s, %s::jsonb, %s::text[], %s::double precision[],
                     %s, %s::jsonb, NOW(), NOW())
                ON CONFLICT (id) DO UPDATE SET
                    name        = EXCLUDED.name,
                    model_type  = EXCLUDED.model_type,
                    properties  = EXCLUDED.properties,
                    sequence    = EXCLUDED.sequence,
                    embedding   = EXCLUDED.embedding,
                    description = EXCLUDED.description,
                    metadata    = EXCLUDED.metadata,
                    updated_at  = NOW()
            """, (
                model_id,
                name,
                model_type,
                properties_json,
                sequence_array,
                embedding_array,
                description,
                metadata_json,
            ))

            conn.commit()
            cur.close()
            conn.close()
            return True

        except Exception as e:
            print(f"[ru] ❌ Ошибка сохранения сознания {mm.bot_id}: {e}")
            print(f"[en] ❌ Error saving consciousness {mm.bot_id}: {e}")
            return False

    # ------------------------------------------------------------
    # [ru] ЗАГРУЗКА
    # [en] LOAD
    # ------------------------------------------------------------
    def load(self, bot_id: str) -> Optional[MetaModel]:
        """
        [ru] Загружает сознание бота по bot_id.
        [en] Loads the bot's consciousness by bot_id.
        """
        try:
            import psycopg2.extras  # lazy: keep the adapter import-safe

            conn = self._get_connection()
            cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

            model_id = self._bot_uuid(bot_id)
            cur.execute(f"""
                SELECT properties, metadata, description, updated_at
                FROM {self.schema}.{self.table}
                WHERE id = %s::uuid AND model_type = 'consciousness'
            """, (model_id,))

            row = cur.fetchone()
            cur.close()
            conn.close()

            if not row:
                return None

            props = row["properties"]
            if isinstance(props, str):
                props = json.loads(props)

            return MetaModel.from_dict(props)

        except Exception as e:
            print(f"[ru] ❌ Ошибка загрузки сознания {bot_id}: {e}")
            print(f"[en] ❌ Error loading consciousness {bot_id}: {e}")
            return None

    # ------------------------------------------------------------
    # [ru] СПИСОК ВСЕХ СОЗНАНИЙ
    # [en] LIST ALL CONSCIOUSNESSES
    # ------------------------------------------------------------
    def load_all(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        [ru] Возвращает список метаданных всех сохранённых сознаний.
        [en] Returns metadata of all saved consciousnesses.
        """
        try:
            import psycopg2.extras  # lazy: keep the adapter import-safe

            conn = self._get_connection()
            cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            cur.execute(f"""
                SELECT id, name, description, metadata, updated_at
                FROM {self.schema}.{self.table}
                WHERE model_type = 'consciousness'
                ORDER BY updated_at DESC
                LIMIT %s
            """, (limit,))
            rows = cur.fetchall()
            cur.close()
            conn.close()
            return [dict(r) for r in rows]
        except Exception as e:
            print(f"[ru] ❌ Ошибка загрузки списка сознаний: {e}")
            print(f"[en] ❌ Error loading consciousness list: {e}")
            return []

    # ------------------------------------------------------------
    # [ru] ПОИСК ПОХОЖИХ СОЗНАНИЙ (по embedding)
    # [en] FIND SIMILAR CONSCIOUSNESSES (by embedding)
    # ------------------------------------------------------------
    def find_similar(self, mm: MetaModel, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        [ru] Находит сознания с похожим эмоциональным/целевым профилем.
        Использует косинусное расстояние в PostgreSQL.
        [en] Finds consciousnesses with a similar emotional/goal profile.
        Uses cosine distance in PostgreSQL.
        """
        try:
            import psycopg2.extras  # lazy: keep the adapter import-safe

            conn = self._get_connection()
            cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

            emb = self._build_embedding(mm)
            emb_str = "{" + ",".join(str(float(x)) for x in emb) + "}"

            cur.execute(f"""
                SELECT id, name, description, metadata, updated_at,
                       1 - (embedding <=> %s::double precision[]) AS similarity
                FROM {self.schema}.{self.table}
                WHERE model_type = 'consciousness'
                  AND embedding IS NOT NULL
                  AND cardinality(embedding) > 0
                ORDER BY embedding <=> %s::double precision[]
                LIMIT %s
            """, (emb_str, emb_str, top_k))

            rows = cur.fetchall()
            cur.close()
            conn.close()
            return [dict(r) for r in rows]
        except Exception as e:
            print(f"[ru] ❌ Ошибка поиска похожих сознаний: {e}")
            print(f"[en] ❌ Error finding similar consciousnesses: {e}")
            return []

    # ------------------------------------------------------------
    # [ru] УТИЛИТЫ
    # [en] UTILITIES
    # ------------------------------------------------------------
    @staticmethod
    def _escape(s: str) -> str:
        """[ru] Экранирует строку для text[]. [en] Escapes a string for text[]."""
        return s.replace('\\', '\\\\').replace('"', '\\"')