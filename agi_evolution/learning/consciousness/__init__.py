# agi_evolution/learning/consciousness/__init__.py
"""
[ru] Нейроблоки сознания (ADR 0003, фаза 4): релевантность, анализ, генерация,
план. Обучаемые модели, реализующие порты диспетчера; numpy лениво. Слой learning
зависит только от domain (+ knowledge) и остаётся импортобезопасным.
[en] Consciousness neural blocks (ADR 0003, phase 4): relevance, analysis,
generation, planning. Trainable models implementing the dispatcher ports; numpy is
lazy. The learning layer depends on domain (+ knowledge) only and stays
import-safe.
"""

from agi_evolution.learning.consciousness.analysis import RegressionAnalysis
from agi_evolution.learning.consciousness.generation import RankedTemplateGeneration
from agi_evolution.learning.consciousness.planning import SequencedPlanGeneration
from agi_evolution.learning.consciousness.relevance import DualEncoderRelevance
from agi_evolution.learning.consciousness.datasets import (
    DATASET_VERSION,
    make_analysis_dataset,
    make_generation_dataset,
    make_planning_dataset,
    make_relevance_dataset,
    split_dataset,
)

__all__ = [
    "DATASET_VERSION",
    "DualEncoderRelevance",
    "RegressionAnalysis",
    "RankedTemplateGeneration",
    "SequencedPlanGeneration",
    "make_relevance_dataset",
    "make_analysis_dataset",
    "make_generation_dataset",
    "make_planning_dataset",
    "split_dataset",
]
