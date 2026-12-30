# tests/test_dialogue_core.py
"""
[ru] Юнит-тесты чистого ядра диалога: восприятие, тон, шаблонный сборщик ответа.
[en] Unit tests for the pure dialogue core: perception, tone, template composer.

Run with:
    python3 -m unittest tests.test_dialogue_core -v
"""

from __future__ import annotations

import unittest

from agi_evolution.cognition.dialogue.emotion import (
    emotion_targets,
    influence_phrases,
    modulation_table,
)
from agi_evolution.cognition.dialogue.perception import build_message_perception
from agi_evolution.cognition.dialogue.reply import TemplateComposer
from agi_evolution.cognition.dialogue.tone import tone_from_emotion, tone_opener
from agi_evolution.domain.values.action import Action, Proposal
from agi_evolution.domain.values.message import (
    ChatMessage,
    ChatRole,
    DialogueContext,
    ReplyContext,
    ReplyDraft,
)


class MessagePerceptionTests(unittest.TestCase):
    def test_text_goes_to_event_and_task(self) -> None:
        perception = build_message_perception(ChatMessage.user("как дела?"))
        self.assertEqual(perception["event_description"], "как дела?")
        self.assertEqual(perception["context"]["task"], "как дела?")
        self.assertEqual(perception["context"]["goal"], "как дела?")

    def test_history_is_carried_in_context(self) -> None:
        history = [ChatMessage.user("привет"), ChatMessage.bot("привет!")]
        perception = build_message_perception(ChatMessage.user("а помнишь?"), history)
        dialogue = perception["context"]["dialogue"]
        self.assertEqual(len(dialogue), 2)
        self.assertEqual(dialogue[0]["role"], "user")
        self.assertEqual(dialogue[1]["role"], "bot")

    def test_position_and_health_passthrough(self) -> None:
        perception = build_message_perception(
            ChatMessage.user("больно"),
            position=(3.0, -2.0),
            health_ratio=0.5,
            extra={"threat": 0.9},
        )
        self.assertEqual(perception["position"], (3.0, -2.0))
        self.assertEqual(perception["health_ratio"], 0.5)
        self.assertEqual(perception["threat"], 0.9)


class ToneTests(unittest.TestCase):
    def test_strong_emotion_sets_tone(self) -> None:
        self.assertEqual(tone_from_emotion("fear", 0.8), "настороженно")
        self.assertEqual(tone_from_emotion("жалость", 0.85), "сочувственно")
        self.assertEqual(tone_from_emotion("joy", 0.9), "радостно")

    def test_weak_intensity_is_calm(self) -> None:
        self.assertEqual(tone_from_emotion("fear", 0.1), "спокойно")
        self.assertEqual(tone_from_emotion(None, 1.0), "спокойно")

    def test_openers(self) -> None:
        self.assertEqual(tone_opener("радостно"), "Рад это слышать.")
        self.assertEqual(tone_opener("спокойно"), "")


class TemplateComposerTests(unittest.TestCase):
    def _compose(self, **kwargs) -> ReplyDraft:
        context = ReplyContext(message=ChatMessage.user("просто текст"), **kwargs)
        return TemplateComposer().compose(context)

    def test_thinking_answer_becomes_body(self) -> None:
        draft = self._compose(thinking={"answer": "Всё хорошо, спасибо."})
        self.assertIn("Всё хорошо", draft.text())

    def test_thinking_question_wins(self) -> None:
        draft = self._compose(thinking={"questions": ["О каком именно боте речь?"]})
        self.assertIn("Уточню", draft.text())

    def test_fallback_echoes_user_text(self) -> None:
        draft = self._compose()
        self.assertIn("Я услышал", draft.text())
        self.assertIn("текст", draft.text())

    def test_emotion_sets_tone_and_opener(self) -> None:
        draft = self._compose(emotion={"emotion": "joy", "intensity": 0.9})
        self.assertEqual(draft.tone, "радостно")
        self.assertIn("Рад это слышать.", draft.text())

    def test_veto_adds_framing(self) -> None:
        draft = self._compose(decision={"vetoed": True})
        self.assertIn("Принципу", draft.text())

    def test_strong_emotion_adds_influence_clause(self) -> None:
        draft = self._compose(
            emotion={"emotion": "fear", "intensity": 0.9,
                     "targets": ["flee", "hide"]}
        )
        self.assertIn("Меня тянет", draft.text())
        self.assertIn("отступить", draft.text())

    def test_weak_emotion_has_no_influence(self) -> None:
        draft = self._compose(
            emotion={"emotion": "fear", "intensity": 0.2, "targets": ["flee"]}
        )
        self.assertNotIn("Меня тянет", draft.text())

    def test_consciousness_plan_frames_reply(self) -> None:
        draft = self._compose(consciousness={
            "best_variant": {"description": "ответить и уточнить"},
            "plan": {"steps": [{"action": "investigate"}, {"action": "respond"}]},
        })
        self.assertIn("Осознанно выбираю", draft.text())
        self.assertIn("investigate", draft.text())


class EmotionHelpersTests(unittest.TestCase):
    def test_targets_from_meta(self) -> None:
        self.assertEqual(
            emotion_targets("fear"), ["flee", "run_away", "avoid", "hide"]
        )
        self.assertIn("share_food", emotion_targets("жалость"))
        self.assertEqual(emotion_targets(None), [])

    def test_influence_phrases(self) -> None:
        self.assertEqual(
            influence_phrases(["flee", "hide", "unknown_kind"]),
            ["отступить", "спрятаться"],
        )

    def test_modulation_table_dedupes_and_sorts(self) -> None:
        flee = Proposal(skill_id="s", level="instinct", action=Action(kind="flee"),
                        priority=1.2, confidence=0.5, explanation={"emotion_factor": 1.8})
        explore = Proposal(skill_id="s", level="instinct", action=Action(kind="explore"),
                           priority=1.0, confidence=0.5, explanation={})
        table = modulation_table([flee, explore])
        by_kind = {row["kind"]: row for row in table}
        self.assertEqual(by_kind["flee"]["factor"], 1.8)
        self.assertEqual(by_kind["explore"]["factor"], 1.0)
        self.assertEqual(table[0]["kind"], "flee")


class DialogueContextTests(unittest.TestCase):
    def test_limit_trims_history(self) -> None:
        context = DialogueContext(limit=3)
        for i in range(5):
            context.add(ChatMessage.user(f"м{i}"))
        self.assertEqual(len(context.turns), 3)
        self.assertEqual(context.turns[-1].text, "м4")

    def test_roundtrip(self) -> None:
        context = DialogueContext(bot_id="b1", limit=10)
        context.add(ChatMessage.user("привет"))
        context.add(ChatMessage.bot("привет!"))
        restored = DialogueContext.from_dict(context.to_dict())
        self.assertEqual(restored.bot_id, "b1")
        self.assertEqual([m.role for m in restored.turns], [ChatRole.USER, ChatRole.BOT])

    def test_reply_draft_text_joins_body_and_framing(self) -> None:
        draft = ReplyDraft(tone="спокойно", body="Тело.", framing="Обрамление.")
        self.assertEqual(draft.text(), "Тело. Обрамление.")


if __name__ == "__main__":
    unittest.main()
