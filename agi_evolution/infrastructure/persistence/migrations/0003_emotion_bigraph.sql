-- db/migrations/0003_emotion_bigraph.sql
-- [ru] Двудольный граф «события -> эмоциональные реакции» (ЭР), обучающие
-- примеры и предиктор эмоций в геноме. Миграция аддитивная и идемпотентная.
-- [en] Bipartite "events -> emotional reactions (ER)" graph, training examples
-- and emotion predictor in the genome. The migration is additive/idempotent.

ALTER TABLE agi_evolution.bot_genomes
    ADD COLUMN IF NOT EXISTS emotion_predictor jsonb NOT NULL DEFAULT '{}'::jsonb;

CREATE TABLE IF NOT EXISTS agi_evolution.emotion_graph_nodes (
    graph_id text NOT NULL DEFAULT 'default',
    node_id text NOT NULL,
    node_type text NOT NULL,
    graph text NOT NULL DEFAULT '',
    name text NOT NULL,
    description text NOT NULL DEFAULT '',
    embedding jsonb NOT NULL DEFAULT '[]'::jsonb,
    properties jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (graph_id, node_id)
);

CREATE TABLE IF NOT EXISTS agi_evolution.emotion_graph_links (
    graph_id text NOT NULL DEFAULT 'default',
    link_id text NOT NULL,
    link_type text NOT NULL,
    source_id text NOT NULL,
    target_id text NOT NULL,
    description text NOT NULL DEFAULT '',
    embedding jsonb NOT NULL DEFAULT '[]'::jsonb,
    properties jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (graph_id, link_id)
);

CREATE TABLE IF NOT EXISTS agi_evolution.emotion_training_samples (
    sample_id bigserial PRIMARY KEY,
    graph_id text NOT NULL DEFAULT 'default',
    situation text NOT NULL,
    current_state text NOT NULL DEFAULT '',
    label text NOT NULL,
    input text NOT NULL,
    event_id text NULL,
    emotion_id text NULL,
    link_id text NULL,
    source text NOT NULL DEFAULT '',
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_emotion_graph_nodes_graph
    ON agi_evolution.emotion_graph_nodes (graph_id, node_type);

CREATE INDEX IF NOT EXISTS idx_emotion_graph_links_graph
    ON agi_evolution.emotion_graph_links (graph_id, link_type);

CREATE INDEX IF NOT EXISTS idx_emotion_graph_links_source
    ON agi_evolution.emotion_graph_links (graph_id, source_id);

CREATE INDEX IF NOT EXISTS idx_emotion_graph_links_target
    ON agi_evolution.emotion_graph_links (graph_id, target_id);

CREATE INDEX IF NOT EXISTS idx_emotion_training_samples_graph
    ON agi_evolution.emotion_training_samples (graph_id, source);
