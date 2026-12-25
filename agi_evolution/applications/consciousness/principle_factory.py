# agi_evolution/applications/consciousness/principle_factory.py
"""
[ru] Фабрика модуля Принципа с переключателем версии (ADR 0003, фаза 2).

Возвращает порт ``PrincipleEvaluatorPort``: либо детерминированную v1
(``cognition.consciousness.principle``), либо обученную v2
(``learning.principle``). Выбор — по флагу/спеке, cognition при этом не меняется.
Импорт обученной модели ленивый (numpy подтягивается только при выборе v2).
[en] Principle module factory with a version flag (ADR 0003, phase 2). Returns a
``PrincipleEvaluatorPort``: the deterministic v1 (``cognition``) or the trained
v2 (``learning``). Selection is by a flag/spec; cognition never changes. The v2
import is lazy.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from agi_evolution.cognition.consciousness.principle import RuleBasedPrinciple
from agi_evolution.domain.ports.consciousness import PrincipleEvaluatorPort

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_MODEL_PATH = ROOT / "data" / "principle" / "principle_model.json"


def default_model_path() -> Path:
    return DEFAULT_MODEL_PATH


def make_principle(
    spec: Optional[Any] = None,
    *,
    use_learned: Optional[bool] = None,
    model_path: Optional[str] = None,
) -> PrincipleEvaluatorPort:
    """
    [ru] Собрать модуль Принципа. Флаг ``use_learned`` (или
    ``spec.hyperparams['principle'] == 'learned'``) выбирает обученную v2, если
    файл модели существует; иначе — детерминированную v1.
    """
    if use_learned is None and isinstance(spec, dict):
        hyper = spec.get("hyperparams") or {}
        use_learned = str(hyper.get("principle") or "").lower() == "learned"
    if use_learned:
        path = Path(model_path) if model_path else DEFAULT_MODEL_PATH
        if path.is_file():
            from agi_evolution.learning.principle.model import PrinciplePredictor

            return PrinciplePredictor.load(path)
    return RuleBasedPrinciple()


__all__ = ["make_principle", "default_model_path", "PrincipleEvaluatorPort", "DEFAULT_MODEL_PATH"]
