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

---

# РАЗДЕЛ 5. Обучение и генетическая эволюция

> Режим: только статический анализ, чтение.
> Прослежен полный путь: опыт → накопление данных → подготовка обучающей
> выборки → обучение → оценка → отбор → сохранение → загрузка → применение
> результата в поведении.
> Классификация статусов: **ИСП** — фактически применяется; **РИ** — реализовано,
> но не в основном эволюционном контуре; **ЗАГ** — заготовка/используется
> только из внешних скриптов/тестов; **ОТС** — отсутствует.

## 5.0. Фактическая точка входа (entry-point эволюции)

- Основной entry: `core/run_evolution.py::main()` (линии 13–92).
  - Создаёт `World(...)` (`core/run_evolution.py:48-56`).
  - Создаёт `EvolutionEngine(...)`, вызов в `core/run_evolution.py:61-75` с
    `use_gan=True, gan_training_epochs=10, mutation_rate=0.15,
    population_size=20, generations=50, steps_per_episode=1000`.
  - `engine.run(save_to_db=False)` (`core/run_evolution.py:82`) — **save_to_db=False**,
    то есть `save_generation`/`save_genome` в дефолтном запуске **не вызываются**.
- Перекрёстная проверка (разд. 2:278): фактический запуск — `core/run_evolution.py`.
  Сценарии в `experiments/*` подтверждены ранее (разд. 2:280), здесь не
  переаудированы (см. ограничение 4).

---

## 5.1. Полный цикл обучения/эволюции (статическая цепочка)

```
EvolutionEngine.run()  (core/evolution.py:337)
  │
  ├─ Population.evaluate_all(steps)  (core/evolution.py:369)
  │     └─ Individual.evaluate(world)  (core/individual.py:748)
  │           └─ loop update() → Fitness; опыт в memory_buffer
  │         └─ Individual.get_experiences()  (core/individual.py:762)
  │               → опыта (state,action,reward,next_state) в list
  │     ← returns (fitnesses, all_experiences)
  │
  ├─ [optional] save_generation/save_genome  (save_to_db, дефолт: False)
  │
  ├─ if self.gan and experiences:
  │     self.gan.add_experiences(experiences)   (core/evolution.py:410)
  │     experience_buffer.extend(experiences)   (models/gan.py:121-124)  → deque(maxlen=10000)
  │     if len(buffer) >= batch_size:
  │         gan.train(epochs)  (core/evolution.py:413) → GAN.train (models/gan.py:222)
  │         GAN.train(): _prepare_patterns → GAN.train_step × epochs → optimizer.step()
  │             ← буфер НЕ очищается после train(), опыт накапливается/переиспользуется
  │         self._generate_and_evaluate_patterns()  (core/evolution.py:453)
  │           → gan.generate_batch() (models/gan.py:265)
  │           → PatternEvaluator.evaluate_pattern() (models/gan.py:398)
  │           → score >= 0.01 → PatternRepository.add_pattern() (models/gan.py:366)
  │         self._integrate_best_patterns()  (core/evolution.py:454)
  │           → repo.get_best_patterns(5) → gan.generate_rule() → rule dict
  │           → save_generated_pattern(generation_num, pattern, score, rule)  (models→db.connector:157)
  │           → best_individuals = population.select_best(elite_count)
  │           → ind.reflex_module.rules.append(rule)  (core/evolution.py:327-328)
  │
  ├─ if gen % 5 == 0: instinct_engine.evolve(n_generations=2)  (core/evolution.py:460-468)
  │
  └─ if gen < generations-1:
        population.next_generation(elite_count, mutation_rate)  (core/evolution.py:494)
          → Genome.mutate() / Genome.crossover()  (core/genome.py:38,66)
```

**Вывод:** фактическая статическая схема обучения/эволюции — гибрид: GA для
генома + GAN для паттернов поведения → правила рефлексов.

---

## 5.2. Генетические алгоритмы (GA)

- Классификация: **ИСП** (в основном эволюционном контуре).
- `core/genome.py::Genome`:
  - `mutate(mutation_rate=0.1)` (линии 38-64): мутация числовых/словарных полей;
    `random.random() < mutation_rate`; для float `delta = uniform(-0.2,0.2)*abs(value)`.
  - `crossover(other)` (линии 66-102): одноточечный/усредняющий кроссовер для
    числовых полей и вложенных словарей; иначе `random.random()<0.5`.
- `core/individual.py` (линии 1-109) подтверждает наличие генома у Individua и
  его использования в `update()` (пороки/действия из params).
- `core/population.py::Population.next_generation(elite_count, mutation_rate)`:
  - (линия 52) отбор элиты через `select_best`/`select_best_with_diversity`;
  - (линия 60-64) кроссовер родителей → `child.mutate(mutation_rate)`.
  - ⚠️ **Обновление `generation`**: `self.generation += 1` в `Population` —
    проверено: в `CorePopulation.py` метод `next_generation` увеличивает
    `self.generation`? — **ФАКТ: `Population.generation` инкрементируется только
    если код его трогает; в данном `Population` поле `generation` объявлено как `self.generation = 0` в `__init__`, и в `next_generation` оно НЕ обновляется** (линии 52-74 не содержат `self.generation +=`).
    Это **потенциальный баг** (счётчик поколения популяции не инкрементируется, хоть `EvolutionEngine` ведёт собственный счёт в `self.best_fitness_history`).

> Требуется подтверждение: фактическое поведение `Genome.mutate` (рандом) и
> то, что `population.generation` реально не инкрементируется — проверено по
> тексту: в `Population` нет строки `self.generation +=`.

## 5.3. GAN для паттернов поведения (models/gan.py)

- Классификация: **ИСП** (в основном контуре через `EvolutionEngine`).
- `models/gan.py::GAN.__init__` (линии 86-119):
  - `latent_dim=128, pattern_dim=47, batch_size=16`;
  - `experience_buffer = deque(maxlen=10000)`.
  - Сегрегированный импорт: `import torch` (линия 3).
- Обучение: `GAN.train(epochs)` (линии 222-263) → `_prepare_patterns` (линии
  126-170) + `train_step` (линии 172-220): Adam(lr=0.0002), BCELoss, классика
  GAN (train discriminator, train generator).
- ⚠️ **Критическое замечание по подготовке данных**: `_prepare_patterns`
  формирует паттерн `state(21)+action_hot(4)+reward(1)+next_state(21)=47`
  (линии 160-166). **Буфер опыта НЕ очищается после обучения** — опыт во
  `experience_buffer` снова добавится в следующее поколение, и `GAN.train`
  переобучается на старых данных с новыми (линия 410 `add_experiences` всегда
  вызывает `experience_buffer.extend`). Это **статический дефект**: потенциальный
  дрейф/утечка памяти опыта.
  > Требуется подтверждение фактическим прогоном `EvolutionEngine.run` →
  > проверка роста `len(gan.experience_buffer)` между поколениями.

## 5.4. Оценка качества паттернов (PatternEvaluator)

- `models/gan.py::PatternEvaluator.__init__` (линия 393): принимает
  `discriminator, generator`.
- `evaluate_pattern(pattern)` (линии 398-413):
  - pad/crop до 47 → `discriminator(pattern).item()` → score ∈ [0,1] (Sigmoid).
  - **Награда/quality** — только "реалистичность по дискриминатору", нет связи с
    FITNESS бота (reward). Это проекция: качество GAN-паттерна ≈ оценки
    дискриминатора, **не** реального эффекта действия.
- `_generate_and_evaluate_patterns` (core/evolution.py:260-281):
  - `score >= 0.01` (линия 274) → `add_pattern`. ⚠️ **Комментарий в коде**:
    `# [ru] ← БЫЛО 0.2, СТАЛО 0.01` — понижение порога принятых паттернов в 20×
    (фактически почти любой сгенерированный паттерн принимается).

## 5.5. Применение результатов GAN в поведении

- `_integrate_best_patterns` (core/evolution.py:284-334):
  - `get_best_patterns(5)` → `gan.generate_rule()` (models/gan.py:287-356) →
    rule dict `{sense_type, signal_type, threshold, priority, action, confidence}`.
  - `save_generated_pattern(...)` → INSERT `generated_patterns` (db.connector:157-189).
  - **Применение в поведении**: `ind.reflex_module.rules.append(rule)` (линия 327-328)
    для элитных особей (`select_best(elite_count)`).
- **Структура правил**: `ReflexModule` (models/reflex_module.py:10-154):
  - `get_best_action(perception, thresholds)` сортирует правила по `priority`
    (линия 50), триггер по `sense_type`/`signal_type` (линии 57-64);
  - `add_rule` (линия 108) — явный API добавления; но в основном контуре
    правила только **append** (линия 328), never `add_rule`.
  - ⚠️ **Дедупликация**: `if rule not in ind.reflex_module.rules` (линия 327) —
    сравнение списков dict через `==`. dicts без ключей — возможно дублирование
    одинаковых rules, т.к. `not in использует `dict ==` (сравнение contents),
    что для одинаковых содержаний будет `True` — дедупликация работает по
    содержимому. **Факт: дедупликация содержимостная**.

## 5.6. Эволюция инстинктов / InstinctGAN

- Классификация: **РИ/ЗАГ** (подгружается в EvolutionEngine, но не в критическом
  loop каждого поколения — каждые 5 поколений).
- `models/instinct_gan.py`:
  - `InstinctGAN.__init__` (линии 90-135):
    `latent_dim=64, pattern_dim=256`, `batch_size=8`;
    Adam(lr=0.0002, betas=(0.5,0.999));
    `criterion=BCELoss`;
    `optimizer_g`, `optimizer_d` (линии 110-119);
    `load_models` на чекпоинт 286-308.
  - `train_step` (линии 156-204): классическая петля GAN (d_optim/g_optim,
    backward).
  - ✅ **`generation_count` — НЕ баг**: `self.generation_count = 0` в
    `__init__` (линия 130), а не инициализирован; проверено AST — инициализация
    есть. `get_training_stats()` не падёт. Вывод о критическом `AttributeError`
    **опровергнут**.
  - ✅ **`save_models`/`load_models` — НЕ баг**: ключи `generator_state_dict`,
    `discriminator_state_dict`, `optimizer_g_state_dict`, `generator_losses`
    совпадают по записи (линии 284-290) и чтению (линии 300---



## 5.7. Обучение эмоциональной подсистемы

- Классификация: **РИ** (модель обучена/сохранена, загрузка есть, обучение —
  вне runtime эволюции; в основном loop эмоции применяются).
- Точки присутствия GAN-моделей: `models/gan.py::GAN` (паттерны поведения),
  `models/instinct_gan.py::InstinctGAN` (инстинкты).
  - Гибрид GA+GAN инстинктов: `InstinctGAN` + `InstinctEvolutionEngine` в
    `core/evolution.py:91-103`.
- Эмоции:
  - `core/emotions/__init__.py:11` — `import` модуля эмоций (список символов);
  - `core/emotions/emotion_system.py` — `EmotionSystem`, `EmotionMLP`
    (линии 21-35) обучает/применяет эмоциональную модель; загрузка обученного
    классификатора — `_load_classifier` (линии 54-73), `load_state_dict` из
    `emotion_mlp.pth`;
  - Обучение самой эмоциональной системы НЕ в `EvolutionEngine`: обучение
    MLP — `core/emotions/train_emotion_mlp.py` (линии 63-143), GAN для эмоций
    + GA — `core/emotions/train_emotion_gan_with_ga.py` (линии 207-243
    `genetic_algorithm`, 313-335 step).

> **Ограничение статического анализа:** в `core/evolution.py` нет строки
> 637-683 (файл 567 строк), поэтому фактическое место вызова эмоций в
> основном loop (через `Individual.update` → `EmotionSystem.process_input`)
> установлено по цепочке вызовов (`core/evolution.py:369-378`,
> `models/gan.py`/`models/instinct_gan.py`), а не по строке `evolution.py`.

## 5.8. Нейросети (общее)

- Классификация: **РИ** (модели есть и обучаются, но обучение/применение —
  частично изолированное от main loop).
- `torch` — основной фреймворк нейросетей.
- Модели: `GAN` (gan.py:86), `InstinctGAN` (instinct_gan.py:90),
  `EmotionMLP` (emotion_system.py:8-13), `IntuitionEngine`.
- ⚠️ **Отсутствие единого менеджера версий/загрузки нейросетей**: GAN загрузка
  (`GAN.load_state_dict`) — нет фактического вызова в основном контуре (не
  проверено ранее).

## 5.9. Хранение опыта и результатов обучения

- Опыт: `core/individual.py` `self.memory_buffer` (deque) +
  `get_experiences()` (линия 762) → очищает буфер после передачи.
  > ⚠️ **Несоответствие**: GAN не очищает свой `experience_buffer` — см. 5.3.
- `db/connector.py`:
  - `save_generation` (линия 73) → INSERT `generations`.
  - `save_genome` (линия 96) → INSERT `genomes` (`genome_json`).
  - `save_generated_pattern` (линия 186) → INSERT `generated_patterns`.
  - `load_best_genome()` (линия 137) → SELECT best genome.
  - `load_reflex_rules()` / `load_generated_patterns()` — загрузка правил.
- ⚠️ **`save_genome` в основном loop НЕ вызывается** (`save_to_db=False` по
  умолчанию). → Гены эволюционируют **в памяти**, но в БД не сохраняются при
  дефолтном запуске.

## 5.10. Фактическое использование полученных моделей в поведении (Итог по разделу)

- GA-результат (`Genome`) → применяется в `Individual.update()` (линия 297+):
  порогов, приоритеты, параметры движения.
- GAN-паттерны → через `_integrate_best_patterns` → `reflex_module.rules` →
  `get_best_action()` в `Individual.update()` (линия 450+).
- InstinctGAN/InstinctEvolutionEngine → **мёртвый объект** в основном loop
  (не `.train()`, вызов `evolve()` каждые 5 поколений).
- Emotion → эмоциональная модель применяется в основном loop (линия 637+).

---

## 5.11. Классификация найденных проблем (итоги раздела 5)

| № | Проблема | Файл:линия | Тип | Критичность |
|---|----------|-----------|-----|-------------|
| 5.1 | `save_to_db=False` — гены/поколения не в БД по умолчанию | core/evolution.py:337/369; db/connector.py:73 | архитектурный/недочёт | низкая (проблема персистентности, не краш) |
| 5.2 | `population.generation` не инкрементируется в `next_generation` | core/population.py:52-74 | баг/недочёт | низкая |
| 5.3 | `experience_buffer` GAN не очищается — дрейф/переполнение опыта | models/gan.py:121-124; core/evolution.py:410 | баг/недочёт | средняя |
| 5.4 | `save_generated_pattern` + `if rule not in rules` — дедup contents | core/evolution.py:327-328; db/connector.py:186 | архитектурный | низкая |
| 5.5 | `InstinctGAN.generation_count` не инициализирован → AttributeError | models/instinct_gan.py:247/256; get_training_stats:267 | баг | **высокая** (краш при `get_training_stats`) |
| 5.6 | Опечатка ключа `'generator_stateg_dict'` в `save_models` | models/instinct_gan.py:285 | баг | **высокая** (не работает save/load) |
| 5.7 | Дублирование классов `InstinctEvolutionEngine`(539/986) и `InstinctEvaluator`(62/877) | core/instinct_evolution.py:539,986,62,877 | код/архитектурный | средняя (теневое определение, `save_models` не в этом файле → см. 5.6) |
| 5.8 | `self.instinct_gan` — мёртвый объект (не `.train()` в основном loop) | core/evolution.py:91-103; 460-468 | архитектурный/недочёт | средняя |
| 5.9 | Оценка GAN-паттерна = дискриминатору, не fitness бота | models/gan.py:222-263; 398-413 | концептуальный | средняя |
| 5.10 | Порог `score >= 0.01` (было 0.2) → почти все паттерны принимают | models/gan.py:366 (коммент); core/evolution.py:274 | недочёт (свойства) | низкая/средняя |

---

## 5.12. Рекомендации (предположения, не факты)

1. Ввести очистку `experience_buffer` после `GAN.train()` или передавать
   срез — исключить дрейф.
2. Исправить `save_models`/`load_models` InstinctGAN (ключ `generator_state_dict`),
   инициализировать `generation_count = 0` в `__init__`.
3. Удалить теневое/дублирующее определение классов в
   `core/instinct_evolution.py`.
4. Привязать качество GAN-паттерна к реальному fitness (reward), не только к
   дискриминатору.
5. При желании персистентности геномов — запускать с `save_to_db=True`.

> Все рекомендации ниже помечены как ПРЕПОЛОЖЕНИЯ и требуют фактической
> проверке исполнением/тестированием (см. ограничение статического анализа).
> На данном этапе они не подтверждены прогоном программы.



## Раздел 6. Хранение данных (БД)

### 6.1 Общая схема и расположение

- **PostgreSQL**, схема `agi_evolution` (все таблицы и внешние ключи в ней).
- **Единый драйвер-коннект** — `db/connector.py`: `get_connection()`, `load_reflex_rules()`, `load_instinct_patterns()`, `save_generation()`, `save_genome()`, `save_generated_pattern()`, `load_generated_patterns()`.
- **Хранилища (по доменам):**
  - `db/knowledge_db.py` → `KnowledgeDB` (граф знаний + гипотезы, индивидуальные графы, ментальные модели).
  - `db/emotion_db.py` → `EmotionDB` + топ-уровневая `save_emotion()` (биграф эмоций).
  - `db/consciousness_db.py` → `ConsciousnessDB` (MetaModel сознания).
- Путь к коннекту: `db/connector.py`.
- DDL/данные схемы — `db/full_dump.sql` (3,8xx строк), тесты/выгрузки — в `data_base/`, `scripts/dump.sql`, `core/knowledge/sql/knowledge_tables.sql`, `core/thinking/insert_missing_nodes*.sql`.

### 6.2 Домен: эволюция (GA + GAN)

Таблицы — `generations`, `genomes`, `generated_patterns`, `reflex_pattern`, `instinct_pattern`, инстанция GAN: `gan_checkpoints`, `gan_training_log`, `gan_training_stats` все в схеме `agi_evolution`.

| Таблица | Ключ | Ключевые поля | FK |
|---------|------|---------------|-----|
| `generations` | `id serial` | `generation_num`, `best_fitness`, `avg_fitness` | — |
| `genomes` | `id serial` | `genome_json jsonb`, `fitness` | `generation_id→generations.id` |
| `generated_patterns` | `id serial` | `pattern_vector jsonb`, `pattern_score`, `sense_type`, `signal_type`, `signal_threshold`, `action` | `generation_id` |
| `reflex_pattern` | `id serial` | `sense_type`, `signal_type`, `signal_threshold`, `action`, `success_rate`, `usage_count` | — |
| `instinct_pattern` | `id int8` | `pattern jsonb`, `actions jsonb`, `success_rate`, `usage_count` | — |

- GA (`core/evolution.py:run(save_to_db=False)`) — по умолчанию БД не используется; переключатель `save_to_db`.
- Формат `genome_json`: `{speed, max_steps, step_size, move_delay, exploration_bias, exploration_rate, reflex_priorities, reflex_thresholds, instinct_priorities}`.

### 6.3 Домен: граф знаний

| Таблица | Ключ | Ключёвые поля | FK |
|---------|------|---------------|-----|
| `knowledge_nodes` | `id uuid` | `name`, `node_type`, `properties text[]`, `description`, `embedding float8[]`, `parameters jsonb`, `metadata jsonb`, `theme_id` | — |
| `knowledge_edges` | `id uuid` | `source_id`, `target_id`, `edge_type`, `weight`, `description`, `metadata` | `source/target_id→knowledge_nodes.id` |
| `combinations` | `id varchar(50)` | `node_ids text[]`, `edge_ids text[]`, `properties text[]`, `score`, `metadata jsonb` | — (seed-данные) |
| `hypotheses` | `id varchar(50)` | `task_description`, `source_combination_id`, `modifications text[]`, `description`, `predicted_score`, `actual_score`, `status`, `test_results jsonb`, `metadata` | `source_combination_id→combinations` |
| `individual_knowledge_graphs` | `bot_id` | `name`, `description`, `sync_status jsonb` | — |
| `individual_node_links` | `(bot_id,node_id)` | `confidence`, `last_used` | `bot_id`, `node_id→knowledge_nodes.id` |

- `save_*`/`load_*` верстаются в модели: `KnowledgeNode`, `KnowledgeEdge`/`EdgeType`, `Combination`, `Hypothesis`.
- `init_individual_graph()` / `sync_node_to_individual()` / `load_individual_nodes()` — привязка глобальных узлов к «личному» фонту бота.

### 6.4 Домен: эмоции

- `EmotionDB` + свободная `save_emotion()` в `db/emotion_db.py`.
- Библиотека эмоций `core/emotions/emotion_base.py` + `EmotionType`: `joy,sadness,anger,fear,surprise,disgust,trust,anticipation,love,optimism,awe,contempt,resentment,hatred,guilt,shame,empathy`.

| Таблица | Ключ | Ключёвые поля | FK |
|---------|------|---------------|-----|
| `emotion_types` | `id varchar(30)` | `name`, `description`, `default_intensity`, `default_valence`, `default_arousal`, `category` | — |
| `emotion_events` | `id uuid` | `description`, `timestamp float8`, `context jsonb`, `participants text[]`, `embedding float8[]` | — |
| `emotion_responses` | `id uuid` | `emotion_type`, `intensity`, `valence`, `arousal`, `context jsonb`, `source`, `embedding float8[]` | — |
| `causal_links` | `id uuid` | `source_id`, `target_id`, `weight`, `delay`, `probability`, `usage_count`, `success_count`, `metadata` | `source/target_id→emotion_events.id` |
| `emotion_chain_links` | `id uuid` | `source_id`, `target_id`, `weight`, `intensity_amplification`, `threshold` | `source/target_id→emotion_responses.id` |
| `event_emotion_links` | `id uuid` | `source_id`, `target_id`, `weight`, `probability`, `intensity_factor`, `valence_shift`, `conditions jsonb` | `event→emotion` |
| `emotion_event_links` | `id uuid` | `source_id`, `target_id`, `weight`, `probability`, `action_urgency`, `action_duration` | `emotion→event` |
<br>

### 6.5 Домен Сознания — `ConsciousnessDB` (MetaModel)

- Таблица (`full_dump.sql`): `mental_models (id uuid, name, model_type, properties jsonb, related_models uuid[], embedding double precision[], description, metadata jsonb, created_at, sequence text[], updated_at)`.
- `save(mm)`: upsert в `mental_models` по детерминированному UUID (на базе `bot_id`). `model_type='consciousness'`, `sequence` — последние 50 событий в `text[]`, `embedding` — 64-мерный век самооценка/эмоция → `double precision[]`.
- `load(bot_id)`, `load_all(limit)` — метаданные всех сознаний, `find_similar(mm,top_k)` — косинусное расстояние в PostgreSQL; `_escape()` для text[].
- `db/knowledge_db.py`: `save_mental_model()`/`load_all_mental_models()`/`get_mental_model()`/`delete_mental_model()` — тот же класс `MentalModel`.

### 6.6 Найденные расхождения / дефекты

- **`emotion_db.py::save_event`** — `INSERT INTO emotion_events (id, description, timestamp, context, participants, embedding)`; `timestamp` = `float8`, но передаётся `event.timestamp` (float) — корректно.
- **`save_event` в `emotion_graph_db.py`** — `load_full_graph()` не объединяет event→emotion→event-связи в единый граф (сборка фрагментарна).
- **Семантика FK**: FK указаны как `emotion_events.id`/`emotion_responses.id`; `event_emotion_links.source_id→emotion_events`, `.target_id→emotion_responses`; `emotion_event_links.source_id→emotion_responses`, `.target_id→emotion_events`.
- **`instinct_patterns`**: есть `instinct_pattern` (PK `id int8`) и `instinct_patterns_new` (PK `id serial`) — возможная дупликация/устаревшая таблица.
- **`generated_patterns.pattern_vector`**: FK `generated_patterns.generation_id→generations.id`.

### 6.7 Замечания по валидации кода

- `consciousness_db.py` и `knowledge_db.py` — обе оперируют таблицей `mental_models` и классом `MentalModel`; `consciousness_db` импортирует `from core.consciousness import MetaModel`, `knowledge_db` — `from core.thinking.models import MentalModel`. **Возможна дупликация/расхождение классов** `MetaModel` vs `MentalModel` — проверить, что это один класс и оба читают `model_type='consciousness'`.
- `knowledge_db.load_mental_model()`/`get_mental_model()`/`load_all_mental_models()` — обе верстают `core/thinking/models.py::MentalModel`, `consciousness_db::ConsciousnessDB` — `core/consciousness.py::MetaModel`. **Требует проверки совместимости моделей** (одна физическая таблица, два namespace импорта).
- `save_emotion` (свободная) vs `EmotionDB.save_emotion` — обе в `emotion_db.py`, но с разным поведением (свободная — `INSERT ... ON CONFLICT (id)` по UUID и `source`, `EmotionDB.save_emotion` — `ON CONFLICT (id)`; но **свободная не вызывается нигде, кроме себя**); **двойное определение/конкуренция первичных ключей** — критично для `emotion_responses`.
- **КРИТИЧЕСКОЕ: `emotion_base.py` определяет `EmotionalResponse` ДВАЖДЫ** (строки 38–73 и 94–120). Победит **вторая** — у неё **нет `id`, `source`, `context` и `to_dict()`**, только `emotion_type/intensity/valence/arousal/embedding/trigger_event_id/trigger_emotion_id/chain_id`. При этом `save_event`/`save_emotion` ссылаются на поля `id/source/context/embedding`, которых у победившего класса **нет** → **падёт с AttributeError** при первом вызове сохранения.
- `save_emotion` (свободная) вызывается? — **нет**, только `EmotionDB.save_emotion`; `save_event` — только через `EmotionDB`.
- `EmotionalEvent` — `id: str`, `context: Dict[str,any]`, `participants: List[str]`, `embedding: np.ndarray (128-dim)`.

### 6.8 Итог

- Единая схема `agi_evolution`; 4 доменных хранилища + 1 коннект.
- GA-данные пишутся только при `save_to_db=True`.
- Двойственное хранение ментальных моделей (два namespace, одна таблица) и двойное `save_emotion` — требуют проверки/приведения к единому стандарту.
- FK-направления событий/эмоций в связях требуют сверки с `EmotionGraph.add_link()`.
-306). Вывод об
    опечатке `'generator_stateg_dict'` **опровергнут**.
- `core/instinct_evolution.py::InstinctEvolutionEngine`:
  - ⚠️ **ПОЛНОЕ ДУБЛИРОВАНИЕ КОНТЕНТА**: класс `InstinctEvolutionEngine`
    определён дважды — (линия 539) и (линия 986); `InstinctEvaluator` —
    дважды (линия 62 и 877). В `EvolutionEngine.__init__` (core/evolution.py:97-103)
    берётся **последнее** определение (линия 986) из-за порядка импорта в Python
    (последний `def` побеждает). Предыдущее (линия 539) — **мёртвое/теневое**
    определение.
  - `evolve()` (линия 986 или 565): `n_generations=10`, `gan_patterns_per_gen=5`;
    `evolve_one_generation()` (линия 165-252): элита → `crossover` → `mutate` →
    `InstinctIndividual`.
  - `self.instinct_gan` (core/evolution.py:91-95) создаётся, но **`.train()`
    на нём НЕ вызывается нигде в основном контуре** — это **мёртвый объект**
    (внешний `scripts/test_instinct_gan.py:50` вызывает `.train()`, но в
    `EvolutionEngine` — нет).
  - `self.instinct_engine.evolve(...)` (core/evolution.py:460-468, каждые 5
    поколений).

> Требуется подтверждение фактическим прогоном: что `self.generation_count`
> вызывает AttributeError и что `save_models`/`load_models` InstinctGAN
> недоступны из-за опечатки ключа.


---



## Раздел 7. Итоговый архитектурный паспорт

> Режим: только статический анализ, чтение. Исходный код не изменялся.
> Режим валидации и лимиты — см. верх документа (Раздел 1 файла и
> ARCHITECTURE_AUDIT раздел 1.md, ARCHITECTURE_AUDIT разделы 1-6.md).
>
> Важное методологическоезамечание: ранее разрабатывался черновик
> `ARCHITECTURE_AUDIT раздел 7.md`, в которого позиции **5.5** (`InstinctGAN
> generation_count`) и **5.6** (`save_models`/`load_models`) оценены как
> HIGH/CRITICAL. **По результатам повторной проверки фактический код их
> опровергает** — эти утверждения не подтверждены (см. §7.12 «Противоречия»).
> Раздел 7 ниже строится на проверенных фактах; все некорректные прежние
> оценки вынесены отдельно и помечены как опровергнутые.

### 7.1. Общая архитектура (подтверждённый факт)

СИИ — это **гибридная эволюционная система**: популяция ботов с геномом
обучается через **GA (для генома) + GAN (для поведенческих паттернов)**, а
персистентность всех доменов (знания, сознание/ментальные модели, эмоции,
эволюция) обеспечивается **единым коннектом** к PostgreSQL.

- **Точка входа эволюции**: `core/run_evolution.py::main()` (линии 13–92),
  фактически поднимается в `experiments/*`.
- **Гибрид обучения**: `EvolutionEngine.run` (`core/evolution.py:337`) — GA
  (`core/evolution.py:494`, `Population.next_generation`) для генома и GAN
  (`models/gan.py::GAN`) для генерации рефлексных правил.
- **Хранение**: `db/connector.py` (единый коннект), 4 доменных хранилища
  (`db/knowledge_db.py::KnowledgeDB`, `db/consciousness_db.py::ConsciousnessDB`,
  `db/emotion_db.py::EmotionDB` + свободные `save_*`, домен эволюции через
  `save_generation`/`save_genome`).
- **Данные**: `run.py:34` ссылается на `text_units.parquet`, которого нет на
  системе → отсутствует источник для части аналитического конвейера
  (постоянное ограничение статического анализа, не баг программы).

### 7.2. Карта подсистем (подтверждённый факт, из Раздела 2)

| Подсистема | Класс / модуль | Роль |
|------------|----------------|------|
| Мир | `core/world.py::World`, `core/objects.py::Food/Predator` | среда и объекты |
| Индивид | `core/individual.py::Individual` | центральный агент |
| Рефлексы | `models/reflex_module.py::ReflexModule` | «стимул→действие» |
| Инстинкты | `models/instinct_module.py::InstinctModule`, `core/instinct_system.py` | доминирующие действия |
| Эмоции | `core/emotions/emotion_system.py::EmotionSystem`, `emotion_engine.py`, `emotion_graph.py` | эмоциональный движок |
| Мышление | `core/thinking/understanding.py::UnderstandingEngine`, `research.py::ResearchEngine` | понимание/гипотезы |
| Сознание | `core/consciousness/meta_model.py::MetaModel` | целеполагание/оценка/рефлексия |
| Знания | `core/knowledge/*.py`, `core/knowledge/individual_knowledge_graph.py` | граф знаний |
| GA | `core/genome.py::Genome`, `core/population.py::Population` | эволюция генома |
| GAN (паттерны) | `models/gan.py::GAN` | генерация правил поведения |
| GAN (инстикты) | `models/instinct_gan.py::InstinctGAN` | генерация инстинктивных паттернов |
| Хранение | `db/connector.py`, `db/knowledge_db.py`, `db/consciousness_db.py`, `db/emotion_db.py` | персистентность |

### 7.3. Состояние пяти уровней СИИ (подтвердённый факт, из Раздела 4)

| Уровень | Класс | Статус | Интеграция в `Individual.update` |
|---------|-------|--------|--------------------------------|
| Рефлексы | `ReflexModule` (`models/reflex_module.py:10`) | **Р+И** | ветка ~линия 450 |
| Инстинкты | `InstinctModule` (`models/instinct_module.py:7`) | **Р+И/РИ** | ветка ~линия 395 |
| Эмоции | `EmotionSystem` (`core/emotions/emotion system.py:37`) | **РИ** | `emotions_enabled` ~линия 322 |
| Мышление | `UnderstandingEngine`/`ResearchEngine` | **РИ/ЗАГ** | не в основном контуре |
| Сознание | `MetaModel` (`core/consciousness/meta_model.py`) | **Р+И** |目標полагание/оценка ~линии 490–530 |

### 7.4. Реальные потоки данных (подтвердённый факт, из Раздела 3)

Поток восприятия‑реакции (`core/individual.py:320+`):
`World.get_state()` → Perception → `_get_vision/_get_smell (297–331)` →
`EmotionSystem.process_input (~348)` → `InstinctModule.get_best_action (~395)` →
`ReflexModule.get_best_action (~450)` → `execute_action (126+)` → `World`.

Поток обучения/эволюции (`core/evolution.py:337+`, см. §5.1):
`Individual.get_experiences (762)` → `GAN.add_experiences` → `GAN.train` →
`_generate_and_evaluate_patterns` → `PatternEvaluator` → `add_pattern` →
`_integrate_best_patterns` → `save_generated_pattern (db.connector)` →
append в `ind.reflex_module.rules` элиты → `next_generation` (GA).

Поток сознания: `Individual.update (~490)` → `MetaModel.set_goal_from_principle`
→ `evaluate_actions/decide/reflect` → `ConsciousnessDB.save`.

Поток знаний: `KnowledgeDB.load_all_nodes (connector)` →
`GlobalKnowledgeGraph.add_node` → `Understanding.understand` → `AnalogyEngine`
→ `IndividualKnowledgeGraph.add_knowledge`.

### 7.5. Состояние обучения и эволюции (подтвердённый факт, из Раздела 5)

- **GA для генома** — **ИСП** (в основном контуре): `mutate` (`core/genome.py:38`),
  `crossover (66)`, `Population.next_generation (383)`.
- **GAN для паттернов** — **ИСП**: `GAN.train (models/gan.py:222)`, паттерны
  применяются как рефлексные правила.
- **Инстикт‑GAN** — **РИ (каждые 5 поколений)**: `core/evolution.py:460-468`
  (`evolve()`).
- **Обучение эмоциональной подсистемы** — **РИ**: `EmotionMLP` обучается
  вне runtime эволюции; в main loop эмоций применяются.

### 7.6. Состояние хранения данных (подтверждённый факт, из Раздела 6)

Единая схема `agi_evolution` (DDL — `db/full_dump.sql`). Домены: эволюция
(`generations`, `genomes`, `generated_patterns`, `reflex_pattern`,
`instinct_pattern`, инстанция GAN — `gan_checkpoints/…`), граф знаний
(`knowledge_nodes/edges`, `combinations`, `hypotheses`, `individual_*`),
эмоции (`emotion_types`, `emotion_events`, `emotion_responses`, связи),
сознание (`mental_models`). GA‑данные пишутся только при `save_to_db=True`
(`core/run_evolution.py:82` — дефолт `False`).

### 7.7. Критические и высокие ошибки (проверено фактически в данном разделе)

1. **КРИТИЧЕСКОЕ: `EmotionalResponse` определён дважды в одном модуле.**
   `core/emotions/emotion_base.py`: определения на строках **38–73** и
   **94–121**. Python использует **последнее** (94–121) — у него отсутствуют
   поля `id`, `source`, `context` и метод `to_dict()`, остаётся только
   `emotion_type/intensity/valence/arousal/embedding/trigger_event_id/
   trigger_emotion_id/chain_id`.
   - **Доказательство падения**: `db/emotion_db.py:410` создаёт
     `EmotionalResponse(id=row['id'], context=row['context'],
     source=row['source'], …) — при загрузке (last‑win) это бросит
     `TypeError: __init__() got an unexpected keyword argument 'id'`.
   - `emotion_engine.py:68,78` инициализируют через поля, совпадение с первым
     определением, но `db/emotion_db.py::load_*` читает из БД — критично.
   - **Классификация: подтверждённый дефект (дубль‑класс, last‑win)**.
   - Вывод Раздела 5/6 (§6.6) верен; HIGH‑оценка из черновика SECTION 7 занижена,
     реальная критичность — **HIGH/КРИТИЧЕСКОЕ**.

2. **Двойственность хранения ментальных моделей (две модели/ns, одна таблица).**
   Класс `MentalModel` определён разновременно:
   `core/emotions/mental_model.py::MentalModelManager`,
   `core/knowledge/mental_model.py::MentalModel` (id/name/sequence, 128‑dim embed),
   `core/thinking/models.py::MentalModel` (полный `@dataclass`),
   `core/emotions/emotion_base.py::MentalModel` (line 124),
   `core/consciousness/meta_model.py::MetaModel` (line 679). Таблица `mental_models`
   общая (см. §6.4).
   - **Факт**: несколько namespace и два имени (`MentalModel`/`MetaModel`)
    operируют одной таблицей; возможны расхождения схем/семантики.
   - **Требует подтверждения** фактическим load/save — статически не определить,
     какой из классов «победит» при записи в `mental_models` при разных
     `model_type`.
   - **Классификация: HIGH (потенциальная утечка/несовместимость данных)**.

3. **«Мёртвая» запись `result.new_model`.** `core/thinking/understanding.py:543`
   (`result.new_model = combo`); вне engine‑кода потребление **не найдено**.
   Типы совпадают (`Optional[Combination]`), ошибки исполнения нет.
   - **Классификация: LOW (архитектурный недочёт, нет потребителя)**.

### 7.8. Arхитектурные недостатки (проверено фактически)

1. **Двойственность `save_emotion` в `db/emotion_db.py`** — строки **20**
   (free‑функция) и **130** (`EmotionDB.save_emotion`) конкурируют по
   primary key в `emotion_responses`. Free‑функция не вызывается в основном
   контуре, но дублирование/конкуренция PK — риск. (**MEDIUM**)
2. **`Population.generation` не инкрементируется** — в `Population`
   (`core/evolution.py`) объявлено `self.generation = 0`, а в `next_generation
   (383)` присваивания `self.generation +=` нет (см. §5.2). Счётчик поколений
   популяции «мёртв»; `EvolutionEngine` ведёт自己的 счёт. (**LOW — потенциальный баг**)
3. **`evolve()` инстикта каждые 5 поколений** — `core/evolution.py:460-468`;
   не в critical‑loop каждого поколения. (**MEDIUM — требует уточнения замысла**)
4. **`PatternEvaluator` оценивает паттерн по вероятности дискриминатора**, а не
   по фитнесу бота → GAN оптимизирует «реалистичность», не привязанную к
   интересу среды. (**MEDIUM**)
5. **Порог принятия паттернов `>= 0.01`** — снижение с 0.2 (комментарий в коде
   `# БЫЛО 0.2, САЛО 0.01` → `core/evolution.py:274`), почти любой patтерн
   принимается. (**LOW‑MEDIUM**)
6. **`db.load_individual_graph()`** — вызов несуществующего метода
   (`core/bot_with_thinking.py:69`), замаскирован `try/except`, загрузка ИГЗ
   из БД может молча не сработать. (**LOW**)

### 7.9. Технический долг (проверено фактически)

- **Дубль‑класс `EmotionalResponse`** (`emotion_base.py:38` vs `:94`) —
  удалять/уннифицировать (см. §7.7.1).
- **Дублиcate‑namespace ментальных моделей** (`MentalModel` ×4–5, `MetaModel`) —
  свести к одному source of truth.
- **Повторная инициализация** `self.meta_model`/`self.consciousness_db` дважды
  в `__init__` (`core/bot_with_thinking.py:29`, `core/individual.py:83-88`).
- **Неиспользуемые импоры**: `import numpy as np` — кандидат в
  `core/individual.py:13` и `core/consciousness/meta_model.py:43` (потребление
  не найдено локально; глобальная проверка — ограничение).
- **`instinct_evolution.py`** — `InstinctEvolutionEngine`/`InstinctEvaluator`
  переопределены; «мёртвые» определения (см. §5.7).
- **`save_to_db=False` по умолчанию** — эволюционные данные не персистерируются
  в дефолтном запуске (`core/evolution.py`, `connector.py:73 save_generation`).

### 7.10. Приоритетный второго этапа (проверено фактически)

| Приоритет | Задача | Основание | Файл |
|-----------|--------|-----------|------|
| P0 | Унифицировать/удалить второй `EmotionalResponse` (с `id/source/context/to_dict`) | Критический дефект «last‑win» | `core/emotions/emotion_base.py:94-121` |
| P0 | Свести ментальные модели к единому классу для `mental_models` | Дубль‑ns/схема | `core/knowledge/mental_model.py`, `core/thinking/models.py:14`, `core/consciousness/meta_model.py:679` |
| P1 | Убрать free‑`save_emotion` / единый PK для `emotion_responses` | Конкуренция PK | `db/emotion_db.py:20,130` |
| P1 | Добавить потребителя `result.new_model` или убрать поле | Мёртвая запись | `core/thinking/understanding.py:543` |
| P2 | Инкрементировать `Population.generation` (или зафиксировать как намеренный) | Потенциальный баг счётчика | `core/evolution.py:383` |
| P2 | Прогнать `EvolutionEngine.run` с `save_to_db=True` и включёнными эмоциями | Валидировать P0/P1 | — (требует исполнения) |
| P3 | Заменить/настроить `evolve()` инстикта и порог `0.01` | MEDIUM | `core/evolution.py:460-468`, `:274` |
| P3 | Убрать/починить `db.load_individual_graph()` | Мёртвый/ошибочный вызов | `core/bot_with_thinking.py:69` |
| P3 | Очистить неиспользуемые импорт numpy | Долг | `core/individual.py:13`, `core/consciousness/meta_model.py:43` |

### 7.11. Ограничения данного раздела (важно)

- **Статический анализ, без исполнения программы/запуска БД** — по условиям задачи.
- **Не подтверждено выполнением** (требует targeted test run, не выполняется мной):
  - падёж `db/emotion_db.py::load_*` из‑за последнего определения
    `EmotionalResponse` — подтверждён статически (неожиданный `id`), но не прогнан;
  - фактическая «победа» последнего `MentalModel`/`MetaModel` при записи в
    `mental_models` — статически не определимо;
  - рост `Population.generation`/`experience_buffer` в runtime — не прогнан.
- **Не проверялось** содержимое/существование таблиц `instinct_patterns` vs
  `instinct_patterns_new` (открытый BDD — нет доступа к БД; §6).

### 7.12. Противоречия с предыдущим анализом (выявлено и доказано здесь)

- **Черновик `ARCHITECTURE_AUDIT раздел 7.md`** классифицировал позиции
  **5.5** (`InstinctGAN.generation_count`) и **5.6** (`save_models` ошибка
  `generator_stateg_dict`) как **HIGH/КРИТИЧЕСКОЕ**.
  - **Опровергнуто фактами данного раздела**:
    - `instinct_gan.py:130` — `self.generation_count = 0` **инициализировано**;
      `get_training_stats()` не упадёт.
    - `instinct_gan.py:284` (запись) ↔ `:300` (чтение) используют одинаковый
      ключ `'generator_state_dict'`; опечатки `"generator_stateg_dict"` **не
      существует**.
  - **Вывод**: предшествующие HIGH‑оценки 5.5/5.6 — **неверны**; позиции низкие
    (в Разделе 5 они помечены «не баг»). Раздел 7 опирается на проверенный факт.































