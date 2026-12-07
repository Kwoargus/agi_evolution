"""
[ru] Мета-Модель Сознания.

Сознание в рамках конструктивистского подхода — это «мета-модель мира,
социума и себя», которая:
  1. Интегрирует сигналы от рефлексов, инстинктов, эмоций и мышления.
  2. Строит и постоянно обновляет три подмодели:
       - WorldModel  — модель внешнего мира (объекты, законы, причинность);
       - SocialModel — модель социума (агенты, роли, нормы, «свои/чужие»);
       - SelfModel   — модель себя (цели, история, эмоциональные паттерны).
  3. Формирует целеполагание на основе Принципа (выживание и развитие жизни).
  4. Оценивает возможные действия через PrincipleEvaluator и блокирует
     те, что противоречат Принципу.
  5. Ведёт «дневник опыта» в формате:
       {событие, оценка рисков, действие, последствия, оценка правильности}.

[en] Meta-Model of Consciousness.

Consciousness, within the constructionist approach, is a "meta-model of the
world, society and self" which:
  1. Integrates signals from reflexes, instincts, emotions and thinking.
  2. Builds and continuously updates three sub-models:
       - WorldModel  — model of the external world (objects, laws, causality);
       - SocialModel — model of society (agents, roles, norms, in/out-group);
       - SelfModel   — model of self (goals, history, emotional patterns).
  3. Forms goal-setting based on the Principle (survival and development of life).
  4. Evaluates possible actions via PrincipleEvaluator and blocks those
     that contradict the Principle.
  5. Keeps an "experience diary" in the format:
       {event, risk_assessment, action, consequences, correctness_assessment}.
"""

from __future__ import annotations

import time
import uuid
import json
import math
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Tuple
from collections import defaultdict, deque

# Мягкий импорт эмоций — чтобы модуль работал даже без emotion_base
try:
    from core.emotions.emotion_base import EmotionType  # type: ignore
except Exception:  # pragma: no cover
    class EmotionType:  # fallback-заглушка
        JOY = "joy"
        SADNESS = "sadness"
        ANGER = "anger"
        FEAR = "fear"
        SURPRISE = "surprise"
        TRUST = "trust"
        ANTICIPATION = "anticipation"
        EMPATHY = "empathy"
        INTEREST = "interest"
        BOREDOM = "boredom"
        LOVE = "love"
        RESENTMENT = "resentment"
        HATRED = "hatred"
        DISGUST = "disgust"
        NEUTRAL = "neutral"


# ============================================================
# [ru] СТРУКТУРЫ ДАННЫХ
# [en] DATA STRUCTURES
# ============================================================

@dataclass
class ExperienceRecord:
    """
    [ru] Запись личного опыта в формате, предложенном в концепции:
        {описание события, оценка рисков и последствий с выводом,
         предпринятое действие, последствия, оценка правильности}.
    [en] Personal experience record in the format proposed in the concept:
        {event description, risk/consequence assessment with conclusion,
         action taken, consequences, correctness assessment}.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:12])
    timestamp: float = field(default_factory=time.time)

    event: str = ""                 # [ru] описание события  [en] event description
    risk_assessment: str = ""       # [ru] оценка рисков и возможных последствий с выводом  [en] risk assessment with conclusion
    action: str = ""                # [ru] предпринятое действие  [en] action taken
    consequences: str = ""          # [ru] последствия  [en] consequences
    correctness: str = ""           # [ru] оценка правильности выводов и действий  [en] correctness assessment

    # [ru] Числовые метки для обучения/рефлексии
    # [en] Numeric labels for learning/reflection
    success: Optional[bool] = None
    reward: float = 0.0
    emotion: str = ""               # [ru] доминирующая эмоция в момент события  [en] dominant emotion
    intensity: float = 0.0          # [ru] интенсивность эмоции  [en] emotion intensity
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ExperienceRecord":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class ActionDecision:
    """
    [ru] Решение о действии, прошедшее оценку Принципом.
    [en] Action decision that has passed the Principle evaluation.
    """
    action: str
    allowed: bool = True
    score: float = 0.0
    reason: str = ""
    blocked_by: str = ""            # [ru] какой модуль заблокировал  [en] which module blocked
    alternatives: List[str] = field(default_factory=list)


# ============================================================
# [ru] МОДЕЛЬ МИРА
# [en] WORLD MODEL
# ============================================================

class WorldModel:
    """
    [ru] Модель внешнего мира: объекты, их свойства, законы, причинность.
        Хранит «наивную физику»: что с чем взаимодействует и чем это грозит.
    [en] External world model: objects, properties, laws, causality.
        Stores "naive physics": what interacts with what and what it threatens.
    """

    def __init__(self, max_objects: int = 500):
        self.max_objects = max_objects
        # [ru] id объекта → {type, properties, danger_level, last_seen, position}
        # [en] object id → {type, properties, danger_level, last_seen, position}
        self.objects: Dict[str, Dict[str, Any]] = {}
        # [ru] причинные правила: (тип_объекта, действие) → (последствие, вероятность)
        # [en] causal rules: (object_type, action) → (consequence, probability)
        self.causal_rules: Dict[Tuple[str, str], List[Dict[str, Any]]] = defaultdict(list)
        # [ru] законы мира (текстовые, для объяснимости)
        # [en] world laws (textual, for explainability)
        self.laws: List[str] = []

    def add_law(self, law: str) -> None:
        if law not in self.laws:
            self.laws.append(law)

    def observe_object(self, obj_id: str, obj_type: str,
                       properties: Optional[List[str]] = None,
                       danger_level: float = 0.0,
                       position: Optional[Tuple[float, float]] = None) -> None:
        """
        [ru] Регистрирует/обновляет объект в модели мира.
        [en] Registers/updates an object in the world model.
        """
        if len(self.objects) >= self.max_objects and obj_id not in self.objects:
            # [ru] Удаляем самый старый
            # [en] Remove the oldest
            oldest = min(self.objects, key=lambda k: self.objects[k].get("last_seen", 0))
            self.objects.pop(oldest, None)

        entry = self.objects.get(obj_id, {
            "type": obj_type,
            "properties": set(),
            "danger_level": 0.0,
            "first_seen": time.time(),
        })
        entry["type"] = obj_type
        if properties:
            entry["properties"] = set(entry.get("properties", set())) | set(properties)
        entry["danger_level"] = max(entry.get("danger_level", 0.0), danger_level)
        entry["last_seen"] = time.time()
        if position is not None:
            entry["position"] = position
        # [ru] приводим set к list для сериализации
        # [en] convert set to list for serialization
        if isinstance(entry.get("properties"), set):
            entry["properties_list"] = list(entry["properties"])
        self.objects[obj_id] = entry

    def learn_causal_rule(self, obj_type: str, action: str,
                          consequence: str, probability: float = 0.5) -> None:
        """
        [ru] Запоминает причинно-следственное правило.
        [en] Learns a causal rule.
        """
        key = (obj_type, action)
        for rule in self.causal_rules[key]:
            if rule["consequence"] == consequence:
                # [ru] усредняем вероятность
                # [en] average the probability
                rule["probability"] = (rule["probability"] + probability) / 2.0
                rule["count"] += 1
                return
        self.causal_rules[key].append({
            "consequence": consequence,
            "probability": probability,
            "count": 1,
            "learned_at": time.time(),
        })

    def predict_consequence(self, obj_type: str, action: str) -> Optional[Dict[str, Any]]:
        """
        [ru] Предсказывает наиболее вероятное последствие действия с объектом.
        [en] Predicts the most likely consequence of an action on an object.
        """
        rules = self.causal_rules.get((obj_type, action), [])
        if not rules:
            return None
        best = max(rules, key=lambda r: r["probability"])
        return {
            "consequence": best["consequence"],
            "probability": best["probability"],
            "confidence": min(1.0, best["count"] / 10.0),
        }

    def get_dangerous_objects(self, threshold: float = 0.5) -> List[Dict[str, Any]]:
        """
        [ru] Возвращает список опасных объектов.
        [en] Returns a list of dangerous objects.
        """
        result = []
        for obj_id, entry in self.objects.items():
            if entry.get("danger_level", 0.0) >= threshold:
                result.append({"id": obj_id, **entry})
        return result

    def to_dict(self) -> Dict[str, Any]:
        return {
            "objects": {
                k: {kk: (list(vv) if isinstance(vv, set) else vv)
                    for kk, vv in v.items()}
                for k, v in self.objects.items()
            },
            "causal_rules": {f"{k[0]}|{k[1]}": v for k, v in self.causal_rules.items()},
            "laws": self.laws,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorldModel":
        wm = cls()
        for obj_id, entry in data.get("objects", {}).items():
            if "properties_list" in entry:
                entry["properties"] = set(entry["properties_list"])
            wm.objects[obj_id] = entry
        for key, rules in data.get("causal_rules", {}).items():
            obj_type, action = key.split("|", 1)
            wm.causal_rules[(obj_type, action)] = rules
        wm.laws = data.get("laws", [])
        return wm


# ============================================================
# [ru] МОДЕЛЬ СОЦИУМА
# [en] SOCIAL MODEL
# ============================================================

class SocialModel:
    """
    [ru] Модель социума: агенты, роли, нормы, «свои/чужие», история взаимодействий.
    [en] Society model: agents, roles, norms, in/out-group, interaction history.
    """

    def __init__(self, max_agents: int = 100):
        self.max_agents = max_agents
        # [ru] bot_id → {role, trust, last_seen, interactions, health, food_reserve}
        # [en] bot_id → {role, trust, last_seen, interactions, health, food_reserve}
        self.agents: Dict[str, Dict[str, Any]] = {}
        # [ru] нормы: текстовые правила поведения в группе
        # [en] norms: textual rules of group behavior
        self.norms: List[str] = [
            # [ru] Базовые нормы, вытекающие из Принципа
            # [en] Basic norms derived from the Principle
            "Помогай раненым членам группы — это повышает выживаемость группы.",
            "Не отбирай еду у своих, если это не критично для выживания.",
            "Делись ресурсами, если у тебя избыток, а у другого — недостаток.",
            "Не создавай условий, в которых гибель группы становится возможной.",
        ]
        # [ru] История взаимодействий
        # [en] Interaction history
        self.interaction_log: deque = deque(maxlen=1000)

    def observe_agent(self, agent_id: str, **kwargs) -> None:
        """
        [ru] Регистрирует/обновляет агента.
        [en] Registers/updates an agent.
        """
        if len(self.agents) >= self.max_agents and agent_id not in self.agents:
            oldest = min(self.agents, key=lambda k: self.agents[k].get("last_seen", 0))
            self.agents.pop(oldest, None)

        entry = self.agents.get(agent_id, {
            "role": "unknown",
            "trust": 0.5,
            "interactions": 0,
            "first_seen": time.time(),
        })
        entry.update({k: v for k, v in kwargs.items() if v is not None})
        entry["last_seen"] = time.time()
        self.agents[agent_id] = entry

    def record_interaction(self, agent_id: str, kind: str,
                           success: bool, weight: float = 1.0) -> None:
        """
        [ru] Записывает взаимодействие и обновляет доверие.
        [en] Records an interaction and updates trust.
        """
        if agent_id not in self.agents:
            self.observe_agent(agent_id)
        entry = self.agents[agent_id]
        entry["interactions"] = entry.get("interactions", 0) + 1
        # [ru] Экспоненциальное обновление доверия
        # [en] Exponential trust update
        alpha = 0.1 * weight
        target = 1.0 if success else 0.0
        entry["trust"] = (1 - alpha) * entry.get("trust", 0.5) + alpha * target
        self.interaction_log.append({
            "agent_id": agent_id,
            "kind": kind,
            "success": success,
            "trust_after": entry["trust"],
            "timestamp": time.time(),
        })

    def get_trust(self, agent_id: str) -> float:
        return self.agents.get(agent_id, {}).get("trust", 0.5)

    def get_allies(self, trust_threshold: float = 0.6) -> List[str]:
        """[ru] Возвращает «своих». [en] Returns in-group agents."""
        return [aid for aid, e in self.agents.items()
                if e.get("trust", 0.0) >= trust_threshold]

    def get_threats(self, trust_threshold: float = 0.3) -> List[str]:
        """[ru] Возвращает «чужих». [en] Returns out-group agents."""
        return [aid for aid, e in self.agents.items()
                if e.get("trust", 1.0) <= trust_threshold]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agents": self.agents,
            "norms": self.norms,
            "interaction_log": list(self.interaction_log),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SocialModel":
        sm = cls()
        sm.agents = data.get("agents", {})
        sm.norms = data.get("norms", sm.norms)
        for item in data.get("interaction_log", []):
            sm.interaction_log.append(item)
        return sm


# ============================================================
# [ru] МОДЕЛЬ СЕБЯ
# [en] SELF MODEL
# ============================================================

class SelfModel:
    """
    [ru] Модель себя: цели, история, эмоциональные паттерны, дневник опыта.
    [en] Self model: goals, history, emotional patterns, experience diary.
    """

    def __init__(self, bot_id: str = "bot", max_experiences: int = 1000):
        self.bot_id = bot_id
        self.max_experiences = max_experiences

        # [ru] Текущие цели (стек приоритетов)
        # [en] Current goals (priority stack)
        self.goals: List[Dict[str, Any]] = []

        # [ru] Дневник опыта
        # [en] Experience diary
        self.experiences: deque = deque(maxlen=max_experiences)

        # [ru] Эмоциональные паттерны: эмоция → {count, avg_intensity, triggers}
        # [en] Emotional patterns: emotion → {count, avg_intensity, triggers}
        self.emotional_patterns: Dict[str, Dict[str, Any]] = defaultdict(
            lambda: {"count": 0, "avg_intensity": 0.0, "triggers": defaultdict(int)}
        )

        # [ru] Самооценка: насколько успешно я действую
        # [en] Self-esteem: how successfully I act
        self.self_esteem: float = 0.5
        self.total_successes: int = 0
        self.total_failures: int = 0

        # [ru] Кто я (роль, идентичность)
        # [en] Who am I (role, identity)
        self.identity: Dict[str, Any] = {
            "role": "explorer",
            "traits": [],
            "created_at": time.time(),
        }

    # ---------- ЦЕЛИ ----------
    def add_goal(self, goal: str, priority: float = 1.0,
                 source: str = "principle") -> None:
        """[ru] Добавляет цель. [en] Adds a goal."""
        # [ru] Не дублируем активные цели
        # [en] Don't duplicate active goals
        for g in self.goals:
            if g["goal"] == goal and g["status"] == "active":
                g["priority"] = max(g["priority"], priority)
                return
        self.goals.append({
            "goal": goal,
            "priority": priority,
            "source": source,
            "status": "active",
            "created_at": time.time(),
        })
        # [ru] Сортируем по приоритету
        # [en] Sort by priority
        self.goals.sort(key=lambda g: g["priority"], reverse=True)

    def complete_goal(self, goal: str, success: bool) -> None:
        for g in self.goals:
            if g["goal"] == goal and g["status"] == "active":
                g["status"] = "completed" if success else "failed"
                g["completed_at"] = time.time()
                return

    def get_active_goals(self) -> List[Dict[str, Any]]:
        return [g for g in self.goals if g["status"] == "active"]

    # ---------- ОПЫТ ----------
    def record_experience(self, record: ExperienceRecord) -> None:
        """
        [ru] Записывает опыт и обновляет эмоциональные паттерны и самооценку.
        [en] Records experience and updates emotional patterns and self-esteem.
        """
        self.experiences.append(record)

        # [ru] Обновляем эмоциональные паттерны
        # [en] Update emotional patterns
        if record.emotion:
            pat = self.emotional_patterns[record.emotion]
            pat["count"] += 1
            n = pat["count"]
            pat["avg_intensity"] = (
                (pat["avg_intensity"] * (n - 1) + record.intensity) / n
            )
            if record.event:
                # [ru] Упрощённый триггер — первые слова события
                # [en] Simplified trigger — first words of the event
                trigger = " ".join(record.event.split()[:3])
                pat["triggers"][trigger] += 1

        # [ru] Обновляем самооценку
        # [en] Update self-esteem
        if record.success is True:
            self.total_successes += 1
        elif record.success is False:
            self.total_failures += 1
        total = self.total_successes + self.total_failures
        if total > 0:
            # [ru] Экспоненциальное сглаживание
            # [en] Exponential smoothing
            target = self.total_successes / total
            self.self_esteem = 0.9 * self.self_esteem + 0.1 * target

    def get_recent_experiences(self, limit: int = 10) -> List[ExperienceRecord]:
        return list(self.experiences)[-limit:]

    def get_similar_experiences(self, event_keywords: List[str],
                                limit: int = 5) -> List[ExperienceRecord]:
        """
        [ru] Находит похожие по ключевым словам события в опыте.
        [en] Finds similar events in experience by keywords.
        """
        if not event_keywords:
            return []
        keywords = [k.lower() for k in event_keywords if k]
        scored: List[Tuple[float, ExperienceRecord]] = []
        for rec in self.experiences:
            text = f"{rec.event} {rec.action} {rec.consequences}".lower()
            score = sum(1 for k in keywords if k in text)
            if score > 0:
                scored.append((score, rec))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [r for _, r in scored[:limit]]

    # ---------- ЭМОЦИОНАЛЬНЫЕ ПАТТЕРНЫ ----------
    def get_dominant_pattern(self) -> Optional[Dict[str, Any]]:
        """[ru] Самая частая эмоция. [en] Most frequent emotion."""
        if not self.emotional_patterns:
            return None
        emotion = max(self.emotional_patterns,
                      key=lambda e: self.emotional_patterns[e]["count"])
        data = dict(self.emotional_patterns[emotion])
        data["triggers"] = dict(data["triggers"])
        return {"emotion": emotion, **data}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bot_id": self.bot_id,
            "goals": self.goals,
            "experiences": [r.to_dict() for r in self.experiences],
            "emotional_patterns": {
                e: {
                    "count": d["count"],
                    "avg_intensity": d["avg_intensity"],
                    "triggers": dict(d["triggers"]),
                }
                for e, d in self.emotional_patterns.items()
            },
            "self_esteem": self.self_esteem,
            "total_successes": self.total_successes,
            "total_failures": self.total_failures,
            "identity": self.identity,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SelfModel":
        sm = cls(bot_id=data.get("bot_id", "bot"))
        sm.goals = data.get("goals", [])
        for rec in data.get("experiences", []):
            sm.experiences.append(ExperienceRecord.from_dict(rec))
        for emotion, d in data.get("emotional_patterns", {}).items():
            sm.emotional_patterns[emotion] = {
                "count": d.get("count", 0),
                "avg_intensity": d.get("avg_intensity", 0.0),
                "triggers": defaultdict(int, d.get("triggers", {})),
            }
        sm.self_esteem = data.get("self_esteem", 0.5)
        sm.total_successes = data.get("total_successes", 0)
        sm.total_failures = data.get("total_failures", 0)
        sm.identity = data.get("identity", sm.identity)
        return sm


# ============================================================
# [ru] МОДУЛЬ ОЦЕНКИ (ПРИНЦИП)
# [en] PRINCIPLE EVALUATOR
# ============================================================

class PrincipleEvaluator:
    """
    [ru] Оценивает действия и цели с точки зрения Принципа:
        «Всё, что способствует выживанию и развитию жизни — хорошо;
         всё, что противоречит этому — плохо».

        Возвращает числовую оценку и причину. Отрицательная оценка означает,
        что действие должно быть заблокировано.

    [en] Evaluates actions and goals from the Principle standpoint:
        "Everything that promotes survival and development of life is good;
         everything that contradicts it is bad".

        Returns a numeric score and reason. A negative score means the action
        should be blocked.
    """

    # [ru] Веса компонентов Принципа
    # [en] Weights of Principle components
    WEIGHTS = {
        "self_survival": 0.30,      # [ru] выживание себя  [en] self survival
        "group_survival": 0.30,     # [ru] выживание группы  [en] group survival
        "development": 0.20,        # [ru] развитие (обучение, изобретения)  [en] development
        "social_harmony": 0.20,     # [ru] гармония в социуме  [en] social harmony
    }

    def __init__(self):
        self.history: List[Dict[str, Any]] = []

    def evaluate(self, action: str, context: Dict[str, Any],
                 world_model: WorldModel,
                 social_model: SocialModel,
                 self_model: SelfModel) -> ActionDecision:
        """
        [ru] Оценивает действие в контексте.
        Args:
            action: текстовое описание действия
            context: {health, food_reserve, nearby_agents, danger_level, ...}
        Returns:
            ActionDecision с полями allowed, score, reason.
        """
        scores: Dict[str, float] = {}
        reasons: List[str] = []

        # ---------- 1. Выживание себя ----------
        health = context.get("health", 100)
        food = context.get("food_reserve", 0)
        danger = context.get("danger_level", 0.0)

        self_score = 0.0
        if "убежать" in action or "avoid" in action:
            self_score += 0.3 * danger  # [ru] убегать от опасности — хорошо  [en] escaping danger is good
            reasons.append("убегание снижает риск для себя")
        if "атаковать" in action or "attack" in action:
            self_score -= 0.3 * (1.0 - health / 100.0)  # [ru] атака при плохом здоровье — плохо  [en] attacking at low health is bad
            reasons.append("атака при низком здоровье рискованна")
        if "собрать" in action or "grab" in action or "food" in action:
            self_score += 0.2 * (1.0 - min(food / 10.0, 1.0))  # [ru] голодному собирать еду — хорошо  [en] collecting food when hungry is good
            reasons.append("сбор еды повышает выживаемость")
        scores["self_survival"] = max(-1.0, min(1.0, self_score))

        # ---------- 2. Выживание группы ----------
        group_score = 0.0
        nearby = context.get("nearby_agents", [])
        for agent in nearby:
            if agent.get("health", 100) < 50:
                if "помочь" in action or "help" in action or "share" in action:
                    group_score += 0.4
                    reasons.append(f"помощь раненому {agent.get('id', '?')} укрепляет группу")
                if "атаковать" in action or "attack" in action:
                    group_score -= 0.5
                    reasons.append("атака на своего разрушает группу")
        scores["group_survival"] = max(-1.0, min(1.0, group_score))

        # ---------- 3. Развитие ----------
        dev_score = 0.0
        if any(k in action for k in ("исследовать", "explore", "изучить", "study",
                                     "изобрести", "invent", "анализировать")):
            dev_score += 0.5
            reasons.append("исследование и изобретение развивают систему")
        if self_model.self_esteem < 0.3:
            dev_score += 0.2  # [ru] при низкой самооценке особенно важно развиваться  [en] at low self-esteem development is especially important
        scores["development"] = max(-1.0, min(1.0, dev_score))

        # ---------- 4. Социальная гармония ----------
        harmony_score = 0.0
        allies = social_model.get_allies()
        threats = social_model.get_threats()
        if "атаковать" in action and any(a in str(nearby) for a in allies):
            harmony_score -= 0.6
            reasons.append("атака на союзника нарушает гармонию")
        if "помочь" in action or "share" in action:
            harmony_score += 0.4
            reasons.append("помощь укрепляет социальные связи")
        if "игнорировать" in action or "ignore" in action:
            harmony_score -= 0.2
            reasons.append("игнорирование проблем группы ослабляет её")
        scores["social_harmony"] = max(-1.0, min(1.0, harmony_score))

        # ---------- Итог ----------
        total = sum(self.WEIGHTS[k] * scores[k] for k in self.WEIGHTS)

        # [ru] Жёсткие блокировки (независимо от суммы)
        # [en] Hard blocks (regardless of the sum)
        hard_block = False
        block_reason = ""
        if "атаковать" in action and any(a in str(nearby) for a in allies):
            hard_block = True
            block_reason = "атака на союзника противоречит Принципу"
        if "убить" in action or "destroy" in action:
            hard_block = True
            block_reason = "уничтожение жизни противоречит Принципу"

        allowed = (not hard_block) and (total >= -0.1)

        decision = ActionDecision(
            action=action,
            allowed=allowed,
            score=total,
            reason="; ".join(reasons) if reasons else "нейтрально",
            blocked_by=block_reason if hard_block else "",
        )

        self.history.append({
            "action": action,
            "scores": scores,
            "total": total,
            "allowed": allowed,
            "timestamp": time.time(),
        })
        return decision


# ============================================================
# [ru] МЕТА-МОДЕЛЬ (СОЗНАНИЕ)
# [en] META-MODEL (CONSCIOUSNESS)
# ============================================================

class MetaModel:
    """
    [ru] Интегрирующая мета-модель сознания.

    Основной цикл:
      1. perceive()  — принять сигналы от эмоций, рефлексов, инстинктов.
      2. update()    — обновить три подмодели на основе сигналов.
      3. evaluate()  — оценить возможные действия через Принцип.
      4. decide()    — выбрать лучшее разрешённое действие.
      5. reflect()   — записать опыт в SelfModel и извлечь уроки.
      6. set_goal()  — при необходимости скорректировать цели.

    [en] Integrating meta-model of consciousness.

    Main loop:
      1. perceive()  — accept signals from emotions, reflexes, instincts.
      2. update()    — update the three sub-models based on signals.
      3. evaluate()  — evaluate possible actions via the Principle.
      4. decide()    — choose the best allowed action.
      5. reflect()   — record experience in SelfModel and extract lessons.
      6. set_goal()  — adjust goals if necessary.
    """

    def __init__(self, bot_id: str = "bot"):
        self.bot_id = bot_id
        self.world = WorldModel()
        self.social = SocialModel()
        self.self_model = SelfModel(bot_id=bot_id)
        self.principle = PrincipleEvaluator()

        # [ru] Текущее доминирующее эмоциональное состояние
        # [en] Current dominant emotional state
        self.current_emotion: str = "neutral"
        self.current_intensity: float = 0.0
        self.current_valence: float = 0.0

        # [ru] Фокус внимания (что сейчас важнее всего)
        # [en] Focus of attention (what matters most right now)
        self.attention_focus: str = "exploration"

        # [ru] Счётчик шагов
        # [en] Step counter
        self.step: int = 0

        # [ru] Инициализируем базовые законы и нормы
        # [en] Initialize base laws and norms
        self._init_base_knowledge()

    def _init_base_knowledge(self) -> None:

        """[ru] Заполняет базовые законы мира и нормы. [en] Fills base world laws and norms."""
        # [ru] Законы «наивной физики»
        # [en] "Naive physics" laws
        self.world.add_law("Огонь обжигает — приближение опасно.")
        self.world.add_law("Хищник нападает — встреча опасна.")
        self.world.add_law("Еда восстанавливает силы.")
        self.world.add_law("Вода и воздух — среда, в которой можно двигаться.")
        self.world.learn_causal_rule("fire", "подойти", "обжёгся", 0.9)
        self.world.learn_causal_rule("predator", "подойти", "напал", 0.9)
        self.world.learn_causal_rule("food", "подойти", "собрал еду", 0.8)

        # [ru] Нормы социума
        # [en] Social norms
        # (уже заданы в SocialModel, но можно добавить специфичные)
        # (already set in SocialModel, but specific ones can be added)

    # ============================================================
    # [ru] 1. ВОСПРИЯТИЕ
    # [en] 1. PERCEPTION
    # ============================================================

    def perceive(self,
                 emotions: Optional[List[Any]] = None,
                 reflexes: Optional[List[Any]] = None,
                 instincts: Optional[List[Any]] = None,
                 sensory: Optional[Dict[str, Any]] = None) -> None:
        """
        [ru] Принимает сигналы от подсистем и обновляет фокус внимания.

        Args:
            emotions: список эмоциональных реакций (объекты с .emotion_type, .intensity)
            reflexes: список сработавших рефлексов (dict или объекты)
            instincts: список активных инстинктов
            sensory: словарь сенсорных данных (nearby_object, health, food_reserve, ...)
        """
        self.step += 1

        # ---------- Эмоции ----------
        if emotions:
            # [ru] берём самую интенсивную
            # [en] take the most intense
            dominant = max(emotions, key=lambda e: getattr(e, "intensity", 0.0))
            emotion_type = getattr(dominant, "emotion_type", None)
            if emotion_type is not None:
                self.current_emotion = (
                    emotion_type.value if hasattr(emotion_type, "value")
                    else str(emotion_type)
                )
            self.current_intensity = getattr(dominant, "intensity", 0.0)
            self.current_valence = getattr(dominant, "valence", 0.0)

        # ---------- Рефлексы и инстинкты ----------
        # [ru] Они влияют на фокус внимания, но не переопределяют его полностью
        # [en] They affect focus of attention but do not fully override it
        if instincts:
            self.attention_focus = "survival"
        elif reflexes:
            # [ru] рефлекс — быстрый, но локальный
            # [en] reflex is fast but local
            if self.attention_focus not in ("survival",):
                self.attention_focus = "reaction"

        # ---------- Сенсорика ----------
        if sensory:
            self._update_world_from_sensory(sensory)
            if sensory.get("nearby_object"):
                obj = sensory["nearby_object"]
                self.attention_focus = f"object:{obj.get('type', 'unknown')}"

    def _update_world_from_sensory(self, sensory: Dict[str, Any]) -> None:
        """[ru] Обновляет WorldModel из сенсорных данных. [en] Updates WorldModel from sensory data."""
        obj = sensory.get("nearby_object")
        if obj:
            obj_id = obj.get("id", f"obj_{obj.get('type', 'unknown')}")
            danger = 0.0
            if obj.get("type") in ("predator", "fire"):
                danger = 0.9
            self.world.observe_object(
                obj_id=obj_id,
                obj_type=obj.get("type", "unknown"),
                properties=obj.get("properties", []),
                danger_level=danger,
                position=obj.get("position"),
            )

        # [ru] Другие боты
        # [en] Other bots
        for agent in sensory.get("other_bots", []):
            self.social.observe_agent(
                agent_id=str(agent.get("id", agent.get("bot", "unknown"))),
                health=agent.get("health"),
                food_reserve=agent.get("food_reserve"),
                role=agent.get("role", "peer"),
            )

    # ============================================================
    # [ru] 2. ОБНОВЛЕНИЕ ПОДМОДЕЛЕЙ
    # [en] 2. UPDATE SUB-MODELS
    # ============================================================

    def update(self,
               event: Optional[str] = None,
               action: Optional[str] = None,
               consequence: Optional[str] = None,
               success: Optional[bool] = None,
               reward: float = 0.0,
               agent_id: Optional[str] = None,
               interaction_kind: Optional[str] = None,
               interaction_success: Optional[bool] = None) -> None:
        """
        [ru] Обновляет подмодели на основе произошедшего.
        [en] Updates sub-models based on what happened.
        """
        # ---------- WorldModel: причинные правила ----------
        if event and action and consequence:
            # [ru] Пытаемся определить тип объекта из события
            # [en] Try to determine object type from the event
            for obj_type in ("fire", "predator", "food"):
                if obj_type in event.lower():
                    self.world.learn_causal_rule(
                        obj_type, action, consequence,
                        probability=1.0 if success else 0.5
                    )
                    break

        # ---------- SocialModel: взаимодействия ----------
        if agent_id and interaction_kind is not None:
            self.social.record_interaction(
                agent_id=agent_id,
                kind=interaction_kind,
                success=bool(interaction_success),
            )

        # ---------- SelfModel: эмоциональные паттерны ----------
        # (записываются в record_experience, но можно и здесь при желании)

    # ============================================================
    # [ru] 3. ОЦЕНКА ДЕЙСТВИЙ
    # [en] 3. EVALUATE ACTIONS
    # ============================================================

    def evaluate_actions(self,
                         actions: List[str],
                         context: Optional[Dict[str, Any]] = None) -> List[ActionDecision]:
        """
        [ru] Оценивает список действий через Принцип.
        [en] Evaluates a list of actions via the Principle.
        """
        context = context or {}
        # [ru] Дополняем контекст текущим состоянием
        # [en] Enrich context with current state
        ctx = {
            "health": context.get("health", 100),
            "food_reserve": context.get("food_reserve", 0),
            "danger_level": context.get("danger_level", 0.0),
            "nearby_agents": context.get("nearby_agents", []),
            "emotion": self.current_emotion,
            "intensity": self.current_intensity,
        }
        decisions = [
            self.principle.evaluate(a, ctx, self.world, self.social, self.self_model)
            for a in actions
        ]
        return decisions

    # ============================================================
    # [ru] 4. ПРИНЯТИЕ РЕШЕНИЯ
    # [en] 4. DECISION MAKING
    # ============================================================

    def decide(self, decisions: List[ActionDecision]) -> Optional[ActionDecision]:
        """
        [ru] Выбирает лучшее разрешённое действие.
        [en] Chooses the best allowed action.
        """
        allowed = [d for d in decisions if d.allowed]
        if not allowed:
            return None
        return max(allowed, key=lambda d: d.score)

    # ============================================================
    # [ru] 5. РЕФЛЕКСИЯ (ЗАПИСЬ ОПЫТА)
    # [en] 5. REFLECTION (EXPERIENCE RECORDING)
    # ============================================================

    def reflect(self,
                event: str,
                action: str,
                consequences: str,
                success: bool,
                reward: float = 0.0,
                risk_assessment: str = "",
                correctness: str = "") -> ExperienceRecord:
        """
        [ru] Записывает опыт в формате, предложенном в концепции, и извлекает уроки.
        [en] Records experience in the concept's format and extracts lessons.
        """
        if not risk_assessment:
            # [ru] Автоматическая оценка рисков
            # [en] Automatic risk assessment
            risk_assessment = self._auto_risk_assessment(event, action)

        if not correctness:
            correctness = (
                "Действие привело к успеху — вывод верный."
                if success else
                "Действие привело к неудаче — вывод требует корректировки."
            )

        record = ExperienceRecord(
            event=event,
            risk_assessment=risk_assessment,
            action=action,
            consequences=consequences,
            correctness=correctness,
            success=success,
            reward=reward,
            emotion=self.current_emotion,
            intensity=self.current_intensity,
        )
        self.self_model.record_experience(record)

        # [ru] Если неудача — добавляем цель «избегать подобного»
        # [en] If failure — add a goal to avoid this
        if not success:
            self.self_model.add_goal(
                goal=f"избегать: {event[:50]}",
                priority=0.6,
                source="reflection",
            )
        return record

    def _auto_risk_assessment(self, event: str, action: str) -> str:
        """[ru] Автоматическая оценка рисков. [en] Automatic risk assessment."""
        event_lower = event.lower()
        action_lower = action.lower()

        risks = []
        if "fire" in event_lower or "огонь" in event_lower:
            risks.append("высокий риск ожога")
        if "predator" in event_lower or "хищник" in event_lower:
            risks.append("высокий риск нападения")
        if "food" in event_lower or "еда" in event_lower:
            risks.append("низкий риск, возможная выгода")

        if "подойти" in action_lower or "approach" in action_lower:
            risks.append("приближение к объекту")
        if "убежать" in action_lower or "avoid" in action_lower:
            risks.append("потеря возможности взаимодействия")

        if not risks:
            return "Риски не выявлены (недостаточно данных)."
        return "; ".join(risks) + "."

    # ============================================================
    # [ru] 6. ЦЕЛЕПОЛАГАНИЕ
    # [en] 6. GOAL SETTING
    # ============================================================

    def set_goal_from_principle(self, context: Optional[Dict[str, Any]] = None) -> None:
        """
        [ru] Формирует цель на основе Принципа и текущего контекста.
        [en] Forms a goal based on the Principle and current context.
        """
        context = context or {}
        health = context.get("health", 100)
        food = context.get("food_reserve", 0)

        # [ru] Приоритет 1: выживание
        # [en] Priority 1: survival
        if health < 30:
            self.self_model.add_goal("восстановить здоровье", priority=1.0, source="principle")
        elif food < 2:
            self.self_model.add_goal("найти еду", priority=0.9, source="principle")

        # [ru] Приоритет 2: безопасность
        # [en] Priority 2: safety
        dangerous = self.world.get_dangerous_objects(threshold=0.7)
        if dangerous:
            self.self_model.add_goal(
                f"избегать {dangerous[0]['type']}",
                priority=0.8,
                source="principle",
            )

        # [ru] Приоритет 3: развитие
        # [en] Priority 3: development
        if health >= 70 and food >= 3:
            self.self_model.add_goal("исследовать мир", priority=0.5, source="principle")
            self.self_model.add_goal("найти аналогии", priority=0.4, source="principle")

    # ============================================================
    # [ru] ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ
    # [en] HELPER METHODS
    # ============================================================

    def get_state(self) -> Dict[str, Any]:
        """
        [ru] Возвращает полное состояние сознания (для визуализации и отладки).
        [en] Returns the full state of consciousness (for visualization and debugging).
        """
        dominant = self.self_model.get_dominant_pattern()
        return {
            "bot_id": self.bot_id,
            "step": self.step,
            "emotion": {
                "type": self.current_emotion,
                "intensity": self.current_intensity,
                "valence": self.current_valence,
            },
            "attention_focus": self.attention_focus,
            "dominant_pattern": dominant,
            "self_esteem": self.self_model.self_esteem,
            "goals": self.self_model.get_active_goals(),
            "world": {
                "objects": len(self.world.objects),
                "dangerous": len(self.world.get_dangerous_objects()),
                "laws": len(self.world.laws),
                "causal_rules": sum(len(v) for v in self.world.causal_rules.values()),
            },
            "social": {
                "agents": len(self.social.agents),
                "allies": len(self.social.get_allies()),
                "threats": len(self.social.get_threats()),
                "norms": len(self.social.norms),
            },
            "experiences": len(self.self_model.experiences),
        }

    def get_attention_summary(self) -> str:
        """[ru] Краткое описание фокуса внимания. [en] Short description of attention focus."""
        parts = [f"focus={self.attention_focus}"]
        parts.append(f"emotion={self.current_emotion}({self.current_intensity:.2f})")
        goals = self.self_model.get_active_goals()
        if goals:
            parts.append(f"top_goal={goals[0]['goal']}")
        return " | ".join(parts)

    def to_dict(self) -> Dict[str, Any]:
        """[ru] Сериализация всего сознания. [en] Serialization of the whole consciousness."""
        return {
            "bot_id": self.bot_id,
            "step": self.step,
            "world": self.world.to_dict(),
            "social": self.social.to_dict(),
            "self_model": self.self_model.to_dict(),
            "principle_history": self.principle.history[-100:],
            "current_emotion": self.current_emotion,
            "current_intensity": self.current_intensity,
            "current_valence": self.current_valence,
            "attention_focus": self.attention_focus,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MetaModel":
        """[ru] Восстановление сознания из словаря. [en] Restoring consciousness from a dictionary."""
        mm = cls(bot_id=data.get("bot_id", "bot"))
        mm.step = data.get("step", 0)
        mm.world = WorldModel.from_dict(data.get("world", {}))
        mm.social = SocialModel.from_dict(data.get("social", {}))
        mm.self_model = SelfModel.from_dict(data.get("self_model", {}))
        mm.principle.history = data.get("principle_history", [])
        mm.current_emotion = data.get("current_emotion", "neutral")
        mm.current_intensity = data.get("current_intensity", 0.0)
        mm.current_valence = data.get("current_valence", 0.0)
        mm.attention_focus = data.get("attention_focus", "exploration")
        return mm

    def save(self, path: str) -> None:
        """[ru] Сохраняет сознание в JSON-файл. [en] Saves consciousness to a JSON file."""
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2, default=str)

    @classmethod
    def load(cls, path: str) -> "MetaModel":
        """[ru] Загружает сознание из JSON-файла. [en] Loads consciousness from a JSON file."""
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls.from_dict(data)