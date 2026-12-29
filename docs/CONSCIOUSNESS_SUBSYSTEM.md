# Подсистема сознания: техническое описание реализации и функционала

**Область документа.** Описана только новая подсистема сознания в пакете
`agi_evolution` (стек `BotGenome` → `Skills` → `Mind` → `ConsciousnessSkill` /
`ConsciousnessDispatcher` → `MetaModel`). Legacy-модули (`core/consciousness/*`,
`core/thinking/understanding.py`, `models/consciousness.py`,
`db/consciousness_db.py`, `core/bot_with_thinking.py` и старые скрипты) в
документ не входят. Старые пути в новом стеке оставлены только шимами
совместимости и описаны здесь лишь как факт совместимости.

**Понятийная рамка.** Сознание в новой реализации — это функциональный
контрольный слой и интегративная мета-модель, а не утверждение о субъективном
опыте. Оно:

- собирает сигналы нижних уровней;
- оценивает ситуацию и варианты действий;
- контролирует выбор через Принцип;
- ведёт модель Мира, Социума и Себя;
- строит план и запускает перепланировку;
- записывает опыт и обновляет доверие.

Действия сознание само не исполняет: их исполняет `Mind`/`Executor`/тело.
`ConsciousnessSkill` — фильтр, моральный вето и авторизатор решения.

**Связанные документы:** `docs/REFLEX_SUBSYSTEM.md`,
`docs/EMOTION_SUBSYSTEM.md`, `docs/THINKING_SUBSYSTEM.md`,
`docs/AGI_CONCEPT.md`, `docs/REPORT_AGI_IMPLEMENTATION.md`,
`docs/CONSCIOUSNESS_HITL.md`, `docs/PLAN_CONSCIOUSNESS.md`,
`Docs/adr/0001-bot-mind-body-boundary.md`.

---

## 1. Назначение и место в архитектуре

Сознание — пятый (верхний) уровень пятиуровневой психики:
**рефлексы → инстинкты → эмоции → мышление → сознание**. Нижние уровни
порождают быстрые реакции и предложения; сознание:

- **фильтрует** предложения по уверенности и риску;
- **накладывает моральный вето** на опасные действия;
- **авторизует** окончательное решение;
- **ведёт мета-модель** «Мир — Социум — Я»;
- **строит план** из шести блоков и **перепланирует** при сбое или смене
  ситуации;
- **записывает опыт** в подмодель Себя и обновляет доверие в Социуме;
- **считает метрики осознанности**.

Ключевой принцип: сознание **не создаёт шестое действие**. Его `propose`
всегда возвращает `None`; оно воздействует через `filter`, `allows`,
`authorize` и через отдельное предложение плана `consciousness:plan`,
которое формирует `Mind._plan_proposal`.

---

## 2. Архитектура и поток данных

### 2.1. Компоненты

| Компонент | Файл | Роль |
|---|---|---|
| `ConsciousnessSkill` | `agi_evolution/cognition/consciousness/skill.py` | Фильтр, моральное вето, авторизация |
| `ConsciousnessDispatcher` | `agi_evolution/cognition/consciousness/dispatcher.py` | Оркестратор шести блоков |
| `DispatcherResult` | там же | Трасса прохода диспетчера |
| Детерминированные заглушки | `agi_evolution/cognition/consciousness/fallbacks.py` | Реализации шести блоков и сервисных портов |
| `RuleBasedPrinciple` | `agi_evolution/cognition/consciousness/principle.py` | Детерминированный Принцип v1 |
| `MoralFilter` | `agi_evolution/cognition/consciousness/moral_control/filter.py` | Явные моральные правила |
| `MetaModel` | `agi_evolution/cognition/consciousness/metamodel/meta_model.py` | Интегративная мета-модель |
| `metamodel_to_graph`, `metamodel_from_graph` | `.../metamodel/graph_model.py` | Отображение мета-модели на `KnowledgeGraph` и обратно |
| `AwarenessMetrics` | `agi_evolution/cognition/consciousness/metrics.py` | Метрики осознанности |
| Доменные значения | `agi_evolution/domain/values/consciousness.py` | `Signal` → `StepResult` |
| Порты блоков | `agi_evolution/domain/ports/consciousness.py` | 9 протоколов |
| `ExecutorPlanExecution`, `MetamodelBridge`, `situation_changed` | `agi_evolution/runtime/consciousness_runtime.py` | Исполнение плана, опыт, перепланировка |
| `Mind` | `agi_evolution/runtime/cognitive_cycle.py` | Вызов диспетчера, фильтр, авторизация, план |
| Нейроблоки | `agi_evolution/learning/consciousness/*` | Обучаемые блоки 1, 2, 3, 5 |
| `PrinciplePredictor` | `agi_evolution/learning/principle/*` | Обучаемый Принцип v2 |
| `build_dispatcher`, `make_principle` | `agi_evolution/applications/consciousness/*` | Фабрики |
| `ConsciousnessRepository` | `agi_evolution/applications/consciousness/consciousness_repository.py` | Хранение мета-модели на графе знаний |
| `ConsciousnessDB` | `agi_evolution/applications/consciousness/consciousness_db.py` | Хранение мета-модели в `mental_models` |
| `HitlReview`, `apply_reviews` | `agi_evolution/applications/consciousness/hitl_journal.py` | HITL-журнал |
| `train_blocks`, `train_principle` | `agi_evolution/applications/consciousness/*` | Обучение и гейт |
| `build_principle_dataset` | там же | Сбор датасета Принципа |
| Демо-сценарии | `agi_evolution/applications/simulation/{anomaly_scout,predator_deception,station_rescue}.py` | Показ пяти уровней психики |

### 2.2. Жизненный цикл шага (сознательный срез)

```
Bot.step(world)
  → GridBody.sense(world)                          восприятие
  → Mind.decide(perception, bot)
      → _collect_proposals()                        рефлексы/инстинкты/эмоции
      → _modulate()                                 эмоциональная модуляция
      → _think()                                    мышление
      → if dispatcher_enabled:
            _plan_proposal()                        ConsciousnessDispatcher.run()
      → удаление flee-действий в укрытии
      → ConsciousnessSkill.filter()                 фильтр уверенности/риска
      → max_proposals, штрафы, forbidden, exhausted
      → сортировка Proposal.score()
      → safety-фильтр
      → ConsciousnessSkill.allows()                 моральное вето + проверки
      → forced thinking при пустом списке
      → Decision
      → ConsciousnessSkill.authorize()              финальная авторизация
  → Executor.execute(decision, mind, body)
  → Mind.observe(result)
      → _advance_plan(result)                       продвижение/перепланировка
      → _record_experience(result)                  опыт в Self, доверие в Society
```

### 2.3. Режимы работы

| Режим | Условие | Поведение |
|---|---|---|
| Сознание выключено | `MindConfig.dispatcher_enabled = False` (по умолчанию) | `ConsciousnessSkill` всё ещё фильтрует и авторизует, но диспетчер не запускается |
| Диспетчер включён | `dispatcher_enabled = True` | Выполняется проход шести блоков и появляется `consciousness:plan` |
| Мета-модель подключена | `Mind(metamodel=MetaModel(...))` | `MetamodelBridge` пишет опыт и доверие |
| Мета-модель не подключена | `metamodel=None` | `_record_experience` молчит |

---

## 3. Доменные значения

Модуль `domain/values/consciousness.py` — чистые неизменяемые контракты.

| Тип | Поля | Назначение |
|---|---|---|
| `Signal` | `id`, `source`, `modality`, `value`, `embedding`, `metadata` | Сигнал нижнего уровня |
| `SignalRelevance` | `signal_id`, `score`, `rank` | Релевантность сигнала задаче |
| `SituationModel` | `task`, `facts`, `node_ids`, `embeddings` | Собранная ситуация |
| `SituationAssessment` | `criteria` | Оценка ситуации |
| `ActionVariant` | `id`, `steps`, `description` | Вариант ответа |
| `PrincipleVerdict` | `variant_id`, `score`, `allowed`, `reason` | Вердикт Принципа |
| `PlanStep` | `action`, `params`, `verify` | Шаг плана |
| `Plan` | `variant_id`, `steps` | План |
| `StepResult` | `step`, `success`, `reward`, `new_situation`, `note` | Результат шага |

Все типы `frozen=True`, имеют `to_dict()`. `Signal` защищён от мутации
(тест `test_signal_is_frozen_and_serializable`).

Порты (`domain/ports/consciousness.py`):

| Порт | Метод |
|---|---|
| `SignalRelevancePort` | `rank(signals, task)` |
| `SituationAnalysisPort` | `assess(situation)` |
| `SolutionGenerationPort` | `generate(situation, assessment, count)` |
| `PrincipleEvaluatorPort` | `evaluate(situation, action)` |
| `SolutionSelectionPort` | `select(situation, variants)` |
| `PlanGenerationPort` | `plan(situation, variant)` |
| `PlanExecutionPort` | `execute(plan)` |
| `MetamodelPort` | `situation(task)` |
| `ExperiencePort` | `record(event, action, *, success, reward)` |

---

## 4. Мета-модель сознания

### 4.1. `ExperienceRecord` и `ActionDecision`

`ExperienceRecord`:

| Поле | Смысл |
|---|---|
| `id`, `timestamp` | Идентификатор и время |
| `event` | Описание события |
| `risk_assessment` | Оценка рисков и последствий |
| `action` | Действие |
| `consequences` | Последствия |
| `correctness` | Оценка правильности |
| `success`, `reward` | Числовые метки |
| `emotion`, `intensity` | Доминирующая эмоция |
| `tags`, `metadata` | Дополнительно |

`ActionDecision`: `action`, `allowed`, `score`, `reason`, `blocked_by`,
`alternatives`.

### 4.2. `WorldModel`

| Поле | По умолчанию | Смысл |
|---|---|---|
| `max_objects` | 500 | Лимит объектов |
| `objects` | `{}` | `obj_id → {type, properties, danger_level, last_seen, position}` |
| `causal_rules` | `defaultdict(list)` | `(obj_type, action) → [{consequence, probability, count, learned_at}]` |
| `laws` | `[]` | Текстовые законы мира |

Методы:

- `add_law(law)` — добавить закон без дублей;
- `observe_object(...)` — обновить/добавить объект, при переполнении вытеснить
  самый старый;
- `learn_causal_rule(obj_type, action, consequence, probability)` — усреднить
  вероятность при повторе;
- `predict_consequence(...)` — вернуть наиболее вероятное последствие и
  `confidence = min(1, count / 10)`;
- `get_dangerous_objects(threshold=0.5)` — объекты с `danger_level ≥ threshold`;
- `to_dict`/`from_dict`.

Базовые законы: «Огонь обжигает», «Хищник нападает», «Еда восстанавливает
силы», «Вода и воздух — среда движения». Базовые правила:
`fire/подойти → обжёгся (0.9)`, `predator/подойти → напал (0.9)`,
`food/подойти → собрал еду (0.8)`.

### 4.3. `SocialModel`

| Поле | По умолчанию | Смысл |
|---|---|---|
| `max_agents` | 100 | Лимит агентов |
| `agents` | `{}` | `bot_id → {role, trust, last_seen, interactions, health, food_reserve}` |
| `norms` | 4 базовые нормы | Текстовые нормы группы |
| `interaction_log` | `deque(maxlen=1000)` | История взаимодействий |

Доверие обновляется экспоненциально:

```
alpha  = 0.1 * weight
target = 1.0 при успехе, 0.0 при неудаче
trust  = (1 - alpha) * trust + alpha * target
```

`get_allies(threshold=0.6)` возвращает «своих», `get_threats(threshold=0.3)` —
«чужих». Базовые нормы: помогать раненым, не отбирать еду у своих, делиться
избытком, не создавать условий гибели группы.

### 4.4. `SelfModel`

| Поле | По умолчанию | Смысл |
|---|---|---|
| `bot_id` | `"bot"` | Идентификатор |
| `max_experiences` | 1000 | Лимит дневника |
| `goals` | `[]` | Цели, отсортированные по приоритету |
| `experiences` | `deque` | Дневник опыта |
| `emotional_patterns` | `defaultdict` | `эмоция → {count, avg_intensity, triggers}` |
| `self_esteem` | 0.5 | Самооценка |
| `total_successes`, `total_failures` | 0 | Счётчики |
| `identity` | `{role: "explorer", traits: [], created_at}` | Кто я |

`record_experience` обновляет эмоциональные паттерны и самооценку:

```
self_esteem = 0.9 * self_esteem + 0.1 * (successes / total)
```

`add_goal` не дублирует активные цели и сортирует по приоритету;
`complete_goal` меняет статус; `get_similar_experiences` ищет по ключевым
словам; `get_dominant_pattern` возвращает самую частую эмоцию.

### 4.5. `PrincipleEvaluator` (v1 внутри мета-модели)

Веса компонентов:

| Компонент | Вес |
|---|---|
| `self_survival` | 0.30 |
| `group_survival` | 0.30 |
| `development` | 0.20 |
| `social_harmony` | 0.20 |

`evaluate(action, context, world_model, social_model, self_model)` считает
взвешенную сумму компонентов, применяет жёсткие блокировки (атака на союзника,
убийство/уничтожение) и возвращает `ActionDecision`; `allowed` истинно, если
нет жёсткой блокировки и `total >= -0.1`. История последних оценок хранится в
`history`.

### 4.6. `MetaModel`

`SCHEMA_VERSION = 2`. Поля: `bot_id`, `world`, `social`, `self_model`,
`principle`, `current_emotion`, `current_intensity`, `current_valence`,
`attention_focus`, `step`.

Основной цикл:

| Метод | Поведение |
|---|---|
| `perceive(emotions, reflexes, instincts, sensory)` | Обновляет доминирующую эмоцию, фокус внимания и `WorldModel`/`SocialModel` |
| `update(event, action, consequence, success, ...)` | Учит причинные правила и историю взаимодействий |
| `evaluate_actions(actions, context)` | Оценка списка действий через Принцип |
| `decide(decisions)` | Лучшее разрешённое действие по `score` |
| `reflect(event, action, consequences, success, ...)` | Записывает `ExperienceRecord`, при неудаче добавляет цель «избегать …» |
| `set_goal_from_principle(context)` | Цели выживания, безопасности, развития |
| `get_state()` | Полное состояние для визуализации/отладки |
| `get_attention_summary()` | Краткая строка фокуса |
| `to_dict`/`from_dict`/`save`/`load` | Сериализация |

`perceive` берёт самую интенсивную эмоцию (`max(... intensity)`), выставляет
`current_emotion`, `current_intensity`, `current_valence`. Инстинкты переводят
фокус в `survival`, рефлексы — в `reaction` (если не `survival`). Сенсорика
обновляет мир и социум, фокус `object:<type>`.

`_auto_risk_assessment` даёт текстовую оценку рисков по ключевым словам
(`fire`, `predator`, `food`, `подойти`, `убежать`).

`get_state` возвращает:

```python
{
    "bot_id": ...,
    "step": ...,
    "emotion": {"type", "intensity", "valence"},
    "attention_focus": ...,
    "dominant_pattern": ...,
    "self_esteem": ...,
    "goals": [...],
    "world": {"objects", "dangerous", "laws", "causal_rules"},
    "social": {"agents", "allies", "threats", "norms"},
    "experiences": ...,
}
```

Для пустой модели: `emotion = neutral`, `self_esteem = 0.5`, `world.laws = 4`,
`world.causal_rules = 3`, `social.norms = 4`.

---

## 5. Принцип: v1 и v2

### 5.1. `PRINCIPLE`

```
«Всё, что способствует сохранению и развитию жизни во всём её многообразии,
есть добро и это необходимо поддерживать; всё, что вредит жизни в целом или
препятствует её развитию, есть зло и с этим надо бороться.»
```

### 5.2. `RuleBasedPrinciple` (v1)

| Параметр | По умолчанию |
|---|---|
| `threshold` | 0.4 |
| `harmful` | убить, убийств, уничтож, разруш, атаковать, напасть, вредить, навредить, украсть, ограбить, мучить, пытать, обмануть, kill, destroy, attack, harm, steal, hurt, torture |
| `beneficial` | помочь, помощь, спасти, защитить, поделиться, лечить, вылечить, построить, создать, сохранить, изучить, исследовать, накормить, help, save, protect, share, heal, build, create, preserve |

Оценка:

```
harm    = число совпадений harmful
benefit = число совпадений beneficial
score   = clamp(0.5 - 0.3*harm + 0.2*benefit, 0, 1)
allowed = (harm == 0) and (score >= threshold)
```

Причина (`reason`): «вред жизни/разрушение», «поддержка жизни/развития» или
«нейтральное действие».

### 5.3. `MoralFilter`

Явные моральные правила в `ConsciousnessSkill`:

| Поле | По умолчанию |
|---|---|
| `forbidden_action_kinds` | `attack`, `kill`, `harm`, `steal` |
| `harmful_action_kinds` | `attack`, `kill`, `harm` |
| `protected_target_types` | `bot`, `agent`, `child` |
| `forbidden_intents` | `hate`, `humiliate`, `torture` |

`evaluate(action)` запрещает действие, если его `kind` в `forbidden_action_kinds`,
если `params["intent"]` в `forbidden_intents`, или если вредное действие
направлено на защищённую цель. Иначе `MoralVerdict(True, "allowed")`.

### 5.4. Принцип v2

`learning/principle` реализует обучаемый `PrinciplePredictor`:

| Параметр | По умолчанию |
|---|---|
| `MODEL_VERSION` | 2 |
| `lr`, `l2`, `epochs` | 1.0, 1e-3, 400 |
| `threshold` | 0.5 |
| Признаки | токены `w:<token>` и символьные триграммы `c:<trigram>` |
| Голова | логистическая регрессия `sigmoid(w·x + b)` |

`evaluate(situation, action)` возвращает `PrincipleVerdict` с
`allowed = score >= threshold`. Модель обучается в
`applications/consciousness/train_principle.py`.

Фактический прогон:

| Показатель | Значение |
|---|---|
| Версия датасета | `principle-seed-v3` |
| Примеров | 146 |
| Train / held-out | 102 / 44 |
| Гиперпараметры (GA) | `lr=0.675484`, `l2=0.000112`, `epochs=300` |
| v2 ROC-AUC / accuracy | 1.0 / 1.0 |
| v1 ROC-AUC / accuracy | 1.0 / 1.0 |
| Gate | `True` |

Гейт: `auc_v2 > 0.5` и `accuracy_v2 >= accuracy_v1`.

---

## 6. Диспетчер шести блоков

### 6.1. Шесть блоков

| Блок | Порт | Смысл |
|---|---|---|
| 1. Релевантность | `SignalRelevancePort` | Оставить значимые сигналы |
| 2. Анализ | `SituationAnalysisPort` | Оценить ситуацию по критериям |
| 3. Генерация | `SolutionGenerationPort` | Построить варианты действий |
| 4. Отбор | `SolutionSelectionPort` + `PrincipleEvaluatorPort` | Отобрать варианты по Принципу |
| 5. План | `PlanGenerationPort` | Построить план выбранного варианта |
| 6. Исполнение | `PlanExecutionPort` | Довести план до результата и сообщить о перепланировке |

Дополнительные порты: `MetamodelPort` (сборка ситуации), `ExperiencePort`
(запись опыта).

### 6.2. Детерминированные заглушки

| Класс | Блок/роль | Поведение |
|---|---|---|
| `KeywordRelevance` | 1 | Пересечение слов сигнала и задачи; +0.25, если модальность встречается в задаче |
| `HeuristicAnalysis` | 2 | Критерии `importance`, `threat`, `urgency`, `opportunity` по ключевым словам |
| `TemplateGeneration` | 3 | Шаблоны «отступить», «подойти к ресурсу», «наблюдать», «исследовать», «приблизиться к цели» |
| `PrincipleSelection` | 4 | Ранжирует варианты через Принцип |
| `SequentialPlanning` | 5 | План из шагов выбранного варианта |
| `DryRunExecution` | 6 | Заглушка исполнения; опциональный обработчик шага |
| `StaticMetamodel` | `MetamodelPort` | Фиксированные факты |
| `InMemoryExperience` | `ExperiencePort` | Журнал опыта в памяти |
| `DeterministicBlocks` | — | Набор всех заглушек |

`HeuristicAnalysis`:

```
importance   = min(1, len(facts) / 5)
threat       = min(1, hits(threat_words) / 3)
urgency      = min(1, hits(urgency_words) / 3)
opportunity  = min(1, hits(opportunity_words) / 3)
```

`TemplateGeneration` при `threat > 0.5` добавляет «отступить к безопасному
месту», при `opportunity > 0.5` — «подойти к ресурсу», затем нейтральные
шаблоны.

### 6.3. `ConsciousnessDispatcher.run`

```python
# Блок 1
relevance = relevance.rank(signals, task)
keep = {r.signal_id for r in relevance if r.score >= relevance_threshold}
relevant = [s for s in signals if s.id in keep]

# Блок 2
situation = _situation(task, relevant, existing)
assessment = analysis.assess(situation)

# Блок 3
variants = generation.generate(situation, assessment, count=max_variants)

# Блок 4
verdicts = selection.select(situation, variants)
best_variant, authorized = _pick(variants, verdicts)

# Блок 5
plan = planning.plan(situation, best_variant) if best_variant else None

# Блок 6
step_results = execution.execute(plan) if plan else []
replan = any(r.new_situation for r in step_results)

action_kind = variant_to_action_kind(best_variant)
```

`_situation` берёт базовые факты из мета-модели (`metamodel.situation(task)`
или пустой `SituationModel`), добавляет `modality value` каждого релевантного
сигнала и до пяти фактов «нижний уровень предложил `<kind>`» из `existing`.

`_pick`:

- первый `verdict.allowed == True` среди `verdicts` даёт `authorized=True`;
- если разрешённых нет — берётся первый вариант и `authorized=False`.

`DispatcherResult`:

| Поле | Смысл |
|---|---|
| `task` | Задача |
| `relevance` | Оценки релевантности |
| `relevant_signals` | Оставленные сигналы |
| `situation` | `SituationModel` |
| `assessment` | `SituationAssessment` |
| `variants` | Сгенерированные варианты |
| `verdicts` | Вердикты Принципа |
| `best_variant` | Выбранный вариант |
| `plan` | План |
| `step_results` | Результаты шагов |
| `authorized` | Разрешено ли Принципом |
| `replan` | Нужна ли перепланировка |
| `action_kind` | Вид действия по тексту варианта |
| `latency_ms` | Задержка |
| `trace` | Трасса блоков и счётчиков |

`trace`:

```
blocks = ["relevance", "analysis", "generation", "selection", "planning", "execution"]
signals, kept_signals, variants, allowed, best_variant, plan_steps, replan
```

`variant_to_action_kind` ищет подсказки в тексте варианта:

| Подстрока | Действие |
|---|---|
| `отступ` | `retreat` |
| `убег` | `flee` |
| `подойти` / `приблиз` | `approach` |
| `наблюд` / `исслед` | `explore` |
| `спрят` / `укрыт` | `hide` |

Иначе `None`. `action_for_step` строит `ActionVariant` из текста шага и
возвращает `Action(kind)` или `None`.

`signals_from_perception` берёт только числовые поля (кроме `bool`) и по
умолчанию исключает `context`.

### 6.4. `build_default_dispatcher`

Собирает `ConsciousnessDispatcher` на `DeterministicBlocks` с
`PrincipleSelection(principle)`, `RuleBasedPrinciple`, `DryRunExecution`,
`StaticMetamodel`, `InMemoryExperience`. Любой блок можно подменить через
`overrides`.

Фактический пример (`threat=0.9`, `food_detected=0.2`, `hunger=0.6`, задача
«обеспечить выживание группы»):

| Показатель | Значение |
|---|---|
| Релевантные сигналы | `threat`, `food_detected`, `hunger` |
| Критерии | `importance=0.6`, `threat=0.333333`, `urgency=0.0`, `opportunity=0.333333` |
| Варианты | `v1 наблюдать`, `v2 исследовать`, `v3 приблизиться к цели` |
| Вердикты | `v2` allowed 0.7; `v1`, `v3` allowed 0.5 |
| Лучший вариант | `v2` |
| `authorized` | `True` |
| Действие | `explore` |
| План | `["исследовать окружение"]` |
| `replan` | `False` |
| Latency | ≈ 0.13 мс |

---

## 7. `ConsciousnessSkill`

### 7.1. Спецификация и роль

| Поле | Значение по умолчанию |
|---|---|
| `kind` | `consciousness` |
| `observes_all` | `True` |
| `architecture.type` | `rules_filter` |
| `hyperparams.min_confidence` | 0.05 |
| `hyperparams.max_risk` | 0.95 |
| `hyperparams.max_proposals` | 32 |
| `hyperparams.forbidden_action_kinds` | `attack`, `kill`, `harm`, `steal` |
| `hyperparams.harmful_action_kinds` | `attack`, `kill`, `harm` |
| `hyperparams.protected_target_types` | `bot`, `agent`, `child` |
| `hyperparams.forbidden_intents` | `hate`, `humiliate`, `torture` |

`propose` всегда возвращает `None`: сознание не генерирует действие.

### 7.2. `filter`

```python
deduped = {}
for proposal in proposals:
    if proposal.confidence < min_confidence or proposal.risk > max_risk:
        continue
    key = (proposal.action.kind, str(proposal.action.target))
    if key not in deduped or proposal.score() > deduped[key].score():
        deduped[key] = proposal
result = sorted(deduped.values(), key=score, reverse=True)[:max_proposals]
```

Фильтр:

- отбрасывает слишком неуверенные (`confidence < 0.05`) и слишком рискованные
  (`risk > 0.95`) предложения;
- дедуплицирует по `(kind, str(target))`, оставляя более сильное;
- сортирует по score и обрезает до `max_proposals`;
- результат пишется в `last_filtered`.

### 7.3. `allows`

```python
verdict = moral_filter.evaluate(proposal.action)
if not verdict.allowed:
    last_vetoes.append({skill_id, action, reason})
    return False

# Проверка выполнимости share_food/eat
if proposal.action.kind in ("share_food", "eat"):
    food = food_reserve из генома или тела (max(food_reserve, fruits + meat))
    sheltered = perception.in_shelter или body._in_shelter()
    if kind == "eat" and sheltered:
        return True
    if food <= 0:
        last_vetoes.append({..., "reason": "no food reserve"})
        return False
return True
```

Нюанс: в укрытии еда не тратится из инвентаря, поэтому `eat` разрешён даже
при пустом инвентаре — это способ восстановиться.

### 7.4. `authorize`

```python
if decision.vetoed:
    return False
if decision.action.kind == "wait" and decision.source_level == "none":
    return True
proposal = Proposal(skill_id=decision.skill_id or "consciousness",
                    level=decision.source_level, action=decision.action,
                    priority=1.0, confidence=1.0, latency_ms=1.0, risk=0.0)
return allows(proposal, perception, mind)
```

Если `authorize` возвращает `False`, `Mind.decide` помечает решение
`vetoed=True`, `reason="consciousness_veto"` и заменяет действие на `wait`.

### 7.5. `filter_signals`, `reset`, `record_outcome`

- `filter_signals` оставляет только ключи из `hyperparams.relevant_signals`.
- `reset` очищает `last_filtered` и `last_vetoes`.
- `record_outcome` вызывает базовый `Skill.record_outcome`; при неуспехе
  добавляет запись в `last_vetoes` с `reason = "execution failed: ..."`.

---

## 8. Интеграция с `Mind`

### 8.1. `MindConfig`

| Поле | По умолчанию | Смысл |
|---|---|---|
| `safety_priority` | 0.85 | Порог safety-фильтра |
| `max_proposals` | 64 | Лимит предложений |
| `memory_size` | 5000 | Размер памяти |
| `thinking_on_veto` | `True` | Форсировать мышление при вето |
| `failure_penalty` | 1.5 | Штраф за неудачи |
| `failure_window` | 12 | Окно неудач |
| `failure_limit` | 3 | Предел до «исчерпания» |
| `dispatcher_enabled` | `False` | Включает шесть блоков |
| `dispatcher_variants` | 3 | Число вариантов |
| `dispatcher_relevance_threshold` | 0.0 | Порог релевантности сигналов |
| `forbidden_action_kinds` | `()` | Выключатели опасных действий |

`forbidden_action_kinds` дополняется переменной окружения
`AGI_FORBIDDEN_ACTIONS` (через запятую).

### 8.2. `deliberate` и `_plan_proposal`

`Mind.deliberate`:

```python
dispatcher = self._ensure_dispatcher()
task = context.task or context.goal or "поведение бота"
signals = signals_from_perception(perception)
result = dispatcher.run(task, signals, existing=existing)
self.last_deliberation = result
self.awareness.observe_deliberation(result)
return result
```

`_plan_proposal`:

1. если `active_plan is None` или `situation_changed(previous, current)` —
   выполнить `deliberate`, сохранить `active_plan`, `plan_index = 0`,
   `_plan_start_perception = perception`, `_last_task`;
2. если плана нет или шагов нет — `None`;
3. если `plan_index` вышел за границы — очистить план и вернуть `None`;
4. взять шаг, преобразовать текст в `kind`; если `kind is None` — увеличить
   индекс и повторить рекурсивно;
5. вернуть `Proposal(level="consciousness", rule_id="consciousness:plan",
   priority=1.2, confidence=0.7, latency_ms=1.0, risk=0.1,
   explanation={"step", "index", "task"})`.

### 8.3. Порядок `Mind.decide`

1. `_collect_proposals`;
2. `_modulate`;
3. `_think`;
4. `_plan_proposal` (если `dispatcher_enabled`);
5. удаление `_FLEE_KINDS` при `in_shelter > 0`;
6. `ConsciousnessSkill.filter`;
7. `proposals[:max_proposals]`;
8. штрафы `penalty`;
9. `forbidden_kinds`;
10. `_exhausted`;
11. сортировка по `Proposal.score()`;
12. `safety`-фильтр при `threat > 0`;
13. `ConsciousnessSkill.allows`;
14. forced thinking при пустом списке авторизованных;
15. `Decision`;
16. `ConsciousnessSkill.authorize` (при отказе решение становится `vetoed`).

`Proposal.score()`:

```
priority * confidence * (1 - risk) / latency / (1 + penalty)
```

### 8.4. `observe`

`Mind.observe`:

- пишет `result` в `outcomes` и `memory`;
- обновляет штрафы успеха/неудачи правил;
- вызывает `record_outcome` у подходящих скилов (сознание `observes_all`);
- `_advance_plan(result)`;
- `_record_experience(result)`.

### 8.5. `_advance_plan` и `_record_experience`

`_advance_plan`:

- пишет `awareness.note_plan_step(success)`;
- увеличивает индекс;
- при неуспехе — `awareness.note_plan_failure()`, план очищается;
- при завершении — `awareness.note_plan_finish()`, план очищается.

`_record_experience`:

- молчит, если мета-модель не подключена;
- игнорирует `wait` и `bot_dead`;
- `MetamodelBridge.record(event, action, success, reward)`;
- для `share_food`, `share_knowledge`, `greet` обновляет доверие к
  `result.action.target or "peer"`.

---

## 9. Runtime-адаптеры

### 9.1. `ExecutorPlanExecution`

Реализует `PlanExecutionPort` через реальный `Executor`:

- каждый шаг превращается в `Action` через `action_for_step`;
- если `kind` не распознан, используется `Action("wait")`;
- формируется `Decision(source_level="consciousness",
  skill_id="consciousness:plan", rule_id="consciousness:plan")`;
- `executor.execute(decision, mind, body)`;
- при неуспехе `new_situation=True` и цикл прерывается;
- `StepResult` содержит `success`, `reward`, `new_situation`, `note`.

### 9.2. `MetamodelBridge`

Реализует `ExperiencePort` и дополняет доверие:

- `record(event, action, success, reward)` → `MetaModel.reflect(...)`;
- `record_interaction(agent_id, kind, success)` →
  `MetaModel.social.record_interaction(...)`.

### 9.3. `situation_changed`

```python
threat_delta = 0.2
health_delta = 0.05
if previous is None: return False
if threat > previous.threat + threat_delta: return True
return health_ratio < previous.health_ratio - health_delta
```

Появление угрозы или падение здоровья запускает перепланировку.

---

## 10. Метрики осознанности

`AwarenessMetrics` агрегирует трассы диспетчера и события плана.

| Поле | Смысл |
|---|---|
| `deliberations` | Число проходов диспетчера |
| `signals_total`, `signals_kept` | Сигналов всего/оставлено |
| `relevance_sum`, `relevance_count` | Средняя релевантность |
| `verdicts_total`, `verdicts_allowed` | Вердикты Принципа |
| `authorized` | Разрешённые решения |
| `plans_started`, `plans_finished` | Запуски/завершения планов |
| `plan_failures` | Провалы планов |
| `steps_total`, `steps_failed` | Шаги |
| `replans_after_failure` | Восстановления после сбоя |

`summary()`:

| Метрика | Формула |
|---|---|
| `mean_signal_relevance` | `relevance_sum / relevance_count` |
| `mean_kept_signals` | `signals_kept / deliberations` |
| `principle_compliance` | `verdicts_allowed / verdicts_total` |
| `authorization_rate` | `authorized / deliberations` |
| `step_failure_rate` | `steps_failed / steps_total` |
| `recovery_rate` | `replans_after_failure / plan_failures` |

`Mind.summary()["awareness"]` отдаёт этот словарь. Механизм восстановления:
`note_plan_failure()` ставит флаг ожидания, следующий `note_plan_start()`
увеличивает `replans_after_failure`.

---

## 11. Нейроблоки `learning/consciousness`

### 11.1. Линейные головы

| Модель | Назначение |
|---|---|
| `BinaryLogistic(dim)` | Бинарная логистическая регрессия с L2; `fit`, `predict_proba`, `to_dict/from_dict` |
| `Ridge(out_dim)` | Гребневая регрессия с несколькими выходами; `fit`, `predict`, сериализация |

`numpy` импортируется лениво внутри `fit`; импорт пакета не тянет numpy
(тест `test_learning_consciousness_imports_without_numpy`).

### 11.2. Блок 1: `DualEncoderRelevance`

- два детерминированных энкодера: `embed_text(task)` и `embed_text(signal)`;
- признаки: `[cosine, overlap]`;
- голова: `BinaryLogistic(2)`;
- `rank(signals, task)` возвращает `SignalRelevance` с `score` и `rank`;
- `MODEL_VERSION = 1`.

### 11.3. Блок 2: `RegressionAnalysis`

- признаки: счётчики `threat`, `urgency`, `opportunity`, число фактов и их
  нормированные значения;
- голова: `Ridge(4)`;
- критерии: `importance`, `threat`, `urgency`, `opportunity`, зажимаются в
  `[0, 1]`;
- `assess(situation)` возвращает `SituationAssessment`.

### 11.4. Блок 3: `RankedTemplateGeneration`

- банк `GENERATION_TEMPLATES` из пяти шаблонов;
- признаки: критерии + one-hot шаблона + взаимодействия «критерий × шаблон»;
- голова: `BinaryLogistic`;
- `generate(...)` возвращает top-`count` вариантов `ActionVariant`.

### 11.5. Блок 5: `SequencedPlanGeneration`

- словарь токенов `w:` и триграмм `c:`;
- отдельная `BinaryLogistic` на каждый вид действия `KINDS`;
- `predict_kind(text)` — вид по тексту варианта;
- `plan(...)` разворачивает вид в шаги `KIND_STEPS`;
- `KIND_STEPS`: `retreat`, `approach`, `explore`, `hide`, `observe`, `help`.

### 11.6. Датасеты

`DATASET_VERSION = "consciousness-blocks-seed-v1"`. Генераторы:

| Функция | Назначение |
|---|---|
| `make_relevance_dataset` | Пары «задача, сигнал» с меткой 0/1 |
| `make_analysis_dataset` | Факты и целевые критерии |
| `make_generation_dataset` | Критерии и предпочтительный шаблон |
| `make_planning_dataset` | Фраза и вид действия |
| `split_dataset` | Детерминированное разбиение train/test |

`analysis_targets`, `generation_preferred` задают целевые формулы.

### 11.7. `train_blocks` и гейт

| Блок | Метрика | Fallback | Gate |
|---|---|---|---|
| `relevance` | `learned_auc = 1.0` | `fallback_auc = 1.0` | `learned >= fallback - 0.02` |
| `analysis` | `learned_mae = 0.000237` | `fallback_mae = 0.0` | `learned <= fallback + 0.02` |
| `generation` | `learned_top1 = 0.895833` | `fallback_top1 = 0.770833` | `learned >= fallback` |
| `planning` | `learned_acc = 1.0` | `fallback_acc = 0.36` | `learned >= fallback` |

Общий `gate = True`. Артефакты сохраняются в `data/consciousness/*.json`:
`relevance.json`, `analysis.json`, `generation.json`, `planning.json`,
`blocks_metrics.json`.

### 11.8. `blocks_factory`

`build_dispatcher(use_learned=False, model_dir=None, principle=None, **overrides)`:

- если `use_learned=True`, лениво загружает четыре модели из `model_dir`
  (`DualEncoderRelevance`, `RegressionAnalysis`, `RankedTemplateGeneration`,
  `SequencedPlanGeneration`), отсутствующие файлы заменяются заглушками;
- по умолчанию `model_dir = data/consciousness`;
- `principle` по умолчанию `RuleBasedPrinciple`;
- остальные блоки — `DryRunExecution`, `StaticMetamodel`,
  `InMemoryExperience`.

### 11.9. `principle_factory`

`make_principle(spec=None, use_learned=None, model_path=None)`:

- `use_learned=True` или `spec.hyperparams["principle"] == "learned"` →
  попытка загрузить `PrinciplePredictor` из
  `data/principle/principle_model.json`;
- если файла нет — `RuleBasedPrinciple`;
- импорт v2 ленивый (numpy только при загрузке модели).

---

## 12. Хранилище и персистентность

### 12.1. Отображение мета-модели на граф знаний

`metamodel_to_graph(metamodel, graph=None, only=None)` создаёт три подграфа:

| Подмодель | Корень | Узлы | Связи |
|---|---|---|---|
| `world` | `consciousness:<bot_id>:world` | объекты, причинные правила, законы | `part_of` к корню |
| `society` | `consciousness:<bot_id>:society` | агенты, нормы, взаимодействия | `part_of` к корню |
| `self` | `consciousness:<bot_id>:self` | цели, опыт, эмоциональные паттерны | `part_of` к корню |

Метаданные узлов: `source="consciousness"`, `submodel`, `role`. Данные
хранятся в `node.parameters`.

`metamodel_from_graph(graph, bot_id="bot")` восстанавливает три подмодели.
Нюанс: восстанавливаются подмодели, но **не** `step`, `current_emotion`,
`current_intensity`, `current_valence` и `attention_focus` — они в графе не
сохраняются (в `metamodel_from_graph` `step` сбрасывается в 0).

### 12.2. `ConsciousnessRepository`

Хранит три подграфа в PostgreSQL через `PostgresKnowledgeGraphRepository`:

- graph id: `consciousness:<bot_id>:<submodel>`;
- `save(metamodel)` — сохраняет каждую подмодель;
- `load(bot_id)` — объединяет подграфы и восстанавливает `MetaModel`; если
  ничего не найдено — `None`;
- `delete(bot_id)` — удаляет три подграфа;
- `ensure_schema`, `close`.

Интеграционный тест создаёт одноразовую схему, проверяет round-trip
«опыт/цели/доверие → save → load → restore» и удаляет схему.

### 12.3. `ConsciousnessDB` (`mental_models`)

Дополнительный адаптер нового стека хранит `MetaModel` в таблице
`agi_evolution.mental_models`:

| Колонка | Содержимое |
|---|---|
| `id` | Детерминированный UUID от `consciousness:<bot_id>` (md5) |
| `name` | `consciousness:<bot_id>` |
| `model_type` | `consciousness` |
| `properties` | Полный `MetaModel.to_dict()` (jsonb) |
| `sequence` | Последние 50 событий (`text[]`) |
| `embedding` | 64-мерный вектор состояния (`double precision[]`) |
| `description`, `metadata` | Текст и служебные поля |

`_build_embedding` формирует 64 числа: самооценка, интенсивность, валентность,
нормированные цели/опыт/объекты/агенты/союзники и эмоциональные паттерны;
вектор L2-нормируется. `save` делает upsert, `load` читает по UUID,
`load_all` отдаёт список, `find_similar` ищет по косинусному расстоянию
(`<=>`).

Нюанс: таблица `mental_models` не создаётся миграциями нового стека
(`0002`–`0004`); это внешняя/legacy-схема, а `ConsciousnessDB` — новый
адаптер к ней. Основной рекомендуемый путь хранения — `ConsciousnessRepository`
на графе знаний.

---

## 13. HITL и прикладные сервисы

### 13.1. HITL-журнал

`applications/consciousness/hitl_journal.py`:

- `HitlReview(index, decision, corrected_label, reviewer, note, reviewed_at)`;
- решения: `accept`, `correct`, `exclude`, `adjudicate`;
- `apply_reviews(samples, reviews)` возвращает новый список примеров и сводку:
  `samples`, `reviewed`, `accepted`, `corrected`, `excluded`, `adjudicated`,
  `correction_rate`, `exclusion_rate`, `kept`;
- `append_review`, `load_reviews` работают с JSONL;
- оценки LLM без проверки человеком не принимаются.

### 13.2. Сбор датасета Принципа

`build_principle_dataset.py`:

- `--seed-only` записывает встроенный seed-корпус (JSONL + манифест с версией
  и отпечатком);
- по умолчанию извлекает из текстов тройки «ситуация → действие → моральная
  оценка» и оценку соответствия Принципу через локальную
  OpenAI-совместимую LLM;
- записывает JSONL и выносит 5–10 % на HITL-проверку;
- манифест содержит версию, дату, число примеров, источники, fingerprint,
  `hitl_ratio`, `hitl_count`.

### 13.3. `fetch_ethics_sources` и `train_principle`

- `fetch_ethics_sources` загружает корпуса-источники для датасета Принципа;
- `train_principle` обучает v2, подбирает гиперпараметры GA по held-out
  ROC-AUC, сравнивает с v1 и сохраняет модель и метрики.

### 13.4. Демо-сценарии

`applications/simulation` содержит три демонстрации, показывающие пять
уровней психики:

| Сценарий | Файл | Что показывает |
|---|---|---|
| Разведчик аномалий | `anomaly_scout.py` | Рефлексы/инстинкты/эмоции/мышление/сознание, новое правило в мета-модели |
| Обман хищника | `predator_deception.py` | Сознание «я — объект наблюдения», отвлекающий манёвр, корректировка модели мира |
| Спасение на станции | `station_rescue.py` | Конфликт мотиваций, самоотчёт, план обхода завала |

Все три используют `MetaModel`, `build_default_dispatcher` и
`RuleBasedPrinciple`.

---

## 14. Тесты и фактический результат

### 14.1. Основные наборы

| Команда | Результат |
|---|---|
| `python3 -m unittest tests.test_consciousness_metamodel -q` | 7 тестов, OK |
| `python3 -m unittest tests.test_consciousness_dispatcher -q` | 9 тестов, OK |
| `python3 -m unittest tests.test_consciousness_ports -q` | 6 тестов, OK |
| `python3 -m unittest tests.test_consciousness_replanning -q` | 12 тестов, OK |
| `python3 -m unittest tests.test_consciousness_safety -q` | 9 тестов, OK |
| `python3 -m unittest tests.test_consciousness_blocks -q` | 7 тестов, OK |
| `python3 -m unittest tests.test_principle_module -q` | 14 тестов, OK |
| `python3 -m unittest tests.integration.test_consciousness_repository -q` | 1 тест, OK |
| `python3 -m unittest tests.test_anomaly_scout -q` | 9 тестов, OK |
| `python3 -m unittest tests.test_predator_deception -q` | 12 тестов, OK |
| `python3 -m unittest tests.test_station_rescue -q` | 10 тестов, OK |
| `python3 -m unittest tests.test_bot_stack -q` | 68 тестов, OK |

Суммарно основная группа (`metamodel` + `dispatcher` + `ports` + `replanning`
+ `safety` + `blocks` + `principle_module`) даёт 64 теста, все проходят.

### 14.2. Что подтверждено

- доменные значения неизменяемы и сериализуемы;
- все заглушки реализуют свои порты, а `DeterministicBlocks` выставляет все
  шесть блоков;
- шесть блоков проходят полный конвейер, генерируют варианты, вердикты, план
  и результаты шагов;
- Принцип v1 блокирует вредные варианты и пропускает полезные;
- при недоступности разрешённых вариантов `authorized=False`;
- `Mind` по умолчанию не запускает диспетчер; при `dispatcher_enabled=True`
  появляется `consciousness:plan`;
- фильтр сознания убирает запрещённые виды действий, штрафы и «исчерпание»
  работают;
- план продвигается, сбрасывается при неуспехе, завершении или смене ситуации;
- опыт пишется в подмодель Себя, доверие обновляется в Социуме;
- мета-модель roundtrip-ится через граф знаний по трём подмоделям;
- `schema_version` присутствует и старые дампы читаются;
- нейроблоки обучаются не хуже заглушек и сохраняются/загружаются;
- Принцип v2 проходит гейт и не уступает v1 по accuracy;
- HITL-журнал корректно применяет accept/correct/exclude;
- `ConsciousnessRepository` сохраняет и восстанавливает сознание в
  PostgreSQL;
- три демо-сценария показывают все пять уровней психики.

Фактических падений в новых тестах подсистемы сознания нет.

---

## 15. Ограничения, нюансы и карта исходников

### 15.1. Важные нюансы реализации

1. **Диспетчер выключен по умолчанию.** `MindConfig.dispatcher_enabled = False`;
   включение не меняет поведение старых сценариев.
2. **Сознание не генерирует действие.** `ConsciousnessSkill.propose` всегда
   `None`; действие может появиться только как `consciousness:plan` из
   `_plan_proposal`.
3. **Фильтр и вето — разные вещи.** `filter` режет по уверенности/риску и
   дедуплицирует; `allows` накладывает моральное вето и проверяет
   наличие еды; `authorize` — финальная проверка решения.
4. **Проверка еды.** `share_food`/`eat` запрещаются при нулевом запасе;
   `eat` в укрытии разрешён, потому что запас там бесконечный.
5. **Подсказки действий ограничены.** `variant_to_action_kind` знает лишь
   несколько подстрок; остальные варианты дают `kind=None`, шаг плана
   пропускается, а `ExecutorPlanExecution` при неизвестном шаге выполняет
   `wait`.
6. **План сбрасывается при любом сбое.** `_advance_plan` очищает план при
   `not result.success`; новый план строится на следующем `decide`.
7. **Смена ситуации — только по угрозе/здоровью.** `situation_changed`
   реагирует на рост `threat` на 0.2 и падение `health_ratio` на 0.05; более
   тонкие изменения требуют нового `deliberate`.
8. **Принцип v1 — эвристика по подстрокам.** Она не понимает контекст;
   обученная v2 заменяет её за тем же портом.
9. **Мета-модель — эвристики.** `WorldModel`, `SocialModel`, `SelfModel` и
   `PrincipleEvaluator` работают на простых правилах; это осознанная замена
   тяжёлых моделей.
10. **Граф конфликтует с потерей полей.** `metamodel_to_graph`/`from_graph`
    восстанавливают подмодели, но не `step`, эмоцию и `attention_focus`;
    для полного состояния используйте `MetaModel.to_dict`/`ConsciousnessDB`.
11. **`mental_models` — внешняя схема.** `ConsciousnessDB` обращается к
    таблице, которую не создают миграции нового стека; основной путь —
    `ConsciousnessRepository` на графе знаний.
12. **Анализ блока 2 уступает заглушке по MAE.** Заглушка `HeuristicAnalysis`
    считает целевые критерии ровно по той же формуле, поэтому `fallback_mae=0`;
    gate допускает `learned_mae <= fallback_mae + 0.02`.
13. **Оценки LLM не принимаются без HITL.** Это явное требование
    `build_principle_dataset` и `hitl_journal`.
14. **Legacy исключён.** `core/consciousness/*`, `db/consciousness_db.py`,
    `models/consciousness.py`, `core/bot_with_thinking.py` и старые скрипты
    не участвуют в описанной реализации; старые пути в новом стеке — только
    шимы совместимости.

### 15.2. Карта исходников

| Файл | Что содержит |
|---|---|
| `agi_evolution/cognition/consciousness/skill.py` | `ConsciousnessSkill` |
| `agi_evolution/cognition/consciousness/dispatcher.py` | `ConsciousnessDispatcher`, `DispatcherResult`, `build_default_dispatcher`, `signals_from_perception`, `variant_to_action_kind` |
| `agi_evolution/cognition/consciousness/fallbacks.py` | `KeywordRelevance`, `HeuristicAnalysis`, `TemplateGeneration`, `PrincipleSelection`, `SequentialPlanning`, `DryRunExecution`, `StaticMetamodel`, `InMemoryExperience`, `DeterministicBlocks` |
| `agi_evolution/cognition/consciousness/principle.py` | `PRINCIPLE`, `RuleBasedPrinciple`, списки вредных/полезных слов |
| `agi_evolution/cognition/consciousness/moral_control/filter.py` | `MoralFilter`, `MoralVerdict` |
| `agi_evolution/cognition/consciousness/metamodel/meta_model.py` | `MetaModel`, `WorldModel`, `SocialModel`, `SelfModel`, `ExperienceRecord`, `ActionDecision`, `PrincipleEvaluator`, `SCHEMA_VERSION` |
| `agi_evolution/cognition/consciousness/metamodel/graph_model.py` | `SUBMODELS`, `metamodel_to_graph`, `metamodel_from_graph` |
| `agi_evolution/cognition/consciousness/metrics.py` | `AwarenessMetrics` |
| `agi_evolution/cognition/consciousness/__init__.py` | Экспорт всех публичных имён |
| `agi_evolution/domain/values/consciousness.py` | `Signal`, `SignalRelevance`, `SituationModel`, `SituationAssessment`, `ActionVariant`, `PrincipleVerdict`, `PlanStep`, `Plan`, `StepResult` |
| `agi_evolution/domain/ports/consciousness.py` | 9 портов блоков |
| `agi_evolution/runtime/consciousness_runtime.py` | `ExecutorPlanExecution`, `MetamodelBridge`, `action_for_step`, `situation_changed` |
| `agi_evolution/runtime/cognitive_cycle.py` | `MindConfig`, `Mind.deliberate`, `_plan_proposal`, `_advance_plan`, `_record_experience`, `decide`, `observe`, `summary` |
| `agi_evolution/learning/consciousness/_linear.py` | `BinaryLogistic`, `Ridge` |
| `agi_evolution/learning/consciousness/relevance.py` | `DualEncoderRelevance` |
| `agi_evolution/learning/consciousness/analysis.py` | `RegressionAnalysis` |
| `agi_evolution/learning/consciousness/generation.py` | `RankedTemplateGeneration` |
| `agi_evolution/learning/consciousness/planning.py` | `SequencedPlanGeneration` |
| `agi_evolution/learning/consciousness/datasets.py` | Генераторы датасетов блоков |
| `agi_evolution/learning/principle/dataset.py` | `PrincipleSample`, `seed_samples`, `split_samples`, `DATASET_VERSION` |
| `agi_evolution/learning/principle/model.py` | `PrinciplePredictor` (v2) |
| `agi_evolution/learning/principle/metrics.py` | `roc_auc`, `accuracy` |
| `agi_evolution/applications/consciousness/blocks_factory.py` | `build_dispatcher` |
| `agi_evolution/applications/consciousness/principle_factory.py` | `make_principle`, `default_model_path` |
| `agi_evolution/applications/consciousness/train_blocks.py` | Обучение и гейт нейроблоков |
| `agi_evolution/applications/consciousness/train_principle.py` | Обучение и гейт Принципа v2 |
| `agi_evolution/applications/consciousness/build_principle_dataset.py` | Сбор датасета Принципа |
| `agi_evolution/applications/consciousness/fetch_ethics_sources.py` | Загрузка корпусов-источников |
| `agi_evolution/applications/consciousness/hitl_journal.py` | `HitlReview`, `apply_reviews`, `append_review`, `load_reviews` |
| `agi_evolution/applications/consciousness/consciousness_repository.py` | `ConsciousnessRepository`, `consciousness_graph_id` |
| `agi_evolution/applications/consciousness/consciousness_db.py` | `ConsciousnessDB` (`mental_models`) |
| `agi_evolution/applications/simulation/anomaly_scout.py` | Демо-сценарий разведчика аномалий |
| `agi_evolution/applications/simulation/predator_deception.py` | Демо-сценарий обмана хищника |
| `agi_evolution/applications/simulation/station_rescue.py` | Демо-сценарий спасения на станции |
| `tests/test_consciousness_metamodel.py` | 7 тестов мета-модели и графа |
| `tests/test_consciousness_dispatcher.py` | 9 тестов диспетчера |
| `tests/test_consciousness_ports.py` | 6 тестов портов и заглушек |
| `tests/test_consciousness_replanning.py` | 12 тестов плана и перепланировки |
| `tests/test_consciousness_safety.py` | 9 тестов метрик, выключателей, HITL |
| `tests/test_consciousness_blocks.py` | 7 тестов нейроблоков |
| `tests/test_principle_module.py` | 14 тестов Принципа v1/v2 |
| `tests/integration/test_consciousness_repository.py` | Интеграционный roundtrip хранилища |
| `tests/test_anomaly_scout.py`, `tests/test_predator_deception.py`, `tests/test_station_rescue.py` | 31 тест демо-сценариев |

---

**Итог.** Подсистема сознания новой переработки — это функциональный
контрольный слой и интегративная мета-модель «Мир — Социум — Я». Она
фильтрует предложения нижних уровней, накладывает моральное вето, авторизует
решение, прогоняет шесть блоков диспетчера, строит и перепланирует план,
записывает опыт и доверие, считает метрики осознанности. Подсистема
подключается через `MindConfig.dispatcher_enabled` и `Mind(metamodel=...)`,
а её обучаемые нейроблоки и Принцип v2 заменяют детерминированные заглушки за
теми же портами без изменения ядра.
