# Подсистема мышления: техническое описание реализации и функционала

**Область документа.** Описана только новая подсистема мышления в пакете
`agi_evolution` (стек `BotGenome` → `Skills` → `Mind` → `KnowledgeProvider` →
`KnowledgeGraph`/`HypothesisEngine`). Legacy-модули (`core/thinking/*`,
`core/knowledge/*`, `models/thinking.py`, `db/knowledge_db.py`,
`core/bot_with_thinking.py`, legacy-скрипты и старые настольные демонстрации)
в документ не входят и не рассматриваются как часть актуальной реализации.
Алгоритмы легаси упоминаются только там, где новая реализация осознанно
повторяет их идею; код при этом новый и от `core` не зависит.

**Понятийная рамка.** `ThinkingSkill` — функциональный слой, который
подключается, когда нижние уровни (рефлексы, инстинкты, эмоции) не дают
достаточно уверенного предложения. Он выполняет детерминированный конвейер
«понимание задачи → поиск знаний → аналогия → гипотеза → действие» и
возвращает обычный `Proposal`. Это не сознание и не отдельный «решатель»:
арбитраж остаётся за `Mind`, исполнение — за `Executor` и телом.

**Связанные документы:** `docs/REFLEX_SUBSYSTEM.md`,
`docs/EMOTION_SUBSYSTEM.md`, `docs/AGI_CONCEPT.md`,
`docs/REPORT_AGI_IMPLEMENTATION.md`, `docs/SCENARIO7_SHELTER_NOTES.md`,
`Docs/adr/0001-bot-mind-body-boundary.md`.

---

## 1. Назначение и место в архитектуре

Мышление — четвёртый уровень пятиуровневой психики:
**рефлексы → инстинкты → эмоции → мышление → сознание**. Рефлекс отвечает на
отдельный стимул, инстинкт — на комплекс сигналов, эмоция меняет приоритеты
чужих предложений, а мышление обращается к **знаниям** и строит ответ на
задачу, для которой нет готового правила.

Подсистема мышления обеспечивает:

- понимание формулировки задачи (`TaskUnderstandingEngine`): сущности,
  связи, корректировки, вопросы пользователю;
- хранение знаний в графе (`KnowledgeGraph`) с детерминированными
  эмбеддингами и косинусным поиском;
- извлечение знаний из текста и структурированных записей
  (`KnowledgeGraphRAG`);
- вспомогательный keyword-поиск (`knowledge.keyword`), который никогда не
  сужает круг кандидатов при неудаче;
- построение аналогий между задачей и узлами графа
  (`KnowledgeGraphProvider.analogize`);
- поиск гипотез-комбинаций (`HypothesisEngine`) со структурной оценкой и
  оценкой релевантности через `AnalogGenerator`;
- синтез нового устройства из примитивных узлов, если готового решения в
  графе нет (изобретение `аэроплан`);
- формирование `Proposal` (`ThinkingSkill`) с трассировкой всего конвейера;
- хранение графа, гипотез и трасс в памяти и PostgreSQL
  (`knowledge_graph_repository.py`, миграция `0004`).

Ключевой принцип: мышление **не исполняет** действие и не обходит арбитраж.
Оно либо не активируется (нижние уровни уверены), либо добавляет одно
предложение, которое конкурирует с остальными по общему правилу
`Proposal.score()`.

---

## 2. Архитектура и поток данных

### 2.1. Компоненты

| Компонент | Файл | Роль |
|---|---|---|
| `ThinkingSkill` | `agi_evolution/cognition/thinking/skill.py` | Активация, понимание, retrieval, аналогия, гипотеза, `Proposal` |
| `KnowledgeProvider` | `agi_evolution/domain/ports/knowledge.py` | Порт источника знаний |
| `KnowledgeGraph` | `agi_evolution/domain/entities/knowledge_graph.py` | Граф знаний: узлы, связи, эмбеддинги, поиск |
| `KnowledgeNode`, `KnowledgeEdge`, `EdgeType` | там же | Модель узла и связи |
| `KnowledgeGraphRAG` | `agi_evolution/knowledge/graphrag.py` | Извлечение узлов/связей из текстов и GraphRAG-записей |
| `TaskUnderstandingEngine` | `agi_evolution/knowledge/understanding/engine.py` | Понимание задачи |
| `TaskEntity`, `TaskRelation`, `TaskUnderstanding` | `agi_evolution/domain/entities/knowledge_task.py` | Модель результата понимания |
| `Combination`, `Hypothesis`, `HypothesisStatus` | `agi_evolution/domain/entities/knowledge_hypothesis.py` | Комбинации и гипотезы |
| `HypothesisEngine` | `agi_evolution/knowledge/hypotheses/engine.py` | Поиск гипотез, синтез изобретения |
| `CosineAnalogGenerator`, `AnalogGenerator` | `agi_evolution/knowledge/hypotheses/analog_generator.py` | Оценка релевантности кандидата |
| `AnalogGANGenerator` | `agi_evolution/learning/generative/analog_gan.py` | Ленивый torch-адаптер с косинусным fallback |
| `InMemoryKnowledgeProvider` | `agi_evolution/knowledge/graphs/in_memory.py` | Простой провайдер по записям |
| `MemoryKnowledgeProvider` | `agi_evolution/cognition/memory/knowledge_provider.py` | Провайдер поверх памяти карты |
| `KnowledgeGraphProvider` | `agi_evolution/knowledge/graphs/graph_provider.py` | Основной провайдер графа, аналогий и гипотез |
| `knowledge.keyword` | `agi_evolution/knowledge/keyword.py` | Keyword-поиск по узлам и связям |
| `HypothesisEngine`-сценарии | `knowledge/hypotheses/{role_discovery,aggregate_search,sailing_upwind,bridge_long_span}.py` | Вспомогательные агрегатные сценарии |
| `flight_primitives` | `agi_evolution/knowledge/flight_primitives.py` | Словарь примитивов для агрегатов |
| `InMemoryKnowledgeGraphRepository`, `PostgresKnowledgeGraphRepository` | `agi_evolution/infrastructure/repositories/knowledge_graph_repository.py` | Хранилище графа, гипотез, трасс |
| Миграция `0004` | `agi_evolution/infrastructure/persistence/migrations/0004_knowledge_thinking.sql` | Таблицы графа, гипотез, трасс |

### 2.2. Жизненный цикл одного шага (мыслительный срез)

```
Bot.step(world)
  → GridBody.sense(world)                     восприятие
  → Mind.decide(perception, bot)
      → _collect_proposals()                  рефлексы, инстинкты, эмоции
      → _modulate()                           эмоциональная модуляция
      → _think()                              ThinkingSkill.propose()
      → план сознания (если включён)
      → фильтры, штрафы, сортировка Proposal.score()
      → Decision
  → Executor.execute(decision, mind, body)    действие → команды тела
  → Mind.observe(result)                      обратная связь
```

`ThinkingSkill` вызывается **после** эмоциональной модуляции и **до** плана
сознания. В `Mind._collect_proposals` мышление и сознание исключены, поэтому
отдельный `_think` — единственная точка входа.

### 2.3. Политика активации

```python
best_existing = max((p.score() for p in existing), default=0.0)
requires_planning = bool(perception.context.get("requires_planning"))

if not force and existing and best_existing >= threshold and not requires_planning:
    return None                      # нижние уровни достаточны
```

| Условие | Поведение |
|---|---|
| `force=True` | Мышление работает даже при сильных нижних предложениях |
| `requires_planning=True` в `context` | Мышление работает, даже если нижние предложения сильные |
| Нижнее предложение с `score >= activation_threshold` | Мышление не активируется |
| Нижние предложения слабее порога | Мышление активируется |
| `existing` пуст | Мышление активируется |

`activation_threshold` берётся из `hyperparams`, по умолчанию — из генома
`thinking_threshold = 0.55`.

---

## 3. Модель знаний

### 3.1. `KnowledgeGraph` и эмбеддинги

`EMBEDDING_DIM = 96`. Эмбеддинг детерминированный, без numpy/torch/

sentence-transformers.

`embed_text`:

| Шаг | Деталь |
|---|---|
| Нормализация | lower, замена `ё → е` |
| Токенизация | regex `[0-9a-zA-Zа-яА-ЯёЁ]+` |
| Стоп-слова | `_STOPWORDS` (русские и английские служебные слова) |
| Фильтр | длина ≥ 3 или токен — цифры |
| Слово | `w:<token>` вес `1.0` |
| Символьные триграммы | `^token$`, вес `0.25` на триграмму |
| Префикс 5 букв | для длины ≥ 5, вес `0.5` |
| Префикс 4 букв | для длины 4, вес `0.35` |
| Хэш | SHA-256: индекс `digest[:4] % dim`, знак по `digest[4] & 1` |
| Норма | L2-нормализация |

`normalize_text` приводит строку к нижнему регистру, заменяет `ё`, сжимает
пробелы. Это основная функция сравнения имён и шаблонов.

`stable_id(prefix, *parts)` — SHA-1 от частей, `[:16]`; отсюда
`node-<16>` и `edge-<16>`.

### 3.2. `KnowledgeNode`

| Поле | По умолчанию | Назначение |
|---|---|---|
| `id` | `node-<sha1[:16]>` | Стабильный идентификатор |
| `name` | `""` | Имя понятия |
| `node_type` | `concept` | Тип |
| `properties` | `[]` | Список свойств |
| `description` | `""` | Описание |
| `embedding` | вычисляется | Вектор 96 |
| `parameters` | `{}` | Параметры (например, мощность, размах) |
| `metadata` | `{}` | Прочие данные |

Методы: `get`, `set`, `has_property`, `add_property`, `embedding_text`,
`refresh_embedding`, `to_dict`, `from_dict`. `set` для `name`, `node_type`,
`description`, `properties` обновляет эмбеддинг.

### 3.3. `KnowledgeEdge`

| Поле | По умолчанию | Назначение |
|---|---|---|
| `id` | `edge-<sha1[:16]>` | Стабильный идентификатор |
| `source_id`, `target_id` | `""` | Концы связи |
| `edge_type` | `related_to` | Тип |
| `weight` | `0.5` | Вес |
| `description` | `""` | Описание |
| `embedding` | вычисляется | Вектор 96 |
| `metadata` | `{}` | Прочие данные |

`EdgeType` — `str`-enum с 21 значением: `instance_of`, `part_of`,
`has_part`, `contains`, `is_a`, `causes`, `caused_by`, `depends_on`, `uses`,
`used_for`, `used_in`, `capable_of`, `can_have`, `stores`, `connected_to`,
`supports`, `related_to`, `similar_to`, `opposite_to`, `at_location`,
`near_to`. `normalize_edge_type` принимает русские и английские алиасы
(`создаёт → causes`, `связан_с → connected_to`, `часть → part_of` и т.д.).

### 3.4. Операции над графом

| Метод | Поведение |
|---|---|
| `add_node(node)` | Если есть узел с тем же `id` или именем — объединяет поля и свойства |
| `ensure_node(name, type, ...)` | Находит или создаёт узел |
| `add_edge(edge, allow_missing=False)` | Требует существующие концы; дубликат направленной связи того же типа обновляет `weight = max(...)` |
| `connect(source, target, ...)` | Создаёт и добавляет связь |
| `get_node`, `find_by_name`, `find_by_type`, `find_by_properties` | Поиск узлов |
| `get_edge`, `get_edges_between`, `get_edge_between` | Поиск связей |
| `incident_edges`, `neighbors`, `get_degree`, `get_neighbors` | Обход |
| `search_nodes(query, allowed_types=..., excluded_patterns=..., min_similarity=...)` | Косинусный поиск |
| `search_edges(query, edge_types=..., min_similarity=...)` | Косинусный поиск связей |
| `edges_between_nodes(node_ids)` | Внутренние связи комбинации |
| `merge(other, graph_id=...)` | Слияние графов с сохранением id-карты |
| `statistics()` | Число узлов/связей и распределение по типам |
| `to_dict`, `from_dict` | Сериализация |

Поиск возвращает только `similarity > min_similarity`, сортировка —
`(-similarity, node.id)`, что даёт детерминированный результат при равных
оценках.

---

## 4. Понимание задачи

### 4.1. Модель

| Класс | Поля |
|---|---|
| `TaskEntity` | `name`, `node_id`, `node_type`, `similarity`, `properties`, `source` (`semantic`/`keyword`) |
| `TaskRelation` | `source`, `target`, `edge_type`, `weight`, `description`, `similarity`, `edge_id` |
| `TaskUnderstanding` | `task`, `clarified_task`, `entities`, `relations`, `corrections`, `questions`, `embedding`, `answers`, `metadata` |

Свойства `TaskUnderstanding`: `needs_user_input`, `entity_names`,
`relation_types`, `relevance_input`; метод `add_correction` пересчитывает
`clarified_task` и эмбеддинг. `summary()` отдаёт словарь без эмбеддинга,
`to_dict/from_dict` — с эмбеддингом.

### 4.2. `TaskUnderstandingEngine`

| Параметр | По умолчанию |
|---|---|
| `max_entities` | 5 |
| `max_relations` | 8 |
| `entity_min_similarity` | 0.12 |
| `edge_min_similarity` | 0.05 |
| `max_keyword_matches` | 8 |

Алгоритм:

1. Пустая строка → пустой `TaskUnderstanding`, `last_trace` с
   `keyword_search_disabled = True`.
2. Семантический поиск узлов через `graph.search_nodes(task, ...)`;
   при отсутствии — косинусный скан без порога.
3. Keyword-поиск (`keyword_search_nodes`) как вспомогательный:
   - если совпадений нет — keyword отключается, круг **не сужается**
     (`keyword_search_disabled = True`);
   - если совпадения есть — они добавляются к семантическим.
4. Приоритет семантических сущностей, итоговый лимит `max_entities`.
5. Связи: сначала только между найденными сущностями; если их нет —
   семантический поиск связей среди сущностей; если и там нет — семантический
   поиск связей без ограничения на сущности.
6. Корректировки и вопросы добавляются **только** если не найдено
   сущностей или связей, либо если переданы `answers`/`corrections`
   пользователя. При успешном понимании `clarified_task == task`.
7. `metadata`: `semantic_entity_ids`, `keyword_matches`,
   `keyword_search_disabled`, `entity_count`, `relation_count`,
   `search_method` (`semantic` или `semantic+keyword`).

Фактический пример для задачи
`"Разработать устройство для управляемого перемещения человека по воздуху."`:

| Показатель | Значение |
|---|---|
| Первые сущности | `поток воздуха`, `топливо`, `аккумулятор`, `топливный бак`, `вал` |
| Связи | непусты |
| Корректировки / вопросы | пусто |
| `needs_user_input` | `False` |
| `clarified_task` | равен исходной задаче |
| `embedding` | косинус с `embed_text(task)` ≈ `1.0` |

Пример связи: `топливный бак -[stores]-> топливо`.

---

## 5. Гипотезы и комбинации

### 5.1. `Combination`

`Combination` — набор узлов графа и их общих свойств.

| Поле | Назначение |
|---|---|
| `id` | `combo-<sha1[:16]>` от отсортированных id узлов, свойств и т.д. |
| `nodes` | Список `KnowledgeNode` |
| `properties` | Объединённые свойства узлов и собственные |
| `metadata` | `task`, `anchor_name`, `summary`, `components`, `path`, `edge_ids`, `edge_types`, `relevance_score`, `cosine`, `satisfactory`, `is_invention`, `invention` |
| `embedding` | Эмбеддинг **конкатенации** описаний, свойств и параметров |
| `created_at` | Время создания |

Эмбеддинг комбинации строится по `embedding_text`, а не усреднением
векторов узлов. Это прямо проверяется тестом
`test_candidate_embedding_uses_concatenation_not_average`.

### 5.2. `Hypothesis` и `HypothesisStatus`

| Поле | Назначение |
|---|---|
| `id` | `hyp-<sha1[:16]>` |
| `task_description` | Исходная задача |
| `source_combination` | `Combination` |
| `modifications` | Список модификаций (`add_<node>`, `synthesize_<device>`) |
| `description` | Человекочитаемое описание |
| `predicted_score` | Структурная оценка комбинации |
| `actual_score` | Результат проверки |
| `relevance_score` | Нормализованная релевантность задачи `(cosine + 1) / 2` |
| `status` | `proposed`, `testing`, `validated`, `rejected`, `in_progress` |
| `test_results` | Список результатов проверок |
| `embedding` | Среднее эмбеддинга задачи и комбинации |
| `metadata` | Полная трассировка, `satisfactory`, `is_invention`, `invented_device`, `components`, `node_names`, `edge_types` и т.д. |

`validate(score, threshold=0.7)` переводит гипотезу в `validated` или
`rejected`. `add_test_result` обновляет `actual_score`, если в результате
есть `score`. `node_names()` делегирует в `source_combination`.

### 5.3. Релевантность кандидата

`candidate_text(graph, node_ids, edge_ids=None)`:

1. узлы — в переданном порядке, каждый даёт `node_text_parts`
   (`name`, `description`, `node_type`, свойства, параметры);
2. связи — либо явно переданные `edge_ids`, либо все внутренние связи
   между узлами, отсортированные по `id`;
3. каждая связь даёт `edge_text_parts` (`id`, тип, описание, метаданные).

`candidate_embedding = embed_text(candidate_text)`.

`candidate_relevance`:

```
cosine          = cosine_similarity(task_embedding, candidate_embedding)
relevance_score = clamp((cosine + 1) / 2, 0, 1)
satisfactory    = relevance_score > threshold     # threshold = 0.75
```

### 5.4. `AnalogGenerator`

| Реализация | Поведение |
|---|---|
| `AnalogGenerator` (протокол) | `evaluate(task_embedding, candidate_embedding, *, task_text, candidate_text, graph, node_ids, threshold)` |
| `CosineAnalogGenerator` | Косинусный fallback, `generator = "cosine_fallback"` |
| `AnalogGANGenerator` | Ленивая загрузка `torch`; при наличии — `generator = "analog_gan_cosine_torch"`, иначе `"analog_gan_cosine_fallback"` |

`AnalogGANGenerator` может дополнительно вызвать переданную GAN-модель и
положить `gan_score`, но базовая метрика соответствия остаётся косинусом
эмбеддингов.

---

## 6. `HypothesisEngine`

### 6.1. Константы

| Константа | Значение |
|---|---|
| `ALLOWED_NODE_TYPES` | `device`, `part`, `component`, `mechanism`, `system`, `material` |
| `EXCLUDED_NAME_PATTERNS` | `whirling`, `free flight`, `history`, `experiment`, `test`, `model`, `scale`, `prototype`, `steam-powered`, `моноплан`, `аэроплан` |
| `EDGE_RELEVANCE_THRESHOLD` | 0.3 |
| `BFS_MAX_DEPTH` | 3 |
| `MAX_NODES` | 8 |
| `NUM_CANDIDATES` | 60 |
| `INVENTED_DEVICE_NAME` | `аэроплан` |
| `INVENTION_ROLE_MIN_SIMILARITY` | 0.25 |
| `TASK_RELEVANCE_THRESHOLD` | 0.75 |
| `EVALUATION_WEIGHTS` | `node_sim=0.3`, `edge_sim=0.4`, `edge_density=0.2`, `type_diversity=0.1` |

### 6.2. Структурная оценка комбинации

```
node_sim       = средний косинус узлов к задаче
edge_sim       = средний косинус лучших рёбер между парами узлов
edge_density   = число найденных рёбер / число возможных пар
type_diversity = число уникальных типов рёбер / число рёбер

score = 0.3*node_sim + 0.4*edge_sim + 0.2*edge_density + 0.1*type_diversity
```

Если узлов меньше двух, `score = 0.0` — одиночный узел не считается
комбинацией.

### 6.3. Конвейер `generate_hypotheses`

1. Пустая задача или пустой граф → пустой список и трасса с
   `reason = "empty_task"`/`"empty_graph"`.
2. Понимание задачи (`TaskUnderstandingEngine`) → `clarified_task` и
   эмбеддинг.
3. `_search_candidates`: базовые узлы после фильтра типов и исключённых
   имён; семантический рейтинг; keyword-префильтр. Пустой keyword-результат
   отключается и не сужает выборку.
4. `_rank_anchors`: комбинированная оценка якоря
   `0.3*node_sim + 0.6*edge_relevance + 0.1*degree_norm`.
5. `_bfs_combination` от якоря: обход соседей с порогом
   `EDGE_RELEVANCE_THRESHOLD`, глубина до `BFS_MAX_DEPTH`, число узлов до
   `MAX_NODES`; при недоборе — прямое добавление до трёх соседей.
6. `evaluate_combination` — структурная оценка.
7. `_evaluate_relevance` — `candidate_text` → `candidate_embedding` →
   `AnalogGenerator.evaluate`; сохраняются `cosine`, `relevance_score`,
   `satisfactory`, `candidate_text`, `candidate_embedding`.
8. Синтез изобретения `_synthesize_invention` (см. 6.4), если имя
   `аэроплан` отсутствует в графе и все 8 ролей покрыты узлами с
   семантической близостью ≥ 0.25.
9. Каждый кандидат превращается в `Hypothesis` (`_build_hypothesis`),
   получает `description`, `components`, `modifications`, метаданные и
   трассу.
10. Сортировка гипотез: сначала удовлетворительное изобретение, затем
    удовлетворительные решения, затем по `relevance_score`, затем по
    `predicted_score`, затем по `id`.
11. Возвращается **весь список** гипотез; лучшая дополнительно доступна
    через `generate_hypothesis`, удовлетворительные — через
    `generate_satisfactory_hypotheses`.

### 6.4. Синтез изобретения

Роли и семантические запросы:

| Роль | Смысл |
|---|---|
| `structure` | Несущий корпус, размещающий человека и крепящий части |
| `lift` | Аэродинамическая поверхность, создающая подъёмную силу |
| `propulsion` | Двигатель, преобразующий энергию в работу вращения вала |
| `propeller` | Лопастной движитель, создающий тягу |
| `transmission` | Вал, передающий работу двигателя движителю |
| `control` | Рычаг/педаль для задания направления |
| `control_surface` | Шарнирная поверхность крыла для управления |
| `thrust_force` | Сила, разгоняющая устройство |

Условия синтеза:

- имя `аэроплан` отсутствует в графе (проверка по нормализованному имени);
- в графе достаточно узлов (≥ 8);
- для каждой роли найден уникальный узел с `similarity ≥ 0.25`;
- внутренние связи между выбранными узлами фиксируются как
  `internal_edges`.

Метаданные изобретения: `name`, `status="hypothesized"`,
`absent_from_graph=True`, `novelty` (`present_in_graph=False`,
`verified=True`, `method="normalized_name_absence_in_graph"`),
`constructed_from`, `primitive_node_ids`, `primitive_names`, `role_order`,
`roles`, `rationale`, `internal_edges`.

### 6.5. Фактический результат на seed-графе

Задача:

```
"Разработать устройство для управляемого перемещения человека по воздуху."
```

| Показатель | Значение |
|---|---|
| Число гипотез | 15 |
| Лучшая гипотеза | `hyp-5c61b8c4e5129763` |
| `predicted_score` | 0.333718 |
| `relevance_score` | 0.782443 |
| `satisfactory` | `True` |
| `is_invention` | `True` |
| Изобретённое устройство | `аэроплан` |
| Узлы | `фюзеляж`, `крыло`, `двигатель внутреннего сгорания`, `воздушный винт`, `вал`, `орган управления`, `подвижная поверхность`, `тяга` |
| `anchor_name` | `фюзеляж` |
| `candidates_evaluated` | 15 |
| Удовлетворительных гипотез | 10 |

Важно: среди 15 гипотез есть не-изобретения с более высокой
`relevance_score`, но приоритет выбора отдан удовлетворительному
изобретению (`hypothesis_priority`).

---

## 7. GraphRAG и seed-граф

### 7.1. Парсинг и импорт

`KnowledgeGraphRAG` поддерживает:

- структурированные текстовые поля (`Узел`, `Тип`, `Описание`, `Свойства`,
  `Связь`, `Тип связи`, `Вес`, `Описание связи` и английские аналоги);
- простые русские/английские предложения с отношениями;
- GraphRAG-записи `entities` + `relationships` (в том числе по `id`);
- импорт файла (`ingest_file`) и текста (`ingest_text`);
- seed-корпус по теме управляемого полёта.

`parse_text`:

- пустая строка, комментарий или строка из `-`/`=`/`*` завершает запись;
- ключи из `_STRUCT_FIELD_ALIASES` переводятся в поля;
- связь может быть задана как `A -> B`, `A -[type]-> B`,
  `A --type--> B`, `A -> B (type)`, `A -> B: type` или таблицей
  `A | B | type`;
- неструктурированные строки разбираются `_extract_raw_records` по
  `_RAW_PATTERNS` (`создаёт → causes`, `является частью → part_of`,
  `зависит от → depends_on`, `содержит → contains` и др.);
- если тип связи не задан и `infer_edge_types=True`, он выводится из
  описания через `infer_edge_type`.

`ingest_node` выбирает имя из `node`, `title`, `name`, `entity`, `label`,
`node_id`, нормализует тип и свойства, сохраняет лишние поля в `metadata`.
`ingest_relationship` выбирает концы из `source`/`source_id`/`src`/`from`/
`head`/`source_name` и `target`/`target_id`/`dst`/`to`/`tail`/`target_name`,
разрешает или создаёт узлы и соединяет их.

### 7.2. Seed-граф

`build_seed_knowledge_graph()` собирает `SEED_TEXTS` (`SEED_NODES` +
`SEED_EDGES`) и `SEED_RECORDS`.

Фактическая структура:

| Показатель | Значение |
|---|---|
| Узлов | 21 |
| Связей | 24 |
| `part` | 11 |
| `mechanism` | 5 |
| `device` | 2 |
| `material` | 2 |
| `component` | 1 |

Типы связей:

| Тип | Количество |
|---|---|
| `connected_to` | 10 |
| `causes` | 4 |
| `used_in` | 2 |
| `part_of` | 2 |
| `related_to` | 2 |
| `depends_on` | 1 |
| `stores` | 1 |
| `supports` | 1 |
| `uses` | 1 |

Примеры узлов: `фюзеляж`, `крыло`, `двигатель внутреннего сгорания`,
`воздушный винт`, `вал`, `подвижная поверхность`, `орган управления`,
`тяга управления`, `ось`, `шасси`, `кресло`, `подъёмная сила`, `тяга`,
`управление движением`, `поток воздуха`, `устойчивость`,
`лёгкий прочный материал`.

Примеры связей: `крыло -[connected_to]-> фюзеляж`,
`крыло -[causes]-> подъёмная сила`,
`поток воздуха -[causes]-> подъёмная сила`,
`вал -[connected_to]-> воздушный винт`,
`воздушный винт -[causes]-> тяга`,
`топливный бак -[stores]-> топливо`,
`подвижная поверхность -[part_of]-> крыло`,
`шасси -[supports]-> фюзеляж`,
`управление движением -[depends_on]-> устойчивость`.

В seed-графе **нет** готовых решений: `самолёт`, `вертолёт`,
`летательный аппарат`, `аэроплан`, `элерон`, `закрылок`,
`хвостовое оперение`, `руль высоты`, `руль направления`,
`несущий винт`, `турбореактивный`, `турбовинтовой`, `автопилот`,
`система управления полётом` проверяются тестом `test_seed_contains_only_primitive_knowledge`.

---

## 8. Порт `KnowledgeProvider` и реализации

### 8.1. Порт

```python
class KnowledgeProvider(Protocol):
    def retrieve(self, task, perception, limit=5) -> List[Dict[str, Any]]: ...
    def analogize(self, task, candidates, limit=3) -> List[Dict[str, Any]]: ...
    def predict(self, task, analogies, perception) -> Optional[Action]: ...
```

`ThinkingSkill` не требует, чтобы провайдер реализовывал `hypothesize` или
`understand`: их наличие проверяется через `getattr`, а вызов обёрнут в
`try/except TypeError` для одно- и двухаргументных вариантов.

### 8.2. `InMemoryKnowledgeProvider`

Простой провайдер по записям.

| Метод | Поведение |
|---|---|
| `add(task, action, tags, params, score)` | Добавляет запись |
| `retrieve` | Пересечение токенов задачи и записи; `retrieval_score = score + overlap / len(task_tokens)` |
| `analogize` | `similarity = retrieval_score * (1.0 + 0.1 * len(params))`, `mapping = {"shared_tokens": ...}` |
| `predict` | Берёт действие лучшей аналогии, добавляет `analogy_source` и `similarity` |

Нюанс: если в задаче нет значимых токенов (`task_tokens` пуст), фильтр
`overlap == 0 and task_tokens` не срабатывает, и в выдачу могут попасть все
записи.

`InMemoryKnowledgeProvider` также хранит `emotion_graph` — двудольный граф
эмоций, если он передан.

### 8.3. `MemoryKnowledgeProvider`

Провайдер поверх `MapMemory` бота, без внешней БД.

- `_KINDS = ("food", "prey", "shelter")`;
- `retrieve` возвращает ближайшие известные объекты с `task`,
  `kind`, `position`, `distance`;
- `analogize` даёт identity-отображение с `similarity = 1.0`;
- `predict` возвращает `Action("approach", target=(x, z))` к ближайшему
  объекту.

Этот провайдер не умеет `understand`/`hypothesize`, поэтому
`ThinkingSkill` просто не добавляет соответствующую трассировку.

### 8.4. `KnowledgeGraphProvider`

Основной провайдер.

| Метод | Поведение |
|---|---|
| `__init__(graph=None, entries=None, engine=None, default_action="investigate", hypothesis_engine_options=None)` | По умолчанию строит seed-граф |
| `add_entry(task, action, tags, params, score, description)` | Превращает запись в узел с `action`/`action_params`/`entry_score` в метаданных; очищает кэши гипотез |
| `_rank_nodes(task, limit)` | Семантический рейтинг + keyword-бонус; трасса `last_retrieval_trace` |
| `retrieve(task, perception, limit=5)` | Понимание → `clarified_task` → `_rank_nodes` → кандидаты |
| `analogize(task, candidates, limit=3)` | Структурные аналогии: прямой косинус `0.75*direct + 0.25*structural`, если есть соседи; иначе `direct`; соседи, типы связей |
| `understand(task, perception=None)` | Делегирует `TaskUnderstandingEngine.understand` |
| `hypothesize(task, perception=None)` | Лучшая гипотеза через `HypothesisEngine`; кэш до 64 задач |
| `hypotheses(task, perception=None, satisfactory_only=False)` | Список гипотез, опционально только удовлетворительные |
| `satisfactory_hypotheses(task, perception=None)` | Только `relevance_score > 0.75` |
| `search` / `find_hypothesis` | Псевдонимы `hypothesize` |
| `predict(task, analogies, perception)` | Лучшая аналогия + `hypothesize`; параметры гипотезы в `Action.params` |

Кэш гипотез: `_hypothesis_cache`, `_hypotheses_cache`,
`_hypothesis_traces`; при переполнении (≥ 64) удаляется самая старая запись.

Фактический пример:

| Показатель | Значение |
|---|---|
| `retrieve(TASK, ..., limit=5)[0]["task"]` | `поток воздуха` |
| `last_retrieval_trace["keyword_active"]` | `True` |
| `hypothesize(...).id` | `hyp-5c61b8c4e5129763` |
| `last_trace["anchor_name"]` | `фюзеляж` |
| `last_trace["is_invention"]` | `True` |
| `last_trace["invented_device"]["name"]` | `аэроплан` |
| `last_hypotheses` | 15 гипотез |

`predict` добавляет в действие:

```
task, similarity, node_id, node_name,
hypothesis_id, hypothesis_score, hypothesis_relevance_score,
hypothesis_satisfactory, hypothesis_description, hypothesis_nodes,
hypothesis_edge_types, hypothesis_is_invention, invented_device,
invention, hypothesis_count
```

Если гипотезы нет, возвращается действие лучшей аналогии без
hypothesis-параметров.

---

## 9. `ThinkingSkill`

### 9.1. Спецификация и геном

| Поле | Значение по умолчанию |
|---|---|
| `kind` | `thinking` |
| `architecture.type` | `retrieval_analogy` |
| `hyperparams.activation_threshold` | 0.55 |
| `hyperparams.retrieval_limit` | 5 |
| `hyperparams.analogy_limit` | 3 |
| `genome.thinking_threshold` | 0.55 |

`ThinkingSkill.__init__` берёт провайдера из `options["knowledge"]` (может
быть `KnowledgeGraphProvider`, `InMemoryKnowledgeProvider`,
`MemoryKnowledgeProvider` или совместимый объект) и инициализирует
`last_trace = {}`, `last_hypothesis = None`, `last_hypotheses = []`,
`last_understanding = None`.

`BotGenome.weakened()` (соплеменник) выключает спеку `thinking`, поэтому у
ослабленного бота мышления нет: он живёт на рефлексах и инстинктах.

### 9.2. Активация

`propose(perception, mind, existing=None, force=False)`:

1. `threshold` — `hyperparams.activation_threshold` или
   `genome.thinking_threshold`.
2. `best_existing = max(p.score() for p in existing)`, по умолчанию 0.0.
3. `requires_planning = bool(perception.context.get("requires_planning"))`.
4. Если не `force`, есть `existing`, `best_existing >= threshold` и нет
   `requires_planning` → `last_trace = {"activated": False,
   "reason": "lower_levels_sufficient", "best_existing": ...}` и `None`.

### 9.3. Конвейер

```python
context = perception.context
task = context.get("task") or context.get("goal") \
       or perception.get("event_description") or "unknown"
working_task = task

understand = getattr(provider, "understand", None)
if callable(understand):
    understanding = understand(task, perception)  # TypeError → understand(task)
    if understanding is not None:
        working_task = understanding.clarified_task or task
        questions = understanding.questions
        understanding_summary = understanding.summary()

candidates = provider.retrieve(working_task, perception, limit=retrieval_limit)
analogies  = provider.analogize(working_task, candidates, limit=analogy_limit)
action     = provider.predict(working_task, analogies, perception)

hypothesize = getattr(provider, "hypothesize", None)
if callable(hypothesize):
    hypothesis = hypothesize(working_task, perception)  # TypeError → hypothesize(working_task)
    if hypothesis is not None:
        hypothesis_summary = {...}
        if action is None:
            action = Action("investigate", params={"reason": "hypothesis_found", ...})

if questions and action is not None and isinstance(action.params, dict):
    action.params.setdefault("questions", list(questions))

if action is None:
    action = Action("investigate", params={"reason": "no_applicable_knowledge", "task": working_task})
    confidence = 0.35
else:
    confidence = min(1.0, 0.45 + 0.1 * len(analogies))
    if hypothesis_summary:
        confidence = min(1.0, confidence + 0.2 * clamp(hypothesis_summary["score"], 0, 1))

priority = min(1.2, 0.55 + 0.1 * max(0.0, genome.intellectual_level))
```

Провайдер без `predict`/`hypothesize` просто пропускается соответствующим
шагом.

### 9.4. Что попадает в `Proposal` и трассу

`Proposal`:

| Поле | Значение |
|---|---|
| `skill_id` | id скила |
| `level` | `thinking` |
| `action` | Действие от `predict`/`hypothesize`/fallback |
| `priority` | `min(1.2, 0.55 + 0.1 * max(0, intellectual_level))` |
| `confidence` | 0.35 при fallback, иначе `min(1.0, 0.45 + 0.1*len(analogies) + 0.2*score)` |
| `latency_ms` | 5.0 |
| `risk` | 0.2 |
| `rule_id` | `thinking:retrieval_analogy` |
| `explanation` | `last_trace` |

`last_trace` содержит:

| Поле | Смысл |
|---|---|
| `activated` | `True`/`False` |
| `task` | Исходный текст |
| `clarified_task` | После понимания |
| `candidates` | Список имён кандидатов |
| `analogies` | `source`, `similarity`, `mapping` |
| `action` | Итоговое действие |
| `forced` | Был ли вызов `force=True` |
| `best_existing` | Лучший score нижних уровней |
| `understanding` | `TaskUnderstanding.summary()` (если есть) |
| `questions` | Вопросы к пользователю |
| `hypothesis` | Сводка лучшей гипотезы |
| `hypotheses` | Сводки всех гипотез |

Сводка гипотезы в трассе: `id`, `score`, `relevance_score`,
`satisfactory`, `is_invention`, `invented_device`/`invention`,
`node_names`, `edge_types`, `components`, `description`.

Фактический пример для TASK:

| Показатель | Значение |
|---|---|
| `proposal.action.kind` | `investigate` |
| `proposal.priority` | 0.65 |
| `proposal.confidence` | 0.8167436 |
| `proposal.rule_id` | `thinking:retrieval_analogy` |
| `explanation["hypothesis"]["id"]` | `hyp-5c61b8c4e5129763` |
| `last_trace["activated"]` | `True` |
| `last_trace["action"]` | `investigate` |

### 9.5. Сброс и статистика

`ThinkingSkill.reset()` очищает `last_trace`, `last_hypothesis`,
`last_hypotheses`, `last_understanding`. Отдельной статистики нет:
используется базовый `Skill.record_outcome` (`total`, `success`, `reward`,
`latency_ms`).

---

## 10. Интеграция с `Mind` и арбитраж

### 10.1. Где вызывается мышление

`Mind._collect_proposals` пропускает скилы `thinking` и `consciousness`.
Эмоциональная модуляция применяется к предложениям рефлексов, инстинктов и
эмоций. Затем `Mind.decide` вызывает `_think`:

```python
thinking_proposal = self._think(perception, proposals)
if thinking_proposal is not None:
    proposals.append(thinking_proposal)
```

`_think` перебирает скилы `thinking` и передаёт
`propose(perception, self, existing=proposals, force=force)`.

### 10.2. Порядок `Mind.decide`

1. `_collect_proposals`;
2. `_modulate`;
3. `_think` (без `force`);
4. план сознания (если `dispatcher_enabled`);
5. удаление `_FLEE_KINDS` при `in_shelter > 0`;
6. `consciousness.filter`;
7. `proposals[:max_proposals]`;
8. штрафы `penalty`;
9. `forbidden_kinds`;
10. `_exhausted`;
11. сортировка по `Proposal.score()`;
12. `safety`-фильтр при `threat > 0`;
13. `consciousness.allows`;
14. при пустом списке — forced thinking, если `thinking_on_veto=True`;
15. `Decision`.

`Proposal.score()`:

```
score = priority * confidence * (1 - risk) / latency / (1 + penalty)
```

где `latency` не меньше 0.1.

### 10.3. Практическое следствие

Мышление имеет `latency_ms = 5.0` и `risk = 0.2`, поэтому обычно проигрывает
быстрым рефлексам и инстинктам. Оно реально срабатывает, когда:

- нижние уровни не дали предложений;
- их лучший `score` ниже `activation_threshold`;
- в `context` выставлен `requires_planning`;
- после вето/фильтров не осталось авторизованных кандидатов и включён
  `thinking_on_veto`.

Это соответствует замыслу: мышление — дорогой резерв для случаев, где
готового правила нет.

Дополнительный нюанс: `_modulate` вызывается **до** `_think`, поэтому
эмоциональная модуляция не может повысить приоритет мыслительного
предложения. Модуляция успевает изменить только предложения рефлексов,
инстинктов и эмоций.

---

## 11. Вспомогательные агрегатные сценарии

Эти модули лежат в `knowledge.hypotheses` и расширяют подсистему мышления
для задач синтеза агрегатов. Они не участвуют в базовом конвейере
`ThinkingSkill`, но экспортируются из слоя knowledge и покрыты тестами.

### 11.1. `flight_primitives.py`

Словарь примитивов для агрегатов: `воздушный шар`, `конная упряжка`,
`паровой двигатель`, `воздушный змей`, `большой воздушный змей`,
`резиномотор`, `двигатель внутреннего сгорания`, `воздушный винт`.

| Функция | Смысл |
|---|---|
| `resolve_flight_primitives(graph)` | Найти уже существующие узлы |
| `missing_flight_primitives(graph)` | Каких примитивов нет |
| `prepare_flight_graph(graph)` | Копия графа с надстройкой отсутствующих примитивов |
| `canonical_primitive_name(key)` | Каноническое имя |

Оригинальный граф не мутируется: отсутствующие примитивы добавляются только
в рабочую копию.

### 11.2. `role_discovery.py`

`discover_flight_roles(graph, task)`:

1. Понимание задачи.
2. Для трёх ролей (`platform`, `motor`, `propulsor`) — поиск узлов:
   точное/алиасное совпадение, затем семантический поиск.
3. Провенанс: `understanding`, `graph_lookup`, `graph_search`,
   `vocabulary_overlay`.
4. `RoleDiscovery` хранит `candidates`, `resolutions`, `missing`, `trace`;
   `resolved_nodes` возвращает только надёжные узлы.

### 11.3. `aggregate_search.py`

`enumerate_aggregate_candidates(graph)` перебирает:

- платформы: `balloon`, `kite`, `large_kite`;
- двигатели: `none`, `horse_team`, `steam_engine`, `rubber_motor`, `ice`;
- пропеллер: нет или есть (для механических двигателей).

Оценка агрегата:

```
score = 0.16*lift + 0.24*power + 0.26*drive + 0.26*compatibility + 0.08*control
```

`satisfactory = score > 0.75`. `select_best_aggregate` предпочитает
удовлетворительные, затем больший score, затем ранний индекс перебора.

### 11.4. `sailing_upwind.py`

Сценарий «движение парусного судна против ветра»:

- роли: `hull`, `sail`, `keel`, `maneuver`, `lift`, `apparent_wind`,
  `resultant`;
- веса: `semantic=0.42`, `upwind=0.28`, `drive=0.12`,
  `anti_leeway=0.10`, `support=0.08`;
- `discover_sailing_roles`, `enumerate_sailing_candidates`,
  `optimize_upwind`, `select_best_sailing_candidate`.

### 11.5. `bridge_long_span.py`

Сценарий «мост сверхбольшого пролёта на несущих канатах»:

- роли: `pylon`, `main_cable`, `anchorage`, `hanger`, `deck`,
  `stiffening_girder`, `foundation`, `material`;
- `discover_bridge_roles`, `enumerate_bridge_candidates`,
  `optimize_suspension`, `select_best_bridge_candidate`,
  `span_capability`, `suspension_performance`.

---

## 12. Хранилище и миграция

### 12.1. Миграция `0004_knowledge_thinking.sql`

Аддитивная и идемпотентная; live-схему не меняет, только добавляет таблицы.

| Таблица | Назначение |
|---|---|
| `knowledge_graph_nodes` | Узлы: `graph_id`, `node_id`, `name`, `node_type`, `description`, `properties`, `embedding`, `parameters`, `metadata` |
| `knowledge_graph_edges` | Связи: `graph_id`, `edge_id`, `source_id`, `target_id`, `edge_type`, `weight`, `description`, `embedding`, `metadata` |
| `knowledge_hypotheses` | Гипотезы: `hypothesis_id`, `combination_id`, `task_description`, `node_ids`, `description`, `modifications`, `predicted_score`, `actual_score`, `status`, `combination`, `embedding`, `test_results`, `metadata`, `hypothesis_created_at` |
| `knowledge_thinking_traces` | Трассы: `trace_id bigserial`, `graph_id`, `task`, `hypothesis_id`, `score`, `found`, `trace jsonb` |

Индексы: по `graph_id` + типу узла/связи, по имени узла, по `source_id`/
`target_id`, по `status`, по `predicted_score DESC`, по `trace_id`.

### 12.2. `InMemoryKnowledgeGraphRepository`

| Метод | Поведение |
|---|---|
| `save_graph(graph, graph_id)` | Глубокая копия `to_dict` |
| `load_graph(graph_id)` | Восстанавливает `KnowledgeGraph` или `None` |
| `delete_graph(graph_id)` | Удаляет граф, гипотезы, трассы |
| `save_hypothesis(hypothesis, graph_id, trace=None)` | Сохраняет гипотезу и опционально трассу |
| `load_hypothesis(id, graph_id)` | `Hypothesis` или `None` |
| `list_hypotheses(graph_id, status=None, limit=None)` | Сортировка по `predicted_score DESC`, затем `id` |
| `save_trace(trace, graph_id, task, hypothesis_id)` | Нумерует трассы |
| `load_traces(graph_id, limit=100)` | Последние `limit` трасс |

### 12.3. `PostgresKnowledgeGraphRepository`

`psycopg2` импортируется лениво.

- `save_graph`: `DELETE` связей и узлов по `graph_id`, затем `INSERT`;
- `load_graph`: `SELECT` узлов и связей, если оба пусты — `None`;
- `save_hypothesis`: `DELETE` + `INSERT` по `(graph_id, hypothesis_id)`;
- `save_trace`: `INSERT ... RETURNING trace_id`;
- `load_traces`: выборка последних `limit` трасс с сортировкой по
  `trace_id DESC`, затем разворот;
- `delete_graph`: удаляет из `knowledge_thinking_traces`,
  `knowledge_hypotheses`, `knowledge_graph_edges`, `knowledge_graph_nodes`.

---

## 13. Тесты и фактический результат

### 13.1. Основные наборы

| Команда | Результат |
|---|---|
| `python3 -m unittest tests.test_thinking_subsystem -q` | `Ran 20 tests ... OK` |
| `python3 -m unittest tests.test_task_understanding_hypotheses -q` | `Ran 13 tests ... OK` |
| `python3 -m unittest tests.test_bot_stack -q` | `Ran 68 tests ... OK` (включая тесты мышления) |
| `python3 -m unittest tests.test_flight_role_discovery tests.test_flight_aggregate_search tests.test_sailing_upwind tests.test_bridge_long_span -q` | `Ran 48 tests ... OK` |

### 13.2. `tests/test_thinking_subsystem.py` (20 тестов)

**Модель графа**

1. `test_embedding_is_deterministic_normalized_and_normalizes_yo`
2. `test_node_and_edge_get_set_serialization_and_search`
3. `test_merge_unifies_nodes_by_name`

**GraphRAG**

4. `test_seed_graph_structure_and_relations`
5. `test_parse_structured_text_and_raw_sentences`
6. `test_ingest_graphrag_entities_relationships_by_id`
7. `test_ingest_file`

**Модель гипотез**

8. `test_combination_and_hypothesis_roundtrip`

**Движок гипотез**

9. `test_target_hypothesis_is_relevant_deterministic_and_scored`
10. `test_excluded_names_and_allowed_types_filter_candidates`
11. `test_evaluate_combination_components_and_edge_cases`
12. `test_empty_task_and_empty_graph_return_none_with_trace`
13. `test_candidate_fallback_and_allowed_node_types`

**Провайдер и скил**

14. `test_retrieve_analogize_predict_and_hypothesize`
15. `test_entries_compatibility_and_empty_task`
16. `test_thinking_skill_uses_provider_hypothesis`
17. `test_thinking_skill_still_works_with_provider_without_hypothesize`
18. `test_thinking_skill_supports_one_argument_hypothesize`

**Хранилище**

19. `test_graph_roundtrip_and_delete`
20. `test_hypotheses_and_traces_roundtrip`

### 13.3. `tests/test_task_understanding_hypotheses.py` (13 тестов)

**Понимание задачи**

1. `test_embedding_understanding_extracts_entities_and_relations`
2. `test_missing_entities_produces_questions_and_keyword_disables`
3. `test_user_answers_are_applied_as_clarifications`

**Релевантность кандидата**

4. `test_candidate_embedding_uses_concatenation_not_average`
5. `test_custom_generator_controls_relevance_and_receives_concat`
6. `test_analog_gan_adapter_returns_cosine_relevance`

**Список гипотез**

7. `test_hypotheses_list_marks_satisfactory_and_filters_above_075`
8. `test_relevance_score_roundtrips_in_repository_and_model`

**Примитивы и изобретение**

9. `test_seed_contains_only_primitive_knowledge`
10. `test_device_is_invented_from_primitives_and_novelty_is_verified`
11. `test_novelty_check_rejects_invention_when_name_already_in_graph`

**Провайдер и скил**

12. `test_provider_understanding_and_hypothesis_list`
13. `test_thinking_skill_trace_contains_understanding_and_relevance`

### 13.4. `tests/test_bot_stack.py` — мыслительные тесты

- `test_thinking_activates_without_lower_proposals`;
- `test_thinking_skips_when_lower_level_is_confident`.

Оба проходят; они проверяют, что мышление срабатывает без нижних
предложений и молчит при уверенном нижнем уровне.

### 13.5. Что подтверждено

- Эмбеддинги детерминированы, нормированы, `ё → е`;
- seed-граф содержит ровно 21 узел и 24 связи, среди них только
  примитивные понятия, без готовых решений;
- GraphRAG корректно разбирает структурированный текст, сырые предложения,
  `entities/relationships` по `id` и идемпотентен при повторном импорте;
- `Combination`/`Hypothesis` сериализуются и переживают roundtrip;
- `evaluate_combination` считает компоненты и score точно по формуле;
- `HypothesisEngine` детерминирован: два вызова на одной задаче дают
  одинаковый `id` и `predicted_score`;
- лучшая гипотеза — удовлетворительное изобретение `аэроплан` из 8
  примитивных узлов, имя проверено на отсутствие в графе;
- если `аэроплан` уже есть в графе, изобретение не синтезируется;
- `candidate_relevance` использует конкатенацию, а не усреднение;
- `relevance_score` хранится в модели и репозитории;
- `ThinkingSkill` получает гипотезу провайдера и кладёт её в трассу;
- `ThinkingSkill` работает с провайдером без `hypothesize` и с
  одноаргументным `hypothesize`;
- in-memory хранилище roundtrip-ит граф, гипотезы и трассы.

Фактических падений в новых тестах подсистемы мышления нет.

---

## 14. Сквозной пример

Задача:

```
"Разработать устройство для управляемого перемещения человека по воздуху."
```

Шаги:

1. `TaskUnderstandingEngine` находит сущности
   `поток воздуха`, `топливо`, `аккумулятор`, `топливный бак`, `вал` и
   связи между ними; вопросов нет.
2. `KnowledgeGraphProvider.retrieve` возвращает `поток воздуха` первым;
   keyword-префильтр активен.
3. `analogize` строит структурные аналогии с соседями и типами связей.
4. `HypothesisEngine` перебирает якоря, строит BFS-комбинации, оценивает
   структуру и релевантность. Дополнительно синтезируется изобретение
   `аэроплан` из ролей `structure`, `lift`, `propulsion`, `propeller`,
   `transmission`, `control`, `control_surface`, `thrust_force`.
5. Лучшая гипотеза: `hyp-5c61b8c4e5129763`, `predicted_score=0.333718`,
   `relevance_score=0.782443`, `satisfactory=True`, `is_invention=True`.
6. `KnowledgeGraphProvider.predict` формирует `Action(kind="investigate",
   params={... hypothesis_id ...})`.
7. `ThinkingSkill.propose` возвращает `Proposal(level="thinking",
   priority=0.65, confidence=0.8167436, latency=5.0, risk=0.2,
   rule_id="thinking:retrieval_analogy")`.
8. `Mind.decide` добавляет предложение в общий список; при отсутствии более
   сильных авторизованных кандидатов оно может стать решением, иначе
   остаётся альтернативой в `Decision.alternatives`.

---

## 15. Ограничения, нюансы и карта исходников

### 15.1. Важные нюансы реализации

1. **Активация по порогу.** Мышление не добавляет предложение, пока нижние
   уровни дают `score >= activation_threshold` (0.55), кроме
   `requires_planning` и принудительного вызова. Это ключевое отличие от
   мышления «на каждом шаге».
2. **Эмбеддинги хэшевые.** `embed_text` — не нейросетевые векторы, а
   детерминированный signed hashing. Возможны коллизии; зато результат
   воспроизводим без внешних зависимостей.
3. **Keyword не сужает.** Если keyword-поиск пуст, он отключается, и поиск
   остаётся только семантическим. Иначе неудачный префильтр мог бы
   отбросить верного кандидата.
4. **Релевантность по конкатенации.** `candidate_text`/`candidate_embedding`
   намеренно не усредняют векторы узлов; это проверяется отдельным тестом.
5. **Порог строгий.** `satisfactory = relevance_score > 0.75`; ровно 0.75
   уже не считается удовлетворительным.
6. **Приоритет изобретения.** Сортировка сначала ставит удовлетворительное
   изобретение, даже если у обычной комбинации выше `relevance_score`.
7. **Новизна по имени.** Изобретение синтезируется, только если
   нормализованное имя `аэроплан` отсутствует в графе. Проверка выполняется
   дважды — до и после назначения ролей.
8. **Исключённые имена.** `EXCLUDED_NAME_PATTERNS` отсекают
   `prototype`, `history`, `test`, `model`, `scale`, `моноплан`,
   `аэроплан` и др. из кандидатов.
9. **Провайдер без гипотез.** `ThinkingSkill` не падает с
   `MemoryKnowledgeProvider`/`InMemoryKnowledgeProvider`: отсутствующие
   `understand`/`hypothesize` просто не вызываются, а fallback даёт
   `investigate` с `confidence = 0.35`.
10. **Два сигнатуры `hypothesize`/`understand`.** Вызов сначала пробует
    `(task, perception)`, затем `(task)` при `TypeError`.
11. **Кэш гипотез.** `KnowledgeGraphProvider` кэширует до 64 задач; при
    переполнении вытесняется самая старая запись.
12. **Мышление дорогое.** `latency_ms = 5.0`, `risk = 0.2`, поэтому
    `Proposal.score()` обычно ниже, чем у рефлексов; мышление выигрывает
    только когда нижние уровни молчат или отфильтрованы.
13. **Изобретение не исполняется напрямую.** `Action(kind="investigate")` —
    это исследовательское действие; сама конструкция остаётся гипотезой в
    метаданных и трассе.
14. **Legacy исключён.** Ни `core/thinking/*`, ни `core/knowledge/*`,
    ни `models/thinking.py`, ни `db/knowledge_db.py`, ни
    `core/bot_with_thinking.py` не участвуют в описанной реализации.

### 15.2. Карта исходников

| Файл | Что содержит |
|---|---|
| `agi_evolution/cognition/thinking/skill.py` | `ThinkingSkill` |
| `agi_evolution/cognition/thinking/__init__.py` | Экспорт `ThinkingSkill`, `KnowledgeProvider` |
| `agi_evolution/domain/ports/knowledge.py` | Порт `KnowledgeProvider` |
| `agi_evolution/domain/entities/knowledge_graph.py` | `KnowledgeGraph`, `KnowledgeNode`, `KnowledgeEdge`, `EdgeType`, `embed_text`, `cosine_similarity`, `normalize_text`, `stable_id` |
| `agi_evolution/domain/entities/knowledge_task.py` | `TaskEntity`, `TaskRelation`, `TaskUnderstanding` |
| `agi_evolution/domain/entities/knowledge_hypothesis.py` | `Combination`, `Hypothesis`, `HypothesisStatus` |
| `agi_evolution/knowledge/graphrag.py` | `KnowledgeGraphRAG`, `SEED_NODES`, `SEED_EDGES`, `SEED_TEXTS`, `build_seed_knowledge_graph` |
| `agi_evolution/knowledge/understanding/engine.py` | `TaskUnderstandingEngine` |
| `agi_evolution/knowledge/keyword.py` | `keyword_search_nodes`, `keyword_search_edges`, `keyword_tokens` |
| `agi_evolution/knowledge/hypotheses/engine.py` | `HypothesisEngine`, `evaluate_combination`, `select_best_hypothesis`, константы |
| `agi_evolution/knowledge/hypotheses/candidate.py` | `candidate_text`, `candidate_embedding`, `candidate_relevance` |
| `agi_evolution/knowledge/hypotheses/analog_generator.py` | `AnalogGenerator`, `CosineAnalogGenerator` |
| `agi_evolution/knowledge/hypotheses/role_discovery.py` | `RoleDiscovery`, `discover_flight_roles` |
| `agi_evolution/knowledge/hypotheses/aggregate_search.py` | `AggregateCandidate`, `enumerate_aggregate_candidates`, `score_aggregate`, `select_best_aggregate` |
| `agi_evolution/knowledge/hypotheses/sailing_upwind.py` | Сценарий «парусник против ветра» |
| `agi_evolution/knowledge/hypotheses/bridge_long_span.py` | Сценарий «мост сверхбольшого пролёта» |
| `agi_evolution/knowledge/flight_primitives.py` | Словарь примитивов полёта |
| `agi_evolution/knowledge/graphs/in_memory.py` | `InMemoryKnowledgeProvider` |
| `agi_evolution/knowledge/graphs/graph_provider.py` | `KnowledgeGraphProvider` |
| `agi_evolution/cognition/memory/knowledge_provider.py` | `MemoryKnowledgeProvider` |
| `agi_evolution/learning/generative/analog_gan.py` | `AnalogGANGenerator` |
| `agi_evolution/infrastructure/repositories/knowledge_graph_repository.py` | In-memory и PostgreSQL хранилища графа/гипотез/трасс |
| `agi_evolution/infrastructure/persistence/migrations/0004_knowledge_thinking.sql` | Схема БД подсистемы мышления |
| `agi_evolution/domain/entities/genome.py` | Спека `thinking`, `thinking_threshold`, мутация/кроссовер/`weakened()` |
| `agi_evolution/runtime/cognitive_cycle.py` | `Mind._think`, вызов мышления и forced-thinking |
| `tests/test_thinking_subsystem.py` | 20 тестов подсистемы мышления |
| `tests/test_task_understanding_hypotheses.py` | 13 тестов понимания, релевантности и изобретения |
| `tests/test_bot_stack.py` | Контрактные тесты, включая активацию/пропуск мышления |
| `tests/test_flight_role_discovery.py`, `tests/test_flight_aggregate_search.py`, `tests/test_sailing_upwind.py`, `tests/test_bridge_long_span.py` | 48 тестов вспомогательных агрегатных сценариев |

---

**Итог.** Подсистема мышления новой переработки — это детерминированный
конвейер «понимание задачи → граф знаний → аналогия → гипотеза →
`Proposal`». Она хранит примитивные знания в `KnowledgeGraph`, наполняет
граф из текстов и GraphRAG, понимает формулировку задачи, ищет
комбинации-гипотезы, при необходимости синтезирует новое устройство из
примитивов и отдаёт результат в общий арбитраж `Mind`. Мышление
подключается только тогда, когда нижние уровни не дают достаточно
уверенного решения, а его предложение конкурирует с остальными по общему
правилу `Proposal.score()`.
