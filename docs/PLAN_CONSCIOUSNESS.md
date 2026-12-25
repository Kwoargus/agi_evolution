# PLAN_CONSCIOUSNESS.md
## План доработки подсистемы Сознания (пятый уровень психики)

**Назначение:** зафиксировать план превращения модуля Сознания из текущего
частичного состояния (легаси `core/consciousness/meta_model.py` + тонкий
`agi_evolution/cognition/consciousness/`) в целевую подсистему, описанную
автором: мета-модель «Мир–Социум–Себя» + функционал мировоззрения
(контроль Принципа) + шесть блоков диспетчера.

**Статус:** рабочий план. Опирается на `docs/AGI_CONCEPT.md` (раздел 2.6),
ADR 0001 и ADR 0002. Концепция не переопределяется; спорные места отмечены
как открытые вопросы.

**Связанные документы:** `docs/AGI_CONCEPT.md`, `Docs/Architecture/ARCHITECTURE_AUDIT.md`,
`Docs/adr/0001-bot-mind-body-boundary.md`, `Docs/adr/0002-legacy-migration-plan.md`,
`Docs/adr/0003-consciousness-architecture.md`.

---

## 0. Ключевое ограничение, определяющее структуру

Правило зависимостей (проверяется `tests/architecture/test_dependency_rules.py`):
слои **`domain`, `cognition`, `runtime`, `environment` — «чистые»** (только
stdlib + `agi_evolution`), **без** `torch/numpy/psycopg2/pygame`. Тяжёлые
модули живут в `learning`/`infrastructure`/`applications`, их `__init__.py`
остаются лёгкими, а тяжёлые импорты — ленивыми.

> Следствие: нейросетевые блоки сознания **нельзя** помещать в `cognition`.
> Они реализуют **порты** (протоколы в `domain/ports`), а оркестратор-диспетчер
> остаётся чистым (в `cognition`). Пока нейромодуль не обучен, порт закрывает
> детерминированная реализация-заглушка.

## 1. Концепция → компоненты кода

| Из описания                                                 | Где в архитектуре                      | Целевой модуль                                          |
|-------------------------------------------------------------|----------------------------------------|---------------------------------------------------------|
| Подмодель Мира (физика/химия/биология/география + опыт)     | подграф графа знаний                   | `graph_id=<bot>:world`                                  |
| Подмодель Социума (история/литература/социология + общение) | подграф графа знаний                   | `graph_id=<bot>:society`                                |
| Подмодель Себя (самосознание, опыт, способности)            | подграф графа знаний + опыт            | `graph_id=<bot>:self`                                   |
| Функционал «мировоззрение» / осознанность                   | диспетчер + контроль Принципа          | `cognition/consciousness/dispatcher.py`                 |
| Модуль Принципа (Embedder+Regression, GA)                   | адаптер-предиктор                      | `learning/principle/` + порт `PrincipleEvaluatorPort`   |
| Шесть блоков диспетчера                                     | 1 чистый оркестратор + адаптеры блоков | `cognition/…/dispatcher.py`, `learning/consciousness/*` |

Целевое дерево (уточняет маппинг ADR 0002):

```text
domain/
  ports/consciousness.py         протоколы: relevance, analysis, generation,
                                 selection, planning, principle, metamodel, experience
  values/consciousness.py        контракты данных (dataclasses)
cognition/consciousness/
  dispatcher.py                  конвейер из 6 блоков (чистый, stdlib)
  principle.py                   детерминированный fallback контроля Принципа
  metamodel/
    meta_model.py                WorldModel / SocialModel / SelfModel (чистый)
    graph_model.py               отображение подмоделей на граф знаний и обратно
  moral_control/                 (есть) быстрый rule-based фильтр
  principle.py                   детерминированный fallback контроля Принципа
  fallbacks.py                   детерминированные заглушки всех портов блоков
  metrics.py                     метрики осознанности (релевантность/Принцип/восстановление)
runtime/consciousness_runtime.py исполнение плана (блок 6) через Executor и мост опыта
learning/consciousness/
  _linear.py datasets.py          линейные головы и синтетические seed-датасеты
  relevance.py analysis.py        блоки 1 (Dual Encoder) и 2 (регрессия)
  generation.py planning.py       блоки 3 и 5 (ранжирование/шаги, лёгкая замена seq2seq)
learning/principle/
  model.py dataset.py metrics.py  Embedder + Regression + GA-подбор гиперпараметров
applications/consciousness/
  consciousness_repository.py    три подграфа: сохранение/загрузка (cognition + infrastructure)
  consciousness_db.py            перенос db/consciousness_db.py (mental_models)
  principle_factory.py           выбор версии Принципа (v1 rules / v2 learned)
  train_principle.py             обучение v2 + сравнение с v1 (GA, метрики)
  blocks_factory.py              сборка диспетчера с обученными блоками (флаг/откат)
  train_blocks.py                обучение блоков 1/2/3/5 + сравнение с заглушками
  hitl_journal.py                HITL-журнал: применение проверок и сводка
  build_principle_dataset.py     генерация датасета (LLM + HITL)
  fetch_ethics_sources.py        подбор/скачивание корпусов
```

Замечание о слоях: `infrastructure` может зависеть только от `domain`, поэтому
сервис, объединяющий чистую мета-модель (cognition) и адаптер БД
(infrastructure), размещён в `applications` (единственный слой с доступом к
обоим). Это подтверждено `tests/architecture/test_dependency_rules.py`.

## 2. Контракты данных (`domain/values/consciousness.py`)

```python
@dataclass(frozen=True)
class Signal:                 # вход от нижних уровней
    id: str; source: str; modality: str; value: Any; embedding: list[float] | None

@dataclass(frozen=True)
class SignalRelevance:        # блок 1
    signal_id: str; score: float; rank: int

@dataclass(frozen=True)
class SituationModel:         # собранная «картина» из подмоделей
    task: str; facts: list[str]; node_ids: list[str]; embeddings: list[list[float]]

@dataclass(frozen=True)
class SituationAssessment:    # блок 2 (вектор критериев)
    criteria: dict[str, float]  # importance, urgency, threat, opportunity, ...

@dataclass(frozen=True)
class ActionVariant:          # блок 3
    id: str; steps: list[str]; description: str

@dataclass(frozen=True)
class PrincipleVerdict:       # блок 4 + модуль Принципа
    variant_id: str; score: float; allowed: bool; reason: str

@dataclass(frozen=True)
class PlanStep:
    action: str; params: dict[str, Any]; verify: str | None

@dataclass(frozen=True)
class Plan:                   # блок 5
    variant_id: str; steps: list[PlanStep]

@dataclass(frozen=True)
class StepResult:             # блок 6 -> обратная связь
    step: PlanStep; success: bool; reward: float; new_situation: bool; note: str
```

Порты (`domain/ports/consciousness.py`): `SignalRelevancePort`,
`SituationAnalysisPort`, `SolutionGenerationPort`, `SolutionSelectionPort`
(он же Principle-предиктор), `PlanGenerationPort`, `PrincipleEvaluatorPort`,
`MetamodelPort`, `ExperiencePort`. У каждого — детерминированная заглушка.

## 3. Диспетчер (`cognition/consciousness/dispatcher.py`)

Чистый класс, реализующий шесть этапов; вход — `Perception|Signal[]` + задача,
выход — существующий `Decision` (`domain/values/action.py`). Правила:

1. **Не блокировать рефлексы.** Срочное рефлекторное предложение выше порога
   проходит без «санкции» сознания (как сейчас блок `safety` в
   `runtime/cognitive_cycle.decide()`). Сознание не проверяет каждый
   низкоуровневый шаг (см. `AGI_CONCEPT.md` §3).
2. **Тайм-бюджет** на конвейер; при превышении — откат к быстрому пути.
3. **Рестарт с блока 1** при `StepResult.new_situation` (новая ситуация →
   весь конвейер заново).
4. **Детерминированный fallback** каждого блока, если адаптер недоступен.

Точка интеграции — `runtime/cognitive_cycle.decide()`. Текущие
`ConsciousnessSkill.filter()`/`allows()` становятся блоком 4 (отбор) в режиме
заглушки; `MoralFilter` остаётся быстрым предфильтром.

## 4. Мета-модель: три подграфа и хранение

- Использовать существующий граф знаний (`domain/entities/knowledge_graph.py`,
  `KnowledgeGraphRAG`, `PostgresKnowledgeGraphRepository`) с отдельными
  `graph_id`: `<bot>:world`, `<bot>:society`, `<bot>:self`; перекрёстные связи
  — через общий реестр узлов.
- **Перенос легаси** (`core/consciousness/meta_model.py`, чистый stdlib):
  `WorldModel.causal_rules/laws` → узлы/рёбра Мира; `SocialModel.agents/norms/trust`
  → Социум; `SelfModel.goals/experiences/emotional_patterns/self_esteem` → Себя.
  `ExperienceRecord` сблизить с `domain/values/experience.py`.
- **Наполнение знаниями** — тем же пайплайном GraphRAG
  (`scripts/graphrag_extract_bridges.py`, `scripts/graphrag_extract_sources.py`):
  учебные корпуса → подграф Мира; гуманитарные → Социум. Динамические и
  прогностические модели — отдельный тип узла (`process`/`model`) с параметрами.
- **Персистентность** — `applications/consciousness/consciousness_repository.py`
  (три подграфа через `PostgresKnowledgeGraphRepository`) и
  `applications/consciousness/consciousness_db.py` (перенос `db/consciousness_db.py`,
  ADR 0002 фаза 1; таблицы `knowledge_graph_nodes/edges` и `mental_models`).

## 5. Модуль Принципа и датасет (LLM + human-in-the-loop)

- Модель: `Embedder + Regression` (вариант — `Encoder-only Transformer +
  regression head`); выход — степень соответствия Принципу.
- Гиперпараметры — **GA** (переиспользовать `applications/evolution/evolve.py`,
  паттерн FCFF-предиктора `domain/entities/predictor.py`).
- Датасет — пары `[ситуация + действие] → label` (соответствие Принципу):
  - `applications/consciousness/build_principle_dataset.py` — промт находит в
    текстах **ситуации → действия → морально-этические оценки**;
  - корпуса скачиваются `fetch_ethics_sources.py` (по образцу
    `scripts/fetch_knowledge_sources.py`);
  - **HITL-валидация 5–10%** выборочно; оценки LLM без человеческой проверки
    не принимаются (`AGI_CONCEPT.md` §2.6);
  - хранение и версии — по паттерну `emotion_training_samples`.
- Аналогично — датасет блока 1: LLM создаёт `ситуация + набор сигналов +
  оценка релевантности`, эксперт проверяет выборку.

## 6. Этапы (фазы) с критериями готовности

**Фаза 0. Контракты и ADR (проектирование, без переноса кода).**
Deliverables: ADR-0003, портовые протоколы `domain/ports/consciousness.py`,
контракты `domain/values/consciousness.py`.
Exit: `tests/architecture/test_dependency_rules.py` зелёный; тесты на фейковых
адаптерах для всех 6 блоков.

**Фаза 1. Мета-модель на графе + персистентность.**
Deliverables: `cognition/consciousness/metamodel/` (перенос `MetaModel` + графовый
маппинг `graph_model.py`); `applications/consciousness/consciousness_repository.py`
(три подграфа) и `consciousness_db.py` (перенос `db/consciousness_db.py`); шимы
на старых путях.
Exit: сценарий «записать опыт → прочитать → восстановить цели/доверие/самооценку»
проходит (юнит через граф в памяти + интеграционный на одноразовой схеме БД).

**Фаза 2. Модуль Принципа v1 → v2.**
Deliverables: v1 — детерминированный (обобщённые правила вместо подстрочных
ключей легаси); v2 — обученный `Embedder + Regression` + GA; датасет LLM+HITL.
Exit: офлайн-метрики (AUC/точность) на отложенной выборке; паритет/превосходство
над v1; зафиксирован HITL-протокол.

**Фаза 3. Диспетчер-каркас (6 блоков) с заглушками.**
Deliverables: `cognition/consciousness/dispatcher.py`; интеграция в
`cognitive_cycle.decide()`; текущий `ConsciousnessSkill` — как блок 4.
Exit: сквозной прогон `run_universe.py`; регрессионные тесты
(`test_bot_stack`, `test_fire_shelter_behaviour`, scenario7) без ухудшения;
латентность в бюджете.

**Фаза 4. Нейроблоки по одному (порядок 1 → 2 → 4 → 3 → 5).**
Каждый: датасет → обучение → офлайн-оценка → ленивый адаптер в `learning` →
интеграция с фолбэком.
- Блок 1: Dual Encoder (два encoder-only) + косинус; синтетика LLM + HITL.
- Блок 2: `Embedder + Multi-output Regression` → вектор критериев.
- Блок 4: `Embedder + Regression` (тот же модуль Принципа).
- Блок 3: `Encoder-Decoder` → N вариантов (N — гиперпараметр).
- Блок 5: `Encoder-Decoder` → план шагов.
Exit по каждому: метрики лучше заглушки; рабочий откат (feature flag).

**Фаза 5. Блок 6 (исполнение) и цикл перепланирования.**
Deliverables: исполнение плана через `runtime/action_executor.py`; `StepResult`
→ рестарт конвейера с блока 1; запись опыта в подграф Себя; обновление доверия
в Социуме.
Exit: сценарии со срывом плана (хищник/огонь) приводят к корректному
перепланированию; тесты на перепланирование.

**Фаза 6. Оценка, безопасность, миграция.**
Deliverables: метрики «осознанности» (релевантность выбранных сигналов,
соответствие Принципу, восстановление после сбоя плана); HITL-журнал; удаление
дублей (двойная инициализация легаси, общая таблица `mental_models`);
версионирование сериализации; выключатели опасных действий.
Exit: находки аудита по сознанию закрыты; architecture-тесты зелёные.

## 7. Данные и корпуса

- Мир: открытые учебники/энциклопедии по физике, химии, биологии, географии
  (CC-лицензии) → GraphRAG.
- Социум: история, литература (public domain), социология, нормы права → GraphRAG.
- Принцип/релевантность: тексты с ситуациями и моральными оценками + LLM-промт
  + HITL.
- Всё с атрибуцией и лицензиями (как в `Docs/knowledge_sources`).

## 8. Guardrails и соответствие правилам

- Нейромодули — только `learning`/`infrastructure`/`applications`, ленивый torch.
- `cognition`/`runtime` остаются чистыми; диспетчер — stdlib.
- Сознание не тормозит рефлексы и не санкционирует каждую реакцию
  (`AGI_CONCEPT.md` §3).
- LLM-лейблы без человеческой проверки не принимаются; HITL-протокол фиксирован.
- Feature-flag на каждый нейроблок → мгновенный откат к заглушке.
- Не предопределять обязательность конкретных техник (GAN/Encoder-Decoder) —
  выбор по результатам экспериментов (ограничение концепции).

## 9. Риски и открытые вопросы

- **Латентность** конвейера из 5–6 сетей на шаг → бюджеты и асинхронность;
  блоки 1–2 лёгкие, 3/5 тяжёлые (кэш/предвычисление).
- **Датасеты и HITL**: стоимость экспертной разметки, риск bias, нужен план
  отложенных выборок и метрик.
- **Разрыв легаси↔новое**: аккуратно расщепить `MetaModel` (чистая логика ↔ БД),
  ADR 0002 фаза 3.
- **Открытые решения**: формат эмбеддингов сигналов (кто считает — perception?);
  кодирование действий в текст для Принципа; где хранить версии моделей и
  датасетов; один общий `graph_id` на бота с тремя подграфами или три отдельных.
- **Метрики «осознанности»** — исследовательская задача, требует согласования.

## 10. Рекомендуемый порядок первых шагов

1. ADR-0003 + портовые протоколы (Фаза 0) — разблокирует остальное, не ломая код.
2. Фаза 1 (три подграфа + перенос легаси-подмоделей) — «содержимое» сознания.
3. Фаза 3 (каркас диспетчера с заглушками + интеграция в `cognitive_cycle`).
4. Параллельно — сбор корпусов и датасета Принципа (Фаза 2 v2), самый длинный пункт.
