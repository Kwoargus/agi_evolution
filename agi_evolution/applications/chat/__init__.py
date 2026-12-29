# agi_evolution/applications/chat/__init__.py
"""[ru] Чат-приложение: композиторы ответа и проводка диалога.
[en] Chat application: reply composers and dialogue wiring.
"""

from agi_evolution.applications.chat.composer import LLMReplyComposer, build_prompt

__all__ = ["LLMReplyComposer", "build_prompt"]
