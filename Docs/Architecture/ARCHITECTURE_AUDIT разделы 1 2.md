# ARCHITECTURE_AUDIT.md
# Заключительный архитектурный аудит проекта СИИ. Этап 1 — аудиторский.

> Режим: только статический анализ, чтение.
> Исходный код не изменялся. Настройки, БД, обучающие данные не менялись.
> Пакеты/зависимости не устанавливались. Тесты и сценарии, способные менять
> данные, не запускались.
>
> Ограничение валидности: фактическая работоспособность механизмов установлена
> путём анализа статической цепочки вызовов. Запуск программы/выборки не
> выполнялся — отсутствует источник `text_units.parquet` (`run.py:34`), а
> исполнение эволюционного/эмоционального контура с высокой вероятностью
 изменяет БД и состояния. Поэтому ниже даётся статический вывод; там, где
> это важно, он помеч как требующий подтверждения исполнением.

---

## РАЗДЕЛ 1. Проверка ранее обнаруженных проблем

Цель: подтвердить или опровергнуть ранее выявленные противоречия фактическими
сигнатурами методов/конструкторов и фактическими местами вызова.

---

### 1.1. `ThinkingBot` передаёт `bot_id` в `IndividualKnowledgeGraph`, не поддерживающий этот аргумент

**Ранее утверждалось:** подозрение на несовместимость сигнатуры.

**Проверено фактически:**
- Класс `IndividualKnowledgeGraph` объявлен как `@dataclass`
  (`core/knowledge/individual_knowledge_graph.py:14`).
- У него есть поле `bot_id` со значением по умолчанию
  (`core/knowledge/individual_knowledge_graph.py:27`):
  `bot_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])`.
- Конструктор создаётся автоматически dataclass; `bot_id` — валидный именованный
  аргумент конструктора.

**Вывод:** **Подозрение НЕ подтверждено. Проблемы нет.**
`IndividualKnowledgeGraph(bot_id=...)` (`core/bot_with_thinking.py:29`) —
корректный вызов.

---

### 1.2. `result.new_model` в UnderstandingEngine: несоответствие типов / структур

**Ранее утверждалось:** несоответствие между формированием ментальной модели и
присваиванием `result.new_model`, которому присваивается `Combination`.

**Проверено фактически:**
- Поле `result.new_model` объявлено в `core/thinking/understanding.py:47`:
  `new_model: Optional[Combination] = None`.
- Присваивание в `core/thinking/understanding.py:543`:
  `result.new_model = combo`, где `combo` — объект `Combination`
  (`core/knowledge/combination.py`, см. ниже).
- Тип переменной (`Optional[Combination]`) совпадает с типом присваиваемого
  значения (`Combination`). Типового несоответствия **нет**.

**Отдельная проверка — использование после присваивания:**
- Поиск `result.new_model` за пределами присваивания (`*.py`) показал, что
  поле не читается дальше в коде engine; фактическое потребление `new_model`
  вне этого присваивания **не найдено**.

**Вывод:**
- Типовое несоответствие: **НЕ подтверждено**.
- Факт без использования результата: **НЕТ ФАКТИЧЕСКОГО ИСПОЛЬЗАНИЯ**
  `result.new_model` — поле заполняется, но внешним кодом не читается.
  Классификация: **мертвое присваивание (dead write)**, потенциально
  недочёт архитектуры (нет потребителя), но не ошибка исполнения.

> Требуется подтверждение: есть ли потребитель `result.new_model` в
> `scripts/`/`tests/`, не охваченных основным движком; проверка методом
> статического glob/поиска по имени атрибута во всём репозитории.

---

### 1.3. Отсутствующий метод / ошибочное обращение

**Список подозрительных обращений, проверенных фактически:**
- `db.load_individual_graph()` (ранее найден как отсутствующий).
- Места вызова: `core/bot_with_thinking.py:69`.

**Проверено фактически:**
- `grep` по `def load_individual_graph` по репозиторию: **сообщений нет**.
- Метод `load_individual_graph` в `db/knowledge_db.py` **отсутствует**.
  Реальные методы: `load_individual_nodes`, `save_combination`,
  `save_node`, `save_edge`, `save_hypothesis`, `save_mental_model` и др.

**Вывод:** **ПОДТВЕРЖВЕНО — потенциальная ошибка. Метод отсутствует.**
`core/bot_with_thinking.py:69` вызывает несуществующий
`db.load_individual_graph()`. В `try/except` (`core/bot_with_thinking.py:63-79`)
ошибка не приводит к крашу — вызывается `print(f"[en] Loading error GKG: {e}")`,
`self.individual_graph` остаётся в исходном состоянии (`__init__`,
`core/bot_with_thinking.py:29`).

**Последствия:**
- При запуске `ThinkingBot.__init__` загрузка ИГЗ из БД молча отсутствует.
- Не влияет на основной эволюционный контур (см. раздел 2 файла).
- Классификация: **потенциальная ошибка интеграции**, низкая критичность
  (заглушена try/except), но факт: код обращается к nonexistent методу.

> Требуется подтверждение: фактический сценарий запуска `ThinkingBot`
> в `scripts/test_thinking.py`/`experiments/`.

---

### 1.4. Дублирование и повторная инициализация объектов

**Ранее утверждалось:** подозрение на повторную инициализацию в `__init__`.

**Проверено фактически** (`core/individual.py:1-101`):
```
83: self.meta_model = MetaModel(bot_id=str(id(self))[:8])
84: self.consciousness_db = ConsciousnessDB()
86: self.bot_id = bot_id or str(uuid.uuid4())[:8]
87: self.meta_model = MetaModel(bot_id=self.bot_id)
88: self.consciousness_db = ConsciousnessDB()
89: loaded = self.consciousness_db.load(self.bot_id)
```
- `MetaModel` инициализируется дважды (строки 83, 87).
- `ConsciousnessDB` инициализируется дважды (строки 84, 88).
- Первое присваивание (`:83-84`) сразу перезаписывается (`:87-88`).

**Вывод:** **ПОВТОРНАЯ ИНИЦИАЗАЦИЯ**. Первый `self.meta_model`/
`self.consciousness_db` — **мертвые объекты** (переписываются до первого
чтения). Первый `MetaModel` — dead object, второй — валидный.

**Последствие:** незначительная потеря ресурсов на этапе инициализации;
ошибки исполнения нет. Классификация: **недочёт архитектуры / неиспользуемое
присваивание**, низкая критичность.

> Требуется подтверждение: не влияет ли `str(id(self))[:8]` (строка 83)
> на семантику id сознаний; вероятно — нет, так как значение сразу заменено.

---

### 1.5. Дублирование кода и повторяющиеся структуры

**Проверено:**
- `MetaModel` — `db/consciousness_db.py`.
- `emotional_response` — `db/emotion_db.py` и `core/emotions/*.py`.
- Словари `meta_model.py` в `core/consciousness/meta_model.py` и в
  `db/` — пересечение в `consciousness_db.py`.

**Вывод (предварительный, требует доработки в Разделе 2):** частичное
дублирование интерфейсов между подсистемой сознания и уровнем хранения
(`db/consciousness_db`), а также между классами эмоционального уровня и слоем
персистентности (`db/emotion_db.py`). Точная картина пересеçений будет дана в
Разделе 2.

---

### 1.6. Итог по Разделу 1

| № | Проблема | Статус | Критичность |
|---|----------|--------|-------------|
| 1.1 | `bot_id` в `IndividualKnowledgeGraph` | НЕ подтверждено — метод принимается | нет |
| 1.2 | Типовое несоответствие `new_model` | НЕ подтверждено | нет |
| 1.2 | `result.new_model` не используется | ФАКТ (мертвое присваивание) | низкая |
| 1.3 | `db.load_individual_graph()` отсутствует | **ФАКТ** | низкая (try/except) |
| 1.4 | Повторная инициализация `MetaModel` в `__init__` | **ФАКТ** | низкая |
| 1.5 | Дублирование интерфейсов сознание↔хранилище | Предварительно | средняя |

---

Следующая часть: **Раздел 2** — адресная проверка несовместимости вызовов,
отсутствующих методов, дублирования и повторной инициализации с точки зрения
факических цепочек вызовов, а также классификация остальных ранее обнаруженых
противоречий.

---

# РАЗДЕЛ 2. Полная карта архитектуры

> Режим: только статический анализ, чтение.
> Сценарии запуска проверяются статически (фактический вызов из `if __name__`
> / entry-функции). Запуск программ не выполнялся (ср. ограничения в начале).

## 2.0. Обзор структуры репозитория

- `core/` (79 `.py`): ядро — `world`, `individual`, `population`, `evolution`,
  `genome`, подсистемы: `consciousness/`, `emotions/`, `knowledge/`,
  `thinking/`, `instinct_system.py`; `run_evolution.py` — entry-код эволюции.
- `models/` (5): `ReflexModule`, `InstinctModule`, `gan`, `instinct_gan`.
- `db/` (4): `connector`, `knowledge_db`, `consciousness_db`, `emotion_db`.
- `pipelines/`, `scripts/` (59), `sensors/`, `tests/` (13), `viz/` (2).
- `base/`: дамп/скелет БД (DDL) — не исполняемый код.
- Корневые `*.py` (`run.py`, `add_missing_nodes.py`): `run.py` —
  агрегатор; `add_missing_nodes.py` — инструмент заполнения ГЗ/БД.

```
world ── Population ── EvolutionEngine.run ── Individual.update ── ReflexModule
                                                              └─ InstinctModule
                                                              └─ EmotionSystem (if emotions_enabled)
                                                              └─ MetaModel (сознание)
   Population.get_experiences ── GAN (experience_buffer) ── EvolutionEngine
     └─ _integrate_best_patterns ── ReflexModule.rules (наилучшие особи)
```

## 2.1. Классы подсистем и их назначение

### 2.1.1. Мир и физика
- `core/world.py::World` — среда. Методы: `get_state`, `run`,
  `trigger_explosion`, `get_object_at`, `world_to_screen`. Данные:
  координатная сетка со случайными объектами (еда/хищники), вектор состояния.
  Состояние мира — фактор, на который влияет поведение бота.
  **Создаётся** в `core/run_evolution.py:48-56`: `world = World(width, height,
  world_size, cell_size, objects_config)`.
- `core/objects.py::Food`, `core/objects.py::Predator` — объекты мира.
  `Individual.update` проверяет наличие/дистанцию (строки 404–489).

### 2.1.2. Индивид (бот)
- `core/individual.py::Individual` — центральный класс. Методы:
  `update(world)`, `evaluate(world)`, `calculate_fitness()`,
  `get_experiences()`, `_perceive_others(world)`, `setInform`,
  `_grab_object`, `execute_instinct`, `_update_runaway`.
  **Создаётся**: `Population.__init__`.
- `core/instinct_system.py` — низкоуровневая система инстинктов.
- `core/genome.py::Genome` — гены бота; мутация/рекомбинация.

### 2.1.3. Рефлексы и инстинкты
- `core/models/reflex_module.py::ReflexModule` — правила «стимул→действие».
  Методы: `get_best_action(perception, thresholds)`, `add_rule`.
  Встроен в `Individual` (`core/individual.py:54`).
- `core/models/instinct_module.py::InstinctModule` — доминирующие инстинкты
  (приоритет выше рефлексов). `execute_instinct` — `core/individual.py:80`.

### 2.1.4. Эмоции
- `core/evolution.py::EmotionSystem` — движок эмоций.
- `core/emotions/emotion_graph.py::EmotionGraph`,
  `core/emotions/emotion_engine.py::EmotionEngine`,
  `core/emotions/intuition_engine.py::IntuitionEngine`.
- `core/emotions/mental_model.py` — (пересечение, см. раздел 3).
- `core/emotions/links.py`, `core/emotions/load_emotion_graph.py` —
  работа с графом эмоций; пересечение с `db/emotion_db.py`.

### 2.1.5. Мышление
- `core/thinking/understanding.py` — понимание задачи (семантика/смысл).
- `core/thinking/research.py::Research` — исследовательская подсистема
  (гипотезы, логика).
- `core/knowledge/analogy_builder.py::AnalogyBuilder`,
  `core/knowledge/analogy_engine.py::AnalogyEngine` — аналогии (по `knowledge`
  → `AnalogyBuilder`, строки 33, 68).
- `core/consciousness/meta_model.py::MetaModel` — сознание (три подмодели;
  см. 2.1.6).

### 2.1.6. Сознание (MetaModel)
- `core/consciousness/meta_model.py::MetaModel::MetaModel` — 739 строк:
  `world_model`, `social_model`, `self_model`, `PrincipleEvaluator`.
  Методы: `set_goal_from_principle`, `evaluate`, `decide`, `reflect`; поле
  `bot_id`.
- `db/consciousness_db.py::ConsciousnessDB` — персистентность сознания:
  `__init__`, `load(bot_id)`, `save(meta_model)`.

### 2.1.7. Графы знаний
- `core/knowledge/individual kgraph.py::IndividualKnowledgeGraph` —
  `@dataclass` (строки 14), поле `bot_id` (`:27`), `add_knowledge`, `add_mental_model`,
  `find_mental_models_by_properties`.
- `core/knowledge/global_knowledge_graph.py::GlobalKnowledgeGraph`,
  `core/knowledge/knowledge_node.py::KnowledgeNode`, ...

### 2.1.8. Обучение через ГМ/GAN
- `core/genome.py::Genome` — ГМ (мутация/рекомбинация).
- `core/evolution.py::EvolutionEngine` — `__init__` (создание ГМ, `Population`,
  `GAN`), `run`, `_integrate_best_patterns`.
- `models/gan.py::GAN::GAN` — GAN (Generator/Discriminator/Encoder),
  `generate_batch`, `generate_rule`.
- `core/models/reflex_module.py::ReflexModule.rules` — правила, применяемые
  ботами.

### 2.1.9. Нейросети и GAN-подсистемы
- `core/evolution.py::GanModel`, `core/instinct_evolution.py` — ГМ-модель и
  эволюция инстинктов.
- `core/evolution.py::GAN`, `models/gan.py::GAN` — генеративные модели.
- `core/models/instinct_gan.py::InstinctGAN` — GAN для инстинктов.

## 2.2. Точки входа (entry-points)

- `core/run_evolution.py:96-97` — `main()`; `core/run_evolution.py:13-97` —
  эволюция (создание `World` → `EvolutionEngine`, `run(save_to_db=False)`).
  **Фактически запускается** в `experiments/run_evolution.py`.
- `core/demo_two_bots.py` — сценарий двух ботов (эмоц.).
- `experiments/run_emotion_test.py` — тест эмоции-системы/эмоц-эволюции.
- `scripts/*.py` — 59 служебных скриптов (загрузка ГЗ/БД, генерация, тесты).

## 2.3. Создание и использование ключевых объектов (фактические цепочки)

- `EvolutionEngine.__init__` (`core/evolution.py`) создаёт `Population`,
  `GAN`, `PatternEvaluator`.
- `Population.__init__` создаёт `Individual` (строки 20-24 в `core/evolution.py`).
- `Individual.__init__` (`core/individual.py`) создаёт
  `ReflexModule`, `InstinctModule`, `EmotionSystem`, `MetaModel`,
  `ConsciousnessDB`.
- **main loop**: `EvolutionEngine.run` → `Population.evaluate_all` →
  `Individual.evaluate(world)` → `Individual.update(world)` → `ReflexModule` /
  `InstinctModule` / `EmotionSystem` / `MetaModel`; `Population.get_experiences` —
  в ГМ.

Следующая часть: **Раздел 3** — карта зависимостей (фактические вызовы/передача
данных vs. только импорт), циклические зависимости, неиспользуемые импоры,
дублирование, альтернативные реализации одной задачи.
