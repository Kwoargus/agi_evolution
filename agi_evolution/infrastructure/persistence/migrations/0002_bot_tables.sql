-- db/migrations/0002_bot_tables.sql
-- [ru] Таблицы нового стека Bot/Mind/Body. Не заменяют legacy genomes.
-- [en] Tables for the new Bot/Mind/Body stack. Legacy genomes are untouched.

CREATE TABLE IF NOT EXISTS agi_evolution.bot_genomes (
    genome_id uuid PRIMARY KEY,
    schema_version int NOT NULL,
    params jsonb NOT NULL DEFAULT '{}'::jsonb,
    reflex_rules jsonb NOT NULL DEFAULT '[]'::jsonb,
    instinct_patterns jsonb NOT NULL DEFAULT '[]'::jsonb,
    skills jsonb NOT NULL DEFAULT '[]'::jsonb,
    predictor jsonb NOT NULL DEFAULT '{}'::jsonb,
    lineage jsonb NOT NULL DEFAULT '{}'::jsonb,
    content_hash text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

-- [ru] Добавляем колонку в уже созданные схемы (миграция идемпотентна).
-- [en] Add the column to already-created schemas (the migration is idempotent).
ALTER TABLE agi_evolution.bot_genomes
    ADD COLUMN IF NOT EXISTS predictor jsonb NOT NULL DEFAULT '{}'::jsonb;

CREATE TABLE IF NOT EXISTS agi_evolution.bots (
    bot_id uuid PRIMARY KEY,
    full_name text NOT NULL,
    genome_id uuid NOT NULL REFERENCES agi_evolution.bot_genomes(genome_id),
    generation int NOT NULL DEFAULT 0,
    parent_a uuid NULL,
    parent_b uuid NULL,
    status text NOT NULL DEFAULT 'alive',
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS agi_evolution.bot_skills (
    skill_id text PRIMARY KEY,
    genome_id uuid NOT NULL REFERENCES agi_evolution.bot_genomes(genome_id) ON DELETE CASCADE,
    kind text NOT NULL,
    version int NOT NULL DEFAULT 1,
    architecture jsonb NOT NULL DEFAULT '{}'::jsonb,
    weights_ref text NULL,
    training jsonb NOT NULL DEFAULT '{}'::jsonb,
    hyperparams jsonb NOT NULL DEFAULT '{}'::jsonb,
    parent_skill_ids text[] NOT NULL DEFAULT '{}',
    origin_bot_id uuid NULL,
    stats jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS agi_evolution.bot_outcomes (
    id bigserial PRIMARY KEY,
    bot_id uuid NOT NULL REFERENCES agi_evolution.bots(bot_id) ON DELETE CASCADE,
    skill_id text NULL,
    rule_id text NULL,
    scenario text NULL,
    step int NULL,
    action text NOT NULL,
    success boolean NOT NULL,
    reward double precision NOT NULL DEFAULT 0,
    latency_ms double precision NOT NULL DEFAULT 0,
    context jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_bot_outcomes_bot_id
    ON agi_evolution.bot_outcomes (bot_id, id DESC);

CREATE INDEX IF NOT EXISTS idx_bot_skills_genome
    ON agi_evolution.bot_skills (genome_id, kind);

CREATE INDEX IF NOT EXISTS idx_bots_parents
    ON agi_evolution.bots (parent_a, parent_b);

CREATE INDEX IF NOT EXISTS idx_bot_genomes_hash
    ON agi_evolution.bot_genomes (content_hash);
