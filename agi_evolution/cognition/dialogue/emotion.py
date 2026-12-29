# agi_evolution/cognition/dialogue/emotion.py
"""
[ru] Эмоциональная реакция для диалога: цели эмоции и её влияние на предложения.
[en] Emotion reaction for dialogue: the emotion's targets and its influence on
proposals.

Pure helpers on top of the emotion skill metadata. ``emotion_targets`` tells
which action kinds an emotion favours (its disposition); ``modulation_table``
captures the real ``EmotionSkill.modulate`` effect — the priority factor applied
to the bot's own proposals; ``influence_phrases`` turns action kinds into short
Russian wording for the reply.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from agi_evolution.cognition.emotions.skill import (
    EMOTION_APPRAISAL_META,
    LABEL_ALIASES,
)

# [ru] Вид действия -> короткая формулировка «влечения» эмоции.
# [en] Action kind -> a short wording of the emotion's pull.
BOOST_KIND_PHRASES: Dict[str, str] = {
    "flee": "отступить",
    "run_away": "убежать",
    "avoid": "сторониться",
    "retreat": "отойти",
    "hide": "спрятаться",
    "share_food": "поделиться едой",
    "approach": "подойти",
    "vocalize": "подать голос",
    "investigate": "разобраться",
    "explore": "исследовать",
    "grab": "схватить",
    "attack": "дать отпор",
    "move_on": "идти дальше",
}


def _normalize(label: Any) -> str:
    return str(label or "").strip().lower()


def _meta(emotion: Optional[str]) -> Dict[str, Any]:
    normalized = _normalize(emotion)
    return (
        EMOTION_APPRAISAL_META.get(LABEL_ALIASES.get(normalized, normalized))
        or EMOTION_APPRAISAL_META.get(normalized)
        or {}
    )


def emotion_targets(emotion: Optional[str]) -> List[str]:
    """[ru] Действия, которым эмоция придаёт вес (её предрасположенность)."""
    """[en] Action kinds the emotion favours (its disposition)."""
    return list(_meta(emotion).get("boost", []))


def modulation_table(proposals: Iterable[Any]) -> List[Dict[str, Any]]:
    """[ru] Реальный результат ``modulate``: множитель приоритета по действиям."""
    """[en] The real ``modulate`` outcome: priority factor per action kind."""
    table: Dict[str, Dict[str, Any]] = {}
    for proposal in proposals or []:
        action = getattr(proposal, "action", None)
        kind = getattr(action, "kind", None)
        if not kind:
            continue
        explanation = getattr(proposal, "explanation", None) or {}
        try:
            factor = float(explanation.get("emotion_factor", 1.0) or 1.0)
        except (TypeError, ValueError):
            factor = 1.0
        try:
            priority = float(getattr(proposal, "priority", 0.0) or 0.0)
        except (TypeError, ValueError):
            priority = 0.0
        row = table.get(kind)
        if row is None:
            table[kind] = {"kind": kind, "factor": round(factor, 3),
                           "priority": round(priority, 3)}
        else:
            row["factor"] = round(max(row["factor"], factor), 3)
            row["priority"] = round(max(row["priority"], priority), 3)
    rows = list(table.values())
    rows.sort(key=lambda item: (item["factor"] > 1.0, item["priority"]), reverse=True)
    return rows


def influence_phrases(kinds: Iterable[str]) -> List[str]:
    """[ru] Короткие формулировки «влечения» для списка видов действий."""
    """[en] Short wording of the pull for a list of action kinds."""
    phrases: List[str] = []
    for kind in kinds or []:
        phrase = BOOST_KIND_PHRASES.get(str(kind))
        if phrase and phrase not in phrases:
            phrases.append(phrase)
    return phrases


__all__ = [
    "BOOST_KIND_PHRASES",
    "emotion_targets",
    "modulation_table",
    "influence_phrases",
]
