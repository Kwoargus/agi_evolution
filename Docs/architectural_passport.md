# Архитектурный проект СИИ: паспорт (этап 1 — аудит)

> Режим работы: статический анализ, режим чтения. Файлы не изменялись.
> При противоречии документ/комментарий vs. код — приоритет коду.
> Ограничение: фактическую работоспособность механизмов проверено статическим
> анализом цепочки вызовов. Запуск программ/выборки не выполнялся: нет
> источника `text_units.parquet`, отсутствие гарантий безопасности изменения
> постоянных данных, поэтому только статический анализ.

---

## 1. Состав модулей (фактически)

### 1.1 Движок эволюции (основа)
- `core/evolution.py::EvolutionEngine.run(save_to_db)` — генераторный цикл.
- `core/population.py::Population` — `evaluate_all`, `select_best`,
  `next_generation`, `select_best_with_diversity`.
- `core/genome.py::Genome` — `mutate`, `crossover`, `to_dict/from_dict`.
- `core/individual.py::Individual` — `update`, `evaluate`,
  `calculate_fitness`, `execute_action/execute_instinct`, память опыта.
- `core/world.py::World` — среда pygame: `get_state` (вектор 21), `run`,
  `trigger_explosion`, `get_object_at`, `world_to_screen`.

### 1.2 GAN-компонента (обучение рефлексам)
- `models/gan.py::GAN` — Generator/Discriminator/Encoder, `train`,
  `generate_batch`, `generate_rule`; паттерн-size=47.
- `models/instinct_gan.py::InstinctGAN` — GAN для инстинктов; size=256.
- `models/reflex_module.py::ReflexModule` — применение правил (`get_best_action`).
- `models/instinct_module.py::InstinctModule` — `get_best_action`, `execute_instinct`.

### 1.3 Инстинкт-эволюция
- `core/instinct_evolution.py` — `InstinctIndividual`, `InstinctPopulation`,
  `InstinctEvolutionEngine` (~1131 строк).

### 1.4 Эмоции
- `core/emotions/emotion_system.py::EmotionSystem` — runtime-классификатор,
  импортируется в `core/individual.py:14` (боевой путь).
- `core/emotions/emotion_base.py::EmotionalResponse` — **объявлен дважды**
  (строки 38–73 и 92–120 — дубликат).
- `core/emotions/emotion_engine.py::EmotionEngine` — hardcoded valence/arousals,
  `emotion_graph.py::EmotionGraph`, `intuition_engine.py`.

### 1.5 Сознание
- `core/consciousness/meta_model.py::MetaModel::MetaModel` — 739 строк:
  `world_model`, `social_model`, `self_model`, `PrincipleEvaluator`.
- `db/consciousness_db.py` — персистентность сознания.

### 1.6 Мышление
- `core/bot_with_thinking.py::ThinkingBot` — класс бота, **2 экземпляра**
  (см. 4.2): `bot_with_thinking.py:29` и
  `Utils/context_intellect_20260713.txt:2162`.
- `core/knowledge/` — `IndividualKnowledgeGraph/GlobalKnowledgeGraph`,
  `AnalogyBuilder`, `combination`, `hypothesis`.
- `core/thinking/research.py::ResearchEngine::research` —
  `extract_requirements`, `find_analogies`, `generate_hypothesis/validate_hypothesis`.
- `core/thinking/understanding.py::UnderstandingEngine::understand` —
  `extract_concepts`, `find_nodes_by_concepts`, `build_mental_model`
  (эмбеддинг `hash(prop)%100/100`), `_save_to_individual_graph`.
- `g/knowledge/generate_knowledge_graph.py::GraphGenerator.build_graph`.

### 1.7 База данных
- `db/connector.py` — `save_generation/save_genome/save_generated_pattern`,
  `load_all_hypotheses`, `create_database`.
- `db/emotion_db.py`, `db/knowledge_db.py::KnowledgeDB` — save/load графов,
  гипотез, mental_models; `load_individual_nodes`, `load_all_nodes`
  (метода `load_individual_graph` нет).
- `data_base/` — дамп/DDL (`knowledge_edges/knowledge_nodes` DDL).

### 1.8 Визуализация
- `core/visualization.py::TrainingVisualizer::TrainingVisualizer` —
  plot/animation dashboard.

---

## 2. Фактические потоки данных

### 2.1 Эволюционный контур (основной, рабочий)
`EvolutionEngine.run` (`core/evolution.py:337`):
    → `Population.evaluate_all` (`population.py:26`):
       — `world.reset()` (`population.py:30`);
       — `Individual.evaluate(world)` (`population.py:31`);
       — `Individual.get_experiences()` (`population.py:35`) → опыт.
    → опыт `(state_21, action, reward, next_state_21)` → `GAN.experience_buffer`.
    → `GAN.train` (`evolution.py:413`) →
    → `_generate_and_evaluate_patterns` (`evolution.py:260–281`) →
    → `_integrate_best_patterns` (`evolution.py:284–334`):
       — `PatternRepository.get_best_patterns(5)`,
       — `GAN.generate_rule` (`evolution.py:307`) → `save_generated_pattern`
         (`db/connector.py`),
       — добавление правил в `reflex_module` лучших особей
         (`population.py:22`, `models/reflex_module.py:52`, `individual.py`).

### 2.2 Сознание (встроен в контур)
`Individual.update`:
    → `set_goal_from_principle` (`individual.py:338`, `meta_model.py`);
    → `evaluate_actions/decide/reflect/set_goal` (`individual.py`).
    → `ConsciousnessDB::save` (`db/consciousness_db.py`,
       `individual.py:580`).

### 2.3 Мышление (отдельный, тестовый контур)
`scripts/test_thinking.py` → `ThinkingBot.__init__`
(`core/bot_with_thinking.py`) → ин инициализация `ThinkingBot(0,0)`:
    → `MetaModel::MetaModel` (создание графов);
    → `ResearchEngine::research` / `UnderstandingEngine::understand`
      (`core/thinking/research.py` / `understanding.py`);
    → `extract_requirements/find_analogies/generate_hypothesis`
      и `extract_concepts/find_nodes_by_concepts/build_mental_model`.
⚠️ **Не интегрирован в основной эволюционный цикл** (`run.py` не вызывает
`ThinkingBot`); только `scripts/test_thinking.py`.

---

## 3. Компоненты сознания (по вопросам)

Детально зафиксировано в `Docs/architectural_passport.md`. Кратко:
- **Рабочие механизмы**: `PrincipleEvaluator` (оценка/блокировка действий),
  `evaluate_actions/decide/reflect/set_goal` (`individual.py`),
  `MetaModel.__init__`, конструктор графов (`meta_model.py`),
  `ConsciousnessDB.save/load`.
- **Модели данных**: `world_model` (world-модель, причинные правила fire/food),
  `social_model`
  (social-model), `PrincipleEvaluator` (rule-based scoring).

---

## 4. Степень реализации и интеграции

| Подсистема | Интеграция | Замечания |
|---|---|---|
| Эволюция (GA+GAN) | ✅ Рабочий контур | Слабая валидация/персистентность |
| Инстинкт-эволюция | 🟡 Частично | `core/instinct_evolution.py:1131` строк, `InstinctEvolutionEngine` только в тесте |
| Эмоции | 🟡 Частично | Дублирование, hardcoded-параметры |
| Сознание (MetaModel) | ✅ Рабочий | Встроен в `Individual.update`, персистентность через БД |
| Мышление (ThinkingBot) | 🔶 Тестовый контур | Не в основном цикле |
| База данных | 🟡 Частично | Дублирование слоёв |
| Визуализация | ✅ Раочий | `TrainingVisualizer` |

---

## 5. Найденные несоответствия (для этапа 2)
- Две локализации `ThinkingBot` в коде и в документации.
- Два `BotStats` / `Emotion`-модуля (эмоциальные модели).
- `MetaModel` / `EmotionalResponse` / `MentalModel` (в `emotion_base.py`).
