# Подсистема рефлексов: техническое описание реализации и функционала

**Область документа.** Описана только новая подсистема рефлексов в пакете
`agi_evolution` (стек `BotGenome` → `Skills` → `Mind` → `ActionExecutor` →
`GridBody`). Legacy-модули (`models/reflex_module.py`, `core/skills/reflex.py`,
`db/connector.py`, `core/individual.py`) в документ не входят и не
рассматриваются как часть актуальной реализации.

**Связанные документы:** `docs/AGI_CONCEPT.md`,
`docs/REPORT_AGI_IMPLEMENTATION.md`, `docs/SCENARIO7_SHELTER_NOTES.md`,
`Docs/adr/0001-bot-mind-body-boundary.md`.

---

## 1. Назначение и место в архитектуре

Рефлекс — первый (нижний) уровень пятиуровневой психики:
**рефлексы → инстинкты → эмоции → мышление → сознание**. Его задача —
минимально задержанная реакция на один отчётливый стимул по заранее заданной
таблице «стимул → действие», без анализа ситуации, планирования и обращения к
модели мира.

Подсистема рефлексов обеспечивает:

- пороговое распознавание сенсорных сигналов (числовых и строковых);
- выбор реакции из наследуемой таблицы правил `reflex_rules`;
- формирование стандартного контракта `Proposal` для общего арбитра `Mind`;
- минимальную задержку и низкий риск предложения (рефлекс должен успевать
  раньше более медленных уровней);
- обратную связь по реальным исходам действий (`ActionResult`);
- эволюцию правил (наследование, мутация, скрещивание) в составе `BotGenome`;
- диагностику: идентификатор правила и сигнал сохраняются в решении и журнале
  исходов.

**Границы ответственности.** `ReflexSkill` не исполняет действия, не двигает
тело, не знает о мире и не принимает окончательного решения. Он только читает
`Perception` и возвращает `Proposal` (или `None`). Исполнение принадлежит
`Executor` и `Body`, выбор победителя — `Mind`, хранение правил — `BotGenome`.

---

## 2. Архитектура и поток данных

```
World / Universe
      │
      ▼
GridBody.sense(world) ──► Perception (сигналы + context)
      │
      ▼
Mind.decide(perception)
      ├─ ReflexSkill.propose() ──► Proposal(level="reflex", rule_id=...)
      ├─ InstinctSkill / EmotionSkill / PredictorSkill / ...
      ├─ EmotionSkill.modulate()
      ├─ ThinkingSkill.propose()
      ├─ фильтры сознания, запреты, штрафы за неудачи
      └─ выбор лучшего Proposal ──► Decision
      │
      ▼
Executor.execute(decision, mind, body) ──► ActionResult(skill_id, rule_id)
      │
      ▼
Mind.observe(result) ──► OutcomeLog + ReflexSkill.record_outcome()
```

### 2.1. Компоненты

| Компонент | Файл / символ | Ответственность |
|---|---|---|
| Контракты значений | `agi_evolution/domain/values/action.py`: `Perception`, `Action`, `Proposal`, `Decision`, `ActionResult` | Единый язык обмена между уровнями психики и телом |
| Базовый скил | `agi_evolution/cognition/base.py`: `Skill` | Общий интерфейс `propose`, `modulate`, `record_outcome`, базовая статистика |
| Рефлекторный скил | `agi_evolution/cognition/reflexes/skill.py`: `ReflexSkill` | Разбор правил, пороговая оценка сигналов, генерация `Proposal`, статистика по правилам |
| Реестр скилов | `agi_evolution/cognition/__init__.py`: `build_skills`, `SKILL_CLASSES` | Сборка активных скилов строго из спецификаций генома |
| Геном | `agi_evolution/domain/entities/genome.py`: `BotGenome`, `_default_reflex_rules`, `DEFAULT_PARAMS` | Хранение правил и параметров, наследование, мутация, скрещивание, валидация |
| Восприятие | `agi_evolution/runtime/embodiment/grid_body.py`: `GridBody.sense`, `_merge_external_signals` | Формирование сенсорных сигналов и `context` из мира и внешних раздражителей |
| Психика и арбитр | `agi_evolution/runtime/cognitive_cycle.py`: `Mind` | Сбор предложений, модуляция, фильтрация, штрафы, выбор `Decision`, обратная связь |
| Исполнитель | `agi_evolution/runtime/action_executor.py`: `Executor`, `ActionRegistry`, схемы действий | Разворачивание абстрактного действия в команды тела, расчёт награды и результата |
| Агент | `agi_evolution/runtime/agent.py`: `Bot.step` | Цикл шага: восприятие → решение → исполнение → наблюдение |
| Персистентность | `agi_evolution/infrastructure/repositories/bot_repository.py` | Сохранение генома с `reflex_rules`, спецификаций и статистик скилов, исходов |
| Синхронизация правил движателя | `experiments/train_scenario7.py`: `merge_default_rules` | Приведение сохранённого генома к актуальным базовым правилам движателя |

Ядро (`domain`, `cognition`) не импортирует `runtime`, `infrastructure` и
`applications`; `ReflexSkill` зависит только от `domain.values.action`,
`cognition.base` и типов генома. Это позволяет запускать рефлексы headless и в
тестах без pygame/БД/нейросетей.

### 2.2. Жизненный цикл одного шага

1. `Bot.step(world)` вызывает `body.sense(world)` и получает `Perception`.
2. `Mind.decide(perception)` собирает предложения всех включённых скилов, кроме
   `thinking` и `consciousness`; среди них вызывается `ReflexSkill.propose`.
3. Предложения проходят модуляцию эмоций, добавление мышления/плана,
   фильтрацию сознанием, штрафы и сортировку по `Proposal.score()`.
4. Победитель оформляется в `Decision` с `source_level`, `skill_id`, `rule_id`.
5. `Executor.execute` разворачивает действие в команды `GridBody` и возвращает
   `ActionResult`, перенося в него `skill_id` и `rule_id`.
6. `Mind.observe` пишет исход в `OutcomeLog` и вызывает `record_outcome` у
   соответствующего скила.

---

## 3. Модель данных

### 3.1. Спецификация скила рефлексов

Скил существует только при наличии включённой спеки в `BotGenome.skills` с
`kind = "reflex"` (принцип «нет спеки — нет скила»). Базовая спека создаётся в
`_default_skills`:

```json
{
  "skill_id": "sk-reflex-<первые 8 символов genome_id>",
  "kind": "reflex",
  "version": 1,
  "enabled": true,
  "architecture": {"type": "rules"},
  "hyperparams": {"min_priority": 0.05},
  "weights_ref": null,
  "training": {"generation": 0, "fitness": null, "examples": 0},
  "parent_ids": [],
  "origin_bot_id": null
}
```

- `kind="reflex"` выбирает класс `ReflexSkill` через `SKILL_CLASSES`.
- `architecture.type="rules"` описывает тип реализации (пороговые правила).
- `hyperparams.min_priority` объявлен в спеке как минимальный приоритет, но в
  текущей версии `ReflexSkill.propose` его не читает: пороги и приоритеты
  задаются правилами и параметрами генома. Параметр сохранён как декларативный
  и участвует в наследовании/мутации гиперпараметров.
- Если в спеке присутствует список `rules`, `ReflexSkill` использует его;
  иначе берёт `genome.reflex_rules`.

### 3.2. Правило рефлекса (`reflex_rules[]`)

Каждое правило — словарь со следующими полями:

| Поле | Тип | Назначение | Значение по умолчанию / примечание |
|---|---|---|---|
| `id` | `str` | Стабильный идентификатор правила для наследования, статистики и трассировки | Если отсутствует, `_ensure_ids` генерирует `rf-<index>-<uuid8>` |
| `sense_type` | `str` | Канал восприятия (`smell`, `vision`, `hearing`, `sound`, `touch`) | Используется как резервное имя сигнала и для поиска порога |
| `signal_type` | `str` | Имя конкретного сигнала в `Perception` | Приоритетный вариант; допускается синоним `signal` |
| `signal` | `str` | Альтернативное имя сигнала | Используется, если нет `signal_type` |
| `signal_threshold` | `float` | Порог срабатывания числового сигнала | Если не задан, `_ensure_ids` копирует `threshold` или `0.5` |
| `threshold` | `float` | Альтернативное поле порога | Синхронизируется с `signal_threshold` при мутации/кроссовере |
| `expected` | `Any` | Ожидаемое значение для строкового сигнала | Если не задано, ожидается имя самого сигнала (`signal_type`) |
| `action` | `str` | Вид действия (`Action.kind`) | Обязательное поле; правило без действия не создаёт предложение |
| `priority` | `float` | Базовый приоритет правила | По умолчанию `1.0`; при выборе сортирует правила, при оценке умножается на `reflex_priorities[action]` |
| `params` | `dict` | Дополнительные параметры действия (`Action.params`) | По умолчанию `{}` |
| `target_key` | `str` | Ключ в `Perception.context`, откуда брать цель действия | Если задан, цель берётся только оттуда |

Пример правила:

```json
{
  "id": "rf-fire-avoid",
  "sense_type": "vision",
  "signal_type": "fire_danger",
  "signal_threshold": 0.4,
  "threshold": 0.4,
  "action": "retreat",
  "priority": 1.55,
  "params": {},
  "target_key": "nearest_fire_position"
}
```

Валидация генома (`BotGenome.validate`) для рефлексов проверяет:

- уникальность `id` правил;
- наличие непустого `action` у каждого правила;
- корректность общих параметров генома и сенсорных полей (`SENSE_LIMITS`).

Тип сигнала, диапазон порога и существование сигнала в `Perception` на этапе
валидации не проверяются: молчащее правило считается допустимым.

### 3.3. Параметры генома, влияющие на рефлексы

В `DEFAULT_PARAMS` определены:

```json
{
  "reflex_thresholds": {},
  "reflex_priorities": {"grab": 1.0, "move_on": 0.8, "avoid": 0.6}
}
```

и сенсорные поля, определяющие, какие сигналы вообще возникают:
`vision_range = 5.0`, `hearing_range = 3.0`, `touch_range = 1.0`,
`smell_range = 1.5`, `step_size = 1.0`, `run_step_size = 2.0`.

**Порядок выбора порога** для числового сигнала:

1. `reflex_thresholds[signal_type]` (переопределение для конкретного сигнала);
2. `reflex_thresholds[sense_type]` (переопределение для канала);
3. `rule.signal_threshold`, затем `rule.threshold`, затем `0.5`;
4. если значение не приводится к `float`, используется `0.5`.

**Порядок выбора приоритета**:

```
priority = rule.priority * reflex_priorities.get(action_kind, 1.0)
```

То есть параметр генома масштабирует приоритет конкретного вида действия, а не
заменяет приоритет правила.

### 3.4. Базовые (движательные) правила

`_default_reflex_rules()` задаёт 10 правил по умолчанию. Они копируются в новый
`BotGenome`, наследуются и могут синхронизироваться с текущей версией движателя
(см. раздел 9.4).

| ID | Канал / сигнал | Порог | Действие | Приоритет | Цель (`target_key`) | Назначение |
|---|---|---|---|---|---|---|
| `rf-food-smell` | `smell` / `food_smell` | 0.35 | `grab` | 1.0 | — (`food_position` / `nearby_position`) | Схватить еду в зоне обоняния (до 1.5 клетки при базовом `smell_range`) |
| `rf-prey-chase` | `vision` / `prey_vision` | 0.30 | `chase` | 1.30 | `prey_position` | Бежать за добычей на две клетки, пока она не станет соседней |
| `rf-prey-grab` | `touch` / `prey_adjacent` | 0.30 | `grab` | 1.45 | `prey_position` | Схватить добычу в ортогональной или диагональной соседней клетке |
| `rf-goal-approach` | `vision` / `goal_priority` | 0.30 | `approach` | 1.90 | `goal_position` | Идти к цели сценария, когда внешний контур выставил приоритет цели |
| `rf-loud-sound` | `hearing` / `loud_sound` | 0.35 | `flee` | 1.70 | — (`threat_position` → `source_position` → `sound_position` → ...) | Убежать в противоположную сторону от громкого звука |
| `rf-touch-hit` | `touch` / `touch_hit` | 0.30 | `retreat` | 1.60 | — (источник касания/угрозы) | Отойти на одну клетку от удара/укуса |
| `rf-touch-heat` | `touch` / `touch_heat` | 0.30 | `retreat` | 1.50 | — (источник жара/угрозы) | Отойти на одну клетку от перегрева/огня |
| `rf-fire-avoid` | `vision` / `fire_danger` | 0.40 | `retreat` | 1.55 | `nearest_fire_position` | Отойти на клетку из зоны ожога костра (радиус + половина клетки) |
| `rf-predator-vision` | `vision` / `predator_vision` | 0.30 | `flee` | 2.00 | — (`threat_position`) | Убежать на две клетки от видимого хищника |
| `rf-eat` | `touch` / `hunger` | 0.00 | `eat` | 1.35 | — | Съесть единицу собранной пищи при потере здоровья (10% `max_hp`) |

Особенности базовых правил:

- `rf-eat` срабатывает при `hunger > 0.0` (сравнение строгое), а сам сигнал
  `hunger` ненулевой только при `health < max_hp` и наличии еды в инвентаре или
  бесконечного запаса в укрытии.
- `rf-fire-avoid` использует `fire_danger`, который учитывает не только
  видимый костёр, но и запомненное картой положение огня.
- `rf-predator-vision` реагирует именно на `predator_vision` (видимый хищник),
  а не на обоняние/слух; запах и звук хищника поднимают общий `threat` и
  влияют на другие уровни, но не запускают это правило напрямую.
- `rf-goal-approach` ожидает `goal_priority`; само по себе видение цели
  (`goal_vision`) не запускает подход.

---

## 4. Алгоритм `ReflexSkill.propose`

Сигнатура:

```python
def propose(
    self,
    perception: Perception,
    mind: Any,
    existing: Optional[List[Proposal]] = None,
) -> Optional[Proposal]:
```

`ReflexSkill` не использует `mind` и `existing`: рефлекторный уровень не зависит
от контекста более высоких уровней и не подавляется уже собранными
предложениями на этапе генерации (конкуренция происходит позже в `Mind`).
Метод детерминирован и не имеет побочных эффектов, кроме чтения генома/спеки.

### 4.1. Псевдокод

```python
thresholds = genome.reflex_thresholds or {}
priorities = genome.reflex_priorities or {}
best = None

for rule in sorted(rules, key=rule.priority, reverse=True):
    if not rule.action:
        continue

    signal_type = rule.signal_type or rule.signal or rule.sense_type

    if signal_type in perception:
        value = perception[signal_type]
    elif rule.signal_type or rule.signal:
        value = 0.0          # явный сигнал отсутствует — не подменять каналом
    else:
        value = perception.get(rule.sense_type, 0.0)

    if isinstance(value, str):
        expected = rule.expected or signal_type
        if expected and value != expected:
            continue
        confidence = 1.0
    else:
        numeric = _numeric(value)   # bool -> 0/1; list/tuple -> max; иначе None
        if numeric is None:
            continue
        threshold = thresholds.get(
            signal_type,
            thresholds.get(
                sense_type,
                rule.get("signal_threshold", rule.get("threshold", 0.5)),
            ),
        )
        threshold = as_float_or(threshold, 0.5)
        if numeric <= threshold:
            continue
        span = max(1.0 - threshold, 1e-6)
        confidence = min(1.0, 0.5 + 0.5 * (numeric - threshold) / span)

    priority = rule.priority * priorities.get(action_kind, 1.0)
    target = resolve_target(rule, perception.context, action_kind)

    proposal = Proposal(
        skill_id=self.skill_id,
        level="reflex",
        action=Action(action_kind, target=target, params=rule.params),
        priority=priority,
        confidence=confidence,
        latency_ms=0.2,
        risk=0.05,
        rule_id=rule.id,
        explanation={"signal": signal_type, "value": value, "threshold": threshold},
    )
    if best is None or proposal.score() > best.score():
        best = proposal

return best
```

### 4.2. Пошаговое описание

1. **Источник правил.** Если `spec["rules"]` — список (в том числе пустой),
   используются только он; иначе `genome.reflex_rules`. Пустой список даёт
   `None` на любом восприятии.
2. **Сортировка.** Правила обходятся по убыванию базового `priority` (это влияет
   на порядок обхода и при равенстве оценок, но итоговый победитель всё равно
   выбирается по `Proposal.score()`).
3. **Выбор сигнала.** Имя сигнала — `signal_type`, затем `signal`, затем
   `sense_type`. Если в правиле явно указан `signal_type`/`signal`, но такого
   ключа в `Perception` нет, значение считается `0.0`: запрещено подменять
   конкретный сигнал общим каналом (иначе, например, `touch_hit` срабатывал бы
   на любое касание, включая соседнюю еду). Если конкретный сигнал не указан
   вовсе, читается `sense_type`.
4. **Строковые сигналы.** Если значение — строка, оно сравнивается с
   `expected` (или с именем сигнала). Совпадение даёт `confidence = 1.0`, любое
   несовпадение — правило пропускается.
5. **Числовые сигналы.** Значение приводится функцией `_numeric`:
   - `bool` → `1.0` / `0.0`;
   - `int`/`float` → `float`;
   - непустой список/кортеж → максимум числовых элементов (вложенный список
     обрабатывается рекурсивно);
   - иначе → сигнал игнорируется.
   Порог выбирается по цепочке из раздела 3.3. Сравнение строгое:
   `numeric <= threshold` → правило молчит.
6. **Уверенность.** Выше порога уверенность линейно растёт от `0.5` до `1.0`:

   ```
   span = max(1.0 - threshold, 1e-6)
   confidence = min(1.0, 0.5 + 0.5 * (numeric - threshold) / span)
   ```

   Пример: при пороге `0.35` и сигнале `0.8`
   `confidence = 0.5 + 0.5 * (0.8 - 0.35) / 0.65 ≈ 0.846`.
7. **Приоритет.** Базовый приоритет правила умножается на коэффициент
   `reflex_priorities[action_kind]` (по умолчанию `1.0`).
8. **Цель действия.** Если у правила задан `target_key`, цель берётся из
   `perception.context[target_key]` (если ключа нет — `target = None`, правило
   всё равно создаёт предложение). Иначе:
   - для действий отступления (`flee`, `run_away`, `avoid`, `retreat`,
     `move_backward`) цель ищется в порядке:
     `threat_position` → `source_position` → `sound_position` →
     `touch_position` → `nearby_position`;
   - для остальных действий: `food_position` → `nearby_position`.
9. **Константы предложения.** Задержка `latency_ms = 0.2` (самая низкая среди
   уровней), риск `risk = 0.05`, штраф `penalty = 0.0` (штраф за неудачи
   проставляет `Mind` позже). В `explanation` сохраняются имя сигнала, его
   значение и порог; для строкового сигнала порог записывается как `None`.
10. **Выбор лучшего.** Из всех сработавших правил возвращается предложение с
    максимальным `score()`; при равенстве остаётся ранее рассмотренное (с
    большим базовым приоритетом).

---

## 5. Восприятие и источники сигналов

### 5.1. Контракт `Perception`

`Perception` — наследник `dict` с вспомогательными свойствами:

- `perception.context` — словарь контекста (цели, позиции, задача, параметры
  тела); пустой словарь, если ключа нет или он не словарь;
- `perception.position` — `(x, z)` из ключа `position`;
- `perception.signal(key, default=0.0)` — безопасное числовое чтение (строки и
  `None` дают `default`).

Рефлексы читают сигналы обычными `in`/`get`/`[]`, поэтому любой источник,
формирующий такой словарь (реальный `GridBody`, тестовая заглушка, сценарный
рантайм), может управлять рефлексами.

### 5.2. Сигналы `GridBody.sense`

`GridBody.sense(world)` собирает объекты мира, сортирует их по дистанции,
применяет сенсорные радиусы и формирует плоский словарь сигналов и `context`.
Ключевые сигналы, используемые базовыми рефлексами:

| Сигнал | Как формируется в `GridBody.sense` / внешнем контуре |
|---|---|
| `vision`, `smell`, `sound`, `hearing`, `touch` | Обобщённые индикаторы наличия объектов в соответствующем поле; `sound = loudness`, `touch = 1.0`, если есть активный объект в соседней клетке |
| `food_smell` | `1.0`, если пахнущая еда находится не дальше `min(smell_range, step_size * 1.5)` |
| `food_detected`, `food_inventory` | Наличие еды в поле зрения и суммарный съедобный запас (`food_reserve`, `fruits`, `meat`) |
| `prey_vision` | `1.0`, если добыча (`kind == "prey"`) попала в поле зрения |
| `prey_adjacent` | `1.0`, если добыча видна или ощущается по запаху на расстоянии `<= step_size * 1.5` (включая диагональ) |
| `goal_vision`, `goal_adjacent`, `goal_reached` | Геометрия относительно `world.goal`; сам `goal_priority` не вычисляется — его выставляет сценарий/Universe или тест |
| `loud_sound` | Максимальная громкость услышанных объектов (`loudness`, по умолчанию `0.3` для слышимого объекта без громкости) |
| `predator_vision` | `1.0`, если хищник виден в поле зрения (или пришёл как внешний vision-пакет с `kind="predator"`) |
| `predator_smell`, `predator_sound` | Наличие хищника среди услышанных/ощущаемых объектов (влияют на `threat`, но не на `rf-predator-vision` напрямую) |
| `touch_heat` | Максимум `temperature / 800`, ограниченный `1.0`, по горящим объектам в соседней клетке |
| `fire_danger` | Оценка близости к зоне ожога: для каждого огня `margin = distance - (radius + 0.5)`; `margin <= 0` даёт `1.0`, иначе `max(0, 1 - margin / (step_size * 1.5))`; дополнительно максимум с `touch_heat` |
| `fire_nearby`, `fire_temperature` | Видимость костра/взрыва и его температура |
| `hunger` | `max(0, 1 - health_ratio)` только если здоровье ниже максимума и есть еда (`food_reserve`, `fruits`, `meat`) или бот находится в укрытии; иначе `0.0` |
| `health_ratio`, `in_shelter`, `threat`, `novelty` | Состояние тела и производные оценки угрозы/новизны |
| `touch_hit` | Не вычисляется органами чувств напрямую: приходит из внешнего ощущения/пакета сигналов (например, `receive_sensation` / Universe) и сливается в восприятие в `_merge_external_signals` |

### 5.3. Внешние сигналы и контекст

`GridBody.receive_sensation(channel, payload, ...)` сохраняет сигнал в
`external_signals`; при следующем `sense` метод `_merge_external_signals`
вливает его в `Perception`:

- скалярные каналы (`vision`, `smell`, `sound`, `touch`) усиливаются через
  `max(текущее, значение)`;
- если Signal-пакет содержит словарь `signals` или пару `signal`/`value`,
  числовые сигналы поднимаются в `Perception` через `max`;
- для пакетов с позицией заполняются `threat_position`, `sound_position`,
  `touch_position`, `source_position`;
- приоритет источника угрозы: хищник > огонь/взрыв > звук/касание;
- текстовые значения (например, `image`) не перезаписываются числовыми
  маркерами.

Основные ключи `Perception.context`, используемые рефлексами:

- `food_position`, `prey_position`, `goal_position`, `nearest_fire_position`;
- `threat_position`, `source_position`, `sound_position`, `touch_position`,
  `nearby_position`;
- `nearest_shelter_position`, `nearest_known_shelter`;
- `position`, `task`, `goal`, параметры тела (`health_ratio`, `hunger`,
  `in_shelter`, `step_size`, радиусы и т.д.).

---

## 6. Арбитраж в `Mind` и конкуренция уровней

### 6.1. Оценка предложения

`Proposal.score()` одинаков для всех уровней:

```
score = priority * confidence * (1 - risk)
        / max(latency_ms, 0.1)
        / (1 + penalty)
```

Для рефлекса при `latency_ms = 0.2` и `risk = 0.05`:

```
score = priority * confidence * 0.95 / 0.2 / (1 + penalty)
      = 4.75 * priority * confidence / (1 + penalty)
```

Это даёт рефлексам естественное преимущество по скорости: например, правило
`priority = 1.0` при `confidence = 1.0` даёт `score = 4.75`.

### 6.2. Конвейер `Mind.decide`

Порядок обработки в `Mind.decide(perception, bot)`:

1. `_collect_proposals`: обход всех включённых скилов, кроме `thinking` и
   `consciousness`; у каждого вызывается `propose`; исключения перехватываются
   и пишутся в `skill.last_error`. Один скил может вернуть одно предложение
   (у рефлекса — лучшее из сработавших правил).
2. `_modulate`: эмоциональные скилы (`kind="emotion"`) могут изменить
   приоритеты и `explanation` предложений (например, страх усиливает `flee`,
   `run_away`, `avoid`, `hide`).
3. `_think`: `ThinkingSkill` добавляет своё предложение только если нижние
   уровни не дали достаточно сильного результата (`best_existing <
   activation_threshold`, по умолчанию `0.55`, или `requires_planning`).
4. Если включён диспетчер сознания (`MindConfig.dispatcher_enabled`), строится
   предложение активного плана (`consciousness:plan`).
5. Если `perception["in_shelter"] > 0`, из списка удаляются все действия
   отступления (`flee`, `run_away`, `avoid`, `retreat`, `move_backward`), если
   после этого остаётся хотя бы одно предложение. В укрытии бегство не имеет
   смысла, поскольку хищник и огонь не причиняют вреда.
6. `ConsciousnessSkill.filter` (если скил сознания есть) отбрасывает
   предложения с `confidence < min_confidence` (0.05) или `risk > max_risk`
   (0.95), дедуплицирует по паре `(action.kind, str(action.target))`, оставляя
   лучшее по score, и ограничивает список `max_proposals` (32 у сознания).
7. Список обрезается до `MindConfig.max_proposals` (64).
8. Каждому предложению назначается `penalty` от недавних неудач правила (см.
   раздел 6.4).
9. Применяются выключатели опасных действий: `MindConfig.forbidden_action_kinds`
   и переменная окружения `AGI_FORBIDDEN_ACTIONS` (через запятую).
10. Правила, «исчерпавшие» себя (`_exhausted`), временно отстраняются, если
    после этого остаётся хотя бы одно предложение.
11. Список сортируется по `score()` по убыванию; сохраняется в
    `mind.last_proposals`.
12. Если список пуст, возвращается `Decision(Action("wait"),
    reason="no_proposal")`.
13. **Фильтр безопасности.** Если `perception.threat > 0`, из списка выбираются
    только «спасательные» предложения: действия отступления с
    `priority >= MindConfig.safety_priority` (0.85) либо `hide` с таким же
    приоритетом. Если такие есть, кандидаты ограничиваются ими; иначе
    остаётся весь список.
14. Проверка `ConsciousnessSkill.allows`: моральный фильтр и проверка
    выполнимости (например, `eat`/`share_food` требуют еды, кроме случая
    укрытия для `eat`).
15. Если после проверки кандидатов нет и `thinking_on_veto=True`, вызывается
    `_think(..., force=True)`; при разрешении сознанием его предложение
    становится единственным авторизованным.
16. Если авторизованных нет — возвращается `wait` с
    `reason="vetoed_or_no_authorized_proposal"` и `vetoed=True` при наличии
    отфильтрованных предложений.
17. Иначе выбирается первое по score предложение; создаётся `Decision` с
    `source_level`, `skill_id`, `rule_id`, `score`, `alternatives`.
18. `ConsciousnessSkill.authorize` может наложить вето на итоговое решение:
    тогда `decision.vetoed = True`, действие заменяется на `wait`.

### 6.3. Примеры конкуренции

Ориентировочные оценки при `confidence = 1.0`, `penalty = 0`, без эмоций:

| Предложение | priority | latency_ms | risk | score |
|---|---:|---:|---:|---:|
| Рефлекс `rf-predator-vision` (`flee`) | 2.00 | 0.2 | 0.05 | 9.50 |
| Рефлекс `rf-fire-avoid` (`retreat`) | 1.55 | 0.2 | 0.05 | 7.36 |
| Рефлекс `rf-prey-grab` (`grab`) | 1.45 | 0.2 | 0.05 | 6.89 |
| Рефлекс `rf-eat` (`eat`) | 1.35 | 0.2 | 0.05 | 6.41 |
| Рефлекс `rf-goal-approach` (`approach`) | 1.90 | 0.2 | 0.05 | 9.03 |
| Инстинкт `in-shelter-from-predator` (`hide`) | 4.60 | 0.25 | 0.10 | 16.56 |
| Инстинкт `in-explore` (`explore`) | 0.60 | 0.60 | 0.10 | 0.90 |

Отсюда видно:

- экстренный инстинкт «спрятаться» может перебить рефлекс бегства за счёт
  высокого приоритета и собственной малой задержки (`0.25` в паттерне);
- обычные инстинкты медленнее рефлексов (стандартная задержка `0.6`), поэтому
  рефлексы выигрывают при сопоставимых приоритетах;
- при `threat > 0` срабатывает фильтр безопасности: если есть рефлекс бегства
  с приоритетом выше `0.85`, он имеет преимущество над несвязанными
  действиями (поиск, еда, подход), даже если те получили более высокий score
  от эмоциональной модуляции;
- если лучший нижний уровень даёт `score` выше порога мышления `0.55`,
  мышление не активируется и не добавляет конкурирующее предложение;
- при равном действии и цели сознание дедуплицирует предложения, оставляя
  лучшее по score.

### 6.4. Штрафы за неудачи и «исчерпание» правила

`Mind.observe` после исполнения ведёт `recent_failures` по ключам:
`rule_id`, `skill_id`, `action.kind` (если они есть). Учитываются только
исходы, где `result.reason != "bot_dead"` и `result.action.kind != "wait"`.

- **Неудача** (`success = False`) увеличивает счётчик каждого ключа; запись
  хранит `count` и `step`. Если прошлая неудача старше окна
  `failure_window = 12` шагов, счёт обнуляется. Словарь чистится при размере
  больше 64.
- **Успех** удаляет все связанные ключи.
- **Штраф** к score:

  ```
  penalty = min(4.0, Σ по ключам [ failure_penalty * count * 0.75^(age - 1) ])
  ```

  где `failure_penalty = 1.5`, `age = step_count - step`; вклад учитывается
  только при `age <= failure_window`. Штраф попадает в знаменатель
  `1 + penalty` формулы `Proposal.score()`.
- **Исчерпание**: если по `rule_id` или `skill_id` счётчик за окно достиг
  `failure_limit = 3`, предложение этого правила временно отстраняется
  (`_exhausted`). Исключение — действия отступления (`_FLEE_KINDS`): рефлекс
  бегства не отключается, чтобы бот не пошёл в сторону хищника, если его
  побег несколько раз упирался в препятствие.

Так рефлекс, который физически не может исполниться (например, «прятаться» в
недоступное укрытие или движение в заблокированную сторону), перестаёт
бесконечно перебивать остальные предложения. Это не заменяет обучение, а
является быстрой краткосрочной адаптацией арбитража.

---

## 7. Исполнение действий рефлексов

`Executor.execute(decision, mind, body)` находит схему в `ActionRegistry` по
`action.kind`, разворачивает её в `EffectorCommand`, применяет команды через
`body.apply`, суммирует эффекты и возвращает `ActionResult`, обязательно
копируя `skill_id` и `rule_id` из `Decision`. Для базовых рефлекторных действий
используются следующие схемы:

| Действие | Схема | Команда телу | Цель / особенности | Награда схемой (успех / провал) |
|---|---|---|---|---|
| `grab` | `GrabSchema` | `manipulator.grab` с `value=target` | Точка еды/добычи; при успехе объект удаляется, в инвентарь добавляется еда | `+1.0` / `-0.05` |
| `eat` | `EatSchema` | `metabolism.eat` с `amount` (по умолчанию `1`) | Съедает единицу из `fruits`/`meat`, лечит 10% `max_hp`; ошибки `no_food_inventory`, `not_hungry` | `+0.4` / `-0.03` |
| `chase` | `ChaseSchema` | `locomotion.move_toward` с `cells = _run_cells(body)` | Бег к цели на `run_step_size / step_size` клеток (по умолчанию 2) | базовая: `+0.05` / `-0.02` |
| `flee` | `FleeSchema` | `locomotion.move_away` от `target` на `cells = _run_cells(body)` | Бегство на две клетки от позиции угрозы; успех засчитывается, если успешна хотя бы одна из команд | `+0.3` / `-0.05` |
| `retreat` | `RetreatSchema` | `locomotion.move_away` от `target` на `1` клетку | Отход на одну клетку от удара/жара/огня | `+0.25` / `-0.03` |
| `approach` | `ApproachSchema` | `locomotion.move_toward` на `1` клетку (или на бег, если `params.moving_target=true`) | Идёт к еде, цели, укрытию | `+0.2` / `-0.02` |
| `move_backward` | `MoveBackwardSchema` | `locomotion.move_backward` на 1 клетку | Может встречаться в мутировавших/сценарных правилах | `+0.05` / `-0.05` |
| `avoid` | `AvoidSchema` | `locomotion.move_away` на 1 клетку или `turn_right` без цели | Отход в сторону | базовая: `+0.05` / `-0.02` |

Итоговая награда `ActionResult.reward` равна награде схемы плюс сумма
`effects["reward"]` от тела. `success` для `move_on`/`flee` равен `True`, если
хотя бы одна команда успешна; для остальных — только если успешны все команды.
Если схема не найдена, результат содержит
`reason="unknown_action:<kind>"` и награду `-0.1` (это же уходит в статистику
скила и штрафы `Mind`).

---

## 8. Обратная связь и статистика

### 8.1. Уровни статистики

1. **Общая статистика скила** (`Skill.stats`):
   `total`, `success`, `reward`, `latency_ms`. Пополняется в
   `Skill.record_outcome(result)` для каждого результата, пришедшего с этим
   `skill_id`.
2. **Статистика по правилам** (`ReflexSkill.rule_stats`):
   `{rule_id: {"total": float, "success": float}}`. Пополняется в
   `ReflexSkill.record_outcome` по ключу `result.rule_id or "unknown"`.
3. **Журнал исходов** (`Mind.outcomes`, `OutcomeLog`): полный `ActionResult`
   с действием, успехом, наградой, причиной, задержкой, `skill_id`, `rule_id`,
   эффектами и командами.
4. **Память `Mind`**: последние записи `{step, action, success, reward,
   effects}` в `deque` ограниченного размера (`memory_size = 5000`).

`Mind.observe` вызывает `record_outcome` у скила, если
`result.skill_id is None` или совпадает с `skill.skill_id`, либо если у скила
`observes_all = True`. У `ReflexSkill` `observes_all` не установлен (ложно),
поэтому рефлекторный скил получает исходы только своих правил.

### 8.2. Что даёт обратная связь

- Обновляются `skill.stats` (успешность видна в `Mind.summary` и сохраняется
  в `bot_skills.stats`).
- `ReflexSkill.rule_stats` позволяет анализировать эффективность конкретных
  правил в рантайме.
- `Mind` использует `rule_id` и `skill_id` для штрафов и «исчерпания» правил
  (раздел 6.4).
- `ActionResult` и `bot_outcomes` сохраняют происхождение действия
  (`skill_id`, `rule_id`), что обеспечивает аудит решений и трассировку
  «рефлекс → действие → последствие».

### 8.3. Особенности текущей реализации

- `Skill.snapshot()` сохраняет только `stats`, `hyperparams` и метаданные скила;
  `rule_stats` в снапшот не входит и после загрузки бота из репозитория не
  восстанавливается (восстанавливаются общие `stats`).
- `Skill.reset()` по умолчанию ничего не делает; `ReflexSkill` не переопределяет
  `reset`, поэтому его статистики (`stats`, `rule_stats`) переживают
  `Mind.reset_runtime()` (включая `full=True`, который очищает только память
  и журнал исходов `Mind`).
- Сам `ReflexSkill` не использует `rule_stats` для изменения приоритетов
  правил: в текущей версии это диагностика. Адаптация происходит на уровне
  `Mind` (штрафы/исчерпание) и через эволюцию генома.

---

## 9. Эволюция, наследование и синхронизация правил

### 9.1. Создание и нормализация

`BotGenome.__init__` копирует переданные `reflex_rules`; если они не заданы —
берёт `_default_reflex_rules()`. Затем `_ensure_ids()`:

- генерирует отсутствующие `id` (`rf-<index>-<uuid8>`);
- проставляет `priority = 1.0`, `params = {}`;
- проставляет `signal_threshold` из `threshold` или `0.5`, если поля нет.

`to_dict`/`from_dict` копируют правила целиком; `content_hash` включает
`reflex_rules`, поэтому любое изменение правил меняет хеш генома.

### 9.2. Мутация (`BotGenome.mutate`)

При вероятности `rate` (аргумент `mutation_rate`, по умолчанию `0.1`):

- **Параметры-словари** (`reflex_thresholds`, `reflex_priorities`): каждый
  числовой элемент с вероятностью `rate` мутирует — целые на `±1` (не ниже 0),
  вещественные умножаются на случайное число из `[0.8, 1.2]` (не ниже 0).
- **Каждое рефлекторное правило**:
  - с вероятностью `rate` порог меняется на случайное из `[-0.1, +0.1]` и
    ограничивается `[0.0, 1.0]`, записывается и в `signal_threshold`, и в
    `threshold`; приоритет умножается на случайное из `[0.8, 1.2]` с минимумом
    `0.05`;
  - с вероятностью `rate / 6` действие заменяется на случайное из
    `ACTION_KINDS`;
- **Удаление правила** с вероятностью `rate / 4`, если список не пуст.
- **Добавление нового правила** с вероятностью `rate / 4`: случайный канал
  (`smell`, `vision`, `hearing`, `sound`, `touch`), случайный `signal_type` из
  фиксированного набора, порог из `[0.1, 0.9]`, действие из набора
  (`grab`, `eat`, `avoid`, `retreat`, `move_on`, `investigate`, `run_away`,
  `flee`, `run_forward`, `chase`, `approach`, `hide`), приоритет из
  `[0.2, 1.5]`, пустые `params`.
- Общие ограничения: сенсорные поля остаются в `SENSE_LIMITS`
  (`vision_range ∈ [5, 10]`, `hearing_range ∈ [3, 5]`), `run_step_size` всегда
  `2.0`.

Таким образом, эволюционно меняются пороги и приоритеты правил, реже — вид
действия, состав таблицы и множители `reflex_priorities`/`reflex_thresholds`.
`signal_type`, `target_key` и `params` существующих правил при мутации не
переписываются; новые правила добавляются отдельно со случайным `signal_type`.

### 9.3. Кроссовер (`BotGenome.crossover`)

- Правила объединяются **по `id`** (`_crossover_rules`):
  - если правило есть у обоих родителей: порог выбирается 50/50 у одного из
    родителей, приоритет усредняется (`_mix_number`);
  - если правило есть только у одного родителя: копируется целиком;
  - итог — объединение множеств по `id` с сохранением уникальности.
- Параметры `reflex_thresholds` и `reflex_priorities` смешиваются как
  словари (`_merge_numeric_dict`: числовые значения усредняются, остальные
  выбираются случайно).
- Спецификации скилов скрещиваются отдельно (`_crossover_skills`): для
  `kind="reflex"` потомок получает новый `skill_id`, версию на 1 больше
  максимума родительских, `parent_ids`, увеличенную `training.generation`,
  смешанные `hyperparams`; `origin_bot_id` наследуется от одного из родителей.
- `lineage.generation` увеличивается на 1, в `parents` записываются оба
  `genome_id`.

### 9.4. Синхронизация правил движателя (`merge_default_rules`)

Определения базовых правил считаются частью движателя, а не обучения: в
`experiments/train_scenario7.py` функция `merge_default_rules(genome)`:

- для `reflex_rules` и `instinct_patterns` проходит по текущим эталонным
  спискам (`_default_reflex_rules`, `_default_instinct_patterns`);
- если правила с таким `id` нет — добавляет его копию и возвращает `id` в
  списке `added`;
- если есть, но отличается от эталона (с учётом служебных полей
  `priority`, `params`, `signal_threshold`) — заменяет содержимое на эталон и
  возвращает `id` в `updated`;
- правила с незнакомыми `id` (например, выученные/добавленные ботом) не
  трогает;
- `predictor` (веса инстинкт-предиктора) не изменяет;
- возвращает кортеж `(added_ids, updated_ids)` и правит геном на месте;
- повторный вызов на актуальном геноме возвращает `([], [])`.

Это нужно для старых сохранённых ботов: они получают новые условия
(`rf-fire-avoid`, обновлённые приоритеты и т.п.), не теряя собственных правил
и обученных весов.

---

## 10. Персистентность

### 10.1. In-memory репозиторий

`InMemoryBotRepository` хранит геномы как `genome.to_dict()` (включая
`reflex_rules` и `skills`) и отдельно снимки скилов (`skill.snapshot()`),
дополняя их `stats`. При `Bot.load`:

- геном восстанавливается через `BotGenome.from_dict(data["genome"])`;
-Mind строится заново из спеков генома (`build_skills`), после чего в
  `skill.stats` подгружается сохранённая статистика по `skill_id`.

### 10.2. PostgreSQL-репозиторий

Схема `0002_bot_tables.sql` предусматривает:

- `bot_genomes.reflex_rules jsonb NOT NULL DEFAULT '[]'::jsonb` — таблица
  правил рефлексов в составе генома;
- `bot_genomes.params jsonb` — включая `reflex_thresholds` и
  `reflex_priorities`;
- `bot_skills.hyperparams jsonb`, `bot_skills.stats jsonb` — спецификация и
  статистика скила рефлексов;
- `bot_outcomes.skill_id`, `bot_outcomes.rule_id` — происхождение
  исполненного действия.

При сохранении бота `save_genome` записывает `genome.to_dict()` (включая
`reflex_rules`), `save_bot` — спецификации и статистики скилов; при загрузке
`load_bot` возвращает геном и скилы, а `Bot.load` восстанавливает
`genome`/`stats`. `content_hash` генома (и, следовательно,
`reflex_rules`) участвует в идентификации версии генома.

---

## 11. Конфигурация и настройки

| Где | Параметр | По умолчанию | Влияние на рефлексы |
|---|---|---|---|
| `BotGenome.params` | `reflex_thresholds` | `{}` | Переопределение порогов по `signal_type` или `sense_type` |
| `BotGenome.params` | `reflex_priorities` | `{"grab": 1.0, "move_on": 0.8, "avoid": 0.6}` | Множитель приоритета предложения по виду действия (по умолчанию `1.0`) |
| `BotGenome.params` | `vision_range`, `hearing_range`, `touch_range`, `smell_range`, `step_size`, `run_step_size` | `5.0`, `3.0`, `1.0`, `1.5`, `1.0`, `2.0` | Определяют, какие сигналы и цели формирует `GridBody`, и дальность перемещения при исполнении |
| `BotGenome.reflex_rules` | — | 10 базовых правил | Таблица «стимул → реакция» |
| `BotGenome.skills[*]` (`kind="reflex"`) | `enabled` | `true` | Выключение скила убирает все рефлексы у бота |
| `BotGenome.skills[*].hyperparams` | `min_priority` | `0.05` | Декларативно; в текущем `propose` не используется |
| `MindConfig` | `max_proposals` | `64` | Общий предел предложений перед сортировкой |
| `MindConfig` | `safety_priority` | `0.85` | Минимальный приоритет «спасательного» предложения при `threat > 0` |
| `MindConfig` | `failure_penalty` | `1.5` | Сила штрафа за неудачу правила |
| `MindConfig` | `failure_window` | `12` | Окно (в шагах) учёта неудач |
| `MindConfig` | `failure_limit` | `3` | Число неудач за окно для временного отстранения правила |
| `MindConfig` | `thinking_on_veto` | `true` | Разрешает форсированный вызов мышления при вето |
| `MindConfig` | `forbidden_action_kinds` | `()` | Запрещённые виды действий (например, `attack`) |
| переменная окружения | `AGI_FORBIDDEN_ACTIONS` | пусто | Дополняет `forbidden_action_kinds` списком через запятую |
| `ConsciousnessSkill.hyperparams` | `min_confidence`, `max_risk`, `max_proposals` | `0.05`, `0.95`, `32` | Фильтрация и дедупликация предложений, включая рефлексы |
| `EmotionSkill` | текущая эмоция / правила | — | Множитель приоритета `1 + intensity` для действий, связанных с эмоцией |

---

## 12. Диагностика и наблюдаемость

Доступные точки наблюдения:

- `mind.last_decision.to_dict()` — выбранное действие, `source_level`,
  `skill_id`, `rule_id`, `reason`, `score`, `vetoed`, список альтернатив;
- `mind.last_proposals` — все предложения шага после фильтрации/сортировки;
- `proposal.explanation` — `signal`, `value`, `threshold` (у рефлекса); после
  эмоциональной модуляции добавляются `emotion`, `emotion_factor`;
- `proposal.rule_id` — `id` сработавшего правила (для рефлекса всегда
  заполняется);
- `skill.stats` и `skill.rule_stats` — общая и поправильная статистика;
- `skill.last_error` — последняя ошибка `propose`/`record_outcome`;
- `mind.summary()` — `step_count`, сводка по скилам (`kind`, `enabled`,
  `success_rate`, `stats`, `last_error`), `last_decision`, статистика
  `outcomes`, метрики осознанности;
- `mind.outcomes` / `bot_outcomes` — история действий с `skill_id`, `rule_id`,
  `success`, `reward`, `latency_ms`, `effects`;
- `Bot.step` сохраняет `last_perception`, `last_decision`, `last_result`;
- сценарные приложения (`applications/simulation/*`) пишут в журнал решений
  `rule_id` и `score` предложений, что позволяет видеть вклад рефлексов в
  выбранное действие.

Пример фрагмента `Decision.to_dict()` для рефлекторного решения:

```json
{
  "action": {"kind": "retreat", "target": [0.0, 3.0], "params": {}},
  "source_level": "reflex",
  "skill_id": "sk-reflex-1a2b3c4d",
  "rule_id": "rf-fire-avoid",
  "reason": "best_authorized_score",
  "score": 7.3625,
  "vetoed": false,
  "alternatives": []
}
```

---

## 13. Тесты и проверка работоспособности

Подсистема покрыта контрактными и сценарными тестами:

| Тест | Что проверяет |
|---|---|
| `tests/test_bot_stack.py` | Наличие рефлекторного скила и базовых правил, валидность генома, roundtrip/hash, мутацию и кроссовер правил; `propose` по `food_smell`; отсутствие срабатывания на пустом восприятии; интеграцию с `Mind` и запись исхода после исполнения; `flee`/`retreat` от звука, удара и жара; отсутствие ложного `touch_hit` на соседнюю еду; `prey_adjacent` (включая диагональ); подход к цели только по `goal_priority`; рефлекс еды при низком здоровье и его молчание при полном; арбитраж и фильтры `Mind` |
| `tests/test_genome_rule_sync.py` | Добавление/обновление правил движателя через `merge_default_rules`, идемпотентность синхронизации, сохранность выученных правил и предиктора, изменение поведения после синхронизации (пожарный рефлекс, конкуренция с инстинктом укрытия и приоритетом погони) |
| `tests/test_fire_shelter_behaviour.py` | Рефлекс ухода от огня, взаимодействие с инстинктом укрытия и приоритет `hide` над `flee` |
| `tests/test_station_rescue.py`, `tests/test_anomaly_scout.py`, `tests/test_predator_deception.py` | Поведение рефлексов в демо-сценариях: уклонение от искр/обломков, уход от радиации, замирание на звук, бегство при визуальном контакте |
| `tests/test_emotion_subsystem.py` | Сохранность включённого рефлекторного скила у ослабленного соплеменника и у остальных ботов |
| `tests/test_genome_improvement.py`, `tests/test_gan_integration.py` | Совместимость параметров генома `reflex_priorities` и старых форматов генома |

Запуск:

```bash
python3 -m unittest tests.test_bot_stack tests.test_genome_rule_sync -v
```

---

## 14. Ограничения и особенности текущей реализации

1. **Один сигнал на правило.** Рефлекс реагирует на один сигнал; логические
   комбинации и временная интеграция — задача инстинктов (`InstinctSkill`).
2. **Строгое превышение порога.** Числовой сигнал срабатывает только при
   `value > threshold`; равенство порогу считается молчанием.
3. **Минимальная уверенность 0.5.** Для числовых сигналов уверенность не ниже
   `0.5`, для строковых — `1.0`; для числовых порогов вне `[0, 1]` формула не
   нормализуется принудительно (валидация это не запрещает).
4. **Отсутствие явного сигнала не подменяется каналом.** Если правило просит
   `signal_type`, которого нет в `Perception`, значение равно `0.0`; это
   защищает от ложных срабатываний на общие каналы (`touch`, `vision`).
5. **`target_key` не блокирует срабатывание.** В отличие от инстинктов,
   `ReflexSkill` при отсутствии цели по `target_key` всё равно создаёт
   предложение с `target=None`; его исполнение и успех зависят от схемы
   действия и тела.
6. **Статистика по правилам не персистентна.** `rule_stats` не входит в
   `Skill.snapshot()` и не восстанавливается после загрузки; персистентны
   общие `stats` скила и журнал исходов с `rule_id`.
7. **Нет адаптации по `rule_stats` в самом скиле.** Правило не меняет
   приоритет/порог по своей успешности в рантайме; долгосрочная адаптация —
   мутация/кроссовер/синхронизация генома, краткосрочная — штрафы `Mind`.
8. **`min_priority` из спеки зарезервирован.** В текущей версии
   `ReflexSkill.propose` не отфильтровывает правила по этому гиперпараметру;
   фактический приоритет определяется правилом и `reflex_priorities`.
9. **Источник правил — геном.** В новой архитектуре рефлексы не читают таблицы
   БД на лету: правила попадают в `BotGenome` при создании/загрузке/эволюции,
   а базовые определения могут быть актуализированы `merge_default_rules`.
10. **Константы предложения зафиксированы.** `latency_ms = 0.2`,
    `risk = 0.05` и `level = "reflex"` задаются в `ReflexSkill.propose`; правило
    может настроить только приоритет, порог, действие, цель и параметры
    действия.

---

## 15. Карта исходников

| Файл | Ключевые сущности |
|---|---|
| `agi_evolution/cognition/reflexes/skill.py` | `ReflexSkill` (`propose`, `record_outcome`, `_rules`, `_numeric`) |
| `agi_evolution/cognition/reflexes/__init__.py` | Экспорт `ReflexSkill` |
| `agi_evolution/cognition/base.py` | `Skill` (`record_outcome`, `success_rate`, `snapshot`, `reset`) |
| `agi_evolution/cognition/__init__.py` | `SKILL_CLASSES`, `build_skills` |
| `agi_evolution/domain/entities/genome.py` | `BotGenome`, `_default_reflex_rules`, `DEFAULT_PARAMS`, `ACTION_KINDS`, `SENSE_LIMITS` |
| `agi_evolution/domain/values/action.py` | `Perception`, `Action`, `Proposal`, `Decision`, `ActionResult` |
| `agi_evolution/runtime/embodiment/grid_body.py` | `GridBody.sense`, `_merge_external_signals`, формирование сенсорных сигналов и `context` |
| `agi_evolution/runtime/cognitive_cycle.py` | `Mind.decide`, `Mind.observe`, `Mind._failure_penalty`, `Mind._exhausted` |
| `agi_evolution/runtime/action_executor.py` | `Executor`, `ActionRegistry`, схемы `Grab`, `Eat`, `Chase`, `Flee`, `Retreat`, `Approach`, `Hide`, ... |
| `agi_evolution/runtime/agent.py` | `Bot.step`, `Bot.reset`, `Bot.load` |
| `agi_evolution/infrastructure/repositories/bot_repository.py` | Сохранение/загрузка `reflex_rules`, скилов и исходов (in-memory и PostgreSQL) |
| `agi_evolution/infrastructure/persistence/migrations/0002_bot_tables.sql` | Таблицы `bot_genomes`, `bot_skills`, `bot_outcomes` |
| `experiments/train_scenario7.py` | `merge_default_rules` — синхронизация базовых правил движателя |
| `tests/test_bot_stack.py`, `tests/test_genome_rule_sync.py`, `tests/test_fire_shelter_behaviour.py` | Контрактные тесты рефлексов, арбитража и синхронизации правил |
