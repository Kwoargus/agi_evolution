# ADR 0002: legacy file-by-file migration plan

- Status: **superseded by `Docs/adr/0004-legacy-isolation.md`** (2026-12-29). Стратегия изменена:
  legacy изолирован в `legacy/` (Потоки 1–3), а не мигрирован пофайлово в `agi_evolution/`.
  Документ сохранён как исторический план file-by-file миграции.
- Date: 2026-12-07
- Scope: remaining legacy code under `core/`, `models/`, `db/`, `sensors/`, `pipelines/`, `viz/`, `scripts/`, `experiments/` and `tests/`.
- Precondition: ADR 0001 is implemented. The new stack lives in `agi_evolution/`, old paths are shims, and `tests/test_bot_stack.py`, `tests/test_shims.py`, `tests/architecture/test_dependency_rules.py` are green.

## Non-negotiable rules

1. Do not move `Individual` and its direct dependencies until `Bot` passes the same demo scenarios. They stay in `core/` as quarantine.
2. Every moved module gets a shim at its old path for at least one release cycle. Shims re-export only; they contain no logic.
3. After each phase, run the new stack tests plus the architecture rules. A phase is not done until both are green.
4. Import rewrites are mechanical: replace the longest module prefix first, then run `python3 -m compileall` and the architecture test.
5. Do not apply DB DDL to `agi_evolution` as part of a code move. Apply migrations separately, first in `agi_evolution_test`.

## Dependency rules (enforced)

```text
domain        -> domain only (stdlib)
perception    -> domain
knowledge     -> domain
cognition     -> domain, perception
runtime       -> domain, perception, cognition, knowledge
infrastructure-> domain
learning      -> domain, knowledge
environment   -> domain, perception
applications  -> all inner layers
```

The executable version is `tests/architecture/test_dependency_rules.py`.

## Heavy dependency policy

The architecture test splits the new stack into two groups:

| Group | Layers | Rule |
|---|---|---|
| Pure | `domain`, `cognition`, `runtime`, `environment` | Standard library + `agi_evolution` only. No pygame, torch, numpy, psycopg2, sentence_transformers, networkx, matplotlib, etc. Enforced by `test_pure_layers_are_standard_library_only`. |
| Adapters | `perception`, `knowledge`, `infrastructure`, `learning`, `applications` | May use third-party libraries, but package `__init__.py` files must stay light and heavy imports must be lazy inside functions/adapters. |

Consequences for legacy moves:

1. A legacy file with top-level `numpy`, `torch`, `networkx`, `psycopg2`, `sentence_transformers`, `matplotlib` or `pygame` imports is **not** moved as-is into `cognition`/`runtime`, and is **not** moved as-is into `knowledge`/`perception`.
2. Such a file is either:
   - **split** into a pure model/logic part (`cognition`/`knowledge`) plus an adapter part (`learning`, `infrastructure`, `applications`), or
   - **quarantined** in place until the split is done.
3. DB drivers stay in `infrastructure/persistence/`, neural/generative/vector code in `learning/`, scripts and visualization in `applications/`.
4. New-stack shims remain dependency-free; they only re-export symbols.

This means the target column below sometimes contains `(split)` or `(leave in place)`.
That is deliberate: a mechanical move of those files would violate the pure-layer rule.

## Phase plan

| Phase | Scope | Exit gate |
|---|---|---|
| 0 | Baseline and freeze | `git status` recorded; new stack + shims + architecture tests green |
| 1 | `db/*` persistence helpers and HTTP loaders | `db` imports rewritten; `infrastructure/persistence` tests green |
| 2 | knowledge, perception, graph/embedding code | `knowledge`/`perception` package imports stay light; heavy graph/vector code split into `learning`; knowledge tests green; no `cognition -> knowledge` import |
| 3 | emotions, thinking, consciousness, legacy reflex/instinct models | pure `cognition` imports with no third-party libraries; heavy emotion/thinking code split into `learning`/`infrastructure`; legacy demos still run from shims |
| 4 | environment, genetic/neural/generative learning | `learning` owns torch/numpy/sklearn/sentence_transformers/networkx; pygame/sympy worlds live in `applications`; evolution demo runs through shims |
| 5 | applications, scripts, viz, experiments | `run.py` launcher and demos still work |
| 6 | tests and shim deletion | all tests collected from `tests/{unit,integration,scenarios,architecture}` |
| 7 | delete `Individual` and quarantine | no imports of `core.individual` remain; ADR 0001 tests still green |

## Exact file mapping

`Action` is the phase or the reason the file is quarantined. Paths are relative to the repository root.

### core/

| Source | Target | Action |
|---|---|---|
| `core/__init__.py` | `(leave in place)` | Package marker; update only when legacy modules move. |
| `core/action.py` | `agi_evolution/domain/values/action.py` | Delete shim after callers migrate (Phase 6) |
| `core/base_strategy.py` | `(leave in place)` | Legacy Perception/ActionSuggestion duplicate; delete with Individual. |
| `core/bodies/__init__.py` | `agi_evolution/runtime/embodiment/__init__.py` | Delete shim after callers migrate (Phase 6) |
| `core/bodies/grid_body.py` | `agi_evolution/runtime/embodiment/grid_body.py` | Delete shim after callers migrate (Phase 6) |
| `core/body.py` | `agi_evolution/domain/ports/body.py` | Delete shim after callers migrate (Phase 6) |
| `core/bot.py` | `agi_evolution/runtime/agent.py` | Delete shim after callers migrate (Phase 6) |
| `core/bot_genome.py` | `agi_evolution/domain/entities/genome.py` | Delete shim after callers migrate (Phase 6) |
| `core/bot_with_thinking.py` | `(leave in place)` | Individual subclass; replace with Bot + ThinkingSkill. |
| `core/consciousness/__init__.py` | `agi_evolution/cognition/consciousness/__init__.py` | Merge legacy exports into the existing consciousness package (Phase 3) |
| `core/consciousness/meta_model.py` | `agi_evolution/cognition/consciousness/metamodel/meta_model.py` | Move (Phase 3) |
| `core/consciousness/visualizer.py` | `agi_evolution/applications/simulation/viz/consciousness_visualizer.py` | Move (Phase 5) |
| `core/demo_two_bots.py` | `agi_evolution/applications/simulation/demo_two_bots.py` | Move (Phase 5) |
| `core/emotions/augment_emotion_graph.py` | `agi_evolution/applications/experiments/emotions/augment_emotion_graph.py` | Move (Phase 5) |
| `core/emotions/emotion_base.py` | `(split)` | Split: pure emotion types/dataclasses -> `agi_evolution/cognition/emotions/models.py`; numpy scoring -> `agi_evolution/learning/emotions/` (Phase 3). Do not move the numpy module into cognition. |
| `core/emotions/emotion_classifier.py` | `agi_evolution/learning/neural/emotion_classifier.py` | Move (Phase 4) |
| `core/emotions/emotion_engine.py` | `(split)` | Split: pure appraisal rules -> `agi_evolution/cognition/emotions/`; numpy/embedding logic -> `agi_evolution/learning/emotions/` (Phase 3). |
| `core/emotions/emotion_graph.py` | `(split)` | Split: graph records -> `agi_evolution/knowledge/graphs/`; networkx/matplotlib helpers -> `agi_evolution/learning/` or `agi_evolution/applications/simulation/viz/` (Phase 2). |
| `core/emotions/emotion_graph_db.py` | `agi_evolution/infrastructure/persistence/emotion_graph_db.py` | Move (Phase 1) |
| `core/emotions/emotion_system.py` | `(split)` | Split: DB access -> `agi_evolution/infrastructure/persistence/`; torch/embeddings -> `agi_evolution/learning/emotions/`; never move into cognition as-is (Phase 3). |
| `core/emotions/event_emotion_link_embedding_generate.py` | `agi_evolution/learning/encoders/event_emotion_link_embedding_generate.py` | Move (Phase 4). |
| `core/emotions/generate_embeddings.py` | `agi_evolution/learning/encoders/generate_embeddings.py` | Move (Phase 4). |
| `core/emotions/intuition_engine.py` | `(split)` | Split: pure intuition policy -> `agi_evolution/cognition/emotions/`; numpy model -> `agi_evolution/learning/emotions/` (Phase 3). |
| `core/emotions/links.py` | `(split)` | Split: pure link model -> `agi_evolution/knowledge/graphs/`; numpy helpers -> `agi_evolution/learning/` (Phase 2). |
| `core/emotions/load_emotion_graph.py` | `agi_evolution/infrastructure/persistence/emotion_graph_loader.py` | Move (Phase 1). |
| `core/emotions/mental_model.py` | `(split)` | Split: pure model dataclasses -> `agi_evolution/knowledge/mental_models/`; numpy scoring -> `agi_evolution/learning/` (Phase 2). |
| `core/emotions/train_emotion_classifier.py` | `agi_evolution/applications/training/emotions/train_emotion_classifier.py` | Move (Phase 5) |
| `core/emotions/train_emotion_gan_with_ga.py` | `agi_evolution/applications/training/emotions/train_emotion_gan_with_ga.py` | Move (Phase 5) |
| `core/emotions/train_emotion_mlp.py` | `agi_evolution/applications/training/emotions/train_emotion_mlp.py` | Move (Phase 5) |
| `core/evolution.py` | `(leave in place)` | Legacy GA engine; replace with learning/genetic pipeline. |
| `core/executor.py` | `agi_evolution/runtime/action_executor.py` | Delete shim after callers migrate (Phase 6) |
| `core/genome.py` | `(leave in place)` | Legacy flat genome; migrate via BotGenome.from_legacy(), then delete. |
| `core/identity.py` | `agi_evolution/domain/entities/identity.py` | Delete shim after callers migrate (Phase 6) |
| `core/individual.py` | `(leave in place)` | Depends on pygame, legacy modules and DB. Replace with Bot/Mind/Body before deleting. |
| `core/instinct_evolution.py` | `(leave in place)` | Legacy GA+GAN instinct trainer; replace with skill training. |
| `core/instinct_system.py` | `(leave in place)` | Legacy torch/sensor instinct model; replace with InstinctSkill. |
| `core/knowledge/__init__.py` | `agi_evolution/knowledge/__init__.py` | Merge only pure exports into the existing knowledge package; heavy graph/embedding imports stay in their adapters (Phase 2). |
| `core/knowledge/adapters/conceptnet_adapter.py` | `agi_evolution/knowledge/graphs/adapters/conceptnet_adapter.py` | Move (Phase 2) |
| `core/knowledge/adapters/technet_adapter.py` | `agi_evolution/infrastructure/loaders/technet_adapter.py` | Move (Phase 1); HTTP client belongs in infrastructure. |
| `core/knowledge/analogy_builder.py` | `agi_evolution/knowledge/analogies/analogy_builder.py` | Move (Phase 2) |
| `core/knowledge/analogy_engine.py` | `(split)` | Split: pure analogy search -> `agi_evolution/knowledge/analogies/`; numpy vector code -> `agi_evolution/learning/embeddings/` (Phase 2). |
| `core/knowledge/combination.py` | `(split)` | Split: pure combination model -> `agi_evolution/knowledge/analogies/`; numpy scoring -> `agi_evolution/learning/` (Phase 2). |
| `core/knowledge/external_loader.py` | `agi_evolution/knowledge/graphs/external_loader.py` | Move (Phase 2) |
| `core/knowledge/function.py` | `agi_evolution/knowledge/analogies/function.py` | Move (Phase 2) |
| `core/knowledge/generate_knowledge_graph.py` | `agi_evolution/applications/experiments/knowledge/generate_knowledge_graph.py` | Move (Phase 5) |
| `core/knowledge/global_knowledge_graph.py` | `(split)` | Split: pure graph API -> `agi_evolution/knowledge/graphs/`; numpy embeddings -> `agi_evolution/learning/embeddings/` (Phase 2). |
| `core/knowledge/hypothesis.py` | `(split)` | Split: pure hypothesis dataclasses -> `agi_evolution/knowledge/hypotheses/`; numpy scoring -> `agi_evolution/learning/` (Phase 2). |
| `core/knowledge/hypothesis_generator.py` | `agi_evolution/knowledge/hypotheses/hypothesis_generator.py` | Move (Phase 2) |
| `core/knowledge/hypothesis_validator.py` | `(split)` | Split: pure validation rules -> `agi_evolution/knowledge/hypotheses/`; numpy scoring -> `agi_evolution/learning/` (Phase 2). |
| `core/knowledge/individual_knowledge_graph.py` | `agi_evolution/knowledge/graphs/individual_knowledge_graph.py` | Move (Phase 2) |
| `core/knowledge/knowledge_cache.py` | `agi_evolution/learning/knowledge_graphs/knowledge_cache.py` | Move (Phase 4); networkx cache is not part of the pure knowledge layer. |
| `core/knowledge/knowledge_edge.py` | `agi_evolution/knowledge/graphs/knowledge_edge.py` | Move (Phase 2) |
| `core/knowledge/knowledge_node.py` | `(split)` | Split: pure node dataclass -> `agi_evolution/knowledge/graphs/`; numpy embedding helpers -> `agi_evolution/learning/embeddings/` (Phase 2). |
| `core/knowledge/llm_expander.py` | `agi_evolution/applications/experiments/knowledge/llm_expander.py` | Move (Phase 5). |
| `core/knowledge/mental_model.py` | `(split)` | Split: pure model dataclasses -> `agi_evolution/knowledge/mental_models/`; numpy scoring -> `agi_evolution/learning/` (Phase 2). |
| `core/knowledge/mental_simulation.py` | `agi_evolution/knowledge/hypotheses/mental_simulation.py` | Move (Phase 2) |
| `core/knowledge/test_result.py` | `agi_evolution/knowledge/hypotheses/test_result.py` | Move (Phase 2) |
| `core/mind.py` | `agi_evolution/runtime/cognitive_cycle.py` | Delete shim after callers migrate (Phase 6) |
| `core/objects.py` | `agi_evolution/environment/objects.py` + pygame adapter later | New pure `UniverseObject` exists; legacy pygame/sympy object model stays in `applications` until Phase 4. |
| `core/outcome.py` | `agi_evolution/domain/values/experience.py` | Delete shim after callers migrate (Phase 6) |
| `core/population.py` | `(leave in place)` | Legacy population over Individual; replace with BotGenome/Bot selection. |
| `core/run_emotion_test.py` | `agi_evolution/applications/experiments/run_emotion_test.py` | Move (Phase 5) |
| `core/run_evolution.py` | `agi_evolution/applications/training/run_evolution.py` | Move (Phase 5) |
| `core/scenarios/__init__.py` | `agi_evolution/applications/training/__init__.py` | Delete shim after callers migrate (Phase 6) |
| `core/scenarios/runner.py` | `agi_evolution/applications/training/runner.py` | Delete shim after callers migrate (Phase 6) |
| `core/skills/__init__.py` | `agi_evolution/cognition/__init__.py` | Delete shim after callers migrate (Phase 6) |
| `core/skills/base.py` | `agi_evolution/cognition/base.py` | Delete shim after callers migrate (Phase 6) |
| `core/skills/consciousness.py` | `agi_evolution/cognition/consciousness/skill.py + moral_control/filter.py` | Delete shim after callers migrate (Phase 6) |
| `core/skills/emotion.py` | `agi_evolution/cognition/emotions/skill.py` | Delete shim after callers migrate (Phase 6) |
| `core/skills/instinct.py` | `agi_evolution/cognition/instincts/skill.py` | Delete shim after callers migrate (Phase 6) |
| `core/skills/reflex.py` | `agi_evolution/cognition/reflexes/skill.py` | Delete shim after callers migrate (Phase 6) |
| `core/skills/thinking.py` | `agi_evolution/cognition/thinking/skill.py + knowledge/graphs/in_memory.py` | Delete shim after callers migrate (Phase 6) |
| `core/thinking/__init__.py` | `agi_evolution/cognition/thinking/__init__.py` | Merge only pure exports into the existing thinking package; heavy generators stay in `learning` (Phase 3). |
| `core/thinking/add_missing_nodes.py` | `agi_evolution/applications/experiments/thinking/add_missing_nodes.py` | Move (Phase 5) |
| `core/thinking/check_diskriminator_dataset.py` | `agi_evolution/applications/experiments/thinking/check_diskriminator_dataset.py` | Move (Phase 5) |
| `core/thinking/create_embeddings_kg.py` | `agi_evolution/applications/experiments/thinking/create_embeddings_kg.py` | Move (Phase 5) |
| `core/thinking/diagnose_dataset_and_db.py` | `agi_evolution/applications/experiments/thinking/diagnose_dataset_and_db.py` | Move (Phase 5) |
| `core/thinking/fix_dataset_and_add_missing.py` | `agi_evolution/applications/experiments/thinking/fix_dataset_and_add_missing.py` | Move (Phase 5) |
| `core/thinking/fix_dataset_and_add_nodes.py` | `agi_evolution/applications/experiments/thinking/fix_dataset_and_add_nodes.py` | Move (Phase 5) |
| `core/thinking/fix_dataset_ids.py` | `agi_evolution/applications/experiments/thinking/fix_dataset_ids.py` | Move (Phase 5) |
| `core/thinking/functional_extractor.py` | `agi_evolution/knowledge/analogies/functional_extractor.py` | Move (Phase 2) |
| `core/thinking/generate_hypothesis.py` | `(split)` | Split: generator core -> `agi_evolution/learning/generative/`; DB/embeddings -> `agi_evolution/infrastructure/persistence/`; never move into cognition/knowledge as-is (Phase 4). |
| `core/thinking/generate_hypothesis_with_edges.py` | `(split)` | Split: generator core -> `agi_evolution/learning/generative/`; DB/embeddings -> `agi_evolution/infrastructure/persistence/`; never move into cognition/knowledge as-is (Phase 4). |
| `core/thinking/models.py` | `agi_evolution/knowledge/mental_models/thinking_models.py` | Move (Phase 2) |
| `core/thinking/normalize_dataset.py` | `agi_evolution/applications/experiments/thinking/normalize_dataset.py` | Move (Phase 5) |
| `core/thinking/prepare_dataset_with_edges.py` | `agi_evolution/applications/training/thinking/prepare_dataset_with_edges.py` | Move (Phase 5) |
| `core/thinking/research.py` | `agi_evolution/cognition/thinking/research.py` | Move (Phase 3) |
| `core/thinking/run_experiments.py` | `agi_evolution/applications/experiments/thinking/run_experiments.py` | Move (Phase 5) |
| `core/thinking/test_diskrim_dataset.py` | `agi_evolution/applications/experiments/thinking/test_diskrim_dataset.py` | Move (Phase 5) |
| `core/thinking/train_discriminator_with_edges.py` | `agi_evolution/applications/training/thinking/train_discriminator_with_edges.py` | Move (Phase 5) |
| `core/thinking/train_massive_for_thinking_gan.py` | `agi_evolution/applications/training/thinking/train_massive_for_thinking_gan.py` | Move (Phase 5) |
| `core/thinking/training_massiv_generator.py` | `agi_evolution/applications/training/thinking/training_massiv_generator.py` | Move (Phase 5) |
| `core/thinking/training_thinking_gan.py` | `agi_evolution/applications/training/thinking/training_thinking_gan.py` | Move (Phase 5) |
| `core/thinking/translate_properties.py` | `agi_evolution/applications/experiments/thinking/translate_properties.py` | Move (Phase 5) |
| `core/thinking/understanding.py` | `agi_evolution/cognition/thinking/understanding.py` | Move (Phase 3) after the knowledge split; keep only pure imports. |
| `core/visualization.py` | `agi_evolution/applications/simulation/viz/training_visualizer.py` | Move (Phase 5) |
| `core/world.py` | `agi_evolution/environment/universe.py` + pygame adapter later | Logic parity in pure `Universe`; pygame/sympy rendering stays in `applications` until Phase 4. |
| `core/world_new.py` | `agi_evolution/environment/universe.py` + pygame adapter later | Logic parity in pure `Universe`; pygame world stays in `applications` until Phase 4. |

### models/

| Source | Target | Action |
|---|---|---|
| `models/__init__.py` | `agi_evolution/learning/__init__.py` | Merge package exports (Phase 4) |
| `models/gan.py` | `agi_evolution/learning/generative/gan.py` | Move (Phase 4) |
| `models/instinct_gan.py` | `agi_evolution/learning/generative/instinct_gan.py` | Move (Phase 4) |
| `models/instinct_module.py` | `agi_evolution/cognition/instincts/legacy.py` | Move (Phase 3) |
| `models/reflex_module.py` | `agi_evolution/cognition/reflexes/legacy.py` | Move (Phase 3) |

### db/

| Source | Target | Action |
|---|---|---|
| `db/bot_repository.py` | `agi_evolution/infrastructure/repositories/bot_repository.py` | Delete shim after callers migrate (Phase 6) |
| `db/connector.py` | `agi_evolution/infrastructure/persistence/connector.py` | Move (Phase 1) |
| `db/consciousness_db.py` | `agi_evolution/infrastructure/persistence/consciousness_db.py` | Move (Phase 1) |
| `db/emotion_db.py` | `agi_evolution/infrastructure/persistence/emotion_db.py` | Move (Phase 1) |
| `db/knowledge_db.py` | `agi_evolution/infrastructure/persistence/knowledge_db.py` | Move (Phase 1) |

### sensors/

| Source | Target | Action |
|---|---|---|
| `sensors/multimodal_sensor.py` | `agi_evolution/learning/encoders/multimodal_sensor.py` | Move (Phase 4); torch/numpy sensor encoder is not a pure receptor. |

### pipelines/

| Source | Target | Action |
|---|---|---|
| `pipelines/knowledge_pipeline.py` | `agi_evolution/applications/experiments/pipelines/knowledge_pipeline.py` | Move (Phase 5) |

### viz/

| Source | Target | Action |
|---|---|---|
| `viz/app.py` | `agi_evolution/applications/simulation/viz/app.py` | Move (Phase 5) |
| `viz/plot_evolution.py` | `agi_evolution/applications/simulation/viz/plot_evolution.py` | Move (Phase 5) |

### scripts/

| Source | Target | Action |
|---|---|---|
| `scripts/add_article_concepts.py` | `agi_evolution/applications/experiments/scripts/add_article_concepts.py` | Move (Phase 5) |
| `scripts/add_properties_from_llm.py` | `agi_evolution/applications/experiments/scripts/add_properties_from_llm.py` | Move (Phase 5) |
| `scripts/add_typed_edges_to_llm_nodes.py` | `agi_evolution/applications/experiments/scripts/add_typed_edges_to_llm_nodes.py` | Move (Phase 5) |
| `scripts/animate_emotion_learning.py` | `agi_evolution/applications/experiments/scripts/animate_emotion_learning.py` | Move (Phase 5) |
| `scripts/build_knowledge_graph_full.py` | `agi_evolution/applications/experiments/scripts/build_knowledge_graph_full.py` | Move (Phase 5) |
| `scripts/build_local_knowledge_graph.py` | `agi_evolution/applications/experiments/scripts/build_local_knowledge_graph.py` | Move (Phase 5) |
| `scripts/build_quality_knowledge_graph.py` | `agi_evolution/applications/experiments/scripts/build_quality_knowledge_graph.py` | Move (Phase 5) |
| `scripts/check_setup.py` | `agi_evolution/applications/experiments/scripts/check_setup.py` | Move (Phase 5) |
| `scripts/classify_edges.py` | `agi_evolution/applications/experiments/scripts/classify_edges.py` | Move (Phase 5) |
| `scripts/clear_knowledge_graph.py` | `agi_evolution/applications/experiments/scripts/clear_knowledge_graph.py` | Move (Phase 5) |
| `scripts/compare_evolution_with_gan.py` | `agi_evolution/applications/experiments/scripts/compare_evolution_with_gan.py` | Move (Phase 5) |
| `scripts/create_core_knowledge.py` | `agi_evolution/applications/experiments/scripts/create_core_knowledge.py` | Move (Phase 5) |
| `scripts/diagnosnic_nodes.py` | `agi_evolution/applications/experiments/scripts/diagnosnic_nodes.py` | Move (Phase 5) |
| `scripts/edges_properties_generates.py` | `agi_evolution/applications/experiments/scripts/edges_properties_generates.py` | Move (Phase 5) |
| `scripts/emotion_scenarios.py` | `agi_evolution/applications/experiments/scripts/emotion_scenarios.py` | Move (Phase 5) |
| `scripts/extract_tuples.py` | `agi_evolution/applications/experiments/scripts/extract_tuples.py` | Move (Phase 5) |
| `scripts/final_parser.py` | `agi_evolution/applications/experiments/scripts/final_parser.py` | Move (Phase 5) |
| `scripts/fix_numpy_issues.py` | `agi_evolution/applications/experiments/scripts/fix_numpy_issues.py` | Move (Phase 5) |
| `scripts/fix_numpy_manual.py` | `agi_evolution/applications/experiments/scripts/fix_numpy_manual.py` | Move (Phase 5) |
| `scripts/generate_1000_nodes.py` | `agi_evolution/applications/experiments/scripts/generate_1000_nodes.py` | Move (Phase 5) |
| `scripts/generate_500_nodes.py` | `agi_evolution/applications/experiments/scripts/generate_500_nodes.py` | Move (Phase 5) |
| `scripts/generate_concepts_with_ollama.py` | `agi_evolution/applications/experiments/scripts/generate_concepts_with_ollama.py` | Move (Phase 5) |
| `scripts/generate_final.py` | `agi_evolution/applications/experiments/scripts/generate_final.py` | Move (Phase 5) |
| `scripts/generate_properties.py` | `agi_evolution/applications/experiments/scripts/generate_properties.py` | Move (Phase 5) |
| `scripts/generate_properties_ollama.py` | `agi_evolution/applications/experiments/scripts/generate_properties_ollama.py` | Move (Phase 5) |
| `scripts/generate_with_mistral.py` | `agi_evolution/applications/experiments/scripts/generate_with_mistral.py` | Move (Phase 5) |
| `scripts/generate_with_qwen.py` | `agi_evolution/applications/experiments/scripts/generate_with_qwen.py` | Move (Phase 5) |
| `scripts/import_graphrag_to_db.py` | `agi_evolution/applications/experiments/scripts/import_graphrag_to_db.py` | Move (Phase 5) |
| `scripts/import_to_db.py` | `agi_evolution/applications/experiments/scripts/import_to_db.py` | Move (Phase 5) |
| `scripts/inspect_graphrag_output.py` | `agi_evolution/applications/experiments/scripts/inspect_graphrag_output.py` | Move (Phase 5) |
| `scripts/install_dependencies.py` | `agi_evolution/applications/experiments/scripts/install_dependencies.py` | Move (Phase 5) |
| `scripts/install_deps.py` | `agi_evolution/applications/experiments/scripts/install_deps.py` | Move (Phase 5) |
| `scripts/integrated_emotion_world.py` | `agi_evolution/applications/experiments/scripts/integrated_emotion_world.py` | Move (Phase 5) |
| `scripts/load_and_expand_knowledge.py` | `agi_evolution/applications/experiments/scripts/load_and_expand_knowledge.py` | Move (Phase 5) |
| `scripts/load_conceptnet.py` | `agi_evolution/applications/experiments/scripts/load_conceptnet.py` | Move (Phase 5) |
| `scripts/plot_gan_losses.py` | `agi_evolution/applications/experiments/scripts/plot_gan_losses.py` | Move (Phase 5) |
| `scripts/plot_gan_losses_seperated.py` | `agi_evolution/applications/experiments/scripts/plot_gan_losses_seperated.py` | Move (Phase 5) |
| `scripts/populate_all_tables.py` | `agi_evolution/applications/experiments/scripts/populate_all_tables.py` | Move (Phase 5) |
| `scripts/run_all_tests.py` | `agi_evolution/applications/experiments/scripts/run_all_tests.py` | Move (Phase 5) |
| `scripts/social_scenario.py` | `agi_evolution/applications/experiments/scripts/social_scenario.py` | Move (Phase 5) |
| `scripts/social_scenario_evolution.py` | `agi_evolution/applications/experiments/scripts/social_scenario_evolution.py` | Move (Phase 5) |
| `scripts/test_analogy_engine.py` | `agi_evolution/applications/experiments/scripts/test_analogy_engine.py` | Move (Phase 5) |
| `scripts/test_conceptnet_api.py` | `agi_evolution/applications/experiments/scripts/test_conceptnet_api.py` | Move (Phase 5) |
| `scripts/test_emotion_db.py` | `agi_evolution/applications/experiments/scripts/test_emotion_db.py` | Move (Phase 5) |
| `scripts/test_emotion_system.py` | `agi_evolution/applications/experiments/scripts/test_emotion_system.py` | Move (Phase 5) |
| `scripts/test_gan.py` | `agi_evolution/applications/experiments/scripts/test_gan.py` | Move (Phase 5) |
| `scripts/test_gan_only.py` | `agi_evolution/applications/experiments/scripts/test_gan_only.py` | Move (Phase 5) |
| `scripts/test_individual_graph.py` | `agi_evolution/applications/experiments/scripts/test_individual_graph.py` | Move (Phase 5) |
| `scripts/test_instinct_evolution.py` | `agi_evolution/applications/experiments/scripts/test_instinct_evolution.py` | Move (Phase 5) |
| `scripts/test_intuition.py` | `agi_evolution/applications/experiments/scripts/test_intuition.py` | Move (Phase 5) |
| `scripts/test_ollama_speed.py` | `agi_evolution/applications/experiments/scripts/test_ollama_speed.py` | Move (Phase 5) |
| `scripts/test_thinking.py` | `agi_evolution/applications/experiments/scripts/test_thinking.py` | Move (Phase 5) |
| `scripts/test_understanding.py` | `agi_evolution/applications/experiments/scripts/test_understanding.py` | Move (Phase 5) |
| `scripts/visualize_bot_evolution.py` | `agi_evolution/applications/experiments/scripts/visualize_bot_evolution.py` | Move (Phase 5) |
| `scripts/visualize_emotion_evolution.py` | `agi_evolution/applications/experiments/scripts/visualize_emotion_evolution.py` | Move (Phase 5) |
| `scripts/visualize_emotion_evolution_real.py` | `agi_evolution/applications/experiments/scripts/visualize_emotion_evolution_real.py` | Move (Phase 5) |
| `scripts/visualize_gan_training.py` | `agi_evolution/applications/experiments/scripts/visualize_gan_training.py` | Move (Phase 5) |
| `scripts/visualize_hypothesis.py` | `agi_evolution/applications/experiments/scripts/visualize_hypothesis.py` | Move (Phase 5) |
| `scripts/visualize_instincts.py` | `agi_evolution/applications/experiments/scripts/visualize_instincts.py` | Move (Phase 5) |

### experiments/

| Source | Target | Action |
|---|---|---|
| `experiments/run_evolution.py` | `agi_evolution/applications/experiments/run_evolution.py` | Move (Phase 5) |

### tests/

| Source | Target | Action |
|---|---|---|
| `tests/architecture/__init__.py` | `tests/architecture/__init__.py` | Already in target location |
| `tests/architecture/test_dependency_rules.py` | `tests/architecture/test_dependency_rules.py` | Already in target location |
| `tests/run_all_tests.py` | `agi_evolution/applications/experiments/run_all_tests.py` | Move (Phase 5) |
| `tests/simple_genome_test.py` | `tests/unit/test_genome.py` | Rename and move (Phase 6) |
| `tests/test_analogy_builder.py` | `tests/unit/test_analogy_builder.py` | Move (Phase 6) |
| `tests/test_analogy_combinations.py` | `tests/unit/test_analogy_combinations.py` | Move (Phase 6) |
| `tests/test_bot_stack.py` | `tests/integration/test_bot_stack.py` | Move (Phase 6) |
| `tests/test_functional_extractor.py` | `tests/unit/test_functional_extractor.py` | Move (Phase 6) |
| `tests/test_gan_integration.py` | `tests/integration/test_gan_integration.py` | Move (Phase 6) |
| `tests/test_genome_improvement.py` | `tests/unit/test_genome_improvement.py` | Move (Phase 6) |
| `tests/test_hypothesis_generator.py` | `tests/unit/test_hypothesis_generator.py` | Move (Phase 6) |
| `tests/test_hypothesis_saving.py` | `tests/integration/test_hypothesis_saving.py` | Move (Phase 6) |
| `tests/test_hypothesis_validator.py` | `tests/unit/test_hypothesis_validator.py` | Move (Phase 6) |
| `tests/test_mental_model_save.py` | `tests/integration/test_mental_model_save.py` | Move (Phase 6) |
| `tests/test_real_understanding.py` | `tests/integration/test_real_understanding.py` | Move (Phase 6) |
| `tests/test_setup.py` | `tests/integration/test_setup.py` | Move (Phase 6) |
| `tests/test_shims.py` | `tests/architecture/test_shims.py` | Move (Phase 6) |

### root/

| Source | Target | Action |
|---|---|---|
| `add_missing_nodes.py` | `agi_evolution/applications/experiments/knowledge/add_missing_nodes.py` | Move (Phase 5) |
| `run.py` | `agi_evolution/applications/run.py` | Move (Phase 5) |

## Import rewrite patterns

Apply these longest-prefix-first. Keep a shim at the old path until the phase gate is green.

```text
from core.knowledge.adapters.  -> from agi_evolution.knowledge.graphs.adapters.
from core.knowledge.          -> from agi_evolution.knowledge.<graphs|analogies|hypotheses|mental_models>.
from core.emotions.           -> from agi_evolution.cognition.emotions. | knowledge.graphs. | infrastructure.persistence.
from core.thinking.           -> from agi_evolution.cognition.thinking. | knowledge.<analogies|hypotheses|mental_models>.
from core.consciousness.      -> from agi_evolution.cognition.consciousness.
from core.objects|world       -> from agi_evolution.environment.<objects|landscape|universe>.
from core.evolution|population|genome -> from agi_evolution.learning.genetic.
from models.gan|instinct_gan  -> from agi_evolution.learning.generative.
from models.reflex_module     -> from agi_evolution.cognition.reflexes.legacy.
from models.instinct_module   -> from agi_evolution.cognition.instincts.legacy.
from db.connector|*_db        -> from agi_evolution.infrastructure.persistence.
from sensors.                 -> from agi_evolution.perception.receptors.
from viz.                     -> from agi_evolution.applications.simulation.viz.
```

Relative imports inside a moved package must be rewritten relative to the new package. Do not leave `from .knowledge_node` pointing outside the moved directory.

## Shims and deletion

The new-stack shims (`core/action.py`, `core/bot.py`, ... and `db/bot_repository.py`) are already in place. They are deleted only after a repository-wide search finds no imports of the old path:

```bash
rg -n 'from (core\.(action|body|outcome|identity|bot_genome|executor|mind|bot|bodies|skills|scenarios)|db\.bot_repository)' --glob '*.py'
```

The same rule applies to every legacy shim created in phases 1-6. `db/migrations/0002_bot_tables.sql` is a symlink to the new migration; remove it in phase 6.

## Verification gates

Run after every phase:

```bash
python3 -m unittest tests.test_bot_stack tests.test_shims tests.architecture.test_dependency_rules -v
python3 -m compileall -q agi_evolution core models db pipelines sensors viz scripts experiments tests
```

For phases that touch DB code, additionally run the repository integration test. It creates a unique `agi_evolution_test_<id>` schema, applies the migration there and drops the schema afterwards; it never touches the live `agi_evolution` schema:

```bash
python3 -m unittest tests.integration.test_bot_repository -v
# optional isolated database:
AGI_DB_DSN='dbname=agi_evolution_test user=postgres password=postgres host=localhost' \
    python3 -m unittest tests.integration.test_bot_repository -v
```

## Risks and rollback

| Risk | Mitigation |
|---|---|
| Layer cycle appears after a move | The architecture test fails; fix the import before merging the phase. |
| Legacy demo breaks because of a missing shim | Keep the old module until the demo passes; do not delete shims in the same commit as a move. |
| Relative imports break when a package is moved | Run `compileall` and the legacy smoke tests; rewrite relative imports explicitly. |
| DB code connects at import time | Keep `psycopg2` imports inside functions/adapters; assert headless import in the architecture test. |
| Two copies of a module drift | Shim re-exports the new module; never copy implementation. |

Rollback is per phase: revert the move commit, keep the old module, and leave the shim in place. No data migration is part of these phases.

## What is intentionally not in this plan

- Applying `0002_bot_tables.sql` to the live `agi_evolution` schema.
- Rewriting `Individual` internals. It is replaced, not refactored.
- Moving `Utils/*.txt`, `Docs/`, `data_base/`, PNG plots and other non-code artifacts.
- Introducing an `environment/physics/` module before a continuous-space world exists.
- Introducing `runtime/attention_dispatcher.py` before a functional attention model exists.
