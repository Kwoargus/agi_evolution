# agi_evolution/cognition/dialogue/tone.py
"""
[ru] Эмоциональный тон ответа: перевод оценки (Appraisal) в окраску реплики.
[en] Reply emotional tone: map an appraisal (label + intensity) to a wording.

Pure functions; labels may be English canonical ones ("fear") or the Russian
emotion labels of the bipartite graph ("жалость").
"""

from __future__ import annotations

from typing import Any, Optional

# [ru] Ярлык эмоции -> словесный тон ответа.
# [en] Emotion label -> the wording of the reply tone.
EMOTION_TONES = {
    "fear": "настороженно",
    "joy": "радостно",
    "жалость": "сочувственно",
    "empathy": "сочувственно",
    "surprise": "с любопытством",
    "anger": "прямо",
    "trust": "доверительно",
    "интерес": "с интересом",
    "радость": "радостно",
    "страх": "настороженно",
    "гнев": "прямо",
    "удивление": "с любопытством",
    "доверие": "доверительно",
    "скука": "ровно",
    "веселье": "весело",
}

# [ru] Вступительная фраза под тон.
# [en] Opening phrase for a tone.
TONE_OPENERS = {
    "радостно": "Рад это слышать.",
    "настороженно": "Отвечу настороженно.",
    "сочувственно": "Сочувствую.",
    "с любопытством": "Любопытно.",
    "прямо": "Отвечу прямо.",
    "доверительно": "Доверяю тебе.",
    "с интересом": "Интересно.",
    "весело": "Как весело.",
    "ровно": "",
    "спокойно": "",
    "нейтрально": "",
}

# [ru] Ниже этого уровня интенсивности эмоция не окрашивает ответ.
# [en] Below this intensity the emotion does not colour the reply.
_TONE_INTENSITY = 0.4


def tone_from_emotion(emotion: Optional[str], intensity: float = 0.0) -> str:
    """[ru] Тон по ярлыку эмоции; при слабой интенсивности — «спокойно»."""
    """[en] Tone by emotion label; a weak intensity gives a calm tone."""
    if not emotion:
        return "спокойно"
    try:
        value = float(intensity or 0.0)
    except (TypeError, ValueError):
        value = 0.0
    if value < _TONE_INTENSITY:
        return "спокойно"
    return EMOTION_TONES.get(str(emotion).strip().lower(), "спокойно")


def tone_opener(tone: str) -> str:
    """[ru] Вступительная фраза для тона (может быть пустой)."""
    """[en] Opening phrase for a tone (may be empty)."""
    return TONE_OPENERS.get(str(tone or "").strip().lower(), "")


__all__ = ["EMOTION_TONES", "TONE_OPENERS", "tone_from_emotion", "tone_opener"]
