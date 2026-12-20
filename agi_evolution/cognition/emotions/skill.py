# agi_evolution/cognition/emotions/skill.py
"""
[ru] Эмоциональный скил: функциональная оценка события и модуляция приоритетов.
[en] Emotion skill: functional event appraisal and priority modulation.

This is a functional control model, not a claim of subjective experience.
It maps perceived events to appraisal signals (fear/joy/empathy/...), boosts
relevant action proposals and may add an expressive action.

When the genome carries a trained ``EmotionPredictor`` and/or the skill receives
an ``EmotionBigraph``, appraisal uses the predictor (situation + current
emotional state) and actions following the emotional reaction are taken from
the graph's emotion -> action-event links. The keyword rules stay as a
functional fallback for genomes without a trained predictor.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from agi_evolution.domain.entities.emotion_predictor import EmotionPredictor
from agi_evolution.domain.values.action import Action, Perception, Proposal
from agi_evolution.cognition.base import Skill


@dataclass
class Appraisal:
    emotion: str
    intensity: float
    valence: float
    arousal: float
    cause: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "emotion": self.emotion,
            "intensity": round(self.intensity, 4),
            "valence": self.valence,
            "arousal": self.arousal,
            "cause": self.cause,
        }


# [ru] Соответствие канонических английских ярлыков старым правилам и русским
#      ЭР двудольного графа. Нужно и для действий графа, и для текущего
#      эмоционального состояния на входе предиктора.
# [en] Mapping between canonical English rule labels and the Russian ER labels
#      of the bipartite graph; used for graph actions and predictor state.
LABEL_ALIASES: Dict[str, str] = {
    "fear": "страх",
    "joy": "радость",
    "empathy": "жалость",
    "pity": "жалость",
    "sympathy": "сочувствие",
    "anger": "гнев",
    "surprise": "удивление",
    "trust": "доверие",
}

# [ru] Мета-параметры оценки для русских ЭР из графа.
# [en] Appraisal metadata for Russian ER labels from the graph.
EMOTION_APPRAISAL_META: Dict[str, Dict[str, Any]] = {
    "жалость": {
        "intensity": 0.85,
        "valence": -0.2,
        "arousal": 0.5,
        "boost": ["share_food", "approach", "vocalize"],
    },
    "сочувствие": {
        "intensity": 0.8,
        "valence": -0.1,
        "arousal": 0.45,
        "boost": ["share_food", "approach", "vocalize"],
    },
    "страх": {
        "intensity": 0.9,
        "valence": -0.9,
        "arousal": 0.95,
        "boost": ["flee", "run_away", "avoid", "hide"],
    },
    "радость": {
        "intensity": 0.8,
        "valence": 0.85,
        "arousal": 0.65,
        "boost": ["vocalize", "approach", "explore"],
    },
    "скука": {
        "intensity": 0.35,
        "valence": -0.2,
        "arousal": 0.2,
        "boost": ["explore"],
    },
    "интерес": {
        "intensity": 0.75,
        "valence": 0.55,
        "arousal": 0.65,
        "boost": ["investigate", "explore", "approach"],
    },
    "веселье": {
        "intensity": 0.9,
        "valence": 0.9,
        "arousal": 0.85,
        "boost": ["vocalize", "approach"],
    },
}

DEFAULT_APPRAISAL_RULES = [
    {
        # [ru] Страх: хищник, угроза или огонь. Усиливает бегство и уход в
        #      укрытие — спрятаться не хуже, чем убегать.
        # [en] Fear: predator, danger or fire. Boosts fleeing and taking
        #      shelter — hiding is as good as running.
        "emotion": "fear",
        "keywords": [
            "хищник",
            "predator",
            "угроза",
            "опасность",
            "напал",
            "боль",
            "огонь",
            "костёр",
            "костер",
            "fire",
            "жар",
            "ожог",
        ],
        "intensity": 0.8,
        "valence": -0.8,
        "arousal": 0.9,
        "boost": ["flee", "run_away", "avoid", "hide"],
    },
    {
        # [ru] Жалость: раненый/ослабевший соплеменник нуждается в помощи.
        #      Функционально ведёт к share_food.
        # [en] Pity: an injured/weak kinsman needs help. Functionally leads to
        #      share_food.
        "emotion": "жалость",
        "keywords": [
            "ранен",
            "нуждается в помощи",
            "нужна помощь",
            "болен",
            "слаб",
            "соплеменник ранен",
        ],
        "intensity": 0.85,
        "valence": -0.2,
        "arousal": 0.5,
        "boost": ["share_food", "approach", "vocalize"],
    },
    {
        "emotion": "empathy",
        "keywords": ["страдает", "помощь"],
        "intensity": 0.75,
        "valence": -0.2,
        "arousal": 0.5,
        "boost": ["approach", "share_food", "vocalize"],
    },
    {
        "emotion": "joy",
        "keywords": ["радост", "весел", "еда", "food", "пища", "награда", "успех"],
        "intensity": 0.6,
        "valence": 0.8,
        "arousal": 0.5,
        "boost": ["grab", "approach", "explore"],
    },
    {
        "emotion": "anger",
        "keywords": ["блокир", "препятств", "стена", "атака", "удар"],
        "intensity": 0.6,
        "valence": -0.6,
        "arousal": 0.8,
        "boost": ["attack", "move_on"],
    },
    {
        "emotion": "surprise",
        "keywords": ["нов", "неизвест", "странн", "неожидан"],
        "intensity": 0.5,
        "valence": 0.0,
        "arousal": 0.7,
        "boost": ["investigate", "explore"],
    },
    {
        "emotion": "trust",
        "keywords": ["друг", "соплеменник", "союзник", "довер"],
        "intensity": 0.5,
        "valence": 0.6,
        "arousal": 0.3,
        "boost": ["approach", "share_food", "vocalize"],
    },
]


# [ru] Дистанция обмена пищей с соплеменником (см. UniverseConfig.share_range):
#      в пределах неё share_food срабатывает сразу, дальше — сначала подход.
# [en] Food-sharing distance with a kinsman (see UniverseConfig.share_range):
#      within it share_food fires at once, beyond it the bot approaches first.
SHARE_REACH = 1.5


class EmotionSkill(Skill):
    kind = "emotion"

    def __init__(self, spec, genome, **options):
        super().__init__(spec, genome, **options)
        self.rules: List[Dict[str, Any]] = list(
            self.hyperparams.get("rules") or DEFAULT_APPRAISAL_RULES
        )
        self.predictor: Optional[EmotionPredictor] = EmotionPredictor.from_dict(
            getattr(self.genome, "emotion_predictor", None)
        )
        self.emotion_graph = options.get("emotion_graph")
        if self.emotion_graph is None:
            knowledge = options.get("knowledge")
            self.emotion_graph = getattr(knowledge, "emotion_graph", None)
        self.current: Optional[Appraisal] = None
        self.history: List[Appraisal] = []

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _normalize(label: Any) -> str:
        return str(label or "").strip().lower()

    @classmethod
    def _graph_label(cls, emotion: str) -> str:
        normalized = cls._normalize(emotion)
        return LABEL_ALIASES.get(normalized, normalized)

    @classmethod
    def _same_emotion(cls, first: Any, second: Any) -> bool:
        a = cls._normalize(first)
        b = cls._normalize(second)
        if not a or not b:
            return False
        return a == b or cls._graph_label(a) == cls._graph_label(b)

    def _meta_for(self, emotion: str) -> Dict[str, Any]:
        label = self._graph_label(emotion)
        meta = EMOTION_APPRAISAL_META.get(label)
        if meta is None:
            meta = EMOTION_APPRAISAL_META.get(self._normalize(emotion))
        if meta is None:
            for rule in self.rules:
                if self._same_emotion(rule.get("emotion"), emotion):
                    meta = {
                        "intensity": rule.get("intensity", 0.5),
                        "valence": rule.get("valence", 0.0),
                        "arousal": rule.get("arousal", 0.5),
                        "boost": list(rule.get("boost", [])),
                    }
                    break
        return dict(meta or {"intensity": 0.5, "valence": 0.0, "arousal": 0.5, "boost": []})

    def _state_label(self) -> str:
        if self.current is None:
            return ""
        return self._graph_label(self.current.emotion)

    def _graph_actions(self, emotion: str) -> List[Dict[str, Any]]:
        graph = self.emotion_graph
        if graph is None or not emotion:
            return []
        label = self._graph_label(emotion)
        try:
            node = graph.find_emotion(label)
        except Exception:  # pragma: no cover - defensive
            return []
        if node is None or self._normalize(getattr(node, "name", "")) != self._normalize(label):
            return []
        try:
            return list(graph.actions_for_emotion(node) or [])
        except Exception:  # pragma: no cover - defensive
            return []

    @staticmethod
    def _join_text(parts: List[Any]) -> str:
        cleaned: List[str] = []
        for raw in parts:
            if raw is None:
                continue
            value = str(raw).strip().lower()
            if not value or value in ("none", "null"):
                continue
            if value not in cleaned:
                cleaned.append(value)
        return " ".join(cleaned)

    def _text(self, perception: Perception) -> str:
        context = perception.context
        return self._join_text([
            perception.get("event_description", ""),
            context.get("event_description", ""),
            context.get("nearby_type", ""),
            context.get("task", ""),
            context.get("goal", ""),
        ])

    def _situation_text(self, perception: Perception) -> str:
        """[ru] Описание ситуации для предиктора: событие и задача/цель, без
        служебных типов объектов вроде ``predator``, которых нет в обучающих
        текстах графа.
        [en] Situation description for the predictor: the event and task/goal,
        without service object kinds such as ``predator`` that are absent from
        the graph's training texts."""
        context = perception.context
        situation = self._join_text([
            perception.get("event_description", ""),
            context.get("event_description", ""),
            context.get("task", ""),
            context.get("goal", ""),
        ])
        if situation:
            return situation
        return self._text(perception)

    # ----------------------------------------------------------------- appraisal
    def appraise(self, perception: Perception) -> Optional[Appraisal]:
        text = self._text(perception)
        if not text:
            return None
        sensitivity = float(
            self.hyperparams.get(
                "sensitivity",
                self.genome.get("emotional_sensitivity", 1.0),
            )
        )
        if self.predictor is not None and self.predictor.enabled:
            prediction = self.predictor.predict(
                self._situation_text(perception), self._state_label()
            )
            if prediction is not None:
                label, probability = prediction
                meta = self._meta_for(label)
                confidence = max(0.0, min(1.0, float(probability)))
                intensity = min(
                    1.0,
                    max(
                        0.05,
                        float(meta.get("intensity", 0.6))
                        * sensitivity
                        * (0.6 + 0.4 * confidence),
                    ),
                )
                appraisal = Appraisal(
                    emotion=str(label),
                    intensity=intensity,
                    valence=float(meta.get("valence", 0.0)),
                    arousal=float(meta.get("arousal", 0.5)),
                    cause=text[:120],
                )
                self.current = appraisal
                self.history.append(appraisal)
                if len(self.history) > 100:
                    self.history = self.history[-100:]
                return appraisal
        for rule in self.rules:
            keywords = [str(k).lower() for k in rule.get("keywords", [])]
            if any(keyword and keyword in text for keyword in keywords):
                intensity = min(1.0, float(rule.get("intensity", 0.5)) * sensitivity)
                if rule.get("emotion") == "fear":
                    intensity = min(1.0, intensity + 0.2 * perception.signal("threat", 0.0))
                appraisal = Appraisal(
                    emotion=str(rule.get("emotion", "neutral")),
                    intensity=intensity,
                    valence=float(rule.get("valence", 0.0)),
                    arousal=float(rule.get("arousal", 0.5)),
                    cause=text[:120],
                )
                self.current = appraisal
                self.history.append(appraisal)
                if len(self.history) > 100:
                    self.history = self.history[-100:]
                return appraisal
        self.current = None
        return None

    # ---------------------------------------------------------------- proposals
    def _injured_kin_target(
        self, perception: Perception
    ) -> Optional[Tuple[Tuple[float, float], Optional[str]]]:
        context = perception.context
        raw_position = context.get("nearest_injured_kin_position")
        bot_id = context.get("nearest_injured_kin_bot_id")
        if not self._is_position(raw_position):
            candidates: List[Tuple[float, Dict[str, Any]]] = []
            for item in context.get("other_bots") or []:
                if not isinstance(item, dict):
                    continue
                if not self._is_position(item.get("position")):
                    continue
                try:
                    health = float(item.get("health", 0.0) or 0.0)
                except (TypeError, ValueError):
                    continue
                if health < 30.0:
                    distance = float(item.get("distance", 0.0) or 0.0)
                    candidates.append((distance, item))
            if not candidates:
                return None
            candidates.sort(key=lambda pair: pair[0])
            chosen = candidates[0][1]
            raw_position = chosen.get("position")
            bot_id = chosen.get("bot_id")
        if not self._is_position(raw_position):
            return None
        position = (float(raw_position[0]), float(raw_position[1]))
        return position, (str(bot_id) if bot_id else None)

    def _out_of_share_reach(
        self, perception: Perception, target: Tuple[float, float]
    ) -> bool:
        """[ru] Раненый соплеменник дальше дистанции обмена пищей."""
        """[en] Whether the injured kinsman is beyond food-sharing distance."""
        context = perception.context
        distance = context.get("nearest_injured_kin_distance")
        if not isinstance(distance, (int, float)) or isinstance(distance, bool):
            origin = context.get("position")
            if not self._is_position(origin):
                return False
            distance = math.hypot(
                float(target[0]) - float(origin[0]),
                float(target[1]) - float(origin[1]),
            )
        return float(distance) > SHARE_REACH + 1e-9

    @staticmethod
    def _is_position(value: Any) -> bool:
        if not isinstance(value, (tuple, list)) or len(value) != 2:
            return False
        try:
            float(value[0])
            float(value[1])
        except (TypeError, ValueError):
            return False
        return True

    def _graph_proposal(
        self, appraisal: Appraisal, perception: Perception
    ) -> Optional[Proposal]:
        items = self._graph_actions(appraisal.emotion)
        if not items:
            return None
        context = perception.context
        threshold = float(self.hyperparams.get("expression_threshold", 0.55))
        for item in items:
            kind = str(item.get("action_kind") or "").strip()
            if not kind:
                continue
            base_explanation = appraisal.to_dict()
            base_explanation.update({
                "graph_action": True,
                "action_kind": kind,
                "action_id": item.get("action_id"),
                "link_id": item.get("link_id"),
            })
            if kind == "share_food":
                target_info = self._injured_kin_target(perception)
                if target_info is None:
                    continue
                # [ru] Без еды в инвентаре помочь нечем: не тратим шаги на
                #      заведомо провальную передачу, пусть работает поиск еды.
                # [en] With no food in the inventory there is nothing to give:
                #      do not waste steps on a transfer doomed to fail; let
                #      food search take the turn.
                if "food_inventory" in perception and perception.signal(
                    "food_inventory", 0.0
                ) <= 0.0:
                    continue
                target, bot_id = target_info
                params: Dict[str, Any] = {"target": target}
                if bot_id:
                    params["kin_bot_id"] = bot_id
                base_explanation["target"] = target
                if self._out_of_share_reach(perception, target):
                    # [ru] Раненый соплеменник виден, но ещё не в соседней
                    #      клетке: сначала подойти к нему, а передать пищу на
                    #      следующем шаге, когда он окажется в зоне обмена.
                    # [en] The injured kinsman is in sight but not yet in the
                    #      neighbouring cell: approach first, then hand over
                    #      the food on the next step once within sharing range.
                    return Proposal(
                        skill_id=self.skill_id,
                        level=self.kind,
                        action=Action(
                            kind="approach",
                            target=target,
                            params=dict(params),
                        ),
                        priority=3.0,
                        confidence=max(0.5, min(1.0, appraisal.intensity)),
                        latency_ms=0.3,
                        risk=0.05,
                        rule_id=f"emotion:{appraisal.emotion}:approach_injured_kin",
                        explanation=base_explanation,
                    )
                return Proposal(
                    skill_id=self.skill_id,
                    level=self.kind,
                    action=Action(kind="share_food", target=target, params=params),
                    priority=3.2,
                    confidence=max(0.5, min(1.0, appraisal.intensity)),
                    latency_ms=0.3,
                    risk=0.05,
                    rule_id=f"emotion:{appraisal.emotion}:{kind}",
                    explanation=base_explanation,
                )
            if kind in ("flee", "run_away", "avoid", "retreat", "move_backward"):
                if perception.signal("threat", 0.0) <= 0.0:
                    continue
                target = context.get("threat_position") or context.get(
                    "nearest_predator_position"
                )
                base_explanation["target"] = target
                return Proposal(
                    skill_id=self.skill_id,
                    level=self.kind,
                    action=Action(kind=kind, target=target, params={"target": target}),
                    priority=1.6,
                    confidence=max(0.5, min(1.0, appraisal.intensity)),
                    latency_ms=0.25,
                    risk=0.05,
                    rule_id=f"emotion:{appraisal.emotion}:{kind}",
                    explanation=base_explanation,
                )
            if kind == "vocalize":
                if appraisal.intensity < threshold:
                    continue
                return Proposal(
                    skill_id=self.skill_id,
                    level=self.kind,
                    action=Action(
                        kind="vocalize",
                        params={
                            "emotion": appraisal.emotion,
                            "intensity": appraisal.intensity,
                        },
                    ),
                    priority=0.15,
                    confidence=appraisal.intensity,
                    latency_ms=0.3,
                    risk=0.0,
                    rule_id=f"emotion:{appraisal.emotion}:{kind}",
                    explanation=base_explanation,
                )
            if appraisal.intensity < threshold:
                continue
            return Proposal(
                skill_id=self.skill_id,
                level=self.kind,
                action=Action(kind=kind),
                priority=0.8,
                confidence=appraisal.intensity,
                latency_ms=0.3,
                risk=0.05,
                rule_id=f"emotion:{appraisal.emotion}:{kind}",
                explanation=base_explanation,
            )
        return None

    def propose(self, perception: Perception, mind: Any, existing=None) -> Optional[Proposal]:
        appraisal = self.appraise(perception)
        if appraisal is None:
            return None
        graph_proposal = self._graph_proposal(appraisal, perception)
        if graph_proposal is not None:
            return graph_proposal
        # [ru] Жалость к раненому соплеменнику, но в инвентаре пусто: не
        #      тратим ход на бесполезную вокализацию, уступаем поиску еды.
        # [en] Pity for an injured kinsman with an empty inventory: do not
        #      waste the turn on useless vocalization, yield to food search.
        if (
            "food_inventory" in perception
            and perception.signal("food_inventory", 0.0) <= 0.0
            and self._injured_kin_target(perception) is not None
        ):
            return None
        threshold = float(self.hyperparams.get("expression_threshold", 0.55))
        if appraisal.intensity < threshold:
            return None
        return Proposal(
            skill_id=self.skill_id,
            level=self.kind,
            action=Action(
                kind="vocalize",
                params={"emotion": appraisal.emotion, "intensity": appraisal.intensity},
            ),
            priority=0.15,
            confidence=appraisal.intensity,
            latency_ms=0.3,
            risk=0.0,
            rule_id=f"emotion:{appraisal.emotion}",
            explanation=appraisal.to_dict(),
        )

    # --------------------------------------------------------------- modulation
    def modulate(self, proposals: List[Proposal], perception: Perception, mind: Any) -> List[Proposal]:
        appraisal = self.current or self.appraise(perception)
        if appraisal is None:
            return proposals
        boost_map: Dict[str, float] = {}

        def boost(kind: Any) -> None:
            key = str(kind or "").strip()
            if not key:
                return
            factor = 1.0 + appraisal.intensity
            boost_map[key] = max(boost_map.get(key, 1.0), factor)

        for rule in self.rules:
            if self._same_emotion(rule.get("emotion"), appraisal.emotion):
                for kind in rule.get("boost", []):
                    boost(kind)
        meta = self._meta_for(appraisal.emotion)
        for kind in meta.get("boost", []):
            boost(kind)
        for item in self._graph_actions(appraisal.emotion):
            boost(item.get("action_kind"))
        result: List[Proposal] = []
        for proposal in proposals:
            factor = boost_map.get(proposal.action.kind, 1.0)
            explanation = dict(proposal.explanation)
            explanation["emotion"] = appraisal.emotion
            explanation["emotion_factor"] = round(factor, 4)
            result.append(
                proposal.copy_with(
                    priority=proposal.priority * factor,
                    explanation=explanation,
                )
            )
        return result

    def reset(self) -> None:
        self.current = None
