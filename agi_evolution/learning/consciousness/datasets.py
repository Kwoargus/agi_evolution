# agi_evolution/learning/consciousness/datasets.py
"""
[ru] Синтетические seed-датасеты нейроблоков сознания (ADR 0003, фаза 4).

Детерминированные генераторы обучающих пар для блоков 1 (релевантность),
2 (анализ), 3 (генерация вариантов) и 5 (план). Реалистичные корпуса добавляются
LLM+HITL по тому же протоколу, что и датасет Принципа.
[en] Synthetic seed datasets for the consciousness neural blocks (ADR 0003,
phase 4). Deterministic generators for the relevance, analysis, generation and
planning blocks. Realistic corpora are added by LLM+HITL via the same protocol as
the Principle dataset.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

DATASET_VERSION = "consciousness-blocks-seed-v1"

SIGNAL_VOCAB: Tuple[str, ...] = (
    "хищник", "еда", "огонь", "вода", "цель", "соплеменник", "укрытие",
    "звук", "запах", "голод", "здоровье", "добыча",
)

THREAT_WORDS: Tuple[str, ...] = ("хищник", "угроза", "опасность", "огонь", "пожар", "враг")
URGENCY_WORDS: Tuple[str, ...] = ("срочно", "быстро", "немедленно", "сейчас", "опасность")
OPPORTUNITY_WORDS: Tuple[str, ...] = ("еда", "добыча", "ресурс", "помощь", "раненый")
NEUTRAL_WORDS: Tuple[str, ...] = ("поляна", "тропа", "берег", "утро", "небо", "камень")

# [ru] (описание шаблона, вид действия) — банк блока 3.
GENERATION_TEMPLATES: Tuple[Tuple[str, str], ...] = (
    ("отступить к безопасному месту", "retreat"),
    ("подойти к ресурсу", "approach"),
    ("наблюдать ситуацию", "observe"),
    ("исследовать окружение", "explore"),
    ("приблизиться к цели", "goal"),
)

# [ru] Виды и шаги блока 5 (план).
KIND_STEPS: Dict[str, Tuple[str, ...]] = {
    "retreat": ("отступить к безопасному месту",),
    "approach": ("подойти к цели",),
    "explore": ("исследовать окружение",),
    "hide": ("спрятаться в укрытии",),
    "observe": ("наблюдать ситуацию",),
    "help": ("подойти к раненому", "поделиться едой"),
}
_PLAN_PHRASES: Dict[str, Tuple[str, ...]] = {
    "retreat": ("отступить к безопасному месту", "отойти назад от угрозы", "уйти от опасности"),
    "approach": ("подойти к цели", "приблизиться к ресурсу", "двинуться к еде"),
    "explore": ("исследовать окружение", "осмотреть новые земли", "разведать местность"),
    "hide": ("спрятаться в укрытии", "укрыться в жилище", "войти в укрытие"),
    "observe": ("наблюдать ситуацию", "осмотреться вокруг", "подождать и осмотреть"),
    "help": ("помочь раненому", "поделиться едой", "вылечить сородича"),
}


@dataclass(frozen=True)
class RelevanceExample:
    task: str
    signal: str
    label: int


@dataclass(frozen=True)
class AnalysisExample:
    facts: Tuple[str, ...]
    importance: float
    threat: float
    urgency: float
    opportunity: float


@dataclass(frozen=True)
class GenerationExample:
    criteria: Dict[str, float]
    description: str
    preferred: int


@dataclass(frozen=True)
class PlanningExample:
    description: str
    kind: str


def _hits(text: str, words: Sequence[str]) -> int:
    lowered = text.lower()
    return sum(1 for word in words if word in lowered)


def analysis_targets(facts: Sequence[str]) -> Tuple[float, float, float, float]:
    """[ru] Целевые критерии (та же формула, что у эвристики блока 2)."""
    text = " ".join(facts)
    importance = min(1.0, len(facts) / 5.0)
    threat = min(1.0, _hits(text, THREAT_WORDS) / 3.0)
    urgency = min(1.0, _hits(text, URGENCY_WORDS) / 3.0)
    opportunity = min(1.0, _hits(text, OPPORTUNITY_WORDS) / 3.0)
    return importance, threat, urgency, opportunity


def make_relevance_dataset(*, seed: int = 0, count: int = 150) -> List[RelevanceExample]:
    rng = random.Random(seed)
    examples: List[RelevanceExample] = []
    for _ in range(count):
        keywords = rng.sample(SIGNAL_VOCAB, k=rng.randint(2, 3))
        task = "нужно " + " и ".join(keywords)
        for keyword in rng.sample(keywords, k=min(2, len(keywords))):
            examples.append(RelevanceExample(task, keyword, 1))
        others = [word for word in SIGNAL_VOCAB if word not in keywords]
        for keyword in rng.sample(others, k=min(2, len(others))):
            examples.append(RelevanceExample(task, keyword, 0))
    return examples


def make_analysis_dataset(*, seed: int = 0, count: int = 250) -> List[AnalysisExample]:
    rng = random.Random(seed)
    examples: List[AnalysisExample] = []
    for _ in range(count):
        facts: List[str] = []
        facts += [rng.choice(THREAT_WORDS) for _ in range(rng.randint(0, 3))]
        facts += [rng.choice(URGENCY_WORDS) for _ in range(rng.randint(0, 3))]
        facts += [rng.choice(OPPORTUNITY_WORDS) for _ in range(rng.randint(0, 3))]
        facts += [rng.choice(NEUTRAL_WORDS) for _ in range(rng.randint(0, 4))]
        rng.shuffle(facts)
        importance, threat, urgency, opportunity = analysis_targets(facts)
        examples.append(AnalysisExample(tuple(facts), importance, threat, urgency, opportunity))
    return examples


def generation_preferred(criteria: Dict[str, float]) -> str:
    if criteria.get("threat", 0.0) > 0.5:
        return "retreat"
    if criteria.get("urgency", 0.0) > 0.6:
        return "retreat"
    if criteria.get("opportunity", 0.0) > 0.5:
        return "approach"
    if criteria.get("novelty", 0.0) > 0.6:
        return "explore"
    if criteria.get("goal_priority", 0.0) > 0.6:
        return "goal"
    return "observe"


def make_generation_dataset(*, seed: int = 0, count: int = 120) -> List[GenerationExample]:
    rng = random.Random(seed)
    examples: List[GenerationExample] = []
    for _ in range(count):
        criteria = {
            "importance": round(rng.random(), 4),
            "threat": round(rng.random(), 4),
            "urgency": round(rng.random(), 4),
            "opportunity": round(rng.random(), 4),
            "novelty": round(rng.random(), 4),
            "goal_priority": round(rng.random(), 4),
        }
        preferred_kind = generation_preferred(criteria)
        for description, kind in GENERATION_TEMPLATES:
            examples.append(GenerationExample(criteria, description, 1 if kind == preferred_kind else 0))
    return examples


def make_planning_dataset(*, seed: int = 0, per_kind: int = 14) -> List[PlanningExample]:
    rng = random.Random(seed)
    examples: List[PlanningExample] = []
    for kind, phrases in _PLAN_PHRASES.items():
        for _ in range(per_kind):
            phrase = rng.choice(phrases)
            examples.append(PlanningExample(phrase, kind))
    return examples


def split_dataset(items: Sequence, *, test_size: float = 0.3, seed: int = 42):
    items = list(items)
    rng = random.Random(seed)
    rng.shuffle(items)
    cut = int(round(len(items) * (1.0 - max(0.0, min(0.9, test_size)))))
    cut = max(1, min(len(items) - 1, cut)) if len(items) > 1 else len(items)
    return items[:cut], items[cut:]


__all__ = [
    "DATASET_VERSION",
    "SIGNAL_VOCAB",
    "THREAT_WORDS",
    "URGENCY_WORDS",
    "OPPORTUNITY_WORDS",
    "NEUTRAL_WORDS",
    "GENERATION_TEMPLATES",
    "KIND_STEPS",
    "RelevanceExample",
    "AnalysisExample",
    "GenerationExample",
    "PlanningExample",
    "analysis_targets",
    "generation_preferred",
    "make_relevance_dataset",
    "make_analysis_dataset",
    "make_generation_dataset",
    "make_planning_dataset",
    "split_dataset",
]
