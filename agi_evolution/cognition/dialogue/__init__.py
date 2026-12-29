# agi_evolution/cognition/dialogue/__init__.py
"""
[ru] Чистое ядро текстового диалога: построение восприятия из сообщения,
эмоциональный тон и детерминированная сборка ответа.
[en] Pure dialogue core: build a perception from a message, emotional tone and a
deterministic reply composer.
"""

from agi_evolution.cognition.dialogue.perception import build_message_perception
from agi_evolution.cognition.dialogue.emotion import emotion_targets, modulation_table
from agi_evolution.cognition.dialogue.tone import tone_from_emotion, tone_opener
from agi_evolution.cognition.dialogue.reply import TemplateComposer

__all__ = [
    "build_message_perception",
    "tone_from_emotion",
    "tone_opener",
    "emotion_targets",
    "modulation_table",
    "TemplateComposer",
]
