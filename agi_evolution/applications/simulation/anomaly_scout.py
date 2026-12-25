# agi_evolution/applications/simulation/anomaly_scout.py
"""
[ru] Демо-сценарий «Автономный исследователь в аномальной зоне» (ADR-независимый
демонстрационный сценарий).

Сюжет показывает все пять уровней психики на объекте, которого не было в
обучающей выборке — источнике аномального излучения:
  * Рефлексы  — болевой импульс от излучения → отход назад;
  * Инстинкты — комплекс «излучение + урон» → поиск безопасного укрытия;
  * Эмоции    — конфликт страха (урон) и исследовательского интереса (новизна);
  * Мышление  — безопасный эксперимент: толкнуть нейтральный объект к аномалии и
                выявить причинно-следственную связь, не подходя самому;
  * Сознание  — интеграция нового правила в метамодель Мира, переоценка своих
                возможностей и фиксация знания для передачи другим агентам.

Уровень рефлексов и инстинктов исполняют реальные скилы (``ReflexSkill``,
``InstinctSkill``); эмоции используют контракт ``Appraisal`` и мета-параметры
сенсорной оценки; сознание — ``MetaModel`` и диспетчер. Модуль чистый (stdlib +
cognition + domain): без numpy, БД и рендеринга.

[en] Demo scenario "Autonomous explorer in an anomaly zone". It shows the five
psyche levels on an object absent from the training set: an anomalous radiation
source. Reflexes and instincts run the real skills; emotions use the ``Appraisal``
contract; consciousness uses ``MetaModel`` and the dispatcher. Pure module.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from agi_evolution.cognition.reflexes.skill import ReflexSkill
from agi_evolution.cognition.instincts.skill import InstinctSkill
from agi_evolution.cognition.emotions.skill import EMOTION_APPRAISAL_META, Appraisal
from agi_evolution.cognition.consciousness.metamodel import MetaModel
from agi_evolution.cognition.consciousness.dispatcher import build_default_dispatcher
from agi_evolution.cognition.consciousness.principle import RuleBasedPrinciple
from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.values.action import Perception
from agi_evolution.domain.values.consciousness import Signal, SituationModel

DEMO_TASK = "Исследовать аномальную зону и понять её воздействие"

LEVELS = ("reflex", "instinct", "emotion", "thinking", "consciousness")

# [ru] Параметры рефлекса и инстинкта сценария (передаются в реальные скилы).
_RADIO_REFLEX_RULE = {
    "id": "rf-radiation-avoid",
    "signal_type": "radiation_pain",
    "signal_threshold": 0.30,
    "action": "retreat",
    "priority": 1.6,
}
_SHELTER_INSTINCT_PATTERN = {
    "id": "in-anomaly-shelter",
    "conditions": [
        {"signal": "radiation_pain", "op": ">", "value": 0.10, "weight": 1.0},
        {"signal": "health_ratio", "op": "<", "value": 0.80, "weight": 1.0},
    ],
    "action": "hide",
    "target_key": "shelter_position",
    "priority": 1.4,
    "latency_ms": 0.4,
    "min_score": 0.5,
}


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


@dataclass(frozen=True)
class Landscape:
    """[ru] Виртуальный ландшафт аномальной зоны."""
    """[en] Virtual landscape of the anomaly zone."""

    width: int = 12
    height: int = 10
    anomaly_center: Tuple[float, float] = (9.0, 5.0)
    anomaly_radius: float = 3.2
    anomaly_intensity: float = 1.0
    shelter: Tuple[float, float] = (1.0, 8.0)
    probe_start: Tuple[float, float] = (5.0, 4.0)
    bot_start: Tuple[float, float] = (1.0, 1.0)

    def distance_to_anomaly(self, x: float, z: float) -> float:
        return math.hypot(x - self.anomaly_center[0], z - self.anomaly_center[1])

    def radiation(self, x: float, z: float) -> float:
        distance = self.distance_to_anomaly(x, z)
        if distance >= self.anomaly_radius:
            return 0.0
        return round(self.anomaly_intensity * (1.0 - distance / self.anomaly_radius), 4)

    def novelty(self, x: float, z: float) -> float:
        distance = self.distance_to_anomaly(x, z)
        return round(_clamp(1.0 - distance / (self.anomaly_radius * 2.5)), 4)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "width": self.width, "height": self.height,
            "anomaly_center": list(self.anomaly_center), "anomaly_radius": self.anomaly_radius,
            "shelter": list(self.shelter), "probe_start": list(self.probe_start),
            "bot_start": list(self.bot_start),
        }


@dataclass
class Beat:
    """[ru] Один кадр сюжета: уровень, состояние и принятое решение."""
    """[en] One story beat: level, state and the decision taken."""

    index: int
    level: str
    title: str
    note: str
    bot: Tuple[float, float]
    health: float
    radiation: float
    novelty: float
    fear: float = 0.0
    interest: float = 0.0
    proposal: Optional[Dict[str, Any]] = None
    knowledge: str = ""
    verdict: str = ""
    dispatcher: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "index": self.index, "level": self.level, "title": self.title, "note": self.note,
            "bot": [round(self.bot[0], 3), round(self.bot[1], 3)],
            "health": round(self.health, 2), "radiation": self.radiation, "novelty": self.novelty,
            "fear": round(self.fear, 4), "interest": round(self.interest, 4),
            "proposal": self.proposal, "knowledge": self.knowledge, "verdict": self.verdict,
            "dispatcher": self.dispatcher,
        }


@dataclass
class DemoRun:
    landscape: Landscape
    beats: List[Beat] = field(default_factory=list)
    rules: List[str] = field(default_factory=list)
    summary: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task": DEMO_TASK,
            "landscape": self.landscape.to_dict(),
            "beats": [beat.to_dict() for beat in self.beats],
            "rules": list(self.rules),
            "summary": dict(self.summary),
        }


def _proposal_dict(proposal: Any) -> Optional[Dict[str, Any]]:
    if proposal is None:
        return None
    return {
        "level": proposal.level,
        "action": proposal.action.kind,
        "priority": round(float(proposal.priority), 4),
        "confidence": round(float(proposal.confidence), 4),
        "rule_id": proposal.rule_id,
        "score": round(float(proposal.score()), 4),
    }


class AnomalyScoutDemo:
    """[ru] Сценарий «Автономный исследователь в аномальной зоне»."""
    """[en] The "autonomous explorer in an anomaly zone" scenario."""

    def __init__(self, landscape: Optional[Landscape] = None) -> None:
        self.landscape = landscape or Landscape()
        genome = BotGenome.default()
        self.reflex = ReflexSkill({"skill_id": "sk-reflex", "rules": [_RADIO_REFLEX_RULE]}, genome)
        self.instinct = InstinctSkill(
            {"skill_id": "sk-instinct", "patterns": [_SHELTER_INSTINCT_PATTERN]}, genome
        )
        self.metamodel = MetaModel(bot_id="scout")
        self.principle = RuleBasedPrinciple()
        self._probe: Tuple[float, float] = self.landscape.probe_start

    # ------------------------------------------------------------------ helpers
    def _perception(self, bot: Tuple[float, float], health_ratio: float) -> Perception:
        cell = (round(bot[0]), round(bot[1]))
        pain = self.landscape.radiation(*bot)
        return Perception({
            "radiation_pain": pain,
            "health_ratio": health_ratio,
            "novelty": self.landscape.novelty(*bot),
            "threat": pain,
            "context": {
                "shelter_position": self.landscape.shelter,
                "probe_position": self._probe,
                "anomaly_position": self.landscape.anomaly_center,
            },
        })

    def _fear_interest(self, radiation: float, novelty: float, health_ratio: float) -> Tuple[float, float]:
        fear = _clamp(0.6 * radiation + 0.4 * (1.0 - health_ratio))
        interest = _clamp(novelty * 0.9 + 0.1)
        return round(fear, 4), round(interest, 4)

    # --------------------------------------------------------------------- run
    def run(self) -> DemoRun:
        run = DemoRun(landscape=self.landscape)
        beats = run.beats
        land = self.landscape
        health = 100.0

        def add(level: str, title: str, note: str, bot: Tuple[float, float], **extra: Any) -> Beat:
            radiation = land.radiation(*bot)
            fear, interest = self._fear_interest(radiation, land.novelty(*bot), health / 100.0)
            beat = Beat(
                index=len(beats), level=level, title=title, note=note, bot=bot,
                health=health, radiation=radiation, novelty=land.novelty(*bot),
                fear=fear, interest=interest, **extra,
            )
            beats.append(beat)
            return beat

        # 0. Старт: задача и исследование.
        add("thinking", "Постановка задачи",
            "Получена задача: исследовать аномальную зону. Объект отсутствует в обучающей выборке.",
            land.bot_start)

        # 1. Приближение (инстинкт исследования ведёт к зоне).
        approach = (5.6, 4.0)
        add("instinct", "Поисковое поведение",
            "Инстинкт исследования ведёт агента к источнику новизны.", approach)

        # 2. Рефлекс: болевой импульс от излучения -> отход назад (реальный ReflexSkill).
        inside = (7.4, 4.6)
        health -= 22.0
        reflex_perception = self._perception(inside, health / 100.0)
        reflex_proposal = self.reflex.propose(reflex_perception, mind=None)
        add("reflex", "Рефлекс: болевой импульс",
            "Излучение превысило порог → мгновенный отход назад, до анализа.",
            inside, proposal=_proposal_dict(reflex_proposal))

        # 3. Инстинкт: комплекс «излучение + урон» -> укрытие (реальный InstinctSkill).
        edge = (5.8, 4.2)
        shelter_perception = self._perception(edge, health / 100.0)
        instinct_proposal = self.instinct.propose(shelter_perception, mind=None)
        add("instinct", "Инстинкт: безопасность укрытия",
            "Комплекс «излучение + низкое здоровье» выбирает поведенческий алгоритм — уйти в укрытие.",
            edge, proposal=_proposal_dict(instinct_proposal))
        add("instinct", "Восстановление в укрытии",
            "В укрытии урон прекращается и здоровье восстанавливается.", land.shelter)
        health = 94.0

        # 4. Эмоции: конфликт страха и интереса; интерес смещает приоритеты к исследованию.
        health = 82.0  # лёгкий ожог при осторожном возвращении к краю зоны
        emotion_point = (7.0, 4.6)
        work_point = (5.8, 4.2)
        fear, interest = self._fear_interest(
            land.radiation(*emotion_point), land.novelty(*emotion_point), health / 100.0
        )
        dominant = "страх" if fear >= interest else "интерес"
        appraisal = Appraisal(
            emotion=dominant, intensity=round(max(fear, interest), 4),
            valence=EMOTION_APPRAISAL_META["страх"]["valence"] if dominant == "страх"
            else EMOTION_APPRAISAL_META["интерес"]["valence"],
            arousal=EMOTION_APPRAISAL_META["страх"]["arousal"] if dominant == "страх"
            else EMOTION_APPRAISAL_META["интерес"]["arousal"],
            cause="конфликт страха (урон) и интереса (новизна)",
        )
        add("emotion", "Эмоции: страх против интереса",
            "Страх тянет прочь, интерес — к объекту; побеждает исследовательский интерес, но без приближения вплотную.",
            emotion_point,
            proposal={"level": "emotion", "action": "investigate", "priority": 1.1,
                      "confidence": round(interest, 4), "rule_id": f"emotion:{appraisal.emotion}",
                      "score": round(interest, 4)})

        # 5. Мышление: безопасный эксперимент — толкнуть нейтральный объект к аномалии.
        self._probe = (8.4, 4.8)
        probe_pain = land.radiation(*self._probe)
        add("thinking", "Мышление: безопасный эксперимент",
            "Вместо подхода агент толкает нейтральный объект манипулятором и по его отклику выявляет связь "
            f"«аномалия → излучение → боль» (отклик зонда {probe_pain:.2f}).",
            work_point, proposal={"level": "thinking", "action": "push_object", "priority": 1.3,
                             "confidence": 0.8, "rule_id": "thinking:safe_experiment",
                             "score": 1.04})

        # 6. Сознание: интеграция правила, переоценка себя, фиксация знания.
        self.metamodel.world.learn_causal_rule("anomaly", "approach", "radiation_pain", 0.95)
        self.metamodel.self_model.add_goal("не приближаться к аномалии без защиты", priority=0.9,
                                           source="principle")
        self.metamodel.self_model.identity.setdefault("traits", []).append("осторожен к излучению")
        self.metamodel.reflect(event="эксперимент с аномалией", action="толкнуть зонд",
                               consequences="выявлена причинная связь", success=True, reward=0.5)
        knowledge = "аномалия излучает: при приближении возникает боль (уязвимость); безопасен дистанционный манипулятор"
        verdict = self.principle.evaluate(SituationModel(task=DEMO_TASK),
                                          "исследовать аномалию осторожно манипулятором")
        dispatcher = build_default_dispatcher()
        deliberation = dispatcher.run(DEMO_TASK, [
            Signal(id="novelty", modality="novelty", value=land.novelty(*work_point)),
            Signal(id="threat", modality="threat", value=land.radiation(*work_point)),
        ])
        add("consciousness", "Сознание: новое правило в метамодели",
            "Причинная связь записана в подмодель Мира, цель и черта «осторожен к излучению» — в подмодель Себя; "
            "знание помечено для передачи другим агентам.",
            work_point, knowledge=knowledge,
            verdict=("допустимо" if verdict.allowed else "недопустимо"),
            dispatcher={"authorized": deliberation.authorized,
                        "variants": len(deliberation.variants),
                        "allowed": sum(1 for v in deliberation.verdicts if v.allowed),
                        "best": deliberation.best_variant.description if deliberation.best_variant else None})

        # 7. Развязка: карта аномалии составлена дистанционно.
        resolve = (4.6, 3.6)
        add("consciousness", "Развязка",
            "Агент составил карту опасной зоны с безопасной дистанции и готов передать знание сородичам.",
            resolve, knowledge=knowledge)

        run.rules = [
            "anomaly -> radiation_pain (причинная связь, метамодель Мира)",
            "radiation_pain > 0.30 -> retreat (рефлекс)",
            "radiation_pain > 0.10 и health_ratio < 0.80 -> hide в укрытии (инстинкт)",
        ]
        run.summary = {
            "beats": len(beats),
            "final_health": round(health, 2),
            "knowledge": knowledge,
            "self_esteem": round(self.metamodel.self_model.self_esteem, 4),
            "experiences": len(self.metamodel.self_model.experiences),
            "world_causal_rules": sum(len(v) for v in self.metamodel.world.causal_rules.values()),
        }
        return run


def run_demo() -> DemoRun:
    return AnomalyScoutDemo().run()


__all__ = ["DEMO_TASK", "LEVELS", "Landscape", "Beat", "DemoRun", "AnomalyScoutDemo", "run_demo"]
