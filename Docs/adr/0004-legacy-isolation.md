# ADR 0004: Изоляция legacy в каталог `legacy/`

- Status: accepted; **Потоки 1–3 выполнены** (2026-12-29):
  Stream 1 — живой код → `agi_evolution/applications/**`, `demos/`, `tools/`; Stream 2 — legacy → `legacy/`;
  Stream 3 — SQL-инструменты → `legacy/db_tools/`; D1-A (удаление шимов). Каталоги `core/`, `models/`, `db/`,
  `sensors/`, `pipelines/`, `viz/`, `scripts/`, `experiments/` удалены из корня.
- Date: 2026-12-28
- Reframed from: `Docs/adr/0002-legacy-migration-plan.md` (статус *proposed; not executed*).
  ADR 0002 предполагал пофайловую миграцию legacy **внутрь** `agi_evolution/` фазами
  с шимами. Этот ADR заменяет стратегию: сначала **изолировать** весь старый код в
  `legacy/` одним понятным движением, а пофайловую миграцию нужных частей в
  `agi_evolution/` (фазы 5-6 ADR 0002) выполнять позже и точечно.
- Related: `Docs/adr/0001-bot-mind-body-boundary.md`, `Docs/adr/0003-consciousness-architecture.md`,
  `docs/REPORT_AGI_IMPLEMENTATION.md`, `docs/*_SUBSYSTEM.md`.

---

## 1. Контекст (проверенные факты)

1. **Новый стек самодостаточен.** `agi_evolution/**` не содержит ни одного импорта
   старых пакетов (`core`, `models`, `db`, `sensors`, `pipelines`, `viz`,
   `scripts`, `experiments`). Проверено `tests/architecture/test_dependency_rules.py`
   (`test_new_stack_does_not_import_legacy_packages` — ok).
2. **Шимов внутри `agi_evolution` нет.** Ни один не-`__init__` модуль не является
   реэкспортом; все `__init__.py` реэкспортируют свои же подмодули. Старые пути
   живут только **вне** `agi_evolution`.
3. **Часть `core/*` и `db/*` — чистые шимы** (23 файла), реэкспорт `agi_evolution`.
4. **Двоякая роль строки `agi_evolution`.** В legacy-файлах она означает либо
   Python-пакет (`import agi_evolution…`), либо **имя PostgreSQL-схемы**
   (`INSERT INTO agi_evolution.knowledge_nodes …`). Второе — не код-зависимость.
5. **Смешение.** Каталоги `scripts/` и `experiments/` содержат как legacy, так и
   живой код поверх нового стека (последние коммиты — демо-сценарии). Блэнкет-перенос
   `scripts/` → `legacy/` похоронит рабочие инструменты.
6. **Старые таблицы — тоже legacy.** SQL-инструменты пишут в таблицы
   `knowledge_nodes` / `knowledge_edges` / `emotion_respons` / … — старую схему;
   новые таблицы — `knowledge_graph_nodes` / `knowledge_graph_edges`
   (`migrations/0004_knowledge_thinking.sql`), мост old→new —
   `scripts/migrate_legacy_knowledge_graph.py`.
7. **Baseline зелёный** (на момент ADR):
   - `tests.architecture.test_dependency_rules` — 5/5 ok
   - `tests.test_shims` — 13/13 ok
8. **Артефакты:** `db/migrations/0002_bot_tables.sql` — симлинк на реальную
   миграцию в `agi_evolution/infrastructure/persistence/migrations/`.
9. **Untracked (в `.gitignore`) файлы, присутствующие на диске:**
   `core/knowledge/adapters/technet_adapter.py`, `core/knowledge/llm_expander.py`,
   `scripts/{add_article_concepts,add_typed_edges_to_llm_nodes,build_knowledge_graph_full,
   build_quality_knowledge_graph,clear_knowledge_graph,test_ollama_speed,load_conceptnet}.py`.
   Их перенос не отражается в git — их судьба решается отдельно (оставить на диске
   в `legacy/` или удалить).

---

## 2. Три потока (решение)

| Поток | Что это | Куда |
|---|---|---|
| **1. Живой код на новом стеке** | файлы, импортирующие `agi_evolution` и реально работающие | `agi_evolution/applications/…` (импортируемые модули) и `demos/` + `tools/` (runnable) |
| **2. Настоящее legacy + шимы** | старая реализация, избыточная данными и тестами, плюс 23 шима | `legacy/…` (с сохранением структуры пакетов) |
| **3. Legacy-инструменты данных/БД** | SQL-скрипты над **старой** схемой (без импорта пакета) | `legacy/db_tools/` (архив пайплайна данных) |

Дополнительно вводится разграничение:
- `legacy/` — **замороженный архив**, не развивается, не должен импортироваться из `agi_evolution`.
- `demos/`, `tools/` — поддерживаемые runnable-скрипты поверх нового стека.

---

## 3. Целевой layout

```text
agi_evolution/                 # новый стек (не трогается этим ADR, кроме импортов тестов)
demos/                         # NEW: runnable демо-сценарии нового стека
tools/                         # NEW: операционные инструменты над живой/новой схемой
legacy/
├── README.md                  # NEW: что это, почему заморожено, как запускать
├── core/
│   ├── ...                    # старый агент, мир, эволюция, шимы, emotions/, thinking/, knowledge/
├── models/                    # gan.py, instinct_gan.py, instinct_module.py, reflex_module.py
├── db/                        # connector.py, emotion_db.py, knowledge_db.py, full_dump.sql
├── sensors/                   # multimodal_sensor.py
├── pipelines/                 # knowledge_pipeline.py
├── viz/                       # app.py, plot_evolution.py
├── scripts/                   # legacy-скрипты, импортирующие старые пакеты
├── db_tools/                  # SQL-скрипты старой схемы (поток 3)
├── experiments/               # run_evolution.py
└── tests/                     # legacy-тесты + run_all_tests.py
```

---

## 4. Поток 2 — пофайлово: `legacy/`

### 4.1 `core/` (98 .py) → `legacy/core/`

| Файл | Роль | Куда |
|---|---|---|
| `__init__.py`, `knowledge/__init__.py`, `thinking/__init__.py` | маркеры пакетов | `legacy/core/…` |
| `action.py`, `body.py`, `bot.py`, `bot_genome.py`, `executor.py`, `identity.py`, `mind.py`, `outcome.py` | ШИМ → `agi_evolution` | `legacy/core/…` (или удалить, см. §7 D1) |
| `bodies/__init__.py`, `bodies/grid_body.py` | ШИМ | `legacy/core/bodies/…` |
| `skills/{__init__,base,reflex,instinct,emotion,thinking,consciousness}.py` | ШИМ | `legacy/core/skills/…` |
| `scenarios/{__init__,runner}.py` | ШИМ | `legacy/core/scenarios/…` |
| `consciousness/{__init__,meta_model}.py` | ШИМ | `legacy/core/consciousness/…` |
| `base_strategy.py` | legacy-дубль Perception/ActionSuggestion | `legacy/core/base_strategy.py` |
| `bot_with_thinking.py` | legacy Individual+thinking | `legacy/core/bot_with_thinking.py` |
| `consciousness/visualizer.py` | legacy-визуализатор | `legacy/core/consciousness/visualizer.py` |
| `demo_two_bots.py` | legacy demo | `legacy/core/demo_two_bots.py` |
| `evolution.py` | legacy GA | `legacy/core/evolution.py` |
| `genome.py` | legacy flat genome | `legacy/core/genome.py` |
| `individual.py` | legacy Individual (pygame+DB+GAN) | `legacy/core/individual.py` |
| `instinct_evolution.py` | legacy GA+GAN тренер | `legacy/core/instinct_evolution.py` |
| `instinct_system.py` | legacy torch-инстинкт | `legacy/core/instinct_system.py` |
| `objects.py`, `world.py`, `world_new.py` | legacy pygame-мир | `legacy/core/…` |
| `population.py` | legacy population | `legacy/core/population.py` |
| `visualization.py` | legacy training viz | `legacy/core/visualization.py` |
| `run_emotion_test.py`, `run_evolution.py` | legacy-лаунчеры | `legacy/core/…` |
| `emotions/*.py` (16) | legacy эмоции + SQL-инструменты | `legacy/core/emotions/…` |
| `thinking/*.py` (23) | legacy мышление + SQL-инструменты | `legacy/core/thinking/…` |
| `knowledge/*.py` (21) | legacy граф/аналогии/гипотезы | `legacy/core/knowledge/…` |

### 4.2 `models/` (5 .py) → `legacy/models/`
`__init__.py`, `gan.py`, `instinct_gan.py`, `instinct_module.py`, `reflex_module.py`.
Артефакт `models/test_gan_checkpoint.pth` — перенести рядом или удалить (бинарный
чекпоинт, не код).

### 4.3 `db/` → `legacy/db/`

| Файл | Роль | Куда |
|---|---|---|
| `connector.py` | legacy DB-хелперы (схема старых таблиц) | `legacy/db/connector.py` |
| `emotion_db.py` | legacy emotion DB | `legacy/db/emotion_db.py` |
| `knowledge_db.py` | legacy knowledge DB (используется legacy-тестами) | `legacy/db/knowledge_db.py` |
| `bot_repository.py`, `consciousness_db.py` | ШИМ → `agi_evolution` | `legacy/db/…` (или удалить, §7 D1) |
| `full_dump.sql` | дамп данных (2.6 МБ) | `legacy/db/full_dump.sql` **или** `legacy/data/` |
| `migrations/0002_bot_tables.sql` | симлинк на реальную миграцию | удалить (реальная миграция в `agi_evolution`) |

### 4.4 `sensors/`, `pipelines/`, `viz/` → `legacy/`
- `sensors/multimodal_sensor.py` → `legacy/sensors/multimodal_sensor.py`
- `pipelines/knowledge_pipeline.py` → `legacy/pipelines/knowledge_pipeline.py`
- `viz/app.py`, `viz/plot_evolution.py` → `legacy/viz/…`

### 4.5 `experiments/` → частично `legacy/`
- `experiments/run_evolution.py` (legacy, `NOLOGIC`, импортирует `core`+`models`) → `legacy/experiments/run_evolution.py`
- Остальные 4 файла — Поток 1 (см. §5).

### 4.6 `scripts/` → Поток 2 (39 файлов, импортируют старые пакеты) → `legacy/scripts/`
`add_article_concepts.py`*, `add_typed_edges_to_llm_nodes.py`*, `animate_emotion_learning.py`,
`build_knowledge_graph_full.py`*, `build_local_knowledge_graph.py`,
`build_quality_knowledge_graph.py`*§3, `clear_knowledge_graph.py`*§3,
`compare_evolution_with_gan.py`, `create_core_knowledge.py`, `emotion_scenarios.py`,
`generate_1000_nodes.py`, `generate_500_nodes.py`, `generate_concepts_with_ollama.py`,
`generate_with_mistral.py`, `generate_with_qwen.py`, `integrated_emotion_world.py`,
`load_and_expand_knowledge.py`, `load_conceptnet.py`*, `plot_gan_losses.py`,
`plot_gan_losses_seperated.py`, `populate_all_tables.py`, `social_scenario.py`,
`social_scenario_evolution.py`, `test_analogy_engine.py`, `test_emotion_db.py`,
`test_emotion_system.py`, `test_gan.py`, `test_gan_only.py`, `test_individual_graph.py`,
`test_instinct_evolution.py`, `test_intuition.py`, `test_thinking.py`,
`test_understanding.py`, `visualize_bot_evolution.py`, `visualize_emotion_evolution.py`,
`visualize_emotion_evolution_real.py`, `visualize_gan_training.py`,
`visualize_hypothesis.py`, `visualize_instincts.py`.

`*` — untracked (в `.gitignore`), `§3` — также подпадает под Поток 3.

---

## 5. Поток 1 — пофайлово: живой код на новом стеке

| Source | Target | Примечание |
|---|---|---|
| `run_universe.py` | **остаётся в корне** | канонический лаунчер; упомянут в `docs/PLAN_CONSCIOUSNESS.md`, `docs/SCENARIO7_SHELTER_NOTES.md` |
| `experiments/demo_predictor.py` | `agi_evolution/applications/experiments/predictor_demo.py` | импортируемый модуль |
| `experiments/evolve_instincts.py` | `agi_evolution/applications/experiments/evolve_instincts.py` | импортируемый модуль |
| `experiments/train_emotion.py` | `agi_evolution/applications/training/emotions/train_emotion.py` | импортируемый модуль |
| `experiments/train_scenario7.py` | `agi_evolution/applications/training/scenario7.py` | **импортируется** `tests/test_genome_rule_sync.py` → обновить импорт |
| `scripts/run_anomaly_scout.py` | `demos/run_anomaly_scout.py` | runnable CLI |
| `scripts/run_predator_deception.py` | `demos/run_predator_deception.py` | runnable CLI |
| `scripts/run_station_rescue.py` | `demos/run_station_rescue.py` | runnable CLI |
| `scripts/run_bridge_long_span.py` | `demos/run_bridge_long_span.py` | runnable CLI |
| `scripts/run_bridge_long_span_process.py` | `demos/run_bridge_long_span_process.py` | runnable CLI |
| `scripts/run_sailing_upwind.py` | `demos/run_sailing_upwind.py` | runnable CLI |
| `scripts/visualize_invention_process.py` | `agi_evolution/applications/experiments/visualize_invention_process.py` | импортируемый модуль |
| `scripts/ensure_flight_primitives.py` | `tools/ensure_flight_primitives.py` | пишет в новую схему (idempotent) |
| `scripts/graphrag_extract_sources.py` | `tools/graphrag_extract_sources.py` | конвейер GraphRAG |
| `scripts/migrate_legacy_knowledge_graph.py` | `tools/migrate_legacy_knowledge_graph.py` | мост old→new, **поддерживаемый** |

Правило: в `demos/` и `tools/` убрать хак `sys.path.append(...)` и `# noqa: E402` —
импортировать `agi_evolution` напрямую (запуск из корня репозитория).

**Новые демо-лаунчеры (созданы в рамках этого ADR):**

| Файл | Подсистема | Запуск |
|---|---|---|
| `demos/run_reflex_demo.py` | Рефлексы: пороговые правила «стимул → реакция» (реальный `ReflexSkill`) | `python3 demos/run_reflex_demo.py --open` |
| `demos/run_emotion_demo.py` | Эмоции: оценка события (`Appraisal`) и смещение приоритетов (реальный `EmotionSkill`) | `python3 demos/run_emotion_demo.py --open` |
| `demos/run_reflex_scene.py` | **Рефлексы в пространстве:** бот на карте блуждает, собирает еду (`rf-food-smell`) и отходит от костров (`rf-fire-avoid`); сохраняет карту как сценарий для GUI | `python3 demos/run_reflex_scene.py --open` |
| `demos/run_emotion_scene.py` | **Эмоции в пространстве:** события среды (хищник, огонь, еда, раненый соплеменник) → оценка `EmotionSkill` и смещение приоритетов; сохраняет карту как сценарий для GUI | `python3 demos/run_emotion_scene.py --open` |

Все — по образцу `scripts/run_anomaly_scout.py` (кадры + сводный лист + GIF + MP4 + HTML + JSON).

---

## 6. Поток 3 — legacy-инструменты данных (SQL над старой схемой) → `legacy/db_tools/`

Файлы без импорта пакета, только SQL по схеме `agi_evolution` (старые таблицы
`knowledge_nodes`, `knowledge_edges`, `emotion_respons`, `trigger_event`,
`event_emotion_link`, `generations`, `mental_models`):

`scripts/add_properties_from_llm.py`, `scripts/classify_edges.py`,
`scripts/edges_properties_generates.py`, `scripts/extract_tuples.py`,
`scripts/final_parser.py`, `scripts/generate_final.py`, `scripts/generate_properties.py`,
`scripts/generate_properties_ollama.py`, `scripts/import_graphrag_to_db.py`,
`scripts/import_to_db.py`, `add_missing_nodes.py` (корень),
`core/emotions/{augment_emotion_graph,emotion_system,event_emotion_link_embedding_generate,generate_embeddings,load_emotion_graph,train_emotion_gan_with_ga,train_emotion_mlp}.py`,
`core/thinking/{add_missing_nodes,check_diskriminator_dataset,create_embeddings_kg,diagnose_dataset_and_db,fix_dataset_and_add_missing,fix_dataset_and_add_nodes,fix_dataset_ids,generate_hypothesis,generate_hypothesis_with_edges,test_diskrim_dataset}.py`,
`viz/plot_evolution.py`.

> Замечание: `core/emotions/*` и `core/thinking/*` уже попадают в `legacy/core/…`
> (§4.1); под Поток 3 их можно дополнительно пометить тегом `db_tools` в
> `legacy/README.md`, физически не дублируя. Отдельно в `legacy/db_tools/`
> выносятся только корневые и `scripts/*` файлы.

---

## 7. Шимы и обратная совместимость (решение D1)

**РЕШЕНО: D1-A (полная изоляция).**

- **D1-A (полная изоляция) — ВЫБРАНО:** все старые пути (`core`, `models`, `db`, …)
  исчезают; 23 шима **удаляются** (история остаётся в git). `tests/test_shims.py`
  удаляется, `tests/test_consciousness_metamodel.py` правится (перестаёт ссылаться
  на `core.consciousness`/`db.consciousness_db`). Самый чистый корень.
- ~~**D1-B (совместимость):**~~ отклонено — оставляло бы shim-пакеты `core/` и `db/`
  в корне.

Точная пофайловая карта переноса по этому решению: см.
`Docs/adr/0004-legacy-isolation-file-map.md` (дополнение).

---

## 8. Судьба тестов (пофайлово)

### 8.1 Остаются в `tests/` (новый стек, 20 файлов + `architecture/*`, `integration/*`)
`test_anomaly_scout.py`, `test_bot_stack.py`, `test_bridge_long_span.py`,
`test_consciousness_blocks.py`, `test_consciousness_dispatcher.py`,
`test_consciousness_ports.py`, `test_consciousness_replanning.py`,
`test_consciousness_safety.py`, `test_emotion_subsystem.py`,
`test_fire_shelter_behaviour.py`, `test_flight_aggregate_search.py`,
`test_flight_role_discovery.py`, `test_predator_deception.py`,
`test_principle_module.py`, `test_sailing_upwind.py`, `test_station_rescue.py`,
`test_task_understanding_hypotheses.py`, `test_thinking_subsystem.py`,
`test_universe.py`, `test_universe_app.py`, `architecture/*`, `integration/*`.

### 8.2 Смешанные — требуют правки

| Тест | Правка |
|---|---|
| `test_genome_rule_sync.py` | `from experiments.train_scenario7 import merge_default_rules` → `from agi_evolution.applications.training.scenario7 import merge_default_rules` |
| `test_consciousness_metamodel.py` | убрать блок сравнения с legacy (`core.consciousness`, `db.consciousness_db`) или переключить на `legacy.core…` (если D1-B/D1-A с шимами в legacy) |
| `test_shims.py` | удалить (D1-A) или переключить на `legacy.*` (если шимы сохранены) |

### 8.3 Legacy-тесты → `legacy/tests/` (12 файлов)
`simple_genome_test.py`, `test_analogy_builder.py`, `test_analogy_combinations.py`,
`test_functional_extractor.py`, `test_gan_integration.py`, `test_genome_improvement.py`,
`test_hypothesis_generator.py`, `test_hypothesis_saving.py`, `test_hypothesis_validator.py`,
`test_mental_model_save.py`, `test_real_understanding.py`, `test_setup.py`.
Плюс `tests/run_all_tests.py` (legacy-раннер) → `legacy/tests/run_all_tests.py`.

---

## 9. Судьба лаунчеров и корневых файлов

| Файл | Судьба |
|---|---|
| `run_universe.py` | **остаётся** в корне (новый стек) |
| `run.py` | legacy-лаунчер (гоняет `scripts/test_gan.py`, `experiments/run_evolution.py`, `tests/test_genome_improvement.py`) → `legacy/run.py` |
| `add_missing_nodes.py` | SQL-инструмент → `legacy/db_tools/add_missing_nodes.py` |

---

## 10. Правила переписывания импортов (при `git mv` + реврайт)

Применять «самый длинный префикс первым». После каждого шага — `compileall` + архитектурный тест.

```text
from core.        -> from legacy.core.
from models.      -> from legacy.models.
from db.          -> from legacy.db.
from sensors.     -> from legacy.sensors.
from pipelines.   -> from legacy.pipelines.
from viz.         -> from legacy.viz.
from experiments. -> from legacy.experiments.       (кроме moved в applications — там абсолютный новый путь)
from scripts.     -> from legacy.scripts.           (если внутри legacy есть такие импорты)
```

Отдельно (Поток 1), в перенесённых файлах:
```text
from experiments.train_scenario7 import ...         -> from agi_evolution.applications.training.scenario7 import ...
```
И удалить `sys.path.append(...)`/`# noqa: E402` из `demos/*`, `tools/*`.

Относительные импорты внутри `legacy/core/**` привести к абсолютным `legacy.core.**`
(не оставлять `from .knowledge_node`, указывающие наружу перемещённого каталога).

---

## 11. Верификация (гейт после каждого шага)

```bash
python3 -m compileall -q legacy agi_evolution demos tools
python3 -m unittest tests.architecture.test_dependency_rules -v
python3 -m unittest tests.test_bot_stack tests.test_genome_rule_sync -v
# legacy smoke (только если ставим цель «legacy ещё запускается»):
python3 -m compileall -q legacy
```

Дополнительно — статическая проверка, что новый стек не тянет legacy:
```bash
grep -rnE '(from|import)\s+(legacy\.)?(core|models|db|sensors|pipelines|viz|experiments|scripts)\b' agi_evolution --include='*.py'
# ожидаем: пусто
```

Для шагов, трогающих БД, — `tests.integration.test_*_repository` (изолированная схема).

---

## 12. Порядок (фазы)

| Фаза | Действие | Гейт |
|---|---|---|
| L0 | Freeze: зафиксировать `git status`, прогнать baseline | архитектурный тест + `test_shims` + `test_bot_stack` зелёные |
| L1 | Поток 1: `experiments/*` → `applications/`, `scripts/run_*` → `demos/`, tools → `tools/`; править импорт в `test_genome_rule_sync` | новый стек собирается; тесты зелёные |
| L2 | Поток 3: SQL-инструменты → `legacy/db_tools/` | `compileall`; дампы не трогаются |
| L3 | Поток 2: `git mv core models db sensors pipelines viz experiments legacy/` + реврайт импортов `legacy.*` | `compileall legacy`; архитектурный тест |
| L4 | Поток 2: legacy-скрипты и legacy-тесты → `legacy/` | `compileall legacy` |
| L5 | D1: удалить шимы и `db/migrations` симлинк (D1-A) **или** оставить shim-пакеты (D1-B); создать `legacy/README.md` | архитектурный тест; grep по новому стеку пуст |
| L6 | Пометить ADR 0002 как `superseded by ADR 0004` | — |

---

## 13. Откат

Откат пофазный: `git revert`/`git restore` коммита фазы, старые пути остаются на
месте. Никакой миграции данных в эти фазы не входит.

---

## 14. Решения (все закрыты)

1. **D1 — решено: D1-A** (полная изоляция; старые пути исчезают; 23 шима удаляются) — §7.
2. **Цели Потока 1 — решено: вариант A** — запускаемые скрипты → `demos/` + `tools/`
   в корне; импортируемые модули → `agi_evolution/applications/**`.
3. **Untracked-файлы (§1.9) — решено: не удалять**, переносить на диск вместе с кодом.
4. **`db/full_dump.sql` — решено: `legacy/db/`**.
5. **Нейтральные утилиты `scripts/*` (13 шт.) — решено: → `tools/`**
   (`blueprint_art`, `check_setup`, `diagnosnic_nodes`, `fetch_knowledge_sources`,
   `fix_numpy_issues`, `fix_numpy_manual`, `graphrag_extract_bridges`,
   `inspect_graphrag_output`, `install_dependencies`, `install_deps`, `run_all_tests`,
   `test_conceptnet_api`, `test_ollama_speed`).

Точная пофайловая карта по этим решениям: `Docs/adr/0004-legacy-isolation-file-map.md`.

---

## 15. Что сознательно НЕ входит

- Переписывание внутренностей `Individual` (он заменяется, а не рефакторится).
- Применение DDL-миграций к живой схеме `agi_evolution`.
- Перенос `Docs/`, `docs/`, `data_base/`, `Utils/*.txt`, `png/`, PNG-графиков.
- Удаление данных из БД.
