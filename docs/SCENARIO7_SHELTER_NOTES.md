# SCENARIO7_SHELTER_NOTES.md
## Заметки по сценарию «Тест7 укрытие» и поведению бота

**Назначение документа:** зафиксировать, какие правила поведения были добавлены в
движок для сценария `c2b7bf7804bc` («Тест7 укрытие»), какими проверками они
подтверждены, и какое ограничение осталось нерешённым. Это описание текущего
состояния кода, а не концепция: концепция — в `docs/AGI_CONCEPT.md`.

**Сценарий:** карта 20×20, три укрытия 3×3 в углу (x 7..9, z −8..−10), две костры
(`(1,−3)` и `(−7,0)`, радиус 1.5), два хищника, четыре еды, одна добыча, цель
`(5,6)`, вода `(0..4,−1..2)`. Задачи: четыре еды, добыча, цель, исследование,
выживание.

---

## 1. Что от бота требуется в этом сценарии

1. Не вставать в зону горения костра и не умирать от огня.
2. При появлении хищника в поле зрения — убегать; если рядом укрытие —
   забегать в укрытие.
3. Находясь в укрытии, восстанавливать здоровье, несмотря на то что еда в
   укрытии не кончается.

Все три требования проверяются тестами `tests/test_fire_shelter_behaviour.py`
и прогонами сохранённого бота.

---

## 2. Правила, добавленные в движок

### 2.1 Огонь как невидимая стена
`agi_evolution/runtime/embodiment/grid_body.py`

- `_known_fires` и `_known_shelters` читают **текущие** объекты мира
  (`world.objects`) в пределах `vision_range` **или** память карты
  (`cognition/memory/map_memory.py`): пожар опасен и тогда, когда бот его
  уже не видит.
- `_safety(world, x, z)` возвращает 10.0 внутри разрешённого укрытия или когда
  известных костров нет; иначе `clamp(до безопасной границы, −1, 10)`.
  `FIRE_CAUTION_MARGIN = 2.0`, зона горения = `радиус + 0.5`.
- `_move_cells` блокирует опасные клетки как стену: результат
  `reason: blocked_by_fire`, затем `_turn_to_open_side`. Сам бот огонь не тушит
  и не получает урона от решения — настоящий урон наносит `Universe`.
- Рефлекс движателя `rf-fire-avoid` (сигнал `fire_danger`, порог 0.4,
  действие `retreat`, приоритет 1.55) и комплекс `in-fire-avoid`.

### 2.2 Укрытие как ответ на хищника
- Действие `hide` (`kind: hide`, алиасы `take_shelter`, `shelter`,
  `hide_in_shelter`, награда 0.3) — схема `HideSchema` в
  `domain/values/action.py`, исполнитель `GridBody._hide` (шаг `run_cells`),
  операция `hide` в `runtime/action_executor.py`, вид действия в
  `domain/entities/genome.ACTION_KINDS`.
- Комплекс движателя `in-shelter-from-predator` (приоритет 4.6, цель
  `nearest_shelter_position`) — самый сильный комплекс сценария.
- `Mind` не даёт спрятанному боту тратить шаги на бегство:
  `Mind._FLEE_KINDS = ("flee", "run_away", "avoid", "retreat", "move_backward")`
  отбрасывает предложения бегства, пока `in_shelter > 0`.
- `_shelter_hold(world)` — исполненное решение «остаться дома», а не неудача:
  пока видимый хищник в `_predator_reach(False)`, каждый выход из укрытия был
  бы шагом к нему (`reason: safe_in_shelter`).
- `_shelter_locked(world)` не выпускает бота из укрытия, пока хищник рядом;
  `Universe._update_predator` в ответ водит хищника блужданием (`_wander`),
  пока все боты в укрытии.

### 2.3 Восстановление здоровья в укрытии
- `GridBody.eat` внутри укрытия лечит до полного здоровья
  (`reason: shelter_healed`) — тест
  `test_shelter_heals_without_inventory` держит это поведение.
- `Universe._update_shelter_recovery()` после `_update_interactions()`
  добавляет `shelter_heal_rate = 0.10` от `max_hp` за каждый шаг в укрытии.
- `_damage_bot` полностью снимает урон от `cause in ("predator", "fire")`,
  пока бот в укрытии; `_update_predator` выбирает цель среди **не** спрятавшихся
  ботов (`_nearest_bot(obj, exclude_sheltered=True)`).
- Счётчики опыта: `fire_damage_taken`, `sheltered_steps`, `healed_in_shelter`.

### 2.4 Геометрия бегства
- `_door_reach() = step_size * 2.0` — клетка под следующим ударом хищника;
  `_danger_range() = max(step_size * 2.5, vision_range * 0.8)` — дистанция
  бегства и «держать укрытие»; `_predator_blocks` не пускает в клетку удара.
- `_known_predators` учитывает **только видимых** сейчас хищников (память
  карты для хищников не используется).
- Известное укрытие становится целью побега, только если оно ближе, чем
  `_danger_range() * 2.0`: прятаться через всю карту под ударами нельзя.
- Ходы, которые сближают с угрозами, понижаются в последний резерв
  (`closing`), кроме ходов прямо в укрытие; при клещах дистанция считается до
  **ближайшего** из всех видимых хищников (`other_threats`).
- Тупик не считается безопасностью: если лучший ход упирается в стену и не
  ведёт в укрытие, а ближайший хищник уже в `_danger_range() * 1.5`,
  выбирается ход `closing`, дающий пространство (`room`).
- `_walks_into_the_blow` запрещает рывок к цели, если последняя клетка рывка
  лежит под ударом; в `_move_toward` рывок укорачивается, а не отменяется,
  чтобы осторожность не стала параличом.

### 2.5 Память карты не хранит съеденное
`MapMemory._CONSUMABLE_KINDS = ("food", "prey")`: `update_from_world` забывает
клетки, где объект уже не наблюдается (`_forget_taken`), а `GridBody._grab`
после удаления объекта вызывает `MapMemory.consume(x, z, kind)`; иначе бот
«помнил» еду, которой нет, и возвращался к пустой клетке.

### 2.6 Синхронизация сохранённого генома с правилами движателя
`experiments/train_scenario7.py: merge_default_rules(genome)`

- Обучение правит **только веса предиктора**; условия рефлексов и комплексов
  принадлежат движателю (`ENGINE_RULE_KEYS`), поэтому сохранённый бот получает
  недостающие правила (`rf-fire-avoid`, `in-shelter-from-predator`) и
  актуальные условия уже имеющихся (`rf-prey-chase` 0.98 → 1.3).
- Функция правит геном **на месте** и возвращает `(added, updated)`; результат
  присваивать нельзя.
- Служебные поля генома (`priority`, `params`, `signal_threshold`, `tolerance`,
  `min_score`, которые дописывает `BotGenome._ensure_ids`) сравниваются как
  часть базового правила (`ENGINE_BOOKKEEPING`, `with_bookkeeping`), иначе
  каждый запуск рапортовал бы об «обновлении» четырёх комплексов и настоящая
  правка утонула бы в шуме.
- Проверено тестами `tests/test_genome_rule_sync.py` (12 тестов): синхронизация
  называет только те правила, которые правда изменила, повторная синхронизация
  молчит, выученные самим ботом правила и выученные веса предиктора не трогает,
  обновлённая охота остаётся слабее рефлекса страха.

---

## 3. Измеренные результаты

Прогоны сохранённого бота, 500 шагов, предиктор `[24, 8, 6, 10]`.

| проверка | было (геном как сохранён) | стало (те же веса, свежие правила) |
|---|---|---|
| контрольные зёрна 3, 7, 13, 17, 23, 29, 31, 37, 41, 43 | средних **216.68**, мин 124.25, максимум 285.50 | средних **255.00**, мин 152.30, максимум 287.25 |
| задач закрыто | 6–9 из 9 | 8–9 из 9 |
| еда/добыча | местами 2–3 еды, 0 добычи | 4 еды и 1 добыча на всех зёрнах |
| укрытий использовано | 10/10 | 10/10 |
| шагов в зоне горения, урон огнём | 0, 0.0 | 0, 0.0 |
| смертей | 0 | 0 |

Тесты: `python3 -m unittest tests.test_bot_stack tests.test_shims
tests.test_universe tests.test_universe_app
tests.architecture.test_dependency_rules tests.test_fire_shelter_behaviour
tests.test_genome_rule_sync` → **251 тестов, OK**.

Устойчивая метрика бегства (24 зёрна, считается только `reason ==
no_free_direction` в `GridBody._move_away`): 1368 бегств, 22 «замороженных»
шага, 1 зерно с `predator_adjacent`, 0 смертей, 22 из 24 закрывают все задачи.

---

## 4. Что осталось нерешённым

### 4.1 Клещи на зерне 17
Хищники заходят с двух сторон у воды: клетки `(3,−2)` — карман, открытый только
на восток и юг; вокруг вода `(3,−1)`, `(3,0)`, `(2,−2)`, зона горения костра
`x 0..2, z −4..−2`, укрытие `(7,−8)` вне досягаемости. Любой законный ход сближает
хотя бы с одним видимым хищником, поэтому на 165-м шагу предиктор (при сигнале
угрозы 0.0) выбирает `explore` и уводит бота на две клетки на север, в этот
коридор; дальше `escape_predator` защёлкивается навсегда, и задача
`escape_predator` не закрывается (8 задач из 9).

Это **не** ошибка геометрии бегства: бегство уже выбирает ход, отдаляющий от
ближайшего из хищников. Нужен более ранний уровень — не ходить в коридор у воды,
пока хищник виден на краю обзора. Это отдельная задача, и дальше править
геометрию бегства бессмысленно.

### 4.2 Генетическое обучение не заменит синхронизацию правил
Раунд обучения 4: лучший фитнес GA 3214.80, но на контрольных зёрнах 232.96
против 255.00 у того же предиктора со свежими правилами. Скрипт отвечает штатным
предохранителем (`exit 2`: «обученный предиктор на проверке хуже прежнего … бот
не переписан»), файл бота остаётся прежним. Это признак переобучения на
обучающих зёрнах, а не поломка: выход `2` — не аварийное завершение.

---

## 5. Как воспроизвести

```bash
# интерактивный мир, сценарий B «Тест7 укрытие», сохранённый бот
python3 run_universe.py

# только синхронизация правил движателя в сохранённом боте, веса прежние
python3 experiments/train_scenario7.py --sync-only

# полное дообучение предиктора (осторожно: см. 4.2)
python3 experiments/train_scenario7.py --population 20 --generations 18

# проверки поведения и синхронизации правил
python3 -m unittest tests.test_fire_shelter_behaviour tests.test_genome_rule_sync
```

---

## 6. Summary (English)

For scenario `c2b7bf7804bc` ("Test7 shelter") the engine gained: fire treated as
an invisible wall with memory of known fires, a `hide` action plus the
`in-shelter-from-predator` instinct, shelter healing (`eat` heals to full, plus a
`shelter_heal_rate` step heal and full immunity to predator and fire damage while
sheltered), flee geometry that never walks into a predator's next blow, map memory
that forgets eaten food, and `merge_default_rules` — an in-place, idempotent
sync that gives a stored bot the engine's current reflex and instinct conditions
while leaving its learned predictor weights alone.

Measured on held-out seeds 3..43 with the unchanged predictor `[24, 8, 6, 10]`:
mean score 216.68 → 255.00, every seed collects all four food items plus the prey,
0 burn cells, 0 fire damage, 0 deaths, shelters used 10/10. 251 tests pass.

Residual limit: on seed 17 two predators pinch the bot against the water near
`(3,-2)`; the loss happens earlier than the flee decision — the predictor explores
into that corridor while a predator is at the edge of vision. Fixing it needs an
earlier behavioural layer, not more flee tuning. Genetic training alone does not
help: round 4 overfit (GA fitness 3214.80, held-out 232.96 < 255.00) and the
trainer's own guard refused to overwrite the bot with exit code 2.
