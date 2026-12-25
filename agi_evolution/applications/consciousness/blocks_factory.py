# agi_evolution/applications/consciousness/blocks_factory.py
"""
[ru] Сборка диспетчера сознания с обученными нейроблоками (ADR 0003, фаза 4).

Возвращает ``ConsciousnessDispatcher``: обученные блоки (learning) там, где есть
артефакты, иначе детерминированные заглушки. Импорт обученных моделей ленивый.
cognition при этом не меняется — тот же порт, другой адаптер.
[en] Build the consciousness dispatcher with the trained neural blocks (ADR 0003,
phase 4). Returns a ``ConsciousnessDispatcher``: trained blocks (learning) where
artifacts exist, deterministic stubs otherwise. Trained imports are lazy; cognition
never changes — same port, different adapter.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from agi_evolution.cognition.consciousness.dispatcher import ConsciousnessDispatcher
from agi_evolution.cognition.consciousness.fallbacks import (
    DryRunExecution,
    HeuristicAnalysis,
    InMemoryExperience,
    KeywordRelevance,
    PrincipleSelection,
    SequentialPlanning,
    StaticMetamodel,
    TemplateGeneration,
)
from agi_evolution.cognition.consciousness.principle import RuleBasedPrinciple

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DIR = ROOT / "data" / "consciousness"


def _load(name: str, model_dir: Path, loader: str):
    path = model_dir / f"{name}.json"
    if not path.is_file():
        return None
    import importlib

    module = importlib.import_module("agi_evolution.learning.consciousness")
    return getattr(module, loader).load(path)


def build_dispatcher(
    *,
    use_learned: bool = False,
    model_dir: Optional[str] = None,
    principle: Optional[Any] = None,
    **overrides: Any,
) -> ConsciousnessDispatcher:
    """[ru] Диспетчер: обученные блоки, если доступны, иначе заглушки."""
    directory = Path(model_dir) if model_dir else DEFAULT_DIR
    relevance: Any = KeywordRelevance()
    analysis: Any = HeuristicAnalysis()
    generation: Any = TemplateGeneration()
    planning: Any = SequentialPlanning()
    if use_learned:
        relevance = _load("relevance", directory, "DualEncoderRelevance") or relevance
        analysis = _load("analysis", directory, "RegressionAnalysis") or analysis
        generation = _load("generation", directory, "RankedTemplateGeneration") or generation
        planning = _load("planning", directory, "SequencedPlanGeneration") or planning

    principle = principle or RuleBasedPrinciple()
    selection = overrides.pop("selection", PrincipleSelection(principle=principle))
    return ConsciousnessDispatcher(
        relevance=overrides.pop("relevance", relevance),
        analysis=overrides.pop("analysis", analysis),
        generation=overrides.pop("generation", generation),
        selection=selection,
        planning=overrides.pop("planning", planning),
        execution=overrides.pop("execution", DryRunExecution()),
        metamodel=overrides.pop("metamodel", StaticMetamodel()),
        experience=overrides.pop("experience", InMemoryExperience()),
        **overrides,
    )


__all__ = ["build_dispatcher", "DEFAULT_DIR"]
