# tests/test_message_understanding.py
"""
[ru] Юнит-тесты понимания текстового сообщения (cognition.thinking).
[en] Unit tests for text message understanding (cognition.thinking).

Run with:
    python3 -m unittest tests.test_message_understanding -v
"""

from __future__ import annotations

import unittest

from agi_evolution.cognition.thinking.message_understanding import (
    understand_message,
    understanding_questions,
)


class _FakeUnderstanding:
    def summary(self):
        return {
            "task": "как построить мост",
            "clarified_task": "как построить мост",
            "entities": ["мост"],
            "relations": [],
            "questions": ["Какой пролёт нужен?"],
        }


class _ProviderWithUnderstand:
    def understand(self, text, perception=None):
        return _FakeUnderstanding()


class _BrokenProvider:
    def understand(self, text, perception=None):
        raise RuntimeError("нет модели")


class MessageUnderstandingTests(unittest.TestCase):
    def test_provider_summary_is_normalized(self) -> None:
        summary = understand_message(_ProviderWithUnderstand(), "как построить мост")
        self.assertEqual(summary["entities"], ["мост"])
        self.assertEqual(understanding_questions(summary), ["Какой пролёт нужен?"])

    def test_no_provider_returns_minimal(self) -> None:
        summary = understand_message(None, "привет мир")
        self.assertEqual(summary["task"], "привет мир")
        self.assertEqual(summary["clarified_task"], "привет мир")
        self.assertEqual(summary["questions"], [])
        self.assertEqual(summary["entities"], [])

    def test_broken_provider_degrades_gracefully(self) -> None:
        summary = understand_message(_BrokenProvider(), "вопрос")
        self.assertEqual(summary["task"], "вопрос")
        self.assertEqual(summary["questions"], [])

    def test_empty_text(self) -> None:
        summary = understand_message(_ProviderWithUnderstand(), "   ")
        self.assertEqual(summary["task"], "")


if __name__ == "__main__":
    unittest.main()
