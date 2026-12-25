# agi_evolution/applications/simulation/predator_deception.py
"""
[ru] Демо-сценарий «Неизвестный хищник и обманный манёвр» (акцент — когнитивная
гибкость).

Агент добывает редкий ресурс на территории, охраняемой более сильным противником
с предсказуемым, но сложным поведением. Сюжет показывает пять уровней психики:
  * Рефлексы  — реакция на резкий звук шагов (замирание) и на прямой визуальный
                контакт (бегство);
  * Инстинкты — подход к границе территории; укрытие при долгой угрозе;
  * Эмоции    — накопление страха в опасной зоне (снижает склонность к риску) и
                «азарт/любопытство» при обнаружении нового объекта;
  * Мышление  — выявление закономерности патрулирования и отвлекающий фактор
                (бросить предмет, чтобы спровоцировать реакцию противника);
  * Сознание  — осознание себя как объекта наблюдения («меня видят, если я в
                секторе обзора»), отказ от импульсивного бегства в пользу
                скрытного выжидания и корректировка модели мира, когда старая
                гипотеза о поведении врага не сработала.

Рефлексы и инстинкты исполняют реальные скилы (``ReflexSkill``, ``InstinctSkill``);
эмоции используют контракт ``Appraisal`` и мета-параметры оценки; сознание —
``MetaModel`` и диспетчер. Модуль чистый (stdlib + cognition + domain).

[en] Demo scenario "Unknown predator and deceptive maneuver" (focus: cognitive
flexibility). Reflexes/instincts run the real skills; emotions use the Appraisal
contract; consciousness uses MetaModel and the dispatcher. Pure module.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from agi_evolution.cognition.reflexes.skill import ReflexSkill
from agi_evolution.cognition.instincts.skill import InstinctSkill
from agi_evolution.cognition.emotions.skill import EMOTION_APPRAISAL_META, Appraisal
from agi_evolution.cognition.consciousness.metamodel import MetaModel
from agi_evolution.cognition.consciousness.dispatcher import build_default_dispatcher
from agi_evolution.cognition.consciousness.principle import RuleBasedPrinciple
from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.values.action import Perception
from agi_evolution.domain.values.consciousness import Signal, SituationModel

DEMO_TASK = "Добыть редкий ресурс на территории, охраняемой более сильным противником"

LEVELS = ("reflex", "instinct", "emotion", "thinking", "consciousness")

_SOUND_REFLEX = {
    "id": "rf-loud-sound-freeze",
    "signal_type": "loud_sound",
    "signal_threshold": 0.40,
    "action": "wait",
    "priority": 1.5,
}
_SEEN_REFLEX = {
    "id": "rf-visible-predator-flee",
    "signal_type": "predator_seen",
    "signal_threshold": 0.50,
    "action": "flee",
    "priority": 1.7,
}
_GUARD_INSTINCT = {
    "id": "in-guarded-territory-hide",
    "conditions": [
        {"signal": "in_danger_zone", "op": ">", "value": 0.5, "weight": 1.0},
        {"signal": "fear", "op": ">", "value": 0.5, "weight": 1.0},
    ],
    "action": "hide",
    "target_key": "cover_position",
    "priority": 1.4,
    "latency_ms": 0.4,
    "min_score": 0.5,
}


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


@dataclass(frozen=True)
class Arena:
    """[ru] Арена: охраняемая территория, ресурс, укрытия, зона обзора."""
    """[en] Arena: guarded territory, resource, covers and the vision sector."""

    width: int = 12
    height: int = 10
    territory: Tuple[float, float, float, float] = (3.0, 2.0, 9.0, 8.0)  # x0,z0,x1,z1
    resource: Tuple[float, float] = (8.0, 7.0)
    covers: Tuple[Tuple[float, float], ...] = ((4.0, 3.0), (6.0, 6.0), (2.0, 6.0))
    stone_start: Tuple[float, float] = (2.0, 4.0)
    agent_start: Tuple[float, float] = (0.0, 1.0)
    predator_start: Tuple[float, float] = (3.0, 2.0)
    vision_range: float = 5.0
    half_angle: float = 45.0
    cover_radius: float = 0.75

    def in_territory(self, x: float, z: float) -> bool:
        x0, z0, x1, z1 = self.territory
        return x0 <= x <= x1 and z0 <= z <= z1

    def hidden_by_cover(self, x: float, z: float) -> bool:
        return any(math.hypot(x - cx, z - cz) <= self.cover_radius for cx, cz in self.covers)

    def in_sector(self, predator: Tuple[float, float], heading_deg: float,
                  agent: Tuple[float, float]) -> bool:
        if self.hidden_by_cover(*agent):
            return False
        dx, dz = agent[0] - predator[0], agent[1] - predator[1]
        distance = math.hypot(dx, dz)
        if distance > self.vision_range or distance < 1e-6:
            return distance < 1e-6
        to_agent = math.degrees(math.atan2(dz, dx)) % 360.0
        diff = abs((to_agent - heading_deg + 180.0) % 360.0 - 180.0)
        return diff <= self.half_angle

    def to_dict(self) -> Dict[str, Any]:
        return {
            "width": self.width, "height": self.height, "territory": list(self.territory),
            "resource": list(self.resource), "covers": [list(c) for c in self.covers],
            "vision_range": self.vision_range, "half_angle": self.half_angle,
            "predator_start": list(self.predator_start), "agent_start": list(self.agent_start),
        }


@dataclass
class Beat:
    """[ru] Один кадр сюжета: уровень, состояние и принятое решение."""
    """[en] One story beat: level, state and the decision taken."""

    index: int
    level: str
    title: str
    note: str
    agent: Tuple[float, float]
    predator: Tuple[float, float]
    heading: float
    seen: bool
    health: float
    fear: float
    curiosity: float
    risk_appetite: float
    distractor: bool = False
    proposal: Optional[Dict[str, Any]] = None
    knowledge: str = ""
    verdict: str = ""
    model: Optional[Dict[str, str]] = None
    dispatcher: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "index": self.index, "level": self.level, "title": self.title, "note": self.note,
            "agent": [round(self.agent[0], 3), round(self.agent[1], 3)],
            "predator": [round(self.predator[0], 3), round(self.predator[1], 3)],
            "heading": round(self.heading, 1), "seen": self.seen, "health": round(self.health, 2),
            "fear": round(self.fear, 4), "curiosity": round(self.curiosity, 4),
            "risk_appetite": round(self.risk_appetite, 4), "distractor": self.distractor,
            "proposal": self.proposal, "knowledge": self.knowledge, "verdict": self.verdict,
            "model": self.model, "dispatcher": self.dispatcher,
        }


@dataclass
class DemoRun:
    arena: Arena
    beats: List[Beat] = field(default_factory=list)
    rules: List[str] = field(default_factory=list)
    summary: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task": DEMO_TASK, "arena": self.arena.to_dict(),
            "beats": [beat.to_dict() for beat in self.beats],
            "rules": list(self.rules), "summary": dict(self.summary),
        }


def _proposal_dict(proposal: Any) -> Optional[Dict[str, Any]]:
    if proposal is None:
        return None
    return {
        "level": proposal.level, "action": proposal.action.kind,
        "priority": round(float(proposal.priority), 4),
        "confidence": round(float(proposal.confidence), 4),
        "rule_id": proposal.rule_id, "score": round(float(proposal.score()), 4),
    }


class PredatorDeceptionDemo:
    """[ru] Сценарий «Неизвестный хищник и обманный манёвр»."""
    """[en] The "unknown predator and deceptive maneuver" scenario."""

    def __init__(self, arena: Optional[Arena] = None) -> None:
        self.arena = arena or Arena()
        genome = BotGenome.default()
        self.reflex = ReflexSkill({"skill_id": "sk-reflex", "rules": [_SOUND_REFLEX, _SEEN_REFLEX]}, genome)
        self.instinct = InstinctSkill(
            {"skill_id": "sk-instinct", "patterns": [_GUARD_INSTINCT]}, genome
        )
        self.metamodel = MetaModel(bot_id="scout")
        self.principle = RuleBasedPrinciple()

    # ------------------------------------------------------------------ helpers
    def _perception(self, agent: Tuple[float, float], predator: Tuple[float, float],
                    heading: float, seen: bool, loud_sound: float, fear: float,
                    curiosity: float, cover_position: Tuple[float, float]) -> Perception:
        return Perception({
            "loud_sound": loud_sound,
            "predator_seen": 1.0 if seen else 0.0,
            "predator_vision": 1.0 if seen else 0.0,
            "in_danger_zone": 1.0 if self.arena.in_territory(*agent) else 0.0,
            "fear": fear,
            "curiosity": curiosity,
            "threat": 1.0 if seen else 0.0,
            "context": {"cover_position": cover_position, "resource_position": self.arena.resource,
                        "predator_position": predator, "sound_position": (2.0, 6.0)},
        })

    # --------------------------------------------------------------------- run
    def run(self) -> DemoRun:
        run = DemoRun(arena=self.arena)
        beats = run.beats
        arena = self.arena
        health = 100.0
        fear = 0.0
        curiosity = 0.0
        stone = arena.stone_start

        # [ru] Траектория патруля (позиция хищника и курс в градусах), по кадрам.
        patrol: Sequence[Tuple[Tuple[float, float], float, float]] = (
            ((3.0, 2.0), 0.0, 0.0),    # star    отправился на восток, шаг тихий
            ((6.0, 2.0), 0.0, 0.7),    # 1 step  приближение агента, звук шагов
            ((7.0, 2.0), 0.0, 0.9),    # 2 step  резкий звук -> замирание
            ((6.0, 4.0), 180.0, 0.3),  # 3 step  поворот на юг, контакт взглядом -> бегство
            ((4.0, 4.0), 180.0, 0.4),  # 4 step  патруль рядом, агент в укрытии
            ((2.0, 6.0), 225.0, 0.2),  # 5 step  пошёл на звук отвлекающего броска
            ((3.0, 2.0), 0.0, 0.6),    # 6 step  вернулся (разворот!), модель не сработала
            ((9.0, 2.0), 0.0, 0.3),    # 7 step  уходит на восток
            ((9.0, 2.0), 0.0, 0.2),    # 8 step  далеко, путь свободен
        )

        def add(level: str, title: str, note: str, agent: Tuple[float, float], step_index: int,
                *, fear_delta: float = 0.0, curiosity_delta: float = 0.0, distractor: bool = False,
                proposal: Optional[Dict[str, Any]] = None, knowledge: str = "", verdict: str = "",
                model: Optional[Dict[str, str]] = None, dispatcher: Optional[Dict[str, Any]] = None) -> Beat:
            nonlocal fear, curiosity
            predator, heading, loud = patrol[step_index]
            seen = arena.in_sector(predator, heading, agent)
            fear = round(_clamp(fear + fear_delta), 4)
            curiosity = round(_clamp(curiosity + curiosity_delta), 4)
            beat = Beat(
                index=len(beats), level=level, title=title, note=note,
                agent=agent, predator=predator, heading=heading, seen=seen,
                health=health, fear=fear, curiosity=curiosity,
                risk_appetite=round(_clamp(1.0 - fear), 4), distractor=distractor,
                proposal=proposal, knowledge=knowledge, verdict=verdict, model=model,
                dispatcher=dispatcher,
            )
            beats.append(beat)
            return beat

        # 0. Наблюдение из укрытия, постановка задачи (мышление).
        add("thinking", "Наблюдение и задача",
            "Задача: добыть редкий ресурс на охраняемой территории. Хищник сильнее и патрулирует зону.",
            arena.agent_start, 0)

        # 1. Инстинкт: подход к границе; обнаружен редкий объект -> любопытство.
        add("instinct", "Инстинкт: подход и интерес",
            "Агент подходит к границе территории; редкий ресурс повышает любопытство.",
            (2.0, 3.0), 1, curiosity_delta=0.55)

        # 2. Рефлекс: резкий звук шагов -> замирание (реальный ReflexSkill).
        rp = self._perception((2.0, 3.0), patrol[2][0], patrol[2][1], False, patrol[2][2],
                              fear, curiosity, arena.covers[0])
        proposal = self.reflex.propose(rp, mind=None)
        add("reflex", "Рефлекс: резкий звук шагов",
            "Внезапный звук превышает порог → мгновенное замирание, до всякого анализа.",
            (2.0, 3.0), 2, fear_delta=0.15, proposal=_proposal_dict(proposal))

        # 3. Рефлекс: прямой визуальный контакт -> бегство.
        agent_seen = (3.5, 4.0)
        rp = self._perception(agent_seen, patrol[3][0], patrol[3][1], True, patrol[3][2],
                              fear, curiosity, arena.covers[0])
        proposal = self.reflex.propose(rp, mind=None)
        add("reflex", "Рефлекс: прямой визуальный контакт",
            "Агент попал в сектор обзора → рефлекс бегства (без анализа последствий).",
            agent_seen, 3, fear_delta=0.25, proposal=_proposal_dict(proposal))

        # 4. Инстинкт: уход в укрытие при накопленном страхе (реальный InstinctSkill).
        cover = arena.covers[0]
        ip = self._perception(cover, patrol[4][0], patrol[4][1], False, patrol[4][2],
                              fear, curiosity, cover)
        proposal = self.instinct.propose(ip, mind=None)
        add("instinct", "Инстинкт: скрыться в укрытии",
            "Комплекс «территория + страх» выбирает поведенческий алгоритм — укрытие.",
            cover, 4, fear_delta=0.20, proposal=_proposal_dict(proposal))

        # 5. Эмоции: страх накоплен, склонность к риску падает; азарт от нового объекта.
        fear_now = round(_clamp(fear + 0.10), 4)
        dominant = "страх" if fear_now >= curiosity else "интерес"
        appraisal = Appraisal(
            emotion=dominant, intensity=round(max(fear_now, curiosity), 4),
            valence=EMOTION_APPRAISAL_META["страх"]["valence"] if dominant == "страх"
            else EMOTION_APPRAISAL_META["интерес"]["valence"],
            arousal=EMOTION_APPRAISAL_META["страх"]["arousal"] if dominant == "страх"
            else EMOTION_APPRAISAL_META["интерес"]["arousal"],
            cause="долгое пребывание в опасной зоне и обнаружение редкого ресурса",
        )
        add("emotion", "Эмоции: страх против азарта",
            "Накопленный страх снижает склонность к риску; любопытство к ресурсу тянет вперёд.",
            cover, 4, fear_delta=0.10,
            proposal={"level": "emotion", "action": "investigate", "priority": 1.0,
                      "confidence": round(curiosity, 4), "rule_id": f"emotion:{appraisal.emotion}",
                      "score": round(curiosity, 4)})

        # 6. Мышление: выявление закономерности патруля и отвлекающий фактор.
        stone = (2.0, 6.0)  # бросок в сторону от ресурса, к укрытию у звука
        add("thinking", "Мышление: закономерность и отвлекатель",
            "По шагам патруля выявлен маршрут и период; брошен предмет в сторону — "
            "спровоцировать реакцию хищника и освободить проход.",
            (5.0, 5.0), 5, distractor=True,
            proposal={"level": "thinking", "action": "throw_object", "priority": 1.3,
                      "confidence": 0.82, "rule_id": "thinking:patrol_exploit", "score": 1.07})

        # 7. Сознание: осознание себя как объекта наблюдения; отказ от импульсивного бегства.
        dispatcher = build_default_dispatcher()
        deliberation = dispatcher.run(DEMO_TASK, [
            Signal(id="threat", modality="threat", value=1.0 if arena.in_sector(patrol[6][0], patrol[6][1], (6.0, 6.0)) else 0.0),
            Signal(id="novelty", modality="novelty", value=curiosity),
        ])
        come_back = arena.in_sector(patrol[6][0], patrol[6][1], (6.0, 6.0))
        add("consciousness", "Сознание: я — объект наблюдения",
            "Агент учитывает сектор обзора: пока он скрыт укрытием, хищник его не видит. "
            "Вместо импульсивного бегства выбрано скрытное выжидание.",
            (6.0, 6.0), 6,
            proposal={"level": "consciousness", "action": "wait", "priority": 1.2,
                      "confidence": 0.8, "rule_id": "consciousness:observed_and_wait",
                      "score": 1.0},
            verdict="допустимо",
            dispatcher={"authorized": deliberation.authorized, "variants": len(deliberation.variants),
                        "allowed": sum(1 for v in deliberation.verdicts if v.allowed),
                        "best": deliberation.best_variant.description if deliberation.best_variant else None})

        # 8. Сознание: старая гипотеза не сработала -> корректировка модели мира.
        self.metamodel.world.learn_causal_rule("predator", "wait_while_unseen", "not_detected", 0.9)
        self.metamodel.world.learn_causal_rule("predator", "sound_distraction", "leaves_route", 0.85)
        self.metamodel.self_model.add_goal("добыть редкий ресурс скрытно", priority=0.9, source="principle")
        self.metamodel.self_model.identity.setdefault("traits", []).append("гибко меняет модель врага")
        self.metamodel.reflect(event="патруль хищника", action="выждать скрытно",
                               consequences="старая гипотеза о периоде не подтвердилась, модель обновлена",
                               success=True, reward=0.4)
        knowledge = ("хищник видит только в секторе обзора и реагирует на звук: "
                     "отвлекающий бросок уводит его с маршрута; старая гипотеза о периоде патруля неверна")
        old_model = {"old": "патруль линейный, период ~4", "new": "патруль с разворотом; период ~2"}
        add("consciousness", "Сознание: корректировка модели мира",
            "Наблюдение опровергло прежнюю гипотезу (хищник развернулся раньше) — модель патруля обновлена.",
            (6.0, 6.0), 6, model=old_model, verdict="допустимо", knowledge=knowledge)

        # 9. Развязка: ресурс добыт скрытно; знание зафиксировано.
        health = 100.0
        add("consciousness", "Развязка: ресурс добыт",
            "Под прикрытием укрытий и отвлекающего манёвра агент добыл редкий ресурс и зафиксировал новое знание.",
            arena.resource, 8, knowledge=knowledge)

        run.rules = [
            "loud_sound > 0.40 -> wait (замирание, рефлекс)",
            "predator_seen > 0.50 -> flee (рефлекс)",
            "in_territory и fear > 0.50 -> hide (инстинкт)",
            "predator в секторе обзора -> агент видим (модель себя как объекта наблюдения)",
            "старая гипотеза о периоде патруля опровергнута -> модель мира обновлена",
        ]
        run.summary = {
            "beats": len(beats),
            "resource_collected": True,
            "final_fear": round(fear, 4),
            "final_risk_appetite": round(_clamp(1.0 - fear), 4),
            "knowledge": knowledge,
            "experiences": len(self.metamodel.self_model.experiences),
            "world_causal_rules": sum(len(v) for v in self.metamodel.world.causal_rules.values()),
        }
        return run


def run_demo() -> DemoRun:
    return PredatorDeceptionDemo().run()


__all__ = ["DEMO_TASK", "LEVELS", "Arena", "Beat", "DemoRun", "PredatorDeceptionDemo", "run_demo"]
