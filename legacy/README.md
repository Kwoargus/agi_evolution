# legacy/ — замороженный архив старого кода

Этот каталог содержит **legacy-код**, который был вынесен из корня репозитория
при изоляции легаси (см. `Docs/adr/0004-legacy-isolation.md`). Актуальный стек
живёт в `agi_evolution/`.

**Правила:**

- Код здесь **не развивается** и не должен использоваться новым стеком.
  Проверка: `agi_evolution/**` не импортирует `legacy.*`.
- Импорты внутри архива приведены к префиксу `legacy.`:
  `core.` → `legacy.core.`, `models.` → `legacy.models.`, `db.` → `legacy.db.`,
  `sensors.`/`pipelines.`/`viz.`/`experiments.`/`scripts.` — аналогично.
- Шимы совместимости (реэкспорт `agi_evolution` на старых путях) **удалены**
  (решение D1-A): старые пути `core.*`, `db.bot_repository` и т.п. больше не существуют.

**Что перенесено (Потоки 2 и 3):**

| Каталог | Содержимое |
|---|---|
| `legacy/core/` | старый агент (`individual`, `world`, `objects`, `evolution`, `population`, `genome`, `instinct_evolution`, `instinct_system`, `bot_with_thinking`, `visualization`), `core/emotions`, `core/thinking`, `core/knowledge` |
| `legacy/models/` | `gan`, `instinct_gan`, `instinct_module`, `reflex_module` |
| `legacy/db/` | `connector`, `emotion_db`, `knowledge_db`, `full_dump.sql` |
| `legacy/sensors/`, `legacy/pipelines/`, `legacy/viz/` | сенсор/пайплайн/визуализация |
| `legacy/scripts/` | legacy-скрипты, импортировавшие старые пакеты |
| `legacy/db_tools/` | SQL-инструменты над **старой** схемой (`knowledge_nodes`, `emotion_respons`, …) + `add_missing_nodes.py` |
| `legacy/experiments/` | `run_evolution.py` |
| `legacy/tests/` | legacy-тесты + `run_all_tests.py` |
| `legacy/run.py` | старый универсальный лаунчер |

Запуск (если установлены тяжёлые зависимости — pygame/torch/psycopg2 и т.п.):

```bash
python3 -m legacy.experiments.run_evolution
python3 -m legacy.tests.test_gan_integration
```

Проверка целостности архива:

```bash
python3 -m compileall -q legacy
```
