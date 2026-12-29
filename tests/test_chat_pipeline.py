# tests/test_chat_pipeline.py
"""
[ru] Интеграционный тест чат-пайплайна (офлайн): сообщение -> эмоции/мышление/
сознание -> ответ.
[en] Offline integration test of the chat pipeline: message -> emotions/thinking/
consciousness -> reply.

Run with:
    python3 -m unittest tests.test_chat_pipeline -v
"""

from __future__ import annotations

import unittest

from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.ports.dialogue import MessageChannel, ReplyComposer
from agi_evolution.domain.values.message import ChatMessage, ChatRole, ReplyDraft
from agi_evolution.knowledge.graphs import InMemoryKnowledgeProvider
from agi_evolution.runtime.agent import Bot
from agi_evolution.runtime.conversation import ConversationSession
from agi_evolution.runtime.embodiment import GridBody


class _StubGenerator:
    """[ru] Стаб генератора текста: детерминированный ответ и запись промптов."""
    """[en] Stub text generator: a deterministic reply and captured prompts."""

    def __init__(self) -> None:
        self.calls = []

    def generate(self, prompt: str, context):
        self.calls.append((prompt, context))
        return "СТАБ-ОТВЕТ"


class _GeneratorComposer:
    """[ru] ReplyComposer, использующий порт TextGenerator."""
    """[en] ReplyComposer that uses the TextGenerator port."""

    def __init__(self, generator) -> None:
        self.generator = generator

    def compose(self, context) -> ReplyDraft:
        prompt = (
            f"эмоция={context.emotion.get('emotion')} "
            f"пользователь={context.message.text}"
        )
        text = self.generator.generate(prompt, context.to_dict())
        return ReplyDraft(tone="нейтрально", body=text, framing="", sources=[])


class _EchoChannel:
    """[ru] Простейший канал сообщений (проверка структурного протокола)."""
    """[en] Minimal message channel (structural protocol check)."""

    def __init__(self) -> None:
        self.sent = []

    def receive(self):
        return None

    def send(self, message: ChatMessage) -> None:
        self.sent.append(message)


def _bot() -> Bot:
    return Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=7))


class ChatPipelineTests(unittest.TestCase):
    def test_reply_returns_bot_message_with_traces(self) -> None:
        session = ConversationSession(_bot(), bot_id="chat-bot")
        reply = session.reply("привет, как дела?")

        self.assertIsInstance(reply, ChatMessage)
        self.assertEqual(reply.role, ChatRole.BOT)
        self.assertTrue(reply.text.strip())
        # history: user + bot
        self.assertEqual(len(session.context.turns), 2)
        self.assertEqual(session.context.turns[0].role, ChatRole.USER)
        self.assertEqual(session.context.turns[1].role, ChatRole.BOT)

        step = session.steps[-1]
        # all three levels are represented in the trace structure
        self.assertEqual(set(step.to_dict()) >= {"emotion", "thinking", "consciousness", "decision"}, True)
        # default genome has all skills, so thinking runs and records a trace
        self.assertIn("activated", step.thinking)

    def test_emotion_reaction_is_visible_in_trace_and_reply(self) -> None:
        session = ConversationSession(_bot())
        reply = session.reply("хищник рядом, мне страшно")
        step = session.steps[-1]
        self.assertEqual(step.emotion.get("emotion"), "fear")
        self.assertIn("flee", step.emotion.get("targets", []))
        self.assertIn("modulation", step.emotion)
        self.assertEqual(step.tone, "настороженно")
        self.assertIn("настороженно", reply.text)

    def test_knowledge_makes_reply_meaningful(self) -> None:
        provider = InMemoryKnowledgeProvider(entries=[
            {"task": "как построить мост через реку", "tags": ["мост", "река"],
             "action": "строить"},
        ])
        session = ConversationSession(_bot(), knowledge=provider)
        reply = session.reply("подскажи, как построить мост через реку")
        step = session.steps[-1]
        # thinking engaged (a message is a task) and found knowledge
        self.assertTrue(step.thinking.get("activated"))
        self.assertTrue(step.thinking.get("analogies"))
        # the reply references the knowledge source, not just an echo
        self.assertIn("мост", reply.text.lower())
        self.assertIn("похоже", reply.text.lower())

    def test_without_knowledge_still_replies(self) -> None:
        session = ConversationSession(_bot())
        reply = session.reply("просто привет")
        self.assertTrue(reply.text.strip())

    def test_consciousness_deliberation_and_experience(self) -> None:
        from agi_evolution.cognition.consciousness.metamodel import MetaModel

        metamodel = MetaModel(bot_id="chat-bot")
        session = ConversationSession(_bot(), metamodel=metamodel)
        reply = session.reply("как построить мост через реку?")
        step = session.steps[-1]
        # six-block deliberation trace is present
        self.assertIn("variants", step.consciousness)
        self.assertIn("authorized", step.consciousness)
        self.assertIn("self", step.consciousness)
        # the turn is recorded as experience in the Self submodel
        self.assertEqual(len(metamodel.self_model.experiences), 1)
        self.assertTrue(reply.text.strip())

    def test_second_turn_carries_history(self) -> None:
        session = ConversationSession(_bot())
        session.reply("меня зовут Алиса")
        session.reply("а как меня зовут?")
        self.assertEqual(len(session.context.turns), 4)
        draft_scene = session.steps[-1]
        # the perception used for the second turn included the first exchange
        self.assertEqual(draft_scene.index, 1)

    def test_generator_port_is_used_by_composer(self) -> None:
        generator = _StubGenerator()
        session = ConversationSession(_bot(), composer=_GeneratorComposer(generator))
        reply = session.reply("расскажи о себе")
        self.assertEqual(reply.text, "СТАБ-ОТВЕТ")
        self.assertEqual(len(generator.calls), 1)
        prompt, context = generator.calls[0]
        self.assertIn("пользователь=расскажи о себе", prompt)
        self.assertIn("message", context)

    def test_message_channel_structure(self) -> None:
        channel = _EchoChannel()
        self.assertIsInstance(channel, MessageChannel)
        channel.send(ChatMessage.bot("ок"))
        self.assertEqual(channel.sent[0].text, "ок")

    def test_composer_protocol_is_structural(self) -> None:
        self.assertIsInstance(_GeneratorComposer(_StubGenerator()), ReplyComposer)


if __name__ == "__main__":
    unittest.main()
