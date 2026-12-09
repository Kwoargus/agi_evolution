# Верификация ARCHITECTURE_AUDIT.md — фактический статус

> Режим: чистый статический анализ (grep + чтение файлов). Ничего не запускалось, файлы не изменялись.

---

## 1. Дубль `EmotionalResponse` в `core/emotions/emotion_base.py` — CRITICAL

✅ **ПОДТВЕРЖДЕНО.** Прочитаны строки 1–159 прямо:
- `emotion_base.py:38-73` — `@dataclass EmotionalResponse` с `id, emotion_type, intensity, valence, arousal, context, source, embedding, trigger_event_id, chain_id`, метод `__post_init__` (нулит embedding), `to_dict()`.
- `emotion_base.py:94-121` — `@dataclass EmotionalResponse` **заново**, поля: `emotion_type, intensity, valence, arousal, embedding, trigger_event_id, trigger Emotion_id, chain_id`. Полей `id, context, source` **нет**, методов `to_dict/__post_init__` нет.
- Python:last-definition wins → `EmotionalResponse` = класс из 94–121 (5 обязательных аргументов без defaults).
- `EmotionalEvent` (76–90): fields `id, description, timestamp, context, participants, embedding (128-dim)`. ✅ (`EmotionReaction` в аудитите неверно назван.)

⚠️ Уточнение к аудитите: у побеждающего класса `trigger_event_id` ЕСТЬ (default=None). Значит `e.trigger_event_id` допустим. Неверно: нет `id/context/source`, to_dict, __post_init__.

❌ **Новый баг: `EmotionType` lacks `NEUTRAL`** (`emotion_base.py`). Enum: JOY–ANTICIPATION (10–20), LOVE/OPTIMISM/AWE/CONTEMPT (22–27), RESENTMENT–EMPATHY (29–35). **Нет NEUTRAL.** В `emotion_system.py:169-171`:
```python
try: emotion_type = EmotionType[emotion_type_str.upper()]
except KeyError:
    emotion_type = EmotionType.NEUTRAL   # ← AttributeError: NEUTRAL не определён
```
`predict_emotion` (145–153) в failback возвращает `'neutral'` — `ElisionType['NEUTRAL']` → KeyError → AttributeError в `except`. **Это реальный crash в основном loop**, когда нет классификатора/эмбеддингов. Аудит не отмечал.

---

## 2. `db/emotion_db.py:410` + `load_full_graph` — CRASH при загрузке

✅ **ПОДТВЖДЕНО.** `emotion_base.py:391-424`, `EmotionalResponse(id=row['id'], ..., context=…, source=…)` (410-419). Класс из 94–121 не принимает `id/context/source` → **`TypeError: __init__() got an unexpected keyword argument 'id'`**. Guaranteed-crash при любом непустом SELECT. `:608` `load_full_graph()` → `self.load_emotions()` (424) → та же ветка.

⚠️ **Два `save_emotion` — НЕ last-win, а РАЗНЫЕ функции:**
- `emotion_db.py:20` — **свободная** `def save_emotion(self, emotion)` → `emotion.id/.context/.source` → AttributeError + (`self` не существует). Мёртвый: не вызывается.
- `emotion_db.py:130` — `EmotionDB.save_emotion`. НЕ обращается к `.id/.context/.source`. **Единственный реальный save**, работает с полями класса.
⚠️ Уточнение к аудиту: это 2 разные функции, last-win применимо к классу, не к функциям.

---

## 3. Опечатка `emotion_respons` — в другом файле

⚠️ **Аудит неверно локализовал.** Реальное место:
- `core/emotions/emotion_system.py:79`: `SELECT type, embedding FROM agi_evolution.emotion_respons …` — опечатка; корректно `emotion_responses` (confirm в full_dump.sql:157).
- `core/emotions/emotion_system.py:95`: `SELECT description, embedding FROM agi_evolution.trigger_event …` — **такой таблицы нет** (таблица `emotion_events`). SELECT в try/except → только лог, ДБ-эмбеддинги не грузятся.

`full_dump.sql` (157–181): `CREATE TABLE agi_evolution.emotion_responses` — таблицa корректная.

---

## 4. `bot_with_thinking.py:69` — `db.load_individual_graph`

✅ **ПОДТВЖДЕНО.** `core/bot_with_thinking.py:57` → `_load_individual_graph()` (60–76) → `db.load_individual_graph(self.bot_id)` (69). Метода `load_individual_graph` **не существует** в `db/knowledge_db.py` (grep). Замаскировано `try/except` → молчаливый провал загрузки. ✅

---

## 5. `population.generation` — живой

❌ **Аудит неверно назвал мёртвым.** `core/population.py:60–75` `next_generation`:
```python
best = self.select_best_with_diversity(elite_count * 2, diversity_weight=0.3)
best = best[:elite_count]
best = best[:elite_count]   # ← дубль (лишний срез, мёртвый код)
...
self.generation += 1          # (75) — LIVE
```
`__init__`(12): `self.generation = 0`. ⚠️ Новая находка: `population.py:60–61` — дважды `best = best[:elite_count]` (дублирующая строка; не баг, но мёртвый код).

---

## 6. `evolution.py:337` save_to_db + GAN/PatternEvaluator

✅ **Полностью подтверждено.**
- `core/evolution.py:337`: `run(self, save_to_db: bool = False)`. `:388`: `if save_to_db:`. Гены персистентны только с флагом.
- `:408-454`: `self.gan.train(...)` (413) → `_generate_and_evaluate_patterns()` → `_integrate_best_patterns()`.
- `_integrate_best_patterns` (274–334): `PatternEvaluator.evaluate_pattern(pattern)`; `best_patterns = self.pattern_repository.get_best_patterns(5)` (293); `rule = self.gan.generate_rule()` (307); индуктивное вложение в элиту (327–328): `if rule not in ind.reflex_module.rules: ind.reflex_module.rules.append(rule)`. ✅
- `Population.next_generation` (population.py:66–72): `parent1.genome.crossover(parent2.genome)` → `mutate`. ✅

⚠️ Новая находка: в loop GAN-паттерны в `lex_module.rules` **работают независимо** от `save_to_db`.

---

## 7. `instinct_evolution.py:539` + `986` — dubl

✅ **ПОДТВЖДЕНО.** `grep '^class '`: `539 class InstinctEvolutionEngine:` и `986` — **полный дубль**; `62 class InstinctEvaluator:` и `877` — **дубль**. Python: последние (986/877) затеняют ранние (539/62). `evolve()` (802–806) в main loop `run()`. `evolve_one_generation` (777–843) — GA.

⚠️ `_init` (96–104) создаёт `InstinctGAN(...)` и передаёт `gan_generator=self.instinct_gan.generator`.

---

## 8. `InstinctGAN.generation_count` + `save_models`/`load_models` + `generator_stateg_dict`

❌ **Аудит неверно, но НОВАЯ находка реального бага.** `models/instinct_gan.py`:
- `130 generation_count = 0` — инициализировано; `get_training_stats` не упадёт. (Опровергнуто.)
- `284 'generator_state_dict'` записан, `300` читает `'generator_state_dict'` → **ключи совпадают** (опечатки `generator_stateg_dict` нет). (Опровергнуто.)
- ❗ **Новый реальный баг**: `save_models` (284) записывает **ТОЛЬКО** `generator_state_dict`; `load_models` (300–303) читает `discriminator_state_dict` / `optimizer_g_state_dict` / `optimizer_d_state_dict` → **`KeyError`** при загрузке. Отдельный баг.

---

## 9. Пять уровней СИИ — фактический поток

### 9.1 `Individual.update(self, world)` (прочитано 320–581) ✅

- **Эмоции** (322–335): `if self.emotions_enabled:` → `process_sensory_input(sensory_data)`. ⚠️ **Дублирующий мёртвый код**: `update()` вызывает **2 раза за кадр** (323, 333; закомментированный 327). Аудит верно.
- **Сознание** (338–341): `set_goal_from_principle({health, food_reserve})`. ✅
- ** Эмпатия** (344–392): ручной inline-код, НЕ через подсистемы. ✅
- **Инстикты** (394–401): `_update_runaway`. ⚠️ `InstinctModule` инициализируется, `.get_best_action()` в `update` не вызывается (мертвый init).
- **Хищники** (403–527): inline ветки `Predator`.
- **Рефлексы** (529–573): `ReflexModule.get_best_action(perception, thresholds)` (540); **блокировка сознанием**: `decide()` (554): `if best is None or best.action != suggestion.action_id: return`; `reflect()` (560); `execute_action` (567–573).
- **Исследование** (575–576). **Период. сохранение** (579–580): `if self.meta_model.step%50==0: self.consciousness_db.save(...)`.

### 9.2 Решения в OUTER `EvolutionEngine.run` ✅
`core/evolution.py:413` `GAN.train` — основное обучение; `_integrate_best_patterns` → в `ind.reflex_module.rules`.

### 9.3 Изолированные/живые ✅
- `core/consciousness/meta_model.py:679` `MetaModel.__init__(bot_id='bot', max_experiences=1000)`: `world=WorldModel()` (125: `.objects/.laws`, 12–15), `social=SocialModel()` (259: `.agents`), `self_model=SelfModel(bot_id)` (361: `.self_esteem`, deque/experiences 377), `principle=PrincipleEvaluator()`. `get_allies`/`get_threats`/`load`/`save` — live. `set_goal_from_principle`(988–1017) **вызывается** в `update` (338). ✅
- `core/instinct_evolution.py:599` `InstinctIndividual.__init__`: `model: InstinctIndividualModel; experiences deque; actions list[float]`. ✅

---

## 10. `db/` consciousness_db vs knowledge_db — mental_models + дубль save

✅ **Частично подтверждено.** `db/knowledge_db.py`: `:653-655` `save_mental_model` `getattr(model,'embedding')`. `db/knowledge_db.py::save_mental_model` vs `db/consciousness_db.py::ConsciousnessDB.save/load` — **обе работают с одной таблицей `mental_models`** (full_dump.sql:3725), но разными `MentalModel` классами.

⚠️ **Двойное инициализация `MetaModel`**: `core/individual.py:982-1038`:
```
self.meta_model = MetaModel(bot_id=...)
self.consciousness_db = ConsciousnessDB()
self.meta_model = MetaModel(...)        ← повтор
self.consciousness_db = ConsciousnessDB()  ← повтор
```
`ConsciousnessDB.save(mm)` (1075): `properties = json.dumps(mm.to_dict())`. `load(mm_id)` (1187): `MetaModel.from_dict(properties)`. `__all__` (1208) `['save_emotion']` в `ConsciousnessDB.__init__`. Мёртвый/дубль. ✅
⚠️ Аудит описал только `ConsciousnessDB.save/load`; **двойной MetaModel init (83/85) — отдельный баг.**

---

## Сводная таблица

| # | Утверждение | Статус |
|---|-------------|--------|
| 1 | `EmotionalResponse` дубль (38–73 / 94–121), last-win | ✅ ПОДТВ ЖДЕНО |
| 1b | у 2-го нет `trigger_event_id` | ❌ НЕВЕРНО (есть) |
| 2 | `db/emotion_db.py:410` crash load | ✅ ПОДТВ ЖДЕНО |
| 2b | `db/emotion_db.py:130` save vs free `save_emotion` last-win | ⚠️ 2 разные функции |
| 2c | opечатка `emotion_respons` | ⚠️ Реально в `emotion_system.py:79` |
| 3 | `EmotionType` lacks `NEUTRAL` | ❌ (отн. неверно) |
| 4 | `emotion_system.py:95` `trigger_event` SELECT | ✅ |
| 5 | `bot_with_thinking.py:69` `db.load_individual_graph` | ✅ |
| 6 | `population.generation` live | ❌ Аудит неверен |
| 7 | `save_to_db=False` default | ✅ (run:337) |
| 8 | `instinct_evolution.py:539/986` dubl Engine | ✅ |
| 9 | `instinct_gan` gen_count init | ⚠️ (иниц.) |
| 10 | `generator_stateg_dict` | ❌ (key match) |
| 11 | 2 namespace MentalModel / consciousness_db.save mental_models | ✅ |
| 12 | `knowledge_db` vs `consciousness_db` одной таблице | ✅ |

## Критичные находки без учёта аудитом

1. **`EmotionType` lacks NEUTRAL** (`emotion_system.py:169-171`): `EMOTION_TYPE['NEUTRAL']` → `KeyError` → `AttributeError` в `_run` failback — real loop crash.
2. **`instinct_gan.py load_models read missing keys`**: `save_models` 284 write only `generator_state_dict`; `load_models` (300–303) read `discriminator_state_dict`/`optimizer_g_state_dict`/`optimizer_d_state_dict` → **`KeyError`**.
3. **`individual.py:323+333`**: `process_sensory_input` call twice per frame — dead duplicate.
4. **`individual.py:982-1038`**: `MetaModel`/`ConsciousnessDB` double-init (83/85 duplicates).

Список non-exhaustive (static).
