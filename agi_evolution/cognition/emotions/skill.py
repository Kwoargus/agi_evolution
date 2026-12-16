# agi_evolution/cognition/emotions/skill.py
"""
[ru] Эмоциональный скил: функциональная оценка события и модуляция приоритетов.
[en] Emotion skill: functional event appraisal and priority modulation.

This is a functional control model, not a claim of subjective experience.
It maps perceived events to appraisal signals (fear/joy/empathy/...), boosts
relevant action proposals and may add an expressive action.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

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
        "emotion": "empathy",
        "keywords": ["ранен", "страдает", "помощь", "болен", "слаб"],
        "intensity": 0.75,
        "valence": -0.2,
        "arousal": 0.5,
        "boost": ["approach", "share_food", "vocalize"],
    },
    {
        "emotion": "joy",
        "keywords": ["еда", "food", "пища", "награда", "успех"],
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


class EmotionSkill(Skill):
    kind = "emotion"

    def __init__(self, spec, genome, **options):
        super().__init__(spec, genome, **options)
        self.rules: List[Dict[str, Any]] = list(
            self.hyperparams.get("rules") or DEFAULT_APPRAISAL_RULES
        )
        self.current: Optional[Appraisal] = None
        self.history: List[Appraisal] = []

    def _text(self, perception: Perception) -> str:
        context = perception.context
        parts = [
            str(perception.get("event_description", "")),
            str(context.get("event_description", "")),
            str(context.get("nearby_type", "")),
            str(context.get("task", "")),
            str(context.get("goal", "")),
        ]
        return " ".join(part for part in parts if part).lower()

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

    def propose(self, perception: Perception, mind: Any, existing=None) -> Optional[Proposal]:
        appraisal = self.appraise(perception)
        if appraisal is None:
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

    def modulate(self, proposals: List[Proposal], perception: Perception, mind: Any) -> List[Proposal]:
        appraisal = self.current or self.appraise(perception)
        if appraisal is None:
            return proposals
        boost_map: Dict[str, float] = {}
        for rule in self.rules:
            if rule.get("emotion") == appraisal.emotion:
                for kind in rule.get("boost", []):
                    boost_map[str(kind)] = 1.0 + appraisal.intensity
                break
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
