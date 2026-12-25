# ADR 0003: Consciousness subsystem architecture (phases 0-2)

- Status: accepted for phases 0-6 (all implemented)
- Date: 2026-12-24
- Context: the fifth psyche level, Consciousness, exists today only partially.
  Legacy `core/consciousness/meta_model.py` implements a three-part meta-model
  (`WorldModel`, `SocialModel`, `SelfModel`) with a keyword-based
  `PrincipleEvaluator`, but it is not a dispatcher and is reachable only from
  `core/individual.py`. The new stack has a thin
  `agi_evolution/cognition/consciousness/` (`ConsciousnessSkill` + `MoralFilter`)
  wired into `runtime/cognitive_cycle.decide()`. `docs/AGI_CONCEPT.md` 2.6
  requires a meta-model of world/society/self plus principle control and a
  six-block dispatcher; the audit (`ARCHITECTURE_AUDIT.md`) records that the
  current code is "partial" and not a whole-system dispatcher.
- Related: `docs/PLAN_CONSCIOUSNESS.md`, `docs/AGI_CONCEPT.md` 2.6,
  ADR 0001 (Bot/Mind/Body), ADR 0002 (legacy migration, phase 3 covers
  consciousness/emotions/thinking).
- This ADR is a skeleton: it fixes the target and scopes phases 0-2. Phases 3-6
  (dispatcher skeleton, neural blocks, execution loop, evaluation) are out of
  scope here and get their own ADR once phases 0-2 land.

## Decision

1. **The meta-model is a knowledge graph, not bespoke classes.** Consciousness
   content is stored as three subgraphs with stable ids:
   `<bot>:world`, `<bot>:society`, `<bot>:self`. Cross-links go through the
   shared node registry of the existing knowledge graph
   (`agi_evolution/domain/entities/knowledge_graph.py`).

2. **The metamodel logic is pure and lives in `cognition`.** The legacy
   `WorldModel`/`SocialModel`/`SelfModel` are pure stdlib and move to
   `agi_evolution/cognition/consciousness/metamodel/` (per ADR 0002 phase 3),
   reading and writing the subgraphs through ports.

3. **The dispatcher is pure; the neural blocks are adapters.** The six-block
   pipeline (filter -> analyze -> generate -> select -> plan -> execute) is a
   stdlib orchestrator in `cognition/consciousness/dispatcher.py`. Each block
   is a **port** in `domain/ports/consciousness.py`; neural implementations live
   in `learning/consciousness/` with lazy `torch`; deterministic fallbacks ship
   first and stay available behind a feature flag.

4. **The Principle controller is a predictor, not a keyword scan.** The task of
   checking an action against the Principle is delegated to an
   `Embedder + Regression` model (variant: encoder-only transformer + regression
   head) with GA-tuned hyperparameters, trained on `[situation + action] -> label`
   pairs produced by an LLM and validated human-in-the-loop. A deterministic
   rule-based `principle.py` remains the v1 fallback.

5. **Consciousness never blocks reflexes.** A time-budgeted pipeline; urgent
   reflex proposals above a threshold pass without a consciousness "sanction"
   (`AGI_CONCEPT.md` 3). The current `MoralFilter` stays as a fast pre-filter.

6. **LLM-generated labels are never trusted unverified.** Human-in-the-loop
   validation of a sampled subset (5-10%) is mandatory for the Principle and
   signal-relevance datasets (`AGI_CONCEPT.md` 2.6).

## Directory contract (phases 0-2)

```text
agi_evolution/domain/ports/consciousness.py       ports: relevance, analysis,
                                                   generation, selection, planning,
                                                   principle, metamodel, experience
agi_evolution/domain/values/consciousness.py      Signal, SituationModel,
                                                   SituationAssessment, ActionVariant,
                                                   PrincipleVerdict, Plan, StepResult
agi_evolution/cognition/consciousness/
    dispatcher.py                                  six-block orchestrator (stdlib)
    principle.py                                   deterministic Principle fallback
    metamodel/meta_model.py                        WorldModel/SocialModel/SelfModel
    metamodel/graph_model.py                       sub-model <-> knowledge graph mapping
    moral_control/                                 existing fast rule filter
agi_evolution/learning/principle/
    model.py train.py dataset.py                   Embedder+Regression + GA
agi_evolution/applications/consciousness/
    consciousness_repository.py                    three subgraphs via the KG repository
    consciousness_db.py                            mental_models persistence (moved from db/)
    build_principle_dataset.py                     LLM + HITL dataset builder
    fetch_ethics_sources.py                        corpus downloader
```

Layer note: `infrastructure` may depend on `domain` only, so a service that
combines the pure meta-model (`cognition`) with the DB adapter
(`infrastructure`) lives in `applications`, the only layer allowed to import
both. This is enforced by `tests/architecture/test_dependency_rules.py`.

## Phase 0 - Contracts and ADR

Scope: no code moves. Freeze the ports and data contracts.

Deliverables:
- This ADR, accepted.
- `domain/ports/consciousness.py` with one protocol per block.
- `domain/values/consciousness.py` with the dataclasses above.
- Deterministic stub implementations for every port (in `cognition`), so the
  pipeline is testable without `torch` and without a database.

Gate:
- `python3 -m unittest tests.architecture.test_dependency_rules -v` green.
- New unit tests drive all six blocks through stubs (no third-party imports).

## Phase 1 - Metamodel on the graph + persistence

Scope: give consciousness its content; migrate the legacy sub-models.

Deliverables:
- Three subgraph ids wired to `PostgresKnowledgeGraphRepository` (nodes/edges
  tables already exist; `graph_id` per subgraph): `cognition/consciousness/metamodel/graph_model.py`.
- Mapping from legacy `WorldModel.causal_rules/laws`, `SocialModel.agents/norms/
  trust`, `SelfModel.goals/experiences/emotional_patterns/self_esteem` to graph
  nodes/edges.
- `applications/consciousness/consciousness_repository.py` (three subgraphs per bot)
  and `applications/consciousness/consciousness_db.py` (move `db/consciousness_db.py`;
  `psycopg2`/`numpy` stay lazy, no import-time connection).
- Legacy `core/consciousness/__init__.py` and `core/consciousness/meta_model.py`
  become shims re-exporting the moved modules (ADR 0002 rules: shims re-export
  only, no logic).

Gate:
- Round-trip test: record experience -> persist -> reload -> goals, trust and
  self-esteem are restored.
- `tests/integration` repository test against a disposable `agi_evolution_test_<id>`
  schema stays green; the live schema is not touched by tests.

## Phase 2 - Principle module v1 -> v2

Scope: implement principle control, first deterministic, then learned.

Deliverables:
- v1 `cognition/consciousness/principle.py`: generalizable rules over structured
  action/context (not the legacy substring matching), returns
  `PrincipleVerdict(score, allowed, reason)`.
- Dataset pipeline `applications/consciousness/build_principle_dataset.py` +
  `fetch_ethics_sources.py`: LLM extracts `situation -> action -> moral
  evaluation` from downloaded corpora; **mandatory HITL review of a sampled
  5-10%**; stored with versions.
- v2 `learning/principle/` (`model.py`, `train.py`, `dataset.py`):
  `Embedder + Regression`, GA-tuned hyperparameters (reuse
  `applications/evolution/evolve.py` and the predictor pattern in
  `domain/entities/predictor.py`), lazy `torch`.

Gate:
- Offline metrics (AUC/accuracy) on a held-out split; v2 >= v1.
- A frozen HITL protocol document and a versioned dataset artifact.
- Feature flag: replacing v1 with v2 changes only the adapter, never `cognition`.

## Consequences

- `cognition`/`runtime` stay standard-library only; the architecture test keeps
  guarding the boundary. Neural and DB code lives in adapters with lazy imports.
- Consciousness gains real content (three subgraphs) before any neural block
  exists; each block degrades to a stub, so the bot keeps working during the
  whole migration.
- The legacy `MetaModel` is split, not copied: pure logic to `cognition`,
  persistence to `infrastructure`. Shims keep `core/` importers working.
- The keyword-based `PrincipleEvaluator` is explicitly a temporary fallback, not
  the target.

## Open items

- Signal embedding ownership: does `perception` produce `Signal.embedding`, or
  does the relevance block embed raw values?
- Action/situation text encoding for the Principle model (canonical serializer
  for `ActionVariant`).
- Storage: one `<bot>` graph with three subgraphs vs three independent `graph_id`;
  versioning of datasets and predictors.
- Where the six-block time budget is enforced (dispatcher vs `Mind`).
- HITL governance: who reviews, how corrections are versioned and audited.

## Relationship to ADR 0002

ADR 0002 phase 3 already schedules `core/consciousness/meta_model.py` ->
`cognition/consciousness/metamodel/meta_model.py` and `db/consciousness_db.py`
-> `infrastructure/persistence/consciousness_db.py`. This ADR defines the target
those moves build toward and adds the ports, the subgraph storage model and the
Principle dataset pipeline. Execution of the moves still follows ADR 0002 rules
(shim at the old path, architecture tests green after every phase).
