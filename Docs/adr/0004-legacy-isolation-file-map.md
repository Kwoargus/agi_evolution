# ADR 0004 — Дополнение: точная пофайловая карта переноса

- Status: **выполнено** (Потоки 1–3, 2026-12-29)
- Date: 2026-12-28
- Дополняет: `Docs/adr/0004-legacy-isolation.md`
- Решения закрыты:
  - **D1-A** — полная изоляция; старые пути исчезают; 23 шима удаляются (история в git).
  - **Поток 1 — вариант A** — запускаемые скрипты → `demos/` + `tools/` в корне,
    импортируемые модули → `agi_evolution/applications/**`.
  - **Untracked (.gitignore) файлы — не удалять**, переносить на диск вместе с кодом.
  - **Нейтральные утилиты `scripts/*` (13 шт.) → `tools/`**.
  - **`db/full_dump.sql` → `legacy/db/`**.
  - **Новые файлы (созданы):** `demos/run_reflex_demo.py`, `demos/run_emotion_demo.py`,
    `demos/run_reflex_scene.py`, `demos/run_emotion_scene.py` — демо-лаунчеры подсистем
    (правиловые и пространственные, по образцу `run_anomaly_scout.py`).

**Легенда столбца «Поток»:**

| Код | Поток | Куда |
|---|---|---|
| `1` | Живой код на новом стеке | `agi_evolution/applications/**`, `demos/`, `tools/` |
| `2` | Настоящее legacy | `legacy/**` |
| `3` | SQL-инструменты старой схемы | `legacy/db_tools/**` |
| `T` | Нейтральные утилиты | `tools/**` |
| `K` | Остаётся / правится на месте | `tests/**`, `run_universe.py` |
| `—` | Удалить | (D1-A) |

**Итого (фактически по репозиторию):**

| Метрика | Кол-во |
|---|---|
| Всего .py файлов в scope | 237 |
| Поток 1 | 14 |
| Поток 2 | 144 |
| Поток 3 | 11 |
| Нейтральные утилиты (T → tools/) | 13 |
| Остаётся (K) | 31 |
| Удалить (—) | 24 |
| Новые файлы (Stream 1, созданы) | +4 (`run_reflex_demo.py`, `run_emotion_demo.py`, `run_reflex_scene.py`, `run_emotion_scene.py`) |

> **Untracked-файлы** (в `.gitignore`) переезжают на диск вместе с кодом (не удаляются).
> Их перенос не отражается в git — они остаются локальными файлами в новых местах.
>
> `core/emotions/*` и `core/thinking/*`, отмеченные в §6 ADR 0004 как «только SQL
> старой схемы», физически лежат в `legacy/core/…` (Поток 2); отдельный
> `legacy/db_tools/` содержит только корневой и `scripts/*` SQL-инструменты.

---

### A. `core/`

| Source | Поток | Target | Note |
|---|---|---|---|
| `core/__init__.py` | 2 | `legacy/core/__init__.py` | legacy-реализация |
| `core/action.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/base_strategy.py` | 2 | `legacy/core/base_strategy.py` | legacy-реализация |
| `core/bodies/__init__.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/bodies/grid_body.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/body.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/bot.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/bot_genome.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/bot_with_thinking.py` | 2 | `legacy/core/bot_with_thinking.py` | legacy-реализация |
| `core/consciousness/__init__.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/consciousness/meta_model.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/consciousness/visualizer.py` | 2 | `legacy/core/consciousness/visualizer.py` | legacy-реализация |
| `core/demo_two_bots.py` | 2 | `legacy/core/demo_two_bots.py` | legacy-реализация |
| `core/emotions/augment_emotion_graph.py` | 2 | `legacy/core/emotions/augment_emotion_graph.py` | legacy-реализация |
| `core/emotions/emotion_base.py` | 2 | `legacy/core/emotions/emotion_base.py` | legacy-реализация |
| `core/emotions/emotion_classifier.py` | 2 | `legacy/core/emotions/emotion_classifier.py` | legacy-реализация |
| `core/emotions/emotion_engine.py` | 2 | `legacy/core/emotions/emotion_engine.py` | legacy-реализация |
| `core/emotions/emotion_graph.py` | 2 | `legacy/core/emotions/emotion_graph.py` | legacy-реализация |
| `core/emotions/emotion_graph_db.py` | 2 | `legacy/core/emotions/emotion_graph_db.py` | legacy-реализация |
| `core/emotions/emotion_system.py` | 2 | `legacy/core/emotions/emotion_system.py` | legacy-реализация |
| `core/emotions/event_emotion_link_embedding_generate.py` | 2 | `legacy/core/emotions/event_emotion_link_embedding_generate.py` | legacy-реализация |
| `core/emotions/generate_embeddings.py` | 2 | `legacy/core/emotions/generate_embeddings.py` | legacy-реализация |
| `core/emotions/intuition_engine.py` | 2 | `legacy/core/emotions/intuition_engine.py` | legacy-реализация |
| `core/emotions/links.py` | 2 | `legacy/core/emotions/links.py` | legacy-реализация |
| `core/emotions/load_emotion_graph.py` | 2 | `legacy/core/emotions/load_emotion_graph.py` | legacy-реализация |
| `core/emotions/mental_model.py` | 2 | `legacy/core/emotions/mental_model.py` | legacy-реализация |
| `core/emotions/train_emotion_classifier.py` | 2 | `legacy/core/emotions/train_emotion_classifier.py` | legacy-реализация |
| `core/emotions/train_emotion_gan_with_ga.py` | 2 | `legacy/core/emotions/train_emotion_gan_with_ga.py` | legacy-реализация |
| `core/emotions/train_emotion_mlp.py` | 2 | `legacy/core/emotions/train_emotion_mlp.py` | legacy-реализация |
| `core/evolution.py` | 2 | `legacy/core/evolution.py` | legacy-реализация |
| `core/executor.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/genome.py` | 2 | `legacy/core/genome.py` | legacy-реализация |
| `core/identity.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/individual.py` | 2 | `legacy/core/individual.py` | legacy-реализация |
| `core/instinct_evolution.py` | 2 | `legacy/core/instinct_evolution.py` | legacy-реализация |
| `core/instinct_system.py` | 2 | `legacy/core/instinct_system.py` | legacy-реализация |
| `core/knowledge/__init__.py` | 2 | `legacy/core/knowledge/__init__.py` | legacy-реализация |
| `core/knowledge/adapters/conceptnet_adapter.py` | 2 | `legacy/core/knowledge/adapters/conceptnet_adapter.py` | legacy-реализация |
| `core/knowledge/adapters/technet_adapter.py` | 2 | `legacy/core/knowledge/adapters/technet_adapter.py` | untracked → перенести на диск |
| `core/knowledge/analogy_builder.py` | 2 | `legacy/core/knowledge/analogy_builder.py` | legacy-реализация |
| `core/knowledge/analogy_engine.py` | 2 | `legacy/core/knowledge/analogy_engine.py` | legacy-реализация |
| `core/knowledge/combination.py` | 2 | `legacy/core/knowledge/combination.py` | legacy-реализация |
| `core/knowledge/external_loader.py` | 2 | `legacy/core/knowledge/external_loader.py` | legacy-реализация |
| `core/knowledge/function.py` | 2 | `legacy/core/knowledge/function.py` | legacy-реализация |
| `core/knowledge/generate_knowledge_graph.py` | 2 | `legacy/core/knowledge/generate_knowledge_graph.py` | legacy-реализация |
| `core/knowledge/global_knowledge_graph.py` | 2 | `legacy/core/knowledge/global_knowledge_graph.py` | legacy-реализация |
| `core/knowledge/hypothesis.py` | 2 | `legacy/core/knowledge/hypothesis.py` | legacy-реализация |
| `core/knowledge/hypothesis_generator.py` | 2 | `legacy/core/knowledge/hypothesis_generator.py` | legacy-реализация |
| `core/knowledge/hypothesis_validator.py` | 2 | `legacy/core/knowledge/hypothesis_validator.py` | legacy-реализация |
| `core/knowledge/individual_knowledge_graph.py` | 2 | `legacy/core/knowledge/individual_knowledge_graph.py` | legacy-реализация |
| `core/knowledge/knowledge_cache.py` | 2 | `legacy/core/knowledge/knowledge_cache.py` | legacy-реализация |
| `core/knowledge/knowledge_edge.py` | 2 | `legacy/core/knowledge/knowledge_edge.py` | legacy-реализация |
| `core/knowledge/knowledge_node.py` | 2 | `legacy/core/knowledge/knowledge_node.py` | legacy-реализация |
| `core/knowledge/llm_expander.py` | 2 | `legacy/core/knowledge/llm_expander.py` | untracked → перенести на диск |
| `core/knowledge/mental_model.py` | 2 | `legacy/core/knowledge/mental_model.py` | legacy-реализация |
| `core/knowledge/mental_simulation.py` | 2 | `legacy/core/knowledge/mental_simulation.py` | legacy-реализация |
| `core/knowledge/test_result.py` | 2 | `legacy/core/knowledge/test_result.py` | legacy-реализация |
| `core/mind.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/objects.py` | 2 | `legacy/core/objects.py` | legacy-реализация |
| `core/outcome.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/population.py` | 2 | `legacy/core/population.py` | legacy-реализация |
| `core/run_emotion_test.py` | 2 | `legacy/core/run_emotion_test.py` | legacy-реализация |
| `core/run_evolution.py` | 2 | `legacy/core/run_evolution.py` | legacy-реализация |
| `core/scenarios/__init__.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/scenarios/runner.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/skills/__init__.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/skills/base.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/skills/consciousness.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/skills/emotion.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/skills/instinct.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/skills/reflex.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/skills/thinking.py` | — | `— (удалить)` | ШИМ → D1-A: удалить (история в git) |
| `core/thinking/__init__.py` | 2 | `legacy/core/thinking/__init__.py` | legacy-реализация |
| `core/thinking/add_missing_nodes.py` | 2 | `legacy/core/thinking/add_missing_nodes.py` | legacy-реализация |
| `core/thinking/check_diskriminator_dataset.py` | 2 | `legacy/core/thinking/check_diskriminator_dataset.py` | legacy-реализация |
| `core/thinking/create_embeddings_kg.py` | 2 | `legacy/core/thinking/create_embeddings_kg.py` | legacy-реализация |
| `core/thinking/diagnose_dataset_and_db.py` | 2 | `legacy/core/thinking/diagnose_dataset_and_db.py` | legacy-реализация |
| `core/thinking/fix_dataset_and_add_missing.py` | 2 | `legacy/core/thinking/fix_dataset_and_add_missing.py` | legacy-реализация |
| `core/thinking/fix_dataset_and_add_nodes.py` | 2 | `legacy/core/thinking/fix_dataset_and_add_nodes.py` | legacy-реализация |
| `core/thinking/fix_dataset_ids.py` | 2 | `legacy/core/thinking/fix_dataset_ids.py` | legacy-реализация |
| `core/thinking/functional_extractor.py` | 2 | `legacy/core/thinking/functional_extractor.py` | legacy-реализация |
| `core/thinking/generate_hypothesis.py` | 2 | `legacy/core/thinking/generate_hypothesis.py` | legacy-реализация |
| `core/thinking/generate_hypothesis_with_edges.py` | 2 | `legacy/core/thinking/generate_hypothesis_with_edges.py` | legacy-реализация |
| `core/thinking/models.py` | 2 | `legacy/core/thinking/models.py` | legacy-реализация |
| `core/thinking/normalize_dataset.py` | 2 | `legacy/core/thinking/normalize_dataset.py` | legacy-реализация |
| `core/thinking/prepare_dataset_with_edges.py` | 2 | `legacy/core/thinking/prepare_dataset_with_edges.py` | legacy-реализация |
| `core/thinking/research.py` | 2 | `legacy/core/thinking/research.py` | legacy-реализация |
| `core/thinking/run_experiments.py` | 2 | `legacy/core/thinking/run_experiments.py` | legacy-реализация |
| `core/thinking/test_diskrim_dataset.py` | 2 | `legacy/core/thinking/test_diskrim_dataset.py` | legacy-реализация |
| `core/thinking/train_discriminator_with_edges.py` | 2 | `legacy/core/thinking/train_discriminator_with_edges.py` | legacy-реализация |
| `core/thinking/train_massive_for_thinking_gan.py` | 2 | `legacy/core/thinking/train_massive_for_thinking_gan.py` | legacy-реализация |
| `core/thinking/training_massiv_generator.py` | 2 | `legacy/core/thinking/training_massiv_generator.py` | legacy-реализация |
| `core/thinking/training_thinking_gan.py` | 2 | `legacy/core/thinking/training_thinking_gan.py` | legacy-реализация |
| `core/thinking/translate_properties.py` | 2 | `legacy/core/thinking/translate_properties.py` | legacy-реализация |
| `core/thinking/understanding.py` | 2 | `legacy/core/thinking/understanding.py` | legacy-реализация |
| `core/visualization.py` | 2 | `legacy/core/visualization.py` | legacy-реализация |
| `core/world.py` | 2 | `legacy/core/world.py` | legacy-реализация |
| `core/world_new.py` | 2 | `legacy/core/world_new.py` | legacy-реализация |
### B. `models/`

| Source | Поток | Target | Note |
|---|---|---|---|
| `models/__init__.py` | 2 | `legacy/models/__init__.py` | legacy (GAN/инстинкт/рефлекс) |
| `models/gan.py` | 2 | `legacy/models/gan.py` | legacy (GAN/инстинкт/рефлекс) |
| `models/instinct_gan.py` | 2 | `legacy/models/instinct_gan.py` | legacy (GAN/инстинкт/рефлекс) |
| `models/instinct_module.py` | 2 | `legacy/models/instinct_module.py` | legacy (GAN/инстинкт/рефлекс) |
| `models/reflex_module.py` | 2 | `legacy/models/reflex_module.py` | legacy (GAN/инстинкт/рефлекс) |
### C. `db/`

| Source | Поток | Target | Note |
|---|---|---|---|
| `db/bot_repository.py` | — | `— (удалить)` | ШИМ → D1-A: удалить |
| `db/connector.py` | 2 | `legacy/db/connector.py` | legacy DB-слой |
| `db/consciousness_db.py` | — | `— (удалить)` | ШИМ → D1-A: удалить |
| `db/emotion_db.py` | 2 | `legacy/db/emotion_db.py` | legacy DB-слой |
| `db/knowledge_db.py` | 2 | `legacy/db/knowledge_db.py` | legacy DB-слой |
| `db/full_dump.sql` | 2 | `legacy/db/full_dump.sql` | дамп данных 2.6МБ → legacy/db/ (решено) |
| `db/migrations/0002_bot_tables.sql` | — | `— (удалить)` | симлинк на реальную миграцию в agi_evolution |
### D. `sensors/`, `pipelines/`, `viz/`

| Source | Поток | Target | Note |
|---|---|---|---|
| `sensors/multimodal_sensor.py` | 2 | `legacy/sensors/multimodal_sensor.py` | legacy |
| `pipelines/knowledge_pipeline.py` | 2 | `legacy/pipelines/knowledge_pipeline.py` | legacy |
| `viz/app.py` | 2 | `legacy/viz/app.py` | legacy |
| `viz/plot_evolution.py` | 2 | `legacy/viz/plot_evolution.py` | legacy |
### E. `experiments/`

| Source | Поток | Target | Note |
|---|---|---|---|
| `experiments/demo_predictor.py` | 1 | `agi_evolution/applications/experiments/predictor_demo.py` | импортируемый модуль |
| `experiments/evolve_instincts.py` | 1 | `agi_evolution/applications/experiments/evolve_instincts.py` | импортируемый модуль |
| `experiments/run_evolution.py` | 2 | `legacy/experiments/run_evolution.py` | legacy лаунчер |
| `experiments/train_emotion.py` | 1 | `agi_evolution/applications/training/emotions/train_emotion.py` | импортируемый модуль |
| `experiments/train_scenario7.py` | 1 | `agi_evolution/applications/training/scenario7.py` | импортируется tests/test_genome_rule_sync.py → править импорт |
### F. `scripts/`

| Source | Поток | Target | Note |
|---|---|---|---|
| `scripts/add_article_concepts.py` | 2 | `legacy/scripts/add_article_concepts.py` | untracked → перенести на диск | legacy-скрипт |
| `scripts/add_properties_from_llm.py` | 3 | `legacy/db_tools/add_properties_from_llm.py` | только SQL старой схемы |
| `scripts/add_typed_edges_to_llm_nodes.py` | 2 | `legacy/scripts/add_typed_edges_to_llm_nodes.py` | untracked → перенести на диск | legacy-скрипт |
| `scripts/animate_emotion_learning.py` | 2 | `legacy/scripts/animate_emotion_learning.py` | legacy-скрипт |
| `scripts/blueprint_art.py` | 1 | `agi_evolution/applications/experiments/blueprint_art.py` | зависимость `visualize_invention_process` → перенесён в пакет вместе с ним (правка при исполнении) |
| `scripts/build_knowledge_graph_full.py` | 2 | `legacy/scripts/build_knowledge_graph_full.py` | untracked → перенести на диск | legacy-скрипт |
| `scripts/build_local_knowledge_graph.py` | 2 | `legacy/scripts/build_local_knowledge_graph.py` | legacy-скрипт |
| `scripts/build_quality_knowledge_graph.py` | 2 | `legacy/scripts/build_quality_knowledge_graph.py` | untracked → перенести на диск | legacy-скрипт | также SQL старой схемы |
| `scripts/check_setup.py` | T | `tools/check_setup.py` | нейтральная утилита → tools/ (решено) |
| `scripts/classify_edges.py` | 3 | `legacy/db_tools/classify_edges.py` | только SQL старой схемы |
| `scripts/clear_knowledge_graph.py` | 2 | `legacy/scripts/clear_knowledge_graph.py` | untracked → перенести на диск | legacy-скрипт | также SQL старой схемы |
| `scripts/compare_evolution_with_gan.py` | 2 | `legacy/scripts/compare_evolution_with_gan.py` | legacy-скрипт |
| `scripts/create_core_knowledge.py` | 2 | `legacy/scripts/create_core_knowledge.py` | legacy-скрипт |
| `scripts/diagnosnic_nodes.py` | T | `tools/diagnosnic_nodes.py` | нейтральная утилита → tools/ (решено) |
| `scripts/edges_properties_generates.py` | 3 | `legacy/db_tools/edges_properties_generates.py` | только SQL старой схемы |
| `scripts/emotion_scenarios.py` | 2 | `legacy/scripts/emotion_scenarios.py` | legacy-скрипт |
| `scripts/ensure_flight_primitives.py` | 1 | `tools/ensure_flight_primitives.py` | поддерживаемый инструмент |
| `scripts/extract_tuples.py` | 3 | `legacy/db_tools/extract_tuples.py` | только SQL старой схемы |
| `scripts/fetch_knowledge_sources.py` | T | `tools/fetch_knowledge_sources.py` | нейтральная утилита → tools/ (решено) |
| `scripts/final_parser.py` | 3 | `legacy/db_tools/final_parser.py` | только SQL старой схемы |
| `scripts/fix_numpy_issues.py` | T | `tools/fix_numpy_issues.py` | нейтральная утилита → tools/ (решено) |
| `scripts/fix_numpy_manual.py` | T | `tools/fix_numpy_manual.py` | нейтральная утилита → tools/ (решено) |
| `scripts/generate_1000_nodes.py` | 2 | `legacy/scripts/generate_1000_nodes.py` | legacy-скрипт |
| `scripts/generate_500_nodes.py` | 2 | `legacy/scripts/generate_500_nodes.py` | legacy-скрипт |
| `scripts/generate_concepts_with_ollama.py` | 2 | `legacy/scripts/generate_concepts_with_ollama.py` | legacy-скрипт |
| `scripts/generate_final.py` | 3 | `legacy/db_tools/generate_final.py` | только SQL старой схемы |
| `scripts/generate_properties.py` | 3 | `legacy/db_tools/generate_properties.py` | только SQL старой схемы |
| `scripts/generate_properties_ollama.py` | 3 | `legacy/db_tools/generate_properties_ollama.py` | только SQL старой схемы |
| `scripts/generate_with_mistral.py` | 2 | `legacy/scripts/generate_with_mistral.py` | legacy-скрипт |
| `scripts/generate_with_qwen.py` | 2 | `legacy/scripts/generate_with_qwen.py` | legacy-скрипт |
| `scripts/graphrag_extract_bridges.py` | T | `tools/graphrag_extract_bridges.py` | нейтральная утилита → tools/ (решено) |
| `scripts/graphrag_extract_sources.py` | 1 | `tools/graphrag_extract_sources.py` | поддерживаемый инструмент |
| `scripts/import_graphrag_to_db.py` | 3 | `legacy/db_tools/import_graphrag_to_db.py` | только SQL старой схемы |
| `scripts/import_to_db.py` | 3 | `legacy/db_tools/import_to_db.py` | только SQL старой схемы |
| `scripts/inspect_graphrag_output.py` | T | `tools/inspect_graphrag_output.py` | нейтральная утилита → tools/ (решено) |
| `scripts/install_dependencies.py` | T | `tools/install_dependencies.py` | нейтральная утилита → tools/ (решено) |
| `scripts/install_deps.py` | T | `tools/install_deps.py` | нейтральная утилита → tools/ (решено) |
| `scripts/integrated_emotion_world.py` | 2 | `legacy/scripts/integrated_emotion_world.py` | legacy-скрипт |
| `scripts/load_and_expand_knowledge.py` | 2 | `legacy/scripts/load_and_expand_knowledge.py` | legacy-скрипт |
| `scripts/load_conceptnet.py` | 2 | `legacy/scripts/load_conceptnet.py` | untracked → перенести на диск | legacy-скрипт |
| `scripts/migrate_legacy_knowledge_graph.py` | 1 | `tools/migrate_legacy_knowledge_graph.py` | поддерживаемый инструмент |
| `scripts/plot_gan_losses.py` | 2 | `legacy/scripts/plot_gan_losses.py` | legacy-скрипт |
| `scripts/plot_gan_losses_seperated.py` | 2 | `legacy/scripts/plot_gan_losses_seperated.py` | legacy-скрипт |
| `scripts/populate_all_tables.py` | 2 | `legacy/scripts/populate_all_tables.py` | legacy-скрипт |
| `scripts/run_all_tests.py` | T | `tools/run_all_tests.py` | нейтральная утилита → tools/ (решено) |
| `scripts/run_anomaly_scout.py` | 1 | `demos/run_anomaly_scout.py` | runnable CLI нового стека |
| `scripts/run_bridge_long_span.py` | 1 | `demos/run_bridge_long_span.py` | runnable CLI нового стека |
| `scripts/run_bridge_long_span_process.py` | 1 | `demos/run_bridge_long_span_process.py` | runnable CLI нового стека |
| `scripts/run_predator_deception.py` | 1 | `demos/run_predator_deception.py` | runnable CLI нового стека |
| `scripts/run_sailing_upwind.py` | 1 | `demos/run_sailing_upwind.py` | runnable CLI нового стека |
| `scripts/run_station_rescue.py` | 1 | `demos/run_station_rescue.py` | runnable CLI нового стека |
| `scripts/social_scenario.py` | 2 | `legacy/scripts/social_scenario.py` | legacy-скрипт |
| `scripts/social_scenario_evolution.py` | 2 | `legacy/scripts/social_scenario_evolution.py` | legacy-скрипт |
| `scripts/test_analogy_engine.py` | 2 | `legacy/scripts/test_analogy_engine.py` | legacy-скрипт |
| `scripts/test_conceptnet_api.py` | T | `tools/test_conceptnet_api.py` | нейтральная утилита → tools/ (решено) |
| `scripts/test_emotion_db.py` | 2 | `legacy/scripts/test_emotion_db.py` | legacy-скрипт |
| `scripts/test_emotion_system.py` | 2 | `legacy/scripts/test_emotion_system.py` | legacy-скрипт |
| `scripts/test_gan.py` | 2 | `legacy/scripts/test_gan.py` | legacy-скрипт |
| `scripts/test_gan_only.py` | 2 | `legacy/scripts/test_gan_only.py` | legacy-скрипт |
| `scripts/test_individual_graph.py` | 2 | `legacy/scripts/test_individual_graph.py` | legacy-скрипт |
| `scripts/test_instinct_evolution.py` | 2 | `legacy/scripts/test_instinct_evolution.py` | legacy-скрипт |
| `scripts/test_intuition.py` | 2 | `legacy/scripts/test_intuition.py` | legacy-скрипт |
| `scripts/test_ollama_speed.py` | T | `tools/test_ollama_speed.py` | нейтральная утилита → tools/ (решено) | untracked |
| `scripts/test_thinking.py` | 2 | `legacy/scripts/test_thinking.py` | legacy-скрипт |
| `scripts/test_understanding.py` | 2 | `legacy/scripts/test_understanding.py` | legacy-скрипт |
| `scripts/visualize_bot_evolution.py` | 2 | `legacy/scripts/visualize_bot_evolution.py` | legacy-скрипт |
| `scripts/visualize_emotion_evolution.py` | 2 | `legacy/scripts/visualize_emotion_evolution.py` | legacy-скрипт |
| `scripts/visualize_emotion_evolution_real.py` | 2 | `legacy/scripts/visualize_emotion_evolution_real.py` | legacy-скрипт |
| `scripts/visualize_gan_training.py` | 2 | `legacy/scripts/visualize_gan_training.py` | legacy-скрипт |
| `scripts/visualize_hypothesis.py` | 2 | `legacy/scripts/visualize_hypothesis.py` | legacy-скрипт |
| `scripts/visualize_instincts.py` | 2 | `legacy/scripts/visualize_instincts.py` | legacy-скрипт |
| `scripts/visualize_invention_process.py` | 1 | `agi_evolution/applications/experiments/visualize_invention_process.py` | поддерживаемый инструмент |
### G. `tests/`

| Source | Поток | Target | Note |
|---|---|---|---|
| `tests/architecture/__init__.py` | K | `tests/architecture/__init__.py` | новый стек (остаётся) |
| `tests/architecture/test_dependency_rules.py` | K | `tests/architecture/test_dependency_rules.py` | новый стек (остаётся) |
| `tests/integration/__init__.py` | K | `tests/integration/__init__.py` | новый стек (остаётся) |
| `tests/integration/test_bot_repository.py` | K | `tests/integration/test_bot_repository.py` | новый стек (остаётся) |
| `tests/integration/test_consciousness_repository.py` | K | `tests/integration/test_consciousness_repository.py` | новый стек (остаётся) |
| `tests/integration/test_emotion_repository.py` | K | `tests/integration/test_emotion_repository.py` | новый стек (остаётся) |
| `tests/integration/test_knowledge_graph_repository.py` | K | `tests/integration/test_knowledge_graph_repository.py` | новый стек (остаётся) |
| `tests/run_all_tests.py` | 2 | `legacy/tests/run_all_tests.py` | legacy-раннер |
| `tests/simple_genome_test.py` | 2 | `legacy/tests/simple_genome_test.py` | legacy-тест |
| `tests/test_analogy_builder.py` | 2 | `legacy/tests/test_analogy_builder.py` | legacy-тест |
| `tests/test_analogy_combinations.py` | 2 | `legacy/tests/test_analogy_combinations.py` | legacy-тест |
| `tests/test_anomaly_scout.py` | K | `tests/test_anomaly_scout.py` | новый стек (остаётся) |
| `tests/test_bot_stack.py` | K | `tests/test_bot_stack.py` | новый стек (остаётся) |
| `tests/test_bridge_long_span.py` | K | `tests/test_bridge_long_span.py` | новый стек (остаётся) |
| `tests/test_consciousness_blocks.py` | K | `tests/test_consciousness_blocks.py` | новый стек (остаётся) |
| `tests/test_consciousness_dispatcher.py` | K | `tests/test_consciousness_dispatcher.py` | новый стек (остаётся) |
| `tests/test_consciousness_metamodel.py` | K | `tests/test_consciousness_metamodel.py` | D1-A: убрать блок сравнения с legacy (core.consciousness, db.consciousness_db) |
| `tests/test_consciousness_ports.py` | K | `tests/test_consciousness_ports.py` | новый стек (остаётся) |
| `tests/test_consciousness_replanning.py` | K | `tests/test_consciousness_replanning.py` | новый стек (остаётся) |
| `tests/test_consciousness_safety.py` | K | `tests/test_consciousness_safety.py` | новый стек (остаётся) |
| `tests/test_emotion_subsystem.py` | K | `tests/test_emotion_subsystem.py` | новый стек (остаётся) |
| `tests/test_fire_shelter_behaviour.py` | K | `tests/test_fire_shelter_behaviour.py` | новый стек (остаётся) |
| `tests/test_flight_aggregate_search.py` | K | `tests/test_flight_aggregate_search.py` | новый стек (остаётся) |
| `tests/test_flight_role_discovery.py` | K | `tests/test_flight_role_discovery.py` | новый стек (остаётся) |
| `tests/test_functional_extractor.py` | 2 | `legacy/tests/test_functional_extractor.py` | legacy-тест |
| `tests/test_gan_integration.py` | 2 | `legacy/tests/test_gan_integration.py` | legacy-тест |
| `tests/test_genome_improvement.py` | 2 | `legacy/tests/test_genome_improvement.py` | legacy-тест |
| `tests/test_genome_rule_sync.py` | K | `tests/test_genome_rule_sync.py` | править импорт: experiments.train_scenario7 → agi_evolution.applications.training.scenario7 |
| `tests/test_hypothesis_generator.py` | 2 | `legacy/tests/test_hypothesis_generator.py` | legacy-тест |
| `tests/test_hypothesis_saving.py` | 2 | `legacy/tests/test_hypothesis_saving.py` | legacy-тест |
| `tests/test_hypothesis_validator.py` | 2 | `legacy/tests/test_hypothesis_validator.py` | legacy-тест |
| `tests/test_mental_model_save.py` | 2 | `legacy/tests/test_mental_model_save.py` | legacy-тест |
| `tests/test_predator_deception.py` | K | `tests/test_predator_deception.py` | новый стек (остаётся) |
| `tests/test_principle_module.py` | K | `tests/test_principle_module.py` | новый стек (остаётся) |
| `tests/test_real_understanding.py` | 2 | `legacy/tests/test_real_understanding.py` | legacy-тест |
| `tests/test_sailing_upwind.py` | K | `tests/test_sailing_upwind.py` | новый стек (остаётся) |
| `tests/test_setup.py` | 2 | `legacy/tests/test_setup.py` | legacy-тест |
| `tests/test_shims.py` | K | `tests/test_shims.py` | D1-A: УДАЛИТЬ (тест исчезнувших старых путей) |
| `tests/test_station_rescue.py` | K | `tests/test_station_rescue.py` | новый стек (остаётся) |
| `tests/test_task_understanding_hypotheses.py` | K | `tests/test_task_understanding_hypotheses.py` | новый стек (остаётся) |
| `tests/test_thinking_subsystem.py` | K | `tests/test_thinking_subsystem.py` | новый стек (остаётся) |
| `tests/test_universe.py` | K | `tests/test_universe.py` | новый стек (остаётся) |
| `tests/test_universe_app.py` | K | `tests/test_universe_app.py` | новый стек (остаётся) |
### H. Корень

| Source | Поток | Target | Note |
|---|---|---|---|
| `run_universe.py` | K | `run_universe.py` | канонический лаунчер нового стека (остаётся) |
| `run.py` | 2 | `legacy/run.py` | legacy-лаунчер |
| `add_missing_nodes.py` | 3 | `legacy/db_tools/add_missing_nodes.py` | SQL старой схемы |

### I. Новые файлы (Stream 1, созданы)

| Source | Поток | Target | Note |
|---|---|---|---|
| `demos/run_reflex_demo.py` | 1 | `demos/run_reflex_demo.py` | **НОВЫЙ**: демо подсистемы рефлексов (по образцу `run_anomaly_scout.py`) |
| `demos/run_emotion_demo.py` | 1 | `demos/run_emotion_demo.py` | **НОВЫЙ**: демо подсистемы эмоций (по образцу `run_anomaly_scout.py`) |
| `demos/run_reflex_scene.py` | 1 | `demos/run_reflex_scene.py` | **НОВЫЙ**: пространственная сцена рефлексов (бот на карте: блуждание, сбор еды, отход от огня) + сохраняет карту как сценарий для GUI |
| `demos/run_emotion_scene.py` | 1 | `demos/run_emotion_scene.py` | **НОВЫЙ**: пространственная сцена эмоций (события среды → оценка → смещение приоритетов) + сохраняет карту как сценарий для GUI |

---


## Правила переписывания импортов (для Потока 2)

После `git mv` всех каталогов Потока 2 под `legacy/` выполнить реврайт (самый
длинный префикс первым), затем `compileall` + архитектурный тест:

```text
from core.        -> from legacy.core.
from models.      -> from legacy.models.
from db.          -> from legacy.db.
from sensors.     -> from legacy.sensors.
from pipelines.   -> from legacy.pipelines.
from viz.         -> from legacy.viz.
from experiments. -> from legacy.experiments.
from scripts.     -> from legacy.scripts.
```

## Правки вне legacy (Поток 1 и K)

- `tests/test_genome_rule_sync.py`: `from experiments.train_scenario7 import merge_default_rules`
  → `from agi_evolution.applications.training.scenario7 import merge_default_rules`.
- `tests/test_consciousness_metamodel.py`: удалить блок сравнения с legacy.
- `tests/test_shims.py`: удалить (D1-A).
- `demos/*`, `tools/*`: убрать `sys.path.append(...)` и `# noqa: E402`, импортировать
  `agi_evolution` напрямую (запуск из корня репозитория).

## Симлинк и артефакты

- `db/migrations/0002_bot_tables.sql` → удалить (реальная миграция в `agi_evolution`).
- `models/test_gan_checkpoint.pth` → `legacy/models/` или удалить.
- `db/full_dump.sql` → `legacy/db/` (решено).

## Гейт после переноса

```bash
python3 -m compileall -q legacy agi_evolution demos tools
python3 -m unittest tests.architecture.test_dependency_rules -v
python3 -m unittest tests.test_bot_stack tests.test_genome_rule_sync -v
grep -rnE '(from|import)\s+(legacy\.)?(core|models|db|sensors|pipelines|viz|experiments|scripts)\b' agi_evolution --include='*.py'  # ожидаем пусто
```
