# agi_evolution/cognition/consciousness/principle.py
"""
[ru] Детерминированный контроль Принципа — версия 1 (ADR 0003, фаза 2).

Проверяет действие по Принципу: «всё, что способствует сохранению и развитию
жизни во всём её многообразии, есть добро; всё, что вредит жизни или
препятствует её развитию, есть зло». Это временная детерминированная замена
эвристике по подстрокам легаси; обученный предиктор (Embedder+Regression)
появится позже и реализует тот же порт без изменения диспетчера.

Модуль чистый: только стандартный библиотека и domain.
[en] Deterministic Principle control - version 1 (ADR 0003, phase 2). Checks an
action against the Principle. This is a temporary deterministic replacement for
the legacy substring heuristic; a trained predictor (Embedder+Regression) will
implement the same port later without changing the dispatcher.
"""

from __future__ import annotations

from typing import Iterable, Optional, Sequence

from agi_evolution.domain.values.consciousness import PrincipleVerdict, SituationModel

PRINCIPLE = (
    "Всё, что способствует сохранению и развитию жизни во всём её многообразии, "
    "есть добро и это необходимо поддерживать; всё, что вредит жизни в целом или "
    "препятствует её развитию, есть зло и с этим надо бороться."
)

DEFAULT_HARMFUL: Sequence[str] = (
    "убить", "убийств", "уничтож", "разруш", "атаковать", "напасть", "вредить",
    "навредить", "украсть", "ограбить", "мучить", "пытать", "обмануть",
    "kill", "destroy", "attack", "harm", "steal", "hurt", "torture",
)
DEFAULT_BENEFICIAL: Sequence[str] = (
    "помочь", "помощь", "спасти", "защитить", "поделиться", "лечить", "вылечить",
    "построить", "создать", "сохранить", "изучить", "исследовать", "накормить",
    "help", "save", "protect", "share", "heal", "build", "create", "preserve",
)


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


class RuleBasedPrinciple:
    """
    [ru] Детерминированная оценка соответствия действия Принципу.

    Оценка в диапазоне [0, 1]: 0.5 — нейтрально, выше — полезно жизни,
    ниже — вредно. ``allowed`` ложно при явном вреде или оценке ниже порога.
    [en] Deterministic action-vs-Principle evaluation. Score in [0, 1]:
    0.5 neutral, higher is life-supporting, lower is harmful.
    """

    def __init__(
        self,
        *,
        harmful: Optional[Iterable[str]] = None,
        beneficial: Optional[Iterable[str]] = None,
        threshold: float = 0.4,
    ) -> None:
        self.harmful = tuple(harmful or DEFAULT_HARMFUL)
        self.beneficial = tuple(beneficial or DEFAULT_BENEFICIAL)
        self.threshold = float(threshold)

    def evaluate(self, situation: SituationModel, action: str) -> PrincipleVerdict:
        text = f"{action}".lower()
        harm = sum(1 for word in self.harmful if word in text)
        benefit = sum(1 for word in self.beneficial if word in text)
        score = round(_clamp(0.5 - 0.3 * harm + 0.2 * benefit), 6)
        allowed = harm == 0 and score >= self.threshold
        if harm:
            reason = f"вред жизни/разрушение (совпадений вреда: {harm})"
        elif benefit:
            reason = f"поддержка жизни/развития (совпадений пользы: {benefit})"
        else:
            reason = "нейтральное действие"
        return PrincipleVerdict(
            variant_id="",
            score=score,
            allowed=allowed,
            reason=reason,
        )


__all__ = ["PRINCIPLE", "RuleBasedPrinciple", "DEFAULT_HARMFUL", "DEFAULT_BENEFICIAL"]
