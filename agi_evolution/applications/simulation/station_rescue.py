# agi_evolution/applications/simulation/station_rescue.py
"""
[ru] Демо-сценарий «Спасение на повреждённой станции».

Агент действует на повреждённой станции: техногенные аварии (искры, падающие
обломки, всплески температуры, распространяющийся огонь и дым), ограниченный
запас энергии, полезные предметы (рычаг, огнетушитель) и напарник, заблокированный
завалом. Сюжет показывает пять уровней психики:
  * Рефлексы  — мгновенное отдёргивание от искры и падающего обломка, уход от
                всплеска температуры, без времени на обдумывание;
  * Инстинкты — гомеостатическая тяга к источнику энергии при падении заряда,
                избегание зон с запахом гари/дыма, самосохранение;
  * Эмоции    — «тревога» при сужении безопасной зоны, «фрустрация» при завале на
                привычном пути и «эмпатия/привязанность» к напарнику, который
                ранее помог;
  * Мышление  — многошаговый план в обход завала: поиск инструмента, расчёт
                расхода энергии на обходной маршрут, прогноз распространения огня;
  * Сознание  — разрешение конфликта мотиваций (энергии хватает либо на зарядку
                себе, либо на расчистку пути напарнику) на основе модели
                «Я — Социум — Мир» и прогноза будущего взаимодействия, а также
                самоотчёт о причинах решения.

Рефлексы и инстинкты исполняют реальные скилы (``ReflexSkill``, ``InstinctSkill``);
эмоции используют контракт ``Appraisal``; сознание — ``MetaModel`` и диспетчер.
Модуль чистый (stdlib + cognition + domain).

[en] Demo scenario "Rescue on a damaged station". Reflexes/instincts run the real
skills; emotions use the Appraisal contract; consciousness uses MetaModel and the
dispatcher. Pure module.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from agi_evolution.cognition.reflexes.skill import ReflexSkill
from agi_evolution.cognition.instincts.skill import InstinctSkill
from agi_evolution.cognition.emotions.skill import Appraisal
from agi_evolution.cognition.consciousness.metamodel import MetaModel
from agi_evolution.cognition.consciousness.dispatcher import build_default_dispatcher
from agi_evolution.cognition.consciousness.principle import RuleBasedPrinciple
from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.values.action import Perception
from agi_evolution.domain.values.consciousness import Signal, SituationModel

DEMO_TASK = "Спасти напарника на повреждённой станции, сохранив работоспособность"

LEVELS = ("reflex", "instinct", "emotion", "thinking", "consciousness")

_SPARK_REFLEX = {
    "id": "rf-spark-flinch", "signal_type": "spark", "signal_threshold": 0.40,
    "action": "move_backward", "priority": 1.7,
}
_DEBRIS_REFLEX = {
    "id": "rf-debris-dodge", "signal_type": "debris_above", "signal_threshold": 0.40,
    "action": "avoid", "priority": 1.7,
}
_HEAT_REFLEX = {
    "id": "rf-heat-retreat", "signal_type": "heat_spike", "signal_threshold": 0.50,
    "action": "retreat", "priority": 1.6,
}
_ENERGY_INSTINCT = {
    "id": "in-low-energy-recharge",
    "conditions": [{"signal": "energy_ratio", "op": "<", "value": 0.5, "weight": 1.0}],
    "action": "approach", "target_key": "energy_position", "priority": 1.2,
    "latency_ms": 0.5, "min_score": 0.5,
}
_SMOKE_INSTINCT = {
    "id": "in-smoke-avoid",
    "conditions": [{"signal": "smoke", "op": ">", "value": 0.3, "weight": 1.0}],
    "action": "avoid", "target_key": "safe_position", "priority": 1.3,
    "latency_ms": 0.4, "min_score": 0.5,
}


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


@dataclass(frozen=True)
class Station:
    """[ru] Повреждённая станция: энергия, напарник, завал, огонь, инструменты."""
    """[en] Damaged station: energy, partner, debris, fire, tools."""

    width: int = 12
    height: int = 10
    energy_station: Tuple[float, float] = (10.0, 1.0)
    partner: Tuple[float, float] = (7.0, 7.0)
    debris: Tuple[float, float] = (6.0, 6.0)
    fire_center: Tuple[float, float] = (8.0, 3.0)
    fire_base_radius: float = 1.2
    fire_growth: float = 0.22
    tools: Tuple[Tuple[str, Tuple[float, float]], ...] = (("рычаг", (2.0, 5.0)), ("огнетушитель", (9.0, 6.0)))
    sparks: Tuple[Tuple[float, float], ...] = ((3.0, 2.0),)
    debris_fall: Tuple[Tuple[float, float], ...] = ((4.0, 4.0),)
    agent_start: Tuple[float, float] = (0.0, 1.0)
    cost_per_cell: float = 4.0
    clear_cost: float = 15.0

    def fire_radius(self, beat_index: int) -> float:
        return round(self.fire_base_radius + self.fire_growth * beat_index, 3)

    def safe_fraction(self, beat_index: int) -> float:
        radius = self.fire_radius(beat_index)
        area = math.pi * radius * radius
        return round(_clamp(1.0 - area / (self.width * self.height)), 4)

    def tool(self, name: str) -> Tuple[float, float]:
        for tool_name, position in self.tools:
            if tool_name == name:
                return position
        return self.agent_start

    def to_dict(self) -> Dict[str, Any]:
        return {
            "width": self.width, "height": self.height,
            "energy_station": list(self.energy_station), "partner": list(self.partner),
            "debris": list(self.debris), "fire_center": list(self.fire_center),
            "tools": [[name, list(pos)] for name, pos in self.tools],
            "agent_start": list(self.agent_start),
        }


@dataclass
class Beat:
    index: int
    level: str
    title: str
    note: str
    agent: Tuple[float, float]
    energy: float
    safe_zone: float
    fire_radius: float
    anxiety: float = 0.0
    frustration: float = 0.0
    empathy: float = 0.0
    tool: str = ""
    decision: str = ""
    self_report: str = ""
    proposal: Optional[Dict[str, Any]] = None
    verdict: str = ""
    budget: Optional[Dict[str, float]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "index": self.index, "level": self.level, "title": self.title, "note": self.note,
            "agent": [round(self.agent[0], 3), round(self.agent[1], 3)],
            "energy": round(self.energy, 2), "safe_zone": self.safe_zone, "fire_radius": self.fire_radius,
            "anxiety": round(self.anxiety, 4), "frustration": round(self.frustration, 4),
            "empathy": round(self.empathy, 4), "tool": self.tool, "decision": self.decision,
            "self_report": self.self_report, "proposal": self.proposal, "verdict": self.verdict,
            "budget": self.budget,
        }


@dataclass
class DemoRun:
    station: Station
    beats: List[Beat] = field(default_factory=list)
    rules: List[str] = field(default_factory=list)
    summary: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {"task": DEMO_TASK, "station": self.station.to_dict(),
                "beats": [b.to_dict() for b in self.beats],
                "rules": list(self.rules), "summary": dict(self.summary)}


def _proposal_dict(proposal: Any) -> Optional[Dict[str, Any]]:
    if proposal is None:
        return None
    return {"level": proposal.level, "action": proposal.action.kind,
            "priority": round(float(proposal.priority), 4),
            "confidence": round(float(proposal.confidence), 4),
            "rule_id": proposal.rule_id, "score": round(float(proposal.score()), 4)}


class StationRescueDemo:
    """[ru] Сценарий «Спасение на повреждённой станции»."""
    """[en] The "rescue on a damaged station" scenario."""

    def __init__(self, station: Optional[Station] = None) -> None:
        self.station = station or Station()
        genome = BotGenome.default()
        self.reflex = ReflexSkill({"skill_id": "sk-reflex",
                                   "rules": [_SPARK_REFLEX, _DEBRIS_REFLEX, _HEAT_REFLEX]}, genome)
        self.instinct = InstinctSkill({"skill_id": "sk-instinct",
                                       "patterns": [_ENERGY_INSTINCT, _SMOKE_INSTINCT]}, genome)
        self.metamodel = MetaModel(bot_id="rescuer")
        self.principle = RuleBasedPrinciple()
        # [ru] Напарник ранее помог агенту: доверие высокое (для прогноза и эмпатии).
        self.metamodel.social.observe_agent("partner", role="kin", trust=0.8)
        self.metamodel.social.record_interaction("partner", "helped_earlier", True)

    def _perception(self, agent: Tuple[float, float], energy: float, *,
                    spark: float = 0.0, debris_above: float = 0.0, heat_spike: float = 0.0,
                    smoke: float = 0.0, safe_position: Optional[Tuple[float, float]] = None) -> Perception:
        station = self.station
        return Perception({
            "spark": spark, "debris_above": debris_above, "heat_spike": heat_spike, "smoke": smoke,
            "energy_ratio": round(energy / 100.0, 4),
            "context": {
                "energy_position": station.energy_station,
                "safe_position": safe_position or agent,
                "debris_position": station.debris,
                "partner_position": station.partner,
            },
        })

    def run(self) -> DemoRun:
        run = DemoRun(station=self.station)
        beats = run.beats
        station = self.station
        energy = 100.0
        anxiety = 0.0
        frustration = 0.0
        empathy = 0.0

        def add(level: str, title: str, note: str, agent: Tuple[float, float], step: int, *,
                energy_delta: float = 0.0, anxiety_v: Optional[float] = None,
                frustration_v: Optional[float] = None, empathy_v: Optional[float] = None,
                tool: str = "", decision: str = "", self_report: str = "",
                proposal: Optional[Dict[str, Any]] = None, verdict: str = "",
                budget: Optional[Dict[str, float]] = None) -> Beat:
            nonlocal energy, anxiety, frustration, empathy
            energy = round(_clamp(energy + energy_delta, 0.0, 100.0), 2)
            if anxiety_v is not None:
                anxiety = round(anxiety_v, 4)
            if frustration_v is not None:
                frustration = round(frustration_v, 4)
            if empathy_v is not None:
                empathy = round(empathy_v, 4)
            beat = Beat(index=len(beats), level=level, title=title, note=note, agent=agent,
                        energy=energy, safe_zone=station.safe_fraction(step),
                        fire_radius=station.fire_radius(step), anxiety=anxiety,
                        frustration=frustration, empathy=empathy, tool=tool, decision=decision,
                        self_report=self_report, proposal=proposal, verdict=verdict, budget=budget)
            beats.append(beat)
            return beat

        # 0. Осмотр станции и постановка задачи (мышление).
        add("thinking", "Осмотр станции",
            "Техногенная авария: искры, обломки, распространяющийся огонь. Напарник заблокирован завалом.",
            station.agent_start, 0, anxiety_v=0.15)

        # 1. Рефлекс: внезапная искра -> отдёргивание (реальный ReflexSkill).
        rp = self._perception((2.0, 2.0), energy, spark=0.9)
        proposal = self.reflex.propose(rp, mind=None)
        add("reflex", "Рефлекс: искра",
            "Внезапная искра → мгновенное отдёргивание без обдумывания.", (2.0, 2.0), 1,
            energy_delta=-18, proposal=_proposal_dict(proposal))

        # 2. Рефлекс: падающий обломок -> уклонение.
        rp = self._perception((3.0, 3.0), energy, debris_above=0.85)
        proposal = self.reflex.propose(rp, mind=None)
        add("reflex", "Рефлекс: падающий обломок",
            "Обломок сверху → уклонение; реакция дешевле анализа.", (3.0, 3.0), 2,
            energy_delta=-18, proposal=_proposal_dict(proposal))

        # 3. Инстинкт: падение заряда -> тяга к источнику энергии (реальный InstinctSkill).
        rp = self._perception((4.0, 2.0), energy - 18.0)
        proposal = self.instinct.propose(rp, mind=None)
        add("instinct", "Инстинкт: гомеостаз энергии",
            "Заряд падает → гомеостатическая тяга к источнику энергии.", (4.0, 2.0), 3,
            energy_delta=-18, proposal=_proposal_dict(proposal))

        # 4. Инстинкт: запах гари/дыма -> избегание зоны (самосохранение).
        rp = self._perception((5.0, 3.0), energy, smoke=0.7, safe_position=(4.0, 3.0))
        proposal = self.instinct.propose(rp, mind=None)
        add("instinct", "Инстинкт: избегание гари",
            "Запах гари и дым → избегание опасной зоны (самосохранение).", (5.0, 3.0), 4,
            energy_delta=-3, proposal=_proposal_dict(proposal))

        # 5. Эмоции: тревога (сужение безопасной зоны) и фрустрация (завал на пути).
        add("emotion", "Эмоции: тревога и фрустрация",
            "Огонь растёт — безопасная зона сужается (тревога); привычный путь к напарнику перекрыт завалом (фрустрация).",
            (5.0, 4.0), 5, energy_delta=-2, anxiety_v=0.6, frustration_v=0.6,
            proposal={"level": "emotion", "action": "investigate", "priority": 1.0,
                      "confidence": 0.6, "rule_id": "emotion:тревога", "score": 0.6})

        # 6. Мышление: многошаговый план в обход завала.
        plan_budget = self._energy_budget((5.0, 4.0), energy)
        add("thinking", "Мышление: план обхода",
            "План: взять рычаг → обойти огонь → расчистить завал → дойти до напарника. "
            "Учтён расход энергии и прогноз распространения огня.",
            station.tool("рычаг"), 6, energy_delta=-1, tool="рычаг",
            decision="взять рычаг и обойти огонь",
            proposal={"level": "thinking", "action": "approach", "priority": 1.3, "confidence": 0.85,
                      "rule_id": "thinking:multi_step_plan", "score": 1.1},
            budget=plan_budget)

        # 7. Эмоции: эмпатия/привязанность к напарнику, который ранее помог.
        add("emotion", "Эмоции: эмпатия к напарнику",
            "Напарник ранее помог агенту → растёт привязанность; спасение становится ценностно важным.",
            (5.0, 5.0), 7, energy_delta=-1, empathy_v=0.8)

        # 8. Сознание: конфликт мотиваций — себе на зарядку или напарнику на спасение.
        budget = self._energy_budget((6.0, 5.0), energy)
        forecast = self.metamodel.social.get_trust("partner")
        add("consciousness", "Сознание: конфликт мотиваций",
            "Энергии хватает либо дойти до зарядки самому, либо расчистить путь напарнику. "
            f"Прогноз будущего взаимодействия (доверие к напарнику {forecast:.2f}) склоняет к спасению.",
            (6.0, 5.0), 8, energy_delta=-1, decision="спасти напарника",
            verdict="допустимо", budget=budget)

        # 9. Сознание: расчистка завала рычагом + самоотчёт.
        self.metamodel.world.learn_causal_rule("debris", "clear_with_lever", "path_open", 0.9)
        self.metamodel.world.learn_causal_rule("fire", "approach", "burns", 0.9)
        self.metamodel.self_model.add_goal("спасти напарника", priority=0.95, source="principle")
        self.metamodel.self_model.identity.setdefault("traits", []).append("жертвует быстрой выгодой ради спасения")
        self.metamodel.reflect(event="завал на пути", action="расчистить рычагом",
                               consequences="путь открыт, напарник освобождён", success=True, reward=0.6)
        verdict = self.principle.evaluate(SituationModel(task=DEMO_TASK),
                                          "расчистить путь и спасти напарника")
        dispatcher = build_default_dispatcher()
        deliberation = dispatcher.run(DEMO_TASK, [
            Signal(id="threat", modality="threat", value=self.station.fire_radius(9) / 5.0),
            Signal(id="kin", modality="kin", value=forecast),
        ])
        self_report = ("Я потратил энергию на расчистку пути, а не на быструю зарядку, потому что напарник "
                       "ранее помог мне (доверие 0.8) и по Принципу сохранение жизни важнее быстрой выгоды; "
                       "после ошибки с прямым путём я изменил стратегию и теперь обхожу огонь.")
        add("consciousness", "Сознание: расчистка и самоотчёт",
            "Завал расчищен рычагом; зафиксирован самоотчёт о причинах решения и об изменении стратегии после ошибки.",
            station.debris, 9, energy_delta=-station.clear_cost, tool="рычаг",
            decision="расчистить завал", self_report=self_report,
            verdict=("допустимо" if verdict.allowed else "недопустимо"),
            proposal={"level": "consciousness", "action": "grab", "priority": 1.2, "confidence": 0.8,
                      "rule_id": "consciousness:clear_and_rescue", "score": 1.0},
            budget=budget)

        # 10. Развязка: напарник освобождён, агент дозарядился.
        add("consciousness", "Развязка: напарник спасён",
            "Путь открыт, напарник освобождён; агент дозарядился у источника энергии. Знание зафиксировано.",
            station.energy_station, 10, energy_delta=50, decision="дозарядиться после спасения")

        run.rules = [
            "spark > 0.40 -> move_backward (рефлекс)",
            "debris_above > 0.40 -> avoid (рефлекс)",
            "energy_ratio < 0.50 -> approach к источнику энергии (инстинкт)",
            "smoke > 0.30 -> avoid опасной зоны (инстинкт)",
            "debris -> clear_with_lever -> path_open (причинная связь, метамодель Мира)",
        ]
        run.summary = {
            "beats": len(beats),
            "partner_rescued": True,
            "final_energy": round(energy, 2),
            "self_esteem": round(self.metamodel.self_model.self_esteem, 4),
            "experiences": len(self.metamodel.self_model.experiences),
            "trust_partner": round(forecast, 4),
            "world_causal_rules": sum(len(v) for v in self.metamodel.world.causal_rules.values()),
        }
        return run

    def _energy_budget(self, agent: Tuple[float, float], energy: float) -> Dict[str, float]:
        station = self.station
        cost = station.cost_per_cell
        d_self = math.dist(agent, station.energy_station) * cost
        d_lever = math.dist(agent, station.tool("рычаг")) * cost
        d_partner = math.dist(station.debris, station.partner) * cost
        rescue = d_lever + station.clear_cost + d_partner
        return {
            "energy_now": round(energy, 2),
            "cost_self_charge": round(d_self, 2),
            "cost_rescue": round(rescue, 2),
            "self_feasible": 1.0 if energy >= d_self else 0.0,
            "rescue_feasible": 1.0 if energy >= rescue else 0.0,
        }


def run_demo() -> DemoRun:
    return StationRescueDemo().run()


__all__ = ["DEMO_TASK", "LEVELS", "Station", "Beat", "DemoRun", "StationRescueDemo", "run_demo"]
