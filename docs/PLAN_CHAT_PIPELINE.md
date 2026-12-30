# PLAN_CHAT_PIPELINE.md
## План: текстовый диалог с ботом через подсистемы эмоций, мышления и сознания

**Назначение.** Описать, какие модули добавить в кодовую базу, чтобы заработал
пайплайн:

```
текстовое сообщение пользователя
   → подсистема ЭМОЦИЙ    (оценка сообщения → эмоциональная реакция)
   → подсистема МЫШЛЕНИЯ  (понимание + знания → осмысленная реакция)
   → подсистема СОЗНАНИЯ  (метамодель + Принцип + план → осознанная реакция)
   → сформулированный текстовый ответ
```

**Принципы.** Диалог — это **новый канал ввода/вывода** для уже существующей
психики (`Bot` → `Mind` → skills), а не шестой уровень. Скилы не трогаем по сути:
уровень эмоций оценивает текст, мышление понимает и ищет знание, сознание
фильтрует/обрамляет и планирует. Новое — это (а) контракты языка, (б) оркестратор
диалога, (в) LLM-адаптер для формулировки, (г) приложение/канал.

**Статус:** P0–P5 — **выполнено** (2026-12-29). Пайплайн «текст → эмоции → мышление (+знания) → сознание (+опыт) → ответ»
работает, есть инфраструктурный LLM-клиент, LLM-композитор с офлайн-откатом и запускаемый CLI-чат. Тесты:
`tests/test_{dialogue_core,chat_pipeline,message_understanding,llm_client,llm_composer,chat_wiring}.py` (51/51).
Следующая фаза — P6 (интеграция в Universe/UI, персистентность, датасеты+HITL).

**Доп. к P2 (логический ответ по ГЗ):** `cognition/dialogue/knowledge_answer.py` — движок, который
по вопросу отбирает узлы-кандидаты, оценивает релевантность (символьные триграммы + эмбеддинги + гейт
совпадения значимого слова), выбирает лучший и собирает ответ из описания узла и его связей; ниже порога —
«в знаниях нет ответа». Чат использует это первым (источник по умолчанию `--knowledge articles`, есть `db`).

**Связанные документы:** `docs/REPORT_AGI_IMPLEMENTATION.md`,
`docs/THINKING_SUBSYSTEM.md`, `docs/EMOTION_SUBSYSTEM.md`,
`docs/CONSCIOUSNESS_SUBSYSTEM.md`, `docs/PLAN_CONSCIOUSNESS.md`,
`Docs/adr/0001-bot-mind-body-boundary.md`, `Docs/adr/0003-consciousness-architecture.md`,
`Docs/adr/0004-legacy-isolation.md`.

---

## 1. Что уже есть и переиспользуется

| Модуль | Роль в пайплайне |
|---|---|
| `cognition/emotions/skill.py` (`EmotionSkill`, `Appraisal`, `EMOTION_APPRAISAL_META`) | оценка события по тексту (`event_description`/context) → эмоция |
| `cognition/thinking/skill.py` (`ThinkingSkill`) | конвейер «понимание → знания → аналогия → гипотеза → действие» |
| `knowledge/understanding/engine.py` (`TaskUnderstandingEngine.understand`) | разбор текста на сущности/связи |
| `knowledge/graphs/in_memory.py` (`InMemoryKnowledgeProvider`) и `knowledge/graphrag.py` | источник знаний (`KnowledgeProvider`): retrieve/analogize/predict |
| `cognition/consciousness/dispatcher.py` (`ConsciousnessDispatcher`, `build_default_dispatcher`) | 6 блоков: релевантность → анализ → генерация → выбор → план → исполнение |
| `cognition/consciousness/metamodel/meta_model.py` (`MetaModel`: World/Social/Self, `reflect`) | осознанное обрамление, опыт |
| `cognition/consciousness/principle.py` (`RuleBasedPrinciple`) + `moral_control/filter.py` | моральное вето/авторизация ответа |
| `cognition/consciousness/fallbacks.py` (`TemplateGeneration` и др.) | детерминированные заглушки блоков |
| `applications/consciousness/build_principle_dataset.py::_chat` | готовый OpenAI-совместимый LLM-клиент (вынести в инфраструктуру) |
| `applications/consciousness/blocks_factory.py` | сборка диспетчера конкретными блоками |
| `environment/universe.py::notify_bot`, `runtime/agent.py::receive_sensation`, `runtime/embodiment/grid_body.py` (`event_description`, `heard`/`voices`, действие `vocalize`) | канал «вход текста» и «выход речи» в симуляции |
| Порты `domain/ports/{knowledge,consciousness,body,repository}.py` | образец контрактов; по аналогии добавим языковые порты |

---

## 2. Архитектурные ограничения (обязательны)

Правило слоёв (`tests/architecture/test_dependency_rules.py`):

```
domain        -> только stdlib
cognition     -> domain, perception        (чистый)
runtime       -> domain, perception, cognition, knowledge (чистый)
knowledge     -> domain                    (лёгкие __init__)
perception    -> domain
environment   -> domain, perception
learning/infrastructure -> domain          (тяжёлое: torch/requests/БД — локально)
applications  -> все слои
```

Следствия для диалога:
- **Контракты и оркестрация — чистые** (`domain`, `cognition`, `runtime`): только stdlib.
- **LLM/эмбеддинги/БД — только в `learning`/`infrastructure`/`applications`**, тяжёлые
  импорты ленивые (внутри функций/адаптеров), `__init__` лёгкие.
- Скилы психики не изменяются зависимостями; новое поведение приходит через
  `Perception` и через адаптеры портов.

---

## 3. Поток данных

```
ChatMessage(role=user, text)
      │  (runtime/conversation.py)
      ▼
build_message_perception(message, history)  →  Perception{
      event_description = text,                 context = {task: text, goal: …, dialogue: […]}
      health_ratio, position, … (если внутри Universe)
   }
      │  Bot.mind.decide(perception)
      ├─ ЭМОЦИИ: EmotionSkill.appraise → Appraisal(emotion, intensity, valence, arousal, cause)
      │          EmotionSkill.modulate → смещение приоритетов кандидатов
      ├─ МЫШЛЕНИЕ: ThinkingSkill → понимание (understanding) + знания (retrieve/analogize)
      │            → осмысленная реакция (ответ-черновик/гипотеза/уточняющий вопрос) + trace
      └─ СОЗНАНИЕ: ConsciousnessDispatcher (6 блоков) + MetaModel + Principle
                   → авторизация/вето, обрамление, план, запись опыта (reflect) + deliberation
      ▼
ReplyComposer.compose(Appraisal, ThinkingTrace, Deliberation, history)
      →  ReplyDraft(tone, content, framing)  →  текст ответа
      ▼
ChatMessage(role=bot, text)  → вывод в UI/лог; запись в историю
```

Ключевой трюк совместимости: все три уровня уже читают текст из `Perception`
(`event_description` для эмоций; `context.task` для мышления и диспетчера).
Поэтому **сообщение пользователя — это просто perception**, а не новый тип события.

---

## 4. Новые модули (по слоям, пофайлово)

### 4.1 `domain/` — контракты и значения (чистый, stdlib)

| Файл | Содержимое |
|---|---|
| `domain/values/message.py` | `ChatRole` (`user`/`bot`/`system`), `ChatMessage(role, text, ts, meta)`, `ReplyDraft(tone, body, framing, sources)`, `DialogueContext(turns, bot_id, session_id)` |
| `domain/ports/language.py` | `TextEncoder` (`encode(text) -> list[float]`), `TextGenerator` (`generate(prompt: str, context: dict) -> str`), опционально `TextRanker` |
| `domain/ports/dialogue.py` | `MessageChannel` (ingress `receive()->ChatMessage`, egress `send(ChatMessage)`), `ReplyComposer` (`compose(appraisal, thinking, deliberation, ctx)->ReplyDraft`) |

Контракты крошечные и «глупые»: `cognition`/`runtime` зависят от них, не от LLM.

### 4.2 `cognition/` — понимание сообщения и сборка реакции (чистый)

| Файл | Ответственность |
|---|---|
| `cognition/dialogue/perception.py` | `build_message_perception(message, history, *, position=None, health_ratio=1.0) -> Perception`: кладёт текст в `event_description` и `context.task`, добавляет историю в `context.dialogue`, при наличии — телесные сигналы |
| `cognition/dialogue/tone.py` | перевод `Appraisal` → эмоциональная окраска ответа (словарь тона, интенсивность → громкость/эмодзи-метки); чистая функция |
| `cognition/dialogue/reply.py` | `TemplateComposer(ReplyComposer)`: детерминированная сборка черновика ответа из трёх трасс (эмоция + осмысленный результат + обрамление Принципа). **Fallback без LLM** |
| `cognition/thinking/message_understanding.py` | обёртка над `TaskUnderstandingEngine.understand` для сообщения + формирование списка уточняющих вопросов, если понимание неполное (использует существующие `questions` движка) |

> Эмоции и сознание **не требуют новых скилов**: оценка идёт через
> `EmotionSkill.appraise` (текст уже поддержан), сознание — через существующий
> диспетчер и `MetaModel`. При необходимости — только обёртки-трассы.

### 4.3 `runtime/` — оркестратор диалога (чистый)

| Файл | Ответственность |
|---|---|
| `runtime/conversation.py` | `ConversationSession(bot, *, composer, knowledge=None, dispatcher=None, metamodel=None, history_limit=…)`: `reply(text) -> ChatMessage`. Делает: сборка `Perception` → `bot.mind.decide` → сбор трасс (`emotion.current`, `thinking.last_trace`, `mind.last_deliberation`) → `composer.compose` → ответ; ведёт историю; логирует все шаги |
| `runtime/conversation.py` | `ConversationLog`: структурированная трасса (шаг: эмоция/мышление/сознание) для логов и тестов |

Слой `runtime` уже зависит от `cognition`/`knowledge` — здесь и живёт «мозговой
цикл диалога».

### 4.4 `learning/` — тяжёлые адаптеры языка (ленивые импорты)

| Файл | Ответственность |
|---|---|
| `learning/language/embeddings.py` | `SentenceEmbedder(TextEncoder)` на `sentence-transformers` (ленивый импорт) |
| `learning/language/responder.py` | опциональный обучаемый `NeuralResponder(TextGenerator)` (позже; сейчас — заглушка) |
| `learning/language/datasets.py` | структуры обучающих примеров диалога (по образцу `learning/consciousness/datasets.py`) |

### 4.5 `infrastructure/` — внешние сервисы

| Файл | Ответственность |
|---|---|
| `infrastructure/language/llm_client.py` | `OpenAICompatibleLLM(TextGenerator)`: вынести `_chat` из `build_principle_dataset.py` в переиспользуемый клиент (`base_url`, `model`, `timeout`, retries; stdlib `urllib`, лениво) |
| `infrastructure/persistence/conversation_db.py` | (опц.) хранение истории/сессий в PostgreSQL по образцу `repositories/*` |

### 4.6 `applications/chat/` — приложение и проводка

| Файл | Ответственность |
|---|---|
| `applications/chat/__init__.py` | лёгкий экспорт |
| `applications/chat/wiring.py` | `build_chat_session(...)`: собрать `Bot` (геном с включёнными emotion/thinking/consciousness), `KnowledgeProvider` (из графа знаний), `OpenAICompatibleLLM`, `TemplateComposer`/`LLMComposer`, `ConversationSession` |
| `applications/chat/composer.py` | `LLMReplyComposer(ReplyComposer)`: промпт из трёх структурированных трасс (эмоция+валентность, осмысленный ответ/гипотеза, вердикт Принципа и план) → связный ответ. Генерация **заземляется** знаниями/гипотезами, не «из головы» |
| `applications/chat/chat_app.py` | CLI-цикл: прочитать сообщение (`input()`), показать трассу (эмоция/мышление/сознание) и ответ; `python3 -m agi_evolution.applications.chat.chat_app` |
| `applications/chat/build_chat_dataset.py` | (опц.) генерация датасета диалогов + HITL по образцу `applications/consciousness/build_principle_dataset.py` и `docs/CONSCIOUSNESS_HITL.md` |

### 4.7 Интеграция в Universe / pygame-UI (канал входа/выхода)

| Файл | Изменение |
|---|---|
| `runtime/embodiment/grid_body.py` | в `receive_sensation` поддержать канал `"message"` с `{"text": …}`: положить текст в `event_description` и `context.task` (минимальная правка), чтобы скилы увидели сообщение |
| `environment/universe.py` | использовать `notify_bot(bot, "message", {"text": …})` как штатный вход; логировать `sensation` |
| `applications/simulation/universe_app.py` | текстовое поле ввода сообщения и панель ответа бота (использует `ConversationSession` для выбранного бота) |
| `runtime/action_executor.py` | (опц.) действие `say`/`vocalize` с `params={"text": …}` для «речи» бота в мире |

---

## 5. Конфигурация

- **Геном** (`domain/entities/genome.py`): скилы emotion/thinking/consciousness уже
  есть; гиперпараметры диалога — `emotion.hyperparams.expression_threshold`,
  `thinking.activation_threshold`, `consciousness.min_confidence`/`max_risk`.
  Отдельный «уровень диалога» в геном **не вводим**.
- **Окружение:** `AGI_LLM_BASE_URL` (по умолчанию `http://localhost:11434/v1` для
  Ollama-совместимого или OpenAI), `AGI_LLM_MODEL`, `AGI_CHAT_STATE_TURNS`.
- **Принцип/безопасность:** моральное вето (`ConsciousnessSkill.filter/allows`,
  `RuleBasedPrinciple`) применяется к финальному ответу до отправки.

---

## 6. Тесты

| Уровень | Тест |
|---|---|
| unit (чистый) | `tests/unit/test_message_perception.py`: текст → `Perception` (ключи `event_description`/`context.task`) |
| unit (чистый) | `tests/unit/test_reply_composer.py`: `TemplateComposer` из фиктивных трасс (эмоция fear/joy/жалость → разная окраска) |
| unit (чистый) | `tests/unit/test_conversation_state.py`: история, лимит, роль |
| integration | `tests/integration/test_chat_pipeline.py`: `ConversationSession` end-to-end со **стабом** `TextGenerator` (детерминированный) — проверяет, что во всех трёх уровнях появились трассы и пришёл ответ |
| integration (опц.) | `test_llm_client.py` с замоканным HTTP (без реального LLM) |
| architecture | `tests/architecture/test_dependency_rules.py`: новые чистые модули не тянут LLM/сеть; LLM/эмбеддинги — только в `infrastructure`/`learning`/`applications` |

---

## 7. Фазы

| Фаза | Объём | Результат |
|---|---|---|
| ✅ **P0** | `domain/values/message.py`, `domain/ports/{language,dialogue}.py`, `cognition/dialogue/{perception,reply}.py`, `runtime/conversation.py`, `cognition/dialogue/tone.py` + тесты | Пайплайн «текст → эмоция → (заглушка) мышление → (заглушка) сознание → шаблонный ответ» работает офлайн, без LLM — **сделано** |
| ✅ **P1** | Эмоции: ревизия `appraise` под сообщение; `EmotionSkill.modulate` в трассе | В ответе видна эмоциональная реакция (ярлык/валентность/влияние) — **сделано** (`cognition/dialogue/emotion.py`, targets + modulation в трассе, фраза «Меня тянет…») |
| ✅ **P2** | Мышление: `cognition/thinking/message_understanding.py` + проводка `KnowledgeProvider` (граф знаний) | Осмысленная реакция: ответ/гипотеза/уточняющий вопрос из знаний — **сделано** (провайдер знаний в `ConversationSession`, композер использует `analogies`/`hypothesis`/`questions`/`clarified_task`; сообщение помечается `requires_planning`) |
| ✅ **P3** | Сознание: `build_default_dispatcher` + `MetaModel` + `RuleBasedPrinciple`, запись `reflect` | Осознанная реакция: авторизация/вето, обрамление, план; опыт в подмодели Себя — **сделано** (`ConversationSession(metamodel=…, deliberate=True)`, 6 блоков в трассе, обрамление «Осознанно выбираю…», `reflect` в метамодель) |
| ✅ **P4** | `infrastructure/language/llm_client.py` (вынос `_chat`), `applications/chat/composer.py` (`LLMReplyComposer`) | Связный ответ, заземлённый на трассы и знания — **сделано** (`OpenAICompatibleLLM` + `LLMReplyComposer` с промптом из трасс и откатом на `TemplateComposer`; `build_principle_dataset._chat` делегирует клиенту) |
| ✅ **P5** | `applications/chat/{wiring,chat_app}.py` | Запускаемый CLI-чат: `python3 -m agi_evolution.applications.chat.chat_app` — **сделано** (`build_chat_session`, CLI с `--knowledge/--llm/--once/--no-trace`, печать трассы эмоций/мышления/сознания) |
| **P6** | Интеграция в Universe/UI (`notify_bot("message")`, поле ввода в `universe_app`), `conversation_db.py`, `build_chat_dataset.py` + HITL | Общение с ботом прямо в симуляции; персистентность и датасеты |

Каждая фаза самодостаточна и не ломает существующее (скилы и архитектурные тесты
остаются зелёными).

---

## 8. Риски и открытые вопросы

| Риск | Ответ |
|---|---|
| LLM недоступен/медленный | Чистый `TemplateComposer` — рабочий fallback; LLM опционален (P4) |
| «Галлюцинации» ответа | Генерация заземляется на knowledge/hypotheses и проходит вето Принципа; источники попадают в `ReplyDraft.sources` |
| Размывание слоёв | LLM/эмбеддинги — только `infrastructure`/`learning`/`applications`; проверка архитектурным тестом |
| Состояние диалога | `ConversationSession` хранит историю; опц. персистентность (P6) |
| Сколько «шаблон vs LLM» | `ReplyComposer` — порт: можно подменять `TemplateComposer` ↔ `LLMReplyComposer` без правок оркестратора |
| Безопасность/этика | Вето сознания и `forbidden_action_kinds` применяются к ответу; HITL для датасетов |
| Встраивание в реальном времени (Universe) | Общение через `notify_bot("message")` и `say`-действие; сообщение как одна сенсация на шаг |

**Открытые вопросы для решения:**
1. Формат взаимодействия: отдельный CLI-чат (P5) или в первую очередь текстовое
   поле в pygame-UI (P6)?
2. Нужен ли обучаемый `NeuralResponder` (свой генератор) или достаточно LLM-адаптера?
3. Отдельная БД диалогов или общий `BotRepository`?

---

## 9. Мини-итог: что добавляем, одним списком

**Чистое ядро (обязательно для P0–P3):**
`domain/values/message.py`, `domain/ports/language.py`, `domain/ports/dialogue.py`,
`cognition/dialogue/perception.py`, `cognition/dialogue/tone.py`,
`cognition/dialogue/reply.py`, `cognition/thinking/message_understanding.py`,
`runtime/conversation.py`.

**Тяжёлое (P4–P6):**
`infrastructure/language/llm_client.py`, `applications/chat/composer.py`,
`applications/chat/wiring.py`, `applications/chat/chat_app.py`,
`learning/language/{embeddings,responder,datasets}.py`,
`infrastructure/persistence/conversation_db.py`,
`applications/chat/build_chat_dataset.py`.

**Минимальные правки существующего:**
`runtime/embodiment/grid_body.py` (канал `"message"`),
`applications/simulation/universe_app.py` (поле ввода/вывода).
