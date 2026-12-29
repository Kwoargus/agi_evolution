# agi_evolution/infrastructure/language/__init__.py
"""[ru] Языковые адаптеры инфраструктуры (LLM-клиенты и т.п.).
[en] Infrastructure language adapters (LLM clients etc.).
"""

from agi_evolution.infrastructure.language.llm_client import OpenAICompatibleLLM

__all__ = ["OpenAICompatibleLLM"]
