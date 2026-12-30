# tests/test_llm_composer.py
"""
[ru] Юнит-тесты LLM-композитора ответа (со стабом генератора, без сети).
[en] Unit tests for the LLM reply composer (with a stub generator, no network).

Run with:
    python3 -m unittest tests.test_llm_composer -v
"""

from __future__ import annotations

import unittest

from agi_evolution.applications.chat.composer import LLMReplyComposer, build_prompt
from agi_evolution.domain.values.message import ChatMessage, ReplyContext


class _StubGenerator:
    def __init__(self, out: str = "LLM-ОТВЕТ", raise_: bool = False) -> None:
        self.out = out
        self.raise_ = raise_
        self.calls = []

    def generate(self, prompt: str, context=None) -> str:
        self.calls.append(prompt)
        if self.raise_:
            raise RuntimeError("нет LLM")
        return self.out


class BuildPromptTests(unittest.TestCase):
    def _context(self) -> ReplyContext:
        return ReplyContext(
            message=ChatMessage.user("как построить мост?"),
            emotion={"emotion": "joy", "intensity": 0.9, "valence": 0.8},
            thinking={"analogies": [{"source": "мост через реку", "similarity": 1.8}]},
            consciousness={"best_variant": {"description": "ответить и уточнить"},
                           "plan": {"steps": [{"action": "investigate"}]}},
            decision={"vetoed": False},
        )

    def test_prompt_is_grounded_on_traces(self) -> None:
        prompt = build_prompt(self._context())
        self.assertIn("СООБЩЕНИЕ ПОЛЬЗОВАТЕЛЯ", prompt)
        self.assertIn("мост через реку", prompt)   # knowledge
        self.assertIn("ЭМОЦИЯ", prompt)            # emotion
        self.assertIn("ОСОЗНАННЫЙ ВЫБОР", prompt)  # consciousness
        self.assertIn("investigate", prompt)       # plan

    def test_prompt_marks_absent_knowledge(self) -> None:
        prompt = build_prompt(ReplyContext(message=ChatMessage.user("?")))
        self.assertIn("ЗНАНИЯ: нет", prompt)


class LLMComposerTests(unittest.TestCase):
    def test_uses_generator_and_sets_tone(self) -> None:
        generator = _StubGenerator()
        draft = LLMReplyComposer(generator).compose(
            ReplyContext(
                message=ChatMessage.user("привет"),
                emotion={"emotion": "joy", "intensity": 0.9},
                thinking={"analogies": [{"source": "мост", "similarity": 1.5}]},
            )
        )
        self.assertEqual(draft.body, "LLM-ОТВЕТ")
        self.assertEqual(draft.tone, "радостно")
        self.assertEqual(draft.sources, ["мост"])
        self.assertEqual(len(generator.calls), 1)

    def test_falls_back_when_generator_raises(self) -> None:
        draft = LLMReplyComposer(_StubGenerator(raise_=True)).compose(
            ReplyContext(message=ChatMessage.user("просто текст"))
        )
        self.assertIn("Я услышал", draft.text())

    def test_falls_back_when_generator_empty(self) -> None:
        draft = LLMReplyComposer(_StubGenerator(out="")).compose(
            ReplyContext(message=ChatMessage.user("просто текст"))
        )
        self.assertIn("текст", draft.text())


if __name__ == "__main__":
    unittest.main()
