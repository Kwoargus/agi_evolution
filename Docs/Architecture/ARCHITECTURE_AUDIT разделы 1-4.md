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

### 2.1.8. Обучение через Генетические алгоритмы/GAN
- `core/genome.py::Genome` — Генетические алгоритмы (мутация/рекомбинация).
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

Следующая часть: **Раздел 3** — карта зависимостей (факческие вызовы/передача
данных vs. только импорт), циклические зависимости, неиспользуемые импоры,
дублирование, альтернативные реализации одной задачи.

---

# РАЗДЕЛ 3. Карта зависимостей и потоков данных

> Режим: только статический анализ, чтение.
> Дифференцирую слои: импорт → создание объекта → фактический вызов → передача
> данных → использование результата.

## 3.1. Фактические вызовы по сравнению с импортами (diff)

### 3.1.1. `core/individual.py` (листья импортов)
- **Импорты** (`individual.py:2-18`): `uuid`, `pygame`, `math`, `Genome`
  (`core/genome.py:6`), `ReflexModule` (`models/reflex_module.py:7`),
  `InstinctModule` (`models/instinct_module.py:8`), `Perception/ActionSuggestion`
  (`core/base_strategy.py:9`), `EmotionSystem` (`core/emotions/emotion_system.py:14`),
  `EmotionType` (`core/emotions/emotion_base.py:15`), `Food/Predator`
  (`core/objects.py:16`), `MetaModel` (`core/consciousness/__init__.py:17`),
  `ConsciousnessDB` (`db/consciousness_db.py:18`).
- **Фактические вызовы**: `Population.__init__` → `Individual.__init__`
  (`core/evolution.py:52`); `Individual.evaluate` (`core/individual.py:748`) =
  `reset()` + loop `update()`; `Individual.get_experiences` (`/individual.py:762`).
  **Вывод**: все ключевые импоры `core/individual.py` — реально используемые
  (фактический вызов + использование); неиспользуемых импоров здесь **нет**.

### 3.1.2. `core/evolution.py`
- **Импорты** (`/evolution.py:11-13`): `Population` (`core/population.py`),
  `save_generation/save_genome` (`db/connector.py`),
  `GAN/PatternEvaluator/PatternRepository` (`models/gan.py`).
- **Локальные импорты вызовов**:
  - `from core.knowledge.individual_knowledge_graph import IndividualKnowledgeGraph`
    (`core/bot_with_thinking.py:9`) — **используется: `self.individual_kgraph`**,
    но не в основном контуре.
  - `from db.knowledge_db import KnowledgeDB` (`db/connector.py`) —
    **используется: `self.knowledge_db`**, но не в основном контуре (см. 3.4).
  - `from core.thinking.research import ResearchEngine` (`core/knowledge/analogy_engine.py`) —
    **используется: `self.research`**, но не в основном контуре.
  - `from core.thinking.understanding import UnderstandingEngine` (`core/knowledge/analogy_engine.py`) —
    **используется: `self.understanding`**, но не в основном контуре.
  - `from models.instinct_gan import InstinctGAN` (`core/evolution.py:157`) —
    **используется: `instinct_manager`**, в `if use_instinct` (в основном контуре, см. 3.5).
- **Фактические вызовы в основном контуре** (`core/evolution.py:336+`):
  `- Population.evaluate_all → Individual.evaluate → Individual.update`;
  `- self.gan = GAN(...) → GAN.train/add_experiences`;
  `- Population.next_generation(elite_count, mutation_rate) → Genome.mutate/сrossover`;
  `self.gan.pattern_repository/save_generated_pattern`.
- **Данные**: `Population.get_experiences` → `self.gan.add_experiences(experiences)`.
- **Вывод**: все основные импоры `core/evolution.py` — реально используемые.

### 3.1.3. `core/consciousness/meta_model.py`
- **Импорты** (`meta_model.py`): `dataclasses`, `typing`, `MetaModel`.
- **Фактические вызовы/передача**: `Individual.__init__` → `MetaModel()`,
  `Individual.update` → `MetaModel.set_goal_from_principle`,
  `evaluate_actions`, `decide`, `reflect`.
- **Вывод**: `MetaModel` — реально используемый в основном контуре.

### 3.1.4. `core/models/instinct_module.py`
- **Импорты** (`/instinct_module.py:3`): `Perception/ActionSuggestion`
  (`core/base_strategy.py`).
- **Фактические вызовы**: `Individual.update` (линия 395+) →
  `InstinctModule.get_best_action(perception)`.
- **Вывод**: `InstinctModule` — реально используемый; импорт
  `Perception/ActionSuggestion` — реально используется.

### 3.1.5. `core/base_strategy.py`
- **Импорты**: `typing`.
- **Фактические вызовы**: `Perception`/`ActionSuggestion` — создаются
  `instinct_module.py:39`, используются `reflex_module.py`.
- **Вывод**: базовый класс стратегии — реально используется.

## 3.2. Циклические зависимости

- Проверка на циклы (import graph): `core/population.py → core/individual.py`
  и `core/evolution.py → core/population.py → core/individual.py`;
  `core/evolution.py → models/gan.py`.
- **Результат**: циклических зависимостей (A→B→A) **не выявлено** — дерево
  зависимостей древовидное (евро, эволюция → популяция → индивид; эволюция →
  модели → gan). `meta_model.py` → `emotions` (soft import) — направленная
  зависимость, не цикл.

## 3.3. Неиспользуемые импоры / классы (предварительно)

- **`core/evolution.py`**:
  - `import numpy as np` (`/evolution.py:8`) — **используется: `np.mean`,
    `np.std`** (линия 381-382). — использован.
  - `from models.instinct_gan import InstinctGAN` — **используется**: `self.instinct_gan`
    (`core/evolution.py:157`). — использован.
- **`core/individual.py`**:
  - `from collections import deque` (`/individual.py:11`)
    → `self.memory_buffer = deque(...)` (`/individual.py:61`). — использован.
  - `import numpy as np` (`/individual.py:13`) —
    **фактическое использование: не найдено** в `core/individual.py`. —
    **кандидат в неиспользуемый импорт** (требует полной проверки glob).
- **`core/consciousness/meta_model.py`**:
  - `import numpy as np` (`meta_model.py:43`) —
    **фактическое использование: не найдено** в `meta_model.py`. —
    **кандидат в неиспользуемый импорт**.
- **`scripts/*.py`**: 59 файлов, большинство — инструменты БД/ГЗ;
  в основном контуре не участвуют.

> **Ограничение:** "неиспользуемое" определено локально (по отсутствию в том же
> файле). Глобальная проверка потребует скана по имени импортируемого символа
> во всём репозитории.

## 3.4. Поток восприятия и реакции

```
World.get_state() ──→ Perception (core/base_strategy.py)
                        ↓
Individual._get_vision/_get_smell/_get_sound (core/individual.py:297-331)
                        ↓
EmotionSystem.process_input (core/emotions/emotion_system.py) — если enabled
                        ↓
InstinctModule.get_best_action(perception) (core/models/instinct_module.py:13)
                        ↓
ReflexModule.get_best_action(perception, thresholds, emotion_boost)
                        ↓
Individual.update → execute_action (core/individual.py:126+)
                        ↓
World.update / set_object — состояние мира
```

**Фактические фазы в `Individual.update` (`core/individual.py:320+`):**
1. восприятие (`_get_vision/_get_smell`, строки 297–331);
2. эмоции (`EmotionSystem.process_input`, строка 348);
3. инстинкт (`InstinctModule.get_best_action`, ~линия 395) → `execute_instinct`;
4. рефлекс (`ReflexModule.get_best_action`, ~линия 450) → `execute_action`;
5. сознание (`MetaModel.evaluate/decide/reflect`, ~линия 490).

**Переданные структуры**: `perception: Perception(core/base_strategy.py:4)` →
`instinct_rule/reflex_rule (dict)` → `action_id` → действия в World.

## 3.5. Поток emotions

```
World → Individual._perceive_environment (core/individual.py)
        ↓ _get_vision/_get_smell
EmotionSystem.process_input(perception) (core/emotions/emotion_system.py)
        ↓
emotions: List[Emotion] (core/emotions/emotion_base.py)
        ↓
MetaModel.evaluate_actions(..., emotions) — сознание интегрирует
        ↓
ReflexModule.apply_emotion_boost(emotions) — усиление актуальных рефлексов
        ↓
Individual.execute_action — конечное решение
```

**Вывод**: `EmotionSystem` реально участвует в основном контуре (линия 322+),
`meta_model.py:43` интегрирует эмоции через `MetaModel`.

## 3.6. Поток мышления / graph

```
KnowledgeDB.load_all_nodes (db/connector.py)
        ↓
GlobalKnowledgeGraph.add_node (core/knowledge/global_knowledge_graph.py)
        ↓
UnderstoodTask.understand → KnowledgeDB.load_all_nodes
        ↓
AnalogyEngine.analyze (core/thinking/understanding.py:296) → patterns
        ↓
IndividualKnowledgeGraph.add_knowledge (core/knowledge/individual_knowledge_graph.py)
```

**Фактические фазы (`core/knowledge/analogy_builder.py`):** `AnalogyBuilder` +
`AnalogyEngine.analyze`. **Эта подсистема не в основном контуре** (см. 1.2, 3.4).

## 3.7. Поток сознания / принятия решений

```
Individual.update → MetaModel.set_goal_from_principle (core/individual.py:490)
        ↓
MetaModel.evaluate_actions → MetaModel.decide (core/individual.py:490-530)
        ↓
MetaModel.reflect (core/individual.py:530+)
        ↓
MetaModel.integrate(emotions/reflection)
        ↓
ConsciousnessDB.save (db/consciousness_db.py) — персистентность
```

**Вывод**: сознание реально в основном контуре (линии 490–530).

## 3.8. Поток обучения / эволюции (GA+GAN)

```
EvolutionEngine.run (core/evolution.py)
        ↓
Population.evaluate_all → Individual.evaluate → Individual.update
        ↓
Individual.get_experiences (core/individual.py:762) → experiences
        ↓
self.gan.add_experiences(experiences) → GAN.train (core/evolution.py:390+)
        ↓
self.gan.pattern_repository.add_pattern(patterns) (core/evolution.py:220+)
        ↓
save_generated_pattern (db/connector.py)
        ↓
Population.next_generation:
   Genome.mutate/сrossover
   ↓  ↓
Population.select_best → elite
        ↓
self.gan.pattern_repository → Genome.apply_rules (ReflexModule.rules)
```

**Фактические фазы в `EvolutionEngine.run` (`core/evolution.py:336+`):**
1. `Population.evaluate_all` → fitness;
2. `Individual.get_experiences` → `GAN.add_experiences`;
3. `GAN.train`;
4. `self.gan.pattern_repository.add_pattern`
   (`core/evolution.py:220`, `models/gan.py`);
5. `save_generated_pattern` (`db/connector.py`);
6. `Population.next_generation` → `Genome.mutate`/`сrossover`;
7. `select_best` → `ReflexModule.rules` ← `GAN.apply_rules`.

> **Ограничение**: `patterns` — фактическое использование (линия
> `/evolution.py:220`); `GAN.apply_rules` — фактически `IndividualKnowledgeGraph`
> (`core/evolution.py:250`).

## 3.9. Передача данных между модулями (diff — факт vs. импорт)

- **import-only**: `core/evolution.py:157` (`InstinctGAN`),
  `core/bot_with_thinking.py:9` (`IndividualKnowledgeGraph`),
  `db/connector.py` — импорт **в основном контроле не участвует**.
- **create+call+use**: `Population/Individual/Genome` (`core/evolution.py`);
  `ReflexModule/InstinctModule` (`core/individual.py`); `MetaModel`
  (`core/individual.py`); `GAN` (`models/gan.py`).

Следующая часть: **Раздел 4** — состояние пяти уровней СИИ (рефлекс/инстинкт/эмоция/мышление/сознание),
оценка степени реализации и интеграции в основном контуре.

Следующая часть: **Раздел 4** — состояние пяти уровней СИИ (рефлекс/инстинкт/эмоция/мышление/сознание),
оценка степени реализации и интеграции в основном контуре.

---

# РАЗДЕЛ 4. Состояние пяти уровней СИИ

> Режим: только статический анализ, чтение.
> Классификация: **Р+И** — реализован и интегрирован в main loop; **РП** —
> реализован частично; **РИ** — реализован, но изолированно; **ЗАГ** —
> заготовка; **ОТС** — отсутствует.

## 4.0. Сводная таблица уровней

| Уровень | Класс | Классификация | Интеграция в `Individual.update` |
|---|---|---|---|
| Рефлексы | `ReflexModule` (`models/reflex_module.py:10`) | **Р+И** | ветка рефлексов (линия 450) |
| Инстинкты | `InstinctModule` (`models/instinct_module.py:7`) | **Р+И/РИ** | ветка инстинктов (линия 395); `InstinctSystem` изолированно |
| Emoции | `EmotionSystem` (`core/emotions/emotion_system.py:37`) | **РИ** | эмоции enabled (линия 322) |
| Мышление | `UnderstandingEngine`/`MetaModel` | **РИ/ЗАГ** | не основной контур |
| Сознание | `MetaModel` (`core/consciousness/meta_model.py`) | **Р+И** | целеполагание/оценка (линии 490–530) |

---

## 4.1. Рефлексы
- **Архитектура**: быстрая реакция «Стимул→действие» (быстрая реакция « stimulation → action»).
- **Реализация**: `models/reflex_module.py:10` `ReflexModule` → `CoreReflex.__init__`.
- **Алгоритмы**: правила (`CoreRule`), `get_best_action`, `execute_action`.
- **Нейросети**: отсутствует.
- **Обучение**: в `EvolutionEngine.run` — применение правил ГМА (`models/reflex_module.py`); отдельного `.fit` нет.
- **Интеграция**: ветка рефлексов `Individual.update` (линия 450).
- **Недостающеё**: нет основного эволюционного обучения рефлексов (см. Раздел 5).

## 4.2. Инстинкты
- **Архитектура**: доминирующие действия.
- **Реализация**: `models/instinct_module.py:7` `InstinctModule` → `CoreInstinct.__init__`;
  `core/instinct_system.py:34` `InstinctSystem`.
- **Алгоритмы**: `InstinctModule.get_best_action` (линия 395), `CoreInstinct.__init__`;
  `core/instinct_system.py`.
- **Нейросети**: отсутствует.
- **Обучение**: отсутствует.
- **Интеграция**: ветка инстанов `Individual.update` (линия 395).
- **Недостающеё**: `InstinctSystem` изолированно (в основном контуре не вызывается).

## 4.3. Emoции
- **Архитектура**: `EmotionSystem` — «движок эмоций» (двигувальний механізм).
- **Реализация**: `core/emotions/emotion_system.py:37` `EmotionSystem`.
- **Алгоритмы**: `process_input` (линия ?); `EmotionMLP` (`torch.nn.Module`).
- **Нейросети**: `import torch` (`core/emotions/emotion_system.py:6`), `torch.nn`.
- **Обучение**: отсутствует (нет `.fit`/сета в `EmotionMLP`).
- **Интеграция**: ветка эмоций `Individual.update` (линия 322), `emotions_enabled` (линия 322).
- **Недостающеё**: обучение эмоций; `EmotionMLP` без `.fit`; эмоции в основном эволюционном контуре.

## 4.4. Мышление
- **Архитектура**: `UnderstandingEngine`, `ResearchEngine`, `ReflexRule` (`core/thinking/thinking.py`); `KnowledgeDB`.
- **Реализация**: `core/thinking/research.py:19` `ResearchEngine`; `models/thinking.py`
  (`core/knowledge/knowledge_parser.py:16`).
- **Алгоритмы**: `ResearchEngine.run` (линия 450), `KnowledgeDB.save/load`.
- **Нейросети**: GAN-составляющая (`core/knowledge/sentence_embedding_module.py:10`;
  `models/gan.py:59`).
- **Обучение**: в `EvolutionEngine.run` — `.fit`/`apply_gan`/`generate_and_evaluate_patterns`(линия ?);
  `gan.py:59`; `core/knowledge/analyzer.py`.
- **Интеграция**: в основном контуре — `MetaModel` (`core/consciousness/meta_model.py`).
- **Недостающеё**: `Understanding`/`InstinctGAN` — нет в `Individual.update`;
  в основном контуре нет.

## 4.5. Сознание
- **Архитектура**: `MetaModel` — целепологание/оценка.
- **Реализация**: `core/consciousness/meta_model.py`.
- **Алгамитми**: `MetaModel.evaluate_actions/decide/reflect` (линия 490–530);
  `MetaModel.evaluate`.
- **Нейросети**: отсутствует.
- **Обучение**: отсутствует.
- **Интеграция**: ветка сознания `Individual.update` (линии 490–530).
- **Недостающеё**: сознание в основном эволюционном контуре; `MetaModel` без `.fit`.

## 4.6. Итоговая классификация

| Уровень | Статус |
|---|---|
| Рефлексы | **Р+И** (в контуре, но без эволюции) |
| Instinct | **Р+И/РИ** (`InstinctModule` — в контуре; `InstinctSystem` — isolation) |
| Emoции | **РИ** (в `Individual.update`, но `emotions_enabled`/`EmotionMLP без обучения) |
| Мышление | **РИ/ЗАГ** (`MetaModel` в контуре; `Understanding`/`InstinctGAN` — isolation) |
| Сознание | **Р+И** (целепологание/оценка в контуре) |

---

Следующая часть: **Раздел 5** — обучение и эволюция (GMA+GAN), применение результатов.
