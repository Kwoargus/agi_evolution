# tests/test_chat_wiring.py
"""
[ru] Тесты проводки чата и CLI-приложения (офлайн, без сети).
[en] Tests for the chat wiring and the CLI app (offline, no network).

Run with:
    python3 -m unittest tests.test_chat_wiring -v
"""

from __future__ import annotations

import io
import unittest
from contextlib import redirect_stdout

from agi_evolution.applications.chat import chat_app
from agi_evolution.applications.chat.composer import LLMReplyComposer
from agi_evolution.applications.chat.wiring import (
    build_chat_session,
    build_composer,
    build_knowledge_provider,
)
from agi_evolution.cognition.dialogue.reply import TemplateComposer
from agi_evolution.knowledge.graphs import KnowledgeGraphProvider


class WiringTests(unittest.TestCase):
    def test_knowledge_provider_choices(self) -> None:
        self.assertIsNone(build_knowledge_provider("none"))
        self.assertIsInstance(build_knowledge_provider("seed"), KnowledgeGraphProvider)
        # "articles" loads the AGI-articles graph if present, else falls back to seed
        self.assertIsInstance(build_knowledge_provider("articles"), KnowledgeGraphProvider)

    def test_default_composer_is_template(self) -> None:
        self.assertIsInstance(build_composer(), TemplateComposer)

    def test_llm_composer_when_requested(self) -> None:
        # building the client makes no network call
        composer = build_composer(use_llm=True)
        self.assertIsInstance(composer, LLMReplyComposer)

    def test_session_replies_offline(self) -> None:
        session = build_chat_session(knowledge="none")
        reply = session.reply("привет, как дела?")
        self.assertTrue(reply.text.strip())
        step = session.steps[-1]
        # consciousness (six blocks + self) is wired
        self.assertIn("variants", step.consciousness)
        self.assertIn("self", step.consciousness)

    def test_seed_knowledge_session_grounds_reply(self) -> None:
        session = build_chat_session(knowledge="seed")
        reply = session.reply("как изобрести летательный аппарат?")
        self.assertTrue(reply.text.strip())


class ChatAppTests(unittest.TestCase):
    def test_once_prints_reply(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            code = chat_app.main(["--once", "привет", "--knowledge", "none"])
        self.assertEqual(code, 0)
        self.assertIn("Бот:", out.getvalue())

    def test_trace_flag_can_be_disabled(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            chat_app.main(["--once", "привет", "--knowledge", "none", "--no-trace"])
        self.assertNotIn("сознание:", out.getvalue())


if __name__ == "__main__":
    unittest.main()
