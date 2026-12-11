# agi_evolution/cognition/__init__.py
"""
[ru] Реестр скилов: сборка фенотипа из генома.
[en] Skill registry: build the phenotype from the genome.

Cognition owns the five psyche levels. It depends on domain values and ports,
and must not import runtime, infrastructure or applications.
"""

from __future__ import annotations

from typing import Any, Dict

from agi_evolution.cognition.base import Skill
from agi_evolution.cognition.consciousness import ConsciousnessSkill, MoralFilter
from agi_evolution.cognition.emotions import EmotionSkill
from agi_evolution.cognition.instincts import InstinctSkill
from agi_evolution.cognition.reflexes import ReflexSkill
from agi_evolution.cognition.thinking import ThinkingSkill
from agi_evolution.cognition.predictor import PredictorSkill
from agi_evolution.domain.entities.genome import BotGenome

SKILL_CLASSES = {
    "reflex": ReflexSkill,
    "instinct": InstinctSkill,
    "emotion": EmotionSkill,
    "thinking": ThinkingSkill,
    "consciousness": ConsciousnessSkill,
}

__all__ = [
    "Skill",
    "ReflexSkill",
    "InstinctSkill",
    "EmotionSkill",
    "ThinkingSkill",
    "ConsciousnessSkill",
    "MoralFilter",
    "SKILL_CLASSES",
    "build_skills",
]


def build_skills(genome: BotGenome, **options: Any) -> Dict[str, Skill]:
    """
    [ru] Собрать скилы строго из генома. Нет спеки — нет скила.
    [en] Build skills strictly from the genome. No spec — no skill.
    """
    skills: Dict[str, Skill] = {}
    for spec in genome.get("skills", []) or []:
        if not spec.get("enabled", True):
            continue
        kind = spec.get("kind")
        architecture = spec.get("architecture")
        arch_type = architecture.get("type") if isinstance(architecture, dict) else architecture
        if arch_type == "predictor":
            # [ru] Инстинкт-предиктор (FCFF) выбирается по архитектуре спеки.
            # [en] The instinct predictor (FCFF) is selected by the spec arch.
            cls = PredictorSkill
        else:
            cls = SKILL_CLASSES.get(kind)
        if cls is None:
            continue
        skill = cls(spec, genome, **options)
        skills[skill.skill_id] = skill
    return skills
