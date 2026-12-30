# agi_evolution/applications/chat/__init__.py
"""[ru] Чат-приложение: композиторы ответа, проводка диалога и CLI.
[en] Chat application: reply composers, dialogue wiring and the CLI.
"""

from agi_evolution.applications.chat.composer import LLMReplyComposer, build_prompt
from agi_evolution.applications.chat.wiring import (
    build_chat_session,
    build_composer,
    build_knowledge_provider,
)

__all__ = [
    "LLMReplyComposer",
    "build_prompt",
    "build_chat_session",
    "build_composer",
    "build_knowledge_provider",
]
