-- db/migrations/0004_knowledge_thinking.sql
-- [ru] Граф знаний, гипотезы и трассировка поиска гипотез для подсистемы
-- мышления. Миграция аддитивная и идемпотентная, live-схему не меняет
-- (только добавляет новые таблицы).
-- [en] Knowledge graph, hypotheses and hypothesis-search traces for the
-- thinking subsystem. Additive/idempotent migration; it only adds new tables.

CREATE TABLE IF NOT EXISTS agi_evolution.knowledge_graph_nodes (
    graph_id text NOT NULL DEFAULT 'default',
    node_id text NOT NULL,
    name text NOT NULL,
    node_type text NOT NULL DEFAULT 'concept',
    description text NOT NULL DEFAULT '',
    properties jsonb NOT NULL DEFAULT '[]'::jsonb,
    embedding jsonb NOT NULL DEFAULT '[]'::jsonb,
    parameters jsonb NOT NULL DEFAULT '{}'::jsonb,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (graph_id, node_id)
);

CREATE TABLE IF NOT EXISTS agi_evolution.knowledge_graph_edges (
    graph_id text NOT NULL DEFAULT 'default',
    edge_id text NOT NULL,
    source_id text NOT NULL,
    target_id text NOT NULL,
    edge_type text NOT NULL DEFAULT 'related_to',
    weight double precision NOT NULL DEFAULT 0.5,
    description text NOT NULL DEFAULT '',
    embedding jsonb NOT NULL DEFAULT '[]'::jsonb,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (graph_id, edge_id)
);

CREATE TABLE IF NOT EXISTS agi_evolution.knowledge_hypotheses (
    graph_id text NOT NULL DEFAULT 'default',
    hypothesis_id text NOT NULL,
    combination_id text NOT NULL DEFAULT '',
    task_description text NOT NULL DEFAULT '',
    node_ids jsonb NOT NULL DEFAULT '[]'::jsonb,
    description text NOT NULL DEFAULT '',
    modifications jsonb NOT NULL DEFAULT '[]'::jsonb,
    predicted_score double precision NOT NULL DEFAULT 0.0,
    actual_score double precision NOT NULL DEFAULT 0.0,
    status text NOT NULL DEFAULT 'proposed',
    combination jsonb NOT NULL DEFAULT '{}'::jsonb,
    embedding jsonb NOT NULL DEFAULT '[]'::jsonb,
    test_results jsonb NOT NULL DEFAULT '[]'::jsonb,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    hypothesis_created_at double precision NOT NULL DEFAULT 0.0,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (graph_id, hypothesis_id)
);

CREATE TABLE IF NOT EXISTS agi_evolution.knowledge_thinking_traces (
    trace_id bigserial PRIMARY KEY,
    graph_id text NOT NULL DEFAULT 'default',
    task text NOT NULL DEFAULT '',
    hypothesis_id text NULL,
    score double precision NOT NULL DEFAULT 0.0,
    found boolean NOT NULL DEFAULT false,
    trace jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_knowledge_graph_nodes_graph
    ON agi_evolution.knowledge_graph_nodes (graph_id, node_type);

CREATE INDEX IF NOT EXISTS idx_knowledge_graph_nodes_name
    ON agi_evolution.knowledge_graph_nodes (graph_id, name);

CREATE INDEX IF NOT EXISTS idx_knowledge_graph_edges_graph
    ON agi_evolution.knowledge_graph_edges (graph_id, edge_type);

CREATE INDEX IF NOT EXISTS idx_knowledge_graph_edges_source
    ON agi_evolution.knowledge_graph_edges (graph_id, source_id);

CREATE INDEX IF NOT EXISTS idx_knowledge_graph_edges_target
    ON agi_evolution.knowledge_graph_edges (graph_id, target_id);

CREATE INDEX IF NOT EXISTS idx_knowledge_hypotheses_graph
    ON agi_evolution.knowledge_hypotheses (graph_id, status);

CREATE INDEX IF NOT EXISTS idx_knowledge_hypotheses_score
    ON agi_evolution.knowledge_hypotheses (graph_id, predicted_score DESC);

CREATE INDEX IF NOT EXISTS idx_knowledge_thinking_traces_graph
    ON agi_evolution.knowledge_thinking_traces (graph_id, trace_id);
