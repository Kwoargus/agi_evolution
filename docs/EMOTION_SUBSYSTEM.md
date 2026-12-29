# Подсистема эмоций: техническое описание реализации и функционала

**Область документа.** Описана только новая подсистема эмоций в пакете
`agi_evolution` (стек `BotGenome` → `Skills` → `Mind` → `ActionExecutor` →
`GridBody`/`Universe`). Legacy-модули (`core/emotions/*`,
`core/skills/emotion.py`, `db/emotion_db.py`, legacy-скрипты и старые
настольные демонстрации) в документ не входят и не рассматриваются как часть
актуальной реализации.

**Понятийная рамка.** `EmotionSkill` — функциональная модель оценки события и
модуляции приоритетов. Это не утверждение о субъективных переживаниях бота:
«эмоция» здесь означает вычисляемый сигнал `Appraisal` (ярлык, интенсивность,
валентность, возбуждение, причина), который меняет веса чужих предложений и
может породить собственное выразительное действие.

**Связанные документы:** `docs/REFLEX_SUBSYSTEM.md`,
`docs/AGI_CONCEPT.md`, `docs/REPORT_AGI_IMPLEMENTATION.md`,
`docs/SCENARIO7_SHELTER_NOTES.md`,
`Docs/adr/0001-bot-mind-body-boundary.md`.

---

## 1. Назначение и место в архитектуре

Эмоция — третий уровень пятиуровневой психики:
**рефлексы → инстинкты → эмоции → мышление → сознание**. Если рефлекс
реагирует на один отчётливый стимул по таблице, а инстинкт — на комплекс
сигналов по похожести, то эмоция оценивает **событие как целое** и меняет
приоритеты уже предложенных действий.

Подсистема эмоций обеспечивает:

- оценку события (`appraise`) в терминах эмоциональной реакции:
  `emotion`, `intensity`, `valence`, `arousal`, `cause`;
- выбор эмоциональной реакции либо обученным предиктором
  `EmotionPredictor` (эмбеддинг ситуации + эмбеддинг текущего состояния),
  либо ключевыми правилами `DEFAULT_APPRAISAL_RULES`;
- извлечение действия из двудольного графа «события → эмоциональные
  реакции» (`EmotionBigraph`) по связи `emotion → action-event`;
- модуляцию приоритетов чужих предложений (`modulate`) через повышающий
  коэффициент `1 + intensity`;
- генерацию собственного выразительного действия (`vocalize`), а в особых
  случаях — `share_food`/`approach`/`flee`;
- обучение предиктора эмоций генетическим алгоритмом
  (`applications/evolution/emotion_evolution.py`);
- хранение графа и обучающих примеров, а также обученного предиктора в
  геноме (`BotGenome.emotion_predictor`) и в хранилищах.

Ключевой принцип: эмоция **не исполняет** действие. Она либо добавляет
`Proposal` в общий список, либо меняет приоритеты чужих `Proposal`. Выбор
делает арбитр `Mind`, исполнение — `Executor` и тело.

---

## 2. Архитектура и поток данных

### 2.1. Компоненты

| Компонент | Файл | Роль |
|---|---|---|
| `EmotionSkill` | `agi_evolution/cognition/emotions/skill.py` | Оценка события, graph-действия, модуляция |
| `Appraisal` | там же | Значение эмоциональной оценки |
| `EmotionBigraph` | `agi_evolution/domain/entities/emotion_bigraph.py` | Двудольный граф событий и эмоций |
| `GraphNode`/`EventNode`/`EmotionNode` | там же | Узлы графа |
| `GraphLink` и подклассы | там же | Связи графа |
| `embed_text`, `embed_pair`, `cosine_similarity` | там же | Детерминированные эмбеддинги и поиск |
| `EmotionPredictor` | `agi_evolution/domain/entities/emotion_predictor.py` | FCFF-предиктор эмоциональной реакции |
| `Predictor` | `agi_evolution/domain/entities/predictor.py` | Базовый FCFF, мутация/кроссовер/валидация |
| `EmotionGraphRAG` | `agi_evolution/knowledge/emotions/graphrag.py` | Наполнение графа из текстов и записей |
| `EmotionEvolutionConfig`, `evolve_emotion_predictor`, `train_and_attach` | `agi_evolution/applications/evolution/emotion_evolution.py` | Генетический алгоритм обучения |
| `Mind` | `agi_evolution/runtime/cognitive_cycle.py` | Арбитраж и вызов модуляции |
| `GridBody` | `agi_evolution/runtime/embodiment/grid_body.py` | Сенсоры и исполнительные примитивы |
| `Universe` | `agi_evolution/environment/universe.py` | Среда, социальные действия, `kin_health` |
| `Executor` | `agi_evolution/runtime/action_executor.py` | Разворачивание действия в команды тела |
| `Bot` | `agi_evolution/runtime/agent.py` | Агрегат identity + genome + mind + body |
| `ScenarioRuntime`, `BotStore` | `agi_evolution/applications/simulation/` | Сборка Universe и хранение ботов |
| `PostgresEmotionGraphRepository` | `agi_evolution/infrastructure/repositories/emotion_graph_repository.py` | Хранилище графа и примеров |
| Миграция `0003` | `agi_evolution/infrastructure/persistence/migrations/0003_emotion_bigraph.sql` | Таблицы графа, примеров и колонка генома |

### 2.2. Жизненный цикл одного шага (эмоциональный срез)

```
Bot.step(world)
  → GridBody.sense(world)                     восприятие
  → Mind.decide(perception, bot)
      → _collect_proposals()                  рефлексы, инстинкты, эмоции
      → _modulate()                           EmotionSkill.modulate()
      → _think()                              мышление
      → план сознания (если включён)
      → фильтры, штрафы, сортировка Proposal.score()
      → Decision
  → Executor.execute(decision, mind, body)    действия → команды тела
  → Mind.observe(result)                      обратная связь и статистика
```

`EmotionSkill` на шаге может:

1. `appraise` — вычислить `Appraisal` (или `None`);
2. `_graph_proposal` — взять действие из графа по связи `emotion_action`;
3. `propose` — добавить `share_food`/`approach`/`flee`/`vocalize`;
4. `modulate` — умножить приоритеты чужих предложений на `1 + intensity`
   для эмоционально релевантных видов действий.

После исполнения `Mind.observe` вызывает `skill.record_outcome` (базовая
статистика `Skill.stats`), но `EmotionSkill` не ведёт отдельной
эмоциональной статистики и не сбрасывает историю эмоций по умолчанию.

---

## 3. Модель данных

### 3.1. Спецификация скила эмоций

Эмоциональный скил — обычная спека генома с `kind = "emotion"`:

```python
{
    "skill_id": "sk-emotion-<8>",
    "kind": "emotion",
    "version": 1,
    "enabled": True,
    "architecture": {"type": "appraisal_rules"},
    "hyperparams": {"expression_threshold": 0.55, "sensitivity": 1.0},
    "weights_ref": None,
    "training": {"generation": 0, "fitness": None, "examples": 0},
    "parent_ids": [],
    "origin_bot_id": None,
}
```

| Поле | Назначение |
|---|---|
| `architecture.type` | У новой реализации — `appraisal_rules` |
| `hyperparams.expression_threshold` | Порог интенсивности для выразительного действия, по умолчанию `0.55` |
| `hyperparams.sensitivity` | Множитель интенсивности, по умолчанию `1.0`; иначе берётся `genome.emotional_sensitivity` |
| `hyperparams.rules` | Необязательный список правил; если нет — `DEFAULT_APPRAISAL_RULES` |
| `training.fitness` | Фитнес после GA-обучения |
| `training.examples` | Число примеров, по которым обучали предиктор |
| `training.generation` | Поколение обучения; увеличивается при `attach_emotion_predictor` |

`build_skills` создаёт `EmotionSkill` только если спека включена и
`architecture.type != "predictor"`. Иначе по `kind` выбирается
`SKILL_CLASSES["emotion"]`.

### 3.2. `Appraisal`

```python
@dataclass
class Appraisal:
    emotion: str
    intensity: float
    valence: float
    arousal: float
    cause: str
```

| Поле | Смысл |
|---|---|
| `emotion` | Ярлык эмоции (русский для графа, английский для старых правил) |
| `intensity` | Интенсивность `[0.05..1.0]` с учётом чувствительности и уверенности |
| `valence` | Знак/окраска эмоции |
| `arousal` | Уровень возбуждения |
| `cause` | Первые 120 символов склеенного текста, вызвавшего оценку |

`Appraisal.to_dict()` округляет `intensity` до 4 знаков и всегда отдаёт
`emotion`, `valence`, `arousal`, `cause`.

### 3.3. Правила `DEFAULT_APPRAISAL_RULES`

Если предиктора нет (или он выключен), `appraise` идёт по ключевым словам.
Правило срабатывает по первому совпадению подстроки в нормализованном
тексте (lower-case).

| # | `emotion` | Ключевые слова (фрагменты) | `intensity` | `valence` | `arousal` | `boost` |
|---|---|---|---|---|---|---|
| 1 | `fear` | хищник, predator, угроза, опасность, напал, боль, огонь, костёр, костер, fire, жар, ожог | 0.8 | −0.8 | 0.9 | flee, run_away, avoid, hide |
| 2 | `жалость` | ранен, нуждается в помощи, нужна помощь, болен, слаб, соплеменник ранен | 0.85 | −0.2 | 0.5 | share_food, approach, vocalize |
| 3 | `empathy` | страдает, помощь | 0.75 | −0.2 | 0.5 | approach, share_food, vocalize |
| 4 | `joy` | радост, весел, еда, food, пища, награда, успех | 0.6 | 0.8 | 0.5 | grab, approach, explore |
| 5 | `anger` | блокир, препятств, стена, атака, удар | 0.6 | −0.6 | 0.8 | attack, move_on |
| 6 | `surprise` | нов, неизвест, странн, неожидан | 0.5 | 0.0 | 0.7 | investigate, explore |
| 7 | `trust` | друг, соплеменник, союзник, довер | 0.5 | 0.6 | 0.3 | approach, share_food, vocalize |

Для правила с `emotion == "fear"` интенсивность дополнительно растёт:
`min(1.0, intensity + 0.2 * threat)`.

### 3.4. Алиасы ярлыков и мета-параметры эмоций

`LABEL_ALIASES` связывает английские ярлыки правил с русскими ярлыками
графа:

| Английский ярлык | Русский ярлык |
|---|---|
| `fear` | `страх` |
| `joy` | `радость` |
| `empathy` | `жалость` |
| `pity` | `жалость` |
| `sympathy` | `сочувствие` |
| `anger` | `гнев` |
| `surprise` | `удивление` |
| `trust` | `доверие` |

`EMOTION_APPRAISAL_META` задаёт мета-параметры для русских ярлыков графа:

| Эмоция | `intensity` | `valence` | `arousal` | `boost` |
|---|---|---|---|---|
| `жалость` | 0.85 | −0.2 | 0.5 | share_food, approach, vocalize |
| `сочувствие` | 0.8 | −0.1 | 0.45 | share_food, approach, vocalize |
| `страх` | 0.9 | −0.9 | 0.95 | flee, run_away, avoid, hide |
| `радость` | 0.8 | 0.85 | 0.65 | vocalize, approach, explore |
| `скука` | 0.35 | −0.2 | 0.2 | explore |
| `интерес` | 0.75 | 0.55 | 0.65 | investigate, explore, approach |
| `веселье` | 0.9 | 0.9 | 0.85 | vocalize, approach |

Важно: `_meta_for` сначала ищет мета по graph-алиасу, затем по
нормализованному имени, затем по совпадающему правилу. Если не найдено
ничего, возвращается
`{"intensity": 0.5, "valence": 0.0, "arousal": 0.5, "boost": []}`.
Поэтому для `страха` через предиктор используется `intensity = 0.9` из
`skill.py`, а не `0.95` из `graphrag._EMOTION_META`.

### 3.5. Двудольный граф `EmotionBigraph`

Граф состоит из двух подграфов и перекрёстных связей:

- **граф событий**: узлы `EventNode` и причинные связи `CausalLink`
  «событие → событие»;
- **граф эмоций**: узлы `EmotionNode` и связи `EmotionTransitionLink`
  «эмоция → эмоция»;
- **перекрёстные связи**: `EventEmotionLink` «событие → эмоция» и
  `EmotionActionLink` «эмоция → событие-действие».

| Сущность | Поля/свойства |
|---|---|
| `GraphNode` | `node_id`, `graph`, `name`, `description`, `embedding`, `properties` |
| `EventNode` | `is_action`, `action_kind` |
| `EmotionNode` | `valence`, `arousal`, `intensity` (через `properties`) |
| `GraphLink` | `link_id`, `link_type`, `source_id`, `target_id`, `description`, `embedding`, `properties` |
| `CausalLink` | `link_type = "causal"` |
| `EmotionTransitionLink` | `link_type = "emotion_transition"` |
| `EventEmotionLink` | `link_type = "event_emotion"`, опционально `current_state` |
| `EmotionActionLink` | `link_type = "emotion_action"`, `action_kind` |

Идентификаторы стабильны:

- событие — `evt-<sha1[:12]>`;
- эмоция — `emo-<sha1[:12]>` (префикс `graph[:3]`, для `event` — `evt`);
- связь — `lnk-<sha1[:12]>` от
  `link_type:source_id:target_id:action_kind`.

`GraphNode.get/set` работают с полями и `properties`; `set` для
`action_kind`, `valence`, `arousal`, `intensity` обновляет эмбеддинг.
`GraphLink.get/set` аналогично; `weight` по умолчанию `1.0`.

`EmotionBigraph.add_node` при совпадении `node_id` обновляет более длинное
описание и делает `setdefault` свойств. `add_link` дедуплицирует по
`(link_type, source_id, target_id, action_kind)` и тоже делает `setdefault`.

### 3.6. Эмбеддинги

`EMBEDDING_DIM = 48`, `embed_pair` даёт `96` признаков.

Алгоритм `embed_text`:

| Шаг | Деталь |
|---|---|
| Токенизация | regex `[0-9a-zA-Zа-яА-ЯёЁ]+` |
| Фильтр | длина ≥ 3 или токен — цифры |
| Слово | `w:<token>` вес `1.0` |
| Символьные триграммы | для `^token$`, вес `0.25` каждая |
| Префикс | для длины ≥ 4 `p:<token[:5]>`, вес `0.55` |
| Хэш | SHA-256: индекс `digest[:4] % dim`, знак по `digest[4] & 1` |
| Норма | L2-нормализация |

`cosine_similarity` используется для поиска узлов/связей. Поиск возвращает
только положительные косинусы и сортирует по убыванию.

### 3.7. Эмоциональная лексика предиктора

`DEFAULT_EMOTIONS` — целевые классы предиктора:

```python
("жалость", "страх", "радость", "интерес", "скука", "веселье")
```

`сочувствие` в этот набор не входит: в seed-графе есть узел `сочувствие`
и примеры с ним, но при обучении с `DEFAULT_EMOTIONS` они отбрасываются
`prepare_training_data`.

### 3.8. Поля `Perception`, релевантные эмоциям

`GridBody.sense` формирует `Perception`, из которого `EmotionSkill` читает:

| Поле | Смысл |
|---|---|
| `event_description` | Текущее событие (см. 11.1) |
| `threat` | Угроза `0..1` |
| `food_inventory` | Единиц еды в инвентаре |
| `hunger` | Признак голода |
| `kin_nearby` | Рядом есть другой бот |
| `kin_injured` | Ближайший соплеменник ранен |
| `injured_kin_nearby` | Рядом есть раненый соплеменник |
| `kin_health` | Здоровье ближайшего соплеменника |
| `context` | Словарь служебных сигналов (см. ниже) |

Ключи `context`, которые использует `EmotionSkill`:

| Ключ | Происхождение | Смысл |
|---|---|---|
| `event_description` | `GridBody.sense` | Дублирует событие |
| `nearby_type` | `GridBody.sense` | Тип ближайшего объекта |
| `task`, `goal` | из мира/сценария | Задача и цель |
| `other_bots` | `GridBody.sense` | Список видимых ботов |
| `injured_kin` | `GridBody.sense` | Список раненых (`health < 30`) |
| `nearest_injured_kin_position` | `GridBody.sense` | Позиция ближайшего раненого |
| `nearest_injured_kin_bot_id` | `GridBody.sense` | ID ближайшего раненого |
| `nearest_injured_kin_distance` | `GridBody.sense` | Дистанция до раненого |
| `nearest_injured_kin_health` | `GridBody.sense` | Здоровье раненого |
| `threat_position` | `GridBody.sense` | Куда бежать от угрозы |
| `nearest_predator_position` | `GridBody.sense` | Резервная цель бегства |
| `position` | `GridBody.sense` | Позиция тела |

---

## 4. Алгоритм `EmotionSkill`

### 4.1. Инициализация

```python
def __init__(self, spec, genome, **options):
    super().__init__(spec, genome, **options)
    self.rules = self.hyperparams.get("rules") or DEFAULT_APPRAISAL_RULES
    self.predictor = EmotionPredictor.from_dict(
        getattr(self.genome, "emotion_predictor", None)
    )
    self.emotion_graph = options.get("emotion_graph")
    if self.emotion_graph is None:
        knowledge = options.get("knowledge")
        self.emotion_graph = getattr(knowledge, "emotion_graph", None)
    self.current = None
    self.history = []
```

`current` — последний `Appraisal`, `history` — до 100 последних записей.
`reset()` очищает только `current`; `history` не сбрасывается. `history`
не входит в `Skill.snapshot()`.

### 4.2. Тексты ситуации

```python
def _text(self, perception):
    context = perception.context
    return join([
        perception.get("event_description", ""),
        context.get("event_description", ""),
        context.get("nearby_type", ""),
        context.get("task", ""),
        context.get("goal", ""),
    ])
```

`_join_text` приводит к lower, пропускает `None`, `"none"`, `"null"`,
пустые и дубли.

`_situation_text` — те же поля **без** `nearby_type`, с fallback на `_text`.
Она используется только путём предиктора, чтобы служебные типы объектов
(`predator`, `food`) не уводили короткий запрос от обучающих текстов.

### 4.3. `appraise`: предиктор или правила

Псевдокод:

```python
def appraise(perception):
    text = _text(perception)
    if not text:
        return None                     # current не меняется
    sensitivity = hyperparams.sensitivity или genome.emotional_sensitivity

    if predictor is not None and predictor.enabled:
        prediction = predictor.predict(_situation_text(perception),
                                        _state_label())
        if prediction is not None:
            label, probability = prediction
            meta = _meta_for(label)
            confidence = clamp(probability, 0, 1)
            intensity = clamp(
                meta.intensity * sensitivity * (0.6 + 0.4 * confidence),
                0.05, 1.0)
            appraisal = Appraisal(label, intensity, meta.valence,
                                  meta.arousal, text[:120])
            current = appraisal; history.append(appraisal)
            return appraisal

    for rule in rules:                  # первое совпадение подстроки
        if any(keyword in text for keyword in rule.keywords):
            intensity = min(1.0, rule.intensity * sensitivity)
            if rule.emotion == "fear":
                intensity = min(1.0, intensity + 0.2 * threat)
            appraisal = Appraisal(rule.emotion, intensity, rule.valence,
                                  rule.arousal, text[:120])
            current = appraisal; history.append(appraisal)
            return appraisal

    current = None
    return None
```

`_state_label()` возвращает graph-алиас текущей эмоции или `""`. История
обрезается до последних 100 записей.

### 4.4. `_graph_actions` и требование точного имени

```python
def _graph_actions(self, emotion):
    graph = self.emotion_graph
    if graph is None or not emotion:
        return []
    label = self._graph_label(emotion)
    node = graph.find_emotion(label)
    if node is None or normalize(node.name) != normalize(label):
        return []
    return list(graph.actions_for_emotion(node) or [])
```

Нюанс: `find_emotion` умеет искать по косинусу, но `_graph_actions` затем
требует **точного** совпадения `node.name` с graph-алиасом. Поэтому
cosine-fallback `find_emotion` не пропускает действие, если имя найденного
узла не совпало.

### 4.5. `_graph_proposal`: какие действия и с какими параметрами

`_graph_proposal` перебирает действия связи `emotion_action` для текущей
эмоции. Если ни одно не подходит, возвращает `None`.

| Действие (`action_kind`) | Условие | Приоритет | Уверенность | Latency | Risk | `rule_id` |
|---|---|---|---|---|---|---|
| `share_food` | Есть цель-раненый, `food_inventory > 0`, дистанция ≤ 1.5 | 3.2 | `max(0.5, min(1, intensity))` | 0.3 | 0.05 | `emotion:{emotion}:share_food` |
| `approach` вместо `share_food` | Цель-раненый дальше 1.5 | 3.0 | `max(0.5, min(1, intensity))` | 0.3 | 0.05 | `emotion:{emotion}:approach_injured_kin` |
| `flee`/`run_away`/`avoid`/`retreat`/`move_backward` | `threat > 0` | 1.6 | `max(0.5, min(1, intensity))` | 0.25 | 0.05 | `emotion:{emotion}:{kind}` |
| `vocalize` | `intensity >= expression_threshold` | 0.15 | `intensity` | 0.3 | 0.0 | `emotion:{emotion}:vocalize` |
| прочие | `intensity >= expression_threshold` | 0.8 | `intensity` | 0.3 | 0.05 | `emotion:{emotion}:{kind}` |

Цель-раненый ищется так:

1. `context.nearest_injured_kin_position` / `nearest_injured_kin_bot_id`;
2. если позиции нет — скан `context.other_bots`, фильтр `health < 30.0`,
   сортировка по `distance`, берётся первый;
3. роли и `alive` при скане не проверяются.

Для `share_food`:

- при наличии ключа `food_inventory` и значении `<= 0` действие не
  создаётся;
- `params` содержит `target` (позиция) и, если известен, `kin_bot_id`;
- при `distance > SHARE_REACH = 1.5` создаётся `approach`.

Для бегства берётся `context.threat_position` или
`context.nearest_predator_position`.

### 4.6. `propose`

```python
def propose(perception, mind, existing=None):
    appraisal = appraise(perception)
    if appraisal is None:
        return None
    graph_proposal = _graph_proposal(appraisal, perception)
    if graph_proposal is not None:
        return graph_proposal

    # Провал graph-действия при пустом инвентаре и раненом:
    # уступаем поиску еды, не тратим шаг на вокализацию.
    if "food_inventory" in perception
       and perception.signal("food_inventory", 0.0) <= 0.0
       and _injured_kin_target(perception) is not None:
        return None

    threshold = expression_threshold
    if appraisal.intensity < threshold:
        return None
    return Proposal(kind="vocalize", priority=0.15,
                    confidence=appraisal.intensity, latency_ms=0.3,
                    risk=0.0, rule_id=f"emotion:{emotion}")
```

Итог: эмоция сама по себе порождает `vocalize`. Всё остальное — либо
graph-действие, либо модуляция чужих предложений.

### 4.7. `modulate`

```python
def modulate(proposals, perception, mind):
    appraisal = current or appraise(perception)
    if appraisal is None:
        return proposals
    boost_map = {}
    factor = 1.0 + appraisal.intensity
    для правил, meta и graph-действий, совпадающих с эмоцией:
        boost_map[kind] = max(boost_map.get(kind, 1.0), factor)
    для каждого proposal:
        priority *= boost_map.get(kind, 1.0)
        explanation["emotion"] = appraisal.emotion
        explanation["emotion_factor"] = factor
    return proposals
```

Модуляция меняет только `priority` и `explanation`; новых предложений не
добавляет. Коэффициент — `max(1 + intensity)` по совпадающим boost-спискам
правил, мета и graph-действий.

### 4.8. Обратная связь и статистика

`EmotionSkill` не переопределяет `record_outcome`, поэтому накапливается
общая статистика `Skill.stats`: `total`, `success`, `reward`, `latency_ms`.
`reset()` очищает `current`, но не историю эмоций и не статистику.
`Mind.observe` вызывает `record_outcome` для скила, если
`result.skill_id` совпадает или `skill.observes_all`.

---

## 5. `EmotionBigraph`

### 5.1. Создание и доступ

| Метод | Поведение |
|---|---|
| `add_event(name, description, **properties)` | Создаёт `EventNode` |
| `add_emotion(name, description, **properties)` | Создаёт `EmotionNode` |
| `add_action_event(name, action_kind, ...)` | Создаёт `EventNode` с `action_kind` и `is_action=True` |
| `add_causal_link(source, target, ...)` | `CausalLink` |
| `add_transition_link(source, target, ...)` | `EmotionTransitionLink` |
| `add_event_emotion_link(event, emotion, ...)` | `EventEmotionLink` |
| `add_emotion_action_link(emotion, action, action_kind, ...)` | `EmotionActionLink` |
| `get_node(id_or_name)` | По id или нормализованному имени |
| `events()/emotions()` | Списки узлов |
| `links_of_type(type)` | Связи данного типа |
| `outgoing_links(node, type=None)` | Исходящие связи |
| `incoming_links(node, type=None)` | Входящие связи |

### 5.2. Поиск

| Метод | Алгоритм |
|---|---|
| `search_nodes(query, graph=None, limit=5)` | Косинус > 0, сортировка |
| `search_links(query, link_type=None, limit=5)` | Косинус > 0, сортировка |
| `find_emotion(name_or_text)` | Точное имя, затем cosine по эмоциям |
| `find_event(name_or_text)` | Точное имя, затем cosine по событиям |
| `emotions_for_event(event, limit=3)` | Связи `event_emotion`, иначе cosine |
| `action_links_for_emotion(emotion)` | Пары `(EventNode, EmotionActionLink)` |
| `actions_for_emotion(emotion)` | Словари действий (см. ниже) |
| `emotions_for_action(action_kind)` | Эмоции, ведущие к действию |

`actions_for_emotion` возвращает словари:

```python
{
    "action_kind": "share_food",
    "action_name": "помощь",
    "action_id": "evt-...",
    "link_id": "lnk-...",
    "description": "жалость ведёт к действию помощь",
    "link": EmotionActionLink,
    "target_node": EventNode,
}
```

### 5.3. Обучающие примеры `training_samples`

Строятся из связей `event_emotion`, причинных цепочек и переходов эмоций.
Поля примера:

| Поле | Смысл |
|---|---|
| `input` | `situation` или `situation [состояние: current_state]` |
| `situation` | Название/описание события |
| `current_state` | Текущая эмоция (или `""`) |
| `label` | Целевая эмоция |
| `event_id`, `emotion_id`, `link_id` | Идентификаторы источника |
| `source` | `event_emotion`, `event_emotion_description`, `event_emotion_chain`, `emotion_transition`, `emotion_transition_description` |

Алгоритм:

1. **Базовый пример**: имя события без состояния, если оно не задано явно.
2. **Описание события**: если описание отличается от имени.
3. **Причинная цепочка**: до `max_depth = 2`; состояние — эмоция
   предыдущего события цепочки.
4. **Переходы эмоций**: привязываются к событиям, вызывающим **целевую**
   эмоцию, а не исходную. Например, `страх → жалость` даёт ситуацию
   «встреча с раненым соплеменником» при состоянии `страх`, но не даёт
   жалость для «встреча с хищником».

Дедупликация — по
`(situation.lower(), current_state.lower(), label.lower())`.
`training_pairs()` возвращает `(input, label)`.

### 5.4. Сериализация

`to_dict()` отдаёт `{"nodes": [...], "links": [...]}`;
`from_dict` восстанавливает конкретные классы узлов и связей по `graph` и
`link_type`. Тест `test_serialization_roundtrip_preserves_graph`
подтверждает совпадение числа узлов/связей, действий и обучающих пар.

---

## 6. `EmotionPredictor`

### 6.1. Архитектура

`EmotionPredictor` наследует `Predictor` и использует FCFF:

- вход — `96` признаков: `situation_emb_0..47` + `state_emb_0..47`;
- выход — `len(actions)` вероятностей (softmax);
- по умолчанию слои `[96, 8, 6]`;
- ReLU на скрытых слоях, softmax на выходе.

```python
DEFAULT_EMOTIONS = (
    "жалость", "страх", "радость", "интерес", "скука", "веселье"
)
```

`EmotionPredictor.__init__` при `layers is None` строит
`[embedding_dim * 2, 8, len(actions)]`.

### 6.2. Вход и предсказание

| Метод | Поведение |
|---|---|
| `input_vector(situation, current_state=None)` | `embed_pair(situation, state)` |
| `forward_emotion(...)` | Прямой проход по входному вектору |
| `ranked(...)` | Список `(action, probability)` по убыванию |
| `predict(...)` | Верхняя пара или `None` |
| `_split_input` | Строка, словарь (`situation`/`current_state`/`input`), кортеж из двух строк или `Perception`-подобный объект |

`_split_input` для словаря без ключей `situation/current_state/input`
извлекает текст через `_text_from_perception`, включая `nearby_type`
(это внутренняя логика предиктора, не `_situation_text` скила).

### 6.3. Генетические операторы

| Операция | Поведение |
|---|---|
| `clone` | Глубокая копия |
| `mutate` | Наследует мутацию весов/топологии базового `Predictor`; по умолчанию `max_layers=4`, `max_neurons=12` |
| `crossover` | При одинаковых `layers` и `actions` — поэлементно 50/50; иначе — клон родителя с большим числом слоёв |
| `validate` | Проверки `Predictor` + `embedding_dim > 0` + `len(features) == 2 * embedding_dim` |
| `to_dict` | Добавляет `embedding_dim` и `kind = "emotion_predictor"` |
| `from_dict` | `None`, если нет непустого `layers` |

Базовый `Predictor.forward`: линейный слой → ReLU на всех, кроме
последнего → softmax на последнем.

---

## 7. GraphRAG и seed-граф

### 7.1. Парсинг текста и записей

`EmotionGraphRAG` понимает поля (русские и английские):

| Поле | Алиасы |
|---|---|
| Ситуация | ситуация, событие, situation, event |
| Описание | описание, description |
| Эмоция | эмоция, эмоциональная реакция, эмоция-реакция, emotion |
| Описание эмоции | описание эмоции, emotion_description |
| Действие | действие, action |
| Тип действия | тип действия, действие_тип, action_kind |
| Цепочка | цепочка, цепочка событий, chain |
| Переход | переход, переход эмоций, transition |
| Состояние | состояние, текущее состояние, current_state |

Правила `parse_text`:

- пустая строка или строка только из `-`/`=`/`*` завершает запись;
- строки без `:` игнорируются;
- `chain` разбирается по стрелкам `->`, `→`, `=>`, `⟶`;
- последовательные `chain`-строки склеиваются, если конец предыдущей не
  совпадает с началом новой;
- `transition` накапливает пары.

`ingest_record` создаёт:

- события и причинные связи для `causal_chain`;
- `event_emotion` с опциональным `current_state`;
- `emotion_transition`;
- `emotion_action` с `action_kind` через `_ACTION_ALIASES`.

### 7.2. Алиасы действий

| Фраза | `action_kind` |
|---|---|
| помощь, оказание помощи, оказать помощь, поделиться едой, накормить | `share_food` |
| смех, смеяться, весёлые разговоры, веселые разговоры, смех и танцы | `vocalize` |
| убежать, бегство | `flee` |
| приветствие, поприветствовать, пожать руку, обнять, беседа, обмен мнениями, поздравление, радость | `vocalize` |

### 7.3. Seed-граф

`build_seed_emotion_graph()` собирает:

- `SEED_TEXTS` — текстовые описания ситуаций;
- `_SEED_CORPUS_RECORDS` — структурированные записи, включая `сочувствие`,
  причинную цепочку и переходы.

Фактически получается:

| Показатель | Значение |
|---|---|
| Узлов всего | 23 |
| Событий | 16 |
| Эмоций | 7 |
| Связей всего | 25 |
| `event_emotion` | 10 |
| `emotion_action` | 9 |
| `emotion_transition` | 5 |
| `causal` | 1 |

Эмоции графа: `веселье`, `жалость`, `интерес`, `радость`, `скука`,
`сочувствие`, `страх`.

Действия по эмоциям:

| Эмоция | Действия |
|---|---|
| `жалость` | `share_food` («помощь») |
| `сочувствие` | `share_food` («оказание помощи») |
| `страх` | `flee` («убежать») |
| `радость` | `vocalize` («смех», «поздравление») |
| `скука` | `vocalize` («беседа») |
| `интерес` | `vocalize` («беседа») |
| `веселье` | `vocalize` («смех и танцы», «смех») |

Причинная связь: «нападение хищника на соплеменника» →
«встреча с раненым соплеменником».

Переходы: `страх → жалость`, `жалость → радость`, `радость → веселье`,
`интерес → радость`, `скука → интерес`.

### 7.4. Обучающая выборка seed-графа

`build_seed_emotion_graph().training_samples()` даёт 32 примера:

| `source` | Примеров |
|---|---|
| `event_emotion` | 10 |
| `emotion_transition` | 8 |
| `event_emotion_description` | 7 |
| `emotion_transition_description` | 5 |
| `event_emotion_chain` | 2 |

Распределение меток: `радость` — 9, `веселье` — 8, `жалость` — 5,
`страх` — 3, `сочувствие` — 3, `скука` — 2, `интерес` — 2.

После `prepare_training_data(samples, DEFAULT_EMOTIONS)` остаётся 29
примеров: три примера с меткой `сочувствие` отбрасываются, потому что этой
метки нет в `DEFAULT_EMOTIONS`.

---

## 8. GA-обучение в `emotion_evolution.py`

### 8.1. `EmotionEvolutionConfig`

| Поле | Значение по умолчанию |
|---|---|
| `generations` | 80 |
| `population_size` | 32 |
| `elite` | 4 |
| `tournament` | 3 |
| `mutation_rate` | 0.15 |
| `crossover_rate` | 0.7 |
| `hidden` | `(8,)` |
| `max_layers` | 3 |
| `max_neurons` | 12 |
| `seed` | 7 |
| `max_depth` | 2 |

В тестах используется `EmotionEvolutionConfig(generations=30,
population_size=16)`.

### 8.2. Подготовка и фитнес

`build_emotion_training_samples(source)` принимает `EmotionBigraph`,
объект с `training_samples`, список словарей или пар.

`sample_label` достаёт `(situation, current_state, label)`.
`prepare_training_data`:

- пропускает метки, которых нет в `actions`;
- дедуплицирует по `(situation.lower(), state.lower(), label)`;
- кодирует вход `embed_pair(situation, state)`;
- возвращает `[(vector, target_index, label)]`.

`evaluate_prepared`:

```
mean_probability = средняя вероятность правильной метки
accuracy         = top-1 точность

balanced_probability = среднее по классам вероятностей
balanced_accuracy    = среднее по классам top-1
fitness = balanced_probability + 0.5 * balanced_accuracy
```

Балансировка по классам нужна, чтобы редкие `жалость`, `скука`, `интерес`
весили столько же, сколько частые `радость`/`веселье`.

`evaluate_emotion_predictor` возвращает
`{"fitness", "mean_probability", "accuracy", "samples"}`.

### 8.3. `evolve_emotion_predictor`

1. Строит примеры и `action_names` (`DEFAULT_EMOTIONS` или явные `actions`).
2. `prepare_training_data`; при пустом результате —
   `ValueError("emotion training data has no usable samples")`.
3. Создаёт `max(2, population_size)` случайных особей с seed
   `seed * 1009 + index * 7919`.
4. Если `len(hidden) == 1`, первую особь заменяет `_prototype_predictor` —
   центроидный классификатор по эмоциям.
5. Цикл поколений: оценка, сортировка, элита `max(1, elite)`, турнир с
   возвращением, кроссовер с вероятностью `crossover_rate`, мутация с
   `max_layers=max(2, max_layers)`, `max_neurons=max(4, max_neurons)`,
   откат к `left.clone()` при непустом `validate()`.
6. Возвращает:

```python
{
    "predictor": best,
    "history": [...],
    "samples": [...],
    "fitness": ...,
    "mean_probability": ...,
    "accuracy": ...,
    "actions": [...],
    "embedding_dim": 48,
}
```

### 8.4. `attach_emotion_predictor` и `train_and_attach`

`attach_emotion_predictor`:

- пишет `genome.emotion_predictor = predictor.to_dict()`;
- у первой emotion-спеки включает `enabled = True`;
- если переданы, прописывает `training.fitness` и `training.examples`;
- всегда увеличивает `training.generation` на 1.

`train_and_attach`:

- при `graph is None` строит seed-граф;
- берёт `genome or BotGenome.default()`;
- вызывает `evolve_emotion_predictor`;
- возвращает результат плюс `genome` и `graph`.

Фактический результат тестового запуска
(`generations=30, population_size=16`):

| Показатель | Значение |
|---|---|
| `fitness` | 1.345242 |
| `mean_probability` | 0.864048 |
| `accuracy` | 1.0 |
| `samples` | 32 |
| Слои предиктора | `[96, 6, 6]` |
| `embedding_dim` | 48 |
| `actions` | `жалость, страх, радость, интерес, скука, веселье` |
| История | 30 поколений |
| Поколение 0 | `best=1.081592`, `mean=0.287601`, `accuracy=0.965517` |
| Поколение 29 | `best=1.345242`, `mean=1.321085`, `accuracy=1.0` |

Предсказания обученного предиктора:

| Запрос | Предсказание | Вероятность |
|---|---|---|
| встреча с раненым соплеменником | `жалость` | 0.426691 |
| встреча с хищником | `страх` | 0.636686 |
| встреча с другом, с которым давно не виделся | `радость` | 0.823127 |
| встреча с коллегой | `скука` | 0.925709 |
| встреча с приятным собеседником | `интерес` | 0.650954 |
| радостное событие | `веселье` | 0.950209 |
| встреча с раненым соплеменником + состояние `страх` | `жалость` | 0.967336 |

---

## 9. Геном и эволюция

### 9.1. Поле `emotion_predictor`

- входит в `_SPECIAL_KEYS`;
- по умолчанию `{}` — предиктор выключен;
- участвует в `get`/`set`, `to_dict`/`from_dict`, `content_hash`;
- сериализуется как обычный dict с ключами `enabled`, `features`,
  `actions`, `layers`, `weights`, `biases`, `embedding_dim`, `kind`.

`BotGenome.default()` имеет `emotion_predictor == {}`.
`BotGenome.from_dict(BotGenome.default().to_dict())` сохраняет равенство.

### 9.2. Эмоциональная чувствительность

В `DEFAULT_PARAMS` есть `emotional_sensitivity = 1.0`. Если в спеке скила
нет `hyperparams.sensitivity`, `appraise` берёт это значение.

### 9.3. Мутация и кроссовер

`BotGenome.mutate`:

- мутирует числовые подзначения параметров-словарей;
- мутирует гиперпараметры скилов (`int ±1`, `float ×[0.85, 1.15]`);
- при непустом `emotion_predictor` вызывает
  `EmotionPredictor.from_dict(...).mutate(rng, rate)`.

`BotGenome.crossover`:

- `_crossover_emotion_predictor`: если у одного родителя предиктора нет,
  копирует предиктор другого; иначе `left.crossover(right, rng)`;
- `_crossover_skills` создаёт новую спеку эмоции с
  `parent_ids`, новой версией и обнулённым `training`.

### 9.4. `weakened()` и соплеменники

`BotGenome.weakened(factor=0.75)`:

- ослабляет `strength`, `speed`, `intellectual_level` (min `0.1`);
- уменьшает `max_hp` (min `1`);
- **выключает** спеки `thinking` и `emotion`;
- очищает `emotion_predictor = {}`;
- сохраняет рефлексы и инстинкты.

`Bot.spawn_kin` использует `BotGenome.weakened()`, поэтому соплеменник не
имеет обученного предиктора эмоций и эмоционального скила; он продолжает
искать еду и реагировать на угрозы рефлексами/инстинктами.

### 9.5. Хеш и целостность

`content_hash()` сериализует весь геном (включая `emotion_predictor`)
сортированными ключами и возвращает SHA-256. Любое изменение предиктора
меняет хеш.

---

## 10. Интеграция с `Mind` и арбитраж

### 10.1. Подключение графа

`Mind.__init__`:

```python
self.emotion_graph = (
    emotion_graph
    if emotion_graph is not None
    else getattr(knowledge, "emotion_graph", None)
)
self.skills = build_skills(
    genome,
    knowledge=knowledge,
    moral_filter=moral_filter,
    emotion_graph=self.emotion_graph,
)
```

То есть граф можно передать напрямую в `Mind`/`Bot` или положить в
`knowledge.emotion_graph` (`InMemoryKnowledgeProvider`).

### 10.2. Сбор предложений и модуляция

`Mind._collect_proposals` обходит включённые скилы, **кроме**
`thinking` и `consciousness`, и вызывает `propose(perception, self,
existing=proposals)`.

`Mind._modulate` для каждого включённого emotion-скила вызывает
`skill.modulate(result, perception, self)`, перехватывая ошибки в
`skill.last_error`.

Порядок в `Mind.decide`:

1. `_collect_proposals`;
2. `_modulate`;
3. `_think`;
4. план сознания (если `dispatcher_enabled`);
5. удаление `_FLEE_KINDS` при `in_shelter > 0`;
6. `consciousness.filter`;
7. `proposals[:max_proposals]`;
8. штрафы `penalty` за недавние неудачи;
9. `forbidden_kinds`;
10. `_exhausted` (кроме бегства);
11. сортировка по `Proposal.score()`;
12. `safety`-фильтр при `threat > 0`;
13. `consciousness.allows`;
14. при пустом списке — forced thinking, если настроено;
15. `Decision`.

`Proposal.score()`:

```
score = priority * confidence * (1 - risk) / latency / (1 + penalty)
```

где `latency` не меньше `0.1`.

### 10.3. Что даёт эмоция в конкуренции

- `share_food` из графа имеет `priority = 3.2` и низкий `risk = 0.05`,
  поэтому обычно выигрывает у инстинктов и рефлексов при раненом
  соплеменнике.
- `approach` к раненому — `priority = 3.0`.
- `flee` — `priority = 1.6` и `latency = 0.25`; бегство не отстраняется
  механизмом `_exhausted`.
- `vocalize` — слабый сигнал `priority = 0.15`, но модуляция может
  поднять приоритет чужих действий через `explanation.emotion_factor`.
- При `threat > 0` `safety`-фильтр пропускает `_FLEE_KINDS` и `hide`
  с приоритетом не ниже `safety_priority = 0.85`.

### 10.4. Наблюдение и сброс

`Mind.observe`:

- пишет результат в `outcomes` и `memory`;
- запоминает успех/неудачу правила (`_note_success`/`_note_failure`);
- вызывает `skill.record_outcome` для подходящих скилов;
- продвигает план сознания и записывает опыт.

`Mind.reset_runtime(full=False)` вызывает `skill.reset()` у всех скилов.
Для `EmotionSkill` это очищает `current`, но **не** `history`; `full=True`
дополнительно очищает память и исходы.

---

## 11. Восприятие `GridBody`/`Universe`

### 11.1. Событие `event_description`

`GridBody.sense` выбирает событие по приоритету:

```
predator > food > fire > sound > injured > object > empty
```

| Условие | `event_description` |
|---|---|
| Есть хищник | `встреча с хищником` |
| Есть еда | `встреча с едой` |
| Есть огонь | `рядом огонь` |
| Есть услышанный звук | `слышен звук: <sound>` |
| Есть раненый (`health < 30`, дистанция < min(5, vision_range)) | `встреча с раненым соплеменником` |
| Есть объект | `рядом объект: <kind>` |
| Ничего | `пусто` |

### 11.2. Поля о соплеменниках

`GridBody.sense` формирует `other_bots` для ботов в пределах
`vision_range` с полями:

`type`, `bot`, `bot_id`, `role`, `position`, `distance`, `health`,
`food_reserve`, `alive`.

`injured` — подсписок живых с `health < 30` и
`distance < min(5, vision_range)`. В `context` выставляются
`nearest_kin_*`, `nearest_injured_kin_*`, `injured_kin`,
`injured_kin_nearby`.

`kin_nearby = 1.0`, если в поле зрения есть хоть один другой бот;
`kin_injured = injured_kin_nearby = 1.0`, если есть раненый.

### 11.3. Сигнал `kin_health` от Universe

`Universe._broadcast_sensations` после очистки ощущений рассылает
`kin_health` только о ботах с `role == "kin"` в пределах
`share_range = 1.5`. Payload:

```python
{
    "value": 1.0 if injured_count else 0.0,
    "items": [
        {
            "bot_id": ..., "role": "kin", "health": ...,
            "threshold": 30.0, "injured": bool,
            "position": [x, z], "distance": ..., "alive": True,
        }
    ],
    "signals": {"kin_injured": ..., "kin_health": ...},
}
```

`GridBody._merge_external_signals` обрабатывает `kin_health` отдельно:
ставит `nearest_kin_*`, `kin_nearby`, `kin_health`, `kin_injured`,
`injured_kin_nearby`, `nearest_injured_kin_*`; **не** трактует
соплеменников как угрозу или объект. При отсутствии угрозы
`event_description` меняется на «встреча с раненым соплеменником».

---

## 12. Исполнение действий `ActionExecutor`/`GridBody`

### 12.1. Схемы, релевантные эмоциям

| Действие | Схема | Результат |
|---|---|---|
| `share_food` (алиасы `feed`, `give_food`) | `ShareFoodSchema` | `EffectorCommand("manipulator", "share_food", value=target, params={"amount": amount})` |
| `vocalize` (алиасы `emit_sound`, `speak`) | `VocalizeSchema` | `EffectorCommand("voice", "emit_sound", value=params.get("emotion","sound"), params=dict(params))` |
| `greet` (алиасы `hello`, `salute`) | `GreetSchema` | `EffectorCommand("voice", "greet", value=target, params=dict(params))` |
| `flee` (алиасы `run_away`, `escape`) | `FleeSchema` | `EffectorCommand("locomotion", "move_away", value=target, params={"cells": ...})`; reward `0.3`/`-0.05` |
| `retreat` (алиасы `withdraw`, `step_back`) | `RetreatSchema` | `move_away` на одну клетку; reward `0.25`/`-0.03` |
| `avoid` (алиас `dodge`) | `AvoidSchema` | `move_away`; без цели — `turn_right` |
| `approach` (алиас `go_to`) | `ApproachSchema` | `move_toward` к цели; reward `0.2`/`-0.02` |

### 12.2. `GridBody.apply` для `share_food`

```python
if op == "share_food":
    target = command.value or command.params.get("target")
    amount = int(command.params.get("amount", 1))
    result = self._share_food(target, amount)
```

`GridBody._share_food`:

- `target is None` → `no_target`;
- `food_reserve < amount` → `no_food_reserve`;
- `target.alive is False` → `target_dead`;
- у цели нет `food_reserve` → `target_cannot_receive_food`;
- иначе списывает `food_reserve` дарителя, добавляет `food_reserve` цели,
  лечит цель на `+10.0` до `max_hp`;
- эффекты: `food_given`, `target_health = 10.0`, `reward = 0.5`.

`ShareFoodSchema.reward`: `0.5` при успехе, `-0.02` иначе.

### 12.3. `vocalize` и другие примитивы

`GridBody.emit_sound`:

- записывает `last_sound`;
- reason `sound_emitted`;
- эффект `sound=<value>`.

`GridBody` также обрабатывает `greet` (`reason="greeted"`, эффект
`greet=1`), `share_knowledge` (`knowledge_shared`), `eat`, `grab`,
`release`, `move_*`, `explore`, `hide`.

### 12.4. `Executor.execute`

- Неизвестная схема → `unknown_action:<kind>`, reward `-0.1`.
- `can_execute == False` → `body_cannot_execute:<kind>`, reward `-0.1`.
- Успех — все команды успешны; исключение: `move_on`/`flee` считаются
  успешными, если успешна хотя бы одна команда.
- Нет команд → `success = True`.
- `effects["reward"]` прибавляется к базовой награде схемы.
- В `ActionResult` переносятся `skill_id` и `rule_id`.

### 12.5. Нюанс социальных действий

Реальный обмен едой в сценарии выполняет не тело, а `Universe`:

1. `Mind.decide` выбирает `share_food` с `target`-позицией и/или
   `kin_bot_id`;
2. `Executor`/`GridBody` могут не найти по цели `food_reserve` и вернуть
   `target_cannot_receive_food`;
3. `Universe._step_bots` после `Bot.step` вызывает
   `_apply_social_action(bot, "share_food")`;
4. `_apply_social_action` разрешает явную цель (`kin_bot_id`, `bot_id`,
   `recipient`, `target`, позицию и т.п.) в пределах `share_range`,
   иначе берёт ближайшего;
5. `Universe._transfer_food` вызывает
   `donor_body._share_food(recipient_body, 1)` с **объектом-телом**
   получателя и логирует `food_shared` и `received_food`;
6. в лог действия бота пишется **результат мира**, а не ответ тела.

Тест `test_trained_bot_pities_injured_kin_and_shares_food` подтверждает
именно этот путь: в логе действия `success=True`, `target=kin.bot_id`,
`amount=1`, а у соплеменника появляется `received_food` с
`health_before=15.0`, `health_after=25.0`, `health_gain=10.0`,
`food_reserve_after=1`.

---

## 13. `Bot`, `BotStore`, `ScenarioRuntime`, `PostgresBotRepository`

### 13.1. `Bot`

- `Bot.__init__` создаёт `Mind` с `knowledge`, `moral_filter`,
  `emotion_graph`;
- `Bot.spawn`/`spawn_kin` пробрасывают граф и знания в тело и психику;
- `Bot.reproduce` берёт `emotion_graph`/`knowledge`/`moral_filter` из
  аргументов или из `self.mind`;
- `Bot.reset(full=False)` вызывает `body.reset` и
  `mind.reset_runtime(full)` без сброса счётчиков тела/истории эмоций по
  умолчанию;
- `Bot.step` — sense → decide → execute → observe;
- `Bot.load` восстанавливает геном и статистики скилов.

### 13.2. `ScenarioRuntime.build_universe`

`build_universe(definition, bot)`:

- нормализует определение и строит `Landscape`;
- формирует `UniverseConfig` с `task`, `goal`, `success_criteria`,
  `max_steps`, `seed`;
- вызывает `bot.reset(full=False)`;
- добавляет игрока и соплеменников через `Bot.spawn_kin`, передавая
  `emotion_graph` и `knowledge` из `bot.mind`;
- seed соплеменника — `spec.get("seed", index)`.

### 13.3. `BotStore`

- `BotStore.load` восстанавливает геном и тело, а затем создаёт `Bot` с
  `emotion_graph=build_seed_emotion_graph()`;
- `BotStore.save` сохраняет `genome` целиком, включая
  `emotion_predictor`, и статистики скилов.

### 13.4. `PostgresBotRepository`

- `save_genome` пишет колонку `emotion_predictor` (`jsonb`);
- `load_bot` возвращает `genome["emotion_predictor"]` (или `{}`);
- `InMemoryKnowledgeProvider` хранит `emotion_graph`.

### 13.5. Миграция `0003_emotion_bigraph.sql`

Аддитивная и идемпотентная. Добавляет:

| Объект | Назначение |
|---|---|
| `bot_genomes.emotion_predictor jsonb NOT NULL DEFAULT '{}'` | Предиктор в геноме |
| `emotion_graph_nodes` | Узлы графа (`graph_id`, `node_id`, `node_type`, `graph`, `name`, `description`, `embedding`, `properties`) |
| `emotion_graph_links` | Связи (`graph_id`, `link_id`, `link_type`, `source_id`, `target_id`, `description`, `embedding`, `properties`) |
| `emotion_training_samples` | Примеры (`sample_id bigserial`, `graph_id`, `situation`, `current_state`, `label`, `input`, `event_id`, `emotion_id`, `link_id`, `source`, `metadata`) |
| Индексы | По `graph_id` + типу узла/связи, по `source_id`, `target_id`, по `source` примеров |

### 13.6. Хранилище графа и примеров

`InMemoryEmotionGraphRepository`:

- `save_graph` делает глубокую копию `to_dict()`, при необходимости
  сохраняет `training_samples()`;
- `load_graph` возвращает `EmotionBigraph.from_dict`;
- `save_training_samples`, `load_training_samples`, `training_pairs`,
  `delete_graph`.

`PostgresEmotionGraphRepository`:

- `psycopg2` импортируется лениво;
- `save_graph` делает `DELETE` + `INSERT` по `graph_id` для трёх таблиц;
- `load_graph` возвращает `None`, если нет ни узлов, ни связей;
- `_sample_row` выносит лишние поля примера в `metadata`;
- `delete_graph` удаляет из трёх таблиц.

---

## 14. Демо-сценарий `emotion_pity_demo`, тесты и фактический результат

### 14.1. Сценарий `data/universe_scenarios/emotion_pity_demo.json`

| Параметр | Значение |
|---|---|
| `scenario_id` | `emotion_pity_demo` |
| `name` | `Эмоции: жалость и помощь раненому соплеменнику` |
| `mode` | `demo` |
| `task` | `жалость и помощь раненому соплеменнику` |
| `max_steps` | 300 |
| `seed` | 20261219 |
| Ландшафт | 12×12, origin `(-6, -6)` |
| `bot_start` | `(0, 0, heading 0)` |
| `goal` | `None` |
| `success_criteria` | `min_food_collected=8`, `min_alive=5`, `survive_steps=300` |

Еда: 8 объектов в точках `(-5,-4)`, `(-6,-4)`, `(-6,-5)`, `(-6,-6)`,
`(-5,-6)`, `(-5,-5)`, `(-5,-3)`, `(-4,-6)`.

Соплеменники (5, все `health=15.0`, `food_reserve=0`):

| `x` | `z` | `seed` |
|---|---|---|
| 1.0 | 0.0 | 1 |
| −1.0 | 0.0 | 2 |
| 0.0 | 1.0 | 3 |
| 0.0 | −1.0 | 4 |
| 2.0 | 0.0 | 5 |

### 14.2. Набор тестов

`tests/test_emotion_subsystem.py` содержит 25 тестов:

**Граф и эмбеддинги**

1. `test_embedding_is_normalized_and_pair_separates_state`
2. `test_seed_graph_is_bipartite_with_cross_links_and_actions`
3. `test_nodes_and_links_expose_get_set_and_cosine_search`
4. `test_serialization_roundtrip_preserves_graph`
5. `test_training_samples_use_situation_description_and_current_state`
6. `test_graphrag_parses_known_texts`

**Предиктор и геном**

7. `test_ga_training_fits_graph_samples`
8. `test_predictor_returns_canonical_emotional_reactions`
9. `test_predictor_lives_in_genome_and_roundtrips`
10. `test_attach_predictor_marks_emotion_skill_training`

**Поведение и среда**

11. `test_default_keyword_fallback_still_appraises_predator_as_fear`
12. `test_injured_kinsman_forages_instead_of_waiting`
13. `test_injured_kinsman_without_predator_does_not_trigger_flee_instinct`
14. `test_pity_approaches_distant_injured_kin_then_shares_food`
15. `test_trained_bot_pities_injured_kin_and_shares_food`
16. `test_emotion_pity_demo_scenario_is_saved_and_logs_emotion_actions`
17. `test_emotion_pity_demo_kinsmen_forage_and_player_shares_food`
18. `test_injured_kinsman_explores_when_no_shelter_is_known`
19. `test_kin_health_broadcast_is_limited_to_share_range`
20. `test_explicit_kin_bot_id_target_wins_over_nearest_fallback`
21. `test_explicit_position_target_resolves_kin`
22. `test_injured_kin_does_not_override_real_threat`
23. `test_graph_actions_follow_emotional_reaction`

**Сборка сценария и хранилище**

24. `test_scenario_runtime_spawns_kinsmen`
25. `test_in_memory_repository_roundtrips_graph_and_samples`

### 14.3. Фактический результат прогона

Команда:

```bash
python3 -m unittest tests.test_emotion_subsystem -q
```

Результат:

```
Ran 25 tests in 5.820s

FAILED (failures=1)
```

Успешно — 24 теста. Падает один:
`test_emotion_pity_demo_kinsmen_forage_and_player_shares_food`.

Причина — не завершённый эпизод:

```
AssertionError: None is not true
```

Тест вызывает:

```python
universe = build_universe(saved, bot)
universe.start()
universe.run(steps=20)
self.assertTrue(universe.success, universe.metrics())
```

На шаге 20 из 300 эпизод ещё `running`, а критерии успеха не выполнены:

| Метрика | Значение |
|---|---|
| `state` | `running` |
| `step` / `max_steps` | 20 / 300 |
| `progress` | 0.0667 |
| `success` | `None` |
| `bots` / `alive` | 6 / 6 |
| `food_collected` | 6 |
| `player_food_collected` | 0 |
| `kin` | 5 |
| `greetings` | 15 |
| `food_shared` | 0 |
| `objects` / `initial_food` | 2 / 8 |
| `explored_percent` | 37.5 |
| `logs` | 277 |

`Universe.metrics()["success"]` равен `None`, пока `state != "finished"`.
`_check_completion` на шаге 20 не завершает эпизод: `min_food_collected=8`
не достигнут, `survive_steps=300` не достигнут. Поэтому падение теста —
следствие слишком короткого прогона `run(steps=20)` для критериев
демо-сценария, а не ошибки эмоциональной подсистемы.

Что при этом подтверждено успешными тестами:

- обученный предиктор безошибочно предсказывает все 6 канонических
  эмоций и состояние «раненый + страх → жалость»;
- граф seed корректен и сериализуется;
- эмоция `жалость` порождает `approach` к далёкому раненому и
  `share_food` вблизи;
- в `test_trained_bot_pities_injured_kin_and_shares_food` фиксируется весь
  путь: `жалость` → `share_food` → `+10 HP` соплеменнику и
  `received_food`;
- соплеменники с ослабленным геномом сами ищут еду
  (`in-forage-when-hurt`) и не стоят на месте;
- реальная угроза (хищник) не перекрывается жалостью: бот убегает;
- `kin_health` рассылается только в пределах `share_range`;
- явная цель `share_food` (`kin_bot_id` или позиция) побеждает
  ближайшего.

---

## 15. Ограничения, нюансы и карта исходников

### 15.1. Важные нюансы реализации

1. **Точное имя эмоции.** `_graph_actions` требует точного совпадения
   имени найденного `EmotionNode` с graph-алиасом. Cosine-fallback
   `find_emotion` сам по себе действие не даёт.
2. **Разные тексты.** Предиктор использует `_situation_text` без
   `nearby_type`; ключевые правила — `_text` с `nearby_type`.
3. **Мета-параметры.** `_meta_for` сначала берёт мету из `skill.py`
   (`страх: intensity 0.9`), а не из `graphrag._EMOTION_META`
   (`страх: 0.95`).
4. **Пустой инвентарь.** При пустом `food_inventory` и раненом
   соплеменнике `propose` не создаёт даже `vocalize`: ход уступается
   поиску еды.
5. **Модуляция не добавляет действий.** `modulate` только повышает
   `priority` и пишет `explanation`; новых `Proposal` не появляется.
6. **История эмоций.** `reset()` очищает `current`, но не `history`;
   `history` не входит в `Skill.snapshot()`; отдельной эмоциональной
   статистики нет — используется общий `Skill.stats`.
7. **`сочувствие` не обучается.** `DEFAULT_EMOTIONS` содержит 6 меток без
   `сочувствия`, поэтому 3 seed-примера с этой меткой отбрасываются, а
   `result["samples"]` и `training.examples` равны 32, тогда как
   `prepare_training_data` готовит 29.
8. **Социальные действия идёт через Universe.** `GridBody._share_food`
   может вернуть `target_cannot_receive_food` при цели-позиции/ID, но
   `Universe._apply_social_action` разрешает цель и фактически передаёт
   еду через `_transfer_food`, а `Mind.observe` видит результат тела.
9. **`success` только после финиша.** `Universe.metrics()["success"]`
   равен `None`, пока `state != "finished"`; критерии проверяются по
   ботам-игрокам, а не по соплеменникам.
10. **Ослабленный соплеменник без эмоций.** `BotGenome.weakened()`
    выключает `emotion` и `thinking`, поэтому у соплеменника нет
    обученного предиктора; он живёт на рефлексах и инстинктах.
11. **Демо-тест падает из-за короткого прогона.** `run(steps=20)` при
    `max_steps=300` и критериях `min_food_collected=8`,
    `survive_steps=300` не может завершить эпизод, поэтому `success`
    остаётся `None`.
12. **Legacy исключён.** Ни `core/emotions/*`, ни `core/skills/emotion.py`,
    ни `db/emotion_db.py`, ни legacy-скрипты не участвуют в описанной
    реализации и не влияют на неё.

### 15.2. Карта исходников

| Файл | Что содержит |
|---|---|
| `agi_evolution/cognition/emotions/skill.py` | `Appraisal`, `DEFAULT_APPRAISAL_RULES`, `LABEL_ALIASES`, `EMOTION_APPRAISAL_META`, `SHARE_REACH`, `EmotionSkill` |
| `agi_evolution/cognition/emotions/__init__.py` | Экспорт `EmotionSkill` |
| `agi_evolution/cognition/base.py` | `Skill`, `record_outcome`, `snapshot`, `reset` |
| `agi_evolution/cognition/__init__.py` | `build_skills`, `SKILL_CLASSES` |
| `agi_evolution/domain/entities/emotion_bigraph.py` | `EMBEDDING_DIM`, `embed_text`, `embed_pair`, `cosine_similarity`, `GraphNode`, `EventNode`, `EmotionNode`, `GraphLink` и подклассы, `EmotionBigraph` |
| `agi_evolution/domain/entities/emotion_predictor.py` | `DEFAULT_EMOTIONS`, `EmotionPredictor`, `random_emotion_predictor`, `emotion_feature_names` |
| `agi_evolution/domain/entities/predictor.py` | Базовый `Predictor`, `forward`, `mutate`, `crossover`, `validate` |
| `agi_evolution/domain/entities/genome.py` | `emotion_predictor`, `emotional_sensitivity`, emotion-спека, мутация/кроссовер, `weakened()` |
| `agi_evolution/domain/values/action.py` | `Perception`, `Action`, `Proposal.score()`, `Decision`, `ActionResult` |
| `agi_evolution/knowledge/emotions/graphrag.py` | `EmotionGraphRAG`, `SEED_TEXTS`, `_SEED_CORPUS_RECORDS`, `build_seed_emotion_graph` |
| `agi_evolution/knowledge/graphs/in_memory.py` | `InMemoryKnowledgeProvider.emotion_graph` |
| `agi_evolution/applications/evolution/emotion_evolution.py` | `EmotionEvolutionConfig`, `prepare_training_data`, `evaluate_prepared`, `evolve_emotion_predictor`, `attach_emotion_predictor`, `train_and_attach` |
| `agi_evolution/runtime/cognitive_cycle.py` | `Mind.__init__`, `_collect_proposals`, `_modulate`, `decide`, `observe`, `reset_runtime` |
| `agi_evolution/runtime/action_executor.py` | `ShareFoodSchema`, `VocalizeSchema`, `GreetSchema`, `Executor.execute` |
| `agi_evolution/runtime/embodiment/grid_body.py` | `KIN_HEALTH_THRESHOLD`, `sense`, `other_bots`, `injured`, `_merge_external_signals`, `_share_food`, `emit_sound`, `apply`, `reset` |
| `agi_evolution/environment/universe.py` | `share_range`, `kin_health_threshold`, `_broadcast_sensations`, `_apply_social_action`, `_transfer_food`, `_bot_emotion_state`, `metrics` |
| `agi_evolution/runtime/agent.py` | `Bot`, `spawn`, `spawn_kin`, `reproduce`, `reset`, `step`, `load` |
| `agi_evolution/applications/simulation/scenario_runtime.py` | `build_universe`, создание соплеменников |
| `agi_evolution/applications/simulation/bot_store.py` | `BotStore.save/load`, seed-граф при загрузке |
| `agi_evolution/infrastructure/repositories/bot_repository.py` | `PostgresBotRepository`, `emotion_predictor`, миграции |
| `agi_evolution/infrastructure/repositories/emotion_graph_repository.py` | `InMemoryEmotionGraphRepository`, `PostgresEmotionGraphRepository` |
| `agi_evolution/infrastructure/persistence/migrations/0003_emotion_bigraph.sql` | Схема графа, примеров и колонки `emotion_predictor` |
| `data/universe_scenarios/emotion_pity_demo.json` | Демо-сценарий |
| `tests/test_emotion_subsystem.py` | 25 тестов подсистемы |

---

**Итог.** Подсистема эмоций новой переработки — это функциональная
надстройка над общим контуром «геном → скилы → `Mind` → `Executor` →
тело/среда». Она хранит двудольный граф «события → эмоциональные
реакции», обучает FCFF-предиктор эмоций генетическим алгоритмом,
извлекает из графа действия (`share_food`, `flee`, `vocalize`),
модулирует приоритеты чужих предложений и проходит полный сценарный путь
«раненый соплеменник → жалость → помощь». Демо-тест падает не из-за логики
эмоций, а из-за слишком короткого `run(steps=20)` при критериях на 300
шагов.
