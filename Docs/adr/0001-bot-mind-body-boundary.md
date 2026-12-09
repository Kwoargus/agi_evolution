# ADR 0001: Bot / Mind / Body boundary and the new bot stack

- Status: accepted; implemented for the new stack
- Date: 2026-12-07
- Context: `core/individual.py` currently mixes body, genome, reflexes, instincts,
  emotions, consciousness and action execution. The new bot must have a dedicated
  class, DB-backed parameters and trainable skills with recoverable genealogy.

## Decision

1. **`Bot` is the aggregate root and the whole embodied entity.**
   It owns `BotIdentity`, `BotGenome`, `Mind` and `Body`. It coordinates the
   control loop but does not perceive, decide or move by itself.

2. **`Mind` is the psyche.** It owns the five levels/skills, the action registry,
   the arbiter and the shared `Executor`. Action formation is distributed across
   levels; action execution is a shared efferent layer inside `Mind`, not a sixth
   cognitive level.

3. **`Body` is a component, not an agent.** It exposes sensors and manipulators,
   stores runtime position/health/energy and applies `EffectorCommand`s. It has no
   goals, identity or decisions.

4. **FIO is identity, not a mutable gene.** It is generated at creation from
   dictionaries and stored in `BotIdentity` / the `bots` table. The genome keeps
   only `identity_ref`/`genome_id`.

5. **`max_hp`, `strength`, `speed`, `intellectual_level`, etc. are genetic
   parameters.** Current `health` is runtime body state and is not inherited.

6. **Skills are the phenotype of genome skill specs.** The genome stores
   trainable predictor specs (`reflex`, `instinct`, `emotion`, `thinking`,
   `consciousness`) with stable ids, version, architecture, hyperparameters,
   training metadata and `parent_ids`. A skill absent from the genome is absent
   from the bot. No runtime skill injection bypassing the genome.

7. **Legacy code stays under `Individual` for now.** The new stack is additive.
   `core/individual.py`, `models/reflex_module.py`, `models/instinct_module.py`,
   `core/emotions/`, `core/thinking/` and `core/consciousness/` are not moved or
   rewritten. They remain the legacy implementation until the new stack passes
   scenarios and tests. Then they can be removed.

8. **Darwinian inheritance is the default.** Evolution changes genome parameters,
   rules, patterns and skill specs. Lifetime outcomes update skill statistics and
   can be used for training, but they are not written back into the inherited
   genome automatically. Lamarckian inheritance can be added as a separate,
   explicit experiment.

9. **New DB tables are additive.** `bots`, `bot_genomes`, `bot_skills` and
   `bot_outcomes` do not replace the legacy `genomes` table. The DDL is in
   `agi_evolution/infrastructure/persistence/migrations/0002_bot_tables.sql`
   and is not applied automatically.

## Directory contract

```text
agi_evolution/domain/entities/identity.py             BotIdentity, FIO dictionaries
agi_evolution/domain/entities/genome.py               BotGenome v2
agi_evolution/domain/values/action.py                 Action, Proposal, Decision, ...
agi_evolution/domain/values/experience.py             OutcomeLog
agi_evolution/domain/ports/body.py                    Body protocol
agi_evolution/domain/ports/knowledge.py               KnowledgeProvider protocol
agi_evolution/domain/ports/repository.py              BotRepository protocol
agi_evolution/runtime/agent.py                        Bot aggregate root
agi_evolution/runtime/cognitive_cycle.py              Mind: levels, arbiter, outcomes
agi_evolution/runtime/action_executor.py              Executor and action schemas
agi_evolution/runtime/embodiment/grid_body.py         GridBody implementation
agi_evolution/cognition/base.py                       Skill interface
agi_evolution/cognition/reflexes/                     Reflex skill
agi_evolution/cognition/instincts/                    Instinct skill
agi_evolution/cognition/emotions/                     Emotion skill
agi_evolution/cognition/thinking/                     Thinking skill
agi_evolution/cognition/consciousness/                Consciousness + moral control
agi_evolution/knowledge/graphs/                       In-memory knowledge graph
agi_evolution/environment/landscape.py                Editable terrain grid
agi_evolution/environment/objects.py                  Food, fire, prey, predator
agi_evolution/environment/universe.py                 Universe engine and commands
agi_evolution/infrastructure/repositories/            InMemory/PostgreSQL repositories
agi_evolution/infrastructure/persistence/migrations/  Additive bot DDL
agi_evolution/applications/training/runner.py         Scenario, ScenarioRunner
tests/architecture/                                   Dependency rules
tests/test_bot_stack.py                               Contract/integration tests
tests/test_universe.py                                Universe environment tests
tests/test_shims.py                                   Old-path compatibility tests
```

Old paths under `core/` and `db/` remain as thin shims that re-export the new
modules. They are scheduled for deletion in ADR 0002 after all legacy callers
are migrated.

## Control loop

```text
ScenarioRunner
  -> Bot.step(world)
       Body.sense(world) -> Perception
       Mind.decide(perception)
         reflex / instinct / emotion proposals
         emotion modulates priorities
         thinking activates only if lower levels are insufficient
         consciousness filters and vetoes
         arbiter chooses the best authorized proposal
       Executor.execute(decision, mind, body)
         Action -> EffectorCommand(s) -> Body.apply
       Mind.observe(ActionResult)
         OutcomeLog + skill statistics + repository
```

`Universe` owns the episode loop, not the bot:

```text
Universe.start / step / run
  -> landscape and object logic (fire, prey, predator)
  -> Universe.notify_bot(channel, payload) -> Body.receive_sensation
  -> Bot.step(universe)
  -> scenario criteria and metrics
```

The Universe is a pure logic engine. It stores camera intent (`ViewState`) but
does not render. The pygame adapter
`agi_evolution/applications/simulation/universe_app.py` reads the scene and
issues commands through the public API, and `run_universe.py` is its launcher.
Terrain is editable per episode, and objects/bots are placed through the same
command API used by tests and demos.

## Consequences

- The pure layers (`domain`, `cognition`, `runtime`, `environment`) import only
  the standard library and can be tested headlessly without `pygame`, `torch`,
  `sentence_transformers`, `numpy` or a live database. Heavy ML/DB code belongs
  to `learning`, `infrastructure` or `applications`; see ADR 0002.
- Adapter layers may use third-party libraries, but their package `__init__.py`
  files stay light and heavy imports are lazy inside adapters.
- `Individual` remains usable; existing demos are not broken.
- `BotGenome.from_legacy()` can convert old flat genome dictionaries, including
  `reflex_rules` and `instinct_patterns`, and adds missing default skill specs.
- The PostgreSQL DDL must be applied deliberately. `PostgresBotRepository`
  creates and targets the configured schema, and
  `tests/integration/test_bot_repository.py` applies the migration to a unique
  disposable `agi_evolution_test_<id>` schema, exercises save/load/outcomes/
  genealogy, then drops it. Repository code is lazy and does not connect at
  import time.
- The current thinking implementation is deterministic retrieval + analogy
  through `KnowledgeProvider`. A GAN/neural predictor can implement the same
  protocol later without changing `Mind`.
- Dependency direction is enforced by `tests/architecture/test_dependency_rules.py`.
  The old `core.*`/`db.*` paths are shims, so legacy imports keep working while
  the new package has no imports back into legacy.

## Open items

- Decide when to switch `Population`/`EvolutionEngine` from `Individual` to
  `BotGenome`/`Bot`. The exact legacy file plan is in ADR 0002.
- Decide whether skill weights are stored inline (`jsonb`) or by reference
  (`weights_ref`) once predictors become large.
- Add DB-backed fitness functions for training/demo scenarios.
- Apply the migration to the live `agi_evolution` schema only after the
  disposable-schema integration test has stayed green in CI.
